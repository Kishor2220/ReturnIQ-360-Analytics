# Windows setup and recovery

Use this guide once for a **new installation** on the original `main` branch. If your project already works, go directly to [daily startup](README.md#run-the-project). Never initialize or import over an existing demonstration database.

## 1. Prepare Windows

Install [Git](https://git-scm.com/downloads/win), [Python 3.11](https://www.python.org/downloads/windows/) with the Python launcher and [PostgreSQL 17](https://www.postgresql.org/download/windows/) with its command-line tools. Use the default PostgreSQL 17 location below. Install [Power BI Desktop](https://powerbi.microsoft.com/desktop/) for the report.

Choose **one** data source before starting.

- **A. Public data** — download and extract the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). You need all nine CSVs. You can generate your own returns.
- **B. Saved demo** — obtain the trusted private `returniq_finalization_20261212.dump` from the project owner. It includes historical sales and the saved simulated returns. GitHub does not include this file.

In ordinary PowerShell, clone into a new folder. Skip the clone if you already have a fresh checkout.

```powershell
Set-Location "$HOME\Downloads"
git clone --branch main https://github.com/Kishor2220/ReturnIQ-360-Analytics.git
Set-Location .\ReturnIQ-360-Analytics
```

Keep the same terminal open. Run each block in order and stop if a command fails.

```powershell
$pg = 'C:\Program Files\PostgreSQL\17\bin'
$cluster = Join-Path $PWD 'data\postgresql'
$dbArgs = @('-h','localhost','-p','55432','-U','32kis','-d','returniq_demo')
$env:DATABASE_URL = 'postgresql://32kis@localhost:55432/returniq_demo'
py -3.11 --version
& "$pg\pg_restore.exe" --version
if (Test-Path $cluster) { throw 'Existing cluster found. Stop and check this folder.' }
if (Get-NetTCPConnection -State Listen -LocalPort 55432,8081 -ErrorAction SilentlyContinue) {
    throw 'A required port is busy. Identify the existing application first.'
}
```

## 2. Create the project database

The scripts use `32kis` as a PostgreSQL role name on this local cluster. You can keep your own Windows account. Choose a new private password when prompted by `initdb`. This role administers the isolated demo cluster. Use it only for local development.

```powershell
New-Item -ItemType Directory -Force .\data | Out-Null
& "$pg\initdb.exe" -D $cluster -U 32kis -A scram-sha-256 -W -E UTF8
if ($LASTEXITCODE -ne 0) { throw 'Initialization failed.' }
& "$pg\pg_ctl.exe" -D $cluster -l "$PWD\data\postgresql.log" -o "-p 55432 -h localhost" -w start
if ($LASTEXITCODE -ne 0) { throw 'Check data\postgresql.log before continuing.' }
& "$pg\createdb.exe" -h localhost -p 55432 -U 32kis -W returniq_demo
if ($LASTEXITCODE -ne 0) { throw 'Database creation failed.' }
```

## 3. Connect Python

Open your personal PostgreSQL password file. Store it outside the project and restrict access to your Windows account.

```powershell
New-Item -ItemType Directory -Force "$env:APPDATA\postgresql" | Out-Null
notepad "$env:APPDATA\postgresql\pgpass.conf"
```

Add the following line, replacing the placeholder with the password from step 2. Preserve unrelated entries. Update an existing matching line in place. Escape a colon as `\:` and a backslash as `\\` in the password. Save as `pgpass.conf` without a `.txt` extension.

```text
localhost:55432:returniq_demo:32kis:YOUR_PRIVATE_PASSWORD
```

Verify the connection and install the Python dependencies. The first command should print the database name and user without prompting.

```powershell
& "$pg\psql.exe" @dbArgs -X -w -c "SELECT current_database(), current_user;"
if ($LASTEXITCODE -ne 0) { throw 'Check pgpass.conf before continuing.' }
.\setup.ps1
```

## 4. Load data once

**Run A or B, never both.** These commands assume the empty database you created above.

### A. Public Olist CSVs

Place the nine extracted files directly in `data\raw\`. The [importer](returniq/scripts/import_olist.py) lists the expected filenames. It clears raw and staging tables during import.

```powershell
& "$pg\psql.exe" @dbArgs -X -v ON_ERROR_STOP=1 -f .\returniq\sql\001_olist_returns.sql
if ($LASTEXITCODE -ne 0) { throw 'Schema creation failed.' }
& .\.venv\Scripts\python.exe -m returniq.scripts.import_olist --data-dir .\data\raw
if ($LASTEXITCODE -ne 0) { throw 'Check the CSV names and import error.' }
& "$pg\psql.exe" @dbArgs -X -v ON_ERROR_STOP=1 -f .\returniq\sql\002_powerbi_views.sql
if ($LASTEXITCODE -ne 0) { throw 'Reporting view creation failed.' }
```

Continue at step 5. Return visuals may be empty until the first simulation.

### B. Private demonstration backup

Place the trusted dump inside `backups\` in this checkout. This December 12 snapshot needs the refund-duration view update. Restore only into the new local instance.

```powershell
$dump = '.\backups\returniq_finalization_20261212.dump'
if (!(Test-Path -LiteralPath $dump -PathType Leaf)) { throw 'Backup missing.' }
& "$pg\pg_restore.exe" @dbArgs --exit-on-error --no-owner --no-acl --single-transaction $dump
if ($LASTEXITCODE -ne 0) { throw 'Restore failed. Check the first error.' }
& "$pg\psql.exe" @dbArgs -X -v ON_ERROR_STOP=1 -f .\returniq\sql\004_refund_duration_view.sql
if ($LASTEXITCODE -ne 0) { throw 'Refund duration view update failed.' }
```

## 5. Enable Power BI and verify the data

Both paths need the restricted reporting role. Set a separate password for `returniq_bi` when prompted. Keep it private.

```powershell
& "$pg\psql.exe" @dbArgs -X -v ON_ERROR_STOP=1 -f .\returniq\sql\003_powerbi_role.sql
if ($LASTEXITCODE -ne 0) { throw 'Reporting role setup failed.' }
& "$pg\psql.exe" @dbArgs -X -c '\password returniq_bi'
& "$pg\psql.exe" -h localhost -p 55432 -U returniq_bi -W -d returniq_demo -c "SELECT count(*) AS cases FROM reporting.vw_return_case_fact;"
```

Expect **0** cases for a fresh public import or **330** for the untouched demo snapshot. Now follow [Run the project](README.md#run-the-project). Leave PostgreSQL running while viewing DirectQuery reports.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Missing database runtime | The clone excludes the database. Check your project folder and step 2. The setup script expects an initialized cluster. |
| Port 8081 or 55432 is busy | Run `Get-NetTCPConnection -State Listen -LocalPort 8081,55432`. Identify the owner before stopping anything. Reuse a running dashboard if it belongs to this project. |
| Flask opens but metrics fail | Repeat the password-file check in step 3. Set the daily startup URL in the current shell, then restart Flask with `.\stop.ps1 -DashboardOnly` and `.\start.ps1`. Check `logs\dashboard.log`. |
| Power BI cannot authenticate | Repeat the BI query in step 5. Check the saved database credentials for `localhost:55432` in Power BI Data source settings. |
| Report totals differ | Refresh and clear slicers. Compare the same runs. The item fact excludes orders without items. |
| Reset is disabled | The demo intentionally protects existing runs. Use the What-if page to explore savings without writing data. |

## Tests and recovery

For an untouched restored demo snapshot, run the read-only suite from the configured shell.

```powershell
.\.venv\Scripts\python.exe -B -m unittest returniq.tests.test_readonly -v
```

Some tests expect specific snapshot counts. For integration tests, use a separate restored database named with the prefix `returniq_verify_` and point the test shell's `DATABASE_URL` at it. Fixtures can advance sequences even on rollback. Never run reset or fixture tests on your working demo.

Use `pg_dump -Fc` for a logical backup and keep a separate private copy. Avoid copying a running PostgreSQL data directory. To recover, follow path B in a fresh installation with the original server stopped and ports free. Keep the previous installation until you verify both dashboards.
