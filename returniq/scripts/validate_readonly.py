"""Read-only validation; outputs aggregate evidence, never customer records."""
import argparse, csv, hashlib, json, os
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import psycopg2
from psycopg2 import sql
ROOT=Path(__file__).resolve().parents[2]
def audit():
    result={'checked_at':datetime.now(timezone.utc).isoformat()}
    with psycopg2.connect(os.getenv('DATABASE_URL','postgresql://32kis@localhost:55432/returniq_demo'),connect_timeout=5) as c:
        c.set_session(readonly=True,isolation_level='REPEATABLE READ')
        with c.cursor() as q:
            def rows(s):
                q.execute(s)
                return [dict(zip([d.name for d in q.description],r)) for r in q.fetchall()]
            result['counts']=rows("SELECT (SELECT count(*) FROM core.orders) orders,(SELECT count(*) FROM core.order_items) items,(SELECT count(*) FROM sim_returns.v_active_cases) cases,(SELECT count(*) FROM sim_returns.return_cases WHERE archived_repeat) excluded_repeats,(SELECT count(*) FROM sim_returns.return_events) events")
            result['financial']=rows('SELECT * FROM sim_returns.v_financial_summary')
            result['duration']=rows("SELECT avg(extract(epoch from(refund_at-request_at))/3600.0) exact_hours, avg(extract(epoch from(date_trunc('hour',refund_at)-date_trunc('hour',request_at)))/3600.0) hour_boundaries, min(refund_at-request_at) minimum, max(refund_at-request_at) maximum FROM reporting.vw_return_case_fact WHERE decision='APPROVED' AND refund_at IS NOT NULL")
            result['scenarios']=rows("SELECT reduction_rate, net_return_loss baseline,round(net_return_loss*reduction_rate,2) savings,round(net_return_loss*(1-reduction_rate),2) remaining FROM reporting.vw_return_financial_summary CROSS JOIN reporting.vw_return_reduction_scenarios WHERE reduction_rate IN(0,.1,.2,.3) ORDER BY reduction_rate")
            result['quality']=rows("""SELECT
            (SELECT count(*)-count(distinct order_item_key) FROM reporting.vw_order_item_fact) duplicate_keys,
            (SELECT count(*) FROM reporting.vw_order_item_fact WHERE category_name_en IS NULL) missing_categories,
            (SELECT count(*) FROM sim_returns.return_cases WHERE decision='APPROVED' AND refund_at IS NULL) approved_missing_refund,
            (SELECT count(*) FROM sim_returns.return_cases WHERE decision='REJECTED' AND refund_amount>0) rejected_with_refund,
            (SELECT count(*) FROM sim_returns.return_cases r LEFT JOIN core.order_items i USING(order_id,order_item_id) WHERE i.order_id IS NULL) orphan_returns,
            (SELECT count(*) FROM sim_returns.return_events e JOIN sim_returns.return_cases r USING(return_case_id) WHERE (r.decision='REJECTED' AND e.event_type NOT IN('REQUESTED','REJECTED')) OR (r.decision='APPROVED' AND e.event_type='REJECTED')) incompatible_events,
            (SELECT net_return_loss-(total_refunds+reverse_logistics_cost+inspection_cost+repair_cost-recovered_value) FROM sim_returns.v_financial_summary) reconciliation_difference""")
            result['catalog']=rows("SELECT n.nspname schema,t.relname table_name,count(*) constraints FROM pg_constraint c JOIN pg_class t ON t.oid=c.conrelid JOIN pg_namespace n ON n.oid=t.relnamespace WHERE n.nspname IN('core','sim_returns') GROUP BY 1,2 ORDER BY 1,2")
            result['indexes']=rows("SELECT schemaname,tablename,indexname FROM pg_indexes WHERE schemaname IN('core','sim_returns')")
            result['triggers']=rows("SELECT event_object_schema,event_object_table,trigger_name,action_statement FROM information_schema.triggers WHERE trigger_schema='sim_returns'")
            result['roles']=rows("SELECT rolname,rolsuper,rolcreaterole,rolcreatedb,rolreplication,rolbypassrls FROM pg_roles WHERE rolname='returniq_bi'")
            result['view_permissions']=rows("SELECT table_name,privilege_type FROM information_schema.role_table_grants WHERE grantee='returniq_bi' ORDER BY 1,2")
            q.execute('SET LOCAL ROLE returniq_bi')
            result['bi_query']=rows("SELECT avg(refund_duration_hours) FROM reporting.vw_return_case_fact WHERE decision='APPROVED'")
            q.execute('RESET ROLE')
            result['fingerprints']={}
            q.execute("SELECT schemaname,tablename FROM pg_tables WHERE schemaname IN('raw_olist','staging','core','sim_returns') ORDER BY 1,2")
            tables=q.fetchall()
            for schema,table in tables:
                q.execute(sql.SQL("SELECT count(*),md5(coalesce(string_agg(h,'' ORDER BY h),'')) FROM (SELECT md5(row_to_json(t)::text) h FROM {}.{} t) s").format(sql.Identifier(schema),sql.Identifier(table)))
                count,digest=q.fetchone();result['fingerprints'][schema+'.'+table]={'rows':count,'md5':digest}
        c.rollback()
    result['csv_counts']={}
    for path in (ROOT/'data/raw').glob('*.csv'):
        with path.open(encoding='utf-8',newline='') as f: result['csv_counts'][path.name]=sum(1 for _ in csv.reader(f))-1
    from returniq.dashboard import app
    with app.test_client() as client:
        result['flask']={'home':client.get('/').status_code,'metrics':client.get('/api/metrics').status_code,'values':client.get('/api/metrics').get_json()}
    result['report_json_errors']=[]
    for path in (ROOT/'ReturnIQ-360.Report').rglob('*.json'):
        try: json.loads(path.read_text(encoding='utf-8-sig'))
        except Exception as e: result['report_json_errors'].append(str(path)+': '+str(e))
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
    r=audit();Path(a.output).write_text(json.dumps(r,indent=2,default=str),encoding='utf-8')
    print(json.dumps({k:v for k,v in r.items() if k not in ('fingerprints','catalog','indexes','triggers','view_permissions','flask')},indent=2,default=str))
