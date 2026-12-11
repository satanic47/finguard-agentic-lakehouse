-- Part 1: BigQuery Analytics View + BQML Boosted Tree + ARIMA_PLUS Forecast
CREATE OR REPLACE VIEW `{{PROJECT_ID}}.{{BQ_DATASET}}.v_cardholder_fraud_features` AS
WITH txn_agg AS (
  SELECT
    cardholder_id,
    COUNTIF(txn_adj_flg = 'N' AND amount_usd > 0) AS clean_txn_count,
    COUNTIF(txn_adj_flg = 'R') AS reversal_count,
    ROUND(SUM(CASE WHEN txn_adj_flg = 'N' AND amount_usd > 0 THEN amount_usd ELSE 0 END), 2) AS net_spend_usd,
    ROUND(AVG(device_risk_score), 3) AS avg_device_risk_score
  FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.transactions`
  GROUP BY cardholder_id
)
SELECT
  c.cardholder_id,
  c.region,
  c.acct_risk_cd,
  c.kyc_tier,
  c.tenure_days,
  c.historical_disputes,
  COALESCE(t.clean_txn_count, 0) AS clean_txn_count,
  COALESCE(t.reversal_count, 0) AS reversal_count,
  COALESCE(t.net_spend_usd, 0.0) AS net_spend_usd,
  COALESCE(t.avg_device_risk_score, 0.25) AS avg_device_risk_score,
  c.chargeback_propensity
FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.cardholders` AS c
LEFT JOIN txn_agg AS t USING (cardholder_id);

CREATE OR REPLACE MODEL `{{PROJECT_ID}}.{{BQ_DATASET}}.fraud_boosted_tree_v1`
OPTIONS(
  MODEL_TYPE = 'BOOSTED_TREE_CLASSIFIER',
  INPUT_LABEL_COLS = ['chargeback_propensity'],
  AUTO_CLASS_WEIGHTS = TRUE,
  MAX_TREE_DEPTH = 5,
  MAX_ITERATIONS = 30,
  EARLY_STOP = TRUE,
  ENABLE_GLOBAL_EXPLAIN = TRUE
) AS
SELECT * EXCEPT(cardholder_id)
FROM `{{PROJECT_ID}}.{{BQ_DATASET}}.v_cardholder_fraud_features`;

SELECT * FROM ML.EVALUATE(MODEL `{{PROJECT_ID}}.{{BQ_DATASET}}.fraud_boosted_tree_v1`);
