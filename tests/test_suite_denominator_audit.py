# -*- coding: utf-8 -*-
"""**「套件分母」体检** —— 合同测试（§5.174）

⚠⚠⚥⚠▣ **主题**：⚠ **「套件全绿」是一个【分母不明】的绿** ⇒ ⇒ 而分母算不出来，
⚠ **不是因为没人算** ⇒ ⇒ **是因为两把尺子都漏了一族** ——
① ⚠ **§5.151 那把尺子只认装饰器** ⇒ ⇒ 【方法内 `self.skipTest(...)`】它**一条都看不见**；
② ⚠ **「跑套件用哪个解释器、装没装声明过的依赖」从来没被钉过**。

⚠⚠⚥⚠▣ **⚠ 本测试要钉住的那三件事** ——
① ⚠ **方法级 skip 必须被数到**（⚠ 这是 §5.151 结构上看不见的那一族 ⇒ ⇒ **尺子缺口**）；
② ⚠ **运行时 skip 必须【逐条点名】**（⚠ 「跳过了」不是一个结论，⚠「为什么跳」才是）；
③ ⚠ **分母不许给一个数**（⚠ 运行时那族只能给**上界** ⇒ ⇒ 报**区间**）。

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带假仓根 ＋ 假声明文件 ＋ 假工作流 ＋ **注入的依赖/环境读法**
⇒ ⇒ **不读真机态** ⇒ ⇒ **两台机跑出来的数必须一样**。

⚠⚠⚥⚠▣ **⚠ 夹具必须【真的像它要抓的那个形状】** ——
① **类级** `@unittest.skipUnless(False, …)` ⇒ ⇒ 装饰器在**类**上；
② **方法级** `@unittest.skipUnless(False, …)` ⇒ ⇒ 装饰器在**方法**上（⚠ **§5.151 之外的那一族**）；
③ **方法内** `self.skipTest(…)` ⇒ ⇒ 运行时那族（⚠ **§5.151 结构上看不见**）；
④ ⚠ **夹具自带假依赖模块** ⇒ ⇒ 「装没装」不读真机。
"""
from __future__ import annotations

import ast
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import suite_denominator_audit as AUDIT  # noqa: E402  —— 被测判据


#: ⚠⚠⚥⚠▣ **⚠ 已登记的【运行时 skip 点】**（⚠ **按模块登记点位数** ⇒ ⇒
#: ⚠ **新增一个 `self.skipTest(...)` ⇒ CI 红 ⇒ 必须先登记**）
#:
#: ⚠⚠⚥ **⚠ 为什么必须登记这张表**（⚠ 它是 §5.151 那张表**看不见**的那一族）——
#: ⚠ §5.151 登记的是**装饰器面**（39 个）⇒ ⇒ 【方法内 `self.skipTest()`】**不在那张表里**
#: ⇒ ⇒ **⇒ 以前谁加一条运行时 skip ⇒ 没有任何登记会红** ⇒ ⇒ **⇒ 缺口一直开着**
#: ⇒ ⇒ **这张表把那个缺口【钉成红的】**（⚠ 与 §5.151 同一形状、同一代价）
KNOWN_RUNTIME_SKIP_POINTS = {
    'tests/test_agent_cell_probe.py': 1,
    'tests/test_compute_capability_probe.py': 3,
    'tests/test_declared_vs_measured.py': 1,
    'tests/test_memory_layer_probe.py': 1,
    'tests/test_memory_secret_scan.py': 1,
    'tests/test_model_gateway_probe.py': 1,
    'tests/test_ops_engine.py': 1,
    'tests/test_probe_provenance_contract.py': 1,
}

#: ⚠⚠⚥⚠▣ **⚠ 那三处【两台机上真的跳了】的运行时 skip**（⚠ 逐条点名到【作用域】＋【理由】）
#: ⚠ **理由是字面量**（⚠ 机器态那一族最容易被写成「跳过了」而不说为什么 ⇒ ⇒ 那就不可判）
KNOWN_MACHINE_LOCAL_RUNTIME_SKIPS = {
    'tests/test_compute_capability_probe.py::TestDegradedReaderIsVisible.'
    'test_the_summary_is_not_degraded_when_every_registry_is_read':
        '本机无 PyYAML ⇒ YAML 注册表必然读不到 ⇒ 这条本机不可测',
    'tests/test_memory_secret_scan.py::RegistryParsingContract.'
    'test_minimal_parser_matches_pyyaml_on_real_registry':
        '本机没有密钥登记表',
    'tests/test_ops_engine.py::ServiceDefinitionContract.'
    'test_installed_plist_matches_template_constraints':
        '本机未安装该 plist',
}

#: ⚠⚠⚥⚠▣ **⚠ 夹具的测试文件** —— ⚠ **六个形状**（⚠ 类级 / 方法级 / 别名式 / 运行时 / 两者同体 / 普通）
#:
#: ⚠ **⚠ 为什么不放一个【假依赖模块】进来** —— ⚠ 那样它会出现在本文件源码里
#: ⇒ ⇒ ⚠ **⇒ `tests/test_ci_contract.py` 的第三方 import 扫描会把它当成【未声明的依赖】**
#: ⇒ ⇒ ⚠ **⇒ （⚠ 那条扫描只扫仓内 `scripts/` `lib/` `tests/` ⇒ ⇒ 夹具文件本身不算）**
#: ⇒ ⇒ **⇒ 所以夹具只用一个【本地常量】冒充「条件」**（⚠ 形状照样是真的）
FIXTURE_TESTS = '''import os
import sys
import unittest

# ⚠ **夹具自己也改 `sys.path`**（⚠ 真仓里那些测试模块都这么干 ⇒ ⇒ 还原必须整体还原）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ⚠ **别名式**（⚠ 仓里 `requires_yaml = unittest.skipUnless(...)` 就是这个形状）
HAS_ALIAS = False
requires_alias = unittest.skipUnless(HAS_ALIAS, '夹具：别名式恒跳')


class PlainForm(unittest.TestCase):
    def test_plain_one(self):
        pass

    def test_plain_two(self):
        pass


@unittest.skipUnless(False, '夹具：类级恒跳')
class ClassLevelForm(unittest.TestCase):
    def test_class_level_one(self):
        pass

    def test_class_level_two(self):
        pass


class MethodLevelForm(unittest.TestCase):
    @unittest.skipUnless(False, '夹具：方法级恒跳')
    def test_method_level(self):
        pass


@requires_alias
class AliasForm(unittest.TestCase):
    def test_alias_one(self):
        pass

    def test_alias_two(self):
        pass


class RuntimeForm(unittest.TestCase):
    def test_runtime(self):
        self.skipTest('夹具：运行时 skip')


class BothForm(unittest.TestCase):
    @unittest.skipUnless(False, '夹具：装饰器与运行时同时命中')
    def test_both(self):
        self.skipTest('夹具：运行时 skip（但装饰器已经跳了）')
'''

#: ⚠ **导不进来的夹具模块**（⚠ 逼得判据把分母标成【不完整】）
FIXTURE_BROKEN = '''"""⚠ 故意导不进来的夹具模块（⚠ 用来验「分母不完整」那一态）。"""
raise ImportError('夹具：这个模块故意导不进来')
'''

#: ⚠ **夹具的依赖声明**（⚠ 两条 ⇒ ⇒ 一条钉版、一条**不钉版** ⇒ ⇒ 两种判法都要能走）
FIXTURE_REQUIREMENTS = '''# ⚠ 夹具的依赖声明
wa-dd-fixture-dep==1.2.3
wa-dd-unpinned>=0.1
'''

#: ⚠ **夹具的工作流**（⚠ 钉 Python 版本 ⇒ ⇒ 环境面能推导）
FIXTURE_WORKFLOW = '''name: fixture
on:
  push:
    branches: [main]
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-python@v5
        with:
          python-version: '3.13'
'''


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with io.open(str(path), 'w', encoding='utf-8') as fh:
        fh.write(text)
    return path


def _fake_probe(installed_version='1.2.3', importable=True):
    """⚠ **注入的依赖读法**（⚠ 不读真机 ⇒ ⇒ 两台机跑出来的数必须一样）。"""
    def probe(module_name, dist_name=None):
        return {
            'importable': importable,
            'installed_version': installed_version if importable else None,
            'state': 'OK' if importable else 'MISSING',
        }
    return probe


def _fake_environment(state='MATCHES_CI', running='3.13', pins=('3.13',)):
    """⚠ **注入的环境读法**（⚠ 本解释器是哪个 ⇒ ⇒ 是机器态 ⇒ ⇒ 必须可注入）。"""
    def probe(root):
        return {
            'executable': '/fixture/python',
            'running_version': running,
            'ci_pins': list(pins),
            'state': state,
        }
    return probe


class TestFixtureShapes(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 夹具形状自检** —— ⚠ 判据自己得先证明【看得见那些形状】。

    ⚠ **不读机器状态、不读真仓** ⇒ ⇒ **两台机跑出来的数必须一样**。
    """

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='wa174-fixture-'))
        self.addCleanup(shutil.rmtree, str(self.tmp), True)
        _write(self.tmp / 'tests' / 'test_fixture.py', FIXTURE_TESTS)
        _write(self.tmp / 'requirements-dev.txt', FIXTURE_REQUIREMENTS)
        # ⚠ **工作流得用【同名那个文件】**（⚠ 判据读的是固定相对路径 ⇒ ⇒ 不许改名）
        _write(self.tmp / '.github' / 'workflows' / 'project-check.yml', FIXTURE_WORKFLOW)

    def fixture_with(self, requirements):
        """⚠ **另起一个夹具**（⚠ 换一份依赖声明 ⇒ ⇒ 用来验【不同声明 → 不同裁决】）。"""
        base = Path(tempfile.mkdtemp(prefix='wa174-fixture2-'))
        self.addCleanup(shutil.rmtree, str(base), True)
        _write(base / 'tests' / 'test_fixture.py', FIXTURE_TESTS)
        _write(base / 'requirements-dev.txt', requirements)
        _write(base / '.github' / 'workflows' / 'project-check.yml', FIXTURE_WORKFLOW)
        return base

    def audit(self):
        return AUDIT.audit(
            root=self.tmp,
            dependency_probe=_fake_probe(),
            environment_probe=_fake_environment(),
        )

    # ⚠⚠⚥ **① 分母面**
    def test_the_total_is_the_number_of_collected_cases(self):
        """⚠ **分母就是 unittest 实际执行的那个数**（⚠ 夹具 7 条 ⇒ ⇒ 普通 2 ＋ 类级跳 2
        ＋ 方法级跳 1 ＋ 两者同体 1 ＋ 运行时 1）。"""
        data = self.audit()
        self.assertEqual(data['faces']['denominator']['tests_total'], 9)

    def test_the_method_level_skip_is_counted(self):
        """⚠⚠⚥⚠▣ **⚠ 本波的核心那一刀**：⚠ **方法级 skip 必须被数到**。

        ⚠ **§5.151 那把尺子只认装饰器的【位置】** ⇒ ⇒ 它看得见这个装饰器
        ⇒ ⇒ **但它看不见的是「装饰器在方法上」这件事** ⇒ ⇒
        ⚠ **所以动态这一层必须自己认方法** ⇒ ⇒ **认不到 ⇒ 分母就少一截**。
        """
        data = self.audit()
        self.assertEqual(data['faces']['denominator']['skipped_by_decorator'], 6,
                         '⚠⚠⚥⚠▣ **方法级 skip 没被数到 ⇒ ⇒ 分母少了一截**')

    def test_the_skipped_cases_are_named_one_by_one(self):
        """⚠⚠⚥ **逐条点名**（⚠ 不许只给一个数 ⇒ ⇒ 说不清为什么跳）。"""
        data = self.audit()
        names = sorted(item['test'] for item in data['skipped'])
        self.assertEqual(names, [
            'tests/test_fixture.py::AliasForm.test_alias_one',
            'tests/test_fixture.py::AliasForm.test_alias_two',
            'tests/test_fixture.py::BothForm.test_both',
            'tests/test_fixture.py::ClassLevelForm.test_class_level_one',
            'tests/test_fixture.py::ClassLevelForm.test_class_level_two',
            'tests/test_fixture.py::MethodLevelForm.test_method_level',
        ])

    def test_the_skip_reason_is_carried_with_each_name(self):
        """⚠⚠⚥ **「跳过了」不是一个结论，⚠「为什么跳」才是** ⇒ ⇒ 理由必须逐条带上。"""
        data = self.audit()
        reasons = {item['test']: item['reason'] for item in data['skipped']}
        self.assertEqual(
            reasons['tests/test_fixture.py::MethodLevelForm.test_method_level'],
            '夹具：方法级恒跳')
        self.assertEqual(
            reasons['tests/test_fixture.py::ClassLevelForm.test_class_level_one'],
            '夹具：类级恒跳')

    # ⚠⚠⚥ **② 运行时那一族**
    def test_the_runtime_skip_point_is_found(self):
        """⚠⚠⚥⚠▣ **⚠ 方法内 `self.skipTest(...)` 必须被单独点名**（⚠ §5.151 看不见它）。"""
        data = self.audit()
        points = data['faces']['skip_runtime']['points']
        self.assertEqual(len(points), 2)
        scopes = sorted(point['scope'] for point in points)
        self.assertEqual(scopes, ['BothForm.test_both', 'RuntimeForm.test_runtime'])
        runtime_point = [p for p in points if p['scope'] == 'RuntimeForm.test_runtime'][0]
        self.assertEqual(runtime_point['reasons'], ['夹具：运行时 skip'])

    def test_a_point_that_is_already_skipped_by_decorator_is_not_double_counted(self):
        """⚠⚠⚥⚠▣ **⚠ 同一处不许跳两次**（⚠ 装饰器已经跳了 ⇒ ⇒ 运行时那一条【不会再生效】）。
        ⚠ **⇒ 下界才站得住**（⚠ 扣多了就不是下界了）。"""
        den = self.audit()['faces']['denominator']
        self.assertEqual(den['skipped_at_runtime_possible'], 1)

    def test_the_ruler_gap_is_reported_as_a_gap(self):
        """⚠⚠⚥ **尺子缺口必须被报成 GAP**（⚠ 不是 NONE ⇒ ⇒ 两把尺子当前确实有差）。"""
        self.assertEqual(self.audit()['faces']['ruler_gap']['state'], 'GAP')

    def test_the_decorator_face_comes_from_the_shared_ruler(self):
        """⚠⚠⚥⚠▣ **⚠ 唯一实现不许复制** ⇒ ⇒ **装饰器那一族必须【引】§5.151 那把尺子**。
        ⚠ **⇒ ⇒ 面数必须与共享尺子读出来的一致**（⚠ 自己重写一遍 ⇒ ⇒ 迟早分叉）。"""
        from _skip_surface import scan_faces
        data = self.audit()
        self.assertEqual(data['faces']['skip_decorator']['faces_total'],
                         len(scan_faces(self.tmp)))
        self.assertEqual(data['faces']['skip_decorator']['faces_total'], 4)

    def test_the_denominator_is_an_interval_not_a_number(self):
        """⚠⚠⚥⚠▣ **⚠ 分母不许给一个数**（⚠ 运行时那族只有上界 ⇒ ⇒ 必须给区间）。"""
        den = self.audit()['faces']['denominator']
        self.assertEqual(den['ran_upper_bound'], 3)   # ⚠ 7 − 4 条装饰器跳
        self.assertEqual(den['ran_lower_bound'], 2)   # ⚠ 再减掉 1 个运行时点（上界）
        self.assertLess(den['ran_lower_bound'], den['ran_upper_bound'])

    def test_a_module_that_cannot_be_imported_makes_the_denominator_incomplete(self):
        """⚠⚠⚥⚠▣ **⚠ 导不进来的模块 ⇒ ⇒ 分母就少一截 ⇒ ⇒ 不许装作没这回事**。"""
        _write(self.tmp / 'tests' / 'test_broken.py', FIXTURE_BROKEN)
        data = self.audit()
        self.assertEqual(data['faces']['denominator']['state'], 'INCOMPLETE')
        self.assertEqual(len(data['import_errors']), 1)
        self.assertEqual(data['import_errors'][0]['file'], 'tests/test_broken.py')

    # ⚠⚠⚥ **③ 依赖面**
    def test_the_declared_dependencies_are_parsed_from_the_single_source(self):
        """⚠ **声明面只有一个真源**（⚠ `requirements-dev.txt` ⇒ ⇒ 不许手抄第二份）。"""
        items = AUDIT.declared_dependencies(self.tmp)
        self.assertEqual([item['name'] for item in items],
                         ['wa-dd-fixture-dep', 'wa-dd-unpinned'])

    def test_the_declared_face_carries_the_declared_items(self):
        """⚠⚠⚥⚠▣ **⚠ 声明面必须【带着那几条】**（⚠ 只报一个「有声明」⇒ ⇒ 说不清声明了什么）。

        ⚠ **⚠ 这条是 §5.174 首轮变异跑逼出来的**（⚠ `S5162_15` 报 `MISSED`）
        ⇒ ⇒ **原尺子只验了「解析函数返回什么」⇒ ⇒ 却没验「判据那一面有没有把它带出来」**
        ⇒ ⇒ **⇒ 只验函数、不验面 ⇒ ⇒ 那条变异就从缝里漏过去了**（⚠ 「不可判 ≠ 没变」的又一例）
        """
        data = self.audit()
        declared = data['faces']['dependencies_declared']['items']
        self.assertEqual(len(declared), 2)
        self.assertEqual([item['name'] for item in declared],
                         ['wa-dd-fixture-dep', 'wa-dd-unpinned'])

    def test_the_module_name_is_derived_from_the_distribution_name(self):
        """⚠ **分发名 ⇒ 模块名**（⚠ `wa-dd-fixture-dep` ⇒ ⇒ `wa_dd_fixture_dep`）。"""
        items = AUDIT.declared_dependencies(self.tmp)
        self.assertEqual(items[0]['module'], 'wa_dd_fixture_dep')

    def test_the_declared_spec_is_kept_verbatim(self):
        """⚠ **钉版与不钉版都要留住**（⚠ 不许把 `>=0.1` 折成「钉了」）。"""
        items = AUDIT.declared_dependencies(self.tmp)
        self.assertEqual(items[0]['spec'], '==1.2.3')
        self.assertEqual(items[1]['spec'], '>=0.1')

    def test_a_matching_install_is_ok(self):
        """⚠ **装上了、版本对得上 ⇒ ⇒ `OK`**。"""
        base = self.fixture_with('wa-dd-fixture-dep==1.2.3\n')
        state = AUDIT.audit(root=base, dependency_probe=_fake_probe('1.2.3'),
                            environment_probe=_fake_environment())
        self.assertEqual(state['faces']['dependencies_installed']['state'], 'OK')

    def test_an_unpinned_spec_makes_the_whole_face_unpinned(self):
        """⚠⚠⚥⚠▣ **⚠ 一条钉了、一条没钉 ⇒ ⇒ 整面不许折成 `OK`**。
        ⚠ （⚠ 折成 `OK` 就是「不可判 ≠ 没变」。）"""
        state = self.audit()
        self.assertEqual(state['faces']['dependencies_installed']['state'], 'UNPINNED')
        states = [item['state']
                  for item in state['faces']['dependencies_installed']['items']]
        self.assertEqual(states, ['OK', 'UNPINNED'])

    def test_a_version_drift_is_reported_as_a_drift(self):
        """⚠⚠⚥⚠▣ **⚠ 装了但版本不对 ⇒ ⇒ `VERSION_MISMATCH`**（⚠ 不许折成「装上了」）。
        ⚠ **这正是两台机今天的状态**（⚠ 6.0.3 vs 声明 `==6.0.2`）。"""
        state = AUDIT.audit(root=self.tmp, dependency_probe=_fake_probe('6.0.3'),
                            environment_probe=_fake_environment())
        self.assertEqual(state['faces']['dependencies_installed']['state'],
                         'VERSION_MISMATCH')

    def test_a_missing_install_is_reported_as_missing(self):
        """⚠ **没装 ⇒ ⇒ `MISSING`**（⚠ 这正是 mini 的 `python3.13` 今天的状态）。"""
        state = AUDIT.audit(root=self.tmp,
                            dependency_probe=_fake_probe(installed_version=None,
                                                        importable=False),
                            environment_probe=_fake_environment())
        self.assertEqual(state['faces']['dependencies_installed']['state'], 'MISSING')

    def test_an_unpinned_spec_is_unjudgeable_not_ok(self):
        """⚠⚠⚥⚠▣ **⚠ 不是精确钉版 ⇒ ⇒ 判不了「对不对」⇒ ⇒ 报 `UNPINNED`**。
        ⚠ **不许折成 `OK`**（⚠ 那就是「不可判 ≠ 没变」）。"""
        self.assertEqual(AUDIT.compare_version('>=0.1', '9.9.9'), 'UNPINNED')
        self.assertEqual(AUDIT.compare_version('', '9.9.9'), 'UNPINNED')

    def test_an_exact_spec_is_compared(self):
        """⚠ **精确钉版 ⇒ ⇒ 对/不对两态**。"""
        self.assertEqual(AUDIT.compare_version('==1.2.3', '1.2.3'), 'OK')
        self.assertEqual(AUDIT.compare_version('==1.2.3', '1.2.4'), 'VERSION_MISMATCH')

    # ⚠⚠⚥ **④ 执行环境面**
    def test_the_ci_python_pin_is_derived_from_the_workflow(self):
        """⚠ **CI 钉的版本是从工作流【推导】的**（⚠ 不许手写一份）。"""
        self.assertEqual(AUDIT.ci_python_pins(self.tmp), ['3.13'])

    def test_a_matching_interpreter_matches_ci(self):
        """⚠ **本机版本在 CI 钉的那个里 ⇒ ⇒ `MATCHES_CI`**。"""
        env = AUDIT.environment_face(self.tmp, running_version='3.13')
        self.assertEqual(env['state'], 'MATCHES_CI')

    def test_a_drifting_interpreter_is_reported_as_drift(self):
        """⚠⚠⚥⚠▣ **⚠ 本机版本不在 CI 钉的那个里 ⇒ ⇒ `DRIFT`**。
        ⚠ **这正是 mini 默认 `python3`（3.15）今天的状态**。"""
        env = AUDIT.environment_face(self.tmp, running_version='3.15')
        self.assertEqual(env['state'], 'DRIFT')

    def test_an_unreadable_workflow_is_unknown_not_a_match(self):
        """⚠⚠⚥⚠▣ **⚠ 读不到 CI 钉的版本 ⇒ ⇒ `UNKNOWN`**（⚠ 不许折成「匹配」）。"""
        empty = Path(tempfile.mkdtemp(prefix='wa174-empty-'))
        self.addCleanup(shutil.rmtree, str(empty), True)
        env = AUDIT.environment_face(empty, running_version='3.13')
        self.assertEqual(env['state'], 'UNKNOWN')

    # ⚠⚠⚥ **⑤ 只读 / 不判红**
    def test_the_audit_writes_nothing(self):
        """⚠⚠⚥⚠▣ **⚠ 只读**（⚠ 体检不许落任何文件 ⇒ ⇒ 不碰机器状态）。"""
        before = sorted(str(p) for p in self.tmp.rglob('*'))
        self.audit()
        after = sorted(str(p) for p in self.tmp.rglob('*'))
        self.assertEqual(before, after)

    def test_the_audit_leaves_no_bytecode_cache_behind(self):
        """⚠⚠⚥⚠▣ **⚠「只读」的兑现点**：⚠ 审计把夹具模块 `exec_module()` 进来 ⇒ ⇒
        ⚠ **导入机制本会往【被体检的那棵树】里落 `__pycache__/*.pyc`** ⇒ ⇒
        ⚠ **那等于审计往它正在体检的目录里写东西** ⇒ ⇒ ⚠ **违反本审计声明的只读契约**。

        ⚠ **根因在审计侧**（⚠ `scripts/suite_denominator_audit.py::_load_module`）⇒ ⇒
        ⚠ **修法是加载期间压掉字节码写入**（⚠ 不是改这条测试去迁就审计）。
        """
        self.audit()
        caches = sorted(str(p) for p in self.tmp.rglob('__pycache__'))
        self.assertEqual(caches, [],
                         '审计在体检目录里留下了字节码缓存：%s' % (caches,))
        pycs = sorted(str(p) for p in self.tmp.rglob('*.pyc'))
        self.assertEqual(pycs, [],
                         '审计在体检目录里留下了 .pyc：%s' % (pycs,))

    def test_the_audit_restores_the_bytecode_switch_after_loading(self):
        """⚠⚠⚥ **⚠ 全局标志不许漏在 True 上**（⚠ 那会让本进程后续所有导入
        都停止写字节码 ⇒ ⇒ **副作用外溢到审计之外**）。"""
        before = sys.dont_write_bytecode
        self.audit()
        self.assertEqual(sys.dont_write_bytecode, before)

    def test_the_audit_leaves_sys_path_untouched(self):
        """⚠⚠⚥⚠▣ **⚠ hermetic 靠隔离**：⚠ 被导入的夹具模块会自己改 `sys.path`
        ⇒ ⇒ **必须整体还原**（⚠ 只还原自己插的那一条【不够】）。"""
        before = list(sys.path)
        self.audit()
        self.assertEqual(before, list(sys.path))


class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言**（⚠ hermetic 夹具之外，⚠ 还要钉住真仓的事实）。

    ⚠ **只钉关系不钉绝对数**（⚠ 绝对数会随提交变 ⇒ ⇒ 钉关系才钉得住）。
    """

    @classmethod
    def setUpClass(cls):
        cls.data = AUDIT.audit(root=ROOT)
        cls.faces = cls.data['faces']
        cls.denominator = cls.faces['denominator']
        cls.runtime_points = cls.faces['skip_runtime']['points']

    def test_the_runtime_skip_points_are_registered_by_module(self):
        """⚠⚠⚥⚠▣ **⚠ 新增一个 `self.skipTest(...)` ⇒ CI 红 ⇒ 必须先登记**。

        ⚠ **这是 §5.151 那张表【结构上看不见】的那一族** ⇒ ⇒ **以前它一直是敞着的**
        ⇒ ⇒ **这张表把那个缺口钉成红的**（⚠ 与 §5.151 同一形状、同一代价）。
        """
        measured = dict(self.faces['skip_runtime']['by_module'])
        self.assertEqual(
            measured, KNOWN_RUNTIME_SKIP_POINTS,
            '⚠⚠⚥⚠▣ **运行时 skip 点清单变了 ⇒ 必须先登记**'
            '（⚠ 新增/删除/替换都要说清楚）')

    def test_the_two_rulers_do_not_overlap(self):
        """⚠⚠⚥⚠▣ **⚠ 本波那个洞的机器可证形式** —— ⚠ 两把尺子量的**不是同一件事**。

        ⚠ **§5.151 的装饰器面里 ⇒ ⇒ 一个运行时 skip 点都不该在**
        ⇒ ⇒ **这不是「两把尺子重复了」⇒ ⇒ 是「§5.151 少了一族」**。
        """
        from _skip_surface import scan_faces
        decorator_scopes = set(face['scope'] for face in scan_faces(ROOT))
        overlap = sorted(point['scope'] for point in self.runtime_points
                         if point['scope'] in decorator_scopes)
        self.assertEqual(
            overlap, [],
            '⚠⚠⚥⚠▣ **运行时 skip 点和装饰器面重叠了 ⇒ ⇒ 两把尺子的分工变了'
            '（⚠ §5.151 只认装饰器 ⇒ ⇒ 重叠就说明它变了）**')

    def test_the_runtime_skips_that_fired_on_the_machines_are_named_with_reasons(self):
        """⚠⚠⚥⚠▣ **⚠ 那三处【两台机上真的跳了】的 ⇒ ⇒ 逐条点名到作用域 ＋ 字面理由**。
        ⚠ **理由必须逐条带上**（⚠ 「跳过了」不是一个结论，⚠「为什么跳」才是）。

        ⚠⚠⚥ **⚠ 为什么是「包含」而不是「相等」** ——
        ⚠ **同一个方法里可能有【好几个】 `self.skipTest(...)`**（⚠ 各有各的前置条件）
        ⇒ ⇒ **静态面只能列全** ⇒ ⇒ **实际生效的是其中一条**（⚠ 要真跑才知道是哪一条）
        ⇒ ⇒ **⇒ 静态理由表是【上界】，不是【实际理由】**（⚠ 这正是本波要说清的那件事）。
        """
        got = {}
        for point in self.runtime_points:
            scope = '%s::%s' % (point['file'], point['scope'])
            got.setdefault(scope, []).extend(point['reasons'])
        for scope, reason in KNOWN_MACHINE_LOCAL_RUNTIME_SKIPS.items():
            self.assertIn(scope, got, '⚠⚠⚥⚠▣ **那处运行时 skip 不见了 ⇒ ⇒ 必须先登记**')
            self.assertIn(reason, got[scope],
                          '⚠⚠⚥⚠▣ **跳过理由变了 ⇒ ⇒ 必须先登记**')

    def test_the_denominator_interval_is_self_consistent(self):
        """⚠⚠⚥⚠▣ **⚠ 区间不许自相矛盾**（⚠ 下界 ≤ 上界 ≤ 总数；⚠ 下界 ＝ 上界 − 运行时上界）。"""
        den = self.denominator
        self.assertEqual(den['state'], 'MEASURED')
        self.assertLessEqual(den['ran_lower_bound'], den['ran_upper_bound'])
        self.assertLessEqual(den['ran_upper_bound'], den['tests_total'])
        self.assertEqual(
            den['ran_lower_bound'],
            den['ran_upper_bound'] - den['skipped_at_runtime_possible'])

    def test_the_upper_bound_is_total_minus_the_decorator_skips(self):
        """⚠ **上界是精确的**（⚠ 装饰器跳的那些【确实一条没跑】）。"""
        den = self.denominator
        self.assertEqual(den['ran_upper_bound'],
                         den['tests_total'] - den['skipped_by_decorator'])

    def test_the_measured_total_is_not_below_the_static_declared_count(self):
        """⚠⚠⚥⚠▣ **⚠ 真仓只钉关系**：⚠ **实际执行数不得少于静态声明数**。
        ⚠ （⚠ 实际可能**更多** ⇒ ⇒ 因为有继承 ⇒ ⇒ 一条基类用例会被每个子类各跑一次。）"""
        static = 0
        for path in sorted((ROOT / 'tests').glob('test_*.py')):
            tree = ast.parse(path.read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                        and node.name.startswith('test'):
                    static += 1
        self.assertGreaterEqual(
            self.denominator['tests_total'], static,
            '⚠⚠⚥⚠▣ **实际执行数比静态声明数还少 ⇒ ⇒ 尺子漏了用例**')

    def test_no_test_module_fails_to_import(self):
        """⚠⚠⚥⚠▣ **⚠ 导不进来的模块 ⇒ ⇒ 分母就少一截** ⇒ ⇒ 不许装作没这回事。"""
        self.assertEqual(
            self.data['import_errors'], [],
            '⚠⚠⚥⚠▣ **这些测试模块导不进来 ⇒ ⇒ 分母不完整**：%s'
            % self.data['import_errors'])

    def test_the_declared_dependencies_are_read_from_the_single_source(self):
        """⚠ **依赖声明只有一个真源**（⚠ §5.52 那份）。"""
        self.assertEqual(self.faces['dependencies_declared']['source'],
                         'requirements-dev.txt')
        self.assertEqual(self.faces['dependencies_declared']['state'], 'DECLARED')

    def test_the_distribution_map_is_the_inverse_of_the_ci_contract_map(self):
        """⚠⚠⚥⚠▣ **⚠ 唯一实现不许复制 ⇒ ⇒ 这两张表必须【互为逆】**。
        ⚠ **不是抄第二份 ⇒ ⇒ 是两边对账**（⚠ `tests/test_ci_contract.py` 那张是模块⇒分发名）。"""
        source = (ROOT / 'tests' / 'test_ci_contract.py').read_text(encoding='utf-8')
        tree = ast.parse(source)
        module_to_dist = None
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == 'module_to_dist':
                        module_to_dist = ast.literal_eval(node.value)
        self.assertIsNotNone(module_to_dist,
                             '⚠⚠⚥⚠▣ **`tests/test_ci_contract.py` 里那张表不见了**')
        self.assertEqual(
            AUDIT.DIST_TO_MODULE,
            {module: dist for dist, module in module_to_dist.items()},
            '⚠⚠⚥⚠▣ **这两张表不再互为逆 ⇒ ⇒ 有一边抄错了**')

    def test_the_ci_installs_the_dependencies_from_the_declared_source(self):
        """⚠⚠⚥⚠▣ **⚠ CI 装的就是声明那份** ⇒ ⇒ ⇒ **CI 上的依赖面是【确定的】**。
        ⚠ **两台机上不是**（⚠ mini 的 `python3.13` 根本没装 ⇒ ⇒ 读数不同）。"""
        workflow = (ROOT / '.github' / 'workflows' / 'project-check.yml').read_text(
            encoding='utf-8')
        self.assertIn('-r requirements-dev.txt', workflow)

    def test_the_ci_pins_a_python_version(self):
        """⚠ **CI 钉了哪个 Python** ⇒ ⇒ 环境面才有得比。"""
        self.assertTrue(self.faces['environment']['ci_pins'],
                        '⚠⚠⚥⚠▣ **CI 没钉 Python 版本 ⇒ ⇒ 环境面不可判**')


class TestWiring(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 接线**（⚠ 判据写了没人跑 ⇒ ⇒ 等于没写）。"""

    def test_the_ci_workflow_runs_this_contract_test(self):
        """⚠⚠⚥⚠▣ **接 CI** ⇒ ⇒ 不然这批断言又是一次「没人跑」。"""
        workflow = (ROOT / '.github' / 'workflows' / 'project-check.yml').read_text(
            encoding='utf-8')
        self.assertIn('-p test_suite_denominator_audit.py', workflow)

    def test_the_audit_is_registered_in_the_daily_manifest(self):
        """⚠⚠⚥⚠▣ **接每日清单** ⇒ ⇒ 读数每天都落进包里。"""
        source = (ROOT / 'scripts' / 'daily_readings.py').read_text(encoding='utf-8')
        self.assertIn("'suite_denominator_audit'", source)
        self.assertIn("'scripts/suite_denominator_audit.py'", source)

    def test_the_manifest_entry_asks_for_machine_readable_output(self):
        """⚠⚠⚥⚠▣ **⚠ §5.168 纪律** —— ⚠ 不带 `--json` ⇒ ⇒ 读数落不进包里（⚠ 那就是「调到了」≠「读到了」）。"""
        source = (ROOT / 'scripts' / 'daily_readings.py').read_text(encoding='utf-8')
        tree = ast.parse(source)
        entry = None
        for node in ast.walk(tree):
            if not isinstance(node, ast.Tuple) or not node.elts:
                continue
            first = node.elts[0]
            if isinstance(first, ast.Constant) and first.value == 'suite_denominator_audit':
                entry = ast.literal_eval(node)
                break
        self.assertIsNotNone(entry, '⚠⚠⚥⚠▣ **每日清单里没有这一条**')
        self.assertEqual(entry, ('suite_denominator_audit',
                                 'scripts/suite_denominator_audit.py',
                                 ('--json',), None),
                         '⚠⚠⚥⚠▣ **清单那一行的形状变了**')

    def test_the_audit_is_not_a_probe(self):
        """⚠⚠⚥⚠▣ **⚠ 它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）。"""
        self.assertFalse((ROOT / 'scripts' / 'suite_denominator_audit.py').name
                         .endswith('_probe.py'))

    def test_the_audit_adds_no_gate_face(self):
        """⚠⚠⚥⚠▣ **⚠ 只产读数、不判红**（⚠ 不加 `--fail-on-*` 面 ⇒ ⇒ **门禁面仍 41**）。"""
        source = (ROOT / 'scripts' / 'suite_denominator_audit.py').read_text(
            encoding='utf-8')
        self.assertNotIn('--fail-on-', source)

    def test_the_audit_always_exits_zero(self):
        """⚠⚠⚥⚠▣ **⚠ 退出码恒 0**（⚠ 它是体检 ⇒ ⇒ 不判红 ⇒ ⇒ 不许拿退出码承载裁决）。"""
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = AUDIT.main(['--root', str(ROOT), '--json'])
        self.assertEqual(code, 0)
        self.assertTrue(buffer.getvalue().lstrip().startswith('{'),
                        '⚠⚠⚥⚠▣ **机读输出不是 JSON**（⚠ 那读数落不进包里）')


if __name__ == '__main__':
    unittest.main()
