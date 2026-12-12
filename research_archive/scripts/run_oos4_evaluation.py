import os
import pandas as pd
import numpy as np

# Load production engine functions
from production_strategy_engine import prepare_stock_daily_data, find_friday_close_breakout, execute_locked_strategy

# Load status
status_df = pd.read_csv("new_strategy/oos4_stocks_status.csv")
valid_ipos = status_df[status_df['status'] == 'LISTED'].copy().reset_index(drop=True)

print(f"Total OOS 4 Mainboard IPOs to Evaluate: {len(valid_ipos)}")

trades = []
no_breakout = []

for _, r in valid_ipos.iterrows():
    sym = r['symbol']
    name = r['name']
    csv_file = f"new_strategy/oos4_cache/{sym}.csv"
    
    if not os.path.exists(csv_file):
        continue
        
    df = pd.read_csv(csv_file)
    if len(df) < 6:
        continue
        
    # Prepare indicators
    df = prepare_stock_daily_data(df)
    
    # Find breakout
    bo = find_friday_close_breakout(df)
    
    if bo:
        res = execute_locked_strategy(df, bo)
        res['symbol'] = sym
        res['name'] = name
        res['ref_level'] = bo['ref_level']
        res['signal_date'] = bo['signal_date']
        trades.append(res)
    else:
        no_breakout.append({
            'symbol': sym,
            'name': name
        })

df_trades = pd.DataFrame(trades)
if len(df_trades) > 0:
    df_trades['entry_date_dt'] = pd.to_datetime(df_trades['entry_date'])
    df_trades = df_trades.sort_values('entry_date_dt').reset_index(drop=True)
    df_trades.drop(columns=['entry_date_dt'], inplace=True)

# Save OOS 4 CSV
oos4_csv = "new_strategy/oos4_trade_breakdown.csv"
df_trades.to_csv(oos4_csv, index=False)

print(f"\nBreakouts Triggered in OOS 4: {len(df_trades)} out of {len(valid_ipos)} stocks")
print(f"Stocks without Breakout: {len(no_breakout)}")

if len(df_trades) > 0:
    n = len(df_trades)
    w = df_trades[df_trades['is_winner']]
    l = df_trades[~df_trades['is_winner']]
    wr = len(w) / n * 100.0 if n > 0 else 0
    aw = w['pnl_pct'].mean() if len(w) > 0 else 0
    al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
    payoff = aw / al if al > 0 else np.nan
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 else np.nan
    net = df_trades['pnl_pct'].sum()
    days = df_trades['hold_days'].mean()
    w_days = w['hold_days'].mean() if len(w) > 0 else 0
    l_days = l['hold_days'].mean() if len(l) > 0 else 0
    
    df_trades['cum_pnl'] = df_trades['pnl_pct'].cumsum()
    df_trades['hwm'] = df_trades['cum_pnl'].cummax()
    df_trades['dd'] = df_trades['cum_pnl'] - df_trades['hwm']
    max_dd = df_trades['dd'].min()
    
    print("=" * 115)
    print("OUT-OF-SAMPLE BATCH 4 (OOS 4) PERFORMANCE SCORECARD")
    print("=" * 115)
    print(f"Total Valid IPOs Analyzed:        {len(valid_ipos)}")
    print(f"IPOs Triggering Breakout:         {n} ({n/len(valid_ipos)*100:.1f}%)")
    print(f"Win Rate:                         {wr:.1f}% ({len(w)} Wins / {len(l)} Losses)")
    print(f"Average Winner:                   +{aw:.1f}%")
    print(f"Average Loser:                    -{al:.1f}%")
    print(f"Win/Loss Payoff Ratio:            {payoff:.2f}x")
    print(f"Profit Factor (PF):               {pf:.2f}")
    print(f"Total Net PnL (Unconstrained):    {net:+.1f}%")
    print(f"Max Paper Drawdown:               {max_dd:.1f}%")
    print(f"Average Holding Duration:         {days:.1f} days (Winners: {w_days:.1f}d, Losers: {l_days:.1f}d)")
    print("=" * 115)
    
    print("\nCOMPLETE TRADE LEDGER (OOS 4):")
    cols_to_show = ['symbol', 'name', 'ref_level', 'entry_date', 'entry_price', 'peak_gain_pct', 'exit_date', 'exit_price', 'exit_reason', 'hold_days', 'pnl_pct']
    print(df_trades[cols_to_show].to_string(index=False))

