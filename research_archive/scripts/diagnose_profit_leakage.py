import pandas as pd
import numpy as np

df = pd.read_csv("new_strategy/ladder_vs_base_full_audit.csv")
winners = df[df['ladder_pnl_pct'] > 0]
losers = df[df['ladder_pnl_pct'] <= 0]

print("=" * 80)
print("PROFIT LEAKAGE DIAGNOSTIC (ALL 118 TRADES - LADDER SUPERTREND)")
print("=" * 80)
print(f"Total Trades: {len(df)} | Winners: {len(winners)} | Losers: {len(losers)}")
print(f"Total Gross Profit (Winners): +{winners['ladder_pnl_pct'].sum():.1f}%")
print(f"Total Gross Loss  (Losers):   {losers['ladder_pnl_pct'].sum():.1f}%")
print(f"Net PnL: {df['ladder_pnl_pct'].sum():.1f}%")
print()
print(f"Average Peak Gain (Winners): +{winners['peak_gain_pct'].mean():.1f}%")
print(f"Average Realized PnL (Winners): +{winners['ladder_pnl_pct'].mean():.1f}%")
giveback_pts = (winners['peak_gain_pct'] - winners['ladder_pnl_pct'])
print(f"Average Giveback (Winners): {giveback_pts.mean():.1f}% points")
print(f"Total Giveback (Winners): {giveback_pts.sum():.1f}% points leaked!")
print()
print(f"Average Peak Gain (Losers): +{losers['peak_gain_pct'].mean():.1f}%")
print(f"Average Realized Loss: {losers['ladder_pnl_pct'].mean():.1f}%")
print()

# Winners who peaked above 50% but gave back massively
big_giveback = winners[(winners['peak_gain_pct'] > 50) & (giveback_pts.loc[winners.index] > 30)].sort_values(by='peak_gain_pct', ascending=False)
print("Winners with PEAK > 50% and GIVEBACK > 30%:")
for _, r in big_giveback.iterrows():
    gb = r['peak_gain_pct'] - r['ladder_pnl_pct']
    print(f"  {r['symbol']:20s}  Peak: +{r['peak_gain_pct']:6.1f}%  Exit: +{r['ladder_pnl_pct']:6.1f}%  Giveback: {gb:6.1f}%  Reason: {r['ladder_reason']}")
print()

# Losers who had significant peak gains before turning into a full loss (Round trips)
pumped_losers = losers[losers['peak_gain_pct'] > 20].sort_values(by='peak_gain_pct', ascending=False)
print(f"Round-tripped Losers (Peaked > +20% but exited as LOSS/BE): {len(pumped_losers)}")
for _, r in pumped_losers.iterrows():
    trip = r['peak_gain_pct'] - r['ladder_pnl_pct']
    print(f"  {r['symbol']:20s}  Peak: +{r['peak_gain_pct']:6.1f}%  Exit: {r['ladder_pnl_pct']:6.1f}%  Peak->Exit Drop: {trip:6.1f}%  Reason: {r['ladder_reason']}")
print()

# Quick losers - lost money with zero peak gain
quick_losers = losers[losers['peak_gain_pct'] < 10]
print(f"Quick Losers (never gained even 10%): {len(quick_losers)} trades")
print(f"  Average loss: {quick_losers['ladder_pnl_pct'].mean():.1f}%")
print(f"  Sum of losses: {quick_losers['ladder_pnl_pct'].sum():.1f}%")
print()

# Exit reasons breakdown
print("Exit Reasons Breakdown (All Trades):")
print(df['ladder_reason'].value_counts())
