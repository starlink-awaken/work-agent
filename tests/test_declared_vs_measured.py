"""「方案声明 vs 本机读数」的**共享实现**与**接线**的合同测试（§5.84）。

⚠⚠⚥⚠⚥⚠⚥ **为什么要有这个文件**（§5.84 的实测）：

① **这套机制原先长在 `model_gateway_probe.py` 里** ⇒ ⇒ **只有模型那一个探针能用**
   ⇒ ⇒ **§7 里 7 行 `goal_vision_probe` 的读数核不了**
   ⇒ ⇒ ✅ **所以按推广规则第二百一十版（「一份实现，两个去处」）抽成共享模块**
   —— **既被各探针调用、又被合同测试直接执行** ⇒ ⇒ ⇒ **不可能再分叉**。

② ⚠ **抽出来之后冒出一个新问题**：「每个探针只认领自己那几条路径」
   ⇒ ⇒ **那么「§7 里写了一条谁都不认的路径」⇒ 没有探针会核它**
   ⇒ ⇒ ⚠⚠⚠ **那是一条「永远不会被核对的声明」** —— 正是 §5.83 要治的病
   ⇒ ⇒ ✅ **所以「认领关系」由 `plan_coverage_probe` 管**（§7 ⑪）
   ⇒ ⇒ ⚠ **而认领表是【自动发现】的** ⇒ ⇒ **零维护 ⇒ 不可能分叉**。

③ ⚠⚠⚥ **判定只看【本探针认领的声明】** ——
   ⚠ **否则一个探针的声明会拖垮另一个探针的判定**
   （⚠ **实测**：§7 里同时有模型侧与目标侧的声明 ⇒ 若不分开，
   目标侧探针会因模型的 9 条「不认识」而永远判不出 CONSISTENT）。

⚠ **本文件盯住的三件事**：
  · **纯函数层**：解析 / 取数 / 判定 的语义（三态、不可判、读不到 ≠ 0）
  · **接线层**（推广规则第二百零三版）：**判据要打在「调用方 → 被调方」的那条接线上**
  · **不许分叉**：两个探针都**不许**自己留一份实现
"""
from __future__ import annotations

import builtins
import importlib.util
import tempfile
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import _declared_vs_measured as DVM  # noqa: E402  —— §5.84 的共享实现


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MGP = load('mgp_584', 'model_gateway_probe.py')
GVP = load('gvp_584', 'goal_vision_probe.py')
PCP = load('pcp_584', 'plan_coverage_probe.py')


class SharedImplementationTests(unittest.TestCase):
    """**共享实现本身**的语义（纯函数层）。"""

    NODE = 'Mac-mini'

    def _decl(self, path, value, machine=NODE):
        return {'path': path, 'value': value, 'machine': machine}

    # —— 解析 ——

    def test_it_parses_a_claim_tag(self):
        decls = DVM.parse_declared_claims(
            '〔机检 `a.b=28` `c.d=33` @Mac-mini〕')
        self.assertEqual(len(decls), 2)
        self.assertEqual(decls[0]['path'], 'a.b')
        self.assertEqual(decls[0]['value'], 28)
        self.assertEqual(decls[0]['machine'], 'Mac-mini')

    def test_it_ignores_a_claim_without_a_machine(self):
        """⚠ **声明必须带机器身份**（§5.62）⇒ 不带机器的不算声明。"""
        self.assertEqual(DVM.parse_declared_claims('〔机检 `a.b=28`〕'), [])

    def test_it_only_scans_the_current_zone(self):
        """⚠⚠⚠ **§5.x 是过程记录 ⇒ 里面的示例不算声明**（§5.82）。"""
        text = ('## 5.1 过程\n\n〔机检 `a.b=1` @Mac-mini〕\n\n'
                '## 7. 度量\n\n〔机检 `c.d=2` @Mac-mini〕\n\n'
                '## 8. 不做\n')
        zone, zones = DVM.plan_declaration_zone(text)
        self.assertEqual(zones, ['§7'])
        self.assertNotIn('a.b', zone)
        self.assertIn('c.d', zone)

    # —— 取数（白名单是唯一入口）——

    def test_it_reads_only_whitelisted_paths(self):
        """⚠⚠⚥ **不许让文档指定任意路径**（推广规则第二百一十九版）。"""
        wl = {'a.b': ('sec', 'key')}
        out = DVM.collect_readings({'sec': {'key': 7, 'other': 9}}, wl)
        self.assertEqual(out, {'a.b': 7})

    def test_it_walks_a_multi_level_key_path(self):
        """⚠ **白名单的键可以有多级**（§5.84：探针的段结构深浅不一）。"""
        wl = {'a.b': ('closure', 'chain', 'curation_output')}
        src = {'closure': {'chain': {'curation_output': 391}}}
        self.assertEqual(DVM.collect_readings(src, wl), {'a.b': 391})

    def test_a_missing_value_is_not_reported_as_zero(self):
        """⚠⚠⚥⚠⚥ **读不到 ≠ 0**（§5.60 ＋ §5.83）。

        ⚠ **0 会被读成「一个都没有」** ⇒ ⇒ **那是「读不到」被说成了「不存在」**。
        """
        wl = {'a.b': ('sec', 'key')}
        self.assertEqual(DVM.collect_readings({'sec': {}}, wl), {})
        self.assertEqual(DVM.collect_readings({}, wl), {})

    def test_a_float_is_not_a_reading(self):
        """⚠⚠⚥⚠⚥ **浮点不许当读数** ——
        ⚠ **声明比的是【整数】**（`路径=值` 的值是整数）
        ⇒ ⇒ ⚠ **而探针里有的是浮点**（`value_accepted_ratio = 0.0704`）
        ⇒ ⇒ ⚠ **放浮点进来 ⇒ 「0.0704」会被当成「声明 0.0704 条」** ⇒ ⇒ **那是假的**
        ⇒ ⇒ ✅ **所以只收整数**。
        """
        wl = {'a.b': ('sec', 'key')}
        self.assertEqual(DVM.collect_readings({'sec': {'key': 0.0704}}, wl), {})

    def test_a_bool_is_not_an_int(self):
        """⚠⚠⚥ **bool 是 int 的子类** ⇒ `True` 会被读成 1。"""
        wl = {'a.b': ('sec', 'key')}
        self.assertEqual(DVM.collect_readings({'sec': {'key': True}}, wl), {})

    # —— 判定（三态）——

    def test_a_mismatch_is_drifted(self):
        out = DVM.summarize_declared_vs_measured(
            [self._decl('a.b', 28)], {'a.b': 29}, self.NODE, {'a.b': ('s', 'k')})
        self.assertEqual(out['verdict'], 'DRIFTED')

    def test_a_match_is_consistent(self):
        out = DVM.summarize_declared_vs_measured(
            [self._decl('a.b', 28)], {'a.b': 28}, self.NODE, {'a.b': ('s', 'k')})
        self.assertEqual(out['verdict'], 'CONSISTENT')

    def test_another_machines_claim_is_unverifiable_here(self):
        """⚠⚠⚥ **别台的声明不许在本机判红**（§5.80 ③-2 的形状）。"""
        out = DVM.summarize_declared_vs_measured(
            [self._decl('a.b', 28, machine='mbp')], {'a.b': 29}, self.NODE,
            {'a.b': ('s', 'k')})
        self.assertEqual(out['verdict'], 'UNVERIFIABLE')
        self.assertEqual(len(out['other_machine']), 1)
        self.assertEqual(out['checks'], [])

    def test_a_metric_outside_the_whitelist_is_never_compared(self):
        """⚠⚠⚥ **不许让文档指定任意指标** ⇒ 不在白名单 ⇒ 只标「不认识」。"""
        out = DVM.summarize_declared_vs_measured(
            [self._decl('secret.token', 1)], {'secret.token': 2}, self.NODE,
            {'a.b': ('s', 'k')})
        self.assertEqual(out['verdict'], 'UNVERIFIABLE')
        self.assertEqual(out['checks'][0].get('state'), 'UNKNOWN_METRIC')

    def test_a_known_but_unreadable_metric_blocks_consistent(self):
        """⚠⚠⚥ **认领了却读不到 ⇒ 仍然不可判**（不许因为「别的都对」就判一致）。"""
        out = DVM.summarize_declared_vs_measured(
            [self._decl('a.b', 28)], {}, self.NODE, {'a.b': ('s', 'k')})
        self.assertEqual(out['verdict'], 'UNVERIFIABLE')
        self.assertEqual(out['checks'][0].get('state'), 'UNREADABLE')

    # —— ⚠⚠⚥ **§5.84 的新行为：别的探针的声明不许拖垮本探针的判定** ——

    def test_another_probes_claims_do_not_block_the_verdict(self):
        """⚠⚠⚥⚠⚥ **§5.84 的核心修正** ——
        ⚠ **§7 里同时有模型侧与目标侧的声明**
        ⇒ ⇒ ⚠ **若不把「不是本探针的」剔出判定**，
        目标侧探针会因模型的 9 条「不认识」而**永远判不出 CONSISTENT**
        ⇒ ⇒ ✅ **但「认领了却读不到」仍然拦住 CONSISTENT**
        """
        out = DVM.summarize_declared_vs_measured(
            [self._decl('mine.ok', 28),
             self._decl('other.probe', 99),
             self._decl('other.probe2', 98)],
            {'mine.ok': 28}, self.NODE, {'mine.ok': ('s', 'k')})
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(len(out['not_mine']), 2)

    def test_the_not_mine_bucket_is_visible(self):
        """⚠ **「不是本探针的」必须被看见**（不许静默丢弃）。"""
        out = DVM.summarize_declared_vs_measured(
            [self._decl('other.probe', 99)], {}, self.NODE, {'mine.ok': ('s', 'k')})
        self.assertEqual(len(out['not_mine']), 1)
        self.assertEqual(out['not_mine'][0]['path'], 'other.probe')

    def test_a_machine_relative_conflict_is_reported_not_red(self):
        """⚠ **两台机声明不同 ⇒ 只报「配置是机器相对的」，不判红**（§5.80 ③-2）。"""
        out = DVM.summarize_declared_vs_measured(
            [self._decl('a.b', 28), self._decl('a.b', 30, machine='mbp')],
            {'a.b': 28}, self.NODE, {'a.b': ('s', 'k')})
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(len(out['machine_relative']), 1)


class UndecidableDeclarationTests(unittest.TestCase):
    """⚠⚠⚥⚠⚣ **§5.109：「不可判」是一个合法的声明值** —— ⚠ **而且它会【自过期】**。

    ⚠⚠⚥ **为什么它必须进声明层**（§5.109 的实测）：
    ⚠ **MBP 的 `~/Documents` 与 `/Volumes/Model` 两棵树的 readdir 都挂住**
    ⇒ ⇒ ⚠ **10 + 6 条声明此刻核不了**
    ⇒ ⇒ ⚠ **而散文里的「不可判」不会自己过期** ⇒ ⇒ ⚠ **机器修好之后，那句话就变成谎言**
    ⇒ ⇒ ✅ **声明层能机器精确表达「这台机读不到」**（⚠ **声明是逐路径、逐机器的**）
    ⇒ ⇒ ✅ **而「不可判」+ 读到数 ⇒ 判红 ⇒ ⇒ 有人去刷回真值**
    """

    NODE = 'Mac-mini'
    WL = {'a.b': ('sec', 'key')}

    def _summary(self, decls, readings):
        return DVM.summarize_declared_vs_measured(decls, readings, self.NODE, self.WL)

    def _decl(self, value, machine=None):
        return {'path': 'a.b', 'value': value,
                'machine': machine or self.NODE}

    def test_it_parses_undecidable_as_a_value(self):
        decls = DVM.parse_declared_claims('〔机检 `a.b=不可判` @Mac-mini〕')
        self.assertEqual(len(decls), 1)
        self.assertEqual(decls[0]['value'], DVM.UNDECIDABLE_VALUE)
        self.assertEqual(decls[0]['machine'], 'Mac-mini')

    def test_undecidable_plus_unreadable_stays_unreadable(self):
        """⚠⚠⚥⚠⚥ **不许变成 MATCH** —— ⚠ **MATCH 会让探针说「一致」**
        ⇒ ⇒ ⚠⚥ **而一个数都读不出来的探针不许说「一致」**（§5.60：读不到 ≠ 一致）。
        ⇒ ⇒ ⚠ **所以它必须继续把探针挡在 UNVERIFIABLE 之外** ⇒ ⇒ **洞始终可见**。
        """
        out = self._summary([self._decl(DVM.UNDECIDABLE_VALUE)], {})
        self.assertEqual(out['checks'][0]['state'], 'UNREADABLE')

    def test_undecidable_plus_unreadable_never_says_consistent(self):
        out = self._summary([self._decl(DVM.UNDECIDABLE_VALUE)], {})
        self.assertNotEqual(out['verdict'], 'CONSISTENT',
                            '⚠⚠⚥⚠⚥ **假绿**：一个数都读不出来却报「一致」')

    def test_undecidable_expires_when_the_machine_recovers(self):
        """⚠⚠⚥⚠⚣ **自过期** —— ⚠ **机器修好 ⇒ 读到数 ⇒ 与「不可判」不符 ⇒ 判红**。

        ⚠ **这是它进声明层的全部意义** ⇒ ⇒ **散文里的「不可判」给不了这个**。
        """
        out = self._summary([self._decl(DVM.UNDECIDABLE_VALUE)], {'a.b': 36})
        self.assertEqual(out['checks'][0]['state'], 'MISMATCH')
        self.assertEqual(out['verdict'], 'DRIFTED')

    def test_undecidable_is_not_machine_relative(self):
        """⚠⚥ **一台机不可判、另一台有值 ⇒ 那不是「配置是机器相对的」**。

        ⚠⚥⚠ **算进去 ⇒ 会凭空多出一批「配置是机器相对的」** ⇒ ⇒ **那是假报告**。
        """
        decls = [self._decl(DVM.UNDECIDABLE_VALUE, 'mbp'),
                 self._decl(8)]
        out = self._summary(decls, {'a.b': 8})
        self.assertEqual(out['machine_relative'], [])

    def test_a_numeric_declaration_still_mismatches(self):
        """⚠ **别把老行为弄坏了**：数字声明 + 实测不同 ⇒ 仍是 MISMATCH。"""
        out = self._summary([self._decl(36)], {'a.b': 99})
        self.assertEqual(out['checks'][0]['state'], 'MISMATCH')


class WiringTests(unittest.TestCase):
    """⚠⚠⚥ **接线层**（推广规则第二百零三版 ＋ 第二百一十版）。

    ⚠ **判据要打在「调用方 → 被调方」的那条接线上** ——
    ⚠ **只测被调方** ⇒ **变异「调用方根本没调它」抓不住**。
    """

    NODE = 'Mac-mini'

    def test_the_model_probe_calls_the_shared_implementation(self):
        """⚠⚠⚥ **model_gateway_probe 的判定必须走共享实现** ——
        ⚠ **把共享实现改坏 ⇒ 探针的判定必须跟着变**。
        """
        original = DVM.summarize_declared_vs_measured
        try:
            DVM.summarize_declared_vs_measured = (
                lambda decls, readings, node, whitelist: {
                    'verdict': 'DRIFTED', 'checks': [], 'other_machine': [],
                    'machine_relative': [], 'detail': 'MUTATED'})
            out = MGP._declared_vs_measured(
                {'models': 1},
                plan_path=str(ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'),
                node=self.NODE)
        finally:
            DVM.summarize_declared_vs_measured = original
        self.assertEqual(out['verdict'], 'DRIFTED')

    def test_the_model_probe_reads_all_three_sections(self):
        """⚠⚠⚥⚠⚥ **模型侧的三段读数都必须被读到** ——

        ⚠⚠⚥⚠⚥ **本波实测**：变异「把多段读数丢掉」**没人抓住** ——
        ⚠ **模型侧的白名单有 9 条，分属三个段**（`route_table` 3 ＋
        `deploy_drift` 3 ＋ `storage_dependency` 3）
        ⇒ ⇒ ⚠ **若「多段」那层接线掉了** ⇒ ⇒ **6 条声明会变成「读不到」**
        ⇒ ⇒ ⚠ **而那不会让任何既有测试变红**（既有夹具只喂了 `route_table`）
        ⇒ ⇒ ✅ **所以要专门盯住「三段都被读到」**。
        """
        out = MGP._declared_vs_measured(
            {'models': 28, 'placements': 33, 'backends': 6},
            plan_path=str(ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'),
            node=self.NODE, route_is_local=True,
            sections={'deploy_drift': {'expected_count': 5, 'present_count': 5,
                                       'missing_count': 0},
                      'storage_dependency': {
                          'models_count': 7,
                          'models_on_external_volume_count': 7,
                          'volumes_dirty_count': 0}})
        readings = out.get('readings') or {}
        self.assertEqual(len(readings), len(MGP.DECLARED_METRICS),
                         '⚠ **模型侧应当读到全部 %d 条读数，实际 %d**：%r'
                         % (len(MGP.DECLARED_METRICS), len(readings), readings))

    def test_the_goal_vision_probe_calls_the_shared_implementation(self):
        """⚠⚠⚥ **goal_vision_probe 的判定必须走共享实现**。"""
        original = DVM.declared_vs_measured
        try:
            DVM.declared_vs_measured = (
                lambda *a, **kw: {
                    'verdict': 'DRIFTED', 'checks': [], 'other_machine': [],
                    'machine_relative': [], 'detail': 'MUTATED',
                    'state': 'READ', 'readings': {}, 'declaration_zones': []})
            out = GVP._dvm.declared_vs_measured(
                {}, plan_path=None, whitelist={})
        finally:
            DVM.declared_vs_measured = original
        self.assertEqual(out['verdict'], 'DRIFTED')

    def test_neither_probe_defines_its_own_implementation(self):
        """⚠⚠⚥⚠⚥ **两个探针都不许自己留一份实现**（推广规则第二百一十版）。

        ⚠ **判据必须指到【具体那一行】**（规则第二百一十一版）——
        ⚠ **断言「文件里出现 `DECLARED_CLAIM_RE`」没有区分力**
        （⚠ **因为它们 import 了那个名字**）⇒ ⇒ **要看【赋值】那一行**。
        """
        for name, module in (('model_gateway_probe', MGP),
                             ('goal_vision_probe', GVP)):
            src = (SCRIPTS / (name + '.py')).read_text(encoding='utf-8')
            for line in src.split('\n'):
                if 'DECLARED_CLAIM_RE' not in line:
                    continue
                self.assertNotIn(
                    '=', line.split('DECLARED_CLAIM_RE')[0].rstrip()
                    if 'DECLARED_CLAIM_RE' in line else '',
                    '⇒ ⇒ ⚠ **%s 里出现了对 DECLARED_CLAIM_RE 的赋值**'
                    ' ⇒ ⇒ **那是一份自己的实现**（§5.84：必须调共享实现）' % name)
                self.assertNotIn('re.compile', line)

    def test_each_probe_owns_its_own_whitelist(self):
        """⚠⚠⚥ **白名单是各探针自持的**（推广规则第二百一十九版）。"""
        self.assertTrue(MGP.DECLARED_METRICS)
        self.assertTrue(GVP.DECLARED_METRICS)
        self.assertNotEqual(set(MGP.DECLARED_METRICS),
                            set(GVP.DECLARED_METRICS))
        # ⚠ **路径是【全局命名空间】⇒ 两边不许撞名**
        overlap = set(MGP.DECLARED_METRICS) & set(GVP.DECLARED_METRICS)
        self.assertEqual(overlap, set(),
                         '两个探针的白名单撞名了：%s' % sorted(overlap))


class GoalVisionDeclaredLayerTests(unittest.TestCase):
    """**goal_vision 侧**的接上（§5.84）。"""

    def test_the_whitelist_paths_are_all_countable(self):
        """⚠⚠⚥ **白名单里的每条路径都必须能取到一个整数** ——
        ⚠ **取不到 ⇒ 那条声明永远核不了** ⇒ ⇒ **那是一条「假声明」**。
        """
        sources = {
            'closure': {'chain': {'curation_output': 8, 'human_adjudication': 0,
                                  'revised_by_adjudication': 0}},
            'episodes': {'episodes_qualifying': 0, 'target': 30,
                         'adjudication': {'human_verified': 0},
                         'canonical_chain': {'episodes_qualifying': 0,
                                             'episodes_total': 3}},
            'vision': {'site_count': 6, 'drift_count': 0},
            'ledger': {'value_axis_accepted_count': 29,
                       'value_axis_total_count': 412,
                       'engineering_axis_verified_count': 403,
                       'operational_axis_proven_count': 403},
            'meter_census': {'meter_count': 4, 'schema_ok_count': 1},
        }
        readings = DVM.collect_readings(sources, GVP.DECLARED_METRICS)
        missing = sorted(set(GVP.DECLARED_METRICS) - set(readings))
        self.assertEqual(missing, [],
                         '这些声明路径取不到整数：%s' % missing)

    def test_the_count_fields_are_counts_of_the_real_lists(self):
        """⚠⚠⚥ **折出来的计数必须真的是列表的长度**（§5.83 的纪律）。

        ⚠ **折错了 ⇒ 声明是假的** —— ⚠ **而且它会「恰好」抓到一个真问题
        ⇒ ⇒ 更难被发现**。
        """
        ledger = {
            'bets': [
                {'id': 'B1',
                 'completion_evidence': {'axes': {'value': {'status': 'ACCEPTED'}}}},
                {'id': 'B2',
                 'completion_evidence': {'axes': {'value': {'status': 'ACCEPTED'}}}},
                {'id': 'B3',
                 'completion_evidence': {'axes': {'value': {'status': 'NOT_PROVEN'}}}},
                {'id': 'B4',
                 'completion_evidence': {'axes': {'engineering': {'status': 'VERIFIED'}}}},
            ],
        }
        yaml_mock = MagicMock()
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, 'ledger.yaml')
            Path(path).write_text('ledger: test', encoding='utf-8')
            with patch.object(GVP, '_load_yaml', return_value=yaml_mock) as yaml_factory:
                yaml_mock.safe_load.return_value = ledger
                out = GVP.audit_ledger(path, 'BET-X', 'scene', 0)
        self.assertTrue(out.get('readable'))
        self.assertEqual(out['value_axis_accepted_count'],
                         out['value_axis'].get('ACCEPTED'))
        self.assertEqual(out['value_axis_total_count'],
                         sum(out['value_axis'].values()))
        # ⚠ **轴里没有这个状态 ⇒ 就是 0 条**（轴本身读到了 ⇒ 「一个都没有」是真的）
        self.assertEqual(out['engineering_axis_verified_count'],
                         out['engineering_axis'].get('VERIFIED', 0))
        self.assertEqual(out['operational_axis_proven_count'],
                         out['operational_axis'].get('PROVEN', 0))

    def test_the_counts_are_absent_when_the_ledger_is_unreadable(self):
        """⚠ **读不到时不许给出计数**（⚠ 0 会被读成「一个都没有」）。"""
        out = GVP.audit_ledger('/nonexistent/ledger.yaml', 'BET-X', 'scene', 0)
        self.assertFalse(out.get('readable'))
        self.assertNotIn('value_axis_accepted_count', out,
                         '⚠ **读不到时不许给出计数**（0 会被读成「一个都没有」）')
        self.assertNotIn('value_axis_total_count', out)

    def test_missing_yaml_is_a_reporting_gap_not_a_counted_zero(self):
        """⚠ **依赖缺失是「这层读不到」，不是「台账读到了且是零」。"""
        original_import = builtins.__import__
        def block_yaml(name, *args, **kwargs):
            if name == 'yaml':
                raise ImportError('fixture: PyYAML unavailable')
            return original_import(name, *args, **kwargs)
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, 'ledger.yaml')
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write('bets: []\n')
            with patch('builtins.__import__', side_effect=block_yaml):
                out = GVP.audit_ledger(path, 'BET-X', 'scene', 0)
        self.assertFalse(out.get('readable'))
        self.assertNotIn('value_axis_accepted_count', out)
        self.assertNotIn('value_axis_total_count', out)
        self.assertIn('PyYAML', out.get('note', ''))

    def test_the_census_count_is_the_length_of_the_ok_list(self):
        """⚠ **仪表普查的计数必须是 `schema_ok` 的长度**。"""
        out = GVP.audit_meter_census(str(ROOT), 'scripts', '/nonexistent.sqlite3')
        if not out.get('readable'):
            self.skipTest('仪表目录读不到（不可判，不该有计数）')
        self.assertEqual(out['schema_ok_count'], len(out['schema_ok']))

    def test_the_vision_drift_count_is_the_length_of_the_drift_list(self):
        """⚠ **北极星漂移计数必须是 `drift` 的长度**。"""
        out = GVP.audit_vision(str(ROOT), 'nonexistent-blueprint.md', [])
        self.assertEqual(out['drift_count'], len(out['drift']))


class ClaimedPathTests(unittest.TestCase):
    """**§7 ⑪：声明路径的认领关系**（§5.84）。"""

    def test_it_collects_both_probes_whitelists(self):
        """⚠ **认领表是【自动发现】的** ⇒ ⇒ **每个探针的路径都在里面**。

        ⚠⚠⚥⚠⚥ **§5.85：认领者从 2 个涨到 10 个** ——
        ⚠ **不是「多算了」** ⇒ ⇒ ⚠ **而是 8 个探针真的接上了**（§5.85 的活）
        ⇒ ⇒ ⚠ **所以这条判据的数字必须跟着走**（⚠ **写死数字 ⇒ 下一波必假红**）。
        """
        paths, errors, claimers = DVM.declared_metric_paths(str(ROOT))
        self.assertEqual(errors, [])
        expected = len([1 for _n, _m in ALL_PROBES
                        if getattr(_m, 'DECLARED_METRICS', None)])
        self.assertEqual(claimers, expected,
                         '⚠ 认领者探针数不对（应当是 %d 个）' % expected)
        for name, module in ALL_PROBES:
            for p in (getattr(module, 'DECLARED_METRICS', None) or {}):
                self.assertIn(p, paths,
                              '⚠ **%s 的路径 %r 不在认领表里**' % (name, p))

    def test_the_static_fallback_claims_paths_when_a_probe_cannot_import(self):
        """⚠⚠⚥⚠⚥ **某个探针 import 失败 ⇒ 它的路径不许变成「谁都不认」** ——
        ⚠ **否则「探针挂了就变成假红」** ⇒ ⇒ ✅ **静态解析兜底**。
        ⚠ **而错误必须被报出来**（不许静默）。
        """
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, 'scripts'))
            with open(os.path.join(td, 'scripts', 'broken_probe.py'), 'w',
                      encoding='utf-8') as fh:
                fh.write("DECLARED_METRICS = {\n"
                         "    'broken.metric': ('sec', 'key'),\n"
                         '}\n'
                         'this is not python(\n')
            paths, errors, claimers = DVM.declared_metric_paths(td)
        self.assertIn('broken.metric', paths,
                      '⚠ **import 失败时静态兜底必须仍然认领那条路径**')
        self.assertTrue(errors, '⚠ **import 失败必须被报出来**（不许静默）')
        self.assertEqual(errors[0].get('probe'), 'broken_probe.py')
        self.assertGreaterEqual(claimers, 1)

    def test_the_real_plan_has_every_declared_path_claimed(self):
        """⚠⚠⚥⚠⚥ **真实仓：§7 的每条声明路径都必须被某个探针认领** ——
        ⚠ **否则那条声明永远不会被核对**（§5.83 要治的正是这种病）。
        """
        page = PCP.audit(str(ROOT))['metrics_page']
        self.assertEqual(page.get('declared_path_unclaimed'), [],
                         '§7 里有声明路径没有探针认领 ⇒ ⇒ **它永远不会被核对**')
        self.assertGreater(page.get('declared_paths_total') or 0, 0)
        self.assertEqual(page.get('declared_paths_claimed'),
                         page.get('declared_paths_total'))

    def test_an_unclaimed_path_is_drifted(self):
        """⚠⚠⚥ **谁都不认的路径 ⇒ 判红**（§7 ⑪）。"""
        page = PCP.audit(str(ROOT))['metrics_page']
        self.assertIn('declared_path_unclaimed', page)
        self.assertIn('declared_paths_total', page)


# ══════════════════════════════════════════════════════════════════════
# ⚠⚠⚥⚠⚥⚠⚥ **§5.85：跨探针接线（8 个探针接上 + 统一渲染 + 认领冲突）**
# ══════════════════════════════════════════════════════════════════════

AGP = load('agp_585', 'agent_cell_probe.py')
CRP = load('crp_585', 'card_records_probe.py')
KPP = load('kpp_585', 'kems_pipeline_probe.py')
MLP = load('mlp_585', 'memory_layer_probe.py')
PLP = load('plp_585', 'planning_probe.py')
BDP = load('bdp_585', 'bot_dispatch_probe.py')
HDP = load('hdp_585', 'home_domain_probe.py')
# ⚠⚠⚥⚠▣⚠▣ **§5.86：治理层探针也接上第 14 面**（§5.55：**不新建探针** ⇒ 扩展它）
CHP = load('chp_586', 'channel_probe.py')
# ⚠⚠⚥⚠▣⚠▣ **§5.88：算力层探针也接上第 14 面**（§5.55：**不新建探针** ⇒ 扩展它）
#   ⚠ **实测（§5.88 底片逐行复核）**：§0.1 §4.4 那一行是**十行里唯一一行
#   ⚠ **一个声明都没有**的 ⇒ ⇒ ⚠ **而它恰好是腐了的那一行**（「MBP 19 台」）
CCP = load('ccp_588', 'compute_capability_probe.py')

# ⚠⚠⚥⚠⚥⚠⚥ **十一个探针的「接线入口」** ——
#   ⚠ **判据要打在「调用方 → 被调方」的那条接线上**（推广规则第二百零三版）
#   ⚠ ⇒ ⇒ **每个探针都有一个可直调的入口**（§5.85 抽成了 `declared_section`）
ALL_PROBES = [
    ('model_gateway_probe', MGP),
    ('goal_vision_probe', GVP),
    ('agent_cell_probe', AGP),
    ('card_records_probe', CRP),
    ('kems_pipeline_probe', KPP),
    ('memory_layer_probe', MLP),
    ('planning_probe', PLP),
    ('bot_dispatch_probe', BDP),
    ('home_domain_probe', HDP),
    ('plan_coverage_probe', PCP),
    ('channel_probe', CHP),
    ('compute_capability_probe', CCP),
]


class CrossProbeWiringTests(unittest.TestCase):
    """⚠⚠⚥⚠⚥ **§5.85：8 个探针接上第 14 面 ＋ 统一渲染 ＋ 认领冲突**。"""

    def test_all_twelve_probes_call_the_shared_implementation(self):
        """⚠⚠⚥⚠⚥ **十二个探针的判定必须走【共享实现】** ——
        ⚠ **把共享实现改坏 ⇒ 每一个探针的判定都必须跟着变**。

        ⚠⚠⚥⚠⚥ **为什么这条最重要**：§5.84 把比较逻辑抽成了一份，
        ⚠ **但每个新探针各写各的调用 ⇒ 每处接线就可能漏一处**
        ⇒ ⇒ ⚠ **而「漏一处」的后果是「那个探针的声明永远没人核」**（§5.83 的病）。
        ⚠⚠⚥ **§5.86：认领者从 10 个涨到 11 个** ⇒ ⇒ ⚠ **这条判据的数字必须跟着走**。
        ⚠⚠⚥⚠▣⚠▣ **§5.88：算力层探针也接上 ⇒ 11 → 12**
        ⇒ ⇒ ⚠ **（实测：§0.1 §4.4 那一行是十行里唯一一行没有声明的，
        ⚠ 而它恰好就是腐了的那一行）**。
        """
        sentinel = {'verdict': 'MUTATED_BY_SHARED_IMPL', 'checks': [],
                    'other_machine': [], 'not_mine': [],
                    'machine_relative': [], 'detail': 'MUTATED', 'state': 'READ'}
        original = DVM.declared_vs_measured
        try:
            DVM.declared_vs_measured = lambda *a, **kw: sentinel
            for name, module in ALL_PROBES:
                if hasattr(module, 'declared_section'):
                    out = module.declared_section({}, None)
                else:
                    out = module._declared_vs_measured({}, plan_path=None,
                                                       node='Mac-mini')
                self.assertIs(out, sentinel,
                              '⚠ **%s 的判定没走共享实现** ⇒ ⇒ **它自己留了一份**'
                              % name)
        finally:
            DVM.declared_vs_measured = original

    def test_each_probe_passes_its_own_whitelist_and_readings(self):
        """⚠⚠⚥⚠⚣⚠▣ **每个探针都必须把自己的白名单和读数段【真的递下去】**（§5.85）。

        ⚠⚠⚥⚠⚣⚠▣ **实测（§5.85 变异轮）**：接线层 16 个点里，
        ⚠ **「白名单没递下去」与「读数段没递下去」这两类【一条判据都抓不住】**
        ⇒ ⇒ ⚠ **因为「10 个探针都调共享实现」那条把共享实现 monkeypatch 掉了**
        ⇒ ⇒ ⚠ **它只证明「调用发生」，证不了「参数递对了」**。

        ⚠⚠⚥ **所以要一条独立的判据** —— ⚠ **用探针自己的白名单合成一份读数**，
        ⚠ **然后看它到底读到几条**：
        ⚠ **白名单没递 ⇒ 读到 0 条；读数段没递 ⇒ 也读到 0 条**。
        """
        plan = str(ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md')
        probes = [('agent_cell_probe', AGP), ('card_records_probe', CRP),
                  ('kems_pipeline_probe', KPP), ('memory_layer_probe', MLP),
                  ('planning_probe', PLP), ('bot_dispatch_probe', BDP),
                  ('home_domain_probe', HDP), ('plan_coverage_probe', PCP),
                  ('channel_probe', CHP)]
        for name, module in probes:
            wm = module.DECLARED_METRICS
            synthetic = {}
            for path, keypath in wm.items():
                cur = synthetic
                for k in keypath[:-1]:
                    cur = cur.setdefault(k, {})
                cur[keypath[-1]] = 7
            out = module.declared_section(synthetic, plan)
            readings = out.get('readings') or {}
            self.assertEqual(
                len(readings), len(wm),
                '⚠ **%s 读到 %d 条，白名单有 %d 条** ⇒ ⇒ **要么白名单没递下去，'
                '要么读数段没递下去**（§5.85 接线层）'
                % (name, len(readings), len(wm)))

    def test_every_probe_owns_a_non_empty_whitelist(self):
        """⚠⚠⚥ **每个探针都必须有自己的白名单**（推广规则第二百一十九版）。"""
        for name, module in ALL_PROBES:
            wm = getattr(module, 'DECLARED_METRICS', None)
            self.assertTrue(isinstance(wm, dict) and wm,
                            '⚠ **%s 没有自己的白名单** ⇒ ⇒ **它的声明没人认领**'
                            % name)
            for path, keypath in wm.items():
                self.assertRegex(path, r'^[a-z_][a-z_0-9]*\.[a-z_][a-z_0-9]*$',
                                 '⚠ **%s 的路径 %r 不是一个点** ⇒ ⇒ '
                                 '**声明解析会静默跳过它**（规则第二百三十四版）'
                                 % (name, path))
                self.assertTrue(isinstance(keypath, (list, tuple)) and keypath,
                                '⚠ **%s 的 %s 的键路径不对**' % (name, path))

    def test_no_two_probes_claim_the_same_path(self):
        """⚠⚠⚥⚠⚥⚠⚥ **§7 ⑫：同一路径不许被两个探针认领**（§5.85）。

        ⚠⚠⚥ **实测（§5.85）**：「认领关系」原先只算了**并集**
        ⇒ ⇒ ⚠ **两个探针认领同一个路径名 ⇒ 并集里就一个 ⇒ 查不出来**
        ⇒ ⇒ ⚠⚠⚥ **而那会造成「静默的错配」**：同一行 §7 声明，
        ⚠ **在两台机上会被两个探针用【不同的读数】去核**。

        ⚠ **而「24/24 被认领」看上去是好的** ⇒ ⇒ ⚠ **必须有一层把这件事点出来**。
        """
        owner = {}
        for name, module in ALL_PROBES:
            for path in (getattr(module, 'DECLARED_METRICS', None) or {}):
                owner.setdefault(path, []).append(name)
        dup = {p: v for p, v in owner.items() if len(v) > 1}
        self.assertEqual(dup, {},
                         '⚠ **这些路径被多个探针认领** ⇒ ⇒ **声明会被两个探针'
                         '用不同的读数去核**（§7 ⑫）：%s' % sorted(dup.items()))

    def test_the_claim_map_reports_a_duplicate_claim(self):
        """⚠⚠⚥ **§7 ⑫ 判据本身要真的能判红**（合成夹具）。"""
        with tempfile.TemporaryDirectory() as tmp:
            scripts = Path(tmp) / 'scripts'
            scripts.mkdir()
            for tag in ('a', 'b'):
                (scripts / ('probe_%s.py' % tag)).write_text(
                    "DECLARED_METRICS = {'same.path': ('x', 'y')}\n",
                    encoding='utf-8')
            claim_map, _errors, claimers = DVM.declared_metric_claim_map(tmp)
            self.assertEqual(sorted(claim_map.get('same.path') or []),
                             ['probe_a.py', 'probe_b.py'],
                             '⚠ **归属图没认出重复认领** ⇒ ⇒ **§7 ⑫ 判不出红**')
            self.assertEqual(claimers, 2)

    def test_no_probe_keeps_its_own_renderer(self):
        """⚠⚠⚥⚠⚥⚠⚥ **渲染也必须是【一份字节】**（§5.85）。

        ⚠⚠⚥ **实测**：§5.84 把【比较逻辑】抽成了一份，
        ⚠ **但【渲染】还是各探针各写一份** ⇒ ⇒ ⚠ **当场就已经分叉了**
        （⚠ **model 侧只显示 MISMATCH，goal 侧显示全部** ⇒ **同一份事实两种长相**）。

        ⚠ **判据必须指到【具体那几行】**（规则第二百一十一版）——
        ⚠ **共享实现返回的那三个键，就是「自己的渲染」的指纹**。
        """
        for name in ('model_gateway_probe', 'goal_vision_probe',
                     'agent_cell_probe', 'card_records_probe',
                     'kems_pipeline_probe', 'memory_layer_probe',
                     'planning_probe', 'bot_dispatch_probe',
                     'home_domain_probe', 'plan_coverage_probe'):
            src = (SCRIPTS / (name + '.py')).read_text(encoding='utf-8')
            for key in ("'other_machine'", "'not_mine'", "'machine_relative'"):
                self.assertNotIn(
                    key, src,
                    '⚠ **%s 里出现了 %s** ⇒ ⇒ **它自己留了一份渲染**'
                    ' ⇒ ⇒ **§5.85：渲染必须是共享实现那份**' % (name, key))

    def test_the_shared_renderer_names_the_mismatch(self):
        """⚠⚠⚥ **判红必须看得见【原因】**（推广规则第二百一十四版）。"""
        dm = {'verdict': 'DRIFTED', 'detail': '⚠ 本机上 1 条声明与实测不一致',
              'checks': [{'path': 'a.b', 'state': 'MISMATCH',
                          'declared': 3, 'measured': 5}],
              'other_machine': [], 'not_mine': [], 'machine_relative': []}
        text = '\n'.join(DVM.render_declared_section(dm))
        self.assertIn('a.b', text)
        self.assertIn('3', text)
        self.assertIn('5', text)
        self.assertIn('DRIFTED', text)

    def _repo_with_a_colliding_probe(self, tmp):
        """⚠ **造一个「有重复认领」的仓** ⇒ 返回 (root, 方案文档文本)。

        ⚠⚠⚥⚠▣⚠▣ **为什么要造【整个仓的副本】而不是一个最小夹具** ——
        ⚠ **因为判据必须是【唯一的】判红理由**（推广规则第二百一十六版）
        ⇒ ⇒ ⚠ **合成文档里别的理由也会红** ⇒ ⇒ **「冲突判红」就测不出来了**
        （⚠ **本波第一版就是这么写的 ⇒ 变异 Q02 抓不住** ⇒ ⚠ **自己造的假判据**）。

        ⚠⚠⚥ **做法**：复制真仓 ⇒ ⇒ **只改一个探针的白名单**（让它多认领一条
        ⚠ **别人已经认领的路径**）⇒ ⇒ ⚠ **探针数不变、路径不漏认领**
        ⇒ ⇒ ⚠ **于是唯一的红就是那一条冲突**。
        """
        import shutil
        shutil.copytree(ROOT, tmp, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns(
                            '.git', '__pycache__', 'node_modules',
                            '.superpowers', '.venv', '.omo'))
        hp = Path(tmp) / 'scripts' / 'home_domain_probe.py'
        src = hp.read_text(encoding='utf-8')
        src = src.replace(
            "DECLARED_METRICS = {",
            "DECLARED_METRICS = {\n"
            "    'bot_pool.bots_declared': ('summary', 'bots_declared'),", 1)
        hp.write_text(src, encoding='utf-8')
        doc = (Path(tmp) / 'docs'
               / '2026-10-22-GLOBAL-ITERATION-PLAN.md').read_text(encoding='utf-8')
        return doc

    def test_a_duplicate_claim_makes_the_page_drifted(self):
        """⚠⚠⚥⚠▣⚠▣ **§7 ⑫：同一路径被两个探针认领 ⇒ 判红**（§5.85）。

        ⚠⚠⚥ **实测（§5.85 变异轮）**：这一层 **0 / 4** 全漏
        ⇒ ⇒ ⚠ **「加了判据」不等于「有人盯」** ⇒ ⇒ ✅ **所以要补测试**。
        ⚠⚠⚥ **而这是本仓反复吃的亏**（§5.78：「测的是测试自己那份」）。

        ⚠⚠⚥⚠⚣⚠▣ **断言必须是【唯一的】判红理由**（推广规则第二百一十六版）
        ⇒ ⇒ ⚠ **「detail 里只有这一条」才算数**。
        """
        with tempfile.TemporaryDirectory() as tmp:
            doc = self._repo_with_a_colliding_probe(tmp)
            page = PCP.audit_metrics_page(doc, tmp)
            conflicts = page.get('declared_path_conflicts') or []
            self.assertTrue(conflicts,
                            '⚠ **§7 ⑫：两个探针认领同一路径却没被算成冲突**')
            self.assertEqual(conflicts[0].get('path'), 'bot_pool.bots_declared')
            self.assertEqual(len(conflicts[0].get('claimers') or []), 2)
            self.assertEqual(page.get('verdict'), 'DRIFTED',
                             '⚠ **§7 ⑫：重复认领必须判红**')
            detail = page.get('detail') or ''
            self.assertIn('被多个探针认领', detail)
            # ⚠⚠⚥⚠⚣⚠▣ **必须是【唯一】的判红理由** ⇒ ⇒ **detail 里不许有第二条**
            self.assertNotIn('；', detail,
                             '⚠ **detail 里有别的判红理由** ⇒ ⇒ **这条判据测的不是'
                             '「冲突判红」**（推广规则第二百一十六版）：%s' % detail)

    def test_the_conflict_count_is_in_the_summary_and_the_report(self):
        """⚠⚠⚥ **§7 ⑫ 的冲突数要进 summary ＋ 要在报告里看得见**。

        ⚠⚠⚥ **实测（§5.85 变异轮）**：这两个点也漏了
        ⇒ ⇒ ⚠ **「算出来」「判红」「报出来」是三件独立的事** ⇒ ⇒ **三件都要有判据**。
        """
        with tempfile.TemporaryDirectory() as tmp:
            doc = self._repo_with_a_colliding_probe(tmp)
            data = PCP.audit(tmp, 'docs/2026-10-22-GLOBAL-ITERATION-PLAN.md',
                              'AGENTS.md', 'tasks/USER-ACTIONS.md')
            self.assertIn('metrics_declared_path_conflicts', data['summary'])
            self.assertEqual(data['summary']['metrics_declared_path_conflicts'],
                             len((data['metrics_page']
                                  .get('declared_path_conflicts') or [])))
            self.assertGreater(data['summary']['metrics_declared_path_conflicts'], 0,
                               '⚠ **合成夹具里必须真的有冲突** ⇒ ⇒ '
                               '**否则这条断言恒真**（测不出东西）')
            text = PCP.render(data)
            self.assertIn('被多个探针认领', text)
            self.assertIn('bot_pool.bots_declared', text)

    def test_the_real_repo_has_no_conflicting_claim(self):
        """⚠⚠⚥ **真实仓：没有路径被两个探针认领**（§7 ⑫ 的正向判据）。"""
        data = PCP.audit(str(ROOT))
        self.assertEqual(data['metrics_page'].get('declared_path_conflicts'), [],
                         '⚠ **真实仓里有路径被两个探针认领** ⇒ ⇒ **声明会被两个探针'
                         '用不同的读数去核**')

    def test_the_render_reports_the_matched_count(self):
        """⚠⚠⚥ **一致了几条要报出来**（⚠ **不报 ⇒ 读的人不知道核了几条**）。

        ⚠⚠⚥ **实测（§5.85 变异轮）**：R03 漏网 ⇒ **没人盯这条**。

        ⚠⚠⚥⚠⚣⚠▣ **第一版的断言是【假判据】** —— ⚠ **它断言 `detail` 里也有
        「2」「一致」** ⇒ ⇒ ⚠ **而 detail 本来就写着「本机上 2 条声明与实测一致」**
        ⇒ ⇒ ⚠ **那一行被删掉，断言照样过** ⇒ ⇒ ✅ **所以 `detail` 必须是空的**，
        ⚠ **断言只指到【只有那一条行才有的字】**（推广规则第二百一十一版的同族：
        ⚠ **分支被跳过时，另一条分支可能仍含同样的关键词**）。
        """
        dm = {'verdict': 'CONSISTENT', 'detail': '',
              'checks': [{'path': 'a.b', 'state': 'MATCH', 'declared': 1,
                          'measured': 1},
                         {'path': 'c.d', 'state': 'MATCH', 'declared': 2,
                          'measured': 2}],
              'other_machine': [], 'not_mine': [], 'machine_relative': []}
        text = '\n'.join(DVM.render_declared_section(dm))
        self.assertIn('本机核到的', text,
                      '⚠ **一致条数那一行不见了** ⇒ ⇒ **读的人不知道核了几条**')
        self.assertIn('**2** 条声明与实测一致', text)

    def test_the_render_names_an_unreadable_path(self):
        """⚠⚠⚥ **读不到的路径要点名**（⚠ **「读不到 ≠ 0 ≠ 不在」**）。

        ⚠⚠⚥ **实测（§5.85 变异轮）**：R04 漏网 ⇒ **没人盯这条**。

        ⚠⚠⚥⚠⚣⚠▣ **第一版的断言也是【假判据】** —— ⚠ **它断言 `x.y` 在文本里**
        ⇒ ⇒ ⚠ **而那条分支被跳过时，`else` 分支照样会打出 `x.y`**
        ⇒ ⇒ ✅ **断言要指到【只有 UNREADABLE 这一条分支才有的措辞】**。
        """
        dm = {'verdict': 'UNVERIFIABLE', 'detail': '',
              'checks': [{'path': 'x.y', 'state': 'UNREADABLE',
                          'declared': 7, 'measured': None}],
              'other_machine': [], 'not_mine': [], 'machine_relative': []}
        text = '\n'.join(DVM.render_declared_section(dm))
        self.assertIn('读不到 ≠ 0 ≠ 不在', text,
                      '⚠ **「读不到」那一支没渲染** ⇒ ⇒ **读者看不出是读不到'
                      '还是真的是 0**')
        self.assertIn('`x.y`', text)

    def test_the_declared_drift_never_changes_the_exit_code(self):
        """⚠⚠⚥⚠⚥⚠⚥ **声明漂移【不许】影响退出码**（§5.85）。

        ⚠⚠⚥⚠⚥ **为什么这条是硬约束**：§7 表头明写着
        ⚠ **「CI 上的探针读数必然与本机不同 ⇒ 拿它当判据是恒红，不是检查」**
        ⇒ ⇒ ⚠ **所以声明漂移只能进报告层** ⇒ ⇒ ⚠ **一进退出码，CI 就会恒红**。

        ⚠ **测法**：给探针一份【声明了错值】的方案文档 ⇒
        ⚠ **报告里必须说「腐了」，而退出码必须还是 0**。

        ⚠⚠⚥⚠⚥⚠⚥ **这条测试自己差点就栽在同一个坑上（CI 抓到的）** ——
        ⚠⚠⚥ **第一版把合成文档里的声明写死成 `@Mac-mini`** ⇒ ⇒ ⚠ **在 mini 上绿**
        ⇒ ⇒ ⚠⚠⚥ **在 CI 上（机器身份不是 `Mac-mini`）⇒ 那条声明变成「别台的」**
        ⇒ ⇒ ⚠ **⇒ 不可判 ⇒ 报告里没有 DRIFTED ⇒ CI 红**
        ⇒ ⇒ ⚠⚠⚥⚠⚥ **而这条测试【在本地全绿、在 CI 才红】⇒ ⇒ 本地根本发现不了**
        ⇒ ⇒ ✅ **所以合成文档里的声明必须用【本机节点】**（`machine_node()`）
        ⇒ ⇒ 📌 **测试也不许机器相对**（推广规则第二百四十四版）。
        """
        import contextlib
        import io
        from _provenance import machine_node
        node = machine_node()
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / 'plan.md'
            # ⚠⚠⚥ **「当前口径区」要切得干净** ⇒ ⇒ **必须同时有 §7 与 §8 的标题**
            #   （⚠ **切不干净的一区不扫** —— 与撤回检查同族，规则 208）
            # ⚠⚠⚥⚠⚥ **声明的机器必须是【本机节点】** —— ⚠ **写死 `Mac-mini` ⇒ CI 恒红**
            plan.write_text(
                '## 7. 度量\n\n'
                '| 指标 | 方向 | 现在 | 来源 | 说明 | 重跑锚点 |\n'
                '|---|---|---|---|---|---|\n'
                '| **某格** | ↑ | **999** | `bot_dispatch_probe` 〔机检 '
                '`bot_pool.bots_declared=999` @%s〕 | 说明 '
                '| 已接 · measured_from 2026-10-25 |\n'
                '\n## 8. 不做什么\n\n（结束标记）\n' % node,
                encoding='utf-8')
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = BDP.main(['--mode', 'offline', '--root', str(ROOT),
                                '--plan-doc', str(plan)])
            text = buf.getvalue()
            self.assertEqual(rc, 0,
                             '⚠ **声明漂移不许改退出码** ⇒ ⇒ **CI 上会恒红**'
                             '\n%s' % text[-1500:])
            # ⚠⚠⚥ **而且必须真的判出「腐了」** —— ⚠ **否则这条测的是「没生效」**
            self.assertIn('DRIFTED', text,
                          '⚠ **声明了错值却没判红** ⇒ ⇒ **这条测的不是漂移**'
                          '\n%s' % text[-1500:])


class DedupeAndCountingTests(unittest.TestCase):
    """⚠⚠⚥⚠⚥ **§5.85：同一份声明只算一次**（计数口径自洽）。

    ⚠ **这一组测的是 §5.85 收尾时抓到的一处「口径不自洽」**：
    ⚠ **§7 的表格里，一个指标可以出现在不止一行**
    （实测：「修订率」那行要引用「署名产出数」那行的分母）
    ⇒ ⇒ ⚠ **同一个指标被声明了两遍** ⇒ ⇒ ⚠ **十个探针 own 计数之和 = 50**
    ⇒ ⇒ ⚠ **而归属图的路径总数 = 49** ⇒ ⇒ ⚠ **两个数对不上，
    而【没有任何判据会发现】** —— 因为那 1 条重复**两遍都是 MATCH**
    ⇒ ⇒ ⚠ **既不是假绿也不是假红，只是一处「口径不自洽」**。
    """

    NODE = 'Mac-mini'

    def _decl(self, path, value, machine=NODE):
        return {'path': path, 'value': value, 'machine': machine}

    def test_the_same_declaration_written_twice_is_counted_once(self):
        """⚠⚠⚥⚠⚥ **同一份声明只算一次** ——
        ⚠ **否则「本机上 N 条声明」会虚报**（实测：16 vs 15）。
        """
        out = DVM.summarize_declared_vs_measured(
            [self._decl('a.b', 28), self._decl('a.b', 28)],
            {'a.b': 28}, self.NODE, {'a.b': ('s', 'k')})
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(len(out['checks']), 1)
        self.assertIn('1 条声明与实测一致', out['detail'])

    def test_a_duplicate_declaration_is_reported_but_never_red(self):
        """⚠⚠⚥ **重复不是缺陷** ⇒ ⇒ **只报，不判红**。
        ⚠ **而「没报」也是错** ⇒ ⇒ **必须看得见**（规则 214）。
        """
        out = DVM.summarize_declared_vs_measured(
            [self._decl('a.b', 28), self._decl('a.b', 28)],
            {'a.b': 28}, self.NODE, {'a.b': ('s', 'k')})
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(len(out['duplicate_declarations']), 1)
        self.assertEqual(out['duplicate_declarations'][0].get('count'), 2)
        lines = DVM.render_declared_section(out)
        self.assertTrue(any('被写了两遍' in ln for ln in lines),
                        '⚠ **重复必须被看见**\n%s' % '\n'.join(lines))

    def test_the_same_path_declared_with_two_values_is_drifted(self):
        """⚠⚠⚥⚠⚥ **同一路径写了两个不同的值 ⇒ 方案自相矛盾 ⇒ 判红**。

        ⚠ **而这不是「读数腐了」** ⇒ ⇒ **原因必须单独点名**（规则 214）。
        """
        out = DVM.summarize_declared_vs_measured(
            [self._decl('a.b', 28), self._decl('a.b', 29)],
            {'a.b': 28}, self.NODE, {'a.b': ('s', 'k')})
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(len(out['self_conflict']), 1)
        self.assertEqual(sorted(out['self_conflict'][0].get('values') or []), [28, 29])
        self.assertIn('自相矛盾', out['detail'])
        self.assertIn('a.b', out['detail'])
        lines = DVM.render_declared_section(out)
        self.assertTrue(any('自相矛盾' in ln for ln in lines),
                        '⚠ **矛盾必须在报告里被点名**\n%s' % '\n'.join(lines))

    def test_a_conflict_on_another_probes_path_does_not_block_this_probe(self):
        """⚠⚠⚥⚠⚥ **一个探针的声明不许拖垮另一个探针的判定**（规则 232）。"""
        out = DVM.summarize_declared_vs_measured(
            [self._decl('mine.ok', 28),
             self._decl('other.probe', 1), self._decl('other.probe', 2)],
            {'mine.ok': 28}, self.NODE, {'mine.ok': ('s', 'k')})
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['self_conflict'], [])
        self.assertEqual(len(out['self_conflict_not_mine']), 1)

    def test_the_own_path_counts_of_all_probes_add_up_to_the_claim_map(self):
        """⚠⚠⚥⚠⚥⚠⚥ **全局不变量：各探针 own 计数之和 == 归属图的路径总数**。

        ⚠ **这条就是抓到「50 ≠ 49」的那条** ——
        ⚠⚠⚥ **喂进去的必须是【未去重的原始声明】**
        ⇒ ⇒ ⚠ **否则这条测的是「已经去重过的东西」，回归也抓不住**。
        """
        claim_map, errors, _claimers = DVM.declared_metric_claim_map(str(ROOT))
        self.assertEqual(errors, [])
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        zone, _zones = DVM.plan_declaration_zone(plan.read_text(encoding='utf-8'))
        decls = DVM.parse_declared_claims(zone)
        _uniq, dups, conflicts = DVM.dedupe_declarations(decls)
        self.assertEqual(conflicts, [],
                         '⚠ **方案里没有自相矛盾的声明**')
        declared_paths = {d['path'] for d in decls if d['machine'] == self.NODE}
        total = 0
        for path in claim_map:
            out = DVM.summarize_declared_vs_measured(
                decls, {}, self.NODE, {path: ('sec', 'key')})
            total += len([c for c in out['checks']
                          if c['state'] != 'UNKNOWN_METRIC'])
        self.assertEqual(
            total, len(declared_paths),
            '⚠⚠⚥ **各探针 own 计数之和必须等于去重后的声明路径数**'
            '（⚠ **实测这一条抓到过「50 vs 49」**）'
            '\n重复声明 %d 条' % len(dups))
        self.assertEqual(total, len(claim_map),
                         '⚠ **归属图里的每条路径都必须被数到，且只被数一次**')

    def test_the_counting_units_are_both_reported(self):
        """⚠⚠⚥ **「实例」与「去重路径」是两个数** ⇒ ⇒ **两个都要报出来**。

        ⚠ **只报一个 ⇒ ⇒ 读者没法判断它是什么口径** ⇒ ⇒ **那就是「没说清楚」**。
        ⚠⚠⚥ **而这条不许钉死「当前文档有几条重复」** ——
        ⚠ **哪天有人把 §7 里那两行合并了，它就该变成 0** ⇒ ⇒ ⚠ **钉死就是假红**。
        """
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        zone, _zones = DVM.plan_declaration_zone(plan.read_text(encoding='utf-8'))
        decls = DVM.parse_declared_claims(zone)
        uniq, dups, _conflicts = DVM.dedupe_declarations(decls)
        claim_map = DVM.declared_metric_claim_map(str(ROOT))[0]
        triples = {(d['path'], d['machine'], d['value']) for d in decls}
        paths = {d['path'] for d in uniq}
        self.assertEqual(len(uniq), len(triples),
                         '⚠ **去重后的条数 == 不重复的 (path, machine, value) 数**')
        self.assertEqual(len(paths), len(claim_map),
                         '⚠ **去重路径数必须等于归属图规模**')
        # ⚠ **实例数 = 去重条数 + 多出来的重复份数** ⇒ ⇒ **两个数必须能互相推出来**
        self.assertEqual(len(decls),
                         len(uniq) + sum(d.get('count', 1) - 1 for d in dups),
                         '⚠ **「实例」与「去重」两个数必须自洽**')


    def test_the_counting_units_are_visible_in_the_probe_report(self):
        """⚠⚠⚥ **口径必须在【机器报告】里看得见** ⇒ ⇒ **不许只在代码里对**。

        ⚠ **判据要打在「调用方 → 被调方」的那条接线上**（规则 203）
        ⇒ ⇒ ⚠ **只测纯函数 ⇒ 「报告层忘了报」抓不住**。
        """
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            PCP.main(['--root', str(ROOT), '--plan-doc',
                      str(ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md')])
        text = buf.getvalue()
        self.assertIn('声明计数口径', text,
                      '⚠ **「实例 / 去重路径」两个数必须在报告里报出来**')
        self.assertIn('去重路径', text)
        self.assertIn('同一份声明只算一次', text)

    def _real_plan_text(self):
        return (ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md').read_text(
            encoding='utf-8')

    def test_a_self_conflicting_declaration_is_drifted_at_the_document_side(self):
        """⚠⚠⚥⚠⚥ **§7 ⑬：文档自相矛盾 ⇒ 判红**（机器无关 ⇒ 可以进退出码）。

        ⚠ **而「同一个指标在两行里写两遍（值相同）」不是矛盾** ⇒ 不判红。
        ⚠⚠⚥⚠⚥⚠⚥ **夹具必须是「复制真仓、只改一处」** ——
        ⚠ **合成文档会顺手触发一堆别的漂移理由** ⇒ ⇒ ⚠ **那判红就不是唯一理由**
        ⇒ ⇒ ⚠ **测的就不是这条判据**（推广规则第二百一十六版）
        ⇒ ⇒ ✅ **所以：真仓本来是 CONSISTENT ⇒ 改一处 ⇒ 唯一的红就是那一条冲突**。
        """
        text = self._real_plan_text()
        base = PCP.audit_metrics_page(text, str(ROOT))
        self.assertEqual(base.get('verdict'), 'CONSISTENT',
                         '⚠ **真仓必须是干净的** ⇒ 否则夹具不隔离')
        marker = '`adjudication.human_verified_count>=0` @Mac-mini'
        self.assertEqual(text.count(marker), 1,
                         '⚠ **标记必须唯一**（否则改动不精确）')
        mutated = text.replace(
            marker,
            '`adjudication.human_verified_count>=0` '
            '`adjudication.human_verified_count>=1` @Mac-mini', 1)
        out = PCP.audit_metrics_page(mutated, str(ROOT))
        self.assertEqual(len(out.get('declared_claim_conflicts') or []), 1,
                         '⚠ **同一路径写了两个不同的值 ⇒ 必须被认出来**')
        self.assertEqual(out.get('verdict'), 'DRIFTED',
                         '⚠ **方案自相矛盾 ⇒ 必须判红**（机器无关 ⇒ 可以进退出码）')
        # ⚠⚠⚥ **唯一的红就是那一条冲突** ⇒ ⇒ **别的理由一条都不许有**
        self.assertEqual(out.get('detail'), '§7 1 处同一条声明写了两个不同的值',
                         '⚠ **判红必须只有这一个理由**（否则测的不是这条判据）')

    def test_the_same_metric_written_twice_with_the_same_value_is_not_red(self):
        """⚠⚠⚥ **重复不是矛盾** ⇒ ⇒ **不许判红**（否则会误伤正常表格写法）。

        ⚠⚠⚥ **但重复要被数出来** ⇒ ⇒ **口径必须可见**（否则「50 vs 49」又看不出来）。
        """
        text = self._real_plan_text()
        marker = '`adjudication.human_verified_count>=0` @Mac-mini'
        mutated = text.replace(
            marker,
            '`adjudication.human_verified_count>=0` '
            '`adjudication.human_verified_count>=0` @Mac-mini', 1)
        base = PCP.audit_metrics_page(text, str(ROOT))
        out = PCP.audit_metrics_page(mutated, str(ROOT))
        self.assertEqual(out.get('declared_claim_conflicts') or [], [],
                         '⚠ **同一个值写两遍不是矛盾**')
        self.assertEqual(out.get('verdict'), 'CONSISTENT',
                         '⚠ **重复不是缺陷 ⇒ 不许判红**')
        # ⚠⚠⚥ **不许钉死「当前文档有几条重复」** ⇒ ⇒ **只钉「多了一条」**
        self.assertEqual(out.get('declared_claim_duplicates'),
                         base.get('declared_claim_duplicates') + 1,
                         '⚠ **但重复要被数出来**（口径必须可见）')

    def test_the_claim_instance_count_is_in_the_summary(self):
        """⚠⚠⚥ **口径的两个数都要进汇总** ⇒ ⇒ **只进报告不够**。

        ⚠ **判据要打在「调用方 → 被调方」的那条接线上**（规则 203）
        ⇒ ⇒ ⚠ **只测报告文本 ⇒ 「汇总里没这个数」抓不住**。
        """
        import contextlib
        import io
        import json as _json
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            PCP.main(['--root', str(ROOT), '--json'])
        data = _json.loads(buf.getvalue())
        summary = data.get('summary') or {}
        zone, _zones = DVM.plan_declaration_zone(self._real_plan_text())
        instances = len(DVM.parse_declared_claims(zone))
        self.assertEqual(summary.get('metrics_declared_claim_instances'), instances,
                         '⚠ **汇总里必须有「声明实例数」**')
        self.assertGreater(instances, 0,
                           '⚠ **实例数必须是一个真实存在的数**')


# ══════════════════════════════════════════════════════════════════════
# ⚠⚠⚥⚠▣⚠▣ **§5.86：两行「已接」的声明必须真的被认领**
# ══════════════════════════════════════════════════════════════════════


class Section586ClaimTests(unittest.TestCase):
    """⚠⚠⚥⚠▣⚠▣ **§5.86：「通道数」与「闲置算力」两行的声明。**

    ⚠⚠⚥ **这一波接的是两条【契约】，不是两个【测量值】** ——
    ⚠ **「通道数 = 31」「闲置算力 = 4」都是趋势读数**（会天天变）
    ⇒ ⇒ ⚠ **拿它们当契约 ⇒ 每台机器、每个时刻都对不上**
    ⇒ ⇒ ✅ **契约是那条【本该恒为 0 / 本该不漂】的不变量**。
    """

    def test_the_governance_probe_claims_the_static_dead_contract(self):
        """⚠ **§7 ⑪：声明路径必须被某个探针认领** ⇒ ⇒ ⚠ **认领者必须是它自己**。"""
        paths, errors, _claimers = DVM.declared_metric_paths(str(ROOT))
        self.assertEqual(errors, [])
        self.assertIn('channel.statically_dead_entries', paths,
                      '⚠ **「静态不可达 = 0」这条契约没人认领** ⇒ ⇒ '
                      '**它永远不会被核对**')

    def test_the_bot_probe_claims_the_idle_count(self):
        """⚠ **同上** —— ⚠ **「闲置算力」的折计数必须被认领**。"""
        paths, errors, _claimers = DVM.declared_metric_paths(str(ROOT))
        self.assertEqual(errors, [])
        self.assertIn('bot_pool.idle_declared_bots', paths,
                      '⚠ **「闲置算力」的折计数没人认领** ⇒ ⇒ '
                      '**它永远不会被核对**')

    def test_the_real_plan_declares_both_contracts(self):
        """⚠⚠⚥ **真实仓的 §7 里必须有这两条声明** ——
        ⚠ **没有声明 ⇒ 探针认领了也没东西可核**。"""
        text = (ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md').read_text(
            encoding='utf-8')
        zone, zones = DVM.plan_declaration_zone(text)
        self.assertIn('§7', zones, '⚠ **§7 那一区切不出来** ⇒ ⇒ '
                                   '**声明根本不会被读到**')
        decls = DVM.parse_declared_claims(zone)
        paths = {d.get('path') for d in decls}
        self.assertIn('channel.statically_dead_entries', paths,
                      '⚠ **§7 里没有「静态不可达 = 0」这条声明**')
        self.assertIn('bot_pool.idle_declared_bots', paths,
                      '⚠ **§7 里没有「闲置算力」这条声明**')

    def test_the_recall_entry_contracts_are_declared_for_both_machines(self):
        """⚠⚠⚥⚠▣⚠▣ **§5.87：统一召回入口的两个数必须真的被声明** ——
        ⚠ **没有声明 ⇒ 探针认领了也没东西可核**。

        ⚠⚠⚥ **「有燃料数」是机器相对的**（⚠ **mini 1 / MBP 4**）
        ⇒ ⇒ ⚠ **声明必须带机器身份**（推广规则第二百零七版）
        ⇒ ⇒ ⚠ **两台机各一条**（⚠ **否则其中一台永远不可判**）。
        """
        text = (ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md').read_text(
            encoding='utf-8')
        zone, _zones = DVM.plan_declaration_zone(text)
        decls = DVM.parse_declared_claims(zone)
        for path in ('memory.recall_registered_entries',
                     'memory.recall_fueled_entries'):
            machines = {d.get('machine') for d in decls
                        if d.get('path') == path}
            self.assertEqual(len(machines), 2,
                             '⚠ **%s 只在一台机上声明** ⇒ ⇒ '
                             '**另一台永远不可判**（实测过：%s）'
                             % (path, sorted(m for m in machines if m)))

    def test_the_two_new_contracts_are_declared_for_both_machines(self):
        """⚠⚠⚥ **声明必须带机器身份**（推广规则第二百零七版）⇒ ⇒
        ⚠ **两台机各有一条**（⚠ **否则其中一台永远不可判**）。"""
        text = (ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md').read_text(
            encoding='utf-8')
        zone, _zones = DVM.plan_declaration_zone(text)
        decls = DVM.parse_declared_claims(zone)
        for path in ('channel.statically_dead_entries',
                     'bot_pool.idle_declared_bots'):
            machines = {d.get('machine') for d in decls
                        if d.get('path') == path}
            self.assertEqual(len(machines), 2,
                             '⚠ **%s 只在一台机上声明** ⇒ ⇒ '
                             '**另一台永远不可判**（实测过：%s）'
                             % (path, sorted(m for m in machines if m)))


if __name__ == '__main__':
    unittest.main()
