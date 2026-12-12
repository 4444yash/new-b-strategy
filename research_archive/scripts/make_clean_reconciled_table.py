import pandas as pd

df = pd.read_csv("new_strategy/reconciled_118_body.csv")

lines = []
lines.append("# Reconciled Breakout Candle Body % Table (All 118 Trades)\n")
lines.append("> [!IMPORTANT]")
lines.append("> **Data Provenance**: Directly extracted by joining `finalist_breakout_low.csv` (57 IS trades) and `oos_trades.csv` (61 OOS trades) against the raw weekly OHLCV cache (`data_cache/` and `oos_data_cache/`), and merged with `ladder_vs_base_full_audit.csv` for frozen ladder PnL.")
lines.append("> ")
lines.append("> **Formula**:  ")
lines.append("> $$\\text{Body \\% (vs Open)} = \\frac{\\text{Close} - \\text{Open}}{\\text{Open}} \\times 100\\%$$\n")

lines.append("--- \n")
lines.append("### Complete Table of All 118 Trades\n")
lines.append("| # | Symbol | Company Name | Set | Signal Date | Open (₹) | Close (₹) | Body (₹) | Body % (vs Open) | Outcome | Ladder PnL |")
lines.append("| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")

for idx, r in df.iterrows():
    num = idx + 1
    sym = r['symbol']
    name = r['name']
    dset = r['dataset']
    sig_dt = r['signal_date']
    s_open = f"₹{r['open']:,.2f}"
    s_close = f"₹{r['close']:,.2f}"
    pts = f"₹{r['body_pts']:+,.2f}"
    pct_open = f"**{r['body_pct_open']:+.2f}%**"
    outcome = "**WIN**" if r['outcome'] == 'WIN' else "LOSS"
    pnl = f"{r['ladder_pnl_pct']:+.1f}%"
    
    cache_path = f"file:///c:/Users/ASAD/Desktop/v42/new_strategy/{'data_cache' if dset=='IS' else 'oos_data_cache'}/{sym}.csv"
    link = f"[`{sym}`]({cache_path})"
    lines.append(f"| {num} | {link} | {name} | {dset} | {sig_dt} | {s_open} | {s_close} | {pts} | {pct_open} | {outcome} | {pnl} |")

with open("new_strategy/reconciled_118_body_table.md", "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print("Created new_strategy/reconciled_118_body_table.md successfully!")
