"""
Comprehensive Finalist Evaluation:
1. Breakout Candle Low (Stop = Low of breakout weekly candle)
2. Opening-Week Low + 5% (Stop = 1.05 * Opening Week Low)

Reports:
- Median Returns (all trades, winners, losers)
- Truncation Analysis (Top 3, Top 4, Top 5 winners removed)
- Fate of Top 10 Winners
"""

import pandas as pd
import numpy as np

def load_data():
    df_base = pd.read_csv('new_strategy/first_breakout_trades.csv')
    df_brk = pd.read_csv('new_strategy/finalist_breakout_low.csv')
    df_opw = pd.read_csv('new_strategy/finalist_opw_plus5.csv')
    return df_base, df_brk, df_opw

def compute_metrics(df, label):
    closed = df[df['is_closed'] == True].copy()
    wins = closed[closed['pnl_pct'] > 0]
    losses = closed[closed['pnl_pct'] <= 0]
    
    wr = len(wins) / len(closed) * 100.0 if len(closed) > 0 else 0
    avg_w = wins['pnl_pct'].mean() if len(wins) > 0 else 0
    avg_l = abs(losses['pnl_pct'].mean()) if len(losses) > 0 else 1
    med_all = closed['pnl_pct'].median() if len(closed) > 0 else 0
    med_w = wins['pnl_pct'].median() if len(wins) > 0 else 0
    med_l = losses['pnl_pct'].median() if len(losses) > 0 else 0
    mean_all = closed['pnl_pct'].mean() if len(closed) > 0 else 0
    
    payoff = avg_w / avg_l if avg_l > 0 else 0
    gross_w = wins['pnl_pct'].sum() if len(wins) > 0 else 0
    gross_l = abs(losses['pnl_pct'].sum()) if len(losses) > 0 else 0
    pf = gross_w / gross_l if gross_l > 0 else 99.0
    exp = (wr / 100.0 * avg_w) - ((1.0 - wr / 100.0) * avg_l)
    
    # 20% compounding
    eq = 100.0
    peak = 100.0
    max_dd = 0.0
    for pnl in closed.sort_values('exit_date')['pnl_pct'] - 0.15:
        eq *= (1.0 + 0.20 * pnl / 100.0)
        peak = max(peak, eq)
        max_dd = min(max_dd, (eq - peak) / peak * 100.0)
        
    return {
        "label": label,
        "n_total": len(closed),
        "wins": len(wins),
        "losses": len(losses),
        "wr": wr,
        "mean_all": mean_all,
        "med_all": med_all,
        "avg_w": avg_w,
        "med_w": med_w,
        "avg_l": avg_l,
        "med_l": med_l,
        "payoff": payoff,
        "pf": pf,
        "exp": exp,
        "compounded": eq - 100.0,
        "max_dd": max_dd
    }

def stress_test_truncation(df, name):
    print(f"\n{'='*90}")
    print(f"STRESS TEST: {name} (OUTLIER REMOVAL)")
    print(f"{'='*90}")
    print(f"{'Scenario':<28} | {'N':>3} | {'Win%':>5} | {'W/L':>7} | {'AvgWin':>7} | {'AvgLoss':>7} | {'MedAll':>7} | {'PF':>5} | {'Exp':>7} | {'Compounded':>10} | {'MaxDD':>7}")
    print(f"{'-'*90}")
    
    scenarios = [
        ("Full Ledger (All Trades)", 0),
        ("Top 3 Winners Removed", 3),
        ("Top 4 Winners Removed", 4),
        ("Top 5 Winners Removed", 5),
    ]
    
    for label, k in scenarios:
        tdf = df.sort_values('pnl_pct', ascending=False).reset_index(drop=True)
        if k > 0:
            tdf = tdf.iloc[k:].copy()
        m = compute_metrics(tdf, label)
        wl = f"{m['wins']}/{m['losses']}"
        print(f"{label:<28} | {m['n_total']:>3} | {m['wr']:>4.1f}% | {wl:>7} | {m['avg_w']:>+6.1f}% | {m['avg_l']:>-6.1f}% | {m['med_all']:>+6.1f}% | {m['pf']:>5.2f} | {m['exp']:>+6.2f}% | {m['compounded']:>+9.1f}% | {m['max_dd']:>6.1f}%")

def fate_of_top_10(df_base, df_brk, df_opw):
    top10_syms = df_base.sort_values('pnl_pct', ascending=False)['symbol'].head(10).tolist()
    
    print(f"\n{'='*130}")
    print("FATE OF THE TOP 10 WINNERS ACROSS BOTH FINALISTS")
    print(f"{'='*130}")
    print(f"| {'#':<2} | {'Company':<25} | {'Symbol':<14} | {'Baseline P&L':>12} | {'Breakout Low P&L':>16} | {'Status (Brk)':<15} | {'OpWk Low+5% P&L':>16} | {'Status (OpWk)':<15} |")
    print(f"{'-'*130}")
    
    for idx, sym in enumerate(top10_syms):
        row_base = df_base[df_base['symbol'] == sym].iloc[0]
        row_brk = df_brk[df_brk['symbol'] == sym]
        row_opw = df_opw[df_opw['symbol'] == sym]
        
        name = row_base['name'][:25]
        pnl_base_str = f"{row_base['pnl_pct']:>+8.2f}%"
        
        if len(row_brk) > 0:
            r_b = row_brk.iloc[0]
            pnl_brk_str = f"{r_b['pnl_pct']:>+8.2f}%"
            stat_brk = "SURVIVED" if r_b['pnl_pct'] > 50 else ("STOPPED EARLY" if r_b['pnl_pct'] < 0 else "PARTIAL")
        else:
            pnl_brk_str = "    N/A"
            stat_brk = "NO TRADE"
            
        if len(row_opw) > 0:
            r_o = row_opw.iloc[0]
            pnl_opw_str = f"{r_o['pnl_pct']:>+8.2f}%"
            stat_opw = "SURVIVED" if r_o['pnl_pct'] > 50 else ("STOPPED EARLY" if r_o['pnl_pct'] < 0 else "PARTIAL")
        else:
            pnl_opw_str = "    N/A"
            stat_opw = "NO TRADE"
            
        print(f"| {idx+1:<2} | {name:<25} | {sym:<14} | {pnl_base_str:>12} | {pnl_brk_str:>16} | {stat_brk:<15} | {pnl_opw_str:>16} | {stat_opw:<15} |")
    print(f"{'='*130}")

def main():
    df_base, df_brk, df_opw = load_data()
    
    m_brk = compute_metrics(df_brk, "Finalist 1: Breakout Candle Low")
    m_opw = compute_metrics(df_opw, "Finalist 2: Opening-Week Low + 5%")
    
    print("="*105)
    print("CORE METRIC & MEDIAN RETURN COMPARISON")
    print("="*105)
    print(f"{'Metric':<35} | {'Breakout Candle Low':>25} | {'Opening-Week Low + 5%':>25}")
    print("-" * 105)
    print(f"{'Total Trades (Closed)':<35} | {m_brk['n_total']:>25} | {m_opw['n_total']:>25}")
    print(f"{'Win Rate (%)':<35} | {m_brk['wr']:>24.1f}% | {m_opw['wr']:>24.1f}%")
    wl_brk = f"{m_brk['wins']}/{m_brk['losses']}"
    wl_opw = f"{m_opw['wins']}/{m_opw['losses']}"
    print(f"{'Wins / Losses':<35} | {wl_brk:>25} | {wl_opw:>25}")
    print(f"{'Mean Trade Return (%)':<35} | {m_brk['mean_all']:>+24.2f}% | {m_opw['mean_all']:>+24.2f}%")
    print(f"{'MEDIAN Trade Return (%) [All]':<35} | {m_brk['med_all']:>+24.2f}% | {m_opw['med_all']:>+24.2f}%")
    print(f"{'Median Win (%)':<35} | {m_brk['med_w']:>+24.2f}% | {m_opw['med_w']:>+24.2f}%")
    print(f"{'Median Loss (%)':<35} | {m_brk['med_l']:>+24.2f}% | {m_opw['med_l']:>+24.2f}%")
    print(f"{'Average Win (%)':<35} | {m_brk['avg_w']:>+24.2f}% | {m_opw['avg_w']:>+24.2f}%")
    print(f"{'Average Loss (%)':<35} | {m_brk['avg_l']:>+24.2f}% | {m_opw['avg_l']:>+24.2f}%")
    po_brk = f"1 : {m_brk['payoff']:.2f}"
    po_opw = f"1 : {m_opw['payoff']:.2f}"
    print(f"{'Payoff Ratio (Avg Win / Avg Loss)':<35} | {po_brk:>25} | {po_opw:>25}")
    print(f"{'Profit Factor':<35} | {m_brk['pf']:>25.2f} | {m_opw['pf']:>25.2f}")
    print(f"{'Expectancy (% per trade)':<35} | {m_brk['exp']:>+24.2f}% | {m_opw['exp']:>+24.2f}%")
    print(f"{'Compounded Return (20% alloc)':<35} | {m_brk['compounded']:>+24.1f}% | {m_opw['compounded']:>+24.1f}%")
    print(f"{'Max Portfolio Drawdown (%)':<35} | {m_brk['max_dd']:>24.1f}% | {m_opw['max_dd']:>24.1f}%")
    
    # Stress test truncation
    stress_test_truncation(df_brk, "Finalist 1: Breakout Candle Low")
    stress_test_truncation(df_opw, "Finalist 2: Opening-Week Low + 5%")
    
    # Fate of Top 10
    fate_of_top_10(df_base, df_brk, df_opw)

if __name__ == '__main__':
    main()
