"""
QuantAgent AI — Agent 10: Report Generation Agent
Synthesizes all agent outputs into an institutional-grade trading report.
"""

import time
from datetime import datetime
from langchain_core.messages import AIMessage
from backend.core.state import AgentState
from backend.utils.llm_factory import get_primary_llm
from backend.utils.report_builder import build_markdown_report
from backend.tools.rag_tools import get_rag_store
from loguru import logger


EXECUTIVE_SUMMARY_PROMPT = """You are the Managing Director of an elite AI hedge fund.
You have received complete analysis from your team of specialized agents.

TICKER: {ticker} | STYLE: {trading_style} | HORIZON: {horizon}
RECOMMENDATION: {recommendation} | CONFIDENCE: {confidence}
RISK LEVEL: {risk_level} | ALLOCATION: {allocation:.1f}%

TECHNICAL: {tech_bias}
SENTIMENT: {sentiment_label} ({sentiment_score:+.2f})
DEBATE OUTCOME: {debate_outcome}
REFLECTION SCORE: {reflection_score:.2f}/1.0

Write a compelling executive summary for this analysis (150-200 words).
This should read like a Goldman Sachs research note opening paragraph.
Be specific, confident, and cite concrete data points.
Start with the ticker and recommendation.
"""


def report_generator_agent(state: AgentState) -> AgentState:
    """Report Generator Agent Node — creates the final institutional report."""
    start_time = time.time()
    ticker = state["ticker"]
    logger.info(f"[ReportGen] Generating final report for {ticker}")

    # Generate executive summary via LLM
    tech_signals = state.get("technical_signals") or {}
    tech_summary = state.get("technical_summary") or ""
    tech_bias = "N/A"
    import re
    bias_match = re.search(r"TECHNICAL_BIAS:\s*(BULLISH|BEARISH|NEUTRAL)", tech_summary, re.IGNORECASE)
    if bias_match:
        tech_bias = bias_match.group(1)

    debate_synthesis = state.get("debate_synthesis") or ""
    debate_outcome = "N/A"
    rec_match = re.search(r"FINAL_STANCE:\s*(BULLISH|BEARISH|NEUTRAL)", debate_synthesis, re.IGNORECASE)
    if rec_match:
        debate_outcome = rec_match.group(1)

    llm = get_primary_llm(temperature=0.3)
    exec_prompt = EXECUTIVE_SUMMARY_PROMPT.format(
        ticker=ticker,
        trading_style=state["trading_style"],
        horizon=state["horizon"],
        recommendation=state.get("recommendation") or "WATCH",
        confidence=state.get("confidence") or "Medium",
        risk_level=state.get("risk_level") or "MODERATE",
        allocation=state.get("allocation_pct") or 0.0,
        tech_bias=tech_bias,
        sentiment_label=state.get("sentiment_label") or "Neutral",
        sentiment_score=state.get("sentiment_score") or 0.0,
        debate_outcome=debate_outcome,
        reflection_score=state.get("reflection_score") or 0.75,
    )

    try:
        exec_response = llm.invoke(exec_prompt)
        exec_summary = exec_response.content if hasattr(exec_response, "content") else str(exec_response)
    except Exception as e:
        logger.error(f"[ReportGen] Executive summary LLM error: {e}")
        exec_summary = f"Analysis of {ticker} completed. Recommendation: {state.get('recommendation', 'WATCH')}."

    # Inject exec summary into market data for report builder
    market_data = dict(state.get("market_data") or {})
    market_data["executive_summary"] = exec_summary

    # Build full markdown report
    state_with_exec = {**state, "market_data": market_data}
    final_report_md = build_markdown_report(state_with_exec)

    # Build structured JSON
    final_report_json = {
        "ticker": ticker,
        "timestamp": datetime.now().isoformat(),
        "recommendation": state.get("recommendation"),
        "confidence": state.get("confidence"),
        "risk_level": state.get("risk_level"),
        "risk_score": state.get("risk_score"),
        "sentiment_score": state.get("sentiment_score"),
        "sentiment_label": state.get("sentiment_label"),
        "allocation_pct": state.get("allocation_pct"),
        "stop_loss_pct": state.get("stop_loss_pct"),
        "position_size": state.get("position_size"),
        "reflection_score": state.get("reflection_score"),
        "technical_bias": tech_bias,
        "debate_outcome": debate_outcome,
        "agent_count": len(state.get("agent_log", [])),
        "session_id": state.get("session_id"),
    }

    # Store in RAG long-term memory
    try:
        rag_store = get_rag_store()
        rag_store.store_analysis_memory(ticker, state.get("session_id", "unknown"), final_report_md)
    except Exception as e:
        logger.warning(f"[ReportGen] Memory storage failed: {e}")

    duration = round(time.time() - start_time, 2)
    logger.info(f"[ReportGen] Report generated in {duration}s | {len(final_report_md)} chars")

    agent_log = list(state.get("agent_log", []))
    agent_log.append({
        "agent": "Report Generator",
        "status": "completed",
        "timestamp": datetime.now().isoformat(),
        "duration_s": duration,
        "summary": f"Report: {len(final_report_md)} chars | Stored to memory",
    })

    return {
        **state,
        "final_report_md": final_report_md,
        "final_report_json": final_report_json,
        "messages": [*state.get("messages", []),
                     AIMessage(content=f"[Report Generator] Final report ready. Recommendation: {state.get('recommendation')} | Confidence: {state.get('confidence')}")],
        "agent_log": agent_log,
    }
