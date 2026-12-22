# Refund-duration native-query approval repair

## Diagnosis

The return-case partition contained an explicit Value.NativeQuery SELECT deriving refund_duration_hours. That places the source expression on Power BI's native-query approval path. Clicking Run approves a query but does not remove that native expression from the project. The exact reason Desktop repeated its approval was not observable here; its current in-memory query/cache and generated query variants were not inspected.

## Changes applied

- Added refund_duration_hours as the last column of reporting.vw_return_case_fact using CREATE OR REPLACE VIEW inside a transaction with lock and statement timeouts. Existing columns, their types/order, view identity, dependencies and grants are retained. No tables or records were changed.
- Expression: EXTRACT(EPOCH FROM (refund_at - request_at))/3600.0. Null refunds produce null duration, not zero. Partial hours are preserved.
- Added the idempotent migration returniq/sql/004_refund_duration_view.sql and synchronized the base view definition in 002_powerbi_views.sql.
- Replaced the return-case partition's Value.NativeQuery with standard Source{[Schema = "reporting", Item = "vw_return_case_fact"]}[Data] navigation.
- Checked all four partitions: standard PostgreSQL navigation, DirectQuery, no explicit native SQL. All measures, relationships, six report pages and model/query cultures are unchanged. The existing AVERAGE measure still filters approved cases.
- Updated read-only regression checks and the audit query to consume the view column directly.

No security settings were disabled. No simulation was generated or reset. No Git operations occurred.

## Backups and verification

Power BI backup: backups/powerbi-before-view-duration-20261212.zip (83 entries; ZIP integrity verified). Old view definition and grants: backups/return-case-view-before-duration-20261212.sql. These files are recovery references; do not blindly restore the old view after deploying a model that needs the added column.

9/9 read-only regression tests passed. They cover all 330 row-level duration calculations, null handling, aggregate duration, financial totals, baseline counts, integrity, staging/core equivalence, report bindings/bounds and all four partition contracts.

Average refund duration: 234.5247148288973384 hours (234.52 displayed). It matches both the old expression and PostgreSQL's original financial-summary interval. The direct view SELECT also succeeds under returniq_bi permissions. Item count remains 112,650; return cases remain 330. Net loss remains R$144,692.61.

Only the return-case table's partition line differs within the backed-up Power BI project. All other report/model files match byte-for-byte, including measures, relationship and culture files.

Before/after fingerprints match across all 29 raw, staging, core and simulation tables. Reporting grants are unchanged. Evidence is retained in backups/duration-before.json and backups/duration-after.json. The source ZIP is refreshed with this migration and guide; its historical filename is retained. Older database dumps need migration 004 after restoration.

## Required Desktop check

1. Cancel the old approval dialog. Close the currently open project without saving its stale in-memory definition over the repaired files. If you have unrelated unsaved report edits, save a separate copy first.
2. Reopen this folder's ReturnIQ-360.pbip, not an old PBIX, extracted ZIP or backup copy.
3. Refresh and open Return Lifecycle. Confirm 234.52 hours. Navigate away and back, refresh again, then close/reopen once to confirm approval prompts do not recur.
4. If a native-query dialog still appears, cancel it and inspect Transform Data / Advanced Editor. The return-case source must contain standard navigation, with no Value.NativeQuery or connector Query option. Confirm which file you opened rather than changing global security settings.
5. Inspect all six pages and confirm filters and scenario selection continue working. Desktop rendering and interactive refresh were not executed in this environment.
