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
for d in $(diskutil list 2>/dev/null | grep -E "^/dev/disk[0-9]+ \(external, physical\)" | grep -oE "^/dev/disk[0-9]+"); do
  echo "--- $d ---"
  diskutil mount "$d" 2>&1 | head -2
done

echo
echo "########## [4] 挂上后再判裸 open（挂载态才是真实使用态） ##########"
python3 - <<'PY' 2>&1
import os, signal, errno
def alarm(s,f): raise TimeoutError()
signal.signal(signal.SIGALRM, alarm)
for p in ["/Volumes/Macintosh HD", "/Volumes/Model", "/Volumes/MODEL-STORE"]:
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
diskutil unmount /dev/disk9s1 >/dev/null 2>&1
diskutil unmount /dev/disk5   >/dev/null 2>&1
diskutil unmountDisk /dev/disk4 >/dev/null 2>&1
diskutil unmountDisk /dev/disk8 >/dev/null 2>&1
ls -1 /Volumes

echo
echo "########## [7] Respire 链路是否正常（重启后自愈验证） ##########"
ps -eo pid,ppid,etime,command 2>/dev/null | grep -E "[r]espire-supervisor|[r]srs runtime run" | head -5
echo "--- 记忆链路 ---"
# ⚠ `rsrs` 不在非交互 SSH 的默认 PATH 里 ⇒ 用绝对路径（mini 侧是 ~/.rsrs/bin/）
RSRS_BIN="$HOME/.rsrs/bin/rsrs"
if [ -x "$RSRS_BIN" ]; then
  "$RSRS_BIN" sync --json 2>&1 | head -c 400; echo
else
  echo "  ⚠ 未找到 $RSRS_BIN"
fi
