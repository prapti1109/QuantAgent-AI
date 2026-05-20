"""
QuantAgent AI — Plotly Charts Component
Candlestick, RSI, MACD, sentiment gauge, and risk gauge charts.
"""

import json
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np


COLORS = {
    "bg": "#0d0d1a",
    "panel": "#13132b",
    "accent": "#6c63ff",
    "accent2": "#00d4ff",
    "green": "#00e676",
    "red": "#ff5252",
    "yellow": "#ffd740",
    "text": "#e0e0e0",
    "subtext": "#9e9e9e",
    "grid": "#1e1e3a",
}

LAYOUT_BASE = dict(
    paper_bgcolor=COLORS["bg"],
    plot_bgcolor=COLORS["panel"],
    font=dict(color=COLORS["text"], family="Inter, sans-serif", size=12),
)


def render_candlestick(market_data: dict, tech_signals: dict) -> go.Figure:
    """Full candlestick chart with RSI and MACD subplots."""
    ohlcv_json = market_data.get("_ohlcv_json") if market_data else None
    ma = tech_signals.get("moving_averages", {}) if tech_signals else {}
    rsi_data = tech_signals.get("rsi", {}) if tech_signals else {}
    macd_data = tech_signals.get("macd", {}) if tech_signals else {}

    if not ohlcv_json:
        fig = go.Figure()
        fig.update_layout(**LAYOUT_BASE, title="No price data available")
        return fig

    try:
        records = json.loads(ohlcv_json)
        df = pd.DataFrame(records)
        date_col = next((c for c in ["Datetime", "Date", "index"] if c in df.columns), None)
        if date_col:
            df["Date"] = pd.to_datetime(df[date_col])
        else:
            df["Date"] = pd.date_range(end=pd.Timestamp.now(), periods=len(df), freq="D")
        df = df.sort_values("Date")
    except Exception:
        fig = go.Figure()
        fig.update_layout(**LAYOUT_BASE, title="Chart data error")
        return fig

    # Build subplots
    row_heights = [0.55, 0.22, 0.23]
    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.04,
        row_heights=row_heights,
        subplot_titles=("Price Action", "RSI (14)", "MACD"),
    )

    # Candlestick
    fig.add_trace(go.Candlestick(
        x=df["Date"],
        open=df["Open"], high=df["High"],
        low=df["Low"], close=df["Close"],
        name="Price",
        increasing_line_color=COLORS["green"],
        decreasing_line_color=COLORS["red"],
        increasing_fillcolor=COLORS["green"],
        decreasing_fillcolor=COLORS["red"],
    ), row=1, col=1)

    # Moving averages overlay
    periods = {"sma_20": ("SMA 20", "#ffd740", "dash"),
               "sma_50": ("SMA 50", "#ff9100", "dot"),
               "ema_12": ("EMA 12", "#00d4ff", "solid")}
    for key, (label, color, dash) in periods.items():
        val = ma.get(key)
        if val:
            fig.add_hline(y=val, line_dash=dash, line_color=color,
                          annotation_text=label, annotation_font_size=10,
                          annotation_font_color=color, row=1, col=1)

    # Volume bars
    colors = [COLORS["green"] if c >= o else COLORS["red"]
              for o, c in zip(df["Open"], df["Close"])]
    fig.add_trace(go.Bar(
        x=df["Date"], y=df["Volume"],
        name="Volume", marker_color=colors, opacity=0.4, showlegend=False,
    ), row=1, col=1)

    # RSI
    rsi_series = rsi_data.get("series", [])
    if rsi_series:
        rsi_x = df["Date"].tail(len(rsi_series)).tolist()
        fig.add_trace(go.Scatter(
            x=rsi_x, y=rsi_series, name="RSI",
            line=dict(color=COLORS["accent2"], width=2),
        ), row=2, col=1)
        fig.add_hline(y=70, line_dash="dash", line_color=COLORS["red"],
                      line_width=1, row=2, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color=COLORS["green"],
                      line_width=1, row=2, col=1)
        fig.add_hrect(y0=70, y1=100, fillcolor=COLORS["red"], opacity=0.07,
                      line_width=0, row=2, col=1)
        fig.add_hrect(y0=0, y1=30, fillcolor=COLORS["green"], opacity=0.07,
                      line_width=0, row=2, col=1)

    # MACD
    macd_series = macd_data.get("macd_series", [])
    signal_series = macd_data.get("signal_series", [])
    hist_series = macd_data.get("hist_series", [])
    if macd_series:
        n = min(len(macd_series), len(df))
        x_macd = df["Date"].tail(n).tolist()
        fig.add_trace(go.Scatter(
            x=x_macd, y=macd_series[-n:], name="MACD",
            line=dict(color=COLORS["accent"], width=2),
        ), row=3, col=1)
        if signal_series:
            fig.add_trace(go.Scatter(
                x=x_macd, y=signal_series[-n:], name="Signal",
                line=dict(color=COLORS["yellow"], width=1.5, dash="dash"),
            ), row=3, col=1)
        if hist_series:
            hist_colors = [COLORS["green"] if v >= 0 else COLORS["red"] for v in hist_series[-n:]]
            fig.add_trace(go.Bar(
                x=x_macd, y=hist_series[-n:], name="Histogram",
                marker_color=hist_colors, opacity=0.7,
            ), row=3, col=1)

    fig.update_layout(
        **LAYOUT_BASE,
        title=dict(text=f"{market_data.get('ticker', '')} — Technical Analysis", font=dict(size=16)),
        xaxis_rangeslider_visible=False,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=10)),
        height=600,
    )
    for i in range(1, 4):
        fig.update_xaxes(gridcolor=COLORS["grid"], row=i, col=1)
        fig.update_yaxes(gridcolor=COLORS["grid"], row=i, col=1)

    return fig


def render_sentiment_gauge(score: float, label: str) -> go.Figure:
    """Semicircle gauge for sentiment score (-1 to +1)."""
    normalized = (score + 1) / 2  # 0 to 1

    if score >= 0.3:
        bar_color = COLORS["green"]
    elif score <= -0.3:
        bar_color = COLORS["red"]
    else:
        bar_color = COLORS["yellow"]

    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=score,
        delta={"reference": 0, "valueformat": ".2f"},
        number={"suffix": "", "valueformat": ".2f", "font": {"size": 28, "color": bar_color}},
        gauge={
            "axis": {"range": [-1, 1], "tickwidth": 1, "tickcolor": COLORS["subtext"],
                     "tickvals": [-1, -0.5, 0, 0.5, 1],
                     "ticktext": ["Strongly\nBearish", "Bearish", "Neutral", "Bullish", "Strongly\nBullish"]},
            "bar": {"color": bar_color, "thickness": 0.3},
            "bgcolor": COLORS["panel"],
            "borderwidth": 0,
            "steps": [
                {"range": [-1, -0.3], "color": "rgba(255,82,82,0.15)"},
                {"range": [-0.3, 0.3], "color": "rgba(255,215,64,0.1)"},
                {"range": [0.3, 1], "color": "rgba(0,230,118,0.15)"},
            ],
            "threshold": {"line": {"color": bar_color, "width": 3}, "thickness": 0.8, "value": score},
        },
        title={"text": f"Sentiment: {label}", "font": {"size": 14, "color": COLORS["subtext"]}},
    ))
    fig.update_layout(**LAYOUT_BASE, height=220, margin=dict(l=20, r=20, t=30, b=10))
    return fig


def render_risk_gauge(risk_level: str, risk_score: float) -> go.Figure:
    """Risk level gauge chart."""
    risk_score_display = risk_score * 100 if risk_score else 0

    color_map = {"LOW": COLORS["green"], "MODERATE": COLORS["yellow"],
                 "HIGH": "#ff9100", "CRITICAL": COLORS["red"]}
    bar_color = color_map.get(risk_level, COLORS["subtext"])

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=risk_score_display,
        number={"suffix": "%", "valueformat": ".0f", "font": {"size": 28, "color": bar_color}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": COLORS["subtext"]},
            "bar": {"color": bar_color, "thickness": 0.3},
            "bgcolor": COLORS["panel"],
            "borderwidth": 0,
            "steps": [
                {"range": [0, 25], "color": "rgba(0,230,118,0.15)"},
                {"range": [25, 50], "color": "rgba(255,215,64,0.1)"},
                {"range": [50, 75], "color": "rgba(255,145,0,0.15)"},
                {"range": [75, 100], "color": "rgba(255,82,82,0.15)"},
            ],
        },
        title={"text": f"Risk Level: {risk_level}", "font": {"size": 14, "color": COLORS["subtext"]}},
    ))
    fig.update_layout(**LAYOUT_BASE, height=220, margin=dict(l=20, r=20, t=30, b=10))
    return fig


def render_agent_timeline_chart(agent_log: list) -> go.Figure:
    """Horizontal bar chart showing agent execution timeline."""
    if not agent_log:
        fig = go.Figure()
        fig.update_layout(**LAYOUT_BASE, title="No agent log data")
        return fig

    agents = [log.get("agent", "Unknown") for log in agent_log]
    durations = [log.get("duration_s", 0) for log in agent_log]
    statuses = [log.get("status", "unknown") for log in agent_log]

    colors = [COLORS["green"] if s == "completed" else COLORS["red"] for s in statuses]

    fig = go.Figure(go.Bar(
        y=agents,
        x=durations,
        orientation="h",
        marker_color=colors,
        text=[f"{d:.1f}s" for d in durations],
        textposition="inside",
        textfont=dict(color="white", size=11),
    ))

    fig.update_layout(
        **LAYOUT_BASE,
        title="Agent Execution Timeline",
        xaxis_title="Duration (seconds)",
        height=40 * len(agents) + 80,
        margin=dict(l=10, r=10, t=40, b=30),
    )
    fig.update_xaxes(gridcolor=COLORS["grid"])
    fig.update_yaxes(gridcolor="rgba(0,0,0,0)")
    return fig
