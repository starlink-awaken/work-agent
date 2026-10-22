#!/usr/bin/env python3
"""节点在线态翻转告警的单元测试。

背景：bot-05 曾掉线近 9 小时而 alerts_log 一条未写（掉线静默 = 保护失效）。
本测试锁定「掉线=critical、恢复=warning、无翻转不告警」三个行为。
全部 mock，不触碰真实节点。
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock

ENGINE_DIR = Path(__file__).resolve().parents[1] / 'scripts' / 'ops_engine'
sys.path.insert(0, str(ENGINE_DIR))

import main as engine_mod  # noqa: E402


def make_engine():
    eng = engine_mod.LocalBrainOpsEngine.__new__(engine_mod.LocalBrainOpsEngine)
    eng.db_engine = MagicMock()
    eng._notify_local = MagicMock()
    return eng


class NodeTransitionAlertContract(unittest.TestCase):

    def setUp(self):
        self.eng = make_engine()

    def test_offline_is_critical(self):
        self.eng._node_transition_alert({'hostname': 'bot-05'}, '192.168.77.25', True, False)
        args = self.eng.db_engine.create_alert.call_args[0]
        self.assertEqual(args[0], '192.168.77.25')
        self.assertEqual(args[1], 'critical')
        self.assertEqual(args[2], 'node_offline')
        self.eng._notify_local.assert_called_once()

    def test_recovery_is_warning(self):
        self.eng._node_transition_alert({'hostname': 'bot-05'}, '192.168.77.25', False, True)
        args = self.eng.db_engine.create_alert.call_args[0]
        self.assertEqual(args[1], 'warning')
        self.assertEqual(args[2], 'node_recovered')
        self.eng._notify_local.assert_called_once()

    def test_hostname_falls_back_to_ip(self):
        self.eng._node_transition_alert({}, '192.168.77.25', True, False)
        msg = self.eng.db_engine.create_alert.call_args[0][3]
        self.assertIn('192.168.77.25', msg)


class CycleDetectsFlipContract(unittest.TestCase):
    """真跑 run_full_cycle，验证翻转告警接线（不是复述判断条件）。"""

    def _engine(self, prev_states, check_results):
        eng = make_engine()
        eng.config = {
            'nodes': [{'ip': '192.168.77.25', 'hostname': 'bot-05', 'type': 'bot'}],
            'bots_fleet': [],
            'monitoring_thresholds': {},
        }
        eng.db_engine.get_online_states.return_value = prev_states
        eng.health_checker = MagicMock()
        eng.health_checker.check_node.side_effect = lambda ip: check_results[ip]
        eng.resource_monitor = MagicMock()
        eng.resource_monitor.collect_all_metrics.return_value = {}
        eng.thermal_cfg = {'enabled': False}
        eng.generate_dashboard_summary = MagicMock(return_value={})
        return eng

    def test_flip_triggers_alert(self):
        eng = self._engine(prev_states={'192.168.77.25': True},
                           check_results={'192.168.77.25': {'ping_ok': False, 'ssh_port_open': False}})
        eng.run_full_cycle()
        eng.db_engine.create_alert.assert_called_once()
        self.assertEqual(eng.db_engine.create_alert.call_args[0][2], 'node_offline')

    def test_recovery_triggers_alert(self):
        eng = self._engine(prev_states={'192.168.77.25': False},
                           check_results={'192.168.77.25': {'ping_ok': True, 'ssh_port_open': True}})
        eng.run_full_cycle()
        eng.db_engine.create_alert.assert_called_once()
        self.assertEqual(eng.db_engine.create_alert.call_args[0][2], 'node_recovered')

    def test_no_flip_no_alert(self):
        eng = self._engine(prev_states={'192.168.77.25': True},
                           check_results={'192.168.77.25': {'ping_ok': True, 'ssh_port_open': True}})
        eng.run_full_cycle()
        eng.db_engine.create_alert.assert_not_called()

    def test_unknown_node_no_alert(self):
        """DB 无该节点历史状态时不告警（首周期不误报）。"""
        eng = self._engine(prev_states={},
                           check_results={'192.168.77.25': {'ping_ok': False, 'ssh_port_open': False}})
        eng.run_full_cycle()
        eng.db_engine.create_alert.assert_not_called()


if __name__ == '__main__':
    unittest.main()
