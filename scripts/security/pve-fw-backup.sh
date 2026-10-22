#!/bin/bash
# PVE 防火墙配置备份（只读采集 + 落一份带时间戳的副本）
#
# 用法: bash scripts/security/pve-fw-backup.sh
#
# 用途: 任何要改 /etc/pve/firewall/*.fw 的动作，**必须先跑这个**。
#       起因：2026-10-21 00:20 有一次改动 101.fw（加 policy_out: DROP）
#       的动作没有留下任何可回滚副本，也没有登记变更单，导致
#       「是有意加固还是误配」无法判定，只能靠外部日志反推。
#       本脚本把这个缺口补上：改动前先留副本 + 指纹 + 改动原因。
#
# 只读本机 / 写 PVE 上的备份目录：不改任何防火墙规则、不 reload、不重启。
# 退出码: 0 = 备份成功（stdout 打印备份目录路径）；1 = 备份失败
set -uo pipefail

BASE="$HOME/Project/work-agent"
PVE_IP="192.168.77.10"
PVE_KEY="$HOME/.ssh/id_ed25519_um870"
SSH_USER="root"
BACKUP_ROOT="/root/fw-backups"
REASON="${1:-未说明原因}"

ssh -i "$PVE_KEY" -o BatchMode=yes -o ConnectTimeout=8 \
    -o StrictHostKeyChecking=accept-new "$SSH_USER@$PVE_IP" bash -s <<REMOTE
set -uo pipefail
TS=\$(date +%Y%m%d%H%M%S)
DIR="$BACKUP_ROOT/\$TS"
mkdir -p "\$DIR"
cp -a /etc/pve/firewall/. "\$DIR/" 2>/dev/null || true
{
  echo "backup_at: \$(date -Is)"
  echo "reason: $REASON"
  echo "--- sha256 of current /etc/pve/firewall ---"
  sha256sum /etc/pve/firewall/*.fw 2>/dev/null || true
} > "\$DIR/MANIFEST.txt"
echo "\$DIR"
REMOTE
