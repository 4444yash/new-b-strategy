with open('new_strategy/run_portfolio_and_mc.py', 'r') as f:
    text1 = f.read()

with open('new_strategy/run_portfolio_per_era.py', 'r') as f:
    text2 = f.read()

with open('new_strategy/combine_all_10_cohorts.py', 'r') as f:
    text3 = f.read()

print("--- run_portfolio_and_mc.py allocation snippet ---")
for line in text1.split('\n'):
    if 'alloc' in line or 'capital' in line or 'skipped' in line:
        print(line)

print("\n--- run_portfolio_per_era.py allocation snippet ---")
for line in text2.split('\n'):
    if 'alloc' in line or 'capital' in line or 'skipped' in line:
        print(line)

print("\n--- combine_all_10_cohorts.py allocation snippet ---")
for line in text3.split('\n'):
    if 'alloc' in line or 'capital' in line or 'skipped' in line:
        print(line)

