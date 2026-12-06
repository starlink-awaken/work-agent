#!/bin/bash
# UM870 巡检：存储水位 / VM 存活 / 备份新鲜度 / worker 健康 / 每日闭环结果 / bot 存活
# 退出码：0 = 全绿；1 = 存在告警项（ISSUES 非空）
set -uo pipefail
PVE_ONLY=0
# 完整巡检默认先试 LAN，只有路由/传输故障才回退 Tailnet。
PVE_TRANSPORT=auto
if [ "$#" -eq 1 ] && [ "$1" = "--pve-only" ]; then
  PVE_ONLY=1
  PVE_TRANSPORT=lan
elif [ "$#" -eq 1 ] && [ "$1" = "--pve-tailnet-only" ]; then
  PVE_ONLY=1
  PVE_TRANSPORT=tailnet
elif [ "$#" -eq 1 ] && [ "$1" = "--pve-auto-only" ]; then
  PVE_ONLY=1
  PVE_TRANSPORT=auto
elif [ "$#" -ne 0 ]; then
  printf '用法：%s [--pve-only | --pve-tailnet-only | --pve-auto-only]\n' "${0##*/}" >&2
  exit 2
fi

BASE="$HOME/Project/work-agent"
PVE_HOST="unit-hv-02.unit.fshwjw.top"
PVE_LAN_IP="192.168.77.10"
PVE_TAILNET_IP="100.100.39.106"
PVE_IP="$PVE_LAN_IP"
[ "$PVE_TRANSPORT" = tailnet ] && PVE_IP="$PVE_TAILNET_IP"
PVE_API="https://$PVE_HOST:8006/api2/json/nodes/exec-host-01"
PVE_CREDENTIAL="$BASE/.secrets/pve-monitor-token"
LOG="/tmp/localbrain-monitor.log"
ISSUES=""

# —— 设备清单（集中在此，便于扩缩；未上线的不要加，否则每天误报）——
BOTS="bot-01:unit-bot-01.starling-lungfish.ts.net bot-02:unit-bot-02.starling-lungfish.ts.net bot-03:unit-bot-03.starling-lungfish.ts.net bot-04:unit-bot-04.starling-lungfish.ts.net bot-05:unit-bot-05.starling-lungfish.ts.net"
WORKERS="101:192.168.77.11 102:192.168.77.12"
# 预期离线名单：每行一个 bot 名（可加 # 注释）。命中的节点掉线不计告警，只在日志标注。
BOT_OFFLINE_LIST="$HOME/.localbrain-bot-expected-offline"

load_pve_credential() {
  python3 - "$PVE_CREDENTIAL" 2>/dev/null <<'PY'
import os
import re
import stat
import sys

fd = os.open(sys.argv[1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
with os.fdopen(fd, "rb") as stream:
    info = os.fstat(stream.fileno())
    if (not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o600
            or info.st_uid != os.geteuid() or info.st_nlink != 1):
        sys.exit(1)
    raw = stream.read(128)
if not re.fullmatch(
    rb"fleet-monitor@pve!um870-monitor=[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}\n?",
    raw,
):
    sys.exit(1)
sys.stdout.write(raw.decode("ascii").rstrip("\n"))
PY
}

pve_get() {
  builtin printf 'Authorization: PVEAPIToken=%s\n' "$PVE_AUTH" |
    /usr/bin/curl -q --noproxy '*' --proto '=https' --resolve "$PVE_HOST:8006:$PVE_IP" \
      --max-time 8 --fail --silent --header @- "$PVE_API$1"
}

pve_checks() (
  # 令牌只在子 shell 生命周期和 curl 的标准输入里使用。
  set +a +x
  unset PVE_AUTH CURL_CA_BUNDLE SSL_CERT_FILE SSL_CERT_DIR
  if ! PVE_AUTH=$(load_pve_credential); then
    printf ' pve-credential-unavailable;'
    return
  fi

  # 1. 存储 >80%
  for st in vm-fast local-lvm; do
    if ! PCT=$(pve_get "/storage/$st/status" | python3 -c '
import json
import math
import sys

data = json.load(sys.stdin)["data"]
used, total = data["used"], data["total"]
if (type(used) not in (int, float) or type(total) not in (int, float)
        or not math.isfinite(used) or not math.isfinite(total)
        or total <= 0 or not 0 <= used <= total):
    raise ValueError("Invalid storage data")
print(int(used * 100 / total))
' 2>/dev/null); then
      ISSUES="$ISSUES storage-$st-unreachable;"
    elif [ "$PCT" -gt 80 ]; then
      ISSUES="$ISSUES storage-$st-${PCT}%;"
    fi
  done

  # 2. 核对 worker VM 是否可见；完整巡检也检查其余可见 VM 的状态。
  if ! VM_ISSUES=$(pve_get /qemu | python3 -c '
import json
import sys

expected = [int(worker.split(":", 1)[0]) for worker in sys.argv[1].split()]
pve_only = sys.argv[2] == "1"
rows = json.load(sys.stdin)["data"]
if not isinstance(rows, list):
    raise ValueError("VM list missing")

seen = set()
down = []
for row in rows:
    vmid = row["vmid"]
    status = row["status"]
    if not (type(vmid) is int or (isinstance(vmid, str) and vmid.isascii() and vmid.isdecimal())):
        raise ValueError("Invalid VM ID")
    vmid = int(vmid)
    if vmid <= 0 or vmid in seen or not isinstance(status, str) or not status.strip():
        raise ValueError("Invalid or duplicate VM row")
    seen.add(vmid)
    if status != "running" and (not pve_only or vmid in expected):
        name = str(vmid) if pve_only else row["name"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Missing VM name")
        down.append(name)

missing = [str(vmid) for vmid in expected if vmid not in seen]
issues = []
if down:
    issues.append("vm-down:" + ",".join(down) + ";")
if missing:
    issues.append("vm-missing:" + ",".join(missing) + ";")
print(" ".join(issues))
' "$WORKERS" "$PVE_ONLY" 2>/dev/null); then
    VM_ISSUES="vm-down:api-fail;"
  fi
  [ -n "$VM_ISSUES" ] && ISSUES="$ISSUES $VM_ISSUES"
  printf '%s' "$ISSUES"
)

# 在读取令牌前验证 TLS 和匿名接口。只在路由/传输失败时尝试尾网；证书或服务错误不掩盖。
pve_probe_route() {
  /usr/bin/env -u CURL_CA_BUNDLE -u SSL_CERT_FILE -u SSL_CERT_DIR \
    /usr/bin/curl -q --noproxy '*' --proto '=https' --resolve "$PVE_HOST:8006:$1" \
      --connect-timeout 2 --max-time 4 --silent --output /dev/null \
      --write-out '%{http_code}' "$PVE_API/qemu"
}

# worker 的管理 Tailnet 入站被 ShieldsUp 明确阻断；家庭侧先试 LAN，
# 只在连接/超时故障时经已固定主机密钥的 PVE Tailnet SSH 从单位 LAN 代测。
# 返回值：200=健康；非 200=服务响应异常；空值=两条观测路径都不可用。
probe_worker_health() {
  local ip="$1" code rc=0
  code=$(/usr/bin/curl -q --noproxy '*' --connect-timeout 2 --max-time 4 \
    --silent --output /dev/null --write-out '%{http_code}' \
    "http://$ip:8080/health") || rc=$?
  if [ "$rc" -eq 0 ] && [ "$code" = "200" ]; then
    printf '200:lan'
    return
  fi
  case "$rc:$code" in
    7:000|28:000|52:000|55:000|56:000)
      ;;
    *)
      printf '%s:lan' "${code:-000}"
      return
      ;;
  esac
  local remote_code
  remote_code=$(/usr/bin/ssh -F /dev/null -o BatchMode=yes -o ConnectTimeout=5 \
    -o StrictHostKeyChecking=yes -o HostKeyAlias="$PVE_TAILNET_IP" \
    -o UserKnownHostsFile="$HOME/.ssh/known_hosts" -o GlobalKnownHostsFile=/dev/null \
    -o IdentitiesOnly=yes "root@$PVE_TAILNET_IP" \
    "/usr/bin/curl -q --noproxy '*' --connect-timeout 2 --max-time 4 --silent --output /dev/null --write-out '%{http_code}' http://$ip:8080/health" 2>/dev/null) || remote_code=""
  case "$remote_code" in
    200) printf '200:pve-tailnet' ;;
    [0-9][0-9][0-9]) printf '%s:pve-tailnet' "$remote_code" ;;
    *) printf '000:no-probe-path' ;;
  esac
}

if [ "$PVE_TRANSPORT" = auto ]; then
  PVE_ROUTE_REPORT=1
  PVE_ROUTE_READY=0
  PVE_TRANSPORT=lan
  PVE_ROUTE_RC=0
  PVE_ROUTE_HTTP=$(pve_probe_route "$PVE_IP") || PVE_ROUTE_RC=$?
  if [ "$PVE_ROUTE_HTTP" = "000" ]; then
    case "$PVE_ROUTE_RC" in
      7|28|52|55|56)
        PVE_TRANSPORT=tailnet
        PVE_IP="$PVE_TAILNET_IP"
        PVE_ROUTE_RC=0
        PVE_ROUTE_HTTP=$(pve_probe_route "$PVE_IP") || PVE_ROUTE_RC=$?
        ;;
    esac
  fi
  if [ "$PVE_ROUTE_RC" -eq 0 ] && [ "$PVE_ROUTE_HTTP" = "401" ]; then
    PVE_ROUTE_READY=1
  elif [ "$PVE_ONLY" -eq 1 ]; then
    if [ "$PVE_ROUTE_RC" -ne 0 ]; then
      printf 'PVE_ONLY_FAILED pve-route-%s-curl-%d;\n' "$PVE_TRANSPORT" "$PVE_ROUTE_RC"
    else
      printf 'PVE_ONLY_FAILED pve-route-%s-http-%s;\n' "$PVE_TRANSPORT" "${PVE_ROUTE_HTTP:-empty}"
    fi
    exit 1
  else
    if [ "$PVE_ROUTE_RC" -ne 0 ]; then
      ISSUES="$ISSUES pve-route-$PVE_TRANSPORT-curl-$PVE_ROUTE_RC;"
    else
      ISSUES="$ISSUES pve-route-$PVE_TRANSPORT-http-${PVE_ROUTE_HTTP:-empty};"
    fi
  fi
else
  PVE_ROUTE_REPORT=0
  PVE_ROUTE_READY=1
fi

if [ "$PVE_ROUTE_READY" -eq 1 ]; then
  ISSUES=$(pve_checks)
fi
if [ "$PVE_ONLY" -eq 1 ]; then
  if [ -n "$ISSUES" ]; then
    printf 'PVE_ONLY_FAILED %s\n' "${ISSUES# }"
    exit 1
  fi
  if [ "$PVE_TRANSPORT" = tailnet ] || [ "$PVE_ROUTE_REPORT" -eq 1 ]; then
    printf 'PVE_ONLY_OK storage=vm-fast,local-lvm vm=101,102 transport=%s\n' "$PVE_TRANSPORT"
  else
    printf 'PVE_ONLY_OK storage=vm-fast,local-lvm vm=101,102\n'
  fi
  exit 0
fi

# 3. 备份 48h 内有新文件
NEW=$(find "$HOME/Backups/um870-dump" -name "*.vma.zst" -mtime -2 2>/dev/null | wc -l | tr -d ' ')
[ "$NEW" -eq 0 ] && ISSUES="$ISSUES backup-stale;"

# 还原演练 90 天提醒：只读取明确写入的 ISO 日期，不自动生成成功日期。
# 更新方式：演练通过后执行 date +%F > "$HOME/.localbrain-last-restore"
DRILL="$HOME/.localbrain-last-restore"
DRILL_DAYS=90
DRILL_DATE=$(head -1 "$DRILL" 2>/dev/null | tr -d '[:space:]')
[ -n "$DRILL_DATE" ] || ISSUES="$ISSUES restore-drill-marker-missing;"
if [ -n "$DRILL_DATE" ]; then
  DRILL_TS=$(date -j -f "%Y-%m-%d" "$DRILL_DATE" +%s 2>/dev/null || date -d "$DRILL_DATE" +%s 2>/dev/null)
  if [ -n "$DRILL_TS" ]; then
    DRILL_AGE=$(( ( $(date +%s) - DRILL_TS ) / 86400 ))
    [ "$DRILL_AGE" -gt "$DRILL_DAYS" ] && ISSUES="$ISSUES restore-drill-overdue;"
  else
    ISSUES="$ISSUES restore-drill-marker-invalid;"
  fi
fi

# 4. worker 健康 + 指标采集
METRICS=""
for w in $WORKERS; do
  wid=${w%%:*}; wip=${w##*:}
  HEALTH=$(probe_worker_health "$wip")
  CODE=${HEALTH%%:*}; PATH_USED=${HEALTH#*:}
  if [ "$CODE" != "200" ]; then
    if [ "$CODE" = "000" ]; then
      ISSUES="$ISSUES worker${wid}-unreachable-from-monitor;"
    else
      ISSUES="$ISSUES worker${wid}-health-http-${CODE};"
    fi
  fi
  METRICS="$METRICS worker${wid}-probe=$PATH_USED"
  # /metrics 是累计计数，只记录不告警（累计值一旦 >0 会永久粘住）
  WTOKEN=$(cut -d= -f2 "$BASE/.secrets/worker-token-$wid" 2>/dev/null)
  [ -n "$WTOKEN" ] && M=$(printf 'X-Token: %s\n' "$WTOKEN" |
    curl -q --noproxy '*' -s --max-time 8 --header @- "http://$wip:8080/metrics" 2>/dev/null | python3 -c "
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
  if [ "$PVE_ROUTE_REPORT" -eq 1 ]; then
    ISSUES="pve-transport=$PVE_TRANSPORT; $ISSUES"
  fi
  osascript -e "display notification \"$ISSUES\" with title \"UM870 巡检告警\" sound name \"Basso\"" 2>/dev/null
  "$BASE/scripts/push_alert.sh" "UM870巡检告警" "$ISSUES"
  exit 1
fi
if [ "$PVE_ROUTE_REPORT" -eq 1 ]; then
  echo "$(date '+%F %T') ALL_OK pve-transport=$PVE_TRANSPORT $RES_INFO ${METRICS}" >> "$LOG"
else
  echo "$(date '+%F %T') ALL_OK $RES_INFO ${METRICS}" >> "$LOG"
fi
