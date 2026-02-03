import requests
import re
import asyncio
import aiohttp

async def verify():
    tickers = ["^BSESN", "RELIANCE.NS", "TCS.NS"]
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
    
    async with aiohttp.ClientSession(headers=headers) as session:
        for ticker in tickers:
            # Try Google Finance
            g_symbol = "INDEXBOM:SENSEX" if ticker == "^BSESN" else f"NSE:{ticker.split('.')[0]}"
            url = f"https://www.google.com/finance/quote/{g_symbol}"
            try:
                async with session.get(url) as r:
                    text = await r.text()
                    # Look for price in various places
                    price = None
                    match = re.search(r'data-last-price="([\d,.]+)"', text)
                    if match: price = match.group(1)
                    else:
                        # Fallback regex for Google Finance
                        match = re.search(r'class="YMlKec fxKbKc">₹?([\d,.]+)<', text)
                        if match: price = match.group(1)
                    
                    print(f"GOOGLE {ticker}: {price}")
            except Exception as e:
                print(f"GOOGLE ERROR {ticker}: {e}")

            # Try Yahoo Chart API
            y_url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1m&range=1d"
            try:
                async with session.get(y_url) as r:
                    data = await r.json()
                    meta = data['chart']['result'][0]['meta']
                    p = meta.get('regularMarketPrice')
                    print(f"YAHOO {ticker}: {p}")
            except Exception as e:
                print(f"YAHOO ERROR {ticker}: {e}")

if __name__ == "__main__":
    asyncio.run(verify())
