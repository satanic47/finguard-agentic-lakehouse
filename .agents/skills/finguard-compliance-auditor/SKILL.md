---
name: finguard-compliance-auditor
description: >-
  Automated compliance & semantic-gap auditor skill for FinGuard Agentic Lakehouse.
  Use when auditing SQL queries, OKF v0.2 Context Sets, or MCP Toolbox tool definitions
  for PCI-DSS / PSD2 / Reg-E guardrails (`acct_risk_cd = 1`, `txn_adj_flg = 'N'`,
  `amount_usd > 0`, `roles/dataplex.catalogViewer`, and read-only vs action separation).
---

# FinGuard Compliance & Semantic-Gap Auditor Skill

Use this skill whenever reviewing or extending FinGuard SQL, OKF v0.2 context bundles, or MCP Toolbox configurations.

## Audit Checklist
1. **SQL Semantic Guardrails (`sql/` & `toolbox/tools.template.yaml`):**
   - Any revenue or fraud exposure query touching `transactions` **must** include `txn_adj_flg = 'N' AND amount_usd > 0`.
   - Any query ranking or filtering `acct_risk_cd` **must** treat `1` as Private Banking HNW (never `ORDER BY acct_risk_cd DESC` assuming `3` is highest).
2. **Least-Privilege MCP Separation (`toolbox/tools.template.yaml`):**
   - Read tools (`alloydb_list_at_risk_sessions`) must use `alloydb-readonly-source` with `readOnly: true`.
   - Action tools (`alloydb_trigger_fraud_stepup_hold`) must be isolated in `checkout_rescue_action_toolset` and log `FIN-FRAUD-POL-2026`.
3. **IAM & OKF v0.2 Verification:**
   - Ensure Knowledge Catalog MCP consumers have `roles/dataplex.catalogViewer` (not just `roles/dataplex.viewer`).
   - Run `python3 tests/validate_project.py` and `pytest -v` before committing.
