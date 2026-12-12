import pandas as pd

df = pd.read_csv("new_strategy/all_118_losers_drawdown.csv")

lines = []
lines.append("### COMPLETE LIST OF ALL 77 LOSERS WITH PLANNED RISK & MAE\n")
lines.append("| # | Symbol | Company Name | Set | Entry (Rs) | Initial Stop (Rs) | Planned Risk (%) | MAE / Low Dip (%) | Exit (Rs) | Realized PnL | Peak MFE (%) | Wks | Exit Reason |")
lines.append("| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |")

for idx, r in df.iterrows():
    pnl_str = f"**{r['pnl_pct']:.1f}%**"
    risk_str = f"**{r['planned_risk_pct']:.1f}%**" if pd.notnull(r['planned_risk_pct']) else "N/A"
    mae_str = f"**{r['mae_pct']:.1f}%**"
    mfe_str = f"+{r['peak_gain_pct']:.1f}%"
    stop_str = f"{r['initial_stop']:.2f}" if pd.notnull(r['initial_stop']) else "N/A"
    lines.append(f"| {idx+1} | `{r['symbol']}` | {r['name'][:24]} | {r['dataset']} | {r['entry_price']:.2f} | {stop_str} | {risk_str} | {mae_str} | {r['exit_price']:.2f} | {pnl_str} | {mfe_str} | {int(r['hold_weeks'])} | {r['exit_reason']} |")

table_str = "\n".join(lines)
with open("new_strategy/losers_risk_mae_table.md", "w", encoding="utf-8") as f:
    f.write(table_str)

print("Saved losers_risk_mae_table.md successfully!")
