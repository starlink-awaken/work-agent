#!/usr/bin/env bash
# 重放 Magpie 的 gateway-respire-memory 插件补丁到已安装的插件包。
#
# 为什么需要这个脚本:
#   插件包装在 ~/.config/magpie/plugins/node_modules/@magpie-community/gateway-respire-memory/,
#   **每次插件升级都会被上游包覆盖**, 本地补丁随之消失, 上游缺陷静默复发。
#   本脚本按 patches/ 下的顺序幂等重放, 并在最后做特征串验收。
#
# 用法:
#   bash ops/respire/apply-patches.sh            # 重放 + 验收
#   bash ops/respire/apply-patches.sh --check    # 只验收, 不改文件
#   RSRS_PLUGIN_DIR=/path/to/pkg bash ops/respire/apply-patches.sh
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUG_DIR="${RSRS_PLUGIN_DIR:-$HOME/.config/magpie/plugins/node_modules/@magpie-community/gateway-respire-memory}"
MODE="${1:-apply}"

# 补丁文件 | 判别"已应用"的特征串
PATCHES=(
  "0001-memory-tools-argument-shape.patch|ARGUMENT SHAPE:"
  "0002-runtime-business-error-passthrough.patch|const business = result.envelope"
)

if [ ! -d "$PLUG_DIR" ]; then
  echo "插件目录不存在: $PLUG_DIR" >&2
  exit 1
fi

echo "插件目录: $PLUG_DIR"
if [ -f "$PLUG_DIR/package.json" ]; then
  echo "已装版本: $(grep -m1 '"version"' "$PLUG_DIR/package.json" | sed 's/.*: *"//; s/".*//')"
fi

applied=0
skipped=0
failed=0
for entry in "${PATCHES[@]}"; do
  file="${entry%%|*}"
  marker="${entry#*|}"
  case "$file" in
    0001-*) target="$PLUG_DIR/memory-tools.mjs" ;;
    0002-*) target="$PLUG_DIR/runtime.mjs" ;;
    *) echo "  ✗ 未知补丁: $file"; failed=1; continue ;;
  esac
  [ -f "$target" ] || { echo "  ✗ 目标文件缺失: $target"; failed=1; continue; }

  if grep -qF "$marker" "$target"; then
    echo "  = $file 已应用(跳过)"
    skipped=$((skipped + 1))
    continue
  fi
  if [ "$MODE" = "--check" ]; then
    echo "  ✗ $file 未应用"
    failed=1
    continue
  fi
  if patch -p1 --batch --forward -d "$PLUG_DIR" < "$DIR/patches/$file" >/dev/null 2>&1; then
    echo "  ✓ $file 已重放"
    applied=$((applied + 1))
  else
    echo "  ✗ $file 重放失败(patch 返回非零; 上游已改同名行时需人工核对)"
    failed=1
  fi
done

echo "--- 验收 ---"
for entry in "${PATCHES[@]}"; do
  file="${entry%%|*}"
  marker="${entry#*|}"
  case "$file" in
    0001-*) target="$PLUG_DIR/memory-tools.mjs" ;;
    0002-*) target="$PLUG_DIR/runtime.mjs" ;;
  esac
  if grep -qF "$marker" "$target"; then
    echo "  ✓ $(basename "$target") 含特征串"
  else
    echo "  ✗ $(basename "$target") 缺特征串"
    failed=1
  fi
done

echo "小结: 新应用 $applied / 已存在 $skipped"
[ "$failed" -eq 0 ] || exit 1
echo "OK"
