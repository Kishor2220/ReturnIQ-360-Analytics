-- Additive, idempotent migration. Existing columns, grants and records are preserved.
-- Execute with psql -v ON_ERROR_STOP=1 against returniq_demo on port 55432.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
CREATE OR REPLACE VIEW reporting.vw_return_case_fact AS
SELECT r.return_case_id,r.run_id,r.order_id,r.order_item_id,r.reason_code,r.decision,r.request_at,r.decision_at,r.refund_at,r.disposition,
       r.refund_amount,r.return_shipping_cost,r.inspection_cost,r.repair_cost,r.recovery_value,
       (r.refund_amount+r.return_shipping_cost+r.inspection_cost+r.repair_cost-r.recovery_value)::numeric(14,2) AS net_return_loss,
       f.seller_id,f.category_name_en,f.customer_state,(r.order_id || ':' || r.order_item_id)::text AS order_item_key,
       EXTRACT(EPOCH FROM (r.refund_at - r.request_at))/3600.0 AS refund_duration_hours
FROM sim_returns.return_cases r JOIN reporting.vw_order_item_fact f USING(order_id,order_item_id);
COMMIT;
