import requests
import json

def check_yahoo_raw():
    url = "https://query1.finance.yahoo.com/v8/finance/chart/^BSESN?interval=1m&range=1d"
    headers = {'User-Agent': 'Mozilla/5.0'}
    r = requests.get(url, headers=headers)
    data = r.json()
    meta = data['chart']['result'][0]['meta']
    print(f"Meta Price: {meta.get('regularMarketPrice')}")
    print(f"Meta Time: {meta.get('regularMarketTime')}")
    
    timestamp = data['chart']['result'][0]['timestamp']
    if timestamp:
        import datetime
        last_t = datetime.datetime.fromtimestamp(timestamp[-1])
        print(f"Last Candle Timestamp: {last_t}")
    else:
        print("No timestamps found.")

if __name__ == "__main__":
    check_yahoo_raw()
