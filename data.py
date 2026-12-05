"""Curated rules that no feed publishes: covenants, policies, fund leverage, events.

Every record carries `source` (URL) and `as_of` (ISO date). Numbers were confirmed
against the source on 2026-12-05 where the source states them; anything a source
does not state is None with "unconfirmed" in the note.

Covenants stated as a collateral ratio convert to LTV as ltv = 1 / ratio
(143% -> 0.699).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LeveragedEtf:
    ticker: str
    underlying: str      # "BTC" | "ETH" | "MSTR" | "BMNR"
    leverage: float      # 2.0, -2.0, -1.0
    issuer: str
    source: str


@dataclass(frozen=True)
class Loan:
    borrower: str
    ticker: str
    asset: str                    # "BTC" | "ETH"
    lender: str
    principal_usd: float
    cash_posted_usd: float        # cash already posted against the loan, 0.0 if none
    collateral_coins: float | None
    initial_ltv: float | None
    margin_call_ltv: float | None
    liquidation_ltv: float | None
    cure_hours: float | None
    price_triggered: bool         # False for static collateral (secured converts)
    source: str
    as_of: str
    note: str = ""


@dataclass(frozen=True)
class Policy:
    actor: str
    ticker: str                   # exact ticker string used by the holdings feed for this asset
    asset: str                    # "BTC" | "ETH"
    trigger: str                  # "mnav_below" | "always"
    mnav_threshold: float | None
    weekly_pace_coins: float | None   # observed sell pace; None = not known
    capacity_coins: float | None      # max coins the stated policy permits; None = not stated
    summary: str
    source: str
    as_of: str


@dataclass(frozen=True)
class Event:
    when: str        # ISO date, optional " HH:MM ET"
    actor: str
    what: str
    est_flow_usd: float | None
    status: str      # "done" | "pending" | "recurring"
    source: str


# --- Leveraged ETFs (daily-rebalanced; AUM is fetched live, not stored here) ---

_LEV_SRC = {
    "BITX": "https://www.volatilityshares.com/products/bitx/",
    "BITU": "https://www.proshares.com/our-etfs/leveraged-and-inverse/bitu/",
    "SBIT": "https://www.proshares.com/our-etfs/leveraged-and-inverse/sbit/",
    "BITI": "https://www.proshares.com/our-etfs/leveraged-and-inverse/biti/",
    "ETHU": "https://www.volatilityshares.com/products/ethu/",
    "ETHT": "https://www.proshares.com/our-etfs/leveraged-and-inverse/etht/",
    "ETHD": "https://www.proshares.com/our-etfs/leveraged-and-inverse/ethd/",
    "MSTU": "https://rexshares.com/mstu/",
    "MSTX": "https://www.defianceetfs.com/mstx/",
    "MSTP": "https://graniteshares.com/institutional/us/en/etfs/mstp/",
    "MSTZ": "https://rexshares.com/mstz/",
    "SMST": "https://www.defianceetfs.com/smst/",
    "BMNU": "https://rexshares.com/bmnu/",
    "BMNG": "https://leverageshares.com/",
}

LEVERAGED_ETFS: tuple[LeveragedEtf, ...] = (
    LeveragedEtf("BITX", "BTC", 2.0, "Volatility Shares", _LEV_SRC["BITX"]),
    LeveragedEtf("BITU", "BTC", 2.0, "ProShares", _LEV_SRC["BITU"]),
    LeveragedEtf("SBIT", "BTC", -2.0, "ProShares", _LEV_SRC["SBIT"]),
    LeveragedEtf("BITI", "BTC", -1.0, "ProShares", _LEV_SRC["BITI"]),
    LeveragedEtf("ETHU", "ETH", 2.0, "Volatility Shares", _LEV_SRC["ETHU"]),
    LeveragedEtf("ETHT", "ETH", 2.0, "ProShares", _LEV_SRC["ETHT"]),
    LeveragedEtf("ETHD", "ETH", -2.0, "ProShares", _LEV_SRC["ETHD"]),
    LeveragedEtf("MSTU", "MSTR", 2.0, "REX", _LEV_SRC["MSTU"]),
    LeveragedEtf("MSTX", "MSTR", 2.0, "Defiance", _LEV_SRC["MSTX"]),
    LeveragedEtf("MSTP", "MSTR", 2.0, "GraniteShares", _LEV_SRC["MSTP"]),
    LeveragedEtf("MSTZ", "MSTR", -2.0, "REX", _LEV_SRC["MSTZ"]),
    LeveragedEtf("SMST", "MSTR", -2.0, "Defiance", _LEV_SRC["SMST"]),
    LeveragedEtf("BMNU", "BMNR", 2.0, "T-REX", _LEV_SRC["BMNU"]),
    LeveragedEtf("BMNG", "BMNR", 2.0, "Leverage Shares", _LEV_SRC["BMNG"]),
)
# Excluded: BITO (1x, no rebalance), MSTW (weekly reset), MST (not a daily
# target), SBTU (inactive since 2026-11-03).

# --- Loans and covenants ---

SEC_UA = "btc-tradfi-flow research contact@example.com"

LOANS: tuple[Loan, ...] = (
    Loan(
        borrower="Trump Media", ticker="DJT", asset="BTC",
        lender="Blockchain.com",
        principal_usd=200_000_000.0, cash_posted_usd=25_000_000.0,
        collateral_coins=4_538.0,
        initial_ltv=0.74, margin_call_ltv=None, liquidation_ltv=None,
        cure_hours=None, price_triggered=True,
        source="https://www.sec.gov/Archives/edgar/data/1849635/000143774926038691/djt20261201_8k.htm",
        as_of="2026-12-04",
        note=(
            "8-K: $200M initial draw 2026-11-30, 8.15%, initial LTV 74%, "
            "margin call levels set per confirmation (not public). Coin count "
            "derived: 200e6/(0.74*59551.73), BTC close 2026-11-30 (CoinGecko). "
            "$25M cash posted and 12 h cure reported by CoinDesk 2026-12-04; "
            "unconfirmed."
        ),
    ),
    Loan(
        borrower="Trump Media", ticker="DJT", asset="BTC",
        lender="Coinbase",
        principal_usd=250_000_000.0, cash_posted_usd=0.0,
        collateral_coins=5_998.0,
        initial_ltv=0.70, margin_call_ltv=None, liquidation_ltv=None,
        cure_hours=None, price_triggered=True,
        source="https://www.sec.gov/Archives/edgar/data/1849635/000143774926038691/djt20261201_8k.htm",
        as_of="2026-12-04",
        note=(
            "8-K: $250M initial draw 2026-11-30, funded+collateral USDt swap, "
            "embedded put/call collar, matures 2027-09-27, no maintenance "
            "covenant. Coin count derived: 250e6/(0.70*59551.73)."
        ),
    ),
    Loan(
        borrower="Nakamoto", ticker="NAKA", asset="BTC",
        lender="Kraken (Payward)",
        principal_usd=165_000_000.0, cash_posted_usd=0.0,
        collateral_coins=None,
        initial_ltv=None, margin_call_ltv=None, liquidation_ltv=None,
        cure_hours=None, price_triggered=True,
        source="https://www.sec.gov/Archives/edgar/data/1946573/000149315226051437/ex99-1.htm",
        as_of="2026-12-04",
        note=(
            "8-K exhibit: 165M USDT at 8%; 105M matures 2027-06-30, 60M "
            "2027-12-04. BTC derivatives P&L now counts toward collateral. "
            "3,030 BTC at origination and 126% cover: unconfirmed."
        ),
    ),
    Loan(
        borrower="Hut 8", ticker="HUT", asset="BTC",
        lender="FalconX Charlie",
        principal_usd=200_000_000.0, cash_posted_usd=0.0,
        collateral_coins=4_850.0,
        initial_ltv=1 / 1.43, margin_call_ltv=1 / 1.30, liquidation_ltv=1 / 1.05,
        cure_hours=24.0, price_triggered=True,
        source="https://www.sec.gov/Archives/edgar/data/1964789/000119312526446146/hut-20260930.htm",
        as_of="2026-09-30",
        note=(
            "10-Q Q3 2026: $200M, 7.00%, matures 2027-04-30; collateral "
            "ratios 143%/130%/105%; 4,850 BTC ($404.6M) pledged 2026-09-30; "
            "24 h cure per Q1 2026 10-Q."
        ),
    ),
    Loan(
        borrower="Empery Digital", ticker="EMPD", asset="BTC",
        lender="Two Prime Lending",
        principal_usd=35_000_000.0, cash_posted_usd=0.0,
        collateral_coins=765.0,
        initial_ltv=1 / 1.74, margin_call_ltv=1 / 1.53, liquidation_ltv=1 / 1.43,
        cure_hours=12.0, price_triggered=True,
        source="https://www.sec.gov/Archives/edgar/data/1829794/000168316826008381/empery_i10q-093026.htm",
        as_of="2026-09-30",
        note=(
            "10-Q Q3 2026: $35.0M outstanding, 765 BTC ($63.9M) held by "
            "lender. Ratios cut by Amendment No.1 (2026-02-10) from "
            "250%/175%/150% to 174%/153%/143%; 12 h liquidation cure."
        ),
    ),
    Loan(
        borrower="US Bitcoin Corp", ticker="USBC", asset="BTC",
        lender="Kraken (Payward)",
        principal_usd=21_000_000.0, cash_posted_usd=0.0,
        collateral_coins=None,
        initial_ltv=1 / 1.50, margin_call_ltv=1 / 1.30, liquidation_ltv=1 / 1.20,
        cure_hours=24.0, price_triggered=True,
        source="https://www.sec.gov/Archives/edgar/data/1074828/000107482826000107/usbc-20260930.htm",
        as_of="2026-09-30",
        note=(
            "10-Q Q3 2026: five draws to $21.0M, 8.5%; margin ratios "
            "150%/130%/120%; liquidation if <=120% and not cured in 24 h. "
            "Collateral $40.1M fair value 2026-09-30; coin count not stated."
        ),
    ),
    Loan(
        borrower="CleanSpark", ticker="CLSK", asset="BTC",
        lender="Coinbase Prime",
        principal_usd=200_000_000.0, cash_posted_usd=0.0,
        collateral_coins=None,
        initial_ltv=None, margin_call_ltv=None, liquidation_ltv=None,
        cure_hours=None, price_triggered=True,
        source="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0000827876&type=10-K",
        as_of="2026-12-05",
        note="10-K FY2026 figures (3,951 BTC collateral, covenant levels): unconfirmed.",
    ),
    Loan(
        borrower="Twenty One", ticker="XXI", asset="BTC",
        lender="secured converts (1.0%, 2030)",
        principal_usd=486_500_000.0, cash_posted_usd=0.0,
        collateral_coins=16_116.0,
        initial_ltv=None, margin_call_ltv=None, liquidation_ltv=None,
        cure_hours=None, price_triggered=False,
        source="https://www.sec.gov/Archives/edgar/data/2070457/000162828026073570/xxi-20260930.htm",
        as_of="2026-09-30",
        note=(
            "10-Q Q3 2026: $486.5M convertible notes secured by ~16,116 "
            "BTC; static collateral, no price-triggered margin."
        ),
    ),
    Loan(
        borrower="Metaplanet", ticker="MPJPY", asset="BTC",
        lender="undisclosed lender",
        principal_usd=None, cash_posted_usd=0.0,
        collateral_coins=None,
        initial_ltv=None, margin_call_ltv=None, liquidation_ltv=None,
        cure_hours=None, price_triggered=True,
        source="https://bitcointreasuries.net/news/metaplanet-to-repay-bitcoin-backed-loan-with-yen52b-bond-sale",
        as_of="2026-10-13",
        note=(
            "Facility up to $800M; ~$649.5M drawn at 2026-09-30 (17.7% "
            "cover); yen bond sale of 2026-10-13 repays part in Nov 2026. "
            "Drawn amount, collateral coins and covenant levels: unconfirmed."
        ),
    ),
    Loan(
        borrower="Bit Digital", ticker="BTBT", asset="ETH",
        lender="Galaxy (MLA)",
        principal_usd=50_000_000.0, cash_posted_usd=0.0,
        collateral_coins=69_089.0,
        initial_ltv=None, margin_call_ltv=None, liquidation_ltv=None,
        cure_hours=168.0, price_triggered=True,
        source="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001710350&type=8-K",
        as_of="2026-11-25",
        note=(
            "8-K 2026-11-25 figures ($50M left, 69,089 LsETH-equivalent "
            "pledged, terminates on a 25% month-end NAV fall, 7 d recall): "
            "unconfirmed. ETH counts are LsETH-equivalent."
        ),
    ),
    Loan(
        borrower="BTCS", ticker="BTCS", asset="ETH",
        lender="Aave",
        principal_usd=10_500_000.0, cash_posted_usd=0.0,
        collateral_coins=None,
        initial_ltv=None, margin_call_ltv=None, liquidation_ltv=0.80,
        cure_hours=0.0, price_triggered=True,
        source="https://www.btcs.com/news/deleveraging",
        as_of="2026-12-05",
        note="Deleveraging page figures (~$10.5M, 0.80 liquidation LTV): unconfirmed.",
    ),
    Loan(
        borrower="Forum Markets", ticker="FRMM", asset="ETH",
        lender="Equities First",
        principal_usd=26_000_000.0, cash_posted_usd=0.0,
        collateral_coins=12_441.0,
        initial_ltv=0.78, margin_call_ltv=None, liquidation_ltv=None,
        cure_hours=None, price_triggered=True,
        source="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001690080&type=10-Q",
        as_of="2026-09-30",
        note=(
            "10-Q R15 figures ($26.0M, 12,441 ETH, title transferred, 0.78 "
            "at 2026-09-30): unconfirmed."
        ),
    ),
)

# --- Stated sell policies (tickers match the holdings feeds) ---

POLICIES: tuple[Policy, ...] = (
    Policy(
        actor="Metaplanet", ticker="MPJPY", asset="BTC",
        trigger="mnav_below", mnav_threshold=1.0,
        weekly_pace_coins=None,
        capacity_coins=6_600.0,
        summary=(
            "Capital Allocation Policy principle 9 (2026-12-04): may sell "
            "~15% of group BTC as a guideline, in stages, when useful for "
            "buybacks (mNAV < 1.0), MERCURY redemption, preferreds or BTC "
            "rebuy; 15% x 44,000 group BTC = 6,600. Policy 2: no common "
            "issuance below 1.0x mNAV."
        ),
        source="https://metaplanet.jp/disclosure-pdf/140120261204591921.pdf",
        as_of="2026-12-04",
    ),
    Policy(
        actor="Trump Media", ticker="DJT", asset="BTC",
        trigger="always", mnav_threshold=None,
        weekly_pace_coins=None,
        capacity_coins=None,
        summary=(
            "8-K (2026-12-02 filing): after retiring the 2028 converts, "
            "TMTG intends to seek opportunities to convert unencumbered "
            "bitcoin to cash to fund operations. Total unencumbered BTC "
            "count (15,649 reported) minus pledged coins: unconfirmed."
        ),
        source="https://www.sec.gov/Archives/edgar/data/1849635/000143774926038691/djt20261201_8k.htm",
        as_of="2026-12-02",
    ),
    Policy(
        actor="MARA Holdings", ticker="MARA", asset="BTC",
        trigger="always", mnav_threshold=None,
        weekly_pace_coins=None,
        capacity_coins=None,
        summary=(
            "Treasury policy permits selling holdings; 40,581 BTC sold YTD "
            "per Q3 2026 10-Q. Post-2026-09-30 weekly pace (13,597 BTC / "
            "weeks): unconfirmed."
        ),
        source="https://www.sec.gov/Archives/edgar/data/1507605/000150760526000028/mara-20260930.htm",
        as_of="2026-09-30",
    ),
    Policy(
        actor="Riot Platforms", ticker="RIOT", asset="BTC",
        trigger="always", mnav_threshold=None,
        weekly_pace_coins=None,
        capacity_coins=2_418.0,
        summary=(
            "10-Q Q3 2026: expects to keep selling substantially all the "
            "bitcoin it mines. 2,418 BTC held (tnorth 2026-09-30); monthly "
            "production pace: unconfirmed."
        ),
        source="https://www.sec.gov/Archives/edgar/data/1167419/000110465926122417/riot-20260930x10q.htm",
        as_of="2026-09-30",
    ),
    Policy(
        actor="Forum Markets", ticker="FRMM", asset="ETH",
        trigger="mnav_below", mnav_threshold=1.0,
        weekly_pace_coins=None,
        capacity_coins=0.0,
        summary=(
            "Sold ETH for buybacks below NAV in Oct 2025; 57,726 ETH sold "
            "9M 2026 (10-Q). All ETH is pledged, so sale capacity today is 0 "
            "beyond recalled coins. Figures: unconfirmed."
        ),
        source="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001690080&type=10-Q",
        as_of="2026-12-05",
    ),
)

# --- Strategy Inc (MSTR) constants ---

STRATEGY_MNAV_SELL = 0.98   # Saylor 2026-11-19 Q&A: below 0.98x mNAV Strategy
                            # "can even sell bitcoin to buy STRC"
STRC_PAR = 100.0
# 9M 2026 10-Q cash-flow: proceeds from sale of digital assets $431,763k over
# 5 observed weekly batches (2026-05-26 to 2026-08-09).
STRATEGY_SALE_BATCH_USD = 431_763_000 / 5

# Convertible note first put dates and principal (USD). Principal amounts of
# each series confirmed in the Q3 2026 10-Q; the put-date mapping follows the
# 10-Q convertible table (same figures as the inspiration repo).
STRATEGY_PUTS: tuple[tuple[str, float], ...] = (
    ("2027-09-15", 1_010_000_000.0),
    ("2028-03-01", 2_000_000_000.0),
    ("2028-06-01", 1_500_000_000.0),
    ("2028-09-15", 800_000_000.0),
    ("2028-09-15", 603_700_000.0),
    ("2029-06-15", 800_000_000.0),
)

# Tickers to watch for new 8-K/6-K filings. All resolve in
# https://www.sec.gov/files/company_tickers.json (checked 2026-12-05).
FILING_WATCH: tuple[str, ...] = (
    "MSTR", "DJT", "NAKA", "HUT", "EMPD", "USBC", "CLSK", "XXI", "MARA",
    "RIOT", "ASST", "GME", "BMNR", "SBET", "BTBT", "BTCS", "FRMM",
)

# Median of the disclosed liquidation LTVs (0.87, 0.833, 0.952, 0.699),
# rounded. Assumption shown in the UI.
UNDISCLOSED_LIQ_LTV_DEFAULT = 0.85

# Holdings rows older than this many days are flagged stale.
STALE_DAYS = 90

# --- Event calendar ---

EVENTS: tuple[Event, ...] = (
    Event(
        "2026-11-30 16:00 ET", "MSCI",
        "Strategy and Metaplanet deleted from MSCI indexes (non-operating-company rule)",
        -1_030_000_000.0, "done",
        "https://www.reuters.com/markets/wealth/msci-removes-strategy-metaplanet-indexes-2026-11-11/",
    ),
    Event(
        "2026-12-04 evening", "Trump Media",
        "$25M margin call paid to Blockchain.com",
        None, "done",
        "https://www.coindesk.com/markets/2026/12/04/trump-media-margin-call",
    ),
    Event(
        "2026-12-07 pre-open", "Strategy",
        "Weekly 8-K: BTC bought/sold Nov 30 - Dec 6",
        None, "pending",
        "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001050446&type=8-K",
    ),
    Event(
        "2026-12-07 15:45 ET", "LETFs",
        "Daily leveraged-ETF rebalance window",
        None, "recurring",
        "https://www.volatilityshares.com/products/bitx/",
    ),
    Event(
        "2026-12-11 after close", "Nasdaq",
        "Nasdaq-100 annual reconstitution results (MSTR rank ~97)",
        -300_000_000.0, "pending",
        "https://www.nasdaq.com/market-activity/index/ndx",
    ),
    Event(
        "2026-12-21 pre-open", "Nasdaq",
        "Nasdaq-100 changes effective",
        None, "pending",
        "https://www.nasdaq.com/market-activity/index/ndx",
    ),
    Event(
        "2027-09-15", "Strategy",
        "First convertible note put: $1,010M",
        None, "pending",
        "https://www.sec.gov/Archives/edgar/data/1050446/000105044626000060/mstr-20260930.htm",
    ),
)
