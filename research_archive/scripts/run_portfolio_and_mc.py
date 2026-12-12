import pandas as pd
import numpy as np

# Load master 207 trades
df = pd.read_csv('new_strategy/master_all_207_ipo_trades.csv')
print(f"Total Trades Loaded: {len(df)}")

df['entry_dt'] = pd.to_datetime(df['entry_date'])
df['exit_dt'] = pd.to_datetime(df['exit_date'])
df = df.sort_values(['entry_dt', 'ref_level'], ascending=[True, False]).reset_index(drop=True)

# 1. REALISTIC 5-SLOT PORTFOLIO SIMULATION
STARTING_CAPITAL = 1000000.0  # Rs 10 Lakhs
MAX_SLOTS = 5
SLIPPAGE_FEE_PCT = 0.2  # 0.2% round-trip friction

# Calendar simulation
daily_dates = pd.date_range(df['entry_dt'].min(), df['exit_dt'].max())

cash = STARTING_CAPITAL
active_positions = [] # dict: symbol, entry_dt, exit_dt, pnl_pct, slot_size, entry_cap
portfolio_history = []
executed_trades = []
missed_trades = []

# Group trades by entry date
trades_by_date = {}
for idx, r in df.iterrows():
    edt = r['entry_dt'].strftime('%Y-%m-%d')
    if edt not in trades_by_date:
        trades_by_date[edt] = []
    trades_by_date[edt].append(r)

for d in daily_dates:
    d_str = d.strftime('%Y-%m-%d')
    
    # 1. Process Exits on this day
    remaining_positions = []
    for pos in active_positions:
        if pos['exit_dt'].strftime('%Y-%m-%d') <= d_str:
            # Position exits today
            net_ret = (pos['pnl_pct'] - SLIPPAGE_FEE_PCT) / 100.0
            returned_cap = pos['slot_size'] * (1.0 + net_ret)
            cash += returned_cap
            executed_trades.append({
                'symbol': pos['symbol'],
                'entry_date': pos['entry_date'],
                'exit_date': d_str,
                'pnl_pct': pos['pnl_pct'] - SLIPPAGE_FEE_PCT,
                'profit_rs': returned_cap - pos['slot_size'],
                'hold_days': pos['hold_days'],
                'cohort': pos['cohort']
            })
        else:
            remaining_positions.append(pos)
    active_positions = remaining_positions
    
    # 2. Process Entries on this day
    if d_str in trades_by_date:
        candidates = trades_by_date[d_str]
        for cand in candidates:
            total_equity = cash + sum(p['slot_size'] for p in active_positions)
            if len(active_positions) < MAX_SLOTS:
                slot_alloc = total_equity / MAX_SLOTS
                actual_alloc = min(cash, slot_alloc)
                if actual_alloc > 1000: # Valid entry
                    cash -= actual_alloc
                    active_positions.append({
                        'symbol': cand['symbol'],
                        'name': cand['name'],
                        'entry_date': d_str,
                        'entry_dt': cand['entry_dt'],
                        'exit_dt': cand['exit_dt'],
                        'pnl_pct': cand['pnl_pct'],
                        'slot_size': actual_alloc,
                        'hold_days': cand['hold_days'],
                        'cohort': cand['cohort']
                    })
                else:
                    missed_trades.append({'symbol': cand['symbol'], 'date': d_str, 'reason': 'Insufficient Cash'})
            else:
                missed_trades.append({'symbol': cand['symbol'], 'date': d_str, 'reason': 'All 5 Slots Full'})
                
    total_val = cash + sum(p['slot_size'] for p in active_positions)
    portfolio_history.append({'date': d_str, 'equity': total_val, 'cash': cash, 'slots_used': len(active_positions)})

df_port = pd.DataFrame(portfolio_history)
df_port['hwm'] = df_port['equity'].cummax()
df_port['dd_pct'] = (df_port['equity'] - df_port['hwm']) / df_port['hwm'] * 100.0

final_equity = df_port['equity'].iloc[-1]
max_dd = df_port['dd_pct'].min()
total_mult = final_equity / STARTING_CAPITAL
years = (df['exit_dt'].max() - df['entry_dt'].min()).days / 365.25
cagr = (total_mult ** (1.0 / years) - 1.0) * 100.0

print("\n" + "=" * 90)
print("REALISTIC 5-SLOT PORTFOLIO SIMULATION (WITH 0.2% SLIPPAGE/FEES)")
print("=" * 90)
print(f"Starting Capital:            Rs {STARTING_CAPITAL:,.2f}")
print(f"Final Capital:               Rs {final_equity:,.2f} ({total_mult:.2f}x Starting Capital)")
print(f"Total Gain:                  +Rs {final_equity - STARTING_CAPITAL:,.2f} (+{(total_mult-1)*100:.1f}%)")
print(f"CAGR:                        {cagr:.2f}% per annum (over {years:.1f} years)")
print(f"Max Portfolio Drawdown:      {max_dd:.2f}%")
print(f"Total Trades Taken:          {len(executed_trades)} out of {len(df)} available ({len(missed_trades)} missed due to slot contention)")
print("=" * 90)

# 2. MONTE CARLO SIMULATION (10,000 Iterations)
np.random.seed(42)
NUM_SIMS = 10000
trade_returns = (df['pnl_pct'] - SLIPPAGE_FEE_PCT).values / 100.0
n_trades = len(trade_returns)

sim_final_equities = []
sim_max_dds = []

for _ in range(NUM_SIMS):
    # Resample with replacement
    sampled_rets = np.random.choice(trade_returns, size=n_trades, replace=True)
    
    # Simulate equity curve with 20% position size per trade
    # Using compounding formula: Equity_t = Equity_{t-1} * (1 + 0.20 * r)
    growth_factors = 1.0 + 0.20 * sampled_rets
    # Protect against negative equity
    growth_factors = np.maximum(growth_factors, 0.01)
    eq_curve = np.cumprod(growth_factors) * STARTING_CAPITAL
    
    hwm = np.maximum.accumulate(eq_curve)
    dds = (eq_curve - hwm) / hwm * 100.0
    
    sim_final_equities.append(eq_curve[-1])
    sim_max_dds.append(dds.min())

sim_final_equities = np.array(sim_final_equities)
sim_max_dds = np.array(sim_max_dds)

print("\n" + "=" * 90)
print("MONTE CARLO SIMULATION (10,000 RUNS RESAMPLING ALL 207 TRADES)")
print("=" * 90)
print(f"Median Terminal Equity:      Rs {np.median(sim_final_equities):,.2f} ({np.median(sim_final_equities)/STARTING_CAPITAL:.2f}x)")
print(f"5th Percentile (Conservative): Rs {np.percentile(sim_final_equities, 5):,.2f} ({np.percentile(sim_final_equities, 5)/STARTING_CAPITAL:.2f}x)")
print(f"95th Percentile (Aggressive): Rs {np.percentile(sim_final_equities, 95):,.2f} ({np.percentile(sim_final_equities, 95)/STARTING_CAPITAL:.2f}x)")
print(f"Probability of Positive PnL: {(sim_final_equities > STARTING_CAPITAL).mean() * 100.0:.2f}%")
print(f"Probability of 2.0x Capital: {(sim_final_equities >= 2.0 * STARTING_CAPITAL).mean() * 100.0:.2f}%")
print(f"Probability of 3.0x Capital: {(sim_final_equities >= 3.0 * STARTING_CAPITAL).mean() * 100.0:.2f}%")
print(f"Median Max Drawdown:         {np.median(sim_max_dds):.2f}%")
print(f"95th Percentile Max DD (VaR):{np.percentile(sim_max_dds, 5):.2f}%")
print(f"Worst-Case Max Drawdown:     {sim_max_dds.min():.2f}%")
print("=" * 90)

# Save summary to file for embedding
mc_results = {
    'starting_capital': STARTING_CAPITAL,
    'final_equity_5slot': final_equity,
    'max_dd_5slot': max_dd,
    'mult_5slot': total_mult,
    'cagr_5slot': cagr,
    'executed_trades': len(executed_trades),
    'missed_trades': len(missed_trades),
    'mc_median_equity': float(np.median(sim_final_equities)),
    'mc_p5_equity': float(np.percentile(sim_final_equities, 5)),
    'mc_p95_equity': float(np.percentile(sim_final_equities, 95)),
    'mc_prob_profit': float((sim_final_equities > STARTING_CAPITAL).mean() * 100.0),
    'mc_prob_2x': float((sim_final_equities >= 2.0 * STARTING_CAPITAL).mean() * 100.0),
    'mc_prob_3x': float((sim_final_equities >= 3.0 * STARTING_CAPITAL).mean() * 100.0),
    'mc_median_dd': float(np.median(sim_max_dds)),
    'mc_p95_dd': float(np.percentile(sim_max_dds, 5)),
    'mc_worst_dd': float(sim_max_dds.min())
}
import json
with open('new_strategy/simulation_results.json', 'w') as f:
    json.dump(mc_results, f, indent=2)
print("Simulation results saved to new_strategy/simulation_results.json")

