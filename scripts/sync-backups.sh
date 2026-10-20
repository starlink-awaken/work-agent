#!/bin/bash
# 异机备份：PVE backup-staging → MBP 本地（镜像，PVE 侧 keep-last=3 轮转）
# 用法: 手动执行，或由 LaunchAgent 每日 09:00 调用
set -euo pipefail
SSH_KEY="$HOME/.ssh/id_ed25519_um870"
# ssh 必须带超时：源端不可达时要在 10s 内失败退出，否则备份作业会永久挂起
SSH_OPTS="-i $SSH_KEY -o ConnectTimeout=10 -o BatchMode=yes -o ServerAliveInterval=5 -o ServerAliveCountMax=2"
PVE="root@192.168.77.10"
REMOTE_DUMP="/mnt/pve/backup-staging/dump/"
REMOTE_CFG="/mnt/pve/backup-staging/host-config/"
DEST="$HOME/Backups/um870-dump"
DEST_CFG="$HOME/Backups/um870-host-config"
mkdir -p "$DEST" "$DEST_CFG"

# 0. 前置校验：源端不可达或无备份文件时中止。
#    必须在 rsync --delete 之前，否则源端异常时会把本地唯一异机副本删空才发现。
if ! ssh $SSH_OPTS "$PVE" "ls -1 ${REMOTE_DUMP}*.vma.zst >/dev/null 2>&1"; then
  echo "ALERT: 源端 backup-staging/dump 不可达或无备份文件，中止同步（本地副本保持不动）" >&2
  exit 1
fi

# 1. 宿主配置快照：先于 rsync 生成，才能被本次同步带回
#    （原实现生成在 rsync 之后且目录不在 rsync 源路径内，快照从未同步回 MBP）
ssh $SSH_OPTS "$PVE" \
  "tar czf ${REMOTE_CFG}pve-etc-\$(date +%F).tar.gz -C / etc/pve etc/network/interfaces etc/ssh/sshd_config; find ${REMOTE_CFG}pve-etc-*.tar.gz -mtime +14 -delete" 2>/dev/null || true

# 2. 镜像同步（源端已校验健康，--delete 语义安全）
rsync -a --delete -e "ssh $SSH_OPTS" "$PVE:$REMOTE_DUMP" "$DEST/"
rsync -a --delete -e "ssh $SSH_OPTS" "$PVE:$REMOTE_CFG" "$DEST_CFG/"

# 3. 新鲜度校验：48h 内必须有新备份
NEWEST=$(find "$DEST" -name "*.vma.zst" -mtime -2 | wc -l | tr -d ' ')
if [ "$NEWEST" -eq 0 ]; then
  osascript -e 'display notification "48h 内无新备份！" with title "UM870 备份同步" sound name "Basso"' 2>/dev/null || true
  echo "ALERT: no fresh backup" >&2; exit 1
fi
echo "SYNC_OK newest=$(ls -t "$DEST"/*.vma.zst | head -1 | xargs basename) hostcfg=$(ls -t "$DEST_CFG"/*.tar.gz 2>/dev/null | head -1 | xargs -r basename)"
