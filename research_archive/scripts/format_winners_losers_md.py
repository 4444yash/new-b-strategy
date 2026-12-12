import pandas as pd

w_df = pd.read_csv("new_strategy/all_118_winners.csv")
l_df = pd.read_csv("new_strategy/all_118_losers.csv")

def format_table(df, title):
    lines = []
    lines.append(f"### {title} (Total: {len(df)})\n")
    lines.append("| # | Symbol | Company Name | Set | Entry Date | Entry (Rs) | Exit Date | Exit (Rs) | PnL (%) | Peak MFE (%) | Wks | Exit Reason |")
    lines.append("| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |")
    for idx, r in df.iterrows():
        pnl_str = f"**+{r['pnl_pct']:.1f}%**" if r['pnl_pct'] > 0 else f"**{r['pnl_pct']:.1f}%**"
        lines.append(f"| {idx+1} | `{r['symbol']}` | {r['name'][:28]} | {r['dataset']} | {r['entry_date']} | {r['entry_price']:.2f} | {r['exit_date']} | {r['exit_price']:.2f} | {pnl_str} | +{r['peak_gain_pct']:.1f}% | {int(r['hold_weeks'])} | {r['exit_reason']} |")
    return "\n".join(lines)

with open("new_strategy/winners_table.md", "w", encoding="utf-8") as f:
    f.write(format_table(w_df, "COMPLETE LIST OF ALL WINNING TRADES"))

with open("new_strategy/losers_table.md", "w", encoding="utf-8") as f:
    f.write(format_table(l_df, "COMPLETE LIST OF ALL LOSING TRADES"))

print("Markdown tables written successfully!")
