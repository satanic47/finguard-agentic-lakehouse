---
type: asset
title: finguard_ds.cardholders
---

# `finguard_ds.cardholders`
- **`acct_risk_cd` (`INT64`):** `1` = Private Banking HNW (highest priority), `2` = Affluent, `3` = Retail.
- **`kyc_tier` (`STRING`):** `ENHANCED` for `acct_risk_cd = 1`, `STANDARD` otherwise.
- **`tenure_days` (`INT64`):** Must be `>= 180` for HNW provisional credit SLA eligibility.
