# Database checks and recovery

Use the same project folder and port as startup. The launcher manages the owner connection. A normal demonstration needs no manual SQL installation.

## Verify or back up a running installation

```powershell
.\.venv\Scripts\python.exe -m returniq.scripts.portable_runtime check
.\.venv\Scripts\python.exe -m returniq.scripts.portable_runtime backup
```

On Linux replace the executable with `.venv/bin/python`. Check runs the read-only assertions and isolated dashboard safety tests. Backup writes a PostgreSQL custom archive under `data/backups/` and reads the archive listing. Copy the dump outside the checkout and keep it private. A successful test restore provides stronger assurance than a listing.

## Restore separately

Stop the previous installation or select a different port. In a **new checkout**, supply the absolute path to your trusted dump before the first start.

```powershell
$env:RETURNIQ_BACKUP_PATH = 'D:\Private\returniq.dump'
.\start.ps1
```

Startup restores to a temporary database, checks counts and money, and renames it only after validation. Compare active cases, excluded repeats, refunds and net loss. Leave the previous installation intact until both dashboards have been verified.

## Audit a migration

Run these read-only queries in DBeaver with access to the simulation tables. The Power BI login can read only the four reporting views.

```sql
SELECT count(*) AS stored, count(*) FILTER (WHERE NOT archived_repeat) AS active,
       count(*) FILTER (WHERE archived_repeat) AS excluded
FROM sim_returns.return_cases;

SELECT order_id, order_item_id, count(*) FROM sim_returns.v_active_cases
GROUP BY 1,2 HAVING count(*) > 1;

SELECT (SELECT coalesce(sum(net_return_loss),0) FROM reporting.vw_return_case_fact)
       - net_return_loss AS difference_brl
FROM reporting.vw_return_financial_summary;
```

The first result must balance. The second should be empty. The last should be zero.

## Developer checks

On a fresh running sample, execute `.venv/bin/python -m returniq.tests.verify_release` on Linux or use the equivalent Windows executable. The runner creates an isolated database copy with a unique name, runs the full suite there and removes only that disposable copy. Use the ordinary check command after new batches have been committed.
