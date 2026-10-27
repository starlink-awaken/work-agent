# -*- coding: utf-8 -*-
"""**「行动页」的覆盖面审计** —— 合同测试（§5.132）

⚠⚠⚥⚠▣ **这一波问的是「§9 行动页那个守卫，⚠ 它看得见多少」**

⚠ §5.32 给 §9 行动页接了机检（`scripts/plan_coverage_probe.py`）⇒ ⇒ 四条判据：
  ① **漏项** —— 「方案产生且未完成」的待办，必须能从 §9 到达
  ② **幽灵** ③ **角度个数** ④ **条数自洽**

⚠⚠⚥⚠▣ **⚠ 实测答案**：⚠ ① 那条的覆盖面，⚠ 恰好落在判据自身认不出来的那一侧
  ⇒ ⇒ 「方案产生」的判据 = **条目正文引用了本方案文档的【文件名】**
  ⇒ ⇒ 而最近几波新写的行动项**只引【小节号】** ⇒ ⇒ ⇒ **不被漏项检查覆盖**

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带假方案文档 ＋ 假 USER-ACTIONS ＋ **注入的角度个数**
  ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**

⚠⚠⚥⚠▣ **⚠ 夹具必须【真的像那个形状】** ——
  ① **受保护**的条目（引了文件名 ⇒ ⇒ 漏项检查罩得住 ⇒ ⇒ 拿掉它守卫会红）
  ② **不受保护**的条目（只引【本方案真实存在的】小节号 ⇒ ⇒ 守卫认不出 ⇒ ⇒ **拿掉它守卫仍然绿**）
  ③ **引了外来小节号**的条目（⚠ 那不是本方案产生的 ⇒ ⇒ **不可判**）
  ④ **什么都没引**的条目（⚠ **不可判** ⇒ ⇒ **不许折成「不是方案产生的」**）
  ⑤ **前缀串味**的一对编号（⚠ `#7` 与 `#75` ⇒ ⇒ 拿掉 `#7` 不许啃坏 `#75`）
  ⑥ **带字母后缀**的编号（⚠ `9b` ⇒ ⇒ 条目不许被漏掉）

⚠⚠⚥⚠▣ **⚠ 三态不许折**：⚠「读不到」≠「没漏项」≠「不是方案产生的」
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
SCRIPT = ROOT / 'scripts' / 'action_page_coverage_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('action_page_coverage_audit',
                                                  SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()
GUARD = AUDIT.load_guard()

# ─────────────────────────────────────────── 夹具（⚠ 必须像真的）

#: ⚠⚠⚥ **⚠ 假方案文档** —— ⚠ 它的形状必须【真的像】那个要抓的形状
FIXTURE_PLAN = """# 假方案文档

### 5.1 第一小节

正文。

### 5.2 第二小节

正文里提到 §7.7 —— ⚠ 那是**外来小节号**（⚠ 本方案里没有这个标题）
⇒ ⇒ 不许算成本方案产生的。

## 9. 需要你现在就做的二件事

> 依据 §0.1 的 **2 角度** 底片。

1. 第一件事
2. 第二件事

> 当前仍待定见 `tasks/USER-ACTIONS.md`：**#1 / #2 / #3 / #7 / #75 / #9b**。已完成编号见清单状态页。

## 10. 下一节

正文。
"""

#: ⚠⚠⚥ **⚠ 假 USER-ACTIONS** —— ⚠ 六个编号各带一种引用形态
FIXTURE_ACTIONS = """- [ ] **1. 引了方案文件名的条目** —— 详见 `FAKE-PLAN.md` 的 §5.1。
- [ ] **2. 只引了本方案小节号的条目** —— 详见 §5.2。
- [ ] **3. 引了外来小节号的条目** —— 详见 §7.7。
- [ ] **4. 什么都没引的条目** —— 别处来的。
- [ ] **7. 用来测前缀串味的条目** —— 详见 `FAKE-PLAN.md`。
- [ ] **75. 三位编号的条目** —— 详见 `FAKE-PLAN.md`。
- [ ] **9b. 带字母后缀的条目** —— 详见 `FAKE-PLAN.md`。
- [x] **8. 已完成的条目** —— 详见 `FAKE-PLAN.md`。
"""

#: ⚠ 变体：⚠ **声明行上**没有**不受保护的那两条** ⇒ ⇒ 「不受保护组」为空
#: ⚠⚠⚥ **⚠ 声明行在【方案文档】里**（⚠ 不在 USER-ACTIONS 里）
#: ⚠ ⇒ ⇒ ⇒ **变体必须换【方案文档】**（⚠ 换 USER-ACTIONS 一点用都没有）
FIXTURE_PLAN_NO_UNPROTECTED = FIXTURE_PLAN.replace(
    "**#1 / #2 / #3 / #7 / #75 / #9b**", "**#1 / #7 / #75 / #9b**")

PLAN_REL = 'docs/FAKE-PLAN.md'
ACTIONS_REL = 'tasks/USER-ACTIONS.md'


class Fixture(object):
    """⚠ **搭一个假仓根**（⚠ 方案文档 ＋ USER-ACTIONS ＋ 注入的角度个数）。"""

    def __init__(self, plan_text=FIXTURE_PLAN, actions_text=FIXTURE_ACTIONS):
        self.root = Path(tempfile.mkdtemp(prefix='wa82-fixture-'))
        (self.root / 'docs').mkdir(parents=True)
        (self.root / 'tasks').mkdir(parents=True)
        (self.root / PLAN_REL).write_text(plan_text, encoding='utf-8')
        (self.root / ACTIONS_REL).write_text(actions_text, encoding='utf-8')

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def audit(self, angle_count=2, **kwargs):
        return AUDIT.audit(root=str(self.root), plan_doc=PLAN_REL,
                           actions_doc=ACTIONS_REL, angle_count=angle_count,
                           **kwargs)

    def plan_text(self):
        return (self.root / PLAN_REL).read_text(encoding='utf-8')

    def actions_text(self):
        return (self.root / ACTIONS_REL).read_text(encoding='utf-8')


# ─────────────────────────────────────────── ① 夹具自身（⚠ 夹具坏了 ⇒ 判据就废了）

class TestFixtureShape(unittest.TestCase):
    """⚠⚠⚥ **⚠ 先证明夹具【真的像那个形状】** —— ⚠ 否则后面的断言都是空的。"""

    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.cleanup)
        self.data = self.fx.audit()

    def test_the_fixture_guard_is_green(self):
        """⚠ **基线必须是绿的** —— ⚠ 不然「拿掉一条还绿吗」这个问题没有意义。"""
        self.assertEqual(self.data['guard']['verdict'], 'CONSISTENT')

    def test_the_fixture_counts_the_items(self):
        counts = self.data['counts']
        self.assertEqual(counts['items_total'], 8)
        self.assertEqual(counts['pending_total'], 7)
        self.assertEqual(counts['done_total'], 1)

    def test_the_fixture_declares_six_ids(self):
        self.assertEqual(self.data['counts']['declared_total'], 6)

    def test_the_fixture_protected_and_unprotected_are_both_present(self):
        """⚠⚠⚥ **⚠ 两组都必须在** —— ⚠ 没有对照组 ⇒ ⇒ 「危害」就没有对照。"""
        declared = self.data['declared']
        self.assertEqual(declared['protected'], ['1', '7', '9b', '75'])
        self.assertEqual(declared['unprotected'], ['2', '3'])

    def test_the_fixture_has_no_machine_relative_path(self):
        """⚠⚠⚥ **⚠ 夹具不许引用这台机的真状态**（⚠ 否则两台机跑出来的数不一样）。"""
        for text in (FIXTURE_PLAN, FIXTURE_ACTIONS, FIXTURE_PLAN_NO_UNPROTECTED):
            self.assertNotIn('~/', text)
            self.assertNotIn(str(ROOT), text)

    def test_the_readings_are_json_serialisable(self):
        payload = json.dumps(self.data, ensure_ascii=False, sort_keys=True)
        self.assertTrue(payload)


# ─────────────────────────────────────────── ② 覆盖面三分

class TestCitationShape(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 三种形态必须分开**（⚠ 折成一种就是假读数）。"""

    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.cleanup)
        self.sections = AUDIT.plan_section_numbers(self.fx.plan_text())

    def test_a_file_citation_is_recognised(self):
        shape = AUDIT.citation_shape('详见 `FAKE-PLAN.md`。', 'FAKE-PLAN.md',
                                     self.sections)
        self.assertEqual(shape['shape'], 'cites_plan_file')

    def test_a_section_only_citation_is_recognised(self):
        shape = AUDIT.citation_shape('详见 §5.2。', 'FAKE-PLAN.md', self.sections)
        self.assertEqual(shape['shape'], 'cites_plan_section_only')
        self.assertEqual(shape['cites_plan_section'], ['5.2'])

    def test_a_foreign_section_is_not_a_section_citation(self):
        """⚠⚠⚥ **⚠ 外来小节号不许算成本方案产生的**（⚠ 那是别的仓的号）。"""
        shape = AUDIT.citation_shape('详见 §7.7。', 'FAKE-PLAN.md', self.sections)
        self.assertEqual(shape['shape'], 'cites_nothing')
        self.assertEqual(shape['cites_plan_section'], [])

    def test_nothing_cited_is_undecidable_not_absent(self):
        """⚠⚠⚥ **⚠ 什么都没引 ⇒ ⇒ 不可判**（⚠ 不许折成「不是方案产生的」）。"""
        shape = AUDIT.citation_shape('别处来的。', 'FAKE-PLAN.md', self.sections)
        self.assertEqual(shape['shape'], 'cites_nothing')

    def test_a_file_citation_wins_over_a_section(self):
        shape = AUDIT.citation_shape('详见 `FAKE-PLAN.md` 的 §5.1。', 'FAKE-PLAN.md',
                                     self.sections)
        self.assertEqual(shape['shape'], 'cites_plan_file')

    def test_the_section_ref_boundary_is_enforced(self):
        """⚠⚠⚥ **⚠ 小节号要卡边界** —— ⚠ `§5.1.` 不是 `§5.1`（⚠ 那个尾点不是号的一部分）。"""
        self.assertEqual(AUDIT.SECTION_REF_RE.findall('见 §5.1. 下一句'), [])

    def test_a_longer_section_number_is_not_truncated(self):
        """⚠⚠⚥ **⚠ 不许把 `§5.10` 切成 `§5.1`**（⚠ 那是两个不同的号）。"""
        self.assertEqual(AUDIT.SECTION_REF_RE.findall('见 §5.10'), ['5.10'])


class TestPlanSectionNumbers(unittest.TestCase):
    """⚠⚠⚥ **⚠ 本方案【真实存在】的小节号** —— ⚠ 只认标题行。"""

    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.cleanup)

    def test_headings_are_recognised(self):
        sections = AUDIT.plan_section_numbers(self.fx.plan_text())
        self.assertIn('5.1', sections)
        self.assertIn('5.2', sections)

    def test_a_body_only_section_is_not_recognised(self):
        """⚠⚠⚥ **⚠ 正文里出现的号可能是【外来】的** ⇒ ⇒ 只认标题行。"""
        sections = AUDIT.plan_section_numbers(self.fx.plan_text())
        self.assertNotIn('7.7', sections)

    def test_an_empty_plan_has_no_sections(self):
        self.assertEqual(AUDIT.plan_section_numbers(''), set())
        self.assertEqual(AUDIT.plan_section_numbers(None), set())


class TestItemBodies(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 条目解析必须与守卫【同一口径】**（⚠ 用守卫自己的正则）。"""

    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.cleanup)

    def test_the_item_count_matches_the_guard(self):
        """⚠⚠⚥ **⚠ 本判据数出来的条目数，⚠ 必须和守卫数出来的一样**。"""
        bodies = AUDIT.item_bodies(self.fx.actions_text(), GUARD)
        guard_items = GUARD.parse_action_items(self.fx.actions_text(),
                                               'FAKE-PLAN.md')
        self.assertEqual(len(bodies), len(guard_items['ids']))

    def test_a_lettered_id_is_not_lost(self):
        """⚠⚠⚥ **⚠ `9b` 这种带字母后缀的编号，⚠ 不许被漏掉**（⚠ 仓里真有其事）。"""
        bodies = AUDIT.item_bodies(self.fx.actions_text(), GUARD)
        self.assertIn('9b', [item['id'] for item in bodies])

    def test_the_done_flag_is_read(self):
        bodies = AUDIT.item_bodies(self.fx.actions_text(), GUARD)
        done = [item['id'] for item in bodies if item['done']]
        self.assertEqual(done, ['8'])

    def test_an_empty_actions_file_has_no_bodies(self):
        self.assertEqual(AUDIT.item_bodies('', GUARD), [])


# ─────────────────────────────────────────── ③ ⚠ 危害：拿掉一条还绿吗

class TestDropExperiment(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 本波的核心** —— ⚠ 「拿掉一条，守卫还绿吗」。

    ⚠⚠⚥ **⚠ 对照组必须同批跑** ⇒ ⇒ 任何【与编号无关】的红会同时出现在两组
    ⇒ ⇒ ⇒ **⇒⇒⇒ 于是对比仍然成立**
    """

    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.cleanup)
        self.data = self.fx.audit()
        self.drop = self.data['drop_experiment']

    def test_the_drop_experiment_covers_both_groups(self):
        """⚠⚠⚥ **⚠ 受保护组与不受保护组必须在【同一批】里跑**。"""
        self.assertTrue(self.drop['protected'])
        self.assertTrue(self.drop['unprotected'])

    def test_dropping_a_protected_id_is_detected(self):
        """⚠⚠⚥ **⚠ 受保护的：拿掉它 ⇒ ⇒ 守卫必须变红**（⚠ 这才是「被覆盖」）。"""
        for item in self.drop['protected']:
            self.assertEqual(item['verdict_after_drop'], 'DRIFTED',
                             '⚠ 受保护的 %s 拿掉后守卫居然没红' % item['id'])

    def test_dropping_an_unprotected_id_is_not_detected(self):
        """⚠⚠⚥⚠▣ **⚠ 这就是本波的危害** —— ⚠ 不受保护的：拿掉它守卫**仍然绿**。"""
        for item in self.drop['unprotected']:
            self.assertNotEqual(item['verdict_after_drop'], 'DRIFTED',
                                '⚠ 不受保护的 %s 拿掉后守卫居然红了 ⇒ ⇒ '
                                '危害不成立' % item['id'])

    def test_the_detected_flag_is_true(self):
        self.assertIs(self.drop['drop_detected_for_all_protected'], True)

    def test_the_undetected_flag_is_true(self):
        self.assertIs(self.drop['drop_undetected_for_all_unprotected'], True)

    def test_an_empty_group_is_none_not_false(self):
        """⚠⚠⚥ **⚠ 三态不许折** —— ⚠ 组是空的 ⇒ ⇒ `None`（⚠ 不许是 `False`）。"""
        fx = Fixture(plan_text=FIXTURE_PLAN_NO_UNPROTECTED)
        self.addCleanup(fx.cleanup)
        data = fx.audit()
        self.assertEqual(data['drop_experiment']['unprotected'], [])
        self.assertIsNone(data['drop_experiment']['drop_undetected_for_all_unprotected'])

    def test_dropping_leaves_the_other_ids_untouched(self):
        """⚠⚠⚥⚠▣ **⚠ 除了那一个编号，⚠ 声明行其余的编号一个都不许动**。"""
        plan_text = self.fx.plan_text()
        before = AUDIT.declared_ids_in_line(self._decl_line(plan_text), GUARD)
        after = AUDIT.declared_ids_in_line(
            self._decl_line(AUDIT.drop_from_declaration(plan_text, GUARD, '2')),
            GUARD)
        self.assertEqual(after, before - set(['2']))

    def test_the_prefix_collision_does_not_corrupt(self):
        """⚠⚠⚥⚠▣ **⚠ `#7` 不许啃坏 `#75`**（⚠ 那会让守卫因为【别的原因】变红 ⇒ ⇒ 假抓住）。"""
        plan_text = self.fx.plan_text()
        tampered = AUDIT.drop_from_declaration(plan_text, GUARD, '7')
        after = AUDIT.declared_ids_in_line(self._decl_line(tampered), GUARD)
        self.assertIn('75', after)
        self.assertNotIn('7', after)
        self.assertNotIn('5', after)

    def test_dropping_an_absent_id_returns_none(self):
        """⚠⚠⚥ **⚠ 拿掉一个【不在声明行上】的编号 ⇒ ⇒ 什么都不该变**。"""
        plan_text = self.fx.plan_text()
        self.assertIsNone(AUDIT.drop_from_declaration(plan_text, GUARD, '999'))

    def test_declared_ids_in_line_finds_exactly_the_declared_ids(self):
        """⚠⚠⚥⚠▣ **⚠ 声明行上的编号必须【一个不多一个不少】**。

        ⚠ **多认** ⇒ ⇒ 假读数；⚠ **漏认** ⇒ ⇒ 那个实验就【什么都没测】
        """
        line = self._decl_line(self.fx.plan_text())
        self.assertEqual(AUDIT.declared_ids_in_line(line, GUARD),
                         set(['1', '2', '3', '7', '75', '9b']))

    def test_a_plan_without_a_section_nine_returns_none(self):
        self.assertIsNone(AUDIT.drop_from_declaration('# 没有 §9\n', GUARD, '2'))

    def _decl_line(self, text):
        """⚠ 声明行（⚠ 守卫自己认的那种行）。"""
        section = GUARD.SECTION9_RE.search(text or '')
        self.assertIsNotNone(section)
        for line in section.group(0).split('\n'):
            if GUARD.UA_DECL_RE.search(line):
                return line
        raise AssertionError('⚠ 声明行不见了')


# ─────────────────────────────────────────── ④ 覆盖面读数

class TestCoverageReadings(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 「绿」比它的覆盖面宽** —— ⚠ 那个差集才是那个洞。"""

    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.cleanup)
        self.data = self.fx.audit()

    def test_the_three_buckets_are_disjoint(self):
        """⚠⚠⚥ **⚠ 三个桶不许互相重叠**（⚠ 重叠就是假读数）。"""
        coverage = self.data['coverage']
        a = set(coverage['pending_citing_plan_file'])
        b = set(coverage['pending_citing_plan_section_only'])
        c = set(coverage['pending_citing_nothing'])
        self.assertEqual(a & b, set())
        self.assertEqual(a & c, set())
        self.assertEqual(b & c, set())

    def test_the_three_buckets_are_exhaustive(self):
        """⚠⚠⚥ **⚠ 三个桶加起来必须等于【全部挂着的】**（⚠ 漏一条就是漏判）。"""
        coverage = self.data['coverage']
        union = (set(coverage['pending_citing_plan_file'])
                 | set(coverage['pending_citing_plan_section_only'])
                 | set(coverage['pending_citing_nothing']))
        self.assertEqual(len(union), self.data['counts']['pending_total'])

    def test_the_guard_does_not_cover_all_pending(self):
        """⚠⚠⚥⚠▣ **⚠ 这就是本波那个洞** —— ⚠ 守卫盖不住全部挂着的。"""
        self.assertIs(self.data['coverage']['guard_covers_all_pending'], False)

    def test_the_beyond_scope_number(self):
        coverage = self.data['coverage']
        self.assertEqual(
            coverage['pending_beyond_guard_claimed_scope'],
            self.data['counts']['pending_total']
            - self.data['counts']['guard_plan_pending_total'])

    def test_the_file_bucket_is_the_guard_plan_pending(self):
        """⚠⚠⚥ **⚠ 夹具里也必须【逐字相等】**。

        ⚠⚠⚥ **⚠ 不然「口径漂了」在夹具里看不出来**（⚠ 只在真仓上才暴露）
        """
        self.assertEqual(self.data['coverage']['pending_citing_plan_file'],
                         self.data['guard']['plan_pending_ids'])

    def test_pending_not_on_action_page_is_pending_minus_declared(self):
        """⚠⚠⚥ **⚠ 那个最贴近用户的读数** —— ⚠ 页上没列的待办。"""
        coverage = self.data['coverage']
        pending = (set(coverage['pending_citing_plan_file'])
                   | set(coverage['pending_citing_plan_section_only'])
                   | set(coverage['pending_citing_nothing']))
        declared = set(self.data['guard']['declared_ids'])
        self.assertEqual(set(coverage['pending_not_on_action_page']),
                         pending - declared)

    def test_the_provenance_is_present(self):
        prov = self.data['provenance']
        self.assertIn('measured_from', prov)
        self.assertIn('machine_id', prov)


# ─────────────────────────────────────────── ⑤ 不可判

class TestUnverifiable(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 「读不到」≠「没有」**（⚠ §5.60 家族）。"""

    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.cleanup)

    def test_a_missing_plan_doc_is_unverifiable(self):
        (self.fx.root / PLAN_REL).unlink()
        data = self.fx.audit()
        self.assertEqual(data['verdict'], 'UNVERIFIABLE')
        self.assertNotIn('counts', data)

    def test_a_missing_actions_doc_is_unverifiable(self):
        (self.fx.root / ACTIONS_REL).unlink()
        data = self.fx.audit()
        self.assertEqual(data['verdict'], 'UNVERIFIABLE')
        self.assertNotIn('counts', data)

    def test_unverifiable_is_not_zero(self):
        """⚠⚠⚥ **⚠ 不可判不许折成 0 / 空**（⚠ 那是「读不到」冒充「没有」）。"""
        (self.fx.root / PLAN_REL).unlink()
        data = self.fx.audit()
        self.assertNotEqual(data.get('counts', {}).get('pending_total'), 0)


# ─────────────────────────────────────────── ⑥ 真仓断言

class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言**（⚠ hermetic 夹具之外，⚠ 还要钉住真仓的事实）。

    ⚠⚠⚥ **⚠ 这些断言不许依赖本仓的 .git** ——
    ⚠ **⚠ 变异 harness 的 clone() 故意不带 .git** ⇒ ⇒ 依赖 git 的断言会 exit 128。

    ⚠⚠⚥⚠▣ **⚠ 而且不许依赖【本机产物】**（⚠ 推广规则第三百三十版）。
    """

    @classmethod
    def setUpClass(cls):
        cls.data = AUDIT.audit(root=str(ROOT))

    def test_the_guard_is_consistent_on_this_repo(self):
        """⚠⚠⚥ **⚠ 真仓上的守卫必须还是绿的**（⚠ 不然这一波的判据在报假红）。"""
        self.assertEqual(self.data['guard']['verdict'], 'CONSISTENT')

    def test_the_angle_count_is_the_guard_own(self):
        """⚠⚠⚥⚠▣ **⚠ 角度个数必须是【守卫自己算的】**（⚠ 写死 ＝ 造假红）。

        ⚠⚠⚥ **⚠ 上一波就踩过这个**（⚠ 写死 `9` ⇒ ⇒ 凭空造出一个红）
        ⇒ ⇒ ⇒ 所以这里拿**守卫自己那一遍**当尺子
        """
        base = GUARD.audit(str(ROOT))
        self.assertEqual(self.data['guard']['angle_count'],
                         len(base.get('angles') or []))

    def test_the_file_bucket_equals_the_guard_plan_pending(self):
        """⚠⚠⚥⚠▣ **⚠ 口径必须与守卫一致** —— ⚠ 「引了文件名」的那批
        ⇒ ⇒ 必须**逐字等于**守卫自己算的 `pending_plan_ids`。"""
        self.assertEqual(self.data['coverage']['pending_citing_plan_file'],
                         self.data['guard']['plan_pending_ids'])

    def test_the_pending_count_matches_the_guard(self):
        """⚠⚠⚥ **⚠ 本判据数出来的条目数，⚠ 必须和守卫数出来的一样**。"""
        self.assertEqual(self.data['counts']['pending_total'],
                         self.data['guard']['items_pending'])
        self.assertEqual(self.data['counts']['items_total'],
                         self.data['guard']['items_total'])
        self.assertEqual(self.data['counts']['done_total'],
                         self.data['guard']['items_done'])

    def test_the_declared_ids_match_the_guard(self):
        self.assertEqual(self.data['counts']['declared_total'],
                         len(self.data['guard']['declared_ids']))

    def test_the_three_buckets_are_disjoint(self):
        coverage = self.data['coverage']
        a = set(coverage['pending_citing_plan_file'])
        b = set(coverage['pending_citing_plan_section_only'])
        c = set(coverage['pending_citing_nothing'])
        self.assertEqual(a & b, set())
        self.assertEqual(a & c, set())
        self.assertEqual(b & c, set())

    def test_the_buckets_are_exhaustive(self):
        coverage = self.data['coverage']
        union = (set(coverage['pending_citing_plan_file'])
                 | set(coverage['pending_citing_plan_section_only'])
                 | set(coverage['pending_citing_nothing']))
        self.assertEqual(len(union), self.data['counts']['pending_total'])

    def test_the_guard_pending_is_inside_the_file_bucket(self):
        """⚠⚠⚥ **⚠ 守卫认的那批，⚠ 必须落在「引了文件名」这个桶里**（⚠ 反过来才是 bug）。"""
        guard_ids = set(self.data['guard']['plan_pending_ids'])
        file_bucket = set(self.data['coverage']['pending_citing_plan_file'])
        self.assertTrue(guard_ids.issubset(file_bucket))

    def test_the_beyond_scope_number(self):
        coverage = self.data['coverage']
        self.assertEqual(
            coverage['pending_beyond_guard_claimed_scope'],
            self.data['counts']['pending_total']
            - self.data['counts']['guard_plan_pending_total'])

    def test_pending_not_on_action_page_is_pending_minus_declared(self):
        coverage = self.data['coverage']
        pending = (set(coverage['pending_citing_plan_file'])
                   | set(coverage['pending_citing_plan_section_only'])
                   | set(coverage['pending_citing_nothing']))
        declared = set(self.data['guard']['declared_ids'])
        self.assertEqual(set(coverage['pending_not_on_action_page']),
                         pending - declared)

    def test_every_protected_drop_is_detected(self):
        """⚠⚠⚥⚠▣ **⚠ 受保护的每一条，⚠ 拿掉都必须让守卫变红**。"""
        for item in self.data['drop_experiment']['protected']:
            self.assertEqual(item['verdict_after_drop'], 'DRIFTED',
                             '⚠ 受保护的 %s 拿掉后守卫居然没红' % item['id'])

    def test_no_unprotected_drop_is_detected(self):
        """⚠⚠⚥⚠▣ **⚠ 不受保护的每一条，⚠ 拿掉都【不许】让守卫变红**
        （⚠ 而它【是】在页上的 ⇒ ⇒ ⇒ 页上那条，⚠ 没人罩着）。"""
        for item in self.data['drop_experiment']['unprotected']:
            self.assertNotEqual(item['verdict_after_drop'], 'DRIFTED',
                                '⚠ 不受保护的 %s 拿掉后守卫居然红了' % item['id'])

    def test_the_readings_are_json_serialisable(self):
        payload = json.dumps(self.data, ensure_ascii=False, sort_keys=True)
        self.assertTrue(payload)

    def test_the_provenance_is_present(self):
        prov = self.data['provenance']
        self.assertIn('measured_from', prov)
        self.assertIn('machine_id', prov)


# ─────────────────────────────────────────── ⑦ 仓规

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

    def test_the_script_does_not_copy_the_guard_implementation(self):
        """⚠⚠⚥⚠▣ **⚠ 守卫那份实现必须被【引】，⚠ 不许被【复制】** ——
        ⚠ 复制 ⇒ ⇒ 新判据会自己漂 ⇒ ⇒ ⇒ 那就是【第二个真相】。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            source = fh.read()
        for body in ('[ xX]', r'[\w/#.-]', r'(?<![\w/#.-])'):
            self.assertNotIn(body, source,
                             '⚠ 守卫那份正则被复制进本判据了 ⇒ ⇒ 第二个真相')
        for name in ('guard.ACTION_ITEM_RE', 'guard.ACTION_REF_RE',
                     'guard.ACTION_BARE_REF_RE'):
            self.assertIn(name, source,
                          '⚠ 本判据必须在【引】守卫那份正则')

    def test_the_wave_is_registered_in_the_plan(self):
        """⚠⚠⚥⚠▣ **⚠ 这一波必须被【登记】**（⚠ 判据不在文档里 ＝ 没这回事）。"""
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('5.132', text)
        self.assertIn('action_page_coverage_audit.py', text)

    def test_the_rules_are_registered_in_the_plan(self):
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        for number in ('第三百三十七', '第三百三十八'):
            self.assertIn(number, text)

    def test_the_audit_is_registered_in_agents(self):
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('scripts/action_page_coverage_audit.py', text)
        self.assertIn('tests/test_action_page_coverage_audit.py', text)

    def test_the_user_actions_entry_exists(self):
        actions = ROOT / 'tasks' / 'USER-ACTIONS.md'
        with io.open(actions, encoding='utf-8') as fh:
            text = fh.read()
        # ⚠⚠⚥ USER-ACTIONS 的条目编号形态是 `**76.`
        self.assertRegex(text, r'(?m)^- \[.\] \*\*76\. ')

    def test_the_ci_workflow_runs_this_contract_test(self):
        workflow = ROOT / '.github' / 'workflows' / 'project-check.yml'
        with io.open(workflow, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('test_action_page_coverage_audit.py', text)

    def test_the_mutation_layer_is_registered(self):
        harness = ROOT / 'scripts' / 'mutation_harness.py'
        with io.open(harness, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('S5132_MUTS', text)
        self.assertIn("'s5132'", text)


if __name__ == '__main__':
    unittest.main()
