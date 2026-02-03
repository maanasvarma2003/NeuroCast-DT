import requests
import re
import json

def scrape_full_market():
    # Targets
    targets = {
        "SENSEX": "INDEXBOM:SENSEX",
        "RELIANCE": "NSE:RELIANCE",
        "TCS": "NSE:TCS",
        "HDFCBANK": "NSE:HDFCBANK",
        "ICICIBANK": "NSE:ICICIBANK",
        "INFY": "NSE:INFY",
        "BHARTIARTL": "NSE:BHARTIARTL",
        "ITC": "NSE:ITC",
        "SBIN": "NSE:SBIN",
        "LT": "NSE:LT"
    }
    
    headers = {'User-Agent': 'Mozilla/5.0'}
    results = {}
    
    for name, symbol in targets.items():
        try:
            url = f"https://www.google.com/finance/quote/{symbol}"
            r = requests.get(url, headers=headers, timeout=10)
            # Google Finance price regex
            # <div class="YMlqx">80,722.94</div> or similar
            # Or data-last-price
            match = re.search(r'data-last-price="([\d,.]+)"', r.text)
            if match:
                price = float(match.group(1).replace(',', ''))
                # Get the change percent too
                # <div class="Jw7Cyc">0.94%</div>
                change_match = re.search(r'data-price-change-percentage="([\d,.-]+)"', r.text)
                change_pct = float(change_match.group(1)) if change_match else 0.0
                
                # Get absolute change
                abs_match = re.search(r'data-price-change="([\d,.-]+)"', r.text)
                abs_change = float(abs_match.group(1).replace(',', '')) if abs_match else 0.0
                
                results[name] = {
                    "price": price,
                    "change_percent": change_pct,
                    "change": abs_change,
                    "baseline": price - abs_change
                }
                print(f"Scraped {name}: {price} ({change_pct}%)")
            else:
                print(f"Failed to find price for {name}")
        except Exception as e:
            print(f"Error scraping {name}: {e}")
            
    return results

if __name__ == "__main__":
    market_data = scrape_full_market()
    with open("scraped_market.json", "w") as f:
        json.dump(market_data, f, indent=2)
