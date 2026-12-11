"""Deterministic local SQLite engine (`FINGUARD_MODE=local`) for offline evaluation & CI.

Mirrors the exact BigQuery + Iceberg + AlloyDB PostgreSQL 18 + Knowledge Catalog
semantics without requiring live GCP billing or external API keys.
"""

from __future__ import annotations

import csv
import re
import sqlite3
from pathlib import Path
from typing import Any

from data.generate_finguard_data import generate_all


class FinGuardLocalEngine:
    """SQLite-backed local simulation of FinGuard's 5-part lakehouse & OLTP stack."""

    def __init__(self, root_dir: Path | None = None, db_path: Path | None = None) -> None:
        self.root_dir = root_dir or Path(__file__).resolve().parent.parent
        self.data_dir = self.root_dir / "data" / "generated"
        self.db_path = db_path or (self.root_dir / "finguard_local.db")
        self._ensure_seeded()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_seeded(self) -> None:
        if not (self.data_dir / "cardholders.csv").is_file():
            generate_all(self.data_dir, num_cardholders=1200, seed=42)

        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='live_payment_sessions'"
            )
            if cur.fetchone():
                return

            cur.executescript(
                """
                CREATE TABLE cardholders (
                    cardholder_id TEXT PRIMARY KEY,
                    full_name TEXT,
                    region TEXT,
                    acct_risk_cd INTEGER,
                    kyc_tier TEXT,
                    tenure_days INTEGER,
                    historical_disputes INTEGER,
                    chargeback_propensity INTEGER
                );
                CREATE TABLE transactions (
                    txn_id TEXT PRIMARY KEY,
                    cardholder_id TEXT,
                    merchant_id TEXT,
                    merchant_category TEXT,
                    region TEXT,
                    txn_date TEXT,
                    amount_usd REAL,
                    txn_adj_flg TEXT,
                    auth_channel TEXT,
                    device_risk_score REAL
                );
                CREATE TABLE processor_settlements (
                    settlement_id TEXT PRIMARY KEY,
                    txn_id TEXT,
                    merchant_id TEXT,
                    processor_id TEXT,
                    settlement_batch_id TEXT,
                    settlement_status TEXT,
                    fraud_alert_flag INTEGER,
                    latency_ms REAL,
                    stepup_auth_eligible INTEGER,
                    dispute_window_hours INTEGER
                );
                CREATE TABLE live_payment_sessions (
                    session_id TEXT PRIMARY KEY,
                    cardholder_id TEXT,
                    customer_name TEXT,
                    acct_risk_cd INTEGER,
                    region TEXT,
                    merchant_id TEXT,
                    processor_id TEXT,
                    amount_usd REAL,
                    device_risk_score REAL,
                    status TEXT,
                    recommended_action TEXT
                );
                CREATE TABLE fraud_interventions (
                    intervention_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    cardholder_id TEXT,
                    original_processor_id TEXT,
                    new_processor_id TEXT,
                    action_taken TEXT,
                    amount_protected_usd REAL,
                    policy_reference TEXT,
                    actor TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            for tbl in ("cardholders", "transactions", "processor_settlements", "live_payment_sessions"):
                with (self.data_dir / f"{tbl}.csv").open("r", encoding="utf-8") as fh:
                    reader = csv.DictReader(fh)
                    cols = reader.fieldnames or []
                    placeholders = ",".join("?" for _ in cols)
                    rows = []
                    for r in reader:
                        vals = []
                        for c in cols:
                            v = r[c]
                            if v == "True":
                                vals.append(1)
                            elif v == "False":
                                vals.append(0)
                            else:
                                vals.append(v)
                        rows.append(tuple(vals))
                    cur.executemany(
                        f"INSERT INTO {tbl} ({','.join(cols)}) VALUES ({placeholders})",
                        rows,
                    )
            conn.commit()

    def get_executive_kpis(self) -> dict[str, Any]:
        """Return live KPI metrics across OLTP sessions, BigQuery/Iceberg exposure, and interventions."""
        with self._connect() as conn:
            open_row = conn.execute(
                "SELECT COUNT(*) AS cnt, COALESCE(SUM(amount_usd), 0) AS total "
                "FROM live_payment_sessions WHERE status = 'NEEDS_STEPUP_HOLD'"
            ).fetchone()
            hist_row = conn.execute(
                "SELECT COUNT(*) AS cnt, COALESCE(SUM(t.amount_usd), 0) AS total "
                "FROM transactions t "
                "JOIN cardholders c ON t.cardholder_id = c.cardholder_id "
                "JOIN processor_settlements s ON t.txn_id = s.txn_id "
                "WHERE c.acct_risk_cd = 1 AND t.txn_adj_flg = 'N' AND t.amount_usd > 0 AND s.fraud_alert_flag = 1"
            ).fetchone()
            proc_row = conn.execute(
                "SELECT COUNT(DISTINCT processor_id) AS cnt FROM processor_settlements WHERE settlement_status = 'GATEWAY_TIMEOUT'"
            ).fetchone()
            prot_row = conn.execute(
                "SELECT COUNT(*) AS cnt, COALESCE(SUM(amount_protected_usd), 0) AS total FROM fraud_interventions"
            ).fetchone()
            return {
                "open_risk_sessions": int(open_row["cnt"]),
                "open_risk_usd": round(float(open_row["total"]), 2),
                "historical_flagged_txns": int(hist_row["cnt"]),
                "historical_exposed_usd": round(float(hist_row["total"]), 2),
                "degraded_processors": int(proc_row["cnt"]),
                "interventions_count": int(prot_row["cnt"]),
                "protected_usd": round(float(prot_row["total"]), 2),
            }

    def list_live_sessions(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM live_payment_sessions ORDER BY amount_usd DESC"
            ).fetchall()
            return [dict(r) for r in rows]

    def list_regional_risk(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT t.region,
                       COUNT(*) AS flagged_txns,
                       ROUND(SUM(t.amount_usd), 2) AS net_exposed_usd
                FROM transactions t
                JOIN cardholders c ON t.cardholder_id = c.cardholder_id
                JOIN processor_settlements s ON t.txn_id = s.txn_id
                WHERE c.acct_risk_cd = 1
                  AND t.txn_adj_flg = 'N'
                  AND t.amount_usd > 0
                  AND s.fraud_alert_flag = 1
                GROUP BY t.region
                ORDER BY net_exposed_usd DESC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def list_interventions(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM fraud_interventions ORDER BY intervention_id DESC"
            ).fetchall()
            return [dict(r) for r in rows]

    def trigger_fraud_stepup_hold(self, session_id: str, actor: str = "finguard-local-copilot") -> dict[str, Any]:
        """Execute a transactional step-up auth hold & processor reroute in local SQLite."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM live_payment_sessions WHERE session_id = ?", (session_id,)
            ).fetchone()
            if not row:
                raise ValueError(f"Session {session_id} not found")
            if row["status"] == "STEPUP_HOLD_ACTIVE":
                return {
                    "already_protected": True,
                    "session_id": session_id,
                    "amount_protected_usd": float(row["amount_usd"]),
                    "processor_id": row["processor_id"],
                }
            orig_proc = row["processor_id"]
            new_proc = "PROC-STRIPE-EU" if orig_proc == "PROC-ADYEN-APAC" else orig_proc
            conn.execute(
                "UPDATE live_payment_sessions SET processor_id = ?, status = 'STEPUP_HOLD_ACTIVE' WHERE session_id = ?",
                (new_proc, session_id),
            )
            cur = conn.execute(
                """
                INSERT INTO fraud_interventions (
                    session_id, cardholder_id, original_processor_id, new_processor_id,
                    action_taken, amount_protected_usd, policy_reference, actor
                ) VALUES (?, ?, ?, ?, ?, ?, 'FIN-FRAUD-POL-2026', ?)
                """,
                (
                    session_id,
                    row["cardholder_id"],
                    orig_proc,
                    new_proc,
                    row["recommended_action"],
                    row["amount_usd"],
                    actor,
                ),
            )
            conn.commit()
            return {
                "already_protected": False,
                "intervention_id": cur.lastrowid,
                "session_id": session_id,
                "customer_name": row["customer_name"],
                "original_processor_id": orig_proc,
                "new_processor_id": new_proc,
                "action_taken": row["recommended_action"],
                "amount_protected_usd": float(row["amount_usd"]),
                "policy_reference": "FIN-FRAUD-POL-2026",
            }

    def answer_prompt(self, prompt: str) -> dict[str, Any]:
        """Deterministic agent router for local mode (Policy, Lakehouse, Checkout Guard, Action)."""
        low = prompt.lower()
        match = re.search(r"(sess-fg-\d+)", low)
        if match and any(k in low for k in ("hold", "save", "protect", "step-up", "stepup", "reroute")):
            sid = match.group(1).upper()
            res = self.trigger_fraud_stepup_hold(sid)
            kpis = self.get_executive_kpis()
            if res["already_protected"]:
                text = f"Session **{sid}** is already protected under `FIN-FRAUD-POL-2026` (`STEPUP_HOLD_ACTIVE`)."
            else:
                text = (
                    f"**Step-Up Hold & Protection Executed (`{sid}`)**\n\n"
                    f"- **Client:** {res['customer_name']} (`acct_risk_cd = 1` Private Banking HNW)\n"
                    f"- **Action:** `{res['action_taken']}` (`{res['original_processor_id']}` → `{res['new_processor_id']}`)\n"
                    f"- **Amount Protected:** `${res['amount_protected_usd']:,.2f}`\n"
                    f"- **Audit Intervention ID:** `#{res['intervention_id']}` (`{res['policy_reference']}`)\n"
                    f"- **Updated Total Protected:** `${kpis['protected_usd']:,.2f}` across `{kpis['interventions_count']}` hold(s)"
                )
            return {"agent": "Checkout Guard · AlloyDB + Policy Guide", "text": text, "checks": 3}

        if any(k in low for k in ("policy", "hnw", "qualif", "who", "fin-fraud-pol")):
            text = (
                "**Compliance Policy (`FIN-FRAUD-POL-2026` via OKF v0.2 Knowledge Catalog)**\n\n"
                "- **Private Banking HNW (`acct_risk_cd = 1`):** Active tenure `>= 180` days, `ENHANCED` KYC, 12-hour Reg-E dispute SLA.\n"
                "- **Net Fraud Exposure Filter:** Exclusively `txn_adj_flg = 'N' AND amount_usd > 0` (excluding `'R'` reversals & negative POS glitches).\n"
                "- **Step-Up Hold Trigger:** `amount_usd >= $1,000.00` AND `device_risk_score >= 0.70` → `HOLD_AND_STEPUP_3DS` (plus processor reroute off `GATEWAY_TIMEOUT` lanes)."
            )
            return {"agent": "Policy Guide · Knowledge Catalog", "text": text, "checks": 2}

        if any(k in low for k in ("delay", "processor", "region", "iceberg", "exposure", "where")):
            reg = self.list_regional_risk()
            lines = "\n".join(
                f"- **{r['region']}:** `{r['flagged_txns']}` flagged txns (`${r['net_exposed_usd']:,.2f}` net HNW exposure)"
                for r in reg
            )
            return {
                "agent": "Fraud Lakehouse Analyst · BigQuery & Iceberg",
                "text": f"**Regional Net HNW Fraud Exposure (Clean Settled Only)**\n\n{lines}",
                "checks": 2,
            }

        sessions = [s for s in self.list_live_sessions() if s["status"] == "NEEDS_STEPUP_HOLD"]
        if not sessions:
            return {
                "agent": "Checkout Guard · AlloyDB",
                "text": "All live Private Banking HNW checkout sessions are currently protected!",
                "checks": 1,
            }
        lines = "\n".join(
            f"- **`{s['session_id']}`** ({s['customer_name']}, {s['region']}): `${s['amount_usd']:,.2f}` · risk `{s['device_risk_score']}` · `{s['recommended_action']}`"
            for s in sessions
        )
        return {
            "agent": "Checkout Guard · AlloyDB",
            "text": f"**Open At-Risk Private Banking Checkouts (`{len(sessions)}`)**\n\n{lines}",
            "checks": 1,
        }
