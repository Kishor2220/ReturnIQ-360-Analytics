# How the simulator works

1. Choose 10, 50 or 100. The command line accepts --seed and Flask uses 360. The engine is rule-based. It trains no model.
2. Take a transaction-scoped SHARE ROW EXCLUSIVE lock on the case table. A second simulator waits or receives a busy error. Ordinary reporting reads remain available. Under READ COMMITTED the subsequent selection sees the preceding commit.
3. Read core.v_eligible_return_items. Require delivered status and a delivery timestamp. Exclude every existing case by the two-part item key, across all runs. Rank the remaining rows by the existing seeded MD5 ordering and item key. Stop before creating a run if too few remain. No partial batch is allowed.
4. For each item derive a repeatable integer from SHA-256 of seed, order and item. The same data, available item set, seed and costs reproduce the outcomes. Repeated clicks use a different available set. Database IDs and wall-clock run times may differ.
5. Positive delay adds four points per day. Each review point below five adds three. Heavy items above 5,000 g add five, ZIP prefix gaps over 10,000 add four, and furniture decor or electronics add three. Cap at 35. Missing weight defaults to 500 g, missing review to three and missing delay contributes zero. The ZIP difference is a proxy, not measured kilometres.
6. Approve if the integer modulo 100 is below 82 plus half the points. This heuristic affects approval among selected cases. The selection itself is independent of that score. Low reviews and positive delays influence the reason. A late-delivery label now requires a positive whole-day delay. These are assumptions, not customer testimony.
7. Request occurs 1–21 days after delivery. Decide 1–3 days later. Rejected cases end there with zero costs. Approved cases progress through label, transit, receipt, inspection, disposition and refund. Receipt is 2–7 days after approval, inspection one day later and refund 1–4 days after inspection. Tied stages are ordered by event ID.
8. Refund equals price plus freight. Shipping combines the base cost, ZIP gap times its coefficient and R$0.08 per kg. Inspection applies to approvals. Repair cost applies only to REPAIR. Recovery equals item price times the disposition rate for RESTOCK, OPEN_BOX, REPAIR or DISCARD. The existing parameter row and PostgreSQL currency precision are preserved.

Net loss = refunds + reverse shipping + inspection + repair − recovery. Flask reports the batch and then cumulative totals.

The database enforces one active case per item across runs. Legacy repeats remain stored. The report counts the earliest case and shows the excluded repeat count separately.
