---
type: context-set
title: FinGuard Payments Fraud & Chargeback Context Set
description: Authoritative OKF v0.2 semantic context grounding AI agents across BigQuery, Apache Iceberg, and AlloyDB PG 18 for PCI-DSS / PSD2 / Reg-E fraud prevention.
status: active
verified: "2026-12-12"
sources:
  - knowledge_signals/pci_psd2_fraud_policy.md
---

# FinGuard Payments Fraud & Chargeback — Root Router

Use this context set when answering fraud exposure, settlement latency, or live checkout step-up authentication questions on `finguard_ds` and `finguard_lakehouse.payments`.

## Navigation
- **[Data Assets Index](./assets.md)** — Table definitions and cryptic code mappings (`acct_risk_cd`, `txn_adj_flg`).
- **[Domain Concepts & Policies Index](./documents.md)** — Official KPI formulas (`Net Fraud Exposure`, `Private Banking HNW`) and `FIN-FRAUD-POL-2026`.

## Critical Guardrails
1. **Never treat `acct_risk_cd` as ascending value:** `1` = Private Banking HNW (highest), `2` = Affluent, `3` = Retail.
2. **Always apply the Net Fraud Exposure filter:** `txn_adj_flg = 'N' AND amount_usd > 0`.
3. **Never write unlogged holds:** Every live checkout intervention must execute `public.trigger_fraud_stepup_hold()` and record `FIN-FRAUD-POL-2026`.
