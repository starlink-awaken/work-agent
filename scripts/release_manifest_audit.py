#!/usr/bin/env python3
"""**发布清单 ⇄ 部署态快照 的接缝审计** —— 只读（§5.123）。

⚠⚠⚥⚠▣ **这一波问的是「被判过的那份发布，和实际发布出去的那棵树，对得上吗」** ——

⚠ **§5.119 让「发布清单」受管了**（⚠ 清单从 `ops/studio/build-release.py` 的
⚠ `RELEASE_FILES` 直接读 ⇒ ⇒ **那是仓内那套「发布要被判过」的保证**）
⚠ **⇒ ⇒ 而 §5.122 查的是【仓外那棵正在被 launchd 跑的树】**
⚠ **⇒ ⇒ ⚠ 而这两者之间【没有任何一道接缝】**

⚠⚠⚥⚠▣ **⚠ 实测（2026-10-27 · mini）** ——
⚠ **① 正在被 launchd 执行的入口 `ops/studio/pull-backups.sh` 不在 `RELEASE_FILES` 里**
⚠ **⇒ ⇒ 「被判过的那份发布」【不覆盖实际在跑的东西】**
⚠ **② 那份快照【根本不是这个清单产出的】**（⚠ `build-release.py` 在它那笔 commit 上不存在）
⚠ **③ 被判过的清单【不在快照旁边】**（⚠ 清单落在 `release-staging/`，⚠ 而那目录压根不存在）
⚠ **⇒ ⇒ 从快照目录里【读不出任何「它被判过什么」的证据】**

⚠⚠⚥⚠▣ **⚠ 但危害要单独说（推广规则第三百零二版）** ——
⚠ **现在没有任何东西被破坏**（⚠ 那个入口跑的是 rsync 备份，⚠ 退出码 0）
⚠ **⇒ ⇒ ⚠ 风险是【下一次重建发布】时【清单与实际不是一个东西】**
⚠ **⇒ ⇒ 而 #65（要不要重建那份旧快照）正要动那一层**

⚠⚠⚥⚠▣ **⚠ 所以这一波要产出的是【看得见】，不是【改】** ——
⚠ **① 清单与快照的文件集对账**（⚠ 三个桶：两边都有 / 只在清单 / 只在快照）
⚠ **② 正在被 launchd 执行的入口，在不在清单里**（⚠ **最尖锐的一条**）
⚠ **③ 那份快照是不是这份清单产出的**（⚠ 清单在它那笔 commit 上存在吗）
⚠ **④ 出处证明在不在快照旁边**（⚠ 事后能不能自证）

**只读**：只读本仓的 git 历史 ＋ 仓外的快照目录 ＋ 可注入的 launchd 目录。
**不写任何文件、不重建发布、不改清单、不改 launchd、不执行快照里的任何脚本。**

⚠⚠⚥⚠▣ **⚠ 只产读数、不判红**（⚠ 推广规则第〇条）⇒ ⇒ **本脚本永远 exit 0**
⚠ **⇒ ⇒ CI 上的真闸是合同测试 `tests/test_release_manifest_audit.py`**

用法：
    python3 scripts/release_manifest_audit.py
    python3 scripts/release_manifest_audit.py --json
    python3 scripts/release_manifest_audit.py --releases-root /tmp/fake-releases
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / 'tests'))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源（⚠ 不许用 subprocess.run）

# ⚠⚠⚥⚠▣ **⚠ 复用 §5.122 的发现逻辑**（⚠ **不复制第二份**）——
# ⚠ **⇒ ⇒ 快照怎么发现、launchd 指向谁、入口怎么解析，⚠ 全部是同一份**
import deploy_tree_audit as _dta  # noqa: E402

# ⚠⚠⚥⚠▣ **⚠ 发布清单的【唯一真源读法】**（⚠ §5.119 立的规矩）——
# ⚠ **⇒ ⇒ 清单不许在本仓复制一份**（⚠ 那份清单会腐）
from test_bounded_subprocess_contract import _release_manifest_files  # noqa: E402

#: ⚠ **仓外快照根的默认位置**（⚠ 可注入 ⇒ ⇒ 夹具可测）
DEFAULT_RELEASES_ROOT = '~/.local/share/work-agent/releases'

#: ⚠ **launchd 注册目录**（⚠ 可注入 ⇒ ⇒ 夹具可测）
DEFAULT_LAUNCHAGENTS = '~/Library/LaunchAgents'

#: ⚠ **发布器在仓内的位置**（⚠ 用来问「它那笔 commit 上有没有这个发布器」）
BUILDER_REL = 'ops/studio/build-release.py'


def manifest_files():
    """⇒ 发布清单（⚠ **唯一真源** —— ⚠ `build-release.py` 的 `RELEASE_FILES`）。

    ⚠⚠⚥⚠▣ **⚠ 本仓不许出现任何清单路径的字面量**（⚠ 那份清单会腐）
    ⇒ ⇒ **⇒ 这里是【读】出来的，⚠ 不是【写】出来的**
    """
    return tuple(_release_manifest_files())


def snapshot_files(snapshot_dir):
    """⇒ 快照里实际有的文件（⚠ 相对快照根 · ⚠ 不含 `__pycache__`）。"""
    base = Path(snapshot_dir)
    out = []
    for path in sorted(base.rglob('*')):
        if path.is_dir() or '__pycache__' in path.parts:
            continue
        out.append(path.relative_to(base).as_posix())
    return out


def classify(snapshot_rel_files, manifest):
    """⇒ 清单与快照的文件集对账（⚠ **三个桶**，⚠ 不是一个差集）。

    ⚠⚠⚥ **⚠ 为什么分三个桶** ——
    ⚠ **⚠ 「差集」只有一个方向，⚠ 而这里有两个方向的问题**：
      ⚠ `manifest_only` ⇒ ⇒ **按清单发布会多出这些**（⚠ 快照里没有）
      ⚠ `snapshot_only` ⇒ ⇒ **清单不覆盖这些**（⚠ 而它们在快照里，⚠ 也许正被跑）
    ⇒ ⇒ ⚠ **合成一个「差集」会把两个问题混成一个**
    """
    snap = set(snapshot_rel_files)
    man = set(manifest)
    return {
        'in_both': sorted(snap & man),
        'manifest_only': sorted(man - snap),
        'snapshot_only': sorted(snap - man),
    }


def scheduled_entries(releases_root, launchagents_dir):
    """⇒ 正在被 launchd 执行的入口（⚠ 相对【快照根】的路径）。

    ⚠⚠⚥⚠▣ **⚠ 为什么要相对路径** ——
    ⚠ **⚠ 清单里的路径是【相对源码根】的，⚠ 而入口在【相对快照根】**
    ⚠ **⇒ ⇒ 发布器产出的快照里两者同构 ⇒ ⇒ 可以直接比**
    ⚠ **⇒ ⇒ ⚠ 而【不是发布器产出的】那份，⚠ 这一点本身就要单独判（⚠ 见 `audit()`）**
    """
    out = []
    jobs = _dta.launchd_pointing_at(releases_root, launchagents_dir)
    snapshots = {s['name']: s['path']
                 for s in _dta.discover_snapshots(releases_root)}
    for job in jobs:
        snapshot_name = job.get('snapshot')
        if not snapshot_name or snapshot_name not in snapshots:
            continue
        snap_root = Path(snapshots[snapshot_name])
        for arg in job.get('entry_args', []):
            try:
                rel = Path(arg).resolve().relative_to(snap_root.resolve())
            except (ValueError, OSError):
                continue
            out.append({
                'job': job['job'],
                'snapshot': snapshot_name,
                'entry': rel.as_posix(),
                'absolute': str(arg),
                'reference_kind': job.get('reference_kind'),
            })
    return out


def builder_existed_at(repo, commit):
    """⇒ 那笔 commit 上【有没有】这个发布器（⚠ `None` ＝ 不可判）。

    ⚠⚠⚥⚠▣ **⚠ 为什么要问这个** ——
    ⚠ **⚠ 快照目录名就是 commit ⇒ ⇒ 「它是不是这份清单产出的」可以问 git**
    ⚠ **⇒ ⇒ ⚠ 而「发布器在那笔 commit 上还不存在」⇒ ⇒ 【它不可能是它产出的】**
    """
    if not commit:
        return None
    out = _br.run_compat(['git', '-C', str(repo), 'cat-file', '-e',
                           '%s:%s' % (commit, BUILDER_REL)],
                          capture_output=True, text=True, check=False, timeout=30)
    return out.returncode == 0


def provenance_evidence(releases_root, snapshot_name):
    """⇒ 出处证明在不在快照旁边（⚠ **读得到 / 读不到**）。

    ⚠⚠⚥⚠▣ **⚠ 为什么这一条重要** ——
    ⚠ **⚠ 发布器把清单（路径 ⇒ sha256）写在 `release-staging/<id>/`，⚠ 不写进 release 目录**
    ⚠ **⇒ ⇒ ⚠ 「从快照目录里读不出它被判过什么」⇒ ⇒ 【事后无法自证】**
    """
    out = {'manifest_files_in_snapshot': [], 'staging_root_present': None,
           'staged_manifest_present': None, 'staging_manifest_path': None}
    base = Path(releases_root).expanduser()
    if not base.is_dir():
        return out
    snap = base / snapshot_name
    if snap.is_dir():
        for path in sorted(snap.rglob('*manifest*')):
            if path.is_file():
                out['manifest_files_in_snapshot'].append(
                    path.relative_to(snap).as_posix())
    staging = base.parent / 'release-staging' / snapshot_name
    out['staging_root_present'] = staging.is_dir()
    if staging.is_dir():
        found = sorted(p.name for p in staging.glob('*manifest*.json'))
        out['staged_manifest_present'] = bool(found)
        out['staging_manifest_path'] = str(staging / found[0]) if found else None
    return out


def audit(root=ROOT, releases_root=None, launchagents_dir=None, manifest=None):
    """⇒ 审计读数（⚠ **纯只读**；⚠ 路径都可注入 ⇒ 可测）。"""
    root = Path(root)
    releases_root = releases_root or DEFAULT_RELEASES_ROOT
    launchagents_dir = launchagents_dir or DEFAULT_LAUNCHAGENTS
    releases_present = Path(releases_root).expanduser().is_dir()
    launchagents_present = Path(launchagents_dir).expanduser().is_dir()

    man = tuple(manifest) if manifest is not None else manifest_files()
    entries = scheduled_entries(releases_root, launchagents_dir)

    snapshots = []
    for found in _dta.discover_snapshots(releases_root):
        name = found['name']
        commit = name if _dta._SHA_NAME_RE.match(name) else None
        files = snapshot_files(found['path'])
        buckets = classify(files, man)
        snap_entries = [e for e in entries if e['snapshot'] == name]
        missing_from_manifest = sorted(
            e['entry'] for e in snap_entries if e['entry'] not in set(man))
        builder_there = builder_existed_at(root, commit)
        evidence = provenance_evidence(releases_root, name)
        # ⚠⚠⚥⚠▣ **⚠ 三个事实【分开报】，⚠ 不合成一个结论**（⚠ 一个数好几个口径 ⇒ 它不是数）
        produced_by_manifest = None
        if builder_there is not None and commit:
            produced_by_manifest = bool(
                builder_there and not buckets['manifest_only']
                and not buckets['snapshot_only'])
        snapshots.append({
            'name': name,
            'path': str(found['path']),
            'commit': commit,
            'files_total': len(files),
            'files': files,
            'in_both': buckets['in_both'],
            'manifest_only': buckets['manifest_only'],
            'snapshot_only': buckets['snapshot_only'],
            'file_set_equals_manifest': (
                not buckets['manifest_only'] and not buckets['snapshot_only']),
            'scheduled_entries': snap_entries,
            'scheduled_entries_missing_from_manifest': missing_from_manifest,
            'builder_existed_at_commit': builder_there,
            'produced_by_current_manifest': produced_by_manifest,
            'manifest_files_in_snapshot': evidence['manifest_files_in_snapshot'],
            'staging_root_present': evidence['staging_root_present'],
            'staged_manifest_present': evidence['staged_manifest_present'],
            'staging_manifest_path': evidence['staging_manifest_path'],
            'self_provable': bool(evidence['manifest_files_in_snapshot']
                                  or evidence['staged_manifest_present']),
        })

    live = [s for s in snapshots if s['scheduled_entries']]
    summary = {
        'releases_root': str(Path(releases_root).expanduser()),
        'releases_present': releases_present,
        'launchagents_present': launchagents_present,
        'manifest_source': BUILDER_REL,
        'manifest_size': len(man),
        'snapshots': len(snapshots),
        'live_snapshots': len(live),
        'scheduled_entries_total': len(entries),
        'scheduled_entries_missing_from_manifest': sorted(
            e['entry'] for e in entries if e['entry'] not in set(man)),
        'manifest_covers_scheduled_entries': (
            not any(e['entry'] not in set(man) for e in entries)
            if entries else None),
        'snapshots_with_uncovered_files': sorted(
            s['name'] for s in snapshots if s['snapshot_only']),
        'snapshots_with_missing_files': sorted(
            s['name'] for s in snapshots if s['manifest_only']),
        'snapshots_produced_by_current_manifest': sorted(
            s['name'] for s in snapshots if s['produced_by_current_manifest']),
        'snapshots_self_provable': sorted(
            s['name'] for s in snapshots if s['self_provable']),
    }
    return {
        'provenance': provenance(),
        'audit': 'release_manifest_audit',
        'root': str(root),
        'manifest': list(man),
        'snapshots': snapshots,
        'scheduled_entries': entries,
        'summary': summary,
    }


def render(data):
    lines = []
    s = data['summary']
    prov = data['provenance']
    lines.append('发布清单 ⇄ 部署态快照 接缝审计（§5.123）')
    lines.append('  测量时刻 %s ｜ 机器 %s' % (prov['measured_from'],
                                             prov['machine_node']))
    lines.append('  清单来源：%s（%d 个文件）' % (s['manifest_source'],
                                               s['manifest_size']))
    lines.append('  快照根：%s（%s）' % (
        s['releases_root'], '在' if s['releases_present'] else '⚠ 不存在 ⇒ 不可判'))
    lines.append('')
    if not data['snapshots']:
        lines.append('⚠ 没有快照可审（⚠ 不可判 —— ⚠ 不是「零处」）')
        return '\n'.join(lines)

    lines.append('【正在被 launchd 执行的入口】%d 个' % s['scheduled_entries_total'])
    for entry in data['scheduled_entries']:
        covered = entry['entry'] in set(data['manifest'])
        lines.append('  ── %s ｜ %s' % (entry['job'], entry['entry']))
        lines.append('     ⚠ 在发布清单里吗：%s' % (
            '✅ 是' if covered else '⚠ **不是** ⇒ ⇒ 「被判过的那份」不覆盖它'))
    lines.append('')
    lines.append('【快照】%d 个 ｜ 其中有活入口的 %d 个' % (
        s['snapshots'], s['live_snapshots']))
    for snap in data['snapshots']:
        lines.append('  ── %s' % snap['name'])
        lines.append('     文件 %d 个 ｜ 与清单一致：%s' % (
            snap['files_total'],
            '✅ 是' if snap['file_set_equals_manifest']
            else '⚠ 否（清单多 %d / 清单少 %d）' % (len(snap['manifest_only']),
                                                 len(snap['snapshot_only']))))
        if snap['manifest_only']:
            lines.append('     ⚠ 清单里有、快照里没有（按清单重建会多出来）：')
            for rel in snap['manifest_only']:
                lines.append('        ⚠ %s' % rel)
        if snap['snapshot_only']:
            lines.append('     ⚠ 快照里有、清单里没有（清单不覆盖实际在跑的东西）：')
            for rel in snap['snapshot_only']:
                lines.append('        · %s' % rel)
        lines.append('     ⚠ 那个发布器在它那笔 commit 上存在吗：%s' % (
            {True: '✅ 存在', False: '❌ 不存在 ⇒ ⇒ 它不可能是这份清单产出的',
             None: '⚠ 不可判'}[snap['builder_existed_at_commit']]))
        lines.append('     ⚠ 出处证明（清单）在快照旁边吗：%s' % (
            '✅ 有' if snap['self_provable']
            else '⚠ **没有** ⇒ ⇒ 从快照目录里读不出「它被判过什么」'))
        if snap['scheduled_entries_missing_from_manifest']:
            lines.append('     ⚠⚠ 正在被跑的入口不在清单里：%s' % (
                ', '.join(snap['scheduled_entries_missing_from_manifest'])))
    lines.append('')
    lines.append('【结论】')
    lines.append('  ⚠ 清单覆盖正在被执行的入口吗：%s' % (
        {True: '✅ 覆盖', False: '⚠ **不覆盖**（%d 个入口在清单外）'
         % s['scheduled_entries_total'],
         None: '⚠ 不可判（⚠ 没有活入口）'}[
            s['manifest_covers_scheduled_entries']]))
    lines.append('  ⚠ 有多少快照能被证明「就是这份清单产出的」：%d / %d' % (
        len(s['snapshots_produced_by_current_manifest']), s['snapshots']))
    lines.append('  ⚠ 有多少快照【自带出处证明】（旁边就有清单）：%d / %d' % (
        len(s['snapshots_self_provable']), s['snapshots']))
    lines.append('  ⇒ ⇒ ⚠ **仓里那套「发布要被判过」的保证，'
                 '和实际发布出去的那棵树之间，没有任何一道接缝**')
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='发布清单 ⇄ 部署态快照 接缝审计（只读，§5.123）')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    parser.add_argument('--root', default=str(ROOT), help='仓根（可注入）')
    parser.add_argument('--releases-root', default=None,
                        help='仓外快照根（可注入）')
    parser.add_argument('--launchagents-dir', default=None,
                        help='launchd 注册目录（可注入）')
    args = parser.parse_args(argv)

    data = audit(root=args.root, releases_root=args.releases_root,
                 launchagents_dir=args.launchagents_dir)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
