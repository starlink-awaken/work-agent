#!/usr/bin/env python3
"""**「声明面」体检的合同测试**（§5.152）—— hermetic（⚠ 不碰真机 · 不碰网络）

⚠⚠⚥⚠▣ **为什么必须是 hermetic** ——
⚠ **CI 上的真闸就是这份合同测试** ⇒ ⇒ **它在两台机上必须给出同一个结论**
⚠ ⇒ ⇒ **所以一切读数都从【夹具】来**（⚠ 夹具自己造一个假仓）
⇒ ⇒ ⇒ **真仓只在【靶心】那一条里出现**（⚠ 那一条要证明「现在没腐」）

⚠⚠▣ **夹具的形状必须像它要抓的那个形状** ——
⚠ 假仓里有：⚠ `docs/` 下的方案文档（⚠ §0.1 ＋ §7 两个口径区）
⚠ · ⚠ `scripts/` 下的假探针（⚠ 带 `DECLARED_METRICS` ＋ 窄入口 `load_bots_declared`）
⇒ ⇒ **判据【原样】跑在假仓上** ⇒ ⇒ **不许改判据的常量来迁就夹具**
⇒ ⇒ ⇒ **登记项写的模块名**（⚠ `bot_dispatch_probe`）⇒ ⇒ **假仓就提供同名同形的模块**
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

import declared_surface_audit as DSA  # noqa: E402
import bot_dispatch_probe as REAL_PROBE  # noqa: E402  —— 真探针（唯一实现不许复制）

#: ⚠ **假探针模块**（⚠ 形状与真探针一致：⚠ `DECLARED_METRICS` ＋ 窄入口）
#: ⚠⚠⚥ **⚠ 它必须提供【登记项里写的那个模块名】** ⇒ ⇒ 判据原样跑 ⇒ ⇒ 不许改常量
FAKE_PROBE = '''#!/usr/bin/env python3
"""⚠ 夹具用的假探针（⚠ 形状与真探针一致）。"""

DECLARED_METRICS = {
    'bot_pool.bots_declared': ('summary', 'bots_declared'),
    'bot_pool.idle_declared_bots': ('summary', 'idle_declared_bots'),
}


def load_bots_declared(root, config_rel=None):
    """⚠ 夹具：假装派工表里有 %(count)s 台。"""
    return %(count)s, None
'''

#: ⚠ **另一个假探针**（⚠ 用来制造「双认领」）
FAKE_PROBE2 = '''#!/usr/bin/env python3
"""⚠ 夹具用的第二个假探针（⚠ 用来制造同一路径被两个探针认领）。"""

DECLARED_METRICS = {
    'bot_pool.bots_declared': ('summary', 'bots_declared'),
}
'''

#: ⚠ **假方案文档**（⚠ §0.1 ＋ §7 两个口径区 ⇒ ⚠ 区外的内容不许被读成声明）
PLAN_HEAD = '''# 夹具方案文档

### 0.1 一页底片

| 指标 | 声明 |
|---|---|
| bot 池 | %(zero_one)s |

## 1. 不是口径区

〔机检 `outside.zone=999` @Mac-mini〕

## 7. 度量表

| 指标 | 声明 |
|---|---|
| 闲置 | %(seven)s |

## 8. 收尾

〔机检 `outside.tail=888` @mbp〕
'''


def _write(root, rel, text):
    path = os.path.join(root, *rel.split('/'))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)


def _claim(path, value, machine):
    """⚠ **一条声明**（⚠ 写法必须与真文档一模一样：⚠ §5.82 的形状）。"""
    return '〔机检 `%s=%s` @%s〕' % (path, value, machine)


def make_root(tmp, count=3, zero_one=None, seven=None, extra_probe=False,
              measured_error=False, extra_claim=None):
    """⚠ **造一个假仓**（⚠ 形状与真仓一致：⚠ `docs/` ＋ `scripts/`）。

    :param count: ⚠ 假探针算出来的台数（⚠ 实测值那一侧）
    :param zero_one: ⚠ §0.1 那一行的声明（⚠ 默认与 count 一致 ⇒ 不漂）
    :param seven: ⚠ §7 那一行的声明
    :param extra_probe: ⚠ **再造一个假探针**（⚠ 制造「双认领」）
    :param measured_error: ⚠ 假探针**读不到**（⚠ ⇒ 必须是 UNJUDGEABLE、不是 0）
    :param extra_claim: ⚠ 额外塞一条**没人认领**的声明
    """
    if zero_one is None:
        zero_one = _claim('bot_pool.bots_declared', count, 'Mac-mini')
    if seven is None:
        seven = _claim('bot_pool.idle_declared_bots', count, 'Mac-mini')
    body = PLAN_HEAD % {'zero_one': zero_one, 'seven': seven}
    if extra_claim:
        body = body.replace('| bot 池 |', '| 没人认领 | %s |\n| bot 池 |' % extra_claim)
    _write(tmp, 'docs/2026-10-22-GLOBAL-ITERATION-PLAN.md', body)
    probe = FAKE_PROBE % {'count': count}
    if measured_error:
        probe = probe.replace('return %s, None' % count, "return None, '读不到'")
    _write(tmp, 'scripts/bot_dispatch_probe.py', probe)
    if extra_probe:
        _write(tmp, 'scripts/other_probe.py', FAKE_PROBE2)
    return tmp


class Fixture(object):
    """⚠ **一次性假仓**（⚠ 用完就删 ⇒ ⇒ 不留垃圾）。"""

    def __init__(self, **kwargs):
        self.dir = tempfile.mkdtemp(prefix='wa102-dsa-')
        make_root(self.dir, **kwargs)

    def __enter__(self):
        return self.dir

    def __exit__(self, *exc):
        shutil.rmtree(self.dir, ignore_errors=True)
        return False


class TestFixtureShape(unittest.TestCase):
    """⚠ **夹具形状自检**（⚠ 夹具不像它要抓的形状 ⇒ ⇒ 后面每一条测试都是假的）。"""

    def test_fixture_zones_and_claims(self):
        with Fixture() as root:
            data = DSA.audit(root=root)
            s = data['summary']
            self.assertEqual(['§0.1', '§7'], s['zones'])
            # ⚠ 区外那两条不许被读成声明（⚠ §5.82：只扫当前口径区）
            self.assertNotIn('outside.zone', data['claim_map'])
            self.assertNotIn('outside.tail', data['claim_map'])
            self.assertEqual(2, s['declared_paths'])
            self.assertEqual(2, s['claimed_paths'])
            self.assertEqual(1, s['claimer_probes'])
            self.assertEqual(0, s['unclaimed_paths'])
            self.assertEqual(0, s['double_claimed_paths'])

    def test_fixture_is_machine_independent(self):
        """⚠ **hermetic 自检**（⚠ 两台机跑出来的数必须一样 ⇒ ⇒ 读数不掺机器身份）。"""
        with Fixture(count=3) as a, Fixture(count=3) as b:
            da = DSA.audit(root=a)
            db = DSA.audit(root=b)
            self.assertEqual(da['summary'], db['summary'])
            self.assertEqual(da['ci_computable'], db['ci_computable'])
            self.assertEqual(da['claim_map'], db['claim_map'])


class TestDriftDetection(unittest.TestCase):
    """⚠ **靶心**（⚠ 这一组就是本波的靶：⚠ 声明腐了必须被抓住）。"""

    def _entry(self, data, path='bot_pool.bots_declared'):
        return [c for c in data['ci_computable'] if c['path'] == path][0]

    def test_declared_differs_from_measured_is_drift(self):
        """⚠⚠⚥ **本波的真腐形状**：⚠ 声明 7 · 实测 3 ⇒ ⇒ 必须报 DRIFT 且点名机器。"""
        with Fixture(count=3,
                     zero_one=_claim('bot_pool.bots_declared', 7, 'Mac-mini')) as root:
            data = DSA.audit(root=root)
            entry = self._entry(data)
            self.assertEqual('DRIFT', entry['state'])
            self.assertEqual(['Mac-mini'], entry['drift_machines'])
            self.assertEqual(3, entry['measured'])
            self.assertEqual(1, data['summary']['ci_computable_drift'])

    def test_matching_declaration_is_intact(self):
        with Fixture(count=3) as root:
            data = DSA.audit(root=root)
            self.assertEqual('INTACT', self._entry(data)['state'])

    def test_unmeasurable_is_unjudgeable_not_zero(self):
        """⚠ **读不到 ≠ 0**（⚠ §5.60）—— ⚠ 不许折成 0、也不许说「一致」。"""
        with Fixture(count=3, measured_error=True) as root:
            data = DSA.audit(root=root)
            entry = self._entry(data)
            self.assertEqual('UNJUDGEABLE', entry['state'])
            self.assertIsNone(entry['measured'])

    def test_undecidable_value_is_not_drift(self):
        """⚠ **「不可判」不是漂**（⚠ §5.109：⚠ 那是合法的声明态 ⇒ ⇒ 但也不许说「一致」）。"""
        with Fixture(count=3,
                     zero_one=(_claim('bot_pool.bots_declared', 3, 'Mac-mini')
                               + _claim('bot_pool.bots_declared', '不可判', 'mbp'))) as root:
            data = DSA.audit(root=root)
            entry = self._entry(data)
            self.assertNotEqual('DRIFT', entry['state'])
            self.assertEqual([], entry['drift_machines'])
            self.assertEqual(['mbp'], entry['unjudgeable_machines'])

    def test_two_places_disagree_is_inconsistent(self):
        """⚠ **同一台机、同一路径、几处写的不是一个数** ⇒ ⇒ 声明面自相矛盾。"""
        with Fixture(count=3,
                     zero_one=_claim('bot_pool.bots_declared', 3, 'Mac-mini'),
                     seven=_claim('bot_pool.bots_declared', 5, 'Mac-mini')) as root:
            data = DSA.audit(root=root)
            entry = self._entry(data)
            self.assertEqual('INCONSISTENT', entry['state'])
            self.assertEqual(['Mac-mini'], entry['inconsistent_machines'])


class TestOwnershipFaces(unittest.TestCase):
    """⚠ **面 ① ② 的靶**（⚠ 没人认领与双认领都必须被点名）。"""

    def test_unclaimed_path_is_reported(self):
        with Fixture(count=3,
                     extra_claim=_claim('nobody.claims', 1, 'Mac-mini')) as root:
            data = DSA.audit(root=root)
            self.assertIn('nobody.claims', data['unclaimed'])
            self.assertEqual(1, data['summary']['unclaimed_paths'])

    def test_double_claimed_path_is_reported(self):
        with Fixture(count=3, extra_probe=True) as root:
            data = DSA.audit(root=root)
            self.assertIn('bot_pool.bots_declared', data['double_claimed'])
            self.assertEqual(1, data['summary']['double_claimed_paths'])


class TestRegistryContract(unittest.TestCase):
    """⚠ **登记契约**（⚠ 登记项的形状必须可验 ⇒ ⇒ 「谁算」不许变成「算式」）。"""

    def test_registry_entries_are_module_and_function(self):
        for path, spec in DSA.CI_COMPUTABLE.items():
            self.assertRegex(path, r'^[a-z_][a-z_0-9]*\.[a-z_][a-z_0-9]*$',
                             '登记项的键必须是声明路径形状：%s' % path)
            module, sep, func = spec.partition(':')
            self.assertTrue(sep, '登记项必须是 模块名:函数名：%s' % spec)
            self.assertTrue(module and func)

    def test_registry_target_exists(self):
        for path, spec in DSA.CI_COMPUTABLE.items():
            module, _, func = spec.partition(':')
            self.assertTrue(os.path.exists(
                os.path.join(ROOT, 'scripts', module + '.py')),
                '登记项指向的模块不存在：%s' % module)
            mod, error = DSA._load_probe(ROOT, module)
            self.assertIsNone(error, '探针模块加载不了：%s' % module)
            self.assertTrue(callable(getattr(mod, func, None)),
                            '探针里没有 %s' % func)

    def test_registry_entry_returns_value_and_error(self):
        """⚠ **读不到必须报错误**（⚠ 不许折成 0 ⇒ §5.60）。"""
        for path, spec in DSA.CI_COMPUTABLE.items():
            value, error = DSA._measure_by_registry(ROOT, spec)
            self.assertIsNone(error, '登记项 %s 报错：%s' % (path, error))
            self.assertIsInstance(value, int)

    def test_audit_value_equals_probe_own_summary(self):
        """⚠⚠⚥ **唯一实现不许复制**（⚠ §5.85）——
        ⚠ 审计算出来的数，必须等于**探针自己 summary 里那个数**
        ⇒ ⇒ **任何「两份算式」的分叉都会在这里被抓住**。"""
        probe_data = REAL_PROBE.audit(ROOT, mode='offline')
        data = DSA.audit(root=ROOT)
        entry = [c for c in data['ci_computable']
                 if c['path'] == 'bot_pool.bots_declared'][0]
        self.assertEqual(probe_data['summary']['bots_declared'], entry['measured'])


class TestRealRepo(unittest.TestCase):
    """⚠ **真仓**（⚠ 只有这一组碰真仓 ⇒ ⇒ 它证明的是「现在没腐」）。"""

    def test_current_plan_has_no_drift(self):
        """⚠⚠⚥ **CI 上的真闸**（⚠ 这一条红了 ⇒ ⇒ 就是方案腐了）。"""
        data = DSA.audit(root=ROOT)
        bad = [(c['path'], c['state']) for c in data['ci_computable']
               if c['state'] in ('DRIFT', 'INCONSISTENT')]
        self.assertEqual([], bad, '⚠⚠⚥ 方案声明与实测漂了：%s' % (bad,))

    def test_no_unclaimed_and_no_double_claimed(self):
        data = DSA.audit(root=ROOT)
        self.assertEqual([], data['unclaimed'])
        self.assertEqual([], data['double_claimed'])

    def test_accepted_red_snapshot_is_readable(self):
        """⚠ **在册红总账**（⚠ 快照必腐 ⇒ ⇒ 只断言「读得到、且分类得出」）。"""
        data = DSA.audit(root=ROOT)
        red = data['accepted_red']
        self.assertTrue(red['readable'], red['error'])
        self.assertGreater(red['total'], 0)
        self.assertGreater(red['declaration_drift_total'], 0)
        for machine in red['machines']:
            row = red['machines'][machine]
            self.assertEqual(row['total'], len(row['faces']))

    def test_render_mentions_all_four_faces(self):
        data = DSA.audit(root=ROOT)
        text = DSA.render(data)
        for needle in ('面 ①', '面 ②', '面 ③', '面 ④'):
            self.assertIn(needle, text)

    def test_json_output_is_serialisable(self):
        data = DSA.audit(root=ROOT)
        text = json.dumps(data, ensure_ascii=False, sort_keys=True)
        self.assertIn('ci_computable', text)
