#!/bin/bash
# bot 节点初始化（在目标 Debian 12/13 机器上执行，裸机 mini 用）
# 用法: ./bot-init.sh <bot名> [--pubkey <公钥文件>] [--fresh-identity]
#   --fresh-identity: 克隆镜像后必须加——重置 machine-id 与 SSH 主机密钥，保证身份唯一
set -euo pipefail
NAME=${1:?用法: bot-init.sh <bot名> [--pubkey <文件>] [--fresh-identity]}
shift || true
PUBKEY=""; FRESH=0
while [ $# -gt 0 ]; do
  case "$1" in
    --pubkey) PUBKEY=$(cat "$2"); shift 2;;
    --fresh-identity) FRESH=1; shift;;
    *) shift;;
  esac
done
[ "$(id -u)" -eq 0 ] || { echo "需 root"; exit 1; }

echo "==> 身份: $NAME"
hostnamectl set-hostname "$NAME"
mkdir -p /etc && printf 'name=%s\nrole=pending\nenrolled_at=%s\n' "$NAME" "$(date -Is)" > /etc/bot-identity
if [ "$FRESH" = 1 ]; then
  rm -f /etc/machine-id && systemd-machine-id-setup
  rm -f /etc/ssh/ssh_host_* && ssh-keygen -A
  echo "  machine-id 与 SSH host key 已重建（身份唯一）"
fi

echo "==> 软件源(国内镜像)"
mkdir -p /etc/apt/mirrors
if [ -d /etc/apt/sources.list.d ] && ls /etc/apt/sources.list.d/*.sources >/dev/null 2>&1; then
  printf 'https://mirrors.aliyun.com/debian\n' > /etc/apt/mirrors/debian.list
  printf 'https://mirrors.aliyun.com/debian-security\n' > /etc/apt/mirrors/debian-security.list
else
  sed -i 's|deb.debian.org|mirrors.aliyun.com|g' /etc/apt/sources.list
fi
apt-get update -qq

echo "==> 基础包"
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq chrony unattended-upgrades git curl ca-certificates vim-tiny less >/dev/null
printf 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n' > /etc/apt/apt.conf.d/20auto-upgrades
systemctl enable --now apt-daily-upgrade.timer >/dev/null

echo "==> 时钟: 实验网 NTP(77.11) + aliyun 兜底"
grep -q "192.168.77.11" /etc/chrony/chrony.conf 2>/dev/null || printf 'server 192.168.77.11 iburst\npool ntp.aliyun.com iburst\n' >> /etc/chrony/chrony.conf
systemctl restart chrony
timedatectl set-timezone Asia/Shanghai

echo "==> 日志持久化"
mkdir -p /var/log/journal && systemd-tmpfiles --create --prefix /var/log/journal 2>/dev/null || true
grep -q SystemMaxUse /etc/systemd/journald.conf 2>/dev/null || sed -i 's/^#SystemMaxUse=.*/SystemMaxUse=300M/' /etc/systemd/journald.conf
systemctl restart systemd-journald

echo "==> SSH 加固（仅密钥）"
if [ -n "$PUBKEY" ]; then
  mkdir -p /root/.ssh && chmod 700 /root/.ssh
  grep -qF "$PUBKEY" /root/.ssh/authorized_keys 2>/dev/null || echo "$PUBKEY" >> /root/.ssh/authorized_keys
  chmod 600 /root/.ssh/authorized_keys
fi
sed -i 's/^#\?PermitRootLogin.*/PermitRootLogin prohibit-password/' /etc/ssh/sshd_config
systemctl reload ssh || systemctl reload sshd

echo "==> 指纹（贴回登记表）"
cat << FIN
---
bot_name: $NAME
hostname: $(hostname)
machine_id: $(cat /etc/machine-id)
kernel: $(uname -r)
cpu: $(nproc) cores $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs)
mem: $(free -h | awk '/Mem/{print $2}')
disk: $(df -h / | awk 'NR==2{print $2" total, "$4" free"}')
os: $(grep PRETTY /etc/os-release | cut -d'"' -f2)
ssh_key_only: $(sshd -T 2>/dev/null | grep permitrootlogin)
identity: $(cat /etc/bot-identity | tr '\n' ' ')
---
FIN
echo "初始化完成。角色(role)待主调度分配后回填 /etc/bot-identity"
