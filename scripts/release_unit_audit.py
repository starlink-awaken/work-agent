#!/usr/bin/env python3
"""**发布单元 ⇄ 依赖闭包 审计**（只读 · §5.126）。

2026-10-31：候选 gateway 清单已加入 `_bounded_read.py` 和 `_plist_reader.py`；下述缺口及清单数量是历史观察，当前以审计结果为准。

⚠⚠⚥⚠▣ **这一波问的是「每份清单，够不够装出【一个能跑的东西】」** ——

⚠ **⚠⚠⚥ 实测（2026-10-27 · `measured_from 2026-10-27T23:56Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64`）** ——
⚠ **「发布清单」有【两份】，⚠ 而它们是【包含关系】—— ⚠ 所以「清单对账」的差集【永远抓不到】那个洞**：
⚠ **① 发布器搬的那份** ＝ `ops/studio/build-release.py` 的 `RELEASE_FILES`（⚠ **12** 个文件）
⚠ **② 安装器验的那份** ＝ `ops/studio/install-monitor.py` 的 `GATEWAY_RELEASE_FILES`（⚠ **6** 个文件）
⚠ **⇒ ⇒ 差集：② ⊂ ①（⚠ ① 多 6 个：`ops/studio/` 五个 ＋ `config/studio.json`）⇒ ⇒ 【差集干净】**
⚠ **⇒ ⇒ ⚠ 而【按安装单元】算依赖闭包：**
⚠ **　`health` 支（3 个文件）⇒ 闭包【完整】✓**
⚠ **　`snapshot` 支（1 个文件）⇒ 闭包【完整】✓**
⚠ **　`gateway` 支（6 个文件）⇒ 闭包【缺 1 个】：`_bounded_read`（⚠ §5.115 的唯一真源）**
⚠ **⇒ ⇒ ⚠⚠⚥ 而那份缺口【两份清单都缺】⇒ ⇒ 所以「对账」抓不到它，⚠ 只有【闭包】能抓**

⚠⚠⚥⚠▣ **⚠ 而「正确答案」其实早就在仓里写好了** ——
⚠ `ops/studio/install-monitor.py` 里那套「**按单元的精确清单 ＋ 逐字节 sha256 校验**」
⚠ **⇒ ⇒ 那是 §5.115 那条规则的正解形态（⚠ 只列真正要用的文件 ⇒ ⇒ 闭包自然完整）**
⚠ **⇒ ⇒ ⚠ 但它要吃的证据文件（`--reviewed-source-manifest`）在真机上【压根不存在】**
⚠ **⇒ ⇒ ⚠ 那套机制【从没被喂过】⇒ ⇒ 「发布物是不是好的」这个问题，⚠ 在真机上从来没被回答过**

⚠⚠⚥⚠▣ **⚠ 「已知取舍」不能只是一行注释** ——
⚠ `ops/studio/install-monitor.py` 里有一行注释自认：
⚠ **「只守护已观测到的文件，⚠ 而不是【所有可能的解释器 / import 依赖】」**
⚠ **⇒ ⇒ ⚠ 而 §5.125 实测证明那个缺口不是理论上的 —— ⚠ 它真的坏着**
⚠ **⇒ ⇒ ✅ ⇒ 那个取舍被升级成【一条登记】（⚠ 实测缺口 ＝ 已登记缺口 ⇒ ⇒ 缺口只许缩不许长）**

**只读**：⚠ 只读仓内源码（⚠ AST）＋ 可注入的仓外目录。
**不写任何文件、不发布、不改任何清单、不执行任何脚本**（⚠ §5.122 纪律）。

⚠⚠⚥⚠▣ **⚠ 它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）
⚠ **⇒ ⇒ ⚠ 不加 `--fail-on-*` 面（⚠ ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ ⚠ CI 上的真闸是合同测试**

用法：
    python3 scripts/release_unit_audit.py
    python3 scripts/release_unit_audit.py --json
"""
from __future__ import annotations

import argparse
import ast
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / 'tests'))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源

# ⚠⚠⚥⚠▣ **⚠ 两份登记都是【读】出来的，不许复制**——
# ⚠ **① 清单**（发布器那份）＝ §5.123 的唯一真源
# ⚠ **② 尺子**（依赖闭包）＝ §5.125 的那一份（⚠ 唯一实现不许复制 ⇒ ⇒ **引它**）
from test_bounded_subprocess_contract import (  # noqa: E402
    _release_manifest_files,
)
from release_closure_audit import (  # noqa: E402
    closure_gaps,
    module_index,
)

#: ⚠ **安装器那份清单所在的文件**（⚠ 从仓根相对）
DEFAULT_INSTALLER = 'ops/studio/install-monitor.py'

#: ⚠ **安装单元的清单在安装器里的那个函数**（⚠ `required` 在它里面构造）
DEFAULT_INSTALLER_FUNC = 'plan_agent'

#: ⚠ **发布器产不产【出处证明】的那个文件名**（⚠ §5.123 记过它）
EVIDENCE_FILENAME = 'reviewed-source-manifest.json'

#: ⚠ **发布器的路径**（⚠ 可注入 ⇒ 夹具可测）
DEFAULT_PUBLISHER = 'ops/studio/build-release.py'


# ══════════════════════════════════════════════════════════════
#  ① 安装器那份清单（⚠ AST 读，⚠ 不执行任何代码）
# ══════════════════════════════════════════════════════════════

def module_constants(path):
    """⇒ 一个模块的模块级常量（⚠ **只认字面量** ⇒ ⇒ 读不到 ⇒ 不可判）。"""
    try:
        with io.open(path, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
    except (OSError, SyntaxError, UnicodeDecodeError):
        return None
    out = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name):
            continue
        try:
            value = ast.literal_eval(node.value)
        except (ValueError, SyntaxError):
            continue
        if isinstance(value, (tuple, list, dict, str, int, float, bool)):
            out[target.id] = value
    return out


def _eval_required_expr(node, consts, suffix):
    """⇒ 求值一个 `required` 的表达式（⚠ **只认三种形态** ⇒ ⇒ 不认识 ⇒ **不可判**）。"""
    # ⚠ `list(GATEWAY_RELEASE_FILES)`
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
            and node.func.id == 'list' and len(node.args) == 1 \
            and isinstance(node.args[0], ast.Name) \
            and node.args[0].id in consts:
        value = consts[node.args[0].id]
        return list(value) if isinstance(value, (tuple, list)) else None
    # ⚠ `[f'ops/studio/{suffix}.py']` 或 `['a', 'b']`
    if isinstance(node, ast.List):
        out = []
        for elt in node.elts:
            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                out.append(elt.value)
            elif isinstance(elt, ast.JoinedStr):
                parts = []
                for piece in elt.values:
                    if isinstance(piece, ast.Constant) and isinstance(piece.value, str):
                        parts.append(piece.value)
                    elif isinstance(piece, ast.FormattedValue) \
                            and isinstance(piece.value, ast.Name):
                        parts.append(str(suffix))
                    else:
                        return None
                out.append(''.join(parts))
            else:
                return None
        return out
    return None


def _touches_required(node):
    """⇒ 这个语句块里有没有对 `required` 的赋值（⚠ 含嵌套）。

    ⚠⚠⚥ **⚠ 为什么要有它**：⚠ `plan_agent` 里有一堆**跟 `required` 无关**的 `if`
    （⚠ `suffix not in {...}` · ⚠ `path.exists()` · ⚠ `if missing or unexpected:` …）
    ⇒ ⇒ **⚠ 一律要求它们是「`suffix == 'x'`」形态 ⇒ ⇒ 会把正常的源码判成不可判**
    ⇒ ⇒ **⇒ 只跟【碰 `required` 的那些分支】走**
    """
    nodes = node if isinstance(node, list) else [node]
    for one in nodes:
        for sub in ast.walk(one):
            if isinstance(sub, ast.Assign):
                if any(isinstance(t, ast.Name) and t.id == 'required'
                       for t in sub.targets):
                    return True
            elif isinstance(sub, ast.AugAssign):
                if isinstance(sub.target, ast.Name) \
                        and sub.target.id == 'required':
                    return True
    return False


def _suffix_matches(test, suffix):
    """⇒ 一个 `if suffix == 'x'` 的判定（⚠ 只认这一种形态 ⇒ ⇒ 不认识 ⇒ 不可判）。"""
    if not isinstance(test, ast.Compare) or len(test.ops) != 1:
        return None
    if not isinstance(test.ops[0], ast.Eq):
        return None
    if not isinstance(test.left, ast.Name) or test.left.id != 'suffix':
        return None
    if len(test.comparators) != 1:
        return None
    right = test.comparators[0]
    if not isinstance(right, ast.Constant) or not isinstance(right.value, str):
        return None
    return right.value == suffix


def required_for_suffix(path, suffix, func_name=DEFAULT_INSTALLER_FUNC):
    """⇒ 安装器为【某个单元】声明的文件清单（⚠ **AST 求值，不执行**）。

    ⚠⚠⚥ **⚠ 为什么不用「复制一份」**：⚠ 那份清单是【安装器自己的判断】
    ⇒ ⇒ **复制的那份会腐** ⇒ ⇒ **必须从它的源码里读出来**

    ⚠⚠⚥⚠▣ **⚠ 为什么用【累加】语义，不做「逐层走控制流」** ——
    ⚠ `required` 只在「**fresh install**」那个分支里赋值（⚠ 「existing」分支不赋值）
    ⚠ ⇒ ⇒ 而那个分支嵌在 `if path.exists() or path.is_symlink():` 里面
    ⚠ ⇒ ⇒ ⚠ **逐层判定分支会走不到它**（⚠ 那个 if 的形态与 `suffix` 无关）
    ⇒ ⇒ ✅ **⇒ 累加语义：⚠ 走过【所有】分支，⚠ 把它们声明的文件【合并】**
    ⇒ ⇒ **⇒ 「不赋值」的分支天然不贡献任何文件** ⇒ ⇒ **⇒ 而【多分支】是【保守】的**

    ⚠ **⇒ ⇒ 而形态变了（⚠ 认不出来的 `required` 表达式）⇒ ⇒ 报【不可判】，⚠ 不是猜**
    """
    try:
        with io.open(path, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
    except (OSError, SyntaxError, UnicodeDecodeError):
        return None
    consts = module_constants(path) or {}
    func = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == func_name:
            func = node
            break
    if func is None:
        return None
    state = {'files': [], 'branches': 0, 'undetermined': False}

    def add(items):
        for item in items:
            if item not in state['files']:
                state['files'].append(item)

    def walk(stmts):
        for st in stmts:
            if state['undetermined']:
                return
            if isinstance(st, ast.Assign) and len(st.targets) == 1 \
                    and isinstance(st.targets[0], ast.Name) \
                    and st.targets[0].id == 'required':
                value = _eval_required_expr(st.value, consts, suffix)
                if value is None:
                    state['undetermined'] = True
                    return
                add(value)
            elif isinstance(st, ast.AugAssign) \
                    and isinstance(st.target, ast.Name) \
                    and st.target.id == 'required':
                value = _eval_required_expr(st.value, consts, suffix)
                if value is None:
                    state['undetermined'] = True
                    return
                add(value)
            elif isinstance(st, ast.If):
                hit = _suffix_matches(st.test, suffix)
                if hit is None:
                    # ⚠⚠⚥ **⚠ 形态与 `suffix` 无关 ⇒ ⇒ 两边都走（⚠ 累加 ⇒ 保守）**
                    state['branches'] += 1
                    walk(st.body)
                    walk(st.orelse)
                else:
                    walk(st.body if hit else st.orelse)
            elif isinstance(st, (ast.For, ast.While, ast.With, ast.Try)):
                # ⚠⚠⚥ **⚠ 循环 / 异常里藏 `required` 赋值 ⇒ ⇒ 本求值器处理不了**
                # ⚠ **⇒ ⇒ 报【不可判】，⚠ 而不是猜**（⚠ §5.114 的老教训）
                if _touches_required(st):
                    state['undetermined'] = True
                    return

    walk(func.body)
    if state['undetermined']:
        return None
    return state['files'] or None


# ══════════════════════════════════════════════════════════════
#  ② 发布器产不产【出处证明】
# ══════════════════════════════════════════════════════════════

def _docstring_nodes(tree):
    """⇒ 那些【是 docstring】的字符串节点（⚠ §5.65 的坑）。

    ⚠⚠⚥ **⚠ 为什么必须排除它们**：⚠ **docstring 里提一句文件名，
    ⚠ 不等于它真的会写那个文件** ⇒ ⇒ **算进去就是【假阳】**
    ⚠ **⇒ ⇒ 而「发布器会不会写出处证明」这个问题，⚠ 答错一次就会误导整条发布链**
    """
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef,
                             ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(node, 'body', None)
            if body and isinstance(body[0], ast.Expr) \
                    and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                out.add(id(body[0].value))
    return out


def publisher_writes_evidence(path, filename=EVIDENCE_FILENAME):
    """⇒ 发布器会不会把出处证明写进发布物（⚠ **AST 扫字符串常量**，⚠ 不是文本搜）。

    ⚠⚠⚥ **⚠ 为什么用 AST 而不是文本搜**：⚠ §5.65 的坑 ——
    ⚠ **docstring 里提一句文件名，不等于它真的会写那个文件**。
    ⚠ **⇒ ⇒ 而 docstring 在 AST 里【也是】一个 `Constant` 节点
    ⚠ ⇒ ⇒ ⇒ **所以必须显式排除它们**（⚠ 否则这一条就是假阳）**
    """
    try:
        with io.open(path, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
    except (OSError, SyntaxError, UnicodeDecodeError):
        return None
    docs = _docstring_nodes(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if id(node) in docs:
                continue
            if filename in node.value:
                return True
    return False


# ══════════════════════════════════════════════════════════════
#  ③ 审计
# ══════════════════════════════════════════════════════════════

def audit(root=ROOT, installer_path=None, publisher_path=None, manifest=None,
          index=None):
    """⇒ 审计读数（⚠ **纯只读**；⚠ 全部可注入 ⇒ 可测）。"""
    root = Path(root)
    installer_path = installer_path or str(root / DEFAULT_INSTALLER)
    publisher_path = publisher_path or str(root / DEFAULT_PUBLISHER)
    manifest = tuple(manifest) if manifest is not None \
        else tuple(_release_manifest_files())
    index = index if index is not None else module_index(root)

    consts = module_constants(installer_path)
    monitor_scripts = consts.get('MONITOR_SCRIPTS') if consts else None
    gateway_files = consts.get('GATEWAY_RELEASE_FILES') if consts else None

    units = []
    undetermined = []
    if isinstance(monitor_scripts, dict):
        for suffix in sorted(monitor_scripts):
            files = required_for_suffix(installer_path, suffix)
            if files is None:
                units.append({'suffix': suffix, 'state': 'UNDETERMINED',
                              'files': None, 'gaps': None})
                undetermined.append(suffix)
                continue
            gaps, gap_unknown = closure_gaps(root, files, index)
            units.append({
                'suffix': suffix,
                'state': 'READ',
                'files': list(files),
                'gaps': gaps,
                'undetermined_files': gap_unknown,
            })
    else:
        undetermined.append('（安装器的清单读不到）')

    # ⚠ **两份清单的差集**（⚠ ⚠ **它抓不到【两边一致地缺】** —— ⚠ 那要靠闭包）
    diff = {}
    if isinstance(gateway_files, (tuple, list)):
        gateway_set = set(gateway_files)
        manifest_set = set(manifest)
        diff = {
            'in_publisher_only': sorted(manifest_set - gateway_set),
            'in_installer_only': sorted(gateway_set - manifest_set),
        }

    summary = {
        'publisher_manifest_total': len(manifest),
        'installer_gateway_total': (len(gateway_files)
                                    if isinstance(gateway_files, (tuple, list))
                                    else None),
        'units_total': len(units),
        'units_read': len([u for u in units if u['state'] == 'READ']),
        'units_undetermined': len(undetermined),
        'unit_gaps_total': sum(len(u['gaps']) for u in units
                                if u['state'] == 'READ'),
        'units_with_gaps': sorted(u['suffix'] for u in units
                                  if u['state'] == 'READ' and u['gaps']),
        'publisher_writes_evidence': publisher_writes_evidence(publisher_path),
    }
    return {
        'provenance': provenance(),
        'audit': 'release_unit_audit',
        'root': str(root),
        'publisher_manifest': list(manifest),
        'installer_gateway_files': (list(gateway_files)
                                    if isinstance(gateway_files, (tuple, list))
                                    else None),
        'manifest_difference': diff or None,
        'units': units,
        'summary': summary,
    }


def render(data):
    lines = []
    s = data['summary']
    prov = data['provenance']
    lines.append('发布单元 ⇄ 依赖闭包 审计（§5.126）')
    lines.append('  测量时刻 %s ｜ 机器 %s' % (prov['measured_from'],
                                              prov['machine_node']))
    lines.append('  发布器那份清单 %d 个文件 ｜ 安装器 gateway 那份 %s 个' % (
        s['publisher_manifest_total'],
        s['installer_gateway_total'] if s['installer_gateway_total'] is not None
        else '⚠ 不可判'))
    lines.append('')
    lines.append('【两份清单的差集】')
    if not data['manifest_difference']:
        lines.append('  ⚠ 读不到 ⇒ 不可判')
    else:
        d = data['manifest_difference']
        lines.append('  · 只在发布器那份：%s' % (
            ', '.join(d['in_publisher_only']) or '（无）'))
        lines.append('  · 只在安装器那份：%s' % (
            ', '.join(d['in_installer_only']) or '（无）'))
        lines.append('  ⚠⚠⚥ **⚠ 差集干净 ≠ 清单够** —— ⚠ 两边【一致地缺】的，差集看不见')
    lines.append('')
    lines.append('【按安装单元的依赖闭包】')
    for unit in data['units']:
        if unit['state'] != 'READ':
            lines.append('  ⚠ %s ⇒ 不可判' % unit['suffix'])
            continue
        lines.append('  ── %s（清单 %d 个文件）' % (unit['suffix'],
                                                len(unit['files'])))
        if not unit['gaps']:
            lines.append('     ✅ 闭包完整')
        for gap in unit['gaps']:
            lines.append('     ⚠⚠⚥ %s 需要 %s' % (gap['importer'],
                                                gap['module']))
            lines.append('        仓内在：%s' % ', '.join(gap['repo_paths']))
    lines.append('')
    lines.append('【出处证明】')
    lines.append('  ⚠ 发布器会写 `%s` 吗：%s' % (
        EVIDENCE_FILENAME,
        '✅ 会' if s['publisher_writes_evidence'] is True
        else ('⚠ 不会' if s['publisher_writes_evidence'] is False
              else '⚠ 不可判')))
    lines.append('')
    lines.append('【结论】')
    lines.append('  ⚠ 有闭包缺口的单元：%s' % (
        ', '.join(s['units_with_gaps']) or '（无）'))
    lines.append('  ⇒ ⇒ ⚠ **清单对得上 ≠ 清单够**；⚠ 只有【闭包】那一层抓得住')
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='发布单元 ⇄ 依赖闭包 审计（只读，§5.126）')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    parser.add_argument('--root', default=str(ROOT), help='仓根（可注入）')
    parser.add_argument('--installer', default=None, help='安装器（可注入）')
    args = parser.parse_args(argv)

    data = audit(root=args.root, installer_path=args.installer)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
