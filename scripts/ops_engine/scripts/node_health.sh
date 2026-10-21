#!/bin/bash
# LocalBrain Ops Engine - 节点健康检查（只读）
#
# 用法: node_health.sh <IP> [SSH_KEY_PATH] [SSH_USER]
#
# 契约: stdout 只输出一行 JSON；所有诊断信息走 stderr。
#       节点不可达不是脚本错误 —— 状态体现在 JSON 的 status 字段里，退出码始终 0。
#       采集器按行取 stdout，混排文本会导致 JSON 解析失败。
set -uo pipefail

NODE_IP="${1:-}"
SSH_KEY="${2:-$HOME/.ssh/id_ed25519_um870}"
SSH_USER="${3:-root}"

if [ -z "$NODE_IP" ]; then
    echo '{"ip":"","status":"error","error":"missing_ip_argument"}'
    exit 0
fi

# —— 0. 解析系统工具绝对路径 ——
# launchd 的 PATH 不含 /sbin 与 /usr/sbin，ping/nc 会 command not found 而被误判为离线。
PING_BIN=$(command -v ping 2>/dev/null || echo /sbin/ping)
NC_BIN=$(command -v nc 2>/dev/null || echo /usr/bin/nc)
SSH_BIN=$(command -v ssh 2>/dev/null || echo /usr/bin/ssh)
PY_BIN=$(command -v python3 2>/dev/null || echo /usr/bin/python3)

# —— 1. ICMP 可达性 ——
if "$PING_BIN" -c 1 -W 2 "$NODE_IP" >/dev/null 2>&1; then
    PING_OK=true
else
    PING_OK=false
fi

# —— 2. SSH 端口可达性 ——
if "$NC_BIN" -z -w 3 "$NODE_IP" 22 >/dev/null 2>&1; then
    SSH_PORT_OPEN=true
else
    SSH_PORT_OPEN=false
fi

if [ "$PING_OK" != "true" ] || [ "$SSH_PORT_OPEN" != "true" ]; then
    echo "{\"ip\":\"$NODE_IP\",\"ping_ok\":$PING_OK,\"ssh_port_open\":$SSH_PORT_OPEN,\"status\":\"offline\"}"
    exit 0
fi

# —— 3. SSH 采集系统信息（单条远端命令，字段用分隔符隔开）——
# 第 3 行 "load1 load5 load15"（/proc/loadavg）
# 第 4 行 "used_kb total_kb"（/proc/meminfo）
# 第 5 行 "avail_kb total_kb"（df -Pk，POSIX 1K 块）
# 一律走 /proc 与 df，不依赖 procps 工具：bot 的 free 输出被本地化成中文，
# uptime/free 在不同 locale 下文案不一致，会让按英文关键字的解析失效。
REMOTE_CMD='printf "%s\n%s\n%s\n%s\n%s\n" "$(hostname)" "$(uname -r)" "$(cut -d" " -f1-3 /proc/loadavg)" "$(awk "/^MemTotal:/ {t=\$2} /^MemAvailable:/ {a=\$2} END {print t-a, t}" /proc/meminfo)" "$(df -Pk / | awk "NR==2 {print \$4, \$2}")"'

RAW=$("$SSH_BIN" -o StrictHostKeyChecking=no -o BatchMode=yes -o ConnectTimeout=6 \
      -i "$SSH_KEY" "$SSH_USER@$NODE_IP" "$REMOTE_CMD" 2>/dev/null)

if [ -z "$RAW" ]; then
    echo "{\"ip\":\"$NODE_IP\",\"ping_ok\":true,\"ssh_port_open\":true,\"status\":\"unreachable_ssh\"}"
    exit 0
fi

# —— 4. 解析并输出 JSON ——
# 通过环境变量传给 Python，避免远端返回值里出现引号/反斜杠时破坏 heredoc
export NH_IP="$NODE_IP" NH_RAW="$RAW"
"$PY_BIN" - <<'PYEOF'
import json
import os

ip = os.environ.get('NH_IP', '')
raw = os.environ.get('NH_RAW', '')
lines = [ln.strip() for ln in raw.splitlines()]


def num(value, cast=float, default=-1.0):
    try:
        return cast(value)
    except (TypeError, ValueError):
        return default


hostname = lines[0] if len(lines) > 0 else 'unknown'
kernel = lines[1] if len(lines) > 1 else 'unknown'
load_raw = lines[2] if len(lines) > 2 else ''
mem_raw = lines[3] if len(lines) > 3 else ''
disk_raw = lines[4] if len(lines) > 4 else ''

# load average：/proc/loadavg 前三个字段，空格或逗号分隔都兼容
cpu_load = -1.0
load_parts = [p.strip() for p in load_raw.replace(',', ' ').split() if p.strip()]
if load_parts:
    cpu_load = num(load_parts[0], float, -1.0)

# 内存：远端已给 "used_mib total_mib"，直接算百分比
mem_usage_pct = -1.0
mem_parts = mem_raw.split()
if len(mem_parts) >= 2:
    used = num(mem_parts[0], float, -1.0)
    total = num(mem_parts[1], float, -1.0)
    if used >= 0 and total > 0:
        mem_usage_pct = round(used / total * 100, 2)

# 磁盘：远端已给 "avail_kb total_kb"（df -Pm 为 POSIX 1K 块）
disk_free_gb = -1.0
disk_total_gb = -1.0
disk_parts = disk_raw.split()
if len(disk_parts) >= 2:
    avail_kb = num(disk_parts[0], float, -1.0)
    total_kb = num(disk_parts[1], float, -1.0)
    if avail_kb >= 0:
        disk_free_gb = round(avail_kb / 1024 / 1024, 2)
    if total_kb >= 0:
        disk_total_gb = round(total_kb / 1024 / 1024, 2)

payload = {
    'ip': ip,
    'hostname': hostname,
    'kernel': kernel,
    'ping_ok': True,
    'ssh_port_open': True,
    'cpu_load_avg_1min': cpu_load,
    'mem_usage_pct': mem_usage_pct,
    'disk_free_gb': disk_free_gb,
    'disk_total_gb': disk_total_gb,
    'status': 'healthy' if cpu_load >= 0 else 'degraded',
}
print(json.dumps(payload, ensure_ascii=False))
PYEOF
