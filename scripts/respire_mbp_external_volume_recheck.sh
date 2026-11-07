#!/bin/bash
# mini 侧：等 MBP 重启回来后，一键复验外置卷
# 用法：bash scripts/respire_mbp_external_volume_check.sh --after-reboot
# 作用：轮询 MBP 可达 → 复验外置介质 → 打印结论
set -u
MBP="${MBP_HOST:-mbp}"
SCRIPT="$(dirname "$0")/respire_mbp_external_volume_check.sh"

echo "等待 MBP 重启回来（最多 12 分钟）…"
for i in $(seq 1 24); do
  if ssh -o BatchMode=yes -o ConnectTimeout=8 "$MBP" 'echo up' >/dev/null 2>&1; then
    echo "MBP 已回来（第 $((i*30)) 秒）"
    # 再等 60 秒让它把 PCIe/USB 重新枚举完
    echo "等 60 秒让外置设备重新枚举完…"
    sleep 60
    break
  fi
  sleep 30
done

ssh -o BatchMode=yes -o ConnectTimeout=15 "$MBP" 'bash -s' < "$SCRIPT"
