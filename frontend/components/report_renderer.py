"""
QuantAgent AI — Report Renderer Component
Renders the final institutional report with download buttons.
"""

import streamlit as st
import base64
from datetime import datetime


REC_STYLES = {
    "BUY":   {"color": "#00e676", "bg": "rgba(0,230,118,0.12)", "border": "#00e676", "emoji": "🟢"},
    "SELL":  {"color": "#ff5252", "bg": "rgba(255,82,82,0.12)",  "border": "#ff5252", "emoji": "🔴"},
    "HOLD":  {"color": "#ffd740", "bg": "rgba(255,215,64,0.12)", "border": "#ffd740", "emoji": "🟡"},
    "WATCH": {"color": "#00d4ff", "bg": "rgba(0,212,255,0.12)",  "border": "#00d4ff", "emoji": "👀"},
}

RISK_STYLES = {
    "LOW":      {"color": "#00e676", "emoji": "🟢"},
    "MODERATE": {"color": "#ffd740", "emoji": "🟡"},
    "HIGH":     {"color": "#ff9100", "emoji": "🔴"},
    "CRITICAL": {"color": "#ff5252", "emoji": "🚨"},
}


def render_recommendation_banner(result: dict):
    """Large recommendation banner at the top of the report."""
    rec = result.get("recommendation", "WATCH")
    conf = result.get("confidence", "Medium")
    risk = result.get("risk_level", "MODERATE")
    alloc = result.get("allocation_pct", 0)
    stop = result.get("stop_loss_pct", 5)
    ticker = result.get("ticker", "")

    rec_style = REC_STYLES.get(rec, REC_STYLES["WATCH"])
    risk_style = RISK_STYLES.get(risk, {"color": "#9e9e9e", "emoji": "⚪"})

    st.markdown(f"""
<div style="
    background: linear-gradient(135deg, {rec_style['bg']}, rgba(13,13,26,0.9));
    border: 2px solid {rec_style['border']};
    border-radius: 16px;
    padding: 28px 32px;
    text-align: center;
    margin-bottom: 24px;
    box-shadow: 0 0 40px {rec_style['border']}22;
">
    <div style="font-size: 0.9rem; color: #9e9e9e; letter-spacing: 2px; text-transform: uppercase; margin-bottom: 8px;">
        QUANTAGENT AI RECOMMENDATION
    </div>
    <div style="font-size: 3.5rem; font-weight: 900; color: {rec_style['color']}; line-height: 1.1;">
        {rec_style['emoji']} {rec}
    </div>
    <div style="font-size: 1.1rem; color: #9e9e9e; margin: 8px 0;">
        {ticker} — Confidence: <span style="color:{rec_style['color']};font-weight:600;">{conf}</span>
    </div>
    <div style="display: flex; justify-content: center; gap: 32px; margin-top: 16px; flex-wrap: wrap;">
        <div style="text-align:center;">
            <div style="color: #9e9e9e; font-size: 0.78rem; text-transform: uppercase;">Risk Level</div>
            <div style="color: {risk_style['color']}; font-weight: 700; font-size: 1.1rem;">{risk_style['emoji']} {risk}</div>
        </div>
        <div style="text-align:center;">
            <div style="color: #9e9e9e; font-size: 0.78rem; text-transform: uppercase;">Allocation</div>
            <div style="color: #e0e0e0; font-weight: 700; font-size: 1.1rem;">{alloc:.1f}%</div>
        </div>
        <div style="text-align:center;">
            <div style="color: #9e9e9e; font-size: 0.78rem; text-transform: uppercase;">Stop-Loss</div>
            <div style="color: #ff9100; font-weight: 700; font-size: 1.1rem;">-{stop:.1f}%</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)


def render_metrics_row(result: dict):
    """Render a row of key metric cards."""
    sentiment_score = result.get("sentiment_score", 0) or 0
    sentiment_label = result.get("sentiment_label", "Neutral")
    reflection_score = result.get("reflection_score", 0) or 0
    market = result.get("market_data") or {}

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        score_color = "#00e676" if sentiment_score > 0.2 else "#ff5252" if sentiment_score < -0.2 else "#ffd740"
        st.markdown(f"""
<div style="background:#13132b;border-radius:10px;padding:16px;text-align:center;border:1px solid #1e1e3a;">
    <div style="color:#9e9e9e;font-size:0.75rem;text-transform:uppercase;">Sentiment</div>
    <div style="color:{score_color};font-size:1.6rem;font-weight:700;">{sentiment_score:+.2f}</div>
    <div style="color:#9e9e9e;font-size:0.78rem;">{sentiment_label}</div>
</div>""", unsafe_allow_html=True)

    with col2:
        price = market.get("current_price", "N/A")
        change_pct = market.get("price_change_pct")
        change_color = "#00e676" if change_pct and change_pct > 0 else "#ff5252"
        st.markdown(f"""
<div style="background:#13132b;border-radius:10px;padding:16px;text-align:center;border:1px solid #1e1e3a;">
    <div style="color:#9e9e9e;font-size:0.75rem;text-transform:uppercase;">Current Price</div>
    <div style="color:#e0e0e0;font-size:1.6rem;font-weight:700;">${price}</div>
    <div style="color:{change_color};font-size:0.78rem;">{f'{change_pct:+.2f}%' if change_pct else 'N/A'}</div>
</div>""", unsafe_allow_html=True)

    with col3:
        quality_color = "#00e676" if reflection_score > 0.7 else "#ffd740" if reflection_score > 0.5 else "#ff5252"
        st.markdown(f"""
<div style="background:#13132b;border-radius:10px;padding:16px;text-align:center;border:1px solid #1e1e3a;">
    <div style="color:#9e9e9e;font-size:0.75rem;text-transform:uppercase;">Analysis Quality</div>
    <div style="color:{quality_color};font-size:1.6rem;font-weight:700;">{reflection_score:.0%}</div>
    <div style="color:#9e9e9e;font-size:0.78rem;">Reflection Score</div>
</div>""", unsafe_allow_html=True)

    with col4:
        pe = market.get("pe_ratio", "N/A")
        mcap = market.get("market_cap", "N/A")
        st.markdown(f"""
<div style="background:#13132b;border-radius:10px;padding:16px;text-align:center;border:1px solid #1e1e3a;">
    <div style="color:#9e9e9e;font-size:0.75rem;text-transform:uppercase;">Fundamentals</div>
    <div style="color:#e0e0e0;font-size:1.6rem;font-weight:700;">{pe}</div>
    <div style="color:#9e9e9e;font-size:0.78rem;">P/E | Cap: {mcap}</div>
</div>""", unsafe_allow_html=True)


def render_download_buttons(report_md: str, ticker: str, session_id: str):
    """Render report download buttons."""
    st.markdown("### 📥 Download Report")
    col1, col2 = st.columns(2)

    with col1:
        if report_md:
            b64 = base64.b64encode(report_md.encode()).decode()
            filename = f"{ticker}_{datetime.now().strftime('%Y%m%d')}_QuantAgent.md"
            href = f'<a href="data:text/markdown;base64,{b64}" download="{filename}" style="text-decoration:none;"><div style="background:linear-gradient(135deg,#6c63ff,#5a52e0);color:white;padding:12px 24px;border-radius:8px;text-align:center;font-weight:600;cursor:pointer;">📄 Download Markdown</div></a>'
            st.markdown(href, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""<a href="http://localhost:8000/api/analyze/report/{session_id}/pdf" target="_blank" style="text-decoration:none;">
<div style="background:linear-gradient(135deg,#ff5252,#cc0000);color:white;padding:12px 24px;border-radius:8px;text-align:center;font-weight:600;cursor:pointer;">📑 Download PDF</div></a>""", unsafe_allow_html=True)
