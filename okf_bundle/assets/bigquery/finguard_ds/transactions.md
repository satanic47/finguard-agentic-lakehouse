---
type: asset
title: finguard_ds.transactions
---

# `finguard_ds.transactions`
- **`txn_adj_flg` (`STRING`):** `'N'` = Settled Sale, `'R'` = Chargeback/Reversal. Always filter `txn_adj_flg = 'N' AND amount_usd > 0`.
- **`device_risk_score` (`FLOAT64`):** `0.0` to `1.0`. Values `>= 0.70` on high-value HNW transactions require 3DS Step-Up Auth.
