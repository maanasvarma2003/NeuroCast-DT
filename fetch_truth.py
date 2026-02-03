import yfinance as yf
import pandas as pd
from datetime import datetime
import pytz
import json

def fetch_final_closing_truth():
    tickers = [
        "^BSESN", "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS",
        "BHARTIARTL.NS", "ITC.NS", "SBIN.NS", "LT.NS", "HINDUNILVR.NS",
        "KOTAKBANK.NS", "AXISBANK.NS", "ASIANPAINT.NS", "M&M.NS", "MARUTI.NS",
        "SUNPHARMA.NS", "TITAN.NS", "ULTRACEMCO.NS", "TATASTEEL.NS", "BAJFINANCE.NS",
        "BAJAJFINSV.NS", "POWERGRID.NS", "NTPC.NS", "HCLTECH.NS", "ADANIENT.NS",
        "TECHM.NS", "ADANIPORTS.NS", "TRENT.NS", "BEL.NS", "JSWSTEEL.NS"
    ]
    
    ist = pytz.timezone('Asia/Kolkata')
    now = datetime.now(ist)
    print(f"Current System Time (IST): {now}")
    
    # Fetch 1d data with 1m interval to get the actual last trade of the session
    data = yf.download(tickers, period="1d", interval="1m", group_by='ticker', progress=False, prepost=True)
    
    truth_anchors = {}
    
    for t in tickers:
        try:
            ticker_df = data[t].dropna(subset=['Close']) if isinstance(data.columns, pd.MultiIndex) else data.dropna(subset=['Close'])
            if not ticker_df.empty:
                last_row = ticker_df.iloc[-1]
                # Previous Close Calculation (yfinance history usually starts from Open of current day if period=1d)
                # To get the real % change, we need the close of the PREVIOUS trading session (Fri/Sat)
                # Let's fetch 5d to be safe
                hist_5d = yf.Ticker(t).history(period="5d")
                if len(hist_5d) > 1:
                    prev_close = hist_5d['Close'].iloc[-2]
                else:
                    prev_close = float(ticker_df.iloc[0]['Open']) # Fallback
                
                curr_price = float(last_row['Close'])
                change = curr_price - prev_close
                change_pct = (change / prev_close) * 100
                
                truth_anchors[t] = {
                    "price": round(curr_price, 2),
                    "baseline": round(prev_close, 2),
                    "change": round(change, 2),
                    "change_percent": round(change_pct, 3),
                    "timestamp": ticker_df.index[-1].astimezone(ist).isoformat()
                }
            else:
                # Emergency fallback if no data for today
                truth_anchors[t] = {"price": None, "baseline": None}
        except Exception as e:
            print(f"Error for {t}: {e}")
            
    print("\n--- FINAL CLOSING TRUTH ---")
    print(json.dumps(truth_anchors, indent=2))
    
    with open("closing_truth.json", "w") as f:
        json.dump(truth_anchors, f, indent=2)

if __name__ == "__main__":
    fetch_final_closing_truth()
