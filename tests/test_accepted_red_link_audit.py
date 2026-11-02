#!/usr/bin/env python3
"""**「在册红账本」体检的合同测试**（§5.153）—— hermetic（⚠ 不碰真机 · 不碰网络）

⚠⚠⚥⚠▣ **为什么必须是 hermetic** ——
⚠ **CI 上的真闸就是这份合同测试** ⇒ ⇒ **它在两台机上必须给出同一个结论**
⚠ ⇒ ⇒ **所以一切读数都从【夹具】来**（⚠ 夹具自己造一个假仓）
⇒ ⇒ ⇒ **真仓只在【靶心】那几条里出现**（⚠ 那几条要证明「现在没腐」）

⚠⚠▣ **夹具的形状必须像它要抓的那个形状** ——
⚠ 假仓里有 `docs/GATE-BASELINE.json`（⚠ 形状与真账本一致）：
⚠ ⚠ `semantics` 用 `探针::旗标`（⚠ **不带 `--mode`**）
⚠ ⚠ `observed` / `accepted_red` 用 `探针::--mode X 旗标`（⚠ **带 `--mode`**）
⚠ ⇒ ⇒ **判据【原样】跑在假仓上** ⇒ ⇒ **不许改判据的常量来迁就夹具**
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

import accepted_red_link_audit as ARLA  # noqa: E402
import gate_semantics_audit as GSA  # noqa: E402  —— 重算口径的唯一真源


def _write(root, rel, text):
    path = os.path.join(root, *rel.split('/'))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)


def _semantics(red=None):
    """⚠ **活表**（⚠ 键口径：`探针::旗标`，⚠ **不带 `--mode`**）。"""
    return {
        'demo_probe::--fail-on-a': {
            'red_codes': [3], 'non_red_codes': [0, 1],
            'state': 'DERIVED', 'probe_sha256': 'sha-demo-a'},
        'demo_probe::--fail-on-b': {
            'red_codes': [4], 'non_red_codes': [0, 1],
            'state': 'DERIVED', 'probe_sha256': 'sha-demo-b'},
        'other_probe::--fail-on-c': {
            'red_codes': [5], 'non_red_codes': [0, 1],
            'state': 'DERIVED', 'probe_sha256': 'sha-other-c'},
    }


def _calls(with_fingerprint=False, drop=None):
    """⚠ **观测记录**（⚠ 键口径：`探针::--mode X 旗标`，⚠ **带 `--mode`**）。"""
    calls = {
        'demo_probe::--mode all --fail-on-a': {
            'probe': 'demo_probe', 'flag': '--fail-on-a',
            'args': ['--mode', 'all', '--fail-on-a'],
            'exit_code': 3, 'ran': True},
        'demo_probe::--fail-on-a': {
            'probe': 'demo_probe', 'flag': '--fail-on-a',
            'args': ['--fail-on-a'],
            'exit_code': 3, 'ran': True},
        'demo_probe::--mode all --fail-on-b': {
            'probe': 'demo_probe', 'flag': '--fail-on-b',
            'args': ['--mode', 'all', '--fail-on-b'],
            'exit_code': 4, 'ran': True},
        'other_probe::--fail-on-c': {
            'probe': 'other_probe', 'flag': '--fail-on-c',
            'args': ['--fail-on-c'],
            'exit_code': 0, 'ran': True},
    }
    if drop:
        for key in drop:
            calls.pop(key, None)
    if with_fingerprint:
        for call in calls.values():
            call['probe_sha256'] = 'sha-at-observation'
    return calls


def make_root(tmp, semantics=None, observed=None, accepted=None,
              declared_at='2026-10-29T14:38:52Z', readable=True):
    """⚠ **造一个假仓**（⚠ 形状与真仓一致：⚠ `docs/GATE-BASELINE.json`）。"""
    root = tempfile.mkdtemp(dir=tmp)
    if not readable:
        _write(root, 'docs/GATE-BASELINE.json', '这不是 JSON')
        return root
    ledger = {
        'schema': 1,
        'declared_at': declared_at,
        'note': '夹具账本',
        'semantics': _semantics() if semantics is None else semantics,
        'observed': observed if observed is not None else {
            'm1': {'measured_from': '2026-10-29T14:36:11Z',
                   'machine_id': 'm1-Darwin', 'machine_node': 'm1',
                   'calls': _calls()}},
        'accepted_red': accepted if accepted is not None else {
            'm1': ['demo_probe::--mode all --fail-on-a',
                   'demo_probe::--fail-on-a',
                   'demo_probe::--mode all --fail-on-b']},
    }
    _write(root, 'docs/GATE-BASELINE.json',
           json.dumps(ledger, ensure_ascii=False, indent=1, sort_keys=True))
    return root


class Base(unittest.TestCase):
    """⚠ **夹具基类**（⚠ 每个用例一份假仓）。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='wa103-ledger-')
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def audit(self, **kwargs):
        root = make_root(self.tmp, **kwargs)
        return ARLA.audit(root=root, now='2026-10-30T00:00:00Z')


class TestKeySpace(Base):
    """⚠ **面 ① 键域面** —— ⚠ 直查查空 ≠ 真断链。"""

    def test_direct_lookup_miss_is_named(self):
        """⚠ **直查活表查空的条目要被点名**（⚠ 同一面、另一种拼法）。"""
        data = self.audit()
        m = data['key_space']['m1']
        self.assertEqual(len(m['direct_miss']), 2)
        self.assertIn('demo_probe::--mode all --fail-on-a', m['direct_miss'])
        self.assertEqual(m['direct_hit'], 1)

    def test_direct_miss_is_not_reported_as_break(self):
        """⚠ **直查查空不是断链**（⚠ 映射后对得上 ⇒ ⇒ 不是缺陷）。"""
        data = self.audit()
        m = data['key_space']['m1']
        self.assertEqual(m['mapped_miss'], [])
        self.assertEqual(m['state'], ARLA.KEY_SPLIT)

    def test_mapped_miss_is_reported_as_break(self):
        """⚠⚠⚥ **映射后仍对不上 ⇒ 才是真断链**（⚠ 必须点名）。"""
        calls = _calls()
        calls['ghost_probe::--fail-on-x'] = {
            'probe': 'ghost_probe', 'flag': '--fail-on-x',
            'args': ['--fail-on-x'], 'exit_code': 3, 'ran': True}
        data = self.audit(observed={'m1': {'measured_from': 'x',
                                           'machine_id': 'm1', 'machine_node': 'm1',
                                           'calls': calls}},
                          accepted={'m1': ['ghost_probe::--fail-on-x']})
        m = data['key_space']['m1']
        self.assertEqual(m['mapped_miss'], ['ghost_probe::--fail-on-x'])
        self.assertEqual(m['state'], ARLA.KEY_BROKEN)

    def test_missing_observation_is_its_own_state(self):
        """⚠ **登记为红、却没有观测记录** ⇒ ⇒ 单独的态（⚠ 不许折成断链）。"""
        data = self.audit(accepted={'m1': ['demo_probe::--mode all --fail-on-a',
                                           'never_observed::--fail-on-z']})
        m = data['key_space']['m1']
        self.assertEqual(m['no_observation'], ['never_observed::--fail-on-z'])
        self.assertEqual(m['mapped_miss'], [])
        self.assertEqual(m['state'], ARLA.KEY_NO_OBS)


class TestConservation(Base):
    """⚠ **面 ② 守恒面** —— ⚠ 登记的与重算的必须逐条一致。"""

    def test_consistent_when_stored_equals_recomputed(self):
        """⚠ **登记 ＝ 重算 ⇒ ⇒ CONSISTENT**。"""
        data = self.audit()
        m = data['conservation']['m1']
        self.assertEqual(m['state'], ARLA.CONSISTENT)
        self.assertEqual(m['stale'], [])
        self.assertEqual(m['unregistered'], [])

    def test_stale_entry_is_reported(self):
        """⚠ **登记了、但按活表口径不算红 ⇒ ⇒ 假账被点名**。"""
        data = self.audit(accepted={'m1': ['demo_probe::--mode all --fail-on-a',
                                           'demo_probe::--fail-on-a',
                                           'demo_probe::--mode all --fail-on-b',
                                           'other_probe::--fail-on-c']})
        m = data['conservation']['m1']
        self.assertEqual(m['stale'], ['other_probe::--fail-on-c'])
        self.assertEqual(m['state'], ARLA.DRIFT)

    def test_unregistered_red_is_reported(self):
        """⚠⚠⚥ **算红、但账本没登记 ⇒ ⇒ 漏登的真红被点名**。"""
        data = self.audit(accepted={'m1': ['demo_probe::--mode all --fail-on-a',
                                           'demo_probe::--fail-on-a',
                                           'demo_probe::--mode all --fail-on-b']})
        m = data['conservation']['m1']
        self.assertEqual(m['recomputed'], 3)
        self.assertEqual(m['unregistered'], [])
        # ⚠ 少登记一条 ⇒ 漏登被点名
        data2 = self.audit(accepted={'m1': ['demo_probe::--mode all --fail-on-a']})
        m2 = data2['conservation']['m1']
        self.assertIn('demo_probe::--fail-on-a', m2['unregistered'])
        self.assertEqual(m2['state'], ARLA.DRIFT)

    def test_recomputation_uses_the_single_implementation(self):
        """⚠⚠⚥ **「唯一实现不许复制」** ⇒ ⇒ 重算必须与真源逐字一致。"""
        data = self.audit()
        root = make_root(self.tmp)
        ledger, _ = GSA.read_baseline(root)
        calls = ledger['observed']['m1']['calls']
        expected = GSA.accepted_red_calls(ledger['semantics'], calls)
        self.assertEqual(data['conservation']['m1']['recomputed'], len(expected))


class TestCoverage(Base):
    """⚠ **面 ③ 覆盖面** —— ⚠ 调用次数 ≠ 覆盖的面数。"""

    def test_calls_and_faces_are_counted_separately(self):
        """⚠⚠⚥ **同一个面被两种拼法各调一次 ⇒ 调用数会多、面数不会多**。"""
        data = self.audit()
        m = data['coverage']['m1']
        self.assertEqual(m['calls'], 4)
        self.assertEqual(m['faces_covered'], 3)
        self.assertEqual(m['faces_total'], 3)
        self.assertEqual(len(m['duplicate_spellings']), 1)

    def test_uncovered_face_is_reported(self):
        """⚠ **活表里有面从没被测过 ⇒ ⇒ 要被点名**。"""
        data = self.audit()
        m = data['coverage']['m1']
        self.assertEqual(m['uncovered'], [])
        self.assertEqual(m['state'], ARLA.COVERED)

    def test_uncovered_face_when_a_call_is_missing(self):
        """⚠⚠⚥ **少一次调用 ⇒ 那个面就没人测过**（⚠ 状态要变）。"""
        calls = _calls(drop=['other_probe::--fail-on-c'])
        data = self.audit(observed={'m1': {'measured_from': 'x',
                                           'machine_id': 'm1', 'machine_node': 'm1',
                                           'calls': calls}})
        m = data['coverage']['m1']
        self.assertEqual(m['uncovered'], ['other_probe::--fail-on-c'])
        self.assertEqual(m['state'], ARLA.UNCOVERED)


class TestEra(Base):
    """⚠ **面 ④ 时代面** —— ⚠ 观测时的指纹在不在。"""

    def test_missing_fingerprint_is_reported_per_entry(self):
        """⚠⚠⚥ **账本没存观测时的指纹 ⇒ ⇒ 逐条报「缺」**。"""
        data = self.audit()
        m = data['era']['machines']['m1']
        self.assertEqual(m['fingerprint_missing'], m['total'])
        self.assertEqual(m['fingerprint_verifiable'], 0)
        self.assertEqual(m['state'], ARLA.FINGERPRINT_MISSING)

    def test_fingerprint_present_is_verifiable(self):
        """⚠ **观测记录带了指纹 ⇒ ⇒ 可核**（⚠ 状态要变）。"""
        calls = _calls(with_fingerprint=True)
        data = self.audit(observed={'m1': {'measured_from': 'x',
                                           'machine_id': 'm1', 'machine_node': 'm1',
                                           'calls': calls}})
        m = data['era']['machines']['m1']
        self.assertEqual(m['fingerprint_missing'], 0)
        self.assertEqual(m['fingerprint_verifiable'], m['total'])
        self.assertEqual(m['state'], ARLA.FINGERPRINT_VERIFIABLE)

    def test_semantics_fingerprint_is_detected(self):
        """⚠ **活表里有指纹（⚠ 指向现在的代码）⇒ ⇒ 要报出来**。"""
        data = self.audit()
        self.assertTrue(data['era']['semantics_has_fingerprint'])


class TestUnreadable(Base):
    """⚠ **读不到 ≠ 零**（⚠ §5.60）。"""

    def test_unreadable_ledger_is_reported_not_folded(self):
        """⚠⚠⚥ **账本读不到 ⇒ ⇒ 报「读不到」**（⚠ 不许折成「零条在册红」）。"""
        data = self.audit(readable=False)
        self.assertFalse(data['readable'])
        self.assertTrue(data['error'])
        self.assertEqual(data['summary'], {})
        self.assertEqual(data['key_space'], {})


class TestRender(Base):
    """⚠ **人读的那一份**。"""

    def test_render_shows_all_four_faces(self):
        """⚠⚠⚥ **四个面各报各的**（⚠ 不许折成一个数）。"""
        text = ARLA.render(self.audit())
        for marker in ('【面 ①：键域面】', '【面 ②：守恒面】',
                       '【面 ③：覆盖面】', '【面 ④：时代面】'):
            self.assertIn(marker, text)

    def test_render_reports_unreadable(self):
        text = ARLA.render(self.audit(readable=False))
        self.assertIn('账本读不到', text)

    def test_summary_keeps_the_numbers_separate(self):
        """⚠⚠⚥ **不许把四个面折成一个数** ⇒ ⇒ 汇总里各自一个字段。"""
        s = self.audit()['summary']
        for field in ('direct_lookup_miss', 'mapped_lookup_miss',
                      'conservation_stale', 'conservation_unregistered',
                      'fingerprint_missing'):
            self.assertIn(field, s)


class TestRealLedger(Base):
    """⚠ **真仓靶心** —— ⚠ 证明「现在没腐」。

    ⚠⚠⚥ **⚠ 硬数字的代价** —— 这些读数钉住的是**当前账本**
    ⇒ ⇒ **#100（基线刷新）一旦点头 ⇒ ⇒ 这几条要跟着更新**
    """

    def setUp(self):
        super().setUp()
        self.data = ARLA.audit(root=ROOT, now='2026-10-30T00:00:00Z')

    def test_real_ledger_is_readable(self):
        self.assertTrue(self.data['readable'], self.data['error'])

    def test_real_ledger_has_no_mapped_break(self):
        """⚠⚠⚥ **真账本里没有真断链**（⚠ 直查查空不算断链）。"""
        self.assertEqual(self.data['summary']['mapped_lookup_miss'], 0)
        for machine, m in self.data['key_space'].items():
            self.assertEqual(m['mapped_miss'], [], machine)
            self.assertEqual(m['no_observation'], [], machine)

    def test_real_ledger_conservation_is_consistent(self):
        for machine, m in self.data['conservation'].items():
            self.assertEqual(m['state'], ARLA.CONSISTENT, machine)

    def test_real_ledger_covers_every_face(self):
        for machine, m in self.data['coverage'].items():
            self.assertEqual(m['uncovered'], [], machine)
            self.assertEqual(m['faces_covered'], m['faces_total'], machine)

    def test_real_ledger_has_seven_direct_lookup_misses(self):
        """⚠ **直查查空 8 条**（⚠ mini 5 + mbp 3）⇒ ⇒ 这就是「人查会查空」的规模。

        ⚠⚠⚥ **⚠ §5.171 刷新了基线 ⇒ ⇒ 这一条从 7 变成了 8**（⚠ mini 多了一条
        `model_gateway_probe::--mode offline --fail-on-declaration-drift` ⇒ ⇒ **它是新红**
        ⇒ ⇒ **⇒ 而它带 `--mode` ⇒ ⇒ 于是它也是【直查查空】的一条**）
        ⇒ ⇒ **⇒ 所以这一条【既钉绝对数、也钉关系】**（⚠ 绝对数会随基线刷新而变 · 关系不会）
        """
        self.assertEqual(self.data['summary']['direct_lookup_miss'], 8)
        # ⚠⚠⚥ **⚠ 关系那一条**：⚠ 直查查空的那几条 **恰好**就是【带 `--mode` 的那几条】
        total = 0
        for machine, m in self.data['key_space'].items():
            for key in m['direct_miss']:
                self.assertIn('--mode', key,
                              '⚠ 直查查空的那一条不带 `--mode` ⇒ ⇒ 那是【真断链】')
                total += 1
        self.assertEqual(self.data['summary']['direct_lookup_miss'], total)
        self.assertGreater(total, 0,
                           '⚠⚠⚥ 直查查空一条都没有 ⇒ ⇒ 那个洞不存在了')

    def test_real_ledger_fingerprint_is_missing_for_every_entry(self):
        """⚠⚠⚥ **40 条在册红，观测指纹一条都没有**（⚠ ⇒ #100 的缺口）。

        ⚠⚠⚥ **⚠ §5.171 刷新了基线 ⇒ ⇒ 这一条从 45 变成了 40**（⚠ 在册红 mini 22 ＋ mbp 18）
        ⇒ ⇒ **⇒ 而「一条都没有」这件事【与总数无关】** ⇒ ⇒ **⇒ 所以关系那一条才是稳的**
        """
        self.assertEqual(self.data['summary']['fingerprint_missing'], 40)
        self.assertEqual(self.data['summary']['fingerprint_missing'],
                         self.data['summary']['stored_total'],
                         '⚠⚠⚥ 指纹缺的那些 ≠ 在册红总数 ⇒ ⇒ 有一条居然有指纹了')
        for machine, m in self.data['era']['machines'].items():
            self.assertEqual(m['fingerprint_missing'], m['total'], machine)
            self.assertEqual(m['state'], ARLA.FINGERPRINT_MISSING, machine)
