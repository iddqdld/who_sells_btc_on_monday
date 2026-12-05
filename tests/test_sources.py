from __future__ import annotations

import math
from datetime import date
from pathlib import Path

import pandas as pd

from sources import parse_defillama, parse_farside

FX = Path(__file__).parent / "fixtures"


def test_farside_btc():
    df = parse_farside((FX / "farside_btc.md").read_text())
    row = df.loc[pd.Timestamp("2026-12-03")]
    assert row["Total"] == -715.6 and row["IBIT"] == -420.4
    assert math.isnan(df.loc[pd.Timestamp("2024-01-15"), "IBIT"])
    assert "Total" in df.columns and len(df) == 8  # summary row skipped


def test_farside_eth_skips_fee_and_seed():
    df = parse_farside((FX / "farside_eth.md").read_text())
    assert df.loc[pd.Timestamp("2026-12-04"), "Total"] == -70.0
    assert math.isnan(df.loc[pd.Timestamp("2024-07-23"), "ETHB"])
    assert df.index.min() == pd.Timestamp("2024-07-23")


def test_defillama():
    df = parse_defillama((FX / "defillama_eth.md").read_text())
    b = df[df["ticker"] == "BMNR"].iloc[0]
    assert b["eth_held"] == 6_090_000 and b["mnav"] == 0.79 and b["as_of"] == date(2026, 11, 30)
    assert df[df["ticker"] == "SBET"].iloc[0]["eth_held"] == 888_938
