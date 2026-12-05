# Rules of conduct: who must sell BTC and ETH on Monday 2026-12-07

All values were read on 2026-12-05 unless a different date is given. "Unconfirmed" means that a secondary source states the number but the primary source check did not show it. The code stores `None` for these numbers.

## 1. Monday timeline (ET)

| Time | Event | Source |
|---|---|---|
| Fri 18:00 | Cutoff for cash redemption orders with Monday trade date. The Monday cash-redemption size is fixed now. The trust sells BTC through Coinbase Prime on trade date. | [SEC 34-103406](https://www.sec.gov/files/rules/sro/nasdaq/2025/34-103406.pdf) |
| Weekend | Crypto lenders call margin 24/7. Trump Media paid a $25M margin call on Fri evening (2026-12-04). CME crypto futures trade 24/7 since 2026-05-29: no CME gap. | CoinDesk 2026-12-04 |
| Mon pre-open | Strategy weekly 8-K (BTC bought or sold Nov 30 to Dec 6). | [SEC EDGAR](https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001050446&type=8-K) |
| 09:30 | US open. DAT equities and ETF shares reprice. | |
| 15:45-16:00 | Daily rebalance of leveraged ETFs. | |
| 15:59 | In-kind redemption cutoff. The AP chooses how and when to sell the BTC it gets (34-103406 p.10). | |
| 16:00 | NAV on CME CF BRRNY. Fri 2026-12-04 close: $48,237.42. | CF Benchmarks |

## 2. Spot ETFs

- US spot BTC ETFs hold 1,172,864 BTC (cryptoetf.today, 2026-12-04). IBIT holds 720,683.53 BTC (iShares holdings file, 2026-12-03).
- Farside BTC flows (US$m): Nov 30 -423.5; Dec 1 -314.4; Dec 2 +190.2; Dec 3 -715.6; Dec 4 -535.7. November 2026: -$6.2B, a record month. [Farside](https://farside.co.uk/bitcoin-etf-flow-all-data/)
- Farside ETH flows (US$m): Nov 30 -130.7; Dec 1 -0.5; Dec 2 -8.2; Dec 3 -155.3; Dec 4 -70.0. US ETH ETFs hold 5,078,566 ETH; 33.1% is staked. [Farside](https://farside.co.uk/ethereum-etf-flow-all-data/)
- Mechanics: cash orders close at 18:00 ET on the prior business day. In-kind orders close at 15:59 ET on trade date. For a cash redemption the trust sells. For an in-kind redemption the AP sells when it chooses. The trust does not trade for its own account (IBIT prospectus p.4).
- Flow and price: flows follow price. Correlation of flow with same-day return is 0.41, with the prior 5-day return 0.54, with the next 5 days 0.03 (DWF Labs, to 2026-10-16). $100M net creation goes with +53.2 bp on the same day (Lim, SSRN 6592830).
- Cost basis: average holder cost is $80,037 (cryptoetf.today, 2026-12-04). At $43k-48k all ETF holders are at a loss on average.
- Basis trade: leveraged funds' CME net short was 1,084 contracts (about 5,420 BTC) on 2026-11-24, the lowest since Jan 2023 (CFTC TFF). About 40% of November outflows were basis unwind. The remaining outflows are more directional.
- ETH staking: ETHB keeps a 5-30% unstaked sleeve. The validator exit queue was 692,387 ETH with a wait of about 12 days ([ethwatch](https://data.ethwatch.org/snapshot.json), 2026-12-05). Staked ETH cannot reach the market on Monday.

The model (`model.fit_flow_model`) regresses the daily Farside total on the same-day and prior-day return over the last 250 sessions and predicts Monday from the scenario return. This is the `estimated` tier.

## 3. Leveraged ETFs

A daily-reset fund with leverage $L$ and assets $A$ must trade

$$F = L (L - 1) A r$$

where $r$ is the underlying return of the day (Barbon, Beckmeyer, Buraschi, Moerke, eq. 6). For $L = 2$ and $L = -2$ the trade is a sell when $r < 0$. A 1x fund (BITO) does not rebalance.

Funds in the model: BITX, BITU, SBIT, BITI (BTC); ETHU, ETHT, ETHD (ETH); MSTU, MSTX, MSTP, MSTZ, SMST (MSTR); BMNU, BMNG (BMNR). Excluded: BITO (1x), MSTW (weekly reset), MST (no daily target), SBTU (inactive since 2026-11-03). BTC and ETH funds hedge with CME futures or swaps, not spot. The app reads AUM live as Nasdaq market cap (BITX matched the issuer AUM within 0.2% on 2026-12-04).

## 4. Strategy (MSTR)

- 852,500 BTC, cost $64.30B, average $75,424 ([8-K 2026-11-30](https://www.sec.gov/Archives/edgar/data/1050446/000119312526480940/mstr-20261130.htm)). USD Reserve $3.71B and USD cash $0.81B on 2026-11-29.
- Strategy API (2026-12-05): mNAV 1.032, amplification 1.655, USD reserve = 39.4 months of dividends, annual dividends $1.378B.
- Debt: no BTC-backed debt and no LTV covenant. The converts are senior unsecured. First put: 2027-09-15, $1,010M.
- Sell rule: Saylor, 2026-11-19: below 0.98x mNAV Strategy "can even sell bitcoin to buy STRC" ([news coverage](https://cryptonews.net/news/bitcoin/33782807/)). STRC closed at $87.14 on 2026-12-04, below the $100 par. The model triggers the `policy` row when the scenario mNAV < 0.98 and STRC < $100, with a size of one observed weekly batch.
- Observed: 2026 sale proceeds $431.763M ([10-Q Q3 2026](https://www.sec.gov/Archives/edgar/data/1050446/000105044626000060/mstr-20260930.htm)), in 5 batches from May 26 to Aug 9 (batch detail unconfirmed). Batch size = $86.35M.
- Board policy (8-K 2026-06-29, summary only, unconfirmed wording): sales only to fund the USD Reserve, to pay dividends and interest, or to buy back MSTR or its credit securities.
- Index: MSCI removed Strategy and Metaplanet at the 2026-11-30 close (Strategy estimate: about $1.03B of MSTR already sold). Nasdaq-100 annual results come after the close on 2026-12-11, effective 2026-12-21. A deletion is about $0.3B (estimate).

## 5. BTC treasury companies and miners

### Loans

| Borrower | Lender | Principal | Collateral | Initial / call / liquidation LTV | Cure | Source |
|---|---|---|---|---|---|---|
| Trump Media | Blockchain.com | $200M; $25M cash posted 2026-12-04 (CoinDesk, unconfirmed) | 4,538 BTC (derived: $200M / (0.74 × $59,551.73)) | 0.74 / - / not stated | - | [DJT 8-K](https://www.sec.gov/Archives/edgar/data/1849635/000143774926038691/djt20261201_8k.htm) |
| Trump Media | Coinbase | $250M, collar, matures 2027-09-27 | 5,998 BTC (derived at 0.70) | 0.70 / - / not stated | - | same |
| Nakamoto | Kraken | 165M USDT | not in exhibit | - | - | [NAKA ex99-1](https://www.sec.gov/Archives/edgar/data/1946573/000149315226051437/ex99-1.htm) |
| Hut 8 | FalconX | $200M | 4,850 BTC | 0.699 / 0.769 / 0.952 | 24 h | [HUT 10-Q](https://www.sec.gov/Archives/edgar/data/1964789/000119312526446146/hut-20260930.htm) |
| Empery Digital | Two Prime | $35.0M | 765 BTC | 0.575 / 0.654 / 0.699 | 12 h | [EMPD 10-Q](https://www.sec.gov/Archives/edgar/data/1829794/000168316826008381/empery_i10q-093026.htm) |
| US Bitcoin Corp | Kraken | $21.0M | coins not stated ($40.1M fair value) | 0.667 / 0.769 / 0.833 | 24 h | [USBC 10-Q](https://www.sec.gov/Archives/edgar/data/1074828/000107482826000107/usbc-20260930.htm) |
| CleanSpark | Coinbase Prime | $200M | unconfirmed | - | - | CLSK 10-K |
| Twenty One | secured converts | $486.5M | 16,116 BTC, static | - | - | [XXI 10-Q](https://www.sec.gov/Archives/edgar/data/2070457/000162828026073570/xxi-20260930.htm) |
| Metaplanet | undisclosed | up to $800M facility; drawn amount unconfirmed | not disclosed | - | - | bitcointreasuries.net |

For a price-triggered loan with no disclosed liquidation LTV, the model uses the dashboard slider (default 0.85, the rounded median of the disclosed levels). These rows are in the `estimated` tier. MARA and Riot repaid their BTC-backed loans; Semler retired its loan on 2026-01-27. GameStop pledged 4,709 of 4,710 BTC as covered-call collateral at Coinbase; the counterparty may rehypothecate or sell them (not modeled).

### Stated sell policies

| Actor | Rule | Model |
|---|---|---|
| Metaplanet | Principle 9: may sell about 15% of group BTC in stages; proceeds to buybacks when mNAV < 1, MERCURY redemption, preferreds, BTC rebuy. 44,000 BTC → capacity 6,600 BTC. ([disclosure](https://metaplanet.jp/disclosure-pdf/140120261204591921.pdf)) | `mnav_below` 1.0; timing not stated |
| Trump Media | Will "actively seek opportunities to convert unencumbered bitcoin to cash" (8-K 2026-12-01). | `always`; capacity unconfirmed |
| MARA | Treasury policy permits sales; 40,581 BTC sold YTD (10-Q Q3 2026). | `always`; pace unconfirmed |
| Riot | Expects to keep selling substantially all mined BTC (10-Q Q3 2026). | `always`; capacity 2,418 |

Listed companies sold 108,247 BTC (about $8.08B) in 2026 through Nov 10; MARA and Riot were 56% (crypto.news 2026-11-20). Strive (43,452 BTC, no debt) has no stated sell policy.

## 6. ETH treasury companies

- BitMine: 6,093,204 ETH (2026-11-29), 85.8% staked, no ETH-backed debt, "5% of supply" cap. No forced flow.
- SharpLink: about 889k ETH, no debt. Its $1.5B buyback has no link to ETH sales.
- Bit Digital: Galaxy MLA. It sold 29,825 ETH on 2026-11-15..23 to repay Galaxy. Loan figures unconfirmed.
- BTCS: sold 27,300 ETH on 2026-11-20 to repay Aave. Loan figures unconfirmed.
- Forum Markets: Equities First loan (title transferred); sold ETH for buybacks below NAV. Figures unconfirmed.
- FG Nexus sold all ETH before 2026-06-30; DefiLlama still shows 39,480 ETH (stale).

## 7. Index events

| When | Event | Estimated flow |
|---|---|---|
| 2026-11-30 close | MSCI deletes Strategy and Metaplanet | -$1.03B MSTR (done) |
| 2026-12-11 after close | Nasdaq-100 annual results (MSTR rank about 97) | -$0.3B if deleted |
| 2026-12-21 pre-open | Nasdaq-100 changes effective | |

## 8. Data sources and staleness

| Data | Source | Note |
|---|---|---|
| Spot, daily and hourly prices | CoinGecko | keyless |
| Strategy KPIs | api.strategy.com | issuer data |
| LETF AUM, MSTR, STRC | Nasdaq quote API | last close |
| BTC holders | [tnorth data.json](https://tnorth.com/tools/treasury-tracker/data.json) | 45 cited rows with `as_of`; publisher is Strive |
| ETH holders | DefiLlama page via Firecrawl | per-row update date; rows older than 90 days are flagged |
| ETF flows | Farside via Firecrawl | plain HTTP gets 403 |
| ETH exit queue | ethwatch | |
| Filings | SEC EDGAR submissions | 8-K and 6-K, last 7 days |

CoinGecko treasury endpoints have no as-of date and keep stale rows, so the app does not use them. Aggregator ETF AUM after the crash is stale, so the app does not use it.

## 9. Open gaps

Covenant levels for Metaplanet's facility, Twenty One's converts, CleanSpark, Trump Media's Coinbase loan and Nakamoto's Kraken loan. Metaplanet collateral coins. Confirmed Bit Digital, BTCS and Forum Markets loan terms. MARA and Riot weekly sell pace. BSTR (CEPO) as-of and debt. AUM for BMNZ.
