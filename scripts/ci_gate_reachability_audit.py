#!/usr/bin/env python3
"""**「CI 闸可达性」体检** —— CI 里那一步，**有没有判红面**？**那个面踩不踩得到**？（只读 · §5.136）

⚠⚠⚥⚠▣ **这一波问的是「CI 报『全绿』」的【第二层】—— ⚠ 那道闸【能红吗】？**

⚠ **§5.135 问的是【哪棵树】**（⚠ 真树 / ⚠ 假树 / ⚠ 真假混）
⇒ ⇒ **本波问的是【另一个面】：⚠ 那一步有没有【判红面】，⚠ 而那个面在 CI 上【踩不踩得到】**

⚠⚠⚥⚠▣ **⚠ 三层递进（⚠ 每一层答的是不同的问题 ⇒ ⇒ 不许折）**

| 层 | 问题 | 谁答的 |
|---|---|---|
| **L1** | CI 那道闸**量的是哪棵树**？ | §5.135 ✅ |
| **L2** | 那道闸**有没有判红面**？**那个面在 CI 上踩不踩得到**？ | ⚠ **§5.136（本波）** ✅ |
| **L3** | 那道闸**这次真的红过吗**？ | ⚠ **⚠⚠⇒⇒ 不可判**（⚠ 静态判不了） |

⚠⚠⚥⚠▣ **⚠ 实测（`measured_from 2026-10-28T05:30:00Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64` · `machine_node Mac-mini`）**
  ⇒ ⇒ ⚠ **CI 里 8 个脚本步骤**
  ⇒ ⇒ ⚠ **⚠ 有【判红面】的 5 个 —— ⚠ 而【那个面在 CI 上踩得到】的只有 3 个**
  ⇒ ⇒ ⚠ **⚠⚠⇒ 而剩下那 3 个：⚠ 2 个喂假树 ＋ ⚠ 1 个恒绿（⚠ 只列清单）**
  ⇒ ⇒ ⚠ **⚠⚠⇒⇒⇒ 而【真机活体】那一面：⚠ CI 一个都没量**
  ⇒ ⇒ ⇒ ⚠⚠⚥ **⇒⇒⇒⇒⇒ 「CI 全绿」这句话的覆盖面，⚠ 【不可判】**

⚠⚠⚥⚠▣ **⚠ 而这不是「CI 有假绿」** ——
  ⇒ ⇒ ⚠ **CI 全绿是真的**（⚠ 那 3 道闸在 CI 上【是有效的】）
  ⇒ ⇒ ⚠ **但【它排除了什么】这件事，⚠ 仓里【没有任何一处】说得清**
  ⇒ ⇒ ⇒ ⚠ **⇒⇒⇒⇒⇒ 而「不可判」不许折成「没有闸」**（⚠ 那是假绿）

⚠⚠⚥ **⚠ 三态不许折** ——
  ⇒ ⇒ ✅ `face_on_real_tree` —— **有判红面 ＋ 量真树** ⇒ ⇒ **CI 上真有一道闸**
  ⇒ ⇒ ⚠ `face_on_fake_tree` —— **有判红面 ＋ 喂假树** ⇒ ⇒ **那个面在 CI 上踩不到**
  ⇒ ⇒ ⚠ `no_face_and_constant_green` —— **没有判红面 ＋ 那条调用恒绿** ⇒ ⇒ **它绿了不代表它核过什么**
  ⇒ ⇒ ⚠ `no_face_exit_code_only` —— **没有判红面 ＋ 靠退出码判红** ⇒ ⇒ **它【是】闸，⚠ 只是没有「面」**
  ⇒ ⇒ ⚠ `unverifiable` —— ⚠ **判不出来** ⇒ ⇒ **不许折进上面任何一桶**

⚠⚠⚥ **⚠ 唯一实现不许复制** ——
  ⚠ **「量的是哪棵树」** ⇒ ⇒ **引 §5.135 那份**（⚠ 一个字节都不复制）
  ⚠ **「面清单从源码推导」** ⇒ ⇒ **引 §5.118 那份**（⚠ 一个字节都不复制）
  ⚠ ⇒ ⇒ **本波只加【新的那一面】：⚠ 那道闸【能红吗】】**

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加判红面**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ CI 上的真闸是合同测试

用法：
    python3 scripts/ci_gate_reachability_audit.py
    python3 scripts/ci_gate_reachability_audit.py --json
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import io
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import ci_scope_audit as _csa  # noqa: E402  —— §5.135 那份（引它，不复制）
import opt_in_faces as _oif  # noqa: E402  —— §5.118 那份（引它，不复制）
from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源

# ── 五个桶（⚠ 桶名说的是【那道闸能红吗】）─────────────────────────
BUCKET_FACE_REAL = 'face_on_real_tree'
BUCKET_FACE_FAKE = 'face_on_fake_tree'
BUCKET_NO_FACE_CONSTANT = 'no_face_and_constant_green'
BUCKET_NO_FACE_EXIT = 'no_face_exit_code_only'
BUCKET_UNVERIFIABLE = 'unverifiable'

#: ⚠ **L3 的三个取值**（⚠ 「这次红过吗」在 CI 上【不可判】）
RED_HISTORY_UNKNOWN = 'unknown_this_invocation'
RED_HISTORY_NOT_REACHABLE = 'not_reachable_in_this_invocation'

#: ⚠ **取值旗标 `--mode` 的活体口径**（⚠ 写死在这儿，⚠ 不许散落）
LIVE_MODES = ('fleet', 'all', 'live')
OFFLINE_MODES = ('offline',)


# ────────────────────────────────────────────────────────────── 读源码

def _read_tree(path):
    """⚠ 读一个源码并解析成 AST。

    ⚠⚠⚥ **⚠ 读不到 / 解析不了 ⇒ ⇒ 【不可判】** ⇒ ⇒ **不许折成「空」**
    ⇒ ⇒ **（⚠ 「读不到 ≠ 0 ≠ 空 ≠ 不在」—— ⚠ 同一条纪律）**
    """
    try:
        with io.open(str(path), encoding='utf-8') as fh:
            source = fh.read()
    except FileNotFoundError:
        return None, 'MISSING'
    except (OSError, UnicodeDecodeError):
        return None, 'UNREADABLE'
    try:
        return ast.parse(source), 'OK'
    except (SyntaxError, ValueError):
        return None, 'UNPARSABLE'


def normalize_flags(flags):
    """⚠ 旗标口径【写死】：⚠ 一律带前导 `--`。

    ⚠⚠⚥ **⚠ 两个来源给的形状不一样 —— ⚠ 这就是「同名不同义」** ——
      ⚠ §5.118 那份（`opt_in_faces.faces_of`）给的是**带** `--`（⚠ `add_argument` 的实参）
      ⚠ §5.135 那份（`ci_scope_audit.ci_shape_flags`）给的是**不带**（⚠ 正则的捕获组）
    ⇒ ⇒ **⚠ 而它们说的是【同一件事】⇒ ⇒ ⇒ 「同名不同义」**
    ⇒ ⇒ ✅ **⇒⇒⇒ 统一到【带 `--`】这一种**（⚠ 口径写在函数里，⚠ 不散落在别处）
    """
    return sorted({'--' + str(item).lstrip('-') for item in (flags or [])})


#: ⚠ **【全部旗标】口径**（⚠ 与 §5.135 那份【面旗标】口径**不是一回事**）
ALL_FLAG_RE = re.compile(r'--([A-Za-z0-9][A-Za-z0-9-]*)')


def invoked_flags(command):
    """⚠ 这条命令点了【哪些旗标】（⚠ **全部**，⚠ 不限面旗标）。

    ⚠⚠⚥ **⚠ 为什么要有这个口径** —— ⚠ §5.135 那份 `ci_shape_flags`
      ⚠ **只提取面旗标**（⚠ `--fail-on-*`）⇒ ⇒ ⇒ **而【面旗标】不是【全部旗标】**
    ⇒ ⇒ **⇒⇒⇒ 而本波要判的那条分支（⚠ 如 `--list`）压根不是面旗标**
    ⇒ ⇒ ⇒ **⇒⇒⇒⇒⇒ 第一版只把面旗标拿来看 ⇒ ⇒ ⇒ `--list` 整个被漏掉**
    ⇒ ⇒ ⇒ **⇒⇒⇒⇒⇒ 而那一步恰恰是【恒绿】的那一步**（⚠ 实测踩过）
    """
    return sorted({'--' + item for item in ALL_FLAG_RE.findall(command)})


def script_path(root, script):
    """⚠ 脚本路径【推导】出来（⚠ 不写死任何路径字面量）。"""
    return os.path.join(str(root), 'scripts', script + '.py')


def module_constants(tree):
    """⚠ 模块级常量（⚠ 只认字面量赋值 ⇒ ⇒ 够用来判「这个分支恒绿」）。"""
    out = {}
    if tree is None:
        return out
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
            continue
        if isinstance(node.value, ast.Constant):
            out[node.targets[0].id] = node.value.value
    return out


def _int_value(expr, consts):
    """⚠ 这个表达式的值是不是【已知的整数】（⚠ 不知道 ⇒ ⇒ `None` ⇒ ⇒ 【不可判】）。"""
    if isinstance(expr, ast.Constant):
        if isinstance(expr.value, bool) or not isinstance(expr.value, int):
            return None
        return expr.value
    if isinstance(expr, ast.Name) and expr.id in consts:
        value = consts[expr.id]
        if isinstance(value, bool) or not isinstance(value, int):
            return None
        return value
    return None


def _possible_nonzero(expr, consts):
    """⚠ 这个 return 表达式【可能】是非 0 吗（⚠ **保守口径**）。

    ⚠⚠⚥ **⚠ 宁可多报「可能非 0」，也不要把「能红」说成「不能红」**
    ⇒ ⇒ **（⚠ 同 §5.118 那条宽口径纪律：⚠ 假绿优先堵）**
    """
    value = _int_value(expr, consts)
    if value is not None:
        return value != 0
    if isinstance(expr, ast.IfExp):
        return (_possible_nonzero(expr.body, consts)
                or _possible_nonzero(expr.orelse, consts))
    if isinstance(expr, ast.BoolOp):
        return any(_possible_nonzero(item, consts) for item in expr.values)
    # ⚠ 别的形状 ⇒ ⇒ 【不可判】⇒ ⇒ 保守当「可能非 0」
    return True


def _returns_of(tree, fname):
    """⚠ 某个函数里的 return 表达式（⚠ 找不到 ⇒ ⇒ `None`）。"""
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == fname:
            return [item.value for item in ast.walk(node)
                    if isinstance(item, ast.Return) and item.value is not None]
    return None


def script_can_exit_nonzero(root, script):
    """⚠ 这个脚本【能不能】返回非 0（⚠ 口径：**看它自己的退出路径**）。

    ⇒ ⇒ 返回 `('yes' | 'no' | 'unverifiable', 原因)`
    """
    tree, status = _read_tree(script_path(root, script))
    if tree is None:
        return 'unverifiable', status
    consts = module_constants(tree)
    exits = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
        if name in ('exit', 'SystemExit'):
            exits.append(node.args[0])
    if not exits:
        return 'unverifiable', 'NO_EXIT_CALL'
    for expr in exits:
        if isinstance(expr, ast.Call):
            fname = getattr(expr.func, 'id', None)
            if not fname:
                continue
            returns = _returns_of(tree, fname)
            if returns is None:
                continue
            if any(_possible_nonzero(item, consts) for item in returns):
                return 'yes', 'NONZERO_RETURN'
            continue
        if _possible_nonzero(expr, consts):
            return 'yes', 'NONZERO_EXIT'
    return 'no', 'ALL_ZERO'


# ─────────────────────────────────────────────────────────── 旗标与分支

def boolean_flags(tree):
    """⚠ 源码里那些【布尔旗标】（⚠ `action='store_true'`）。

    ⚠⚠⚥ **⚠ 只有布尔旗标才有「分支恒绿」这回事** ——
    ⚠ 取值旗标（⚠ 如 `--mode offline`）的分支条件还看值 ⇒ ⇒ ⇒ **判不了**
    """
    out = set()
    if tree is None:
        return out
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
        if name != 'add_argument':
            continue
        flag = None
        for arg in node.args:
            if (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                    and arg.value.startswith('--')):
                flag = arg.value
        is_bool = any(
            kw.arg == 'action' and isinstance(kw.value, ast.Constant)
            and kw.value.value == 'store_true'
            for kw in node.keywords)
        if flag and is_bool:
            out.add(flag)
    return out


def _mentions_flag(test, attr):
    """⚠ 这个 `if` 条件里有没有提到 `args.<attr>`。

    ⚠⚠⚥ **⚠ 含 `and` / `or` 形态** —— ⚠ 实测（2026-10-28）：
      ⚠ `if args.fail_on_config_drift and data['config_drift']:`
    ⇒ ⇒ **⚠ 第一版只认「整个条件就是那个属性」⇒ ⇒ 那个形状整个被漏掉**
    ⇒ ⇒ ⇒ **⇒⇒⇒ 而漏掉的正好是【探针点判红面】的那个形状**
    """
    for sub in ast.walk(test):
        if (isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Name)
                and sub.value.id == 'args' and sub.attr == attr):
            return True
    return False


def _flag_branch(tree, flag):
    """⚠ 某个布尔旗标点亮的那个分支 ⇒ ⇒ 它 body 里的 return 表达式。

    ⚠⚠⚥ **⚠ 只取 `if` 的 body，⚠ 不取 `else`** ⇒ ⇒ **否则会把另一条路也算进来**
    ⇒ ⇒ **（⚠ 实测踩过：`if args.X: return 0` 后面跟 `else: return 3` ⇒ ⇒ 误判）**
    """
    attr = flag.lstrip('-').replace('-', '_')
    values = []
    found = False
    if tree is None:
        return None
    for node in ast.walk(tree):
        if not isinstance(node, ast.If):
            continue
        if not _mentions_flag(node.test, attr):
            continue
        found = True
        for stmt in node.body:
            for sub in ast.walk(stmt):
                if isinstance(sub, ast.Return) and sub.value is not None:
                    values.append(sub.value)
    if not found:
        return None
    return values


def branch_constant_green(tree, flag, consts):
    """⚠ 这个布尔旗标点亮的分支 ⇒ ⇒ 它是不是【恒绿】（⚠ 三态：True / False / None）。

    ⚠⚠⚥ **⚠ `None` ＝【不可判】** ⇒ ⇒ **不许折成 False**（⚠ 那是假绿）
    """
    values = _flag_branch(tree, flag)
    if values is None or not values:
        return None
    for expr in values:
        value = _int_value(expr, consts)
        if value is None:
            return False
        if value != 0:
            return False
    return True


def _mode_default(tree):
    """⚠ 源码里 `--mode` 的默认值（⚠ 找不到 ⇒ ⇒ `None`）。"""
    if tree is None:
        return None
    consts = module_constants(tree)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
        if name != 'add_argument':
            continue
        flag = None
        for arg in node.args:
            if (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                    and arg.value.startswith('--')):
                flag = arg.value
        if flag != '--mode':
            continue
        for kw in node.keywords:
            if kw.arg != 'default':
                continue
            if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                return kw.value.value
            if isinstance(kw.value, ast.Name) and kw.value.id in consts:
                value = consts[kw.value.id]
                if isinstance(value, str):
                    return value
    return None


def mode_scope(root, script, command):
    """⚠ 这一步量的是【活体】还是【离线】（⚠ 口径：**只认 `--mode` 这个旗标**）。

    ⚠⚠⚥ **⚠ 三态：`live` / `offline` / `unverifiable`**
    ⇒ ⇒ **⚠ 「判不出来」不许折成「离线」**（⚠ 那是假绿）
    """
    match = re.search(r'--mode[=\s]+(\S+)', command)
    if match:
        value = match.group(1)
        if value in OFFLINE_MODES:
            return 'offline'
        if value in LIVE_MODES:
            return 'live'
        return 'unverifiable'
    tree, _status = _read_tree(script_path(root, script))
    if tree is None:
        return 'unverifiable'
    default = _mode_default(tree)
    if default in OFFLINE_MODES:
        return 'offline'
    if default in LIVE_MODES:
        return 'live'
    return 'unverifiable'


# ────────────────────────────────────────────────────────────── 读数

def _step_faces(root, script, command, tree, consts):
    """⚠ 一个 CI 步骤【判红面】那一组读数（⚠ L2）。"""
    if tree is None:
        declared = None
    else:
        declared = normalize_flags(_oif.faces_of(script_path(root, script)))
    invoked = normalize_flags(_csa.ci_shape_flags(command))
    effective = (sorted(set(invoked) & set(declared))
                 if declared is not None else [])
    bools = boolean_flags(tree)
    invoked_bools = sorted(f for f in invoked_flags(command) if f in bools)
    green_flags = []
    red_flags = []
    unknown_flags = []
    for flag in invoked_bools:
        verdict = branch_constant_green(tree, flag, consts)
        if verdict is True:
            green_flags.append(flag)
        elif verdict is False:
            red_flags.append(flag)
        else:
            unknown_flags.append(flag)
    if red_flags:
        constant_green = False
    elif green_flags and not unknown_flags:
        constant_green = True
    else:
        constant_green = None
    can_red, can_red_reason = script_can_exit_nonzero(root, script)
    return {
        'declared_faces_status': ('OK' if declared is not None
                                  else 'UNVERIFIABLE'),
        'declared_faces': (declared if declared is not None else []),
        'invoked_faces': sorted(invoked),
        'effective_faces': effective,
        'invoked_but_undeclared_faces': sorted(set(invoked) - set(declared or [])),
        'invoked_boolean_flags': invoked_bools,
        'constant_green_flags': green_flags,
        'can_red_flags': red_flags,
        'unresolved_branch_flags': unknown_flags,
        'invocation_constant_green': constant_green,
        'script_can_exit_nonzero': can_red,
        'script_can_exit_nonzero_reason': can_red_reason,
    }


def _normalize_now(now):
    """⚠ 测量时刻【归一】：⚠ 字符串或 datetime 都收（⚠ 调用方不该被迫先转）。"""
    if isinstance(now, str):
        return _parse_now(now)
    return now


def audit(root=ROOT, now=None):
    """**「CI 闸可达性」体检** ⇒ 读数。"""
    now = _normalize_now(now)
    # ⚠⚠⚥ **⚠ L1 直接引 §5.135 那份**（⚠ 一个字节都不复制）
    scope = _csa.audit(root=str(root), now=now)
    out = {
        'workflow': scope.get('workflow'),
        'l1_scope': {
            'detail': scope.get('detail'),
            'counts': scope.get('counts'),
        },
        'steps': [],
    }
    if scope.get('verdict') == 'UNVERIFIABLE':
        out['verdict'] = 'UNVERIFIABLE'
        out['detail'] = '⚠ 工作流读不到 ⇒ ⇒ 不可判（⚠ 不许折成「没有闸」）'
        out['provenance'] = provenance(now)
        return out

    rows = []
    for info in scope.get('steps') or []:
        command = info.get('command') or ''
        for script in info.get('scripts') or []:
            tree, status = _read_tree(script_path(root, script))
            consts = module_constants(tree)
            faces = _step_faces(root, script, command, tree, consts)
            tree_bucket = info.get('bucket')
            if faces['declared_faces_status'] != 'OK':
                bucket = BUCKET_UNVERIFIABLE
            elif faces['effective_faces']:
                bucket = (BUCKET_FACE_FAKE if tree_bucket == _csa.GATE_FAKE
                          else BUCKET_FACE_REAL)
            elif faces['invocation_constant_green'] is True:
                bucket = BUCKET_NO_FACE_CONSTANT
            elif faces['script_can_exit_nonzero'] == 'yes':
                bucket = BUCKET_NO_FACE_EXIT
            else:
                bucket = BUCKET_UNVERIFIABLE
            if tree_bucket == _csa.GATE_FAKE:
                red_history = RED_HISTORY_NOT_REACHABLE
                red_reason = '⚠ 喂的是假树 ⇒ ⇒ 一切「不可判」⇒ ⇒ 那个面踩不到'
            else:
                red_history = RED_HISTORY_UNKNOWN
                red_reason = ('⚠⚠⚥ **这次调用走没走到那条判红分支，⚠ 静态判不了**'
                              ' ⇒ ⇒ **「不可判」不许折成「不能红」**')
            rows.append({
                'script': script,
                'command': command,
                'source_status': status,
                'tree': tree_bucket,
                'mode_scope': mode_scope(root, script, command),
                'bucket': bucket,
                'face_reachable_on_ci': ('no' if tree_bucket == _csa.GATE_FAKE
                                         else 'yes'),
                'red_history': red_history,
                'red_history_reason': red_reason,
                'faces': faces,
            })
    out['steps'] = rows

    counts = {
        'ci_script_steps': len(rows),
        'steps_with_effective_face': sum(
            1 for row in rows if row['faces']['effective_faces']),
        'steps_face_on_real_tree': sum(
            1 for row in rows if row['bucket'] == BUCKET_FACE_REAL),
        'steps_face_on_fake_tree': sum(
            1 for row in rows if row['bucket'] == BUCKET_FACE_FAKE),
        'steps_without_face': sum(
            1 for row in rows if not row['faces']['effective_faces']),
        'steps_without_face_constant_green': sum(
            1 for row in rows if row['bucket'] == BUCKET_NO_FACE_CONSTANT),
        'steps_without_face_exit_code_only': sum(
            1 for row in rows if row['bucket'] == BUCKET_NO_FACE_EXIT),
        'steps_unverifiable': sum(
            1 for row in rows if row['bucket'] == BUCKET_UNVERIFIABLE),
        'steps_on_live_scope': sum(
            1 for row in rows if row['mode_scope'] == 'live'),
        'steps_on_offline_scope': sum(
            1 for row in rows if row['mode_scope'] == 'offline'),
        'steps_mode_unverifiable': sum(
            1 for row in rows if row['mode_scope'] == 'unverifiable'),
        'steps_face_real_and_live': sum(
            1 for row in rows
            if row['bucket'] == BUCKET_FACE_REAL and row['mode_scope'] == 'live'),
    }
    out['counts'] = counts
    out['stable'] = {
        'a_gate_with_a_reachable_face_exists': counts['steps_face_on_real_tree'] > 0,
        'a_gate_runs_only_on_a_fake_tree_exists': counts['steps_face_on_fake_tree'] > 0,
        'a_gate_that_is_always_green_exists': counts['steps_without_face_constant_green'] > 0,
        'a_gate_measures_the_live_tree_exists': counts['steps_face_real_and_live'] > 0,
        'red_history_is_unverifiable_for_every_step': all(
            row['red_history'] == RED_HISTORY_UNKNOWN
            or row['red_history'] == RED_HISTORY_NOT_REACHABLE
            for row in rows),
    }
    out['volatile'] = {
        'ci_script_step_count': counts['ci_script_steps'],
        'face_on_real_tree_count': counts['steps_face_on_real_tree'],
        'face_on_fake_tree_count': counts['steps_face_on_fake_tree'],
    }
    out['verdict'] = 'READ'
    out['detail'] = (
        'CI 脚本步骤 %d 个 · ⚠有判红面 %d 个 · ⚠面踩得到 %d 个 · '
        '⚠喂假树 %d 个 · ⚠无面 %d 个（⚠恒绿 %d · ⚠靠退出码 %d）· '
        '⚠量活体 %d 个'
        % (counts['ci_script_steps'], counts['steps_with_effective_face'],
           counts['steps_face_on_real_tree'], counts['steps_face_on_fake_tree'],
           counts['steps_without_face'], counts['steps_without_face_constant_green'],
           counts['steps_without_face_exit_code_only'], counts['steps_on_live_scope']))
    out['provenance'] = provenance(now)
    return out


# ────────────────────────────────────────────────────────────── 渲染

def render(data):
    lines = []
    prov = data.get('provenance') or {}
    lines.append('=== 「CI 闸可达性」体检 ===')
    lines.append('measured_from=%s  machine_id=%s  machine_node=%s' % (
        prov.get('measured_from'), prov.get('machine_id'),
        prov.get('machine_node')))
    if data.get('verdict') == 'UNVERIFIABLE':
        lines.append('⚠ %s' % data.get('detail'))
        return '\n'.join(lines)
    lines.append(data.get('detail'))
    l1 = data.get('l1_scope') or {}
    lines.append('  ⚠ L1（⚠ 引 §5.135）：%s' % (l1.get('detail') or ''))

    lines.append('')
    lines.append('--- CI 里那一步（L2：⚠ 有没有判红面 / 那个面踩不踩得到）---')
    for index, row in enumerate(data.get('steps') or [], 1):
        faces = row.get('faces') or {}
        lines.append('  %d. [%s] %s' % (index, row.get('bucket'),
                                        row.get('script')))
        lines.append('       ⚠ 树：%s · ⚠ 活体口径：%s' % (
            row.get('tree'), row.get('mode_scope')))
        lines.append('       ⚠ 面：源码有 %s · ⚠ 命令点了 %s · ⚠ 生效 %s' % (
            faces.get('declared_faces'), faces.get('invoked_faces'),
            faces.get('effective_faces')))
        lines.append('       ⚠ 这条调用恒绿：%s · ⚠ 脚本能不能返回非 0：%s（⚠ %s）' % (
            faces.get('invocation_constant_green'),
            faces.get('script_can_exit_nonzero'),
            faces.get('script_can_exit_nonzero_reason')))

    lines.append('')
    lines.append('--- ⚠ L3：⚠ 那道闸【这次真的红过吗】—— ⚠ 不可判 ---')
    for index, row in enumerate(data.get('steps') or [], 1):
        lines.append('  %d. %s ⇒ ⇒ %s' % (index, row.get('script'),
                                          row.get('red_history')))
        lines.append('       ⇒ ⇒ %s' % row.get('red_history_reason'))

    lines.append('')
    lines.append('--- ⚠ 稳定数（⚠ 结论只许挂在这些上）---')
    stable = data.get('stable') or {}
    for key in sorted(stable):
        lines.append('  %s = %s' % (key, stable[key]))
    return '\n'.join(lines)


def _parse_now(text):
    if not text:
        return None
    value = text.strip()
    if value.endswith('Z'):
        value = value[:-1] + '+00:00'
    try:
        return dt.datetime.fromisoformat(value)
    except ValueError:
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='「CI 闸可达性」体检（只读 · §5.136）')
    parser.add_argument('--root', default=str(ROOT))
    parser.add_argument('--now', default=None, help='⚠ 测量时刻（ISO 8601）')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    data = audit(root=args.root, now=_parse_now(args.now))
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
