"""Pure flow engine. Sign convention: flow_usd < 0 is selling."""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from data import (EVENTS, LEVERAGED_ETFS, LOANS, POLICIES, STRATEGY_MNAV_SELL, STRATEGY_PUTS,
                  STRATEGY_SALE_BATCH_USD, STRC_PAR, UNDISCLOSED_LIQ_LTV_DEFAULT, Loan)
from sources import Snapshot

TIERS = ["forced", "policy", "estimated"]
COLUMNS = ["tier", "actor", "asset", "window", "flow_usd", "flow_coins", "status", "source"]
WEEK_WINDOW = "Mon 8-K reports prior week; sales during week"
ETF_WINDOW = "Mon 09:30-16:00 ET (cash orders fixed Fri 18:00 ET; in-kind cutoff 15:59 ET)"
FARSIDE_SRC = {"BTC": "https://farside.co.uk/bitcoin-etf-flow-all-data/",
               "ETH": "https://farside.co.uk/ethereum-etf-flow-all-data/"}


def letf_rebalance_usd(aum_usd: float, leverage: float, ret: float) -> float:
    """Daily rebalance trade of a leveraged fund (Barbon et al., eq. 6)."""
    return leverage * (leverage - 1.0) * aum_usd * ret


def loan_status(loan: Loan, price: float, assumed_liq_ltv: float) -> dict:
    nan = float("nan")
    out = {"ltv": nan, "liq_price": nan, "call_price": nan, "status": "", "tier": "forced",
           "flow_coins": 0.0, "top_up_coins": nan}
    if not loan.collateral_coins or not loan.principal_usd:
        out["status"] = "insufficient data"
        return out
    coins = loan.collateral_coins
    eff = loan.principal_usd - loan.cash_posted_usd
    out["ltv"] = eff / (coins * price)
    liq_ltv = loan.liquidation_ltv
    if liq_ltv is None:
        if not loan.price_triggered:
            out["status"] = "static collateral"
            return out
        liq_ltv, out["tier"] = assumed_liq_ltv, "estimated"
    out["liq_price"] = eff / (coins * liq_ltv)
    if loan.margin_call_ltv:
        out["call_price"] = eff / (coins * loan.margin_call_ltv)
    if price <= out["liq_price"]:
        out["status"] = "liquidation"
        out["flow_coins"] = -min(coins, eff / price)
    elif not math.isnan(out["call_price"]) and price <= out["call_price"]:
        out["status"] = "margin call"
        if loan.initial_ltv:
            out["top_up_coins"] = eff / (loan.initial_ltv * price) - coins
    else:
        out["status"] = "ok"
    return out


@dataclass(frozen=True)
class FlowFit:
    a: float
    b: float
    c: float
    resid_std: float
    r2: float
    n: int


def _flow_returns(total_flow_musd: pd.Series, closes: pd.Series) -> pd.DataFrame:
    dates = total_flow_musd.dropna().index
    px = closes.reindex(dates)
    df = pd.DataFrame({"flow": total_flow_musd.reindex(dates), "r": px / px.shift(1) - 1})
    df["r_prev"] = df["r"].shift(1)
    return df


def fit_flow_model(total_flow_musd: pd.Series, closes: pd.Series, window: int = 250) -> FlowFit | None:
    df = _flow_returns(total_flow_musd, closes).dropna().tail(window)
    if len(df) < 60:
        return None
    X = np.column_stack([np.ones(len(df)), df["r"], df["r_prev"]])
    y = df["flow"].to_numpy()
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ coef
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - float((resid ** 2).sum()) / ss_tot if ss_tot else 1.0
    return FlowFit(*map(float, coef), float(resid.std(ddof=3)), r2, len(df))


def predict_flow(fit: FlowFit, ret_today: float, ret_prev: float) -> tuple[float, float]:
    return fit.a + fit.b * ret_today + fit.c * ret_prev, fit.resid_std


def strategy_mnav(k: dict, btc_price: float, mstr_price: float, mstr_ref: float) -> float:
    H = int(str(k["btcHoldings"]).replace(",", ""))
    ev_ref = k["mNav"] * H * k["latestPrice"]
    s_dil = H / (k["satsPerShare"] / 1e8)
    return (ev_ref + (mstr_price - mstr_ref) * s_dil) / (H * btc_price)


@dataclass(frozen=True)
class Scenario:
    btc_price: float
    eth_price: float
    mstr_ret: float
    bmnr_ret: float
    assumed_liq_ltv: float = UNDISCLOSED_LIQ_LTV_DEFAULT


def _amplification(s: Snapshot) -> float:
    return float((s.strategy or {}).get("amplification") or 1.0)


def default_scenario(s: Snapshot) -> Scenario:
    return Scenario(s.btc_spot, s.eth_spot,
                    _amplification(s) * (s.btc_spot / s.btc_ref - 1),
                    s.eth_spot / s.eth_ref - 1)


def _row(tier, actor, asset, window, flow_usd, status, source, price=None) -> dict:
    coins = flow_usd / price if price else float("nan")
    return dict(zip(COLUMNS, [tier, actor, asset, window, float(flow_usd), coins, status, source]))


def _company_mnav(s: Snapshot, asset: str, ticker: str, price: float) -> float | None:
    df = s.btc_holders if asset == "BTC" else s.eth_holders
    if df is None or df.empty:
        return None
    m = df[df["ticker"] == ticker]
    if m.empty:
        return None
    r = m.iloc[0]
    if asset == "BTC":
        return float(r["market_cap_usd"]) / (float(r["btc_held"]) * price)
    return float(r["mnav"])


def monday_flows(s: Snapshot, sc: Scenario) -> pd.DataFrame:
    px = {"BTC": sc.btc_price, "ETH": sc.eth_price}
    ret = {"BTC": sc.btc_price / s.btc_ref - 1, "ETH": sc.eth_price / s.eth_ref - 1,
           "MSTR": sc.mstr_ret, "BMNR": sc.bmnr_ret}
    rows = []
    for e in LEVERAGED_ETFS:
        aum = s.letf_aum.get(e.ticker)
        if aum is None:
            flow, st = 0.0, "AUM missing"
        else:
            flow = letf_rebalance_usd(aum, e.leverage, ret[e.underlying])
            st = f"AUM ${aum / 1e6:.0f}M, {e.leverage:+.0f}x, ret {ret[e.underlying]:+.1%}"
            if e.underlying in px:
                st += "; futures/swaps hedge, not spot"
        rows.append(_row("forced", f"{e.ticker} ({e.issuer})", e.underlying, "Mon 15:45-16:00 ET",
                         flow, st, e.source, px.get(e.underlying)))

    for ln in LOANS:
        p = px[ln.asset]
        r = loan_status(ln, p, sc.assumed_liq_ltv)
        st = r["status"]
        if not math.isnan(r["ltv"]):
            st += f"; LTV {r['ltv']:.2f}"
        if not math.isnan(r["liq_price"]):
            st += f", liq ${r['liq_price']:,.0f}"
        if not math.isnan(r["call_price"]):
            st += f", call ${r['call_price']:,.0f}"
        if not math.isnan(r["top_up_coins"]):
            st += f", top-up {r['top_up_coins']:,.0f} coins"
        window = f"24/7, cure {ln.cure_hours:g} h" if ln.cure_hours is not None else "24/7"
        rows.append(_row(r["tier"], f"{ln.borrower} / {ln.lender}", ln.asset, window,
                         r["flow_coins"] * p, st, ln.source, p))

    # Strategy (Saylor)
    k = s.strategy
    src = "https://www.strategy.com/"
    first_put = STRATEGY_PUTS[0][0] if STRATEGY_PUTS else "n/a"
    if k:
        st = (f"no BTC-backed debt; first put {first_put}; "
              f"USD reserve {float(k.get('usdMonthsOfDividends') or 0):.0f} months")
    else:
        st = f"no BTC-backed debt; first put {first_put}; data missing"
    rows.append(_row("forced", "Strategy (MSTR)", "BTC", WEEK_WINDOW, 0.0, st, src, sc.btc_price))
    if not k or s.strc_price is None or s.mstr_price is None:
        flow, st = 0.0, "data missing"
    else:
        mnav = strategy_mnav(k, sc.btc_price, s.mstr_price * (1 + sc.mstr_ret), s.mstr_price)
        low_mnav, low_strc = mnav < STRATEGY_MNAV_SELL, s.strc_price < STRC_PAR
        cond = (f"mNAV {mnav:.2f} {'<' if low_mnav else '>='} {STRATEGY_MNAV_SELL} and "
                f"STRC ${s.strc_price:.2f} {'<' if low_strc else '>='} ${STRC_PAR:.0f}")
        if low_mnav and low_strc:
            flow, st = -STRATEGY_SALE_BATCH_USD, "triggered: " + cond
        else:
            flow, st = 0.0, "not triggered: " + cond
    rows.append(_row("policy", "Strategy (MSTR)", "BTC", WEEK_WINDOW, flow, st, src, sc.btc_price))

    for po in POLICIES:
        p = px[po.asset]
        mnav = _company_mnav(s, po.asset, po.ticker, p)
        mtxt = f"mNAV {mnav:.2f}" if mnav is not None else "mNAV n/a"
        if po.trigger == "always":
            on = True
        else:
            on = mnav is not None and mnav < (po.mnav_threshold or 0)
        if on and po.weekly_pace_coins:
            flow, st = -po.weekly_pace_coins * p, f"triggered ({mtxt}); pace {po.weekly_pace_coins:,.0f}/week"
        elif on:
            flow, st = 0.0, f"triggered ({mtxt}); capacity {po.capacity_coins} coins; timing not stated"
        else:
            flow, st = 0.0, f"not triggered: {mtxt}"
        rows.append(_row("policy", po.actor, po.asset, WEEK_WINDOW, flow, st, po.source, p))

    for asset, flows, closes in (("BTC", s.btc_etf_flows, s.btc_closes), ("ETH", s.eth_etf_flows, s.eth_closes)):
        actor = f"US spot {asset} ETFs"
        if flows is None or flows.empty or closes is None or closes.empty:
            rows.append(_row("estimated", actor, asset, ETF_WINDOW, 0.0, "flow data missing",
                             FARSIDE_SRC[asset], px[asset]))
            continue
        total = flows["Total"]
        fit = fit_flow_model(total, closes)
        if fit is None:
            avg = total.dropna().tail(5).mean()
            rows.append(_row("estimated", actor, asset, ETF_WINDOW, 0.0,
                             f"not enough history; last 5 sessions avg ${avg:.0f}M", FARSIDE_SRC[asset], px[asset]))
            continue
        last = total.dropna().index[-1]
        hist = _flow_returns(total, closes)
        ret_today = px[asset] / float(closes.reindex([last]).iloc[0]) - 1
        mu, sig = predict_flow(fit, ret_today, float(hist["r"].iloc[-1]))
        rows.append(_row("estimated", actor, asset, ETF_WINDOW, mu * 1e6,
                         f"±{sig:.0f}M 1σ, R²={fit.r2:.2f}, n={fit.n}", FARSIDE_SRC[asset], px[asset]))
    return pd.DataFrame(rows, columns=COLUMNS)


def totals(df: pd.DataFrame) -> pd.DataFrame:
    return df.pivot_table(index="asset", columns="tier", values="flow_usd", aggfunc="sum", fill_value=0.0) \
             .reindex(columns=TIERS, fill_value=0.0)


def ladder(s: Snapshot, asset: str, prices: list[float], sc: Scenario) -> pd.DataFrame:
    out = {}
    for p in prices:
        if asset == "BTC":
            x = replace(sc, btc_price=p, mstr_ret=_amplification(s) * (p / s.btc_ref - 1))
        else:
            x = replace(sc, eth_price=p, bmnr_ret=p / s.eth_ref - 1)
        df = monday_flows(s, x)
        df = df[df["asset"] == asset]
        out[p] = (-df.groupby("tier")["flow_usd"].sum()).reindex(TIERS, fill_value=0.0)
    return pd.DataFrame(out).T.rename_axis("price")


def loan_ladder(s: Snapshot, sc: Scenario) -> pd.DataFrame:
    px = {"BTC": sc.btc_price, "ETH": sc.eth_price}
    rows = []
    for ln in LOANS:
        r = loan_status(ln, px[ln.asset], sc.assumed_liq_ltv)
        rows.append({"borrower": ln.borrower, "lender": ln.lender, "asset": ln.asset,
                     "collateral_coins": ln.collateral_coins, "ltv": r["ltv"], "call_price": r["call_price"],
                     "liq_price": r["liq_price"], "status": r["status"], "tier": r["tier"]})
    return pd.DataFrame(rows)


def upcoming_events(today_iso: str) -> list:
    return [e for e in EVENTS if e.when[:10] >= today_iso]
