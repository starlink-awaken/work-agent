#!/usr/bin/env bash
# mini 侧看护：周期检查 MBP 上的三件事，缺了就补上：
#   ① 无头代理（7890）—— 它是【主通道的前置条件】（tailscaled 要靠它连控制面）；
#   ② magpie 网关（3425）—— claude 的 `ANTHROPIC_BASE_URL` 指向它，缺了 claude 直接 ECONNREFUSED；
#   ③ Respire supervisor。
#
# 为什么需要它（2026-11-07）：
#   MBP 的 supervisor 现在由 gui 域 LaunchAgent（com.local.respire-supervisor-ensure）兜底，
#   但 **gui 域只在图形会话存在时才有** ⇒ MBP 重启后若没有图形登录，没人拉起它。
#   而那台机的 crontab 写入已损坏（`Interrupted system call`）⇒ 装不了自举条目。
#   mini 从不睡眠（pmset: sleep=0）⇒ 由 mini 每 5 分钟检查一次。
#   ⚠ **同理**：magpie 的 GUI 应用（`com.yetone.magpie`，也是 Aqua 域）没图形会话也起不来
#   ⇒ 它的 3425 网关就没人 ⇒ claude 直接连不上（实测 2026-11-07 21:05）。
#
# 两条通道（2026-11-07 20:35 起）：
#   ① 主通道   = `ssh mbp`（走 Tailscale，100.68.80.44）。
#   ② 兜底通道 = `ssh -J studio-01 192.168.77.100`（跳板进办公室网段的 LAN 地址）。
#   ⚠ **为什么必须有兜底**：MBP 没有图形会话时，ClashX Meta（菜单栏 GUI 应用）起不来
#     ⇒ 没人监听 127.0.0.1:7890 ⇒ `tailscaled` 连不上控制面 ⇒ **节点 logged out**
#     ⇒ **主通道必然不通**（实测 2026-11-07 20:35：Health = "You are logged out …
#     proxyconnect tcp: dial tcp 127.0.0.1:7890: connect: connection refused"）
#     ⇒ ⇒ 只剩「跳板 → LAN 地址」这条路能进机器 ⇒ ⇒ **兜底不是冗余，是那段时间唯一的生路**。
#   ⚠ **两机状态分开取证**：兜底通道只用来「执行动作」；判定一律以目标机自己的读数为准
#     ⇒ 禁止拿 mini 的读数替 MBP 下结论（§5.60：先问「尺子坏了还是东西坏了」）。
#
# 判据用 pidfile + `kill -0`，**不用 `pgrep -f`** ——
#   `pgrep -f` 会匹配到**调用它的那条命令行本身**（远端命令里就写着脚本名）⇒ 永远判定为「在」。
#   pgrep 只作兜底，且用 `[r]` 括号技巧避免自匹配。
#
# 边界：
#   · 只管「拉起」，不管「修」——MBP 上的故障仍要看 `~/Library/Logs/respire-supervisor.log`。
#   · 目标机不可达时静默跳过（不制造噪声、不误报）：**不可达 ≠ 不在**。
#   · 幂等：supervisor 在 ⇒ 什么都不做。
#   · 日志只在「状态或通道变化」时记一行 ⇒ 每 5 分钟一轮也不刷屏。
#
# 用法：
#   bash scripts/respire_mbp_supervisor_watchdog.sh          # 检查并按需拉起
#   RESPIRE_WATCHDOG_TARGET=mbp bash scripts/...             # 换目标机
#   RESPIRE_WATCHDOG_FALLBACK_JUMP= RESPIRE_WATCHDOG_FALLBACK_HOST= bash scripts/...   # 关掉兜底通道
set -u
export PATH="/usr/sbin:/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin:$PATH"

LOG="${RESPIRE_WATCHDOG_LOG:-$HOME/.local/log/respire-watchdog.log}"
STATE_FILE="${RESPIRE_WATCHDOG_STATE:-$HOME/.local/state/respire-watchdog.state}"
PROXY_STATE_FILE="${RESPIRE_WATCHDOG_PROXY_STATE:-$HOME/.local/state/respire-watchdog-proxy.state}"
GATEWAY_STATE_FILE="${RESPIRE_WATCHDOG_GATEWAY_STATE:-$HOME/.local/state/respire-watchdog-gateway.state}"
TARGET="${RESPIRE_WATCHDOG_TARGET:-mbp}"
FALLBACK_JUMP="${RESPIRE_WATCHDOG_FALLBACK_JUMP:-studio-01}"
FALLBACK_HOST="${RESPIRE_WATCHDOG_FALLBACK_HOST:-192.168.77.100}"
SSH_OPTS=(-o BatchMode=yes -o ConnectTimeout=10
          -o ServerAliveInterval=5 -o ServerAliveCountMax=2)

mkdir -p "$(dirname "$LOG")" "$(dirname "$STATE_FILE")"
log() { echo "[$(date '+%F %T')] $*" >>"$LOG"; }

TMP_OUT="$(mktemp -t respire-watchdog.XXXXXX)"
trap 'rm -f "$TMP_OUT"' EXIT

CHANNEL="none"
REMOTE_OUT=""

# 只在「状态或通道变化时」记一行 —— 避免每 5 分钟刷屏。
# ⚠ 代理与 supervisor 各用一份状态文件 —— 共用会互相顶掉对方 ⇒ 每轮都判成「变了」⇒ 又刷屏。
note_state() {  # $1 = 状态标记
  local cur="$1 [$CHANNEL]"
  local prev=""
  if [ -f "$STATE_FILE" ]; then
    prev="$(cat "$STATE_FILE" 2>/dev/null || true)"
  fi
  if [ "$cur" != "$prev" ]; then
    log "$cur"
    printf '%s' "$cur" >"$STATE_FILE"
  fi
}

note_proxy() {  # $1 = 状态标记
  local cur="$1 [$CHANNEL]"
  local prev=""
  if [ -f "$PROXY_STATE_FILE" ]; then
    prev="$(cat "$PROXY_STATE_FILE" 2>/dev/null || true)"
  fi
  if [ "$cur" != "$prev" ]; then
    log "$cur"
    printf '%s' "$cur" >"$PROXY_STATE_FILE"
  fi
}

note_gateway() {  # $1 = 状态标记
  local cur="$1 [$CHANNEL]"
  local prev=""
  if [ -f "$GATEWAY_STATE_FILE" ]; then
    prev="$(cat "$GATEWAY_STATE_FILE" 2>/dev/null || true)"
  fi
  if [ "$cur" != "$prev" ]; then
    log "$cur"
    printf '%s' "$cur" >"$GATEWAY_STATE_FILE"
  fi
}

# 走主通道；失败走兜底通道（跳板 → 同网段 LAN 地址）。
# ⚠ 输出走全局 REMOTE_OUT 而不是 stdout —— 命令替换会把赋值留在子 shell 里，通道信息就丢了。
run_remote() {  # $1 = 远端命令
  local cmd="$1"
  : >"$TMP_OUT"
  if ssh "${SSH_OPTS[@]}" "$TARGET" "$cmd" >"$TMP_OUT" 2>/dev/null; then
    CHANNEL="primary($TARGET)"
    REMOTE_OUT="$(cat "$TMP_OUT")"
    return 0
  fi
  if [ -n "$FALLBACK_JUMP" ] && [ -n "$FALLBACK_HOST" ]; then
    if ssh "${SSH_OPTS[@]}" -J "$FALLBACK_JUMP" "$FALLBACK_HOST" "$cmd" >"$TMP_OUT" 2>/dev/null; then
      CHANNEL="fallback($FALLBACK_JUMP->$FALLBACK_HOST)"
      REMOTE_OUT="$(cat "$TMP_OUT")"
      return 0
    fi
  fi
  CHANNEL="none"
  REMOTE_OUT=""
  return 1
}

# ── ① 代理（主通道的前置条件）────────────────────────────────
# MBP 无图形会话 ⇒ ClashX Meta 起不来 ⇒ 7890 无人监听 ⇒ tailscaled 连不上控制面
# ⇒ 节点 logged out ⇒ 主通道死 ⇒ 必须有人把代理拉起来，通道才可能活。
# ⚠ 无头内核用的是静态出口（不需要联网拉订阅）⇒ 无图形会话也能起。
if run_remote '
  if lsof -nP -iTCP:7890 -sTCP:LISTEN >/dev/null 2>&1; then echo UP; exit 0; fi
  if pgrep -f "[C]lashX Meta.app/Contents/MacOS" >/dev/null 2>&1; then echo GUI; exit 0; fi
  if [ -x "$HOME/.local/bin/mbp-headless-proxy.sh" ]; then echo DOWN; else echo MISSING; fi
'; then
  case "$REMOTE_OUT" in
    UP)
      note_proxy "代理在（7890 有人监听）"
      ;;
    GUI)
      # ⚠ ClashX 的内核【内嵌在 GUI 进程里】⇒ 我们的无头守护会主动让位 ⇒ 拉不起来
      #   ⇒ 这一档只能靠人看一眼 ClashX（它的 dashboard 在 9090）。
      note_proxy "⚠ ClashX GUI 在跑但 7890 无人监听（无头内核会自动让位 ⇒ 需人看一眼 ClashX）"
      ;;
    DOWN)
      log "无头代理未在跑（通道=$CHANNEL）⇒ 拉起"
      run_remote 'nohup ~/.local/bin/mbp-headless-proxy.sh >>~/.local/share/mbp-headless-proxy.out 2>&1 </dev/null &' >/dev/null
      sleep 3
      note_proxy "代理已拉起"
      ;;
    MISSING)
      note_proxy "⚠ 目标机上没有无头代理脚本（需部署 scripts/respire_mbp_headless_proxy.sh）"
      ;;
  esac
fi

# ── ② magpie 网关（claude 的 ANTHROPIC_BASE_URL 指向它）────────
# ⚠ 无图形会话 ⇒ GUI 版 magpie 起不来（Aqua 域 LaunchAgent 只在图形会话存在时才有）
#   ⇒ 3425 无人监听 ⇒ claude 的 `http://127.0.0.1:3425` 直接 ECONNREFUSED（实测 21:05）。
#   ⇒ 由 dotfiles 的既有守护接管（`magpie-gateway-supervise.sh` ⇒ 它调 ensure.sh 拉
#     `magpie tui`；⚠ 事实源在 dotfiles 仓，本仓不另造一份 —— 避免「两份实现」漂移）。
if run_remote '
  if lsof -nP -iTCP:3425 -sTCP:LISTEN >/dev/null 2>&1; then echo UP; exit 0; fi
  if pgrep -f "[m]agpie-gateway-supervise" >/dev/null 2>&1; then echo RUNNING; exit 0; fi
  if [ -x "$HOME/.local/bin/magpie-gateway-supervise.sh" ]; then echo DOWN; else echo MISSING; fi
'; then
  case "$REMOTE_OUT" in
    UP)
      note_gateway "magpie 网关在（3425 有人监听）"
      ;;
    RUNNING)
      # 守护循环还活着 ⇒ 它下一轮（≤60s）会把网关拉起来 ⇒ 本轮不用动。
      note_gateway "magpie 网关暂空（守护循环在跑 ⇒ 下一轮自愈）"
      ;;
    DOWN)
      log "magpie 网关未在跑（通道=$CHANNEL）⇒ 拉起 dotfiles 的守护循环"
      run_remote 'nohup ~/.local/bin/magpie-gateway-supervise.sh >/dev/null 2>&1 </dev/null &' >/dev/null
      sleep 5
      note_gateway "magpie 网关守护已拉起"
      ;;
    MISSING)
      note_gateway "⚠ 目标机上没有 magpie 网关守护（需从 dotfiles 仓部署 bin/magpie-gateway-supervise.sh）"
      ;;
  esac
fi

# ── ③ supervisor ─────────────────────────────────────────────
if run_remote '
  pid=$(cat ~/.local/state/respire-supervisor.pid 2>/dev/null || true)
  if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then echo ALIVE; exit 0; fi
  if pgrep -f "[r]espire-supervisor\.sh$" >/dev/null 2>&1; then echo ALIVE; else echo DEAD; fi
'; then
  state="$REMOTE_OUT"
else
  state="UNREACHABLE"
fi

case "$state" in
  ALIVE)
    note_state "supervisor 在"
    exit 0
    ;;
  UNREACHABLE)
    # ⚠ 不可达 ≠ 不在。分不清就别动，也别记成故障。
    note_state "目标不可达 · 本轮跳过（不判故障）"
    exit 0
    ;;
  *)
    log "supervisor 不在（通道=$CHANNEL）⇒ 拉起"
    # nohup 让它忽略 SIGHUP ⇒ SSH 会话关闭不会带走它；stdin 接 /dev/null 免得抢终端。
    run_remote 'nohup ~/.local/bin/respire-supervisor.sh >>~/Library/Logs/respire-supervisor.log 2>&1 </dev/null &' >/dev/null
    sleep 4
    if run_remote '
      pid=$(cat ~/.local/state/respire-supervisor.pid 2>/dev/null || true)
      if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then echo ALIVE; else echo DEAD; fi
    '; then
      after="$REMOTE_OUT"
    else
      after="UNREACHABLE"
    fi
    if [ "$after" = "ALIVE" ]; then
      log "supervisor 已拉起 ✓（通道=$CHANNEL）"
      note_state "supervisor 在"
    else
      log "⚠ supervisor 拉起未成功（after=$after · 通道=$CHANNEL）⇒ 看该机 ~/Library/Logs/respire-supervisor.log"
      note_state "supervisor 拉起未成功"
      exit 1
    fi
    ;;
esac
