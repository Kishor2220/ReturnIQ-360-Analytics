# Existing Power BI project

Open the root ReturnIQ-360.pbip. Preserve the existing table names and culture. Do not recreate or rename the model using old tutorial instructions.

Four reporting views remain DirectQuery: vw_order_item_fact, vw_return_case_fact, vw_return_financial_summary and vw_return_reduction_scenarios. The scenario view is disconnected; item keys filter returns one way.

Use localhost:55432 / returniq_demo and the restricted returniq_bi role. The portable setup generates a private SCRAM password for this role in the Git-ignored `data/.returniq-credentials.json`; use it in Desktop if prompted. Do not copy credentials into the report, source files or Git. Existing database setup is automatic; do not rerun schema or role scripts for ordinary validation.

The reporting view exposes refund_duration_hours directly. All four partitions use standard PostgreSQL view navigation with no explicit native SQL. See the root NATIVE_QUERY_FIX.md if an already-open Desktop session still shows the previous approval dialog.

The authoritative measures live in ReturnIQ-360.SemanticModel/definition/tables. measures.dax is an illustrative reference using the aliases Order Items and Return Cases, not a file automatically loaded by this PBIP. Its duration measure requires the derived numeric source column.

Current baseline: 330 requests, 263 approvals, 67 rejections, R$144,692.61 net loss and 234.52 refund hours. Use the root DEMONSTRATION_GUIDE.md and FINAL_VALIDATION_REPORT.md for detailed acceptance values, source definitions and pending Desktop checks.
