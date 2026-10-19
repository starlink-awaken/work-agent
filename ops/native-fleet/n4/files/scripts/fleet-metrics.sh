#!/bin/bash
# N2 candidate: default plan; explicit intent and policy gate every action.
# Offline fake-SSH override is for validation only. Production pins /usr/bin/ssh.
set -eu
PY=/opt/homebrew/bin/python3
[ -x "$PY" ] || PY=/usr/bin/python3
exec "$PY" -c 'import os,sys; from pathlib import Path; p=Path(sys.argv[1]).resolve().with_name("fleet_native.py"); os.execv(sys.executable,[sys.executable,str(p),"metrics"]+sys.argv[2:])' "$0" "$@"
