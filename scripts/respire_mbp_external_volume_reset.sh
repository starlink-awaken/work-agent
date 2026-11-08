#!/bin/bash
# MBP 外置介质复位：RTC 定时唤醒 → 安全睡眠 → 唤醒后自动复验
#
# 跑在 MBP 上，必须 root：
#   sudo bash ~/.local/bin/mbp-external-volume-reset.sh
#
# 为什么是「睡眠」而不是「重启」：
#   MBP 的 FileVault 处于 On 且无自动登录，重启会停在 pre-boot 解锁界面；
#   launchd 不起 ⇒ Tailscale 与 sshd 都不起 ⇒ 机器不在身边就是永久失联。
#   安全睡眠（hibernatemode 3）保留 FileVault 解锁状态，唤醒不需密码；
#   唤醒后 Tailscale/sshd 是系统级 LaunchDaemon，自动起来，无需图形登录。
#
# 实测踩过的坑（2026-11-07）：
#   1. screensharingd 持有 PreventSystemSleep 时，root 的 pmset sleepnow 会被静默拒绝；
#      杀掉 screensharingd 后它会在 ~2s 内被客户端自动重连而复活 ⇒ 必须先在【客户端】
#      （mini 上的 Screen Sharing.app）断开，再在本机杀服务端。
#   2. 之前排的 RTC 唤醒若离 sleepnow 只有几秒，会把睡眠腰斩成「睡 5 秒就醒」，
#      看起来像「没睡成」。所以每次复位前必须 cancelall 掉旧的 pmset 唤醒事件。
#   3. 判断「有没有真的睡成」不能只看进程是否冻结 ≥30s：短睡眠也是睡成。
#      判据改为「挂钟跳变 ≥ 10s」。
#
# 副作用（必须对用户讲明）：
#   1. 整机进入安全睡眠，分钟级不可达；
#   2. 屏幕共享会话会被终止（否则 screensharingd 断言挡睡眠）；
#   3. caffeinate 会被终止（只解除防睡眠，不杀 agent 会话）。

set -u

# sudo 下 HOME 通常保留，但若被 always_set_home 覆盖，日志会落到 /var/root
# ⇒ 用 SUDO_USER 反查真实家目录
REAL_HOME="$HOME"
if [ -n "${SUDO_USER:-}" ]; then
  REAL_HOME="$(eval echo ~"$SUDO_USER" 2>/dev/null || echo "$HOME")"
fi

LOG="$REAL_HOME/.local/share/mbp-external-reset.log"
CHECK="$REAL_HOME/.local/bin/mbp-external-volume-check.sh"
mkdir -p "$(dirname "$LOG")"

log() { echo "[$(date '+%F %T')] $*" | tee -a "$LOG"; }

if [ "$(id -u)" -ne 0 ]; then
  log "✗ 需要 root（pmset schedule wake / sleepnow 需要）"
  exit 1
fi

log "=============================================="
log "MBP 外置介质复位开始"
log "=============================================="

# ── 0. 清理：把挂死的外置卷全部卸掉，别留悬着读的挂载点 ──────────────
# ⚠ 只卸「外置物理盘」上的卷；磁盘映像挂载（如 ThinkRail 农场盘）不是外置物理盘，卸了影响推理服务
# ⚠ 判据用 BusProtocol（实测）：外置物理盘 = USB / PCI-Express / Thunderbolt；
#    磁盘映像 = "Disk Image"；内盘 = Internal=true。设备号会漂 ⇒ 一律动态取，不硬编码。
is_external_physical_mount() {
  local mp="$1" bus internal
  bus=$(diskutil info -plist "$mp" 2>/dev/null | plutil -extract BusProtocol raw - 2>/dev/null)
  internal=$(diskutil info -plist "$mp" 2>/dev/null | plutil -extract Internal raw - 2>/dev/null)
  [ "$internal" = "false" ] || return 1
  [ -n "$bus" ] || return 1
  [ "$bus" = "Disk Image" ] && return 1
  return 0
}
log "--- 卸载已挂载的外置物理卷 ---"
for mp in $(mount | perl -ne 'print "$1\n" if m{ on (/Volumes/.*?) \(}'); do
  if is_external_physical_mount "$mp"; then
    log "  unmount force $mp"
    perl -e 'alarm 25; exec @ARGV' diskutil unmount force "$mp" 2>&1 | head -1
  else
    log "  跳过（非外置物理盘）: $mp"
  fi
done
log "  当前 /Volumes: $(ls -1 /Volumes | tr '\n' ' ')"

# ── 1. 清掉旧的 pmset 唤醒事件（否则会把本次睡眠腰斩） ────────────────
log "--- 清理旧的 pmset 唤醒事件 ---"
# ⚠ 正确语法是 `pmset schedule cancelall`（不带 type/date）——`cancelall wake` 会被判为 Usage 错误
pmset schedule cancelall 2>&1 | head -2
pmset -g sched 2>&1 | tee -a "$LOG"

# ── 2. 设定唯一的 RTC 唤醒闹钟：必须在睡之前设定，醒来才有出路 ────────
WAKE_AT="$(date -v+5M '+%m/%d/%Y %H:%M:%S')"
log "计划 RTC 唤醒时刻: $WAKE_AT"
if ! pmset schedule wake "$WAKE_AT"; then
  log "✗ RTC 唤醒设定失败 —— 拒绝继续（没有退路就不睡）"
  exit 2
fi
pmset -g sched 2>&1 | tee -a "$LOG"

# ── 3. 唤醒兜底前提（只读） ──────────────────────────────────────────
log "--- 唤醒前提 ---"
pmset -g 2>&1 | grep -iE "womp|hibernatemode|standby" | tee -a "$LOG"
ifconfig en0 2>&1 | grep -E "ether|status" | tee -a "$LOG"

# ── 4. 释放挡睡眠的断言 ──────────────────────────────────────────────
log "--- 睡眠前的阻塞断言 ---"
pmset -g assertions 2>&1 | grep -iE "PreventSystemSleep" | tee -a "$LOG"
killall screensharingd 2>/dev/null && log "已终止 screensharingd"
killall caffeinate  2>/dev/null && log "已终止 caffeinate"
sleep 4
BLOCKERS="$(pmset -g assertions 2>&1 | grep -iE "PreventSystemSleep" | head -3)"
log "释放后: ${BLOCKERS:-（无 PreventSystemSleep）}"

# ── 5. 发起睡眠 ──────────────────────────────────────────────────────
# 判据：系统睡眠时本进程被冻结，醒来后挂钟会明显前跳。短睡眠也算睡成。
wait_for_suspend() {
  local limit="$1" waited=0 a b d
  while [ "$waited" -lt "$limit" ]; do
    a=$(date +%s)
    sleep 3
    b=$(date +%s)
    d=$((b - a))
    if [ "$d" -ge 10 ]; then
      log "✅ 确认进入过睡眠（进程被冻结 ${d}s）"
      return 0
    fi
    waited=$((waited + d))
  done
  return 1
}

log "发起 pmset sleepnow"
pmset sleepnow 2>&1 | tee -a "$LOG"
if ! wait_for_suspend 30; then
  log "✗ 未能进入睡眠 —— 未做任何破坏性动作，保持现状"
  log "  当前断言: ${BLOCKERS:-（无）}"
  log "--- 抓现场：近 3 分钟睡眠相关日志 ---"
  log show --last 3m --style compact 2>/dev/null \
    | grep -iE "sleep|hibernat|powerd|wake" | grep -viE "wallpaper|figvideo" | head -40 | tee -a "$LOG"
  exit 3
fi

# ── 6. 醒来了：自动复验 ─────────────────────────────────────────────
log "已从睡眠中醒来（$(date '+%F %T')），开始复验外置介质"
if [ -x "$CHECK" ]; then
  bash "$CHECK" 2>&1 | tee -a "$LOG"
else
  log "⚠ 找不到复验脚本: $CHECK"
fi
log "复位流程结束"
