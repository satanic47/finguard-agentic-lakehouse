# FinGuard Agentic Lakehouse — Repository Instructions

This repository implements an enterprise Payments Fraud, Chargeback & Compliance Intelligence platform across all 5 parts of Google Cloud's Agentic Data Science Stack.

## Agent Skills Available
- `.agents/skills/finguard-agentic-lab/SKILL.md`: End-to-end interactive deployment & local demo guide.
- `.agents/skills/finguard-compliance-auditor/SKILL.md`: Automated PCI-DSS / PSD2 / Reg-E semantic guardrail auditor.

## Mandatory Semantic Rules
- `acct_risk_cd = 1` means **Private Banking HNW** (highest tier).
- Always filter `txn_adj_flg = 'N' AND amount_usd > 0` for net fraud exposure.
- Always run `pytest -v` and `python tests/validate_project.py` after any change.
