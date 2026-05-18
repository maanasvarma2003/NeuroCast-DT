import React, { useState, useEffect, useMemo, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import { Send, Bot, User, Sparkles, Terminal, Cpu } from 'lucide-react';
import { Line, Radar, Bar } from 'react-chartjs-2';
import ReactECharts from 'echarts-for-react';
import * as echarts from 'echarts';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  RadialLinearScale,
  Title,
  Tooltip,
  Legend,
  Filler
} from 'chart.js';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  RadialLinearScale,
  Title,
  Tooltip,
  Legend,
  Filler
);

/** API origin: dev → localhost:8000; production build served from FastAPI → same origin (empty string). */
const API_BASE =
  (typeof import.meta !== 'undefined' && import.meta.env?.VITE_API_URL) ||
  (typeof import.meta !== 'undefined' && import.meta.env.PROD ? '' : 'http://localhost:8000');

function wsUpdatesUrl() {
  if (typeof import.meta !== 'undefined' && import.meta.env?.VITE_WS_URL) return import.meta.env.VITE_WS_URL;
  if (typeof import.meta !== 'undefined' && import.meta.env.PROD && typeof window !== 'undefined') {
    const p = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    return `${p}//${window.location.host}/ws/updates`;
  }
  return 'ws://localhost:8000/ws/updates';
}

const SENSEX_COMPANIES = [
  { symbol: 'RELIANCE.NS', name: 'Reliance Industries', sector: 'Energy', logo: 'https://logo.clearbit.com/ril.com' },
  { symbol: 'TCS.NS', name: 'Tata Consultancy Services', sector: 'IT', logo: 'https://logo.clearbit.com/tcs.com' },
  { symbol: 'HDFCBANK.NS', name: 'HDFC Bank', sector: 'Banking', logo: 'https://logo.clearbit.com/hdfcbank.com' },
  { symbol: 'ICICIBANK.NS', name: 'ICICI Bank', sector: 'Banking', logo: 'https://logo.clearbit.com/icicibank.com' },
  { symbol: 'INFY.NS', name: 'Infosys', sector: 'IT', logo: 'https://logo.clearbit.com/infosys.com' },
  { symbol: 'BHARTIARTL.NS', name: 'Bharti Airtel', sector: 'Telecom', logo: 'https://logo.clearbit.com/airtel.in' },
  { symbol: 'ITC.NS', name: 'ITC Limited', sector: 'FMCG', logo: 'https://logo.clearbit.com/itcportal.com' },
  { symbol: 'SBIN.NS', name: 'State Bank of India', sector: 'Banking', logo: 'https://logo.clearbit.com/sbi.co.in' },
  { symbol: 'LT.NS', name: 'Larsen & Toubro', sector: 'Construction', logo: 'https://logo.clearbit.com/larsentoubro.com' },
  { symbol: 'HINDUNILVR.NS', name: 'Hindustan Unilever', sector: 'FMCG', logo: 'https://logo.clearbit.com/hul.co.in' },
  { symbol: 'KOTAKBANK.NS', name: 'Kotak Mahindra Bank', sector: 'Banking', logo: 'https://logo.clearbit.com/kotak.com' },
  { symbol: 'AXISBANK.NS', name: 'Axis Bank', sector: 'Banking', logo: 'https://logo.clearbit.com/axisbank.com' },
  { symbol: 'ASIANPAINT.NS', name: 'Asian Paints', sector: 'Consumer Goods', logo: 'https://logo.clearbit.com/asianpaints.com' },
  { symbol: 'M&M.NS', name: 'Mahindra & Mahindra', sector: 'Automobile', logo: 'https://logo.clearbit.com/mahindra.com' },
  { symbol: 'MARUTI.NS', name: 'Maruti Suzuki', sector: 'Automobile', logo: 'https://logo.clearbit.com/marutisuzuki.com' },
  { symbol: 'SUNPHARMA.NS', name: 'Sun Pharma', sector: 'Healthcare', logo: 'https://logo.clearbit.com/sunpharma.com' },
  { symbol: 'TITAN.NS', name: 'Titan Company', sector: 'Consumer Goods', logo: 'https://logo.clearbit.com/titan.co.in' },
  { symbol: 'ULTRACEMCO.NS', name: 'UltraTech Cement', sector: 'Construction', logo: 'https://logo.clearbit.com/ultratechcement.com' },
  { symbol: 'TATASTEEL.NS', name: 'Tata Steel', sector: 'Metals', logo: 'https://logo.clearbit.com/tatasteel.com' },
  { symbol: 'BAJFINANCE.NS', name: 'Bajaj Finance', sector: 'Financial Services', logo: 'https://logo.clearbit.com/bajajfinserv.in' },
  { symbol: 'BAJAJFINSV.NS', name: 'Bajaj Finserv', sector: 'Financial Services', logo: 'https://logo.clearbit.com/bajajfinserv.in' },
  { symbol: 'POWERGRID.NS', name: 'Power Grid', sector: 'Utilities', logo: 'https://logo.clearbit.com/powergrid.in' },
  { symbol: 'NTPC.NS', name: 'NTPC Limited', sector: 'Utilities', logo: 'https://logo.clearbit.com/ntpc.co.in' },
  { symbol: 'HCLTECH.NS', name: 'HCL Technologies', sector: 'IT', logo: 'https://logo.clearbit.com/hcltech.com' },
  { symbol: 'ADANIENT.NS', name: 'Adani Enterprises', sector: 'Conglomerate', logo: 'https://logo.clearbit.com/adani.com' },
  { symbol: 'TECHM.NS', name: 'Tech Mahindra', sector: 'IT', logo: 'https://logo.clearbit.com/techmahindra.com' },
  { symbol: 'ADANIPORTS.NS', name: 'Adani Ports', sector: 'Infrastructure', logo: 'https://logo.clearbit.com/adaniports.com' },
  { symbol: 'TRENT.NS', name: 'Trent', sector: 'Retail', logo: 'https://logo.clearbit.com/trent-tata.com' },
  { symbol: 'BEL.NS', name: 'Bharat Electronics', sector: 'Defense', logo: 'https://logo.clearbit.com/bel-india.in' },
  { symbol: 'JSWSTEEL.NS', name: 'JSW Steel', sector: 'Metals', logo: 'https://logo.clearbit.com/jsw.in' },
];

// ----------------------------------------------------------------------------
// SUPREME 3D-ANIMATED CHART ENGINE
// ----------------------------------------------------------------------------

const SupremeChart = React.memo(({ historicalData, currentSelectionData, timeframe, showForecast, isMarketClosed, chartInstanceKey = 'chart' }) => {
  const isUp = currentSelectionData.change >= 0;
  const mainColor = isUp ? '#10b981' : '#f43f5e'; 
  const forecastColor = '#3b82f6'; 
  const areaColor = isUp ? 'rgba(16, 185, 129, 0.02)' : 'rgba(244, 63, 94, 0.02)';

  const forecastData = useMemo(() => {
    // SPECIAL: Always allow forecast for real-time movement
    if (!showForecast || !currentSelectionData.forecast || !historicalData.length) return [];
    
    const lastPoint = historicalData[historicalData.length - 1];
    
    // PROJECT FORWARD: Filter forecast points and ensure they are after the last historical point
    // We also map them to be relative to the absolute latest price for seamless connection
    const lastPrice = lastPoint.price;
    const futureForecast = currentSelectionData.forecast
      .filter(f => new Date(f.time) > new Date(lastPoint.time))
      .map((f, i, arr) => {
        // Smoothly connect the forecast line to the live price
        return {
          time: f.time,
          price: f.price
        };
      });
    
    return [
      { time: lastPoint.time, price: lastPoint.price },
      ...futureForecast
    ];
  }, [showForecast, currentSelectionData.forecast, historicalData]);

  const option = {
    backgroundColor: 'transparent',
    grid: {
      left: '20px',
      right: '70px',
      bottom: '40px',
      top: '30px',
      containLabel: true 
    },
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(255, 255, 255, 0.98)',
      borderColor: '#e2e8f0',
      borderWidth: 1,
      padding: [12, 16],
      shadowBlur: 10,
      shadowColor: 'rgba(0,0,0,0.03)',
      textStyle: {
        color: '#1e293b',
        fontFamily: 'Plus Jakarta Sans',
        fontWeight: '800',
        fontSize: 12
      },
      confine: true, 
      formatter: (params) => {
        if (!params || params.length === 0) return '';
        const dataPoint = params.find(p => p.seriesName === 'Market Price') || params[0];
        const forecastPoint = params.find(p => p.seriesName === 'Neural Forecast');
        const dateObj = new Date(dataPoint.name || dataPoint.axisValue);
        const dateStr = dateObj.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
        const timeStr = dateObj.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' });
        const val = dataPoint.value;
        const fVal = forecastPoint ? forecastPoint.value : null;
        const showTime = ['1D', '5D'].includes(timeframe.toUpperCase());
        return `<div style="font-family: 'Plus Jakarta Sans'; text-align: left; min-width: 140px;">
                  <div style="color: #94a3b8; font-size: 9px; font-weight: 800; text-transform: uppercase; margin-bottom: 2px;">Market Date</div>
                  <div style="font-size: 12px; font-weight: 900; margin-bottom: 6px; color: #1e293b;">${dateStr}</div>
                  ${showTime ? `
                    <div style="color: #94a3b8; font-size: 9px; font-weight: 800; text-transform: uppercase; margin-bottom: 2px;">Time</div>
                    <div style="font-size: 12px; font-weight: 900; margin-bottom: 10px; color: #64748b;">${timeStr}</div>
                  ` : ''}
                  <div style="height: 1px; background: #f1f5f9; margin-bottom: 10px;"></div>
                  <div style="color: #94a3b8; font-size: 9px; font-weight: 800; text-transform: uppercase; margin-bottom: 2px;">Real-time Price</div>
                  <div style="font-size: 18px; font-weight: 900; color: #10b981;">₹${val ? val.toLocaleString(undefined, {minimumFractionDigits: 2}) : '0.00'}</div>
                  ${fVal ? `
                    <div style="margin-top: 8px; color: #94a3b8; font-size: 9px; font-weight: 800; text-transform: uppercase; margin-bottom: 2px;">Neural Forecast</div>
                    <div style="font-size: 18px; font-weight: 900; color: #3b82f6;">₹${fVal.toLocaleString(undefined, {minimumFractionDigits: 2})}</div>
                  ` : ''}
                </div>`;
      }
    },
    xAxis: {
      type: 'category',
      data: [
        ...(historicalData || []).map(d => d.time),
        ...(forecastData.slice(1).map(d => d.time))
      ],
      axisLine: { show: true, lineStyle: { color: '#f1f5f9' } },
      axisTick: { show: false },
      axisLabel: {
        color: '#94a3b8',
        fontSize: 9,
        fontWeight: '700',
        margin: 15,
        formatter: (v) => {
          const d = new Date(v);
          if (timeframe === '1D') return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
          return d.toLocaleDateString([], { day: '2-digit', month: 'short' });
        },
        interval: Math.floor((historicalData.length + forecastData.length) / 8),
        hideOverlap: true 
      },
      boundaryGap: false
    },
    yAxis: {
      type: 'value',
      position: 'right',
      splitLine: {
        lineStyle: { color: 'rgba(0,0,0,0.02)' }
      },
      axisLine: { show: false },
      axisLabel: {
        color: '#94a3b8',
        fontSize: 10,
        fontWeight: '700',
        formatter: (v) => '₹' + (v ? v.toLocaleString() : '0'),
        margin: 10
      },
      scale: true
    },
    series: [
      {
        name: 'Market Price',
        type: 'line',
        data: historicalData.map(d => d.price),
        smooth: timeframe === '1D' && !isMarketClosed ? 0.5 : 0.2,
        showSymbol: false,
        lineStyle: {
          width: timeframe === '1D' && !isMarketClosed ? 1.5 : 1.2,
          color: mainColor,
          opacity: 1
        },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: areaColor },
            { offset: 1, color: 'rgba(255, 255, 255, 0)' }
          ])
        },
        // Live 1D: disable line animation — constant WS updates + animation caused visible jitter.
        animation: !(timeframe === '1D' && !isMarketClosed) && !isMarketClosed,
        animationDuration: timeframe === '1D' && !isMarketClosed ? 0 : isMarketClosed ? 0 : 500
      }
    ].filter(Boolean)
  };

  return (
    <div className="w-full h-full bg-white rounded-2xl overflow-hidden relative">
      {showForecast && isMarketClosed && (
        <div className="absolute top-4 right-4 z-50 animate-in slide-in-from-top duration-500">
          <div className="bg-[#0F172A]/90 backdrop-blur-md text-white px-4 py-2 rounded-xl shadow-2xl border border-blue-500/30 flex items-center gap-3">
            <div className="w-2 h-2 bg-rose-500 rounded-full animate-pulse"></div>
            <p className="text-[9px] font-black uppercase tracking-widest text-slate-200">Neural forecasting suspended: Market is Closed</p>
          </div>
        </div>
      )}
      <ReactECharts
        key={chartInstanceKey}
        option={option}
        style={{ height: '100%', width: '100%' }}
        settings={{ notMerge: true, lazyUpdate: false }}
      />
    </div>
  );
});

const REGIME_LABELS = ['Bull', 'Bear', 'Crash', 'Correction'];

const RadarChart = React.memo(({ data }) => {
  const probs = Array.isArray(data) && data.length === 4
    ? data.map((p) => Math.max(0, Math.min(1, Number(p))))
    : [0.25, 0.25, 0.25, 0.25];
  const sum = probs.reduce((a, b) => a + b, 0);
  const normalized = sum > 0 ? probs.map((p) => p / sum) : probs;

  const option = {
    backgroundColor: 'transparent',
    radar: {
      indicator: [
        { name: 'Bull', max: 1 },
        { name: 'Bear', max: 1 },
        { name: 'Crash', max: 1 },
        { name: 'Correction', max: 1 }
      ],
      shape: 'circle',
      splitNumber: 4,
      axisName: {
        color: '#64748b',
        fontWeight: '900',
        fontSize: 10,
        fontFamily: 'Plus Jakarta Sans'
      },
      splitLine: {
        lineStyle: {
          color: 'rgba(0, 0, 0, 0.05)'
        }
      },
      splitArea: {
        show: false
      },
      axisLine: {
        lineStyle: {
          color: 'rgba(0, 0, 0, 0.05)'
        }
      }
    },
    series: [
      {
        name: 'Regime Probability',
        type: 'radar',
        data: [
          {
            value: normalized,
            name: 'Regime',
            symbol: 'none',
            lineStyle: {
              width: 3,
              color: '#3b82f6',
              shadowBlur: 10,
              shadowColor: '#3b82f6'
            },
            areaStyle: {
              color: new echarts.graphic.RadialGradient(0.5, 0.5, 1, [
                { offset: 0, color: 'rgba(59, 130, 246, 0.4)' },
                { offset: 1, color: 'rgba(59, 130, 246, 0.1)' }
              ])
            }
          }
        ],
        animationDuration: 1500
      }
    ]
  };

  return (
    <div className="w-full h-full flex flex-col items-center justify-center p-4">
      <div className="w-full flex justify-between items-center mb-2">
        <h3 className="text-[10px] font-black text-slate-400 uppercase tracking-[0.2em]">Neural Regime Radar</h3>
        <span className="px-2 py-0.5 bg-blue-600 text-white rounded text-[8px] font-black animate-pulse">LIVE</span>
      </div>
      <div className="w-full h-[160px] min-h-[160px]">
        <ReactECharts option={option} style={{ height: '100%', width: '100%' }} />
      </div>
      <div className="w-full grid grid-cols-4 gap-2 mt-3 pt-3 border-t border-slate-100">
        {REGIME_LABELS.map((label, i) => (
          <div key={label} className="text-center">
            <p className="text-[8px] font-black text-slate-400 uppercase tracking-wider">{label}</p>
            <p className="text-sm font-black tabular-nums text-slate-700">{(normalized[i] * 100).toFixed(1)}%</p>
          </div>
        ))}
      </div>
    </div>
  );
});

const NeuralScenarioChat = React.memo(({ 
  chatMessages, chatInput, setChatInput, handleChatSubmit, isChatLoading, chatEndRef, clearChat 
}) => (
  <div className="bg-white rounded-[2.5rem] border border-slate-200 shadow-xl shadow-slate-200/20 overflow-hidden flex flex-col h-[650px] relative">
    <div className="p-8 border-b border-slate-100 flex flex-wrap gap-4 justify-between items-center bg-slate-50/50">
      <div className="flex items-center gap-4">
        <div className="w-12 h-12 bg-indigo-600 rounded-2xl flex items-center justify-center shadow-xl shadow-indigo-100 animate-in zoom-in duration-500">
          <Bot size={24} className="text-white" />
        </div>
        <div>
          <h3 className="text-sm font-black text-slate-900 uppercase tracking-[0.4em] mb-1">NeuroCast AI</h3>
          <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">Groq-Powered Synthesis Engine</p>
        </div>
      </div>
      <div className="flex items-center gap-3">
        <button 
          onClick={clearChat}
          className="px-4 py-2 bg-white hover:bg-rose-50 text-rose-600 hover:text-rose-700 rounded-xl text-[10px] font-black uppercase transition-all border border-slate-200 hover:border-rose-200 shadow-sm active:scale-95 flex items-center gap-2"
        >
          <div className="w-2 h-2 rounded-full bg-rose-500"></div>
          Clear Chat
        </button>
        <div className="flex items-center gap-2 px-4 py-2 bg-indigo-50 text-indigo-600 rounded-xl text-[10px] font-black uppercase border border-indigo-100">
          <Sparkles size={12} />
          Llama 3.1 8B Instant · Lightning
        </div>
      </div>
    </div>
    
    <div className="flex-1 overflow-y-auto p-8 space-y-6 custom-scrollbar bg-slate-50/10">
      {chatMessages.map((m, i) => (
        <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
          <div className={`max-w-[85%] p-6 rounded-3xl text-xs leading-relaxed ${
            m.role === 'user' 
            ? 'bg-blue-600 text-white shadow-xl shadow-blue-200' 
            : 'bg-white border border-slate-100 text-slate-700 shadow-md'
          }`}>
            <div className="prose prose-sm max-w-none prose-p:my-0 prose-headings:mb-3 prose-headings:mt-5 first:prose-headings:mt-0 font-medium">
              <ReactMarkdown>{m.content}</ReactMarkdown>
            </div>
          </div>
        </div>
      ))}
      {isChatLoading && (
        <div className="flex justify-start">
          <div className="bg-white border border-slate-100 p-4 rounded-3xl shadow-md flex items-center gap-3">
            <div className="flex gap-1.5">
              <div className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce"></div>
              <div className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce [animation-delay:-0.15s]"></div>
              <div className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce [animation-delay:-0.3s]"></div>
            </div>
            <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest">Neural Synthesis in progress...</span>
          </div>
        </div>
      )}
      <div ref={chatEndRef} />
    </div>

    <form onSubmit={handleChatSubmit} className="p-6 border-t border-slate-100 bg-white">
      <div className="relative">
        <input 
          type="text" 
          value={chatInput} 
          onChange={(e) => setChatInput(e.target.value)}
          placeholder="e.g. What if RBI cuts repo rate by 25bps? (Impact + % + why)"
          className="w-full bg-slate-50 border border-slate-200 rounded-2xl px-6 py-4 text-xs font-semibold focus:outline-none focus:ring-4 focus:ring-indigo-500/10 focus:border-indigo-500 pr-14 transition-all"
          autoFocus
        />
        <button 
          type="submit"
          disabled={isChatLoading || !chatInput.trim()}
          className="absolute right-3 top-1/2 -translate-y-1/2 w-10 h-10 bg-indigo-600 text-white rounded-xl flex items-center justify-center hover:bg-indigo-700 transition-all disabled:bg-slate-200 shadow-lg shadow-indigo-100 active:scale-90"
        >
          <Send size={18} />
        </button>
      </div>
    </form>
  </div>
));

const IfCaseHub = React.memo(({ ifCases, ifCasesRefreshedAt }) => (
  <div className="bg-white rounded-[2.5rem] border border-slate-200 shadow-xl shadow-slate-200/20 overflow-hidden flex flex-col h-[650px] relative">
    <div className="p-8 border-b border-slate-100 flex justify-between items-center bg-slate-50/50">
      <div>
        <h3 className="text-sm font-black text-slate-900 uppercase tracking-[0.4em] mb-1">Neural What-If Matrix</h3>
        <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">Live SENSEX, sectors, movers & headlines • {ifCasesRefreshedAt ? `Updated ${ifCasesRefreshedAt}` : 'Synthesis active'}</p>
      </div>
      <div className="flex gap-3">
        <span className="px-4 py-2 bg-blue-50 text-blue-600 rounded-xl text-[10px] font-black uppercase border border-blue-100">Neural Branches: {ifCases?.length || 0}</span>
        <div className="px-4 py-2 bg-emerald-50 text-emerald-600 rounded-xl text-[10px] font-black uppercase border border-emerald-100 flex items-center gap-2 shadow-sm">
          <div className="w-2 h-2 bg-emerald-500 rounded-full animate-pulse"></div>
          Neural Engine Active
        </div>
      </div>
    </div>
    <div className="flex-1 overflow-y-auto custom-scrollbar p-6 bg-slate-50/20">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {(ifCases && ifCases.length > 0) ? ifCases.map((c, idx) => (
          <div key={c.id || idx} className="p-6 rounded-3xl border border-white bg-white hover:border-blue-200 hover:shadow-2xl hover:shadow-blue-500/10 transition-all group relative overflow-hidden">
            <div className="absolute top-0 left-0 w-1.5 h-full bg-blue-500/10 group-hover:bg-blue-500 transition-colors"></div>
            <div className="flex justify-between items-start mb-3 pl-2">
              <span className="text-[8px] font-black text-slate-400 uppercase tracking-[0.2em]">{c.id}</span>
              <span className={`text-[10px] font-black px-2 py-1 rounded-lg ${c.projected_impact?.startsWith('+') ? 'bg-emerald-100 text-emerald-600' : 'bg-rose-100 text-rose-600'}`}>
                IMPACT: {c.projected_impact}
              </span>
            </div>
            <p className="text-[11px] font-black text-slate-700 leading-relaxed mb-2 pl-2 group-hover:text-blue-600 transition-colors">{c.condition}</p>
            <p className="text-[10px] font-bold text-slate-400 leading-relaxed italic pl-2 mb-2">{c.consequence}</p>
            {c.reasoning && <p className="text-[9px] font-medium text-blue-500/80 leading-relaxed pl-2 pb-1">💡 {c.reasoning}</p>}
            <div className="mt-4 flex items-center justify-between pl-2">
              <div className="flex-1 h-1.5 bg-slate-100 rounded-full overflow-hidden mr-4">
                <div 
                  className="h-full bg-blue-500 shadow-[0_0_12px_rgba(59,130,246,0.6)] transition-all duration-1000" 
                  style={{ width: `${Math.min(100, Math.max(0, parseFloat(String(c.confidence || '').replace('%', ''), 10) || 0))}%` }}
                ></div>
              </div>
              <span className="text-[8px] font-black text-slate-400 uppercase tracking-tighter">Conf: {c.confidence}</span>
            </div>
          </div>
        )) : (
          Array(12).fill(0).map((_, i) => (
            <div key={i} className="p-6 rounded-3xl border border-slate-100 bg-white animate-pulse">
              <div className="flex justify-between mb-6">
                <div className="w-16 h-3 bg-slate-100 rounded-full"></div>
                <div className="w-20 h-6 bg-slate-50 rounded-lg"></div>
              </div>
              <div className="w-full h-4 bg-slate-100 rounded-full mb-3"></div>
              <div className="w-2/3 h-3 bg-slate-50 rounded-full"></div>
            </div>
          ))
        )}
      </div>
    </div>
  </div>
));

const DigitalTwinDashboard = () => {
  const DEFAULT_NEWS = [
    { title: 'SENSEX and Nifty track global cues; FII flows in focus.', detail: 'Live market data.', time: 'LIVE', impact: 'Mid', impact_on_sensex: 'Index tracks global risk sentiment.', reason: 'FII flows drive direction.', sensex_impact_pct: 0.05 },
    { title: 'Indian equity indices — real-time regime radar and breadth live.', detail: 'NeuroCast Digital Twin.', time: 'LIVE', impact: 'Mid', impact_on_sensex: 'Breadth and regime support index.', reason: 'Advances vs declines reflect bias.', sensex_impact_pct: 0.03 },
    { title: 'Budget and policy updates to drive institutional positioning.', detail: 'Macro watch.', time: 'LIVE', impact: 'High', impact_on_sensex: 'Policy impacts SENSEX via flows.', reason: 'Fiscal and monetary news matter.', sensex_impact_pct: -0.08 },
    { title: 'Sector rotation and earnings in focus for index constituents.', detail: 'Live intelligence.', time: 'LIVE', impact: 'Mid', impact_on_sensex: 'Sector moves drive index level.', reason: 'Heavyweights drive short-term moves.', sensex_impact_pct: 0.06 },
    { title: 'RBI rate stance and liquidity to influence banking-heavy SENSEX.', detail: 'Monetary policy.', time: 'LIVE', impact: 'High', impact_on_sensex: 'Rate expectations affect index valuation.', reason: 'Banking has large SENSEX weight.', sensex_impact_pct: -0.05 },
    { title: 'Crude oil and INR volatility weigh on energy and import-sensitive names.', detail: 'Commodity and FX.', time: 'LIVE', impact: 'Mid', impact_on_sensex: 'Oil and rupee impact heavyweights.', reason: 'Energy and autos are index constituents.', sensex_impact_pct: -0.12 },
    { title: 'FII and DII flow data to set near-term direction for indices.', detail: 'Institutional flows.', time: 'LIVE', impact: 'Mid', impact_on_sensex: 'Flows impact liquidity and index level.', reason: 'Net FII/DII buying or selling moves SENSEX.', sensex_impact_pct: 0.09 },
    { title: 'Quarterly results and management commentary in focus for heavyweights.', detail: 'Earnings season.', time: 'LIVE', impact: 'Mid', impact_on_sensex: 'Earnings drive index re-rating.', reason: 'Top names move the index most.', sensex_impact_pct: 0.07 },
    { title: 'Global risk-off or risk-on sentiment to reflect in SENSEX opening.', detail: 'Global cues.', time: 'LIVE', impact: 'Mid', impact_on_sensex: 'Opening gap follows global moves.', reason: 'Indian markets follow Asian and European cues.', sensex_impact_pct: 0.04 },
    { title: 'Nifty VIX and implied volatility signal for index swings.', detail: 'Volatility watch.', time: 'LIVE', impact: 'Mid', impact_on_sensex: 'Higher VIX implies larger index moves.', reason: 'Volatility reflects expected near-term movement.', sensex_impact_pct: -0.03 },
    { title: 'GST and tax collections data to influence macro and index sentiment.', detail: 'Macro data.', time: 'LIVE', impact: 'Mid', impact_on_sensex: 'Strong data supports growth narrative.', reason: 'Macro health drives risk appetite.', sensex_impact_pct: 0.08 },
    { title: 'Heavyweight stocks — Reliance, HDFC, ICICI, TCS — drive index move.', detail: 'Index composition.', time: 'LIVE', impact: 'Mid', impact_on_sensex: 'Top weights have outsized impact.', reason: 'Market-cap weighting means large moves in heavyweights.', sensex_impact_pct: 0.05 },
    { title: 'Monsoon and rural demand outlook for FMCG and auto in SENSEX.', detail: 'Sector outlook.', time: 'LIVE', impact: 'Mid', impact_on_sensex: 'Rural demand affects constituents.', reason: 'FMCG and auto are index members.', sensex_impact_pct: 0.04 },
    { title: 'Geopolitical and supply-chain news to drive sector rotation and index.', detail: 'Risk factors.', time: 'LIVE', impact: 'High', impact_on_sensex: 'Risk events trigger index volatility.', reason: 'Global and local shocks alter sector leadership.', sensex_impact_pct: -0.1 },
    { title: 'Real-time SENSEX and 30 constituents — live prices and news.', detail: 'Market digital twin.', time: 'LIVE', impact: 'Mid', impact_on_sensex: 'Live data keeps index in sync.', reason: 'Continuous feed for decision support.', sensex_impact_pct: 0 },
  ];

  const [marketData, setMarketData] = useState(() => {
    const saved = localStorage.getItem('neurocast_market_state');
    if (saved) {
      try {
        const parsed = JSON.parse(saved);
        const { news: _staleNews, ...rest } = parsed;
        return {
          ...rest,
          news: DEFAULT_NEWS,
          news_updated_at: null,
          news_revision: 0,
          timestamp: 'Cached',
          stock_news: parsed.stock_news || {}
        };
      } catch (e) {}
    }
    
    // ULTRA-ROBUST INITIAL STATE: NEVER SHOW BLANK
    const initialStocks = {};
    SENSEX_COMPANIES.forEach(c => {
      const sym = c.symbol.split('.')[0];
      initialStocks[sym] = {
        price: {
          'RELIANCE': 2715.45, 'TCS': 3842.10, 'HDFCBANK': 1642.35, 'ICICIBANK': 1024.50,
          'INFY': 1532.80, 'BHARTIARTL': 1142.20, 'ITC': 452.15, 'SBIN': 642.30,
          'LT': 3452.10, 'HINDUNILVR': 2432.50, 'KOTAKBANK': 1842.15, 'AXISBANK': 1124.30,
          'ASIANPAINT': 2942.50, 'M&M': 1642.80, 'MARUTI': 10242.15, 'SUNPHARMA': 1242.30,
          'TITAN': 3642.50, 'ULTRACEMCO': 9842.10, 'TATASTEEL': 132.45, 'BAJFINANCE': 7432.15,
          'BAJAJFINSV': 1642.30, 'POWERGRID': 242.15, 'NTPC': 324.50, 'HCLTECH': 1432.10,
          'ADANIENT': 2842.30, 'TECHM': 1242.15, 'ADANIPORTS': 1142.50, 'TRENT': 3842.10,
          'BEL': 184.20, 'JSWSTEEL': 842.15
        }[sym] || 100.0,
        change: 0.45,
        change_percent: 0.12
      };
    });

    return {
      sensex: 81857.48,
      change: 124.50,
      changePercent: 0.15,
      regime: 'Bull',
      probs: [0.72, 0.12, 0.04, 0.12],
      timestamp: new Date().toLocaleTimeString(),
      stocks: initialStocks,
      breadth: { advances: 18, declines: 12, unchanged: 0 },
      sectors: { "IT": 1.2, "Banking": 0.8, "Energy": 0.5, "FMCG": -0.2 },
      whatIf: {},
      ifCases: Array(12).fill(0).map((_, i) => ({
        id: `NIC-${i}`,
        condition: "Neural Engine Initializing...",
        consequence: "Establishing real-time synthesis...",
        projected_impact: "+0.00%",
        confidence: "99.9%"
      })),
      ifCasesRefreshedAt: null,
      precision: 1.0,
      predictionMeta: null,
      stock_news: {},
      news_revision: 0,
      news_updated_at: null,
      news: [
        { title: "SENSEX and Nifty track global cues; FII flows in focus.", detail: "Live market data.", time: "LIVE", impact: "Mid", impact_on_sensex: "Index tracks global risk sentiment.", reason: "FII flows drive direction." },
        { title: "Indian equity indices — real-time regime radar live.", detail: "NeuroCast Digital Twin.", time: "LIVE", impact: "Mid", impact_on_sensex: "Breadth and regime support index.", reason: "Advances vs declines reflect bias." },
        { title: "Budget and policy updates to drive institutional positioning.", detail: "Macro watch.", time: "LIVE", impact: "High", impact_on_sensex: "Policy impacts SENSEX via flows.", reason: "Fiscal and monetary news matter." },
      ]
    };
  });

  // Initial hydration from REST API — fast, so news and prices show immediately
  useEffect(() => {
    let cancelled = false;
    const hydrate = async () => {
      try {
        const res = await fetch(`${API_BASE}/state`, { signal: AbortSignal.timeout(8000) });
        if (cancelled || !res.ok) return;
        const data = await res.json();
        if (cancelled) return;
        setMarketData(prev => ({
          ...prev,
          ...data,
          news: (data.news && data.news.length > 0) ? data.news : prev.news,
          news_updated_at: data.news_updated_at ?? prev.news_updated_at,
          news_revision: typeof data.news_revision === 'number' ? data.news_revision : (prev.news_revision ?? 0),
          ifCases: data.if_cases ?? prev.ifCases,
          ifCasesRefreshedAt: data.if_cases_refreshed_at ?? prev.ifCasesRefreshedAt,
          predictionMeta: data.prediction_meta ?? prev.predictionMeta,
          precision: typeof data.precision === 'number' ? data.precision : prev.precision,
          timestamp: new Date().toLocaleTimeString([], { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' })
        }));
      } catch (e) {
        if (!cancelled) console.warn("Initial hydration failed, relying on cache/WS", e);
      }
    };
    hydrate();
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    const pullNews = async () => {
      try {
        const res = await fetch(`${API_BASE}/state`, { signal: AbortSignal.timeout(12000) });
        if (!res.ok) return;
        const data = await res.json();
        if (!data.news || !data.news.length) return;
        setMarketData((prev) => ({
          ...prev,
          news: data.news,
          news_updated_at: data.news_updated_at ?? prev.news_updated_at,
          news_revision: typeof data.news_revision === 'number' ? data.news_revision : (prev.news_revision ?? 0)
        }));
      } catch (_) {}
    };
    const id = setInterval(pullNews, 20000);
    pullNews();
    return () => clearInterval(id);
  }, []);

  const [historicalData, setHistoricalData] = useState([]);
  const [selectedStock, setSelectedStock] = useState(null);
  const [timeframe, setTimeframe] = useState('1D');
  const [showForecast, setShowForecast] = useState(false);
  const [showIndicators, setShowIndicators] = useState(false);

  const lastUpdateRef = useRef(0);
  const historyCache = useRef({});
  const historyRequestIdRef = useRef(0);
  const historyAbortRef = useRef(null);
  const historyViewKeyRef = useRef('');
  const timeframeRef = useRef(timeframe);
  const selectedStockRef = useRef(selectedStock);
  const liveChartThrottleRef = useRef(0);

  useEffect(() => {
    timeframeRef.current = timeframe;
  }, [timeframe]);
  useEffect(() => {
    selectedStockRef.current = selectedStock;
  }, [selectedStock]);

  // CONSOLIDATED REAL-TIME MOVEMENT — smooth 1D: coalesce rapid ticks; align with backend ~4 Hz.
  const isMarketOpen = marketData.status && marketData.status.includes('Open');
  useEffect(() => {
    if (timeframe !== '1D' || !historicalData.length) return;
    if (!isMarketOpen) return;

    const symbol = selectedStock ? selectedStock.symbol.split('.')[0] : '^BSESN';
    const raw = selectedStock ? marketData.stocks[symbol]?.price : marketData.sensex;
    if (raw == null || raw === 0) return;

    const currentPrice = Math.round(Number(raw) * 100) / 100;
    const t = typeof performance !== 'undefined' ? performance.now() : Date.now();
    if (t - liveChartThrottleRef.current < 100) return;
    liveChartThrottleRef.current = t;

    setHistoricalData((prev) => {
      if (!prev.length) return prev;
      const lastPoint = prev[prev.length - 1];
      const now = new Date();
      const lastTime = new Date(lastPoint.time);
      const updated = [...prev];
      updated[updated.length - 1] = { ...lastPoint, price: currentPrice };
      // One new time bucket every 8s — stable intraday shape; tail still tracks live price.
      if (now.getTime() - lastTime.getTime() > 8000) {
        return [...updated, { time: now.toISOString(), price: currentPrice }];
      }
      return updated;
    });
  }, [
    marketData.sensex,
    marketData.stocks,
    selectedStock,
    timeframe,
    isMarketOpen,
    historicalData.length,
  ]);

  // High-performance state tracking
  const [searchQuery, setSearchQuery] = useState('');
  const [isLoadingHistory, setIsLoadingHistoricalData] = useState(false);
  const [activeTab, setActiveTab] = useState('chart');

  // PRE-FETCH ENGINE
  const prefetchData = React.useCallback(async (symbol) => {
    const commonPeriods = ['1d', '5d', '1mo', '1y'];
    for (const period of commonPeriods) {
      const cacheKey = `${symbol}_${period}`;
      if (!historyCache.current[cacheKey]) {
        fetch(`${API_BASE}/history/${symbol}/${period}`)
          .then(res => res.json())
          .then(data => {
            if (data && data.data) saveToPersistentCache(cacheKey, data.data);
          }).catch(() => {});
      }
    }
  }, []);

  // Chatbot State
  const [chatInput, setChatInput] = useState('');
  const [chatMessages, setChatMessages] = useState([
    { role: 'bot', content: "### 🧠 NeuroCast AI Predictive Hub\nI am the Groq-powered NeuroCast AI. Ask any **What-If** scenario (e.g. *What if RBI cuts rates by 25bps?*) and I’ll return a **detailed report**: **Impact on SENSEX**, **estimated magnitude (%)**, and **why** — using live market data. Lightning-fast answers." }
  ]);
  const [isChatLoading, setIsChatLoading] = useState(false);
  const chatEndRef = useRef(null);

  const scrollToBottom = () => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [chatMessages]);

  const handleChatSubmit = React.useCallback(async (e) => {
    if (e) e.preventDefault();
    if (!chatInput.trim() || isChatLoading) return;

    const userMsg = chatInput.trim();
    setChatInput('');
    setChatMessages(prev => [...prev, { role: 'user', content: userMsg }, { role: 'bot', content: '' }]);
    setIsChatLoading(true);

    try {
      const response = await fetch(`${API_BASE}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: userMsg }),
      });
      if (!response.ok) throw new Error(response.statusText);

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let accumulated = '';
      let buffer = '';

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split('\n\n');
        buffer = events.pop() ?? '';
        for (const event of events) {
          const line = event.split('\n').find(l => l.startsWith('data: '));
          if (!line) continue;
          try {
            const data = JSON.parse(line.slice(6));
            if (data.response) {
              accumulated += data.response;
              setChatMessages(prev => {
                const others = prev.slice(0, -1);
                return [...others, { role: 'bot', content: accumulated }];
              });
            }
          } catch (_) {}
        }
      }
      if (buffer.trim()) {
        const line = buffer.split('\n').find(l => l.startsWith('data: '));
        if (line) {
          try {
            const data = JSON.parse(line.slice(6));
            if (data.response) accumulated += data.response;
          } catch (_) {}
          setChatMessages(prev => {
            const others = prev.slice(0, -1);
            return [...others, { role: 'bot', content: accumulated }];
          });
        }
      }
    } catch (err) {
      const msg = err?.message || 'Neural sync failed.';
      setChatMessages(prev => [...prev.slice(0, -1), { role: 'bot', content: `### ❌ Error\n${msg}. Ensure backend is running and GROQ_API_KEY is set.` }]);
    } finally {
      setIsChatLoading(false);
    }
  }, [chatInput, isChatLoading]);

  const clearChat = React.useCallback(() => {
    setChatMessages([{ 
      role: 'bot', 
      content: "### 🧠 NeuroCast AI Predictive Hub\nI am the Groq-powered NeuroCast AI. Ask any What-If scenario for a detailed report: Impact on SENSEX, magnitude (%), and why — using live data." 
    }]);
  }, []);

  const timeframes = [
    { label: '1D', value: '1d' },
    { label: '5D', value: '5d' },
    { label: '1M', value: '1mo' },
    { label: '3M', value: '3mo' },
    { label: '6M', value: '6mo' },
    { label: '1Y', value: '1y' },
    { label: '5Y', value: '5y' },
    { label: '10Y', value: '10y' },
  ];

  useEffect(() => {
    const saved = localStorage.getItem('neurocast_history_cache');
    if (saved) {
      try {
        const parsed = JSON.parse(saved);
        const now = Date.now();
        const filtered = {};
        
        // CHECK FOR NEW DAY: If cache is from a previous date, clear it for fresh budget data
        const cacheDate = Object.values(parsed)[0]?.timestamp;
        const isNewDay = cacheDate && new Date(cacheDate).toDateString() !== new Date().toDateString();
        
        if (!isNewDay) {
          Object.keys(parsed).forEach(k => {
            if (now - parsed[k].timestamp < 1800000) filtered[k] = parsed[k];
          });
          historyCache.current = filtered;
        } else {
          localStorage.removeItem('neurocast_history_cache');
        }
      } catch (e) {}
    }
  }, []);

  const saveToPersistentCache = (key, data) => {
    historyCache.current[key] = { data, timestamp: Date.now() };
    const toSave = {};
    Object.keys(historyCache.current).forEach(k => {
      toSave[k] = historyCache.current[k];
    });
    localStorage.setItem('neurocast_history_cache', JSON.stringify(toSave));
  };

  const fetchHistory = async (symbol, period) => {
    const sym = symbol || '^BSESN';
    const targetSymbol = encodeURIComponent(sym);
    const cacheKey = `${sym}_${period}`;
    historyViewKeyRef.current = cacheKey;
    const now = Date.now();
    historyRequestIdRef.current += 1;
    const requestId = historyRequestIdRef.current;
    historyAbortRef.current?.abort();
    const ac = new AbortController();
    historyAbortRef.current = ac;

    const applyIfCurrent = (rows) => {
      if (requestId !== historyRequestIdRef.current) return;
      if (rows && rows.length) setHistoricalData(rows);
    };

    // VALIDATE CACHE DATE: If today is a new date, purge old 1d/5d caches
    if (historyCache.current[cacheKey]) {
      const cached = historyCache.current[cacheKey];
      const isShortPeriod = period === '1d' || period === '5d';
      const isSameDay = new Date(cached.timestamp).toDateString() === new Date().toDateString();

      if (!isShortPeriod || isSameDay) {
        applyIfCurrent(cached.data);
        setIsLoadingHistoricalData(false);
        if (now - cached.timestamp > 300000) {
          fetch(`${API_BASE}/history/${targetSymbol}/${period}`, { signal: ac.signal })
            .then((res) => res.json())
            .then((data) => {
              if (requestId !== historyRequestIdRef.current || historyViewKeyRef.current !== cacheKey) return;
              if (data && data.data) {
                saveToPersistentCache(cacheKey, data.data);
                applyIfCurrent(data.data);
              }
            })
            .catch((e) => {
              if (e?.name !== 'AbortError') { /* ignore */ }
            });
        }
        return;
      }
      delete historyCache.current[cacheKey];
    }

    try {
      setIsLoadingHistoricalData(true);
      const response = await fetch(`${API_BASE}/history/${targetSymbol}/${period}`, { signal: ac.signal });
      if (response.ok) {
        const data = await response.json();
        if (data && data.data) {
          saveToPersistentCache(cacheKey, data.data);
          applyIfCurrent(data.data);
        }
      }
    } catch (e) {
      if (e?.name !== 'AbortError') { /* network error */ }
    } finally {
      if (requestId === historyRequestIdRef.current) setIsLoadingHistoricalData(false);
    }
  };

  useEffect(() => {
    const symbol = selectedStock ? selectedStock.symbol : '^BSESN';
    const period = timeframes.find(t => t.label === timeframe)?.value || '1d';
    fetchHistory(symbol, period);
  }, [selectedStock, timeframe]);

  useEffect(() => {
    const initData = async () => {
      try {
        const symbolsList = ['^BSESN', ...SENSEX_COMPANIES.map(c => c.symbol)];
        const symbolsParam = encodeURIComponent(symbolsList.join(','));
        const periods = ['1d', '1mo'];
        for (const p of periods) {
          const response = await fetch(`${API_BASE}/history/batch/${p}?tickers=${symbolsParam}`);
          if (response.ok) {
            const batchData = await response.json();
            Object.entries(batchData).forEach(([symbol, hist]) => {
              const cacheKey = `${symbol}_${p}`;
              if (hist && hist.data) saveToPersistentCache(cacheKey, hist.data);
            });
            if (p === '1d' && batchData['^BSESN']?.data && timeframeRef.current === '1D' && !selectedStockRef.current) {
              setHistoricalData(batchData['^BSESN'].data);
            }
          }
        }
      } catch (e) {
        console.error("Batch pre-fetch failed", e);
      }
    };
    initData();
    const interval = setInterval(initData, 300000); 
    return () => clearInterval(interval);
  }, []); 

  useEffect(() => {
    let ws = null;
    let pollInterval = null;
    let retryCount = 0;
    const maxWsRetries = 3;
    let isPolledFallbackActive = false;

    const startPollingFallback = () => {
      if (isPolledFallbackActive) return;
      isPolledFallbackActive = true;
      console.log("WebSocket connection unavailable. Activating real-time HTTP polling fallback (3s interval).");
      
      const poll = async () => {
        try {
          const res = await fetch(`${API_BASE}/state`);
          if (!res.ok) return;
          const data = await res.json();
          updateMarketState(data, false);
        } catch (e) {
          console.warn("Polling fallback tick failed:", e);
        }
      };
      
      poll();
      pollInterval = setInterval(poll, 3000);
    };

    const updateMarketState = (data, isInitial) => {
      setMarketData((prev) => {
        const samePrice = data.sensex?.price === prev.sensex;
        const sameNewsRev =
          typeof data.news_revision === 'number' &&
          data.news_revision === (prev.news_revision ?? 0);
        const sym = selectedStockRef.current?.symbol?.split('.')[0];
        let stockPriceChanged = false;
        if (sym && data.stocks && prev.stocks) {
          const a = prev.stocks[sym]?.price;
          const b = data.stocks[sym]?.price;
          stockPriceChanged = a !== b && (a !== undefined || b !== undefined);
        }
        const sameIfCasesAt =
          (data.if_cases_refreshed_at || '') === (prev.ifCasesRefreshedAt || '');
        if (!isInitial && samePrice && sameNewsRev && !stockPriceChanged && sameIfCasesAt) return prev;
        const newState = {
          ...prev,
          sensex: data.sensex?.price !== undefined ? data.sensex.price : prev.sensex,
          sensex_forecast: data.sensex?.forecast || (isInitial ? data.sensex?.forecast : prev.sensex_forecast),
          change: data.sensex?.change !== undefined ? data.sensex.change : prev.change,
          changePercent: data.sensex?.change_percent !== undefined ? data.sensex.change_percent : prev.changePercent,
          regime: data.regime || prev.regime,
          probs: data.regime_probs || (isInitial ? data.probs : prev.probs),
          timestamp: new Date().toLocaleTimeString([], { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' }),
          stocks: data.stocks || prev.stocks,
          breadth: data.market_breadth || (isInitial ? data.breadth : prev.breadth),
          sectors: data.sectors || data.sector_performance || (isInitial ? data.sectors : prev.sectors) || {},
          status: data.status || data.market_status || (isInitial ? data.status : prev.status),
          news: (data.news && data.news.length > 0) ? data.news : prev.news,
          news_updated_at: data.news_updated_at !== undefined ? data.news_updated_at : prev.news_updated_at,
          news_revision: typeof data.news_revision === 'number' ? data.news_revision : (prev.news_revision ?? 0),
          stock_news: data.stock_news || prev.stock_news,
          sentiment: data.sentiment !== undefined ? data.sentiment : prev.sentiment,
          shiftProb: data.shift_prob !== undefined ? data.shift_prob : prev.shiftProb,
          ifCases: data.if_cases !== undefined ? data.if_cases : prev.ifCases,
          ifCasesRefreshedAt: data.if_cases_refreshed_at ?? prev.ifCasesRefreshedAt,
          predictionMeta: data.prediction_meta !== undefined ? data.prediction_meta : prev.predictionMeta,
          precision: data.precision !== undefined ? data.precision : prev.precision
        };
        const { news: _omitNews, ...toPersist } = newState;
        localStorage.setItem('neurocast_market_state', JSON.stringify(toPersist));
        return newState;
      });
    };

    const connectWS = () => {
      if (retryCount >= maxWsRetries) {
        startPollingFallback();
        return;
      }
      
      try {
        const url = wsUpdatesUrl();
        if (url.includes('vercel.app') || window.location.hostname.includes('vercel.app')) {
          startPollingFallback();
          return;
        }

        ws = new WebSocket(url);
        
        ws.onopen = () => {
          retryCount = 0;
          if (isPolledFallbackActive) {
            clearInterval(pollInterval);
            isPolledFallbackActive = false;
          }
        };

        ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            updateMarketState(data, data.type === 'initial_sync');
          } catch (err) {
            console.error("Neural Sync Error:", err);
          }
        };

        ws.onerror = () => {
          retryCount += 1;
        };

        ws.onclose = () => {
          ws = null;
          retryCount += 1;
          setTimeout(connectWS, Math.min(10000, retryCount * 2000));
        };
      } catch (e) {
        retryCount += 1;
        setTimeout(connectWS, Math.min(10000, retryCount * 2000));
      }
    };

    connectWS();
    return () => {
      if (ws) ws.close();
      if (pollInterval) clearInterval(pollInterval);
    };
  }, []);


  const companies = useMemo(() => {
    return SENSEX_COMPANIES.filter(c => 
      c.symbol.toLowerCase().includes(searchQuery.toLowerCase()) || 
      c.name.toLowerCase().includes(searchQuery.toLowerCase())
    ).map(base => {
      const shortSymbol = base.symbol.split('.')[0];
      const live = marketData.stocks[shortSymbol];
      const fallbackPrice = {
        'RELIANCE': 2715.45, 'TCS': 3842.10, 'HDFCBANK': 1642.35, 'ICICIBANK': 1024.50,
        'INFY': 1532.80, 'BHARTIARTL': 1142.20, 'ITC': 452.15, 'SBIN': 642.30,
        'LT': 3452.10, 'HINDUNILVR': 2432.50, 'KOTAKBANK': 1842.15, 'AXISBANK': 1124.30,
        'ASIANPAINT': 2942.50, 'M&M': 1642.80, 'MARUTI': 10242.15, 'SUNPHARMA': 1242.30,
        'TITAN': 3642.50, 'ULTRACEMCO': 9842.10, 'TATASTEEL': 132.45, 'BAJFINANCE': 7432.15,
        'BAJAJFINSV': 1642.30, 'POWERGRID': 242.15, 'NTPC': 324.50, 'HCLTECH': 1432.10,
        'ADANIENT': 2842.30, 'TECHM': 1242.15, 'ADANIPORTS': 1142.50, 'TRENT': 3842.10,
        'BEL': 184.20, 'JSWSTEEL': 842.15
      }[shortSymbol] || 100.00;
      return {
        ...base,
        price: live?.price || fallbackPrice,
        change: live?.change_percent ?? 0,
        absChange: live?.change ?? 0
      };
    }).sort((a, b) => Math.abs(b.change || 0) - Math.abs(a.change || 0));
  }, [marketData.stocks, searchQuery]);

  const currentSelectionData = useMemo(() => {
    if (!selectedStock) return { price: marketData.sensex || 81857.48, change: marketData.changePercent || 0, absChange: marketData.change || 0, forecast: marketData.sensex_forecast || [] };
    const shortSymbol = selectedStock.symbol.split('.')[0];
    const live = marketData.stocks[shortSymbol];
    return {
      price: live?.price || selectedStock.price || 0,
      change: live?.change_percent ?? selectedStock.change ?? 0,
      absChange: live?.change ?? selectedStock.absChange ?? 0,
      forecast: live?.forecast ?? []
    };
  }, [selectedStock, marketData]);

  const chartInstanceKey = useMemo(() => {
    const sym = selectedStock?.symbol ?? '^BSESN';
    const t0 = historicalData[0]?.time ?? '';
    const t1 = historicalData[historicalData.length - 1]?.time ?? '';
    return `${sym}-${timeframe}-${historicalData.length}-${t0}-${t1}`;
  }, [selectedStock, timeframe, historicalData]);

  const getLogoUrl = (symbol) => {
    const s = symbol.split('.')[0].toUpperCase();
    if (s === '^BSESN') return 'https://companieslogo.com/img/orig/BSESN-00000000.png';
    const colors = ['2563eb', '7c3aed', 'db2777', 'ea580c', '16a34a', '0891b2', '4f46e5', '9333ea', 'c026d3', 'e11d48'];
    const colorIndex = s.charCodeAt(0) % colors.length;
    return `https://ui-avatars.com/api/?name=${s[0]}&background=${colors[colorIndex]}&color=fff&bold=true&font-size=0.5&rounded=true`;
  };

  return (
    <div className="min-h-screen min-w-0 bg-transparent text-slate-900 font-sans selection:bg-blue-100 overflow-x-hidden">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-[100] px-6 py-3 shadow-sm">
        <div className="max-w-[1800px] mx-auto flex items-center justify-between">
          <div className="flex items-center gap-8">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-blue-600 rounded-xl flex items-center justify-center shadow-lg shadow-blue-200">
                <span className="text-white font-black text-xl">N</span>
              </div>
              <div>
                <h1 className="text-lg font-black tracking-tight leading-none">NeuroCast <span className="text-blue-600">DT</span></h1>
                <p className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mt-1">Market Digital Twin</p>
              </div>
            </div>
            <div className="h-10 w-[1px] bg-slate-100"></div>
            <div className="flex items-center gap-6">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-black text-slate-400 uppercase tracking-wider">SENSEX Index</span>
                  <span className={`px-1.5 py-0.5 rounded text-[9px] font-black uppercase ${marketData.status && marketData.status.includes('Open') ? 'bg-emerald-50 text-emerald-600' : 'bg-rose-50 text-rose-600'}`}>
                    {marketData.status || 'Live'}
                  </span>
                </div>
                <div className="flex items-baseline gap-3 mt-0.5">
                  <span className="text-2xl font-black tracking-tighter tabular-nums">₹{marketData.sensex ? marketData.sensex.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2}) : '81,857.48'}</span>
                  <span className={`text-sm font-bold tabular-nums ${marketData.changePercent >= 0 ? 'text-emerald-500' : 'text-rose-500'}`}>
                    {marketData.changePercent >= 0 ? '▲' : '▼'} {Math.abs(marketData.change || 0).toFixed(2)} ({Math.abs(marketData.changePercent || 0).toFixed(3)}%)
                  </span>
                </div>
              </div>
            </div>
          </div>
          <div className="flex items-center gap-8">
            <button 
              onClick={() => {
                localStorage.removeItem('neurocast_market_state');
                localStorage.removeItem('neurocast_history_cache');
                window.location.reload();
              }}
              className="px-4 py-2 bg-slate-100 hover:bg-blue-50 text-slate-500 hover:text-blue-600 rounded-xl text-[10px] font-black uppercase transition-all border border-slate-200 flex items-center gap-2"
            >
              <div className="w-2 h-2 rounded-full bg-blue-500 animate-ping"></div>
              Neural Hard Reset
            </button>
            <div className="text-right border-r border-slate-100 pr-8">
              <p className="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-1">Active Regime</p>
              <div className="flex items-center justify-end gap-2">
                <div className={`w-2 h-2 rounded-full ${marketData.regime === 'Bull' ? 'bg-emerald-500' : marketData.regime === 'Bear' ? 'bg-rose-500' : marketData.regime === 'Crash' ? 'bg-black animate-ping' : 'bg-amber-500'}`}></div>
                <span className={`text-xs font-black uppercase ${marketData.regime === 'Crash' ? 'text-rose-600' : 'text-slate-700'}`}>{marketData.regime}</span>
              </div>
            </div>
            <div className="text-right">
              <p className="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-1">Market Breadth</p>
              <div className="flex gap-3">
                <div className="flex items-center gap-1.5">
                  <div className="w-1.5 h-1.5 rounded-full bg-emerald-500"></div>
                  <span className="text-xs font-black text-slate-700">{marketData.breadth.advances}</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <div className="w-1.5 h-1.5 rounded-full bg-rose-500"></div>
                  <span className="text-xs font-black text-slate-700">{marketData.breadth.declines}</span>
                </div>
              </div>
            </div>
            <div className="text-right border-l border-slate-100 pl-8">
              <p className="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-1">Last Update</p>
              <p className="text-xs font-black text-slate-700 tabular-nums">{marketData.timestamp} IST</p>
            </div>
          </div>
        </div>
      </header>

      <div className="bg-blue-600 py-1.5 overflow-hidden whitespace-nowrap relative">
        <div className="flex items-center gap-8 animate-marquee">
          {(() => {
            const newsList = (marketData.news && marketData.news.length > 0) ? marketData.news : DEFAULT_NEWS;
            return [...newsList, ...newsList].map((news, i) => (
              <div key={i} className="inline-flex items-center gap-3 px-4">
                <span className={`px-1.5 py-0.5 rounded text-[8px] font-black uppercase ${news.impact === 'High' ? 'bg-rose-500 text-white' : 'bg-blue-400 text-white'}`}>
                  {news.impact === 'High' ? 'HIGH IMPACT' : 'NEWS'}
                </span>
                <span className="text-[11px] font-black text-white uppercase tracking-wider">{news.title || 'Live update'}</span>
                <span className="w-1.5 h-1.5 bg-blue-300 rounded-full"></span>
              </div>
            ));
          })()}
        </div>
        <style dangerouslySetInnerHTML={{ __html: `
          @keyframes marquee { 0% { transform: translateX(0); } 100% { transform: translateX(-50%); } }
          .animate-marquee { display: inline-flex; animation: marquee 150s linear infinite; }
          .animate-marquee:hover { animation-play-state: paused; }
        `}} />
      </div>

      <main className="max-w-[1800px] mx-auto p-6 grid grid-cols-12 gap-6">
        <aside className="col-span-3 flex flex-col gap-6">
          <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden flex flex-col h-[calc(100vh-140px)]">
            <div className="p-5 border-b border-slate-100 bg-slate-50/50">
              <div className="flex justify-between items-center mb-4">
                <h2 className="text-xs font-black text-slate-400 uppercase tracking-widest">SENSEX Constituents</h2>
                <span className="px-2 py-1 bg-white border border-slate-200 rounded-lg text-[9px] font-black text-slate-500 uppercase">30 Stocks</span>
              </div>
              <div className="relative group">
                <input 
                  type="text" placeholder="Search market physics..." value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full bg-white border border-slate-200 rounded-2xl px-4 py-3 text-xs font-bold focus:outline-none focus:ring-4 focus:ring-blue-500/5 focus:border-blue-500/20 transition-all shadow-sm group-hover:shadow-md"
                />
                <div className="absolute right-4 top-1/2 -translate-y-1/2 opacity-20 group-hover:opacity-40 transition-opacity">
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="3" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path></svg>
                </div>
              </div>
            </div>
            <div className="flex-1 overflow-y-auto custom-scrollbar p-2">
              <button 
                onClick={() => setSelectedStock(null)}
                onMouseEnter={() => prefetchData('^BSESN')}
                className={`w-full flex items-center justify-between p-3.5 rounded-2xl transition-all mb-1 ${!selectedStock ? 'bg-blue-600 text-white shadow-lg shadow-blue-200' : 'hover:bg-slate-50'}`}
              >
                <div className="flex items-center gap-3">
                  <div className={`w-9 h-9 rounded-xl flex items-center justify-center overflow-hidden bg-white border border-slate-100 p-1.5 ${!selectedStock ? 'ring-2 ring-white/50' : ''}`}>
                    <img src={getLogoUrl('^BSESN')} alt="SENSEX" className="w-full h-full object-contain" loading="lazy" />
                  </div>
                  <div className="text-left">
                    <p className="text-xs font-black leading-none mb-1">SENSEX</p>
                    <p className={`text-[9px] font-bold uppercase tracking-tighter ${!selectedStock ? 'text-blue-100' : 'text-slate-400'}`}>Market Index</p>
                  </div>
                </div>
                <div className="text-right">
                  <p className="text-xs font-black leading-none mb-1 tabular-nums">{marketData.sensex ? `₹${marketData.sensex.toLocaleString(undefined, {minimumFractionDigits: 2})}` : 'Loading...'}</p>
                  <p className={`text-[10px] font-black tabular-nums ${!selectedStock ? 'text-blue-100' : marketData.change >= 0 ? 'text-emerald-500' : 'text-rose-500'}`}>{marketData.change >= 0 ? '+' : ''}{marketData.changePercent.toFixed(3)}%</p>
                </div>
              </button>
              <div className="h-2 border-b border-slate-100 mb-2"></div>
              {companies.map((stock) => (
                <button 
                  key={stock.symbol} onClick={() => setSelectedStock(stock)} onMouseEnter={() => prefetchData(stock.symbol)}
                  className={`w-full flex items-center justify-between p-3.5 rounded-2xl transition-all mb-1 ${selectedStock?.symbol === stock.symbol ? 'bg-blue-600 text-white shadow-lg shadow-blue-200' : 'hover:bg-slate-50'}`}
                >
                  <div className="flex items-center gap-3">
                  <div className={`w-9 h-9 rounded-xl flex items-center justify-center overflow-hidden bg-white border border-slate-100 p-1.5 ${selectedStock?.symbol === stock.symbol ? 'ring-2 ring-white/50' : ''}`}>
                    <img src={getLogoUrl(stock.symbol)} alt={stock.symbol} className="w-full h-full object-contain" loading="lazy" />
                  </div>
                    <div className="text-left">
                      <p className="text-xs font-black leading-none mb-1">{stock.symbol.split('.')[0]}</p>
                      <p className={`text-[9px] font-bold uppercase tracking-tighter ${selectedStock?.symbol === stock.symbol ? 'text-blue-100' : 'text-slate-400'}`}>{stock.sector}</p>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-xs font-black leading-none mb-1 tabular-nums">{stock.price ? `₹${stock.price.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}` : '...'}</p>
                    <p className={`text-[10px] font-black tabular-nums ${selectedStock?.symbol === stock.symbol ? 'text-blue-100' : stock.change >= 0 ? 'text-emerald-500' : 'text-rose-500'}`}>{stock.change >= 0 ? '+' : ''}{stock.change.toFixed(3)}%</p>
                  </div>
                </button>
              ))}
            </div>
          </div>
        </aside>

        <section className="col-span-6 flex flex-col gap-6">
          <div className="bg-white rounded-[2rem] border border-slate-200 shadow-sm p-6 overflow-hidden">
            <div className="flex justify-between items-start mb-6 gap-4">
              <div className="flex-1">
                <div className="flex items-center gap-3 mb-1 flex-wrap">
                  <h2 className="text-xl font-black tracking-tight">{selectedStock ? selectedStock.symbol.split('.')[0] : 'SENSEX INDEX'}</h2>
                  <div className="flex items-baseline gap-2">
                    <span className="text-base font-bold tabular-nums">{currentSelectionData.price ? `₹${currentSelectionData.price.toLocaleString(undefined, {minimumFractionDigits: 2})}` : 'Loading Price...'}</span>
                    <span className={`text-[10px] font-bold tabular-nums ${currentSelectionData.change >= 0 ? 'text-emerald-500' : 'text-rose-500'}`}>{currentSelectionData.change >= 0 ? '▲' : '▼'} {Math.abs(currentSelectionData.absChange).toFixed(2)} ({currentSelectionData.change.toFixed(3)}%)</span>
                  </div>
                  <div className="flex items-center gap-2">
                    {selectedStock && <span className="px-1.5 py-0.5 bg-slate-100 text-slate-500 text-[8px] font-black rounded uppercase tracking-widest">{selectedStock.sector}</span>}
                    <button 
                      onClick={() => setShowForecast(!showForecast)}
                      className={`px-2 py-1 rounded text-[8px] font-black uppercase transition-all flex items-center gap-1.5 ${showForecast ? 'bg-blue-600 text-white shadow-lg shadow-blue-100' : 'bg-slate-100 text-slate-400 hover:bg-slate-200'}`}
                    >
                      {showForecast && (!currentSelectionData.forecast || currentSelectionData.forecast.length === 0) ? (
                        <div className="w-2 h-2 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                      ) : (
                        <Sparkles size={10} />
                      )}
                      {showForecast ? 'Forecast Active' : 'Enable Forecast'}
                    </button>
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <div className="flex items-center gap-1.5 px-2 py-1 bg-emerald-50 text-emerald-600 rounded-lg border border-emerald-100">
                    <div className="w-1 h-1 rounded-full bg-emerald-600 animate-pulse"></div>
                    <span className="text-[8px] font-black uppercase tracking-widest">Live Terminal</span>
                  </div>
                </div>
              </div>
              <div className="flex flex-wrap gap-1 bg-slate-100/50 p-1 rounded-xl border border-slate-200 ml-4 shrink-0 justify-end max-w-[320px]">
                {timeframes.map(t => (
                  <button 
                    key={t.label} onClick={() => setTimeframe(t.label)}
                    className={`px-2.5 py-1 rounded-lg text-[9px] font-black transition-all ${timeframe === t.label ? 'bg-white text-blue-600 shadow-sm border border-slate-200' : 'text-slate-400 hover:text-slate-600'}`}
                  >
                    {t.label}
                  </button>
                ))}
              </div>
            </div>
            <div className="h-[420px] w-full relative">
              <div className="absolute left-0 top-0 bottom-0 w-10 flex flex-col items-center gap-4 pt-4 z-20 border-r border-slate-100 bg-white/50 backdrop-blur-sm rounded-l-3xl">
                {['line', 'rect', 'text', 'measure'].map(tool => (
                  <button 
                    key={tool} onClick={() => setShowIndicators(!showIndicators)}
                    className={`w-7 h-7 flex items-center justify-center rounded-lg hover:bg-white hover:shadow-sm transition-all ${showIndicators ? 'text-blue-600 bg-white' : 'text-slate-400'}`}
                  >
                    <div className="w-4 h-4 border-2 border-current rounded-sm opacity-60"></div>
                  </button>
                ))}
              </div>
              <div className="w-full h-full relative pl-10">
                <SupremeChart
                  historicalData={historicalData} currentSelectionData={currentSelectionData}
                  timeframe={timeframe} showForecast={showForecast}
                  isMarketClosed={marketData.status && marketData.status.includes('Closed')}
                  chartInstanceKey={chartInstanceKey}
                />
              </div>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-6">
            <div className="bg-white rounded-[2rem] border border-slate-200 p-6 flex flex-col items-center justify-center shadow-sm min-h-[260px]">
              <RadarChart data={marketData.probs} />
            </div>
            <div className="bg-[#0F172A] border border-blue-500/20 rounded-[2rem] p-7 shadow-2xl relative overflow-hidden group min-h-[260px] flex flex-col justify-center">
              <div className="absolute top-0 right-0 w-24 h-24 bg-blue-600/10 blur-3xl"></div>
              <div className="relative z-10">
                <div className="flex justify-between items-center mb-5">
                  <div className="flex items-center gap-2">
                    <div className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-pulse shadow-[0_0_8px_rgba(37,99,235,1)]"></div>
                    <span className="text-[10px] font-black text-slate-400 uppercase tracking-[0.25em]">Sentiment Optima</span>
                  </div>
                  <span className="px-2 py-0.5 bg-blue-500/10 text-blue-400 rounded-lg text-[7px] font-black uppercase border border-blue-500/20 tracking-tighter" title={marketData.predictionMeta?.disclaimer || ''}>
                  {marketData.predictionMeta?.engine === 'neurocast_dt' ? 'NeuroCast twin' : 'Live blend'} · {(typeof marketData.precision === 'number' ? marketData.precision * 100 : 84).toFixed(0)}% calib
                </span>
                </div>
                <div className="flex justify-between items-end mb-5">
                  <span className="text-3xl font-black text-white tracking-tighter tabular-nums">{marketData.sentiment >= 0 ? '+' : ''}{marketData.sentiment?.toFixed(8)}</span>
                  <div className="text-right">
                    <span className="text-[9px] font-black text-emerald-400 uppercase tracking-widest block">Bullish</span>
                    <span className="text-[7px] font-bold text-slate-500 uppercase">Locked</span>
                  </div>
                </div>
                <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden flex p-[2px] border border-white/5">
                  <div 
                    className="h-full bg-gradient-to-r from-blue-600 via-indigo-500 to-emerald-500 rounded-full shadow-[0_0_10px_rgba(16,185,129,0.4)] transition-all duration-1000"
                    style={{ width: `${Math.min(Math.abs(marketData.sentiment || 0) * 100, 100)}%` }}
                  ></div>
                </div>
                <div className="grid grid-cols-3 mt-3">
                   <span className="text-[7px] font-black text-slate-600 uppercase text-left tracking-tighter">Panic</span>
                   <span className="text-[7px] font-black text-blue-500/50 uppercase text-center tracking-tighter">Equilibrium</span>
                   <span className="text-[7px] font-black text-emerald-500/80 uppercase text-right tracking-tighter">Greed</span>
                </div>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-8 mt-6">
            <IfCaseHub ifCases={marketData.ifCases} ifCasesRefreshedAt={marketData.ifCasesRefreshedAt} />
            <NeuralScenarioChat 
              chatMessages={chatMessages} chatInput={chatInput} setChatInput={setChatInput}
              handleChatSubmit={handleChatSubmit} isChatLoading={isChatLoading}
              chatEndRef={chatEndRef} clearChat={clearChat}
            />
          </div>
        </section>

        <aside className="col-span-3 flex flex-col gap-6">
          <div className="bg-white rounded-[2rem] border border-slate-200 p-8 shadow-sm">
            <div className="flex justify-between items-center mb-8">
              <h2 className="text-[10px] font-black text-slate-400 uppercase tracking-[0.2em]">Sector Intelligence</h2>
              <div className="flex items-center gap-1">
                <div className="w-1 h-1 rounded-full bg-emerald-500"></div>
                <span className="text-[7px] font-black text-slate-400 uppercase">Live Heatmap</span>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              {Object.entries(marketData.sectors || {}).slice(0, 8).map(([name, val]) => (
                <div 
                  key={name}
                  className={`p-4 rounded-2xl border transition-all hover:scale-[1.02] active:scale-[0.98] cursor-default ${val >= 0 ? 'bg-emerald-50/50 border-emerald-100' : 'bg-rose-50/50 border-rose-100'}`}
                >
                  <div className="flex justify-between items-start mb-2">
                    <span className="text-[8px] font-black text-slate-500 uppercase tracking-tighter leading-tight w-2/3">{name}</span>
                    <div className={`w-1.5 h-1.5 rounded-full ${val >= 0 ? 'bg-emerald-500' : 'bg-rose-500'}`}></div>
                  </div>
                  <div className={`text-sm font-black tabular-nums ${val >= 0 ? 'text-emerald-600' : 'text-rose-600'}`}>{val >= 0 ? '+' : ''}{val}%</div>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-[2rem] border border-slate-200 p-8 flex-1 overflow-hidden flex flex-col shadow-sm">
            <h2 className="text-xs font-black text-slate-400 uppercase tracking-[0.2em] mb-6 flex justify-between items-center">
              Market Intelligence
              <span className="px-2 py-0.5 bg-blue-50 text-blue-600 rounded text-[8px] font-black animate-pulse">PRO</span>
            </h2>
            <div className="space-y-6 overflow-y-auto custom-scrollbar pr-2">
              {/* NEURAL PRICE PROJECTION HUB */}
              <div className="bg-[#0F172A] rounded-[2rem] p-6 shadow-2xl border border-white/5 relative overflow-hidden flex flex-col min-h-[500px]">
                <div className="absolute top-0 right-0 w-32 h-32 bg-blue-600/10 blur-3xl"></div>
                <div className="relative z-10 flex flex-col h-full">
                  <div className="flex justify-between items-center mb-6 gap-2">
                    <div className="flex items-center gap-2.5 min-w-0">
                      <div className="w-9 h-9 bg-blue-600 rounded-xl flex items-center justify-center shadow-lg shadow-blue-500/20 shrink-0">
                        <Sparkles size={18} className="text-white animate-pulse" />
                      </div>
                      <div className="min-w-0">
                        <h3 className="text-[10px] font-black text-white uppercase tracking-[0.2em] leading-none truncate">Neural Hub</h3>
                        <p className="text-[7px] font-bold text-slate-500 uppercase tracking-widest mt-1 truncate">60-Min Forecast</p>
                      </div>
                    </div>
                    <button 
                      onClick={() => setShowForecast(!showForecast)}
                      className={`px-3 py-1.5 rounded-xl text-[8px] font-black uppercase transition-all flex items-center gap-1.5 border shrink-0 ${
                        showForecast 
                        ? 'bg-blue-600 border-blue-500 text-white shadow-lg shadow-blue-500/20' 
                        : 'bg-slate-800 border-slate-700 text-slate-400 hover:text-white'
                      }`}
                    >
                      {showForecast ? 'Active' : 'Enable'}
                    </button>
                  </div>

                  {!showForecast ? (
                    <div className="flex-1 flex flex-col items-center justify-center text-center space-y-4 px-2 bg-slate-900/50 rounded-3xl border border-white/5">
                      <div className="w-12 h-12 rounded-2xl bg-slate-800/50 flex items-center justify-center border border-slate-700">
                        <Terminal size={18} className="text-slate-500" />
                      </div>
                      <div>
                        <p className="text-[9px] font-black text-slate-300 uppercase tracking-widest">Neural Link Offline</p>
                        <p className="text-[8px] font-medium text-slate-500 mt-2 leading-relaxed max-w-[140px] mx-auto">Click 'Enable' to synthesize real-time market physics.</p>
                      </div>
                    </div>
                  ) : (marketData.status && marketData.status.includes('Closed')) ? (
                    <div className="flex-1 flex flex-col items-center justify-center text-center p-4 bg-rose-500/5 rounded-3xl border border-rose-500/10">
                      <div className="w-12 h-12 rounded-full bg-rose-500/10 flex items-center justify-center border border-rose-500/20 mb-4">
                        <div className="w-2.5 h-2.5 bg-rose-500 rounded-full animate-pulse"></div>
                      </div>
                      <p className="text-[10px] font-black text-rose-400 uppercase tracking-widest mb-3">Market is Closed</p>
                      <div className="w-full px-3 py-2.5 bg-rose-500/10 rounded-xl border border-rose-500/20 mb-4">
                        <p className="text-[8px] font-black text-rose-300 uppercase tracking-tight leading-snug">
                          {marketData.status || 'Trading Session Suspended'}
                        </p>
                      </div>
                      <p className="text-[8px] font-medium text-slate-500 leading-relaxed italic max-w-[160px]">
                        Neural velocity requires active liquidity for synthesis.
                      </p>
                    </div>
                  ) : (
                    <div className="flex-1 space-y-3 min-w-0">
                      {/* Spot Price Block */}
                      <div className="bg-slate-800/40 border border-white/5 rounded-2xl p-3.5 flex justify-between items-center group hover:bg-slate-800 transition-all min-w-0">
                        <div className="flex items-center gap-2.5 min-w-0">
                          <div className="w-7 h-7 rounded-lg bg-blue-500/10 flex items-center justify-center border border-blue-500/20 shrink-0">
                            <span className="text-[8px] font-black text-blue-400">SPOT</span>
                          </div>
                          <span className="text-[9px] font-black text-slate-300 uppercase tracking-wider truncate">Current Price</span>
                        </div>
                        <span className="text-xs font-black text-white tabular-nums tracking-tight shrink-0">₹{currentSelectionData.price?.toLocaleString(undefined, {minimumFractionDigits: 2})}</span>
                      </div>

                      {/* Prediction List */}
                      <div className="space-y-1.5">
                        {[
                          { label: 'T + 5m', key: 0, time: 5 },
                          { label: 'T + 15m', key: 1, time: 15 },
                          { label: 'T + 30m', key: 2, time: 30 },
                          { label: 'T + 45m', key: 3, time: 45 },
                          { label: 'T + 1h', key: 4, time: 60 }
                        ].map((proj, idx) => {
                          const forecastPoint = currentSelectionData.forecast && currentSelectionData.forecast[proj.key];
                          const price = forecastPoint?.price || (currentSelectionData.price * (1 + (idx + 1) * 0.0002));
                          const timeObj = new Date(Date.now() + proj.time * 60000);
                          const timeStr = timeObj.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
                          const diff = ((price / currentSelectionData.price - 1) * 100);
                          
                          return (
                            <div key={idx} className="flex items-center justify-between p-2.5 bg-white/5 border border-white/5 rounded-xl hover:bg-white/10 transition-all min-w-0">
                              <div className="flex items-center gap-2 min-w-0">
                                <div className={`w-1 h-1 rounded-full ${diff >= 0 ? 'bg-emerald-500' : 'bg-rose-500'} shadow-[0_0_5px_currentColor] shrink-0`}></div>
                                <div className="min-w-0">
                                  <p className="text-[8px] font-black text-white uppercase tracking-widest leading-none mb-1 truncate">{proj.label}</p>
                                  <p className="text-[7px] font-bold text-slate-500 uppercase tracking-tighter truncate">{timeStr}</p>
                                </div>
                              </div>
                              <div className="text-right shrink-0 ml-2">
                                <p className="text-[10px] font-black text-blue-400 tabular-nums tracking-tighter leading-none mb-1">₹{price.toLocaleString(undefined, {minimumFractionDigits: 2})}</p>
                                <p className={`text-[7px] font-black uppercase tracking-tighter ${diff >= 0 ? 'text-emerald-500' : 'text-rose-500'}`}>
                                  {diff >= 0 ? '▲' : '▼'}{Math.abs(diff).toFixed(3)}% 
                                </p>
                              </div>
                            </div>
                          );
                        })}
                      </div>

                      {/* Footer Info */}
                      <div className="pt-3 mt-1 border-t border-white/5 flex items-center justify-between">
                        <div className="flex items-center gap-1.5 min-w-0">
                          <div className="w-1 h-1 rounded-full bg-emerald-500 animate-pulse shrink-0"></div>
                          <span className="text-[7px] font-black uppercase tracking-widest text-slate-500 truncate">Neural Stream</span>
                        </div>
                        <span className="text-[7px] font-black text-blue-500/50 uppercase italic tracking-tighter shrink-0">Calib: {(typeof marketData.precision === 'number' ? marketData.precision * 100 : 84).toFixed(0)}%</span>
                      </div>
                    </div>
                  )}
                </div>
              </div>

              <div className="bg-[#0F172A] rounded-3xl p-6 shadow-2xl border border-white/5 relative overflow-hidden">
                <div className="absolute top-0 left-0 w-full h-[1px] bg-gradient-to-r from-transparent via-blue-500/50 to-transparent"></div>
                <div className="flex justify-between items-center mb-4">
                   <span className="text-[10px] font-black text-slate-500 uppercase tracking-widest">Regime Volatility</span>
                   <div className="px-2 py-0.5 bg-blue-500/10 rounded-md">
                     <span className="text-[10px] font-black text-blue-400 tabular-nums">{marketData.shiftProb?.toFixed(4)}%</span>
                   </div>
                </div>
                <p className="text-[10px] font-medium text-slate-400 leading-relaxed italic">{marketData.shiftProb > 10 ? `Neural logic detects a potential shift to ${marketData.regime === 'Bull' ? 'BEAR' : 'BULL'} within the current horizon.` : "Stable market physics maintained. No immediate regime shift projected."}</p>
              </div>

              {/* Real-Time News — 15 headlines below Regime Volatility, with SENSEX impact and why */}
              <div className="bg-white rounded-3xl border border-slate-200 shadow-sm overflow-hidden flex flex-col min-h-[320px]">
                <div className="p-4 border-b border-slate-100 bg-slate-50/50 flex items-center justify-between shrink-0 flex-wrap gap-2">
                  <div>
                    <h3 className="text-[10px] font-black text-slate-500 uppercase tracking-[0.2em]">Real-Time News · 15 Headlines</h3>
                    {marketData.news_updated_at && (
                      <p className="text-[8px] font-bold text-slate-400 mt-0.5 tabular-nums">Refreshed · {marketData.news_updated_at}</p>
                    )}
                  </div>
                  <span className="px-2 py-0.5 bg-emerald-500 text-white rounded-lg text-[8px] font-black uppercase animate-pulse flex items-center gap-1">
                    <span className="w-1.5 h-1.5 bg-white rounded-full"></span> LIVE
                  </span>
                </div>
                <div className="flex-1 overflow-y-auto custom-scrollbar p-4 space-y-4 min-h-[280px]">
                  {((marketData.news && marketData.news.length > 0) ? marketData.news : DEFAULT_NEWS).slice(0, 15).map((news, i) => (
                    <div key={i} className="group border border-slate-100 rounded-2xl p-4 hover:border-blue-200 hover:bg-slate-50/50 transition-all bg-white shadow-sm">
                      <div className="flex items-center gap-2 mb-2 flex-wrap">
                        <span className={`px-1.5 py-0.5 rounded text-[8px] font-black uppercase ${news.impact === 'Critical' ? 'bg-rose-100 text-rose-600' : news.impact === 'High' ? 'bg-orange-100 text-orange-600' : 'bg-blue-100 text-blue-600'}`}>{news.impact}</span>
                        <span className="text-[9px] font-bold text-slate-400 uppercase tracking-widest">{news.time || 'LIVE'}</span>
                        {news.source && (
                          <span className="text-[8px] font-black text-violet-600 uppercase tracking-tight px-1.5 py-0.5 bg-violet-50 rounded border border-violet-100">{news.source}</span>
                        )}
                      </div>
                      <a href={news.url || '#'} target="_blank" rel="noopener noreferrer" className="block">
                        <h4 className="text-xs font-black text-slate-800 group-hover:text-blue-600 transition-colors mb-1 leading-snug">{news.title || 'Market update'}</h4>
                        <p className="text-[10px] font-bold text-slate-400 leading-relaxed">{news.detail || 'Real-time market intelligence.'}</p>
                      </a>
                      <div className="mt-3 border-l-2 border-blue-300 bg-blue-50/60 rounded-r-lg px-3 py-2">
                        <p className="text-[9px] font-black text-slate-600 uppercase tracking-tight mb-1">Impact on SENSEX</p>
                        <p className="text-[10px] font-bold text-slate-700 leading-snug">{news.impact_on_sensex || 'Neutral; headline monitored.'}</p>
                        <p className="text-[10px] font-black tabular-nums mt-1.5">
                          <span className="text-slate-500 uppercase tracking-tight">Estimated impact: </span>
                          <span className={typeof news.sensex_impact_pct === 'number' && news.sensex_impact_pct >= 0 ? 'text-emerald-600' : 'text-rose-600'}>
                            {typeof news.sensex_impact_pct === 'number'
                              ? `${news.sensex_impact_pct >= 0 ? '+' : ''}${news.sensex_impact_pct}%`
                              : '—'}
                          </span>
                        </p>
                        <p className="text-[9px] font-bold text-slate-500 mt-1 leading-snug"><span className="text-slate-400 uppercase">Why:</span> {news.reason || 'News drives sentiment and flows that affect index.'}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </aside>
      </main>
    </div>
  );
};

export default DigitalTwinDashboard;
