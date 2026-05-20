"""
QuantAgent AI — Agent 9: Portfolio Manager Agent
Optimizes capital allocation and position sizing recommendations.
"""

import time
from datetime import datetime
from langchain_core.messages import AIMessage
from backend.core.state import AgentState
from backend.utils.llm_factory import get_fast_llm
from loguru import logger


PORTFOLIO_PROMPT = """You are the Portfolio Manager at an elite hedge fund.

Based on the completed analysis, determine optimal portfolio positioning:

TICKER: {ticker}
RECOMMENDATION: {recommendation} | CONFIDENCE: {confidence}
RISK LEVEL: {risk_level} | RISK SCORE: {risk_score:.2f}
TRADING STYLE: {trading_style} | HORIZON: {horizon}
SENTIMENT: {sentiment_label} ({sentiment_score:+.2f})
STOP-LOSS: {stop_loss:.1f}% | POSITION SIZE: {position_size}
REFLECTION QUALITY SCORE: {reflection_score:.2f}

Use the Kelly Criterion adapted for risk management:
- High confidence + Low risk → up to 10% allocation
- Medium confidence + Moderate risk → 3-6% allocation
- Low confidence + High risk → 1-3% allocation
- CRITICAL risk → 0-1% or avoid

Provide:
ALLOCATION_PCT: [exact percentage, e.g., 4.5]
ENTRY_STRATEGY: [Limit order / Market order / Scale-in approach]
EXIT_STRATEGY: [Target price zone or % gain target]
DIVERSIFICATION_NOTE: [Sector/correlation considerations]
PORTFOLIO_RATIONALE: [2 sentences explaining the allocation decision]
"""


RISK_TO_MAX_ALLOC = {
    "LOW": 10.0,
    "MODERATE": 6.0,
    "HIGH": 3.0,
    "CRITICAL": 1.0,
}

CONF_MULTIPLIER = {"High": 1.0, "Medium": 0.65, "Low": 0.35}
REC_ACTIVE = {"BUY": True, "SELL": True, "HOLD": False, "WATCH": False}


def _calculate_allocation(risk_level: str, confidence: str, recommendation: str) -> float:
    """Calculate suggested portfolio allocation percentage."""
    if not REC_ACTIVE.get(recommendation, False):
        return 0.0
    max_alloc = RISK_TO_MAX_ALLOC.get(risk_level, 3.0)
    multiplier = CONF_MULTIPLIER.get(confidence, 0.5)
    return round(max_alloc * multiplier, 1)


def portfolio_agent(state: AgentState) -> AgentState:
    """Portfolio Manager Agent Node."""
    start_time = time.time()
    ticker = state["ticker"]
    logger.info(f"[Portfolio] Generating allocation for {ticker}")

    risk_level = state.get("risk_level") or "MODERATE"
    confidence = state.get("confidence") or "Medium"
    recommendation = state.get("recommendation") or "WATCH"

    # Quick quantitative allocation
    quant_alloc = _calculate_allocation(risk_level, confidence, recommendation)

    llm = get_fast_llm()
    prompt = PORTFOLIO_PROMPT.format(
        ticker=ticker,
        recommendation=recommendation,
        confidence=confidence,
        risk_level=risk_level,
        risk_score=state.get("risk_score") or 0.5,
        trading_style=state["trading_style"],
        horizon=state["horizon"],
        sentiment_label=state.get("sentiment_label") or "Neutral",
        sentiment_score=state.get("sentiment_score") or 0.0,
        stop_loss=state.get("stop_loss_pct") or 5.0,
        position_size=state.get("position_size") or "Moderate",
        reflection_score=state.get("reflection_score") or 0.75,
    )

    try:
        import re
        response = llm.invoke(prompt)
        raw = response.content if hasattr(response, "content") else str(response)

        alloc_m = re.search(r"ALLOCATION_PCT:\s*([\d.]+)", raw)
        allocation = float(alloc_m.group(1)) if alloc_m else quant_alloc

        notes_parts = []
        for field in ["ENTRY_STRATEGY", "EXIT_STRATEGY", "DIVERSIFICATION_NOTE", "PORTFOLIO_RATIONALE"]:
            m = re.search(rf"{field}:\s*(.+?)(?={chr(10)}[A-Z_]+:|$)", raw, re.DOTALL)
            if m:
                notes_parts.append(f"**{field.replace('_', ' ').title()}:** {m.group(1).strip()}")
        portfolio_notes = "\n\n".join(notes_parts) if notes_parts else raw

    except Exception as e:
        logger.error(f"[Portfolio] Error: {e}")
        allocation = quant_alloc
        portfolio_notes = f"Quantitative allocation: {quant_alloc:.1f}% based on {risk_level} risk and {confidence} confidence."

    duration = round(time.time() - start_time, 2)
    logger.info(f"[Portfolio] Allocation: {allocation:.1f}% | {duration}s")

    agent_log = list(state.get("agent_log", []))
    agent_log.append({
        "agent": "Portfolio Manager",
        "status": "completed",
        "timestamp": datetime.now().isoformat(),
        "duration_s": duration,
        "summary": f"Allocation: {allocation:.1f}% | {recommendation} with {confidence} confidence",
    })

    return {
        **state,
        "allocation_pct": allocation,
        "portfolio_notes": portfolio_notes,
        "messages": [*state.get("messages", []),
                     AIMessage(content=f"[Portfolio] Suggested allocation: {allocation:.1f}%")],
        "agent_log": agent_log,
    }
