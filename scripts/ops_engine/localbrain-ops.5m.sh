#!/bin/bash
# LocalBrain Ops Engine - SwiftBar 插件
#
# 数据源：~/.localbrain/ops/latest_dashboard.json（由 ops engine 的 --once 周期写入）
# 引擎入口：<repo>/scripts/ops_engine/main.py --once
#
# 约定：插件只读快照，不在渲染路径里做网络采集（SwiftBar 渲染有超时约束）。
#       数据过期时给出「立即刷新」动作项，由用户点击触发一次 --once。
set -uo pipefail

ENGINE_DIR="$HOME/Project/work-agent/scripts/ops_engine"
PYTHON_BIN="/usr/bin/python3"
SNAPSHOT="$HOME/.localbrain/ops/latest_dashboard.json"
REFRESH_LOG="/tmp/localbrain-engine-cron.log"
STALE_MINUTES=10

if [ ! -f "$SNAPSHOT" ]; then
    echo "LocalBrain Ops ⚪ 无数据"
    echo "---"
    echo "快照不存在：$SNAPSHOT"
    echo "立即刷新 | bash=\"$PYTHON_BIN $ENGINE_DIR/main.py --once > $REFRESH_LOG 2>&1\" refresh=true"
    exit 0
fi

# 数据是否过期
if [ "$(find "$SNAPSHOT" -mmin +$STALE_MINUTES 2>/dev/null)" ]; then
    STALE=true
else
    STALE=false
fi

ONLINE=$(jq -r '.nodes_online // 0' "$SNAPSHOT" 2>/dev/null || echo 0)
TOTAL=$(jq -r '.total_nodes_checked // 0' "$SNAPSHOT" 2>/dev/null || echo 0)
TS=$(jq -r '.timestamp // "unknown"' "$SNAPSHOT" 2>/dev/null || echo unknown)
ALERTS=$(jq -r '.latest_alerts | length' "$SNAPSHOT" 2>/dev/null || echo 0)
MAXT=$(jq -r '.max_temp_c // empty' "$SNAPSHOT" 2>/dev/null)

# 菜单栏温度角标：≥80°C 标 🔥，其余 🌡
TEMP_TAG=""
if [ -n "$MAXT" ]; then
    if [ "${MAXT%.*}" -ge 80 ] 2>/dev/null; then
        TEMP_TAG=" 🔥${MAXT}°C"
    else
        TEMP_TAG=" 🌡${MAXT}°C"
    fi
fi

if [ "$STALE" = "true" ]; then
    printf "LocalBrain Ops 🟡 %s/%s 离线（数据 %s 过期）%s\n" "$ONLINE" "$TOTAL" "$TS" "$TEMP_TAG"
else
    printf "LocalBrain Ops 🟢 %s/%s 在线%s\n" "$ONLINE" "$TOTAL" "$TEMP_TAG"
fi

echo "---"
echo "采集时间：$TS"
echo "未处理告警：$ALERTS"
if [ -n "$MAXT" ]; then
    MAXT_NODE=$(jq -r '[.node_details | to_entries[] | select(.value.metrics.max_temp_c != null)] | max_by(.value.metrics.max_temp_c) | .key // "?"' "$SNAPSHOT" 2>/dev/null)
    echo "全舰队最高温：${MAXT}°C（${MAXT_NODE}）"
fi

ALERT_LINES=$(jq -r '.latest_alerts[]? | "  [\(.severity)] \(.node_ip) \(.message)"' "$SNAPSHOT" 2>/dev/null)
if [ -n "$ALERT_LINES" ]; then
    echo "---"
    printf '%s\n' "$ALERT_LINES"
fi

echo "---"
for ip in $(jq -r '.node_details | keys[]' "$SNAPSHOT" 2>/dev/null); do
    HOST=$(jq -r --arg ip "$ip" '.node_details[$ip].hostname // "?"' "$SNAPSHOT" 2>/dev/null)
    ROLE=$(jq -r --arg ip "$ip" '.node_details[$ip].role // "?"' "$SNAPSHOT" 2>/dev/null)
    ONLINE_FLAG=$(jq -r --arg ip "$ip" '.node_details[$ip].is_online // false' "$SNAPSHOT" 2>/dev/null)
    CPU=$(jq -r --arg ip "$ip" '.node_details[$ip].metrics.cpu_load // "n/a"' "$SNAPSHOT" 2>/dev/null)
    MEM=$(jq -r --arg ip "$ip" '.node_details[$ip].metrics.mem_usage_pct // "n/a"' "$SNAPSHOT" 2>/dev/null)
    FREE=$(jq -r --arg ip "$ip" '.node_details[$ip].metrics.disk_free_gb // "n/a"' "$SNAPSHOT" 2>/dev/null)
    TOTAL_D=$(jq -r --arg ip "$ip" '.node_details[$ip].metrics.disk_total_gb // "n/a"' "$SNAPSHOT" 2>/dev/null)
    MAXTN=$(jq -r --arg ip "$ip" '.node_details[$ip].metrics.max_temp_c // empty' "$SNAPSHOT" 2>/dev/null)
    TEMP_STR=""
    if [ -n "$MAXTN" ]; then
        if [ "${MAXTN%.*}" -ge 80 ] 2>/dev/null; then
            TEMP_STR=" · 🔥${MAXTN}°C"
        else
            TEMP_STR=" · 🌡${MAXTN}°C"
        fi
    fi

    if [ "$ONLINE_FLAG" = "true" ]; then
        MARK="●"
    else
        MARK="○"
    fi
    printf "%s %s (%s · %s)\n" "$MARK" "$HOST" "$ip" "$ROLE"
    printf "    CPU %s · 内存 %s%% · 磁盘 %s/%s GB%s\n" "$CPU" "$MEM" "$FREE" "$TOTAL_D" "$TEMP_STR"
done

echo "---"
echo "立即刷新 | bash=\"$PYTHON_BIN $ENGINE_DIR/main.py --once > $REFRESH_LOG 2>&1\" refresh=true"
echo "引擎日志 | terminal=true"
echo "---"
echo "快照：$SNAPSHOT"
