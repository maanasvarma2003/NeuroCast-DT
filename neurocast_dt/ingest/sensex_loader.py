import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

class SensexLoader:
    def __init__(self):
        self.index_ticker = "^BSESN"
        self.constituent_tickers = [
            "ADANIPORTS.NS", "ASIANPAINT.NS", "AXISBANK.NS", "BAJFINANCE.NS",
            "BAJAJFINSV.NS", "BEL.NS", "BHARTIARTL.NS", "EICHERMOT.NS",
            "HCLTECH.NS", "HDFCBANK.NS", "HINDUNILVR.NS", "ICICIBANK.NS",
            "INFY.NS", "ITC.NS", "KOTAKBANK.NS", "LT.NS", "M&M.NS",
            "MARUTI.NS", "NTPC.NS", "POWERGRID.NS", "RELIANCE.NS",
            "SBIN.NS", "SUNPHARMA.NS", "TCS.NS", "TATAMOTORS.NS",
            "TATASTEEL.NS", "TECHM.NS", "TITAN.NS", "TRENT.NS", "ULTRACEMCO.NS"
        ]

    def fetch_index_data(self, period="1y", interval="1d"):
        print(f"Fetching SENSEX index data ({self.index_ticker})...")
        ticker = yf.Ticker(self.index_ticker)
        data = ticker.history(period=period, interval=interval)
        return data

    def fetch_constituent_data(self, period="1y", interval="1d"):
        print(f"Fetching SENSEX constituent data...")
        all_data = {}
        for ticker_symbol in self.constituent_tickers:
            print(f"  Fetching {ticker_symbol}...")
            ticker = yf.Ticker(ticker_symbol)
            data = ticker.history(period=period, interval=interval)
            all_data[ticker_symbol] = data
        return all_data

    def fetch_realtime_quotes(self):
        tickers = " ".join([self.index_ticker] + self.constituent_tickers)
        data = yf.download(tickers, period="1d", interval="1m", progress=False)
        return data

if __name__ == "__main__":
    loader = SensexLoader()
    index_data = loader.fetch_index_data(period="1mo")
    print(f"Index data shape: {index_data.shape}")
    
    # Just fetch one constituent for testing
    test_ticker = yf.Ticker("RELIANCE.NS")
    print(f"Reliance data head:\n{test_ticker.history(period='5d')}")
