"""FinGuard Agentic Lakehouse — Executive Fraud Command Center (Streamlit).

Supports both `FINGUARD_MODE=local` (zero-setup SQLite) and `FINGUARD_MODE=gcp`
(BigQuery + Iceberg + AlloyDB PG 18 + ADK + MCP Toolbox), with theme-adaptive
high-contrast styling so Light and Dark mode browsers stay crisp.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from finguard_agent.local_engine import FinGuardLocalEngine
from finguard_agent.runtime import get_mode, run_agent_turn

st.set_page_config(page_title="FinGuard Agentic Lakehouse", page_icon="🛡️", layout="wide")

# Theme-adaptive contrast CSS (prevents white-on-white text in Dark Mode)
st.markdown(
    """
    <style>
    .fg-card {
        background-color: var(--secondary-background-color, #f8f9fa);
        color: var(--text-color, #202124);
        border: 1px solid rgba(128, 128, 128, 0.25);
        border-radius: 10px;
        padding: 14px 16px;
    }
    .fg-badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        background: rgba(26, 115, 232, 0.14);
        color: #1a73e8;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

mode = get_mode()
engine = FinGuardLocalEngine(root_dir=ROOT)

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "agent": "Operations Lead",
            "text": (
                "Hi! I'm **FinGuard AI Operations**. I enforce `FIN-FRAUD-POL-2026`, "
                "monitor BigQuery + Apache Iceberg exposure, and can trigger real-time 3DS step-up holds."
            ),
            "checks": 0,
        }
    ]

kpis = engine.get_executive_kpis()
sessions = engine.list_live_sessions()
regional = engine.list_regional_risk()
interventions = engine.list_interventions()

head_l, head_r = st.columns([4, 1])
with head_l:
    st.title("🛡️ FinGuard Agentic Lakehouse")
    st.caption(f"Real-Time Payments Fraud, Chargeback & Compliance Command Center · Mode: `{mode.upper()}`")
with head_r:
    if st.button("🔄 Refresh", width="stretch"):
        st.rerun()

c1, c2, c3, c4 = st.columns(4)
c1.metric("At-Risk HNW Checkouts", f"{kpis['open_risk_sessions']} sessions", f"${kpis['open_risk_usd']:,.2f} exposed")
c2.metric("Historical Flagged Exposure", f"{kpis['historical_flagged_txns']:,} txns", f"${kpis['historical_exposed_usd']:,.2f} net")
c3.metric("Degraded Processors", f"{kpis['degraded_processors']} lane(s)", "Iceberg SLA Monitor")
c4.metric("Fraud Loss Protected", f"${kpis['protected_usd']:,.2f}", f"{kpis['interventions_count']} step-up hold(s)")

left, right = st.columns([1.2, 1.0])

with left:
    tab1, tab2, tab3 = st.tabs(["Live HNW Checkouts", "Regional Exposure", "Audit Interventions"])
    with tab1:
        df_sess = pd.DataFrame(sessions)
        fig = px.bar(
            df_sess,
            x="amount_usd",
            y="session_id",
            color="status",
            orientation="h",
            title="Live Private Banking HNW Checkouts",
        )
        st.plotly_chart(fig, width="stretch")
        st.dataframe(df_sess, width="stretch", hide_index=True)
    with tab2:
        df_reg = pd.DataFrame(regional)
        fig_reg = px.bar(df_reg, x="region", y="net_exposed_usd", title="Net HNW Fraud Exposure by Region (USD)")
        st.plotly_chart(fig_reg, width="stretch")
        st.dataframe(df_reg, width="stretch", hide_index=True)
    with tab3:
        if interventions:
            st.dataframe(pd.DataFrame(interventions), width="stretch", hide_index=True)
        else:
            st.info("No step-up holds logged yet. Trigger one on the right!")

with right:
    st.subheader("Ask Your AI Fraud Operations Team")
    open_sessions = [s for s in sessions if s["status"] == "NEEDS_STEPUP_HOLD"]
    target_sid = open_sessions[0]["session_id"] if open_sessions else "SESS-FG-9001"

    b1, b2 = st.columns(2)
    b3, b4 = st.columns(2)
    clicked_prompt = None
    if b1.button("📘 Who qualifies for FIN-FRAUD-POL-2026?", width="stretch"):
        clicked_prompt = "In plain English, who qualifies for FIN-FRAUD-POL-2026?"
    if b2.button("🌍 Where is fraud exposure highest?", width="stretch"):
        clicked_prompt = "Where is net HNW fraud exposure highest across regions?"
    if b3.button("🛒 Which HNW checkouts need holds?", width="stretch"):
        clicked_prompt = "Which Private Banking HNW checkout sessions need step-up holds?"
    if b4.button(f"🛡️ Hold {target_sid} now", width="stretch"):
        clicked_prompt = f"Trigger step-up hold and protect {target_sid} now"

    user_input = st.chat_input(f"Ask about fraud policies, exposure, or 'Hold {target_sid}'...")
    prompt = clicked_prompt or user_input
    if prompt:
        st.session_state.messages.append({"agent": "Operator", "text": prompt, "checks": 0})
        reply = run_agent_turn(prompt, engine=engine)
        st.session_state.messages.append(reply)
        st.rerun()

    for msg in st.session_state.messages:
        with st.container(border=True):
            st.markdown(f"<span class='fg-badge'>{msg['agent']}</span>", unsafe_allow_html=True)
            st.markdown(msg["text"])
