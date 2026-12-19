# ReturnIQ-360 | E-commerce returns analytics

How much does a product return cost after the refund, collection, inspection, repair and resale? ReturnIQ-360 uses historical Brazilian e-commerce orders from [Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) to explore that question.

**The sales are historical. Python simulates every return, decision, refund and recovery.** The Power BI What-if page estimates possible savings without changing the database.

[First-time setup](WINDOWS_SETUP.md) · [Run the project](#run-the-project) · [Five-minute demo](DEMO_GUIDE.md) · [Troubleshooting](WINDOWS_SETUP.md#troubleshooting)

## Project at a glance

| Evidence | Scope |
| --- | --- |
| 99,441 orders · 112,650 item keys | Historical Olist input; not simulated returns |
| Six Power BI pages | DirectQuery, DAX, cost reconciliation and data quality |
| 19/19 isolated tests · 9/9 live checks | Reported in the [14 December stabilization report](STABILIZATION_REPORT.md); not a fresh-machine acceptance test |
| Repeatable simulator | Seeded rules, item-level eligibility and transactional batch writes |

**Recruiter walkthrough:** [Report gallery and browser demo](https://kishor2220.github.io/#returniq) · [Small offline Python/SQL example](https://github.com/Kishor2220/Kishor2220/tree/main/examples) · [Architecture and key design](ARCHITECTURE.md).

The saved demonstration includes legacy repeated item keys across earlier runs. New simulator batches exclude earlier cases; the database's existing unique constraint is scoped to a run. The figures are hypothetical, and the rule-based selection is not a trained or causal model. See [known limitations](KNOWN_LIMITATIONS.md).

## Where to start

| Your situation | Next step |
|---|---|
| First time here | Follow [Windows setup](WINDOWS_SETUP.md). A clone contains the code and report definitions. The data comes separately. |
| You have the nine public Olist CSVs | Use the public-data setup, then generate your first batch of returns. |
| You have the authorized demo backup | Use the restore instructions to reproduce the saved demonstration. |
| You already have a working local database | Skip installation and use the commands below. |

## Requirements

| Component | What it does |
|---|---|
| Windows, PowerShell and Git | Clone the repository and run the scripts on `main` |
| Python 3.11 with the `py` launcher | Run Flask, the importer and the rule-based simulator |
| PostgreSQL 17 | Store historical orders and simulated returns on a separate local server |
| [Python packages](requirements.txt) | Flask 3.0+ and psycopg2-binary 2.9.13, installed by setup |
| Power BI Desktop with PBIP, PBIR and TMDL support | Open the six-page DirectQuery report |
| DBeaver (optional) | Inspect the data using the [demo queries](demo/RETURNIQ_LIVE_DEMO.sql) |

## Run the project

Open PowerShell **in the configured project folder** containing `start.ps1`. For example, on the recovered HOD installation use `Set-Location "$HOME\Downloads\ReturnIQ-360-HOD-Original"`.

```powershell
$env:DATABASE_URL = "postgresql://32kis@localhost:55432/returniq_demo"
.\start.ps1
```

1. Open the [Flask dashboard](http://127.0.0.1:8081). Check that the metrics load.
2. Run `Invoke-Item .\ReturnIQ-360.pbip` to open Power BI Desktop. Keep the `.Report` and `.SemanticModel` folders beside the project file.
3. If prompted, choose database authentication. Use server `localhost:55432`, database `returniq_demo` and the read-only account `returniq_bi` with its own password.
4. Select **Home → Refresh**. Clear slicers before comparing totals. Use **Ctrl+Click** on sidebar buttons in Desktop edit mode.

### Try one batch

Record the current case count. Click **Simulate 10** once and wait for success. Refresh Power BI. With enough eligible items, cases increase by 10 and runs increase by one. Historical sales stay unchanged. For example, a restored snapshot with 330 cases should now show 340.

**Simulate saves records.** For a read-only walkthrough, use the latest existing run. Reset is locked by default. If the browser times out, check the counts before clicking again.

### Stop

Close Power BI and any SQL clients, then run `.\stop.ps1`. To leave PostgreSQL available for Power BI, use `.\stop.ps1 -DashboardOnly`. Both commands preserve saved records.

## How the data moves

```mermaid
flowchart TD
  A["Nine Olist CSVs"] --> B["Python import into raw_olist"]
  B --> C["SQL cleans and types data in staging"]
  C --> D["Historical sales in core"]
  D --> E["Eligible delivered items"]
  F["Flask simulation request"] --> G["Python return rules"]
  E --> G
  G --> H["Cases, events and costs in sim_returns"]
  H --> I["PostgreSQL reporting views"]
  D --> I
  I --> J["Power BI DirectQuery"]
  H --> K["Flask metrics"]
```

The simulator checks delivery status and timestamp, then skips every order item that already has a return case. It uses the order ID and item number together so two different items in one order can be handled separately. [Read the selection and decision rules](SIMULATOR_LOGIC.md).

Flask and Power BI query the same PostgreSQL database. Power BI can run independently of Flask. Refresh visuals after a simulation to see the latest committed results.

## What to look for in Power BI

| Page | Question it answers |
|---|---|
| Executive Overview | How do simulated losses compare with sales by month, state and category? |
| Return Risk Analysis | Which reasons and categories account for the most requests? |
| Financial Intelligence | How much do refunds and handling cost after recoveries? |
| Return Lifecycle | How long do approved requests take to reach refund? |
| What-if Analysis | How much could a 10% or 20% reduction in returns save? |
| Data Quality and System Status | Are item keys duplicated, categories missing or refunds inconsistent? |

The reference dataset contains **99,441 orders and 112,650 items**. The order-item reporting view covers **98,666 distinct orders** because some orders have no item rows. The December 12 demo backup starts with 330 cases, 2,238 events and 12 runs. A fresh CSV import starts with no simulated cases.

## Code and guides

| Task | Start here |
|---|---|
| Understand the design | [Architecture](ARCHITECTURE.md) · [Database guide](DATABASE_GUIDE.md) |
| Trace a return | [Flask dashboard](returniq/dashboard.py) · [Simulator](returniq/scripts/simulate_returns.py) |
| Inspect the data pipeline | [Importer](returniq/scripts/import_olist.py) · [SQL scripts](returniq/sql/) |
| Present the project | [Demo guide](DEMO_GUIDE.md) · [Power BI guide](POWERBI_GUIDE.md) · [Viva questions](VIVA_QUESTIONS.md) |
| Review test evidence | [Verification report](STABILIZATION_REPORT.md) · [Known limitations](KNOWN_LIMITATIONS.md) |

Keep credentials, datasets, database directories and private backups out of Git. Keep a separate backup of any simulation history you want to preserve.
