"""
QuantAgent AI — Portfolio History Page
Shows past analyses and portfolio tracking.
"""

import streamlit as st
import httpx
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

st.set_page_config(page_title="Portfolio — QuantAgent AI", page_icon="💼", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap');
* { font-family: 'Inter', sans-serif !important; }
.stApp { background: #0d0d1a; }
[data-testid="stSidebar"] { background: #0d0d1a; border-right: 1px solid #1e1e3a; }
#MainMenu, footer { visibility: hidden; }
hr { border-color: #1e1e3a !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div style="background:linear-gradient(135deg,#13132b,#1a1440);border:1px solid #2a2a4a;border-radius:16px;padding:24px 32px;margin-bottom:24px;">
    <div style="font-size:1.8rem;font-weight:900;background:linear-gradient(135deg,#6c63ff,#00d4ff);-webkit-background-clip:text;-webkit-text-fill-color:transparent;">
        💼 Portfolio Tracker
    </div>
    <div style="color:#9e9e9e;margin-top:4px;">Past analyses, recommendations, and performance tracking</div>
</div>
""", unsafe_allow_html=True)

BACKEND_URL = "http://localhost:8000"

# Fetch recent analyses
try:
    with httpx.Client(timeout=10) as client:
        ticker_input = st.text_input("🔍 Filter by ticker (leave empty for all recent)", value="", placeholder="e.g. NVDA")

        if ticker_input.strip():
            resp = client.get(f"{BACKEND_URL}/api/analyze/history/{ticker_input.upper()}", params={"limit": 10})
            if resp.status_code == 200:
                data = resp.json()
                analyses = data.get("analyses", [])
            else:
                analyses = []
        else:
            # Load from local SQLite directly
            try:
                from backend.memory.sqlite_memory import SQLiteMemory
                mem = SQLiteMemory()
                analyses = mem.get_recent_analyses(limit=20)
            except Exception:
                analyses = []

        if analyses:
            st.markdown(f"### 📊 {len(analyses)} Analysis Records")

            REC_COLORS = {"BUY": "#00e676", "SELL": "#ff5252", "HOLD": "#ffd740", "WATCH": "#00d4ff"}
            RISK_COLORS = {"LOW": "#00e676", "MODERATE": "#ffd740", "HIGH": "#ff9100", "CRITICAL": "#ff5252"}

            for a in analyses:
                rec = a.get("recommendation", "WATCH")
                risk = a.get("risk_level", "N/A")
                rec_color = REC_COLORS.get(rec, "#9e9e9e")
                risk_color = RISK_COLORS.get(risk, "#9e9e9e")
                ticker = a.get("ticker", "N/A")
                ts = a.get("created_at", "")[:16] if a.get("created_at") else "N/A"
                conf = a.get("confidence", "N/A")
                refl = a.get("reflection_score")
                style = a.get("trading_style", "N/A")

                st.markdown(f"""
<div style="background:#13132b;border:1px solid #1e1e3a;border-radius:12px;padding:16px 20px;margin-bottom:10px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;">
    <div>
        <span style="color:#e0e0e0;font-weight:700;font-size:1.1rem;">{ticker}</span>
        <span style="color:#9e9e9e;font-size:0.8rem;margin-left:8px;">{style} | {ts}</span>
    </div>
    <div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap;">
        <span style="background:{rec_color}22;color:{rec_color};border:1px solid {rec_color}44;border-radius:20px;padding:4px 14px;font-weight:600;font-size:0.85rem;">{rec}</span>
        <span style="background:{risk_color}22;color:{risk_color};border:1px solid {risk_color}44;border-radius:20px;padding:4px 14px;font-size:0.85rem;">Risk: {risk}</span>
        <span style="color:#9e9e9e;font-size:0.82rem;">Confidence: {conf}</span>
        {f'<span style="color:#6c63ff;font-size:0.82rem;">Quality: {refl:.0%}</span>' if refl else ''}
    </div>
</div>
""", unsafe_allow_html=True)

        else:
            st.markdown("""
<div style="text-align:center;padding:60px;color:#9e9e9e;">
    <div style="font-size:3rem;">📭</div>
    <div style="margin-top:12px;">No analyses found. Run your first analysis on the Analysis page.</div>
</div>""", unsafe_allow_html=True)

except httpx.ConnectError:
    st.error("Backend offline. Start FastAPI to view portfolio history.")
except Exception as e:
    st.error(f"Error loading portfolio: {e}")
