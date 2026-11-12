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
⚠  - ⚠ **声明面** ⇒ ⇒ **fleet-ops `inventory/hosts.toml` 的 `[[volume]]` 段**（⚠ 台账真源）
⚠    ⇒ ⇒ 本仓**只读它的投影** `generated/volumes.json`（⚠ 由 fleet-ops 的
⚠    `tools/inventory_gen.py` 生成）⇒ ⇒ **本仓不许再存第二份角色表**（⚠ 2026-11-10 起
⚠    `config/volumes.json` 已删除 ⇒ ⇒ 那是【第二真源】的温床）。
⚠⚠⚥ **⚠「投影与真源同步」这一面归 fleet-ops 仓自己的 CI**（⚠ `tools/inventory_gen.py --check`
⚠    ⇒ ⇒ 不同步就退 1）⇒ ⇒ **本仓 CI 上没有 fleet-ops 仓** ⇒ ⇒ **这一面在本仓 CI 上【不可判】**
⚠    （⚠ 2026-11-12 核：⚠ 本仓 `.github/workflows/project-check.yml` 里没有这条同步闸
⚠    ⇒ ⇒ 早先那句「CI 保证与真源同步」是**不实陈述**，⚠ 已按实情订正）。
⚠  - ⚠ **实测面** ⇒ ⇒ `diskutil info -plist`（⚠ 本机只读）
⚠  - ⚠ **不许**在本脚本里再写一份角色表

⚠⚠⚥⚠▣ **⚠ 本机口径** —— ⚠ 台账里每条卷都带 `host` ⇒ ⇒ 本体检**只判本机那几条**
⚠  ① 本机 id 读不到（`FLEET_OPS_HOST` / `~/.config/fleet-ops/host`）⇒ ⇒ **不可判**
⚠  ② 台账投影读不到 ⇒ ⇒ **不可判**（⚠ 读不到 ≠ 台账腐）
⚠ ⇒ ⇒ **绝不拿别的机器的登记来判本机**（⚠ 那会把「同名不同物」误判成漂移）。

⚠ **退出码惯例（跟仓内所有体检一致）**：**默认恒返回 0**，判定写在 payload 里
⚠ （`verdict` = `aligned` / `drift` / `unjudgeable`）⇒ ⇒ 需要「红了就退」用 **`--strict`**。

⚠ **用法**：
    python3 scripts/volume_role_audit.py              # 人读
    python3 scripts/volume_role_audit.py --json        # 机器读
    python3 scripts/volume_role_audit.py --strict       # 有 red 就退 1
    python3 scripts/volume_role_audit.py --ledger <路径>  # ⚠ 指定台账投影（测试/别的机用）
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: ⚠ **fleet-ops 仓的候选位置**（⚠ 显式参数 → 环境变量 → 约定路径）
#: ⚠ ⚠ 与 `ports_ledger_reconcile_audit.py` 同口径（⚠ 兄弟目录 ＋ 约定目录）
FLEET_OPS_CANDIDATES = (
    ROOT.parent / 'fleet-ops',
    Path.home() / 'Project' / 'fleet-ops',
)

#: ⚠ **台账投影的相对路径**（⚠ 在 fleet-ops 仓里）
LEDGER_REL = Path('generated') / 'volumes.json'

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


def find_fleet_ops(explicit: str | None = None) -> Path | None:
    """⚠ **找 fleet-ops 仓**（⚠ 读不到 ⇒ ⇒ 返回 None ⇒ ⇒ **不可判**，⚠ 不猜）。

    ⚠⚠⚥ **⚠ 显式指定就是【排他】的** —— ⚠ 给了 `--ledger` / `FLEET_OPS_DIR`
    ⚠ 却没找到 ⇒ ⇒ **不静默回落**（⚠ 回落 = 悄悄读了另一份台账）。
    """
    if explicit:
        path = Path(os.path.expanduser(explicit)).resolve()
        return path if path.is_dir() else None
    env = os.environ.get('FLEET_OPS_DIR')
    if env:
        path = Path(os.path.expanduser(env)).resolve()
        return path if path.is_dir() else None
    for raw in FLEET_OPS_CANDIDATES:
        path = Path(os.path.expanduser(str(raw))).resolve()
        # ⚠⚠⚥ **⚠ 认仓看的是【投影在不在】**（⚠ 不是「目录存在」）
        # ⇒ ⇒ 一个空目录不该被当成 fleet-ops 仓（⚠ 那会让体检读到空表 ⇒ 假绿）
        if (path / LEDGER_REL).is_file():
            return path
    return None


def default_ledger_path() -> Path | None:
    """⚠ **台账投影的默认位置**（⚠ 读不到 ⇒ ⇒ None ⇒ ⇒ **不可判**）。"""
    base = find_fleet_ops()
    if base is None:
        return None
    return base / LEDGER_REL


def local_host_id() -> str | None:
    """⚠ **本机在台账里的 id**（⚠ 读不到 ⇒ ⇒ None ⇒ ⇒ **不可判**，⚠ 不猜）。"""
    env = os.environ.get('FLEET_OPS_HOST')
    if env:
        return env.strip() or None
    cfg = os.environ.get('FLEET_OPS_CONFIG')
    path = Path(os.path.expanduser(cfg)) / 'host' if cfg else Path.home() / '.config' / 'fleet-ops' / 'host'
    try:
        return path.read_text(encoding='utf-8').strip() or None
    except OSError:
        return None


def load_ledger(path: Path | None = None) -> dict:
    """⚠ 读声明面。⚠ 读不到 ⇒ ⇒ **抛**，⚠ 不许默默用空表（⚠ 那会让体检假绿）。"""
    if path is None:
        path = default_ledger_path()
    if path is None:
        raise OSError('找不到 fleet-ops 台账投影（⚠ 不可判）')
    with path.open('rb') as fh:
        doc = json.load(fh)
    if not isinstance(doc, dict) or 'volumes' not in doc:
        raise ValueError('台账投影形状不对（⚠ 缺 volumes）')
    return doc


def _expand(raw: str) -> Path:
    return Path(os.path.expanduser(raw)) if raw.startswith('~') else Path(raw)


def _resolve_expect(value: str, mount: str) -> str:
    """⚠ 把依赖声明里的 `{mount}` 换成【台账声明的】挂载点。

    ⚠⚠⚥ **⚠ 声明面用【台账】的挂载点，不是【此刻】的挂载点** ——
    ⚠ 那是「声明 vs 实物」这一对里的一面（⚠ 实物面另有 `diskutil` 那一路）。
    ⚠ ⇒ ⇒ **卷没挂时，依赖仍可判定「指向声明得对不对」**（⚠ 断链那部分另算不可判）。
    """
    return str(value).replace('{mount}', mount)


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


def _dep_path(dep: dict, mount: str) -> str:
    """⚠ 依赖指向的那个东西在哪（⚠ `rel` ⇒ 相对本卷挂载点；⚠ 否则用声明的 `path`）。"""
    rel = str(dep.get('rel') or '')
    if rel:
        return '%s/%s' % (mount.rstrip('/'), rel.lstrip('/'))
    return str(dep.get('path') or '')


def _dep_state(dep: dict, mount: str = '') -> dict:
    """⚠ 判一条依赖。⚠ 四态：**读不到 ≠ 断了**（⚠ 断链是**可判定**的，因为 `exists()` 说了算）。

    ⚠⚠⚥ **⚠ 卷没挂 ⇒ ⇒ 断链不可判** —— ⚠ 目标消失的常见成因只是「盘没插」
    ⚠ ⇒ ⇒ **不许**折成 red（⚠ 那会把「没插盘」报成「配置坏了」）。
    """
    kind = dep.get('kind')
    raw_path = _dep_path(dep, mount)
    target = _expand(raw_path) if raw_path else None
    out = {'kind': kind, 'path': raw_path, 'state': UNJUDGEABLE, 'detail': ''}
    if target is None:
        out['detail'] = '依赖没给路径'
        return out

    mount_present = bool(mount) and Path(mount).is_dir()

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
        if expect:
            expect = _resolve_expect(str(expect), mount)
            if str(link) != expect:
                out['state'] = RED
                out['detail'] = '指向与声明不符：%s ≠ %s' % (link, expect)
                return out
        if not target.exists():
            if not mount_present:
                out['state'] = UNJUDGEABLE
                out['detail'] = ('目标此刻不存在（⚠ 但 %s 此刻没挂 ⇒ 不可判，'
                                 '⚠ 不是「坏了」）' % mount)
                return out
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
        if expect:
            expect = _resolve_expect(str(expect), mount)
            if expect not in text:
                out['state'] = RED
                out['detail'] = '声明里没有 %s（⚠ 可能仍是旧路径）' % expect
                return out
        out['state'] = GREEN
        out['detail'] = '含 %s' % (expect or '（未声明期望值）')
        return out

    if kind == 'dir':
        try:
            exists = target.is_dir()
        except OSError:
            exists = False
        if exists:
            out['state'] = GREEN
            out['detail'] = '存在'
            return out
        # ⚠⚠⚥ **目录不在 ≠ 卷不在** ⇒ ⇒ 若它挂在某个【没挂载】的卷上 ⇒ ⇒ 不可判
        if not mount_present:
            out['state'] = UNJUDGEABLE
            out['detail'] = ('不存在（⚠ %s 此刻没挂 ⇒ 不可判，⚠ 不是「坏了」）' % mount)
            return out
        out['state'] = RED
        out['detail'] = '不存在（⚠ 卷在挂，但这个目录不在 ⇒ 漂移）'
        return out

    out['state'] = UNJUDGEABLE
    out['detail'] = '未知依赖类型 %r' % kind
    return out


def audit(ledger: dict | None = None, runner=None, host_id: str | None = None) -> dict:
    """⚠ 一次只读体检。⚠ 判定全部写在 payload 里（⚠ 默认退出码 0）。"""
    if ledger is None:
        ledger = load_ledger()

    volumes = ledger.get('volumes', []) or []
    hid = host_id if host_id is not None else local_host_id()
    scope = [v for v in volumes if v.get('host') == hid] if hid else []

    # ⚠⚠⚥ **先按 UUID 把挂载着的卷归口**（⚠ 身份优先，⚠ 名字其次）
    mounted_vols = scan_external_volumes(runner=runner)
    by_uuid = {v['uuid']: v for v in mounted_vols}

    role_rows = []
    dep_rows = []
    for vol in scope:
        uuid = str(vol.get('uuid', '')).upper()
        mount = vol.get('mount', '')
        row = {
            'volume_id': vol.get('id'),
            'host': vol.get('host'),
            'role': vol.get('role'),
            'declared_uuid': uuid,
            'declared_mount': mount,
            'purpose': vol.get('purpose', ''),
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
        else:
            # ⚠⚠⚥ **声明的 UUID 在【挂载着的卷】里找不到** ⇒ ⇒ 两种可能：
            #   ① 盘没挂载（⇒ 不可判）② 挂的是另一块盘（⇒ 真漂移）
            info = diskutil_info(mount, runner=runner) if mount else None
            if info is None:
                row['state'] = UNJUDGEABLE
                row['detail'] = ('声明的卷读不到（⚠ 可能没挂载 ⇒ 不可判，'
                                 '⚠ 不是「坏了」）')
            else:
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

        for dep in vol.get('deps') or []:
            dep_row = _dep_state(dep, mount)
            dep_row['role'] = vol.get('role')
            dep_row['volume_id'] = vol.get('id')
            dep_row['why'] = dep.get('why', '')
            dep_rows.append(dep_row)

    declared_uuids = {str(v.get('uuid', '')).upper() for v in volumes if v.get('uuid')}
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
        'measured_from': ledger.get('generated_from', ''),
        'machine': hid or '',
        'scope': 'host=%s' % (hid or '?'),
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
    parser.add_argument('--ledger', default=None,
                        help='⚠ 台账投影路径（⚠ 默认读 fleet-ops 的 generated/volumes.json）')
    parser.add_argument('--fleet-ops-dir', default=None,
                        help='⚠ fleet-ops 仓的位置（⚠ 默认按约定路径找）')
    parser.add_argument('--host-id', default=None,
                        help='⚠ 本机 id（⚠ 默认读 FLEET_OPS_HOST / ~/.config/fleet-ops/host）')
    args = parser.parse_args(argv)

    ledger_path = Path(args.ledger).expanduser() if args.ledger else None
    if ledger_path is None and args.fleet_ops_dir:
        base = find_fleet_ops(args.fleet_ops_dir)
        ledger_path = (base / LEDGER_REL) if base else None

    try:
        ledger = load_ledger(ledger_path)
    except (OSError, ValueError) as exc:
        print('❌ 台账投影读不到：%s（⚠ 不可判 ⇒ 不许默默用空表 ⇒ 那样会假绿）' % exc,
              file=sys.stderr)
        return 2

    report = audit(ledger, host_id=args.host_id)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render(report))
    if args.strict and report['verdict'] == 'drift':
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
