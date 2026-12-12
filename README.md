# NEW-B: Post-IPO 3-Day-High Breakout Strategy

A rules-based strategy for Indian **mainboard** IPOs. It buys a fresh listing when the price rises above the highest price of its first three trading days. It exits with a 15% stop and a 15% trailing exit.

**Live dashboard:** https://4444yash.github.io/new-b-strategy/
The dashboard is updated every trading evening by GitHub Actions.

> Backtest: ₹10 lakh (Jan 2018) → about ₹3.3 Cr (Dec 2026). That is **48.3% CAGR**, with a **−14.9% max drawdown**, over 466 IPOs and 348 breakout signals.
> These are simulated results. Missed trades, slippage and a quieter IPO market make **20–30% a year** a more realistic live expectation, with losing years possible.
> This is a research project, not investment advice.

## Rules (frozen 10 Dec 2026)

| Part | Rule |
|---|---|
| Universe | Every Indian mainboard IPO. SME IPOs, InvITs and REITs are excluded (`data/manifests/sme_excluded.csv`). |
| Level | The highest high of listing day, day 2 and day 3. |
| Entry | From session 4 to session 180, a buy-stop at the level. The fill is at the level, or at the open if the stock opens above it. |
| Hard stop | 15% below the fill, intraday. A gap below the stop fills at the open. |
| Trailing exit | Sell when a close is more than 15% below the highest close since entry. |
| One shot | Each IPO is traded at most once. |
| Slots | At most 6 positions. Signals are taken first come, first served, alphabetically when they fall on the same day. |
| Size | 15% of equity × (3.92 ÷ ATR14% at entry), clipped to 5–30%. Never more than 5% of the 20-day median traded value. |
| Costs | 0.25% per side. |

Results by period:
- **2018–23 (selection period):** 46.8% CAGR.
- **2024–26 (confirmation period, not used to choose the rules):** 51.2% CAGR.

Ideas tested after the freeze, all rejected:
- QIB/subscription filters
- 36 IPO fundamentals
- Slot rules
- Early exits
- Contraction filters
- Breakeven stops
- Other stop widths

The full write-up is in `docs/NEW_B_FINAL_STRATEGY.md` (section 6b). The dashboard's Research log page summarises it.

## Live operation

| Piece | What it does |
|---|---|
| `engine/daily_run.py` | Runs after the close: IPO calendar → NSE symbol mapping → prices → frozen engine → `site/data/*.json`. Optionally sends a Telegram message. |
| `site/` | The dashboard. Static HTML/JS with Plotly charts and 13 pages (overview, orders, positions, watchlist, pipeline, performance, trades, scorecard, how it works, risk, research, glossary, system). |
| `.github/workflows/daily.yml` | Runs at 19:30 IST, Monday–Friday. On Saturday it adds `--full` to refresh the risk statistics. It commits the data and deploys `site/` to GitHub Pages. |

Data sources:
- **IPO calendar:** [ipo-cloud](https://github.com/4444yash/ipo-cloud) database (mainboard rows only).
- **Symbols and listing dates:** NSE `EQUITY_L.csv`.
- **Prices:** NSE daily bhavcopy, with Yahoo Finance as backup.

New listings are recorded in `data/manifests/live_listings.csv`, with prices in `data/ohlcv_daily_live/`. Live tracking starts on **14 Dec 2026**.

```bash
pip install -r requirements.txt
python engine/daily_run.py            # daily update (needs internet)
python engine/daily_run.py --full     # + risk statistics (slow)
python engine/daily_run.py --offline  # rebuild the dashboard JSON from local data only
python -m http.server -d site         # preview the dashboard at http://localhost:8000
```

Optional Telegram summary: add the repo secrets `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.

## Repository layout

```text
engine/
  new_b_engine.py         # the frozen rules, data loader and portfolio simulator
  daily_run.py            # daily job feeding the dashboard
  current_book.py         # open positions + watchlist printout
  sizing_study.py         # sizing comparison behind the vol-scaled choice
  fetch_new_listings.py   # one-off loader for the Sep-Dec 2026 listings
  *_test.py, *_scraper.py # post-freeze research (all rejected), IPO data scrapers
data/
  ohlcv_daily*/           # daily OHLCV per stock (base files + Yahoo extensions + live updates)
  benchmarks/             # Nifty 50 / 500 / Midcap 50 / Smallcap 250
  manifests/              # universe lists, SME exclusions, live listings
  ipo_meta/               # NSE subscription + Chittorgarh IPO facts (research)
  ipo_calendar/           # cached ipo-cloud calendar and NSE equity list
site/                     # dashboard (index.html, assets/, data/*.json)
docs/                     # NEW_B_FINAL_STRATEGY.md, new_b_strategy_specification.md
results/                  # outputs of the research tests
research_archive/         # earlier research, incl. the archived W1-close/Supertrend strategy
deployment/               # old FastAPI scanner for the archived strategy (not used by NEW-B)
```

## Archived strategy

The earlier Week-1-close + Supertrend strategy (`MB-IPO-W1-CLOSE-HYBRID-ST-LOW10`) was replaced on 10 Dec 2026. Its engine, results, docs and original README are in `research_archive/base_w1close_supertrend/`.
