#!/bin/bash
# 制作 Ubuntu Server 启动 U 盘（mutating：抹盘写入，需 sudo）
# 用法: sudo bash scripts/write_ubuntu_usb.sh [ISO路径]
# 安全闸:
#   1) ISO 必须先通过官方 SHA256 校验，否则拒绝写入（本轮根因：残缺 ISO 导致 GPT 声明 4.1GB
#      而实际只写入 1.17GB，备份 GPT 丢失，目标机 BIOS 不枚举启动项）
#   2) 目标盘自动识别为 DataTraveler 3.0 外置可移除盘；识别到 0 块或多块时拒绝
#   3) 写入前要求交互式确认；写入后 sync + eject
set -euo pipefail

ISO=${1:-/Users/xiamingxing/Downloads/ubuntu-24.04.5-live-server-amd64.iso}
EXPECT_SHA=97f3d7ffb032c3eb3b23d2c8be9cc76e60c2c1f2c0146ba5ba9fe01cafae0fd8 # releases.ubuntu.com 24.04.5 官方

[ "$(id -u)" -eq 0 ] || { echo "需 root：sudo bash $0"; exit 1; }
[ -f "$ISO" ] || { echo "ISO 不存在: $ISO"; exit 1; }

echo "==> 校验 ISO SHA256 ..."
GOT_SHA=$(shasum -a 256 "$ISO" | awk '{print $1}')
GOT_SIZE=$(stat -f %z "$ISO")
echo "    本地: $GOT_SHA ($GOT_SIZE bytes)"
if [ "$GOT_SHA" != "$EXPECT_SHA" ]; then
  echo "❌ SHA256 不匹配（官方: $EXPECT_SHA）—— ISO 残缺或损坏，拒绝写盘"
  exit 2
fi
echo "✅ SHA256 匹配"

echo "==> 识别目标 U 盘（DataTraveler 3.0）..."
TARGET=""
COUNT=0
for d in $(diskutil list | awk '/^\/dev\/disk/ {print $1}'); do
  INFO=$(diskutil info "$d" 2>/dev/null || true)
  if echo "$INFO" | grep -q "DataTraveler 3.0" && \
     echo "$INFO" | grep -q "Device Location: *External" && \
     echo "$INFO" | grep -q "Removable Media: *Removable"; then
    TARGET=${d#/dev/}
    COUNT=$((COUNT + 1))
  fi
done
if [ "$COUNT" -ne 1 ]; then
  echo "❌ 识别到 $COUNT 块 DataTraveler（需要恰好 1 块），拒绝写入"
  exit 3
fi
diskutil info "/dev/$TARGET" | grep -E 'Device Identifier|Disk Size|Device / Media Name'

echo "⚠️ 即将抹除 /dev/$TARGET 并写入 Ubuntu ISO（不可恢复）"
printf '确认请输入 yes: '
read -r ANSWER
[ "$ANSWER" = "yes" ] || { echo "已取消"; exit 4; }

echo "==> 卸载并写入（约 4GB，几十秒）..."
diskutil unmountDisk force "/dev/$TARGET"
dd if="$ISO" of="/dev/r$TARGET" bs=4m status=progress
sync

echo "==> 弹出"
diskutil eject "/dev/$TARGET"
echo "✅ 完成：可拔出 U 盘，到目标机开机按 F7/F11 选 UEFI: DataTraveler 3.0"
