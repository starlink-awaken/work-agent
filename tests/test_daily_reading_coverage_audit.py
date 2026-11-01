"""**「日常入口的覆盖面」体检的合同测试**（§5.168）。

⚠⚠⚥⚠▣ **主题**（⚠ §5.164 之后）——
⚠ §5.164 造了日常入口 `scripts/daily_readings.py` ⇒ ⇒ 它的清单 `AUDIT_REGISTRY`
⚠ **是手写的** ⇒ ⇒ ⚠ 而**实物在长** ⇒ ⇒ ⚠ **没人核过这两边还对不对得上**
⚠ ⇒ ⇒ ⚠ **而且没人能说出「差的那些」是【故意排除】还是【忘了】** ⇒ ⇒ **那个差是【不可判】**
⚠ ⇒ ⇒ ⚠ **形状面还有一处更隐蔽的腐**：⚠ **清单里没带 `--json`**
⚠ ⇒ ⇒ ⚠ **⇒ 「调到了」≠「读到了」⇒ ⇒ 包里每一条的 `payload` 都是 `null`**
⚠ ⇒ ⇒ ⚠ **⇒ 「有读数 28」那个数只是「退出码是 0」**

⚠⚠⚥⚠▣ **⚠ 本测试钉住四件事**——
① ⚠ **五态不许折**（⚠ `COVERED` / `COVERED_SKIPPED` / `MISSING` / `OUT_OF_RULE` / `EXTRA`）
② ⚠ **「跳过了」必须写清原因**（⚠ 空原因**不算认领** ⇒ ⇒ 不许折成「认领了」）
③ ⚠ **「调到了」不等于「读到了」**（⚠ 没请求机读输出 ⇒ ⇒ 要被单独点名）
④ ⚠ **覆盖面不许自己说了算**（⚠ 候选集**从实物推导** ⇒ ⇒ 不许从清单反推 ⇒ ⇒ 否则它自证清白）

⚠ **hermetic**：⚠ 夹具自带假候选集 ＋ 假清单 ⇒ ⇒ **不读真仓、不读机器状态**
⇒ ⇒ **两台机跑出来的数必须一样**（⚠ 除非第 ⑤ 组「真仓断言」—— 那一组钉的是**关系**）
"""
from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
SCRIPT = ROOT / 'scripts' / 'daily_reading_coverage_audit.py'


def load_module():
    spec = importlib.util.spec_from_file_location('daily_reading_coverage_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()


#: ⚠ **假候选集**（⚠ 路径形如仓内相对路径）
FAKE_CANDIDATES = [
    'scripts/alpha_audit.py',
    'scripts/beta_audit.py',
    'scripts/gamma_audit.py',
]

#: ⚠ **假清单**（⚠ 形状对齐 `daily_readings.AUDIT_REGISTRY` ⇒ ⇒ `(名字, 路径, 参数, 跳过理由)`）
FAKE_REGISTRY = [
    ('alpha_audit', 'scripts/alpha_audit.py', ('--json',), None),
    ('beta_audit', 'scripts/beta_audit.py', None, '⚠ 要两份观测产物'),
]


class FakeRoot:
    """⚠ **假仓根**（⚠ 造出【真的存在】的文件 ⇒ ⇒ 「文件没了」与「规则没覆盖」才分得开）。"""

    def __init__(self, *paths):
        self.paths = list(paths)

    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        for rel in self.paths:
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('', encoding='utf-8')
        return root

    def __exit__(self, *exc):
        self._tmp.cleanup()
        return False


def fake_audit(registry=None, candidates=None, root=None):
    """⚠ **用夹具跑一遍判据**（⚠ 不读真仓）。"""
    return AUDIT.audit(root=root if root is not None else ROOT,
                       registry=registry if registry is not None else FAKE_REGISTRY,
                       candidates=candidates if candidates is not None else FAKE_CANDIDATES)


class ScopeContract(unittest.TestCase):
    """⚠ **候选规则**（⚠ 声明面 ⇒ ⇒ 边界不许是隐式的）。"""

    def test_the_naming_rule_is_the_audit_glob(self):
        """⚠ **规则 1＝仓里既有的命名约定**（⚠ §5.164 自己就是这么定义体检的）。"""
        self.assertIn('scripts/*_audit.py', AUDIT.CANDIDATE_GLOBS)

    def test_every_extra_candidate_carries_a_reason(self):
        """⚠ **额外候选逐条写明理由**（⚠ §5.149 的射程登记同族）。"""
        self.assertGreater(len(AUDIT.DECLARED_EXTRA_CANDIDATES), 0)
        for rel, reason in AUDIT.DECLARED_EXTRA_CANDIDATES:
            with self.subTest(path=rel):
                self.assertTrue(reason.strip(), '⚠ 额外候选 %s 没写理由' % rel)

    def test_the_candidate_set_is_derived_from_the_filesystem(self):
        """⚠ **候选从实物推导**（⚠ 清单不许自证清白）。"""
        with tempfile.TemporaryDirectory() as tmp:
            scripts = Path(tmp) / 'scripts'
            scripts.mkdir(parents=True)
            (scripts / 'one_audit.py').write_text('', encoding='utf-8')
            (scripts / 'two_probe.py').write_text('', encoding='utf-8')
            got = AUDIT.candidate_paths(root=tmp)
        self.assertEqual(got, ['scripts/one_audit.py'])

    def test_probes_are_not_candidates(self):
        """⚠ **探针不进候选集**（⚠ 探针归巡检器那一层 ⇒ ⇒ 探针数仍 13）。"""
        with tempfile.TemporaryDirectory() as tmp:
            scripts = Path(tmp) / 'scripts'
            scripts.mkdir(parents=True)
            (scripts / 'one_probe.py').write_text('', encoding='utf-8')
            got = AUDIT.candidate_paths(root=tmp)
        self.assertEqual(got, [])

    def test_the_extra_candidates_are_merged_in(self):
        """⚠ **额外候选要真的进候选集**（⚠ 否则规则 2 是一句空话）。"""
        merged = sorted(set(AUDIT.extra_candidate_paths()))
        self.assertIn('scripts/declaration_admission.py', merged)


class StateContract(unittest.TestCase):
    """⚠ **五态不许折**。"""

    def test_an_acknowledged_runnable_candidate_is_covered(self):
        data = fake_audit()
        alpha = [r for r in data['candidates'] if r['path'] == 'scripts/alpha_audit.py'][0]
        self.assertEqual(alpha['state'], AUDIT.COVERED)

    def test_a_declared_skip_is_its_own_state(self):
        """⚠ **「登记跳过」≠「覆盖」**（⚠ 不许折）。"""
        data = fake_audit()
        beta = [r for r in data['candidates'] if r['path'] == 'scripts/beta_audit.py'][0]
        self.assertEqual(beta['state'], AUDIT.COVERED_SKIPPED)
        self.assertTrue(beta['skip_reason_present'])

    def test_an_unacknowledged_candidate_is_missing(self):
        """⚠ **洞必须被点名**（⚠ 故意排除还是忘了 ⇒ ⇒ 本判据分不出来）。"""
        data = fake_audit()
        gamma = [r for r in data['candidates'] if r['path'] == 'scripts/gamma_audit.py'][0]
        self.assertEqual(gamma['state'], AUDIT.MISSING)
        self.assertIn('scripts/gamma_audit.py', data['detail']['missing_paths'])

    def test_a_registry_entry_outside_the_rule_is_named(self):
        """⚠ **规则的盲区必须可见**（⚠ 边界不许是隐式的）。"""
        registry = list(FAKE_REGISTRY) + [
            ('delta', 'scripts/delta_tool.py', ('--json',), None)]
        with FakeRoot('scripts/delta_tool.py') as root:
            data = fake_audit(registry=registry, root=root)
        self.assertIn('scripts/delta_tool.py', data['detail']['out_of_rule_paths'])
        self.assertEqual(data['counts'][AUDIT.OUT_OF_RULE], 1)

    def test_a_registry_entry_whose_file_is_gone_is_extra(self):
        """⚠ **陈旧条目 ≠ 规则盲区**（⚠ 不许折 —— 一个是没登记，一个是指错了）。"""
        registry = list(FAKE_REGISTRY) + [
            ('ghost', 'scripts/no_such_audit.py', ('--json',), None)]
        data = fake_audit(registry=registry)
        self.assertIn('scripts/no_such_audit.py', data['detail']['extra_paths'])
        self.assertEqual(data['counts'][AUDIT.EXTRA], 1)
        self.assertEqual(data['counts'][AUDIT.OUT_OF_RULE], 0)

    def test_the_five_states_are_five_different_strings(self):
        states = {AUDIT.COVERED, AUDIT.COVERED_SKIPPED, AUDIT.MISSING,
                  AUDIT.OUT_OF_RULE, AUDIT.EXTRA}
        self.assertEqual(len(states), 5)


class InventoryContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **归属不许是隐式的**（⚠ §5.169）—— ⇒ ⇒ **每个脚本都要有明确归属**。

    ⚠ **命名约定天生有盲区**（⚠ `declaration_admission.py` 就是一个反例）
    ⇒ ⇒ ⚠ **⇒ ⇒ 五类要盖住整个 `scripts/` 目录**：
    ⚠ **候选 · 探针 · 私有实现 · 显式射程外 · 子包那一层**
    ⇒ ⇒ ⚠ **第六类：谁都没盖住 ⇒ ⇒ 「归属没人判」**（⚠ 那**不是**「不在射程内」）
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        (self.root / 'scripts').mkdir(parents=True, exist_ok=True)

    def _touch(self, name):
        path = self.root / 'scripts' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('', encoding='utf-8')

    def test_a_named_audit_is_a_candidate(self):
        self._touch('one_audit.py')
        got = AUDIT.script_inventory(root=self.root)
        self.assertEqual(got, [{'path': 'scripts/one_audit.py', 'kind': 'CANDIDATE'}])

    def test_a_probe_is_a_probe(self):
        self._touch('one_probe.py')
        got = AUDIT.script_inventory(root=self.root)
        self.assertEqual(got[0]['kind'], 'PROBE')

    def test_a_private_helper_is_a_helper(self):
        self._touch('_one.py')
        got = AUDIT.script_inventory(root=self.root)
        self.assertEqual(got[0]['kind'], 'HELPER')

    def test_an_unclassified_script_is_reported(self):
        """⚠⚠⚥⚠▣ **谁都没盖住 ⇒ ⇒ 报出来**（⚠ 那不是「不在射程内」）。"""
        self._touch('mystery_tool.py')
        got = AUDIT.script_inventory(root=self.root)
        self.assertEqual(got[0]['kind'], AUDIT.UNCLASSIFIED)

    def test_a_script_in_a_subdirectory_belongs_to_the_subpackage_layer(self):
        """⚠⚠⚥⚠▣ **子目录里的 .py 也是仓里的脚本**（⚠ §5.169）。

        ⚠ **⇒ ⇒ 它不许【没有归属】** ⇒ ⇒ **⇒ 它归【子包那一层】**
        """
        self._touch('subpkg/tool.py')
        got = AUDIT.script_inventory(root=self.root)
        self.assertEqual(got[0]['kind'], AUDIT.SUBDIR)

    def test_an_audit_like_name_in_a_subdirectory_is_not_swallowed(self):
        """⚠⚠⚥⚠▣ **⚠ 「子目录」那条规则不许吃掉【名字像体检的】**。

        ⚠ **⇒ ⇒ 它落到「归属没人判」** ⇒ ⇒ **⇒ 要有人显式登记**
        ⇒ ⇒ **⇒ 否则「名字像体检却没人管」这件事就看不见了**
        """
        self._touch('subpkg/looks_like_audit.py')
        got = AUDIT.script_inventory(root=self.root)
        self.assertEqual(got[0]['kind'], AUDIT.UNCLASSIFIED)

    def test_a_probe_in_a_subdirectory_is_still_a_probe(self):
        """⚠ **「是探针」与「在哪儿」是两件事** ⇒ ⇒ 探针在哪一层都是探针。"""
        self._touch('subpkg/thing_probe.py')
        got = AUDIT.script_inventory(root=self.root)
        self.assertEqual(got[0]['kind'], 'PROBE')

    def test_the_inventory_covers_the_whole_scripts_tree(self):
        """⚠⚠⚥ **目录面不许只看仓顶层**（⚠ 子目录里漏掉的 ⇒ ⇒ 就没有归属）。"""
        self._touch('subpkg/deep/thing.py')
        got = AUDIT.script_inventory(root=self.root)
        self.assertEqual([r['path'] for r in got],
                         ['scripts/subpkg/deep/thing.py'])

    def test_the_inventory_counts_add_up_to_the_inventory(self):
        """⚠ **逐类计数不许漏**（⚠ 差一个 ⇒ ⇒ 那个差就没人看得见）。"""
        self._touch('subpkg/tool.py')
        data = AUDIT.audit(root=self.root, registry=[], candidates=[])
        self.assertEqual(sum(data['inventory_counts'].values()),
                         len(data['inventory']))

    def test_every_declared_non_candidate_carries_a_reason(self):
        """⚠ **射程外的那张表逐条写明理由**（⚠ 不许是隐式的排除）。"""
        self.assertGreater(len(AUDIT.DECLARED_NON_CANDIDATES), 0)
        for rel, reason in AUDIT.DECLARED_NON_CANDIDATES:
            with self.subTest(path=rel):
                self.assertTrue(reason.strip(), '⚠ %s 没写理由' % rel)

    def test_a_declared_non_candidate_overrides_the_naming_convention(self):
        """⚠⚠⚥⚠▣ **「射程外」优先于命名约定**（⚠ 否则那张表形同虚设）。

        ⚠ 真实例子：`readings_receipt_audit.py` 名字像体检 ⇒ ⇒ **但它是那本包的回执**
        ⇒ ⇒ **不是那本包的一条** ⇒ ⇒ 进清单就会【与自己比】
        """
        self.assertIn('scripts/readings_receipt_audit.py',
                      {rel for rel, _ in AUDIT.DECLARED_NON_CANDIDATES})
        candidates = AUDIT.candidate_set(root=ROOT)
        self.assertNotIn('scripts/readings_receipt_audit.py', candidates)

    def test_the_unclassified_paths_are_named_in_the_reading(self):
        """⚠ **逐条点名**（⚠ 不许只给一个数）。"""
        self._touch('mystery_tool.py')
        data = AUDIT.audit(root=self.root, registry=[], candidates=[])
        self.assertIn('scripts/mystery_tool.py', data['detail']['unclassified_paths'])
        self.assertEqual(data['verdict'], 'INCOMPLETE')

    def test_the_counts_add_up_to_the_rows(self):
        """⚠ **行上的那几个状态要加起来等于行数**（⚠ `UNCLASSIFIED` 是【目录面】的 ⇒ ⇒ 另算）。"""
        registry = list(FAKE_REGISTRY) + [
            ('delta', 'scripts/delta_tool.py', ('--json',), None),
            ('ghost', 'scripts/no_such_audit.py', ('--json',), None)]
        with FakeRoot('scripts/delta_tool.py') as root:
            data = fake_audit(registry=registry, root=root)
        rows = len(data['candidates']) + len(data['registry_only'])
        row_states = (data['counts'][AUDIT.COVERED]
                      + data['counts'][AUDIT.COVERED_SKIPPED]
                      + data['counts'][AUDIT.MISSING]
                      + data['counts'][AUDIT.OUT_OF_RULE]
                      + data['counts'][AUDIT.EXTRA])
        self.assertEqual(row_states, rows)

    def test_the_unclassified_count_is_separate(self):
        """⚠⚠⚥ **`UNCLASSIFIED` 是【目录面】的数**（⚠ 不许混进行上的那几个状态）。"""
        registry = list(FAKE_REGISTRY) + [
            ('delta', 'scripts/delta_tool.py', ('--json',), None),
            ('ghost', 'scripts/no_such_audit.py', ('--json',), None)]
        with FakeRoot('scripts/delta_tool.py') as root:
            data = fake_audit(registry=registry, root=root)
        self.assertIn(AUDIT.UNCLASSIFIED, data['counts'])
        self.assertNotEqual(AUDIT.UNCLASSIFIED, AUDIT.MISSING)
        self.assertNotEqual(AUDIT.UNCLASSIFIED, AUDIT.EXTRA)


class SkipReasonContract(unittest.TestCase):
    """⚠ **「跳过了」必须写清原因**（⚠ 空原因不算认领）。"""

    def test_a_skip_without_a_reason_is_flagged(self):
        """⚠ **空原因 ⇒ 那不是认领**（⚠ 不许折成「认领了」）。"""
        registry = [('alpha_audit', 'scripts/alpha_audit.py', ('--json',), None),
                    ('beta_audit', 'scripts/beta_audit.py', None, None)]
        data = fake_audit(registry=registry)
        self.assertIn('scripts/beta_audit.py', data['detail']['skipped_without_reason'])

    def test_a_skip_without_a_reason_makes_the_verdict_incomplete(self):
        registry = [('alpha_audit', 'scripts/alpha_audit.py', ('--json',), None),
                    ('beta_audit', 'scripts/beta_audit.py', None, None)]
        data = fake_audit(registry=registry)
        self.assertEqual(data['verdict'], 'INCOMPLETE')


class ReadingShapeContract(unittest.TestCase):
    """⚠ **「调到了」≠「读到了」**（⚠ §5.168 的形状面）。"""

    def test_json_in_the_args_means_the_reading_is_captured(self):
        self.assertIs(AUDIT._captures_reading(['--json']), True)

    def test_no_json_in_the_args_means_the_reading_is_not_captured(self):
        """⚠ **没请求机读输出 ⇒ ⇒ 调到了也读不到**（⚠ 那要被单独点名）。"""
        self.assertIs(AUDIT._captures_reading([]), False)

    def test_a_skipped_entry_is_not_applicable(self):
        """⚠ **三态不许折**：⚠ 本次不跑 ⇒ ⇒ 「读没读到」不适用（⚠ 不是 False）。"""
        self.assertIsNone(AUDIT._captures_reading(None))

    def test_the_silent_entries_are_named(self):
        """⚠ **静默的那些必须被点名**（⚠ 不许只给一个数）。"""
        registry = [('alpha_audit', 'scripts/alpha_audit.py', (), None),
                    ('beta_audit', 'scripts/beta_audit.py', ('--json',), None)]
        data = fake_audit(registry=registry)
        self.assertIn('scripts/alpha_audit.py',
                      data['detail']['acknowledged_without_reading'])


class VerdictContract(unittest.TestCase):
    """⚠ **裁决**（⚠ 只产读数 ⇒ ⇒ 退出码仍恒 0）。"""

    def test_a_complete_registry_is_complete(self):
        registry = [('alpha_audit', 'scripts/alpha_audit.py', ('--json',), None),
                    ('beta_audit', 'scripts/beta_audit.py', ('--json',), None),
                    ('gamma_audit', 'scripts/gamma_audit.py', ('--json',), None)]
        data = fake_audit(registry=registry)
        self.assertEqual(data['verdict'], 'COMPLETE')

    def test_a_missing_candidate_makes_it_incomplete(self):
        data = fake_audit()
        self.assertEqual(data['verdict'], 'INCOMPLETE')

    def test_a_silent_entry_makes_it_incomplete(self):
        """⚠⚠⚥ **「调到了却读不到」必须让裁决变差**（⚠ 不许裁决只看成员面）。"""
        registry = [('alpha_audit', 'scripts/alpha_audit.py', (), None),
                    ('beta_audit', 'scripts/beta_audit.py', ('--json',), None),
                    ('gamma_audit', 'scripts/gamma_audit.py', ('--json',), None)]
        data = fake_audit(registry=registry)
        self.assertEqual(data['verdict'], 'INCOMPLETE')

    def test_the_audit_never_exits_red(self):
        """⚠ **只产读数、不判红**（⚠ 退出码恒 0 ⇒ ⇒ 门禁面仍 41）。"""
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = AUDIT.main(['--json'])
        self.assertEqual(code, 0)


class RealRepoContract(unittest.TestCase):
    """⚠ **真仓断言**（⚠ 那才是 CI 上的真闸 ⇒ ⇒ **只钉关系，不钉绝对数**）。"""

    def _real(self):
        import daily_readings
        return AUDIT.audit(root=ROOT, registry=daily_readings.AUDIT_REGISTRY)

    def test_every_candidate_is_acknowledged_by_the_registry(self):
        """⚠ **候选集里没有一条是【没被认领的】**（⚠ 洞必须归零）。"""
        data = self._real()
        self.assertEqual(data['detail']['missing_paths'], [],
                         '⚠ 候选没被清单认领：%s' % data['detail']['missing_paths'])

    def test_every_acknowledged_entry_carries_a_reason_when_it_skips(self):
        data = self._real()
        self.assertEqual(data['detail']['skipped_without_reason'], [])

    def test_every_runnable_entry_requests_machine_readable_output(self):
        """⚠ **「调到了」必须真的是「读到了」**（⚠ 形状面不许腐）。"""
        data = self._real()
        self.assertEqual(data['detail']['acknowledged_without_reading'], [],
                         '⚠ 这些条目调到了却读不到：%s'
                         % data['detail']['acknowledged_without_reading'])

    def test_no_registry_entry_points_at_a_file_that_is_gone(self):
        data = self._real()
        self.assertEqual(data['detail']['extra_paths'], [])

    def test_the_coverage_audit_itself_is_in_the_registry(self):
        """⚠ **它自己必须被认领**（⚠ 否则它审的是一个不含自己的世界）。"""
        import daily_readings
        paths = [row[1] for row in daily_readings.AUDIT_REGISTRY]
        self.assertIn('scripts/daily_reading_coverage_audit.py', paths)

    def test_the_real_verdict_is_complete(self):
        data = self._real()
        self.assertEqual(data['verdict'], 'COMPLETE')

    def test_the_real_run_names_every_candidate(self):
        """⚠ **逐条点名**（⚠ 不许只给一个数）。"""
        data = self._real()
        self.assertEqual(len(data['candidates']),
                         len(data['detail']['missing_paths'])
                         + data['counts'][AUDIT.COVERED]
                         + data['counts'][AUDIT.COVERED_SKIPPED])

    def test_every_declared_extra_candidate_is_really_a_candidate(self):
        """⚠⚠⚥ **额外候选规则不许是空话**（⚠ 声明了就要真的进候选集）。

        ⚠ 靠命名兜底的那些（⚠ `declaration_admission`）⇒ ⇒ 一旦不并进去
        ⇒ ⇒ **它就从候选集里掉出去了** ⇒ ⇒ 又变成「靠人记得」
        """
        data = self._real()
        paths = [r['path'] for r in data['candidates']]
        for rel, _reason in AUDIT.DECLARED_EXTRA_CANDIDATES:
            with self.subTest(path=rel):
                self.assertIn(rel, paths)

    def test_every_script_in_the_repo_has_an_explicit_owner(self):
        """⚠⚠⚥⚠▣ **每个 `scripts/*.py` 都要有明确归属**（⚠ §5.169）。

        ⚠ **命名约定天生有盲区** ⇒ ⇒ ⚠ **⇒ ⇒ 四类要盖住整个目录**
        ⇒ ⇒ ⚠ **⇒ 漏一个 ⇒ ⇒ 「归属没人判」**
        """
        data = self._real()
        self.assertEqual(data['detail']['unclassified_paths'], [],
                         '⚠ 归属没人判的脚本：%s' % data['detail']['unclassified_paths'])
        self.assertGreater(data['detail']['script_count'], 0)

    def test_the_inventory_covers_every_script_on_disk(self):
        """⚠ **目录面不许漏看**（⚠ 逐个数 · ⚠ **整个 `scripts/` 树**）。

        ⚠⚠⚥⚠▣ **⚠ 只看仓顶层是不够的**（⚠ §5.169）—— ⚠ 子目录里的 .py 也是仓里的脚本
        ⇒ ⇒ ⚠ **⇒ ⇒ 不看它 ⇒ ⇒ 那它就【没有归属】** ⇒ ⇒ **⇒ 而「没有归属」正是这一面要消灭的**
        """
        data = self._real()
        on_disk = sorted(str(p.relative_to(ROOT))
                         for p in (ROOT / 'scripts').rglob('*.py'))
        listed = sorted(r['path'] for r in data['inventory'])
        self.assertEqual(listed, on_disk)


if __name__ == '__main__':
    unittest.main()
