#!/usr/bin/env python3
"""Pure-Python PDF 1.4 generator for FinGuard compliance policy documents."""

from __future__ import annotations

from pathlib import Path


def build_minimal_pdf(title: str, lines: list[str]) -> bytes:
    """Build a valid single-page PDF 1.4 document with zero third-party deps."""
    text_cmds = ["BT", "/F1 14 Tf", "50 750 Td", f"({title}) Tj", "/F1 10 Tf", "0 -24 Td"]
    for line in lines:
        safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        text_cmds.append(f"({safe}) Tj")
        text_cmds.append("0 -16 Td")
    text_cmds.append("ET")
    stream = "\n".join(text_cmds).encode("latin-1", errors="replace")

    objs = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        f"4 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii"))
    return bytes(out)


def generate_pdfs(out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    docs = {
        "pci_psd2_fraud_policy.pdf": (
            "FinGuard Policy FIN-FRAUD-POL-2026: PCI-DSS & PSD2 Fraud Controls",
            [
                "1. Private Banking HNW: acct_risk_cd = 1 with tenure_days >= 180.",
                "2. Net Fraud Exposure: txn_adj_flg = 'N' AND amount_usd > 0.",
                "3. Step-Up Hold: amount_usd >= 1000.00 AND device_risk_score >= 0.70.",
                "4. Dispute SLA: 12-hour provisional credit review for HNW clients.",
            ],
        ),
        "reg_e_dispute_sla.pdf": (
            "FinGuard Reg-E Dispute & Processor Failover Handbook",
            [
                "1. Exclude reversal rows (txn_adj_flg = 'R') from gross sales.",
                "2. Reroute checkouts away from GATEWAY_TIMEOUT processor lanes.",
                "3. Log every step-up hold in public.fraud_interventions with policy ID.",
            ],
        ),
    }
    written: list[Path] = []
    for fname, (title, lines) in docs.items():
        p = out_dir / fname
        p.write_bytes(build_minimal_pdf(title, lines))
        written.append(p)
    return written


if __name__ == "__main__":
    for p in generate_pdfs(Path("knowledge_signals/generated")):
        print(f"Generated {p} ({p.stat().st_size} bytes)")
