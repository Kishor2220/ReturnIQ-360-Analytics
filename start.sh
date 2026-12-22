#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
bash "$ROOT/setup.sh"
.venv/bin/python -m returniq.scripts.portable_runtime start-dashboard
