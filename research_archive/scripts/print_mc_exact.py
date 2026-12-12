import pandas as pd
import numpy as np

master = pd.read_csv('new_strategy/master_all_295_ipo_trades.csv')
returns = master['pnl_pct'].values / 100.0

np.random.seed(42)
n_sims = 10000
mc_results = []
mc_drawdowns = []

for _ in range(n_sims):
    sim_returns = np.random.choice(returns, size=len(returns), replace=True)
    equity = 1.0
    peak = 1.0
    max_dd = 0.0
    for r in sim_returns:
        pos_pnl = 0.20 * r
        equity *= (1.0 + pos_pnl)
        if equity > peak:
            peak = equity
        dd = (peak - equity) / peak
        if dd > max_dd:
            max_dd = dd
    mc_results.append(equity)
    mc_drawdowns.append(max_dd)

mc_results = np.array(mc_results)
mc_drawdowns = np.array(mc_drawdowns)

print(f"Total Simulations: {n_sims}")
print(f"5th Percentile:  Rs {np.percentile(mc_results, 5)*1000000:,.0f} ({np.percentile(mc_results, 5):.2f}x)")
print(f"25th Percentile: Rs {np.percentile(mc_results, 25)*1000000:,.0f} ({np.percentile(mc_results, 25):.2f}x)")
print(f"50th Percentile: Rs {np.percentile(mc_results, 50)*1000000:,.0f} ({np.percentile(mc_results, 50):.2f}x)")
print(f"75th Percentile: Rs {np.percentile(mc_results, 75)*1000000:,.0f} ({np.percentile(mc_results, 75):.2f}x)")
print(f"95th Percentile: Rs {np.percentile(mc_results, 95)*1000000:,.0f} ({np.percentile(mc_results, 95):.2f}x)")
print(f"\nProb > 1.0x (Profitable): {(mc_results > 1.0).mean()*100:.2f}%")
print(f"Prob >= 2.0x (Doubled):   {(mc_results >= 2.0).mean()*100:.2f}%")
print(f"Prob >= 3.0x (Tripled):   {(mc_results >= 3.0).mean()*100:.2f}%")
print(f"Prob Ruin (>50% Loss):    {(mc_results < 0.5).mean()*100:.4f}%")
print(f"Median Max DD:            {np.median(mc_drawdowns)*100:.2f}%")
print(f"95th Pct Max DD:          {np.percentile(mc_drawdowns, 95)*100:.2f}%")
print(f"Worst Max DD:             {np.max(mc_drawdowns)*100:.2f}%")

