#!/usr/bin/env python3
"""Deterministic FinTech Payments Fraud, Settlement & Checkout dataset generator.

Seeds realistic enterprise data-quality & semantic traps across 4 tables:
  1. cardholders.csv        (cryptic `acct_risk_cd`: 1=Private Banking HNW, 2=Affluent, 3=Retail)
  2. transactions.csv       (cryptic `txn_adj_flg`: 'N'=Settled Sale, 'R'=Chargeback/Reversal, negative glitches)
  3. processor_settlements.csv (Iceberg table with gateway timeout glitch `BATCH-FG-2026-Q3`)
  4. live_payment_sessions.csv (active high-value checkouts requiring real-time step-up auth / hold)
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import random
from pathlib import Path


REGIONS = ["North America", "Europe", "APAC", "LATAM"]
MERCHANTS = [
    ("MRC-LUX-01", "Aurelia Luxury Watches", "Luxury_Retail", "WH-EU-FRA", "Europe"),
    ("MRC-ELEC-02", "NovaTech Electronics", "Consumer_Electronics", "WH-APAC-SIN", "APAC"),
    ("MRC-TRAV-03", "SkyBridge Aviation", "Travel_Airlines", "WH-NA-LAX", "North America"),
    ("MRC-DIG-04", "CloudVault Digital", "Digital_Goods", "WH-EU-AMS", "Europe"),
]
PROCESSORS = ["PROC-STRIPE-EU", "PROC-ADYEN-APAC", "PROC-CHASE-NA", "PROC-WORLDPAY"]


def generate_all(output_dir: Path, num_cardholders: int = 1200, seed: int = 42) -> dict[str, int]:
    """Generate deterministic FinGuard CSV datasets and return row counts."""
    rng = random.Random(seed)
    output_dir.mkdir(parents=True, exist_ok=True)
    base_date = dt.date(2026, 9, 30)

    cardholders: list[dict[str, object]] = []
    for i in range(1, num_cardholders + 1):
        cid = f"CARD-{i:06d}"
        tier = rng.choices([1, 2, 3], weights=[0.18, 0.32, 0.50])[0]
        region = rng.choice(REGIONS)
        tenure_days = rng.randint(30, 1800) if tier != 1 else rng.randint(180, 2400)
        chargeback_flag = 1 if rng.random() < (0.14 if tier == 3 else 0.06) else 0
        cardholders.append(
            {
                "cardholder_id": cid,
                "full_name": f"Client {i:04d}",
                "region": region,
                "acct_risk_cd": tier,  # 1=Private Banking HNW, 2=Affluent, 3=Retail
                "kyc_tier": "ENHANCED" if tier == 1 else "STANDARD",
                "tenure_days": tenure_days,
                "historical_disputes": rng.randint(0, 3) if chargeback_flag else 0,
                "chargeback_propensity": chargeback_flag,
            }
        )

    transactions: list[dict[str, object]] = []
    settlements: list[dict[str, object]] = []
    txn_id_counter = 1
    for ch in cardholders:
        num_txns = rng.randint(2, 6)
        for _ in range(num_txns):
            tid = f"TXN-{txn_id_counter:07d}"
            txn_id_counter += 1
            mrc_id, mrc_name, category, hub, mrc_region = rng.choice(MERCHANTS)
            txn_date = base_date - dt.timedelta(days=rng.randint(0, 120))
            is_reversal = rng.random() < 0.08
            gross = round(rng.uniform(120.0, 4800.0), 2)
            # 0.5% POS negative glitch on raw amounts
            if rng.random() < 0.005:
                gross = -abs(gross)
            adj_flg = "R" if is_reversal else "N"
            transactions.append(
                {
                    "txn_id": tid,
                    "cardholder_id": ch["cardholder_id"],
                    "merchant_id": mrc_id,
                    "merchant_category": category,
                    "region": ch["region"],
                    "txn_date": txn_date.isoformat(),
                    "amount_usd": gross,
                    "txn_adj_flg": adj_flg,
                    "auth_channel": rng.choice(["3DS_APP", "CARD_PRESENT", "CROSS_BORDER_WEB"]),
                    "device_risk_score": round(rng.uniform(0.05, 0.96), 3),
                }
            )
            proc = rng.choice(PROCESSORS)
            is_glitched = proc == "PROC-ADYEN-APAC" and rng.random() < 0.15
            settlements.append(
                {
                    "settlement_id": f"SET-{txn_id_counter:07d}",
                    "txn_id": tid,
                    "merchant_id": mrc_id,
                    "processor_id": proc,
                    "settlement_batch_id": "BATCH-FG-2026-Q3" if is_glitched else "BATCH-FG-2026-Q3-OK",
                    "settlement_status": "GATEWAY_TIMEOUT" if is_glitched else ("FLAGGED_FRAUD" if rng.random() < 0.07 else "SETTLED"),
                    "fraud_alert_flag": bool(is_glitched or rng.random() < 0.07),
                    "latency_ms": 4800.0 if is_glitched else round(rng.uniform(80.0, 420.0), 1),
                    "stepup_auth_eligible": ch["acct_risk_cd"] == 1 and gross > 1000.0,
                    "dispute_window_hours": 12 if ch["acct_risk_cd"] == 1 else 48,
                }
            )

    live_sessions = [
        {
            "session_id": "SESS-FG-9001",
            "cardholder_id": "CARD-000001",
            "customer_name": "Elena Vance",
            "acct_risk_cd": 1,
            "region": "Europe",
            "merchant_id": "MRC-LUX-01",
            "processor_id": "PROC-STRIPE-EU",
            "amount_usd": 3850.00,
            "device_risk_score": 0.89,
            "status": "NEEDS_STEPUP_HOLD",
            "recommended_action": "HOLD_AND_STEPUP_3DS",
        },
        {
            "session_id": "SESS-FG-9002",
            "cardholder_id": "CARD-000003",
            "customer_name": "Priya Nair",
            "acct_risk_cd": 1,
            "region": "APAC",
            "merchant_id": "MRC-ELEC-02",
            "processor_id": "PROC-ADYEN-APAC",
            "amount_usd": 3120.50,
            "device_risk_score": 0.84,
            "status": "NEEDS_STEPUP_HOLD",
            "recommended_action": "REROUTE_PROCESSOR_AND_STEPUP",
        },
        {
            "session_id": "SESS-FG-9003",
            "cardholder_id": "CARD-000007",
            "customer_name": "Marcus Chen",
            "acct_risk_cd": 1,
            "region": "North America",
            "merchant_id": "MRC-TRAV-03",
            "processor_id": "PROC-CHASE-NA",
            "amount_usd": 2490.00,
            "device_risk_score": 0.78,
            "status": "NEEDS_STEPUP_HOLD",
            "recommended_action": "HOLD_AND_STEPUP_3DS",
        },
        {
            "session_id": "SESS-FG-9004",
            "cardholder_id": "CARD-000011",
            "customer_name": "Claire Alvarez",
            "acct_risk_cd": 1,
            "region": "Europe",
            "merchant_id": "MRC-DIG-04",
            "processor_id": "PROC-WORLDPAY",
            "amount_usd": 1750.00,
            "device_risk_score": 0.72,
            "status": "NEEDS_STEPUP_HOLD",
            "recommended_action": "HOLD_AND_STEPUP_3DS",
        },
    ]

    datasets = {
        "cardholders.csv": cardholders,
        "transactions.csv": transactions,
        "processor_settlements.csv": settlements,
        "live_payment_sessions.csv": live_sessions,
    }
    counts: dict[str, int] = {}
    for fname, rows in datasets.items():
        path = output_dir / fname
        with path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        counts[fname] = len(rows)
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate FinGuard synthetic datasets.")
    parser.add_argument("--output-dir", default="data/generated")
    parser.add_argument("--cardholders", type=int, default=1200)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    counts = generate_all(Path(args.output_dir), num_cardholders=args.cardholders, seed=args.seed)
    for k, v in counts.items():
        print(f"Generated {k}: {v:,} rows")


if __name__ == "__main__":
    main()
