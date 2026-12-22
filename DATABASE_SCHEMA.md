# Database and financial definitions

## Schemas

- raw_olist: nine text-source tables, including the category translation.
- staging: eight typed commerce tables.
- core: customers, sellers, products, orders, order_items, payments, reviews and geolocation.
- sim_returns: cost_parameters, simulation_runs, return_cases and return_events.
- reporting: order-item fact, return-case fact, financial summary and reduction scenarios.

Order items use (order_id, order_item_id) as their primary key. Foreign keys join customers, orders, products and sellers. Return cases reference the item key and simulation run. A partial unique index on (order_id, order_item_id) prevents active reuse across all runs. Archived repeats are excluded from active totals. Event uniqueness is per case and event type.

Checks constrain reasons, decisions, dispositions, nonnegative costs and review scores. trg_validate_return_event rejects events incompatible with approval/rejection. This is not a complete chronological state machine. Indexes support order status, item seller/product, review order, case order and run lookups.

## Definitions

Product revenue sums item price once per item, excluding freight and payments. The SQL summary total_revenue covers all items; the delivered product revenue measure filters delivered items.

Net return loss = approved refund + reverse shipping + inspection + repair − recovery.

Refund = product price + original freight. Reverse shipping = base cost + ZIP-prefix distance proxy × rate + weight_grams/1000 × 0.08. The distance proxy is not geographic kilometers. Recovery depends on RESTOCK, OPEN_BOX, REPAIR or DISCARD; repairs only incur the repair parameter for REPAIR.

Refund duration = elapsed seconds from request_at to refund_at / 3600, averaged over approved refunded cases.

The restricted returniq_bi account reads the four reporting views. Check current counts with [the live queries](demo/RETURNIQ_LIVE_DEMO.sql).
