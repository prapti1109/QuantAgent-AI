"""
QuantAgent AI — Agent 2: Market Research Agent
Retrieves and interprets market data, fundamentals, and earnings.
"""

import time
from datetime import datetime
from langchain_core.messages import AIMessage
from backend.core.state import AgentState
from backend.utils.llm_factory import get_primary_llm
from backend.tools.market_data import get_stock_info, get_ohlcv, get_earnings, get_volume_profile
from loguru import logger


MARKET_RESEARCH_PROMPT = """You are a Senior Market Research Analyst at an elite hedge fund.

You have retrieved the following data for {ticker}:

STOCK INFORMATION:
{stock_info}

EARNINGS DATA:
{earnings_data}

VOLUME ANALYSIS:
{volume_analysis}

Trading Style being evaluated: {trading_style}
Investment Horizon: {horizon}

Provide a concise market research summary covering:
1. Current market position and price action
2. Fundamental strength/weakness (valuation, growth)
3. Volume trend interpretation
4. Recent earnings performance
5. Key levels to watch (support/resistance based on 52w range)
6. Overall market context for this trading style

Be specific with numbers. Keep it under 300 words.
"""


def market_research_agent(state: AgentState) -> AgentState:
    """Market Research Agent Node."""
    start_time = time.time()
    ticker = state["ticker"]
    logger.info(f"[MarketResearch] Fetching data for {ticker}")

    # Fetch data
    stock_info = get_stock_info(ticker)
    ohlcv_df = get_ohlcv(ticker, state["horizon"])
    earnings = get_earnings(ticker)

    volume_profile = {}
    ohlcv_available = False
    if ohlcv_df is not None and not ohlcv_df.empty:
        ohlcv_available = True
        volume_profile = get_volume_profile(ohlcv_df)
        # Store OHLCV as JSON for downstream agents
        stock_info["_ohlcv_json"] = ohlcv_df.tail(60).reset_index().to_json(
            orient="records", date_format="iso"
        )

    # Format for LLM
    stock_str = "\n".join(f"  {k}: {v}" for k, v in stock_info.items() if not k.startswith("_"))
    earnings_str = str(earnings.get("data", "No earnings data")) if earnings.get("available") else "Earnings data not available"
    vol_str = str(volume_profile) if volume_profile else "Volume data not available"

    llm = get_primary_llm()
    prompt = MARKET_RESEARCH_PROMPT.format(
        ticker=ticker,
        stock_info=stock_str,
        earnings_data=earnings_str,
        volume_analysis=vol_str,
        trading_style=state["trading_style"],
        horizon=state["horizon"],
    )

    try:
        response = llm.invoke(prompt)
        summary = response.content if hasattr(response, "content") else str(response)
        stock_info["market_summary"] = summary
        stock_info["earnings"] = earnings

        duration = round(time.time() - start_time, 2)
        logger.info(f"[MarketResearch] Completed in {duration}s")

        agent_log = list(state.get("agent_log", []))
        agent_log.append({
            "agent": "Market Research",
            "status": "completed",
            "timestamp": datetime.now().isoformat(),
            "duration_s": duration,
            "summary": f"Price: {stock_info.get('current_price', 'N/A')} | Cap: {stock_info.get('market_cap', 'N/A')}",
        })

        return {
            **state,
            "market_data": stock_info,
            "ohlcv_available": ohlcv_available,
            "messages": [*state.get("messages", []), AIMessage(content=f"[Market Research] {summary}")],
            "agent_log": agent_log,
        }

    except Exception as e:
        logger.error(f"[MarketResearch] LLM error: {e}")
        agent_log = list(state.get("agent_log", []))
        agent_log.append({"agent": "Market Research", "status": "error",
                          "timestamp": datetime.now().isoformat(), "duration_s": round(time.time() - start_time, 2),
                          "summary": str(e)[:100]})
        error_log = list(state.get("error_log", []))
        error_log.append({"agent": "Market Research", "error": str(e)})
        return {**state, "market_data": stock_info, "ohlcv_available": ohlcv_available,
                "agent_log": agent_log, "error_log": error_log}
