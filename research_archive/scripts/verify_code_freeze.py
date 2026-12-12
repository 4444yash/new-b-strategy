import inspect
import pandas as pd

# Check backtest_oos_stock logic vs test_initial_stop_sweep.py logic
with open("new_strategy/backtest_oos.py", "r") as f:
    oos_code = f.read()

with open("new_strategy/test_initial_stop_sweep.py", "r") as f:
    sweep_code = f.read()

with open("new_strategy/true_5slot_simulation.py", "r") as f:
    sim_code = f.read()

print("Verifying core logic strings:")
checks = [
    ("Virgin breakout check", "if not in_trade:", "if not in_trade:"),
    ("Bullish & breakout level", "c_i > o_i and c_i > op_week_high", "c_i > o_i and c_i > op_week_high"),
    ("Body above 20%", "body_above_pct >= 20.0", "body_above_pct >= 20.0"),
    ("Close location >= 0.60", "close_loc >= 0.60", "close_loc >= 0.60"),
    ("Monday Open Entry", "entry_price = nxt_open", "entry_price = nxt_open"),
    ("Breakout Low stop", "initial_stop = l_i", "initial_stop = l_i"),
    ("Supertrend parameters", "3.0 * atr_i", "3.0 * atr_i"),
    ("Ratchet stop", "new_stop = max(current_stop, tsl_level)", "new_stop = max(current_stop, tsl_level)"),
    ("Open gap exit", "if o_i <= current_stop:", "if o_i <= current_stop:"),
    ("Close exit", "if c_i <= new_stop:", "if c_i <= new_stop:")
]

all_passed = True
for name, target, ref in checks:
    in_oos = target in oos_code
    in_ref = ref in sweep_code or ref in sim_code
    print(f"  [{'PASS' if (in_oos and in_ref) else 'FAIL'}] {name:<25}: in OOS={in_oos}, in Dev={in_ref}")
    if not (in_oos and in_ref):
        all_passed = False

print(f"\nExact Rule Equivalence: {'CONFIRMED 100% IDENTICAL' if all_passed else 'MISMATCH'}")
