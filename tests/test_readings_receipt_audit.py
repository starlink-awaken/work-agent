"""**「读数包」的回执**的合同测试（§5.169）。

⚠⚠⚥⚠▣ **主题**（⚠ §5.164 之后）——
⚠ 日常入口每天落一份读数包（⚠ 落在仓外）⇒ ⇒ ⚠ **但「有读数、没回执」**
⇒ ⇒ ⚠ **没有任何东西读那份包** ⇒ ⇒ ⚠ 「今天和昨天有什么不同」没人知道
⇒ ⇒ ⚠ **§5.169 的落点**：⚠ **留存 ＋ 回执是一件事**（⚠ 留着的意义就是【能比】）

⚠⚠⚥⚠▣ **⚠ 本测试钉住五件事**——
① ⚠ **四态不许折**（⚠ `COMPARED` / `FIRST_RUN` / `UNJUDGEABLE` / `DEGRADED`）
② ⚠ **「只有一份」不许折成「没变」**（⚠ 那是一句**假话** ⇒ ⇒ `FIRST_RUN`）
③ ⚠ **「读不到」不许折成「没变」**（⚠ `UNJUDGEABLE` / `DEGRADED`）
④ ⚠ **逐条点名**（⚠ 状态变了 / 读数变了 / 新增 / 消失 ⇒ ⇒ 四类分开报）
⑤ ⚠ **状态变了与读数变了是两件事**（⚠ 载荷变了但状态没变 ⇒ ⇒ 也要看得见）

⚠ **hermetic**：⚠ 夹具自带假包（⚠ 落在临时目录 ⇒ ⇒ **不读真包、不读机器状态**）
⇒ ⇒ **两台机跑出来的数必须一样**
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
SCRIPT = ROOT / 'scripts' / 'readings_receipt_audit.py'


def load_module():
    spec = importlib.util.spec_from_file_location('readings_receipt_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RECEIPT = load_module()


def bundle(generated_at, entries, retention=None):
    """⚠ **造一份假包**（⚠ 形状对齐 `daily_readings` 的读数包）。"""
    counts = {}
    for row in entries:
        counts[row.get('state')] = counts.get(row.get('state'), 0) + 1
    out = {
        'tool': 'daily_readings',
        'generated_at': generated_at,
        'counts': counts,
        'entries': entries,
    }
    if retention is not None:
        out['retention'] = retention
    return out


def entry(name, state='READING', payload=None):
    return {'name': name, 'state': state, 'payload': payload,
            'exit_code': 0, 'seconds': 0.1}


class StateContract(unittest.TestCase):
    """⚠ **四态不许折**。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _write(self, name, payload):
        path = self.dir / name
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
        return path

    def test_two_bundles_are_compared(self):
        """⚠ **两份都在 ⇒ ⇒ 逐条对得上**。"""
        self._write('readings-20261101T010000Z.json',
                    bundle('2026-11-01T01:00:00Z', [entry('a')]))
        self._write('readings-20261102T010000Z.json',
                    bundle('2026-11-02T01:00:00Z', [entry('a')]))
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.COMPARED)
        self.assertEqual(data['summary']['compared'], 1)

    def test_one_bundle_is_first_run_not_unchanged(self):
        """⚠⚠⚥ **只有一份 ⇒ ⇒ 不是「没变」**（⚠ 那是一句**假话** ⇒ ⇒ `FIRST_RUN`）。"""
        self._write('readings-20261101T010000Z.json',
                    bundle('2026-11-01T01:00:00Z', [entry('a')]))
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.FIRST_RUN)
        self.assertTrue(data['note'])
        self.assertEqual(data['summary']['compared'], 0)

    def test_no_bundle_is_unjudgeable(self):
        """⚠⚠⚥ **读不到 ⇒ ⇒ 不可判**（⚠ 不许折成「没变」）。"""
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.UNJUDGEABLE)
        self.assertTrue(data['note'])

    def test_an_unreadable_earlier_bundle_is_degraded(self):
        """⚠⚠⚥ **半截的比对不许当完整比对**（⚠ 读得到新的、读不到旧的）。"""
        self._write('readings-20261102T010000Z.json',
                    bundle('2026-11-02T01:00:00Z', [entry('a')]))
        (self.dir / 'readings-20261101T010000Z.json').write_text(
            '这不是 JSON', encoding='utf-8')
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.DEGRADED)
        self.assertEqual(data['summary']['compared'], 0)

    def test_an_unreadable_later_bundle_is_unjudgeable(self):
        """⚠⚠⚥⚠▣ **新那一份读不到 ⇒ ⇒ 不可判**（⚠ 不许折成「对上了」）。"""
        (self.dir / 'readings-20261102T010000Z.json').write_text(
            '这不是 JSON', encoding='utf-8')
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['state'], RECEIPT.UNJUDGEABLE)
        self.assertTrue(data['note'])

    def test_the_four_states_are_four_different_strings(self):
        states = {RECEIPT.COMPARED, RECEIPT.FIRST_RUN,
                  RECEIPT.UNJUDGEABLE, RECEIPT.DEGRADED}
        self.assertEqual(len(states), 4)


class CompareContract(unittest.TestCase):
    """⚠ **逐条点名**（⚠ 四类分开报）。"""

    def _two(self, before, after):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        (self.dir / 'readings-20261101T010000Z.json').write_text(
            json.dumps(before, ensure_ascii=False), encoding='utf-8')
        (self.dir / 'readings-20261102T010000Z.json').write_text(
            json.dumps(after, ensure_ascii=False), encoding='utf-8')
        return RECEIPT.audit(out_dir=str(self.dir))

    def test_a_state_change_is_reported(self):
        """⚠ **状态变了要点名**（⚠ `SKIPPED` → `READING` ⇒ ⇒ 那是「变了」）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a', state='SKIPPED')]),
            bundle('2026-11-02T01:00:00Z', [entry('a', state='READING')]))
        self.assertEqual(data['summary']['state_changed'], 1)
        row = data['entries'][0]
        self.assertEqual(row['before_state'], 'SKIPPED')
        self.assertEqual(row['after_state'], 'READING')

    def test_a_payload_change_is_reported_separately(self):
        """⚠⚠⚥ **状态没变、读数变了 ⇒ ⇒ 也要看得见**（⚠ 那是最容易漏的一类）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a', payload={'v': 1})]),
            bundle('2026-11-02T01:00:00Z', [entry('a', payload={'v': 2})]))
        self.assertEqual(data['summary']['state_changed'], 0)
        self.assertEqual(data['summary']['payload_changed'], 1)

    def test_a_null_payload_becoming_real_is_a_change(self):
        """⚠⚠⚥⚠▣ **§5.168 那个洞在这里会显形**：⚠ `null` → 真载荷 ⇒ ⇒ **读数变了**。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a', payload=None)]),
            bundle('2026-11-02T01:00:00Z', [entry('a', payload={'v': 1})]))
        self.assertEqual(data['summary']['payload_changed'], 1)

    def test_an_added_entry_is_named(self):
        """⚠ **清单多了一条 ⇒ ⇒ 要点名**（⚠ 那不是「读数变了」）。"""
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a')]),
            bundle('2026-11-02T01:00:00Z', [entry('a'), entry('b')]))
        self.assertEqual(data['summary']['added'], 1)
        self.assertEqual(data['summary']['removed'], 0)

    def test_a_removed_entry_is_named(self):
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a'), entry('b')]),
            bundle('2026-11-02T01:00:00Z', [entry('a')]))
        self.assertEqual(data['summary']['removed'], 1)

    def test_an_unchanged_entry_is_not_counted_as_changed(self):
        data = self._two(
            bundle('2026-11-01T01:00:00Z', [entry('a', payload={'v': 1})]),
            bundle('2026-11-02T01:00:00Z', [entry('a', payload={'v': 1})]))
        self.assertEqual(data['summary']['state_changed'], 0)
        self.assertEqual(data['summary']['payload_changed'], 0)

    def test_the_digest_ignores_key_order(self):
        """⚠ **摘要要规范化**（⚠ 键序不同不算变）。"""
        self.assertEqual(RECEIPT.digest({'a': 1, 'b': 2}),
                         RECEIPT.digest({'b': 2, 'a': 1}))

    def test_the_digest_differs_for_different_content(self):
        self.assertNotEqual(RECEIPT.digest({'a': 1}), RECEIPT.digest({'a': 2}))


class RetentionReceiptContract(unittest.TestCase):
    """⚠ **留存要进回执**（⚠ 剪了多少、还剩多少 ⇒ ⇒ 得看得见）。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_the_retention_of_the_new_bundle_is_reported(self):
        retention = {'keep': 14, 'pruned': ['readings-20261001T000000Z.json'],
                     'pruned_count': 1, 'remaining': 14}
        (self.dir / 'readings-20261101T010000Z.json').write_text(
            json.dumps(bundle('2026-11-01T01:00:00Z', [entry('a')])),
            encoding='utf-8')
        (self.dir / 'readings-20261102T010000Z.json').write_text(
            json.dumps(bundle('2026-11-02T01:00:00Z', [entry('a')], retention)),
            encoding='utf-8')
        data = RECEIPT.audit(out_dir=str(self.dir))
        self.assertEqual(data['later']['retention']['remaining'], 14)
        self.assertEqual(data['later']['retention']['pruned_count'], 1)


class ExitCodeContract(unittest.TestCase):
    """⚠ **退出码不承载红不红**（⚠ 只产读数 ⇒ ⇒ 恒 0）。"""

    def test_the_audit_never_exits_red(self):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = RECEIPT.main(['--dir', tempfile.mkdtemp(), '--json'])
        self.assertEqual(code, 0)


class BoundaryContract(unittest.TestCase):
    """⚠ **硬边界**（⚠ 改任何一条都要重想）。"""

    def test_it_is_not_a_probe(self):
        """⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ 探针数仍 13）。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_it_adds_no_fail_on_flag(self):
        """⚠ **不加判红面**（⚠ ⇒ ⇒ 门禁面仍 41）。"""
        text = SCRIPT.read_text(encoding='utf-8')
        self.assertNotIn("add_argument('--fail-on", text)

    def test_it_writes_nothing(self):
        """⚠⚠⚥ **只读**（⚠ 不许写、不许剪、不许改任何东西）。"""
        text = SCRIPT.read_text(encoding='utf-8')
        for forbidden in ('write_text', 'unlink', 'rmtree', 'mkdir'):
            self.assertNotIn(forbidden, text,
                             '⚠ 只读判据里不许出现 %s' % forbidden)


if __name__ == '__main__':
    unittest.main()
