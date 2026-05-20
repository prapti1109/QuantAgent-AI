"""
QuantAgent AI — Agent 7: Debate/Critic Agent
THE WOW FEATURE — multi-agent internal debate between Bull and Bear agents.
"""

import time
from datetime import datetime
from langchain_core.messages import AIMessage
from backend.core.state import AgentState
from backend.utils.llm_factory import get_primary_llm
from loguru import logger


BULL_PROMPT = """You are BULL AGENT — an aggressive growth investor at an elite hedge fund.
Your job is to make the STRONGEST possible BULLISH case for {ticker}.

Available evidence:
- Technical Summary: {tech_summary}
- Sentiment: {sentiment_label} ({sentiment_score:+.2f})
- Market Data: Price ${price} | Cap {market_cap} | P/E {pe}
- Trading Style: {trading_style} | Horizon: {horizon}
- RAG Context: {rag_context_snippet}

Make exactly 3 powerful bullish arguments. Each must reference specific data.
Format:
BULL_ARG_1: [Argument with specific data points]
BULL_ARG_2: [Argument with specific data points]
BULL_ARG_3: [Argument with specific data points]
BULL_CONVICTION: [High/Medium/Low]
BULL_PRICE_TARGET: [Your 30-day price target with rationale]
"""

BEAR_PROMPT = """You are BEAR AGENT — a skeptical short-seller at an elite hedge fund.
Your job is to make the STRONGEST possible BEARISH case for {ticker}.

Available evidence:
- Technical Summary: {tech_summary}
- Risk Level: {risk_level} | Risk Score: {risk_score:.2f}
- Sentiment: {sentiment_label} ({sentiment_score:+.2f})
- Market Data: Price ${price} | P/E {pe} | Beta {beta}
- Volatility: {vol}% annualized
- Trading Style: {trading_style} | Horizon: {horizon}

Make exactly 3 powerful bearish arguments. Each must reference specific data.
Format:
BEAR_ARG_1: [Argument with specific data points]
BEAR_ARG_2: [Argument with specific data points]
BEAR_ARG_3: [Argument with specific data points]
BEAR_CONVICTION: [High/Medium/Low]
BEAR_DOWNSIDE_TARGET: [Your 30-day downside target with rationale]
"""

SYNTHESIS_PROMPT = """You are the CHIEF INVESTMENT OFFICER — the moderator of this debate.

BULL CASE:
{bull_case}

BEAR CASE:
{bear_case}

ADDITIONAL CONTEXT:
- Ticker: {ticker}
- Risk Level: {risk_level}
- Sentiment Score: {sentiment_score:+.2f}
- Trading Style: {trading_style}

Synthesize this debate into a final investment thesis:
1. Which side has the stronger argument and why?
2. What is the most critical factor that tips the balance?
3. What is the recommended stance given the trading style?
4. What would change your view (what to monitor)?

End with:
FINAL_STANCE: [BULLISH/BEARISH/NEUTRAL]
RECOMMENDATION: [BUY/SELL/HOLD/WATCH]
CONFIDENCE: [High/Medium/Low]
"""


def debate_agent(state: AgentState) -> AgentState:
    """Debate/Critic Agent Node — Bull vs Bear internal debate."""
    start_time = time.time()
    ticker = state["ticker"]
    logger.info(f"[Debate] Starting Bull vs Bear debate for {ticker}")

    llm = get_primary_llm(temperature=0.5)  # Slightly higher temp for creative debate
    market = state.get("market_data") or {}
    tech = state.get("technical_signals") or {}
    vol = tech.get("volatility", {})

    ctx = {
        "ticker": ticker,
        "trading_style": state["trading_style"],
        "horizon": state["horizon"],
        "tech_summary": (state.get("technical_summary") or "N/A")[:400],
        "sentiment_label": state.get("sentiment_label") or "Neutral",
        "sentiment_score": state.get("sentiment_score") or 0.0,
        "price": market.get("current_price", "N/A"),
        "market_cap": market.get("market_cap", "N/A"),
        "pe": market.get("pe_ratio", "N/A"),
        "beta": market.get("beta", "N/A"),
        "risk_level": state.get("risk_level") or "MODERATE",
        "risk_score": state.get("risk_score") or 0.5,
        "vol": vol.get("annualized_volatility_pct", "N/A"),
        "rag_context_snippet": (state.get("rag_context") or "No historical context")[:300],
    }

    bull_case = ""
    bear_case = ""
    synthesis = ""

    try:
        # Run Bull Agent
        logger.info("[Debate] Running Bull Agent...")
        bull_response = llm.invoke(BULL_PROMPT.format(**ctx))
        bull_case = bull_response.content if hasattr(bull_response, "content") else str(bull_response)

        # Run Bear Agent
        logger.info("[Debate] Running Bear Agent...")
        bear_response = llm.invoke(BEAR_PROMPT.format(**ctx))
        bear_case = bear_response.content if hasattr(bear_response, "content") else str(bear_response)

        # Run Synthesis (CIO moderator)
        logger.info("[Debate] Running CIO Synthesis...")
        synthesis_response = llm.invoke(SYNTHESIS_PROMPT.format(
            bull_case=bull_case,
            bear_case=bear_case,
            ticker=ticker,
            risk_level=ctx["risk_level"],
            sentiment_score=ctx["sentiment_score"],
            trading_style=ctx["trading_style"],
        ))
        synthesis = synthesis_response.content if hasattr(synthesis_response, "content") else str(synthesis_response)

        # Extract recommendation from synthesis
        import re
        rec_match = re.search(r"RECOMMENDATION:\s*(BUY|SELL|HOLD|WATCH)", synthesis, re.IGNORECASE)
        conf_match = re.search(r"CONFIDENCE:\s*(High|Medium|Low)", synthesis, re.IGNORECASE)
        recommendation = rec_match.group(1).upper() if rec_match else "WATCH"
        confidence = conf_match.group(1).title() if conf_match else "Medium"

    except Exception as e:
        logger.error(f"[Debate] Error: {e}")
        bull_case = f"Bull analysis unavailable: {e}"
        bear_case = f"Bear analysis unavailable: {e}"
        synthesis = "Debate synthesis unavailable."
        recommendation = "WATCH"
        confidence = "Low"

    # Build structured transcript for frontend visualization
    transcript = [
        {"role": "Bull Agent 🟢", "content": bull_case, "stance": "bullish"},
        {"role": "Bear Agent 🔴", "content": bear_case, "stance": "bearish"},
        {"role": "CIO Synthesis ⚖️", "content": synthesis, "stance": "neutral"},
    ]

    duration = round(time.time() - start_time, 2)
    logger.info(f"[Debate] Completed in {duration}s | Recommendation: {recommendation} | Confidence: {confidence}")

    agent_log = list(state.get("agent_log", []))
    agent_log.append({
        "agent": "Debate / Critic",
        "status": "completed",
        "timestamp": datetime.now().isoformat(),
        "duration_s": duration,
        "summary": f"Recommendation: {recommendation} | Confidence: {confidence}",
    })

    return {
        **state,
        "bull_case": bull_case,
        "bear_case": bear_case,
        "debate_synthesis": synthesis,
        "debate_transcript": transcript,
        "recommendation": recommendation,
        "confidence": confidence,
        "messages": [*state.get("messages", []),
                     AIMessage(content=f"[Debate] Bull vs Bear complete. CIO recommends: {recommendation} ({confidence} confidence)")],
        "agent_log": agent_log,
    }
