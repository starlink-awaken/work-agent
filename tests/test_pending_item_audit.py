"""**「待核清单」体检** 的合同测试（§5.139 · **hermetic**）

⚠⚠⚥ **hermetic** —— ⚠ **夹具自带假方案文档 ＋ 假行动页 ＋ 假源码快照 ＋ 假仓内文件清单**
⇒ ⇒ ⚠ **不读真仓** ⇒ ⇒ ⚠ **两台机跑出来的数必须一样**。

⚠⚠⚥ **真仓只钉关系，不钉绝对数** —— ⚠ **每加一条待核项就红是不许的**。
"""
from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'pending_item_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('pending_item_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()

# ─────────────────────────────────────────── 夹具（⚠ 必须像真的）

#: ⚠⚠⚥ **假待核清单** —— ⚠ 形状必须【真的像】那个要抓的形状
#: ⚠ **五种形态各来一条**：⚠ 有强指纹 ＋ 有数量 · 只有数量 · 自陈不可读 ·
#: ⚠ 强指纹在仓内 · 强指纹在别的仓
DEFAULT_ITEMS = (
    '`~/Workspace` 43 条 dirty 的逐条归属',        # 强指纹 ＋ 数量
    'omo 22 处 WIP 是否通过测试',                  # 只有数量
    'NAS 容量与备份现状（HTTP 451 不可读）',         # 自陈不可读 ＋ 无对象
    '`docs/ROADMAP.md:10` 记的 release `ededb1300e66` 的关系',  # 强指纹在仓内
    '`home-agent/plan/` 声称的 13 项离线自检未执行',   # 强指纹在别的仓
    'com.local.launchd.demo 指向的 release `deadbeefcafe` 是否为最新',  # 仓里没人提
)

#: ⚠ **假方案文档的其余部分** —— ⚠ **故意有一行【同一个对象 ＋ 同一个数】**
FIXTURE_PLAN_OTHER = (
    '## 8. 不做什么\n\n'
    '| 不做 | 理由 |\n|---|---|\n'
    '| 不改 `~/Workspace` 的 43 条 dirty | **§10** 已把这项列进「待核」 |\n'
    '| 只读报告器 | 涉及 `~/Workspace` 的那件事（⚠ 另见 §10 待核） |\n'
    '| 不动别的 | 无关 |\n\n'
)


def build_plan(items=None, include_pending=True, other=FIXTURE_PLAN_OTHER,
               extra=''):
    """⚠ 假方案文档 —— ⚠ **§10 有一段「待核」清单**。"""
    items = DEFAULT_ITEMS if items is None else items
    body = '## 10. 本方案的证据与未验证项\n\n**已验证**：略\n\n'
    if include_pending:
        body += ('**待核**（本方案不依赖，但会影响数字）：'
                 + '；'.join(items) + '\n\n')
    return other + extra + body + '## 11. 证据索引\n'


#: ⚠ **假行动页**
FIXTURE_ACTIONS = (
    '- [ ] **1. 某行动项**：⚠ 提到 `~/Workspace` 的 43 条 dirty\n'
    '- [ ] **2. 某行动项**：⚠ 与待核清单无关\n'
)

#: ⚠ **假源码快照** —— ⚠ **故意有一个文件提到强指纹、但没有跟任何数共现**
FIXTURE_CODE = {
    'scripts/fake_reader.py': (
        'def read(path):\n'
        '    """⚠ 提到 `docs/ROADMAP.md` 与 `home-agent/plan/`，⚠ 但不跟数共现。"""\n'
        '    return path\n'),
    'scripts/fake_watcher.py': (
        'def watch():\n'
        '    """⚠ 生产脚本里真的把 `~/Workspace` 与 43 条 写在同一行。"""\n'
        '    return 43\n'),
    'tests/test_fake_reader.py': 'import unittest\n',
    'tests/test_fake_watcher.py': (
        'FIXTURE = "`~/Workspace` 43 条 dirty"\n'),
}

#: ⚠ **假仓内文件清单**（⚠ 只列存在的）
FIXTURE_REPO_FILES = ('docs/ROADMAP.md', 'scripts/fake_reader.py')


def fixture_audit(**kwargs):
    """⚠ 跑一次体检 —— ⚠ **全部输入都是夹具**（⚠ 不读真仓）。"""
    kwargs.setdefault('text', build_plan())
    kwargs.setdefault('repo_files', list(FIXTURE_REPO_FILES))
    kwargs.setdefault('actions_text', FIXTURE_ACTIONS)
    kwargs.setdefault('code_texts', dict(FIXTURE_CODE))
    return AUDIT.audit(**kwargs)


def item_by_index(out, index):
    for item in out['items']:
        if item['index'] == index:
            return item
    raise AssertionError('找不到第 %d 条' % index)


class PendingItemAuditContract(unittest.TestCase):
    """⚠ 体检本身的合同 —— ⚠ **三面 · 三态 · 三个口径纪律**。"""

    # —— ① 读不到 ——

    def test_unreadable_plan_is_not_a_clean_bill(self):
        """⚠⚠⚥ **读不到 ≠ 干净** —— ⚠ 方案文档读不到 ⇒ 不可判 ⇒ **不判红**。"""
        out = AUDIT.audit(text='')
        self.assertFalse(out['readable'])
        self.assertEqual(out['verdict'], 'UNREADABLE')
        self.assertIn('不可判', out['detail'])

    def test_missing_pending_block_is_not_zero_pending_items(self):
        """⚠⚠⚥ **待核段读不到 ≠ 没有待核项** —— ⚠ 那是一段形状变了。"""
        out = fixture_audit(text=build_plan(include_pending=False))
        self.assertFalse(out['pending']['block_found'])
        self.assertIn('不可判', out['detail'])
        self.assertEqual(out['items'], [])
        # ⚠⚠⚥ **形状变了 ⇒ ⇒ 连【规模面】都不许给** ⇒ ⇒ 否则就是「静默清零」
        self.assertEqual(out['scale'], {})
        self.assertEqual(out['harm'], {})

    def test_pending_block_found_and_items_counted(self):
        """⚠ 待核段找到了 ⇒ ⇒ 条数 = 夹具里的条数。"""
        out = fixture_audit()
        self.assertTrue(out['pending']['block_found'])
        self.assertEqual(out['pending']['items_total'], 6)

    def test_item_separator_is_written_down(self):
        """⚠ **分隔符是口径的一部分** ⇒ ⇒ 必须写死并报出来。"""
        out = fixture_audit()
        self.assertEqual(out['pending']['separator'], '；')

    def test_every_item_has_one_of_three_states(self):
        """⚠ **只有三态**（⚠ 不许有第四态 ⇒ ⚠ 不可判不许折成「没被引用」）。"""
        out = fixture_audit()
        for item in out['items']:
            self.assertIn(item['state'],
                          ('DEPENDENT', 'UNREFERENCED', 'UNJUDGEABLE'))

    # —— ② 强指纹 / 弱指纹 ——

    def test_strong_targets_are_paths_hashes_and_labels(self):
        """⚠ 强指纹 = 路径 · 哈希 · launchd label。"""
        out = fixture_audit()
        item = item_by_index(out, 1)
        self.assertEqual(item['strong_targets'], ['~/Workspace'])

    def test_weak_targets_are_counts(self):
        """⚠ 弱指纹 = 「数量 + 单位」。"""
        out = fixture_audit()
        item = item_by_index(out, 1)
        self.assertEqual(item['weak_targets'], ['43 条'])

    def test_weak_only_item_is_unjudgeable(self):
        """⚠⚠⚥ **只有弱指纹 ⇒ 不可判** —— ⚠ 数量在长文档里会误命中。"""
        out = fixture_audit()
        item = item_by_index(out, 2)
        self.assertEqual(item['strong_targets'], [])
        self.assertEqual(item['state'], 'UNJUDGEABLE')

    def test_weak_target_alone_does_not_create_a_dependency(self):
        """⚠⚠⚥ **弱指纹单独出现 ⇒ 不下判断** —— ⚠ 那是假命中。"""
        out = fixture_audit()
        item = item_by_index(out, 2)
        self.assertEqual(item['co_occurrences'], [])

    # —— ③ 共现窗口 ——

    def test_same_line_same_object_and_number_is_a_dependency(self):
        """⚠ **同一行 ＋ 同一个对象 ＋ 同一个数** ⇒ ⇒ 那个数被当事实用。"""
        out = fixture_audit()
        item = item_by_index(out, 1)
        self.assertEqual(item['state'], 'DEPENDENT')
        self.assertTrue(item['co_occurrences'])

    def test_number_without_the_object_is_not_a_dependency(self):
        """⚠⚠⚥ **只命中数量那行不算** —— ⚠ 「43 条」在长文档里遍地都是。"""
        out = fixture_audit()
        item = item_by_index(out, 1)
        for co in item['co_occurrences']:
            self.assertIn('~/Workspace', co['excerpt'])

    def test_every_co_occurrence_carries_the_number(self):
        """⚠⚠⚥ **每一处共现都必须带那个数** —— ⚠ 否则「提到对象」会被当成依赖。"""
        out = fixture_audit()
        for item in out['items']:
            for co in item['co_occurrences']:
                for weak in item['weak_targets']:
                    self.assertIn(weak, co['excerpt'])

    def test_object_without_the_number_is_not_a_dependency(self):
        """⚠⚠⚥ **只命中对象那行不算** —— ⚠ 提到对象不等于在用它的数。"""
        out = fixture_audit()
        item = item_by_index(out, 5)
        self.assertEqual(item['state'], 'UNREFERENCED')
        # ⚠⚠⚥ **同一行只有对象、没有那个数 ⇒ ⇒ 也不算**（⚠ 那是「提到」）
        item4 = item_by_index(out, 4)
        self.assertEqual(item4['state'], 'UNREFERENCED')
        self.assertEqual(item4['co_occurrences'], [])

    def test_the_pending_block_itself_is_excluded_from_the_search(self):
        """⚠⚠⚥ **待核段本身不许参与搜索** —— ⚠ 否则每条都「命中自己」。"""
        out = fixture_audit()
        for item in out['items']:
            for co in item['co_occurrences']:
                self.assertNotIn('待核**（本方案不依赖', co['excerpt'])

    def test_the_audit_section_does_not_count_as_a_citation(self):
        """⚠⚠⚥ **本审计自己那一节不许算成「有人在当事实用」**。

        ⚠ **理由与「剔掉待核段自己」「把测试夹具从声明面剔掉」同款** ——
        ⚠ **报告自己的引用 ≠ 有人在把那个数当事实用**
        ⇒ ⇒ ⚠ **不剔 ⇒ ⇒ 读数会随本节的写法变 ⇒ ⇒ 那不是读数**
        """
        base = fixture_audit()
        item = item_by_index(base, 1)
        with_self = fixture_audit(text=build_plan(extra=(
            '### 5.139 本审计自己的一节\n\n'
            '| 不改 `~/Workspace` 的 43 条 dirty | 本节在报告这件事 |\n\n')))
        other = item_by_index(with_self, 1)
        self.assertEqual(len(item['co_occurrences']),
                         len(other['co_occurrences']))

    def test_only_the_audit_section_is_excluded(self):
        """⚠⚠⚥ **剔的范围只有本审计自己那一节** —— ⚠ 别的节照旧算「有人在当事实用」。"""
        base = fixture_audit()
        item = item_by_index(base, 1)
        other_section = fixture_audit(text=build_plan(extra=(
            '### 5.140 别的节\n\n'
            '| 不改 `~/Workspace` 的 43 条 dirty | 别的节 |\n\n')))
        other = item_by_index(other_section, 1)
        self.assertEqual(len(item['co_occurrences']) + 1,
                         len(other['co_occurrences']))

    def test_the_excluded_section_is_reported(self):
        """⚠ **剔没剔要报出来** —— ⚠ 不许悄悄剔。"""
        base = fixture_audit()
        self.assertFalse(base['pending']['self_section_excluded'])
        with_self = fixture_audit(text=build_plan(extra=(
            '### 5.139 本审计自己的一节\n\n正文\n\n')))
        self.assertTrue(with_self['pending']['self_section_excluded'])

    def test_caveat_in_the_same_line_is_reported(self):
        """⚠ **引用处带了诚实限定词** ⇒ ⇒ 要报出来。"""
        out = fixture_audit()
        item = item_by_index(out, 1)
        plan_hits = [c for c in item['co_occurrences'] if c['surface'] == 'plan']
        self.assertTrue(plan_hits)
        self.assertIn('待核', plan_hits[0]['caveats'])

    def test_absence_of_caveat_is_reported(self):
        """⚠⚠⚥ **没带限定词** ⇒ ⇒ 那处把待核的数当成了结论。"""
        plan = build_plan(other=(
            '## 8. 不做什么\n\n'
            '| 不做 | 理由 |\n|---|---|\n'
            '| 不改 `~/Workspace` 的 43 条 dirty | 另一条会话在途 |\n\n'))
        out = fixture_audit(text=plan)
        item = item_by_index(out, 1)
        plan_hits = [c for c in item['co_occurrences'] if c['surface'] == 'plan']
        self.assertEqual(plan_hits[0]['caveats'], [])
        self.assertEqual(out['harm']['without_caveat'], 1)
        self.assertEqual(out['harm']['without_caveat_rows'], [1])

    # —— ④ 桶 ——

    def test_repo_judgeable_bucket_is_evidence_based(self):
        """⚠ **桶 A 是实证的** —— ⚠ 它的路径型强指纹在本仓真的存在。"""
        out = fixture_audit()
        item = item_by_index(out, 4)
        self.assertIn('A_repo_judgeable', item['buckets'])

    def test_cross_repo_bucket_from_vocabulary(self):
        """⚠ 桶 C ＝ 跨仓 / 外部（⚠ 词表判定）。"""
        out = fixture_audit()
        item = item_by_index(out, 2)
        self.assertIn('C_cross_repo_external', item['buckets'])

    def test_self_unreadable_bucket_from_vocabulary(self):
        """⚠ 桶 D ＝ 自陈不可读（⚠ 词表判定）。"""
        out = fixture_audit()
        item = item_by_index(out, 3)
        self.assertIn('D_self_unreadable', item['buckets'])

    def test_no_target_bucket_when_nothing_to_check(self):
        """⚠ 桶 E ＝ 连「核什么」都定位不到 ⇒ ⇒ **永远待核**。"""
        out = fixture_audit()
        item = item_by_index(out, 3)
        self.assertIn('E_no_target', item['buckets'])

    def test_an_item_can_span_several_buckets(self):
        """⚠⚠⚥ **一条待核项常跨两个桶** —— ⚠ 不许压成一个。"""
        out = fixture_audit()
        item = item_by_index(out, 3)
        self.assertGreaterEqual(len(item['buckets']), 2)

    # —— ⑤ 三面 ——

    def test_scale_and_harm_are_separate(self):
        """⚠⚠⚥ **规模 ≠ 危害** ⇒ ⇒ 两个面不许折成一个数。"""
        out = fixture_audit()
        self.assertEqual(out['scale']['items_total'], 6)
        self.assertEqual(out['harm']['dependent'], 1)

    def test_harm_counts_only_dependencies(self):
        """⚠ 危害面只数**那个数被当事实用**的（⚠ 不可判的不算）。"""
        out = fixture_audit()
        self.assertEqual(out['harm']['dependent'],
                         len([i for i in out['items']
                              if i['state'] == 'DEPENDENT']))

    def test_harm_reports_the_rows(self):
        """⚠ 危害面要**点名**是哪几行（⚠ 光给数不点名等于没报）。"""
        out = fixture_audit()
        self.assertEqual(out['harm']['rows'], [1])

    def test_without_caveat_count_is_reported(self):
        """⚠ **「有没有带诚实限定词」是另一问** ⇒ ⇒ 单独报。"""
        out = fixture_audit()
        # ⚠ 行动页那一行没带限定词（⚠ 方案那一行带了）⇒ ⇒ 两条里有一条没带
        self.assertEqual(out['harm']['without_caveat'], 1)
        self.assertEqual(out['harm']['without_caveat_rows'], [1])

    def test_gap_is_unwatched_items(self):
        """⚠ **缺口面** ＝ 有强指纹（能核）· 但**生产脚本里没人提**。"""
        out = fixture_audit()
        self.assertEqual(out['gap']['unwatched'], 2)
        self.assertEqual(out['gap']['rows'], [4, 6])

    def test_gap_is_unjudgeable_when_code_surface_is_unreadable(self):
        """⚠⚠⚥ **读不到源码 ⇒ ⇒ 不可判 ≠ 零** —— ⚠ 不许报「0 条没人管」。"""
        out = fixture_audit(code_texts=None)
        self.assertFalse(out['gap']['code_surface_readable'])
        self.assertIsNone(out['gap']['unwatched'])
        # ⚠⚠⚥ **行号清单也必须是 `None`** —— ⚠ `[]` 会被读成「一条都没有」
        self.assertIsNone(out['gap']['rows'])
        self.assertIsNone(out['gap']['watched_by_number'])
        self.assertIsNone(out['gap']['watched_by_number_rows'])

    def test_the_detail_summary_carries_the_real_numbers(self):
        """⚠⚠⚥ **人读的那一句摘要也得被钉住** —— ⚠ 结构化字段对，⚠ 不等于摘要对。

        ⚠ **本波自踩**：⚠ 加了一个新的读数面之后，⚠ **摘要里的占位符错位了**
        ⇒ ⇒ **「判据源码面0」**（⚠ 那是「在核面」的数）⇒ ⇒ **两个数对调了位置**
        ⇒ ⇒ ⚠ **所以摘要不是「结构化字段的自动产物」，⚠ 它得自己被测**
        """
        out = fixture_audit()
        detail = out['detail']
        self.assertIn('判据源码面可读', detail)
        self.assertNotIn('判据源码面0', detail)
        self.assertIn('在核面**：⚠ **1** 条', detail)

    def test_unjudgeable_is_not_reported_as_zero(self):
        """⚠⚠⚥ **不可判 ≠ 零** —— ⚠ 不可判的那几条必须单列。"""
        out = fixture_audit()
        self.assertEqual(out['unjudgeable']['count'], 2)
        self.assertEqual(out['scale']['unjudgeable'], 2)
        self.assertEqual(out['scale']['judgeable'], 4)

    def test_bucket_counts_match_the_items(self):
        """⚠ **桶计数与逐条一致** —— ⚠ 不许两处口径分叉。"""
        out = fixture_audit()
        counted = {}
        for item in out['items']:
            for bucket in item['buckets']:
                counted[bucket] = counted.get(bucket, 0) + 1
        self.assertEqual(out['buckets'], counted)

    def test_launchd_label_is_a_strong_target(self):
        """⚠ launchd label 也是强指纹（⚠ 它是机器上真实存在的一个名字）。"""
        out = fixture_audit()
        item = item_by_index(out, 6)
        self.assertIn('com.local.launchd.demo', item['strong_targets'])
        self.assertIn('deadbeefcafe', item['strong_targets'])

    def test_verdict_reflects_dependency(self):
        """⚠ 结论面要有三态（⚠ 有依赖 / 部分不可判 / 什么都没有）。"""
        self.assertEqual(fixture_audit()['verdict'], 'DEPENDENT_FOUND')
        plan = build_plan(items=('omo 22 处 WIP 是否通过测试',))
        self.assertEqual(fixture_audit(text=plan)['verdict'],
                         'PARTLY_JUDGEABLE')

    # —— ⑥ 提到 ≠ 共现 ——

    def test_mentioning_a_target_is_reported_separately_from_comparing_it(self):
        """⚠⚠⚥ **「提到」与「跟数共现」是两个面** —— ⚠ 提到不等于在用它的数。"""
        out = fixture_audit()
        item = item_by_index(out, 5)
        self.assertTrue(item['mentioned_in_code'])
        self.assertEqual(item['co_occurrences'], [])

    def test_mentioned_in_code_is_file_level(self):
        """⚠ **文件级提及**（⚠ 下界口径）—— ⚠ 报文件，不报「有人在管」。"""
        out = fixture_audit()
        item = item_by_index(out, 5)
        self.assertEqual(item['mentioned_in_code'], ['scripts/fake_reader.py'])

    def test_production_scripts_and_test_fixtures_are_separate(self):
        """⚠⚠⚥ **测试夹具里的提及不算「有人在核」** —— ⚠ 那是形状断言。"""
        out = fixture_audit()
        item = item_by_index(out, 5)
        self.assertTrue(item['mentioned_in_scripts'])
        self.assertEqual(item['mentioned_in_tests'], [])

    def test_code_co_occurrences_split_production_from_fixtures(self):
        """⚠⚠⚥ **代码面里的共现也要按【生产脚本 / 测试夹具】分开** ——
        ⚠ 夹具里抄下的待核项原句会把自己算成「有人在核」⇒ ⇒ **那是假命中**。"""
        out = fixture_audit()
        item = item_by_index(out, 1)
        self.assertTrue(item['code_co_occurrences_scripts'])
        self.assertTrue(item['code_co_occurrences_tests'])
        for co in item['code_co_occurrences_scripts']:
            self.assertTrue(co['locator'].startswith('scripts/'))
        for co in item['code_co_occurrences_tests']:
            self.assertTrue(co['locator'].startswith('tests/'))

    def test_watched_by_number_counts_only_production_scripts(self):
        """⚠⚠⚥ **「有人在核那个数」只认生产脚本里的共现** —— ⚠ 夹具不算。"""
        out = fixture_audit()
        self.assertEqual(out['gap']['watched_by_number'], 1)
        self.assertEqual(out['gap']['watched_by_number_rows'], [1])

    def test_watched_by_number_is_unjudgeable_when_code_is_unreadable(self):
        """⚠⚠⚥ **读不到源码 ⇒ ⇒ 不可判 ≠ 零**（⚠ 不许报「0 条有人在核」）。"""
        out = fixture_audit(code_texts=None)
        self.assertIsNone(out['gap']['watched_by_number'])
        self.assertIsNone(out['gap']['watched_by_number_rows'])

    def test_a_test_only_mention_is_not_a_gate(self):
        """⚠⚠⚥ **只有测试提到 ⇒ 缺口面照旧** —— ⚠ 夹具不是闸。"""
        code = dict(FIXTURE_CODE)
        code['tests/test_only_mention.py'] = (
            'RELEASE = \'deadbeefcafe\'\n')
        out = fixture_audit(code_texts=code)
        item = item_by_index(out, 6)
        self.assertEqual(item['mentioned_in_tests'], ['tests/test_only_mention.py'])
        self.assertEqual(item['mentioned_in_scripts'], [])
        self.assertIn(6, out['gap']['rows'])



    # —— ⑦ 读数带出处 ——

    def test_cli_json_carries_provenance(self):
        """⚠⚠⚥ **读数必须带出处** —— ⚠ `measured_from` ＋ `machine_id` ＋ `machine_node`。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'scripts').mkdir()
            (root / 'tasks').mkdir()
            (root / 'docs').mkdir()
            (root / 'scripts' / 'fake_reader.py').write_text(
                'def read(p):\n    return p\n', encoding='utf-8')
            (root / 'tasks' / 'USER-ACTIONS.md').write_text(
                '- [ ] **1. x**：⚠ `~/Workspace` 的 43 条\n', encoding='utf-8')
            plan = root / 'docs' / 'plan.md'
            plan.write_text(build_plan(), encoding='utf-8')
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = AUDIT.main(['--root', str(root), '--plan', str(plan),
                                  '--json'])
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
        prov = payload['provenance']
        for key in ('measured_from', 'machine_id', 'machine_node'):
            self.assertIn(key, prov)
        self.assertTrue(prov['machine_node'])

    def test_audit_is_deterministic(self):
        """⚠ **同一份夹具 ⇒ 同一个结果**（⚠ 不许有随机/时间依赖）。"""
        first = fixture_audit()
        second = fixture_audit()
        self.assertEqual(json.dumps(first, sort_keys=True, default=str),
                         json.dumps(second, sort_keys=True, default=str))


class ScriptShapeContract(unittest.TestCase):
    """⚠⚠⚥ **脚本本身的形状** —— ⚠ 家规与仓级不变量。"""

    def setUp(self):
        with io.open(SCRIPT, encoding='utf-8') as fh:
            self.source = fh.read()
        self.tree = ast.parse(self.source)

    def test_the_script_has_no_python_source_path_literal(self):
        """⚠⚠⚥ **⚠ 脚本源码里不许出现任何 Python 源文件路径字面量**。"""
        bad = []
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                value = node.value
                if value.endswith('.py') and '/' in value:
                    bad.append(value)
        self.assertEqual(bad, [])

    def test_the_script_uses_no_subprocess(self):
        """⚠⚠⚥ **§5.115 形状契约** —— ⚠ 不许出现 `subprocess.run` 等。"""
        for name in ('run', 'check_output', 'check_call', 'Popen'):
            self.assertNotIn('subprocess.%s' % name, self.source)

    def test_the_script_declares_no_fail_on_face(self):
        """⚠⚠⚥ **门禁面不许悄悄长出来** ⇒ ⇒ `--fail-on-*` 一个都不许有。"""
        flags = set()
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr == 'add_argument':
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str) \
                            and arg.value.startswith('--fail-on'):
                        flags.add(arg.value)
        self.assertEqual(flags, set())

    def test_the_script_is_not_a_probe(self):
        """⚠ **探针数仍是 13** ⇒ ⇒ 文件名不许以 `_probe.py` 结尾。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_the_script_reuses_the_shared_implementations(self):
        """⚠⚠⚥⚠§ **唯一实现不许复制** —— ⚠ 那两份必须被【引】。"""
        self.assertIn('import self_limit_audit as _sla', self.source)
        self.assertIn('import plan_coverage_probe as _pcp', self.source)
        for copied in ('def list_repo_files(', 'def read_text(',
                       'def slice_between('):
            self.assertNotIn(copied, self.source)

    def test_the_script_only_reads_inside_the_given_root(self):
        """⚠⚠⚥ **只读** —— ⚠ 脚本不许写文件（⚠ 没有 `open(..., 'w')`）。"""
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                    and node.func.id == 'open':
                mode = None
                for arg in node.args[1:2]:
                    if isinstance(arg, ast.Constant):
                        mode = arg.value
                for kw in node.keywords:
                    if kw.arg == 'mode' and isinstance(kw.value, ast.Constant):
                        mode = kw.value.value
                self.assertNotIn('w', str(mode or ''))
                self.assertNotIn('a', str(mode or ''))
                self.assertNotIn('+', str(mode or ''))


class RealRepoRelationContract(unittest.TestCase):
    """⚠⚠⚥ **真仓只钉关系，不钉绝对数** —— ⚠ 每加一条待核项就红是不许的。"""

    @classmethod
    def setUpClass(cls):
        cls.plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(cls.plan, encoding='utf-8') as fh:
            cls.text = fh.read()
        surfaces = AUDIT.collect_surfaces(ROOT)
        cls.out = AUDIT.audit(cls.text,
                              repo_files=AUDIT._sla.list_repo_files(ROOT),
                              actions_text=surfaces['declaration']['actions'],
                              agents_text=surfaces['declaration']['agents'],
                              code_texts=surfaces['code'])

    def test_the_real_plan_is_readable(self):
        """⚠ 真方案文档读得到（⚠ 读不到 ⇒ 不可判 ⇒ 不判红）。"""
        self.assertTrue(self.out['readable'])

    def test_the_real_pending_block_is_found(self):
        """⚠ 真文档里那份「待核」清单找得到（⚠ 形状没变）。"""
        self.assertTrue(self.out['pending']['block_found'])
        self.assertGreater(self.out['pending']['items_total'], 0)

    def test_the_real_item_count_matches_its_own_block(self):
        """⚠ **自洽** —— ⚠ 报出来的条数 = 那份清单里的条数（⚠ 不钉具体数字）。"""
        pending = AUDIT.parse_pending(self.text)
        self.assertEqual(self.out['pending']['items_total'],
                         len(pending['items']))

    def test_every_real_item_has_a_state_and_buckets(self):
        """⚠ 真仓的每一条都落在三态里，且**桶不许空**（⚠ 不许「不知道就不分」）。"""
        for item in self.out['items']:
            self.assertIn(item['state'],
                          ('DEPENDENT', 'UNREFERENCED', 'UNJUDGEABLE'))
            self.assertTrue(item['buckets'])

    def test_the_real_dependency_surface_is_consistent(self):
        """⚠ **自洽** —— ⚠ 危害面数 = 状态为 `DEPENDENT` 的条数。"""
        dependent = [i for i in self.out['items'] if i['state'] == 'DEPENDENT']
        self.assertEqual(self.out['harm']['dependent'], len(dependent))
        self.assertEqual(self.out['harm']['rows'], [i['index'] for i in dependent])

    def test_every_real_item_lands_in_a_known_bucket(self):
        """⚠⚠⚥ **桶不许空** —— ⚠ 不许「不知道就不分」。"""
        known = {'A_repo_judgeable', 'B_machine', 'C_cross_repo_external',
                 'D_self_unreadable', 'E_no_target', 'F_unlocated'}
        for item in self.out['items']:
            self.assertTrue(item['buckets'])
            for bucket in item['buckets']:
                self.assertIn(bucket, known)

    def test_the_real_readings_carry_provenance(self):
        """⚠ 真读数也要带出处（⚠ ⚠ 机器身份不许写死）。"""
        prov = provenance()
        self.assertTrue(prov['machine_node'])
        self.assertTrue(prov['machine_id'])
        self.assertIn('measured_from', prov)
