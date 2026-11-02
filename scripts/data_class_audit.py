#!/usr/bin/env python3
"""**「知识摄入与索引必须带 `data_class`」体检** —— §3.1 第 6 条有没有被破、有没有人看着（只读 · §5.142）

⚠⚠⚥⚠§ **这一波问的是【方案自己给自己的那条数据分级承诺】** ——
  ⇒ ⇒ ⚠ **§3.1 第 6 条「知识摄入与索引必须带 `data_class`；单位域资料默认不进个人检索层与个人记忆体」**
  ⇒ ⇒ ⚠ **此前本仓守着它的判据是 0 条** ⇒ ⇒ 而 §1.1 写得很清楚：
    ⚠ **整套病就是「声明与执行之间的缝隙」** ⇒ ⇒ **而这条缝恰好落在方案自己的承诺上**

⚠⚠⚥⚠§ **这一条有【两半】，⚠ 桶不一样** ——
  ⇒ ⇒ ⚠ **本仓那半**（投递面 · 执行面 · 索引面）⇒ ⇒ **本仓判得了**
  ⇒ ⇒ ⚠ **仓外那半**（记忆 RBAC · 记忆回灌器 · 出境闸）⇒ ⇒ **本仓判不了**
    ⇒ ⇒ **不可判 ≠ 没破**（⚠ 不许折成「没破」）

⚠⚠⚥⚠§ **四个面（⚠ 不许折成一个数）** ——
  ① **声明面**（`declaration`）：⚠ 词表从**协议契约**抽 · ⚠ 信封键从**同一份契约**抽
  ② **可判面**（`judgable`）：⚠ 逐项 → 桶（⚠ 仓内可判 / 机器级 / 跨仓）
  ③ **判定面**（`verdicts`）：⚠ 逐检查 `INTACT` / `VIOLATED` / `UNJUDGEABLE` ＋ 证据
  ④ **跨仓面**（`cross_repo`）：⚠ 仓外那半逐条点名 ⇒ ⇒ **不许折成「没破」**

⚠⚠⚥⚠§ **五条口径纪律** ——
  ① **不可判 ≠ 零 ≠ 没破**（⚠ 读不到就报 `UNJUDGEABLE` ＋ 理由）
  ② **词表与信封键【从协议契约抽】—— ⚠ 不许写死**
    （⚠ 写死 ⇒ ⇒ 协议改了判据不会知道 ⇒ ⇒ 那是假绿）
  ③ **信封锚点 = 协议声明的必填键【减去被审的那个键】**
    ⇒ ⇒ **构造上就不循环**（⚠ 锚点不是 `data_class`）
  ④ **声明 vs 实到要分两个数**（⚠ 文件头声明的 class vs 代码里实际发出的 class）
  ⑤ **规模 ≠ 危害**（⚠ 站点数 ≠ 违规数）

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不判红**（⚠ 只产读数 ⇒ ⇒ **遵守「不再加门禁」**）⇒ ⇒ CI 上的真闸是合同测试
⚠ **不加 `--fail-on-*`**（⚠ ⇒ ⇒ **门禁面仍 41**）

用法：
    python3 scripts/data_class_audit.py
    python3 scripts/data_class_audit.py --json
"""
from __future__ import annotations

import argparse
import ast
import io
import json
import os
import re
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import memory_layer_probe as _mlp          # noqa: E402 —— 域→data_class 的唯一实现（引它，不复制）
import curation_candidates_probe as _ccp   # noqa: E402 —— 策展面的默认纳入集（引它，不复制）
import invariant_audit as _ia              # noqa: E402 —— §3.1 不变量解析（引它，不复制）
import plan_coverage_probe as _pcp         # noqa: E402 —— 小节切片（引它，不复制）
from _provenance import provenance         # noqa: E402 —— 读数的出处唯一真源

#: ⚠ **三态**（⚠ 引 §5.138 那一份 ⇒ ⇒ 不复制）
INTACT = _ia.INTACT
VIOLATED = _ia.VIOLATED
UNJUDGEABLE = _ia.UNJUDGEABLE

#: ⚠ **本判据自己那一节**（⚠ 自指剔除 —— ⚠ 与 §5.139 同款）
SELF_SECTION_NUM = '5.142'

#: ⚠ **本判据自己的文件名**（⚠ 运行时取，⚠ 不许写死字面量）
SELF_BASENAME = Path(__file__).name

#: ⚠ **协议契约的仓内相对路径**（⚠ 词表与信封键的唯一真源）
#: ⚠ **默认只当回落** —— ⚠ 真源是既有实现声明的那个指针（⚠ 引它，不复制）
PROTOCOL_REL = 'docs/TASK-PROTOCOL.md'

#: ⚠ **被审的那个键**（⚠ 词表里的分级名 —— ⚠ 判据自己认它）
CLASS_KEY = 'data_class'

#: ⚠ **策略里的两个词**（⚠ 放行 / 拒收 —— ⚠ 从协议那张表里读出来，不是猜的）
STRATEGY_ALLOW = '放行'
STRATEGY_REFUSE = '拒收'

#: ⚠ **协议 §2 那段 JSON 块**（⚠ 信封键的来源）
ENVELOPE_SECTION = '2'

#: ⚠ **协议 §7「实现登记」**（⚠ 执行面实现路径的来源）
IMPL_SECTION = '7'

#: ⚠ **仓内扫描时跳过的目录名**
SKIP_DIRS = ('.git', '.venv', 'node_modules', '__pycache__')


# ────────────────────────────────────────────── ① 协议契约：词表 · 信封键 · 实现登记

#: ⚠ **协议 §4 的分级表行**（⚠ `| \`public\` | 含义 | 策略 |`）
TAXONOMY_ROW_RE = re.compile(r'^\|\s*`([^`]+)`\s*\|')

#: ⚠ **协议 §2 的信封键行**（⚠ `"cmd": "python3",   // 必填：…`）
ENVELOPE_KEY_RE = re.compile(r'^\s*"([^"]+)"\s*:.*?//\s*(.*)$')

#: ⚠ **必填的标记**（⚠ 协议用中文写「必填」/「可选」）
REQUIRED_MARK = '必填'

#: ⚠ **仓外那半在声明里的形状**（⚠ 「仓外那半（a:b · c:d）」）
#: ⚠⚠⚥ **括号前允许夹几个字符**（⚠ `**` 加粗标记）⇒ ⇒ 否则「仓外那半**（…）」认不出来
CROSS_SECTION_RE = re.compile(r'仓外那半[^（(]{0,4}[（(]([^）)]*)[）)]')

#: ⚠ **仓外条目的形状**（⚠ `仓:路径`）
CROSS_TOKEN_RE = re.compile(r'([A-Za-z][A-Za-z0-9\-]*):([A-Za-z0-9_\-./]+)')

#: ⚠ **文件头声明的分级**（⚠ `data_class=public` —— ⚠ 不是 JSON 的 `"data_class": "public"`）
DECLARED_CLASS_RE = re.compile(r'%s\s*=\s*([A-Za-z][A-Za-z0-9\-]*)' % CLASS_KEY)


def section_body(text, number):
    """⚠ **协议里那一小节**（⚠ 引 §5.35 那份切片器 ⇒ ⇒ 不复制）。

    ⚠⚠⚥ **结束锚必须排除起点自己** —— ⚠ 那份切片器的结束锚是**从起点那一行开始搜**的
      ⇒ ⇒ **结束锚若能匹配起点 ⇒ ⇒ 切出来是空的**
      ⇒ ⇒ **读到的「没有分级」是假的**（⚠ 那是假绿）
    """
    body = _pcp.slice_between(
        text, r'^##\s+%s\.' % re.escape(number),
        r'^##\s+(?!%s\.)[0-9]+\.' % re.escape(number))
    return body or ''


def parse_taxonomy(text, number='4'):
    """⚠ **协议 §4 的分级表** —— ⚠ 抽 (class → 策略)。

    ⚠⚠⚥ **放行类 / 拒收类是从策略里的词读出来的** —— ⚠ **不许写死两个清单**
      ⇒ ⇒ **写死 ⇒ ⇒ 协议改了判据不会知道** ⇒ ⇒ **那是假绿**
    """
    body = section_body(text, number)
    classes = {}
    allowed = []
    forbidden = []
    unknown = []
    for line in body.split('\n'):
        if not TAXONOMY_ROW_RE.match(line):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) < 3:
            continue
        name = cells[0].strip('`').strip()
        strategy = cells[2]
        classes[name] = strategy
        if STRATEGY_REFUSE in strategy:
            forbidden.append(name)
        elif STRATEGY_ALLOW in strategy:
            allowed.append(name)
        else:
            unknown.append(name)
    return {'classes': classes, 'allowed': allowed,
            'forbidden': forbidden, 'unknown': unknown,
            'section_found': bool(body)}


def parse_envelope_keys(text, number=ENVELOPE_SECTION):
    """⚠ **协议 §2 的信封键** —— ⚠ 全部键 ＋ 哪些是【必填】。

    ⚠⚠⚥ **锚点从这儿来** —— ⚠ **必填键【减去被审的那个键】**
      ⇒ ⇒ **构造上就不循环**（⚠ 锚点不是 `data_class` ⇒ ⇒ 判据不会自证）
    """
    body = section_body(text, number)
    keys = []
    required = []
    in_block = False
    for line in body.split('\n'):
        if line.strip().startswith('```'):
            in_block = not in_block
            continue
        if not in_block:
            continue
        m = ENVELOPE_KEY_RE.match(line)
        if not m:
            continue
        key = m.group(1)
        comment = m.group(2)
        if key not in keys:
            keys.append(key)
        if REQUIRED_MARK in comment and key not in required:
            required.append(key)
    return {'keys': keys, 'required': required, 'section_found': bool(body)}


def parse_impl_registration(text, number=IMPL_SECTION):
    """⚠ **协议 §7「实现登记」里的执行面实现路径** —— ⚠ 取它的末两级。

    ⚠⚠⚥ **执行面在哪儿由协议说了算** —— ⚠ **不许写死仓内路径**
      ⇒ ⇒ **写死 ⇒ ⇒ 实现搬了家判据还在测旧位置** ⇒ ⇒ **那是假绿**
    """
    body = section_body(text, number)
    pattern = re.compile(r'([\w\-./]+/[\w\-]+\.[A-Za-z]+)')
    for line in body.split('\n'):
        for m in pattern.finditer(line):
            parts = [p for p in Path(m.group(1)).parts if p not in ('/', '\\')]
            if len(parts) >= 2:
                return '/'.join(parts[-2:])
    return None


def parse_cross_repo_surfaces(body):
    """⚠ **仓外那半逐条点名** —— ⚠ 从声明里抽 `仓:路径` 令牌。

    ⚠⚠⚥ **清单不许手写** —— ⚠ **写死 ⇒ ⇒ 声明变了判据不会知道**
      ⇒ ⇒ **判据跟着声明长**（⚠ 这才是「声明面有唯一真源」）
    """
    out = []
    m = CROSS_SECTION_RE.search(body or '')
    if not m:
        return out
    for repo, path in CROSS_TOKEN_RE.findall(m.group(1)):
        if (repo, path) not in out:
            out.append((repo, path))
    return out


def taxonomy_pointer():
    """⚠ **词表指针从既有实现读** —— ⚠ 引它，不复制。

    ⚠ `memory_layer_probe` 的摄入报告里带 `data_class_taxonomy`
      ⇒ ⇒ **判据不写死「哪份文档是词表真源」** ⇒ ⇒ 指针变了判据跟着走
    """
    try:
        report = _mlp.build_ingest_report(None, {}, {}, with_sizes=False)
    except Exception:
        return None
    return report.get('data_class_taxonomy')


# ────────────────────────────────────────────── ② 投递面：信封站点 · 声明 vs 实到

#: ⚠ **仓内要扫的源文件后缀**（⚠ 生产脚本 ＋ shell）
SOURCE_SUFFIXES = ('.py', '.sh')

#: ⚠ **shell 里那段 python 的 heredoc**（⚠ `<< 'PY' … PY`）
HEREDOC_RE = re.compile(r"<<\s*'PY'\s*\n(.*?)\nPY\b", re.S)

#: ⚠ **测试夹具的目录名**（⚠ 夹具里的信封允许故意送【拒收类】去验拒收逻辑）
FIXTURE_DIR = 'tests'


def repo_source_files(root):
    """⚠ **仓内源文件清单**（⚠ 相对路径 · ⚠ 不走 git · ⚠ 未跟踪文件也算进来）。"""
    out = []
    base = Path(root)
    for dirpath, dirnames, filenames in os.walk(str(base)):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if name.endswith(SOURCE_SUFFIXES):
                p = Path(dirpath) / name
                try:
                    rel = str(p.relative_to(base))
                except ValueError:
                    continue
                out.append((rel, p))
    return out


def _dict_keys(node):
    """⚠ **dict 字面量的键**（⚠ 只认字符串常量键）。"""
    keys = []
    for k in node.keys:
        if isinstance(k, ast.Constant) and isinstance(k.value, str):
            keys.append(k.value)
    return keys


def _dict_value(node, key):
    """⚠ **dict 字面量里那个键的值** —— ⚠ 字符串常量给值，其它标成【动态】。"""
    for k, v in zip(node.keys, node.values):
        if isinstance(k, ast.Constant) and k.value == key:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                return v.value, False
            return None, True
    return None, False


def _trees_of(rel, text):
    """⚠ **一个文件里要解析的 python 源码块**（⚠ `.py` 整个文件 · `.sh` 里的 heredoc）。"""
    out = []
    if rel.endswith('.py'):
        out.append((text, 0))
        return out
    for m in HEREDOC_RE.finditer(text):
        out.append((m.group(1), text[:m.start(1)].count('\n') + 1))
    return out


def envelope_sites(root, keys, anchor):
    """⚠ **全仓的信封面站点** —— ⚠ 每个站点一行读数。

    ⚠⚠⚥ **判定条件**（⚠ 两步都不许省）——
      ① **含锚点键**（⚠ 锚点＝协议必填键减去被审键 ⇒ ⇒ 不是 `data_class`）
      ② **含另一个协议信封键**（⚠ 否则「长得像信封」的东西会混进来）
    """
    others = [k for k in keys if k != anchor]
    sites = []
    for rel, path in repo_source_files(root):
        if path.name == SELF_BASENAME:
            continue
        try:
            text = path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        for body, base_line in _trees_of(rel, text):
            try:
                tree = ast.parse(body)
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if not isinstance(node, ast.Dict):
                    continue
                kset = _dict_keys(node)
                if anchor not in kset:
                    continue
                if not [k for k in others if k in kset]:
                    continue
                value, dynamic = _dict_value(node, CLASS_KEY)
                sites.append({
                    'path': rel,
                    'line': getattr(node, 'lineno', 0) + base_line,
                    'has_class': CLASS_KEY in kset,
                    'value': value,
                    'dynamic': dynamic,
                    # ⚠⚠⚥ **静态 = 这一列是【这一处选定】的**（⚠ 承诺在这一处）
                    #   ⇒ ⇒ **动态 = 这一列只是【载体】**（⚠ 承诺在投递那一处）
                    'kind': 'carrier' if dynamic else 'producer',
                    'role': ('fixture' if rel.split(os.sep)[0] == FIXTURE_DIR
                             else 'production'),
                })
    return sites


def _comment_lines(text, is_python):
    """⚠ **注释行**（⚠ `.py` 走 tokenize · `.sh` 走 `#` 行）—— ⚠ 代码行不算声明。"""
    if not is_python:
        return [ln for ln in text.split('\n') if ln.lstrip().startswith('#')]
    out = []
    try:
        with io.StringIO(text) as fh:
            for tok in tokenize.generate_tokens(fh.readline):
                if tok.type == tokenize.COMMENT:
                    out.append(tok.string)
    except (tokenize.TokenError, SyntaxError, ValueError):
        return out
    return out


def declared_class(text, is_python=True):
    """⚠ **文件头声明的那个分级**（⚠ `data_class=public`）。

    ⚠⚠⚥ **只认注释里的声明** —— ⚠ 代码里的 `data_class = data.get(...)`
      是【取值】不是【声明】 ⇒ ⇒ 混在一起 ⇒ ⇒ **声明面就被实测污染了**
    """
    for line in _comment_lines(text, is_python):
        m = DECLARED_CLASS_RE.search(line)
        if m:
            return m.group(1)
    return None


def module_constant(path, name):
    """⚠ **模块级常量**（⚠ AST 取值 —— ⚠ **不执行**那个模块）。"""
    try:
        tree = ast.parse(Path(path).read_text(encoding='utf-8', errors='replace'))
    except (OSError, SyntaxError, ValueError):
        return None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == name:
                    try:
                        return ast.literal_eval(node.value)
                    except (ValueError, SyntaxError, TypeError):
                        return None
    return None


def class_membership_guard(path):
    """⚠ **执行面怎么拿 `data_class` 的**。

    ⚠⚠⚥ **`.get()` 与下标是两件事** ——
      ⇒ ⇒ **`.get()`** ⇒ 缺失 ⇒ `None` ⇒ 不在白名单 ⇒ **拒收**（✔ 红线成立）
      ⇒ ⇒ **下标** ⇒ 缺失 ⇒ `KeyError` ⇒ **500** ⇒ **那不是拒收**（✘ 假绿）
    """
    try:
        tree = ast.parse(Path(path).read_text(encoding='utf-8', errors='replace'))
    except (OSError, SyntaxError, ValueError):
        return None
    from_get = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) \
                and isinstance(node.value.func, ast.Attribute) \
                and node.value.func.attr == 'get' \
                and node.value.args \
                and isinstance(node.value.args[0], ast.Constant) \
                and node.value.args[0].value == CLASS_KEY:
            for target in node.targets:
                if isinstance(target, ast.Name):
                    from_get.add(target.id)
    guarded = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Compare) or not node.ops:
            continue
        names = {c.id for c in node.comparators if isinstance(c, ast.Name)}
        if not names & {ALLOWED_CONST, FORBIDDEN_CONST}:
            continue
        left = node.left
        if isinstance(left, ast.Name):
            guarded.append({'name': left.id, 'from_get': left.id in from_get,
                            'op': type(node.ops[0]).__name__})
    return {'guarded': guarded, 'from_get': sorted(from_get)}


def dicts_with_key(path, key):
    """⚠ **某个文件里带这个键的 dict 字面量数**（⚠ AST 数 · ⚠ 不执行）。"""
    try:
        tree = ast.parse(Path(path).read_text(encoding='utf-8', errors='replace'))
    except (OSError, SyntaxError, ValueError):
        return None
    n = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict) and key in _dict_keys(node):
            n += 1
    return n


# ────────────────────────────────────────────── ③ 执行面 · 索引面 · 机器面 · 跨仓面

#: ⚠ **执行面那两个集合常量**（⚠ 只取名字，不写死值）
ALLOWED_CONST = 'ALLOWED_DATA_CLASSES'
FORBIDDEN_CONST = 'FORBIDDEN_DATA_CLASSES'

#: ⚠ **索引面的探针输入**（⚠ 一组【形状】—— ⚠ **不是规则本身**
#:   ⇒ ⇒ 规则改了判据不会误红（⚠ 只要产出还在词表内））
PROBE_INPUTS = (
    ('', ''), ('x', ''), ('work-x', ''), ('family', ''), ('family-x', ''),
    ('a/b', 'c'), ('x', '@工作文档'), ('x', '@家庭生活'),
)

#: ⚠ **读不到的文件 ⇒ 返回 None**（⚠ **不许折成空串** ⇒ ⇒ 那是假绿）
def read_text(path):
    try:
        return Path(path).read_text(encoding='utf-8', errors='replace')
    except OSError:
        return None


def find_worker_impls(root, impl_rel):
    """⚠ **执行面那份实现**（⚠ 按协议 §7 登记的路径去仓里找）。

    ⚠ **先按登记的末两级找**（⚠ 目录名相同就命中）⇒ ⇒ **找不到再退回 basename**
      ⇒ ⇒ **登记的是部署路径**（⚠ 机器上那份）⇒ ⇒ 仓里目录名可能不同
      ⇒ ⇒ **找到多份 ⇒ ⇒ 都判**（⚠ 不许只挑一份 ⇒ ⇒ 那是挑对自己有利的那份）
    """
    if not impl_rel:
        return []
    base = Path(root)
    hits = sorted(str(p.relative_to(base)) for p in base.glob('**/' + impl_rel)
                  if p.is_file())
    if not hits:
        base_name = impl_rel.rsplit('/', 1)[-1]
        hits = sorted(str(p.relative_to(base)) for p in base.glob('**/' + base_name)
                      if p.is_file())
    return hits


def machine_face(registry=None, claude_json=None, environ=None, timeout=None):
    """⚠ **机器级那一面**（⚠ 个人检索层的摄入根覆盖）—— ⚠ 引 §5.113 那份既有实现。

    ⚠⚠⚥ **⚠ 读不到 ⇒ `unit_exposed` 必须是 `None`** ⇒ ⇒ **不许是 `False`**
      ⇒ ⇒ **「没有暴露」与「不知道有没有暴露」是两句话**
    """
    home = os.path.expanduser('~')
    reg = registry
    try:
        mcp_envs = _mlp.read_claude_mcp_env(claude_json or os.path.join(home, '.claude.json'),
                                            timeout=timeout)
    except Exception:
        mcp_envs = {}
    if not reg:
        reg = (mcp_envs.get('cockpit') or {}).get('L4_DOMAIN_REGISTRY')
    if not reg:
        # ⚠ 回落到那份策展探针声明的注册表路径（⚠ 引它，不复制）
        reg = _ccp.DEFAULT_REGISTRY
    env = environ if environ is not None else os.environ
    try:
        report = _mlp.build_ingest_report(reg, mcp_envs, env,
                                          with_sizes=False, timeout=timeout)
    except Exception as exc:                       # noqa: BLE001 —— 读失败就是读不到
        return {'registry': reg, 'registry_found': False, 'unit_exposed': None,
                'layer_state': 'UNREADABLE', 'error': str(exc),
                # ⚠⚠⚥ **§5.160：读不到 ⇒ 名单是 `None`（不是 `[]`）** ——
                #   ⚠ **`[]` 会被读成「一个域都没被覆盖」** ⇒ ⇒ ⚠ **那是假话**
                'roots': [], 'unit_restricted_domains': None,
                'unit_restricted_domain_count': None,
                'unit_restricted_files': None, 'unit_restricted_bytes': None,
                'home_private_domains': None, 'home_private_domain_count': None}
    exposure = report.get('exposure') or {}
    return {
        'registry': report.get('registry'),
        'registry_found': report.get('registry_found'),
        'roots': [r.get('id') for r in report.get('roots') or []],
        'unit_exposed': report.get('unit_exposed'),
        'layer_state': exposure.get('layer_state'),
        # ⚠⚠⚥ **§5.160：这里不许 `or []`** ——
        #   ⚠ **读不到时探针给的是 `None`** ⇒ ⇒ ⚠ **`or []` 会把它折回空名单**
        #   ⇒ ⇒ ⚠⚠⚥ **于是「不可判」又变回「没有域被覆盖」** ⇒ ⇒ ⚠ **假绿**
        'unit_restricted_domains': exposure.get('unit_restricted_domains'),
        'unit_restricted_domain_count': exposure.get('unit_restricted_domain_count'),
        'unit_restricted_files': exposure.get('unit_restricted_files'),
        'unit_restricted_bytes': exposure.get('unit_restricted_bytes'),
        'home_private_domains': exposure.get('home_private_domains'),
        'home_private_domain_count': exposure.get('home_private_domain_count'),
    }


# ────────────────────────────────────────────── ④ 逐条判据

#: ⚠ **面 → 桶**（⚠ 本仓可判 / 机器级 / 跨仓）
BUCKET_REPO = 'REPO'
BUCKET_MACHINE = 'MACHINE'
BUCKET_CROSS = 'CROSS_REPO'

FACE_BUCKET = {
    '契约面': BUCKET_REPO,
    '投递面': BUCKET_REPO,
    '执行面': BUCKET_REPO,
    '索引面': BUCKET_REPO,
    '检索层': BUCKET_MACHINE,
    '跨仓面': BUCKET_CROSS,
}


def aggregate_state(rows):
    """⚠ **一组检查的聚合态**（⚠ **破了 > 不可判 > 守住**）。

    ⚠⚠⚥ **聚合不许盖住更坏的那一条** —— ⚠ 有一条破了就是破了
      ⇒ ⇒ **不许折成「整体还行」**（⚠ 那是假绿）
    """
    states = [r.get('state') for r in rows or []]
    if not states:
        return UNJUDGEABLE
    if VIOLATED in states:
        return VIOLATED
    if UNJUDGEABLE in states:
        return UNJUDGEABLE
    return INTACT


def _check(cid, face, state, reason, evidence=None, machine_dependent=False):
    """⚠ **一条检查**（⚠ 三态 ＋ 桶 ＋ 证据 ⇒ ⇒ 不许只给一个数）。

    ⚠⚠⚥ **`machine_dependent` 是给跨机对账用的** ——
      ⇒ ⇒ **机器级那一条的读数在两台机上【本来就该不同】**
      ⇒ ⇒ **它不许混进「仓内确定性读数」那个口径里**
      ⇒ ⇒ **否则两机对账会造出【假差异】**
    """
    return {'id': cid, 'face': face, 'bucket': FACE_BUCKET.get(face, BUCKET_REPO),
            'state': state, 'reason': reason, 'evidence': list(evidence or []),
            'machine_dependent': bool(machine_dependent)}


def check_taxonomy(ctx):
    """⚠ **词表**（⚠ 契约面）—— ⚠ 从协议 §4 抽 ⇒ ⇒ 抽不到就是不可判。"""
    taxonomy = ctx['taxonomy']
    if not ctx['protocol_text']:
        return _check('taxonomy', '契约面', UNJUDGEABLE,
                      '⚠ 协议契约读不到 ⇒ ⇒ **不可判 ≠ 没有分级**')
    if not taxonomy['section_found']:
        return _check('taxonomy', '契约面', UNJUDGEABLE,
                      '⚠ 协议的分级表那一节读不到 ⇒ ⇒ 词表立不住')
    if not taxonomy['classes']:
        return _check('taxonomy', '契约面', UNJUDGEABLE,
                      '⚠ 分级表里一行都没抽到 ⇒ ⇒ 词表立不住')
    if taxonomy['unknown']:
        return _check('taxonomy', '契约面', UNJUDGEABLE,
                      '⚠ %d 行的策略里【放行】与【拒收】都没有 ⇒ ⇒ 口径不明 ⇒ ⇒ 不可判'
                      % len(taxonomy['unknown']),
                      list(taxonomy['unknown'])[:8])
    return _check('taxonomy', '契约面', INTACT,
                  '⚠ 词表抽到 %d 个分级（⚠ 放行 %d · 拒收 %d）'
                  % (len(taxonomy['classes']), len(taxonomy['allowed']),
                     len(taxonomy['forbidden'])),
                  ['%s → %s' % (k, v[:24])
                   for k, v in sorted(taxonomy['classes'].items())])


def check_envelope_contract(ctx):
    """⚠ **信封契约**（⚠ 契约面）—— ⚠ 协议还说不说它是必填。"""
    env = ctx['envelope']
    if not ctx['protocol_text']:
        return _check('envelope_contract', '契约面', UNJUDGEABLE,
                      '⚠ 协议契约读不到 ⇒ ⇒ 不可判')
    if not env['section_found']:
        return _check('envelope_contract', '契约面', UNJUDGEABLE,
                      '⚠ 协议的信封那一节读不到 ⇒ ⇒ 契约立不住')
    if CLASS_KEY not in env['required']:
        return _check('envelope_contract', '契约面', VIOLATED,
                      '⚠ 协议不再声明 `%s` 必填 ⇒ ⇒ 承诺被抽掉了' % CLASS_KEY,
                      ['必填键：%s' % (', '.join(env['required']) or '(空)')])
    return _check('envelope_contract', '契约面', INTACT,
                  '⚠ 协议声明 `%s` 必填（⚠ 另 %d 个必填键）'
                  % (CLASS_KEY, max(0, len(env['required']) - 1)),
                  ['必填键：%s' % ', '.join(env['required'])])


def check_envelope_sites(ctx):
    """⚠ **信封面站点**（⚠ 投递面）—— ⚠ 每个站点都得带那一列。"""
    sites = ctx['sites']
    if not ctx['anchor']:
        return _check('envelope_sites', '投递面', UNJUDGEABLE,
                      '⚠ 协议没给出【除被审键之外】的必填键 ⇒ ⇒ 信封锚点立不住')
    if not sites:
        return _check('envelope_sites', '投递面', UNJUDGEABLE,
                      '⚠ 一个信封面站点都没扫到 ⇒ ⇒ 判据立不住（⚠ 不是「没有违规」）')
    missing = [s for s in sites if not s['has_class']]
    if missing:
        return _check('envelope_sites', '投递面', VIOLATED,
                      '⚠ %d/%d 个信封面站点没带 `%s`'
                      % (len(missing), len(sites), CLASS_KEY),
                      ['%s:%d' % (s['path'], s['line']) for s in missing[:8]])
    return _check('envelope_sites', '投递面', INTACT,
                  '⚠ %d 个信封面站点全带 `%s`（⚠ 生产 %d · 夹具 %d）'
                  % (len(sites), CLASS_KEY, ctx['n_production'], ctx['n_fixture']),
                  ['%s:%d → %s' % (s['path'], s['line'], s['value'])
                   for s in sites[:8]])


def check_envelope_values(ctx):
    """⚠ **站点的分级**（⚠ 投递面）—— ⚠ 值必须在词表内。"""
    sites = ctx['sites']
    classes = set(ctx['taxonomy']['classes'])
    if not sites:
        return _check('envelope_values', '投递面', UNJUDGEABLE,
                      '⚠ 没有信封面站点 ⇒ ⇒ 不可判')
    bad = [s for s in sites if (not s['dynamic']) and s['value'] not in classes]
    dynamic = [s for s in sites if s['dynamic']]
    if bad:
        return _check('envelope_values', '投递面', VIOLATED,
                      '⚠ %d 个站点的分级不在词表里' % len(bad),
                      ['%s:%d → %s' % (s['path'], s['line'], s['value'])
                       for s in bad[:8]])
    if dynamic:
        unguarded = []
        guarded = []
        for s in dynamic:
            guard = class_membership_guard(ctx['root'] / s['path'])
            if guard and guard['guarded']:
                guarded.append('%s:%d（⚠ 那份文件里有归属判断）'
                              % (s['path'], s['line']))
            else:
                unguarded.append('%s:%d' % (s['path'], s['line']))
        if unguarded:
            return _check('envelope_values', '投递面', UNJUDGEABLE,
                          '⚠ %d 个站点的分级是【动态取值】且那份文件里没有归属判断'
                          '⇒ ⇒ 判不了' % len(unguarded), unguarded[:8])
        return _check('envelope_values', '投递面', INTACT,
                      '⚠ %d 个静态站点的分级在词表内；⚠ %d 个动态站点由上游守卫兜住'
                      % (len(sites) - len(dynamic), len(guarded)), guarded[:8])
    return _check('envelope_values', '投递面', INTACT,
                  '⚠ %d 个站点的分级全在词表内' % len(sites))


def check_production_class(ctx):
    """⚠ **生产面发的分级**（⚠ 投递面）—— ⚠ 生产面不许发【拒收类】。"""
    sites = [s for s in ctx['sites']
             if s['role'] == 'production' and not s['dynamic']]
    forbidden = set(ctx['taxonomy']['forbidden'])
    if not sites:
        return _check('production_class', '投递面', UNJUDGEABLE,
                      '⚠ 没有生产面的信封面站点 ⇒ ⇒ 不可判')
    bad = [s for s in sites if (not s['dynamic']) and s['value'] in forbidden]
    if bad:
        return _check('production_class', '投递面', VIOLATED,
                      '⚠ %d 个生产站点发的是【拒收类】' % len(bad),
                      ['%s:%d → %s' % (s['path'], s['line'], s['value'])
                       for s in bad[:8]])
    return _check('production_class', '投递面', INTACT,
                  '⚠ %d 个生产站点发的分级都在【放行类】里' % len(sites))


def check_declared_vs_actual(ctx):
    """⚠ **声明 vs 实到**（⚠ 投递面）—— ⚠ 文件头声明的分级 vs 代码里实发的分级。

    ⚠⚠⚥ **两个数分开报** ——
      ⇒ ⇒ **对得上** ⇒ ⇒ 承诺与实到一致
      ⇒ ⇒ **对不上** ⇒ ⇒ **破了**
      ⇒ ⇒ **压根没声明** ⇒ ⇒ **承诺 vs 实到在那个文件上没法核** ⇒ ⇒ **不可判**
        （⚠ **不许折成「对得上」** ⇒ ⇒ 那是假绿）
    """
    sites = [s for s in ctx['sites'] if not s['dynamic']]
    declared = ctx['declared']
    if not sites:
        return _check('declared_vs_actual', '投递面', UNJUDGEABLE,
                      '⚠ 没有【选定了分级】的信封面站点 ⇒ ⇒ 不可判')
    compared = []
    mismatched = []
    for rel in sorted(declared):
        actual = sorted({s['value'] for s in sites
                         if s['path'] == rel and not s['dynamic']})
        if not actual:
            continue
        compared.append((rel, declared[rel], actual))
        if actual != [declared[rel]]:
            mismatched.append((rel, declared[rel], actual))
    undeclared = sorted({s['path'] for s in sites
                         if s['path'] not in declared and s['role'] == 'production'})
    if mismatched:
        return _check('declared_vs_actual', '投递面', VIOLATED,
                      '⚠ %d 个文件【声明的分级】与【实发的分级】不一致'
                      % len(mismatched),
                      ['%s：声明 %s · 实到 %s' % (rel, dec, '/'.join(act))
                       for rel, dec, act in mismatched[:8]])
    if undeclared:
        return _check('declared_vs_actual', '投递面', UNJUDGEABLE,
                      '⚠ %d 个生产文件有信封但没声明分级 ⇒ ⇒ 承诺 vs 实到在那儿核不了'
                      % len(undeclared), undeclared[:8])
    if not compared:
        return _check('declared_vs_actual', '投递面', UNJUDGEABLE,
                      '⚠ 没有任何文件同时有【声明】与【信封】⇒ ⇒ 无从对账')
    return _check('declared_vs_actual', '投递面', INTACT,
                  '⚠ %d 个文件的声明分级与实发分级一致' % len(compared),
                  ['%s：声明 %s · 实到 %s' % (rel, dec, '/'.join(act))
                   for rel, dec, act in compared[:8]])


def _worker_paths(ctx):
    """⚠ **执行面那份实现**（⚠ 按协议 §7 登记的路径去仓里找 ⇒ ⇒ 不写死路径）。

    ⚠⚠⚥ **登记的是【部署路径】**（⚠ 机器上那份）⇒ ⇒ **仓里的目录名可能不同**
      ⇒ ⇒ **末两级找不到 ⇒ ⇒ 退回 basename**（⚠ 但仍由协议说了算，不是写死的）
    """
    rel = ctx['impl_rel']
    if not rel:
        return [], '⚠ 协议 §7 的「实现登记」里读不出执行面实现路径 ⇒ ⇒ 立不住'
    hits = find_worker_impls(ctx['root'], rel)
    if not hits:
        return [], '⚠ 按协议 §7 登记的路径在仓里找不到执行面实现 ⇒ ⇒ 不可判'
    return hits, ''


def check_worker_forbid(ctx):
    """⚠ **执行面拒收哪些**（⚠ 执行面）—— ⚠ 拒收集合要盖住词表里的拒收类。"""
    rels, why = _worker_paths(ctx)
    if not rels:
        return _check('worker_forbid', '执行面', UNJUDGEABLE, why)
    need = set(ctx['taxonomy']['forbidden'])
    if not need:
        return _check('worker_forbid', '执行面', UNJUDGEABLE,
                      '⚠ 词表里没有【拒收类】⇒ ⇒ 无从对账')
    bad = []
    for rel in rels:
        value = module_constant(ctx['root'] / rel, FORBIDDEN_CONST)
        if value is None:
            return _check('worker_forbid', '执行面', UNJUDGEABLE,
                          '⚠ 执行面 `%s` 里读不到 `%s` ⇒ ⇒ 不可判'
                          % (rel, FORBIDDEN_CONST))
        missing = sorted(need - set(value))
        if missing:
            bad.append('%s 缺 %s' % (rel, '、'.join(missing)))
    if bad:
        return _check('worker_forbid', '执行面', VIOLATED,
                      '⚠ 词表要求拒收 %s，%d 份执行面没盖住'
                      % (', '.join(sorted(need)), len(bad)), bad[:8])
    return _check('worker_forbid', '执行面', INTACT,
                  '⚠ %d 份执行面拒收集合都盖住了词表的拒收类（⚠ %s）'
                  % (len(rels), ', '.join(sorted(need))), rels[:8])


def check_worker_partition(ctx):
    """⚠ **执行面的分级集合**（⚠ 执行面）—— ⚠ 要与词表逐字对上。"""
    rels, why = _worker_paths(ctx)
    if not rels:
        return _check('worker_partition', '执行面', UNJUDGEABLE, why)
    need = set(ctx['taxonomy']['classes'])
    bad = []
    for rel in rels:
        allowed = module_constant(ctx['root'] / rel, ALLOWED_CONST)
        forbidden = module_constant(ctx['root'] / rel, FORBIDDEN_CONST)
        if allowed is None or forbidden is None:
            return _check('worker_partition', '执行面', UNJUDGEABLE,
                          '⚠ 执行面 `%s` 那两个集合读不到 ⇒ ⇒ 不可判' % rel)
        have = set(allowed) | set(forbidden)
        if have != need:
            bad.append('%s：多 %s · 缺 %s'
                       % (rel, '、'.join(sorted(have - need)) or '(无)',
                          '、'.join(sorted(need - have)) or '(无)'))
    if bad:
        return _check('worker_partition', '执行面', VIOLATED,
                      '⚠ %d 份执行面的分级集合与词表对不上' % len(bad), bad[:8])
    return _check('worker_partition', '执行面', INTACT,
                  '⚠ %d 份执行面的分级集合与词表逐字一致（⚠ %d 个）'
                  % (len(rels), len(need)), rels[:8])


def check_worker_missing(ctx):
    """⚠ **缺失分级会怎样**（⚠ 执行面）—— ⚠ `.get()` ⇒ 拒收；下标 ⇒ 500（⚠ 那不是拒收）。"""
    rels, why = _worker_paths(ctx)
    if not rels:
        return _check('worker_missing', '执行面', UNJUDGEABLE, why)
    bad = []
    good = []
    for rel in rels:
        guard = class_membership_guard(ctx['root'] / rel)
        if guard is None:
            return _check('worker_missing', '执行面', UNJUDGEABLE,
                          '⚠ 执行面 `%s` 源码读不到 ⇒ ⇒ 不可判' % rel)
        if not guard['guarded']:
            return _check('worker_missing', '执行面', UNJUDGEABLE,
                          '⚠ 执行面 `%s` 里找不到针对分级集合的归属判断 ⇒ ⇒ 不可判'
                          % rel)
        hit = [g for g in guard['guarded'] if g['from_get']]
        if not hit:
            bad.append('%s：%s' % (rel, '、'.join('%s ← %s' % (g['name'], g['op'])
                                                  for g in guard['guarded'][:3])))
        else:
            good.append('%s：%s' % (rel, '、'.join('%s ← %s' % (g['name'], g['op'])
                                                  for g in hit[:3])))
    if bad:
        return _check('worker_missing', '执行面', VIOLATED,
                      '⚠ 执行面用的是【下标】取值 ⇒ ⇒ 缺失 `%s` 会变 500 ⇒ ⇒ 那不是拒收'
                      % CLASS_KEY, bad[:8])
    return _check('worker_missing', '执行面', INTACT,
                  '⚠ 缺失 `%s` 走 `.get()` ⇒ ⇒ 落成 None ⇒ ⇒ 拒收' % CLASS_KEY,
                  good[:8])


def check_index_taxonomy(ctx):
    """⚠ **索引面产出的分级**（⚠ 索引面）—— ⚠ 引那份唯一实现，不复制规则。"""
    classes = set(ctx['taxonomy']['classes'])
    if not classes:
        return _check('index_taxonomy', '索引面', UNJUDGEABLE,
                      '⚠ 词表立不住 ⇒ ⇒ 不可判')
    fn = getattr(_mlp, 'classify_domain', None)
    if fn is None:
        return _check('index_taxonomy', '索引面', UNJUDGEABLE,
                      '⚠ 域→分级那个实现找不到 ⇒ ⇒ 不可判')
    produced = set()
    for domain_id, path in PROBE_INPUTS:
        try:
            produced.add(fn(domain_id, path))
        except Exception:                            # noqa: BLE001 —— 跑不动就是判不了
            return _check('index_taxonomy', '索引面', UNJUDGEABLE,
                          '⚠ 域→分级的实现跑不动 ⇒ ⇒ 不可判')
    bad = sorted(v for v in produced if v not in classes)
    if bad:
        return _check('index_taxonomy', '索引面', VIOLATED,
                      '⚠ 索引面产出了词表外的分级：%s' % ', '.join(bad),
                      ['产出：%s' % ', '.join(sorted(produced))])
    return _check('index_taxonomy', '索引面', INTACT,
                  '⚠ 索引面在 %d 个探针形状上产出的分级全在词表内（⚠ %s）'
                  % (len(PROBE_INPUTS), ', '.join(sorted(produced))))


def check_curation_default(ctx):
    """⚠ **策展面的默认纳入集**（⚠ 索引面）—— ⚠ 默认纳入不许含【拒收类】。"""
    include = getattr(_ccp, 'DEFAULT_INCLUDE', None)
    if include is None:
        return _check('curation_default', '索引面', UNJUDGEABLE,
                      '⚠ 策展面的默认纳入集读不到 ⇒ ⇒ 不可判')
    forbidden = set(ctx['taxonomy']['forbidden'])
    if not forbidden:
        # ⚠⚠⚥ **词表立不住 ⇒ ⇒ 空集 ⇒ ⇒ 「交集为空」⇒ ⇒ 假绿**
        return _check('curation_default', '索引面', UNJUDGEABLE,
                      '⚠ 词表里读不出【拒收类】⇒ ⇒ 无从对账（⚠ 空集交出来不算「没破」）')
    bad = sorted(set(include) & forbidden)
    if bad:
        return _check('curation_default', '索引面', VIOLATED,
                      '⚠ 默认纳入集里含着【拒收类】：%s' % ', '.join(bad),
                      ['DEFAULT_INCLUDE = %s' % ', '.join(include)])
    return _check('curation_default', '索引面', INTACT,
                  '⚠ 默认纳入集 %s 不含任何拒收类' % ', '.join(include),
                  ['DEFAULT_INCLUDE = %s' % ', '.join(include)])


def check_curation_rows(ctx):
    """⚠ **策展面给记录写不写分级**（⚠ 索引面）—— ⚠ 索引的每一行都得带。"""
    path = getattr(_ccp, '__file__', None)
    if not path:
        return _check('curation_rows', '索引面', UNJUDGEABLE,
                      '⚠ 策展面那份实现找不到 ⇒ ⇒ 不可判')
    n = dicts_with_key(path, CLASS_KEY)
    if n is None:
        return _check('curation_rows', '索引面', UNJUDGEABLE,
                      '⚠ 策展面源码读不到 ⇒ ⇒ 不可判')
    if n < 1:
        return _check('curation_rows', '索引面', VIOLATED,
                      '⚠ 策展面没有一处给记录写 `%s`' % CLASS_KEY)
    return _check('curation_rows', '索引面', INTACT,
                  '⚠ 策展面有 %d 处给记录写 `%s`' % (n, CLASS_KEY))


def check_unit_exposure(ctx):
    """⚠ **单位域有没有落在个人检索层里**（⚠ 检索层 · 机器级）。

    ⚠⚠⚥ **§5.160：判据是【域数】**（⚠ `unit_restricted_domain_count`）——
    ⚠ **读不到时它是 `None`** ⇒ ⇒ ⚠ **不可判**（⚠ **不许折成「0 个 ⇒ 没暴露」**）
    ⚠ ⇒ ⇒ ⚠ **名单是 `None` 时也是不可判**（⚠ 不许折成空名单）
    """
    mf = ctx['machine']
    if mf.get('error'):
        return _check('unit_exposure', '检索层', UNJUDGEABLE,
                      '⚠ 机器级那一面读失败 ⇒ ⇒ 不可判', ['%s' % mf.get('error')],
                      machine_dependent=True)
    n = mf.get('unit_restricted_domain_count')
    doms = mf.get('unit_restricted_domains')
    if n is None or doms is None:
        return _check('unit_exposure', '检索层', UNJUDGEABLE,
                      '⚠ 域注册表读不到 ⇒ ⇒ **不知道有没有暴露**（⚠ 不是「没有暴露」）',
                      ['注册表：%s' % mf.get('registry'),
                       '摄入根：%s' % ', '.join(mf.get('roots') or [])],
                      machine_dependent=True)
    if n:
        return _check('unit_exposure', '检索层', VIOLATED,
                      '⚠ %d 个单位域落在个人检索层的覆盖里' % n,
                      ['单位域：%s' % ', '.join(doms)],
                      machine_dependent=True)
    return _check('unit_exposure', '检索层', INTACT,
                  '⚠ 域注册表读得到 ⇒ ⇒ 没有单位域落在个人检索层覆盖里',
                  ['摄入根：%s' % ', '.join(mf.get('roots') or [])],
                  machine_dependent=True)


def check_home_private_exposure(ctx):
    """⚠ **家庭域有没有落在个人检索层里**（⚠ 检索层 · 机器级）。

    ⚠⚠⚥ **§5.160：这一条之前不存在** ——
    ⚠ **方案自己的承诺是「单位域/家庭域不进个人检索层」**
    ⚠ ⇒ ⇒ ⚠ **但机器上只有单位域那一条判据** ⇒ ⇒ ⚠ **家庭域那一半【无人守】**
    ⚠ ⇒ ⇒ ⚠ **而实测 mini 上 `family` 就在覆盖里** ⇒ ⇒ ⚠ **破约的那一半是【静默】的**

    ⚠⚠⚥ **判据是【域数】**（⚠ `home_private_domain_count`）——
    ⚠ **读不到时它是 `None`** ⇒ ⇒ ⚠ **不可判**（⚠ **不许折成「0 个 ⇒ 没暴露」**）
    """
    mf = ctx['machine']
    if mf.get('error'):
        return _check('home_private_exposure', '检索层', UNJUDGEABLE,
                      '⚠ 机器级那一面读失败 ⇒ ⇒ 不可判', ['%s' % mf.get('error')],
                      machine_dependent=True)
    n = mf.get('home_private_domain_count')
    doms = mf.get('home_private_domains')
    if n is None or doms is None:
        return _check('home_private_exposure', '检索层', UNJUDGEABLE,
                      '⚠ 域注册表读不到 ⇒ ⇒ **不知道有没有暴露**（⚠ 不是「没有暴露」）',
                      ['注册表：%s' % mf.get('registry'),
                       '摄入根：%s' % ', '.join(mf.get('roots') or [])],
                      machine_dependent=True)
    if n:
        return _check('home_private_exposure', '检索层', VIOLATED,
                      '⚠ %d 个家庭域落在个人检索层的覆盖里' % n,
                      ['家庭域：%s' % ', '.join(doms)],
                      machine_dependent=True)
    return _check('home_private_exposure', '检索层', INTACT,
                  '⚠ 域注册表读得到 ⇒ ⇒ 没有家庭域落在个人检索层覆盖里',
                  ['摄入根：%s' % ', '.join(mf.get('roots') or [])],
                  machine_dependent=True)


# ────────────────────────────────────────────── ⑤ 装配：四个面

def _target_invariant(invariants):
    """⚠ **§3.1 里那条带分级的**（⚠ 认不出 / 认成多条 ⇒ ⇒ 不可判）。"""
    hits = [inv for inv in (invariants or [])
            if CLASS_KEY in ((inv.get('title') or '') + '\n'
                             + (inv.get('body') or ''))]
    return hits[0] if len(hits) == 1 else None


def audit(root=None, plan_text=None, invariants=None, protocol_text=None,
          registry=None, claude_json=None, environ=None, timeout=None,
          now=None, machine=True):
    """⚠ **四个面**（⚠ 声明 / 可判 / 判定 / 跨仓）—— ⚠ 不许折成一个数。"""
    base = Path(root or ROOT)
    out = {'provenance': provenance(now), 'readable': True, 'detail': ''}

    # ── 声明面 ──
    pointer = taxonomy_pointer()
    doc_rel, section = PROTOCOL_REL, '4'
    if pointer:
        m = re.match(r'^\s*(\S+)\s*§\s*([0-9.]+)', pointer)
        if m:
            doc_rel, section = m.group(1), m.group(2)
    if protocol_text is None:
        protocol_text = read_text(base / doc_rel)
    taxonomy = (parse_taxonomy(protocol_text, section) if protocol_text
                else {'classes': {}, 'allowed': [], 'forbidden': [],
                      'unknown': [], 'section_found': False})
    envelope = (parse_envelope_keys(protocol_text) if protocol_text
                else {'keys': [], 'required': [], 'section_found': False})
    impl_rel = parse_impl_registration(protocol_text) if protocol_text else None

    required = [k for k in envelope['required'] if k != CLASS_KEY]
    anchor = required[0] if required else None
    sites = envelope_sites(base, envelope['keys'], anchor) if anchor else []

    declared = {}
    for rel in sorted({s['path'] for s in sites if not s['dynamic']}):
        text = read_text(base / rel)
        if text is None:
            continue
        val = declared_class(text, is_python=rel.endswith('.py'))
        if val:
            declared[rel] = val

    ctx = {
        'root': base, 'protocol_text': protocol_text or '',
        'taxonomy': taxonomy, 'envelope': envelope, 'impl_rel': impl_rel,
        'anchor': anchor, 'sites': sites, 'declared': declared,
        'n_production': len([s for s in sites if s['role'] == 'production']),
        'n_fixture': len([s for s in sites if s['role'] == 'fixture']),
        'machine': (machine_face(registry=registry, claude_json=claude_json,
                                  environ=environ, timeout=timeout)
                    if machine else
                    {'registry': None, 'registry_found': False, 'roots': [],
                     'unit_exposed': None, 'layer_state': 'SKIPPED',
                     # ⚠⚠⚥ **§5.160：跳过 ⇒ 也是「不可判」⇒ ⇒ 名单是 `None`（不是 `[]`）**
                     'unit_restricted_domains': None,
                     'unit_restricted_domain_count': None,
                     'unit_restricted_files': None,
                     'unit_restricted_bytes': None,
                     'home_private_domains': None,
                     'home_private_domain_count': None,
                     'error': None}),
    }

    rows = []
    for fn in (check_taxonomy, check_envelope_contract, check_envelope_sites,
               check_envelope_values, check_production_class,
               check_declared_vs_actual, check_worker_forbid,
               check_worker_partition, check_worker_missing,
               check_index_taxonomy, check_curation_default,
               check_curation_rows, check_unit_exposure,
               check_home_private_exposure):
        rows.append(fn(ctx))

    # ── 跨仓面 ──
    if invariants is None:
        invariants = _ia.parse_invariants(plan_text or '')
    target = _target_invariant(invariants)
    cross = []
    if target is None:
        cross.append({'surface': '(§3.1 那条没认出来)', 'repo': '', 'path': '',
                      'state': UNJUDGEABLE, 'in_this_repo': False,
                      'reason': '⚠ §3.1 里认不出带 `%s` 的那条不变量 ⇒ ⇒ '
                                '仓外那半没法点名' % CLASS_KEY})
    else:
        surfaces = parse_cross_repo_surfaces(target['body'])
        if not surfaces:
            # ⚠⚠⚥ **声明里没点名仓外那半** ⇒ ⇒ **不许报「0 条 ⇒ ⇒ 没问题」**
            cross.append({'surface': '(声明没写仓外那半)', 'repo': '', 'path': '',
                          'state': UNJUDGEABLE, 'in_this_repo': False,
                          'reason': '⚠ §3.1 那条的正文里没有「仓外那半（…）」'
                                    '⇒ ⇒ 仓外那半没法点名 ⇒ ⇒ 不可判'})
        for repo, path in surfaces:
            present = (base / path).exists()
            reason = ('⚠ 声明说它在 `%s` 仓 ⇒ ⇒ 但本仓也有这个文件 ⇒ ⇒ '
                      '判据失配（声明面与实物不符）' % repo) if present else (
                '⚠ 真相在 `%s` 仓的 `%s` ⇒ ⇒ **本仓判不了**' % (repo, path))
            cross.append({'surface': '%s:%s' % (repo, path), 'repo': repo,
                          'path': path, 'state': UNJUDGEABLE,
                          'in_this_repo': present, 'reason': reason})
    for c in cross:
        rows.append(_check(c['surface'], '跨仓面', c['state'], c['reason'],
                           ['本仓有同名文件' if c['in_this_repo']
                            else '本仓没有这个文件 ⇒ ⇒ 不可判 ≠ 没破']))

    buckets = {}
    for r in rows:
        buckets[r['bucket']] = buckets.get(r['bucket'], 0) + 1
    intact = [r for r in rows if r['state'] == INTACT]
    violated = [r for r in rows if r['state'] == VIOLATED]
    unjudge = [r for r in rows if r['state'] == UNJUDGEABLE]

    out['declaration'] = {
        'taxonomy_pointer': pointer,
        'taxonomy_source': {'doc': doc_rel, 'section': section,
                            'pointer_read': bool(pointer)},
        'taxonomy': taxonomy['classes'],
        'allowed': taxonomy['allowed'],
        'forbidden': taxonomy['forbidden'],
        'unknown_strategies': taxonomy['unknown'],
        'envelope_keys': envelope['keys'],
        'envelope_required': envelope['required'],
        'envelope_anchor': anchor,
        'envelope_sites_total': len(sites),
        'envelope_sites_production': ctx['n_production'],
        'envelope_sites_fixture': ctx['n_fixture'],
        'envelope_sites': sites,
        'declared_classes': declared,
        'impl_registration': impl_rel,
    }
    out['judgable'] = {
        'buckets': buckets,
        'repo_judgeable': buckets.get(BUCKET_REPO, 0),
        'note': '⚠ **可判面** ＝「谁有能力判」；⚠ **本仓判不了的那些不许算进「没破」**',
    }
    stable = [r for r in rows if not r.get('machine_dependent')]
    stable_intact = [r for r in stable if r['state'] == INTACT]
    stable_violated = [r for r in stable if r['state'] == VIOLATED]
    stable_unjudge = [r for r in stable if r['state'] == UNJUDGEABLE]
    out['verdicts'] = {
        'state': aggregate_state(rows),
        'intact': len(intact), 'violated': len(violated),
        'unjudgeable': len(unjudge),
        'intact_rows': [r['id'] for r in intact],
        'violated_rows': [r['id'] for r in violated],
        'unjudgeable_rows': [r['id'] for r in unjudge],
        'rows': rows,
        'repo_only': {
            'state': aggregate_state(stable),
            'intact': len(stable_intact), 'violated': len(stable_violated),
            'unjudgeable': len(stable_unjudge),
            'intact_rows': [r['id'] for r in stable_intact],
            'violated_rows': [r['id'] for r in stable_violated],
            'unjudgeable_rows': [r['id'] for r in stable_unjudge],
            'note': '⚠ **仓内确定性那一份**（⚠ 机器级那一条被剔掉 ⇒ ⇒ '
                    '两台机上这几个数必须逐字相同 ⇒ ⇒ 否则是判据漂了）',
        },
        'note': '⚠ **判定面** ＝ 逐检查 `INTACT` / `VIOLATED` / `UNJUDGEABLE`；'
                '⚠ **不可判 ≠ 零 ≠ 没破**',
    }
    out['cross_repo'] = {'count': len(cross), 'rows': cross}
    out['machine'] = ctx['machine']
    return out


def render(out):
    """⚠ **人读的那一份**（⚠ 四个面分开打印 ⇒ ⇒ 不许只给一个总结数）。"""
    lines = []
    prov = out.get('provenance') or {}
    lines.append('§3.1 第 6 条「知识摄入与索引必须带 %s」体检（只读 · §5.142）'
                 % CLASS_KEY)
    lines.append('  读数时刻 %s · 机器 %s'
                 % (prov.get('measured_from'), prov.get('machine_node')))
    decl = out.get('declaration') or {}
    src = decl.get('taxonomy_source') or {}
    lines.append('  【声明面】词表 %s §%s（⚠ 指针 %s）· %d 个分级（⚠ 放行 %d · 拒收 %d）'
                 % (src.get('doc'), src.get('section'),
                    '读到' if src.get('pointer_read') else '未读到',
                    len(decl.get('taxonomy') or {}),
                    len(decl.get('allowed') or []),
                    len(decl.get('forbidden') or [])))
    lines.append('  【声明面】信封必填键 %s · 锚点 %s · 站点 %d（⚠ 生产 %d · 夹具 %d）'
                 % (', '.join(decl.get('envelope_required') or []),
                    decl.get('envelope_anchor'),
                    decl.get('envelope_sites_total', 0),
                    decl.get('envelope_sites_production', 0),
                    decl.get('envelope_sites_fixture', 0)))
    if decl.get('declared_classes'):
        lines.append('  【声明面】声明了分级的文件：%s'
                     % ' · '.join('%s → %s' % (k, v)
                                 for k, v in sorted(decl['declared_classes'].items())))
    verdict = out.get('verdicts') or {}
    buckets = (out.get('judgable') or {}).get('buckets') or {}
    lines.append('  【可判面】桶：%s'
                 % ' · '.join('%s %d' % (k, v) for k, v in sorted(buckets.items())))
    lines.append('  【判定面】守住 %d · 破了 %d · 不可判 %d'
                 % (verdict.get('intact', 0), verdict.get('violated', 0),
                    verdict.get('unjudgeable', 0)))
    for row in verdict.get('rows') or []:
        lines.append('    %-13s %-22s %s'
                     % (row['state'], row['id'], row['reason']))
        for item in row.get('evidence') or []:
            lines.append('        · %s' % item)
    cross = out.get('cross_repo') or {}
    lines.append('  【跨仓面】%d 条仓外那半（⚠ **不可判 ≠ 没破**）' % cross.get('count', 0))
    for row in cross.get('rows') or []:
        lines.append('    %-22s %s' % (row.get('surface'), row.get('reason')))
    machine = out.get('machine') or {}
    lines.append('  【机器面】域注册表 %s · 摄入根 %s · 单位域暴露 %s'
                 % (machine.get('registry'),
                    ', '.join(machine.get('roots') or []) or '(无)',
                    machine.get('unit_exposed')))
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='§3.1 第 6 条的数据分级体检（只读 · §5.142）')
    parser.add_argument('--json', action='store_true', help='机读输出')
    parser.add_argument('--root', default=None, help='仓根（默认本仓）')
    parser.add_argument('--plan', default=None, help='方案文档路径（默认本仓那份）')
    parser.add_argument('--protocol', default=None,
                        help='协议契约文本路径（默认按既有实现声明的指针解析）')
    parser.add_argument('--registry', default=None,
                        help='域注册表路径（机器级那一面 · 可注入）')
    parser.add_argument('--claude-json', default=None,
                        help='MCP 配置路径（机器级那一面 · 可注入）')
    parser.add_argument('--read-timeout', type=int, default=None,
                        help='外部读超时秒数（机器级那一面）')
    parser.add_argument('--now', default=None, help='测量时刻（注入用）')
    parser.add_argument('--no-machine', action='store_true',
                        help='跳过机器级那一面（⇒ ⇒ 那一条报不可判）')
    args = parser.parse_args(argv)

    base = Path(args.root) if args.root else ROOT
    plan_text = (read_text(Path(args.plan)) if args.plan
                 else read_text(base / _pcp.PLAN_DOC))
    protocol_text = None
    if args.protocol:
        protocol_text = read_text(Path(args.protocol))
        if protocol_text is None:
            protocol_text = ''
    out = audit(root=base, plan_text=plan_text, protocol_text=protocol_text,
                registry=args.registry, claude_json=args.claude_json,
                timeout=args.read_timeout, now=args.now,
                machine=not args.no_machine)
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
