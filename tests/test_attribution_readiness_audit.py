#!/usr/bin/env python3
"""**「归因链就绪」体检的合同测试**（§5.172）—— hermetic（⚠ 不碰真机 · 不碰网络）

⚠⚠⚥⚠▣ **为什么必须是 hermetic** ——
⚠ **CI 上的真闸就是这份合同测试** ⇒ ⇒ **它在两台机上必须给出同一个结论**
⇒ ⇒ **所以一切读数都从【夹具】来**（⚠ 夹具自带假账本 ＋ 假观测 ＋ 假采集目录）

⚠⚠⚥⚠▣ **⚠ §5.172 的靶心（这几条是本波真正要钉住的）** ——
⚠ ① **「落了产物」≠「产物里有那味原料」** ⇒ ⇒ **⇒ 观测产物里没有声明面这件事，
   必须被这份判据【看得见】**（⚠ §5.171 那份产物只有退出码 ＋ 人读文本）
⚠ ② **⚠ 采集目录整个不在 ⇒ ⇒ 那是【采集缺失】不是【形态不可判】** ⇒ ⇒ **两种理由不许折**
⚠ ③ **⚠ 缺哪几个探针必须逐个点名**（⚠ §5.108 的老规矩：洞不许藏在角落）
⚠ ④ **⚠「天花板」是【上限】不是【实际可归因数】** ⇒ ⇒ **不许把它说成「能归因几条」**
⚠ ⑤ **⚠ 没有红面 ⇒ ⇒ 分母是 0 ⇒ ⇒ 不可判**（⚠ 不许折成「全部可归因」⇒ ⇒ 不许折成 READY）
⚠ ⑥ **⚠ 探针清单从实物推导** ⇒ ⇒ **⇒ 临时仓里放几个探针 ⇒ ⇒ 「该有几个」就是几个**

⚠⚠⚥⚠▣ **夹具的形状必须像它要抓的那个形状** ——
⚠ ⚠ 假账本是 `docs/GATE-BASELINE.json`（⚠ 活表口径 `探针::旗标`）
⚠ ⚠ 假观测是 `opt_in_faces.py --json` 的产物（⚠ `results` 列表）
⚠ ⚠ 假采集目录里**每探针一份 `<探针名>.py.json`**（⚠ **这正是 §5.172 那份采集产物的形状**）
⇒ ⇒ **判据【原样】跑**（⚠ 不许改判据的常量来迁就夹具）
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))

import attribution_readiness_audit as ARA  # noqa: E402
import red_attribution_audit as RAA  # noqa: E402


def _write(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(payload, fh, ensure_ascii=False)


def _semantics():
    """⚠ **活表**（⚠ 键口径 `探针::旗标`）。"""
    return {
        'demo_probe::--fail-on-declaration-drift': {
            'red_codes': [3], 'non_red_codes': [0, 1], 'state': 'DERIVED',
            'probe_sha256': 'sha-demo'},
        'demo_probe::--fail-on-other': {
            'red_codes': [4], 'non_red_codes': [0, 1], 'state': 'DERIVED',
            'probe_sha256': 'sha-demo'},
        'quiet_probe::--fail-on-declaration-drift': {
            'red_codes': [5], 'non_red_codes': [0, 1], 'state': 'DERIVED',
            'probe_sha256': 'sha-quiet'},
        'third_probe::--fail-on-declaration-drift': {
            'red_codes': [6], 'non_red_codes': [0, 1], 'state': 'DERIVED',
            'probe_sha256': 'sha-third'},
    }


def _observations():
    """⚠ **假观测**（⚠ 形状 = `opt_in_faces.py --json` 的产物）。"""
    return {'machine': 'demo-machine',
            'provenance': {'measured_from': '2026-11-02T00:00:00Z',
                           'machine_node': 'demo-machine'},
            'results': [
                {'probe': 'demo_probe.py', 'args': ['--fail-on-declaration-drift'],
                 'exit_code': 3, 'ran': True},
                {'probe': 'demo_probe.py', 'args': ['--fail-on-other'],
                 'exit_code': 4, 'ran': True},
                {'probe': 'quiet_probe.py', 'args': ['--fail-on-declaration-drift'],
                 'exit_code': 5, 'ran': True},
                {'probe': 'third_probe.py', 'args': ['--fail-on-declaration-drift'],
                 'exit_code': 6, 'ran': True},
            ]}


def _body(checks):
    """⚠ **探针自己产的那份声明面**（⚠ 形状 = 探针 JSON 的 `declared_vs_measured`）。"""
    return {'declared_vs_measured': {'verdict': 'CONSISTENT', 'checks': checks}}


MISMATCHED = [{'path': 'demo.one', 'state': 'MISMATCH', 'declared': 0, 'measured': 1}]
MATCHED = [{'path': 'demo.one', 'state': 'MATCH', 'declared': 1, 'measured': 1}]


class Base(unittest.TestCase):
    """⚠ **夹具基类**。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='wa172-readiness-')
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = os.path.join(self.tmp, 'repo')
        _write(os.path.join(self.root, 'docs', 'GATE-BASELINE.json'),
               {'schema': 1, 'declared_at': '2026-11-02T00:00:00Z',
                'semantics': _semantics(), 'observed': {}, 'accepted_red': {}})
        # ⚠ **探针清单从实物推导** ⇒ ⇒ 临时仓里放三个 ⇒ ⇒ 「该有三个」
        for name in ('demo_probe', 'quiet_probe', 'third_probe'):
            path = os.path.join(self.root, 'scripts', '%s.py' % name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write('# probe\n')
        self.obs = os.path.join(self.tmp, 'obs.json')
        _write(self.obs, _observations())
        self.collect = os.path.join(self.tmp, 'collect')
        self._collect({'demo_probe': MISMATCHED, 'quiet_probe': MATCHED,
                       'third_probe': MATCHED})

    def _collect(self, checks_by_probe, name='collect'):
        """⚠ **造一个采集目录**（⚠ 形状 = §5.172 那份采集产物）。

        ⚠⚠⚥ **⚠ 形状不许凑** —— ⚠ `payload` 必须是【探针自己那份 JSON】
          （⚠ 里面有 `declared_vs_measured`）⇒ ⇒ **不是那几条 checks 本身**
        """
        d = os.path.join(self.tmp, name)
        for probe, checks in checks_by_probe.items():
            if checks is None:
                continue
            _write(os.path.join(d, '%s.py.json' % probe),
                   {'argv': ['python', 'scripts/%s.py' % probe, '--json'],
                    'returncode': 0, 'payload': _body(checks)})
        return d

    def audit(self, **kwargs):
        """⚠ **原样跑判据**（⚠ 不许改判据的常量来迁就夹具）。"""
        params = {'root': self.root, 'observations': self.obs,
                  'collect_dir': self.collect, 'obs_dir': self.tmp,
                  'collect_root': self.tmp, 'now': '2026-11-02T01:00:00Z'}
        params.update(kwargs)
        return ARA.audit(**params)


class TestInputFace(Base):
    """⚠ **面 ① 输入面** —— ⚠ **两半输入各自在不在**（⚠ 不许折）。"""

    def test_both_inputs_present(self):
        data = self.audit()
        self.assertEqual(data['faces']['inputs']['state'], ARA.PRESENT)

    def test_missing_observations_is_reported_not_folded(self):
        """⚠⚠⚥ **观测读不到 ⇒ ⇒ 报「读不到」**（⚠ 不许折成「跑得通」）。"""
        data = self.audit(observations=None)
        self.assertEqual(data['faces']['inputs']['state'], ARA.MISSING)
        self.assertNotEqual(data['verdict'], ARA.READY)

    def test_unreadable_observations_is_unjudgeable_not_missing(self):
        """⚠⚠⚥ **「读不到」与「没有」是两件事**（⚠ §5.60）。"""
        bad = os.path.join(self.tmp, 'bad.json')
        with open(bad, 'w', encoding='utf-8') as fh:
            fh.write('这不是 JSON')
        data = self.audit(observations=bad)
        self.assertEqual(data['faces']['inputs']['state'], ARA.UNREADABLE)
        self.assertEqual(data['verdict'], ARA.UNJUDGEABLE)

    def test_missing_collect_dir_is_reported(self):
        data = self.audit(collect_dir=os.path.join(self.tmp, 'nope'))
        self.assertEqual(data['faces']['inputs']['state'], ARA.MISSING)
        self.assertFalse(data['faces']['inputs']['collect_present'])

    def test_the_two_halves_are_reported_separately(self):
        """⚠⚠⚥ **一半缺了不许把另一半也折掉**（⚠ 原因要分开写）。"""
        data = self.audit(observations=None)
        inputs = data['faces']['inputs']
        self.assertIsNone(inputs['observations'])
        self.assertTrue(inputs['collect_present'])


class TestCollectionFace(Base):
    """⚠ **面 ② 采集完整面** —— ⚠ **缺哪几个必须逐个点名**。"""

    def test_expected_probes_come_from_the_physical_scripts(self):
        """⚠⚠⚥ **「该有几个」是从实物推导的**（⚠ 不许手写一份清单）。"""
        data = self.audit()
        self.assertEqual(data['faces']['collection']['expected'],
                         ['demo_probe', 'quiet_probe', 'third_probe'])

    def test_complete_collection(self):
        data = self.audit()
        collection = data['faces']['collection']
        self.assertEqual(collection['state'], ARA.COMPLETE)
        self.assertEqual(collection['missing'], [])
        self.assertEqual(collection['misshaped'], [])

    def test_missing_probe_is_named_one_by_one(self):
        """⚠⚠⚥ **缺哪几个要逐个点名**（⚠ 洞不许藏在角落）。"""
        d = self._collect({'demo_probe': MISMATCHED, 'quiet_probe': MATCHED},
                          name='collect2')
        data = self.audit(collect_dir=d)
        collection = data['faces']['collection']
        self.assertEqual(collection['state'], ARA.PARTIAL)
        self.assertEqual(collection['missing'], ['third_probe'])

    def test_misshaped_collect_is_named(self):
        """⚠⚠⚥ **采到了空气也是缺**（⚠ 那份里没有声明面）。"""
        d = os.path.join(self.tmp, 'collect')
        _write(os.path.join(d, 'quiet_probe.py.json'),
               {'argv': ['x'], 'returncode': 0, 'payload': {'nothing': True}})
        data = self.audit()
        collection = data['faces']['collection']
        self.assertEqual(collection['state'], ARA.PARTIAL)
        self.assertEqual(collection['misshaped'], ['quiet_probe'])

    def test_empty_collect_dir_is_not_complete(self):
        """⚠⚠⚥ **目录在、但一份都没有 ⇒ ⇒ 那是 EMPTY**（⚠ 不许折成 COMPLETE）。"""
        empty = os.path.join(self.tmp, 'empty')
        os.makedirs(empty, exist_ok=True)
        data = self.audit(collect_dir=empty)
        self.assertEqual(data['faces']['collection']['state'], ARA.EMPTY)
        self.assertNotEqual(data['verdict'], ARA.READY)

    def test_absent_collect_dir_is_unjudgeable(self):
        data = self.audit(collect_dir=os.path.join(self.tmp, 'nope'))
        self.assertEqual(data['faces']['collection']['state'], ARA.UNJUDGEABLE)

    def test_extra_probe_is_named(self):
        """⚠ **多出来的那个也要点名**（⚠ 探针清单已经变了 ⇒ ⇒ 形状腐）。"""
        d = os.path.join(self.tmp, 'collect')
        _write(os.path.join(d, 'ghost_probe.py.json'),
               {'argv': ['x'], 'returncode': 0, 'payload': _body(MATCHED)})
        data = self.audit()
        self.assertEqual(data['faces']['collection']['extra'], ['ghost_probe'])


class TestReachabilityFace(Base):
    """⚠ **面 ③ 可达面** —— ⚠ **天花板是【上限】**。"""

    def test_ceiling_counts_only_declaration_drift_faces(self):
        """⚠⚠⚥ **非声明漂移面不算天花板**（⚠ 形态逐面而异）。"""
        data = self.audit()
        reach = data['faces']['reachability']
        # ⚠ 四条红面：demo::drift · demo::other · quiet::drift · third::drift
        self.assertEqual(reach['red_faces'], 4)
        # ⚠ 只有三条是声明漂移面 ⇒ ⇒ 天花板 3（⚠ 采到了三个探针）
        self.assertEqual(reach['ceiling'], 3)

    def test_ceiling_is_labelled_as_an_upper_bound(self):
        """⚠⚠⚥ **天花板不许被说成「实际可归因数」**。"""
        data = self.audit()
        self.assertTrue(data['faces']['reachability']['ceiling_is_upper_bound'])

    def test_missing_probe_lowers_the_ceiling(self):
        """⚠⚠⚥ **采不到 ⇒ ⇒ 那个探针的红面够不着**（⚠ 采集侧少了一个）。"""
        self._collect({'demo_probe': MISMATCHED, 'third_probe': MATCHED},
                      name='collect2')
        data = self.audit(collect_dir=os.path.join(self.tmp, 'collect2'))
        reach = data['faces']['reachability']
        self.assertEqual(reach['ceiling'], 2)
        self.assertEqual(reach['state'], ARA.CAPPED)

    def test_no_red_faces_is_not_reachable(self):
        """⚠⚠⚥ **没有红面 ⇒ ⇒ 分母是 0 ⇒ ⇒ 不可判**（⚠ 不许折成「全部可归因」）。"""
        obs = os.path.join(self.tmp, 'obs_green.json')
        _write(obs, {'machine': 'demo-machine', 'results': [
            {'probe': 'demo_probe.py', 'args': ['--fail-on-declaration-drift'],
             'exit_code': 0, 'ran': True}]})
        data = self.audit(observations=obs)
        self.assertEqual(data['faces']['reachability']['state'], ARA.NO_REDS)
        self.assertNotEqual(data['verdict'], ARA.READY)

    def test_red_count_matches_the_unique_source(self):
        """⚠⚠⚥ **唯一实现不许复制** ⇒ ⇒ 红面数必须与真源一致。"""
        import gate_semantics_audit as GSA
        data = self.audit()
        ledger, _ = GSA.read_baseline(self.root)
        payload, _ = GSA.read_observed(self.obs)
        calls = GSA.observed_calls(payload)
        expected = GSA.accepted_red_calls(ledger['semantics'], calls)
        self.assertEqual(data['faces']['reachability']['red_faces'], len(expected))


class TestGapFace(Base):
    """⚠ **面 ④ 缺口面** —— ⚠ **缺口归谁**（⚠ 两种不许折）。"""

    def test_shape_gap_and_collection_gap_are_separated(self):
        """⚠⚠⚥ **采集缺失 与 形态不可判 是两件事**（⚠ 责任方不一样）。"""
        self._collect({'demo_probe': MISMATCHED}, name='collect2')
        data = self.audit(collect_dir=os.path.join(self.tmp, 'collect2'))
        gaps = data['faces']['gaps']
        self.assertEqual(gaps['by_collection'], 2)   # quiet::drift · third::drift
        self.assertEqual(gaps['by_shape'], 1)        # demo::other
        self.assertEqual(gaps['state'], ARA.BOTH)

    def test_every_gap_row_carries_a_reason(self):
        """⚠⚠⚥ **每条缺口都要说清为什么**（⚠ 不许只给一个数）。"""
        data = self.audit()
        gaps = data['faces']['gaps']
        self.assertTrue(gaps['rows'])
        for row in gaps['rows']:
            self.assertTrue(row['reason'].strip(),
                            '⚠ %s 没有理由' % row.get('face'))

    def test_gap_reasons_come_from_the_attribution_judgment(self):
        """⚠⚠⚥ **理由引那条判据 ⇒ ⇒ 不另写一份**。"""
        d = self._collect({'demo_probe': MISMATCHED}, name='collect2')
        data = self.audit(collect_dir=d)
        by_face = dict((row['face'], row['reason'])
                       for row in data['faces']['gaps']['rows'])
        self.assertEqual(by_face['demo_probe::--fail-on-other'],
                         RAA.REASON_NOT_DRIFT_FACE)
        self.assertEqual(by_face['quiet_probe::--fail-on-declaration-drift'],
                         RAA.REASON_NO_COLLECT)

    def test_no_gap_means_none(self):
        """⚠ **没有缺口 ⇒ ⇒ 那一面是 NONE**（⚠ 不许折成 PARTIAL）。"""
        obs = os.path.join(self.tmp, 'obs_one.json')
        _write(obs, {'machine': 'demo-machine', 'results': [
            {'probe': 'demo_probe.py', 'args': ['--fail-on-declaration-drift'],
             'exit_code': 3, 'ran': True}]})
        data = self.audit(observations=obs)
        self.assertEqual(data['faces']['gaps']['state'], ARA.NONE)
        self.assertEqual(data['faces']['reachability']['state'], ARA.REACHABLE)
        self.assertEqual(data['verdict'], ARA.READY)


class TestVerdict(Base):
    """⚠ **裁决** —— ⚠ **四态不许折**。"""

    def test_ready_when_everything_is_in_place(self):
        obs = os.path.join(self.tmp, 'obs_one.json')
        _write(obs, {'machine': 'demo-machine', 'results': [
            {'probe': 'demo_probe.py', 'args': ['--fail-on-declaration-drift'],
             'exit_code': 3, 'ran': True}]})
        data = self.audit(observations=obs)
        self.assertEqual(data['verdict'], ARA.READY)

    def test_blocked_when_the_collect_dir_is_missing(self):
        data = self.audit(collect_dir=os.path.join(self.tmp, 'nope'))
        self.assertEqual(data['verdict'], ARA.BLOCKED)

    def test_partial_when_the_collection_has_holes(self):
        self._collect({'demo_probe': MISMATCHED}, name='collect2')
        data = self.audit(collect_dir=os.path.join(self.tmp, 'collect2'))
        self.assertEqual(data['verdict'], ARA.PARTIAL)

    def test_unjudgeable_when_the_observation_is_unreadable(self):
        bad = os.path.join(self.tmp, 'bad.json')
        with open(bad, 'w', encoding='utf-8') as fh:
            fh.write('这不是 JSON')
        data = self.audit(observations=bad)
        self.assertEqual(data['verdict'], ARA.UNJUDGEABLE)

    def test_unreadable_baseline_is_unjudgeable(self):
        """⚠⚠⚥ **基线读不到 ⇒ ⇒ 「今天有几条红」不可判**（⚠ 不许折成「没有红」）。"""
        with open(os.path.join(self.root, 'docs', 'GATE-BASELINE.json'),
                  'w', encoding='utf-8') as fh:
            fh.write('这不是 JSON')
        data = self.audit()
        self.assertEqual(data['verdict'], ARA.UNJUDGEABLE)
        self.assertIn('BASELINE_UNREADABLE', data['conditions'])

    def test_conditions_are_not_folded_into_one(self):
        """⚠⚠⚥ **多个毛病不许折成一个**（⚠ 全部列出来）。"""
        data = self.audit(collect_dir=os.path.join(self.tmp, 'nope'))
        self.assertIn('INPUT_MISSING', data['conditions'])
        self.assertIn('COLLECT_DIR_MISSING', data['conditions'])


class TestRender(Base):
    """⚠ **人读的那一份**。"""

    def test_render_lists_four_faces(self):
        """⚠⚠⚥ **四个面各报各的**（⚠ 不许折成一个数）。"""
        text = ARA.render(self.audit())
        for marker in ('【面 ①：输入面】', '【面 ②：采集完整面】',
                       '【面 ③：可达面】', '【面 ④：缺口面】'):
            self.assertIn(marker, text)

    def test_render_names_the_missing_probes(self):
        d = self._collect({'demo_probe': MISMATCHED, 'quiet_probe': MATCHED},
                          name='collect2')
        text = ARA.render(self.audit(collect_dir=d))
        self.assertIn('third_probe', text)

    def test_render_says_the_ceiling_is_an_upper_bound(self):
        """⚠⚠⚥ **不许把天花板说成「能归因几条」**。"""
        text = ARA.render(self.audit())
        self.assertIn('上限', text)


class TestRealRepo(Base):
    """⚠ **真仓靶心** —— ⚠ 证明「现在没腐」。"""

    def test_real_repo_baseline_is_readable(self):
        import gate_semantics_audit as GSA
        ledger, reason = GSA.read_baseline(ROOT)
        self.assertIsNotNone(ledger, reason)
        self.assertIn('semantics', ledger)

    def test_real_repo_probe_count_is_thirteen(self):
        """⚠⚠⚥ **真仓的探针仍是 13 个**（⚠ 本体检不是探针）。"""
        names = ARA.expected_probe_names(ROOT)
        self.assertEqual(len(names), 13)

    def test_real_repo_without_inputs_reports_honestly(self):
        """⚠⚠⚥ **真仓上没有输入 ⇒ ⇒ 如实报「跑不起来」**（⚠ 不许假装有结论）。"""
        empty = tempfile.mkdtemp(prefix='wa172-empty-')
        self.addCleanup(shutil.rmtree, empty, True)
        data = ARA.audit(root=ROOT, observations=None, collect_dir=None,
                         obs_dir=empty, collect_root=empty)
        self.assertEqual(data['verdict'], ARA.BLOCKED)


if __name__ == '__main__':
    unittest.main()
