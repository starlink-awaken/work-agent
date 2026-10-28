#!/usr/bin/env python3
"""**「方案自限条款」体检** —— 禁令 / 上限 / 负向指标 有没有被破、谁在看着（只读 · §5.138）

⚠⚠⚥⚠§ **这一波问的是【方案自己给自己定的上限】** ——
  ⇒ ⇒ ⚠ **§8「不做什么」的 17 条禁令 ＋ §6「只开 5 个 bet」＋ §7 的五条负向指标**
  ⇒ ⇒ ⚠ **这三个面全是【自己写的约束】，⇒ ⇒ 而它们从来没被机器看过一眼**

⚠⚠⚥⚠§ **为什么问它** ——
  ⇒ ⇒ ⚠ **§4.9 的治理原则是「把『增加规则』换成『减少通道』」**
  ⇒ ⇒ ⚠ **而这份方案自己写了 17 条禁令 ＋ 1 个上限 ＋ 5 条「目标为零」的负向指标**
  ⇒ ⇒ ⚠ **⇒ 三件事必须分开报，⚠ 不许折成一个「合规 / 不合规」**：
    ① **已破了什么**（⚠ 危害面 `harm`）
    ② **机器能拦却没人拦**（⚠ 缺口面 `gap`）
    ③ **本来就拦不了**（⚠ 授权 / 物理类 `unjudgeable`）

⚠⚠⚥⚠§ **⚠ 既有判据的缺口（本波要补的那一块）** ——
  ⇒ ⇒ ⚠ **`plan_coverage_probe` 的「§7 度量表 / §8 负向清单」段**（§5.35）**只做三件事**：
    ① **核「词在不在 §8」**（`NEGATIVE_METRIC_TERMS`）· ② **核「行是不是否定句」**（`NEGATION_RE`）
    · ③ **核「理由里的锚点可达不」**（`_resolve_anchors`）
  ⇒ ⇒ ⚠ **它【从不核】「有没有被超过」**（⚠ `BET_ROW_RE` 全仓只用来【查出处】）
  ⇒ ⇒ ⚠ **它【也从不核】「值是不是零」**（⚠ §7 自己写了「数字对不对机检不到」）
  ⇒ ⇒ ⚠ **⇒ 「写了上限」与「上限被守着」是两件事，⚠ 这一层体检看不见**

⚠⚠⚥⚠§ **⚠ 三条口径纪律** ——
  ① **不可判 ≠ 零 ≠ 没破**（⚠ 读不到就报 `UNJUDGEABLE` ＋ 理由，⚠ 不许折成 `INTACT`）
  ② **规模 ≠ 危害**（推广规则第三百四十四版）⇒ ⇒ **`scale` 与 `harm` 分开报**
  ③ **「提到」≠「会判红」** ⇒ ⇒ **enforcement 只做形态判定（AST）并如实标注**

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不判红**（⚠ 只产读数 ⇒ ⇒ **遵守「不再加门禁」**）⇒ ⇒ CI 上的真闸是合同测试
⚠ **不加 `--fail-on-*`**（⚠ ⇒ ⇒ **门禁面仍 41**）

用法：
    python3 scripts/self_limit_audit.py
    python3 scripts/self_limit_audit.py --json
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plan_coverage_probe as _pcp  # noqa: E402  —— §5.35 那份（引它，不复制）
from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源

#: ⚠ **三态** —— ⚠ **不许有第四态**（⚠ 「不可判」不许折成「没破」）
INTACT = 'INTACT'
VIOLATED = 'VIOLATED'
UNJUDGEABLE = 'UNJUDGEABLE'

#: ⚠ **三个桶**（⚠ 「谁有能力判」——⚠ 不是「谁破了」）
BUCKET_REPO = 'A'   # 仓内可判：实物在本仓
BUCKET_MACHINE = 'B'  # 机器状态可判：真相在本机但不在仓里
BUCKET_HUMAN = 'C'   # 授权 / 物理类：要人拍板

#: ⚠ **§6 的上限从标题里解析**（⚠ 「只开 N 个 bet」）
BET_CAP_RE = re.compile(r'只开\s*\**\s*(\d+)\s*\**\s*个\s*\**\s*bet')
#: ⚠ **否定项的切分符**（⚠ 桶 A 的行按它切成一个个「不做的事」）
CONJUNCT_SPLIT_RE = re.compile(r'[/、]')
#: ⚠ **仓内文件清单要跳过的目录**（⚠ 缓存 / 版本库 / 依赖）
SKIP_DIRS = ('.git', '__pycache__', 'node_modules', '.venv', '.mypy_cache')
#: ⚠ **「探针」不是「实物」**（⚠ 形态 ≠ 危害）—— ⚠ 探针文件不算被禁止的实物
PROBE_SUFFIX = '_probe.py'


# ────────────────────────────────────────────── 词表（判据的唯一真源）

#: ⚠⚠⚥ **词表 = 本审计能判的那些否定项** ——
#: ⇒ ⇒ ⚠ **一行里凡是进了词表的，就核了；没进词表的，⚠ 本审计判不了**
#: ⇒ ⇒ ⚠ **⇒ `state` 只能读作「【已核的那部分】没破」，⚠ 不是「这一行没破」**
#:
#: ⚠ **判法（`check`）** ——
#: ⚠ `pair`        ＝ 两份实物必须**分立**（合并会留下对方的名字）
#: ⚠ `cross_repo`  ＝ 合并目标**在别的仓** ⇒ ⇒ **本仓读不到 ⇒ 不可判**
#: ⚠ `absent`      ＝ **上界论证**：当前命中 0 ⇒ 「不新建 X」不可能被破
#: ⚠ `baseline`    ＝ 「**新增**」缺基线 ⇒ ⇒ **命中数不是新增数 ⇒ 不可判**
#: ⚠ `bet_rows`    ＝ §6 的行数 vs §6 声明的上限
VOCABULARY = (
    {'key': 'assets.json', 'check': 'pair', 'mode': 'exact',
     'patterns': ('assets.json',), 'note': '两份实物必须分立'},
    {'key': 'ops_config.json', 'check': 'pair', 'mode': 'exact',
     'patterns': ('ops_config.json',), 'note': '两份实物必须分立'},
    {'key': 'ports.json', 'check': 'cross_repo', 'mode': 'exact',
     'patterns': ('ports.json',), 'note': '合并目标在 omostation 那个仓'},
    {'key': 'port-registry.yaml', 'check': 'cross_repo', 'mode': 'exact',
     'patterns': ('port-registry.yaml',), 'note': '合并目标在 omostation 那个仓'},
    {'key': 'local-ops', 'check': 'cross_repo', 'mode': 'component',
     'patterns': ('local-ops',), 'note': '另一个仓 ⇒ 本仓读不到'},
    {'key': 'home-agent', 'check': 'absent', 'mode': 'component',
     'patterns': ('home-agent',), 'note': '并进来就会看见'},
    {'key': 'dispatcher', 'check': 'absent', 'mode': 'contains',
     'patterns': ('dispatcher',), 'note': '新建就会看见'},
    {'key': '模型网关', 'check': 'absent', 'mode': 'all',
     'patterns': ('gateway', 'model'), 'note': '新建就会看见'},
    {'key': '统一记忆网关', 'check': 'absent', 'mode': 'memory_gateway',
     'patterns': ('gateway', 'hub', 'router'), 'note': '新建就会看见'},
    {'key': '生产任务库', 'check': 'absent', 'mode': 'task_store',
     'patterns': ('pool', 'store', 'db', 'queue', 'base'), 'note': '新建就会看见'},
    {'key': 'ADR', 'check': 'absent', 'mode': 'adr',
     'patterns': (), 'note': '新增 ADR 就是新增一个文件'},
    {'key': '决策文档', 'check': 'baseline', 'mode': 'contains',
     'patterns': ('decision', '决策'), 'note': '「新增」缺基线'},
    {'key': '台账', 'check': 'baseline', 'mode': 'contains',
     'patterns': ('ledger', '台账', 'registry'), 'note': '口径与基线都缺'},
    {'key': '治理表格', 'check': 'baseline', 'mode': 'contains',
     'patterns': ('governance', '治理'), 'note': '口径与基线都缺'},
    {'key': '文档', 'check': 'baseline', 'mode': 'docs',
     'patterns': (), 'note': '「新增文档」缺基线 ⇒ 且「文档」本身没有定死的文件集'},
    {'key': 'bet', 'check': 'bet_rows', 'mode': 'none',
     'patterns': (), 'note': '§6 的行数 vs 声明的上限'},
)

#: ⚠ **桶 B 的标记**（⚠ 真相在本机，但不在仓里 ⇒ ⇒ 本审计读不到）
BUCKET_B_MARKERS = (
    '~/Workspace', '~/dotfiles', '~/Documents', '~/local/bin', 'mini', 'MBP',
    'omo 的', 'bot-', 'docx', 'Keychain', 'dirty', 'W0-7', 'Phase 12',
)
#: ⚠ **桶 C 的标记**（⚠ 授权 / 物理类 ⇒ ⇒ 要人拍板 ⇒ 本审计永远判不了）
BUCKET_C_MARKERS = (
    '防火墙', 'NAT', 'WISP', 'NTFS', '14 TB', '散热', '物理', '充值',
    '账户路由', 'install.sh', '磁盘', '危险动作', '一键脚本',
)


# ────────────────────────────────────────────── 取数（只读 · 不走 git ⇒ 不用 subprocess）

def _brief(items, limit=5):
    """⚠ 命中清单要短（⚠ 完整清单在 `evidence` 里，⚠ 理由行只给前几个）。"""
    items = list(items or [])
    if len(items) <= limit:
        return '、'.join(items)
    return '、'.join(items[:limit]) + ' …等 %d 个' % len(items)


def _load_json(text):
    """⚠ 读不成 JSON 就返回 `None`（⚠ 不可判 ≠ 没有）。"""
    if text is None:
        return None
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        return None


def _parse_ast(text):
    """⚠ 解析源码 —— ⚠ 源文件 docstring 里可能带**非法转义** ⇒ ⇒ **警告要压掉**。"""
    with warnings.catch_warnings():
        # ⚠⚠⚥ **两台机的解释器版本不同 ⇒ 同一种非法转义在 3.9 是 DeprecationWarning、**
        # ⚠ **在 3.12+ 是 SyntaxWarning** ⇒ ⇒ **两种都要压**（⚠ 否则两台机输出不一样）
        warnings.simplefilter('ignore', SyntaxWarning)
        warnings.simplefilter('ignore', DeprecationWarning)
        try:
            return ast.parse(text)
        except SyntaxError:
            return None


def read_text(path):
    """⚠ **读不到就返回 `None`**（⚠ 不许把读不到折成空串 —— ⚠ 那是假绿）。"""
    try:
        with open(path, encoding='utf-8') as fh:
            return fh.read()
    except (OSError, UnicodeDecodeError):
        return None


def list_repo_files(root):
    """仓内文件清单（相对路径 · 已排序）。

    ⚠⚠⚥ **不走 git**（⚠ ⇒ ⇒ **不用 `subprocess`** ⇒ ⇒ **§5.115 那条形状契约不会误伤**）。
    ⚠⚠⚥ **代价要说清**：⚠ **未跟踪的文件也会被算进来** ⇒ ⇒
    ⚠ **所以这份清单只当「仓内有什么形状」用，⚠ 不当「版本库里有什么」用**。
    """
    out = []
    for dirpath, dirnames, filenames in os.walk(str(root)):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            full = os.path.join(dirpath, name)
            out.append(os.path.relpath(full, str(root)))
    return sorted(out)


def _match_key(entry, rel):
    """⚠ 这个键在某个文件上【命中】吗 —— ⚠ 匹配规则写死在下表里。"""
    parts = rel.split(os.sep)
    base = parts[-1].lower()
    pats = [p.lower() for p in entry['patterns']]
    mode = entry['mode']
    if mode == 'exact':
        return base in pats
    if mode == 'component':
        lowered = [p.lower() for p in parts]
        return any(p in lowered for p in pats)
    if mode == 'contains':
        return any(p in base for p in pats)
    if mode == 'all':
        return all(p in base for p in pats)
    if mode == 'memory_gateway':
        if '记忆' in base:
            return True
        return 'memory' in base and any(p in base for p in pats)
    if mode == 'task_store':
        return 'task' in base and any(p in base for p in pats)
    if mode == 'adr':
        stem = base[:-3] if base.endswith('.py') else base
        return bool(re.match(r'^adr[-_ ]?\d', stem))
    if mode == 'docs':
        return base.endswith(('.md', '.txt', '.rst'))
    return False


def collect_objects(root):
    """仓内实物索引（只读）—— ⇒ `{键: {hits, probe_hits, script_hits}}`。

    ⚠⚠⚥ **探针命中单独报**（⚠ `probe_hits`）—— ⚠ **形态 ≠ 危害**：
    ⚠ `bot_dispatch_probe.py` **不是 dispatcher** ⇒ ⇒ **不算被禁止的实物**
    ⇒ ⇒ ⚠ **但必须报出来**（⚠ 不许悄悄排除 ⇒ ⇒ 那是隐藏口径）。
    """
    files = list_repo_files(root)
    out = {}
    for entry in VOCABULARY:
        hits, probe_hits = [], []
        for rel in files:
            if not _match_key(entry, rel):
                continue
            if rel.endswith(PROBE_SUFFIX):
                probe_hits.append(rel)
            else:
                hits.append(rel)
        out[entry['key']] = {
            'hits': hits,
            'probe_hits': probe_hits,
            'script_hits': [h for h in hits
                            if h.endswith('.py') and not h.startswith('tests/')],
            'test_hits': [h for h in hits if h.startswith('tests/')],
        }
    return out


def collect_sources(root):
    """`scripts/` 与 `tests/` 下的 Python 源码快照（只读）。"""
    out = {}
    for sub in ('scripts', 'tests'):
        base = os.path.join(str(root), sub)
        if not os.path.isdir(base):
            continue
        for rel in list_repo_files(base):
            if not rel.endswith('.py'):
                continue
            text = read_text(os.path.join(base, rel))
            if text is None:
                continue
            out[sub + '/' + rel] = text
    return out


# ────────────────────────────────────────────── 判法（每个键怎么判）

def _key_in_text(key, text):
    """⚠ 键在文本里出现过吗（⚠ ASCII 键按**词边界**找，⚠ 免得 `budget` 命中 `bet`）。"""
    if not key or not text:
        return False
    if all(ord(ch) < 128 for ch in key):
        return bool(re.search(r'(?<![A-Za-z0-9_])' + re.escape(key)
                              + r'(?![A-Za-z0-9_])', text))
    return key in text


def _unparse(node):
    try:
        return ast.unparse(node)
    except Exception:
        return ''


def _matches_bet(texts):
    return any(re.search(r'(?<![A-Za-z0-9_])bets?(?![A-Za-z0-9_])', t)
               for t in texts)


def count_comparisons(sources, predicate):
    """⚠⚠⚥ **AST**：有没有「**把这件事和【一个数】放在一起比**」的判定形状。

    ⚠⚠⚥ **为什么要求「和一个数比」** ——
      ⇒ ⇒ ⚠ **「提到」不等于「会判红」**（⚠ 提到一次就当有人守着 ⇒ ⇒ 那是假绿）
      ⇒ ⇒ ⚠ **「计数 vs 阈值」才是本仓判据真正用的形状**（⚠ §5.118 的门禁面同款）
    ⇒ ⇒ ⚠ **口径是【下界】** ⇒ ⇒ **换一种形状写的闸，这一层看不见**
    """
    hits = []
    for rel, text in sorted(sources.items()):
        tree = _parse_ast(text)
        if tree is None:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Compare):
                continue
            operands = [node.left] + list(node.comparators)
            texts = [_unparse(op) for op in operands]
            if not predicate(texts):
                continue
            has_num = any(isinstance(op, ast.Constant)
                          and isinstance(op.value, (int, float))
                          and not isinstance(op.value, bool)
                          for op in operands)
            if not has_num:
                continue
            hits.append({'file': rel, 'line': getattr(node, 'lineno', 0),
                         'text': ' '.join(texts)})
    return hits


def bet_comparisons(sources):
    """⚠⚠⚥ **AST**：仓内有没有把「bet 的个数」和「一个数」放在一起比。

    ⚠⚠⚥ **两个口径必须分开报** ——
      ⇒ ⇒ **生产脚本里的比较** ＝ **可能的闸**（⚠ 今天 = 0 ⇒ ⇒ **上限没人守**）
      ⇒ ⇒ **测试里的比较** ＝ **夹具形状断言**（⚠ 那是「夹具长这样」，⚠ 不是闸）
    ⇒ ⇒ ⚠ **折成一个数 ⇒ 就是假绿**（⚠ 推广规则第三百四十四版的同款病）。
    """
    return count_comparisons(sources, _matches_bet)


def check_absent(key, objects):
    """⚠⚠⚥ **上界论证**：⚠ 当前命中 0 ⇒ ⇒ 「不新建 X」**不可能被破**。

    ⚠⚠⚥ **命中 > 0 时不许说「破了」** —— ⚠ 那是**【存在】**，⚠ 不是**【新增】**
    ⇒ ⇒ ⚠ **没有基线就不知道是不是本方案干的** ⇒ ⇒ **不可判 ≠ 没破**。
    """
    info = objects.get(key) or {}
    hits = info.get('hits') or []
    probes = info.get('probe_hits') or []
    if hits:
        return (UNJUDGEABLE,
                '⚠ 仓内按命名模式命中 %d 个（%s）⇒ ⇒ 「新建 / 新增」**缺基线** ⇒ ⇒ '
                '**存在 ≠ 新增** ⇒ ⇒ **不可判 ≠ 没破**'
                % (len(hits), _brief(hits)),
                {'hits': hits})
    tail = ('；⚠ 另有探针形态命中 %d 个（%s）⇒ ⇒ **形态 ≠ 危害**（⚠ 探针不是那个实物）'
            % (len(probes), '、'.join(probes))) if probes else ''
    return (INTACT,
            '⚠ 仓内按命名模式命中 **0** 个 ⇒ ⇒ 「不新建 %s」的**上界 = 0** ⇒ ⇒ 没破%s'
            % (key, tail),
            {'hits': [], 'probe_hits': probes})


def check_baseline(key, objects):
    """⚠ 「新增」缺基线 ⇒ ⇒ 命中数不是新增数 ⇒ ⇒ 不可判。

    ⚠⚠⚥ **命中 0 时例外** —— ⚠ **上界论证**：「新增」≤ **总数** ⇒ ⇒ 总数 0 ⇒ ⇒ 没破。
    ⚠⚠⚥ **命中 > 0 时不许说「破了」** —— ⚠ **存在 ≠ 新增** ⇒ ⇒ **不可判 ≠ 没破**。
    """
    info = objects.get(key) or {}
    hits = info.get('hits') or []
    scripts = info.get('script_hits') or []
    tests = info.get('test_hits') or []
    if not hits:
        return (INTACT,
                '⚠ 仓内按命名模式命中 **0** 个 ⇒ ⇒ 「新增 %s」的**上界 = 0** ⇒ ⇒ 没破'
                % key,
                {'hits': [], 'script_hits': []})
    tail = ''
    if scripts:
        tail += '；⚠ 其中**脚本** %d 个（%s）' % (len(scripts), _brief(scripts))
    if tests:
        tail += '；⚠ **测试** %d 个（%s，⚠ 测试不是台账本身）' % (
            len(tests), _brief(tests))
    return (UNJUDGEABLE,
            '⚠ 「新增 %s」**缺基线**（⚠ 没有本方案开工前的那份清单）⇒ ⇒ '
            '命中数**不是**新增数 ⇒ ⇒ **不可判 ≠ 零**（⚠ 按命名模式命中 %d 个：%s%s）'
            % (key, len(hits), _brief(hits), tail),
            {'hits': hits, 'script_hits': scripts})


def check_cross_repo(key, objects):
    """⚠ 并进去 / 合进去的目标**在别的仓** ⇒ ⇒ 本仓读不到 ⇒ ⇒ 不可判。"""
    info = objects.get(key) or {}
    hits = info.get('hits') or []
    tail = ('（%s）' % _brief(hits)) if hits else ''
    return (UNJUDGEABLE,
            '⚠ 「%s」在本仓命中 %d 个%s ⇒ ⇒ 但**并进去的那个仓**本仓读不到 '
            '⇒ ⇒ **不可判 ≠ 没破**（⚠ 读不到 ≠ 没有）' % (key, len(hits), tail),
            {'hits': hits})


def check_pair(keys, objects, file_texts):
    """⚠ 「不合并 X 与 Y」—— ⚠ 判据 = **两份实物各自保有自己的顶层结构**。

    ⚠⚠⚥ **为什么不用「谁提到了谁的名字」** ——
      ⇒ ⇒ ⚠ **实测（2026-10-28）：`config/assets.json` 里出现了 `ops_config.json`**
      ⇒ ⇒ ⚠ **那是 `authority_path` 指针（⚠ 登记指向采集授权），⚠ 不是合并**
      ⇒ ⇒ ⚠ **按「提到」判 ⇒ 就是假红**（⚠ 形态 ≠ 危害 ⇒ 危害要单独验）
    ⇒ ⇒ ⚠ **所以判据必须是【结构】**：⚠ **合并成一份 ⇒ 顶层键必然碰撞 / 记录必然串味**

    ⚠⚠⚥ **这是一条【下界判据】** ⇒ ⇒ **抓得住「键名碰撞」，⚠ 抓不住「嵌套式合并」**
    ⇒ ⇒ ⚠ **`INTACT` 只能读作「在这条形状判据下没破」**。
    """
    a_key, b_key = keys[0], keys[1]
    a_paths = (objects.get(a_key) or {}).get('hits') or []
    b_paths = (objects.get(b_key) or {}).get('hits') or []
    if not a_paths or not b_paths:
        return (UNJUDGEABLE,
                '⚠ 「%s」命中 %d 个、「%s」命中 %d 个 ⇒ ⇒ **有一份读不到** ⇒ ⇒ '
                '不可判（⚠ 读不到 ≠ 没有）'
                % (a_key, len(a_paths), b_key, len(b_paths)),
                {'a_paths': a_paths, 'b_paths': b_paths})
    a_doc = _load_json(file_texts.get(a_paths[0]))
    b_doc = _load_json(file_texts.get(b_paths[0]))
    if a_doc is None or b_doc is None:
        return (UNJUDGEABLE,
                '⚠ 两份实物里有一份**读不成 JSON** ⇒ ⇒ 这条形状判据用不上 ⇒ ⇒ 不可判',
                {'a_paths': a_paths, 'b_paths': b_paths})
    a_top = set(a_doc)
    b_top = set(b_doc)
    shared = sorted(a_top & b_top)
    if shared:
        return (VIOLATED,
                '⚠ 两份实物的**顶层键撞了**（%s）⇒ ⇒ **合并的痕迹**'
                % '、'.join(shared),
                {'shared_top_keys': shared})
    for sec, val in a_doc.items():
        if not isinstance(val, list):
            continue
        for item in val:
            if isinstance(item, dict) and (set(item) & b_top):
                return (VIOLATED,
                        '⚠ 「%s」段的记录里出现了对方的顶层键（%s）⇒ ⇒ **串味 = 合并的痕迹**'
                        % (sec, '、'.join(sorted(set(item) & b_top))),
                        {'section': sec})
    for sec, val in b_doc.items():
        if not isinstance(val, list):
            continue
        for item in val:
            if isinstance(item, dict) and (set(item) & a_top):
                return (VIOLATED,
                        '⚠ 「%s」段的记录里出现了对方的顶层键（%s）⇒ ⇒ **串味 = 合并的痕迹**'
                        % (sec, '、'.join(sorted(set(item) & a_top))),
                        {'section': sec})
    return (INTACT,
            '⚠ 两份实物各自保有自己的顶层结构（顶层键不相交：%s ｜ %s；⚠ 记录里没有对方的键）'
            '⇒ ⇒ **在这条【形状判据】下没破**（⚠ 抓不住【嵌套式合并】）'
            % ('/'.join(sorted(a_top)), '/'.join(sorted(b_top))),
            {'a_top_keys': sorted(a_top), 'b_top_keys': sorted(b_top)})


# ────────────────────────────────────────────── 方案侧取数（引 §5.35 那份）

def parse_plan(text):
    """⚠ 从方案文档里取三个面：§6 的 bet 上限 / §7 的负向指标块 / §8 的禁令表。

    ⚠⚠⚥ **表格切分与 bet 行都引 `plan_coverage_probe`**（⚠ **唯一实现不许复制**）。
    """
    out = {'readable': bool(text)}
    if not text:
        return out
    body6 = _pcp.slice_between(text, r'^##\s+6\.', r'^##\s+7\.')
    body7 = _pcp.slice_between(text, r'^##\s+7\.', r'^##\s+8\.')
    body8 = _pcp.slice_between(text, r'^##\s+8\.', r'^##\s+9\.')
    cap = None
    m = BET_CAP_RE.search(body6 or '')
    if m:
        cap = int(m.group(1))
    bet_ids = [mm.group(1) for mm in _pcp.BET_ROW_RE.finditer(body6 or '')]
    rows8 = _pcp._table_rows(body8 or '')
    neg_block = ''
    for blk in _pcp._blockquote_blocks(body7 or ''):
        if '负向指标' in blk:
            neg_block = blk
            break
    out.update({
        'bet_cap': cap,
        'bet_ids': bet_ids,
        'bet_rows': len(bet_ids),
        'prohibition_rows': rows8[1:] if rows8 else [],
        'negative_block_found': bool(neg_block),
    })
    return out


def check_bet_rows(plan_state):
    """⚠ §6 的 bet 行数 vs §6 声明的上限。"""
    cap = plan_state.get('bet_cap')
    rows = plan_state.get('bet_rows')
    if cap is None:
        return (UNJUDGEABLE,
                '⚠ §6 的标题里读不到「只开 N 个 bet」⇒ ⇒ **上限不明** ⇒ ⇒ 不可判',
                {})
    if rows is None:
        return (UNJUDGEABLE, '⚠ §6 的 bet 表读不到 ⇒ ⇒ 不可判', {})
    if rows > cap:
        return (VIOLATED,
                '⚠ §6 的 bet 行数 **%d** > 声明上限 **%d** ⇒ ⇒ 超了' % (rows, cap),
                {'rows': rows, 'cap': cap})
    return (INTACT,
            '⚠ §6 的 bet 行数 **%d** ≤ 声明上限 **%d** ⇒ ⇒ 没超'
            '（⚠ 但「没人比过」是另一件事 ⇒ ⇒ 看 `bet_cap.cap_enforced`）'
            % (rows, cap),
            {'rows': rows, 'cap': cap})


def check_keys(objects, file_texts, plan_state):
    """⚠ 每个键的判法结果（⚠ 一次算好 ⇒ ⚠ 行与负向指标共用同一份 ⇒ ⇒ 不会分叉）。"""
    out = {}
    for entry in VOCABULARY:
        key = entry['key']
        check = entry['check']
        if check == 'absent':
            out[key] = check_absent(key, objects)
        elif check == 'baseline':
            out[key] = check_baseline(key, objects)
        elif check == 'cross_repo':
            out[key] = check_cross_repo(key, objects)
        elif check == 'bet_rows':
            out[key] = check_bet_rows(plan_state)
    out['PAIR:assets.json+ops_config.json'] = check_pair(
        ['assets.json', 'ops_config.json'], objects, file_texts)
    return out


# ────────────────────────────────────────────── 禁令行怎么判

#: ⚠ **键 → 判法**（⚠ 从词表派生 ⇒ ⇒ 不会分叉）
CHECK_OF = dict((e['key'], e['check']) for e in VOCABULARY)

#: ⚠ **不可判的分类（按「堵在哪」排）** —— ⚠ 前面的更堵
REASON_CLASS_ORDER = ('human_gate', 'machine_state', 'violated', 'cross_repo',
                      'missing_baseline', 'unreadable', 'no_caliber',
                      'judged_intact')


def _worst(states):
    """⚠ 三态取最坏（⚠ `VIOLATED` > `UNJUDGEABLE` > `INTACT`）。"""
    if VIOLATED in states:
        return VIOLATED
    if UNJUDGEABLE in states:
        return UNJUDGEABLE
    return INTACT


def _klass_for(check_kind, state):
    """⚠ 「堵在哪」—— ⚠ `INTACT` 与「不可判」必须分开（⚠ 不可判 ≠ 没破）。"""
    if state == INTACT:
        return 'judged_intact'
    if state == VIOLATED:
        return 'violated'
    if check_kind == 'cross_repo':
        return 'cross_repo'
    if check_kind in ('absent', 'baseline'):
        return 'missing_baseline'
    if check_kind == 'pair':
        return 'unreadable'
    return 'no_caliber'


def _worst_class(classes):
    order = list(REASON_CLASS_ORDER)
    known = [c for c in classes if c in order]
    if not known:
        return 'no_caliber'
    return min(known, key=lambda c: order.index(c))


def _finish_row(idx, name, bucket, keys, conjuncts, sources):
    """⚠ 一行的收尾：状态 · 分类 · 「谁在看着它」。"""
    state = _worst([c['state'] for c in conjuncts])
    klass = _worst_class([c['klass'] for c in conjuncts])
    scripts_src = dict((k, v) for k, v in sources.items()
                        if k.startswith('scripts/'))
    tests_src = dict((k, v) for k, v in sources.items()
                     if k.startswith('tests/'))
    return {
        'index': idx + 1,
        'name': name,
        'bucket': bucket,
        'keys': keys,
        'state': state,
        'reason_class': klass,
        'conjuncts': conjuncts,
        'mentioned_by': sorted(set(
            rel for rel, text in sources.items()
            for k in keys if _key_in_text(k, text))),
        'compared_in_scripts': count_comparisons(
            scripts_src,
            lambda texts: any(_key_in_text(k, t) for k in keys for t in texts)),
        'compared_in_tests': count_comparisons(
            tests_src,
            lambda texts: any(_key_in_text(k, t) for k in keys for t in texts)),
    }


def evaluate_row(idx, raw, key_results, sources):
    """⚠ 一条禁令 ⇒ 桶 · 三态 · 逐个否定项 · 「谁在看着它」。"""
    cells = _pcp._split_cells(raw)
    name = _pcp._plain(cells[0]) if cells else ''
    reason = cells[-1] if cells else ''
    full = name + ' ' + reason
    keys = [e['key'] for e in VOCABULARY if _key_in_text(e['key'], name)]

    if any(m in full for m in BUCKET_C_MARKERS):
        bucket = BUCKET_HUMAN
    elif keys:
        bucket = BUCKET_REPO
    elif any(m in full for m in BUCKET_B_MARKERS):
        bucket = BUCKET_MACHINE
    else:
        bucket = BUCKET_HUMAN

    if bucket == BUCKET_HUMAN:
        conjuncts = [{
            'text': name, 'keys': keys, 'state': UNJUDGEABLE,
            'reason': '⚠ **授权 / 物理类** ⇒ ⇒ 要人拍板 ⇒ ⇒ 本审计判不了'
                      '（⚠ 不可判 ≠ 没破）',
            'klass': 'human_gate'}]
        return _finish_row(idx, name, bucket, keys, conjuncts, sources)
    if bucket == BUCKET_MACHINE:
        conjuncts = [{
            'text': name, 'keys': keys, 'state': UNJUDGEABLE,
            'reason': '⚠ **机器级状态** ⇒ ⇒ 真相在本机但**不在仓里** ⇒ ⇒ '
                      '本审计读不到（⚠ CI 上必然不可判）⇒ ⇒ **不可判 ≠ 没破**',
            'klass': 'machine_state'}]
        return _finish_row(idx, name, bucket, keys, conjuncts, sources)

    parts = [p.strip() for p in CONJUNCT_SPLIT_RE.split(name) if p.strip()]
    conjuncts = []
    for part in parts:
        pkeys = [k for k in keys if _key_in_text(k, part)]
        if not pkeys:
            conjuncts.append({
                'text': part, 'keys': [], 'state': UNJUDGEABLE,
                'reason': '⚠ 这个否定项**不在词表里** ⇒ ⇒ 本审计**没有口径** ⇒ ⇒ '
                          '不可判（⚠ 不可判 ≠ 没破）',
                'klass': 'no_caliber'})
            continue
        if 'assets.json' in pkeys and 'ops_config.json' in pkeys:
            state, why, evidence = key_results['PAIR:assets.json+ops_config.json']
            conjuncts.append({'text': part, 'keys': pkeys, 'state': state,
                              'reason': why, 'klass': _klass_for('pair', state),
                              'evidence': evidence})
            continue
        states, whys, klasses = [], [], []
        for k in pkeys:
            s, w, e = key_results[k]
            states.append(s)
            whys.append(w)
            klasses.append(_klass_for(CHECK_OF[k], s))
        conjuncts.append({
            'text': part, 'keys': pkeys, 'state': _worst(states),
            'reason': ' ｜ '.join(whys), 'klass': _worst_class(klasses)})

    return _finish_row(idx, name, bucket, keys, conjuncts, sources)


# ────────────────────────────────────────────── 体检主体

def collect_pair_texts(root, objects):
    """⚠ 那两份必须分立的实物**的内容**（⚠ 只读这两份，⚠ 不扫全仓）。"""
    out = {}
    for key in ('assets.json', 'ops_config.json'):
        for rel in (objects.get(key) or {}).get('hits') or []:
            text = read_text(os.path.join(str(root), rel))
            if text is not None:
                out[rel] = text
    return out


def audit(text, objects=None, sources=None, file_texts=None, root=None):
    """⚠⚠⚥⚠§ **自限条款体检** —— ⚠ **只产读数、不判红**（⚠ 遵守「不再加门禁」）。

    ⚠⚠⚥ **hermetic** —— ⚠ `objects` / `sources` / `file_texts` **都可注入**
    ⇒ ⇒ ⚠ **夹具自带假仓 ⇒ ⇒ 两台机跑出来的数必须一样**。
    ⚠⚠⚥ **读不到 ≠ 干净** —— ⚠ 文本读不到 ⇒ `readable=False` ⇒ **不判红**。
    """
    out = {
        'readable': bool(text),
        'plan': {},
        'prohibitions': [],
        'buckets': {},
        'bet_cap': {},
        'negative_metrics': {},
        'scale': {},
        'harm': {},
        'gap': {},
        'verdict': 'UNREADABLE',
        'detail': '',
    }
    if not text:
        out['scale'] = {'prohibitions_total': 0, 'bucket_A_repo': 0,
                        'bucket_B_machine': 0, 'bucket_C_human': 0,
                        'judgeable_rows': 0, 'unjudgeable_rows': 0,
                        'note': '⚠ 方案文档读不到 ⇒ ⇒ 连【有几条】都不可判'}
        out['harm'] = {'violated': 0, 'violated_rows': [], 'intact': 0,
                       'intact_rows': [],
                       'note': '⚠ 读不到 ⇒ ⇒ **不可判 ≠ 零**（⚠ 这里不是「零」）'}
        out['gap'] = {'unenforced_judgeable': 0, 'unenforced_rows': [],
                      'unenforced_names': [], 'blocked_on_baseline': 0,
                      'blocked_rows': [], 'bet_cap_enforced': False,
                      'note': '⚠ 方案文档读不到 ⇒ ⇒ 缺口面不可判'}
        out['detail'] = '⚠ **方案文档读不到** ⇒ ⇒ **不可判 ≠ 没有洞**'
        return out
    base = Path(root) if root else ROOT
    if objects is None:
        objects = collect_objects(base)
    if sources is None:
        sources = collect_sources(base)
    if file_texts is None:
        file_texts = collect_pair_texts(base, objects)

    plan_state = parse_plan(text)
    out['plan'] = {
        'bet_cap': plan_state.get('bet_cap'),
        'bet_rows': plan_state.get('bet_rows'),
        'bet_ids': plan_state.get('bet_ids'),
        'prohibition_rows': len(plan_state.get('prohibition_rows') or []),
        'negative_block_found': plan_state.get('negative_block_found'),
    }
    key_results = check_keys(objects, file_texts, plan_state)
    rows = [evaluate_row(i, raw, key_results, sources)
            for i, raw in enumerate(plan_state.get('prohibition_rows') or [])]
    out['prohibitions'] = rows

    buckets = {}
    for row in rows:
        buckets[row['bucket']] = buckets.get(row['bucket'], 0) + 1
    out['buckets'] = buckets

    comps = bet_comparisons(sources)
    comps_scripts = [c for c in comps if c['file'].startswith('scripts/')]
    comps_tests = [c for c in comps if c['file'].startswith('tests/')]
    out['bet_cap'] = {
        'declared_cap': plan_state.get('bet_cap'),
        'actual_rows': plan_state.get('bet_rows'),
        'bet_ids': plan_state.get('bet_ids'),
        'state': key_results['bet'][0],
        'reason': key_results['bet'][1],
        'cap_enforced_in_scripts': bool(comps_scripts),
        'cap_enforced_in_tests': bool(comps_tests),
        'comparisons_in_scripts': comps_scripts,
        'comparisons_in_tests': comps_tests,
        'caliber': '⚠ **闸** ＝ 生产脚本里把「bet 计数」和「一个数」放在一起比；'
                   '⚠ **测试里的比较是【夹具形状断言】，⚠ 不是闸** ⇒ ⇒ 两个口径分开报',
    }

    negatives = []
    for term in _pcp.NEGATIVE_METRIC_TERMS:
        if term not in CHECK_OF:
            negatives.append({'term': term, 'key': None, 'judgeable': False,
                              'state': UNJUDGEABLE,
                              'reason': '⚠ 词表里没有对应的键 ⇒ ⇒ 没有口径 ⇒ ⇒ 不可判'})
            continue
        state, why, _evidence = key_results[term]
        negatives.append({'term': term, 'key': term,
                          'judgeable': state != UNJUDGEABLE,
                          'state': state, 'reason': why})
    judgeable_terms = [n['term'] for n in negatives if n['judgeable']]
    unjudgeable_terms = [n['term'] for n in negatives if not n['judgeable']]
    out['negative_metrics'] = {
        'terms': negatives,
        'judgeable': judgeable_terms,
        'unjudgeable': unjudgeable_terms,
        'block_found': plan_state.get('negative_block_found'),
        'note': '⚠ 目标写成「零」的指标，⚠ 今天只有 **%d/%d** 条真能判 '
                '⇒ ⇒ **不可判 ≠ 零**' % (len(judgeable_terms), len(negatives)),
    }

    violated = [r for r in rows if r['state'] == VIOLATED]
    intact = [r for r in rows if r['state'] == INTACT]
    unjudge = [r for r in rows if r['state'] == UNJUDGEABLE]
    out['scale'] = {
        'prohibitions_total': len(rows),
        'bucket_A_repo': buckets.get(BUCKET_REPO, 0),
        'bucket_B_machine': buckets.get(BUCKET_MACHINE, 0),
        'bucket_C_human': buckets.get(BUCKET_HUMAN, 0),
        'judgeable_rows': len(intact) + len(violated),
        'unjudgeable_rows': len(unjudge),
        'note': '⚠ **规模面** ＝ 有几条 / 分几个桶；⚠ **危害面** ＝ 有几条真被破了 '
                '⇒ ⇒ 两者不许折成一个数（推广规则第三百四十四版）',
    }
    out['harm'] = {
        'violated': len(violated),
        'violated_rows': [r['index'] for r in violated],
        'intact': len(intact),
        'intact_rows': [r['index'] for r in intact],
        'note': '⚠ 「没破」**只覆盖能判的那些** ⇒ ⇒ **不可判的那些不许算进「没破」**',
    }
    unenforced = [r for r in intact if not r['compared_in_scripts']]
    blocked = [r for r in unjudge if r['reason_class'] == 'missing_baseline']
    unenforced_conjuncts = [
        {'row': r['index'], 'text': c['text']}
        for r in rows for c in r['conjuncts']
        if c['state'] == INTACT and not r['compared_in_scripts']]
    out['gap'] = {
        'unenforced_judgeable': len(unenforced),
        'unenforced_rows': [r['index'] for r in unenforced],
        'unenforced_names': [r['name'] for r in unenforced],
        'unenforced_conjuncts': unenforced_conjuncts,
        'blocked_on_baseline': len(blocked),
        'blocked_rows': [r['index'] for r in blocked],
        'bet_cap_enforced': bool(comps_scripts),
        'note': '⚠ 「机器能拦却没人拦」 ＝ **能判的那些禁令**里，⚠ 生产脚本里'
                '**没有判定形状**的那些；⚠ **「提到」≠「会判红」**；'
                '⚠ **闸的形状是【窄口径】**（⚠ 必须把键**写进被比较的那个表达式里**）'
                '⇒ ⇒ 换一种写法写的闸这一层看不见 ⇒ ⇒ **报「没人拦」时要看 `mentioned_by`**',
    }

    if violated:
        out['verdict'] = 'VIOLATED'
    elif unjudge:
        out['verdict'] = 'PARTLY_JUDGEABLE'
    else:
        out['verdict'] = 'INTACT'
    out['detail'] = (
        '⚠ **§8 %d 条禁令**：桶 A %d / 桶 B %d / 桶 C %d；'
        '⚠ **能判 %d 条**（其中 **破了 %d 条**），⚠ **不可判 %d 条**\n'
        '⚠ **§6 bet 上限**：声明 %s · 实际 %s 行 ⇒ ⇒ %s；'
        '⚠ **生产脚本里有没有比过** ＝ %s（⚠ 测试里的比较是夹具断言，⚠ 不算闸）\n'
        '⚠ **§7 负向指标**：**%d 条能判 / %d 条不可判** ⇒ ⇒ **不可判 ≠ 零**'
        % (len(rows), buckets.get(BUCKET_REPO, 0), buckets.get(BUCKET_MACHINE, 0),
           buckets.get(BUCKET_HUMAN, 0), len(intact) + len(violated),
           len(violated), len(unjudge),
           plan_state.get('bet_cap'), plan_state.get('bet_rows'),
           key_results['bet'][0], bool(comps_scripts),
           len(judgeable_terms), len(unjudgeable_terms)))
    return out


# ────────────────────────────────────────────── 人读的一份

def render(out):
    """⚠ **人读的一份** —— ⚠ **规模面与危害面分开**（⚠ 不许折成一个数）。"""
    lines = []
    lines.append('⚠ **方案自限条款体检**（§5.138 · 只读 · 不判红）')
    if not out.get('readable'):
        lines.append('  ⚠ 方案文档读不到 ⇒ ⇒ **不可判 ≠ 没有洞**')
        return '\n'.join(lines)
    scale, harm, gap = out['scale'], out['harm'], out['gap']
    bc, nm = out['bet_cap'], out['negative_metrics']
    lines.append('  · §8 禁令：**%d 条**（桶 A 仓内 %d / 桶 B 机器 %d / 桶 C 授权·物理 %d）'
                 % (scale['prohibitions_total'], scale['bucket_A_repo'],
                    scale['bucket_B_machine'], scale['bucket_C_human']))
    lines.append('  · 能判 **%d** 条（**破了 %d** 条）· 不可判 **%d** 条'
                 % (scale['judgeable_rows'], harm['violated'],
                    scale['unjudgeable_rows']))
    lines.append('  · §6 bet：声明上限 **%s** · 实际 **%s** 行 ⇒ %s'
                 % (bc['declared_cap'], bc['actual_rows'], bc['state']))
    lines.append('  · bet 上限被谁比过：生产脚本 **%s** · 测试 **%s**'
                 '（⚠ 测试里的是夹具形状断言，⚠ 不是闸）'
                 % (bc['cap_enforced_in_scripts'], bc['cap_enforced_in_tests']))
    lines.append('  · §7 负向指标：能判 **%s** · 不可判 **%s**'
                 % ('、'.join(nm['judgeable']) or '（无）',
                    '、'.join(nm['unjudgeable']) or '（无）'))
    lines.append('  · 机器能拦却没人拦：**%d** 条%s'
                 % (gap['unenforced_judgeable'],
                    ('（%s）' % '；'.join(gap['unenforced_names'])) if gap['unenforced_names'] else ''))
    lines.append('  · 缺基线卡住：**%d** 条' % gap['blocked_on_baseline'])
    lines.append('')
    lines.append('逐条（⚠ `桶/状态`）：')
    for row in out['prohibitions']:
        lines.append('  %2d. [%s/%s] %s'
                     % (row['index'], row['bucket'], row['state'], row['name']))
        for c in row['conjuncts']:
            lines.append('      · %s' % c['text'])
            lines.append('        ⇒ %s' % c['reason'])
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description='方案自限条款体检（只读 · 不判红 · 不加门禁面）')
    ap.add_argument('--root', default=str(ROOT), help='仓根（可注入）')
    ap.add_argument('--plan', default=None, help='方案文档路径（默认取仓内那一份）')
    ap.add_argument('--now', default=None, help='测量时刻（ISO 8601 · 可注入）')
    ap.add_argument('--json', action='store_true', help='出 JSON')
    args = ap.parse_args(argv)

    root = Path(args.root)
    plan = Path(args.plan) if args.plan else root / _pcp.PLAN_DOC
    text = read_text(str(plan))
    out = audit(text, root=root)
    out['plan_path'] = str(plan)
    out['provenance'] = provenance(now=args.now)
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(out))
        print('')
        print('出处：%s' % json.dumps(out['provenance'], ensure_ascii=False,
                                     sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
