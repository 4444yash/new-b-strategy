import os
import glob
import pandas as pd
import numpy as np

master = pd.read_csv('new_strategy/master_all_325_ipo_trades.csv')
cost_pct = 0.50

# Map symbols to CSV paths
stock_files = {}

for root, dirs, files in os.walk('.'):
    # Skip temporary or non-data dirs
    if '.git' in root or '.gemini' in root or 'node_modules' in root:
        continue
    for f in files:
        if f.endswith('.csv'):
            path = os.path.join(root, f)
            name = f[:-4]
            # Clean keys
            clean_keys = [
                name,
                name.replace('_daily', ''),
                name.replace('_day', ''),
                name.replace('.NS', ''),
                name.replace('.BO', ''),
                name.replace('.NS_daily', ''),
                name.replace('.BO_daily', '')
            ]
            for k in clean_keys:
                if k not in stock_files and len(k) > 1:
                    stock_files[k] = path
                if f"{k}.NS" not in stock_files:
                    stock_files[f"{k}.NS"] = path

print(f"Total symbol mappings loaded: {len(stock_files)}")

def calculate_supertrend(df, period=10, multiplier=2.0):
    high = df['High'] if 'High' in df.columns else df['high']
    low = df['Low'] if 'Low' in df.columns else df['low']
    close = df['Close'] if 'Close' in df.columns else df['close']
    
    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1.0/period, adjust=False).mean()
    
    hl2 = (high + low) / 2.0
    upper_basic = hl2 + (multiplier * atr)
    lower_basic = hl2 - (multiplier * atr)
    
    upper_band = pd.Series(index=df.index, dtype=float)
    lower_band = pd.Series(index=df.index, dtype=float)
    supertrend = pd.Series(index=df.index, dtype=float)
    direction = pd.Series(1, index=df.index, dtype=int)
    
    for i in range(len(df)):
        if i == 0:
            upper_band.iloc[i] = upper_basic.iloc[i]
            lower_band.iloc[i] = lower_basic.iloc[i]
            supertrend.iloc[i] = lower_band.iloc[i]
            continue
            
        if lower_basic.iloc[i] > lower_band.iloc[i-1] or close.iloc[i-1] < lower_band.iloc[i-1]:
            lower_band.iloc[i] = lower_basic.iloc[i]
        else:
            lower_band.iloc[i] = lower_band.iloc[i-1]
            
        if upper_basic.iloc[i] < upper_band.iloc[i-1] or close.iloc[i-1] > upper_band.iloc[i-1]:
            upper_band.iloc[i] = upper_basic.iloc[i]
        else:
            upper_band.iloc[i] = upper_band.iloc[i-1]
            
        if direction.iloc[i-1] == 1:
            if close.iloc[i] < lower_band.iloc[i]:
                direction.iloc[i] = -1
                supertrend.iloc[i] = upper_band.iloc[i]
            else:
                direction.iloc[i] = 1
                supertrend.iloc[i] = lower_band.iloc[i]
        else:
            if close.iloc[i] > upper_band.iloc[i]:
                direction.iloc[i] = 1
                supertrend.iloc[i] = lower_band.iloc[i]
            else:
                direction.iloc[i] = -1
                supertrend.iloc[i] = upper_band.iloc[i]
                
    return supertrend, direction

sim_trades = []

for idx, r in master.iterrows():
    sym = r['symbol']
    cohort = r['cohort']
    entry_d = pd.to_datetime(r['entry_date'])
    if entry_d.tzinfo is not None:
        entry_d = entry_d.tz_localize(None)
    entry_p = float(r['entry_price'])
    base_pnl = float(r['pnl_pct'])
    peak = float(r['peak_gain_pct']) if pd.notnull(r['peak_gain_pct']) else base_pnl
    
    file_path = stock_files.get(sym)
    if not file_path:
        base_sym = sym.replace('.NS', '').replace('.BO', '')
        file_path = stock_files.get(base_sym)
        
    if not file_path:
        hit_15 = (peak >= 15.0)
        b1_pnl = (0.5 * 15.0 + 0.5 * base_pnl) if hit_15 else base_pnl
        b2_pnl = (0.5 * 15.0 + 0.5 * max(0.0, base_pnl)) if hit_15 else base_pnl
        sim_trades.append({
            'cohort': cohort,
            'symbol': sym,
            'hit_15': hit_15,
            'base_pnl': base_pnl,
            'b1_pnl': b1_pnl,
            'b2_pnl': b2_pnl
        })
        continue
        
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
        if 'high' not in cols or 'low' not in cols or 'close' not in cols or 'open' not in cols:
            hit_15 = (peak >= 15.0)
            b1_pnl = (0.5 * 15.0 + 0.5 * base_pnl) if hit_15 else base_pnl
            b2_pnl = (0.5 * 15.0 + 0.5 * max(0.0, base_pnl)) if hit_15 else base_pnl
            sim_trades.append({'cohort': cohort, 'symbol': sym, 'hit_15': hit_15, 'base_pnl': base_pnl, 'b1_pnl': b1_pnl, 'b2_pnl': b2_pnl})
            continue
            
        h_col, l_col, c_col, o_col = cols['high'], cols['low'], cols['close'], cols['open']
        st_line, _ = calculate_supertrend(df, period=10, multiplier=2.0)
        df['ST'] = st_line
        
        trade_df = df[df.index >= entry_d].copy()
        if len(trade_df) == 0:
            hit_15 = (peak >= 15.0)
            b1_pnl = (0.5 * 15.0 + 0.5 * base_pnl) if hit_15 else base_pnl
            b2_pnl = (0.5 * 15.0 + 0.5 * max(0.0, base_pnl)) if hit_15 else base_pnl
            sim_trades.append({'cohort': cohort, 'symbol': sym, 'hit_15': hit_15, 'base_pnl': base_pnl, 'b1_pnl': b1_pnl, 'b2_pnl': b2_pnl})
            continue
            
        target_p = entry_p * 1.15
        initial_sl = entry_p * 0.93
        
        hit_target = False
        exit_p_b1 = None
        exit_p_b2 = None
        sl_b1 = initial_sl
        sl_b2 = initial_sl
        
        for i in range(len(trade_df)):
            cur_d = trade_df.index[i]
            bar = trade_df.iloc[i]
            h = bar[h_col]
            l = bar[l_col]
            c = bar[c_col]
            o = bar[o_col]
            st = bar['ST']
            
            if not hit_target and h >= target_p:
                hit_target = True
                sl_b2 = max(sl_b2, entry_p)
                
            if exit_p_b1 is None:
                if l <= sl_b1:
                    exit_p_b1 = o if o < sl_b1 else sl_b1
                elif i >= 1 and c < st:
                    exit_p_b1 = c
                    
            if exit_p_b2 is None:
                if l <= sl_b2:
                    exit_p_b2 = o if o < sl_b2 else sl_b2
                elif i >= 1 and c < st:
                    exit_p_b2 = c
                    
            if exit_p_b1 is not None and exit_p_b2 is not None:
                break
                
        if exit_p_b1 is None: exit_p_b1 = trade_df.iloc[-1][c_col]
        if exit_p_b2 is None: exit_p_b2 = trade_df.iloc[-1][c_col]
        
        pnl_part2_b1 = ((exit_p_b1 - entry_p) / entry_p) * 100.0
        pnl_part2_b2 = ((exit_p_b2 - entry_p) / entry_p) * 100.0
        
        if hit_target:
            final_b1 = (0.5 * 15.0) + (0.5 * pnl_part2_b1)
            final_b2 = (0.5 * 15.0) + (0.5 * pnl_part2_b2)
        else:
            final_b1 = pnl_part2_b1
            final_b2 = pnl_part2_b2
            
        sim_trades.append({
            'cohort': cohort,
            'symbol': sym,
            'hit_15': hit_target,
            'base_pnl': base_pnl,
            'b1_pnl': final_b1,
            'b2_pnl': final_b2
        })
    except Exception as e:
        hit_15 = (peak >= 15.0)
        b1_pnl = (0.5 * 15.0 + 0.5 * base_pnl) if hit_15 else base_pnl
        b2_pnl = (0.5 * 15.0 + 0.5 * max(0.0, base_pnl)) if hit_15 else base_pnl
        sim_trades.append({'cohort': cohort, 'symbol': sym, 'hit_15': hit_15, 'base_pnl': base_pnl, 'b1_pnl': b1_pnl, 'b2_pnl': b2_pnl})

sim_df = pd.DataFrame(sim_trades)
sim_df.to_csv('new_strategy/partial_tp_results.csv', index=False)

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

summary_rows = []
for c in cohorts_order:
    sub = sim_df[sim_df['cohort'] == c]
    if len(sub) == 0:
        continue
        
    w_base = (sub['base_pnl'] - cost_pct) > 0
    l_base = (sub['base_pnl'] - cost_pct) <= 0
    wr_base = w_base.mean() * 100
    net_base = (sub['base_pnl'] - cost_pct).sum()
    pf_base = (sub.loc[w_base, 'base_pnl'] - cost_pct).sum() / abs((sub.loc[l_base, 'base_pnl'] - cost_pct).sum())
    
    w_b1 = (sub['b1_pnl'] - cost_pct) > 0
    l_b1 = (sub['b1_pnl'] - cost_pct) <= 0
    wr_b1 = w_b1.mean() * 100
    net_b1 = (sub['b1_pnl'] - cost_pct).sum()
    pf_b1 = (sub.loc[w_b1, 'b1_pnl'] - cost_pct).sum() / abs((sub.loc[l_b1, 'b1_pnl'] - cost_pct).sum())
    
    w_b2 = (sub['b2_pnl'] - cost_pct) > 0
    l_b2 = (sub['b2_pnl'] - cost_pct) <= 0
    wr_b2 = w_b2.mean() * 100
    net_b2 = (sub['b2_pnl'] - cost_pct).sum()
    pf_b2 = (sub.loc[w_b2, 'b2_pnl'] - cost_pct).sum() / abs((sub.loc[l_b2, 'b2_pnl'] - cost_pct).sum())
    
    hit_15_count = sub['hit_15'].sum()
    
    summary_rows.append({
        'Cohort': c,
        'Trades': len(sub),
        'Hit 15% Target': f"{hit_15_count} ({hit_15_count/len(sub)*100:.0f}%)",
        'Base Win Rate': f"{wr_base:.1f}%",
        'Base PF': f"{pf_base:.2f}",
        'Base Net PnL': f"{net_base:+.1f}%",
        'Partial TP (SL-7%) WR': f"{wr_b1:.1f}%",
        'Partial TP PF': f"{pf_b1:.2f}",
        'Partial TP Net PnL': f"{net_b1:+.1f}%",
        'Partial TP (SL Breakeven) WR': f"{wr_b2:.1f}%",
        'Breakeven PF': f"{pf_b2:.2f}",
        'Breakeven Net PnL': f"{net_b2:+.1f}%"
    })

# Combined
w_base_all = (sim_df['base_pnl'] - cost_pct) > 0
l_base_all = (sim_df['base_pnl'] - cost_pct) <= 0
net_base_all = (sim_df['base_pnl'] - cost_pct).sum()
pf_base_all = (sim_df.loc[w_base_all, 'base_pnl'] - cost_pct).sum() / abs((sim_df.loc[l_base_all, 'base_pnl'] - cost_pct).sum())

w_b1_all = (sim_df['b1_pnl'] - cost_pct) > 0
l_b1_all = (sim_df['b1_pnl'] - cost_pct) <= 0
net_b1_all = (sim_df['b1_pnl'] - cost_pct).sum()
pf_b1_all = (sim_df.loc[w_b1_all, 'b1_pnl'] - cost_pct).sum() / abs((sim_df.loc[l_b1_all, 'b1_pnl'] - cost_pct).sum())

w_b2_all = (sim_df['b2_pnl'] - cost_pct) > 0
l_b2_all = (sim_df['b2_pnl'] - cost_pct) <= 0
net_b2_all = (sim_df['b2_pnl'] - cost_pct).sum()
pf_b2_all = (sim_df.loc[w_b2_all, 'b2_pnl'] - cost_pct).sum() / abs((sim_df.loc[l_b2_all, 'b2_pnl'] - cost_pct).sum())

summary_rows.append({
    'Cohort': 'COMBINED (All 10 Cohorts)',
    'Trades': len(sim_df),
    'Hit 15% Target': f"{sim_df['hit_15'].sum()} ({sim_df['hit_15'].mean()*100:.0f}%)",
    'Base Win Rate': f"{w_base_all.mean()*100:.1f}%",
    'Base PF': f"{pf_base_all:.2f}",
    'Base Net PnL': f"{net_base_all:+.1f}%",
    'Partial TP (SL-7%) WR': f"{w_b1_all.mean()*100:.1f}%",
    'Partial TP PF': f"{pf_b1_all:.2f}",
    'Partial TP Net PnL': f"{net_b1_all:+.1f}%",
    'Partial TP (SL Breakeven) WR': f"{w_b2_all.mean()*100:.1f}%",
    'Breakeven PF': f"{pf_b2_all:.2f}",
    'Breakeven Net PnL': f"{net_b2_all:+.1f}%"
})

res_table = pd.DataFrame(summary_rows)
print("\n" + "=" * 110)
print("=== FINAL COMPARISON: BASELINE vs 50% PROFIT AT +15% (ALL 10 COHORTS) ===")
print("=" * 110)
print(res_table.to_string(index=False))