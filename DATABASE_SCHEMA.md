# Database and financial definitions

## Schemas

- raw_olist: nine text-source tables, including the category translation.
- staging: eight typed commerce tables.
- core: customers, sellers, products, orders, order_items, payments, reviews and geolocation.
- sim_returns: cost_parameters, simulation_runs, return_cases and return_events.
- reporting: order-item fact, return-case fact, financial summary and reduction scenarios.

Order items use (order_id, order_item_id) as their primary key. Foreign keys join customers, orders, products and sellers. Return cases reference the item key and simulation run. UNIQUE(run_id, order_id, order_item_id) permits reuse across different runs but prevents duplicates in one run. Event uniqueness is per case and event type.

Checks constrain reasons, decisions, dispositions, nonnegative costs and review scores. trg_validate_return_event rejects events incompatible with approval/rejection. This is not a complete chronological state machine. Indexes support order status, item seller/product, review order, case order and run lookups.

## Definitions

Product revenue sums item price once per item, excluding freight and payments. The SQL summary total_revenue covers all items; the delivered product revenue measure filters delivered items.

Net return loss = approved refund + reverse shipping + inspection + repair − recovery.

Refund = product price + original freight. Reverse shipping = base cost + ZIP-prefix distance proxy × rate + weight_grams/1000 × 0.08. The distance proxy is not geographic kilometers. Recovery depends on RESTOCK, OPEN_BOX, REPAIR or DISCARD; repairs only incur the repair parameter for REPAIR.

Refund duration = elapsed seconds from request_at to refund_at / 3600, averaged over approved refunded cases. Current mean: 234.524714828897 hours. All current source durations are whole days, so this matches the former DAX hour-boundary result.

Current values: 263 approved, 67 rejected, 2,238 lifecycle events and 12 simulation runs. The 263 approvals represent 88 distinct historical orders, so return counts are scenario counts, not observed unique returns.

The restricted returniq_bi role has SELECT grants on four reporting views and no elevated role attributes. The validation exercised the native duration SELECT under SET LOCAL ROLE returniq_bi; a fresh Desktop password login is a separate manual check.

