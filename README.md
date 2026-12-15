# ReturnIQ-360 | E-commerce returns analytics

ReturnIQ-360 shows how a return would affect revenue and operating costs. The sales come from the historical Olist dataset. **Every return, decision, refund and recovery is a simulation.** The scenario page estimates possible savings.

Python reads eligible items and creates cases in PostgreSQL. Flask provides local controls. Power BI Desktop reads four reporting views through DirectQuery. The browser and the report use the same database.

## Demonstrate on this Windows installation

Use [the five-minute guide](DEMO_GUIDE.md). If the local dashboard is already running, reload http://127.0.0.1:8081. Otherwise run `.\start.ps1` from this directory. Open `ReturnIQ-360.pbip` and choose Home → Refresh. Keep the report and semantic model folders beside the PBIP.

Simulate commits records. Reset is locked by default. To rehearse without writes use [the DBeaver script](demo/RETURNIQ_LIVE_DEMO.sql) on the latest existing run. Older QA evidence and prior packages describe earlier snapshots.

## Requirements and reading

Use Python 3.11, the packages in requirements.txt, PostgreSQL 17 on port 55432, and Power BI Desktop supporting PBIP, PBIR and TMDL. DBeaver is optional. Source alone cannot reproduce this database. Keep datasets, backups, local settings and credentials private.

- [Architecture](ARCHITECTURE.md) and [simulator](SIMULATOR_LOGIC.md)
- [Database and recovery](DATABASE_GUIDE.md) and [Power BI](POWERBI_GUIDE.md)
- [Exam questions](VIVA_QUESTIONS.md) and [limitations](KNOWN_LIMITATIONS.md)
- [Inventory](STABILIZATION_INVENTORY.md) and [verification](STABILIZATION_REPORT.md)

Run `.\.venv\Scripts\python.exe -B -m unittest returniq.tests.test_readonly -v` for a read-only check. Fixture tests require a separate restored database whose name begins with returniq_verify_. Do not point them at the demo.
