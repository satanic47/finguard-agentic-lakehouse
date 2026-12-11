---
type: policy
title: PCI-DSS & PSD2 Step-Up Policy (FIN-FRAUD-POL-2026)
---

# Policy `FIN-FRAUD-POL-2026`
- Triggers `HOLD_AND_STEPUP_3DS` when `acct_risk_cd = 1`, `amount_usd >= 1000.00`, and `device_risk_score >= 0.70`.
- Triggers `REROUTE_PROCESSOR_AND_STEPUP` when the assigned processor has active `GATEWAY_TIMEOUT` alerts.
