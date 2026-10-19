#!/bin/bash
# 异机备份：PVE backup-staging → MBP 本地（镜像，PVE 侧 keep-last=3 轮转）
set -euo pipefail
DEST="$HOME/Backups/um870-dump"
mkdir -p "$DEST"
rsync -a --delete -e "ssh -i $HOME/.ssh/id_ed25519_um870" \
  root@192.168.77.10:/mnt/pve/backup-staging/dump/ "$DEST/"
NEWEST=$(find "$DEST" -name "*.vma.zst" -mtime -2 | wc -l | tr -d ' ')
if [ "$NEWEST" -eq 0 ]; then
  osascript -e 'display notification "48h 内无新备份！" with title "UM870 备份同步" sound name "Basso"' 2>/dev/null || true
  echo "ALERT: no fresh backup" >&2; exit 1
fi
echo "SYNC_OK newest=$(ls -t "$DEST"/*.vma.zst | head -1 | xargs basename)"
# 附加：宿主配置快照（在 PVE 上生成，随 rsync 一并带回）
ssh -i "$HOME/.ssh/id_ed25519_um870" root@192.168.77.10 \
  'tar czf /mnt/pve/backup-staging/host-config/pve-etc-$(date +%F).tar.gz -C / etc/pve etc/network/interfaces etc/ssh/sshd_config; find /mnt/pve/backup-staging/host-config -name "pve-etc-*.tar.gz" -mtime +14 -delete' 2>/dev/null || true
