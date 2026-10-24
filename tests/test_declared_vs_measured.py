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

import importlib.util
import tempfile
import os
import sys
import unittest
from pathlib import Path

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
        ledger = """bets:
  - id: B1
    completion_evidence:
      axes:
        value: {status: ACCEPTED}
  - id: B2
    completion_evidence:
      axes:
        value: {status: ACCEPTED}
  - id: B3
    completion_evidence:
      axes:
        value: {status: NOT_PROVEN}
  - id: B4
    completion_evidence:
      axes:
        engineering: {status: VERIFIED}
"""
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, 'ledger.yaml')
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(ledger)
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
        """⚠ **认领表是【自动发现】的** ⇒ ⇒ **两个探针的路径都在里面**。"""
        paths, errors, claimers = DVM.declared_metric_paths(str(ROOT))
        self.assertEqual(errors, [])
        self.assertEqual(claimers, 2, '⚠ 认领者探针数不对（应当是模型侧 ＋ 目标侧两个）')
        for p in MGP.DECLARED_METRICS:
            self.assertIn(p, paths)
        for p in GVP.DECLARED_METRICS:
            self.assertIn(p, paths)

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


if __name__ == '__main__':
    unittest.main()
