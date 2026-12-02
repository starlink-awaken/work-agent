#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
if ! command -v python3 >/dev/null 2>&1; then
  echo '需要系统Python3.9+。只读plan/check不会安装依赖。' >&2
  echo '请在本机确认系统/角色及既有网络或PVE工作负载保护后，人工执行：' >&2
  echo 'sudo apt-get --no-remove --no-upgrade --no-install-recommends install python3' >&2
  echo '完成后重跑：sudo bash setup.sh。此命令不刷新索引、不改源、不升级既有包。' >&2
  exit 3
fi
PYTHON="$(command -v python3)"
if [[ "$(uname -s)" == Linux ]]; then
  if [[ ! -x /usr/bin/timeout ]]; then
    echo 'BLOCKED：缺少coreutils timeout，不能有界校验安装包。' >&2
    exit 3
  fi
  VERIFY=(/usr/bin/timeout --signal=KILL 30 "$PYTHON")
else
  VERIFY=("$PYTHON")
fi
# 只运行隔离stdlib内联校验器；任何USB业务模块都在清单验证以后导入。
"${VERIFY[@]}" -I -B - "$SCRIPT_DIR" "$@" <<'PY'
import hashlib
from pathlib import Path
import sys
if sys.version_info < (3, 9):
    sys.exit('BLOCKED：需要Python3.9+')
def metadata_sidecar(path):
    if path.name == '.DS_Store':
        if path.stat().st_size > 1048576:
            return False
        data = path.read_bytes()
        return len(data) <= 1048576 and data.startswith(bytes.fromhex('0000000142756431'))
    if not path.name.startswith('._'):
        return False
    buddy = path.with_name(path.name[2:])
    if buddy.is_symlink() or not (buddy.is_file() or buddy.is_dir()) or path.stat().st_size > 65536:
        return False
    data = path.read_bytes()
    if len(data) < 26 or data[:8] != bytes.fromhex('0005160700020000'):
        return False
    count = int.from_bytes(data[24:26], 'big')
    end = 26 + count * 12
    if not count or count > 64 or end > len(data):
        return False
    for index in range(count):
        entry = data[26 + index * 12:38 + index * 12]
        offset = int.from_bytes(entry[4:8], 'big')
        length = int.from_bytes(entry[8:12], 'big')
        if offset < end or offset + length > len(data):
            return False
    return True

root = Path(sys.argv[1])
manifest = root / 'SHA256SUMS'
try:
    if not manifest.exists():
        if not any(arg in ('--help', '-h', '--plan', '--check') for arg in sys.argv[2:]):
            sys.exit('BLOCKED：无SHA256SUMS的开发树只允许UNPACKAGED plan/check/help')
    else:
        if manifest.is_symlink():
            raise ValueError('SHA256SUMS不可为软链')
        entries = set()
        for line in manifest.read_text().splitlines():
            if not line:
                continue
            digest, name = line.split('  ', 1)
            rel = Path(name)
            if rel.is_absolute() or '..' in rel.parts or name in entries or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
                raise ValueError('清单格式/路径无效')
            path = root / rel
            if any(part.is_symlink() for part in (path,) + tuple(path.parents)):
                raise ValueError('拒绝软链清单成员')
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError('摘要不匹配: ' + name)
            entries.add(name)
        required = {'setup.sh', 'fleet_setup.py', 'setup_core.py', 'fs_ops.py', 'lib/_bounded_read.py'}
        for path in root.rglob('*'):
            relative = path.relative_to(root).as_posix()
            if path.is_symlink() or '__pycache__' in path.parts or path.suffix in ('.pyc', '.pyo', '.so', '.pyd', '.dylib'):
                raise ValueError('拒绝可加载缓存/扩展或软链: ' + relative)
            if not path.is_file() or relative == 'SHA256SUMS':
                continue
            if metadata_sidecar(path):
                continue
            if path.name.startswith('._'):
                raise ValueError('AppleDouble格式/同名文件校验失败: ' + relative)
            required.add(relative)
        if not required.issubset(entries):
            raise ValueError('执行依赖未完整列入SHA256SUMS')
except (OSError, ValueError) as exc:
    sys.exit('BLOCKED：启动前完整性校验失败: ' + str(exc))
PY
exec "$PYTHON" -I -B -c 'import runpy,sys; sys.path.insert(0,sys.argv[1]); sys.argv=sys.argv[2:]; runpy.run_path(sys.argv[0],run_name="__main__")' "$SCRIPT_DIR" "$SCRIPT_DIR/fleet_setup.py" "$@"
