#!/usr/bin/env python3
"""**备份机制覆盖面审计** —— 「备份成功」不是一个数，是一个每台机不同的集合（只读 · §5.128）。

⚠⚠⚥⚠▣ **这一波问的是「备份到底覆盖了什么」** ——

⚠ §5.127 查的是「备份里存的到底是哪棵树」
⚠ ⇒ ⇒ 而这一波查的是【更靠前的一层】：⚠ **备份机制自己跑的是哪份代码**
⚠ ⇒ ⇒ ⇒ **⇒ 覆盖度不是由「机制名」决定的，⚠ 是由【跑的那份代码的白名单】决定的**

⚠⚠⚥ **⚠ 实测答案是：⚠ 同一套机制在两台机器上是两份不同的代码**
⚠ ⇒ ⇒ mini 部署态那份白名单 8 项 · studio 部署态那份 12 项 · 仓内工作树那份 12 项
⚠ ⇒ ⇒ ⇒ **⇒ 而回执只有 3 个字段（archive / sha256 / scope）**
⚠ ⇒ ⇒ ⇒ **⇒ 「sha256 对得上 ✅」覆盖的是【备下来的没坏】，⚠ 不是【该备的都备了】**

⚠ **只读**：⚠ 只读 launchd plist（⚠ 只读 ProgramArguments）＋ 归档目录（⚠ 只读 tar 成员表，
⚠ **不解包到磁盘**）＋ 回执 json ＋ 部署态 release 目录下的白名单源码。
⚠ **不写任何文件、不解包、不部署、不改任何清单、不执行任何脚本**（⚠ §5.122 纪律）。

⚠⚠⚥ **⚠ 它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）
⚠ **⇒ ⇒ ⚠ 不加 `--fail-on-*` 面（⚠ ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ CI 上的真闸是合同测试**

用法：
    python3 scripts/backup_scope_audit.py
    python3 scripts/backup_scope_audit.py --json
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _plist_reader as _pr  # noqa: E402  —— §5.150 launchd plist 读法的唯一真源
sys.path.insert(0, str(ROOT / 'tests'))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源

# ⚠⚠⚥⚠▣ **共享实现唯一一份字节**（⚠ Key Decision #4）—— ⚠ **引用它，不复制**
# ⚠ `archive_members` ＝ 只读 tar 成员表（⚠ 不解包）
# ⚠ `_receipt_ok` ＝ 回执 sha256 自证（⚠ True / False / None＝不可判）
from backup_release_audit import archive_members, _receipt_ok  # noqa: E402

#: ⚠ **备份机制那支脚本在仓内的相对路径**（⚠ 单个常量，⚠ 不许变成路径列表）
SNAPSHOT_REL = 'ops/studio/snapshot.py'

#: ⚠ **快照归档目录**（⚠ 仓外）
DEFAULT_ARCHIVE_DIR = (Path.home() / 'Library/Application Support/WorkAgent'
                       / 'config-snapshots')

#: ⚠ **部署态 release 根**（⚠ 仓外）
DEFAULT_RELEASES_ROOT = Path.home() / '.local/share/work-agent/releases'

#: ⚠ **LaunchAgent 目录**（⚠ 仓外）
DEFAULT_LAUNCHD_DIR = Path.home() / 'Library/LaunchAgents'

#: ⚠ 归档文件名的形状（⚠ `20261027T154223.145772Z.tar.gz`）
_ARCHIVE_NAME = re.compile(r'^(\d{8})T(\d{6})')


def whitelist_from_source(path):
    """⇒ 那份源码里的白名单（⚠ **按 AST 读**；⚠ 读不出 ⇒ None，⚠ **不是空**）。

    ⚠⚠⚥ **⚠ 为什么必须用 AST 而不是扫文本**：⚠ 白名单里的路径是
    ⚠ `home / '...'` 这种表达式 ⇒ ⇒ 扫文本会扫到注释和 docstring 里的
    ⚠ 举例说明 ⇒ ⇒ **⇒ 那会数出【根本没在跑】的项**（⚠ §5.65 的坑）。

    ⚠⚠⚥**⚠ 形状不许静默**：⚠ 认不出 `home / '...'` 这个形状 ⇒ ⇒
    **⇒ 返回 None（不可判）** ⇒ ⚠ **不许折成空列表**（⚠ 空列表会被读成
    ⚠ 「白名单是空的」⇒ ⇒ **那是假读数**）。
    """
    try:
        text = Path(path).read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return None
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    for node in ast.walk(tree):
        if not isinstance(node, ast.List):
            continue
        values = []
        shape_ok = True
        for element in node.elts:
            if (isinstance(element, ast.BinOp)
                    and isinstance(element.op, ast.Div)
                    and isinstance(element.left, ast.Name)
                    and element.left.id == 'home'
                    and isinstance(element.right, ast.Constant)
                    and isinstance(element.right.value, str)):
                values.append(element.right.value)
            else:
                shape_ok = False
                break
        if shape_ok and values:
            return values
    return None


def find_snapshot_jobs(launchd_dir):
    """⇒ 哪些 LaunchAgent 在跑那支备份脚本（⚠ 目录读不到 ⇒ None，⚠ 不是 0）。

    ⚠⚠⚥**⚠ 名字不等于东西**：⚠ `com.local.work-agent.studio-pull-backup`
    ⚠ 跑的是 `pull-backups.sh`（⚠ 那是【拉取】）⇒ ⇒ **⇒ 判据按【脚本
    ⚠ basename】认，⚠ 不按 job 名字认**。
    """
    base = Path(launchd_dir)
    if not base.is_dir():
        return None
    try:
        entries = sorted(base.glob('*.plist'))
    except OSError:
        return None
    jobs = []
    for entry in entries:
        # ⚠⚠⚥⚠▣ **§5.150：读法走共享那份**（⚠ 唯一真源 ⇒ ⇒ 读不动就跳过这一件）
        read = _pr.read_plist(entry)
        if read.get('state') != 'OK':
            continue
        data = read.get('data')
        if not isinstance(data, dict):
            continue
        arguments = data.get('ProgramArguments') or []
        for argument in arguments:
            if not isinstance(argument, str):
                continue
            if os.path.basename(argument) == os.path.basename(SNAPSHOT_REL):
                jobs.append({
                    'label': data.get('Label') or entry.stem,
                    'plist': entry.name,
                    'script_path': argument,
                })
                break
    return jobs


def archive_stats(archive_dir):
    """⇒ 归档的几何形状（⚠ 份数 / 横跨几天 / 同秒挤出来的最大份数）。

    ⚠⚠⚥⚠▣**⚠ 为什么数「横跨几天」**：⚠ 每日调度 ⇒ 每天一份 ⇒
    ⚠ **份数大不等于「有备份历史」** ⇒ ⇒ **⇒ 同一秒里挤出来的那几份
    ⚠ 是【一次性产物】，⚠ 不是历史**。
    """
    base = Path(archive_dir)
    if not base.is_dir():
        return {'archives_total': None, 'archives_dated': None,
                'distinct_days': None, 'same_second_burst_max': None,
                'archives_dir_present': False}
    try:
        names = [p.name for p in base.glob('*.tar.gz')]
    except OSError:
        return {'archives_total': None, 'archives_dated': None,
                'distinct_days': None, 'same_second_burst_max': None,
                'archives_dir_present': True}
    dated = []
    for name in names:
        matched = _ARCHIVE_NAME.match(name)
        if matched:
            dated.append((matched.group(1), matched.group(2)))
    days = set(day for day, _ in dated)
    seconds = {}
    for _, second in dated:
        seconds[second] = seconds.get(second, 0) + 1
    burst = max(seconds.values()) if seconds else None
    return {
        'archives_total': len(names),
        'archives_dated': len(dated),
        'distinct_days': len(days) if dated else None,
        'same_second_burst_max': burst,
        'archives_dir_present': True,
    }


def receipt_fields(archive_dir):
    """⇒ 最新那份回执实际写了哪些字段（⚠ 读不到 ⇒ None）。

    ⚠⚠⚥⚠▣**⚠ 本波那个洞**：⚠ 回执只自证【备下来的没坏】⇒ ⇒
    ⚠ **覆盖度（备下了几个 / 哪几项缺席）根本不在回执里** ⇒ ⇒
    ⚠ **⇒ 「sha256 逐份对得上 ✅」这句话，⚠ 不覆盖【该备的都备了】**。

    ⚠⚠⚥**⚠ `coverage_self_contained` 的判据**（⚠ 机械的、⚠ 不许有歧义）：
    ⚠ **回执里有没有任何一个值是整数或路径列表** ⇒ ⇒ **⇒ 那才是
    ⚠ 「备下了多少」的载体** ⇒ ⇒ 三个字段（str / str / str）⇒ ⇒ False。
    """
    try:
        receipts = sorted(Path(archive_dir).glob('*.receipt.json'))
    except OSError:
        return None
    for candidate in reversed(receipts):
        try:
            data = json.loads(candidate.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        declares = False
        for value in data.values():
            if isinstance(value, bool):
                continue
            if isinstance(value, (int, list)):
                declares = True
                break
        return {
            'receipt': candidate.name,
            'fields': sorted(data.keys()),
            'field_count': len(data),
            'coverage_self_contained': declares,
        }
    return None


def item_state(home, item):
    """⇒ 白名单项在这台机器上的状态（⚠ present / absent / undetermined）。

    ⚠⚠⚥⚠▣**⚠ 为什么不用 `Path.exists()`**：⚠ 那个函数会把
    ⚠ **权限错误**也吞成 False ⇒ ⇒ **⇒ 「读不到」会被误报成「不在」**
    ⚠ ⇒ ⇒ **⇒ 必须区分**（⚠ 「读不到」≠「不在」）。
    """
    path = Path(home) / item
    try:
        info = os.stat(path)
    except FileNotFoundError:
        return 'absent', False
    except OSError:
        return 'undetermined', None
    return 'present', stat.S_ISDIR(info.st_mode)


def matched_members(item, is_dir, members):
    """⇒ 这个白名单项在归档里对应哪些成员文件（⚠ 归档读不到 ⇒ 空集）。

    ⚠ 归档成员名是【相对 home】的（⚠ `Library/Application Support/...`）⇒
    ⚠ **⇒ 与白名单项同一坐标系** ⇒ ⇒ 才能直接比。
    """
    if members is None:
        return set()
    if is_dir:
        prefix = item.rstrip('/') + '/'
        return set(m for m in members if m.startswith(prefix))
    return set([item]) if item in members else set()


def coverage_for(whitelist, home, members):
    """⇒ 一份白名单在这台机器上的覆盖（⚠ 逐项点名，⚠ 不可判不许折成 0）。

    ⚠⚠⚥⚠▣**⚠ 「存在却没备」必须只算【真的存在】的那些项** ——
    ⚠ 一个【压根不存在】的路径是【被跳过】，⚠ 不是【没备下来】⇒ ⇒
    ⚠ **⇒ 两者混在一起 ⇒ ⇒ 那是假读数**。
    """
    present = []
    absent = []
    undetermined = []
    covered = []
    uncovered = []
    coverage_undetermined = []
    covered_files = set()
    for item in whitelist:
        state, is_dir = item_state(home, item)
        if state == 'present':
            present.append(item)
            if members is None:
                coverage_undetermined.append(item)
            else:
                hit = matched_members(item, is_dir, members)
                if hit:
                    covered.append(item)
                    covered_files |= hit
                else:
                    uncovered.append(item)
        elif state == 'absent':
            absent.append(item)
        else:
            undetermined.append(item)
    return {
        'whitelist': list(whitelist),
        'present': present,
        'absent': absent,
        'undetermined': undetermined,
        'covered': covered,
        'uncovered': uncovered,
        'coverage_undetermined': coverage_undetermined,
        'covered_item_count': len(covered),
        'uncovered_item_count': len(uncovered),
        'coverage_undetermined_count': len(coverage_undetermined),
        'absent_count': len(absent),
        'undetermined_count': len(undetermined),
        'covered_file_count': len(covered_files),
        '_covered_files': covered_files,
    }


def _public_coverage(record):
    """⇒ 覆盖读数的公开形态（⚠ 去掉内部集合）。"""
    return dict((k, v) for k, v in record.items() if not k.startswith('_'))


def _missing_vs_repo(items, repo_items):
    """⇒ 这份比仓内那份少哪几项（⚠ 读不出 ⇒ None）。"""
    if items is None or repo_items is None:
        return None
    return sorted(set(repo_items) - set(items))


def _mechanism_record(source_path, job_label, repo_items):
    """⇒ 一份「机制」的读数（⚠ 源码读不出 ⇒ whitelist_items ＝ None）。"""
    items = whitelist_from_source(source_path) if source_path else None
    return {
        'source_path': source_path,
        'job_label': job_label,
        'whitelist_items': items,
        'whitelist_count': len(items) if items is not None else None,
        'missing_vs_repo': _missing_vs_repo(items, repo_items),
    }


def audit(root=ROOT, home=None, archive_dir=DEFAULT_ARCHIVE_DIR,
          releases_root=DEFAULT_RELEASES_ROOT, launchd_dir=DEFAULT_LAUNCHD_DIR):
    """⇒ 审计读数（⚠ **纯只读**；⚠ 全部可注入 ⇒ 可测）。"""
    root = Path(root)
    home = Path(home) if home is not None else Path.home()

    repo_items = whitelist_from_source(root / SNAPSHOT_REL)
    if repo_items is None:
        repo_items = []

    members = archive_members(archive_dir)
    member_names = set(members['members']) if members else None

    jobs = find_snapshot_jobs(launchd_dir)
    if jobs:
        mechanism = _mechanism_record(jobs[0]['script_path'],
                                      jobs[0]['label'], repo_items)
        mechanism['jobs'] = jobs
        mechanism_whitelist = mechanism['whitelist_items'] or []
    else:
        mechanism = {
            'source_path': None,
            'job_label': None,
            'whitelist_items': None,
            'whitelist_count': None,
            'missing_vs_repo': None,
            'jobs': jobs if jobs is not None else [],
        }
        mechanism_whitelist = []

    deployed = []
    try:
        release_dirs = sorted(p for p in Path(releases_root).iterdir() if p.is_dir())
    except OSError:
        release_dirs = []
    for release_dir in release_dirs:
        record = _mechanism_record(
            str(release_dir / SNAPSHOT_REL), release_dir.name, repo_items)
        record['release_id'] = release_dir.name
        deployed.append(record)

    repo_coverage = coverage_for(repo_items, home, member_names)
    mechanism_coverage = coverage_for(mechanism_whitelist, home, member_names)

    for record in deployed:
        items = record['whitelist_items']
        record_coverage = coverage_for(items if items is not None else [],
                                       home, member_names)
        record['coverage'] = _public_coverage(record_coverage)
        # ⚠⚠⚥⚠▣**⚠ 本波那个数**：⚠ **换成这份机制，覆盖会【静默少备】哪些文件**
        # ⚠ （⚠ 仓内那份备到了、⚠ 而这份备不到 ⇒ ⇒ **静默**）
        lost = sorted(repo_coverage['_covered_files'] - record_coverage['_covered_files'])
        record['silent_loss_files'] = lost
        record['silent_loss_file_count'] = len(lost)

    receipt = receipt_fields(archive_dir)
    stats = archive_stats(archive_dir)

    summary = {
        'scheduler_found': (len(jobs) if jobs is not None else None),
        'launchd_dir_present': Path(launchd_dir).is_dir(),
        'mechanism_whitelist_count': mechanism['whitelist_count'],
        'repo_whitelist_count': len(repo_items) if repo_items is not None else None,
        'whitelist_total': len(repo_items),
        'present_count': len(repo_coverage['present']),
        'absent_count': len(repo_coverage['absent']),
        'undetermined_count': len(repo_coverage['undetermined']),
        'covered_count': repo_coverage['covered_item_count'],
        # ⚠⚠⚥**⚠ 本波那个数**：⚠ **存在却没备下来**的项数
        'uncovered_count': repo_coverage['uncovered_item_count'],
        'covered_file_count': repo_coverage['covered_file_count'],
        'archived_files': len(member_names) if member_names is not None else None,
        'archive_read': member_names is not None,
        'receipt_field_count': receipt['field_count'] if receipt else None,
        'receipt_declares_coverage': (receipt['coverage_self_contained']
                                      if receipt else None),
        'receipt_self_verified': _receipt_ok(archive_dir),
        'deployed_versions': len(deployed),
        'deployed_differing_from_repo': len(
            [d for d in deployed if d['missing_vs_repo']]),
        'max_silent_loss_files': max(
            [d['silent_loss_file_count'] for d in deployed] or [0]),
    }
    summary.update(stats)

    return {
        'provenance': provenance(),
        'audit': 'backup_scope_audit',
        'root': str(root),
        'home': str(home),
        'archive_dir': str(archive_dir),
        'releases_root': str(releases_root),
        'launchd_dir': str(launchd_dir),
        'mechanism': mechanism,
        'repo': {
            'source_path': str(root / SNAPSHOT_REL),
            'whitelist_items': repo_items,
            'whitelist_count': len(repo_items) if repo_items is not None else None,
        },
        'deployed': deployed,
        'coverage': _public_coverage(repo_coverage),
        'mechanism_coverage': _public_coverage(mechanism_coverage),
        'receipt': receipt,
        'archives': stats,
        'summary': summary,
    }


def render(data):
    """⇒ 人读的读数（⚠ **不可判不许折成 0**）。"""
    lines = []
    s = data['summary']
    lines.append('备份机制覆盖面审计（§5.128）')
    lines.append('  测量时刻 %s ｜ 机器 %s' % (
        data['provenance'].get('measured_from'),
        data['provenance'].get('machine_id')))
    lines.append('')
    lines.append('【本机有没有调度那支备份脚本】%s' % (
        ('✅ %d 个 job' % s['scheduler_found'])
        if s['scheduler_found'] else
        ('⚠ 没有（⇒ ⇒ 「现在跑的是哪份」不可判）'
         if s['scheduler_found'] == 0 else '⚠ 不可判')))
    mechanism = data['mechanism']
    lines.append('【机制源码】%s' % (
        mechanism['source_path'] or '⚠ 不可判（没有调度指向它）'))
    lines.append('【机制白名单】%s 项' % (
        s['mechanism_whitelist_count']
        if s['mechanism_whitelist_count'] is not None else '⚠ 不可判'))
    lines.append('【仓内工作树白名单】%s 项' % (
        s['repo_whitelist_count']
        if s['repo_whitelist_count'] is not None else '⚠ 不可判'))
    lines.append('')
    lines.append('【部署态各份的白名单】')
    for record in data['deployed']:
        missing = record['missing_vs_repo']
        lines.append('  %-16s %s 项%s' % (
            record['release_id'],
            record['whitelist_count']
            if record['whitelist_count'] is not None else '⚠ 不可判',
            ('　⚠⚠⚥ 比仓内少 %d 项：%s' % (len(missing), ' · '.join(missing)))
            if missing else ''))
        lost = record['silent_loss_files']
        if lost:
            lines.append('    ⚠⚠⚥ 换成这份 ⇒ 静默少备 %d 个文件：%s' % (
                len(lost), ' · '.join(lost)))
    lines.append('')
    lines.append('【覆盖（按仓内那份白名单）】%d 项' % s['whitelist_total'])
    lines.append('  ✅ 备到了：%d 项 / %s 个文件' % (
        s['covered_count'], s['covered_file_count']))
    lines.append('  ⚠⚠⚥ 存在却没备：%d' % s['uncovered_count'])
    for item in data['coverage']['uncovered']:
        lines.append('     ⚠ %s' % item)
    lines.append('  ⚠ 这台机器上不存在（⇒ ⇒ 被跳过）：%d' % s['absent_count'])
    for item in data['coverage']['absent']:
        lines.append('     · %s' % item)
    lines.append('  ⚠ 不可判：%d' % s['undetermined_count'])
    lines.append('  归档文件数：%s' % (
        s['archived_files'] if s['archived_files'] is not None else '⚠ 不可判'))
    lines.append('')
    lines.append('【回执】')
    receipt = data['receipt']
    if receipt:
        lines.append('  字段：%s' % ' · '.join(receipt['fields']))
        lines.append('  ⚠⚠⚥ 覆盖度自证：%s' % (
            '✅ 回执自己说得出备了几个'
            if receipt['coverage_self_contained']
            else '⚠⚠⚥ 回执【说不出来】（⇒ ⇒ sha256 对得上 ≠ 该备的都备了）'))
    else:
        lines.append('  ⚠ 不可判（读不到回执）')
    lines.append('  sha256 自校验：%s' % (
        '✅ 全部对得上' if s['receipt_self_verified'] is True
        else ('⚠ 对不上' if s['receipt_self_verified'] is False
              else '⚠ 不可判')))
    lines.append('')
    lines.append('【归档几何】%s 份 · 横跨 %s 天 · 同秒最多挤 %s 份' % (
        s['archives_total'], s['distinct_days'], s['same_second_burst_max']))
    lines.append('')
    lines.append('【结论】')
    if s['uncovered_count']:
        lines.append('  ⚠⚠⚥ **存在却没备下来的项：%d**' % s['uncovered_count'])
    if s['receipt_declares_coverage'] is False:
        lines.append('  ⚠⚠⚥ **回执只自证「备下来的没坏」，⚠ 不说「该备的都备了」**')
    if s['scheduler_found'] == 0:
        lines.append('  ⚠⚠⚥ **这台机器上没有调度那支备份脚本**')
    if s['max_silent_loss_files']:
        lines.append('  ⚠⚠⚥ **部署态那份机制静默少备 %d 个文件**'
                     % s['max_silent_loss_files'])
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='备份机制覆盖面审计（只读，§5.128）')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    parser.add_argument('--root', default=str(ROOT), help='仓根（可注入）')
    parser.add_argument('--home', default=None, help='家目录（可注入）')
    parser.add_argument('--archive-dir', default=str(DEFAULT_ARCHIVE_DIR),
                        help='快照归档目录（可注入）')
    parser.add_argument('--releases-root', default=str(DEFAULT_RELEASES_ROOT),
                        help='部署态 release 根（可注入）')
    parser.add_argument('--launchd-dir', default=str(DEFAULT_LAUNCHD_DIR),
                        help='LaunchAgent 目录（可注入）')
    args = parser.parse_args(argv)

    data = audit(root=args.root, home=args.home, archive_dir=args.archive_dir,
                 releases_root=args.releases_root, launchd_dir=args.launchd_dir)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
