# Portable setup, recovery and release

## One-command startup

Extract the private portable release ZIP on a Windows, Linux or Codespaces computer. From the extracted project root, run:

```powershell
.\start.ps1
```

```bash
bash start.sh
```

Startup installs missing Python 3.11+ / PostgreSQL 17 tools and application packages when system package management is available, creates a virtual environment and a project-owned PostgreSQL cluster, restores the included custom-format dump only when `returniq_demo` does not exist, applies the reporting-view migration and read-only BI role, checks the required database counts, and starts the dashboard on http://127.0.0.1:8081. Installing system packages can require administrator permission and network access. Windows uses `winget`; Debian/Ubuntu and Codespaces use `apt`/PGDG, and Fedora uses `dnf`.

The private dump is at `backups/returniq_finalization_20261212.dump` in the release. A source-only Git checkout deliberately does not contain it; set `RETURNIQ_BACKUP_PATH` to an authorized private copy before startup. Do not commit the dump or credentials.

## Safe repeat startup and shutdown

The cluster is stored in the ignored `data/postgresql` directory and listens only on loopback at port 55432 (127.0.0.1 and ::1, so the Power BI `localhost` binding works). The dashboard listens only on 127.0.0.1:8081. Setup checks 99,441 orders, 112,650 order items, 330 simulated return cases and 2,238 return events. It restores to a fresh temporary database, validates it, then renames it into place. It never uses `pg_restore --clean`, reruns the Olist importer, or deletes an existing database. If an existing database has unexpected counts or a restore was interrupted, setup stops and leaves all data for inspection.

To shut down only this project's tracked dashboard and PostgreSQL cluster:

```powershell
.\stop.ps1
```

```bash
bash stop.sh
```

Use `.\stop.ps1 -DashboardOnly` or `bash stop.sh --dashboard-only` to leave the project database running. Shutdown never stops an unrelated PostgreSQL service. Starting again verifies the existing records; it does not add cases or duplicate history.

First setup generates unique SCRAM passwords for the application owner and read-only `returniq_bi` role. They are stored in the Git-ignored `data/.returniq-credentials.json` with restricted file permissions; no credential is embedded in the archive or written to command arguments. If Power BI prompts, use the `returniq_bi` credentials from that private file. Never copy them into source files or expose the PostgreSQL port/dashboard to a network. Reset remains disabled by default; the package's `returniq_owner` connection is not eligible for the legacy reset guard.

## Power BI

Power BI Desktop is Windows-only. Open `ReturnIQ-360.pbip` from the extracted directory and refresh. Keep the `.Report` and `.SemanticModel` folders alongside the PBIP. The six pages, DirectQuery tables, relationships, rules and SQL are preserved; report data loads from the restored local PostgreSQL database.

## Build a portable release

From the project checkout, package the trusted private dump from outside the repository:

```powershell
python returniq\scripts\package_release.py --backup "C:\path\to\returniq_finalization_20261212.dump"
```

The script writes `dist/ReturnIQ-360-Portable.zip` and a SHA-256 sidecar. It includes the source/report files and private backup, excludes Git, QA captures, runtime databases, logs and local environments, checks source files for embedded credential patterns, verifies archive integrity and hashes, and refuses a backup located inside the Git repository. The archive is confidential and must be transferred privately.

Git ignores `backups/`, `data/`, `dist/`, `.venv/`, logs, local configuration, credentials and database dump files. The portable ZIP is not source control.
