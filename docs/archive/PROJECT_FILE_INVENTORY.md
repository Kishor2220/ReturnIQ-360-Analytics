# Project file inventory

| Included path | Why it is included |
|---|---|
| `data/raw` | Nine original Olist CSV source files. |
| `returniq/sql` | Database schema, lifecycle, reporting, and BI-role scripts. |
| `returniq/scripts` | Olist importer and deterministic return simulator. |
| `returniq/dashboard.py` | Existing Flask demonstration dashboard. |
| `returniq/tests` | Existing database regression tests. |
| `ReturnIQ-360.pbip`, `.Report`, `.SemanticModel` | Existing Power BI project and DirectQuery model. |
| `backups/*.dump` | PostgreSQL-supported backup of the demonstration database. |
| root PowerShell scripts | Simple setup, start, stop, and explicit demo entrypoints. |

## Intentionally excluded from the original repository

| Excluded group | Reason |
|---|---|
| Rust/Cargo, `src`, `tests`, `benches`, `fuzz` | pg-trickle extension, not ReturnIQ runtime. |
| `demo`, `demos`, `local_fallback` | Unrelated pg-trickle showcase data and refresh loop. |
| Docker, CNPG, monitoring, benchmarks, dbt | Not required by ReturnIQ's existing PostgreSQL 17 setup. |
| `.git`, `.venv`, caches, backups | History/runtime artifacts and non-distributable machine state. |
