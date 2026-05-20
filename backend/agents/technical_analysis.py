"""
QuantAgent AI — Agent 3: Technical Analysis Agent
Calculates all indicators and generates an LLM-synthesized technical narrative.
"""

import json
import time
from datetime import datetime
import pandas as pd
from langchain_core.messages import AIMessage
from backend.core.state import AgentState
from backend.utils.llm_factory import get_primary_llm
from backend.tools.technical_indicators import run_full_technical_analysis
from loguru import logger


TECHNICAL_PROMPT = """You are a Senior Technical Analyst at an elite hedge fund.

TICKER: {ticker}
TRADING STYLE: {trading_style}
HORIZON: {horizon}

CALCULATED INDICATORS:
RSI ({rsi_period}-period): {rsi_value} — {rsi_signal}
MACD: Line={macd}, Signal={signal_line}, Histogram={histogram}
  Crossover: {crossover}
  Momentum: {momentum}
Bollinger Bands: Upper={bb_upper}, Middle={bb_mid}, Lower={bb_lower}
  Price Position: {bb_position} (B%={pct_b})
Moving Averages:
  SMA10={sma_10}, SMA20={sma_20}, SMA50={sma_50}
  EMA12={ema_12}, EMA26={ema_26}
  Trend: {ma_trend}
  Cross Signal: {cross_signal}
Volatility: {annual_vol}% annualized | ATR: {atr} ({atr_pct}% of price)
Data Range: {date_start} to {date_end} ({candles} candles)

Write a professional technical analysis narrative (200-250 words):
1. Overall technical bias (bullish/bearish/neutral) and confidence level
2. Most significant signals for {trading_style} trading
3. Key price levels (support/resistance implied by indicators)
4. Entry timing guidance based on current indicator state
5. Technical risks or divergences to watch

End with: TECHNICAL_BIAS: [BULLISH/BEARISH/NEUTRAL] | CONFIDENCE: [High/Medium/Low]
"""


def _reconstruct_ohlcv(market_data: dict) -> pd.DataFrame | None:
    """Reconstruct OHLCV DataFrame from stored JSON in market_data."""
    try:
        ohlcv_json = market_data.get("_ohlcv_json")
        if not ohlcv_json:
            return None
        records = json.loads(ohlcv_json)
        df = pd.DataFrame(records)
        date_col = next((c for c in ["Datetime", "Date", "index"] if c in df.columns), None)
        if date_col:
            df["Datetime"] = pd.to_datetime(df[date_col])
        else:
            df["Datetime"] = pd.date_range(end=pd.Timestamp.now(), periods=len(df), freq="D")
        df = df.set_index("Datetime")
        for col in ["Open", "High", "Low", "Close", "Volume"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        return df[["Open", "High", "Low", "Close", "Volume"]].dropna()
    except Exception as e:
        logger.error(f"[TechAnalysis] OHLCV reconstruction error: {e}")
        return None


def technical_analysis_agent(state: AgentState) -> AgentState:
    """Technical Analysis Agent Node."""
    start_time = time.time()
    ticker = state["ticker"]
    logger.info(f"[TechAnalysis] Running indicators for {ticker}")

    market_data = state.get("market_data") or {}
    df = _reconstruct_ohlcv(market_data)

    if df is None or df.empty:
        logger.warning(f"[TechAnalysis] No OHLCV data — using fallback narrative")
        signals = {"error": "No OHLCV data available"}
        summary = "Technical analysis could not be performed — historical price data unavailable."
    else:
        signals = run_full_technical_analysis(df)
        rsi = signals.get("rsi", {})
        macd = signals.get("macd", {})
        bb = signals.get("bollinger_bands", {})
        ma = signals.get("moving_averages", {})
        vol = signals.get("volatility", {})

        llm = get_primary_llm()
        prompt = TECHNICAL_PROMPT.format(
            ticker=ticker,
            trading_style=state["trading_style"],
            horizon=state["horizon"],
            rsi_period=rsi.get("period", 14),
            rsi_value=rsi.get("value", "N/A"),
            rsi_signal=rsi.get("signal", "N/A"),
            macd=macd.get("macd", "N/A"),
            signal_line=macd.get("signal", "N/A"),
            histogram=macd.get("histogram", "N/A"),
            crossover=macd.get("crossover", "N/A"),
            momentum=macd.get("momentum", "N/A"),
            bb_upper=bb.get("upper", "N/A"),
            bb_mid=bb.get("middle", "N/A"),
            bb_lower=bb.get("lower", "N/A"),
            bb_position=bb.get("position", "N/A"),
            pct_b=bb.get("pct_b", "N/A"),
            sma_10=ma.get("sma_10", "N/A"),
            sma_20=ma.get("sma_20", "N/A"),
            sma_50=ma.get("sma_50", "N/A"),
            ema_12=ma.get("ema_12", "N/A"),
            ema_26=ma.get("ema_26", "N/A"),
            ma_trend=ma.get("trend", "N/A"),
            cross_signal=ma.get("cross_signal", "N/A"),
            annual_vol=vol.get("annualized_volatility_pct", "N/A"),
            atr=vol.get("atr", "N/A"),
            atr_pct=vol.get("atr_pct", "N/A"),
            date_start=signals.get("date_range", {}).get("start", "N/A"),
            date_end=signals.get("date_range", {}).get("end", "N/A"),
            candles=signals.get("candles_analyzed", "N/A"),
        )

        try:
            response = llm.invoke(prompt)
            summary = response.content if hasattr(response, "content") else str(response)
        except Exception as e:
            logger.error(f"[TechAnalysis] LLM error: {e}")
            summary = f"Technical indicators calculated but LLM synthesis failed: {e}"

    duration = round(time.time() - start_time, 2)
    logger.info(f"[TechAnalysis] Completed in {duration}s")

    agent_log = list(state.get("agent_log", []))
    agent_log.append({
        "agent": "Technical Analysis",
        "status": "completed",
        "timestamp": datetime.now().isoformat(),
        "duration_s": duration,
        "summary": f"RSI={signals.get('rsi', {}).get('value', 'N/A')} | MACD={signals.get('macd', {}).get('crossover', 'N/A')[:20]}",
    })

    return {
        **state,
        "technical_signals": signals,
        "technical_summary": summary,
        "messages": [*state.get("messages", []), AIMessage(content=f"[Technical Analysis] {summary}")],
        "agent_log": agent_log,
    }
