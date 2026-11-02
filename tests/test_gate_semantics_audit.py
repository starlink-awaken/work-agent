# -*- coding: utf-8 -*-
"""**「门禁面退出码语义」体检** —— 合同测试（§5.143）

⚠⚠⚥⚠▣ **这一波问的是「41 个面【红】的时候，退出码是多少」** ——
⚠ **退出码的含义逐探针不同** ⇒ ⇒ **「非零」不能当「红」** ⇒ ⇒ **⇒ 而「哪个码算红」此前只有一张人工表**

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带假探针 ＋ 假人工表 ＋ 假基线
  ⇒ ⇒ **不读真仓、不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**

⚠⚠⚥⚠▣ **⚠ 夹具必须【真的像它要抓的那个形状】** ——
  ① **正面命中**（⚠ `if args.flag:` ⇒ ⇒ 那个码就是它守着的）
  ② **负面命中**（⚠ `if not args.flag:` ⇒ ⇒ **那不是它守着的** ⇒ ⇒ 那是「旗标不在」的那条路）
  ③ **`elif` 形态**（⚠ ⚠ `elif` 挂在上一条的 `orelse` 上 ⇒ ⇒ **上一条不守它**）
  ④ **`sys.exit(N)` 形态**（⚠ 不是 `return N`）
  ⑤ **非字面量返回**（⚠ ⇒ ⇒ **不可判** ⇒ ⇒ 不许折成「没红」）
  ⑥ **读不到的源码**（⚠ ⇒ ⇒ **不可判** ⇒ ⇒ 不许折成「零个红码」）
  ⑦ **码在段尾的陷阱**（⚠ 「读数被当成 0」里的那个 0 **不是码**）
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
SCRIPT = ROOT / 'scripts' / 'gate_semantics_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))

from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('gate_semantics_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GSA = load_module()


def _pcp_row_shape():
    """⚠ §5.118 那份的清单行形状（⚠ 只为断言「引的是同一份」而取一次）。"""
    import plan_coverage_probe
    return plan_coverage_probe.INVENTORY_ROW_RE


# ─────────────────────────────────────────── 夹具（⚠ 必须像真的）

#: ⚠ **假探针 A** —— ⚠ 三个面 · 三个**互不相同**的码（⚠ 数值相同 ⇒ 换位变异是等价变异）
ALPHA_PROBE = """import argparse
import sys


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--fail-on-red', action='store_true')
    ap.add_argument('--fail-on-blue', action='store_true')
    ap.add_argument('--fail-on-green', action='store_true')
    args = ap.parse_args(argv)
    if args.fail_on_red:
        return 2
    if args.fail_on_blue:
        if True:
            return 3
    if args.fail_on_green:
        print('green', file=sys.stderr)
        return 4
    return 0


if __name__ == '__main__':
    sys.exit(main())
"""

#: ⚠ **假探针 B** —— ⚠ 五个**互不相同**的码 ＋ 一个负面命中 ＋ 一个非字面量
BETA_PROBE = """import argparse
import sys


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--fail-on-plain', action='store_true')
    ap.add_argument('--fail-on-negated', action='store_true')
    ap.add_argument('--fail-on-first', action='store_true')
    ap.add_argument('--fail-on-elif', action='store_true')
    ap.add_argument('--fail-on-exit', action='store_true')
    args = ap.parse_args(argv)
    if args.fail_on_plain:
        return 5
    if not args.fail_on_negated:
        return 6
    if args.fail_on_first:
        return 7
    elif args.fail_on_elif:
        return 8
    if args.fail_on_exit:
        sys.exit(9)
    return 1


if __name__ == '__main__':
    sys.exit(main())
"""


#: ⚠ **假探针 C** —— ⚠ **推不出码**（⚠ 非字面量返回）⇒ ⇒ **不可判**
GAMMA_PROBE = """import argparse
import sys


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--fail-on-weird', action='store_true')
    args = ap.parse_args(argv)
    if args.fail_on_weird:
        code = 10
        return code
    return 0


if __name__ == '__main__':
    sys.exit(main())
"""


#: ⚠ **假人工表** —— ⚠ 九个面 ＋ 两个语义行（⚠ 结构与真表同形）
INVENTORY = """# opt-in 门禁面清单

| 探针 | 面 | mini | MBP | 归类 |
|---|---|---:|---:|---|
| `alpha_probe` | `--fail-on-red` | 2 | 2 | 绿 |
| `alpha_probe` | `--fail-on-blue` | 0 | 0 | 绿 |
| `alpha_probe` | `--fail-on-green` | 4 | 0 | 绿 |
| `beta_probe` | `--fail-on-plain` | 5 | 5 | 两机都红 |
| `beta_probe` | `--fail-on-negated` | 1 | 1 | 旗标不在 ⇒ 落到兜底 |
| `beta_probe` | `--fail-on-first` | 7 | 7 | 两机都红 |
| `beta_probe` | `--fail-on-elif` | 8 | 8 | 两机都红 |
| `beta_probe` | `--fail-on-exit` | 9 | 0 | 绿 |

## 退出码语义

| 探针 | 退出码语义 |
|---|---|
| `alpha_probe` | 2 红 · 3 蓝 · 4 绿 |
| `beta_probe` | 1 没跑起来 · 5 甲 · 6 旗标不在时 · 7 乙 · 8 丙 · 9 丁 |
"""


def build_repo(tmpdir, inventory=INVENTORY, baseline=None,
               probes=None, with_inventory=True):
    """⚠ **造一个假仓** ⇒ ⇒ **判据只能在假仓上被测**（⚠ 不许只测真仓）。

    ⚠ `root` 可注入是这条判据能测的前提 ——
    ⚠ 否则「多长了一个面会怎样」「基线腐了会怎样」这些形状**根本测不了**
    """
    root = Path(tmpdir)
    scripts = root / 'scripts'
    docs = root / 'docs'
    scripts.mkdir(parents=True, exist_ok=True)
    docs.mkdir(parents=True, exist_ok=True)
    files = probes if probes is not None else {
        'alpha_probe.py': ALPHA_PROBE,
        'beta_probe.py': BETA_PROBE,
    }
    for name, body in files.items():
        with io.open(str(scripts / name), 'w', encoding='utf-8') as fh:
            fh.write(body)
    if with_inventory:
        with io.open(str(docs / 'OPT-IN-FACES.md'), 'w', encoding='utf-8') as fh:
            fh.write(inventory)
    if baseline is not None:
        payload = baseline if isinstance(baseline, str) else json.dumps(
            baseline, ensure_ascii=False, indent=1, sort_keys=True)
        with io.open(str(docs / 'GATE-BASELINE.json'), 'w', encoding='utf-8') as fh:
            fh.write(payload)
    return root


def baseline_for(root, now='2026-10-29T12:00:00Z'):
    """⚠ **按现状造一份基线**（⚠ 静态段来自判据自己 ⇒ ⇒ 天然对得上）。"""
    return GSA.build_baseline(str(root), now)


class FixtureCase(unittest.TestCase):
    """⚠⚠⚥ **⚠ 夹具基类** —— ⚠ 每个测试拿一个【自己的】假仓。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='wa93-gsa-')
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def make_repo(self, **kw):
        return build_repo(self.tmp, **kw)

    def reading(self, root, now='2026-10-29T12:00:00Z'):
        return GSA.audit(str(root), now)

    def rows(self, reading):
        return {row['key']: row for row in reading['faces']}


class DerivationTest(FixtureCase):
    """⚠ **「红码」从源码推导** —— ⚠ 六个形状。"""

    def test_every_face_is_derived(self):
        root = self.make_repo()
        reading = self.reading(root)
        self.assertEqual(reading['counts']['faces'], 8)
        self.assertEqual(reading['counts']['derived'], 7)
        self.assertEqual(reading['counts']['unjudgeable'], 0)
        self.assertEqual(reading['counts']['no_red_code'], 1)

    def test_red_codes_are_the_guarded_return_values(self):
        root = self.make_repo()
        rows = self.rows(self.reading(root))
        self.assertEqual(rows['alpha_probe::--fail-on-red']['red_codes'], [2])
        self.assertEqual(rows['alpha_probe::--fail-on-blue']['red_codes'], [3])
        self.assertEqual(rows['alpha_probe::--fail-on-green']['red_codes'], [4])
        self.assertEqual(rows['beta_probe::--fail-on-plain']['red_codes'], [5])

    def test_fixture_codes_are_mutually_distinct(self):
        """⚠⚠⚥ **⚠ 夹具纪律**：⚠ 各面的码必须**互不相同**
        ⇒ ⇒ 否则【换位变异】是等价变异 ⇒ ⇒ 必被报 MISSED
        """
        root = self.make_repo()
        rows = self.rows(self.reading(root))
        codes = []
        for row in rows.values():
            codes.extend(row['red_codes'])
        self.assertEqual(len(codes), len(set(codes)))

    def test_negated_flag_is_not_guarded_by_that_flag(self):
        """⚠⚠⚥ **⚠ 负面命中**：⚠ `if not args.flag:` ⇒ ⇒ **那不是它守着的**。"""
        root = self.make_repo()
        rows = self.rows(self.reading(root))
        row = rows['beta_probe::--fail-on-negated']
        self.assertEqual(row['red_codes'], [])
        self.assertEqual(row['state'], GSA.STATE_NO_RED_CODE)
        # ⚠ 那个 6 属于「旗标不在」的那条路 ⇒ ⇒ **它是非红码**
        self.assertIn(6, row['non_red_codes'])

    def test_elif_branch_is_not_attributed_to_the_previous_flag(self):
        """⚠⚠⚥⚠▣ **⚠ `elif` 挂在上一条的 `orelse` 上** ⇒ ⇒ 上一条不守它。

        ⚠ **摊平 `body` 与 `orelse` ⇒ ⇒ 上一条会平白多出一个码**
        ⇒ ⇒ **⇒ 假读数「一个面对多个码」**
        """
        root = self.make_repo()
        rows = self.rows(self.reading(root))
        self.assertEqual(rows['beta_probe::--fail-on-first']['red_codes'], [7])
        self.assertEqual(rows['beta_probe::--fail-on-elif']['red_codes'], [8])

    def test_sys_exit_is_counted_as_a_red_code(self):
        root = self.make_repo()
        rows = self.rows(self.reading(root))
        self.assertEqual(rows['beta_probe::--fail-on-exit']['red_codes'], [9])

    def test_non_literal_return_is_unjudgeable(self):
        """⚠⚠⚥ **⚠ 不可判 ≠ 零** —— ⚠ 推不出码 ⇒ ⇒ 报不可判，不许报「没红」。"""
        root = self.make_repo(probes={'gamma_probe.py': GAMMA_PROBE})
        reading = self.reading(root)
        rows = self.rows(reading)
        row = rows['gamma_probe::--fail-on-weird']
        self.assertEqual(row['state'], GSA.STATE_UNJUDGEABLE)
        self.assertEqual(row['red_codes'], [])
        self.assertEqual(reading['verdict'], 'UNJUDGEABLE')
        self.assertIn('UNJUDGEABLE', reading['conditions'])

    def test_missing_probe_source_is_unjudgeable_not_zero_faces(self):
        """⚠⚠⚥ **⚠ 读不到 ≠ 零 ≠ 空 ≠ 不在** —— ⚠ 源码读不到 ⇒ ⇒ **不可判**。"""
        info = GSA.derive_probe(str(self.tmp), 'ghost_probe', ['--fail-on-x'])
        self.assertEqual(info['state'], GSA.STATE_UNJUDGEABLE)
        self.assertEqual(info['reason'], 'SOURCE_UNREADABLE')
        self.assertEqual(info['faces']['--fail-on-x']['red_codes'], [])

    def test_unparsable_probe_source_is_unjudgeable(self):
        """⚠⚠⚥ **⚠ 解析不了 ⇒ ⇒ 不可判** ⇒ ⇒ 不许折成「零个红码」。"""
        scripts = Path(self.tmp) / 'scripts'
        scripts.mkdir(parents=True, exist_ok=True)
        broken = str(scripts / 'broken_probe.py')
        with io.open(broken, 'w', encoding='utf-8') as fh:
            fh.write('def main(:\n    return 1\n')
        info = GSA.derive_probe(str(self.tmp), 'broken_probe', ['--fail-on-x'])
        self.assertEqual(info['state'], GSA.STATE_UNJUDGEABLE)
        self.assertEqual(info['reason'], 'SOURCE_UNPARSABLE')
        self.assertIsNotNone(info['probe_sha256'])

    def test_a_broken_probe_makes_the_face_vanish_and_the_baseline_notice(self):
        """⚠⚠⚥⚠▣ **⚠ 面清单是从【解析源码】推出来的** ⇒ ⇒ **源码一坏，那个面就消失**

        ⚠⚠⚥ **⚠ 而「面消失」是最坏的一种静默** ⇒ ⇒ **必须被基线抓住**
        ⇒ ⇒ **⇒ 这就是「基线必须能自陈腐」的技术前提**
        """
        root = self.make_repo()
        baseline = baseline_for(root)
        broken = Path(root) / 'scripts' / 'alpha_probe.py'
        with io.open(str(broken), 'w', encoding='utf-8') as fh:
            fh.write('def main(:\n    return 1\n')
        reading = GSA.audit(str(root), '2026-10-29T12:00:00Z', baseline=baseline)
        self.assertEqual(reading['verdict'], 'DRIFTED')
        # ⚠ 面【消失】⇒ ⇒ 基线里那三个面成了【多出来的】⇒ ⇒ **这才是它的症状**
        self.assertEqual(len(reading['baseline']['faces_extra']), 3)
        self.assertEqual(reading['baseline']['faces_missing'], [])

    def test_non_red_codes_carry_the_boot_failure_code(self):
        root = self.make_repo()
        rows = self.rows(self.reading(root))
        self.assertIn(1, rows['beta_probe::--fail-on-plain']['non_red_codes'])
        self.assertNotIn(1, rows['beta_probe::--fail-on-plain']['red_codes'])


class InventoryCrossCheckTest(FixtureCase):
    """⚠ **人工表 vs 源码推导** —— ⚠ 两个方向的交叉验证。"""

    def test_consistent_inventory_gives_no_mismatch(self):
        root = self.make_repo()
        reading = self.reading(root)
        self.assertEqual(reading['inventory']['mismatch'], [])
        self.assertEqual(reading['inventory']['faces'], 8)
        for row in reading['probes']:
            self.assertEqual(row['manual_state'], 'CONSISTENT')

    def test_observed_code_without_a_definition_is_reported(self):
        """⚠⚠⚥ **⚠ 人工表里观测到一个【源码里没有定义】的码** ⇒ ⇒ 报出来。"""
        broken = INVENTORY.replace('| `alpha_probe` | `--fail-on-red` | 2 | 2 | 绿 |',
                                   '| `alpha_probe` | `--fail-on-red` | 99 | 2 | 绿 |')
        root = self.make_repo(inventory=broken)
        reading = self.reading(root)
        self.assertTrue(reading['inventory']['mismatch'])
        self.assertEqual(reading['verdict'], 'DRIFTED')

    def test_manual_code_missing_from_source_is_reported(self):
        """⚠⚠⚥ **⚠ 人工表说有 42 这个码、源码里推不出来** ⇒ ⇒ 报出来。"""
        broken = INVENTORY.replace('| `alpha_probe` | 2 红 · 3 蓝 · 4 绿 |',
                                   '| `alpha_probe` | 2 红 · 3 蓝 · 4 绿 · 42 没有 |')
        root = self.make_repo(inventory=broken)
        reading = self.reading(root)
        self.assertTrue(reading['inventory']['mismatch'])
        row = [r for r in reading['probes'] if r['probe'] == 'alpha_probe'][0]
        self.assertEqual(row['manual_state'], 'MISMATCH')
        self.assertIn(42, row['manual_codes'])

    def test_source_code_not_in_manual_is_reported(self):
        """⚠⚠⚥ **⚠ 源码推出一个码、人工表里没有** ⇒ ⇒ 报出来（⚠ 表腐了或判据错了）。"""
        changed = BETA_PROBE.replace('        return 5\n', '        return 55\n')
        root = self.make_repo(probes={'alpha_probe.py': ALPHA_PROBE,
                                       'beta_probe.py': changed})
        reading = self.reading(root)
        self.assertTrue(reading['inventory']['mismatch'])
        row = [r for r in reading['probes'] if r['probe'] == 'beta_probe'][0]
        self.assertEqual(row['manual_state'], 'MISMATCH')

    def test_missing_inventory_is_not_zero_faces(self):
        """⚠⚠⚥ **⚠ 人工表读不到 ⇒ ⇒ 不许折成「零个面」**。"""
        root = self.make_repo(with_inventory=False)
        reading = self.reading(root)
        self.assertEqual(reading['counts']['faces'], 8)
        self.assertFalse(reading['inventory']['readable'])

    def test_code_at_head_only(self):
        """⚠⚠⚥ **⚠ 正文里出现的数字不是码** —— ⚠「读数被当成 0」里的那个 0。

        ⚠ **扫全文里的所有数字 ⇒ ⇒ 会多出一个码 0** ⇒ ⇒ **那是假读数**
        """
        codes = GSA._semantics_codes('⚠ **1** 没跑起来 · **3** 读数被当成 0 · 6 漂移')
        self.assertEqual(codes, [1, 3, 6])

    def test_semantics_cell_without_a_code_at_head_is_unjudgeable(self):
        """⚠⚠⚥ **⚠ 段首没有码 ⇒ ⇒ 判不出来**（⚠ 不许折成「就一个码」）。"""
        self.assertIsNone(GSA._semantics_codes('本层不可判（域读不到）'))
        self.assertIsNone(GSA._semantics_codes(''))

    def test_an_unparsable_semantics_row_is_skipped_not_guessed(self):
        """⚠⚠⚥ **⚠ 语义行读不出来 ⇒ ⇒ 那一行【不算数】** ⇒ ⇒ **不许猜一个空集**。

        ⚠ **猜一个空集 ⇒ ⇒ 那一栏变成「一个码都没有」⇒ ⇒ 源码里任何码都会变成「表里没有」**
        ⇒ ⇒ **⇒ 那是把「读不出来」折成了「表腐了」**
        """
        broken = INVENTORY.replace('| `alpha_probe` | 2 红 · 3 蓝 · 4 绿 |',
                                   '| `alpha_probe` | 本层不可判（域读不到） |')
        root = self.make_repo(inventory=broken)
        reading = self.reading(root)
        row = [r for r in reading['probes'] if r['probe'] == 'alpha_probe'][0]
        self.assertIsNone(row['manual_codes'])
        self.assertEqual(row['manual_state'], 'NOT_DECLARED')
        self.assertEqual(reading['inventory']['mismatch'], [])

    def test_one_bad_segment_makes_the_whole_cell_unjudgeable(self):
        """⚠⚠⚥ **⚠ 一段读不出来 ⇒ ⇒ 整栏不可判**（⚠ 不许只取读得出来的那几段）。"""
        self.assertIsNone(GSA._semantics_codes('不可判 · 3 有码'))

    def test_an_unreadable_cell_is_not_zero(self):
        """⚠⚠⚥ **⚠ 单元格里读不出码 ⇒ ⇒ 不可判**（⚠ 不许折成「0 ＝ 绿」）。"""
        self.assertIsNone(GSA._cell_code('—'))
        self.assertIsNone(GSA._cell_code(''))
        self.assertIsNone(GSA._cell_code('n/a'))
        self.assertEqual(GSA._cell_code('7'), 7)

    def test_the_inventory_row_shape_is_the_shared_one(self):
        """⚠⚠⚥ **⚠ 唯一实现不许复制** —— ⚠ 行形状引 §5.118 那份。"""
        self.assertIs(GSA._pcp.INVENTORY_ROW_RE, _pcp_row_shape())


def observed_payload(machine='Mac-mini', results=None):
    """⚠ **一份观测快照**（⚠ 形状与 `opt_in_faces.py --json` 一致）。"""
    return {
        'machine': machine,
        'provenance': {
            'measured_from': '2026-10-29T12:00:00Z',
            'machine_id': '%s-Darwin-27.0.0-arm64' % machine,
            'machine_node': machine,
        },
        'results': results if results is not None else [],
    }


class BaselineTest(FixtureCase):
    """⚠ **基线** —— ⚠ 静态段 ＋ 机器段 ＋ **自陈腐**。"""

    def test_missing_baseline_is_not_consistent(self):
        """⚠⚠⚥ **⚠ 基线读不到 ⇒ ⇒ 不许报「一致」**（⚠ 那是假绿）。"""
        root = self.make_repo()
        reading = self.reading(root)
        self.assertEqual(reading['verdict'], 'NO_BASELINE')
        self.assertIn('NO_BASELINE', reading['conditions'])

    def test_matching_baseline_is_consistent(self):
        root = self.make_repo()
        baseline = baseline_for(root)
        reading = GSA.audit(str(root), '2026-10-29T12:00:00Z', baseline=baseline)
        self.assertEqual(reading['verdict'], 'CONSISTENT')
        self.assertEqual(reading['counts']['baseline_match'], 8)
        self.assertEqual(reading['counts']['baseline_drift'], 0)

    def test_drifted_red_codes_are_reported(self):
        """⚠⚠⚥ **⚠ 基线腐了** —— ⚠ 红码变了 ⇒ ⇒ 报漂。"""
        root = self.make_repo()
        baseline = baseline_for(root)
        key = 'alpha_probe::--fail-on-red'
        baseline['semantics'][key]['red_codes'] = [99]
        reading = GSA.audit(str(root), '2026-10-29T12:00:00Z', baseline=baseline)
        self.assertEqual(reading['verdict'], 'DRIFTED')
        self.assertIn(key, reading['baseline']['faces_drifted'])

    def test_changed_probe_digest_is_drift(self):
        """⚠⚠⚥ **⚠ 「红码没变」不等于「面还是那个面」** ⇒ ⇒ 摘要变了也要报漂。"""
        root = self.make_repo()
        baseline = baseline_for(root)
        key = 'alpha_probe::--fail-on-red'
        baseline['semantics'][key]['probe_sha256'] = 'f' * 64
        reading = GSA.audit(str(root), '2026-10-29T12:00:00Z', baseline=baseline)
        self.assertEqual(reading['verdict'], 'DRIFTED')
        self.assertIn(key, reading['baseline']['faces_drifted'])

    def test_baseline_extra_face_is_reported(self):
        root = self.make_repo()
        baseline = baseline_for(root)
        baseline['semantics']['ghost_probe::--fail-on-x'] = {
            'red_codes': [4], 'state': GSA.STATE_DERIVED, 'probe_sha256': None}
        reading = GSA.audit(str(root), '2026-10-29T12:00:00Z', baseline=baseline)
        self.assertEqual(reading['verdict'], 'DRIFTED')
        self.assertEqual(reading['baseline']['faces_extra'],
                         ['ghost_probe::--fail-on-x'])

    def test_baseline_missing_face_is_reported(self):
        root = self.make_repo()
        baseline = baseline_for(root)
        del baseline['semantics']['alpha_probe::--fail-on-red']
        reading = GSA.audit(str(root), '2026-10-29T12:00:00Z', baseline=baseline)
        self.assertEqual(reading['verdict'], 'DRIFTED')
        self.assertEqual(reading['baseline']['faces_missing'],
                         ['alpha_probe::--fail-on-red'])

    def test_the_two_segments_are_kept_apart(self):
        """⚠⚠⚥ **⚠ 两段不许混** —— ⚠ 静态段机器无关 · ⚠ 机器段必腐。"""
        root = self.make_repo()
        baseline = GSA.build_baseline(str(root), '2026-10-29T12:00:00Z')
        self.assertEqual(baseline['observed'], {})
        self.assertEqual(baseline['accepted_red'], {})
        self.assertTrue(baseline['semantics'])
        payload = observed_payload(results=[
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-red'],
             'exit_code': 2, 'ran': True},
        ])
        with_observed = GSA.build_baseline(str(root), '2026-10-29T12:00:00Z',
                                           [payload])
        self.assertEqual(with_observed['semantics'], baseline['semantics'])
        self.assertIn('Mac-mini', with_observed['observed'])
        self.assertEqual(with_observed['accepted_red']['Mac-mini'],
                         ['alpha_probe::--fail-on-red'])

    def test_the_script_never_writes_the_baseline(self):
        """⚠⚠⚥ **⚠ 基线是【声明】** ⇒ ⇒ 落盘要人看过 ⇒ ⇒ 脚本只打印。"""
        root = self.make_repo()
        before = sorted(os.listdir(str(Path(root) / 'docs')))
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            out = GSA.main(['--root', str(root), '--emit-baseline'])
        self.assertEqual(out, 0)
        after = sorted(os.listdir(str(Path(root) / 'docs')))
        self.assertEqual(before, after)
        # ⚠ 打印出来的那份必须【是 JSON】⇒ ⇒ 且【不带 observed 段】⇒ ⇒ 机器段要人给
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload['observed'], {})
        self.assertTrue(payload['semantics'])


class MachineReadingTest(FixtureCase):
    """⚠ **机器段** —— ⚠ 「在册红」· 「新出现的红」· 「已经不红」。"""

    def _baseline(self, root, machine='Mac-mini', results=None):
        payload = observed_payload(machine, results)
        return GSA.build_baseline(str(root), '2026-10-29T12:00:00Z', [payload])

    def test_accepted_red_only_counts_codes_in_the_red_set(self):
        """⚠⚠⚥ **⚠ 「非零」不是红** —— ⚠ 那个 1（没跑起来）**不是红**。"""
        root = self.make_repo()
        semantics = GSA.build_semantics(str(root))
        payload = observed_payload(results=[
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-red'],
             'exit_code': 2, 'ran': True},
            {'probe': 'beta_probe.py', 'args': ['--fail-on-negated'],
             'exit_code': 1, 'ran': True},
            {'probe': 'beta_probe.py', 'args': ['--fail-on-plain'],
             'exit_code': 0, 'ran': True},
        ])
        reading = GSA.machine_reading(payload, semantics)
        self.assertEqual(reading['now_red'], ['alpha_probe::--fail-on-red'])
        self.assertEqual(reading['unknown_codes'], [])

    def test_new_red_is_now_red_minus_known_red(self):
        root = self.make_repo()
        baseline = self._baseline(root, results=[
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-red'],
             'exit_code': 2, 'ran': True},
        ])
        semantics = GSA.build_semantics(str(root))
        payload = observed_payload(results=[
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-red'],
             'exit_code': 2, 'ran': True},
            {'probe': 'beta_probe.py', 'args': ['--fail-on-plain'],
             'exit_code': 5, 'ran': True},
        ])
        reading = GSA.machine_reading(payload, semantics, baseline)
        self.assertEqual(reading['known_red'], ['alpha_probe::--fail-on-red'])
        self.assertEqual(reading['new_red'], ['beta_probe::--fail-on-plain'])
        self.assertEqual(reading['no_longer_red'], [])

    def test_no_longer_red_is_known_red_minus_now_red(self):
        root = self.make_repo()
        baseline = self._baseline(root, results=[
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-red'],
             'exit_code': 2, 'ran': True},
        ])
        semantics = GSA.build_semantics(str(root))
        payload = observed_payload(results=[
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-red'],
             'exit_code': 0, 'ran': True},
        ])
        reading = GSA.machine_reading(payload, semantics, baseline)
        self.assertEqual(reading['no_longer_red'], ['alpha_probe::--fail-on-red'])
        self.assertEqual(reading['new_red'], [])

    def test_a_code_outside_the_face_definition_is_reported(self):
        root = self.make_repo()
        semantics = GSA.build_semantics(str(root))
        payload = observed_payload(results=[
            {'probe': 'alpha_probe.py', 'args': ['--fail-on-red'],
             'exit_code': 77, 'ran': True},
        ])
        reading = GSA.machine_reading(payload, semantics)
        self.assertTrue(reading['unknown_codes'])
        self.assertEqual(reading['unknown_codes'][0]['exit_code'], 77)


class ContractTest(unittest.TestCase):
    """⚠⚠⚥ **⚠ 家规** —— ⚠ 形状契约。"""

    def _source(self):
        with io.open(str(SCRIPT), encoding='utf-8') as fh:
            return fh.read()

    def _tree(self):
        return ast.parse(self._source())

    def test_the_script_has_no_python_source_path_literal(self):
        """⚠⚠⚥ **⚠ 脚本源码里不许出现任何 Python 源文件路径字面量**。"""
        bad = []
        for node in ast.walk(self._tree()):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if node.value.endswith('.py') and '/' in node.value:
                    bad.append(node.value)
        self.assertEqual(bad, [])

    def test_the_script_has_no_posix_trap_shape(self):
        """⚠⚠⚥ **⚠ §5.115：仓内不许再出现 POSIX 陷阱形状**。"""
        bad = []
        for node in ast.walk(self._tree()):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
            if name in ('run', 'check_output', 'check_call', 'Popen'):
                bad.append(name)
        self.assertEqual(bad, [])

    def test_the_script_is_not_a_probe(self):
        """⚠⚠⚥ **⚠ 探针数仍 13** —— ⚠ 文件名不许以 `_probe.py` 结尾。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_the_script_declares_no_gate_face(self):
        """⚠⚠⚥ **⚠ 不声明判红面 ⇒ ⇒ 门禁面仍 41** —— ⚠ 本仓约定「不再加门禁」。"""
        bad = []
        for node in ast.walk(self._tree()):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
            if name != 'add_argument':
                continue
            for arg in node.args:
                if (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                        and arg.value.startswith('--fail-on-')):
                    bad.append(arg.value)
        self.assertEqual(bad, [])

    def test_the_script_does_not_hardcode_a_probe_name(self):
        """⚠⚠⚥ **⚠ 探针名不许写死** —— ⚠ 否则「面板不许悄悄长出来」就失效了。

        ⚠⚠⚥ **⚠ 只查【字符串常量】**（⚠ 排除 docstring）——
        ⚠ **注释与 `import` 是另外两件事**：⚠ 注释里举例是给人看的 · ⚠ `import` 是【引用上游】
        """
        names = []
        scripts_dir = ROOT / 'scripts'
        for entry in sorted(os.listdir(str(scripts_dir))):
            if entry.endswith('_probe.py'):
                names.append(entry[:-3])
        tree = self._tree()
        doc_ids = set()
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Module, ast.FunctionDef,
                                     ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            body = getattr(node, 'body', None)
            if not body:
                continue
            first = body[0]
            if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)):
                doc_ids.add(id(first.value))
        hardcoded = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Constant) or id(node) in doc_ids:
                continue
            if not isinstance(node.value, str):
                continue
            for name in names:
                if name in node.value:
                    hardcoded.append(node.value)
        self.assertEqual(hardcoded, [])

    def test_the_script_does_not_declare_a_face_flag_literal(self):
        """⚠⚠⚥ **⚠ 脚本里不许出现面旗标字面量**（⚠ docstring 也不算）——
        ⚠ 否则 §5.118 那把尺子会把本脚本认成一个【在传面旗标】的东西。
        """
        tree = self._tree()
        doc_ids = set()
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Module, ast.FunctionDef,
                                     ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            body = getattr(node, 'body', None)
            if not body:
                continue
            first = body[0]
            if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)):
                doc_ids.add(id(first.value))
        # ⚠⚠⚥ **⚠ 口径与 §5.118 那把尺子一致** —— ⚠ 旗标 ＝ 前缀 ＋ **至少一个字符**
        #   ⇒ ⇒ **裸前缀 `--fail-on-` 不算旗标**（⚠ 它是【前缀判断】用的）
        prefix = '--fail-on-'
        bad = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Constant) or id(node) in doc_ids:
                continue
            if not isinstance(node.value, str):
                continue
            if (node.value.startswith(prefix)
                    and len(node.value) > len(prefix)):
                bad.append(node.value)
        self.assertEqual(bad, [])

    def test_the_script_is_read_only(self):
        """⚠⚠⚥ **⚠ 只读** —— ⚠ 不许有写模式、不许删文件。"""
        tree = self._tree()
        bad = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
                if name in ('remove', 'unlink', 'rmtree', 'makedirs', 'mkdir'):
                    bad.append(name)
            if isinstance(node, ast.Call) and getattr(node.func, 'id', None) == 'open':
                mode = None
                if len(node.args) > 1 and isinstance(node.args[1], ast.Constant):
                    mode = node.args[1].value
                for kw in node.keywords:
                    if kw.arg == 'mode' and isinstance(kw.value, ast.Constant):
                        mode = kw.value.value
                if isinstance(mode, str) and any(c in mode for c in 'wxa+'):
                    bad.append('open(%s)' % mode)
        self.assertEqual(bad, [])

    def test_the_script_reuses_the_shared_implementations(self):
        """⚠⚠⚥ **⚠ 唯一实现不许复制** —— ⚠ 面清单与清单行形状都引上游。"""
        source = self._source()
        self.assertIn('import opt_in_faces', source)
        self.assertIn('import plan_coverage_probe', source)
        self.assertIn('from _provenance import', source)


class RealRepoTest(unittest.TestCase):
    """⚠⚠⚥ **⚠ 真仓断言** —— ⚠ 那才是 CI 上的真闸（⚠ 只钉关系，不钉绝对数）。"""

    def _reading(self):
        return GSA.audit(str(ROOT), '2026-10-29T12:00:00Z')

    def test_every_face_in_the_real_repo_is_derived(self):
        reading = self._reading()
        self.assertEqual(reading['counts']['unjudgeable'], 0)
        self.assertGreater(reading['counts']['faces'], 0)
        self.assertEqual(reading['counts']['derived'], reading['counts']['faces'])

    def test_the_real_repo_matches_its_inventory(self):
        reading = self._reading()
        self.assertEqual(reading['inventory']['mismatch'], [])

    def test_every_real_face_has_exactly_one_red_code(self):
        """⚠⚠⚥ **⚠ 一个旗标对应多个码 ⇒ ⇒ 「红」就说不清了**。"""
        reading = self._reading()
        for row in reading['faces']:
            self.assertEqual(len(row['red_codes']), 1,
                             '⚠ %s 有多个红码：%s' % (row['key'], row['red_codes']))

    def test_the_real_repo_face_count_equals_the_inventory_rows(self):
        reading = self._reading()
        self.assertEqual(reading['counts']['faces'], reading['inventory']['rows'])

    def test_the_real_repo_baseline_is_consistent(self):
        """⚠⚠⚥ **⚠ 真仓的基线必须与现状一致**（⚠ 这是 CI 上真闸的那一条）。"""
        reading = self._reading()
        self.assertEqual(reading['verdict'], 'CONSISTENT',
                         '⚠ 真仓判定 = %s（%s）' % (reading['verdict'],
                                                reading['detail']))
        self.assertEqual(reading['counts']['baseline_drift'], 0)
        self.assertEqual(reading['counts']['baseline_missing'], 0)

    def test_the_static_segment_is_machine_independent(self):
        """⚠⚠⚥ **⚠ 静态段不许含机器身份** —— ⚠ 那是机器段的东西。"""
        semantics = GSA.build_semantics(str(ROOT))
        blob = json.dumps(semantics, ensure_ascii=False, sort_keys=True)
        self.assertNotIn(os.uname().nodename, blob)
