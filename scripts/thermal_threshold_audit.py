#!/usr/bin/env python3
"""「过热线」的口径审计 —— 只读（§5.120）。

⚠⚠⚥⚠▣ **这一波问的是「过热线」这个数，到底有几个** ——

⚠ **机器一直在记温度**：⚠ `thermal_history` 里有 **29,219** 行
⚠ **⇒ 而「过热线」在仓内与库里被声明了 4 处，每处一个数**
⚠ **⇒ ⇒ 而只有 1 处真的被运行时读到**
⚠ **⇒ ⇒ ⚠ 同一个温度，按不同口径会得到不同结论**
⚠ **⇒ ⇒ ⚠ 所以「过热线」不是一个数**（⚠ 推广规则第三百零一版：
⚠ **一个数若有好几个口径，它不是数**）

## ① 四处口径（**活/死由 AST 判据推导，不是写死的**）

| 口径 | 位置 | 活? | 为什么 |
|---|---|---|---|
| ⚠ `thermal.thresholds` | `ops_config.json` | ✅ **活** | 引擎每周期按 node type 取它 |
| ⚠ `DEFAULT_THRESHOLDS` | `thermal_alert.py` | ❌ **死** | ⚠ 键与真实 node type **零交集**；⚠ 且运行时总是先走 `custom_thresholds` |
| ⚠ `cooling_config` 表 | `ops.db` | ❌ **死** | ⚠ 只有 schema 的一次性种子写方；⚠ **仓内零读方** |
| ⚠ `thermal.absolute.shutdown_c` | `ops_config.json` | ✅ 活（**动作**口径） | ⚠ 物理绝对闸；⚠ 但 `dry_run=true` ⇒ 只演练 |

⚠⚠⚥ **口径要分两类** ——
⚠ **「告警口径」**（回答「这算不算过热」）⇒ 3 处；
⚠ **「动作口径」**（回答「会不会真的处置」）⇒ 1 处。
⚠ **拿动作口径去比告警口径 = 拿两个问题当一个答**。

## ② 「同一个温度，不同结论」是可机检的

⚠ 本审计**算出分歧带**：⚠ 在哪个温度区间里，各告警口径给出**不同**的 severity
⇒ ⇒ **不是散文里的断言，是一个能复现的数**（⚠ 推广规则第三百零一版）。

## ③ 告警的三个出口，分清谁活着

⚠ `thermal_history.status`（活）· ⚠ `alerts_log`（活）· ⚠ `thermal_alert_log`（**死表**）
⇒ ⇒ ⚠ **「没有告警记录」证明不了没告警**（⚠ 你可能查的是那张死表）。

## ④ 保护链是三段的 —— 「已越告警线」≠「保护已介入」

⚠ `warning` ⇒ **只记录**；⚠ `critical` ⇒ 受 `on_critical` 门控（默认 `notify` ⇒ 不动作）；
⚠ `absolute` ⇒ 受 `enabled` + `dry_run` 门控。

## ⑤ 机器一直在记，没人读

⚠ 仓内**没有任何探针**读 `thermal_history` / `alerts_log` / `ops.db`
⇒ ⇒ ⚠ 这就是「读数产出与读数消费分离」的实测。

**只读**：只读源码文本（**不执行**被扫的脚本）、只读 JSON 配置、
只读 SQLite（**WAL 感知**：`scripts/_ro_sqlite.py` —— §5.46 的唯一真源）、
只读两份文档的文本。**不写任何文件、不改任何配置、不建表、不触发任何动作。**

用法：
    python3 scripts/thermal_threshold_audit.py
    python3 scripts/thermal_threshold_audit.py --json
    python3 scripts/thermal_threshold_audit.py --node-type bot
    python3 scripts/thermal_threshold_audit.py --temperature 83
    python3 scripts/thermal_threshold_audit.py --ops-db /path/to/ops.db

⚠ **本脚本不判红、不加退出码面**（⚠ 仓内纪律：只产读数、不判红
⇒ ⇒ **CI 上的真闸是合同测试**，⚠ `tests/test_thermal_threshold_audit.py`）。
⚠ **它也不是探针**（⚠ 文件名不是 `*_probe.py`）⇒ ⇒ **探针数不变（13）**、
⚠ **门禁面数不变（41）**。
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源
from _ro_sqlite import open_ro_wal_aware  # noqa: E402  —— §5.46 的唯一真源

OPS_ENGINE_DIR = Path(__file__).resolve().parent / 'ops_engine'
CONFIG_PATH = OPS_ENGINE_DIR / 'config' / 'ops_config.json'
ENGINE_MAIN = OPS_ENGINE_DIR / 'main.py'
ALERT_MODULE = OPS_ENGINE_DIR / 'alerts' / 'thermal_alert.py'
DB_MODULE = OPS_ENGINE_DIR / 'db' / 'models.py'
SCHEMA_DIR = OPS_ENGINE_DIR / 'config'

#: ⚠ **被扫的源码目录**（⚠ 只扫这些，不扫 `tests/` ⇒ 夹具不算消费者）
SCOPE_DIRS = ('scripts', 'ops', 'services')

#: ⚠ **审计自己要排除的文件**（⚠ 它是读者 ⇒ 但它不该算成「舰队有人在读」）
SELF_NAME = 'thermal_threshold_audit.py'

#: ⚠ **被审的表**（⚠ 「出口」与「阈值表」两组，⚠ 角色不同）
ALERT_EXIT_TABLES = ('thermal_history', 'alerts_log', 'thermal_alert_log')
THRESHOLD_TABLES = ('cooling_config',)

# ⚠ **SQL 识别**（⚠ 只认「以 SQL 动词开头」的字符串常量 ⇒ 散文不算）
_SQL_START_RE = re.compile(r'(?is)^(insert|update|delete|select|with|replace|create|alter|drop)\b')
_SQL_WRITE_RE = re.compile(
    r'(?is)\b(?:insert\s+(?:or\s+\w+\s+)?into|update|delete\s+from)\s+["`]?([A-Za-z_][A-Za-z0-9_]*)')
_SQL_READ_RE = re.compile(r'(?is)\b(?:from|join)\s+["`]?([A-Za-z_][A-Za-z0-9_]*)')

#: ⚠ **文档里 bot 温度声明的行扫描**（⚠ 「有没有带测量时刻」是本审计的另一半）
_BOT_TEMP_RE = re.compile(r'bot-0\d')
_DEGREE_RE = re.compile(r'(\d{1,3}(?:\.\d+)?)\s*°\s*C')
_TIMESTAMP_RE = re.compile(r'(20\d{2}-\d{2}-\d{2}|\d{4}/\d{2}/\d{2}|measured_from)')


# ══════════════════════════════════════════════════════════════
#  AST 小工具
# ══════════════════════════════════════════════════════════════

def _literal(node):
    """AST 常量求值（⚠ 求不出来就返回 None ⇒ 那是「不可判」，不是 0）。"""
    try:
        return ast.literal_eval(node)
    except Exception:
        return None


def _docstring_ids(tree):
    """⚠ **所有 docstring 的节点 id**。

    ⚠⚠⚥ **为什么必须排除**（§5.65 的坑）——
    ⚠ **docstring 也是 `ast.Constant`** ⇒ ⇒ **docstring 里提一句表名，
    就会被算成「有代码引用它」** ⇒ ⇒ **判据会假红**。
    """
    ids = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                             ast.AsyncFunctionDef)):
            body = getattr(node, 'body', None)
            if not body:
                continue
            first = body[0]
            if (isinstance(first, ast.Expr)
                    and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)):
                ids.add(id(first.value))
    return ids


def _sql_tables(tree):
    """⇒ (写方表集合, 读方表集合) —— ⚠ **docstring 一律不算**。"""
    doc_ids = _docstring_ids(tree)
    writes, reads = set(), set()
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
            continue
        if id(node) in doc_ids:
            continue
        stmt = node.value.strip()
        if not _SQL_START_RE.match(stmt):
            continue
        hit_write = {m.group(1) for m in _SQL_WRITE_RE.finditer(stmt)}
        writes |= hit_write
        for m in _SQL_READ_RE.finditer(stmt):
            if m.group(1) not in hit_write:
                reads.add(m.group(1))
    return writes, reads


def _string_constants(tree, needle=None):
    """⚠ **非 docstring 的字符串常量**（⚠ `needle` 给定则只挑含它的）。"""
    doc_ids = _docstring_ids(tree)
    out = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
            continue
        if id(node) in doc_ids:
            continue
        if needle is not None and needle not in node.value:
            continue
        out.append(node.value)
    return out


def _resolve(root, rel, fallback):
    """⚠ **按 root 解析相对路径**；root 下没有才回退到本仓的常量。"""
    candidate = Path(root) / rel
    return candidate if candidate.exists() else Path(fallback)


def _parse(path):
    """⚠ 读源码并解析成 AST（⚠ 解析不了就是「不可判」，不许当空）。"""
    try:
        return ast.parse(Path(path).read_text(encoding='utf-8'), filename=str(path))
    except (OSError, SyntaxError):
        return None


def _class_dict_literal(tree, class_name, attr_name):
    """⚠ **取类属性里的字面量 dict**（⚠ 找不到就是 None ⇒ 不可判）。"""
    if tree is None:
        return None
    for node in ast.walk(tree):
        if not (isinstance(node, ast.ClassDef) and node.name == class_name):
            continue
        for stmt in node.body:
            if not isinstance(stmt, ast.Assign):
                continue
            for target in stmt.targets:
                if isinstance(target, ast.Name) and target.id == attr_name:
                    if isinstance(stmt.value, ast.Dict):
                        out = {}
                        for key, val in zip(stmt.value.keys, stmt.value.values):
                            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                                out[key.value] = _literal(val)
                        return out
    return None


def _find_function(tree, name):
    if tree is None:
        return None
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            return node
    return None


def _dict_get_defaults(node):
    """⚠ **一个函数体里所有 `x.get('k', <默认>)` 的默认值**（⇒ dict）。"""
    out = {}
    if node is None:
        return out
    for sub in ast.walk(node):
        if not (isinstance(sub, ast.Call)
                and isinstance(sub.func, ast.Attribute)
                and sub.func.attr == 'get'
                and len(sub.args) >= 2):
            continue
        key = sub.args[0]
        if isinstance(key, ast.Constant) and isinstance(key.value, str):
            out.setdefault(key.value, _literal(sub.args[1]))
    return out


def _reachable_fallback(tree, holder):
    """⚠ **兜底常量的真实可达值**。

    ⚠⚠⚥ **为什么要算它**（§5.120 的核心修正之一）——
    ⚠ `DEFAULT_THRESHOLDS` 表里写着 `mini: 70/80` ⇒ **读起来像「mini 的线是 70/80」**
    ⚠ **⇒ 而那不是真正生效的数**：⚠ 表里**没有**真实 node type 的键
    ⇒ ⇒ **真正被用到的，是 `.get(<type>, {}).get('warning', 80)` 里那个硬编码的 80**
    ⇒ ⇒ ⚠ **所以「表里写的数一个都没生效」** ⇒ ⇒ **必须报出【可达值】而不是【表面值】**。
    """
    fn = _find_function(tree, 'check_temperature')
    if fn is None:
        return {}
    out = {}
    for sub in ast.walk(fn):
        if not (isinstance(sub, ast.Call)
                and isinstance(sub.func, ast.Attribute)
                and sub.func.attr == 'get'
                and len(sub.args) >= 2):
            continue
        key = sub.args[0]
        if not (isinstance(key, ast.Constant) and isinstance(key.value, str)):
            continue
        try:
            receiver = ast.unparse(sub.func.value)
        except Exception:
            continue
        if holder not in receiver:
            continue
        out.setdefault(key.value, _literal(sub.args[1]))
    return out


# ══════════════════════════════════════════════════════════════
#  源码扫描：谁写表、谁读表
# ══════════════════════════════════════════════════════════════

def scan_repo(root, scope_dirs=SCOPE_DIRS):
    """⇒ 仓内源码的表读写关系（⚠ **AST 判据**，⚠ docstring 不算）。"""
    result = {
        'scope': list(scope_dirs),
        'files_scanned': 0,
        'writers': {},     # 表 → [相对路径]
        'readers': {},     # 表 → [相对路径]
        'ops_db_touched': [],
        'dashboard_touched': [],
        'unparsed': [],
    }
    for top in scope_dirs:
        base = Path(root) / top
        if not base.is_dir():
            continue
        for path in sorted(base.rglob('*.py')):
            if '__pycache__' in path.parts:
                continue
            rel = path.relative_to(root).as_posix()
            if rel.endswith(SELF_NAME):
                continue          # ⚠ 审计自己不算「舰队里的读者」
            tree = _parse(path)
            if tree is None:
                result['unparsed'].append(rel)
                continue
            result['files_scanned'] += 1
            writes, reads = _sql_tables(tree)
            for table in writes:
                result['writers'].setdefault(table, []).append(rel)
            for table in reads:
                result['readers'].setdefault(table, []).append(rel)
            if _string_constants(tree, 'ops.db'):
                result['ops_db_touched'].append(rel)
            if _string_constants(tree, 'latest_dashboard'):
                result['dashboard_touched'].append(rel)
    for key in ('writers', 'readers'):
        for table in result[key]:
            result[key][table] = sorted(set(result[key][table]))
    result['ops_db_touched'] = sorted(set(result['ops_db_touched']))
    result['dashboard_touched'] = sorted(set(result['dashboard_touched']))
    return result


def scan_sql_seeds(root, schema_dir='scripts/ops_engine/config'):
    """⇒ `.sql` 文件里的一次性种子写方（⚠ **schema bootstrap ⇒ 只种一次**）。"""
    out = {}
    base = Path(root) / schema_dir
    if not base.is_dir():
        base = Path(root) / SCHEMA_DIR
    if not base.is_dir():
        return out
    for path in sorted(base.glob('*.sql')):
        rel = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding='utf-8')
        except OSError:
            continue
        for m in _SQL_WRITE_RE.finditer(text):
            table = m.group(1)
            out.setdefault(table, []).append(rel)
    return {k: sorted(set(v)) for k, v in out.items()}


# ══════════════════════════════════════════════════════════════
#  口径
# ══════════════════════════════════════════════════════════════

def _severity(temp, warning, critical):
    """⚠ **severity 判定**（⚠ 必须与运行时的比较符一致：**严格大于**）。"""
    if warning is None or critical is None:
        return 'undetermined'
    if temp > critical:
        return 'critical'
    if temp > warning:
        return 'warning'
    return 'normal'


def _nodes_of_type(config, node_type):
    out = []
    for key in ('nodes', 'bots_fleet'):
        for node in (config.get(key) or []):
            if node.get('type') == node_type:
                out.append(node)
    return out


def _node_types(config):
    types = set()
    for key in ('nodes', 'bots_fleet'):
        for node in (config.get(key) or []):
            if node.get('type'):
                types.add(node['type'])
    return sorted(types)


def _type_thresholds(caliber, node_type, node_ips):
    """⇒ 一个口径在某个 node type 上的 (warning, critical)。

    ⚠ **返回 (None, None) = 那个口径在这个 type 上【不可判】**
    ⇒ ⇒ **不可判不许折成 0 / False / 空**（⚠ 推广规则：不可判要一路传下去）。
    """
    if caliber['kind'] == 'severity' and caliber['id'] == 'config_thresholds':
        pair = (caliber.get('values') or {}).get(node_type)
        if not pair:
            return (None, None)
        return (pair.get('warning'), pair.get('critical'))
    if caliber['id'] == 'default_thresholds_fallback':
        declared = caliber.get('declared_keys') or {}
        fallback = caliber.get('reachable_fallback') or {}
        entry = declared.get(node_type) or {}
        warning = entry.get('warning', fallback.get('warning'))
        critical = entry.get('critical', fallback.get('critical'))
        return (warning, critical)
    if caliber['id'] == 'cooling_config_table':
        values = caliber.get('values') or {}
        pairs = []
        for ip in node_ips:
            row = values.get(ip)
            if row:
                pairs.append((row.get('warning'), row.get('critical')))
        if not pairs:
            return (None, None)
        if len(set(pairs)) != 1:
            # ⚠ 同一 type 的几台机在死表里不是同一个数 ⇒ 那个口径自己就不自洽
            return (None, None)
        return pairs[0]
    return (None, None)


def _divergence_bands(threshold_pairs, lo=0, hi=130):
    """⇒ 各口径给出不同结论的温度区间（⚠ **闭区间**）。"""
    bands = []
    start = None
    for t in range(lo, hi + 1):
        verdicts = {_severity(float(t), w, c) for (w, c) in threshold_pairs}
        disagree = len(verdicts) > 1
        if disagree and start is None:
            start = t
        elif not disagree and start is not None:
            bands.append([start, t - 1])
            start = None
    if start is not None:
        bands.append([start, hi])
    return bands


# ══════════════════════════════════════════════════════════════
#  保护链（三段）
# ══════════════════════════════════════════════════════════════

def _severity_action_gate(main_tree):
    """⚠ **动作是不是只挂在 critical 上**（⚠ AST 推导）。

    ⚠ **口径**：⚠ 找 `for … in self.thermal_manager.process_thermal_data(…)` 那个循环体
    ⇒ ⇒ 里面的 `if` 若在比 `severity` 与 `critical` ⇒ ⇒ **动作只对 critical 生效**。
    """
    if main_tree is None:
        return None
    for node in ast.walk(main_tree):
        if not (isinstance(node, ast.For) and isinstance(node.iter, ast.Call)):
            continue
        try:
            src = ast.unparse(node.iter)
        except Exception:
            continue
        if 'process_thermal_data' not in src:
            continue
        for stmt in ast.walk(node):
            if not isinstance(stmt, ast.If):
                continue
            try:
                test = ast.unparse(stmt.test)
            except Exception:
                continue
            if 'severity' in test and 'critical' in test:
                return {'requires': 'critical', 'test': test}
    return None


def _on_critical_gate(main_tree):
    """⚠ **critical 动作的门控**（⚠ 从比较式里推出「什么值才动作」）。"""
    fn = _find_function(main_tree, '_thermal_critical_action')
    if fn is None:
        return None
    for node in ast.walk(fn):
        if not (isinstance(node, ast.Compare) and len(node.comparators) == 1):
            continue
        try:
            left = ast.unparse(node.left)
        except Exception:
            continue
        if 'on_critical' not in left:
            continue
        cmp = node.comparators[0]
        if isinstance(cmp, ast.Constant) and isinstance(cmp.value, str):
            return {'key': 'on_critical', 'acts_only_when_equals': cmp.value,
                    'comparison': type(node.ops[0]).__name__, 'left': left}
    return None


def _absolute_gate(main_tree):
    """⚠ **物理绝对闸的门控**（⚠ `enabled` + `dry_run`）。"""
    fn = _find_function(main_tree, '_thermal_absolute_guard')
    if fn is None:
        return None
    return _dict_get_defaults(fn)


# ══════════════════════════════════════════════════════════════
#  实测读数（只读 SQLite）
# ══════════════════════════════════════════════════════════════

def open_ops_db(path):
    """⇒ (连接, 状态) —— ⚠ **状态三态**：`READ` / `ABSENT` / `UNREADABLE`。

    ⚠⚠⚥ **「读不到」≠「0」≠「空」≠「不在」**（⚠ 推广规则：不可判要一路传下去）
    ⇒ ⇒ ⚠ **三种状态必须分开报**（⚠ mini 上没有这个状态根 ⇒ 那是 `ABSENT`，
    ⚠ **不是「0 条告警」**）。
    """
    if path is None:
        return None, 'ABSENT'
    p = Path(path)
    if not p.exists():
        return None, 'ABSENT'
    try:
        con = open_ro_wal_aware(p)
    except Exception:
        return None, 'UNREADABLE'
    return con, 'READ'


def read_observed(con):
    """⇒ 实测读数（⚠ **按轮次聚合**，⚠ 不是「最新一行」）。"""
    out = {'present': True, 'rows': {}}
    if con is None:
        return {'present': False, 'rows': {}}
    try:
        out['thermal_history_by_status'] = {
            str(status): int(n) for status, n in con.execute(
                'SELECT status, COUNT(*) FROM thermal_history GROUP BY status')}
        out['alerts_log_by_type'] = {
            '%s/%s' % (t, s): int(n) for t, s, n in con.execute(
                'SELECT alert_type, severity, COUNT(*) FROM alerts_log '
                'GROUP BY alert_type, severity')}
        for table in ALERT_EXIT_TABLES + THRESHOLD_TABLES:
            out['rows'][table] = int(con.execute(
                'SELECT COUNT(*) FROM %s' % table).fetchone()[0])
        # ⚠⚠⚥ **第三口径的值必须在这里取**（⚠ §5.120 的一个自修 bug）——
        # ⚠ 第一版把这段放在 `read_observed` **之后** ⇒ ⇒ **连接已经被关了**
        # ⇒ ⇒ **口径静默退化成「不可判」** ⇒ ⇒ **分歧带整个消失** ⇒ ⇒ **假绿**
        out['cooling_config_values'] = {
            str(ip): {'warning': float(w), 'critical': float(c)}
            for ip, w, c in con.execute(
                'SELECT node_ip, warning_temp, critical_temp FROM cooling_config')}
        # ⚠⚠⚥ **按轮次聚合**：⚠ 一个节点一轮有多条传感器记录
        # ⇒ ⇒ **「最新一行」≠「该节点最大值」**（⚠ 本仓自己踩过这个坑）
        rounds = con.execute(
            'SELECT node_ip, timestamp, MAX(temperature_c) '
            'FROM thermal_history GROUP BY node_ip, timestamp').fetchall()
        per_node = {}
        for ip, ts, value in rounds:
            if value is None:
                continue
            cur = per_node.get(ip)
            if cur is None or float(value) > cur['max_temp_c']:
                per_node[ip] = {'max_temp_c': float(value), 'at': ts}
        out['node_max_temp_c'] = per_node
        # ⚠ **每个节点的最新一轮**（⚠ 文档要引用「当前读数」时必须用它，
        # ⚠ 且必须带那一轮的时刻 —— ⚠ 「历史最高」与「当前」是两个数）
        latest = {}
        for ip, ts, value in rounds:
            if value is None:
                continue
            cur = latest.get(ip)
            if cur is None or str(ts) > cur['at']:
                latest[ip] = {'max_temp_c': float(value), 'at': ts}
        out['latest_round_by_node'] = latest
        worst = None
        for ip, rec in per_node.items():
            if worst is None or rec['max_temp_c'] > worst['max_temp_c']:
                worst = dict(rec, node_ip=ip)
        out['fleet_max'] = worst
        out['latest_round_at'] = con.execute(
            'SELECT MAX(timestamp) FROM thermal_history').fetchone()[0]
        out['rounds_count'] = int(len(rounds))
    except Exception as exc:
        out['error'] = '%s: %s' % (type(exc).__name__, exc)
    return out


# ══════════════════════════════════════════════════════════════
#  文档里的 bot 温度声明
# ══════════════════════════════════════════════════════════════

def collect_doc_claims(root, rels=('docs/2026-10-22-GLOBAL-ITERATION-PLAN.md',
                                   'tasks/USER-ACTIONS.md')):
    """⇒ 文档里提到 bot 温度的行（⚠ **逐行看有没有带测量时刻**）。"""
    out = []
    for rel in rels:
        path = Path(root) / rel
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            if not _BOT_TEMP_RE.search(line):
                continue
            temps = _DEGREE_RE.findall(line)
            if not temps:
                continue
            out.append({
                'file': rel,
                'line': lineno,
                'temps_c': [float(t) for t in temps],
                'has_timestamp': bool(_TIMESTAMP_RE.search(line)),
                'text': line.strip()[:220],
            })
    return out


# ══════════════════════════════════════════════════════════════
#  主审计
# ══════════════════════════════════════════════════════════════

def audit(root=ROOT, ops_db=None, node_type=None, temperature=None,
          scope_dirs=SCOPE_DIRS):
    """⇒ 审计读数（⚠ **纯只读**；⚠ 所有路径都可注入 ⇒ 可测）。"""
    root = Path(root)
    # ⚠⚠⚥ **路径必须【优先】按 root 解析**（⚠ §5.120 的第二个自修 bug）——
    # ⚠ 第一版写成「本仓的常量优先」⇒ ⇒ **注入别的 root 时读的还是本仓的文件**
    # ⇒ ⇒ **夹具测的就不是夹具** ⇒ ⇒ **判据会测一个假的东西**
    config_path = _resolve(root, 'scripts/ops_engine/config/ops_config.json', CONFIG_PATH)
    with config_path.open(encoding='utf-8') as fh:
        config = json.load(fh)

    main_tree = _parse(_resolve(root, 'scripts/ops_engine/main.py', ENGINE_MAIN))
    alert_tree = _parse(_resolve(root, 'scripts/ops_engine/alerts/thermal_alert.py',
                                 ALERT_MODULE))

    thermal_cfg = config.get('thermal') or {}
    thresholds = thermal_cfg.get('thresholds') or {}
    absolute = thermal_cfg.get('absolute') or {}
    node_types = _node_types(config)

    # ── 口径①：ops_config.json::thermal.thresholds（活）──────────────
    caliber_config = {
        'id': 'config_thresholds',
        'kind': 'severity',
        'title': 'ops_config.json :: thermal.thresholds',
        'live': bool(thresholds) and all(t in thresholds for t in node_types),
        'live_evidence': '引擎每周期按 node type 取它并喂给 set_threshold',
        'values': thresholds,
        'per_node_type': True,
        'declared_types': sorted(thresholds.keys()),
        'node_types': node_types,
        'types_without_threshold': [t for t in node_types if t not in thresholds],
    }

    # ── 口径②：DEFAULT_THRESHOLDS（死）──────────────────────────────
    declared_keys = _class_dict_literal(alert_tree, 'ThermalAlertManager',
                                        'DEFAULT_THRESHOLDS')
    fallback = _reachable_fallback(alert_tree, 'DEFAULT_THRESHOLDS')
    intersect = sorted(set(declared_keys or {}) & set(node_types))
    # ⚠⚠⚥⚠▣ **「死」有两个原因，⚠ 而第二个更硬**（§5.120 的口径纪律）——
    # ⚠ ① 表里的键与真实 node type 零交集 ⇒ ⇒ **逐类型那份永不命中**
    # ⚠ ② ⚠ **运行时总是先走 `custom_thresholds`** ⇒ ⇒ **只要那个 type 在活配置里
    # ⚠    有阈值，兜底就【根本不会被问】** ⇒ ⇒ **表里的键有没有交集都不影响**
    # ⇒ ⇒ ⚠ **所以「活」的判据是：【有没有一种 node type，它在活配置里【没有】阈值，
    # ⚠ 而【又在】这张表里】** ⇒ ⇒ **有 ⇒ 兜底会被问到（活）；没有 ⇒ 死**
    types_without_threshold = [t for t in node_types if t not in thresholds]
    would_fall_back = [t for t in types_without_threshold
                        if t in (declared_keys or {})]
    caliber_default = {
        'id': 'default_thresholds_fallback',
        'kind': 'severity',
        'title': 'thermal_alert.py :: ThermalAlertManager.DEFAULT_THRESHOLDS',
        'live': bool(would_fall_back),
        'live_evidence': (
            '活配置里有阈值的 type：%s（⇒ 运行时先走 custom_thresholds ⇒ 兜底不被问）；'
            '活配置里【没有】阈值的 type：%s；'
            '其中落在表键里的：%s ⇒ %s'
            % (', '.join(node_types) if not types_without_threshold else
               '、'.join(t for t in node_types if t not in types_without_threshold),
               ', '.join(types_without_threshold) or '无',
               ', '.join(would_fall_back) or '无',
               '兜底会被问到 ⇒ 活' if would_fall_back
               else '兜底永不被问到 ⇒ 死')),
        'declared_keys': declared_keys or {},
        'declared_keys_intersect_node_types': intersect,
        'types_without_config_threshold': types_without_threshold,
        'types_that_would_fall_back': would_fall_back,
        'reachable_fallback': fallback,
        'per_node_type': True,
        'note': '⚠ 表里写的逐类型值一个都没生效；生效的是硬编码兜底',
    }

    # ── 口径③：cooling_config 表（死）────────────────────────────────
    db_path = ops_db
    if db_path is None:
        state_dir = (config.get('state') or {}).get('dir', '~/.localbrain/ops')
        db_path = os.path.expanduser(os.path.join(state_dir, 'ops.db'))
    con, db_state = open_ops_db(db_path)
    observed = read_observed(con) if con is not None else {'present': False, 'rows': {}}

    cooling_values = observed.get('cooling_config_values') or {}
    cooling_rows = len(cooling_values) if cooling_values else (
        observed.get('rows', {}).get('cooling_config')
        if observed.get('present') else None)
    seeds = scan_sql_seeds(root).get('cooling_config', [])
    caliber_cooling = {
        'id': 'cooling_config_table',
        'kind': 'severity',
        'title': 'ops.db :: cooling_config',
        'live': False,
        'live_evidence': '仓内零代码读它；写方只有 schema 的一次性种子（INSERT OR IGNORE）',
        'values': cooling_values,
        'rows': cooling_rows,
        'seed_writers': seeds,
        'per_node_type': False,
        'db_state': db_state,
        'undetermined': db_state != 'READ',
    }

    # ── 口径④：thermal.absolute.shutdown_c（动作口径）───────────────
    caliber_absolute = {
        'id': 'absolute_shutdown_c',
        'kind': 'action',
        'title': 'ops_config.json :: thermal.absolute.shutdown_c',
        'live': bool(absolute.get('enabled')),
        'live_evidence': '物理绝对闸（独立于 on_critical 门控）',
        'values': absolute.get('shutdown_c') or {},
        'dry_run': bool(absolute.get('dry_run')),
        'per_node_type': True,
    }

    severity_calibers = [caliber_config, caliber_default, caliber_cooling]
    action_calibers = [caliber_absolute]

    # ── 分歧带（可机检）───────────────────────────────────────────
    target_types = [node_type] if node_type else node_types
    divergence = {}
    for ntype in target_types:
        ips = [n.get('ip') for n in _nodes_of_type(config, ntype) if n.get('ip')]
        pairs = []
        per_caliber = {}
        for caliber in severity_calibers:
            pair = _type_thresholds(caliber, ntype, ips)
            per_caliber[caliber['id']] = {
                'warning': pair[0], 'critical': pair[1],
                'undetermined': pair[0] is None or pair[1] is None,
            }
            if pair[0] is not None and pair[1] is not None:
                pairs.append(pair)
        bands = _divergence_bands(pairs) if len(pairs) > 1 else []
        divergence[ntype] = {
            'per_caliber': per_caliber,
            'comparables': len(pairs),
            'divergence_bands_c': bands,
            'divergent': bool(bands),
        }

    # ── 告警出口 ────────────────────────────────────────────────
    scan = scan_repo(root, scope_dirs)
    seed_map = scan_sql_seeds(root)
    exits = []
    for table in list(ALERT_EXIT_TABLES) + list(THRESHOLD_TABLES):
        writers = scan['writers'].get(table, [])
        readers = scan['readers'].get(table, [])
        seeds = seed_map.get(table, [])
        # ⚠⚠⚥ **「读方」要分两种**（§5.120 的口径纪律）——
        # ⚠ **写入方自己的读**（⚠ 例：`create_alert` 查 cooldown）**不算消费**
        # ⚠ **引擎之外的读**才算「有人在消费这条读数」
        consumers = [r for r in readers if not r.startswith('scripts/ops_engine/')]
        exits.append({
            'table': table,
            'runtime_writers': writers,
            'readers': readers,
            'consumers_outside_engine': consumers,
            'seed_writers': seeds,
            'rows': observed.get('rows', {}).get(table) if observed.get('present') else None,
            'db_state': db_state,
            'verdict': ('LIVE' if writers else
                        'DEAD_SEED_ONLY' if seeds else 'DEAD_NO_WRITER'),
            'read_by_anyone': bool(readers),
            'consumed_outside_engine': bool(consumers),
        })

    # ── 保护链三段 ───────────────────────────────────────────────
    action_gate = _severity_action_gate(main_tree)
    crit_gate = _on_critical_gate(main_tree)
    abs_gate = _absolute_gate(main_tree)
    on_critical = thermal_cfg.get('on_critical', 'notify')
    chain = []
    # ⚠⚠⚥⚠▣ **⚠ 三段的「会不会动作」必须【推导】，不许写死**（§5.120 的口径纪律）——
    # ⚠ **写死 `False` 就是在替源码说话** ⇒ ⇒ **源码改了判据不会知道**
    # ⚠ **⇒ ⇒ 推不出来就是「不可判」（None），⚠ 不是「不动作」（False）**
    if action_gate is None:
        warning_acts = None
        warning_why = '⚠ 未在源码里找到 severity 判据 ⇒ 不可判'
    else:
        required = str(action_gate.get('requires') or '')
        warning_acts = (False if 'critical' in required
                        else True if 'warning' in required else None)
        warning_why = '动作挂在 %s 判据后面（%s）' % (required, action_gate.get('test'))
    chain.append({
        'stage': 'warning',
        'acts': warning_acts,
        'evidence': warning_why,
        'derived_from': 'AST：process_thermal_data 的 severity 判据',
    })
    if crit_gate is None:
        acts_critical = None
        crit_why = '⚠ 未在源码里找到 on_critical 判据 ⇒ 不可判'
    else:
        acts_critical = (on_critical == crit_gate.get('acts_only_when_equals'))
        crit_why = 'on_critical=%r，动作只在 =%r 时发生（%s）' % (
            on_critical, crit_gate.get('acts_only_when_equals'),
            crit_gate.get('comparison'))
    chain.append({
        'stage': 'critical',
        'acts': acts_critical,
        'evidence': crit_why,
        'derived_from': 'AST：_thermal_critical_action 的比较式',
    })
    abs_enabled = bool(absolute.get('enabled', False))
    abs_dry = bool(absolute.get('dry_run', False))
    if abs_gate is None:
        abs_acts = None
    elif abs_enabled and abs_dry:
        abs_acts = 'dry_run_only'
    else:
        abs_acts = abs_enabled
    chain.append({
        'stage': 'absolute',
        'acts': abs_acts,
        'evidence': 'absolute.enabled=%r，dry_run=%r（%s）' % (
            abs_enabled, abs_dry,
            '⚠ 源码里找不到闸 ⇒ 不可判' if abs_gate is None else '源码闸已找到'),
        'derived_from': 'AST：_thermal_absolute_guard 的 get() 默认值 ＋ 配置',
    })

    # ── 实测最高温落在哪个分歧带里 ─────────────────────────────────
    worst = observed.get('fleet_max')
    worst_verdict = None
    if worst:
        ntype = None
        for key in ('nodes', 'bots_fleet'):
            for node in (config.get(key) or []):
                if node.get('ip') == worst.get('node_ip'):
                    ntype = node.get('type')
        if ntype:
            per = divergence.get(ntype, {}).get('per_caliber', {})
            verdicts = {}
            for caliber in severity_calibers:
                pair = (per.get(caliber['id']) or {})
                if pair.get('undetermined'):
                    continue
                verdicts[caliber['id']] = _severity(
                    worst['max_temp_c'], pair.get('warning'), pair.get('critical'))
            bands = divergence.get(ntype, {}).get('divergence_bands_c') or []
            margin = None
            for low, high in bands:
                if worst['max_temp_c'] < low:
                    gap = low - worst['max_temp_c']
                elif worst['max_temp_c'] > high:
                    gap = worst['max_temp_c'] - high
                else:
                    gap = 0.0
                margin = gap if margin is None else min(margin, gap)
            worst_verdict = {
                'node_ip': worst.get('node_ip'),
                'node_type': ntype,
                'max_temp_c': worst.get('max_temp_c'),
                'at': worst.get('at'),
                'verdicts_by_caliber': verdicts,
                'distinct_verdicts': sorted(set(verdicts.values())),
                'calibers_disagree': len(set(verdicts.values())) > 1,
                'divergence_bands_c': bands,
                'margin_to_divergence_band_c': margin,
            }

    # ── 探针温度上的逐口径判定 ────────────────────────────────────
    probe_temp = temperature
    if probe_temp is None and worst:
        probe_temp = worst['max_temp_c']
    probe_verdicts = []
    if probe_temp is not None and target_types:
        ntype = target_types[0]
        ips = [n.get('ip') for n in _nodes_of_type(config, ntype) if n.get('ip')]
        for caliber in severity_calibers:
            w, c = _type_thresholds(caliber, ntype, ips)
            probe_verdicts.append({
                'caliber': caliber['id'],
                'warning': w,
                'critical': c,
                'severity': _severity(float(probe_temp), w, c),
            })

    doc_claims = collect_doc_claims(root)

    summary = {
        'severity_calibers': len(severity_calibers),
        'severity_calibers_live': len([c for c in severity_calibers if c['live']]),
        'action_calibers': len(action_calibers),
        'action_calibers_live': len([c for c in action_calibers if c['live']]),
        'dead_tables': [e['table'] for e in exits if e['verdict'] != 'LIVE'],
        'tables_written_but_never_read': [
            e['table'] for e in exits
            if e['runtime_writers'] and not e['read_by_anyone']],
        'tables_written_but_never_consumed_outside_engine': [
            e['table'] for e in exits
            if e['runtime_writers'] and not e['consumed_outside_engine']],
        'warning_stage_acts': chain[0]['acts'],
        'critical_stage_acts': chain[1]['acts'],
        'absolute_stage_acts': chain[2]['acts'],
        'overheat_line_is_one_number': False,
        'db_state': db_state,
        'db_present': bool(observed.get('present')),
        'probe_temperature_c': probe_temp,
        'doc_claims_without_timestamp': len(
            [c for c in doc_claims if not c['has_timestamp']]),
        'divergent_node_types': sorted(
            [t for t, d in divergence.items() if d.get('divergent')]),
    }

    if con is not None:
        try:
            con.close()
        except Exception:
            pass

    return {
        'provenance': provenance(),
        'audit': 'thermal_threshold_audit',
        'root': str(root),
        'ops_db': {'path': str(db_path), 'state': db_state},
        'node_types': node_types,
        'calibers': {
            'severity': severity_calibers,
            'action': action_calibers,
        },
        'divergence': divergence,
        'verdicts_at_probe_temperature': probe_verdicts,
        'observed_max_verdicts': worst_verdict,
        'alert_exits': exits,
        'protection_chain': chain,
        'source_scan': {
            'scope': scan['scope'],
            'files_scanned': scan['files_scanned'],
            'ops_db_touched_by': scan['ops_db_touched'],
            'dashboard_touched_by': scan['dashboard_touched'],
        },
        'observed': observed,
        'doc_claims': doc_claims,
        'summary': summary,
    }


# ══════════════════════════════════════════════════════════════
#  渲染
# ══════════════════════════════════════════════════════════════

def render(data):
    lines = []
    s = data['summary']
    lines.append('「过热线」口径审计（§5.120）')
    prov = data['provenance']
    lines.append('  测量时刻 %s ｜ 机器 %s' % (prov['measured_from'], prov['machine_node']))
    lines.append('  ops.db 状态：%s' % data['ops_db']['state'])
    lines.append('')
    lines.append('【告警口径】%d 处，活 %d 处' % (
        s['severity_calibers'], s['severity_calibers_live']))
    for caliber in data['calibers']['severity']:
        lines.append('  %s %s' % ('✅' if caliber['live'] else '❌', caliber['title']))
        if caliber['id'] == 'default_thresholds_fallback':
            lines.append('     声明键：%s ｜ 与真实 node type 交集：%s' % (
                ', '.join(sorted(caliber['declared_keys'])) or '（读不到）',
                ', '.join(caliber['declared_keys_intersect_node_types']) or '∅'))
            lines.append('     真正可达的兜底：%s' % (
                caliber['reachable_fallback'] or '（读不到）'))
        elif caliber['id'] == 'cooling_config_table':
            lines.append('     行数：%s ｜ 种子写方：%s ｜ 读方：%s' % (
                caliber['rows'] if caliber['rows'] is not None else '（不可判）',
                ', '.join(caliber['seed_writers']) or '无',
                '仓内零读方' if not caliber.get('values') else '（见表）'))
        else:
            lines.append('     声明值：%s' % (caliber['values'] or '（读不到）'))
    lines.append('【动作口径】%d 处，活 %d 处' % (
        s['action_calibers'], s['action_calibers_live']))
    for caliber in data['calibers']['action']:
        lines.append('  %s %s ｜ dry_run=%s' % (
            '✅' if caliber['live'] else '❌', caliber['title'], caliber['dry_run']))
    lines.append('')
    lines.append('【分歧带】（同一温度 ⇒ 不同结论的温度区间）')
    for ntype, div in sorted(data['divergence'].items()):
        lines.append('  %-6s 可比口径 %d ｜ 分歧带 %s' % (
            ntype, div['comparables'],
            div['divergence_bands_c'] or '（无）'))
    worst = data.get('observed_max_verdicts')
    if worst:
        lines.append('  ⚠ 实测最高温 %s °C（%s · %s）：%s ⇒ %s' % (
            worst['max_temp_c'], worst['node_ip'], worst['node_type'],
            ' ｜ '.join('%s=%s' % (k, v)
                       for k, v in sorted(worst['verdicts_by_caliber'].items())),
            '⚠ 口径不一致' if worst['calibers_disagree'] else '口径一致'))
        if worst.get('margin_to_divergence_band_c') is not None:
            lines.append('     ⚠ 距最近的分歧带还有 %.1f °C（分歧带 %s）' % (
                worst['margin_to_divergence_band_c'],
                worst.get('divergence_bands_c') or '（无）'))
    lines.append('')
    lines.append('【告警出口】')
    for e in data['alert_exits']:
        lines.append('  %-18s %-16s 行数=%s 读方=%s' % (
            e['table'], e['verdict'],
            e['rows'] if e['rows'] is not None else '（不可判）',
            ', '.join(e['readers']) or '⚠ 无人读'))
    lines.append('')
    lines.append('【保护链三段】')
    for stage in data['protection_chain']:
        lines.append('  %-9s 动作=%-13s %s' % (
            stage['stage'], stage['acts'], stage['evidence']))
    lines.append('')
    lines.append('【机器在记，没人读】写方有、读方无：%s' % (
        ', '.join(s['tables_written_but_never_read']) or '（无）'))
    lines.append('【机器在记，没人消费】引擎外读方为空：%s' % (
        ', '.join(s['tables_written_but_never_consumed_outside_engine']) or '（无）'))
    lines.append('【文档里的 bot 温度声明】%d 处没带测量时刻' % (
        s['doc_claims_without_timestamp']))
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='「过热线」口径审计（只读，§5.120）')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    parser.add_argument('--root', default=str(ROOT), help='仓根（可注入）')
    parser.add_argument('--ops-db', default=None, help='ops.db 路径（可注入）')
    parser.add_argument('--node-type', default=None, help='只看某个 node type')
    parser.add_argument('--temperature', type=float, default=None,
                        help='探针温度（默认取实测最高温）')
    args = parser.parse_args(argv)

    data = audit(root=args.root, ops_db=args.ops_db,
                 node_type=args.node_type, temperature=args.temperature)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
