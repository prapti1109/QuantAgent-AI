"""
QuantAgent AI — Debate Panel Component
Renders the Bull vs Bear agent debate with animated cards.
"""

import streamlit as st


def render_debate_panel(bull_case: str, bear_case: str, synthesis: str):
    """Render the multi-agent debate as styled cards."""
    st.markdown("## ⚔️ Agent Debate — Bull vs Bear")
    st.markdown(
        "<p style='color:#9e9e9e;margin-top:-8px;'>Internal debate between specialized agents before final recommendation</p>",
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
<div style="
    background: linear-gradient(135deg, #0d2b1a 0%, #0a1f12 100%);
    border: 1px solid #00e67644;
    border-top: 3px solid #00e676;
    border-radius: 12px;
    padding: 20px;
    height: 100%;
">
    <div style="display:flex;align-items:center;gap:8px;margin-bottom:12px;">
        <span style="font-size:1.5rem;">🟢</span>
        <span style="color:#00e676;font-weight:700;font-size:1.1rem;">BULL AGENT</span>
        <span style="color:#9e9e9e;font-size:0.8rem;">(Growth Investor)</span>
    </div>
""", unsafe_allow_html=True)
        st.markdown(f'<div style="color:#e0e0e0;font-size:0.88rem;line-height:1.6;">{bull_case or "Analysis pending..."}</div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with col2:
        st.markdown("""
<div style="
    background: linear-gradient(135deg, #2b0d0d 0%, #1f0a0a 100%);
    border: 1px solid #ff525244;
    border-top: 3px solid #ff5252;
    border-radius: 12px;
    padding: 20px;
    height: 100%;
">
    <div style="display:flex;align-items:center;gap:8px;margin-bottom:12px;">
        <span style="font-size:1.5rem;">🔴</span>
        <span style="color:#ff5252;font-weight:700;font-size:1.1rem;">BEAR AGENT</span>
        <span style="color:#9e9e9e;font-size:0.8rem;">(Short Seller)</span>
    </div>
""", unsafe_allow_html=True)
        st.markdown(f'<div style="color:#e0e0e0;font-size:0.88rem;line-height:1.6;">{bear_case or "Analysis pending..."}</div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)

    # Synthesis card
    st.markdown("""
<div style="
    background: linear-gradient(135deg, #1a1440 0%, #130e2e 100%);
    border: 1px solid #6c63ff44;
    border-top: 3px solid #6c63ff;
    border-radius: 12px;
    padding: 20px;
">
    <div style="display:flex;align-items:center;gap:8px;margin-bottom:12px;">
        <span style="font-size:1.5rem;">⚖️</span>
        <span style="color:#6c63ff;font-weight:700;font-size:1.1rem;">CIO SYNTHESIS</span>
        <span style="color:#9e9e9e;font-size:0.8rem;">(Chief Investment Officer)</span>
    </div>
""", unsafe_allow_html=True)
    st.markdown(f'<div style="color:#e0e0e0;font-size:0.88rem;line-height:1.6;">{synthesis or "Synthesis pending..."}</div>', unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)
