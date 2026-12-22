# Preserved-data demonstration

Start with ./start.ps1. Open http://127.0.0.1:8081 and read the existing metrics. Do not click Simulate or Reset. Do not run run_demo.ps1 or the importer.

Open ReturnIQ-360.pbip in Power BI Desktop. Configure the returniq_bi credential privately. All partitions use standard view navigation. If an old native-query approval dialog remains, follow NATIVE_QUERY_FIX.md to reopen the repaired project without overwriting it with stale in-memory queries.

1. Executive Overview: compare 112,650 items, product revenue R$13,591,643.70, 330 requests and net loss R$144,692.61. Category/state/month filters should affect both item and return measures.
2. Return Risk Analysis: inspect requests, approvals, rejections, category rates and reason counts. Four malformed visual definitions have been repaired.
3. Financial Intelligence: explain the cost components and recovery. The reason waterfall attributes net loss by reason, not by cost component.
4. Return Lifecycle: verify 234.52 average refund hours and approval/rejection counts. Inspect View Native Query / Performance Analyzer to confirm folding in the actual Desktop version.
5. What-if Analysis: select one numeric percentage from the dropdown. Verify the baseline, savings and remaining loss cards and category chart.
6. Data Quality and System Status: verify duplicates = 0, reconciliation difference = R$0.00, missing categories = 1,627, approved missing refund = 0 and rejected with refund = 0. These measures validate data; they are not an operating-system service monitor.

| Reduction | Baseline loss | Hypothetical savings | Remaining loss |
| --- | ---: | ---: | ---: |
| 0% | R$144,692.61 | R$0.00 | R$144,692.61 |
| 10% | R$144,692.61 | R$14,469.26 | R$130,223.35 |
| 20% | R$144,692.61 | R$28,938.52 | R$115,754.09 |
| 30% | R$144,692.61 | R$43,407.78 | R$101,284.83 |

Use the six native page tabs for navigation. Confirm titles, currency, category chart labels and slicer behavior visually. No Power BI rendering was verified in this environment.

