# ReturnIQ-360 | Flask → DBeaver → Power BI

Olist sales are historical. All returns, lifecycle events and losses are simulated.
The [SQL script](RETURNIQ_LIVE_DEMO.sql) only reads data. **Simulate 10 in Flask commits ten new cases.** To keep the current count, skip the click and demonstrate the latest existing batch, or use an isolated environment.

## Before simulation

1. Open the script in DBeaver. Select PostgreSQL `localhost:55432`, database `returniq_demo`. Use a login with SELECT access to both `sim_returns` and `reporting`. The restricted Power BI role alone lacks access to the simulation tables.
2. Use a fresh editor session with auto-commit enabled. Clear any text selection, place the cursor inside **A**, and press **Ctrl+Enter**. Note the run ID, case count, refunds and net loss. Use the same shortcut for each section.

## After one authorized Simulate 10 click

Wait for Flask to report success. Avoid a second click. If starting at 360 cases, expect 370 after one successful batch with no other activity.

| Run | What to show |
|---|---|
| **A** | Confirm a new run ID, ten more cases and unchanged historical item count. |
| **B** | Show the new case IDs. Requested and actual counts should both be 10. Older runs reused items. The revised simulator skips all previously used items. |
| **C** | Compare decisions for the batch and all runs. Approvals plus rejections should equal cases. |
| **D** | Show the batch contribution to refunds and loss. Compare Earlier runs with your baseline and check that each difference is zero. |
| **E** | Trace a case ID from B. An approval has eight events through refund. A rejection has two. |

Each query independently selects the newest visible run by creation time and then ID. Check the ID stays the same across B–E. If it changes, another batch arrived. If A still shows the old total, verify the connection and run A again in a fresh session before considering another click.

## Before refreshing Power BI

Rerun **A**, **C** and **D**. Note the **All runs** totals. Clear report filters and choose **Home → Refresh** in Desktop. Compare requests and decisions on Return Risk Analysis, then refunds and net loss on Financial Intelligence. Allow the visuals to finish loading.

## Rehearsal snapshot · 13 December 2026

Run 61 contained cases 379–388, seven approvals, three rejections and 62 events. Compare approved case 379 with rejected case 382. These IDs are examples only.

| Scope | Cases | Refunds | Net loss |
|---|---:|---:|---:|
| Earlier runs | 330 | R$44,281.79 | R$144,692.61 |
| Latest batch | 10 | R$1,085.43 | R$2,602.64 |
| All runs | 340 | R$45,367.22 | R$147,295.25 |
