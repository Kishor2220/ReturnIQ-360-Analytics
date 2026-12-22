"""Run on a clean sample installation. Writer tests use an isolated database copy."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import urllib.request

import psycopg2
from psycopg2 import sql


def verify():
    state = json.loads(Path(".returniq-dashboard.json").read_text(encoding="utf-8"))
    config = json.loads(Path("data/.returniq-credentials.json").read_text(encoding="utf-8"))
    root = f"http://127.0.0.1:{state['web_port']}"
    with urllib.request.urlopen(root, timeout=8) as response:
        if b"Synthetic sample sales" not in response.read():
            raise RuntimeError("Verification requires a sample checkout.")
    with urllib.request.urlopen(root + "/api/metrics", timeout=8) as response:
        metrics = json.load(response)
        if metrics["simulated_cases"] != 50 or metrics["excluded_repeats"] != 0:
            raise RuntimeError("Expected the original sample with 50 cases.")
    target = "returniq_verify_" + secrets.token_hex(6)
    host = f"127.0.0.1:{state['port']}"
    user = config["database_user"]
    bi = psycopg2.connect(f"postgresql://returniq_bi@{host}/returniq_demo",
                          password=config["bi_password"])
    try:
        with bi.cursor() as cur:
            cur.execute("SELECT count(*) FROM reporting.vw_return_case_fact")
            if cur.fetchone()[0] != 50:
                raise RuntimeError("BI role count mismatch.")
            cur.execute("SELECT has_schema_privilege('sim_returns', 'usage')")
            if cur.fetchone()[0]:
                raise RuntimeError("Unexpected BI access to simulator tables.")
    finally:
        bi.close()
    server = psycopg2.connect(f"postgresql://{user}@{host}/postgres",
                              password=config["database_password"])
    server.autocommit = True
    with server.cursor() as cur:
        cur.execute(sql.SQL("CREATE DATABASE {} TEMPLATE returniq_demo").format(sql.Identifier(target)))
        try:
            env = dict(os.environ, DATABASE_URL=f"postgresql://{user}@{host}/{target}",
                       PGPASSWORD=config["database_password"])
            subprocess.run([sys.executable, "-m", "unittest", "discover", "-s",
                            "returniq/tests", "-v"], env=env, check=True)
        finally:
            cur.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(target)))
    server.close()


if __name__ == "__main__":
    verify()
