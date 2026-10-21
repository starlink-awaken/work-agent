#!/bin/bash
# LocalBrain Ops Engine - SwiftBar Plugin Entry Point
# 负责将 Python 采集到的 JSON 数据渲染成可点击的 macOS 菜单栏视图
#
# Usage: python3 ~/local-brain-ops/main.py (后台守护进程)
#        ~/local-brain-ops/ops-menu.sh (SwiftBar 定时调用渲染 UI)

set -euo pipefail

PLUGIN_PATH="$HOME/local-brain-ops/data/latest_dashboard.json"
DB_PATH="$HOME/localbrain-ops/data/ops.db"

# 如果没有运行过引擎或数据过期，强制触发一次完整巡检
if [ ! -f "$PLUGIN_PATH" ] || [ "$(find "$PLUGIN_PATH" -mmin +15)" ]; then
    echo "⏳ Triggering initial full check cycle..."
    cd ~/local-brain-ops && python3 main.py --once > /tmp/localbrain-engine-cron.log 2>&1 &
fi

# 如果文件存在且是有效的 JSON，则渲染 UI
if [ -f "$PLUGIN_PATH" ] && jq . "$PLUGIN_PATH" >/dev/null 2>&1; then
    TOTAL_CHECKED=$(jq -r '.total_nodes_checked' "$PLUGIN_PATH")
    ONLINE_COUNT=$(jq -r '.nodes_online' "$PLUGIN_PATH")
    TIMESTAMP=$(jq -r '.timestamp' "$PLUGIN_PATH")
    
    # 一级标题：状态概览
    printf "%s 🟢 %d/%d Up | \n\n" "LocalBrain Ops" "$ONLINE_COUNT" "$TOTAL_CHECKED"
    
    # 二级节点列表
    for ip in $(jq -r '.node_details | keys[]' "$PLUGIN_PATH"); do
        HOSTNAME=$(jq -r ".node_details[\"$ip\"].role // \"idle\"" "$PLUGIN_PATH")
        
        printf "\n--- %s (%s) ---\n" "$ip" "$HOSTNAME"
        
        CPU=$(jq -r ".node_details[\"$ip\"].metrics.cpu_load // \"Unknown\"" "$PLUGIN_PATH")
        MEM=$(jq -r ".node_details[\"$ip\"].metrics.mem_usage_pct // \"0.00\"" "$PLUGIN_PATH")
        DISK=$(jq -r ".node_details[\"$ip\"].metrics.disk_free_gb // \"0.00\"" "$PLUGIN_PATH")
        
        if [ "$CPU" != "Unknown" ]; then
            printf "> CPU Load: %.2f, Mem Usage: %.1f%%, Disk Free: %sGB\n" "$CPU" "$MEM" "$DISK"
        else
            printf "> CPU: N/A, Mem: N/A, Disk Free: %sGB\n" "$DISK"
        fi
        
        # 提供直接连接选项
        printf "\t🔗 ssh root@%s | action=\"%s\" title=\"Connect to %s\"\n\n" "$ip" "ssh root@$ip" "$ip"
    done
    
    # 最新告警展示
    ALERTS_JSON=$(jq -c '.latest_alerts[]?' "$PLUGIN_PATH" 2>/dev/null || true)
    if [ -n "$ALERTS_JSON" ]; then
        printf "\n--- Active Alerts ---\n"
        while IFS= read -r alert; do
            echo "🚨 $alert"
        done <<< "$ALERTS_JSON"
    fi
    
    # 底部操作按钮组
    printf "\n🔄 Refresh Now | refresh=true\n"
    printf "📋 View Full DB  | action=\"%s\" title=\"Open SQLite DB locally\"\n" "open -a /Applications/DbBrowser.app '$DB_PATH'"
else
    echo "❌ Data unavailable. Run engine manually."
fi
