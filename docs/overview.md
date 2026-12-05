# who_sells_btc_on_monday

## What and why

BTC fell from $126k (Oct 2025) to about $43k (Dec 2026). This project measures the BTC and ETH sell flow that rules force or permit on the next US trading day. The sellers are Strategy (MSTR), other treasury companies (DATs) and miners, and ETFs (spot, leveraged crypto, leveraged MSTR and BMNR). For a scenario price, the engine turns each actor's rules (loan covenants, prospectus rebalancing, stated sell policies) into a flow in USD and coins.

## Parts and data flow

```
data.py (curated rules, each with source + as_of)
sources.py (feeds, cache, parsers) -> Snapshot -> model.py (pure engine) -> cli.py / main.py (Streamlit)
```

- `data.py`: leveraged ETFs, loans, sell policies, events, Strategy constants.
- `sources.py`: CoinGecko, Strategy API, Nasdaq, tnorth, DefiLlama and Farside (Firecrawl), ethwatch, SEC EDGAR. Responses are cached in `.cache/`.
- `model.py`: LETF rebalance, loan status, ETF flow regression, Strategy mNAV trigger, policy triggers, price ladder.

## Contracts

- `flow_usd < 0` is selling. `flow_coins` is NaN for MSTR and BMNR rows (USD of stock).
- Three tiers: `forced` (contract or prospectus), `policy` (stated company rule), `estimated` (statistics or an assumed covenant).
- Every curated number has a `source` and an `as_of`. A number that the primary source does not show is `None`.
- `load_snapshot()` never raises. Each failed source becomes a status row.

## Commands

```sh
uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python cli.py --btc 40000
.venv/bin/streamlit run main.py
.venv/bin/python -m pytest -q
```

## Current state

- 13 unit tests pass (engine and parsers).
- The CLI and the dashboard run on live data.
- ETF flow estimates and ETH holders need `FIRECRAWL_API_KEY`. Without it, these rows show the error and a zero flow.
- Several covenants are not disclosed. See the open gaps in the research record.

## How to read this site

- [Research record](pages/docs-research-rules.html): the rules, numbers and sources.
- Code map: each module and its public API.
- Commit history: what each commit changed.
