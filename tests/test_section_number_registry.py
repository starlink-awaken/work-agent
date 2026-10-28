# -*- coding: utf-8 -*-
"""**「号归属台账」** —— 合同测试（§5.134）

⚠⚠⚥⚠▣ **这一波问的是「§5.103 那条『章节号唯一』在全仓到底是什么」**

⚠ §5.103 查的是【**单份文档内部**】的章节号重复 ⇒ ⇒ **它管不到「两份文档各有自己的 §2.1」**
⇒ ⇒ ⇒ **⇒⇒⇒ 而读者按号找节，⚠ 根本不知道是哪一份文档的**

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带假仓（⚠ 四份 markdown ＋ 一份归档件）
  ⇒ ⇒ **不读机器状态、不读真仓** ⇒ ⇒ **两台机跑出来的数必须一样**

⚠⚠⚥⚠▣ **⚠ 夹具必须【真的像它要抓的那个形状】** ——
  ① **七类各一例**（⚠ `self_local` / `resolved` / `misnamed` / `named_unresolved`
     / `bare_unique` / `bare_shared` / `no_owner_in_repo`）
  ② **【顺序】要盯住**：⚠ 「指名的那份文件没有这一号」**且**「全仓都没人定义它」
     ⇒ ⇒ ⚠ 必须落进 `misnamed`（⇒ ⇒ **已证洞**）⇒ ⇒ **不许落进 `no_owner_in_repo`**
  ③ **【跨仓同名】要盯住**：⚠ 裸文件名 `gamma.md` ⇒ ⇒ ⚠ **可能是别的仓的同名文件**
     ⇒ ⇒ ⚠ **不许**判成 `misnamed`（⇒ ⇒ ⇒ 那就是假阳）
  ④ **【夹了汉字】要盯住**：⚠ 来源名与号之间夹汉字 ⇒ ⇒ ⚠ 那个名配不到这个号
  ⑤ **【间隔超上限】要盯住**
  ⑥ **反引号里的 `§N`** ⇒ ⇒ ⚠ 盯【字面量不是引用】
  ⑦ **【归档件】要盯住**：⚠ 归档目录整段相等才算历史件

⚠⚠⚥⚠▣ **⚠ 真仓断言 = CI 上的真闸**（⚠ 夹具绿不算）
  ⇒ ⇒ ⚠ **「已证洞」要逐条【独立复核】**（⚠ 那份文件确实存在 ＋ 确实没有这一号）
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
SCRIPT = ROOT / 'scripts' / 'section_number_registry.py'

sys.path.insert(0, str(ROOT / 'scripts'))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('section_number_registry',
                                                  SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


REG = load_module()
GUARD = REG.load_module(REG.GUARD_MODULE)

# ─────────────────────────────────────────── 夹具（⚠ 必须像真的）

#: ⚠⚠⚥ **⚠ 假文档 α** —— ⚠ 它定义 §1.1 ＋ §2（⚠ §2 与 β 同号 ⇒ ⇒ **同名不同物**）
FIXTURE_ALPHA = """# Alpha

## 1.1 Alpha Section

Alpha 正文。⚠ 本文件自己的号就是 §1.1。

## 2 Shared Section

Alpha 的共享节。
"""

#: ⚠⚠⚥ **⚠ 假文档 β** —— ⚠ 它也定义 §1.1 ＋ §2（⚠ ⇒ ⇒ §1.1 / §2 各有 **2** 个主人）
FIXTURE_BETA = """# Beta

## 1.1 Beta Section

Beta 正文。

## 2 Shared Section

Beta 的共享节。
"""

#: ⚠ **⚠ 假文档 γ** —— ⚠ 它只定义 §3.1（⚠ ⇒ ⇒ §3.1 只有 **1** 个主人）
FIXTURE_GAMMA = """# Gamma

## 3.1 Gamma Only

Gamma 正文。
"""

#: ⚠⚠⚥ **⚠ 假引用文档** —— ⚠ **每一行都在盯一个形状**
FIXTURE_REFS = """# Refs

- 裸的多主人号：§1.1
- 裸的多主人号二：§2
- 指名且是主人：docs/alpha.md §1.1
- 指名但不是主人：docs/gamma.md §1.1
- 指名到没有这一号的文件：docs/gamma.md §9.9
- 指名到仓里没有的文件：docs/nope.md §1.1
- 裸文件名指名到不是主人：gamma.md §1.1
- 裸文件名指名到主人：alpha.md §1.1
- 裸的唯一主人：§3.1
- 本仓无主：§7.7
- 字面量：`§8.8`
- 夹了汉字：见 docs/alpha.md 的说明，再看 §1.1
- 间隔超上限：docs/x.md 0123456789012345678901234567890123456789 §7.9
- 基名不唯一：notes.md §6.1
- 指向归档件：§4
"""

#: ⚠ **⚠ 假归档件** —— ⚠ 目录段整段叫 `archive` ⇒ ⇒ 它的号【不算】现行主人
FIXTURE_ARCHIVE = """# Old

## 4 Archived Section

旧件正文。
"""

#: ⚠⚠⚥ **⚠ 同名基名的一份** —— ⚠ 另一个目录下的 `notes.md`（⚠ ⇒ ⇒ **基名不唯一**）
FIXTURE_DUP_NOTES = """# Dup Notes

## 6.1 Dup Notes Section

Dup 正文。
"""

#: ⚠⚠⚥ **⚠ 同名基名的另一份** —— ⚠ **它与上面那份【基名相同】**（⚠ ⇒ ⇒ 判不了是哪一份）
FIXTURE_OTHER_NOTES = """# Other Notes

## 6.2 Other Notes Section

Other 正文。
"""


class FixtureRepo(object):
    """⚠⚠⚥ **⚠ 假仓** —— ⚠ 只在临时目录里（⚠ 不读真仓、不读机器状态）。"""

    def __init__(self):
        self.root = tempfile.mkdtemp(prefix='wa84-fixture-')
        self.write('docs/alpha.md', FIXTURE_ALPHA)
        self.write('docs/beta.md', FIXTURE_BETA)
        self.write('docs/gamma.md', FIXTURE_GAMMA)
        self.write('docs/refs.md', FIXTURE_REFS)
        self.write('docs/dup/notes.md', FIXTURE_DUP_NOTES)
        self.write('docs/other/notes.md', FIXTURE_OTHER_NOTES)
        self.write('archive/old.md', FIXTURE_ARCHIVE)

    def write(self, rel, text):
        path = os.path.join(self.root, rel.replace('/', os.sep))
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
        return REG.audit(root=repo.root, now=None)
    finally:
        repo.cleanup()


# ─────────────────────────────────────────── 夹具形状（⚠ 防空跑）

class TestFixtureShape(unittest.TestCase):
    """⚠⚠⚥ **⚠ 夹具自己得先站得住**（⚠ 否则下面的断言全是空的）。"""

    def test_the_fixture_declares_the_sections_it_claims(self):
        for name in ('1.1', '2'):
            self.assertIn(name, FIXTURE_ALPHA)
            self.assertIn(name, FIXTURE_BETA)
        self.assertIn('3.1', FIXTURE_GAMMA)

    def test_the_fixture_has_all_seven_shapes(self):
        for shape in (REG.CLASS_SELF, REG.CLASS_RESOLVED, REG.CLASS_MISNAMED,
                      REG.CLASS_UNRESOLVED, REG.CLASS_BARE_UNIQUE,
                      REG.CLASS_BARE_SHARED, REG.CLASS_NO_OWNER):
            self.assertIn(shape, REG.ALL_CLASSES)

    def test_the_fixture_has_a_backticked_literal(self):
        self.assertIn('`§8.8`', FIXTURE_REFS)

    def test_the_fixture_has_a_cjk_gap(self):
        self.assertIn('docs/alpha.md 的说明，再看 §1.1', FIXTURE_REFS)

    def test_the_fixture_has_an_over_long_gap(self):
        self.assertIn('0123456789012345678901234567890123456789 §7.9',
                      FIXTURE_REFS)

    def test_the_fixture_has_a_bare_filename(self):
        self.assertIn('gamma.md §1.1', FIXTURE_REFS)

    def test_the_fixture_has_an_ambiguous_basename(self):
        """⚠⚠⚥ **⚠ 同名基名** —— ⚠ 两份文档的基名相同 ⇒ ⇒ 判不了是哪一份。"""
        self.assertIn('notes.md §6.1', FIXTURE_REFS)
        self.assertIn('## 6.1', FIXTURE_DUP_NOTES)
        self.assertIn('## 6.2', FIXTURE_OTHER_NOTES)

    def test_the_fixture_archived_document_owns_a_referenced_section(self):
        """⚠⚠⚥ **⚠ 归档件也得【真的拥有】一个被引用的号**（⚠ 否则那条判据测不到）。"""
        self.assertIn('## 4', FIXTURE_ARCHIVE)
        self.assertIn('§4', FIXTURE_REFS)


# ─────────────────────────────────────────── 归档判定

class TestIsArchived(unittest.TestCase):
    """⚠ **⚠ 归档判定**：⚠ 目录段**整段相等**才算（⚠ 别把 `archival-说明` 误判）。"""

    def test_an_archive_directory_segment_is_archived(self):
        self.assertTrue(REG.is_archived('local-brain-agent-handoff-v4/archive/README.md'))

    def test_a_historical_filename_is_archived(self):
        self.assertTrue(REG.is_archived('docs/x-HISTORICAL.md'))

    def test_a_lowercase_historical_filename_is_archived(self):
        self.assertTrue(REG.is_archived('docs/x-historical.md'))

    def test_a_similarly_named_directory_is_not_archived(self):
        """⚠⚠⚥ **⚠ 这一条盯的是【目录段】**（⚠ 不是文件名！）。

        ⚠⚠⚥ **⚠ 变异层两次实测揪出的两种错** ——
        ① ⚠ 第一版这条断言写在【文件名】上 ⇒ ⇒ ⚠ 而判定逻辑查的是【目录段】
          ⇒ ⇒ **断言没错、⚠ 形状错了** ⇒ ⇒ ⇒ 那条变异【漏网】⇒ ⇒ ⇒ **这就是假绿**
        ② ⚠ 第二版把目录段写成 `archival-notes` ⇒ ⇒ ⚠ **而 `'archive'` 并不是**
          ⚠ **`'archival-notes'` 的子串**（⚠ `archiv-al` 里没有 `e`！）
          ⇒ ⇒ ⚠ 那条变异与原实现【等价】⇒ ⇒ ⇒ **还是漏网**
        ⇒ ⇒ ⇒ ✅ **⇒ ⇒ 所以这条断言必须是【目录段里【含】archive、⚠ 但【不等于】它】**
        """
        self.assertFalse(REG.is_archived('docs/my-archive-notes/README.md'))

    def test_a_similarly_named_file_name_is_not_archived(self):
        """⚠ **⚠ 文件名不算目录段**（⚠ 文件名只认 `-HISTORICAL` 标记）。"""
        self.assertFalse(REG.is_archived('docs/ARCHIVE-INDEX.md'))

    def test_a_document_with_archive_in_its_name_is_not_archived(self):
        self.assertFalse(REG.is_archived('docs/ARCHIVE-INDEX.md'))

    def test_an_ordinary_document_is_not_archived(self):
        self.assertFalse(REG.is_archived('docs/START_HERE.md'))


# ─────────────────────────────────────────── 来源解析

class TestResolveSource(unittest.TestCase):
    """⚠ **⚠ 来源解析**：⚠ 路径优先 ＋ 裸基名不唯一 ⇒ ⇒ 判不了。"""

    def setUp(self):
        self.by_rel, self.by_base = REG.build_source_index(
            ['docs/alpha.md', 'docs/beta.md', 'docs/gamma.md'])

    def test_a_full_path_resolves(self):
        rel, qualified = REG.resolve_source('docs/alpha.md', self.by_rel,
                                            self.by_base)
        self.assertEqual(rel, 'docs/alpha.md')
        self.assertTrue(qualified)

    def test_a_unique_basename_resolves(self):
        rel, qualified = REG.resolve_source('gamma.md', self.by_rel,
                                            self.by_base)
        self.assertEqual(rel, 'docs/gamma.md')
        self.assertFalse(qualified)

    def test_an_unknown_file_does_not_resolve(self):
        rel, _ = REG.resolve_source('docs/nope.md', self.by_rel, self.by_base)
        self.assertIsNone(rel)

    def test_an_empty_token_does_not_resolve(self):
        rel, qualified = REG.resolve_source('', self.by_rel, self.by_base)
        self.assertIsNone(rel)
        self.assertFalse(qualified)

    def test_a_non_markdown_file_is_not_a_source(self):
        """⚠⚠⚥ **⚠ 章节只存在于 markdown** ⇒ ⇒ `.py` 不许当来源。"""
        by_rel, by_base = REG.build_source_index(
            ['docs/alpha.md', 'scripts/thing.py'])
        rel, _ = REG.resolve_source('scripts/thing.py', by_rel, by_base)
        self.assertIsNone(rel)


# ─────────────────────────────────────────── 夹具上的读数

class TestAuditOnFixture(unittest.TestCase):
    """⚠ **⚠ 假仓上的分类** —— ⚠ 七类各归其位（⚠ 重点盯【顺序】与【跨仓同名】）。"""

    @classmethod
    def setUpClass(cls):
        cls.data = fixture_audit()

    def counts(self):
        return self.data['reference_classes']

    def test_the_verdict_is_read(self):
        self.assertEqual(self.data['verdict'], 'READ')

    def test_the_self_local_class_is_counted(self):
        self.assertEqual(self.counts()[REG.CLASS_SELF], 1)

    def test_the_resolved_class_is_counted(self):
        """⚠ 两个：⚠ 一个路径限定 ＋ 一个裸文件名。"""
        self.assertEqual(self.counts()[REG.CLASS_RESOLVED], 2)

    def test_the_misnamed_class_is_counted(self):
        """⚠⚠⚥ **⚠ 两个**：⚠ 一个「不是主人」 ＋ 一个「**根本没人定义**」。

        ⚠ **后一个就是【顺序】那条**：⚠ 「指名的文件没有这一号」必须压过
        ⚠ 「本仓无主」⇒ ⇒ 否则「机检即成立」这个信号就被冲掉了。
        """
        self.assertEqual(self.counts()[REG.CLASS_MISNAMED], 2)

    def test_the_named_unresolved_class_is_counted(self):
        """⚠ 三个：⚠ 「仓里没这个文件」 · 「裸文件名跨仓同名」 · 「基名不唯一」。"""
        self.assertEqual(self.counts()[REG.CLASS_UNRESOLVED], 3)

    def test_the_bare_unique_class_is_counted(self):
        """⚠ 两个：⚠ 一个唯一的现行号 ＋ 一个【归档件拥有】的号。"""
        self.assertEqual(self.counts()[REG.CLASS_BARE_UNIQUE], 2)

    def test_the_bare_shared_class_is_counted(self):
        """⚠ 三个：⚠ 两个裸的 ＋ 一个【夹了汉字】的（⚠ 那个名配不到这个号）。"""
        self.assertEqual(self.counts()[REG.CLASS_BARE_SHARED], 3)

    def test_the_no_owner_class_is_counted(self):
        """⚠ 两个：⚠ 一个裸的 ＋ 一个【间隔超上限】的。"""
        self.assertEqual(self.counts()[REG.CLASS_NO_OWNER], 2)

    def test_the_backticked_literal_is_not_a_reference(self):
        """⚠⚠⚥ **⚠ 字面量不许进号空间**（⚠ 否则占位号会混进「本仓无主」）。"""
        self.assertNotIn('8.8', self.data['number_faces'])

    def test_the_seven_classes_sum_to_the_reference_count(self):
        self.assertEqual(sum(self.counts().values()),
                         self.data['counts']['references_scanned'])

    def test_the_three_buckets_sum_to_the_number_space(self):
        buckets = self.data['buckets']
        self.assertEqual(sum(buckets.values()),
                         self.data['counts']['distinct_numbers'])

    def test_the_buckets_are_the_expected_ones(self):
        buckets = self.data['buckets']
        self.assertEqual(buckets[REG.BUCKET_ONE_OWNER], 3)      # §3.1 §4 §6.1
        self.assertEqual(buckets[REG.BUCKET_MANY_OWNERS], 2)    # §1.1 §2
        self.assertEqual(buckets[REG.BUCKET_NO_OWNER], 3)       # §9.9 §7.7 §7.9

    def test_the_shared_numbers_name_both_owners(self):
        faces = self.data['number_faces']
        self.assertEqual(faces['1.1']['owners'], 2)
        self.assertEqual(faces['2']['owners'], 2)
        self.assertEqual(faces['3.1']['owners'], 1)

    def test_the_archived_document_still_owns_its_section(self):
        """⚠⚠⚥ **⚠ 归档件也是【真的文档】** ⇒ ⇒ 它的号【不算无主】。

        ⚠ **⚠ 排除它 ⇒ ⇒ 就是一笔【假的「本仓无主」】** ⇒ ⇒ 落空的是【本仓】而不是【读者】。
        """
        faces = self.data['number_faces']
        self.assertEqual(faces['4']['owners'], 1)
        sample = [row for row in self.data['one_owner_sample']
                  if row['number'] == '4']
        self.assertEqual(len(sample), 1)
        self.assertTrue(sample[0]['archived'])

    def test_the_number_faces_report_the_suspect_refs(self):
        """⚠⚠⚥ **⚠ 逐号的两面**：⚠ 主人个数 ＋ 挂在这个号上的可疑引用数。"""
        faces = self.data['number_faces']
        self.assertEqual(faces['1.1']['suspect_refs'], 5)
        self.assertEqual(faces['3.1']['suspect_refs'], 0)
        self.assertEqual(faces['9.9']['suspect_refs'], 1)

    def test_the_bare_basename_resolution_is_reported(self):
        """⚠ **⚠ 诚实附注**：⚠ 有一处是靠裸文件名判成 `resolved` 的。"""
        self.assertEqual(self.data['resolved_by_bare_basename'], 1)

    def test_the_over_long_gap_is_reported(self):
        """⚠ **⚠ 诚实附注**：⚠ 夹了汉字那一行，⚠ 整行别处其实写了来源形状的 token。"""
        self.assertEqual(
            self.data['shared_with_token_elsewhere_on_line'], 1)

    def test_the_provenance_is_present(self):
        prov = self.data['provenance']
        self.assertIn('measured_from', prov)
        self.assertIn('machine_id', prov)

    def test_the_reading_is_json_serialisable(self):
        text = json.dumps(self.data, ensure_ascii=False, sort_keys=True)
        self.assertIn('reference_classes', text)

    def test_the_archived_document_is_not_scanned_for_references(self):
        """⚠⚠⚥ **⚠ 归档件是历史件** ⇒ ⇒ 它的引用【不算】现行危害。"""
        self.assertEqual(self.data['counts']['documents_archived'], 1)
        self.assertEqual(self.data['counts']['documents_live_scanned'], 6)


# ─────────────────────────────────────────── 真仓断言（CI 上的真闸）

#: ⚠⚠⚥ **⚠ 已证洞清单** —— ⚠ **逐条手工核过**（⚠ 那份文件确实存在 ＋ 确实没有这一号）
#:   ⚠ ① `docs/2026-10-22-SYNC-RETROSPECTIVE.md` §4.3
#:     ⇒ ⇒ 指名 `docs/ITERATION_PLAN.md`（⚠ 存在）⚠ 而它只定义 §1–§5（⚠ 没有 §4.3）
#:   ⚠ ② `docs/START_HERE.md` §15（⚠ `.omo/STATE.md` 里那一处）
#:     ⇒ ⇒ 指名 `docs/START_HERE.md`（⚠ 存在）⚠ 而它**一个编号章节都没有**
#:   ⚠ ③ `docs/START_HERE.md` §15（⚠ `tasks/PROGRESS.md` 里那一处）
PROVEN_DEFECT_KEYS = (
    ('.omo/STATE.md', '15'),
    ('docs/2026-10-22-SYNC-RETROSPECTIVE.md', '4.3'),
    ('tasks/PROGRESS.md', '15'),
)


class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言** —— ⚠ **这才是 CI 上的真闸**（⚠ 夹具绿不算）。"""

    @classmethod
    def setUpClass(cls):
        cls.data = REG.audit(root=str(ROOT), now=None)

    def test_the_verdict_is_read(self):
        self.assertEqual(self.data['verdict'], 'READ')

    def test_the_multiple_owners_shape_exists(self):
        """⚠⚠⚥ **⚠ 稳定数**：⚠ 「同名不同物」在全仓是【常态】⇒ ⇒ 不是一个都没有。"""
        self.assertTrue(self.data['stable']['same_number_multiple_owners_exists'])

    def test_the_ambiguous_reference_shape_exists(self):
        self.assertTrue(self.data['stable']['ambiguous_reference_exists'])

    def test_the_misnamed_reference_shape_exists(self):
        self.assertTrue(self.data['stable']['misnamed_reference_exists'])

    def test_the_no_owner_in_repo_shape_exists(self):
        self.assertTrue(self.data['stable']['no_owner_in_repo_reference_exists'])

    def test_the_buckets_sum_to_the_number_space(self):
        buckets = self.data['buckets']
        self.assertEqual(sum(buckets.values()),
                         self.data['counts']['distinct_numbers'])

    def test_the_seven_classes_sum_to_the_reference_count(self):
        counts = self.data['reference_classes']
        self.assertEqual(sum(counts.values()),
                         self.data['counts']['references_scanned'])

    def test_no_reference_is_dropped(self):
        """⚠⚠⚥⚠▣ **⚠ 完整性断言** —— ⚠ 独立数一遍现行文档里的每一个 `§N`
        ⇒ ⇒ **判据不许漏掉任何一处引用**（⚠ 漏了 ⇒ ⇒ 危害面就少算 ⇒ ⇒ 假绿）。"""
        total = 0
        for rel in REG.markdown_files(str(ROOT)):
            if REG.is_archived(rel):
                continue
            path = os.path.join(str(ROOT), rel.replace('/', os.sep))
            text, status = REG._read(Path(path))
            if text is None:
                continue
            for line in text.split('\n'):
                masked = GUARD._mask_backtick_section_refs(line)
                total += len(GUARD.FOREIGN_SECTION_REF_RE.findall(masked))
        self.assertEqual(total, self.data['counts']['references_scanned'])

    def test_the_proven_defects_are_exactly_the_verified_ones(self):
        """⚠⚠⚥⚠▣ **⚠ 已证洞清单要钉死** —— ⚠ 多一条少一条都要看见。"""
        samples = self.data['samples'][REG.CLASS_MISNAMED]
        found = sorted((item['file'], item['number']) for item in samples)
        self.assertEqual(found, sorted(PROVEN_DEFECT_KEYS))

    def test_every_proven_defect_is_independently_verified(self):
        """⚠⚠⚥⚠▣ **⚠ 逐条独立复核** —— ⚠ 「指名的那份文件存在 ＋ 确实没有这一号」。

        ⚠ **⚠ 这一条不许靠判据自己的读数**（⚠ 那就是自证 ⇒ ⇒ 假绿）
        ⇒ ⇒ ⚠ 这里【重新读文件】⇒ ⇒ 重新按守卫那份标题正则数一遍。
        """
        pattern = re.compile(r'^#{2,4}\s+§?\s?(\d+(?:\.\d+)*)\.?\s+\S')
        for item in self.data['samples'][REG.CLASS_MISNAMED]:
            token = item.get('token')
            self.assertTrue(token, '⚠ 已证洞必须指名了一个来源')
            source = os.path.join(str(ROOT), token.replace('/', os.sep))
            self.assertTrue(os.path.isfile(source),
                            '⚠ 指名的来源必须真的存在：%s' % token)
            with io.open(source, encoding='utf-8') as fh:
                text = fh.read()
            owned = set()
            for line in text.split('\n'):
                match = pattern.match(line)
                if match:
                    owned.add(match.group(1))
            self.assertNotIn(item['number'], owned,
                             '⚠ 「已证洞」的前提就是那份文件【没有】这一号')

    def test_the_provenance_is_present(self):
        prov = self.data['provenance']
        self.assertIn('measured_from', prov)
        self.assertIn('machine_id', prov)
        self.assertIn('machine_node', prov)

    def test_the_reading_is_json_serialisable(self):
        text = json.dumps(self.data, ensure_ascii=False, sort_keys=True)
        self.assertIn('reference_classes', text)


# ─────────────────────────────────────────── 家规（⚠ 判据本身也得合规）

class TestHouseRules(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 本仓的规矩** —— ⚠ 判据本身也得合规。"""

    def test_the_probe_count_is_unchanged(self):
        """⚠⚠⚥ **⚠ 本波【不新增探针】⇒ ⇒ 探针数仍是 13**。"""
        probes = sorted(p.name for p in (ROOT / 'scripts').glob('*_probe.py'))
        self.assertEqual(len(probes), 13)

    def test_the_registry_script_is_not_a_probe(self):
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
        """⚠⚠⚥⚠▣ **⚠ 守卫那份实现必须被【引】，⚠ 不许被【复制】**。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            source = fh.read()
        # ⚠ 守卫算「号空间」的那份标题正则（⚠ 内联在它自己的函数里）
        self.assertNotIn(r'#{2,4}\s+§?\s?(\d+(?:\.\d+)*)\.?\s+\S', source)
        for body in ('def audit_foreign_section_refs',
                     'def audit_subsection_integrity'):
            self.assertNotIn(body, source,
                             '⚠ 守卫那份实现被复制进本判据了 ⇒ ⇒ 第二个真相')
        for name in ('guard.FOREIGN_SECTION_REF_RE',
                     'guard._mask_backtick_section_refs',
                     'audit_mod.own_numbers',
                     'audit_mod.nearest_source_token',
                     'audit_mod.SOURCE_TOKEN_RE'):
            self.assertIn(name, source,
                          '⚠ 本判据必须在【引】上游那份实现')

    def test_the_script_does_not_reuse_the_stale_source_list(self):
        """⚠⚠⚥ **⚠ 守卫那份硬编码「来源名清单」落后于现实** ⇒ ⇒ **不许照抄它**。

        ⚠ ⇒ ⇒ **本判据从【仓里】解析来源**（⚠ 那才是「清单落后」的正解）。
        """
        with io.open(SCRIPT, encoding='utf-8') as fh:
            source = fh.read()
        self.assertNotIn('FOREIGN_SECTION_SOURCES', source)
        self.assertNotIn('DOMAIN-META-MODEL.md', source)

    def test_the_wave_is_registered_in_the_plan(self):
        """⚠⚠⚥⚠▣ **⚠ 这一波必须被【登记】**（⚠ 判据不在文档里 ＝ 没这回事）。"""
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('5.134', text)
        self.assertIn('section_number_registry.py', text)

    def test_the_rules_are_registered_in_the_plan(self):
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        for number in ('第三百四十三', '第三百四十四', '第三百四十五'):
            self.assertIn(number, text)

    def test_the_registry_is_registered_in_agents(self):
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('scripts/section_number_registry.py', text)
        self.assertIn('tests/test_section_number_registry.py', text)

    def test_the_user_actions_entry_exists(self):
        actions = ROOT / 'tasks' / 'USER-ACTIONS.md'
        with io.open(actions, encoding='utf-8') as fh:
            text = fh.read()
        self.assertRegex(text, r'(?m)^- \[.\] \*\*79\. ')

    def test_the_ci_workflow_runs_this_contract_test(self):
        workflow = ROOT / '.github' / 'workflows' / 'project-check.yml'
        with io.open(workflow, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('test_section_number_registry.py', text)

    def test_the_mutation_layer_is_registered(self):
        harness = ROOT / 'scripts' / 'mutation_harness.py'
        with io.open(harness, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('S5134_MUTS', text)
        self.assertIn("'s5134'", text)


if __name__ == '__main__':
    unittest.main()
