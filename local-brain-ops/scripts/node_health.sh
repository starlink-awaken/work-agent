#!/bin/bash
# LocalBrain Ops Engine - Shell Health Check Wrapper
# 调用 SSH 测试网络连通性、服务状态和资源使用率，返回标准化 JSON 格式
# 
# 用法: ./node_health.sh <IP> <SSH_KEY_PATH>

set -euo pipefail

NODE_IP="${1:-}"
SSH_KEY="${2:-$HOME/.ssh/id_ed25519_um870}"

if [ -z "$NODE_IP" ]; then
    echo '{"error":"Missing IP argument"}' >&2
    exit 1
fi

echo "=== Checking node: $NODE_IP ==="

# 1. Ping 测试
PING_RESULT=$(ping -c 1 -W 2 "$NODE_IP" 2>/dev/null | grep 'packets transmitted' || echo "")
if [ $? -eq 0 ]; then
    PING_OK=true
else
    PING_OK=false
fi

# 2. TCP Port 22 (SSH) 测试
NC_EXIT=$(nc -z -w 3 "$NODE_IP" 22 2>&1)
if [ $? -eq 0 ]; then
    SSH_PORT_OPEN=true
    echo "[OK] TCP:22 Open (SSH accessible)"
else
    SSH_PORT_OPEN=false
    echo "[FAIL] TCP:22 Closed or unreachable"
fi

# 3. Remote System Information Gathering via SSH
if [ "$PING_OK" = true ] && [ "$SSH_PORT_OPEN" = true ]; then
    # 尝试运行远程命令收集指标并格式化输出为 JSON
    REMOTE_CMD='hostname; uname -r; uptime | head -1; free -h | awk "/Mem/{print \$2}"; df -h / | awk "NR==2{print \$2, \$4}"'
    
    RESULTS=$(ssh -o StrictHostKeyChecking=no -i "$SSH_KEY" root@"$NODE_IP" "$REMOTE_CMD" 2>/dev/null || echo "FAILED_TO_CONNECT")
    
    if [ "$RESULTS" != "FAILED_TO_CONNECT" ]; then
        HOSTNAME=$(echo "$RESULTS" | head -1)
        KERNEL=$(echo "$RESULTS" | sed -n '2p')
        UPTIME_INFO=$(echo "$RESULTS" | sed -n '3p')
        TOTAL_MEM=$(echo "$RESULTS" | sed -n '4p')
        DISK_TOTAL=$(echo "$RESULTS" | awk '{print $1}')
        DISK_AVAIL=$(echo "$RESULTS" | awk '{print $2}')
        
        # 将 uptime info 解析成 CPU load average
        LOAD=$(echo "$UPTIME_INFO" | sed 's/,//g' | awk '{print $NF}' | head -1)
        echo "[INFO] Hostname: $HOSTNAME, Kernel: $KERNEL, Load: $LOAD"
    else
        HOSTNAME="unknown"
        KERNEL="unknown"
        LOAD="-1"
    fi
    
    JSON_OUTPUT=$(python3 << PYEOF
import json
data = {
    "ip": "$NODE_IP",
    "hostname": "$HOSTNAME",
    "kernel": "$KERNEL",
    "ping_ok": True,
    "ssh_port_open": True,
    "cpu_load_avg_1min": float("$LOAD") if "$LOAD" != "-1" else -1,
    "total_memory_gb": "$TOTAL_MEM".replace("Gi", "").strip() if "$TOTAL_MEM" and "Gi" in "$TOTAL_MEM" else None,
    "disk_total_gb": float("$DISK_TOTAL") if "$DISK_TOTAL" and "." in "$DISK_TOTAL" else None,
    "disk_available_gb": float("$DISK_AVAIL") if "$DISK_AVAIL" and "." in "$DISK_AVAIL" else None,
    "status": "healthy"
}
print(json.dumps(data))
PYEOF
)
    echo "$JSON_OUTPUT"
    
else
    # 如果无法连接，返回简化信息
    echo '{"ip": "'$NODE_IP'", "ping_ok": '$PING_OK', "ssh_port_open": '$SSH_PORT_OPEN', "status": "offline"}'
fi
