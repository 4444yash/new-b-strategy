import os
import pandas as pd
import numpy as np
import yfinance as yf

# 1. Download and prepare Index Data
print("Fetching Index Data (^NSEI and ^CRSLDX)...")
for ticker, filename in [('^NSEI', 'new_strategy/nifty50.csv'), ('^CRSLDX', 'new_strategy/nifty500.csv')]:
    if not os.path.exists(filename):
        df_idx = yf.Ticker(ticker).history(period='5y').reset_index()
        df_idx.columns = [c.lower() for c in df_idx.columns]
        date_col = 'date' if 'date' in df_idx.columns else 'datetime'
        df_idx['date_str'] = pd.to_datetime(df_idx[date_col]).dt.strftime('%Y-%m-%d')
        df_idx.to_csv(filename, index=False)

df_nifty = pd.read_csv('new_strategy/nifty50.csv')
df_nifty['date_str'] = pd.to_datetime(df_nifty['date_str']).dt.strftime('%Y-%m-%d')
df_nifty = df_nifty.sort_values('date_str').reset_index(drop=True)
df_nifty['ema20'] = df_nifty['close'].ewm(span=20, adjust=False).mean()
df_nifty['ema50'] = df_nifty['close'].ewm(span=50, adjust=False).mean()
df_nifty['ema200'] = df_nifty['close'].ewm(span=200, adjust=False).mean()
df_nifty['ema50_slope'] = df_nifty['ema50'] - df_nifty['ema50'].shift(5)

df_nifty500 = pd.read_csv('new_strategy/nifty500.csv')
df_nifty500['date_str'] = pd.to_datetime(df_nifty500['date_str']).dt.strftime('%Y-%m-%d')
df_nifty500 = df_nifty500.sort_values('date_str').reset_index(drop=True)
df_nifty500['ema20'] = df_nifty500['close'].ewm(span=20, adjust=False).mean()
df_nifty500['ema50'] = df_nifty500['close'].ewm(span=50, adjust=False).mean()
df_nifty500['ema200'] = df_nifty500['close'].ewm(span=200, adjust=False).mean()
df_nifty500['ema50_slope'] = df_nifty500['ema50'] - df_nifty500['ema50'].shift(5)

nifty_dict = df_nifty.set_index('date_str').to_dict(orient='index')
nifty500_dict = df_nifty500.set_index('date_str').to_dict(orient='index')

# 2. Load daily data and breakout trades for all 160 stocks
from test_hybrid_st_and_low import daily_data as prev_daily_data, bos as prev_bos
from production_strategy_engine import prepare_stock_daily_data, find_friday_close_breakout

status3_df = pd.read_csv("new_strategy/oos3_stocks_status.csv")
valid_oos3 = status3_df[(status3_df['status'] == 'LISTED') & (status3_df['symbol'] != 'KPIL.NS')].copy().reset_index(drop=True)
oos3_daily_data = {}
oos3_bos = {}
for _, r in valid_oos3.iterrows():
    sym = r['symbol']
    csv_file = f"new_strategy/oos3_cache/{sym}.csv"
    if os.path.exists(csv_file):
        df = pd.read_csv(csv_file)
        if len(df) >= 6:
            df = prepare_stock_daily_data(df)
            bo = find_friday_close_breakout(df)
            if bo:
                bo['symbol'] = sym
                oos3_daily_data[sym] = df
                oos3_bos[sym] = bo

status4_df = pd.read_csv("new_strategy/oos4_stocks_status.csv")
valid_oos4 = status4_df[status4_df['status'] == 'LISTED'].copy().reset_index(drop=True)
oos4_daily_data = {}
oos4_bos = {}
for _, r in valid_oos4.iterrows():
    sym = r['symbol']
    csv_file = f"new_strategy/oos4_cache/{sym}.csv"
    if os.path.exists(csv_file):
        df = pd.read_csv(csv_file)
        if len(df) >= 6:
            df = prepare_stock_daily_data(df)
            bo = find_friday_close_breakout(df)
            if bo:
                bo['symbol'] = sym
                oos4_daily_data[sym] = df
                oos4_bos[sym] = bo

all_daily_data = {**prev_daily_data, **oos3_daily_data, **oos4_daily_data}
all_bos = {**prev_bos, **oos3_bos, **oos4_bos}

# Load master trade results (locked strategy: max(ST 3.0, Low 10))
master_df = pd.read_csv("new_strategy/master_all_160_ipo_trades.csv")

# Enhance master_df with breakout bar volume & market regime features
features = []

for idx, tr in master_df.iterrows():
    sym = tr['symbol']
    df_stk = all_daily_data.get(sym)
    bo = all_bos.get(sym)
    
    if df_stk is None or bo is None:
        continue
        
    bo_idx = bo['signal_idx']
    bo_bar = df_stk.iloc[bo_idx]
    bo_date = bo_bar['date_str']
    entry_date = tr['entry_date']
    
    # Volume features on breakout day
    vol = float(bo_bar['volume'])
    close_p = float(bo_bar['close'])
    turnover_cr = (vol * close_p) / 10_000_000.0  # Crores INR
    
    # Prior average volume
    prior_vols = df_stk['volume'].iloc[max(0, bo_idx-10):bo_idx]
    avg_vol_10 = prior_vols.mean() if len(prior_vols) > 0 else vol
    vol_ratio_10 = vol / avg_vol_10 if avg_vol_10 > 0 else 1.0
    
    prior_vols_5 = df_stk['volume'].iloc[max(0, bo_idx-5):bo_idx]
    avg_vol_5 = prior_vols_5.mean() if len(prior_vols_5) > 0 else vol
    vol_ratio_5 = vol / avg_vol_5 if avg_vol_5 > 0 else 1.0
    
    # Real body of breakout candle
    op = float(bo_bar['open'])
    hi = float(bo_bar['high'])
    lo = float(bo_bar['low'])
    rng = hi - lo if hi > lo else 0.001
    body_pct = abs(close_p - op) / rng * 100.0
    
    # Market regime on breakout date (or previous close of index)
    # Check Nifty
    nifty_bar = nifty_dict.get(bo_date)
    if nifty_bar is None:
        # try find latest before bo_date
        past_dates = [d for d in nifty_dict.keys() if d <= bo_date]
        if past_dates:
            nifty_bar = nifty_dict[max(past_dates)]
            
    nifty_above_50ema = False
    nifty_above_20ema = False
    nifty_above_200ema = False
    nifty_50ema_slope_pos = False
    
    if nifty_bar:
        n_c = nifty_bar['close']
        nifty_above_50ema = n_c >= nifty_bar['ema50']
        nifty_above_20ema = n_c >= nifty_bar['ema20']
        nifty_above_200ema = n_c >= nifty_bar['ema200']
        nifty_50ema_slope_pos = nifty_bar['ema50_slope'] >= 0
        
    # Check Nifty 500
    n500_bar = nifty500_dict.get(bo_date)
    if n500_bar is None:
        past_dates = [d for d in nifty500_dict.keys() if d <= bo_date]
        if past_dates:
            n500_bar = nifty500_dict[max(past_dates)]
            
    n500_above_50ema = False
    n500_above_20ema = False
    n500_above_200ema = False
    
    if n500_bar:
        n_c = n500_bar['close']
        n500_above_50ema = n_c >= n500_bar['ema50']
        n500_above_20ema = n_c >= n500_bar['ema20']
        n500_above_200ema = n_c >= n500_bar['ema200']

    features.append({
        'symbol': sym,
        'bo_date': bo_date,
        'vol': vol,
        'turnover_cr': turnover_cr,
        'vol_ratio_10': vol_ratio_10,
        'vol_ratio_5': vol_ratio_5,
        'body_pct': body_pct,
        'nifty_above_50ema': nifty_above_50ema,
        'nifty_above_20ema': nifty_above_20ema,
        'nifty_above_200ema': nifty_above_200ema,
        'nifty_50ema_slope_pos': nifty_50ema_slope_pos,
        'n500_above_50ema': n500_above_50ema,
        'n500_above_20ema': n500_above_20ema,
        'n500_above_200ema': n500_above_200ema
    })

feat_df = pd.DataFrame(features)
merged = pd.merge(master_df, feat_df, on='symbol')
merged.to_csv("new_strategy/master_160_with_filters.csv", index=False)

print(f"Total merged trades with features: {len(merged)}")

def evaluate_subset(df, label):
    n = len(df)
    if n == 0:
        return f"{label:<45} | N=  0 | WR=  0.0% | PF=  nan | Net=   +0.0% | AvgW=  +0.0% | AvgL=  -0.0%"
    w = df[df['pnl_pct'] > 0]
    l = df[df['pnl_pct'] <= 0]
    wr = len(w) / n * 100.0
    aw = w['pnl_pct'].mean() if len(w) > 0 else 0
    al = abs(l['pnl_pct'].mean()) if len(l) > 0 else 0
    pf = w['pnl_pct'].sum() / abs(l['pnl_pct'].sum()) if len(l) > 0 and abs(l['pnl_pct'].sum()) > 0 else np.nan
    net = df['pnl_pct'].sum()
    return f"{label:<45} | N={n:3d} | WR={wr:5.1f}% | PF={pf:5.2f} | Net={net:+8.1f}% | AvgW={aw:+6.1f}% | AvgL=-{al:5.1f}%"

print("\n" + "=" * 125)
print("TEST 1: MARKET REGIME FILTER ANALYSIS (ALL 160 TRADES)")
print("=" * 125)
print(evaluate_subset(merged, "Baseline (No Filters)"))
print(evaluate_subset(merged[merged['nifty_above_50ema']], "Nifty 50 Close >= 50 EMA (BULL REGIME)"))
print(evaluate_subset(merged[~merged['nifty_above_50ema']], "Nifty 50 Close < 50 EMA (BEAR/PULLBACK)"))
print("-" * 125)
print(evaluate_subset(merged[merged['n500_above_50ema']], "Nifty 500 Close >= 50 EMA (BULL REGIME)"))
print(evaluate_subset(merged[~merged['n500_above_50ema']], "Nifty 500 Close < 50 EMA (BEAR/PULLBACK)"))
print("-" * 125)
print(evaluate_subset(merged[merged['nifty_above_20ema']], "Nifty 50 Close >= 20 EMA (SHORT-TERM MOMENTUM)"))
print(evaluate_subset(merged[~merged['nifty_above_20ema']], "Nifty 50 Close < 20 EMA (SHORT-TERM WEAKNESS)"))
print("-" * 125)
print(evaluate_subset(merged[merged['nifty_above_200ema']], "Nifty 50 Close >= 200 EMA (MACRO BULL)"))
print(evaluate_subset(merged[~merged['nifty_above_200ema']], "Nifty 50 Close < 200 EMA (MACRO BEAR)"))

print("\n" + "=" * 125)
print("TEST 2: BREAKOUT VOLUME & TURNOVER FILTER ANALYSIS (ALL 160 TRADES)")
print("=" * 125)
print(evaluate_subset(merged[merged['vol_ratio_10'] >= 1.0], "Breakout Volume >= 1.0x 10-Day Volume SMA"))
print(evaluate_subset(merged[merged['vol_ratio_10'] < 1.0], "Breakout Volume < 1.0x 10-Day Volume SMA"))
print("-" * 125)
print(evaluate_subset(merged[merged['vol_ratio_10'] >= 1.5], "Breakout Volume >= 1.5x 10-Day Volume SMA"))
print(evaluate_subset(merged[merged['vol_ratio_10'] < 1.5], "Breakout Volume < 1.5x 10-Day Volume SMA"))
print("-" * 125)
print(evaluate_subset(merged[merged['vol_ratio_10'] >= 2.0], "Breakout Volume >= 2.0x 10-Day Volume SMA (HIGH VOL)"))
print(evaluate_subset(merged[merged['vol_ratio_10'] < 2.0], "Breakout Volume < 2.0x 10-Day Volume SMA"))
print("-" * 125)
print(evaluate_subset(merged[merged['turnover_cr'] >= 10.0], "Breakout Turnover >= Rs 10 Crore"))
print(evaluate_subset(merged[merged['turnover_cr'] < 10.0], "Breakout Turnover < Rs 10 Crore"))
print("-" * 125)
print(evaluate_subset(merged[merged['turnover_cr'] >= 25.0], "Breakout Turnover >= Rs 25 Crore (INSTITUTIONAL)"))
print(evaluate_subset(merged[merged['turnover_cr'] < 25.0], "Breakout Turnover < Rs 25 Crore"))
print("-" * 125)
print(evaluate_subset(merged[merged['body_pct'] >= 50.0], "Breakout Candle Real Body >= 50%"))
print(evaluate_subset(merged[merged['body_pct'] < 50.0], "Breakout Candle Real Body < 50%"))

print("\n" + "=" * 125)
print("TEST 3: COHORT-BY-COHORT IMPACT OF NIFTY 50 EMA FILTER")
print("=" * 125)
for cohort in sorted(merged['cohort'].unique()):
    c_df = merged[merged['cohort'] == cohort]
    print(f"\nCohort: {cohort}")
    print(evaluate_subset(c_df, f"  Baseline (N={len(c_df)})"))
    print(evaluate_subset(c_df[c_df['nifty_above_50ema']], f"  Filter Pass: Nifty >= 50 EMA"))
    print(evaluate_subset(c_df[~c_df['nifty_above_50ema']], f"  Filter Blocked: Nifty < 50 EMA"))

print("\n" + "=" * 125)
print("TEST 4: COHORT-BY-COHORT IMPACT OF BREAKOUT VOLUME FILTER (Vol >= 1.5x 10-Day SMA)")
print("=" * 125)
for cohort in sorted(merged['cohort'].unique()):
    c_df = merged[merged['cohort'] == cohort]
    print(f"\nCohort: {cohort}")
    print(evaluate_subset(c_df, f"  Baseline (N={len(c_df)})"))
    print(evaluate_subset(c_df[c_df['vol_ratio_10'] >= 1.5], f"  Filter Pass: Vol >= 1.5x SMA"))
    print(evaluate_subset(c_df[c_df['vol_ratio_10'] < 1.5], f"  Filter Blocked: Vol < 1.5x SMA"))

