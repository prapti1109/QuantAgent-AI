"""
QuantAgent AI — News Fetcher Tool
Retrieves financial news from RSS feeds for LLM sentiment analysis.
"""

import feedparser
from datetime import datetime, timedelta
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

RSS_SOURCES = {
    "yahoo_ticker": "https://finance.yahoo.com/rss/headline?s={ticker}",
    "general": [
        "https://finance.yahoo.com/news/rssindex",
        "https://feeds.marketwatch.com/marketwatch/topstories/",
    ],
}

BULLISH_KEYWORDS = ["surges","soars","rallies","beats","record","growth","upgrade","outperform","buy","bullish","breakout","strong","profit"]
BEARISH_KEYWORDS = ["drops","falls","misses","decline","downgrade","underperform","sell","bearish","crash","loss","investigation","recall"]


def _parse_date(entry):
    for attr in ["published_parsed", "updated_parsed"]:
        val = getattr(entry, attr, None)
        if val:
            try:
                import time
                return datetime.fromtimestamp(time.mktime(val))
            except Exception:
                pass
    return None


def _quick_sentiment(title: str, summary: str) -> str:
    text = (title + " " + summary).lower()
    b = sum(1 for kw in BULLISH_KEYWORDS if kw in text)
    r = sum(1 for kw in BEARISH_KEYWORDS if kw in text)
    return "positive" if b > r else "negative" if r > b else "neutral"


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=3))
def _fetch_feed(url: str) -> list:
    try:
        feed = feedparser.parse(url, request_headers={"User-Agent": "Mozilla/5.0"})
        return feed.entries
    except Exception as e:
        logger.warning(f"[News] Feed failed {url}: {e}")
        return []


def fetch_rss_news(ticker: str, max_articles: int = 15, days_back: int = 7) -> list[dict]:
    """Fetch recent financial news for a ticker. Returns list of article dicts."""
    articles = []
    seen = set()
    cutoff = datetime.now() - timedelta(days=days_back)
    ticker_upper = ticker.upper()

    # Ticker-specific + general feeds
    all_entries = _fetch_feed(RSS_SOURCES["yahoo_ticker"].format(ticker=ticker_upper))
    for url in RSS_SOURCES["general"]:
        all_entries += _fetch_feed(url)

    for entry in all_entries:
        title = getattr(entry, "title", "")
        summary = getattr(entry, "summary", "")[:400]
        link = getattr(entry, "link", "")
        if not title or title.lower()[:60] in seen:
            continue
        seen.add(title.lower()[:60])

        pub = _parse_date(entry)
        if pub and pub < cutoff:
            continue

        articles.append({
            "title": title,
            "summary": summary,
            "source": "RSS Feed",
            "published": pub.strftime("%Y-%m-%d") if pub else "Unknown",
            "url": link,
            "sentiment_hint": _quick_sentiment(title, summary),
        })
        if len(articles) >= max_articles:
            break

    logger.info(f"[News] {len(articles)} articles fetched for {ticker_upper}")
    return articles


def format_news_for_llm(articles: list[dict]) -> str:
    """Format articles as a concise string for LLM prompt injection."""
    if not articles:
        return "No recent news articles found."
    lines = [f"Recent News ({len(articles)} articles):\n"]
    for i, a in enumerate(articles, 1):
        lines.append(f"{i}. [{a['published']}] {a['title']}\n   {a['summary'][:200]}\n   Hint: {a['sentiment_hint']}\n")
    return "\n".join(lines)
