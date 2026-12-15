# Windows setup and recovery

## Existing installation

PostgreSQL 17 is expected under C:/Program Files/PostgreSQL/17/bin, Python 3.11 under py, and the database cluster under data/postgresql. Ports: PostgreSQL 55432; Flask 8081. setup.ps1 installs requirements into .venv and checks the existing database. It deliberately fails when the cluster is missing rather than initializing or reseeding anything.

Use an ordinary PowerShell session with permission to manage your local PostgreSQL process. Restricted automation sandboxes can incorrectly report pg_ctl status as stopped; check the actual process before starting another instance.

start.ps1 starts the existing cluster if necessary, refuses an occupied port 8081 and records the dashboard PID/start time. stop.ps1 verifies process identity. stop.ps1 -DashboardOnly leaves PostgreSQL running.

## Fresh machine / source ZIP

The ZIP intentionally omits private datasets and database dumps. It is not a self-contained data restore. Install Python 3.11 and PostgreSQL 17, create the virtual environment, then install requirements. Transfer a trusted private PostgreSQL custom dump separately.

Have the database owner create a separate cluster/database and restore the dump using pg_restore --exit-on-error --no-owner --no-acl. This option omits original grants; apply returniq/sql/003_powerbi_role.sql to the restored database only, then set the role password privately with psql's backslash-password command. Do not type passwords into source files or command arguments. Do not run these initialization operations against the preserved live database.

The local default database URL is postgresql://32kis@localhost:55432/returniq_demo. On a new machine configure DATABASE_URL for Flask/Python; the semantic model still expects localhost:55432 / returniq_demo. PostgreSQL roles must match the chosen credentials.

## Backup and isolated tests

Use pg_dump -Fc for a consistent logical backup. Never copy active data/postgresql files as a backup.

For tests, restore to a new name such as returniq_verify_local. Set DATABASE_URL to that isolated database in the test shell, then run python -m unittest returniq.tests.test_database -v. Fixture tests roll back rows but sequences still advance, so isolation is mandatory. Read-only tests can run against the preserved live project.

A verified pre-duration-migration dump is retained locally at backups/returniq_finalization_20261212.dump. It was restored with pg_restore --exit-on-error and passed all four original tests. When restoring this or an older dump, apply returniq/sql/004_refund_duration_view.sql with psql -v ON_ERROR_STOP=1 to the restored database before opening the updated Power BI model. The current live database already has this migration. Existing external recovery backups are unchanged.

Never run setup migrations, import_olist.py, simulate_returns.py, run_demo.ps1, or dashboard write controls merely to verify an existing database.

