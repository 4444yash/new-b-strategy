import pandas as pd
import numpy as np
import sys

sys.path.insert(0, 'new_strategy')
from test_profit_capture_models import DATA_MEMORY, simulate_profit_model, get_stats

mb_df = pd.read_csv('new_strategy/mainboard_trades_audit.csv')

triggers = [35.0, 40.0, 45.0, 50.0, 60.0]
caps = [15.0, 18.0, 20.0, 22.0, 25.0, 30.0]

print("=== 2D PARAMETER SENSITIVITY SWEEP (MAINBOARD 57 TRADES) ===")
print(f"{'Trigger':<8} | {'DD Cap':<7} | {'WinRate':<7} | {'AvgWin':<7} | {'AvgLoss':<7} | {'PF':<5} | {'Net PnL':<8} | {'Dev PnL':<8} | {'OOS PnL':<8}")
print("-" * 85)

for tr in triggers:
    for cap in caps:
        t_list = []
        for _, r in mb_df.iterrows():
            res = simulate_profit_model(r['symbol'], r['entry_date'], float(r['entry_price']), float(r['entry_price']) * 0.85, 
                                        model_type='peak_giveback_cap', min_gain=tr, giveback_pct=cap)
            if res:
                res['dataset'] = r['dataset']
                t_list.append(res)
        st = get_stats(t_list)
        tdf = pd.DataFrame(t_list)
        dev_pnl = tdf[tdf['dataset'] == 'Dev (IS)']['pnl_pct'].sum()
        oos_pnl = tdf[tdf['dataset'] == 'OOS']['pnl_pct'].sum()
        wr = st['wr']
        aw = st['avg_w']
        al = st['avg_l']
        pf = st['pf']
        ns = st['net_sum']
        print(f"+{tr:4.0f}%  | {cap:4.0f}%  | {wr:5.1f}%  | +{aw:5.1f}% | -{al:5.1f}% | {pf:4.2f} | {ns:+7.1f}% | {dev_pnl:+7.1f}% | {oos_pnl:+7.1f}%")

