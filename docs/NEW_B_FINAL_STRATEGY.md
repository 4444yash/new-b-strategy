# NEW-B: Mainboard Post-IPO 3-Day-High Breakout (final)

**Strategy code:** `MB-IPO-D3H-STOP-PCT15` · **Sizing:** vol-scaled 15% (5–30%), 6 positions · **Frozen:** 10 Dec 2026
**Backtest:** 22 Jan 2018 – 10 Dec 2026 (8.9 years), ₹10,00,000 start, 431 mainboard IPOs, all costs included, **180-session entry deadline**

| Headline | Value |
|---|---|
| ₹10 L became | **₹3.19 Cr** (+3,085%) |
| CAGR | **47.65%** (approx. after tax: 41.1%) |
| Max drawdown | **−14.9%** |
| Sharpe / Sortino / Calmar | 1.96 / 2.91 / 3.19 |
| Losing calendar years | **0 of 9** (worst: +6.9% in 2020) |
| CAGR 2018–23 / 2024–26 | 46.8% / 49.3% |
| Same period, Nifty 500 | 10.75% CAGR, −38.3% max drawdown |

> **Freeze note (10 Dec 2026):** the headline above is the frozen configuration, with the 180-session entry deadline.
> The full current metrics are in `results/new_b_final_metrics.txt` (regenerate with `engine/final_report.py`).
> Sections 4–5 below are the earlier run: 381 IPOs, prices to 6 Nov 2026, no deadline. They are kept for reference; the patterns are the same.
> The book of open positions and the watchlist: `engine/current_book.py` → `results/current_book.txt`.

---

## 1. The idea

Newly listed mainboard stocks often make large moves in their first months. The listing-open event study on all IPOs confirmed this over 1, 2, 3 and 6 months. Many of these stocks also fade.

The strategy waits for the stock to prove itself by breaking above its first three days' high. It buys that breakout and cuts it quickly if it fails. When it doesn't fail, the strategy holds as long as the trend lasts and doesn't take profit early.

It doesn't try to predict which IPOs will run. An extensive feature search found that nothing known at entry separates winners from losers. Instead it wins through asymmetry: the average loss is −12%, while the average win is +52% and the biggest are +100% to +490%.

---

## 2. Rules

### 2.1 Universe
- Indian **mainboard** IPOs from `data/manifests/master_symbol_universe.csv`, listed from June 2017 onwards.
- **62 listings are excluded** (`data/manifests/sme_excluded.csv`):
  - 60 SME listings, where every daily volume in the first 60 sessions is a multiple of a fixed lot.
  - 1 infrastructure trust (InvIT): INDUSINVIT.
  - 1 SME with flat, block-traded bars: LGHL.
- **Data checks:**
  - Every remaining stock's first bar matches its listing day on Yahoo Finance.
  - 117 local files that stopped early (2019–2024) are extended with Yahoo bars, rescaled to the local price level. The original files are untouched.
  - The top-10 trades' entry and exit prices match Yahoo to the rupee.
- **Added from the manifest:** 29 mainboard IPOs were listed in the manifest but had no price file (Nov 2023 to Jun 2025, e.g. Tata Technologies, Bajaj Housing Finance, FirstCry, Vishal Mega Mart, The Leela). They were downloaded from Yahoo into `data/ohlcv_daily_yahoo_added/`; see `data/manifests/added_from_yahoo.csv`. 22 more from that list were left out: 18 SME (lot-traded), 2 where Yahoo has the wrong company, PROTEAN (Yahoo data doesn't start at listing) and Standard Glass (no Yahoo data).
- **Result:** 381 IPOs, of which 326 triggered a signal.

### 2.2 Entry
| Step | Rule |
|---|---|
| Base | **LEVEL = highest high of listing day, day 2 and day 3** |
| Trigger | From **day 4** on, a **buy-stop at LEVEL**: the first session whose high exceeds LEVEL fills the order |
| Fill price | **LEVEL**, or the **open** if the stock opens above LEVEL (gap up) |
| One trade per IPO | Once in and out, the stock is never traded again |
| Entry deadline | The breakout must come **within 180 sessions of listing** (about 9 months); after that the stock is dropped from the watchlist. The median breakout is 9 sessions after listing. Frozen 10 Dec 2026 (see `results/deadline_test.txt`): on 2018–23 data 180 was best by a hair (Calmar 3.25 vs 3.24 with no deadline), and short deadlines (10–20) were clearly worse. It stops very late "breakouts" (PAYTM 2021 listing, bought Nov 2026) that are not post-IPO momentum |

Why a buy-stop and not "close above, buy next open":
- The buy-stop gets in the moment the breakout happens.
- Waiting for the close and the next open cost about 4 percentage points of move per trade.
- That waiting version was weaker in every test.

### 2.3 Initial stop
- **15% below the fill price**, live from the fill session, intraday.
- If the stock opens below the stop (a gap down), the exit is at the open. That has happened 3 times, with an average of −17%.
- Why 15%: post-listing swings of 10% are normal. Stops of 7% and 10% were shaken out of too many trades that later became big winners.

### 2.4 Trailing exit
- Track the **highest daily close since entry**.
- **Sell at the close on any day the close is more than 15% below that highest close.** In other words, close < 0.85 × highest close. The rule applies from the session after entry.
- **Why this trail:**
  - Moving-average trails (EMA/SMA 10, 21, 50) exit on normal pullbacks. Their median hold was 6–9 days, so they missed the big runs.
  - A 15–20% trail held winners a median of 83 days.
  - Tests showed a broad plateau across 15–20% trails, so 15% isn't a knife-edge choice.
- **Cost of the trail:** winners keep about 50% of their best close; the 15% give-back is the price of staying in. Also, 15 of the 57 losers were up 10% or more at some point before turning into losses.

### 2.5 Position sizing (vol-scaled)
On the day of entry:

```
size = equity × clip( 15% × 3.92 / ATR% , 5% , 30% )
size = min( size , 5% × median daily traded value of the stock over the last 20 sessions , available cash )
```
- **equity** is the portfolio's mark-to-market value at the previous close, including open positions.
- **ATR%** is the stock's average true range (simple mean of up to 14 true ranges, using only sessions before the entry day), as a % of the previous close. For a day-4 entry only 2 ranges exist, which is fine.
- **3.92%** is the median entry ATR of the 2018–23 signals. It is **frozen** and never re-fitted.
- **Calm stocks get more money, wild stocks less:**

| Stock's ATR% at entry | Position |
|---|---|
| 2.0% | 29.4% of equity |
| 3.92% | 15% |
| 6.0% | 9.8% |
| 8.0% | 7.4% |
| 12% or more | 5% floor |

- **Max 6 open positions.** A new signal is skipped when 6 are open or cash is short. In the backtest 199 of 326 signals were skipped; there is no leverage and no borrowing.
- **Why vol-scaling works:**
  - The most volatile fifth of breakouts has a median trade of −10.7%, and vol-scaling gives them the least money.
  - It matched the best CAGR of any fixed sizing, with less than half the drawdown: fixed 25% × 4 made 41.0% CAGR with a −27.5% max drawdown.
- **The liquidity cap** keeps orders small relative to real trading. It was binding on only 8 of 126 trades.

### 2.6 Costs and ordering
- **Costs:** 0.25% per side (0.5% round trip) for brokerage, STT, stamp duty and slippage, charged on every buy and sell. The backtest paid ₹6.5 L in fees.
- **Order of events each day:** exits first, then new entries. Same-day entries are taken in alphabetical order (an arbitrary but fixed rule).

---

## 3. Daily operating routine

1. **Evening (after the close):**
   - For every IPO that has completed its third session, record **LEVEL**.
   - Compute **ATR%** and the **size**, using that evening's equity.
2. **Before the open:**
   - For each pending IPO without a position, place a **buy stop-limit order**. The trigger is LEVEL and the limit is a little above it, for example +1%.
   - If the pre-open price is already **above LEVEL**, buy at the open instead; that is the gap-up fill.
   - Skip the IPO if 6 positions are open.
3. **On fill:**
   - Place a **sell stop at fill × 0.85**, for example as a GTT order.
   - Start tracking the highest close.
4. **Near each close:**
   - If the close will be **below 0.85 × the highest close so far**, sell in the closing minutes.
   - Selling at the **next open** instead cost about 1 point of CAGR in testing.
5. **Never:** take partial profit, move the stop up by hand, average down, or re-enter a stock that was already traded.

---

## 4. Performance: the full history

All figures are for the main configuration, with ₹10 L starting on 22 Jan 2018 and costs included.

### 4.1 Return and risk
| Metric | Value | What it means |
|---|---|---|
| Final value | ₹2,44,93,000 | ₹10 L → ₹2.45 Cr |
| CAGR | 43.90% | Compound annual growth |
| CAGR 2018–23 / 2024–26 | 46.7% / 38.3% | The rules were chosen on 2018–23 data; 2024–26 is the out-of-sample check |
| Annual volatility | 17.8% | Similar to the Nifty (16.8%) |
| Downside volatility | 11.9% | Volatility of down days only |
| Sharpe (6% risk-free) | 1.83 | Return per unit of total volatility. Nifty 500: 0.33 |
| Sortino | 2.75 | Return per unit of downside volatility |
| Max drawdown | −14.42% | Worst fall from a peak |
| Calmar | 3.04 | CAGR ÷ max drawdown. Nifty 500: 0.27 |
| Ulcer index | 6.6% | The depth and duration of drawdowns combined |
| Best / worst day | +6.4% / −6.3% | |
| Best / worst week | +11.3% / −9.0% | |
| Best / worst month | +24.9% / −9.6% | 67 of 107 months positive (63%); average up month +6.8%, average down month −3.2% |
| Best / worst year | +105.6% (2023) / +4.5% (2020) | No losing calendar year |
| Rolling 12-month return | min −10.2%, 10th pct +8.3%, median +38.8% | 2.4% of 12-month windows were negative |
| Rolling 3-year return (annualised) | min +28.5%, median +55.5% | No 3-year window was below 28% a year |

### 4.2 Year by year
| Year | Start | End | Return | Max DD in year | Avg invested | Trades closed | Win rate | Avg trade | IPOs listed |
|---|---|---|---|---|---|---|---|---|---|
| 2018 | ₹10.0 L | ₹12.0 L | +20.0% | −14.4% | 51% | 9 | 56% | +5.1% | 21 |
| 2019 | ₹12.0 L | ₹17.8 L | +48.3% | −7.5% | 70% | 13 | 62% | +7.2% | 16 |
| 2020 | ₹17.7 L | ₹18.6 L | +4.5% | −13.2% | 35% | 9 | 56% | +30.8% | 14 |
| 2021 | ₹18.9 L | ₹36.3 L | +95.3% | −8.2% | 83% | 15 | 60% | +46.8% | 61 |
| 2022 | ₹37.5 L | ₹47.2 L | +29.9% | −12.7% | 65% | 14 | 57% | +7.7% | 35 |
| 2023 | ₹47.0 L | ₹97.0 L | +105.6% | −8.9% | 82% | 10 | 70% | +41.4% | 20 |
| 2024 | ₹98.1 L | ₹166.4 L | +71.5% | −10.9% | 83% | 21 | 52% | +40.9% | 90 |
| 2025 | ₹165.4 L | ₹181.1 L | +8.8% | −14.0% | 53% | 20 | 40% | +1.9% | 94 |
| 2026* | ₹179.7 L | ₹244.9 L | +35.3% | −9.5% | 82% | 16 | 56% | +20.5% | 30 |

\*2026 runs to 6 November.

How to read it:
- **Good years** have many IPOs plus a risk-on market, as in 2021, 2023 and 2024.
- **Weak years** are 2020 and 2025. 2020 had COVID and few listings, so only 35% was invested. 2025 had a −14% drawdown and a 40% win rate.
- **Even the weak years were positive.**

### 4.3 Monthly returns (%)
| | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Year |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2018 | 0.0 | 0.0 | 1.3 | 17.5 | −6.8 | −5.2 | 7.1 | 11.3 | −8.5 | 2.3 | 0.6 | 1.5 | 20.0 |
| 2019 | −6.6 | 5.2 | 7.2 | −1.0 | 4.0 | 2.5 | −5.0 | 2.3 | 12.1 | 10.4 | 9.0 | 1.6 | 48.3 |
| 2020 | 3.8 | −2.3 | −6.2 | 0.0 | 0.0 | 0.0 | −1.1 | 0.2 | 0.8 | 1.5 | 2.9 | 5.3 | 4.5 |
| 2021 | 5.7 | 11.3 | 2.1 | 7.9 | 10.5 | 5.8 | 11.6 | 12.5 | −4.4 | 7.4 | −1.1 | 1.1 | 95.3 |
| 2022 | −4.0 | −3.0 | 1.0 | 6.4 | −3.9 | −3.7 | 8.6 | 3.7 | 13.9 | 13.8 | −2.5 | −1.4 | 29.9 |
| 2023 | 7.6 | −3.0 | 2.7 | 7.6 | 16.9 | 7.2 | 13.0 | 17.5 | −6.5 | 1.6 | 9.9 | 2.6 | 105.6 |
| 2024 | 24.9 | 13.8 | 1.3 | 1.5 | 8.2 | 8.1 | −5.0 | 0.7 | −0.4 | −3.3 | 5.8 | 2.8 | 71.5 |
| 2025 | −9.6 | −2.4 | 0.0 | −0.1 | 0.0 | 7.9 | 3.4 | 5.1 | 8.7 | −0.7 | −1.2 | −1.3 | 8.8 |
| 2026 | −0.8 | 8.0 | −4.9 | 17.6 | 6.1 | 1.7 | −1.8 | 8.0 | −0.7 | −0.9 | 0.2 | | 35.3 |

A 0.0 month means the portfolio was fully in cash, for example April–June 2020, when no breakouts happened.

### 4.4 Drawdowns
| Peak | Trough | Recovered | Depth | Fall (days) | Recovery (days) | Total (days) |
|---|---|---|---|---|---|---|
| 20 Apr 2018 | 28 Jun 2018 | 23 Aug 2018 | −14.4% | 69 | 56 | 125 |
| 20 Jun 2024 | 5 Jun 2025 | 19 Aug 2025 | −14.3% | 350 | 75 | **425** |
| 9 Nov 2021 | 28 Jun 2022 | 1 Sep 2022 | −13.3% | 231 | 65 | 296 |
| 24 Feb 2020 | 14 Aug 2020 | 5 Jan 2021 | −13.2% | 172 | 144 | 316 |
| 4 Sep 2018 | 4 Feb 2019 | 8 Mar 2019 | −11.4% | 153 | 32 | 185 |
| 25 Sep 2025 | 27 Jan 2026 | 27 Feb 2026 | −10.3% | 124 | 31 | 155 |
| 5 Mar 2024 | 15 Mar 2024 | 17 May 2024 | −9.8% | 10 | 63 | 73 |
| 9 Sep 2026 | 12 Oct 2026 | not yet | −9.5% | 33 | — | 58 (open) |

There were 25 drawdowns deeper than 5% and 6 deeper than 10%. The portfolio was below a previous peak on 85% of days, which is normal for a trend-following system: new highs come in bursts.

**The practical warning:** there can be stretches of **more than a year without a new high**. The longest was 425 days, June 2024 to August 2025.

### 4.5 Trades in the portfolio
| Metric | Value |
|---|---|
| Trades | 127 (of 326 signals; 199 skipped because slots were full or cash was short) |
| Win rate | 55.1% |
| Average win / average loss | +50.8% / −12.1% |
| Payoff ratio | 4.19 |
| Expectancy | +22.6% per trade = **+1.50 R** (R = the 15% initial risk) |
| Median trade | +2.8% |
| Profit factor (₹) | 4.69 · without the 5 best trades 2.32 · without the 10 best 1.44 |
| Largest win / loss | +493% (ANANDRATHI) / −18.8% (NURECA, a gap below the stop) |
| Longest winning / losing streak | 5 / 5 |
| Winners ≥ 3R / 5R / 10R | 26 / 14 / 6 trades |
| Profit concentration | best trade 19%, best 5 64%, best 10 88%, best 20 108% of total profit (the rest net to a loss) |

**Distribution of net trade returns:**

| Net return | Trades |
|---|---|
| −15% or worse | 32 |
| −15% to −10% | 8 |
| −10% to −5% | 11 |
| −5% to 0% | 6 |
| 0% to 10% | 20 |
| 10% to 25% | 18 |
| 25% to 50% | 8 |
| 50% to 100% | 12 |
| 100% or more | 12 |

**By exit reason:**

| Exit | Trades | Median hold | Avg return | ₹ P&L |
|---|---|---|---|---|
| Trailing exit | 93 | 56 days | +35.5% | +₹259.5 L |
| 15% stop (intraday) | 29 | 16 days | −15.5% | −₹38.6 L |
| Gap below stop | 3 | 2 days | −17.0% | −₹3.1 L |
| Still open (LENSKART, KROSS) | 2 | 135 days | +32.1% | +₹17.2 L |

The stop row shows −15.5% rather than −15% because the 0.5% round-trip cost is included.

### 4.6 Holding period
| Hold (sessions) | Trades | Win rate | Avg return | Share of total profit |
|---|---|---|---|---|
| 0–5 | 12 | 8% | −12.7% | −5% |
| 6–10 | 12 | 25% | −7.2% | −3% |
| 11–20 | 20 | 45% | +9.9% | +3% |
| 21–40 | 21 | 38% | −0.2% | −0.5% |
| 41–60 | 13 | 54% | +2.6% | +2% |
| 61–120 | 31 | 77% | +21.9% | +30% |
| 121–250 | 13 | 100% | +79.9% | +37% |
| 250+ | 5 | 100% | +232% | +38% |

- **Hold lengths:** median 39 sessions; winners 82, losers 19. The mean is 70 and the longest was 643 (ANANDRATHI).
- **Short trades:** trades closed within 40 sessions are half of all trades and roughly break even as a group.
- **Long trades:** trades held more than 60 sessions make the whole profit, and every trade held more than 120 sessions was a winner.
- **What to expect:** the job is to take many small, quick losses and then leave the few runners alone for months.

### 4.7 Exposure and capital use
- **Invested:** 67% of equity on average (median 78%). The portfolio was fully in cash on 8% of days and had all 6 slots full on 33% of days; on average 4.1 positions were open.
- **Position size:** median 12.3% of equity, with 10th–90th percentiles of 5.3% and 20.3%, and a maximum of 30%.
- **Turnover:** buys total 1.8 times average equity per year.
- **Fees:** ₹6.7 L, which is 2.8% of net profit.

### 4.8 Against index funds (same dates; price indices, so dividends are not included)
| | Final value | CAGR | Max DD | Sharpe | Calmar | Worst year | 2018–23 | 2024–26 |
|---|---|---|---|---|---|---|---|---|
| **NEW-B** | **₹244.9 L** | **43.9%** | **−14.4%** | **1.83** | **3.04** | **+4.5%** | 46.7% | 38.3% |
| Nifty 50 | ₹22.8 L | 9.9% | −38.4% | 0.30 | 0.26 | −4.2% | 12.2% | 5.1% |
| Nifty 500 | ₹24.0 L | 10.5% | −38.3% | 0.33 | 0.27 | −6.3% | 12.3% | 6.8% |
| Nifty Midcap 50 | ₹31.7 L | 14.0% | −47.9% | 0.46 | 0.29 | −10.5% | 15.8% | 10.5% |
| Nifty Smallcap 250 | ₹23.6 L | 10.2% | −60.0% | 0.30 | 0.17 | −28.3% | 11.4% | 7.8% |

Against the Nifty 500:
- Correlation 0.38, beta 0.41, alpha about 34% a year.
- In the Nifty 500's 10 worst months, the strategy lost less every time. For example, in March 2020 the index fell −24.2% and the strategy −6.2%. It stops out quickly and holds cash when breakouts fail.

### 4.9 Approximate after-tax result
- **Method:** pay short-term capital gains tax on each year's net realised gains (15% up to 2023, 20% from 2024), out of the portfolio. Cess and surcharge are ignored.
- **Result:** ₹1.68 Cr final value, **37.8% CAGR**, ₹35.3 L tax paid.
- **For comparison:** the indices would owe only about 12.5% long-term tax once, at the end.

---

## 5. How robust is it?

| Test | Result |
|---|---|
| Randomly miss 20% of signals (50 runs) | CAGR 10th pct 32.2%, median 38.7%, 90th pct 43.3%; max DD median −17.0%, worst −26.5% |
| Remove the 10 best signals entirely | CAGR 27.6%, max DD −14.7% |
| Extra slippage (+0.5% on entry, −0.25% on exit) | CAGR 42.0%, max DD −15.9% |
| Take every signal at 1/26 of equity (no selection, no slot luck) | CAGR 17.5%, max DD −12.6% |
| Block bootstrap of daily returns (2,000 nine-year paths) | CAGR 5th pct 29.4%, median 45.2%; max DD median −18.9%, 1-in-20 −28.8%; chance of a drawdown worse than −20% is 40%, −25% is 13%, −30% is 3% |
| Trade level, all signals | 2018–23 listings: mean +18.9%, 49% winners · 2024+ listings: mean +7.5%, 44% winners |
| Independent re-implementation | Same trades and same results |
| Fees verified by hand; ledger reconciles to the rupee; top-10 trade prices match Yahoo | ✔ |

**What this says:**
- The edge does not depend on one or two trades. Even without the 10 best signals it made 27.6% a year.
- It does not depend on which trades got the 6 slots: taking every signal at small size still beats every index.
- The **drawdown you should prepare for is about −20% to −29%, not −14%.** −14.4% is the drawdown this particular history happened to produce.

---

## 6. How it was built (the evidence trail)

1. **Hypothesis check:** an event study from the listing-day open of every IPO confirmed post-listing momentum at 1, 2, 3 and 6 months. The result wasn't driven by a few stocks.
2. **Old strategy:** the Week-1-close breakout with a Supertrend(10,2) exit was the baseline. It is archived in `research_archive/base_w1close_supertrend/`.
3. **Alternatives rejected:**
   - Ten structurally different strategies, squeeze setups and listing-high breakouts.
   - Regime filters, ratchets, time stops, pyramiding and entry-feature filters, where model AUC was about 0.5 (no better than chance).
4. **Grid search:** 768 combinations, made up of 16 entries × 12 trailing exits × 4 stops.
   - The rules were chosen on **2018–23 listings only**.
   - Buy-stop entries above early highs and a 15–20% trailing exit formed a broad plateau of good results.
5. **Data clean-up:**
   - Removed SME listings and the InvIT.
   - Extended the 117 price files that stopped early.
   - These two fixes changed the headline numbers a lot. For example, the earlier 55% CAGR for fixed 25–33% sizing was an artifact of the truncated data.
6. **Sizing study:** 48 schemes. Fixed sizes above about 15% added drawdown but no CAGR. Vol-scaled sizing gave the best return per unit of risk.

---

## 6b. Ideas tested after the freeze (10 Dec 2026), all rejected

Every idea was chosen on 2018–23 and had to hold on 2024–26. None of them beat the frozen rules.

| Idea | Result | Script / output |
|---|---|---|
| Filter on QIB / NII / retail subscription (NSE final data, 397 IPOs) | Every threshold lowered 2018–23 CAGR. In 2024+ the hottest IPOs (50×+ QIB) were the worst trades | `engine/qib_filter_test.py` |
| 36 IPO facts: anchor mix, issue structure, valuation, financials, lead banks, site verdicts, listing gain, industry | No fact was consistent across periods. A combined model scored AUC 0.76 in-sample and 0.46 out-of-sample (overfit) | `engine/ipo_feature_analysis.py` |
| Recheck skipped signals when a slot frees | Drawdown deeper (−16% to −21%), no gain | `engine/slot_rules_test.py` |
| Swap a stale holding for a new signal | Short holds hurt; long holds neutral (1–7 swaps in 9 years) | `engine/slot_rules_test.py` |
| Failed-breakout exit at the entry-day close; buy at the close instead of a buy-stop; exit if no progress after k days | All cut big winners. 45% of big winners are below entry after day 1 | `engine/early_rules_test.py` |
| Listing open/close vs issue price | No overall effect. "Skip opens >10% below issue" helped only in 2024+ | `engine/listing_gain_test.py` |
| Volume / ATR contraction before the breakout | Every filter worse (26–42% CAGR) | `engine/contraction_test.py` |
| Breakeven stop after +5% to +30% | Hurts below +20%. At +20% it is neutral in the portfolio, and the trade level is net −223 points (it killed Likhitha +166%) | `engine/stop_variants_test.py` |
| Initial stop 8% to 20% | 8–12% clearly worse. 18–20% adds 1–4 points of CAGR in both periods with a deeper drawdown (an optional risk preference) | `engine/stop_variants_test.py` |

Two observations to **log forward, not trade on**:
- **Listing discount:** listing open more than 10% below the issue price.
- **Crowding:** 8 or more IPO breakouts in the previous 30 days.

Both hurt only in 2024+. Revisit them with 12–18 months of new data.

---

## 7. Honest limitations

- **Selection bias.** The rules were picked from 768 combinations using 2018–23 data. On 2024+ listings, trade-level returns are lower (+7.5% vs +18.9% per signal). The portfolio still made 38.3% CAGR in 2024–26, but those years also had record IPO activity.
- **Few trades carry the result.** The best 10 trades make 89% of profit, so missing one big runner, for example through hesitation or an unplaced order, matters a lot. **Follow every signal mechanically.**
- **Regime dependence.** Returns need a steady flow of IPOs. A multi-year IPO drought would leave the portfolio mostly in cash (35% invested in 2020).
- **Execution.** Fills are assumed at the trigger level or the open, with 0.25% cost per side. Fast gap-ups and thin first-week trading can cost more; the extra-slippage test showed −1.9 points of CAGR.
- **Taxes** reduce CAGR by about 6 points (43.9% → 37.8%).
- **A realistic live expectation is 20–30% CAGR**, with a −20% to −30% drawdown at some point and occasional flat years. That is still far above index funds, but well below the 47.65% headline.
  - Why it was lowered (10 Dec 2026): trades in IPOs listed 2024 or later (58 in the portfolio) averaged only +9.2% (median −4.4%), against +34.9% for 2018–23 listings. That implies about 19% a year simple.
  - 38% of the 2024–26 rupee profit came from IPOs listed before 2024, which were part of the data used to choose the rules. So the 2024–26 CAGR of 49% is not a clean out-of-sample result.
- **Deployment.** `deployment/` still runs the archived Week-1-close rules and must be ported to NEW-B before live use.

---

## 9. Out-of-sample check: 50 new listings (17 Jul – 24 Sep 2026)

The rules and sizing were frozen before this test and nothing was changed afterwards.
- **Listings:** the user supplied the list. SME-tagged names and the InvIT Cube Highways were excluded.
- **Data:** tickers were matched on Yahoo Finance by name, every first bar was checked against the listing date, and none show the SME lot-trading signature.
- **Prices:** run to 10 Dec 2026, which gives each stock 52–98 sessions.
- **Files:** `engine/oos_2026h2.py` and `results/oos_2026h2_report.txt`.

**Trade level.** Many trades are still young, so the yardstick is history at the same age: every earlier IPO's price data cut at the same number of sessions, with the same rules applied.

| | History at the same age (expected) | New 50 IPOs (actual) |
|---|---|---|
| % of IPOs that triggered | 69% | 72% (36 of 50) |
| % of trades stopped out | 24% | 22% |
| Mean return (open trades marked at 10 Dec) | +5.5% | +7.3% |
| Median return | −2.2% | 0.0% |
| % of trades positive | 47% | 50% |

- **Closed trades (31):** mean +3.7%, 45% winners. The best was Xtranet at +99%.
- **Still open (5):** mean +29%. These are Technocraft Ventures +71%, Steamhouse +48%, NSE +30%, Veegaland 0% and Rentomojo −1%.
- **No breakout (14):** for example SBI Funds, Shiprocket, Ardee, Pranav and SS Retail. Most of these are now well below their 3-day high, so they were correctly avoided.

**Portfolio level.** ₹10 L from 2018, same 6-slot vol-scaled book, prices to 10 Dec 2026:

| | Final value | CAGR | Max DD | 16 Jul → 10 Dec 2026 |
|---|---|---|---|---|
| With the 50 new IPOs | ₹262.1 L | 44.45% | −14.4% | +12.7% |
| Without them | ₹238.1 L | 42.89% | −14.4% | +2.4% |

- **Taken:** the portfolio took 9 of the 36 new signals; the others arrived while all 6 slots were full.
- **Result:** together they added ₹22.7 L. Most of that came from one trade: NSE (+29.5%, about 28.6% of equity because its ATR was only 2.1%) made ₹20.7 L. Excluding NSE, the other 8 trades made a net +₹2.0 L.
- **Verdict:** the new listings behaved as history predicts, slightly better on every measure. The sample is small (36 trades over about 4 months), so this is a sanity check, not proof.
- **Late entries are still entering the book:** PAYTM (listed 2021) was bought in Nov 2026 because its price finally broke its listing 3-day high, and ARISINFRA 18 months after listing. Neither is post-IPO momentum. This led to the 180-session entry deadline, now frozen (section 2.2). With it, 2024–26 CAGR is 49.3% vs 40.1% without, mostly because slots are freed for fresh IPOs.

---

## 8. Files

| File | What |
|---|---|
| `engine/new_b_engine.py` | Data loading (SME exclusion, Yahoo extension), trade rules, portfolio simulator, sizing functions |
| `engine/final_report.py` | Produces every number in this document → `results/new_b_final_metrics.txt` |
| `engine/report_volscaled.py` | Year-by-year and holding-period report |
| `engine/sizing_study.py`, `engine/aggressive_compare.py` | 48 sizing schemes; fixed vs vol-scaled at aggressive sizes |
| `results/new_b_final_trades.csv` | All 127 portfolio trades (sizes, prices, P&L, hold) |
| `results/new_b_final_equity.csv` | Daily equity, cash, invested, open positions |
| `results/new_b_final_monthly_returns.csv` | Monthly return table |
| `results/new_b_signals.csv` | All signals (one per IPO) |
| `data/manifests/sme_excluded.csv` | The 62 excluded listings and the reason for each |
| `data/manifests/oos_2026h2_listings.csv`, `data/ohlcv_daily_oos_2026h2/` | The 50 out-of-sample listings (Jul–Sep 2026) |
| `data/ohlcv_daily_yahoo_recent/` | Yahoo bars that extend every stock to 10 Dec 2026 |
| `data/manifests/added_from_yahoo.csv`, `data/ohlcv_daily_yahoo_added/` | The 51 manifest IPOs that had no price file: 29 added, 22 excluded, with reasons |
| `data/ohlcv_daily_yahoo_ext/` | Yahoo histories used to extend the 117 short files |
| `docs/new_b_strategy_specification.md` | Earlier spec, with the sizing-study tables |
| `research_archive/new_b_research/` | Every research and verification script from the build |

Reproduce: `cd engine && python final_report.py`
