# PostgreSQL guide

Use PostgreSQL 17 on 127.0.0.1 port 55432, database returniq_demo. Power BI uses localhost:55432. Port 5432 is unrelated. This installation expects data/postgresql and the PostgreSQL 17 binaries under Program Files.

| Schema | Purpose |
|---|---|
| raw_olist | Source fields from nine CSVs |
| staging | Typed and translated records |
| core | Historical orders, items, customers, products, sellers, payments, reviews and geography |
| sim_returns | Cost assumptions, runs, cases, events, financial summary and risk summary |
| reporting | Four DirectQuery views |

The importer uses the names in returniq/scripts/import_olist.py. A fresh installation requires data from the [Olist public dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) or an authorized private restore. Existing installations already contain the data. Never run the importer on demonstration day.

The setup order on an empty, separate instance is schema 001, historical import, reporting views 002, and restricted role 003. Script 001 seeds cost assumptions only. Migration 004 is for older return-case views missing refund_duration_hours. Role script 003 targets returniq_demo and changes shared role settings. Do not use it as a test fixture.

## Counts and money

Core contains 99,441 orders. Only 98,666 order IDs have items in the reporting fact. The executive order count uses that fact. There are 112,650 item keys. A delivered status and a recorded delivery timestamp identify 110,189 eligible items. Divide approved cases by this denominator for item return rate. Divide approvals by all requests for approval rate.

Use reporting.vw_order_item_fact for price, geography and purchase month. Use reporting.vw_return_case_fact for simulated costs and duration. Compare sums to reporting.vw_return_financial_summary. The disconnected reporting.vw_return_reduction_scenarios contains 31 rates. Grouping by original purchase month answers when purchases occurred, not when simulation was run.

## Local dashboard reset

Reset is disabled by default. It is available only when `RETURNIQ_ALLOW_RESET=1` is set for the local dashboard and `DATABASE_URL` targets `returniq_demo` on `127.0.0.1:55432` as user `32kis`. The reset handler verifies the connected database identity as well.

To opt in from PowerShell, set the variables in the shell that will launch Flask. If Flask is already running, restart only the dashboard through its process manager; leave PostgreSQL running.

```powershell
$env:DATABASE_URL = 'postgresql://32kis@127.0.0.1:55432/returniq_demo'
$env:RETURNIQ_ALLOW_RESET = '1'
.\start.ps1
```

Enabling the button does not reset data. The dialog shows the current case, run and event counts; type `RESET` only after reviewing them. Cancelling leaves data unchanged. The endpoint rejects stale counts, duplicate submissions and an active simulation, and deletes events, cases and runs in one transaction. Any error rolls the transaction back. Historical Olist tables, cost parameters, schemas and reporting views are not part of the reset. To disable the button again, stop only the dashboard, unset `RETURNIQ_ALLOW_RESET`, and restart it. Never set the flag for a non-local database.

The dashboard refreshes its session-bound CSRF token from the metrics response before enabling controls. The one-time reset token is an HttpOnly cookie and is not included in metrics JSON or rendered dashboard output.

## Recovery

The private backup directory is listed in [the verification report](STABILIZATION_REPORT.md). Keep it outside any repository. The archive contains private local configuration and source datasets. Preserve the original cluster. Never copy live data files as a backup.

1. For file rollback, stop Flask only, close Desktop, and extract original.zip to a separate folder. Compare manifest.json and restore only reviewed source or report files. Avoid restoring the old PID file, virtual environment or transient Desktop cache.
2. For database recovery use PostgreSQL 17 pg_restore with --exit-on-error against a new, empty database created from template0 on port 55432. The existing cluster supplies roles. On another cluster the owner and reporting roles must be provisioned privately. Never use --clean against the demo.
3. Verify the 29 tables against table-checks.json, inspect reporting totals, then review the restored database before switching any application. The read-only suite checks the original historical size and reconciles current simulated amounts.

A backup preserves the state at capture. If another batch was added later, take and verify a new dump before any live reset.
