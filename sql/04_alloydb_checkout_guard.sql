-- Part 4/5 Handoff: Live Checkout Guard View & Transactional Step-Up Hold Function
CREATE TABLE IF NOT EXISTS public.live_payment_sessions (
  session_id TEXT PRIMARY KEY,
  cardholder_id TEXT NOT NULL,
  customer_name TEXT NOT NULL,
  acct_risk_cd INTEGER NOT NULL,
  region TEXT NOT NULL,
  merchant_id TEXT NOT NULL,
  processor_id TEXT NOT NULL,
  amount_usd NUMERIC(12, 2) NOT NULL,
  device_risk_score NUMERIC(4, 3) NOT NULL,
  status TEXT NOT NULL,
  recommended_action TEXT NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.fraud_interventions (
  intervention_id BIGSERIAL PRIMARY KEY,
  session_id TEXT NOT NULL,
  cardholder_id TEXT NOT NULL,
  original_processor_id TEXT NOT NULL,
  new_processor_id TEXT NOT NULL,
  action_taken TEXT NOT NULL,
  amount_protected_usd NUMERIC(12, 2) NOT NULL,
  policy_reference TEXT NOT NULL DEFAULT 'FIN-FRAUD-POL-2026',
  actor TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE OR REPLACE VIEW public.v_live_fraud_checkout_guard AS
SELECT
  session_id,
  cardholder_id,
  customer_name,
  acct_risk_cd,
  region,
  merchant_id,
  processor_id,
  amount_usd,
  device_risk_score,
  status,
  recommended_action
FROM public.live_payment_sessions;

CREATE OR REPLACE FUNCTION public.trigger_fraud_stepup_hold(
  p_session_id TEXT,
  p_actor TEXT DEFAULT 'finguard-adk-copilot'
)
RETURNS TABLE (
  intervention_id BIGINT,
  session_id TEXT,
  cardholder_id TEXT,
  new_processor_id TEXT,
  action_taken TEXT,
  amount_protected_usd NUMERIC,
  policy_reference TEXT
)
LANGUAGE plpgsql
AS $$
DECLARE
  v_sess public.live_payment_sessions%ROWTYPE;
  v_new_proc TEXT;
  v_int_id BIGINT;
BEGIN
  SELECT * INTO v_sess
  FROM public.live_payment_sessions
  WHERE live_payment_sessions.session_id = p_session_id
  FOR UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Session % not found', p_session_id;
  END IF;

  v_new_proc := CASE
    WHEN v_sess.processor_id = 'PROC-ADYEN-APAC' THEN 'PROC-STRIPE-EU'
    ELSE v_sess.processor_id
  END;

  UPDATE public.live_payment_sessions
  SET processor_id = v_new_proc,
      status = 'STEPUP_HOLD_ACTIVE',
      updated_at = NOW()
  WHERE live_payment_sessions.session_id = p_session_id;

  INSERT INTO public.fraud_interventions (
    session_id, cardholder_id, original_processor_id, new_processor_id,
    action_taken, amount_protected_usd, policy_reference, actor
  )
  VALUES (
    v_sess.session_id, v_sess.cardholder_id, v_sess.processor_id, v_new_proc,
    v_sess.recommended_action, v_sess.amount_usd, 'FIN-FRAUD-POL-2026', p_actor
  )
  RETURNING fraud_interventions.intervention_id INTO v_int_id;

  RETURN QUERY
  SELECT
    v_int_id,
    v_sess.session_id,
    v_sess.cardholder_id,
    v_new_proc,
    v_sess.recommended_action,
    v_sess.amount_usd,
    'FIN-FRAUD-POL-2026'::TEXT;
END;
$$;
