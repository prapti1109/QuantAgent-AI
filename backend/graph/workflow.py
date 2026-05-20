"""
QuantAgent AI — LangGraph Workflow Engine
Assembles all 10 agents into a stateful StateGraph with reflection loops.
"""

from langgraph.graph import StateGraph, END, START
from langgraph.checkpoint.memory import MemorySaver

from backend.core.state import AgentState
from backend.agents.planner import planner_agent
from backend.agents.market_research import market_research_agent
from backend.agents.technical_analysis import technical_analysis_agent
from backend.agents.sentiment import sentiment_agent
from backend.agents.rag_agent import rag_agent
from backend.agents.risk_management import risk_management_agent
from backend.agents.debate import debate_agent
from backend.agents.reflection import reflection_agent, should_replan_router
from backend.agents.portfolio import portfolio_agent
from backend.agents.report_generator import report_generator_agent
from loguru import logger


def build_graph(use_memory: bool = True):
    """
    Build and compile the LangGraph StateGraph.

    Workflow:
        START
          → planner
          → market_research
          → technical_analysis  ┐
          → sentiment           ├─ (parallel conceptually, sequential in graph)
          → rag                 ┘
          → risk_management
          → debate
          → reflection ──[replan]──→ market_research (loop)
                       └─[continue]→ portfolio
          → report_generator
          → END
    """
    graph = StateGraph(AgentState)

    # Register all agent nodes
    graph.add_node("planner", planner_agent)
    graph.add_node("market_research", market_research_agent)
    graph.add_node("technical_analysis", technical_analysis_agent)
    graph.add_node("sentiment", sentiment_agent)
    graph.add_node("rag", rag_agent)
    graph.add_node("risk_management", risk_management_agent)
    graph.add_node("debate", debate_agent)
    graph.add_node("reflection", reflection_agent)
    graph.add_node("portfolio", portfolio_agent)
    graph.add_node("report_generator", report_generator_agent)

    # Linear edges (main pipeline)
    graph.add_edge(START, "planner")
    graph.add_edge("planner", "market_research")
    graph.add_edge("market_research", "technical_analysis")
    graph.add_edge("technical_analysis", "sentiment")
    graph.add_edge("sentiment", "rag")
    graph.add_edge("rag", "risk_management")
    graph.add_edge("risk_management", "debate")
    graph.add_edge("debate", "reflection")

    # Conditional edge: reflection → replan loop OR continue
    graph.add_conditional_edges(
        "reflection",
        should_replan_router,
        {
            "replan": "market_research",   # Loop back for more data
            "continue": "portfolio",        # Proceed to final stages
        },
    )

    graph.add_edge("portfolio", "report_generator")
    graph.add_edge("report_generator", END)

    # Compile with optional memory checkpointer
    checkpointer = MemorySaver() if use_memory else None
    compiled = graph.compile(checkpointer=checkpointer)

    logger.info("[Graph] LangGraph workflow compiled successfully")
    return compiled


# Singleton compiled graph
_graph = None


def get_graph():
    """Get or create the compiled graph singleton."""
    global _graph
    if _graph is None:
        _graph = build_graph(use_memory=True)
    return _graph


async def run_analysis(
    ticker: str,
    trading_style: str,
    horizon: str,
    session_id: str,
) -> dict:
    """
    Execute the full analysis pipeline for a given ticker.
    Returns the final AgentState as a dict.
    """
    from backend.core.state import create_initial_state

    initial_state = create_initial_state(
        ticker=ticker,
        trading_style=trading_style,
        horizon=horizon,
        session_id=session_id,
    )

    graph = get_graph()
    config = {"configurable": {"thread_id": session_id}}

    logger.info(f"[Graph] Starting analysis: {ticker} | {trading_style} | {horizon} | session={session_id}")

    try:
        final_state = await graph.ainvoke(initial_state, config=config)
        logger.info(f"[Graph] Analysis complete for {ticker} | Recommendation: {final_state.get('recommendation')}")
        return dict(final_state)
    except Exception as e:
        logger.error(f"[Graph] Pipeline error for {ticker}: {e}")
        raise


async def stream_analysis(
    ticker: str,
    trading_style: str,
    horizon: str,
    session_id: str,
):
    """
    Stream analysis events node-by-node.
    Yields dicts with agent updates for SSE streaming.
    """
    from backend.core.state import create_initial_state

    initial_state = create_initial_state(
        ticker=ticker,
        trading_style=trading_style,
        horizon=horizon,
        session_id=session_id,
    )

    graph = get_graph()
    config = {"configurable": {"thread_id": session_id}}

    async for event in graph.astream(initial_state, config=config, stream_mode="updates"):
        for node_name, node_output in event.items():
            agent_log = node_output.get("agent_log", [])
            latest_log = agent_log[-1] if agent_log else {}
            yield {
                "node": node_name,
                "status": latest_log.get("status", "running"),
                "summary": latest_log.get("summary", ""),
                "duration_s": latest_log.get("duration_s", 0),
                "state_snapshot": {
                    "recommendation": node_output.get("recommendation"),
                    "risk_level": node_output.get("risk_level"),
                    "sentiment_score": node_output.get("sentiment_score"),
                    "reflection_score": node_output.get("reflection_score"),
                },
            }
