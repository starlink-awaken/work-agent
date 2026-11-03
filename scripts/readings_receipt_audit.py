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
# ⚠⚠⚥⚠▣ **§5.173：易变面 / 出处面也从那一份真源引**（⚠ 不许自己抄一份 ⇒ ⇒ 抄了就分叉）
from _provenance import VOLATILE_FIELDS, ENVIRONMENT_FIELDS  # noqa: E402
import daily_readings  # noqa: E402  —— 目录的唯一真源（⚠ 一个字节都不复制）

#: ⚠⚠⚥⚠▣ **⚠ 「哪些条目的读数是由回执派生的」**（⚠ §5.173）——
#: ⚠ **唯一真源在 `scripts/daily_readings.py`** ⇒ ⇒ **这里只是【引】**
#: ⇒ ⇒ **为什么要知道它**：⚠ 那些条目的读数**每轮都变**（⚠ 它读的是上一轮）
#:   ⇒ ⇒ **⇒ 它们变了【不是】体检结论变了** ⇒ ⇒ **⇒ 自指要单独报**（⚠ 不许折）
RECEIPT_DERIVED = daily_readings.RECEIPT_DERIVED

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

#: ⚠⚠⚥⚠▣ **⚠ §5.173 新增第六态：没带身份** ——
#: ⚠ **「缺身份」≠「不是同一棵树」** ⇒ ⇒ **两种不同的原因 ⇒ ⇒ 不许折成一个状态**
#: ⚠ ⇒ ⇒ **真机实测（§5.173）**：⚠ 旧版格式的包**没带 `tree_root`**
#:   ⇒ ⇒ **而它其实是同一台机、同一棵树** ⇒ ⇒ **⇒ 那句话是「不可判」、不是「不可比」**
#:   ⇒ ⇒ **⇒ 而回执原先把两者折进了同一个状态 ⇒ ⇒ 升级换版那天的趋势整个断掉**
UNIDENTIFIED = 'UNIDENTIFIED'

#: ⚠⚠⚥⚠▣ **⚠ 易变面**（⚠ §5.170 立的 · ⚠ **§5.173 搬进真源**）——
#: ⚠ **「变了」必须能拆开** ⇒ ⇒ **钟走了 ⇒⇒ 那不是读数变了**
#: ⚠ **唯一真源在 `scripts/_provenance.py`** ⇒ ⇒ **这里只是【引】**（⚠ 不许自己抄一份）
#: ⇒ ⇒ **⚠ 抄了的后果（真机实测 · §5.173）**：⚠ 抄的那份漏了 `python_version_raw`
#: ⇒ ⇒ **⇒ 换解释器那天 ⇒ ⇒ 「变了」那个数≈恒真**（⚠ 而真源里白纸黑字写着它会变）
#: ⚠ **⚠ 键名是【叶子路径】的精确匹配**（⚠ `a.b` / `list[]`）
VOLATILE_FIELDS = VOLATILE_FIELDS

#: ⚠ **易变面路径的集合**（⚠ 剥的时候按它走）
VOLATILE_PATHS = frozenset(path for path, _reason in VOLATILE_FIELDS)

#: ⚠⚠⚥⚠▣ **⚠ 出处面**（⚠ §5.173）—— ⇒ ⇒ **读数里「换环境才变」的字段**
#: ⚠ **它不是「钟走了」** ⇒ ⇒ **不许折进易变面**（⚠ 那是一句假话）
#: ⚠ ⇒ ⇒ **剥它的时候必须把「环境变了」报出来**（⚠ 不许剥了就忘）
#: ⚠ **唯一真源在 `scripts/_provenance.py`** ⇒ ⇒ **这里只是【引】**
ENVIRONMENT_FIELDS = ENVIRONMENT_FIELDS

#: ⚠ **出处面路径的集合**
ENVIRONMENT_PATHS = frozenset(path for path, _reason in ENVIRONMENT_FIELDS)

#: ⚠⚠⚥ **⚠ 疑似【漏登记的易变字段】的形状**（⚠ §5.170）——
#: ⚠ **变了、但路径末段长得像时间戳、却不在易变表里** ⇒ ⇒ **它很可能也是易变的**
#: ⚠ ⇒ ⇒ **⇒ 点名它**（⚠ 不判红 —— ⚠ 但不许让它悄悄把「真变了」变成噪声）
#: ⚠⚠⚥ **⚠ §5.173：这一条尺子【有缺牙】** ⇒ ⇒ **它咬不住 `_raw` 后缀**
#:   ⇒ ⇒ **⇒ `python_version_raw` 变了 ⇒ ⇒ 它一条都没点名**（⚠ 真机实测：23 条假变化）
#:   ⇒ ⇒ **⇒ 而本仓早就有「`_raw` = 原值、只许审计不许当身份」的约定**（§5.62 立的）
#:   ⇒ ⇒ **⇒ 所以这里把 `_raw` 补进形状规则**
VOLATILE_SUSPECT_RE = re.compile(
    r'(^|_)(at|time|timestamp|date|age|seconds|elapsed|duration|now|stamp|from)$'
    r'|_raw$', re.I)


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


def strip_fields(value, prefix='', extra_paths=()):
    """⚠ **剥掉【易变面】**（⚠ 只剥**表里登记过的**那些 ⇒ ⇒ 别的差异一律留着）。

    ⚠⚠⚥ **⚠ 为什么要剥** —— ⚠ 实测（§5.170）：⚠ 上一版报的「读数变了 33/35」
    ⇒ ⇒ ⚠ **12 条只因 `provenance.measured_from`** ⇒ ⇒ **⇒ 那个数是恒真的**
    ⇒ ⇒ ⚠ **⇒ 剥掉它 ⇒ ⇒ 剩下的才是「读数本身变了」**

    ⚠⚠⚥⚠▣ **⚠ §5.173：`extra_paths` 是【出处面】** ⇒ ⇒ **那不是「钟走了」**
    ⇒ ⇒ **⇒ 剥它的时候必须另外把「环境变了」报出来**（⚠ 不许剥了就忘）
    """
    if isinstance(value, dict):
        out = {}
        for key, sub in value.items():
            path = ('%s.%s' % (prefix, key)) if prefix else key
            if path in VOLATILE_PATHS or path in extra_paths:
                continue
            out[key] = strip_fields(sub, path, extra_paths)
        return out
    if isinstance(value, list):
        return [strip_fields(sub, '%s[]' % prefix, extra_paths) for sub in value]
    return value


def strip_volatile(value):
    """⚠ **剥掉【易变面】**（⚠ 钟走了 ⇒ ⇒ 那不是读数变了）。"""
    return strip_fields(value)


def strip_content(value):
    """⚠⚠⚥ **⚠ 剥掉【易变面 ＋ 出处面】** ⇒ ⇒ **剩下的才是「读数本身变了没有」**。

    ⚠⚠⚥⚠▣ **⚠ §5.173 为什么要有这一层** —— ⚠ 真机实测（§5.173）：
    ⚠ 解释器从 3.13.18 换到 3.15.2 ⇒ ⇒ **23 条读数只有 `provenance.python_version_raw` 变了**
    ⇒ ⇒ **⇒ 那一面被登记成【钟走了】就完了 ⇒ ⇒ 「真变了」会被算成 33 ⇒ ⇒ 那个数还是≈恒真**
    ⇒ ⇒ ⚠ **换解释器 ≠ 换结论** ⇒ ⇒ **⇒ 两面都得剥**
    """
    return strip_fields(value, extra_paths=ENVIRONMENT_PATHS)


def semantic_digest(value):
    """⚠ **语义摘要**（⚠ 剥掉【易变面】之后的摘要 —— ⚠ §5.170 的口径）。"""
    return digest(strip_volatile(value))


def content_digest(value):
    """⚠⚠⚥ **⚠ 内容摘要**（⚠ 剥掉【易变面 ＋ 出处面】之后的摘要 ⇒ ⇒ **真变化**）。"""
    return digest(strip_content(value))


def _entries_by_name(bundle):
    out = {}
    for row in (bundle or {}).get('entries') or []:
        name = row.get('name')
        if name:
            out[name] = row
    return out


def compare(earlier, later):
    """⚠ **逐条比**（⚠ 状态 ＋ **语义摘要** ＋ **内容摘要** ＋ **整包摘要**）。

    ⚠⚠⚥⚠▣ **⚠ §5.173：变化不许折**（⚠ 一条变化属于哪一类 ⇒ ⇒ 要说清楚）
    ⚠ **真变了**（⚠ 剥钟＋剥出处后仍不同）· ⚠ **只因出处变了** · ⚠ **只有钟走了** · ⚠ **没变**
    ⚠ ⇒ ⇒ **⚠ 外加【自指】**（⚠ 那一条就是趋势体检自己 ⇒ ⇒ 它变是必然的 ⇒ ⇒ 不许当读数结论）
    """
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
        content_changed = bool(b and a and content_digest(bp) != content_digest(ap))
        changed_paths = []
        environment_paths = []
        if b and a:
            lb, la = leaf_paths(bp), leaf_paths(ap)
            for path in sorted(set(lb) | set(la)):
                if lb.get(path) != la.get(path) and path not in VOLATILE_PATHS:
                    if path in ENVIRONMENT_PATHS:
                        environment_paths.append(path)
                    else:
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
            # ⚠⚠⚥⚠▣ **⚠ §5.173：「只有出处变了」也是独立一态**（⚠ 不许折进「钟走了」）
            #   ⇒ ⇒ **真机实测**：⚠ 换解释器那天 23 条只差 `provenance.python_version_raw`
            #   ⇒ ⇒ **⇒ 而把它折进「钟走了」就等于骗人**（⚠ 环境变了不是钟走了）
            'environment_only': bool(semantic_changed and not content_changed),
            # ⚠⚠⚥ **⚠ 「真变了」**（⚠ 剥钟＋剥出处后仍不同 ⇒ ⇒ 这才是读数结论变了）
            'content_changed': content_changed,
            # ⚠⚠⚥ **⚠ 自指**（⚠ 这一条就是趋势体检自己 ⇒ ⇒ 它每轮都变 ⇒ ⇒ 不许当结论）
            'self_referential': name in RECEIPT_DERIVED,
            'changed_paths': changed_paths,
            'environment_paths': environment_paths,
        })
    return rows


def comparability(earlier, later):
    """⚠⚠⚥ **⚠ 这两份包【可比吗】**（⚠ §5.170）—— ⇒ ⇒ **不可比 ≠ 没变**。

    ⚠ **两个面**（⚠ 逐条写明理由）：
    - ⚠ **同一棵树**（⚠ `tree_root`）⇒ ⇒ **体检读的是仓里的文件 ⇒ ⇒ 树不同 ⇒ ⇒ 读的不是同一批文件**
    - ⚠ **同一台机**（⚠ `provenance.machine_id`）⇒ ⇒ **机器不同 ⇒ ⇒ 读数可能天生就不同**
    ⚠ ⇒ ⇒ ⚠ **⚠ 缺身份也算不可比**（⚠ 那是【不可判】⇒ ⇒ 不许当成「一样」）

    ⚠⚠⚥⚠▣ **⚠ §5.173：这一段拆成了【三态】** ⇒ ⇒ **两种不同的原因不许折**
    ⚠ **返回 `(ok, reasons, kind)`**（⚠ `kind` ∈ `COMPARABLE` / `UNIDENTIFIED` / `INCOMPARABLE`）
    ⚠ ⇒ ⇒ **⚠ 已知的事实（不是同一台机 / 同一棵树）压过未知的缺口（没带身份）**
    ⚠ ⇒ ⇒ **⇒ 理由要分开说**（⚠ 「缺身份」不是「不是同一棵树」—— ⚠ 那是两句不同的话）
    """
    reasons = []
    gap = False
    difference = False
    e_root = (earlier or {}).get('tree_root')
    l_root = (later or {}).get('tree_root')
    if not e_root or not l_root:
        gap = True
        reasons.append('⚠ 两份包里有没带身份的（⚠ `tree_root` 缺）⇒ ⇒ 不可判')
    elif e_root != l_root:
        difference = True
        reasons.append('⚠ 不是同一棵树（⚠ `%s` ≠ `%s`）⇒ ⇒ 读的不是同一批文件' % (e_root, l_root))
    e_machine = ((earlier or {}).get('provenance') or {}).get('machine_id')
    l_machine = ((later or {}).get('provenance') or {}).get('machine_id')
    if not e_machine or not l_machine:
        gap = True
        reasons.append('⚠ 有一份包没带机器身份（⚠ `machine_id` 缺）⇒ ⇒ 不可判')
    elif e_machine != l_machine:
        difference = True
        reasons.append('⚠ 不是同一台机（⚠ `%s` ≠ `%s`）⇒ ⇒ 读数可能天生就不同' % (e_machine, l_machine))
    if difference:
        kind = INCOMPARABLE
    elif gap:
        kind = UNIDENTIFIED
    else:
        kind = COMPARED
    return (not reasons), reasons, kind


def environment_facts(earlier, later):
    """⚠⚠⚥ **⚠ 这两份包是【在什么环境下】产的**（⚠ §5.173）——

    ⚠ **换环境 ≠ 换结论** ⇒ ⇒ **⇒ 但比较必须带这个前提**（⚠ 不许剥了就忘）
    ⚠ ⇒ ⇒ **真机实测（§5.173）**：⚠ mini 解释器从 3.13.18 换到 3.15.2
    ⇒ ⇒ **⇒ 那天 23 条读数只差 `provenance.python_version_raw`** ⇒ ⇒ **⇒ 那是环境变了**
    """
    def _interp(bundle):
        return (((bundle or {}).get('provenance') or {}).get('python_version_raw'))

    e, l = _interp(earlier), _interp(later)
    changed = bool(e and l and e != l)
    return {
        'earlier_python_version': e,
        'later_python_version': l,
        'changed': changed,
        'note': ('⚠ 解释器从 `%s` 换到了 `%s` ⇒ ⇒ **这轮比较带这个前提**'
                 '（⚠ 换环境 ≠ 换结论）' % (e, l)) if changed else None,
    }


def _empty_summary():
    # ⚠⚠⚥⚠▣ **⚠ §5.173：summary 里【不许再放那个≈恒真的数】**
    #   ⇒ ⇒ `semantic_changed`（剥钟后变了）**会含出处变化** ⇒ ⇒ 那个数还是≈恒真
    #   ⇒ ⇒ **⇒ 它只留在每一条上（机器可查）⇒ ⇒ 摘要里的主数字是【真变了】**
    return {'compared': 0, 'state_changed': 0, 'payload_changed': 0,
            'content_changed': 0, 'environment_only': 0,
            'volatile_only': 0, 'self_referential': 0,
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
            'environment': {},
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
                     # ⚠⚠⚥⚠§ **§5.175：代码身份也带出来**（⚠ 只报、⚠ **不判可比不可比**）
                     'code_identity': (later or {}).get('code_identity'),
                     'error': None if later else later_err}
    if later is None:
        base['state'] = UNJUDGEABLE
        base['note'] = '⚠ 读不到新那一份 ⇒ ⇒ **不可判** ≠ 没变'
        return base

    # ⚠⚠⚥ **⚠ 显式指定旧那一份时 ⇒ ⇒ 不许替用户换包**（⚠ 那是用户指名要的）
    unreadable_skipped = 0
    incomparable_skipped = 0
    unidentified_skipped = 0
    if earlier_path is None and not explicit:
        for candidate in reversed(bundles[:-1]):
            payload, err = load_bundle(candidate)
            if payload is None:
                unreadable_skipped += 1
                base['skipped'].append({'path': str(candidate),
                                        'reason': '⚠ 读不到 ⇒ ⇒ 不可判'})
                continue
            ok, reasons, kind = comparability(payload, later)
            if ok:
                earlier_path = candidate
                break
            if kind == UNIDENTIFIED:
                # ⚠⚠⚥⚠▣ **⚠ §5.173：【缺身份】的那一份【不许跳过】**
                #   ⇒ ⇒ 它是【最近的那一份】⇒ ⇒ 跳过它去看更早的
                #   ⇒ ⇒ **⇒ 那是拿更旧的代替更近的 ⇒ ⇒ 中间那一截的差异就瞎了**
                #   ⇒ ⇒ **⇒ 真机实测**：⚠ 升级换版那天就是这么断掉的
                unidentified_skipped += 1
                base['skipped'].append({'path': str(candidate),
                                        'reason': '；'.join(reasons)})
                break
            incomparable_skipped += 1
            base['skipped'].append({'path': str(candidate),
                                    'reason': '；'.join(reasons)})

    if earlier_path is None:
        if unidentified_skipped:
            # ⚠⚠⚥ **⚠ 「没带身份」是【不可判】、不是【不可比】**（⚠ 两种原因不许折）
            base['state'] = UNIDENTIFIED
            base['note'] = ('⚠ 最近的那一份【没带身份】⇒ ⇒ **不可判**'
                            '（⚠ 不可比 ≠ 没变 · ⚠ 被点名的 %d 份已逐条列出）'
                            % len(base['skipped']))
        elif incomparable_skipped:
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
                        # ⚠⚠⚥⚠§ **§5.175：代码身份也带出来**（⚠ 只报、⚠ **不判可比不可比**）
                        'code_identity': (earlier or {}).get('code_identity'),
                        'error': None if earlier else earlier_err}
    if earlier is None:
        base['state'] = DEGRADED
        base['note'] = '⚠ 读得到新那一份、读不到旧那一份 ⇒ ⇒ **半截的比对**'
        base['summary'] = _empty_summary()
        return base

    ok, reasons, kind = comparability(earlier, later)
    if not ok:
        # ⚠⚠⚥ **⚠ 指名要比的两份【不可比】** ⇒ ⇒ **不许拿它们说「没变」**
        base['state'] = kind
        base['note'] = ('⚠ 指名要比的两份【%s】⇒ ⇒ **不可比 ≠ 没变**：%s'
                        % ('不可比' if kind == INCOMPARABLE else '没带身份',
                           '；'.join(reasons)))
        base['summary'] = _empty_summary()
        return base

    rows = compare(earlier, later)
    base['state'] = COMPARED
    # ⚠⚠⚥ **⚠ 环境面**（⚠ §5.173）—— ⇒ ⇒ **换环境 ≠ 换结论 ⇒ ⇒ 但比较带这个前提**
    base['environment'] = environment_facts(earlier, later)
    base['entries'] = rows
    base['summary'] = {
        'compared': len(rows),
        'state_changed': len([r for r in rows if r['state_changed']]),
        # ⚠⚠⚥ **⚠ 整包口径 ≈ 恒真**（⚠ 含钟走了 ⇒ ⇒ 只作参考 ⇒ ⇒ 不许当趋势看）
        'payload_changed': len([r for r in rows if r['payload_changed']]),
        # ⚠⚠⚥⚠▣ **⚠ 「真变了」**（⚠ §5.173）—— ⇒ ⇒ **这才是读数结论变了**
        'content_changed': len([r for r in rows if r['content_changed']]),
        # ⚠⚠⚥ **⚠ 「只因出处变了」**（⚠ 环境面 ⇒ ⇒ 独立一态 ⇒ ⇒ 不许折）
        'environment_only': len([r for r in rows if r['environment_only']]),
        # ⚠⚠⚥ **⚠ 「只有钟走了」**（⚠ §5.170 的那一态）
        'volatile_only': len([r for r in rows if r['volatile_only']]),
        # ⚠⚠⚥ **⚠ 「自指」**（⚠ 趋势体检自己 ⇒ ⇒ 它变是必然的）
        'self_referential': len([r for r in rows if r['self_referential']]),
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
    # ⚠⚠⚥⚠§ **§5.175：两份包的【代码身份】都要报出来** ——
    # ⚠ **而它【不参与可比性判定】**（⚠ **那是一条语义决策 ⇒ ⇒ 裁决在用户手上** ⇒ ⇒ 本波只报）
    _later_code = later.get('code_identity') or {}
    _earlier_code = earlier.get('code_identity') or {}
    if _later_code or _earlier_code:
        lines.append('代码身份：新 %s@%s · 旧 %s@%s'
                     % (_later_code.get('code_state') or 'UNKNOWN',
                        (_later_code.get('git_head') or '?')[:12],
                        _earlier_code.get('code_state') or 'UNKNOWN',
                        (_earlier_code.get('git_head') or '?')[:12]))
        _lh = _later_code.get('git_head')
        _eh = _earlier_code.get('git_head')
        if _lh and _eh and _lh != _eh:
            lines.append('   · ⚠ 两份包的代码身份不同 ⇒ ⇒ **那不是「读数变了」**'
                         '（⚠ 而「代码变了算不算【不可比】」⇒ ⇒ **裁决在用户手上**）')
        if _later_code.get('code_state') == 'DIRTY':
            lines.append('   · ⚠ 新那一份工作树是脏的 ⇒ ⇒ 它对应哪一提交【不可判】')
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
        lines.append('比了 %s 条 · 状态变了 %s · **真变了 %s** · 只因出处变了 %s · '
                     '只有钟走了 %s · 新增 %s · 消失 %s'
                     % (summary.get('compared'), summary.get('state_changed'),
                        summary.get('content_changed'), summary.get('environment_only'),
                        summary.get('volatile_only'), summary.get('added'),
                        summary.get('removed')))
        lines.append('⚠ 整包口径的「读数变了」是 %s 条（⚠ 含钟走了 ⇒ ⇒ 那个数≈恒真）'
                     % summary.get('payload_changed'))
        if summary.get('self_referential'):
            lines.append('   · ⚠ 其中 %s 条是【自指】（⚠ 趋势体检自己 ⇒ ⇒ 它变是必然的）'
                         % summary.get('self_referential'))
    environment = data.get('environment') or {}
    if environment.get('changed'):
        lines.append('⚠⚠⚥ %s' % environment.get('note'))
    for row in data.get('entries') or []:
        # ⚠⚠⚥ **⚠ §5.173：四种变化不许折**（⚠ 每一类都要有自己的说法）
        if row.get('content_changed'):
            note = ('（⚠ **真变了**：%s）'
                    % '、'.join((row.get('changed_paths') or [])[:3]))
        elif row.get('environment_only'):
            note = '（⚠ 只因出处变了）'
        elif row.get('volatile_only'):
            note = '（⚠ 只有钟走了）'
        elif row.get('self_referential'):
            note = '（⚠ 自指）'
        else:
            note = ''
        if not (row.get('state_changed') or row.get('change') in ('ADDED', 'REMOVED')
                or row.get('content_changed') or row.get('environment_only')
                or row.get('volatile_only')):
            continue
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
