import os
import pandas as pd
import numpy as np

# Load trades from our finalized model (Ladder ST + 15% Cap)
audit_df = pd.read_csv("new_strategy/ladder_vs_base_full_audit.csv")

# Load Nifty 50
nifty = pd.read_csv("new_strategy/daily_cache/nifty50.csv")
nifty['date_str'] = pd.to_datetime(nifty['date_str']).dt.strftime('%Y-%m-%d')
nifty = nifty.sort_values('date_str').reset_index(drop=True)
nifty['sma20'] = nifty['Close'].rolling(20).mean()
nifty['sma50'] = nifty['Close'].rolling(50).mean()
nifty['sma200'] = nifty['Close'].rolling(200).mean()

# Load Midcap 50
midcap = pd.read_csv("new_strategy/daily_cache/midcap50.csv")
midcap['date_str'] = pd.to_datetime(midcap['date_str']).dt.strftime('%Y-%m-%d')
midcap = midcap.sort_values('date_str').reset_index(drop=True)
midcap['sma20'] = midcap['Close'].rolling(20).mean()
midcap['sma50'] = midcap['Close'].rolling(50).mean()
midcap['sma200'] = midcap['Close'].rolling(200).mean()

# Load manifests to get listing dates, mcap, etc.
is_df = pd.read_csv("new_strategy/finalist_breakout_low.csv")
oos_df = pd.read_csv("new_strategy/oos_trades.csv")
meta = pd.concat([is_df, oos_df], ignore_index=True)

# Merge metadata
enriched = []
for idx, r in audit_df.iterrows():
    sym = r['symbol']
    e_dt = r['entry_date']
    m = meta[(meta['symbol'] == sym) & (meta['entry_date'] == e_dt)]
    
    mcap = np.nan
    listing_date = ""
    hold_weeks_val = np.nan
    if len(m) > 0:
        row_m = m.iloc[0]
        mcap = float(row_m['mcap']) if 'mcap' in row_m and pd.notnull(row_m['mcap']) else np.nan
        listing_date = str(row_m.get('listing_date', ''))
        
    # Match Nifty on entry_date or nearest prior date
    n_match = nifty[nifty['date_str'] <= e_dt]
    if len(n_match) > 0:
        last_n = n_match.iloc[-1]
        n_close = last_n['Close']
        n_sma20 = last_n['sma20']
        n_sma50 = last_n['sma50']
        n_sma200 = last_n['sma200']
        nifty_above_sma20 = n_close > n_sma20
        nifty_above_sma50 = n_close > n_sma50
        nifty_above_sma200 = n_close > n_sma200
    else:
        nifty_above_sma20 = None
        nifty_above_sma50 = None
        nifty_above_sma200 = None
        
    # Match Midcap
    m_match = midcap[midcap['date_str'] <= e_dt]
    if len(m_match) > 0:
        last_m = m_match.iloc[-1]
        m_close = last_m['Close']
        m_sma50 = last_m['sma50']
        midcap_above_sma50 = m_close > m_sma50
    else:
        midcap_above_sma50 = None
        
    # Exchange segment
    segment = "BSE SME" if ".BO" in sym else "NSE Main/SME"
    
    # Weeks from listing
    # Entry date index in trade
    item = dict(r)
    item['mcap'] = mcap
    item['nifty_above_sma20'] = nifty_above_sma20
    item['nifty_above_sma50'] = nifty_above_sma50
    item['nifty_above_sma200'] = nifty_above_sma200
    item['midcap_above_sma50'] = midcap_above_sma50
    item['segment'] = segment
    enriched.append(item)

en_df = pd.DataFrame(enriched)
en_df.to_csv("new_strategy/macro_and_fundamental_audit.csv", index=False)

def get_stats(df, label):
    n = len(df)
    if n == 0:
        return f"{label:<30} | Trades: 0"
    w = df[df['ladder_pnl_pct'] > 0]
    l = df[df['ladder_pnl_pct'] <= 0]
    wr = len(w) / n * 100.0
    avg_w = w['ladder_pnl_pct'].mean() if len(w) > 0 else 0
    avg_l = abs(l['ladder_pnl_pct'].mean()) if len(l) > 0 else 0
    sum_w = w['ladder_pnl_pct'].sum() if len(w) > 0 else 0
    sum_l = abs(l['ladder_pnl_pct'].sum()) if len(l) > 0 else 0
    pf = sum_w / sum_l if sum_l > 0 else np.nan
    net = df['ladder_pnl_pct'].sum()
    exp = (wr / 100.0 * avg_w) - ((1.0 - wr / 100.0) * avg_l)
    return f"{label:<35} | {n:<6} | {wr:5.1f}% | +{avg_w:5.1f}% | -{avg_l:5.1f}% | {pf:5.2f} | +{exp:5.2f}% | {net:+8.1f}%"

print("=" * 115)
print("PART 1: MACRO INDICATORS AUDIT (NIFTY 50 & MIDCAP 50 REGIMES)")
print("=" * 115)
print(f"{'Macro Regime':<35} | {'Trades':<6} | {'Win Rate':<8} | {'Avg Win':<8} | {'Avg Loss':<8} | {'PF':<5} | {'Exp':<8} | {'Net PnL':<10}")
print("-" * 115)
print(get_stats(en_df, "All Trades (No Macro Filter)"))
print(get_stats(en_df[en_df['nifty_above_sma50'] == True], "Nifty 50 > 50-day SMA (Bull)"))
print(get_stats(en_df[en_df['nifty_above_sma50'] == False], "Nifty 50 < 50-day SMA (Correction)"))
print("-" * 115)
print(get_stats(en_df[en_df['nifty_above_sma200'] == True], "Nifty 50 > 200-day SMA (Macro Uptrend)"))
print(get_stats(en_df[en_df['nifty_above_sma200'] == False], "Nifty 50 < 200-day SMA (Macro Downtrend)"))
print("-" * 115)
print(get_stats(en_df[en_df['midcap_above_sma50'] == True], "Midcap 50 > 50-day SMA (Bull)"))
print(get_stats(en_df[en_df['midcap_above_sma50'] == False], "Midcap 50 < 50-day SMA (Correction)"))

print("\n" + "=" * 115)
print("PART 2: FUNDAMENTALS & SEGMENT AUDIT (MARKET CAP & EXCHANGE SEGMENT)")
print("=" * 115)
print(f"{'Segment / Fundamental':<35} | {'Trades':<6} | {'Win Rate':<8} | {'Avg Win':<8} | {'Avg Loss':<8} | {'PF':<5} | {'Exp':<8} | {'Net PnL':<10}")
print("-" * 115)
print(get_stats(en_df[en_df['segment'] == 'BSE SME'], "BSE SME Stocks (.BO)"))
print(get_stats(en_df[en_df['segment'] == 'NSE Main/SME'], "NSE Stocks (.NS)"))

# Market Cap breakdown where available
has_mcap = en_df[en_df['mcap'].notnull() & (en_df['mcap'] > 0)]
if len(has_mcap) > 0:
    print("-" * 115)
    print(get_stats(has_mcap[has_mcap['mcap'] < 500], "Micro/SME (MCap < Rs. 500 Cr)"))
    print(get_stats(has_mcap[(has_mcap['mcap'] >= 500) & (has_mcap['mcap'] < 2000)], "Smallcap (Rs. 500 Cr - 2,000 Cr)"))
    print(get_stats(has_mcap[has_mcap['mcap'] >= 2000], "Mid/Large (MCap >= Rs. 2,000 Cr)"))
