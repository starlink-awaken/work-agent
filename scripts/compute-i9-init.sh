#!/bin/bash
# compute-i9-01 节点初始化（在目标机 Ubuntu 24.04 (noble) 上执行；改编自 bot-init.sh，沿用同一身份/时钟/日志/SSH 约定）
# 用法: sudo bash compute-i9-init.sh <节点名> [--pubkey <公钥文件>] [--fresh-identity] [--ip a.b.c.d/24 --gw 网关 --dns DNS]
set -euo pipefail
NAME=${1:?用法: compute-i9-init.sh <节点名> [--pubkey <文件>] [--fresh-identity] [--ip CIDR --gw IP --dns IP]}
shift || true
PUBKEY=""; FRESH=0; STATIC_IP=""; GW=""; DNS=""
while [ $# -gt 0 ]; do
  case "$1" in
    --pubkey) PUBKEY=$(cat "$2"); shift 2;;
    --fresh-identity) FRESH=1; shift;;
    --ip) STATIC_IP=$2; shift 2;;
    --gw) GW=$2; shift 2;;
    --dns) DNS=$2; shift 2;;
    *) shift;;
  esac
done
[ "$(id -u)" -eq 0 ] || { echo "需 root"; exit 1; }
[ -z "$STATIC_IP" ] || { [ -n "$GW" ] || { echo "--ip 需要配 --gw"; exit 1; }; }

echo "==> 身份: $NAME"
hostnamectl set-hostname "$NAME"
# 与 bot-init.sh 同一约定：/etc/bot-identity，重跑保留原 role
if [ -f /etc/bot-identity ]; then
  PRIOR_ROLE=$(sed -n 's/^role=//p' /etc/bot-identity | head -1)
  PRIOR_ROLE="${PRIOR_ROLE:-pending}"
  printf 'name=%s\nrole=%s\nenrolled_at=%s\n' "$NAME" "$PRIOR_ROLE" "$(date -Is)" > /etc/bot-identity
  echo "  保留已分配 role=$PRIOR_ROLE"
else
  mkdir -p /etc && printf 'name=%s\nrole=pending\nenrolled_at=%s\n' "$NAME" "$(date -Is)" > /etc/bot-identity
fi
if [ "$FRESH" = 1 ]; then
  rm -f /etc/machine-id && systemd-machine-id-setup
  rm -f /etc/ssh/ssh_host_* && ssh-keygen -A
  echo "  machine-id 与 SSH host key 已重建"
fi

echo "==> 软件源（阿里 Ubuntu noble 镜像，清掉安装介质残留）"
rm -f /etc/apt/sources.list /etc/apt/sources.list.d/ubuntu.sources /etc/apt/sources.list.d/cdrom*.list
printf 'deb http://mirrors.aliyun.com/ubuntu/ noble main restricted universe multiverse\ndeb http://mirrors.aliyun.com/ubuntu/ noble-updates main restricted universe multiverse\ndeb http://mirrors.aliyun.com/ubuntu/ noble-security main restricted universe multiverse\n' > /etc/apt/sources.list
apt-get update -qq

echo "==> 基础包"
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq chrony unattended-upgrades git curl ca-certificates vim-tiny less openssh-server >/dev/null
printf 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n' > /etc/apt/apt.conf.d/20auto-upgrades
systemctl enable --now apt-daily-upgrade.timer >/dev/null

echo "==> 静态 IP（可选，仅在传 --ip 时写入 netplan）"
if [ -n "$STATIC_IP" ]; then
  IFACE=$(ip -o -4 route show default | awk '{print $5; exit}')
  [ -n "$IFACE" ] || { echo "❌ 未识别到默认路由网卡，拒绝写 netplan"; exit 5; }
  printf 'network:\n  version: 2\n  ethernets:\n    %s:\n      addresses: [%s]\n      routes:\n        - to: default\n          via: %s\n      nameservers:\n        addresses: [%s]\n' "$IFACE" "$STATIC_IP" "$GW" "${DNS:-223.5.5.5}" > /etc/netplan/01-static.yaml
  chmod 600 /etc/netplan/01-static.yaml
  netplan apply
  echo "  $IFACE -> $STATIC_IP gw $GW"
fi

echo "==> 时钟: 实验网 NTP(77.11) + aliyun 兜底"
grep -q "192.168.77.11" /etc/chrony/chrony.conf 2>/dev/null || printf 'server 192.168.77.11 iburst\npool ntp.aliyun.com iburst\n' >> /etc/chrony/chrony.conf
systemctl restart chrony
timedatectl set-timezone Asia/Shanghai

echo "==> 日志持久化（沿用 bot-init.sh 的生效值校验）"
mkdir -p /var/log/journal && systemd-tmpfiles --create --prefix /var/log/journal 2>/dev/null || true
if grep -qE '^[[:space:]]*SystemMaxUse=' /etc/systemd/journald.conf 2>/dev/null; then
  echo "    journald SystemMaxUse 已生效，跳过"
elif grep -qE '^[[:space:]]*#[[:space:]]*SystemMaxUse=' /etc/systemd/journald.conf 2>/dev/null; then
  sed -i -E 's/^[[:space:]]*#[[:space:]]*SystemMaxUse=.*/SystemMaxUse=300M/' /etc/systemd/journald.conf
else
  printf '\nSystemMaxUse=300M\n' >> /etc/systemd/journald.conf
fi
systemctl restart systemd-journald
if command -v systemd-analyze >/dev/null 2>&1; then
  EFFECTIVE=$(systemd-analyze cat-config systemd/journald.conf 2>/dev/null | sed -n -E 's/^[[:space:]]*SystemMaxUse=//p' | head -1)
  echo "    生效校验: SystemMaxUse=${EFFECTIVE:-<未设置>}"
fi

echo "==> SSH 加固（仅密钥，root + 安装用户双通道）"
if [ -n "$PUBKEY" ]; then
  mkdir -p /root/.ssh && chmod 700 /root/.ssh
  grep -qF "$PUBKEY" /root/.ssh/authorized_keys 2>/dev/null || echo "$PUBKEY" >> /root/.ssh/authorized_keys
  chmod 600 /root/.ssh/authorized_keys
  OPS_USER=$(awk -F: '$3 >= 1000 && $3 < 65534 && $1 != "nobody" {print $1; exit}' /etc/passwd)
  if [ -n "$OPS_USER" ]; then
    mkdir -p "/home/$OPS_USER/.ssh" && chmod 700 "/home/$OPS_USER/.ssh"
    grep -qF "$PUBKEY" "/home/$OPS_USER/.ssh/authorized_keys" 2>/dev/null || echo "$PUBKEY" >> "/home/$OPS_USER/.ssh/authorized_keys"
    chown -R "$OPS_USER:$OPS_USER" "/home/$OPS_USER/.ssh" && chmod 600 "/home/$OPS_USER/.ssh/authorized_keys"
    echo "  已写入 root 与 $OPS_USER 的 authorized_keys"
  fi
fi
sed -i 's/^#\?PermitRootLogin.*/PermitRootLogin prohibit-password/' /etc/ssh/sshd_config
systemctl reload ssh || systemctl restart ssh

echo "==> 指纹（贴回登记表）"
cat << FIN
---
node_name: $NAME
hostname: $(hostname)
machine_id: $(cat /etc/machine-id)
kernel: $(uname -r)
cpu: $(nproc) cores $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs)
mem: $(free -h | awk '/Mem/{print $2}')
disk: $(df -h / | awk 'NR==2{print $2" total, "$4" free"}')
os: $(grep PRETTY /etc/os-release | cut -d'"' -f2)
ip: $(ip -o -4 addr show scope global | awk '{print $4}' | tr '\n' ' ')
ssh_key_only: $(sshd -T 2>/dev/null | grep permitrootlogin)
identity: $(cat /etc/bot-identity | tr '\n' ' ')
---
FIN
echo "初始化完成。角色(role)待主调度分配后回填 /etc/bot-identity"
