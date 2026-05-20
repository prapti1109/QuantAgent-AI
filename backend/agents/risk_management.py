"""
QuantAgent AI — Agent 6: Risk Management Agent
Calculates quantitative risk metrics and assigns risk level with stop-loss guidance.
"""

import re
import time
from datetime import datetime
from langchain_core.messages import AIMessage
from backend.core.state import AgentState
from backend.utils.llm_factory import get_primary_llm
from loguru import logger


RISK_PROMPT = """You are the Chief Risk Officer at an elite quantitative hedge fund.

TICKER: {ticker}
TRADING STYLE: {trading_style}
HORIZON: {horizon}

QUANTITATIVE RISK METRICS:
- Annualized Volatility: {annual_vol}%
- ATR (14-period): {atr} ({atr_pct}% of price)
- Volatility Classification: {vol_class}
- Current Price: ${current_price}
- 52-Week Range: ${week_low} — ${week_high}
- Beta: {beta}
- Sentiment Score: {sentiment} ({sentiment_label})
- RSI: {rsi}
- MACD Momentum: {momentum}

MARKET CONTEXT:
{market_summary}

Provide a comprehensive risk assessment:

RISK_LEVEL: [LOW/MODERATE/HIGH/CRITICAL]
RISK_SCORE: [0.0-1.0, where 1.0 is maximum risk]
STOP_LOSS_PCT: [suggested stop-loss as percentage, e.g., 5.0]
POSITION_SIZE: [Small/Moderate/Large]

RISK_FACTORS:
1. [Key risk 1]
2. [Key risk 2]
3. [Key risk 3]

RISK_RATIONALE: [2-3 sentences explaining the overall risk profile]
RISK_MITIGATION: [1-2 sentences on how to manage this risk]

Consider: volatility, momentum, fundamental risk, macro risk, and position sizing principles.
Higher volatility and momentum stocks warrant tighter stops and smaller positions.
"""

RISK_THRESHOLDS = {
    "LOW": (0.0, 0.25),
    "MODERATE": (0.25, 0.50),
    "HIGH": (0.50, 0.75),
    "CRITICAL": (0.75, 1.0),
}


def _calculate_risk_score(vol: dict, sentiment_score: float, rsi_value) -> float:
    """Compute a composite risk score from quantitative metrics."""
    score = 0.0

    # Volatility component (0-0.4)
    annual_vol = vol.get("annualized_volatility_pct")
    if annual_vol:
        vol_score = min(annual_vol / 100, 1.0) * 0.4
        score += vol_score

    # Sentiment extremity (0-0.2) — extreme sentiment = higher risk
    sentiment_score_abs = abs(sentiment_score)
    score += (sentiment_score_abs if sentiment_score < 0 else sentiment_score_abs * 0.5) * 0.2

    # RSI overbought/oversold risk (0-0.2)
    if rsi_value and isinstance(rsi_value, (int, float)):
        if rsi_value >= 75 or rsi_value <= 25:
            score += 0.2
        elif rsi_value >= 65 or rsi_value <= 35:
            score += 0.1

    # ATR component (0-0.2)
    atr_pct = vol.get("atr_pct")
    if atr_pct:
        atr_score = min(atr_pct / 10, 1.0) * 0.2
        score += atr_score

    return round(min(1.0, score), 3)


def _score_to_level(score: float) -> str:
    for level, (low, high) in RISK_THRESHOLDS.items():
        if low <= score < high:
            return level
    return "CRITICAL"


def _parse_risk_response(text: str) -> dict:
    result = {}
    patterns = {
        "risk_level": r"RISK_LEVEL:\s*(LOW|MODERATE|HIGH|CRITICAL)",
        "risk_score": r"RISK_SCORE:\s*([\d.]+)",
        "stop_loss_pct": r"STOP_LOSS_PCT:\s*([\d.]+)",
        "position_size": r"POSITION_SIZE:\s*(\w+)",
    }
    for key, pat in patterns.items():
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            val = m.group(1).strip()
            if key in ("risk_score", "stop_loss_pct"):
                try:
                    result[key] = float(val)
                except Exception:
                    pass
            else:
                result[key] = val

    rat_m = re.search(r"RISK_RATIONALE:\s*(.+?)(?=RISK_MITIGATION:|$)", text, re.DOTALL)
    if rat_m:
        result["risk_rationale"] = rat_m.group(1).strip()
    mit_m = re.search(r"RISK_MITIGATION:\s*(.+?)$", text, re.DOTALL)
    if mit_m:
        result["risk_mitigation"] = mit_m.group(1).strip()

    return result


def risk_management_agent(state: AgentState) -> AgentState:
    """Risk Management Agent Node."""
    start_time = time.time()
    ticker = state["ticker"]
    logger.info(f"[Risk] Assessing risk for {ticker}")

    tech = state.get("technical_signals") or {}
    market = state.get("market_data") or {}
    sentiment_score = state.get("sentiment_score") or 0.0
    sentiment_label = state.get("sentiment_label") or "Neutral"
    vol = tech.get("volatility", {})
    rsi = tech.get("rsi", {})
    macd = tech.get("macd", {})

    # Compute quantitative risk score
    rsi_value = rsi.get("value")
    quant_score = _calculate_risk_score(vol, sentiment_score, rsi_value)

    risk_details = {
        "volatility_annualized": vol.get("annualized_volatility_pct", "N/A"),
        "volatility_class": vol.get("risk_classification", "Unknown"),
        "atr": vol.get("atr", "N/A"),
        "atr_pct": vol.get("atr_pct", "N/A"),
        "beta": market.get("beta", "N/A"),
        "quant_risk_score": quant_score,
    }

    llm = get_primary_llm()
    prompt = RISK_PROMPT.format(
        ticker=ticker,
        trading_style=state["trading_style"],
        horizon=state["horizon"],
        annual_vol=vol.get("annualized_volatility_pct", "N/A"),
        atr=vol.get("atr", "N/A"),
        atr_pct=vol.get("atr_pct", "N/A"),
        vol_class=vol.get("risk_classification", "Unknown"),
        current_price=market.get("current_price", "N/A"),
        week_low=market.get("week_52_low", "N/A"),
        week_high=market.get("week_52_high", "N/A"),
        beta=market.get("beta", "N/A"),
        sentiment=f"{sentiment_score:+.2f}",
        sentiment_label=sentiment_label,
        rsi=rsi_value or "N/A",
        momentum=macd.get("momentum", "N/A"),
        market_summary=market.get("market_summary", "No market summary available.")[:400],
    )

    try:
        response = llm.invoke(prompt)
        raw_text = response.content if hasattr(response, "content") else str(response)
        parsed = _parse_risk_response(raw_text)

        risk_level = parsed.get("risk_level") or _score_to_level(quant_score)
        risk_score = parsed.get("risk_score", quant_score)
        stop_loss = parsed.get("stop_loss_pct", max(3.0, quant_score * 15))
        position_size = parsed.get("position_size", "Moderate")
        risk_rationale = parsed.get("risk_rationale", "")
        if parsed.get("risk_mitigation"):
            risk_rationale += f"\n\nMitigation: {parsed['risk_mitigation']}"

        risk_details["llm_risk_level"] = risk_level
        risk_details["risk_rationale"] = risk_rationale

    except Exception as e:
        logger.error(f"[Risk] LLM error: {e}")
        risk_level = _score_to_level(quant_score)
        risk_score = quant_score
        stop_loss = max(3.0, quant_score * 15)
        position_size = "Moderate"
        risk_rationale = f"Quantitative risk score: {quant_score:.2f}. LLM analysis unavailable."

    duration = round(time.time() - start_time, 2)
    logger.info(f"[Risk] Level={risk_level} | Score={risk_score:.2f} | Stop={stop_loss:.1f}% | {duration}s")

    agent_log = list(state.get("agent_log", []))
    agent_log.append({
        "agent": "Risk Management",
        "status": "completed",
        "timestamp": datetime.now().isoformat(),
        "duration_s": duration,
        "summary": f"Risk: {risk_level} (score={risk_score:.2f}) | Stop-loss: {stop_loss:.1f}%",
    })

    return {
        **state,
        "risk_level": risk_level,
        "risk_score": risk_score,
        "stop_loss_pct": stop_loss,
        "position_size": position_size,
        "risk_details": risk_details,
        "messages": [*state.get("messages", []),
                     AIMessage(content=f"[Risk Management] Level: {risk_level} | Stop-loss: {stop_loss:.1f}%")],
        "agent_log": agent_log,
    }
