"""
Export all losing trades for manual inspection.
"""
import pandas as pd
import os

WORKSPACE = r"c:\Users\ASAD\Desktop\v42"
f_brk = os.path.join(WORKSPACE, "new_strategy", "finalist_breakout_low.csv")
f_opw = os.path.join(WORKSPACE, "new_strategy", "finalist_opw_plus5.csv")

df_brk = pd.read_csv(f_brk)
df_opw = pd.read_csv(f_opw)

losses_brk = df_brk[df_brk['pnl_pct'] <= 0].sort_values('entry_date').reset_index(drop=True)
losses_opw = df_opw[df_opw['pnl_pct'] <= 0].sort_values('entry_date').reset_index(drop=True)

out_brk_csv = os.path.join(WORKSPACE, "new_strategy", "losing_trades_breakout_low.csv")
out_opw_csv = os.path.join(WORKSPACE, "new_strategy", "losing_trades_opw_plus5.csv")

losses_brk.to_csv(out_brk_csv, index=False)
losses_opw.to_csv(out_opw_csv, index=False)

print(f"Saved {len(losses_brk)} losing trades to {out_brk_csv}")
print(f"Saved {len(losses_opw)} losing trades to {out_opw_csv}")

print("\n" + "=" * 165)
print("ALL 34 LOSING TRADES: FINALIST 1 (BREAKOUT CANDLE LOW)")
print("=" * 165)
print(f"| {'#':<2} | {'Company':<25} | {'Symbol':<14} | {'Entry Date':<10} | {'Entry':>8} | {'Stop':>8} | {'Risk%':>6} | {'Exit Date':<10} | {'Exit':>8} | {'P&L%':>8} | {'Peak%':>8} | {'Wks':>3} | {'Exit Reason':<18} |")
print("-" * 165)

for idx, r in losses_brk.iterrows():
    pnl_str = f"{r['pnl_pct']:>+7.2f}%"
    peak_str = f"{r['peak_gain_pct']:>+7.2f}%"
    risk_str = f"{r['initial_stop_pct']:>+5.1f}%"
    print(f"| {idx+1:<2} | {r['name'][:25]:<25} | {r['symbol']:<14} | {r['entry_date']:<10} | {r['entry_price']:>8.2f} | {r['initial_stop']:>8.2f} | {risk_str} | {r['exit_date']:<10} | {r['exit_price']:>8.2f} | {pnl_str} | {peak_str} | {r['hold_weeks']:>3} | {r['exit_reason'][:18]:<18} |")

print("=" * 165)
