"""
QuantAgent AI — Agent 4: Sentiment Analysis Agent
Analyzes financial news and assigns a quantified sentiment score using LLM reasoning.
"""

import re
import time
from datetime import datetime
from langchain_core.messages import AIMessage
from backend.core.state import AgentState
from backend.utils.llm_factory import get_fast_llm, get_primary_llm
from backend.tools.news_fetcher import fetch_rss_news, format_news_for_llm
from loguru import logger


SENTIMENT_PROMPT = """You are a Financial Sentiment Analyst specializing in market psychology.

TICKER: {ticker}
TRADING STYLE: {trading_style}

NEWS ARTICLES FOR ANALYSIS:
{news_text}

Analyze these news articles and provide:

1. SENTIMENT SCORE: A precise number from -1.0 (extremely bearish) to +1.0 (extremely bullish)
   - Be specific: 0.67 is better than "positive"
   - Weight recent news more heavily
   - Consider the trading style: swing traders care more about near-term catalysts

2. SENTIMENT LABEL: Choose one:
   Strongly Bullish | Moderately Bullish | Slightly Bullish | Neutral |
   Slightly Bearish | Moderately Bearish | Strongly Bearish

3. KEY DRIVERS: Top 3 news themes driving sentiment

4. SENTIMENT RATIONALE: 2-3 sentences explaining the overall sentiment

5. RISKS FROM NEWS: Any news-based risks not reflected in the price

Respond in EXACTLY this format:
SENTIMENT_SCORE: [number]
SENTIMENT_LABEL: [label]
KEY_DRIVERS:
- [driver 1]
- [driver 2]
- [driver 3]
SENTIMENT_RATIONALE: [2-3 sentences]
NEWS_RISKS: [1-2 sentences]
"""

LABEL_SCORE_MAP = {
    "strongly bullish": 0.8,
    "moderately bullish": 0.5,
    "slightly bullish": 0.25,
    "neutral": 0.0,
    "slightly bearish": -0.25,
    "moderately bearish": -0.5,
    "strongly bearish": -0.8,
}


def _parse_sentiment_response(text: str) -> dict:
    """Parse the structured LLM sentiment response."""
    result = {
        "sentiment_score": 0.0,
        "sentiment_label": "Neutral",
        "key_drivers": [],
        "sentiment_rationale": "",
        "news_risks": "",
    }

    # Extract score
    score_match = re.search(r"SENTIMENT_SCORE:\s*([-+]?\d*\.?\d+)", text)
    if score_match:
        score = float(score_match.group(1))
        result["sentiment_score"] = max(-1.0, min(1.0, score))

    # Extract label
    label_match = re.search(r"SENTIMENT_LABEL:\s*(.+)", text)
    if label_match:
        label = label_match.group(1).strip()
        result["sentiment_label"] = label
        # Fallback score from label if score not found
        if not score_match:
            result["sentiment_score"] = LABEL_SCORE_MAP.get(label.lower(), 0.0)

    # Extract key drivers
    drivers = re.findall(r"^-\s*(.+)$", text, re.MULTILINE)
    result["key_drivers"] = drivers[:3]

    # Extract rationale
    rat_match = re.search(r"SENTIMENT_RATIONALE:\s*(.+?)(?=NEWS_RISKS:|$)", text, re.DOTALL)
    if rat_match:
        result["sentiment_rationale"] = rat_match.group(1).strip()

    # Extract risks
    risk_match = re.search(r"NEWS_RISKS:\s*(.+?)$", text, re.DOTALL)
    if risk_match:
        result["news_risks"] = risk_match.group(1).strip()

    return result


def sentiment_agent(state: AgentState) -> AgentState:
    """Sentiment Analysis Agent Node."""
    start_time = time.time()
    ticker = state["ticker"]
    logger.info(f"[Sentiment] Fetching news and analyzing sentiment for {ticker}")

    # Fetch news
    articles = fetch_rss_news(ticker, max_articles=12)
    news_text = format_news_for_llm(articles)

    if not articles:
        logger.warning(f"[Sentiment] No news found for {ticker}")
        duration = round(time.time() - start_time, 2)
        agent_log = list(state.get("agent_log", []))
        agent_log.append({
            "agent": "Sentiment Analysis",
            "status": "completed",
            "timestamp": datetime.now().isoformat(),
            "duration_s": duration,
            "summary": "No news found — defaulting to Neutral sentiment",
        })
        return {
            **state,
            "news_articles": [],
            "sentiment_score": 0.0,
            "sentiment_label": "Neutral",
            "sentiment_rationale": "No recent news articles were found for sentiment analysis.",
            "agent_log": agent_log,
        }

    llm = get_fast_llm()
    prompt = SENTIMENT_PROMPT.format(
        ticker=ticker,
        trading_style=state["trading_style"],
        news_text=news_text,
    )

    try:
        response = llm.invoke(prompt)
        raw_text = response.content if hasattr(response, "content") else str(response)
        parsed = _parse_sentiment_response(raw_text)

        duration = round(time.time() - start_time, 2)
        logger.info(f"[Sentiment] Score={parsed['sentiment_score']:.2f} | Label={parsed['sentiment_label']} | {duration}s")

        agent_log = list(state.get("agent_log", []))
        agent_log.append({
            "agent": "Sentiment Analysis",
            "status": "completed",
            "timestamp": datetime.now().isoformat(),
            "duration_s": duration,
            "summary": f"{parsed['sentiment_label']} ({parsed['sentiment_score']:+.2f}) | {len(articles)} articles",
        })

        rationale_full = parsed["sentiment_rationale"]
        if parsed.get("news_risks"):
            rationale_full += f"\n\nNews-based risks: {parsed['news_risks']}"

        return {
            **state,
            "news_articles": articles,
            "sentiment_score": parsed["sentiment_score"],
            "sentiment_label": parsed["sentiment_label"],
            "sentiment_rationale": rationale_full,
            "messages": [*state.get("messages", []), AIMessage(content=f"[Sentiment] {parsed['sentiment_label']} ({parsed['sentiment_score']:+.2f})")],
            "agent_log": agent_log,
        }

    except Exception as e:
        logger.error(f"[Sentiment] Error: {e}")
        agent_log = list(state.get("agent_log", []))
        agent_log.append({"agent": "Sentiment Analysis", "status": "error",
                          "timestamp": datetime.now().isoformat(), "duration_s": round(time.time() - start_time, 2),
                          "summary": str(e)[:100]})
        error_log = list(state.get("error_log", []))
        error_log.append({"agent": "Sentiment Analysis", "error": str(e)})
        return {**state, "news_articles": articles, "sentiment_score": 0.0,
                "sentiment_label": "Neutral", "agent_log": agent_log, "error_log": error_log}
