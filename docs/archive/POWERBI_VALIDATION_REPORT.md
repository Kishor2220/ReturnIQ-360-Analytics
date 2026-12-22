# Power BI validation status

13 December 2026 update: the user manually confirmed all six rendered pages, 234.52 refund hours, preserved DirectQuery, no repeated native SQL popup and working 0%/20% What-if interactions. SQL additionally validates 10%/30%. The targeted zero/format/theme cleanup is documented in FINAL_VALIDATION_REPORT.md; its updated visual appearance and 10%/30% interactions still need manual confirmation.

The current authoritative report is FINAL_VALIDATION_REPORT.md. Older December 10 acceptance figures were superseded by the preserved December 12 baseline: 330 cases and R$144,692.61 net loss.

Six page definitions are present. Four malformed risk-page visuals were repaired. What-if, lifecycle, financial and quality definitions were updated without editing business records or changing culture. Four DirectQuery partitions remain.

The duration expression is EXTRACT(EPOCH FROM (refund_at - request_at))/3600.0 in reporting.vw_return_case_fact. Every partition uses standard connector navigation; no Value.NativeQuery remains. DAX averages this numeric source column over approved cases. PostgreSQL under the BI role returns 234.524714828897 hours. See NATIVE_QUERY_FIX.md for migration and Desktop reopening steps.

Desktop visual validation is pending. Use DEMONSTRATION_GUIDE.md to validate all pages and 0%, 10%, 20%, 30% scenarios. Static JSON/binding/bounds tests do not establish Desktop rendering or successful connector folding.

