#!/usr/bin/env python3
"""知识策展候选集只读探针：把 W1 ①「选取规则」从形容词变成实测数字。

全局方案 v2 的 W1 第 ① 步写的是：

    信号源 = ~/Documents 中本周新增/变更的 N 个文件（**一个明确的选取规则，先窄后宽**）
    ⚠ 必须排除 @工作文档（单位域）
    ⚠ 先从 @学习进化 / @个人 里「本周新增 + 类型受限（docx/pdf/md）」中选，
      绝不全量跑 22 万 docx

「一个明确的选取规则」和「N」当时都**没有数字** —— 这正是本仓反复吃过的亏：
写出来的规则没人能量，所以执行时会退化成「全量跑」。

这个探针把它变成实测：

  * 一次遍历，按 **mtime 窗口**（默认同时量 7 / 14 / 30 天）× **类型限制**
    （默认 docx / pdf / md）算出每个域的候选数；
  * 域与 data_class 的判定**直接复用** `scripts/memory_layer_probe.py` 的解析函数
    —— 域注册表 `L4-DOMAIN-REGISTRY.yaml` 是唯一 SSOT，不在这里重写一遍；
  * 默认纳入集 = `public` + `internal`；`unit-restricted`（单位域）**一律排除**，
    `home-private`（家庭域）单独统计、默认不纳入（家庭资料走独立管道）；
  * **来源分层（provenance）** —— 按域内权威分层模型
    （`~/Documents/@公共/_control/DOMAIN-META-MODEL.md` §3）判定每条候选来自哪一层，
    从而回答一个决定主环生死的问题：**捞出来的候选里，有多少是管道自己的产物？**
    全是的话，主环就在自转（实测：纳入集近 14 天 **108 条候选，自指 100%，文档燃料 0**）。

**只读**：不写任何文件、不改任何配置、不移动/读取文件内容（只看路径与 mtime）、
不碰记忆面。

用法：
    python3 scripts/curation_candidates_probe.py
    python3 scripts/curation_candidates_probe.py --json
    python3 scripts/curation_candidates_probe.py --days 7 --types docx,pdf,md
    python3 scripts/curation_candidates_probe.py --exclude-layers control,facts,knowledge,transient,deliverable
    python3 scripts/curation_candidates_probe.py --fail-on-unit-exposure   # CI 用
    python3 scripts/curation_candidates_probe.py --fail-on-no-fuel         # 主环没燃料 → 退出码 4
    python3 scripts/curation_candidates_probe.py --read-timeout 30         # 外部读超时（秒）

退出码：0 = 正常；1 = 用法或输入错误；2 = `--fail-on-unit-exposure` 命中
（单位域候选出现在纳入集里）；3 = `--fail-on-self-reference` 命中（自指率超阈值）；
4 = `--fail-on-no-fuel` 命中（有候选但可策展的原始资料 = 0）；
**5 = 本层不可判**（⚠ §5.114：外部读挂住 / 读不到 ⇒ **不完整的数据不许判红** ⇒
**5 优先于一切 `--fail-on-*`** ⇒ ⚠ 不是「没问题」，是「下不了结论」）。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import memory_layer_probe as mlp  # noqa: E402  —— 复用域注册表解析，不重写

# ⚠⚠⚥⚠▣⚠▣ **§5.114：外部读必须有界** ——
#   ⚠ **实测（2026-10-27 · MBP）**：⚠ **`os.walk` 走 `~/Documents` ⇒ 永不返回**
#   ⇒ ⇒ ⚠ **探针挂住 ⇒ 那一轮读数全丢** ⇒ ⇒ ⚠ **挂住比「读不到」更糟**
#   ⇒ ⇒ ✅ **⇒ 所有可能挂住的读都关进子进程 ＋ 超时**（⚠ **共享实现，唯一一份字节**）
#   ⚠⚠⚥ **⚠ 为什么不能靠信号闹钟**：⚠ **信号处理器只在解释器拿回控制权时才跑**
#   ⇒ ⇒ ⚠ **卡在 `readdir()` 里就永远跑不到** ⇒ ⇒ ⚠ **那是假的安全感**
#   ⇒ ⇒ ⚠ **⇒ 唯一的硬边界是【进程边界】**
import _bounded_read as _br  # noqa: E402  —— §5.114 的唯一真源

# ⚠ **外部读的超时（秒）**（⚠ **可注入** ⇒ ⇒ **每台机器可各自调**）
DEFAULT_READ_TIMEOUT = 15

# ⚠⚠⚠ **读数必须自带出处**（§5.62）—— 测量时刻 + 机器身份。
#   ① `measured_from` 这个键名**只许是时间戳**（本仓一度有 4 处塞的是主机名
#      ⇒ 而文档机检把同一个键名当**日期**用 ⇒ **同名不同义**）。
#   ② `machine_id` **必须含机器区分位**（`uname().node`）——
#      只用 OS 三字段的话，mini 与 MBP 上**逐字相同** ⇒ 跨机配对会把两机认成一机。
from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源

DEFAULT_ROOT = os.path.expanduser('~/Documents')
DEFAULT_REGISTRY = os.path.join(DEFAULT_ROOT, '@公共', '_control', 'L4-DOMAIN-REGISTRY.yaml')
DEFAULT_TYPES = ('docx', 'pdf', 'md')
DEFAULT_WINDOWS = (7, 14, 30)
# 默认纳入的 data_class。单位域永远不在其中；家庭域独立管道，默认不纳入。
DEFAULT_INCLUDE = ('public', 'internal')
# 走查时跳过的隐藏目录（.git / .Trash / …）—— 只为提速，不影响域内文件计数口径
SKIP_DIR_PREFIX = ('.',)

# --------------------------------------------------------------------------
# 来源分层（provenance）
#
# 分层语义**不是这里发明的** —— 它来自域内权威模型
# `~/Documents/@公共/_control/DOMAIN-META-MODEL.md` §3：
#   §3.1 控制面 `_control/`   §3.2 事实面 `_entities/`
#   §3.3 知识面 `_knowledge/`  §3.4 资料面 `_storage/`（`inbox/` = 新到待处理）
#   §3.5 归档 `_archive/` / 活跃层 `_inbox/`；MOF 瞬时域 T = `_inbox/` `_archive/` `_generated/`
#
# 分层不是为了好看 —— 它回答一个会决定主环生死的问题：
# **捞出来的候选里，有多少是管道自己的产物？** 全是的话，主环就在自转。
# --------------------------------------------------------------------------
LAYER_CONTROL = 'control'      # _control/    —— 状态机与队列（管道自己的记账）
LAYER_FACTS = 'facts'          # _entities/   —— 事实面（派生断言）
LAYER_KNOWLEDGE = 'knowledge'  # _knowledge/  —— 知识面（已加工产物）
LAYER_TRANSIENT = 'transient'  # _generated/ _outputs/ _external/ _gates/ —— 机器输出
LAYER_DELIVERABLE = 'deliverable'  # _storage/交付区|_storage/05-交付区 —— 管道交付物
LAYER_INBOX = 'inbox'          # _storage/inbox/ _storage/01-Inbox/ _inbox/ —— 新到待处理
LAYER_MATERIAL = 'material'    # _storage/资料库/ 等 —— 资料面（原始资料）
LAYER_ARCHIVE = 'archive'      # _archive/    —— 历史归档
LAYER_WORKING = 'working'      # 域根其他（cockpit 的 CARDS/ 等）—— 工作记录

# 管道自己的产物（自指层）—— 主环若全靠这些，就是在自转
SELF_REFERENCE_LAYERS = (LAYER_CONTROL, LAYER_FACTS, LAYER_KNOWLEDGE,
                         LAYER_TRANSIENT, LAYER_DELIVERABLE)
# 文档类燃料（策展对象）
DOCUMENT_FUEL_LAYERS = (LAYER_INBOX, LAYER_MATERIAL)
# 记录类燃料（周回顾对象）
RECORD_FUEL_LAYERS = (LAYER_WORKING,)

_DELIVERABLE_DIRS = ('交付区', '05-交付区')
_INBOX_DIRS = ('inbox', '01-inbox')
_TRANSIENT_DIRS = ('_generated', '_outputs', '_external', '_gates')


def classify_provenance(parts):
    """按域内权威分层模型判定一个文件属于哪一层。

    `parts` = 相对域根的路径分段（不含文件名）。只认**第一层**目录
    （`_control/` `_knowledge/` …）与 `_storage/` 下的第二层。
    """
    if not parts:
        return LAYER_WORKING
    seg = parts[0]
    if seg == '_control':
        return LAYER_CONTROL
    if seg == '_entities':
        return LAYER_FACTS
    if seg == '_knowledge':
        return LAYER_KNOWLEDGE
    if seg == '_archive':
        return LAYER_ARCHIVE
    if seg in _TRANSIENT_DIRS:
        return LAYER_TRANSIENT
    if seg == '_inbox':
        return LAYER_INBOX
    if seg == '_storage':
        if len(parts) > 1:
            sub = parts[1]
            if sub.lower() in _INBOX_DIRS:
                return LAYER_INBOX
            if sub in _DELIVERABLE_DIRS:
                return LAYER_DELIVERABLE
        return LAYER_MATERIAL
    return LAYER_WORKING



def _now():
    return dt.datetime.now(dt.timezone.utc)


def _matches_type(name, types):
    if not types:
        return True
    lowered = name.lower()
    return any(lowered.endswith('.' + t) for t in types)


def scan_domain(domain_dir, windows, types, now_ts, timeout=None):
    """**有界地**扫一个域目录 ⇒ **(总文件数, {窗口天数: [(mtime, path, size, layer)]})**。

    ⚠⚠⚥⚠▣⚠▣ **§5.114：这一层的 `os.walk`【必须有界】** ——
    ⚠ **实测（2026-10-27 · MBP）**：⚠ **`os.walk` 走 `~/Documents` 永不返回**
    ⇒ ⇒ ⚠ **⇒ 走子进程 ＋ 超时** ⇒ ⇒ ⚠ **超时 ⇒ 那一域【不可判】**（⚠ **不是 0**）

    ⚠ **只 stat，不读内容**。类型不匹配的文件**也计数**（total_files），
    但不进任何窗口 —— 这样「类型限制砍掉了多少」看得见。

    每条候选带一个 **来源层**（provenance）—— 用来分清
    「管道自己的产物」与「真正的待策展资料」。
    """
    status, payload = _br.call_bounded(
        os.path.abspath(__file__), 'scan_domain_unsafe',
        [domain_dir, list(windows), list(types), now_ts],
        timeout=timeout or DEFAULT_READ_TIMEOUT)
    if status == _br.STATUS_OK and isinstance(payload, (list, tuple)) \
            and len(payload) == 2:
        total, matched = payload
        return int(total), {int(k): [tuple(x) for x in v]
                            for k, v in (matched or {}).items()}
    # ⚠⚠⚥ **读不到 ⇒ 不可判**（⚠ **⚠ 绝不许折成 0** —— ⚠ §5.60）
    #   ⚠ **0 会被读成「这个域一个文件都没有」** ⇒ ⇒ ⚠ **那是最贵的一种假绿**
    return None, None


def scan_domain_unsafe(domain_dir, windows, types, now_ts):
    """**实现在这里**（⚠ **跑在子进程里** ⇒ ⇒ **不许再回头调有界包装**）。

    ⚠ **只 stat，不读内容**。类型不匹配的文件**也计数**（total_files），
    但不进任何窗口 —— 这样「类型限制砍掉了多少」看得见。

    每条候选带一个 **来源层**（provenance）—— 用来分清
    「管道自己的产物」与「真正的待策展资料」。
    """
    total = 0
    matched = {int(w): [] for w in windows}
    cutoffs = {int(w): now_ts - int(w) * 86400.0 for w in windows}
    base = os.path.abspath(domain_dir)
    for root, dirs, files in os.walk(domain_dir):
        dirs[:] = [d for d in dirs if not d.startswith(SKIP_DIR_PREFIX)]
        for fn in files:
            total += 1
            if not _matches_type(fn, types):
                continue
            try:
                st = os.stat(os.path.join(root, fn))
            except OSError:
                continue
            full = os.path.join(root, fn)
            rel = os.path.relpath(os.path.abspath(full), base)
            layer = classify_provenance(os.path.dirname(rel).split(os.sep)
                                       if os.path.dirname(rel) not in ('', '.') else [])
            for w, cutoff in cutoffs.items():
                if st.st_mtime >= cutoff:
                    matched[w].append((st.st_mtime, full, st.st_size, layer))
    return total, {str(k): v for k, v in matched.items()}


def collect(root, registry, windows, types, include, timeout=None):
    """逐域采集 ⇒ **(rows, unresolved)**。

    ⚠⚠⚥⚠▣ **§5.114：「读不到」不许再【崩】** ——
      ⚠ **旧行为**：`raise SystemExit` ⇒ ⇒ **探针直接死掉** ⇒ ⇒
      ⚠ **巡检器只看到「这个探针没跑起来」** ⇒ ⇒ ⚠ **为什么坏的、坏在哪，全丢了**
      ⇒ ⇒ ✅ **⇒ 读不到 ⇒ 照常产出一份报告，把不可判的部分【说清楚】**
    """
    rows = []
    unresolved = {}
    # ⚠⚠⚥ **注册表那一读【有界】**（⚠ **它在 `~/Documents` 下 ⇒ 实测会挂**）
    status, text = _br.read_text_bounded(
        registry, timeout=timeout or DEFAULT_READ_TIMEOUT)
    if status != _br.STATUS_OK or text is None:
        # ⚠⚠⚥ **不可判**（⚠ **不是 0 · 不是「没有域」**）
        unresolved['registry'] = {
            'path': registry,
            'status': status,
            'detail': ('⚠ **注册表读不到** ⇒ **整层不可判**'
                       '（⚠ 不是「没有域」）'),
        }
        return rows, unresolved

    now_ts = time.time()
    for entry in mlp.parse_domain_registry(text):
        domain_dir = mlp.resolve_domain_dir(registry, entry.get('path'))
        data_class = mlp.classify_domain(entry.get('id'), entry.get('path'))
        row = {
            'id': entry.get('id'),
            'manifest_path': entry.get('path'),
            'dir': domain_dir,
            'data_class': data_class,
            'included': data_class in include,
            'exists': None,
            'total_files': None,
            'window_files': {},
            'unresolved': False,
        }
        # ⚠⚠⚥ **存在性也是有界的**（⚠ **`stat()` 也会挂**）
        kind_status, kind = _br.path_kind_bounded(
            domain_dir, timeout=timeout or DEFAULT_READ_TIMEOUT)
        if kind_status != _br.STATUS_OK or kind is None:
            row['unresolved'] = True
            unresolved[entry.get('id')] = {
                'path': domain_dir,
                'status': 'UNRESOLVABLE',
                'detail': '⚠ **落点读不到** ⇒ **这一域不可判**',
            }
            rows.append(row)
            continue
        row['exists'] = (kind == _br.PATH_DIR)
        if row['exists']:
            total, matched = scan_domain(domain_dir, windows, types, now_ts,
                                         timeout=timeout)
            if total is None:
                # ⚠⚠⚥ **这一域不可判**（⚠ **不是「0 个文件」**）
                row['unresolved'] = True
                unresolved[entry.get('id')] = {
                    'path': domain_dir,
                    'status': 'TIMEOUT',
                    'detail': ('⚠ **域内遍历超时** ⇒ **这一域不可判**'
                               '（⚠ 不是「这个域一个文件都没有」）'),
                }
            else:
                row['total_files'] = total
                row['window_files'] = {str(w): len(v)
                                       for w, v in (matched or {}).items()}
                row['_matched'] = matched
        else:
            # ⚠⚠⚥ **确定「不是目录」⇒ 确定 0 个文件**（⚠ **这不是不可判**）
            #   ⚠ **「读不到」与「确定没有」是两件事**（§5.60 家族）⇒ ⇒ 必须分开
            #   ⇒ ⇒ **这里给 0 是【事实】；上面那条路径给 None 才是【不可判】**
            row['total_files'] = 0
            row['window_files'] = {str(w): 0 for w in windows}
        rows.append(row)
    return rows, unresolved


def compute_verdict(summary, self_reference_threshold=1.0):
    """**读数必须自带判定**（§5.63）。

    ⚠⚠⚠ **只报不改判**：退出码仍由 `--fail-on-*` 决定 ⇒ 本函数**不改变任何退出码**。

    ⚠⚠⚠ **「单位域暴露」是「事实」，不是「失败」** —— 查了源码：
    `unit_exposure` 在 **`cls == 'unit-restricted'` 分支**里追加，
    而那些候选**同时被计入 `excluded_unit_by_window`** ⇒
    **边界是守住了的**（它们压根没进候选集）⇒
    把它当首要判定 ⇒ 读数看起来像「边界被突破」⇒ **误导**。
    ⇒ ⇒ **判定只报健康度**（主环自转 / 无燃料）；
    **暴露事实单列**，不混进判定。

    ⚠ **退出码是「CI 红线」，比判定更严**：
    `--fail-on-unit-exposure` 见到单位域材料就退 2（那是**审计红线**，
    不是「这一轮坏了」）⇒ ⇒ **判定与退出码口径不同，本函数写明了**。
    """
    conditions = []
    notes = []
    if summary.get('unit_exposure'):
        notes.append('UNIT_EXPOSURE')
    key = summary.get('widest_window')
    ratio = (summary.get('self_reference_ratio_by_window') or {}).get(key)
    if ratio is not None and ratio >= self_reference_threshold:
        conditions.append('SELF_REFERENCE')
    fuel = (summary.get('document_fuel_by_window') or {}).get(key, 0)
    total = (summary.get('effective_candidates_by_window') or {}).get(key, 0)
    if fuel == 0 and total > 0:
        conditions.append('NO_FUEL')
    # ⚠⚠⚥⚠▣ **§5.114：不可判 ⇒ 判定必须被【抑制】** ——
    #   ⚠ **不完整的数据不许判红，也不许判绿** ⇒ ⇒
    #   ⚠ **「半个域读到了」被读成「真的没燃料」⇒ 那是最贵的一种假红**
    #   ⇒ ⇒ **被抑制的条件另存 `verdict_suppressed`**（⚠ **信息不许丢**）
    #   ⇒ ⇒ **退出码 5（不可判）优先于一切 `--fail-on-*`**
    summary.setdefault('verdict_suppressed', [])
    if summary.get('layer_state') == 'UNRESOLVABLE':
        notes.append('UNRESOLVABLE')
        summary['verdict_suppressed'] = list(conditions)
        unres = summary.get('unresolved_domains') or []
        detail = ('⚠ **不可判**：%d 个域读不到（%s）⇒ ⇒ **判定被抑制**'
                  '（⚠ 不完整的数据不许判红，也不许判绿）⇒ ⚠ 全部计数都是【下限】'
                  % (len(unres), '、'.join(unres) or '-'))
        if conditions:
            detail += '；被抑制的条件：%s' % '、'.join(conditions)
        return 'UNRESOLVABLE', [], detail, notes
    verdict = conditions[0] if conditions else 'OK'
    detail = '、'.join(conditions) if conditions else '无异常条件'
    if notes:
        # ⚠⚠⚥ **单位域本身读不到 ⇒ 边界【无法确认】** ⇒ ⇒ **不许说「守住了」**
        unit_unresolved = bool((summary.get('unresolved_by_class') or {})
                               .get('unit-restricted'))
        if unit_unresolved:
            detail += ('（另有事实：%s —— ⚠ **单位域本身读不到 ⇒ 边界【无法确认】**，'
                       '不能说「守住了」）' % '、'.join(notes))
        else:
            detail += ('（另有事实：%s —— **边界仍守住**，它们被排除在候选集外）'
                       % '、'.join(notes))
    return verdict, conditions, detail, notes


def build_report(root, registry, windows, types, include, max_per_domain,
                 exclude_layers=(), self_reference_threshold=1.0,
                 timeout=None):
    rows, unresolved = collect(root, registry, windows, types, include,
                               timeout=timeout)
    exclude_layers = tuple(exclude_layers)
    summary = {
        'windows': list(windows),
        'types': list(types),
        'include_data_class': list(include),
        'by_data_class': {},
        'included_by_window': {},
        'excluded_unit_by_window': {},
        'excluded_home_by_window': {},
        # ⚠⚠⚥⚠▣ **§5.114：层状态**（⚠ **「不可判」不许折成 0**）
        #   ⚠ **`layer_state` = `UNRESOLVABLE` ⇒ 整层不可判** ⇒ ⇒
        #   ⚠ **判定必须被抑制**（⚠ **不完整的数据不许判红，也不许判绿**）
        'layer_state': 'UNRESOLVABLE' if unresolved else 'READ',
        'unresolved_domains': sorted(unresolved.keys()),
        'unresolved_detail': unresolved,
        'total_domains': len(rows),
        'readable_domains': sum(1 for r in rows if not r.get('unresolved')),
        # ⚠⚠⚥⚠▣ **§5.114：报一个【部分覆盖】的数，必须同时报【覆盖了多少】**
        #   ⚠ **覆盖不全的那个数自称【下限】** ⇒ ⇒
        #   ⚠ **「读不到」不许折成 0** ⇒ ⇒ **不可判的域不进任何合计**
        'counts_are_lower_bound': bool(unresolved),
        'unresolved_by_class': {},
        'candidate_coverage': {},
        'ratio_unavailable': {},
        'registry_state': ('READ' if 'registry' not in unresolved
                           else unresolved['registry'].get('status', 'UNRESOLVABLE')),
        # 下面三个「总量」= **最宽窗口**的数字。跨窗口直接相加会把同一个文件
        # 数多次（它同时落在 7 天和 30 天窗口里），那不是候选数，是重复计数。
        'total_candidates_included': 0,
        'excluded_unit_candidates': 0,
        'excluded_home_candidates': 0,
        'unit_exposure': [],
        # 来源分层：主环自不自转，看这三个数
        'provenance_by_window': {},
        'self_reference_by_window': {},
        'self_reference_ratio_by_window': {},
        'document_fuel_by_window': {},
        'record_fuel_by_window': {},
        'excluded_layers': list(exclude_layers),
        'effective_candidates_by_window': {},
        'provenance_taxonomy': (
            '~/Documents/@公共/_control/DOMAIN-META-MODEL.md §3（域内权威分层模型）'),
    }
    # ⚠⚠⚥⚠▣ **§5.114：不可判的域不许折成 0** ⇒
    #   ⚠ **每一类的合计都可能只是【下限】** ⇒ ⇒ **必须同时报「覆盖了多少」**
    unresolved_by_class = {}
    for row in rows:
        if row.get('unresolved'):
            unresolved_by_class.setdefault(row.get('data_class'), []).append(
                row.get('id'))
    summary['unresolved_by_class'] = {
        cls: sorted(ids) for cls, ids in unresolved_by_class.items()}

    # ⚠ **窗口级的桶先建好**（⚠ **全不可判时也不能少键** ⇒ ⇒ 渲染不许 KeyError）
    for w in windows:
        key = str(w)
        summary['included_by_window'][key] = 0
        summary['excluded_unit_by_window'][key] = 0
        summary['excluded_home_by_window'][key] = 0
        summary['provenance_by_window'][key] = {}
        summary['self_reference_by_window'][key] = 0
        summary['document_fuel_by_window'][key] = 0
        summary['record_fuel_by_window'][key] = 0
        summary['candidate_coverage'][key] = {
            'readable_domains': 0,
            'unresolved_domains': 0,
            'total_domains': len(rows),
            'is_lower_bound': False,
            # ⚠⚠⚥ **三个窗口合计落在【不同的域】上** ⇒ ⇒ **下限标志必须按类拆开**
            #   ⚠ **一个域不可判 ⇒ 只让【它所属那一类】的合计变成下限**
            #   ⚠ **笼统地说「都是下限」= 不精确 = 会误导人**（§5.113 推广规则 288）
            'included_domains': 0,
            'included_readable': 0,
            'included_is_lower_bound': False,
            'excluded_unit_is_lower_bound': False,
            'excluded_home_is_lower_bound': False,
        }

    for row in rows:
        matched = row.pop('_matched', {})
        counts = row.get('window_files', {})
        cls = row.get('data_class')
        # ⚠⚠⚥ **不可判的域：它的「0 个候选」是【假的】** ⇒ ⇒ **不许进任何合计**
        is_unresolved = bool(row.get('unresolved'))
        per_class = summary['by_data_class'].setdefault(
            cls, {'domains': 0, 'readable_domains': 0, 'total_files': 0,
                  'is_lower_bound': False, 'window_files': {}})
        per_class['domains'] += 1
        if is_unresolved:
            # ⚠⚠⚥ **合计是【下限】** ⇒ ⇒ **必须同时报覆盖了多少**
            per_class['is_lower_bound'] = True
        else:
            per_class['readable_domains'] += 1
            total_files = row.get('total_files')
            if total_files is not None:
                per_class['total_files'] += total_files
        for w in windows:
            key = str(w)
            cov = summary['candidate_coverage'][key]
            if is_unresolved:
                # ⚠⚠⚥ **不可判 ⇒ 这一格是【未知】，不是 0** ⇒ ⇒ 只记覆盖度
                cov['unresolved_domains'] += 1
                cov['is_lower_bound'] = True
                if row['included']:
                    cov['included_is_lower_bound'] = True
                elif cls == 'unit-restricted':
                    cov['excluded_unit_is_lower_bound'] = True
                elif cls == 'home-private':
                    cov['excluded_home_is_lower_bound'] = True
                continue
            cov['readable_domains'] += 1
            if row['included']:
                cov['included_domains'] += 1
                cov['included_readable'] += 1
            n = counts.get(key, 0) or 0
            per_class['window_files'][key] = \
                per_class['window_files'].get(key, 0) + n
            if row['included']:
                summary['included_by_window'][key] += n
                # 来源分层只统计**纳入集** —— 自指率是对主环燃料说的
                by_layer = summary['provenance_by_window'][key]
                for _m, _p, _s, layer in matched.get(w, []):
                    by_layer[layer] = by_layer.get(layer, 0) + 1
                    if layer in exclude_layers:
                        continue
                    if layer in SELF_REFERENCE_LAYERS:
                        summary['self_reference_by_window'][key] += 1
                    elif layer in DOCUMENT_FUEL_LAYERS:
                        summary['document_fuel_by_window'][key] += 1
                    elif layer in RECORD_FUEL_LAYERS:
                        summary['record_fuel_by_window'][key] += 1
            elif cls == 'unit-restricted':
                summary['excluded_unit_by_window'][key] += n
                if n:
                    summary['unit_exposure'].append(
                        {'domain': row.get('id'), 'dir': row.get('dir'), 'window_days': w,
                         'candidates': n})
            elif cls == 'home-private':
                summary['excluded_home_by_window'][key] += n

        # 候选清单：按 mtime 倒序，供人工挑选（这才是「落 inbox」的输入形态）
        if max_per_domain and matched:
            biggest = max(windows)
            items = sorted(matched.get(biggest, []), key=lambda t: t[0], reverse=True)
            row['candidates'] = [
                {'path': p, 'mtime': dt.datetime.fromtimestamp(
                    m, dt.timezone.utc).isoformat(timespec='seconds'), 'size': s,
                 'provenance': layer}
                for m, p, s, layer in items[:max_per_domain]
                if layer not in exclude_layers
            ]

    # 「先窄后宽」的依据：各窗口的候选数，配合人工每周裁决量倒推
    widest = str(max(windows))
    summary['widest_window'] = widest
    summary['total_candidates_included'] = summary['included_by_window'].get(widest, 0)
    summary['excluded_unit_candidates'] = summary['excluded_unit_by_window'].get(widest, 0)
    summary['excluded_home_candidates'] = summary['excluded_home_by_window'].get(widest, 0)

    # 自指率：候选里有多少是管道自己的产物
    for w in windows:
        key = str(w)
        total = summary['included_by_window'].get(key, 0)
        self_ref = summary['self_reference_by_window'].get(key, 0)
        # 排除层生效后，总数也要相应扣掉 —— 否则比例的分母是错的
        by_layer = summary['provenance_by_window'].get(key, {})
        dropped = sum(c for lay, c in by_layer.items() if lay in exclude_layers)
        eff_total = total - dropped
        # ⚠⚠⚥⚠▣ **§5.114：覆盖不全时，比率【不是事实】** ——
        #   ⚠ 分子分母都只是【一部分】⇒ ⇒ **报出来会被读成「真的全自指 / 全不自指」**
        #   ⇒ ⇒ **不许给一个看起来像事实的比率** ⇒ ⇒ **置空并写明原因**
        cov = summary['candidate_coverage'].get(key, {})
        summary['effective_candidates_by_window'][key] = eff_total
        # ⚠⚠⚥⚠▣ **只有【纳入集】的域不可判 ⇒ 比率才不是事实** ——
        #   ⚠ 自指率是对**纳入集**说的 ⇒ ⇒ **被排除的域读不到，不影响这个比率**
        #   ⇒ ⇒ **判据必须是 `included_is_lower_bound`，不是笼统的 `is_lower_bound`**
        #   ⇒ ⇒ **笼统判 ⇒ 会把一个本来成立的比率误杀成空**（⚠ 那也是「不敢说」）
        if cov.get('included_is_lower_bound'):
            summary['self_reference_ratio_by_window'][key] = None
            summary['ratio_unavailable'][key] = (
                '⚠ **纳入集覆盖不全**（%d/%d 个纳入域不可判）⇒ **比率不是事实** ⇒ 置空'
                % (cov.get('unresolved_domains', 0), cov.get('included_domains', 0)))
            continue
        summary['self_reference_ratio_by_window'][key] = \
            (self_ref / eff_total) if eff_total else None

    report = {
        'generated_at': _now().isoformat(timespec='seconds'),
        'root': root,
        'registry': registry,
        'data_class_taxonomy': 'docs/TASK-PROTOCOL.md §4',
        'domain_source': 'L4-DOMAIN-REGISTRY.yaml（唯一 SSOT）',
        'counting_convention': (
            '本探针的 total_files **跳过 `.` 前缀的隐藏目录**（策展候选口径 —— 隐藏目录'
            '不是策展对象）。`scripts/memory_layer_probe.py` 的 files **含**隐藏目录'
            '（入库体量口径）。同一域两处读数不同是**口径不同**，不是数据打架。'),
        'domains': rows,
        'summary': summary,
    }
    # ⚠⚠⚠ **读数必须自带判定**（§5.63）—— 此前这个探针的 JSON **只有数、没有判定**
    #   ⇒ 读的人看不出「这轮过没过」⇒ 判定必须长在读数里。
    verdict, conditions, detail, notes = compute_verdict(
        summary, self_reference_threshold)
    report['verdict'] = verdict
    report['verdict_conditions'] = conditions
    report['verdict_notes'] = notes
    report['verdict_detail'] = detail
    return report


def render(report):
    s = report['summary']
    lines = []
    lines.append('知识策展候选集（只读 · 实测）')
    lines.append(f"  根目录 {report['root']}")
    lines.append(f"  类型限制 {','.join(s['types']) or '(不限)'}   纳入 data_class "
                 f"{','.join(s['include_data_class'])}")
    lines.append('  按 mtime 窗口的候选数（纳入集内，已排除单位域与家庭域）：')
    for w in s['windows']:
        key = str(w)
        cov = s.get('candidate_coverage', {}).get(key, {})
        tail = ''
        if cov.get('included_is_lower_bound'):
            tail = ('  ← **下限**（纳入集 %s/%s 个域可读）'
                    % (cov.get('included_readable', 0), cov.get('included_domains', 0)))
        lines.append(f"    近 {w:>3} 天 → {s['included_by_window'].get(key, 0):>6} 个候选{tail}")
    lines.append('  按域：')
    for d in report['domains']:
        if d.get('unresolved'):
            lines.append(f"    · {d['id']:<16} ⚠ **不可判**（{d.get('dir')}）")
            continue
        if not d.get('exists'):
            lines.append(f"    · {d['id']:<16} 目录不存在")
            continue
        counts = ' '.join(f"{w}d={d['window_files'].get(str(w), 0)}" for w in s['windows'])
        mark = '纳入' if d['included'] else '排除'
        lines.append(f"    · {d['id']:<16} {d['data_class']:<15} {mark} "
                     f"总 {d['total_files']:>7}  {counts}")
    _cov_w = s.get('candidate_coverage', {}).get(s['widest_window'], {})
    _unit_tail = ('  ← **下限**' if _cov_w.get('excluded_unit_is_lower_bound') else '')
    _home_tail = ('  ← **下限**' if _cov_w.get('excluded_home_is_lower_bound') else '')
    lines.append(f"  最宽窗口（{s['widest_window']} 天）内被排除: 单位域 "
                 f"{s['excluded_unit_candidates']}{_unit_tail}   家庭域 "
                 f"{s['excluded_home_candidates']}{_home_tail}")
    lines.append('  来源分层（纳入集 · 按域内权威分层模型判定）:')
    for w in s['windows']:
        key = str(w)
        by_layer = s['provenance_by_window'].get(key, {})
        if not by_layer:
            continue
        ratio = s['self_reference_ratio_by_window'].get(key)
        ratio_txt = f"{ratio * 100:.0f}%" if ratio is not None else '—'
        parts = '  '.join(f"{k}={v}" for k, v in sorted(by_layer.items(), key=lambda kv: -kv[1]))
        lines.append(f"    近 {w:>3} 天 → 自指 {s['self_reference_by_window'].get(key, 0)}"
                     f"（{ratio_txt}）  文档燃料 {s['document_fuel_by_window'].get(key, 0)}"
                     f"  记录燃料 {s['record_fuel_by_window'].get(key, 0)}")
        lines.append(f"            {parts}")
        # ⚠⚠⚥ **比率置空时必须说明原因**（⚠ 「—」不许让人以为「是 0%」）
        why = (s.get('ratio_unavailable') or {}).get(key)
        if why:
            lines.append(f"            ⚠ {why}")
    fuel = s['document_fuel_by_window'].get(s['widest_window'], 0)
    # ⚠⚠⚥ **不可判时不许喊「没燃料」**（⚠ **半个域读不到 ≠ 全是自指产物**）
    if fuel == 0 and s.get('layer_state') != 'UNRESOLVABLE':
        lines.append('  ⚠ 最宽窗口内**文档燃料 = 0** —— 捞到的全是管道自己的产物，'
                     '主环会自转（先用 --exclude-layers 看去掉自指层后还剩什么）')
    lines.append('  口径: total_files 跳过 `.` 前缀隐藏目录（策展候选口径）；'
                 'W0-6 探针的 files 含隐藏目录（入库体量口径）—— 两者语义不同，不是打架')
    if s.get('unit_exposure'):
        lines.append('  ⚠ 单位域出现候选（纳入集不该有）：')
        for u in s['unit_exposure']:
            lines.append(f"    · {u['domain']} {u['window_days']}d {u['candidates']} 个")
    # ⚠⚠⚥⚠▣ **§5.114：不可判 ⇒ 必须说清楚，并说清「上面那些数只是下限」**
    if s.get('layer_state') == 'UNRESOLVABLE':
        unres = s.get('unresolved_domains') or []
        lines.append('  ⚠⚠ **本层不可判**（%s 个域读不到 / 共 %s 个）⇒ ⇒ '
                     '**上面所有计数都是【下限】**，判定已被抑制'
                     % (len(unres), s.get('total_domains', 0)))
        detail = s.get('unresolved_detail') or {}
        for did in unres:
            det = detail.get(did, {})
            lines.append(f"    · {did}：{det.get('status', '?')} —— {det.get('detail', '')}")
        if detail.get('registry'):
            det = detail['registry']
            lines.append(f"    · registry：{det.get('status', '?')} —— {det.get('detail', '')}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description='知识策展候选集只读探针')
    ap.add_argument('--root', default=DEFAULT_ROOT)
    ap.add_argument('--registry', default=None,
                    help='域注册表路径（默认 <root>/@公共/_control/L4-DOMAIN-REGISTRY.yaml）')
    ap.add_argument('--days', default=','.join(str(w) for w in DEFAULT_WINDOWS),
                    help='mtime 窗口（逗号分隔的天数）')
    ap.add_argument('--types', default=','.join(DEFAULT_TYPES),
                    help='类型限制（逗号分隔的扩展名，留空 = 不限）')
    ap.add_argument('--include-data-class', default=','.join(DEFAULT_INCLUDE))
    ap.add_argument('--max-per-domain', type=int, default=0,
                    help='每个域输出多少条候选清单（0 = 不输出）')
    ap.add_argument('--exclude-layers', default='',
                    help='按来源层排除候选（逗号分隔），如 '
                         'control,facts,knowledge,transient,deliverable')
    ap.add_argument('--fail-on-self-reference', action='store_true',
                    help='纳入集候选里「管道自己的产物」占比**达到或超过**阈值即退出码 3（CI 用）')
    ap.add_argument('--fail-on-no-fuel', action='store_true',
                    help='最宽窗口内**文档燃料 = 0**（有候选但没有可策展的原始资料）→ 退出码 4')
    ap.add_argument('--self-reference-threshold', type=float, default=1.0,
                    help='自指率阈值（0–1，默认 1.0 = 全是自指产物才判红）')
    # ⚠⚠⚥⚠▣ **§5.114：外部读的超时【可注入】**（⚠ **每台机器可各自调**）
    ap.add_argument('--read-timeout', type=float, default=DEFAULT_READ_TIMEOUT,
                    help='⚠ 外部读的超时（秒）—— ⚠ 挂住 ⇒ 该域【不可判】（⚠ 不是 0）')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--fail-on-unit-exposure', action='store_true')
    args = ap.parse_args(argv)

    root = os.path.abspath(os.path.expanduser(args.root))
    registry = os.path.abspath(os.path.expanduser(args.registry)) if args.registry else \
        os.path.join(root, '@公共', '_control', 'L4-DOMAIN-REGISTRY.yaml')
    # ⚠⚠⚥ **根目录的存在性检查也必须有界** ——
    #   ⚠ `os.path.isdir()` 会 `stat()` ⇒ ⚠ **实测（MBP）：`stat()` 秒回，
    #   ⚠ 但 `open()` / `readdir()` 永不返回** ⇒ ⇒ **统一走有界读**
    #   ⇒ ⇒ **不许在这里挂住**（⚠ 挂住 ⇒ 整轮读数全丢）
    root_status, root_kind = _br.path_kind_bounded(
        root, timeout=args.read_timeout)
    if root_status != _br.STATUS_OK:
        # ⚠ **不可判 ≠ 不存在** ⇒ ⇒ **退出码 5（不可判）**，不是 1（输入错误）
        print(f"根目录不可判: {root}（{root_status}）", file=sys.stderr)
        return 5
    if root_kind != _br.PATH_DIR:
        print(f"根目录不存在: {root}", file=sys.stderr)
        return 1

    try:
        windows = tuple(sorted({int(x) for x in args.days.split(',') if x.strip()}))
    except ValueError:
        print(f"--days 解析失败: {args.days!r}", file=sys.stderr)
        return 1
    if not windows:
        print("--days 不能为空", file=sys.stderr)
        return 1

    types = tuple(t.strip().lstrip('.').lower() for t in args.types.split(',') if t.strip())
    include = tuple(c.strip() for c in args.include_data_class.split(',') if c.strip())
    exclude_layers = tuple(c.strip() for c in args.exclude_layers.split(',') if c.strip())
    unknown_layers = [l for l in exclude_layers
                      if l not in (LAYER_CONTROL, LAYER_FACTS, LAYER_KNOWLEDGE,
                                   LAYER_TRANSIENT, LAYER_DELIVERABLE, LAYER_INBOX,
                                   LAYER_MATERIAL, LAYER_ARCHIVE, LAYER_WORKING)]
    if unknown_layers:
        print(f"--exclude-layers 含未知层: {unknown_layers}", file=sys.stderr)
        return 1

    report = build_report(root, registry, windows, types, include, args.max_per_domain,
                          exclude_layers,
                          self_reference_threshold=args.self_reference_threshold,
                          timeout=args.read_timeout)
    # ⚠⚠⚠ **读数必须自带出处**（§5.62）：测量时刻 + 机器身份。
    report['provenance'] = provenance()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(report))

    # ⚠⚠⚥⚠▣ **§5.114：不可判【优先于】一切 `--fail-on-*`** ——
    #   ⚠ **不完整的数据不许判红** ⇒ ⇒ **退出码 5**
    #   ⇒ ⇒ ⚠ **不是「没问题」，是「下不了结论」** ⇒ ⇒ 读的人必须能分开这两件事
    if report['summary'].get('layer_state') == 'UNRESOLVABLE':
        unres = report['summary'].get('unresolved_domains') or []
        detail = report['summary'].get('unresolved_detail') or {}
        if 'registry' in detail:
            # ⚠⚠⚥ **注册表读不到 ⇒ 整层不可判**（⚠ **不是「没有域」**）
            #   ⚠ **域数是 0** ⇒ ⇒ ⚠ **「0/0 个域读不到」这句话会读着别扭**
            print('本层不可判: **域注册表读不到** ⇒ ⇒ 整层不可判'
                  '（⚠ 不是「没有域」）⇒ ⇒ 判定被抑制'
                  '（⚠ 不完整的数据不许判红，也不许判绿）', file=sys.stderr)
        else:
            print('本层不可判: %d/%d 个域读不到（%s）⇒ ⇒ 判定被抑制'
                  '（⚠ 不完整的数据不许判红，也不许判绿）'
                  % (len(unres), report['summary'].get('total_domains', 0),
                     '、'.join(unres) or '-'), file=sys.stderr)
        return 5

    if args.fail_on_unit_exposure:
        exposure = report['summary']['unit_exposure']
        if exposure:
            for u in exposure:
                print(f"单位域暴露: {u['domain']} 近 {u['window_days']} 天 {u['candidates']} 个候选",
                      file=sys.stderr)
            return 2
    if args.fail_on_self_reference:
        key = report['summary']['widest_window']
        ratio = report['summary']['self_reference_ratio_by_window'].get(key)
        if ratio is not None and ratio >= args.self_reference_threshold:
            print(f"主环自指: 最宽窗口（{key} 天）纳入集候选自指率 "
                  f"{ratio * 100:.0f}% > 阈值 {args.self_reference_threshold * 100:.0f}%",
                  file=sys.stderr)
            return 3
    if args.fail_on_no_fuel:
        key = report['summary']['widest_window']
        fuel = report['summary']['document_fuel_by_window'].get(key, 0)
        total = report['summary']['effective_candidates_by_window'].get(key, 0)
        if fuel == 0 and total > 0:
            print(f"主环无燃料: 最宽窗口（{key} 天）有 {total} 个候选，"
                  f"但可策展的原始资料（文档燃料）= 0 —— 捞到的全是管道自己的产物",
                  file=sys.stderr)
            return 4
    return 0


if __name__ == '__main__':
    sys.exit(main())
