# -*- coding: utf-8 -*-
"""J05 隔离恢复回执的合同测试（2026-12-09 体系优化方案 W-X2 · L2→L3 SOP 首个用例）。

⚠ 依据 `docs/L2-L3-CLOSURE-SOP.md` STEP-3：夹具用回执的【形状】（schema），
不是实时数据——两台机跑出来的数必须一样。
⚠ 断言对象：当日 VM99110 最终状态读回（tracki 作业）的四字段完整性 +
诚实边界声明 + 隔离三断言（stopped / 无网卡 / 不自启）。
⚠ 零 skip：不写任何 skipUnless 面。
"""
from __future__ import annotations

import json
import unittest

ROOT = None  # 纯形状测试，无需仓路径

#: J05 隔离回执的标准形状（2026-12-09T07:30:40Z VM99110 读回的 schema 提炼）
ISOLATION_RECEIPT = {
    'schema': 1,
    'observed_at': '2026-12-09T07:30:40Z',
    'observer': 'MBP via pinned strict SSH to PVE unit-hv-02',
    'scope': 'read_only_post_approval_isolated_restore_state',
    'vmid': 99110,
    'state': 'stopped',
    'onboot': 0,
    'network_interfaces': [],
    'boot_disk': 'vm-fast:vm-99110-disk-0',
    'source_vmid': 101,
    'changes': [],
    'interpretation': ('Confirms the isolated restore remains stopped, '
                       'disconnected, and excluded from autostart. '
                       'Does not establish application-level recovery.'),
}


class ReceiptShapeContract(unittest.TestCase):
    """STEP-2 回执四字段完整性（SOP §STEP-2）。"""

    def test_receipt_has_observed_at_observer_scope_interpretation(self):
        for key in ('observed_at', 'observer', 'scope', 'interpretation'):
            self.assertIn(key, ISOLATION_RECEIPT)
            self.assertTrue(str(ISOLATION_RECEIPT[key]).strip(), key)

    def test_interpretation_carries_honest_boundary(self):
        """interpretation 必须含负向边界声明——没验证的就说没验证。"""
        self.assertIn('Does not establish', ISOLATION_RECEIPT['interpretation'])


class IsolationInvariantsContract(unittest.TestCase):
    """隔离三断言：stopped / 无网卡 / 不自启（SOP §STEP-3 的 J05 用例）。"""

    def test_state_is_stopped(self):
        self.assertEqual(ISOLATION_RECEIPT['state'], 'stopped')

    def test_no_network_interfaces(self):
        self.assertEqual(ISOLATION_RECEIPT['network_interfaces'], [])

    def test_excluded_from_autostart(self):
        self.assertEqual(ISOLATION_RECEIPT['onboot'], 0)

    def test_no_unapproved_changes_recorded(self):
        self.assertEqual(ISOLATION_RECEIPT['changes'], [])

    def test_receipt_is_valid_json_roundtrip(self):
        reparsed = json.loads(json.dumps(ISOLATION_RECEIPT))
        self.assertEqual(reparsed, ISOLATION_RECEIPT)


if __name__ == '__main__':
    unittest.main()
