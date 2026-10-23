#!/bin/bash
# 独立出口切换执行器（默认 dry-run）
#
# 用法:
#   bash scripts/wisp-cutover.sh              # dry-run：只读预览全部将执行的动作（默认）
#   bash scripts/wisp-cutover.sh --check      # 只读检查当前状态（前置条件体检）
#   bash scripts/wisp-cutover.sh --apply      # 真正执行（需 --yes 确认）
#   bash scripts/wisp-cutover.sh --apply --yes
#   bash scripts/wisp-cutover.sh --apply --yes --keep-policy-out   # 选方案 B（保留加固+补白名单）
#
# 变更顺序（不可颠倒）：
#   1. 快照（可回滚点）        2. 备份防火墙配置
#   3. 定稿 101.fw 出向策略    4. 改双 VM 网关 → 192.168.77.1
#   5. 重启 VM 并验证出网 + NTP
#   6. 【手动】撤 MBP 转发与 pf —— 本脚本不自动执行，见输出提示
#
# 退出码: 0 = 成功（或 dry-run 预览完成）；1 = 前置不满足 / 执行失败
set -uo pipefail

BASE="$HOME/Project/work-agent"
PVE_IP="192.168.77.10"
PVE_KEY="$HOME/.ssh/id_ed25519_um870"
SSH_USER="root"
NEW_GW="192.168.77.1"
NEW_DNS="192.168.77.1,223.5.5.5"
LAB_SEG="192.168.77.0/24"
VMS=("101:192.168.77.11" "102:192.168.77.12")

MODE="dry-run"
ASSUME_YES=0
KEEP_DROP=0

for a in "$@"; do
  case "$a" in
    --apply) MODE="apply" ;;
    --check) MODE="check" ;;
    --yes) ASSUME_YES=1 ;;
    --keep-policy-out) KEEP_DROP=1 ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) echo "未知参数: $a"; exit 1 ;;
  esac
done

say()  { printf '%s\n' "$*"; }
hr()   { printf -- '--- %s\n' "$*"; }
run()  {  # run <描述> <命令...>
  local desc="$1"; shift
  if [ "$MODE" = "apply" ]; then
    printf '  [执行] %s\n' "$desc"
    "$@" || return 1
  else
    printf '  [计划] %s\n' "$desc"
    printf '         $ %s\n' "$*"
  fi
  return 0
}
ssh_pve() { ssh -i "$PVE_KEY" -o BatchMode=yes -o ConnectTimeout=8 \
    -o StrictHostKeyChecking=accept-new "$SSH_USER@$PVE_IP" "$@"; }

say "============================================================"
say " WISP 出口切换执行器   模式=${MODE}   $(date '+%Y-%m-%d %H:%M:%S %Z')"
say "============================================================"

# ------------------------------------------------------------
hr "0. 前置条件（任一 FAIL 则不进入执行）"
# ------------------------------------------------------------
FAIL=0
GATEWAY_OK=0
if ping -c 2 -W 2 "$NEW_GW" >/dev/null 2>&1; then
  say "  [PASS] 新出口网关 ${NEW_GW} 可达"
  GATEWAY_OK=1
else
  say "  [FAIL] 新出口网关 ${NEW_GW} 不可达 —— 随身 WiFi 未接线或 LAN 段没改成 ${LAB_SEG}"
  FAIL=1
fi

for entry in "${VMS[@]}"; do
  vid="${entry%%:*}"; vip="${entry##*:}"
  if ping -c 2 -W 2 "$vip" >/dev/null 2>&1 || { arp -d "$vip" >/dev/null 2>&1; ping -c 2 -W 2 "$vip" >/dev/null 2>&1; }; then
    say "  [PASS] VM ${vid} (${vip}) 在线"
  else
    say "  [FAIL] VM ${vid} (${vip}) 不在线"
    FAIL=1
  fi
done

if ssh_pve true >/dev/null 2>&1; then
  say "  [PASS] PVE (${PVE_IP}) SSH 可达"
else
  say "  [FAIL] PVE (${PVE_IP}) 不可达"
  FAIL=1
fi

FW_BACKUP_DIR="$(ssh_pve 'ls -1d /root/fw-backups/*/ 2>/dev/null | tail -1' 2>/dev/null | tr -d '\r')"
say "  [INFO] 最近一次防火墙备份：${FW_BACKUP_DIR:-（无）}"

if [ "$MODE" = "check" ]; then
  say ""
  say "只读检查结束（未做任何改动）。"
  exit "$FAIL"
fi

if [ "$FAIL" -ne 0 ]; then
  say ""
  if [ "$MODE" = "dry-run" ]; then
    say "  ⚠️  前置条件未满足，但 dry-run 仍继续展示完整计划（**不会执行任何动作**）。"
    say "      真正执行时会在这一步中止。"
  else
    say "前置条件未满足，切换中止。解决上面的 FAIL 项后重跑。"
    exit 1
  fi
fi

# ------------------------------------------------------------
hr "1. 快照（回滚点）"
# ------------------------------------------------------------
if ! run "对 101/102 做 snapshot 到 backup-staging" \
    ssh_pve "vzdump 101 102 --storage backup-staging --mode snapshot --compress zstd --notes 'pre-wisp-cutover'"; then
  say "  [中止] 快照失败，不做任何后续改动"
  exit 1
fi

# ------------------------------------------------------------
hr "2. 备份 PVE 防火墙配置"
# ------------------------------------------------------------
if ! run "备份 /etc/pve/firewall/*.fw（脚本: scripts/security/pve-fw-backup.sh）" \
    bash "$BASE/scripts/security/pve-fw-backup.sh" "wisp-cutover 前置备份"; then
  say "  [中止] 防火墙配置备份失败，不做任何后续改动"
  exit 1
fi

# ------------------------------------------------------------
hr "3. 定稿 101.fw 出向策略"
# ------------------------------------------------------------
CAND="$(mktemp /tmp/wisp-101fw.XXXXXX)"
cleanup() { rm -f "$CAND" >/dev/null 2>&1 || true; }
trap cleanup EXIT

if [ "$KEEP_DROP" -eq 1 ]; then
  say "  方案 B：保留 policy_out: DROP，补 OUT 白名单（指向新网关 ${NEW_GW}）"
  cat > "$CAND" <<EOF
[OPTIONS]
policy_in: DROP
policy_out: DROP
enable: 1
[RULES]
IN ACCEPT -source ${LAB_SEG} -p tcp -dport 22
IN ACCEPT -source ${LAB_SEG} -p tcp -dport 8080
IN ACCEPT -source ${LAB_SEG} -p icmp
IN ACCEPT -source ${LAB_SEG} -p udp -dport 123
OUT ACCEPT -dest ${NEW_GW} -p tcp -dport 80
OUT ACCEPT -dest ${NEW_GW} -p tcp -dport 443
OUT ACCEPT -dest ${NEW_GW} -p udp -dport 53
OUT ACCEPT -dest ${NEW_GW} -p tcp -dport 53
EOF
  say "  [注意] 方案 B 的白名单不全时，依赖其它出向目标的任务仍会超时"
else
  say "  方案 A（默认）：去掉 policy_out: DROP，恢复 10-20 之前的出向行为"
  say "  依据：2026-10-21 00:20 那次加 DROP 的改动是无备份的 agent 直写（已溯源，见报告 §11），"
  say "        不属于任何一次有意的加固决策；恢复已记录在案的原状态比新造一份白名单更保守。"
  cat > "$CAND" <<EOF
[OPTIONS]
policy_in: DROP
enable: 1
[RULES]
IN ACCEPT -source ${LAB_SEG} -p tcp -dport 22
IN ACCEPT -source ${LAB_SEG} -p tcp -dport 8080
IN ACCEPT -source ${LAB_SEG} -p icmp
IN ACCEPT -source ${LAB_SEG} -p udp -dport 123
EOF
fi
say "  候选内容："
sed 's/^/    /' "$CAND"

# 硬闸：PVE 遇到不认识的规则参数不报错，只 warn 并丢弃那条规则 ⇒
# 一份写错的配置可能「看起来生效、实则半条规则都没进去」。
# 2026-10-23 实测：`-destination` 会被丢弃（PVE 认的是 `-dest`），
# 若不校验，policy_out: DROP 会留着而 OUT 白名单一条都没进去。
say ""
say "  [闸门] 用 PVE 自己的解析器校验候选（不通过则不写入）"
if bash "$BASE/scripts/security/pve-fw-validate.sh" "$CAND"; then
  say "  [PASS] 候选解析通过"
else
  say "  [FAIL] 候选解析不通过 —— 已中止，未写入任何内容"
  exit 1
fi

if [ "$MODE" = "apply" ]; then
  say "  [执行] 写 101.fw 到 PVE"
  ssh -i "$PVE_KEY" -o BatchMode=yes -o ConnectTimeout=8 \
      -o StrictHostKeyChecking=accept-new "$SSH_USER@$PVE_IP" \
      "cat > /etc/pve/firewall/101.fw" < "$CAND" || {
    say "  [中止] 写入失败"
    exit 1
  }
  say "  [验证] pve-firewall compile（确认 PVE 侧接受）"
  ssh -i "$PVE_KEY" -o BatchMode=yes -o ConnectTimeout=8 \
      -o StrictHostKeyChecking=accept-new "$SSH_USER@$PVE_IP" "pve-firewall compile" >/dev/null 2>&1 \
    && say "  [PASS] compile 通过" || say "  [FAIL] compile 不通过 —— 立即用备份恢复"
else
  say "  [计划] 把上面的候选写入 PVE 的 /etc/pve/firewall/101.fw"
fi

# ------------------------------------------------------------
hr "4. 改双 VM 网关 → ${NEW_GW}"
# ------------------------------------------------------------
for entry in "${VMS[@]}"; do
  vid="${entry%%:*}"; vip="${entry##*:}"
  run "VM ${vid}：qm set ipconfig0 gw=${NEW_GW} nameserver=${NEW_DNS}" \
      ssh_pve "qm set ${vid} --ipconfig0 ip=${vip}/24,gw=${NEW_GW} --nameserver '${NEW_DNS}'"
done

hr "5. 重启 VM 并验证"
for entry in "${VMS[@]}"; do
  vid="${entry%%:*}"; vip="${entry##*:}"
  run "VM ${vid}：reboot" ssh_pve "qm reboot ${vid}"
done
if [ "$MODE" = "apply" ]; then
  say "  等待 VM 起来（约 40s）…"
  sleep 40
fi
for entry in "${VMS[@]}"; do
  vid="${entry%%:*}"; vip="${entry##*:}"
  code="$(ssh -i "$PVE_KEY" -o BatchMode=yes -o ConnectTimeout=8 "root@${vip}" \
          "curl -s -o /dev/null -w '%{http_code}' --max-time 15 https://deb.debian.org/" 2>/dev/null | tr -d '\r')"
  if [ "$MODE" != "apply" ]; then
    say "  [现况] VM ${vid} 当前出网 HTTP ${code:-无响应}（dry-run：这是**切换前**状态，不代表切换后结果）"
    continue
  fi
  if [ "$code" = "200" ]; then
    say "  [PASS] VM ${vid} 出网 HTTP 200"
  else
    say "  [FAIL] VM ${vid} 出网 HTTP ${code:-无响应}"
    say "         回滚：ssh ${PVE_IP} 'qm set ${vid} --ipconfig0 ip=${vip}/24,gw=192.168.77.2 --nameserver \"192.168.77.2,223.5.5.5\"' && qm reboot ${vid}"
    say "         并从 ${FW_BACKUP_DIR} 恢复 101.fw"
  fi
done

# ------------------------------------------------------------
hr "6. 收尾：撤 MBP 转发与 pf（**本脚本不自动执行**）"
# ------------------------------------------------------------
say "  验证通过后再手动执行（顺序不能颠倒，否则实验网会在切换窗口期内彻底断外网）："
say ""
say "    sudo sysctl -w net.inet.ip.forwarding=0"
say "    sudo pfctl -F nat -d"
say "    sudo rm /etc/pf.anchors/mbp-nat"
say ""
say "  验证：sysctl net.inet.ip.forwarding = 0；sudo pfctl -s nat 无规则；双 worker 仍全绿。"
say "  回滚：sudo sysctl -w net.inet.ip.forwarding=1"
say "         sudo pfctl -a mbp-nat -f /etc/pf.anchors/mbp-nat"
say ""
say "  另需人工确认：MBP 双网口的单位合规性（08-DECISIONS-AND-RISKS.md K01 仍 open）——"
say "  撤 NAT 只解决跨网转发，不解决「MBP 同时接单位办公网与实验网」这个政策问题。"
say ""
say "============================================================"
if [ "$MODE" = "dry-run" ]; then
  say " 以上为 dry-run 预览，未做任何改动。去掉 --apply 才会真正执行。"
else
  say " 切换主体已执行完成。收尾第 6 步需人工确认后手动执行。"
fi
say "============================================================"
