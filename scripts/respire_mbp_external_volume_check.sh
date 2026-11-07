#!/bin/bash
# MBP 外置卷复验脚本（重启后 / 物理拔插后 跑这一个就够）
# 只读，不改任何状态；除 mount/unmount 外无副作用
TMO=12

echo "=============================================="
echo "MBP 外置介质复验  $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "=============================================="

echo
echo "########## [1] 物理外置盘身份（按型号判，别按设备号） ##########"
# ⚠ 只取【physical】设备 —— `diskutil list external` 会把 synthesized / disk image 也列进来
for d in $(diskutil list 2>/dev/null | grep -E "^/dev/disk[0-9]+ \(external, physical\)" | grep -oE "^/dev/disk[0-9]+"); do
  echo "--- $d ---"
  diskutil info "$d" 2>/dev/null | grep -E "Device / Media Name|Protocol|SMART Status|Device Location" | sed 's/^/  /'
done

echo
echo "########## [2] 裸 open() 判定（核心判据：还挂不挂） ##########"
python3 - <<'PY' 2>&1
import os, signal, errno
def alarm(s,f): raise TimeoutError()
signal.signal(signal.SIGALRM, alarm)
def probe(p):
    if not os.path.isdir(p):
        return f"{p:26s} 未挂载"
    signal.alarm(12)
    try:
        fd = os.open(p, os.O_RDONLY); os.close(fd); return f"{p:26s} open OK      ← 活了"
    except TimeoutError: return f"{p:26s} open 挂死    ← 还没好"
    except OSError as e: return f"{p:26s} open FAIL errno={e.errno} {errno.errorcode.get(e.errno)}"
    finally: signal.alarm(0)
for p in ["/Volumes/Macintosh HD", "/Volumes/ThinkRail", "/Volumes/USBDISPLAY",
          "/Volumes/MODEL-STORE", "/Volumes/Model", "/Volumes/Model/LMStudio"]:
    print("  " + probe(p))
PY

echo
echo "########## [3] 尝试挂载两块物理外置盘 ##########"
# ⚠ 挂载会卡在故障盘上 ⇒ 必须带硬超时
# ⚠ 必须用 mountDisk 而不是 mount：APFS 容器的卷（diskNs1）挂在整盘下，
#    `diskutil mount <整盘>` 会报 "failed to mount ... use mountDisk"，卷根本挂不上
for d in $(diskutil list 2>/dev/null | grep -E "^/dev/disk[0-9]+ \(external, physical\)" | grep -oE "^/dev/disk[0-9]+"); do
  echo "--- $d ---"
  perl -e 'alarm 30; exec @ARGV' diskutil mountDisk "$d" 2>&1 | head -2
done

echo
echo "########## [4] 挂上后再判裸 open（挂载态才是真实使用态） ##########"
python3 - <<'PY' 2>&1
import os, signal, errno
def alarm(s,f): raise TimeoutError()
signal.signal(signal.SIGALRM, alarm)
for p in ["/Volumes/Macintosh HD", "/Volumes/ThinkRail", "/Volumes/Model",
          "/Volumes/MODEL-STORE", "/Volumes/USBDISPLAY", "/Volumes/Model/LMStudio"]:
    if not os.path.isdir(p):
        print(f"  {p:24s} 未挂载"); continue
    signal.alarm(12)
    try:
        fd = os.open(p, os.O_RDONLY); os.close(fd); print(f"  {p:24s} open OK")
    except TimeoutError: print(f"  {p:24s} open 挂死")
    except OSError as e: print(f"  {p:24s} open FAIL errno={e.errno} {errno.errorcode.get(e.errno)}")
    finally: signal.alarm(0)
PY

echo
echo "########## [5] 11 条 oMLX 软链是否解析（只解链，不 stat 目标） ##########"
FARM="$HOME/.local/share/omlxc/releases/v3.0.14/app-models"
if [ -d "$FARM" ]; then
  n=0; ok=0; bad=0
  while IFS= read -r link; do
    n=$((n+1))
    tgt=$(readlink "$link" 2>/dev/null)
    if [ -z "$tgt" ]; then bad=$((bad+1)); echo "    [断] $(basename "$link") (无目标)"; continue; fi
    # 只解链，不 stat 目标（卡死的卷上 stat 会挂住）
    case "$tgt" in
      /*) real="$tgt" ;;
      *)  real="$FARM/$tgt" ;;
    esac
    echo "    -> $real"
    ok=$((ok+1))
  done < <(find "$FARM" -maxdepth 1 -type l 2>/dev/null)
  echo "  软链总数 $n · 可解析 $ok · 断链 $bad"
else
  echo "  ⚠ 农场目录不存在: $FARM"
fi

echo
echo "########## [6] 清理：不留悬着读的挂载点 ##########"
# ⚠ 不要硬编码 /dev/diskN —— 设备号会漂（2026-11-07 实测：硬编码导致挂死卷根本没卸掉，
#    外置卷一直留在 /Volumes，powerd 因此一直持有 ExternalMedia 断言）
# ⚠ 也不能无差别卸载 /Volumes 下所有卷 —— 磁盘映像挂载（如 ThinkRail 农场盘）不是外置物理盘，
#    卸掉会影响推理服务。
# ⚠ 判据用 BusProtocol（实测）：外置物理盘 = USB / PCI-Express / Thunderbolt；
#    磁盘映像 = "Disk Image"；内盘 = Internal=true。设备号会漂 ⇒ 一律动态取。
is_external_physical_mount() {
  local mp="$1" bus internal
  bus=$(diskutil info -plist "$mp" 2>/dev/null | plutil -extract BusProtocol raw - 2>/dev/null)
  internal=$(diskutil info -plist "$mp" 2>/dev/null | plutil -extract Internal raw - 2>/dev/null)
  [ "$internal" = "false" ] || return 1
  [ -n "$bus" ] || return 1
  [ "$bus" = "Disk Image" ] && return 1
  return 0
}
for mp in $(mount | perl -ne 'print "$1\n" if m{ on (/Volumes/.*?) \(}'); do
  if is_external_physical_mount "$mp"; then
    echo "  unmount force $mp"
    perl -e 'alarm 25; exec @ARGV' diskutil unmount force "$mp" 2>&1 | head -1
  else
    echo "  跳过（非外置物理盘，如磁盘映像）: $mp"
  fi
done
ls -1 /Volumes

echo
echo "########## [7] Respire 链路是否正常（重启后自愈验证） ##########"
ps -eo pid,ppid,etime,command 2>/dev/null | grep -E "[r]espire-supervisor|[r]srs runtime run|[r]srs --runtime-internal|[r]srs --core-worker-internal" | head -6
echo "--- 记忆链路（常驻 runtime）---"
# ⚠ 判据分三层，**不许折**：常驻进程在不在 / CLI 探针通不通 / 能不能判。
# ⚠ 2026-11-07 20:47 实测：无图形会话时 **登录钥匙串是锁着的**
#   （`security show-keychain-info` → "User interaction is not allowed."）
#   ⇒ `rsrs` 取不到本地会话密钥（它要五把：PASS/SECRET/KDF_SALT/WRAPPED_URK/URK_NONCE）
#   ⇒ CLI 一律报 `need RSRS_PASS (master password)`。
#   ⚠⚠⚥ **那是【读不到】，不是【链路坏了】** —— 不许折成「记忆链路故障」。
RSRS_BIN="$HOME/.rsrs/bin/rsrs"
if [ -x "$RSRS_BIN" ]; then
  # ⚠ `rsrs` 不在非交互 SSH 的默认 PATH 里 ⇒ 用绝对路径（mini 侧是 ~/.rsrs/bin/）
  out="$("$RSRS_BIN" sync --json 2>&1 | head -c 400)"
  echo "$out"
  case "$out" in
    *'"status":"ok"'*)
      echo "  ⇒ CLI 探针：链路通 ✓"
      ;;
    *"need RSRS_PASS"*|*"no local session"*|*"need RSRS_SECRET"*)
      kc="$(security show-keychain-info "$HOME/Library/Keychains/login.keychain-db" 2>&1 | head -1)"
      echo "  ⇒ CLI 探针：【不可判定】—— rsrs 缺本地会话密钥（钥匙串：${kc:-未知}）"
      echo "     ⚠ 这是【读不到】不是【链路坏了】⇒ 链路健康看上面的常驻进程 + runtime 目录写入时间"
      ;;
  esac
else
  echo "  ⚠ 未找到 $RSRS_BIN"
fi
echo "--- runtime 目录最近写入 ---"
ls -ld "$HOME/.rsrs/runtime" 2>/dev/null
