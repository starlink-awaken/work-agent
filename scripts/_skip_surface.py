"""**skip 面扫描** —— 合同测试在闸上【真的跑过吗】？（唯一真源 · §5.151）

⚠⚠⚥⚠▣ **主题**：⚠ **CI 的真闸是合同测试** ⇒ ⇒ 而【合同测试在 CI 上到底跑了多少条断言】
⚠ **从来没被查过** ⇒ ⇒ ⇒ **「CI 全绿」是一个【分母不明】的绿**

⚠⚠⚥⚠▣ **§5.136 问的是【脚本步骤有没有判红面】** ⇒ ⇒ **本模块问的是【合同测试的断言跑到过没有】**
⇒ ⇒ **两者是不同的问题 ⇒ ⇒ 不许折**

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加判红面**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ CI 上的真闸是合同测试
"""
from __future__ import annotations

import ast
import io
import os
import re
from pathlib import Path

__all__ = [
    'scan_faces',
    'ci_env_vars',
    'classify_faces',
    'runner_python_requirement',
]


def _rel(root, path):
    return os.path.relpath(str(path), str(root)).replace(os.sep, '/')


def _skip_decorators(node, consts=None):
    """⚠ **一个 scope 上的【全部】skip 装饰器** ⇒ ⇒ 归成【一个面】。

    ⚠ **为什么归成一个面**：⚠ 一个类上的两个装饰器（⚠ 版本 ＋ 环境变量）
    ⇒ ⇒ **合起来才是完整的准入条件** ⇒ ⇒ 分开算会把「这个面在 CI 上不可达」算漏。

    ⚠ **两种写法都要认**（⚠ 少认一种 ⇒ ⇒ 枚举就不全 ⇒ ⇒ 登记表会跟着少一条）：
    ① **直接写** `@unittest.skipUnless(cond, reason)`
    ② **先取别名再写** `@requires_yaml`（⚠ `requires_yaml = unittest.skipUnless(cond, reason)`）
    """
    found = []
    for dec in node.decorator_list:
        expr = dec
        if isinstance(expr, ast.Name) and consts:
            expr = _resolve(expr, consts)
        if not isinstance(expr, ast.Call):
            continue
        func = expr.func
        if isinstance(func, ast.Attribute) and func.attr in ('skipUnless', 'skipIf'):
            kind = func.attr
        elif isinstance(func, ast.Name) and func.id in ('skipUnless', 'skipIf'):
            kind = func.id
        else:
            continue
        if len(expr.args) != 2:
            continue
        reason = expr.args[1]
        reason_text = reason.value if (isinstance(reason, ast.Constant)
                                       and isinstance(reason.value, str)) else ''
        found.append((kind, expr.args[0], reason_text))
    return found


def _module_constants(tree):
    """⚠ **模块级常量**（⚠ `PYTHON_311 = ...` / `HAS_FIFO = ...`）⇒ ⇒ 判据要跟着它走。"""
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name):
            out[node.targets[0].id] = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) \
                and node.value is not None:
            out[node.target.id] = node.value
    return out


def _resolve(expr, consts, depth=3):
    """⚠ **名字 ⇒ 它指向的表达式**（⚠ 最多追 3 层 ⇒ ⇒ 防止自引用打转）。"""
    if depth <= 0:
        return expr
    if isinstance(expr, ast.Name) and expr.id in consts:
        return _resolve(consts[expr.id], consts, depth - 1)
    return expr


def _resolved_nodes(expr, consts=None):
    """⚠ **把表达式里的名字【替换成它指向的东西】再遍历**（⚠ 别名一层层套着也要看见）。

    ⚠ **为什么必须这样**：⚠ 条件常写成 `@unittest.skipUnless(PYTHON_EXACT and NATIVE_WORKSPACE, ...)`
    ⇒ ⇒ **环境变量藏在 `NATIVE_WORKSPACE` 那个名字后面** ⇒ ⇒ 不解析就看不见 ⇒ ⇒ 会漏报。
    """
    consts = consts or {}
    seen = set()
    stack = [expr]
    while stack:
        node = stack.pop()
        if isinstance(node, ast.Name):
            if node.id in consts and node.id not in seen:
                seen.add(node.id)
                stack.append(consts[node.id])
            continue
        yield node
        for child in ast.iter_child_nodes(node):
            stack.append(child)


def _env_vars(expr, consts=None):
    """⚠ **这个条件【必须】哪些环境变量** ⇒ ⇒ 「`os.environ.get('X')`（⚠ 无默认值 ⇒ 必须有）」。

    ⚠ **口径**：⚠ `os.environ.get('X', 默认)`（⚠ 两个参数）⇒ ⇒ **不要求 CI 设它** ⇒ ⇒ 不许算进来。
    """
    found = set()
    for node in _resolved_nodes(expr, consts):
        if isinstance(node, ast.Call):
            func = node.func
            if (isinstance(func, ast.Attribute) and func.attr == 'get'
                    and isinstance(func.value, ast.Attribute)
                    and func.value.attr == 'environ'
                    and isinstance(func.value.value, ast.Name)
                    and func.value.value.id == 'os'
                    and len(node.args) == 1
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)):
                found.add(node.args[0].value)
        elif isinstance(node, ast.Subscript):
            value = node.value
            if (isinstance(value, ast.Attribute) and value.attr == 'environ'
                    and isinstance(value.value, ast.Name)
                    and value.value.id == 'os'
                    and isinstance(node.slice, ast.Constant)
                    and isinstance(node.slice.value, str)):
                found.add(node.slice.value)
    return sorted(found)


def _has_version_gate(expr, consts=None):
    for node in _resolved_nodes(expr, consts):
        if isinstance(node, ast.Attribute) and node.attr == 'version_info':
            return True
    return False


def _scope_kind(node):
    if isinstance(node, ast.ClassDef):
        return 'class'
    return 'method'


def scan_faces(root):
    """⚠ **枚举仓内全部 skip 面**（⚠ AST ⇒ ⇒ 不受注释干扰）。"""
    root = Path(root)
    faces = []
    for path in sorted((root / 'tests').glob('test_*.py')):
        with io.open(str(path), encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        consts = _module_constants(tree)
        rel = _rel(root, path)
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            skips = _skip_decorators(node, consts)
            if not skips:
                continue
            resolved = []
            kinds = []
            reasons = []
            for kind, cond, reason in skips:
                resolved.append(_resolve(cond, consts))
                kinds.append(kind)
                reasons.append(reason)
            envs = set()
            version = False
            for expr in resolved:
                envs.update(_env_vars(expr, consts))
                version = version or _has_version_gate(expr, consts)
            faces.append({
                'file': rel,
                'scope': node.name,
                'scope_kind': _scope_kind(node),
                'key': '%s::%s' % (rel, node.name),
                'kinds': kinds,
                'conditions': [ast.unparse(expr) for expr in resolved],
                'reasons': reasons,
                'env_vars': sorted(envs),
                'version_gate': version,
            })
    return faces


_ENV_BLOCK_RE = re.compile(r'^(\s*)env:\s*$')
_NAME_RE = re.compile(r'^\s*([A-Za-z_][A-Za-z0-9_]*)\s*:')


def ci_env_vars(root):
    """⚠ **CI 的工作流里【显式设了】哪些环境变量**（⚠ 工作流级 `env:` ＋ 步骤级 `env:`）。

    ⚠ **口径**：⚠ **只认显式写出来的** ⇒ ⇒ **本判据【不猜】**（⚠ 不猜 CI 机器上恰好有什么）。
    """
    root = Path(root)
    names = set()
    wf_dir = root / '.github' / 'workflows'
    paths = sorted(wf_dir.glob('*.yml')) + sorted(wf_dir.glob('*.yaml'))
    for path in paths:
        with io.open(str(path), encoding='utf-8') as fh:
            lines = fh.read().split('\n')
        in_env = False
        env_indent = 0
        for line in lines:
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            indent = len(line) - len(line.lstrip())
            if in_env:
                if indent <= env_indent:
                    in_env = False
                else:
                    match = _NAME_RE.match(line)
                    if match:
                        names.add(match.group(1))
                    continue
            match = _ENV_BLOCK_RE.match(line)
            if match:
                in_env = True
                env_indent = len(match.group(1))
    return names


def classify_faces(faces, ci_env):
    """⚠ **每个面在 CI 上【可不可达】** —— ⚠ **两态 ＋ 不许折**。

    ⚠ `CI_UNREACHABLE` —— **可证**：⚠ 条件要的环境变量 CI 明确没设 ⇒ ⇒ CI 上恒跳过。
    ⚠ `UNKNOWN` —— **不可判**：⚠ 本判据【不猜】（⚠ 路径 / 机器 / 版本这类条件 ⇒ ⇒ 判不出来）
    ⇒ ⇒ ⚠ **不许把 `UNKNOWN` 折成「CI 上可达」**（⚠ 那就是假绿）。
    """
    out = []
    for face in faces:
        missing = [name for name in face['env_vars'] if name not in ci_env]
        item = dict(face)
        item['missing_in_ci'] = missing
        item['ci_state'] = 'CI_UNREACHABLE' if (face['env_vars'] and missing) else 'UNKNOWN'
        out.append(item)
    return out


def runner_python_requirement(root, script_rel='ops/studio/benchmark-native-route.py'):
    """⚠ **被测脚本自己要求的 Python 版本**（⚠ 从源码推导 ⇒ ⇒ 不是手写的）。

    ⚠ **为什么必须推导**：⚠ `load_native` 硬要求 **严格 3.13**（⚠ `PYTHON_3_13_REQUIRED`）
    ⇒ ⇒ 而测试那边曾写 `>= 3.11` ⇒ ⇒ **在 3.11 / 3.12 / 3.15 上它不会跳过、而是硬炸**
    ⇒ ⇒ **唯一实现不许复制** ⇒ ⇒ 版本要求只能有一处真源。
    """
    path = Path(root) / script_rel
    if not path.is_file():
        return None
    with io.open(str(path), encoding='utf-8') as fh:
        tree = ast.parse(fh.read())
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == 'load_native':
            for inner in ast.walk(node):
                if not isinstance(inner, ast.Compare) or len(inner.ops) != 1:
                    continue
                if not isinstance(inner.ops[0], (ast.NotEq, ast.Eq)):
                    continue
                comp = inner.comparators[0]
                if not isinstance(comp, ast.Tuple) or not comp.elts:
                    continue
                if all(isinstance(el, ast.Constant) and isinstance(el.value, int)
                       for el in comp.elts):
                    return tuple(el.value for el in comp.elts)
    return None
