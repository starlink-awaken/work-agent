# -*- coding: utf-8 -*-
"""**「推广规则登记面」体检** —— 合同测试（§5.137）

⚠⚠⚥⚠§ **这一波问的是【方案自己的治理机制】—— ⚠「推广规则」这条机制自己**

⚠⚠⚥⚠§ **⚠ 夹具必须【真的像它要抓的那个形状】** ——
  ① **规范定义点**（⚠ 规则号独占行首 + 冒号 + 标题在**下一行**）
  ② **行首定义点**（⚠ 冒号 + 标题在同一行 ⇒ ⇒ **也在 §5.103 的口径内**）
  ③ **行内定义**（⚠ 前面带 `📌` ⇒ ⇒ **逃逸出定义点口径** ⇒ ⇒ **只被 §5.112 看见**）
  ④ **同号同话**（⚠ 一个号 · 两次出现 · 标题逐字一致 ⇒ ⇒ **两层体检都看不见**）
  ⑤ **同号两说**（⚠ 一个号 · 两次出现 · 标题逐字不一致 ⇒ ⇒ **§5.112 看得见**）
  ⑥ **号空间空洞**（⚠ 有一个号从没被提过）
  ⑦ **发布面**（⚠ 表格行 ⇒ 声明面）**与** ⚠ **散文引用**（⚠ 不算声明面）

⚠⚠⚥⚠§ **⚠ hermetic**：⚠ 夹具自带假方案文档 ⇒ ⇒ **不读真仓** ⇒ ⇒ **两台机跑出来的数必须一样**
"""
from __future__ import annotations

import ast
import importlib.util
import io
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'rule_registry_scope_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))


def load_module():
    spec = importlib.util.spec_from_file_location(
        'rule_registry_scope_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RSA = load_module()

#: ⚠ **出处块必须带全的那 7 个键**（⚠ §5.62 立的那一套 · ⚠ §5.177 把它钉成一条合同）
PROVENANCE_KEYS = ('measured_from', 'machine_id', 'machine_node',
                   'os_system', 'os_release', 'os_machine',
                   'python_version_raw')

# ─────────────────────────────────────────── 夹具（⚠ 必须像真的）

FIXTURE_PLAN = """### 5.1 夹具节

⇒ **推广规则第一版**：**第一条规则**
> ⇒ **推广规则第二版**（⚠ **夹具：改号痕迹**）：
> **第二条规则**
⇒ ⇒ 📌 **推广规则第三版**：**第三条规则**
⇒ ⇒ 📌 **推广规则第二版**：**第二条规则**
⇒ **推广规则第五版**：**第五条规则**
⇒ ⇒ 📌 **推广规则第五版**：**第五条规则的另一种说法**
| **结构体检读数** | ✅ **章节号 9 个 · 推广规则定义点 4 个** |
- ⚠ **结构体检说「推广规则定义点 4 个（唯一 4）⇒ UNIQUE ⇒ 绿」**
"""



class TestFixtureReading(unittest.TestCase):
    """⚠⚠⚥ **夹具上的读数** —— ⚠ **绝对数只在这里钉**（⚠ 真仓只钉关系）。

    ⚠⚠⚥⚠§ **⚠ 夹具的形状必须像真的**（⚠ 标题是粗体、⚠ 下一行形态带 `>`、
    ⚠ 行内形态带 `📌` ⇒ ⇒ **§5.112 那层能不能看见它，全看这个**）。
    """

    @classmethod
    def setUpClass(cls):
        cls.data = RSA.audit(FIXTURE_PLAN)

    def test_the_three_calibers_are_three_different_numbers(self):
        """⚠⚠⚥ **三个口径并排** —— ⚠ 它们【不是】同一个东西。"""
        cal = self.data['calibers']
        self.assertEqual(cal[RSA.CALIBER_CANON], 3)
        self.assertEqual(cal[RSA.CALIBER_TITLED_NUMBER], 4)
        self.assertEqual(cal[RSA.CALIBER_TITLED_OCCURRENCE], 6)

    def test_the_pinned_number_escapes_the_definition_caliber(self):
        """⚠⚠⚥ **③ 行内定义（`📌`）逃逸出定义点口径**。"""
        sc = self.data['scale']
        self.assertEqual(sc['escaped_numbers'], 1)
        self.assertEqual([e['number'] for e in sc['escaped_list']], [3])
        self.assertEqual(sc['escaped_list'][0]['kind'], 'inline')

    def test_the_coverage_is_the_ratio_of_the_two_calibers(self):
        """⚠⚠⚥ **体检覆盖面** —— ⚠ 定义点口径只看得见一部分号。"""
        sc = self.data['scale']
        self.assertEqual(sc['checked_numbers'], 3)
        self.assertEqual(sc['total_numbers'], 4)
        self.assertEqual(sc['caliber_gap'], 1)
        self.assertAlmostEqual(sc['coverage_ratio'], 0.75)

    def test_the_number_space_has_a_hole(self):
        """⚠⚠⚥ **⑥ 号空间空洞** —— ⚠ 4 号从没被提过。"""
        sc = self.data['scale']
        self.assertEqual(sc['number_space_hole_list'], [4])
        self.assertEqual(sc['number_space_holes'], 1)
        self.assertEqual(sc['number_space_min'], 1)
        self.assertEqual(sc['number_space_max'], 5)

    def test_the_same_number_with_the_same_title_is_caught(self):
        """⚠⚠⚥ **④ 同号同话** —— ⚠ **两层体检都看不见它** ⇒ ⇒ 这是本波的新读数。

        ⚠⚠⚥ **⚠ 它的形状是【两个号一样 + 标题逐字一样】** ⇒ ⇒
        ⚠ **「按号找节」找不到唯一的那一条** ⇒ ⇒ 危害面。
        """
        self.assertEqual(self.data['harm']['same_number_same_title_count'], 1)
        item = self.data['harm']['same_number_same_title_list'][0]
        self.assertEqual(item['number'], 2)
        self.assertEqual(item['lines'], [4, 7])

    def test_the_same_title_is_identical_after_normalization(self):
        """⚠⚠⚥ **⚠ 归一之后必须逐字一致** —— ⚠ 否则那不是「同话」。"""
        occ = RSA.rule_occurrences(FIXTURE_PLAN)
        titles = [o['title'] for o in occ if o['number'] == 2 and o['title']]
        self.assertEqual(len(titles), 2)
        norms = set(RSA._pcp._rule_normalize_title(x) for x in titles)
        self.assertEqual(len(norms), 1)

    def test_the_different_title_is_left_to_the_other_layer(self):
        """⚠⚠⚥ **⑤ 同号两说** —— ⚠ §5.112 那层体检管这个 ⇒ ⇒ **引它，不复制**。"""
        self.assertEqual(self.data['harm']['same_number_different_title_count'], 1)
        conflicts = RSA._pcp.audit_rule_registry(FIXTURE_PLAN)['rule_title_conflicts']
        self.assertEqual([c['number'] for c in conflicts], [5])

    def test_only_the_table_row_is_a_declaration_face(self):
        """⚠⚠⚥ **⑦ 发布面只认表格行** —— ⚠ 散文里那个是【引用】不是【声明】。"""
        pb = self.data['published']
        self.assertEqual(len(pb['faces']), 2)
        self.assertEqual(pb['declaration_faces'], 1)
        self.assertTrue(pb['faces'][0]['is_table_row'])
        self.assertFalse(pb['faces'][1]['is_table_row'])

    def test_the_stale_declaration_is_reported(self):
        """⚠⚠⚥ **⚠ 声明面和实测对不上 ⇒ 必须报出来**。"""
        pb = self.data['published']
        self.assertEqual(pb['declared_definition_count'], 4)
        self.assertEqual(pb['live_definition_count'], 3)
        self.assertFalse(pb['declaration_matches_live'])
        self.assertEqual(pb['live_section_count'], 1)
        self.assertEqual(len(pb['stale_section_counts']), 1)
        self.assertEqual(pb['stale_section_counts'][0]['declared'], 9)
        self.assertEqual(pb['stale_section_counts'][0]['live'], 1)


class TestUnreadablePlan(unittest.TestCase):
    """⚠⚠⚥ **读不到 ≠ 干净** —— ⚠ 不可判不许折成「没有洞」。"""

    def test_an_unreadable_plan_is_not_clean(self):
        data = RSA.audit('')
        self.assertFalse(data['readable'])
        self.assertEqual(data['verdict'], 'UNREADABLE')
        self.assertIn('不可判', data['detail'])

    def test_an_unreadable_plan_reports_no_counts(self):
        data = RSA.audit('')
        self.assertEqual(data['calibers'], {})
        self.assertEqual(data['scale'], {})
        self.assertEqual(data['harm'], {})


class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥ **真仓** —— ⚠ **只钉不变量/关系**。

    ⚠⚠⚥⚠§ **⚠ 为什么真仓不钉绝对数**（推广规则第三百三十九版）——
      ⇒ ⇒ **每加一条规则就红 ⇒ ⇒ 那个红是【噪音】不是【信号】**
      ⇒ ⇒ ✅ **⇒ 结论只许挂在稳定的数上** ⇒ ⇒ **关系式才是稳定的**。
    """

    @classmethod
    def setUpClass(cls):
        cls.text = RSA._read_plan(str(ROOT))
        cls.data = RSA.audit(cls.text)

    def test_the_plan_is_readable(self):
        self.assertTrue(self.data['readable'])
        self.assertEqual(self.data['verdict'], 'MEASURED')

    def test_the_titled_numbers_are_never_more_than_the_occurrences(self):
        """⚠ **一个号至少一次出现 ⇒ ⇒ 带标题的号 ≤ 带标题的出现**。"""
        cal = self.data['calibers']
        self.assertLessEqual(cal[RSA.CALIBER_TITLED_NUMBER],
                             cal[RSA.CALIBER_TITLED_OCCURRENCE])

    def test_the_checked_numbers_are_within_the_definition_caliber(self):
        """⚠ **体检覆盖面不可能超过定义点口径本身**。"""
        sc = self.data['scale']
        self.assertLessEqual(sc['checked_numbers'],
                             self.data['calibers'][RSA.CALIBER_CANON])

    def test_the_scale_numbers_add_up(self):
        sc = self.data['scale']
        self.assertEqual(sc['checked_numbers'] + sc['escaped_numbers'],
                         sc['total_numbers'])
        self.assertEqual(sc['caliber_gap'],
                         sc['total_numbers']
                         - self.data['calibers'][RSA.CALIBER_CANON])

    def test_the_coverage_ratio_is_the_ratio_it_claims_to_be(self):
        sc = self.data['scale']
        if sc['total_numbers']:
            self.assertAlmostEqual(sc['coverage_ratio'],
                                   sc['checked_numbers'] / sc['total_numbers'])
        self.assertGreaterEqual(sc['coverage_ratio'], 0.0)
        self.assertLessEqual(sc['coverage_ratio'], 1.0)

    def test_the_holes_are_inside_the_number_space(self):
        """⚠⚠⚥ **⚠ 空洞只是形态**（⚠ 家规只保证「往后取号」⇒ ⇒ 空洞 ≠ 违规）。"""
        sc = self.data['scale']
        self.assertEqual(len(sc['number_space_hole_list']), sc['number_space_holes'])
        for number in sc['number_space_hole_list']:
            self.assertGreaterEqual(number, sc['number_space_min'])
            self.assertLessEqual(number, sc['number_space_max'])

    def test_every_same_title_finding_really_has_one_title(self):
        """⚠⚠⚥ **⚠ 「同号同话」必须真的同话** —— ⚠ 归一后只许一个标题。"""
        by_number = {}
        for item in RSA.rule_occurrences(self.text):
            if item['kind'] in ('canon', 'inline', 'plain') and item['title']:
                by_number.setdefault(item['number'], []).append(item)
        for found in self.data['harm']['same_number_same_title_list']:
            titles = [o['title'] for o in by_number.get(found['number'], [])]
            self.assertGreaterEqual(len(titles), 2)
            norms = set(RSA._pcp._rule_normalize_title(x) for x in titles)
            self.assertEqual(len(norms), 1)
            self.assertEqual(len(found['lines']), len(titles))

    def test_the_real_reading_carries_the_provenance_block(self):
        """⚠⚠⚥⚠§ **真仓读数也必须是【块】形状** —— ⚠ 不是夹具好看就行。"""
        data = RSA.with_provenance(self.data, RSA._parse_now('2026-10-28T06:45:00Z'))
        self.assertIn('provenance', data)
        self.assertNotIn('python_version_raw', data)
        self.assertIn('python_version_raw', data['provenance'])

    def test_the_declaration_faces_are_a_subset_of_the_faces(self):
        pb = self.data['published']
        self.assertEqual(pb['declaration_faces'],
                         len([f for f in pb['faces'] if f['is_table_row']]))

    def test_the_reading_is_serialisable(self):
        json.dumps(self.data, ensure_ascii=False)

    def test_the_provenance_is_a_block_not_a_flat_top_level(self):
        """⚠⚠⚥⚠§ **§5.177：出处必须放在【`provenance` 块】里** —— ⚠ 不许平铺在顶层。

        ⚠⚠⚥⚠§ **⚠ 为什么**（⚠ §5.173 真机实测 ＋ §5.177 真机复测）：
          ⚠ 全仓读数里 **397** 条用块形状 · ⚠ **只有 `rule_registry_scope_audit` 一家平铺**
          ⚠ ⇒ ⇒ 登记是【**精确路径**匹配】⇒ ⇒ `provenance.python_version_raw`
          ⚠ **盖不住**平铺的那条 ⇒ ⇒ 那一条读数会被算成「真变化」
          ⚠ ⇒ ⇒ **⇒ 形状统一（#128②）**
        """
        data = RSA.with_provenance(self.data, RSA._parse_now('2026-10-28T06:45:00Z'))
        self.assertIn('provenance', data)
        for key in PROVENANCE_KEYS:
            with self.subTest(key=key):
                self.assertNotIn(key, data, '⚠⚠ 出处不许平铺在顶层：%s' % key)
                self.assertIn(key, data['provenance'])

    def test_the_provenance_block_carries_every_key(self):
        """⚠ **出处块必须带全那 7 个键** —— ⚠ 少一个就少一份可对账的出处。"""
        prov = RSA.with_provenance({}, RSA._parse_now('2026-10-28T06:45:00Z'))['provenance']
        for key in PROVENANCE_KEYS:
            with self.subTest(key=key):
                self.assertTrue(str(prov.get(key) or '').strip(),
                                '⚠ 出处块缺键：%s' % key)


class TestContract(unittest.TestCase):
    """⚠⚠⚥ **⚠ 家规** —— ⚠ 形状契约。"""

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

    def test_the_script_has_no_posix_trap_shape(self):
        """⚠⚠⚥ **⚠ §5.115：仓内不许再出现 POSIX 陷阱形状**。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        bad = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
            if name in ('run', 'check_output', 'check_call'):
                bad.append(name)
        self.assertEqual(bad, [])

    def test_the_script_is_not_a_probe(self):
        """⚠⚠⚥ **⚠ 探针数仍 13** —— ⚠ 文件名不许以 `_probe.py` 结尾。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_the_script_adds_no_gate_face(self):
        """⚠⚠⚥ **⚠ 门禁面仍 41** —— ⚠ 不许自己声明判红面。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        flags = set()
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
            if name != 'add_argument':
                continue
            for arg in node.args:
                if (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                        and arg.value.startswith('--fail-on-')):
                    flags.add(arg.value)
        self.assertEqual(flags, set())

    def test_the_script_borrows_the_judges_instead_of_copying_them(self):
        """⚠⚠⚥ **⚠ 唯一实现不许复制** ⇒ ⇒ 那两个正则都得是【引】的。

        ⚠⚠⚥ **⚠ 复制一份 ⇒ 哪天 §5.103 改了形状 ⇒ 这份就静默分叉**（⚠ 假绿）。
        """
        with io.open(SCRIPT, encoding='utf-8') as fh:
            source = fh.read()
        self.assertIn('import plan_coverage_probe', source)
        self.assertNotIn('RULE_DEF_RE = re.compile', source)
        self.assertNotIn('RULE_REF_RE = re.compile', source)

    def test_the_script_puts_the_provenance_through_one_implementation(self):
        """⚠⚠⚥ **⚠ 唯一实现不许复制** ⇒ ⇒ 出处的形状只有【一份】。

        ⚠⚠⚥⚠§ **⚠ §5.177**：⚠ 合同测试以前**自己拼了一遍平铺形状**
        ⇒ ⇒ **⇒ 那是在照抄那个 bug** ⇒ ⇒ **⇒ 形状收进 `with_provenance()` 一份**
        ⇒ ⇒ **⇒ 测试与生产引同一份** ⇒ ⇒ **⇒ 改一处就够**
        """
        with io.open(SCRIPT, encoding='utf-8') as fh:
            source = fh.read()
        self.assertIn('def with_provenance(', source)
        self.assertIn('data = with_provenance(', source)
        self.assertNotIn('data.update(provenance(', source)

    def test_the_script_reports_the_scale_and_the_harm_separately(self):
        """⚠⚠⚥ **⚠ 规模 ≠ 危害** ⇒ ⇒ 必须分成两段报（⚠ 不许折成一个数）。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            source = fh.read()
        self.assertIn("'scale'", source)
        self.assertIn("'harm'", source)

    def test_the_wave_is_registered_in_the_plan(self):
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('5.137', text)
        self.assertIn('rule_registry_scope_audit.py', text)

    def test_the_rules_are_registered_in_the_plan(self):
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        for number in ('第三百五十三', '第三百五十四', '第三百五十五'):
            self.assertIn(number, text)

    def test_the_audit_is_registered_in_agents(self):
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('rule_registry_scope_audit.py', text)


if __name__ == '__main__':
    unittest.main()
