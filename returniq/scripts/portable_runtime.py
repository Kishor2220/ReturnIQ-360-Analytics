"""Prepare the private project PostgreSQL cluster and manage the local dashboard."""
import argparse
import re
from contextlib import closing
from tempfile import TemporaryDirectory
from urllib.parse import quote

import psycopg2

from . import import_olist, sample, simulate_returns
import json
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import sysconfig
import time
import urllib.error
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DB_NAME = "returniq_demo"
PORT_FILE = ROOT / "data" / ".returniq-port"
PORT = int(os.environ.get("RETURNIQ_PORT") or
           (PORT_FILE.read_text().strip() if PORT_FILE.is_file() else "55432"))
PGDATA = Path(os.environ.get("RETURNIQ_PGDATA", str(ROOT / "data" / "postgresql"))).resolve()
DATA_DIR = ROOT / "data"
CREDENTIALS = DATA_DIR / ".returniq-credentials.json"
STATE = ROOT / ".returniq-dashboard.json"
LEGACY = (PGDATA / "PG_VERSION").is_file() and not CREDENTIALS.exists()
DB_USER = os.getenv("RETURNIQ_DB_USER", "32kis" if LEGACY else "returniq_owner")
WEB_PORT = int(os.getenv("RETURNIQ_WEB_PORT", "8081"))
SQL = ROOT / "returniq" / "sql"
HOST = "localhost" if LEGACY else "127.0.0.1"


class SetupError(RuntimeError):
    pass


def _pg_bin():
    candidates = []
    configured = os.environ.get("RETURNIQ_PG_BIN")
    if configured:
        candidates.append(Path(configured))
    if os.name != "nt":
        candidates.append(Path("/usr/lib/postgresql/17/bin"))
    for name in ("pg_ctl", "initdb", "createdb", "pg_restore", "pg_dump", "psql"):
        path = shutil.which(name)
        if path:
            candidates.append(Path(path).parent)
    if os.name == "nt":
        candidates.extend((Path(r"C:\Program Files\PostgreSQL\17\bin"),))
    else:
        candidates.extend((Path("/usr/lib/postgresql/17/bin"), Path("/usr/pgsql-17/bin")))
    for path in candidates:
        if all((path / (name + (".exe" if os.name == "nt" else ""))).is_file()
               for name in ("pg_ctl", "initdb", "createdb", "pg_restore", "pg_dump", "psql")):
            return path
    raise SetupError("PostgreSQL 17 command-line tools were not found.")


def _tool(name):
    return _pg_bin() / (name + (".exe" if os.name == "nt" else ""))


def _run(args, *, capture=False, check=True, input_text=None, env=None):
    result = subprocess.run(
        [str(arg) for arg in args],
        cwd=str(ROOT),
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
        input=input_text,
        env=env,
        check=False,
    )
    if check and result.returncode:
        detail = (result.stderr or result.stdout or "").strip() if capture else ""
        raise SetupError(f"Command failed ({result.returncode}): {Path(args[0]).name}"
                         + (f": {detail}" if detail else ""))
    return result


def _protect_private_file(path):
    if os.name == "nt":
        identity = _run(["whoami.exe"], capture=True).stdout.strip()
        _run(["icacls.exe", path, "/inheritance:r", "/grant:r", f"{identity}:(R,W)"],
             capture=True)
    else:
        os.chmod(path, 0o600)


def _load_credentials(*, create=False):
    if not CREDENTIALS.is_file():
        if not create:
            raise SetupError(
                f"Private database credentials are missing at {CREDENTIALS}. "
                "The existing cluster was left untouched."
            )
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        if os.name != "nt":
            os.chmod(DATA_DIR, 0o700)
        values = {
            "database_user": DB_USER,
            "database_password": secrets.token_urlsafe(32),
            "bi_user": "returniq_bi",
            "bi_password": secrets.token_urlsafe(32),
        }
        CREDENTIALS.write_text(json.dumps(values, indent=2) + "\n", encoding="utf-8")
        _protect_private_file(CREDENTIALS)
    try:
        values = json.loads(CREDENTIALS.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SetupError(f"Could not read the private credentials file {CREDENTIALS}.") from error
    expected = {"database_user", "database_password", "bi_user", "bi_password"}
    if (not isinstance(values, dict) or set(values) != expected
            or values["database_user"] != DB_USER or values["bi_user"] != "returniq_bi"
            or any(not isinstance(values[key], str) or not values[key] for key in expected)):
        raise SetupError(f"Private credentials file is invalid or belongs to another database user: {CREDENTIALS}.")
    return values


def _client_env(user=DB_USER):
    if LEGACY:
        return dict(os.environ, PGCONNECT_TIMEOUT="8")
    values = _load_credentials()
    password_key = "database_password" if user == DB_USER else "bi_password"
    env = os.environ.copy()
    env["PGPASSWORD"] = values[password_key]
    return env


def _port_open():
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=1):
            return True
    except OSError:
        return False


def _cluster_running():
    result = _run([_tool("pg_ctl"), "-D", PGDATA, "status"], capture=True, check=False)
    return result.returncode == 0


def _verify_cluster_identity():
    pid_file = PGDATA / "postmaster.pid"
    try:
        lines = pid_file.read_text(encoding="utf-8").splitlines()
        actual_dir = os.path.normcase(os.path.realpath(lines[1]))
        actual_port = int(lines[3])
    except (OSError, IndexError, ValueError) as error:
        raise SetupError(f"Could not verify the project PostgreSQL identity in {pid_file}.") from error
    expected_dir = os.path.normcase(os.path.realpath(PGDATA))
    if actual_dir != expected_dir or actual_port != PORT:
        raise SetupError(
            f"The project cluster identity or port does not match RETURNIQ_PGDATA/RETURNIQ_PORT "
            f"({PGDATA}, {PORT}); no database connection was attempted."
        )


def _psql(sql, database="postgres"):
    return _run([
        _tool("psql"), "-X", "-v", "ON_ERROR_STOP=1",
        "-w", "-h", HOST, "-p", PORT, "-U", DB_USER, "-d", database,
        "-At", "-c", sql,
    ], capture=True, env=_client_env())


def _database_exists(name):
    result = _psql("SELECT 1 FROM pg_database WHERE datname = '" + name + "'")
    return result.stdout.strip() == "1"


def _env(database=DB_NAME):
    env = _client_env()
    env["DATABASE_URL"] = f"postgresql://{quote(DB_USER, safe='')}@{HOST}:{PORT}/{database}"
    return env


def _connect(database):
    env = _env(database)
    return psycopg2.connect(env["DATABASE_URL"], password=env.get("PGPASSWORD"),
                            connect_timeout=8)


def _backup():
    output = DATA_DIR / "backups" / (time.strftime("pre-upgrade-%Y%m%d-%H%M%S-")
                                     + secrets.token_hex(4) + ".dump")
    output.parent.mkdir(parents=True, exist_ok=True)
    _run([_tool("pg_dump"), "-w", "-Fc", "-h", HOST, "-p", PORT, "-U", DB_USER,
          "-d", DB_NAME, "-f", output], env=_client_env())
    _protect_private_file(output)
    _run([_tool("pg_restore"), "--list", output], capture=True)
    print(f"Pre-upgrade backup: {output}")


def _upgrade(database):
    with closing(_connect(database)) as conn, conn, conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM core.order_items")
        if not cur.fetchone()[0]:
            raise SetupError("No source items. Check the input database before continuing.")
        cur.execute("SELECT to_regclass('sim_returns.ux_active_return_item')")
        if not cur.fetchone()[0]:
            if database == DB_NAME:
                _backup()
            cur.execute((SQL / "002_powerbi_views.sql").read_text(encoding="utf-8"))
        cur.execute("""
            SELECT (SELECT count(*) FROM sim_returns.return_cases),
                   (SELECT count(*) FROM reporting.vw_return_case_fact),
                   (SELECT count(*) FROM sim_returns.return_cases WHERE archived_repeat),
                   (SELECT count(DISTINCT order_item_key) FROM reporting.vw_return_case_fact),
                   (SELECT coalesce(sum(net_return_loss),0) FROM reporting.vw_return_case_fact),
                   (SELECT net_return_loss FROM sim_returns.v_financial_summary),
                   (SELECT coalesce(sum(requested_events),0) FROM sim_returns.simulation_runs)
        """)
        total, active, excluded, distinct, loss, summary, requested = cur.fetchone()
        if total != requested or total != active+excluded or distinct != active or loss != summary:
            raise SetupError("Case totals or financial reconciliation failed. Inspect your source.")
        print(f"{active:,} active cases, {excluded:,} repeats excluded, net loss R$ {loss:,.2f}")


def _new_database():
    pending = "returniq_restore_pending"
    backup = Path(os.environ.get("RETURNIQ_BACKUP_PATH",
                                 ROOT / "backups" / "returniq_finalization_20261212.dump")).resolve()
    raw = DATA_DIR / "raw"
    if "RETURNIQ_BACKUP_PATH" in os.environ and not backup.is_file():
        raise SetupError("RETURNIQ_BACKUP_PATH does not point to a file.")
    if backup.is_file():
        _run([_tool("pg_restore"), "--list", backup], capture=True)
    elif raw.is_dir() and any(raw.glob("*.csv")):
        missing = [f for f in import_olist.FILES.values() if not (raw / f).is_file()]
        if missing:
            raise SetupError("Missing Olist files: " + ", ".join(missing))
    else:
        raw = None
    _run([_tool("createdb"), "-w", "-h", HOST, "-p", PORT, "-U", DB_USER,
          "-T", "template0", "-O", DB_USER, pending], env=_client_env())
    if backup.is_file():
        _run([_tool("pg_restore"), "-w", "--exit-on-error", "--no-owner", "--no-acl",
              "-h", HOST, "-p", PORT, "-U", DB_USER, "-d", pending, backup], env=_client_env())
    else:
        with closing(_connect(pending)) as conn, conn, conn.cursor() as cur:
            cur.execute((SQL / "001_olist_returns.sql").read_text(encoding="utf-8"))
        with TemporaryDirectory() as tmp:
            if raw is None:
                sample.generate(Path(tmp))
            _run([sys.executable, "-m", "returniq.scripts.import_olist", "--data-dir",
                  raw or tmp], env=_env(pending))
    _upgrade(pending)
    if raw is None and not backup.is_file():
        with closing(_connect(pending)) as conn, conn, conn.cursor() as cur:
            print(simulate_returns.simulate(cur, 50))
    _psql(f'ALTER DATABASE "{pending}" RENAME TO "{DB_NAME}"')


def _source():
    example = _psql("SELECT EXISTS (SELECT 1 FROM core.orders WHERE order_id='sample-0000')",
                    DB_NAME).stdout.strip() == "t"
    return "Synthetic sample sales" if example else "Historical Olist sales"


def _report():
    source_label = _source()
    name = "ReturnIQ-360"
    if PORT == 55432 and not source_label.startswith("Synthetic"):
        return ROOT / (name + ".pbip")
    # The checked-in template and Desktop's local settings stay untouched.
    target = DATA_DIR / "powerbi" / str(PORT)
    target.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / (name + ".pbip"), target / (name + ".pbip"))
    for ext in (".Report", ".SemanticModel"):
        folder = ROOT / (name + ext)
        for file in folder.rglob("*"):
            if not file.is_file() or ".pbi" in file.parts:
                continue
            dest = target / file.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            text = file.read_text(encoding="utf-8").replace("localhost:55432", f"localhost:{PORT}")
            if source_label.startswith("Synthetic") and file.name == "visual.json":
                text = text.replace("Historical source sales", "Synthetic sample sales")
                text = text.replace("Historical revenue", "Sample revenue")
                text = text.replace("Source items", "Sample items")
            dest.write_text(text, encoding="utf-8")
    return target / (name + ".pbip")


def prepare():
    if not re.fullmatch(r"[a-zA-Z0-9_]{1,63}", DB_USER):
        raise SetupError("Use a local PostgreSQL role with letters, digits or underscores.")
    if not 1024 <= PORT <= 65535:
        raise SetupError("RETURNIQ_PORT must be between 1024 and 65535.")
    if os.name != "nt" and os.geteuid() == 0:
        raise SetupError("Run ReturnIQ as a regular user, not root; setup uses sudo only for system packages.")
    pg_bin = _pg_bin()
    version = _run([pg_bin / ("pg_ctl.exe" if os.name == "nt" else "pg_ctl"), "--version"],
                   capture=True).stdout
    if " 17." not in version:
        raise SetupError(f"PostgreSQL 17 is required for this backup; found {version.strip()}.")

    version_file = PGDATA / "PG_VERSION"
    if not version_file.is_file():
        if PGDATA.exists() and any(PGDATA.iterdir()):
            raise SetupError(f"{PGDATA} is not an empty PostgreSQL cluster; it was left untouched.")
        if _port_open():
            raise SetupError(
                f"Port {PORT} is already in use by another server. No database or process was changed."
            )
        PGDATA.parent.mkdir(parents=True, exist_ok=True)
        credentials = _load_credentials(create=True)
        pwfile = DATA_DIR / ".returniq-init-password"
        pwfile.write_text(credentials["database_password"] + "\n", encoding="utf-8")
        _protect_private_file(pwfile)
        try:
            _run([
                _tool("initdb"), "-D", PGDATA, "-U", DB_USER, "--encoding=UTF8",
                "--auth-local=scram-sha-256", "--auth-host=scram-sha-256",
                "--pwfile", pwfile,
            ])
        finally:
            pwfile.unlink(missing_ok=True)
    else:
        cluster_version = version_file.read_text(encoding="ascii").strip()
        if cluster_version != "17":
            raise SetupError(f"Project data directory contains PostgreSQL {cluster_version}, not 17.")
        if not LEGACY:
            _load_credentials()

    if not _cluster_running():
        if _port_open():
            raise SetupError(
                f"Port {PORT} is occupied by a server outside this project cluster. "
                "No existing process or database was changed."
            )
        log_path = ROOT / "logs" / "postgresql-runtime.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        _run([
            _tool("pg_ctl"), "-D", PGDATA, "-l", log_path,
            "-w", "-t", "60", "-o", f"-h 127.0.0.1,::1 -p {PORT}" + (" -c unix_socket_directories=\'\'" if os.name != "nt" else ""), "start",
        ])

    _verify_cluster_identity()
    PORT_FILE.write_text(str(PORT), encoding="ascii")
    if _database_exists("returniq_restore_pending"):
        raise SetupError("An unfinished restore is preserved in returniq_restore_pending. Inspect it before retrying.")
    if not _database_exists(DB_NAME):
        if LEGACY:
            raise SetupError("Existing cluster lacks returniq_demo. Use a separate new checkout.")
        _new_database()
    _upgrade(DB_NAME)
    with closing(_connect(DB_NAME)) as conn, conn, conn.cursor() as cur:
        cur.execute((SQL / "003_powerbi_role.sql").read_text(encoding="utf-8"))
        if not LEGACY:
            cur.execute("SELECT rolpassword IS NULL FROM pg_authid WHERE rolname='returniq_bi'")
            if cur.fetchone()[0]:
                cur.execute("ALTER ROLE returniq_bi PASSWORD %s", (_load_credentials()["bi_password"],))
        cur.execute("SET LOCAL ROLE returniq_bi")
        cur.execute("SELECT count(*) FROM reporting.vw_return_case_fact")
    print(f"Sales source: {_source()}. Power BI: {_report()}")
    print(f"PostgreSQL: localhost:{PORT}/{DB_NAME}. User: {DB_USER}")


def _dashboard_processes(token):
    pid = int(token.get("pid", 0))
    instance = token.get("instance")
    if pid <= 0 or not isinstance(instance, str) or len(instance) != 32 or not all(c in "0123456789abcdef" for c in instance):
        return []
    if os.name == "nt":
        command = (
            f"$needle='{instance}'; "
            "Get-CimInstance Win32_Process | "
            "Where-Object { $_.Name -in @('python.exe','pythonw.exe') -and "
            "$_.CommandLine -and $_.CommandLine.Contains($needle) "
            "-and $_.CommandLine.Contains('returniq.dashboard') } | "
            "ForEach-Object { $_.ProcessId }"
        )
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False,
        )
        try:
            return [int(value) for value in result.stdout.splitlines() if value.strip()]
        except ValueError:
            return []
    else:
        try:
            os.kill(pid, 0)
        except OSError:
            return []
        try:
            cmdline = (Path("/proc") / str(pid) / "cmdline").read_bytes().replace(b"\0", b" ").decode()
        except OSError:
            return []
        return [pid] if instance in cmdline and "returniq.dashboard" in cmdline else []


def _dashboard_token(token):
    return bool(_dashboard_processes(token))


def _terminate_process(pid):
    if os.name == "nt":
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
             f"Stop-Process -Id {int(pid)} -ErrorAction Stop"],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, check=False,
        )
        if result.returncode:
            raise SetupError(f"Could not stop tracked dashboard process {pid}: {result.stderr.strip()}")
    else:
        os.kill(pid, signal.SIGTERM)


def _dashboard_healthy(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/metrics", timeout=2) as response:
            return response.status == 200
    except (OSError, urllib.error.URLError):
        return False


def _wait_dashboard_healthy(seconds, port):
    for _ in range(seconds):
        if _dashboard_healthy(port):
            return True
        time.sleep(1)
    return False


def start_dashboard():
    if STATE.is_file():
        saved = json.loads(STATE.read_text(encoding="utf-8-sig"))
        if "script" in saved:
            raise SetupError("Stop the previous Windows version before upgrading. Keep its process file.")
        if _dashboard_token(saved):
            port = saved.get("web_port", 8081)
            if saved.get("port") != PORT:
                raise SetupError("Stop the running dashboard before changing the database port.")
            if _wait_dashboard_healthy(10, port):
                print(f"ReturnIQ dashboard is already running at http://127.0.0.1:{port}")
                return
            raise SetupError("The tracked dashboard process is running but its health check failed.")
    if not 1024 <= WEB_PORT <= 65535:
        raise SetupError("RETURNIQ_WEB_PORT must be between 1024 and 65535.")
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", WEB_PORT))
        except OSError:
            print(f"Web port {WEB_PORT} is busy. Selecting a free local port.")
            sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    instance = secrets.token_hex(16)
    log_path = ROOT / "logs" / "portable-dashboard.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    env = _env()
    env["RETURNIQ_WEB_PORT"] = str(port)
    env["RETURNIQ_SOURCE"] = _source()
    env.pop("RETURNIQ_ALLOW_RESET", None)
    dashboard_python = sys.executable
    if os.name == "nt":
        dashboard_python = getattr(sys, "_base_executable", sys.executable)
        site_packages = sysconfig.get_paths()["purelib"]
        env["PYTHONPATH"] = os.pathsep.join(
            item for item in (site_packages, env.get("PYTHONPATH", "")) if item
        )
    log = open(log_path, "ab")
    options = {
        "cwd": str(ROOT),
        "env": env,
        "stdin": subprocess.DEVNULL,
        "stdout": log,
        "stderr": subprocess.STDOUT,
        "close_fds": True,
    }
    if os.name == "nt":
        options["creationflags"] = (
            subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        )
    else:
        options["start_new_session"] = True
    try:
        process = subprocess.Popen(
            [dashboard_python, "-m", "returniq.dashboard", "--returniq-instance-id", instance],
            **options,
        )
    finally:
        log.close()
    STATE.write_text(json.dumps({
        "pid": process.pid, "instance": instance, "port": PORT, "web_port": port,
    }, indent=2) + "\n", encoding="utf-8")
    for _ in range(30):
        if _dashboard_healthy(port):
            print(f"ReturnIQ dashboard: http://127.0.0.1:{port}")
            return
        if process.poll() is not None:
            STATE.unlink(missing_ok=True)
            raise SetupError("Dashboard exited during startup. Check logs/dashboard.log.")
        time.sleep(1)
    for pid in _dashboard_processes({"pid": process.pid, "instance": instance}):
        _terminate_process(pid)
    STATE.unlink(missing_ok=True)
    raise SetupError("Dashboard did not become ready in 30 seconds; check logs/dashboard.log.")


def stop_dashboard():
    if not STATE.is_file():
        print("No tracked ReturnIQ dashboard process.")
        return
    saved = json.loads(STATE.read_text(encoding="utf-8-sig"))
    if "script" in saved:
        raise SetupError("Use the previous stop.ps1 to stop the old dashboard.")
    for pid in _dashboard_processes(saved):
        _terminate_process(pid)
    for _ in range(10):
        if not _dashboard_token(saved):
            break
        time.sleep(0.5)
    else:
        raise SetupError("Dashboard did not stop; its process state was retained.")
    STATE.unlink()
    print("Stopped the tracked ReturnIQ dashboard.")


def stop(dashboard_only):
    stop_dashboard()
    if dashboard_only:
        return
    if (PGDATA / "PG_VERSION").is_file() and _cluster_running():
        _verify_cluster_identity()
        _run([_tool("pg_ctl"), "-D", PGDATA, "-w", "-t", "60", "stop", "-m", "fast"])
        print("Stopped the project-owned PostgreSQL cluster.")
    else:
        print("The project-owned PostgreSQL cluster was not running.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "start-dashboard", "stop", "check", "simulate", "backup"))
    parser.add_argument("--dashboard-only", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            prepare()
        elif args.command == "start-dashboard":
            start_dashboard()
        elif args.command == "stop":
            stop(args.dashboard_only)
        else:
            _verify_cluster_identity()
            if args.command == "check":
                _run([sys.executable, "-m", "unittest", "returniq.tests.test_readonly",
                      "returniq.tests.test_stabilization.DashboardSafety", "-v"], env=_env())
            elif args.command == "backup":
                _backup()
            else:
                _run([sys.executable, "-m", "returniq.scripts.simulate_returns", "10"], env=_env())
    except (OSError, SetupError, subprocess.SubprocessError, psycopg2.Error) as error:
        print(f"ReturnIQ setup error: {error}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
