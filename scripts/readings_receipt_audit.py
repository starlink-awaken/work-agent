#!/usr/bin/env python3
"""**「读数包」的回执** —— 那些「有读数、没回执」的体检，今天起真有一本回执（只读 · §5.169）

⚠⚠⚥⚠▣ **这一波在补什么** ——
⚠ §5.164 造了日常入口 `scripts/daily_readings.py` ⇒ ⇒ ⚠ **它每天落一份读数包**（⚠ 落在仓外）
⚠ ⇒ ⇒ ⚠ **但「有读数、没回执」**（⚠ §5.164 ⑤ 自己写下的那句话）⇒ ⇒ ⚠ **没有任何东西读那份包**
⚠ ⇒ ⇒ ⚠ ⇒ ⇒ **⇒ 那本包当时既没人消费、也没人比过** ⇒ ⇒ **⇒ 「今天和昨天有什么不同」没人知道**

⚠⚠⚥⚠▣ **⚠ §5.170 的落点**（⚠ **留存 ＋ 回执是一件事**）——
⚠ **留存策略**（⚠ 保留最近 **14** 份）⇒ ⇒ ⚠ **留着的意义就是【能比】**
⚠ ⇒ ⇒ ⚠ **⇒ ⇒ 所以本脚本是那个【比】** ⇒ ⇒ **⇒ 「有读数」终于有「回执」**

⚠⚠⚥⚠▣ **⚠⚠⚥ §5.170 的复盘结论：上一版的「读数变了 N」是≈恒真的** ——
⚠ 实测（⚠ `measured_from 2026-11-01T13:20Z`）：⚠ 报 **33/35**「变了」
⇒ ⇒ ⚠ **⇒ 其中 12 条只因 `provenance.measured_from`（钟走了）· 11 条只差路径（跨树比较）**
⇒ ⇒ ⚠ **⇒ 真正变了只有 9 条** ⇒ ⇒ ⚠ **⇒ 一个恒真的读数不许当趋势看**
⇒ ⇒ ⚠ **⇒ 所以本版把变化【拆开】：语义变了 / 只有易变字段变了 / 没变**
⇒ ⇒ ⚠ **⇒ 而「只有易变字段变了」是独立一态**（⚠ **不许折成「没变」** —— ⚠ 那是一句假话）

⚠⚠⚥⚠▣ **⚠⚠⚥ 而【可比性】必须先判** ——
⚠ 上一版「取最后两份包就来比」⇒ ⇒ ⚠ **从不问「这两份可比吗」**
⇒ ⇒ ⚠ 实测：⚠ **最近一次比的是【临时树的包】与【真机的包】** ⇒ ⇒ **路径必然不同 ⇒ ⇒ 混进假变化**
⇒ ⇒ ⚠ **⇒ 本版先判可比性**（⚠ 同一棵树 ＋ 同一台机）⇒ ⇒ 不可比 ⇒ ⇒ **新态 `INCOMPARABLE`**
⇒ ⇒ ⚠ **⇒ 取最近两份【可比的】** ⇒ ⇒ **被跳过的逐条点名**（⚠ 不许静默跳过）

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
import re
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

#: ⚠ **五态**（⚠ 不许折）
COMPARED = 'COMPARED'
FIRST_RUN = 'FIRST_RUN'
UNJUDGEABLE = 'UNJUDGEABLE'
DEGRADED = 'DEGRADED'

#: ⚠⚠⚥⚠▣ **§5.170 新增第五态：不可比** ——
#: ⚠ **两份包不是同一台机 / 同一棵树** ⇒ ⇒ **它们之间的差异【不能当读数变化】**
#: ⚠ ⇒ ⇒ **⇒ 不可比 ≠ 没变**（⚠ 那是一句假话）⇒ ⇒ **⇒ 不许折成 `COMPARED`**
INCOMPARABLE = 'INCOMPARABLE'

#: ⚠⚠⚥⚠▣ **⚠ 易变字段表**（⚠ §5.170）——
#: ⚠ **「变了」必须能拆开** ⇒ ⇒ **钟走了 ⇒⇒ 那不是读数变了**
#: ⚠ ⇒ ⇒ ⚠ **逐条写明理由**（⚠ 仓库规矩：排除必须是登记，不是默认）
#: ⚠ ⇒ ⇒ ⚠ **⚠ 键名是【叶子路径】的精确匹配**（⚠ `a.b` / `list[]`）
VOLATILE_FIELDS = (
    ('provenance.measured_from',
     '⚠ 读数的测量时刻 ⇒ ⇒ 每次跑必变 ⇒ ⇒ 剥掉它'),
    ('measured_from',
     '⚠ 这一条自己的测量时刻（顶层）⇒ ⇒ 每次跑必变'),
    ('measured_at',
     '⚠ 测量时刻 ⇒ ⇒ 每次跑必变'),
    ('now',
     '⚠ 这一条自己的「现在」⇒ ⇒ 每次跑必变'),
    ('receipts[].age_seconds',
     '⚠ 回执的年龄 ⇒ ⇒ 每次跑必变'),
    ('receipts[].observed_at',
     '⚠ 观测时刻 ⇒ ⇒ 每次跑必变'),
    ('receipts[].values.observed_at',
     '⚠ 观测时刻 ⇒ ⇒ 每次跑必变'),
)

#: ⚠ **易变字段路径的集合**（⚠ 剥的时候按它走）
VOLATILE_PATHS = frozenset(path for path, _reason in VOLATILE_FIELDS)

#: ⚠⚠⚥ **⚠ 疑似【漏登记的易变字段】的形状**（⚠ §5.170）——
#: ⚠ **变了、但路径末段长得像时间戳、却不在易变表里** ⇒ ⇒ **它很可能也是易变的**
#: ⚠ ⇒ ⇒ **⇒ 点名它**（⚠ 不判红 —— ⚠ 但不许让它悄悄把「真变了」变成噪声）
VOLATILE_SUSPECT_RE = re.compile(
    r'(^|_)(at|time|timestamp|date|age|seconds|elapsed|duration|now|stamp|from)$', re.I)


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


def leaf_paths(value, prefix=''):
    """⚠ **逐个叶子**（⚠ 路径写法：`a.b` / `list[]`）。"""
    out = {}
    if isinstance(value, dict):
        for key, sub in value.items():
            path = ('%s.%s' % (prefix, key)) if prefix else key
            out.update(leaf_paths(sub, path))
    elif isinstance(value, list):
        for sub in value:
            out.update(leaf_paths(sub, '%s[]' % prefix))
    else:
        out[prefix] = value
    return out


def strip_volatile(value, prefix=''):
    """⚠ **剥掉易变字段**（⚠ 只剥**表里登记过的**那些 ⇒ ⇒ 别的差异一律留着）。

    ⚠⚠⚥ **⚠ 为什么要剥** —— ⚠ 实测（§5.170）：⚠ 上一版报的「读数变了 33/35」
    ⇒ ⇒ ⚠ **12 条只因 `provenance.measured_from`** ⇒ ⇒ **⇒ 那个数是恒真的**
    ⇒ ⇒ ⚠ **⇒ 剥掉它 ⇒ ⇒ 剩下的才是「读数本身变了」**
    """
    if isinstance(value, dict):
        out = {}
        for key, sub in value.items():
            path = ('%s.%s' % (prefix, key)) if prefix else key
            if path in VOLATILE_PATHS:
                continue
            out[key] = strip_volatile(sub, path)
        return out
    if isinstance(value, list):
        return [strip_volatile(sub, '%s[]' % prefix) for sub in value]
    return value


def semantic_digest(value):
    """⚠ **语义摘要**（⚠ 剥掉易变字段之后的摘要）。"""
    return digest(strip_volatile(value))


def _entries_by_name(bundle):
    out = {}
    for row in (bundle or {}).get('entries') or []:
        name = row.get('name')
        if name:
            out[name] = row
    return out


def compare(earlier, later):
    """⚠ **逐条比**（⚠ 状态 ＋ **语义摘要** ＋ **整包摘要**）。"""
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
        bp = (b or {}).get('payload')
        ap = (a or {}).get('payload')
        full_changed = bool(b and a and digest(bp) != digest(ap))
        semantic_changed = bool(b and a and semantic_digest(bp) != semantic_digest(ap))
        changed_paths = []
        if b and a:
            lb, la = leaf_paths(bp), leaf_paths(ap)
            for path in sorted(set(lb) | set(la)):
                if lb.get(path) != la.get(path) and path not in VOLATILE_PATHS:
                    changed_paths.append(path)
        rows.append({
            'name': name,
            'change': kind,
            'before_state': (b or {}).get('state'),
            'after_state': (a or {}).get('state'),
            'state_changed': bool(b and a and b.get('state') != a.get('state')),
            'payload_changed': full_changed,
            'semantic_changed': semantic_changed,
            # ⚠⚠⚥ **⚠ 「只有易变字段变了」是独立一态**（⚠ 不许折成「没变」）
            'volatile_only': bool(full_changed and not semantic_changed),
            'changed_paths': changed_paths,
        })
    return rows


def comparability(earlier, later):
    """⚠⚠⚥ **⚠ 这两份包【可比吗】**（⚠ §5.170）—— ⇒ ⇒ **不可比 ≠ 没变**。

    ⚠ **两个面**（⚠ 逐条写明理由）：
    - ⚠ **同一棵树**（⚠ `tree_root`）⇒ ⇒ **体检读的是仓里的文件 ⇒ ⇒ 树不同 ⇒ ⇒ 读的不是同一批文件**
    - ⚠ **同一台机**（⚠ `provenance.machine_id`）⇒ ⇒ **机器不同 ⇒ ⇒ 读数可能天生就不同**
    ⚠ ⇒ ⇒ ⚠ **⚠ 缺身份也算不可比**（⚠ 那是【不可判】⇒ ⇒ 不许当成「一样」）
    """
    reasons = []
    e_root = (earlier or {}).get('tree_root')
    l_root = (later or {}).get('tree_root')
    if not e_root or not l_root:
        reasons.append('⚠ 两份包里有没带身份的（⚠ `tree_root` 缺）⇒ ⇒ 不可判')
    elif e_root != l_root:
        reasons.append('⚠ 不是同一棵树（⚠ `%s` ≠ `%s`）⇒ ⇒ 读的不是同一批文件' % (e_root, l_root))
    e_machine = ((earlier or {}).get('provenance') or {}).get('machine_id')
    l_machine = ((later or {}).get('provenance') or {}).get('machine_id')
    if not e_machine or not l_machine:
        reasons.append('⚠ 有一份包没带机器身份（⚠ `machine_id` 缺）⇒ ⇒ 不可判')
    elif e_machine != l_machine:
        reasons.append('⚠ 不是同一台机（⚠ `%s` ≠ `%s`）⇒ ⇒ 读数可能天生就不同' % (e_machine, l_machine))
    return (not reasons), reasons


def _empty_summary():
    return {'compared': 0, 'state_changed': 0, 'payload_changed': 0,
            'semantic_changed': 0, 'volatile_only': 0,
            'added': 0, 'removed': 0}


def audit(out_dir=DEFAULT_DIR, earlier_path=None, later_path=None):
    """⚠ **判据**（⚠ 只读 ⇒ ⇒ 不写、不剪、不改任何东西）。

    ⚠⚠⚥ **⚠ §5.170：先判【可比】，再比** ——
    ⚠ **⚠ 取【最近两份可比的】**，⚠ **不是【最近两份】**
    ⇒ ⇒ ⚠ 被跳过的逐条点名（⚠ **不许静默跳过** —— ⚠ 跳过了就没人知道它在那）
    """
    bundles = list_bundles(out_dir)
    explicit = bool(earlier_path or later_path)
    if explicit:
        later_path = Path(later_path) if later_path else (bundles[-1] if bundles else None)
        earlier_path = Path(earlier_path) if earlier_path else None
    else:
        later_path = bundles[-1] if bundles else None
        earlier_path = None

    base = {'tool': 'readings_receipt_audit', 'provenance': provenance(),
            'dir': str(Path(os.path.expanduser(out_dir))),
            'bundle_count': len(bundles),
            'earlier': None, 'later': None,
            'skipped': [],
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
                     'tree_root': (later or {}).get('tree_root'),
                     'machine_id': ((later or {}).get('provenance') or {}).get('machine_id'),
                     'error': None if later else later_err}
    if later is None:
        base['state'] = UNJUDGEABLE
        base['note'] = '⚠ 读不到新那一份 ⇒ ⇒ **不可判** ≠ 没变'
        return base

    # ⚠⚠⚥ **⚠ 显式指定旧那一份时 ⇒ ⇒ 不许替用户换包**（⚠ 那是用户指名要的）
    unreadable_skipped = 0
    incomparable_skipped = 0
    if earlier_path is None and not explicit:
        for candidate in reversed(bundles[:-1]):
            payload, err = load_bundle(candidate)
            if payload is None:
                unreadable_skipped += 1
                base['skipped'].append({'path': str(candidate),
                                        'reason': '⚠ 读不到 ⇒ ⇒ 不可判'})
                continue
            ok, reasons = comparability(payload, later)
            if ok:
                earlier_path = candidate
                break
            incomparable_skipped += 1
            base['skipped'].append({'path': str(candidate),
                                    'reason': '；'.join(reasons)})

    if earlier_path is None:
        if incomparable_skipped:
            # ⚠⚠⚥ **⚠ 不可比比【读不到】更根本**（⚠ 读得到也用不了）⇒ ⇒ 报不可比
            base['state'] = INCOMPARABLE
            base['note'] = ('⚠ 目录里有包、⚠ 但没有一份与新那一份【可比】⇒ ⇒ '
                            '**不可比 ≠ 没变**（⚠ 被跳过的 %d 份已逐条点名）'
                            % len(base['skipped']))
        elif unreadable_skipped:
            base['state'] = DEGRADED
            base['note'] = ('⚠ 只读得到新那一份 ⇒ ⇒ **半截的比对**'
                            '（⚠ 读不到的 %d 份已逐条点名）' % unreadable_skipped)
        else:
            base['state'] = FIRST_RUN
            base['note'] = ('⚠ 只有一份包 ⇒ ⇒ **没有上一次可比** ⇒ ⇒ '
                            '「没变」这句话是**假话**')
        base['summary'] = _empty_summary()
        return base

    earlier, earlier_err = load_bundle(earlier_path)
    base['earlier'] = {'path': str(earlier_path),
                        'generated_at': (earlier or {}).get('generated_at'),
                        'counts': (earlier or {}).get('counts'),
                        'tree_root': (earlier or {}).get('tree_root'),
                        'machine_id': ((earlier or {}).get('provenance') or {}).get('machine_id'),
                        'error': None if earlier else earlier_err}
    if earlier is None:
        base['state'] = DEGRADED
        base['note'] = '⚠ 读得到新那一份、读不到旧那一份 ⇒ ⇒ **半截的比对**'
        base['summary'] = _empty_summary()
        return base

    ok, reasons = comparability(earlier, later)
    if not ok:
        # ⚠⚠⚥ **⚠ 指名要比的两份【不可比】** ⇒ ⇒ **不许拿它们说「没变」**
        base['state'] = INCOMPARABLE
        base['note'] = '⚠ 指名要比的两份【不可比】⇒ ⇒ **不可比 ≠ 没变**：%s' % '；'.join(reasons)
        base['summary'] = _empty_summary()
        return base

    rows = compare(earlier, later)
    base['state'] = COMPARED
    base['entries'] = rows
    base['summary'] = {
        'compared': len(rows),
        'state_changed': len([r for r in rows if r['state_changed']]),
        'payload_changed': len([r for r in rows if r['payload_changed']]),
        'semantic_changed': len([r for r in rows if r['semantic_changed']]),
        'volatile_only': len([r for r in rows if r['volatile_only']]),
        'added': len([r for r in rows if r['change'] == 'ADDED']),
        'removed': len([r for r in rows if r['change'] == 'REMOVED']),
    }
    # ⚠⚠⚥ **⚠ 疑似漏登记的易变字段**（⚠ 变了、路径像时间戳、却不在表里）
    suspects = set()
    for row in rows:
        for path in row.get('changed_paths') or []:
            leaf = path.split('.')[-1].replace('[]', '')
            if VOLATILE_SUSPECT_RE.search(leaf):
                suspects.add(path)
    base['summary']['volatile_suspects'] = sorted(suspects)
    return base


def render(data):
    """⚠ **人看的摘要**（⚠ 五态分开报 · ⚠ 变化拆三段报）。"""
    prov = data.get('provenance') or {}
    lines = ['「读数包」的回执（只读 · 只产读数 · 不判红 · §5.169 · §5.170）']
    lines.append('出处：measured_from=%s · machine_id=%s · machine_node=%s'
                 % (prov.get('measured_from'), prov.get('machine_id'),
                    prov.get('machine_node')))
    lines.append('状态：%s' % data.get('state'))
    if data.get('note'):
        lines.append('   · %s' % data.get('note'))
    earlier = data.get('earlier') or {}
    later = data.get('later') or {}
    if later.get('path'):
        lines.append('新那一份：%s · %s'
                     % (later.get('generated_at'), later.get('path')))
    if earlier.get('path'):
        lines.append('旧那一份：%s · %s'
                     % (earlier.get('generated_at'), earlier.get('path')))
    for row in data.get('skipped') or []:
        lines.append('⚠ 跳过一份（⚠ 不许静默跳过）：%s · %s'
                     % (row.get('path'), row.get('reason')))
    retention = later.get('retention') or {}
    if retention:
        lines.append('留存：保留最近 %s 份 · 上次剪掉 %s 份 · 剪完剩 %s 份'
                     % (retention.get('keep'), retention.get('pruned_count', 0),
                        retention.get('remaining')))
    summary = data.get('summary') or {}
    if summary.get('compared'):
        lines.append('比了 %s 条 · 状态变了 %s · **语义变了 %s** · 只有钟走了 %s · 新增 %s · 消失 %s'
                     % (summary.get('compared'), summary.get('state_changed'),
                        summary.get('semantic_changed'), summary.get('volatile_only'),
                        summary.get('added'), summary.get('removed')))
        lines.append('⚠ 整包口径的「读数变了」是 %s 条（⚠ 含钟走了 ⇒ ⇒ 那个数≈恒真）'
                     % summary.get('payload_changed'))
    for row in data.get('entries') or []:
        if row.get('state_changed') or row.get('change') in ('ADDED', 'REMOVED') \
                or row.get('semantic_changed'):
            if row.get('semantic_changed'):
                note = '（⚠ 语义变了：%s）' % '、'.join((row.get('changed_paths') or [])[:3])
            elif row.get('volatile_only'):
                note = '（⚠ 只有钟走了）'
            else:
                note = ''
            lines.append('   · %-34s %-9s %s → %s%s'
                         % (row.get('name'), row.get('change'),
                            row.get('before_state'), row.get('after_state'), note))
    suspects = summary.get('volatile_suspects') or []
    if suspects:
        lines.append('⚠⚠⚥ 疑似【漏登记的易变字段】（⚠ 变了、但不在易变表里）：')
        for path in suspects:
            lines.append('   · %s' % path)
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
