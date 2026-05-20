"""
QuantAgent AI — Document Ingestion Script
Run this to pre-populate the RAG knowledge base with financial documents.
Usage: python scripts/ingest_documents.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pathlib import Path
from loguru import logger
from backend.tools.rag_tools import get_rag_store
from backend.core.config import settings

SAMPLE_DOCUMENTS = [
    {
        "source": "QuantAgent_Guide_TechnicalAnalysis",
        "text": """
Technical Analysis Fundamentals for AI Agents:

RSI (Relative Strength Index):
- RSI > 70: Overbought — consider taking profits or avoiding new longs
- RSI < 30: Oversold — potential buying opportunity or short cover
- RSI divergence from price is a powerful reversal signal

MACD (Moving Average Convergence Divergence):
- MACD crossing above signal line: Bullish momentum building
- MACD crossing below signal line: Bearish momentum building
- Histogram bars growing in one direction: Momentum accelerating

Bollinger Bands:
- Price touching upper band with RSI > 70: Strong overbought signal
- Price touching lower band with RSI < 30: Strong oversold signal
- Band squeeze (narrowing): Low volatility period preceding big move
- Price walking the upper band: Strong uptrend

Moving Averages:
- Golden Cross (SMA50 crossing above SMA200): Long-term bullish signal
- Death Cross (SMA50 crossing below SMA200): Long-term bearish signal
- Price above all moving averages: Bullish trend confirmation

Risk Management Best Practices:
- Never risk more than 1-2% of portfolio on a single trade
- Stop-loss should be based on ATR, not arbitrary percentages
- Position size = (Risk Amount) / (Entry - Stop Loss)
- High volatility stocks require smaller position sizes
""",
    },
    {
        "source": "QuantAgent_Guide_TradingStyles",
        "text": """
Trading Style Reference Guide:

Swing Trading (1-4 weeks):
- Focus on technical setups: RSI pullbacks, MACD crossovers
- Look for stocks with strong fundamentals in uptrends
- Target 5-15% gains per trade
- Stop-loss typically 3-8% below entry
- Best in: Trending markets, individual stock catalysts

Momentum Trading (days to weeks):
- Focus on stocks making new highs on high volume
- Relative strength vs market index matters
- Earnings surprises are major catalysts
- Tight stops: 2-5% max loss
- Best in: Bull markets, sector rotations

Value Investing (months to years):
- P/E, P/B, DCF analysis paramount
- Look for wide moat businesses at discount
- Patience required — can take time to work
- Larger position sizes acceptable with more conviction
- Best in: Bear markets, sector distress

Growth Investing (6 months to years):
- Revenue growth > 20% YoY priority
- TAM (Total Addressable Market) analysis
- Management quality and execution track record
- Valuation less important if growth is exceptional
- Best in: Low rate environments, tech bull markets
""",
    },
    {
        "source": "QuantAgent_Guide_RiskManagement",
        "text": """
Risk Management Framework for Financial Agents:

Portfolio Risk Rules:
1. Maximum single position: 10% of portfolio (5% for high-risk stocks)
2. Maximum sector concentration: 30%
3. Total portfolio stop-loss: -15% from peak triggers review
4. Correlation: Avoid multiple positions in highly correlated stocks

Volatility-Based Position Sizing:
- Low vol (< 20% ann.): Up to 8% position
- Medium vol (20-40%): 3-6% position  
- High vol (40-60%): 1-3% position
- Very high vol (> 60%): 0.5-1% position or avoid

Stop-Loss Guidelines by Trading Style:
- Day trading: 0.5-1% from entry
- Swing trading: 3-5% from entry (or 1.5x ATR)
- Position trading: 5-10% from entry
- Investment: 15-20% from cost basis

Risk/Reward Minimums:
- Swing trade: minimum 2:1 reward to risk
- Momentum trade: minimum 3:1 reward to risk
- Value investment: minimum 2:1 margin of safety

Market Condition Adjustments:
- VIX > 30: Reduce position sizes by 50%
- Earnings within 2 weeks: Reduce by 30-50%
- Fed meeting week: Extra caution on rate-sensitive stocks
""",
    },
]


def ingest_sample_documents():
    """Ingest built-in sample financial knowledge documents."""
    logger.info("=" * 60)
    logger.info("QuantAgent AI — Document Ingestion Script")
    logger.info("=" * 60)

    rag = get_rag_store()

    total_chunks = 0
    for doc in SAMPLE_DOCUMENTS:
        logger.info(f"Ingesting: {doc['source']}")
        chunks = rag.ingest_text(doc["text"], source=doc["source"])
        total_chunks += chunks
        logger.info(f"  → {chunks} chunks stored")

    logger.info(f"\nTotal: {total_chunks} chunks across {len(SAMPLE_DOCUMENTS)} documents")
    logger.info(f"ChromaDB collection size: {rag.docs_collection.count()}")
    logger.info("Ingestion complete!")


def ingest_directory(directory: str):
    """Ingest all PDF and TXT files from a directory."""
    rag = get_rag_store()
    doc_dir = Path(directory)
    files = list(doc_dir.glob("*.pdf")) + list(doc_dir.glob("*.txt"))

    if not files:
        logger.warning(f"No PDF or TXT files found in {directory}")
        return

    logger.info(f"Found {len(files)} files to ingest...")
    for f in files:
        logger.info(f"Ingesting: {f.name}")
        chunks = rag.ingest_file(str(f))
        logger.info(f"  → {chunks} chunks stored")


if __name__ == "__main__":
    ingest_sample_documents()

    # Also ingest any files in documents directory
    docs_dir = settings.documents_dir
    if Path(docs_dir).exists():
        ingest_directory(docs_dir)

    logger.info("\nDone! Knowledge base is ready for RAG queries.")
