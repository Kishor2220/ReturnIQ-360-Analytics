# Dependency inventory | 14 December 2026

Classification applies to this Windows demonstration. REQUIRED includes files needed to reproduce, test or operate the project. OPTIONAL covers independent utilities and reference material. GENERATED includes runtime state and protected backups. UNUSED means no active dependency was found. No classification authorizes deletion.

## Required components

| File or group | Dependency and purpose |
|---|---|
| returniq/__init__.py and returniq/scripts/__init__.py | Python package boundaries for imports |
| returniq/dashboard.py | Flask GET /, GET /api/metrics, POST /api/simulate/<events> and locked POST /api/reset. Imports the simulator directly. |
| returniq/scripts/simulate_returns.py | Rule engine, transaction control and guarded reset. Requires psycopg2, eligible view and simulation tables. |
| returniq/scripts/import_olist.py | Fresh-database loader using CSV COPY and SQL transformations. Exclude from normal startup. |
| returniq/tests/test_readonly.py | Counts, financial arithmetic, refund hours, stage comparison, scenarios, PBIR and Flask GET checks |
| returniq/tests/test_database.py | Rollback-only fixtures, event constraints, arithmetic and deterministic scoring |
| returniq/tests/test_stabilization.py | Batch sizes, selection, concurrency lock, lifecycle, API errors and reset guards |
| requirements.txt | Flask and psycopg2-binary. Other simulator modules are Python standard library. |
| returniq/sql/001_olist_returns.sql | Raw, staging, core, simulation schemas, cost parameters, keys, trigger and views |
| returniq/sql/002_powerbi_views.sql | Four reporting views, including scenario rates |
| returniq/sql/003_powerbi_role.sql | Restricted login setup for a new installation. Do not reapply to the live database. |
| returniq/sql/004_refund_duration_view.sql | Additive compatibility migration for older databases |
| ReturnIQ-360.pbip, ReturnIQ-360.Report and ReturnIQ-360.SemanticModel | Relative PBIP links, definition.pbir, report metadata, base theme resource, six pages, 126 visuals, definition.pbism, diagram, model, four table definitions, 39 measures, relationship and culture. Keep directories together including .platform files. |
| data/raw | Original Olist orders, order items, payments, reviews, customers, sellers, products, geolocation and English category translation CSVs plus source notes. Private, preserved. |
| data/postgresql | Live PostgreSQL 17 cluster including configuration, database files and WAL. Never move or copy active data files for recovery. |
| setup.ps1, start.ps1, stop.ps1 | Existing installation dependencies, cluster management, Flask launch and PID-checked shutdown |
| README, ARCHITECTURE, SIMULATOR_LOGIC, DATABASE_GUIDE, POWERBI_GUIDE, DEMO_GUIDE, VIVA_QUESTIONS and KNOWN_LIMITATIONS Markdown files | Current documentation. Prefer these over old acceptance snapshots. |
| .gitignore | Local publication exclusions. The working installation is separate from the Git checkout. |

## Optional references and tools

- returniq/scripts/audit_report.py reads PBIR definitions. returniq/scripts/validate_readonly.py captures database, CSV, Flask and report evidence. returniq/scripts/package_final.py is an earlier packaging utility with a dated output and fixed file list. Do not run it for this release.
- demo/RETURNIQ_LIVE_DEMO.sql and demo/DEMO_SQL_GUIDE.md are the DBeaver walkthrough. DEMO_QUERIES.sql and returniq/sql/proof_queries.sql are earlier SQL references.
- run_demo.ps1 writes ten cases and requires explicit intent. watch_sql.ps1 and disable_demo_sql_logging.ps1 support the existing logging workflow. The latter changes server configuration.
- returniq/README.md and returniq/powerbi/ contain setup references, the PBIDS connection template, example DAX and relationships and an older theme. The actual PBIP model is authoritative. The report's own base theme file remains required even though its name refers to a prior design.
- DATABASE_SCHEMA.md, WINDOWS_SETUP.md, PROJECT_FILE_INVENTORY.md, DEMONSTRATION_GUIDE.md, VIVA_AND_INTERVIEW.md, LEARNING_PROGRESS.md, Executive-Overview-changes.md and NATIVE_QUERY_FIX.md provide older explanations. BACKEND_AUDIT_REPORT.md, FINAL_VALIDATION_REPORT.md and POWERBI_VALIDATION_REPORT.md contain historical results. Their older numerical baselines and reset commands do not supersede the current guides.

## Generated and protected

- .venv, __pycache__, .returniq-dashboard.json, logs, data/postgresql-startup.log and Power BI .pbi folders are local runtime state. The working environment and dashboard PID state are required while running.
- backups, powerbi-backups, dist, QA-20261213, screenshots and Executive-Overview-Desktop.png contain recovery material, dated packages and evidence. Retain them privately. app logs and backup archives must never be published.
- STABILIZATION_TESTS.txt and demo/RESET_REVIEW_20261214.csv contain test results and simulation-only IDs. The CSV is evidence for this specific review and will become stale after a write.

## Unused files and structure proposal

Two temporary captures, QA-20261213/selector.png and QA-20261213/reopened.png, were unreferenced in the project and verified against the backup. They now reside under quarantine-20261214 with their original names. To reverse this, move each back into QA-20261213. These two are the only permanent removal candidates. Nothing was permanently deleted.

Keep returniq/scripts, returniq/sql, returniq/tests, demo, data and the three top-level Power BI artifacts at their current paths. Keep the startup scripts and current guides in the root. After the demonstration, consider grouping old audits in docs/history and generated evidence in a private evidence directory. Update the legacy packager, linked paths and guides before any such move. No broader restructure was applied.
