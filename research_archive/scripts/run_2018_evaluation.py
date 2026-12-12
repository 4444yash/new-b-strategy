import os
import pandas as pd
import numpy as np

# Load production engine functions
from production_strategy_engine import prepare_stock_daily_data, find_friday_close_breakout, calculate_supertrend

# Load status
status_df = pd.read_csv("new_strategy/bear2018_stocks_status.csv")
valid_ipos = status_df[status_df['status'] == 'LISTED_2018'].copy().reset_index(drop=True)

print(f"Total 2018 Bear Market IPOs to Evaluate: {len(valid_ipos)}")

# Prepare indicators for each stock
def add_indicators(df):
    df = df.copy().reset_index(drop=True)
    c = df['close']
    l = df['low']
    h = df['high']
    
    # EMAs
    df['ema5'] = c.ewm(span=5, adjust=False).mean()
    df['ema9'] = c.ewm(span=9, adjust=False).mean()
    df['ema10'] = c.ewm(span=10, adjust=False).mean()
    df['ema20'] = c.ewm(span=20, adjust=False).mean()
    
    # Donchian Lows (shifted by 1)
    df['low3'] = l.shift(1).rolling(3, min_periods=1).min()
    df['low5'] = l.shift(1).rolling(5, min_periods=1).min()
    df['low7'] = l.shift(1).rolling(7, min_periods=1).min()
    df['low10'] = l.shift(1).rolling(10, min_periods=1).min()
    
    # Supertrends
    for mult in [1.5, 2.0, 2.5, 3.0]:
        df[f'st_{mult}'] = calculate_supertrend(df, period=10, multiplier=mult)
        
    return df

enriched_stocks = {}
valid_bos = {}
no_breakout = []

for _, r in valid_ipos.iterrows():
    sym = r['symbol']
    name = r['name']
    csv_file = f"new_strategy/bear2018_cache/{sym}.csv"
    
    if not os.path.exists(csv_file):
        continue
        
    df = pd.read_csv(csv_file)
    if len(df) < 6:
        no_breakout.append({'symbol': sym, 'name': name, 'reason': 'Less than 6 bars'})
        continue
        
    df_prep = prepare_stock_daily_data(df)
    df_en = add_indicators(df_prep)
    bo = find_friday_close_breakout(df_en)
    
    if bo:
        bo['symbol'] = sym
        bo['name'] = name
        valid_bos[sym] = bo
        enriched_stocks[sym] = df_en
    else:
        no_breakout.append({'symbol': sym, 'name': name, 'reason': 'No Friday Close breakout'})

print(f"Friday Close Breakouts Triggered in 2018: {len(valid_bos)} out of {len(valid_ipos)} stocks")
print(f"Stocks without Breakout: {len(no_breakout)}")

# Simulation Engine with 7% Hard Stop
def simulate_7pct_exit(df, bo, exit_type="st_2.0", use_hard_sl=True):
    entry_idx = bo['entry_idx']
    entry_p = bo['entry_price']
    entry_dt = bo['entry_date']
    
    hard_sl = entry_p * 0.93 if use_hard_sl else -999999.0
    peak_high = entry_p
    
    for k in range(entry_idx, len(df)):
        hold = k - entry_idx + 1
        bar = df.iloc[k]
        d_o = float(bar['open'])
        d_h = float(bar['high'])
        d_l = float(bar['low'])
        d_c = float(bar['close'])
        d_dt = bar['date_str']
        
        if d_h > peak_high:
            peak_high = d_h
            
        peak_gain_pct = (peak_high - entry_p) / entry_p * 100.0
        
        # 1. Hard SL Check (Intraday)
        if use_hard_sl:
            if d_dt > entry_dt and d_o <= hard_sl:
                pnl = (d_o - entry_p) / entry_p * 100.0
                return {'symbol': bo['symbol'], 'name': bo['name'], 'entry_date': entry_dt, 'entry_price': entry_p,
                        'ref_level': bo['ref_level'], 'exit_date': d_dt, 'exit_price': d_o,
                        'exit_reason': "Hard SL 7% (Gap)", 'hold_days': hold, 'pnl_pct': pnl,
                        'peak_gain_pct': peak_gain_pct, 'is_winner': pnl > 0}
            if d_l <= hard_sl:
                pnl = (hard_sl - entry_p) / entry_p * 100.0
                return {'symbol': bo['symbol'], 'name': bo['name'], 'entry_date': entry_dt, 'entry_price': entry_p,
                        'ref_level': bo['ref_level'], 'exit_date': d_dt, 'exit_price': hard_sl,
                        'exit_reason': "Hard SL 7%", 'hold_days': hold, 'pnl_pct': pnl,
                        'peak_gain_pct': peak_gain_pct, 'is_winner': pnl > 0}
                
        # 2. Indicator Close Exits (after hold >= 2)
        if hold > 1:
            should_exit = False
            exit_reason = ""
            
            if exit_type == "st_2.0":
                if d_c < float(bar['st_2.0']):
                    should_exit, exit_reason = True, "Supertrend 2.0 Close"
            elif exit_type == "st_3.0":
                if d_c < float(bar['st_3.0']):
                    should_exit, exit_reason = True, "Supertrend 3.0 Close"
            elif exit_type == "ema5":
                if d_c < float(bar['ema5']):
                    should_exit, exit_reason = True, "5 EMA Close"
            elif exit_type == "low5":
                if d_c < float(bar['low5']):
                    should_exit, exit_reason = True, "5-Day Low Close"
            elif exit_type == "max_st3_low10":
                lvl = max(float(bar['st_3.0']), float(bar['low10']))
                if d_c < lvl:
                    should_exit, exit_reason = True, "max(ST 3.0, Low 10) Close"
                    
            if should_exit:
                pnl = (d_c - entry_p) / entry_p * 100.0
                return {'symbol': bo['symbol'], 'name': bo['name'], 'entry_date': entry_dt, 'entry_price': entry_p,
                        'ref_level': bo['ref_level'], 'exit_date': d_dt, 'exit_price': d_c,
                        'exit_reason': exit_reason, 'hold_days': hold, 'pnl_pct': pnl,
                        'peak_gain_pct': peak_gain_pct, 'is_winner': pnl > 0}
                
    last_bar = df.iloc[-1]
    pnl = (float(last_bar['close']) - entry_p) / entry_p * 100.0
    return {'symbol': bo['symbol'], 'name': bo['name'], 'entry_date': entry_dt, 'entry_price': entry_p,
            'ref_level': bo['ref_level'], 'exit_date': last_bar['date_str'], 'exit_price': float(last_bar['close']),
            'exit_reason': 'Open / End of Data', 'hold_days': len(df)-entry_idx, 'pnl_pct': pnl,
            'peak_gain_pct': peak_gain_pct, 'is_winner': pnl > 0}

models_to_test = [
    ("Supertrend (10, 2.0) + 7% SL", "st_2.0", True),
    ("Supertrend (10, 3.0) + 7% SL", "st_3.0", True),
    ("Daily 5 EMA Close + 7% SL", "ema5", True),
    ("Trailing 5-Day Low + 7% SL", "low5", True),
    ("Baseline: Pure ST 3.0 (No Stop)", "st_3.0", False)
]

def evaluate_trades(trades):
    df_t = pd.DataFrame(trades)
    n = len(df_t)
    if n == 0:
        return {}
    w = df_t[df_t['is_winner']]
    l = df_t[~df_t['is_winner']]
    wr = len(w) / n * 100.0
    aw = w['pnl_pct'].mean() if len(w) > 0 else 0
    al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
    payoff = aw / al if al > 0 else np.nan
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 and abs(l['pnl_pct'].sum()) > 0 else np.nan
    net = df_t['pnl_pct'].sum()
    hold = df_t['hold_days'].mean()
    return {'n': n, 'wr': wr, 'aw': aw, 'al': al, 'payoff': payoff, 'pf': pf, 'net': net, 'hold': hold, 'df': df_t}

print("\n" + "=" * 115)
print("2018 BEAR MARKET BACKWARD TEST: SCORECARD ACROSS EXIT CONFIGURATIONS")
print("=" * 115)
print(f"{'Exit Model Configuration':<32} | {'N':<3} | {'WR':<6} | {'AvgWin':<7} | {'AvgLoss':<7} | {'Payoff':<6} | {'PF':<5} | {'Net PnL':<8} | {'AvgHold'}")
print("-" * 115)

model_results = {}
for label, ext, use_sl in models_to_test:
    tr = []
    for sym, bo in valid_bos.items():
        res = simulate_7pct_exit(enriched_stocks[sym], bo, exit_type=ext, use_hard_sl=use_sl)
        tr.append(res)
    stats = evaluate_trades(tr)
    model_results[label] = stats
    print(f"{label:<32} | {stats['n']:3d} | {stats['wr']:5.1f}% | {stats['aw']:+6.1f}% | -{stats['al']:5.1f}% | {stats['payoff']:5.2f}x | {stats['pf']:5.2f} | {stats['net']:+7.1f}% | {stats['hold']:4.1f}d")

# Save detailed trades for Supertrend (10, 2.0) + 7% SL
st2_df = model_results["Supertrend (10, 2.0) + 7% SL"]['df']
st2_df = st2_df.sort_values('entry_date').reset_index(drop=True)
st2_df.to_csv("new_strategy/bear2018_trade_breakdown.csv", index=False)

print("\n" + "=" * 115)
print("COMPLETE TRADE BREAKDOWN: SUPERTREND (10, 2.0) + 7% HARD STOP (2018 BEAR MARKET)")
print("=" * 115)
cols = ['symbol', 'name', 'ref_level', 'entry_date', 'entry_price', 'peak_gain_pct', 'exit_date', 'exit_price', 'exit_reason', 'hold_days', 'pnl_pct']
print(st2_df[cols].to_string(index=False))

