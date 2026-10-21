#!/bin/bash
# preseed-http 绑定范围收敛
#
# 背景（2026-10-21 实测）：com.localbrain.preseed-http 以 --bind 0.0.0.0 提供
#   ~/Project/work-agent/preseed 目录下载，其中含 5 个 .seed 预置文件与 822MB ISO。
#   实测该服务在 127.0.0.1 / 家庭网 / 单位实验网 / Tailscale tailnet 四个接口全部可达。
#   当前 .seed 内的口令已于 2026-10-20 轮换作废，但 bot-04/05 装机后 seed 即可能重新有效，
#   因此在装机窗口之前把绑定收紧到单位实验网接口。
#
# 用法：
#   bash scripts/preseed-http-bind.sh              # 收紧到单位实验网接口（默认 192.168.77.2）
#   bash scripts/preseed-http-bind.sh --rollback   # 恢复到 0.0.0.0
#   bash scripts/preseed-http-bind.sh --bind ADDR  # 收紧到指定地址
#   bash scripts/preseed-http-bind.sh --status     # 只读显示当前状态
#
# 退出码：0=达到目标状态 / 1=失败且已回滚 / 2=参数或环境错误（未改动任何东西）
# 不涉及 rm、rm -rf、分区或网络接口配置修改；plist 改动前必留备份，可一键回滚。

set -u

LABEL="com.localbrain.preseed-http"
PLIST="$HOME/Library/LaunchAgents/${LABEL}.plist"
UNIT_IP="192.168.77.2"
PORT=8088
BACKUP_DIR="$HOME/.local/state/preseed-http-bind"

mode="tighten"
target="$UNIT_IP"

while [ $# -gt 0 ]; do
  case "$1" in
    --rollback) mode="rollback"; target="0.0.0.0"; shift ;;
    --bind) target="${2:-}"; [ -n "$target" ] || { echo "ERROR: --bind 需要地址" >&2; exit 2; }; shift 2 ;;
    --status) mode="status"; shift ;;
    *) echo "ERROR: 未知参数 $1" >&2; exit 2 ;;
  esac
done

current_bind() {
  /usr/libexec/PlistBuddy -c "Print :ProgramArguments:5" "$PLIST" 2>/dev/null || echo "UNKNOWN"
}

if [ "$mode" = "status" ]; then
  echo "plist:   $PLIST"
  echo "bind:    $(current_bind)"
  echo "loaded:  $(launchctl print "gui/$UID/$LABEL" >/dev/null 2>&1 && echo yes || echo no)"
  exit 0
fi

[ -f "$PLIST" ] || { echo "ERROR: 找不到 $PLIST" >&2; exit 2; }

cur="$(current_bind)"
if [ "$cur" = "UNKNOWN" ]; then
  echo "ERROR: 无法读取当前 bind 值，中止（未改动）" >&2
  exit 2
fi

if [ "$cur" = "$target" ]; then
  echo "ALREADY: bind 已是 $target，无需变更"
  exit 0
fi

if [ "$mode" = "tighten" ] && [ "$target" != "0.0.0.0" ]; then
  if ! ifconfig 2>/dev/null | grep -q "inet ${target} "; then
    echo "ERROR: 本机没有 ${target} 接口，收紧后 bot 将无法下载预置文件" >&2
    echo "       （当前可达接口如下）" >&2
    ifconfig 2>/dev/null | awk '/inet /{print "       " $2}' >&2
    exit 2
  fi
fi

# ---- 备份 ----
mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"
stamp="$(date +%Y%m%d-%H%M%S)"
backup="$BACKUP_DIR/${LABEL}.plist.${stamp}.bak"
cp -p "$PLIST" "$backup" || { echo "ERROR: 备份失败，中止（未改动）" >&2; exit 2; }
chmod 600 "$backup"
echo "BACKUP: $backup"

restore() {
  echo "ROLLBACK: 恢复备份 $backup"
  cp -p "$backup" "$PLIST" || return 1
  launchctl bootout "gui/$UID/$LABEL" >/dev/null 2>&1
  launchctl bootstrap "gui/$UID" "$PLIST" >/dev/null 2>&1
  return 0
}

# ---- 改 plist ----
if ! /usr/libexec/PlistBuddy -c "Set :ProgramArguments:5 $target" "$PLIST" >/dev/null 2>&1; then
  echo "ERROR: 写入 plist 失败，已回滚" >&2
  restore || echo "ERROR: 回滚也失败，需手工处理 $PLIST" >&2
  exit 1
fi

# ---- 重载 ----
# launchctl bootout 是异步的：旧进程退出前新进程会因端口占用启动失败，
# KeepAlive 会反复重启并最终把服务拖成不可用。必须等端口真正释放再 bootstrap。
launchctl bootout "gui/$UID/$LABEL" >/dev/null 2>&1
released=0
for i in $(seq 1 30); do
  if ! pgrep -f "http.server ${PORT}" >/dev/null 2>&1; then released=1; break; fi
  sleep 0.5
done
if [ "$released" -ne 1 ]; then
  echo "ERROR: 旧进程 15s 内未退出，端口 ${PORT} 未释放，中止（已回滚）" >&2
  restore || echo "ERROR: 回滚也失败，需手工处理 $PLIST" >&2
  exit 1
fi
echo "RELOAD: 旧进程已退出，端口 ${PORT} 已释放"

if ! launchctl bootstrap "gui/$UID" "$PLIST" >/dev/null 2>&1; then
  echo "ERROR: launchctl bootstrap 失败，已回滚" >&2
  restore || echo "ERROR: 回滚也失败，需手工处理 $PLIST" >&2
  exit 1
fi

# 等服务真正监听上再验证
ready=0
for i in $(seq 1 30); do
  c="$(curl -s -o /dev/null -w '%{http_code}' --max-time 2 "http://${target}:${PORT}/" 2>/dev/null)"
  [ -n "$c" ] && [ "$c" != "000" ] && { ready=1; break; }
  sleep 0.5
done
if [ "$ready" -ne 1 ]; then
  echo "ERROR: 服务在 15s 内未在 ${target}:${PORT} 上就绪，已回滚" >&2
  restore || echo "ERROR: 回滚也失败，需手工处理 $PLIST" >&2
  exit 1
fi
echo "RELOAD: 服务已在 ${target}:${PORT} 就绪"

# ---- 验证 ----
# 家庭网地址动态取（避免硬编码），单位实验网与 tailnet 用固定值
home_ip="$(ifconfig 2>/dev/null | awk '/inet /{split($2,a,"/"); if (a[1] !~ /^127\./ && a[1] !~ /^100\./ && a[1] !~ /^192\.168\.77\./) {print a[1]; exit}}')"

ok=0
probe_list="127.0.0.1|down ${UNIT_IP}|up 100.68.80.44|down"
[ -n "$home_ip" ] && probe_list="${probe_list} ${home_ip}|down"

for probe in $probe_list; do
  addr="${probe%%|*}"
  expect="${probe##*|}"
  code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 4 "http://${addr}:${PORT}/" 2>/dev/null)"
  [ -z "$code" ] && code="000"
  up="down"
  [ "$code" != "000" ] && up="up"
  if [ "$up" = "$expect" ]; then
    echo "VERIFY OK: ${addr}:${PORT} → ${up} (期望 ${expect}, http ${code})"
  else
    echo "VERIFY FAIL: ${addr}:${PORT} → ${up} (期望 ${expect}, http ${code})" >&2
    ok=1
  fi
done

if [ "$ok" -ne 0 ]; then
  echo "ERROR: 验证未通过，已回滚到原状态" >&2
  restore || echo "ERROR: 回滚也失败" >&2
  exit 1
fi

echo "DONE: bind ${cur} → ${target}；回滚命令 bash scripts/preseed-http-bind.sh --rollback"
exit 0
