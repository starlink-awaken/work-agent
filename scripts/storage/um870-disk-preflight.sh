#!/bin/bash
# UM870 14TB 磁盘只读核验探针：确认两张盘已接入、可见且未被占用，
# 但不读取块数据、不运行 SMART、不建池、不改任何配置。
#
# 用法:
#   本地直接跑（已在 UM870 上）: bash scripts/storage/um870-disk-preflight.sh --local
#   远程（从可连通的管理机）:   bash scripts/storage/um870-disk-preflight.sh [ssh目标]
#     默认 ssh目标为 root@192.168.77.10；也可用已配置的 SSH 别名。

set -uo pipefail

UM870_HOST="192.168.77.10"
MODE=""
SSH_TARGET="root@${UM870_HOST}"

for arg in "$@"; do
  case "$arg" in
    --local) MODE="local" ;;
    *) SSH_TARGET="$arg" ;;
  esac
done

if [ -z "$MODE" ]; then
  MODE="remote"
fi

run() {
  if [ "$MODE" = "local" ]; then
    bash -c "$1" 2>&1
    return $?
  fi
  ssh -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=accept-new "$SSH_TARGET" "$1" 2>&1
}

echo "=== UM870 磁盘只读预检（不读块数据 / 不运行 SMART / 不建池） ==="
echo "mode: $MODE  target: $( [ "$MODE" = local ] && echo localhost || echo "$SSH_TARGET" )"
echo ""

FAIL=0
check() {
  local label="$1" cmd="$2"
  echo "--- $label ---"
  run "$cmd"
  local rc=$?
  if [ $rc -ne 0 ]; then
    echo "[FAIL] exit=$rc"
    FAIL=$((FAIL + 1))
  fi
  echo ""
  return $rc
}

check "主机身份" 'hostname; uname -sr'
check "块设备清单（含容量/型号/序列号）" 'lsblk -o NAME,SIZE,TYPE,MODEL,SERIAL,TRAN,ROTA'
check "12-14 TiB 候选磁盘" 'lsblk -dn -o NAME,SIZE,TYPE,TRAN | awk '\''$3=="disk" && $2 ~ /12\.[0-9]+T|13\.[0-9]+T|14\.[0-9]+T/ {print}'\'''
check "已有分区 / 挂载 / LVM / ZFS 占用" 'lsblk -f 2>/dev/null; echo; mount | grep -E "/dev/(sd|nvme)" || true; echo; zpool list 2>/dev/null || true'
check "现有存储池（不触碰）" 'command -v zpool >/dev/null && zpool status || echo "zpool: not installed"'

echo "=== 汇总 ==="
if [ $FAIL -gt 0 ]; then
  echo "FAIL items: $FAIL — 以上输出仅为只读观察，不要据此直接建池。"
  exit 1
else
  echo "只读预检完成；结果需人工确认两盘身份与序列号后再进入下一阶段。"
fi
