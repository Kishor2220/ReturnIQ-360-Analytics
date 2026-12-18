"""Prepare the private project PostgreSQL cluster and manage the local dashboard."""
import argparse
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
DB_USER = os.environ.get("RETURNIQ_DB_USER", "returniq_owner")
PORT = int(os.environ.get("RETURNIQ_PORT", "55432"))
PGDATA = Path(os.environ.get("RETURNIQ_PGDATA", str(ROOT / "data" / "postgresql"))).resolve()
DATA_DIR = ROOT / "data"
CREDENTIALS = DATA_DIR / ".returniq-credentials.json"
STATE = ROOT / ".returniq-dashboard.json"
EXPECTED_COUNTS = (99441, 112650, 330, 2238)


class SetupError(RuntimeError):
    pass


def _pg_bin():
    candidates = []
    configured = os.environ.get("RETURNIQ_PG_BIN")
    if configured:
        candidates.append(Path(configured))
    for name in ("pg_ctl", "initdb", "createdb", "pg_restore", "psql"):
        path = shutil.which(name)
        if path:
            candidates.append(Path(path).parent)
    if os.name == "nt":
        candidates.extend((Path(r"C:\Program Files\PostgreSQL\17\bin"),))
    else:
        candidates.extend((Path("/usr/lib/postgresql/17/bin"), Path("/usr/pgsql-17/bin")))
    for path in candidates:
        if all((path / (name + (".exe" if os.name == "nt" else ""))).is_file()
               for name in ("pg_ctl", "initdb", "createdb", "pg_restore", "psql")):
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
        "-h", "127.0.0.1", "-p", PORT, "-U", DB_USER, "-d", database,
        "-At", "-c", sql,
    ], capture=True, env=_client_env())


def _database_exists(name):
    result = _psql("SELECT 1 FROM pg_database WHERE datname = '" + name + "'")
    return result.stdout.strip() == "1"


def _counts(database=DB_NAME):
    row = _psql("""
        SELECT (SELECT count(*) FROM core.orders)||','||
               (SELECT count(*) FROM core.order_items)||','||
               (SELECT count(*) FROM sim_returns.return_cases)||','||
               (SELECT count(*) FROM sim_returns.return_events)
    """, database).stdout.strip()
    try:
        return tuple(int(value) for value in row.split(","))
    except ValueError as error:
        raise SetupError("The ReturnIQ database count query returned an invalid result.") from error


def _backup_path():
    configured = os.environ.get("RETURNIQ_BACKUP_PATH")
    candidates = [Path(configured)] if configured else []
    candidates.append(ROOT / "backups" / "returniq_finalization_20261212.dump")
    for path in candidates:
        if path.is_file():
            return path.resolve()
    raise SetupError(
        "Private PostgreSQL backup not found. Place returniq_finalization_20261212.dump "
        "under backups/ or set RETURNIQ_BACKUP_PATH; no empty database was created."
    )


def _apply_sql(file_path, database):
    _run([
        _tool("psql"), "-X", "-v", "ON_ERROR_STOP=1", "-h", "127.0.0.1",
        "-p", PORT, "-U", DB_USER, "-d", database, "-f", file_path,
    ], env=_client_env())


def _restore_new_database():
    backup = _backup_path()
    _run([_tool("pg_restore"), "--list", backup], capture=True)
    pending = "returniq_restore_pending"
    if _database_exists(pending):
        raise SetupError(
            "An interrupted restore database named returniq_restore_pending exists. "
            "It was left untouched; inspect it before removing it and retrying."
        )
    _run([_tool("createdb"), "-h", "127.0.0.1", "-p", PORT, "-U", DB_USER,
          "-T", "template0", "-O", DB_USER, pending], env=_client_env())
    _run([
        _tool("pg_restore"), "--exit-on-error", "--no-owner", "--no-acl",
        "-h", "127.0.0.1", "-p", PORT, "-U", DB_USER, "-d", pending, backup,
    ], env=_client_env())
    migration = ROOT / "returniq" / "sql" / "004_refund_duration_view.sql"
    _apply_sql(migration, pending)
    restored_counts = _counts(pending)
    if restored_counts != EXPECTED_COUNTS:
        raise SetupError(
            f"Restored counts were {restored_counts}, expected {EXPECTED_COUNTS}. "
            "The isolated restore was retained for inspection; no existing database was replaced."
        )
    _psql(f'ALTER DATABASE "{pending}" RENAME TO "{DB_NAME}"')


def prepare():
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
            "-w", "-t", "60", "-o", f"-h 127.0.0.1,::1 -p {PORT}", "start",
        ])

    _verify_cluster_identity()
    if not _database_exists(DB_NAME):
        _restore_new_database()
    elif _database_exists("returniq_restore_pending"):
        raise SetupError(
            "An interrupted returniq_restore_pending database exists. It was left untouched; "
            "inspect it before removing it."
        )

    counts = _counts()
    if counts[:2] != EXPECTED_COUNTS[:2]:
        raise SetupError(
            f"Existing {DB_NAME} counts were {counts}, expected {EXPECTED_COUNTS}. "
            "The database was left untouched; automatic restore will not overwrite it."
        )
    _apply_sql(ROOT / "returniq" / "sql" / "004_refund_duration_view.sql", DB_NAME)
    _apply_sql(ROOT / "returniq" / "sql" / "003_powerbi_role.sql", DB_NAME)
    credentials = _load_credentials()
    _run([
        _tool("psql"), "-X", "-v", "ON_ERROR_STOP=1", "-h", "127.0.0.1",
        "-p", PORT, "-U", DB_USER, "-d", DB_NAME,
    ], input_text=f"ALTER ROLE returniq_bi PASSWORD '{credentials['bi_password']}';\n",
       env=_client_env())
    if _counts() != counts:
        raise SetupError("Database acceptance counts changed while applying setup scripts.")
    print(
    f"Verified ReturnIQ database counts: "
    f"{counts[0]:,} orders; "
    f"{counts[1]:,} order items; "
    f"{counts[2]:,} simulated return cases; "
    f"{counts[3]:,} return events."
)


def _dashboard_processes(token):
    pid = int(token.get("pid", 0))
    instance = token.get("instance")
    if pid <= 0 or not isinstance(instance, str):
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


def _dashboard_healthy():
    try:
        with urllib.request.urlopen("http://127.0.0.1:8081/api/metrics", timeout=2) as response:
            return response.status == 200
    except (OSError, urllib.error.URLError):
        return False


def _wait_dashboard_healthy(seconds):
    for _ in range(seconds):
        if _dashboard_healthy():
            return True
        time.sleep(1)
    return False


def start_dashboard():
    if STATE.is_file():
        saved = json.loads(STATE.read_text(encoding="utf-8"))
        if _dashboard_token(saved):
            if _wait_dashboard_healthy(10):
                print("ReturnIQ dashboard is already running at http://127.0.0.1:8081")
                return
            raise SetupError("The tracked dashboard process is running but its health check failed.")
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1", 8081)) == 0:
            raise SetupError("Port 8081 is already in use. No process was stopped.")

    instance = secrets.token_hex(16)
    log_path = ROOT / "logs" / "portable-dashboard.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    password = _load_credentials()["database_password"]
    env["DATABASE_URL"] = (
        f"postgresql://{DB_USER}:{password}@127.0.0.1:{PORT}/{DB_NAME}"
    )
    env["RETURNIQ_LOG_FILE"] = str(log_path)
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
        "pid": process.pid, "instance": instance, "port": PORT,
    }, indent=2) + "\n", encoding="utf-8")
    for _ in range(30):
        if _dashboard_healthy():
            print("ReturnIQ dashboard: http://127.0.0.1:8081")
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
    saved = json.loads(STATE.read_text(encoding="utf-8"))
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


def stop():
    stop_dashboard()
    if args.dashboard_only:
        return
    if (PGDATA / "PG_VERSION").is_file() and _cluster_running():
        _run([_tool("pg_ctl"), "-D", PGDATA, "-w", "-t", "60", "stop", "-m", "fast"])
        print("Stopped the project-owned PostgreSQL cluster.")
    else:
        print("The project-owned PostgreSQL cluster was not running.")


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("command", choices=("prepare", "start-dashboard", "stop"))
parser.add_argument("--dashboard-only", action="store_true")
args = parser.parse_args()
try:
    if args.command == "prepare":
        prepare()
    elif args.command == "start-dashboard":
        start_dashboard()
    else:
        stop()
except (OSError, SetupError, subprocess.SubprocessError) as error:
    print(f"ReturnIQ setup error: {error}", file=sys.stderr)
    raise SystemExit(1)
