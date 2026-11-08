#!/usr/bin/env bash
# 无头代理守护（2026-11-07 新增）
#
# 背景：MBP 断电复位后停在 FileVault 自动解锁 + 登录窗口（0 个图形用户）
#   ⇒ ClashX Meta（菜单栏 GUI 应用）没起来 ⇒ 无人监听 127.0.0.1:7890
#   ⇒ 系统代理指向空端口 ⇒ tailscaled 连不上控制面 ⇒ 节点 logged out
#   ⇒ mini 侧看护（ssh mbp = Tailscale）够不着这台机。
# 手段：用 Homebrew 装的 mihomo 无头接管 7890，配置沿用 ClashX 自己的
#   ~/.config/clash/profiles/work.yaml（静态出口，不需要联网拉订阅）。
# 让位：一旦 ClashX Meta GUI 进程出现，立即停掉无头内核并退出，把 7890 交回 GUI 托管。
# ⚠ 让位节奏要快（轮询 1 秒）—— ClashX Meta 的内核是**内嵌在 GUI 进程里**的
#   （App 包内没有独立核心二进制 ⇒ 它自己也要绑 7890）⇒ 我们必须先松手，它才绑得上。
# ⚠ 本机已装的 ClashX Meta 在**两台机上都有**（mini 上同样有），但只有 MBP 这台被本脚本接管。
set -u

CONF_DIR="$HOME/.config/clash"
CFG="$CONF_DIR/profiles/work.yaml"
BIN="/opt/homebrew/bin/mihomo"
LOG="$HOME/.local/share/mbp-headless-proxy.log"

log() { echo "[$(date '+%F %T')] $*" >>"$LOG"; }

[ -x "$BIN" ] || { log "mihomo 不在 $BIN ⇒ 退出"; exit 1; }
[ -f "$CFG" ] || { log "配置不在 $CFG ⇒ 退出"; exit 1; }

clash_gui_up() { pgrep -f "[C]lashX Meta.app/Contents/MacOS" >/dev/null 2>&1; }

while :; do
  if clash_gui_up; then
    log "ClashX Meta GUI 在跑 ⇒ 无头内核让位退出"
    exit 0
  fi
  if lsof -nP -iTCP:7890 -sTCP:LISTEN >/dev/null 2>&1; then
    log "7890 已被别的实例占用 ⇒ 等它退出"
    sleep 5
    continue
  fi

  log "启动无头 mihomo（mixed-port 7890；external-controller 改 9091 避免与 ClashX 抢 9090）"
  "$BIN" -d "$CONF_DIR" -f "$CFG" -ext-ctl 127.0.0.1:9091 >>"$LOG" 2>&1 &
  core=$!

  while :; do
    st=$(ps -o stat= -p "$core" 2>/dev/null | tr -d ' ')
    [ -z "$st" ] && break
    case "$st" in Z*) break;; esac
    if clash_gui_up; then
      log "ClashX Meta GUI 出现 ⇒ 停掉无头内核并让位"
      kill "$core" 2>/dev/null
      wait "$core" 2>/dev/null
      exit 0
    fi
    sleep 1
  done

  wait "$core" 2>/dev/null
  rc=$?
  log "无头内核已退出（rc=$rc）⇒ 5 秒后重试"
  sleep 5
done
