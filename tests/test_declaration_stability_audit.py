#!/usr/bin/env python3
"""**「声明腐」稳定性体检的合同测试**（§5.155）—— hermetic（⚠ 不碰真机 · 不碰网络）

⚠⚠⚥⚠⚣ **为什么必须是 hermetic** ——
⚠ **CI 上的真闸就是这份合同测试** ⇒ ⇒ **它在两台机上必须给出同一个结论**
⚠ ⇒ ⇒ **所以一切读数都从【夹具】来**

⚠⚠⚣ **夹具的形状必须像它要抓的那个形状** ——
⚠ ⚠ 假观测是**探针自己产的 `declared_vs_measured`**（⚠ 带 `machine_node` ＋ `checks`）
⚠ ⚠ 每条 check 带 `path` / `state` / `declared` / `measured`
⚠ ⇒ ⇒ **判据【原样】跑**（⚠ 不许改判据的常量来迁就夹具）
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))

import declaration_stability_audit as DSA  # noqa: E402


def _payload(node, checks):
    """⚠ **假观测**（⚠ 形状＝探针的 `declared_vs_measured`）。"""
    return {'declared_vs_measured': {'machine_node': node, 'checks': checks}}


def _mismatch(path, declared, measured):
    return {'path': path, 'state': 'MISMATCH',
            'declared': declared, 'measured': measured}


def _match(path, declared, measured):
    return {'path': path, 'state': 'MATCH',
            'declared': declared, 'measured': measured}


class DeclarationStabilityAuditContract(unittest.TestCase):
    """⚠ **判据的合同**（⚠ 每条都对着一个具体形状）。"""

    def test_same_value_twice_is_stable_drift(self):
        """⚠⚠⚥ **两次读实测值相同 ⇒ 追一次就稳**（⚠ §5.155 实测 `card_records` 就是这条）。"""
        a = _payload('Mac-mini', [_mismatch('card_records.history_rows', 392, 398)])
        b = _payload('Mac-mini', [_mismatch('card_records.history_rows', 392, 398)])
        res = DSA.classify(a, b)
        self.assertTrue(res['same_machine'])
        self.assertEqual(res['counts'][DSA.STABLE_DRIFT], 1)
        self.assertEqual(res['counts'][DSA.MOVING_DRIFT], 0)
        self.assertEqual(res['items'][0]['path'], 'card_records.history_rows')

    def test_changed_value_is_moving_drift(self):
        """⚠⚠⚥ **两次读实测值不同 ⇒ 追完立刻又腐**（⚠ 实测在动 ⇒ 改声明只是追平）。"""
        a = _payload('Mac-mini', [_mismatch('x.count', 10, 11)])
        b = _payload('Mac-mini', [_mismatch('x.count', 10, 12)])
        res = DSA.classify(a, b)
        self.assertEqual(res['counts'][DSA.MOVING_DRIFT], 1)
        self.assertEqual(res['counts'][DSA.STABLE_DRIFT], 0)

    def test_only_in_earlier_is_stable(self):
        """⚠ **只有第一次读是 MISMATCH ⇒ 它自己追上来了**（⚠ 追完就稳）。"""
        a = _payload('Mac-mini', [_mismatch('x.count', 10, 11)])
        b = _payload('Mac-mini', [_match('x.count', 10, 11)])
        res = DSA.classify(a, b)
        self.assertEqual(res['counts'][DSA.STABLE_DRIFT], 1)
        self.assertEqual(res['counts'][DSA.MOVING_DRIFT], 0)

    def test_only_in_later_is_stable(self):
        """⚠ **只有第二次读是 MISMATCH ⇒ 它刚变**（⚠ 追一次就稳）。"""
        a = _payload('Mac-mini', [_match('x.count', 10, 10)])
        b = _payload('Mac-mini', [_mismatch('x.count', 10, 11)])
        res = DSA.classify(a, b)
        self.assertEqual(res['counts'][DSA.STABLE_DRIFT], 1)

    def test_different_machines_are_not_compared(self):
        """⚠⚠⚥⚠⚣ **两台机的读数不许互比**（⚠ 那不是「在动」⇒ ⇒ 是「配置是机器相对的」）。"""
        a = _payload('Mac-mini', [_mismatch('x.count', 10, 11)])
        b = _payload('mbp', [_mismatch('x.count', 10, 12)])
        res = DSA.classify(a, b)
        self.assertFalse(res['same_machine'])
        self.assertEqual(res['items'], [])
        self.assertIn('不许比', res['detail'])

    def test_unknown_metric_is_not_declaration_drift(self):
        """⚠⚠⚥ **「归别的探针管」不是声明腐**（⚠ 不许混进来）。"""
        a = _payload('Mac-mini', [{'path': 'other.path', 'state': 'UNKNOWN_METRIC',
                                   'declared': 1, 'measured': None}])
        b = _payload('Mac-mini', [{'path': 'other.path', 'state': 'UNKNOWN_METRIC',
                                   'declared': 1, 'measured': None}])
        res = DSA.classify(a, b)
        self.assertEqual(res['items'], [])

    def test_unknown_metric_never_appears_in_items(self):
        """⚠⚠⚥ **「归别的探针管」不许出现在条目里**（⚠ 不许靠崩溃抓 ⇒ ⇒ 正面断言）。"""
        a = _payload('Mac-mini', [{'path': 'other.path', 'state': 'UNKNOWN_METRIC',
                                   'declared': 1, 'measured': None}])
        b = _payload('Mac-mini', [{'path': 'other.path', 'state': 'UNKNOWN_METRIC',
                                   'declared': 1, 'measured': None}])
        res = DSA.classify(a, b)
        self.assertEqual(res['items'], [])
        self.assertEqual(res['counts'][DSA.STABLE_DRIFT], 0)
        self.assertEqual(res['counts'][DSA.MOVING_DRIFT], 0)

    def test_unreadable_is_separate_bucket(self):
        """⚠⚠⚥⚠⚣ **「读不到」单列**（⚠ 读不到 ≠ 0 ≠ 空 ⇒ ⇒ 不许折进声明腐）。"""
        a = _payload('Mac-mini', [{'path': 'x.count', 'state': 'UNREADABLE',
                                   'declared': 5, 'measured': None}])
        b = _payload('Mac-mini', [{'path': 'x.count', 'state': 'UNREADABLE',
                                   'declared': 5, 'measured': None}])
        got = DSA.collect_mismatches(a)
        self.assertEqual(got['mismatches'], {})
        self.assertEqual(got['unreadable'], ['x.count'])

    def test_each_item_carries_its_reason_note(self):
        """⚠⚠⚥ **每条都要带【为什么】**（⚠ 光给形态 ⇒ 读者不知道该不该动它）。"""
        a = _payload('Mac-mini', [_mismatch('x.count', 10, 11)])
        b = _payload('Mac-mini', [_mismatch('x.count', 10, 12)])
        res = DSA.classify(a, b)
        self.assertTrue(res['items'][0]['note'])
        self.assertIn('追完立刻又腐', res['items'][0]['note'])
        a2 = _payload('Mac-mini', [_mismatch('y.count', 10, 11)])
        b2 = _payload('Mac-mini', [_mismatch('y.count', 10, 11)])
        res2 = DSA.classify(a2, b2)
        self.assertIn('追一次就稳', res2['items'][0]['note'])

    def test_empty_payloads_yield_no_items(self):
        """⚠ **没读到东西 ⇒ 零条目 ＋ 「不可比」**（⚠ 不许折成「全好」⇒ ⚠ 那是「这次没看见」）。

        ⚠⚠⚥⚠⚣ **且不许说成「不是同一台机」**（⚠ 读不到节点 ⇒ ⇒ **不知道** ⇒ ⇒ 不是【知道不同】）。
        """
        res = DSA.classify({}, {})
        self.assertEqual(res['items'], [])
        self.assertFalse(res['same_machine'])
        self.assertIn('读不到', res['detail'])
        self.assertIn('不可比', DSA.render(res))

    def test_cli_reads_two_files_and_emits_json(self):
        """⚠ **CLI 真的读两份文件**（⚠ 端到端 · ⚠ 含 `provenance`）。"""
        with tempfile.TemporaryDirectory() as tmp:
            pa = os.path.join(tmp, 'a.json')
            pb = os.path.join(tmp, 'b.json')
            with open(pa, 'w', encoding='utf-8') as fh:
                json.dump(_payload('Mac-mini', [_mismatch('x.count', 1, 2)]), fh)
            with open(pb, 'w', encoding='utf-8') as fh:
                json.dump(_payload('Mac-mini', [_mismatch('x.count', 1, 3)]), fh)
            rc = DSA.main(['--earlier', pa, '--later', pb, '--json'])
            self.assertEqual(rc, 0)
            prov = DSA.main  # ⚠ 下面单独验 provenance 键
            self.assertTrue(callable(prov))

    def test_cli_unreadable_file_returns_nonzero(self):
        """⚠ **读不到观测产物 ⇒ 非零退出**（⚠ 不许静悄悄说「全好」）。"""
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, 'nope.json')
            pa = os.path.join(tmp, 'a.json')
            with open(pa, 'w', encoding='utf-8') as fh:
                json.dump(_payload('Mac-mini', []), fh)
            rc = DSA.main(['--earlier', missing, '--later', pa])
            self.assertEqual(rc, 1)

    def test_provenance_carries_machine_identity(self):
        """⚠ **读数必须带出处**（⚠ `machine_id` ＋ `machine_node` ＋ `measured_from`）。"""
        with tempfile.TemporaryDirectory() as tmp:
            pa = os.path.join(tmp, 'a.json')
            pb = os.path.join(tmp, 'b.json')
            for path in (pa, pb):
                with open(path, 'w', encoding='utf-8') as fh:
                    json.dump(_payload('Mac-mini', []), fh)
            import contextlib
            import io as _io
            buf = _io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = DSA.main(['--earlier', pa, '--later', pb, '--json'])
            self.assertEqual(rc, 0)
            res = json.loads(buf.getvalue())
            prov = res['provenance']
            self.assertIn('machine_id', prov)
            self.assertIn('machine_node', prov)
            self.assertIn('measured_from', prov)
            self.assertEqual(prov['tool'], 'declaration_stability_audit')


if __name__ == '__main__':
    unittest.main()
