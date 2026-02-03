import requests
import re
import yfinance as yf

def get_real_live_sensex():
    # Try multiple sources for the ABSOLUTE LATEST price
    # Source 1: Google Finance (often more live than yf history)
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        r = requests.get("https://www.google.com/finance/quote/SENSEX:INDEXBOM", headers=headers, timeout=5)
        # Look for the price in the meta tags or specific div
        match = re.search(r'data-last-price="([\d,.]+)"', r.text)
        if match:
            return float(match.group(1).replace(',', ''))
    except: pass

    # Source 2: yfinance fast_info
    try:
        t = yf.Ticker("^BSESN")
        return t.fast_info['last_price']
    except: pass
    
    return None

if __name__ == "__main__":
    price = get_real_live_sensex()
    print(f"REAL LIVE SENSEX: {price}")
