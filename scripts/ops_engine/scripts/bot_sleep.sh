#!/bin/bash
# 用途：让一台 bot 节点进入挂起（S3 suspend）。用法：bot_sleep.sh <bot别名|IP> [--force]
# 说明：默认会先确认节点上没有运行中的 lb-task 作业，避免打断在跑的任务。
#       休眠后节点不可达，唤醒用 bot_wake.sh；唤醒路径未验证前不要对整池批量执行。
set -uo pipefail

KEY="$HOME/.ssh/id_ed25519_um870"
SSH_OPTS=(-o ConnectTimeout=5 -o StrictHostKeyChecking=no)

if [ $# -lt 1 ]; then
  echo "用法: $0 <bot别名|IP> [--force]"
  exit 2
fi

TARGET="$1"
FORCE="${2:-}"

# 别名 → IP（wake 需要 IP 发广播）
if [[ "$TARGET" == bot-* ]]; then
  case "$TARGET" in
    bot-01) IP=192.168.77.21 ;;
    bot-02) IP=192.168.77.22 ;;
    bot-03) IP=192.168.77.23 ;;
    bot-04) IP=192.168.77.24 ;;
    bot-05) IP=192.168.77.25 ;;
    bot-06) IP=192.168.77.26 ;;
    bot-07) IP=192.168.77.27 ;;
    bot-08) IP=192.168.77.28 ;;
    *) echo "未知别名: $TARGET"; exit 2 ;;
  esac
else
  IP="$TARGET"
fi

# 1. 在线性检查
if ! ping -c1 -W1 -t1 "$IP" >/dev/null 2>&1; then
  echo "节点 $IP 不在线，无需休眠"
  exit 0
fi

# 2. 忙碌检查（有在跑的作业就不睡，除非 --force）
if [ "$FORCE" != "--force" ]; then
  BUSY=$(ssh "${SSH_OPTS[@]}" -i "$KEY" "root@$IP" \
    'TOTAL=$(ps -eo comm= | grep -cE "^(python3?|node|docker|chromium)$"); '\
'WORKER=$(pgrep -fc "[/]opt/lb-worker/app.py" 2>/dev/null || echo 0); '\
'echo $((TOTAL - WORKER))' 2>/dev/null || echo "?")
  if [ "$BUSY" != "0" ] && [ "$BUSY" != "?" ]; then
    echo "节点 $IP 有 $BUSY 个任务类进程在跑，拒绝休眠（加 --force 强制）"
    exit 1
  fi
fi

# 3. 记录 MAC 供唤醒使用（休眠后 ARP 会失效）
MAC=$(ssh "${SSH_OPTS[@]}" -i "$KEY" "root@$IP" \
  "cat /sys/class/net/enp2s0f0/address 2>/dev/null || ip link | awk '/ether/{print \$2; exit}'" 2>/dev/null)
if [ -n "${MAC:-}" ]; then
  echo "MAC=$MAC（唤醒需要；如失效可从节点侧重新取）"
fi

# 4. 挂起
echo "正在挂起 $IP ..."
ssh "${SSH_OPTS[@]}" -i "$KEY" "root@$IP" 'nohup sh -c "sleep 1; systemctl suspend -i" >/dev/null 2>&1 &' >/dev/null 2>&1

# 5. 验证已下线（最多等 30 秒）
for _ in $(seq 1 15); do
  sleep 2
  if ! ping -c1 -W1 -t1 "$IP" >/dev/null 2>&1; then
    echo "SUSPENDED: $IP 已挂起（ping 不通）"
    exit 0
  fi
done
echo "FAIL: $IP 30 秒后仍可 ping 通，挂起未生效（可能固件不支持 S3）"
exit 1
