#!/bin/bash
# 在目标 Mac mini 上执行（macOS），输出只读盘点信息
# 覆盖：硬件 / 磁盘 / SSH / 已装 LaunchAgent / crontab / 运行契约标记
# 只读：不启停任何服务、不改任何配置。
echo "### $(hostname)"
system_profiler SPHardwareDataType 2>/dev/null | grep -E "Model Name|Model Identifier|Chip|Processor|Cores|Memory|Serial"
sw_vers | tr '\n' ' '; echo
diskutil list | grep -E "^/dev|TOKEN" | head -6
df -h / | tail -1
echo "SSH_READY: $(systemsetup -getremotelogin 2>/dev/null || echo unknown)"

# ── 已装 LaunchAgent ─────────────────────────────────────────────
# AGENTS.md 里的快照必腐，运行态以本命令为准。
LA_DIR="$HOME/Library/LaunchAgents"
if [ -d "$LA_DIR" ]; then
  echo "### LAUNCHAGENTS (user: $LA_DIR)"
  echo "TOTAL: $(ls -1 "$LA_DIR" 2>/dev/null | wc -l | tr -d ' ')"
  echo "com.local.* : $(ls -1 "$LA_DIR" 2>/dev/null | grep -c '^com\.local\.')"
  ls -1 "$LA_DIR" 2>/dev/null | sed 's/\.plist$//' | sed 's/^/  - /'
else
  echo "### LAUNCHAGENTS: 无 $LA_DIR"
fi

# ── crontab ───────────────────────────────────────────────────────
# 单位/omostation/Workspace 的条目不在本仓职责内，只标出处便于归因。
echo "### CRONTAB"
CRON_RAW="$(crontab -l 2>/dev/null | grep -v '^#' | grep -v '^$')"
if [ -z "$CRON_RAW" ]; then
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
    if ssh -o ConnectTimeout=5 -o BatchMode=yes "$alias" true 2>/dev/null; then
      echo "  [可达] $alias"
    else
      echo "  [不可达] $alias"
    fi
  done
else
  echo "（无 ~/.ssh/config）"
fi
