#!/usr/bin/env python3
"""卡片记录只读探针：把 A3 主环（周回顾 / 卡片记录）的燃料状态变成实测读数。

2026-10-22 用户拍板：**A3 主环改为「以卡片记录为主环（周回顾）」**
（读 `@驾驶舱/CARDS/` 的债务 / 任务 / 交付，做每周一次的真实裁决）。

选它的理由是实测出来的：纳入集近 14 天的 108 条候选**全是管道自己的产物**
（自指 100%，文档燃料 0 —— 见方案 §5.7）。**但选完当场就发现燃料本身出了问题**：

  * `@驾驶舱/CARDS/` 有 **408** 个卡片 md，**全部** mtime 停在 2026-09-17（5 周前）；
  * 每个卡片头部自报「此文件由 `cards generate` 从 SQLite 自动生成……**SSOT 在
    `data/cards/cards.db`**」；
  * 而那个 SSOT 库 `~/Workspace/data/cards/cards.db` 里**只有 2 行**
    （2026-10-11/12 的两条 `DEBT-ENFORCE-*` 违规卡），`card_history` 为 0；
  * ⇒ **文件系统上的 408 张卡，SSOT 里已经没有了**。它们是一份**孤儿快照**，
    而 SSOT 被换成了一个新的、只含执行器违规卡的库。

本探针把这三件事分开报，让「卡片燃料到底存不存在」变成机器可判的读数，
而不是靠人记得：

  1. **可见记录**（md）—— 按类型分组的张数 ＋ 最新 mtime ＋ frontmatter 状态分布；
  2. **SSOT 库**（SQLite，只读）—— 按 type/status 分组的行数 ＋ 库 mtime；
  3. **两者是否一致** —— 不一致就是「孤儿记录」：可见的卡不在 SSOT 里，
     任何基于 SSOT 的生成 / 裁决都会看不到它们。

第 4 件事是**周回顾首批**：A3 主环要裁决的是「本周在动的到底是几件事」，
所以本探针把**状态集合 / 卡片目录 / 自动违规债**三道滤网的剔除量逐道报出来，
再用两级去重把「张数」翻译成「事项数」：

  ① **确定同项** = 归一化标题**完全相同**；
  ② **疑似同项** = 标题公共子串 ≥ 阈值且覆盖较短标题 ≥ 阈值且非纯数字 ——
     **只报告，不自动合并**（「是不是同一件事」必须留给人）。

第 5 件事是**回执链**：W1 验收线要「一条可机读回执」，
而回执的载体是 SSOT 的 `card_history` 表（old_status → new_status ＋
changed_at ＋ changed_by ＋ note）。这条链**四处必须同时通**：
**写**（改状态要不要记回执）／**存**（表里有没有行）／
**读**（有没有生产代码读）／**辨**（能不能分清人裁决与自动）。
**只查「表里 0 行」是不够的** —— 表本来就是 0 行，因为**写方绕过了它**。

**只读**：不写任何文件、不跑 `cards migrate`（那会写 SSOT）、
**只读卡片 frontmatter，不读正文**（正文是卡片的人写内容，探针不碰）、
**只读源码文本**（扫描回执链，不执行任何被扫的脚本）。

用法：
    python3 scripts/card_records_probe.py
    python3 scripts/card_records_probe.py --json
    python3 scripts/card_records_probe.py --fail-on-ssot-divergence   # CI 用
    python3 scripts/card_records_probe.py --fail-on-stale             # CI 用
    python3 scripts/card_records_probe.py --review-statuses active,in_progress
    python3 scripts/card_records_probe.py --review-types all         # 不限卡片目录
    python3 scripts/card_records_probe.py --fail-on-empty-review     # CI 用
    python3 scripts/card_records_probe.py --fail-on-broken-receipt   # CI 用

退出码：0 = 正常；1 = 用法或输入错误；
2 = `--fail-on-ssot-divergence` 且 md 与 SSOT 的卡片数不一致；
3 = `--fail-on-stale` 且可见记录超过阈值天数没有新增；
4 = `--fail-on-no-scheduler` 且产出链两侧都没有调度；
5 = `--fail-on-empty-review` 且周回顾首批**读不到**或**真的是 0 件事**；
6 = `--fail-on-broken-receipt` 且回执链断（有写方绕过回执 / `changed_by` 从未写入）。
7 = `--fail-on-declaration-drift` 且本机专属的方案声明与读数不一致；
**8 = `--fail-on-undecidable` 且卡片层不可判**（⚠ §5.114：外部读挂住 / 读不到
⇒ ⇒ **默认【不】退非零** ⇒ ⇒ **报告照样产出，数字是 `None` 而不是 0**
⇒ ⇒ **不可判优先于一切 `--fail-on-*`**）。
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path
# ⚠⚠⚠ **读数必须自带出处**（§5.62）—— 测量时刻 + 机器身份。
#   ① `measured_from` 这个键名**只许是时间戳**（本仓一度有 4 处塞的是主机名
#      ⇒ 而文档机检把同一个键名当**日期**用 ⇒ **同名不同义**）。
#   ② `machine_id` **必须含机器区分位**（`uname().node`）——
#      只用 OS 三字段的话，mini 与 MBP 上**逐字相同** ⇒ 跨机配对会把两机认成一机。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源

# ⚠⚠⚥⚠⚥⚠⚥ **§5.85：声明 vs 读数的比较逻辑【不在本文件里】** ——
#   ⚠ **它在 `scripts/_declared_vs_measured.py`（共享实现，唯一一份字节）**
#   ⇒ ⇒ ✅ **既被各探针调用、又被合同测试直接执行** ⇒ ⇒ **不可能再分叉**
#   ⚠ **本探针只提供两样东西**：① **自己的白名单** ② **自己的读数段**
#   ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）
import _declared_vs_measured as _dvm  # noqa: E402  —— §5.85 的唯一真源

# ⚠⚠⚥⚠▣⚠▣ **§5.114：外部读必须有界** ——
#   ⚠ **实测（2026-10-27 · MBP）**：
#   ⚠ `os.listdir('~/Documents/@驾驶舱/CARDS')` ⇒ **抛 `InterruptedError [Errno 4]`**
#   ⇒ ⇒ ⚠ **探针带 traceback 死掉** ⇒ ⇒ **巡检器只看到「这个探针没跑起来」**
#   ⇒ ⇒ ⚠ **为什么坏的、坏在哪，全丢了** ⇒ ⇒ ✅ **⇒ 走子进程 ＋ 超时**
#   ⇒ ⇒ ✅ **⇒ 超时/失败 ⇒ 报「不可判」（⚠ 不是 0、不是「没有卡」）**
#   ⚠⚠⚥ **信号闹钟不是边界，进程边界才是**（§5.113）⇒ ⇒ **共享实现，唯一一份字节**
import _bounded_read as _br  # noqa: E402  —— §5.114 的唯一真源

# ⚠ **外部读的超时（秒）**（⚠ **可注入** ⇒ ⇒ **每台机器可各自调**）
DEFAULT_READ_TIMEOUT = 15

# ⚠⚠⚥⚠▣ **§5.114：卡片层不可判 ⇒ 【由它派生的数】全部不可判** ——
#   ⚠ **点名列出**（⚠ **不许按前缀扫** ⇒ 漏一个 = 那个数就在说谎）
#   ⚠ **「不可判」绝不许折成 0**（⚠ 0 会被读成「这个仓一张卡都没有」）
CARDS_DERIVED_SUMMARY_KEYS = (
    'visible_cards', 'unique_ids', 'duplicate_ids', 'duplicate_id_sample',
    'ssot_divergent', 'orphans', 'orphans_sample',
    'missing_from_files', 'missing_sample',
    'review_cards_total', 'review_cards_by_type',
    'type_conflicts', 'records_missing_type',
    'cards_age_days', 'cards_stale',
    'review_available', 'review_cards_in_status', 'review_cards_in_scope',
    'review_excluded_by_type', 'review_auto_enforcement_cards',
    'review_cards_after_filter', 'review_cards_without_title',
    'review_work_items', 'review_suspected_pairs',
    'review_work_items_if_merged', 'review_work_items_all_types',
    'review_work_items_if_merged_all_types',
    'adjudication_review_cards', 'adjudication_reachable',
    'adjudication_unreachable', 'adjudication_coverage',
)

# ⚠⚠⚥⚠▣ **周回顾批次里【由卡片派生的那几个数】**（⚠ 同上：点名列出）
CARDS_DERIVED_BATCH_KEYS = (
    'cards_in_status', 'cards_in_scope', 'excluded_by_type',
    'auto_enforcement_cards', 'cards_after_enforcement_filter',
    'cards_without_title', 'work_items', 'suspected_duplicate_pairs',
    'work_items_if_merged',
)

# ⚠⚠⚥⚠⚥⚠⚥ **§5.85：本探针的声明白名单** ——
#   ⚠ **只有下面这张表里的路径可被核对**（⚠ **不许让文档指定任意 JSON 路径**）
DECLARED_METRICS = {
    # ⚠⚠⚥ **§7「周回顾裁决可达率」那行** ——
    #   ⚠ **权威口径＝周回顾批次卡 id ∩ 裁决写方能看见的卡 id**（§5.23）
    'card_records.adjudication_reachable': (
        'adjudication_fuel', 'reachable_count'),
    # ⚠⚠⚥⚠⚥ **§7「卡片回执行数（拆开数）」那行** ——
    #   ⚠ **「回执」不是一个数，是四个**（§5.46 的纪律）⇒ ⇒ **四个必须分开声明**
    'card_records.history_rows': ('receipt_chain', 'history_rows'),
    'card_records.history_rows_imported': (
        'receipt_chain', 'history_rows_imported'),
    'card_records.history_rows_adjudication': (
        'receipt_chain', 'history_rows_adjudication'),
    'card_records.history_rows_signed': (
        'receipt_chain', 'history_rows_signed'),
}


def declared_section(data, plan_path=None):
    """**第 14 面**（「方案声明 vs 本机读数」）—— **只读** —— **薄封装**。

    ⚠⚠⚥⚠⚥⚠⚥ **§5.85：比较逻辑在共享实现里**
    （`scripts/_declared_vs_measured.py`）—— ⚠ **本探针只提供两样东西**：
    ① **自己的白名单**（`DECLARED_METRICS`）② **自己的读数段**
    ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）。

    ⚠⚠⚥⚠⚥⚠⚥ **为什么单独抽成一个函数** —— ⚠ **判据要打在
    「调用方 → 被调方」的那条接线上**（推广规则第二百零三版）
    ⇒ ⇒ ✅ **这样合同测试能直接调用它**（⚠ **不许只测文本**）。
    """
    return _dvm.declared_vs_measured(
        {'adjudication_fuel': data.get('adjudication_fuel') or {},
         'receipt_chain': data.get('receipt_chain') or {}},
        plan_path=plan_path, whitelist=DECLARED_METRICS)


DEFAULT_CARDS_DIR = os.path.expanduser('~/Documents/@驾驶舱/CARDS')
DEFAULT_SSOT_DB = os.path.expanduser('~/Workspace/data/cards/cards.db')
DEFAULT_STALE_DAYS = 30
DEFAULT_WORKSPACE = os.path.expanduser('~/Workspace')

# 产出链的两侧 —— 哪一侧没有调度，主环的燃料就不会更新
#   发布侧：DB → md 视图（`cards generate` / `cards daemon`）
#   创建侧：事件/检查 → DB（`mof-enforce` / `cards create` / minerva ingest）
PUBLISH_SCHEDULER_PATTERNS = ('cards generate', 'cards daemon', 'omo_cards')
CREATE_SCHEDULER_PATTERNS = ('mof-enforce', 'cards create', 'minerva')

# 卡片类型目录（`CARDS/` 下的一级子目录 = 卡片类型）
CARD_TYPE_DIRS = ('debts', 'tasks', 'deliverys', 'ideas', 'researchs', 'habits',
                  '_manual')
# 周回顾要看的类型 —— **口径 B（2026-10-23 §5.33 拍板，2026-10-27 随回灌落地生效）**：
# `habits` 收进来 —— 排除它的理由（「不算本周的活」）对债务/任务/交付成立，
# 但**周仪式**（如 SIGNALS 每周写入）恰恰是周回顾该检视的地方；
# ideas/researchs 仍是「还没立项的念头」，不算。
# —— **这是目录名**（复数）；卡片自己的类型由 `resolve_type()` 判定，
#    `_manual/` 的手工卡会按 frontmatter 的 `type` 回落进来。
REVIEW_TYPES = ('debts', 'tasks', 'deliverys', 'habits')
# 周回顾首批的状态集合 = 「本周真正在动的」
REVIEW_STATUSES = ('active', 'in_progress')

_FRONT_KEY_RE = re.compile(r'^([A-Za-z][A-Za-z0-9_-]*):\s*(.*)$')
# `DB_PATH = Path(__file__).resolve().parents[4] / "data" / "cards" / "cards.db"`
_DB_PATH_RE = re.compile(
    r'DB_PATH\s*=\s*Path\(__file__\)\.resolve\(\)\.parents\[(\d+)\]'
    r'((?:\s*/\s*"[^"]+")+)')
# `Path.home() / "Documents" / "@驾驶舱" / "data" / "cards" / "cards.db"`
_HOME_CHAIN_RE = re.compile(r'Path\.home\(\)((?:\s*/\s*"[^"]+")+)')
_QUOTED_RE = re.compile(r'"([^"]+)"')


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _fmt_ts(ts):
    if not ts:
        return None
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).isoformat(timespec='seconds')


def parse_frontmatter(text):
    """只解析 YAML frontmatter，不碰正文。

    卡片正文是人写的内容 —— 探针只需要 `status` / `type` / `domain` 这几个
    机器字段就够了，读正文既没必要也不该。
    """
    if not text.startswith('---'):
        return {}
    parts = text.split('---', 2)
    if len(parts) < 3:
        return {}
    out = {}
    for raw in parts[1].split('\n'):
        line = raw.rstrip()
        if not line or line.startswith('#'):
            continue
        m = _FRONT_KEY_RE.match(line)
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip()
        if val.startswith(('"', "'")) and val.endswith(('"', "'")) and len(val) > 1:
            val = val[1:-1]
        out[key] = val
    return out


def scan_cards(cards_dir, timeout=None):
    """**有界地**扫 `CARDS/` 下的卡片 md ⇒ **(out, unresolved_detail 或 None)**。

    ⚠⚠⚥⚠▣⚠▣ **§5.114：这一层的 `os.listdir` / `os.walk` / `open()`【必须有界】** ——
    ⚠ **实测（2026-10-27 · MBP）**：`os.listdir` 在 `~/Documents` 上抛
    ⚠ `InterruptedError [Errno 4]` ⇒ ⇒ **探针直接崩掉** ⇒ ⇒
    ⚠ **「崩掉」比「读不到」还糟**：⚠ **崩掉 ⇒ 巡检器只看到「没跑起来」**
    ⇒ ⇒ ✅ **⇒ 走子进程 ＋ 超时 ⇒ 超时/失败 ⇒ 报「不可判」**

    ⚠ **实现与包装必须分成两个函数**（⚠ `_unsafe` 那个是实现 ⇒ 跑在子进程里
    ⇒ ⇒ **不许再回头调有界包装** ⇒ ⇒ **会无限套娃**）。
    """
    status, payload = _br.call_bounded(
        os.path.abspath(__file__), 'scan_cards_unsafe', [cards_dir],
        timeout=timeout or DEFAULT_READ_TIMEOUT)
    if status == _br.STATUS_OK and isinstance(payload, dict):
        payload.setdefault('unresolved', False)
        return payload, None
    # ⚠⚠⚥ **不可判**（⚠ **不是 0 · 不是「没有卡」**）
    return _unresolved_cards(cards_dir, status), {
        'path': cards_dir,
        'status': status,
        'detail': ('⚠ **卡片目录读不到**（挂住或失败）⇒ **这一层不可判**'
                   '（⚠ 不是「没有卡」）'),
    }


def _unresolved_cards(cards_dir, status):
    """**不可判时的卡片层读数** —— ⚠ **每个数都是 `None`，不是 0**。

    ⚠⚠⚥ **0 会被读成「这个仓一张卡都没有」** ⇒ ⇒ **那是最贵的一种假绿**。
    """
    return {
        'cards_dir': cards_dir,
        'exists': None,
        'total': None,
        'by_type': {},
        'by_type_resolved': {},
        'type_conflicts': None,
        'records_missing_type': None,
        'type_unresolved': None,
        'status_counts': {},
        'ids': [],
        'ids_missing_frontmatter': None,
        'records_unreadable': None,
        'records': [],
        'newest_mtime': None,
        'newest_epoch': None,
        'newest_file': None,
        'oldest_mtime': None,
        'unresolved': True,
        'unresolved_status': status,
    }


def scan_cards_unsafe(cards_dir):
    """扫 `CARDS/` 下的卡片 md，按类型分组统计（⚠ **跑在子进程里** ⇒ 不许再调包装）。"""
    out = {
        'cards_dir': cards_dir,
        'exists': os.path.isdir(cards_dir),
        'total': 0,
        'by_type': {},
        'by_type_resolved': {},
        'type_conflicts': 0,
        'records_missing_type': 0,
        'type_unresolved': 0,
        'status_counts': {},
        'ids': [],
        'ids_missing_frontmatter': 0,
        'records_unreadable': 0,
        'records': [],
        'newest_mtime': None,
        'newest_epoch': None,
        'newest_file': None,
        'oldest_mtime': None,
    }
    if not out['exists']:
        return out
    newest = 0.0
    oldest = None
    newest_file = None
    ids = []
    for type_dir in sorted(os.listdir(cards_dir)):
        p = os.path.join(cards_dir, type_dir)
        if not os.path.isdir(p):
            continue
        count = 0
        for root, _dirs, files in os.walk(p):
            for fn in files:
                if not fn.endswith('.md') or fn == 'README.md':
                    continue
                full = os.path.join(root, fn)
                count += 1
                out['total'] += 1
                try:
                    mt = os.path.getmtime(full)
                except OSError:
                    continue
                if mt > newest:
                    newest, newest_file = mt, full
                if oldest is None or mt < oldest:
                    oldest = mt
                text = _read_head(full)
                if text is None:
                    out['records_unreadable'] += 1
                    continue
                fm = parse_frontmatter(text)
                cid = fm.get('id')
                if cid:
                    ids.append(cid)
                else:
                    out['ids_missing_frontmatter'] += 1
                status = fm.get('status') or '(无 status)'
                out['status_counts'][status] = out['status_counts'].get(status, 0) + 1
                resolved = resolve_type(type_dir, fm.get('type', ''))
                if not (fm.get('type') or '').strip():
                    # **没有 type 字段** —— 只能靠目录判定类型，必须报出来
                    out['records_missing_type'] += 1
                if resolved:
                    out['by_type_resolved'][resolved] = \
                        out['by_type_resolved'].get(resolved, 0) + 1
                    if resolved != type_dir:
                        # 目录与 frontmatter type 不一致 —— 类型判定必须回落
                        out['type_conflicts'] += 1
                else:
                    # 连目录都判不出来（`_manual` 且没有 type 字段）
                    out['type_unresolved'] += 1
                out['records'].append({
                    'id': cid or '',
                    'title': fm.get('title', ''),
                    'type': fm.get('type', ''),
                    # 卡片**目录**（复数：tasks/debts/ideas）才是类型的权威出处 ——
                    # frontmatter 里的 `type` 是**单数**（task/debt/idea），
                    # 两者对不上时按 frontmatter 过滤会得到**假 0**。
                    'dir': type_dir,
                    # 判定后的类型目录（`_manual` 已按 frontmatter 回落）
                    'type_dir': resolved or '',
                    'status': fm.get('status', ''),
                    'domain': fm.get('domain', ''),
                    'priority': fm.get('priority', ''),
                    'created': fm.get('created', ''),
                    'path': os.path.join(cards_dir, os.path.relpath(full, cards_dir)),
                })
        if count:
            out['by_type'][type_dir] = count
    out['ids'] = sorted(ids)
    out['newest_epoch'] = newest or None
    out['newest_mtime'] = _fmt_ts(newest) if newest else None
    out['newest_file'] = newest_file
    out['oldest_mtime'] = _fmt_ts(oldest) if oldest else None
    out['age_days'] = (_now().timestamp() - newest) / 86400.0 if newest else None
    return out


def _read_head(path, limit=4096):
    """只读文件开头若干字节 —— 足够拿到 frontmatter，不必读全文。"""
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read(limit)
    except OSError:
        return None


def _read_text(path):
    """整读一个**源码/配置**文件（不是卡片正文）。"""
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except OSError:
        return None


# ── 工作项归并（周回顾的去重） ─────────────────────────────────────
# 卡片有**两套 id 方案**并存（`cmd_create` 产的 `TASK-2026-07-21-003` 与
# 手工留档的 `CARD-2026-07-21-003`），同一件事会留下 2–3 张卡。
# 去重分两级，都**可审计**：
#   ① **确定同项**：归一化标题**完全相同**
#   ② **疑似同项**：归一化标题的最长公共子串 ≥ 阈值 —— **只报告，不自动合并**
#      （「家庭紧急联系人协议收口 / …草案重写 / …车辆救援流程缺失」是同一件事，
#        但标题并不相同 —— 这种判断必须留给人，不能由探针替他做。）
TITLE_STRIP_PREFIX_RE = re.compile(r'^[A-Z]{2,6}-[\w\-]*\s+')
TITLE_VERSION_RE = re.compile(r'\s*v\d+(\.\d+)*\s*')
TITLE_KEEP_RE = re.compile(r'[^\w一-鿿]+')
DEFAULT_DEDUP_MIN_CHARS = 6
# 公共子串还必须**占较短标题的这么大比例** —— 否则「Workspace」这种
# 9 个字母的常用词会把两张毫不相干的卡判成疑似同项。
DEFAULT_DEDUP_MIN_COVERAGE = 0.5


def resolve_type(dir_name, fm_type):
    """卡片**类型目录**的判定：目录优先，`_manual` 回落到 frontmatter `type`。

    两个字段**单独用都会错**（实测 408 张里 36 张对不上）：
      * 只按 frontmatter `type` 过滤 → `_manual/` 里的手工卡**全丢**
        （实测 4 张 `type: task` 的卡就住在 `_manual/`）；
      * 只按目录过滤 → `_manual/` 里的手工卡被当成「非任务类」，**也丢**。
    `_manual` 是**来源标记**（手工留档），不是类型 —— 所以必须回落。
    另外 frontmatter 的 `type` 是**单数**（task/debt/idea），
    目录是**复数**（tasks/debts/ideas）—— 两边不是一套词。
    """
    if dir_name and dir_name != '_manual':
        return dir_name
    t = (fm_type or '').strip()
    if not t:
        return None
    return t if t.endswith('s') else t + 's'


def normalize_title(title):
    """标题归一化：去卡片编号前缀、括号补充、版本号、标点。"""
    t = (title or '').strip().strip('"').strip("'")
    t = TITLE_STRIP_PREFIX_RE.sub('', t)
    t = re.sub(r'[（(].*?[）)]', '', t)
    t = TITLE_VERSION_RE.sub(' ', t)
    return TITLE_KEEP_RE.sub('', t)


def _priority_key(priority):
    """优先级排序键：`P2` 要排在 `P10` 前面 —— 按数字排，不按字符串排。"""
    m = re.search(r'\d+', priority or '')
    return (int(m.group(0)) if m else 99, priority or '')


def longest_common_substring(a, b):
    """最长公共子串（短字符串用 DP 即可）。"""
    if not a or not b:
        return ''
    prev = [0] * (len(b) + 1)
    best = ''
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                cur[j] = prev[j - 1] + 1
                if cur[j] > len(best):
                    best = a[i - cur[j]:i]
        prev = cur
    return best


def group_work_items(cards, min_chars=DEFAULT_DEDUP_MIN_CHARS,
                     min_coverage=DEFAULT_DEDUP_MIN_COVERAGE):
    """把卡归并成「工作项」。

    返回 (items, suspected, suspected_groups)：
      * items           —— 按归一化标题**完全相同**归并（确定同项）
      * suspected       —— 公共子串 ≥ `min_chars` 的**卡对**（疑似同项）
      * suspected_groups —— 疑似同项的**连通组**（传递闭包：a~b、b~c ⇒ a~c）

    两级去重都**只报告，不自动合并** —— 「是不是同一件事」必须留给人。
    """
    groups = {}
    for c in cards:
        key = normalize_title(c.get('title'))
        groups.setdefault(key, []).append(c)
    items = [{'key': k, 'cards': v, 'certain': True} for k, v in groups.items() if k]

    # 疑似：两组的归一化标题公共子串够长
    suspected = []
    keys = [it['key'] for it in items]
    index = {it['key']: it for it in items}
    parent = {k: k for k in keys}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = keys[i], keys[j]
            common = longest_common_substring(a, b)
            shorter = min(len(a), len(b))
            coverage = (len(common) / shorter) if shorter else 0.0
            # 纯数字的公共子串通常是**日期**（"20260605"）—— 不是「同一件事」的证据
            if common.isdigit():
                continue
            if len(common) >= min_chars and coverage >= min_coverage:
                suspected.append({'common': common, 'keys': [a, b],
                                  'coverage': round(coverage, 2)})
                union(a, b)
    groups = {}
    for k in keys:
        groups.setdefault(find(k), []).append(k)
    suspected_groups = []
    for _root, members in groups.items():
        if len(members) > 1:
            titles = [index[m]['cards'][0].get('title', '') for m in members]
            ids = [c.get('id') for m in members for c in index[m]['cards']]
            suspected_groups.append({
                'members': sorted(members),
                'titles': titles,
                'card_ids': ids,
                'cards': len(ids),
            })
    suspected_groups.sort(key=lambda g: -g['cards'])
    return items, suspected, suspected_groups


# ── 回执链：周回顾裁决的「可机读回执」 ──────────────────────────
# 卡片 SSOT 的 `card_history` 表**就是**回执的载体：
#   old_status → new_status ＋ changed_at ＋ changed_by ＋ note
# W1 验收线要「一条可机读回执」。这条链**四处必须同时通**才算通：
#   写（改状态要不要记回执）／存（表里有没有行）／读（有没有生产代码读）／辨（能不能分清人裁决与自动）
# **只查「表里 0 行」是不够的** —— 表本来就是 0 行，因为**写方绕过了它**。
RECEIPT_INSERT_CARDS_RE = re.compile(r'INSERT\s+INTO\s+cards\b', re.IGNORECASE)
RECEIPT_INSERT_HISTORY_RE = re.compile(r'INSERT\s+INTO\s+card_history\b', re.IGNORECASE)
RECEIPT_CALL_RE = re.compile(r'_record_history\s*\(')
RECEIPT_READ_RE = re.compile(r'FROM\s+card_history\b', re.IGNORECASE)
RECEIPT_SOURCE_ROOTS = ('projects',)
# ⚠ **回灌器写的 note 是写死的常量**（`omo_cards_migrate.py:96`：
#   `_record_history(conn, card_id, None, fm.get("status","planned"), "imported from v1")`）
#   ⇒ **这些行是「导入记录」，不是「裁决回执」** ⇒ 判「有无裁决回执」时**必须排除它们**，
#   否则回灌 392 张卡之后会读到「392 条回执」⇒ **假绿**（§5.46）。
# ⚠ 若迁移器改了这个常量 ⇒ 读数会变成「392 条裁决回执」⇒ **所以 note 分布也一并报出来**，
#   让「标记变了」这件事**看得见**。
IMPORT_NOTE = 'imported from v1'
# 只扫**生产代码** —— 测试文件里的 INSERT 不算写方
RECEIPT_SOURCE_SKIP_DIRS = ('.venv', 'venv', 'node_modules', '__pycache__',
                             'site-packages', '.git', '.mypy_cache',
                             '.pytest_cache', '.ruff_cache', 'tests', 'test',
                             'fixtures', 'testdata')


def _is_dead_code_line(text, pos):
    """注释里的 `_record_history(` **不是调用** —— 别把注释掉的代码当成「记了回执」。

    （Python 的 import 语法不可能出现「名字紧跟左括号」，所以**只需要**判注释。）
    """
    start = text.rfind('\n', 0, pos) + 1
    end = text.find('\n', pos)
    line = text[start:end if end != -1 else len(text)].strip()
    return line.startswith('#')


def _iter_source_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in RECEIPT_SOURCE_SKIP_DIRS]
        for fn in filenames:
            # `test_*.py` / `*_test.py` 是测试，不是生产写方
            if fn.endswith('.py') and not fn.startswith('test_') \
                    and not fn.endswith('_test.py'):
                yield os.path.join(dirpath, fn)


def scan_receipt_chain(workspace, ssot=None, audit_can_find_ssot=None):
    """回执链体检 —— **只读源码文本 + 只读库**，不执行任何被扫的脚本。

    回答四个问题：
      ① **写**：谁往 `cards` 表写？其中几个**绕过了回执**？
      ② **存**：回执表有没有行、有哪些列？
      ③ **读**：有没有生产代码读回执？其中几个是**死的**（读不到库）？
      ④ **辨**：`changed_by` 有没有被真正写入 —— 不写就分不清「人裁决」与「自动执行」。
    """
    out = {
        'workspace': workspace,
        'scanned_files': 0,
        'writers': [],
        'writers_without_receipt': 0,
        'receipt_write_sites': 0,
        'receipt_read_sites': [],
        'dead_readers': 0,
        'changed_by_written': None,
        'changed_by_column': False,
        'history_rows': None,
        'history_rows_imported': None,
        'history_rows_adjudication': None,
        'history_rows_signed': None,
        'history_notes': {},
        'error': None,
    }
    roots = [os.path.join(workspace, r) for r in RECEIPT_SOURCE_ROOTS
             if os.path.isdir(os.path.join(workspace, r))]
    if not roots:
        out['error'] = '找不到源码根目录'
        # ⚠⚠ **源码找不到 ≠ 库读不到**（§5.46）——
        #   早退会把**库侧读数一起丢掉** ⇒ 明明从库里读到了 1 行回执，
        #   却报「不可判」⇒ **假阴性**（读数比事实更保守 ⇒ 会淹没真问题）。
        _merge_ssot_receipt(out, ssot)
        return out
    for root in roots:
        for path in _iter_source_files(root):
            text = _read_text(path)
            if text is None:
                continue
            rel = os.path.relpath(path, workspace)
            out['scanned_files'] += 1
            writes = list(RECEIPT_INSERT_CARDS_RE.finditer(text))
            hist_ins = list(RECEIPT_INSERT_HISTORY_RE.finditer(text))
            calls = [m for m in RECEIPT_CALL_RE.finditer(text)
                     if not _is_dead_code_line(text, m.start())]
            reads = list(RECEIPT_READ_RE.finditer(text))
            for m in hist_ins:
                stmt = text[m.start():m.start() + 400].split('VALUES')[0]
                if 'changed_by' in stmt:
                    out['changed_by_written'] = True
            if writes:
                records_receipt = bool(hist_ins or calls)
                out['writers'].append({
                    'file': rel,
                    'insert_lines': [text.count('\n', 0, m.start()) + 1
                                     for m in writes],
                    'records_receipt': records_receipt,
                })
                if not records_receipt:
                    out['writers_without_receipt'] += 1
            out['receipt_write_sites'] += len(calls) + len(hist_ins)
            for m in reads:
                line = text.count('\n', 0, m.start()) + 1
                # 审计工具找不到库时，它的回执读数**恒为「读不到」** → 死读方
                dead = (os.path.basename(rel) == 'omo_audit_cards.py'
                        and audit_can_find_ssot is False)
                out['receipt_read_sites'].append(
                    {'file': rel, 'line': line, 'effective': not dead})
                if dead:
                    out['dead_readers'] += 1
    if ssot is not None:
        _merge_ssot_receipt(out, ssot)
    # 扫过了、但没有任何一处写 changed_by → False；没扫到源码 → 保持 None
    # （**「读不到」不等于「真的是没有」** —— 这条规则同样适用于代码扫描）
    if out['changed_by_written'] is None and out['scanned_files']:
        out['changed_by_written'] = False
    return out


def _merge_ssot_receipt(out, ssot):
    """把**库侧**的回执读数并进结果（§5.46）。

    ⚠ **库侧读数与源码扫描是两条独立的路** ——
      源码找不到时**不该**把库侧读数一起丢掉（那是**假阴性**）。
    """
    if ssot is None:
        return out
    out['history_rows'] = ssot.get('history_rows')
    out['history_rows_imported'] = ssot.get('history_rows_imported')
    out['history_rows_adjudication'] = ssot.get('history_rows_adjudication')
    out['history_rows_signed'] = ssot.get('history_rows_signed')
    out['history_notes'] = ssot.get('history_notes')
    out['changed_by_column'] = 'changed_by' in (ssot.get('history_columns') or [])
    return out


def _open_ro_wal_aware(db_path):
    """**WAL 感知**的只读连接（§5.46）。

    ⚠ **`immutable=1` 看不见 `-wal` 里尚未 checkpoint 的行** ⇒ 读的是**过期镜像**
      ⇒ **假读数**。预演脚本 `scripts/rehearse_card_migration.py` 早就把这个坑踩过
      并写下了规则（`open_ro` / `source_connect`），**本探针却一直没跟上**。

    ⇒ 规则：**先试 WAL 感知的 `mode=ro`**；只有当 `-wal` **确实为空/不存在**时
      才允许退回 `immutable=1` —— 否则那就是在**读一个过期镜像**，
      **宁可报错，也不要给出假读数**。
    """
    con = sqlite3.connect(f'file:{db_path}?mode=ro', uri=True)
    try:
        con.execute('SELECT 1').fetchone()
    except sqlite3.Error:
        con.close()
        wal = Path(str(db_path) + '-wal')
        if wal.exists() and wal.stat().st_size:
            raise
        return sqlite3.connect(f'file:{db_path}?mode=ro&immutable=1', uri=True)
    return con


def read_ssot(db_path):
    """只读地读 SSOT 库（**不写**）。"""
    out = {
        'db_path': db_path,
        'exists': os.path.isfile(db_path),
        'rows': None,
        'by_type': {},
        'by_status': {},
        'ids': [],
        'history_rows': None,
        'history_columns': [],
        'history_notes': {},
        'history_rows_imported': None,
        'history_rows_adjudication': None,
        'history_rows_signed': None,
        'mtime': None,
        'age_days': None,
        'error': None,
    }
    if not out['exists']:
        return out
    try:
        out['mtime'] = _fmt_ts(os.path.getmtime(db_path))
        out['age_days'] = (_now().timestamp() - os.path.getmtime(db_path)) / 86400.0
    except OSError:
        pass
    try:
        # ⚠⚠ **必须 WAL 感知**（§5.46）——
        #   原来这里**无条件**用 `mode=ro&immutable=1`，而 `immutable=1` **看不见
        #   `-wal` 里尚未 checkpoint 的行** ⇒ 读的是**过期镜像** ⇒ **假读数**
        #   （预演脚本 `rehearse_card_migration.py:22-26/79-114` 早就踩过并写下了规则，
        #    这里却没跟上 ⇒ **同一个坑在两个文件里各埋一次**）。
        # ⇒ 现在：先试 WAL 感知的 `mode=ro`；**只有 `-wal` 确实为空时**才允许退回
        #   `immutable`（否则宁可报错，也不要给假读数）。
        con = _open_ro_wal_aware(db_path)
        try:
            cur = con.cursor()
            tables = [r[0] for r in cur.execute(
                "select name from sqlite_master where type='table'")]
            if 'cards' in tables:
                out['rows'] = cur.execute('select count(*) from cards').fetchone()[0]
                for t, n in cur.execute(
                        'select type, count(*) from cards group by type'):
                    out['by_type'][t] = n
                for s, n in cur.execute(
                        'select status, count(*) from cards group by status'):
                    out['by_status'][s] = n
                out['ids'] = sorted(r[0] for r in cur.execute('select id from cards'))
            if 'card_history' in tables:
                out['history_rows'] = cur.execute(
                    'select count(*) from card_history').fetchone()[0]
                cols = [r[1] for r in cur.execute(
                    'PRAGMA table_info(card_history)')]
                out['history_columns'] = cols
                # ⚠⚠ **「回执」必须拆开数（§5.46）** ——
                #   回灌器写的是 **note='imported from v1'** 的**导入行**
                #   （`omo_cards_migrate.py:96` 写死的常量）⇒ 它**不是裁决回执**。
                #   ⇒ 迁移后 `card_history` 有 392 行，若只报「行数 = 392」⇒ **假绿**
                #   （读起来像「有 392 次裁决回执」，实际是**一次都没有**）。
                # ⇒ 这里拆成三个数：**总行数 / 导入行 / 真正的裁决回执**，
                #   并另给一个**署了名的**行数（`changed_by` 非空）——
                #   **没有署名的回执，证明不了是人裁决的**。
                notes = {}
                signed = 0
                want = [c for c in ('note', 'changed_by') if c in cols]
                if want:
                    for row in cur.execute(
                            'select %s from card_history'
                            % ','.join(want)):
                        rec = dict(zip(want, row))
                        note = rec.get('note')
                        notes[note] = notes.get(note, 0) + 1
                        if rec.get('changed_by'):
                            signed += 1
                out['history_notes'] = notes
                out['history_rows_imported'] = notes.get(IMPORT_NOTE, 0)
                out['history_rows_adjudication'] = (
                    out['history_rows'] - out['history_rows_imported'])
                out['history_rows_signed'] = signed
        finally:
            con.close()
    except sqlite3.Error as exc:
        out['error'] = str(exc)
    return out


def read_schedulers(workspace=None, crontab_output=None, agents_dir=None):
    """产出链两侧**有没有被调度**。

    只读：`crontab -l` 与 `~/Library/LaunchAgents/*.plist` 的文本。
    **绝不执行**调度项 —— `cards generate` 会写 md 视图，`cards migrate` 会写 SSOT。

    `crontab_output` / `agents_dir` 可注入，便于合同测试不依赖本机真实调度表。
    """
    out = {
        'crontab_lines': [],
        'crontab_available': None,
        'launchd': [],
        'publish_side': [],
        'create_side': [],
        'error': None,
    }
    if crontab_output is None:
        try:
            proc = subprocess.run(['crontab', '-l'], capture_output=True, text=True,
                                  timeout=10)
            out['crontab_available'] = proc.returncode == 0
            crontab_output = proc.stdout
        except (OSError, subprocess.SubprocessError) as exc:
            out['crontab_available'] = False
            out['error'] = str(exc)
            crontab_output = ''
    else:
        out['crontab_available'] = True
    out['crontab_lines'] = [ln for ln in crontab_output.splitlines() if ln.strip()]

    if agents_dir is None:
        agents_dir = os.path.expanduser('~/Library/LaunchAgents')
    if os.path.isdir(agents_dir):
        for name in sorted(os.listdir(agents_dir)):
            if not name.endswith('.plist'):
                continue
            path = os.path.join(agents_dir, name)
            try:
                with open(path, encoding='utf-8', errors='replace') as fh:
                    text = fh.read()
            except OSError:
                continue
            out['launchd'].append({'label': name, 'text': text})

    # 命中的调度项（只取可读的标签，不回显整行）
    for ln in out['crontab_lines']:
        low = ln.lower()
        for pat in PUBLISH_SCHEDULER_PATTERNS:
            if pat in low:
                out['publish_side'].append(f'crontab: {pat}')
        for pat in CREATE_SCHEDULER_PATTERNS:
            if pat in low:
                out['create_side'].append(f'crontab: {pat}')
    for item in out['launchd']:
        # plist 是 XML：`<string>cards</string><string>daemon</string>` ——
        # 标签会把模式串打断，先去标签、压空白再匹配
        low = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', item['text'])).lower()
        for pat in PUBLISH_SCHEDULER_PATTERNS:
            if pat in low:
                out['publish_side'].append(f"launchd: {item['label']}")
        for pat in CREATE_SCHEDULER_PATTERNS:
            if pat in low:
                out['create_side'].append(f"launchd: {item['label']}")
    out['publish_side'] = sorted(set(out['publish_side']))
    out['create_side'] = sorted(set(out['create_side']))
    out['has_scheduler'] = bool(out['publish_side']) or bool(out['create_side'])
    return out


def check_ssot_path_consistency(workspace):
    """代码里声明的 SSOT 路径，与实际存在的那个是不是同一个。

    `omo_cards.py` 从 `parents[N]` 推导；`omo_audit_cards.py` 另有一份
    `DEFAULT_DB_PATHS` 候选表。**两份不一致 = 审计永远找不到库**，
    而审计工具会诚实地报「找不到」—— 于是卡片子系统**从未被真正审计过**。
    """
    out = {
        'workspace': workspace,
        'declared_ssot': None,
        'declared_ssot_source': None,
        'audit_candidate_paths': [],
        'audit_can_find_ssot': None,
        'error': None,
    }
    cards_src = os.path.join(workspace, 'projects', 'omo', 'src', 'omo', 'omo_cards.py')
    audit_src = os.path.join(workspace, 'projects', 'omo', 'src', 'omo',
                             'omo_audit_cards.py')
    if not os.path.isfile(cards_src):
        out['error'] = '找不到 omo_cards.py'
        return out
    text = _read_text(cards_src) or ''
    m = _DB_PATH_RE.search(text)
    if m:
        n = int(m.group(1))
        segments = _QUOTED_RE.findall(m.group(2))
        real = os.path.realpath(cards_src)
        root = os.path.realpath(os.path.join(real, *([os.pardir] * (n + 1))))
        out['declared_ssot'] = os.path.join(root, *segments)
        out['declared_ssot_source'] = (
            f'omo_cards.py: DB_PATH = parents[{n}] / ' + ' / '.join(segments))
    if os.path.isfile(audit_src):
        atext = _read_text(audit_src) or ''
        for chain in _HOME_CHAIN_RE.findall(atext):
            segments = _QUOTED_RE.findall(chain)
            if segments:
                out['audit_candidate_paths'].append(
                    os.path.join(os.path.expanduser('~'), *segments))
    if out['declared_ssot']:
        out['audit_can_find_ssot'] = any(
            os.path.realpath(p) == os.path.realpath(out['declared_ssot'])
            for p in out['audit_candidate_paths'])
    return out


# ── 裁决链的「燃料」对账 ──────────────────────────────────────
#
# ⚠ **这是主环最关键的一次对账，两边读的不是同一份卡**：
#   · **周回顾批次**是从 **md 视图**算出来的（`~/Documents/@驾驶舱/CARDS`）；
#   · **唯一能改卡片状态的入口** `omo_cards update` 读的是 **SQLite SSOT**
#     （`omo_cards.py` 的 `DB_PATH = parents[N] / "data/cards/cards.db"`）。
#   而 `cmd_update` 查不到 id 就 `Card not found` 返回 1
#   ⇒ **两份卡表没有交集 ⇒ 周回顾选出来的那批卡，裁决写方一张也看不到。**
#
# ⚠ **判据：写方路径从源码推导**，不写死；**推导不出来 ⇒ 不可判**，
# 绝不判成「不可达」（读不到 ≠ 0，这���规则对代码推导同样适用）。

WRITE_SIDE_SOURCE_RELPATH = os.path.join('projects', 'omo', 'src', 'omo',
                                          'omo_cards.py')
# `cmd_update` 对「不在库里的卡」的行为标记（从源码文本判定，**不执行**）
WRITE_MISSING_CARD_MARKER = 'Card not found'

VERDICT_REACHABLE = 'REACHABLE'
VERDICT_UNREACHABLE = 'UNREACHABLE'
VERDICT_NO_FUEL = 'NO_FUEL'
VERDICT_UNRESOLVABLE = 'UNRESOLVABLE'


def derive_write_side(workspace):
    """**裁决写方**读哪一份卡 —— 从源码推导，不写死。

    `omo_cards.py` 的 `DB_PATH = Path(__file__).resolve().parents[N] / "data" / …`
    —— N 决定库落在 workspace 根还是别处。
    写死路径就是「声明与执行脱节」的成因，所以必须推。
    """
    src = os.path.join(workspace, WRITE_SIDE_SOURCE_RELPATH)
    out = {
        'source': src,
        'source_present': os.path.isfile(src),
        'root_expr': None,
        'root_parents_n': None,
        'db_path_parts': None,
        'derived_db_path': None,
        'missing_card_behavior': None,
        'error': None,
    }
    if not out['source_present']:
        out['error'] = '裁决写方源码不在（读不到 ⇒ 不可判）'
        return out
    text = _read_text(src) or ''
    m = re.search(r'^DB_PATH\s*=\s*Path\(__file__\)\.resolve\(\)\.parents\[(\d+)\](.*)$',
                  text, re.M)
    if not m:
        out['error'] = '源码里找不到 DB_PATH 的 parents 推导（读不懂 ⇒ 不可判）'
        return out
    n = int(m.group(1))
    parts = re.findall(r'"([^"]+)"', m.group(2))
    out['root_expr'] = 'Path(__file__).resolve().parents[%d]' % n
    out['root_parents_n'] = n
    out['db_path_parts'] = parts
    real = os.path.realpath(src)
    root = os.path.realpath(os.path.join(real, *([os.pardir] * (n + 1))))
    out['derived_db_path'] = os.path.join(root, *parts) if parts else None
    # 写方对「不在库里的卡」会怎样 —— 判据写进源码，**不执行它**
    upd = re.search(r'^def cmd_update\(.*?(?=^def |\Z)', text, re.M | re.S)
    block = upd.group(0) if upd else ''
    if WRITE_MISSING_CARD_MARKER in block and re.search(r'return\s+1\b', block):
        out['missing_card_behavior'] = 'REJECT_UNKNOWN'
    return out


def collect_adjudication_fuel(workspace, ssot=None, batch=None,
                               batch_unresolved=False):
    """**裁决链的燃料对账**：周回顾选的卡，裁决写方看得见几张？

    四态，**每一种都不能互相顶替**：
      · `UNRESOLVABLE` —— 源码 / SSOT / 批次读不到 ⇒ **不可判**（≠ 不可达）
      · `NO_FUEL`      —— 周回顾批次 **0 张卡**（已知的 0，不是未知）
      · `UNREACHABLE`  —— 有卡，但写方**一张也看不到**
      · `REACHABLE`    —— 写方能看到（可能只是一部分 ⇒ 同时报覆盖率）

    ⚠⚠⚥⚠▣ **§5.114：`batch_unresolved` ⇒ 裁决燃料【不可判】** ——
      ⚠ **批次来自卡片 md** ⇒ ⇒ **卡片层一挂，批次就是「未知」**
      ⇒ ⇒ ⚠ **折成 0 ⇒ `reachable_count` = 0 ⇒ 那是一个【声明面里的指标】**
      ⇒ ⇒ ⚠ **0 会被拿去跟文档声明比 ⇒ MISMATCH ⇒ 假红**
      ⇒ ⇒ ✅ **⇒ `reachable_count` 必须是 `None`**
      （⚠ `None` 不会被 `collect_readings` 收走 ⇒ ⇒ 判 UNREADABLE ⇒ ⇒ 不判红）
    """
    out = {
        'write_side': None,
        'review_cards': None,
        'review_card_ids': [],
        'ssot_cards': None,
        'ssot_card_ids': [],
        'reachable_ids': [],
        'reachable_count': 0,
        'unreachable_count': None,
        'unreachable_ids': [],
        'coverage': None,
        'verdict': VERDICT_UNRESOLVABLE,
        'detail': '',
    }
    write = derive_write_side(workspace) if workspace else None
    out['write_side'] = write

    review_ids = []
    if batch is not None:
        for it in batch.get('items') or []:
            for c in it.get('cards') or []:
                cid = c.get('id')
                if cid and cid not in review_ids:
                    review_ids.append(str(cid))
    out['review_cards'] = len(review_ids)
    out['review_card_ids'] = sorted(review_ids)

    # ⚠⚠⚥⚠▣ **§5.114：批次不可判 ⇒ 这一层不可判**（⚠ **不许折成「0 张卡」**）
    if batch_unresolved:
        out['review_cards'] = None
        out['reachable_count'] = None
        out['unreachable_count'] = None
        out['coverage'] = None
        out['verdict'] = VERDICT_UNRESOLVABLE
        out['detail'] = ('⚠ **卡片层不可判** ⇒ **周回顾批次读不到** ⇒ '
                         '**裁决燃料不可判**（⚠ 不是「0 张卡」）')
        return out

    ssot_ids = []
    if ssot is not None and ssot.get('rows') is not None:
        ssot_ids = [str(x) for x in (ssot.get('ids') or [])]
    out['ssot_cards'] = len(ssot_ids) if ssot is not None else None
    out['ssot_card_ids'] = sorted(ssot_ids)

    if write is None or not write.get('source_present'):
        out['detail'] = ('裁决写方源码读不到 ⇒ **不可判**'
                          '（不能判成「不可达」）')
        return out
    if ssot is None or ssot.get('rows') is None:
        out['detail'] = 'SSOT 读不到 ⇒ **不可判**（读不到 ≠ 0）'
        return out
    if not review_ids:
        out['verdict'] = VERDICT_NO_FUEL
        out['detail'] = ('周回顾批次 **0 张卡** —— 没有可裁决的燃料'
                         '（这是**已知的 0**，不是未知）')
        return out

    reachable = sorted(cid for cid in review_ids if cid in set(ssot_ids))
    unreachable = sorted(cid for cid in review_ids if cid not in set(ssot_ids))
    out['reachable_ids'] = reachable
    out['reachable_count'] = len(reachable)
    out['unreachable_ids'] = unreachable
    out['unreachable_count'] = len(unreachable)
    out['coverage'] = round(len(reachable) / float(len(review_ids)), 4)
    if reachable:
        out['verdict'] = VERDICT_REACHABLE
        out['detail'] = ('周回顾 %d 张卡，裁决写方能看到 **%d 张**（%.1f%%）'
                         % (len(review_ids), len(reachable), out['coverage'] * 100))
    else:
        out['verdict'] = VERDICT_UNREACHABLE
        out['detail'] = ('周回顾 %d 张卡，裁决写方**一张也看不到**'
                         '（写方库里只有 %d 张别的卡）'
                         % (len(review_ids), len(ssot_ids)))
        if write.get('missing_card_behavior') == 'REJECT_UNKNOWN':
            out['detail'] += ('；且写方对不在库里的卡是 **REJECT_UNKNOWN**'
                               '（`Card not found` ⇒ 返回 1）')
    return out


def build_review_batch(records, review_statuses=REVIEW_STATUSES,
                       review_types=REVIEW_TYPES,
                       dedup_min_chars=DEFAULT_DEDUP_MIN_CHARS,
                       dedup_min_coverage=DEFAULT_DEDUP_MIN_COVERAGE):
    """周回顾的首批候选：哪些卡**本周在动**，以及它们其实是**几件事**。

    **三道滤网** —— 每一道的剔除量都必须能被看见（不许静默丢）：
      ① status ∈ review_statuses —— 「本周在动」
      ② **卡片类型** ∈ review_types —— 「本周的活」是哪几类
         （类型由 `resolve_type()` 判定：目录优先，`_manual/` 按 frontmatter
           `type` 回落 —— 只按其中一个字段过滤都会**丢卡或得到假 0**；
           另注意 frontmatter 的 `type` 是**单数** task/debt/idea，
           目录是**复数** tasks/debts/ideas）
      ③ 剔除 `DEBT-ENFORCE-*` —— 自动生成的分层违规债，同一违规会被反复重开

    **两级去重**（都只报告，不替人裁决）：
      ① 确定同项 = 归一化标题**完全相同**
      ② 疑似同项 = 公共子串 ≥ min_chars 且覆盖率 ≥ min_coverage 且非纯数字
    """
    pool = [r for r in records if (r.get('status') or '') in review_statuses]
    scope = pool
    excluded_by_type = {}
    if review_types is not None:
        allowed = set(review_types)
        scope = [r for r in pool if (r.get('type_dir') or '') in allowed]
        for r in pool:
            d = r.get('type_dir') or '(无法判定)'
            if d not in allowed:
                excluded_by_type[d] = excluded_by_type.get(d, 0) + 1
    enforce = [r for r in scope
               if (r.get('id') or '').startswith('DEBT-ENFORCE-')]
    real = [r for r in scope
            if not (r.get('id') or '').startswith('DEBT-ENFORCE-')]
    # 标题归一化后为空的卡**不计入工作项** —— 但必须报出来，不能悄悄消失
    without_title = sum(1 for r in real if not normalize_title(r.get('title')))
    items, suspected, suspected_groups = group_work_items(
        real, dedup_min_chars, dedup_min_coverage)
    certain_count = len(items)
    # 合并后少几件事 = 每个疑似组里**标题条目**少了几条（不是卡少了几张）——
    # 一件事本来就可能有多张卡，拿卡数去减会算错。
    merged_count = certain_count - sum(
        len(g['members']) - 1 for g in suspected_groups)
    return {
        'review_statuses': list(review_statuses),
        'review_types': list(review_types) if review_types is not None else None,
        'cards_in_status': len(pool),
        'cards_in_scope': len(scope),
        'excluded_by_type': excluded_by_type,
        'auto_enforcement_cards': len(enforce),
        'cards_after_enforcement_filter': len(real),
        'cards_without_title': without_title,
        'work_items': certain_count,
        'suspected_duplicate_pairs': len(suspected),
        'suspected_groups': suspected_groups,
        'work_items_if_merged': merged_count,
        'suspected': suspected,
        'items': sorted(
            [{'key': it['key'], 'title': it['cards'][0].get('title', ''),
              'status': it['cards'][0].get('status', ''),
              'domain': it['cards'][0].get('domain', ''),
              'priority': it['cards'][0].get('priority', ''),
              'cards': [{'id': c.get('id'), 'path': c.get('path')}
                        for c in it['cards']]}
             for it in items],
            key=lambda x: (_priority_key(x['priority']), x['title'])),
    }


def collect(cards_dir, db_path, stale_days, workspace=None,
            crontab_output=None, agents_dir=None,
            review_statuses=REVIEW_STATUSES,
            review_types=REVIEW_TYPES,
            dedup_min_chars=DEFAULT_DEDUP_MIN_CHARS,
            dedup_min_coverage=DEFAULT_DEDUP_MIN_COVERAGE,
            migrate_src=None, timeout=None):
    # ⚠⚠⚥⚠▣ **§5.114：卡片层【有界】地读** ⇒ ⇒ **挂住 ⇒ 不可判，不是崩**
    cards, cards_unresolved = scan_cards(cards_dir, timeout=timeout)
    ssot = read_ssot(db_path)
    md_count = cards.get('total') or 0
    db_count = ssot.get('rows')
    # **按身份比，不只按张数比** —— 同样 408 张但不是同一批卡，也是分叉
    md_ids = set(cards.get('ids') or [])
    db_ids = set(ssot.get('ids') or [])
    id_list = list(cards.get('ids') or [])
    dup_counts = collections.Counter(id_list)
    duplicates = sorted(k for k, v in dup_counts.items() if v > 1)
    orphans = sorted(md_ids - db_ids)
    missing = sorted(db_ids - md_ids)
    divergent = None
    if db_count is not None:
        divergent = bool(orphans) or bool(missing)
    age = cards.get('age_days')
    stale = None
    if age is not None:
        stale = age > stale_days
    review_counts = {t: cards['by_type_resolved'].get(t, 0) for t in REVIEW_TYPES}
    records = cards.get('records') or []
    batch = build_review_batch(records, review_statuses, review_types,
                               dedup_min_chars, dedup_min_coverage)
    # 对照口径：**不限卡片目录**。两个口径的差 = 「类型范围」这道滤网剔了多少 ——
    # 数字只写一个口径会让人以为「事情就这么几件」。
    batch_all = build_review_batch(records, review_statuses, None,
                                   dedup_min_chars, dedup_min_coverage)
    sched = read_schedulers(workspace, crontab_output, agents_dir)
    paths = check_ssot_path_consistency(workspace) if workspace else None
    receipt = None
    if workspace:
        receipt = scan_receipt_chain(
            workspace, ssot, (paths or {}).get('audit_can_find_ssot'))
    # ⚠⚠⚥⚠▣ **卡片层不可判 ⇒ 周回顾批次【也不可判】** ——
    #   ⚠ **不许让批次悄悄变成「0 张卡」** ⇒ ⇒ **必须显式告诉下游**
    fuel = (collect_adjudication_fuel(workspace, ssot, batch,
                                      batch_unresolved=bool(cards_unresolved))
            if workspace else None)
    # §5.34 回灌影响面 —— **只读**：源码推导 ＋ 只读扫卡 ＋ 只读读库，不执行回灌
    impact = None
    if workspace:
        impact = collect_migration_impact(workspace, cards_dir, ssot, batch,
                                          migrate_src, timeout=timeout)
    result = {
        'generated_at': _now().isoformat(timespec='seconds'),
        'cards': cards,
        # ⚠⚠⚥⚠▣ **§5.114：层状态必须明写**（⚠ **读的人不许猜**）
        'cards_layer_state': 'UNRESOLVABLE' if cards_unresolved else 'READ',
        'cards_unresolved': cards_unresolved,
        'ssot': ssot,
        'schedulers': sched,
        'ssot_path_consistency': paths,
        'receipt_chain': receipt,
        'adjudication_fuel': fuel,
        'migration_impact': impact,
        'review_types': list(REVIEW_TYPES),
        'review_batch': batch,
        'review_batch_all_types': batch_all,
        'summary': {
            'visible_cards': md_count,
            'unique_ids': len(md_ids),
            'duplicate_ids': len(duplicates),
            'duplicate_id_sample': duplicates[:5],
            'ssot_cards': db_count,
            'ssot_divergent': divergent,
            'orphans': len(orphans) if divergent else 0,
            'orphans_sample': orphans[:5],
            'missing_from_files': len(missing) if divergent else 0,
            'missing_sample': missing[:5],
            'review_cards_total': sum(review_counts.values()),
            'review_cards_by_type': review_counts,
            'type_conflicts': cards.get('type_conflicts'),
            'records_missing_type': cards.get('records_missing_type'),
            'cards_age_days': age,
            'cards_stale': stale,
            'stale_threshold_days': stale_days,
            'publish_scheduler': sched.get('publish_side'),
            'create_scheduler': sched.get('create_side'),
            'has_scheduler': sched.get('has_scheduler'),
            'audit_can_find_ssot': (paths or {}).get('audit_can_find_ssot'),
            'review_available': bool(cards.get('exists')),
            'review_cards_in_status': batch['cards_in_status'],
            'review_cards_in_scope': batch['cards_in_scope'],
            'review_excluded_by_type': batch['excluded_by_type'],
            'review_auto_enforcement_cards': batch['auto_enforcement_cards'],
            'review_cards_after_filter': batch['cards_after_enforcement_filter'],
            'review_cards_without_title': batch['cards_without_title'],
            'review_work_items': batch['work_items'],
            'review_suspected_pairs': batch['suspected_duplicate_pairs'],
            'review_work_items_if_merged': batch['work_items_if_merged'],
            'review_work_items_all_types': batch_all['work_items'],
            'review_work_items_if_merged_all_types':
                batch_all['work_items_if_merged'],
            'migration_verdict': (impact or {}).get('verdict'),
            'migration_flags': list((impact or {}).get('flags') or []),
            'migration_would_import': (impact or {}).get('would_import'),
            'migration_skipped_duplicate': (impact or {}).get(
                'skipped_duplicate_rows'),
            'migration_overwrites_existing': (impact or {}).get(
                'overwrites_existing'),
            'migration_updated_at_import_time': (impact or {}).get(
                'updated_at_all_import_time'),
            'migration_history_rows_added': (impact or {}).get(
                'history_rows_added'),
            'migration_fields_dropped': list((impact or {}).get(
                'fields_dropped') or []),
            'migration_review_reachable_after': (impact or {}).get(
                'review_batch_reachable_after'),
            'migration_review_visible_before': (impact or {}).get(
                'review_batch_visible_before'),
            'migration_review_visible_after': (impact or {}).get(
                'review_batch_visible_after'),
            'receipt_rows': (receipt or {}).get('history_rows'),
            # ⚠⚠ **「回执」不是一个数，是三个（§5.46）** ——
            #   回灌写的 `imported from v1` 行**不是裁决回执** ⇒ 只报总行数会**假绿**。
            'receipt_rows_imported': (receipt or {}).get('history_rows_imported'),
            'receipt_rows_adjudication':
                (receipt or {}).get('history_rows_adjudication'),
            'receipt_rows_signed': (receipt or {}).get('history_rows_signed'),
            'receipt_writers': len((receipt or {}).get('writers') or []),
            'receipt_writers_without_receipt':
                (receipt or {}).get('writers_without_receipt'),
            'receipt_read_sites': len((receipt or {}).get('receipt_read_sites') or []),
            'receipt_dead_readers': (receipt or {}).get('dead_readers'),
            'receipt_changed_by_written': (receipt or {}).get('changed_by_written'),
            # **链断的判据只有一个**：有写方绕过回执。
            # `changed_by` 不写只是**弱信号**（回执分不清人/机，但仍是一条回执），
            # 单独拿它判红会把「链没通」和「链通但没署名」混为一谈。
            'receipt_chain_broken':
                bool((receipt or {}).get('writers_without_receipt')),
            # ── 裁决链燃料对账（周回顾选的卡 vs 写方看得见的卡）──
            'adjudication_verdict': (fuel or {}).get('verdict'),
            'adjudication_review_cards': (fuel or {}).get('review_cards'),
            'adjudication_reachable': (fuel or {}).get('reachable_count'),
            'adjudication_unreachable': (fuel or {}).get('unreachable_count'),
            'adjudication_coverage': (fuel or {}).get('coverage'),
            'adjudication_write_db': ((fuel or {}).get('write_side') or {}).get(
                'derived_db_path'),
        },
    }
    # ⚠⚠⚥⚠▣⚠▣ **§5.114：卡片层不可判 ⇒ 【由它派生的数】全部置 `None`** ——
    #   ⚠ **绝不许折成 0**（⚠ 0 会被读成「这个仓一张卡都没有」）
    #   ⚠⚠⚥ **点名列出**（⚠ 按前缀扫 ⇒ 漏一个 = 那个数就在说谎）
    if cards_unresolved:
        for _key in CARDS_DERIVED_SUMMARY_KEYS:
            if _key in result['summary']:
                result['summary'][_key] = None
        for _batch in ('review_batch', 'review_batch_all_types'):
            _b = result.get(_batch) or {}
            for _key in CARDS_DERIVED_BATCH_KEYS:
                if _key in _b:
                    _b[_key] = None
    return result


def render(data):
    s = data['summary']
    c = data['cards']
    ss = data['ssot']
    lines = []
    lines.append('卡片记录现状（只读 · 实测）—— A3 主环（周回顾）的燃料')
    # ⚠⚠⚥⚠▣ **§5.114：渲染不许把「不可判」说成「一致」或「0 天前」**
    undecidable = s.get('cards_layer_state') == 'UNRESOLVABLE'
    lines.append(f"  卡片目录 {c['cards_dir']} 存在={c['exists']}")
    if undecidable:
        lines.append('  ⚠⚠ **卡片层不可判** —— 下面凡是「卡片派生的数」都是 **未知**'
                     '（⚠ 不是 0）')
        lines.append(f"  可见卡片（md）: **不可判**  唯一 id **不可判**"
                     f"  最新 mtime **不可判**")
    else:
        lines.append(f"  可见卡片（md）: {s['visible_cards']} 张"
                     f"  唯一 id {s['unique_ids']}"
                     f"  最新 mtime {c.get('newest_mtime')}"
                     f"  （{(s['cards_age_days'] or 0):.0f} 天前）")
    if s['duplicate_ids']:
        lines.append(f"    ⚠ {s['duplicate_ids']} 个 id 重复（身份不唯一）: "
                     f"{', '.join(s['duplicate_id_sample'])}")
    if c.get('ids_missing_frontmatter'):
        lines.append(f"    ⚠ {c['ids_missing_frontmatter']} 张卡没有可解析的 id")
    if c.get('by_type'):
        lines.append('    ' + '  '.join(f"{k}={v}" for k, v in sorted(c['by_type'].items())))
    if c.get('type_conflicts'):
        lines.append(f"    ⚠ {c['type_conflicts']} 张卡的目录与 frontmatter `type` "
                     f"不一致（`_manual/` 是**来源标记**不是类型 → 按 frontmatter 回落）")
    if c.get('records_missing_type'):
        lines.append(f"    ⚠ {c['records_missing_type']} 张卡**没有 type 字段**"
                     f"（只能按目录判定类型）")
    if c.get('status_counts'):
        lines.append('    status: ' + '  '.join(
            f"{k}={v}" for k, v in sorted(c['status_counts'].items(), key=lambda kv: -kv[1])))
    _rv_total = s['review_cards_total']
    _rv_by_type = s['review_cards_by_type']
    lines.append(f"  周回顾三类（{'/'.join(data['review_types'])}）: "
                 f"{'**不可判**' if _rv_total is None else _rv_total} 张"
                 f"  {'**不可判**' if _rv_by_type is None else _rv_by_type}")
    lines.append(f"  SSOT 库 {ss['db_path']}")
    lines.append(f"    存在={ss['exists']}  行数={ss['rows']}  历史={ss['history_rows']}"
                 f"  mtime {ss.get('mtime')}")
    if ss.get('by_type'):
        lines.append('    by type: ' + '  '.join(
            f"{k}={v}" for k, v in sorted(ss['by_type'].items())))
    if s['ssot_divergent']:
        lines.append(f"  ⚠ **SSOT 分叉**：可见 {s['visible_cards']} 张，SSOT 只有 "
                     f"{s['ssot_cards']} 行 → **{s['orphans']} 张孤儿记录**"
                     f"（SSOT 里有但文件里没有的：{s['missing_from_files']} 张）")
        lines.append("    （卡片头自报「SSOT 在 data/cards/cards.db」，但那些卡已不在库里）")
        lines.append("    修复杠杆：`omo_cards_migrate.py` 的 `cmd_migrate` 可把 v1 "
                     "CARDS/*.md 导入 SQLite —— **那是写 SSOT，需你点头**")
    elif undecidable:
        # ⚠⚠⚥⚠▣ **⚠ 这里原本会说「✓ 一致」** ⇒ ⇒ **那是假绿**
        lines.append("  ⚠ **卡片层不可判 ⇒ 可见记录与 SSOT 是否一致【不可判】**")
    else:
        lines.append("  ✓ 可见记录与 SSOT 一致")
    if s['cards_stale']:
        lines.append(f"  ⚠ 可见记录已 {s['cards_age_days']:.0f} 天没有新增"
                     f"（阈值 {s['stale_threshold_days']} 天）—— 卡片系统产出侧可能已停")
    lines.append('  产出链调度（发布侧 = DB→视图；创建侧 = 事件/检查→DB）:')
    lines.append(f"    发布侧调度: {s['publish_scheduler'] or '无'}")
    lines.append(f"    创建侧调度: {s['create_scheduler'] or '无'}")
    if not s['has_scheduler']:
        lines.append('    ⚠ **两侧都没有调度** —— 卡片产出链不会自己更新，'
                     '主环的燃料只能靠人手触发')
    b = data.get('review_batch') or {}
    if b:
        types = b.get('review_types')
        scope_txt = '/'.join(types) if types else '不限'
        lines.append(f"  周回顾首批（status ∈ {'/'.join(b['review_statuses'])}"
                     f" · 卡片目录 ∈ {scope_txt}）:")
        lines.append(f"    状态集合内 "
                     f"{'**不可判**' if b.get('cards_in_status') is None else b['cards_in_status']}"
                     f" 张卡")
        if b.get('excluded_by_type'):
            lines.append('      类型范围外剔除: ' + '  '.join(
                f'{k}={v}' for k, v in sorted(b['excluded_by_type'].items())))
        lines.append(f"      → 类型范围内 {b['cards_in_scope']} 张"
                     f" → 剔除自动违规债 {b['auto_enforcement_cards']} 张"
                     f" → 剩 {b['cards_after_enforcement_filter']} 张")
        if b.get('cards_without_title'):
            lines.append(f"      ⚠ {b['cards_without_title']} 张卡没有可归一化的标题，"
                         f"**未计入工作项**（不静默丢）")
        lines.append(f"      标题完全相同归并后 = {b['work_items']} 件事；"
                     f"另有 {b['suspected_duplicate_pairs']} 对**疑似同项**"
                     f"（合并后约 **{b['work_items_if_merged']} 件事**）")
        for g in b.get('suspected_groups') or []:
            lines.append(f"        · {g['cards']} 张疑似同一件事: "
                         + ' / '.join(t[:30] for t in g['titles']))
        ba = data.get('review_batch_all_types') or {}
        if ba and types:
            lines.append(f"    对照口径（不限卡片目录）: {ba['cards_in_status']} 张卡 → "
                         f"{ba['work_items']} 件事 → 合并后约 "
                         f"{ba['work_items_if_merged']} 件事")
            lines.append('      （两个口径的差 = 类型范围这道滤网剔掉的东西；'
                         '只报一个口径会让人以为「事情就这么几件」）')
    pc = data.get('ssot_path_consistency') or {}
    if pc.get('declared_ssot'):
        lines.append(f"    代码声明的 SSOT: {pc.get('declared_ssot')}")
        lines.append(f"    审计候选路径: {len(pc.get('audit_candidate_paths') or [])} 条")
        if pc.get('audit_can_find_ssot') is False:
            lines.append('    ⚠ **审计工具的候选路径里没有真正的 SSOT** —— '
                         '卡片审计永远只能报「找不到库」，从未真正审计过')
    mi = data.get('migration_impact') or {}
    if mi:
        bh = mi.get('behavior') or {}
        sc = mi.get('scan') or {}
        lines.append(f"  回灌影响面（§5.34 · **只读推导，不执行回灌**）: "
                     f"**{mi.get('verdict')}** —— {mi.get('detail')}")
        lines.append(f"    回灌器源码: {bh.get('source')}"
                     f"{'' if bh.get('source_present') else '（**读不到 ⇒ 不可判**）'}")
        lines.append(f"    扫卡（按回灌器自己的遍历）: md {sc.get('total_md')} 个 → "
                     f"README 跳过 {sc.get('skipped_readme')} · 无 frontmatter "
                     f"{sc.get('no_frontmatter')} · 无 id {sc.get('no_id')} · "
                     f"有 id {sc.get('with_id')}")
        lines.append(f"    冲突键 = `{bh.get('conflict_key')}`（**只按这一个键判重**）"
                     f" · 与现有 {mi.get('ssot_rows')} 行 id 交集 = "
                     f"{len(mi.get('id_intersection') or [])}"
                     f"{'（**会覆盖**）' if mi.get('overwrites_existing') else '（纯新增）'}")
        lines.append(f"    实际会导入 **{mi.get('would_import')}** 张"
                     f"（重复 id 跳过 {mi.get('skipped_duplicate_rows')} 行）")
        if mi.get('updated_at_all_import_time'):
            lines.append('    ⚠ **`updated_at` 写成「导入时刻」** —— 回灌后所有卡'
                         '看起来都是新的，实际是陈旧卡（**假新鲜**）')
        if mi.get('history_rows_added'):
            lines.append(f"    ⚠ **`card_history` 会 +{mi.get('history_rows_added')} 行**，"
                         f"note 全是 `{mi.get('history_note')}` —— "
                         f"**批量导入不是裁决回执**（假绿）")
        if mi.get('fields_dropped'):
            lines.append(f"    ⚠ **被丢掉的 frontmatter 字段**: "
                         f"{'、'.join(mi.get('fields_dropped') or [])}"
                         f"（回灌器不写这些列）")
        if mi.get('review_batch_reachable_after') is not None:
            lines.append(f"    周回顾批次裁决可达: **回灌前 "
                         f"{mi.get('review_batch_visible_before')} 张可见 → 回灌后 "
                         f"{mi.get('review_batch_visible_after')} 张可见**"
                         f"（{'可裁决' if mi.get('review_batch_reachable_after') else '仍不可达'}）")
    rc = data.get('receipt_chain') or {}
    if rc:
        lines.append('  回执链（周回顾裁决的「可机读回执」，四处都要通）:')
        lines.append(f"    回执表 `card_history` 总行数 = {rc.get('history_rows')}"
                     f"  列 = {rc.get('changed_by_column') and '含 changed_by' or '无 changed_by'}")
        # ⚠⚠ **拆开报（§5.46）** —— 只报总行数会让「回灌产生的导入行」冒充「裁决回执」⇒ 假绿。
        lines.append(f"      其中 **导入行 `imported from v1` = {rc.get('history_rows_imported')}**"
                     f"（**不是裁决回执**）"
                     f" · **真正的裁决回执 = {rc.get('history_rows_adjudication')}**"
                     f" · **署了名的（`changed_by` 非空）= {rc.get('history_rows_signed')}**")
        notes = rc.get('history_notes') or {}
        if notes:
            lines.append('      note 分布: '
                         + ' · '.join(f'`{k}`×{v}' for k, v in
                                     sorted(notes.items(), key=lambda kv: -kv[1])[:6]))
        lines.append(f"    写方 {len(rc.get('writers') or [])} 处 → "
                     f"**{rc.get('writers_without_receipt')} 处绕过回执**"
                     f"（直接 INSERT INTO cards，不写 card_history）")
        for w in rc.get('writers') or []:
            flag = '✓ 记回执' if w['records_receipt'] else '✗ **绕过回执**'
            lines.append(f"      {flag}  {w['file']}:"
                         + ','.join(str(x) for x in w['insert_lines']))
        lines.append(f"    读方 {len(rc.get('receipt_read_sites') or [])} 处"
                     f"（其中 {rc.get('dead_readers')} 处是**死读方**）")
        if not rc.get('changed_by_written'):
            lines.append('    ⚠ **`changed_by` 从来没被写入过** —— '
                         '回执分不清「人的周回顾裁决」与「自动执行」')
    af = data.get('adjudication_fuel')
    if af:
        w = af.get('write_side') or {}
        lines.append('  裁决链燃料对账（周回顾选的卡，裁决写方看得见几张）:')
        lines.append(f"    周回顾批次 {af.get('review_cards')} 张卡（md 视图）"
                     f"  vs  写方库里 {af.get('ssot_cards')} 张（SQLite SSOT）")
        lines.append(f"    写方库路径（源码推导）: {w.get('derived_db_path')}")
        lines.append(f"    写方对不在库里的卡: {w.get('missing_card_behavior')}")
        lines.append(f"    写方看到的卡 id: {af.get('ssot_card_ids')}")
        lines.append(f"    ⇒ 判定 {af.get('verdict')}  —— 可见 {af.get('reachable_count')}"
                     f" / 不可见 {af.get('unreachable_count')}"
                     f"（覆盖率 {af.get('coverage')}）")
        lines.append(f"      {af.get('detail')}")
        if af.get('verdict') == VERDICT_UNREACHABLE:
            lines.append('    ⚠ **周回顾选出来的卡，裁决写方一张也看不到** —— '
                         '裁决这一步现在**必然失败**（`Card not found` ⇒ 返回 1）')
    lines.extend(_dvm.render_declared_section(data.get('declared_vs_measured'),
        '方案声明 vs 本机读数（§5.85）'))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description='卡片记录只读探针')
    ap.add_argument('--cards-dir', default=DEFAULT_CARDS_DIR)
    ap.add_argument('--ssot-db', default=DEFAULT_SSOT_DB)
    ap.add_argument('--max-stale-days', type=int, default=DEFAULT_STALE_DAYS)
    ap.add_argument('--workspace', default=DEFAULT_WORKSPACE,
                    help='omo 工作区根（用于查调度与 SSOT 路径声明）')
    ap.add_argument('--review-statuses', default=','.join(REVIEW_STATUSES),
                    help='周回顾首批的状态集合（逗号分隔）')
    ap.add_argument('--review-types', default=','.join(REVIEW_TYPES),
                    help='周回顾首批的**卡片目录**集合（逗号分隔）；all = 不限')
    ap.add_argument('--dedup-min-chars', type=int, default=DEFAULT_DEDUP_MIN_CHARS,
                    help='疑似同项的公共子串阈值（默认 6）')
    ap.add_argument('--dedup-min-coverage', type=float,
                    default=DEFAULT_DEDUP_MIN_COVERAGE,
                    help='公共子串须占较短标题的最小比例（默认 0.5）')
    ap.add_argument('--crontab-file', default=None,
                    help='读这个文件代替 `crontab -l`（便于复核备份或做门禁测试）')
    ap.add_argument('--agents-dir', default=None,
                    help='读这个目录代替 ~/Library/LaunchAgents（便于复核与测试）')
    ap.add_argument('--migrate-src', default=None,
                    help='回灌器源码路径（默认从 workspace 推导；只读解析，不执行）')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--fail-on-ssot-divergence', action='store_true')
    ap.add_argument('--fail-on-stale', action='store_true')
    ap.add_argument('--fail-on-no-scheduler', action='store_true',
                    help='产出链两侧都没有调度时退出码 4')
    ap.add_argument('--fail-on-empty-review', action='store_true',
                    help='周回顾首批读不到 / 真的是 0 件事时退出码 5')
    ap.add_argument('--fail-on-broken-receipt', action='store_true',
                    help='回执链断（有写方绕过回执 / changed_by 从未写入）时退出码 6')
    ap.add_argument('--fail-on-declaration-drift', action='store_true',
                    help='本机专属声明漂移时退出码 7')
    # ⚠⚠⚥⚠▣ **§5.114：外部读超时可注入**（⚠ **每台机器可各自调**）
    ap.add_argument('--read-timeout', type=float, default=DEFAULT_READ_TIMEOUT,
                    help='⚠ 外部读的超时（秒）—— ⚠ 挂住 ⇒ 卡片层【不可判】'
                         '（⚠ 不是 0 张卡）')
    ap.add_argument('--fail-on-undecidable', action='store_true',
                    help='卡片层不可判（挂住/读不到）时退出码 8（§5.114 的 opt-in 闸）')
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：方案文档路径【可注入】** ——
    #   ⚠ **默认指向本仓的方案文档**（§5.84 的唯一真源）
    #   ⇒ ⇒ ✅ **可注入 ⇒ CI hermetic**（合成夹具不用碰真文档）
    ap.add_argument('--plan-doc', default=None,
                    help='方案文档路径（默认本仓 docs/2026-10-22-GLOBAL-ITERATION-PLAN.md）')
    args = ap.parse_args(argv)

    cards_dir = os.path.abspath(os.path.expanduser(args.cards_dir))
    db_path = os.path.abspath(os.path.expanduser(args.ssot_db))

    crontab_output = None
    if args.crontab_file:
        crontab_output = _read_text(args.crontab_file) or ''
    review_statuses = tuple(x.strip() for x in args.review_statuses.split(',')
                            if x.strip())
    if not review_statuses:
        print("--review-statuses 不能为空", file=sys.stderr)
        return 1
    if args.review_types.strip().lower() == 'all':
        review_types = None
    else:
        review_types = tuple(x.strip() for x in args.review_types.split(',')
                             if x.strip())
        if not review_types:
            print("--review-types 不能为空（不限类型请用 all）", file=sys.stderr)
            return 1
    data = collect(cards_dir, db_path, args.max_stale_days, args.workspace,
                   crontab_output, args.agents_dir, review_statuses,
                   review_types, args.dedup_min_chars, args.dedup_min_coverage,
                   args.migrate_src, timeout=args.read_timeout)
    # ⚠⚠⚠ **读数必须自带出处**（§5.62）：测量时刻 + 机器身份。
    plan_doc = os.path.abspath(os.path.expanduser(
        args.plan_doc or _dvm.default_plan_path()))
    data['provenance'] = provenance()
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：第 14 面（「方案声明 vs 本机读数」）接上本探针** ——
    #   ⚠ **比较逻辑在共享实现里**（`scripts/_declared_vs_measured.py`）
    #   ⇒ ⇒ ⚠ **本探针只提供两样东西**：① **自己的白名单** ② **自己的读数段**
    #   ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）
    #   ⚠⚠⚥⚠⚥ **判定只进报告层，不进退出码** —— ⚠ **CI 上的读数必然与本机不同**
    #   ⇒ ⇒ ⚠ **拿它当门禁就是恒红**（§7 表头明写）
    data['declared_vs_measured'] = declared_section(data, plan_doc)

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))

    # ⚠⚠⚥⚠▣ **§5.114：不可判【优先于】一切 `--fail-on-*`** ——
    #   ⚠ **不完整的数据不许判红** ⇒ ⇒ **先说清楚「判不了」，再谈别的**
    card_layer_undecidable = data.get('cards_layer_state') == 'UNRESOLVABLE'
    if card_layer_undecidable:
        print("卡片层不可判: %s ⇒ ⇒ 卡片派生的那些数都是【未知】"
              "（⚠ 不完整的数据不许判红，也不许判绿）"
              % ((data.get('cards_unresolved') or {}).get('detail')
                 or '读不到'), file=sys.stderr)
        if args.fail_on_undecidable:
            return 8
    if args.fail_on_ssot_divergence and data['summary']['ssot_divergent']:
        s = data['summary']
        print(f"SSOT 分叉: 可见 {s['visible_cards']} 张卡片，SSOT 只有 {s['ssot_cards']} 行"
              f"（{s['orphans']} 张孤儿记录）", file=sys.stderr)
        return 2
    if args.fail_on_stale and data['summary']['cards_stale']:
        print(f"可见记录已 {data['summary']['cards_age_days']:.0f} 天没有新增",
              file=sys.stderr)
        return 3
    if args.fail_on_no_scheduler and not data['summary']['has_scheduler']:
        print("产出链无调度: 发布侧与创建侧都没有 cron/launchd 条目 —— "
              "卡片不会自己更新，主环的燃料只能靠人手触发", file=sys.stderr)
        return 4
    if args.fail_on_empty_review:
        s = data['summary']
        if card_layer_undecidable:
            # ⚠⚠⚥⚠▣ **⚠ 这里原本会判红** ⇒ ⇒ **读不到被当成了「0 件事」**
            #   ⚠ **不可判 ≠ 0** ⇒ ⇒ **不许判红**（§5.60）
            #   ⚠⚠⚥ **⚠ 而且【两处】都会判红**（⚠ 「批次读不到」＋「0 件事」）
            #   ⇒ ⇒ **两处都必须被这一条挡住** ⇒ ⇒ **不是只挡一处**
            print("周回顾批次不可判: 卡片层读不到 ⇒ **不许判红**"
                  "（⚠ 「读不到」不等于「真的是 0 件事」）", file=sys.stderr)
        elif not s.get('review_available'):
            print("周回顾批次读不到: 卡片目录不存在 —— 「读不到」不等于「真的是 0」",
                  file=sys.stderr)
            return 5
        elif not s.get('review_work_items'):
            print(f"周回顾首批 = 0 件事: status ∈ "
                  f"{'/'.join(data['review_batch']['review_statuses'])} · "
                  f"目录 ∈ "
                  f"{'/'.join(data['review_batch'].get('review_types') or ['不限'])}"
                  f" 范围内 {s['review_cards_after_filter']} 张卡 —— "
                  f"主环没有可裁决的燃料", file=sys.stderr)
            return 5
    if args.fail_on_broken_receipt:
        s = data['summary']
        if s.get('receipt_chain_broken'):
            rc = data.get('receipt_chain') or {}
            print(f"回执链断: {s.get('receipt_writers')} 个写方里 "
                  f"{s.get('receipt_writers_without_receipt')} 个绕过回执"
                  f"（直接 INSERT INTO cards）; "
                  f"card_history 只有 {s.get('receipt_rows')} 行; "
                  f"changed_by 写入={s.get('receipt_changed_by_written')} —— "
                  f"周回顾的裁决无法形成可机读回执", file=sys.stderr)
            for w in rc.get('writers') or []:
                if not w['records_receipt']:
                    print(f"    绕过回执: {w['file']}", file=sys.stderr)
            return 6
    if args.fail_on_declaration_drift and _dvm.has_local_declaration_drift(
            data.get('declared_vs_measured')):
        print('本机声明漂移: %s' % data['declared_vs_measured'].get('detail'),
              file=sys.stderr)
        return 7
    return 0



# ── §5.34「回灌影响面」：把孤儿卡导回 SSOT 会发生什么（**只读，不执行**） ──
#
# ⚠ **不执行回灌** —— 那是写 SSOT，要用户点头（#18）。
# 这一段只回答「**点头之后会发生什么**」，判据全部从**回灌器自己的源码**推导。
MIGRATE_SOURCE_RELPATH = os.path.join('projects', 'omo', 'src', 'omo',
                                      'omo_cards_migrate.py')
# 跳过分支的源码标记（**从源码文本判定，不执行**）
MIGRATE_SKIP_MARKERS = (
    ('readme', 'md_file.name == "README.md"'),
    ('no_frontmatter', 'no frontmatter'),
    ('no_id', 'no id'),
    ('already_exists', 'already exists'),
)
# 值元组里的「导入时刻」裸标记
MIGRATE_NOW_EXPR = 'now'
# 只读文件开头的上限（与 `_read_head` 的默认一致）——
# ⚠ 回灌器自己是 `read_text()`（读全文）⇒ 这个上限**与被检查的代码不一致**，
#   所以必须**报出**可能截断的文件数，而不是假装两边一样。
_HEAD_LIMIT = 4096


def _split_top_level(text):
    """按**顶层逗号**切分（嵌套括号与引号里的逗号不算）。"""
    parts, buf, depth, quote = [], [], 0, None
    for ch in text:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in '"\'':
            quote = ch
            buf.append(ch)
            continue
        if ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        if ch == ',' and depth == 0:
            parts.append(''.join(buf).strip())
            buf = []
            continue
        buf.append(ch)
    tail = ''.join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _parse_frontmatter_like_migrate(text):
    """**按回灌器自己的口径**解析 frontmatter（flat `key: value`，不剥引号）。

    ⚠ 不能直接用 `parse_frontmatter` —— 那个更精细（剥引号、跳注释），
    而**被检查的代码**用的是最朴素的 flat 解析 ⇒ **判据必须按它的口径**。
    返回 None ＝ 没有可解析的 frontmatter（**不是**「字段为空」）。
    """
    if not text.startswith('---'):
        return None
    parts = text.split('---', 2)
    if len(parts) < 3:
        return None
    fm = {}
    for raw in parts[1].strip().split('\n'):
        line = raw.strip()
        if ':' in line:
            key, _, val = line.partition(':')
            fm[key.strip()] = val.strip()
    return fm


def derive_migrate_behavior(workspace, migrate_src=None):
    """**回灌器会做什么** —— 全部从源码推导（**不写死、不执行**）。

    判据来源：`cmd_migrate` 的源码文本
      · 跳过分支（README / 无 frontmatter / 无 id / 已存在）
      · 冲突键（`SELECT <key> FROM cards WHERE <key> = ?` ⇒ **只按一个键判重**）
      · INSERT 的列清单 与 值元组（**位置一一对应** ⇒ 哪个列写的是「导入时刻」）
      · 每个列的默认值（`fm.get(key, default)`）
      · 回执那一行（`_record_history(...)` 的最后一个参数 ＝ 固定 note）
    """
    src = migrate_src or os.path.join(workspace, MIGRATE_SOURCE_RELPATH)
    out = {
        'source': src,
        'source_present': os.path.isfile(src),
        'error': None,
        'skip_reasons': {},
        'conflict_key': None,
        'columns': [],
        'values': [],
        'columns_values_aligned': None,
        'defaults': {},
        'written_keys': [],
        'read_keys': [],
        'column_keys': {},
        'import_time_columns': [],
        'frontmatter_time_columns': [],
        'history_note': None,
        'writes_history': False,
    }
    if not out['source_present']:
        out['error'] = '回灌器源码不在（读不到 ⇒ 不可判）'
        return out
    text = _read_text(src) or ''
    fn = re.search(r'^def cmd_migrate\(.*?(?=^def |\Z)', text, re.M | re.S)
    if not fn:
        out['error'] = '源码里找不到 cmd_migrate（读不懂 ⇒ 不可判）'
        return out
    block = fn.group(0)
    for name, marker in MIGRATE_SKIP_MARKERS:
        out['skip_reasons'][name] = marker in block
    sel = re.search(r'SELECT\s+(\w+)\s+FROM\s+cards\s+WHERE\s+(\w+)\s*=\s*\?',
                    block, re.I)
    if sel:
        out['conflict_key'] = sel.group(1)
    cols = re.search(r'INSERT\s+INTO\s+cards\s*\(([^)]*)\)', block, re.S)
    vals = re.search(r'VALUES\s*\([^)]*\)\s*"""\s*,\s*\((.*?)\n\s*\)\s*,',
                     block, re.S)
    if not cols or not vals:
        out['error'] = '源码里找不到 INSERT 的列/值对应（读不懂 ⇒ 不可判）'
        return out
    out['columns'] = [c.strip() for c in cols.group(1).split(',')]
    out['values'] = _split_top_level(vals.group(1))
    out['columns_values_aligned'] = len(out['columns']) == len(out['values'])
    for col, expr in zip(out['columns'], out['values']):
        # ⚠ 默认值**不一定是字符串字面量**（`fm.get("title", md_file.stem)`），
        #   也可能**没有默认值**（`fm.get("parent")`）⇒ 只认「键名」，
        #   别用「默认值是字符串」当匹配条件（第一版就栽在这儿）。
        m = re.match(r'fm\.get\(\s*"([^"]+)"', expr)
        if m:
            out['column_keys'][col] = m.group(1)
            d = re.match(r'fm\.get\(\s*"([^"]+)"\s*,\s*"([^"]*)"\s*\)$', expr)
            if d:
                out['defaults'][m.group(1)] = d.group(2)
            n = re.match(r'fm\.get\(\s*"([^"]+)"\s*,\s*now\s*\)$', expr)
            if n:
                out['frontmatter_time_columns'].append(col)
                out['defaults'].setdefault(m.group(1), MIGRATE_NOW_EXPR)
            continue
        if expr == MIGRATE_NOW_EXPR:
            out['import_time_columns'].append(col)
    # 「回灌器读了哪些 frontmatter 字段」—— **整个函数体**都要看：
    # 有些键是在 tuple **之外**读的（`tags`、`extra` 里的 severity/task_type），
    # 只扫值元组会把它们误报成「被丢弃」。
    out['read_keys'] = sorted(set(re.findall(r'fm\.get\(\s*"([^"]+)"', block)))
    out['written_keys'] = sorted(set(out['read_keys']))
    hist = re.search(r'_record_history\s*\((.*)\)\s*$', block, re.M)
    if hist:
        out['writes_history'] = True
        args = _split_top_level(hist.group(1))
        if args:
            note = args[-1].strip()
            if len(note) >= 2 and note[0] == note[-1] and note[0] in '"\'':
                out['history_note'] = note[1:-1]
    return out


def scan_cards_for_migration(cards_dir, timeout=None):
    """**有界地**按回灌器自己的遍历方式扫卡 ⇒ **(out, unresolved_detail 或 None)**。

    ⚠ **不能复用 `scan_cards`** —— 它走的是**类型目录**，
    而 `cmd_migrate` 走 `rglob` ⇒ 两个「卡数」**不是同一个口径**。
    ⚠ 只读文件**开头**（`_read_head`）—— 与回灌器的 `read_text()` 不同，
    所以**必须报出**「frontmatter 可能被截断」的文件数，而不是假装一致。

    ⚠⚠⚥⚠▣ **§5.114：同一批外部读 ⇒ 同一份有界实现**（⚠ **不许第二份拷贝**）。
    """
    status, payload = _br.call_bounded(
        os.path.abspath(__file__), 'scan_cards_for_migration_unsafe',
        [cards_dir], timeout=timeout or DEFAULT_READ_TIMEOUT)
    if status == _br.STATUS_OK and isinstance(payload, dict):
        return payload, None
    return ({'cards_dir': cards_dir, 'exists': None, 'total_md': None,
             'skipped_readme': None, 'no_frontmatter': None, 'no_id': None,
             'with_id': None, 'ids': [], 'fm_keys': [],
             'frontmatter_truncated_possible': None, 'records': [],
             'unresolved': True, 'unresolved_status': status},
            {'path': cards_dir, 'status': status,
             'detail': '⚠ **卡片目录读不到** ⇒ **回灌影响面不可判**'})


def scan_cards_for_migration_unsafe(cards_dir):
    """按**回灌器自己的遍历方式**扫卡（⚠ **跑在子进程里**）。"""
    out = {'cards_dir': cards_dir, 'exists': os.path.isdir(cards_dir),
           'total_md': 0, 'skipped_readme': 0, 'no_frontmatter': 0,
           'no_id': 0, 'with_id': 0, 'ids': [], 'fm_keys': [],
           'frontmatter_truncated_possible': 0, 'records': []}
    if not out['exists']:
        return out
    keys = set()
    for root, _dirs, files in os.walk(cards_dir):
        for fn in sorted(files):
            if not fn.endswith('.md'):
                continue
            out['total_md'] += 1
            if fn == 'README.md':
                out['skipped_readme'] += 1
                continue
            full = os.path.join(root, fn)
            text = _read_head(full)
            if text is None:
                continue
            fm = _parse_frontmatter_like_migrate(text)
            if fm is None:
                out['no_frontmatter'] += 1
                try:
                    if os.path.getsize(full) > _HEAD_LIMIT:
                        out['frontmatter_truncated_possible'] += 1
                except OSError:
                    pass
                continue
            cid = fm.get('id', '')
            if not cid:
                out['no_id'] += 1
                continue
            out['with_id'] += 1
            out['ids'].append(cid)
            keys.update(fm.keys())
            out['records'].append({'id': cid, 'type': fm.get('type', ''),
                                   'status': fm.get('status', ''),
                                   'domain': fm.get('domain', '')})
    out['fm_keys'] = sorted(keys)
    return out


def collect_migration_impact(workspace, cards_dir, ssot=None, batch=None,
                             migrate_src=None, timeout=None):
    """**回灌影响面**：把孤儿卡导回 SSOT，会发生什么。

    只读 —— 源码文本 ＋ 只读扫卡 ＋ 只读读库，**不执行回灌**。
    """
    behavior = derive_migrate_behavior(workspace, migrate_src)
    out = {
        'verdict': 'UNKNOWN', 'flags': [], 'detail': '',
        'behavior': behavior, 'scan': None, 'ssot_rows': None,
        'would_import': None, 'skipped_duplicate_rows': None,
        'skipped_already_in_ssot': None, 'id_intersection': [],
        'overwrites_existing': None,
        'post_status_counts': {}, 'post_type_counts': {},
        'post_domain_counts': {},
        'fields_dropped': [], 'updated_at_all_import_time': None,
        'history_rows_added': None, 'history_note': None,
        'review_batch_reachable_after': None,
        'review_batch_visible_before': None,
        'review_batch_visible_after': None,
        'frontmatter_truncated_possible': 0,
    }
    if behavior.get('error'):
        out['verdict'] = 'UNRESOLVABLE'
        out['detail'] = behavior['error']
        return out
    # ⚠ **回灌器行为派生出来的读数，与卡在不在无关** ⇒ 必须先算出来。
    #   早退（卡目录读不到）不该把「updated_at 会被写成导入时刻」一起吞掉。
    out['updated_at_all_import_time'] = 'updated_at' in (
        behavior.get('import_time_columns') or [])
    out['history_note'] = behavior.get('history_note')
    flags = []
    if out['updated_at_all_import_time']:
        flags.append('STALENESS_MASKED')
    if behavior.get('writes_history'):
        flags.append('HISTORY_INUNDATED')
    scan, scan_unresolved = scan_cards_for_migration(cards_dir, timeout=timeout)
    out['scan'] = scan
    out['frontmatter_truncated_possible'] = scan.get(
        'frontmatter_truncated_possible', 0)
    if scan_unresolved or not scan.get('exists'):
        out['flags'] = flags
        out['verdict'] = 'UNRESOLVABLE'
        out['detail'] = ('⚠ **卡片目录读不到（挂住或失败）** ⇒ 不可判（≠ 没有卡）'
                         if scan_unresolved else '卡片目录读不到 ⇒ 不可判（≠ 没有卡）')
        return out
    ssot = ssot or {}
    ssot_ids = set(ssot.get('ids') or [])
    out['ssot_rows'] = ssot.get('rows')
    seen, dup_rows = set(), 0
    for cid in scan['ids']:
        if cid in seen:
            dup_rows += 1
        else:
            seen.add(cid)
    existing = seen & ssot_ids
    out['id_intersection'] = sorted(existing)
    out['skipped_duplicate_rows'] = dup_rows
    out['skipped_already_in_ssot'] = len(existing)
    import_ids = seen - ssot_ids
    out['would_import'] = len(import_ids)
    out['overwrites_existing'] = bool(existing)
    defaults = behavior.get('defaults') or {}
    for field, target in (('status', 'post_status_counts'),
                           ('type', 'post_type_counts'),
                           ('domain', 'post_domain_counts')):
        counts = {}
        for rec in scan['records']:
            if rec['id'] not in import_ids:
                continue
            val = rec.get(field) or defaults.get(field) or '(无)'
            counts[val] = counts.get(val, 0) + 1
        out[target] = counts
    # 「回灌器压根没读」⇒ 这些字段**必然**丢（读了但没进列的，是另一类问题）
    read = set(behavior.get('read_keys') or [])
    out['fields_dropped'] = sorted(
        set(scan.get('fm_keys') or []) - read - {'id'})
    out['history_rows_added'] = (out['would_import']
                                 if behavior.get('writes_history') else 0)
    if batch:
        batch_ids = set()
        for item in (batch.get('items') or []):
            for card in (item.get('cards') or []):
                if card.get('id'):
                    batch_ids.add(card['id'])
        if batch_ids:
            # ⚠ **before / after 必须成对报** —— 单报「回灌后可达 = 100%」是
            #   **恒真**的（批次里的卡全是 md 里的卡，md 里的卡全会被导入）
            #   ⇒ 那个数没有信息量；有信息量的是**对比**。
            before = batch_ids & ssot_ids
            after = batch_ids & (ssot_ids | import_ids)
            out['review_batch_visible_before'] = len(before)
            out['review_batch_visible_after'] = len(after)
            out['review_batch_reachable_after'] = bool(
                batch_ids <= (ssot_ids | import_ids))
    if out['overwrites_existing']:
        flags.append('WOULD_OVERWRITE')
    if out['fields_dropped']:
        flags.append('FIELDS_DROPPED')
    if out['frontmatter_truncated_possible']:
        flags.append('HEAD_LIMIT_RISK')
    out['flags'] = flags
    out['verdict'] = 'IMPACT' if flags else 'CLEAN'
    parts = ['会导入 %d 张' % out['would_import']]
    if out['skipped_already_in_ssot']:
        parts.append('与现有 %d 行 id 冲突（会覆盖）' % out['skipped_already_in_ssot'])
    if out['updated_at_all_import_time']:
        parts.append('updated_at 写成导入时刻')
    if out['history_rows_added']:
        parts.append('card_history +%d 行（note 全是 %r）'
                     % (out['history_rows_added'], out['history_note']))
    if out['fields_dropped']:
        parts.append('丢弃字段 %s' % '、'.join(out['fields_dropped']))
    out['detail'] = '；'.join(parts)
    return out


if __name__ == '__main__':
    sys.exit(main())
