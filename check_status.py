import yfinance as yf
import pytz
from datetime import datetime

def check_last_trade():
    t = yf.Ticker("^BSESN")
    ist = pytz.timezone('Asia/Kolkata')
    
    # Check fast_info
    fi = t.fast_info
    last_trade = fi['last_price']
    # yfinance doesn't easily give the timestamp in fast_info for index
    
    # Check history
    h = t.history(period="1d", interval="1m")
    if not h.empty:
        last_ts = h.index[-1].astimezone(ist)
        now = datetime.now(ist)
        diff = (now - last_ts).total_seconds()
        print(f"Last Candle (IST): {last_ts}")
        print(f"Current Time (IST): {now}")
        print(f"Seconds since last candle: {diff}")
        if diff < 300:
            print("STATUS: MARKET IS LIKELY OPEN")
        else:
            print("STATUS: MARKET IS LIKELY CLOSED")
    else:
        print("No history for today.")

if __name__ == "__main__":
    check_last_trade()
