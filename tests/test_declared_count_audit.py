# -*- coding: utf-8 -*-
"""**散文的条数声明**体检 —— 合同测试（§5.146）

⚠⚠⚥⚠▣ **这一波问的是「文档里那些『N 项 / N 条』的声明，还算数吗」** ——
⚠ USER-ACTIONS **#92**：⚠ `docs/DOC-LAYERS.md` 的「登记 **23** 项资产」腐了很久
⇒ ⇒ 而**没有任何判据盯着它** ⇒ ⇒ **散文里的条数声明没有机器校核**

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带假文档 ＋ 假注册表 ＋ 假锚点表 ＋ 假端口表 ＋ 假节点表
⇒ ⇒ **不读真仓、不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**
⚠⚠⚥⚠▣ **⚠ 夹具必须【真的像它要抓的那个形状】** ——
  ① **声明数 ≠ 实物数**（⚠ 声明腐了 ⇒ ⇒ 判**漂**，⚠ 漂 ≠ 破）
  ② **同一个量被说了两个数**（⚠ 文档自相矛盾 ⇒ ⇒ 判**破**）
  ③ **实物读不到**（⚠ 读不到 ≠ 0 ⇒ ⇒ 判**不可判**）
  ④ **像条数声明却没人认领**（⚠ 不可判 ≠ 没坏）
  ⑤ **历史叙述**（⚠ 带「曾 / 原先」⇒ ⇒ 不参与对账）
"""
from __future__ import annotations

import ast
import contextlib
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
SCRIPT = ROOT / 'scripts' / 'declared_count_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))

from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('declared_count_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


DCA = load_module()


# ─────────────────────────────────────────── 夹具（⚠ 必须像真的）

def asset(aid, domain):
    """⚠ **一条资产**（⚠ 形状照抄真注册表的那两个被读的键）。"""
    return {'asset_id': aid, 'domain': domain}


def registry_doc(assets):
    """⚠ **假注册表**（⚠ `coverage` 段照抄真注册表的键名）。"""
    return {
        'schema_version': 'work-agent.assets/v1',
        'assets': list(assets),
        'coverage': {'in_scope_domains': ['home', 'cloud'],
                     'out_of_scope_domains': ['work_lab']},
    }


#: ⚠ **假文档**（⚠ 六种被认领的量各来一处 ＋ 一处像声明却没人认领 ＋ 一处历史叙述）
SAMPLE_DOC = (
    '# 层级边界\n\n'
    '`config/assets.json` 登记 **9** 项资产，其中 `work_lab` **7** 项。\n\n'
    '| 载体 | 状态 |\n|---|---|\n'
    '| 机器锚点表 | 已生效（2026-10-23，**6** 条锚点） |\n'
    '| 跨线端口索引 | 已生效（补登记：3 → **8** 条） |\n'
    '| 节点清单 | 其节点清单在配置里（**5** 项：**PVE 宿主**） |\n'
    '| 某一族 | `um870` 3 项 |\n'
    '| 另一个族 | `intel-mini` 四项 |\n'
    '| 没人认领的 | `config/assets.json` 的 **12** 项说法 |\n'
    '| 旧账 | 2026-10-20 前的 3 条曾缺 |\n'
    # ⚠ **形状像端口、但这一行【不说端口】** ⇒ ⇒ 认领闸必须挡住它
    '| 用例数 | 台账门禁补了 12 → 16 条 |\n'
    # ⚠ **族名不在注册表里** ⇒ ⇒ 那个声明不许拿「实物 0」去对账
    '| 不在册的族 | `backup` 三项 |\n'
)


#: ⚠ **带【过程记录区】的假文档**（⚠ `### 5.N` 小节里的数记的是【当时】的）
PROCESS_DOC = (
    '# 层级边界\n\n'
    '`config/assets.json` 登记 **9** 项资产。\n\n'
    '### 5.901 过程记录小节\n\n'
    '| 机器锚点表 | 当时是 **2** 条锚点 |\n'
)


def source_asset(aid, domain, specs=None, observed='2026-10-30T00:00:00Z'):
    """⚠ **一条【带观测字段】的资产**（⚠ §5.148 那族要读这两个键）。"""
    return {'asset_id': aid, 'domain': domain,
            'observed_specs': specs if specs is not None else {'cpu_cores': 8},
            'observed_at': observed}


#: ⚠ **【实物主语】的假注册表**（⚠ **5 条 资产** · ⚠ **2 条规格为空** · ⚠ **1 条没观测时间** · ⚠ **1 条 work_lab**）
SOURCE_ASSETS = [
    source_asset('s-01', 'home'),
    source_asset('s-02', 'home', specs={}),
    source_asset('s-03', 'home'),
    source_asset('s-04', 'home', specs={}, observed=None),
    source_asset('s-05', 'work_lab'),
]


#: ⚠ **§5.148 的假文档**（⚠ **主语就是那件实物自己**：⚠ 文件路径 · ⚠ 字段名）
SOURCE_DOC = (
    '# 现状\n\n'
    '`config/assets.json`（**5** 条，**2** 条 `observed_specs` 为空、**1** 条 `observed_at` 为 null）\n\n'
    '`config/ports.json`（**4**）\n\n'
    '**7** 台 bot 已登记在 `ops_config.json` 的 `bots_fleet`\n\n'
    '`ops_config.json` 的 `nodes` **3** 项\n\n'
    '`config/assets.json` **5** 条里那批机器\n\n'
    '| 用例数 | 台账门禁补了 3 → 8 条 |\n'
)


def face_of(result, name):
    """⚠ 取某一个面。"""
    for face in result.get('faces') or []:
        if face['face'] == name:
            return face
    return None


def row_of(face, key, group=None):
    """⚠ 取某一个面里的某一行（⚠ 按键 ＋ 族名）。"""
    for row in (face or {}).get('rows') or []:
        if row['key'] == key and (row['group'] or '') == (group or ''):
            return row
    return None


class DeclaredCountFixture(unittest.TestCase):
    """⚠ **夹具基类**（⚠ 每个用例一套假仓 ⇒ ⇒ 用例之间互不污染）。"""

    def setUp(self):
        self.base = tempfile.mkdtemp(prefix='wa96-')
        self.addCleanup(shutil.rmtree, self.base, True)
        # ⚠⚠⚥ **缓存是模块级的** ⇒ ⇒ 夹具之间必须清（⚠ 否则会读到上一个用例的文件）
        DCA._CACHE.clear()
        self.addCleanup(DCA._CACHE.clear)

    def build(self, doc=None, assets=None, anchors=None, ports=None, ops=None,
              omit=(), extra_docs=None):
        """⚠ **搭一套假仓** ⇒ ⇒ 返回仓根。"""
        repo = os.path.join(self.base, 'repo')
        os.makedirs(os.path.join(repo, 'docs'))
        with io.open(os.path.join(repo, 'docs', 'DOC-LAYERS.md'), 'w',
                     encoding='utf-8') as fh:
            fh.write(SAMPLE_DOC if doc is None else doc)

        # ⚠⚠⚥ **§5.149：可以再摆几册**（⚠ 用来验「射程」与「射程外」）
        for rel, text in (extra_docs or {}).items():
            self.write_doc(repo, rel, text)

        def write_json(rel, data):
            if tuple(rel) in omit:
                return
            path = os.path.join(repo, *rel)
            parent = os.path.dirname(path)
            if parent and not os.path.isdir(parent):
                os.makedirs(parent)
            with io.open(path, 'w', encoding='utf-8') as fh:
                fh.write(json.dumps(data, ensure_ascii=False))

        write_json(('config', 'assets.json'), assets if assets is not None else
                   registry_doc([asset('alpha', 'home'),
                                 asset('beta', 'home'),
                                 asset('um870-a', 'work_lab'),
                                 asset('um870-b', 'work_lab'),
                                 asset('um870-c', 'work_lab'),
                                 asset('intel-mini-01', 'work_lab'),
                                 asset('intel-mini-02', 'work_lab'),
                                 asset('intel-mini-03', 'work_lab'),
                                 asset('intel-mini-04', 'work_lab')]))
        write_json(('config', 'machine-anchors.json'),
                   anchors if anchors is not None else
                   {'anchors': [{'anchor_id': 'a%d' % i} for i in range(6)]})
        write_json(('config', 'ports.json'),
                   ports if ports is not None else
                   {'ports': [{'name': 'p%d' % i} for i in range(8)]})
        write_json(('scripts', 'ops_engine', 'config', 'ops_config.json'),
                   ops if ops is not None else
                   {'nodes': [{'hostname': 'n1'}, {'hostname': 'n2'}],
                    'bots_fleet': [{'hostname': 'b1'}, {'hostname': 'b2'},
                                   {'hostname': 'b3'}]})
        return repo

    def run_audit(self, **kwargs):
        """⚠ **搭仓 ＋ 跑判据** ⇒ ⇒ 返回完整读数。"""
        repo = self.build(**kwargs)
        self.repo = repo
        return DCA.audit(repo)

    @staticmethod
    def write_doc(repo, rel, text):
        """⚠ **在假仓里摆一册**（⚠ `rel` ＝ 相对仓根的路径分段）。"""
        path = os.path.join(repo, *rel)
        parent = os.path.dirname(path)
        if parent and not os.path.isdir(parent):
            os.makedirs(parent)
        with io.open(path, 'w', encoding='utf-8') as fh:
            fh.write(text)
        return path


class TestDocLoading(DeclaredCountFixture):
    """⚠ **读不到文档 ⇒ ⇒ 什么都判不了**（⚠ 读不到 ≠ 没漂 ≠ 没问题）。"""

    def test_a_missing_document_is_unjudgeable(self):
        """⚠ **文档不在 ⇒ ⇒ 整体【不可判】**。"""
        repo = self.build()
        os.remove(os.path.join(repo, 'docs', 'DOC-LAYERS.md'))
        result = DCA.audit(repo)
        self.assertEqual(result['verdict'], DCA.STATE_UNJUDGEABLE)
        self.assertEqual(result['doc']['state'], 'DOC_MISSING')
        self.assertEqual(result['faces'], [])

    def test_an_unreadable_document_is_unjudgeable(self):
        """⚠ **文档是目录 ⇒ ⇒ 不可判**（⚠ 读不到 ≠ 缺 ⇒ ⇒ 理由要分开）。"""
        repo = self.build()
        os.remove(os.path.join(repo, 'docs', 'DOC-LAYERS.md'))
        os.makedirs(os.path.join(repo, 'docs', 'DOC-LAYERS.md'))
        result = DCA.audit(repo)
        self.assertEqual(result['doc']['state'], 'DOC_UNREADABLE')
        self.assertEqual(result['verdict'], DCA.STATE_UNJUDGEABLE)


class TestAnchoredFace(DeclaredCountFixture):
    """⚠ **面 ①：认领了的声明逐条对账**（⚠ 声明数 vs 实物数）。"""

    def test_a_matching_claim_is_intact(self):
        """⚠ **声明 ＝ 实物 ⇒ ⇒ INTACT**。"""
        result = self.run_audit()
        face = face_of(result, 'anchored')
        self.assertEqual(face['state'], DCA.STATE_INTACT)
        row = row_of(face, 'asset_total')
        self.assertEqual(row['declared'], [9])
        self.assertEqual(row['physical'], 9)

    def test_a_stale_claim_is_drift_not_broken(self):
        """⚠⚠⚥ **声明 ≠ 实物 ⇒ ⇒ 判【漂】**（⚠ 漂 ≠ 破：⚠ 声明腐了不是契约被破）。"""
        doc = SAMPLE_DOC.replace('登记 **9** 项资产', '登记 **2** 项资产')
        result = self.run_audit(doc=doc)
        face = face_of(result, 'anchored')
        row = row_of(face, 'asset_total')
        self.assertEqual(row['state'], DCA.STATE_DRIFT)
        self.assertEqual(row['declared'], [2])
        self.assertEqual(row['physical'], 9)

    def test_the_same_quantity_with_two_numbers_is_broken(self):
        """⚠⚠⚥ **同一个量被说了两个数 ⇒ ⇒ 判【破】**（⚠ 文档自相矛盾）。"""
        doc = SAMPLE_DOC + '\n| 再说一遍 | `config/assets.json` 登记 **2** 项资产 |\n'
        result = self.run_audit(doc=doc)
        face = face_of(result, 'anchored')
        row = row_of(face, 'asset_total')
        self.assertEqual(row['state'], DCA.STATE_BROKEN)
        self.assertEqual(row['declared'], [2, 9])

    def test_an_unreadable_source_is_unjudgeable(self):
        """⚠⚠⚥ **实物读不到 ⇒ ⇒ 不可判**（⚠ 读不到 ≠ 0 ≠ 没漂）。"""
        result = self.run_audit(omit=(('config', 'assets.json'),))
        face = face_of(result, 'anchored')
        row = row_of(face, 'asset_total')
        self.assertEqual(row['state'], DCA.STATE_UNJUDGEABLE)
        self.assertIsNone(row['physical'])

    def test_the_physical_count_is_read_from_the_file(self):
        """⚠⚠⚥ **实物条数必须从【文件】推**（⚠ 不许写死 ⇒ ⇒ 改文件读数就得变）。"""
        assets = registry_doc([asset('alpha', 'home')])
        result = self.run_audit(assets=assets)
        face = face_of(result, 'anchored')
        row = row_of(face, 'asset_total')
        self.assertEqual(row['physical'], 1)
        self.assertEqual(row['state'], DCA.STATE_DRIFT)

    def test_a_chinese_numeral_claim_is_understood(self):
        """⚠ **中文数字也算数**（⚠ 文档里写的是「二项」）。"""
        result = self.run_audit()
        face = face_of(result, 'anchored')
        row = row_of(face, 'group_count', 'intel-mini')
        self.assertEqual(row['declared'], [4])
        self.assertEqual(row['physical'], 4)

    def test_every_declared_quantity_matches_the_physical_one(self):
        """⚠⚠⚥ **逐量对账**（⚠ 面 ① 的核心 ⇒ 声明数 ＝ 实物数）。"""
        result = self.run_audit()
        pairs = {}
        for row in face_of(result, 'anchored')['rows']:
            pairs[(row['key'], row['group'])] = (row['declared'], row['physical'])
        self.assertEqual(pairs, {
            ('asset_total', None): ([9], 9),
            ('work_lab_total', None): ([7], 7),
            ('group_count', 'um870'): ([3], 3),
            ('group_count', 'intel-mini'): ([4], 4),
            ('anchor_total', None): ([6], 6),
            ('port_total', None): ([8], 8),
            ('ops_node_total', None): ([5], 5),
        })

    def test_the_row_says_where_the_claim_sits(self):
        """⚠ **每一行都要说清【它在哪一行】**（⚠ 不然没法复核）。"""
        result = self.run_audit()
        face = face_of(result, 'anchored')
        row = row_of(face, 'asset_total')
        self.assertTrue(row['lines'])
        self.assertTrue(all(isinstance(n, int) for n in row['lines']))


class TestAggregation(DeclaredCountFixture):
    """⚠⚠⚥ **面级优先序**（⚠ 破了 > 不可判 > 漂 > 守住 ⇒ ⇒ 不许折成一个数）。"""

    def test_a_broken_face_beats_an_unjudgeable_one(self):
        """⚠⚠⚥ **破 > 不可判**（⚠ 优先序不许被换掉）。"""
        doc = SAMPLE_DOC + '\n| 再说一遍 | `config/assets.json` 登记 **2** 项资产 |\n'
        result = self.run_audit(doc=doc)
        self.assertEqual(face_of(result, 'anchored')['state'], DCA.STATE_BROKEN)
        self.assertEqual(face_of(result, 'unanchored')['state'],
                         DCA.STATE_UNJUDGEABLE)
        self.assertEqual(result['verdict'], DCA.STATE_BROKEN)

    def test_an_unjudgeable_face_beats_a_drift_one(self):
        """⚠⚠⚥ **不可判 > 漂**（⚠ 不可判不许被折成「没漂」）。"""
        doc = SAMPLE_DOC.replace('登记 **9** 项资产', '登记 **2** 项资产')
        result = self.run_audit(doc=doc)
        self.assertEqual(face_of(result, 'anchored')['state'], DCA.STATE_DRIFT)
        self.assertEqual(result['verdict'], DCA.STATE_UNJUDGEABLE)


class TestUnanchoredFace(DeclaredCountFixture):
    """⚠ **面 ②：像条数声明却没人认领**（⚠ **不可判 ≠ 没坏**）。"""

    def test_an_unclaimed_count_claim_is_unjudgeable(self):
        """⚠⚠⚥ **没人认领 ⇒ ⇒ 判【不可判】**（⚠ **不是「没问题」**）。"""
        result = self.run_audit()
        face = face_of(result, 'unanchored')
        self.assertEqual(face['state'], DCA.STATE_UNJUDGEABLE)
        self.assertEqual(len(face['rows']), 2)

    def test_the_unclaimed_row_quotes_the_original_text(self):
        """⚠⚠⚥ **必须报原文**（⚠ 不然没法人工处置）。"""
        result = self.run_audit()
        row = face_of(result, 'unanchored')['rows'][0]
        self.assertIn('12', row['text'])
        self.assertIn('config/assets.json', row['text'])
        self.assertIsInstance(row['line'], int)

    def test_a_bold_count_claim_is_still_a_count_claim(self):
        """⚠⚠⚥⚠▣ **加粗不许把声明变成「不是声明」**（⚠ 那会让它静默漏网）。"""
        doc = '| 没人认领的 | `config/assets.json` 的 **12** 项说法 |\n'
        result = self.run_audit(doc=doc)
        face = face_of(result, 'unanchored')
        self.assertEqual(len(face['rows']), 1)

    def test_a_fully_claimed_document_has_no_unanchored_row(self):
        """⚠ **全被认领 ⇒ ⇒ 这一面 INTACT**（⚠ 空集也是读数）。"""
        doc = '`config/assets.json` 登记 **9** 项资产，其中 `work_lab` **7** 项。\n'
        result = self.run_audit(doc=doc)
        face = face_of(result, 'unanchored')
        self.assertEqual(face['state'], DCA.STATE_INTACT)
        self.assertEqual(face['rows'], [])

    def test_a_narrative_count_without_a_repo_path_is_not_a_declared_count(self):
        """⚠⚠⚥ **「读到一条结论时，问三句」不是在说【仓库里某个东西有几条】**。"""
        doc = '读到一条结论时，问三句：三条线不合并代码。\n'
        result = self.run_audit(doc=doc)
        self.assertEqual(face_of(result, 'unanchored')['rows'], [])

    def test_a_repo_path_without_a_count_token_is_not_a_declared_count(self):
        """⚠ **只谈路径、不谈条数 ⇒ ⇒ 不是条数声明**。"""
        doc = '登记处落在 `config/assets.json` 里。\n'
        result = self.run_audit(doc=doc)
        self.assertEqual(face_of(result, 'unanchored')['rows'], [])

    def test_an_absolute_path_is_not_a_repo_relative_path(self):
        """⚠⚠⚥ **绝对路径不算【仓内相对路径】**（⚠ 否则系统路径会涌进来）。"""
        doc = '`/etc/hosts` 里有 3 条记录。\n'
        result = self.run_audit(doc=doc)
        self.assertEqual(face_of(result, 'unanchored')['rows'], [])

    def test_a_home_relative_path_is_not_a_repo_relative_path(self):
        """⚠⚠⚥ **`~/` 开头也不算【仓内相对路径】**。"""
        doc = '`~/.config/thing` 里有 3 条记录。\n'
        result = self.run_audit(doc=doc)
        self.assertEqual(face_of(result, 'unanchored')['rows'], [])


class TestHistoricalFace(DeclaredCountFixture):
    """⚠ **面 ③：历史叙述**（⚠ 不参与对账 ⇒ ⇒ 但要报数）。"""

    def test_a_historical_narrative_is_reported(self):
        """⚠ **历史叙述也要被看见**（⚠ 不然就成了盲区）。"""
        result = self.run_audit()
        face = face_of(result, 'historical')
        self.assertEqual(len(face['rows']), 1)
        self.assertIn('3 条', face['rows'][0]['text'])

    def test_a_historical_narrative_does_not_enter_the_anchored_face(self):
        """⚠⚠⚥ **历史叙述不许进对账面**（⚠ 否则它会把实物数算歪）。"""
        result = self.run_audit()
        historical_lines = set(row['line'] for row in
                               face_of(result, 'historical')['rows'])
        self.assertTrue(historical_lines)
        for row in face_of(result, 'anchored')['rows']:
            self.assertFalse(historical_lines.intersection(row['lines']))

    def test_a_historical_claim_shape_does_not_enter_the_anchored_face(self):
        """⚠⚠⚥ **历史叙述即使长着【现役声明的形状】也不许进对账面**。"""
        doc = '| 旧口径 | 曾有 **9** 项资产（`config/assets.json`） |\n'
        result = self.run_audit(doc=doc)
        self.assertIsNone(row_of(face_of(result, 'anchored'), 'asset_total'))
        self.assertEqual(len(face_of(result, 'historical')['rows']), 1)

    def test_a_date_alone_does_not_make_a_claim_historical(self):
        """⚠⚠⚥ **日期常是【测量日】⇒ ⇒ 日期不算历史标记**。"""
        doc = '| 机器锚点表 | 已生效（2026-10-23，**6** 条锚点） |\n'
        result = self.run_audit(doc=doc)
        row = row_of(face_of(result, 'anchored'), 'anchor_total')
        self.assertIsNotNone(row)
        self.assertEqual(row['state'], DCA.STATE_INTACT)
        self.assertEqual(face_of(result, 'historical')['rows'], [])

    def test_the_markers_are_deliberately_narrow(self):
        """⚠⚠⚥ **「旧」一个字不够**（⚠ 太宽会把现役声明一起吃掉）。"""
        doc = '| 旧口径 | `config/assets.json` 的旧的 3 条说法 |\n'
        result = self.run_audit(doc=doc)
        self.assertEqual(face_of(result, 'historical')['rows'], [])
        self.assertEqual(len(face_of(result, 'unanchored')['rows']), 1)


class TestGranularity(DeclaredCountFixture):
    """⚠⚠⚥ **判定单位的粒度**（⚠ 表格按单元格 · 散文按句）。"""

    def test_a_table_cell_is_judged_on_its_own(self):
        """⚠⚠⚥ **同一行里：一格是旧口径、一格是现役声明**。"""
        doc = ('| 口径 | 旧说法 | 现说法 |\n|---|---|---|\n'
               '| 一行 | 曾有 3 条 | `config/assets.json` 登记 **9** 项资产 |\n')
        result = self.run_audit(doc=doc)
        row = row_of(face_of(result, 'anchored'), 'asset_total')
        self.assertIsNotNone(row)
        self.assertEqual(row['state'], DCA.STATE_INTACT)
        self.assertEqual(row['declared'], [9])

    def test_a_sentence_is_judged_on_its_own(self):
        """⚠⚠⚥ **同一行里两句：一句历史、一句现役**。"""
        doc = '曾有 3 条口径。`config/assets.json` 登记 **9** 项资产。\n'
        result = self.run_audit(doc=doc)
        row = row_of(face_of(result, 'anchored'), 'asset_total')
        self.assertIsNotNone(row)
        self.assertEqual(row['state'], DCA.STATE_INTACT)
        self.assertEqual(row['declared'], [9])
        self.assertEqual(len(face_of(result, 'historical')['rows']), 1)

    def test_the_line_is_split_into_two_units(self):
        """⚠ **粒度到句**（⚠ 按行切 ⇒ 历史标记会吃掉同行的现役声明 ⇒ 假红）。"""
        doc = '曾有 3 条口径。`config/assets.json` 登记 **9** 项资产。\n'
        result = self.run_audit(doc=doc)
        self.assertEqual(result['doc']['units'], 2)


class TestReading(unittest.TestCase):
    """⚠ **读数本身也要合规**（⚠ 出处 · 退出码 · JSON 形状）。"""

    def test_the_reading_carries_its_provenance(self):
        """⚠⚠⚥ **读数必须带出处**（⚠ measured_from · machine_id · machine_node）。"""
        prov = provenance()
        for key in ('measured_from', 'machine_id', 'machine_node'):
            self.assertTrue(prov.get(key), '⚠ 出处缺 %s' % key)

    def test_main_prints_the_reading_and_exits_zero(self):
        """⚠⚠⚥ **只产读数 ⇒ ⇒ 退出码恒 0**（⚠ 遵守「不再加门禁」）。"""
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = DCA.main(['--root', str(ROOT), '--json'])
        self.assertEqual(code, 0)
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload['schema'], 'work-agent.declared-count/v1')
        self.assertIn(payload['verdict'],
                      (DCA.STATE_INTACT, DCA.STATE_DRIFT, DCA.STATE_BROKEN,
                       DCA.STATE_UNJUDGEABLE))

    def test_main_exits_zero_even_when_the_document_is_missing(self):
        """⚠⚠⚥ **读不到文档也是 0**（⚠ **不可判 ≠ 判红**）。"""
        base = tempfile.mkdtemp(prefix='wa96-empty-')
        self.addCleanup(shutil.rmtree, base, True)
        DCA._CACHE.clear()
        self.addCleanup(DCA._CACHE.clear)
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = DCA.main(['--root', base, '--json'])
        self.assertEqual(code, 0)
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload['verdict'], DCA.STATE_UNJUDGEABLE)
        self.assertEqual(payload['doc']['state'], 'DOC_MISSING')


class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥ **真仓断言** —— ⚠ 只钉【与机器无关】的那部分。"""

    def _reading(self):
        DCA._CACHE.clear()
        self.addCleanup(DCA._CACHE.clear)
        return DCA.audit(str(ROOT))

    def test_the_real_document_loads(self):
        reading = self._reading()
        self.assertEqual(reading['doc']['state'], 'OK')
        self.assertEqual(reading['doc']['path'], 'docs/DOC-LAYERS.md')

    def test_all_four_faces_are_present(self):
        reading = self._reading()
        self.assertEqual([f['face'] for f in reading['faces']],
                         ['anchored', 'unanchored', 'historical',
                          'process_record'])

    def test_the_anchored_face_is_intact(self):
        """⚠⚠⚥ **这才是 #92 的保证**（⚠ 声明数 ＝ 实物数）。"""
        reading = self._reading()
        self.assertEqual(face_of(reading, 'anchored')['state'], DCA.STATE_INTACT)

    def test_every_anchor_key_is_still_claimed(self):
        """⚠⚠⚥⚠▣ **锚点失配会让声明【静默消失】**（⚠ 本波真踩到过）。

        ⚠ **⇒ ⇒ 每个锚点键都必须还认领得到** ⇒ ⇒ 否则这一面就有一个洞。
        """
        reading = self._reading()
        keys = set(row['key'] for row in face_of(reading, 'anchored')['rows'])
        self.assertEqual(keys, set(a['key'] for a in DCA.ANCHORS))

    def test_the_anchor_rows_carry_their_numbers(self):
        """⚠ **每行都要说清【声明几 · 实物几】**（⚠ 不然没法复核）。"""
        reading = self._reading()
        for row in face_of(reading, 'anchored')['rows']:
            self.assertEqual(len(row['declared']), 1)
            self.assertEqual(row['declared'][0], row['physical'])
            self.assertTrue(row['lines'])

    def test_the_unrecognised_shapes_are_still_reported(self):
        """⚠⚠⚥ **面 ② 在真仓上不是空的**（⚠ 空白 ⇒ 可能是判据瞎了）。"""
        reading = self._reading()
        face = face_of(reading, 'unanchored')
        self.assertEqual(face['state'], DCA.STATE_UNJUDGEABLE)
        self.assertTrue(face['rows'])
        for row in face['rows']:
            self.assertIsInstance(row['line'], int)
            self.assertTrue(row['text'].strip())

    def test_the_verdict_follows_the_worst_face(self):
        reading = self._reading()
        self.assertEqual(reading['verdict'],
                         DCA.worst_state([f['state'] for f in reading['faces']]))


class TestScopeAndContext(DeclaredCountFixture):
    """⚠⚠⚥⚠▣ **§5.147 的三个洞**（⚠ 都是【假红】的来源）。

    ⚠ **① 「不在册」不许报成「实物 0」** ⇒ ⇒ 违反家规「读不到 ≠ 0 ≠ 空 ≠ 不在」
    ⚠ **② 锚点必须自带【主语】** ⇒ ⇒ 形状太泛的锚点会认领【别的量的数】
    ⚠ **③ 过程记录区不许参与对账** ⇒ ⇒ §5.x 记的是【当时】的数
    """

    def test_a_registered_family_is_still_claimed(self):
        """⚠⚠⚥ **闸不许过头**（⚠ 注册表里有的族必须照常被对账）。"""
        result = self.run_audit()
        row = row_of(face_of(result, 'anchored'), 'group_count', 'um870')
        self.assertIsNotNone(row)
        self.assertEqual(row['declared'], [3])
        self.assertEqual(row['physical'], 3)

    def test_a_family_that_is_not_registered_is_not_claimed(self):
        """⚠⚠⚥ **不在册的族 ⇒ ⇒ 不许被认领**（⚠ 拿「实物 0」去对账是错的）。"""
        result = self.run_audit()
        face = face_of(result, 'anchored')
        self.assertIsNone(row_of(face, 'group_count', 'backup'))
        for row in face['rows']:
            self.assertNotEqual(row['group'], 'backup')

    def test_an_unregistered_family_is_still_reported(self):
        """⚠⚠⚥ **不许静默消失** ⇒ ⇒ 它必须出现在面 ② 的原文里。"""
        result = self.run_audit()
        rows = face_of(result, 'unanchored')['rows']
        hits = [r for r in rows if 'backup' in r['text']]
        self.assertEqual(len(hits), 1)

    def test_the_physical_count_is_never_zero(self):
        """⚠⚠⚥⚠▣ **「实物 0」不许出现**（⚠ 读不到 ≠ 0 ≠ 空 ≠ 不在）。"""
        result = self.run_audit()
        for row in face_of(result, 'anchored')['rows']:
            self.assertNotEqual(row['physical'], 0,
                                '⚠ 实物 0 是「不在」不是「一个数」')

    def test_a_port_shaped_claim_without_a_subject_is_not_claimed(self):
        """⚠⚠⚥ **「12 → 16 条」那种形状不许被端口锚点认领**。"""
        result = self.run_audit()
        row = row_of(face_of(result, 'anchored'), 'port_total')
        self.assertIsNotNone(row)
        self.assertEqual(row['declared'], [8])

    def test_a_process_record_section_is_not_part_of_the_anchored_face(self):
        """⚠⚠⚥ **过程记录区不许参与对账**（⚠ 当时确实是真的）。"""
        result = self.run_audit(doc=PROCESS_DOC)
        face = face_of(result, 'anchored')
        self.assertIsNone(row_of(face, 'anchor_total'))
        for row in face['rows']:
            self.assertNotEqual(row['key'], 'anchor_total')

    def test_the_process_record_face_reports_its_rows(self):
        """⚠⚠⚥ **过程记录区必须是一面**（⚠ 不许被悄悄丢掉）。"""
        result = self.run_audit(doc=PROCESS_DOC)
        face = face_of(result, 'process_record')
        self.assertEqual(face['state'], DCA.STATE_INTACT)
        self.assertEqual(len(face['rows']), 1)
        self.assertIn('条锚点', face['rows'][0]['text'])
        self.assertIn('当时', face['rows'][0]['text'])

    def test_a_process_record_is_not_historical_by_marker(self):
        """⚠⚠⚥ **两个理由必须分开**（⚠ 位置说的 ≠ 文字说的）。"""
        result = self.run_audit(doc=PROCESS_DOC)
        historical = face_of(result, 'historical')
        self.assertEqual(historical['rows'], [])
        self.assertTrue(face_of(result, 'process_record')['rows'])


class TestRealRepoNoFalseRed(unittest.TestCase):
    """⚠⚠⚥⚠▣ **假红防线**（⚠ 判据指向方案文档 ⇒ ⇒ 不许把【过程记录】读成【腐】）。"""

    def _reading(self, rel):
        DCA._CACHE.clear()
        self.addCleanup(DCA._CACHE.clear)
        return DCA.audit(str(ROOT), rel)

    def test_the_plan_document_has_no_false_red(self):
        """⚠⚠⚥⚠▣ **面 ① 不许判红**（⚠ 方案文档里那些数是【过程记录】）。"""
        reading = self._reading(('docs', '2026-10-22-GLOBAL-ITERATION-PLAN.md'))
        face = face_of(reading, 'anchored')
        bad = [r for r in face['rows']
               if r['state'] in (DCA.STATE_DRIFT, DCA.STATE_BROKEN)]
        self.assertEqual(bad, [], '⚠ 方案文档上判出了假红')

    def test_the_plan_document_never_reports_a_physical_zero(self):
        """⚠⚠⚥ **实物 0 不许出现**（⚠ 在任何一份文档上）。"""
        reading = self._reading(('docs', '2026-10-22-GLOBAL-ITERATION-PLAN.md'))
        for row in face_of(reading, 'anchored')['rows']:
            self.assertNotEqual(row['physical'], 0)

    def test_the_layer_document_still_judges_every_quantity(self):
        """⚠⚠⚥ **修洞不许把在册文档的覆盖弄丢**（⚠ 6 个量一个都不能少）。"""
        reading = self._reading(('docs', 'DOC-LAYERS.md'))
        keys = set(r['key'] for r in face_of(reading, 'anchored')['rows'])
        self.assertEqual(keys, set(a['key'] for a in DCA.ANCHORS))


    def test_the_plan_documents_source_anchored_rows_are_all_true(self):
        """⚠⚠⚥⚠▣ **方案文档的现况声明必须逐条属实**（⚠ §5.148：⚠ 方案文档的「现状」列从此有了机检）。"""
        reading = self._reading(('docs', '2026-10-22-GLOBAL-ITERATION-PLAN.md'))
        face = face_of(reading, 'anchored')
        self.assertTrue(face['rows'])
        for row in face['rows']:
            self.assertEqual(row['state'], DCA.STATE_INTACT,
                             '⚠ 方案文档里的现况声明不属实：%s' % row['key'])
            self.assertEqual(row['declared'][0], row['physical'])

    def test_the_layer_document_reading_is_unchanged(self):
        """⚠⚠⚥ **在册文档的读数一个字不许变**（⚠ 新族不许碰它）。"""
        reading = self._reading(('docs', 'DOC-LAYERS.md'))
        face = face_of(reading, 'anchored')
        got = sorted((r['key'], r['declared'][0]) for r in face['rows'])
        # 2026-11-02: +i9-14900（compute-i9-01 入账）⇒ 14→15 / 26→27 / 11→12 · PROGRESS 有全量回执
        # 2026-11-09: 两台 studio 的端口入账 ⇒ 24→30（studio 3437/7890 ＋ unit-studio 8000/8001/7890/9090）
        # 2026-11-23 冲突收敛：沿用已合并配置，29 assets 中 work_lab=15；ops nodes=7+8；ports=30。
        self.assertEqual(got, sorted([
            ('anchor_total', 17), ('asset_total', 29), ('group_count', 3),
            ('ops_node_total', 15), ('port_total', 30), ('work_lab_total', 15)]))

    def test_the_new_family_does_not_touch_the_layer_document(self):
        """⚠⚠⚥ **新族的形状在在册文档里一处都没有**（⚠ 不然它会把那一册的读数带偏）。"""
        reading = self._reading(('docs', 'DOC-LAYERS.md'))
        keys = set(r['key'] for r in face_of(reading, 'anchored')['rows'])
        self.assertEqual(keys & set(a['key'] for a in DCA.SOURCE_ANCHORS), set())


class TestHouseRules(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 本仓的规矩** —— ⚠ 判据本身也得合规。"""

    def _source(self):
        with io.open(str(SCRIPT), encoding='utf-8') as fh:
            return fh.read()

    def _tree(self):
        return ast.parse(self._source())

    def test_the_probe_count_is_unchanged(self):
        """⚠⚠⚥ **⚠ 本波【不新增探针】⇒ ⇒ 探针数仍是 13**。"""
        probes = sorted(p.name for p in (ROOT / 'scripts').glob('*_probe.py'))
        self.assertEqual(len(probes), 13)

    def test_the_audit_script_is_not_a_probe(self):
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_the_script_does_not_use_the_subprocess_run_family(self):
        """⚠⚠⚥⚠▣ **⚠ §5.115**：⚠ 不许用那三个形状（⚠ 连夹具里也不许）。"""
        bad = []
        for node in ast.walk(self._tree()):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
            if name in ('run', 'check_output', 'check_call', 'Popen'):
                bad.append(name)
        self.assertEqual(bad, [])

    def test_this_test_file_does_not_use_the_subprocess_run_family(self):
        """⚠⚠⚥ **⚠ 合同测试自己也一样**（⚠ §5.115 扫的是 `scripts/` ＋ `tests/`）。"""
        with io.open(str(ROOT / 'tests' / 'test_declared_count_audit.py'),
                     encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        bad = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
            if name in ('run', 'check_output', 'check_call', 'Popen'):
                bad.append(name)
        self.assertEqual(bad, [])

    def test_no_fail_on_flags_are_added(self):
        """⚠⚠⚥ **⚠ 门禁面不变 41**（⚠ 遵守「不再加门禁」）。"""
        bad = []
        for node in ast.walk(self._tree()):
            if not isinstance(node, ast.Call):
                continue
            if getattr(node.func, 'attr', None) != 'add_argument':
                continue
            for arg in node.args:
                if (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                        and arg.value.startswith('--fail-on')):
                    bad.append(arg.value)
        self.assertEqual(bad, [])

    def test_the_script_has_no_python_source_path_literal(self):
        """⚠⚠⚥ **⚠ 脚本源码里不许出现任何 Python 源文件路径字面量**。"""
        bad = []
        for node in ast.walk(self._tree()):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if node.value.endswith('.py') and '/' in node.value:
                    bad.append(node.value)
        self.assertEqual(bad, [])

    def test_the_script_is_read_only(self):
        """⚠⚠⚥ **⚠ 只读** —— ⚠ 不许有写模式、不许删文件、不许建目录。"""
        bad = []
        for node in ast.walk(self._tree()):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
            if name in ('remove', 'unlink', 'rmtree', 'makedirs', 'mkdir'):
                bad.append(name)
            if getattr(node.func, 'id', None) == 'open':
                mode = None
                if len(node.args) > 1 and isinstance(node.args[1], ast.Constant):
                    mode = node.args[1].value
                for kw in node.keywords:
                    if kw.arg == 'mode' and isinstance(kw.value, ast.Constant):
                        mode = kw.value.value
                if isinstance(mode, str) and any(c in mode for c in 'wxa+'):
                    bad.append('open(%s)' % mode)
        self.assertEqual(bad, [])

    def test_the_script_runs_on_python39(self):
        """⚠⚠⚥ **⚠ MBP 的 `python3` 是 3.9**（⚠ 仓内代码必须兼容）。"""
        ast.parse(self._source(), feature_version=(3, 9))

    def test_the_script_reuses_the_shared_implementations(self):
        """⚠⚠⚥ **⚠ 唯一实现不许复制** —— ⚠ 中文数字与出处都引上游。"""
        source = self._source()
        self.assertIn('import plan_coverage_probe', source)
        self.assertIn('from _provenance import', source)

    def test_the_wave_is_registered_in_the_plan(self):
        """⚠⚠⚥⚠▣ **⚠ 这一波必须被【登记】**（⚠ 判据不在文档里 ＝ 没这回事）。"""
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(str(plan), encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('5.147', text)
        self.assertIn('declared_count_audit.py', text)

    def test_the_rules_are_registered_in_the_plan(self):
        """⚠ **三条推广规则**（⚠ 号不许撞车 ⇒ ⇒ 381 / 382 / 383）。"""
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(str(plan), encoding='utf-8') as fh:
            text = fh.read()
        for number in ('第三百八十一', '第三百八十二', '第三百八十三'):
            self.assertIn(number, text)

    def test_the_audit_is_registered_in_agents(self):
        agents = ROOT / 'AGENTS.md'
        with io.open(str(agents), encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('scripts/declared_count_audit.py', text)
        self.assertIn('tests/test_declared_count_audit.py', text)

    def test_the_user_actions_entry_exists(self):
        actions = ROOT / 'tasks' / 'USER-ACTIONS.md'
        with io.open(str(actions), encoding='utf-8') as fh:
            text = fh.read()
        self.assertRegex(text, r'(?m)^- \[.\] \*\*92\. ')

    def test_the_action_page_is_consistent(self):
        """⚠⚠⚥ **§9 声明行**：⚠ 漏项 0 · ⚠ 幽灵 0 · ⚠ 已完成的不许还挂在页上。

        ⚠ **引探针那份实现**（⚠ 不复制声明行的取法 ⇒ ⇒ 只有一个真相）。
        """
        import plan_coverage_probe
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        actions = ROOT / 'tasks' / 'USER-ACTIONS.md'
        with io.open(str(plan), encoding='utf-8') as fh:
            plan_text = fh.read()
        with io.open(str(actions), encoding='utf-8') as fh:
            ua_text = fh.read()
        page = plan_coverage_probe.audit_action_page(
            plan_text, ua_text, plan.name, 10)
        self.assertEqual(page['missing'], [], '⚠ §9 漏了待办条目')
        self.assertEqual(page['ghost'], [], '⚠ §9 引用了不存在的条目')
        self.assertEqual(page['done_listed'], [], '⚠ §9 还挂着已完成的条目')

    def test_the_ci_workflow_runs_this_contract_test(self):
        workflow = ROOT / '.github' / 'workflows' / 'project-check.yml'
        with io.open(str(workflow), encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('test_declared_count_audit.py', text)

    def test_the_mutation_layer_is_registered(self):
        harness = ROOT / 'scripts' / 'mutation_harness.py'
        with io.open(str(harness), encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('S5145_MUTS', text)
        self.assertIn("'s5145'", text)



class TestSourceAnchorFamily(DeclaredCountFixture):
    """⚠⚠⚥⚠▣ **§5.148：【实物主语】锚点族**（⚠ 主语就是那件实物自己 ⇒ ⇒ 不会越权认领）。"""

    def _reading(self, **kwargs):
        kw = {'doc': SOURCE_DOC, 'assets': registry_doc(SOURCE_ASSETS),
              'ports': {'ports': [{'name': 'p%d' % i} for i in range(4)]},
              'ops': {'nodes': [{'hostname': 'n%d' % i} for i in range(3)],
                      'bots_fleet': [{'hostname': 'b%d' % i} for i in range(7)]}}
        kw.update(kwargs)
        return self.run_audit(**kw)

    def test_every_source_anchor_key_is_still_claimed(self):
        """⚠⚠⚥ **锚点失配会让声明【静默消失】**（⚠ §5.147 那条教训，⚠ 新族同样适用）。"""
        reading = self._reading()
        keys = set(r['key'] for r in face_of(reading, 'anchored')['rows'])
        self.assertEqual(keys, set(a['key'] for a in DCA.SOURCE_ANCHORS))

    def test_the_node_count_is_claimed_from_the_field_name(self):
        """⚠⚠⚥ **§5.149：以【字段名】为主语的形状也要能被认领**（⚠ `AGENTS.md` 那处真腐就是这么抓到的）。"""
        reading = self._reading()
        row = row_of(face_of(reading, 'anchored'), 'nodes_inline')
        self.assertIsNotNone(row, '⚠ 「`nodes` N 项」这个形状没有被认领')
        self.assertEqual(row['declared'], [3])
        self.assertEqual(row['physical'], 3)
        self.assertEqual(row['state'], DCA.STATE_INTACT)

    def test_each_row_carries_its_declared_and_physical_numbers(self):
        """⚠ **每行都要说清【声明几 · 实物几】**（⚠ 不然没法复核）。"""
        reading = self._reading()
        rows = face_of(reading, 'anchored')['rows']
        self.assertTrue(rows)
        for row in rows:
            self.assertEqual(len(row['declared']), 1)
            self.assertEqual(row['declared'][0], row['physical'])
            self.assertTrue(row['lines'])

    def test_the_subject_bearing_shapes_do_not_claim_other_quantities(self):
        """⚠⚠⚥ **形状太泛 ⇒ ⇒ 越权认领**（⚠ §5.147 的教训）。"""
        reading = self._reading()
        face = face_of(reading, 'anchored')
        keys = set(r['key'] for r in face['rows'])
        self.assertNotIn('port_total', keys)
        declared = [d for r in face['rows'] for d in r['declared']]
        self.assertNotIn(8, declared, '⚠ 「3 → 8 条」那种形状被认领了')

    def test_the_physical_counts_come_from_the_files(self):
        """⚠ **实物值必须从文件推**（⚠ 任何数字都不许写死）。"""
        reading = self._reading()
        face = face_of(reading, 'anchored')
        self.assertEqual(row_of(face, 'assets_file_paren')['physical'], 5)
        self.assertEqual(row_of(face, 'assets_file_inline')['physical'], 5)
        self.assertEqual(row_of(face, 'ports_file_paren')['physical'], 4)
        self.assertEqual(row_of(face, 'assets_specs_empty')['physical'], 2)
        self.assertEqual(row_of(face, 'assets_observed_null')['physical'], 1)
        self.assertEqual(row_of(face, 'bots_fleet_len')['physical'], 7)

    def test_a_missing_registry_is_not_treated_as_zero(self):
        """⚠⚠⚥ **「读不到 ≠ 0」**（⚠ 新族的实物读不到 ⇒ ⇒ 不可判，⚠ 不是 0）。"""
        reading = self._reading(omit=(('config', 'assets.json'),))
        row = row_of(face_of(reading, 'anchored'), 'assets_file_paren')
        self.assertIsNotNone(row)
        self.assertEqual(row['state'], DCA.STATE_UNJUDGEABLE)
        self.assertIsNone(row['physical'])


# ⚠⚠⚥⚠▣ **§5.149：判据的【射程】必须显式登记**（⚠ 不在册的一册 ⇒ ⇒ 拒判）

#: ⚠ **一册【在射程外】的假文档**（⚠ 里面【确有】一条腐声明 ⇒ ⇒ 用来证明「拒判」不是「判完说没事」）
NON_SURFACE_DOC = (
    '# 过程日志\n\n'
    '`config/assets.json` 登记 **3** 项资产。\n'
)

#: ⚠ **一册【未登记】的假文档**（⚠ 同样的形状 ⇒ ⇒ 区别只在「有没有登记」）
UNREGISTERED_DOC = (
    '# 没登记的册\n\n'
    '`config/assets.json` 登记 **4** 项资产。\n'
)

#: ⚠ **一个没有主语的条数声明**（⚠ §5.149：它说的是【检查项数】，⚠ 不是资产条数）
NO_SUBJECT_DOC = (
    '# 检查项\n\n'
    '来源检查和 **23** 项资产静态检查已接 CI。\n'
)


class TestScopeRegistry(DeclaredCountFixture):
    """⚠⚠⚥⚠▣ **§5.149：判据的射程必须显式登记**（⚠ 不在册的一册 ⇒ ⇒ 拒判）。"""

    def test_the_default_document_is_a_declared_surface(self):
        """⚠ **判据不许默认就拒判自己**（⚠ 默认文档必须在射程内）。"""
        self.assertEqual(DCA.scope_of(DCA.DEFAULT_DOC_REL)[0], 'IN')

    def test_a_declared_surface_is_judged(self):
        """⚠ **在册声明面 ⇒ ⇒ 正常对账**。"""
        reading = self.run_audit()
        self.assertEqual(reading['doc']['scope'], 'IN')
        self.assertEqual(reading['doc']['state'], 'OK')
        self.assertTrue(face_of(reading, 'anchored')['rows'])

    def test_the_two_lists_never_overlap(self):
        """⚠ **同一册不许同时在两张清单里**（⚠ 否则「在不在射程内」是随机的）。"""
        ins = set(tuple(r) for r, _ in DCA.DECLARED_SURFACES)
        outs = set(tuple(r) for r, _ in DCA.NON_SURFACES)
        self.assertEqual(ins & outs, set())

    def test_every_non_surface_states_its_reason(self):
        """⚠ **「为什么不在射程内」不许是空的**（⚠ 理由必须写在案）。"""
        for rel, why in DCA.NON_SURFACES:
            self.assertTrue(why.strip(), '⚠ 射程外的一册没有写理由：%s' % (rel,))

    def test_an_unregistered_document_is_refused(self):
        """⚠⚠⚥ **未登记的一册 ⇒ ⇒ 拒判**（⚠ 不是「判完说没事」）。"""
        repo = self.build(extra_docs={('docs', 'UNKNOWN.md'): UNREGISTERED_DOC})
        reading = DCA.audit(repo, ('docs', 'UNKNOWN.md'))
        self.assertEqual(reading['doc']['state'], 'OUT_OF_SCOPE')
        self.assertEqual(reading['doc']['scope'], 'UNKNOWN')
        self.assertEqual(reading['faces'], [])
        self.assertEqual(reading['verdict'], DCA.STATE_UNJUDGEABLE)

    def test_a_non_surface_is_refused_with_its_reason(self):
        """⚠ **在册的射程外 ⇒ ⇒ 拒判 ＋ 理由带出来**。"""
        repo = self.build(extra_docs={('tasks', 'PROGRESS.md'): NON_SURFACE_DOC})
        reading = DCA.audit(repo, ('tasks', 'PROGRESS.md'))
        self.assertEqual(reading['doc']['state'], 'OUT_OF_SCOPE')
        self.assertEqual(reading['doc']['scope'], 'OUT')
        self.assertTrue(reading['doc']['scope_why'].strip())

    def test_a_refused_document_is_never_judged(self):
        """⚠⚠⚥⚠▣ **拒判 ⇒ ⇒ 一行判定都不许出**（⚠ 里面有腐声明也不报）。"""
        repo = self.build(extra_docs={('tasks', 'PROGRESS.md'): NON_SURFACE_DOC})
        reading = DCA.audit(repo, ('tasks', 'PROGRESS.md'))
        self.assertEqual(reading['faces'], [])
        self.assertEqual(reading['summary']['anchored_rows'], 0)
        self.assertEqual(reading['summary']['drift'], 0)
        self.assertEqual(reading['summary']['broken'], 0)


class TestAnchorSubject(DeclaredCountFixture):
    """⚠⚠⚥⚠▣ **§5.149：锚点必须自带【主语】**（⚠ 「N 项资产」太泛 ⇒ ⇒ 会越权认领）。"""

    def _reading(self, doc):
        DCA._CACHE.clear()
        self.addCleanup(DCA._CACHE.clear)
        repo = self.build(doc=doc)
        return DCA.audit(repo)

    def test_a_count_claim_without_the_registry_is_not_claimed(self):
        """⚠⚠⚥ **「23 项资产静态检查」不是说资产条数**（⚠ 不许被认领）。"""
        reading = self._reading(NO_SUBJECT_DOC)
        face = face_of(reading, 'anchored')
        keys = set(r['key'] for r in face['rows'])
        self.assertNotIn('asset_total', keys)

    def test_a_count_claim_with_the_registry_is_claimed(self):
        """⚠ **有主语的照旧认领**（⚠ 主语闸不许把真声明也吃掉）。"""
        reading = self._reading(SAMPLE_DOC)
        row = row_of(face_of(reading, 'anchored'), 'asset_total')
        self.assertIsNotNone(row)
        self.assertEqual(row['state'], DCA.STATE_INTACT)

    def test_the_subject_gate_does_not_swallow_the_live_claim(self):
        """⚠⚠⚥⚠▣ **两种形状并存 ⇒ ⇒ 只认领有主语的那个**（⚠ 否则会误判【自相矛盾】）。"""
        doc = ('# 检查项与现状\n\n'
               '来源检查和 **23** 项资产静态检查已接 CI。\n\n'
               '`config/assets.json` 登记 **9** 项资产。\n')
        reading = self._reading(doc)
        row = row_of(face_of(reading, 'anchored'), 'asset_total')
        self.assertIsNotNone(row)
        self.assertEqual(row['declared'], [9])
        self.assertEqual(row['state'], DCA.STATE_INTACT)


class TestSurvey(DeclaredCountFixture):
    """⚠⚠⚥⚠▣ **§5.149：射程体检**（⚠ 只报不判 ⇒ ⇒ 漏登记的一册看得见）。"""

    def _survey(self):
        repo = self.build(extra_docs={
            ('tasks', 'PROGRESS.md'): NON_SURFACE_DOC,
            ('docs', 'UNKNOWN.md'): UNREGISTERED_DOC,
            ('docs', 'EMPTY.md'): '# 没有条数声明的一册\n',
        })
        return repo, DCA.survey(repo)

    def test_survey_reports_every_document_with_claims(self):
        """⚠ **有认领的册都要报出来**（⚠ 射程内外的都要）。"""
        repo, rows = self._survey()
        docs = set(r['doc'] for r in rows)
        self.assertIn('docs/DOC-LAYERS.md', docs)
        self.assertIn('tasks/PROGRESS.md', docs)
        self.assertIn('docs/UNKNOWN.md', docs)

    def test_survey_ignores_documents_without_claims(self):
        """⚠ **没有认领的册不进射程体检**（⚠ 没有要声明的东西）。"""
        repo, rows = self._survey()
        docs = set(r['doc'] for r in rows)
        self.assertNotIn('docs/EMPTY.md', docs)

    def test_survey_does_not_judge_out_of_scope_documents(self):
        """⚠⚠⚥⚠▣ **射程外的册不许被报判定**（⚠ 那些数当时是真的 ⇒ ⇒ 报出来就是造假红）。"""
        repo, rows = self._survey()
        by_doc = dict((r['doc'], r) for r in rows)
        for name in ('tasks/PROGRESS.md', 'docs/UNKNOWN.md'):
            self.assertIsNone(by_doc[name]['rows'])
            self.assertIsNone(by_doc[name]['states'])

    def test_survey_reports_the_scope_of_every_document(self):
        """⚠ **每一册都要报出【在不在射程内】**（⚠ 这是「漏登记」的抓手）。"""
        repo, rows = self._survey()
        by_doc = dict((r['doc'], r) for r in rows)
        self.assertEqual(by_doc['docs/DOC-LAYERS.md']['scope'], 'IN')
        self.assertEqual(by_doc['tasks/PROGRESS.md']['scope'], 'OUT')
        self.assertEqual(by_doc['docs/UNKNOWN.md']['scope'], 'UNKNOWN')


class TestRealRepoScope(unittest.TestCase):
    """⚠⚠⚥⚠▣ **真仓：每一册声明面都要被走到**（⚠ §5.149：⇒ ⇒ 这就是 CI 上的真闸）。"""

    def _reading(self, rel):
        DCA._CACHE.clear()
        self.addCleanup(DCA._CACHE.clear)
        return DCA.audit(str(ROOT), rel)

    def test_every_declared_surface_is_judged_and_green(self):
        """⚠⚠⚥ **三个在册声明面都要走到 ＋ 面 ① 全绿**（⚠ 漂 / 破一个都不许）。"""
        for rel, _why in DCA.DECLARED_SURFACES:
            reading = self._reading(rel)
            self.assertEqual(reading['doc']['scope'], 'IN')
            self.assertEqual(reading['doc']['state'], 'OK')
            for row in face_of(reading, 'anchored')['rows']:
                self.assertNotIn(row['state'], (DCA.STATE_DRIFT, DCA.STATE_BROKEN),
                                 '⚠ 声明面 %s 上有假红：%s'
                                 % ('/'.join(rel), row['detail']))
                self.assertNotEqual(row['physical'], 0)

    def test_every_non_surface_is_refused(self):
        """⚠ **射程外的册必须拒判**（⚠ 不许拿今天的实物去比【当时】的数）。"""
        for rel, why in DCA.NON_SURFACES:
            reading = self._reading(rel)
            self.assertEqual(reading['doc']['state'], 'OUT_OF_SCOPE')
            self.assertEqual(reading['doc']['scope'], 'OUT')
            self.assertTrue(reading['doc']['scope_why'].strip())
            self.assertEqual(reading['faces'], [])

    def test_the_agent_ledger_bot_pool_row_is_judged(self):
        """⚠⚠⚥⚠▣ **§5.149 实测抓到的那处真腐**（⚠ bot 池写着 **4** · 实物 **7**）⇒ ⇒ 现在必须被判。"""
        reading = self._reading(('AGENTS.md',))
        row = row_of(face_of(reading, 'anchored'), 'bots_fleet_len')
        self.assertIsNotNone(row,
                             '⚠ AGENTS.md 的 bot 池条数没有被认领 ⇒ ⇒ 那处真腐又会静默')
        self.assertEqual(row['state'], DCA.STATE_INTACT)
        self.assertEqual(row['declared'], [row['physical']])

    def test_no_document_with_claims_is_left_unregistered(self):
        """⚠⚠⚥⚠▣ **有认领的册必须被登记**（⚠ 漏登记 ⇒ ⇒ 那一册的声明没人对账）。"""
        rows = DCA.survey(str(ROOT))
        registered = set(DCA.rel_str(rel) for rel, _ in DCA.DECLARED_SURFACES)
        registered |= set(DCA.rel_str(rel) for rel, _ in DCA.NON_SURFACES)
        missing = [r['doc'] for r in rows if r['doc'] not in registered]
        self.assertEqual(missing, [], '⚠ 有认领的册没有登记射程：%s' % missing)


if __name__ == '__main__':
    unittest.main()
