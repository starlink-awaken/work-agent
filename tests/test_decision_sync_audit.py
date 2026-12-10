# -*- coding: utf-8 -*-
"""决策同步对账审计的合同测试（2026-12-09 体系优化方案 W-S1）。

⚠ hermetic：GENESIS_ROOT 注入临时夹具目录（假 decisions.md + 假看板 JSON）
⇒ ⇒ 不读真实 Genesis 目录、两台机跑出来的数必须一样。
⚠ 只读合同：审计跑完前后夹具目录逐字节不变。
⚠ 零 skip：不写任何 skipUnless 面。
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import decision_sync_audit as audit  # noqa: E402
from _bounded_read import run_bounded  # noqa: E402  —— bounded 子进程纪律（§5.114）


FAKE_DECISIONS = """# decisions（夹具）

| ID | 日期 | 状态 | 事项 |
|---|---|---|---|
| DEC-20261209-09 | 2026-12-09 | 已授权 | J05 应用级恢复验证授权。 |
| DEC-20261209-10 | 2026-12-09 | 已批准 | work-agent 仓角色登记。 |
"""

FAKE_BOARD = {
    'updated_at_utc': '2026-12-09T08:11:44Z',
    'pending_decisions': [
        {'decision_id': 'DEC-P1-J05-RESTORE-NEXT', 'priority': 'P1'},
    ],
    'decision_history': [
        {'decision_id': 'DEC-20261209-09', 'summary': 'resolved'},
        {'decision_id': 'DEC-GHOST-01', 'summary': 'board-only'},
    ],
}


def _make_root(parent: Path, decisions_text=FAKE_DECISIONS, board=FAKE_BOARD) -> Path:
    root = parent / 'genesis-fake'
    (root / 'registry').mkdir(parents=True)
    (root / 'genesis-collaboration/status').mkdir(parents=True)
    (root / 'registry' / 'decisions.md').write_text(decisions_text, encoding='utf-8')
    (root / 'genesis-collaboration' / 'status' / 'global-command-board.json').write_text(
        json.dumps(board, ensure_ascii=False), encoding='utf-8')
    return root


class ReconcileContract(unittest.TestCase):
    """三态判定逻辑（纯函数，字符串夹具）。"""

    def test_synced_when_pending_cleared(self):
        decisions = {'DEC-1': ('已授权', 'note')}
        rows, drift = audit.reconcile(decisions, pending=set(), history={'DEC-1'})
        self.assertEqual(drift, 0)
        self.assertEqual(rows[0]['state'], 'SYNCED')

    def test_drifted_pending_when_board_still_holds(self):
        decisions = {'DEC-1': ('已授权', 'note')}
        rows, drift = audit.reconcile(decisions, pending={'DEC-1'}, history=set())
        self.assertEqual(drift, 1)
        self.assertEqual(rows[0]['state'], 'DRIFTED_PENDING')

    def test_drifted_history_when_board_only(self):
        rows, drift = audit.reconcile({}, pending=set(), history={'GHOST'})
        self.assertEqual(drift, 1)
        self.assertEqual(rows[0]['state'], 'DRIFTED_HISTORY')

    def test_parse_decisions_reads_table_rows_only(self):
        out = audit.parse_decisions(FAKE_DECISIONS)
        self.assertEqual(sorted(out), ['DEC-20261209-09', 'DEC-20261209-10'])
        self.assertIn('已授权', out['DEC-20261209-09'][0])

    def test_parse_board_tolerates_missing_fields(self):
        pending, history = audit.parse_board({'updated_at_utc': 'x'})
        self.assertEqual((pending, history), (set(), set()))


class CliContract(unittest.TestCase):
    """全链路 CLI：退出码 0/2/3 与 --json 形状（bounded 子进程）。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = _make_root(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def _run(self, *extra, root=None):
        env = dict(os.environ)
        env['GENESIS_ROOT'] = str(root if root is not None else self.root)
        return run_bounded(
            (sys.executable, '-B',
             str(ROOT / 'scripts' / 'decision_sync_audit.py')) + tuple(extra),
            timeout=60, env=env)

    def test_exit_2_when_board_history_has_ghost(self):
        # 夹具：DEC-09/10 已批且不在 pending，但 history 有 GHOST ⇒ 1 漂移
        proc = self._run()
        self.assertEqual(proc['returncode'], 2, proc['stderr'])
        self.assertIn('DEC-GHOST-01', proc['stdout'])

    def test_exit_0_when_fully_synced(self):
        board = {'updated_at_utc': 'z', 'pending_decisions': [],
                 'decision_history': [
                     {'decision_id': 'DEC-20261209-09'},
                     {'decision_id': 'DEC-20261209-10'}]}
        root = _make_root(Path(self._tmp.name) / 'ok', board=board)
        proc = self._run(root=root)
        self.assertEqual(proc['returncode'], 0, proc['stderr'])

    def test_exit_3_when_root_undecidable(self):
        proc = self._run(root=Path(self._tmp.name) / 'nope')
        self.assertEqual(proc['returncode'], 3)
        self.assertIn('不可判', proc['stderr'])

    def test_json_reading_shape_and_provenance(self):
        proc = self._run('--json')
        self.assertEqual(proc['returncode'], 2, proc['stderr'])
        reading = json.loads(proc['stdout'])
        self.assertEqual(reading['schema'], audit.SCHEMA)
        self.assertIn('provenance', reading)
        self.assertIn('code_identity', reading)
        self.assertEqual(reading['drift_count'], 1)

    def test_audit_is_readonly(self):
        before = sorted(
            (str(p.relative_to(self.root)), p.stat().st_mtime)
            for p in self.root.rglob('*') if p.is_file())
        self._run()
        after = sorted(
            (str(p.relative_to(self.root)), p.stat().st_mtime)
            for p in self.root.rglob('*') if p.is_file())
        self.assertEqual(before, after)


if __name__ == '__main__':
    unittest.main()