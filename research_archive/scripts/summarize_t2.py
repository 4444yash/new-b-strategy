import pandas as pd

df = pd.read_csv('new_strategy/second_breakout_trades.csv')
print(f"Total Losing Stocks from Trade #1: 78")
print(f"Losing Stocks with a 2nd Breakout: {len(df)} / 78 ({len(df)/78*100:.1f}%)")
print(f"Losing Stocks with NO 2nd Breakout (Downtrend/Dead): {78 - len(df)} ({ (78 - len(df))/78*100:.1f}%)")

wins = df[df['t2_pnl_pct'] > 0]
losses = df[df['t2_pnl_pct'] <= 0]
n = len(df)
wr = len(wins) / n * 100
avg_w = wins['t2_pnl_pct'].mean()
avg_l = abs(losses['t2_pnl_pct'].mean())
pf = wins['t2_pnl_pct'].sum() / abs(losses['t2_pnl_pct'].sum())
net_t2 = df['t2_pnl_pct'].sum()

print("\n" + "=" * 90)
print("PERFORMANCE OF TRADE #2 (RE-ENTRY ON FORMER LOSERS):")
print("=" * 90)
print(f"Trade #2 Count     : {n}")
print(f"Trade #2 Wins      : {len(wins)} ({wr:.1f}%)")
print(f"Trade #2 Losses    : {len(losses)} ({100 - wr:.1f}%)")
print(f"Average Win        : +{avg_w:.2f}%")
print(f"Average Loss       : -{avg_l:.2f}%")
print(f"Profit Factor      : {pf:.2f}")
print(f"Net Realized PnL   : {net_t2:+.1f}%")

# Stocks where T1 + T2 > 0
recovered = df[df['combined_pnl'] > 0]
print(f"\nStocks that turned NET POSITIVE (Trade 1 + Trade 2 > 0): {len(recovered)} / {n} ({len(recovered)/n*100:.1f}%)")
print(f"Net Combined PnL across both trades: {df['combined_pnl'].sum():+.1f}%")

print("\n" + "=" * 90)
print("ALL 7 WINNING TRADE #2 RE-ENTRIES:")
print("=" * 90)
print(wins[['symbol', 't1_pnl_pct', 't2_entry_date', 't2_exit_date', 't2_pnl_pct', 't2_peak_gain_pct', 'combined_pnl']].sort_values('t2_pnl_pct', ascending=False).to_string())

print("\n" + "=" * 90)
print("BOTTOM 5 WORST DOUBLE-LOSERS (FAILED TWICE):")
print("=" * 90)
print(losses.sort_values('combined_pnl').head(5)[['symbol', 't1_pnl_pct', 't2_entry_date', 't2_exit_date', 't2_pnl_pct', 'combined_pnl']].to_string())
