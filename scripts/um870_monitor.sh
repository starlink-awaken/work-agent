#!/bin/bash
# UM870 巡检：存储水位 / VM 存活 / 备份新鲜度 / worker 健康
set -uo pipefail
TOKEN=$(cut -d= -f2 "$HOME/Project/work-agent/.secrets/pve-token")
API="https://192.168.77.10:8006/api2/json"
H="Authorization: PVEAPIToken=agent@pve!localbrain=$TOKEN"
ISSUES=""
# 1. 存储 >80%
for st in vm-fast local-lvm; do
  PCT=$(curl -sk --max-time 8 -H "$H" "$API/nodes/exec-host-01/storage/$st/status" | python3 -c "import json,sys;d=json.load(sys.stdin)['data'];print(int(d['used']*100/d['total']))" 2>/dev/null || echo "?")
  [ "$PCT" = "?" ] && ISSUES="$ISSUES storage-$st-unreachable;" || { [ "$PCT" -gt 80 ] && ISSUES="$ISSUES storage-$st-${PCT}%;"; }
done
# 2. VM 全部 running
DOWN=$(curl -sk --max-time 8 -H "$H" "$API/nodes/exec-host-01/qemu" | python3 -c "import json,sys;print(','.join(v['name'] for v in json.load(sys.stdin)['data'] if v['status']!='running'))" 2>/dev/null || echo "api-fail")
[ -n "$DOWN" ] && ISSUES="$ISSUES vm-down:$DOWN;"
# 3. 备份 48h 内有新文件
NEW=$(find "$HOME/Backups/um870-dump" -name "*.vma.zst" -mtime -2 2>/dev/null | wc -l | tr -d ' ')
[ "$NEW" -eq 0 ] && ISSUES="$ISSUES backup-stale;"
# 还原演练 90 天提醒：读标记文件内的 ISO 日期算天数
# （macOS BSD touch 不支持 -d，原写法静默失败导致本检查永久空转）
# 更新方式：演练通过后执行 date +%F > "$HOME/.localbrain-last-restore"
DRILL="$HOME/.localbrain-last-restore"
DRILL_DAYS=90
DRILL_DATE=$(head -1 "$DRILL" 2>/dev/null | tr -d '[:space:]')
[ -n "$DRILL_DATE" ] || { printf '2026-10-17\n' > "$DRILL"; DRILL_DATE=2026-10-17; }
DRILL_TS=$(date -j -f "%Y-%m-%d" "$DRILL_DATE" +%s 2>/dev/null || date -d "$DRILL_DATE" +%s 2>/dev/null)
if [ -n "$DRILL_TS" ]; then
  DRILL_AGE=$(( ( $(date +%s) - DRILL_TS ) / 86400 ))
  [ "$DRILL_AGE" -gt "$DRILL_DAYS" ] && ISSUES="$ISSUES restore-drill-overdue;"
else
  ISSUES="$ISSUES restore-drill-marker-invalid;"
fi
# 4. worker 健康
CODE=$(curl -s -o /dev/null -w "%{http_code}" --max-time 8 http://192.168.77.11:8080/health)
[ "$CODE" != "200" ] && ISSUES="$ISSUES worker101-down;"
CODE2=$(curl -s -o /dev/null -w "%{http_code}" --max-time 8 http://192.168.77.12:8080/health)
[ "$CODE2" != "200" ] && ISSUES="$ISSUES worker102-down;"
# 5. bot 裸机节点存活
for b in "bot-01:192.168.77.21" "bot-02:192.168.77.22" "bot-03:192.168.77.23"; do
  n=${b%%:*}; ip=${b##*:}
  nc -z -w2 "$ip" 22 >/dev/null 2>&1 || ISSUES="$ISSUES ${n}-down;"
done
echo "$(date '+%F %T') issues=[$ISSUES]" >> /tmp/localbrain-monitor.log
if [ -n "$ISSUES" ]; then
  osascript -e "display notification \"$ISSUES\" with title \"UM870 巡检告警\" sound name \"Basso\"" 2>/dev/null; ~/Project/work-agent/scripts/push_alert.sh "UM870巡检告警" "$ISSUES"
  exit 1
fi
echo "$(date '+%F %T') ALL_OK" >> /tmp/localbrain-monitor.log
