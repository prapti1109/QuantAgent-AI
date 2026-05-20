"""
QuantAgent AI — Agent 1: Planner Agent
The brain of the system. Decomposes user intent into a structured research plan.
"""

import time
from datetime import datetime
from langchain_core.messages import HumanMessage, AIMessage
from backend.core.state import AgentState
from backend.utils.llm_factory import get_primary_llm
from loguru import logger


PLANNER_PROMPT = """You are a hedge fund strategist. Create a brief research plan.

Ticker: {ticker} | Style: {trading_style} | Horizon: {horizon}

Respond in this format:
RESEARCH_PLAN:
1. Market Research: [key data to gather]
2. Technical Analysis: [key indicators for this style]
3. Sentiment Analysis: [news factors]
4. Risk Assessment: [key risks]
5. Report Focus: [what recommendation should emphasize]

PRIORITY_SIGNALS: [3 most important factors]
"""


def planner_agent(state: AgentState) -> AgentState:
    """
    Planner Agent Node.
    Decomposes user query into a research plan and populates initial state context.
    """
    start_time = time.time()
    ticker = state["ticker"]
    trading_style = state["trading_style"]
    horizon = state["horizon"]

    logger.info(f"[Planner] Starting analysis for {ticker} | Style: {trading_style} | Horizon: {horizon}")

    llm = get_primary_llm(temperature=0.2)

    prompt = PLANNER_PROMPT.format(
        ticker=ticker,
        trading_style=trading_style,
        horizon=horizon,
        user_query=state["user_query"],
    )

    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        plan_text = response.content

        duration = round(time.time() - start_time, 2)
        logger.info(f"[Planner] Plan generated in {duration}s")

        agent_log = list(state.get("agent_log", []))
        agent_log.append({
            "agent": "Planner",
            "status": "completed",
            "timestamp": datetime.now().isoformat(),
            "duration_s": duration,
            "summary": f"Research plan created for {ticker}",
        })

        return {
            **state,
            "messages": [
                *state.get("messages", []),
                HumanMessage(content=state["user_query"]),
                AIMessage(content=plan_text),
            ],
            "agent_log": agent_log,
            "iteration_count": state.get("iteration_count", 0),
            "should_replan": False,
        }

    except Exception as e:
        logger.error(f"[Planner] Error: {e}")
        agent_log = list(state.get("agent_log", []))
        agent_log.append({
            "agent": "Planner",
            "status": "error",
            "timestamp": datetime.now().isoformat(),
            "duration_s": round(time.time() - start_time, 2),
            "summary": f"Error: {str(e)[:100]}",
        })
        error_log = list(state.get("error_log", []))
        error_log.append({"agent": "Planner", "error": str(e)})
        return {**state, "agent_log": agent_log, "error_log": error_log}
