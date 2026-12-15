-- ReturnIQ-360 presentation queries
-- Database: returniq_demo on PostgreSQL port 55432
-- All queries in this file are read-only. Run one numbered section at a time.

-- 1. Historical dataset counts
-- Explain: Olist history is retained separately from simulated return records.
SELECT 'customers' AS entity, count(*) AS row_count FROM core.customers
UNION ALL SELECT 'orders', count(*) FROM core.orders
UNION ALL SELECT 'order_items', count(*) FROM core.order_items
UNION ALL SELECT 'products', count(*) FROM core.products
UNION ALL SELECT 'sellers', count(*) FROM core.sellers
ORDER BY entity;

-- 2. Historical order status aggregation
-- Explain: This is the operational distribution of the imported historical orders.
SELECT
    order_status,
    count(*) AS order_count,
    round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS percent_of_orders
FROM core.orders
GROUP BY order_status
ORDER BY order_count DESC, order_status;

-- 3. Requested, approved, and rejected simulated returns
-- Explain: A return request is simulated; approval and rejection are separate outcomes.
SELECT
    decision,
    count(*) AS return_cases,
    round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS percent_of_requests
FROM sim_returns.return_cases
GROUP BY decision
ORDER BY decision;

-- 4. Historical order items joined to simulated return cases
-- Explain: Each simulated case remains traceable to a real historical Olist item.
SELECT
    r.return_case_id,
    r.run_id,
    r.decision,
    r.reason_code,
    r.request_at,
    i.order_id,
    i.order_item_id,
    i.product_id,
    i.seller_id,
    i.price,
    i.freight_value
FROM sim_returns.return_cases AS r
JOIN core.order_items AS i
  ON i.order_id = r.order_id
 AND i.order_item_id = r.order_item_id
ORDER BY r.return_case_id DESC
LIMIT 50;

-- 5. Lifecycle events for the latest simulation batch
-- Explain: Approved cases have additional logistics, inspection, disposition, and refund events.
WITH latest_run AS (
    SELECT max(run_id) AS run_id
    FROM sim_returns.simulation_runs
)
SELECT
    r.run_id,
    r.return_case_id,
    r.decision,
    e.event_type,
    e.occurred_at,
    e.event_note
FROM latest_run AS lr
JOIN sim_returns.return_cases AS r ON r.run_id = lr.run_id
JOIN sim_returns.return_events AS e ON e.return_case_id = r.return_case_id
ORDER BY r.return_case_id, e.occurred_at, e.return_event_id;

-- 6. Recalculate approved-return financial loss from base columns
-- Explain: Refund, reverse shipping, inspection, repair, and recovery reconcile to net loss.
SELECT
    round(sum(refund_amount) FILTER (WHERE decision = 'APPROVED'), 2) AS total_refunds,
    round(sum(return_shipping_cost) FILTER (WHERE decision = 'APPROVED'), 2) AS reverse_shipping_cost,
    round(sum(inspection_cost) FILTER (WHERE decision = 'APPROVED'), 2) AS inspection_cost,
    round(sum(repair_cost) FILTER (WHERE decision = 'APPROVED'), 2) AS repair_cost,
    round(sum(recovery_value) FILTER (WHERE decision = 'APPROVED'), 2) AS recovered_value,
    round(sum(refund_amount + return_shipping_cost + inspection_cost + repair_cost - recovery_value)
          FILTER (WHERE decision = 'APPROVED'), 2) AS recalculated_net_return_loss
FROM sim_returns.return_cases;

-- 7. Financial summary and reporting-view inventory
-- Explain: Power BI reads these reporting views rather than changing operational tables.
WITH reporting_views AS (
    SELECT string_agg(table_name, ', ' ORDER BY table_name) AS available_views
    FROM information_schema.views
    WHERE table_schema = 'reporting'
)
SELECT
    f.total_revenue,
    f.delivered_orders,
    f.returned_orders,
    f.returned_items,
    f.return_rate_per_delivered_item,
    f.total_refunds,
    f.net_return_loss,
    f.average_refund_duration,
    v.available_views
FROM reporting.vw_return_financial_summary AS f
CROSS JOIN reporting_views AS v;

-- 8. Trigger definition and lifecycle validation function
-- Explain: The trigger enforces allowed event sequences before event data is written.
SELECT
    'trigger' AS object_type,
    tgname AS object_name,
    pg_get_triggerdef(oid) AS definition
FROM pg_trigger
WHERE NOT tgisinternal
  AND tgrelid = 'sim_returns.return_events'::regclass
UNION ALL
SELECT
    'function' AS object_type,
    proname AS object_name,
    pg_get_functiondef(oid) AS definition
FROM pg_proc
WHERE oid = 'sim_returns.validate_return_event()'::regprocedure;

-- 9. Constraints on historical and simulated-return tables
-- Explain: Primary, foreign-key, unique, and check constraints protect data integrity.
SELECT
    conrelid::regclass AS table_name,
    conname AS constraint_name,
    CASE contype
        WHEN 'p' THEN 'PRIMARY KEY'
        WHEN 'f' THEN 'FOREIGN KEY'
        WHEN 'u' THEN 'UNIQUE'
        WHEN 'c' THEN 'CHECK'
        ELSE contype::text
    END AS constraint_type,
    pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE connamespace IN ('core'::regnamespace, 'sim_returns'::regnamespace)
ORDER BY conrelid::regclass::text, constraint_type, conname;

-- 10. Indexes supporting historical-item and simulated-return access
-- Explain: Indexes support joins, unique keys, and common return-case lookups.
SELECT
    schemaname,
    tablename,
    indexname,
    indexdef
FROM pg_indexes
WHERE schemaname IN ('core', 'sim_returns')
ORDER BY schemaname, tablename, indexname;

-- 11. Query plan with actual execution statistics and buffer use
-- Explain: EXPLAIN ANALYZE executes this SELECT but does not modify data; BUFFERS shows I/O.
EXPLAIN (ANALYZE, BUFFERS)
SELECT
    r.decision,
    r.reason_code,
    count(*) AS return_cases,
    round(sum(r.refund_amount + r.return_shipping_cost + r.inspection_cost + r.repair_cost - r.recovery_value), 2) AS net_return_loss
FROM sim_returns.return_cases AS r
JOIN core.order_items AS i
  ON i.order_id = r.order_id
 AND i.order_item_id = r.order_item_id
WHERE r.decision = 'APPROVED'
GROUP BY r.decision, r.reason_code
ORDER BY net_return_loss DESC;

-- 12. Latest simulation batch details
-- Explain: This identifies the newest deterministic simulation run without assuming any run ID.
WITH latest_run AS (
    SELECT run_id, seed, requested_events, created_at, note
    FROM sim_returns.simulation_runs
    ORDER BY run_id DESC
    LIMIT 1
)
SELECT
    lr.run_id,
    lr.seed,
    lr.requested_events,
    lr.created_at,
    lr.note,
    (SELECT count(*) FROM sim_returns.return_cases r WHERE r.run_id = lr.run_id) AS generated_cases,
    (SELECT count(*) FROM sim_returns.return_cases r WHERE r.run_id = lr.run_id AND r.decision = 'APPROVED') AS approved_cases,
    (SELECT count(*) FROM sim_returns.return_cases r WHERE r.run_id = lr.run_id AND r.decision = 'REJECTED') AS rejected_cases,
    (SELECT count(*) FROM sim_returns.return_events e JOIN sim_returns.return_cases r USING (return_case_id) WHERE r.run_id = lr.run_id) AS lifecycle_events
FROM latest_run AS lr;

-- 13. Before-and-after metrics for the latest simulation batch
-- Explain: Compare the cumulative position before the newest batch, the batch itself, and the new cumulative total.
WITH latest_run AS (
    SELECT max(run_id) AS run_id
    FROM sim_returns.simulation_runs
), metrics AS (
    SELECT
        CASE
            WHEN r.run_id < lr.run_id THEN 'Before latest batch'
            WHEN r.run_id = lr.run_id THEN 'Latest batch'
            ELSE 'After latest batch'
        END AS period,
        CASE
            WHEN r.run_id < lr.run_id THEN 1
            WHEN r.run_id = lr.run_id THEN 2
            ELSE 3
        END AS sort_order,
        count(*) AS requested_cases,
        count(*) FILTER (WHERE r.decision = 'APPROVED') AS approved_cases,
        count(*) FILTER (WHERE r.decision = 'REJECTED') AS rejected_cases,
        round(sum(r.refund_amount + r.return_shipping_cost + r.inspection_cost + r.repair_cost - r.recovery_value)
              FILTER (WHERE r.decision = 'APPROVED'), 2) AS net_return_loss
    FROM sim_returns.return_cases AS r
    CROSS JOIN latest_run AS lr
    GROUP BY 1, 2
), cumulative_after AS (
    SELECT
        'After latest batch (cumulative)' AS period,
        4 AS sort_order,
        count(*) AS requested_cases,
        count(*) FILTER (WHERE decision = 'APPROVED') AS approved_cases,
        count(*) FILTER (WHERE decision = 'REJECTED') AS rejected_cases,
        round(sum(refund_amount + return_shipping_cost + inspection_cost + repair_cost - recovery_value)
              FILTER (WHERE decision = 'APPROVED'), 2) AS net_return_loss
    FROM sim_returns.return_cases
)
SELECT period, requested_cases, approved_cases, rejected_cases, net_return_loss
FROM (
    SELECT * FROM metrics
    UNION ALL
    SELECT * FROM cumulative_after
) AS all_metrics
ORDER BY sort_order;

-- 14. Historical order items reused across simulation batches
-- Explain: Reuse across batches is visible and expected for repeated deterministic simulations; within-batch duplicates are prevented by a unique constraint.
SELECT
    order_id,
    order_item_id,
    count(DISTINCT run_id) AS simulation_batches,
    array_agg(DISTINCT run_id ORDER BY run_id) AS run_ids,
    count(*) AS simulated_cases
FROM sim_returns.return_cases
GROUP BY order_id, order_item_id
HAVING count(DISTINCT run_id) > 1
ORDER BY simulation_batches DESC, simulated_cases DESC, order_id, order_item_id;
