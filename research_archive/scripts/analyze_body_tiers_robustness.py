import os
import pandas as pd
import numpy as np

# Load the reconciled 118 trades
df = pd.read_csv("new_strategy/reconciled_118_body.csv")

print("=" * 80)
print("1. SPOT-CHECK 5 SPECIFIC TRADES AGAINST RAW WEEKLY CSVs")
print("=" * 80)

spot_tickers = ["IREDA.NS", "MVKAGRO.NS", "TAC.NS", "K2INFRA.NS", "DOMS.NS"]

dev_cache = "new_strategy/data_cache"
oos_cache = "new_strategy/oos_data_cache"

for sym in spot_tickers:
    row = df[df['symbol'] == sym].iloc[0]
    sig_dt = row['signal_date']
    
    # Path
    p_dev = os.path.join(dev_cache, f"{sym}.csv")
    p_oos = os.path.join(oos_cache, f"{sym}.csv")
    w_path = p_dev if os.path.exists(p_dev) else p_oos
    
    raw_df = pd.read_csv(w_path)
    raw_df['date_str'] = pd.to_datetime(raw_df['date']).dt.strftime('%Y-%m-%d')
    raw_match = raw_df[raw_df['date_str'] == sig_dt].iloc[0]
    
    print(f"\nTicker: {sym} ({row['name']}) | Dataset: {row['dataset']} | Outcome: {row['outcome']} ({row['ladder_pnl_pct']:+.2f}%)")
    print(f"  Signal Date : {sig_dt}")
    print(f"  Raw CSV Open: {raw_match['open']:.2f} | Close: {raw_match['close']:.2f} | High: {raw_match['high']:.2f} | Low: {raw_match['low']:.2f}")
    print(f"  Reconciled  : Open: {row['open']:.2f} | Close: {row['close']:.2f} | Body Pts: {row['body_pts']:+.2f}")
    print(f"  Body % (vs Open) : {row['body_pct_open']:+.2f}%")
    print(f"  Body % (vs Close): {row['body_pct_close']:+.2f}%")

print("\n" + "=" * 80)
print("2. BODY TIER ANALYSIS (ALL 118 TRADES)")
print("=" * 80)

bins = [-100, 5, 10, 20, 1000]
labels = ["Sub-5% Body", "5% to 10% Body", "10% to 20% Body", "20%+ Body"]
df['tier'] = pd.cut(df['body_pct_open'], bins=bins, labels=labels, right=False)

def print_tiers(data, title):
    print(f"\n--- {title} (N = {len(data)}) ---")
    for name, group in data.groupby('tier', observed=False):
        n = len(group)
        if n == 0:
            continue
        w = len(group[group['outcome'] == 'WIN'])
        l = len(group[group['outcome'] == 'LOSS'])
        wr = (w / n) * 100.0
        net_pnl = group['ladder_pnl_pct'].sum()
        avg_pnl = group['ladder_pnl_pct'].mean()
        med_pnl = group['ladder_pnl_pct'].median()
        print(f"{name:<18}: {n:>2} trades | WR: {wr:>5.1f}% ({w:>2}W / {l:>2}L) | Net PnL: {net_pnl:>+8.1f}% | Avg: {avg_pnl:>+6.2f}% | Med: {med_pnl:>+5.1f}%")

print_tiers(df, "ALL 118 TRADES")

# 3. Exclude Top 3 Winners
top3 = df.nlargest(3, 'ladder_pnl_pct')
print("\n" + "=" * 80)
print("3. EXCLUDING TOP 3 MULTIBAGGERS (ROBUSTNESS TEST)")
print("=" * 80)
for idx, r in top3.iterrows():
    print(f"  Removed Outlier: {r['symbol']} ({r['name']}) -> PnL: {r['ladder_pnl_pct']:+.1f}% | Body %: {r['body_pct_open']:+.2f}% (Tier: {r['tier']})")

df_no_top3 = df.drop(top3.index)
print_tiers(df_no_top3, "115 TRADES (TOP 3 WINNERS EXCLUDED)")

# 4. Permutation Test
print("\n" + "=" * 80)
print("4. MONTE CARLO PERMUTATION TEST (10,000 SHUFFLES)")
print("=" * 80)
# We test: Is the low win rate of Sub-5% tier (1 win in 15 trades = 6.7%) statistically significant?
# Or if we randomly draw 15 trades from the 118 pool, how often do we get <= 1 win?

np.random.seed(42)
n_sims = 10000
sub5_n = len(df[df['tier'] == 'Sub-5% Body'])
observed_sub5_wins = len(df[(df['tier'] == 'Sub-5% Body') & (df['outcome'] == 'WIN')])
observed_sub5_pnl = df[df['tier'] == 'Sub-5% Body']['ladder_pnl_pct'].sum()

pool_outcomes = (df['outcome'] == 'WIN').values
pool_pnls = df['ladder_pnl_pct'].values

sim_wins = []
sim_pnls = []

for _ in range(n_sims):
    idx_sample = np.random.choice(len(df), size=sub5_n, replace=False)
    sim_wins.append(pool_outcomes[idx_sample].sum())
    sim_pnls.append(pool_pnls[idx_sample].sum())

sim_wins = np.array(sim_wins)
sim_pnls = np.array(sim_pnls)

p_val_wins = (sim_wins <= observed_sub5_wins).mean()
p_val_pnl = (sim_pnls <= observed_sub5_pnl).mean()

print(f"Sub-5% Sample Size : {sub5_n} trades")
print(f"Observed Wins      : {observed_sub5_wins} / {sub5_n} ({observed_sub5_wins/sub5_n*100:.1f}%)")
print(f"Expected Wins (Pool Avg): {sub5_n * (40/118):.1f} wins ({40/118*100:.1f}%)")
print(f"Permutation p-value for Wins (P(wins <= {observed_sub5_wins})) : {p_val_wins:.4f} ({p_val_wins*100:.2f}%)")
print(f"Observed Net PnL   : {observed_sub5_pnl:+.1f}%")
print(f"Expected Net PnL (Pool Avg): {sub5_n * (df['ladder_pnl_pct'].mean()):+.1f}%")
print(f"Permutation p-value for PnL  (P(pnl <= {observed_sub5_pnl:.1f}%)): {p_val_pnl:.4f} ({p_val_pnl*100:.2f}%)")
