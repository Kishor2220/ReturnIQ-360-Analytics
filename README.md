# ReturnIQ 360

[![Verification](https://github.com/Kishor2220/ReturnIQ-360-Analytics/actions/workflows/verify.yml/badge.svg)](https://github.com/Kishor2220/ReturnIQ-360-Analytics/actions/workflows/verify.yml)

How much does a return cost after a refund, collection, inspection, repair and resale? ReturnIQ combines Python, PostgreSQL, a local Flask dashboard and a six-page Power BI report to explore this question.

**All returns are simulated.** The dashboard labels the sales source. A fresh install uses fictional data and needs no private files. You can also load the public Olist dataset or restore your own trusted ReturnIQ backup.

## Start here

Extract the ZIP to a short local path such as `C:\ReturnIQ`, or clone the repository. Open a terminal in the folder containing `start.ps1`. Use a regular account with Python 3.11+ and PostgreSQL 17. First setup needs internet access for packages and may prompt for permission to install missing tools. [Installation and upgrades](WINDOWS_SETUP.md)

| Platform | Start | Stop |
| --- | --- | --- |
| Windows PowerShell | `.\start.ps1` | `.\stop.ps1` |
| Linux or Codespaces | `bash start.sh` | `bash stop.sh` |

1. Open the **dashboard URL printed by startup**. The preferred address is http://127.0.0.1:8081. A busy web port triggers a free local port.
2. Check the sales source and case count. The built-in sample starts with 1,200 orders, 1,440 items and 50 simulated requests.
3. Click **Simulate 10** once. A successful batch adds ten distinct items and leaves sales unchanged. Starting with 50 requests gives 60. Restarting does not add cases.
4. On Windows, open the **Power BI path printed by startup**. Connect as `returniq_bi` using its private password. Select **Home → Refresh** and clear filters before comparing totals.
5. Close Desktop and SQL clients before stopping. To stop only Flask, use `.\stop.ps1 -DashboardOnly` or `bash stop.sh --dashboard-only`.

## Pick the sales source before the first start

| Input | Where to put it | Starting history |
| --- | --- | --- |
| Sample | No files needed | 50 example returns |
| [Olist public dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) | Put the nine extracted CSV files directly in `data/raw/` | Zero returns until you simulate |
| Trusted ReturnIQ dump | Set `RETURNIQ_BACKUP_PATH` to its full path | Preserves prior runs and events |

An existing database always takes priority. A dump takes priority over CSVs. Use a separate clean checkout to change sources. Keep credentials, raw data and backups private.

## Follow one return

```mermaid
flowchart TD
  A["Nine source files"] --> B["PostgreSQL raw and staging tables"]
  B --> C["Core sales and eligible delivered items"]
  C --> D["Python selects unused items and applies the rules"]
  D --> E["One transaction saves a run, cases and events"]
  E --> F["Active cases and financial totals"]
  F --> G["Flask dashboard"]
  F --> H["Power BI DirectQuery"]
```

Net loss equals refunds plus reverse shipping, inspection and repair, minus recovery. Each item can have one active case across all runs. Older repeats remain available for audit. The Quality page shows the excluded count. An order can have multiple items, and each item can have several lifecycle events.

| Goal | Guide |
| --- | --- |
| Present the project | [Five-minute demo](DEMO_GUIDE.md) · [DBeaver SQL](demo/RETURNIQ_LIVE_DEMO.sql) · [Viva questions](VIVA_QUESTIONS.md) |
| Understand the system | [Architecture](ARCHITECTURE.md) · [Simulator](SIMULATOR_LOGIC.md) · [Financial definitions](DATABASE_SCHEMA.md) |
| Verify the results | [Database checks and recovery](DATABASE_GUIDE.md) · [Power BI](POWERBI_GUIDE.md) · [Limitations](KNOWN_LIMITATIONS.md) |

Use this as a local learning and demonstration project. The rules illustrate hypothetical costs. They cannot establish actual Olist return rates or predict customer behaviour.
