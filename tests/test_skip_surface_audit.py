# -*- coding: utf-8 -*-
"""**「断言可达性」体检** —— 合同测试（§5.151）

⚠⚠⚥⚠▣ **主题**：⚠ **CI 的真闸是合同测试** ⇒ ⇒ 而【合同测试在 CI 上到底跑了多少条断言】
⚠ **从来没被查过** ⇒ ⇒ ⇒ **「CI 全绿」是一个【分母不明】的绿**

⚠⚠⚥⚠▣ **与 §5.136 的分工**（⚠ 两个不同的问题 ⇒ ⇒ 不许折）——
⚠ §5.136 问的是 CI 里**脚本步骤**有没有判红面；⚠ **本波问的是【合同测试的断言跑到过没有】**

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带假 `tests/` ＋ 假工作流 ⇒ ⇒ **两台机跑出来的数必须一样**

⚠⚠⚥⚠▣ **⚠ 夹具必须【真的像它要抓的那个形状】** ——
① **直接写** `@unittest.skipUnless(cond, reason)`
② **别名式** `@requires_yaml`（⚠ `requires_yaml = unittest.skipUnless(cond, reason)`）
③ **`os.environ.get('X')`**（⚠ 无默认值 ⇒ **必须**有）
④ **`os.environ.get('X', 默认)`**（⚠ 有默认值 ⇒ **不**必须）
⑤ **`os.environ['X']`**（⚠ 下标式 ⇒ **必须**有）
⑥ **版本门槛**（⚠ `sys.version_info`）
⑦ **条件里藏名字**（⚠ `A and B` ⇒ ⇒ 环境变量在 `B` 后面 ⇒ ⇒ **不解析就看不见**）
⑧ **CI 工作流里显式设了 `env:`** ⇒ ⇒ 那个面就可达
"""
from __future__ import annotations

import ast
import io
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from _skip_surface import (  # noqa: E402  —— 扫描逻辑唯一真源
    ci_env_vars,
    classify_faces,
    runner_python_requirement,
    scan_faces,
)


#: ⚠⚠⚥⚠▣ **⚠ 已登记的 skip 面**（⚠ **按模块登记面数** ⇒ ⇒ **新增一个面 ⇒ CI 红 ⇒ 必须先登记**）
#: ⚠ **登记的是【面数】而不是【每一条】** ⇒ ⇒ **代价要说清**：
#: ⚠ **一条被替换成另一条 ⇒ 面数不变 ⇒ ⇒ 抓不到** ⇒ ⇒ **这个登记只保证「面数」与「可达性」不漂**
KNOWN_SKIP_SURFACE = {
    'tests/test_agents_md_contracts.py': 1,
    'tests/test_card_records_probe.py': 4,
    'tests/test_compute_capability_probe.py': 7,
    'tests/test_curation_candidates_probe.py': 2,
    'tests/test_declaration_drift_sweep.py': 1,
    'tests/test_goal_vision_probe.py': 16,
    'tests/test_memory_layer_probe.py': 4,
    'tests/test_memory_secret_scan.py': 1,
    'tests/test_scene_card_document.py': 1,
    'tests/test_studio_native_benchmark.py': 2,
}

#: ⚠ **本波的靶心**：⚠ 那 6 条 native fixture 断言
NATIVE_FACE_KEY = 'tests/test_studio_native_benchmark.py::NativeFixtures'
NATIVE_ENV_VAR = 'STUDIO_BENCH_WORKSPACE'


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with io.open(str(path), 'w', encoding='utf-8') as fh:
        fh.write(text)
    return path


FIXTURE_TESTS = '''import os
import sys
import unittest

HAS_ENV = os.environ.get('FIXTURE_ENV')
HAS_DEFAULT = os.environ.get('FIXTURE_DEFAULTED', 'fallback')
HAS_SUBSCRIPT = os.environ['FIXTURE_SUBSCRIPT']
PY_GE = sys.version_info >= (3, 11)
ALIASED = os.environ.get('FIXTURE_ALIASED')
requires_yaml = unittest.skipUnless(HAS_DEFAULT, 'fixture yaml missing')
requires_env = unittest.skipUnless(os.environ.get('FIXTURE_ALIASED'), 'fixture alias env missing')


@unittest.skipUnless(HAS_ENV, 'direct env')
class DirectForm(unittest.TestCase):
    def test_direct(self):
        pass


@requires_yaml
class AliasForm(unittest.TestCase):
    def test_alias(self):
        pass


@requires_env
class AliasEnvForm(unittest.TestCase):
    def test_alias_env(self):
        pass


@unittest.skipUnless(PY_GE and ALIASED, 'names behind')
class NamesBehindForm(unittest.TestCase):
    def test_names(self):
        pass


@unittest.skipUnless(HAS_SUBSCRIPT, 'subscript')
class SubscriptForm(unittest.TestCase):
    def test_subscript(self):
        pass


class NoSkipForm(unittest.TestCase):
    def test_plain(self):
        pass
'''

FIXTURE_WORKFLOW = '''name: fixture
on:
  push:
    branches: [main]
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - run: python3 -m unittest
      - run: python3 -m unittest
        env:
          FIXTURE_ENV: /nowhere
'''


class TestFixtureShapes(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 夹具形状自检** —— ⚠ 判据自己得先证明【看得见那些形状】。

    ⚠ **不读机器状态、不读真仓** ⇒ ⇒ **两台机跑出来的数必须一样**。
    """

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='wa151-fixture-'))
        self.addCleanup(shutil.rmtree, str(self.tmp), True)
        _write(self.tmp / 'tests' / 'test_fixture.py', FIXTURE_TESTS)
        _write(self.tmp / '.github' / 'workflows' / 'fixture.yml', FIXTURE_WORKFLOW)

    def faces(self):
        return {face['key']: face for face in scan_faces(self.tmp)}

    def classified(self):
        return {face['key']: face
                for face in classify_faces(scan_faces(self.tmp), ci_env_vars(self.tmp))}

    def test_shape_1_direct_decorator_env_dependency_is_seen(self):
        face = self.faces()['tests/test_fixture.py::DirectForm']
        self.assertEqual(face['env_vars'], ['FIXTURE_ENV'])

    def test_shape_2_alias_decorator_is_resolved(self):
        face = self.faces()['tests/test_fixture.py::AliasEnvForm']
        self.assertEqual(face['env_vars'], ['FIXTURE_ALIASED'])

    def test_shape_3_get_without_default_is_required(self):
        face = self.faces()['tests/test_fixture.py::AliasEnvForm']
        self.assertEqual(face['env_vars'], ['FIXTURE_ALIASED'])

    def test_shape_4_get_with_default_is_not_required(self):
        face = self.faces()['tests/test_fixture.py::AliasForm']
        self.assertEqual(face['env_vars'], [])

    def test_shape_5_subscript_env_access_is_required(self):
        face = self.faces()['tests/test_fixture.py::SubscriptForm']
        self.assertEqual(face['env_vars'], ['FIXTURE_SUBSCRIPT'])

    def test_shape_6_version_gate_is_flagged(self):
        face = self.faces()['tests/test_fixture.py::NamesBehindForm']
        self.assertTrue(face['version_gate'])

    def test_shape_7_names_behind_the_condition_are_resolved(self):
        face = self.faces()['tests/test_fixture.py::NamesBehindForm']
        self.assertEqual(face['env_vars'], ['FIXTURE_ALIASED'])

    def test_shape_8_no_skip_decorator_yields_no_face(self):
        self.assertNotIn('tests/test_fixture.py::NoSkipForm', self.faces())

    def test_workflow_env_block_makes_a_face_reachable(self):
        self.assertIn('FIXTURE_ENV', ci_env_vars(self.tmp))
        face = self.classified()['tests/test_fixture.py::DirectForm']
        self.assertEqual(face['ci_state'], 'UNKNOWN')

    def test_env_missing_from_the_workflow_makes_a_face_unreachable(self):
        face = self.classified()['tests/test_fixture.py::SubscriptForm']
        self.assertEqual(face['ci_state'], 'CI_UNREACHABLE')
        self.assertEqual(face['missing_in_ci'], ['FIXTURE_SUBSCRIPT'])

    def test_the_skip_reason_is_captured(self):
        """⚠ **理由也要抓出来** ⇒ ⇒ 否则报告里只剩「有个面跳了」⇒ ⇒ 说不清为什么。"""
        face = self.faces()['tests/test_fixture.py::DirectForm']
        self.assertEqual(face['reasons'], ['direct env'])


class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言**（⚠ hermetic 夹具之外，⚠ 还要钉住真仓的事实）。"""

    @classmethod
    def setUpClass(cls):
        cls.faces = classify_faces(scan_faces(ROOT), ci_env_vars(ROOT))
        cls.by_key = {face['key']: face for face in cls.faces}
        cls.by_module = {}
        for face in cls.faces:
            cls.by_module.setdefault(face['file'], []).append(face)

    def test_the_registered_modules_and_counts_match_the_measured_ones(self):
        """⚠⚠⚥⚠▣ **⚠ 新增一个 skip 面 ⇒ CI 红 ⇒ 必须先登记**（⚠ 与闭包缺口同一形状）。

        ⚠ **登记的是面数** ⇒ ⇒ **代价**：⚠ 一条被换成另一条、面数不变 ⇒ ⇒ 抓不到
        ⇒ ⇒ **这个登记只保证「面数」与「可达性」不漂** ⇒ ⇒ 别把它说成更强的保证。
        """
        measured = {name: len(faces) for name, faces in self.by_module.items()}
        self.assertEqual(
            measured, KNOWN_SKIP_SURFACE,
            '⚠⚠⚥⚠▣ **skip 面清单变了 ⇒ 必须先登记**（⚠ 新增/删除/替换都要说清楚）')

    def test_the_native_fixture_face_is_the_only_provable_ci_unreachable_one(self):
        """⚠⚠⚥⚠▣ **⚠ 本波那把刀的核心**：⚠ 那 6 条 native 断言在 CI 上恒跳过。"""
        unreachable = sorted(face['key'] for face in self.faces
                             if face['ci_state'] == 'CI_UNREACHABLE')
        self.assertEqual(unreachable, [NATIVE_FACE_KEY],
                         '⚠⚠⚥⚠▣ **CI 上恒跳过的面变了 ⇒ 必须先登记**')

    def test_the_native_fixture_needs_an_env_var_the_ci_does_not_set(self):
        face = self.by_key[NATIVE_FACE_KEY]
        self.assertEqual(face['env_vars'], [NATIVE_ENV_VAR])
        self.assertEqual(face['missing_in_ci'], [NATIVE_ENV_VAR])

    def test_the_runner_version_requirement_is_derived_from_its_source(self):
        """⚠⚠⚥ **被测脚本硬要求【严格 3.13】**（⚠ `load_native` 的 `PYTHON_3_13_REQUIRED`）。"""
        self.assertEqual(runner_python_requirement(ROOT), (3, 13))

    def test_the_studio_test_does_not_handwrite_that_version(self):
        """⚠⚠⚥⚠▣ **唯一实现不许复制** ⇒ ⇒ 测试里不许再手写那个版本号。"""
        source = (ROOT / 'tests' / 'test_studio_native_benchmark.py').read_text(encoding='utf-8')
        tree = ast.parse(source)
        tuples = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Tuple) and len(node.elts) == 2:
                if all(isinstance(el, ast.Constant) and isinstance(el.value, int)
                       for el in node.elts):
                    tuples.add(tuple(el.value for el in node.elts))
        self.assertNotIn(
            (3, 13), tuples,
            '⚠⚠⚥⚠▣ **版本号被手写进测试了**（⚠ 唯一实现不许复制 ⇒ ⇒ 要从被测脚本推导）')
        self.assertIn('runner_python_requirement', source)

    def test_the_skip_reason_names_the_missing_prerequisites(self):
        """⚠⚠⚥ **跳过理由要说清缺哪一个**（⚠ 不许只写一句「没选中」）。"""
        source = (ROOT / 'tests' / 'test_studio_native_benchmark.py').read_text(encoding='utf-8')
        self.assertIn(NATIVE_ENV_VAR, source)
        self.assertIn('RUNNER_REQUIRED_PYTHON', source)

    def test_the_ci_workflow_runs_this_module(self):
        """⚠⚠⚥⚠▣ **接 CI** ⇒ ⇒ 不然这批断言又是一次「没人跑」。"""
        workflow = (ROOT / '.github' / 'workflows' / 'project-check.yml').read_text(encoding='utf-8')
        self.assertIn('-p test_skip_surface_audit.py', workflow)

    def test_the_agents_md_recipe_is_reproducible(self):
        """⚠⚠⚥⚠▣ **文档给的路必须真的能跑**（⚠ 原来那条路跑出来是【报错】不是【跳过】）。"""
        text = (ROOT / 'AGENTS.md').read_text(encoding='utf-8')
        for token in (NATIVE_ENV_VAR,
                      '~/Workspace/projects/omlxc/.venv/bin/python3.13',
                      '\u4e0d\u5728 CI \u95f8\u5185'):
            self.assertIn(token, text,
                          '⚠⚠⚥⚠▣ **AGENTS.md 缺了那 6 项的可复现跑法**（⚠ 缺 %s）' % token)

    def test_the_audit_summary_reports_the_measured_faces(self):
        """⚠⚠⚥ **CLI 摘要不许和真面对不上**（⚠ 数字要能从登记表推出来，不许手写）。"""
        import skip_surface_audit
        data = skip_surface_audit.audit(root=ROOT)
        summary = data['summary']
        self.assertEqual(summary['faces_total'], sum(KNOWN_SKIP_SURFACE.values()))
        self.assertEqual(summary['faces_ci_unreachable'], 1)
        self.assertEqual(summary['runner_required_python'], (3, 13))

