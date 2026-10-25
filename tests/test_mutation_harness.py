#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""**§5.99：变异 harness 本身的合同测试** —— ⚠ **尺子必须有尺子量**。

⚠⚠⚥⚠▣⚠▣ **为什么要有这个文件** ——
⚠ **实测（§5.99）：仓里的 `scripts/mutation_harness.py`（上游 §5.96 收编）
每一层都直接崩**：

    NameError: name 'PROBE' is not defined

⚠ **根因**：⚠ **收编时把 `PROBE` 从【模块级】挪进了 `main()`** ⇒ ⇒ 成了局部变量
⇒ ⇒ ⚠ **而 `one_mutation()`（模块级函数）用的是 `rel or PROBE`** ⇒ ⇒ **全局里没这个名字**
⇒ ⇒ ⚠ **每一次变异都 NameError ⇒ 「175/175」没人能复现**。

⚠⚠⚥ **而它之所以能悄悄腐，是因为仓里没有任何一条判据盯着 harness 本身** ——
⇒ ⇒ ✅ **所以这个文件补四条**：
① **尺子的作用域体检**（⚠ **静态**）：⚠ **模块级函数不许引用未在模块级定义的名字**
② **尺子能跑**（⚠ **执行**）：⚠ **用一个最小夹具真跑一遍 `one_mutation()`**
③ **尺子的锚点体检**：⚠ **14 层 × 每个变异点的锚点都必须命中当前源码**
④ **尺子的登记自洽**：⚠ **每个层都要有探针路径 ＋ 都要有判据集合**

⚠⚠⚥⚠⚣ **两处「假绿」已在本文件堵死**（⚠ **它们都藏在「测法」里，不在「被测物」里**）——
⚠ **假绿 A**：⚠ **测试里给模块赋一个属性 ⇒ 会【凭空创建】那个全局**
⇒ ⇒ ⚠ **于是「模块级根本没声明 `PROBE`」这个事实被测试自己抹掉了** ⇒ ⇒ ⚠ **判据失效**
⇒ ⇒ ✅ **改用静态解析（①）看「模块级到底声明了什么」** ⇒ ⇒ **不靠赋值去「证明」声明**
⚠ **假绿 B**：⚠ **夹具的测试模块 import 不到 ⇒ 变异后是 ImportError 而不是断言失败**
⇒ ⇒ ⚠ **harness 照样报「CAUGHT」**（⚠ **§5.88 的「假抓住」同族**）⇒ ⇒ ✅ **先验基线必须全绿**
（⚠ **基线红 ⇒ 是夹具坏了，不是尺子抓到了**）⇒ ⇒ ✅ **再断言「是被哪条断言抓住的」**
"""
import ast
import builtins
import importlib.util
import io
import os
import shutil
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARNESS_PATH = os.path.join(ROOT, 'scripts', 'mutation_harness.py')


def load_harness():
    spec = importlib.util.spec_from_file_location('mutation_harness', HARNESS_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


H = load_harness()


def _module_scope_names(tree):
    """⚠ **模块级真正定义的名字** —— ⚠ **函数体里的不算**（那是局部的）。"""
    names = set()

    def walk_stmts(stmts):
        for st in stmts:
            if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.add(st.name)
            elif isinstance(st, ast.Assign):
                for tgt in st.targets:
                    for n in ast.walk(tgt):
                        if isinstance(n, ast.Name):
                            names.add(n.id)
            elif isinstance(st, ast.AnnAssign):
                if isinstance(st.target, ast.Name):
                    names.add(st.target.id)
            elif isinstance(st, ast.AugAssign):
                if isinstance(st.target, ast.Name):
                    names.add(st.target.id)
            elif isinstance(st, (ast.Import, ast.ImportFrom)):
                for a in st.names:
                    names.add((a.asname or a.name).split('.')[0])
            else:
                for field in ('body', 'orelse', 'finalbody', 'handlers'):
                    sub = getattr(st, field, None)
                    if isinstance(sub, list):
                        walk_stmts(sub)

    walk_stmts(tree.body)
    return names


def _function_local_names(fn):
    """⚠ **函数自己可见的局部名字**（含嵌套函数 ＋ 导入 ＋ 异常别名）。"""
    local = set()
    args = fn.args
    for a in list(getattr(args, 'posonlyargs', [])) + list(args.args) + list(args.kwonlyargs):
        local.add(a.arg)
    if args.vararg:
        local.add(args.vararg.arg)
    if args.kwarg:
        local.add(args.kwarg.arg)
    for node in ast.walk(fn):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            local.add(node.id)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            local.add(node.name)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            local.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for a in node.names:
                local.add((a.asname or a.name).split('.')[0])
    return local


class HarnessScopeContract(unittest.TestCase):
    """⚠ **尺子的作用域体检** —— ⚠ **§5.99 那道闸门**。"""

    def test_no_module_level_function_references_an_undefined_name(self):
        """⚠⚠⚥⚠▣⚠▣ **模块级函数不许引用未在模块级定义的名字**。

        ⚠⚠⚥ **这是 §5.99 的现场**：⚠ **`one_mutation()` 引用 `PROBE`**
        ⇒ ⇒ ⚠ **而 `PROBE` 只在 `main()` 里被【局部赋值】** ⇒ ⇒ ⚠ **模块级没有它**
        ⇒ ⇒ ⚠ **运行时 NameError ⇒ 每一层都崩**。

        ⚠ **判据形状**：⚠ **静态解析生产那一份源码**（⚠ **推广规则第二百零九版：
        判据要【执行】生产那一份，不许测文本** —— ⚠ **这里是「解析生产那一份」**）
        ⇒ ⇒ **不许用「给模块赋个属性」来「证明」它声明过**（⚠ **那会凭空创建那个全局**
        ⇒ ⇒ ⚠ **假绿 A**：⚠ **判据自己把 bug 抹掉了**）。

        ⚠ **顺带查另一条同族的病**：⚠ **函数里写了 `global X`，但 `X` 在模块级不存在**
        ⇒ ⇒ ⚠ **那是「声明了 global 却从来没定义」** ⇒ ⇒ ⚠ **运行时一样 NameError**。
        """
        with io.open(HARNESS_PATH, encoding='utf-8') as fh:
            tree = ast.parse(fh.read(), filename=HARNESS_PATH)
        module_names = _module_scope_names(tree)
        problems = []
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            local = _function_local_names(node)
            declared_global = set()
            for sub in ast.walk(node):
                if isinstance(sub, ast.Global):
                    declared_global.update(sub.names)
                    for gname in sub.names:
                        if gname not in module_names:
                            problems.append(
                                '%s：`global %s` 但模块级没有这个名字'
                                % (node.name, gname))
            for sub in ast.walk(node):
                if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load):
                    name = sub.id
                    if name in local or name in module_names:
                        continue
                    if name in declared_global:
                        # ⚠ **上面那条已经单独报过了** ⇒ 这里不重复
                        continue
                    if hasattr(builtins, name):
                        continue
                    problems.append('%s：引用了未在模块级定义的名字 `%s`'
                                    % (node.name, name))
        self.assertEqual(
            problems, [],
            '⚠⚠⚥ **模块级函数引用了不存在的全局 ⇒ 运行时 NameError**'
            '（⚠ **§5.99 的现场：`one_mutation()` 读 `PROBE` ⇒ 每层都崩**）'
            '\n' + '\n'.join(problems[:20]))

    def test_one_mutation_runs_end_to_end_on_a_minimal_fixture(self):
        """⚠⚠⚥⚠▣⚠▣ **尺子能跑** —— ⚠ **§5.99 的现场不许再发生**。

        ⚠ **判据形状**：⚠ **用一个最小夹具真跑一遍 `one_mutation()`**
        （⚠ **不许测文本** —— ⚠ **推广规则第二百零九版**）⇒ ⇒
        ⚠ **夹具里放一个探针文件 ＋ 一条会在变异后失败的断言** ⇒ ⇒
        ⚠ **跑出来的 verdict 必须是「抓住了」**。

        ⚠⚠⚥ **两道防假绿的门**（⚠ **都写在下面，顺序不能换**）——
        ① **基线必须先全绿**（⚠ **红基线 ⇒ 是夹具坏了，不是尺子抓到了**；
        ⚠ **⚠ 这条专门堵「ImportError 冒充断言失败」** —— ⚠ **§5.88 的「假抓住」同族**）
        ② **必须说清是被哪条断言抓住的**（⚠ **推广规则第二百五十四版**）——
        ⚠ **只断言「verdict == CAUGHT」不够**：⚠ **夹具 import 不到也会 CAUGHT**
        """
        work = tempfile.mkdtemp(prefix='harness-scope-')
        try:
            os.makedirs(os.path.join(work, 'tests'))
            with io.open(os.path.join(work, 'x_probe.py'), 'w',
                         encoding='utf-8') as fh:
                fh.write('VALUE = "ORIGINAL"\n')
            with io.open(os.path.join(work, 'tests', 'test_x_probe.py'), 'w',
                         encoding='utf-8') as fh:
                fh.write(
                    'import unittest\n'
                    'import x_probe\n\n'
                    'class T(unittest.TestCase):\n'
                    '    def test_value(self):\n'
                    '        self.assertEqual(x_probe.VALUE, "ORIGINAL")\n')
            # ⚠ **① 基线必须先全绿** —— ⚠ **不许用「变异后红」冒充「尺子抓到了」**
            rc, out = H.run_guards(work, ['tests.test_x_probe'])
            self.assertEqual(
                rc, 0,
                '⚠⚠⚥ **夹具的基线不绿 ⇒ 是夹具坏了，不是尺子抓到了**'
                '（⚠ **ImportError 冒充断言失败 ⇒ 假抓住**）\n' + out[-2000:])
            # ⚠ **② 跑真正的变异** —— ⚠ **不许给模块凭空赋 `PROBE`**
            #    （⚠ **那会创建那个全局 ⇒ 把「模块级没声明」这个事实抹掉 ⇒ 假绿 A**）
            old_src, old_target = H.SRC, H.TARGET
            old_probe, old_guards = H.PROBE, H.ACTIVE_GUARDS
            old_map_entry = H.PROBE_MAP.get(old_target)
            try:
                H.SRC = work
                H.TARGET = 'render'
                H.PROBE_MAP[H.TARGET] = 'x_probe.py'
                H.ACTIVE_GUARDS = ['tests.test_x_probe']
                name, verdict, failed = H.one_mutation(
                    'T00_scope', 'ORIGINAL', 'MUTATED')
            finally:
                H.SRC, H.TARGET = old_src, old_target
                H.PROBE, H.ACTIVE_GUARDS = old_probe, old_guards
                if old_map_entry is None:
                    H.PROBE_MAP.pop(H.TARGET, None)
                else:
                    H.PROBE_MAP[H.TARGET] = old_map_entry
            self.assertEqual(
                verdict, 'CAUGHT',
                '⚠⚠⚥ **变异没有被判据抓住 ⇒ 尺子的链路断了**'
                '（⚠ **§5.99 的现场：NameError ⇒ 每层都崩**）')
            self.assertEqual(
                failed[:1], ['test_value'],
                '⚠⚠⚥ **必须说清是被哪条断言抓住的**（⚠ **推广规则第二百五十四版**）'
                '（⚠ **不是断言失败 ⇒ 是别的错 ⇒ 假抓住**）')
        finally:
            shutil.rmtree(work, ignore_errors=True)


class HarnessAnchorTests(unittest.TestCase):
    """⚠ **尺子的锚点体检** —— ⚠ **每个变异点的锚点都必须命中当前源码**（§5.99）。"""

    def test_every_mutation_point_anchor_hits_the_current_source(self):
        """⚠⚠⚥⚠▣⚠▣ **「点失效」是静默的** —— ⚠ **必须有一条判据盯着它**。

        ⚠ **判据的形状**（§5.84 实测踩过的坑）：
        ⚠ **单点形态的 old 必须命中【恰好 1 次】** ——
        ⚠ **命中 0 ⇒ 点失效（该层会报 POINT_COUNT）**；
        ⚠ **命中 >1 ⇒ 选点不唯一（改一处会连带改另一处 ⇒ 变异不是它想变异的东西）**。
        ⚠ **多锚点形态**：⚠ **每一对 old 都要命中 ≥1 次**（⚠ **「撤一处」在两路声明下是等价变异**）。

        ⚠ **这条判据是【尺子的体检】** ⇒ ⇒ **目标源码演进而锚点没跟上 ⇒ CI 红**
        ⇒ ⇒ ✅ **与 `AGENTS.md` 的登记一致**（「目标源码演进时必须同步更新对应层锚点」）。
        """
        problems = []
        checked = 0
        for layer, muts in sorted(H.MUTS_MAP.items()):
            default_rel = H.PROBE_MAP[layer]
            for name in sorted(muts):
                spec = muts[name]
                old, new = spec[0], spec[1]
                rel = spec[2] if len(spec) > 2 else default_rel
                path = os.path.join(ROOT, rel)
                if not os.path.exists(path):
                    problems.append('%s/%s：目标文件不存在 %s' % (layer, name, rel))
                    continue
                with io.open(path, encoding='utf-8') as fh:
                    src = fh.read()
                checked += 1
                if isinstance(old, (list, tuple)):
                    for i, (o, _n) in enumerate(old):
                        c = src.count(o)
                        if c < 1:
                            problems.append('%s/%s 第 %d 对锚点命中 %d 处（点失效）'
                                            % (layer, name, i + 1, c))
                else:
                    c = src.count(old)
                    if c != 1:
                        problems.append('%s/%s 锚点命中 %d 处（≠1 ⇒ 点失效或不唯一）'
                                        % (layer, name, c))
        self.assertEqual(problems, [],
                         '⚠⚠⚥ **变异点的锚点选不中了 ⇒ 该层会报 POINT_COUNT ⇒ 变异没生效**'
                         '\n' + '\n'.join(problems[:20]))
        self.assertGreater(checked, 100,
                           '⚠ **突变点太少 ⇒ 体检本身失效了**（⚠ **别让体检变成空转**）')

    def test_every_layer_declares_its_probe_path(self):
        """⚠ **每一层都要说清它变异哪个文件** —— ⚠ **不然 `rel` 为空 ⇒ 变异落空**。"""
        missing = [layer for layer in H.MUTS_MAP
                   if layer not in H.PROBE_MAP]
        self.assertEqual(missing, [],
                         '⚠ **这些层没有登记 `PROBE_MAP` ⇒ 变异不知道往哪落**')

    def test_the_harness_declares_every_layer_it_advertises(self):
        """⚠ **尺子不能只做它会做的** —— ⚠ **每个登记的层都要有判据集合**。"""
        missing = [layer for layer in H.MUTS_MAP if layer not in H.GUARDS]
        self.assertEqual(missing, [],
                         '⚠ **这些层没有判据集合 ⇒ 变异无从判红**')


if __name__ == '__main__':
    unittest.main()
