#!/usr/bin/env python3
"""目标与愿景只读探针：把「北极星 ＋ 一条闭合标志」从文字变成可判读数。

**这是 §4.8 目标与愿景角度的第一个只读探针** —— 该角度此前**一个读数都没有**
（§5.13 方案自审实测出的 4 个真缺口里的最后一个）。

§4.8 的收口动作是「**一个北极星 ＋ 一条闭合标志**」：

* **北极星** —— 沿用蓝图 §0「愿景 `VALID`，北极星与 2027-12-31 证伪条件不改」
  （本方案**不改**愿景，只改进度读数）；
* **闭合标志** —— 蓝图 §6 环 I「修订率开始有基线（S1），并在 Y2 下降」。

这两句话此前**没有任何读数能回答「今天成立吗」**。本探针做五件事：

## ① 北极星声明处对账 —— 不是「有没有写」，是「几处写得一样」

证伪条件**不是一处声明**，而是**若干处**：蓝图、3 年规划、战略索引、
收敛总纲、计量器设计、证伪基线报告 —— 每处都把同一组数字重写一遍。
探针把每一处都读一遍，抽出**三元组**（日期 / 连续周数 / 每周条数），
**互相比对**：

* **数值不一致 ⇒ 漂移**（真矛盾，判红）；
* **某处没写出某个数 ⇒ 缺口**（只报，**不判红** —— 见下方「矛盾判红、缺口不判红」）。

⚠ 本方案**只许引用、不许改写**愿景 —— 所以探针还要看**本方案自己的 §4.8**：
若方案 §4.8 写出了蓝图里没有的日期或百分比 ⇒ 方案擅自改了北极星 ⇒ 判红。

## ② 闭合标志的判据**早就有**，探针不重新发明

`BET-Y1Q4-T4-03`（2026-09-05）已经把 VISION-2029 的证伪条件做成了仪表
（`docs/superpowers/specs/2026-09-05-weekly-adoption-meter-design.md`）：

```
weekly_adoption_rate = accepted_by_principal / signals_count
status = green（accepted>=3 且连续周数>=12） / amber / red / unmeasured
```

**仪表 `bin/bc-os/weekly-value-report.py` 在**，快照链
`docs/reports/weekly-value-snapshots.jsonl` 也在。
所以本探针**不造新指标**，只回答两个问题：

* **仪表今天测得出来吗** —— 探针从**仪表源码**推导它要的表名与事件类型，
  再与**事件台账实际有的**对账（**从源码推导，不写死**，同 `agent_cell_probe`）；
* **快照链走到哪了** —— 行数、最新周、最新 `consecutive_qualifying_weeks`、新鲜度。

## ③ 「据裁决改进」这一环有没有发生过

环 I 的链是「外部信号 → inbox → 脊柱 → **署名产出** → **裁决** →
**decision_outcome** → **下周更好的建议**」。三段里最容易凭空消失的是第三段
（**据裁决改进**）。探针按 §4.8 的定义数**合格记录**：

```
合格记录 = 策展产出 ∩ 真实裁决 ∩ 据裁决改进
```

「据裁决改进」的机器判据是 `revision_diff` 非空；
「真实裁决」的机器判据是 **actor 是人**（不是 `*-auto-*`）。

⚠ **「计数为 0」之前先查「谁负责让它非 0」**（推广规则第九版）：
探针同时读**三处**记录面（scene-outcomes / value-evidence / 事件台账），
把「各面各的数字」并排报出来 —— **差集才是真缺口**（第十二版）。

## ④ bet 台账层：三轴证据矩阵 + 30 样本门槛

全台账的 `value` 轴分布（544 个 bet）＋ 唯一带 `gatekeeping.threshold_samples`
的 bet 的 `current_samples` vs 实测样本数 —— **声明≠实测**就是漂移。

## ⑤ 登记处与实物对账（第十五例）

目标 bet 的 `test_plan` / `done_note` / `source_docs` 里提到的路径，
**在实物里还在不在** —— bet 声称交付的文件被搬进归档区、场景卡路径多了一层
`v2/`，会让它的「测试计划」**永远返回 0**。

**只读**：只读文件、只读 SQLite（`mode=ro&immutable=1`，绝不生成 `-wal`/`-shm`）、
**只读源码文本**（推导仪表要什么，**不执行被扫的脚本**）、**不写任何文件**、
**不碰任何卡片正文**。

用法：
    python3 scripts/goal_vision_probe.py
    python3 scripts/goal_vision_probe.py --json
    python3 scripts/goal_vision_probe.py --fail-on-vision-drift   # 退出码 2
    python3 scripts/goal_vision_probe.py --fail-on-ledger-drift    # 退出码 3
    python3 scripts/goal_vision_probe.py --fail-on-meter-drift     # 退出码 4
    python3 scripts/goal_vision_probe.py --fail-on-claim-drift     # 退出码 5

退出码：0 = 正常；1 = 用法或输入错误；
2 = `--fail-on-vision-drift` 且北极星声明处之间数值不一致（或方案擅自改了愿景）；
3 = `--fail-on-ledger-drift` 且 bet 台账声明的样本数与实测不符；
4 = `--fail-on-meter-drift` 且闭合标志仪表与事件台账的 schema 对不上（**测不出来**）；
5 = `--fail-on-claim-drift` 且目标 bet 引用的文件在实物里不存在。
6 = `--fail-on-declaration-drift` 且本机专属的方案声明与读数不一致。

⚠ **矛盾判红、缺口不判红**：读不到（文件不存在 / 台账缺失）**不是**矛盾，
一律**只报不判红**，退出码仍是 0（CI 在没有这些文件的 runner 上必须绿）。
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import glob
import json
import os
import re
import sqlite3
import sys
from pathlib import Path
# ⚠⚠⚠ **读数必须自带出处**（§5.62）—— 测量时刻 + 机器身份。
#   ① `measured_from` 这个键名**只许是时间戳**（本仓一度有 4 处塞的是主机名
#      ⇒ 而文档机检把同一个键名当**日期**用 ⇒ **同名不同义**）。
#   ② `machine_id` **必须含机器区分位**（`uname().node`）——
#      只用 OS 三字段的话，mini 与 MBP 上**逐字相同** ⇒ 跨机配对会把两机认成一机。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源
# ⚠⚠⚥⚠⚥⚠⚥ **§5.84：声明 vs 读数的比较逻辑【不在本文件里】** ——
#   ⚠ **它在 `scripts/_declared_vs_measured.py`（共享实现，唯一一份字节）**
#   ⇒ ⇒ ⚠ **模型侧（`model_gateway_probe`）与本探针调的是同一份**
#   ⇒ ⇒ ✅ **不可能再分叉**（推广规则第二百一十版）
#   ⚠⚠⚥⚠⚥ **而「谁来读别的探针的输出」—— 答案：谁都不读**
#   ⇒ ⇒ ✅ **每个探针只读【自己】的读数** ⇒ ⇒ **没有读数总线、没有生产任务库**
import _declared_vs_measured as _dvm  # noqa: E402  —— §5.84 的唯一真源

# ⚠⚠⚥⚠⚥⚠⚥ **§5.84：声明里能出现的指标路径是【本探针的白名单】** ——
#   ⚠ **不许让文档指定任意 JSON 路径**（推广规则第二百一十九版）
#   ⇒ ⇒ **只有下面这张表里的路径可被核对**
#   ⚠⚠⚥ **键可以有多级**（``('episodes', 'canonical_chain', 'episodes_qualifying')``）
#   ⇒ ⇒ ✅ **于是「清单型判据」在探针侧先折成计数**（§5.83 的纪律）
DECLARED_METRICS = {
    # ── 署名产出 / 真实裁决 / 修订 ──
    # ⚠⚠⚥⚠⚥⚠⚥ **「真实裁决」必须用【严格判据】那个数** ——
    #   ⚠ **`closure.chain.human_adjudication` 是【自述口径】**
    #   （scene-outcomes 的 `actor` 字段**自称** human）
    #   ⇒ ⇒ ⚠⚠⚠ **实测：MBP 上自述 115 条，而通过「是人做的」四条判据的是 0 条**
    #   ⇒ ⇒ ✅ **所以这里指向 `adjudication.human_verified`**（§5.62 的权威口径）
    'closure.curation_output_count': ('closure', 'chain', 'curation_output'),
    'adjudication.human_verified_count': (
        'episodes', 'adjudication', 'human_verified'),
    'closure.revised_by_adjudication_count': (
        'closure', 'chain', 'revised_by_adjudication'),
    # ── 合格个人 episode ──
    'episodes.qualifying_count': ('episodes', 'episodes_qualifying'),
    'episodes.target_count': ('episodes', 'target'),
    'episodes.canonical_qualifying_count': (
        'episodes', 'canonical_chain', 'episodes_qualifying'),
    'episodes.canonical_total_count': (
        'episodes', 'canonical_chain', 'episodes_total'),
    # ── 北极星声明一致性 ──
    'vision.site_count': ('vision', 'site_count'),
    'vision.drift_count': ('vision', 'drift_count'),
    # ── 价值轴 / 工程轴 / 运行轴 ──
    'ledger.value_axis_accepted_count': ('ledger', 'value_axis_accepted_count'),
    'ledger.value_axis_total_count': ('ledger', 'value_axis_total_count'),
    'ledger.engineering_axis_verified_count': (
        'ledger', 'engineering_axis_verified_count'),
    'ledger.operational_axis_proven_count': (
        'ledger', 'operational_axis_proven_count'),
    # ── 闭合标志仪表可用数 ──
    'meter_census.meter_count': ('meter_census', 'meter_count'),
    'meter_census.schema_ok_count': ('meter_census', 'schema_ok_count'),
}


def _load_yaml():
    import yaml
    return yaml


def declared_section(report, plan_path=None):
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
        {'vision': report.get('vision') or {},
         'episodes': report.get('episodes') or {},
         'closure': report.get('closure') or {},
         'ledger': report.get('ledger') or {},
         'meter_census': report.get('meter_census') or {}},
        plan_path=plan_path, whitelist=DECLARED_METRICS)

DEFAULT_WORKSPACE = os.path.expanduser('~/Workspace')
DEFAULT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ── 相对 workspace 的默认路径（全部可注入，便于复跑与 CI） ──
BLUEPRINT_REL = 'docs/plans/2026-08-25-y1-value-loop-phase.md'
BET_LEDGER_REL = 'docs/plans/3y-bet-ledger.yaml'
SCENE_OUTCOMES_REL = '.omo/_knowledge/workflow-mesh/scene-outcomes.jsonl'
VALUE_EVIDENCE_REL = '.omo/_delivery/ingress/value-evidence.jsonl'
EVENT_LEDGER_REL = 'runtime/omo/event-ledger.sqlite3'
METER_SCRIPT_REL = 'bin/bc-os/weekly-value-report.py'
SNAPSHOT_LOG_REL = 'docs/reports/weekly-value-snapshots.jsonl'
# 候选仪表目录 —— §4.8 的仪表**不止一个**，探针不能只查第一个
METER_DIR_REL = 'bin/bc-os'
# 权威「本人采纳」口径的源码位置（个人 episode 的判据在这里）
PERSONAL_EPISODE_SRC_REL = 'projects/omo/src/omo/personal_episode.py'

# 北极星（证伪条件）的声明处 —— 同一组数字被重写了好几遍
DEFAULT_VISION_SITES = (
    BLUEPRINT_REL,
    'docs/STRATEGY-3YEAR-PLAN-2026H2-2029.md',
    'docs/STRATEGY-INDEX.md',
    'docs/STRATEGY-CONVERGENCE-MASTER-2026-08.md',
    'docs/superpowers/specs/2026-09-05-weekly-adoption-meter-design.md',
    'docs/reports/2026-09-05-weekly-adoption-falsification-baseline.md',
)

# ── 三元组抽取 ──
# 声明处把同一组数字重写了好几遍；只有**同句里三个数一起出现**才算一次声明。
# ⚠ 行级抽取会造假阳性（同一行里别的日期、别的周数都会被算进来）——
#   所以这里用「日期 + 连续周数 + 每周条数」必须**挨在一起**的组合式。
_VISION_KEYWORDS = (
    '证伪', 'falsif', 'VISION-2029', '愿景', '北极星', 'north-star', 'North-star',
)
_DATE_RE = re.compile(r'(20\d{2}-\d{2}-\d{2})')
# 中文语序：连续 N 周 → 每周 ≥ N 条（日期**向前**找最近的）
_WEEKS_MIN_RE = re.compile(
    r'(?:连续\s*(?P<weeks>\d+)\s*周|(?P<weeks_en>\d+)\s*consecutive\s+weeks)'
    r'(?:(?![。；\n]).){0,90}?'
    r'[≥>=]\s*(?P<min>\d+)\s*(?:条|principal-accepted|accepted)')
# 英语语序：≥N accepted → N consecutive weeks（日期**向后**找）
_MIN_WEEKS_RE = re.compile(
    r'[≥>=]\s*(?P<min>\d+)\s*(?:principal-accepted|accepted)'
    r'(?:(?![。；\n]).){0,90}?'
    r'(?P<weeks>\d+)\s*consecutive\s+weeks')
_PCT_RE = re.compile(r'(\d+(?:\.\d+)?)\s*%')
# 三元组的三个数之间的最大跨度（同句内）
_TUPLE_SPAN = 90

# ── actor 判定（三态：人 / 自动 / 未知） ──
_AUTO_ACTOR_RE = re.compile(r'auto|bot|journey-|scheduler|system', re.I)
_HUMAN_ACTOR_RE = re.compile(r'human|owner|principal|user|本人|人工', re.I)

# ── 仪表（从源码推导它要什么） ──
_METER_TABLE_RE = re.compile(r'FROM\s+([A-Za-z_][A-Za-z0-9_]*)')
_METER_TYPE_RE = re.compile(r"type\s*=\s*'([^']+)'")
_METER_VERDICT_RE = re.compile(r"verdict\s*=\s*'([^']+)'")
_METER_BINDING_RE = re.compile(r'binding\s*=\s*(\d+)')
# `WHERE type='table'` 是 sqlite_master 的**列值**，不是事件类型 —— 别当成缺事件
_SQL_LITERAL_TYPES = frozenset(('table', 'view', 'index', 'trigger'))
# 事件台账里「本人采纳」的事件类型
OUTCOME_HUMAN_EVENT = 'Outcome.Human.v1'
# 「外部信号」的事件类型前缀（仪表找的是 'signal.ingested'）
_SIGNAL_PREFIX_RE = re.compile(r'^signal', re.I)

# bet 的「测试计划」里提到的路径形态
_BET_PATH_RE = re.compile(
    r'(?:docs|bin|scripts|config|\.omo|data|runtime|reports|src)/[A-Za-z0-9_./\-]+')


def _now():
    return dt.datetime.now(dt.timezone.utc)


# ⚠⚠⚠ **让 ISO 时间解析与解释器版本无关**（§5.52）——
# Python 3.11 之前 `datetime.fromisoformat` **只认 3 位或 6 位的小数秒**
# ⇒ `'...T09:00:00.5Z'` 在 **3.9** 上**直接 ValueError**
# ⇒ **同一个探针在两台机器上给出不同的判定**（MBP 的系统 `python3` 正是 3.9）。
# ⇒ ⇒ **小数秒统一补到 6 位** ⇒ 3.9 与 3.11+ 行为一致。
_RE_FRAC = re.compile(r'\.(\d+)')


def _normalize_iso(text):
    """ISO-8601 文本 ⇒ **跨解释器版本一致**的形态（小数秒补到 6 位）。"""
    m = _RE_FRAC.search(text)
    if not m:
        return text
    return text[:m.start()] + '.' + (m.group(1) + '000000')[:6] + text[m.end():]


def _iso_week(ts):
    """ISO 周标签（`2026-W36`）；解析不了返回 None。"""
    if not ts:
        return None
    try:
        d = dt.datetime.fromisoformat(
            _normalize_iso(str(ts).replace('Z', '+00:00')))
    except (ValueError, TypeError):
        return None
    y, w, _ = d.isocalendar()
    return '%d-W%02d' % (y, w)


def _read_text(path):
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except OSError:
        return None


def _read_jsonl(path):
    rows = []
    text = _read_text(path)
    if text is None:
        return None
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def _first_match(res_list, text):
    """在多个正则里取**位置最靠前**的那个匹配（同一处出现两次也要稳定）。"""
    best = None
    for rx in res_list:
        m = rx.search(text)
        if m and (best is None or m.start() < best[1]):
            best = (m.group(1), m.start())
    return best[0] if best else None


# ── ① 北极星声明处 ──

def _nearest_date_before(text, pos):
    """在 `pos` 之前**最近**的一个日期（不跨句子）。

    ⚠ 为什么不用「取第一个日期」：一句里可能先提到别的日期
    （"2026-06-12 发布的文档里写着：若到 2027-12-31 ……"），
    取第一个会把日期配错 —— 那正是行级抽取的假阳性。
    """
    window = text[max(0, pos - _TUPLE_SPAN):pos]
    for sep in ('。', '；', '\n'):
        idx = window.rfind(sep)
        if idx != -1:
            window = window[idx + 1:]
    matches = list(_DATE_RE.finditer(window))
    return matches[-1].group(1) if matches else None


def _nearest_date_after(text, pos):
    """在 `pos` 之后**最近**的一个日期（不跨句子）。"""
    window = text[pos:pos + _TUPLE_SPAN]
    for sep in ('。', '；', '\n'):
        idx = window.find(sep)
        if idx != -1:
            window = window[:idx]
    m = _DATE_RE.search(window)
    return m.group(1) if m else None


def extract_vision_tuples(text):
    """抽出声明处写的三元组（日期, 连续周数, 每周条数）。

    只认**同句里三个数一起出现**的写法 —— 行级抽取会把同一行里
    别的日期/别的周数也算进来（假阳性），那正是本探针要避免的。
    """
    out = []
    text = text or ''
    for m in _WEEKS_MIN_RE.finditer(text):
        weeks = m.group('weeks') or m.group('weeks_en')
        mini = m.group('min')
        date = _nearest_date_before(text, m.start())
        if date and weeks and mini:
            out.append((date, str(weeks), str(mini)))
    for m in _MIN_WEEKS_RE.finditer(text):
        date = _nearest_date_after(text, m.end())
        if date and m.group('weeks') and m.group('min'):
            out.append((date, str(m.group('weeks')), str(m.group('min'))))
    # 去重但保持出现顺序
    seen = set()
    uniq = []
    for t in out:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    return uniq


def vision_lines(text):
    return [ln for ln in (text or '').splitlines()
            if any(k in ln for k in _VISION_KEYWORDS)]


def audit_vision(workspace, blueprint_rel, site_rels):
    """把每一处北极星声明读一遍，抽三元组并互相比对。"""
    sites = []
    for rel in site_rels:
        path = os.path.join(workspace, rel)
        text = _read_text(path)
        if text is None:
            sites.append({
                'site': rel, 'readable': False, 'tuples': [],
                'note': '读不到（不算矛盾，只算缺口）',
            })
            continue
        tuples = extract_vision_tuples(text)
        lines = vision_lines(text)
        sites.append({
            'site': rel, 'readable': True, 'tuples': [list(t) for t in tuples],
            'vision_lines': len(lines),
            'dates': sorted({t[0] for t in tuples}),
            'vision_line_dates': sorted({
                d for ln in lines for d in _DATE_RE.findall(ln)}),
        })

    # ── 参考面 = 蓝图；它自己必须把三个数都说清楚 ──
    ref = next((s for s in sites if s['site'] == blueprint_rel), None)
    reference = None
    if ref and ref['readable'] and ref['tuples']:
        reference = tuple(ref['tuples'][0])

    drift = []
    gaps = []
    for s in sites:
        if not s['readable']:
            gaps.append({'site': s['site'], 'kind': 'site_unreadable',
                         'detail': '声明处读不到'})
            continue
        if not s['tuples']:
            gaps.append({'site': s['site'], 'kind': 'no_complete_tuple',
                         'detail': '该处没有把「日期 + 连续周数 + 每周条数」写在同一句里'})
            continue
        if reference is None:
            gaps.append({'site': s['site'], 'kind': 'reference_missing',
                         'detail': '参考面抽不出完整三元组，无法比对'})
            continue
        uniq = sorted({tuple(t) for t in s['tuples']})
        for t in uniq:
            if t != reference:
                drift.append({
                    'site': s['site'], 'field': 'tuple',
                    'declared': list(t), 'reference': list(reference),
                    'detail': '声明处写的（%s / %s 周 / %s 条）与参考面（%s / %s 周 / %s 条）不一致' % (
                        t[0], t[1], t[2], reference[0], reference[1], reference[2]),
                })

    missing_reference_fields = []
    if reference is None:
        missing_reference_fields = ['date', 'weeks', 'min']
    return {
        'blueprint': blueprint_rel,
        'readable': bool(ref and ref['readable']),
        'reference': (list(reference) if reference else None),
        'reference_missing_fields': missing_reference_fields,
        'vision_dates': sorted({d for s in sites for d in s.get('vision_line_dates', [])}),
        'sites': sites,
        'site_count': len(sites),
        'readable_sites': sum(1 for s in sites if s['readable']),
        'drift': drift,
        # ⚠⚠⚠⚠⚥⚠⚠ **§5.84：漂移条数折成计数**（§5.83 同族：声明比的是【数】）
        'drift_count': len(drift),
        'gaps': gaps,
    }


def audit_plan_vision(plan_path, workspace, blueprint_text):
    """本方案 §4.8 只许**引用**北极星，不许**改写**它。

    判据：§4.8 的「愿景/证伪」语境行里出现的日期与百分比，
    必须在蓝图里原样出现过 —— 否则方案擅自改了北极星。
    """
    text = _read_text(plan_path)
    if text is None:
        return {'readable': False, 'section_found': False, 'drift': [],
                'note': '方案读不到（不算矛盾，只算缺口）'}
    m = re.search(r'^#{2,4}\s*4\.8\b.*$', text, re.M)
    if not m:
        return {'readable': True, 'section_found': False, 'drift': [],
                'note': '方案里找不到 §4.8 小节'}
    start = m.end()
    nxt = re.compile(r'^#{2,4}\s+\S', re.M).search(text, start)
    section = text[start:nxt.start() if nxt else len(text)]
    lines = vision_lines(section)

    bp = blueprint_text or ''
    bp_dates = set(_DATE_RE.findall(bp))
    if not bp_dates:
        # 蓝图读不到 ⇒ 没有可比对的面 —— 这是**缺口**，不是矛盾
        return {'readable': True, 'section_found': True,
                'vision_lines': len(lines), 'checked': [],
                'drift': [],
                'note': '蓝图读不到，跳过方案侧比对（缺口，不判红）'}
    drift = []
    checked = []
    for ln in lines:
        for d in _DATE_RE.findall(ln):
            checked.append({'kind': 'date', 'value': d})
            if d not in bp_dates:
                drift.append({'kind': 'date', 'value': d,
                              'detail': '方案 §4.8 用了蓝图里没有的日期 %s' % d})
        for p in _PCT_RE.findall(ln):
            checked.append({'kind': 'percent', 'value': p})
            if ('%s%%' % p) not in bp:
                drift.append({'kind': 'percent', 'value': p,
                              'detail': '方案 §4.8 用了蓝图里没有的百分比 %s%%' % p})
    return {
        'readable': True, 'section_found': True,
        'vision_lines': len(lines), 'checked': checked,
        'drift': drift, 'note': '',
    }


# ── ② 闭合标志仪表 ──

def audit_meter(meter_path, event_ledger_path):
    """从**仪表源码**推导它要的表/事件类型，再与事件台账实际有的对账。"""
    src = _read_text(meter_path)
    expected_tables = sorted({m.group(1) for m in _METER_TABLE_RE.finditer(src or '')})
    expected_types = sorted({m.group(1) for m in _METER_TYPE_RE.finditer(src or '')}
                            - _SQL_LITERAL_TYPES)
    expected_verdicts = sorted({m.group(1) for m in _METER_VERDICT_RE.finditer(src or '')})
    expected_binding = sorted({m.group(1) for m in _METER_BINDING_RE.finditer(src or '')})

    out = {
        'readable': src is not None,
        'expected_tables': expected_tables,
        'expected_event_types': expected_types,
        'expected_verdicts': expected_verdicts,
        'expected_binding_flags': expected_binding,
        'actual_tables': [],
        'missing_tables': [],
        'actual_event_types': [],
        'missing_event_types': [],
        'schema_drift': False,
        'note': '',
    }
    if src is None:
        out['note'] = '仪表源码读不到（不算矛盾，只算缺口）'
        return out

    actual_tables, actual_types = _ledger_tables_and_types(event_ledger_path)
    out['actual_tables'] = actual_tables
    out['actual_event_types'] = actual_types
    out['missing_tables'] = [t for t in expected_tables
                             if t not in actual_tables and not t.startswith('sqlite_')]
    out['missing_event_types'] = [t for t in expected_types
                                  if t not in actual_types]
    out['schema_drift'] = bool(out['missing_tables'] or out['missing_event_types'])
    if out['schema_drift']:
        out['note'] = ('仪表要的表/事件类型在事件台账里不存在 ⇒ '
                       '它永远只能报 unmeasured')
    return out


def _ledger_tables_and_types(path):
    """只读打开事件台账，取表名与事件类型分布。"""
    if not path or not os.path.exists(path):
        return [], []
    try:
        con = sqlite3.connect('file:%s?mode=ro&immutable=1' % path, uri=True)
    except sqlite3.Error:
        return [], []
    tables = []
    types = []
    try:
        tables = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        if 'event_log' in tables:
            types = [r[0] for r in con.execute(
                "SELECT event_type FROM event_log ORDER BY event_type")]
    except sqlite3.Error:
        tables, types = [], []
    finally:
        con.close()
    return tables, types


# ── ④b 仪表普查：§4.8 的仪表**不止一个** ──

def _derive_constants(src_text, names):
    """从源码里取模块级常量（字符串 / 整数）。"""
    out = {}
    for m in re.finditer(r'^\s*([A-Z][A-Z0-9_]{2,})\s*=\s*(.+?)\s*$',
                         src_text or '', re.M):
        name, raw = m.group(1), m.group(2)
        if name not in names:
            continue
        raw = raw.split('#')[0].strip().rstrip(',')
        if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in '"\'':
            out[name] = raw[1:-1]
        elif re.fullmatch(r'-?\d+', raw):
            out[name] = int(raw)
    return out


# ── 规范链（canonical chain）：「合格个人 episode」的**真正判据** ──
#
# ⚠ **legacy 事件 ≠ 规范事件**（2026-10-23 实测发现）：
#   omostation 里 `Episode.Decision.v1` / `Outcome.Human.v1` / `Evidence.LocalDraft.v1`
#   是**旧形态**；而**合格**要看**规范链 12 段**：
#   `SignalObserved` → … → `EpisodeClosed`。
#   `omo_adjudication.py` 自己写着：
#   「legacy projection cannot qualify; canonical Event Ledger EpisodeClosed required」
#
# ⚠ **判据必须从源码推导**（推广规则第二十版）：
#   · `personal_episode_helpers.py` 的 `leg_types` 列表 = **判据本身**（顺序敏感）
#   · `personal_episode.py` 的常量 = 每一段的**事件类型名**
#   ⇒ **一个事件名都不许硬编码** —— 硬编码就会把「legacy 名字」当「规范名字」。

CANONICAL_LEG_LIST_RE = re.compile(r'leg_types\s*=\s*\[(.*?)\]', re.S)
CANONICAL_LEG_NAME_RE = re.compile(r'\b(EVT_[A-Z0-9_]+)\b')


def derive_canonical_chain(workspace):
    """从源码推导**规范链的每一段**（判据的真正来源）。

    两步：
      ① `personal_episode_helpers.py` 的 `leg_types` = 段的**顺序**
      ② `personal_episode.py` 的常量 = 每段的**事件类型名**
    """
    helper_rel = os.path.join('projects', 'omo', 'src', 'omo',
                              'personal_episode_helpers.py')
    episode_rel = os.path.join('projects', 'omo', 'src', 'omo',
                               'personal_episode.py')
    helper_text = _read_text(os.path.join(workspace, helper_rel))
    episode_text = _read_text(os.path.join(workspace, episode_rel))
    out = {
        'readable': False,
        'legs': [],
        'leg_constants': [],
        'source_files': [helper_rel, episode_rel],
        'note': '',
    }
    if not helper_text:
        out['note'] = ('规范链判据源码（personal_episode_helpers.py）读不到 '
                       '⇒ **不可判**（不能用默认腿名凑）')
        return out
    m = CANONICAL_LEG_LIST_RE.search(helper_text)
    if not m:
        out['note'] = '源码里找不到 `leg_types` ⇒ **不可判**'
        return out
    const_names = CANONICAL_LEG_NAME_RE.findall(m.group(1))
    # 去重并保序
    ordered = []
    for name in const_names:
        if name not in ordered:
            ordered.append(name)
    if not episode_text:
        out['note'] = '事件名常量源码（personal_episode.py）读不到 ⇒ **不可判**'
        return out
    consts = _derive_constants(episode_text, set(ordered))
    legs = []
    missing = []
    for name in ordered:
        value = consts.get(name)
        if value is None:
            missing.append(name)
        else:
            legs.append(value)
    out['leg_constants'] = ordered
    out['legs'] = legs
    out['readable'] = bool(legs) and not missing
    if missing:
        out['note'] = ('规范链常量在源码里找不到：%s ⇒ **不可判**'
                       % ', '.join(missing))
    else:
        out['note'] = ('规范链 %d 段（顺序敏感，判据从源码推导）'
                       % len(legs))
    return out


def audit_canonical_chain(rows, chain, producer, readable=True):
    """**规范链**口径的「合格个人 episode」。

    ⚠ 与 legacy 口径**严格分开**：
    legacy 的 `Episode.Decision.v1` / `Outcome.Human.v1` / `Evidence.LocalDraft.v1`
    **不能**让 episode 合格（`omo_adjudication.py` 明写「legacy projection
    cannot qualify」）。两者都报，读者才知道差在哪。
    """
    legs = list(chain.get('legs') or [])
    legacy_names = ('Episode.Decision.v1', 'Outcome.Human.v1',
                    'Evidence.LocalDraft.v1', 'Mandate.Granted.v1')
    out = {
        'readable': bool(chain.get('readable')) and readable,
        'ledger_readable': readable,
        'legs': legs,
        'episodes_total': None,
        'episodes_qualifying': None,
        'canonical_counts': {},
        'legacy_counts': {},
        'episode_gaps': [],
        'verdict': 'UNRESOLVABLE',
        'detail': '',
    }
    if not readable:
        out['verdict'] = 'UNRESOLVABLE'
        out['detail'] = ('台账读不到 ⇒ **不可判**（读不到 ≠ 规范链为空）')
        return out
    if not chain.get('readable'):
        out['detail'] = chain.get('note') or '规范链判据不可判'
        return out
    by_episode = {}
    for r in rows:
        eid = r[3]
        if eid:
            by_episode.setdefault(eid, []).append(r)
    counts = {leg: 0 for leg in legs}
    for r in rows:
        if r[0] in counts:
            counts[r[0]] += 1
    out['canonical_counts'] = counts
    out['legacy_counts'] = {name: sum(1 for r in rows if r[0] == name)
                            for name in legacy_names
                            if any(r[0] == name for r in rows)}
    qualifying = []
    gaps = []
    for eid in sorted(by_episode, key=lambda x: str(x)):
        present = {r[0] for r in by_episode[eid]}
        missing = [leg for leg in legs if leg not in present]
        if not missing:
            qualifying.append(eid)
        else:
            gaps.append({'episode_id': eid, 'missing': missing,
                         'missing_count': len(missing)})
    out['episodes_total'] = len(by_episode)
    out['episodes_qualifying'] = len(qualifying)
    out['qualifying_episode_ids'] = qualifying
    out['episode_gaps'] = gaps
    total_canonical = sum(counts.values())
    if total_canonical == 0:
        out['verdict'] = 'CANONICAL_CHAIN_EMPTY'
        out['detail'] = ('**规范链 12 段一段都没有**（台账里只有 legacy 形态的 '
                         '`Episode.Decision.v1` / `Outcome.Human.v1` / '
                         '`Mandate.Granted.v1`）⇒ 旧事件**不能**让 episode 合格')
    elif not qualifying:
        out['verdict'] = 'NO_QUALIFYING_EPISODE'
        out['detail'] = ('规范链事件共 %d 条，但**没有一个 episode 12 段齐备**'
                         % total_canonical)
    else:
        out['verdict'] = 'HAS_QUALIFYING_EPISODE'
        out['detail'] = '**%d 个** episode 规范链齐备' % len(qualifying)
    return out


# 候选仪表的文件名特征 —— 目录里还有一堆**不是仪表**的脚本（evolution_engine 等），
# 普查它们只会制造噪声
_METER_FILE_RE = re.compile(r'(meter|value|weekly)', re.I)


def audit_meter_census(workspace, meter_dir, event_ledger_path):
    """普查**所有**候选仪表 —— 「**有几处声明**」也是读数的一部分。

    为什么必须普查：设计文档点名的仪表可能**测不出来**，
    而**没被点名**的那个反而 schema 是对的（本轮实测：4 个候选仪表里
    只有 1 个读的是真实 schema，其余 2 个要的表**从没有被写过**，
    还有 1 个根本不碰事件台账）。
    ⇒ 只查第一个 ⇒ 会得出「没有任何仪表能测」的错误结论。

    三态分类（**不是**两态）：
    * `READS_LEDGER_OK` —— 读的是真实 schema，且它要的东西都存在；
    * `SCHEMA_DRIFT` —— 要的表/事件类型在台账里**不存在**；
    * `NO_LEDGER` —— **根本不碰事件台账**（读的是别的账）⇒ 不是闭合标志的仪表。

    `reads_real_schema` 是**源码文本启发式**：源码里出现真实 schema 的
    标识符（`Outcome.Human.v1` / `event_log`）就算读的是真的。
    """
    actual_tables, actual_types = _ledger_tables_and_types(event_ledger_path)
    d = os.path.join(workspace, meter_dir)
    if not os.path.isdir(d):
        return {'readable': False, 'meters': [], 'schema_ok': [],
                'schema_drift': [], 'no_ledger': [],
                'note': '仪表目录读不到（缺口，不判红）'}
    meters = []
    for fn in sorted(os.listdir(d)):
        if not fn.endswith('.py') or not _METER_FILE_RE.search(fn):
            continue
        src = _read_text(os.path.join(d, fn))
        if src is None:
            continue
        tables = sorted({m.group(1) for m in _METER_TABLE_RE.finditer(src)})
        types = sorted({m.group(1) for m in _METER_TYPE_RE.finditer(src)}
                       - _SQL_LITERAL_TYPES)
        real_schema = ('Outcome.Human.v1' in src) or ('event_log' in src)
        missing_tables = [t for t in tables
                          if t not in actual_tables and not t.startswith('sqlite_')]
        missing_types = [t for t in types if t not in actual_types]
        if not tables and not types and not real_schema:
            verdict = 'NO_LEDGER'
        elif real_schema and not missing_tables and not missing_types:
            verdict = 'READS_LEDGER_OK'
        else:
            verdict = 'SCHEMA_DRIFT'
        meters.append({
            'meter': fn,
            'verdict': verdict,
            'reads_real_schema': real_schema,
            'expected_tables': tables,
            'expected_event_types': types,
            'missing_tables': missing_tables,
            'missing_event_types': missing_types,
            'schema_ok': verdict == 'READS_LEDGER_OK',
        })
    return {
        'readable': True,
        'dir': meter_dir,
        'meters': meters,
        'meter_count': len(meters),
        'schema_ok': [m['meter'] for m in meters if m['verdict'] == 'READS_LEDGER_OK'],
        'schema_drift': [m['meter'] for m in meters if m['verdict'] == 'SCHEMA_DRIFT'],
        'no_ledger': [m['meter'] for m in meters if m['verdict'] == 'NO_LEDGER'],
        # ⚠⚠⚠⚠⚥⚠⚠ **§5.84：清单型判据折成计数**（§5.83 同族）
        #   ⚠ **「能读真实 schema 的仪表有几个」是清单型判据** ⇒ ⇒ **折成计数**
        #   ⚠ **只在【读到了】的时候给**（不可判时不许出现 0 —— §5.83）
        'schema_ok_count': len([m for m in meters
                                if m['verdict'] == 'READS_LEDGER_OK']),
        'note': '',
    }


# ── ④c 权威采纳口径：合格个人 episode（不是「裁决事件条数」） ──

def audit_episodes(workspace, event_ledger_path, src_rel):
    """**权威**的「本人采纳」口径 ＝ **合格个人 episode**。

    ⚠ 「事件台账里有多少条 `Outcome.Human.v1`」**不是**采纳数 ——
    那是「裁决事件条数」，量的是另一个东西（推广规则第十五版）。
    权威口径来自 omostation 的 `personal_episode.py`：
    一个 episode 要**同时**有 Decision ＋ **Evidence** ＋ Outcome 才算合格。

    判据**从源码推导**（不硬编码）：producer / 事件类型常量 / 门槛
    都取自 `personal_episode.py`；源码读不到时用**带标注的默认值**。
    """
    src = _read_text(os.path.join(workspace, src_rel))
    wanted = ('PERSONAL_EPISODE_PRODUCER', 'EVT_EPISODE_DECISION',
              'EVT_EVIDENCE_LOCAL_DRAFT', 'EVT_EVIDENCE_RECORDED',
              'EVT_OUTCOME_HUMAN', 'QUALIFYING_EPISODE_TARGET')
    consts = _derive_constants(src, wanted) if src else {}
    evidence_types = sorted(v for k, v in consts.items()
                            if k.startswith('EVT_EVIDENCE'))
    out = {
        'readable': src is not None,
        'constants': consts,
        'constants_source': '源码推导' if consts else '**源码读不到，用默认值（需核）**',
        'producer': consts.get('PERSONAL_EPISODE_PRODUCER',
                               'omo-personal-episode'),
        'decision_event': consts.get('EVT_EPISODE_DECISION',
                                     'Episode.Decision.v1'),
        'outcome_event': consts.get('EVT_OUTCOME_HUMAN', 'Outcome.Human.v1'),
        'evidence_events': evidence_types or ['Evidence.LocalDraft.v1',
                                              'EvidenceRecorded.v1'],
        'target': consts.get('QUALIFYING_EPISODE_TARGET', 30),
        'decision_events': None, 'outcome_events': None,
        'evidence_events_count': None, 'mandate_events': None,
        'episodes_total': None, 'episodes_qualifying': None,
        'episode_gaps': [], 'chain_verified': None, 'note': '',
    }
    if not os.path.exists(event_ledger_path or ''):
        out['note'] = '事件台账读不到（缺口，不判红）'
        out['adjudication'] = {'readable': False, 'outcome_events': None,
                               'human_verified': None, 'machine_authored': None,
                               'human_verified_rate': None, 'reason_counts': {},
                               'items': [], 'note': '台账读不到 ⇒ 不可判（缺口，不判红）'}
        out['canonical_chain'] = audit_canonical_chain(
            [], derive_canonical_chain(workspace), out['producer'],
            readable=False)
        return out
    try:
        con = sqlite3.connect(
            'file:%s?mode=ro&immutable=1' % event_ledger_path, uri=True)
    except sqlite3.Error:
        out['note'] = '事件台账打不开（缺口，不判红）'
        out['adjudication'] = {'readable': False, 'outcome_events': None,
                               'human_verified': None, 'machine_authored': None,
                               'human_verified_rate': None, 'reason_counts': {},
                               'items': [], 'note': '台账打不开 ⇒ 不可判（缺口，不判红）'}
        out['canonical_chain'] = audit_canonical_chain(
            [], derive_canonical_chain(workspace), out['producer'],
            readable=False)
        return out
    try:
        rows = list(con.execute(
            'SELECT event_type, producer, principal_id, episode_id, occurred_at,'
            ' sequence, payload_json FROM event_log'))
    except sqlite3.Error:
        rows = []
    finally:
        con.close()

    prod = out['producer']
    mine = [r for r in rows if r[1] == prod]
    principal = None
    if mine:
        principals = [r[2] for r in mine if r[2]]
        if principals:
            principal = max(set(principals), key=principals.count)
    decisions = [r for r in mine if r[0] == out['decision_event']]
    outcomes = [r for r in mine if r[0] == out['outcome_event']]
    evidence = [r for r in rows if r[0] in out['evidence_events']]
    mandates = [r for r in rows if r[0] == 'Mandate.Granted.v1']

    episodes = {}
    for r in decisions:
        episodes.setdefault(r[3], []).append(r)
    qualifying = []
    gaps = []
    for eid in sorted(episodes, key=lambda x: str(x)):
        has_evidence = any(e[3] == eid for e in evidence)
        has_outcome = any(o[3] == eid for o in outcomes)
        if has_evidence and has_outcome:
            qualifying.append(eid)
        else:
            missing = []
            if not has_evidence:
                missing.append('evidence')
            if not has_outcome:
                missing.append('outcome')
            gaps.append({'episode_id': eid, 'missing': missing})

    out.update({
        'principal': principal,
        'decision_events': len(decisions),
        'outcome_events': len(outcomes),
        'evidence_events_count': len(evidence),
        'mandate_events': len(mandates),
        'episodes_total': len(episodes),
        'episodes_qualifying': len(qualifying),
        'qualifying_episode_ids': qualifying,
        'episode_gaps': gaps,
        'remaining_to_target': (out['target'] - len(qualifying)
                                if isinstance(out['target'], int) else None),
        'chain_verified': None,
    })
    # ── 裁决「是不是人做的」：名字写着 Human ≠ 人做的 ───────────────
    out['adjudication'] = audit_adjudication_authorship(
        rows, out['decision_event'], out['outcome_event'])
    # ── 规范链口径：legacy 事件**不能**让 episode 合格 ──────────────
    chain = derive_canonical_chain(workspace)
    out['canonical_chain'] = audit_canonical_chain(rows, chain, prod)
    out['note'] = ('链哈希完整性需 omo 环境（`uv run --project projects/omo`）'
                   '才能验 —— 探针只读 SQLite，验不了 ⇒ 标「未验」')
    return out


# ── 裁决「是不是人做的」：事件类型名写着 Human ≠ 人做的 ──────────────
#
# ⚠ `Outcome.Human.v1` 这个**事件类型名**写着「Human」，
# 但**名字是声明，不是事实**（推广规则第十二版）。
# 实测台账里那 2 条 `Outcome.Human.v1`：
#   · 一条 Decision 的 `why_now` 明写「**测试**北极星 v2 因果事件流」，
#     且 Decision→Outcome **相隔 1.62 毫秒**（人做不到），
#     载荷里却填着 `review_duration_seconds: 45.0`（**编的复核时长**）；
#   · 一条来自**自动桥** `scene-outcome-bridge`，
#     `verdict` **硬编码** `accept`、`review_duration_seconds: null`。
# ⇒ **「本人裁决」的真实计数是 0** —— 不是「三环不齐所以不算」，
#   而是**那两条本身就名不副实**。
#
# 判据（**四条全部可机检**，都能从台账行本身读出来）：
#   ① `review_duration_seconds` **有值** ⇒ 记录过一次真实复核时长
#   ② payload 里**没有自动桥标记**（`source` 字段指向机器桥）
#   ③ Decision → Outcome 的**时间差** ≥ 人类反应下限（默认 1 秒）
#   ④ Decision 的 `why_now` / `request_id` **不是测试**标记
#
# ⚠ 第 ③ 条是**启发式**（阈值可调）—— 它单独用会误判「秒回」的真人，
# 所以它只作**辅证**，① ② ④ 是硬判据。

#: 人类反应下限（秒）—— Decision 与 Outcome 之间的最短可信间隔。
HUMAN_REACTION_FLOOR_SECONDS = 1.0
#: 自动桥 / 测试的载荷标记
MACHINE_SOURCE_KEY = 'source'
TEST_MARKERS = ('测试', 'test', 'TEST')


def _parse_ts(value):
    """ISO-8601 → 时间戳（`Z` 与 `+00:00` 都要认）；读不懂 ⇒ `None`。"""
    if not value:
        return None
    text = str(value).strip()
    if text.endswith('Z'):
        text = text[:-1] + '+00:00'
    try:
        stamp = dt.datetime.fromisoformat(_normalize_iso(text))
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=dt.timezone.utc)
    return stamp


def _payload_of(raw):
    """台账行的 `payload_json` → dict（读不懂 ⇒ `{}`，**不是 None**）。"""
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        return {}
    return data if isinstance(data, dict) else {}


def audit_adjudication_authorship(rows, decision_event, outcome_event,
                                  floor_seconds=HUMAN_REACTION_FLOOR_SECONDS):
    """**逐条裁决事件**判「是不是人做的」。

    口径（**量的口径与数的来源写在同一句话里**）：
    **分母**＝台账里 `Outcome.Human.v1` 的条数；
    **分子**＝其中**通过四条判据**（有复核时长 / 无自动桥标记 /
    Decision→Outcome 间隔 ≥ 人类反应下限 / Decision 不是测试）的条数。

    ⚠ 这一段**不是**「采纳数」—— 采纳数是**合格个人 episode** 数
    （三环齐备，见 `audit_episodes`）。这一段是**采纳数的过滤网**：
    先把「名字写着 Human、实际机器写的」剔掉，再谈三环齐不齐。
    """
    out = {
        'readable': True,
        'outcome_events': 0,
        'human_verified': 0,
        'machine_authored': 0,
        'human_verified_rate': None,
        'reason_counts': {},
        'items': [],
        'floor_seconds': floor_seconds,
        'note': '',
    }
    # ── 索引：每个 episode 的 Decision 行 ─────────────────────────
    decisions = {}
    for r in rows:
        if r[0] == decision_event:
            decisions.setdefault(r[3], []).append(r)

    outcomes = [r for r in rows if r[0] == outcome_event]
    out['outcome_events'] = len(outcomes)
    if not outcomes:
        out['note'] = ('台账里没有裁决事件 ⇒ 分子分母都是 0（**是已知的 0，不是未知**）；'
                       '比率**无定义**（0/0）')
        return out

    for r in outcomes:
        eid = r[3]
        payload = _payload_of(r[6] if len(r) > 6 else None)
        reasons = []
        # ① 复核时长
        duration = payload.get('review_duration_seconds')
        if duration is None:
            reasons.append('no_review_duration')
        # ② 自动桥标记
        source = payload.get(MACHINE_SOURCE_KEY)
        if source:
            reasons.append('machine_source:%s' % source)
        # ③ Decision → Outcome 间隔
        gap = None
        dec_rows = decisions.get(eid) or []
        if dec_rows:
            d_ts = _parse_ts(dec_rows[0][4])
            o_ts = _parse_ts(r[4])
            if d_ts and o_ts:
                gap = (o_ts - d_ts).total_seconds()
                if gap < floor_seconds:
                    reasons.append('decision_outcome_gap_too_short:%.4fs' % gap)
            dec_payload = _payload_of(dec_rows[0][6] if len(dec_rows[0]) > 6 else None)
            # ④ 测试标记
            blob = ' '.join(str(dec_payload.get(k) or '')
                            for k in ('why_now', 'request_id', 'summary'))
            if any(marker in blob for marker in TEST_MARKERS):
                reasons.append('decision_marked_as_test')
        verdict = 'HUMAN_VERIFIED' if not reasons else 'NOT_HUMAN'
        if verdict == 'HUMAN_VERIFIED':
            out['human_verified'] += 1
        else:
            out['machine_authored'] += 1
        for reason in reasons:
            key = reason.split(':')[0]
            out['reason_counts'][key] = out['reason_counts'].get(key, 0) + 1
        out['items'].append({
            'episode_id': eid, 'verdict': verdict, 'reasons': reasons,
            'decision_outcome_gap_seconds': gap,
            'review_duration_seconds': duration,
            'source': source, 'verdict_field': payload.get('verdict'),
        })
    out['human_verified_rate'] = round(out['human_verified'] / float(
        out['outcome_events']), 4)
    out['note'] = ('%d 条裁决事件里，**通过「是人做的」四条判据的只有 %d 条**'
                   % (out['outcome_events'], out['human_verified']))
    return out


def audit_snapshots(path):
    """快照链：周计数的唯一持久化载体。"""
    rows = _read_jsonl(path)
    if rows is None:
        return {'readable': False, 'total': 0, 'weeks': [],
                'latest': None, 'latest_week': None,
                'consecutive_qualifying_weeks': None,
                'stale_days': None,
                'note': '快照链读不到（不算矛盾，只算缺口）'}
    weeks = []
    latest = None
    for r in rows:
        w = r.get('week_iso')
        if w:
            weeks.append(w)
        obs = r.get('observed_at')
        if obs and (latest is None or obs > (latest.get('observed_at') or '')):
            latest = r
    stale = None
    if latest and latest.get('observed_at'):
        try:
            o = dt.datetime.fromisoformat(
                _normalize_iso(str(latest['observed_at']).replace('Z', '+00:00')))
            stale = (_now() - o).days
        except (ValueError, TypeError):
            stale = None
    return {
        'readable': True, 'total': len(rows),
        'weeks': sorted(set(weeks)), 'distinct_weeks': len(set(weeks)),
        'latest': latest, 'latest_week': latest.get('week_iso') if latest else None,
        'consecutive_qualifying_weeks': (
            latest.get('consecutive_qualifying_weeks') if latest else None),
        'stale_days': stale,
        'statuses': sorted({str(r.get('status')) for r in rows}),
    }


def audit_scheduler(crontab_path, agents_dir):
    """谁负责让快照链往前走 —— 查不到就是没人负责。"""
    patterns = ('weekly-value-report', 'value-tracker', 'weekly-value-snapshot')
    hits = []
    text = _read_text(crontab_path) if crontab_path else None
    if text:
        for ln in text.splitlines():
            if any(p in ln for p in patterns):
                hits.append({'where': 'crontab', 'line': ln.strip()})
    if agents_dir and os.path.isdir(agents_dir):
        for fn in sorted(os.listdir(agents_dir)):
            fp = os.path.join(agents_dir, fn)
            if not os.path.isfile(fp):
                continue
            body = _read_text(fp) or ''
            for p in patterns:
                if p in body:
                    hits.append({'where': 'launchd:%s' % fn, 'line': p})
                    break
    return {'scheduled': bool(hits), 'hits': hits,
            'crontab_readable': text is not None}


# ── ③ 合格记录：产出 ∩ 真实裁决 ∩ 据裁决改进 ──

def classify_actor(actor):
    a = str(actor or '')
    if _AUTO_ACTOR_RE.search(a):
        return 'auto'
    if _HUMAN_ACTOR_RE.search(a):
        return 'human'
    return 'unknown'


def audit_closure(scene_outcomes_path, value_evidence_path, event_ledger_path,
                  target_scene, adjudication=None, outcome_event=None):
    """数「合格记录」与环 I 三段链。

    ⚠ `adjudication` = `audit_episodes()` 的裁决段（**严格判据**：逐条判
    「是不是人做的」）—— §5.55 起**必须**并排带进来：
    `Outcome.Human.v1` **命名空间**里有多少条，与**通过判据的有多少条**，
    是**两个数**，不并排就会把前者当成后者。

    ⚠ `outcome_event` = **源码推导**的 Outcome 事件名（§5.55）——
    原来这里写死 `Outcome.Human.v1`，而 `audit_episodes` 用的是
    `personal_episode.py` 里的常量 ⇒ **两个口径量的可能不是同一个事件类型**
    ⇒ 并排报就会得出「分子 0 / 分母 2」这种自相矛盾的话。
    ⚠ **同一个数，必须出自同一条 SQL 条件**（推广规则第九十八版）。
    """
    outcome_event = outcome_event or OUTCOME_HUMAN_EVENT
    scenes = _read_jsonl(scene_outcomes_path)
    ev = _read_jsonl(value_evidence_path)

    out = {
        'scene_outcomes_readable': scenes is not None,
        'value_evidence_readable': ev is not None,
        'event_ledger_readable': os.path.exists(event_ledger_path or ''),
        'chain': {},
        'surfaces': [],
        'adoption': {},
    }

    # ── 面 1：署名裁决（scene-outcomes） ──
    scene_surface = None
    if scenes is None:
        out['surfaces'].append({'surface': 'scene_outcomes', 'readable': False,
                                'count': None, 'role': '署名产出与裁决的原始记录'})
    else:
        by_scene = collections.Counter(r.get('scene_id') for r in scenes)
        by_actor = collections.Counter(r.get('actor') for r in scenes)
        kinds = collections.Counter(classify_actor(r.get('actor')) for r in scenes)
        revised = [r for r in scenes if (r.get('revision_diff') or '').strip()]
        weeks = collections.Counter(_iso_week(r.get('ts')) for r in scenes)
        # ⚠ §5.56：署名裁决的**配对键**（`scene_id` + `run_id`）——
        # 用来和台账里的镜像行对账：「面 1 记了 N 条，台账接住了几条」。
        scene_pairs = set(
            (r.get('scene_id'), r.get('run_id')) for r in scenes
            if r.get('scene_id') is not None and r.get('run_id') is not None)
        scene_surface = {
            'surface': 'scene_outcomes', 'readable': True, 'count': len(scenes),
            'role': '署名产出与裁决的原始记录',
            'by_scene': dict(by_scene), 'by_actor': dict(by_actor),
            'actor_kinds': dict(kinds),
            'human_adjudications': kinds.get('human', 0),
            'auto_adjudications': kinds.get('auto', 0),
            'unknown_actors': kinds.get('unknown', 0),
            'revised_records': len(revised),
            'weeks': {k: v for k, v in sorted(weeks.items()) if k},
        }
        out['surfaces'].append(scene_surface)
        out['chain'] = {
            'curation_output': len(scenes),
            'human_adjudication': kinds.get('human', 0),
            'revised_by_adjudication': len(revised),
            'qualifying_records': len([
                r for r in scenes
                if classify_actor(r.get('actor')) == 'human'
                and (r.get('revision_diff') or '').strip()]),
            'target_scene_samples': by_scene.get(target_scene, 0),
            'target_scene': target_scene,
        }
        out['_scene_pairs'] = scene_pairs

    # ── 面 2：value-evidence（自述「个人价值资格由 Event Ledger 独占」） ──
    if ev is None:
        out['surfaces'].append({'surface': 'value_evidence', 'readable': False,
                                'count': None, 'qualifying': None,
                                'role': '价值证据（自称 legacy telemetry）'})
    else:
        qual = [r for r in ev if r.get('qualifying')]
        out['surfaces'].append({
            'surface': 'value_evidence', 'readable': True, 'count': len(ev),
            'role': '价值证据（自称 legacy telemetry）',
            'qualifying': len(qual),
            'by_verdict': dict(collections.Counter(r.get('verdict') for r in ev)),
            'net_saved_positive': sum(
                1 for r in ev if (r.get('net_saved_seconds') or 0) > 0),
        })

    # ── 面 3：事件台账（个人价值资格的权威面） ──
    adoption = {
        'readable': False, 'principal_outcomes': None, 'qualifying_records': None,
        'by_verdict': {}, 'by_week': {}, 'weeks_meeting_min': None,
        'required_weekly_min': 3, 'required_consecutive_weeks': 12,
        'consecutive_qualifying_weeks': None, 'signal_events': None,
        'adoption_rate': None, 'meter_status': 'unmeasured',
    }
    if os.path.exists(event_ledger_path or ''):
        try:
            con = sqlite3.connect(
                'file:%s?mode=ro&immutable=1' % event_ledger_path, uri=True)
        except sqlite3.Error:
            con = None
        if con is not None:
            try:
                rows = list(con.execute(
                    "SELECT occurred_at, payload_json FROM event_log "
                    "WHERE event_type = ?", (outcome_event,)))
                all_types = list(con.execute(
                    "SELECT event_type, COUNT(*) FROM event_log GROUP BY 1"))
                adoption['readable'] = True
                adoption['event_type_distribution'] = {
                    r[0]: r[1] for r in all_types}
                adoption['signal_events'] = sum(
                    c for t, c in all_types if _SIGNAL_PREFIX_RE.match(t or ''))
                by_week = collections.Counter()
                by_verdict = collections.Counter()
                qualifying = 0
                kernel = 0
                ledger_pairs = set()
                for ts, pj in rows:
                    try:
                        payload = json.loads(pj or '{}')
                    except ValueError:
                        payload = {}
                    by_verdict[payload.get('verdict')] += 1
                    # ⚠ §5.56：**内核落地行** = 载荷带 `feedback_id` 的那种
                    # （recorder 源码 + `tests/test_scene_outcome_episode_bridge.py`
                    # 的 `_kernel_outcomes()` + 复盘 `BET-Y2Q4-SH-5.3` 三处一致声明）
                    # ⇒ recorder 的**镜像行**（每条署名裁决都写一行，按设计）
                    # **不是**「本人裁决」。
                    if payload.get('feedback_id'):
                        kernel += 1
                    pair = (payload.get('scene_id'), payload.get('run_id'))
                    if pair[0] is not None and pair[1] is not None:
                        ledger_pairs.add(pair)
                    wk = _iso_week(ts)
                    if wk:
                        by_week[wk] += 1
                    saved = payload.get('estimated_time_saved_seconds')
                    review = payload.get('review_duration_seconds')
                    if (saved is not None and review is not None
                            and saved > review
                            and payload.get('verdict') in ('accept', 'accepted')):
                        qualifying += 1
                adoption['principal_outcomes'] = len(rows)
                adoption['namespace_rows'] = len(rows)
                adoption['kernel_outcomes'] = kernel
                adoption['mirror_rows'] = len(rows) - kernel
                adoption['qualifying_records'] = qualifying
                adoption['by_verdict'] = dict(by_verdict)
                adoption['by_week'] = dict(sorted(by_week.items()))
                adoption['weeks_meeting_min'] = sum(
                    1 for c in by_week.values() if c >= 3)
                adoption['consecutive_qualifying_weeks'] = _consecutive_weeks(
                    by_week, 3)
                signals = adoption['signal_events']
                accepted = adoption['principal_outcomes']
                adoption['adoption_rate'] = (accepted / signals) if signals else None
                # ⚠ §5.56：**本人采纳**的真口径 —— 分子只认**内核落地行**
                adoption['adoption_rate_kernel'] = (
                    (kernel / signals) if signals else None)
                adoption['meter_status'] = _meter_status(signals, accepted)
                out['_ledger_pairs'] = ledger_pairs
            except sqlite3.Error:
                pass
            finally:
                con.close()
    out['adoption'] = adoption

    # ── 面 3 的对面：把「严格判据」与「命名空间条数」并排（§5.55） ──
    # ⚠⚠ **推广规则第九十七版（2026-10-24）**：**同一个数字被两个判据同时否定时，
    #   以更严的那个为准，且必须把两者并排报出来** ——
    #   「事件类型名写着 `Human`」≠「人做的」（§5.21）判过一次，
    #   但**采纳率那一栏从来没跟判据并排过** ⇒ 读者会把
    #   `adoption_rate=170.0` 读成「本人采纳了 170 次」。
    #   实测（MBP，§5.55）：命名空间 **170** 条，
    #   **通过「是人做的」四条判据的 0 条** ⇒ 分子混进假的
    #   ⇒ **整个比率作废**（推广规则第八十四版）。
    adj = adjudication or {}
    strict_hv = adj.get('human_verified')
    strict_ma = adj.get('machine_authored')
    strict_total = adj.get('outcome_events')
    adoption['human_verified'] = strict_hv
    adoption['machine_authored'] = strict_ma
    adoption['strict_outcome_events'] = strict_total
    adoption['outcome_event'] = outcome_event
    adoption['adoption_rate_basis'] = 'outcome_human_namespace'
    if strict_hv is None or strict_total is None:
        # ⚠ 读不到判据 ⇒ **不可判**，不是「没混进假的」（读不到 ≠ 0 ≠ 空）
        adoption['adoption_rate_mixed'] = None
        adoption['adoption_rate_note'] = (
            '读不到「是人做的」判据 ⇒ **比率是否混进假的不可判**'
            '（读不到 ≠ 没混）')
    elif strict_hv < strict_total:
        adoption['adoption_rate_mixed'] = True
        adoption['adoption_rate_note'] = (
            '`Outcome.Human.v1` 命名空间 %s 条里，只有 %s 条通过「是人做的」判据 '
            '（%s 条机器生成）⇒ **分子混进假的 ⇒ 整个比率作废**'
            '（推广规则第八十四版）%s；'
            '**「本人采纳」的真口径是 `adoption_rate_kernel`**'
            '（分子＝内核落地行）'
            % (strict_total, strict_hv,
               strict_ma if strict_ma is not None else '?',
               '（分母为 0 ⇒ 比率本身没算出来；一旦有分母就是假的）'
               if adoption.get('adoption_rate') is None else ''))
    else:
        adoption['adoption_rate_mixed'] = False
        adoption['adoption_rate_note'] = (
            '`Outcome.Human.v1` 命名空间 %s 条**全部**通过「是人做的」判据'
            % strict_total)

    out['surfaces'].append({
        'surface': 'event_ledger_outcome_human', 'readable': adoption['readable'],
        'count': adoption['principal_outcomes'],
        'qualifying': adoption['qualifying_records'],
        'role': '个人价值资格的权威面（源码自称）',
    })

    chain = out['chain']
    observed_weeks = (scene_surface or {}).get('weeks') or {}
    # ⚠⚠⚠ §5.56：**判据换面** —— 「本人裁决过」不再采信面 1 的
    #   `actor == 'human'` **自述**，改用**权威面**（事件台账）的严格判据计数。
    #   实测依据（MBP，2026-10-24）：面 1 那 **115** 条 `actor='human'` 记录
    #   **100% 是测试夹具行** —— 由 `tests/test_scene_outcome_episode_bridge.py`
    #   与 `tests/test_scene_outcome_value_v2_bridge.py` 调 `record_outcome()`
    #   写入，而那两个测试**只 hermetic 了台账**（`OMO_EVENT_LEDGER_DB` 指向 tmp），
    #   **`OUTCOME_LOG` 仍指向生产文件** ⇒ 污染直落生产证据面；
    #   并且它们**在台账里一条也没有**（写台账时用的是 tmp 库）⇒
    #   「闭环成立」曾经**完全由测试数据撑着**。
    #   ⇒ 判据**从源码推导**：`feedback_id`（内核落地行）+ 四条「是人做的」判据。
    # ⚠ **读不到 ⇒ 不可判 ⇒ 判「不成立」**（fail-closed，不许当成立）。
    strict_human = strict_hv
    conditions = {
        'signed_output_exists': bool(chain.get('curation_output')),
        'adjudicated_by_principal': bool(strict_human),
        'revision_observed': bool(chain.get('revised_by_adjudication')),
        'baseline_has_two_weeks': (
            bool(chain.get('curation_output')) and len(observed_weeks) >= 2),
    }
    out['conditions'] = conditions
    out['missing_links'] = [k for k, v in conditions.items() if not v]
    out['closure_established'] = all(conditions.values())
    out['verdict'] = ('ESTABLISHED' if out['closure_established']
                      else 'NOT_ESTABLISHED')

    # ── 证据面账（§5.55–§5.56）：闭环判定的证据来自哪个面？ ──
    # ⚠ **推广规则第九十八版（2026-10-24）**：**「结论成立」与「结论的证据来自哪一面」
    #   是两件事** —— 只报结论不报出处，读者会把「闭环成立」当成
    #   「权威面里也有本人裁决」。
    # ⚠ **推广规则第九十九版（2026-10-24）**：**「自述的证据」与「可核的证据」
    #   必须分开报** —— `actor` / `adjudication` / `revision_diff` 都是**写方自己写的字段**，
    #   谁写谁说了算 ⇒ **不构成证据**；证据必须是**另一个面**能对上的东西。
    out['evidence_faces'] = {
        'closure_conditions_from': (
            'event_ledger(strict)' if strict_human
            else 'scene_outcomes(self_asserted)'),
        'closure_conditions_field': (
            '「是人做的」严格判据（权威面）' if strict_human
            else 'actor（**自述** —— 字段写着 human ≠ 人做的）'),
        'authoritative_face_from': 'event_ledger_outcome_human',
        'authoritative_face_human_verified': strict_hv,
        'authoritative_face_involved_in_closure': bool(strict_human),
        'note': ('环 I 闭合判定的「本人裁决」条件**只认权威面**（事件台账 + 严格判据）；'
                 '面 1 的 `actor` 字段是**自述**，**不构成证据**'
                 '（实测（MBP）：那 115 条 `actor="human"` 记录是**测试夹具行**，'
                 '由 `tests/test_scene_outcome_episode_bridge.py` 写进生产文件）'),
    }
    # ⚠ **自述 vs 权威**：两个数必须并排（推广规则第九十七版）
    out['self_asserted'] = {
        'source': 'scene_outcomes.actor（**自述**）',
        'human_adjudications': chain.get('human_adjudication'),
        'revised_by_adjudication': chain.get('revised_by_adjudication'),
        'note': '这是**写方自己写的字段** ⇒ 自述，不是证据',
    }
    # ⚠ **闭环「成立」站在哪条证据上** —— 三态，不许含糊
    if strict_human:
        out['established_on'] = 'authoritative_face'
    elif chain.get('human_adjudication'):
        out['established_on'] = 'self_asserted_only'
    else:
        out['established_on'] = 'none'
    out['established_on_note'] = {
        'authoritative_face': '闭环成立**有权威面证据**（事件台账 + 严格判据）',
        'self_asserted_only': ('闭环**只靠自述面**成立（权威面 0 条）⇒ '
                                '**不构成证据**'),
        'none': '闭环**不成立**（两个面都没有可核的本人裁决）',
    }[out['established_on']]

    # ⚠ **面 1 ↔ 台账 对账**（§5.56）：署名裁决记了多少条，台账接住了几条？
    #   实测（MBP）：面 1 **391** 行，台账只接住 **110** 个唯一对 ⇒ **链条本身是断的**。
    # ⚠⚠⚠ **行数 ≠ 唯一对数** —— 同一个 `(scene_id, run_id)` 会被记**多次**
    #   （台账侧有 `idempotency_key`，**jsonl 侧没有**）⇒ 实测 MBP 面 1
    #   **391 行只有 313 个唯一对**（**78 行是重复**）⇒ 重复会**虚增「署名产出」**。
    scene_pairs = out.pop('_scene_pairs', None)
    ledger_pairs = out.pop('_ledger_pairs', None)
    scene_rows = (scene_surface or {}).get('count')
    ledger_rows = adoption.get('namespace_rows')
    if scene_pairs is not None and ledger_pairs is not None:
        out['scene_to_ledger'] = {
            'scene_outcome_rows': scene_rows,
            'scene_outcome_pairs': len(scene_pairs),
            'scene_duplicate_rows': (
                scene_rows - len(scene_pairs)
                if isinstance(scene_rows, int) else None),
            'ledger_mirror_rows': ledger_rows,
            'ledger_mirror_pairs': len(ledger_pairs),
            'matched': len(scene_pairs & ledger_pairs),
            'unmatched': len(scene_pairs - ledger_pairs),
            'note': ('「署名产出 → 台账」这条链**接住了几个唯一对**；'
                     '⚠ **没接住的不等于没发生**，但也**不能算本人裁决**；'
                     '⚠ **行数 ≠ 唯一对数** ⇒ 重复行会虚增产出数（jsonl 侧无幂等键）'),
        }
    else:
        out['scene_to_ledger'] = {
            'scene_outcome_rows': scene_rows,
            'scene_outcome_pairs': (len(scene_pairs) if scene_pairs is not None
                                    else None),
            'scene_duplicate_rows': None,
            'ledger_mirror_rows': ledger_rows,
            'ledger_mirror_pairs': (len(ledger_pairs) if ledger_pairs is not None
                                    else None),
            'matched': None, 'unmatched': None,
            'note': '面 1 或台账**读不到** ⇒ **不可判**（读不到 ≠ 0）',
        }
    # ⚠ **矛盾显式报出**（不改成退出码 —— 遵守「不再加门禁」）
    # ⚠ §5.56：判据换面后，矛盾的口径也换 ——
    #   现在是「**自述面说人裁决过，权威面却是 0 条**」
    #   （而不是「闭环条件说本人裁决过但判据说 0 条」—— 那已经不可能同时成立）。
    out['evidence_conflict'] = bool(
        chain.get('human_adjudication')
        and strict_hv is not None and strict_hv == 0)
    out['evidence_conflict_note'] = (
        '**自述面**说「本人裁决过 %s 条」，而**权威面**里通过判据的本人裁决是 **0** 条 '
        '⇒ 两个面说的不是同一批记录 ⇒ 闭环**只靠自述撑着** ⇒ **必须并排读**'
        % chain.get('human_adjudication')
        if out['evidence_conflict'] else '')
    return out


def _consecutive_weeks(by_week, minimum):
    """按 ISO 周序数「连续满足阈值」的周数（从最近一周往回数）。"""
    weeks = sorted(by_week)
    if not weeks:
        return 0
    count = 0
    for wk in reversed(weeks):
        if by_week[wk] >= minimum:
            count += 1
        else:
            break
    return count


def _meter_status(signals, accepted):
    """仪表设计里的状态公式（`unmeasured` 优先 —— fail-closed）。"""
    if signals == 0:
        return 'unmeasured'
    if accepted == 0:
        return 'red'
    if accepted >= 3:
        return 'green'
    return 'amber'


# ── ④ bet 台账 ──

def audit_ledger(ledger_path, target_bet, target_scene, measured_scene_samples):
    out = {
        'readable': False, 'total_bets': None,
        'value_axis': {}, 'engineering_axis': {}, 'operational_axis': {},
        'overall_state': {}, 'bets_without_evidence': None,
        'value_accepted_ratio': None,
        'gated_bets': [], 'target': None,
        'sample_drift': None, 'note': '',
    }
    try:
        yaml = _load_yaml()
    except ImportError:
        out['note'] = 'PyYAML 不可用（不算矛盾，只算缺口）'
        return out
    text = _read_text(ledger_path)
    if text is None:
        out['note'] = 'bet 台账读不到（不算矛盾，只算缺口）'
        return out
    try:
        data = yaml.safe_load(text)
    except Exception as exc:  # pragma: no cover - 只在台账坏掉时触发
        out['note'] = 'bet 台账解析失败: %s' % exc
        return out
    bets = (data or {}).get('bets') or []
    out['readable'] = True
    out['total_bets'] = len(bets)

    axes = collections.defaultdict(collections.Counter)
    overall = collections.Counter()
    without_evidence = 0
    gated = []
    target = None
    for b in bets:
        ce = b.get('completion_evidence') or {}
        ax = ce.get('axes') or {}
        if not ce:
            without_evidence += 1
        for name, c in ax.items():
            axes[name][(c or {}).get('status', '?')] += 1
        overall[ce.get('overall_state') or '(无 completion_evidence)'] += 1
        g = b.get('gatekeeping') or {}
        if 'threshold_samples' in g:
            gated.append({
                'id': b.get('id'),
                'current_samples': g.get('current_samples'),
                'threshold_samples': g.get('threshold_samples'),
                'lifecycle': g.get('lifecycle'),
            })
        if b.get('id') == target_bet:
            target = b
    out['value_axis'] = dict(axes.get('value', {}))
    out['engineering_axis'] = dict(axes.get('engineering', {}))
    out['operational_axis'] = dict(axes.get('operational', {}))
    out['overall_state'] = dict(overall)
    out['bets_without_evidence'] = without_evidence
    total_value_axes = sum(out['value_axis'].values())
    accepted = out['value_axis'].get('ACCEPTED', 0)
    out['value_accepted_ratio'] = (
        round(accepted / total_value_axes, 4) if total_value_axes else None)
    # ⚠⚠⚠⚠⚥⚠⚠ **§5.84：清单型判据折成计数**（与 §5.83 同一条纪律）
    #   ⚠ **声明机制比的是【数】** ⇒ ⇒ **清单写不进 `路径=值`**
    #   ⇒ ⇒ ✅ **所以探针侧先折成计数** ⇒ ⇒ **§7 那一行才有机检声明**
    #   ⚠⚠⚠ **只在【读到了】的时候给** —— 不可判时**不许**出现 0
    #   （⚠ **0 会被读成「一个都没有」** ⇒ **那是「读不到」被说成了「不存在」**）
    out['value_axis_accepted_count'] = accepted
    out['value_axis_total_count'] = total_value_axes
    out['engineering_axis_verified_count'] = out['engineering_axis'].get(
        'VERIFIED', 0)
    out['operational_axis_proven_count'] = out['operational_axis'].get(
        'PROVEN', 0)
    out['gated_bets'] = gated

    if target is None:
        out['target'] = {'found': False}
    else:
        t_ce = target.get('completion_evidence') or {}
        t_axes = t_ce.get('axes') or {}
        t_value = t_axes.get('value') or {}
        g = target.get('gatekeeping') or {}
        out['target'] = {
            'found': True,
            'id': target.get('id'),
            'title': target.get('title'),
            'status': target.get('status'),
            'value_status': t_value.get('status'),
            'value_evidence_empty': not bool(t_value.get('evidence')),
            'overall_state': t_ce.get('overall_state'),
            'gatekeeping': g,
            'current_samples': g.get('current_samples'),
            'threshold_samples': g.get('threshold_samples'),
            'measured_scene_samples': measured_scene_samples,
            'sample_shortfall': (
                (g.get('threshold_samples') - measured_scene_samples)
                if isinstance(g.get('threshold_samples'), int)
                and isinstance(measured_scene_samples, int) else None),
            'done_when': target.get('done_when'),
            'test_plan': target.get('test_plan'),
            'done_note': target.get('done_note'),
            'source_docs': target.get('source_docs'),
        }
        cur = g.get('current_samples')
        if isinstance(cur, int) and isinstance(measured_scene_samples, int):
            out['sample_drift'] = {
                'declared': cur,
                'measured': measured_scene_samples,
                'drift': cur != measured_scene_samples,
            }
    return out


# ── ⑤ 登记处与实物对账 ──

def audit_claims(ledger_path, target_bet, workspace):
    """目标 bet 引用的路径，在实物里还在不在。

    四类引用都要查 —— 少查一类就会漏掉一次「登记处 ≠ 实物」：

    ① `verify[].cmd`  —— 「测试计划」里那条命令指向的文件（命令跑不通就等于没测）；
    ② `write_surfaces` —— 允许写的面（glob）；
    ③ `completion_evidence` 里的 `receipt://` 回执路径；
    ④ `done_note` / `source_docs` 里提到的交付物路径。
    """
    try:
        import yaml
    except ImportError:
        return {'readable': False, 'referenced': [], 'missing': [],
                'kinds': {}, 'note': 'PyYAML 不可用（不算矛盾，只算缺口）'}
    text = _read_text(ledger_path)
    if text is None:
        return {'readable': False, 'referenced': [], 'missing': [],
                'kinds': {}, 'note': 'bet 台账读不到（不算矛盾，只算缺口）'}
    try:
        data = yaml.safe_load(text)
    except Exception:
        return {'readable': False, 'referenced': [], 'missing': [],
                'kinds': {}, 'note': 'bet 台账解析失败'}
    target = None
    for b in (data or {}).get('bets') or []:
        if b.get('id') == target_bet:
            target = b
            break
    if target is None:
        return {'readable': True, 'referenced': [], 'missing': [],
                'kinds': {}, 'note': '目标 bet 不在台账里'}

    buckets = {'verify_cmd': [], 'write_surface': [], 'receipt': [],
               'doc': []}

    # ① verify 命令里引用的路径
    for item in (target.get('verify') or []):
        cmd = item.get('cmd') if isinstance(item, dict) else str(item)
        for p in _BET_PATH_RE.finditer(cmd or ''):
            buckets['verify_cmd'].append(p.group(0).rstrip('.,;:)）'))

    # ② write_surfaces（glob）
    for p in (target.get('write_surfaces') or []):
        buckets['write_surface'].append(str(p).rstrip('.,;:)）'))

    # ③ completion_evidence 里的 receipt:// 回执
    ce = target.get('completion_evidence') or {}
    for axis in (ce.get('axes') or {}).values():
        ev = (axis or {}).get('evidence') or {}
        for item in ev.values():
            ref = item.get('ref') if isinstance(item, dict) else item
            if not isinstance(ref, str):
                continue
            if ref.startswith('receipt://'):
                buckets['receipt'].append(ref[len('receipt://'):])
            elif ref.startswith('git://'):
                continue

    # ④ done_note / source_docs 里的交付物路径
    raw = []
    note = target.get('done_note')
    if note:
        raw.append(str(note))
    src = target.get('source_docs')
    if isinstance(src, str):
        raw.append(src)
    elif isinstance(src, list):
        raw.extend(str(v) for v in src)
    for chunk in raw:
        for m in _BET_PATH_RE.finditer(chunk):
            buckets['doc'].append(m.group(0).rstrip('.,;:)）'))

    referenced = []
    missing = []
    kinds = {}
    for kind, paths in buckets.items():
        for raw_path in paths:
            p = raw_path.replace('*', '').replace('`', '').strip('/')
            if not p:
                continue
            exists = _path_exists(workspace, p)
            referenced.append({'kind': kind, 'path': raw_path,
                               'exists': exists})
            kinds.setdefault(kind, {'total': 0, 'missing': 0})
            kinds[kind]['total'] += 1
            if not exists:
                kinds[kind]['missing'] += 1
                missing.append(raw_path)
    return {'readable': True, 'referenced': referenced, 'missing': missing,
            'kinds': kinds, 'note': ''}


def _path_exists(workspace, rel):
    base = os.path.join(workspace, rel)
    if os.path.exists(base):
        return True
    if any(ch in rel for ch in '*?['):
        return bool(glob.glob(base))
    return False


# ── 汇总 ──

def audit(root, workspace, blueprint_rel, site_rels, ledger_path,
          scene_outcomes_path, value_evidence_path, event_ledger_path,
          meter_path, snapshot_log_path, plan_path, target_bet, target_scene,
          crontab_path, agents_dir, meter_dir=None, episode_src=None):
    vision = audit_vision(workspace, blueprint_rel, site_rels)
    bp_text = _read_text(os.path.join(workspace, blueprint_rel))
    plan = audit_plan_vision(plan_path, workspace, bp_text)
    meter = audit_meter(meter_path, event_ledger_path)
    census = audit_meter_census(
        workspace, meter_dir or os.path.dirname(meter_path), event_ledger_path)
    episodes = audit_episodes(
        workspace, event_ledger_path,
        episode_src or PERSONAL_EPISODE_SRC_REL)
    snapshots = audit_snapshots(snapshot_log_path)
    scheduler = audit_scheduler(crontab_path, agents_dir)
    closure = audit_closure(scene_outcomes_path, value_evidence_path,
                            event_ledger_path, target_scene,
                            adjudication=(episodes.get('adjudication') or {}),
                            outcome_event=episodes.get('outcome_event'))
    measured = closure['chain'].get('target_scene_samples', 0)
    ledger = audit_ledger(ledger_path, target_bet, target_scene, measured)
    claims = audit_claims(ledger_path, target_bet, workspace)

    drift = []
    drift.extend({**d, 'kind': 'vision_drift'} for d in vision['drift'])
    # ⚠ `**d` 会覆盖 'kind' —— 所以先摊开再打标签
    drift.extend({**d, 'kind': 'plan_vision_drift'} for d in plan['drift'])
    if ledger.get('sample_drift') and ledger['sample_drift']['drift']:
        drift.append({
            'kind': 'ledger_sample_drift',
            'detail': '台账声明 %s 条，实测 %s 条' % (
                ledger['sample_drift']['declared'],
                ledger['sample_drift']['measured']),
        })
    if meter['schema_drift']:
        drift.append({
            'kind': 'meter_schema_drift',
            'detail': '仪表要的表/事件类型在事件台账里不存在',
            'missing_tables': meter['missing_tables'],
            'missing_event_types': meter['missing_event_types'],
            'census_ok': census.get('schema_ok'),
            'census_drift': census.get('schema_drift'),
        })
    if claims.get('missing'):
        drift.append({
            'kind': 'claim_path_missing',
            'detail': '目标 bet 引用的 %d 个路径在实物里不存在' % len(
                claims['missing']),
            'paths': claims['missing'],
        })

    gaps = list(vision['gaps'])
    if not snapshots['readable']:
        gaps.append({'kind': 'snapshot_log_unreadable', 'detail': '快照链读不到'})
    if not scheduler.get('scheduled'):
        gaps.append({'kind': 'no_scheduler', 'detail':
                     '没有任何调度在跑周采纳快照 —— 快照链不会自己往前走'})
    if ledger.get('readable') and ledger.get('bets_without_evidence'):
        gaps.append({'kind': 'bets_without_evidence', 'detail':
                     '%d 个 bet 没有任何 completion_evidence（缺口，不判红）' % (
                         ledger['bets_without_evidence'])})
    if episodes.get('episodes_qualifying') is not None and \
            episodes['episodes_qualifying'] < (episodes.get('target') or 0):
        gaps.append({'kind': 'no_qualifying_episodes', 'detail':
                     '合格个人 episode %s 条，距门槛 %s 还差 %s 条'
                     % (episodes['episodes_qualifying'], episodes.get('target'),
                        episodes.get('remaining_to_target'))})

    # ⚠⚠⚠⚠⚥⚠⚥ **§5.84：第 14 面（「方案声明 vs 本机读数」）接上本探针** ——
    #   ⚠ **比较逻辑在共享实现里**（`scripts/_declared_vs_measured.py`）
    #   ⇒ ⇒ ⚠ **本探针只提供两样东西**：① **自己的白名单** ② **自己的读数段**
    #   ⇒ ⇒ ⚠⚠⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）
    declared = declared_section(
        {'vision': vision, 'episodes': episodes, 'closure': closure,
         'ledger': ledger, 'meter_census': census},
        plan_path=plan_path)

    return {
        'generated_at': _now().isoformat(timespec='seconds'),
        'root': root,
        'workspace': workspace,
        'vision': vision,
        'plan_vision': plan,
        'meter': meter,
        'meter_census': census,
        'episodes': episodes,
        'snapshots': snapshots,
        'scheduler': scheduler,
        'closure': closure,
        'ledger': ledger,
        'claims': claims,
        'declared_vs_measured': declared,
        'drift': drift,
        'gaps': gaps,
        'summary': {
            'vision_sites': vision['site_count'],
            'vision_readable_sites': vision['readable_sites'],
            'vision_drift': len(vision['drift']) + len(plan['drift']),
            'closure_established': closure['closure_established'],
            'closure_verdict': closure['verdict'],
            'missing_links': closure.get('missing_links', []),
            'meter_schema_drift': meter['schema_drift'],
            'meter_count': census.get('meter_count'),
            'meters_schema_ok': census.get('schema_ok'),
            'meters_schema_drift': census.get('schema_drift'),
            'episodes_total': episodes.get('episodes_total'),
            'episodes_qualifying': episodes.get('episodes_qualifying'),
            'episode_target': episodes.get('target'),
            'evidence_events_count': episodes.get('evidence_events_count'),
            'adjudication_outcome_events': (episodes.get('adjudication') or {}).get(
                'outcome_events'),
            'adjudication_human_verified': (episodes.get('adjudication') or {}).get(
                'human_verified'),
            'adjudication_machine_authored': (episodes.get('adjudication') or {}).get(
                'machine_authored'),
            'snapshot_total': snapshots['total'],
            'snapshot_stale_days': snapshots['stale_days'],
            'consecutive_qualifying_weeks': closure['adoption'].get(
                'consecutive_qualifying_weeks'),
            'required_consecutive_weeks': 12,
            'principal_outcomes': closure['adoption'].get('principal_outcomes'),
            'qualifying_records': closure['adoption'].get('qualifying_records'),
            # ⚠ §5.55：采纳率**必须**与「严格判据下的人裁决数」并排出现在摘要里
            'adoption_rate': closure['adoption'].get('adoption_rate'),
            'adoption_human_verified': closure['adoption'].get('human_verified'),
            'adoption_rate_mixed': closure['adoption'].get('adoption_rate_mixed'),
            # ⚠ §5.56：「本人采纳」的真口径（分子＝内核落地行）
            'adoption_rate_kernel': closure['adoption'].get('adoption_rate_kernel'),
            'kernel_outcomes': closure['adoption'].get('kernel_outcomes'),
            'mirror_rows': closure['adoption'].get('mirror_rows'),
            'established_on': closure.get('established_on'),
            'evidence_conflict': closure.get('evidence_conflict'),
            'drift_total': len(drift),
            'gap_total': len(gaps),
        },
    }


def render(data):
    s = data['summary']
    v = data['vision']
    lines = []
    lines.append('目标与愿景只读探针 —— 「北极星 + 一条闭合标志」今天成立吗')
    lines.append('=' * 62)
    lines.append('  北极星声明处: %d 处（可读 %d 处）  参考面 %s' % (
        s['vision_sites'], s['vision_readable_sites'], v['blueprint']))
    if v['readable'] and v['reference']:
        lines.append('    参考三元组: 日期 %s · 连续 %s 周 · 每周 %s 条' % (
            v['reference'][0], v['reference'][1], v['reference'][2]))
    for site in v['sites']:
        if not site['readable']:
            lines.append('    ○ %s —— 读不到（缺口，不判红）' % site['site'])
        elif not site['tuples']:
            lines.append('    ○ %s —— 没有同句三元组（缺口，不判红）' % site['site'])
        else:
            lines.append('    · %s —— %s' % (
                site['site'],
                ' / '.join('%s · %s 周 · %s 条' % tuple(t)
                           for t in site['tuples'])))
    lines.append('    北极星漂移: %d 处' % s['vision_drift'])

    c = data['closure']
    chain = c.get('chain', {})
    ad = c['adoption']
    lines.append('  环 I 闭合标志: **%s**' % s['closure_verdict'])
    lines.append('    链: 署名产出 %s → 本人裁决 %s → 据裁决改进 %s ⇒ 合格记录 %s' % (
        chain.get('curation_output'), chain.get('human_adjudication'),
        chain.get('revised_by_adjudication'),
        chain.get('qualifying_records')))
    if s['missing_links']:
        lines.append('    缺: %s' % '、'.join(s['missing_links']))
    lines.append('    采纳: 本人 %s 条（合格 %s 条）· 每周≥3 的周数 %s · 连续达标 %s/%s 周' % (
        ad.get('principal_outcomes'), ad.get('qualifying_records'),
        ad.get('weeks_meeting_min'), s['consecutive_qualifying_weeks'],
        s['required_consecutive_weeks']))
    lines.append('    仪表状态: %s（%s）' % (
        ad.get('meter_status'), '信号面为 0 ⇒ fail-closed' if
        ad.get('signal_events') == 0 else '有信号'))
    # ⚠ §5.55：采纳率**必须**与「严格判据下的人裁决数」并排打印
    lines.append('    采纳率: %s（分子＝`Outcome.Human.v1` 命名空间 %s 条）'
                 '· 通过「是人做的」判据的 **%s** 条 · 机器生成 %s 条' % (
                     ad.get('adoption_rate'), ad.get('principal_outcomes'),
                     ad.get('human_verified'), ad.get('machine_authored')))
    if ad.get('adoption_rate_mixed') is True:
        lines.append('    ⚠⚠ **比率作废**：%s' % ad.get('adoption_rate_note'))
    elif ad.get('adoption_rate_mixed') is None:
        lines.append('    ⚠ 比率是否混进假的：**不可判**（%s）' % (
            ad.get('adoption_rate_note') or ''))
    # ⚠ §5.56：「本人采纳」的真口径 ＋ 闭环站在哪条证据上
    lines.append('    本人采纳（真口径，分子＝内核落地行）: %s'
                 '（内核落地 %s 条 / 镜像 %s 条 / 命名空间 %s 条）' % (
                     ad.get('adoption_rate_kernel'), ad.get('kernel_outcomes'),
                     ad.get('mirror_rows'), ad.get('namespace_rows')))
    lines.append('    闭环成立的证据: **%s** —— %s' % (
        c.get('established_on'), c.get('established_on_note') or ''))
    stl = c.get('scene_to_ledger') or {}
    if stl.get('matched') is not None:
        lines.append('    面1→台账: 署名产出 %s 行（%s 个唯一对，重复 %s 行）'
                     ' → 台账接住 **%s** 个唯一对（没接住 %s）'
                     % (stl.get('scene_outcome_rows'),
                        stl.get('scene_outcome_pairs'),
                        stl.get('scene_duplicate_rows'),
                        stl.get('matched'), stl.get('unmatched')))
    if c.get('evidence_conflict'):
        lines.append('    ⚠⚠⚠ **证据面冲突**：%s' % c.get('evidence_conflict_note'))

    m = data['meter']
    lines.append('  闭合标志仪表: %s' % (
        '**schema 对不上 —— 永远测不出来**' if m['schema_drift'] else '✓ 对得上'))
    if m['readable']:
        lines.append('    仪表要: 表 %s · 事件类型 %s' % (
            m['expected_tables'] or '—', m['expected_event_types'] or '—'))
        lines.append('    台账有: 表 %s' % (m['actual_tables'] or '—'))
        if m['missing_tables']:
            lines.append('    ⚠ 缺表: %s' % m['missing_tables'])
        if m['missing_event_types']:
            lines.append('    ⚠ 缺事件类型: %s' % m['missing_event_types'])

    cen = data['meter_census']
    if cen.get('readable'):
        lines.append('  仪表普查: %d 个候选 · **schema 对得上 %s** · 对不上 %s · 不碰台账 %s' % (
            cen.get('meter_count', 0), cen.get('schema_ok') or '（无）',
            cen.get('schema_drift') or '（无）', cen.get('no_ledger') or '（无）'))
        for mm in cen.get('meters') or []:
            if mm['verdict'] == 'READS_LEDGER_OK':
                lines.append('    ✓ %s —— 读的是真实 schema' % mm['meter'])
            elif mm['verdict'] == 'NO_LEDGER':
                lines.append('    · %s —— 不碰事件台账（不是闭合标志的仪表）' % mm['meter'])
            else:
                lines.append('    ⚠ %s —— 缺表 %s / 缺事件 %s' % (
                    mm['meter'], mm['missing_tables'] or '—',
                    mm['missing_event_types'] or '—'))

    ep = data['episodes']
    if ep.get('episodes_total') is not None:
        lines.append('  权威采纳口径（合格个人 episode）: '
                     '**%s / 门槛 %s**（决策 %s · 证据 %s · 结果 %s）' % (
                         ep['episodes_qualifying'], ep.get('target'),
                         ep.get('decision_events'), ep.get('evidence_events_count'),
                         ep.get('outcome_events')))
        if ep.get('episode_gaps'):
            for g in ep['episode_gaps']:
                lines.append('    · %s 缺 %s' % (g['episode_id'],
                                                '/'.join(g['missing'])))
        lines.append('    判据来源: %s（%s）' % (
            ep.get('constants_source'), ep.get('producer')))

    cc = ep.get('canonical_chain') or {}
    if cc:
        lines.append('  规范链口径（**legacy 事件不算合格**）: 判定 **%s** · '
                     '合格 %s / %s 个 episode' % (
                         cc.get('verdict'), cc.get('episodes_qualifying'),
                         cc.get('episodes_total')))
        if cc.get('legs'):
            counts = cc.get('canonical_counts') or {}
            lines.append('    规范链 %d 段（顺序敏感，判据**从源码推导**）: %s' % (
                len(cc['legs']),
                ' · '.join('%s=%s' % (leg, counts.get(leg, 0))
                           for leg in cc['legs'])))
        if cc.get('legacy_counts'):
            lines.append('    ⚠ 台账里只有 legacy 形态: %s' % ' · '.join(
                '%s×%s' % (k, v) for k, v in sorted(cc['legacy_counts'].items())))
        if cc.get('verdict') == 'CANONICAL_CHAIN_EMPTY':
            lines.append('    ⚠ **规范链一段都没有** ⇒ 「决策 %s 条」那些全是旧形态，'
                         '**旧事件不能**让 episode 合格' % ep.get('decision_events'))
        for g in (cc.get('episode_gaps') or [])[:3]:
            lines.append('    · %s 缺 %s 段' % (
                g.get('episode_id'), g.get('missing_count')))
        if cc.get('detail'):
            lines.append('    %s' % cc.get('detail'))

    adj = ep.get('adjudication') or {}
    if adj.get('outcome_events') is not None:
        lines.append('  裁决「是不是人做的」: 裁决事件 %s 条 · **通过判据 %s 条** · '
                     '**机器写的 %s 条**' % (
                         adj.get('outcome_events'), adj.get('human_verified'),
                         adj.get('machine_authored')))
        if adj.get('machine_authored'):
            lines.append('    ⚠ **事件类型名写着 `Human`，实际 %s 条都不是人做的**'
                         % adj.get('machine_authored'))
            for it in (adj.get('items') or [])[:4]:
                if it.get('verdict') == 'NOT_HUMAN':
                    lines.append('      · %s ← %s' % (
                        it.get('episode_id'), '、'.join(it.get('reasons') or [])))
        if adj.get('reason_counts'):
            lines.append('    理由分布: %s' % ' · '.join(
                '%s×%s' % (k, v) for k, v in sorted(adj['reason_counts'].items())))

    sn = data['snapshots']
    lines.append('  快照链: %s 条 · 最新周 %s · 连续达标 %s · 距上次 %s 天' % (
        sn['total'], sn['latest_week'] or '—',
        sn['consecutive_qualifying_weeks'], sn['stale_days']))
    lines.append('    调度: %s' % (
        '有 %d 条' % len(data['scheduler']['hits'])
        if data['scheduler']['scheduled'] else '**没有任何调度** —— 快照不会自己往前走'))

    lg = data['ledger']
    if lg.get('readable'):
        lines.append('  bet 台账: %s 个 bet · value 轴 %s' % (
            lg['total_bets'], lg['value_axis']))
        lines.append('    value 达成率: %s（工程 %s / 运行 %s 全绿，**只有价值轴红**）' % (
            lg['value_accepted_ratio'], lg['engineering_axis'],
            lg['operational_axis']))
        tgt = lg.get('target') or {}
        if tgt.get('found'):
            lines.append('    目标 bet %s: value=%s%s · 门槛 %s/%s · 实测样本 %s' % (
                tgt['id'], tgt['value_status'],
                '（证据为空）' if tgt['value_evidence_empty'] else '',
                tgt['current_samples'], tgt['threshold_samples'],
                tgt['measured_scene_samples']))
    cl = data['claims']
    if cl.get('readable'):
        lines.append('  登记处对账: 引用 %d 个路径 · 实物里缺 %d 个' % (
            len(cl['referenced']), len(cl['missing'])))
        for kind, st in sorted((cl.get('kinds') or {}).items()):
            lines.append('    · %s: %d 个引用，缺 %d 个' % (
                kind, st['total'], st['missing']))
        for p in cl['missing']:
            lines.append('    ⚠ 不存在: %s' % p)

    if data['drift']:
        lines.append('  矛盾（判红）: %d 处' % len(data['drift']))
        for d in data['drift']:
            lines.append('    ⚠ %s: %s' % (d['kind'], d['detail']))
    else:
        lines.append('  矛盾: **0 处**')
    if data['gaps']:
        lines.append('  已知缺口（**不判红**）: %d 处' % len(data['gaps']))
        for g in data['gaps']:
            lines.append('    ○ %s: %s' % (g['kind'], g['detail']))
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：渲染也走【共享实现】** ——
    #   ⚠⚠⚥⚠⚥ **实测：这一段原先是各探针各写一份** ⇒ ⇒ ⚠ **已经分叉了**
    #   ⇒ ⇒ ✅ **所以连渲染也抽成一份**（推广规则第二百一十版的同族）
    #   ⇒ ⇒ ⚠ **判红必须看得见【原因】**（规则第二百一十四版）⇒ ⇒ **在共享实现里**
    lines.extend(_dvm.render_declared_section(
        data.get('declared_vs_measured'), '方案声明 vs 本机读数（§5.85）'))
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description='目标与愿景只读探针')
    ap.add_argument('--root', default=DEFAULT_ROOT, help='仓库根目录')
    ap.add_argument('--workspace', default=DEFAULT_WORKSPACE,
                    help='omostation 工作区根目录（可注入）')
    ap.add_argument('--blueprint', default=BLUEPRINT_REL,
                    help='蓝图相对路径（参考面）')
    ap.add_argument('--vision-site', action='append', dest='vision_sites',
                    default=None, help='北极星声明处（相对 workspace，可重复）')
    ap.add_argument('--bet-ledger', default=BET_LEDGER_REL,
                    help='bet 台账相对路径（相对 workspace）')
    ap.add_argument('--scene-outcomes', default=SCENE_OUTCOMES_REL,
                    help='署名裁决记录相对路径（相对 workspace）')
    ap.add_argument('--value-evidence', default=VALUE_EVIDENCE_REL,
                    help='价值证据相对路径（相对 workspace）')
    ap.add_argument('--event-ledger', default=EVENT_LEDGER_REL,
                    help='事件台账相对路径（相对 workspace）')
    ap.add_argument('--meter-script', default=METER_SCRIPT_REL,
                    help='周采纳仪表源码相对路径（相对 workspace）')
    ap.add_argument('--meter-dir', default=METER_DIR_REL,
                    help='候选仪表目录（相对 workspace）—— 普查用')
    ap.add_argument('--episode-src', default=PERSONAL_EPISODE_SRC_REL,
                    help='个人 episode 判据的源码路径（相对 workspace）')
    ap.add_argument('--snapshot-log', default=SNAPSHOT_LOG_REL,
                    help='周采纳快照链相对路径（相对 workspace）')
    ap.add_argument('--plan', default=None,
                    help='本方案路径（默认 <root>/docs/2026-10-22-GLOBAL-ITERATION-PLAN.md）')
    ap.add_argument('--target-bet', default='BET-Y1Q4-T7-01')
    ap.add_argument('--target-scene', default='document-review')
    ap.add_argument('--crontab-file', default=None, help='crontab 快照文件')
    ap.add_argument('--agents-dir', default=None, help='launchd 目录')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--fail-on-vision-drift', action='store_true',
                    help='北极星声明处之间数值不一致时退出码 2')
    ap.add_argument('--fail-on-ledger-drift', action='store_true',
                    help='bet 台账样本数与实测不符时退出码 3')
    ap.add_argument('--fail-on-meter-drift', action='store_true',
                    help='闭合标志仪表与事件台账 schema 对不上时退出码 4')
    ap.add_argument('--fail-on-claim-drift', action='store_true',
                    help='目标 bet 引用的路径在实物里不存在时退出码 5')
    ap.add_argument('--fail-on-declaration-drift', action='store_true',
                    help='本机专属声明漂移时退出码 6')
    args = ap.parse_args(argv)

    ws = args.workspace
    plan_path = args.plan or os.path.join(
        args.root, 'docs', '2026-10-22-GLOBAL-ITERATION-PLAN.md')
    sites = args.vision_sites or list(DEFAULT_VISION_SITES)

    def w(rel):
        return os.path.join(ws, rel)

    data = audit(
        args.root, ws, args.blueprint, sites, w(args.bet_ledger),
        w(args.scene_outcomes), w(args.value_evidence), w(args.event_ledger),
        w(args.meter_script), w(args.snapshot_log), plan_path,
        args.target_bet, args.target_scene,
        args.crontab_file, args.agents_dir,
        meter_dir=args.meter_dir, episode_src=args.episode_src)

    # ⚠⚠⚠ **读数必须自带出处**（§5.62）：测量时刻 + 机器身份。
    data['provenance'] = provenance()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True,
                         default=str))
    else:
        print(render(data))

    drift_kinds = {d['kind'] for d in data['drift']}
    if args.fail_on_vision_drift and (
            'vision_drift' in drift_kinds or 'plan_vision_drift' in drift_kinds):
        for d in data['drift']:
            if d['kind'] in ('vision_drift', 'plan_vision_drift'):
                print('北极星漂移: %s: %s' % (d.get('site'), d['detail']),
                      file=sys.stderr)
        return 2
    if args.fail_on_ledger_drift and 'ledger_sample_drift' in drift_kinds:
        d = next(d for d in data['drift'] if d['kind'] == 'ledger_sample_drift')
        print('台账样本漂移: %s' % d['detail'], file=sys.stderr)
        return 3
    if args.fail_on_meter_drift and 'meter_schema_drift' in drift_kinds:
        d = next(d for d in data['drift'] if d['kind'] == 'meter_schema_drift')
        print('仪表 schema 漂移: %s' % d['detail'], file=sys.stderr)
        if d.get('census_ok'):
            print('  普查: schema 对得上的仪表 = %s；对不上的 = %s' % (
                d['census_ok'], d.get('census_drift')), file=sys.stderr)
        return 4
    if args.fail_on_claim_drift and 'claim_path_missing' in drift_kinds:
        d = next(d for d in data['drift'] if d['kind'] == 'claim_path_missing')
        print('登记处对账失败: %s' % d['detail'], file=sys.stderr)
        return 5
    if args.fail_on_declaration_drift and _dvm.has_local_declaration_drift(
            data.get('declared_vs_measured')):
        print('本机声明漂移: %s' % data['declared_vs_measured'].get('detail'),
              file=sys.stderr)
        return 6
    return 0


if __name__ == '__main__':
    sys.exit(main())
