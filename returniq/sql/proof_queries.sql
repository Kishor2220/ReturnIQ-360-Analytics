-- Run after importing Olist and simulating returns.
SELECT * FROM sim_returns.v_financial_summary;
SELECT seller_id, category_name_en, region, returned_items, net_return_loss FROM sim_returns.v_risk_summary ORDER BY net_return_loss DESC NULLS LAST;
SELECT r.order_id,r.order_item_id,r.reason_code,r.decision,r.refund_amount,r.return_shipping_cost,r.inspection_cost,r.repair_cost,r.recovery_value,e.event_type,e.occurred_at FROM sim_returns.return_cases r JOIN sim_returns.return_events e USING(return_case_id) ORDER BY r.return_case_id,e.occurred_at;
-- Duplicate prevention: must be zero.
SELECT run_id,order_id,order_item_id,count(*) FROM sim_returns.return_cases GROUP BY 1,2,3 HAVING count(*)>1;
-- Refund is item price plus that item's freight allocation, once per approved item.
SELECT r.return_case_id,r.refund_amount,oi.price+oi.freight_value AS expected_refund FROM sim_returns.return_cases r JOIN core.order_items oi USING(order_id,order_item_id) WHERE r.decision='APPROVED';
