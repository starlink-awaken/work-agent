#!/usr/bin/env python3
"""**「红」的归因体检的合同测试**（§5.154）—— hermetic（⚠ 不碰真机 · 不碰网络）

⚠⚠⚥⚠▣ **为什么必须是 hermetic** ——
⚠ **CI 上的真闸就是这份合同测试** ⇒ ⇒ **它在两台机上必须给出同一个结论**
⚠ ⇒ ⇒ **所以一切读数都从【夹具】来**（⚠ 夹具自带假账本 ＋ 假观测 ＋ 假采集目录）

⚠⚠▣ **夹具的形状必须像它要抓的那个形状** ——
⚠ ⚠ 假观测是 `opt_in_faces.py --json` 的形状（⚠ `results` 列表 ⇒ 每项带 `probe` / `args` / `exit_code`）
⚠ ⚠ 假采集目录里**每探针一份 JSON**（⚠ 里面是探针自己产的 `declared_vs_measured.checks`）
⚠ ⇒ ⇒ **判据【原样】跑**（⚠ 不许改判据的常量来迁就夹具）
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

import red_attribution_audit as RAA  # noqa: E402
import gate_semantics_audit as GSA  # noqa: E402  —— 红码口径的唯一真源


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
    }


def _observations():
    """⚠ **假观测**（⚠ 形状 = `opt_in_faces.py --json` 的产物）。"""
    return {'results': [
        {'probe': 'demo_probe.py', 'args': ['--fail-on-declaration-drift'],
         'exit_code': 3, 'ran': True},
        {'probe': 'demo_probe.py', 'args': ['--fail-on-other'],
         'exit_code': 4, 'ran': True},
        {'probe': 'quiet_probe.py', 'args': ['--fail-on-declaration-drift'],
         'exit_code': 5, 'ran': True},
        {'probe': 'quiet_probe.py', 'args': ['--fail-on-green'],
         'exit_code': 0, 'ran': True},
    ]}


def _collect(checks_by_probe):
    """⚠ **假采集目录**（⚠ 每探针一份 JSON）。"""
    out = {}
    for probe, checks in checks_by_probe.items():
        if checks is None:
            out[probe] = {}
            continue
        body = {'declared_vs_measured': {'verdict': 'DRIFTED', 'checks': checks}}
        out[probe] = body
    return out


class Base(unittest.TestCase):
    """⚠ **夹具基类**。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='wa104-attr-')
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = os.path.join(self.tmp, 'repo')
        _write(os.path.join(self.root, 'docs', 'GATE-BASELINE.json'),
               {'schema': 1, 'declared_at': '2026-10-29T14:38:52Z',
                'semantics': _semantics(), 'observed': {}, 'accepted_red': {}})
        self.obs = os.path.join(self.tmp, 'obs.json')
        _write(self.obs, _observations())

    def make_collect(self, checks_by_probe, name='collect'):
        """⚠ **造一个采集目录**（⚠ 文件名口径 = `<探针名>.py.json`，⚠ 同实际采集器一致）。"""
        d = os.path.join(self.tmp, name)
        for probe, body in _collect(checks_by_probe).items():
            _write(os.path.join(d, probe + '.py.json'),
                   {'argv': ['probe'], 'returncode': 0, 'payload': body})
        return d


MISMATCHED = [{'path': 'demo.one', 'state': 'MISMATCH', 'declared': 0, 'measured': 1}]
MATCHED = [{'path': 'demo.one', 'state': 'MATCH', 'declared': 1, 'measured': 1}]


class TestAttribution(Base):
    """⚠ **面 ① 形态面** —— ⚠ 三种形态不许折。"""

    def test_mismatch_is_attributed_to_declaration_drift(self):
        """⚠⚠⚥ **声明与实测不一致 ⇒ 声明腐**（⚠ 并点名那条路径）。"""
        d = self.make_collect({'demo_probe': MISMATCHED,
                               'quiet_probe': MATCHED})
        data = RAA.audit(observations=self.obs, collect_dir=d,
                         root=self.root, now='2026-10-31T00:00:00Z')
        row = [r for r in data['faces']
               if r['face'] == 'demo_probe::--fail-on-declaration-drift'][0]
        self.assertEqual(row['shape'], RAA.ATTR_DECLARATION)
        self.assertEqual(row['mismatched_paths'], ['demo.one'])

    def test_no_mismatch_is_not_declaration_drift(self):
        """⚠ **声明侧没漂 ⇒ ⇒ 红不在声明侧**（⚠ 不是一个空壳结论）。"""
        d = self.make_collect({'demo_probe': MATCHED, 'quiet_probe': MATCHED})
        data = RAA.audit(observations=self.obs, collect_dir=d, root=self.root)
        row = [r for r in data['faces']
               if r['face'] == 'demo_probe::--fail-on-declaration-drift'][0]
        self.assertEqual(row['shape'], RAA.ATTR_NOT_DECLARATION)

    def test_non_drift_face_is_unjudgeable(self):
        """⚠⚠⚥ **不是声明漂移面 ⇒ 不可判**（⚠ 理由要说清）。"""
        d = self.make_collect({'demo_probe': MISMATCHED, 'quiet_probe': MATCHED})
        data = RAA.audit(observations=self.obs, collect_dir=d, root=self.root)
        row = [r for r in data['faces']
               if r['face'] == 'demo_probe::--fail-on-other'][0]
        self.assertEqual(row['shape'], RAA.ATTR_UNJUDGEABLE)
        self.assertEqual(row['reason'], RAA.REASON_NOT_DRIFT_FACE)

    def test_missing_collect_is_unjudgeable(self):
        """⚠ **采不到那个探针 ⇒ 不可判**（⚠ 不许折成「没有声明面」）。"""
        d = self.make_collect({'quiet_probe': MATCHED})
        data = RAA.audit(observations=self.obs, collect_dir=d, root=self.root)
        row = [r for r in data['faces']
               if r['face'] == 'demo_probe::--fail-on-declaration-drift'][0]
        self.assertEqual(row['shape'], RAA.ATTR_UNJUDGEABLE)
        self.assertEqual(row['reason'], RAA.REASON_NO_COLLECT)

    def test_probe_without_declared_face_is_unjudgeable(self):
        """⚠ **探针没有声明面 ⇒ 不可判**（⚠ 与「采不到」是两种理由）。"""
        d = self.make_collect({'demo_probe': MISMATCHED, 'quiet_probe': None})
        data = RAA.audit(observations=self.obs, collect_dir=d, root=self.root)
        row = [r for r in data['faces']
               if r['face'] == 'quiet_probe::--fail-on-declaration-drift'][0]
        self.assertEqual(row['shape'], RAA.ATTR_UNJUDGEABLE)
        self.assertEqual(row['reason'], RAA.REASON_NO_DECLARED_FACE)

    def test_all_unknown_metrics_is_unjudgeable(self):
        """⚠ **声明面全是「归别的探针管」⇒ 不可判**（⚠ 不许说成「没漂」）。"""
        unknown = [{'path': 'x.y', 'state': 'UNKNOWN_METRIC'}]
        d = self.make_collect({'demo_probe': unknown, 'quiet_probe': MATCHED})
        data = RAA.audit(observations=self.obs, collect_dir=d, root=self.root)
        row = [r for r in data['faces']
               if r['face'] == 'demo_probe::--fail-on-declaration-drift'][0]
        self.assertEqual(row['shape'], RAA.ATTR_UNJUDGEABLE)
        self.assertEqual(row['reason'], RAA.REASON_ALL_UNKNOWN)


class TestCoverageOfAttribution(Base):
    """⚠ **面 ② 可归因率面** —— ⚠ 「说得清」与「说不清」不许折。"""

    def test_attributable_rate_counts_only_judged_faces(self):
        """⚠ **说得清的只有声明漂移面**（⚠ 其余形态逐面而异 ⇒ 不可判）。"""
        d = self.make_collect({'demo_probe': MISMATCHED, 'quiet_probe': MATCHED})
        data = RAA.audit(observations=self.obs, collect_dir=d, root=self.root)
        s = data['summary']
        self.assertEqual(s['red_faces'], 3)
        self.assertEqual(s['declaration_drift'], 1)
        self.assertEqual(s['not_declaration'], 1)
        self.assertEqual(s['unjudgeable'], 1)
        self.assertEqual(s['attributable'], 2)
        self.assertAlmostEqual(s['attributable_rate'], 2 / 3)

    def test_single_implementation_recomputation(self):
        """⚠⚠⚥ **「唯一实现不许复制」** ⇒ ⇒ 红面数必须与真源一致。"""
        d = self.make_collect({'demo_probe': MISMATCHED, 'quiet_probe': MATCHED})
        data = RAA.audit(observations=self.obs, collect_dir=d, root=self.root)
        ledger, _ = GSA.read_baseline(self.root)
        payload, _ = RAA._load_json(self.obs)
        calls = GSA.observed_calls(payload)
        expected = GSA.accepted_red_calls(ledger['semantics'], calls)
        self.assertEqual(data['summary']['red_faces'], len(expected))


class TestUnreadable(Base):
    """⚠ **读不到 ≠ 零**（⚠ §5.60）。"""

    def test_missing_observations_is_reported_not_folded(self):
        """⚠⚠⚥ **没有观测 ⇒ 报「没有观测」**（⚠ 不许折成「零条红」）。"""
        data = RAA.audit(observations=None, collect_dir=None, root=self.root)
        self.assertFalse(data['readable'])
        self.assertTrue(data['error'])
        self.assertEqual(data['summary'], {})
        self.assertEqual(data['faces'], [])

    def test_unreadable_observations_is_reported(self):
        """⚠ **观测文件不是 JSON ⇒ 报「读不到」**。"""
        bad = os.path.join(self.tmp, 'bad.json')
        with open(bad, 'w', encoding='utf-8') as fh:
            fh.write('这不是 JSON')
        data = RAA.audit(observations=bad, root=self.root)
        self.assertFalse(data['readable'])
        self.assertIn('读不到', data['error'])


class TestRender(Base):
    """⚠ **人读的那一份**。"""

    def test_render_lists_four_faces(self):
        """⚠⚠⚥ **四个面各报各的**（⚠ 不许折成一个数）。"""
        d = self.make_collect({'demo_probe': MISMATCHED, 'quiet_probe': MATCHED})
        data = RAA.audit(observations=self.obs, collect_dir=d, root=self.root)
        text = RAA.render(data)
        for marker in ('【面 ①：形态面】', '【面 ②：可归因率面】',
                       '【面 ③：守恒面】', '【面 ④：不可判面】'):
            self.assertIn(marker, text)

    def test_render_reports_missing_observations(self):
        text = RAA.render(RAA.audit(observations=None, root=self.root))
        self.assertIn('没有观测快照', text)


class TestRealRepo(Base):
    """⚠ **真仓靶心** —— ⚠ 证明「现在没腐」。"""

    def test_real_repo_baseline_is_readable(self):
        """⚠ **真账本读得到**（⚠ 真仓面 ③ 的前提）。"""
        ledger, reason = GSA.read_baseline(ROOT)
        self.assertIsNotNone(ledger, reason)
        self.assertIn('semantics', ledger)

    def test_real_repo_without_observations_reports_honestly(self):
        """⚠⚠⚥ **真仓上没有观测 ⇒ 如实报「没有观测」**（⚠ 不许假装有结论）。"""
        data = RAA.audit(observations=None, root=ROOT)
        self.assertFalse(data['readable'])
        self.assertTrue(data['error'])
