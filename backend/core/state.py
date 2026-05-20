"""
QuantAgent AI — LangGraph Agent State Definition

The AgentState is the single source of truth passed between all nodes
in the LangGraph workflow. All agents READ from and WRITE to this state.
"""

from typing import TypedDict, Annotated, Optional
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    # --- User Input ---
    ticker: str                          # e.g., "NVDA"
    trading_style: str                   # e.g., "swing", "momentum", "value"
    horizon: str                         # e.g., "1w", "1m", "3m"
    user_query: str                      # Original user query

    # --- Conversation / LLM Messages ---
    messages: Annotated[list, add_messages]

    # --- Market Research Output ---
    market_data: Optional[dict]          # Price, volume, earnings, fundamentals
    ohlcv_available: bool                # Whether historical OHLCV was retrieved

    # --- Technical Analysis Output ---
    technical_signals: Optional[dict]   # RSI, MACD, BB, SMA, EMA values + signals
    technical_summary: Optional[str]    # LLM narrative of technical signals

    # --- Sentiment Analysis Output ---
    news_articles: Optional[list]       # Raw fetched news
    sentiment_score: Optional[float]    # -1.0 (bearish) to +1.0 (bullish)
    sentiment_label: Optional[str]      # "Strongly Bullish" / "Neutral" / etc.
    sentiment_rationale: Optional[str]  # LLM reasoning for sentiment

    # --- RAG Output ---
    rag_context: Optional[str]          # Retrieved document chunks as string
    rag_sources: Optional[list]         # Source metadata

    # --- Risk Assessment Output ---
    risk_level: Optional[str]           # "LOW" / "MODERATE" / "HIGH" / "CRITICAL"
    risk_score: Optional[float]         # 0.0 to 1.0
    stop_loss_pct: Optional[float]      # Suggested stop-loss percentage
    position_size: Optional[str]        # "Small" / "Moderate" / "Large"
    risk_details: Optional[dict]        # Volatility, beta, drawdown metrics

    # --- Debate Output ---
    bull_case: Optional[str]            # Bull agent arguments
    bear_case: Optional[str]            # Bear agent arguments
    debate_synthesis: Optional[str]     # Moderator synthesis of the debate
    debate_transcript: Optional[list]   # Structured debate for visualization

    # --- Reflection Output ---
    reflection_notes: Optional[str]     # Self-critique notes
    reflection_score: Optional[float]   # 0.0–1.0, quality of reasoning
    should_replan: bool                 # Trigger replanning loop
    iteration_count: int                # Guard against infinite loops

    # --- Portfolio Output ---
    allocation_pct: Optional[float]     # Suggested portfolio allocation %
    portfolio_notes: Optional[str]      # Diversification / sizing notes

    # --- Final Report ---
    final_report_md: Optional[str]      # Full Markdown report
    final_report_json: Optional[dict]   # Structured JSON version
    recommendation: Optional[str]       # "BUY" / "SELL" / "HOLD" / "WATCH"
    confidence: Optional[str]           # "High" / "Medium" / "Low"

    # --- Execution Metadata ---
    agent_log: list                     # List of {agent, status, timestamp, duration}
    session_id: Optional[str]           # Unique analysis session ID
    error_log: list                     # Any non-fatal errors during execution


def create_initial_state(
    ticker: str,
    trading_style: str,
    horizon: str,
    session_id: str,
) -> AgentState:
    """Create a fresh initial AgentState for a new analysis."""
    return AgentState(
        ticker=ticker.upper().strip(),
        trading_style=trading_style,
        horizon=horizon,
        user_query=f"Analyze {ticker.upper()} for {trading_style} trading over {horizon} horizon.",
        messages=[],
        market_data=None,
        ohlcv_available=False,
        technical_signals=None,
        technical_summary=None,
        news_articles=None,
        sentiment_score=None,
        sentiment_label=None,
        sentiment_rationale=None,
        rag_context=None,
        rag_sources=None,
        risk_level=None,
        risk_score=None,
        stop_loss_pct=None,
        position_size=None,
        risk_details=None,
        bull_case=None,
        bear_case=None,
        debate_synthesis=None,
        debate_transcript=None,
        reflection_notes=None,
        reflection_score=None,
        should_replan=False,
        iteration_count=0,
        allocation_pct=None,
        portfolio_notes=None,
        final_report_md=None,
        final_report_json=None,
        recommendation=None,
        confidence=None,
        agent_log=[],
        session_id=session_id,
        error_log=[],
    )
