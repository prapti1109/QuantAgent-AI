"""
QuantAgent AI — Agent 8: Reflection Agent
Self-critique loop — checks reasoning quality and triggers replanning if needed.
"""

import re
import time
from datetime import datetime
from langchain_core.messages import AIMessage
from backend.core.state import AgentState
from backend.utils.llm_factory import get_primary_llm
from backend.core.config import settings
from loguru import logger


REFLECTION_PROMPT = """You are the Quality Control Director at an elite AI hedge fund.
Your job is to critically evaluate the analysis produced by your team.

ANALYSIS SUMMARY FOR {ticker}:
Trading Style: {trading_style} | Horizon: {horizon}

Market Research: {market_status}
Technical Analysis: {tech_status} (RSI={rsi}, MACD momentum={momentum})
Sentiment: {sentiment_label} ({sentiment_score:+.2f}) based on {article_count} articles
RAG Context: {rag_status}
Risk Assessment: {risk_level} (score={risk_score:.2f})
Debate Recommendation: {recommendation} ({confidence} confidence)

CHECKLIST — evaluate each item:
1. Data completeness: Was sufficient market data retrieved?
2. Technical consistency: Do indicators align with the recommendation?
3. Sentiment alignment: Does sentiment support or contradict the recommendation?
4. Risk assessment: Are risks proportional to the recommendation?
5. Evidence quality: Is the recommendation well-supported by evidence?
6. Logical consistency: Are there any contradictions in the analysis?

REFLECTION_SCORE: [0.0-1.0, where 1.0 = perfect analysis]
NEEDS_REPLAN: [YES/NO — yes if score < 0.65 and iteration < max]
ISSUES_FOUND:
- [Issue 1 if any]
- [Issue 2 if any]
REFLECTION_NOTES: [2-3 sentences on quality and what was done well or missed]
IMPROVEMENT_SUGGESTION: [What additional data would strengthen this analysis]
"""


def _parse_reflection(text: str) -> dict:
    result = {"score": 0.75, "needs_replan": False, "notes": "", "issues": []}

    score_m = re.search(r"REFLECTION_SCORE:\s*([\d.]+)", text)
    if score_m:
        result["score"] = min(1.0, max(0.0, float(score_m.group(1))))

    replan_m = re.search(r"NEEDS_REPLAN:\s*(YES|NO)", text, re.IGNORECASE)
    if replan_m:
        result["needs_replan"] = replan_m.group(1).upper() == "YES"

    notes_m = re.search(r"REFLECTION_NOTES:\s*(.+?)(?=IMPROVEMENT_SUGGESTION:|$)", text, re.DOTALL)
    if notes_m:
        result["notes"] = notes_m.group(1).strip()

    improve_m = re.search(r"IMPROVEMENT_SUGGESTION:\s*(.+?)$", text, re.DOTALL)
    if improve_m:
        result["improvement"] = improve_m.group(1).strip()

    issues = re.findall(r"^-\s*(.+)$", text, re.MULTILINE)
    result["issues"] = [i for i in issues if len(i) > 10][:4]

    return result


def reflection_agent(state: AgentState) -> AgentState:
    """Reflection Agent Node — self-critique with conditional replan trigger."""
    start_time = time.time()
    ticker = state["ticker"]
    iteration = state.get("iteration_count", 0)
    max_iterations = settings.max_reflection_loops

    logger.info(f"[Reflection] Quality check for {ticker} (iteration {iteration + 1}/{max_iterations})")

    # Status summaries
    market = state.get("market_data") or {}
    tech = state.get("technical_signals") or {}
    vol = tech.get("volatility", {})
    rsi = tech.get("rsi", {})
    macd = tech.get("macd", {})

    market_status = "Available" if market.get("current_price") else "Unavailable"
    tech_status = "Full analysis" if tech and not tech.get("error") else "Limited/unavailable"
    rag_status = f"{len(state.get('rag_sources', []))} sources retrieved" if state.get("rag_context") else "Empty (no documents)"

    llm = get_primary_llm(temperature=0.1)
    prompt = REFLECTION_PROMPT.format(
        ticker=ticker,
        trading_style=state["trading_style"],
        horizon=state["horizon"],
        market_status=market_status,
        tech_status=tech_status,
        rsi=rsi.get("value", "N/A"),
        momentum=macd.get("momentum", "N/A"),
        sentiment_label=state.get("sentiment_label") or "Unknown",
        sentiment_score=state.get("sentiment_score") or 0.0,
        article_count=len(state.get("news_articles") or []),
        rag_status=rag_status,
        risk_level=state.get("risk_level") or "Unknown",
        risk_score=state.get("risk_score") or 0.5,
        recommendation=state.get("recommendation") or "WATCH",
        confidence=state.get("confidence") or "Low",
    )

    try:
        response = llm.invoke(prompt)
        raw_text = response.content if hasattr(response, "content") else str(response)
        parsed = _parse_reflection(raw_text)

        reflection_score = parsed["score"]
        needs_replan = parsed["needs_replan"] and (iteration < max_iterations - 1)

        notes = parsed.get("notes", "")
        if parsed.get("improvement"):
            notes += f"\n\nSuggested improvement: {parsed['improvement']}"
        if parsed.get("issues"):
            notes += f"\n\nIssues found: {'; '.join(parsed['issues'])}"

    except Exception as e:
        logger.error(f"[Reflection] Error: {e}")
        reflection_score = 0.75
        needs_replan = False
        notes = f"Reflection analysis encountered an error: {e}"

    duration = round(time.time() - start_time, 2)
    new_iteration = iteration + 1
    logger.info(f"[Reflection] Score={reflection_score:.2f} | Replan={needs_replan} | Iteration={new_iteration} | {duration}s")

    agent_log = list(state.get("agent_log", []))
    agent_log.append({
        "agent": "Reflection",
        "status": "completed",
        "timestamp": datetime.now().isoformat(),
        "duration_s": duration,
        "summary": f"Quality score: {reflection_score:.2f} | Replan: {'Yes' if needs_replan else 'No'}",
    })

    return {
        **state,
        "reflection_notes": notes,
        "reflection_score": reflection_score,
        "should_replan": needs_replan,
        "iteration_count": new_iteration,
        "messages": [*state.get("messages", []),
                     AIMessage(content=f"[Reflection] Quality score: {reflection_score:.2f} | Replanning: {needs_replan}")],
        "agent_log": agent_log,
    }


def should_replan_router(state: AgentState) -> str:
    """LangGraph conditional edge router for reflection loop."""
    if state.get("should_replan") and state.get("iteration_count", 0) < settings.max_reflection_loops:
        logger.info(f"[Reflection] Triggering replan (iteration {state['iteration_count']})")
        return "replan"
    return "continue"
