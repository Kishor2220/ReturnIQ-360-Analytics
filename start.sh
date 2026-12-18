#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
bash "$ROOT/setup.sh"
export RETURNIQ_PORT="${RETURNIQ_PORT:-55432}"
export RETURNIQ_DB_USER="${RETURNIQ_DB_USER:-returniq_owner}"
export DATABASE_URL="postgresql://${RETURNIQ_DB_USER}@127.0.0.1:${RETURNIQ_PORT}/returniq_demo"
.venv/bin/python returniq/scripts/portable_runtime.py start-dashboard
