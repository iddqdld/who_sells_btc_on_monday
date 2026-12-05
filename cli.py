"""Print the Monday flow table. Usage: python cli.py [--btc P] [--eth P] [--mstr-ret R] [--bmnr-ret R] [--liq-ltv X]"""
from __future__ import annotations

import argparse
from dataclasses import replace
from datetime import datetime, timezone

import pandas as pd

from model import default_scenario, monday_flows, totals
from sources import load_snapshot


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--btc", type=float)
    ap.add_argument("--eth", type=float)
    ap.add_argument("--mstr-ret", type=float, help="MSTR Monday return, decimal")
    ap.add_argument("--bmnr-ret", type=float, help="BMNR Monday return, decimal")
    ap.add_argument("--liq-ltv", type=float, help="assumed liquidation LTV for undisclosed loans")
    a = ap.parse_args()

    s = load_snapshot()
    for st in s.status:
        if not st["ok"]:
            print(f"[source failed] {st['source']}: {st['error']}")
    sc = default_scenario(s)
    if a.btc is not None:
        sc = replace(sc, btc_price=a.btc, mstr_ret=(s.strategy or {}).get("amplification", 1.0) * (a.btc / s.btc_ref - 1))
    if a.eth is not None:
        sc = replace(sc, eth_price=a.eth, bmnr_ret=a.eth / s.eth_ref - 1)
    for k, f in (("mstr_ret", a.mstr_ret), ("bmnr_ret", a.bmnr_ret), ("assumed_liq_ltv", a.liq_ltv)):
        if f is not None:
            sc = replace(sc, **{k: f})

    print(f"\nRun {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC; ref close {s.ref_time} "
          f"BTC ${s.btc_ref:,.0f} ETH ${s.eth_ref:,.0f}")
    print(f"Scenario: BTC ${sc.btc_price:,.0f}  ETH ${sc.eth_price:,.0f}  MSTR {sc.mstr_ret:+.1%}  "
          f"BMNR {sc.bmnr_ret:+.1%}  assumed liq LTV {sc.assumed_liq_ltv:.2f}\n")
    df = monday_flows(s, sc)
    with pd.option_context("display.width", 250, "display.max_colwidth", 90, "display.max_rows", 200):
        print(df.drop(columns="source").to_string(index=False, formatters={
            "flow_usd": lambda v: f"{v / 1e6:,.1f}M", "flow_coins": lambda v: "" if pd.isna(v) else f"{v:,.0f}"}))
        print("\nTotals (US$M, negative = sell):")
        print((totals(df) / 1e6).round(1).to_string())


if __name__ == "__main__":
    main()
