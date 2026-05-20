"""
QuantAgent AI — Memory & Knowledge Base Page
View and manage the RAG knowledge base and long-term agent memory.
"""

import streamlit as st
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

st.set_page_config(page_title="Memory — QuantAgent AI", page_icon="🗃️", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap');
* { font-family: 'Inter', sans-serif !important; }
.stApp { background: #0d0d1a; }
[data-testid="stSidebar"] { background: #0d0d1a; border-right: 1px solid #1e1e3a; }
#MainMenu, footer { visibility: hidden; }
hr { border-color: #1e1e3a !important; }
.stButton > button { background: linear-gradient(135deg,#6c63ff,#5a52e0) !important; color: white !important; border: none !important; border-radius: 8px !important; font-weight: 600 !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div style="background:linear-gradient(135deg,#13132b,#1a1440);border:1px solid #2a2a4a;border-radius:16px;padding:24px 32px;margin-bottom:24px;">
    <div style="font-size:1.8rem;font-weight:900;background:linear-gradient(135deg,#6c63ff,#00d4ff);-webkit-background-clip:text;-webkit-text-fill-color:transparent;">
        🗃️ Memory & Knowledge Base
    </div>
    <div style="color:#9e9e9e;margin-top:4px;">RAG document store and long-term agent memory management</div>
</div>
""", unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["📚 Knowledge Base", "💭 Agent Memory", "📤 Ingest Documents"])

with tab1:
    st.markdown("### 📚 Financial Knowledge Base (ChromaDB)")
    try:
        from backend.tools.rag_tools import get_rag_store
        rag = get_rag_store()
        doc_count = rag.docs_collection.count()
        mem_count = rag.memory_collection.count()

        col1, col2 = st.columns(2)
        with col1:
            st.metric("📄 Financial Documents", doc_count, help="Chunks stored in financial_documents collection")
        with col2:
            st.metric("🧠 Analysis Memories", mem_count, help="Past analysis reports stored as memory")

        st.markdown("---")

        # Semantic search
        st.markdown("**🔍 Semantic Search**")
        query = st.text_input("Search the knowledge base", placeholder="e.g. NVIDIA earnings risk factors")
        if st.button("Search", key="search_btn") and query:
            results = rag.retrieve(query, k=5)
            if results:
                for i, r in enumerate(results, 1):
                    st.markdown(f"""
<div style="background:#13132b;border:1px solid #1e1e3a;border-radius:10px;padding:14px;margin-bottom:8px;">
    <div style="display:flex;justify-content:space-between;margin-bottom:6px;">
        <span style="color:#6c63ff;font-weight:600;font-size:0.85rem;">Source: {r['source']}</span>
        <span style="color:#9e9e9e;font-size:0.82rem;">Relevance: {r['score']:.2f}</span>
    </div>
    <div style="color:#e0e0e0;font-size:0.85rem;line-height:1.6;">{r['text'][:400]}...</div>
</div>""", unsafe_allow_html=True)
            else:
                st.info("No matching documents found. Ingest some documents first.")

    except Exception as e:
        st.error(f"ChromaDB error: {e}")

with tab2:
    st.markdown("### 💭 Long-Term Agent Memory")
    try:
        from backend.memory.sqlite_memory import SQLiteMemory
        mem = SQLiteMemory()
        tickers = mem.get_all_tickers()

        if tickers:
            st.markdown(f"**Analyzed tickers:** {', '.join(tickers)}")
            selected = st.selectbox("View history for ticker:", tickers)
            if selected:
                history = mem.get_analyses(selected, limit=10)
                for h in history:
                    ts = h.get("created_at", "")[:16]
                    rec = h.get("recommendation", "N/A")
                    risk = h.get("risk_level", "N/A")
                    refl = h.get("reflection_score")
                    st.markdown(f"""
<div style="background:#13132b;border:1px solid #1e1e3a;border-radius:8px;padding:12px;margin-bottom:8px;display:flex;justify-content:space-between;">
    <span style="color:#e0e0e0;">{ts} — {selected}</span>
    <span style="color:#6c63ff;font-weight:600;">{rec}</span>
    <span style="color:#9e9e9e;">Risk: {risk}</span>
    {f'<span style="color:#ffd740;">Quality: {refl:.0%}</span>' if refl else ''}
</div>""", unsafe_allow_html=True)
        else:
            st.info("No analysis history found. Run analyses to build memory.")

    except Exception as e:
        st.error(f"Memory error: {e}")

with tab3:
    st.markdown("### 📤 Ingest Documents into Knowledge Base")
    st.markdown("""
<div style="background:#13132b;border:1px solid #ffd74044;border-radius:10px;padding:16px;margin-bottom:16px;color:#ffd740;">
    ⚠️ Ingested documents will be chunked, embedded (BAAI/bge-small-en), and stored in ChromaDB for semantic retrieval by the RAG Agent.
</div>""", unsafe_allow_html=True)

    source_name = st.text_input("Document source name", placeholder="e.g. NVDA_Q4_2024_earnings")
    text_content = st.text_area("Paste document text", height=200,
        placeholder="Paste SEC filing, earnings transcript, analyst report, or any financial document...")

    if st.button("📥 Ingest into Knowledge Base") and source_name and text_content:
        try:
            from backend.tools.rag_tools import get_rag_store
            rag = get_rag_store()
            chunks = rag.ingest_text(text_content, source=source_name)
            st.success(f"✅ Successfully ingested {chunks} chunks from '{source_name}' into ChromaDB!")
        except Exception as e:
            st.error(f"Ingestion error: {e}")

    st.markdown("---")
    st.markdown("**📁 Or ingest a file:**")
    uploaded = st.file_uploader("Upload PDF or TXT", type=["pdf", "txt"])
    if uploaded and st.button("📥 Ingest File"):
        import tempfile, pathlib
        with tempfile.NamedTemporaryFile(delete=False, suffix=pathlib.Path(uploaded.name).suffix) as tmp:
            tmp.write(uploaded.read())
            tmp_path = tmp.name
        try:
            from backend.tools.rag_tools import get_rag_store
            rag = get_rag_store()
            chunks = rag.ingest_file(tmp_path)
            st.success(f"✅ Ingested {chunks} chunks from '{uploaded.name}'")
        except Exception as e:
            st.error(f"File ingestion error: {e}")
        finally:
            import os
            os.unlink(tmp_path)
