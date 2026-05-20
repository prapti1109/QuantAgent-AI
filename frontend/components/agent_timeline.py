"""
QuantAgent AI — Agent Timeline Component
Renders live agent execution steps as animated status cards.
"""

import streamlit as st
from datetime import datetime


AGENT_ICONS = {
    "Planner": "🧠",
    "Market Research": "📊",
    "Technical Analysis": "📈",
    "Sentiment Analysis": "📰",
    "RAG Agent": "🗃️",
    "Risk Management": "⚠️",
    "Debate / Critic": "⚔️",
    "Reflection": "🔍",
    "Portfolio Manager": "💼",
    "Report Generator": "📋",
}

STATUS_COLORS = {
    "completed": "#00e676",
    "running": "#ffd740",
    "error": "#ff5252",
    "pending": "#9e9e9e",
}


def render_agent_log(agent_log: list, show_details: bool = True):
    """Render agent execution log as styled status cards."""
    if not agent_log:
        st.info("No agent activity yet. Start an analysis to see the pipeline.")
        return

    st.markdown("### 🤖 Agent Execution Pipeline")

    for i, log in enumerate(agent_log):
        agent = log.get("agent", "Unknown")
        status = log.get("status", "pending")
        summary = log.get("summary", "")
        duration = log.get("duration_s", 0)
        icon = AGENT_ICONS.get(agent, "⚙️")
        color = STATUS_COLORS.get(status, "#9e9e9e")

        status_badge = {
            "completed": "✅ Done",
            "running": "⏳ Running...",
            "error": "❌ Error",
            "pending": "⏸️ Pending",
        }.get(status, status)

        st.markdown(f"""
<div style="
    background: linear-gradient(135deg, #13132b 0%, #1a1a3a 100%);
    border-left: 3px solid {color};
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 8px;
    display: flex;
    align-items: center;
    gap: 12px;
">
    <span style="font-size: 1.4rem;">{icon}</span>
    <div style="flex: 1;">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <span style="color: #e0e0e0; font-weight: 600; font-size: 0.95rem;">{agent}</span>
            <span style="
                background: {color}22;
                color: {color};
                border: 1px solid {color}44;
                border-radius: 12px;
                padding: 2px 10px;
                font-size: 0.78rem;
                font-weight: 500;
            ">{status_badge}</span>
        </div>
        {f'<div style="color: #9e9e9e; font-size: 0.82rem; margin-top: 4px;">{summary}</div>' if summary else ''}
        {f'<div style="color: #6c63ff; font-size: 0.78rem; margin-top: 2px;">⏱ {duration:.1f}s</div>' if duration else ''}
    </div>
</div>
""", unsafe_allow_html=True)

    # Total time
    total = sum(log.get("duration_s", 0) for log in agent_log)
    completed = sum(1 for log in agent_log if log.get("status") == "completed")
    st.markdown(f"""
<div style="text-align: right; color: #9e9e9e; font-size: 0.82rem; margin-top: 4px;">
    {completed}/{len(agent_log)} agents completed | Total: {total:.1f}s
</div>
""", unsafe_allow_html=True)


def render_streaming_progress(current_node: str, completed_nodes: list):
    """Show a live progress bar for streaming analysis."""
    all_nodes = [
        "planner", "market_research", "technical_analysis",
        "sentiment", "rag", "risk_management",
        "debate", "reflection", "portfolio", "report_generator",
    ]
    node_labels = {
        "planner": "🧠 Planner",
        "market_research": "📊 Market Research",
        "technical_analysis": "📈 Technical Analysis",
        "sentiment": "📰 Sentiment",
        "rag": "🗃️ RAG",
        "risk_management": "⚠️ Risk",
        "debate": "⚔️ Debate",
        "reflection": "🔍 Reflection",
        "portfolio": "💼 Portfolio",
        "report_generator": "📋 Report",
    }

    progress = len(completed_nodes) / len(all_nodes)
    st.progress(progress)

    cols = st.columns(len(all_nodes))
    for i, node in enumerate(all_nodes):
        with cols[i]:
            if node in completed_nodes:
                st.markdown(f"<div style='text-align:center;font-size:1.2rem;'>✅</div>", unsafe_allow_html=True)
            elif node == current_node:
                st.markdown(f"<div style='text-align:center;font-size:1.2rem;'>⏳</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div style='text-align:center;font-size:1.2rem;color:#444;'>○</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='text-align:center;font-size:0.6rem;color:#9e9e9e;'>{node_labels.get(node, node)}</div>", unsafe_allow_html=True)
