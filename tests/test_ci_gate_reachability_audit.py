# -*- coding: utf-8 -*-
"""**「CI 闸可达性」体检** —— 合同测试（§5.136）

⚠⚠⚥⚠▣ **这一波问的是「CI 报『全绿』」的【第二层】—— ⚠ 那道闸【能红吗】？**

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带假工作流 ＋ 假脚本目录
  ⇒ ⇒ **不读机器状态、不读真仓** ⇒ ⇒ **两台机跑出来的数必须一样**

⚠⚠⚥⚠▣ **⚠ 夹具必须【真的像它要抓的那个形状】** ——
  ① **有判红面 ＋ 量真树**（⚠ 那道闸在 CI 上是真的）
  ② **有判红面 ＋ 喂假树**（⚠ 那个面在 CI 上踩不到）
  ③ **没有判红面 ＋ 那条分支恒绿**（⚠ 只列清单 ⇒ ⇒ 它绿了不代表它核过什么）
  ④ **没有判红面 ＋ 靠退出码判红**（⚠ 它【是】闸，⚠ 只是没有「面」）
  ⑤ **永远返回 0**（⚠ 判不出来 ⇒ ⇒ **不许折进上面任何一桶**）
  ⑥ **`--mode` 的活体口径**（⚠ 默认值读源码 · ⚠ 命令行覆盖）

⚠⚠⚥⚠▣ **⚠ 三层不许折**：⚠ L1（哪棵树）· ⚠ L2（有没有面 / 踩不踩得到）· ⚠ L3（这次红过吗 ⇒ ⇒ 不可判）
"""
from __future__ import annotations

import ast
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
SCRIPT = ROOT / 'scripts' / 'ci_gate_reachability_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))

from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location(
        'ci_gate_reachability_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CGRA = load_module()


# ─────────────────────────────────────────── 夹具（⚠ 必须像真的）

#: ⚠⚠⚥ **⚠ 假工作流** —— ⚠ 六个形状各一例
FIXTURE_WORKFLOW = """name: fake
jobs:
  build:
    steps:
      - name: a face on a real tree
        run: python3 scripts/fake_probe.py --fail-on-drift
      - name: a face on a fake tree
        run: >-
          python3 scripts/fake_probe.py
          --workspace /nonexistent --fail-on-drift
      - name: a listing that is always green
        run: python3 scripts/fake_listing.py --list
      - name: exit code only
        run: python3 scripts/fake_exit_only.py
      - name: always zero
        run: python3 scripts/fake_zero_only.py
      - name: offline scope
        run: python3 scripts/fake_offline_probe.py --fail-on-config-drift
      - name: live scope
        run: >-
          python3 scripts/fake_live_probe.py
          --mode fleet --fail-on-config-drift
      - name: a flag the script does not declare
        run: python3 scripts/fake_undeclared.py --fail-on-ghost
      - name: a script that is not in the tree
        run: python3 scripts/ghost_probe.py --fail-on-ghost
"""

#: ⚠ **有判红面 ＋ 靠 `and` 形态的分支**（⚠ 那个形状第一版认不出来）
FIXTURE_SCRIPT_WITH_FACE = '''#!/usr/bin/env python3
"""假探针 —— ⚠ 有一个判红面。"""
import argparse
import sys

EXIT_OK = 0
EXIT_DRIFT = 3


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--fail-on-drift', action='store_true')
    parser.add_argument('--workspace', default=None)
    args = parser.parse_args(argv)
    data = {'drift': False}
    if args.fail_on_drift and data['drift']:
        return EXIT_DRIFT
    return EXIT_OK


if __name__ == '__main__':
    sys.exit(main())
'''

#: ⚠ **只列清单 ⇒ ⚠ 那条分支恒绿**（⚠ 而脚本【别的分支】能返回非 0）
FIXTURE_SCRIPT_LISTING = '''#!/usr/bin/env python3
"""假脚本 —— ⚠ 只列清单。"""
import argparse
import sys

EXIT_OK = 0
EXIT_HOLE = 4


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--fail-on-hole', action='store_true')
    args = parser.parse_args(argv)
    if args.list:
        print('fake_probe')
        return EXIT_OK
    if args.fail_on_hole:
        return EXIT_HOLE
    return EXIT_OK


if __name__ == '__main__':
    sys.exit(main())
'''

#: ⚠ **没有面 ＋ 靠退出码判红**
FIXTURE_SCRIPT_EXIT_ONLY = '''#!/usr/bin/env python3
"""假脚本 —— ⚠ 没有面，⚠ 靠退出码。"""
import sys

EXIT_OK = 0
EXIT_BAD = 1


def main(argv=None):
    if argv:
        return EXIT_BAD
    return EXIT_OK


if __name__ == '__main__':
    sys.exit(main())
'''

#: ⚠ **永远返回 0**（⚠ 判不出来）
FIXTURE_SCRIPT_ZERO_ONLY = '''#!/usr/bin/env python3
"""假脚本 —— ⚠ 永远 0。"""
import sys


def main(argv=None):
    return 0


if __name__ == '__main__':
    sys.exit(main())
'''

#: ⚠ **`--mode` 的默认值是 offline**（⚠ 默认值走模块级常量）
FIXTURE_SCRIPT_OFFLINE = '''#!/usr/bin/env python3
"""假脚本 —— ⚠ 默认 offline。"""
import argparse
import sys

DEFAULT_MODE = 'offline'
EXIT_OK = 0
EXIT_DRIFT = 3


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=('offline', 'fleet'),
                        default=DEFAULT_MODE)
    parser.add_argument('--fail-on-config-drift', action='store_true')
    args = parser.parse_args(argv)
    if args.fail_on_config_drift and args.mode == 'offline':
        return EXIT_DRIFT
    return EXIT_OK


if __name__ == '__main__':
    sys.exit(main())
'''

#: ⚠ **命令点了它【没有声明】的面**（⚠ 那道闸点了个不存在的东西）
FIXTURE_SCRIPT_UNDECLARED = '''#!/usr/bin/env python3
"""假脚本 —— ⚠ 命令点了它没有的面。"""
import sys

EXIT_OK = 0
EXIT_BAD = 1


def main(argv=None):
    if argv:
        return EXIT_BAD
    return EXIT_OK


if __name__ == '__main__':
    sys.exit(main())
'''

#: ⚠ **`--mode` 的默认值是 fleet**（⚠ 活体那一面）
FIXTURE_SCRIPT_LIVE = '''#!/usr/bin/env python3
"""假脚本 —— ⚠ 默认 fleet（⚠ 活体）。"""
import argparse
import sys

DEFAULT_MODE = 'fleet'
EXIT_OK = 0
EXIT_DRIFT = 3


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=('offline', 'fleet'),
                        default=DEFAULT_MODE)
    parser.add_argument('--fail-on-config-drift', action='store_true')
    args = parser.parse_args(argv)
    if args.fail_on_config_drift and args.mode == 'fleet':
        return EXIT_DRIFT
    return EXIT_OK


if __name__ == '__main__':
    sys.exit(main())
'''


class FixtureRepo(object):
    """⚠⚠⚥ **⚠ 假仓** —— ⚠ 只在临时目录里（⚠ 不读真仓、不读机器状态）。"""

    def __init__(self, with_workflow=True):
        self.root = tempfile.mkdtemp(prefix='wa86-fixture-')
        if with_workflow:
            self.write(os.path.join('.github', 'workflows',
                                    'project-check.yml'), FIXTURE_WORKFLOW)
        self.write(os.path.join('scripts', 'fake_probe.py'),
                   FIXTURE_SCRIPT_WITH_FACE)
        self.write(os.path.join('scripts', 'fake_listing.py'),
                   FIXTURE_SCRIPT_LISTING)
        self.write(os.path.join('scripts', 'fake_exit_only.py'),
                   FIXTURE_SCRIPT_EXIT_ONLY)
        self.write(os.path.join('scripts', 'fake_zero_only.py'),
                   FIXTURE_SCRIPT_ZERO_ONLY)
        self.write(os.path.join('scripts', 'fake_offline_probe.py'),
                   FIXTURE_SCRIPT_OFFLINE)
        self.write(os.path.join('scripts', 'fake_live_probe.py'),
                   FIXTURE_SCRIPT_LIVE)
        self.write(os.path.join('scripts', 'fake_undeclared.py'),
                   FIXTURE_SCRIPT_UNDECLARED)
        # ⚠⚠⚥ **⚠ 故意不写 `ghost_probe.py`** ⇒ ⇒ **「脚本不在仓里」那个形状**

    def write(self, rel, text):
        path = os.path.join(self.root, rel)
        parent = os.path.dirname(path)
        if parent and not os.path.isdir(parent):
            os.makedirs(parent)
        with io.open(path, 'w', encoding='utf-8') as fh:
            fh.write(text)

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)


def fixture_audit(with_workflow=True, now='2026-10-28T05:30:00Z'):
    repo = FixtureRepo(with_workflow=with_workflow)
    data = CGRA.audit(root=repo.root, now=now)
    return repo, data


def row_of(data, script, index=0):
    """⚠ 取出某个脚本在读数里的那一行（⚠ 夹具里同名脚本可能出现两次）。"""
    rows = [row for row in data['steps'] if row['script'] == script]
    return rows[index]


class TestAuditOnFixture(unittest.TestCase):
    """⚠⚠⚥ **⚠ 夹具上的读数** —— ⚠ 这些是【形状】断言。"""

    def setUp(self):
        self.repo, self.data = fixture_audit()
        self.addCleanup(self.repo.cleanup)

    # ── 形状 ①：有面 ＋ 真树 ──
    def test_a_face_on_a_real_tree_is_an_effective_gate(self):
        row = row_of(self.data, 'fake_probe', 0)
        self.assertEqual(row['bucket'], CGRA.BUCKET_FACE_REAL)
        self.assertEqual(row['faces']['effective_faces'], ['--fail-on-drift'])
        self.assertEqual(row['face_reachable_on_ci'], 'yes')

    def test_the_face_and_the_flag_are_reported_separately(self):
        """⚠⚠⚥ **⚠ 「源码声明了面」与「命令点了面」是两个面**。"""
        row = row_of(self.data, 'fake_probe', 0)
        self.assertEqual(row['faces']['declared_faces'], ['--fail-on-drift'])
        self.assertEqual(row['faces']['invoked_faces'], ['--fail-on-drift'])
        self.assertEqual(row['faces']['invoked_but_undeclared_faces'], [])

    # ── 形状 ②：有面 ＋ 假树 ──
    def test_a_face_on_a_fake_tree_is_not_reachable(self):
        row = row_of(self.data, 'fake_probe', 1)
        self.assertEqual(row['bucket'], CGRA.BUCKET_FACE_FAKE)
        self.assertEqual(row['face_reachable_on_ci'], 'no')
        self.assertEqual(row['red_history'], CGRA.RED_HISTORY_NOT_REACHABLE)

    # ── 形状 ③：无面 ＋ 恒绿 ──
    def test_a_listing_step_is_constant_green(self):
        row = row_of(self.data, 'fake_listing')
        self.assertEqual(row['bucket'], CGRA.BUCKET_NO_FACE_CONSTANT)
        self.assertEqual(row['faces']['invocation_constant_green'], True)
        self.assertEqual(row['faces']['constant_green_flags'], ['--list'])

    def test_the_constant_green_wins_over_the_exit_code_face(self):
        """⚠⚠⚥ **⚠ 脚本【能】返回非 0，⚠ 而【这条调用】恒绿** ⇒ ⇒ 两个都要报。"""
        row = row_of(self.data, 'fake_listing')
        self.assertEqual(row['faces']['script_can_exit_nonzero'], 'yes')
        self.assertEqual(row['faces']['invocation_constant_green'], True)

    # ── 形状 ④：无面 ＋ 靠退出码 ──
    def test_a_step_without_a_face_but_with_an_exit_code_is_still_a_gate(self):
        row = row_of(self.data, 'fake_exit_only')
        self.assertEqual(row['bucket'], CGRA.BUCKET_NO_FACE_EXIT)
        self.assertEqual(row['faces']['script_can_exit_nonzero'], 'yes')
        self.assertEqual(row['faces']['invocation_constant_green'], None)

    # ── 形状 ⑤：永远 0 ──
    def test_a_step_that_can_never_red_is_unverifiable(self):
        """⚠⚠⚥ **⚠ 判不出来 ⇒ ⇒ 不许折进别的桶**。"""
        row = row_of(self.data, 'fake_zero_only')
        self.assertEqual(row['bucket'], CGRA.BUCKET_UNVERIFIABLE)
        self.assertEqual(row['faces']['script_can_exit_nonzero'], 'no')

    # ── 形状 ⑥：`--mode` 的活体口径 ──
    def test_the_offline_scope_is_reported(self):
        row = row_of(self.data, 'fake_offline_probe')
        self.assertEqual(row['mode_scope'], 'offline')

    def test_the_live_scope_is_reported(self):
        row = row_of(self.data, 'fake_live_probe')
        self.assertEqual(row['mode_scope'], 'live')

    def test_a_live_face_is_counted_as_a_live_gate(self):
        """⚠⚠⚥ **⚠ 夹具必须能认出一个「活体的面」** —— ⚠ 否则真仓那个 0 是【判据瞎了】。"""
        counts = self.data['counts']
        self.assertEqual(counts['steps_face_real_and_live'], 1)

    # ── 形状 ⑦：命令点了一个【不存在】的面 ──
    def test_a_flag_the_script_does_not_declare_is_reported(self):
        """⚠⚠⚥ **⚠ 命令点了源码里没有的面 ⇒ ⇒ 那个闸点了个不存在的东西**。"""
        row = row_of(self.data, 'fake_undeclared')
        self.assertEqual(row['faces']['invoked_faces'],
                         ['--fail-on-ghost'])
        self.assertEqual(row['faces']['declared_faces'], [])
        self.assertEqual(row['faces']['invoked_but_undeclared_faces'],
                         ['--fail-on-ghost'])
        self.assertEqual(row['faces']['effective_faces'], [])

    # ── 形状 ⑧：脚本不在仓里 ──
    def test_a_script_that_is_not_in_the_tree_is_unverifiable(self):
        """⚠⚠⚥ **⚠ 读不到源码 ⇒ ⇒ 不可判** ⇒ ⇒ **不许折成「没有面」**。"""
        row = row_of(self.data, 'ghost_probe')
        self.assertEqual(row['source_status'], 'MISSING')
        self.assertEqual(row['faces']['declared_faces_status'],
                         'UNVERIFIABLE')
        self.assertEqual(row['bucket'], CGRA.BUCKET_UNVERIFIABLE)

    # ── 口径：恒绿判定不许塌成 True ──
    def test_a_face_step_is_not_constant_green(self):
        """⚠⚠⚥ **⚠ 那个面能红 ⇒ ⇒ 那条调用就不是恒绿**。"""
        row = row_of(self.data, 'fake_probe', 0)
        self.assertEqual(row['faces']['invocation_constant_green'], False)

    # ── L1 的读数名订正 ──
    def test_the_l1_reading_no_longer_calls_them_all_probes(self):
        """⚠⚠⚥ **⚠ §5.135 ⑧ 承诺过要改，⚠ 而第一版没改干净**。"""
        detail = self.data['l1_scope']['detail']
        self.assertIn('CI 里跑的脚本', detail)
        self.assertNotIn('探针 8 个', detail)

    # ── L3 ──
    def test_the_red_history_of_a_real_tree_step_is_unverifiable(self):
        """⚠⚠⚥ **⚠ 「这次红过吗」在 CI 上不可判** ⇒ ⇒ 不许折成「不能红」。"""
        row = row_of(self.data, 'fake_probe', 0)
        self.assertEqual(row['red_history'], CGRA.RED_HISTORY_UNKNOWN)

    # ── 口径 ──
    def test_the_flags_are_normalized_with_the_dashes(self):
        """⚠⚠⚥ **⚠ 两个来源给的形状不一样** ⇒ ⇒ 统一。"""
        self.assertEqual(CGRA.normalize_flags(['fail-on-x']), ['--fail-on-x'])
        self.assertEqual(CGRA.normalize_flags(['--fail-on-x']), ['--fail-on-x'])

    def test_the_two_flag_calibers_are_different(self):
        """⚠⚠⚥ **⚠ 「面旗标」与「全部旗标」不是一个口径** —— ⚠ 同名不同义。"""
        self.assertEqual(CGRA.invoked_flags(
            'python3 scripts/x.py --list --fail-on-drift'),
            ['--fail-on-drift', '--list'])

    def test_the_boolean_branch_in_an_and_shape_is_found(self):
        """⚠⚠⚥ **⚠ `if args.X and cond:` 那个形状第一版认不出来**。"""
        self.assertTrue(CGRA._mentions_flag(
            ast.parse('if args.fail_on_drift and data["d"]:\n    pass\n').body[0].test,
            'fail_on_drift'))
        self.assertFalse(CGRA._mentions_flag(
            ast.parse('if args.other:\n    pass\n').body[0].test, 'fail_on_drift'))

    def test_the_branch_verdict_keeps_the_unverifiable_state(self):
        """⚠⚠⚥ **⚠ 判不出来 ⇒ ⇒ 不许折成 False**（⚠ 那是假绿）。"""
        tree = ast.parse('if args.X:\n    pass\n')
        self.assertIsNone(CGRA.branch_constant_green(tree, '--x', {}))

    def test_the_counts_add_up(self):
        counts = self.data['counts']
        self.assertEqual(
            counts['steps_with_effective_face']
            + counts['steps_without_face'],
            counts['ci_script_steps'])

    def test_the_l1_reading_is_borrowed_not_recomputed(self):
        """⚠⚠⚥ **⚠ 「哪棵树」直接引 §5.135** ⇒ ⇒ 一个字节都没复制。"""
        self.assertIn('l1_scope', self.data)
        self.assertIn('量真树', self.data['l1_scope']['detail'])


class TestUnreadableWorkflow(unittest.TestCase):
    """⚠⚠⚥ **⚠ 读不到 ≠ 没有闸** —— ⚠ 但两者都不许折成「有闸」。"""

    def test_an_unreadable_workflow_is_unverifiable(self):
        repo, data = fixture_audit(with_workflow=False)
        self.addCleanup(repo.cleanup)
        self.assertEqual(data['verdict'], 'UNVERIFIABLE')
        self.assertEqual(data['steps'], [])

    def test_an_unreadable_workflow_says_so(self):
        repo, data = fixture_audit(with_workflow=False)
        self.addCleanup(repo.cleanup)
        self.assertIn('不可判', data['detail'])


class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥ **⚠ 真仓断言** —— ⚠ 那才是 CI 上的真闸。"""

    def setUp(self):
        self.data = CGRA.audit(root=str(ROOT), now='2026-10-28T05:30:00Z')

    def test_the_real_repo_has_nine_script_steps(self):
        """⚠⚠⚥ **⚠ §5.174：8 → 9**（⚠ **旧锚点必须跟着真值走**）。

        ⚠ **新增的那一步**（⚠ 「Measure the suite denominator on CI」）是 **⚠ 只产读数** 的一步
        ⇒ ⇒ **它永远绿** ⇒ ⇒ **⇒ 归 `unverifiable` 桶**（⚠ 「判不出来」⇒ ⇒ **不许折进别的桶**）。
        """
        self.assertEqual(self.data['counts']['ci_script_steps'], 9)

    def test_the_reading_only_step_is_unverifiable(self):
        """⚠⚠⚥ **⚠ 那一步恒绿 ⇒ ⇒ 归【判不出来】那一桶**（⚠ **不许折进「有闸」**）。"""
        self.assertEqual(self.data['counts']['steps_unverifiable'], 1)
        rows = [row for row in self.data['steps']
                if row['bucket'] == CGRA.BUCKET_UNVERIFIABLE]
        self.assertEqual([row['script'] for row in rows],
                         ['suite_denominator_audit'])

    def test_the_real_repo_has_five_steps_with_a_face(self):
        self.assertEqual(self.data['counts']['steps_with_effective_face'], 5)

    def test_three_of_them_are_reachable_on_a_real_tree(self):
        self.assertEqual(self.data['counts']['steps_face_on_real_tree'], 3)

    def test_two_of_them_run_only_on_a_fake_tree(self):
        self.assertEqual(self.data['counts']['steps_face_on_fake_tree'], 2)

    def test_one_step_is_constant_green(self):
        """⚠⚠⚥ **⚠ 那一步只列清单 ⇒ ⇒ 它绿了不代表它核过什么**。"""
        self.assertEqual(self.data['counts']['steps_without_face_constant_green'],
                         1)
        rows = [row for row in self.data['steps']
                if row['bucket'] == CGRA.BUCKET_NO_FACE_CONSTANT]
        self.assertEqual([row['script'] for row in rows],
                         ['declaration_drift_sweep'])

    def test_no_gate_measures_the_live_tree(self):
        """⚠⚠⚥⚠▣ **⚠ 实测（2026-10-28）：CI 里没有一道闸量的是【真机活体】**。"""
        self.assertEqual(self.data['counts']['steps_face_real_and_live'], 0)
        self.assertFalse(
            self.data['stable']['a_gate_measures_the_live_tree_exists'])

    def test_the_two_fake_tree_gates_are_the_known_ones(self):
        rows = [row['script'] for row in self.data['steps']
                if row['bucket'] == CGRA.BUCKET_FACE_FAKE]
        self.assertEqual(rows, ['compute_capability_probe', 'goal_vision_probe'])

    def test_the_red_history_is_unverifiable_for_the_real_tree_steps(self):
        for row in self.data['steps']:
            if row['tree'] != 'gate_on_fake_tree':
                self.assertEqual(row['red_history'], CGRA.RED_HISTORY_UNKNOWN)

    def test_the_reading_carries_its_provenance(self):
        prov = self.data['provenance']
        self.assertIn('measured_from', prov)
        self.assertIn('machine_id', prov)
        self.assertIn('machine_node', prov)

    def test_the_json_output_is_serialisable(self):
        text = json.dumps(self.data, ensure_ascii=False, sort_keys=True)
        self.assertIn('steps_face_real_and_live', text)


class TestContract(unittest.TestCase):
    """⚠⚠⚥ **⚠ 家规** —— ⚠ 形状契约。"""

    def test_the_script_has_no_python_source_path_literal(self):
        """⚠⚠⚥ **⚠ 脚本源码里不许出现任何 Python 源文件路径字面量**。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        bad = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                value = node.value
                if value.endswith('.py') and '/' in value:
                    bad.append(value)
        self.assertEqual(bad, [])

    def test_the_script_does_not_hardcode_the_fake_sentinel_shape(self):
        """⚠⚠⚥ **⚠ 哨兵是【形状】不是【名单】** ⇒ ⇒ 不许把它写死。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            source = fh.read()
        self.assertNotIn('/nonexistent', source)
        self.assertIn('ci_scope_audit', source)

    def test_the_script_has_no_posix_trap_shape(self):
        """⚠⚠⚥ **⚠ §5.115：仓内不许再出现 POSIX 陷阱形状**。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        bad = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
            if name in ('run', 'check_output', 'check_call'):
                bad.append(name)
        self.assertEqual(bad, [])

    def test_the_script_is_not_a_probe(self):
        """⚠⚠⚥ **⚠ 探针数仍 13** —— ⚠ 文件名不许以 `_probe.py` 结尾。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_the_script_adds_no_gate_face(self):
        """⚠⚠⚥ **⚠ 门禁面仍 41** —— ⚠ 不许自己声明判红面。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        flags = set()
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, 'attr', None) or getattr(node.func, 'id', None)
            if name != 'add_argument':
                continue
            for arg in node.args:
                if (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                        and arg.value.startswith('--fail-on-')):
                    flags.add(arg.value)
        self.assertEqual(flags, set())

    def test_the_script_does_not_copy_the_other_judges(self):
        """⚠⚠⚥ **⚠ 唯一实现不许复制** ⇒ ⇒ 那两份都得是【引】的。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            source = fh.read()
        self.assertIn('import ci_scope_audit', source)
        self.assertIn('import opt_in_faces', source)

    def test_the_wave_is_registered_in_the_plan(self):
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('5.136', text)
        self.assertIn('ci_gate_reachability_audit.py', text)

    def test_the_rules_are_registered_in_the_plan(self):
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        for number in ('第三百五十', '第三百五十一', '第三百五十二'):
            self.assertIn(number, text)

    def test_the_audit_is_registered_in_agents(self):
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('ci_gate_reachability_audit.py', text)


if __name__ == '__main__':
    unittest.main()
