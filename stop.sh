#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
if [ ! -x .venv/bin/python ]; then
  echo "ReturnIQ is not set up. Nothing was stopped." >&2
  exit 1
fi
args=(returniq/scripts/portable_runtime.py stop)
if [ "${1:-}" = "--dashboard-only" ]; then args+=(--dashboard-only); fi
.venv/bin/python "${args[@]}"
