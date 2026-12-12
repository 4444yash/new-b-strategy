import pandas as pd

df = pd.read_csv('new_strategy/macro_and_fundamental_audit.csv')
is_df = pd.read_csv('new_strategy/finalist_breakout_low.csv')
oos_df = pd.read_csv('new_strategy/oos_trades.csv')
meta = pd.concat([is_df, oos_df], ignore_index=True)
df = df.merge(meta[['symbol', 'entry_date', 'entry_bar_idx']], on=['symbol', 'entry_date'], how='left')

all_trades = df
no_danger_zone = df[~((df['entry_bar_idx'] >= 5) & (df['entry_bar_idx'] <= 12))]

def get_stats_dict(sub):
    n = len(sub)
    w = sub[sub['ladder_pnl_pct'] > 0]
    l = sub[sub['ladder_pnl_pct'] <= 0]
    wr = len(w)/n*100
    avg_w = w['ladder_pnl_pct'].mean()
    avg_l = abs(l['ladder_pnl_pct'].mean())
    pf = w['ladder_pnl_pct'].sum() / abs(l['ladder_pnl_pct'].sum())
    net = sub['ladder_pnl_pct'].sum()
    exp = (wr/100*avg_w) - ((1-wr/100)*avg_l)
    return {'n': n, 'wr': wr, 'avg_w': avg_w, 'avg_l': avg_l, 'pf': pf, 'exp': exp, 'net': net}

s_all = get_stats_dict(all_trades)
s_fil = get_stats_dict(no_danger_zone)

print("=" * 105)
print("EXCLUDING THE SEBI ANCHOR DANGER ZONE (WEEKS 5 TO 12):")
print("=" * 105)
print(f"All 118 Trades            : Trades={s_all['n']} | WR={s_all['wr']:.1f}% | Avg W=+{s_all['avg_w']:.1f}% | Avg L=-{s_all['avg_l']:.1f}% | PF={s_all['pf']:.2f} | Exp=+{s_all['exp']:.2f}% | Net={s_all['net']:+8.1f}%")
print(f"Excluding Anchor Danger Wk: Trades={s_fil['n']} | WR={s_fil['wr']:.1f}% | Avg W=+{s_fil['avg_w']:.1f}% | Avg L=-{s_fil['avg_l']:.1f}% | PF={s_fil['pf']:.2f} | Exp=+{s_fil['exp']:.2f}% | Net={s_fil['net']:+8.1f}%")

# Let's also test in the 5-slot portfolio!
from test_profit_models_5slot import run_5slot_portfolio
res_5s_all = run_5slot_portfolio(all_trades[['entry_date', 'ladder_exit_date', 'symbol', 'ladder_pnl_pct']].rename(columns={'ladder_exit_date': 'exit_date', 'ladder_pnl_pct': 'pnl_pct'}))
res_5s_fil = run_5slot_portfolio(no_danger_zone[['entry_date', 'ladder_exit_date', 'symbol', 'ladder_pnl_pct']].rename(columns={'ladder_exit_date': 'exit_date', 'ladder_pnl_pct': 'pnl_pct'}))

print(f"5-Slot Portfolio (All 118 Trades)   : Return=+{res_5s_all['return_pct']:.1f}% | PF={res_5s_all['pf']:.2f} | WR={res_5s_all['wr']:.1f}% | Trades={res_5s_all['trades']}")
print(f"5-Slot Portfolio (Anchor Filtered)  : Return=+{res_5s_fil['return_pct']:.1f}% | PF={res_5s_fil['pf']:.2f} | WR={res_5s_fil['wr']:.1f}% | Trades={res_5s_fil['trades']}")
