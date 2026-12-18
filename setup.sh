#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

as_root() {
  if [ "$(id -u)" -eq 0 ]; then "$@"
  elif command -v sudo >/dev/null 2>&1; then sudo "$@"
  else echo "Administrator privileges are required to install system dependencies." >&2; return 1
  fi
}

python_ok() {
  command -v python3 >/dev/null 2>&1 &&
    python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)'
}

if ! python_ok; then
  if command -v apt-get >/dev/null 2>&1; then
    as_root apt-get update
    as_root apt-get install -y python3 python3-venv python3-pip
  elif command -v dnf >/dev/null 2>&1; then
    as_root dnf install -y python3 python3-pip
  else
    echo "Python 3.11+ is required; install it and rerun bash start.sh." >&2
    exit 1
  fi
fi
if ! python_ok; then
  echo "Python 3.11+ is required; the system package installer did not provide it." >&2
  exit 1
fi

if ! command -v pg_ctl >/dev/null 2>&1 && [ ! -x /usr/lib/postgresql/17/bin/pg_ctl ]; then
  if command -v apt-get >/dev/null 2>&1; then
    if ! apt-cache show postgresql-17 >/dev/null 2>&1; then
      as_root apt-get update
      as_root apt-get install -y ca-certificates curl gnupg
      . /etc/os-release
      as_root install -d -m 0755 /usr/share/postgresql-common/pgdg
      curl -fsSL https://www.postgresql.org/media/keys/ACCC4CF8.asc |
        as_root gpg --dearmor --yes -o /usr/share/postgresql-common/pgdg/apt.postgresql.org.gpg
      echo "deb [signed-by=/usr/share/postgresql-common/pgdg/apt.postgresql.org.gpg] https://apt.postgresql.org/pub/repos/apt ${VERSION_CODENAME}-pgdg main" |
        as_root tee /etc/apt/sources.list.d/pgdg.list >/dev/null
      as_root apt-get update
    fi
    as_root apt-get install -y postgresql-17 postgresql-client-17
  elif command -v dnf >/dev/null 2>&1; then
    as_root dnf install -y postgresql17 postgresql17-server
  else
    echo "PostgreSQL 17 tools are required; install them and rerun bash start.sh." >&2
    exit 1
  fi
fi

if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
.venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt
export RETURNIQ_PORT="${RETURNIQ_PORT:-55432}"
export RETURNIQ_PGDATA="${RETURNIQ_PGDATA:-$ROOT/data/postgresql}"
.venv/bin/python returniq/scripts/portable_runtime.py prepare
echo "ReturnIQ setup complete. The project database is private under data/postgresql."
