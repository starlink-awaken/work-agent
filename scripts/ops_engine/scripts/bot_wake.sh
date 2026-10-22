#!/bin/bash
# 用途：用 WoL 魔术包唤醒一台已挂起的 bot。用法：bot_wake.sh <MAC> [IP]
# 说明：零依赖，用 /usr/bin/python3 直接向 192.168.77.255:9 广播魔术包。
#       给了 IP 就顺带验证是否真的醒过来（最多等 60 秒）。
#       前提：节点网卡 WoL 已在固件/系统层使能（sysfs device/power/wakeup=enabled 已核对，
#       魔术包唤醒本身尚未实测——首次使用请按“睡一台、醒一台”单独验证）。
set -uo pipefail

if [ $# -lt 1 ]; then
  echo "用法: $0 <MAC地址> [IP用于验证]"
  echo "示例: $0 11:22:33:44:55:66 192.168.77.25"
  exit 2
fi

MAC="$1"
IP="${2:-}"
BROADCAST="192.168.77.255"

/usr/bin/python3 - "$MAC" "$BROADCAST" << 'PY'
import socket, sys
mac = sys.argv[1].replace(':', '').replace('-', '')
if len(mac) != 12:
    print(f"MAC 格式不合法: {sys.argv[1]}")
    sys.exit(2)
packet = b'\xff' * 6 + bytes.fromhex(mac) * 16
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
# 连发 3 次，降低丢包导致唤不醒的概率
for _ in range(3):
    s.sendto(packet, (sys.argv[2], 9))
print(f"WoL 魔术包已发送 -> {sys.argv[2]}:9 (MAC {sys.argv[1]}) x3")
PY
[ $? -ne 0 ] && exit 1

if [ -z "$IP" ]; then
  echo "未给 IP，跳过验证"
  exit 0
fi

for _ in $(seq 1 30); do
  sleep 2
  if ping -c1 -W1 -t1 "$IP" >/dev/null 2>&1; then
    echo "AWAKE: $IP 已响应 ping"
    exit 0
  fi
done
echo "FAIL: $IP 60 秒内未响应——WoL 唤醒未生效，需现场按电源"
exit 1
