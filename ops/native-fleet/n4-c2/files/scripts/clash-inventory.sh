#!/bin/bash
# Fleet cache dispatch MUST precede configuration/API/background work.
fleet_cache_view() {
  /opt/homebrew/bin/python3 -I -B - "$0" "inventory" "$@" <<'FLEETPY'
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
# clash-inventory.sh — Clash 体系活清单生成器 (2026-09-22)
# 替代手工维护的"完整清单"快照; 输出 = 当前真值, 随时可跑
# 用法: clash-inventory.sh | 直接输出 markdown

A=${AUTH}
API="${API}"
REPO="${REPO_DIR:-$HOME/.config/clash/repo}"
SCRIPTS_DIR="$REPO/scripts"
ts=$(date '+%Y-%m-%d %H:%M')

api(){ curl -s --noproxy '*' --max-time 5 -H "$A" "${API}$1"; }

echo "# Clash 体系活清单 (生成于 $ts)"
echo
echo "## 📜 脚本 ($( /bin/ls "$SCRIPTS_DIR"/*.sh 2>/dev/null | wc -l | tr -d ' ') 个, 真源 repo/scripts/, ~/.local/bin 软链)"
echo "| 脚本 | 功能 | cron |"
echo "|------|------|------|"
cron_map() {
  crontab -l 2>/dev/null | grep -oE "^[0-9*/ ]+ .*/$1\.sh" | awk '{print $1,$2,$3,$4,$5}' | head -1
}
declare_descriptions() {
  case "$1" in
    clash-health) echo "全链路 (服务/节点/Reality/derper/DNS)";;
    clash-proxy-guard) echo "系统代理端口自愈";;
    clash-traffic) echo "流量 CSV 统计";;
    clash-bw-warn) echo "搬瓦工恢复探测+通知";;
    clash-probe) echo "全节点 TCP 存活";;
    clash-cert-check) echo "阿里/GCP/derp 证书到期";;
    clash-git-sync) echo "SSOT 仓库幂等提交";;
    clash-status) echo "一键终端总览";;
    clash-toggle) echo "紧急断开/恢复";;
    clash-profile) echo "场景切换 (Meta 菜单)";;
    clash-notify) echo "Telegram 推送";;
    webrtc-check) echo "WebRTC 泄漏检测";;
    clash-inventory) echo "本清单生成器";;
    bwg-usage) echo "搬瓦工流量监控 (64clouds API, 80%告警)";;
    check-nodes) echo "全节点真实转发巡检 (手动, --ip 看出口)";;
    rotate-cf-token) echo "CF token 轮换 (写回服务器 acme 并验证)";;
    refresh-cf-ips) echo "CF 优选 IP 腐化巡检 (手动)";;
    bootstrap-mac) echo "新 Mac 从零部署 (装 Meta)";;
    sync-mac) echo "已装机器幂等同步体系 (软链/双写/7cron)";;
    ts_stun) echo "Tailscale 格式 STUN 检测";;
    *) echo "-";;
  esac
}
for f in "$SCRIPTS_DIR"/*.sh; do
  [ -f "$f" ] || continue
  name=$(basename "$f" .sh)
  c=$(cron_map "$name")
  [ -z "$c" ] && c="手动"
  printf "| %s.sh | %s | %s |\n" "$name" "$(declare_descriptions "$name")" "$c"
done

echo
echo "## ⚙️ 配置 (SSOT: repo/ssot → build.py → 双写部署)"
RULES=$(api /rules | python3 -c "import json,sys;print(len(json.load(sys.stdin).get('rules',[])))" 2>/dev/null)
PROXY_INFO=$(api /proxies | python3 -c "
import json,sys
d=json.load(sys.stdin)['proxies']
g={'Selector','URLTest','Fallback','Direct','Reject','Pass','GLOBAL'}
nodes=[n for n,p in d.items() if p.get('type') not in g]
groups=[n for n,p in d.items() if p.get('type') in g and n!='GLOBAL']
print(f'{len(nodes)}节点 {len(groups)}组')" 2>/dev/null)
echo "- 主配置: ~/.config/clash.meta/config.yaml + iCloud 容器双写 — **${RULES:-?} 规则 / ${PROXY_INFO:-?}**"
echo "- 场景: config(主场) / work(精简) / travel(回国) — clash-profile.sh 或 Meta 菜单切换"
echo "- 共享conf: repo/scripts/clash-scripts.conf (软链 ~/.local/etc/)"

echo
echo "## 📊 日志与数据"
for f in clash-health.log clash-traffic.csv clash-cert-state clash-gitsync.log; do
  p="$HOME/.local/log/$f"
  [ -f "$p" ] && echo "- ~/.local/log/$f — $(du -h "$p" | awk '{print $1}')"
done

echo
echo "## 🖥️ 服务器端 ($(ssh -o ConnectTimeout=4 root@43.173.115.36 'echo OK' 2>/dev/null | grep -q OK && echo '硅谷通' || echo '硅谷SSH超时') / $(ssh -o ConnectTimeout=4 root@43.142.115.242 'echo OK' 2>/dev/null | grep -q OK && echo '上海通' || echo '上海SSH超时'))"
echo "- 腾讯云硅谷 43.173.115.36 — VLESS+Reality :8443 (无证书模式) ✅"
echo "- 腾讯云上海 43.142.115.242 (Rocky 9.4) — Tailscale derper :8443 + 原生 STUN :3478"
DERP_EXP=$(echo | openssl s_client -connect derp.fshwjw.top:8443 -servername derp.fshwjw.top 2>/dev/null | openssl x509 -noout -enddate 2>/dev/null | cut -d= -f2)
echo "  - derp 证书: ${DERP_EXP:-探测失败} (acme.sh 自动续)"
echo "- 阿里云 47.253.89.56 — VMess 证书 acme+cron"
echo "- GCP 34.58.87.36 — SS-2022/VMess 证书 acme+cron"

echo
echo "## 📦 Git 仓库 & 🖥️ 多机"
echo "- $REPO — $(cd "$REPO" && git log --oneline | wc -l | tr -d ' ') commits (iCloud SharedConf/ClashConfig 同步)"
MINI_OK=$(ssh -o ConnectTimeout=5 mini 'pgrep -x "ClashX Meta" >/dev/null && networksetup -getwebproxy Wi-Fi | grep -q "Enabled: Yes" && echo YES' 2>/dev/null)
echo "- macmini: $([ "$MINI_OK" = "YES" ] && echo '✅ Meta 运行 + 系统代理开' || echo '⚠️ 异常/不可达')"
echo "- 本机: $(pgrep -x 'ClashX Meta' >/dev/null && echo '✅ Meta 运行' || echo '⚠️ Meta 未跑')"

echo
FLEET_POLICY=$(/usr/bin/python3 -I -B -c 'import pathlib,sys; print(pathlib.Path(sys.argv[1]).resolve().parent.parent / "fleet.yaml")' "$0")
fleet_cache_view --states "$HOME/.local/log/fleet-states" \
  --states-reason "$HOME/.local/log/fleet-states.reasons.json" \
  --metrics "$HOME/.local/log/fleet-metrics" \
  --metrics-reason "$HOME/.local/log/fleet-metrics.reasons.json" \
  --policy-file "$FLEET_POLICY" \
  --inventory-yaml "$FLEET_POLICY"
N3_FLEET_EXIT_STATUS=$?

echo
echo "## 📖 知识文档"
echo "- .omo/_knowledge/network/clash-node-architecture.md (架构 SSOT 快照)"
echo "- 本清单由 clash-inventory.sh 生成 — 勿手工复制粘贴当真值"
exit "$N3_FLEET_EXIT_STATUS"
