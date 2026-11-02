#!/usr/bin/env python3
"""规划层只读探针：§4.7「一套日历 + 三个读数 + 一个入口」的声明/执行对账。

三个模式：

  --mode calendar  **日历层**：「Plan 日历」到底是什么、在哪、今天在哪个窗口；
                   台账窗口有没有按 A1 重同步；日历表自带的「唯一验收问题」列
                   （**日历真正在管的东西**）被哪些读数回答了。
  --mode readings  **读数层**：三个读数（台账 = 工程产出量 / 目标覆盖 = 能力达成度 /
                   七域完成度 = 基建成熟度）各自**是不是活的读数**；台账的机读
                   出口通不通；三个读数之间有没有互相矛盾。
  --mode entry     **入口层**：Panorama Agent Brief（人看的唯一一页）停更的**根因** ——
                   到底有没有调度在产出它、调度用的解释器版本够不够。
  --mode all       三个都跑（默认）。

⚠ **这一轮的三条判据教训**（都写进了代码里）：

  ① **别把「快照」叫「读数」** —— §4.7 声称「三个读数，不同义、不混用」。
     实测三个读数的**成色不一样**：① 是活的 yaml、② 是 ① 的一份**过期快照**
     （`objective_coverage.source` 指的就是同一个 yaml）、③ 是**手写的 markdown**。
     ⇒ 探针给每个读数标 `source_kind`，不把快照和手写混进「活读数」里。
  ② **别把「日历」叫「日历」** —— 「Plan 日历」不是任何可执行的日程源，
     它是蓝图里的一张 **markdown 表格**；蓝图自己把战略时间标成 `DESYNCED`。
  ③ **别用「日志 mtime」判 cron 死没死** —— 脚本静默成功且无输出时，
     `>>` 重定向**不会更新 mtime**（打开 O_APPEND 但不写 ⇒ mtime 不变）；
     而 `&&` 链尾重定向时，前面失败就**根本不会创建文件**。
     ⇒ 「日志不存在」与「日志很旧」都**不等于** cron 没跑。
     探针因此判的是「**有没有调度在产出目标产物**」和「**解释器版本够不够**」，
     拿**产物新鲜度**当旁证，而不是拿日志 mtime 当判据。

**只读**：本脚本不写任何文件、不改任何配置、不执行被检查的脚本（只跑 `python -V`）。
**无 PyYAML 依赖**：台账 yaml 用极简行解析器读 —— PyYAML 只装在 user site-packages，
换机器就没了，依赖它的闸门在 CI 上永远不可能阻断（本仓既有教训，见
`docs/MEMORY-INVENTORY.md` §8「静默零 ④」）。

用法：
    python3 scripts/planning_probe.py --mode calendar
    python3 scripts/planning_probe.py --mode readings
    python3 scripts/planning_probe.py --mode entry
    python3 scripts/planning_probe.py --mode all --json

退出码：0 = 正常；1 = 用法或输入错误。
⚠ **本探针刻意不加 `--fail-on-*` 退出码**（遵守方案 §4.9「不再加门禁」）——
   本轮所有读数**只报告、不拦**。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
# ⚠⚠⚠ **读数必须自带出处**（§5.62）—— 测量时刻 + 机器身份。
#   ① `measured_from` 这个键名**只许是时间戳**（本仓一度有 4 处塞的是主机名
#      ⇒ 而文档机检把同一个键名当**日期**用 ⇒ **同名不同义**）。
#   ② `machine_id` **必须含机器区分位**（`uname().node`）——
#      只用 OS 三字段的话，mini 与 MBP 上**逐字相同** ⇒ 跨机配对会把两机认成一机。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源
import _plist_reader as _pr  # noqa: E402  —— §5.150 launchd plist 读法的唯一真源
from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源
from _provenance import measured_from, machine_id  # noqa: E402  —— §5.62 键名只许是时间戳

# ⚠⚠⚥⚠⚥⚠⚥ **§5.85：声明 vs 读数的比较逻辑【不在本文件里】** ——
#   ⚠ **它在 `scripts/_declared_vs_measured.py`（共享实现，唯一一份字节）**
#   ⇒ ⇒ ✅ **既被各探针调用、又被合同测试直接执行** ⇒ ⇒ **不可能再分叉**
#   ⚠ **本探针只提供两样东西**：① **自己的白名单** ② **自己的读数段**
#   ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）
import _declared_vs_measured as _dvm  # noqa: E402  —— §5.85 的唯一真源

# ⚠⚠⚥⚠⚥⚠⚥ **§5.85：本探针的声明白名单** ——
#   ⚠ **只有下面这张表里的路径可被核对**（⚠ **不许让文档指定任意 JSON 路径**）
DECLARED_METRICS = {
    # ⚠⚠⚥ **§7「规划层：日历 / 三个读数 / 入口」那行** ——
    #   ⚠⚠⚥ **三个数都要声明**（⚠ **少一个就有一半没人核**）
    'planning.premature_done_bets': ('calendar', 'premature_done_bet_count'),
    'planning.live_readings': ('readings', 'live_reading_count'),
    'planning.static_readings': ('readings', 'static_reading_count'),
    # ⚠⚠⚥⚠⚣ **§5.110：生产侧判据** ——
    #   ⚠ **1 = 生产侧没在产（冻结/整链停）· 0 = 在产 · None = 不可判**
    #   ⚠ **只声明 @Mac-mini**（⚠ MBP 直接写产物、**没有 revision 血统** ⇒ 那边不可判
    #   ⇒ ⇒ ⚠ **声明了反而是永久洞** ⇒ ⇒ 📌 **推广规则第二百六十九版：粒度要一样**）
    'planning.producer_frozen': ('entry', 'producer_frozen'),
}


def declared_section(report, plan_path=None, node=None):
    """**第 14 面**（「方案声明 vs 本机读数」）—— **只读** —— **薄封装**。

    ⚠⚠⚥⚠⚥⚠⚥ **§5.85：比较逻辑在共享实现里**
    （`scripts/_declared_vs_measured.py`）—— ⚠ **本探针只提供两样东西**：
    ① **自己的白名单**（`DECLARED_METRICS`）② **自己的读数段**
    ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）。

    ⚠⚠⚥⚠⚥⚠⚥ **为什么单独抽成一个函数** —— ⚠ **判据要打在
    「调用方 → 被调方」的那条接线上**（推广规则第二百零三版）
    ⇒ ⇒ ✅ **这样合同测试能直接调用它**（⚠ **不许只测文本**）。

    ⚠⚠⚥⚠⚣ **§5.111：机器身份【可注入】** —— ⚠ **不给就用本机 `machine_node()`**
    ⇒ ⇒ ⚠ **不给 ⇒ 声明面只认本机的那几行** ⇒ ⇒ ⚠⚠⚥ **而合同测试若在别的机器上跑
    （CI runner ⇒ 不是 `Mac-mini`）⇒ 那几行会被当成「别台的」过滤掉
    ⇒ ⇒ ⚠ **声明面变空 ⇒ 断言「取不到这条指标」⇒ 测试在 CI 上必红**
    ⇒ ⇒ ⚠ **本地绿、CI 红 —— 而本地绿是因为本机刚好叫 `Mac-mini`** ⇒ ⇒ **假绿**
    ⇒ ⇒ ✅ **⇒ 机器身份必须【可注入】**（⚠ **与 `model_gateway_probe` 同形**）。
    """
    return _dvm.declared_vs_measured(
        {'calendar': report.get('calendar') or {},
         'readings': report.get('readings') or {},
         'entry': report.get('entry') or {}},
        plan_path=plan_path, whitelist=DECLARED_METRICS, node=node)


# ── 台账 yaml 最小解析（无 PyYAML 依赖）──────────────────────────────────
RE_BETS_KEY = re.compile(r'^bets:\s*$')
RE_TOP_KEY = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*:')
RE_ITEM = re.compile(r'^-\s*(.*)$')
RE_FIELD = re.compile(r'^  ([A-Za-z_][A-Za-z0-9_]*):(?:\s+(.*))?$')
RE_INLINE_FIELD = re.compile(r'^([A-Za-z_][A-Za-z0-9_]*):(?:\s+(.*))?$')
RE_QUOTED = re.compile(r'^["\']')
RE_PLAIN_DATE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
RE_PLAIN_DATETIME = re.compile(r'^\d{4}-\d{2}-\d{2}[T ]')

# ── 源码推导（不写死路径）────────────────────────────────────────────────
RE_LEDGER_REL = re.compile(r'LEDGER_RELATIVE_PATH\s*=\s*["\']([^"\']+)["\']')
RE_OUT_DIR = re.compile(r'^\s*OUT_DIR\s*=\s*ROOT\b(.*)$', re.M)
RE_AGENT_BRIEF = re.compile(r'^\s*AGENT_BRIEF_JSON\s*=\s*OUT_DIR\b(.*)$', re.M)
RE_SCRIPT_OUT = re.compile(r'^\s*OUT\s*=\s*Path\(?\s*["\']([^"\']+)["\']', re.M)
RE_QUOTED_PART = re.compile(r'["\']([^"\']+)["\']')
RE_CD_BASE = re.compile(r'\bcd\s+(\S+)\s*&&')

# ── 日历表 ───────────────────────────────────────────────────────────────
RE_CAL_QUARTER = re.compile(r'^(Y\dQ\d|Y\d|愿景证伪)$')
RE_RANGE_FULL = re.compile(r'(\d{4})-(\d{2})\s*→\s*(\d{4})-(\d{2})')
RE_RANGE_SHORT = re.compile(r'(\d{4})-(\d{2})\s*→\s*(\d{2})')
RE_YEAR_ONLY = re.compile(r'(\d{4})\s*全年')

# ── cron / 解释器 ────────────────────────────────────────────────────────
RE_PY_TOKEN = re.compile(r'(?:^|[\s;&|(=`])([^\s;&|)]*python3(?:\.\d+)?)(?=[\s;&|)]|$)')
RE_LOG_REDIRECT = re.compile(r'>>\s*(\S+\.log)')
RE_PY_VERSION = re.compile(r'Python\s+(\d+)\.(\d+)(?:\.(\d+))?')
RE_NEEDS_UTC = re.compile(r'from\s+datetime\s+import\s+[^\n#]*\bUTC\b')
RE_NEEDS_MATCH = re.compile(r'^\s*match\s+[^\n#]*:\s*$', re.M)

DEFAULT_CRON_PATH = '/usr/bin:/bin:/usr/sbin:/sbin'


# ── 基础工具 ─────────────────────────────────────────────────────────────
def read_text(path):
    """读文本；读不到返回 None（**读不到 ≠ 空**）。"""
    if not path:
        return None
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except (OSError, IOError):
        return None


def _strip_bold(text):
    return (text or '').replace('**', '').strip()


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


def _yaml_scalar_type(raw):
    """YAML 标量的**真实类型**（未加引号的日期会被 PyYAML 解析成 date 对象）。"""
    if raw is None:
        return 'none'
    raw = raw.strip()
    if not raw:
        return 'none'
    if RE_QUOTED.match(raw):
        return 'str'
    if RE_PLAIN_DATE.match(raw):
        return 'date'
    if RE_PLAIN_DATETIME.match(raw):
        return 'datetime'
    return 'str'


def _age_days(ts_text, now=None):
    """ISO 时间戳 ⇒ 距今天数；解析不了返回 None。"""
    if not ts_text:
        return None
    try:
        stamp = datetime.fromisoformat(
            _normalize_iso(str(ts_text).replace('Z', '+00:00')))
    except (ValueError, TypeError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    reference = now or datetime.now(timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=timezone.utc)
    return round((reference - stamp).total_seconds() / 86400.0, 2)


# ── 台账 ─────────────────────────────────────────────────────────────────
def parse_ledger_bets(text):
    """台账 yaml 的**最小**解析 —— 只取 `bets:` 段的 id/status/window/done_at。

    返回 None 表示**读不到 / 结构不认识**（与「0 条」严格分开）。
    """
    if not text:
        return None
    lines = text.splitlines()
    in_bets = False
    current = None
    bets = []
    for line in lines:
        if not in_bets:
            if RE_BETS_KEY.match(line):
                in_bets = True
            continue
        if RE_TOP_KEY.match(line):
            break  # 下一个顶层段
        item = RE_ITEM.match(line)
        if item:
            if current is not None:
                bets.append(current)
            current = {}
            inline = RE_INLINE_FIELD.match(item.group(1).strip())
            if inline:
                current[inline.group(1)] = (inline.group(2) or '').strip()
            continue
        field = RE_FIELD.match(line)
        if field and current is not None:
            current[field.group(1)] = (field.group(2) or '').strip()
    if current is not None:
        bets.append(current)
    return bets


def ledger_window_stats(bets):
    """逐窗口统计：total / done / 各状态计数。"""
    stats = {}
    for bet in bets:
        window = (bet.get('window') or '').strip() or '(无窗口)'
        status = (bet.get('status') or '').strip().lower()
        bucket = stats.setdefault(window, {'total': 0, 'done': 0, 'status_counts': {}})
        bucket['total'] += 1
        bucket['status_counts'][status] = bucket['status_counts'].get(status, 0) + 1
        if status == 'done':
            bucket['done'] += 1
    return stats


def predict_json_export(bets, tool_source):
    """台账唯一机读出口 `list --json` **能不能用** —— 从**源码 + 数据**两处推。

    判据：
      ① 源码里 `list --json` 的 `json.dumps(...)` **有没有 `default=`**；
      ② 数据里有多少条 `done_at` 是 **YAML date/datetime 对象**（不可 JSON 序列化）。

    ⚠ 这是**预测**，不是观察崩溃 —— 观察要跑对方的 CLI（会依赖它的环境）。
    """
    out = {
        'tool_source_readable': tool_source is not None,
        'dumps_has_default': None,
        'done_at_types': {},
        'unserializable_count': 0,
        'total': 0,
        'verdict': 'UNKNOWN',
        'detail': '',
    }
    if tool_source:
        match = re.search(r'json\.dumps\(\s*rows[^)]*\)', tool_source)
        if match:
            out['dumps_has_default'] = 'default=' in match.group(0)
    if bets is not None:
        out['total'] = len(bets)
        kinds = {}
        unserializable = 0
        for bet in bets:
            kind = _yaml_scalar_type(bet.get('done_at'))
            kinds[kind] = kinds.get(kind, 0) + 1
            if kind in ('date', 'datetime'):
                unserializable += 1
        out['done_at_types'] = kinds
        out['unserializable_count'] = unserializable
    if out['dumps_has_default'] is True:
        out['verdict'] = 'OK'
        out['detail'] = 'json.dumps 带 default= ⇒ date 不会崩'
    elif out['dumps_has_default'] is False and out['unserializable_count']:
        out['verdict'] = 'BROKEN'
        out['detail'] = ('json.dumps **没有 default=**，而 %d 条 bet 的 `done_at` 是 '
                          'YAML date/datetime 对象 ⇒ 机读出口必崩'
                          % out['unserializable_count'])
    elif out['dumps_has_default'] is False:
        out['verdict'] = 'OK'
        out['detail'] = '没有 default=，但没有不可序列化的 date ⇒ 不崩'
    return out


def derive_ledger_rel_path(tool_source):
    """从台账工具源码推导 SSOT 的相对路径（不写死）。"""
    if not tool_source:
        return None
    match = RE_LEDGER_REL.search(tool_source)
    return match.group(1) if match else None


def _path_suffix(expression):
    """源码里 `ROOT / "a" / "b"` ⇒ `a/b`（**多段拼接也要拼全**）。"""
    parts = RE_QUOTED_PART.findall(expression or '')
    return '/'.join(parts) if parts else None


def derive_artifact_paths(producer_source, workspace):
    """从产出方源码推导：产物目录与产物文件名（**不写死**）。"""
    if not producer_source:
        return None, None
    out_match = RE_OUT_DIR.search(producer_source)
    name_match = RE_AGENT_BRIEF.search(producer_source)
    if not out_match or not name_match:
        return None, None
    out_suffix = _path_suffix(out_match.group(1))
    name = _path_suffix(name_match.group(1))
    if not out_suffix or not name:
        return None, None
    return os.path.join(workspace, out_suffix), name


# ── 日历 ─────────────────────────────────────────────────────────────────
def parse_calendar_range(raw):
    """日历区间 ⇒ (start_ym, end_ym)；解析不了返回 None。"""
    text = (raw or '').replace('**', '').strip()
    match = RE_RANGE_FULL.search(text)
    if match:
        y1, m1, y2, m2 = (int(x) for x in match.groups())
        return (y1, m1), (y2, m2)
    match = RE_RANGE_SHORT.search(text)
    if match:
        y1, m1, m2 = (int(x) for x in match.groups())
        return (y1, m1), (y1, m2)
    match = RE_YEAR_ONLY.search(text)
    if match:
        year = int(match.group(1))
        return (year, 1), (year, 12)
    return None


def parse_calendar_table(text):
    """蓝图里的「Plan 日历」表。

    定位方式：**先找到表头行**（含「Plan 季度」与「日历」），
    再往下读连续的表格行 —— 不扫全文，避免把别的表误当成日历。
    """
    if not text:
        return []
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith('|') and 'Plan 季度' in stripped and '日历' in stripped:
            start = index + 1
            break
    if start is None:
        return []
    rows = []
    for line in lines[start:]:
        stripped = line.strip()
        if not stripped.startswith('|'):
            break
        cells = [cell.strip() for cell in stripped.strip('|').split('|')]
        if len(cells) < 4:
            break
        quarter = _strip_bold(cells[0])
        if not RE_CAL_QUARTER.match(quarter):
            continue
        rows.append({
            'quarter': quarter,
            'calendar_range': _strip_bold(cells[1]),
            'acceptance_question': _strip_bold(cells[2]),
            'ledger_state_text': _strip_bold(cells[3]),
        })
    return rows


def audit_calendar(blueprint_text, ledger_stats, now):
    """日历层对账：日历是什么、今天在哪个窗口、A1 重同步做没做。"""
    rows = parse_calendar_table(blueprint_text)
    out = {
        'readable': bool(rows),
        'calendar_kind': 'MARKDOWN_TABLE_IN_BLUEPRINT' if rows else 'UNKNOWN',
        'windows': [],
        'strategic_time_state': None,
        'today_quarter': None,
        'calendar_quarters': [],
        'ledger_quarters': sorted(ledger_stats or {}),
        'ledger_windows_without_calendar': [],
        'premature_done_quarters': [],
        'premature_done_bet_count': 0,
        'resync_verdict': 'UNKNOWN',
        'acceptance_questions': [],
        'note': '',
    }
    if not rows:
        out['note'] = ('蓝图里找不到「Plan 季度 | 日历 | 唯一验收问题 | …」这张表 '
                       '⇒ **不可判**（读不到 ≠ 没有日历）')
        return out
    if blueprint_text and 'DESYNCED' in blueprint_text:
        out['strategic_time_state'] = 'DESYNCED'
    year, month = (now.year, now.month)
    started = []
    for row in rows:
        out['calendar_quarters'].append(row['quarter'])
        span = parse_calendar_range(row['calendar_range'])
        entry = dict(row)
        entry['range'] = None
        entry['is_current'] = False
        entry['ledger_total'] = None
        entry['ledger_done'] = None
        entry['ledger_pct'] = None
        if span:
            entry['range'] = {'start': list(span[0]), 'end': list(span[1])}
            if span[0] <= (year, month) <= span[1]:
                entry['is_current'] = True
                if out['today_quarter'] is None:
                    out['today_quarter'] = row['quarter']
            if span[0] <= (year, month):
                started.append(row['quarter'])
        stat = (ledger_stats or {}).get(row['quarter'])
        if stat:
            entry['ledger_total'] = stat['total']
            entry['ledger_done'] = stat['done']
            if stat['total']:
                entry['ledger_pct'] = round(100.0 * stat['done'] / stat['total'], 1)
        out['windows'].append(entry)
    calendar_set = set(out['calendar_quarters'])
    out['ledger_windows_without_calendar'] = sorted(
        q for q in (ledger_stats or {}) if q not in calendar_set)
    premature = []
    premature_bets = 0
    for entry in out['windows']:
        if entry['quarter'] in started:
            continue
        stat = (ledger_stats or {}).get(entry['quarter'])
        if stat and stat['total'] and stat['done'] == stat['total']:
            premature.append(entry['quarter'])
            premature_bets += stat['total']
    out['premature_done_quarters'] = premature
    out['premature_done_bet_count'] = premature_bets
    if premature:
        out['resync_verdict'] = 'NOT_RESYNCED'
    elif started:
        out['resync_verdict'] = 'RESYNCED'
    out['acceptance_questions'] = [
        {'quarter': entry['quarter'], 'question': entry['acceptance_question']}
        for entry in out['windows'] if entry['acceptance_question']
    ]
    return out


# ── 读数层 ───────────────────────────────────────────────────────────────
def parse_seven_domains(text):
    """ROADMAP 的七域表 ⇒ [{domain, pct_raw}]。

    七域完成度是**手写 markdown 里的字面百分比**，不是任何生成器的输出。
    """
    if not text:
        return []
    domains = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith('|'):
            continue
        cells = [cell.strip() for cell in stripped.strip('|').split('|')]
        if len(cells) < 4:
            continue
        name = _strip_bold(cells[0])
        if not name or name in ('域', '---'):
            continue
        pct_cell = cells[3]
        if '%' not in pct_cell:
            continue
        domains.append({'domain': name, 'pct_raw': _strip_bold(pct_cell),
                        'pct': _pct_number(pct_cell)})
    return domains


def _pct_number(text):
    match = re.search(r'(\d{1,3})\s*%', text or '')
    return int(match.group(1)) if match else None


# ⚠⚠⚥ **§5.101：每个读数【量的到底是什么】** —— ⚠ **不同义的数不许互相校验**
READING_MEANINGS = {
    'ledger': '工程产出量',
    'objective_coverage': '能力达成度',
    'seven_domains': '基建成熟度',
}


def _short(label):
    """⚠ **§5.101：标签里已经带了「= 口径名」** ⇒ ⚠ **别在别处再抄一遍**。

    ⚠ **原口径**（「台账 = 工程产出量」）是给读者看的；
    ⚠ **短标签**（「台账」）是给【并列块】用的 —— ⚠ **同一句话里出现两次同一个词 ⇒ 读者要自己消歧**。
    """
    if not label:
        return label
    return str(label).split(' = ')[0]


def _pair_verdict(a, b, meanings=None):
    """⚠⚠⚥⚠▣ **§5.101：两个读数【能不能比】** —— ⚠ **这是「不混用」那条纪律的机器形态**。

    ⚠ **三种判据**：
    ① **同源** ⇒ ⚠ **不是两个独立读数**（⚠ **一个是另一个的另一时刻**）⇒ **NOT_COMPARABLE**
    ② **不同义** ⇒ ⚠ **不许互相校验**（⚠ **工程产出量 ≠ 基建成熟度**）⇒ **ORTHOGONAL**
    ③ 其余 ⇒ **COMPARABLE**
    """
    meanings = meanings or READING_MEANINGS
    if a.get('key') == b.get('key'):
        # ⚠⚠⚥ **§5.101：同一个读数跟自己比** ⇒ ⚠ **不是两个读数** ⇒ **NOT_COMPARABLE**
        return {
            'a': a.get('key'), 'b': b.get('key'),
            'verdict': 'NOT_COMPARABLE',
            'reason': 'SAME_READING',
            'detail': '⚠ **同一个读数被列了两次** ⇒ 不算一对',
        }
    if b.get('same_source_as_ledger') is True and a.get('key') == 'ledger':
        return {
            'a': a.get('key'), 'b': b.get('key'),
            'verdict': 'NOT_COMPARABLE',
            'reason': 'SAME_SOURCE_SNAPSHOT',
            'detail': ('「%s」与「%s」**同源**（同一份 SSOT 的另一个时刻）'
                       '⇒ 不是两个独立读数 ⇒ 并列时必须标出来'
                       % (_short(a.get('label')), _short(b.get('label')))),
        }
    if a.get('same_source_as_ledger') is True and b.get('key') == 'ledger':
        return {
            'a': a.get('key'), 'b': b.get('key'),
            'verdict': 'NOT_COMPARABLE',
            'reason': 'SAME_SOURCE_SNAPSHOT',
            'detail': ('「%s」与「%s」**同源**（同一份 SSOT 的另一个时刻）'
                       '⇒ 不是两个独立读数 ⇒ 并列时必须标出来'
                       % (_short(a.get('label')), _short(b.get('label')))),
        }
    ma = meanings.get(a.get('key'))
    mb = meanings.get(b.get('key'))
    if ma and mb and ma != mb:
        return {
            'a': a.get('key'), 'b': b.get('key'),
            'verdict': 'ORTHOGONAL',
            'reason': 'DIFFERENT_MEANING',
            'detail': ('「%s」（%s）与「%s」（%s）**不同义**'
                       '⇒ 不许互相校验、不许相减 ⇒ 只能并列'
                       % (_short(a.get('label')), ma,
                          _short(b.get('label')), mb)),
        }
    return {
        'a': a.get('key'), 'b': b.get('key'),
        'verdict': 'COMPARABLE',
        'reason': 'INDEPENDENT_SAME_MEANING',
        'detail': '两者独立且同义 ⇒ 可比',
    }


def build_reading_comparison(readings, meanings=None):
    """⚠⚠⚥⚠▣⚠▣ **§5.101：三读数【并列】** —— ⚠ **每个数必须带【成色】并排出现**。

    ⚠ **为什么要有这一段**（B1 的题眼，§5.26）：
    ⚠ **§4.7 把三个读数并列写 ⇒ 读者只看到三个数，看不出【只有一个是活的】**
    ⇒ ⇒ ⚠ **「不同义、不混用」是对的，但「都是读数」是错的**
    ⇒ ⇒ ✅ **并列必须把【成色 / 出处 / 截至时刻 / 可比性】一起列出来**
    ⇒ ⇒ ✅ **读者自己就能判断这个数能不能用**（⚠ **而不是靠一句散文提醒**）
    ⇒ ⇒ ✅ **并且机检两两之间的可比性**（⚠ **同源 ⇒ 不是两个读数**；⚠ **不同义 ⇒ 不许互相校验**）

    ⚠ **`brief_block` 是给 Agent Brief 的【可直抄块】** —— ⚠ **一份实现，两个去处**
    （⚠ **推广规则第二百一十版**）⇒ ⇒ ⚠ **brief 的生产者不必自己再拼一遍**。
    """
    meanings = meanings or READING_MEANINGS
    rows = []
    for r in readings:
        key = r.get('key')
        row = {
            'key': key,
            'label': r.get('label'),
            'short_label': _short(r.get('label')),
            'meaning': meanings.get(key),
            'kind': r.get('source_kind'),
            'live': bool(r.get('live')),
            'source': r.get('source_path'),
            'as_of': r.get('generated_at'),
            'age_days': r.get('age_days'),
            'numerator': None,
            'denominator': None,
            'value_text': None,
            'usable_as_of_now': bool(r.get('live')),
        }
        if key == 'ledger':
            row['numerator'] = r.get('done')
            row['denominator'] = r.get('total')
            row['value_text'] = '%s / %s 条 done' % (r.get('done'), r.get('total'))
        elif key == 'objective_coverage':
            stale = r.get('stale_counts') or {}
            row['numerator'] = stale.get('done')
            row['denominator'] = stale.get('total')
            row['value_text'] = '%s / %s 条 done（快照）' % (stale.get('done'),
                                                          stale.get('total'))
            row['same_source_as_ledger'] = r.get('same_source_as_ledger')
        elif key == 'seven_domains':
            row['numerator'] = r.get('domain_count')
            row['denominator'] = r.get('domain_count')
            row['value_text'] = '%s 个域（markdown 里的字面百分比）' % (
                r.get('domain_count'))
        rows.append(row)

    pairs = []
    keys = [r.get('key') for r in readings]
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a = next((r for r in readings if r.get('key') == keys[i]), None)
            b = next((r for r in readings if r.get('key') == keys[j]), None)
            if a is None or b is None:
                continue
            pairs.append(_pair_verdict(a, b, meanings))

    # ⚠⚠⚥ **§5.101：每行带上【它与谁可比】** —— ⚠ **不标 ⇒ 读者就会拿去相减**
    pair_by_key = {}
    for pair in pairs:
        pair_by_key.setdefault(pair['a'], []).append(pair)
        pair_by_key.setdefault(pair['b'], []).append(pair)
    labels = {r.get('key'): _short(r.get('label')) for r in readings}
    for row in rows:
        notes = []
        for pair in pair_by_key.get(row['key'], []):
            other = pair['b'] if pair['a'] == row['key'] else pair['a']
            if pair['verdict'] == 'NOT_COMPARABLE':
                notes.append('与「%s」**不可比**（%s）'
                             % (labels.get(other), pair['reason']))
            elif pair['verdict'] == 'ORTHOGONAL':
                notes.append('与「%s」**不可相减**（不同义）' % labels.get(other))
        row['pair_notes'] = notes

    brief_block = []
    for row in rows:
        marks = []
        marks.append('活' if row['live'] else '静态')
        if row.get('age_days') is not None:
            marks.append('停更 %s 天' % row['age_days'])
        brief_block.append(
            '【%s】%s: %s · 出处 %s · 成色 %s（%s）%s'
            % (row['meaning'], row['short_label'], row['value_text'], row['source'],
               row['kind'], ' · '.join(marks),
               (' · ' + ' · '.join(row['pair_notes'])) if row['pair_notes'] else ''))
    comparable = [p for p in pairs if p['verdict'] == 'COMPARABLE']
    if rows and not comparable:
        brief_block.append(
            '⚠ **三者之间「可比的读数对 = 0」** ⇒ 不许把任何一个数与另一个相减或互相校验'
            '（⚠ **三个数量的不是同一件事**）')

    live = [r for r in rows if r['live']]
    static = [r for r in rows if not r['live']]
    return {
        'readable': bool(rows),
        'rows': rows,
        'pairs': pairs,
        'comparable_pair_count': sum(1 for p in pairs
                                     if p['verdict'] == 'COMPARABLE'),
        'live_count': len(live),
        'static_count': len(static),
        'verdict': ('ONE_LIVE_TWO_STATIC' if len(live) == 1 and len(static) == 2
                    else ('ALL_LIVE' if len(live) == len(rows) and rows else 'MIXED')),
        'detail': ('并列时**每个数都要带成色** —— ⚠ **三个数里只有 %s 个是活的**'
                   % len(live)),
        'brief_block': brief_block,
    }


def audit_readings(bets, ledger_stats, agent_brief, roadmap_text,
                   ledger_rel_path, agent_brief_path, now):
    """三个读数的成色 + 互相矛盾。"""
    out = {
        'readable': False,
        'readings': [],
        'live_reading_count': 0,
        'static_reading_count': 0,
        'contradictions': [],
        'verdict': 'UNKNOWN',
        'detail': '',
    }
    # ① 台账 = 工程产出量
    ledger_reading = {
        'key': 'ledger',
        'label': '台账 = 工程产出量',
        'source_path': ledger_rel_path,
        'source_kind': 'LIVE_YAML',
        'live': True,
        'total': len(bets) if bets is not None else None,
        'done': None,
        'machine_readable': None,
    }
    if bets is not None:
        ledger_reading['done'] = sum(
            1 for bet in bets if (bet.get('status') or '').strip().lower() == 'done')
    out['readings'].append(ledger_reading)

    # ② 目标覆盖 = 能力达成度
    coverage_reading = {
        'key': 'objective_coverage',
        'label': '目标覆盖 = 能力达成度',
        'source_path': agent_brief_path,
        'source_kind': 'SNAPSHOT_JSON',
        'live': False,
        'declared_source': None,
        'same_source_as_ledger': None,
        'items': None,
        'value_proof': None,
        'delivery_complete': None,
        'activation_status': None,
        'stale_counts': None,
        'generated_at': None,
        'age_days': None,
    }
    if isinstance(agent_brief, dict):
        coverage = agent_brief.get('objective_coverage') or {}
        coverage_reading['declared_source'] = coverage.get('source')
        coverage_reading['items'] = len(coverage.get('items') or [])
        coverage_reading['value_proof'] = coverage.get('value_proof')
        coverage_reading['delivery_complete'] = coverage.get('delivery_complete')
        coverage_reading['activation_status'] = coverage.get('activation_status')
        coverage_reading['generated_at'] = agent_brief.get('generated_at')
        coverage_reading['age_days'] = _age_days(agent_brief.get('generated_at'), now)
        work_state = agent_brief.get('work_state') or {}
        bets_state = work_state.get('bets') or {}
        if isinstance(bets_state, dict) and bets_state.get('total') is not None:
            coverage_reading['stale_counts'] = {
                'total': bets_state.get('total'),
                'done': (bets_state.get('counts') or {}).get('done'),
            }
        declared = coverage_reading['declared_source'] or ''
        coverage_reading['same_source_as_ledger'] = (
            bool(ledger_rel_path) and ledger_rel_path in declared)
    out['readings'].append(coverage_reading)

    # ③ 七域完成度 = 基建成熟度
    domains = parse_seven_domains(roadmap_text)
    seven_reading = {
        'key': 'seven_domains',
        'label': '七域完成度 = 基建成熟度',
        'source_path': 'docs/ROADMAP.md',
        'source_kind': 'HANDWRITTEN_MARKDOWN',
        'live': False,
        'domain_count': len(domains),
        'domains': domains,
    }
    out['readings'].append(seven_reading)

    for reading in out['readings']:
        if reading['live']:
            out['live_reading_count'] += 1
        else:
            out['static_reading_count'] += 1

    # 矛盾 ①：快照的台账口径 vs 实时台账
    stale = coverage_reading.get('stale_counts')
    if stale and ledger_reading['total'] is not None:
        if stale.get('total') != ledger_reading['total']:
            out['contradictions'].append({
                'kind': 'STALE_SNAPSHOT_VS_LIVE',
                'detail': ('入口页快照的台账口径 %s/%s 与实时台账 %s/%s 不一致'
                           % (stale.get('done'), stale.get('total'),
                              ledger_reading['done'], ledger_reading['total'])),
            })
    # 矛盾 ②：② 与 ① 同源 ⇒ ② 是 ① 的快照，不是另一个读数
    if coverage_reading.get('same_source_as_ledger'):
        out['contradictions'].append({
            'kind': 'READING_IS_SNAPSHOT_OF_OTHER_READING',
            'detail': ('「目标覆盖」的声明来源就是台账的 SSOT（%s）'
                       '⇒ 它不是独立读数，是同一份数据的另一时刻的快照'
                       % ledger_rel_path),
        })
    out['readable'] = True
    if out['live_reading_count'] == 1 and out['static_reading_count'] == 2:
        out['verdict'] = 'ONE_LIVE_TWO_STATIC'
        out['detail'] = ('三个「读数」里**只有一个是活的**（台账）；'
                         '「目标覆盖」是它的快照，「七域完成度」是手写的 markdown')
    elif out['live_reading_count'] == 3:
        out['verdict'] = 'ALL_LIVE'
    else:
        out['verdict'] = 'MIXED'
    # ⚠⚠⚥⚠▣ **§5.101：并列层** —— ⚠ **每个数带成色并排 ＋ 两两可比性机检**
    out['comparison'] = build_reading_comparison(out['readings'])
    return out


# ── 入口层 ───────────────────────────────────────────────────────────────
def read_crontab():
    """读本机 crontab —— **只读**，没有 crontab 时返回空串而不是报错。"""
    try:
        proc = _br.run_compat(['crontab', '-l'], capture_output=True,
                              text=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return ''
    return proc.stdout or ''


def parse_crontab_entries(text):
    """crontab ⇒ [{schedule, command}]（跳过注释与空行）。"""
    entries = []
    for line in (text or '').splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        parts = stripped.split(None, 5)
        if len(parts) < 6:
            continue
        entries.append({'schedule': ' '.join(parts[:5]), 'command': parts[5]})
    return entries


def parse_launchd_command(plist_path):
    """launchd plist 的 `Label` 与 `ProgramArguments` ⇒ (label, command)。

    解析不出来（plist 坏了 / 不是 plist / 没有 ProgramArguments）⇒ (None, None) ——
    调用方据此判「这条 launchd 不可判」，而不是假装它写了什么。
    """
    # ⚠⚠⚥⚠▣ **§5.150：读法走共享那份**（⚠ 唯一真源）——
    #   ⚠ **`plistlib` 的 XML 解析错不是 `OSError` / `ValueError`** ⇒ ⇒
    #     原来那句 `except (OSError, ValueError)` **挡不住** ⇒ ⇒ **整条读数链崩掉**
    #   ⚠ ⇒ ⇒ 现在【读不动就是读不动】（⚠ 返回 (None, None) ⇒ ⇒ 调用方判不可判）
    #   ⚠ ⇒ ⇒ 而且读法**像 launchd 一样宽松**（⚠ Apple 容忍的写法 expat 不认）
    read = _pr.read_plist(plist_path)
    if read.get('state') != 'OK':
        return None, None
    plist = read.get('data')
    if not isinstance(plist, dict):
        return None, None
    label = plist.get('Label')
    label = label if isinstance(label, str) else None
    args = plist.get('ProgramArguments')
    if not isinstance(args, list) or not args:
        return label, None
    return label, ' '.join(str(arg) for arg in args)


def scan_launchd_plists(launchd_dir, needles):
    """扫 `~/Library/LaunchAgents/*.plist`，找提到这些 needle 的条目。

    ⚠ 2026-10-26 补：以前只做**文本**匹配并返回 `{source, needle}` ——
    `ProgramArguments` 根本没被解析 ⇒ 调用方拿不到 command ⇒ chain 恒为空 ⇒
    `writes_target` 恒 False（→ `SCHEDULED_BUT_WRONG_ARTIFACT`）、
    解释器恒 UNKNOWN（→ `SCHEDULED_BUT_INTERPRETER_UNKNOWN`）。
    ⇒ **任何 launchd 方案今天都读不出绿，绿是假的。**
    现在把 `Label` 与 `ProgramArguments` 一起带出来，调用方能像 cron 条目一样追链。

    ⚠ 2026-10-26 再补：以前还**按文本命中过滤**（只返回提到 needle 的 plist）——
    真实例子 `materialize-agent-brief.py` 的文件名**不含** `agent-brief.json`
    ⇒ 那个作业**根本不会被看见** ⇒ 探针报 NO_SCHEDULER，而作业明明在跑。
    ⇒ 现在返回**全部** plist（`needle` 记文本命中，命中不到就是 None），
    「算不算调度」由调用方按**链**判定 —— 语义判定，不是文本判定。
    """
    hits = []
    if not launchd_dir or not os.path.isdir(launchd_dir):
        return hits
    try:
        names = sorted(os.listdir(launchd_dir))
    except OSError:
        return hits
    for name in names:
        if not name.endswith('.plist'):
            continue
        path = os.path.join(launchd_dir, name)
        body = read_text(path)
        if not body:
            continue
        matched = None
        for needle in needles:
            if needle in body:
                matched = needle
                break
        label, command = parse_launchd_command(path)
        hits.append({'source': path,
                     'needle': matched,
                     'label': label,
                     'command': command})
    return hits


def resolve_cron_interpreter(command, cron_path=DEFAULT_CRON_PATH):
    """cron 里的 `python3` 到底解析到哪个解释器。

    ⚠ cron 的 PATH 与交互 shell **不同** —— 默认只含 `/usr/bin:/bin`，
    于是裸 `python3` 落到 **系统自带的老版本**，而带绝对路径的落到 homebrew 新版。
    ⇒ 同一个 crontab 里可能同时存在两个 Python。
    """
    for match in RE_PY_TOKEN.finditer(command or ''):
        token = match.group(1)
        if token.startswith('/'):
            return {'token': token, 'absolute': True, 'resolved': token}
        for directory in (cron_path or '').split(os.pathsep):
            if not directory:
                continue
            candidate = os.path.join(directory, token)
            if os.path.exists(candidate):
                return {'token': token, 'absolute': False, 'resolved': candidate}
        return {'token': token, 'absolute': False, 'resolved': None}
    return None


def python_version(executable):
    """`python -V` ⇒ (major, minor)；跑不了返回 None。"""
    if not executable or not os.path.exists(executable):
        return None
    try:
        proc = _br.run_compat([executable, '-V'], capture_output=True,
                              text=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return None
    match = RE_PY_VERSION.search((proc.stdout or '') + (proc.stderr or ''))
    if not match:
        return None
    return (int(match.group(1)), int(match.group(2)))


def detect_min_python(script_text):
    """脚本需要的**最低 Python 版本** ⇒ (major, minor, 依据)。"""
    if not script_text:
        return None
    if RE_NEEDS_UTC.search(script_text):
        return (3, 11, 'from datetime import UTC')
    if RE_NEEDS_MATCH.search(script_text):
        return (3, 10, 'match 语句')
    return None


def extract_script_paths(command):
    """从一条命令/脚本里抽出它会执行的 .py 脚本路径（去掉引号）。"""
    paths = []
    for match in re.finditer(r'([^\s;&|)]+\.py)', command or ''):
        token = match.group(1).strip('"\'`')
        if not token or token.startswith('python') or token.startswith('/usr/bin/env'):
            continue
        paths.append(token)
    return paths


def script_output_paths(script_text):
    """脚本自己**声明要写**哪些产物（文件名）。"""
    outs = []
    if not script_text:
        return outs
    match = RE_SCRIPT_OUT.search(script_text)
    if match:
        outs.append(os.path.basename(match.group(1)))
    brief_match = RE_AGENT_BRIEF.search(script_text)
    if brief_match:
        name = _path_suffix(brief_match.group(1))
        if name:
            outs.append(os.path.basename(name))
    return outs


def resolve_producer_chain(command, producer_name, max_depth=2):
    """cron 命令 ⇒ 真正产出目标产物的脚本链（最多追 3 跳）。

    ⚠ 两条独立的坑，缺一条就会得出假结论：

      ① **相对路径要按 `cd` 的基准目录解** —— cron 命令常是
         `cd <dir> && python3 <script>.py`，`<script>.py` 是相对 `<dir>` 的。
      ② **调度跑的和被引用的常常不是同一个文件** —— crontab 跑的是
         `~/.local/share/zhixing-dashboard/panorama_cache.py`，它 import 的才是
         `~/Workspace/bin/panorama/panorama-collect.py`。
         只看 crontab 字面会得出「没有调度」的假结论。

    ⚠ 第三条：**import 到产出方 ≠ 写的是目标产物** —— 那条链 import 了
    `panorama-collect.py`，但它自己写的是 `panorama_cache.json`。
    ⇒ 每一跳都要记下**它自己写什么**（`writes`）。
    """
    chain = []
    seen = set()
    base = None
    cd_match = RE_CD_BASE.search(command or '')
    if cd_match:
        base = os.path.expanduser(cd_match.group(1))
    frontier = []
    for raw in extract_script_paths(command):
        if raw.startswith('/'):
            frontier.append(raw)
        else:
            frontier.append(os.path.join(base or os.getcwd(), raw))
    depth = 0
    while frontier and depth < max_depth:
        depth += 1
        nxt = []
        for path in frontier:
            if not path.endswith('.py') or path in seen:
                continue
            seen.add(path)
            body = read_text(path)
            writes = script_output_paths(body)
            chain.append({'path': path, 'readable': body is not None,
                          'references_producer': bool(
                              body and producer_name and producer_name in body),
                          'writes': writes})
            if body:
                for nested in extract_script_paths(body):
                    nested_path = os.path.expanduser(nested)
                    if not nested_path.startswith('/'):
                        nested_path = os.path.join(os.path.dirname(path),
                                                   nested_path)
                    nxt.append(nested_path)
        frontier = nxt
    return chain


_VERDICT_RANK = {
    'SCHEDULED_OK': 0,
    'SCHEDULED_BUT_INTERPRETER_TOO_OLD': 1,
    'SCHEDULED_BUT_INTERPRETER_UNKNOWN': 2,
    'SCHEDULED_BUT_WRONG_ARTIFACT': 3,
}


def _judge_entry(entry, needle, producer_stem, cron_path):
    """判定**单条**调度条目 ⇒ 该条目自己的结论。

    拆出来是为了能「逐条判定、取最好的一条」：以前只看 `scheduled[0]`，
    一条坏 crontab 能遮住一条好 launchd（顺序即真相）。
    """
    command = entry.get('command') or ''
    chain = entry.get('chain') or []
    # ⚠ **实际写出的产物 = 第一跳（真正被执行的那个脚本）声明的产物** ——
    #    后面几跳只是被 import 的模块，它们「能写」不等于这条调度「写了」。
    first_hop = chain[0] if chain else {}
    written = list(first_hop.get('writes') or [])
    writes_target = needle in written
    producer_reached = any(item.get('references_producer') for item in chain)
    scheduler_verdict = ('SCHEDULED' if writes_target
                          else 'SCHEDULED_BUT_WRONG_ARTIFACT')

    interpreter = resolve_cron_interpreter(command, cron_path)
    # ⚠ 版本要求取自「**真正写这个产物**的那一跳」（chain 里 writes 含 needle 的）——
    #    只认文件名匹配会在「调度的脚本不叫 producer 那个名字」的场景下取不到
    #    （required 恒 None ⇒ 解释器恒 UNKNOWN）。
    #    候选按优先级排，取**第一个能测出版本要求**的：既拿到真要求，
    #    也不因某一跳没写版本标记就把结论退化成「不可判」。
    candidates = []
    candidates.extend(item for item in chain
                      if needle in (item.get('writes') or []))
    candidates.extend(item for item in chain
                      if producer_stem
                      and os.path.splitext(os.path.basename(item['path']))[0] == producer_stem)
    candidates.extend(item for item in chain if item.get('references_producer'))
    target = None
    required = None
    for item in candidates:
        detected = detect_min_python(read_text(item['path']))
        if detected:
            required = detected
            target = item
            break
    if target is None and candidates:
        target = candidates[0]
    required_python = (
        {'major': required[0], 'minor': required[1], 'because': required[2]}
        if required else None)
    version = python_version(interpreter.get('resolved')) if interpreter else None
    if interpreter and required and version:
        interpreter_verdict = (
            'TOO_OLD' if (version[0], version[1]) < (required[0], required[1])
            else 'OK')
    else:
        interpreter_verdict = 'UNKNOWN'

    parts = []
    if not writes_target:
        parts.append('唯一在跑的链 import 了产出方，但**写的是别的文件**（%s）'
                     % (' · '.join(os.path.basename(p) for p in written) or '未知'))
    if interpreter_verdict == 'TOO_OLD':
        parts.append('`%s` 解析到 `%s`（Python %d.%d），而目标脚本需要 '
                     'Python %d.%d（%s）'
                     % (interpreter.get('token'), interpreter.get('resolved'),
                        version[0], version[1],
                        required[0], required[1], required[2]))
    elif interpreter_verdict == 'UNKNOWN' and interpreter:
        parts.append('解释器版本测不出来 ⇒ 不可判')
    elif interpreter_verdict == 'UNKNOWN' and not interpreter:
        parts.append('调度命令里没有可解析的解释器 ⇒ 不可判')

    if scheduler_verdict == 'SCHEDULED_BUT_WRONG_ARTIFACT':
        verdict = 'SCHEDULED_BUT_WRONG_ARTIFACT'
    elif interpreter_verdict == 'TOO_OLD':
        verdict = 'SCHEDULED_BUT_INTERPRETER_TOO_OLD'
    elif interpreter_verdict == 'UNKNOWN':
        verdict = 'SCHEDULED_BUT_INTERPRETER_UNKNOWN'
    else:
        verdict = 'SCHEDULED_OK'

    return {
        'source': entry.get('source'),
        'schedule': entry.get('schedule'),
        'command': command,
        'chain': chain,
        'scheduler_verdict': scheduler_verdict,
        'interpreter': interpreter,
        'required_python': required_python,
        'interpreter_verdict': interpreter_verdict,
        'artifacts_written': written,
        'writes_target_artifact': writes_target,
        'producer_reached': producer_reached,
        'verdict': verdict,
        'detail': '；'.join(parts) if parts else '调度链与解释器都正常',
    }


# ⚠⚠⚥⚠⚣ **§5.110：生产侧判据** ——
#   ⚠ **签名**（§5.110 记的那个「另一个假活」）：
#   ⚠ **revision sha 每轮都变（搬运侧是绿的），而内容里的数据时间冻结不变**
#   ⇒ ⇒ **⇒ 判据：窗口内最近发布的几个 revision，它们的数据时间有几种取值？**
#   ⚠ **1 种 ⇒ 生产侧冻结（搬运侧在搬尸体）** · **≥2 种 ⇒ 数据在前进**
PRODUCER_WINDOW_MINUTES = 90
PRODUCER_MIN_REVISIONS = 2
PRODUCER_MAX_REVISIONS = 40


def revision_data_time(revision_dir):
    """一个 revision 目录 ⇒ 它携带的【数据时间】。

    ⚠⚠⚥ **要的是「数据时间」，不是「续期时刻」** ——
    ⚠ 搬运侧（republisher）每 5 分钟把**同一份数据**重新包一层 ⇒ 续期时刻一直在走
    ⇒ ⇒ **而 revision 里的 `generated_at` 是【数据时间】**（搬运时保留 ——
    ⚠ materialize 日志里那一列就叫 `data_generated_at=`）
    ⇒ ⇒ ⚠ **拿「续期时刻」当判据 ⇒ 会把「数据冻结」看成「一切正常」**。
    """
    text = read_text(os.path.join(revision_dir, 'agent-brief.json'))
    if not text:
        return None
    try:
        payload = json.loads(text)
    except (ValueError, TypeError):
        return None
    prov = payload.get('provenance') or {}
    return prov.get('data_generated_at') or payload.get('generated_at')


def audit_producer(brief, revisions_dir=None, window_minutes=PRODUCER_WINDOW_MINUTES,
                   now=None, min_revisions=PRODUCER_MIN_REVISIONS,
                   max_revisions=PRODUCER_MAX_REVISIONS):
    """入口层的**生产侧**判据：「产它的那一环还活着吗」。

    ⚠⚠⚥ **为什么必须有这条**（§5.110）：⚠ `audit_entry` 答的是「**有没有调度**」
    ⇒ ⇒ ⚠ **「有调度」与「生产方活着」是两件事** ⇒ ⇒ ⚠ **那 2.8 天里搬运侧一直是绿的
    （`SCHEDULED_OK`），却搬着一份冻住的数据** ⇒ ⇒ ⚠⚠⚥ **⇒ 假绿**。

    ⚠ **revision 目录从产物自己定位**（`brief.provenance.source_path`）
    ⇒ ⇒ ⚠ **不写死路径**（⚠ **机器相对**：⚠ MBP 那侧直接写产物、**没有 revision 血统**
    ⇒ ⇒ ⇒ **⇒ 那边自然是「不可判」**，而「不可判」正是 §5.109 进声明层的那个取值）。
    """
    out = {
        'verdict': 'UNKNOWN',
        'reason': '',
        'frozen': None,            # ⚠ 1 = 没在产 · 0 = 在产 · None = 不可判
        'revisions_dir': revisions_dir,
        'revisions_scanned': 0,
        'revisions_in_window': 0,
        'distinct_data_times': 0,
        'newest_data_time': None,
        'oldest_data_time': None,
        'window_minutes': window_minutes,
    }
    if not revisions_dir:
        prov = (brief or {}).get('provenance') or {}
        src = prov.get('source_path')
        if not src:
            out['reason'] = ('产物没有 `provenance.source_path` ⇒ ⇒ '
                             '定位不到 revision 血统 ⇒ ⇒ **不可判**')
            return out
        # `<root>/revisions/<rev>/agent-brief.json` ⇒ `<root>/revisions`
        revisions_dir = os.path.dirname(os.path.dirname(src))
        out['revisions_dir'] = revisions_dir
    if not os.path.isdir(revisions_dir):
        out['reason'] = 'revision 目录不存在 ⇒ ⇒ **不可判**'
        return out
    try:
        names = sorted(os.listdir(revisions_dir))
    except OSError as exc:
        out['reason'] = ('revision 目录读不出来 ⇒ ⇒ **不可判**（%s）'
                         % type(exc).__name__)
        return out
    cands = []
    for name in names:
        path = os.path.join(revisions_dir, name)
        if not os.path.isdir(path):
            continue
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            continue
        cands.append((mtime, path))
    cands.sort(reverse=True)
    cands = cands[:max_revisions]
    out['revisions_scanned'] = len(cands)
    reference = now or datetime.now(timezone.utc)
    cutoff = reference.timestamp() - window_minutes * 60
    in_window = [item for item in cands if item[0] >= cutoff]
    out['revisions_in_window'] = len(in_window)
    if not cands:
        out['reason'] = 'revision 目录是空的 ⇒ ⇒ **不可判**'
        return out
    if len(in_window) < min_revisions:
        out['verdict'] = 'PRODUCER_STALLED'
        out['frozen'] = 1
        out['reason'] = ('窗口 %d 分钟内只有 %d 个 revision（总共 %d 个）⇒ ⇒ '
                         '**整条链在窗口内一声不吭** ⇒ ⇒ 没在产'
                         % (window_minutes, len(in_window), len(cands)))
        return out
    times = []
    for _mtime, path in in_window:
        stamp = revision_data_time(path)
        if stamp:
            times.append(stamp)
    distinct = sorted(set(times))
    out['distinct_data_times'] = len(distinct)
    out['newest_data_time'] = max(times) if times else None
    out['oldest_data_time'] = min(times) if times else None
    if len(distinct) <= 1:
        out['verdict'] = 'PRODUCER_FROZEN'
        out['frozen'] = 1
        out['reason'] = ('窗口 %d 分钟内 %d 个 revision，**数据时间只有 %d 种**（%s）'
                         '⇒ ⇒ **revision 在走、内容没走** ⇒ ⇒ **生产侧冻结**'
                         % (window_minutes, len(in_window), len(distinct),
                            out['newest_data_time'] or '—'))
        return out
    out['verdict'] = 'PRODUCER_ALIVE'
    out['frozen'] = 0
    out['reason'] = ('窗口 %d 分钟内 %d 个 revision，**数据时间有 %d 种** ⇒ ⇒ '
                     '**数据在前进** ⇒ ⇒ 生产侧活着'
                     % (window_minutes, len(in_window), len(distinct)))
    return out


def audit_entry(agent_brief, agent_brief_path, producer_source, producer_path,
                crontab_text, launchd_dir, cron_path, now,
                revisions_dir=None):
    """入口层对账：产物新鲜度 ＋ 到底有没有调度 ＋ 解释器版本够不够。"""
    out = {
        'readable': False,
        'artifact_path': agent_brief_path,
        'artifact_name': None,
        'generated_at': None,
        'age_days': None,
        'producer_source': producer_path,
        'scheduled_entries': [],
        'scheduler_verdict': 'UNKNOWN',
        'interpreter': None,
        'required_python': None,
        'interpreter_verdict': 'UNKNOWN',
        'log_error_evidence': None,
        'verdict': 'UNKNOWN',
        'detail': '',
        # ⚠⚠⚥⚠⚣ **§5.110：生产侧判据** —— ⚠ **「有没有调度」与「生产方活着吗」是两件事**
        'producer': None,
        'producer_frozen': None,
    }
    if producer_source:
        name_match = RE_AGENT_BRIEF.search(producer_source)
        if name_match:
            out['artifact_name'] = _path_suffix(name_match.group(1))
    if isinstance(agent_brief, dict):
        out['generated_at'] = agent_brief.get('generated_at')
        out['age_days'] = _age_days(agent_brief.get('generated_at'), now)
    out['readable'] = True

    # ⚠⚠⚥⚠⚣ **§5.110：生产侧判据** ——
    #   ⚠ **它与「有没有调度」无关** ⇒ ⇒ ⚠ **即使调度一条都没有，它也照样要判**
    #   ⇒ ⇒ ⚠ **否则 `NO_SCHEDULER` 那条早退路径会把生产侧的洞吞掉**
    out['producer'] = audit_producer(agent_brief, revisions_dir=revisions_dir, now=now)
    out['producer_frozen'] = out['producer'].get('frozen')

    entries = parse_crontab_entries(crontab_text)
    needle = out['artifact_name'] or 'agent-brief.json'
    producer_stem = os.path.splitext(os.path.basename(producer_path or ''))[0]
    scheduled = []
    for entry in entries:
        chain = resolve_producer_chain(entry['command'], producer_stem)
        if not chain:
            continue
        if any(item['references_producer'] for item in chain):
            scheduled.append({'source': 'crontab', 'schedule': entry['schedule'],
                              'command': entry['command'], 'chain': chain})
    for hit in scan_launchd_plists(launchd_dir, [producer_stem, needle]):
        launchd_command = hit.get('command')
        launchd_chain = (
            resolve_producer_chain(launchd_command, producer_stem)
            if launchd_command else [])
        if not launchd_chain:
            # 命令读不出来（plist 坏了 / 没有 ProgramArguments）⇒ **不可判**。
            # 但文本命中 needle 的仍要留证据 —— 丢证据比判红更糟。
            if not hit.get('needle'):
                continue
            scheduled.append({'source': 'launchd',
                              'schedule': hit.get('label') or hit['source'],
                              'command': None,
                              'chain': [],
                              'plist': hit['source']})
            continue
        launchd_writes = any(needle in (item.get('writes') or [])
                              for item in launchd_chain)
        launchd_refs = any(item.get('references_producer')
                           for item in launchd_chain)
        if not (launchd_writes or launchd_refs):
            # 与目标产物无关的 launchd 作业 ⇒ 不算调度（同 cron 的口径）。
            continue
        scheduled.append({'source': 'launchd',
                          'schedule': hit.get('label') or hit['source'],
                          'command': launchd_command,
                          'chain': launchd_chain,
                          'plist': hit['source']})
    out['scheduled_entries'] = scheduled

    if not scheduled:
        out['scheduler_verdict'] = 'NO_SCHEDULER'
        out['verdict'] = 'NO_SCHEDULER'
        out['detail'] = ('没有任何 crontab / launchd 条目在产出 `%s`'
                         % (out['artifact_name'] or 'agent-brief.json'))
        return out

    # ⚠ **逐条判定、取最好的一条** —— 以前只看 `scheduled[0]` ⇒
    #    一条坏 crontab 能遮住一条好 launchd（顺序即真相）。
    judged = [_judge_entry(entry, needle, producer_stem, cron_path)
              for entry in scheduled]
    judged.sort(key=lambda item: _VERDICT_RANK.get(item['verdict'], 99))
    best = judged[0]
    out['scheduler_verdict'] = best['scheduler_verdict']
    out['interpreter'] = best['interpreter']
    out['required_python'] = best['required_python']
    out['interpreter_verdict'] = best['interpreter_verdict']
    out['artifacts_written'] = best['artifacts_written']
    out['writes_target_artifact'] = best['writes_target_artifact']
    out['producer_reached'] = best['producer_reached']
    out['producer_chain'] = best['chain']
    out['verdict'] = best['verdict']
    out['detail'] = best['detail']
    out['entry_verdicts'] = [
        {'source': item['source'], 'schedule': item['schedule'],
         'verdict': item['verdict']} for item in judged]
    command = best['command']

    # 日志旁证：cron 条目自己写的日志路径
    log_match = RE_LOG_REDIRECT.search(command)
    if log_match:
        log_path = os.path.expanduser(log_match.group(1))
        body = read_text(log_path)
        if body:
            tail = '\n'.join(body.splitlines()[-30:])
            error_lines = [line for line in tail.splitlines()
                           if 'Error' in line or 'error' in line]
            out['log_error_evidence'] = {
                'log_path': log_path,
                'log_bytes': len(body.encode('utf-8', 'replace')),
                'last_error': error_lines[-1] if error_lines else None,
            }
    return out


# ── 渲染 ─────────────────────────────────────────────────────────────────
def render(data):
    lines = ['规划层只读探针 —— 「一套日历 + 三个读数 + 一个入口」今天成立吗',
             '=' * 60]
    cal = data.get('calendar') or {}
    if cal:
        lines.append('  日历层: %s · 判据 `%s`' % (
            cal.get('calendar_kind'), 'Plan 季度 | 日历 | 唯一验收问题'))
        lines.append('    今天在窗口: **%s** · 蓝图自标战略时间: %s' % (
            cal.get('today_quarter'), cal.get('strategic_time_state')))
        lines.append('    A1 台账窗口重同步: **%s**' % cal.get('resync_verdict'))
        if cal.get('premature_done_quarters'):
            lines.append('    ⚠ 台账把日历**还没到**的窗口记成 done: %s'
                         '（共 %s 条 bet）' % (
                             ' · '.join(cal['premature_done_quarters']),
                             cal.get('premature_done_bet_count')))
        if cal.get('ledger_windows_without_calendar'):
            lines.append('    ⚠ 台账有 %s 个窗口，日历里**没有对应行**' % len(
                cal['ledger_windows_without_calendar']))
        for item in (cal.get('acceptance_questions') or [])[:6]:
            lines.append('    · %s 验收问题: %s' % (item.get('quarter'),
                                                   item.get('question')))
    rd = data.get('readings') or {}
    if rd:
        lines.append('  读数层: 判定 **%s** · 活 %s / 静态 %s' % (
            rd.get('verdict'), rd.get('live_reading_count'),
            rd.get('static_reading_count')))
        for reading in rd.get('readings') or []:
            extra = ''
            if reading.get('same_source_as_ledger') is True:
                extra = ' · ⚠ **与台账同源**'
            elif reading.get('same_source_as_ledger') is False:
                extra = ' · 与台账不同源'
            age = reading.get('age_days')
            if age is not None:
                extra += ' · 年龄 %s 天' % age
            lines.append('    · %s —— %s%s' % (
                reading.get('label'), reading.get('source_kind'), extra))
            if reading.get('total') is not None:
                lines.append('      台账口径: %s 条 · done %s' % (
                    reading.get('total'), reading.get('done')))
            if reading.get('stale_counts'):
                lines.append('      快照口径: %s 条 · done %s' % (
                    reading['stale_counts'].get('total'),
                    reading['stale_counts'].get('done')))
            if reading.get('machine_readable'):
                mr = reading['machine_readable']
                lines.append('      机读出口: **%s** · %s' % (
                    mr.get('verdict'), mr.get('detail')))
            if reading.get('domain_count') is not None:
                lines.append('      七域: %s 个 · 完成度是 markdown 里的字面百分比' % (
                    reading.get('domain_count')))
        for conflict in rd.get('contradictions') or []:
            lines.append('    ⚠ **矛盾**: %s' % conflict.get('detail'))
        # ⚠⚠⚥⚠▣ **§5.101：并列块** —— ⚠ **每个数带成色并排 ＋ 可比性标注**
        cmp_ = rd.get('comparison') or {}
        if cmp_.get('readable'):
            lines.append('    ▦ **并列**（⚠ **B1 的题眼：三个数不是同一件事**）'
                         ' · 判定 **%s** · 可比的对 **%s**'
                         % (cmp_.get('verdict'), cmp_.get('comparable_pair_count')))
            for line in cmp_.get('brief_block') or []:
                lines.append('      · %s' % line)
    entry = data.get('entry') or {}
    if entry:
        lines.append('  入口层: 判定 **%s**' % entry.get('verdict'))
        lines.append('    产物: %s · generated_at %s · 年龄 %s 天' % (
            entry.get('artifact_name'), entry.get('generated_at'),
            entry.get('age_days')))
        lines.append('    调度: **%s**（%s 条命中）' % (
            entry.get('scheduler_verdict'),
            len(entry.get('scheduled_entries') or [])))
        # ⚠⚠⚥⚠⚣ **§5.110：生产侧判据** ——
        #   ⚠ **「有调度」不等于「生产方活着」** ⇒ ⇒ ⚠ **两行都要看**
        prod = entry.get('producer') or {}
        if prod:
            lines.append('    生产侧: 判定 **%s**（%s）' % (
                prod.get('verdict'), prod.get('reason') or ''))
            lines.append('      窗口 %s 分钟内 %s 个 revision · 数据时间 %s 种'
                         '（最新 %s）' % (
                             prod.get('window_minutes'),
                             prod.get('revisions_in_window'),
                             prod.get('distinct_data_times'),
                             prod.get('newest_data_time') or '—'))
        for item in (entry.get('scheduled_entries') or [])[:2]:
            lines.append('    · [%s] %s' % (item.get('schedule'),
                                           (item.get('command') or '')[:110]))
        for hop in (entry.get('producer_chain') or [])[:4]:
            lines.append('      ↳ %s%s%s' % (
                hop.get('path'),
                '  ← 引用 producer' if hop.get('references_producer') else '',
                ('  → 写 %s' % ' · '.join(hop['writes']))
                if hop.get('writes') else ''))
        interp = entry.get('interpreter') or {}
        if interp:
            lines.append('    解释器: `%s` ⇒ `%s`' % (
                interp.get('token'), interp.get('resolved')))
        if entry.get('required_python'):
            req = entry['required_python']
            lines.append('    目标脚本需要: Python %s.%s（%s）' % (
                req.get('major'), req.get('minor'), req.get('because')))
        if entry.get('detail'):
            lines.append('    %s' % entry.get('detail'))
        evidence = entry.get('log_error_evidence')
        if evidence:
            lines.append('    ⚠ 日志旁证: %s（%s 字节）' % (
                evidence.get('log_path'), evidence.get('log_bytes')))
            if evidence.get('last_error'):
                lines.append('      %s' % evidence.get('last_error')[:140])
    lines.extend(_dvm.render_declared_section(data.get('declared_vs_measured'),
        '方案声明 vs 本机读数（§5.85）'))
    return '\n'.join(lines)


# ── 主流程 ───────────────────────────────────────────────────────────────
def build_report(workspace=None, blueprint_path=None, roadmap_path=None,
                 agent_brief_path=None, tool_path=None, producer_path=None,
                 crontab_text=None, launchd_dir=None, cron_path=DEFAULT_CRON_PATH,
                 now=None, revisions_dir=None):
    """跑三个角度，组装报告。**所有外部路径都可注入**（CI 必须能跑）。"""
    workspace = os.path.expanduser(workspace or os.path.join('~', 'Workspace'))
    now = now or datetime.now(timezone.utc)

    tool_source = read_text(tool_path) if tool_path else None
    ledger_rel = derive_ledger_rel_path(tool_source)
    ledger_path = os.path.join(workspace, ledger_rel) if ledger_rel else None
    ledger_text = read_text(ledger_path)
    bets = parse_ledger_bets(ledger_text)
    stats = ledger_window_stats(bets) if bets is not None else {}

    blueprint_text = read_text(blueprint_path)
    roadmap_text = read_text(roadmap_path)

    brief_path = agent_brief_path
    producer_src = read_text(producer_path) if producer_path else None
    if brief_path is None and producer_src:
        derived_dir, derived_name = derive_artifact_paths(producer_src, workspace)
        if derived_dir and derived_name:
            brief_path = os.path.join(derived_dir, derived_name)
    brief_text = read_text(brief_path)
    agent_brief = None
    if brief_text:
        try:
            agent_brief = json.loads(brief_text)
        except (ValueError, TypeError):
            agent_brief = None

    producer_source = read_text(producer_path) if producer_path else None
    if crontab_text is None:
        crontab_text = read_crontab()

    report = {}
    report['calendar'] = audit_calendar(blueprint_text, stats, now)
    readings = audit_readings(bets, stats, agent_brief, roadmap_text,
                              ledger_rel, brief_path, now)
    if tool_source:
        readings['readings'][0]['machine_readable'] = predict_json_export(
            bets, tool_source)
    report['readings'] = readings
    report['entry'] = audit_entry(agent_brief, brief_path, producer_source,
                                  producer_path, crontab_text, launchd_dir,
                                  cron_path, now, revisions_dir=revisions_dir)
    report['meta'] = {
        # ⚠⚠⚠ **§5.62 订正**：这个键此前装的是 **`os.uname().nodename`** ——
        #   而 `measured_from` 在**文档机检**里是**日期** ⇒ **同名不同义**
        #   ⇒ 这里改回本义（测量时刻）；**「哪台机器」归 `machine_id`**。
        'measured_from': measured_from(),
        'machine_id': machine_id(),
        'generated_at': now.isoformat(),
        'workspace': workspace,
        'ledger_rel_path': ledger_rel,
        'ledger_path': ledger_path,
        'blueprint_path': blueprint_path,
        'roadmap_path': roadmap_path,
        'agent_brief_path': brief_path,
        'producer_path': producer_path,
    }
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='规划层只读探针（§4.7「一套日历 + 三个读数 + 一个入口」）')
    parser.add_argument('--mode', default='all',
                        choices=['calendar', 'readings', 'entry', 'all'])
    parser.add_argument('--workspace', default=None,
                        help='omostation 工作区根（默认 ~/Workspace）')
    parser.add_argument('--blueprint', default=None, help='蓝图 markdown 路径')
    parser.add_argument('--roadmap', default=None, help='ROADMAP.md 路径')
    parser.add_argument('--agent-brief', default=None, help='agent-brief.json 路径')
    parser.add_argument('--tool', default=None, help='bet-ledger.py 路径')
    parser.add_argument('--producer', default=None,
                        help='产出 agent-brief.json 的脚本路径')
    parser.add_argument('--crontab-file', default=None,
                        help='crontab 文本文件（不给就读本机 crontab）')
    parser.add_argument('--launchd-dir', default=None,
                        help='launchd LaunchAgents 目录（不给就用本机默认）')
    parser.add_argument('--cron-path', default=DEFAULT_CRON_PATH,
                        help='cron 的 PATH（默认 %s）' % DEFAULT_CRON_PATH)
    # ⚠⚠⚥⚠⚣ **§5.110：revision 目录【可注入】** ——
    #   ⚠ **默认不给** ⇒ ⇒ **由产物自己的 `provenance.source_path` 定位**
    #   ⇒ ⇒ ⚠ **不写死路径**（⚠ **机器相对**：MBP 那侧没有 revision 血统 ⇒ 不可判）
    #   ⇒ ⇒ ✅ **可注入 ⇒ CI hermetic**
    parser.add_argument('--revisions-dir', default=None,
                        help='dashboard revision 目录（不给则由产物 provenance 定位）')
    parser.add_argument('--json', action='store_true')
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：方案文档路径【可注入】** ——
    #   ⚠ **默认指向本仓的方案文档**（§5.84 的唯一真源）
    #   ⇒ ⇒ ✅ **可注入 ⇒ CI hermetic**（合成夹具不用碰真文档）
    parser.add_argument('--plan-doc', default=None,
                    help='方案文档路径（默认本仓 docs/2026-10-22-GLOBAL-ITERATION-PLAN.md）')
    args = parser.parse_args(argv)

    workspace = os.path.expanduser(args.workspace or os.path.join('~', 'Workspace'))
    blueprint = args.blueprint or os.path.join(
        workspace, 'docs', 'plans', '2026-08-25-y1-value-loop-phase.md')
    roadmap = args.roadmap or os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'docs', 'ROADMAP.md')
    tool = args.tool or os.path.join(workspace, 'bin', 'plan', 'bet-ledger.py')
    producer = args.producer or os.path.join(
        workspace, 'bin', 'panorama', 'panorama-collect.py')
    launchd_dir = args.launchd_dir or os.path.expanduser(
        os.path.join('~', 'Library', 'LaunchAgents'))
    crontab_text = None
    if args.crontab_file:
        crontab_text = read_text(args.crontab_file)
        if crontab_text is None:
            print('读不到 crontab 文件: %s' % args.crontab_file, file=sys.stderr)
            return 1

    report = build_report(workspace=workspace, blueprint_path=blueprint,
                          roadmap_path=roadmap, agent_brief_path=args.agent_brief,
                          tool_path=tool, producer_path=producer,
                          crontab_text=crontab_text, launchd_dir=launchd_dir,
                          cron_path=args.cron_path, revisions_dir=args.revisions_dir)

    if args.mode != 'all':
        report = {args.mode: report.get(args.mode), 'meta': report.get('meta')}
    # ⚠⚠⚠ **读数必须自带出处**（§5.62）：测量时刻 + 机器身份。
    plan_doc = os.path.abspath(os.path.expanduser(
        args.plan_doc or _dvm.default_plan_path()))
    report['provenance'] = provenance()
    # ⚠⚠⚥⚠▣⚠▣ **§5.85：第 14 面（「方案声明 vs 本机读数」）接上本探针** ——
    #   ⚠ **比较逻辑在共享实现里**（`scripts/_declared_vs_measured.py`）
    #   ⇒ ⇒ ⚠ **本探针只提供两样东西**：① **自己的白名单** ② **自己的读数段**
    #   ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）
    #   ⚠⚠⚥⚠▣⚠▣ **判定只进报告层，不进退出码** —— ⚠ **CI 上的读数必然与本机不同**
    #   ⇒ ⇒ ⚠ **拿它当门禁就是恒红**（§7 表头明写）
    report['declared_vs_measured'] = declared_section(report, plan_doc)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    else:
        print(render(report))
    return 0


if __name__ == '__main__':
    sys.exit(main())
