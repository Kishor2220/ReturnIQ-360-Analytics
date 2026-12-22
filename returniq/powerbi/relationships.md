# Power BI model

Connect only to the reporting contract: `reporting.vw_order_item_fact`,
`reporting.vw_return_case_fact`, `reporting.vw_return_financial_summary` and `reporting.vw_return_reduction_scenarios`.
All records from `sim_returns` are simulated and must remain labelled **Simulated**.

Relationships:

| From | Cardinality | To | Key |
|---|---|---|---|
| Order Items | 1:* | Return Cases | `order_item_key` |

Use a single-direction relationship from **Order Items** to **Return Cases**. Do not
load payments or join them to return cases: payments are order-grain and would
multiply item-grain revenue and refunds. The supplied views contain dimensions
needed for the MVP, so no other relationships are required.
