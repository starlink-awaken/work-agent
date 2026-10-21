#!/bin/bash
# UM870 巡检：存储水位 / VM 存活 / 备份新鲜度 / worker 健康 / 每日闭环结果 / bot 存活
# 退出码：0 = 全绿；1 = 存在告警项（ISSUES 非空）
set -uo pipefail
BASE="$HOME/Project/work-agent"
TOKEN=$(cut -d= -f2 "$BASE/.secrets/pve-token")
API="https://192.168.77.10:8006/api2/json"
H="Authorization: PVEAPIToken=agent@pve!localbrain=$TOKEN"
LOG="/tmp/localbrain-monitor.log"
ISSUES=""

# —— 设备清单（集中在此，便于扩缩；未上线的不要加，否则每天误报）——
BOTS="bot-01:192.168.77.21 bot-02:192.168.77.22 bot-03:192.168.77.23 bot-04:192.168.77.24 bot-05:192.168.77.25"
WORKERS="101:192.168.77.11 102:192.168.77.12"
# 预期离线名单：每行一个 bot 名（可加 # 注释）。命中的节点掉线不计告警，只在日志标注。
BOT_OFFLINE_LIST="$HOME/.localbrain-bot-expected-offline"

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

# 4. worker 健康 + 指标采集
METRICS=""
for w in $WORKERS; do
  wid=${w%%:*}; wip=${w##*:}
  CODE=$(curl -s -o /dev/null -w "%{http_code}" --max-time 8 "http://$wip:8080/health")
  [ "$CODE" != "200" ] && ISSUES="$ISSUES worker${wid}-down;"
  # /metrics 是累计计数，只记录不告警（累计值一旦 >0 会永久粘住）
  WTOKEN=$(cut -d= -f2 "$BASE/.secrets/worker-token-$wid" 2>/dev/null)
  [ -n "$WTOKEN" ] && M=$(curl -s --max-time 8 -H "X-Token: $WTOKEN" "http://$wip:8080/metrics" 2>/dev/null | python3 -c "
import json,sys
try:
    d=json.load(sys.stdin)
    print('tot=%s ok=%s fail=%s rej=%s' % (d.get('total'), d.get('succeeded'), d.get('failed'), d.get('rejected')))
except Exception:
    print('metrics-unreadable')
" 2>/dev/null) || M=""
  [ -n "$M" ] && METRICS="$METRICS w$wid{$M}"
done

# 5. 每日真实闭环结果（对齐 daily_jobs.sh 的退出码语义：只有 succeeded 算通过）
RES_BASE="$HOME/Results/localbrain"
RES_LAST=$(ls -1dt "$RES_BASE"/*/ 2>/dev/null | head -1)
if [ -n "$RES_LAST" ]; then
  RES_DAY=$(basename "$RES_LAST")
  RES_BAD=0; RES_N=0
  for j in "$RES_LAST"*.json; do
    [ -e "$j" ] || continue
    RES_N=$((RES_N+1))
    grep -q '"status":"succeeded"' "$j" || RES_BAD=$((RES_BAD+1))
  done
  if [ "$RES_N" -gt 0 ] && [ "$RES_BAD" -gt 0 ]; then
    ISSUES="$ISSUES daily-jobs-failed:$RES_BAD/$RES_N($RES_DAY);"
  fi
  RES_INFO="daily=$RES_DAY $((RES_N-RES_BAD))/$RES_N ok"
else
  RES_INFO="daily=none"
fi

# 6. bot 裸机节点存活（预期离线名单内的节点跳过告警）
# 注意: macOS 的 nc 必须用 -G 设 connect 超时；-w 只管最终读写，
#       对"无响应主机"不生效，会一直等到系统 SYN 重试耗尽(约 75s/台)
for b in $BOTS; do
  n=${b%%:*}; ip=${b##*:}
  nc -G 2 -w 2 -z "$ip" 22 >/dev/null 2>&1 && continue
  if [ -f "$BOT_OFFLINE_LIST" ] && grep -qE "^[[:space:]]*${n}([[:space:]]*#.*)?$" "$BOT_OFFLINE_LIST"; then
    echo "$(date '+%F %T') expected-offline $n ($ip) 跳过告警（见 ${BOT_OFFLINE_LIST}）" >> "$LOG"
    continue
  fi
  ISSUES="$ISSUES ${n}-down;"
done

echo "$(date '+%F %T') issues=[$ISSUES] $RES_INFO ${METRICS}" >> "$LOG"
if [ -n "$ISSUES" ]; then
  osascript -e "display notification \"$ISSUES\" with title \"UM870 巡检告警\" sound name \"Basso\"" 2>/dev/null
  "$BASE/scripts/push_alert.sh" "UM870巡检告警" "$ISSUES"
  exit 1
fi
echo "$(date '+%F %T') ALL_OK $RES_INFO ${METRICS}" >> "$LOG"
