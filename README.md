# ReturnIQ-360 | E-commerce returns analytics

ReturnIQ-360 shows how a return would affect revenue and operating costs. The sales come from the historical Olist dataset. **Every return, decision, refund and recovery is a simulation.** The scenario page estimates possible savings.

Python reads eligible items and creates cases in PostgreSQL. Flask provides local controls. Power BI Desktop reads four reporting views through DirectQuery. The browser and the report use the same database.

## Run on this computer

The one-command startup checks or installs Python 3.11+, PostgreSQL 17 and the Python dependencies; creates a private local PostgreSQL cluster; restores and verifies the supplied database on first run; then starts the dashboard at http://127.0.0.1:8081.

- Windows PowerShell: `.\start.ps1`
- Linux or GitHub Codespaces: `bash start.sh`
- Stop the dashboard and this project's PostgreSQL cluster with `.\stop.ps1` or `bash stop.sh`. To stop only the dashboard, use `.\stop.ps1 -DashboardOnly` or `bash stop.sh --dashboard-only`.

The Startup scripts only listen on loopback. First setup requires the private file `backups/returniq_finalization_20261212.dump` (included in the portable release package). For a source checkout, set `RETURNIQ_BACKUP_PATH` to an authorized copy. Existing project data is never deleted or restored over: startup verifies the four acceptance counts and fails closed if they differ. Repeated startup does not import Olist CSVs or create additional cases.

On Windows, open `ReturnIQ-360.pbip` in Power BI Desktop and refresh to view the preserved report. Keep the report and semantic model folders together. The simulated-return controls write to the local database; reset stays locked by default.

## Portable release

Extract the private portable ZIP on the other computer, then run the platform command above from its root folder. The ZIP contains the source, Power BI project and the private database dump. Transfer and store it as confidential data; never commit it or upload it to a public location. Runtime database files, virtual environments, logs, local credentials and dumps are ignored by Git.

To build a release from a trusted private backup:

```powershell
python returniq\scripts\package_release.py --backup "C:\path\to\returniq_finalization_20261212.dump"
```

The archive and checksum are written under ignored `dist/`.

## Requirements and reading

Automatic system-package installation may request administrator permission and network access. The project cluster is private to the extracted folder and binds only to 127.0.0.1:55432; the dashboard binds to 127.0.0.1:8081. DBeaver is optional.

- [Architecture](ARCHITECTURE.md) and [simulator](SIMULATOR_LOGIC.md)
- [Database and recovery](DATABASE_GUIDE.md) and [Power BI](POWERBI_GUIDE.md)
- [Exam questions](VIVA_QUESTIONS.md) and [limitations](KNOWN_LIMITATIONS.md)
- [Inventory](STABILIZATION_INVENTORY.md) and [verification](STABILIZATION_REPORT.md)

See [portable setup and recovery](WINDOWS_SETUP.md) for private backup placement and recovery behavior. Tests that write fixtures require a separate database named `returniq_verify_*`; never point them at a user's existing database.
