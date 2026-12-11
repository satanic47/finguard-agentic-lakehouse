---
type: concept
title: Net Fraud Exposure
---

# Net Fraud Exposure
Calculated exclusively over valid settled transactions: `WHERE txn_adj_flg = 'N' AND amount_usd > 0`.
Excludes reversals (`txn_adj_flg = 'R'`) and negative POS glitches (`amount_usd <= 0`).
