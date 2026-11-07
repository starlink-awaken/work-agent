#!/usr/bin/env bash
# mini 侧看护：周期检查 MBP 的 Respire supervisor，不在就把它拉起来。
#
# 为什么需要它（2026-11-07）：
#   MBP 的 supervisor 现在由 gui 域 LaunchAgent（com.local.respire-supervisor-ensure）兜底，
#   但 **gui 域只在图形会话存在时才有** ⇒ MBP 重启后若没有图形登录，没人拉起它。
#   而那台机的 crontab 写入已损坏（`Interrupted system call`）⇒ 装不了自举条目。
#   mini 从不睡眠（pmset: sleep=0）⇒ 由 mini 每 5 分钟检查一次。
#
# 判据用 pidfile + `kill -0`，**不用 `pgrep -f`** ——
#   `pgrep -f` 会匹配到**调用它的那条命令行本身**（远端命令里就写着脚本名）⇒ 永远判定为「在」。
#   pgrep 只作兜底，且用 `[r]` 括号技巧避免自匹配。
#
# 边界：
#   · 只管「拉起」，不管「修」——MBP 上的故障仍要看 `~/Library/Logs/respire-supervisor.log`。
#   · MBP 不可达时静默跳过（不制造噪声、不误报）。
#   · 幂等：supervisor 在 ⇒ 什么都不做。
#
# 用法：
#   bash scripts/respire_mbp_supervisor_watchdog.sh          # 检查并按需拉起
#   RESPIRE_WATCHDOG_TARGET=mbp bash scripts/...             # 换目标机
set -u
export PATH="/usr/sbin:/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin:$PATH"

LOG="${RESPIRE_WATCHDOG_LOG:-$HOME/.local/log/respire-watchdog.log}"
TARGET="${RESPIRE_WATCHDOG_TARGET:-mbp}"
SSH_OPTS=(-o BatchMode=yes -o ConnectTimeout=10
          -o ServerAliveInterval=5 -o ServerAliveCountMax=2)

mkdir -p "$(dirname "$LOG")"
log() { echo "[$(date '+%F %T')] $*" >>"$LOG"; }

# ⚠ 判据在远端执行；退出码非 0 一律当「不可达」，不许折成「不在」。
state=$(ssh "${SSH_OPTS[@]}" "$TARGET" '
  pid=$(cat ~/.local/state/respire-supervisor.pid 2>/dev/null || true)
  if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then echo ALIVE; exit 0; fi
  if pgrep -f "[r]espire-supervisor\.sh$" >/dev/null 2>&1; then echo ALIVE; else echo DEAD; fi
' 2>/dev/null) || state="UNREACHABLE"

case "$state" in
  ALIVE)
    exit 0
    ;;
  UNREACHABLE)
    # ⚠ 不可达 ≠ 不在。分不清就别动，也别记成故障。
    log "$TARGET 不可达，本轮跳过（不判故障）"
    exit 0
    ;;
  *)
    log "$TARGET 上 supervisor 不在 ⇒ 拉起"
    # nohup 让它忽略 SIGHUP ⇒ SSH 会话关闭不会带走它；stdin 接 /dev/null 免得抢终端。
    ssh "${SSH_OPTS[@]}" "$TARGET" \
      'nohup ~/.local/bin/respire-supervisor.sh >>~/Library/Logs/respire-supervisor.log 2>&1 </dev/null &' \
      >/dev/null 2>&1
    sleep 4
    after=$(ssh "${SSH_OPTS[@]}" "$TARGET" '
      pid=$(cat ~/.local/state/respire-supervisor.pid 2>/dev/null || true)
      if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then echo ALIVE; else echo DEAD; fi
    ' 2>/dev/null) || after="UNREACHABLE"
    if [ "$after" = "ALIVE" ]; then
      log "$TARGET 上 supervisor 已拉起 ✓"
    else
      log "⚠ $TARGET 上 supervisor 拉起未成功（after=$after）⇒ 看该机 ~/Library/Logs/respire-supervisor.log"
      exit 1
    fi
    ;;
esac
