import yfinance as yf
import pandas as pd
from datetime import datetime
import pytz

def check():
    tickers = ["^BSESN", "RELIANCE.NS", "TCS.NS"]
    ist = pytz.timezone('Asia/Kolkata')
    print(f"Current Time (IST): {datetime.now(ist)}")
    
    for t in tickers:
        print(f"\n--- {t} ---")
        ticker = yf.Ticker(t)
        
        # Check current info
        try:
            info = ticker.info
            print(f"Info Price: {info.get('regularMarketPrice')}")
            print(f"Prev Close: {info.get('previousClose')}")
        except:
            print("Could not fetch info")
            
        # Check 1d history
        try:
            hist = ticker.history(period="1d", interval="1m", prepost=True)
            if not hist.empty:
                print(f"Last Hist Price: {hist['Close'].iloc[-1]} at {hist.index[-1].astimezone(ist)}")
                print(f"First Hist Price: {hist['Open'].iloc[0]} at {hist.index[0].astimezone(ist)}")
            else:
                print("1d History empty")
                # Try 2d
                hist2 = ticker.history(period="2d", interval="1m", prepost=True)
                if not hist2.empty:
                    print(f"Last 2d Price: {hist2['Close'].iloc[-1]} at {hist2.index[-1].astimezone(ist)}")
                else:
                    print("2d History empty")
        except Exception as e:
            print(f"Hist Error: {e}")

if __name__ == "__main__":
    check()
