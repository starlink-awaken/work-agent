#!/usr/bin/env python3
"""**「读数包」的回执** —— 那些「有读数、没回执」的体检，今天起真有一本回执（只读 · §5.169）

⚠⚠⚥⚠▣ **这一波在补什么** ——
⚠ §5.164 造了日常入口 `scripts/daily_readings.py` ⇒ ⇒ ⚠ **它每天落一份读数包**（⚠ 落在仓外）
⚠ ⇒ ⇒ ⚠ **但「有读数、没回执」**（⚠ §5.164 ⑤ 自己写下的那句话）⇒ ⇒ ⚠ **没有任何东西读那份包**
⚠ ⇒ ⇒ ⚠ ⇒ ⇒ **⇒ 那本包当时既没人消费、也没人比过** ⇒ ⇒ **⇒ 「今天和昨天有什么不同」没人知道**

⚠⚠⚥⚠▣ **⚠ §5.169 的落点**（⚠ **留存 ＋ 回执是一件事**）——
⚠ **留存策略**（⚠ 保留最近 **14** 份）⇒ ⇒ ⚠ **留着的意义就是【能比】**
⚠ ⇒ ⇒ ⚠ **⇒ ⇒ 所以本脚本是那个【比】** ⇒ ⇒ **⇒ 「有读数」终于有「回执」**

⚠⚠⚥⚠▣ **⚠ 本脚本答的是一个问题**：**「自上一次以来，**哪个体检**变了」**
- ⚠ **逐条比状态**（⚠ `READING` → `NO_READING` / `SKIPPED` → `READING` ⇒ ⇒ **那是「变了」**）
- ⚠ **逐条比读数摘要**（⚠ 机读载荷的 sha256 ⇒ ⇒ **内容变了但状态没变，也要看得见**）
- ⚠ **逐条点名新增 ＋ 消失**（⚠ 清单改了 ⇒ ⇒ **多了一条 / 少了一条**）

⚠⚠⚥⚠▣ **⚠ 四态不许折**（⚠ 仓里的老规矩）——
⚠ `COMPARED` —— **两份包都读到了** ⇒ ⇒ **逐条对得上**
⚠ `FIRST_RUN` —— **只有一份包** ⇒ ⇒ **没有上一次可比** ⇒ ⇒ **「没变」这句话是【假话】**
⚠ `UNJUDGEABLE` —— **目录/包读不到** ⇒ ⇒ **不可判** ≠ 没变
⚠ `DEGRADED` —— **两份包里有一份读到了、另一份读不到** ⇒ ⇒ **半截的比对**（⚠ 不许当完整比对）

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加 `--fail-on-*`**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ CI 上的真闸是合同测试

用法：
    python3 scripts/readings_receipt_audit.py
    python3 scripts/readings_receipt_audit.py --json
    python3 scripts/readings_receipt_audit.py --dir ~/some/dir --earlier a.json --later b.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源
import daily_readings  # noqa: E402  —— 目录的唯一真源（⚠ 一个字节都不复制）

#: ⚠ **读数包的默认目录**（⚠ 仓外 ⇒ ⇒ **从 `daily_readings` 引**）
#: ⚠⚠⚥ **⚠ 为什么不许自己写一份** —— ⚠ **两个副本 ⇒ ⇒ 改了一处就分叉**
#: ⇒ ⇒ ⚠ **⇒ ⇒ 而分叉的后果是【读不到】** ⇒ ⇒ **⇒ 报成「不可判」（不是「没变」）**
DEFAULT_DIR = daily_readings.DEFAULT_OUT_DIR

#: ⚠ **四态**（⚠ 不许折）
COMPARED = 'COMPARED'
FIRST_RUN = 'FIRST_RUN'
UNJUDGEABLE = 'UNJUDGEABLE'
DEGRADED = 'DEGRADED'


def list_bundles(out_dir=DEFAULT_DIR):
    """⚠ **列出读数包**（⚠ **按文件名排** ⇒ ⇒ 时刻戳是字典序可排的 ⇒ ⇒ 新的在后）。"""
    base = Path(os.path.expanduser(out_dir))
    if not base.is_dir():
        return []
    return sorted(p for p in base.glob('readings-*.json') if p.is_file())


def load_bundle(path):
    """⚠ **读一份包** ⇒ ⇒ **读不到 ⇒ ⇒ `(None, 原因)`**（⚠ 不许折成「空」）。"""
    try:
        with open(path, encoding='utf-8') as fh:
            payload = json.load(fh)
    except (OSError, ValueError, TypeError) as exc:
        return None, '%s: %s' % (type(exc).__name__, exc)
    if not isinstance(payload, dict):
        return None, '⚠ 包不是字典'
    return payload, 'OK'


def digest(value):
    """⚠ **一份读数的摘要**（⚠ sha256 · ⚠ **规范化 JSON** ⇒ ⇒ 键序不同不算变）。"""
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _entries_by_name(bundle):
    out = {}
    for row in (bundle or {}).get('entries') or []:
        name = row.get('name')
        if name:
            out[name] = row
    return out


def compare(earlier, later):
    """⚠ **逐条比**（⚠ 状态 ＋ 读数摘要）。"""
    before = _entries_by_name(earlier)
    after = _entries_by_name(later)
    rows = []
    for name in sorted(set(before) | set(after)):
        b = before.get(name)
        a = after.get(name)
        if b is None:
            kind = 'ADDED'
        elif a is None:
            kind = 'REMOVED'
        else:
            kind = 'SAME'
        rows.append({
            'name': name,
            'change': kind,
            'before_state': (b or {}).get('state'),
            'after_state': (a or {}).get('state'),
            'state_changed': bool(b and a and b.get('state') != a.get('state')),
            'payload_changed': bool(b and a
                                    and digest(b.get('payload')) != digest(a.get('payload'))),
        })
    return rows


def audit(out_dir=DEFAULT_DIR, earlier_path=None, later_path=None):
    """⚠ **判据**（⚠ 只读 ⇒ ⇒ 不写、不剪、不改任何东西）。"""
    if earlier_path or later_path:
        earlier_path = Path(earlier_path) if earlier_path else None
        later_path = Path(later_path) if later_path else None
        if later_path is None:
            bundles = list_bundles(out_dir)
            later_path = bundles[-1] if bundles else None
        if earlier_path is None:
            bundles = list_bundles(out_dir)
            earlier_path = bundles[-2] if len(bundles) >= 2 else None
    else:
        bundles = list_bundles(out_dir)
        earlier_path = bundles[-2] if len(bundles) >= 2 else None
        later_path = bundles[-1] if bundles else None

    base = {'tool': 'readings_receipt_audit', 'provenance': provenance(),
            'dir': str(Path(os.path.expanduser(out_dir))),
            'bundle_count': len(list_bundles(out_dir)),
            'earlier': None, 'later': None,
            'state': UNJUDGEABLE, 'entries': [], 'summary': {}, 'note': None}

    if later_path is None:
        base['state'] = UNJUDGEABLE
        base['note'] = '⚠ 读数包目录里一份都没有 ⇒ ⇒ **不可判** ≠ 没变'
        return base

    later, later_err = load_bundle(later_path)
    base['later'] = {'path': str(later_path),
                     'generated_at': (later or {}).get('generated_at'),
                     'counts': (later or {}).get('counts'),
                     'retention': (later or {}).get('retention'),
                     'error': None if later else later_err}
    if later is None:
        base['state'] = UNJUDGEABLE
        base['note'] = '⚠ 读不到新那一份 ⇒ ⇒ **不可判** ≠ 没变'
        return base

    if earlier_path is None:
        base['state'] = FIRST_RUN
        base['note'] = ('⚠ 只有一份包 ⇒ ⇒ **没有上一次可比** ⇒ ⇒ '
                        '「没变」这句话是**假话**')
        base['summary'] = {'compared': 0, 'state_changed': 0, 'payload_changed': 0,
                            'added': 0, 'removed': 0}
        return base

    earlier, earlier_err = load_bundle(earlier_path)
    base['earlier'] = {'path': str(earlier_path),
                        'generated_at': (earlier or {}).get('generated_at'),
                        'counts': (earlier or {}).get('counts'),
                        'error': None if earlier else earlier_err}
    if earlier is None:
        base['state'] = DEGRADED
        base['note'] = '⚠ 读得到新那一份、读不到旧那一份 ⇒ ⇒ **半截的比对**'
        base['summary'] = {'compared': 0, 'state_changed': 0, 'payload_changed': 0,
                            'added': 0, 'removed': 0}
        return base

    rows = compare(earlier, later)
    base['state'] = COMPARED
    base['entries'] = rows
    base['summary'] = {
        'compared': len(rows),
        'state_changed': len([r for r in rows if r['state_changed']]),
        'payload_changed': len([r for r in rows if r['payload_changed']]),
        'added': len([r for r in rows if r['change'] == 'ADDED']),
        'removed': len([r for r in rows if r['change'] == 'REMOVED']),
    }
    return base


def render(data):
    """⚠ **人看的摘要**（⚠ 四态分开报）。"""
    prov = data.get('provenance') or {}
    lines = ['「读数包」的回执（只读 · 只产读数 · 不判红 · §5.169）']
    lines.append('出处：measured_from=%s · machine_id=%s · machine_node=%s'
                 % (prov.get('measured_from'), prov.get('machine_id'),
                    prov.get('machine_node')))
    lines.append('状态：%s' % data.get('state'))
    if data.get('note'):
        lines.append('   · %s' % data['note'])
    earlier = data.get('earlier') or {}
    later = data.get('later') or {}
    if later.get('path'):
        lines.append('新那一份：%s · %s'
                     % (later.get('generated_at'), later.get('path')))
    if earlier.get('path'):
        lines.append('旧那一份：%s · %s'
                     % (earlier.get('generated_at'), earlier.get('path')))
    retention = later.get('retention') or {}
    if retention:
        lines.append('留存：保留最近 %s 份 · 上次剪掉 %s 份 · 剪完剩 %s 份'
                     % (retention.get('keep'), retention.get('pruned_count', 0),
                        retention.get('remaining')))
    summary = data.get('summary') or {}
    if summary.get('compared'):
        lines.append('比了 %s 条 · 状态变了 %s · 读数变了 %s · 新增 %s · 消失 %s'
                     % (summary.get('compared'), summary.get('state_changed'),
                        summary.get('payload_changed'), summary.get('added'),
                        summary.get('removed')))
    for row in data.get('entries') or []:
        if row.get('state_changed') or row.get('change') in ('ADDED', 'REMOVED'):
            lines.append('   · %-34s %-9s %s → %s%s'
                         % (row.get('name'), row.get('change'),
                            row.get('before_state'), row.get('after_state'),
                            '（⚠ 读数也变了）' if row.get('payload_changed') else ''))
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='「读数包」的回执（只读 · §5.169）')
    parser.add_argument('--dir', default=DEFAULT_DIR, help='读数包目录')
    parser.add_argument('--earlier', default=None, help='旧那一份（默认取倒数第二份）')
    parser.add_argument('--later', default=None, help='新那一份（默认取最后一份）')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    data = audit(out_dir=args.dir, earlier_path=args.earlier, later_path=args.later)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
