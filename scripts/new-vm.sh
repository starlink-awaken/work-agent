#!/bin/bash
# 标准化建 VM：基于 Debian 13 cloud image + cloud-init + 防火墙
# 用法: new-vm.sh <vmid> <name> <cores> <mem_mb> <disk_gb> <ip_last_octet>
set -euo pipefail
VMID=$1; NAME=$2; CORES=$3; MEM=$4; DISK=$5; IPOCT=$6
IP="192.168.77.$IPOCT"
IMAGE=/var/lib/vz/template/debian-13-generic-amd64.qcow2
KEYFILE=/root/um870.pub

[ -f "$IMAGE" ] || { echo "cloud image missing on PVE"; exit 1; }
ssh um870 "qm list | grep -q \"^$VMID \"" && { echo "VMID $VMID 已存在"; exit 1; }

ssh um870 "qm create $VMID --name $NAME --memory $MEM --cpu host --sockets 1 --cores $CORES \
  --net0 virtio,bridge=vmbr0 --serial0 socket --vga serial0 --scsihw virtio-scsi-single \
  --boot order=scsi0 --agent 1,fstrim_cloned_disks=1 && \
qm set $VMID --scsi0 vm-fast:0,import-from=$IMAGE,iothread=1,discard=on && \
qm resize $VMID scsi0 ${DISK}G && \
qm set $VMID --ide2 vm-fast:cloudinit --ciuser root --sshkeys $KEYFILE \
  --ipconfig0 ip=$IP/24,gw=192.168.77.2 --nameserver '223.5.5.5 119.29.29.29' && \
FWTS=\$(date +%Y%m%d%H%M%S) && mkdir -p /root/fw-backups/\$FWTS && \
  cp -a /etc/pve/firewall/. /root/fw-backups/\$FWTS/ && \
  echo \"backup_at: \$(date -Is)\" > /root/fw-backups/\$FWTS/MANIFEST.txt && \
  echo \"reason: new-vm.sh created VM $VMID\" >> /root/fw-backups/\$FWTS/MANIFEST.txt && \
  sha256sum /etc/pve/firewall/*.fw >> /root/fw-backups/\$FWTS/MANIFEST.txt 2>/dev/null; \
printf '[RULES]\nIN ACCEPT -source 192.168.77.0/24 -p tcp -dport 22\nIN ACCEPT -source 192.168.77.0/24 -p icmp\n' > /etc/pve/firewall/$VMID.fw && \
qm set $VMID --net0 virtio=BC:24:11:00:00:$IPOCT,bridge=vmbr0,firewall=1 && \
qm start $VMID && echo CREATED $VMID $NAME $IP"

echo "等待 cloud-init 完成（约 40s）..."
sleep 40
ssh -o StrictHostKeyChecking=accept-new -i ~/.ssh/id_ed25519_um870 "root@$IP" '
  printf "https://mirrors.aliyun.com/debian\n" > /etc/apt/mirrors/debian.list
  printf "https://mirrors.aliyun.com/debian-security\n" > /etc/apt/mirrors/debian-security.list
  apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
    qemu-guest-agent unattended-upgrades chrony git curl ca-certificates >/dev/null && \
  systemctl enable --now qemu-guest-agent && \
  timedatectl set-timezone Asia/Shanghai && \
  grep -q "^allow" /etc/chrony/chrony.conf || echo "allow 192.168.77.0/24" >> /etc/chrony/chrony.conf && \
  systemctl restart chrony && echo VM_READY'
echo "完成: $NAME ($VMID) @ $IP —— 记得登记 tasks/PROGRESS.md 与备份登记"
