# ReturnIQ-360 | College demonstration acceptance

**13 December 2026 · Ready for a supervised local demonstration with manual refresh.**

The live DirectQuery integration passed in an isolated environment. The main financial figures reconciled exactly. The approved project and primary records were preserved. One exact rate comparison failed because SQL and DAX define delivered items differently. The displayed rates agree to two decimal places.

Olist sales are historical. All return decisions, refunds, recoveries and losses are simulated. What-if savings are hypothetical. The isolated test used entirely synthetic sales and returns.

## Acceptance matrix

| Area | Result | Evidence and limits |
|---|---|---|
| Python and dependencies | PASS | Python 3.11.0, Flask 3.1.3 and psycopg2-binary 2.9.13. pip check reported no broken requirements. Existing virtual environment used. |
| PostgreSQL | PASS | 17.11 at localhost port 55432. Confirmed returniq_demo and read-only transactions for baseline queries. |
| Local files | PASS | Startup, setup, shutdown, requirements, DB cluster marker, application, nine expected CSV names, PBIP, PBIR and PBISM present. No missing prerequisite found for the existing installation. |
| Automated tests | PASS | [Nine read-only tests](test_readonly.txt) against the primary and [four database tests](test_database.txt) against the isolated fixture. All 13 passed without skips. |
| Flask and API | PASS | Live GET / and GET /api/metrics returned 200 on 127.0.0.1 port 8081. API net loss R$144,692.61. Isolated Flask test client rejected POST /api/simulate/1 with 400 and accepted /api/simulate/10 with 200. Isolated /api/reset returned 200 during cleanup. No writes sent to the live server. |
| Historical Olist | PASS | Raw and reporting counts agreed. Eight staging/core table pairs matched in both directions with EXCEPT ALL. Source CSV names checked. Independent row-by-row CSV reimport was outside this verification. |
| Simulated cases and SQL views | PASS | 330 distinct case IDs, 330 distinct run/item pairs, no missing or non-delivered item joins, no mismatched IDs, decisions or refund amounts in the case view. Four reporting views readable as the restricted role in isolation. |
| Finance and duration | PASS | Sum of case components, financial summary, Flask and Desktop agreed. Zero difference. Approved refund hours agreed with timestamp subtraction and SQL interval average. |
| Exact delivered-item denominator | FAIL | Eight delivered rows have NULL delivered_at. DAX counts status alone. SQL eligibility requires a delivery timestamp. See below. |
| DirectQuery and relationship | PASS | Four PostgreSQL navigation partitions, no explicit native queries. Order item key is unique on the item side. Cases use the many side. Scenario table is disconnected. Cross-filter and refresh exercised in Desktop. |
| Six pages and bindings | PASS | 135 report JSON definitions parsed, 126 visual containers checked for field references and bounds. All six pages rendered. [Inventory](visual-audit.json) and screenshots below. |
| Navigation and filters | PASS | All 36 enabled page destinations validated statically. Ctrl+Click exercised What-if → Executive → Risk → Finance → Lifecycle → Quality → Executive. State and percentage slicers exercised. |
| DAX and What-if | PASS | 39 measure declarations inventoried. Tested displayed KPI calculations and both requested percentage selections against PostgreSQL. |
| Reopen | PASS with warning | Opened a fresh copy of the saved project without local cache. [Relationship refresh warning](reopen-warning.png) appeared on first open. It cleared during refresh. Visuals loaded. No definition edits or saves. |
| Simulator → SQL → Desktop | PASS | Two committed batches, separate connections, restricted reporting role, and before/after Desktop screenshots below. |
| Automatic page refresh | NOT TESTED as a configured feature | No automatic refresh setting found in the report definitions. No spontaneous change in a 14.8-second observation. Manual Home → Refresh succeeded. No settings enabled for this test. |
| Exhaustive interactions | NOT TESTED | All 36 clicks, each chart selection, each individual DAX branch, and all month/category combinations were not exercised. |
| Cold restart and new machine | NOT TESTED | Existing services were already running. Startup/shutdown scripts inspected. No interruption of the running services, fresh install, restore or deployment. |

## Preserved primary baseline

| Measure | Before | After |
|---|---:|---:|
| Historical orders | 99,441 | 99,441 |
| Historical items / unique item keys | 112,650 | 112,650 |
| Product revenue | R$13,591,643.70 | R$13,591,643.70 |
| Simulated cases | 330 | 330 |
| Approved / rejected | 263 / 67 | 263 / 67 |
| Refunds | R$44,281.79 | R$44,281.79 |
| Reverse logistics | R$118,866.22 | R$118,866.22 |
| Inspection / repairs | R$920.50 / R$876.00 | R$920.50 / R$876.00 |
| Recovered value | R$20,251.90 | R$20,251.90 |
| Net loss | R$144,692.61 | R$144,692.61 |
| Mean refund duration | 234.52 hours | 234.52 hours |

Refunds + reverse logistics + inspection + repairs − recovered value = R$144,692.61. Reconciliation difference was R$0.00. Reverse logistics is the largest simulated expense. The check verifies the implemented arithmetic and does not establish that the assumed costs represent actual Olist outcomes.

- Across 12 runs and 2,238 lifecycle events, 330 requests cover 110 distinct items. Fifty items appear in multiple runs. The summary counts 88 distinct orders with at least one approval and 263 approved cases. Explain the distinction during the demo.
- No duplicate historical item keys, NULL prices, negative refund durations, missing approved refunds, rejected refunds, NULL case losses or refund-event decision mismatches were found. The 67 missing refund timestamps correspond to rejected cases. There are 1,627 historical items without a category.
- DAX uses 263 / 110,197 = 0.238663%. SQL uses 263 / 110,189 = 0.238681%. Both display **0.24%**. Seven other rows have a delivery timestamp without delivered status. No calculations or records were changed.
- [Customer state AL](state-filter.png) matched 411 orders, 444 items and R$80,314.81 revenue. SQL found no cases. Return cards showed (Blank). Clear the filter to restore the full demonstration. No report-wide or page-level filter entries were found. There are 19 visual filter entries and four slicers.

## Desktop evidence

The fresh copy used the original PostgreSQL source. All 150 original Power BI project files matched the GitHub checkout locally. No GitHub network operation was needed.

| Page | Containers | Observed |
|---|---:|---|
| [Executive Overview](page-1.png) | 25 | 330 cases, 79.70% approval, R$13.59M revenue |
| [Return Risk Analysis](page-2.png) | 20 | 263 approvals, 67 rejections and 0.24% displayed rate |
| [Financial Intelligence](page-3.png) | 21 | Loss and cost components, R$0.00 difference |
| [Return Lifecycle](page-4.png) | 19 | 234.52 hours and 263 refunded cases |
| [What-if Analysis](page-5.png) | 19 | Percentage selector, cards and category chart |
| [Data Quality and System Status](page-6.png) | 22 | Zero duplicate keys and zero refund violations, 1,627 missing categories |

The SQL scenario source returned 31 options from 0% through 30%. The DAX selector defaults to zero. Savings multiply baseline by the selected rate. Remaining loss subtracts savings. Both selections changed the chart and matched SQL rounded to cents.

| Desktop selection | Baseline | Savings | Remaining loss |
|---|---:|---:|---:|
| [10%](scenario-a.png) | R$144,692.61 | R$14,469.26 | R$130,223.35 |
| [20%](scenario-b.png) | R$144,692.61 | R$28,938.52 | R$115,754.09 |

## Isolated integration evidence

Created returniq_verify_qa1213 from template0 on the existing PostgreSQL instance. Applied project scripts 001, 002 and 004. Script 003 targets the primary database and changes a shared role, so only database-local schema usage and reporting SELECT grants were applied to the existing reporting role. INSERT privilege on cases was false. A schema access probe under the restricted role was denied as expected. An administrator-side privilege check confirmed the restriction.

Loaded 80 synthetic delivered single-item orders across four categories, with no copied Olist rows. The empty fixture had zero cases. Ran the simulator for ten events with seed 360, ran the four rollback tests, and recorded the baseline. A temporary PBIP used the isolated database in all four partitions. The local Desktop connector used database-specific scope, loopback access and no password. The second batch used the existing Flask endpoint and its Python subprocess with the default seed 360.

| Metric | [Before](isolated-before.json) | [After](isolated-after.json) | Change |
|---|---:|---:|---:|
| Cases | 10 | 20 | +10 |
| Approved | 9 | 18 | +9 |
| Rejected | 1 | 2 | +1 |
| Events | 74 | 148 | +74 |
| Refunds | R$1,483.00 | R$2,966.00 | +R$1,483.00 |
| Net loss | R$1,177.29 | R$2,354.58 | +R$1,177.29 |
| Reconciliation | R$0.00 | R$0.00 | R$0.00 |

Fresh SQL connections verified 20 distinct IDs and 20 unique run/item pairs. Reusing the seed on identical inputs selected the same ten items in two runs. This demonstrates new committed cases, not newly selected historical items.

1. [Risk before](qa-risk-before.png) and [Finance before](qa-finance-before.png) matched the isolated baseline.
2. [Passive observation](qa-passive.png) retained the old figures about 15 seconds after the second SQL snapshot.
3. Home → Refresh in Desktop completed. [Finance after](qa-finance-after.png) and [Risk after](qa-risk-after.png) matched SQL, including the 22.50% approval-per-delivered-item rate. Allow charts to finish loading before presenting.

## Preservation and cleanup

[Before](before.json) and [after](after.json) contain only aggregate results and fingerprints. Their SHA-256 values were identical, **415186b6391eaca6067b7eb8ecf045fb545a6e01fdb8f7b58aea57f78f4831f3**. The comparison covered sorted row digests and counts across 29 raw, staging, core and simulation tables plus SHA-256 checks on 177 source, script and Power BI files. Primary metrics were checked again after cleanup.

Both QA windows closed without saving. The test-specific connector permission was cleared. The isolated reset endpoint removed only the test runs, events and cases while retaining 80 synthetic items. The database identity was checked against its creation OID before dropping it. Absence was confirmed. Both temporary project directories were removed. Original services stayed running. The GitHub checkout remained clean.

This is a local demonstration environment. The existing cluster uses trust authentication on loopback and the isolated connector required unencrypted local access. Keep access local and avoid exposing the dashboard or PostgreSQL to other machines. No authentication settings were changed on PostgreSQL.

## Windows demonstration checklist

Use the configured working installation. Open PowerShell and run the checks below.

~~~powershell
Set-Location "$HOME\Downloads\ReturnIQ-360-Final"
& 'C:\Program Files\PostgreSQL\17\bin\pg_isready.exe' -h localhost -p 55432 -d returniq_demo
Get-NetTCPConnection -LocalPort 8081 -State Listen -ErrorAction SilentlyContinue
~~~

1. If the dashboard is already responding, skip startup. If port 8081 is free, run `.\start.ps1` from that directory. This starts the existing cluster if necessary and launches Flask. If another program owns port 8081, resolve the conflict before launching. Do not run setup, import, reset, Simulate or run_demo.ps1 for this demonstration.
2. Visit http://127.0.0.1:8081 and http://127.0.0.1:8081/api/metrics. Confirm net_return_loss is 144692.61.
3. Open ReturnIQ-360.pbip in Power BI Desktop if it is not already open. Verify localhost port 55432, returniq_demo and the restricted returniq_bi role. Use Refresh now if a relationship warning appears, then Home → Refresh and wait for completion. If a warning persists, review it before presenting. Never point the approved report at the removed test database.
4. Ctrl+Click Executive Overview in edit mode. Clear month, category and state slicers. Confirm 330 requests and 79.70% approval. Walk through Risk, Finance and Lifecycle. Select 10% and then 20% on What-if. Return to 0% and show the two zero refund violations on Quality.
5. Optional manual checks include a month and category filter combination, reversing each sidebar route, and a cold start on the actual presentation machine. Do not expect timer-driven updates.
6. After the demonstration, close Desktop without saving temporary filter changes. From the project root use `.\stop.ps1 -DashboardOnly` to leave PostgreSQL running, or `.\stop.ps1` when all clients are finished and the project cluster can stop.

The preserved application remains unchanged. Any adjustment to rate definitions, blank handling or refresh settings requires separate approval.
