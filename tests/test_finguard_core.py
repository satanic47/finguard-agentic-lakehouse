"""Pytest regression & integration suite for FinGuard Agentic Lakehouse."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from data.generate_finguard_data import generate_all
from finguard_agent.local_engine import FinGuardLocalEngine
from finguard_agent.runtime import extract_non_thought_text, run_agent_turn
from tests.validate_project import (
    check_pdfs,
    check_python_ast,
    check_required_assets,
    check_sql_and_dq,
    check_toolbox_yaml,
)


def test_project_validators(tmp_path: Path) -> None:
    check_required_assets()
    check_python_ast()
    check_sql_and_dq()
    check_toolbox_yaml()
    check_pdfs(tmp_dir=tmp_path / "pdfs")


def test_deterministic_data_generator(tmp_path: Path) -> None:
    c1 = generate_all(tmp_path / "run1", num_cardholders=100, seed=42)
    c2 = generate_all(tmp_path / "run2", num_cardholders=100, seed=42)
    assert c1 == c2
    assert c1["cardholders.csv"] == 100
    assert c1["live_payment_sessions.csv"] == 4
    assert c1["transactions.csv"] == c1["processor_settlements.csv"]


def test_local_engine_kpis_and_stepup_hold(tmp_path: Path) -> None:
    db_file = tmp_path / "test_finguard.db"
    engine = FinGuardLocalEngine(root_dir=ROOT, db_path=db_file)
    kpis_before = engine.get_executive_kpis()
    assert kpis_before["open_risk_sessions"] == 4
    assert kpis_before["interventions_count"] == 0
    assert kpis_before["degraded_processors"] >= 1

    # Trigger hold on SESS-FG-9002 (uses PROC-ADYEN-APAC -> reroutes to PROC-STRIPE-EU)
    res = engine.trigger_fraud_stepup_hold("SESS-FG-9002", actor="pytest")
    assert res["already_protected"] is False
    assert res["new_processor_id"] == "PROC-STRIPE-EU"
    assert res["policy_reference"] == "FIN-FRAUD-POL-2026"
    assert res["amount_protected_usd"] == 3120.50

    # Idempotency guard on already protected session
    res2 = engine.trigger_fraud_stepup_hold("SESS-FG-9002", actor="pytest")
    assert res2["already_protected"] is True

    kpis_after = engine.get_executive_kpis()
    assert kpis_after["open_risk_sessions"] == 3
    assert kpis_after["interventions_count"] == 1
    assert kpis_after["protected_usd"] == 3120.50


def test_local_agent_routing(tmp_path: Path) -> None:
    engine = FinGuardLocalEngine(root_dir=ROOT, db_path=tmp_path / "agent_test.db")
    p_policy = run_agent_turn("Who qualifies for FIN-FRAUD-POL-2026?", engine=engine)
    assert "acct_risk_cd = 1" in p_policy["text"]

    p_region = run_agent_turn("Where is fraud exposure highest?", engine=engine)
    assert "Regional Net HNW Fraud Exposure" in p_region["text"]

    p_hold = run_agent_turn("Hold SESS-FG-9001 now", engine=engine)
    assert "Step-Up Hold & Protection Executed" in p_hold["text"]
    assert "FIN-FRAUD-POL-2026" in p_hold["text"]


def test_thought_part_filtering() -> None:
    parts = [
        SimpleNamespace(text="internal reasoning trace", thought=True),
        SimpleNamespace(text="Final grounded response.", thought=False),
        SimpleNamespace(text="Additional detail."),
    ]
    filtered = extract_non_thought_text(parts)
    assert filtered == ["Final grounded response.", "Additional detail."]
