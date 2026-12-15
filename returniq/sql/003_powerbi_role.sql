-- Run only against returniq_demo on the isolated PostgreSQL instance (port 55432).
-- No password is set or stored here. Set it privately with: \password returniq_bi
DO 'BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = ''returniq_bi'') THEN
    CREATE ROLE returniq_bi LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
  END IF;
END';

ALTER ROLE returniq_bi NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS LOGIN;
REVOKE ALL PRIVILEGES ON DATABASE returniq_demo FROM returniq_bi;
GRANT CONNECT ON DATABASE returniq_demo TO returniq_bi;
REVOKE ALL ON SCHEMA reporting FROM returniq_bi;
GRANT USAGE ON SCHEMA reporting TO returniq_bi;
REVOKE ALL ON reporting.vw_order_item_fact, reporting.vw_return_case_fact,
  reporting.vw_return_financial_summary, reporting.vw_return_reduction_scenarios FROM returniq_bi;
GRANT SELECT ON reporting.vw_order_item_fact, reporting.vw_return_case_fact,
  reporting.vw_return_financial_summary, reporting.vw_return_reduction_scenarios TO returniq_bi;
