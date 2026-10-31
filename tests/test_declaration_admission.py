# -*- coding: utf-8 -*-
"""**「声明面准入」的合同测试**（§5.157 · hermetic）

⚠⚠⚥⚠⚣ **这个测试在守什么** ——
⚠ **声明面只收【不该自己变】的量**（⚠ §5.156 的实测：会自己长的量写成等值声明
⚠ ⇒ ⇒ 每写一次就腐一次 ⇒ ⇒ 反复腐 ⇒ ⇒ 没人信它）
⚠ ⇒ ⇒ **累计量必须写成【下限声明 ≥ N】**（⚠ 只增时不红 · 缩水才红）
⚠ ⇒ ⇒ **而「哪些量是累计量」必须落成一份可机检的册子**（⚠ `docs/DECLARATION-ADMISSION.json`）

⚠ **hermetic**（⚠ 夹具自带假文档 ＋ 假准入册 ⇒ ⇒ **不读机器状态**）
⚠ **最后一条是仓内真身**（⚠ 方案文档 ＋ 真准入册必须一致 ⇒ ⇒ **CI 上的真闸**）
"""
from __future__ import annotations

import io
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))

import _declared_vs_measured as DVM  # noqa: E402
import declaration_admission as DA  # noqa: E402


def _plan(*rows):
    """⚠ **造一份【有声明区的】假文档**（⚠ §0.1 与 §7 各一段）。"""
    return ('### 0.1 底片\n\n'
            + '\n'.join('| **§4.%d** | %s | x | y |' % (i, r)
                        for i, r in enumerate(rows, 1))
            + '\n\n## 7. 度量\n\n'
            + '\n'.join('| %s | x | y |' % r for r in rows)
            + '\n\n## 8. 不做什么\n')


def _adm(paths, classes=None):
    """⚠ **造一份假准入册**（⚠ `paths` = {路径: 形态}）。

    ⚠⚠⚥⚠▣ **§5.158：真册子还带【语义分类 class】** ⇒ ⇒ 夹具也得带
    ⚠ （⚠ 默认按形态配：下限 ⇒ 累计事件 · 等值 ⇒ 存在量状态）
    ⚠ ⇒ ⇒ **夹具必须真的像它要抓的那个形状**（§5.115 的同一条纪律）。
    """
    classes = classes or {}
    out = {}
    for p, k in paths.items():
        cls = classes.get(p)
        if cls is None:
            cls = '累计事件' if k == DVM.FLOOR_KIND else '存在量状态'
        out[p] = {'kind': k, 'class': cls, 'evidence': '假证据'}
    # ⚠⚠⚥⚠▣ **§5.159：夹具也得带【同伴表】**（⚠ 夹具必须真的像它要抓的那个形状）
    companions = {}
    for p in paths:
        fam = p.rsplit('.', 1)[0]
        sib = sorted(q for q in paths
                     if q != p and q.rsplit('.', 1)[0] == fam)
        companions[p] = sib[0] if sib else None
    companions.update(companions or {})
    return {'measured_from': '2026-10-31T00:00:00Z', 'paths': out,
            'companions': companions}


class TestFloorClaimParsing(unittest.TestCase):
    """⚠ **下限声明的写法与解析**（§5.157）。"""

    def test_a_floor_claim_is_parsed_as_a_floor(self):
        decls = DVM.parse_declared_claims('〔机检 `a.b>=400` @Mac-mini〕')
        self.assertEqual(len(decls), 1)
        self.assertEqual(decls[0]['path'], 'a.b')
        self.assertEqual(decls[0]['value'], 400)
        self.assertEqual(decls[0]['kind'], DVM.FLOOR_KIND)

    def test_an_equal_claim_is_still_an_equal_claim(self):
        decls = DVM.parse_declared_claims('〔机检 `a.b=400` @Mac-mini〕')
        self.assertEqual(decls[0]['kind'], DVM.EQUAL_KIND)
        self.assertEqual(decls[0]['value'], 400)

    def test_the_floor_marker_must_sit_between_the_path_and_the_equal_sign(self):
        self.assertEqual(DVM.parse_declared_claims('〔机检 `a.b>400` @Mac-mini〕'), [])
        self.assertEqual(DVM.parse_declared_claims('〔机检 `a.b>=` @Mac-mini〕'), [])

    def test_undecidable_is_not_a_number(self):
        decls = DVM.parse_declared_claims('〔机检 `a.b=不可判` @Mac-mini〕')
        self.assertEqual(decls[0]['value'], DVM.UNDECIDABLE_VALUE)


class TestFloorComparison(unittest.TestCase):
    """⚠ **下限声明的比较口径**（⚠ 只增时不红 · 缩水才红）。"""

    def _run(self, declared, measured):
        decls = DVM.parse_declared_claims(
            '〔机检 `a.b%s` @Mac-mini〕' % declared)
        return DVM.summarize_declared_vs_measured(
            decls, {'a.b': measured}, 'Mac-mini', {'a.b': ('sec', 'key')})

    def test_a_growing_counter_stays_green(self):
        out = self._run('>=400', 450)
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['checks'][0]['state'], 'MATCH')

    def test_the_exact_floor_value_is_green(self):
        out = self._run('>=400', 400)
        self.assertEqual(out['verdict'], 'CONSISTENT')

    def test_a_shrink_below_the_floor_is_red(self):
        out = self._run('>=400', 399)
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['checks'][0]['state'], DVM.REGRESSED_STATE)
        self.assertTrue(DVM.has_local_declaration_drift(out))

    def test_an_equal_claim_still_does_not_tolerate_growth(self):
        out = self._run('=400', 450)
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['checks'][0]['state'], 'MISMATCH')

    def test_the_two_kinds_are_not_folded_into_one_number(self):
        self.assertNotEqual(DVM.EQUAL_KIND, DVM.FLOOR_KIND)
        self.assertNotEqual(DVM.REGRESSED_STATE, 'MISMATCH')

    def test_two_forms_on_the_same_path_and_machine_conflict(self):
        decls = DVM.parse_declared_claims(
            '〔机检 `a.b=400` `a.b>=400` @Mac-mini〕')
        _uniq, _dups, conflicts = DVM.dedupe_declarations(decls)
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0]['path'], 'a.b')


class TestAdmissionCheck(unittest.TestCase):
    """⚠ **准入册的三条判据**（§5.157）。"""

    def test_a_path_outside_the_registry_is_not_admitted(self):
        plan = _plan('〔机检 `a.b=1` @Mac-mini〕')
        out = DA.check_admission(plan, _adm({'x.y': 'equal'}))
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual([i['path'] for i in out['not_admitted']], ['a.b'])

    def test_the_registry_kind_must_match_the_document(self):
        plan = _plan('〔机检 `a.b=1` @Mac-mini〕')
        out = DA.check_admission(plan, _adm({'a.b': 'floor'}))
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual([i['path'] for i in out['kind_mismatch']], ['a.b'])

    def test_a_floor_claim_matches_a_floor_registry_entry(self):
        plan = _plan('〔机检 `a.b>=1` @Mac-mini〕')
        out = DA.check_admission(plan, _adm({'a.b': 'floor'}))
        self.assertEqual(out['verdict'], 'CONSISTENT')

    def test_an_undecidable_claim_does_not_constrain_the_kind(self):
        plan = _plan('〔机检 `a.b=不可判` @mbp〕')
        out = DA.check_admission(plan, _adm({'a.b': 'floor'}))
        self.assertEqual(out['verdict'], 'CONSISTENT')

    def test_a_retired_path_is_reported_but_not_red(self):
        plan = _plan('〔机检 `a.b=1` @Mac-mini〕')
        out = DA.check_admission(plan, _adm({'a.b': 'equal', 'old.path': 'equal'}))
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['retired'], ['old.path'])

    def test_a_missing_registry_is_undecidable_not_green(self):
        out = DA.check_admission(_plan('〔机检 `a.b=1` @Mac-mini〕'), None)
        self.assertEqual(out['verdict'], 'UNREADABLE')
        self.assertNotEqual(out['verdict'], 'CONSISTENT')

    def test_an_empty_registry_is_undecidable_not_green(self):
        out = DA.check_admission(_plan('〔机检 `a.b=1` @Mac-mini〕'), {'paths': {}})
        self.assertEqual(out['verdict'], 'UNREADABLE')

    def test_the_claim_zone_is_only_the_two_current_sections(self):
        plan = _plan('〔机检 `a.b=1` @Mac-mini〕')
        out = DA.check_admission(plan, _adm({'a.b': 'equal'}))
        self.assertEqual(out['zones'], ['§0.1', '§7'])


class TestSemanticClassCheck(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.158：形态不许被偷换**（⚠ 形态必须与语义分类对得上）。"""

    def test_a_floor_entry_with_a_state_class_is_red(self):
        plan = _plan('〔机检 `a.b>=1` @Mac-mini〕')
        out = DA.check_admission(plan, _adm({'a.b': 'floor'},
                                            {'a.b': '存在量状态'}))
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual([i['path'] for i in out['class_mismatch']], ['a.b'])

    def test_an_equal_entry_with_a_growth_class_is_red(self):
        plan = _plan('〔机检 `a.b=1` @Mac-mini〕')
        out = DA.check_admission(plan, _adm({'a.b': 'equal'},
                                            {'a.b': '累计事件'}))
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual([i['path'] for i in out['class_mismatch']], ['a.b'])

    def test_a_missing_class_is_not_green(self):
        plan = _plan('〔机检 `a.b>=1` @Mac-mini〕')
        adm = {'measured_from': 'x',
               'paths': {'a.b': {'kind': 'floor', 'evidence': '假'}}}
        out = DA.check_admission(plan, adm)
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual([i['path'] for i in out['class_mismatch']], ['a.b'])


class TestCompanionCheck(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.159：存量读数必须带一个可并排看的同伴**。"""

    def test_a_path_without_a_companion_entry_is_red(self):
        plan = _plan('〔机检 `a.b=1` @Mac-mini〕')
        adm = _adm({'a.b': 'equal'})
        adm['companions'] = {}
        out = DA.check_admission(plan, adm)
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual(out['companion_missing'], ['a.b'])

    def test_a_companion_from_another_family_is_red(self):
        plan = _plan('〔机检 `a.b=1` @Mac-mini〕')
        adm = _adm({'a.b': 'equal', 'c.d': 'equal'})
        adm['companions'] = {'a.b': 'c.d', 'c.d': None}
        out = DA.check_admission(plan, adm)
        self.assertEqual(out['verdict'], 'DRIFTED')
        self.assertEqual([i['path'] for i in out['companion_mismatch']], ['a.b'])

    def test_a_registry_without_a_companion_table_is_undecidable_not_green(self):
        plan = _plan('〔机检 `a.b=1` @Mac-mini〕')
        adm = _adm({'a.b': 'equal'})
        del adm['companions']
        out = DA.check_admission(plan, adm)
        self.assertEqual(out['companion_state'], 'UNREADABLE')
        self.assertNotEqual(out['verdict'], 'CONSISTENT',
                            '⚠ **不可判不许折成「合规」**')

    def test_a_null_companion_is_allowed(self):
        plan = _plan('〔机检 `a.b=1` @Mac-mini〕')
        adm = _adm({'a.b': 'equal'})
        adm['companions'] = {'a.b': None}
        out = DA.check_admission(plan, adm)
        self.assertEqual(out['verdict'], 'CONSISTENT')
        self.assertEqual(out['companion_missing'], [])


class TestRealRepository(unittest.TestCase):
    """⚠ **仓内真身**（⚠ CI 上的真闸）。"""

    def setUp(self):
        self.plan_path = DVM.default_plan_path()
        with io.open(self.plan_path, encoding='utf-8') as fh:
            self.plan = fh.read()
        self.admission, err = DA.load_admission(ROOT)
        self.assertIsNone(err, '⚠ 读不到准入册：%s' % err)

    def test_the_real_plan_and_the_real_registry_agree(self):
        out = DA.check_admission(self.plan, self.admission)
        self.assertEqual(out['not_admitted'], [])
        self.assertEqual(out['kind_mismatch'], [])
        self.assertEqual(out['verdict'], 'CONSISTENT')

    def test_the_exposure_domain_counts_are_declared_and_admitted(self):
        """⚠⚠⚥ **§5.160：「单位域/家庭域不进个人检索层」那条承诺要有机器在守** ——
        ⚠ **域数必须出现在声明区里**（⚠ 不许只停在散文里）⇒ ⇒ **而且必须在册**
        ⚠⚠⚥ **两台机都要有**（⚠ MBP 侧写「不可判」⇒ ⇒ **它会自己过期**· §5.109）
        """
        zone, _zones = DVM.plan_declaration_zone(self.plan)
        decls = DVM.parse_declared_claims(zone)
        seen = {(d.get('path'), d.get('machine')) for d in decls}
        for path in ('memory.unit_restricted_domain_count',
                     'memory.home_private_domain_count'):
            self.assertIn((path, 'Mac-mini'), seen,
                          '⚠ %s 没有在声明区里声明（@Mac-mini）' % path)
            self.assertIn((path, 'mbp'), seen,
                          '⚠ %s 没有在声明区里声明（@mbp）' % path)
            entry = self.admission['paths'].get(path)
            self.assertIsNotNone(entry, '⚠ %s 不在准入册里' % path)
            self.assertEqual(entry.get('kind'), DVM.EQUAL_KIND,
                             '⚠ %s 必须是等值声明（⚠ 域数会变小）' % path)
            self.assertEqual(entry.get('class'), '存在量状态')
            self.assertTrue(self.admission['companions'].get(path),
                            '⚠ %s 没有同伴（⚠ §5.159：存量读数不许单口径）' % path)

    def test_the_real_registry_carries_its_provenance(self):
        self.assertTrue(self.admission.get('measured_from'))
        self.assertTrue(self.admission.get('rule'))
        self.assertTrue(self.admission.get('paths'))

    def test_the_real_registry_class_matches_its_kind(self):
        for p, e in self.admission['paths'].items():
            kind = e.get('kind')
            allowed = (DA.FLOOR_CLASSES if kind == DVM.FLOOR_KIND
                       else DA.EQUAL_CLASSES)
            self.assertIn(e.get('class'), allowed,
                          '⚠ %s：形态 %s 与语义分类 %s 对不上'
                          % (p, kind, e.get('class')))

    def test_the_real_registry_covers_every_path_with_a_class_and_a_reason(self):
        for p, e in self.admission['paths'].items():
            self.assertTrue(e.get('class'), '⚠ %s 没有语义分类' % p)
            self.assertTrue(e.get('reason'), '⚠ %s 没有语义理由' % p)

    def test_the_real_registry_gives_every_path_a_companion(self):
        comp = self.admission.get('companions')
        self.assertIsInstance(comp, dict, '⚠ 真实册子必须有同伴表')
        for p in self.admission['paths']:
            self.assertIn(p, comp, '⚠ %s 没有同伴项（⚠ 明说没有要写 null）' % p)
            c = comp[p]
            if c is None:
                continue
            self.assertEqual(p.rsplit('.', 1)[0], c.rsplit('.', 1)[0],
                             '⚠ %s 的同伴 %s 不同族' % (p, c))

    def test_the_real_registry_has_both_kinds(self):
        kinds = {e.get('kind') for e in self.admission['paths'].values()
                 if isinstance(e, dict)}
        self.assertIn(DVM.FLOOR_KIND, kinds)
        self.assertIn(DVM.EQUAL_KIND, kinds)


if __name__ == '__main__':
    unittest.main()
