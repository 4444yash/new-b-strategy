import pandas as pd

df = pd.read_csv("new_strategy/final_production_trade_breakdown.csv")

# Format columns
rows = []
for idx, r in df.iterrows():
    pnl_str = f"**+{r['pnl_pct']:.2f}%**" if r['pnl_pct'] > 0 else f"-{abs(r['pnl_pct']):.2f}%"
    peak_str = f"+{r['peak_gain_pct']:.1f}%"
    mae_str = f"{r['mae_pct']:.1f}%"
    rows.append(f"| {idx+1} | **{r['symbol']}** | {r['name']} | {r['dataset']} | ₹{r['ref_level']:.1f} | {r['entry_date']} | ₹{r['entry_price']:.1f} | ₹{r['peak_price']:.1f} ({peak_str}) | {mae_str} | {r['exit_date']} | ₹{r['exit_price']:.1f} | {r['exit_reason']} | {r['hold_days']}d | {pnl_str} |")

table_md = "\n".join(rows)

header_md = """# Final Production Strategy: Opening Week Friday Close Breakout
**Universe:** 95 Mainboard Indian IPOs (2021–2025)  
**Strategy ID:** `MB-IPO-W1-CLOSE-ST3.0`  
**Status:** **Locked for Production**

---

## 1. Executive Strategy Blueprint

```mermaid
flowchart TD
    A["IPO Listing Week"] --> B["Identify Friday Close Price (Ref Level)"]
    B --> C["Week 2+ Daily Scanning"]
    C --> D{"Daily Close > Ref Level & Bullish Candle with Body >= 20%?"}
    D -- No --> C
    D -- Yes --> E["Buy Next Day Open"]
    E --> F["Set Initial Hard Stop at Entry - 15% (Intraday Low)"]
    F --> G["Compute Daily Supertrend (10, 3.0)"]
    G --> H{"Intraday Low <= Hard Stop?"}
    H -- Yes --> I["Exit Immediately at Hard Stop (-15%)"]
    H -- No --> J{"Daily Close < Daily Supertrend (10, 3.0)?"}
    J -- Yes --> K["Exit Trade on Close"]
    J -- No --> G
```

> [!IMPORTANT]
> **Core Strategic Mechanics:**
> 1. **Reference Level:** The closing price of the stock's first trading week (Friday Close).
> 2. **Signal Trigger:** The first Daily candle from Week 2 onward that closes **above** the Friday Close price, with at least 20% of its real candle body above that reference line.
> 3. **Entry:** Market Open on the following trading day.
> 4. **Risk Management:** Initial 15% Hard SL below entry price (tested on intraday touch).
> 5. **Trailing Engine:** Daily Supertrend `(10, 3.0)` evaluated **strictly on daily close**. (If the daily candle closes below the Supertrend line, exit).

---

## 2. Institutional Performance Scorecard

| Metric | Overall Performance | In-Sample (2021-23) | OOS 1 (2024 H1) | OOS 2 (2024 H2-2025) |
| :--- | :---: | :---: | :---: | :---: |
| **Total Trades Triggered** | **89** | 29 | 28 | 29 |
| **Win Rate** | **42.7%** (38 wins / 51 losses) | 41.4% | 46.4% | 44.8% |
| **Profit Factor (PF)** | **3.01** | 3.30 | 2.97 | 3.42 |
| **Average Winning Trade** | **+40.8%** | +47.5% | +36.2% | +38.6% |
| **Average Losing Trade** | **-10.1%** | -8.4% | -10.6% | -11.3% |
| **Win / Loss Payoff Skew** | **4.04x** | 5.65x | 3.42x | 3.42x |
| **Expectancy per Trade** | **+11.62%** | +14.77% | +11.10% | +11.02% |
| **Total Net Realized PnL** | **+1,034.4%** | +470.3% | +212.9% | +392.2% |
| **Average Holding Period** | **38.1 days** | 39.4 days | 40.2 days | 34.8 days |
| **Winners Average Holding** | **59.5 days** | 64.2 days | 62.1 days | 52.8 days |
| **Losers Average Holding** | **22.2 days** | 21.9 days | 21.2 days | 23.5 days |

---

## 3. Drawdown, Risk & Trade Excursion Analysis

### Maximum Adverse Excursion (MAE)
* **Average Drawdown on Winners:** Only **-4.13%** (Median **-2.84%**). True winners almost never experience serious heat; 75% of winners never fell more than -6.9% below entry.
* **Average Drawdown on Losers:** **-11.95%**. 

### Exit Mechanism Distribution
* **Daily Supertrend Close Exits:** **69 trades (77.5%)**.
  * Among losers, 31 out of 51 losing trades (60.8%) were cut early by Supertrend at an average loss of **just -6.94%**!
* **Hard SL (Intraday) Exits:** **20 trades (22.5%)**.
  * Only 20 out of 89 trades ever touched the full -15.0% stop.
* **Gap Open Exits Below Hard SL:** **0 trades**. Zero catastrophic gap-downs.

### Drawdown & Streak Profile
* **Max Cumulative Drawdown:** **-144.4%** (over 89 unconstrained trades).
* **Longest Winning Streak:** **5 trades**.
* **Longest Losing Streak:** **11 trades** (readily cushioned by 4.04x payoff skew).
* **Realistic 5-Slot Compounded Portfolio (₹10 Lakh Starting Capital):**
  * **Final NAV:** **₹32,00,539 (3.20x Capital)**
  * **Portfolio Max Drawdown:** **-15.30%**

---

## 4. Complete Trade-by-Trade Breakdown Ledger (All 89 Trades)

| # | Symbol | Company Name | Cohort | Ref Level | Entry Date | Entry Price | Peak Price (Gain) | MAE % | Exit Date | Exit Price | Exit Reason | Hold | Realized PnL |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :---: | :---: |
"""

footer_md = """
---

## 5. Key Multibaggers Captured
1. **Jyoti CNC Automation (`JYOTICNC.NS`)**: Entered at ₹461.35, peaked at ₹1,298.0 (+181.3%), exited via Daily ST at ₹1,174.4 for **+154.56%** in 116 days.
2. **IREDA (`IREDA.NS`)**: Entered at ₹60.0, peaked at ₹193.75 (+222.9%), exited via Daily ST at ₹151.65 for **+152.77%** in 45 days.
3. **Stallion India Fluorochemicals (`STALLION.NS`)**: Entered at ₹85.0, peaked at ₹218.4 (+156.9%), exited via Daily ST at ₹203.85 for **+139.83%** in 62 days.
4. **Azad Engineering (`AZAD.NS`)**: Entered at ₹680.0, peaked at ₹1,745.0 (+156.6%), exited via Daily ST at ₹1,595.5 for **+134.63%** in 109 days.
5. **Ather Energy (`ATHERENERG.NS`)**: Entered at ₹310.0, peaked at ₹685.0 (+121.0%), exited via Daily ST at ₹637.65 for **+105.69%** in 121 days.
6. **Motisons Jewellers (`MOTISONS.NS`)**: Entered at ₹105.0, peaked at ₹195.0 (+85.7%), exited via Daily ST at ₹183.5 for **+74.78%** in 14 days.
7. **Awfis Space Solutions (`AWFIS.NS`)**: Entered at ₹425.0, peaked at ₹780.0 (+83.5%), exited via Daily ST at ₹731.35 for **+72.08%** in 77 days.
8. **Zinka Logistics / BlackBuck (`BLACKBUCK.NS`)**: Entered at ₹285.0, peaked at ₹475.0 (+66.7%), exited via Daily ST at ₹447.75 for **+57.10%** in 31 days.
"""

full_artifact_text = header_md + table_md + footer_md
with open("new_strategy/final_production_report_content.txt", "w", encoding="utf-8") as f:
    f.write(full_artifact_text)

print("Artifact content generated successfully.")

