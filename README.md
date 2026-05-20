# 🤖 QuantAgent AI

> **Fully Local Autonomous Multi-Agent Trading & Market Intelligence Platform**

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2+-purple.svg)](https://github.com/langchain-ai/langgraph)
[![Ollama](https://img.shields.io/badge/Ollama-Local%20LLMs-orange.svg)](https://ollama.ai)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111+-green.svg)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red.svg)](https://streamlit.io)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector%20DB-blue.svg)](https://www.trychroma.com)

---

## 🌟 What Is This?

QuantAgent AI is **NOT** a stock price predictor.

It is an **Autonomous Financial Reasoning Engine** — a team of 10 AI agents that collaboratively:

- Retrieve and interpret market data
- Calculate technical indicators
- Analyze news sentiment
- Retrieve historical financial knowledge (RAG)
- Assess risk quantitatively
- **Debate internally (Bull vs Bear)**
- Self-reflect and replan if needed
- Generate institutional-grade reports

**All using fully local LLMs. No paid APIs. No cloud. Complete privacy.**

---

## 🏗️ Architecture

```
User (Streamlit UI)
    ↓ HTTP
FastAPI Backend (:8000)
    ↓ invoke()
LangGraph StateGraph
    ↓
 ┌──────────────────────────────────────────────────────┐
 │  🧠 Planner → 📊 Market Research → 📈 Technical      │
 │  → 📰 Sentiment → 🗃️ RAG → ⚠️ Risk → ⚔️ Debate       │
 │  → 🔍 Reflection ──[replan loop]──→ ↑               │
 │  → 💼 Portfolio → 📋 Report Generator                │
 └──────────────────────────────────────────────────────┘
    ↓
ChromaDB (RAG)  +  SQLite (Memory)  +  Ollama (LLMs)
```

---

## 🤖 The 10 Agents

| # | Agent | Role | Model |
|---|-------|------|-------|
| 1 | 🧠 **Planner** | Decomposes user query into research plan | llama3.1:8b |
| 2 | 📊 **Market Research** | Fetches & interprets market data/fundamentals | llama3.1:8b |
| 3 | 📈 **Technical Analysis** | RSI, MACD, Bollinger Bands, SMA/EMA, volatility | llama3.1:8b |
| 4 | 📰 **Sentiment Analysis** | News scoring -1.0 to +1.0 | mistral |
| 5 | 🗃️ **RAG Agent** | Semantic retrieval from financial knowledge base | ChromaDB |
| 6 | ⚠️ **Risk Management** | Volatility, stop-loss, position sizing | llama3.1:8b |
| 7 | ⚔️ **Debate / Critic** | Bull vs Bear internal debate + CIO synthesis | llama3.1:8b |
| 8 | 🔍 **Reflection** | Self-critique with conditional replan loop | llama3.1:8b |
| 9 | 💼 **Portfolio Manager** | Kelly Criterion allocation recommendations | mistral |
| 10 | 📋 **Report Generator** | Institutional-grade MD + PDF report | llama3.1:8b |

---

## ⚡ Tech Stack

| Component | Technology |
|-----------|------------|
| Local LLM Runtime | Ollama |
| Primary Model | llama3.1:8b |
| Fast Model | mistral |
| Agent Orchestration | **LangGraph** |
| Vector Database | **ChromaDB** |
| Embeddings | BAAI/bge-small-en-v1.5 (HuggingFace, local) |
| Market Data | yfinance |
| News | RSS Feeds |
| Backend API | FastAPI + SSE Streaming |
| Frontend | Streamlit |
| Charts | Plotly |
| Persistent Memory | SQLite + ChromaDB |

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- [Ollama](https://ollama.ai) installed and running
- 8GB+ RAM (16GB recommended)
- ~10GB disk space for models

### 1. Setup

```bash
# Clone and enter directory
cd "QuantAgent AI"

# Run setup script (Windows)
scripts\setup.bat

# Or manually:
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

### 2. Pull Ollama Models

```bash
ollama pull llama3.1:8b
ollama pull mistral
```

### 3. Ingest Sample Knowledge Base

```bash
venv\Scripts\activate
python scripts\ingest_documents.py
```

### 4. Start the System

```bash
# Option A: One-click start (Windows)
scripts\start.bat

# Option B: Manual (two terminals)
# Terminal 1 — Backend:
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 — Frontend:
streamlit run frontend/app.py --server.port 8501
```

### 5. Access
- **Frontend:** http://localhost:8501
- **API Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/api/health

---

## 💡 Usage Example

1. Open http://localhost:8501
2. Navigate to **Analysis** page
3. Enter: **NVDA** | Style: **swing** | Horizon: **1w**
4. Click **🚀 Run Analysis**
5. Watch 10 agents execute in sequence (~2-5 minutes)
6. Review: Charts → Debate → Full Report → Download

---

## 📊 Features

### ⚔️ Agent Debate (Signature Feature)
Internal Bull vs Bear debate with CIO synthesis — unique among portfolio projects.

### 🔍 Reflection Loops
Self-critique with quality scoring. Automatically replans if analysis quality < 0.65.

### 🗃️ RAG Memory
Persistent ChromaDB storage. Ingest SEC filings, earnings transcripts, analyst reports.

### 💾 Long-Term Memory
SQLite stores all past analyses. Agents can reference prior recommendations.

### 📊 Technical Dashboard
Interactive Plotly charts: Candlestick + RSI + MACD + Bollinger Bands.

### 📋 Professional Reports
Full Markdown + PDF download. Institutional-grade format.

---

## 📁 Project Structure

```
QuantAgent AI/
├── backend/
│   ├── agents/          # All 10 agent implementations
│   ├── core/            # Config, AgentState
│   ├── graph/           # LangGraph workflow
│   ├── memory/          # SQLite + ChromaDB stores
│   ├── routers/         # FastAPI endpoints
│   ├── tools/           # yfinance, indicators, news, RAG
│   └── utils/           # LLM factory, report builder
├── frontend/
│   ├── pages/           # Analysis, Portfolio, Memory pages
│   └── components/      # Charts, debate panel, timeline
├── data/
│   ├── chroma_db/       # Persistent vector store
│   ├── documents/       # Input documents for RAG
│   └── reports/         # Generated reports
├── scripts/             # Setup, start, ingest scripts
└── requirements.txt
```

---

## 🎯 What This Demonstrates

- **Agentic AI:** Autonomous planning, reflection, debate, memory, tool calling
- **LangGraph:** Cyclic state graphs, conditional edges, replan loops
- **RAG:** ChromaDB + local embeddings for financial knowledge retrieval
- **Production Architecture:** FastAPI + SSE + async + Pydantic
- **Financial Engineering:** Technical indicators, risk management, portfolio optimization
- **Full-Stack AI:** End-to-end from data retrieval to report generation

---

## ⚠️ Disclaimer

This is a research and educational project. **NOT financial advice.** Always conduct your own due diligence before making investment decisions.

---

*Built with ❤️ using LangGraph, Ollama, ChromaDB, FastAPI, and Streamlit*
