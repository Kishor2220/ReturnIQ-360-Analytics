# ReturnIQ 360 learning progress

## Covered so far

- **SQL and PostgreSQL:** querying, roles, schemas, views, permissions, and database clients.
- **Keys and data modelling:** primary keys identify rows, foreign keys preserve valid links, and composite keys (`order_id`, `order_item_id`) identify an Olist line item.
- **Joins:** the reporting facts join order items to orders, customers, products, and simulated return cases without multiplying facts.
- **Olist:** historical Brazilian e-commerce source data; `customer_id` is an order-address identity while `customer_unique_id` identifies the underlying repeat customer.
- **Simulation and lifecycle:** deterministic simulated return requests proceed through decisions, receipt, inspection, disposition, recovery, and refund events. They never change historical Olist records.
- **Return costs and recovery:** net return loss is refund + reverse logistics + inspection + repair - recovery value.
- **Reverse logistics:** moving an approved return back from the customer is modelled as return shipping cost and timestamped events.
- **Timestamps:** purchase, delivery, request, decision, receipt, inspection, and refund timestamps support duration and delay analysis.
- **Risk analysis:** deterministic rules use delivery delay, review score, product weight, distance proxy, and category to choose plausible simulated scenarios.
- **Materialized views:** a stored query result that must be refreshed; contrast this with ReturnIQ's normal reporting views, which query current source data.
- **Docker:** a portable way to package a database/application runtime; the current ReturnIQ local PostgreSQL demo runs without Docker.
- **ETL and ELT:** ETL transforms before the target load; ELT loads first and transforms in SQL. This project uses raw/staging/core schemas then reporting views, largely an ELT pattern.

## Next learning topic

**Data cleaning and transformation:** profile nulls and duplicates, define business rules, preserve raw inputs, and build reproducible staging transformations before analytics.

After that: **Power BI semantic modelling and DAX validation**—relationship
filter direction, fact grain, filter-responsive measures, and scenario versus
forecast language.
