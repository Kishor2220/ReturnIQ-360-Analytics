# Final validation report — 12 December 2026

## Targeted cleanup and manual Desktop confirmation — 13 December 2026

The user manually verified that all six pages render, refund duration displays 234.52 hours, DirectQuery is preserved, no repeated native-query approval popup was observed, and What-if works at 0% and 20% including chart interactions. These are user-observed Desktop results, not automated visual verification. They supersede the earlier pending-status statements below for those checks.

Targeted read-only PostgreSQL checks found Approved Cases Missing Refund = 0, Rejected Cases With Refund = 0, and an exact financial reconciliation difference of 0.00. The two violation measures now use COALESCE(..., 0). The reconciliation measure rounds the difference to currency precision (two decimals) and uses a three-section numeric BRL format without the unsupported [Red] token. This removes the literal token and prevents sub-cent floating-point residue from appearing as negative zero; material cent-level discrepancies remain visible.

The shared Carbon and Orange theme was repaired to remove misplaced card styling and now applies consistent panel/title colors, readable chart axis/legend labels, dark slicers and contrasting table headers/alternating rows. Existing page backgrounds were verified as #151515 on all six pages. No page layout or interaction changed.

SQL scenario acceptance values (baseline R$144,692.61):

| Reduction | Estimated savings | Remaining loss |
| --- | ---: | ---: |
| 0% | R$0.00 | R$144,692.61 |
| 10% | R$14,469.26 | R$130,223.35 |
| 20% | R$28,938.52 | R$115,754.09 |
| 30% | R$43,407.78 | R$101,284.83 |

Backup before editing: backups/before-targeted-cleanup-20261213.zip. Only the three targeted measures, shared theme and validation documentation were edited. Database writes, simulations and Git operations were not performed.

Targeted regression results: 4/4 passed (financial reconciliation, What-if scenarios, report bindings/canvas bounds and standard DirectQuery navigation). Backup ZIP integrity and theme JSON structure passed. Comparison with the backup confirms only the intended measure file, theme file and three validation documents changed; all page definitions, relationships and culture files are unchanged. The regenerated source ZIP retains the existing filename dist/ReturnIQ-360-Final-20261212.zip, with a new package manifest and SHA-256 checksum.

Remaining manual verification after this cleanup: reopen the latest PBIP without saving an older in-memory model over it; confirm both violation cards display 0 and reconciliation displays R$0.00; inspect theme readability on all six pages; check 10% and 30% slicer/chart interactions against the table above. The earlier 0%/20% interaction verification predates these formatting changes.

Subsequent native-query approval repair: see NATIVE_QUERY_FIX.md. Refund duration now lives in the reporting view and every partition uses standard connector navigation. This supersedes references below to the earlier native SELECT implementation. The updated read-only suite passes 9/9 tests.

## Removal

Removed presentation/ (16 files including its tests/cache), start_presentation.ps1, stop_presentation.ps1 and ReturnIQ-360-Presentation_20261212.zip. No shared dependencies were removed; presentation reused Flask and psycopg2. A final socket check found the presentation process still listening because the sandbox listener inventory was incomplete. Outside-sandbox inspection confirmed PID 17428 ran presentation/server.py; only that verified process was stopped. Port 8082 is now closed and Flask 8081 still responds. Historical datasets, PostgreSQL runtime, report project and all recovery backups were retained. Deleted presentation artifacts are not in the final package.

## Original project

PostgreSQL on 55432 accepted read-only checks. Flask on 8081 returned HTTP 200 for / and /api/metrics. Python-to-PostgreSQL integration and Flask test-client checks pass. Simulation/import source inspected without running either against live records.

Baseline: 99,441 orders; 112,650 items; 330 return cases, 263 approved and 67 rejected; 2,238 events. Nine CSV record counts agree with raw data; eight typed staging/core tables match through bidirectional EXCEPT ALL tests.

Refunds R$44,281.79; shipping R$118,866.22; inspection R$920.50; repair R$876.00; recovery R$20,251.90; net loss R$144,692.61. Reconciliation difference zero. Average refund duration 234.524714828897 hours.

Integrity: zero duplicate item keys, orphan returns, incompatible events, approved cases missing a refund timestamp or rejected cases carrying refunds. Missing category count is 1,627. Catalog evidence records constraints, indexes and lifecycle trigger definitions.

## Fixes

- Repaired four invalid JSON visual definitions on Return Risk Analysis.
- Lifecycle source SELECT derives elapsed hours; DAX uses AVERAGE with approved-case filtering.
- What-if now binds a numeric percentage column, requests single selection, adds selected rate/savings/remaining cards and compares baseline/savings/remaining by category.
- Data Quality now binds actual missing-category, duplicate-key, financial reconciliation and refund consistency measures.
- Added financial component cards and lifecycle refund/recovery cards. Set titles and page backgrounds, repaired theme card styling, preserved culture and DirectQuery.
- Original dashboard reads now explicitly use read-only transactions.
- Startup checks failures and port occupancy. Shutdown targets only the tracked process with matching start time and command.
- Fixture tests refuse the live database.

## Tests and recovery

8/8 read-only acceptance tests pass. 4/4 existing tests pass on a full isolated restore. pg_restore completed with --exit-on-error. Restored counts and net loss match the source.

Source backup: backups/original-pre-finalization-20261212.zip.
Database backup: backups/returniq_finalization_20261212.dump.
Aggregate evidence: backups/finalization-baseline.json and backups/finalization-after.json.
Before/after row counts and order-independent row hashes match across all 29 raw, staging, core and simulation tables. No business record changed. The temporary restored verification database was removed after its tests; its source dump remains recoverable.
Existing external recovery backups were preserved.

## Power BI status

All six page definitions inspected. JSON parsing, field binding and bounds checks pass. Four partitions retain DirectQuery. The duration SQL executed successfully with returniq_bi permissions. This is SQL/metadata validation, not Desktop validation. The previously reported folding error is addressed in source but cannot be declared resolved in Desktop until manually refreshed.

Scenarios validated in PostgreSQL: 0% savings 0.00 / remaining 144692.61; 10% 14469.26 / 130223.35; 20% 28938.52 / 115754.09; 30% 43407.78 / 101284.83 (BRL).

The implementation follows Microsoft's documented native query folding pattern:
https://learn.microsoft.com/en-us/power-query/native-query-folding
https://learn.microsoft.com/en-us/power-query/connectors/postgresql

## Manual sign-off

See DEMONSTRATION_GUIDE.md and KNOWN_LIMITATIONS.md. Check all six rendered pages, native query approval/folding, percentage dropdown interaction, chart labels and BRL values. Model culture en-US and sourceQueryCulture en-IN were retained.

## Distribution

dist/ReturnIQ-360-Final-20261212.zip contains source, tests, Windows scripts, current documentation, report definitions and a SHA-256 manifest. The packaging tool verifies archive integrity and every manifest hash. A companion .sha256 file identifies the archive. Historical data, database runtimes, recovery backups, credentials, virtual environments and local Power BI caches are excluded. Original recovery artifacts remain on this machine.

