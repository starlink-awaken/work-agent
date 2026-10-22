#!/bin/bash
# 独立出口切换前置核验（只读）
#
# 用法: bash scripts/wisp-preflight.sh
#
# 用途: 在动任何配置之前，把 WISP 切换的前置条件一次性查清。
#       只读：不改任何网络配置、不改 PVE、不改 VM、不发通知。
#       输出 PASS / WARN / FAIL 三态，FAIL 表示不满足前置条件。
#
# 退出码: 0 = 无 FAIL（可继续）；1 = 有 FAIL（先解决再动）
set -uo pipefail

BASE="$HOME/Project/work-agent"
SECRETS="$BASE/.secrets"

# —— 设备与地址（集中在此，便于扩缩）——
PVE_IP="192.168.77.10"
PVE_KEY="$HOME/.ssh/id_ed25519_um870"
SSH_USER="root"
VMS=("101:192.168.77.11" "102:192.168.77.12")
LAB_SEG="192.168.77.0/24"

# 候选出口网关：随身 WiFi（A 情形）与 360 P1 备选
GATEWAY_CANDIDATES=("192.168.77.1:随身WiFi(A情形)" "192.168.77.254:360P1(备选)")

FAIL_COUNT=0
WARN_COUNT=0

pass() { printf '  \033[32mPASS\033[0m %s\n' "$1"; }
warn() { printf '  \033[33mWARN\033[0m %s\n' "$1"; WARN_COUNT=$((WARN_COUNT+1)); }
fail() { printf '  \033[31mFAIL\033[0m %s\n' "$1"; FAIL_COUNT=$((FAIL_COUNT+1)); }
info() { printf '  ---- %s\n' "$1"; }
head2() { printf '\n\033[1m== %s ==\033[0m\n' "$1"; }

ssh_to() {  # ssh_to <host> <cmd...>
    local host="$1"; shift
    local out rc
    out=$(ssh -i "$PVE_KEY" -o BatchMode=yes -o ConnectTimeout=6 \
        -o StrictHostKeyChecking=accept-new "$SSH_USER@$host" "$@" 2>/dev/null)
    rc=$?
    if [ "$rc" -ne 0 ]; then
        # 陈旧 ARP 缓存会让 ssh 报「No route to host」（2026-10-22 实测）：
        # 清一次 ARP 条目再重试，避免把缓存问题误判成节点故障。
        # 输出必须捕获后再打印，否则两次尝试的结果会拼接（曾出现 HTTP 000000）
        arp -d "$host" >/dev/null 2>&1 || true
        out=$(ssh -i "$PVE_KEY" -o BatchMode=yes -o ConnectTimeout=6 \
            -o StrictHostKeyChecking=accept-new "$SSH_USER@$host" "$@" 2>/dev/null)
        rc=$?
    fi
    [ -n "$out" ] && printf '%s\n' "$out"
    return "$rc"
}

# 探活：单次 ping 会因陈旧 ARP 缓存产生假阴性。
# 2026-10-22 16:0x 实测：en8 上 192.168.77.0/24 全部返回「No route to host」，
# 清掉 ARP 条目后 100% 恢复（PVE 8006 开放、bot SSH 开放、ICMP 0% 丢包）。
# 因此失败时清一次 ARP 再重试，两次都失败才判离线。
probe_host() {  # probe_host <ip> [ping_count]
    local ip="$1" cnt="${2:-2}"
    if ping -c "$cnt" -W 2 "$ip" >/dev/null 2>&1; then
        return 0
    fi
    arp -d "$ip" >/dev/null 2>&1 || true
    ping -c "$cnt" -W 2 "$ip" >/dev/null 2>&1
}

echo "WISP 切换前置核验 —— $(date '+%Y-%m-%d %H:%M:%S %Z')"
echo "本脚本只读，不修改任何配置。"

# ================================================================
head2 "1. 出口网关就位"
# ================================================================
GATEWAY_OK=""
for entry in "${GATEWAY_CANDIDATES[@]}"; do
    gw="${entry%%:*}"; label="${entry##*:}"
    if probe_host "$gw" 2; then
        pass "候选网关 $gw 可达（$label）"
        [ -z "$GATEWAY_OK" ] && GATEWAY_OK="$gw"
    else
        info "候选网关 $gw 不可达（$label）"
    fi
done

if [ -z "$GATEWAY_OK" ]; then
    fail "没有可达的候选网关 —— 随身 WiFi 尚未接线或其 LAN 段不可改（§0 的 A 情形未满足）"
    warn "WISP-CUTOVER §0 决定整个方案走向：带网口？LAN 段能否改成 $LAB_SEG？"
else
    pass "选定出口网关：$GATEWAY_OK"
    if ping -c 2 -W 3 223.5.5.5 >/dev/null 2>&1; then
        pass "经 $GATEWAY_OK 可解析并到达公网 DNS (223.5.5.5)"
    else
        warn "$GATEWAY_OK 可达但公网 DNS 不通 —— 检查随身 WiFi 上行与 DNS 转发"
    fi
fi

# ================================================================
head2 "2. 网段冲突（上行段 vs 实验网段）"
# ================================================================
if [ -z "$GATEWAY_OK" ]; then
    warn "无候选网关可比对 —— 跳过网段冲突检查"
else
    if route -n get "$GATEWAY_OK" 2>/dev/null | grep -q "interface: en8"; then
        pass "$GATEWAY_OK 走实验网接口 en8"
    else
        route_if=$(route -n get "$GATEWAY_OK" 2>/dev/null | awk '/interface:/{print $2}')
        if [ -n "$route_if" ]; then
            warn "$GATEWAY_OK 走的是 $route_if，不是实验网接口 en8 —— 确认物理接线"
        else
            warn "查不到 $GATEWAY_OK 的路由"
        fi
    fi
fi

CONFLICT=$(arp -a 2>/dev/null | grep -cE "192\.168\.77\.(1|254) " || true)
if [ "${CONFLICT:-0}" -gt 0 ]; then
    info "ARP 表中已见候选网关"
else
    info "ARP 表中暂无候选网关（尚未接线属正常）"
fi

# ================================================================
head2 "3. 两台执行 VM 现状"
# ================================================================
for entry in "${VMS[@]}"; do
    vid="${entry%%:*}"; vip="${entry##*:}"
    printf '  VM %s (%s)\n' "$vid" "$vip"
    if ! probe_host "$vip" 1; then
        fail "VM $vid 不在线"
        continue
    fi
    pass "VM $vid 在线"

    ipconfig=$(ssh_to "$PVE_IP" "qm config $vid | grep -E '^ipconfig0:'" | head -1)
    info "ipconfig0: ${ipconfig:-（未设置，走 DHCP）}"
    if echo "$ipconfig" | grep -q "gw=192.168.77.1"; then
        pass "VM $vid 网关已是新出口 192.168.77.1"
    elif echo "$ipconfig" | grep -q "gw=192.168.77.2"; then
        warn "VM $vid 网关仍是 MBP 临时 NAT (192.168.77.2) —— 切换时需改"
    else
        warn "VM $vid 网关未显式设置，需确认实际路由"
    fi

    code=$(ssh_to "$vip" "curl -s -o /dev/null -w '%{http_code}' --max-time 8 https://deb.debian.org/ 2>/dev/null" | tail -1)
    case "$code" in
        200) pass "VM $vid 当前可出网 (HTTP $code)" ;;
        "")  fail "VM $vid 出网无响应 —— 多为 101.fw 的 policy_out: DROP 封堵" ;;
        *)   warn "VM $vid 出网返回 HTTP $code" ;;
    esac
done

# ================================================================
head2 "4. PVE 防火墙现状（出向策略）"
# ================================================================
for fw in 101 102; do
    content=$(ssh_to "$PVE_IP" "cat /etc/pve/firewall/$fw.fw 2>/dev/null")
    if [ -z "$content" ]; then
        info "$fw.fw 不存在（该 VM 无独立防火墙段）"
        continue
    fi
    policy_out=$(echo "$content" | awk -F': *' '/^policy_out:/{print $2}')
    out_rules=$(echo "$content" | grep -c '^OUT ' || true)
    printf '  %s.fw\n' "$fw"
    info "policy_out=${policy_out:-（未设=ACCEPT）}  OUT 规则数=${out_rules:-0}"
    if [ "$policy_out" = "DROP" ] && [ "${out_rules:-0}" -eq 0 ]; then
        fail "$fw 出向被全封（policy_out: DROP 且无 OUT 规则）—— VM 无法出网"
    else
        pass "$fw 出向未被全封"
    fi
done

cluster=$(ssh_to "$PVE_IP" "cat /etc/pve/firewall/cluster.fw 2>/dev/null")
c_out=$(echo "$cluster" | awk -F': *' '/^policy_out:/{print $2}')
info "cluster.fw policy_out=${c_out:-（未设=ACCEPT）}"

# ================================================================
head2 "5. MBP 临时 NAT 现状（切换后需撤除）"
# ================================================================
FWD=$(sysctl -n net.inet.ip.forwarding 2>/dev/null)
if [ "$FWD" = "1" ]; then
    warn "MBP 正在做 IP 转发（net.inet.ip.forwarding=1）—— 切换后需按 WISP-CUTOVER §3 步骤 4 撤除"
else
    pass "MBP 未做 IP 转发"
fi

if sudo -n pfctl -s nat >/dev/null 2>&1; then
    NAT_RULES=$(sudo -n pfctl -s nat 2>/dev/null | wc -l | tr -d ' ')
    warn "MBP pf nat 有 $NAT_RULES 行规则（切换后需撤）"
elif sudo -n true 2>/dev/null; then
    warn "需人工确认：sudo pfctl -s nat | grep -c . （本脚本未提权执行）"
else
    info "无免密 sudo，pf 规则需人工核验：sudo pfctl -s nat | grep -c ."
fi

# ================================================================
head2 "6. 备份与快照（切换前必须可回滚）"
# ================================================================
NEW=$(find "$HOME/Backups/um870-dump" -name "*.vma.zst" -mtime -2 2>/dev/null | wc -l | tr -d ' ')
if [ "${NEW:-0}" -gt 0 ]; then
    pass "48h 内有 $NEW 个新备份（回滚点存在）"
else
    fail "48h 内无新备份 —— 切换前先补备份"
fi

if [ -f "$HOME/.localbrain-last-restore" ]; then
    pass "还原演练标记存在：$(head -1 "$HOME/.localbrain-last-restore")"
else
    warn "无还原演练标记（~/.localbrain-last-restore）"
fi

SNAP_OK=$(ssh_to "$PVE_IP" "pvesm list backup-staging 2>/dev/null | head -1")
if [ -n "$SNAP_OK" ]; then
    pass "快照存储 backup-staging 可用"
else
    warn "未查到 backup-staging 快照存储 —— 确认切换前能下快照"
fi

# ================================================================
head2 "汇总"
# ================================================================
echo "  FAIL=$FAIL_COUNT  WARN=$WARN_COUNT"
if [ "$FAIL_COUNT" -gt 0 ]; then
    echo "  结论：\033[31m前置条件未满足，先解决 FAIL 项再动配置\033[0m"
    exit 1
fi
echo "  结论：\033[32m无阻断项，可进入 WISP-CUTOVER §3 步骤 0-2（只读核验与配置阶段）\033[0m"
exit 0
