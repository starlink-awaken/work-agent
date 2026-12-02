#!/bin/bash
# 在目标 Mac mini 上执行（macOS），输出只读盘点信息
# 覆盖：硬件 / 磁盘 / SSH / 已装 LaunchAgent / crontab / 运行契约标记
# 只读：不启停任何服务、不改任何配置。
echo "### $(hostname)"
system_profiler SPHardwareDataType 2>/dev/null | grep -E "Model Name|Model Identifier|Chip|Processor|Cores|Memory|Serial"
sw_vers | tr '\n' ' '; echo
DISK_OUTPUT="$(diskutil list 2>&1)"
DISK_STATUS=$?
if [ "$DISK_STATUS" -eq 0 ]; then
  printf '%s\n' "$DISK_OUTPUT" | grep -E "^/dev|TOKEN" | head -6
else
  DISK_REASON="$(printf '%s\n' "$DISK_OUTPUT" | head -1)"
  echo "DISK_INVENTORY: UNJUDGEABLE (${DISK_REASON:-diskutil list failed})"
fi
df -h / | tail -1
SSH_READY_OUTPUT="$(systemsetup -getremotelogin 2>&1)"
SSH_READY_STATUS=$?
if [ "$SSH_READY_STATUS" -eq 0 ] && [[ "$SSH_READY_OUTPUT" == "Remote Login: On" || "$SSH_READY_OUTPUT" == "Remote Login: Off" ]]; then
  echo "SSH_READY: $SSH_READY_OUTPUT"
else
  echo "SSH_READY: UNJUDGEABLE"
fi

# ── 已装 LaunchAgent ─────────────────────────────────────────────
# AGENTS.md 里的快照必腐，运行态以本命令为准。
LA_DIR="$HOME/Library/LaunchAgents"
if [ -d "$LA_DIR" ]; then
  echo "### LAUNCHAGENTS (user: $LA_DIR)"
  # 只计顶层 plist；archived/disabled 目录和备份文件不是已安装 plist。
  if PLIST_PATHS="$(find "$LA_DIR" -maxdepth 1 -name '*.plist' -print 2>/dev/null)"; then
    PLIST_NAMES="$(printf '%s\n' "$PLIST_PATHS" | sed 's|.*/||; s/\.plist$//' | sort)"
    TOTAL_PLISTS="$(printf '%s\n' "$PLIST_NAMES" | awk 'NF { n++ } END { print n+0 }')"
    COM_LOCAL_NAMES="$(printf '%s\n' "$PLIST_NAMES" | grep '^com\.local\.' || true)"
    COM_LOCAL_COUNT="$(printf '%s\n' "$COM_LOCAL_NAMES" | awk 'NF { n++ } END { print n+0 }')"
    echo "PLIST_FILES: $TOTAL_PLISTS"
    echo "com.local.* plist files: $COM_LOCAL_COUNT"
    if [ -n "$PLIST_NAMES" ]; then
      printf '%s\n' "$PLIST_NAMES" | sed 's/^/  - /'
    fi
  else
    echo "LAUNCHAGENTS: UNJUDGEABLE (plist enumeration failed)"
  fi
else
  echo "### LAUNCHAGENTS: UNJUDGEABLE (directory missing: $LA_DIR)"
fi

# ── crontab ───────────────────────────────────────────────────────
# 单位/omostation/Workspace 的条目不在本仓职责内，只标出处便于归因。
echo "### CRONTAB"
CRON_OUTPUT="$(crontab -l 2>&1)"
CRON_STATUS=$?
CRON_UNREADABLE=0
if [ "$CRON_STATUS" -eq 0 ]; then
  CRON_RAW="$(printf '%s\n' "$CRON_OUTPUT" | grep -v '^#' | grep -v '^$')"
elif printf '%s\n' "$CRON_OUTPUT" | grep -Eiq '^crontab: no crontab for '; then
  CRON_RAW=""
else
  CRON_RAW=""
  CRON_UNREADABLE=1
fi
if [ "$CRON_UNREADABLE" -eq 1 ]; then
  echo "CRONTAB: UNJUDGEABLE"
elif [ -z "$CRON_RAW" ]; then
  echo "（无条目）"
else
  echo "TOTAL: $(printf '%s\n' "$CRON_RAW" | wc -l | tr -d ' ')"
  echo "→ ~/Workspace : $(printf '%s\n' "$CRON_RAW" | grep -c 'Workspace' || true)"
  echo "→ local-ops   : $(printf '%s\n' "$CRON_RAW" | grep -c 'local-ops' || true)"
  printf '%s\n' "$CRON_RAW" | sed 's/^/  - /'
fi

# ── 运行契约标记（AGENTS.md 契约表里的本机判定项）─────────────────
echo "### CONTRACT_MARKERS"
for marker in \
  "$HOME/.localbrain-bot-expected-offline" \
  "$HOME/.localbrain-last-restore" \
  "$HOME/Results/localbrain" \
  "$HOME/.ssh/id_ed25519_um870" \
  "$HOME/.ssh/config" \
  "$HOME/.local/log" \
  "$HOME/.local/bin" \
  "$HOME/Documents" \
  "$HOME/Workspace" ; do
  if [ -e "$marker" ]; then
    echo "  [有] $marker"
  else
    echo "  [无] $marker"
  fi
done

# ── SSH 别名可达性 ────────────────────────────────────────────────
# 只列别名并试连；不做任何写操作。
echo "### SSH_ALIASES"
if [ -f "$HOME/.ssh/config" ]; then
  grep -E '^Host ' "$HOME/.ssh/config" 2>/dev/null | awk '{print $2}' | grep -v '\*' | while read -r alias; do
    if ! ssh -G -o ConnectTimeout=5 -o BatchMode=yes \
      -o StrictHostKeyChecking=yes -o UpdateHostkeys=no "$alias" >/dev/null 2>&1; then
      echo "  [不可判: SSH 本地预检失败] $alias"
      continue
    fi
    if ssh -o ConnectTimeout=5 -o BatchMode=yes \
      -o StrictHostKeyChecking=yes -o UpdateHostkeys=no "$alias" true 2>/dev/null; then
      echo "  [可达] $alias"
    else
      echo "  [SSH 检查失败: 连接/认证/远端命令原因未判] $alias"
    fi
  done
else
  echo "（无 ~/.ssh/config）"
fi
