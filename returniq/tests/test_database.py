import os
import unittest
import psycopg2
from returniq.scripts.simulate_returns import score

URL = os.getenv("DATABASE_URL", "postgresql://32kis@localhost:55432/returniq_demo")

class ReturnIQDatabaseTests(unittest.TestCase):
    def setUp(self):
        from urllib.parse import urlparse
        if not urlparse(URL).path.rsplit('/', 1)[-1].startswith('returniq_verify_'):
            self.skipTest('Fixture-writing tests require DATABASE_URL naming an isolated returniq_verify_ database.')
        self.conn = psycopg2.connect(URL); self.conn.autocommit = False
        self.cur = self.conn.cursor()
        self.cur.execute("INSERT INTO core.customers VALUES ('test-c','test-u',1000,'x','SP') ON CONFLICT DO NOTHING")
        self.cur.execute("INSERT INTO core.sellers VALUES ('test-s',2000,'y','RJ') ON CONFLICT DO NOTHING")
        self.cur.execute("INSERT INTO core.products VALUES ('test-p','teste','test',1000,1,1,1) ON CONFLICT DO NOTHING")
        self.cur.execute("INSERT INTO core.orders VALUES ('test-o','test-c','delivered',now(),now(),now(),now(),now()) ON CONFLICT DO NOTHING")
        self.cur.execute("INSERT INTO core.order_items VALUES ('test-o',1,'test-p','test-s',now(),100,10) ON CONFLICT DO NOTHING")
        self.cur.execute("INSERT INTO sim_returns.simulation_runs(seed,requested_events,note) VALUES (1,10,'test') RETURNING run_id")
        self.run = self.cur.fetchone()[0]
    def tearDown(self): self.conn.rollback(); self.conn.close()
    def test_financial_arithmetic_and_refund_uniqueness(self):
        self.cur.execute("SELECT net_return_loss FROM sim_returns.v_financial_summary")
        baseline = float(self.cur.fetchone()[0])
        self.cur.execute("""INSERT INTO sim_returns.return_cases(run_id,order_id,order_item_id,reason_code,request_at,decision,decision_at,refund_at,refund_amount,return_shipping_cost,inspection_cost,repair_cost,recovery_value) VALUES (%s,'test-o',1,'DAMAGED',now(), 'APPROVED',now(),now(),110,8,3,12,60)""",(self.run,))
        self.cur.execute("SELECT net_return_loss FROM sim_returns.v_financial_summary")
        self.assertEqual(float(self.cur.fetchone()[0]) - baseline, 73.0)
        with self.assertRaises(psycopg2.IntegrityError):
            self.cur.execute("INSERT INTO sim_returns.return_cases(run_id,order_id,order_item_id,reason_code,request_at,decision,decision_at) VALUES (%s,'test-o',1,'DAMAGED',now(),'REJECTED',now())",(self.run,))
    def test_lifecycle_event_is_unique(self):
        self.cur.execute("INSERT INTO sim_returns.return_cases(run_id,order_id,order_item_id,reason_code,request_at,decision,decision_at) VALUES (%s,'test-o',1,'DAMAGED',now(),'REJECTED',now()) RETURNING return_case_id",(self.run,)); case=self.cur.fetchone()[0]
        self.cur.execute("INSERT INTO sim_returns.return_events(return_case_id,event_type,occurred_at) VALUES (%s,'REQUESTED',now())",(case,))
        with self.assertRaises(psycopg2.IntegrityError): self.cur.execute("INSERT INTO sim_returns.return_events(return_case_id,event_type,occurred_at) VALUES (%s,'REQUESTED',now())",(case,))
    def test_rejected_case_cannot_be_refunded(self):
        self.cur.execute("INSERT INTO sim_returns.return_cases(run_id,order_id,order_item_id,reason_code,request_at,decision,decision_at) VALUES (%s,'test-o',1,'DAMAGED',now(),'REJECTED',now()) RETURNING return_case_id",(self.run,)); case=self.cur.fetchone()[0]
        with self.assertRaises(psycopg2.InternalError): self.cur.execute("INSERT INTO sim_returns.return_events(return_case_id,event_type,occurred_at) VALUES (%s,'REFUNDED',now())",(case,))
    def test_seed_scoring_is_repeatable(self):
        self.assertEqual(score(360,'order','item'), score(360,'order','item'))
        self.assertNotEqual(score(360,'order','item'), score(361,'order','item'))

if __name__ == '__main__': unittest.main()
