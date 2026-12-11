---
type: asset
title: finguard_lakehouse.payments.processor_settlements
---

# `finguard_lakehouse.payments.processor_settlements` (Apache Iceberg)
- Managed by BigLake Iceberg REST Catalog in `vended-credentials` mode.
- Evolved columns: `stepup_auth_eligible` (`BOOLEAN`), `dispute_window_hours` (`INT32`).
- Watch for `settlement_status = 'GATEWAY_TIMEOUT'` on `PROC-ADYEN-APAC` (`BATCH-FG-2026-Q3`).
