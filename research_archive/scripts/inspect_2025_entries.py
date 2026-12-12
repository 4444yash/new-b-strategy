import pandas as pd

for sym in ['ARKADE.NS', 'IXIGO.NS', 'PCCL.NS']:
    df = pd.read_csv(f"new_strategy/oos_data_cache/{sym}.csv")
    op_high = df['high'].iloc[0]
    op_date = df['date'].iloc[0][:10]
    print(f"\n{sym}: First Date: {op_date}, Bar 0 High: {op_high:.2f}")
    
    # Check all weeks where close > op_high
    breakouts = []
    for i in range(1, len(df)):
        r = df.iloc[i]
        c = r['close']
        o = r['open']
        h = r['high']
        l = r['low']
        dt = r['date'][:10]
        if c > o and c > op_high:
            body = c - o
            body_above = c - max(o, op_high)
            pct = body_above / body * 100
            loc = (c - l) / (h - l) if (h - l) > 0 else 1
            breakouts.append((i, dt, o, h, l, c, pct, loc))
    
    print(f"Total breakout bars: {len(breakouts)}")
    if len(breakouts) > 0:
        first_b = breakouts[0]
        print(f"First breakout bar: idx {first_b[0]}, date {first_b[1]}, close {first_b[5]:.2f}, body_above {first_b[6]:.1f}%, loc {first_b[7]:.2f}")
