# PostgreSQL guide

The portable application uses PostgreSQL 17 on 127.0.0.1 port 55432, database returniq_demo, with a project-owned cluster under data/postgresql. Power BI uses localhost:55432. Port 5432 is unrelated. Use `.\start.ps1` on Windows or `bash start.sh` on Linux/Codespaces to install prerequisites, create private SCRAM credentials, restore the private dump on first run, verify the baseline and launch the dashboard. Credentials are stored in ignored `data/.returniq-credentials.json`.

| Schema | Purpose |
|---|---|
| raw_olist | Source fields from nine CSVs |
| staging | Typed and translated records |
| core | Historical orders, items, customers, products, sellers, payments, reviews and geography |
| sim_returns | Cost assumptions, runs, cases, events, financial summary and risk summary |
| reporting | Four DirectQuery views |

The importer uses the names in returniq/scripts/import_olist.py. The portable release restores its included private database dump; a source checkout requires an authorized private copy at backups/returniq_finalization_20261212.dump or a RETURNIQ_BACKUP_PATH value. Never run the importer during ordinary startup or demonstration.

The setup order on an empty, separate instance is schema 001, historical import, reporting views 002, and restricted role 003. Script 001 seeds cost assumptions only. Migration 004 is for older return-case views missing refund_duration_hours. Role script 003 targets returniq_demo and changes shared role settings. Do not use it as a test fixture.

## Counts and money

Core contains 99,441 orders. Only 98,666 order IDs have items in the reporting fact. The executive order count uses that fact. There are 112,650 item keys. A delivered status and a recorded delivery timestamp identify 110,189 eligible items. Divide approved cases by this denominator for item return rate. Divide approvals by all requests for approval rate.

Use reporting.vw_order_item_fact for price, geography and purchase month. Use reporting.vw_return_case_fact for simulated costs and duration. Compare sums to reporting.vw_return_financial_summary. The disconnected reporting.vw_return_reduction_scenarios contains 31 rates. Grouping by original purchase month answers when purchases occurred, not when simulation was run.

## Local dashboard reset

Reset is disabled by default. The legacy reset route is available only when `RETURNIQ_ALLOW_RESET=1` is set for the local dashboard and `DATABASE_URL` targets `returniq_demo` on `127.0.0.1:55432` as user `32kis`. The reset handler verifies the connected database identity as well. The portable application connects as `returniq_owner`, so this guard intentionally keeps reset disabled.

To opt in from PowerShell, set the variables in the shell that will launch Flask. If Flask is already running, restart only the dashboard through its process manager; leave PostgreSQL running.

```powershell
$env:DATABASE_URL = 'postgresql://32kis@127.0.0.1:55432/returniq_demo'
$env:RETURNIQ_ALLOW_RESET = '1'
.\start.ps1
```

Enabling the button does not reset data. The dialog shows the current case, run and event counts; type `RESET` only after reviewing them. Cancelling leaves data unchanged. The endpoint rejects stale counts, duplicate submissions and an active simulation, and deletes events, cases and runs in one transaction. Any error rolls the transaction back. Historical Olist tables, cost parameters, schemas and reporting views are not part of the reset. To disable the button again, stop only the dashboard, unset `RETURNIQ_ALLOW_RESET`, and restart it. Never set the flag for a non-local database.

The dashboard refreshes its session-bound CSRF token from the metrics response before enabling controls. The one-time reset token is an HttpOnly cookie and is not included in metrics JSON or rendered dashboard output.

## Recovery

The private release backup is `backups/returniq_finalization_20261212.dump`; it is excluded from Git. Preserve any pre-existing PostgreSQL cluster. Never copy live data files as a backup.

1. Stop only the project services with `.\stop.ps1` or `bash stop.sh`.
2. Keep the original data directory untouched. If a restore needs recovery, inspect `data/postgresql` and the private dump first; startup deliberately refuses to overwrite a database or remove an interrupted restore.
3. Use a new project directory and a verified private custom-format dump to perform a separate restore. Confirm the four acceptance counts and financial reconciliation before using it.

A backup preserves the state at capture. Startup expects the included baseline counts; if the dataset is intentionally updated, review and update the package's acceptance expectations before distributing a new release.
