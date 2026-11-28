#!/usr/bin/env bash
set -e
HOST="${1:-http://127.0.0.1:5000/}"
if command -v curl >/dev/null; then curl --fail --silent --show-error --max-time 8 "$HOST" >/dev/null && echo "NHPro PPOB healthy: $HOST"
else python3 - "$HOST" <<'PY'
import sys, urllib.request
with urllib.request.urlopen(sys.argv[1], timeout=8) as r:
    if r.status >= 400: raise SystemExit(1)
print("NHPro PPOB healthy:", sys.argv[1])
PY
fi
