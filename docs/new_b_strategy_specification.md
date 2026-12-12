# NEW-B: Mainboard Post-IPO 3-Day-High Breakout (`MB-IPO-D3H-STOP-PCT15`)

Status: main strategy since 2026-12-10. It replaces the Week-1-close / Supertrend strategy, which is archived in `research_archive/base_w1close_supertrend/`.

## Rules

| | |
|---|---|
| Universe | Mainboard IPOs listed from June 2017 on (`data/manifests/master_symbol_universe.csv`). 62 listings in `data/manifests/sme_excluded.csv` are excluded: 60 SME listings (every daily volume over the first 60 bars is a multiple of a fixed lot), 1 InvIT (INDUSINVIT) and 1 more SME (LGHL). That leaves 352 IPOs. Every remaining file's first bar matches the listing date on Yahoo Finance. |
| Base | LEVEL = the highest high of the listing day, day 2 and day 3. |
| Entry | From day 4, keep a buy-stop resting at LEVEL. The fill is at LEVEL, or at the open if the stock opens above it. There is no deadline, but see the open questions below. |
| Initial stop | 15% below the fill, intraday. A gap below the stop fills at the open. The stop is active from the fill bar. |
| Trailing exit | Sell at the close when the close is below 85% of the highest close since entry. This applies from the bar after entry. |
| Trades | One trade per IPO. Costs are 0.25% per side. |

## Portfolio sizing (Rs 10 lakh start, mainboard only, 22 Jan 2018 to 5 Nov 2026, 5% liquidity cap, 0.25% fee per side)

Data note: 117 local price files stop early (2019-2024). Since 2026-12-10 the engine appends the missing bars from
`data/ohlcv_daily_yahoo_ext/` (Yahoo Finance), rescaled to the local price level. The original files are untouched.
The extension added 17 signals and fixed 8 exits that had been force-closed when the data ran out.

| Sizing | CAGR | Max DD | Worst year | Rs 10 L becomes | 1-in-20 drawdown (bootstrap) |
|---|---|---|---|---|---|
| Fixed 10% x 10 positions | 37.0% | -17.3% | +3.3% | Rs 1.59 Cr | -27% |
| Fixed 15% x 6 | 39.1% | -18.2% | +10.8% | Rs 1.82 Cr | -29% |
| Fixed 20% x 5 | 40.4% | -26.0% | -2.4% | Rs 1.98 Cr | -34% |
| Fixed 25% x 4 | 41.0% | -27.5% | -3.8% | Rs 2.05 Cr | -38% |
| Fixed 33% x 3 | 41.4% | -32.2% | -4.0% | Rs 2.10 Cr | -44% |
| **Vol-scaled: base 15%, cap 30%, floor 5%, x 6 (recommended)** | **41.0%** | **-14.4%** | **+4.5%** | Rs 2.05 Cr | -27% |
| Vol-scaled: base 20%, cap 40%, floor 7%, x 5 | 41.3% | -18.9% | -3.1% | Rs 2.08 Cr | -31% |

- Above about 15% per position, CAGR stops rising and only the drawdown grows. Bigger positions leave fewer slots, so more signals get skipped, and the result depends more on which trades happened to fit.
- Vol-scaled sizing: position = base x (3.92 / the stock's ATR(14)% at entry), clipped to [floor, cap]. The 3.92% reference is the median entry ATR of the 2018-23 signals and is frozen; on the extended data that median is 3.89%.
- Positions are a fraction of equity and are capped by the cash available; there is no borrowing. Use slots = 1 / fraction: with 25% and 5 slots, the 5th slot only gets leftover cash.

Full results: `results/new_b_sizing_study.csv`, `results/new_b_aggressive_compare.txt`.

Main configuration, after excluding INDUSINVIT and LGHL (`engine/report_volscaled.py`, `results/new_b_volscaled_report.txt`):
- Vol-scaled 15% (5-30%) x 6 with the 5% liquidity cap: CAGR 43.8%, max drawdown -14.4%, worst year +4.5% (2020), Rs 10 L becomes Rs 2.43 Cr.
- The rows above were run before those 2 exclusions. Dropping 2 symbols moved CAGR by about 3 points, which shows how much the result depends on which trades happen to fit in the slots.

## How it was chosen and verified

- **Grid search:** 768 combinations of entry base, trigger, trailing exit and stop. Rules were chosen on 2018-23 listings only.
- **Independent check:** a second implementation that shares no code with the first reproduces the same trades and results.
- **Mainboard-only results, fixed 10% x 10:**
  - Randomly missing 20% of signals: median CAGR 30.0%.
  - Removing the 10 best trades: CAGR 22.9%.
  - Taking every signal at small size: CAGR 16.0%.
  - Extra slippage: CAGR 31.7%.
  - The comparable figures for the archived strategy are 16.2, 9.3, 10.6 and 16.5%.
- **Caveat:** in 2024-26, the period not used to choose rules, NEW-B roughly ties the archived strategy (38% vs 40% CAGR, fixed 10% x 10). Its edge comes from 2018-23 and from robustness, not from a proven out-of-sample win.

## Open questions
- **Entry deadline.** About 10% of entries come more than 84 bars after listing, and those stocks are often illiquid. A 120-bar deadline cost about 2 points of CAGR in testing. The liquidity cap handles most of the risk.
- **Deployment.** `deployment/` still scans for the archived Week-1-close rules and has not been ported to NEW-B.

## Commands
```bash
python engine/new_b_engine.py      # signals, the fixed 10% x 10 portfolio, and its summary -> results/
python engine/sizing_study.py      # 48 sizing schemes -> results/new_b_sizing_study.csv/.txt
```
