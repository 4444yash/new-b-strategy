# Post-IPO 3-Day-High Breakout Strategy (`MB-IPO-D3H-STOP-PCT15`, "NEW-B")

**Main strategy since 2026-12-10.** The previous Week-1-close / Supertrend strategy (`MB-IPO-W1-CLOSE-HYBRID-ST-LOW10`) is archived in `research_archive/base_w1close_supertrend/` (its engine, results and docs, moved unchanged). Its scripts resolve paths relative to their folder, so the data paths need adjusting before rerunning them. `deployment/` still runs the archived rules.

## Core Strategy Rules (NEW-B)

1. **Universe:** Mainboard Indian IPOs (461: the manifest stocks with price files, plus 29 added from Yahoo (`data/manifests/added_from_yahoo.csv`), 50 Jul–Sep 2026 listings (`data/manifests/oos_2026h2_listings.csv`) and 31 Sep–Dec 2026 listings (`data/manifests/oos_2026q4_listings.csv`, fetched with `engine/fetch_new_listings.py`)). Entry only within 180 sessions of listing. Frozen result: 47.65% CAGR, −14.9% max drawdown (`results/new_b_final_metrics.txt`). The 62 SME/InvIT listings in `data/manifests/sme_excluded.csv` are excluded.
2. **Base:** the highest high of the listing day, day 2 and day 3.
3. **Entry:** from day 4, a buy-stop at that level. The fill is at the level, or at the open if the stock opens above it.
4. **Initial stop:** 15% below the fill (intraday; a gap below fills at the open).
5. **Trailing exit:** sell at the close when the close is below 85% of the highest close since entry.
6. **Sizing (recommended):** vol-scaled. Base 15% of equity x (3.92 / entry ATR14%), clipped to 5-30%, max 6 positions, and never more than 5% of the 20-day median traded value.

**Final strategy document (rules, routine, all metrics): `docs/NEW_B_FINAL_STRATEGY.md`.** Sizing-study detail: `docs/new_b_strategy_specification.md`. Research scripts: `research_archive/new_b_research/`.

```bash
python engine/new_b_engine.py
python engine/sizing_study.py
```

---

## Live operation (Phase 1): daily job + dashboard

- `engine/daily_run.py` runs after each close:
  1. It takes new mainboard IPOs from the ipo-cloud database (github.com/4444yash/ipo-cloud).
  2. It maps each one to its NSE symbol using NSE's EQUITY_L list.
  3. Prices come from the NSE bhavcopy, with Yahoo Finance as backup.
  4. It runs the frozen engine and writes `site/data/*.json`.
  - New listings are recorded in `data/manifests/live_listings.csv`, with prices in `data/ohlcv_daily_live/`.
  - Flags:
    - `--full` also recomputes the risk statistics (weekly).
    - `--offline` rebuilds the JSON from local data only.
- `site/` is the dashboard: 13 pages, Plotly charts, light/dark mode, a table view for every chart.
  - To preview locally: `python -m http.server -d site`, then open http://localhost:8000.
- `.github/workflows/daily.yml` runs the job at 19:30 IST on weekdays and runs `--full` on Saturdays. It then commits the data and deploys `site/` to GitHub Pages.
- Optional Telegram summary: add the repo secrets `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
- Live tracking starts on 14 Dec 2026 (`LIVE_START`). From that date, signals feed the dashboard's live scorecard.

## Archived strategy README (for reference)

### (archived) Post-IPO Opening-Week Breakout Strategy (`MB-IPO-W1-CLOSE-HYBRID-ST-LOW10`)

This folder is a self-contained repository for the **Indian Mainboard Post-IPO Breakout Strategy**, organizing all strategy code, normalized OHLCV data across 10 cohorts (2018–2026), unified symbol manifests, verified backtest results, specifications, and production deployment files.

---

## Directory Structure

```text
new_strategy/
├── README.md                          # This guide
├── engine/                            # Core strategy engine & primary runners
│   ├── production_strategy_engine.py  # Frozen strategy logic (W1 Friday Close + Hybrid Trailing Exit)
│   ├── combine_all_10_cohorts.py      # Combines all 10 cohorts into master 325-trade ledger + MC sim
│   ├── export_cohort_json.py          # Exports cohort summary + trades JSON for dashboard
│   ├── sim_fixed_10k.py               # Fixed Rs 10,000/trade on Rs 1,60,000 capital simulation
│   ├── plot_capital_usage.py          # Capital deployment time series & visualization
│   └── test_partial_15_clean.py       # 50% profit-booking @ +15% audit across all 325 trades
├── data/
│   ├── ohlcv_daily/                   # 417 normalized daily OHLCV CSVs (<SYMBOL>.csv)
│   ├── ohlcv_weekly/                  # 201 normalized weekly OHLCV CSVs (<SYMBOL>.csv)
│   ├── benchmarks/                    # nifty50.csv, nifty500.csv
│   └── manifests/
│       ├── master_symbol_manifest.json# Unified JSON mapping all 468 symbols, cohorts, caches & trades
│       ├── master_symbol_universe.csv # Tabular CSV version of master symbol universe
│       ├── stock_manifest.json        # Original IS manifest
│       ├── oos_manifest.json          # Original OOS1 manifest
│       └── cohort_status/             # Per-cohort symbol resolution status CSVs
├── results/
│   ├── master_all_325_ipo_trades.csv  # Authoritative 325-trade ledger across all 10 cohorts (2018–2026)
│   ├── cohort_summary_10_cohorts.csv  # Clean cohort-by-cohort + combined performance metrics
│   ├── historical_cohort_data.json    # JSON payload used by the web dashboard
│   ├── simulation_results.json        # 5-slot portfolio & Monte Carlo metrics
│   ├── capital_usage_daily.csv        # Daily deployed capital & open slot count (2018–2026)
│   ├── capital_usage_chart.png        # Capital utilization plot
│   ├── partial_15_clean.csv           # Partial profit-booking (+15%) trade-by-trade evaluation
│   ├── partial_profit_50pct_comparison.csv
│   ├── partial_50_trade_deltas.csv
│   └── cohort_breakdowns/             # Individual cohort breakdown CSVs
├── docs/
│   ├── final_production_strategy_report.md
│   ├── master_ipo_breakout_strategy_specification.md
│   ├── final_production_report_content.txt
│   └── audit_tables/                  # Detailed breakout candle, winner & loser audit tables
├── deployment/                        # Self-contained FastAPI + GitHub Actions deployment package
│   ├── MIGRATION_GUIDE.md
│   ├── ipo_breakout_scanner.py
│   ├── app_routes_snippet.py
│   ├── templates/breakouts.html
│   └── data/historical_cohort_data.json
└── research_archive/                  # Preserved R&D artifacts for full reproducibility
    ├── scripts/                       # Exploratory, audit & parameter-sweep scripts
    ├── intermediate_csvs/             # Earlier iteration CSVs
    └── raw_caches/                    # Original 11 raw cohort cache directories
```

---

## Core Strategy Rules (Frozen)

1. **Universe:** Mainboard Indian IPOs.
2. **Reference Anchor:** Closing price of the **First Trading Week (Week 1 Friday Close)**.
3. **Breakout Entry Signal:** First daily candle from Week 2 onward closing above Week 1 Friday Close with `>= 20%` of its real candle body above the reference price (`(close - ref) / (close - open) >= 0.20`). Enter at next trading day **Open**.
4. **Initial Hard Stop:** `15%` below Entry Price (monitored intraday / gap open).
5. **Hybrid Trailing Stop (Evaluated on Daily Close):** `max(Daily Supertrend(10, 3.0), Trailing 10-Day Lowest Low)`.

---

## Quick Verification Commands

```bash
python new_strategy/engine/sim_fixed_10k.py
python new_strategy/engine/test_partial_15_clean.py
python new_strategy/engine/export_cohort_json.py
```
