import yfinance as yf

symbols = [
    "CGRAPHICS.NS", "SAHAJSOLAR.NS", "SARTELE.NS", "MACHCON.BO", "544244.BO",
    "ADITYAULTRA.NS", "DECCANTRAN.NS"
]

for s in symbols:
    try:
        t = yf.Ticker(s)
        df = t.history(start="2024-01-01", interval="1wk")
        if len(df) > 0:
            print(f"{s}: OK ({len(df)} bars, first: {df.index[0]})")
        else:
            print(f"{s}: 0 bars")
    except Exception as e:
        print(f"{s}: Error {e}")
