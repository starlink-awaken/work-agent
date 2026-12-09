# -*- coding: utf-8 -*-
"""closeout 超龄只读审计的合同测试（2026-12-09 治理波次立项）。

⚠ hermetic：夹具自带假 `CLOSEOUT_ROOT` ⇒ ⇒ **两台机跑出来的数必须一样**，
不读本机真实 closeout 目录。

⚠ 只读合同：审计跑完前后，夹具目录的 mtime / 条目 / 体量**逐项不变**——
本审计的红线是「只报告，不删除」。

⚠ 零 skip：本文件不写任何 skipUnless 面（KNOWN_SKIP_SURFACE 按模块登记面数，
新增面必须先登记——这里通过不产生面来回避登记）。
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import closeout_retention_audit as audit  # noqa: E402
from _bounded_read import run_bounded  # noqa: E402  —— bounded 子进程纪律（§5.114）


def _make_root(parent: Path) -> Path:
    root = parent / 'closeouts-fake'
    root.mkdir()
    for name in ('20261201-alpha', '20261202-beta'):
        (root / name).mkdir()
        (root / name / 'tree').mkdir()
        (root / name / 'tree' / 'note.txt').write_text('x', encoding='utf-8')
    # 一个超龄目录：mtime 设到 40 天前
    old = root / '20261101-stale'
    old.mkdir()
    (old / 'tree').mkdir()
    stale = time.time() - 40 * audit.SECONDS_PER_DAY
    os.utime(old, (stale, stale))
    return root


class ScanContract(unittest.TestCase):
    """scan() 的超龄判定、只读性与不可判语义。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = _make_root(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_scan_reports_all_snapshot_dirs(self):
        snapshots, exists = audit.scan(self.root, False, time.time())
        self.assertTrue(exists)
        self.assertEqual(
            sorted(s['name'] for s in snapshots),
            ['20261101-stale', '20261201-alpha', '20261202-beta'])

    def test_stale_snapshot_is_over_threshold_days(self):
        snapshots, _ = audit.scan(self.root, False, time.time())
        by_name = {s['name']: s for s in snapshots}
        self.assertGreater(by_name['20261101-stale']['age_days'], 30)
        self.assertLess(by_name['20261201-alpha']['age_days'], 1)

    def test_scan_is_readonly(self):
        before = {p.name: (p.stat().st_mtime, sorted(q.name for q in p.iterdir()))
                  for p in self.root.iterdir()}
        audit.scan(self.root, True, time.time())
        after = {p.name: (p.stat().st_mtime, sorted(q.name for q in p.iterdir()))
                 for p in self.root.iterdir()}
        self.assertEqual(before, after)

    def test_missing_root_is_undecidable_not_zero(self):
        snapshots, exists = audit.scan(Path(self._tmp.name) / 'nope', False, time.time())
        self.assertFalse(exists)
        self.assertEqual(snapshots, [])

    def test_measure_bytes_reports_size(self):
        snapshots, _ = audit.scan(self.root, True, time.time())
        by_name = {s['name']: s for s in snapshots}
        self.assertEqual(by_name['20261201-alpha']['bytes'], 1)


class CliContract(unittest.TestCase):
    """全链路 CLI：退出码 0/2/3 与 --json 读数形状。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = _make_root(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def _run(self, *extra, root=None):
        """bounded 子进程跑审计 CLI —— 不用裸 subprocess.run(timeout=)（§5.114）。"""
        env = dict(os.environ)
        env['CLOSEOUT_ROOT'] = str(root if root is not None else self.root)
        return run_bounded(
            (sys.executable, '-B',
             str(ROOT / 'scripts' / 'closeout_retention_audit.py'))
            + tuple(extra),
            timeout=60, env=env)

    def test_exit_0_when_nothing_over_threshold(self):
        proc = self._run('--max-age-days', '400')
        self.assertEqual(proc['returncode'], 0, proc['stderr'])

    def test_exit_2_when_stale_overflows(self):
        proc = self._run('--max-age-days', '30')
        self.assertEqual(proc['returncode'], 2, proc['stderr'])
        self.assertIn('20261101-stale', proc['stdout'])

    def test_exit_3_when_root_missing_is_undecidable(self):
        proc = self._run(root=Path(self._tmp.name) / 'no-such-root')
        self.assertEqual(proc['returncode'], 3)
        self.assertIn('不可判', proc['stderr'])

    def test_json_reading_shape_and_provenance(self):
        proc = self._run('--json', '--max-age-days', '400')
        self.assertEqual(proc['returncode'], 0, proc['stderr'])
        reading = json.loads(proc['stdout'])
        self.assertEqual(reading['schema'], audit.SCHEMA)
        self.assertEqual(reading['snapshots_total'], 3)
        self.assertIn('measured_from', reading['provenance'])
        self.assertIn('machine_node', reading['provenance'])
        self.assertIn('code_identity', reading)


if __name__ == '__main__':
    unittest.main()
