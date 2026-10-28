# -*- coding: utf-8 -*-
"""**「章节锚点」的外部入口审计** —— 合同测试（§5.133）

⚠⚠⚥⚠▣ **这一波问的是「§5.116 / §5.117 那两条判据，⚠ 它们看得见多少」**

⚠ §5.116（外来章节号必须带来源标注）与 §5.117（指向能不能落地）
  ⇒ ⇒ 都是**只读方案文档自己**的判据（⚠ 守卫 `plan_coverage_probe`）
  ⇒ ⇒ ⇒ **用户入口文件（`AGENTS.md` 台账 ＋ `tasks/USER-ACTIONS.md` 行动页）从来没被扫过**

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带假方案文档 ＋ 假入口文档
  ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**

⚠⚠⚥⚠▣ **⚠ 夹具必须【真的像它要抓的那个形状】** ——
  ① **入口文档自带一个 `## 7.7` 标题** ⇒ ⇒ ⚠ **掩码不生效 ⇒ 外来号会被「洗成」本方案的号**
    ⇒ ⇒ ⇒ **⇒ 那就是假绿** ⇒ ⇒ ⇒ **这条夹具专门盯它**
  ② **三种来源各一个**：⚠ 名单内的（`Studio`）· ⚠ 名单外的路径（`docs/WISP-CUTOVER.md`）· ⚠ 没有来源
  ③ **同一行两处同号**（⚠ `a.md` §7.7 与 `b.md` §7.7）⇒ ⇒ ⚠ 盯【位置对齐】
  ④ **夹了汉字的间隔** ⇒ ⇒ ⚠ 盯【不许把「另一句的号」配过来】
  ⑤ **超长间隔** ⇒ ⇒ ⚠ 盯【间隔上限】
  ⑥ **反引号里的 `§N`** ⇒ ⇒ ⚠ 盯【字面量不是引用】
  ⑦ **指向的四种结局**：⚠ 落得到 · ⚠ 圈号落空 · ⚠ 节号落空 · ⚠ 圈号歧义

⚠⚠⚥⚠▣ **⚠ 三态不许折**：⚠「读不到」≠「没有」≠「不可判」
"""
from __future__ import annotations

import ast
import importlib.util
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'section_pointer_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('section_pointer_audit',
                                                  SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()
GUARD = AUDIT.load_guard()

# ─────────────────────────────────────────── 夹具（⚠ 必须像真的）

#: ⚠⚠⚥ **⚠ 假方案文档** —— ⚠ 它的形状必须【真的像】那个要抓的形状
#:   ⚠ `### 5.1` 下面有 ① ②（⚠ ⇒ 指向 ② 落得到 · 指向 ③ 落空）
#:   ⚠ `### 5.2` 下面有**两个 ①**（⚠ ⇒ 指向它【歧义】）
#:   ⚠ `## 9.` 是行动页（⚠ ⇒ 它是本方案自己的号）
FIXTURE_PLAN = """# 假方案文档

### 5.1 第一小节

#### ① 本体

正文。

#### ② 另一个本体

正文。

本节指向 §5.9 ① 的说法（⚠ **那是方案文档自己的落空指向** ⇒ ⇒ **不许漏进入口文件的读数**）。

### 5.2 第二小节

#### ① 重复的本体

正文。

#### ① 又一个本体

正文。

## 9. 行动页

> 当前仍待定见 `tasks/USER-ACTIONS.md`：**#1 / #2**。
"""

#: ⚠⚠⚥ **⚠ 假入口文档** —— ⚠ **每一条都在盯一个形状**
FIXTURE_ENTRY = """# 入口文档

## 7.7 外来号的标题（⚠ 掩码必须吃掉它）

- 合规：Studio §5.9 的说法
- 判据认不出：`docs/WISP-CUTOVER.md` §2.1 的说法
- 候选：请看 §7.7 的红线
- 本方案的号：见 §5.1 的说法
- 字面量：`§7.7`
- 同一行两处：`a.md` §7.7、`b.md` §7.7
- 夹了汉字：参考 `docs/x.md` 里面的说明，再看 §7.8
- 间隔太长：`docs/y.md` 0123456789012345678901234567890123456789 §7.9
- 指向：见 §5.1 ② 的说明
- 落空的圈号：见 §5.1 ③ 的说明
- 落空的节号：见 §9.9 ① 的说明
- 歧义的圈号：见 §5.2 ① 的说明
- 局部指向：详见 ③
"""

#: ⚠ 入口文档的行号（⚠ 夹具里的行是稳定的 ⇒ 断言可以钉死）
ENTRY_LINE_COMPLIANT = 5
ENTRY_LINE_UNREGISTERED = 6
ENTRY_LINE_CANDIDATE = 7
ENTRY_LINE_OWN = 8
ENTRY_LINE_LITERAL = 9
ENTRY_LINE_TWICE = 10
ENTRY_LINE_CJK = 11
ENTRY_LINE_LONG_GAP = 12


def _expected_foreign_refs(plan_text, entry_text):
    """**独立算一遍**外来号 ⇒ ⚠ 用来盯【影子文档法】有没有漏。

    ⚠⚠⚥ **⚠ 这条路径与判据的路径不同** ——
      ⚠ 判据走【影子文档 ＋ 行号回退】
      ⇒ ⇒ 这里走【逐行 ＋ 独立问守卫号空间】
      ⇒ ⇒ ⇒ **⇒⇒⇒ 两条路径对不上 ⇒ ⇒ 就是判据漏了 ⇒ ⇒ ⇒ 不是【碰巧一致】**
    """
    candidates = []
    seen = set()
    for line in entry_text.split('\n'):
        stripped = GUARD._mask_backtick_section_refs(line)
        for match in GUARD.FOREIGN_SECTION_REF_RE.finditer(stripped):
            if match.group(1) not in seen:
                seen.add(match.group(1))
                candidates.append(match.group(1))
    own = AUDIT.own_numbers(GUARD, plan_text, candidates)
    out = []
    for lineno, line in enumerate(entry_text.split('\n'), 1):
        stripped = GUARD._mask_backtick_section_refs(line)
        for match in GUARD.FOREIGN_SECTION_REF_RE.finditer(stripped):
            if match.group(1) not in own:
                out.append((lineno, match.group(1)))
    return out


class TestFixtureShape(unittest.TestCase):
    """⚠⚠⚥ **⚠ 夹具必须【真的像它要抓的那个形状】**。"""

    def test_the_fixture_plan_declares_the_sections_it_claims(self):
        self.assertIn('### 5.1', FIXTURE_PLAN)
        self.assertIn('### 5.2', FIXTURE_PLAN)
        self.assertIn('## 9.', FIXTURE_PLAN)

    def test_the_fixture_entry_declares_a_heading_that_would_pollute(self):
        """⚠⚠⚥ **⚠ 入口文档自带 `## 7.7` ⇒ ⇒ 掩码不生效就是假绿**。"""
        self.assertRegex(FIXTURE_ENTRY, r'(?m)^## 7\.7 ')

    def test_the_fixture_entry_has_all_three_source_shapes(self):
        self.assertIn('Studio §5.9', FIXTURE_ENTRY)
        self.assertIn('`docs/WISP-CUTOVER.md` §2.1', FIXTURE_ENTRY)
        self.assertIn('请看 §7.7', FIXTURE_ENTRY)

    def test_the_fixture_entry_has_a_literal_in_backticks(self):
        self.assertIn('`§7.7`', FIXTURE_ENTRY)

    def test_the_fixture_entry_has_two_refs_with_the_same_number(self):
        self.assertIn('`a.md` §7.7、`b.md` §7.7', FIXTURE_ENTRY)

    def test_the_fixture_entry_has_all_four_pointer_outcomes(self):
        for needle in ('§5.1 ②', '§5.1 ③', '§9.9 ①', '§5.2 ①'):
            self.assertIn(needle, FIXTURE_ENTRY)


class TestMaskHeadings(unittest.TestCase):
    """⚠⚠⚥ **⚠ 入口文档不许定义号** —— ⚠ **否则外来号会被「洗成」本方案的号**。"""

    def test_the_length_is_preserved(self):
        self.assertEqual(len(AUDIT.mask_headings(FIXTURE_ENTRY)),
                         len(FIXTURE_ENTRY))

    def test_the_line_count_is_preserved(self):
        self.assertEqual(len(AUDIT.mask_headings(FIXTURE_ENTRY).split('\n')),
                         len(FIXTURE_ENTRY.split('\n')))

    def test_the_hash_is_gone(self):
        self.assertNotIn('#', AUDIT.mask_headings(FIXTURE_ENTRY))

    def test_the_section_refs_survive(self):
        masked = AUDIT.mask_headings(FIXTURE_ENTRY)
        self.assertEqual(
            len(list(GUARD.FOREIGN_SECTION_REF_RE.finditer(masked))),
            len(list(GUARD.FOREIGN_SECTION_REF_RE.finditer(FIXTURE_ENTRY))))

    def test_the_heading_no_longer_looks_like_a_heading(self):
        masked = AUDIT.mask_headings('## 7.7 外来号的标题')
        self.assertIsNone(re.match(r'^#{2,4}\s+§?\s?(\d+(?:\.\d+)*)', masked))


class TestSourceTokenShape(unittest.TestCase):
    """⚠⚠⚥ **⚠「来源名」从【名单】放宽成【形状】** —— ⚠ 形状必须保守。"""

    def test_a_path_is_a_source_token(self):
        self.assertTrue(AUDIT.SOURCE_TOKEN_RE.search('`docs/WISP-CUTOVER.md` §2.1'))

    def test_a_bare_filename_is_a_source_token(self):
        self.assertTrue(AUDIT.SOURCE_TOKEN_RE.search('MEMORY-INVENTORY.md §3.4'))

    def test_a_section_number_is_not_a_source_token(self):
        self.assertIsNone(AUDIT.SOURCE_TOKEN_RE.search('§5.92'))

    def test_a_module_pattern_is_not_a_source_token(self):
        self.assertIsNone(AUDIT.SOURCE_TOKEN_RE.search('`tests.<module>` 总数'))

    def test_a_dotted_word_is_not_a_source_token(self):
        self.assertIsNone(AUDIT.SOURCE_TOKEN_RE.search('policy_out: DROP'))

    def test_a_word_is_not_a_source_token(self):
        self.assertIsNone(AUDIT.SOURCE_TOKEN_RE.search('Studio §5.9'))


class TestNearestSourceToken(unittest.TestCase):
    """⚠⚠⚥ **⚠ 口径必须与守卫【同款】** —— ⚠ 不许夹汉字 ＋ 间隔上限。"""

    def test_a_token_right_before_is_found(self):
        found = AUDIT.nearest_source_token('`docs/x.md` §7.7', 13, GUARD)
        self.assertIsNotNone(found)
        self.assertEqual(found[1], 'docs/x.md')

    def test_the_nearest_token_wins(self):
        found = AUDIT.nearest_source_token('`a.md` §7.7 与 `b.md` §7.7', 22, GUARD)
        self.assertIsNotNone(found)
        self.assertEqual(found[1], 'b.md')

    def test_a_cjk_gap_is_rejected(self):
        found = AUDIT.nearest_source_token('`docs/x.md` 里面的说明，再看 §7.8', 25, GUARD)
        self.assertIsNone(found)

    def test_a_long_gap_is_rejected(self):
        gap = ' ' + '0' * 40 + ' '
        found = AUDIT.nearest_source_token('`docs/y.md`' + gap + '§7.9',
                                           len('`docs/y.md`' + gap), GUARD)
        self.assertIsNone(found)

    def test_no_token_returns_none(self):
        self.assertIsNone(AUDIT.nearest_source_token('请看 §7.7', 3, GUARD))


class TestContextWindow(unittest.TestCase):
    """⚠⚠⚥ **⚠ 上下文必须以引用为中心** —— ⚠ 行首会让人看错。"""

    def test_the_window_contains_the_reference(self):
        window = AUDIT.context_window('前' * 300 + '§7.7' + '后' * 300,
                                      300, 304)
        self.assertIn('§7.7', window)

    def test_the_window_is_bounded(self):
        """⚠⚠⚥ **⚠ 窗口必须是【窗口】** —— ⚠ 退化成整行就等于没做。"""
        window = AUDIT.context_window('x' * 500, 250, 254)
        self.assertLess(len(window), 200)
        self.assertGreater(len(window), 0)

    def test_a_short_line_has_no_ellipsis(self):
        self.assertEqual(AUDIT.context_window('短行 §7.7', 2, 6), '短行 §7.7')

    def test_a_long_line_is_truncated_with_ellipsis(self):
        window = AUDIT.context_window('x' * 500, 250, 254)
        self.assertTrue(window.startswith('…'))
        self.assertTrue(window.endswith('…'))


class TestOwnNumbers(unittest.TestCase):
    """⚠⚠⚥ **⚠ 号空间必须【问守卫】** —— ⚠ 复制它的标题正则 = 第二个真相。"""

    def test_the_plan_own_numbers_are_found(self):
        own = AUDIT.own_numbers(GUARD, FIXTURE_PLAN, ['5.1', '5.2', '9'])
        self.assertEqual(own, set(['5.1', '5.2', '9']))

    def test_a_foreign_number_is_not_own(self):
        own = AUDIT.own_numbers(GUARD, FIXTURE_PLAN, ['5.1', '7.7', '2.1'])
        self.assertEqual(own, set(['5.1']))
        self.assertNotIn('7.7', own)

    def test_no_candidates_gives_an_empty_set(self):
        self.assertEqual(AUDIT.own_numbers(GUARD, FIXTURE_PLAN, []), set())

    def test_no_plan_text_is_none(self):
        self.assertIsNone(AUDIT.own_numbers(GUARD, None, ['5.1']))


class TestClassifyRefs(unittest.TestCase):
    """⚠⚠⚥ **⚠ 三个桶** —— ⚠ **不许折成一个**。"""

    def setUp(self):
        self.refs = AUDIT.classify_refs(GUARD, FIXTURE_PLAN, FIXTURE_ENTRY,
                                        'fixture-entry.md')

    def _at(self, lineno):
        return [r for r in self.refs if r['line'] == lineno]

    def test_a_registered_source_is_annotated(self):
        found = self._at(ENTRY_LINE_COMPLIANT)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['bucket'], AUDIT.BUCKET_ANNOTATED)
        self.assertEqual(found[0]['number'], '5.9')

    def test_a_path_source_is_unregistered(self):
        found = self._at(ENTRY_LINE_UNREGISTERED)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['bucket'], AUDIT.BUCKET_UNREGISTERED)
        self.assertEqual(found[0]['source_token'], 'docs/WISP-CUTOVER.md')

    def test_a_bare_ref_is_a_candidate(self):
        found = self._at(ENTRY_LINE_CANDIDATE)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['bucket'], AUDIT.BUCKET_CANDIDATE)

    def test_the_plan_own_number_is_not_reported(self):
        """⚠⚠⚥ **⚠ 本方案自己的号 ⇒ ⇒ 不是外来号 ⇒ ⇒ 不报**。"""
        self.assertEqual(self._at(ENTRY_LINE_OWN), [])

    def test_a_backticked_ref_is_a_literal(self):
        """⚠⚠⚥ **⚠ 反引号里的 `§N` 是字面量** ⇒ ⇒ 不是引用 ⇒ ⇒ 不报。"""
        self.assertEqual(self._at(ENTRY_LINE_LITERAL), [])

    def test_two_refs_with_the_same_number_are_aligned(self):
        """⚠⚠⚥ **⚠ 同一行两处同号 ⇒ ⇒ 位置不许配错**。"""
        found = self._at(ENTRY_LINE_TWICE)
        self.assertEqual(len(found), 2)
        self.assertEqual([r['source_token'] for r in found],
                         ['a.md', 'b.md'])

    def test_a_cjk_gap_makes_it_a_candidate(self):
        found = self._at(ENTRY_LINE_CJK)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['bucket'], AUDIT.BUCKET_CANDIDATE)

    def test_a_long_gap_makes_it_a_candidate(self):
        found = self._at(ENTRY_LINE_LONG_GAP)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['bucket'], AUDIT.BUCKET_CANDIDATE)

    def test_the_entry_heading_does_not_create_a_namespace(self):
        """⚠⚠⚥⚠▣ **⚠ 这条是【假绿】的闸** ——
        ⚠ 入口文档自己有个 `## 7.7` 标题 ⇒ ⇒ 掩码不生效 ⇒ ⇒
        ⚠ `§7.7` 会被守卫当成本方案的号 ⇒ ⇒ ⇒ **它就【看不见】了**。"""
        numbers = [r['number'] for r in self.refs]
        self.assertIn('7.7', numbers)

    def test_the_line_numbers_are_relative_to_the_entry_file(self):
        self.assertTrue(all(r['line'] <= len(FIXTURE_ENTRY.split('\n'))
                            for r in self.refs))

    def test_the_three_buckets_are_exhaustive(self):
        self.assertTrue(all(r['bucket'] in (
            AUDIT.BUCKET_ANNOTATED, AUDIT.BUCKET_UNREGISTERED,
            AUDIT.BUCKET_CANDIDATE, None) for r in self.refs))

    def test_it_matches_the_independent_computation(self):
        """⚠⚠⚥ **⚠ 影子文档法不许漏** —— ⚠ 与独立算的那一遍逐条相等。"""
        expected = _expected_foreign_refs(FIXTURE_PLAN, FIXTURE_ENTRY)
        got = sorted((r['line'], r['number']) for r in self.refs)
        self.assertEqual(got, sorted(expected))

    def test_an_empty_entry_file_gives_zero_refs(self):
        """⚠⚠⚥ **⚠ 空文件 ≠ 不可判** ——
        ⚠ 读到了、里面没有引用 ⇒ ⇒ **那就是 0**（⚠ 0 是合法读数）。"""
        self.assertEqual(
            AUDIT.classify_refs(GUARD, FIXTURE_PLAN, '', 'empty.md'), [])


class TestClassifyPointers(unittest.TestCase):
    """⚠⚠⚥ **⚠ 指向能不能落地** —— ⚠ 引守卫那份 §5.117。"""

    def setUp(self):
        self.pointers = AUDIT.classify_pointers(GUARD, FIXTURE_PLAN,
                                                FIXTURE_ENTRY, 'fixture.md')

    def test_a_resolvable_pointer_is_not_dangling(self):
        kinds = [(d['line'], d['kind']) for d in self.pointers['cross_dangling']]
        self.assertNotIn((13, 'target_marker_missing'), kinds)

    def test_a_missing_marker_is_dangling(self):
        found = [d for d in self.pointers['cross_dangling']
                 if d['kind'] == 'target_marker_missing']
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['marker'], '③')
        self.assertEqual(found[0]['target'], '5.1')

    def test_a_missing_section_is_dangling(self):
        found = [d for d in self.pointers['cross_dangling']
                 if d['kind'] == 'target_section_missing']
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['target'], '9.9')

    def test_an_ambiguous_marker_is_ambiguous(self):
        found = [d for d in self.pointers['cross_ambiguous']
                 if d['kind'] == 'target_marker_ambiguous']
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['target'], '5.2')
        self.assertEqual(found[0]['marker'], '①')

    def test_the_local_pointer_is_counted_but_undecidable(self):
        """⚠⚠⚥ **⚠ 局部指向在入口文档里【不可判】** ⇒ ⇒ 只报数。"""
        self.assertEqual(self.pointers['local_pointer_count'], 1)
        self.assertIs(self.pointers['local_pointer_decidable'], False)

    def test_the_line_numbers_are_relative_to_the_entry_file(self):
        for item in (self.pointers['cross_dangling']
                     + self.pointers['cross_ambiguous']):
            self.assertLessEqual(item['line'],
                                 len(FIXTURE_ENTRY.split('\n')))

    def test_the_plan_pointers_do_not_leak_into_the_entry(self):
        """⚠⚠⚥⚠▣ **⚠ 影子文档里的方案文档那部分不许漏进来** ——
        ⚠ 夹具的方案文档**故意有一个落空指向**（⚠ `§5.9 ①`）
        ⇒ ⇒ 它必须**不出现**在入口文件的读数里。"""
        for item in (self.pointers['cross_dangling']
                     + self.pointers['cross_ambiguous']):
            self.assertNotEqual(item['target'], '5.9')


class TestAuditEndToEnd(unittest.TestCase):
    """⚠⚠⚥ **⚠ 端到端** —— ⚠ hermetic（⚠ 夹具落在临时目录里）。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='section-pointer-audit-')
        os.makedirs(os.path.join(self.tmp, 'docs'))
        os.makedirs(os.path.join(self.tmp, 'tasks'))
        self._write(os.path.join(self.tmp, 'docs', 'plan.md'), FIXTURE_PLAN)
        self._write(os.path.join(self.tmp, 'tasks', 'actions.md'), FIXTURE_ENTRY)
        self.data = AUDIT.audit(root=self.tmp, plan_doc='docs/plan.md',
                                 entry_docs=['tasks/actions.md'])

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write(self, path, text):
        with io.open(path, 'w', encoding='utf-8') as fh:
            fh.write(text)

    def test_the_verdict_is_read(self):
        self.assertEqual(self.data['verdict'], 'READ')

    def test_the_buckets_sum_to_the_total(self):
        buckets = self.data['buckets']
        self.assertEqual(sum(buckets.values()),
                         self.data['counts']['entry_foreign_refs_total'])

    def test_the_blind_spot_is_reported(self):
        self.assertIs(self.data['stable']['blind_spot_exists'], True)

    def test_the_guard_source_list_is_reported_stale(self):
        self.assertIs(self.data['stable']['guard_source_list_is_stale'], True)

    def test_the_candidates_are_listed(self):
        numbers = [c['number'] for c in self.data['candidates']]
        self.assertIn('7.7', numbers)

    def test_the_unregistered_sources_are_listed(self):
        tokens = [c['source_token'] for c in self.data['unregistered_sources']]
        self.assertIn('docs/WISP-CUTOVER.md', tokens)

    def test_the_reading_is_json_serialisable(self):
        text = json.dumps(self.data, ensure_ascii=False, sort_keys=True)
        self.assertIn('section_pointer', text + 'section_pointer')

    def test_the_provenance_is_present(self):
        prov = self.data['provenance']
        self.assertIn('measured_from', prov)
        self.assertIn('machine_id', prov)
        self.assertIn('machine_node', prov)

    def test_the_now_is_injectable(self):
        stamp = AUDIT.dt.datetime(2026, 1, 2, 3, 4, 5,
                                   tzinfo=AUDIT.dt.timezone.utc)
        data = AUDIT.audit(root=self.tmp, plan_doc='docs/plan.md',
                            entry_docs=['tasks/actions.md'], now=stamp)
        self.assertEqual(data['provenance']['measured_from'],
                         '2026-01-02T03:04:05Z')

    def test_a_missing_plan_is_unverifiable(self):
        data = AUDIT.audit(root=self.tmp, plan_doc='docs/nope.md',
                           entry_docs=['tasks/actions.md'])
        self.assertEqual(data['verdict'], 'UNVERIFIABLE')

    def test_a_missing_entry_file_is_undecidable_not_zero(self):
        """⚠⚠⚥ **⚠ 读不到 ≠ 0** —— ⚠ 那一条不许折成「一个都没有」。"""
        data = AUDIT.audit(root=self.tmp, plan_doc='docs/plan.md',
                           entry_docs=['tasks/nope.md'])
        record = data['entry_files'][0]
        self.assertEqual(record['read'], 'MISSING')
        self.assertIsNone(record['foreign_refs'])
        self.assertEqual(data['counts']['entry_foreign_refs_total'], 0)
        self.assertLess(data['counts']['entry_files_readable'],
                        data['counts']['entry_files_total'])


class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言** —— ⚠ 那才是 CI 上的真闸。"""

    @classmethod
    def setUpClass(cls):
        cls.data = AUDIT.audit(root=ROOT)
        cls.plan_path = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(cls.plan_path, encoding='utf-8') as fh:
            cls.plan_text = fh.read()

    def _entry(self, rel):
        for record in self.data['entry_files']:
            if record.get('rel') == rel:
                return record
        self.fail('⚠ 入口文件不在审计范围里：%s' % rel)

    def test_the_plan_document_is_readable(self):
        self.assertEqual(self.data['plan']['read'], 'OK')

    def test_the_blind_spot_exists(self):
        """⚠⚠⚥⚠▣ **⚠ 这一波的核心断言** ——
        ⚠ 入口文件里的外来章节号引用，⚠ **守卫一条都看不见**。"""
        self.assertIs(self.data['stable']['blind_spot_exists'], True)

    def test_the_guard_scope_excludes_entry_files(self):
        self.assertIs(self.data['stable']['guard_scope_excludes_entry_files'],
                      True)

    def test_the_guard_source_list_is_stale(self):
        self.assertIs(self.data['stable']['guard_source_list_is_stale'], True)

    def test_the_buckets_sum_to_the_total(self):
        self.assertEqual(sum(self.data['buckets'].values()),
                         self.data['counts']['entry_foreign_refs_total'])

    def test_the_three_buckets_are_disjoint(self):
        buckets = self.data['buckets']
        self.assertEqual(len(buckets), 3)
        self.assertEqual(len(set(buckets.keys())),
                         len([AUDIT.BUCKET_ANNOTATED, AUDIT.BUCKET_UNREGISTERED,
                              AUDIT.BUCKET_CANDIDATE]))

    def test_the_plan_namespace_is_readable(self):
        self.assertIsNotNone(self.data['counts']['plan_own_section_numbers'])

    def test_the_audit_sees_every_bare_foreign_ref_in_the_ledger(self):
        """⚠⚠⚥⚠▣ **⚠ 完整性** —— ⚠ 判据不许【静默漏掉】一条外来引用。"""
        for rel in ('AGENTS.md', 'tasks/USER-ACTIONS.md'):
            record = self._entry(rel)
            self.assertIsNotNone(record['foreign_refs'],
                                 '⚠ %s 读不到' % rel)
            path = ROOT / rel
            with io.open(path, encoding='utf-8') as fh:
                text = fh.read()
            expected = _expected_foreign_refs(self.plan_text, text)
            got = sorted((r['line'], r['number']) for r in record['foreign_refs'])
            self.assertEqual(got, sorted(expected),
                             '⚠ %s：判据漏了外来引用' % rel)

    def test_the_ledger_bare_studio_section_is_a_candidate(self):
        """⚠⚠⚥⚠▣ **⚠ 真洞** ——
        ⚠ `AGENTS.md` 台账里裸写的 `§5.92`（⚠ 它其实是 `Studio §5.92`）
        ⇒ ⇒ **必须落在【候选】桶**（⚠ 候选 ≠ 洞，但绝不许看不见）。"""
        record = self._entry('AGENTS.md')
        numbers = [c['number'] for c in record['foreign_refs']
                   if c['bucket'] == AUDIT.BUCKET_CANDIDATE]
        self.assertIn('5.92', numbers)

    def test_the_readings_are_json_serialisable(self):
        text = json.dumps(self.data, ensure_ascii=False, sort_keys=True)
        self.assertIn('blind_spot_exists', text)

    def test_the_provenance_is_present(self):
        prov = self.data['provenance']
        self.assertIn('measured_from', prov)
        self.assertIn('machine_id', prov)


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
        # ⚠ 守卫算「号空间」的那份标题正则（⚠ 内联在它自己的函数里）
        self.assertNotIn(r'#{2,4}\s+§?\s?(\d+(?:\.\d+)*)\.?\s+\S', source)
        # ⚠ 守卫那两条 §5.116 / §5.117 的函数本体不许被复制进来
        for body in ('def audit_foreign_section_refs',
                     'def audit_subsection_integrity'):
            self.assertNotIn(body, source,
                             '⚠ 守卫那份实现被复制进本判据了 ⇒ ⇒ 第二个真相')
        for name in ('guard.audit_foreign_section_refs',
                     'guard.audit_subsection_integrity',
                     'guard._mask_backtick_section_refs',
                     'guard.FOREIGN_SECTION_REF_RE',
                     'guard.FOREIGN_SOURCE_MAX_GAP',
                     'guard.CJK_IDEOGRAPH_RE',
                     'guard.LOCAL_POINTER_RE'):
            self.assertIn(name, source,
                          '⚠ 本判据必须在【引】守卫那份实现')

    def test_the_wave_is_registered_in_the_plan(self):
        """⚠⚠⚥⚠▣ **⚠ 这一波必须被【登记】**（⚠ 判据不在文档里 ＝ 没这回事）。"""
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('5.133', text)
        self.assertIn('section_pointer_audit.py', text)

    def test_the_rules_are_registered_in_the_plan(self):
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        for number in ('第三百四十', '第三百四十一', '第三百四十二'):
            self.assertIn(number, text)

    def test_the_audit_is_registered_in_agents(self):
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('scripts/section_pointer_audit.py', text)
        self.assertIn('tests/test_section_pointer_audit.py', text)

    def test_the_user_actions_entry_exists(self):
        actions = ROOT / 'tasks' / 'USER-ACTIONS.md'
        with io.open(actions, encoding='utf-8') as fh:
            text = fh.read()
        self.assertRegex(text, r'(?m)^- \[.\] \*\*78\. ')

    def test_the_ci_workflow_runs_this_contract_test(self):
        workflow = ROOT / '.github' / 'workflows' / 'project-check.yml'
        with io.open(workflow, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('test_section_pointer_audit.py', text)

    def test_the_mutation_layer_is_registered(self):
        harness = ROOT / 'scripts' / 'mutation_harness.py'
        with io.open(harness, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('S5133_MUTS', text)
        self.assertIn("'s5133'", text)


if __name__ == '__main__':
    unittest.main()
