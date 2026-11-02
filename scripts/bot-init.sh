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
# 2026-10-28 修复：原写法每次都写死 role=pending ⇒ **重跑 bot-init.sh 会把已分配的角色冲掉**。
# 现在：已存在 /etc/bot-identity 就**保留原 role**（只刷新 enrolled_at），没有才新建。
if [ -f /etc/bot-identity ]; then
  PRIOR_ROLE=$(sed -n 's/^role=//p' /etc/bot-identity | head -1)
  PRIOR_ROLE="${PRIOR_ROLE:-pending}"
  printf 'name=%s\nrole=%s\nenrolled_at=%s\n' "$NAME" "$PRIOR_ROLE" "$(date -Is)" > /etc/bot-identity
  echo "  保留已分配 role=$PRIOR_ROLE（不再重置为 pending）"
else
  mkdir -p /etc && printf 'name=%s\nrole=pending\nenrolled_at=%s\n' "$NAME" "$(date -Is)" > /etc/bot-identity
fi
if [ "$FRESH" = 1 ]; then
  rm -f /etc/machine-id && systemd-machine-id-setup
  rm -f /etc/ssh/ssh_host_* && ssh-keygen -A
  echo "  machine-id 与 SSH host key 已重建（身份唯一）"
fi

echo "==> 软件源(强制阿里镜像,清掉离线安装残留的cdrom源)"
CODENAME=$(. /etc/os-release && echo "${VERSION_CODENAME:-trixie}")
rm -f /etc/apt/sources.list.d/debian.sources
printf 'deb http://mirrors.aliyun.com/debian %s main\ndeb http://mirrors.aliyun.com/debian %s-updates main\ndeb http://mirrors.aliyun.com/debian-security %s-security main\n' "$CODENAME" "$CODENAME" "$CODENAME" > /etc/apt/sources.list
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
# 2026-10-28 修复：原写法 `grep -q SystemMaxUse /etc/systemd/journald.conf` 会命中**被注释的默认值行**
#   （`#SystemMaxUse=`），于是 sed 恒被跳过 ⇒ **300M 上限从未生效**，日志实际按 systemd 默认
#   （约磁盘 10%）走。改为只匹配**未注释**的生效行；没有生效行时才把注释行替换成生效值。
if grep -qE '^[[:space:]]*SystemMaxUse=' /etc/systemd/journald.conf 2>/dev/null; then
  echo "    journald SystemMaxUse 已生效，跳过"
elif grep -qE '^[[:space:]]*#[[:space:]]*SystemMaxUse=' /etc/systemd/journald.conf 2>/dev/null; then
  sed -i -E 's/^[[:space:]]*#[[:space:]]*SystemMaxUse=.*/SystemMaxUse=300M/' /etc/systemd/journald.conf
  echo "    journald SystemMaxUse=300M 已写入"
else
  printf '\nSystemMaxUse=300M\n' >> /etc/systemd/journald.conf
  echo "    journald SystemMaxUse=300M 已追加"
fi
systemctl restart systemd-journald
# 自证：上限必须真的生效（**解析后的生效值**），不能只看文件里有没有那行。
# 2026-10-28（R7 · M10）订正：原实现只是 `sed` 读 /etc/systemd/journald.conf 的文本 ——
#   那是**装饰性自检**（读文件 ≠ 解析后的生效值，且 systemd 还可能叠加 drop-in）。
#   改用 `systemd-analyze cat-config systemd/journald.conf` 取**合并后的生效配置**；
#   工具不存在时回退到文件读取，并**明确标注回退**，不谎称已做合并解析。
EFFECTIVE_MAXUSE=""
if command -v systemd-analyze >/dev/null 2>&1; then
  EFFECTIVE_MAXUSE=$(systemd-analyze cat-config systemd/journald.conf 2>/dev/null \
    | sed -n -E 's/^[[:space:]]*SystemMaxUse=//p' | head -1)
  echo "    生效校验: 合并配置解析 SystemMaxUse=${EFFECTIVE_MAXUSE:-<未设置>}"
else
  EFFECTIVE_MAXUSE=$(sed -n -E 's/^[[:space:]]*SystemMaxUse=//p' /etc/systemd/journald.conf | head -1)
  echo "    生效校验(回退·未合并 drop-in): SystemMaxUse=${EFFECTIVE_MAXUSE:-<未设置>}"
fi
if [ -z "$EFFECTIVE_MAXUSE" ]; then
  echo "    ⚠ 未读到生效的 SystemMaxUse —— 上限可能未真正生效，请人工核对"
elif command -v journalctl >/dev/null 2>&1; then
  echo "    生效校验: journalctl --disk-usage 实际占用上限 $(journalctl --disk-usage 2>/dev/null | head -1)"
fi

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
