from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from data import Loan
from model import fit_flow_model, letf_rebalance_usd, loan_status, strategy_mnav


def test_letf_rebalance_values():
    assert letf_rebalance_usd(100, 2, -0.10) == pytest.approx(-20)
    assert letf_rebalance_usd(100, -2, -0.10) == pytest.approx(-60)
    assert letf_rebalance_usd(100, -1, -0.10) == pytest.approx(-20)
    assert letf_rebalance_usd(100, 1, -0.10) == 0


@pytest.mark.parametrize("L", [2.0, -2.0, -1.0])
@pytest.mark.parametrize("r", [-0.1, 0.05])
def test_letf_rebalance_reaches_target(L, r):
    A = 100.0
    exposure = L * A * (1 + r) + letf_rebalance_usd(A, L, r)
    assert exposure == pytest.approx(L * A * (1 + L * r))


def _loan(**kw):
    base = dict(borrower="X", ticker="X", asset="BTC", lender="L", principal_usd=100.0, cash_posted_usd=0.0,
                collateral_coins=1.0, initial_ltv=0.74, margin_call_ltv=None, liquidation_ltv=0.87,
                cure_hours=12.0, price_triggered=True, source="s", as_of="2026-12-05")
    base.update(kw)
    return Loan(**base)


def test_loan_status():
    r = loan_status(_loan(), 110, 0.85)
    assert r["status"] == "liquidation" and r["flow_coins"] == pytest.approx(-0.9091, abs=1e-4)
    assert r["liq_price"] == pytest.approx(114.94, abs=0.01)
    assert loan_status(_loan(), 120, 0.85)["status"] == "ok"
    assert loan_status(_loan(liquidation_ltv=None), 110, 0.85)["tier"] == "estimated"
    r = loan_status(_loan(liquidation_ltv=None, price_triggered=False), 110, 0.85)
    assert r["status"] == "static collateral" and r["flow_coins"] == 0
    assert loan_status(_loan(collateral_coins=None), 110, 0.85)["status"] == "insufficient data"


def test_fit_flow_model_recovers_coefficients():
    rng = np.random.default_rng(0)
    idx = pd.bdate_range("2025-01-01", periods=301)
    closes = pd.Series(100 * np.cumprod(1 + rng.normal(0, 0.02, len(idx))), index=idx)
    r = closes / closes.shift(1) - 1
    flow = 5 + 200 * r + 50 * r.shift(1)
    fit = fit_flow_model(flow, closes, window=300)
    assert fit.b == pytest.approx(200, abs=1e-6) and fit.c == pytest.approx(50, abs=1e-6)


def test_strategy_mnav():
    k = {"btcHoldings": "852,500", "mNav": 1.0322, "latestPrice": 42790, "satsPerShare": 185549.856}
    assert strategy_mnav(k, 42790, 64.375, 64.375) == pytest.approx(1.0322)
    assert strategy_mnav(k, 42790, 55, 64.375) < 1.0322
