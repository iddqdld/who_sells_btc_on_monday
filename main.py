"""Streamlit dashboard: who must sell BTC/ETH on Monday."""
from __future__ import annotations

from dataclasses import asdict, replace
from datetime import date, datetime, timezone

import numpy as np
import pandas as pd
import streamlit as st

from data import EVENTS, LEVERAGED_ETFS, LOANS, POLICIES, STALE_DAYS, STRATEGY_PUTS, STRC_PAR, \
    UNDISCLOSED_LIQ_LTV_DEFAULT
from model import TIERS, default_scenario, ladder, loan_ladder, monday_flows, strategy_mnav, totals, upcoming_events
from sources import load_snapshot

st.set_page_config(page_title="Who sells BTC on Monday", layout="wide")


@st.cache_data(ttl=300, show_spinner="Fetching data…")
def snapshot():
    return load_snapshot()


LINK = {"source": st.column_config.LinkColumn("source"), "url": st.column_config.LinkColumn("url"),
        "source_url": st.column_config.LinkColumn("source_url")}

s = snapshot()
base = default_scenario(s)

with st.sidebar:
    st.header("Scenario")
    if st.button("Refresh data"):
        st.cache_data.clear()
        st.rerun()
    btc = st.number_input("BTC price", value=float(round(s.btc_spot)), step=500.0)
    eth = st.number_input("ETH price", value=float(round(s.eth_spot)), step=20.0)
    amp = float((s.strategy or {}).get("amplification") or 1.0)
    mstr_ret = amp * (btc / s.btc_ref - 1)
    bmnr_ret = eth / s.eth_ref - 1
    if st.checkbox("Override MSTR Monday return"):
        mstr_ret = st.number_input("MSTR return %", value=round(mstr_ret * 100, 1)) / 100
    if st.checkbox("Override BMNR Monday return"):
        bmnr_ret = st.number_input("BMNR return %", value=round(bmnr_ret * 100, 1)) / 100
    liq = st.slider("Assumed liquidation LTV for undisclosed loans", 0.70, 1.00, UNDISCLOSED_LIQ_LTV_DEFAULT, 0.01)
    st.caption(f"Reference close {s.ref_time}: BTC ${s.btc_ref:,.0f}, ETH ${s.eth_ref:,.0f}. "
               f"MSTR return default = amplification {amp:.2f} × BTC return. Research tool, not investment advice.")

sc = replace(base, btc_price=btc, eth_price=eth, mstr_ret=mstr_ret, bmnr_ret=bmnr_ret, assumed_liq_ltv=liq)
df = monday_flows(s, sc)

st.title("Who sells BTC/ETH on Monday")
t1, t2, t3, t4, t5 = st.tabs(["Monday flow", "Price ladder", "Strategy", "Rules", "Data status"])

with t1:
    tot = totals(df)
    for asset in ("BTC", "ETH", "MSTR", "BMNR"):
        cols = st.columns(4)
        cols[0].markdown(f"**{asset}**")
        for c, tier in zip(cols[1:], TIERS):
            v = (-tot.loc[asset, tier] if asset in tot.index else 0.0) + 0.0  # + 0.0 turns -0.0 into 0.0
            c.metric(f"{tier} sell", f"${v / 1e6:,.0f}M")
    st.caption("Negative flow_usd = sell. MSTR/BMNR rows are USD of stock, not coins. "
               "Simple mNAV (market cap / coin value) understates mNAV of levered companies.")
    view = df.assign(_o=df["tier"].map({t: i for i, t in enumerate(TIERS)})).sort_values(["_o", "flow_usd"]).drop(columns="_o")
    st.dataframe(view, column_config=LINK, hide_index=True, use_container_width=True)
    st.subheader("Inventory at risk")
    triggered = [p for p in POLICIES if any(
        (df["actor"] == p.actor) & df["status"].str.startswith("triggered"))]
    cols = st.columns(4)
    for i, asset in enumerate(("BTC", "ETH")):
        cols[2 * i].metric(f"{asset} loan collateral",
                           f"{sum(l.collateral_coins or 0 for l in LOANS if l.asset == asset):,.0f}")
        cols[2 * i + 1].metric(f"{asset} triggered policy capacity",
                               f"{sum(p.capacity_coins or 0 for p in triggered if p.asset == asset):,.0f}")
    st.subheader("Upcoming events")
    st.dataframe(pd.DataFrame([asdict(e) for e in upcoming_events(datetime.now(timezone.utc).date().isoformat())]),
                 column_config=LINK, hide_index=True, use_container_width=True)

with t2:
    asset = st.selectbox("Asset", ["BTC", "ETH"])
    spot = s.btc_spot if asset == "BTC" else s.eth_spot
    prices = [round(float(p)) for p in np.linspace(0.4 * spot, 1.1 * spot, 25)]
    lad = ladder(s, asset, prices, sc)
    st.caption("Sell USD (positive = sell) by tier at each price.")
    st.line_chart(lad)
    st.dataframe(loan_ladder(s, sc), hide_index=True, use_container_width=True)

with t3:
    k = s.strategy
    if not k:
        st.error("Strategy API data missing.")
    else:
        c = st.columns(4)
        c[0].metric("BTC holdings", k.get("btcHoldings"))
        c[1].metric("mNAV (issuer)", f"{k.get('mNav'):.3f}")
        if s.mstr_price:
            c[2].metric("mNAV (scenario)", f"{strategy_mnav(k, btc, s.mstr_price * (1 + mstr_ret), s.mstr_price):.3f}")
        c[3].metric("STRC vs par", f"${s.strc_price or float('nan'):.2f}", f"{(s.strc_price or 0) - STRC_PAR:+.2f}")
        c = st.columns(3)
        c[0].metric("USD reserve (months of dividends)", f"{float(k.get('usdMonthsOfDividends') or 0):.1f}")
        c[1].metric("Annual dividends", f"${float(k.get('totalAnnualDividends') or 0) / 1e6:,.0f}M")
        c[2].metric("API timestamp", str(k.get("timestamp")))
    st.dataframe(df[df["actor"] == "Strategy (MSTR)"], column_config=LINK, hide_index=True, use_container_width=True)
    st.subheader("Convertible puts")
    st.dataframe(pd.DataFrame(STRATEGY_PUTS, columns=["date", "principal_usd"]), hide_index=True)
    if s.filings is not None and not s.filings.empty:
        st.subheader("Recent Strategy 8-K")
        st.dataframe(s.filings[s.filings["ticker"] == "MSTR"], column_config=LINK, hide_index=True)

with t4:
    st.subheader("Loans")
    st.dataframe(pd.DataFrame([asdict(x) for x in LOANS]), column_config=LINK, hide_index=True, use_container_width=True)
    st.subheader("Stated sell policies")
    st.dataframe(pd.DataFrame([asdict(x) for x in POLICIES]), column_config=LINK, hide_index=True, use_container_width=True)
    st.subheader("Leveraged ETFs")
    st.dataframe(pd.DataFrame([asdict(x) | {"aum_usd": s.letf_aum.get(x.ticker)} for x in LEVERAGED_ETFS]),
                 column_config=LINK, hide_index=True, use_container_width=True)
    st.subheader("Events")
    st.dataframe(pd.DataFrame([asdict(x) for x in EVENTS]), column_config=LINK, hide_index=True, use_container_width=True)

with t5:
    st.dataframe(pd.DataFrame(s.status), hide_index=True, use_container_width=True)
    today = date.today()
    for name, h in (("BTC holders (tnorth)", s.btc_holders), ("ETH holders (DefiLlama)", s.eth_holders)):
        st.subheader(name)
        if h is None or h.empty:
            st.warning("not available")
            continue
        age = h["as_of"].map(lambda d: (today - d).days if d else None)
        st.dataframe(h.assign(age_days=age, stale=age.map(lambda a: a is None or a > STALE_DAYS)),
                     column_config=LINK, hide_index=True, use_container_width=True)
    if s.exit_queue:
        st.metric("ETH exit queue", f"{s.exit_queue['exit_queue_eth']:,.0f} ETH",
                  f"{s.exit_queue['exit_wait_days']:.1f} days wait", delta_color="off")
    for name, f in (("Farside BTC (US$m)", s.btc_etf_flows), ("Farside ETH (US$m)", s.eth_etf_flows)):
        st.subheader(name)
        if f is None:
            st.warning("not available")
        else:
            st.dataframe(f.tail(15), use_container_width=True)
    st.subheader("Recent 8-K / 6-K")
    if s.filings is not None:
        st.dataframe(s.filings, column_config=LINK, hide_index=True, use_container_width=True)
