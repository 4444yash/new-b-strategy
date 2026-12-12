import pandas as pd

master = pd.read_csv('new_strategy/master_all_325_ipo_trades.csv')
losses = master.sort_values(by='pnl_pct', ascending=True)
print("=== 15 WORST SINGLE TRADES ACROSS ALL 325 TRADES ===")
print(losses[['cohort', 'symbol', 'name', 'entry_date', 'entry_price', 'exit_date', 'exit_price', 'pnl_pct', 'exit_reason']].head(15).to_string())

# Check how many trades have loss < -7.0%
slippage_losses = master[master['pnl_pct'] < -7.0]
print(f"\nTrades with loss strictly worse than -7.0%: {len(slippage_losses)}")
if len(slippage_losses) > 0:
    print(slippage_losses[['cohort', 'symbol', 'entry_date', 'entry_price', 'exit_date', 'exit_price', 'pnl_pct', 'exit_reason']])

