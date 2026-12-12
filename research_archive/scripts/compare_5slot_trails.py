import pandas as pd
from test_trailing_stop_suite import simulate_with_trail, daily_data, bos
from sim_5slot_close_vs_high import run_portfolio_5slot

models = [
    ("Baseline: Daily ST (10, 3.0)", "st_3.0"),
    ("Trailing 10-Day Low", "low10"),
    ("ATR Ratchet (Peak Close - 3.0*ATR)", "atr_ratchet_3.0"),
    ("Chandelier Exit (14d HH - 3.0*ATR)", "chandelier_3atr"),
    ("Breakeven at +20% + ST 3.0", "breakeven_at_20_st3")
]

print("=" * 95)
print("REALISTIC 5-SLOT PORTFOLIO COMPARISON (Rs 10 Lakh Starting Capital)")
print("=" * 95)
print(f"{'Trailing SL Model':<38} | {'Final Equity':<15} | {'Multiple':<9} | {'Max DD %':<10}")
print("-" * 95)

for label, key in models:
    trades = []
    for sym, b in bos.items():
        t = simulate_with_trail(daily_data[sym], b, trail_model=key)
        trades.append(t)
    tdf = pd.DataFrame(trades)
    res = run_portfolio_5slot(tdf)
    print(f"{label:<38} | Rs {res['final_cap']:>11,.0f} | {res['multiple']:>6.2f}x   | {res['max_dd_pct']:>7.2f}%")
print("=" * 95)

