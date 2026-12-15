# ReturnIQ-360 Olist and returns foundation

Historical Olist source data is loaded only into `raw_olist`, `staging`, and `core`. `sim_returns` contains generated scenarios and must always be labelled simulated.

## Run

1. Apply `returniq/sql/001_olist_returns.sql` to the isolated database.
2. Download the Olist CSVs into `data/raw`; run `python returniq/scripts/import_olist.py`.
3. Generate exactly 10, 50, or 100 simulated requests: `python returniq/scripts/simulate_returns.py 10 --seed 360`.
4. Reset is locked by default. The old command-line reset switch was removed. Use the [current guide](../DEMO_GUIDE.md) for the live demonstration.

Metrics in `sim_returns.v_financial_summary` use delivered **items** as the return-rate denominator. Revenue is order-item price only (never payment rows), and each simulated item can have one refund per run. Net Return Loss = refund + return shipping + inspection + repair - recovery value.

## Power BI

The DirectQuery reporting contract is in `reporting`: order-item, simulated
return-case, and overall financial-summary views. Use the read-only
`returniq_bi` role exclusively for reporting. Setup instructions, model
relationships, and DAX measures are in `powerbi/README.md`,
`powerbi/relationships.md`, and `powerbi/measures.dax`.

`POWERBI_VALIDATION_REPORT.md` records the verified database acceptance values
and the current Power BI project-format limitation. Historical Olist records do
not contain observed returns; all lifecycle, cost, recovery, and return-risk
results from `sim_returns` must be labelled **Simulated**.
