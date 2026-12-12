import os
import pandas as pd
import numpy as np

cache_dir = "new_strategy/cohort2019_2020_cache"
status_df = pd.read_csv("new_strategy/cohort2019_2020_status.csv")
ok_stocks = status_df[status_df["status"] == "OK"]

def calculate_supertrend(df, period=10, multiplier=2.0):
    high = df['High']
    low = df['Low']
    close = df['Close']
    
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
            
        # Lower band
        if lower_basic.iloc[i] > lower_band.iloc[i-1] or close.iloc[i-1] < lower_band.iloc[i-1]:
            lower_band.iloc[i] = lower_basic.iloc[i]
        else:
            lower_band.iloc[i] = lower_band.iloc[i-1]
            
        # Upper band
        if upper_basic.iloc[i] < upper_band.iloc[i-1] or close.iloc[i-1] > upper_band.iloc[i-1]:
            upper_band.iloc[i] = upper_basic.iloc[i]
        else:
            upper_band.iloc[i] = upper_band.iloc[i-1]
            
        # Trend direction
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

def find_first_friday_ref(df):
    df = df.sort_index().copy()
    first_date = df.index[0]
    first_friday = None
    for d in df.index:
        if d.weekday() == 4:
            first_friday = d
            break
        elif (d - first_date).days >= 7:
            first_friday = df.index[df.index <= d][-1]
            break
            
    if first_friday is None:
        idx = min(4, len(df)-1)
        first_friday = df.index[idx]
        
    ref_level = df.loc[first_friday, 'Close']
    post_df = df[df.index > first_friday]
    return first_friday, ref_level, post_df

print(f"Auditing {len(ok_stocks)} 2019-2020 stocks for Friday Close Breakouts...")

valid_bos = []
for idx, r in ok_stocks.iterrows():
    sym = r['symbol']
    name = r['name']
    path = os.path.join(cache_dir, f"{sym}.csv")
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    
    first_fri, ref_close, post_df = find_first_friday_ref(df)
    
    # Check breakout
    bos_date = None
    for d, row in post_df.iterrows():
        if row['Close'] > ref_close:
            bos_date = d
            break
            
    if bos_date is not None:
        future_df = post_df[post_df.index > bos_date]
        if len(future_df) > 0:
            entry_date = future_df.index[0]
            entry_price = future_df.iloc[0]['Open']
            valid_bos.append({
                'symbol': sym,
                'name': name,
                'first_fri': first_fri,
                'ref_level': ref_close,
                'bos_date': bos_date,
                'entry_date': entry_date,
                'entry_price': entry_price,
                'full_df': df
            })
            print(f"[BREAKOUT] {sym:<15} | Fri Ref: {ref_close:.1f} | Signal: {bos_date.strftime('%Y-%m-%d')} | Entry: {entry_date.strftime('%Y-%m-%d')} @ {entry_price:.1f}")
        else:
            print(f"[BOS PENDING ENTRY] {sym:<15}")
    else:
        print(f"[NO BREAKOUT] {sym:<15} | Fri Ref: {ref_close:.1f} | Never closed above Week 1 Friday Close")

print(f"\nTotal Qualifying Breakout Trades in 2019-2020: {len(valid_bos)} / {len(ok_stocks)}")

# Simulate Strategy: Supertrend (10, 2.0) + 7% Hard SL
trades_st2 = []

for item in valid_bos:
    sym = item['symbol']
    name = item['name']
    df = item['full_df'].copy()
    entry_date = item['entry_date']
    entry_price = item['entry_price']
    
    st_line, st_dir = calculate_supertrend(df, period=10, multiplier=2.0)
    df['ST'] = st_line
    df['ST_Dir'] = st_dir
    
    trade_df = df[df.index >= entry_date].copy()
    
    sl_price = entry_price * 0.93  # -7.0% hard stop
    exit_date = None
    exit_price = None
    exit_reason = None
    hold_days = 0
    peak_gain_pct = 0.0
    
    for i in range(len(trade_df)):
        cur_date = trade_df.index[i]
        bar = trade_df.iloc[i]
        hold_days = i + 1
        
        # Track peak gain
        gain_high = ((bar['High'] - entry_price) / entry_price) * 100.0
        if gain_high > peak_gain_pct:
            peak_gain_pct = gain_high
            
        # 1. Hard Stop Loss Check (-7.0% Intraday)
        if bar['Low'] <= sl_price:
            exit_date = cur_date
            # Check gap down
            if bar['Open'] < sl_price:
                exit_price = bar['Open']
            else:
                exit_price = sl_price
            exit_reason = 'Hard SL 7%'
            break
            
        # 2. Supertrend Exit Check (from hold_days >= 2 on Daily Close)
        if hold_days >= 2:
            if bar['Close'] < bar['ST']:
                exit_date = cur_date
                exit_price = bar['Close']
                exit_reason = 'Supertrend 2.0 Close'
                break
                
    if exit_date is None:
        last_bar = trade_df.iloc[-1]
        exit_date = trade_df.index[-1]
        exit_price = last_bar['Close']
        exit_reason = 'Open Position'
        
    pnl_pct = ((exit_price - entry_price) / entry_price) * 100.0
    
    trades_st2.append({
        'symbol': sym,
        'name': name,
        'ref_level': item['ref_level'],
        'entry_date': entry_date.strftime('%Y-%m-%d'),
        'entry_price': entry_price,
        'exit_date': exit_date.strftime('%Y-%m-%d'),
        'exit_price': exit_price,
        'exit_reason': exit_reason,
        'pnl_pct': pnl_pct,
        'peak_gain_pct': peak_gain_pct,
        'hold_days': hold_days
    })

res_df = pd.DataFrame(trades_st2)
res_df.to_csv("new_strategy/cohort2019_2020_trade_breakdown.csv", index=False)

wins = res_df[res_df['pnl_pct'] > 0]
losses = res_df[res_df['pnl_pct'] <= 0]
wr = len(wins) / len(res_df) * 100
avg_w = wins['pnl_pct'].mean() if len(wins) > 0 else 0
avg_l = losses['pnl_pct'].mean() if len(losses) > 0 else 0
payoff = abs(avg_w / avg_l) if avg_l != 0 else 0
pf = wins['pnl_pct'].sum() / abs(losses['pnl_pct'].sum()) if len(losses) > 0 else 0
net = res_df['pnl_pct'].sum()

print("\n" + "="*50)
print("=== 2019-2020 COHORT SCORECARD (Supertrend 2.0 + 7% SL) ===")
print("="*50)
print(f"Total Breakout Trades: {len(res_df)}")
print(f"Win Rate: {wr:.1f}% ({len(wins)}W / {len(losses)}L)")
print(f"Average Winner: +{avg_w:.1f}% | Average Loser: {avg_l:.1f}%")
print(f"Payoff Ratio: {payoff:.2f}x")
print(f"Profit Factor (PF): {pf:.2f}")
print(f"Net Cumulative PnL: +{net:.1f}%")
print(f"Average Hold: {res_df['hold_days'].mean():.1f} trading days")

print("\nTop 10 Trades:")
print(res_df.sort_values(by='pnl_pct', ascending=False)[['symbol', 'name', 'entry_date', 'exit_date', 'pnl_pct', 'peak_gain_pct', 'hold_days', 'exit_reason']].head(10).to_string(index=False))

print("\nBottom 5 Trades:")
print(res_df.sort_values(by='pnl_pct', ascending=True)[['symbol', 'name', 'entry_date', 'exit_date', 'pnl_pct', 'peak_gain_pct', 'hold_days', 'exit_reason']].head(5).to_string(index=False))

