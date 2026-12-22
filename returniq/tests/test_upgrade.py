"""Exercise the production migration on a disposable database, always rolling back."""
import os
import unittest
from pathlib import Path
from urllib.parse import urlparse

import psycopg2


class Upgrade(unittest.TestCase):
    def setUp(self):
        url = os.getenv("DATABASE_URL", "")
        if not urlparse(url).path.startswith("/returniq_verify_"):
            self.skipTest("Requires a disposable verification database")
        db = psycopg2.connect(url)
        self.addCleanup(db.close)
        self.addCleanup(db.rollback)
        self.assertTrue(db.info.dbname.startswith("returniq_verify_"))
        self.cur = db.cursor()

    def repeat(self):
        self.cur.execute("""
            WITH batch AS (
                INSERT INTO sim_returns.simulation_runs(seed,requested_events) VALUES (1,10)
                RETURNING run_id
            )
            INSERT INTO sim_returns.return_cases(
                run_id,order_id,order_item_id,reason_code,request_at,decision,decision_at)
            SELECT batch.run_id,order_id,order_item_id,'DAMAGED',now(),'REJECTED',now()
            FROM batch CROSS JOIN sim_returns.v_active_cases ORDER BY return_case_id LIMIT 10
        """)
        self.assertEqual(self.cur.rowcount, 10)

    def test_repeat_blocked_across_runs(self):
        with self.assertRaises(psycopg2.errors.UniqueViolation):
            self.repeat()

    def test_migration_preserves_history(self):
        self.cur.execute("SELECT count(*),sum(net_return_loss) FROM reporting.vw_return_case_fact")
        before = self.cur.fetchone()
        self.cur.execute("DROP INDEX sim_returns.ux_active_return_item")
        self.repeat()
        sql = Path(__file__).resolve().parents[1] / "sql" / "002_powerbi_views.sql"
        for _ in range(2):
            self.cur.execute(sql.read_text(encoding="utf-8"))
            self.cur.execute("SELECT count(*),sum(net_return_loss) FROM reporting.vw_return_case_fact")
            self.assertEqual(self.cur.fetchone(), before)
            self.cur.execute("SELECT sum(excluded_repeats) FROM reporting.vw_return_case_fact")
            self.assertGreaterEqual(self.cur.fetchone()[0], 10)
        with self.assertRaises(psycopg2.errors.CheckViolation):
            self.cur.execute("UPDATE sim_returns.return_cases SET archived_repeat = true WHERE NOT archived_repeat")
