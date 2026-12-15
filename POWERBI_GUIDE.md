# Power BI review

Open ReturnIQ-360.pbip. Keep both sibling folders in place. Use the restricted returniq_bi login on localhost:55432 / returniq_demo. Use Home → Refresh after a Flask run and wait for visuals to finish. DirectQuery issues source queries on demand. Timer-driven refresh has not been demonstrated.

| Page | What to demonstrate | Recommendation |
|---|---|---|
| Executive Overview | Historical revenue and items beside simulated losses, plus state, category and month slicers | Keep. Use the item-bearing order count when explaining the cards. |
| Return Risk Analysis | Requests by reason, decisions and approved cases per delivered item | Keep. Small categories can show volatile percentages. |
| Financial Intelligence | Refunds, freight, inspection, repair, recovery and reconciliation | Keep. Explain how the recovery amount reduces loss. |
| Return Lifecycle | Approval, disposition and request-to-refund duration | Keep. Rejections have no refund duration. |
| What-if Analysis | Change the hypothetical reduction from 0% to 30% | Keep. It answers a distinct planning question without writing records. |
| Data Quality and System Status | Duplicate item keys, missing category, refund exceptions and state coverage | Keep. These indicators measure data quality, not service uptime. |

The existing blue-and-white design, sidebar and all six page files are preserved. Use Ctrl+Click for navigation in Desktop edit mode. Geography and categories already have coverage. No extra page is needed. A future label clarification from Historical orders to Orders with items would explain why the fact differs from the full orders table. No page changes were made.

The model has four DirectQuery partitions with standard PostgreSQL navigation. One relationship links many simulated cases to the unique historical item key. Item filters flow to returns. A disconnected rate supplies hypothetical savings. Cultures remain en-US for the model and en-IN for source queries.

The Delivered Items measure now requires a delivery timestamp as well as delivered status. The previous status-only definition admitted eight additional rows. The SQL eligible key set and revised denominator both contain 110,189 items. Average refund hours uses the numeric elapsed time for approved returns. Case counts are not distinct customer counts.

Estimated savings = current simulated net loss × chosen rate. Remaining loss = net loss − savings. At the 14 December baseline of R$152,500.53, 10% gives R$15,250.05 saved and R$137,250.48 remaining. At 20% the figures are R$30,500.11 and R$122,000.42. These examples change after a simulation.
