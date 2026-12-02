#!/bin/bash
# 原备份入口；Python helper 负责有界校验、严格信任与原子回执。
set -euo pipefail
exec python3 -B "$(cd "$(dirname "$0")" && pwd)/backup_pull.py" "$@"
