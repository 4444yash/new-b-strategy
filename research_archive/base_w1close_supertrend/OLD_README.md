# Archived README of the Week-1-close / Supertrend strategy (replaced by NEW-B on 2026-12-10)

Paths below refer to the layout before archiving; the files now live in this folder.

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
