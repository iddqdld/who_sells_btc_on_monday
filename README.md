# who_sells_btc_on_monday

Measures the rule-driven BTC and ETH sell flow from Strategy (MSTR), other treasury companies (DATs, miners) and ETFs, in three tiers: `forced`, `policy`, `estimated`.

## Run

```sh
uv venv .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python cli.py              # Monday table at live prices
.venv/bin/python cli.py --btc 40000  # scenario price
.venv/bin/streamlit run main.py      # dashboard
```

## Environment

- `FIRECRAWL_API_KEY`: needed for ETF flows (Farside) and ETH treasuries (DefiLlama).
- `SEC_USER_AGENT`: optional user agent for sec.gov requests.

Research tool, not investment advice.
