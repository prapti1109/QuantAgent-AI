"""
QuantAgent AI — Main Analysis Page
The core interface for triggering and viewing agent analysis.
"""

import streamlit as st
import httpx
import json
import time
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

st.set_page_config(
    page_title="Analysis — QuantAgent AI",
    page_icon="📊",
    layout="wide",
)

# Inject CSS (simplified for page)
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
* { font-family: 'Inter', sans-serif !important; }
.stApp { background: #0d0d1a; }
[data-testid="stSidebar"] { background: #0d0d1a; border-right: 1px solid #1e1e3a; }
.stButton > button {
    background: linear-gradient(135deg, #6c63ff, #5a52e0) !important;
    color: white !important; border: none !important;
    border-radius: 10px !important; font-weight: 600 !important;
    padding: 14px 40px !important; font-size: 1.1rem !important;
    width: 100% !important; box-shadow: 0 4px 20px rgba(108,99,255,0.3) !important;
}
.stButton > button:hover { box-shadow: 0 8px 30px rgba(108,99,255,0.5) !important; }
hr { border-color: #1e1e3a !important; }
#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

BACKEND_URL = "http://localhost:8000"

# ──────────────────────────────────────────────────────
# Header
# ──────────────────────────────────────────────────────
st.markdown("""
<div style="background:linear-gradient(135deg,#13132b,#1a1440);border:1px solid #2a2a4a;border-radius:16px;padding:24px 32px;margin-bottom:24px;">
    <div style="font-size:1.8rem;font-weight:900;background:linear-gradient(135deg,#6c63ff,#00d4ff);-webkit-background-clip:text;-webkit-text-fill-color:transparent;">
        📊 Market Analysis
    </div>
    <div style="color:#9e9e9e;margin-top:4px;">Autonomous 10-agent pipeline — from data retrieval to institutional-grade report</div>
</div>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────────────
# Input Panel
# ──────────────────────────────────────────────────────
with st.container():
    col1, col2, col3, col4 = st.columns([2, 2, 2, 2])
    with col1:
        ticker = st.text_input("📌 Ticker Symbol", value="NVDA", placeholder="e.g. NVDA, AAPL, TSLA",
                               help="Enter any valid stock ticker").upper().strip()
    with col2:
        trading_style = st.selectbox("🎯 Trading Style",
            ["swing", "momentum", "value", "growth", "day trading"],
            help="This guides technical and risk analysis")
    with col3:
        horizon = st.selectbox("⏱️ Horizon",
            ["1w", "1m", "3m", "1d", "6m", "1y"],
            help="Investment time horizon")
    with col4:
        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        analyze_btn = st.button("🚀 Run Analysis", width='stretch')

st.markdown("---")

# ──────────────────────────────────────────────────────
# Analysis Logic
# ──────────────────────────────────────────────────────
if "result" not in st.session_state:
    st.session_state.result = None
if "is_running" not in st.session_state:
    st.session_state.is_running = False

if analyze_btn and ticker:
    st.session_state.result = None
    st.session_state.is_running = True

    # Agent progress display
    st.markdown("### 🤖 Running Agent Pipeline...")
    progress_bar = st.progress(0)
    status_text = st.empty()
    agent_steps_container = st.empty()

    AGENTS_ORDER = [
        ("planner", "🧠 Planner"),
        ("market_research", "📊 Market Research"),
        ("technical_analysis", "📈 Technical Analysis"),
        ("sentiment", "📰 Sentiment Analysis"),
        ("rag", "🗃️ RAG Knowledge"),
        ("risk_management", "⚠️ Risk Management"),
        ("debate", "⚔️ Debate / Critic"),
        ("reflection", "🔍 Reflection"),
        ("portfolio", "💼 Portfolio Manager"),
        ("report_generator", "📋 Report Generator"),
    ]

    completed = []
    logs = []

    try:
        with httpx.Client(timeout=300) as client:
            # Use batch endpoint (more reliable for this demo)
            status_text.markdown("**⏳ Connecting to backend...**")
            progress_bar.progress(5)

            payload = {"ticker": ticker, "trading_style": trading_style, "horizon": horizon}

            # Show animated steps
            for i, (node_id, node_label) in enumerate(AGENTS_ORDER):
                pct = int((i / len(AGENTS_ORDER)) * 80) + 10
                progress_bar.progress(pct)
                status_text.markdown(f"**⏳ Running:** {node_label}")

                steps_html = ""
                for j, (nid, nlabel) in enumerate(AGENTS_ORDER):
                    if nid in completed:
                        icon = "✅"
                        color = "#00e676"
                    elif j == i:
                        icon = "⏳"
                        color = "#ffd740"
                    else:
                        icon = "○"
                        color = "#444"
                    steps_html += f'<span style="color:{color};margin-right:16px;font-size:0.85rem;">{icon} {nlabel}</span>'

                agent_steps_container.markdown(
                    f'<div style="background:#13132b;border-radius:10px;padding:12px;border:1px solid #1e1e3a;">{steps_html}</div>',
                    unsafe_allow_html=True
                )
                time.sleep(0.3)  # Visual pacing

            # Actual API call
            status_text.markdown("**⏳ Processing all agents... (this takes 2-5 minutes)**")
            response = client.post(f"{BACKEND_URL}/api/analyze", json=payload)

            if response.status_code == 200:
                result = response.json()
                st.session_state.result = result
                progress_bar.progress(100)
                status_text.markdown("**✅ Analysis Complete!**")
                st.session_state.is_running = False
                st.rerun()
            else:
                st.error(f"Backend error: {response.status_code} — {response.text[:300]}")
                st.session_state.is_running = False

    except httpx.ConnectError:
        st.error("❌ Cannot connect to backend. Make sure FastAPI is running on port 8000.\n\n**Run:** `uvicorn backend.main:app --reload --port 8000`")
        st.session_state.is_running = False
    except Exception as e:
        st.error(f"❌ Error: {e}")
        st.session_state.is_running = False

# ──────────────────────────────────────────────────────
# Results Display
# ──────────────────────────────────────────────────────
if st.session_state.result:
    result = st.session_state.result

    from frontend.components.report_renderer import render_recommendation_banner, render_metrics_row, render_download_buttons
    from frontend.components.charts import render_candlestick, render_sentiment_gauge, render_risk_gauge, render_agent_timeline_chart
    from frontend.components.debate_panel import render_debate_panel
    from frontend.components.agent_timeline import render_agent_log

    # Recommendation Banner
    render_recommendation_banner(result)

    # Metrics Row
    render_metrics_row(result)

    st.markdown("<br>", unsafe_allow_html=True)

    # Tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📈 Charts & Technicals",
        "⚔️ Agent Debate",
        "📋 Full Report",
        "🤖 Agent Pipeline",
        "⚙️ Raw Data",
    ])

    with tab1:
        market_data = result.get("market_data") or {}
        tech_signals = result.get("technical_signals") or {}

        # Need to reload OHLCV — fetch from backend since it was stripped
        st.plotly_chart(
            render_candlestick(market_data, tech_signals),
            width='stretch',
        )

        col1, col2 = st.columns(2)
        with col1:
            st.plotly_chart(
                render_sentiment_gauge(
                    result.get("sentiment_score") or 0.0,
                    result.get("sentiment_label") or "Neutral",
                ),
                width='stretch',
            )
        with col2:
            st.plotly_chart(
                render_risk_gauge(
                    result.get("risk_level") or "MODERATE",
                    result.get("risk_score") or 0.5,
                ),
                width='stretch',
            )

        # Technical signals table
        if tech_signals and not tech_signals.get("error"):
            st.markdown("### 📐 Indicator Summary")
            rsi = tech_signals.get("rsi", {})
            macd = tech_signals.get("macd", {})
            bb = tech_signals.get("bollinger_bands", {})
            ma = tech_signals.get("moving_averages", {})
            vol = tech_signals.get("volatility", {})

            data = {
                "Indicator": ["RSI (14)", "MACD", "Bollinger Bands", "SMA 20/50", "Volatility (Ann.)"],
                "Value": [
                    f"{rsi.get('value', 'N/A')}",
                    f"{macd.get('macd', 'N/A')} / Signal: {macd.get('signal', 'N/A')}",
                    f"Upper: {bb.get('upper', 'N/A')} | Lower: {bb.get('lower', 'N/A')}",
                    f"{ma.get('sma_20', 'N/A')} / {ma.get('sma_50', 'N/A')}",
                    f"{vol.get('annualized_volatility_pct', 'N/A')}%",
                ],
                "Signal": [
                    rsi.get("signal", "N/A"),
                    macd.get("crossover", "N/A"),
                    bb.get("position", "N/A"),
                    ma.get("cross_signal", "N/A"),
                    vol.get("risk_classification", "N/A"),
                ],
            }
            import pandas as pd
            st.dataframe(pd.DataFrame(data), width='stretch', hide_index=True)

    with tab2:
        render_debate_panel(
            result.get("bull_case"),
            result.get("bear_case"),
            result.get("debate_synthesis"),
        )

        if result.get("sentiment_rationale"):
            st.markdown("### 📰 Sentiment Analysis Detail")
            st.markdown(f"""
<div style="background:#13132b;border:1px solid #1e1e3a;border-radius:10px;padding:16px;color:#e0e0e0;font-size:0.9rem;line-height:1.6;">
{result['sentiment_rationale']}
</div>""", unsafe_allow_html=True)

    with tab3:
        report_md = result.get("final_report_md")
        if report_md:
            render_download_buttons(report_md, result.get("ticker", ""), result.get("session_id", ""))
            st.markdown("---")
            st.markdown(report_md)
        else:
            st.warning("Report not available.")

    with tab4:
        agent_log = result.get("agent_log", [])
        render_agent_log(agent_log)
        st.markdown("---")
        st.plotly_chart(render_agent_timeline_chart(agent_log), width='stretch')

    with tab5:
        st.markdown("### Raw Analysis State")
        report_json = result.get("final_report_json") or {}
        st.json(report_json)
        if result.get("error_log"):
            st.markdown("### ⚠️ Errors")
            st.json(result["error_log"])

else:
    if not st.session_state.is_running:
        st.markdown("""
<div style="text-align:center;padding:60px 20px;color:#9e9e9e;">
    <div style="font-size:4rem;margin-bottom:16px;">🚀</div>
    <div style="font-size:1.3rem;font-weight:600;color:#6c63ff;margin-bottom:8px;">Ready to Analyze</div>
    <div style="font-size:0.9rem;">Enter a ticker symbol above and click <strong>Run Analysis</strong> to start the 10-agent pipeline.</div>
    <div style="font-size:0.85rem;margin-top:12px;color:#6c63ff88;">Try: NVDA • AAPL • TSLA • MSFT • AMZN • META</div>
</div>
""", unsafe_allow_html=True)
