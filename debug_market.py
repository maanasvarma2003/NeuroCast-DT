import yfinance as yf
import pandas as pd
from datetime import datetime
import pytz
import json

def debug_sync():
    tickers = ["^BSESN", "RELIANCE.NS", "TCS.NS"]
    ist = pytz.timezone('Asia/Kolkata')
    print(f"Current IST: {datetime.now(ist)}")
    
    # Try different fetch methods
    print("\n--- Method 1: yf.download(period='1d') ---")
    data1 = yf.download(tickers, period="1d", interval="1m", prepost=True, progress=False)
    if not data1.empty:
        print(data1.tail(3))
    else:
        print("Empty")

    print("\n--- Method 2: yf.download(period='2d') ---")
    data2 = yf.download(tickers, period="2d", interval="1m", prepost=True, progress=False)
    if not data2.empty:
        print(data2.tail(3))
        # Check dates
        unique_dates = data2.index.tz_convert(ist).date
        print(f"Unique dates in index: {pd.Series(unique_dates).unique()}")
    else:
        print("Empty")

    print("\n--- Method 3: Ticker.history(period='1d') ---")
    for t in tickers:
        tk = yf.Ticker(t)
        h = tk.history(period="1d", interval="1m", prepost=True)
        if not h.empty:
            print(f"{t} last: {h['Close'].iloc[-1]} at {h.index[-1].astimezone(ist)}")
        else:
            print(f"{t} empty")

    # Check 'info' for 'regularMarketPrice'
    print("\n--- Method 4: Ticker.info regularMarketPrice ---")
    for t in tickers:
        tk = yf.Ticker(t)
        try:
            print(f"{t} Price: {tk.info.get('regularMarketPrice')}")
        except:
            print(f"{t} error")

if __name__ == "__main__":
    debug_sync()
