#!/usr/bin/env python3
"""Render toolbox/tools.template.yaml -> toolbox/tools.yaml without baking secrets."""

from __future__ import annotations

import os
from pathlib import Path


def render_tools_yaml(
    template_path: Path | None = None,
    output_path: Path | None = None,
) -> Path:
    root = Path(__file__).resolve().parent.parent
    tpl = template_path or (root / "toolbox" / "tools.template.yaml")
    out = output_path or (root / "toolbox" / "tools.yaml")

    replacements = {
        "__PROJECT_ID__": os.environ.get("PROJECT_ID", "demo-project"),
        "__BQ_LOCATION__": os.environ.get("BQ_LOCATION", "US"),
        "__BQ_DATASET__": os.environ.get("BQ_DATASET", "finguard_ds"),
        "__REGION__": os.environ.get("REGION", "us-central1"),
        "__ALLOYDB_CLUSTER_ID__": os.environ.get("ALLOYDB_CLUSTER_ID", "finguard-pg18-cluster"),
        "__ALLOYDB_INSTANCE_ID__": os.environ.get("ALLOYDB_INSTANCE_ID", "finguard-pg18-primary"),
        "__ALLOYDB_DATABASE__": os.environ.get("ALLOYDB_DATABASE", "postgres"),
        "__ALLOYDB_USER__": os.environ.get("ALLOYDB_USER", "postgres"),
    }
    text = tpl.read_text(encoding="utf-8")
    for token, val in replacements.items():
        text = text.replace(token, val)
    out.write_text(text, encoding="utf-8")
    return out


if __name__ == "__main__":
    p = render_tools_yaml()
    print(f"Rendered {p}")
