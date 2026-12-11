-- Part 3: BigQuery 4-Part P.C.N.T. Zero-Copy Join + Governed Risk View + Time Travel Audit
CREATE OR REPLACE VIEW `{{PROJECT_ID}}.{{BQ_DATASET}}.v_hnw_fraud_risk_exposure` AS
SELECT
  t.txn_id,
  t.cardholder_id,
  t.txn_date,
  t.region,
  t.merchant_id,
  t.merchant_category,
  t.amount_usd,
  t.device_risk_score,
  c.acct_risk_cd,
  c.tenure_days,
  s.processor_id,
  s.settlement_status,
  s.fraud_alert_flag,
  s.latency_ms,
  s.stepup_auth_eligible,
  s.dispute_window_hours
FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.transactions` AS t
INNER JOIN `{{PROJECT_ID}}.{{BQ_DATASET}}.cardholders` AS c
  ON t.cardholder_id = c.cardholder_id
INNER JOIN `{{PROJECT_ID}}.{{LAKEHOUSE_CATALOG_ID}}.{{ICEBERG_NAMESPACE}}.processor_settlements` AS s
  ON t.txn_id = s.txn_id
WHERE c.acct_risk_cd = 1
  AND t.txn_adj_flg = 'N'
  AND t.amount_usd > 0;

-- Time Travel Audit (replace SNAPSHOT_V1_TIMESTAMP with PyIceberg v1 UTC timestamp)
SELECT
  s.processor_id,
  COUNTIF(s.fraud_alert_flag) AS flagged_txns,
  ROUND(SUM(CASE WHEN s.fraud_alert_flag THEN t.amount_usd ELSE 0 END), 2) AS exposed_usd
FROM `{{PROJECT_ID}}.{{LAKEHOUSE_CATALOG_ID}}.{{ICEBERG_NAMESPACE}}.processor_settlements` AS s
  FOR SYSTEM_TIME AS OF TIMESTAMP 'SNAPSHOT_V1_TIMESTAMP'
INNER JOIN `{{PROJECT_ID}}.{{BQ_DATASET}}.transactions` AS t
  ON s.txn_id = t.txn_id
WHERE t.txn_adj_flg = 'N' AND t.amount_usd > 0
GROUP BY s.processor_id
ORDER BY exposed_usd DESC;
