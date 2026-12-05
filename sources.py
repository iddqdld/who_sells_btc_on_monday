"""Network fetch layer: cached getters, pure parsers, and the Snapshot loader."""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable
from zoneinfo import ZoneInfo

import pandas as pd
import requests

from data import FILING_WATCH, LEVERAGED_ETFS

import socket
import urllib3.util.connection

# WSL2 has no IPv6 route; urllib3 tries AAAA first and waits for its timeout. Use IPv4 only.
urllib3.util.connection.allowed_gai_family = lambda: socket.AF_INET
CACHE_DIR = Path(__file__).parent / ".cache"
BROWSER_UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")
CG = "https://api.coingecko.com/api/v3"
NY = ZoneInfo("America/New_York")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def cached_text(key: str, ttl_s: int, fetch: Callable[[], str]) -> tuple[str, str, bool]:
    """Return (text, fetched_at_iso, stale). Fresh cache is returned as is.
    On fetch error, an old cache entry is returned with stale=True; with no cache the error is raised."""
    path = CACHE_DIR / (hashlib.sha1(key.encode()).hexdigest() + ".json")
    old = json.loads(path.read_text()) if path.exists() else None
    if old:
        age = datetime.now(timezone.utc) - datetime.fromisoformat(old["fetched_at"])
        if age.total_seconds() < ttl_s:
            return old["text"], old["fetched_at"], False
    try:
        text = fetch()
    except Exception:
        if old:
            return old["text"], old["fetched_at"], True
        raise
    CACHE_DIR.mkdir(exist_ok=True)
    rec = {"fetched_at": _now_iso(), "text": text}
    path.write_text(json.dumps(rec))
    return text, rec["fetched_at"], False


def _get(url: str, ua: str = BROWSER_UA) -> str:
    r = requests.get(url, headers={"User-Agent": ua, "Accept": "application/json, text/plain, */*"}, timeout=30)
    r.raise_for_status()
    return r.text


def _get_json(url: str, ttl_s: int, ua: str = BROWSER_UA) -> tuple[dict, str, bool]:
    text, at, stale = cached_text(url, ttl_s, lambda: _get(url, ua))
    return json.loads(text), at, stale


def _sec_ua() -> str:
    return os.environ.get("SEC_USER_AGENT", "btc-tradfi-flow research contact@example.com")


def firecrawl_markdown(url: str, ttl_s: int) -> tuple[str, str, bool]:
    def fetch() -> str:
        key = os.environ.get("FIRECRAWL_API_KEY")
        if not key:
            raise RuntimeError("FIRECRAWL_API_KEY is not set")
        r = requests.post(
            "https://api.firecrawl.dev/v2/scrape",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"url": url, "formats": ["markdown"], "onlyMainContent": True},
            timeout=90,
        )
        r.raise_for_status()
        return r.json()["data"]["markdown"]
    return cached_text("firecrawl:" + url, ttl_s, fetch)


# ---------- parsers (pure) ----------

def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


_TICKER = re.compile(r"^[A-Z]{3,5}$")
_DATE = re.compile(r"^\d{2} [A-Z][a-z]{2} \d{4}$")


def _farside_value(cell: str) -> float:
    cell = cell.replace(",", "").replace("\\*", "").replace("*", "").strip()
    if cell in ("", "-"):
        return float("nan")
    if cell.startswith("(") and cell.endswith(")"):
        return -float(cell[1:-1])
    return float(cell)


def parse_farside(md: str) -> pd.DataFrame:
    """Farside flow table (US$m) → DataFrame indexed by date, one column per ticker plus Total."""
    header: list[str] | None = None
    rows: dict[pd.Timestamp, list[float]] = {}
    for line in md.splitlines():
        if not line.startswith("|"):
            continue
        cells = _cells(line)
        if header is None:
            names = [c for c in cells[1:] if c]
            if names and all(_TICKER.match(c) or c == "Total" for c in names):
                header = [c or "Total" for c in cells[1:]]
            continue
        if _DATE.match(cells[0]) and len(cells) - 1 == len(header):
            d = pd.Timestamp(datetime.strptime(cells[0], "%d %b %Y"))
            rows[d] = [_farside_value(c) for c in cells[1:]]
    if header is None:
        raise ValueError("Farside header row not found")
    return pd.DataFrame.from_dict(rows, orient="index", columns=header).sort_index()


_DL_ROW = re.compile(r"^\[(?P<name>[^\]]+)\]\(https://defillama\.com/digital-asset-treasury/(?P<t>[^)]+)\)$")


def _amount(s: str) -> float:
    m = re.match(r"^([\d.,]+)\s*([km]?)", s.strip())
    if not m:
        return float("nan")
    return float(m.group(1).replace(",", "")) * {"": 1, "k": 1e3, "m": 1e6}[m.group(2)]


def parse_defillama(md: str) -> pd.DataFrame:
    """DefiLlama ETH treasuries table → company, ticker, eth_held, mnav, as_of."""
    out = []
    for line in md.splitlines():
        if not line.startswith("|"):
            continue
        c = _cells(line)
        m = _DL_ROW.match(c[0])
        if not m or len(c) < 10:
            continue
        try:
            mnav = float(c[5])
        except ValueError:
            mnav = float("nan")
        try:
            as_of = datetime.strptime(c[9], "%b %d, %Y").date()
        except ValueError:
            as_of = None
        out.append({"company": m["name"], "ticker": m["t"], "eth_held": _amount(c[1]),
                    "mnav": mnav, "as_of": as_of})
    return pd.DataFrame(out, columns=["company", "ticker", "eth_held", "mnav", "as_of"])


# ---------- fetchers ----------

def spot_prices() -> dict:
    j, at, _ = _get_json(f"{CG}/simple/price?ids=bitcoin,ethereum&vs_currencies=usd&include_last_updated_at=true", 60)
    ts = datetime.fromtimestamp(j["bitcoin"]["last_updated_at"], timezone.utc).isoformat()
    return {"BTC": float(j["bitcoin"]["usd"]), "ETH": float(j["ethereum"]["usd"]), "as_of": ts}


def daily_closes(coin_id: str) -> pd.Series:
    j, _, _ = _get_json(f"{CG}/coins/{coin_id}/market_chart?vs_currency=usd&days=365&interval=daily", 6 * 3600)
    s = pd.Series({pd.Timestamp(ms, unit="ms"): p for ms, p in j["prices"]})
    s = s[(s.index.hour == 0) & (s.index.minute == 0)]  # drop the trailing intraday point
    s.index = (s.index - pd.Timedelta(days=1)).normalize()  # 00:00 of D+1 is the close of D
    return s[~s.index.duplicated(keep="last")].sort_index()


def hourly_prices(coin_id: str) -> pd.Series:
    j, _, _ = _get_json(f"{CG}/coins/{coin_id}/market_chart?vs_currency=usd&days=7", 900)
    return pd.Series({pd.Timestamp(ms, unit="ms", tz="UTC"): p for ms, p in j["prices"]}).sort_index()


def strategy_kpis() -> dict:
    j, _, _ = _get_json("https://api.strategy.com/btc/bitcoinKpis", 900)
    k = dict(j["results"])
    k["timestamp"] = j.get("timestamp")
    return k


def _usd(s: str) -> float:
    return float(s.replace("$", "").replace(",", ""))


def nasdaq_price(symbol: str, assetclass: str) -> tuple[float, str]:
    j, _, _ = _get_json(f"https://api.nasdaq.com/api/quote/{symbol}/info?assetclass={assetclass}", 900)
    p = j["data"]["primaryData"]
    return _usd(p["lastSalePrice"]), p["lastTradeTimestamp"]


def nasdaq_market_cap(symbol: str) -> float:
    j, _, _ = _get_json(f"https://api.nasdaq.com/api/quote/{symbol}/summary?assetclass=etf", 3600)
    return _usd(j["data"]["summaryData"]["MarketCap"]["value"])


def btc_treasuries() -> pd.DataFrame:
    j, _, _ = _get_json("https://tnorth.com/tools/treasury-tracker/data.json", 6 * 3600)
    cols = ["company", "ticker", "btc_held", "market_cap_usd", "source_url", "as_of"]
    df = pd.DataFrame(j["rows"])[cols]
    df["as_of"] = pd.to_datetime(df["as_of"]).dt.date
    return df


def eth_treasuries() -> pd.DataFrame:
    md, _, _ = firecrawl_markdown("https://defillama.com/digital-asset-treasuries/ethereum", 12 * 3600)
    return parse_defillama(md)


FARSIDE = {"BTC": "https://farside.co.uk/bitcoin-etf-flow-all-data/",
           "ETH": "https://farside.co.uk/ethereum-etf-flow-all-data/"}


def etf_flows(asset: str) -> pd.DataFrame:
    md, _, _ = firecrawl_markdown(FARSIDE[asset], 3 * 3600)
    return parse_farside(md)


def eth_exit_queue() -> dict:
    j, at, _ = _get_json("https://data.ethwatch.org/snapshot.json", 3600)
    st = j["staking"]
    as_of = (((j.get("meta") or {}).get("metrics") or {}).get("staking") or {}).get("exitQueueEth", {}).get("asOf")
    return {"exit_queue_eth": float(st["exitQueueEth"]),
            "exit_wait_days": float(st["exitWaitEpochs"]) * 6.4 / 1440,
            "as_of": as_of or at}


def recent_8k(tickers: tuple[str, ...] = FILING_WATCH, days: int = 7) -> pd.DataFrame:
    tmap, _, _ = _get_json("https://www.sec.gov/files/company_tickers.json", 7 * 86400, _sec_ua())
    ciks = {v["ticker"]: int(v["cik_str"]) for v in tmap.values()}
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).date().isoformat()
    out = []
    for t in tickers:
        cik = ciks.get(t)
        if cik is None:
            continue
        sub, _, _ = _get_json(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", 3600, _sec_ua())
        r = sub["filings"]["recent"]
        for form, fd, acc, doc in zip(r["form"], r["filingDate"], r["accessionNumber"], r["primaryDocument"]):
            if form in ("8-K", "6-K") and fd >= cutoff:
                url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{doc}"
                out.append({"ticker": t, "form": form, "filing_date": fd, "url": url})
    return pd.DataFrame(out, columns=["ticker", "form", "filing_date", "url"])


# ---------- snapshot ----------

def last_us_close(now: datetime) -> datetime:
    """Last weekday 16:00 America/New_York strictly before now (holidays ignored)."""
    t = now.astimezone(NY).replace(hour=16, minute=0, second=0, microsecond=0)
    while t >= now or t.weekday() >= 5:
        t -= timedelta(days=1)
    return t


def price_at(series: pd.Series, when: datetime) -> float:
    return float(series[series.index <= when].iloc[-1])


@dataclass
class Snapshot:
    btc_spot: float
    eth_spot: float
    btc_ref: float
    eth_ref: float
    ref_time: str
    btc_closes: pd.Series
    eth_closes: pd.Series
    strategy: dict | None = None
    mstr_price: float | None = None
    strc_price: float | None = None
    letf_aum: dict[str, float] = field(default_factory=dict)
    btc_holders: pd.DataFrame = field(default_factory=pd.DataFrame)
    eth_holders: pd.DataFrame = field(default_factory=pd.DataFrame)
    btc_etf_flows: pd.DataFrame | None = None
    eth_etf_flows: pd.DataFrame | None = None
    exit_queue: dict | None = None
    filings: pd.DataFrame | None = None
    status: list[dict] = field(default_factory=list)


def load_snapshot() -> Snapshot:
    status: list[dict] = []

    def run(name: str, fn: Callable, default=None):
        try:
            v = fn()
            status.append({"source": name, "ok": True, "fetched_at": _now_iso(), "error": ""})
            return v
        except Exception as e:  # each source fails alone; the UI shows the error
            status.append({"source": name, "ok": False, "fetched_at": _now_iso(), "error": f"{type(e).__name__}: {e}"})
            return default

    nan = float("nan")
    spot = run("coingecko spot", spot_prices, {"BTC": nan, "ETH": nan})
    ref_t = last_us_close(datetime.now(timezone.utc))
    btc_h = run("coingecko btc hourly", lambda: hourly_prices("bitcoin"))
    eth_h = run("coingecko eth hourly", lambda: hourly_prices("ethereum"))
    letf_aum = {}
    for e in LEVERAGED_ETFS:
        v = run(f"nasdaq {e.ticker} cap", lambda t=e.ticker: nasdaq_market_cap(t))
        if v is not None:
            letf_aum[e.ticker] = v
    mstr = run("nasdaq MSTR", lambda: nasdaq_price("MSTR", "stocks"))
    strc = run("nasdaq STRC", lambda: nasdaq_price("STRC", "stocks"))
    return Snapshot(
        btc_spot=spot["BTC"], eth_spot=spot["ETH"],
        btc_ref=price_at(btc_h, ref_t) if btc_h is not None else nan,
        eth_ref=price_at(eth_h, ref_t) if eth_h is not None else nan,
        ref_time=ref_t.isoformat(),
        btc_closes=run("coingecko btc daily", lambda: daily_closes("bitcoin"), pd.Series(dtype=float)),
        eth_closes=run("coingecko eth daily", lambda: daily_closes("ethereum"), pd.Series(dtype=float)),
        strategy=run("strategy kpis", strategy_kpis),
        mstr_price=mstr[0] if mstr else None,
        strc_price=strc[0] if strc else None,
        letf_aum=letf_aum,
        btc_holders=run("tnorth btc treasuries", btc_treasuries, pd.DataFrame()),
        eth_holders=run("defillama eth treasuries", eth_treasuries, pd.DataFrame()),
        btc_etf_flows=run("farside btc", lambda: etf_flows("BTC")),
        eth_etf_flows=run("farside eth", lambda: etf_flows("ETH")),
        exit_queue=run("ethwatch exit queue", eth_exit_queue),
        filings=run("sec 8-K", recent_8k),
        status=status,
    )
