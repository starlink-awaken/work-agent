#!/bin/bash
# 安装/刷新 LocalBrain Ops Engine 的 launchd 服务
#
# 用法: bash scripts/ops_engine/install-service.sh [--reload|--no-reload]
#
# 做的事:
#   1. 从仓库模板 ops/ops-engine/com.localbrain.ops-engine.plist 渲染出实际 plist
#      （把 __REPO_ROOT__ 换成本仓绝对路径）
#   2. 写入 ~/Library/LaunchAgents/com.localbrain.ops-engine.plist
#   3. bootout + bootstrap 重载服务（默认）
#
# 边界: 只改本机 LaunchAgents 与本服务进程；不动其他服务、不改 PVE、不发通知。
# 回滚: 再次执行本脚本并用 --no-reload 可只写文件不重启；恢复旧 plist 用 git 里的模板重渲染即可。
set -euo pipefail

BASE="$HOME/Project/work-agent"
TEMPLATE="$BASE/ops/ops-engine/com.localbrain.ops-engine.plist"
TARGET="$HOME/Library/LaunchAgents/com.localbrain.ops-engine.plist"
LABEL="com.localbrain.ops-engine"
RELOAD=1

for arg in "$@"; do
    case "$arg" in
        --reload) RELOAD=1 ;;
        --no-reload) RELOAD=0 ;;
        *) echo "未知参数: $arg" >&2; exit 2 ;;
    esac
done

[ -f "$TEMPLATE" ] || { echo "模板不存在: $TEMPLATE" >&2; exit 1; }
[ -f "$BASE/scripts/ops_engine/main.py" ] || { echo "引擎入口不存在" >&2; exit 1; }

mkdir -p "$(dirname "$TARGET")"
sed "s|__REPO_ROOT__|$BASE|g" "$TEMPLATE" > "$TARGET"
chmod 644 "$TARGET"
echo "已写入 $TARGET"

if [ "$RELOAD" = "1" ]; then
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
    sleep 1
    launchctl bootstrap "gui/$(id -u)" "$TARGET"
    sleep 2
    echo "已重载服务，状态:"
    launchctl print "gui/$(id -u)/$LABEL" 2>&1 | grep -E "state = |pid = " | head -3
else
    echo "已写入但未重载（--no-reload）。手动生效: launchctl bootstrap gui/\$(id -u) $TARGET"
fi
