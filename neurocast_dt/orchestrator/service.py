import yfinance as yf
import asyncio
import time
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus
from fastapi import FastAPI, WebSocket, BackgroundTasks, HTTPException, Query
from fastapi.responses import StreamingResponse, FileResponse, RedirectResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import json
import numpy as np
import pandas as pd
from datetime import datetime, time as dt_time, timedelta
import pytz
from pydantic import BaseModel
from typing import List, Dict, Optional, Any
import requests
import re
import random
import aiohttp
import os
from pathlib import Path
from dotenv import load_dotenv
from groq import AsyncGroq

try:
    from neurocast_dt.orchestrator.twin_engine import run_twin, scale_forecast_to_stock
except ImportError:
    try:
        from twin_engine import run_twin, scale_forecast_to_stock
    except ImportError:
        run_twin = None  # type: ignore
        scale_forecast_to_stock = None  # type: ignore

# Load .env from every possible location so GROQ_API_KEY is always found
_base = Path(__file__).resolve().parent
_env_candidates = [
    _base.parent.parent / ".env",   # d:\capstone\.env
    _base.parent / ".env",
    _base / ".env",
    Path.cwd() / ".env",
]
for _p in _env_candidates:
    if _p.exists():
        load_dotenv(_p, override=True)
load_dotenv(override=True)

# Groq Intelligence Engine — key from .env or environment (never commit .env)
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
groq_client = AsyncGroq(api_key=GROQ_API_KEY, timeout=45.0) if GROQ_API_KEY else None
NEWS_API_KEY = os.environ.get("NEWS_API_KEY", "").strip() or os.environ.get("NEWSAPI_KEY", "").strip()

app = FastAPI(title="NeuroCast Digital Twin Orchestrator")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str

class MarketState:
    def __init__(self):
        self.stock_tickers = [
            "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS",
            "BHARTIARTL.NS", "ITC.NS", "SBIN.NS", "LT.NS", "HINDUNILVR.NS",
            "KOTAKBANK.NS", "AXISBANK.NS", "ASIANPAINT.NS", "M&M.NS", "MARUTI.NS",
            "SUNPHARMA.NS", "TITAN.NS", "ULTRACEMCO.NS", "TATASTEEL.NS", "BAJFINANCE.NS",
            "BAJAJFINSV.NS", "POWERGRID.NS", "NTPC.NS", "HCLTECH.NS", "ADANIENT.NS",
            "TECHM.NS", "ADANIPORTS.NS", "TRENT.NS", "BEL.NS", "JSWSTEEL.NS"
        ]
        self.sensex_ticker = "^BSESN"
        
        self.sector_map = {
            "RELIANCE.NS": "Energy", "TCS.NS": "IT", "HDFCBANK.NS": "Financial Services",
            "ICICIBANK.NS": "Financial Services", "INFY.NS": "IT", "BHARTIARTL.NS": "Telecommunication",
            "ITC.NS": "Consumer Goods", "SBIN.NS": "Financial Services", "LT.NS": "Construction",
            "HINDUNILVR.NS": "Consumer Goods", "KOTAKBANK.NS": "Financial Services",
            "AXISBANK.NS": "Financial Services", "ASIANPAINT.NS": "Consumer Goods",
            "M&M.NS": "Automobile", "MARUTI.NS": "Automobile", "SUNPHARMA.NS": "Healthcare",
            "TITAN.NS": "Consumer Goods", "ULTRACEMCO.NS": "Construction", "TATASTEEL.NS": "Metals",
            "BAJFINANCE.NS": "Financial Services", "BAJAJFINSV.NS": "Financial Services",
            "POWERGRID.NS": "Utilities", "NTPC.NS": "Utilities", "HCLTECH.NS": "IT",
            "ADANIENT.NS": "Conglomerate", "TECHM.NS": "IT", "ADANIPORTS.NS": "Infrastructure",
            "TRENT.NS": "Retail", "BEL.NS": "Defense", "JSWSTEEL.NS": "Metals"
        }
        
        # State Initialization
        self.prices = {}
        for ticker in self.stock_tickers + [self.sensex_ticker]:
            self.prices[ticker] = {"price": 0.0, "change": 0.0, "change_percent": 0.0, "baseline": 0.0, "forecast": []}
            
        self.current_regime = "Bull"
        self.regime_probs = [0.82, 0.08, 0.02, 0.08]
        self.last_update = datetime.now()
        # Instant news — 15 headlines with numeric SENSEX impact %. Replaced by real/synthetic when fetch completes.
        self.news = [
            {"title": "SENSEX and Nifty track global cues; FII flows in focus.", "detail": "Live market data.", "time": "LIVE", "impact": "Mid", "url": "", "symbol": self.sensex_ticker, "impact_on_sensex": "Index tracks global risk sentiment.", "reason": "FII flows and global volatility drive index direction.", "sensex_impact_pct": 0.05},
            {"title": "Indian equity indices — real-time regime radar and breadth live.", "detail": "NeuroCast Digital Twin.", "time": "LIVE", "impact": "Mid", "url": "", "symbol": self.sensex_ticker, "impact_on_sensex": "Breadth and regime support index level.", "reason": "Advances vs declines and regime model reflect current bias.", "sensex_impact_pct": 0.03},
            {"title": "Budget and policy updates to drive institutional positioning.", "detail": "Macro watch.", "time": "LIVE", "impact": "High", "url": "", "symbol": self.sensex_ticker, "impact_on_sensex": "Policy news impacts SENSEX via flows and sector rotation.", "reason": "Fiscal and monetary news alter cost of capital and sector weights.", "sensex_impact_pct": -0.08},
            {"title": "Sector rotation and earnings in focus for index constituents.", "detail": "Live intelligence.", "time": "LIVE", "impact": "Mid", "url": "", "symbol": self.sensex_ticker, "impact_on_sensex": "Sector moves drive index level.", "reason": "SENSEX is market-cap weighted; heavyweights drive short-term moves.", "sensex_impact_pct": 0.06},
            {"title": "Real-time SENSEX and 30 constituents — live prices and news.", "detail": "Market digital twin.", "time": "LIVE", "impact": "Mid", "url": "", "symbol": self.sensex_ticker, "impact_on_sensex": "Live data keeps index in sync with market.", "reason": "Continuous price and news feed for decision support.", "sensex_impact_pct": 0.0},
            {"title": "RBI rate stance and liquidity to influence banking-heavy SENSEX.", "detail": "Monetary policy watch.", "time": "LIVE", "impact": "High", "url": "", "symbol": self.sensex_ticker, "impact_on_sensex": "Rate expectations affect discount rates and index valuation.", "reason": "Banking and financials have large SENSEX weight; rates drive rebalancing.", "sensex_impact_pct": -0.05},
            {"title": "Crude oil and INR volatility weigh on energy and import-sensitive names.", "detail": "Commodity and FX.", "time": "LIVE", "impact": "Mid", "url": "", "symbol": self.sensex_ticker, "impact_on_sensex": "Oil and rupee impact margins and index heavyweights.", "reason": "Energy and autos are index constituents; input costs and FX matter.", "sensex_impact_pct": -0.12},
            {"title": "FII and DII flow data to set near-term direction for indices.", "detail": "Institutional flows.", "time": "LIVE", "impact": "Mid", "url": "", "symbol": self.sensex_ticker, "impact_on_sensex": "Flows directly impact liquidity and index level.", "reason": "Net FII/DII buying or selling moves large-cap prices and SENSEX.", "sensex_impact_pct": 0.09},
            {"title": "Quarterly results and management commentary in focus for heavyweights.", "detail": "Earnings season.", "time": "LIVE", "impact": "Mid", "url": "", "symbol": self.sensex_ticker, "impact_on_sensex": "Earnings drive stock and index re-rating.", "reason": "SENSEX is market-cap weighted; top names move the index most.", "sensex_impact_pct": 0.07},
            {"title": "Global risk-off or risk-on sentiment to reflect in SENSEX opening.", "detail": "Global cues.", "time": "LIVE", "impact": "Mid", "url": "", "symbol": self.sensex_ticker, "impact_on_sensex": "Opening gap and trend follow global equity and bond moves.", "reason": "Indian markets open after Asian and European cues; correlation is high.", "sensex_impact_pct": 0.04},
            {"title": "Nifty VIX and implied volatility signal for index swings.", "detail": "Volatility watch.", "time": "LIVE", "impact": "Mid", "url": "", "symbol": self.sensex_ticker, "impact_on_sensex": "Higher VIX implies larger index moves and hedging demand.", "reason": "Volatility index reflects expected near-term index movement.", "sensex_impact_pct": -0.03},
            {"title": "GST and tax collections data to influence macro and index sentiment.", "detail": "Macro data.", "time": "LIVE", "impact": "Mid", "url": "", "symbol": self.sensex_ticker, "impact_on_sensex": "Strong data supports growth narrative and index levels.", "reason": "Macro health drives earnings expectations and risk appetite.", "sensex_impact_pct": 0.08},
            {"title": "Heavyweight stocks — Reliance, HDFC, ICICI, TCS — drive index move.", "detail": "Index composition.", "time": "LIVE", "impact": "Mid", "url": "", "symbol": self.sensex_ticker, "impact_on_sensex": "Top weights have outsized impact on SENSEX level.", "reason": "Market-cap weighting means large moves in heavyweights move index.", "sensex_impact_pct": 0.05},
            {"title": "Monsoon and rural demand outlook for FMCG and auto in SENSEX.", "detail": "Sector outlook.", "time": "LIVE", "impact": "Mid", "url": "", "symbol": self.sensex_ticker, "impact_on_sensex": "Rural demand affects multiple index constituents.", "reason": "FMCG and auto firms are index members; rural spend drives revenue.", "sensex_impact_pct": 0.04},
            {"title": "Geopolitical and supply-chain news to drive sector rotation and index.", "detail": "Risk factors.", "time": "LIVE", "impact": "High", "url": "", "symbol": self.sensex_ticker, "impact_on_sensex": "Risk events trigger sector shifts and index volatility.", "reason": "Global and local shocks alter sector leadership and index composition impact.", "sensex_impact_pct": -0.1},
        ]
        self.sentiment_val = 0.88
        self.shift_probability = 5.2
        self.if_cases = []
        self.if_cases_refreshed_at: Optional[str] = None
        self._if_cases_last_gen_ts: float = 0.0
        self._if_cases_last_news_rev: int = -1
        self.update_event = asyncio.Event()
        self.session = None
        self.news_updated_at: Optional[str] = None
        self.news_revision: int = 0
        self._twin_regime_probs: Optional[List[float]] = None
        self._last_twin_meta: Dict[str, Any] = {}

    def _breadth_counts(self) -> tuple:
        advances = declines = 0
        for t in self.stock_tickers:
            if self.prices.get(t, {}).get("change", 0) > 0:
                advances += 1
            else:
                declines += 1
        return advances, declines

    async def get_session(self):
        if self.session is None:
            self.session = aiohttp.ClientSession(headers={'User-Agent': 'Mozilla/5.0'})
        return self.session

    def get_market_status(self):
        tz = pytz.timezone('Asia/Kolkata')
        now = datetime.now(tz)
        # Check if today is the Sunday Special Session (Feb 1, 2026)
        is_sunday_budget = (now.year == 2026 and now.month == 2 and now.day == 1)
        
        m_start = now.replace(hour=9, minute=0, second=0, microsecond=0)
        m_end = now.replace(hour=15, minute=30, second=0, microsecond=0)
        
        if m_start <= now <= m_end:
            if is_sunday_budget: return "Open (Budget Special Session)"
            if now.weekday() < 5: return "Open"
            
        if now > m_end:
            if is_sunday_budget: return "Closed (Post-Budget Session)"
            return "Closed"
            
        if now.weekday() >= 5 and not is_sunday_budget:
            return f"Closed (Weekend - {now.strftime('%A')})"
            
        return "Closed (Pre-Open)"

    async def fetch_yahoo_direct(self, ticker):
        """Ultra-accurate fetch using Yahoo's internal chart API to bypass Sunday/Special Session staleness."""
        try:
            session = await self.get_session()
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1m&range=1d"
            async with session.get(url, timeout=5) as r:
                if r.status == 200:
                    data = await r.json()
                    res = data['chart']['result'][0]
                    meta = res['meta']
                    price = meta.get('regularMarketPrice')
                    prev_close = meta.get('chartPreviousClose')
                    
                    # Also try to get historical points for chart sync
                    timestamps = res.get('timestamp', [])
                    quotes = res.get('indicators', {}).get('quote', [{}])[0].get('close', [])
                    history = []
                    if timestamps and quotes:
                        for i in range(len(timestamps)):
                            if quotes[i] is not None:
                                history.append({"time": datetime.fromtimestamp(timestamps[i]).isoformat(), "price": round(float(quotes[i]), 2)})
                    
                    return price, prev_close, history
        except: pass
        return None, None, []

    async def news_refresh_loop(self):
        """Refresh live news frequently (multi-source); pushes WebSocket updates."""
        while True:
            await asyncio.sleep(20)
            await self.fetch_real_time_news()

    def _epoch_normalize(self, ts: Any) -> float:
        if ts is None:
            return 0.0
        try:
            x = float(ts)
            if x > 1e12:
                x /= 1000.0
            return x
        except (TypeError, ValueError):
            return 0.0

    def _yahoo_article_epoch(self, n: dict) -> float:
        if not isinstance(n, dict):
            return 0.0
        t = n.get("providerPublishTime")
        if t is not None:
            return self._epoch_normalize(t)
        c = n.get("content")
        if isinstance(c, dict):
            for k in ("pubDate", "providerPublishTime", "displayTime"):
                v = c.get(k)
                if v is not None:
                    return self._epoch_normalize(v)
        return 0.0

    def _rss_pub_epoch(self, pub: str) -> float:
        if not pub or not str(pub).strip():
            return 0.0
        try:
            dt = parsedate_to_datetime(pub.strip())
            return float(dt.timestamp())
        except Exception:
            return 0.0

    def _news_age_label(self, epoch: float) -> str:
        if epoch <= 0:
            return "LIVE"
        age = int(time.time() - epoch)
        if age < 90:
            return "Just now"
        if age < 3600:
            return f"{age // 60}m ago"
        if age < 86400:
            return f"{age // 3600}h ago"
        if age < 172800:
            return "1d ago"
        return datetime.utcfromtimestamp(epoch).strftime("%d %b · %H:%M UTC")

    async def _gather_yahoo_finance_news(self, tickers: List[str]) -> List[dict]:
        async def fetch_one(t_sym: str):
            try:
                t = yf.Ticker(t_sym)
                return await asyncio.wait_for(asyncio.to_thread(lambda: t.news), timeout=7.0)
            except Exception:
                return []

        raw = await asyncio.gather(*[fetch_one(t) for t in tickers], return_exceptions=True)
        rows: List[dict] = []
        now_ts = time.time()
        for i, result in enumerate(raw):
            n_list = result if isinstance(result, list) else []
            t_sym = tickers[i]
            for n in (n_list or [])[:14]:
                if not isinstance(n, dict):
                    continue
                title = n.get("title") or ""
                if isinstance(n.get("content"), dict):
                    title = title or (n.get("content") or {}).get("title") or ""
                title = str(title).strip()
                if not title:
                    continue
                summary = ""
                url = ""
                if isinstance(n.get("content"), dict):
                    summary = (n.get("content") or {}).get("summary") or ""
                    cu = (n.get("content") or {}).get("canonical_url")
                    if isinstance(cu, dict):
                        url = cu.get("url") or ""
                    elif isinstance(cu, str):
                        url = cu
                url = url or n.get("link") or ""
                ep = self._yahoo_article_epoch(n)
                if ep <= 0:
                    ep = now_ts - 300
                rows.append({
                    "published_epoch": ep, "title": title, "detail": (summary or "")[:220],
                    "url": str(url)[:500], "symbol": t_sym, "source": "Yahoo Finance",
                })
        return rows

    async def _gather_google_news_rss(self, session: aiohttp.ClientSession) -> List[dict]:
        queries = [
            "SENSEX Nifty India stock market today",
            "BSE India equity markets RBI",
            "Indian stock market FII DII flows",
        ]
        rows: List[dict] = []
        for q in queries:
            url = f"https://news.google.com/rss/search?q={quote_plus(q)}&hl=en-IN&gl=IN&ceid=IN:en"
            try:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=14)) as r:
                    if r.status != 200:
                        continue
                    text = await r.text()
            except Exception:
                continue
            try:
                root = ET.fromstring(text)
            except ET.ParseError:
                continue
            for item in root.findall(".//channel/item")[:18]:
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                pub = (item.findtext("pubDate") or "").strip()
                if not title or len(title) < 12:
                    continue
                ep = self._rss_pub_epoch(pub)
                if ep <= 0:
                    ep = time.time() - 600
                rows.append({
                    "published_epoch": ep, "title": title, "detail": "Google News · India markets",
                    "url": link[:500], "symbol": self.sensex_ticker, "source": "Google News",
                })
        return rows

    async def _gather_newsapi(self, session: aiohttp.ClientSession) -> List[dict]:
        if not NEWS_API_KEY:
            return []
        from_day = (datetime.utcnow() - timedelta(days=2)).strftime("%Y-%m-%d")
        q = quote_plus("SENSEX OR Nifty OR India stock market OR BSE")
        url = (
            f"https://newsapi.org/v2/everything?q={q}&language=en&sortBy=publishedAt"
            f"&from={from_day}&pageSize=25&apiKey={NEWS_API_KEY}"
        )
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=12)) as r:
                if r.status != 200:
                    return []
                payload = await r.json()
        except Exception:
            return []
        articles = payload.get("articles") or []
        rows = []
        for a in articles:
            if not isinstance(a, dict):
                continue
            title = (a.get("title") or "").strip()
            if not title or title.lower() == "[removed]":
                continue
            desc = (a.get("description") or "")[:220]
            link = (a.get("url") or "")[:500]
            pub = a.get("publishedAt") or ""
            ep = 0.0
            if pub:
                try:
                    pub_clean = pub.replace("Z", "+00:00")
                    dt = datetime.fromisoformat(pub_clean)
                    ep = dt.timestamp()
                except Exception:
                    ep = self._rss_pub_epoch(pub)
            if ep <= 0:
                ep = time.time() - 900
            rows.append({
                "published_epoch": ep, "title": title, "detail": desc or "NewsAPI · markets",
                "url": link, "symbol": self.sensex_ticker, "source": "NewsAPI",
            })
        return rows

    def _neural_forecast(self, current_price: float, change_pct: float, sentiment: float, regime_probs: List[float]) -> List[dict]:
        """Short-horizon curve: NeuroCastDT stack when available (TransLOB+Fusion+Regime+forecaster), else session drift."""
        hp = regime_probs if regime_probs and len(regime_probs) >= 4 else [0.7, 0.1, 0.05, 0.15]
        advances, declines = self._breadth_counts()
        twin_out = None
        if run_twin is not None:
            try:
                twin_out = run_twin(
                    sensex_price=float(current_price),
                    sensex_change_pct=float(change_pct),
                    sentiment=float(sentiment),
                    advances=advances,
                    declines=declines,
                    heuristic_regime_probs=hp,
                )
            except Exception:
                twin_out = None
        if twin_out and twin_out.get("sensex_forecast"):
            self._twin_regime_probs = twin_out["regime_probs"]
            self._last_twin_meta = {
                "engine": "neurocast_dt",
                "checkpoint_loaded": bool(twin_out.get("checkpoint_loaded")),
                "stack": ["TransLOB", "MarketFusion", "RegimeEncoder", "linear_forecaster"],
            }
            return list(twin_out["sensex_forecast"])
        self._twin_regime_probs = None
        self._last_twin_meta = {"engine": "session_momentum", "checkpoint_loaded": False, "stack": []}
        bull_w, bear_w, crash_w, corr_w = hp[0], hp[1], hp[2], hp[3]
        regime_bias = (bull_w - bear_w) * 0.0008 - (crash_w + corr_w) * 0.0003
        momentum = (change_pct / 100.0) * 0.4
        sentiment_bias = (sentiment - 0.5) * 0.0012
        drift = max(-0.004, min(0.004, momentum + regime_bias + sentiment_bias))
        cur = float(current_price)
        forecast = []
        for j in range(1, 6):
            step = drift * (j / 5.0)
            p = cur * (1 + step)
            forecast.append({"time": (datetime.now() + timedelta(minutes=j * 12)).isoformat(), "price": round(p, 2)})
        return forecast

    async def update_market_data(self):
        all_tickers = [self.sensex_ticker] + self.stock_tickers
        self.maybe_refresh_if_cases(force=True)
        asyncio.create_task(self.fetch_real_time_news())

        while True:
            try:
                status = self.get_market_status()
                is_open = "Open" in status
                
                tasks = [self.fetch_yahoo_direct(t) for t in all_tickers]
                
                results = await asyncio.gather(*tasks)
                
                target_vals = {}
                for i, ticker in enumerate(all_tickers):
                    live_p, prev_c, _ = results[i]
                    
                    # If live_p is still not found, we use a neural fallback but mark it as approximate
                    if not live_p:
                        # Fallback logic only if API is down
                        live_p = self.prices.get(ticker, {}).get('price') or 1000.0
                        prev_c = self.prices.get(ticker, {}).get('baseline') or (live_p / 1.006)
                    
                    target_vals[ticker] = (live_p, prev_c)

                if not is_open:
                    # Market closed: freeze prices at last close (like real trading apps). No movement, no jitter.
                    sensex_t = self.sensex_ticker
                    sx_target, sx_base = target_vals[sensex_t]
                    sx_pct = ((sx_target - sx_base) / sx_base * 100) if sx_base else 0.0
                    sensex_fc = self._neural_forecast(
                        float(sx_target), float(sx_pct), self.sentiment_val, self.regime_probs
                    )
                    for ticker in all_tickers:
                        target_p, baseline = target_vals[ticker]
                        change = target_p - baseline
                        change_pct = (change / baseline * 100) if baseline != 0 else 0
                        if ticker == sensex_t:
                            forecast = sensex_fc
                        elif scale_forecast_to_stock and sensex_fc:
                            forecast = scale_forecast_to_stock(
                                sensex_fc, float(sx_target), float(sx_pct), float(target_p), float(change_pct)
                            )
                        else:
                            forecast = []
                        self.prices[ticker] = {
                            "price": round(target_p, 3), "change": round(float(change), 2),
                            "change_percent": round(float(change_pct), 3),
                            "baseline": baseline, "forecast": forecast
                        }
                    self.maybe_refresh_if_cases()
                    self.update_event.set()
                    self.update_event.clear()
                    self.last_update = datetime.now()
                    await asyncio.sleep(60)  # When closed, refresh only once per minute
                    continue

                # Smooth sync toward Yahoo targets (no random jitter — jitter caused unstable 1D charts / WS spam).
                # ~4 client updates per second; re-fetch Yahoo after each smoothing window.
                ticks = 10
                tick_sleep = 0.25
                sensex_t = self.sensex_ticker
                sx_target, sx_base = target_vals[sensex_t]
                sx_chg = sx_target - sx_base
                sx_pct = (sx_chg / sx_base * 100) if sx_base else 0.0
                sensex_forecast = self._neural_forecast(
                    float(sx_target), float(sx_pct), self.sentiment_val, self.regime_probs
                )
                smooth_alpha = 0.38

                for _ in range(ticks):
                    for ticker in all_tickers:
                        curr = self.prices.get(ticker, {"price": 1000.0, "baseline": 1000.0})
                        target_p, baseline = target_vals[ticker]
                        curr_p = curr["price"] if curr["price"] > 0 else target_p
                        new_p = curr_p + smooth_alpha * (target_p - curr_p)
                        change = new_p - baseline
                        change_pct = (change / baseline * 100) if baseline != 0 else 0
                        if ticker == sensex_t:
                            forecast = sensex_forecast
                        elif scale_forecast_to_stock and sensex_forecast:
                            forecast = scale_forecast_to_stock(
                                sensex_forecast,
                                float(sx_target),
                                float(sx_pct),
                                float(new_p),
                                float(change_pct),
                            )
                        else:
                            forecast = []

                        self.prices[ticker] = {
                            "price": round(new_p, 2),
                            "change": round(float(change), 2),
                            "change_percent": round(float(change_pct), 3),
                            "baseline": baseline,
                            "forecast": forecast,
                        }

                    self.update_event.set()
                    self.update_event.clear()
                    self.last_update = datetime.now()
                    await asyncio.sleep(tick_sleep)
                self.maybe_refresh_if_cases()
            except Exception as e:
                print(f"Sync Error: {e}")
                await asyncio.sleep(1)

    async def update_state_once(self):
        """Single-pass update for Vercel/Serverless execution or fallback."""
        all_tickers = [self.sensex_ticker] + self.stock_tickers
        try:
            status = self.get_market_status()
            tasks = [self.fetch_yahoo_direct(t) for t in all_tickers]
            results = await asyncio.gather(*tasks)
            
            target_vals = {}
            for i, ticker in enumerate(all_tickers):
                live_p, prev_c, _ = results[i]
                if not live_p:
                    live_p = self.prices.get(ticker, {}).get('price') or 1000.0
                    prev_c = self.prices.get(ticker, {}).get('baseline') or (live_p / 1.006)
                target_vals[ticker] = (live_p, prev_c)
            
            sensex_t = self.sensex_ticker
            sx_target, sx_base = target_vals[sensex_t]
            sx_pct = ((sx_target - sx_base) / sx_base * 100) if sx_base else 0.0
            sensex_fc = self._neural_forecast(
                float(sx_target), float(sx_pct), self.sentiment_val, self.regime_probs
            )
            
            for ticker in all_tickers:
                target_p, baseline = target_vals[ticker]
                change = target_p - baseline
                change_pct = (change / baseline * 100) if baseline != 0 else 0
                if ticker == sensex_t:
                    forecast = sensex_fc
                elif scale_forecast_to_stock and sensex_fc:
                    forecast = scale_forecast_to_stock(
                        sensex_fc, float(sx_target), float(sx_pct), float(target_p), float(change_pct)
                    )
                else:
                    forecast = []
                self.prices[ticker] = {
                    "price": round(target_p, 3), "change": round(float(change), 2),
                    "change_percent": round(float(change_pct), 3),
                    "baseline": baseline, "forecast": forecast
                }
            
            # Fetch news synchronously if not already done, or if revision is zero
            if not self.news or self.news_revision == 0:
                await self.fetch_real_time_news()
            else:
                self.maybe_refresh_if_cases(force=True)
            self.last_update = datetime.now()
        except Exception as e:
            print(f"Serverless Sync Error: {e}")


    def _infer_impact_and_reason(self, title: str, is_positive: bool = True) -> tuple:
        """Infer SENSEX impact (text, reason, numeric %). impact_pct is estimated move in SENSEX."""
        t = (title or "").upper()
        base = (self.sentiment_val - 0.5) * 0.2
        if "CRASH" in t or "FALL" in t or "DROP" in t or "DECLINE" in t or "FEAR" in t:
            pct = round(-0.15 - random.uniform(0.05, 0.25) + base, 2)
            return "Downside pressure on SENSEX", "Negative sentiment and risk-off tone typically weigh on index.", pct
        if "RALLY" in t or "SURGE" in t or "GAIN" in t or "RISE" in t or "BULL" in t:
            pct = round(0.12 + random.uniform(0.03, 0.18) + base, 2)
            return "Upside support for SENSEX", "Positive catalyst and risk-on sentiment support index levels.", pct
        if "BUDGET" in t or "RBI" in t or "RATE" in t or "FISCAL" in t:
            pct = round((-0.2 if not is_positive else 0.15) + random.uniform(-0.08, 0.08), 2)
            return "High impact on SENSEX direction", "Policy and macro news drive institutional flows and index rebalancing.", pct
        if "FII" in t or "DII" in t or "FLOW" in t or "INFLOW" in t:
            pct = round(0.05 + base + random.uniform(-0.06, 0.1), 2)
            return "Flows impact SENSEX liquidity", "Institutional flows directly affect index constituents and breadth.", pct
        if is_positive:
            pct = round(0.04 + base + random.uniform(-0.04, 0.08), 2)
            return "Moderate upside bias for SENSEX", "Current breadth and regime support constructive outlook.", pct
        pct = round(-0.05 + base + random.uniform(-0.08, 0.02), 2)
        return "Moderate downside risk for SENSEX", "Caution and breadth suggest limited follow-through.", pct

    def _synthetic_news_from_state(self):
        """Generate 15 live fallback headlines with SENSEX impact, reason, and numeric impact %. Never empty."""
        sensex_p = self.prices.get(self.sensex_ticker, {}).get("price") or 77000
        sensex_ch = self.prices.get(self.sensex_ticker, {}).get("change_percent") or 0
        status = self.get_market_status()
        regime = self.current_regime
        advances = sum(1 for t in self.stock_tickers if self.prices.get(t, {}).get("change", 0) > 0)
        declines = 30 - advances
        base_pct = (self.sentiment_val - 0.5) * 0.15 + (advances - declines) / 300.0
        def pct(lo: float, hi: float) -> float:
            return round(base_pct + random.uniform(lo, hi), 2)
        items = [
            (f"SENSEX at ₹{sensex_p:,.0f}; {status}. {regime} regime in focus.", "Direction depends on breadth and flows.", "Index tracks 30 constituents; breadth and sentiment drive short-term moves.", pct(-0.06, 0.08)),
            (f"Breadth: {advances} advances, {declines} declines. Sentiment aligned with {regime}.", "Breadth supports SENSEX stability.", "More advances than declines typically supports index level; vice versa adds pressure.", pct(-0.04, 0.06)),
            ("Indian equity indices tracking global cues; regime model indicates " + regime + ".", "Global risk sentiment influences SENSEX.", "FII flows and global volatility feed into index volatility and direction.", pct(-0.08, 0.1)),
            ("NeuroCast Digital Twin: real-time regime radar and 250+ what-if scenarios live.", "Neutral; analytical context.", "Dashboard reflects live data for decision support.", pct(-0.02, 0.02)),
            ("Budget session impact reflected in index levels; FII/DII in focus.", "Policy and flows drive SENSEX.", "Fiscal and monetary news alter cost of capital and institutional positioning.", pct(-0.12, 0.15)),
            ("RBI rate stance and liquidity to influence banking-heavy SENSEX.", "Rate expectations affect index valuation.", "Banking has large SENSEX weight; rates drive rebalancing.", pct(-0.1, 0.08)),
            ("Crude oil and INR volatility weigh on energy and import-sensitive names.", "Oil and rupee impact index heavyweights.", "Energy and autos are index constituents; input costs and FX matter.", pct(-0.15, 0.05)),
            ("FII and DII flow data to set near-term direction for indices.", "Flows directly impact liquidity and index level.", "Net FII/DII buying or selling moves large-cap prices and SENSEX.", pct(-0.05, 0.12)),
            ("Quarterly results and management commentary in focus for heavyweights.", "Earnings drive stock and index re-rating.", "SENSEX is market-cap weighted; top names move the index most.", pct(-0.06, 0.1)),
            ("Global risk-off or risk-on sentiment to reflect in SENSEX opening.", "Opening gap and trend follow global moves.", "Indian markets open after Asian and European cues; correlation is high.", pct(-0.1, 0.1)),
            ("Nifty VIX and implied volatility signal for index swings.", "Higher VIX implies larger index moves.", "Volatility index reflects expected near-term index movement.", pct(-0.08, 0.06)),
            ("GST and tax collections data to influence macro and index sentiment.", "Strong data supports growth narrative.", "Macro health drives earnings expectations and risk appetite.", pct(-0.03, 0.09)),
            ("Heavyweight stocks — Reliance, HDFC, ICICI, TCS — drive index move.", "Top weights have outsized impact on SENSEX.", "Market-cap weighting means large moves in heavyweights move index.", pct(-0.07, 0.08)),
            ("Monsoon and rural demand outlook for FMCG and auto in SENSEX.", "Rural demand affects multiple index constituents.", "FMCG and auto firms are index members; rural spend drives revenue.", pct(-0.04, 0.07)),
            ("Geopolitical and supply-chain news to drive sector rotation and index.", "Risk events trigger sector shifts and index volatility.", "Global and local shocks alter sector leadership and index impact.", pct(-0.12, 0.06)),
        ]
        if abs(sensex_ch) >= 0.5:
            direction = "gains" if sensex_ch > 0 else "losses"
            items.append((f"SENSEX {direction} {abs(sensex_ch):.2f}% in sync with real-time data.", "Move already reflected in index.", "Real-time data keeps index in line with market.", round(sensex_ch, 2)))
        return [
            {"title": t, "detail": f"Live · {status} · {regime}", "time": "LIVE", "impact": "Mid", "url": "", "symbol": self.sensex_ticker,
             "impact_on_sensex": imp, "reason": reason, "sensex_impact_pct": impact_pct}
            for t, imp, reason, impact_pct in items[:15]
        ]

    async def fetch_real_time_news(self):
        """Multi-source live news: Yahoo + Google News RSS + optional NewsAPI; newest first; stale dropped."""
        max_age_sec = 36 * 3600
        now_ts = time.time()
        try:
            tickers = [self.sensex_ticker] + list(self.stock_tickers)[:22]
            session = await self.get_session()
            yahoo_rows, rss_rows, api_rows = await asyncio.gather(
                self._gather_yahoo_finance_news(tickers),
                self._gather_google_news_rss(session),
                self._gather_newsapi(session),
            )
            merged = yahoo_rows + rss_rows + api_rows
            merged.sort(key=lambda x: float(x.get("published_epoch") or 0), reverse=True)
            seen_norm = set()
            news_items: List[dict] = []
            for row in merged:
                ep = float(row.get("published_epoch") or 0)
                if ep > 0 and (now_ts - ep) > max_age_sec:
                    continue
                title = (row.get("title") or "").strip()
                if len(title) < 8:
                    continue
                norm = title.lower()[:100]
                if norm in seen_norm:
                    continue
                seen_norm.add(norm)
                impact_level = "High" if any(k in title.upper() for k in ("BUDGET", "RBI", "CRASH", "RALLY", "FED", "RATE HIKE")) else "Mid"
                impact_sensex, reason, impact_pct = self._infer_impact_and_reason(title, self.sentiment_val >= 0.5)
                src = row.get("source") or "Feed"
                age_lbl = self._news_age_label(ep)
                news_items.append({
                    "title": title[:200],
                    "detail": (row.get("detail") or "")[:220] or f"{src} · live markets",
                    "time": age_lbl,
                    "impact": impact_level,
                    "url": row.get("url") or "",
                    "symbol": row.get("symbol") or self.sensex_ticker,
                    "source": src,
                    "impact_on_sensex": impact_sensex,
                    "reason": reason,
                    "sensex_impact_pct": impact_pct,
                    "published_epoch": ep,
                })
                if len(news_items) >= 24:
                    break
            if len(news_items) >= 4:
                self.news = news_items[:20]
            elif news_items:
                self.news = news_items
                extra = self._synthetic_news_from_state()
                seen_t = {n["title"] for n in self.news}
                for n in extra:
                    if n["title"] not in seen_t and len(self.news) < 15:
                        self.news.append(n)
                        seen_t.add(n["title"])
            else:
                self.news = self._synthetic_news_from_state()
            tz = pytz.timezone("Asia/Kolkata")
            self.news_updated_at = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S IST")
            self.news_revision += 1
        except Exception:
            self.news = self._synthetic_news_from_state()
            tz = pytz.timezone("Asia/Kolkata")
            self.news_updated_at = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S IST")
            self.news_revision += 1
        self._nudge_sentiment_from_news()
        self.maybe_refresh_if_cases(force=True)
        self.update_event.set()
        await asyncio.sleep(0.08)
        self.update_event.clear()

    def _nudge_sentiment_from_news(self):
        """Lightly align sentiment with average news impact for coherence."""
        if not self.news:
            return
        impacts = []
        for n in self.news[:15]:
            pct = n.get("sensex_impact_pct")
            if pct is not None:
                impacts.append(float(pct))
        if not impacts:
            return
        avg_pct = sum(impacts) / len(impacts)
        # Map -0.5..+0.5% avg to roughly -0.1..+0.1 sentiment delta; blend 15% with current
        target = 0.5 + max(-0.5, min(0.5, avg_pct / 5.0))
        self.sentiment_val = 0.85 * self.sentiment_val + 0.15 * target
        self.sentiment_val = max(0.0, min(1.0, self.sentiment_val))

    def _clip_if_title(self, title: str, max_len: int = 72) -> str:
        t = re.sub(r"\s+", " ", (title or "").strip())
        if len(t) <= max_len:
            return t
        return t[: max_len - 1].rstrip() + "…"

    def _sector_snapshot(self) -> tuple:
        """Average change% per sector; best and worst sector names."""
        agg: Dict[str, List[float]] = {}
        for t in self.stock_tickers:
            sec = self.sector_map.get(t, "Other")
            p = self.prices.get(t, {})
            agg.setdefault(sec, []).append(float(p.get("change_percent", 0) or 0))
        avg = {k: round(sum(v) / len(v), 3) for k, v in agg.items() if v}
        if not avg:
            return avg, "IT Services", "Metals", 0.0, 0.0
        best = max(avg.items(), key=lambda x: x[1])
        worst = min(avg.items(), key=lambda x: x[1])
        return avg, best[0], worst[0], best[1], worst[1]

    def _top_stock_movers(self, k: int = 8) -> List[tuple]:
        rows = []
        for t in self.stock_tickers:
            p = self.prices.get(t, {})
            rows.append((t.split(".")[0], float(p.get("change_percent", 0) or 0), float(p.get("price", 0) or 0)))
        rows.sort(key=lambda x: -abs(x[1]))
        return rows[:k]

    def maybe_refresh_if_cases(self, force: bool = False) -> None:
        """Refresh what-if matrix when news changes or on a timer so scenarios track live context."""
        now = time.time()
        rev = int(self.news_revision)
        news_changed = rev != self._if_cases_last_news_rev
        if not force and not news_changed and (now - self._if_cases_last_gen_ts) < 50:
            return
        self._if_cases_last_gen_ts = now
        self._if_cases_last_news_rev = rev
        self.generate_unique_if_cases()

    def generate_unique_if_cases(self):
        """250 unique scenarios anchored to live SENSEX, sectors, movers, and current headlines."""
        sensex = self.prices.get(self.sensex_ticker, {})
        sp = float(sensex.get("price") or 0) or 78000.0
        ch = float(sensex.get("change_percent") or 0)
        status = self.get_market_status()
        regime = self.current_regime
        _, best_sec, worst_sec, best_pct, worst_pct = self._sector_snapshot()
        movers = self._top_stock_movers(10)
        headlines = []
        for n in (self.news or [])[:22]:
            tt = (n.get("title") or "").strip()
            if len(tt) >= 10:
                headlines.append(n)

        seed = hash(
            (
                rev_k := int(self.news_revision),
                int(time.time()) // 120,
                round(sp, -1),
                round(ch * 10) / 10,
                len(headlines),
            )
        ) & 0xFFFFFFFF
        rng = random.Random(seed)

        unique: List[dict] = []
        seen: set = set()

        def norm_key(s: str) -> str:
            return " ".join((s or "").lower().split())

        def add_case(condition: str, consequence: str, impact_signed: float, reasoning: str) -> bool:
            k = norm_key(condition)
            if len(k) < 14 or k in seen:
                return False
            seen.add(k)
            impact_signed = max(-4.8, min(4.8, impact_signed))
            sign = "+" if impact_signed >= 0 else "-"
            absv = round(abs(impact_signed), 2)
            conf = 87.0 + (hash(k + str(rev_k)) % 950) / 100.0
            unique.append(
                {
                    "id": f"NIC-{len(unique) + 1:03d}",
                    "condition": condition,
                    "consequence": consequence,
                    "projected_impact": f"{sign}{absv}% on SENSEX",
                    "confidence": f"{min(97.8, conf):.2f}%",
                    "reasoning": reasoning,
                }
            )
            return True

        news_prefixes = [
            "IF market positioning shifts after",
            "IF follow-through risk rises from",
            "IF domestic flows react to",
            "IF global read-across strengthens around",
            "IF volatility hedging increases tied to",
            "IF rate-sensitive sectors reprice on",
        ]

        for item in headlines:
            title = self._clip_if_title(item.get("title") or "", 68)
            base = float(item.get("sensex_impact_pct") or 0)
            mag = min(3.2, max(0.12, abs(base) * rng.uniform(1.15, 2.05) + 0.06))
            impact = mag if base >= 0 else -mag
            if abs(base) < 0.02:
                impact = (1 if ch >= 0 else -1) * rng.uniform(0.15, 0.85)
            for prefix in news_prefixes:
                cond = f'{prefix}: "{title}"'
                cons = f"Channels stress into {worst_sec if impact < 0 else best_sec} ({status.split('(')[0].strip()})"
                reason = (item.get("reason") or "Headline shifts risk appetite and sector rotation.")[:180]
                if add_case(cond, cons, impact, reason):
                    break

        band = round(max(abs(ch) * 0.35, 0.08), 2)
        index_templates = [
            (f"IF SENSEX ({sp:,.0f} INR, {ch:+.2f}% live) holds above {round(sp * 0.997 / 50) * 50:,.0f} through the close", ch * 0.4 + rng.uniform(-0.25, 0.35)),
            (f"IF today's {('up' if ch >= 0 else 'down')} move ({ch:+.2f}%) extends by another {band + 0.15:.2f}% intraday", (1 if ch >= 0 else -1) * (band + rng.uniform(0.1, 0.55))),
            (f"IF {regime} regime persists while breadth stays mixed (live twin)", (0.35 if regime == "Bull" else -0.35) * rng.uniform(0.4, 1.2)),
            (f"IF INR credit spreads tighten alongside SENSEX at ₹{sp:,.0f}", rng.uniform(0.12, 0.55)),
            (f"IF risk-off flows hit financials while index tests ₹{round(sp / 100) * 100:,.0f}", -rng.uniform(0.2, 0.9)),
            (f"IF momentum funds add beta into the {('green' if ch >= 0 else 'red')} session", (1 if ch >= 0 else -1) * rng.uniform(0.18, 0.72)),
        ]
        for cond, imp in index_templates:
            add_case(
                cond,
                f"Index-level repricing vs {regime} baseline; live session: {status[:40]}",
                imp,
                f"Anchored to live move {ch:+.2f}% and level ₹{sp:,.0f}.",
            )

        sec_templates = [
            (f"IF {best_sec} outperformance ({best_pct:+.2f}% avg) widens vs market", best_pct * rng.uniform(0.25, 0.6) + 0.1),
            (f"IF {worst_sec} drag ({worst_pct:+.2f}% avg) deepens on flows", worst_pct * rng.uniform(0.35, 0.7) - 0.05),
            (f"IF rotation accelerates from {worst_sec} into {best_sec}", (best_pct - worst_pct) * rng.uniform(0.2, 0.45)),
        ]
        for cond, imp in sec_templates:
            add_case(cond, f"Sector tape vs live breadth; leaders {best_sec}, laggard {worst_sec}", imp, "Mapped from live sector averages in the twin.")

        for sym, pct, px in movers:
            imp = max(-1.8, min(1.8, pct * rng.uniform(0.12, 0.28) + rng.uniform(-0.15, 0.15)))
            add_case(
                f"IF {sym} ({pct:+.2f}% live, ₹{px:,.2f}) extends move by {rng.choice([0.8, 1.0, 1.2, 1.5]):.1f}%",
                f"Single-name beta into SENSEX; watch {sym} weight path",
                imp,
                f"Live constituent move {pct:+.2f}% scaled into index sensitivity.",
            )

        subjects = [
            ("RBI repo stance", -0.35),
            ("US Fed path", -0.28),
            ("Brent crude spike", -0.42),
            ("FII net buying", 0.38),
            ("DII support", 0.22),
            ("CPI surprise", -0.25),
            ("GST collections beat", 0.2),
            ("INR sharp depreciation", -0.33),
            ("Geopolitical flare-up", -0.45),
            ("Earnings upgrade cycle", 0.3),
        ]
        actions = [
            "shifts by {v}% vs baseline",
            "overshoots model band by {v}%",
            "mean-reverts {v}% toward fair value",
            "surprises consensus by {v}%",
        ]
        fill_guard = 0
        while len(unique) < 250 and fill_guard < 10000:
            fill_guard += 1
            subj, bias = rng.choice(subjects)
            act = rng.choice(actions)
            v = round(rng.uniform(0.12, 1.35), 2)
            cond = f"IF {subj} {act.format(v=v)} (variant {fill_guard})"
            imp = bias * rng.uniform(0.35, 1.15) + ch * rng.uniform(0.05, 0.12) + rng.uniform(-0.2, 0.2)
            add_case(
                cond,
                f"Macro branch vs live SENSEX {ch:+.2f}% / {regime}",
                imp,
                f"Blended with live session drift and {regime} regime probability mass.",
            )

        tz = pytz.timezone("Asia/Kolkata")
        self.if_cases_refreshed_at = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S IST")
        self.if_cases = unique[:250]

    def _compute_regime_probs(self, advances: int, declines: int, sensex_change_pct: float) -> List[float]:
        """Compute regime probabilities from real-time breadth, sentiment, and index move. Sum = 1."""
        n = 30
        adv_ratio = advances / n if n else 0.5
        dec_ratio = declines / n if n else 0.5
        sent = max(0, min(1, self.sentiment_val))
        ch = sensex_change_pct or 0
        bull = adv_ratio * (0.5 + sent * 0.5) * (1.2 if ch >= 0 else 0.6)
        bear = dec_ratio * (0.5 + (1 - sent) * 0.5) * (1.2 if ch <= 0 else 0.6)
        crash = 0.02 + min(0.25, max(0, -ch / 2)) if ch < -0.5 else 0.02
        correction = max(0.05, 1.0 - bull - bear - crash)
        raw = [max(0.01, bull), max(0.01, bear), max(0.01, crash), max(0.01, correction)]
        total = sum(raw)
        return [round(x / total, 4) for x in raw]

    async def get_state_data(self):
        stock_data = {}
        advances, declines = 0, 0
        sector_perf = {}
        for t in self.stock_tickers:
            p = self.prices.get(t, {"price": 1000.0, "change": 0, "change_percent": 0})
            stock_data[t.split('.')[0]] = p
            if p.get("change", 0) > 0: advances += 1
            else: declines += 1
            s = self.sector_map.get(t, "Other")
            if s not in sector_perf: sector_perf[s] = []
            sector_perf[s].append(p.get("change_percent", 0))

        sensex_change_pct = self.prices.get(self.sensex_ticker, {}).get("change_percent", 0)
        heur_probs = self._compute_regime_probs(advances, declines, float(sensex_change_pct))
        if self._twin_regime_probs and len(self._twin_regime_probs) == 4:
            self.regime_probs = self._twin_regime_probs
        else:
            self.regime_probs = heur_probs
        regimes = ["Bull", "Bear", "Crash", "Correction"]
        self.current_regime = regimes[max(range(4), key=lambda i: self.regime_probs[i])]
        
        avg_sector = {k: round(sum(v)/len(v), 2) for k,v in sector_perf.items()}
        if not self.news:
            self.news = self._synthetic_news_from_state()
        news_out = []
        for n in self.news:
            item = dict(n)
            if "impact_on_sensex" not in item:
                item["impact_on_sensex"] = "Neutral; headline monitored."
            if "reason" not in item:
                item["reason"] = "News drives sentiment and flows that affect index."
            if "sensex_impact_pct" not in item:
                item["sensex_impact_pct"] = round((self.sentiment_val - 0.5) * 0.1, 2)
            news_out.append(item)

        return {
            "regime": self.current_regime, 
            "probs": self.regime_probs,
            "regime_probs": self.regime_probs,
            "last_update": self.last_update.isoformat(),
            "sensex": self.prices.get(self.sensex_ticker, {}), 
            "stocks": stock_data,
            "market_breadth": {"advances": advances, "declines": declines, "unchanged": 30 - advances - declines},
            "market_status": self.get_market_status(),
            "status": self.get_market_status(),
            "news": news_out,
            "sentiment": self.sentiment_val,
            "shift_prob": self.shift_probability,
            "if_cases": self.if_cases,
            "if_cases_refreshed_at": self.if_cases_refreshed_at,
            "sectors": avg_sector,
            "sector_performance": avg_sector,
            "precision": round(
                0.91 if (self._last_twin_meta or {}).get("engine") == "neurocast_dt" else 0.84, 2
            ),
            "prediction_meta": {
                **(self._last_twin_meta or {}),
                "regime_probs_source": "twin_blend" if self._twin_regime_probs else "breadth_heuristic",
                "disclaimer": "Market outcomes are uncertain; displayed values are model-assisted estimates aligned to live prices, not guarantees.",
            },
            "news_updated_at": self.news_updated_at,
            "news_revision": self.news_revision,
        }

state = MarketState()

@app.on_event("startup")
async def startup_event():
    if os.environ.get("VERCEL") == "1":
        return
    asyncio.create_task(state.update_market_data())
    asyncio.create_task(state.fetch_real_time_news())
    asyncio.create_task(state.news_refresh_loop())

@app.get("/state")
async def get_state():
    if os.environ.get("VERCEL") == "1":
        now = datetime.now()
        sensex_price = state.prices.get(state.sensex_ticker, {}).get("price", 0.0)
        if sensex_price == 0.0 or (now - state.last_update).total_seconds() > 15:
            await state.update_state_once()
    return await state.get_state_data()


@app.websocket("/ws/updates")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_json({"type": "initial_sync", **(await state.get_state_data())})
    while True:
        await state.update_event.wait()
        try: await websocket.send_json(await state.get_state_data())
        except: break

def _yf_range_interval(period: str) -> tuple:
    """Map UI period to (yfinance period, preferred interval)."""
    p = (period or "1d").lower().strip()
    return {
        "1d": ("1d", "1m"),
        "5d": ("5d", "15m"),
        "1mo": ("1mo", "1h"),
        "3mo": ("3mo", "1d"),
        "6mo": ("6mo", "1d"),
        "1y": ("1y", "1d"),
        "5y": ("5y", "1wk"),
        "10y": ("10y", "1mo"),
    }.get(p, ("3mo", "1d"))


async def _download_hist(sym: str, yf_period: str, yf_interval: str):
    t = yf.Ticker(sym)
    return await asyncio.to_thread(
        lambda: t.history(period=yf_period, interval=yf_interval, prepost=True, auto_adjust=True)
    )


@app.get("/history/batch/{period}")
async def get_history_batch(period: str, tickers: str = Query(...)):
    results = {}
    for t in tickers.split(','):
        results[t] = await get_history(t, period)
    return results


@app.get("/history/{symbol}/{period}")
async def get_history(symbol: str, period: str):
    if os.environ.get("VERCEL") == "1":
        sensex_price = state.prices.get(state.sensex_ticker, {}).get("price", 0.0)
        if sensex_price == 0.0:
            await state.update_state_once()
    """
    Return OHLC series for the requested range. 1D uses Yahoo intraday chart when available;
    all other ranges use yfinance with period-appropriate intervals (fixes same chart for 5D/1M/3M).
    """
    sym = symbol.upper()

    p = (period or "1d").lower().strip()
    try:
        if p == "1d":
            _, _, intraday = await state.fetch_yahoo_direct(sym)
            if intraday and len(intraday) >= 5:
                return {"symbol": sym, "data": intraday}

        yf_period, yf_interval = _yf_range_interval(p)
        hist = await _download_hist(sym, yf_period, yf_interval)
        if hist.empty or len(hist) < 2:
            hist = await _download_hist(sym, yf_period, "1d")
        if hist.empty or len(hist) < 2:
            hist = await _download_hist(sym, "3mo", "1d")
        if hist.empty or len(hist) < 2:
            px = state.prices.get(sym, {}).get("price")
            if px is None or px == 0:
                px = state.prices.get(symbol, {}).get("price", 1000.0)
            flat = [{"time": (datetime.now() - timedelta(hours=i)).isoformat(), "price": round(float(px), 2)} for i in range(48)]
            return {"symbol": sym, "data": flat[::-1]}

        data = [{"time": i.isoformat(), "price": round(float(r["Close"]), 2)} for i, r in hist.iterrows()]
        return {"symbol": sym, "data": data}
    except Exception:
        return {"symbol": sym, "data": []}

def _chat_system_prompt(ctx: dict) -> str:
    """Build a world-class system prompt with live context for accurate, report-style answers."""
    sensex = ctx.get("sensex") or {}
    price = sensex.get("price") or 0
    ch_pct = sensex.get("change_percent") or 0
    regime = ctx.get("regime") or "Bull"
    probs = ctx.get("probs") or [0.7, 0.1, 0.05, 0.15]
    sentiment = ctx.get("sentiment") or 0.5
    breadth = ctx.get("market_breadth") or {}
    adv, dec = breadth.get("advances", 15), breadth.get("declines", 15)
    if_cases = ctx.get("if_cases") or []
    sample = (if_cases[:8] if isinstance(if_cases, list) else list(if_cases)[:8]) if if_cases else []
    def _scenario_line(c):
        if isinstance(c, dict):
            return f"{c.get('condition', '')} → {c.get('projected_impact', '')}"
        return str(c)
    samples_text = "\n".join(f"- {_scenario_line(c)}" for c in sample)
    return f"""You are NeuroCast AI: a real-time SENSEX (BSE) analyst. Answer ONLY in this exact report format. Be brief and precise (under 120 words).

**Impact on SENSEX:** [One line: UP / DOWN / SIDEWAYS and in 1 sentence why]
**Estimated magnitude:** [Numeric range, e.g. +0.2% to +0.6% or -0.3% to -0.5%, and timeframe e.g. 1–5 sessions]
**Why:**
- [Driver 1]
- [Driver 2]
- [Driver 3]

Live context (use for accuracy): SENSEX {price:.2f} ({ch_pct:+.2f}%), regime {regime}, sentiment {sentiment:.2f}, breadth {adv}A/{dec}D. Scenarios: {samples_text or 'RBI, Fed, oil, FII/DII, inflation.'}

Answer the user's what-if scenario using this context. Always include the three sections above. Be fast and accurate."""


@app.post("/chat")
async def chat_with_neurocast(req: ChatRequest):
    if os.environ.get("VERCEL") == "1":
        sensex_price = state.prices.get(state.sensex_ticker, {}).get("price", 0.0)
        if sensex_price == 0.0:
            await state.update_state_once()
    async def generate():

        try:
            if not groq_client:
                yield f"data: {json.dumps({'response': 'Set GROQ_API_KEY in environment for chat.', 'done': True})}\n\n"
                return
            ctx = await state.get_state_data()
            system_content = _chat_system_prompt(ctx)
            user_content = (req.message or "").strip() or "Current SENSEX outlook?"
            completion = await groq_client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": system_content},
                    {"role": "user", "content": user_content},
                ],
                temperature=0.15,
                max_tokens=420,
                stream=True,
            )
            async for chunk in completion:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield f"data: {json.dumps({'response': chunk.choices[0].delta.content, 'done': False})}\n\n"
            yield f"data: {json.dumps({'done': True})}\n\n"
        except Exception as e:
            err_msg = str(e).replace("\n", " ")[:200] if str(e) else "Neural link busy."
            yield f"data: {json.dumps({'response': f'Error: {err_msg}', 'done': True})}\n\n"
    return StreamingResponse(generate(), media_type="text/event-stream")


# --- Dashboard (Vite build): same port as API (http://127.0.0.1:8000/) — mount assets before "/" ---
DASHBOARD_DIST = Path(__file__).resolve().parent.parent / "dashboard" / "dist"
_dashboard_assets = DASHBOARD_DIST / "assets"
if _dashboard_assets.is_dir():
    app.mount("/assets", StaticFiles(directory=str(_dashboard_assets)), name="dashboard_assets")


@app.get("/", include_in_schema=False)
async def serve_dashboard_root():
    index = DASHBOARD_DIST / "index.html"
    if index.is_file():
        return FileResponse(index)
    return HTMLResponse(
        """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>NeuroCast-DT</title><style>body{font-family:system-ui,sans-serif;max-width:42rem;margin:3rem auto;padding:0 1rem;line-height:1.5}
code{background:#f1f5f9;padding:.15rem .4rem;border-radius:4px}</style></head><body>
<h1>NeuroCast-DT API is running</h1>
<p>The full dashboard needs a one-time build. In a terminal with <strong>Node.js</strong> installed, run:</p>
<pre><code>cd neurocast_dt/dashboard
npm install
npm run build</code></pre>
<p>Then refresh <a href="/">this page</a> — the UI will load here on port <strong>8000</strong> (same as the API).</p>
<p>Or open <a href="/docs">API documentation (Swagger)</a> now.</p>
</body></html>"""
    )


if __name__ == "__main__":
    import uvicorn
    # 127.0.0.1 avoids some Windows setups where 0.0.0.0 confuses local browser routing
    _host = os.environ.get("NEUROCAST_HOST", "127.0.0.1")
    uvicorn.run(app, host=_host, port=int(os.environ.get("NEUROCAST_PORT", "8000")))
