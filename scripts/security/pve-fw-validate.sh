#!/bin/bash
# PVE 防火墙规则候选文件校验（用 PVE 自己的解析器，零写入）
#
# 用法: bash scripts/security/pve-fw-validate.sh <候选.fw> [更多候选.fw...]
#
# 用途: 在把任何 .fw 内容写进 /etc/pve/firewall 之前，先过一遍 PVE 的解析器。
#       PVE 遇到不认识的规则参数**不报错，只 warn 并丢弃那条规则** ⇒
#       一份写错的配置可以「看起来生效、实则半条规则都没进去」。
#       本脚本把那种静默丢弃变成可见的失败。
#
# 零写入保证：候选文件只写到 PVE 的 /tmp 临时目录，校验完立即删除；
#             不碰 /etc/pve/firewall、不 reload、不重启任何服务。
#
# 退出码: 0 = 全部候选解析通过（无告警）；1 = 有告警或抛错
#
# ⚠ 已知边界：解析器只查**语法**，不查语义。
#   例：`-p tcp -dport 99999` 解析器放行，但到 iptables 落地阶段才会失败。
#   所以本脚本是**必要不充分**的前置闸，落地后仍须 `pve-firewall compile` + 实测验证。
set -uo pipefail

BASE="$HOME/Project/work-agent"
PVE_IP="192.168.77.10"
PVE_KEY="$HOME/.ssh/id_ed25519_um870"
SSH_USER="root"

[ $# -ge 1 ] || { echo "用法: $0 <候选.fw> [...]"; exit 1; }

for f in "$@"; do
  [ -f "$f" ] || { echo "[FAIL] 候选文件不存在: $f"; exit 1; }
done

TMPD="/tmp/fwvalidate-$$"
REMOTE_DIR="$TMPD"

# 1) 把候选文件送上去（只进 /tmp）
ssh -i "$PVE_KEY" -o BatchMode=yes -o ConnectTimeout=8 \
    -o StrictHostKeyChecking=accept-new "$SSH_USER@$PVE_IP" "mkdir -p '$REMOTE_DIR'" || exit 1
for f in "$@"; do
  scp -q -i "$PVE_KEY" -o BatchMode=yes -o ConnectTimeout=8 \
      "$f" "$SSH_USER@$PVE_IP:$REMOTE_DIR/" || exit 1
done

# 2) 用 PVE 自己的解析器逐个校验
cat > "$TMPD.check.pl" <<'PERL'
use strict; use warnings;
use PVE::Firewall;
my $cluster_fw_conf = PVE::Firewall::load_clusterfw_conf();
my $bad = 0;
for my $f (@ARGV) {
    # 每个文件必须用全新的 empty_conf —— 解析器会 mutate 它，复用会导致规则数串台
    my $empty = { rules=>[], options=>{}, aliases=>{}, ipset=>{}, ipset_comments=>{} };
    my @w; local $SIG{__WARN__} = sub { push @w, $_[0] };
    my $c = eval { PVE::Firewall::generic_fw_config_parser($f, $cluster_fw_conf, $empty, 'vm') };
    if ($@) { printf("FILE %s\nERROR %s\n", $f, $@); $bad = 1; next; }
    if (@w) { $bad = 1; printf("FILE %s\nWARN %s", $f, $_) for @w; }
    my $o = $c->{options} || {};
    printf("FILE %s\n", $f);
    printf("OPTS policy_in=%s policy_out=%s enable=%s\n",
        $o->{policy_in}//'-', $o->{policy_out}//'(unset->ACCEPT)', $o->{enable}//'-');
    my $rules = $c->{rules} || [];
    printf("RULES %d\n", scalar @$rules);
    for my $r (@$rules) {
        my @g; for my $k (qw(dest proto dport)) { push @g, "$k=$r->{$k}" if defined $r->{$k}; }
        printf("RULE %-6s %-6s %s\n", $r->{type}//'', $r->{action}//'', join(' ', @g));
    }
}
exit($bad);
PERL
scp -q -i "$PVE_KEY" -o BatchMode=yes -o ConnectTimeout=8 \
    "$TMPD.check.pl" "$SSH_USER@$PVE_IP:$REMOTE_DIR/check.pl" || exit 1

REMOTE_ARGS=""
for f in "$@"; do
  REMOTE_ARGS="$REMOTE_ARGS $REMOTE_DIR/$(basename "$f")"
done

ssh -i "$PVE_KEY" -o BatchMode=yes -o ConnectTimeout=10 \
    -o StrictHostKeyChecking=accept-new "$SSH_USER@$PVE_IP" \
    "perl '$REMOTE_DIR/check.pl' $REMOTE_ARGS; rc=\$?; rm -rf '$REMOTE_DIR'; exit \$rc"
RC=$?

rm -f "$TMPD.check.pl" >/dev/null 2>&1 || true
[ "$RC" -eq 0 ] && echo "[OK] 全部候选解析通过" || echo "[FAIL] 存在解析告警或错误（PVE 会丢弃这些规则）"
exit "$RC"
