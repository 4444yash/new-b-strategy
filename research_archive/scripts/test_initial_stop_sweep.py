"""
Comprehensive Initial Stop-Loss Sweep for IPO Weekly Breakout Strategy.
Entry: Monday Open (Next Week Open) only.
Exit: Initial Stop Handover to Supertrend(10, 3).

Initial Stop Variations Tested:
1. Opening Week Low (Exact)
2. Opening Week Low - 5% buffer (5% below low for breathing room)
3. Opening Week Low - 3% buffer
4. Opening Week Low + 5%
5. Breakout Candle Low (Structural bar stop)
6. Opening Week High - 5% (5% below breakout level)
7. Opening Week High - 10%
8. Fixed -15% Static Stop
9. Fixed -20% Static Stop
10. Option B: min(Entry * 0.80, Opening Week Low)
11. Option A: max(Entry * 0.80, Opening Week Low)
12. Pure Supertrend (No initial stop baseline)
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
            info = {"num": num, "name": name, "listing_date": ldate, "mcap": mcap}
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


def backtest_single_stock_stop(df, ticker, meta, stop_formula):
    """
    stop_formula is a callable: fn(entry_price, op_week_high, op_week_low, signal_bar) -> initial_stop_price
    """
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

        # In trade management
        if in_trade:
            if h_i > current_trade['peak_price']:
                current_trade['peak_price'] = h_i
                current_trade['peak_date'] = bar_date

            is_exited = False
            exit_price = 0.0
            exit_reason = ""

            # Check gap down
            if o_i <= current_stop:
                is_exited = True
                exit_price = o_i
                exit_reason = "SL Hit (Open Gap)"
            else:
                # Supertrend ratchet
                tsl_level = (h_i + l_i) / 2.0 - (3.0 * atr_i)
                new_stop = max(current_stop, tsl_level)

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
                break  # Virgin breakout only

        # Breakout check
        if not in_trade:
            if c_i > o_i and c_i > op_week_high:
                body = c_i - o_i
                body_above = c_i - max(o_i, op_week_high)
                body_above_pct = (body_above / body) * 100.0 if body > 0 else 0.0

                if body_above_pct >= 20.0:
                    if i + 1 < len(df):
                        nxt_row = df.iloc[i + 1]
                        nxt_open = float(nxt_row['open'])
                        nxt_high = float(nxt_row['high'])
                        if nxt_open > 0 and not np.isnan(nxt_open):
                            entry_price = nxt_open
                            entry_date = nxt_row['date_str']
                            entry_bar_idx = i + 1

                            # Compute initial stop using the custom formula
                            initial_stop = stop_formula(entry_price, op_week_high, op_week_low, row)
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
                                "entry_date": entry_date,
                                "entry_price": entry_price,
                                "entry_bar_idx": entry_bar_idx,
                                "initial_stop": initial_stop,
                                "initial_stop_pct": (initial_stop - entry_price) / entry_price * 100.0,
                                "peak_price": max(entry_price, nxt_high),
                                "peak_date": entry_date,
                                "is_closed": False
                            }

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


def run_sweep(stop_formula):
    meta_map = get_metadata_map()
    all_trades = []
    files = [f for f in os.listdir(CACHE_DIR) if f.endswith('.csv')]
    for fname in sorted(files):
        ticker = fname.replace('.csv', '')
        fpath = os.path.join(CACHE_DIR, fname)
        df = pd.read_csv(fpath)
        meta = meta_map.get(ticker, {})
        trades = backtest_single_stock_stop(df, ticker, meta, stop_formula)
        all_trades.extend(trades)
    return pd.DataFrame(all_trades)


def compute_metrics(df_trades, label=""):
    closed = df_trades[df_trades['is_closed'] == True].copy()
    open_trades = df_trades[df_trades['is_closed'] == False].copy()

    if len(closed) == 0:
        return {"label": label, "total": len(df_trades), "closed": 0, "open": len(open_trades),
                "wr": 0, "avg_win": 0, "avg_loss": 0, "payoff": 0, "pf": 0, "exp": 0,
                "avg_peak": 0, "compounded": 0, "max_dd": 0, "wins": 0, "losses": 0,
                "avg_init_sl": df_trades['initial_stop_pct'].mean() if len(df_trades) > 0 else 0}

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

    avg_sl = df_trades['initial_stop_pct'].mean() if 'initial_stop_pct' in df_trades.columns else 0.0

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
        "avg_peak": df_trades['peak_gain_pct'].mean(),
        "compounded": eq - 100.0,
        "max_dd": max_dd,
        "avg_init_sl": avg_sl
    }


def main():
    print("=" * 125)
    print("INITIAL STOP-LOSS PARAMETER SWEEP (MONDAY OPEN ENTRY ONLY)")
    print("Universe: 79 Verified IPO Stocks Listed Nov 2023 - Mar 2024")
    print("=" * 125)

    # Dictionary of stop loss formulas: fn(ep, op_h, op_l, sig_row) -> stop_price
    stop_configs = [
        # Baseline: Pure Supertrend from bar 0 (no separate initial stop)
        ("Baseline: Pure Supertrend (No Init SL)",
         lambda ep, op_h, op_l, row: (row['high'] + row['low'])/2.0 - 3.0 * row['atr10']),

        # 1. Opening Week Low (Exact)
        ("1. Opening Week Low (Exact)",
         lambda ep, op_h, op_l, row: op_l),

        # 2. Opening Week Low - 5% (5% buffer below low for breathing room)
        ("2. Opening Week Low - 5% (Breathing Below)",
         lambda ep, op_h, op_l, row: op_l * 0.95),

        # 3. Opening Week Low - 3%
        ("3. Opening Week Low - 3% (Breathing Below)",
         lambda ep, op_h, op_l, row: op_l * 0.97),

        # 4. Opening Week Low + 5% (5% above low, tighter stop)
        ("4. Opening Week Low + 5% (Higher Floor)",
         lambda ep, op_h, op_l, row: op_l * 1.05),

        # 5. Opening Week High - 5% (Retest failure buffer below breakout level)
        ("5. Opening Week High - 5% (Retest Buffer)",
         lambda ep, op_h, op_l, row: op_h * 0.95),

        # 6. Opening Week High - 10%
        ("6. Opening Week High - 10%",
         lambda ep, op_h, op_l, row: op_h * 0.90),

        # 7. Breakout Candle Low (Structural Bar Low)
        ("7. Breakout Candle Low (Bar Low)",
         lambda ep, op_h, op_l, row: float(row['low'])),

        # 8. Fixed -15% Static Stop
        ("8. Fixed -15% Static Stop",
         lambda ep, op_h, op_l, row: ep * 0.85),

        # 9. Fixed -20% Static Stop
        ("9. Fixed -20% Static Stop",
         lambda ep, op_h, op_l, row: ep * 0.80),

        # 10. Option B: min(Entry * 0.80, Open Week Low)
        ("10. Option B: min(Entry*0.80, OpWk Low)",
         lambda ep, op_h, op_l, row: min(ep * 0.80, op_l)),

        # 11. Option A: max(Entry * 0.80, OpWk Low) [Hard 20% Risk Cap]
        ("11. Option A: max(Entry*0.80, OpWk Low)",
         lambda ep, op_h, op_l, row: max(ep * 0.80, op_l)),
    ]

    results = []
    trade_ledgers = {}

    for label, fn in stop_configs:
        tdf = run_sweep(fn)
        m = compute_metrics(tdf, label)
        results.append(m)
        trade_ledgers[label] = tdf

    # Print comparative table
    print(f"\n{'Stop Configuration':<42} | {'Avg SL%':>7} | {'Win%':>5} | {'W/L':>7} | {'AvgWin':>7} | {'AvgLoss':>7} | {'Payoff':>6} | {'PF':>5} | {'Exp':>7} | {'AvgPeak':>7} | {'Compounded':>10} | {'MaxDD':>7}")
    print("-" * 155)
    for m in results:
        wl = f"{m['wins']}/{m['losses']}"
        sl_str = f"{m['avg_init_sl']:>+5.1f}%" if "Pure" not in m['label'] else "  ATR  "
        print(f"{m['label']:<42} | {sl_str:>7} | {m['wr']:>4.1f}% | {wl:>7} | {m['avg_win']:>+6.1f}% | {m['avg_loss']:>-6.1f}% | 1:{m['payoff']:>.2f} | {m['pf']:>5.2f} | {m['exp']:>+6.2f}% | {m['avg_peak']:>+6.1f}% | {m['compounded']:>+9.1f}% | {m['max_dd']:>6.1f}%")

    # Save summary to CSV
    summary_df = pd.DataFrame(results)
    csv_out = os.path.join(WORKSPACE, "new_strategy", "stop_sweep_summary.csv")
    summary_df.to_csv(csv_out, index=False)
    print(f"\nSaved summary comparison to: {csv_out}")


if __name__ == "__main__":
    main()
