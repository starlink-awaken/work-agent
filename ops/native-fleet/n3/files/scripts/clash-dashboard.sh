#!/bin/bash
# Fleet cache dispatch MUST precede configuration/API/background work.
fleet_cache_view() {
  /usr/bin/python3 -I -B - "$0" "dashboard" "$@" <<'FLEETPY'
import pathlib, sys
try:
    script = pathlib.Path(sys.argv[1]).resolve(strict=True)
    directory = script.parent if script.parent.name == 'scripts' else script.parent.parent / 'scripts'
    import importlib.util
    for required in ('fleet_view.py', 'fleet_cache.py'):
        candidate = directory / required
        if not candidate.is_file() or candidate.is_symlink():
            raise ImportError('fixed helper unavailable')
    spec = importlib.util.spec_from_file_location('fleet_view', directory / 'fleet_view.py')
    fleet_view = importlib.util.module_from_spec(spec)
    exec(compile((directory / 'fleet_view.py').read_bytes(), str(directory / 'fleet_view.py'), 'exec'), fleet_view.__dict__)
    if not callable(fleet_view.main):
        raise ImportError('fixed helper invalid')
except (Exception, SystemExit):
    print('Fleet UNKNOWN · helper缺失或无效')
    raise SystemExit(2)
raise SystemExit(fleet_view.main(['--format', sys.argv[2]] + sys.argv[3:]))
FLEETPY
}
if [ "${1:-}" = "--fleet-cache-only" ]; then
  shift
  fleet_cache_view "$@"
  exit $?
fi
source "$HOME/.local/etc/clash-scripts.conf" 2>/dev/null || true
# clash-dashboard.sh — 体系健康一页总览 (P3-⑦, 2026-09-23)
# 聚合: 双机Meta / fleet 8机 / node-watch / cron心跳 / health快照 / 证书 / Tailscale / 挂账
# 手动工具: clash-dashboard.sh | clash-inventory 看清单, status 看节点
set -u
A=${AUTH}; API="${API}"
LOG="$HOME/.local/log/clash-health.log"
ts=$(date '+%m-%d %H:%M')

echo "# ⚡ Clash 体系看板 ($ts)"
echo

# ── 1. 双机运行时 ──
echo "## 🖥️ 运行时 (本机 / mini)"
LOCAL_OK=$(curl -s --noproxy '*' --max-time 4 -H "$A" "$API/rules" | python3 -c "import json,sys;print(len(json.load(sys.stdin).get('rules',[])))" 2>/dev/null)
echo "- 本机: Meta $(pgrep -x 'ClashX Meta' >/dev/null && echo '✅' || echo '❌') · 规则 ${LOCAL_OK:-?} · 系统代理 $(networksetup -getwebproxy Wi-Fi 2>/dev/null | grep -q 'Enabled: Yes' && echo '✅' || echo '❌')"
MINI=$(ssh -o ConnectTimeout=5 mini "source ~/.local/etc/clash-scripts.conf 2>/dev/null; R=\$(curl -s --noproxy '*' --max-time 4 -H \"\$AUTH\" http://127.0.0.1:9090/rules | python3 -c 'import json,sys;print(len(json.load(sys.stdin)[\"rules\"]))' 2>/dev/null); P=\$(networksetup -getwebproxy Wi-Fi | grep -c 'Enabled: Yes'); echo \"\$R \$P\"" 2>/dev/null)
[ -n "$MINI" ] && echo "- mini: 规则 ${MINI%% *} · 系统代理 $([ "${MINI##* }" -ge 1 ] 2>/dev/null && echo '✅' || echo '❌')" || echo "- mini: ⚠️ 不可达"

# ── 2. fleet ──
echo
fleet_cache_view --states "$HOME/.local/log/fleet-states" \
  --states-reason "$HOME/.local/log/fleet-states.reasons.json" \
  --metrics "$HOME/.local/log/fleet-metrics" \
  --metrics-reason "$HOME/.local/log/fleet-metrics.reasons.json" \
  --policy-file "$(/usr/bin/python3 -I -B -c 'import pathlib,sys; print(pathlib.Path(sys.argv[1]).resolve().parent.parent / "fleet.yaml")' "$0")"
N3_FLEET_EXIT_STATUS=$?

# ── 3. node-watch ──
echo
echo "## 📡 节点 (node-watch)"
if [ -f "$HOME/.local/log/clash-node-states" ]; then
  NUP=$(grep -c '|up' "$HOME/.local/log/clash-node-states" | tr -d ' ')
  NT=$(wc -l < "$HOME/.local/log/clash-node-states" | tr -d ' ')
  echo -n "- $NUP/$NT up · down: "
  grep '|down' "$HOME/.local/log/clash-node-states" | cut -d'|' -f1 | tr '\n' ' ' | sed 's/$/\n/'
  echo "  (最近: $(grep 'WATCH summary' "$LOG" | tail -1 | awk '{print $1,$2,$3,$4}'))"
fi

# ── 4. cron 心跳 (日志新鲜度) ──
echo
echo "## 💓 cron 心跳 (最近日志时间)"
fresh() { # $1=文件 $2=分钟阈值
  local f="$HOME/.local/log/$1"
  [ -f "$f" ] || { echo "$1: 无日志"; return; }
  local age=$(( ($(date +%s) - $(stat -f %m "$f")) / 60 ))
  local mark="✅"; [ "$age" -gt "$2" ] && mark="⚠️"
  echo "$1: ${age}m前 $mark"
}
fresh clash-health.log 35
fresh clash-traffic.log 35
fresh clash-gitsync.log 130

# ── 5. health 最新快照 ──
echo
echo "## 🩺 health 最新 SUMMARY"
grep "SUMMARY" "$LOG" | tail -1 | sed 's/^[^ ]* [^ ]* //;s/^/  /'

# ── 6. 证书 ──
echo
echo "## 🔐 证书状态"
[ -f "$HOME/.local/log/clash-cert-state" ] && cat "$HOME/.local/log/clash-cert-state" | sed 's/^/  /' || echo "  (未采集)"

# ── 7. Tailscale ──
echo
echo "## 🕸️ Tailscale"
TD=$(tailscale --socket=/var/run/tailscale.brew.sock status --json 2>/dev/null | python3 -c "
import json,sys
try:
    d=json.load(sys.stdin)
    print('Health:', '✅正常' if not d.get('Health') else d['Health'][0][:60])
except: print('Health: 查询失败')" 2>/dev/null)
echo "- $TD"
TP=$(tailscale --socket=/var/run/tailscale.brew.sock ping --c 1 --timeout 4s mac-mini 2>&1 | head -1 | grep -oE "in [0-9]+ms" | head -1)
echo "- ping mini: ${TP:-不通} (via shanghai derper)"

# ── 8. 挂账 ──
echo
echo "## 📌 挂账"
echo "- [ ] CF token 轮换 (用户) · 企业微信 notify (可选) · 猎豹=可选兜底(本地app, 未开正常, 不再算待办)"
echo "- [ ] 搬瓦工复活 → bootstrap-server.sh 铺 Reality → bwg1 IP 补 fleet.yaml"
echo "- [ ] P3 剩余: omostation 看板挂载 · 凭据集中 · vmess 清退"
echo
echo "_清单数字看 clash-inventory · 节点延迟看 clash-status · 本命令聚合视图_"
exit "$N3_FLEET_EXIT_STATUS"
