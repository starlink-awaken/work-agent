#!/usr/bin/env python3
"""物理绝对上限保护的单元测试。

全部用 mock 注入，不触碰真实 SSH / 节点 / osascript。
覆盖：未超限不动、复测回落取消、复测失败不关机、传感器异常读数不关机、
确认超限才关机、卸载顺序（bot → VM → 宿主机）、dry_run 不执行真实命令。
"""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock

ENGINE_DIR = Path(__file__).resolve().parents[1] / 'scripts' / 'ops_engine'
sys.path.insert(0, str(ENGINE_DIR))

import main as engine_mod  # noqa: E402


def make_engine(cfg):
    # 深拷贝：CFG 是模块级共享 dict，测试内改 enabled/dry_run 会泄漏到后续用例
    eng = engine_mod.LocalBrainOpsEngine.__new__(engine_mod.LocalBrainOpsEngine)
    eng.thermal_cfg = copy.deepcopy(cfg)
    eng.config = {'nodes': []}
    eng.thermal_collector = MagicMock()
    eng.db_engine = MagicMock()
    eng._notify_local = MagicMock()
    return eng


NODES = [
    {'ip': '192.168.77.21', 'hostname': 'bot-01', 'type': 'bot', 'is_online': True},
    {'ip': '192.168.77.11', 'hostname': 'vm-code-01', 'type': 'vm', 'is_online': True},
    {'ip': '192.168.77.10', 'hostname': 'pve', 'type': 'host', 'is_online': True},
]

CFG = {
    'enabled': True,
    'absolute': {
        'enabled': True,
        'shutdown_c': {'host': 98, 'vm': 93, 'bot': 93},
        'sensor_sanity_max_c': 125,
        'host_recheck_wait_sec': 20,
        'dry_run': False,
    },
}


class AbsoluteGuardContract(unittest.TestCase):

    def setUp(self):
        self.eng = make_engine(CFG)
        self.shutdowns = []
        self.eng._progressive_shutdown = lambda ip, ntype, limit, dry: \
            self.shutdowns.append((ip, ntype, dry))

    def run_guard(self, snapshot, recheck):
        # recheck 是复测应返回的温度 dict；空 dict 表示取不到读数
        self.eng.thermal_collector.collect_linux_temps.side_effect = lambda ip: recheck
        self.eng._thermal_absolute_guard(snapshot, NODES)

    def test_below_limit_no_action(self):
        self.run_guard({'192.168.77.21': {'cpu': 75.0}}, {'cpu': 75.0})
        self.assertEqual(self.shutdowns, [])
        self.eng._notify_local.assert_not_called()

    def test_spike_then_recheck_falls_back_cancels(self):
        """单次毛刺：快照超限但复测已回落 → 不关机、不告警。"""
        self.run_guard({'192.168.77.21': {'cpu': 96.0}}, {'cpu': 80.0})
        self.assertEqual(self.shutdowns, [])
        self.eng._notify_local.assert_not_called()

    def test_recheck_unreadable_does_not_shutdown(self):
        """复测取不到读数 → 只告警，不关机（宁漏勿杀）。"""
        self.run_guard({'192.168.77.21': {'cpu': 96.0}}, {})
        self.assertEqual(self.shutdowns, [])
        self.eng._notify_local.assert_called_once()
        self.eng.db_engine.create_alert.assert_called_once()
        self.assertEqual(self.eng.db_engine.create_alert.call_args[0][2],
                         'thermal_recheck_failed')

    def test_insane_reading_is_sensor_fault_not_shutdown(self):
        """200°C 超出物理区间 → 判传感器故障，绝不关机。"""
        self.run_guard({'192.168.77.21': {'cpu': 200.0}}, {'cpu': 200.0})
        self.assertEqual(self.shutdowns, [])
        self.assertEqual(self.eng.db_engine.create_alert.call_args[0][2],
                         'thermal_sensor_invalid')

    def test_confirmed_breach_shuts_down(self):
        self.run_guard({'192.168.77.21': {'cpu': 96.0}}, {'cpu': 96.0})
        self.assertEqual(self.shutdowns, [('192.168.77.21', 'bot', False)])
        self.assertEqual(self.eng.db_engine.create_alert.call_args[0][2],
                         'thermal_absolute_shutdown')

    def test_multiple_breaches_ordered_by_criticality(self):
        """同时超限时按 bot → vm → host 顺序逐步卸载。"""
        snap = {
            '192.168.77.10': {'cpu': 99.0},
            '192.168.77.11': {'cpu': 95.0},
            '192.168.77.21': {'cpu': 96.0},
        }
        # 999 超出 sanity_max(125) 会被判传感器故障，这里用恰好超限的值
        self.run_guard(snap, {'cpu': 110.0})
        self.assertEqual([s[1] for s in self.shutdowns], ['bot', 'vm', 'host'])

    def test_dry_run_flag_is_forwarded(self):
        self.eng.thermal_cfg['absolute']['dry_run'] = True
        self.run_guard({'192.168.77.21': {'cpu': 96.0}}, {'cpu': 96.0})
        self.assertEqual(self.shutdowns, [('192.168.77.21', 'bot', True)])

    def test_disabled_guard_never_acts(self):
        self.eng.thermal_cfg['absolute']['enabled'] = False
        self.run_guard({'192.168.77.21': {'cpu': 200.0}}, {'cpu': 200.0})
        self.assertEqual(self.shutdowns, [])
        self.eng._notify_local.assert_not_called()


class ProgressiveShutdownContract(unittest.TestCase):

    def setUp(self):
        self.eng = make_engine(CFG)
        self.calls = []
        self._orig_run = engine_mod._br.run_bounded
        self._orig_sleep = engine_mod.time.sleep
        engine_mod._br.run_bounded = lambda cmd, **kw: (
            self.calls.append(cmd)
            or {'status': 'OK', 'stdout': '', 'stderr': '',
                'returncode': 0, 'ran': True})

    def tearDown(self):
        engine_mod._br.run_bounded = self._orig_run
        engine_mod.time.sleep = self._orig_sleep

    def test_dry_run_never_invokes_ssh(self):
        self.eng._progressive_shutdown('192.168.77.21', 'bot', 93, True)
        self.assertEqual(self.calls, [])

    def test_bot_poweroff_command_shape(self):
        self.eng._progressive_shutdown('192.168.77.21', 'bot', 93, False)
        self.assertEqual(len(self.calls), 1)
        cmd = self.calls[0]
        self.assertEqual(cmd[0], 'ssh')
        self.assertEqual(cmd[-2], 'root@192.168.77.21')
        self.assertEqual(cmd[-1], 'systemctl poweroff -i')

    def test_host_shuts_vms_first_then_rechecks(self):
        """宿主机先退 VM；复测回落后不关宿主。"""
        self.eng.config = {'nodes': [
            {'ip': '192.168.77.11', 'type': 'vm', 'is_online': True},
        ]}
        slept = []
        self._orig_sleep_local = engine_mod.time.sleep
        engine_mod.time.sleep = lambda s: slept.append(s)
        self.eng.thermal_collector.collect_linux_temps.return_value = {'cpu': 70.0}
        self.eng._progressive_shutdown('192.168.77.10', 'host', 98, False)
        self.assertEqual(len(self.calls), 1)          # 只关了 VM
        self.assertIn('root@192.168.77.11', self.calls[0])
        self.assertEqual(slept, [20])
        messages = [c[0][0] for c in self.eng._notify_local.call_args_list]
        self.assertTrue(any('暂不关闭宿主机' in m for m in messages))
        engine_mod.time.sleep = self._orig_sleep_local

    def test_host_still_hot_after_vm_shutdown_powers_off_host(self):
        self.eng.config = {'nodes': [
            {'ip': '192.168.77.11', 'type': 'vm', 'is_online': True},
        ]}
        engine_mod.time.sleep = lambda s: None
        self.eng.thermal_collector.collect_linux_temps.return_value = {'cpu': 99.0}
        self.eng._progressive_shutdown('192.168.77.10', 'host', 98, False)
        self.assertEqual(len(self.calls), 2)
        self.assertIn('root@192.168.77.10', self.calls[1])
        self.assertEqual(self.calls[1][-1], 'shutdown now')


if __name__ == '__main__':
    unittest.main()
