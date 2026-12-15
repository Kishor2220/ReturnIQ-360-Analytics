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
SELECT r.return_case_id,r.run_id,r.order_id,r.order_item_id,r.reason_code,r.decision,r.request_at,r.decision_at,r.refund_at,r.disposition,
       r.refund_amount,r.return_shipping_cost,r.inspection_cost,r.repair_cost,r.recovery_value,
       (r.refund_amount+r.return_shipping_cost+r.inspection_cost+r.repair_cost-r.recovery_value)::numeric(14,2) AS net_return_loss,
       f.seller_id,f.category_name_en,f.customer_state,(r.order_id || ':' || r.order_item_id)::text AS order_item_key,
       EXTRACT(EPOCH FROM (r.refund_at - r.request_at))/3600.0 AS refund_duration_hours
FROM sim_returns.return_cases r JOIN reporting.vw_order_item_fact f USING(order_id,order_item_id);
CREATE OR REPLACE VIEW reporting.vw_return_financial_summary AS SELECT * FROM sim_returns.v_financial_summary;

-- Disconnected DirectQuery scenario selector for the Power BI What-if page.
CREATE OR REPLACE VIEW reporting.vw_return_reduction_scenarios AS
SELECT gs::numeric(4,2) AS reduction_rate,
       to_char(gs * 100, 'FM990') || '%' AS reduction_label
FROM generate_series(0.00::numeric, 0.30::numeric, 0.01::numeric) AS gs;
