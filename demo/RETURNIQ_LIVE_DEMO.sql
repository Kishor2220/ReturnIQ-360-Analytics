-- ReturnIQ-360 | PostgreSQL 17 | DBeaver | Read-only demonstration
-- Olist or synthetic sample sales, simulated returns. All money is in Brazilian reais (BRL).
-- Put the cursor inside one SELECT and press Ctrl+Enter. Run A before and after Flask.

-- A. DATABASE OVERVIEW AND TOTAL SIMULATED CASES
-- Capture the run ID and totals. The historical item count should stay fixed.
SELECT current_database() AS database_name,
       (SELECT count(*) FROM reporting.vw_order_item_fact) AS historical_items,
       (SELECT count(*) FROM sim_returns.simulation_runs) AS total_runs,
       (SELECT run_id FROM sim_returns.simulation_runs
        ORDER BY created_at DESC, run_id DESC LIMIT 1) AS latest_run_id,
       (SELECT count(*) FROM reporting.vw_return_case_fact) AS simulated_cases,
       (SELECT count(*) FROM sim_returns.return_cases WHERE archived_repeat) AS excluded_repeats,
       (SELECT count(*) FROM sim_returns.return_events JOIN sim_returns.v_active_cases USING(return_case_id)) AS lifecycle_events,
       f.total_refunds AS refunds_brl,
       f.net_return_loss AS net_loss_brl
FROM reporting.vw_return_financial_summary AS f;

-- B. LATEST SIMULATION RUN AND NEWLY INSERTED ROWS
-- One row per new case. Compare the requested batch size with the actual row count.
-- Run creation time is the demo clock. Request and refund dates follow historical orders.
SELECT r.run_id,
       c.return_case_id AS case_id,
       c.decision,
       c.reason_code,
       i.category_name_en AS category,
       c.refund_amount AS refund_brl,
       r.requested_events AS requested_cases,
       count(*) OVER () AS actual_cases,
       r.created_at AS run_created_at,
       c.order_id,
       c.order_item_id
FROM (SELECT run_id, requested_events, created_at
      FROM sim_returns.simulation_runs
      ORDER BY created_at DESC, run_id DESC LIMIT 1) AS r
JOIN reporting.vw_return_case_fact AS c ON c.run_id = r.run_id
LEFT JOIN reporting.vw_order_item_fact AS i
       ON i.order_id = c.order_id AND i.order_item_id = c.order_item_id
ORDER BY c.return_case_id;

-- C. APPROVED AND REJECTED DECISIONS
-- Compare the latest batch with all simulated cases, including that batch.
SELECT r.run_id AS latest_run_id,
       s.scope,
       count(*) AS cases,
       count(*) FILTER (WHERE c.decision = 'APPROVED') AS approved,
       count(*) FILTER (WHERE c.decision = 'REJECTED') AS rejected,
       round(100.0 * count(*) FILTER (WHERE c.decision = 'APPROVED')
             / count(*), 2) AS approval_pct,
       count(c.refund_at) AS refunded_cases
FROM reporting.vw_return_case_fact AS c
CROSS JOIN (SELECT run_id FROM sim_returns.simulation_runs
            ORDER BY created_at DESC, run_id DESC LIMIT 1) AS r
CROSS JOIN (VALUES (1, 'Latest run'), (2, 'All runs')) AS s(pos, scope)
WHERE s.pos = 2 OR c.run_id = r.run_id
GROUP BY r.run_id, s.pos, s.scope
ORDER BY s.pos;

-- D. REFUNDS, RETURN COSTS AND FINANCIAL SUMMARY
-- Read down each column: earlier runs + latest run = current reporting total.
-- The final column should be zero. Recovery reduces the loss.
SELECT batch.run_id AS latest_run_id,
       s.scope,
       s.refunds AS refunds_brl,
       s.loss AS net_loss_brl,
       s.shipping AS shipping_brl,
       s.inspection AS inspection_brl,
       s.repair AS repair_brl,
       s.recovery AS recovery_brl,
       s.loss - (s.refunds + s.shipping + s.inspection + s.repair - s.recovery)
           AS difference_brl
FROM reporting.vw_return_financial_summary AS f
CROSS JOIN (
    SELECT v.run_id, sum(v.refund_amount) AS refunds, sum(v.net_return_loss) AS loss,
           sum(v.return_shipping_cost) AS shipping, sum(v.inspection_cost) AS inspection,
           sum(v.repair_cost) AS repair, sum(v.recovery_value) AS recovery
    FROM reporting.vw_return_case_fact AS v
    WHERE v.run_id = (SELECT run_id FROM sim_returns.simulation_runs
                      ORDER BY created_at DESC, run_id DESC LIMIT 1)
    GROUP BY v.run_id
) AS batch
CROSS JOIN LATERAL (VALUES
    (1, 'Earlier runs', f.total_refunds - batch.refunds, f.net_return_loss - batch.loss,
     f.reverse_logistics_cost - batch.shipping, f.inspection_cost - batch.inspection,
     f.repair_cost - batch.repair, f.recovered_value - batch.recovery),
    (2, 'Latest run', batch.refunds, batch.loss, batch.shipping,
     batch.inspection, batch.repair, batch.recovery),
    (3, 'All runs', f.total_refunds, f.net_return_loss, f.reverse_logistics_cost,
     f.inspection_cost, f.repair_cost, f.recovered_value)
) AS s(pos, scope, refunds, loss, shipping, inspection, repair, recovery)
ORDER BY s.pos;

-- E. LIFECYCLE EVENTS AND RELATED RECORDS
-- Follow one case ID from B. Rejections end at the decision. Approvals continue to refund.
-- Event ID breaks ties when two steps share a timestamp.
SELECT c.run_id,
       c.return_case_id AS case_id,
       row_number() OVER (PARTITION BY c.return_case_id
                          ORDER BY e.occurred_at, e.return_event_id) AS step,
       e.event_type,
       e.occurred_at,
       c.decision,
       CASE WHEN e.event_type = 'DISPOSITIONED' THEN c.disposition END AS disposition,
       CASE WHEN e.event_type = 'REFUNDED' THEN c.refund_amount END AS refund_brl,
       e.return_event_id AS event_id
FROM reporting.vw_return_case_fact AS c
JOIN sim_returns.return_events AS e ON e.return_case_id = c.return_case_id
WHERE c.run_id = (SELECT run_id FROM sim_returns.simulation_runs
                  ORDER BY created_at DESC, run_id DESC LIMIT 1)
ORDER BY c.return_case_id, e.occurred_at, e.return_event_id;
