import requests

url = "https://www.google.com/finance/quote/SENSEX:INDEXBOM"
headers = {'User-Agent': 'Mozilla/5.0'}
r = requests.get(url, headers=headers)
print(r.text[:2000])
