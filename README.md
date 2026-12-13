# FinGuard Agentic Lakehouse 🛡️

**Enterprise Payments Fraud, Chargeback & Compliance Intelligence (PCI-DSS / PSD2 / Reg-E)**  
*Built for Google Cloud Code Vipassana Season 17 (Skill Ville & Project Pioneer) — unifying all 5 parts of the Agentic Data Science Stack.*

🔗 **Live Interactive Demo:** https://finguard-agentic-lakehouse-w8kq9wnvt2zw4ezrsamnu9.streamlit.app/  
✅ **CI Status:** [![FinGuard CI](https://github.com/satanic47/finguard-agentic-lakehouse/actions/workflows/ci.yml/badge.svg)](https://github.com/satanic47/finguard-agentic-lakehouse/actions/workflows/ci.yml)

---

## Why FinGuard?
FinGuard pivots the 5-part Agentic Data Science curriculum into a **real-time banking & payments fraud defense platform**:

1. **Part 1 — BigQuery ML + Shapley XAI (`sql/01_bq_analytics_and_bqml.sql`):** Predicts cardholder chargeback propensity (`BOOSTED_TREE_CLASSIFIER` + `AUTO_CLASS_WEIGHTS = TRUE` + `ENABLE_GLOBAL_EXPLAIN = TRUE`).
2. **Part 2 — Knowledge Catalog + OKF v0.2 (`okf_bundle/`, `knowledge_signals/`):** Decodes cryptic banking codes (`acct_risk_cd = 1` = Private Banking HNW; `txn_adj_flg = 'R'` = Chargeback), generates real compliance PDFs (`pci_psd2_fraud_policy.pdf`, `reg_e_dispute_sla.pdf`), and enforces `FIN-FRAUD-POL-2026`.
3. **Part 3 — Borderless Lakehouse on Apache Iceberg (`sql/02_bq_iceberg_time_travel.sql`):** Tracks partner payment processor settlements (`PROC-ADYEN-APAC` gateway timeouts) with schema evolution (`stepup_auth_eligible`, `dispute_window_hours`) and BigQuery 4-part `P.C.N.T.` Time Travel audits.
4. **Part 4 — AlloyDB for PostgreSQL 18 (`sql/03_alloydb_pg18_federation_sync.sql`, `sql/04_alloydb_checkout_guard.sql`):** Combines `bigquery_fdw`, `alloydb_sync`, and direct `USING iceberg` + Columnar Engine to power `v_live_fraud_checkout_guard` and transactional `trigger_fraud_stepup_hold()`.
5. **Part 5 — Google ADK + MCP Toolbox Command Center (`finguard_agent/`, `app/command_center.py`):** 3-agent AI Fraud Operations Team (`Policy Guide`, `Fraud Lakehouse Analyst`, `Checkout Guard`) with theme-adaptive Streamlit UI.

---

## Dual-Mode Execution (`local` & `gcp`)

### 1. Instant Local Mode (`FINGUARD_MODE=local`, Zero GCP Setup)
Run the full Streamlit Command Center, SQLite Lakehouse simulation, and 3DS Step-Up Hold workflow locally in 10 seconds:

```bash
pip install -r requirements.txt
python data/generate_finguard_data.py
pytest -v
streamlit run app/command_center.py
```

### 2. Full Google Cloud Mode (`FINGUARD_MODE=gcp`)
```bash
cp .env.example .env
# Fill in PROJECT_ID, ALLOYDB_PASSWORD, PRINCIPAL_EMAIL
export FINGUARD_MODE=gcp
python toolbox/render_tools_yaml.py
```
Also includes Kubernetes manifests in `deploy/k8s/deployment.yaml` and GitHub Actions CI in `.github/workflows/ci.yml`.

---

## Included Agent Skills (`.agents/skills/`)
- **[`finguard-agentic-lab`](.agents/skills/finguard-agentic-lab/SKILL.md):** Interactive step-by-step lab & deployment skill.
- **[`finguard-compliance-auditor`](.agents/skills/finguard-compliance-auditor/SKILL.md):** Automated SQL, OKF v0.2, and MCP Toolbox guardrail auditor.
