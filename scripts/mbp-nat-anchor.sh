#!/bin/bash
# MBP 临时 NAT 锚点诊断（只读）
#
# 用法: bash scripts/mbp-nat-anchor.sh
#
# 用途: 诊断 MBP 上 pf NAT 规则绑定的接口名是否还与当前实际接口一致；
#       接口被重新编号后规则会「静默失效」（pf 不报错，流量不再被 NAT）。
#       本脚本只读：不写 /etc/pf.anchors/mbp-nat、不 reload pf、不改任何网络配置、
#       不发起远程连接。修复命令只打印，不执行。
#
# 退出码: 0 = 本机可读的 NAT 前置条件一致（不代表 PF 已加载或 VM 已转发）
#         1 = 前置条件不满足或无法判定
set -uo pipefail

# —— 设备与地址（集中在此，便于扩缩）——
ANCHOR="/etc/pf.anchors/mbp-nat"
LAB_SEG="192.168.77.0/24"
LAB_IP="192.168.77.2"          # MBP 实验网口地址（接腾达交换机那一侧）

FATAL=0
UNKNOWN=0

pass() { printf '  \033[32mPASS\033[0m %s\n' "$1"; }
warn() { printf '  \033[33mWARN\033[0m %s\n' "$1"; }
fail() { printf '  \033[31mFAIL\033[0m %s\n' "$1"; FATAL=$((FATAL+1)); }
info() { printf '  \033[36mINFO\033[0m %s\n' "$1"; }
head2() { printf '\n\033[1m%s\033[0m\n' "$1"; }

# 列出本机所有接口名
list_ifaces() {
  ifconfig -l 2>/dev/null | tr ' ' '\n' | grep -E '^[a-z0-9]+$' | sort -u
}

# 找出持有指定 IPv4 地址的接口名
iface_by_ip() {
  local want="$1" i
  for i in $(list_ifaces); do
    if ifconfig "$i" 2>/dev/null | grep -q "inet ${want} "; then
      printf '%s' "$i"
      return 0
    fi
  done
  return 1
}

# 硬件端口名（跨接口重编号稳定，用于识别「同一块物理网卡」）
# 例: en11 -> USB 10/100/1G/2.5G LAN
hw_port_of() {
  local dev="$1"
  networksetup -listallhardwareports 2>/dev/null | awk -v want="$dev" '
    /^Hardware Port:/ { port=$0; sub(/^Hardware Port: /,"",port); next }
    /^Device:/ { if ($2 == want) { print port; exit } }
  '
}

# 按硬件端口名反查当前接口名
iface_by_hw_port() {
  local want="$1" i
  for i in $(list_ifaces); do
    [ "$(hw_port_of "$i")" = "$want" ] && { printf '%s' "$i"; return 0; }
  done
  return 1
}

# MAC（脚本上下文可能被系统打码，打码值视为不可读）
mac_of() {
  local m
  m="$(ifconfig "$1" 2>/dev/null | awk '/ether/{print $2}')"
  if [ "$m" = "02:00:00:00:00:00" ] || [ -z "$m" ]; then
    printf '(不可读)'
  else
    printf '%s' "$m"
  fi
}

echo "============================================================"
echo " MBP 临时 NAT 锚点诊断（只读）  $(date '+%Y-%m-%d %H:%M:%S %Z')"
echo "============================================================"

# ------------------------------------------------------------
head2 "1. 规则文件本体"
# ------------------------------------------------------------
if [ ! -f "$ANCHOR" ]; then
  fail "锚点文件不存在：$ANCHOR"
  echo
  echo "结论：MBP 上没有 NAT 规则 —— 实验网无 MBP 侧出网能力。"
  echo "若这符合预期（如已切独立出口），本脚本无需任何修复。"
  exit 1
fi
if ! ANCHOR_CONTENT="$(cat "$ANCHOR" 2>/dev/null)"; then
  fail "锚点文件无法读取：$ANCHOR"
  exit 1
fi
if [ -z "$ANCHOR_CONTENT" ]; then
  fail "锚点文件为空：$ANCHOR；没有可判定的活动规则"
  exit 1
fi
echo "  文件: $ANCHOR"
echo "  内容: ${ANCHOR_CONTENT}"
echo "  mtime: $(stat -f '%Sm' -t '%Y-%m-%d %H:%M:%S' "$ANCHOR" 2>/dev/null)"

# `nat on X` 是实际 NAT 出口；`-> (Y)` 是规则声明的转换地址接口。
# 两者必须分别解析：只有 X 与默认路由出口做一致性比较，Y 只检查接口存在。
ACTIVE_RULES="$(printf '%s\n' "$ANCHOR_CONTENT" | sed 's/#.*$//' | sed '/^[[:space:]]*$/d')"
NAT_IFS="$(printf '%s\n' "$ACTIVE_RULES" \
  | sed -nE 's/^[[:space:]]*nat[[:space:]]+on[[:space:]]+([a-z0-9]+)([[:space:]].*)?$/\1/p' \
  | sort -u)"
TRANSLATION_IFS="$(printf '%s\n' "$ACTIVE_RULES" \
  | sed -nE 's/^[[:space:]]*nat[[:space:]]+on[[:space:]]+[a-z0-9]+.*->[[:space:]]*\(([a-z0-9]+)\).*$/\1/p' \
  | sort -u)"
RULE_IFS="$(printf '%s\n%s\n' "$NAT_IFS" "$TRANSLATION_IFS" \
  | sed '/^$/d' | sort -u)"
if [ -z "$NAT_IFS" ]; then
  warn "未能从规则里解析出 nat on 接口（规则形态可能不是预期的 nat on X ...）"
  FATAL=$((FATAL+1))
  UNKNOWN=$((UNKNOWN+1))
else
  info "NAT 出口接口：$(printf '%s' "$NAT_IFS" | tr '\n' ' ')"
fi
if [ -z "$TRANSLATION_IFS" ]; then
  warn "未能从规则里解析出 -> (Y) 接口（规则形态可能不是预期的 -> (Y)）"
  FATAL=$((FATAL+1))
  UNKNOWN=$((UNKNOWN+1))
else
  info "转换地址接口：$(printf '%s' "$TRANSLATION_IFS" | tr '\n' ' ')"
fi

# ------------------------------------------------------------
head2 "2. 规则引用的接口是否仍存在"
# ------------------------------------------------------------
for i in $RULE_IFS; do
  if ifconfig "$i" >/dev/null 2>&1; then
    info "接口 ${i} 存在（硬件端口：$(hw_port_of "$i")）"
  else
    fail "接口 ${i} 不存在 —— 规则已静默失效（pf 不报错，流量不再被 NAT）"
  fi
done

# ------------------------------------------------------------
head2 "3. 当前实际接口拓扑"
# ------------------------------------------------------------
LAB_IF="$(iface_by_ip "$LAB_IP" || true)"
if [ -n "$LAB_IF" ]; then
  info "实验网口（持有 ${LAB_IP}）= ${LAB_IF}（硬件端口：$(hw_port_of "$LAB_IF")）"
else
  warn "实验网口（持有 ${LAB_IP}）未找到 —— MBP 可能不在实验网侧"
  FATAL=$((FATAL+1))
  UNKNOWN=$((UNKNOWN+1))
fi

EGRESS_IF="$(route -n get default 2>/dev/null | awk '/interface:/{print $2}')"
EGRESS_GW="$(route -n get default 2>/dev/null | awk '/gateway:/{print $2}')"
EGRESS_IP=""
if [ -n "$EGRESS_IF" ]; then
  EGRESS_IP="$(ifconfig "$EGRESS_IF" 2>/dev/null | awk '/inet /{print $2}')"
  info "默认路由出口 = ${EGRESS_IF}（${EGRESS_IP}，MAC $(mac_of "$EGRESS_IF")，硬件端口 $(hw_port_of "$EGRESS_IF")，网关 ${EGRESS_GW}）"
else
  warn "读不到默认路由出口"
  FATAL=$((FATAL+1))
  UNKNOWN=$((UNKNOWN+1))
fi

info "本机带 IPv4 的接口："
list_ifaces | while read -r i; do
  ip4="$(ifconfig "$i" 2>/dev/null | awk '/inet /{print $2}')"
  [ -n "$ip4" ] || continue
  printf '        %-6s %-16s %-22s %s\n' "$i" "$ip4" "$(hw_port_of "$i")" "$(mac_of "$i")"
done

# ------------------------------------------------------------
head2 "4. 转发开关"
# ------------------------------------------------------------
FWD="$(sysctl -n net.inet.ip.forwarding 2>/dev/null || echo '?')"
if [ "$FWD" = "1" ]; then
  info "net.inet.ip.forwarding = 1（转发已开）"
elif [ "$FWD" = "0" ]; then
  info "net.inet.ip.forwarding = ${FWD}（转发未开 —— NAT 规则即使存在也不产生转发）"
  FATAL=$((FATAL+1))
else
  warn "读不到 net.inet.ip.forwarding（不能判定转发是否开启）"
  FATAL=$((FATAL+1))
  UNKNOWN=$((UNKNOWN+1))
fi

# 规则声明的 NAT 出口集合至少要包含当前默认路由出口。
# 其他 nat-on 接口仍在上面的存在性检查中逐条核对；不据此声称 PF 已加载或 VM 实际转发成功。
if [ -n "$NAT_IFS" ] && [ -n "$EGRESS_IF" ]; then
  if ! printf '%s\n' "$NAT_IFS" | grep -Fxq "$EGRESS_IF"; then
    warn "规则出口接口集合不包含当前默认路由出口 ${EGRESS_IF} —— NAT 不能判为有效"
    FATAL=$((FATAL+1))
  fi
fi

# ------------------------------------------------------------
head2 "5. 判定"
# ------------------------------------------------------------
if [ "$FATAL" -eq 0 ]; then
  pass "本机可读的 NAT 前置条件一致（规则接口、默认出口与 forwarding）"
  info "限制：本只读诊断未证明 PF 已加载或 VM 实际转发，不能据此称 NAT 已生效"
  echo
  echo "  仍需注意：接口名可能在下次拔插单位网卡后再次漂移。"
  echo "  巡检时把本脚本列为常规项即可。"
  echo
  echo "============================================================"
  echo " 只读诊断结束，未做任何系统改动"
  echo "============================================================"
  exit 0
fi

if [ "$UNKNOWN" -gt 0 ]; then
  printf '  \033[33mWARN\033[0m 存在 %s 项前置条件不可判定或不满足 —— NAT 不可判定\n' "$FATAL"
else
  printf '  \033[31mFAIL\033[0m 存在 %s 项前置条件不满足 —— NAT 不能判为有效\n' "$FATAL"
fi
echo
echo "  两条路径（都需要你的当次授权，脚本不代执行）："
echo
echo "  [路径一 · 临时续命] 只把接口名换成当前的实际名，规则结构一字不改："
if [ -n "$EGRESS_IF" ]; then
  echo "    sudo cp ${ANCHOR} ${ANCHOR}.bak.\$(date +%Y%m%d%H%M%S)"
  echo "    sudo sh -c 'printf \"nat on ${EGRESS_IF} from ${LAB_SEG} to any -> (${EGRESS_IF})\\n\" > ${ANCHOR}'"
  echo "    sudo pfctl -a mbp-nat -f ${ANCHOR}"
  echo
  echo "    替换前请再确认 ${EGRESS_IF} 确实扮演原 en10 的角色："
  echo "      当前硬件端口 = $(hw_port_of "$EGRESS_IF")"
  ORIG_PORT="USB 10/100/1G/2.5G LAN"
  ORIG_OWNER="$(iface_by_hw_port "$ORIG_PORT" || true)"
  if [ -n "$ORIG_OWNER" ]; then
    echo "      原 en10 那块卡（${ORIG_PORT}）现在的接口名 = ${ORIG_OWNER}"
    if [ "$ORIG_OWNER" != "$EGRESS_IF" ]; then
      echo "      ⚠️ 与当前默认出口 ${EGRESS_IF} 不是同一个 —— 先确认该用哪个，别直接套用上面的命令"
    fi
  else
    echo "      原 en10 那块卡（${ORIG_PORT}）当前未接入"
  fi
else
  echo "    （读不到出口接口名，无法给出具体规则）"
fi
echo
echo "    ⚠️ 该规则把实验网经 MBP 当前默认出口出网。若默认出口是单位办公网，"
echo "       这条通路就是交接包红线里的「个人实验网 ↔ 单位业务网跨域转发」，"
echo "       修好它等于恢复跨域通路 —— 属红线动作，须单独批准。"
echo "    回滚: sudo cp ${ANCHOR}.bak.<时间戳> ${ANCHOR} && sudo pfctl -a mbp-nat -f ${ANCHOR}"
echo
echo "  [路径二 · 正解] 不修 NAT，改为把实验网出网交给独立出口（WISP 切换），"
echo "       切换后 VM 网关直接指向新网关，MBP 侧 NAT 整层撤除。"
echo "       见 docs/WISP-CUTOVER.md §0 / §2.1 / §2.2 / §3。"
echo
echo "  完整变更单（目标/影响/命令/备份/回滚/验证）：docs/MBP-NAT-ANCHOR.md"
echo
echo "============================================================"
echo " 只读诊断结束，未做任何系统改动"
echo "============================================================"
exit 1
