"""
IPO Friday Close Breakout Scanner & Trend Engine
Author: Automated Pipeline Component
Runs daily at 3:45 PM IST via GitHub Actions or locally.
"""

import os
import sys
import sqlite3
import datetime
import requests
import json
import pandas as pd
import numpy as np
try:
    import yfinance as yf
except ImportError:
    print("Please install yfinance: pip install yfinance")
    sys.exit(1)

# Configuration from Environment Variables
API_URL = os.environ.get("API_URL", "http://localhost:8000")
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "")
DB_PATH = os.path.join("data", "ipo_ml_withsme.db")

def calculate_supertrend(df, period=10, multiplier=2.0):
    """Calculates Daily Supertrend line and direction."""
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

def find_week1_friday(df):
    """Identifies the Friday closing price of the listing week."""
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

def send_push_notification(title, message, priority="default", tags="chart_with_upwards_trend"):
    """Sends notification via ntfy.sh if NTFY_TOPIC is configured."""
    if not NTFY_TOPIC:
        return
    try:
        requests.post(
            f"https://ntfy.sh/{NTFY_TOPIC}",
            data=message.encode('utf-8'),
            headers={
                "Title": title,
                "Priority": priority,
                "Tags": tags
            },
            timeout=10
        )
    except Exception as e:
        print(f"Failed to send ntfy alert: {e}")

def get_recent_ipo_symbols():
    """Fetches recently listed IPOs from local SQLite DB or fallback list."""
    symbols = []
    if os.path.exists(DB_PATH):
        try:
            conn = sqlite3.connect(DB_PATH)
            # Query recent mainboard listings from your existing database
            # Adjust table/column names if different
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = [t[0] for t in cursor.fetchall()]
            
            for tbl in ['ipo_listings', 'ipo_records', 'ipos']:
                if tbl in tables:
                    df = pd.read_sql_query(f"SELECT * FROM {tbl}", conn)
                    col_candidates = [c for c in df.columns if 'symbol' in c.lower() or 'ticker' in c.lower() or 'name' in c.lower()]
                    if col_candidates:
                        # Extract symbols
                        sym_col = col_candidates[0]
                        for val in df[sym_col].dropna().unique()[-60:]:
                            s = str(val).strip()
                            if not s.endswith(".NS") and not s.endswith(".BO"):
                                s = f"{s}.NS"
                            symbols.append(s)
                    break
            conn.close()
        except Exception as e:
            print(f"Notice reading DB: {e}")
            
    # If empty or not yet configured, scan standard active candidates
    if not symbols:
        symbols = [
            "TATATECH.NS", "IREDA.NS", "JYOTICNC.NS", "BLSINFRA.NS", "AWFIS.NS",
            "PREMIERENE.NS", "HYUNDAI.NS", "WAARIEE.NS", "SWIGGY.NS", "NTPCGREEN.NS",
            "SAGILITY.NS", "AFCONS.NS", "ACMESOLAR.NS", "ZINKA.NS"
        ]
    return list(set(symbols))

def run_breakout_scan():
    print("=" * 60)
    print("Running IPO Friday Close Breakout Scanner...")
    print(f"Timestamp: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    symbols = get_recent_ipo_symbols()
    print(f"Auditing {len(symbols)} candidate symbols...")
    
    new_buy_signals = []
    active_holdings = []
    watchlist_candidates = []
    exit_alerts = []
    
    for sym in symbols:
        try:
            ticker = yf.Ticker(sym)
            df = ticker.history(period="1y")
            if df is None or len(df) < 5:
                continue
                
            first_fri, ref_close, post_df = find_week1_friday(df)
            current_bar = df.iloc[-1]
            current_date = df.index[-1].strftime('%Y-%m-%d')
            current_close = float(current_bar['Close'])
            
            # Compute Supertrend
            st_line, st_dir = calculate_supertrend(df, period=10, multiplier=2.0)
            cur_st = float(st_line.iloc[-1])
            cur_dir = int(st_dir.iloc[-1])
            
            # Check if broken out
            bos_date = None
            for d, row in post_df.iterrows():
                if row['Close'] > ref_close:
                    bos_date = d
                    break
                    
            if bos_date is None:
                # Still building base below Friday Close
                dist_pct = ((ref_close - current_close) / ref_close) * 100.0
                watchlist_candidates.append({
                    'symbol': sym,
                    'friday_ref': round(ref_close, 2),
                    'current_price': round(current_close, 2),
                    'distance_pct': round(dist_pct, 1),
                    'listing_friday': first_fri.strftime('%Y-%m-%d')
                })
            else:
                future_df = post_df[post_df.index > bos_date]
                if len(future_df) == 0:
                    # Signal triggered TODAY!
                    breakout_pct = ((current_close - ref_close) / ref_close) * 100.0
                    new_buy_signals.append({
                        'symbol': sym,
                        'friday_ref': round(ref_close, 2),
                        'signal_date': current_date,
                        'signal_close': round(current_close, 2),
                        'breakout_pct': round(breakout_pct, 2),
                        'recommended_action': "BUY AT OPEN (9:15 AM) NEXT SESSION",
                        'hard_stop_loss': round(current_close * 0.93, 2)
                    })
                    # Push Alert
                    send_push_notification(
                        f"🚨 IPO Breakout Alert: {sym}",
                        f"Signal Triggered Today!\nFriday Base: ₹{ref_close:.1f}\nClose: ₹{current_close:.1f} (+{breakout_pct:.1f}%)\nAction: Buy at tomorrow's open. Hard SL: ₹{current_close*0.93:.1f}",
                        priority="high",
                        tags="rocket,moneybag"
                    )
                else:
                    # Trade entered in past -> Check active holding status
                    entry_date = future_df.index[0]
                    entry_price = float(future_df.iloc[0]['Open'])
                    trade_df = df[df.index >= entry_date]
                    
                    sl_price = entry_price * 0.93
                    is_active = True
                    exit_reason = None
                    exit_price = None
                    exit_date = None
                    
                    for i in range(len(trade_df)):
                        bar = trade_df.iloc[i]
                        d_str = trade_df.index[i].strftime('%Y-%m-%d')
                        if bar['Low'] <= sl_price:
                            is_active = False
                            exit_reason = 'Hard SL 7%'
                            exit_price = min(bar['Open'], sl_price)
                            exit_date = d_str
                            break
                        if i >= 1 and bar['Close'] < st_line.loc[trade_df.index[i]]:
                            is_active = False
                            exit_reason = 'Supertrend 2.0 Close'
                            exit_price = bar['Close']
                            exit_date = d_str
                            break
                            
                    if is_active:
                        cur_pnl = ((current_close - entry_price) / entry_price) * 100.0
                        active_holdings.append({
                            'symbol': sym,
                            'entry_date': entry_date.strftime('%Y-%m-%d'),
                            'entry_price': round(entry_price, 2),
                            'current_price': round(current_close, 2),
                            'pnl_pct': round(cur_pnl, 2),
                            'hard_stop_loss': round(sl_price, 2),
                            'trailing_supertrend': round(cur_st, 2),
                            'hold_days': len(trade_df)
                        })
                    else:
                        # If exited today, alert user
                        if exit_date == current_date:
                            exit_alerts.append({
                                'symbol': sym,
                                'exit_price': round(exit_price, 2),
                                'exit_reason': exit_reason,
                                'pnl_pct': round(((exit_price - entry_price) / entry_price) * 100.0, 2)
                            })
                            send_push_notification(
                                f"🔴 Exit Alert: {sym}",
                                f"Position Closed today at ₹{exit_price:.1f}\nReason: {exit_reason}\nPnL: {((exit_price-entry_price)/entry_price)*100:+.1f}%",
                                priority="default",
                                tags="warning"
                            )
        except Exception as e:
            print(f"Error processing {sym}: {e}")
            
    payload = {
        'timestamp': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'new_buy_signals': new_buy_signals,
        'active_holdings': active_holdings,
        'exit_alerts': exit_alerts,
        'watchlist_candidates': sorted(watchlist_candidates, key=lambda x: x['distance_pct'])[:15]
    }
    
    # Save locally to JSON cache
    os.makedirs("data", exist_ok=True)
    with open("data/breakout_live_state.json", "w") as f:
        json.dump(payload, f, indent=2)
        
    print(f"\nScan Complete:")
    print(f"  New Buy Signals:    {len(new_buy_signals)}")
    print(f"  Active Holdings:    {len(active_holdings)}")
    print(f"  Exit Alerts:        {len(exit_alerts)}")
    print(f"  Watchlist Watching: {len(watchlist_candidates)}")
    
    # Upload to Railway API if endpoint configured
    if API_URL and not API_URL.startswith("http://localhost"):
        try:
            res = requests.post(
                f"{API_URL.rstrip('/')}/api/breakouts/update",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=15
            )
            print(f"Uploaded live state to Railway server: HTTP {res.status_code}")
        except Exception as e:
            print(f"Notice uploading to Railway: {e}")

if __name__ == "__main__":
    run_breakout_scan()

