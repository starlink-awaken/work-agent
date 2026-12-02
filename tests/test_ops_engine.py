"""Ops Engine 离线合同测试。

只验证本地代码与合成夹具契约：**不连接任何节点、不触达任何主机、不发送任何通知**。
覆盖 2026-10-21 v0.2 修复的十四项缺陷，防止回归。
"""
import ast
import contextlib
import io
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / 'scripts'))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源
ENGINE = ROOT / 'scripts' / 'ops_engine'
PROBE = ENGINE / 'scripts' / 'node_health.sh'
PLIST_TEMPLATE = ROOT / 'ops' / 'ops-engine' / 'com.localbrain.ops-engine.plist'

sys.path.insert(0, str(ENGINE))

import db.models as models                      # noqa: E402
import collectors.resource_monitor as resource_monitor   # noqa: E402
import collectors.health_check as health_check           # noqa: E402
import alerts.bark_push as bark_push                     # noqa: E402
import main as engine_main                              # noqa: E402


# 允许引擎引入的顶层模块：仅标准库（v0.2 起零第三方依赖）
STDLIB_ALLOW = {
    'argparse', 'collections', 'datetime', 'json', 'os', 'pathlib',
    'selectors',  # ⚠ 标准库（selectors —— _bounded_read 的就绪轮询）
    'shutil', 'signal',  # ⚠ 标准库（signal —— _bounded_read 的超时中断）
    'sqlite3', 'stat', 'subprocess', 'sys', 'time', 'typing', 'urllib',
    # ⚠⚠⚥ `__future__` 是【编译器指令】的导入（⚠ `from __future__ import annotations`）
    #   ⚠ **它属于标准库** ⇒ ⇒ **不算第三方依赖**
    '__future__',
}

# 引擎自身的包，不算第三方依赖
ENGINE_PACKAGES = {'db', 'collectors', 'alerts', 'config'}

# ⚠⚠⚥⚠▣ §5.115：**共享实现**（⚠ `scripts/_bounded_read.py`）
#   ⚠ **它不是第三方依赖** —— ⚠ 它是【同仓同部署】的纯标准库模块
#   ⚠ **（⚠ 引擎的 plist 指向 `<repo>/scripts/ops_engine/main.py` ⇒ 仓就在那儿）**
#   ⚠ ⇒ ⇒ **「零第三方依赖」这条承诺仍然成立**（⚠ 那条承诺的本意是：
#   ⚠ **系统 Python 没有 requests ＋ Homebrew python3 受 TCC 限制**）
#   ⚠ ⇒ ⇒ **⚠ 而这一条不是「有界的读」就是 POSIX 陷阱**
#   ⚠ **（⚠ ssh / ping / nc 都可能挂住 ⇒ ⇒ 父进程跟着一起挂）**
#   ⚠ ⇒ ⇒ **⚠ 但白名单条目必须【自带证明】** ⇒ ⇒ **见
#   ⚠ `test_bounded_read_is_itself_stdlib_only`**
REPO_MODULES = {'_bounded_read'}


def engine_modules():
    for path in sorted(ENGINE.rglob('*.py')):
        if '__pycache__' in path.parts:
            continue
        yield path


def top_level_imports(path):
    tree = ast.parse(path.read_text(encoding='utf-8'), feature_version=(3, 9))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split('.')[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                names.add(node.module.split('.')[0])
    return names


class ProbeContract(unittest.TestCase):
    """scripts/node_health.sh 的输出契约与工具定位。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bindir = Path(self.tmp.name) / 'bin'
        self.bindir.mkdir()
        self.env = {'PATH': f'{self.bindir}:/usr/bin:/bin', 'HOME': self.tmp.name}

    def _fake_tool(self, name, body):
        path = self.bindir / name
        path.write_text(f'#!/bin/bash\n{body}\n', encoding='utf-8')
        path.chmod(0o755)
        return path

    def _run_probe(self, ssh_output, ping_rc=0, nc_rc=0):
        self._fake_tool('ping', f'exit {ping_rc}')
        self._fake_tool('nc', f'exit {nc_rc}')
        self._fake_tool('ssh', "cat <<'PAYLOAD'\n" + ssh_output + "\nPAYLOAD")
        return _br.run_compat(
            ['bash', str(PROBE), '192.0.2.1', '/nonexistent/key'],
            capture_output=True, text=True, timeout=30, env=self.env,
        )

    def test_probe_script_exists_in_repo(self):
        """E2：探针脚本必须在仓内，不能再被 commit 误删。"""
        self.assertTrue(PROBE.is_file(), 'node_health.sh 必须存在于 scripts/ops_engine/scripts/')

    def test_probe_emits_single_json_line(self):
        """stdout 只出一行 JSON —— 混排文本会让采集器 json.loads 失败。"""
        out = ('exec-host-01\n6.12.113+deb13-amd64\n0.11 0.03 0.01 1/131 1784\n'
               '386 15912\n61467104 65842432')
        result = self._run_probe(out)
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = [ln for ln in result.stdout.splitlines() if ln.strip()]
        self.assertEqual(len(lines), 1, f'stdout 必须只有一行，实际 {len(lines)} 行')
        payload = json.loads(lines[0])
        self.assertEqual(payload['hostname'], 'exec-host-01')
        self.assertEqual(payload['kernel'], '6.12.113+deb13-amd64')
        self.assertAlmostEqual(payload['cpu_load_avg_1min'], 0.11, places=3)
        self.assertAlmostEqual(payload['mem_usage_pct'], round(386 / 15912 * 100, 2), places=1)
        self.assertAlmostEqual(payload['disk_free_gb'], round(61467104 / 1024 / 1024, 2), places=1)
        self.assertAlmostEqual(payload['disk_total_gb'], round(65842432 / 1024 / 1024, 2), places=1)
        self.assertEqual(payload['status'], 'healthy')

    def test_probe_offline_is_single_json_line_not_error(self):
        """节点不可达不是脚本错误，状态体现在 JSON 里，退出码为 0。"""
        result = self._run_probe('', ping_rc=1, nc_rc=1)
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = [ln for ln in result.stdout.splitlines() if ln.strip()]
        self.assertEqual(len(lines), 1)
        payload = json.loads(lines[0])
        self.assertFalse(payload['ping_ok'])
        self.assertFalse(payload['ssh_port_open'])
        self.assertEqual(payload['status'], 'offline')

    def test_probe_resolves_tools_by_absolute_path(self):
        """E-extra：ping/nc 在 /sbin 与 /usr/bin，launchd 的 PATH 不含时必须仍能定位。"""
        source = PROBE.read_text(encoding='utf-8')
        self.assertIn('PING_BIN', source)
        self.assertIn('/sbin/ping', source)
        self.assertIn('/usr/bin/nc', source)
        self.assertIn('/usr/bin/ssh', source)

    def test_probe_uses_proc_not_localized_free(self):
        """bot 的 free 输出被本地化成中文，按英文标签匹配必然失败。"""
        source = PROBE.read_text(encoding='utf-8')
        self.assertIn('/proc/loadavg', source)
        self.assertIn('/proc/meminfo', source)
        self.assertNotIn('free | awk', source)


class HealthCheckContract(unittest.TestCase):

    def test_probe_path_is_absolute(self):
        """E1：探针按 __file__ 绝对定位，不依赖 CWD。"""
        checker = health_check.HealthChecker()
        self.assertTrue(os.path.isabs(checker.probe_script))
        self.assertTrue(checker.probe_script.endswith('node_health.sh'))
        self.assertTrue(os.path.isfile(checker.probe_script))

    def test_check_node_invokes_via_bash(self):
        """不依赖脚本可执行位，且不做 shell 字符串插值。"""
        with patch.object(health_check._br, 'run_bounded') as run:
            run.return_value = {
                'status': 'OK', 'returncode': 0, 'ran': True,
                'stdout': json.dumps({'ip': '192.0.2.1', 'ping_ok': True, 'ssh_port_open': True}) + '\n',
                'stderr': ''}
            result = health_check.HealthChecker().check_node('192.0.2.1')
        argv = run.call_args[0][0]
        self.assertEqual(argv[0], 'bash')
        self.assertTrue(os.path.isabs(argv[1]))
        self.assertEqual(argv[2], '192.0.2.1')
        self.assertTrue(result['ping_ok'])

    def test_check_node_reports_bad_json_instead_of_raising(self):
        with patch.object(health_check._br, 'run_bounded') as run:
            run.return_value = {
                'status': 'OK', 'returncode': 0, 'ran': True,
                'stdout': 'not json\n', 'stderr': ''}
            result = health_check.HealthChecker().check_node('192.0.2.1')
        self.assertEqual(result['status'], 'error')
        self.assertIn('bad probe output', result['error'])


class ResourceMonitorContract(unittest.TestCase):

    def _metrics(self, stdout):
        monitor = resource_monitor.ResourceMonitor()
        with patch.object(monitor, '_ssh', return_value=stdout):
            return monitor.collect_metrics('192.0.2.1')

    def test_parses_proc_loadavg_meminfo_and_df_pk(self):
        stdout = ('0.11 0.03 0.01 1/131 1784\n386 15912\n61467104 65842432\n')
        metrics = self._metrics(stdout)
        self.assertAlmostEqual(metrics['cpu_load'], 0.11, places=3)
        self.assertAlmostEqual(metrics['mem_usage_pct'], round(386 / 15912 * 100, 2), places=1)
        self.assertAlmostEqual(metrics['disk_free_gb'], round(61467104 / 1024 / 1024, 2), places=1)
        self.assertAlmostEqual(metrics['disk_total_gb'], round(65842432 / 1024 / 1024, 2), places=1)

    def test_unknown_is_none_not_minus_one(self):
        """E5：取不到数据用 None 表示未知，不用 -1 冒充真实读数。"""
        metrics = self._metrics(None)
        for key in ('cpu_load', 'mem_usage_pct', 'disk_free_gb', 'disk_total_gb'):
            self.assertIsNone(metrics[key], key)

    def test_remote_command_avoids_locale_dependent_tools(self):
        cmd = resource_monitor.REMOTE_METRICS_CMD
        self.assertIn('/proc/loadavg', cmd)
        self.assertIn('/proc/meminfo', cmd)
        self.assertIn('df -Pk', cmd)
        self.assertNotIn('free ', cmd)
        self.assertNotIn('uptime', cmd)

    def test_ssh_failure_is_logged_not_silent(self):
        """静默失败让故障不可查，必须带原因上报。"""
        monitor = resource_monitor.ResourceMonitor()
        buffer = io.StringIO()
        with patch.object(monitor, 'ssh_bin', '/nonexistent/ssh'), \
                contextlib.redirect_stdout(buffer):
            self.assertIsNone(monitor._ssh('192.0.2.1', 'true'))
        self.assertIn('SSH error', buffer.getvalue())


class DatabaseContract(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self._quiet = contextlib.redirect_stdout(io.StringIO())
        self._quiet.__enter__()
        self.addCleanup(self._quiet.__exit__, None, None, None)
        self.db = models.OpsDatabase(str(Path(self.tmp.name) / 'ops.db'))
        self.db.init_db()

    def _node(self, ip='192.0.2.1', **kw):
        node = {'ip': ip, 'hostname': 'n1', 'type': 'bot', 'role': 'idle', 'cpu_cores': 4}
        node.update(kw)
        return node

    def test_schema_has_separate_online_column(self):
        """E7：is_active（纳管）与 is_online（在线）必须分开。"""
        conn = self.db.get_connection()
        try:
            columns = {row['name'] for row in conn.execute('PRAGMA table_info(nodes)')}
        finally:
            conn.close()
        self.assertIn('is_active', columns)
        self.assertIn('is_online', columns)

    def test_upsert_does_not_clobber_online_state(self):
        """ON CONFLICT 而非 INSERT OR REPLACE：后者会删行重插并清空在线态。"""
        self.db.upsert_node(self._node())
        self.db.update_node_status('192.0.2.1', True)
        self.db.upsert_node(self._node(hostname='n2'))
        conn = self.db.get_connection()
        try:
            row = conn.execute("SELECT is_online, is_active FROM nodes WHERE ip='192.0.2.1'").fetchone()
        finally:
            conn.close()
        self.assertEqual(row['is_online'], 1)
        self.assertEqual(row['is_active'], 1)

    def test_update_status_does_not_touch_is_active(self):
        self.db.upsert_node(self._node())
        self.db.update_node_status('192.0.2.1', False)
        conn = self.db.get_connection()
        try:
            row = conn.execute("SELECT is_online, is_active FROM nodes WHERE ip='192.0.2.1'").fetchone()
        finally:
            conn.close()
        self.assertEqual(row['is_online'], 0)
        self.assertEqual(row['is_active'], 1, '离线不得把资产从纳管集合里摘掉')

    def test_count_online_counts_only_online(self):
        self.db.upsert_node(self._node(ip='192.0.2.1'))
        self.db.upsert_node(self._node(ip='192.0.2.2'))
        self.db.update_node_status('192.0.2.1', True)
        self.db.update_node_status('192.0.2.2', False)
        self.assertEqual(self.db.count_online_nodes(), 1)

    def test_get_all_nodes_filters_active_not_inactive(self):
        """反转 bug：旧实现按 is_active=0 取「活跃」节点。

        schema 会预置 3 个种子节点，故此处按库内 is_active=1 的实际行数比对，
        而不是写死数量。
        """
        self.db.upsert_node(self._node(ip='192.0.2.1'))
        self.db.update_node_status('192.0.2.1', False)
        conn = self.db.get_connection()
        try:
            expected = conn.execute('SELECT COUNT(*) AS n FROM nodes WHERE is_active=1').fetchone()['n']
        finally:
            conn.close()
        self.assertEqual(len(self.db.get_all_nodes(include_inactive=False)), expected)
        self.assertEqual(len(self.db.get_all_nodes(include_inactive=True)), expected)

    def test_legacy_migration_moves_online_state_once(self):
        """旧库无 is_online 列：迁移一次，is_active 的旧值搬到 is_online。"""
        legacy = Path(self.tmp.name) / 'legacy.db'
        conn = sqlite3_connect(legacy)
        try:
            conn.execute(
                "CREATE TABLE nodes (id INTEGER PRIMARY KEY AUTOINCREMENT, ip TEXT UNIQUE NOT NULL, "
                "hostname TEXT, type TEXT, name TEXT, role TEXT, os_version TEXT, kernel TEXT, "
                "cpu_cores INTEGER, memory_gb REAL, disk_total_gb REAL, machine_id TEXT, "
                "first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP, last_heartbeat TIMESTAMP, "
                "is_active BOOLEAN DEFAULT 1)")
            conn.execute("INSERT INTO nodes (ip, is_active) VALUES ('192.0.2.9', 1)")
            conn.commit()
        finally:
            conn.close()
        db = models.OpsDatabase(str(legacy))
        db.init_db()
        db.update_node_status('192.0.2.9', True)
        db.init_db()  # 第二次：迁移必须幂等，不得把在线态覆写掉
        conn = db.get_connection()
        try:
            row = conn.execute("SELECT is_online, is_active FROM nodes WHERE ip='192.0.2.9'").fetchone()
        finally:
            conn.close()
        self.assertEqual(row['is_online'], 1, '重复 init_db 不得覆写在线态')
        self.assertEqual(row['is_active'], 1)

    def test_alert_cooldown_prevents_duplicate(self):
        first = self.db.create_alert('192.0.2.1', 'critical', 'disk_critical', 'x', 600)
        second = self.db.create_alert('192.0.2.1', 'critical', 'disk_critical', 'x', 600)
        self.assertGreater(first, 0)
        self.assertEqual(second, 0)

    def test_alert_cooldown_is_configurable(self):
        """冷却窗口内的同类告警必须被挡下；窗口为 0 表示不防抖。"""
        self.assertGreater(self.db.create_alert('192.0.2.1', 'warning', 't', 'x', 600), 0)
        self.assertEqual(self.db.create_alert('192.0.2.1', 'warning', 't', 'x', 600), 0,
                         '冷却窗口内的同类告警必须被挡下')
        self.assertGreater(self.db.create_alert('192.0.2.1', 'warning', 't', 'x', 0), 0,
                           '冷却窗口为 0 表示不防抖')


def sqlite3_connect(path):
    import sqlite3
    return sqlite3.connect(str(path))


class EngineContract(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = Path(self.tmp.name) / 'ops'
        self._quiet = contextlib.redirect_stdout(io.StringIO())
        self._quiet.__enter__()
        self.addCleanup(self._quiet.__exit__, None, None, None)

    def _engine(self):
        return engine_main.LocalBrainOpsEngine(state_dir=str(self.state))

    def test_state_dir_isolated_from_code_root(self):
        """E13/E14：DB 与快照只写状态根，代码根不被写入。"""
        before = sorted(p.name for p in ENGINE.iterdir())
        engine = self._engine()
        engine.generate_dashboard_summary([], {})
        self.assertTrue((self.state / 'latest_dashboard.json').is_file())
        self.assertTrue((self.state / 'ops.db').is_file())
        after = sorted(p.name for p in ENGINE.iterdir())
        self.assertEqual(before, after, '引擎不得向代码根写入运行产物')

    def test_snapshot_counts_online_from_is_online(self):
        """E7：nodes_online 取 is_online，不是注册数。"""
        engine = self._engine()
        engine.db_engine.upsert_node({'ip': '192.0.2.1', 'type': 'bot', 'role': 'idle'})
        engine.db_engine.upsert_node({'ip': '192.0.2.2', 'type': 'bot', 'role': 'idle'})
        engine.db_engine.update_node_status('192.0.2.1', True)
        engine.db_engine.update_node_status('192.0.2.2', False)
        summary = engine.generate_dashboard_summary(
            [{'ip': '192.0.2.1', 'role': 'idle', 'is_online': True},
             {'ip': '192.0.2.2', 'role': 'idle', 'is_online': False}], {})
        self.assertEqual(summary['nodes_online'], 1)
        self.assertEqual(summary['total_nodes_checked'], 2)

    def test_disk_threshold_uses_used_percentage(self):
        """E5/E9：磁盘阈值按 (total-free)/total，基数来自采集。"""
        engine = self._engine()
        node = {'ip': '192.0.2.1', 'role': 'idle', 'is_online': True, 'cpu_cores': 4}
        engine.generate_dashboard_summary([node], {
            '192.0.2.1': {'cpu_load': 0.1, 'mem_usage_pct': 10.0,
                          'disk_free_gb': 10.0, 'disk_total_gb': 100.0}})
        alerts = engine.db_engine.get_recent_unack_alerts(limit=10)
        self.assertTrue(any(a['alert_type'] == 'disk_critical' for a in alerts),
                        '90% 使用率必须触发 disk_critical')

    def test_disk_below_threshold_raises_nothing(self):
        engine = self._engine()
        node = {'ip': '192.0.2.1', 'role': 'idle', 'is_online': True, 'cpu_cores': 4}
        engine.generate_dashboard_summary([node], {
            '192.0.2.1': {'cpu_load': 0.1, 'mem_usage_pct': 10.0,
                          'disk_free_gb': 90.0, 'disk_total_gb': 100.0}})
        self.assertEqual(engine.db_engine.get_recent_unack_alerts(limit=10), [])

    def test_cpu_threshold_is_per_core_ratio(self):
        """E8：load average 按核数归一后再比阈值。"""
        engine = self._engine()
        node = {'ip': '192.0.2.1', 'role': 'idle', 'is_online': True, 'cpu_cores': 4}
        engine.generate_dashboard_summary([node], {
            '192.0.2.1': {'cpu_load': 3.6, 'mem_usage_pct': 10.0,
                          'disk_free_gb': 90.0, 'disk_total_gb': 100.0}})
        self.assertEqual(engine.db_engine.get_recent_unack_alerts(limit=10), [],
                         '每核 0.9 不应触发 >0.9 的阈值')
        engine.generate_dashboard_summary([node], {
            '192.0.2.1': {'cpu_load': 4.0, 'mem_usage_pct': 10.0,
                          'disk_free_gb': 90.0, 'disk_total_gb': 100.0}})
        alerts = engine.db_engine.get_recent_unack_alerts(limit=10)
        self.assertTrue(any(a['alert_type'] == 'high_cpu' for a in alerts))

    def test_once_mode_runs_exactly_one_cycle(self):
        """E11：--once 单次巡检，不能拉起常驻循环。"""
        calls = {'cycle': 0}

        class FakeEngine:
            def __init__(self, *args, **kwargs):
                self.config = {'engine': {'update_interval_sec': 1}}

            def run_full_cycle(self):
                calls['cycle'] += 1
                return {}

        with patch.object(engine_main, 'LocalBrainOpsEngine', FakeEngine), \
                patch.object(sys, 'argv', ['main.py', '--once']):
            self.assertEqual(engine_main.main(), 0)
        self.assertEqual(calls['cycle'], 1)

    def test_engine_uses_only_stdlib(self):
        """v0.2 起零第三方依赖：系统 Python 无 requests，且 Homebrew python3 受 TCC 限制。"""
        for path in engine_modules():
            names = top_level_imports(path) - ENGINE_PACKAGES - REPO_MODULES
            unexpected = names - STDLIB_ALLOW
            self.assertFalse(unexpected, f'{path.name} 引入了非标准库: {unexpected}')

    def test_bounded_read_is_itself_stdlib_only(self):
        """⚠⚠⚥ **白名单条目必须【自带证明】** —— ⚠ 否则 `REPO_MODULES` 就是个洞。

        ⚠ **`_bounded_read` 进了白名单** ⇒ ⇒ ⚠ **它自己必须只用标准库**
        ⇒ ⇒ ⚠ **（⚠ 它要是引了第三方包 ⇒ ⇒ 「零第三方依赖」就破了）**
        """
        target = ENGINE.parent / '_bounded_read.py'
        self.assertTrue(target.is_file(), '⚠ 共享实现不见了')
        names = top_level_imports(target)
        unexpected = names - STDLIB_ALLOW
        self.assertFalse(unexpected, f'_bounded_read 引入了非标准库: {unexpected}')

    def test_bark_reads_existing_secret_file(self):
        """Bark 通道读既有 .secrets/push-url，不另设配置项。"""
        with tempfile.TemporaryDirectory() as d:
            secret = Path(d) / 'push-url'
            secret.write_text('https://example.invalid/key\n', encoding='utf-8')
            with patch.object(bark_push.BarkNotifier, '_read_secret_file',
                              staticmethod(lambda: secret.read_text().strip())):
                notifier = bark_push.BarkNotifier()
            self.assertEqual(notifier.base_url, 'https://example.invalid/key')

    def test_bark_without_url_does_not_raise(self):
        with patch.object(bark_push.BarkNotifier, '_read_secret_file', staticmethod(lambda: '')):
            notifier = bark_push.BarkNotifier()
        self.assertEqual(notifier.base_url, '')
        self.assertFalse(notifier.send_alert('t', 'c'))


class ConfigContract(unittest.TestCase):

    def setUp(self):
        self.config = json.loads((ENGINE / 'config' / 'ops_config.json').read_text(encoding='utf-8'))

    def test_state_dir_is_declared(self):
        self.assertIn('state', self.config)
        self.assertTrue(self.config['state']['dir'])

    def test_single_source_for_database_path(self):
        """DB 路径由状态根推导，配置里不再留第二处路径。"""
        self.assertNotIn('database', self.config)

    def test_thresholds_present(self):
        thresholds = self.config['monitoring_thresholds']
        for key in ('cpu_load_critical', 'disk_usage_critical_pct', 'disk_usage_warning_pct'):
            self.assertIn(key, thresholds)

    def test_all_nodes_have_core_count(self):
        """每核负载比需要 cpu_cores，否则 CPU 阈值无法判定。"""
        for node in self.config.get('nodes', []) + self.config.get('bots_fleet', []):
            self.assertTrue(node.get('cpu_cores'), f"{node.get('ip')} 缺 cpu_cores")


class ServiceDefinitionContract(unittest.TestCase):
    """plist 模板必须进仓，且带上两个不可省的实现约束。"""

    def test_plist_template_exists_in_repo(self):
        self.assertTrue(PLIST_TEMPLATE.is_file(),
                        '服务定义必须在仓内，换机才不会丢 TCC/PATH 约束')

    def test_plist_uses_system_interpreter(self):
        """实际生效的解释器必须是系统 Python（注释里提到 Homebrew 路径不算）。"""
        data = plistlib.loads(PLIST_TEMPLATE.read_text(encoding='utf-8')
                               .replace('__REPO_ROOT__', str(ROOT)).encode('utf-8'))
        self.assertEqual(data['ProgramArguments'][0], '/usr/bin/python3')
        self.assertNotIn('/opt/homebrew/bin/python3', data['ProgramArguments'])

    def test_plist_path_contains_sbin(self):
        data = PLIST_TEMPLATE.read_text(encoding='utf-8')
        self.assertIn('/sbin', data)
        self.assertIn('/usr/sbin', data)

    def test_plist_is_valid_after_render(self):
        rendered = PLIST_TEMPLATE.read_text(encoding='utf-8').replace(
            '__REPO_ROOT__', str(ROOT))
        data = plistlib.loads(rendered.encode('utf-8'))
        self.assertEqual(data['Label'], 'com.localbrain.ops-engine')
        self.assertEqual(data['ProgramArguments'][0], '/usr/bin/python3')
        self.assertTrue(data['ProgramArguments'][1].endswith('scripts/ops_engine/main.py'))
        self.assertEqual(data['EnvironmentVariables']['PYTHONUNBUFFERED'], '1')

    def test_install_script_renders_repo_root(self):
        script = (ENGINE / 'install-service.sh').read_text(encoding='utf-8')
        self.assertIn('__REPO_ROOT__', script)
        self.assertIn('com.localbrain.ops-engine.plist', script)

    def test_installed_plist_matches_template_constraints(self):
        """若本机已装 plist，其解释器与 PATH 必须与模板一致（防漂移）。"""
        installed = Path.home() / 'Library' / 'LaunchAgents' / 'com.localbrain.ops-engine.plist'
        if not installed.is_file():
            self.skipTest('本机未安装该 plist')
        data = plistlib.loads(installed.read_bytes())
        self.assertEqual(data['ProgramArguments'][0], '/usr/bin/python3')
        self.assertIn('/sbin', data['EnvironmentVariables']['PATH'])


class FleetRegistrationContract(unittest.TestCase):
    """舰队登记必须与**实物**对得上，物理保护闸必须覆盖每一种机器（§5.39）。

    ⚠ **2026-10-23 经 MBP 只读实测**：bot-05 是 **PBS 备份宿主**
    （跑 `proxmox-backup-api` / `proxmox-backup-proxy`，监听 `:8007`），
    `/opt/lb-worker/` **不存在** ⇒ 它**不是 worker**。
    ⚠ 而它此前登记成 `type: bot` ⇒ 物理绝对上限保护闸会把它当成
    **可牺牲的执行池第一个断电** —— 备份服务器比执行池先死。
    ⇒ 这组测试守的是「**登记的类型 ⇒ 必须有对应的保护参数**」：
    少配一个阈值，该类型在保护闸里就是**不设防**的。
    """

    def setUp(self):
        self.config = json.loads(
            (ENGINE / 'config' / 'ops_config.json').read_text(encoding='utf-8'))

    def _all(self):
        return self.config.get('nodes', []) + self.config.get('bots_fleet', [])

    def test_bots_fleet_contains_only_bot_type(self):
        for b in self.config.get('bots_fleet', []):
            self.assertEqual(b.get('type'), 'bot',
                             '%s 在 worker 舰队里却不是 bot 类型' % b.get('ip'))

    def test_no_machine_is_in_both_nodes_and_fleet(self):
        """一台机器不得既是执行池成员、又是被单独登记的节点。"""
        node_ips = {n['ip'] for n in self.config.get('nodes', [])}
        fleet_ips = {b['ip'] for b in self.config.get('bots_fleet', [])}
        self.assertEqual(node_ips & fleet_ips, set())

    def test_no_duplicate_ip_within_one_list(self):
        """⚠ 同一张表里登记两次 ⇒ **舰队台数与探针次数都会多算**。"""
        for label in ('nodes', 'bots_fleet'):
            ips = [n.get('ip') for n in self.config.get(label) or []]
            self.assertEqual(len(ips), len(set(ips)),
                             '%s 里有重复 IP' % label)

    def test_every_declared_type_has_thermal_thresholds(self):
        """⚠ 缺阈值 ⇒ 该类型**不设防**（`thresholds.get(type, {})` 为空 ⇒ 不告警）。"""
        thresholds = self.config['thermal']['thresholds']
        for node in self._all():
            self.assertIn(node.get('type'), thresholds,
                          '%s（type=%s）缺温度阈值'
                          % (node.get('ip'), node.get('type')))

    def test_every_declared_type_has_absolute_shutdown_limit(self):
        """⚠ 缺 `shutdown_c` ⇒ 绝对保护闸里被**直接跳过**（该机器永不关机）。"""
        limits = self.config['thermal']['absolute']['shutdown_c']
        for node in self._all():
            self.assertIn(node.get('type'), limits,
                          '%s（type=%s）缺绝对关机阈值 ⇒ 过温保护对它不设防'
                          % (node.get('ip'), node.get('type')))

    def test_criticality_rank_covers_every_declared_type(self):
        """⚠ 排序表必须覆盖全部类型 ⇒ 否则「谁先断电」不可预期。"""
        rank = engine_main.LocalBrainOpsEngine.CRITICALITY_RANK
        for node in self._all():
            self.assertIn(node.get('type'), rank,
                          'CRITICALITY_RANK 缺 %s' % node.get('type'))

    def test_infra_is_shut_down_after_host(self):
        """⚠ 备份存储守着**唯一一份备份**（无异地副本）⇒ 最后才动它。"""
        rank = engine_main.LocalBrainOpsEngine.CRITICALITY_RANK
        self.assertGreater(rank['infra'], rank['host'])
        self.assertGreater(rank['infra'], rank['vm'])
        self.assertGreater(rank['infra'], rank['bot'])

    def test_pbs_host_is_not_in_the_worker_fleet(self):
        """⚠ bot-05 是 PBS 宿主 ⇒ 它**不在 worker 舰队里**（它是 infra）。"""
        fleet_ips = {b['ip'] for b in self.config.get('bots_fleet', [])}
        self.assertNotIn('192.168.77.25', fleet_ips)
        infra = [n for n in self.config.get('nodes', [])
                 if n.get('ip') == '192.168.77.25']
        self.assertEqual(len(infra), 1)
        self.assertEqual(infra[0].get('type'), 'infra')
        self.assertEqual(infra[0].get('role'), 'pbs')

    def test_pbs_host_is_still_monitored(self):
        """⚠ 移出舰队**不等于移出监控** —— 它仍是 `nodes` 的一员（健康＋温度）。"""
        ips = {n['ip'] for n in self.config.get('nodes', [])}
        self.assertIn('192.168.77.25', ips)


class ThermalShutdownOrderTests(unittest.TestCase):
    """物理绝对上限保护闸的**顺序与路径**（§5.39）。

    ⚠ 只走 dry_run 分支 ⇒ 不发任何关机命令、不发任何通知。
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.state = Path(self._tmp.name)

    def _engine(self):
        return engine_main.LocalBrainOpsEngine(state_dir=str(self.state))

    def test_infra_shutdown_does_not_unload_unrelated_vms(self):
        """⚠ `infra` 机器上**没有 VM** ⇒ 它的过温处理不能牵连别的宿主上的 VM。"""
        eng = self._engine()
        eng.config = {'nodes': [
            {'ip': '192.0.2.11', 'type': 'vm', 'is_online': True},
            {'ip': '192.0.2.12', 'type': 'vm', 'is_online': True},
        ]}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            eng._progressive_shutdown('192.0.2.25', 'infra', 93, dry_run=True)
        out = buf.getvalue()
        self.assertIn('192.0.2.25', out)
        self.assertNotIn('192.0.2.11', out)
        self.assertNotIn('192.0.2.12', out)

    def test_host_shutdown_still_unloads_its_vms_first(self):
        """⚠ 宿主的既有行为不许被改掉：先优雅退掉 VM，再关宿主。"""
        eng = self._engine()
        eng.config = {'nodes': [
            {'ip': '192.0.2.11', 'type': 'vm', 'is_online': True},
        ]}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            eng._progressive_shutdown('192.0.2.10', 'host', 98, dry_run=True)
        out = buf.getvalue()
        self.assertIn('192.0.2.11', out)

    def test_absolute_guard_shuts_down_in_criticality_order(self):
        """⚠ 同时超限 ⇒ **先关执行池，最后关备份存储**。"""
        eng = self._engine()
        nodes = [
            {'ip': '192.0.2.21', 'type': 'bot', 'hostname': 'bot-x',
             'is_online': True},
            {'ip': '192.0.2.25', 'type': 'infra', 'hostname': 'pbs-x',
             'is_online': True},
            {'ip': '192.0.2.10', 'type': 'host', 'hostname': 'pve-x',
             'is_online': True},
        ]
        snapshot = {'192.0.2.21': {'cpu': 95}, '192.0.2.25': {'cpu': 95},
                    '192.0.2.10': {'cpu': 99}}
        eng.config = {'nodes': nodes}
        buf = io.StringIO()
        with patch.object(eng, '_confirm_over_limit', return_value=True), \
                patch.object(eng, '_notify_local'), \
                contextlib.redirect_stdout(buf):
            eng._thermal_absolute_guard(snapshot, nodes)
        out = buf.getvalue()
        self.assertLess(out.index('192.0.2.21'), out.index('192.0.2.25'))
        self.assertLess(out.index('192.0.2.10'), out.index('192.0.2.25'))


if __name__ == '__main__':
    unittest.main()
