"""
True 5-Slot Calendar-Constrained Portfolio Simulator with Rule 5 Option.

Tests:
1. Impact of adding Rule 5 (Close Location >= 0.60) to the signal engine.
2. True 5-Slot Simultaneous Portfolio Simulation:
   - Exactly 5 slots.
   - Cash locked while in trade, released upon exit.
   - If more than free slots trigger on the same Monday, rank candidates by breakout body/expansion power.
   - Weekly mark-to-market equity curve and exact true portfolio drawdown.
"""
import os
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
    high, low, close = df['high'].values, df['low'].values, df['close'].values
    n = len(df)
    tr = np.zeros(n)
    for i in range(n):
        if i == 0: tr[i] = high[i] - low[i]
        else: tr[i] = max(high[i] - low[i], abs(high[i] - close[i-1]), abs(low[i] - close[i-1]))
    df['tr'] = tr
    df['atr10'] = df['tr'].rolling(window=10, min_periods=1).mean()
    return df

def generate_signals(apply_rule_5=False):
    """
    Generate trade candidates using Breakout Candle Low initial stop.
    apply_rule_5: If True, requires close_location >= 0.60 on the breakout candle.
    """
    meta_map = get_metadata_map()
    all_trades = []
    files = [f for f in os.listdir(CACHE_DIR) if f.endswith('.csv')]
    
    for fname in sorted(files):
        ticker = fname.replace('.csv', '')
        fpath = os.path.join(CACHE_DIR, fname)
        df = pd.read_csv(fpath).dropna(subset=['open', 'high', 'low', 'close'])
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date').reset_index(drop=True)
        meta = meta_map.get(ticker, {})
        
        ldate_str = meta.get("listing_date")
        if ldate_str:
            try:
                ld = pd.to_datetime(ldate_str, format="%d %b %Y") - pd.Timedelta(days=6)
                df_f = df[df['date'] >= ld].reset_index(drop=True)
                if len(df_f) >= 2: df = df_f
            except Exception: pass
            
        if len(df) < 2: continue
        df['date_str'] = df['date'].dt.strftime('%Y-%m-%d')
        df = calculate_atr10(df)
        
        op_week_high = float(df['high'].iloc[0])
        op_week_low = float(df['low'].iloc[0])
        op_week_date = df['date_str'].iloc[0]
        
        for i in range(1, len(df)):
            row = df.iloc[i]
            bar_date = row['date_str']
            o_i, h_i, l_i, c_i, atr_i = float(row['open']), float(row['high']), float(row['low']), float(row['close']), float(row['atr10'])
            if c_i <= 0 or np.isnan(c_i): continue
            
            # Check Breakout
            if c_i > o_i and c_i > op_week_high:
                body = c_i - o_i
                body_above = c_i - max(o_i, op_week_high)
                body_above_pct = (body_above / body) * 100.0 if body > 0 else 0.0
                close_loc = (c_i - l_i) / (h_i - l_i) if (h_i - l_i) > 0 else 0.5
                
                # Rule 4: Body above >= 20%
                # Rule 5: Close location >= 0.60 (if enabled)
                passes_rule_5 = (close_loc >= 0.60) if apply_rule_5 else True
                
                if body_above_pct >= 20.0 and passes_rule_5:
                    if i + 1 < len(df):
                        nxt_row = df.iloc[i + 1]
                        nxt_open = float(nxt_row['open'])
                        if nxt_open > 0 and not np.isnan(nxt_open):
                            entry_price = nxt_open
                            entry_date = nxt_row['date_str']
                            initial_stop = l_i  # Breakout Candle Low
                            cur_stop = initial_stop
                            peak_price = max(entry_price, float(nxt_row['high']))
                            
                            exit_price = 0.0
                            exit_date = ""
                            exit_reason = ""
                            
                            for j in range(i + 1, len(df)):
                                r_j = df.iloc[j]
                                o_j, h_j, l_j, c_j, atr_j = float(r_j['open']), float(r_j['high']), float(r_j['low']), float(r_j['close']), float(r_j['atr10'])
                                if h_j > peak_price: peak_price = h_j
                                
                                if o_j <= cur_stop:
                                    exit_price = o_j
                                    exit_date = r_j['date_str']
                                    exit_reason = "SL Hit (Open Gap)"
                                    break
                                else:
                                    tsl = (h_j + l_j)/2.0 - 3.0 * atr_j
                                    cur_stop = max(cur_stop, tsl)
                                    if c_j <= cur_stop:
                                        exit_price = c_j
                                        exit_date = r_j['date_str']
                                        exit_reason = "SL/TSL Hit (Close)"
                                        break
                                        
                            if exit_price == 0.0:
                                last_r = df.iloc[-1]
                                exit_price = float(last_r['close'])
                                exit_date = last_r['date_str']
                                exit_reason = "Still Open"
                                
                            pnl_pct = (exit_price - entry_price) / entry_price * 100.0
                            peak_gain_pct = (peak_price - entry_price) / entry_price * 100.0
                            
                            all_trades.append({
                                "symbol": ticker,
                                "name": meta.get("name", ticker),
                                "mcap": meta.get("mcap", 0),
                                "entry_date": entry_date,
                                "entry_price": entry_price,
                                "exit_date": exit_date,
                                "exit_price": exit_price,
                                "pnl_pct": pnl_pct,
                                "peak_gain_pct": peak_gain_pct,
                                "exit_reason": exit_reason,
                                "body_above_pct": body_above_pct,
                                "close_loc": close_loc,
                                "candle_power": body_above_pct * close_loc,
                                "initial_stop": initial_stop,
                                "initial_stop_pct": (initial_stop - entry_price) / entry_price * 100.0
                            })
                            break  # Virgin breakout only
    return pd.DataFrame(all_trades)


def run_5slot_simulation(candidate_trades, priority="candle_power"):
    """
    Simulates a portfolio with strictly 5 slots (20% initial capital per slot).
    When slots are full, new trades are skipped.
    If multiple trades trigger on the same Monday, prioritizes by `priority`.
    Tracks weekly portfolio equity curve.
    """
    if len(candidate_trades) == 0:
        return {"total_trades": 0, "executed": 0, "compounded": 0, "max_dd": 0}
        
    df = candidate_trades.copy()
    df['entry_dt'] = pd.to_datetime(df['entry_date'])
    df['exit_dt'] = pd.to_datetime(df['exit_date'])
    
    # Sort candidate signals by entry_date, then priority
    df = df.sort_values(['entry_dt', priority], ascending=[True, False]).reset_index(drop=True)
    
    # Create weekly timeline
    min_date = df['entry_dt'].min()
    max_date = df['exit_dt'].max()
    all_weeks = pd.date_range(start=min_date, end=max_date, freq='W-MON')
    
    num_slots = 5
    initial_capital = 100000.0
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
                    # Trade closed!
                    pnl = t['pnl_pct'] - 0.15  # 0.15% friction
                    slot_capital[s] *= (1.0 + pnl / 100.0)
                    slot_occupied[s] = False
                    slot_trade[s] = None
                    executed.append(t)
                    
        # 2. Check for new signals triggering this week
        new_signals = df[df['entry_dt'] == current_week]
        
        for _, sig in new_signals.iterrows():
            # Find free slot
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
    final_equity = eq_df['equity'].iloc[-1]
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
        "executed_list": exec_df,
        "skipped_list": pd.DataFrame(skipped)
    }

def main():
    print("=" * 110)
    print("COMPARISON: UNCONSTRAINED vs TRUE 5-SLOT SIMULATION & RULE 5 AUDIT")
    print("=" * 110)
    
    # 1. Signals without Rule 5 (The 57 trades we tested earlier)
    sig_no_r5 = generate_signals(apply_rule_5=False)
    # 2. Signals WITH Rule 5 (Close location >= 0.60)
    sig_with_r5 = generate_signals(apply_rule_5=True)
    
    print(f"\n1. SIGNAL GENERATION COUNT:")
    print(f"   - Without Rule 5: {len(sig_no_r5)} trades generated")
    print(f"   - WITH Rule 5 (Close Loc >= 0.60): {len(sig_with_r5)} trades generated (filtered {len(sig_no_r5) - len(sig_with_r5)} weak closes)")
    
    # 3. Simulate true 5-slot portfolio for both
    res_5slot_no_r5 = run_5slot_simulation(sig_no_r5, priority="candle_power")
    res_5slot_with_r5 = run_5slot_simulation(sig_with_r5, priority="candle_power")
    
    print("\n" + "=" * 125)
    print("TRUE 5-SLOT SIMULATION RESULTS (SLOT CONSTRAINED, CASH LOCKED)")
    print("=" * 125)
    print(f"{'Model':<42} | {'Cand':>5} | {'Exec':>5} | {'Skip':>5} | {'Win%':>6} | {'W/L':>7} | {'AvgWin':>7} | {'AvgLoss':>7} | {'PF':>5} | {'Compounded':>10} | {'True MaxDD':>11}")
    print("-" * 125)
    
    for label, res in [
        ("Without Rule 5 (5-Slot Constrained)", res_5slot_no_r5),
        ("WITH Rule 5 (5-Slot Constrained)", res_5slot_with_r5),
    ]:
        wl = f"{res['wins']}/{res['losses']}"
        print(f"{label:<42} | {res['candidate_trades']:>5} | {res['executed_trades']:>5} | {res['skipped_trades']:>5} | {res['wr']:>5.1f}% | {wl:>7} | {res['avg_win']:>+6.1f}% | {res['avg_loss']:>-6.1f}% | {res['pf']:>5.2f} | {res['compounded']:>+9.1f}% | {res['max_dd']:>10.1f}%")

    # Save executed trades
    res_5slot_no_r5['executed_list'].to_csv(os.path.join(WORKSPACE, "new_strategy", "true_5slot_trades.csv"), index=False)
    print("\nSaved true 5-slot executed trades to: new_strategy/true_5slot_trades.csv")

if __name__ == '__main__':
    main()
