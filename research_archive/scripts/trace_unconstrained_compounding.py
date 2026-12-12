import pandas as pd
import numpy as np

oos_df = pd.read_csv("new_strategy/oos_trades.csv")
oos_df['exit_dt'] = pd.to_datetime(oos_df['exit_date'])
sorted_df = oos_df.sort_values('exit_dt').reset_index(drop=True)

equity = 100.0
curve = []
for idx, r in sorted_df.iterrows():
    pnl = r['pnl_pct']
    equity *= (1.0 + 0.20 * (pnl / 100.0))
    curve.append({
        "trade_num": idx + 1,
        "symbol": r['symbol'],
        "exit_date": r['exit_date'],
        "pnl_pct": pnl,
        "equity": equity
    })

cdf = pd.DataFrame(curve)
cdf['peak'] = cdf['equity'].cummax()
cdf['dd'] = (cdf['equity'] - cdf['peak']) / cdf['peak'] * 100

print("=" * 80)
print("UNCONSTRAINED SEQUENTIAL COMPOUNDING TIMELINE (FIRST 15 & LAST 15 TRADES):")
print("=" * 80)
print(cdf.head(15).to_string(index=False))
print("\n... [MIDDLE TRADES] ...\n")
print(cdf.tail(15).to_string(index=False))

print(f"\nPeak Equity Reached: {cdf['peak'].max():.2f} on {cdf.loc[cdf['equity'].idxmax()]['exit_date']}")
print(f"Max Drawdown: {cdf['dd'].min():.2f}%")
print(f"Final Equity: {cdf['equity'].iloc[-1]:.2f} (Net Return: {cdf['equity'].iloc[-1] - 100.0:+.2f}%)")
