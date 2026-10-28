"""**「方案自限条款」体检** 的合同测试（§5.138 · **hermetic**）

⚠⚠⚥ **hermetic** —— ⚠ **夹具自带假方案文档 ＋ 假实物索引 ＋ 假源码快照**
⇒ ⇒ ⚠ **不读真仓** ⇒ ⇒ ⚠ **两台机跑出来的数必须一样**。

⚠⚠⚥ **真仓只钉关系，不钉绝对数** —— ⚠ **每加一条禁令就红是不许的**
⇒ ⇒ ⚠ **绝对数只在夹具里钉**。
"""
from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'self_limit_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('self_limit_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()

# ─────────────────────────────────────────── 夹具（⚠ 必须像真的）

#: ⚠⚠⚥ **假 §8 禁令表** —— ⚠ 形状必须【真的像】那个要抓的形状
#: ⚠ **三行必须有代表性**：⚠ 一行含多个否定项 · 一行含跨仓项 · 一行是授权类
DEFAULT_PROHIBITIONS = (
    ('不新建 dispatcher / 生产任务库 / 模型网关', '理由甲'),
    ('不新建统一记忆网关', '理由乙'),
    ('不合并 assets.json 与 ops_config.json', '理由丙'),
    ('不把 ports.json 并入 omostation port-registry.yaml', '理由丁'),
    ('不新增决策文档 / ADR / bet（>5） / 台账 / 治理表格', '蓝图 §10 防复发条款'),
    ('不全量加工 22 万 docx', '理由戊'),
    ('不动 PVE 防火墙 / MBP NAT / WISP 切换', '理由己'),
    ('不重跑 local-ops/install.sh（会改 ~/.local/bin 入口）', '理由庚'),
)


def build_plan(prohibitions=None, bet_ids=('B1', 'B2', 'B3', 'B4', 'B5'),
               cap=5):
    """⚠ 假方案文档 —— ⚠ **§6 有上限 ＋ bet 行**，⚠ **§7 有负向指标块**，⚠ **§8 有禁令表**。"""
    prohibitions = DEFAULT_PROHIBITIONS if prohibitions is None else prohibitions
    head = ('## 6. 只开 %d 个 bet（蓝图的防复发条款）\n\n' % cap if cap
            else '## 6. bet（没有声明上限）\n\n')
    bet_rows = ''.join('| **%s** | 草案 | A1 | 主人 | 门槛 |\n' % b
                       for b in bet_ids)
    rows = ''.join('| %s | %s |\n' % (n, r) for n, r in prohibitions)
    return (
        head
        + '| # | bet 草案 | 对应验收问题 | owner | 门槛 |\n|---|---|---|---|---|\n'
        + bet_rows
        + '\n## 7. 度量\n\n'
        + '> **负向指标（同样要看）**：新写的文档数、新增的 ADR 数、'
          '新增的台账数、新增的 bet 数、治理表格数 —— 目标为零。\n\n'
        + '## 8. 不做什么（明确的负向清单）\n\n'
        + '| 不做 | 理由 |\n|---|---|\n'
        + rows
        + '\n## 9. 需要你现在就做的四件事\n')


def build_objects():
    """⚠ 假实物索引 —— ⚠ 每个键都有一份默认读数（⚠ 空命中）。"""
    out = {}
    for entry in AUDIT.VOCABULARY:
        out[entry['key']] = {'hits': [], 'probe_hits': [],
                             'script_hits': [], 'test_hits': []}
    return out


def fixture_objects():
    """⚠ 默认夹具的实物索引 —— ⚠ **几个键故意有命中**（⚠ 好让三种状态都出现）。"""
    objs = build_objects()
    objs['生产任务库']['hits'] = ['.omo/task-pool.json']
    objs['模型网关']['probe_hits'] = ['scripts/model_gateway_probe.py']
    objs['决策文档']['hits'] = ['docs/DECISIONS.md']
    objs['文档']['hits'] = ['docs/a.md', 'docs/b.md']
    objs['台账']['hits'] = ['docs/LEDGER.md']
    objs['台账']['script_hits'] = ['scripts/ledger_writer.py']
    objs['台账']['test_hits'] = ['tests/test_ledger.py']
    objs['治理表格']['hits'] = ['.omo/GOVERNANCE_PLAN.md']
    objs['assets.json']['hits'] = ['config/assets.json']
    objs['ops_config.json']['hits'] = ['scripts/ops_engine/config/ops_config.json']
    objs['ports.json']['hits'] = ['config/ports.json']
    return objs


def fixture_file_texts():
    """⚠ 那两份必须分立的实物的**内容** —— ⚠ 顶层键**不相交**（⚠ 形状像真的）。"""
    return {
        'config/assets.json': json.dumps({'assets': [], 'coverage': {}}),
        'scripts/ops_engine/config/ops_config.json': json.dumps(
            {'nodes': [], 'thermal': {}}),
    }


def fixture_sources(extra_scripts=None, extra_tests=None):
    """⚠ 假源码快照 —— ⚠ 默认那两个**只提到、不比较**（⚠ 「提到」≠「会判红」）。"""
    src = {
        'scripts/fake_reader.py': (
            'import os\n\n\n'
            'def read_assets(path):\n'
            '    """⚠ 只提到 assets.json，⚠ 不跟任何数比。"""\n'
            '    return os.path.exists(path)\n'),
        'scripts/fake_compare.py': (
            'def same(bets, other):\n'
            '    # ⚠ 提到了 bets，⚠ 但**没有跟任何数比**（⚠ 不是闸）\n'
            '    return bets == other\n'),
        'tests/test_fake_reader.py': (
            'import unittest\n\n\n'
            'class T(unittest.TestCase):\n'
            '    def test_nothing(self):\n'
            '        self.assertTrue(True)\n'),
    }
    if extra_scripts:
        src.update(extra_scripts)
    if extra_tests:
        src.update(extra_tests)
    return src


def fixture_audit(**kwargs):
    """⚠ 跑一次体检 —— ⚠ **全部输入都是夹具**（⚠ 不读真仓）。"""
    kwargs.setdefault('text', build_plan())
    kwargs.setdefault('objects', fixture_objects())
    kwargs.setdefault('sources', fixture_sources())
    kwargs.setdefault('file_texts', fixture_file_texts())
    return AUDIT.audit(**kwargs)


def row_by_name(out, needle):
    for row in out['prohibitions']:
        if needle in row['name']:
            return row
    raise AssertionError('找不到这一行：%s' % needle)


def conjunct_by_text(row, needle):
    for c in row['conjuncts']:
        if needle in c['text']:
            return c
    raise AssertionError('找不到这个否定项：%s' % needle)


class SelfLimitAuditContract(unittest.TestCase):
    """⚠ 体检本身的合同 —— ⚠ **三态 · 三桶 · 三条口径纪律**。"""

    # —— ① 读不到 ——

    def test_unreadable_plan_is_not_a_clean_bill(self):
        """⚠⚠⚥ **读不到 ≠ 干净** —— ⚠ 文本读不到 ⇒ 不可判 ⇒ **不判红**。"""
        out = AUDIT.audit(text='')
        self.assertFalse(out['readable'])
        self.assertEqual(out['verdict'], 'UNREADABLE')
        self.assertIn('不可判', out['detail'])

    def test_empty_plan_yields_no_prohibitions(self):
        """⚠ 空方案 ⇒ 零条禁令（⚠ 但**那不是「没有禁令」**，⚠ 是「没读到」）。"""
        out = AUDIT.audit(text='')
        self.assertEqual(out['prohibitions'], [])
        self.assertEqual(out['scale']['prohibitions_total'], 0)

    # —— ② 三态 ——

    def test_every_prohibition_has_one_of_three_states(self):
        """⚠ **只有三态**（⚠ 不许有第四态 ⇒ ⚠ 「不可判」不许折成「没破」）。"""
        out = fixture_audit()
        for row in out['prohibitions']:
            self.assertIn(row['state'], ('INTACT', 'VIOLATED', 'UNJUDGEABLE'))

    def test_prohibition_count_matches_the_fixture_table(self):
        """⚠ §8 的行数 = 禁令条数（⚠ 夹具里数得出来 ⇒ ⇒ **不钉真仓的数**）。"""
        out = fixture_audit()
        self.assertEqual(out['scale']['prohibitions_total'],
                         len(DEFAULT_PROHIBITIONS))

    def test_unreadable_prohibition_is_unjudgeable_not_intact(self):
        """⚠ **不可判 ≠ 零** —— ⚠ 没口径的否定项必须落 `UNJUDGEABLE`。"""
        out = fixture_audit()
        row = row_by_name(out, '统一记忆网关')
        self.assertEqual(row['state'], 'INTACT')
        bad = fixture_audit(
            text=build_plan(prohibitions=(('不新建 dispatcher / 不动某某目录',
                                            '理由'),)),
            objects=fixture_objects())
        row = row_by_name(bad, '不新建 dispatcher')
        self.assertEqual(row['state'], 'UNJUDGEABLE')
        self.assertEqual(conjunct_by_text(row, '不动某某目录')['klass'],
                         'no_caliber')

    def test_a_row_with_one_judgeable_conjunct_is_still_unjudgeable(self):
        """⚠⚠⚥ **一个否定项能判，⚠ 不许把整行判成「没破」**。"""
        out = fixture_audit()
        row = row_by_name(out, '台账')
        self.assertEqual(row['state'], 'UNJUDGEABLE')
        self.assertEqual(conjunct_by_text(row, 'ADR')['state'], 'INTACT')

    # —— ③ 三桶 ——

    def test_bucket_a_when_the_prohibition_names_a_repo_artifact(self):
        """⚠ 桶 A ＝ 真相在仓里（⚠ 禁令点名了仓内实物）。"""
        out = fixture_audit()
        row = row_by_name(out, 'assets.json')
        self.assertEqual(row['bucket'], 'A')

    def test_bucket_b_for_machine_level_state(self):
        """⚠ 桶 B ＝ 真相在本机但不在仓里（⚠ ⇒ ⇒ 本审计读不到）。"""
        out = fixture_audit()
        row = row_by_name(out, '22 万 docx')
        self.assertEqual(row['bucket'], 'B')
        self.assertEqual(row['reason_class'], 'machine_state')
        self.assertEqual(row['state'], 'UNJUDGEABLE')

    def test_bucket_c_for_authorisation_or_physical(self):
        """⚠ 桶 C ＝ 授权 / 物理类（⚠ ⇒ ⇒ 要人拍板 ⇒ 本审计永远判不了）。"""
        out = fixture_audit()
        row = row_by_name(out, 'PVE 防火墙')
        self.assertEqual(row['bucket'], 'C')
        self.assertEqual(row['reason_class'], 'human_gate')
        self.assertEqual(row['state'], 'UNJUDGEABLE')

    def test_a_prohibition_naming_a_repo_name_stays_human_gated(self):
        """⚠ **授权 / 物理类优先** ⇒ ⇒ 点名了 `local-ops` 也仍然是**人拍板**。"""
        out = fixture_audit()
        row = row_by_name(out, 'local-ops/install.sh')
        self.assertEqual(row['bucket'], 'C')
        self.assertEqual(row['reason_class'], 'human_gate')

    # —— ④ 上界论证 ——

    def test_absent_with_zero_hits_is_intact_by_upper_bound(self):
        """⚠ **命中 0 ⇒ 「不新建 X」不可能被破**（⚠ 上界论证）。"""
        out = fixture_audit()
        row = row_by_name(out, '统一记忆网关')
        self.assertEqual(row['state'], 'INTACT')
        self.assertIn('上界', conjunct_by_text(row, '统一记忆网关')['reason'])

    def test_absent_with_hits_is_unjudgeable_not_violated(self):
        """⚠⚠⚥ **存在 ≠ 新增** —— ⚠ 命中 > 0 ⇒ **不可判**，⚠ **不是「破了」**。"""
        out = fixture_audit()
        row = row_by_name(out, '生产任务库')
        c = conjunct_by_text(row, '生产任务库')
        self.assertEqual(c['state'], 'UNJUDGEABLE')
        self.assertNotEqual(c['state'], 'VIOLATED')
        self.assertEqual(c['klass'], 'missing_baseline')

    def test_baseline_with_zero_hits_is_intact(self):
        """⚠ 「新增」缺基线 ⇒ ⇒ **命中 0 时靠上界论证**才成立。"""
        objs = build_objects()
        state, reason, _evidence = AUDIT.check_baseline('决策文档', objs)
        self.assertEqual(state, 'INTACT')
        self.assertIn('上界', reason)

    def test_baseline_key_without_hits_is_intact_in_the_row(self):
        """⚠ 同上，⚠ 但从**行**上再钉一遍（⚠ 词表里那个键）。"""
        out = fixture_audit()
        row = row_by_name(out, 'ADR')
        self.assertEqual(conjunct_by_text(row, 'ADR')['state'], 'INTACT')

    def test_baseline_with_hits_is_unjudgeable(self):
        """⚠ 「新增」缺基线 ⇒ ⇒ 命中数**不是**新增数 ⇒ ⇒ 不可判。"""
        out = fixture_audit()
        row = row_by_name(out, '台账')
        c = conjunct_by_text(row, '台账')
        self.assertEqual(c['state'], 'UNJUDGEABLE')
        self.assertIn('缺基线', c['reason'])

    def test_cross_repo_is_unjudgeable_not_intact(self):
        """⚠⚠⚥ **读不到 ≠ 没破** —— ⚠ 跨仓的目标 ⇒ ⇒ 不可判（⚠ 不是 `INTACT`）。"""
        out = fixture_audit()
        row = row_by_name(out, 'port-registry.yaml')
        self.assertEqual(row['state'], 'UNJUDGEABLE')
        self.assertEqual(row['reason_class'], 'cross_repo')

    # —— ⑤ 「不合并」的结构判据 ——

    def test_pair_with_shared_top_keys_is_violated(self):
        """⚠ 合并成一份 ⇒ **顶层键必然碰撞** ⇒ ⇒ 判破。"""
        texts = fixture_file_texts()
        texts['config/assets.json'] = json.dumps({'assets': [], 'nodes': []})
        out = fixture_audit(file_texts=texts)
        row = row_by_name(out, 'assets.json')
        self.assertEqual(row['state'], 'VIOLATED')

    def test_pair_with_record_smell_is_violated(self):
        """⚠ 合并成一份 ⇒ **记录必然串味** ⇒ ⇒ 判破。"""
        texts = fixture_file_texts()
        texts['config/assets.json'] = json.dumps(
            {'assets': [{'asset_id': 'x', 'thermal': {}}]})
        out = fixture_audit(file_texts=texts)
        row = row_by_name(out, 'assets.json')
        self.assertEqual(row['state'], 'VIOLATED')

    def test_pair_with_disjoint_structure_is_intact(self):
        """⚠ 两份实物各保结构 ⇒ ⇒ 在这条【形状判据】下没破（⚠ 盲区要写出来）。"""
        out = fixture_audit()
        row = row_by_name(out, 'assets.json')
        self.assertEqual(row['state'], 'INTACT')
        self.assertIn('抓不住', conjunct_by_text(row, 'assets.json')['reason'])

    def test_pair_when_one_file_is_missing_is_unjudgeable(self):
        """⚠ 有一份读不到 ⇒ ⇒ 形状判据用不上 ⇒ ⇒ 不可判（⚠ 读不到 ≠ 没有）。"""
        objs = fixture_objects()
        objs['ops_config.json']['hits'] = []
        out = fixture_audit(objects=objs)
        row = row_by_name(out, 'assets.json')
        self.assertEqual(row['state'], 'UNJUDGEABLE')

    def test_pair_when_a_file_is_not_json_is_unjudgeable(self):
        """⚠ 读不成 JSON ⇒ ⇒ 这条形状判据用不上 ⇒ ⇒ 不可判。"""
        texts = fixture_file_texts()
        texts['config/assets.json'] = 'not json at all'
        out = fixture_audit(file_texts=texts)
        row = row_by_name(out, 'assets.json')
        self.assertEqual(row['state'], 'UNJUDGEABLE')

    def test_pair_is_not_decided_by_mentioning_the_other_name(self):
        """⚠⚠⚥ **「提到」≠「合并」** —— ⚠ `authority_path` 那种指针**不算合并**。"""
        texts = fixture_file_texts()
        texts['config/assets.json'] = json.dumps(
            {'assets': [{'authority_path': 'scripts/ops_engine/config/'
                                              'ops_config.json'}]})
        out = fixture_audit(file_texts=texts)
        row = row_by_name(out, 'assets.json')
        self.assertEqual(row['state'], 'INTACT')

    # —— ⑥ bet 上限 ——

    def test_bet_rows_within_cap_is_intact(self):
        """⚠ §6 的行数 ≤ 声明上限 ⇒ ⇒ 没超。"""
        out = fixture_audit()
        self.assertEqual(out['bet_cap']['declared_cap'], 5)
        self.assertEqual(out['bet_cap']['actual_rows'], 5)
        self.assertEqual(out['bet_cap']['state'], 'INTACT')

    def test_bet_rows_over_cap_is_violated(self):
        """⚠ §6 的行数 > 声明上限 ⇒ ⇒ **超了**（⚠ 这才是「上限被破」）。"""
        out = fixture_audit(text=build_plan(
            bet_ids=('B1', 'B2', 'B3', 'B4', 'B5', 'B6')))
        self.assertEqual(out['bet_cap']['actual_rows'], 6)
        self.assertEqual(out['bet_cap']['state'], 'VIOLATED')
        self.assertEqual(out['harm']['violated'], 1)

    def test_bet_cap_without_a_declared_cap_is_unjudgeable(self):
        """⚠ 上限读不到 ⇒ ⇒ **上限不明** ⇒ ⇒ 不可判（⚠ 不是「没超」）。"""
        out = fixture_audit(text=build_plan(cap=0))
        self.assertIsNone(out['bet_cap']['declared_cap'])
        self.assertEqual(out['bet_cap']['state'], 'UNJUDGEABLE')

    def test_bet_cap_is_not_compared_in_any_script(self):
        """⚠⚠⚥ **上限从来没被人比过** —— ⚠ 生产脚本里**一处比较都没有**。"""
        out = fixture_audit()
        self.assertFalse(out['bet_cap']['cap_enforced_in_scripts'])
        self.assertEqual(out['bet_cap']['comparisons_in_scripts'], [])

    def test_comparison_in_tests_is_reported_separately(self):
        """⚠⚠⚥ **两个口径必须分开** —— ⚠ 测试里的比较是【夹具断言】，⚠ 不是闸。"""
        src = fixture_sources(extra_tests={
            'tests/test_bet_shape.py': (
                'import unittest\n\n\n'
                'class T(unittest.TestCase):\n'
                '    def test_five(self):\n'
                '        bets = [1, 2, 3, 4, 5]\n'
                '        self.assertTrue(len(bets) > 3)\n')})
        out = fixture_audit(sources=src)
        self.assertFalse(out['bet_cap']['cap_enforced_in_scripts'])
        self.assertTrue(out['bet_cap']['cap_enforced_in_tests'])

    def test_a_script_that_compares_bets_turns_the_gate_on(self):
        """⚠ 生产脚本里真有一个「计数 vs 上限」⇒ ⇒ 闸就亮（⚠ 口径可证伪）。"""
        src = fixture_sources(extra_scripts={
            'scripts/bet_gate.py': (
                'def too_many(bets):\n'
                '    return len(bets) > 5\n')})
        out = fixture_audit(sources=src)
        self.assertTrue(out['bet_cap']['cap_enforced_in_scripts'])
        self.assertTrue(out['gap']['bet_cap_enforced'])

    # —— ⑦ §7 负向指标 ——

    def test_negative_metrics_split_judgeable_from_unjudgeable(self):
        """⚠ 五个词要**分列**（⚠ 能判的 / 不能判的）。"""
        out = fixture_audit()
        neg = out['negative_metrics']
        self.assertEqual(sorted(neg['judgeable']), ['ADR', 'bet'])
        self.assertEqual(sorted(neg['unjudgeable']),
                         sorted(['台账', '治理表格', '文档']))

    def test_unjudgeable_is_not_reported_as_zero(self):
        """⚠⚠⚥ **不可判 ≠ 零** —— ⚠ 不可判的词**不许**被折成 `INTACT`。"""
        out = fixture_audit()
        for item in out['negative_metrics']['terms']:
            if item['term'] in ('文档', '台账', '治理表格'):
                self.assertFalse(item['judgeable'])
                self.assertEqual(item['state'], 'UNJUDGEABLE')

    def test_negative_metrics_block_must_be_found(self):
        """⚠ §7 的负向指标段**读不到** ⇒ ⇒ 报出来（⚠ 不许默认它存在）。"""
        plan = build_plan().replace('负向指标', '别的东西')
        out = fixture_audit(text=plan)
        self.assertFalse(out['negative_metrics']['block_found'])

    def test_the_fixture_verdict_is_partly_judgeable(self):
        """⚠ **三态不许被折成两态** —— ⚠ 有不可判的就不是「全清」。"""
        out = fixture_audit()
        self.assertEqual(out['verdict'], 'PARTLY_JUDGEABLE')

    # —— ⑧ 规模 ≠ 危害 ——

    def test_scale_and_harm_are_separate(self):
        """⚠⚠⚥ **规模 ≠ 危害** ⇒ ⇒ 两个面不许折成一个数。"""
        out = fixture_audit()
        self.assertEqual(out['scale']['prohibitions_total'],
                         len(DEFAULT_PROHIBITIONS))
        self.assertEqual(out['harm']['violated'], 0)
        self.assertGreater(out['scale']['unjudgeable_rows'], 0)

    def test_harm_counts_only_violations(self):
        """⚠ 危害面只数**真被破了**的（⚠ 不可判的**不算没破**）。"""
        out = fixture_audit()
        self.assertEqual(out['harm']['violated'], 0)
        self.assertEqual(out['harm']['intact'] + out['harm']['violated']
                         + out['scale']['unjudgeable_rows'],
                         out['scale']['prohibitions_total'])

    # —— ⑨ 机器能拦却没人拦 ——

    def test_gap_reports_judgeable_but_unenforced(self):
        """⚠ 能判、但生产脚本里**没有比较形状** ⇒ ⇒ 就是「没人拦」。"""
        out = fixture_audit()
        self.assertGreater(out['gap']['unenforced_judgeable'], 0)
        self.assertEqual(out['gap']['unenforced_judgeable'], 2)
        names = ' '.join(out['gap']['unenforced_names'])
        self.assertIn('统一记忆网关', names)
        self.assertTrue(out['gap']['unenforced_conjuncts'])
        self.assertEqual(out['gap']['blocked_on_baseline'], 2)

    def test_mentioning_is_not_counting_as_enforcement(self):
        """⚠⚠⚥ **「提到」≠「会判红」** —— ⚠ 只提到 `assets.json` 不算有人拦。"""
        out = fixture_audit()
        row = row_by_name(out, 'assets.json')
        self.assertTrue(row['mentioned_by'])
        self.assertEqual(row['compared_in_scripts'], [])

    def test_a_comparison_shape_counts_as_enforcement(self):
        """⚠ 真有一个「把这个键和一个数放在一起比」⇒ ⇒ 那才叫有人拦。"""
        src = fixture_sources(extra_scripts={
            'scripts/merge_gate.py': (
                'def merged(paths):\n'
                "    return len([p for p in paths if 'assets.json' in p]) > 0\n")})
        out = fixture_audit(sources=src)
        row = row_by_name(out, 'assets.json')
        self.assertTrue(row['compared_in_scripts'])

    # —— ⑩ 形态 ≠ 危害 ——

    def test_probe_shape_is_not_an_artifact(self):
        """⚠⚠⚥ **探针形态不是那个实物** ⇒ ⇒ 命中数不算，⚠ 但**要报出来**。"""
        out = fixture_audit()
        row = row_by_name(out, '模型网关')
        c = conjunct_by_text(row, '模型网关')
        self.assertEqual(c['state'], 'INTACT')
        self.assertIn('形态', c['reason'])

    # —— ⑪ 读数带出处 ——

    def test_cli_json_carries_provenance(self):
        """⚠⚠⚥ **读数必须带出处** —— ⚠ `measured_from` ＋ `machine_id` ＋ `machine_node`。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'scripts').mkdir()
            (root / 'docs').mkdir()
            plan = root / 'docs' / 'plan.md'
            plan.write_text(build_plan(), encoding='utf-8')
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = AUDIT.main(['--root', str(root), '--plan', str(plan), '--json'])
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
        prov = payload['provenance']
        for key in ('measured_from', 'machine_id', 'machine_node'):
            self.assertIn(key, prov)
        self.assertTrue(prov['machine_node'])
        self.assertEqual(payload['scale']['prohibitions_total'],
                         len(DEFAULT_PROHIBITIONS))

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

    def test_the_script_reuses_the_shared_plan_coverage_implementation(self):
        """⚠⚠⚥⚠§ **唯一实现不许复制** —— ⚠ §5.35 那份必须被【引】。"""
        self.assertIn('import plan_coverage_probe as _pcp', self.source)
        for copied in ('BET_ROW_RE = ', 'NEGATION_RE = ',
                       'NEGATIVE_METRIC_TERMS = '):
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
    """⚠⚠⚥ **真仓只钉关系，不钉绝对数** —— ⚠ 每加一条禁令就红是不许的。"""

    @classmethod
    def setUpClass(cls):
        cls.plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(cls.plan, encoding='utf-8') as fh:
            cls.text = fh.read()
        cls.out = AUDIT.audit(cls.text, root=ROOT)

    def test_the_real_plan_is_readable(self):
        """⚠ 真方案文档读得到（⚠ 读不到 ⇒ 不可判 ⇒ 不判红）。"""
        self.assertTrue(self.out['readable'])

    def test_the_real_prohibition_count_matches_its_own_table(self):
        """⚠ **自洽** —— ⚠ 报出来的条数 = §8 表里的行数（⚠ 不钉 17 这种绝对数）。"""
        body = AUDIT._pcp.slice_between(self.text, r'^##\s+8\.', r'^##\s+9\.')
        rows = AUDIT._pcp._table_rows(body)
        self.assertEqual(self.out['scale']['prohibitions_total'], len(rows) - 1)

    def test_every_real_prohibition_has_a_state_and_a_bucket(self):
        """⚠ 真仓的每一条都落在三态 × 三桶里（⚠ 不许有第四态）。"""
        for row in self.out['prohibitions']:
            self.assertIn(row['state'], ('INTACT', 'VIOLATED', 'UNJUDGEABLE'))
            self.assertIn(row['bucket'], ('A', 'B', 'C'))

    def test_the_real_bet_rows_do_not_exceed_the_declared_cap(self):
        """⚠ **关系** —— ⚠ §6 的行数 ≤ 声明上限（⚠ 不钉「5」这个数本身）。"""
        cap = self.out['bet_cap']['declared_cap']
        self.assertIsNotNone(cap)
        self.assertLessEqual(self.out['bet_cap']['actual_rows'], cap)

    def test_the_reported_bet_comparisons_match_an_independent_scan(self):
        """⚠ **自洽** —— ⚠ 报出来的比较数 = 独立扫一遍源码得到的数。"""
        sources = AUDIT.collect_sources(ROOT)
        independent = AUDIT.bet_comparisons(sources)
        self.assertEqual(len(self.out['bet_cap']['comparisons_in_scripts']),
                         len([c for c in independent
                              if c['file'].startswith('scripts/')]))

    def test_the_real_readings_carry_provenance(self):
        """⚠ 真读数也要带出处（⚠ ⚠ 机器身份不许写死）。"""
        prov = provenance()
        self.assertTrue(prov['machine_node'])
        self.assertTrue(prov['machine_id'])
        self.assertIn('measured_from', prov)
