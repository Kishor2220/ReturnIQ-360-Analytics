# Project explanation

ReturnIQ-360 investigates the financial effect of simulated returns on historical Olist commerce data. It separates observed history from scenarios so the viewer can tell what was measured and what was modeled.

## Questions and answers

**Why PostgreSQL?** It provides typed tables, joins, constraints, transactions, views and read-only reporting roles.

**What is ELT here?** Python copies CSV text into raw_olist, SQL transforms it into staging and upserts core entities. The importer is an explicit data-writing operation.

**Why an item-level key?** An order can contain multiple products and sellers. (order_id, order_item_id) identifies the grain needed for return attribution.

**How does simulation work?** Deterministic ordering chooses eligible delivered items. SHA-256 values, delay, reviews, weight, category and ZIP-prefix proxy drive rules. It is not trained machine learning.

**Why can one item have multiple return cases?** Different scenario runs can reuse history. Uniqueness is enforced within a run. Always label measures as simulated cases.

**How is loss calculated?** Refund plus reverse shipping, inspection and repair, minus recovery. Product revenue uses price only; refund includes freight.

**What caused the lifecycle concern?** A row iterator with DATEDIFF was a likely DirectQuery translation risk. The revised partition computes numeric elapsed hours in PostgreSQL, and DAX uses AVERAGE. Desktop confirmation remains pending.

**How does What-if work?** A disconnected reporting view contains 31 numeric fractions from 0 to .30. SELECTEDVALUE reads one choice, then multiplies baseline loss by that choice.

**How do you protect data during testing?** Acceptance tests use read-only transactions. Fixture-writing tests only run in a separately restored database. Before/after table fingerprints detect content changes.

**What does DirectQuery mean?** Power BI issues source queries as visuals need data. It does not mean CDC, native replication or streaming.

**What remains before final visual sign-off?** Reopen the repaired PBIP in Desktop, confirm refresh no longer requests native-query approval, verify 234.52 refund hours and the four scenario outcomes, and inspect all six pages. The calculation now resides in the reporting view; standard connector navigation replaces the former native SELECT. See NATIVE_QUERY_FIX.md.

