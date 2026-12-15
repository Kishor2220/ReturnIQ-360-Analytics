-- ReturnIQ-360: Olist historical foundation and simulated-return lifecycle.
-- Historical Olist data and simulated returns are intentionally separated.
CREATE SCHEMA IF NOT EXISTS raw_olist;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS sim_returns;

CREATE TABLE IF NOT EXISTS raw_olist.orders (order_id text PRIMARY KEY, customer_id text, order_status text, order_purchase_timestamp text, order_approved_at text, order_delivered_carrier_date text, order_delivered_customer_date text, order_estimated_delivery_date text);
CREATE TABLE IF NOT EXISTS raw_olist.order_items (order_id text, order_item_id text, product_id text, seller_id text, shipping_limit_date text, price text, freight_value text, PRIMARY KEY(order_id, order_item_id));
CREATE TABLE IF NOT EXISTS raw_olist.payments (order_id text, payment_sequential text, payment_type text, payment_installments text, payment_value text, PRIMARY KEY(order_id, payment_sequential));
CREATE TABLE IF NOT EXISTS raw_olist.customers (customer_id text PRIMARY KEY, customer_unique_id text, customer_zip_code_prefix text, customer_city text, customer_state text);
CREATE TABLE IF NOT EXISTS raw_olist.sellers (seller_id text PRIMARY KEY, seller_zip_code_prefix text, seller_city text, seller_state text);
CREATE TABLE IF NOT EXISTS raw_olist.products (product_id text PRIMARY KEY, product_category_name text, product_name_lenght text, product_description_lenght text, product_photos_qty text, product_weight_g text, product_length_cm text, product_height_cm text, product_width_cm text);
CREATE TABLE IF NOT EXISTS raw_olist.reviews (review_id text, order_id text, review_score text, review_comment_title text, review_comment_message text, review_creation_date text, review_answer_timestamp text, PRIMARY KEY(review_id, order_id));
CREATE TABLE IF NOT EXISTS raw_olist.geolocation (geolocation_zip_code_prefix text, geolocation_lat text, geolocation_lng text, geolocation_city text, geolocation_state text);
CREATE TABLE IF NOT EXISTS raw_olist.category_translation (product_category_name text PRIMARY KEY, product_category_name_english text);

CREATE TABLE IF NOT EXISTS core.customers (customer_id text PRIMARY KEY, customer_unique_id text, zip_prefix integer, city text, state text);
CREATE TABLE IF NOT EXISTS core.sellers (seller_id text PRIMARY KEY, zip_prefix integer, city text, state text);
CREATE TABLE IF NOT EXISTS core.products (product_id text PRIMARY KEY, category_name_pt text, category_name_en text, weight_g numeric, length_cm numeric, height_cm numeric, width_cm numeric);
CREATE TABLE IF NOT EXISTS core.orders (order_id text PRIMARY KEY, customer_id text REFERENCES core.customers(customer_id), order_status text, purchased_at timestamp, approved_at timestamp, delivered_carrier_at timestamp, delivered_at timestamp, estimated_delivery_at timestamp);
CREATE TABLE IF NOT EXISTS core.order_items (order_id text REFERENCES core.orders(order_id), order_item_id integer, product_id text REFERENCES core.products(product_id), seller_id text REFERENCES core.sellers(seller_id), shipping_limit_at timestamp, price numeric(14,2) NOT NULL, freight_value numeric(14,2) NOT NULL, PRIMARY KEY(order_id, order_item_id));
CREATE TABLE IF NOT EXISTS core.payments (order_id text REFERENCES core.orders(order_id), payment_sequential integer, payment_type text, payment_installments integer, payment_value numeric(14,2), PRIMARY KEY(order_id, payment_sequential));
CREATE TABLE IF NOT EXISTS core.reviews (review_id text, order_id text REFERENCES core.orders(order_id), review_score integer CHECK(review_score BETWEEN 1 AND 5), review_title text, review_message text, created_at timestamp, answered_at timestamp, PRIMARY KEY(review_id, order_id));
CREATE TABLE IF NOT EXISTS core.geolocation (zip_prefix integer, latitude numeric, longitude numeric, city text, state text);
CREATE TABLE IF NOT EXISTS staging.orders (LIKE core.orders INCLUDING DEFAULTS);
CREATE TABLE IF NOT EXISTS staging.order_items (LIKE core.order_items INCLUDING DEFAULTS);
CREATE TABLE IF NOT EXISTS staging.payments (LIKE core.payments INCLUDING DEFAULTS);
CREATE TABLE IF NOT EXISTS staging.customers (LIKE core.customers INCLUDING DEFAULTS);
CREATE TABLE IF NOT EXISTS staging.sellers (LIKE core.sellers INCLUDING DEFAULTS);
CREATE TABLE IF NOT EXISTS staging.products (LIKE core.products INCLUDING DEFAULTS);
CREATE TABLE IF NOT EXISTS staging.reviews (LIKE core.reviews INCLUDING DEFAULTS);
CREATE TABLE IF NOT EXISTS staging.geolocation (LIKE core.geolocation INCLUDING DEFAULTS);
CREATE INDEX IF NOT EXISTS ix_core_orders_status ON core.orders(order_status);
CREATE INDEX IF NOT EXISTS ix_core_items_seller ON core.order_items(seller_id);
CREATE INDEX IF NOT EXISTS ix_core_items_product ON core.order_items(product_id);
CREATE INDEX IF NOT EXISTS ix_core_reviews_order ON core.reviews(order_id);

CREATE TABLE IF NOT EXISTS sim_returns.cost_parameters (
  parameter_set_id integer PRIMARY KEY DEFAULT 1 CHECK(parameter_set_id=1),
  reverse_base_cost numeric(12,2) NOT NULL DEFAULT 8.00,
  reverse_cost_per_distance_unit numeric(12,4) NOT NULL DEFAULT .0150,
  inspection_cost numeric(12,2) NOT NULL DEFAULT 3.50,
  repair_cost numeric(12,2) NOT NULL DEFAULT 12.00,
  restock_recovery_rate numeric(5,4) NOT NULL DEFAULT .90,
  open_box_recovery_rate numeric(5,4) NOT NULL DEFAULT .65,
  repaired_recovery_rate numeric(5,4) NOT NULL DEFAULT .55,
  discard_recovery_rate numeric(5,4) NOT NULL DEFAULT .00
);
INSERT INTO sim_returns.cost_parameters(parameter_set_id) VALUES (1) ON CONFLICT DO NOTHING;
CREATE TABLE IF NOT EXISTS sim_returns.simulation_runs (
  run_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, seed integer NOT NULL, requested_events integer NOT NULL CHECK(requested_events IN (10,50,100)), created_at timestamptz NOT NULL DEFAULT now(), note text
);
CREATE TABLE IF NOT EXISTS sim_returns.return_cases (
  return_case_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  run_id bigint NOT NULL REFERENCES sim_returns.simulation_runs(run_id) ON DELETE CASCADE,
  order_id text NOT NULL, order_item_id integer NOT NULL,
  reason_code text NOT NULL CHECK(reason_code IN ('DAMAGED','NOT_AS_DESCRIBED','LATE_DELIVERY','BUYER_REMORSE','WRONG_ITEM')),
  request_at timestamp NOT NULL, decision text NOT NULL CHECK(decision IN ('APPROVED','REJECTED')),
  decision_at timestamp NOT NULL, received_at timestamp, inspected_at timestamp,
  disposition text CHECK(disposition IN ('RESTOCK','OPEN_BOX','REPAIR','DISCARD')),
  refund_at timestamp, refund_amount numeric(14,2) NOT NULL DEFAULT 0 CHECK(refund_amount >= 0),
  return_shipping_cost numeric(14,2) NOT NULL DEFAULT 0 CHECK(return_shipping_cost >= 0),
  inspection_cost numeric(14,2) NOT NULL DEFAULT 0 CHECK(inspection_cost >= 0),
  repair_cost numeric(14,2) NOT NULL DEFAULT 0 CHECK(repair_cost >= 0),
  recovery_value numeric(14,2) NOT NULL DEFAULT 0 CHECK(recovery_value >= 0),
  UNIQUE(run_id, order_id, order_item_id),
  FOREIGN KEY(order_id, order_item_id) REFERENCES core.order_items(order_id, order_item_id)
);
CREATE TABLE IF NOT EXISTS sim_returns.return_events (
  return_event_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, return_case_id bigint NOT NULL REFERENCES sim_returns.return_cases(return_case_id) ON DELETE CASCADE,
  event_type text NOT NULL CHECK(event_type IN ('REQUESTED','APPROVED','REJECTED','LABEL_CREATED','IN_TRANSIT','RECEIVED','INSPECTED','DISPOSITIONED','REFUNDED')),
  occurred_at timestamp NOT NULL, event_note text, UNIQUE(return_case_id,event_type)
);
CREATE INDEX IF NOT EXISTS ix_return_cases_order ON sim_returns.return_cases(order_id);
CREATE INDEX IF NOT EXISTS ix_return_cases_run ON sim_returns.return_cases(run_id);
CREATE OR REPLACE FUNCTION sim_returns.validate_return_event() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE case_decision text;
BEGIN
  SELECT decision INTO case_decision FROM sim_returns.return_cases WHERE return_case_id=NEW.return_case_id;
  IF case_decision='REJECTED' AND NEW.event_type NOT IN ('REQUESTED','REJECTED') THEN
    RAISE EXCEPTION 'Rejected return may not have event %', NEW.event_type;
  END IF;
  IF case_decision='APPROVED' AND NEW.event_type='REJECTED' THEN
    RAISE EXCEPTION 'Approved return may not be rejected';
  END IF;
  RETURN NEW;
END $$;
DROP TRIGGER IF EXISTS trg_validate_return_event ON sim_returns.return_events;
CREATE TRIGGER trg_validate_return_event BEFORE INSERT OR UPDATE ON sim_returns.return_events FOR EACH ROW EXECUTE FUNCTION sim_returns.validate_return_event();

CREATE OR REPLACE VIEW core.v_eligible_return_items AS
SELECT oi.order_id, oi.order_item_id, oi.seller_id, oi.product_id, oi.price, oi.freight_value,
       p.category_name_en, COALESCE(p.weight_g, 500) AS weight_g,
       c.state AS customer_state, s.state AS seller_state,
       ABS(COALESCE(c.zip_prefix,0)-COALESCE(s.zip_prefix,0))::numeric AS shipping_distance_proxy,
       EXTRACT(day FROM (o.delivered_at-o.estimated_delivery_at)) AS delivery_delay_days,
       COALESCE((SELECT MIN(r.review_score) FROM core.reviews r WHERE r.order_id=o.order_id),3) AS review_score,
       o.delivered_at
FROM core.order_items oi JOIN core.orders o ON o.order_id=oi.order_id
JOIN core.customers c ON c.customer_id=o.customer_id JOIN core.sellers s ON s.seller_id=oi.seller_id
LEFT JOIN core.products p ON p.product_id=oi.product_id
WHERE o.order_status='delivered' AND o.delivered_at IS NOT NULL;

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
FROM sim_returns.return_cases rc;
CREATE OR REPLACE VIEW sim_returns.v_risk_summary AS
SELECT e.seller_id, e.category_name_en, e.customer_state AS region, COUNT(*) FILTER (WHERE r.decision='APPROVED') AS returned_items,
       SUM(r.refund_amount+r.return_shipping_cost+r.inspection_cost+r.repair_cost-r.recovery_value) FILTER (WHERE r.decision='APPROVED') AS net_return_loss
FROM sim_returns.return_cases r JOIN core.v_eligible_return_items e USING(order_id,order_item_id)
GROUP BY e.seller_id,e.category_name_en,e.customer_state;
