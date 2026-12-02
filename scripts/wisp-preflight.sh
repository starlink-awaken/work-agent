#!/bin/bash
# 独立出口切换前置核验（只读）
#
# 用法: bash scripts/wisp-preflight.sh
#
# 用途: 在动任何配置之前，把 WISP 切换的前置条件一次性查清。
#       只读：允许主动 ping/SSH 读取现场，但不改任何网络配置、PVE、VM，
#       不清理 ARP 缓存，也不接受或写入未知 SSH 主机密钥，不发通知。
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
LAB_IP="192.168.77.2"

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
        -o StrictHostKeyChecking=yes -o UpdateHostkeys=no \
        "$SSH_USER@$host" "$@" 2>/dev/null)
    rc=$?
    # 只使用既有 known_hosts 信任；未知或变更的主机密钥直接失败，
    # 交由调用方报告为不可判/失败，不以 accept-new 或重试改变本机状态。
    [ -n "$out" ] && printf '%s\n' "$out"
    return "$rc"
}

# 探活是主动网络读数；失败即返回失败，不清理本机 ARP 缓存或自动重试。
# 这样 FAIL/不可判 仍反映本次测量，而不会改变下一次测量的本机网络状态。
probe_host() {  # probe_host <ip> [ping_count]
    local ip="$1" cnt="${2:-2}"
    ping -c "$cnt" -W 2 "$ip" >/dev/null 2>&1
}

iface_by_ip() {  # iface_by_ip <local-ip>
    local ip="$1"
    ifconfig 2>/dev/null | awk -v wanted_ip="$ip" '
        /^[[:alnum:]]+[0-9]*:/ {
            iface=$1
            sub(/:$/, "", iface)
        }
        $1 == "inet" && $2 == wanted_ip {
            print iface
            exit
        }
    '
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
        info "候选网关 $gw 本次 ICMP 未响应（$label）；可用性未证实"
    fi
done

if [ -z "$GATEWAY_OK" ]; then
    fail "候选网关均未获得 ICMP 响应；可用性未证实（不据此推断设备状态或网络配置）"
    warn "WISP-CUTOVER §0 决定整个方案走向：带网口？LAN 段能否改成 $LAB_SEG？"
else
    pass "选定出口网关：$GATEWAY_OK"
    if ping -c 2 -W 3 223.5.5.5 >/dev/null 2>&1; then
        pass "公网地址 223.5.5.5 有 ICMP 响应（仅证明 ICMP；DNS/HTTP 由后续应用探测判定）"
    else
        warn "公网地址 223.5.5.5 本次 ICMP 未响应（仅 ICMP 可用性未证实；DNS/HTTP 由后续应用探测判定）"
    fi
fi

# ================================================================
head2 "2. 网段冲突（上行段 vs 实验网段）"
# ================================================================
if [ -z "$GATEWAY_OK" ]; then
    warn "无候选网关可比对 —— 跳过网段冲突检查"
else
    lab_if=$(iface_by_ip "$LAB_IP")
    if [ -z "$lab_if" ]; then
        fail "找不到持有实验网地址 $LAB_IP 的本机接口；实验网路径未证实"
    elif route_info=$(route -n get "$GATEWAY_OK" 2>/dev/null); then
        route_if=$(printf '%s\n' "$route_info" | awk '/interface:/{print $2; exit}')
        if [ "$route_if" = "$lab_if" ]; then
            pass "$GATEWAY_OK 走实验网接口 $lab_if（持有 $LAB_IP）"
        elif [ -n "$route_if" ]; then
            fail "$GATEWAY_OK 路由接口为 $route_if，不是持有 $LAB_IP 的实验网接口 $lab_if；路径前置不满足"
        else
            fail "$GATEWAY_OK 路由读数无 interface 字段；路径可用性未证实"
        fi
    else
        fail "$GATEWAY_OK 路由读取失败；路径接口与原因未判"
    fi
fi

CONFLICT=$(arp -a 2>/dev/null | grep -cE "192\.168\.77\.(1|254) " || true)
if [ "${CONFLICT:-0}" -gt 0 ]; then
    info "ARP 表中已见候选网关"
else
    info "ARP 表中暂无候选网关；原因未判"
fi

# ================================================================
head2 "3. 两台执行 VM 现状"
# ================================================================
for entry in "${VMS[@]}"; do
    vid="${entry%%:*}"; vip="${entry##*:}"
    printf '  VM %s (%s)\n' "$vid" "$vip"
    if probe_host "$vip" 1; then
        pass "VM $vid 对 ICMP 有响应"
    else
        warn "VM $vid 本次 ICMP 未响应；在线状态未证实，继续读取配置与 HTTP"
    fi

    if raw_qm_config=$(ssh_to "$PVE_IP" "qm config $vid"); then
        ipconfig=$(printf '%s\n' "$raw_qm_config" | awk '/^ipconfig0:/{print; exit}')
        if [ -z "$ipconfig" ]; then
            info "ipconfig0: 未声明；实际网关仍需现场核验"
        else
            info "ipconfig0: $ipconfig"
            if echo "$ipconfig" | grep -q "gw=192.168.77.1"; then
                pass "VM $vid 网关已是新出口 192.168.77.1"
            elif echo "$ipconfig" | grep -q "gw=192.168.77.2"; then
                warn "VM $vid 网关仍是 MBP 临时 NAT (192.168.77.2) —— 切换时需改"
            else
                warn "VM $vid 网关未显式设置，需确认实际路由"
            fi
        fi
    else
        fail "VM $vid 的 PVE 配置命令失败；SSH/命令失败原因未判"
        info "ipconfig0: 读取失败（原因未判）"
    fi

    if http_out=$(ssh_to "$vip" "curl -s -o /dev/null -w '%{http_code}' --max-time 8 https://deb.debian.org/ 2>/dev/null"); then
        code=$(printf '%s\n' "$http_out" | tail -1)
        case "$code" in
            200) pass "VM $vid 当前可出网 (HTTP $code)" ;;
            "")  fail "VM $vid HTTP 读数为空；出网可用性未证实（原因未判）" ;;
            *)   warn "VM $vid 出网返回 HTTP $code" ;;
        esac
    else
        fail "VM $vid 的 HTTP 读数失败；SSH/命令失败原因未判"
    fi
done

# ================================================================
head2 "4. PVE 防火墙现状（出向策略）"
# ================================================================
for fw in 101 102; do
    if ! content=$(ssh_to "$PVE_IP" "cat /etc/pve/firewall/$fw.fw 2>/dev/null"); then
        fail "$fw.fw 读取失败；文件存在性与原因未判"
        continue
    fi
    if [ -z "$content" ]; then
        fail "$fw.fw 读取结果为空；防火墙策略未判"
        continue
    fi
    policy_out=$(echo "$content" | awk -F': *' '/^policy_out:/{print $2}')
    out_rules=$(echo "$content" | grep -c '^OUT ' || true)
    printf '  %s.fw\n' "$fw"
    info "policy_out=${policy_out:-（未声明）}  OUT 规则数=${out_rules:-0}"
    case "$policy_out" in
        DROP)
            fail "$fw policy_out=DROP；当前预检未验证每条 OUT 规则的动作、目标、协议和端口，不把规则存在等同于所需流量放行"
            ;;
        ACCEPT) pass "$fw policy_out=ACCEPT" ;;
        *) fail "$fw policy_out 未声明或值未知；出向策略未判" ;;
    esac
done

if ! cluster=$(ssh_to "$PVE_IP" "cat /etc/pve/firewall/cluster.fw 2>/dev/null"); then
    fail "cluster.fw 读取失败；文件存在性与原因未判"
elif [ -z "$cluster" ]; then
    fail "cluster.fw 读取结果为空；防火墙策略未判"
else
    c_out=$(echo "$cluster" | awk -F': *' '/^policy_out:/{print $2}')
    c_out_rules=$(echo "$cluster" | grep -c '^OUT ' || true)
    info "cluster.fw policy_out=${c_out:-（未声明）}  OUT 规则数=${c_out_rules:-0}"
    case "$c_out" in
        DROP)
            fail "cluster.fw policy_out=DROP；当前预检未验证每条 OUT 规则的动作、目标、协议和端口，集群所需出向流量未证实"
            ;;
        ACCEPT) pass "cluster.fw policy_out=ACCEPT" ;;
        *) fail "cluster.fw policy_out 未声明或值未知；集群出向策略未判" ;;
    esac
fi

# ================================================================
head2 "5. MBP 临时 NAT 现状（切换后需撤除）"
# ================================================================
if FWD=$(sysctl -n net.inet.ip.forwarding 2>/dev/null); then
    case "$FWD" in
        1) warn "MBP 正在做 IP 转发（net.inet.ip.forwarding=1）—— 切换后需按 WISP-CUTOVER §3 步骤 4 撤除" ;;
        0) pass "MBP 未做 IP 转发" ;;
        *) fail "MBP forwarding 读数为未知值 '$FWD'；转发状态未判" ;;
    esac
else
    fail "MBP forwarding 读取失败；转发状态未判"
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
BACKUP_DIR="$HOME/Backups/um870-dump"
if [ ! -d "$BACKUP_DIR" ] || [ ! -r "$BACKUP_DIR" ] || [ ! -x "$BACKUP_DIR" ]; then
    fail "备份目录缺失或不可读：$BACKUP_DIR；备份状态未判"
elif BACKUP_MATCHES=$(find "$BACKUP_DIR" -type f -name "*.vma.zst" -mtime -2 -print 2>/dev/null); then
    if [ -n "$BACKUP_MATCHES" ]; then
        BACKUP_COUNT=$(printf '%s\n' "$BACKUP_MATCHES" | wc -l | tr -d ' ')
        info "48h 内发现 $BACKUP_COUNT 个近期 .vma.zst 候选文件；完整性与可恢复性未验证"
    else
        fail "可读备份目录内未发现 48h 内的 .vma.zst 候选文件"
    fi
else
    fail "备份目录扫描失败；备份状态未判"
fi

if [ -f "$HOME/.localbrain-last-restore" ]; then
    pass "还原演练标记存在：$(head -1 "$HOME/.localbrain-last-restore")"
else
    warn "无还原演练标记（~/.localbrain-last-restore）"
fi

if snap_raw=$(ssh_to "$PVE_IP" "pvesm list backup-staging 2>/dev/null"); then
    SNAP_OK=$(printf '%s\n' "$snap_raw" | head -1)
    if [ -n "$SNAP_OK" ]; then
        pass "快照存储 backup-staging 有返回读数"
    else
        fail "快照存储 backup-staging 读取结果为空；可用性未证实"
    fi
else
    fail "快照存储 backup-staging 读取失败；存在性与原因未判"
fi

# ================================================================
head2 "汇总"
# ================================================================
echo "  FAIL=$FAIL_COUNT  WARN=$WARN_COUNT"
if [ "$FAIL_COUNT" -gt 0 ]; then
    echo "  结论：\033[31m前置条件未满足，先解决 FAIL 项再动配置\033[0m"
    exit 1
fi
echo "  结论：\033[32m预检未发现 FAIL；仅表示本次已检查项目无阻断，不构成配置/切换授权，也不证明未检查能力可用\033[0m"
exit 0
