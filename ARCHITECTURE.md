# Architecture

## How information moves

1. Nine Olist or generated sample CSV files supply historical purchases, items, customers, sellers, products, reviews, payments, geography and category translations.
2. The Python importer copies them into raw_olist. PostgreSQL converts text in staging and builds typed core tables. The importer writes data. Only a fresh CSV or sample setup uses it.
3. Flask listens on loopback port 8081 or a free fallback. GET / serves controls and GET /api/metrics reads a single consistent financial summary and case counts. The POST simulation route calls the same Python engine as the command line. The locked reset route requires deliberate confirmation.
4. Each batch uses one transaction on the configured database port. It locks case writers, selects unused eligible items, writes one run, one case per item and a sequence of events per case. It verifies the batch count before commit. Errors roll back the transaction.
5. Reporting views expose item facts, case facts, a financial summary and a disconnected scenario selector. Power BI reads these views directly. Flask is unnecessary for viewing saved results.

## Why the keys matter

One order can have several items. An item is identified by order_id and order_item_id together. A case has a return_case_id. An event has a return_event_id. Joining events directly to costs would repeat each cost once per event. The financial view aggregates cases before any event detail is shown.

The historical item view has one row per item. Customer state and purchase month describe the original sale. Lifecycle times are simulated relative to historical delivery. A run's created_at records when the demonstration ran.

## Operation

The project-owned cluster stays under data/postgresql and listens on loopback. First startup loads a sample, CSVs or a trusted archive into an isolated temporary database, checks active and stored counts and financial totals, and only then renames it to returniq_demo. Subsequent startup verifies the existing records and reapplies only idempotent reporting/role setup; it never reimports or restores over existing data. The desktop role can read reporting views. The simulator uses a separate write-capable local connection. Runtime messages go to logs/portable-dashboard.log when started by the project script. A failed or timed-out response should be investigated with the latest run query before retrying.
