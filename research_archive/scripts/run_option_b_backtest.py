"""
Option B Hybrid Stop Backtest Engine:
1. Timeframe: Weekly (1wk).
2. Reference: Opening Week High = High of listing week bar.
             Opening Week Low = Low of listing week bar.
3. Breakout Signal: Bullish weekly candle (Close > Open) with Close > Opening Week High
   and Body above Opening Week High >= 20%.
4. Entry Price: Next Week Open (Monday Open) [also compared with Friday Close].
5. Initial Stop (Option B):
   Initial Stop = min(Entry Price * 0.80, Opening Week Low)
   (Whichever price is lower, providing full breathing room).
6. Trailing Stop Handover:
   - Stop ratchets up: Current Stop = max(Current Stop, TSL_t)
     where TSL_t = (High_t + Low_t)/2 - (3.0 * ATR10_t).
   - Once Supertrend exceeds the Initial Stop, Supertrend takes over completely.
   - Exit on weekly close <= Current Stop, or Open Gap <= Current Stop.
7. Tracks Peak Price (MFE) and Peak Gain % during each trade.
"""

import os
import json
import pandas as pd
import numpy as np

WORKSPACE = r"c:\Users\ASAD\Desktop\v42"
CACHE_DIR = os.path.join(WORKSPACE, "new_strategy", "data_cache")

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


def backtest_single_stock_option_b(df, ticker, meta, min_body_pct=20.0, entry_mode="next_open"):
    if len(df) < 2:
        return []

    df = df.dropna(subset=['open', 'high', 'low', 'close']).copy()
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date').reset_index(drop=True)

    ldate_str = meta.get("listing_date")
    if ldate_str:
        try:
            ldate = pd.to_datetime(ldate_str, format="%d %b %Y")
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

    # Reference Bar 0 (Listing Week)
    op_week_high = float(df['high'].iloc[0])
    op_week_low = float(df['low'].iloc[0])
    op_week_date = df['date_str'].iloc[0]

    trades = []
    in_trade = False
    current_trade = {}
    current_stop = 0.0

    for i in range(1, len(df)):
        row = df.iloc[i]
        bar_date = row['date_str']
        o_i = float(row['open'])
        h_i = float(row['high'])
        l_i = float(row['low'])
        c_i = float(row['close'])
        atr_i = float(row['atr10'])

        if c_i <= 0 or np.isnan(c_i):
            continue

        # ── 1. If in trade, manage stop and exits ──
        if in_trade:
            if h_i > current_trade['peak_price']:
                current_trade['peak_price'] = h_i
                current_trade['peak_date'] = bar_date

            is_exited = False
            exit_price = 0.0
            exit_reason = ""

            # Check gap down open below current stop
            if o_i <= current_stop:
                is_exited = True
                exit_price = o_i
                exit_reason = "SL Hit (Open Gap)"
            else:
                # Calculate Supertrend ratchet
                tsl_level = (h_i + l_i) / 2.0 - (3.0 * atr_i)
                # Ratchet: only moves UP, takes over once tsl_level > initial stop
                new_stop = max(current_stop, tsl_level)

                # Check weekly close breach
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
                # Virgin breakout only
                break

        # ── 2. Check Breakout Signal ──
        if not in_trade:
            if c_i > o_i and c_i > op_week_high:
                body = c_i - o_i
                body_above = c_i - max(o_i, op_week_high)
                body_above_pct = (body_above / body) * 100.0 if body > 0 else 0.0

                if body_above_pct >= min_body_pct:
                    if entry_mode == "next_open":
                        if i + 1 < len(df):
                            next_row = df.iloc[i + 1]
                            nxt_open = float(next_row['open'])
                            nxt_high = float(next_row['high'])
                            if nxt_open > 0 and not np.isnan(nxt_open):
                                entry_price = nxt_open
                                entry_date = next_row['date_str']
                                entry_bar_idx = i + 1

                                # OPTION B INITIAL STOP: min(Entry * 0.80, op_week_low)
                                static_20 = entry_price * 0.80
                                initial_stop = min(static_20, op_week_low)
                                current_stop = initial_stop

                                in_trade = True
                                current_trade = {
                                    "symbol": ticker,
                                    "name": meta.get("name", ticker),
                                    "mcap": meta.get("mcap", 0),
                                    "listing_date": meta.get("listing_date", op_week_date),
                                    "op_week_high": op_week_high,
                                    "op_week_low": op_week_low,
                                    "signal_date": bar_date,
                                    "signal_close": c_i,
                                    "body_above_pct": body_above_pct,
                                    "entry_date": entry_date,
                                    "entry_price": entry_price,
                                    "entry_bar_idx": entry_bar_idx,
                                    "initial_stop": initial_stop,
                                    "initial_stop_pct": (initial_stop - entry_price) / entry_price * 100.0,
                                    "peak_price": max(entry_price, nxt_high),
                                    "peak_date": entry_date,
                                    "is_closed": False
                                }
                    else:  # Entry on Friday close
                        entry_price = c_i
                        entry_date = bar_date
                        entry_bar_idx = i
                        static_20 = entry_price * 0.80
                        initial_stop = min(static_20, op_week_low)
                        current_stop = initial_stop

                        in_trade = True
                        current_trade = {
                            "symbol": ticker,
                            "name": meta.get("name", ticker),
                            "mcap": meta.get("mcap", 0),
                            "listing_date": meta.get("listing_date", op_week_date),
                            "op_week_high": op_week_high,
                            "op_week_low": op_week_low,
                            "signal_date": bar_date,
                            "signal_close": c_i,
                            "body_above_pct": body_above_pct,
                            "entry_date": entry_date,
                            "entry_price": entry_price,
                            "entry_bar_idx": entry_bar_idx,
                            "initial_stop": initial_stop,
                            "initial_stop_pct": (initial_stop - entry_price) / entry_price * 100.0,
                            "peak_price": h_i,
                            "peak_date": bar_date,
                            "is_closed": False
                        }

    # If still open at the last bar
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


def run_option_b_backtest(entry_mode="next_open"):
    meta_map = get_metadata_map()
    all_trades = []

    files = [f for f in os.listdir(CACHE_DIR) if f.endswith('.csv')]
    for fname in sorted(files):
        ticker = fname.replace('.csv', '')
        fpath = os.path.join(CACHE_DIR, fname)
        df = pd.read_csv(fpath)
        meta = meta_map.get(ticker, {})

        trades = backtest_single_stock_option_b(df, ticker, meta, min_body_pct=20.0, entry_mode=entry_mode)
        all_trades.extend(trades)

    return pd.DataFrame(all_trades)


def compute_metrics(df_trades, label=""):
    closed = df_trades[df_trades['is_closed'] == True].copy()
    open_trades = df_trades[df_trades['is_closed'] == False].copy()

    if len(closed) == 0:
        return {"label": label, "total": len(df_trades), "closed": 0, "open": len(open_trades),
                "wr": 0, "avg_win": 0, "avg_loss": 0, "payoff": 0, "pf": 0, "exp": 0,
                "avg_peak_gain": 0, "compounded": 0, "max_dd": 0, "wins": 0, "losses": 0}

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
    print("=" * 115)
    print("OPTION B HYBRID STOP BACKTEST: min(Entry * 0.80, Open Week Low) -> Supertrend(10, 3)")
    print("=" * 115)

    df_next_open = run_option_b_backtest(entry_mode="next_open")
    df_close = run_option_b_backtest(entry_mode="close")

    m_open = compute_metrics(df_next_open, "Option B | Entry: Next Open (Monday)")
    m_close = compute_metrics(df_close, "Option B | Entry: Signal Close (Friday)")

    # Save to CSV
    csv_path = os.path.join(WORKSPACE, "new_strategy", "option_b_trades.csv")
    df_next_open.to_csv(csv_path, index=False)
    print(f"Saved Option B trade ledger to: {csv_path}\n")

    print(f"{'Configuration':<40} | {'Tot':>3} | {'Clsd':>4} | {'Opn':>3} | {'Win%':>6} | {'W/L':>7} | {'AvgWin':>7} | {'AvgLoss':>7} | {'Payoff':>6} | {'PF':>5} | {'Exp':>7} | {'AvgPeak':>7} | {'Compounded':>10} | {'MaxDD':>7}")
    print("-" * 155)
    for m in [m_open, m_close]:
        wl = f"{m['wins']}/{m['losses']}"
        print(f"{m['label']:<40} | {m['total']:>3} | {m['closed']:>4} | {m['open']:>3} | {m['wr']:>5.1f}% | {wl:>7} | {m['avg_win']:>+6.1f}% | {m['avg_loss']:>-6.1f}% | 1:{m['payoff']:>.2f} | {m['pf']:>5.2f} | {m['exp']:>+6.2f}% | {m['avg_peak_gain']:>+6.1f}% | {m['compounded']:>+9.1f}% | {m['max_dd']:>6.1f}%")

    # Detailed trade ledger
    print("\n" + "=" * 160)
    print("COMPLETE TRADE-BY-TRADE LEDGER (OPTION B | Entry: Next Open)")
    print("=" * 160)
    print(f"| {'#':<3} | {'Company':<25} | {'Symbol':<14} | {'MCap':>7} | {'OpWk H':>8} | {'OpWk L':>8} | {'Entry Date':<10} | {'Entry':>8} | {'Init SL':>8} | {'SL%':>6} | {'Exit Date':<10} | {'Exit':>8} | {'P&L%':>8} | {'Peak%':>8} | {'Wks':>4} | {'Reason':<16} |")
    print("-" * 160)

    for idx, t in df_next_open.sort_values('entry_date').reset_index(drop=True).iterrows():
        pnl_str = f"{t['pnl_pct']:>+7.2f}%"
        peak_str = f"{t['peak_gain_pct']:>+7.2f}%"
        sl_pct_str = f"{t['initial_stop_pct']:>+5.1f}%"
        print(f"| {idx+1:<3} | {t['name'][:25]:<25} | {t['symbol']:<14} | {t['mcap']:>7} | {t['op_week_high']:>8.2f} | {t['op_week_low']:>8.2f} | {t['entry_date']:<10} | {t['entry_price']:>8.2f} | {t['initial_stop']:>8.2f} | {sl_pct_str} | {t['exit_date']:<10} | {t['exit_price']:>8.2f} | {pnl_str} | {peak_str} | {t['hold_weeks']:>4} | {str(t['exit_reason'])[:16]:<16} |")

    print("=" * 160)


if __name__ == "__main__":
    main()
