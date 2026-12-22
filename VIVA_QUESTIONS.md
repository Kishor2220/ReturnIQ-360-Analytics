# Questions for the viva

**What problem does this solve?** It shows how assumed product returns could affect the cost of historical orders.

**Which data is real?** The sample is fictional. The optional Olist dataset supplies historical commerce records. The simulator supplies return requests, decisions, events and associated amounts.

**Why store a case at item level?** One order can contain products from several sellers. The order ID and item number identify the specific purchase.

**Why do order counts differ?** Some historical orders have no item rows. The report counts orders that appear in the item fact.

**Is this machine learning?** No. The rules and seed are explicit. The demonstration does not estimate real customer behavior.

**Why does the same seed produce new items?** The seed orders the available pool. Already used items leave that pool.

**How do you prevent two clicks claiming one item?** PostgreSQL serializes simulator writers. The next writer checks committed cases before choosing items.

**What if a transaction fails?** The batch rolls back together. Identity numbers can have gaps. Use row counts rather than the largest ID.

**Why can a historical item appear twice today?** Previous software only checked within one batch. The new selector skips every used key. Only the earliest case counts. Later copies remain available for audit.

**How is loss calculated?** Add refunds, reverse shipping, inspection and repair, then subtract recovered value.

**Why can a refund take many days?** Duration includes the decision, transport, inspection and refund stages. Rejections are excluded from the average.

**Why DirectQuery?** Desktop can request current view results without importing the whole dataset. Refresh after an intentional simulation.

**What does 20% mean?** It assumes the same proportional loss reduction across categories. It is a scenario, not a forecast.

**What is the most important limitation?** Olist has no observed return outcomes here. The cost assumptions and decisions cannot establish actual business losses.
