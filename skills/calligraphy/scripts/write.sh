#!/bin/bash
# Usage: write.sh OUT_DIR WORD [WORD...]   Env: SEEDS (default 1500), TOP (default 3)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
venv="$here/../.venv"
if [ ! -x "$venv/bin/python" ]; then
  python3 -m venv "$venv"
  "$venv/bin/pip" install -q numpy scipy pillow
fi
out="$1"; shift
exec "$venv/bin/python" -I "$here/compose.py" "$out" "${SEEDS:-1500}" "${TOP:-3}" "$@"
