#!/usr/bin/env python3
"""volume_role_audit.py —— **外置卷角色与依赖**的只读体检（⚠ 卷名不是身份，UUID 才是）

⚠⚠⚥⚠▣ **⚠ 为什么要有这条面**（⚠ 2026-11-10 实测）——
⚠ **舰队现在靠【卷名】互相指认，而名字已经不是身份了**：
  - ⚠ `/Volumes/Model`：mini 是 1.0 TB USB SSD（UUID `9AD4869E…`）· MBP 是 2 TB PCIe（⚠ 同名不同物）
  - ⚠ `/Volumes/DockerDesktop`：mini 是 9.9 M 空壳 · MBP 是 125 G 真镜像盘（⚠ 同名不同物）
  - ⚠ 2026-11-10：`/Volumes/Lex` 原地改名为 `/Volumes/Data` ⇒ ⇒ **改卷名 = 改路径 = 断软链**
⇒ ⇒ **本体检把「角色 ↔ UUID ↔ 挂载点 ↔ 依赖」变成机器可核的面**（⚠ 不再只靠人读文档）

⚠⚠⚥⚠▣ **⚠ 四态纪律（⚠ 贯穿全脚本）**——
| 状态 | ⚠ 含义 |
|---|---|
| ⚠ `green` | ⚠ **一致**（⚠ UUID 对 ＋ 挂载点对 ＋ 依赖对） |
| ⚠ `red` | ⚠ **真漂移**（⚠ UUID 对但挂载点变了 ⇒ 改名没改声明；⚠ 或依赖断链/指向陈旧） |
| ⚠ `yellow` | ⚠ **需人工裁决**（⚠ UUID 对但卷【没挂】⇒ ⇒ **不可判**，⚠ 不许折成 red） |
| ⚠ `unjudgeable` | ⚠ **读不到**（⚠ `diskutil` 读不出 ⇒ ⇒ **不许说「盘坏了」**） |
| ⚠ `info` | ⚠ **实测有、声明没有**（⚠ 声明不必穷举 ⇒ ⇒ **不判红**） |

⚠⚠⚥⚠▣ **⚠ 唯一实现不许复制** ——
⚠  - ⚠ **声明面** ⇒ ⇒ `config/volumes.json`（⚠ 角色表的唯一真源）
⚠  - ⚠ **实测面** ⇒ ⇒ `diskutil info -plist`（⚠ 本机只读）
⚠  - ⚠ **不许**在本脚本里再写一份角色表

⚠ **退出码惯例（跟仓内所有体检一致）**：**默认恒返回 0**，判定写在 payload 里
⚠ （`verdict` = `aligned` / `drift` / `unjudgeable`）⇒ ⇒ 需要「红了就退」用 **`--strict`**。

⚠ **用法**：
    python3 scripts/volume_role_audit.py              # 人读
    python3 scripts/volume_role_audit.py --json        # 机器读
    python3 scripts/volume_role_audit.py --strict       # 有 red 就退 1
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / 'config/volumes.json'

# ⚠⚠⚥ **审计不许往它正在体检的那棵树里写东西**（⚠ `__pycache__` 也是写）
#   ⇒ ⇒ **加载期间临时关掉字节码落盘**（⚠ 同 `studio_ledger_anchor_audit` 的那一条）
sys.dont_write_bytecode = True

sys.path.insert(0, str(ROOT / 'scripts'))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源（⚠ 不许内联 subprocess.run）
import _plist_reader as _pr  # noqa: E402  —— §5.150 plist 读法的唯一真源（⚠ 不许自己 plistlib.loads）


def _run(argv, timeout=20):
    """⚠ **只读**跑一个命令。⚠ 走仓内受管封装 ⇒ ⇒ **不许内联 `subprocess.run`**
    （⚠ 它的 `timeout=` 在 POSIX 上会先 `wait()` ⇒ ⇒ 子进程卡住就把父进程一起挂死）。
    ⚠ **跑不起来 / 超时 ⇒ ⇒ 返回 None**（⚠ ⇒ 不可判 ⇒ 不许折成「读到了」）。
    """
    res = _br.run_bounded(argv, timeout=timeout)
    if not res.get('ran') or res.get('status') != 'OK':
        return None
    out = res.get('stdout')
    if out is None:
        return None
    return out if isinstance(out, bytes) else str(out).encode('utf-8', 'replace')

GREEN = 'green'
RED = 'red'
YELLOW = 'yellow'
UNJUDGEABLE = 'unjudgeable'
INFO = 'info'


def load_registry(path: Path = REGISTRY) -> dict:
    """⚠ 读声明面。⚠ 读不到 ⇒ ⇒ **抛**，⚠ 不许默默用空表（⚠ 那会让体检假绿）。"""
    with path.open('rb') as fh:
        return json.load(fh)


def _expand(raw: str) -> Path:
    return Path(raw).expanduser()


def diskutil_info(mount: str, runner=None) -> dict | None:
    """⚠ **只读**读一个挂载点的卷身份。⚠ 读不到 ⇒ ⇒ **返回 None**（⚠ 不许编造）。

    ⚠ `diskutil info -plist` 给的是**结构化**输出 ⇒ ⇒ 不解析人类可读文本。
    """
    argv = ['diskutil', 'info', '-plist', mount]
    out = runner(argv) if runner is not None else _run(argv)
    if not out:
        return None
    parsed = _pr.read_plist_bytes(out, origin=str(mount))
    if parsed.get('state') != 'OK':
        return None
    return parsed.get('data')


def scan_external_volumes(runner=None) -> list[dict]:
    """⚠ **只读**枚举当前挂载的外置卷：⚠ 每卷给 `{uuid, mount, name, device}`。

    ⚠⚠⚥ **⚠ 身份是 UUID，⚠ 挂载点只是它现在长什么样** ⇒ ⇒ **枚举按 UUID 归口**，
    ⚠ **不许按挂载点名归口**（⚠ 否则「改了名但没改声明」会被算成「多了一块盘」）。

    ⚠⚠⚥ **⚠ 只收【真卷】** —— ⚠ `diskutil list -plist external` 的 `AllDisks` 里
    ⚠ 混着 **物理盘 / 合成容器 / EFI 分区** ⇒ ⇒ 那些**不是卷**（⚠ EFI 分区也有 UUID！）
    ⇒ ⇒ **判据：`VolumeUUID` 且 `MountPoint` 非空** ⇒ ⇒ 其余一律不进这个面
    ⇒ ⇒ ⚠ **2026-11-10 真机首跑就撞上这条**：⚠ EFI 分区 `0E239BC6…` 被误报成
    ⚠ 「实测有、声明没有的卷」⇒ ⇒ 现已按 MountPoint 过滤掉。
    """
    argv = ['diskutil', 'list', '-plist', 'external']
    out = runner(argv) if runner is not None else _run(argv)
    if not out:
        return []
    parsed = _pr.read_plist_bytes(out, origin='diskutil list external')
    if parsed.get('state') != 'OK':
        return []
    plist = parsed.get('data') or {}

    vols = []
    seen = set()
    for entry in plist.get('AllDisksAndPartitions', []) or []:
        for part in entry.get('Partitions', []) or []:
            uuid = str(part.get('VolumeUUID') or '').upper()
            mount = str(part.get('MountPoint') or '')
            if not uuid or not mount:
                continue          # ⚠ **EFI 分区 / 未挂载的卷 ⇒ 不是这个面要的东西**
            if uuid in seen:
                continue
            seen.add(uuid)
            vols.append({
                'uuid': uuid,
                'mount': mount,
                'name': str(part.get('VolumeName') or ''),
                'device': str(part.get('DeviceIdentifier') or ''),
            })
    if vols:
        return sorted(vols, key=lambda v: v['uuid'])

    # ⚠⚠⚥ **兜底**：⚠ 某些 macOS 版本不给 `AllDisksAndPartitions` ⇒ ⇒ 退回逐盘问
    for disk in plist.get('AllDisks', []):
        info = diskutil_info(disk, runner=runner)
        if not info:
            continue
        uuid = str(info.get('VolumeUUID', '')).upper()
        mount = str(info.get('MountPoint') or '')
        if not uuid or not mount or uuid in seen:
            continue
        seen.add(uuid)
        vols.append({'uuid': uuid, 'mount': mount,
                     'name': str(info.get('VolumeName', '') or ''),
                     'device': str(disk)})
    return sorted(vols, key=lambda v: v['uuid'])

def list_mounted_volumes(runner=None) -> list[str]:
    """⚠ **只读**列当前挂载的外置卷挂载点（⚠ 只认 `/Volumes/*`）。"""
    return [v['mount'] for v in scan_external_volumes(runner=runner)
            if v['mount'].startswith('/Volumes/')]


def _dep_state(dep: dict) -> dict:
    """⚠ 判一条依赖。⚠ 四态：**读不到 ≠ 断了**（⚠ 断链是**可判定**的，因为 `exists()` 说了算）。"""
    kind = dep.get('kind')
    raw_path = dep.get('path', '')
    target = _expand(raw_path)
    out = {'kind': kind, 'path': raw_path, 'state': UNJUDGEABLE, 'detail': ''}

    if kind == 'symlink':
        try:
            link = target.readlink()
        except OSError:
            out['state'] = RED if target.is_symlink() else UNJUDGEABLE
            out['detail'] = ('不是软链' if not target.is_symlink()
                             else '软链读不出目标')
            return out
        out['target'] = str(link)
        expect = dep.get('expect_target')
        if expect and str(link) != expect:
            out['state'] = RED
            out['detail'] = '指向与声明不符：%s ≠ %s' % (link, expect)
            return out
        if not target.exists():
            out['state'] = RED
            out['detail'] = '断链（目标不存在）：%s' % link
            return out
        out['state'] = GREEN
        out['detail'] = '指向 %s' % link
        return out

    if kind == 'contains':
        try:
            text = target.read_text(errors='replace')
        except OSError:
            out['state'] = UNJUDGEABLE
            out['detail'] = '读不到'
            return out
        expect = dep.get('expect_contains', '')
        if expect and expect not in text:
            out['state'] = RED
            out['detail'] = '声明里没有 %s（⚠ 可能仍是旧路径）' % expect
            return out
        out['state'] = GREEN
        out['detail'] = '含 %s' % expect
        return out

    if kind == 'dir':
        try:
            exists = target.is_dir()
        except OSError:
            exists = False
        if exists:
            out['state'] = GREEN
            out['detail'] = '存在'
        else:
            # ⚠⚠⚥ **目录不在 ≠ 卷不在** ⇒ ⇒ 若它挂在某个【没挂载】的卷上 ⇒ ⇒ 不可判
            out['state'] = UNJUDGEABLE
            out['detail'] = '不存在（⚠ 可能是卷没挂 ⇒ 不可判，⚠ 不是「坏了」）'
        return out

    out['state'] = UNJUDGEABLE
    out['detail'] = '未知依赖类型 %r' % kind
    return out


def audit(registry: dict | None = None, runner=None) -> dict:
    """⚠ 一次只读体检。⚠ 判定全部写在 payload 里（⚠ 默认退出码 0）。"""
    if registry is None:
        registry = load_registry()

    roles = registry.get('roles', [])
    deps = registry.get('dependencies', [])

    # ⚠⚠⚥ **先按 UUID 把挂载着的卷归口**（⚠ 身份优先，⚠ 名字其次）
    mounted_vols = scan_external_volumes(runner=runner)
    by_uuid = {v['uuid']: v for v in mounted_vols}

    role_rows = []
    for role in roles:
        uuid = str(role.get('uuid', '')).upper()
        mount = role.get('mount', '')
        row = {
            'role': role.get('role'),
            'declared_uuid': uuid,
            'declared_mount': mount,
            'purpose': role.get('purpose', ''),
            'state': UNJUDGEABLE,
            'detail': '',
            'measured_uuid': '',
            'measured_mount': '',
        }
        found = by_uuid.get(uuid)
        if found is not None:
            row['measured_uuid'] = found['uuid']
            row['measured_mount'] = found['mount']
            if found['mount'] == mount:
                row['state'] = GREEN
                row['detail'] = 'UUID 与挂载点均一致'
            else:
                row['state'] = RED
                row['detail'] = ('UUID 对但挂载点漂了：实测 %s ≠ 声明 %s'
                                 '（⚠ 改名没改声明，或声明的是另一块盘）'
                                 % (found['mount'] or '?', mount))
            role_rows.append(row)
            continue

        # ⚠⚠⚥ **声明的 UUID 在【挂载着的卷】里找不到** ⇒ ⇒ 两种可能：
        #   ① 盘没挂载（⇒ 不可判）② 挂的是另一块盘（⇒ 真漂移）
        info = diskutil_info(mount, runner=runner)
        if info is None:
            row['state'] = UNJUDGEABLE
            row['detail'] = ('声明的卷读不到（⚠ 可能没挂载 ⇒ 不可判，'
                             '⚠ 不是「坏了」）')
            role_rows.append(row)
            continue
        measured_uuid = str(info.get('VolumeUUID', '')).upper()
        row['measured_uuid'] = measured_uuid
        row['measured_mount'] = str(info.get('MountPoint', '') or '')
        if measured_uuid and measured_uuid != uuid:
            row['state'] = RED
            row['detail'] = ('UUID 不符：实测 %s ≠ 声明 %s（⚠ 挂错盘或盘被换过）'
                             % (measured_uuid, uuid or '?'))
        else:
            row['state'] = UNJUDGEABLE
            row['detail'] = '声明的卷在枚举里找不到（⚠ 不可判）'
        role_rows.append(row)

    dep_rows = []
    for dep in deps:
        row = _dep_state(dep)
        row['role'] = dep.get('role', '')
        row['why'] = dep.get('why', '')
        dep_rows.append(row)

    declared_uuids = {str(r.get('uuid', '')).upper() for r in roles}
    # ⚠⚠⚥ **「实测有、声明没有」也按 UUID 判**（⚠ 按挂载点名判会把「改名」误报成「多一块盘」）
    extra = [v for v in mounted_vols if v['uuid'] not in declared_uuids]

    states = [r['state'] for r in role_rows] + [d['state'] for d in dep_rows]
    if RED in states:
        verdict = 'drift'
    elif UNJUDGEABLE in states:
        verdict = 'unjudgeable'
    else:
        verdict = 'aligned'

    return {
        'verdict': verdict,
        'measured_from': registry.get('_measured_from', ''),
        'machine': registry.get('_machine', ''),
        'roles': role_rows,
        'dependencies': dep_rows,
        'mounted_external': [v['mount'] for v in mounted_vols],
        'mounted_volumes': mounted_vols,
        'undeclared_volumes': extra,
        'counts': {
            'green': states.count(GREEN),
            'red': states.count(RED),
            'yellow': states.count(YELLOW),
            'unjudgeable': states.count(UNJUDGEABLE),
            'info': states.count(INFO),
        },
    }

def render(report: dict) -> str:
    lines = []
    lines.append('=== 外置卷角色与依赖体检（%s · %s）===' % (
        report.get('machine', '?'), report.get('measured_from', '?')))
    lines.append('判定: %s' % report['verdict'])
    lines.append('')
    lines.append('角色面:')
    for row in report['roles']:
        lines.append('  [%s] %-8s %s' % (row['state'], row['role'], row['detail']))
        if row['declared_mount']:
            lines.append('           声明 %s · 实测 %s' % (
                row['declared_mount'], row['measured_mount'] or '（未挂载）'))
    lines.append('')
    lines.append('依赖面:')
    for row in report['dependencies']:
        lines.append('  [%s] %-22s %s' % (row['state'], row['path'], row['detail']))
    if report.get('undeclared_volumes'):
        lines.append('')
        lines.append('⚠ 实测有、声明没有（不判红）: %s' % ', '.join(
            '%s（%s）' % (v['mount'] or '（未挂）', v['uuid'][:8]) 
            for v in report['undeclared_volumes']))
    return '\n'.join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='外置卷角色与依赖的只读体检')
    parser.add_argument('--json', action='store_true', help='机器读')
    parser.add_argument('--strict', action='store_true', help='⚠ 有 red 就退 1')
    parser.add_argument('--registry', default=str(REGISTRY), help='⚠ 角色表路径')
    args = parser.parse_args(argv)

    try:
        registry = load_registry(Path(args.registry))
    except (OSError, ValueError) as exc:
        print('❌ 角色表读不到：%s（⚠ 不许默默用空表 ⇒ 那样会假绿）' % exc, file=sys.stderr)
        return 2

    report = audit(registry)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render(report))
    if args.strict and report['verdict'] == 'drift':
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
