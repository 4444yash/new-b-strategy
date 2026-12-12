import pandas as pd
import ast

df = pd.read_csv('new_strategy/trailing_stop_sweep_results.csv')
target_keys = ['st_3.0', 'atr_ratchet_3.0', 'low10', 'chandelier_3atr', 'breakeven_at_20_st3', 'staged_ladder']

print("=" * 115)
print(f"{'Model':<42} | {'PF':<5} | {'Net PnL':<9} | {'MaxDD':<8} | {'IS (Dev) Net':<14} | {'OOS 1 Net':<14} | {'OOS 2 Net'}")
print("=" * 115)

for _, r in df.iterrows():
    if r['model_key'] in target_keys:
        cohorts = ast.literal_eval(r['cohort_pfs'])
        is_net = f"{cohorts[0][2]:+.1f}% (PF {cohorts[0][1]:.2f})"
        oos1_net = f"{cohorts[1][2]:+.1f}% (PF {cohorts[1][1]:.2f})"
        oos2_net = f"{cohorts[2][2]:+.1f}% (PF {cohorts[2][1]:.2f})"
        print(f"{r['label']:<42} | {r['pf']:4.2f} | {r['net']:+8.1f}% | {r['max_dd']:7.1f}% | {is_net:<14} | {oos1_net:<14} | {oos2_net}")
print("=" * 115)

