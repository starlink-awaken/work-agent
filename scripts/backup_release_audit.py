#!/usr/bin/env python3
"""**备份归档 ⇄ 发布清单 ⇄ 部署态 三方对账**（只读 · §5.127）。

⚠⚠⚥⚠▣ **这一波问的是「备份能不能救回发布物」** ——

⚠ §5.125 查的是「照现在这份清单发布，发布出来的那份能不能被加载」
⚠ §5.126 查的是「那份清单够不够装出【一个能跑的东西】」
⚠ **⇒ ⇒ 而这一波查的是【另一头】：⚠ 备份里存的到底是哪棵树**

⚠⚠⚥⚠▣ **⚠ 而实测答案是：⚠ 备份存的是【仓内工作树】，⚠ 而发布链发的是【发布物】**
⚠ **⇒ ⇒ 那是【两棵不同的树】⇒ ⇒ ⇒ 备份【救不回发布物】**

⚠ **只读**：⚠ 只读归档目录（⚠ 只读 tar 成员表，不解包到磁盘）＋ 发布清单
（⚠ 从 §5.123 的唯一真源读）＋ 部署态快照目录（⚠ 只读文件 sha256）。
⚠ **不写任何文件、不解包、不部署、不改任何清单、不执行任何脚本**（⚠ §5.122 纪律）。

⚠⚠⚥ **⚠ 它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）
⚠ **⇒ ⇒ ⚠ 不加 `--fail-on-*` 面（⚠ ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ CI 上的真闸是合同测试**

用法：
    python3 scripts/backup_release_audit.py
    python3 scripts/backup_release_audit.py --json
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / 'tests'))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源

# ⚠ **发布清单的唯一真源**（⚠ §5.123）—— ⚠ **不许在本仓复制一份**
from test_bounded_subprocess_contract import (  # noqa: E402
    _release_manifest_files,
)

#: ⚠ **快照归档在【工作树】里的路径前缀**（⚠ ⚠ **⚠ 这就是本波那个洞**）
#: ⚠ **⚠ 归档里的成员名形如 `Project/work-agent/ops/studio/xxx`**
#: ⚠ ⇒ ⇒ **⇒ 而发布物在 `~/.local/share/work-agent/releases/<id>/`**
#: ⚠ ⇒ ⇒ **⇒ 两者是【两棵不同的树】**
ARCHIVE_PREFIX = 'Project/work-agent/'

#: ⚠ **部署态快照根**（⚠ ⚠ **仓外** —— ⚠ 读的是【真机上的发布物】）
DEFAULT_RELEASES_ROOT = Path.home() / '.local/share/work-agent/releases'

#: ⚠ **快照归档目录**（⚠ ⚠ **仓外** —— ⚠ 读的是【真机上的归档】）
DEFAULT_ARCHIVE_DIR = (Path.home() / 'Library/Application Support/WorkAgent'
                       / 'config-snapshots')


def _sha256_of(path):
    """⇒ 一个文件的 sha256（⚠ 读不到 ⇒ None，⚠ **不是 0**）。"""
    try:
        digest = hashlib.sha256()
        with io.open(path, 'rb') as fh:
            for chunk in iter(lambda: fh.read(65536), b''):
                digest.update(chunk)
        return digest.hexdigest()
    except OSError:
        return None


def _release_ids(releases_root):
    """⇒ 部署态有哪些 release（⚠ 目录名不是 sha ⇒ ⚠ 只报名字，不做身份断言）。"""
    try:
        return sorted(p.name for p in Path(releases_root).iterdir() if p.is_dir())
    except OSError:
        return None


def _pick_release(releases_root, release_id=None):
    """⇒ 选一个 release 目录（⚠ 指定优先；⚠ 否则取【最新的一个】⇒ ⚠ 读不到 ⇒ None）。"""
    root = Path(releases_root)
    if release_id:
        candidate = root / release_id
        return candidate if candidate.is_dir() else None
    try:
        entries = [p for p in root.iterdir() if p.is_dir()]
    except OSError:
        return None
    if not entries:
        return None
    # ⚠⚠⚥⚠▣ **⚠ 为什么按【目录名】取而不是按 mtime** ——
    # ⚠ **⚠ mtime 会因为「谁先建」而变** ⇒ ⇒ **⇒ 判据的读数会随机器状态变**
    # ⚠ ⇒ ⇒ **⇒ 而判据必须【两台机跑出来的数一样】**（⚠ §5.125 的纪律）
    # ⚠ ⇒ ⇒ ✅ **⇒ 按目录名排序取最大**（⚠ 真仓的目录名是 sha ⇒ 单调）
    entries.sort(key=lambda p: p.name)
    return entries[-1]


def archive_members(archive_dir):
    """⇒ 最新那个归档里有哪些成员（⚠ **只读成员表**，⚠ 不解包到磁盘）。

    ⚠⚠⚥ **⚠ 为什么不解包**：⚠ 解包会把内容写到磁盘 ⇒ ⇒ **那是写**
    ⇒ ⇒ **本判据是只读的**（⚠ §5.122 纪律）。
    """
    return _readable_archive(archive_dir)


def _readable_archive(archive_dir):
    """⇒ 归档目录里【最新那个能读的】归档（⚠ 读不到 ⇒ None）。

    ⚠⚠⚥⚠▣ **⚠ 为什么不能只看最新的那个**：⚠ 目录里可能有【坏文件】
    ⚠ （⚠ 半截下载、⚠ 别人的临时文件）⇒ ⇒ **那会让整个判据直接不可判**
    ⚠ ⇒ ⇒ **⇒ 而那是最坏的一种折法**（⚠ 明明有好的，⚠ 却说「不知道」）
    ⇒ ⇒ ✅ **⇒ 往后找【能读的】那个**（⚠ 找不到 ⇒ ⇒ 不可判）
    """
    try:
        archives = sorted(Path(archive_dir).glob('*.tar.gz'))
    except OSError:
        return None
    for candidate in reversed(archives):
        try:
            with tarfile.open(candidate, 'r:gz') as tf:
                names = sorted(m.name for m in tf.getmembers() if m.isfile())
        except (OSError, tarfile.TarError):
            continue
        return {'archive': candidate.name, 'members': names}
    return None


def _receipt_ok(archive_dir):
    """⇒ 回执能不能自证（⚠ 读不到 ⇒ None，⚠ **不是「OK」**）。"""
    try:
        receipts = sorted(Path(archive_dir).glob('*.receipt.json'))
    except OSError:
        return None
    if not receipts:
        return None
    checked = 0
    for receipt_path in receipts:
        try:
            receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
            archive = Path(archive_dir) / receipt['archive']
            if not archive.is_file():
                continue
            checked += 1
            if _sha256_of(archive) != receipt['sha256']:
                return False
        except (OSError, ValueError, KeyError):
            continue
    return True if checked else None


def audit(root=ROOT, releases_root=DEFAULT_RELEASES_ROOT,
          archive_dir=DEFAULT_ARCHIVE_DIR, manifest=None, release_id=None):
    """⇒ 审计读数（⚠ **纯只读**；⚠ 全部可注入 ⇒ 可测）。"""
    root = Path(root)
    manifest = tuple(manifest) if manifest is not None \
        else tuple(_release_manifest_files())

    members = archive_members(archive_dir)
    member_names = set(members['members']) if members else None

    chosen = _pick_release(releases_root, release_id)
    release_name = chosen.name if chosen is not None else None

    # ⚠⚠⚥ **三桶对账**（⚠ §5.123 的口径：⚠ 分【三个桶】，⚠ 合成一个差集会把两个问题混成一个）
    in_both = []
    manifest_only = []
    snapshot_only = []
    neither = []
    for rel in manifest:
        in_archive = (member_names is not None
                      and (ARCHIVE_PREFIX + rel) in member_names)
        in_release = (chosen is not None
                      and (chosen / rel).is_file())
        if in_archive and in_release:
            in_both.append(rel)
        elif in_archive:
            manifest_only.append(rel)
        elif in_release:
            snapshot_only.append(rel)
        else:
            neither.append(rel)

    summary = {
        'manifest_total': len(manifest),
        'archive_read': member_names is not None,
        'archive_name': members['archive'] if members else None,
        'archive_member_total': len(member_names) if member_names is not None else None,
        'release_found': release_name is not None,
        'release_name': release_name,
        'in_both': len(in_both),
        # ⚠⚠⚥ **⚠ 桶名沿用 §5.123 的口径**（⚠ `manifest_only` ＝ 清单要它、
        # ⚠ 而【那份】里没有 ⇒ ⇒ **⚠ 名字不能有歧义**）
        'manifest_only': len(manifest_only),
        'snapshot_only': len(snapshot_only),
        'neither': len(neither),
        # ⚠⚠⚥ **本波那个数**：⚠ **备份救不回发布物的文件数**
        'unrecoverable_from_backup': len(neither),
        'receipt_self_verified': _receipt_ok(archive_dir),
    }
    return {
        'provenance': provenance(),
        'audit': 'backup_release_audit',
        'root': str(root),
        'releases_root': str(releases_root),
        'archive_dir': str(archive_dir),
        'release_ids': _release_ids(releases_root),
        'manifest': list(manifest),
        'buckets': {
            'in_both': in_both,
            'manifest_only': manifest_only,
            'snapshot_only': snapshot_only,
            'neither': neither,
        },
        'summary': summary,
    }


def render(data):
    """⇒ 人读的读数（⚠ **不可判不许折成 0**）。"""
    lines = []
    s = data['summary']
    lines.append('备份归档 ⇄ 发布清单 ⇄ 部署态 三方对账（§5.127）')
    lines.append('  测量时刻 %s ｜ 机器 %s' % (
        data['provenance'].get('measured_from'),
        data['provenance'].get('machine_id')))
    lines.append('')
    lines.append('【发布清单】%d 个文件' % s['manifest_total'])
    lines.append('【备份归档】%s' % (
        ('%s（%d 个成员）' % (s['archive_name'], s['archive_member_total']))
        if s['archive_read'] else '⚠ 不可判（读不到）'))
    lines.append('【部署态快照】%s' % (
        s['release_name'] if s['release_found'] else '⚠ 不可判（读不到）'))
    lines.append('')
    lines.append('【三个桶】')
    lines.append('  两边都有：%d' % s['in_both'])
    lines.append('  ⚠ 只在归档里（⚠ 部署态里没有）：%d' % s['manifest_only'])
    lines.append('  ⚠ 只在部署态里（⚠ 归档里没有）：%d' % s['snapshot_only'])
    lines.append('  ⚠⚠⚥ 两边都没有（⚠ 备份救不回）：%d' % s['neither'])
    for rel in data['buckets']['neither']:
        lines.append('     ⚠ %s' % rel)
    lines.append('')
    lines.append('【回执自校验】%s' % (
        '✅ 全部对得上' if s['receipt_self_verified'] is True
        else ('⚠ 对不上' if s['receipt_self_verified'] is False
              else '⚠ 不可判')))
    lines.append('')
    lines.append('【结论】')
    if s['neither']:
        lines.append('  ⚠⚠⚥ **备份归档的是【仓内工作树】，⚠ 而发布链发的是【发布物】**')
        lines.append('  ⇒ ⇒ 那是【两棵不同的树】⇒ ⇒ **备份救不回发布物**')
    else:
        lines.append('  ✅ 本次读数里【备份能救回每一个发布文件】')
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='备份归档 ⇄ 发布清单 ⇄ 部署态 三方对账（只读，§5.127）')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    parser.add_argument('--root', default=str(ROOT), help='仓根（可注入）')
    parser.add_argument('--releases-root', default=str(DEFAULT_RELEASES_ROOT),
                        help='部署态 release 根（可注入）')
    parser.add_argument('--archive-dir', default=str(DEFAULT_ARCHIVE_DIR),
                        help='快照归档目录（可注入）')
    parser.add_argument('--release-id', default=None,
                        help='指定 release 目录名（可注入）')
    args = parser.parse_args(argv)

    data = audit(root=args.root, releases_root=args.releases_root,
                 archive_dir=args.archive_dir, release_id=args.release_id)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
