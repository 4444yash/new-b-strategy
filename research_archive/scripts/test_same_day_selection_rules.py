import os
import pandas as pd
import numpy as np

# Load precomputed final trade ledger
df_trades = pd.read_csv("new_strategy/final_production_trade_breakdown.csv")
df_trades['entry_date'] = pd.to_datetime(df_trades['entry_date'])
df_trades['exit_date'] = pd.to_datetime(df_trades['exit_date'])

# Precompute turnover & body metrics from daily_cache
daily_cache_dir = "new_strategy/daily_cache"
turnover_map = {}
body_pct_map = {}

for sym in df_trades['symbol']:
    csv_file = f"{daily_cache_dir}/{sym}.csv"
    if os.path.exists(csv_file):
        d = pd.read_csv(csv_file)
        sig_dt = df_trades[df_trades['symbol'] == sym]['signal_date'].iloc[0]
        date_col = 'date' if 'date' in d.columns else 'date_str'
        match = d[d[date_col].astype(str).str.slice(0, 10) == sig_dt]
        if len(match) > 0:
            c = float(match.iloc[0]['close'])
            o = float(match.iloc[0]['open'])
            vol = float(match.iloc[0].get('volume', 0.0))
            turnover_map[sym] = c * vol
            body_pct_map[sym] = (c - o) / o * 100.0 if o > 0 else 0
        else:
            turnover_map[sym] = 0.0
            body_pct_map[sym] = 0.0

df_trades['turnover'] = df_trades['symbol'].map(turnover_map).fillna(0.0)
df_trades['body_pct'] = df_trades['symbol'].map(body_pct_map).fillna(0.0)

trade_records = df_trades.to_dict('records')

def run_fast_sim(records, rank_col=None, ascending=False, random_state=None, max_slots=5, initial_cap=1_000_000):
    rng = np.random.RandomState(random_state) if random_state is not None else None
    
    # Group by entry date
    by_date = {}
    for r in records:
        dt = r['entry_date']
        if dt not in by_date:
            by_date[dt] = []
        by_date[dt].append(r)
        
    unique_dates = sorted(by_date.keys())
    
    cash = initial_cap
    active_positions = []
    equity_curve = []
    trades_taken = 0
    trades_missed = 0
    
    for cur_dt in unique_dates:
        # 1. Process exits
        surviving = []
        for pos in active_positions:
            if pos['exit_date'] <= cur_dt:
                pnl = pos['cost'] * (pos['pnl_pct'] / 100.0)
                cash += (pos['cost'] + pnl)
            else:
                surviving.append(pos)
        active_positions = surviving
        
        # 2. Check slots
        free_slots = max_slots - len(active_positions)
        candidates = by_date[cur_dt]
        
        if free_slots > 0:
            if len(candidates) > free_slots:
                if rng is not None:
                    perm = rng.permutation(len(candidates))
                    candidates = [candidates[i] for i in perm]
                elif rank_col == 'pnl_pct':
                    candidates = sorted(candidates, key=lambda x: x['pnl_pct'], reverse=not ascending)
                elif rank_col is not None:
                    candidates = sorted(candidates, key=lambda x: x.get(rank_col, 0), reverse=not ascending)
                    
            to_take = candidates[:free_slots]
            missed = candidates[free_slots:]
            trades_taken += len(to_take)
            trades_missed += len(missed)
            
            for tr in to_take:
                total_equity = cash + sum([p['cost'] for p in active_positions])
                slot_size = min(cash, total_equity / max_slots)
                if slot_size > 1000:
                    cash -= slot_size
                    active_positions.append({
                        'exit_date': tr['exit_date'],
                        'cost': slot_size,
                        'pnl_pct': tr['pnl_pct']
                    })
        else:
            trades_missed += len(candidates)
            
        total_equity = cash + sum([p['cost'] for p in active_positions])
        equity_curve.append(total_equity)
        
    for pos in active_positions:
        pnl = pos['cost'] * (pos['pnl_pct'] / 100.0)
        cash += (pos['cost'] + pnl)
    equity_curve.append(cash)
    
    final_eq = cash
    eq_s = pd.Series(equity_curve)
    hwm = eq_s.cummax()
    dd_pct = (eq_s - hwm) / hwm * 100.0
    max_dd = dd_pct.min()
    
    return {
        'final_equity': final_eq,
        'multiple': final_eq / initial_cap,
        'max_dd': max_dd,
        'taken': trades_taken,
        'missed': trades_missed
    }

print("=" * 115)
print("SAME-DAY CONTENTION ANALYSIS: 5-SLOT PORTFOLIO UNDER VARIOUS SELECTION RULES")
print("=" * 115)

rules = [
    ("Default (CSV File Order)", None, False),
    ("Highest Turnover (Liquidity / Institutional Sizing)", "turnover", False),
    ("Largest Breakout Candle Body % (Expansion Force)", "body_pct", False),
    ("Highest Peak Gain Potential", "peak_gain_pct", False),
    ("ABSOLUTE WORST-CASE (Hindsight Worst Pick on Collision Days)", "pnl_pct", True),
    ("ABSOLUTE BEST-CASE (Hindsight Best Pick on Collision Days)", "pnl_pct", False),
]

for label, col, asc in rules:
    res = run_fast_sim(trade_records, rank_col=col, ascending=asc)
    print(f"{label:<58} | Rs {res['final_equity']:>11,.0f} | {res['multiple']:>5.2f}x | MaxDD: {res['max_dd']:>6.2f}% | Taken: {res['taken']:>2} | Missed: {res['missed']:>2}")

# Run 10,000 Monte Carlo Simulations
mc_mults = []
mc_dds = []
for seed in range(10000):
    r = run_fast_sim(trade_records, random_state=seed)
    mc_mults.append(r['multiple'])
    mc_dds.append(r['max_dd'])

s_m = pd.Series(mc_mults)
s_d = pd.Series(mc_dds)

print("-" * 115)
print("10,000-RUN MONTE CARLO (Random Selection whenever Slots are Contended):")
print(f"  Mean Multiple:        {s_m.mean():.2f}x (Final Equity: Rs {s_m.mean() * 1_000_000:,.0f})")
print(f"  Median Multiple:      {s_m.median():.2f}x (Final Equity: Rs {s_m.median() * 1_000_000:,.0f})")
print(f"  5th Percentile (P5):  {s_m.quantile(0.05):.2f}x (Rs {s_m.quantile(0.05) * 1_000_000:,.0f}) [Unlucky 5%]")
print(f"  95th Percentile (P95):{s_m.quantile(0.95):.2f}x (Rs {s_m.quantile(0.95) * 1_000_000:,.0f}) [Lucky 5%]")
print(f"  Average Max DD:       {s_d.mean():.2f}% (P5 worst DD: {s_d.quantile(0.05):.2f}%)")
print("=" * 115)
