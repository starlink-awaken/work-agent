#!/bin/bash
# 异机备份：PVE backup-staging → MBP 本地追加副本；源端轮转不删除 MBP 归档
# 用法: 手动执行，或由现有调度器在 03:00、09:00、15:00 调用
set -euo pipefail
SSH_KEY="$HOME/.ssh/id_ed25519_um870"
# ssh 必须带超时：源端不可达时要在 10s 内失败退出，否则备份作业会永久挂起
SSH_OPTS="-i $SSH_KEY -o ConnectTimeout=10 -o BatchMode=yes -o ServerAliveInterval=5 -o ServerAliveCountMax=2 -o StrictHostKeyChecking=yes -o UpdateHostKeys=no -o ControlPath=none -o HostKeyAlias=100.100.39.106"
# Fleet Ops current Tailnet identity for the same hypervisor; `um870` no longer
# resolves on MBP after the move to the unified Tailnet naming scheme.
PVE="root@unit-hv-02"
REMOTE_DUMP="/mnt/pve/backup-staging/dump/"
REMOTE_CFG="/mnt/pve/backup-staging/host-config/"
DEST="$HOME/Backups/um870-dump"
DEST_CFG="$HOME/Backups/um870-host-config"

REMOTE_SENDER="/usr/local/libexec/work-agent/pve-backup-rsync-sender"

remote_preflight() {
  ssh $SSH_OPTS "$PVE" "$REMOTE_SENDER --check && /bin/sh -s" <<'REMOTE'
set -eu
find /mnt/pve/backup-staging/dump -maxdepth 1 -type f -name '*.vma.zst' -print -quit | grep -q .
REMOTE
}

if ! remote_preflight; then
    echo "ALERT: 源端卷身份不符、不可达或无备份文件，本次同步中止" >&2
    exit 1
fi
mkdir -p "$DEST" "$DEST_CFG"

# 只追加新对象，源端轮转或同名文件均不会删除或覆盖 MBP 副本。
# 未完成分片放在独立目录；完整目标文件只在传输成功后出现。
/usr/bin/rsync -a --ignore-existing --exclude='/vzdump-*.tmp/' --partial-dir=.rsync-partial --timeout=300 \
  --rsync-path="$REMOTE_SENDER" -e "ssh $SSH_OPTS" "$PVE:$REMOTE_DUMP" "$DEST/"

# 当日配置归档先完整生成、校验，再通过同卷硬链接原子发布。
create_config_archive() {
  ssh $SSH_OPTS "$PVE" "$REMOTE_SENDER --check && /bin/sh -s" <<'REMOTE'
set -eu
umask 077
dir=/mnt/pve/backup-staging/host-config
mkdir -p "$dir"
archive="$dir/pve-etc-$(date +%F).tar.gz"

if [ -e "$archive" ]; then
  [ -f "$archive" ] && [ ! -L "$archive" ] || exit 42
  tar -tzf "$archive" >/dev/null
  exit 0
fi

tmp=$(mktemp "$dir/.pve-etc.XXXXXXXX")
trap 'rm -f "$tmp"' 0
trap 'exit 1' HUP INT TERM
tar -czf "$tmp" -C / etc/pve etc/network/interfaces etc/ssh/sshd_config
tar -tzf "$tmp" >/dev/null
if ! ln "$tmp" "$archive"; then
  [ -f "$archive" ] && [ ! -L "$archive" ] && tar -tzf "$archive" >/dev/null
fi
REMOTE
}

create_config_archive

/usr/bin/rsync -a --ignore-existing --partial-dir=.rsync-partial --timeout=300 \
  --rsync-path="$REMOTE_SENDER" -e "ssh $SSH_OPTS" "$PVE:$REMOTE_CFG" "$DEST_CFG/"

# 3. 新鲜度校验：48h 内必须有新备份
NEWEST=$(find "$DEST" -name "*.vma.zst" -mtime -2 | wc -l | tr -d ' ')
if [ "$NEWEST" -eq 0 ]; then
  osascript -e 'display notification "48h 内无新备份！" with title "UM870 备份同步" sound name "Basso"' 2>/dev/null || true
  echo "ALERT: no fresh backup" >&2; exit 1
fi
echo "SYNC_OK newest=$(ls -t "$DEST"/*.vma.zst | head -1 | xargs basename) hostcfg=$(ls -t "$DEST_CFG"/*.tar.gz 2>/dev/null | head -1 | xargs -r basename)"
