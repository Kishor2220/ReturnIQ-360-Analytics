# Power BI review

Open the PBIP path printed at launch. Keep both sibling folders in place. Use the restricted returniq_bi login on the printed server (default localhost:55432) and database returniq_demo. Use Home → Refresh after a Flask run and wait for visuals to finish. DirectQuery issues source queries on demand. Timer-driven refresh has not been demonstrated.

| Page | What to demonstrate | Recommendation |
|---|---|---|
| Executive Overview | Historical revenue and items beside simulated losses, plus state, category and month slicers | Keep. Use the item-bearing order count when explaining the cards. |
| Return Risk Analysis | Requests by reason, decisions and approved cases per delivered item | Keep. Small categories can show volatile percentages. |
| Financial Intelligence | Refunds, freight, inspection, repair, recovery and reconciliation | Keep. Explain how the recovery amount reduces loss. |
| Return Lifecycle | Approval, disposition and request-to-refund duration | Keep. Rejections have no refund duration. |
| What-if Analysis | Change the hypothetical reduction from 0% to 30% | Keep. It answers a distinct planning question without writing records. |
| Data Quality and System Status | Excluded repeat cases, missing category, refund exceptions and state coverage | Keep. These indicators measure data quality, not service uptime. |

The four DirectQuery tables use standard PostgreSQL navigation. The order item key filters cases in one direction. Sales, category and purchase month come from the source items. The What-if selector is disconnected.

An order with no item row is excluded from the Orders with items card. Delivered items require both delivered status and a timestamp. The report counts one active request per item. Excluded repeat cases sums the earlier duplicate records omitted from totals. Approval rate divides approvals by active requests. Approved return rate divides approvals by eligible delivered items.

Check the sales source in Flask before presenting. A reduction of 10% estimates a saving equal to 10% of current simulated net loss. No database record changes.
