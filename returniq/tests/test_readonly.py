"""Read-only acceptance tests. Safe against the existing project database."""
import json, os, re, unittest
from pathlib import Path
from decimal import Decimal
import psycopg2
ROOT=Path(__file__).resolve().parents[2]
class ReadOnlyAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn=psycopg2.connect(os.getenv('DATABASE_URL','postgresql://32kis@localhost:55432/returniq_demo'),connect_timeout=5)
        cls.conn.set_session(readonly=True)
    @classmethod
    def tearDownClass(cls): cls.conn.rollback();cls.conn.close()
    def query(self,sql):
        with self.conn.cursor() as q:q.execute(sql);return q.fetchall()
    def test_preserved_counts(self):
        orders, items, cases, events, requested, reported = self.query("""
            SELECT (SELECT count(*) FROM core.orders),
                   (SELECT count(*) FROM core.order_items),
                   (SELECT count(*) FROM sim_returns.return_cases),
                   (SELECT count(*) FROM sim_returns.return_events),
                   (SELECT coalesce(sum(requested_events),0) FROM sim_returns.simulation_runs),
                   (SELECT count(*) FROM reporting.vw_return_case_fact)
        """)[0]
        self.assertEqual(orders,99441)
        self.assertEqual(items,112650)
        self.assertEqual(cases,330)
        self.assertEqual(events,2238)
        self.assertEqual(cases,requested)
        self.assertEqual(cases,reported)
    def test_financial_reconciliation(self):
        self.assertEqual(self.query("SELECT net_return_loss-(total_refunds+reverse_logistics_cost+inspection_cost+repair_cost-recovered_value) FROM sim_returns.v_financial_summary")[0][0],0)
    def test_refund_duration_source(self):
        a=self.query("SELECT avg(extract(epoch from(refund_at-request_at))/3600.0) FROM reporting.vw_return_case_fact WHERE decision='APPROVED'")[0][0]
        b=self.query("SELECT extract(epoch from average_refund_duration)/3600.0 FROM sim_returns.v_financial_summary")[0][0]
        if a is None:
            self.assertIsNone(b)
        else:
            self.assertLess(abs(a-b),Decimal('.000001'))
        view_average=self.query("SELECT avg(refund_duration_hours) FROM reporting.vw_return_case_fact WHERE decision='APPROVED'")[0][0]
        self.assertEqual(a,view_average)
        self.assertEqual(self.query("SELECT count(*) FROM reporting.vw_return_case_fact WHERE refund_duration_hours IS DISTINCT FROM extract(epoch from(refund_at-request_at))/3600.0")[0][0],0)
        self.assertEqual(self.query("SELECT count(*) FROM reporting.vw_return_case_fact WHERE refund_at IS NULL AND refund_duration_hours IS NOT NULL")[0][0],0)
    def test_standard_navigation_only(self):
        partitions=list((ROOT/'ReturnIQ-360.SemanticModel/definition/tables').glob('*.tmdl'))
        self.assertEqual(len(partitions),4)
        for p in partitions:
            source=p.read_text(encoding='utf-8-sig')
            self.assertNotIn('Value.NativeQuery',source)
            self.assertNotRegex(source,r'(?i)\bQuery\s*=')
            self.assertIn('mode: directQuery',source)
            self.assertIn('Source{[Schema = "reporting", Item = ',source)
    def test_scenarios(self):
        rows=self.query("SELECT reduction_rate,net_return_loss,net_return_loss*reduction_rate,net_return_loss*(1-reduction_rate) FROM reporting.vw_return_financial_summary CROSS JOIN reporting.vw_return_reduction_scenarios WHERE reduction_rate IN(0,.1,.2,.3)")
        self.assertEqual(len(rows),4)
        for rate,base,savings,remaining in rows:self.assertEqual(savings+remaining,base)
        self.assertEqual(self.query("SELECT count(*),min(reduction_rate),max(reduction_rate) FROM reporting.vw_return_reduction_scenarios")[0],(31,0,Decimal('.30')))
    def test_integrity(self):
        self.assertEqual(self.query("SELECT count(*) FROM sim_returns.return_cases r LEFT JOIN core.order_items i USING(order_id,order_item_id) WHERE i.order_id IS NULL")[0][0],0)
        self.assertEqual(self.query("SELECT count(*) FROM sim_returns.return_cases WHERE decision='REJECTED' AND refund_amount>0")[0][0],0)
    def test_staging_matches_core(self):
        for table in ['orders','order_items','customers','products','sellers','payments','reviews','geolocation']:
            # identifiers are from the fixed whitelist above
            self.assertEqual(self.query(f"SELECT count(*) FROM ((SELECT * FROM staging.{table} EXCEPT ALL SELECT * FROM core.{table}) UNION ALL (SELECT * FROM core.{table} EXCEPT ALL SELECT * FROM staging.{table})) differences")[0][0],0)
    def test_report_bindings_and_bounds(self):
        tables={}
        for p in (ROOT/'ReturnIQ-360.SemanticModel/definition/tables').glob('*.tmdl'):
            s=p.read_text(encoding='utf-8-sig')
            name=re.search(r"^table '([^']+)'",s)[1]
            tables[name]=set(re.findall(r"^\t(?:measure|column) (?:'([^']+)'|([^\s=]+))",s,re.M))
            tables[name]={a or b for a,b in tables[name]}
            self.assertIn('mode: directQuery',s)
        def walk(x):
            if isinstance(x,dict):
                for k,v in x.items():
                    if k in ('Column','Measure') and isinstance(v,dict) and 'Property' in v:
                        entity=v.get('Expression',{}).get('SourceRef',{}).get('Entity')
                        if entity:self.assertIn(v['Property'],tables[entity])
                    walk(v)
            elif isinstance(x,list):
                for item in x:walk(item)
        pages=list((ROOT/'ReturnIQ-360.Report/definition/pages').glob('*/page.json'))
        self.assertEqual(len(pages),6)
        for p in pages:
            page=json.loads(p.read_text())
            for f in p.parent.glob('visuals/*/visual.json'):
                obj=json.loads(f.read_text());walk(obj);pos=obj['position']
                self.assertLessEqual(pos['x']+pos['width'],page['width'])
                self.assertLessEqual(pos['y']+pos['height'],page['height'])
    def test_flask_reads(self):
        from returniq.dashboard import app
        with app.test_client() as c:
            self.assertEqual(c.get('/').status_code,200)
            response=c.get('/api/metrics')
            self.assertEqual(response.status_code,200)
            expected = self.query("""SELECT coalesce(sum(refund_amount+return_shipping_cost+
                inspection_cost+repair_cost-recovery_value),0) FROM sim_returns.return_cases
                WHERE decision='APPROVED'""")[0][0]
            self.assertEqual(Decimal(str(response.get_json()['net_return_loss'])), expected)
            self.assertEqual(response.get_json()['simulated_cases'],
                             self.query('SELECT count(*) FROM sim_returns.return_cases')[0][0])
if __name__=='__main__':unittest.main()

