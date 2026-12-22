-- Run in one transaction on a fresh schema or a backed-up legacy database.
SET LOCAL lock_timeout = '10s';
LOCK TABLE sim_returns.return_cases IN SHARE ROW EXCLUSIVE MODE;
ALTER TABLE sim_returns.return_cases ADD COLUMN IF NOT EXISTS archived_repeat boolean NOT NULL DEFAULT false;

DROP TRIGGER IF EXISTS trg_guard_archive ON sim_returns.return_cases;
-- Preserve all original IDs, decisions, events and amounts. The first case wins.
WITH ranked AS (
  SELECT return_case_id, row_number() OVER (
    PARTITION BY order_id, order_item_id ORDER BY return_case_id
  ) AS sequence_number
  FROM sim_returns.return_cases
)
UPDATE sim_returns.return_cases c SET archived_repeat = true
FROM ranked r WHERE r.return_case_id = c.return_case_id
  AND r.sequence_number > 1 AND NOT c.archived_repeat;

CREATE UNIQUE INDEX IF NOT EXISTS ux_active_return_item
 ON sim_returns.return_cases (order_id, order_item_id) WHERE NOT archived_repeat;

CREATE OR REPLACE FUNCTION sim_returns.guard_archive() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.archived_repeat OR (TG_OP = 'UPDATE' AND OLD.archived_repeat) THEN
    RAISE EXCEPTION 'Archived repeats cannot be inserted or edited' USING ERRCODE = '23514';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER trg_guard_archive BEFORE INSERT OR UPDATE ON sim_returns.return_cases
 FOR EACH ROW EXECUTE FUNCTION sim_returns.guard_archive();

CREATE OR REPLACE VIEW sim_returns.v_active_cases AS
 SELECT * FROM sim_returns.return_cases WHERE NOT archived_repeat;

CREATE OR REPLACE VIEW sim_returns.v_financial_summary AS
SELECT COALESCE((SELECT SUM(price) FROM core.order_items),0)::numeric(14,2) AS total_revenue,
       (SELECT COUNT(DISTINCT order_id) FROM core.orders WHERE order_status='delivered') AS delivered_orders,
       COUNT(DISTINCT rc.order_id) FILTER (WHERE rc.decision='APPROVED') AS returned_orders,
       COUNT(*) FILTER (WHERE rc.decision='APPROVED') AS returned_items,
       (COUNT(*) FILTER (WHERE rc.decision='APPROVED'))::numeric / NULLIF((SELECT COUNT(*) FROM core.v_eligible_return_items),0) AS return_rate_per_delivered_item,
       COALESCE(SUM(rc.refund_amount) FILTER (WHERE rc.decision='APPROVED'),0)::numeric(14,2) AS total_refunds,
       COALESCE(SUM(rc.return_shipping_cost) FILTER (WHERE rc.decision='APPROVED'),0)::numeric(14,2) AS reverse_logistics_cost,
       COALESCE(SUM(rc.inspection_cost) FILTER (WHERE rc.decision='APPROVED'),0)::numeric(14,2) AS inspection_cost,
       COALESCE(SUM(rc.repair_cost) FILTER (WHERE rc.decision='APPROVED'),0)::numeric(14,2) AS repair_cost,
       COALESCE(SUM(rc.recovery_value) FILTER (WHERE rc.decision='APPROVED'),0)::numeric(14,2) AS recovered_value,
       COALESCE(SUM(rc.refund_amount+rc.return_shipping_cost+rc.inspection_cost+rc.repair_cost-rc.recovery_value) FILTER (WHERE rc.decision='APPROVED'),0)::numeric(14,2) AS net_return_loss,
       AVG(rc.refund_at-rc.request_at) FILTER (WHERE rc.decision='APPROVED') AS average_refund_duration
FROM sim_returns.v_active_cases rc;
CREATE OR REPLACE VIEW sim_returns.v_risk_summary AS
SELECT e.seller_id, e.category_name_en, e.customer_state AS region, COUNT(*) FILTER (WHERE r.decision='APPROVED') AS returned_items,
       SUM(r.refund_amount+r.return_shipping_cost+r.inspection_cost+r.repair_cost-r.recovery_value) FILTER (WHERE r.decision='APPROVED') AS net_return_loss
FROM sim_returns.v_active_cases r JOIN core.v_eligible_return_items e USING(order_id,order_item_id)
GROUP BY e.seller_id,e.category_name_en,e.customer_state;

CREATE SCHEMA IF NOT EXISTS reporting;
CREATE OR REPLACE VIEW reporting.vw_order_item_fact AS
SELECT i.order_id,i.order_item_id,o.order_status,o.purchased_at,o.delivered_at,o.estimated_delivery_at,
       i.product_id,i.seller_id,c.customer_id,c.customer_unique_id,c.state AS customer_state,
       p.category_name_en,p.weight_g,i.price,i.freight_value,(i.price+i.freight_value)::numeric(14,2) AS gross_item_value,
       (i.order_id || ':' || i.order_item_id)::text AS order_item_key,
       date_trunc('month', o.purchased_at)::date AS purchase_month,
       to_char(o.purchased_at, 'YYYY-MM') AS purchase_month_label
FROM core.order_items i JOIN core.orders o USING(order_id) JOIN core.customers c USING(customer_id)
LEFT JOIN core.products p USING(product_id);
CREATE OR REPLACE VIEW reporting.vw_return_case_fact AS
SELECT r.return_case_id,r.run_id,r.order_id,r.order_item_id,CASE WHEN r.reason_code = 'LATE_DELIVERY'
       AND coalesce(extract(day FROM (f.delivered_at-f.estimated_delivery_at)),0) <= 0
       THEN 'UNVERIFIED_DELAY' ELSE r.reason_code END AS reason_code,r.decision,r.request_at,r.decision_at,r.refund_at,r.disposition,
       r.refund_amount,r.return_shipping_cost,r.inspection_cost,r.repair_cost,r.recovery_value,
       (r.refund_amount+r.return_shipping_cost+r.inspection_cost+r.repair_cost-r.recovery_value)::numeric(14,2) AS net_return_loss,
       f.seller_id,f.category_name_en,f.customer_state,(r.order_id || ':' || r.order_item_id)::text AS order_item_key,
       EXTRACT(EPOCH FROM (r.refund_at - r.request_at))/3600.0 AS refund_duration_hours,
       (SELECT count(*) FROM sim_returns.return_cases old
        WHERE old.archived_repeat AND old.order_id=r.order_id
          AND old.order_item_id=r.order_item_id) AS excluded_repeats
FROM sim_returns.v_active_cases r JOIN reporting.vw_order_item_fact f USING(order_id,order_item_id);
CREATE OR REPLACE VIEW reporting.vw_return_financial_summary AS SELECT * FROM sim_returns.v_financial_summary;

-- Disconnected DirectQuery scenario selector for the Power BI What-if page.
CREATE OR REPLACE VIEW reporting.vw_return_reduction_scenarios AS
SELECT gs::numeric(4,2) AS reduction_rate,
       to_char(gs * 100, 'FM990') || '%' AS reduction_label
FROM generate_series(0.00::numeric, 0.30::numeric, 0.01::numeric) AS gs;
