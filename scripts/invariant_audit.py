#!/usr/bin/env python3
"""**「方案不变量」体检** —— §3.1 那六条架构保证有没有被破、有没有人看着（只读 · §5.141）

⚠⚠⚥⚠§ **这一波问的是【方案自己给自己的架构承诺】** ——
  ⇒ ⇒ ⚠ **§3.1「不变量」（既有五条 ＋ 一条待你点头）**
  ⇒ ⇒ ⚠ **那六条从来没被机器看过一眼** ⇒ ⇒ 而 §1.1 说得很清楚：
    ⚠ **整套病就是「声明与执行之间的缝隙」** ⇒ ⇒ **而这条缝恰好落在方案自己的架构承诺上**

⚠⚠⚥⚠§ **既有判据的缺口（本波补的这一块）** ——
  ⇒ ⇒ ⚠ **`self_limit_audit`（§5.138）看的是 §8 禁令 ＋ §6 bet 上限 ＋ §7 负向指标**
  ⇒ ⇒ ⚠ **`plan_coverage_probe`（§5.35）核的是 §0.1 / §7 / §8 / §9 / §10 的结构**
  ⇒ ⇒ ⚠ **⇒ §3.1 的六条不变量，⚠ 两层体检都看不见**

⚠⚠⚥⚠§ **四个面（⚠ 不许折成一个数）** ——
  ① **声明面**（`scale`）：⚠ §3.1 声明了几条 · 几条待点头
  ② **可判面**（`judgable`）：⚠ 逐条 → 桶（⚠ 仓内可判 / 跨仓 / 待点头）
  ③ **判定面**（`verdicts`）：⚠ 逐条 `INTACT` / `VIOLATED` / `UNJUDGEABLE` ＋ 证据
  ④ **写能力面**（`write_capability`）：⚠ 不变量 ③ 的专项 —— ⚠ 「声明为只读」的那些工具
    ⇒ ⇒ ⚠ **AST 写能力**（⚠ 类型无关 · ⚠ 按【调用签名】判）⇒ ⇒ ⚠ **规模 ≠ 危害**

⚠⚠⚥⚠§ **四条口径纪律** ——
  ① **不可判 ≠ 零 ≠ 没破**（⚠ 读不到就报 `UNJUDGEABLE` ＋ 理由，⚠ 不许折成 `INTACT`）
  ② **规模 ≠ 危害**（⚠ 推广规则第三百四十四版）⇒ ⇒ **`scale` 与 `harm` 分开报**
  ③ **「提到」≠「在核」**（⚠ 声明面 ＋ 执行面必须分开，⚠ 判据不许把被测对象整个搬进来）
  ④ **形态 ≠ 危害**（⚠ 推广规则第三百零二号）⇒ ⇒ ⚠ **写能力按【写业务状态】/【写临时副本】分桶**
    ⇒ ⇒ ⚠ **临时副本不算破**（⚠ 那是声明里写着的纪律）⇒ ⇒ ⚠ **只给两个数，不许折成一个**

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不判红**（⚠ 只产读数 ⇒ ⇒ **遵守「不再加门禁」**）⇒ ⇒ CI 上的真闸是合同测试
⚠ **不加 `--fail-on-*`**（⚠ ⇒ ⇒ **门禁面仍 41**）

用法：
    python3 scripts/invariant_audit.py
    python3 scripts/invariant_audit.py --json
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

import plan_coverage_probe as _pcp      # noqa: E402  —— §5.35 那份（引它，不复制）
import self_limit_audit as _sla        # noqa: E402  —— §5.138 那份（引它，不复制）
from _provenance import provenance     # noqa: E402  —— 读数的出处唯一真源

#: ⚠ **三态**（⚠ 引 §5.138 那一份 ⇒ ⇒ 不复制）
INTACT = _sla.INTACT
VIOLATED = _sla.VIOLATED
UNJUDGEABLE = _sla.UNJUDGEABLE

#: ⚠ **本判据自己那一节**（⚠ 自指剔除 —— ⚠ 与 §5.139 同款）
SELF_SECTION_NUM = '5.141'

#: ⚠ **本判据自己的文件名**（⚠ 运行时取，⚠ 不许写死字面量）
SELF_BASENAME = Path(__file__).name

#: ⚠ **声明面**（⚠ 不变量挂靠的实物 —— ⚠ 路径不许写死成绝对路径）
AGENTS_REL = 'AGENTS.md'
ASSETS_REL = 'config/assets.json'
OPS_CONFIG_REL = 'scripts/ops_engine/config/ops_config.json'
PORTS_REL = 'config/ports.json'

#: ⚠ **「只读」旗标的形状**（⚠ 前面不许是汉字 ⇒ ⇒ 「不只读」「感知只读」都排掉）
READONLY_MARK_RE = re.compile(r'(?<![\u4e00-\u9fff])只读')

#: ⚠ **否定面**（⚠ 「不只读」/「非只读」⇒ ⇒ 那条【不是】声明为只读的）
NEGATION_RE = re.compile(r'[不非]只读')

#: ⚠ **授权态的取值词表**（⚠ 从声明里读，⚠ 不写死具体值）
AUTHORIZED_MARKERS = ('authorized',)


# ────────────────────────────────────────────── ① 声明面：§3.1 的不变量清单

#: ⚠ **不变量条目的形状**（⚠ 编号 + 粗体标题 + 破折号 + 正文）
INV_ITEM_RE = re.compile(r'^\s*(\d+)\.\s+\*\*(.+?)\*\*\s*——\s*(.+?)\s*$')

#: ⚠ **待点头那条的形状**（⚠ 「建议新增第 N 条（需你点头才生效）」）
PENDING_RE = re.compile(r'建议新增第\s*(\d+)\s*条')

#: ⚠ **逐条判据挂靠的锚点**（⚠ 锚点写在【正文】里，⚠ 不在标题里）
#: ⚠ **锚点落空 ⇒ ⇒ 报「判据失配」**（⚠ 不许静默跳过 ⇒ ⇒ 那是假绿）
ANCHORS = (
    ('assets', re.compile(r'assets\.json')),
    ('auto_sync', re.compile(r'自动同步')),
    ('secretctl', re.compile(r'secretctl')),
    ('home_agent', re.compile(r'home-agent')),
    ('port_registry', re.compile(r'port-registry')),
    ('data_class', re.compile(r'data_class')),
)


def section_31(text):
    """⚠ **§3.1 那一节**（⚠ 找不到就返回空串 ⇒ ⇒ 上层报不可判，⚠ 不许当「没有不变量」）。"""
    body = _pcp.slice_between(text, r'^###\s+3\.1\b', r'^###\s+3\.2\b')
    if not body:
        body = _pcp.slice_between(text, r'^###\s+3\.1\b', r'^##\s+4\.')
    return body or ''


def parse_invariants(text):
    """⚠ **声明面** —— §3.1 声明的不变量（⚠ 逐条：序号 · 标题 · 正文 · 是否待点头）。"""
    body = section_31(text)
    if not body:
        return []
    out = []
    for line in body.split('\n'):
        m = INV_ITEM_RE.match(line)
        if not m:
            continue
        out.append({'number': int(m.group(1)), 'title': m.group(2).strip(),
                    'body': m.group(3).strip(), 'pending': False})
    # ⚠ **待点头的那条**（⚠ 形态：blockquote 里用「」括起来的标题）
    pend = PENDING_RE.search(body)
    if pend:
        title = ''
        # ⚠⚠⚥ **只取【紧跟着的那几行 blockquote】** —— ⚠ 不许把后面的条目也吃进来
        #   ⇒ ⇒ ⚠ 否则这条的正文里会混进别的条目的锚点 ⇒ ⇒ **锚点多重** ⇒ ⇒ 假不可判
        quoted = []
        rest = body[pend.end():]
        first, _, tail = rest.partition('\n')
        for line in tail.split('\n'):
            s = line.strip()
            if not s:
                if quoted:
                    break
                continue
            if not s.startswith('>'):
                break
            quoted.append(s.lstrip('>').strip())
        tail = '\n'.join(quoted)
        for s in quoted:
            inner = s.replace('**', '')
            if '「' in inner and '」' in inner:
                title = inner.split('「', 1)[1].split('」', 1)[0].strip()
                break
        out.append({'number': int(pend.group(1)), 'title': title,
                    'body': tail, 'pending': True})
    return out


def declared_readonly_scripts(agents_text, strict=True):
    """⚠ **AGENTS.md 台账里声明为「只读」的那些 `scripts/` 条目**（⚠ 声明面）。

    ⚠⚠⚥ **自指剔除** —— ⚠ **本判据自己不许算进去**
      ⇒ ⇒ ⚠ 否则「登记本判据进 AGENTS.md」这件事本身会改变读数
      ⇒ ⇒ ⚠ **那不是读数，⚠ 是自指的回声**（⚠ 与 §5.139 同款）

    ⚠⚠⚥⚠§ **⚠ 两个口径，⚠ 都要报** ——
      ① **严格（`strict=True`）**：⚠ 只认【独立 token】的「只读」
        ⇒ ⇒ ⚠ 前面不许是汉字 ⇒ ⇒ 「**不只读**」「WAL **感知只读**连接」都排掉
      ② **宽松（`strict=False`）**：⚠ 整行提到「只读」就算
        ⇒ ⇒ ⚠ **但「不只读」/「非只读」必须排掉**（⚠ 否定面）
      ⇒ ⇒ ⚠ **两个口径差出来的那些，⚠ 就是【声明面漏掉的】**
      ⇒ ⇒ ⚠ **只报严格口径 ⇒ ⇒ 那个数就是【下界】**（⚠ §5.140 同款纪律）
    """
    out = []
    for row in _pcp._table_rows(agents_text or ''):
        if strict:
            ok = bool(READONLY_MARK_RE.search(row))
        else:
            ok = ('只读' in row) and not NEGATION_RE.search(row)
        if not ok:
            continue
        for cell in _pcp._split_cells(row):
            m = re.match(r'^`(scripts/[^`]+\.py)`$', cell.strip())
            if not m:
                continue
            rel = m.group(1)
            if os.path.basename(rel) == SELF_BASENAME:
                continue
            if rel not in out:
                out.append(rel)
            break
    return out


# ────────────────────────────────────────────── ④ 写能力面：AST 写形状

#: ⚠ **`os` 上那些会改文件的函数**（⚠ 名字是 stdlib 里的，⚠ 不会撞）
OS_WRITE = frozenset((
    'remove', 'unlink', 'rmdir', 'rename', 'replace', 'chmod', 'chown',
    'makedirs', 'mkdir', 'truncate', 'utime', 'symlink', 'link',
))

#: ⚠ **`shutil` 上那些会改文件的函数**
SH_WRITE = frozenset((
    'rmtree', 'copy', 'copy2', 'copyfile', 'copytree', 'move',
))

#: ⚠ **Path 独有的写方法名**（⚠ 这些名字在别处不存在 ⇒ ⇒ 不看接收者也是写）
PATH_ONLY_WRITE = frozenset((
    'write_text', 'write_bytes', 'unlink', 'rmdir', 'mkdir', 'touch',
    'chmod', 'rename', 'symlink_to', 'hardlink_to',
))

#: ⚠ **会写文件的方法名**（⚠ 文件对象的方法）
FILE_WRITE = frozenset(('write', 'writelines'))

#: ⚠ **tempfile 造出来的东西**（⚠ 写它 ⇒ 写副本，⚠ 不算破「不获得写能力」）
TEMP_FACTORY = frozenset(('mkdtemp', 'TemporaryDirectory', 'NamedTemporaryFile'))


def _base_names(node):
    """⚠ 表达式里出现过的所有名字（⚠ 用来判「写目标是不是临时目录里出来的」）。"""
    if node is None:
        return set()
    return set(n.id for n in ast.walk(node) if isinstance(n, ast.Name))


def _is_temp_call(node):
    """⚠ 这个调用是不是 `tempfile.mkdtemp()` 那一族。"""
    f = getattr(node, 'func', None)
    if not isinstance(f, ast.Attribute) or f.attr not in TEMP_FACTORY:
        return False
    return isinstance(f.value, ast.Name) and f.value.id == 'tempfile'


def _temp_names(scope):
    """⚠ **作用域里由 tempfile 造出来的那些名字**（⚠ **要传递地认**）。

    ⚠⚠⚥ **为什么必须传递** ——
      ⇒ ⇒ ⚠ 真实形状是 **间接的**：`tmpdir = tempfile.mkdtemp()` ⇒ ⇒
        `path = Path(tmpdir) / 'copy.py'` ⇒ ⇒ **`path.write_bytes(...)`**
      ⇒ ⇒ ⚠ **只看【直接】由 tempfile 造出来的名字 ⇒ ⇒ 会把副本误报成业务状态**
      ⇒ ⇒ ⚠ **形态 ≠ 危害**（⚠ 推广规则第三百零二号）⇒ ⇒ 这一层必须修对
    """
    direct = set()
    assigns = []
    for node in ast.walk(scope):
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    assigns.append((tgt.id, node.value))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) \
                and node.value is not None:
            assigns.append((node.target.id, node.value))
        # ⚠⚠⚥ **注意** —— ⚠ **`ast.walk(call)` 看不到【父节点】的 Assign**
        #   ⇒ ⇒ ⚠ 必须【从 Assign 往下看】，⚠ 不许从 Call 往上找
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and isinstance(node.value, ast.Call) \
                        and _is_temp_call(node.value):
                    direct.add(tgt.id)
        if isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                if item.optional_vars is None:
                    continue
                if not _is_temp_call(item.context_expr):
                    continue
                for n in ast.walk(item.optional_vars):
                    if isinstance(n, ast.Name):
                        direct.add(n.id)
    temps = set(direct)
    changed = True
    while changed:
        changed = False
        for name, value in assigns:
            if name in temps:
                continue
            if _base_names(value) & temps:
                temps.add(name)
                changed = True
    return temps


def _mode_is_write(node):
    """⚠ `open()` 的模式（⚠ 写着写字符时返回模式串，⚠ 否则返回 `None`）。"""
    mode = None
    if len(node.args) >= 2 and isinstance(node.args[1], ast.Constant):
        mode = node.args[1].value
    for kw in node.keywords:
        if kw.arg == 'mode' and isinstance(kw.value, ast.Constant):
            mode = kw.value.value
    if not isinstance(mode, str):
        return None
    if any(c in mode for c in ('w', 'a', 'x', '+')):
        return mode
    return None


def scan_write_shapes(src, path_label):
    """⚠ **一个源文件里的全部写形状**（⚠ 逐个：行号 · 形状 · 写目标 · 目标分类）。

    ⚠⚠⚥ **口径纪律** ——
      ① **按【调用签名】判，不靠类型猜** —— ⚠ `.replace` 的形状有三种：
         `str.replace`（⚠ **2 个位置参数**）· `datetime.replace`（⚠ **0 个位置参数**）
         · `Path.replace`（⚠ **1 个位置参数**）⇒ ⇒ **只有 1 个位置参数才是写**
      ② **写副本 ≠ 写业务状态** —— ⚠ 目标落在 tempfile 造出来的目录里 ⇒ ⇒ **副本**
         ⇒ ⇒ **不判为破**（⚠ 那是声明里写着的纪律）⇒ ⇒ ⚠ **两个数分开报**
      ③ **判不出来就报 `UNKNOWN`** —— ⚠ 不许猜（⚠ 与 §5.126 同款纪律）
    """
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return None
    hits = []
    temps = _temp_names(tree)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        shape = None
        target = None
        if isinstance(f, ast.Name) and f.id == 'open':
            if _mode_is_write(node) is None:
                continue
            shape = 'open(%r)' % _mode_is_write(node)
            target = node.args[0] if node.args else None
        elif isinstance(f, ast.Attribute):
            base = f.value
            if isinstance(base, ast.Name) and base.id == 'os' and f.attr in OS_WRITE:
                shape = 'os.' + f.attr
                target = node.args[0] if node.args else base
            elif isinstance(base, ast.Name) and base.id == 'shutil' and f.attr in SH_WRITE:
                shape = 'shutil.' + f.attr
                # ⚠ **复制类写的是【目的地】**（⚠ `copy2(src, dst)` 写的是 dst）
                # ⚠ **删除/移动类写的是【被动的那个】**
                if f.attr in ('copy', 'copy2', 'copyfile', 'copytree', 'move'):
                    target = node.args[1] if len(node.args) >= 2 else base
                else:
                    target = node.args[0] if node.args else base
            elif f.attr in PATH_ONLY_WRITE:
                shape = '.' + f.attr
                target = base
            elif f.attr in FILE_WRITE:
                shape = '.' + f.attr
                target = base
            elif f.attr == 'replace' and len(node.args) == 1:
                shape = '.replace(Path)'
                target = base
        if shape is None:
            continue
        names = _base_names(target)
        kind = 'TEMPORARY' if (names & temps) else 'BUSINESS'
        seg = ast.get_source_segment(src, target) if target is not None else ''
        hits.append({'line': node.lineno, 'shape': shape, 'target': (seg or '')[:80],
                     'target_kind': kind, 'scope': path_label})
    hits.sort(key=lambda h: (h['line'], h['shape']))
    return hits


# ────────────────────────────────────────────── ③ 判定面：逐条判据

#: ⚠ **可判桶**（⚠ 「谁有能力判」—— ⚠ 不是「谁破了」）
BUCKET_REPO = 'REPO'          # 仓内可判：实物在本仓
BUCKET_CROSS = 'CROSS_REPO'   # 跨仓：真相在别的仓，⚠ 本仓判不了
BUCKET_PENDING = 'PENDING'    # 待点头：还没生效

#: ⚠ **一台机器上的机器状态**（⚠ 本波没用到，⚠ 留位是为了将来能加）
BUCKET_MACHINE = 'MACHINE'


def _load_json(root, rel):
    """⚠ 读仓内一份 JSON（⚠ 读不到 ⇒ ⇒ 返回 `None`，⚠ 不许当「空」）。"""
    p = Path(root) / rel
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return None


def _records(assets):
    """⚠ **资产台账的记录列表**（⚠ dict 形态与 list 形态都收）。"""
    if not isinstance(assets, dict):
        return None
    rows = assets.get('assets')
    if isinstance(rows, list):
        return [r for r in rows if isinstance(r, dict)]
    if isinstance(rows, dict):
        return [r for r in rows.values() if isinstance(r, dict)]
    return None


def _verdict(state, bucket, reason, evidence=None, parts=None):
    """⚠ **一条判定**（⚠ 三态 ＋ 桶 ＋ 证据 ＋ **可拆的分半**）。

    ⚠⚠⚥ **`parts` 是给「一条不变量有多半」准备的** ——
      ⇒ ⇒ **一行只有一个状态** ⇒ ⇒ **有一半判不了 ⇒ ⇒ 那半必须被单独点名**
      ⇒ ⇒ **不许把「一半不可判」折成「守住」**（⚠ 那是假绿）
    """
    return {'state': state, 'bucket': bucket, 'reason': reason,
            'evidence': list(evidence or []), 'parts': parts}


def check_assets_split(root):
    """⚠ **不变量 ①「登记 ≠ 采集授权」** —— ⚠ 三问，全在仓内可判。

    ⚠ ① **登记态与授权态是不是两个字段？** ⇒ ⇒ 缺一个 ⇒ ⇒ **不可判**
      （⚠ 粘在一起 ⇒ 分不出「登记了」与「准采了」⇒ ⇒ **不可判 ≠ 没破**）
    ⚠ ② **越域采集有没有？** ⇒ ⇒ `coverage.out_of_scope_domains` 里的域
      ⇒ ⇒ 它们的记录必须**未授权** ⇒ ⇒ 否则 ⇒ **破了**
    ⚠ ③ **两份台账有没有被合成一份？** ⇒ ⇒ 一方的权威根里不许登记另一方
    """
    assets = _load_json(root, ASSETS_REL)
    ops = _load_json(root, OPS_CONFIG_REL)
    if assets is None or ops is None:
        return _verdict(UNJUDGEABLE, BUCKET_REPO,
                        '⚠ 两份台账有一份读不到 ⇒ ⇒ 不可判（⚠ 读不到 ≠ 没有）')
    rows = _records(assets)
    if rows is None:
        return _verdict(UNJUDGEABLE, BUCKET_REPO,
                        '⚠ 资产台账的 `assets` 形状认不出 ⇒ ⇒ 不可判')
    missing = [r.get('asset_id') for r in rows
               if 'domain' not in r or 'collection_policy' not in r]
    if missing:
        return _verdict(UNJUDGEABLE, BUCKET_REPO,
                        '⚠ %d 条记录没有把「登记态」与「采集授权」分成两个字段 ⇒ ⇒ 不可判'
                        % len(missing),
                        ['%s:assets[].domain/collection_policy' % ASSETS_REL])
    coverage = assets.get('coverage') or {}
    out_of_scope = [d for d in (coverage.get('out_of_scope_domains') or [])
                    if isinstance(d, str)]
    bad = []
    for r in rows:
        if r.get('domain') not in out_of_scope:
            continue
        policy = str(r.get('collection_policy') or '')
        if any(m in policy.lower() for m in AUTHORIZED_MARKERS):
            bad.append('%s(%s)' % (r.get('asset_id'), r.get('domain')))
    if bad:
        return _verdict(VIOLATED, BUCKET_REPO,
                        '⚠ %d 条越域记录带着采集授权 ⇒ ⇒ 破了「登记 ≠ 采集授权」' % len(bad),
                        ['%s:assets[] ⇒ %s' % (ASSETS_REL, ', '.join(bad[:5]))])
    roots = assets.get('authority_roots') or {}
    merged = [k for k in roots if OPS_CONFIG_REL.split('/')[-1] in str(k) + str(roots[k])]
    if merged:
        return _verdict(VIOLATED, BUCKET_REPO,
                        '⚠ 资产台账把采集台账登记进了自己的权威根 ⇒ ⇒ 两份台账被合成一份',
                        ['%s:authority_roots' % ASSETS_REL])
    out_rows = [r for r in rows if r.get('domain') in out_of_scope]
    return _verdict(INTACT, BUCKET_REPO,
                    '⚠ %d 条记录都是「登记态 + 授权态」两个字段 · %d 条越域记录（%s）全部未授权 · 两份台账各登记各的'
                    % (len(rows), len(out_rows),
                       '、'.join(out_of_scope) if out_of_scope else '（无）'),
                    ['%s:coverage.out_of_scope_domains' % ASSETS_REL,
                     '%s' % OPS_CONFIG_REL])


def check_auto_sync(root):
    """⚠ **不变量 ②「单位域事实不自动进家庭域管道」** —— ⚠ **跨仓 ⇒ 本仓判不了**。

    ⚠⚠⚥ **为什么不可判** ——
      ⇒ ⇒ ⚠ **「自动同步」是一段【管道】，⚠ 而管道不在本仓**（⚠ 采集与回写都在别的仓）
      ⇒ ⇒ ⚠ 本仓最多只能看到**声明**（⚠ `coverage.reconciliation`）
      ⇒ ⇒ ⚠ **声明 ≠ 执行** ⇒ ⇒ **报不可判，⚠ 不许折成「没破」**
    """
    assets = _load_json(root, ASSETS_REL)
    declared = False
    if isinstance(assets, dict):
        cov = assets.get('coverage') or {}
        text = ' '.join(str(cov.get(k) or '') for k in ('reconciliation', 'out_of_scope_note'))
        declared = ('自动同步' in text) or ('不做自动同步' in text)
    return _verdict(UNJUDGEABLE, BUCKET_CROSS,
                    '⚠ 「自动同步」要跨仓看那段管道 ⇒ ⇒ 本仓不可判；'
                    '⚠ 本仓只看到声明（⚠ 声明在不在：%s）⇒ ⇒ **声明 ≠ 执行**'
                    % ('在' if declared else '不在'),
                    ['%s:coverage.reconciliation' % ASSETS_REL])


def collect_write_capability(root, agents_text):
    """⚠ **写能力面** —— 声明为只读的那些工具，逐个的写形状。

    ⚠⚠⚥ **四个子面不许折成一个数** ——
      ① **声明面**（`declared`）：⚠ 台账里声明为只读的有几个
      ② **规模面**（`writes`）：⚠ 一共几个写形状（⚠ **形态**）
      ③ **危害面**（`business_writes`）：⚠ 写的是**业务状态**而不是临时副本（⚠ **危害**）
      ④ **副本面**（`temporary_writes`）：⚠ 写的是 tempfile 造出来的副本（⚠ **声明里写着的纪律**）
    """
    strict_list = declared_readonly_scripts(agents_text, strict=True)
    loose_list = declared_readonly_scripts(agents_text, strict=False)
    # ⚠ **扫【并集】** —— ⚠ 只扫严格口径 ⇒ ⇒ 那个数就是【下界】
    declared = list(strict_list)
    for rel in loose_list:
        if rel not in declared:
            declared.append(rel)
    rows = []
    for rel in declared:
        p = Path(root) / rel
        row = {'script': rel, 'state': 'SCANNED', 'writes': [],
               'business_writes': [], 'temporary_writes': [],
               'in_strict': rel in strict_list,
               'in_loose': rel in loose_list}
        if not p.is_file():
            row['state'] = 'MISSING'
            rows.append(row)
            continue
        try:
            src = p.read_text(encoding='utf-8', errors='replace')
        except OSError:
            row['state'] = 'UNREADABLE'
            rows.append(row)
            continue
        hits = scan_write_shapes(src, rel)
        if hits is None:
            row['state'] = 'UNPARSABLE'
            rows.append(row)
            continue
        row['writes'] = hits
        row['business_writes'] = [h for h in hits if h['target_kind'] == 'BUSINESS']
        row['temporary_writes'] = [h for h in hits if h['target_kind'] == 'TEMPORARY']
        rows.append(row)
    return rows


def check_readonly_writers(cap_rows):
    """⚠ **不变量 ③「只读报告器不获得写能力」** —— ⚠ 判据是【写业务状态】，⚠ 不是【有写形状】。"""
    if not cap_rows:
        return _verdict(UNJUDGEABLE, BUCKET_REPO,
                        '⚠ 台账里一条「只读」声明都读不到 ⇒ ⇒ 不可判（⚠ 读不到 ≠ 没有）')
    unscanned = [r['script'] for r in cap_rows if r['state'] != 'SCANNED']
    if unscanned:
        return _verdict(UNJUDGEABLE, BUCKET_REPO,
                        '⚠ %d 个声明只读的工具读不到或解析不了 ⇒ ⇒ 不可判（⚠ 不可判 ≠ 没破）'
                        % len(unscanned),
                        ['%s' % s for s in unscanned[:5]])
    biz = []
    for r in cap_rows:
        for h in r['business_writes']:
            biz.append('%s:%d %s' % (r['script'], h['line'], h['shape']))
    if biz:
        return _verdict(VIOLATED, BUCKET_REPO,
                        '⚠ %d 处写的是业务状态 ⇒ ⇒ 「只读报告器」拿到了写能力' % len(biz),
                        biz[:8])
    tmp = sum(len(r['temporary_writes']) for r in cap_rows)
    return _verdict(INTACT, BUCKET_REPO,
                    '⚠ %d 个声明只读的工具：⚠ **写业务状态 0 处** · ⚠ 写临时副本 %d 处'
                    '（⚠ 那是声明里写着的纪律，⚠ 不算破）'
                    % (len(cap_rows), tmp),
                    ['%s' % r['script'] for r in cap_rows
                     if r['temporary_writes']][:5])


def check_home_agent(root):
    """⚠ **不变量 ④「家庭域授权独立于单位实验网」** —— ⚠ `home-agent` 不并入本仓。"""
    files = _sla.list_repo_files(root)
    vendored = [f for f in files if f.split('/')[0] == 'home-agent']
    if vendored:
        return _verdict(VIOLATED, BUCKET_REPO,
                        '⚠ 本仓里有一份 `home-agent` ⇒ ⇒ 两仓被并成一份',
                        ['%s' % f for f in vendored[:5]])
    assets = _load_json(root, ASSETS_REL)
    rows = _records(assets) if isinstance(assets, dict) else None
    if rows is None:
        return _verdict(UNJUDGEABLE, BUCKET_REPO,
                        '⚠ 资产台账读不到 ⇒ ⇒ 本仓这一面不可判')
    home_rows = [r for r in rows if r.get('domain') == 'home']
    missing = [r.get('asset_id') for r in home_rows
               if not (r.get('ssh_alias') or r.get('authority_path'))]
    if missing:
        return _verdict(UNJUDGEABLE, BUCKET_REPO,
                        '⚠ %d 条家庭域记录没有寻址锚点 ⇒ ⇒ 分不出「登记」与「内嵌副本」⇒ ⇒ 不可判'
                        % len(missing),
                        ['%s:assets[] ⇒ %s' % (ASSETS_REL, ', '.join(map(str, missing[:5])))])
    return _verdict(INTACT, BUCKET_REPO,
                    '⚠ 本仓没有 `home-agent` 的副本 · %d 条家庭域记录都带寻址锚点（⚠ 是登记，⚠ 不是内嵌）'
                    % len(home_rows),
                    ['%s:assets[domain=home]' % ASSETS_REL])


def check_ports(root):
    """⚠ **不变量 ⑤「ports.json 不并入 port-registry.yaml」** —— ⚠ 三问，⚠ 全在仓内。"""
    ports = _load_json(root, PORTS_REL)
    if ports is None:
        return _verdict(UNJUDGEABLE, BUCKET_REPO,
                        '⚠ 端口索引读不到 ⇒ ⇒ 不可判（⚠ 读不到 ≠ 没并入）')
    note = str(ports.get('scope_note') or '')
    if not any(w in note for w in ('不覆盖', '不复制', '不替代')):
        return _verdict(UNJUDGEABLE, BUCKET_REPO,
                        '⚠ 端口索引自己的「不覆盖 / 不复制 / 不替代」声明不在了 ⇒ ⇒ 声明面没了 ⇒ ⇒ 不可判',
                        ['%s:scope_note' % PORTS_REL])
    regs = ports.get('external_registries') or []
    embedded = []
    for r in regs:
        if not isinstance(r, dict):
            continue
        if 'port-registry' not in str(r.get('path') or '') + str(r.get('name') or ''):
            continue
        rel = str(r.get('relationship') or '')
        if rel != 'reference-only':
            embedded.append('%s（relationship=%s）' % (r.get('name'), rel or '（缺）'))
        for k, v in r.items():
            if isinstance(v, list) and v and isinstance(v[0], (dict, list)):
                embedded.append('%s（内嵌了 %s 的清单）' % (r.get('name'), k))
    if embedded:
        return _verdict(VIOLATED, BUCKET_REPO,
                        '⚠ 端口索引把 `port-registry` 当成了自己的内容 ⇒ ⇒ 并入了',
                        embedded[:5])
    writers = []
    for rel in _sla.list_repo_files(root):
        if not rel.endswith('.py'):
            continue
        p = Path(root) / rel
        if not p.is_file():
            continue
        try:
            src = p.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        for h in (scan_write_shapes(src, rel) or []):
            if 'port-registry' in h['target']:
                # ⚠ **证据要带【写目标】** —— ⚠ 不然读者得自己回去找那一行
                writers.append('%s:%d %s → %s'
                               % (rel, h['line'], h['shape'], h['target']))
    if writers:
        return _verdict(VIOLATED, BUCKET_REPO,
                        '⚠ 本仓有 %d 处会写 `port-registry` ⇒ ⇒ 并入了' % len(writers),
                        writers[:5])
    return _verdict(INTACT, BUCKET_REPO,
                    '⚠ 外部登记是 `reference-only`（⚠ 只引用不内嵌）· 本仓没有一处写 `port-registry`',
                    ['%s:external_registries' % PORTS_REL])


def check_data_class(root, plan_text=None, invariants=None, machine_params=None,
                     pending=False):
    """⚠ **不变量 ⑥「知识摄入与索引必须带 data_class」** —— ⚠ §5.142 那份判据。

    ⚠⚠⚥ **这一条有三半，⚠ 桶不一样** ——
      ⇒ ⇒ **本仓那半**（投递面 · 执行面 · 索引面）⇒ ⇒ **本仓判得了**
      ⇒ ⇒ **机器那一半**（个人检索层的摄入根覆盖）⇒ ⇒ **机器级**（⚠ 两机读数可能不同）
      ⇒ ⇒ **仓外那半**（记忆 RBAC · 回灌器 · 出境闸）⇒ ⇒ **本仓判不了**

    ⚠⚠⚥ **⚠ 唯一实现不许复制** ⇒ ⇒ **这里引 §5.142 那份**（⚠ 不重写判定）
      ⇒ ⇒ ⚠ **延迟导入**（⚠ 那边反过来引本模块的解析器 ⇒ ⇒ 顶层会成环）
    """
    if pending:
        # ⚠⚠⚥ **还等着点头的那一条【没生效】** ⇒ ⇒ **不可判 ≠ 没破**
        #   ⇒ ⇒ ⚠ 它不是「破了」，⚠ 也不是「守住了」
        return _verdict(UNJUDGEABLE, BUCKET_PENDING,
                        '⚠ 这条还等着点头 ⇒ ⇒ 还没生效 ⇒ ⇒ **不可判 ≠ 没破**（⚠ 它不是「破了」）',
                        ['§3.1 建议新增第 6 条'])
    import data_class_audit as _dca          # noqa: PLC0415 —— 延迟导入（避免成环）
    out = _dca.audit(root=root, plan_text=plan_text, invariants=invariants,
                     **(machine_params or {}))
    verdicts = out.get('verdicts') or {}
    repo = verdicts.get('repo_only') or {}
    cross = out.get('cross_repo') or {}
    machine = out.get('machine') or {}
    cross_rows = cross.get('rows') or []
    state = verdicts.get('state') or UNJUDGEABLE
    parts = {
        'repo': {
            'state': repo.get('state', UNJUDGEABLE),
            'note': '⚠ 本仓那半（投递面 · 执行面 · 索引面）',
            'intact': repo.get('intact', 0), 'violated': repo.get('violated', 0),
            'unjudgeable': repo.get('unjudgeable', 0),
        },
        'machine': {
            'state': (VIOLATED if machine.get('unit_exposed') else
                      (UNJUDGEABLE if machine.get('unit_exposed') is None else INTACT)),
            'unit_exposed': machine.get('unit_exposed'),
            'note': '⚠ 机器那一半（个人检索层的摄入根覆盖）⇒ ⇒ **机器级读数**',
        },
        'cross_repo': {
            'state': UNJUDGEABLE if cross_rows else INTACT,
            'count': len(cross_rows),
            'surfaces': [r.get('surface') for r in cross_rows],
            'note': '⚠ 仓外那半 ⇒ ⇒ **本仓判不了** ⇒ ⇒ **不可判 ≠ 没破**',
        },
    }
    reason = ('⚠ 本仓那半：守住 %d · 破了 %d · 不可判 %d；'
              '⚠ 机器那一半：%s；⚠ 仓外那半 %d 条 ⇒ ⇒ **不可判 ≠ 没破**'
              % (repo.get('intact', 0), repo.get('violated', 0),
                 repo.get('unjudgeable', 0),
                 ('破了' if machine.get('unit_exposed') else
                  ('不可判' if machine.get('unit_exposed') is None else '守住')),
                 len(cross_rows)))
    evidence = ['⚠ §5.142：`python3 scripts/data_class_audit.py --json`']
    evidence += ['⚠ 仓外：%s' % s for s in parts['cross_repo']['surfaces'][:8]]
    return _verdict(state, BUCKET_REPO, reason, evidence, parts=parts)


def _dispatch(anchor, root, cap_rows, plan_text=None, invariants=None,
               machine_params=None, pending=False):
    """⚠ 锚点 → 那条不变量的判据（⚠ 一个锚点一个判据，⚠ 不许复用一个）。"""
    if anchor == 'assets':
        return check_assets_split(root)
    if anchor == 'auto_sync':
        return check_auto_sync(root)
    if anchor == 'secretctl':
        return check_readonly_writers(cap_rows)
    if anchor == 'home_agent':
        return check_home_agent(root)
    if anchor == 'port_registry':
        return check_ports(root)
    if anchor == 'data_class':
        return check_data_class(root, plan_text=plan_text, invariants=invariants,
                                machine_params=machine_params, pending=pending)
    return None


def audit(text, root, machine_params=None):
    """⚠ **四个面**（⚠ 声明 / 可判 / 判定 / 写能力）—— ⚠ 不许折成一个数。"""
    out = {'readable': bool(text), 'section_found': False,
           'invariants': [], 'detail': ''}
    if not text:
        out['verdict'] = 'UNREADABLE'
        out['scale'] = {'invariants_total': 0}
        out['detail'] = '⚠ 方案文档读不到 ⇒ ⇒ **不可判 ≠ 没有不变量**'
        return out

    invariants = parse_invariants(text)
    if not invariants:
        # ⚠⚠⚥ **「读不到 §3.1」≠「一条不变量都没有」** ⇒ ⇒ **不可判 ≠ 零**
        out['verdict'] = 'UNREADABLE'
        out['readable'] = False
        out['scale'] = {'invariants_total': 0, 'pending_declared': 0,
                        'bucket_REPO': 0, 'bucket_CROSS_REPO': 0, 'bucket_PENDING': 0,
                        'note': '⚠ §3.1 读不到 ⇒ ⇒ **不可判 ≠ 没有不变量**'}
        out['judgable'] = {'buckets': {}, 'repo_judgeable': 0,
                           'note': '⚠ §3.1 读不到 ⇒ ⇒ 本面不可判'}
        out['verdicts'] = {'intact': 0, 'violated': 0, 'unjudgeable': 0,
                           'intact_rows': [], 'violated_rows': [], 'unjudgeable_rows': [],
                           'note': '⚠ §3.1 读不到 ⇒ ⇒ **不可判 ≠ 零**'}
        out['write_capability'] = {'declared': 0, 'scripts_with_write': 0,
                                   'scripts_with_business_write': 0,
                                   'business_write_sites': 0, 'temporary_write_sites': 0,
                                   'rows': [],
                                   'note': '⚠ §3.1 读不到 ⇒ ⇒ 本面不可判'}
        out['detail'] = '⚠ §3.1 读不到 ⇒ ⇒ **不可判 ≠ 没有不变量**'
        return out
    out['section_found'] = True
    agents_text = _sla.read_text(str(Path(root) / AGENTS_REL))
    cap_rows = collect_write_capability(root, agents_text)

    rows = []
    for inv in invariants:
        haystack = inv['title'] + '\n' + inv['body']
        matched = [name for name, rx in ANCHORS if rx.search(haystack)]
        if not matched:
            v = _verdict(UNJUDGEABLE, BUCKET_REPO,
                         '⚠ 判据失配：⚠ 这条不变量正文里认不出任何锚点 ⇒ ⇒ 不可判'
                         '（⚠ 不许静默跳过 ⇒ ⇒ 那是假绿）')
        elif len(matched) > 1:
            v = _verdict(UNJUDGEABLE, BUCKET_REPO,
                         '⚠ 判据失配：⚠ 锚点多重（%s）⇒ ⇒ 认不出是哪条 ⇒ ⇒ 不可判'
                         % '、'.join(matched))
        else:
            v = _dispatch(matched[0], root, cap_rows,
                          plan_text=text, invariants=invariants,
                          machine_params=machine_params,
                          pending=bool(inv.get('pending')))
            if v is None:
                v = _verdict(UNJUDGEABLE, BUCKET_REPO,
                             '⚠ 锚点 %s 没有挂判据 ⇒ ⇒ 不可判' % matched[0])
        parts = v.get('parts') or None
        partial = bool(parts) and any(
            p.get('state') == UNJUDGEABLE for p in parts.values())
        machine_dependent = bool(parts) and 'machine' in parts
        row = {'number': inv['number'], 'title': inv['title'], 'pending': inv['pending'],
               'anchors': matched, 'state': v['state'], 'bucket': v['bucket'],
               'reason': v['reason'], 'evidence': v['evidence'],
               'parts': parts, 'partial': partial,
               'machine_dependent': machine_dependent}
        rows.append(row)

    buckets = {}
    for r in rows:
        buckets[r['bucket']] = buckets.get(r['bucket'], 0) + 1
    intact = [r for r in rows if r['state'] == INTACT]
    violated = [r for r in rows if r['state'] == VIOLATED]
    unjudge = [r for r in rows if r['state'] == UNJUDGEABLE]
    out['invariants'] = rows

    out['scale'] = {
        'invariants_total': len(rows),
        'pending_declared': len([r for r in rows if r['pending']]),
        'bucket_REPO': buckets.get(BUCKET_REPO, 0),
        'bucket_CROSS_REPO': buckets.get(BUCKET_CROSS, 0),
        'bucket_PENDING': buckets.get(BUCKET_PENDING, 0),
        'note': '⚠ **规模面** ＝ §3.1 声明了几条不变量 · 分几个桶；'
                '⚠ **规模 ≠ 危害**（⚠ 推广规则第三百四十四版）⇒ ⇒ 不许折成一个「合规率」',
    }
    out['judgable'] = {
        'buckets': buckets,
        'repo_judgeable': len([r for r in rows if r['bucket'] == BUCKET_REPO]),
        'note': '⚠ **可判面** ＝ 「谁有能力判」；⚠ **本仓判不了的那些不许算进「没破」**',
    }
    partial_rows = [r for r in rows if r.get('partial')]
    stable_rows = [r for r in rows if not r.get('machine_dependent')]
    stable_intact = [r for r in stable_rows if r['state'] == INTACT]
    stable_violated = [r for r in stable_rows if r['state'] == VIOLATED]
    stable_unjudge = [r for r in stable_rows if r['state'] == UNJUDGEABLE]
    out['verdicts'] = {
        'intact': len(intact),
        'violated': len(violated),
        'unjudgeable': len(unjudge),
        'intact_rows': [r['number'] for r in intact],
        'violated_rows': [r['number'] for r in violated],
        'unjudgeable_rows': [r['number'] for r in unjudge],
        'partially_unjudgeable': len(partial_rows),
        'partially_unjudgeable_rows': [r['number'] for r in partial_rows],
        'repo_only': {
            'intact': len(stable_intact),
            'violated': len(stable_violated),
            'unjudgeable': len(stable_unjudge),
            'intact_rows': [r['number'] for r in stable_intact],
            'violated_rows': [r['number'] for r in stable_violated],
            'unjudgeable_rows': [r['number'] for r in stable_unjudge],
            'note': '⚠ **仓内确定性那一份**（⚠ 机器级那几条被剔掉 ⇒ ⇒ '
                    '两台机上这几个数必须逐字相同 ⇒ ⇒ 否则是判据漂了）',
        },
        'note': '⚠ **判定面** ＝ 逐条 `INTACT` / `VIOLATED` / `UNJUDGEABLE`；'
                '⚠ **不可判 ≠ 零 ≠ 没破**（⚠ 读不到就报 `UNJUDGEABLE` ＋ 理由）；'
                '⚠ **部分不可判的行单列**（⚠ 不许把整行读成「守住」）',
    }
    out['write_capability'] = {
        'declared': len(cap_rows),
        'declared_strict': len([r for r in cap_rows if r['in_strict']]),
        'declared_loose': len([r for r in cap_rows if r['in_loose']]),
        'only_loose': [r['script'] for r in cap_rows if not r['in_strict']],
        'scripts_with_write': len([r for r in cap_rows if r['writes']]),
        'scripts_with_business_write': len([r for r in cap_rows if r['business_writes']]),
        'business_write_sites': sum(len(r['business_writes']) for r in cap_rows),
        'temporary_write_sites': sum(len(r['temporary_writes']) for r in cap_rows),
        'rows': [{'script': r['script'], 'state': r['state'],
                  'writes': len(r['writes']),
                  'business_writes': len(r['business_writes']),
                  'temporary_writes': len(r['temporary_writes']),
                  'in_strict': r['in_strict']}
                 for r in cap_rows],
        'note': '⚠ **写能力面** ＝ 「声明为只读」的那些工具到底能不能写；'
                '⚠ **形态（写形状数）≠ 危害（写业务状态的处数）**；'
                '⚠ **写临时副本不算破**（⚠ 那是声明里写着的纪律）',
    }
    if violated:
        out['verdict'] = 'VIOLATED'
    elif unjudge:
        out['verdict'] = 'PARTLY_JUDGEABLE'
    else:
        out['verdict'] = 'INTACT'
    out['detail'] = (
        '⚠ **§3.1 %d 条不变量**（⚠ 待点头 %d 条）⇒ ⇒ 桶：仓内可判 %d / 跨仓 %d / 待点头 %d\n'
        '⚠ **判定**：守住 %d 条 · 破了 %d 条 · 不可判 %d 条 ⇒ ⇒ **不可判 ≠ 没破**\n'
        '⚠ **写能力面**：声明只读 %d 个（⚠ 严格 %d · 宽松 %d）⇒ ⇒ **写业务状态 %d 处** · 写临时副本 %d 处'
        % (len(rows), len([r for r in rows if r['pending']]),
           buckets.get(BUCKET_REPO, 0), buckets.get(BUCKET_CROSS, 0),
           buckets.get(BUCKET_PENDING, 0),
           len(intact), len(violated), len(unjudge),
           len(cap_rows),
           out['write_capability']['declared_strict'],
           out['write_capability']['declared_loose'],
           out['write_capability']['business_write_sites'],
           out['write_capability']['temporary_write_sites']))
    return out


# ────────────────────────────────────────────── 人读的一份

def render(out):
    """⚠ **人读的一份** —— ⚠ **四个面分开**（⚠ 不许折成一个数）。"""
    lines = []
    lines.append('⚠ **方案不变量体检**（§5.141 · 只读 · 不判红）')
    if not out.get('readable'):
        lines.append('  ⚠ 方案文档里 §3.1 读不到 ⇒ ⇒ **不可判 ≠ 没有不变量**')
        return '\n'.join(lines)
    sc = out['scale']
    vd = out['verdicts']
    wc = out['write_capability']
    lines.append('  · §3.1 不变量：**%d 条**（⚠ 待点头 **%d** 条）'
                 % (sc['invariants_total'], sc['pending_declared']))
    lines.append('  · 可判桶：仓内可判 **%d** · 跨仓 **%d** · 待点头 **%d**'
                 % (sc['bucket_REPO'], sc['bucket_CROSS_REPO'], sc['bucket_PENDING']))
    lines.append('  · 判定：守住 **%d** · 破了 **%d** · 不可判 **%d** ⇒ ⇒ **不可判 ≠ 没破**'
                 % (vd['intact'], vd['violated'], vd['unjudgeable']))
    lines.append('  · 写能力面：声明只读 **%d** 个（⚠ 严格 **%d** · 宽松 **%d**）'
                 '⇒ ⇒ **写业务状态 %d 处** · 写临时副本 %d 处'
                 % (wc['declared'], wc['declared_strict'], wc['declared_loose'],
                    wc['business_write_sites'], wc['temporary_write_sites']))
    lines.append('')
    lines.append('逐条（⚠ `桶/状态`）：')
    for r in out['invariants']:
        lines.append('  %d. [%s/%s] %s'
                     % (r['number'], r['bucket'], r['state'], r['title'] or '（标题读不到）'))
        lines.append('      ⇒ %s' % r['reason'])
        for e in r['evidence'][:4]:
            lines.append('        · %s' % e)
    if wc['rows']:
        lines.append('')
        lines.append('写能力逐个（⚠ 声明只读的那些）：')
        for r in wc['rows']:
            lines.append('  · %-46s %-12s 写形状 %d · 业务 %d · 副本 %d'
                         % (r['script'], r['state'], r['writes'],
                            r['business_writes'], r['temporary_writes']))
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description='方案不变量体检（只读 · 不判红 · 不加门禁面）')
    ap.add_argument('--root', default=str(ROOT), help='仓根（可注入）')
    ap.add_argument('--plan', default=None, help='方案文档路径（默认取仓内那一份）')
    ap.add_argument('--now', default=None, help='测量时刻（ISO 8601 · 可注入）')
    ap.add_argument('--json', action='store_true', help='出 JSON')
    args = ap.parse_args(argv)

    root = Path(args.root)
    plan = Path(args.plan) if args.plan else root / _pcp.PLAN_DOC
    text = _sla.read_text(str(plan))
    out = audit(text, root)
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
