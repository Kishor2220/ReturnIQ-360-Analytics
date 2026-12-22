# Five-minute presentation

Start the project before presenting. Open the printed dashboard and report links. Use [the SQL walkthrough](demo/DEMO_SQL_GUIDE.md) in DBeaver.

1. **Explain the source.** Read the source label in Flask. The sample is fictional. With Olist, the sales are historical. Every return, decision and refund is simulated.
2. **Show the baseline.** Run section A. Note the number of items, active cases, excluded repeats and net loss. An order can contain several items.
3. **Run one batch.** Click Simulate 10 once and wait for confirmation. The case count rises by ten and the item count stays fixed. To preserve the current totals, show the latest existing run instead.
4. **Follow one item.** Run B and C. Use E to trace a request through approval, inspection and refund or through rejection. Explain how D reconciles the costs.
5. **Refresh Power BI.** Clear slicers and choose Home → Refresh. Compare the active totals with Flask. On What-if, choose 10% and explain how the assumed saving changes. Finish on Data Quality with excluded repeats and the reconciliation difference.

If a request times out, inspect A before retrying. Close Desktop and SQL clients before stopping the database.
