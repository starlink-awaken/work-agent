#!/bin/bash
# oc-upgrade.sh — 从 npm registry 直取 OpenCode V2 二进制并原子升级
#
# 用法：
#   scripts/oc-upgrade.sh <version>        例: scripts/oc-upgrade.sh 2.4.4
#
# 可选环境变量：
#   OC_DRY_RUN=1         只解析/下载/校验/报告；不替换二进制、不重启服务
#   OC_SKIP_DB_BACKUP=1  跳过 opencode.db 快照（默认会快照）
#   OC_ASSUME_YES=1      跳过交互确认
#   OC_FORCE=1           允许安装与当前相同的版本
#
# 背景：内置 `opencode upgrade --method curl` 在慢网络上会因
# `Failed to fetch package information` 失败。本脚本改为直接按 npm tarball
# 下载 + 双重校验（sha1 shasum + sha512 integrity），再原子替换。
#
# 只改 $HOME/.opencode/bin/opencode 一个文件；opencode2 shim 与
# $HOME/.local/bin/opencode 包装器均不触碰。

set -euo pipefail

# ── 参数与常量 ───────────────────────────────────────────────────
NEW_VERSION="${1:-}"
DRY_RUN="${OC_DRY_RUN:-0}"
SKIP_DB_BACKUP="${OC_SKIP_DB_BACKUP:-0}"
ASSUME_YES="${OC_ASSUME_YES:-0}"
FORCE="${OC_FORCE:-0}"

OC_BIN_DIR="$HOME/.opencode/bin"
OC_BIN="$OC_BIN_DIR/opencode"
# 服务类命令优先走包装器（它会注入 Keychain 凭据）；没有则退回真实二进制。
OC_CLI="$HOME/.local/bin/opencode"
[ -x "$OC_CLI" ] || OC_CLI="$OC_BIN"

OC_DATA_DIR="$HOME/.local/share/opencode"
OC_DB="$OC_DATA_DIR/opencode.db"

TMP_ROOT=""

# ── 辅助函数 ─────────────────────────────────────────────────────
die() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

# 从任意 `--version` 输出里抽 X.Y.Z；抽不到返回空串（不触发 set -e）。
extract_version() {
  grep -Eo '[0-9]+\.[0-9]+\.[0-9]+' | head -1 || true
}

human_size() {
  local bytes
  bytes="$(stat -f %z "$1" 2>/dev/null || stat -c %s "$1" 2>/dev/null || echo 0)"
  awk -v b="$bytes" 'BEGIN {
    split("B KB MB GB TB", u, " ")
    i = 1
    while (b >= 1024 && i < 5) { b /= 1024; i++ }
    if (i == 1) { printf "%d %s\n", b, u[i] } else { printf "%.1f %s\n", b, u[i] }
  }'
}

cleanup() {
  # 只清临时工作目录；备份文件永不删除。
  if [ -n "$TMP_ROOT" ] && [ -d "$TMP_ROOT" ]; then
    rm -rf "$TMP_ROOT"
  fi
}
trap cleanup EXIT

TOTAL_STEPS=9
if [ "$DRY_RUN" = "1" ]; then
  TOTAL_STEPS=6
fi
STEP=0
step() {
  STEP=$((STEP + 1))
  printf '\n[%d/%d] %s\n' "$STEP" "$TOTAL_STEPS" "$1"
}

confirm() {
  if [ "$ASSUME_YES" = "1" ]; then
    return 0
  fi
  if [ ! -t 0 ]; then
    printf '非交互环境且未设 OC_ASSUME_YES=1，拒绝继续。\n' >&2
    return 1
  fi
  printf '%s [y/N] ' "$1"
  local ans
  read -r ans || true
  case "$ans" in
    y | Y | yes | YES) return 0 ;;
    *) return 1 ;;
  esac
}

# 升级后任一环节失败 → 恢复备份二进制并重启服务。
rollback() {
  printf '\n回滚：恢复 %s -> %s\n' "$BAK_BIN" "$OC_BIN" >&2
  if [ -f "$BAK_BIN" ]; then
    local tmp
    tmp="$OC_BIN.rollback.$$"
    if cp -p "$BAK_BIN" "$tmp" && chmod +x "$tmp" && mv "$tmp" "$OC_BIN"; then
      printf '已恢复旧二进制：%s\n' "$BAK_BIN" >&2
    else
      printf '回滚复制失败，请手工执行：cp -p %s %s\n' "$BAK_BIN" "$OC_BIN" >&2
    fi
  else
    printf '备份不存在：%s\n' "$BAK_BIN" >&2
  fi
  "$OC_CLI" service restart >/dev/null 2>&1 || true
  die "$*"
}

# ── 前置守卫 ─────────────────────────────────────────────────────
if [ "$(id -u)" -eq 0 ]; then
  die "拒绝以 root 运行；OpenCode 升级必须由普通用户执行"
fi

if [ -z "$NEW_VERSION" ]; then
  die "用法: $0 <version>（例: $0 2.4.4）"
fi

if ! [[ "$NEW_VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  die "版本号格式应为 X.Y.Z，收到: $NEW_VERSION"
fi

[ -x "$OC_BIN" ] || die "未找到可执行文件: $OC_BIN"

OLD_VERSION="$("$OC_BIN" --version 2>/dev/null | extract_version)"
[ -n "$OLD_VERSION" ] || die "无法从 $OC_BIN --version 解析当前版本"

if [ "$OLD_VERSION" = "$NEW_VERSION" ] && [ "$FORCE" != "1" ]; then
  die "已安装 ${NEW_VERSION}；如需强制重装请设 OC_FORCE=1"
fi

# ── [1] 解析平台目标 ─────────────────────────────────────────────
step "解析平台与 npm 目标包"
OS="$(uname -s)"
ARCH="$(uname -m)"
case "$OS-$ARCH" in
  Darwin-arm64) NPM_TARGET="cli-darwin-arm64" ;;
  Darwin-x86_64) NPM_TARGET="cli-darwin-x64" ;;
  Linux-x86_64) NPM_TARGET="cli-linux-x64" ;;
  Linux-aarch64 | Linux-arm64) NPM_TARGET="cli-linux-arm64" ;;
  *) die "不支持的平台: ${OS}-${ARCH}（已知: darwin-arm64 / darwin-x64 / linux-x64 / linux-arm64）" ;;
esac
NPM_PACKAGE="@opencode/$NPM_TARGET"
echo "平台: $OS-$ARCH"
echo "目标包: $NPM_PACKAGE@$NEW_VERSION"
echo "当前版本: v$OLD_VERSION"

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/oc-upgrade.XXXXXX")"
WORK="$TMP_ROOT"
TGZ="$WORK/$NPM_TARGET-$NEW_VERSION.tgz"

# ── [2] 下载 tarball ─────────────────────────────────────────────
step "下载 tarball"
TGZ_URL="https://registry.npmjs.org/@opencode/${NPM_TARGET}/-/${NPM_TARGET}-${NEW_VERSION}.tgz"
echo "URL: $TGZ_URL"
DL_START="$(date +%s)"
if ! curl -sS --fail --http1.1 --retry 5 -C - --max-time 1800 -o "$TGZ" "$TGZ_URL"; then
  die "下载失败: $TGZ_URL"
fi
DL_END="$(date +%s)"
DL_SECS=$((DL_END - DL_START))
[ "$DL_SECS" -gt 0 ] || DL_SECS=1
DL_BYTES="$(wc -c <"$TGZ" | tr -d ' ')"
DL_MBPS="$(awk -v b="$DL_BYTES" -v s="$DL_SECS" 'BEGIN { printf "%.2f", b / 1048576 / s }')"
echo "下载完成: $(human_size "$TGZ")，${DL_SECS}s，${DL_MBPS} MB/s"

# ── [3] 双重校验（sha1 + sha512）─────────────────────────────────
step "校验完整性（shasum + integrity）"
META="$WORK/version.json"
META_URL="https://registry.npmjs.org/@opencode/${NPM_TARGET}/${NEW_VERSION}"
if ! curl -sS --fail --http1.1 --retry 5 --max-time 120 -o "$META" "$META_URL"; then
  die "获取 registry 元数据失败: $META_URL"
fi

if ! REG_SHASUM="$(python3 -c '
import json, sys
doc = json.load(open(sys.argv[1]))
print(doc["dist"]["shasum"])
' "$META")"; then
  die "无法从元数据解析 dist.shasum"
fi
if ! REG_INTEGRITY="$(python3 -c '
import json, sys
doc = json.load(open(sys.argv[1]))
print(doc["dist"]["integrity"])
' "$META")"; then
  die "无法从元数据解析 dist.integrity"
fi

if command -v shasum >/dev/null 2>&1; then
  LOCAL_SHA1="$(shasum -a 1 "$TGZ" | awk '{print $1}')"
else
  LOCAL_SHA1="$(sha1sum "$TGZ" | awk '{print $1}')"
fi
LOCAL_SHA512_B64="$(openssl dgst -sha512 -binary "$TGZ" | openssl base64 -A)"

case "$REG_INTEGRITY" in
  sha512-*) REG_SHA512_B64="${REG_INTEGRITY#sha512-}" ;;
  *) die "元数据 integrity 不是 sha512 格式: $REG_INTEGRITY" ;;
esac

if [ "$LOCAL_SHA1" != "$REG_SHASUM" ]; then
  die "sha1 不匹配（本地 $LOCAL_SHA1 ≠ registry ${REG_SHASUM}）"
fi
echo "sha1 通过: $LOCAL_SHA1"

if [ "$LOCAL_SHA512_B64" != "$REG_SHA512_B64" ]; then
  die "sha512 不匹配（本地 $LOCAL_SHA512_B64 ≠ registry ${REG_SHA512_B64}）"
fi
echo "sha512 通过"

# ── [4] 解包并校验新二进制版本 ───────────────────────────────────
step "解包并校验二进制版本"
tar xzf "$TGZ" -C "$WORK"
NEW_BIN="$WORK/package/bin/opencode"
[ -f "$NEW_BIN" ] || die "tarball 内缺少 package/bin/opencode"
chmod +x "$NEW_BIN"
NEW_BIN_VERSION="$("$NEW_BIN" --version 2>/dev/null | extract_version)"
[ -n "$NEW_BIN_VERSION" ] || die "无法解析新二进制版本"
if [ "$NEW_BIN_VERSION" != "$NEW_VERSION" ]; then
  die "新二进制版本 $NEW_BIN_VERSION ≠ 请求版本 $NEW_VERSION"
fi
echo "新二进制版本: v$NEW_BIN_VERSION"

# ── [5] 隔离校验（不碰线上安装）─────────────────────────────────
step "隔离环境运行 debug agents --standalone"
VAL_DATA="$WORK/validate/data"
VAL_CACHE="$WORK/validate/cache"
VAL_STATE="$WORK/validate/state"
mkdir -p "$VAL_DATA" "$VAL_CACHE" "$VAL_STATE"
AGENTS_JSON="$WORK/agents.json"
AGENTS_ERR="$WORK/agents.err"
if ! XDG_DATA_HOME="$VAL_DATA" \
  XDG_CACHE_HOME="$VAL_CACHE" \
  XDG_STATE_HOME="$VAL_STATE" \
  OPENCODE_DISABLE_MODELS_FETCH=true \
  "$NEW_BIN" debug agents --standalone >"$AGENTS_JSON" 2>"$AGENTS_ERR"; then
  sed -n '1,20p' "$AGENTS_ERR" >&2 || true
  die "隔离校验失败（debug agents --standalone 非零退出）"
fi
if ! AGENT_IDS="$(python3 -c '
import json, sys
agents = json.load(open(sys.argv[1]))
print(" ".join(str(a.get("id", "?")) for a in agents))
' "$AGENTS_JSON")"; then
  die "隔离校验输出不是合法 JSON"
fi
[ -n "$AGENT_IDS" ] || die "隔离校验未解析到任何 agent id"
echo "隔离校验通过，发现 agent: $AGENT_IDS"

# ── DRY RUN 到此为止 ─────────────────────────────────────────────
if [ "$DRY_RUN" = "1" ]; then
  step "DRY RUN 汇总（未替换二进制、未重启服务）"
  echo "目标: v$OLD_VERSION -> v$NEW_VERSION"
  echo "tarball: $TGZ"
  echo "下载: $(human_size "$TGZ")，${DL_SECS}s，${DL_MBPS} MB/s"
  echo "校验: sha1 与 sha512 均通过；隔离 debug agents 通过"
  echo "将执行（真实运行时）："
  echo "  备份 $OC_BIN.bak-$OLD_VERSION"
  echo "  快照 $OC_DB.pre-${NEW_VERSION}（除非 OC_SKIP_DB_BACKUP=1）"
  echo "  原子替换 $OC_BIN"
  echo "  $OC_CLI service restart"
  echo "已跳过: 备份、替换、service restart"
  exit 0
fi

# ── 交互确认 ─────────────────────────────────────────────────────
if ! confirm "确认将 OpenCode v$OLD_VERSION 升级到 v$NEW_VERSION ?"; then
  echo "已取消，未做任何修改。"
  exit 0
fi

# ── [6] 备份二进制与数据库 ───────────────────────────────────────
step "备份当前二进制与数据库"
BAK_BIN="$OC_BIN.bak-$OLD_VERSION"
if [ -e "$BAK_BIN" ]; then
  echo "二进制备份已存在，保留不覆盖: ${BAK_BIN}（$(human_size "$BAK_BIN")）"
else
  cp -p "$OC_BIN" "$BAK_BIN"
  echo "已备份二进制: ${BAK_BIN}（$(human_size "$BAK_BIN")）"
fi

DB_BAK="$OC_DB.pre-$NEW_VERSION"
DB_BAK_WAL="$DB_BAK-wal"
if [ "$SKIP_DB_BACKUP" = "1" ]; then
  echo "OC_SKIP_DB_BACKUP=1，跳过数据库快照"
elif [ -f "$OC_DB" ]; then
  if [ -e "$DB_BAK" ]; then
    echo "数据库快照已存在，保留不覆盖: ${DB_BAK}（$(human_size "$DB_BAK")）"
  else
    cp -p "$OC_DB" "$DB_BAK"
    echo "已快照数据库: ${DB_BAK}（$(human_size "$DB_BAK")）"
  fi
  if [ -f "$OC_DB-wal" ]; then
    if [ -e "$DB_BAK_WAL" ]; then
      echo "数据库 WAL 快照已存在，保留不覆盖: ${DB_BAK_WAL}（$(human_size "$DB_BAK_WAL")）"
    else
      cp -p "$OC_DB-wal" "$DB_BAK_WAL"
      echo "已快照数据库 WAL: ${DB_BAK_WAL}（$(human_size "$DB_BAK_WAL")）"
    fi
  fi
else
  echo "未找到数据库文件，跳过快照: $OC_DB"
fi

# ── [7] 原子替换 ─────────────────────────────────────────────────
step "原子替换二进制"
NEW_INSTALL="$OC_BIN.new"
cp -p "$NEW_BIN" "$NEW_INSTALL"
chmod +x "$NEW_INSTALL"
mv "$NEW_INSTALL" "$OC_BIN"
INSTALLED_VERSION="$("$OC_BIN" --version 2>/dev/null | extract_version)"
if [ "$INSTALLED_VERSION" != "$NEW_VERSION" ]; then
  rollback "替换后版本校验失败（$INSTALLED_VERSION ≠ ${NEW_VERSION}）"
fi
echo "已替换: ${OC_BIN}，当前 v$INSTALLED_VERSION"

# ── [8] 重启服务并健康检查 ───────────────────────────────────────
step "重启服务并健康检查"
if ! "$OC_CLI" service restart; then
  rollback "service restart 失败"
fi

STATUS_URL=""
i=0
while [ "$i" -lt 30 ]; do
  if STATUS_URL="$("$OC_CLI" service status 2>/dev/null)"; then
    [ -n "$STATUS_URL" ] && break
  fi
  STATUS_URL=""
  i=$((i + 1))
  sleep 1
done
if [ -z "$STATUS_URL" ]; then
  rollback "service status 在 30s 内未就绪"
fi
echo "服务地址: $STATUS_URL"

LIVE_AGENTS_ERR="$WORK/agents-live.err"
if ! "$OC_CLI" debug agents >"$WORK/agents-live.json" 2>"$LIVE_AGENTS_ERR"; then
  sed -n '1,20p' "$LIVE_AGENTS_ERR" >&2 || true
  rollback "升级后 debug agents 失败"
fi
echo "升级后 debug agents 通过"

# ── [9] 汇总 ─────────────────────────────────────────────────────
step "完成"
FINAL_VERSION="$("$OC_BIN" --version 2>/dev/null | extract_version)"
printf 'OpenCode 升级完成: v%s -> v%s\n' "$OLD_VERSION" "$FINAL_VERSION"
printf '二进制: %s\n' "$OC_BIN"
printf '二进制备份: %s\n' "$BAK_BIN"
if [ "$SKIP_DB_BACKUP" = "1" ]; then
  printf '数据库快照: 已跳过\n'
else
  printf '数据库快照: %s\n' "$DB_BAK"
fi
printf '服务地址: %s\n' "$STATUS_URL"
printf '回滚一行命令:\n'
printf '  cp -p "%s" "%s" && "%s" service restart\n' "$BAK_BIN" "$OC_BIN" "$OC_CLI"
