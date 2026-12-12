import pandas as pd

df = pd.read_csv("new_strategy/all_118_winners_drawdown.csv")

lines = []
lines.append("### COMPLETE LIST OF ALL 41 WINNERS WITH DRAWDOWN METRICS\n")
lines.append("| # | Symbol | Company Name | Set | Entry (Rs) | Peak (Rs) | Exit (Rs) | Realized PnL | Peak MFE (%) | Max Dip from Entry (MAE) | Max Pullback from Peak | Wks |")
lines.append("| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")

for idx, r in df.iterrows():
    mae_str = f"**{r['mae_pct']:.1f}%**" if r['mae_pct'] < 0 else "0.0% (None)"
    pb_str = f"**{r['max_peak_dd']:.1f}%**"
    pnl_str = f"**+{r['pnl_pct']:.1f}%**"
    mfe_str = f"+{r['peak_gain_pct']:.1f}%"
    lines.append(f"| {idx+1} | `{r['symbol']}` | {r['name'][:24]} | {r['dataset']} | {r['entry_price']:.2f} | {r['peak_price']:.2f} | {r['exit_price']:.2f} | {pnl_str} | {mfe_str} | {mae_str} | {pb_str} | {int(r['hold_weeks'])} |")

table_str = "\n".join(lines)
with open("new_strategy/winners_drawdown_table.md", "w", encoding="utf-8") as f:
    f.write(table_str)

print("Saved winners_drawdown_table.md successfully!")
