# Known limitations | 14 December 2026

- The active data includes legacy repeated items. Of 360 requests, 110 distinct items were used. Fifty item keys occurred in multiple runs. The historical 250 extra uses affect totals. New requests exclude previously used keys. No historical case was rewritten.
- Thirty-nine legacy cases have a late-delivery reason without a positive whole-day delay. The revised rule protects future cases. Review scores, ZIP differences and costs are assumptions. These figures cannot be treated as observed Olist losses.
- The application serializes simulator calls. The existing database uniqueness constraint covers one run at a time. Direct writers outside the application are not protected across runs. A full unique index requires resolving the legacy duplicates first.
- The full orders table includes rows without items. Eight delivered items lack a delivery timestamp. Missing categories remain visible in data quality checks. Some cards can display blank when filters produce no cases or after a clean reset.
- DirectQuery requires PostgreSQL and local permissions. Refresh manually. An initial relationship refresh notice may appear on a fresh copy. Desktop filter combinations and all 39 measures have not been individually exercised in this revision.
- Flask is a local demonstration service. Keep it on loopback. Its reset lock and confirmation prevent accidental requests and do not constitute user authentication. Never publish database runtime files, private configuration, datasets or backups.
- The destructive reset path has not been executed in this revision. A cold boot, a fresh machine and a clean-data live simulation remain separate checks. Use [the latest verification report](STABILIZATION_REPORT.md) instead of older snapshot totals.
