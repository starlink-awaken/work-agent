# -*- coding: utf-8 -*-
"""**「门禁基线」体检** —— 合同测试（§5.171）

⚠⚠⚥⚠▣ **这一波问的是「这份基线声明此刻还成不成立」** ——
⚠ **不是「读数对不对」** ⇒ ⇒ **读数会自己变** ⇒ ⇒ **判据只能管【形状与纪律】**

⚠⚠⚥⚠▣ **⚠ 本波测到的那条真病** ——
  ⚠ **日常入口里的「在册红账本」体检恒绿** ⇒ ⇒ **它拿基线【自己】的快照跟它自己比**
  ⇒ ⇒ **⇒ 「基线有没有腐」在数据里从来没被问过** ⇒ ⇒ **⇒ 假绿**
  ⇒ ⇒ **⇒ 而能回答这件事的函数早就写好了（⚠ `machine_reading`）**
  ⇒ ⇒ **⇒ 只是没有任何调用方喂它今天的观测**

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带假探针 ＋ 假人工表 ＋ 假基线 ＋ 假观测产物
  ⇒ ⇒ **不读真仓、不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**

⚠⚠⚥⚠▣ **⚠ 夹具必须【真的像它要抓的那个形状】** ——
  ① **四个面互不相同**（⚠ 否则换位变异是等价变异 ⇒ ⇒ 必被报 MISSED）
  ② **每个面的码互不相同**（⚠ 同上）
  ③ **「基线自己那一份」必须与「更新的那一份」形状不同**（⚠ 那正是本波最关键的形状）
  ④ **悬空的调用**（⚠ 观测里有、语义段里没有）
  ⑤ **`--mode` 变体**（⚠ 它**不是**悬空的 ⇒ ⇒ 面键口径不带 `--mode`）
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
SCRIPT = ROOT / 'scripts' / 'gate_baseline_audit.py'
OIF_SCRIPT = ROOT / 'scripts' / 'opt_in_faces.py'
DR_SCRIPT = ROOT / 'scripts' / 'daily_readings.py'
RET_SCRIPT = ROOT / 'scripts' / '_retention.py'

sys.path.insert(0, str(ROOT / 'scripts'))

import gate_semantics_audit as GSA  # noqa: E402 —— 面键/红码口径的唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('gate_baseline_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GBA = load_module()


# ─────────────────────────────────────────── 夹具（⚠ 必须像真的）

#: ⚠ **假探针 A** —— ⚠ 三个面 · 三个**互不相同**的码
ALPHA_PROBE = """import argparse


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--fail-on-red', action='store_true')
    ap.add_argument('--fail-on-blue', action='store_true')
    ap.add_argument('--fail-on-green', action='store_true')
    args = ap.parse_args(argv)
    if args.fail_on_red:
        return 2
    if args.fail_on_blue:
        return 3
    if args.fail_on_green:
        return 4
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
"""

#: ⚠ **假探针 B** —— ⚠ 两个面 · 两个**互不相同**的码（⚠ 与 A 的码也不重合）
BETA_PROBE = """import argparse


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--fail-on-plain', action='store_true')
    ap.add_argument('--fail-on-other', action='store_true')
    args = ap.parse_args(argv)
    if args.fail_on_plain:
        return 5
    if args.fail_on_other:
        return 6
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
"""

INVENTORY = """# opt-in 门禁面清单

| 探针 | 面 | mini | MBP | 归类 |
|---|---|---:|---:|---|
| `alpha_probe` | `--fail-on-red` | 2 | 2 | 两机都红 |
| `alpha_probe` | `--fail-on-blue` | 0 | 0 | 绿 |
| `alpha_probe` | `--fail-on-green` | 0 | 0 | 绿 |
| `beta_probe` | `--fail-on-plain` | 5 | 5 | 两机都红 |
| `beta_probe` | `--fail-on-other` | 0 | 0 | 绿 |

## 退出码语义

| 探针 | 退出码语义 |
|---|---|
| `alpha_probe` | 2 红 · 3 蓝 · 4 绿 |
| `beta_probe` | 1 没跑起来 · 5 甲 · 6 乙 |
"""

#: ⚠ **一份观测产物**（⚠ 形状与 `opt_in_faces.py --json` 的产物一致）
def observation_payload(measured_from='2026-10-29T12:00:00Z',
                        machine='Mac-mini', results=None):
    """⚠ **造一份观测产物**（⚠ `machine` / `provenance` / `results` 三块）。

    ⚠⚠⚥ **⚠ 第一个位置参数是【时刻】不是【机器】** —— ⚠ 机器名与时刻长得不一样
      ⇒ ⇒ **⇒ 位置传参写反了 ⇒ ⇒ 基线里那一段就会以时刻为键** ⇒ ⇒ **⇒ 假绿**
    """
    if results is None:
        results = [
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-red'],
             'ran': True, 'exit_code': 2},
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-blue'],
             'ran': True, 'exit_code': 0},
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-green'],
             'ran': True, 'exit_code': 0},
            {'probe': 'beta_probe.py', 'args': ['--fail-on-plain'],
             'ran': True, 'exit_code': 5},
            {'probe': 'beta_probe.py', 'args': ['--fail-on-other'],
             'ran': True, 'exit_code': 0},
        ]
    return {
        'machine': machine,
        'provenance': {'measured_from': measured_from,
                       'machine_id': '%s-Darwin-27.0.0-arm64' % machine,
                       'machine_node': machine,
                       'os_system': 'Darwin', 'os_release': '27.0.0',
                       'os_machine': 'arm64',
                       'python_version_raw': '3.13.18'},
        'face_count': len(results),
        'nonzero': [r for r in results if r['exit_code'] not in (0, None)],
        'results': results,
    }


def build_repo(tmpdir, inventory=INVENTORY, baseline=None):
    """⚠ **造一个假仓** ⇒ ⇒ **判据只能在假仓上被测**（⚠ 不许只测真仓）。"""
    root = Path(tmpdir)
    scripts = root / 'scripts'
    docs = root / 'docs'
    scripts.mkdir(parents=True, exist_ok=True)
    docs.mkdir(parents=True, exist_ok=True)
    for name, body in (('alpha_probe.py', ALPHA_PROBE),
                       ('beta_probe.py', BETA_PROBE)):
        with io.open(str(scripts / name), 'w', encoding='utf-8') as fh:
            fh.write(body)
    with io.open(str(docs / 'OPT-IN-FACES.md'), 'w', encoding='utf-8') as fh:
        fh.write(inventory)
    if baseline is not None:
        payload = baseline if isinstance(baseline, str) else json.dumps(
            baseline, ensure_ascii=False, indent=1, sort_keys=True)
        with io.open(str(docs / 'GATE-BASELINE.json'), 'w', encoding='utf-8') as fh:
            fh.write(payload)
    return root


def write_observation(obs_dir, payload, name=None):
    """⚠ **把一份观测产物放进夹具目录**（⚠ 名字里的时刻戳要能排序）。"""
    base = Path(obs_dir)
    base.mkdir(parents=True, exist_ok=True)
    stamp = str((payload.get('provenance') or {}).get('measured_from') or 'unknown')
    stamp = stamp.replace(':', '').replace('-', '')
    path = base / (name or ('faces-%s.json' % stamp))
    with io.open(str(path), 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True))
    return path


class FixtureCase(unittest.TestCase):
    """⚠⚠⚥ **⚠ 夹具基类** —— ⚠ 每个测试拿一个【自己的】假仓 ＋ 自己的假观测目录。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='wa171-gba-')
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.obs = os.path.join(self.tmp, 'obs')
        os.makedirs(self.obs, exist_ok=True)

    def make_repo(self, **kw):
        return build_repo(self.tmp, **kw)

    def baseline_from(self, root, payload=None, now='2026-10-29T12:00:00Z'):
        """⚠ **按现状造一份基线**（⚠ 静态段来自判据自己 ⇒ ⇒ 天然对得上）。"""
        payload = payload if payload is not None else observation_payload(
            measured_from=now)
        return GSA.build_baseline(str(root), now, [payload])

    def reading(self, root, now='2026-11-01T12:00:00Z', **kw):
        return GBA.audit(root=str(root), obs_dir=self.obs, now=now, **kw)


# ─────────────────────────────────────────── 四个面

class FaceTest(FixtureCase):
    """⚠⚠⚥ **⚠ 四个面各报各的** —— ⚠ 不许折成一个数。"""

    def test_the_four_faces_are_reported_separately(self):
        """⚠ **四个面都要在**（⚠ 折成一个「基线状态」就看不见是哪一面坏的）。"""
        root = self.make_repo(baseline=self.baseline_from(self.make_repo()))
        data = self.reading(root)
        self.assertEqual(sorted(data['faces']),
                         ['freshness', 'internal', 'static', 'today'])

    def test_the_freshness_face_reports_the_declared_age(self):
        """⚠ **陈旧度面** ⇒ ⇒ **基线声明多久了**（⚠ 不许折成 0）。"""
        root = build_repo(os.path.join(self.tmp, 'r1'))
        baseline = self.baseline_from(root)
        root = build_repo(os.path.join(self.tmp, 'r1b'), baseline=baseline)
        data = self.reading(root)
        fresh = data['faces']['freshness']
        self.assertEqual(fresh['declared_at'], '2026-10-29T12:00:00Z')
        self.assertAlmostEqual(fresh['declared_age_days'], 3.0, places=1)
        self.assertEqual(fresh['max_age_days'], GBA.DEFAULT_MAX_AGE_DAYS)

    def test_the_freshness_face_reports_every_machine(self):
        """⚠ **每台机一条**（⚠ 两台机的观测时刻不一样 ⇒ ⇒ 不许只报一个）。"""
        root = build_repo(os.path.join(self.tmp, 'r2'))
        baseline = self.baseline_from(root)
        root = build_repo(os.path.join(self.tmp, 'r2b'), baseline=baseline)
        data = self.reading(root)
        self.assertEqual(sorted(data['faces']['freshness']['machines']),
                         ['Mac-mini'])

    def test_the_static_face_compares_with_the_source(self):
        """⚠ **静态段面** ⇒ ⇒ **基线的语义段 vs 源码推导**。"""
        root = build_repo(os.path.join(self.tmp, 'r3'))
        baseline = self.baseline_from(root)
        root = build_repo(os.path.join(self.tmp, 'r3b'), baseline=baseline)
        data = self.reading(root)
        self.assertEqual(data['faces']['static']['state'], GBA.MATCH)
        self.assertEqual(data['faces']['static']['drifted'], [])

    def test_the_static_face_names_a_drifted_face(self):
        """⚠ **漂了要逐条点名**（⚠ 不许只报一个数）。"""
        root = build_repo(os.path.join(self.tmp, 'r4'))
        baseline = self.baseline_from(root)
        key = 'alpha_probe::--fail-on-red'
        baseline['semantics'][key]['red_codes'] = [99]
        root = build_repo(os.path.join(self.tmp, 'r4b'), baseline=baseline)
        data = self.reading(root)
        self.assertEqual(data['faces']['static']['state'], GBA.DRIFT)
        self.assertIn(key, data['faces']['static']['drifted'])

    def test_the_internal_face_recomputes_the_ledger(self):
        """⚠ **内部自洽面** ⇒ ⇒ **登记的红 vs 按活表口径重算的红**。"""
        root = build_repo(os.path.join(self.tmp, 'r5'))
        baseline = self.baseline_from(root)
        root = build_repo(os.path.join(self.tmp, 'r5b'), baseline=baseline)
        data = self.reading(root)
        entry = data['faces']['internal']['conservation']['Mac-mini']
        self.assertEqual(entry['stored'], entry['recomputed'])
        self.assertEqual(entry['state'], 'CONSISTENT')

    def test_the_internal_face_names_a_dangling_call(self):
        """⚠ **悬空的调用要逐条点名**（⚠ 观测里有、语义段里没有）。"""
        root = build_repo(os.path.join(self.tmp, 'r6'))
        baseline = self.baseline_from(root)
        baseline['observed']['Mac-mini']['calls']['ghost_probe::--fail-on-x'] = {
            'probe': 'ghost_probe', 'flag': '--fail-on-x',
            'args': ['--fail-on-x'], 'exit_code': 3, 'ran': True,
        }
        root = build_repo(os.path.join(self.tmp, 'r6b'), baseline=baseline)
        data = self.reading(root)
        dangling = data['faces']['internal']['dangling_calls']['Mac-mini']
        self.assertEqual(len(dangling), 1)
        self.assertEqual(dangling[0]['key'], 'ghost_probe::--fail-on-x')

    def test_an_internally_inconsistent_ledger_is_drift(self):
        """⚠⚠⚥⚠▣ **⚠ 内部不自洽 ⇒ ⇒ `DRIFT`**（⚠ 不许折成「自洽」）。

        ⚠ **为什么这一项必须有**：⚠ 面 ④ 的「守恒」拿的是基线**自己**的观测
        ⇒ ⇒ **⇒ 它天生自洽** ⇒ ⇒ **⇒ 不自洽只能来自「登记的那条对不上重算的那条」**
        ⇒ ⇒ **⇒ 少了这一项 ⇒ ⇒ 「内部不自洽」那一支就是死代码**
        """
        root = build_repo(os.path.join(self.tmp, 'r8'))
        baseline = self.baseline_from(root)
        # ⚠ **少登记一条** ⇒ ⇒ 重算出来的那条就是「漏登的真红」
        baseline['accepted_red']['Mac-mini'] = [
            key for key in baseline['accepted_red']['Mac-mini']
            if key != 'alpha_probe::--fail-on-red']
        root = build_repo(os.path.join(self.tmp, 'r8b'), baseline=baseline)
        data = self.reading(root)
        internal = data['faces']['internal']
        self.assertEqual(internal['state'], GBA.DRIFT)
        entry = internal['conservation']['Mac-mini']
        self.assertIn('alpha_probe::--fail-on-red', entry['unregistered'])
        self.assertEqual(data['verdict'], GBA.DRIFT)
        self.assertIn('INTERNAL_DRIFT', data['conditions'])

    def test_a_mode_variant_is_not_dangling(self):
        """⚠⚠⚥ **⚠ `--mode` 变体【不是】悬空的** —— ⚠ 面键口径不带 `--mode`。

        ⚠ **同一个面的两种拼法是同一件事**（⚠ §5.153 的老坑）
        ⇒ ⇒ **⇒ 把它当悬空 ⇒ ⇒ 就是把「同一件事」当成「两件事」**
        """
        root = build_repo(os.path.join(self.tmp, 'r7'))
        baseline = self.baseline_from(root)
        baseline['observed']['Mac-mini']['calls'][
            'alpha_probe::--mode all --fail-on-red'] = {
                'probe': 'alpha_probe', 'flag': '--fail-on-red',
                'args': ['--mode', 'all', '--fail-on-red'],
                'exit_code': 2, 'ran': True,
            }
        root = build_repo(os.path.join(self.tmp, 'r7b'), baseline=baseline)
        data = self.reading(root)
        self.assertEqual(data['faces']['internal']['dangling_calls']['Mac-mini'],
                         [])


# ─────────────────────────────────────────── 四态

class VerdictTest(FixtureCase):
    """⚠⚠⚥ **⚠ 四态不许折** —— ⚠ `UNJUDGEABLE` ≠ `INTACT`。"""

    def test_a_missing_baseline_is_broken(self):
        """⚠ **基线读不到 ⇒ `BROKEN`**（⚠ 不许折成「不可判」）。"""
        root = build_repo(os.path.join(self.tmp, 'v1'))
        data = self.reading(root)
        self.assertEqual(data['verdict'], GBA.BROKEN)
        self.assertIn('BASELINE_UNREADABLE', data['conditions'])

    def test_no_observation_is_unjudgeable_not_intact(self):
        """⚠⚠⚥⚠▣ **⚠ 没有更新的观测 ⇒ ⇒ `UNJUDGEABLE`**（⚠ 不许折成「没腐」）。"""
        root = build_repo(os.path.join(self.tmp, 'v2'))
        root = build_repo(os.path.join(self.tmp, 'v2b'),
                          baseline=self.baseline_from(root))
        data = self.reading(root)
        self.assertEqual(data['verdict'], GBA.UNJUDGEABLE)
        self.assertIn('NO_FRESH_OBSERVATION', data['conditions'])

    def test_the_baselines_own_observation_does_not_count_as_today(self):
        """⚠⚠⚥⚠▣ **⚠⚠⚥ 本波最关键的形状** ——
        ⚠ **基线自己那一份观测不算「今天」** ⇒ ⇒ **比的是它自己** ⇒ ⇒ **那个绿灯不作数**
        """
        root = build_repo(os.path.join(self.tmp, 'v3'))
        payload = observation_payload(measured_from='2026-10-29T12:00:00Z')
        baseline = self.baseline_from(root, payload)
        root = build_repo(os.path.join(self.tmp, 'v3b'), baseline=baseline)
        write_observation(self.obs, payload)
        data = self.reading(root)
        self.assertEqual(data['verdict'], GBA.UNJUDGEABLE)
        self.assertEqual(data['faces']['today']['state'],
                         GBA.NO_FRESH_OBSERVATION)
        reasons = [row.get('reason') for row in data['faces']['today']['skipped']]
        self.assertTrue(any('比的是自己' in str(r) for r in reasons), reasons)

    def test_an_older_observation_does_not_count_as_today(self):
        """⚠ **比基线旧的那一份不算「今天」**（⚠ 比它更旧就更不算）。"""
        root = build_repo(os.path.join(self.tmp, 'v4'))
        baseline = self.baseline_from(root,
                                      observation_payload('2026-10-29T12:00:00Z'))
        root = build_repo(os.path.join(self.tmp, 'v4b'), baseline=baseline)
        write_observation(self.obs,
                          observation_payload('2026-10-28T12:00:00Z'))
        data = self.reading(root)
        self.assertEqual(data['verdict'], GBA.UNJUDGEABLE)

    def test_a_newer_observation_that_agrees_is_intact(self):
        """⚠ **对得上 ⇒ `INTACT`**。"""
        root = build_repo(os.path.join(self.tmp, 'v5'))
        baseline = self.baseline_from(root,
                                      observation_payload('2026-10-29T12:00:00Z'))
        root = build_repo(os.path.join(self.tmp, 'v5b'), baseline=baseline)
        write_observation(self.obs,
                          observation_payload('2026-11-01T12:00:00Z'))
        data = self.reading(root)
        self.assertEqual(data['verdict'], GBA.INTACT)
        self.assertEqual(data['summary']['new_red'], 0)

    def test_a_newer_observation_with_a_new_red_is_drift(self):
        """⚠ **出现新红 ⇒ `DRIFT`**（⚠ 且**逐条点名**）。"""
        root = build_repo(os.path.join(self.tmp, 'v6'))
        baseline = self.baseline_from(root,
                                      observation_payload('2026-10-29T12:00:00Z'))
        root = build_repo(os.path.join(self.tmp, 'v6b'), baseline=baseline)
        newer = observation_payload('2026-11-01T12:00:00Z', results=[
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-red'],
             'ran': True, 'exit_code': 2},
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-blue'],
             'ran': True, 'exit_code': 3},
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-green'],
             'ran': True, 'exit_code': 0},
            {'probe': 'beta_probe.py', 'args': ['--fail-on-plain'],
             'ran': True, 'exit_code': 5},
            {'probe': 'beta_probe.py', 'args': ['--fail-on-other'],
             'ran': True, 'exit_code': 0},
        ])
        write_observation(self.obs, newer)
        data = self.reading(root)
        self.assertEqual(data['verdict'], GBA.DRIFT)
        self.assertIn('NEW_RED', data['conditions'])
        self.assertEqual(data['summary']['new_red'], 1)
        self.assertIn('alpha_probe::--fail-on-blue',
                      data['faces']['today']['machines']['Mac-mini']['new_red'])


# ─────────────────────────────────────────── 两个数不许折

class TwoNumbersTest(FixtureCase):
    """⚠⚠⚥ **⚠ 「新红」与「该销账」不是一回事** ⇒ ⇒ 两个数分开报。"""

    def _drifted(self):
        root = build_repo(os.path.join(self.tmp, 'n1'))
        baseline = self.baseline_from(root,
                                      observation_payload('2026-10-29T12:00:00Z'))
        root = build_repo(os.path.join(self.tmp, 'n1b'), baseline=baseline)
        newer = observation_payload('2026-11-01T12:00:00Z', results=[
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-red'],
             'ran': True, 'exit_code': 0},
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-blue'],
             'ran': True, 'exit_code': 3},
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-green'],
             'ran': True, 'exit_code': 0},
            {'probe': 'beta_probe.py', 'args': ['--fail-on-plain'],
             'ran': True, 'exit_code': 0},
            {'probe': 'beta_probe.py', 'args': ['--fail-on-other'],
             'ran': True, 'exit_code': 0},
        ])
        write_observation(self.obs, newer)
        return root

    def test_new_red_and_no_longer_red_are_two_numbers(self):
        """⚠ **新红 1 ＋ 该销账 2 ⇒ ⇒ 两个数不许折成一个**。"""
        root = self._drifted()
        data = self.reading(root)
        self.assertEqual(data['summary']['new_red'], 1)
        self.assertEqual(data['summary']['accounts_stale'], 2)

    def test_the_two_conditions_are_reported_separately(self):
        """⚠ **`NEW_RED` 与 `ACCOUNTS_STALE` 是两个条件**（⚠ 读者要能分开看）。"""
        root = self._drifted()
        data = self.reading(root)
        self.assertIn('NEW_RED', data['conditions'])
        self.assertIn('ACCOUNTS_STALE', data['conditions'])

    def test_the_stale_accounts_are_named_one_by_one(self):
        """⚠ **该销账的要逐条点名**（⚠ 不许只给一个数）。"""
        root = self._drifted()
        data = self.reading(root)
        entry = data['faces']['today']['machines']['Mac-mini']
        self.assertEqual(entry['no_longer_red'],
                         ['alpha_probe::--fail-on-red',
                          'beta_probe::--fail-on-plain'])


# ─────────────────────────────────────────── 陈旧度不改变裁决

class FreshnessTest(FixtureCase):
    """⚠ **陈旧度是账本卫生，不是事故** ⇒ ⇒ **它进条件、不进裁决**。"""

    def test_a_stale_baseline_does_not_break_an_aligned_verdict(self):
        """⚠⚠⚥⚠▣ **⚠ 基线很旧、但仍与今天的观测对得上 ⇒ ⇒ 裁决仍是 `INTACT`**。

        ⚠ **为什么**：⚠ 这份基线的用途是「把【已知的老红】与【新事故】分开」
        ⇒ ⇒ **⇒ 只要它还对得上，它就还能用** ⇒ ⇒ **⇒ 年龄不该改变裁决**
        """
        root = build_repo(os.path.join(self.tmp, 'f1'))
        baseline = self.baseline_from(root,
                                      observation_payload('2026-10-29T12:00:00Z'))
        root = build_repo(os.path.join(self.tmp, 'f1b'), baseline=baseline)
        write_observation(self.obs,
                          observation_payload('2026-11-01T12:00:00Z'))
        data = self.reading(root, now='2026-12-01T12:00:00Z')
        self.assertEqual(data['faces']['freshness']['state'], GBA.STALE)
        self.assertIn('FRESHNESS_STALE', data['conditions'])
        self.assertEqual(data['verdict'], GBA.INTACT)

    def test_a_missing_timestamp_is_unknown_not_fresh(self):
        """⚠ **读不到时刻 ⇒ ⇒ `UNKNOWN`**（⚠ 不许折成「新鲜」）。"""
        root = build_repo(os.path.join(self.tmp, 'f2'))
        baseline = self.baseline_from(root)
        del baseline['declared_at']
        root = build_repo(os.path.join(self.tmp, 'f2b'), baseline=baseline)
        data = self.reading(root)
        self.assertEqual(data['faces']['freshness']['declared_state'],
                         GBA.UNKNOWN)


# ─────────────────────────────────────────── 纪律（形状判据）

class DisciplineTest(unittest.TestCase):
    """⚠⚠⚥ **⚠ 形状判据一律用 AST**（⚠ 按文本扫会假红）。"""

    def _tree(self, path):
        return ast.parse(Path(path).read_text(encoding='utf-8'))

    def test_the_script_declares_no_fail_on_flag(self):
        """⚠ **不许声明任何 `--fail-on-*`**（⚠ ⇒ ⇒ 门禁面仍 41）。"""
        text = SCRIPT.read_text(encoding='utf-8')
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
            if name != 'add_argument':
                continue
            for arg in node.args:
                if (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                        and arg.value.startswith('--fail-on-')):
                    self.fail('⚠⚠⚥ 新判据声明了判红旗标：%s' % arg.value)

    def test_the_script_is_not_a_probe(self):
        """⚠ **文件名不许是 `*_probe.py`**（⚠ ⇒ ⇒ 探针数仍 13）。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_the_exit_code_is_always_zero(self):
        """⚠ **只产读数、不判红** ⇒ ⇒ **退出码恒 0**（⚠ 红不红由裁决说）。"""
        self.assertIn('    return 0\n', SCRIPT.read_text(encoding='utf-8'))

    def test_the_script_never_writes_a_file(self):
        """⚠ **只读**（⚠ 形状判据：⚠ 不许出现写文件的调用）。"""
        tree = self._tree(SCRIPT)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, 'attr', None)
            if name in ('write_text', 'unlink', 'rmtree'):
                self.fail('⚠⚠⚥ 只读判据不许写文件：%s' % name)

    def test_the_face_key_is_not_reimplemented(self):
        """⚠⚠⚥⚠▣ **⚠ 唯一实现不许复制** —— ⚠ 面键不许在本文件里另拼一遍。

        ⚠ **形状判据**：⚠ 本文件不许出现把「探针」与「旗标」用 `::` 拼起来的表达式
        ⇒ ⇒ **⇒ 那是「面键」的第二副面孔**
        """
        tree = self._tree(SCRIPT)
        for node in ast.walk(tree):
            if not isinstance(node, ast.BinOp):
                continue
            if not isinstance(node.op, ast.Add):
                continue
            if not (isinstance(node.left, ast.Constant)
                    and node.left.value == '::'):
                continue
            self.fail('⚠⚠⚥ 本文件里另拼了一份面键（第 %d 行）' % node.lineno)

    def test_the_red_criteria_come_from_the_single_source(self):
        """⚠ **红码口径引 `gate_semantics_audit`**（⚠ 不许自己重算）。"""
        tree = self._tree(SCRIPT)
        called = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = getattr(node.func, 'attr', None)
                if name:
                    called.add(name)
        self.assertIn('machine_reading', called)
        self.assertIn('face_key', called)

    def test_the_conservation_comes_from_the_ledger_audit(self):
        """⚠ **内部守恒引 `accepted_red_link_audit`**（⚠ 不许自己重算一遍）。"""
        text = SCRIPT.read_text(encoding='utf-8')
        self.assertIn('import accepted_red_link_audit as arl', text)
        self.assertIn('arl.face_conservation', text)

    def test_the_four_states_are_all_defined(self):
        """⚠ **四态都在**（⚠ 少一个就是折了）。"""
        for name in ('INTACT', 'DRIFT', 'BROKEN', 'UNJUDGEABLE'):
            self.assertTrue(hasattr(GBA, name), name)

    def test_the_three_counts_are_not_folded_into_one(self):
        """⚠⚠⚥⚠▣ **⚠ 三个数不许折成一个** —— ⚠ 「在册红 / 新红 / 该销账」。

        ⚠ **形状判据**：⚠ `machine_reading` 那三个键不许在本文件里被并成一个
        """
        tree = self._tree(SCRIPT)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Subscript):
                continue
            key = node.slice
            if not (isinstance(key, ast.Constant) and isinstance(key.value, str)):
                continue
            self.assertNotEqual(key.value, 'red',
                                '⚠⚠⚥ 把三个数折成了一个「红」')


class RealRepoTest(unittest.TestCase):
    """⚠⚠⚥ **⚠ 真仓断言只钉关系**（⚠ 不钉绝对数）—— ⚠ 绝对数会随仓长大而腐。"""

    def test_the_real_repo_has_a_baseline_with_both_halves(self):
        """⚠ **真仓里那份基线有静态段 ＋ 机器段**（⚠ 缺一半就不成立）。"""
        ledger = GSA.read_baseline(str(ROOT))[0]
        self.assertIsNotNone(ledger)
        self.assertTrue(ledger.get('semantics'))
        self.assertTrue(ledger.get('observed'))

    def test_the_real_repo_baseline_matches_the_source(self):
        """⚠ **真仓里那份基线的静态段与源码对得上**（⚠ 关系，不是绝对数）。"""
        reading = GBA.audit(root=str(ROOT), obs_dir='/nonexistent-obs-dir')
        self.assertEqual(reading['faces']['static']['state'], GBA.MATCH)

    def test_the_real_repo_without_observations_is_unjudgeable(self):
        """⚠⚠⚥⚠▣ **⚠ 真仓上「没有今天的观测」⇒ ⇒ 不可判**（⚠ 不许折成「没腐」）。"""
        reading = GBA.audit(root=str(ROOT), obs_dir='/nonexistent-obs-dir')
        self.assertEqual(reading['verdict'], GBA.UNJUDGEABLE)


# ─────────────────────────────────────────── 观测产物那一环

class ObservationArtifactTest(FixtureCase):
    """⚠⚠⚥⚠▣ **⚠ 「今天」这个输入必须真的存在** —— ⚠ 产物那一环。"""

    def test_the_artifact_is_pure_json(self):
        """⚠⚠⚥⚠▣ **⚠ 产物必须是【纯 JSON】**。

        ⚠ **为什么**：⚠ stdout 上那份前面混了逐面进度行 ⇒ ⇒ 整份文件不是合法 JSON
        ⇒ ⇒ **⇒ `red_attribution_audit` 那条读不动它** ⇒ ⇒ **⇒ 同一个洞**
        """
        import opt_in_faces
        payload = observation_payload()
        out = opt_in_faces.write_observation(payload, self.obs, keep=14)
        self.assertTrue(out['path'])
        # ⚠⚠⚥ **⚠ 先断言【不是空的】** —— ⚠ 否则「写了个空文件」会以异常形式被发现
        #   ⇒ ⇒ **⇒ 那是【假抓住】**（⚠ §5.115 的 `CRASH` 那一类）
        self.assertGreater(os.path.getsize(out['path']), 0,
                           '⚠⚠⚥ 产物是空的 ⇒ ⇒ 那不是「有产物」')
        with io.open(out['path'], encoding='utf-8') as fh:
            loaded = json.load(fh)
        self.assertEqual(loaded['machine'], 'Mac-mini')

    def test_the_artifact_carries_its_provenance(self):
        """⚠ **产物必须带出处**（⚠ 没有出处 ⇒ ⇒ 「今天是哪一刻」无从判断）。"""
        import opt_in_faces
        payload = observation_payload(measured_from='2026-11-01T12:00:00Z')
        out = opt_in_faces.write_observation(payload, self.obs, keep=14)
        with io.open(out['path'], encoding='utf-8') as fh:
            loaded = json.load(fh)
        self.assertEqual(loaded['provenance']['measured_from'],
                         '2026-11-01T12:00:00Z')
        self.assertEqual(loaded['provenance']['machine_node'], 'Mac-mini')

    def test_the_latest_pointer_is_written_too(self):
        """⚠ **`latest.json` 也要有**（⚠ 读者要能一眼看到今天那一份）。"""
        import opt_in_faces
        payload = observation_payload()
        opt_in_faces.write_observation(payload, self.obs, keep=14)
        latest = os.path.join(self.obs, 'latest.json')
        self.assertTrue(os.path.isfile(latest))

    def test_the_latest_pointer_holds_the_payload_too(self):
        """⚠⚠⚥⚠▣ **⚠ `latest.json` 不许只是【存在】** —— ⚠ 它得【装着那份产物】。

        ⚠ **为什么这一项必须有**：⚠ `open(..., 'w')` **会把文件建出来**
        ⇒ ⇒ **⇒ 所以「文件在」这件事【写空文件也满足】** ⇒ ⇒ **⇒ 光查存在性是抓不住的**
        ⇒ ⇒ **⇒ 必须查内容**
        """
        import opt_in_faces
        payload = observation_payload(measured_from='2026-11-01T12:00:00Z')
        opt_in_faces.write_observation(payload, self.obs, keep=14)
        latest = os.path.join(self.obs, 'latest.json')
        self.assertTrue(os.path.isfile(latest))
        self.assertGreater(os.path.getsize(latest), 0,
                           '⚠⚠⚥ `latest.json` 是空的 ⇒ ⇒ 读者看不到今天那一份')
        with io.open(latest, encoding='utf-8') as fh:
            loaded = json.load(fh)
        self.assertEqual(loaded['provenance']['measured_from'],
                         '2026-11-01T12:00:00Z')

    def test_the_retention_receipt_does_not_lie_about_what_is_left(self):
        """⚠⚠⚥⚠▣ **⚠ 回执说的「还剩几个」必须等于【那一族】盘上真的有几个**。

        ⚠ **口径**：⚠ 「还剩几个」说的是**那一族**（⚠ `faces-*.json`）
          ⇒ ⇒ **⇒ 不含 `latest.json`**（⚠ 它是另一个名字、不是 family's 一员）

        ⚠ **为什么这一项必须有**：⚠ 「剪的范围扩大成整个目录」那种变异
        ⇒ ⇒ **只会让【回执里的数】与【盘上的数】对不上**
        ⇒ ⇒ **⇒ 光查「剪了哪些」抓不住它** ⇒ ⇒ **⇒ 必须两边对账**
        """
        import opt_in_faces
        for index in range(8):
            payload = observation_payload(
                measured_from='2026-11-%02dT12:00:00Z' % (index + 1))
            out = opt_in_faces.write_observation(payload, self.obs, keep=3)
        on_disk = len([n for n in os.listdir(self.obs)
                       if n.startswith('faces-')])
        self.assertEqual(out['retention']['remaining'], on_disk,
                         '⚠⚠⚥ 留存回执说还剩 %d 个 · 盘上其实有 %d 个'
                         % (out['retention']['remaining'], on_disk))

    def test_the_state_dirs_live_under_the_declared_state_root(self):
        """⚠⚠⚥⚠▣ **⚠ 状态目录的落点必须在 `~/.local/state/` 底下**。

        ⚠ **为什么这一项必须是【形状】而不是【相对仓根】** ——
          ⚠ 合同测试跑在**临时副本**里 ⇒ ⇒ 「相对仓根」这件事在副本上不成立
          ⇒ ⇒ **⇒ 而「落在状态根底下」在哪儿都成立** ⇒ ⇒ **⇒ 它才抓得住那种变异**
        """
        import daily_readings
        import opt_in_faces
        state_root = os.path.join(os.path.expanduser('~'), '.local', 'state')
        for label, raw in (('daily_readings', daily_readings.DEFAULT_OUT_DIR),
                           ('opt_in_faces', opt_in_faces.DEFAULT_OBS_DIR)):
            with self.subTest(script=label):
                self.assertTrue(os.path.abspath(os.path.expanduser(raw))
                                .startswith(os.path.abspath(state_root)),
                                '⚠⚠⚥ %s 的落点不在状态根底下：%s' % (label, raw))

    def test_the_retention_is_capped(self):
        """⚠⚠⚥ **⚠ 留存封顶**（⚠ 不封顶 ⇒ ⇒ 一年几百 MB）。"""
        import opt_in_faces
        for index in range(20):
            payload = observation_payload(
                measured_from='2026-11-%02dT12:00:00Z' % (index + 1))
            opt_in_faces.write_observation(payload, self.obs, keep=5)
        files = [n for n in os.listdir(self.obs) if n.startswith('faces-')]
        self.assertLessEqual(len(files), 5)

    def test_the_pruned_ones_are_reported(self):
        """⚠⚠⚥ **⚠ 剪了哪几个必须写出来**（⚠ 不许静默删）。"""
        import opt_in_faces
        for index in range(8):
            payload = observation_payload(
                measured_from='2026-11-%02dT12:00:00Z' % (index + 1))
            out = opt_in_faces.write_observation(payload, self.obs, keep=3)
        self.assertTrue(out['retention']['pruned'])
        self.assertEqual(out['retention']['pruned_count'],
                         len(out['retention']['pruned']))

    def test_the_latest_pointer_is_never_pruned(self):
        """⚠ **不许剪 `latest.json`**（⚠ 剪掉它就等于剪掉今天）。"""
        import opt_in_faces
        for index in range(8):
            payload = observation_payload(
                measured_from='2026-11-%02dT12:00:00Z' % (index + 1))
            opt_in_faces.write_observation(payload, self.obs, keep=3)
        self.assertTrue(os.path.isfile(os.path.join(self.obs, 'latest.json')))

    def test_the_artifact_lands_outside_the_repo(self):
        """⚠⚠⚥ **⚠ 落点必须在仓外**（⚠ 那是一份读数、不是声明）。"""
        import opt_in_faces
        try:
            Path(opt_in_faces.DEFAULT_OBS_DIR).expanduser().relative_to(ROOT)
        except ValueError:
            return
        self.fail('⚠ 观测产物的默认落点在仓内：%s' % opt_in_faces.DEFAULT_OBS_DIR)

    def test_the_default_out_dir_of_the_readings_bundle_is_outside_the_repo(self):
        """⚠ **读数包的落点也不许在仓内**（⚠ 同族）。"""
        import daily_readings
        try:
            Path(daily_readings.DEFAULT_OUT_DIR).expanduser().relative_to(ROOT)
        except ValueError:
            return
        self.fail('⚠ 读数包的默认落点在仓内：%s'
                  % daily_readings.DEFAULT_OUT_DIR)

    def test_the_retention_policy_has_one_implementation(self):
        """⚠⚠⚥⚠▣ **⚠ 留存策略不许两份实现**（⚠ 唯一实现不许复制）。

        ⚠ **形状判据**：⚠ 两族都引 `scripts/_retention.py` ⇒ ⇒ **不许各自剪**
        """
        import daily_readings
        import _retention
        self.assertTrue(hasattr(_retention, 'prune_family'))
        self.assertTrue(hasattr(_retention, 'retention_receipt'))
        dr_text = DR_SCRIPT.read_text(encoding='utf-8')
        oif_text = OIF_SCRIPT.read_text(encoding='utf-8')
        self.assertIn('_retention.prune_family', dr_text)
        self.assertIn('_retention.prune_family', oif_text)
        # ⚠ **不许有一族自己剪**（⚠ 那就是第二副面孔）
        self.assertNotIn("base.glob('readings-*.json')", dr_text)
        self.assertNotIn("base.glob('faces-*.json')", oif_text)
        self.assertTrue(callable(daily_readings.prune_bundles))


if __name__ == '__main__':
    unittest.main()
