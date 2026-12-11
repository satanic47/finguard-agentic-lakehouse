"""Google ADK Multi-Agent definition (`FINGUARD_MODE=gcp`)."""

from __future__ import annotations

import os


def build_root_agent():
    """Construct the FinGuard ADK multi-agent hierarchy wired to MCP Toolbox."""
    from google.adk.agents import LlmAgent
    from toolbox_adk import ToolboxToolset

    toolbox_url = os.environ.get("TOOLBOX_URL", "http://127.0.0.1:5000")
    model_name = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")

    policy_guide = LlmAgent(
        name="policy_guide",
        model=model_name,
        description="Checks Knowledge Catalog definitions, acct_risk_cd=1 HNW rules, and FIN-FRAUD-POL-2026.",
        instruction=(
            "Always verify definitions via Knowledge Catalog MCP tools before quoting rules. "
            "Enforce acct_risk_cd = 1 (Private Banking HNW) and txn_adj_flg = 'N' AND amount_usd > 0."
        ),
        tools=[ToolboxToolset(server_url=toolbox_url, toolset_name="semantic_guardian_toolset")],
    )

    lakehouse_analyst = LlmAgent(
        name="fraud_lakehouse_analyst",
        model=model_name,
        description="Queries BigQuery + BigLake Apache Iceberg for regional HNW fraud exposure and processor SLAs.",
        instruction="Use BigQuery & Iceberg read-only tools to quantify regional net fraud exposure and gateway timeouts.",
        tools=[ToolboxToolset(server_url=toolbox_url, toolset_name="lakehouse_analyst_toolset")],
    )

    checkout_guard = LlmAgent(
        name="checkout_guard",
        model=model_name,
        description="Inspects live AlloyDB checkouts and executes transactional step-up holds via trigger_fraud_stepup_hold.",
        instruction="List at-risk sessions from v_live_fraud_checkout_guard and execute step-up holds only when requested.",
        tools=[
            ToolboxToolset(server_url=toolbox_url, toolset_name="checkout_rescue_readonly_toolset"),
            ToolboxToolset(server_url=toolbox_url, toolset_name="checkout_rescue_action_toolset"),
        ],
    )

    return LlmAgent(
        name="finguard_operations_lead",
        model=model_name,
        description="FinGuard AI Fraud Operations Lead orchestrating Policy Guide, Lakehouse Analyst, and Checkout Guard.",
        instruction=(
            "Delegate policy questions to policy_guide, lakehouse analytics to fraud_lakehouse_analyst, "
            "and live checkout inspection or step-up holds to checkout_guard."
        ),
        sub_agents=[policy_guide, lakehouse_analyst, checkout_guard],
    )
