# ReturnIQ-360 stabilization | 14 December 2026

**Verdict: suitable for a supervised demonstration of the current data. Clean-start acceptance is pending approval.** No primary run, case or event was removed or generated. Existing totals include repeated items and must be described as cumulative simulation results.

## Recovery evidence

- Working installation was outside Git. The sibling Git checkout was clean on main tracking origin/main. No publication was performed.
- Free space before backup was approximately 243 GB. The private sibling folder is `..\ReturnIQ-360-Backups\stabilization-20261214-223736`.
- original.zip was validated by comparing all 2,274 entries with SHA-256 hashes in manifest.json. The active PostgreSQL data directory was excluded. The original cluster and configuration stayed in place.
- demo.dump was produced by PostgreSQL 17 pg_dump in custom format. SHA-256 was `8ba0e1084ae7a3feaa755969107cf85421ad446776bb1498e9f156f7965db055`. The archive listing was checked. pg_restore completed with exit-on-error in returniq_verify_final1214 on port 55432. All 29 table counts and order-independent row hash sums matched the source. The restored verification database remains private on the local cluster. Test fixtures can advance its sequences even though their rows roll back.
- Post-change checks matched all 29 original table fingerprints. Source CSVs and report definitions matched their backup hashes. The order-item measure file was the only changed Power BI definition. See [rollback steps](DATABASE_GUIDE.md).

## Verified results

| Check | Result |
|---|---|
| Live PostgreSQL | 17.11 on 127.0.0.1 port 55432. Primary audit connections reported read-only. |
| History | 99,441 orders, 98,666 with items, 112,650 unique item keys, R$13,591,643.70 product revenue, 1,627 missing categories. All eight staging/core comparisons passed. |
| Returns | 15 runs, 360 cases, 284 approvals, 76 rejections, 88 distinct approved orders and 2,424 events. Mean refund time 232.65 hours. |
| Accuracy | No unexplained refund, shipping, inspection, repair or recovery mismatch against cost parameters. Rejected losses sum to zero. Zero missing approved timestamps, negative date ordering or duplicate keys within a run. |
| Finance | R$47,538.08 refunds + R$125,152.78 shipping + R$994.00 inspection + R$948.00 repair − R$22,132.33 recovery = R$152,500.53 net loss. Reconciliation R$0.00. |
| Aggregations | Month, category and state grouping returned 360 cases and the same net loss. Risk summary also agrees. Item eligibility and revised status-plus-date rule have zero unmatched keys. 110,079 unused eligible items remain. |
| Tests | Initially 7 of 9 live tests passed. Two fixed expectations from the 330-case snapshot failed. Counts now compare actual cases against requested batches and the reporting fact. Flask loss is independently calculated from case components. Rerun 9/9 passed. [Full isolated suite](STABILIZATION_TESTS.txt) passed 19/19 without skips. The deliberate database failure test logs an expected error and verifies a sanitized 503. |
| Integration | Flask test requests ran 10, 50 and 100 through one rollback-only test connection. All 160 keys were unused and distinct. Event sequences, refund arithmetic and reporting totals passed. A second session timed out on the writer lock as expected. No live simulation or successful destructive reset was tested. |
| Live Flask | Restarted the managed dashboard only. Existing PostgreSQL process stayed running. GET / and /api/metrics returned 200. Live totals matched and reset_enabled was false. Refresh any browser tab loaded before the restart. |
| Power BI | Six pages, 126 visual containers, 36 valid destinations, 39 measures, one item-key relationship, four standard DirectQuery partitions. Restricted role has SELECT on all four reporting views. Desktop reopened on Financial Intelligence with correct component cards and zero reconciliation. The current session could not reliably activate the other pages. The remaining layout and binding checks are static. |
| Limitations | No full new Desktop interaction matrix, successful reset, cold start, post-reset fresh batch, independent simultaneous commit stress test or new deployment. The [limitations](KNOWN_LIMITATIONS.md) explain legacy outcomes. |

## Corrections and approvals

The prior seeded selection repeatedly chose the same items. The simulator now serializes case writers, excludes used keys and rejects incomplete requests before inserting a run. A failed batch rolls back. It no longer assigns late delivery without positive delay. Flask preserves the route names, uses the engine directly, keeps the batch message visible, disables controls during requests and records sanitized logs. The direct CLI reset shortcut was removed. Reset is locked by default and requires explicit enablement and typed count confirmation. The Power BI denominator now excludes eight delivered rows with missing timestamps. No report page, relationship, culture, SQL definition or role was changed.

### Proposed deletion, awaiting explicit approval

[Exact ID listing](demo/RESET_REVIEW_20261214.csv) contains only simulation identifiers. Each row names one case and all its child events. Run IDs are 5, 22, 39, 40, 45, 46, 47, 48, 49, 50, 51, 52, 61, 62 and 63. Do not infer continuous IDs from ranges.

1. Reconfirm the backup and lock the three simulation tables in one transaction. Compare every ID and count to the listing. Abort and request fresh approval if any change is detected.
2. Remove exactly 15 sim_returns.simulation_runs rows. The existing foreign keys cascade to exactly 360 sim_returns.return_cases and 2,424 sim_returns.return_events rows. Total 2,799 rows. No sequence restart, schema removal or change to sim_returns.cost_parameters, raw_olist, staging or core.
3. Verify zero runs, cases and events, unchanged historical counts and unchanged cost parameters before committing. Roll back on a mismatch. Record zero-state evidence.
4. With approval for the additional write, run one new batch of 10 using seed 360 and verify uniqueness, amounts, events and Desktop refresh. That leaves ten cases. Stopping at zero is a separate option.

Keep all six pages. A label clarification on the item-bearing order count is optional and awaits approval. Only the two quarantined screenshots listed in [the inventory](STABILIZATION_INVENTORY.md) are proposed for permanent removal. No approval for reset implies approval for file deletion or page edits.
