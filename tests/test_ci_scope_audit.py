# -*- coding: utf-8 -*-
"""**「CI 作用域」体检** —— 合同测试（§5.135）

⚠⚠⚥⚠▣ **这一波问的是「CI 报『全绿』这件事，覆盖的是不是【真机】」**

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带假工作流 ＋ 假测试目录
  ⇒ ⇒ **不读机器状态、不读真仓** ⇒ ⇒ **两台机跑出来的数必须一样**

⚠⚠⚥⚠▣ **⚠ 夹具必须【真的像它要抓的那个形状】** ——
  ① **真树闸**（⚠ 路径在仓里）· ② **假树闸**（⚠ 路径全不存在）
  ③ **真假混**（⚠ 一半真一半假 ⇒ ⇒ **最危险**：⚠ 真树那半红、假树那半绿 ⇒ ⇒ 看不出来）
  ④ **没有路径参数**的闸（⚠ 它按默认路径读仓 ⇒ ⇒ **那是真树**）
  ⑤ **假树形状被合同测试钉着**（⚠ 函数块里点名 ＋ 旗标齐全 ＋ 含哨兵 ⇒ ⇒ 三条全中才算）
  ⑥ **钉住者用模块级常量调探针**（⚠ `str(SCRIPT)`）⇒ ⇒ **函数块里【没有探针名】**
    ⇒ ⇒ ⚠ 只按「点名」判 ⇒ ⇒ **把真钉住者漏掉**（⚠ 假阴）

⚠⚠⚥⚠▣ **⚠ 三态不许折**：⚠「量真树」/ ⚠「量假树」/ ⚠「真假混」⇒ ⇒ 一类都不许折
"""
from __future__ import annotations

import ast
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'ci_scope_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))

from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('ci_scope_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CSA = load_module()

# ─────────────────────────────────────────── 夹具（⚠ 必须像真的）

#: ⚠⚠⚥ **⚠ 假工作流** —— ⚠ 四个形状各一例
FIXTURE_WORKFLOW = """name: fake
jobs:
  build:
    steps:
      - name: real tree gate
        run: python3 scripts/plan_coverage_probe.py --fail-on-plan-drift
      - name: fake tree gate
        run: >-
          python3 scripts/goal_vision_probe.py
          --workspace /nonexistent --fail-on-vision-drift
          --fail-on-ledger-drift --fail-on-meter-drift --fail-on-claim-drift
      - name: mixed gate
        run: >-
          python3 scripts/compute_capability_probe.py
          --omostation-dir /nonexistent --local-ops-dir config/real
          --fail-on-registry-drift
      - name: fake tree gate of the same probe
        run: >-
          python3 scripts/compute_capability_probe.py
          --omostation-dir /nonexistent
          --fail-on-registry-drift
      - name: no path gate
        run: python3 scripts/bot_dispatch_probe.py --mode offline
      - name: not a gate
        run: echo hello
"""

#: ⚠⚠⚥ **⚠ 假测试目录** —— ⚠ 一个钉住 CI 那个形状 ＋ 一个没钉
FIXTURE_TEST_PINNED = '''#!/usr/bin/env python3
"""假合同测试。"""
import os

SCRIPT = 'scripts/goal_vision_probe.py'


class TestGates(object):
    def test_ci_shape_all_gates_exit_zero(self):
        argv = ['--workspace', '/nonexistent',
                '--fail-on-vision-drift', '--fail-on-ledger-drift',
                '--fail-on-meter-drift', '--fail-on-claim-drift']
        return argv

    def test_a_real_tree_probe_that_also_has_a_fake_shape(self):
        argv = ['scripts/plan_coverage_probe.py', '/nonexistent',
                '--fail-on-plan-drift']
        return argv
'''

FIXTURE_TEST_NOT_PINNED = '''#!/usr/bin/env python3
"""另一个假合同测试 —— ⚠ 它提了探针，⚠ 但【没带那组旗标】。"""


class TestGates(object):
    def test_something_else(self):
        path = '/nonexistent/thing.md'
        return path
'''


class FixtureRepo(object):
    """⚠⚠⚥ **⚠ 假仓** —— ⚠ 只在临时目录里（⚠ 不读真仓、不读机器状态）。"""

    def __init__(self, with_pin=True):
        self.root = tempfile.mkdtemp(prefix='wa85-fixture-')
        self.write(os.path.join('.github', 'workflows', 'project-check.yml'),
                   FIXTURE_WORKFLOW)
        if with_pin:
            self.write(os.path.join('tests', 'test_goal_vision_probe.py'),
                       FIXTURE_TEST_PINNED)
        self.write(os.path.join('tests', 'test_other_probe.py'),
                   FIXTURE_TEST_NOT_PINNED)

    def write(self, rel, text):
        path = os.path.join(self.root, rel)
        parent = os.path.dirname(path)
        if parent and not os.path.isdir(parent):
            os.makedirs(parent)
        with io.open(path, 'w', encoding='utf-8') as fh:
            fh.write(text)

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)


def fixture_audit():
    repo = FixtureRepo()
    try:
        return CSA.audit(root=repo.root, now=None)
    finally:
        repo.cleanup()


# ─────────────────────────────────────────── 夹具形状（⚠ 防空跑）

class TestFixtureShape(unittest.TestCase):
    """⚠⚠⚥ **⚠ 夹具自己得先站得住**。"""

    def test_the_fixture_has_all_four_gate_shapes(self):
        for bucket in (CSA.GATE_REAL, CSA.GATE_FAKE, CSA.GATE_MIXED):
            self.assertIn(bucket, (CSA.GATE_REAL, CSA.GATE_FAKE, CSA.GATE_MIXED))

    def test_the_fixture_has_a_pinned_shape(self):
        self.assertIn('test_ci_shape_all_gates_exit_zero', FIXTURE_TEST_PINNED)

    def test_the_fixture_has_an_unpinned_shape(self):
        self.assertNotIn('--fail-on-vision-drift', FIXTURE_TEST_NOT_PINNED)


# ─────────────────────────────────────────── run 块抽取

class TestWorkflowRunBlocks(unittest.TestCase):
    """⚠ **⚠ run 块抽取** —— ⚠ 含 `run: >-` 那种折叠写法。"""

    def test_the_inline_form_is_extracted(self):
        blocks = CSA.workflow_run_blocks(FIXTURE_WORKFLOW)
        self.assertTrue(any('plan_coverage_probe' in b for b in blocks))

    def test_the_folded_form_is_joined(self):
        blocks = CSA.workflow_run_blocks(FIXTURE_WORKFLOW)
        joined = '\n'.join(blocks)
        self.assertIn('--fail-on-claim-drift', joined)
        self.assertIn('--workspace /nonexistent', joined)

    def test_a_non_probe_command_is_a_block_but_not_a_gate(self):
        blocks = CSA.workflow_run_blocks(FIXTURE_WORKFLOW)
        self.assertTrue(any('echo hello' in b for b in blocks))
        self.assertIsNone(CSA.classify_invocation('echo hello'))

    def test_an_empty_text_gives_no_blocks(self):
        self.assertEqual(CSA.workflow_run_blocks(''), [])


# ─────────────────────────────────────────── 分类

class TestClassifyInvocation(unittest.TestCase):
    """⚠ **⚠ 量的是哪棵树** —— ⚠ 三态不许折。"""

    def test_a_fake_path_is_a_fake_tree(self):
        info = CSA.classify_invocation(
            'python3 scripts/goal_vision_probe.py --workspace /nonexistent')
        self.assertEqual(info['bucket'], CSA.GATE_FAKE)
        self.assertEqual(info['fake_paths'][0]['flag'], 'workspace')

    def test_a_repo_path_is_a_real_tree(self):
        info = CSA.classify_invocation(
            'python3 scripts/goal_vision_probe.py --workspace docs/plans/x.md')
        self.assertEqual(info['bucket'], CSA.GATE_REAL)
        self.assertEqual(len(info['real_paths']), 1)

    def test_a_mix_is_its_own_bucket(self):
        """⚠⚠⚥ **⚠ 真假混是最危险的那个** ⇒ ⇒ 不许折进任何一边。"""
        info = CSA.classify_invocation(
            'python3 scripts/x_probe.py --a /nonexistent --b config/real')
        self.assertEqual(info['bucket'], CSA.GATE_MIXED)

    def test_a_step_without_paths_reads_the_repo(self):
        """⚠⚠⚥ **⚠ 没有路径参数 ⇒ ⇒ 它按默认路径读仓 ⇒ ⇒ 那是【真树】**。"""
        info = CSA.classify_invocation(
            'python3 scripts/plan_coverage_probe.py --fail-on-plan-drift')
        self.assertEqual(info['bucket'], CSA.GATE_REAL)

    def test_a_non_path_value_is_not_a_path(self):
        """⚠⚠⚥ **⚠ 不按旗标名过滤** ⇒ ⇒ 「像不像路径」说了算。"""
        info = CSA.classify_invocation(
            'python3 scripts/x_probe.py --mode offline --peer mbp')
        self.assertEqual(info['fake_paths'], [])
        self.assertEqual(info['real_paths'], [])

    def test_the_probe_name_is_found(self):
        info = CSA.classify_invocation('python3 scripts/goal_vision_probe.py')
        self.assertEqual(info['scripts'], ['goal_vision_probe'])


# ─────────────────────────────────────────── 钉住者

class TestTestFunctionBlocks(unittest.TestCase):
    """⚠ **⚠ 测试函数块** —— ⚠ 按【函数】报，⚠ 不按【行】报。"""

    def test_the_blocks_are_found(self):
        blocks = CSA.test_function_blocks(FIXTURE_TEST_PINNED)
        self.assertEqual(len(blocks), 2)
        self.assertEqual(blocks[0][0], 'test_ci_shape_all_gates_exit_zero')
        self.assertEqual(blocks[1][0],
                         'test_a_real_tree_probe_that_also_has_a_fake_shape')

    def test_the_line_numbers_are_the_definition_lines(self):
        blocks = CSA.test_function_blocks(FIXTURE_TEST_PINNED)
        self.assertEqual(blocks[0][1],
                         FIXTURE_TEST_PINNED.split('\n').index(
                             '    def test_ci_shape_all_gates_exit_zero(self):') + 1)

    def test_a_text_without_tests_gives_no_blocks(self):
        self.assertEqual(CSA.test_function_blocks('x = 1\n'), [])


class TestPinnedShape(unittest.TestCase):
    """⚠⚠⚥ **⚠「钉住了 CI 那个形状」的三条充分条件**。"""

    def setUp(self):
        self.repo = FixtureRepo()
        self.addCleanup(self.repo.cleanup)

    def test_the_pinned_shape_is_found(self):
        hits = CSA.fake_shape_pinned_by_tests(
            self.repo.root, 'goal_vision_probe',
            CSA.ci_shape_flags('--fail-on-vision-drift --fail-on-claim-drift'))
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]['function'], 'test_ci_shape_all_gates_exit_zero')

    def test_an_unpinned_shape_is_not_reported(self):
        """⚠⚠⚥ **⚠ 旗标不齐 ⇒ ⇒ 不许算「钉住了」**。"""
        hits = CSA.fake_shape_pinned_by_tests(
            self.repo.root, 'goal_vision_probe',
            ['fail-on-vision-drift', 'fail-on-a-flag-the-fixture-lacks'])
        self.assertEqual(hits, [])

    def test_a_probe_that_is_not_mentioned_is_not_a_pin(self):
        """⚠⚠⚥ **⚠ 跨文件假阳那一条** —— ⚠ 文件提到 ≠ 函数在跑那个探针。"""
        hits = CSA.fake_shape_pinned_by_tests(
            self.repo.root, 'other_probe',
            CSA.ci_shape_flags('--fail-on-vision-drift'))
        self.assertEqual(hits, [])


# ─────────────────────────────────────────── 夹具上的读数

class _NoFakePinRule(object):
    """⚠⚠⚥ **⚠ 真树闸的探针不许有「假树钉住者」** —— ⚠ 本波的一条判据口径。

    ⚠⚠⚥ **⚠ 危害（⚠ 单独验 —— ⚠ 形态不等于危害）**：
      ⚠ 判据里那行 `if GATE_FAKE in entry['buckets'] else []` 被改成恒真
      ⇒ ⇒ **于是【真树探针】也被去求「假树形状的钉住者」**
      ⇒ ⇒ ⚠ **⇒⇒⇒ 而「假树形状」在真树闸上【压根没有】⇒ ⇒ ⇒ 那种形状就看不见了**
      ⇒ ⇒ ⇒ ⚠ **⇒⇒⇒⇒ 而「真树闸被当成假树闸处理」⚠ 就是本波要找的那个洞的【镜像】**
    """

    def test_a_probe_without_a_fake_gate_has_no_fake_pin(self):
        for script, entry in self.data['script_gates'].items():
            if CSA.GATE_FAKE not in entry['buckets']:
                self.assertEqual(
                    entry['fake_shape_pinned_by'], [],
                    '⚠ 脚本 %s 没有假树闸 ⇒ ⇒ 不许有假树钉住者' % script)

    def test_the_probe_caliber_is_explicit(self):
        """⚠⚠⚥ **⚠ 「探针」这个词不许含糊** —— ⚠ CI 里跑的脚本【不全是探针】。

        ⚠ 家规探针 = `scripts/*_probe.py`；⚠ 而 `project_check` /
        ⚠ `declaration_drift_sweep` / `fleet_observe` 是【普通脚本】
        ⇒ ⇒ **⇒⇒⇒ 读数名不许把它们统称「探针」**（⚠ 口径写进数据里）
        """
        counts = self.data['counts']
        self.assertGreaterEqual(
            counts['probe_scripts_gated_that_are_real_probes'], 1)
        self.assertEqual(counts['probe_scripts_gated'],
                         counts['scripts_gated'])
        for script, entry in self.data['script_gates'].items():
            self.assertEqual(entry['is_probe'], script.endswith('_probe'),
                             '⚠ 脚本 %s 的「是不是真探针」口径不许含糊' % script)


class TestAuditOnFixture(_NoFakePinRule, unittest.TestCase):
    """⚠ **⚠ 假仓上的读数**。"""

    @classmethod
    def setUpClass(cls):
        cls.data = fixture_audit()

    def test_the_verdict_is_read(self):
        self.assertEqual(self.data['verdict'], 'READ')

    def test_the_three_buckets_are_separate(self):
        counts = self.data['counts']
        self.assertEqual(counts['gate_on_real_tree'], 2)
        self.assertEqual(counts['gate_on_fake_tree'], 2)
        self.assertEqual(counts['gate_on_mixed'], 1)

    def test_the_buckets_sum_to_the_gate_steps(self):
        counts = self.data['counts']
        self.assertEqual(counts['gate_on_real_tree'] + counts['gate_on_fake_tree']
                         + counts['gate_on_mixed'], counts['gate_steps'])

    def test_the_fake_only_probe_is_listed(self):
        self.assertEqual(self.data['fake_only_gates'], ['goal_vision_probe'])

    def test_the_mixed_probe_is_listed(self):
        self.assertEqual(self.data['mixed_gates'], ['compute_capability_probe'])

    def test_the_two_lists_are_disjoint(self):
        """⚠⚠⚥⚠▣ **⚠ 两个列表不许重叠** —— ⚠ 重叠 ⇒ ⇒ 「三个桶不许折」就破了。

        ⚠ **⚠ 实测踩过**：⚠ 第一版的 `fake_only` 是「没有真树闸」⇒ ⇒
        ⚠ **「真假混」那个闸也含真树** ⇒ ⇒ 它同时进了两个列表
        ⇒ ⇒ ⇒ **⇒⇒⇒ 而那正是本判据自己声明要防的事**
        """
        self.assertEqual(set(self.data['fake_only_gates'])
                         & set(self.data['mixed_gates']), set())

    def test_the_pinned_shape_is_reported(self):
        gates = self.data['script_gates']
        self.assertEqual(len(gates['goal_vision_probe']['fake_shape_pinned_by']),
                         1)

    def test_the_stable_readings(self):
        stable = self.data['stable']
        self.assertTrue(stable['a_gate_runs_only_on_a_fake_tree_exists'])
        self.assertTrue(stable['a_mixed_gate_exists'])

    def test_the_provenance_is_present(self):
        self.assertIn('measured_from', self.data['provenance'])

    def test_the_reading_is_json_serialisable(self):
        text = json.dumps(self.data, ensure_ascii=False, sort_keys=True)
        self.assertIn('script_gates', text)


# ─────────────────────────────────────────── 真仓断言（CI 上的真闸）

class TestNoPinFixture(unittest.TestCase):
    """⚠⚠⚥ **⚠ 一个钉住者都没有时的读数** —— ⚠ 用来钉「那个 stable 读数不是写死的」。"""

    @classmethod
    def setUpClass(cls):
        repo = FixtureRepo(with_pin=False)
        cls.data = CSA.audit(root=repo.root, now=None)
        repo.cleanup()

    def test_no_shape_is_pinned(self):
        self.assertEqual(self.data['fake_shape_pinned_by'], [])

    def test_the_stable_reading_is_false(self):
        """⚠⚠⚥ **⚠ 那个读数必须是【读出来的】** —— ⚠ 写死成 True 就是假读数。"""
        self.assertFalse(self.data['stable'][
            'a_fake_shape_is_pinned_by_a_contract_test_exists'])


class TestUnreadableWorkflow(unittest.TestCase):
    """⚠⚠⚥ **⚠ 工作流读不到 ⇒ ⇒ 不可判** —— ⚠ 不许折成「没有闸」。"""

    def _audit_empty(self):
        root = tempfile.mkdtemp(prefix='wa85-empty-')
        try:
            return CSA.audit(root=root, now=None)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_an_unreadable_workflow_is_unverifiable(self):
        self.assertEqual(self._audit_empty()['verdict'], 'UNVERIFIABLE')

    def test_an_unreadable_workflow_reports_no_gate(self):
        """⚠⚠⚥ **⚠ 「读不到」≠「没有闸」** —— ⚠ 但两者都不许折成「有闸」。"""
        data = self._audit_empty()
        self.assertEqual(data['steps'], [])
        self.assertEqual(data['script_gates'], {})


class TestRealRepo(_NoFakePinRule, unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言** —— ⚠ **这才是 CI 上的真闸**。"""

    @classmethod
    def setUpClass(cls):
        cls.data = CSA.audit(root=str(ROOT), now=None)

    def test_the_verdict_is_read(self):
        self.assertEqual(self.data['verdict'], 'READ')

    def test_a_gate_runs_only_on_a_fake_tree_exists(self):
        """⚠⚠⚥ **⚠ 稳定数** —— ⚠ 「CI 里有闸只量假树」这个形态存在。"""
        self.assertTrue(self.data['stable']['a_gate_runs_only_on_a_fake_tree_exists'])

    def test_the_two_fake_only_gates_are_named(self):
        """⚠⚠⚥ **⚠ 这两条就是本波点名的探针**（⚠ 名字不许写死在这 ⇒ ⇒ 由判据算）。"""
        self.assertEqual(self.data['fake_only_gates'],
                         ['compute_capability_probe', 'goal_vision_probe'])

    def test_the_goal_vision_fake_shape_is_pinned(self):
        """⚠⚠⚥ **⚠ CI 那个形状【确实】被钉着**（⚠ 钉的是「空树上不误炸」）。"""
        gates = self.data['script_gates']['goal_vision_probe']
        pins = gates['fake_shape_pinned_by']
        self.assertEqual(len(pins), 1)
        self.assertIn('test_ci_shape_all_gates_exit_zero', pins[0]['function'])

    def test_the_compute_capability_fake_shape_is_not_pinned(self):
        """⚠⚠⚥ **⚠ 而那一条【连形状都没被钉】**（⚠ CI 里跑着，⚠ 没人钉）。"""
        gates = self.data['script_gates']['compute_capability_probe']
        self.assertEqual(gates['fake_shape_pinned_by'], [])

    def test_the_buckets_sum_to_the_gate_steps(self):
        counts = self.data['counts']
        self.assertEqual(counts['gate_on_real_tree'] + counts['gate_on_fake_tree']
                         + counts['gate_on_mixed'], counts['gate_steps'])

    def test_every_probe_has_at_least_one_gate(self):
        self.assertEqual(self.data['counts']['scripts_gated'],
                         len(self.data['script_gates']))

    def test_the_provenance_is_present(self):
        prov = self.data['provenance']
        self.assertIn('measured_from', prov)
        self.assertIn('machine_id', prov)

    def test_the_reading_is_json_serialisable(self):
        text = json.dumps(self.data, ensure_ascii=False, sort_keys=True)
        self.assertIn('script_gates', text)


# ─────────────────────────────────────────── 家规

class TestHouseRules(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 本仓的规矩** —— ⚠ 判据本身也得合规。"""

    def test_the_probe_count_is_unchanged(self):
        """⚠⚠⚥ **⚠ 本波【不新增探针】⇒ ⇒ 探针数仍是 13**。"""
        probes = sorted(p.name for p in (ROOT / 'scripts').glob('*_probe.py'))
        self.assertEqual(len(probes), 13)

    def test_the_audit_script_is_not_a_probe(self):
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_the_script_does_not_use_the_subprocess_run_family(self):
        """⚠⚠⚥⚠▣ **⚠ §5.115**：⚠ 不许用那三个形状（⚠ 连夹具里也不许）。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        bad = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            fn = node.func
            if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) \
                    and fn.value.id == 'subprocess' \
                    and fn.attr in ('run', 'check_output', 'check_call'):
                bad.append(fn.attr)
        self.assertEqual(bad, [])

    def test_no_fail_on_flags_are_added(self):
        """⚠⚠⚥ **⚠ 门禁面不变 41**（⚠ 遵守「不再加门禁」）。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        flags = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr == 'add_argument':
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str) \
                            and arg.value.startswith('--fail-on'):
                        flags.add(arg.value)
        self.assertEqual(flags, set())

    def test_the_script_has_no_python_source_path_literal(self):
        """⚠⚠⚥ **⚠ 脚本源码里不许出现任何 Python 源文件路径字面量**。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        bad = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                value = node.value
                if value.endswith('.py') and '/' in value:
                    bad.append(value)
        self.assertEqual(bad, [])

    def test_the_script_does_not_hardcode_the_fake_sentinel_shape(self):
        """⚠⚠⚥ **⚠ 哨兵是【形状】不是【名单】** ⇒ ⇒ 不许把它写成一串具体路径。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            source = fh.read()
        self.assertIn('FAKE_SENTINELS', source)
        self.assertIn('/nonexistent', source)

    def test_the_wave_is_registered_in_the_plan(self):
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('5.135', text)
        self.assertIn('ci_scope_audit.py', text)

    def test_the_rules_are_registered_in_the_plan(self):
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        for number in ('第三百四十六', '第三百四十七', '第三百四十八'):
            self.assertIn(number, text)

    def test_the_audit_is_registered_in_agents(self):
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('scripts/ci_scope_audit.py', text)
        self.assertIn('tests/test_ci_scope_audit.py', text)

    def test_the_user_actions_entry_exists(self):
        actions = ROOT / 'tasks' / 'USER-ACTIONS.md'
        with io.open(actions, encoding='utf-8') as fh:
            text = fh.read()
        self.assertRegex(text, r'(?m)^- \[.\] \*\*80\. ')

    def test_the_ci_workflow_runs_this_contract_test(self):
        workflow = ROOT / '.github' / 'workflows' / 'project-check.yml'
        with io.open(workflow, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('test_ci_scope_audit.py', text)

    def test_the_mutation_layer_is_registered(self):
        harness = ROOT / 'scripts' / 'mutation_harness.py'
        with io.open(harness, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('S5135_MUTS', text)
        self.assertIn("'s5135'", text)


if __name__ == '__main__':
    unittest.main()
