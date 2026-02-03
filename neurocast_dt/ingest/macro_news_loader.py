import os
from fredapi import Fred
from newsapi import NewsApiClient
import pandas as pd
from datetime import datetime, timedelta
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch

class MacroNewsLoader:
    def __init__(self, fred_api_key=None, news_api_key=None):
        self.fred = Fred(api_key=fred_api_key) if fred_api_key else None
        self.newsapi = NewsApiClient(api_key=news_api_key) if news_api_key else None
        
        # Initialize FinBERT for sentiment analysis
        print("Loading FinBERT for sentiment analysis...")
        self.tokenizer = AutoTokenizer.from_pretrained("ProsusAI/finbert")
        self.model = AutoModelForSequenceClassification.from_pretrained("ProsusAI/finbert")

    def fetch_fred_data(self, series_id='FEDFUNDS', start_date=None, end_date=None):
        """
        Common series: 
        - 'FEDFUNDS': Federal Funds Effective Rate
        - 'T10Y2Y': 10-Year Treasury Constant Maturity Minus 2-Year Treasury Constant Maturity
        - 'VIXCLS': CBOE Volatility Index (VIX)
        """
        if not self.fred:
            print("FRED API key not provided.")
            return None
        
        print(f"Fetching FRED series: {series_id}...")
        data = self.fred.get_series(series_id, observation_start=start_date, observation_end=end_date)
        return data

    def fetch_market_news(self, query='SENSEX', language='en'):
        if not self.newsapi:
            print("NewsAPI key not provided.")
            return None
        
        print(f"Fetching news for: {query}...")
        # Get news from the last 30 days
        from_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        
        news = self.newsapi.get_everything(q=query,
                                          from_param=from_date,
                                          language=language,
                                          sort_by='relevancy')
        return news['articles']

    def get_market_sentiment(self, query='SENSEX'):
        articles = self.fetch_market_news(query=query)
        if not articles:
            return 0.0 # Neutral if no news
        
        sentiments = []
        for article in articles:
            text = article.get('title', '') + " " + article.get('description', '')
            if not text.strip():
                continue
                
            inputs = self.tokenizer(text, return_tensors="pt", truncation=True, padding=True, max_length=512)
            outputs = self.model(**inputs)
            probs = torch.nn.functional.softmax(outputs.logits, dim=-1)
            # FinBERT labels: 0: positive, 1: negative, 2: neutral
            sentiment_score = probs[0][0].item() - probs[0][1].item()
            sentiments.append(sentiment_score)
            
        return sum(sentiments) / len(sentiments) if sentiments else 0.0

    def get_vix_data(self):
        # We can also get VIX from yfinance
        import yfinance as yf
        vix = yf.Ticker("^VIX")
        return vix.history(period="1y")

if __name__ == "__main__":
    # Example usage (requires API keys)
    loader = MacroNewsLoader()
    # vix = loader.get_vix_data()
    # print(f"VIX data shape: {vix.shape}")
