import pandas as pd

df = pd.read_csv("new_strategy/all_118_breakout_candles_tr.csv")

md_content = """# True Range (TR) of Breakout Candles Across All 118 Trades

> [!NOTE]
> **True Range Definition**: 
> $$TR = \\max(\\text{High}_t - \\text{Low}_t, |\\text{High}_t - \\text{Close}_{t-1}|, |\\text{Low}_t - \\text{Close}_{t-1}|)$$
> **True Range % ($TR\\%$)**: 
> $$TR\\% = \\frac{TR}{\\text{Close}_{t-1}} \\times 100$$
> The **Breakout Candle** is the weekly signal candle that closed above the IPO Opening Week High, immediately preceding Monday morning market entry.

---

### Summary Findings
- **Average True Range %**: **23.79%** (Median: **21.52%**)
- **Min True Range %**: **4.25%** (`INM.NS`)
- **Max True Range %**: **73.78%** (`OWAIS.NS`)
- **Winners (N=40)**: Average TR% = **24.92%** (Median: **22.62%**)
- **Losers (N=78)**: Average TR% = **23.20%** (Median: **21.35%**)

#### TR% Performance by Range Tier:
- **Tight Breakout Candle ($TR\\% < 10\\%$)**: 10 trades | **10.0% Win Rate** (1W / 9L) | Net PnL: -5.0%
- **Moderate Breakout Candle ($10\\% \\le TR\\% < 20\\%$)**: 38 trades | **36.8% Win Rate** (14W / 24L) | Net PnL: **+1,109.7%**
- **Wide Breakout Candle ($20\\% \\le TR\\% < 30\\%$)**: 46 trades | **37.0% Win Rate** (17W / 29L) | Net PnL: **+998.6%**
- **Mega Range Breakout Candle ($TR\\% \\ge 30\\%$)**: 24 trades | **33.3% Win Rate** (8W / 16L) | Net PnL: **+189.6%**

---

### Full Table of All 118 Breakout Candles

| # | Symbol | Company Name | Breakout Week | Low (₹) | High (₹) | Close (₹) | True Range (₹) | True Range % | Outcome | Realized PnL |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
"""

for idx, r in df.iterrows():
    pnl_str = f"+{r['pnl_pct']:.1f}%" if r['pnl_pct'] > 0 else f"{r['pnl_pct']:.1f}%"
    status_str = f"**{r['outcome']}**" if r['outcome'] == 'WIN' else "LOSS"
    md_content += f"| {r['num']} | [`{r['symbol']}`](file:///c:/Users/ASAD/Desktop/v42/new_strategy/daily_cache/{r['symbol']}.csv) | {r['name']} | {r['signal_date']} | ₹{r['low']:,.2f} | ₹{r['high']:,.2f} | ₹{r['close']:,.2f} | ₹{r['true_range']:,.2f} | **{r['true_range_pct']:.2f}%** | {status_str} | {pnl_str} |\n"

with open("new_strategy/all_118_breakout_candles_table.md", "w", encoding="utf-8") as f:
    f.write(md_content)

print(f"Generated all_118_breakout_candles_table.md successfully with {len(df)} rows.")
