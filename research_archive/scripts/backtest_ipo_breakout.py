"""
IPO Weekly Opening-Week-High Breakout Strategy Backtest Engine.
Properly aligns Bar 0 to the IPO Listing Week and handles incomplete bars.

Rules:
1. Timeframe: Weekly (1wk).
2. Reference: Opening Week High = High of the listing week bar.
3. Signal Trigger: Weekly candle after listing week (t >= 1) where:
   - Close > Open (bullish candle)
   - Close > Opening Week High
   - Body above Opening Week High >= min_body_pct (tested at 20%, 25%, 30%)
     body = close - open
     body_above = close - max(open, opening_week_high)
     body_above_pct = (body_above / body) * 100 >= min_body_pct
4. Trailing Stop-Loss: Supertrend (10, 3)
   - Initial stop: Stop_0 = (High_0 + Low_0)/2 - (3.0 * ATR10_0)
   - Subsequent bars:
     - If Open_t <= Stop_{t-1}: Exit at Open_t ("SL Hit (Open Gap)")
     - TSL_t = (High_t + Low_t)/2 - (3.0 * ATR10_t)
     - Stop_t = max(Stop_{t-1}, TSL_t)
     - If Close_t <= Stop_t: Exit at Close_t ("SL/TSL Hit")
5. Peak High & Run-up Recording:
   - Peak High = max(highs during trade)
   - Peak Gain % = (Peak High - Entry Price) / Entry Price * 100
"""

import os
import json
import pandas as pd
import numpy as np
import datetime

WORKSPACE = r"c:\Users\ASAD\Desktop\v42"
CACHE_DIR = os.path.join(WORKSPACE, "new_strategy", "data_cache")

# Map of ticker to company metadata
from fetch_weekly_data import STOCKS_RAW, KNOWN_TICKERS

UPDATED_TICKERS = {
    "ROX Hi-Tech": "ROXHITECH.NS",
    "Swashthik Plascon": "SPL.BO",
    "New Swan Multitech": "SWANAGRO.BO",
    "Apeejay Surrendra Park Hotels": "PARKHOTELS.NS",
    "Vibhor Steel Tubes": "VSTL.NS",
    "Purv Flexipack": "PURVFLEXI.NS",
    "AVP Infracon": "AVPINFRA.NS"
}

def get_metadata_map():
    mapping = {}
    for item in STOCKS_RAW:
        num, name, ldate, mcap = item
        tkr = UPDATED_TICKERS.get(name) or KNOWN_TICKERS.get(name)
        if tkr:
            info = {
                "num": num,
                "name": name,
                "listing_date": ldate,
                "mcap": mcap
            }
            mapping[tkr] = info
            alt = tkr.replace(".NS", ".BO") if ".NS" in tkr else tkr.replace(".BO", ".NS")
            mapping[alt] = info
    return mapping


def calculate_atr10(df):
    """Calculate True Range and 10-period ATR with expanding window for early bars."""
    high = df['high'].values
    low = df['low'].values
    close = df['close'].values
    n = len(df)
    tr = np.zeros(n)
    for i in range(n):
        if i == 0:
            tr[i] = high[i] - low[i]
        else:
            tr[i] = max(high[i] - low[i], abs(high[i] - close[i-1]), abs(low[i] - close[i-1]))
    df['tr'] = tr
    df['atr10'] = df['tr'].rolling(window=10, min_periods=1).mean()
    return df


def backtest_single_stock(df, ticker, meta, min_body_pct=20.0, entry_mode="next_open", first_only=False):
    """
    Backtest one stock on weekly timeframe.
    first_only: If True, only take the virgin first breakout of the opening week high.
    """
    if len(df) < 2:
        return []

    # Clean data: drop rows where open/high/low/close are NaN
    df = df.dropna(subset=['open', 'high', 'low', 'close']).copy()
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date').reset_index(drop=True)

    # Align to listing date if known
    ldate_str = meta.get("listing_date")
    if ldate_str:
        try:
            ldate = pd.to_datetime(ldate_str, format="%d %b %Y")
            # Slice from Monday of listing week (up to 6 days prior to account for Monday start)
            start_date = ldate - pd.Timedelta(days=6)
            df_filtered = df[df['date'] >= start_date].reset_index(drop=True)
            if len(df_filtered) >= 2:
                df = df_filtered
        except Exception:
            pass

    if len(df) < 2:
        return []

    df['date_str'] = df['date'].dt.strftime('%Y-%m-%d')
    df = calculate_atr10(df)

    # Reference Opening Week High (Bar 0)
    op_week_high = float(df['high'].iloc[0])
    op_week_date = df['date_str'].iloc[0]

    trades = []
    in_trade = False
    current_trade = {}
    current_stop = 0.0
    took_first_trade = False

    for i in range(1, len(df)):
        row = df.iloc[i]
        bar_date = row['date_str']
        o_i = float(row['open'])
        h_i = float(row['high'])
        l_i = float(row['low'])
        c_i = float(row['close'])
        atr_i = float(row['atr10'])

        # Skip incomplete current week bar if close is 0 or NaN
        if c_i <= 0 or np.isnan(c_i):
            continue

        # ── 1. In-Trade Management ──
        if in_trade:
            # Update peak price
            if h_i > current_trade['peak_price']:
                current_trade['peak_price'] = h_i
                current_trade['peak_date'] = bar_date

            is_exited = False
            exit_price = 0.0
            exit_reason = ""

            # Check gap down open below previous stop
            if o_i <= current_stop:
                is_exited = True
                exit_price = o_i
                exit_reason = "SL Hit (Open Gap)"
            else:
                # Ratchet Supertrend stop
                tsl_level = (h_i + l_i) / 2.0 - (3.0 * atr_i)
                new_stop = max(current_stop, tsl_level)

                # Check weekly close below stop
                if c_i <= new_stop:
                    is_exited = True
                    exit_price = c_i
                    exit_reason = "SL/TSL Hit (Close)"
                else:
                    current_stop = new_stop

            if is_exited:
                ep = current_trade['entry_price']
                pnl_pct = (exit_price - ep) / ep * 100.0
                peak_pnl_pct = (current_trade['peak_price'] - ep) / ep * 100.0
                current_trade['exit_date'] = bar_date
                current_trade['exit_price'] = exit_price
                current_trade['exit_reason'] = exit_reason
                current_trade['pnl_pct'] = pnl_pct
                current_trade['peak_gain_pct'] = peak_pnl_pct
                current_trade['hold_weeks'] = i - current_trade['entry_bar_idx']
                current_trade['is_closed'] = True
                trades.append(current_trade)
                in_trade = False
                current_trade = {}
                if first_only:
                    break
                continue

        # ── 2. Breakout Signal Detection ──
        if not in_trade:
            if first_only and took_first_trade:
                break

            # Bullish candle: close > open
            # Breakout: close > opening week high
            if c_i > o_i and c_i > op_week_high:
                body = c_i - o_i
                body_above = c_i - max(o_i, op_week_high)
                body_above_pct = (body_above / body) * 100.0 if body > 0 else 0.0

                if body_above_pct >= min_body_pct:
                    # Signal confirmed!
                    if entry_mode == "next_open":
                        if i + 1 < len(df):
                            next_row = df.iloc[i + 1]
                            nxt_open = float(next_row['open'])
                            nxt_high = float(next_row['high'])
                            if nxt_open > 0 and not np.isnan(nxt_open):
                                entry_price = nxt_open
                                entry_date = next_row['date_str']
                                entry_bar_idx = i + 1
                                current_stop = (h_i + l_i) / 2.0 - (3.0 * atr_i)
                                in_trade = True
                                took_first_trade = True
                                current_trade = {
                                    "symbol": ticker,
                                    "name": meta.get("name", ticker),
                                    "mcap": meta.get("mcap", 0),
                                    "listing_date": meta.get("listing_date", op_week_date),
                                    "op_week_high": op_week_high,
                                    "signal_date": bar_date,
                                    "signal_close": c_i,
                                    "body_above_pct": body_above_pct,
                                    "entry_date": entry_date,
                                    "entry_price": entry_price,
                                    "entry_bar_idx": entry_bar_idx,
                                    "initial_stop": current_stop,
                                    "peak_price": max(entry_price, nxt_high),
                                    "peak_date": entry_date,
                                    "is_closed": False
                                }
                    else:  # Entry on bar close
                        entry_price = c_i
                        entry_date = bar_date
                        entry_bar_idx = i
                        current_stop = (h_i + l_i) / 2.0 - (3.0 * atr_i)
                        in_trade = True
                        took_first_trade = True
                        current_trade = {
                            "symbol": ticker,
                            "name": meta.get("name", ticker),
                            "mcap": meta.get("mcap", 0),
                            "listing_date": meta.get("listing_date", op_week_date),
                            "op_week_high": op_week_high,
                            "signal_date": bar_date,
                            "signal_close": c_i,
                            "body_above_pct": body_above_pct,
                            "entry_date": entry_date,
                            "entry_price": entry_price,
                            "entry_bar_idx": entry_bar_idx,
                            "initial_stop": current_stop,
                            "peak_price": h_i,
                            "peak_date": bar_date,
                            "is_closed": False
                        }

    # If trade still open at the latest bar
    if in_trade:
        last_row = df.iloc[-1]
        ep = current_trade['entry_price']
        lp = float(last_row['close']) if (float(last_row['close']) > 0 and not np.isnan(float(last_row['close']))) else float(last_row['open'])
        pnl_pct = (lp - ep) / ep * 100.0
        peak_pnl_pct = (current_trade['peak_price'] - ep) / ep * 100.0
        current_trade['exit_date'] = last_row['date_str']
        current_trade['exit_price'] = lp
        current_trade['exit_reason'] = "Still Open"
        current_trade['pnl_pct'] = pnl_pct
        current_trade['peak_gain_pct'] = peak_pnl_pct
        current_trade['hold_weeks'] = len(df) - 1 - current_trade['entry_bar_idx']
        current_trade['is_closed'] = False
        trades.append(current_trade)

    return trades


def run_full_backtest(min_body_pct=20.0, entry_mode="next_open", first_only=False):
    meta_map = get_metadata_map()
    all_trades = []

    files = [f for f in os.listdir(CACHE_DIR) if f.endswith('.csv')]
    for fname in sorted(files):
        ticker = fname.replace('.csv', '')
        fpath = os.path.join(CACHE_DIR, fname)
        df = pd.read_csv(fpath)
        meta = meta_map.get(ticker, {})

        trades = backtest_single_stock(df, ticker, meta, min_body_pct=min_body_pct, entry_mode=entry_mode, first_only=first_only)
        all_trades.extend(trades)

    return pd.DataFrame(all_trades)


def compute_portfolio_metrics(df_trades, label=""):
    if len(df_trades) == 0:
        return {"label": label, "total": 0, "closed": 0, "open": 0, "wr": 0,
                "avg_win": 0, "avg_loss": 0, "payoff": 0, "pf": 0, "exp": 0,
                "avg_peak_gain": 0, "compounded": 0, "max_dd": 0, "wins": 0, "losses": 0}

    closed = df_trades[df_trades['is_closed'] == True].copy()
    open_trades = df_trades[df_trades['is_closed'] == False].copy()

    if len(closed) == 0:
        return {"label": label, "total": len(df_trades), "closed": 0, "open": len(open_trades),
                "wr": 0, "avg_win": 0, "avg_loss": 0, "payoff": 0, "pf": 0, "exp": 0,
                "avg_peak_gain": df_trades['peak_gain_pct'].mean(), "compounded": 0, "max_dd": 0,
                "wins": 0, "losses": 0}

    wins = closed[closed['pnl_pct'] > 0]
    losses = closed[closed['pnl_pct'] <= 0]
    wr = len(wins) / len(closed) * 100.0
    avg_w = wins['pnl_pct'].mean() if len(wins) > 0 else 0.0
    avg_l = abs(losses['pnl_pct'].mean()) if len(losses) > 0 else 1.0
    payoff = avg_w / avg_l if avg_l > 0 else 0.0
    gross_win = wins['pnl_pct'].sum() if len(wins) > 0 else 0.0
    gross_loss = abs(losses['pnl_pct'].sum()) if len(losses) > 0 else 0.0
    pf = gross_win / gross_loss if gross_loss > 0 else 99.0
    exp = (wr / 100.0 * avg_w) - ((1.0 - wr / 100.0) * avg_l)

    # Compounding: 20% allocation per trade, 0.15% friction
    eq = 100.0
    peak = 100.0
    max_dd = 0.0
    for pnl in closed.sort_values('exit_date')['pnl_pct'] - 0.15:
        eq *= (1.0 + 0.20 * pnl / 100.0)
        peak = max(peak, eq)
        max_dd = min(max_dd, (eq - peak) / peak * 100.0)

    return {
        "label": label,
        "total": len(df_trades),
        "closed": len(closed),
        "open": len(open_trades),
        "wins": len(wins),
        "losses": len(losses),
        "wr": wr,
        "avg_win": avg_w,
        "avg_loss": avg_l,
        "payoff": payoff,
        "pf": pf,
        "exp": exp,
        "avg_peak_gain": df_trades['peak_gain_pct'].mean(),
        "max_peak_gain": df_trades['peak_gain_pct'].max(),
        "compounded": eq - 100.0,
        "max_dd": max_dd
    }


def main():
    print("=" * 110)
    print("IPO WEEKLY BREAKOUT + SUPERTREND (10, 3) TRAILING SL BACKTEST")
    print("Universe: 79 Verified IPO Stocks Listed Nov 2023 - Mar 2024")
    print("=" * 110)

    configs = [
        # First Breakout Only (Virgin Breakout after IPO)
        ("First Breakout | Body >= 20% | Next Open", 20.0, "next_open", True),
        ("First Breakout | Body >= 25% | Next Open", 25.0, "next_open", True),
        ("First Breakout | Body >= 30% | Next Open", 30.0, "next_open", True),
        ("First Breakout | Body >= 20% | Bar Close", 20.0, "close", True),
        ("First Breakout | Body >= 30% | Bar Close", 30.0, "close", True),
        # Multi-Breakout Allowed (Re-entries after exit)
        ("Multi Breakout | Body >= 20% | Next Open", 20.0, "next_open", False),
        ("Multi Breakout | Body >= 30% | Next Open", 30.0, "next_open", False),
        ("Multi Breakout | Body >= 20% | Bar Close", 20.0, "close", False),
    ]

    summary_rows = []
    first_df = None

    for label, min_b, entry_m, f_only in configs:
        tdf = run_full_backtest(min_body_pct=min_b, entry_mode=entry_m, first_only=f_only)
        m = compute_portfolio_metrics(tdf, label)
        summary_rows.append(m)
        if label == "First Breakout | Body >= 20% | Next Open":
            first_df = tdf

    # Print summary table
    print(f"\n{'Configuration':<42} | {'Tot':>3} | {'Clsd':>4} | {'Opn':>3} | {'Win%':>6} | {'W/L':>7} | {'AvgWin':>7} | {'AvgLoss':>7} | {'Payoff':>6} | {'PF':>5} | {'Exp':>7} | {'AvgPeak':>7} | {'Compounded':>10} | {'MaxDD':>7}")
    print("-" * 155)
    for m in summary_rows:
        wl = f"{m['wins']}/{m['losses']}"
        print(f"{m['label']:<42} | {m['total']:>3} | {m['closed']:>4} | {m['open']:>3} | {m['wr']:>5.1f}% | {wl:>7} | {m['avg_win']:>+6.1f}% | {m['avg_loss']:>-6.1f}% | 1:{m['payoff']:>.2f} | {m['pf']:>5.2f} | {m['exp']:>+6.2f}% | {m['avg_peak_gain']:>+6.1f}% | {m['compounded']:>+9.1f}% | {m['max_dd']:>6.1f}%")

    # Detailed trade ledger for the primary configuration: First Breakout | Body >= 20% | Next Open
    csv_out = os.path.join(WORKSPACE, "new_strategy", "first_breakout_trades.csv")
    first_df.to_csv(csv_out, index=False)
    print(f"\nSaved First-Breakout trade ledger to: {csv_out}")

    print("\n" + "=" * 155)
    print("DETAILED TRADE LEDGER: FIRST BREAKOUT ONLY (Body >= 20% | Entry: Next Open)")
    print("=" * 155)
    print(f"| {'#':<3} | {'Company':<25} | {'Symbol':<14} | {'MCap':>7} | {'OpWk High':>9} | {'Entry Date':<10} | {'Entry':>8} | {'Exit Date':<10} | {'Exit':>8} | {'P&L%':>8} | {'Peak High':>9} | {'Peak%':>8} | {'Weeks':>5} | {'Status/Reason':<18} |")
    print("-" * 155)

    for idx, t in first_df.sort_values('entry_date').reset_index(drop=True).iterrows():
        status = t['exit_reason']
        pnl_str = f"{t['pnl_pct']:>+7.2f}%"
        peak_str = f"{t['peak_gain_pct']:>+7.2f}%"
        print(f"| {idx+1:<3} | {t['name'][:25]:<25} | {t['symbol']:<14} | {t['mcap']:>7} | {t['op_week_high']:>9.2f} | {t['entry_date']:<10} | {t['entry_price']:>8.2f} | {t['exit_date']:<10} | {t['exit_price']:>8.2f} | {pnl_str} | {t['peak_price']:>9.2f} | {peak_str} | {t['hold_weeks']:>5} | {status[:18]:<18} |")

    print("=" * 155)


if __name__ == "__main__":
    main()
