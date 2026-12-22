# ReturnIQ implementation

Use the [root quick start](../README.md) for installation. The application launcher runs [the database setup](scripts/portable_runtime.py), the [importer](scripts/import_olist.py) for new CSV sources, and the [Flask dashboard](dashboard.py). The [simulator](scripts/simulate_returns.py) writes each batch atomically.

The SQL setup order is foundation 001, import, reporting migration 002 in one transaction, then BI access 003 on the final database. A restored database already has the foundation. Never rerun the importer over a working demonstration.
