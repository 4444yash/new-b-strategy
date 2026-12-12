import pandas as pd

with open('new_strategy/run_portfolio_per_era.py', 'r') as f:
    code_per_era = f.read()

with open('new_strategy/combine_all_10_cohorts.py', 'r') as f:
    code_10_cohorts = f.read()

# Let's extract the exact run_portfolio function from both
import difflib
diff = difflib.unified_diff(code_per_era.splitlines(), code_10_cohorts.splitlines(), lineterm='')
print('\n'.join([l for l in list(diff)[:40]]))

