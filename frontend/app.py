"""
QuantAgent AI — Main Streamlit App Entry Point
"""

import streamlit as st

st.set_page_config(
    page_title="QuantAgent AI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help": None,
        "Report a bug": None,
        "About": "QuantAgent AI — Fully Local Multi-Agent Trading Intelligence Platform",
    },
)

# Global dark theme CSS injection
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');

    * { font-family: 'Inter', sans-serif !important; }

    .stApp {
        background: linear-gradient(135deg, #0d0d1a 0%, #0a0a16 100%);
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d0d1a 0%, #13132b 100%);
        border-right: 1px solid #1e1e3a;
    }

    /* Main header */
    .main-header {
        background: linear-gradient(135deg, #13132b 0%, #1a1440 100%);
        border: 1px solid #2a2a4a;
        border-radius: 16px;
        padding: 24px 32px;
        margin-bottom: 24px;
        text-align: center;
    }

    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #6c63ff 0%, #5a52e0 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        padding: 12px 32px !important;
        font-size: 1rem !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 20px rgba(108, 99, 255, 0.3) !important;
    }
    .stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 30px rgba(108, 99, 255, 0.5) !important;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab"] {
        background: transparent !important;
        color: #9e9e9e !important;
        border-bottom: 2px solid transparent !important;
        font-weight: 500 !important;
    }
    .stTabs [aria-selected="true"] {
        color: #6c63ff !important;
        border-bottom-color: #6c63ff !important;
    }

    /* Inputs */
    .stTextInput > div > div > input,
    .stSelectbox > div > div > div {
        background: #13132b !important;
        border: 1px solid #2a2a4a !important;
        color: #e0e0e0 !important;
        border-radius: 8px !important;
    }

    /* Metrics */
    [data-testid="stMetric"] {
        background: #13132b;
        border: 1px solid #1e1e3a;
        border-radius: 10px;
        padding: 16px;
    }

    /* Divider */
    hr { border-color: #1e1e3a !important; }

    /* Scrollbar */
    ::-webkit-scrollbar { width: 6px; }
    ::-webkit-scrollbar-track { background: #0d0d1a; }
    ::-webkit-scrollbar-thumb { background: #2a2a4a; border-radius: 3px; }

    /* Hide Streamlit branding */
    #MainMenu, footer, header { visibility: hidden; }

    /* Custom logo area */
    .logo-text {
        font-size: 2.4rem;
        font-weight: 900;
        background: linear-gradient(135deg, #6c63ff, #00d4ff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        line-height: 1.1;
    }
</style>
""", unsafe_allow_html=True)


# Sidebar
with st.sidebar:
    st.markdown("""
<div style="text-align:center;padding:16px 0 24px;">
    <div style="font-size:2rem;font-weight:900;background:linear-gradient(135deg,#6c63ff,#00d4ff);-webkit-background-clip:text;-webkit-text-fill-color:transparent;">
        QuantAgent AI
    </div>
    <div style="color:#9e9e9e;font-size:0.8rem;letter-spacing:1px;text-transform:uppercase;margin-top:4px;">
        Multi-Agent Trading Intelligence
    </div>
</div>
""", unsafe_allow_html=True)

    st.markdown("---")

    st.markdown("**📡 System Status**")
    try:
        import httpx
        resp = httpx.get("http://localhost:8000/api/health/simple", timeout=2)
        if resp.status_code == 200:
            st.success("Backend: Online ✅")
        else:
            st.warning("Backend: Degraded ⚠️")
    except Exception:
        st.error("Backend: Offline ❌")

    st.markdown("---")
    st.markdown("""
**🤖 10 Specialized Agents:**
- 🧠 Planner
- 📊 Market Research
- 📈 Technical Analysis
- 📰 Sentiment Analysis
- 🗃️ RAG Knowledge
- ⚠️ Risk Management
- ⚔️ Debate / Critic
- 🔍 Reflection
- 💼 Portfolio Manager
- 📋 Report Generator
""")

    st.markdown("---")
    st.markdown("""
**⚡ Tech Stack:**
- Ollama + llama3.1:8b
- LangGraph
- ChromaDB (RAG)
- FastAPI + Streamlit
""")

# Main content — redirect to Analysis page
st.markdown("""
<div class="main-header">
    <div class="logo-text">QuantAgent AI</div>
    <div style="color:#9e9e9e;margin-top:8px;font-size:1rem;">Fully Local • Autonomous • Multi-Agent • Financial Intelligence</div>
</div>
""", unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown("""
<div style="background:#13132b;border:1px solid #2a2a4a;border-radius:12px;padding:20px;text-align:center;">
    <div style="font-size:2rem;">🤖</div>
    <div style="color:#6c63ff;font-weight:700;margin:8px 0;">10 AI Agents</div>
    <div style="color:#9e9e9e;font-size:0.85rem;">Autonomous team of specialized financial analysts collaborating in real-time</div>
</div>""", unsafe_allow_html=True)
with col2:
    st.markdown("""
<div style="background:#13132b;border:1px solid #2a2a4a;border-radius:12px;padding:20px;text-align:center;">
    <div style="font-size:2rem;">🔒</div>
    <div style="color:#00d4ff;font-weight:700;margin:8px 0;">Fully Local</div>
    <div style="color:#9e9e9e;font-size:0.85rem;">100% private — Ollama LLMs, ChromaDB, no paid APIs or cloud data</div>
</div>""", unsafe_allow_html=True)
with col3:
    st.markdown("""
<div style="background:#13132b;border:1px solid #2a2a4a;border-radius:12px;padding:20px;text-align:center;">
    <div style="font-size:2rem;">⚔️</div>
    <div style="color:#ffd740;font-weight:700;margin:8px 0;">Agent Debate</div>
    <div style="color:#9e9e9e;font-size:0.85rem;">Bull vs Bear internal debate with CIO synthesis — the signature feature</div>
</div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
st.info("👈 **Navigate to Analysis** in the sidebar to start a new analysis, or use the pages menu.")
