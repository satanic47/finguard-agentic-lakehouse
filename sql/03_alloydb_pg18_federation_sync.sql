-- Part 4: AlloyDB PostgreSQL 18 Federation (bigquery_fdw), Managed Sync (alloydb_sync), and Direct Iceberg (USING iceberg)
CREATE EXTENSION IF NOT EXISTS bigquery_fdw;
CREATE EXTENSION IF NOT EXISTS alloydb_sync CASCADE;

CREATE SERVER IF NOT EXISTS bigquery_server
  FOREIGN DATA WRAPPER bigquery_fdw
  OPTIONS (region '{{BQ_LOCATION}}');

REVOKE USAGE ON FOREIGN SERVER bigquery_server FROM PUBLIC;
GRANT USAGE ON FOREIGN SERVER bigquery_server TO {{ALLOYDB_USER}};

CREATE USER MAPPING IF NOT EXISTS FOR {{ALLOYDB_USER}} SERVER bigquery_server;

DROP FOREIGN TABLE IF EXISTS public.ft_hnw_fraud_risk;
CREATE FOREIGN TABLE public.ft_hnw_fraud_risk (
  txn_id VARCHAR,
  cardholder_id VARCHAR,
  region VARCHAR,
  merchant_id VARCHAR,
  processor_id VARCHAR,
  amount_usd DOUBLE PRECISION,
  device_risk_score DOUBLE PRECISION,
  settlement_status VARCHAR,
  fraud_alert_flag BOOLEAN,
  stepup_auth_eligible BOOLEAN
) SERVER bigquery_server
OPTIONS (
  project_id '{{PROJECT_ID}}',
  dataset '{{BQ_DATASET}}',
  table 'v_hnw_fraud_risk_exposure'
);

DROP TABLE IF EXISTS public.processor_settlements_iceberg;
CREATE TABLE public.processor_settlements_iceberg (
  settlement_id TEXT,
  txn_id TEXT,
  merchant_id TEXT,
  processor_id TEXT,
  settlement_batch_id TEXT,
  settlement_status TEXT,
  fraud_alert_flag BOOLEAN,
  latency_ms DOUBLE PRECISION,
  stepup_auth_eligible BOOLEAN,
  dispute_window_hours INTEGER
) USING iceberg
OPTIONS (
  uri 'bl://projects/{{PROJECT_ID}}/catalogs/{{EUC_LAKEHOUSE_CATALOG_ID}}/databases/{{ICEBERG_NAMESPACE}}/tables/processor_settlements'
);

SELECT google_columnar_engine_add('processor_settlements_iceberg');
