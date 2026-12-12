"""
Out-Of-Sample (OOS) Backtest Engine for IPO Weekly Breakout Strategy.
Universe: 84 Verified IPO Stocks (Listed March 2024 to October 2024).

Frozen Strategy Rules:
1. Timeframe: Weekly (1wk)
2. Breakout Level: High of IPO Listing Week (Bar 0)
3. Signal Trigger (Friday Close):
   - Virgin breakout only (first base breakout above listing high)
   - Close > Open (Bullish weekly bar)
   - Close > Opening Week High
   - Body above Opening Week High >= 20%
   - Close location >= 0.60 (Upper 40% of weekly range)
4. Entry: Monday Open (Bar i+1 Open)
5. Initial Stop: Breakout Candle Low (Bar i Low)
6. Trailing Handover: Supertrend(10, 3) ratcheted, taking over once it climbs above Breakout Low
7. Exit: Monday Open gap-down <= stop OR Friday Close <= ratcheted stop
"""

import os
import json
import pandas as pd
import numpy as np

WORKSPACE = r"c:\Users\ASAD\Desktop\v42"
OOS_CACHE_DIR = os.path.join(WORKSPACE, "new_strategy", "oos_data_cache")
MANIFEST_PATH = os.path.join(WORKSPACE, "new_strategy", "oos_manifest.json")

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

def backtest_oos_stock(df, meta):
    if len(df) < 2:
        return []

    df = df.dropna(subset=['open', 'high', 'low', 'close']).copy()
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date').reset_index(drop=True)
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

        # Trade management
        if in_trade:
            # Update peak price
            if h_i > current_trade['peak_price']:
                current_trade['peak_price'] = h_i
                current_trade['peak_date'] = bar_date

            is_exited = False
            exit_price = 0.0
            exit_reason = ""

            # 1. Monday Open Gap-down check
            if o_i <= current_stop:
                is_exited = True
                exit_price = o_i
                exit_reason = "SL Hit (Open Gap)"
            else:
                # 2. Ratchet Supertrend
                tsl_level = (h_i + l_i) / 2.0 - (3.0 * atr_i)
                new_stop = max(current_stop, tsl_level)

                # 3. Friday Close check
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
                break  # Virgin breakout only: one trade per stock

        # Breakout signal evaluation (Friday Close)
        if not in_trade:
            if c_i > o_i and c_i > op_week_high:
                body = c_i - o_i
                body_above = c_i - max(o_i, op_week_high)
                body_above_pct = (body_above / body) * 100.0 if body > 0 else 0.0

                range_span = h_i - l_i
                close_loc = (c_i - l_i) / range_span if range_span > 0 else 1.0

                # Check Rule 3, 4, 5
                if body_above_pct >= 20.0 and close_loc >= 0.60:
                    if i + 1 < len(df):
                        nxt_row = df.iloc[i + 1]
                        nxt_open = float(nxt_row['open'])
                        nxt_high = float(nxt_row['high'])
                        if nxt_open > 0 and not np.isnan(nxt_open):
                            entry_price = nxt_open
                            entry_date = nxt_row['date_str']
                            entry_bar_idx = i + 1

                            # Finalist 1 Rule: Initial Stop = Breakout Candle Low (Bar i Low)
                            initial_stop = l_i
                            current_stop = initial_stop

                            in_trade = True
                            current_trade = {
                                "num": meta.get("num", 0),
                                "symbol": meta.get("ticker", ""),
                                "name": meta.get("name", ""),
                                "listing_date": op_week_date,
                                "op_week_high": op_week_high,
                                "op_week_low": op_week_low,
                                "signal_date": bar_date,
                                "signal_open": o_i,
                                "signal_high": h_i,
                                "signal_low": l_i,
                                "signal_close": c_i,
                                "body_above_pct": body_above_pct,
                                "close_loc": close_loc,
                                "candle_power": body_above_pct * close_loc,
                                "entry_date": entry_date,
                                "entry_price": entry_price,
                                "entry_bar_idx": entry_bar_idx,
                                "initial_stop": initial_stop,
                                "initial_stop_pct": (initial_stop - entry_price) / entry_price * 100.0,
                                "peak_price": max(entry_price, nxt_high),
                                "peak_date": entry_date,
                                "is_closed": False
                            }

    # If still open at dataset end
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

def run_all_oos_trades():
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    all_trades = []
    for item in manifest["resolved"]:
        ticker = item["ticker"]
        csv_path = os.path.join(OOS_CACHE_DIR, f"{ticker}.csv")
        if not os.path.exists(csv_path):
            continue
        df = pd.read_csv(csv_path)
        trades = backtest_oos_stock(df, item)
        all_trades.extend(trades)

    trades_df = pd.DataFrame(all_trades)
    if len(trades_df) > 0:
        trades_df = trades_df.sort_values("entry_date").reset_index(drop=True)
        trades_df.to_csv(os.path.join(WORKSPACE, "new_strategy", "oos_trades.csv"), index=False)

    return trades_df

def compute_metrics(trades_df):
    if len(trades_df) == 0:
        return {}

    closed = trades_df[trades_df['is_closed'] == True]
    open_tr = trades_df[trades_df['is_closed'] == False]
    all_tr = trades_df

    def stats(sub, label):
        n = len(sub)
        if n == 0:
            return {f"{label}_count": 0}
        wins = sub[sub['pnl_pct'] > 0]
        losses = sub[sub['pnl_pct'] <= 0]
        n_wins = len(wins)
        n_losses = len(losses)
        wr = (n_wins / n) * 100.0
        avg_win = wins['pnl_pct'].mean() if n_wins > 0 else 0.0
        avg_loss = losses['pnl_pct'].mean() if n_losses > 0 else 0.0
        payoff = abs(avg_win / avg_loss) if avg_loss != 0 else np.nan
        sum_win = wins['pnl_pct'].sum()
        sum_loss = abs(losses['pnl_pct'].sum())
        pf = (sum_win / sum_loss) if sum_loss > 0 else np.nan
        exp = (wr / 100.0 * avg_win) + ((1.0 - wr / 100.0) * avg_loss)
        avg_hold = sub['hold_weeks'].mean()
        avg_peak = sub['peak_gain_pct'].mean()

        return {
            f"{label}_count": n,
            f"{label}_wins": n_wins,
            f"{label}_losses": n_losses,
            f"{label}_win_rate": wr,
            f"{label}_avg_win": avg_win,
            f"{label}_avg_loss": avg_loss,
            f"{label}_payoff": payoff,
            f"{label}_profit_factor": pf,
            f"{label}_expectancy": exp,
            f"{label}_avg_hold": avg_hold,
            f"{label}_avg_peak_gain": avg_peak
        }

    m = {}
    m.update(stats(closed, "closed"))
    m.update(stats(all_tr, "all"))
    m["open_count"] = len(open_tr)

    # Unconstrained 20% Compounded Equity Curve (Ordered by exit date)
    sorted_trades = trades_df.sort_values('exit_date').reset_index(drop=True)
    equity = 100.0
    equity_curve = [equity]
    for _, tr in sorted_trades.iterrows():
        pnl = tr['pnl_pct']
        equity *= (1.0 + 0.20 * (pnl / 100.0))
        equity_curve.append(equity)

    eq_arr = np.array(equity_curve)
    peaks = np.maximum.accumulate(eq_arr)
    dds = (eq_arr - peaks) / peaks * 100.0
    max_dd = dds.min()
    comp_ret = equity - 100.0

    m["compounded_return"] = comp_ret
    m["max_drawdown"] = max_dd

    return m

def run_slot_simulation(candidate_trades, num_slots=5, priority="candle_power"):
    """
    True slot simulation with weekly timeline and strict slot concurrency.
    Matches true_5slot_simulation.py logic.
    """
    if len(candidate_trades) == 0:
        return {}

    df = candidate_trades.copy()
    df['entry_dt'] = pd.to_datetime(df['entry_date'])
    df['exit_dt'] = pd.to_datetime(df['exit_date'])

    # Sort signals by entry_date, then priority
    df = df.sort_values(['entry_dt', priority], ascending=[True, False]).reset_index(drop=True)

    min_date = df['entry_dt'].min()
    max_date = df['exit_dt'].max()
    all_weeks = pd.date_range(start=min_date, end=max_date, freq='W-MON')

    initial_capital = 1000000.0  # 10 Lakhs
    slot_capital = [initial_capital / num_slots] * num_slots
    slot_occupied = [False] * num_slots
    slot_trade = [None] * num_slots

    executed = []
    skipped = []
    weekly_equity = []

    for current_week in all_weeks:
        w_str = current_week.strftime('%Y-%m-%d')

        # 1. Release slots where exit_date has arrived
        for s in range(num_slots):
            if slot_occupied[s]:
                t = slot_trade[s]
                if t['exit_dt'] <= current_week:
                    pnl = t['pnl_pct'] - 0.15  # 0.15% friction
                    slot_capital[s] *= (1.0 + pnl / 100.0)
                    slot_occupied[s] = False
                    slot_trade[s] = None
                    executed.append(t)

        # 2. Check for new signals triggering this week
        new_signals = df[df['entry_dt'] == current_week]
        for _, sig in new_signals.iterrows():
            free_slots = [s for s in range(num_slots) if not slot_occupied[s]]
            if len(free_slots) > 0:
                chosen_slot = free_slots[0]
                slot_occupied[chosen_slot] = True
                slot_trade[chosen_slot] = sig.to_dict()
            else:
                skipped.append(sig.to_dict())

        # 3. Calculate total portfolio value at this week
        total_val = sum(slot_capital)
        weekly_equity.append({"week": w_str, "equity": total_val})

    # Close any still-open positions at end
    for s in range(num_slots):
        if slot_occupied[s]:
            t = slot_trade[s]
            pnl = t['pnl_pct'] - 0.15
            slot_capital[s] *= (1.0 + pnl / 100.0)
            executed.append(t)

    eq_df = pd.DataFrame(weekly_equity)
    eq_df['peak'] = eq_df['equity'].cummax()
    eq_df['dd'] = (eq_df['equity'] - eq_df['peak']) / eq_df['peak'] * 100.0
    max_dd = eq_df['dd'].min()
    final_equity = sum(slot_capital)
    compounded_ret = (final_equity - initial_capital) / initial_capital * 100.0

    exec_df = pd.DataFrame(executed)
    wins = exec_df[exec_df['pnl_pct'] > 0]
    losses = exec_df[exec_df['pnl_pct'] <= 0]
    wr = len(wins) / len(exec_df) * 100.0 if len(exec_df) > 0 else 0
    avg_w = wins['pnl_pct'].mean() if len(wins) > 0 else 0
    avg_l = abs(losses['pnl_pct'].mean()) if len(losses) > 0 else 1
    pf = wins['pnl_pct'].sum() / abs(losses['pnl_pct'].sum()) if len(losses) > 0 else 99

    return {
        "candidate_trades": len(df),
        "executed_trades": len(exec_df),
        "skipped_trades": len(skipped),
        "wins": len(wins),
        "losses": len(losses),
        "wr": wr,
        "avg_win": avg_w,
        "avg_loss": avg_l,
        "pf": pf,
        "compounded": compounded_ret,
        "max_dd": max_dd,
        "final_capital": final_equity,
        "executed_list": exec_df,
        "skipped_list": pd.DataFrame(skipped)
    }

if __name__ == '__main__':
    print("=" * 80)
    print("RUNNING OUT-OF-SAMPLE (OOS) STRATEGY BACKTEST")
    print("=" * 80)
    trades_df = run_all_oos_trades()
    print(f"Total OOS Breakout Trades Found: {len(trades_df)}")

    metrics = compute_metrics(trades_df)
    print("\n--- UNCONSTRAINED TRADE-LEVEL OOS PERFORMANCE METRICS ---")
    for k, v in metrics.items():
        if isinstance(v, float):
            print(f"{k:<25}: {v:10.2f}")
        else:
            print(f"{k:<25}: {v}")

    # 5-Slot Portfolio Simulation
    print("\n" + "=" * 80)
    print("--- TRUE 5-SLOT CALENDAR SIMULATION (20% per slot) ---")
    print("=" * 80)
    sim5 = run_slot_simulation(trades_df, num_slots=5)
    print(f"Candidate Signals      : {sim5['candidate_trades']}")
    print(f"Executed Trades        : {sim5['executed_trades']}")
    print(f"Skipped (Slots Full)   : {sim5['skipped_trades']}")
    print(f"Win Rate               : {sim5['wr']:.2f}% ({sim5['wins']}W / {sim5['losses']}L)")
    print(f"Average Win            : +{sim5['avg_win']:.2f}%")
    print(f"Average Loss           : -{sim5['avg_loss']:.2f}%")
    print(f"Profit Factor          : {sim5['pf']:.2f}")
    print(f"Compounded Ret (10L)   : {sim5['compounded']:+.2f}% (Final: Rs. {sim5['final_capital']:,.2f})")
    print(f"Portfolio Max Drawdown : {sim5['max_dd']:.2f}%")

    # 10-Slot Portfolio Simulation
    print("\n" + "=" * 80)
    print("--- TRUE 10-SLOT CALENDAR SIMULATION (10% per slot) ---")
    print("=" * 80)
    sim10 = run_slot_simulation(trades_df, num_slots=10)
    print(f"Candidate Signals      : {sim10['candidate_trades']}")
    print(f"Executed Trades        : {sim10['executed_trades']}")
    print(f"Skipped (Slots Full)   : {sim10['skipped_trades']}")
    print(f"Win Rate               : {sim10['wr']:.2f}% ({sim10['wins']}W / {sim10['losses']}L)")
    print(f"Average Win            : +{sim10['avg_win']:.2f}%")
    print(f"Average Loss           : -{sim10['avg_loss']:.2f}%")
    print(f"Profit Factor          : {sim10['pf']:.2f}")
    print(f"Compounded Ret (10L)   : {sim10['compounded']:+.2f}% (Final: Rs. {sim10['final_capital']:,.2f})")
    print(f"Portfolio Max Drawdown : {sim10['max_dd']:.2f}%")

    # Save simulation executed lists
    if len(sim5['executed_list']) > 0:
        sim5['executed_list'].to_csv(os.path.join(WORKSPACE, "new_strategy", "oos_5slot_trades.csv"), index=False)
    if len(sim10['executed_list']) > 0:
        sim10['executed_list'].to_csv(os.path.join(WORKSPACE, "new_strategy", "oos_10slot_trades.csv"), index=False)

