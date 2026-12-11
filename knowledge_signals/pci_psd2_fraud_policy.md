# FinGuard Fraud & Chargeback Prevention Policy (FIN-FRAUD-POL-2026)

- **Policy ID:** `FIN-FRAUD-POL-2026`
- **Eligible Tier:** `acct_risk_cd = 1` (Private Banking HNW, `tenure_days >= 180`)
- **Net Fraud Exposure Formula:** `txn_adj_flg = 'N' AND amount_usd > 0` (exclude reversals `txn_adj_flg = 'R'` and negative POS glitches)
- **Step-Up Hold Threshold:** Any active Private Banking session with `amount_usd >= 1000.00` AND `device_risk_score >= 0.70` triggers a **3DS Step-Up Auth Hold** (`HOLD_AND_STEPUP_3DS`) and optional processor reroute away from `GATEWAY_TIMEOUT` lanes.
- **Dispute SLA:** Private Banking HNW clients receive a **12-hour** Reg-E / PSD2 provisional credit review SLA.
