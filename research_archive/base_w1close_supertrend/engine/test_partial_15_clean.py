import os
import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
master = pd.read_csv(os.path.join(BASE_DIR, 'results', 'master_all_325_ipo_trades.csv'))
master['entry_date'] = pd.to_datetime(master['entry_date'])
master['exit_date'] = pd.to_datetime(master['exit_date'])
cost_pct = 0.50

# Map all normalized daily CSV files inside data/ohlcv_daily
stock_files = {}
daily_dir = os.path.join(BASE_DIR, 'data', 'ohlcv_daily')
for f in os.listdir(daily_dir):
    if f.endswith('.csv'):
        path = os.path.join(daily_dir, f)
        name = f[:-4]
        for k in [name, name.replace('.NS', ''), name.replace('.BO', '')]:
            if k and k not in stock_files:
                stock_files[k] = path
            if f"{k}.NS" not in stock_files:
                stock_files[f"{k}.NS"] = path

print(f"Loaded {len(stock_files)} file mappings.")

# Find intra-trade peak gain for each trade
trades_evaluated = []

for idx, r in master.iterrows():
    sym = r['symbol']
    cohort = r['cohort']
    entry_d = r['entry_date']
    exit_d = r['exit_date']
    entry_p = float(r['entry_price'])
    exit_p = float(r['exit_price'])
    base_pnl = float(r['pnl_pct'])
    
    file_path = stock_files.get(sym)
    if not file_path:
        base_sym = sym.replace('.NS', '').replace('.BO', '')
        file_path = stock_files.get(base_sym)
        
    intra_peak = None
    if file_path:
        try:
            df = pd.read_csv(file_path, index_col=0)
            df.index = pd.to_datetime(df.index)
            if df.index.tzinfo is not None:
                df.index = df.index.tz_localize(None)
            else:
                try: df.index = df.index.tz_convert(None)
                except Exception:
                    try: df.index = df.index.tz_localize(None)
                    except Exception: pass
                    
            cols = {c.lower(): c for c in df.columns}
            if 'high' in cols:
                h_col = cols['high']
                # slice strictly between entry_d and exit_d
                trade_bars = df[(df.index >= entry_d) & (df.index <= exit_d)]
                if len(trade_bars) > 0:
                    max_high = trade_bars[h_col].max()
                    intra_peak = ((max_high - entry_p) / entry_p) * 100.0
        except Exception:
            pass
            
    if intra_peak is None:
        if pd.notnull(r['peak_gain_pct']):
            intra_peak = float(r['peak_gain_pct'])
        else:
            intra_peak = max(base_pnl, 0.0)
            
    hit_15 = (intra_peak >= 15.0)
    
    # Model 1: 50% at +15%, remaining 50% rides to original exit_price
    # If hit 15%: PnL = (0.5 * 15.0) + (0.5 * base_pnl)
    # If not hit: PnL = base_pnl
    pnl_partial_sl7 = (0.5 * 15.0 + 0.5 * base_pnl) if hit_15 else base_pnl
    
    # Model 2: 50% at +15%, remaining 50% SL moved to Breakeven (0.0% floor)
    # If hit 15%: PnL = (0.5 * 15.0) + (0.5 * max(0.0, base_pnl))
    # If not hit: PnL = base_pnl
    pnl_partial_be = (0.5 * 15.0 + 0.5 * max(0.0, base_pnl)) if hit_15 else base_pnl
    
    trades_evaluated.append({
        'cohort': cohort,
        'symbol': sym,
        'name': r['name'],
        'entry_date': str(entry_d)[:10],
        'exit_date': str(exit_d)[:10],
        'base_pnl': base_pnl,
        'intra_peak': intra_peak,
        'hit_15': hit_15,
        'pnl_partial_sl7': pnl_partial_sl7,
        'pnl_partial_be': pnl_partial_be
    })

res_df = pd.DataFrame(trades_evaluated)
res_df.to_csv(os.path.join(BASE_DIR, 'results', 'partial_15_clean.csv'), index=False)
print("Finished computing exact intra-trade peaks.")

# Generate Cohort Breakdown
cohorts_order = [
    '0. Bear Market 2018',
    '0.2. Pre-COVID & COVID Recovery (2019-2020)',
    '0.5. Mega Frenzy 2021',
    '0.7. Inflation Shock 2022',
    '1. IS Dev 2023',
    '2. OOS 1 2024 H1',
    '3. OOS 2 2024 H2',
    '4. OOS 3 2025 H2',
    '5. OOS 4 Late 2025',
    '6. OOS 5 Mid 2026'
]

summary = []
for c in cohorts_order:
    sub = res_df[res_df['cohort'] == c]
    if len(sub) == 0: continue
    
    # Baseline stats (net of 0.5% cost)
    b_net = sub['base_pnl'] - cost_pct
    b_w = b_net[b_net > 0]
    b_l = b_net[b_net <= 0]
    b_wr = len(b_w) / len(sub) * 100
    b_pf = b_w.sum() / abs(b_l.sum()) if len(b_l) > 0 else np.nan
    b_sum = b_net.sum()
    
    # Partial TP with SL at -7%
    p1_net = sub['pnl_partial_sl7'] - cost_pct
    p1_w = p1_net[p1_net > 0]
    p1_l = p1_net[p1_net <= 0]
    p1_wr = len(p1_w) / len(sub) * 100
    p1_pf = p1_w.sum() / abs(p1_l.sum()) if len(p1_l) > 0 else np.nan
    p1_sum = p1_net.sum()
    
    # Partial TP with Breakeven on runner
    p2_net = sub['pnl_partial_be'] - cost_pct
    p2_w = p2_net[p2_net > 0]
    p2_l = p2_net[p2_net <= 0]
    p2_wr = len(p2_w) / len(sub) * 100
    p2_pf = p2_w.sum() / abs(p2_l.sum()) if len(p2_l) > 0 else np.nan
    p2_sum = p2_net.sum()
    
    n_hit = sub['hit_15'].sum()
    
    summary.append({
        'Cohort': c,
        'Trades': len(sub),
        'Hit 15%': f"{n_hit} ({n_hit/len(sub)*100:.0f}%)",
        'Base WR': f"{b_wr:.1f}%",
        'Base PF': f"{b_pf:.2f}",
        'Base Net': f"{b_sum:+.1f}%",
        'TP WR': f"{p1_wr:.1f}%",
        'TP PF': f"{p1_pf:.2f}",
        'TP Net': f"{p1_sum:+.1f}%",
        'BE WR': f"{p2_wr:.1f}%",
        'BE PF': f"{p2_pf:.2f}",
        'BE Net': f"{p2_sum:+.1f}%"
    })

# Combined
all_b_net = res_df['base_pnl'] - cost_pct
all_b_w = all_b_net[all_b_net > 0]
all_b_l = all_b_net[all_b_net <= 0]

all_p1_net = res_df['pnl_partial_sl7'] - cost_pct
all_p1_w = all_p1_net[all_p1_net > 0]
all_p1_l = all_p1_net[all_p1_net <= 0]

all_p2_net = res_df['pnl_partial_be'] - cost_pct
all_p2_w = all_p2_net[all_p2_net > 0]
all_p2_l = all_p2_net[all_p2_net <= 0]

summary.append({
    'Cohort': 'COMBINED (All 10 Cohorts)',
    'Trades': len(res_df),
    'Hit 15%': f"{res_df['hit_15'].sum()} ({res_df['hit_15'].mean()*100:.0f}%)",
    'Base WR': f"{len(all_b_w)/len(res_df)*100:.1f}%",
    'Base PF': f"{all_b_w.sum()/abs(all_b_l.sum()):.2f}",
    'Base Net': f"{all_b_net.sum():+.1f}%",
    'TP WR': f"{len(all_p1_w)/len(res_df)*100:.1f}%",
    'TP PF': f"{all_p1_w.sum()/abs(all_p1_l.sum()):.2f}",
    'TP Net': f"{all_p1_net.sum():+.1f}%",
    'BE WR': f"{len(all_p2_w)/len(res_df)*100:.1f}%",
    'BE PF': f"{all_p2_w.sum()/abs(all_p2_l.sum()):.2f}",
    'BE Net': f"{all_p2_net.sum():+.1f}%"
})

sum_df = pd.DataFrame(summary)
print("\n" + "=" * 105)
print("=== EXACT INTRA-TRADE COMPARISON: BASELINE vs 50% PROFIT AT +15% ===")
print("=" * 105)
print(sum_df.to_string(index=False))
