import os
import pandas as pd
import numpy as np
from audit_all_discrepancies import daily_data, stock_levels, find_bo, simulate_engine

# Load master ledger for names and datasets
mb_master = pd.read_csv("new_strategy/master_mainboard_ipo_trades.csv")
name_map = dict(zip(mb_master['symbol'], mb_master['name']))
cohort_map = dict(zip(mb_master['symbol'], mb_master['dataset']))

# Add manual names if missing
default_names = {
    'GARUDA.NS': 'Garuda Construction and Engineering Ltd',
    'HYUNDAI.NS': 'Hyundai Motor India Ltd',
    'WAAREEENER.NS': 'Waaree Energies Ltd',
    'DEEPAKBUILD.NS': 'Deepak Builders & Engineers India Ltd',
    'GODAVARI.NS': 'Godavari Biorefineries Ltd',
    'AFCONS.NS': 'Afcons Infrastructure Ltd',
    'SAGILITY.NS': 'Sagility India Ltd',
    'SWIGGY.NS': 'Swiggy Ltd',
    'ACMESOLAR.NS': 'ACME Solar Holdings Ltd',
    'NIVABUPA.NS': 'Niva Bupa Health Insurance Company Ltd',
    'BLACKBUCK.NS': 'Zinka Logistics Solutions Ltd (BlackBuck)',
    'NTPCGREEN.NS': 'NTPC Green Energy Ltd',
    'ENVIRO.NS': 'Enviro Infra Engineers Ltd',
    'SURAKSHA.NS': 'Suraksha Diagnostic Ltd',
    'VISHAL.NS': 'Vishal Mega Mart Ltd',
    'MOBIKWIK.NS': 'One MobiKwik Systems Ltd',
    'SAILIFE.NS': 'Sai Life Sciences Ltd',
    'IKS.NS': 'Inventurus Knowledge Solutions Ltd',
    'IGI.NS': 'International Gemmological Institute (India) Ltd',
    'TRANSRAIL.NS': 'Transrail Lighting Ltd',
    'MAMATA.NS': 'Mamata Machinery Ltd',
    'SANATHAN.NS': 'Sanathan Textiles Ltd',
    'CONCORD.NS': 'Concord Enviro Systems Ltd',
    'DAMCAPITAL.NS': 'DAM Capital Advisors Ltd',
    'VENTIVE.NS': 'Ventive Hospitality Ltd',
    'SENORES.NS': 'Senores Pharmaceuticals Ltd',
    'CARRARO.NS': 'Carraro India Ltd',
    'UNIMECH.NS': 'Unimech Aerospace and Manufacturing Ltd',
    'INDOFARM.NS': 'Indo Farm Equipment Ltd',
    'STANDARD.NS': 'Standard Glass Lining Technology Ltd',
    'QUADRANT.NS': 'Quadrant Future Tek Ltd',
    'LAXMI.NS': 'Laxmi Dental Ltd',
    'STALLION.NS': 'Stallion India Fluorochemicals Ltd',
    'DENTA.NS': 'Denta Water and Infra Solutions Ltd',
    'ATHER.NS': 'Ather Energy Ltd',
    'BELRISE.NS': 'Belrise Industries Ltd',
    'LEELA.NS': 'Schloss Bangalore Ltd (The Leela)',
    'AEGISVOPAK.NS': 'Aegis Vopak Terminals Ltd',
    'PROSTARM.NS': 'Prostarm Info Systems Ltd',
    'SCODA.NS': 'Scoda Tubes Ltd',
    'OSWAL.NS': 'Oswal Pumps Ltd',
    'ARISINFRA.NS': 'Arisinfra Solutions Ltd'
}

def simulate_trade_full(df, bo):
    sym = bo['symbol']
    entry_idx = bo['entry_idx']
    entry_p = bo['entry_price']
    entry_dt = bo['entry_date']
    
    hard_sl = entry_p * 0.85
    peak_p = entry_p
    trough_p = entry_p
    
    is_exited = False
    exit_p = 0.0
    exit_dt = ""
    exit_reason = ""
    hold_days = 0
    
    for k in range(entry_idx, len(df)):
        bar = df.iloc[k]
        d_dt = bar['date_str']
        d_o = float(bar['open'])
        d_h = float(bar['high'])
        d_l = float(bar['low'])
        d_c = float(bar['close'])
        
        if d_h > peak_p:
            peak_p = d_h
        if d_l < trough_p:
            trough_p = d_l
            
        st_val = float(bar['st_3.0'])
        
        # 1. Hard SL check (Gap)
        if d_dt > entry_dt and d_o <= hard_sl:
            is_exited = True
            exit_p = d_o
            exit_dt = d_dt
            exit_reason = "Hard SL (Gap)"
            hold_days = k - entry_idx
            break
            
        # 2. Hard SL check (Intraday touch)
        if d_l <= hard_sl:
            is_exited = True
            exit_p = hard_sl
            exit_dt = d_dt
            exit_reason = "Hard SL (Intraday)"
            hold_days = k - entry_idx
            break
            
        # 3. Supertrend 3.0 check (Daily Close)
        if d_c < st_val:
            is_exited = True
            exit_p = d_c
            exit_dt = d_dt
            exit_reason = "Daily ST 3.0 Close Exit"
            hold_days = k - entry_idx
            break
            
    if not is_exited:
        last_b = df.iloc[-1]
        exit_p = float(last_b['close'])
        exit_dt = last_b['date_str']
        exit_reason = "Still Open (Active)"
        hold_days = len(df) - 1 - entry_idx
        
    pnl = (exit_p - entry_p) / entry_p * 100.0
    peak_gain = (peak_p - entry_p) / entry_p * 100.0
    mae = (trough_p - entry_p) / entry_p * 100.0
    
    name = name_map.get(sym, default_names.get(sym, sym))
    dataset = cohort_map.get(sym, 'OOS 2 (New)')
    
    return {
        'symbol': sym,
        'name': name,
        'dataset': dataset,
        'ref_level': bo['ref_level'],
        'signal_date': bo['signal_date'],
        'entry_date': entry_dt,
        'entry_price': round(entry_p, 2),
        'peak_price': round(peak_p, 2),
        'peak_gain_pct': round(peak_gain, 2),
        'mae_pct': round(mae, 2),
        'exit_date': exit_dt,
        'exit_price': round(exit_p, 2),
        'exit_reason': exit_reason,
        'hold_days': hold_days,
        'pnl_pct': round(pnl, 2),
        'is_winner': pnl > 0
    }

# Run for all stocks
trades = []
for sym, df in daily_data.items():
    bo = find_bo(df, sym, ref_type="op_week_close")
    if bo:
        t = simulate_trade_full(df, bo)
        trades.append(t)

tdf = pd.DataFrame(trades)
tdf['entry_date_dt'] = pd.to_datetime(tdf['entry_date'])
tdf = tdf.sort_values('entry_date_dt').reset_index(drop=True)
tdf.drop(columns=['entry_date_dt'], inplace=True)

# Save master CSV
csv_path = "new_strategy/final_production_trade_breakdown.csv"
tdf.to_csv(csv_path, index=False)
print(f"Saved {len(tdf)} trades to {csv_path}")

# Calculate portfolio stats
n = len(tdf)
w = tdf[tdf['is_winner']]
l = tdf[~tdf['is_winner']]
wr = len(w) / n * 100.0
aw = w['pnl_pct'].mean()
al = abs(l['pnl_pct'].mean())
pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum())
net = tdf['pnl_pct'].sum()

# Cumulative drawdown
tdf['cum_pnl'] = tdf['pnl_pct'].cumsum()
tdf['hwm'] = tdf['cum_pnl'].cummax()
tdf['dd'] = tdf['cum_pnl'] - tdf['hwm']
max_dd = tdf['dd'].min()
peak_eq = tdf['hwm'].max()

# Streaks
streaks = []
cur_s = 0
cur_win = None
for win in tdf['is_winner']:
    if cur_win is None:
        cur_win = win
        cur_s = 1
    elif cur_win == win:
        cur_s += 1
    else:
        streaks.append((cur_win, cur_s))
        cur_win = win
        cur_s = 1
streaks.append((cur_win, cur_s))

max_win_streak = max([s for is_w, s in streaks if is_w], default=0)
max_loss_streak = max([s for is_w, s in streaks if not is_w], default=0)

print(f"Summary: N={n}, WR={wr:.1f}%, AvgW=+{aw:.1f}%, AvgL=-{al:.1f}%, PF={pf:.2f}, Net={net:+.1f}%, MaxDD={max_dd:.1f}%, WinStreak={max_win_streak}, LossStreak={max_loss_streak}")

