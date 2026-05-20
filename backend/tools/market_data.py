"""
QuantAgent AI — Market Data Tool
Retrieves stock data from yfinance with structured output.
"""

import yfinance as yf
import pandas as pd
from datetime import datetime
from typing import Optional
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential


PERIOD_MAP = {
    "1d": "5d",
    "1w": "1mo",
    "1m": "3mo",
    "3m": "6mo",
    "6m": "1y",
    "1y": "2y",
}

INTERVAL_MAP = {
    "1d": "15m",
    "1w": "1d",
    "1m": "1d",
    "3m": "1d",
    "6m": "1wk",
    "1y": "1wk",
}


def _format_large_number(n) -> str:
    """Format large numbers to human-readable strings."""
    if n is None or (isinstance(n, float) and pd.isna(n)):
        return "N/A"
    try:
        n = float(n)
        if n >= 1e12:
            return f"${n/1e12:.2f}T"
        elif n >= 1e9:
            return f"${n/1e9:.2f}B"
        elif n >= 1e6:
            return f"${n/1e6:.2f}M"
        else:
            return f"${n:,.0f}"
    except Exception:
        return str(n)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=5))
def get_stock_info(ticker: str) -> dict:
    """
    Get comprehensive stock information.
    Returns fundamentals, price, and key metrics.
    """
    try:
        stock = yf.Ticker(ticker)
        info = stock.info

        current_price = info.get("currentPrice") or info.get("regularMarketPrice")
        prev_close = info.get("previousClose") or info.get("regularMarketPreviousClose")

        result = {
            "ticker": ticker.upper(),
            "company_name": info.get("longName", ticker),
            "sector": info.get("sector", "N/A"),
            "industry": info.get("industry", "N/A"),
            "country": info.get("country", "N/A"),
            "current_price": round(float(current_price), 2) if current_price else "N/A",
            "previous_close": round(float(prev_close), 2) if prev_close else "N/A",
            "price_change": None,
            "price_change_pct": None,
            "week_52_high": info.get("fiftyTwoWeekHigh", "N/A"),
            "week_52_low": info.get("fiftyTwoWeekLow", "N/A"),
            "volume": info.get("volume", 0),
            "avg_volume": info.get("averageVolume", 0),
            "market_cap": _format_large_number(info.get("marketCap")),
            "pe_ratio": round(info.get("trailingPE", 0), 2) if info.get("trailingPE") else "N/A",
            "forward_pe": round(info.get("forwardPE", 0), 2) if info.get("forwardPE") else "N/A",
            "peg_ratio": info.get("pegRatio", "N/A"),
            "price_to_book": round(info.get("priceToBook", 0), 2) if info.get("priceToBook") else "N/A",
            "dividend_yield": f"{info.get('dividendYield', 0)*100:.2f}%" if info.get("dividendYield") else "None",
            "beta": round(info.get("beta", 1.0), 2) if info.get("beta") else "N/A",
            "eps_ttm": info.get("trailingEps", "N/A"),
            "revenue_growth": f"{info.get('revenueGrowth', 0)*100:.1f}%" if info.get("revenueGrowth") else "N/A",
            "profit_margin": f"{info.get('profitMargins', 0)*100:.1f}%" if info.get("profitMargins") else "N/A",
            "analyst_target": info.get("targetMeanPrice", "N/A"),
            "recommendation_mean": info.get("recommendationMean", "N/A"),
            "short_ratio": info.get("shortRatio", "N/A"),
            "description": info.get("longBusinessSummary", "")[:500] + "..." if info.get("longBusinessSummary") else "N/A",
        }

        # Calculate price change
        if isinstance(result["current_price"], float) and isinstance(result["previous_close"], float):
            change = result["current_price"] - result["previous_close"]
            change_pct = (change / result["previous_close"]) * 100
            result["price_change"] = round(change, 2)
            result["price_change_pct"] = round(change_pct, 2)

        logger.info(f"[MarketData] Fetched info for {ticker}")
        return result

    except Exception as e:
        logger.error(f"[MarketData] Error fetching {ticker}: {e}")
        return {
            "ticker": ticker.upper(),
            "company_name": ticker,
            "error": str(e),
            "current_price": "N/A",
        }


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=5))
def get_ohlcv(ticker: str, horizon: str = "1w") -> Optional[pd.DataFrame]:
    """
    Get OHLCV historical data for the given horizon.
    Returns a pandas DataFrame with columns: Open, High, Low, Close, Volume.
    """
    try:
        period = PERIOD_MAP.get(horizon, "1mo")
        interval = INTERVAL_MAP.get(horizon, "1d")

        stock = yf.Ticker(ticker)
        df = stock.history(period=period, interval=interval)

        if df.empty:
            logger.warning(f"[MarketData] Empty OHLCV for {ticker}")
            return None

        df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
        df.index = pd.to_datetime(df.index)
        df = df.dropna()

        logger.info(f"[MarketData] Fetched {len(df)} OHLCV candles for {ticker} (period={period}, interval={interval})")
        return df

    except Exception as e:
        logger.error(f"[MarketData] OHLCV error for {ticker}: {e}")
        return None


def get_earnings(ticker: str) -> dict:
    """Get recent earnings data (EPS, Revenue, surprises)."""
    try:
        stock = yf.Ticker(ticker)
        earnings = stock.earnings_history

        if earnings is None or earnings.empty:
            return {"available": False, "data": []}

        records = []
        for _, row in earnings.tail(4).iterrows():
            records.append({
                "quarter": str(row.get("period", "N/A")),
                "eps_estimate": row.get("epsEstimate", "N/A"),
                "eps_actual": row.get("epsActual", "N/A"),
                "eps_difference": row.get("epsDifference", "N/A"),
                "surprise_pct": row.get("surprisePercent", "N/A"),
            })

        logger.info(f"[MarketData] Fetched earnings for {ticker}")
        return {"available": True, "data": records}

    except Exception as e:
        logger.error(f"[MarketData] Earnings error for {ticker}: {e}")
        return {"available": False, "error": str(e)}


def get_volume_profile(df: pd.DataFrame) -> dict:
    """Analyze volume trend from OHLCV DataFrame."""
    if df is None or df.empty or len(df) < 5:
        return {"trend": "Unknown", "avg_volume": 0}

    recent_vol = df["Volume"].tail(5).mean()
    older_vol = df["Volume"].head(max(5, len(df) - 5)).mean()

    if recent_vol > older_vol * 1.2:
        trend = "Increasing"
    elif recent_vol < older_vol * 0.8:
        trend = "Decreasing"
    else:
        trend = "Stable"

    return {
        "trend": trend,
        "recent_avg_volume": int(recent_vol),
        "historical_avg_volume": int(older_vol),
        "volume_ratio": round(recent_vol / older_vol, 2) if older_vol > 0 else 1.0,
    }
