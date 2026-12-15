"""Simulate rule-based returns on unused historical items in one transaction."""
import argparse
import hashlib
import os
from contextlib import closing
from datetime import timedelta
from decimal import Decimal

import psycopg2


DEFAULT_URL = "postgresql://32kis@127.0.0.1:55432/returniq_demo"


class SimulationError(ValueError):
    """Safe validation message for the dashboard."""


def score(seed, *parts):
    key = "|".join(map(str, (seed, *parts)))
    return int(hashlib.sha256(key.encode()).hexdigest()[:8], 16)


def select_items(cur, count, seed):
    # Read committed + a separate lock statement gives waiting requests a fresh snapshot.
    # Readers (including DirectQuery) can still use the case table.
    cur.execute("LOCK TABLE sim_returns.return_cases IN SHARE ROW EXCLUSIVE MODE")
    cur.execute("""
        SELECT i.order_id, i.order_item_id, i.price, i.freight_value, i.weight_g,
               i.shipping_distance_proxy, i.delivery_delay_days, i.review_score,
               i.category_name_en, i.delivered_at
        FROM core.v_eligible_return_items AS i
        WHERE NOT EXISTS (
            SELECT 1 FROM sim_returns.return_cases AS r
            WHERE (r.order_id, r.order_item_id) = (i.order_id, i.order_item_id)
        )
        ORDER BY md5(%s || i.order_id || ':' || i.order_item_id), i.order_id, i.order_item_id
        LIMIT %s
    """, (str(seed), count))
    rows = cur.fetchall()
    if len(rows) != count:
        raise SimulationError(f"Requested {count} cases, only {len(rows)} unused eligible items remain. No cases added.")
    return rows


def record_case(cur, run, seed, row, cp):
    order, item, price, freight, weight, distance, delay, rating, category, delivered = row
    h = score(seed, order, item)
    reasons = ('DAMAGED', 'NOT_AS_DESCRIBED', 'LATE_DELIVERY', 'BUYER_REMORSE', 'WRONG_ITEM')
    risk = min(35, max(float(delay or 0), 0) * 4 + (5 - int(rating)) * 3
               + (5 if weight > 5000 else 0) + (4 if distance > 10000 else 0)
               + (3 if category in ('furniture_decor', 'electronics') else 0))
    reason = reasons[h % len(reasons)]
    if (delay or 0) > 0 and h % 100 < 55:
        reason = 'LATE_DELIVERY'
    elif rating <= 2:
        reason = 'NOT_AS_DESCRIBED'
    elif reason == 'LATE_DELIVERY' and (delay or 0) <= 0:
        reason = 'BUYER_REMORSE'
    approved = h % 100 < 82 + risk / 2
    decision = 'APPROVED' if approved else 'REJECTED'
    request = delivered + timedelta(days=1 + h % 21)
    decided = request + timedelta(days=1 + h % 3)
    refund = shipping = inspection = repair = recovery = 0
    received = inspected = refunded = disposition = None
    events = [('REQUESTED', request), (decision, decided)]
    if approved:
        received = decided + timedelta(days=2 + h % 6)
        inspected = received + timedelta(days=1)
        refunded = inspected + timedelta(days=1 + h % 4)
        disposition = ('RESTOCK', 'OPEN_BOX', 'REPAIR', 'DISCARD')[h % 4]
        refund = price + freight
        shipping = cp[0] + distance * cp[1] + weight / Decimal('1000') * Decimal('.08')
        inspection = cp[2]
        repair = cp[3] if disposition == 'REPAIR' else 0
        recovery = price * cp[4 + h % 4]
        events.extend([('LABEL_CREATED', decided), ('IN_TRANSIT', decided + timedelta(days=1)),
                       ('RECEIVED', received), ('INSPECTED', inspected),
                       ('DISPOSITIONED', inspected), ('REFUNDED', refunded)])
    cur.execute("""
        INSERT INTO sim_returns.return_cases
        (run_id, order_id, order_item_id, reason_code, request_at, decision, decision_at,
         received_at, inspected_at, disposition, refund_at, refund_amount, return_shipping_cost,
         inspection_cost, repair_cost, recovery_value)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        RETURNING return_case_id
    """, (run, order, item, reason, request, decision, decided, received, inspected,
          disposition, refunded, refund, shipping, inspection, repair, recovery))
    case_id = cur.fetchone()[0]
    cur.executemany("""
        INSERT INTO sim_returns.return_events(return_case_id, event_type, occurred_at)
        VALUES (%s, %s, %s)
    """, [(case_id, kind, at) for kind, at in events])


def simulate(cur, count, seed=360):
    if count not in (10, 50, 100):
        raise SimulationError("Choose 10, 50 or 100 cases.")
    rows = select_items(cur, count, seed)
    cur.execute("""
        SELECT reverse_base_cost, reverse_cost_per_distance_unit, inspection_cost,
               repair_cost, restock_recovery_rate, open_box_recovery_rate,
               repaired_recovery_rate, discard_recovery_rate
        FROM sim_returns.cost_parameters WHERE parameter_set_id = 1
    """)
    cp = cur.fetchone()
    if not cp:
        raise SimulationError("Missing cost parameters. No cases added.")
    cur.execute("""
        INSERT INTO sim_returns.simulation_runs(seed, requested_events, note)
        VALUES (%s, %s, 'Rule-based simulation, not observed Olist returns') RETURNING run_id
    """, (seed, count))
    run = cur.fetchone()[0]
    for row in rows:
        record_case(cur, run, seed, row, cp)
    cur.execute("""
        SELECT count(*), count(*) FILTER (WHERE decision='APPROVED'),
               sum(refund_amount), sum(net_return_loss)
        FROM reporting.vw_return_case_fact WHERE run_id=%s
    """, (run,))
    actual, approved, refunds, loss = cur.fetchone()
    if actual != count:
        raise SimulationError("Reporting count mismatch. Batch rolled back.")
    return (f"Run {run} added {actual} cases ({approved} approved, {actual-approved} rejected). "
            f"Batch refunds R$ {refunds:.2f}, net loss R$ {loss:.2f}.")


def verify_reset_target(cur):
    cur.execute("""
        SELECT current_database(), current_user, host(inet_server_addr()), inet_server_port()
    """)
    database, user, address, port = cur.fetchone()
    if (database, user, address, port) != ("returniq_demo", "32kis", "127.0.0.1", 55432):
        raise SimulationError("Reset is restricted to 32kis@returniq_demo on 127.0.0.1:55432.")


def reset(cur, confirmation, expected_counts):
    if os.getenv('RETURNIQ_ALLOW_RESET') != '1':
        raise SimulationError("Reset is locked. No data changed.")
    if confirmation != "RESET":
        raise SimulationError("Type RESET exactly to confirm. No data changed.")
    if (not isinstance(expected_counts, dict)
            or set(expected_counts) != {"runs", "cases", "events"}
            or any(type(value) is not int or value < 0 for value in expected_counts.values())):
        raise SimulationError("Reset counts are invalid. Refresh the dashboard and try again.")

    verify_reset_target(cur)
    cur.execute("SELECT pg_try_advisory_xact_lock(360, 1)")
    if not cur.fetchone()[0]:
        raise SimulationError("Another reset is already in progress. No data changed.")

    try:
        # Match the simulator's case-first lock order and reject active writers.
        cur.execute("""LOCK TABLE sim_returns.return_cases
                       IN SHARE ROW EXCLUSIVE MODE NOWAIT""")
        cur.execute("""LOCK TABLE sim_returns.simulation_runs, sim_returns.return_events
                       IN SHARE ROW EXCLUSIVE MODE NOWAIT""")
    except psycopg2.errors.LockNotAvailable as error:
        raise SimulationError("A simulation or reset is in progress. No data changed.") from error

    cur.execute("""
        SELECT conrelid::regclass::text, confrelid::regclass::text, confdeltype::text
        FROM pg_constraint
        WHERE contype = 'f'
          AND confrelid IN ('sim_returns.simulation_runs'::regclass,
                            'sim_returns.return_cases'::regclass,
                            'sim_returns.return_events'::regclass)
        ORDER BY conrelid::regclass::text
    """)
    foreign_keys = set(cur.fetchall())
    expected_foreign_keys = {
        ("sim_returns.return_cases", "sim_returns.simulation_runs", "c"),
        ("sim_returns.return_events", "sim_returns.return_cases", "c"),
    }
    if foreign_keys != expected_foreign_keys:
        raise SimulationError("Reset is blocked because simulation table dependencies changed.")

    cur.execute("""
        SELECT (SELECT count(*) FROM sim_returns.simulation_runs),
               (SELECT count(*) FROM sim_returns.return_cases),
               (SELECT count(*) FROM sim_returns.return_events)
    """)
    runs, cases, events = cur.fetchone()
    current_counts = {"runs": runs, "cases": cases, "events": events}
    if current_counts != expected_counts:
        raise SimulationError("Simulation counts changed. Refresh the dashboard; no data changed.")
    if not any(current_counts.values()):
        raise SimulationError("There are no simulated records to reset.")

    cur.execute("DELETE FROM sim_returns.return_events")
    deleted_events = cur.rowcount
    cur.execute("DELETE FROM sim_returns.return_cases")
    deleted_cases = cur.rowcount
    cur.execute("DELETE FROM sim_returns.simulation_runs")
    deleted_runs = cur.rowcount

    cur.execute("""
        SELECT (SELECT count(*) FROM sim_returns.simulation_runs),
               (SELECT count(*) FROM sim_returns.return_cases),
               (SELECT count(*) FROM sim_returns.return_events)
    """)
    if cur.fetchone() != (0, 0, 0):
        raise SimulationError("Reset verification failed. Transaction rolled back.")
    if (deleted_runs, deleted_cases, deleted_events) != (runs, cases, events):
        raise SimulationError("Reset row counts changed. Transaction rolled back.")

    return (f"Reset complete: deleted {deleted_cases} cases, {deleted_runs} runs, "
            f"and {deleted_events} lifecycle events.")


def execute(url, operation, *args):
    with closing(psycopg2.connect(url, connect_timeout=10,
                 options="-c lock_timeout=15000 -c statement_timeout=120000")) as conn:
        conn.set_session(isolation_level='READ COMMITTED')
        with conn, conn.cursor() as cur:
            cur.execute("SET LOCAL max_parallel_workers_per_gather=0")
            return operation(cur, *args)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("events", type=int, choices=(10, 50, 100))
    parser.add_argument("--seed", type=int, default=360)
    parser.add_argument("--database-url", default=os.getenv("DATABASE_URL", DEFAULT_URL))
    args = parser.parse_args()
    try:
        print(execute(args.database_url, simulate, args.events, args.seed))
    except SimulationError as error:
        parser.exit(1, str(error) + "\n")
    except psycopg2.Error:
        parser.exit(1, "Database error. Check the connection and latest run before retrying.\n")


if __name__ == '__main__':
    main()
