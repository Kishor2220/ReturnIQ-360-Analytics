# Scope and limitations

- The built-in dataset is fictional. Public Olist data supplies historical sales only. Decisions, returns, logistics costs and recoveries are modeled assumptions.
- ZIP-code differences approximate distance. They do not measure kilometres. A rule-based approval score cannot predict customer behaviour.
- The earliest case ID for each item contributes to totals. Older repeats remain stored for audit. A legacy late-delivery reason lacking a positive whole-day delay appears as UNVERIFIED_DELAY in reporting.
- A batch requires enough unused eligible items. If fewer than ten remain, switch to another fresh dataset for further demonstrations.
- Local Flask and PostgreSQL run on loopback for a supervised demonstration. Keep private data, credentials and backups out of source control.
- Power BI Desktop requires Windows. Refresh after a committed simulation. Automated binding and layout checks cannot verify every Desktop interaction.
