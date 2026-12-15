# ReturnIQ-360 backend audit

Audit date: 2026-12-09. Scope was read-only against `returniq_demo` on
`localhost:55432`; PostgreSQL port 5432 was not accessed or changed.

## Executive finding

ReturnIQ has a verified historical Olist load, a transactional deterministic
return simulator, lifecycle-event storage, and DirectQuery reporting views. It
does **not** currently have a ReturnIQ live-order generator, incremental ETL,
CDC/replication, operation audit log, or analytical warehouse. The unrelated
`public` ecommerce demo and its materialized-view refresh loop are a fallback
showcase, not an incremental ReturnIQ pipeline.

## Component status

| Component | Status | Evidence / objects |
|---|---|---|
| Raw → staging → core Olist load | Implemented, partially verified | `returniq/scripts/import_olist.py`; `raw_olist`, `staging`, `core`. Uses `COPY`, staging truncation, and `ON CONFLICT` into core. Re-running raw load is destructive to raw/staging, but core load is idempotent. |
| Historical normalized core | Implemented and verified | `core.customers`, `orders`, `order_items`, `payments`, `reviews`, `products`, `sellers`; PK/FK constraints verified from catalog. |
| Return simulator | Implemented and verified | `returniq/scripts/simulate_returns.py`; two simulation runs, 20 return cases, 124 lifecycle events observed. Single connection context makes each run transactional. |
| Return lifecycle guard | Implemented and verified | `sim_returns.return_events`, unique `(return_case_id,event_type)`, `trg_validate_return_event`; rejects impossible rejected-case events. |
| Financial model | Implemented and verified | `sim_returns.v_financial_summary`; approved-case loss is refund + shipping + inspection + repair - recovery. |
| Power BI reporting contract | Implemented and verified | `reporting.vw_order_item_fact`, `vw_return_case_fact`, `vw_return_financial_summary`, and scenarios view; DirectQuery partitions exist in PBIP. |
| BI read-only boundary | Implemented and verified | role `returniq_bi` has reporting-view access; prior test confirmed it cannot read `core`. |
| Live order generator connected to returns | Missing | `demo/generator/scenarios/ecommerce.py` writes unrelated `public.orders`; it does not write `core.orders` or trigger ReturnIQ simulation. |
| Operation audit / monitor | Missing | No ReturnIQ audit schema/table or application execution logger. Flask dashboard only invokes simulation and reads a summary. |
| Incremental warehouse / ETL | Missing | No warehouse schema, watermarks, pipeline-run table, or ReturnIQ incremental transform. |
| CDC / replication / change tracking | Missing | Catalog has no publications, replication slots, or non-PL/pgSQL extension. `pg_trickle` repository assets are not installed in this database. |
| Materialized-view refresh | Partially implemented, unrelated | `local_fallback/refresh_loop.py` runs repeated full `REFRESH MATERIALIZED VIEW` against `public` demo views. It is not incremental replication and does not feed ReturnIQ views. |

## Data model and integrity

Verified primary keys include Olist order IDs, composite Olist order-item and
payment keys, simulation-run IDs, return-case IDs, and return-event IDs. Core
order items have FKs to orders, products, and sellers. Return cases reference
both simulation runs and valid core order items. Checks constrain decision,
reason, disposition, and nonnegative financial fields.

Useful indexes include `core.order_items(product_id/seller_id)`,
`core.orders(order_status)`, `core.reviews(order_id)`, and return-case indexes
on `order_id` and `run_id`. The simulator's uniqueness is per
`(run_id,order_id,order_item_id)`, so the same item can appear in different
simulation runs; report interpretation must account for this.

`core.v_eligible_return_items` correctly derives a delivered-item population,
shipping-distance proxy, delivery delay, and minimum review score. It is the
source the simulator uses. `sim_returns.v_financial_summary` uses delivered
items as the return-rate denominator and filters financial values to approved
cases.

## Actual write paths

- `import_olist.py`: truncates raw/staging tables, loads CSVs via `COPY`,
  transforms to staging, then upserts core in one transaction.
- `simulate_returns.py`: inserts a simulation run, cases, then events under one
  connection transaction. `--reset` truncates only simulation tables.
- `returniq/dashboard.py`: invokes the simulator as a subprocess; it has no
  operation-level logging.
- `demo/generator/scenarios/ecommerce.py`: inserts/updates only unrelated
  `public` demo tables.

## Recommended minimal reliable architecture

1. Add `ops.event_log` as append-only source events with UUID event ID, event
   type, occurred/recorded timestamps, source, entity key, JSON payload,
   idempotency key, and checksum. Unique `(source,idempotency_key)` prevents
   duplicate ingestion.
2. Add `ops.operation_audit` written in the same application transaction:
   operation ID, event ID, statement template (never credentials), row count,
   start/end timestamps, duration, transaction status, error, and source/target
   counts.
3. Put live ReturnIQ orders in a dedicated `ops` schema and write an event in
   the same transaction. Do not use the unrelated `public` demo generator.
4. Add `analytics` facts/dimensions plus `etl.pipeline_runs` and a high-water
   mark based on immutable event ID/recorded timestamp. Process events in ID
   order, upsert facts by natural event keys, and advance the watermark only on
   commit.
5. Use a transactional outbox/event log before introducing CDC. PostgreSQL
   logical decoding/publication is a later option only after retention,
   consumer acknowledgement, and replay are designed.
6. Build the Backend Operations Monitor from `ops.operation_audit` and
   `etl.pipeline_runs`: operation, source/target, affected rows, timestamps,
   duration, status, and sanitized errors. Power BI DirectQuery then sees
   committed reporting/analytics changes after a visual refresh; this is not
   streaming.

## Prioritized roadmap

1. **P0:** Implement `ops.event_log`, `ops.operation_audit`, and
   `etl.pipeline_runs`; wrap simulator/live-order writes with an audit helper.
2. **P0:** Create a ReturnIQ-specific live-order generator targeting `ops` and
   link valid delivered items to the simulator only through explicit events.
3. **P1:** Add idempotent incremental analytics loader with watermark and fact
   uniqueness tests.
4. **P1:** Expose read-only monitor views to Power BI/Flask and measure source
   to report latency.
5. **P2:** Evaluate logical replication/pg_trickle only if a durable CDC
   requirement exceeds the transactional-outbox design.

## Important limits

This audit did not execute writes, resets, refreshes, or simulation. PostgreSQL
statistics reported stale zero estimates for several loaded core tables, so row
counts in this report rely on earlier verified reporting queries rather than
`pg_stat_user_tables` estimates.
