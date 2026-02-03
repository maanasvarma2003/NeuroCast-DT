# NeuroCast-DT

**An AI-Driven Financial Market Digital Twin for Regime Forecasting and Regime-Conditioned Stress Simulation**

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.x-ee4c2c.svg)](https://pytorch.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18.x-61dafb.svg)](https://reactjs.org/)

---

## 📌 Overview

**NeuroCast-DT** is a research-grade, AI-driven financial market digital twin designed to **model**, **forecast**, and **simulate** equity market behavior under changing market regimes. Unlike traditional financial forecasting systems that focus on isolated predictions, NeuroCast-DT **continuously mirrors real market conditions**, identifies regime transitions, and generates realistic future market scenarios for advanced stress testing and risk analysis.

The project integrates **deep learning**, **regime modeling**, and **generative AI** into a unified system capable of answering complex *"what-if"* questions—such as market crashes, volatility spikes, and macroeconomic shocks. To the best of our knowledge, NeuroCast-DT represents **one of the first practical implementations** of a deep learning–powered digital twin for equity markets, making it a **novel and potentially patentable system**.

> **Existing systems focus on prediction. NeuroCast-DT focuses on *understanding*, *forecasting*, and *simulating* market behavior as a system.**

---

## 🚀 Key Contributions & Novelty

This project introduces several **system-level innovations** not found together in existing research or industry tools:

| Contribution | Description |
|-------------|-------------|
| **True Digital Twin** | Continuously tracks and simulates market behavior in real time |
| **Dual-Stream Architecture** | Combines market microstructure and macroeconomic intelligence |
| **Contrastive Regime Encoding** | Market regime discovery and forecasting via contrastive learning |
| **Regime-Conditioned Generation** | Diffusion models for realistic future price path generation |
| **AI-Driven Stress Testing** | Dynamic, regime-aware what-if simulation (250+ unique scenarios) |
| **Interactive Dashboard** | Real-time digital twin exploration with live SENSEX sync |

---

## 🧠 System Architecture (High-Level)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           DATA INGESTION                                      │
│  High-frequency LOB • Macro indicators • Volatility indices • News sentiment  │
└─────────────────────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        DEEP LEARNING CORE                                    │
│  Microstructure Encoder (CNN + Transformer) • Macro Encoder (TFT)            │
│  Latent State Fusion Module (Cross-Attention / Gated MLP)                     │
└─────────────────────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        REGIME INTELLIGENCE                                   │
│  Contrastive regime encoder • Regime transition forecasting                 │
└─────────────────────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     GENERATIVE SIMULATION                                    │
│  Regime-conditioned diffusion model • Multi-scenario future price generation │
└─────────────────────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                   DIGITAL TWIN ORCHESTRATION                                  │
│  Real-time market state • Stress testing & scenario control • Dashboard      │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Mermaid Diagram (Repository View)

```mermaid
graph TD
    subgraph Ingestion
        LOB[FI-2010 LOB Data]
        Macro[yfinance/FRED Macro Data]
        News[NewsAPI/FinBERT Sentiment]
    end

    subgraph Encoders
        MicroEnc[TransLOB Microstructure Encoder]
        MacroEnc[TFT Macro Encoder]
        Fusion[Cross-Attention Fusion Layer]
    end

    subgraph Regime
        Contrastive[InfoNCE Regime Encoder]
        Forecaster[Regime Forecaster]
    end

    subgraph Generation
        Diffusion[Regime-Conditioned Diffusion]
        ABIDES[ABIDES Simulator]
    end

    LOB --> MicroEnc
    Macro --> MacroEnc
    News --> MacroEnc
    MicroEnc --> Fusion
    MacroEnc --> Fusion
    Fusion --> Z_twin[Z_twin Latent State]
    Z_twin --> Contrastive
    Contrastive --> r_t[Regime Embedding]
    r_t --> Forecaster
    r_t --> Diffusion
    Z_twin --> Diffusion
    Diffusion --> Paths[Synthetic Price Paths]
    Paths --> ABIDES
```

---

## 🧩 Machine Learning Models Used

| Component | Model | Purpose |
|-----------|-------|---------|
| Microstructure Encoder | CNN + Transformer | Learn short-term order-flow dynamics |
| Macro Encoder | Temporal Fusion Transformer | Learn long-term economic & sentiment trends |
| Feature Fusion | Cross-Attention / Gated MLP | Unified latent market state |
| Regime Encoder | Contrastive Learning Network | Market regime identification |
| Regime Forecaster | Transformer / GRU | Predict future regime transitions |
| Generative Simulator | Diffusion Model | Generate realistic future price paths |

---

## 📊 Datasets

The system is trained and evaluated using **publicly available, research-grade** datasets:

- **FI-2010** — Limit Order Book benchmark dataset  
- **Yahoo Finance API** — Equity and index price data (real-time SENSEX sync)  
- **FRED API** — Macroeconomic indicators  
- **CBOE VIX** — Market volatility index  
- **FinBERT / GDELT** — News sentiment embeddings  
- **ABIDES** — High-fidelity market simulation and replay  

---

## 🛠 Tech Stack

| Layer | Technologies |
|-------|--------------|
| **Core ML** | Python 3.10+, PyTorch, PyTorch Lightning, PyTorch Forecasting, HuggingFace Diffusers |
| **Backend & Orchestration** | FastAPI, Celery + Redis, PostgreSQL, Docker |
| **Frontend** | React.js, Plotly / D3.js, WebSockets, ECharts |
| **MLOps & Tracking** | MLflow / Weights & Biases, GitHub Actions |

---

## 📈 What Makes This Project Different

| Traditional Systems | NeuroCast-DT |
|--------------------|-------------|
| Single-point price prediction | Multi-scenario future simulation |
| Historical stress testing | AI-generated regime-aware stress tests |
| Static models | Continuously updating digital twin |
| Regime detection *after* events | Regime forecasting *before* transitions |
| Monte Carlo simulation | Diffusion-based generative modeling |

---

## 🎯 Applications

- **Market regime forecasting** — Anticipate Bull/Bear/Volatile regimes  
- **Portfolio risk analysis** — Regime-conditioned risk metrics  
- **Stress testing & scenario planning** — 250+ unique what-if scenarios with Sensex impact reasoning  
- **Decision support** — For traders and analysts in real time  
- **Research** — Financial AI and digital twin architectures  

---

## 📚 Research Foundation

This project builds upon and extends prior work in:

- Limit order book deep learning  
- Transformer-based time-series forecasting  
- Market regime modeling  
- Diffusion-based generative models  
- Digital twin architectures  

**Core novelty:** No existing work integrates these components into a **unified financial market digital twin**, which forms the heart of this project.

---

## 📌 Project Status

| Item | Status |
|------|--------|
| Architecture designed | ✅ |
| Core models implemented | ✅ |
| Simulation pipeline integrated | ✅ |
| Dashboard prototype (real-time SENSEX, news, scenarios) | ✅ |
| Evaluation & optimization | 🔄 Ongoing |

---

## 🗂 Repository Structure

| Path | Description |
|------|-------------|
| `data/` | Placeholder for datasets |
| `ingest/` | Data loaders for FI-2010, SENSEX, Macro/News |
| `models/` | ML architectures (Encoders, Fusion, Regime, Diffusion) |
| `neurocast_dt/orchestrator/` | Stateful FastAPI service for the digital twin |
| `neurocast_dt/dashboard/` | React-based Digital Twin Dashboard |
| `simulator/` | ABIDES interface for microstructure replay |
| `docs/` | NOVELTY, LITERATURE, PATENT_NOTES |

---

## 🚀 Getting Started

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Environment (optional, for chat/forecast)**  
   Copy `.env.example` to `.env` and set `GROQ_API_KEY` (get one at [Groq Console](https://console.groq.com/)).

3. **Run the Orchestrator (backend)**
   ```bash
   python -m uvicorn neurocast_dt.orchestrator.service:app --host 0.0.0.0 --port 8000
   ```

4. **Run the Dashboard (frontend)**
   ```bash
   cd neurocast_dt/dashboard && npm install && npm run dev
   ```

5. **Explore documentation**
   - [NOVELTY.md](neurocast_dt/docs/NOVELTY.md)  
   - [LITERATURE.md](neurocast_dt/docs/LITERATURE.md)  
   - [PATENT_NOTES.md](neurocast_dt/docs/PATENT_NOTES.md)  

---

## 📄 License

This project is developed for **academic and research purposes**.  
Patent-related documentation and novelty notes are included separately.

---

*NeuroCast-DT — Understanding, forecasting, and simulating markets as a system.*
