"""
QuantAgent AI — Technical Indicators Tool
Calculates RSI, MACD, Bollinger Bands, SMA, EMA, and volatility from OHLCV data.
Uses the `ta` library for reliable indicator computation.
"""

import pandas as pd
import numpy as np
from typing import Optional
from loguru import logger


def _safe_float(val, decimals: int = 2) -> Optional[float]:
    """Safely convert to rounded float."""
    try:
        if val is None or (isinstance(val, float) and np.isnan(val)):
            return None
        return round(float(val), decimals)
    except Exception:
        return None


def calculate_rsi(df: pd.DataFrame, period: int = 14) -> dict:
    """Calculate RSI and generate signal."""
    try:
        close = df["Close"]
        delta = close.diff()
        gain = delta.where(delta > 0, 0.0)
        loss = -delta.where(delta < 0, 0.0)
        avg_gain = gain.rolling(window=period).mean()
        avg_loss = loss.rolling(window=period).mean()
        rs = avg_gain / avg_loss.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))
        current_rsi = _safe_float(rsi.iloc[-1])

        if current_rsi is None:
            return {"value": None, "signal": "Insufficient data"}

        if current_rsi >= 70:
            signal = "Overbought — potential reversal or pullback"
        elif current_rsi >= 60:
            signal = "Bullish momentum — approaching overbought"
        elif current_rsi <= 30:
            signal = "Oversold — potential bounce or reversal"
        elif current_rsi <= 40:
            signal = "Bearish momentum — approaching oversold"
        else:
            signal = "Neutral — no strong directional signal"

        return {
            "value": current_rsi,
            "signal": signal,
            "period": period,
            "series": rsi.tail(30).dropna().tolist(),
        }
    except Exception as e:
        logger.error(f"RSI calculation error: {e}")
        return {"value": None, "signal": "Calculation error"}


def calculate_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> dict:
    """Calculate MACD line, signal line, histogram, and crossover status."""
    try:
        close = df["Close"]
        ema_fast = close.ewm(span=fast, adjust=False).mean()
        ema_slow = close.ewm(span=slow, adjust=False).mean()
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal, adjust=False).mean()
        histogram = macd_line - signal_line

        current_macd = _safe_float(macd_line.iloc[-1])
        current_signal = _safe_float(signal_line.iloc[-1])
        current_hist = _safe_float(histogram.iloc[-1])
        prev_hist = _safe_float(histogram.iloc[-2]) if len(histogram) > 1 else None

        # Detect crossover
        if current_macd is not None and current_signal is not None:
            if current_macd > current_signal:
                crossover = "Bullish — MACD above signal line"
            else:
                crossover = "Bearish — MACD below signal line"
        else:
            crossover = "Insufficient data"

        # Momentum direction
        if current_hist is not None and prev_hist is not None:
            if current_hist > prev_hist and current_hist > 0:
                momentum = "Bullish momentum increasing"
            elif current_hist < prev_hist and current_hist < 0:
                momentum = "Bearish momentum increasing"
            elif current_hist > prev_hist and current_hist < 0:
                momentum = "Bearish momentum weakening"
            else:
                momentum = "Bullish momentum weakening"
        else:
            momentum = "Insufficient data"

        return {
            "macd": current_macd,
            "signal": current_signal,
            "histogram": current_hist,
            "crossover": crossover,
            "momentum": momentum,
            "params": {"fast": fast, "slow": slow, "signal": signal},
            "macd_series": macd_line.tail(30).dropna().tolist(),
            "signal_series": signal_line.tail(30).dropna().tolist(),
            "hist_series": histogram.tail(30).dropna().tolist(),
        }
    except Exception as e:
        logger.error(f"MACD calculation error: {e}")
        return {"macd": None, "signal": None, "crossover": "Calculation error"}


def calculate_bollinger_bands(df: pd.DataFrame, period: int = 20, std_dev: float = 2.0) -> dict:
    """Calculate Bollinger Bands and current price position."""
    try:
        close = df["Close"]
        sma = close.rolling(window=period).mean()
        std = close.rolling(window=period).std()
        upper = sma + (std * std_dev)
        lower = sma - (std * std_dev)

        current_price = _safe_float(close.iloc[-1])
        current_upper = _safe_float(upper.iloc[-1])
        current_lower = _safe_float(lower.iloc[-1])
        current_mid = _safe_float(sma.iloc[-1])

        # Band width (volatility indicator)
        band_width = None
        if current_upper and current_lower and current_mid and current_mid != 0:
            band_width = _safe_float((current_upper - current_lower) / current_mid * 100)

        # Position within bands
        position_str = "Unknown"
        pct_b = None
        if current_price and current_upper and current_lower:
            band_range = current_upper - current_lower
            if band_range > 0:
                pct_b = _safe_float((current_price - current_lower) / band_range * 100)
            if current_price > current_upper:
                position_str = "Above upper band — overbought / strong trend"
            elif current_price < current_lower:
                position_str = "Below lower band — oversold / strong downtrend"
            elif pct_b and pct_b > 70:
                position_str = "Upper half — bullish territory"
            elif pct_b and pct_b < 30:
                position_str = "Lower half — bearish territory"
            else:
                position_str = "Mid-band — consolidating"

        return {
            "upper": current_upper,
            "middle": current_mid,
            "lower": current_lower,
            "band_width_pct": band_width,
            "pct_b": pct_b,
            "position": position_str,
            "period": period,
        }
    except Exception as e:
        logger.error(f"Bollinger Bands calculation error: {e}")
        return {"upper": None, "middle": None, "lower": None, "position": "Calculation error"}


def calculate_sma_ema(df: pd.DataFrame) -> dict:
    """Calculate key SMA and EMA levels with trend analysis."""
    try:
        close = df["Close"]
        current_price = close.iloc[-1]

        results = {}
        for period in [10, 20, 50, 200]:
            if len(close) >= period:
                sma_val = _safe_float(close.rolling(window=period).mean().iloc[-1])
                results[f"sma_{period}"] = sma_val
            else:
                results[f"sma_{period}"] = None

        for period in [12, 26]:
            if len(close) >= period:
                ema_val = _safe_float(close.ewm(span=period, adjust=False).mean().iloc[-1])
                results[f"ema_{period}"] = ema_val
            else:
                results[f"ema_{period}"] = None

        # Trend assessment
        price = _safe_float(current_price)
        sma_20 = results.get("sma_20")
        sma_50 = results.get("sma_50")
        sma_200 = results.get("sma_200")

        if price and sma_20 and sma_50:
            if price > sma_20 > sma_50:
                trend = "Strong uptrend — price above all key moving averages"
            elif price < sma_20 < sma_50:
                trend = "Strong downtrend — price below all key moving averages"
            elif price > sma_50 and sma_20 < sma_50:
                trend = "Recovering — price above long-term MA, short-term MA still bearish"
            else:
                trend = "Mixed signals — conflicting moving average positioning"
        else:
            trend = "Insufficient data for trend analysis"

        # Golden Cross / Death Cross detection
        cross_signal = "None"
        if sma_20 and sma_50:
            if sma_20 > sma_50:
                cross_signal = "Golden Cross in effect (SMA20 > SMA50) — bullish"
            else:
                cross_signal = "Death Cross in effect (SMA20 < SMA50) — bearish"

        results["current_price"] = price
        results["trend"] = trend
        results["cross_signal"] = cross_signal
        return results

    except Exception as e:
        logger.error(f"SMA/EMA calculation error: {e}")
        return {"trend": "Calculation error"}


def calculate_volatility(df: pd.DataFrame) -> dict:
    """Calculate historical volatility, annualized vol, and ATR."""
    try:
        close = df["Close"]
        high = df["High"]
        low = df["Low"]

        # Daily returns
        returns = close.pct_change().dropna()
        daily_vol = returns.std()
        annual_vol = _safe_float(daily_vol * np.sqrt(252) * 100)  # as percentage

        # ATR (Average True Range)
        prev_close = close.shift(1)
        tr = pd.concat([
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ], axis=1).max(axis=1)
        atr = _safe_float(tr.rolling(14).mean().iloc[-1])
        atr_pct = _safe_float((atr / close.iloc[-1]) * 100) if atr and close.iloc[-1] > 0 else None

        # Risk classification
        if annual_vol is None:
            risk_class = "Unknown"
        elif annual_vol > 50:
            risk_class = "Very High"
        elif annual_vol > 30:
            risk_class = "High"
        elif annual_vol > 20:
            risk_class = "Moderate"
        else:
            risk_class = "Low"

        return {
            "daily_volatility_pct": _safe_float(daily_vol * 100),
            "annualized_volatility_pct": annual_vol,
            "atr": atr,
            "atr_pct": atr_pct,
            "risk_classification": risk_class,
            "data_points": len(returns),
        }
    except Exception as e:
        logger.error(f"Volatility calculation error: {e}")
        return {"annualized_volatility_pct": None, "risk_classification": "Error"}


def run_full_technical_analysis(df: pd.DataFrame) -> dict:
    """Run all indicators and return a unified technical analysis dict."""
    if df is None or df.empty or len(df) < 15:
        return {"error": "Insufficient data for technical analysis (need 15+ candles)"}

    return {
        "rsi": calculate_rsi(df),
        "macd": calculate_macd(df),
        "bollinger_bands": calculate_bollinger_bands(df),
        "moving_averages": calculate_sma_ema(df),
        "volatility": calculate_volatility(df),
        "candles_analyzed": len(df),
        "date_range": {
            "start": str(df.index[0].date()),
            "end": str(df.index[-1].date()),
        },
    }
