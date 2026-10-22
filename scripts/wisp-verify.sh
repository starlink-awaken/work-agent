#!/bin/bash
# 独立出口切换后核验（只读）
#
# 用法: bash scripts/wisp-verify.sh
#
# 用途: WISP 切换完成后，验证出口收口是否真的达成。
#       只读：不改任何配置、不重启服务、不发通知。
#       与 scripts/wisp-preflight.sh 配套使用（切换前 / 切换后）。
#
# 退出码: 0 = 全部关键项通过；1 = 有关键项未通过
set -uo pipefail

BASE="$HOME/Project/work-agent"
PVE_IP="192.168.77.10"
PVE_KEY="$HOME/.ssh/id_ed25519_um870"
SSH_USER="root"
VMS=("101:192.168.77.11" "102:192.168.77.12")
NEW_GATEWAY="192.168.77.1"

FAIL_COUNT=0
pass() { printf '  \033[32mPASS\033[0m %s\n' "$1"; }
fail() { printf '  \033[31mFAIL\033[0m %s\n' "$1"; FAIL_COUNT=$((FAIL_COUNT+1)); }
warn() { printf '  \033[33mWARN\033[0m %s\n' "$1"; }
info() { printf '  ---- %s\n' "$1"; }
head2() { printf '\n\033[1m== %s ==\033[0m\n' "$1"; }

ssh_to() {
    local host="$1"; shift
    local out rc
    out=$(ssh -i "$PVE_KEY" -o BatchMode=yes -o ConnectTimeout=6 \
        -o StrictHostKeyChecking=accept-new "$SSH_USER@$host" "$@" 2>/dev/null)
    rc=$?
    if [ "$rc" -ne 0 ]; then
        # 陈旧 ARP 缓存会让 ssh 报「No route to host」（2026-10-22 实测）：
        # 清一次 ARP 条目再重试，避免把缓存问题误判成节点故障。
        # 输出必须捕获后再打印，否则两次尝试的结果会拼接
        arp -d "$host" >/dev/null 2>&1 || true
        out=$(ssh -i "$PVE_KEY" -o BatchMode=yes -o ConnectTimeout=6 \
            -o StrictHostKeyChecking=accept-new "$SSH_USER@$host" "$@" 2>/dev/null)
        rc=$?
    fi
    [ -n "$out" ] && printf '%s\n' "$out"
    return "$rc"
}

echo "WISP 切换后核验 —— $(date '+%Y-%m-%d %H:%M:%S %Z')"
echo "本脚本只读，不修改任何配置。"

# ================================================================
head2 "1. 双 VM 出网（经新出口）"
# ================================================================
for entry in "${VMS[@]}"; do
    vid="${entry%%:*}"; vip="${entry##*:}"
    printf '  VM %s (%s)\n' "$vid" "$vip"
    route=$(ssh_to "$vip" "ip route show default 2>/dev/null | awk '{print \$3}'" | tail -1)
    if [ "$route" = "$NEW_GATEWAY" ]; then
        pass "VM $vid 默认网关 = $NEW_GATEWAY（已脱离 MBP NAT）"
    elif [ -n "$route" ]; then
        fail "VM $vid 默认网关 = $route，仍不是 $NEW_GATEWAY"
    else
        fail "VM $vid 查不到默认网关"
    fi

    code=$(ssh_to "$vip" "curl -s -o /dev/null -w '%{http_code}' --max-time 10 https://deb.debian.org/ 2>/dev/null" | tail -1)
    if [ "$code" = "200" ]; then
        pass "VM $vid 出网正常 (HTTP 200)"
    else
        fail "VM $vid 出网异常 (HTTP ${code:-无响应})"
    fi

    # 出向路径不应再经 MBP 临时 NAT
    ntp=$(ssh_to "$vip" "timedatectl show -p NTPSynchronized --value 2>/dev/null" | tail -1)
    [ "$ntp" = "yes" ] && pass "VM $vid NTP 同步正常" || warn "VM $vid NTP 未同步 ($ntp)"
done

# ================================================================
head2 "2. PVE 防火墙出向策略"
# ================================================================
for fw in 101 102; do
    content=$(ssh_to "$PVE_IP" "cat /etc/pve/firewall/$fw.fw 2>/dev/null")
    [ -z "$content" ] && continue
    policy_out=$(echo "$content" | awk -F': *' '/^policy_out:/{print $2}')
    out_rules=$(echo "$content" | grep -c '^OUT ' || true)
    printf '  %s.fw\n' "$fw"
    if [ "$policy_out" = "DROP" ] && [ "${out_rules:-0}" -eq 0 ]; then
        fail "$fw 出向仍被全封（policy_out: DROP 且无 OUT 规则）"
    elif echo "$content" | grep -q "OUT ACCEPT.*$NEW_GATEWAY"; then
        pass "$fw 已放行到新出口 $NEW_GATEWAY"
    else
        pass "$fw 出向未被全封（policy_out=${policy_out:-ACCEPT}，OUT 规则 ${out_rules:-0} 条）"
    fi
done

# ================================================================
head2 "3. MBP 临时 NAT 已撤除"
# ================================================================
FWD=$(sysctl -n net.inet.ip.forwarding 2>/dev/null)
if [ "$FWD" = "0" ]; then
    pass "net.inet.ip.forwarding = 0（转发已关）"
else
    fail "net.inet.ip.forwarding = $FWD —— MBP 仍在做跨网转发"
fi

if sudo -n pfctl -s nat >/dev/null 2>&1; then
    NAT_LINES=$(sudo -n pfctl -s nat 2>/dev/null | grep -vc '^#' || true)
    if [ "${NAT_LINES:-0}" -eq 0 ]; then
        pass "pf nat 无生效规则"
    else
        fail "pf nat 仍有 $NAT_LINES 行规则"
    fi
else
    warn "需人工核验 pf：sudo pfctl -s nat | grep -v '^#' | grep -c ."
fi

# ================================================================
head2 "4. 出口不经单位办公网"
# ================================================================
# 出口链路应只经 en8（实验网接口）到 192.168.77.1，不经 en10（办公网）
DEF_IF=$(route -n get 223.5.5.5 2>/dev/null | awk '/interface:/{print $2}')
if [ "$DEF_IF" = "en8" ]; then
    pass "到公网的默认出口走 en8（实验网 → 随身 WiFi），不经办公网"
elif [ "$DEF_IF" = "en10" ]; then
    fail "到公网的默认出口仍是 en10（单位办公网）—— 出口未真正切换"
else
    warn "默认出口接口为 ${DEF_IF:-未知}"
fi

# ================================================================
head2 "5. 舰队巡检与每日闭环"
# ================================================================
cd "$BASE" || exit 1
if bash scripts/um870_monitor.sh >/tmp/wisp-verify-monitor.out 2>&1; then
    pass "巡检 exit 0（全绿）"
else
    fail "巡检非 0 —— 见 /tmp/wisp-verify-monitor.out"
    tail -3 /tmp/localbrain-monitor.log | sed 's/^/       /'
fi

TODAY=$(date +%F)
if [ -d "$HOME/Results/localbrain/$TODAY" ]; then
    OK_N=$(grep -l '"status": "succeeded"' "$HOME/Results/localbrain/$TODAY"/*.json 2>/dev/null | wc -l | tr -d ' ')
    TOT_N=$(ls "$HOME/Results/localbrain/$TODAY"/*.json 2>/dev/null | wc -l | tr -d ' ')
    if [ "${OK_N:-0}" -eq "${TOT_N:-0}" ] && [ "${TOT_N:-0}" -gt 0 ]; then
        pass "今日每日闭环 $OK_N/$TOT_N 成功"
    else
        fail "今日每日闭环 $OK_N/$TOT_N 成功（期望全绿）"
    fi
else
    warn "今日尚无每日闭环结果（$TODAY 目录不存在）"
fi

# ================================================================
head2 "汇总"
# ================================================================
echo "  FAIL=$FAIL_COUNT"
if [ "$FAIL_COUNT" -gt 0 ]; then
    echo "  结论：\033[31m切换未完全收口，按 WISP-CUTOVER §4 回滚或补做未完成步骤\033[0m"
    exit 1
fi
echo "  结论：\033[32m出口收口达成，实验网出网不再经单位办公网\033[0m"
exit 0
