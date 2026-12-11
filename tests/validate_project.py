#!/usr/bin/env python3
"""Structural, AST, OKF v0.2, PDF, SQL, and MCP Toolbox validation for FinGuard."""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge_signals.generate_policy_pdfs import generate_pdfs
from toolbox.render_tools_yaml import render_tools_yaml


def check_required_assets() -> None:
    required = [
        "README.md",
        "AGENTS.md",
        ".env.example",
        ".gitignore",
        "Dockerfile",
        "requirements.txt",
        ".github/workflows/ci.yml",
        "deploy/k8s/deployment.yaml",
        ".agents/skills/finguard-agentic-lab/SKILL.md",
        ".agents/skills/finguard-compliance-auditor/SKILL.md",
        "okf_bundle/agents.md",
        "okf_bundle/assets.md",
        "okf_bundle/documents.md",
        "infra/dq_specs/transactions_dq_spec.json",
    ]
    for rel in required:
        p = ROOT / rel
        assert p.is_file() and p.stat().st_size > 0, f"Missing or empty asset: {rel}"
    print(f"[PASS] All {len(required)} required project assets verified")


def check_python_ast() -> None:
    py_files = list((ROOT / "data").glob("*.py")) + list((ROOT / "finguard_agent").glob("*.py")) + [
        ROOT / "app" / "command_center.py",
        ROOT / "toolbox" / "render_tools_yaml.py",
        ROOT / "knowledge_signals" / "generate_policy_pdfs.py",
    ]
    for pf in py_files:
        ast.parse(pf.read_text(encoding="utf-8"), filename=str(pf))
    print(f"[PASS] Python AST verified ({len(py_files)} files)")


def check_sql_and_dq() -> None:
    dq = json.loads((ROOT / "infra" / "dq_specs" / "transactions_dq_spec.json").read_text(encoding="utf-8"))
    assert len(dq["rules"]) >= 2
    bq_sql = (ROOT / "sql" / "01_bq_analytics_and_bqml.sql").read_text(encoding="utf-8")
    assert "txn_adj_flg = 'N' AND amount_usd > 0" in bq_sql
    assert "AS rows" not in bq_sql, "Reserved GoogleSQL keyword ROWS alias detected"
    tt_sql = (ROOT / "sql" / "02_bq_iceberg_time_travel.sql").read_text(encoding="utf-8")
    assert "AS s\n  FOR SYSTEM_TIME AS OF" in tt_sql
    print("[PASS] SQL guardrails & AutoDQ JSON verified")


def check_toolbox_yaml() -> None:
    tmp_out = ROOT / "toolbox" / "tools.yaml"
    render_tools_yaml(output_path=tmp_out)
    data = yaml.safe_load(tmp_out.read_text(encoding="utf-8"))
    assert len(data["sources"]) == 4
    assert len(data["tools"]) == 5
    assert len(data["toolsets"]) == 4
    assert data["tools"]["alloydb_list_at_risk_sessions"]["readOnly"] is True
    tmp_out.unlink(missing_ok=True)
    print("[PASS] MCP Toolbox YAML rendering & least-privilege separation verified")


def check_pdfs(tmp_dir: Path | None = None) -> None:
    out = tmp_dir or (ROOT / "knowledge_signals" / "generated")
    pdfs = generate_pdfs(out)
    assert len(pdfs) == 2
    for pdf in pdfs:
        raw = pdf.read_bytes()
        assert raw.startswith(b"%PDF-1.4") and b"%%EOF" in raw
    print("[PASS] Pure-Python PDF 1.4 policy generation verified")


def main() -> None:
    check_required_assets()
    check_python_ast()
    check_sql_and_dq()
    check_toolbox_yaml()
    check_pdfs()


if __name__ == "__main__":
    main()
