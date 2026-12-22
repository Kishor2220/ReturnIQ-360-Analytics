"""Integration tests require a separate restored returniq_verify_* database."""
import os
import re
import secrets
import socket
import unittest
from unittest.mock import patch
from urllib.parse import urlparse

import psycopg2

from returniq import dashboard
from returniq.scripts import simulate_returns as engine


def csrf_token(api):
    response = api.get('/')
    match = re.search(r'<meta name="csrf-token" content="([^"]+)"', response.get_data(as_text=True))
    if not match:
        raise AssertionError('Dashboard did not provide a CSRF token.')
    return match.group(1)


def request_headers(token):
    headers = {'X-CSRF-Token': token, 'X-ReturnIQ': 'demo'}
    return headers


def metrics_connection(row):
    class MetricsCursor:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def execute(self, query):
            pass
        def fetchone(self):
            return row

    class MetricsConnection:
        def set_session(self, **kwargs):
            pass
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def cursor(self):
            return MetricsCursor()
        def close(self):
            pass

    return MetricsConnection()


class DashboardSafety(unittest.TestCase):
    def test_reset_dialog_shows_case_run_and_event_counts(self):
        with dashboard.app.test_client() as api:
            response = api.get('/')
        html = response.get_data(as_text=True)
        self.assertIn('Simulate 10', html)
        self.assertIn('Simulate 50', html)
        self.assertIn('Simulate 100', html)
        self.assertIn('metrics.simulated_cases', html)
        self.assertIn('metrics.simulated_runs', html)
        self.assertIn('metrics.simulated_events', html)
        self.assertIn("if(answer==='RESET')", html)

    def test_reset_is_disabled_by_default_and_local_target_only(self):
        with patch.dict(os.environ, RETURNIQ_ALLOW_RESET='0'):
            self.assertFalse(dashboard._reset_enabled())
        with patch.dict(os.environ, RETURNIQ_ALLOW_RESET='1'):
            with patch.object(dashboard, 'URL', 'postgresql://32kis@127.0.0.1:55432/returniq_demo'):
                self.assertTrue(dashboard._reset_enabled())
            with patch.object(dashboard, 'URL', 'postgresql://32kis@example.com:55432/returniq_demo'):
                self.assertFalse(dashboard._reset_enabled())
            with patch.object(dashboard, 'URL', 'postgresql://32kis@127.0.0.1:5432/returniq_demo'):
                self.assertFalse(dashboard._reset_enabled())
            with patch.object(dashboard, 'URL', 'postgresql://other@127.0.0.1:55432/returniq_demo'):
                self.assertFalse(dashboard._reset_enabled())
            with patch.object(dashboard, 'URL', 'postgresql://32kis@127.0.0.1:55432/other_db'):
                self.assertFalse(dashboard._reset_enabled())

    def test_reset_endpoint_stays_disabled_without_opt_in(self):
        target = 'postgresql://32kis@127.0.0.1:55432/returniq_demo'
        with patch.dict(os.environ, RETURNIQ_ALLOW_RESET='0'), \
             patch.object(dashboard, 'URL', target), \
             patch.object(engine, 'execute') as execute, dashboard.app.test_client() as api:
            token = csrf_token(api)
            response = api.post('/api/reset', json={
                'confirmation': 'RESET',
                'expected_counts': {'runs': 1, 'cases': 10, 'events': 62},
            }, headers=request_headers(token))
            self.assertEqual(response.status_code, 403)
            execute.assert_not_called()

    def test_csrf_required_for_post_routes(self):
        with dashboard.app.test_client() as api:
            token = csrf_token(api)
            response = api.post('/api/reset', json={'confirmation': 'RESET'})
            self.assertEqual(response.status_code, 403)
            self.assertEqual(api.post('/api/simulate/1', headers=request_headers(token)).status_code, 400)

    def test_valid_and_invalid_csrf_tokens(self):
        with patch.object(engine, 'execute', return_value='added 10 cases'), \
             dashboard.app.test_client() as api:
            token = csrf_token(api)
            valid = api.post('/api/simulate/10', headers=request_headers(token))
            self.assertEqual(valid.status_code, 200)
            self.assertEqual(valid.get_data(as_text=True), 'added 10 cases')
            invalid = api.post('/api/simulate/10', headers=request_headers('invalid-token'))
            self.assertEqual(invalid.status_code, 403)
            self.assertEqual(invalid.get_data(as_text=True), 'CSRF validation failed.')

    def test_metrics_does_not_expose_reset_token(self):
        row = ({'returned_items': 0, 'reset_token': 'private-marker'}, 0, 0, 0, 0)
        with patch.object(dashboard, '_reset_enabled', return_value=True), \
             patch.object(dashboard.psycopg2, 'connect', return_value=metrics_connection(row)), \
             dashboard.app.test_client() as api:
            token = csrf_token(api)
            cookie = api.get_cookie('returniq_reset', path='/api/reset')
            self.assertTrue(cookie.http_only)
            self.assertEqual(cookie.same_site, 'Strict')
            response = api.get('/api/metrics')
            self.assertEqual(response.status_code, 200)
            self.assertNotIn('reset_token', response.get_json())
            self.assertNotIn(b'reset_token', response.data)
            self.assertNotIn('X-CSRF-Token', response.headers)
            self.assertNotIn('Set-Cookie', response.headers)
            self.assertNotIn(b'private-marker', response.data)
            with patch.object(engine, 'execute', return_value='simulated') as execute:
                for size in (10, 50, 100):
                    post = api.post(f'/api/simulate/{size}', headers=request_headers(token))
                    self.assertEqual(post.status_code, 200)
                    execute.assert_called_with(dashboard.URL, engine.simulate, size)

    def test_cross_session_rejected_before_writes_and_reset_is_single_use(self):
        with patch.object(dashboard, '_reset_enabled', return_value=True), \
             patch.object(engine, 'execute', return_value='ok') as execute, \
             dashboard.app.test_client() as api:
            token = csrf_token(api)
            other = csrf_token(dashboard.app.test_client())
            body = {'confirmation': 'RESET', 'expected_counts': {'runs': 1, 'cases': 10, 'events': 62}}
            for path in ('/api/reset', '/api/simulate/10'):
                for invalid in ('', other, 'é'):
                    self.assertEqual(api.post(path, json=body, headers=request_headers(invalid)).status_code, 403)
            execute.assert_not_called()
            self.assertEqual(api.post('/api/reset', json=body, headers=request_headers(token)).status_code, 200)
            self.assertEqual(api.post('/api/reset', json=body, headers=request_headers(token)).status_code, 409)
            execute.assert_called_once_with(dashboard.URL, engine.reset, 'RESET', body['expected_counts'])

    def test_reset_cancelled_or_missing_confirmation_does_not_execute(self):
        with patch.object(dashboard, '_reset_enabled', return_value=True), \
             patch.dict(os.environ, RETURNIQ_ALLOW_RESET='1'), \
             patch.object(engine, 'execute') as execute, dashboard.app.test_client() as api:
            token = csrf_token(api)
            reset_token = secrets.token_urlsafe(24)
            with api.session_transaction() as state:
                state['reset_token'] = reset_token
            api.set_cookie('returniq_reset', reset_token, path='/api/reset')
            response = api.post('/api/reset', json={'confirmation': None},
                                headers=request_headers(token))
            self.assertEqual(response.status_code, 400)
            execute.assert_not_called()

    def test_incorrect_confirmation_does_not_execute(self):
        with patch.object(dashboard, '_reset_enabled', return_value=True), \
             patch.dict(os.environ, RETURNIQ_ALLOW_RESET='1'), \
             patch.object(engine, 'execute') as execute, dashboard.app.test_client() as api:
            token = csrf_token(api)
            response = api.post('/api/reset', json={
                'confirmation': 'RESET 10',
                'expected_counts': {'runs': 1, 'cases': 10, 'events': 62},
            }, headers=request_headers(token))
            self.assertEqual(response.status_code, 409)
            execute.assert_not_called()

    def test_no_database_details_in_response(self):
        with patch.object(engine, 'execute', side_effect=psycopg2.Error('private detail')), \
             dashboard.app.test_client() as api:
            token = csrf_token(api)
            r = api.post('/api/simulate/10', headers=request_headers(token))
            self.assertEqual(r.status_code, 503)
            self.assertNotIn(b'private detail', r.data)

    def test_metrics_reports_reset_enabled_only_when_allowed(self):
        row = ({'returned_items': 17}, 20, 3, 2, 142)
        with patch.object(dashboard, 'URL', 'postgresql://32kis@127.0.0.1:55432/returniq_demo'), \
             patch.object(dashboard.psycopg2, 'connect', return_value=metrics_connection(row)), \
             dashboard.app.test_client() as api:
            with patch.dict(os.environ, RETURNIQ_ALLOW_RESET='1'):
                html = api.get('/').get_data(as_text=True)
                self.assertIn("document.querySelector('#clear').disabled=!metrics.reset_enabled", html)
                data = api.get('/api/metrics').get_json()
                self.assertTrue(data['reset_enabled'])
            with patch.dict(os.environ, RETURNIQ_ALLOW_RESET='0'):
                data = api.get('/api/metrics').get_json()
                self.assertFalse(data['reset_enabled'])

    def test_exclusive_server_rejects_occupied_port(self):
        occupant = socket.socket()
        self.addCleanup(occupant.close)
        occupant.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        occupant.bind(('127.0.0.1', 0))
        port = occupant.getsockname()[1]
        occupant.listen(1)
        with self.assertRaises(SystemExit) as cm:
            dashboard._ExclusiveWSGIServer('127.0.0.1', port, dashboard.app)
        self.assertEqual(cm.exception.code, 1)

    def test_reset_mocked_deletes_only_simulation_tables_and_verifies_target(self):
        class FakeResetCursor:
            def __init__(self, target):
                self.target = target
                self.queries = []
                self.deleted = False
                self.rowcount = 0
                self._next = None

            def execute(self, sql, params=None):
                normalized = ' '.join(sql.split())
                self.queries.append(normalized)
                if 'SELECT current_database()' in normalized:
                    self._next = self.target
                elif 'pg_try_advisory_xact_lock' in normalized:
                    self._next = (True,)
                elif 'FROM pg_constraint' in normalized:
                    self._next = [
                        ('sim_returns.return_cases', 'sim_returns.simulation_runs', 'c'),
                        ('sim_returns.return_events', 'sim_returns.return_cases', 'c'),
                    ]
                elif 'SELECT (SELECT count(*) FROM sim_returns.simulation_runs)' in normalized:
                    self._next = (0, 0, 0) if self.deleted else (2, 20, 142)
                elif normalized == 'DELETE FROM sim_returns.return_events':
                    self.rowcount = 142
                    self.deleted = True
                elif normalized == 'DELETE FROM sim_returns.return_cases':
                    self.rowcount = 20
                elif normalized == 'DELETE FROM sim_returns.simulation_runs':
                    self.rowcount = 2

            def fetchone(self):
                return self._next

            def fetchall(self):
                return self._next

        cur = FakeResetCursor(('returniq_demo', '32kis', '127.0.0.1', 55432))
        with patch.dict(os.environ, RETURNIQ_ALLOW_RESET='1'):
            message = engine.reset(cur, 'RESET', {'runs': 2, 'cases': 20, 'events': 142})
        self.assertIn('deleted 20 cases, 2 runs, and 142 lifecycle events', message)
        deletes = [q for q in cur.queries if q.startswith('DELETE ')]
        self.assertEqual(deletes, [
            'DELETE FROM sim_returns.return_events',
            'DELETE FROM sim_returns.return_cases',
            'DELETE FROM sim_returns.simulation_runs',
        ])

        bad_user_cur = FakeResetCursor(('returniq_demo', 'other', '127.0.0.1', 55432))
        with patch.dict(os.environ, RETURNIQ_ALLOW_RESET='1'), self.assertRaises(engine.SimulationError):
            engine.reset(bad_user_cur, 'RESET', {'runs': 2, 'cases': 20, 'events': 142})


class SimulationIntegration(unittest.TestCase):
    def setUp(self):
        url = os.environ.get('DATABASE_URL', '')
        if not urlparse(url).path.startswith('/returniq_verify_'):
            self.skipTest('Requires an isolated verification database')
        self.conn = psycopg2.connect(url)
        self.addCleanup(self.conn.close)
        self.addCleanup(self.conn.rollback)
        self.assertTrue(self.conn.info.dbname.startswith('returniq_verify_'))
        self.cur = self.conn.cursor()
        self.cur.execute('SET LOCAL max_parallel_workers_per_gather=0')

    def one(self, sql):
        self.cur.execute(sql)
        return self.cur.fetchone()

    def simulation_counts(self):
        return self.one("""
            SELECT (SELECT count(*) FROM sim_returns.simulation_runs),
                   (SELECT count(*) FROM sim_returns.return_cases),
                   (SELECT count(*) FROM sim_returns.return_events)
        """)

    def expected_database_identity(self):
        url = urlparse(os.environ['DATABASE_URL'])
        return (self.conn.info.dbname, self.conn.info.user, '127.0.0.1', url.port)

    def historical_fingerprint(self, table):
        allowed = {'core.orders', 'core.order_items', 'raw_olist.orders', 'raw_olist.order_items'}
        if table not in allowed:
            raise AssertionError(f'Unexpected historical table: {table}')
        self.cur.execute(f"""SELECT count(*), md5(coalesce(string_agg(h,'' ORDER BY h),''))
            FROM (SELECT md5(row_to_json(t)::text) h FROM {table} t) rows""")
        return self.cur.fetchone()

    def test_reset_rejects_non_demo_database(self):
        before = self.one('SELECT count(*) FROM sim_returns.return_cases')[0]
        runs, _, events = self.simulation_counts()
        with patch.dict(os.environ, RETURNIQ_ALLOW_RESET='1'):
            with self.assertRaises(engine.SimulationError):
                engine.reset(self.cur, 'RESET', {'runs': runs, 'cases': before, 'events': events})
        self.assertEqual(self.one('SELECT count(*) FROM sim_returns.return_cases')[0], before)

    def test_reset_rolls_back_when_transaction_fails(self):
        counts = {
            'runs': self.one('SELECT count(*) FROM sim_returns.simulation_runs')[0],
            'cases': self.one('SELECT count(*) FROM sim_returns.return_cases')[0],
            'events': self.one('SELECT count(*) FROM sim_returns.return_events')[0],
        }

        def verify_isolated_target(cur):
            cur.execute("SELECT current_database(), host(inet_server_addr()), inet_server_port()")
            database, address, port = cur.fetchone()
            self.assertTrue(database.startswith('returniq_verify_'))
            self.assertEqual((address, port), ('127.0.0.1', urlparse(os.environ['DATABASE_URL']).port))

        def fail_after_reset(cur, confirmation, expected_counts):
            engine.reset(cur, confirmation, expected_counts)
            raise RuntimeError('controlled transaction failure')

        with patch.dict(os.environ, RETURNIQ_ALLOW_RESET='1'), \
             patch.object(engine, 'verify_reset_target', side_effect=verify_isolated_target), \
             self.assertRaisesRegex(RuntimeError, 'controlled transaction failure'):
            engine.execute(os.environ['DATABASE_URL'], fail_after_reset, 'RESET', counts)

        self.assertEqual(self.one('SELECT count(*) FROM sim_returns.simulation_runs')[0], counts['runs'])
        self.assertEqual(self.one('SELECT count(*) FROM sim_returns.return_cases')[0], counts['cases'])
        self.assertEqual(self.one('SELECT count(*) FROM sim_returns.return_events')[0], counts['events'])

    def test_reset_endpoint_success_refreshes_metrics_and_preserves_history(self):
        historical_before = {
            table: self.historical_fingerprint(table)
            for table in ('core.orders', 'core.order_items', 'raw_olist.orders', 'raw_olist.order_items')
        }
        costs_before = self.one('SELECT row_to_json(p)::text FROM sim_returns.cost_parameters p')[0]
        reset_calls = []

        def verify_isolated_target(cur):
            cur.execute("SELECT current_database(), current_user, host(inet_server_addr()), inet_server_port()")
            self.assertEqual(cur.fetchone(), self.expected_database_identity())
            self.assertTrue(self.conn.info.dbname.startswith('returniq_verify_'))

        def execute_in_rollback_transaction(url, operation, *args):
            self.assertTrue(self.conn.info.dbname.startswith('returniq_verify_'))
            reset_calls.append(operation)
            return operation(self.cur, *args)

        class BorrowedConnection:
            def set_session(self, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_value, traceback):
                return False

            def cursor(self):
                return self_connection.cursor()

            def close(self):
                pass

        self_connection = self.conn

        def connect_to_test_transaction(*args, **kwargs):
            return BorrowedConnection()

        with patch.dict(os.environ, RETURNIQ_ALLOW_RESET='1'), \
             patch.object(dashboard, '_reset_enabled', return_value=True), \
             patch.object(engine, 'verify_reset_target', side_effect=verify_isolated_target), \
             patch.object(engine, 'execute', side_effect=execute_in_rollback_transaction), \
             patch.object(dashboard.psycopg2, 'connect', side_effect=connect_to_test_transaction), \
             dashboard.app.test_client() as api:
            csrf = csrf_token(api)
            before = api.get('/api/metrics').get_json()
            self.assertEqual((before['simulated_runs'], before['simulated_cases'], before['simulated_events']),
                             self.simulation_counts())
            response = api.post('/api/reset', json={
                'confirmation': 'RESET',
                'expected_counts': {
                    'runs': before['simulated_runs'],
                    'cases': before['simulated_cases'],
                    'events': before['simulated_events'],
                },
            }, headers=request_headers(csrf))
            self.assertEqual(response.status_code, 200, response.data)
            self.assertIn(
                f"deleted {before['simulated_cases']} cases, {before['simulated_runs']} runs, "
                f"and {before['simulated_events']} lifecycle events".encode(),
                response.data,
            )
            self.assertEqual(self.one('SELECT count(*) FROM sim_returns.simulation_runs')[0], 0)
            self.assertEqual(self.one('SELECT count(*) FROM sim_returns.return_cases')[0], 0)
            self.assertEqual(self.one('SELECT count(*) FROM sim_returns.return_events')[0], 0)
            duplicate = api.post('/api/reset', json={
                'confirmation': 'RESET',
                'expected_counts': {
                    'runs': before['simulated_runs'],
                    'cases': before['simulated_cases'],
                    'events': before['simulated_events'],
                },
            }, headers=request_headers(csrf))
            self.assertEqual(duplicate.status_code, 409)
            self.assertEqual(len(reset_calls), 1)
            refreshed = api.get('/api/metrics').get_json()
            self.assertEqual((refreshed['simulated_runs'], refreshed['simulated_cases'],
                              refreshed['simulated_events']), (0, 0, 0))

        for table, fingerprint in historical_before.items():
            self.assertEqual(self.historical_fingerprint(table), fingerprint)
        self.assertEqual(self.one('SELECT row_to_json(p)::text FROM sim_returns.cost_parameters p')[0],
                         costs_before)

    def test_reset_database_failure_is_sanitized(self):
        with patch.dict(os.environ, RETURNIQ_ALLOW_RESET='1'), \
             patch.object(dashboard, '_reset_enabled', return_value=True), \
             patch.object(engine, 'execute', side_effect=psycopg2.OperationalError('private database detail')), \
             dashboard.app.test_client() as api:
            csrf = csrf_token(api)
            reset_token = secrets.token_urlsafe(24)
            with api.session_transaction() as state:
                state['reset_token'] = reset_token
            api.set_cookie('returniq_reset', reset_token, path='/api/reset')
            runs, cases, events = self.simulation_counts()
            response = api.post('/api/reset', json={
                'confirmation': 'RESET',
                'expected_counts': {'runs': runs, 'cases': cases, 'events': events},
            }, headers=request_headers(csrf))
            self.assertEqual(response.status_code, 503)
            self.assertNotIn(b'private database detail', response.data)

    def test_reset_rejects_active_simulation_writer(self):
        engine.select_items(self.cur, 10, 360)
        other = psycopg2.connect(os.environ['DATABASE_URL'])
        self.addCleanup(other.close)
        with patch.dict(os.environ, RETURNIQ_ALLOW_RESET='1'), \
             patch.object(engine, 'verify_reset_target', return_value=None):
            runs, cases, events = self.simulation_counts()
            with other.cursor() as cur, self.assertRaises(engine.SimulationError):
                engine.reset(cur, 'RESET', {'runs': runs, 'cases': cases, 'events': events})
            other.rollback()

    def test_selection_and_concurrency_guard(self):
        first = engine.select_items(self.cur, 10, 360)
        self.assertEqual(first, engine.select_items(self.cur, 10, 360))
        self.assertNotEqual(first, engine.select_items(self.cur, 10, 361))
        other = psycopg2.connect(os.environ['DATABASE_URL'])
        self.addCleanup(other.close)
        with other, other.cursor() as cur:
            cur.execute("SET LOCAL lock_timeout='300ms'")
            with self.assertRaises(psycopg2.errors.LockNotAvailable):
                engine.select_items(cur, 10, 360)
            other.rollback()

    def test_flask_batches_views_and_lifecycle(self):
        # Use one rollback-only connection across requests, avoiding persistent fixture rows.
        def transaction(url, operation, *args):
            return operation(self.cur, *args)
        self.cur.execute("CREATE TEMP TABLE prior AS SELECT order_id,order_item_id FROM sim_returns.return_cases")
        start = self.one("SELECT coalesce(max(return_case_id),0) FROM sim_returns.return_cases")[0]
        with patch.object(engine, 'execute', transaction), dashboard.app.test_client() as api:
            headers = request_headers(csrf_token(api))
            for size in (10, 50, 100):
                r = api.post(f'/api/simulate/{size}', headers=headers)
                self.assertEqual(r.status_code, 200, r.data)
                self.assertIn(f'added {size} cases', r.get_data(as_text=True))
                self.assertEqual(self.one("""SELECT count(*) FROM reporting.vw_return_case_fact
                    WHERE run_id=(SELECT max(run_id) FROM sim_returns.simulation_runs)""")[0], size)
        self.cur.execute("CREATE TEMP VIEW batch AS SELECT * FROM sim_returns.return_cases WHERE return_case_id>%s", (start,))
        self.assertEqual(self.one("SELECT count(*),count(distinct (order_id,order_item_id)) FROM batch"), (160,160))
        self.assertEqual(self.one("SELECT count(*) FROM batch JOIN prior USING(order_id,order_item_id)")[0], 0)
        self.assertEqual(self.one("""SELECT count(*) FROM batch b JOIN core.v_eligible_return_items i USING(order_id,order_item_id)
            WHERE b.request_at<=i.delivered_at OR b.decision_at<=b.request_at
               OR (b.reason_code='LATE_DELIVERY' AND coalesce(i.delivery_delay_days,0)<=0)
               OR (b.decision='APPROVED' AND (b.refund_amount<>i.price+i.freight_value OR
                  (b.received_at>b.decision_at AND b.inspected_at>b.received_at AND b.refund_at>b.inspected_at) IS NOT TRUE))
               OR (b.decision='REJECTED' AND (b.refund_at IS NOT NULL OR b.refund_amount<>0))""")[0], 0)
        self.assertEqual(self.one("""SELECT count(*) FROM batch b WHERE
            (SELECT array_agg(event_type ORDER BY occurred_at,return_event_id)
             FROM sim_returns.return_events WHERE return_case_id=b.return_case_id)
            IS DISTINCT FROM CASE WHEN b.decision='APPROVED' THEN ARRAY['REQUESTED','APPROVED','LABEL_CREATED',
            'IN_TRANSIT','RECEIVED','INSPECTED','DISPOSITIONED','REFUNDED'] ELSE ARRAY['REQUESTED','REJECTED'] END""")[0], 0)
        self.assertEqual(self.one("""SELECT sum(refund_amount+return_shipping_cost+inspection_cost+repair_cost-recovery_value)
            FROM sim_returns.v_active_cases"""), self.one("SELECT net_return_loss FROM reporting.vw_return_financial_summary"))

    def test_no_partial_batch(self):
        before = self.one("SELECT count(*) FROM sim_returns.simulation_runs")
        self.cur.execute('SAVEPOINT batch_start')
        original = engine.record_case
        def fail(*args):
            original(*args)
            raise RuntimeError('controlled failure')
        with patch.object(engine, 'record_case', fail), self.assertRaises(RuntimeError):
            engine.simulate(self.cur, 10)
        self.cur.execute('ROLLBACK TO batch_start')
        self.assertEqual(self.one("SELECT count(*) FROM sim_returns.simulation_runs"), before)

    def test_insufficient_and_reset_rejection(self):
        before = self.one('SELECT count(*) FROM sim_returns.return_cases')
        with self.assertRaises(engine.SimulationError):
            engine.select_items(self.cur, 200000, 360)
        with patch.dict(os.environ, RETURNIQ_ALLOW_RESET='1'), self.assertRaises(engine.SimulationError):
            engine.reset(self.cur, 'WRONG', {})
        self.assertEqual(self.one('SELECT count(*) FROM sim_returns.return_cases'), before)
