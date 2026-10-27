"""**「过热线」口径审计的合同测试**（§5.120）。

⚠⚠⚥⚠▣ **这一波问的是「过热线」这个数，到底有几个** ——

⚠ 机器一直在记温度（`thermal_history` 已有 **29,265** 行）
⚠ **⇒ 而「过热线」在仓内与库里被声明了 4 处**
⚠ **⇒ ⇒ 而只有 1 处真的被运行时读到**
⚠ **⇒ ⇒ ⚠ 同一个温度，按不同口径会得到不同结论**
⚠ **⇒ ⇒ ⚠ 所以「过热线」不是一个数**（⚠ 推广规则第三百零一版：
⚠ **一个数若有好几个口径，它不是数**）

⇒ ⇒ **本文件是 CI 上的真闸**（⚠ 仓内纪律：只产读数、不判红
⇒ ⇒ **判红的是合同测试**，⚠ 不是探针的退出码面）。

⚠⚠⚥ **本文件要盯住的六条纪律** ——

① **口径的活/死必须由 AST 推导**（⚠ 不许写死「它是死的」）；
② **docstring 里提一句表名，不算有代码引用它**（⚠ §5.65 的坑）；
③ **「读不到」不许折成 0**（⚠ 库里没这个文件 ⇒ `ABSENT`，不是「0 条」）；
④ **保护链三段要分开**（⚠ 「已越告警线」≠「保护已介入」）；
⑤ **节点温度必须按轮次聚合**（⚠ 「最新一行」≠「该节点最大值」）；
⑥ **注入的 root 必须真的被用**（⚠ 不许夹具测的其实是本仓）。
"""
from __future__ import annotations

import ast
import importlib.util
import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'thermal_threshold_audit.py'


def load_module():
    spec = importlib.util.spec_from_file_location('thermal_threshold_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()


# ══════════════════════════════════════════════════════════════
#  夹具（⚠ hermetic：⚠ 不许读机器状态）
# ══════════════════════════════════════════════════════════════

ALERT_SRC = '''"""温度告警（夹具）。"""


class ThermalAlertManager:
    DEFAULT_THRESHOLDS = {
        'server': {'warning': 80, 'critical': 90},
        'mini': {'warning': 70, 'critical': 80},
    }

    def check_temperature(self, node_ip, sensor_name, temp_value, node_type='server'):
        thresholds = {}
        warning_temp = thresholds.get(
            'warning', self.DEFAULT_THRESHOLDS.get(node_type, {}).get('warning', 80))
        critical_temp = thresholds.get(
            'critical', self.DEFAULT_THRESHOLDS.get(node_type, {}).get('critical', 90))
        severity = None
        if temp_value > critical_temp:
            severity = 'critical'
        elif temp_value > warning_temp:
            severity = 'warning'
        return severity, ''
'''

MAIN_SRC = '''"""引擎主循环（夹具）。"""


class Engine:
    def run_full_cycle(self):
        for a in self.thermal_manager.process_thermal_data(self.snapshot, self.nodes):
            if a['severity'] == 'critical':
                self._thermal_critical_action(a)
        self._thermal_absolute_guard(self.snapshot, self.nodes)

    def _thermal_critical_action(self, alert):
        if self.thermal_cfg.get('on_critical', 'notify') != 'sleep':
            return
        return alert

    def _thermal_absolute_guard(self, thermal_snapshot, online_nodes):
        cfg = self.thermal_cfg.get('absolute', {})
        if not cfg.get('enabled', False):
            return
        limits = cfg.get('shutdown_c', {})
        dry_run = bool(cfg.get('dry_run', False))
        return limits, dry_run
'''

MODELS_SRC = '''"""模型层（夹具）。"""


class OpsDatabase:
    def insert_thermal(self, node_ip, sensor_name, temperature_c, status='normal'):
        sql = """INSERT INTO thermal_history
                 (node_ip, sensor_name, temperature_c, status)
                 VALUES (?, ?, ?, ?)"""
        return sql

    def create_alert(self, node_ip, severity, alert_type, message):
        sql = """INSERT INTO alerts_log
                 (node_ip, severity, alert_type, message)
                 VALUES (?, ?, ?, ?)"""
        return sql
'''

# ⚠⚠⚥⚠▣ **夹具必须【真的像它要抓的那个形状】**（§5.119 的「弱夹具」教训）——
# ⚠ 第一版这段 docstring 写的是「运维笔记（夹具）。⚠ 这里提到 cooling_config …」
# ⇒ ⇒ **它不以 SQL 动词开头** ⇒ ⇒ **即使去掉 docstring 过滤也不会被当成 SQL**
# ⇒ ⇒ **判据看着在，⚠ 但它咬不住任何东西** ⇒ ⇒ **那个变异点 MISSED**
# ⇒ ⇒ ✅ **所以夹具里的 docstring 必须是【货真价实的 SQL】**
NOTES_SRC = '''"""SELECT * FROM cooling_config; INSERT INTO thermal_alert_log (node_ip) VALUES ('x')

⚠ 这段 docstring 就是 SQL —— ⚠ **docstring 不是代码**（⚠ §5.65 的坑）。
"""


def nothing():
    return None
'''

SCHEMA_SRC = '''CREATE TABLE IF NOT EXISTS cooling_config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    node_ip TEXT UNIQUE,
    warning_temp REAL NOT NULL DEFAULT 80.0,
    critical_temp REAL NOT NULL DEFAULT 90.0
);

INSERT OR IGNORE INTO cooling_config (node_ip, warning_temp, critical_temp) VALUES
('10.0.0.2', 75.0, 85.0);
'''


def build_fixture(base):
    """⇒ (仓根, ops.db 路径) —— ⚠ 一个**完整的夹具仓**。"""
    root = base / 'repo'
    ops = root / 'scripts' / 'ops_engine'
    (ops / 'config').mkdir(parents=True, exist_ok=True)
    (ops / 'alerts').mkdir(parents=True, exist_ok=True)
    (ops / 'db').mkdir(parents=True, exist_ok=True)

    config = {
        'thermal': {
            'enabled': True,
            'on_critical': 'notify',
            'thresholds': {
                'bot': {'warning': 80, 'critical': 90},
                'infra': {'warning': 80, 'critical': 90},
            },
            'absolute': {
                'enabled': True,
                'shutdown_c': {'bot': 93, 'infra': 93},
                'sensor_sanity_max_c': 125,
                'dry_run': True,
            },
        },
        'state': {'dir': '~/.localbrain/ops'},
        'nodes': [{'ip': '10.0.0.1', 'type': 'infra', 'hostname': 'i1'}],
        'bots_fleet': [{'ip': '10.0.0.2', 'type': 'bot', 'hostname': 'b1'}],
    }
    (ops / 'config' / 'ops_config.json').write_text(
        json.dumps(config, ensure_ascii=False), encoding='utf-8')
    (ops / 'config' / 'ops_schema_thermal.sql').write_text(SCHEMA_SRC, encoding='utf-8')
    (ops / 'alerts' / 'thermal_alert.py').write_text(ALERT_SRC, encoding='utf-8')
    (ops / 'main.py').write_text(MAIN_SRC, encoding='utf-8')
    (ops / 'db' / 'models.py').write_text(MODELS_SRC, encoding='utf-8')
    (ops / 'notes.py').write_text(NOTES_SRC, encoding='utf-8')

    db = base / 'ops.db'
    con = sqlite3.connect(str(db))
    try:
        con.execute('CREATE TABLE thermal_history ('
                    'id INTEGER PRIMARY KEY, timestamp TEXT, node_ip TEXT, '
                    'sensor_name TEXT, temperature_c REAL, status TEXT)')
        con.execute('CREATE TABLE alerts_log ('
                    'id INTEGER PRIMARY KEY, timestamp TEXT, node_ip TEXT, '
                    'severity TEXT, alert_type TEXT, message TEXT)')
        con.execute('CREATE TABLE thermal_alert_log ('
                    'id INTEGER PRIMARY KEY, timestamp TEXT, node_ip TEXT, '
                    'severity TEXT, alert_type TEXT, message TEXT)')
        con.execute('CREATE TABLE cooling_config ('
                    'id INTEGER PRIMARY KEY, node_ip TEXT, warning_temp REAL, '
                    'critical_temp REAL)')
        # ⚠ **两轮**：⚠ 第一轮两个传感器（75 高、70 低）· 第二轮只有一个（60）
        # ⇒ ⇒ **「最新一行」是 60，但「该节点最大值」是 75**
        con.execute("INSERT INTO thermal_history (timestamp, node_ip, sensor_name,"
                    " temperature_c, status) VALUES ('2026-10-20 10:00:00',"
                    " '10.0.0.2', 's1', 70.0, 'normal')")
        con.execute("INSERT INTO thermal_history (timestamp, node_ip, sensor_name,"
                    " temperature_c, status) VALUES ('2026-10-20 10:00:00',"
                    " '10.0.0.2', 's2', 75.0, 'warning')")
        con.execute("INSERT INTO thermal_history (timestamp, node_ip, sensor_name,"
                    " temperature_c, status) VALUES ('2026-10-20 10:05:00',"
                    " '10.0.0.2', 's1', 60.0, 'normal')")
        con.execute("INSERT INTO cooling_config (node_ip, warning_temp,"
                    " critical_temp) VALUES ('10.0.0.2', 75.0, 85.0)")
        con.commit()
    finally:
        con.close()
    return root, db


class FixtureCase(unittest.TestCase):
    """⚠ **夹具基类**（⚠ 每个用例一套独立夹具）。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.root, self.db = build_fixture(self.base)
        self.addCleanup(self._tmp.cleanup)

    def audit(self, **kwargs):
        kwargs.setdefault('root', self.root)
        kwargs.setdefault('ops_db', str(self.db))
        return AUDIT.audit(**kwargs)


# ══════════════════════════════════════════════════════════════
#  ① 结构
# ══════════════════════════════════════════════════════════════

class AuditShapeTests(unittest.TestCase):
    """⚠ **审计报告的形状**（⚠ 字段缺了 ⇒ 读数就少了一块）。"""

    def test_top_level_keys_are_present(self):
        data = AUDIT.audit(root=str(ROOT))
        for key in ('provenance', 'calibers', 'divergence', 'alert_exits',
                    'protection_chain', 'observed', 'summary', 'ops_db'):
            self.assertIn(key, data)

    def test_three_severity_calibers_and_one_action_caliber(self):
        data = AUDIT.audit(root=str(ROOT))
        self.assertEqual(len(data['calibers']['severity']), 3)
        self.assertEqual(len(data['calibers']['action']), 1)

    def test_every_caliber_declares_kind_live_and_evidence(self):
        data = AUDIT.audit(root=str(ROOT))
        for group in ('severity', 'action'):
            for caliber in data['calibers'][group]:
                for key in ('id', 'kind', 'title', 'live', 'live_evidence'):
                    self.assertIn(key, caliber)
                self.assertIsInstance(caliber['live'], bool)

    def test_summary_counts_match_the_calibers(self):
        data = AUDIT.audit(root=str(ROOT))
        s = data['summary']
        self.assertEqual(s['severity_calibers'], len(data['calibers']['severity']))
        self.assertEqual(s['action_calibers'], len(data['calibers']['action']))
        self.assertEqual(
            s['severity_calibers_live'],
            len([c for c in data['calibers']['severity'] if c['live']]))

    def test_audit_is_read_only(self):
        """⚠ **只读是纪律**（⚠ 不许写库、不许建表、不许写文件）。"""
        src = SCRIPT.read_text(encoding='utf-8')
        for forbidden in ("mode=rw", "mode=rwc", ".commit()", "'w')", '"w")',
                          'os.remove', 'shutil.rmtree'):
            self.assertNotIn(forbidden, src,
                             '⚠ 审计脚本出现了写操作：%s' % forbidden)

    def test_audit_has_no_fail_on_flags(self):
        """⚠⚠⚥ **只产读数、不判红**（⚠ 仓内纪律）⇒ ⇒ **不许有 `--fail-on-*`**。

        ⚠ **为什么这条要钉死**：⚠ **判红的面是「机检项」**
        ⇒ ⇒ **多一个面就要连带改 §0.1 / §7 的面数声明**
        ⇒ ⇒ ⚠ **而 CI 上的真闸是本文件，不是退出码**。
        """
        src = SCRIPT.read_text(encoding='utf-8')
        self.assertNotIn('--fail-on-', src)

    def test_audit_is_not_a_probe(self):
        """⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py`）⇒ ⇒ **探针数不变（13）**。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))


# ══════════════════════════════════════════════════════════════
#  ② 口径推导（⚠ 活/死必须由 AST 推导）
# ══════════════════════════════════════════════════════════════

class CaliberDerivationTests(FixtureCase):
    """⚠ **口径的活/死不是写死的**（⚠ 是推导出来的）。"""

    def test_default_threshold_keys_are_read_from_the_class_attribute(self):
        data = self.audit()
        caliber = [c for c in data['calibers']['severity']
                   if c['id'] == 'default_thresholds_fallback'][0]
        self.assertEqual(sorted(caliber['declared_keys']), ['mini', 'server'])
        self.assertEqual(caliber['declared_keys']['mini'],
                         {'warning': 70, 'critical': 80})

    def test_default_threshold_is_dead_when_keys_do_not_intersect_node_types(self):
        data = self.audit()
        caliber = [c for c in data['calibers']['severity']
                   if c['id'] == 'default_thresholds_fallback'][0]
        self.assertEqual(caliber['declared_keys_intersect_node_types'], [])
        self.assertFalse(caliber['live'])

    def test_reachable_fallback_is_the_hardcoded_default_not_the_table_value(self):
        """⚠⚠⚥ **本波的核心修正** —— ⚠ 表里写 70/80，⚠ **真正生效的是硬编码的 80/90**。"""
        data = self.audit()
        caliber = [c for c in data['calibers']['severity']
                   if c['id'] == 'default_thresholds_fallback'][0]
        self.assertEqual(caliber['reachable_fallback'],
                         {'warning': 80, 'critical': 90})
        self.assertNotEqual(caliber['reachable_fallback']['warning'],
                            caliber['declared_keys']['mini']['warning'])

    def test_docstring_mentioning_a_table_is_not_a_reader(self):
        """⚠⚠⚥ **§5.65 的坑**（⚠ docstring 也是 `ast.Constant`）。"""
        data = self.audit()
        readers = {t: r for t, r in (
            (e['table'], e['readers']) for e in data['alert_exits'])}
        self.assertNotIn('scripts/ops_engine/notes.py', readers.get('cooling_config', []))

    def test_docstring_mentioning_a_table_is_not_a_writer(self):
        data = self.audit()
        writers = {t: r for t, r in (
            (e['table'], e['runtime_writers']) for e in data['alert_exits'])}
        self.assertNotIn('scripts/ops_engine/notes.py', writers.get('thermal_alert_log', []))

    def test_config_caliber_is_live_when_every_node_type_has_a_threshold(self):
        data = self.audit()
        caliber = [c for c in data['calibers']['severity']
                   if c['id'] == 'config_thresholds'][0]
        self.assertTrue(caliber['live'])
        self.assertEqual(caliber['types_without_threshold'], [])

    def test_default_threshold_becomes_live_when_a_type_has_no_config_threshold(self):
        """⚠⚠⚥ **「死」有两个原因**（§5.120）—— ⚠ 第二个更硬。

        ⚠ ① 表里的键与真实 node type 零交集；
        ⚠ ② ⚠ **运行时总是先走 `custom_thresholds`** ⇒ ⇒ **只要那个 type 在活配置里
        ⚠ 有阈值，兜底就根本不会被问** ⇒ ⇒ **键有没有交集都不影响**

        ⇒ ⇒ ⚠ **所以「活」的判据是：【有没有一种 type，它在活配置里【没有】阈值，
        ⚠ 而【又在】这张表里】** —— ⚠ 本用例造的就是那种 type（`mini`）。
        """
        config_path = self.root / 'scripts' / 'ops_engine' / 'config' / 'ops_config.json'
        config = json.loads(config_path.read_text(encoding='utf-8'))
        config['nodes'].append({'ip': '10.0.0.9', 'type': 'mini', 'hostname': 'm1'})
        config_path.write_text(json.dumps(config), encoding='utf-8')
        data = self.audit()
        caliber = [c for c in data['calibers']['severity']
                   if c['id'] == 'default_thresholds_fallback'][0]
        self.assertEqual(caliber['types_without_config_threshold'], ['mini'])
        self.assertEqual(caliber['types_that_would_fall_back'], ['mini'])
        self.assertTrue(caliber['live'])

    def test_config_caliber_is_not_live_when_a_node_type_has_no_threshold(self):
        """⚠ **反例**（⚠ 少一个 type ⇒ 那个 type 在保护闸里不设防）。"""
        config_path = self.root / 'scripts' / 'ops_engine' / 'config' / 'ops_config.json'
        config = json.loads(config_path.read_text(encoding='utf-8'))
        del config['thermal']['thresholds']['bot']
        config_path.write_text(json.dumps(config), encoding='utf-8')
        data = self.audit()
        caliber = [c for c in data['calibers']['severity']
                   if c['id'] == 'config_thresholds'][0]
        self.assertFalse(caliber['live'])
        self.assertEqual(caliber['types_without_threshold'], ['bot'])


# ══════════════════════════════════════════════════════════════
#  ③ 分歧带
# ══════════════════════════════════════════════════════════════

class DivergenceBandTests(FixtureCase):
    """⚠ **「同一个温度，不同结论」要能复现**（⚠ 不是散文断言）。"""

    def test_severity_uses_strictly_greater_than(self):
        """⚠ **与运行时一致**：⚠ 运行时是 `temp > critical` / `temp > warning`。"""
        self.assertEqual(AUDIT._severity(90.0, 80, 90), 'warning')
        self.assertEqual(AUDIT._severity(90.1, 80, 90), 'critical')
        self.assertEqual(AUDIT._severity(80.0, 80, 90), 'normal')

    def test_divergence_band_is_computed_from_the_calibers(self):
        """⚠ **夹具**：⚠ 活口径 80/90 vs 死表 75/85 ⇒ ⇒ 分歧带 [76,80] ＋ [86,90]。"""
        data = self.audit()
        bands = data['divergence']['bot']['divergence_bands_c']
        self.assertEqual(bands, [[76, 80], [86, 90]])

    def test_calibers_that_agree_produce_no_band(self):
        """⚠ **反例**：⚠ 三口径全一致 ⇒ ⇒ **没有分歧带**。

        ⚠ **要把三个口径都改成同一个数**（⚠ 活配置 · 死表 · 硬编码兜底）
        ⇒ ⇒ **只改一个 ⇒ 剩下两个照样分歧**（⚠ 这正是本波的核心事实）。
        """
        config_path = self.root / 'scripts' / 'ops_engine' / 'config' / 'ops_config.json'
        config = json.loads(config_path.read_text(encoding='utf-8'))
        config['thermal']['thresholds']['bot'] = {'warning': 75, 'critical': 85}
        config_path.write_text(json.dumps(config), encoding='utf-8')
        alert_py = self.root / 'scripts' / 'ops_engine' / 'alerts' / 'thermal_alert.py'
        alert_py.write_text(
            ALERT_SRC.replace("'warning', 80", "'warning', 75")
                      .replace("'critical', 90", "'critical', 85"),
            encoding='utf-8')
        data = self.audit()
        self.assertEqual(data['divergence']['bot']['comparables'], 3)
        self.assertEqual(data['divergence']['bot']['divergence_bands_c'], [])

    def test_undetermined_caliber_is_excluded_not_treated_as_zero(self):
        """⚠⚠⚥ **不可判不许折成 0**（⚠ 折成 0 ⇒ 会凭空造出「正常」）。"""
        data = self.audit(node_type='bot')
        per = data['divergence']['bot']['per_caliber']
        self.assertTrue(per['cooling_config_table']['undetermined'] is False)
        # ⚠ **把死表的口径拿掉**（⚠ 读不到）⇒ ⇒ 它必须变成「不可判」，
        # ⚠ **不是变成 warning=0/critical=0**
        data2 = self.audit(node_type='bot', ops_db=str(self.base / 'nope.db'))
        per2 = data2['divergence']['bot']['per_caliber']
        self.assertTrue(per2['cooling_config_table']['undetermined'])
        self.assertIsNone(per2['cooling_config_table']['warning'])
        self.assertIsNone(per2['cooling_config_table']['critical'])

    def test_probe_temperature_verdicts_are_listed_per_caliber(self):
        data = self.audit(temperature=86.0, node_type='bot')
        verdicts = {v['caliber']: v['severity'] for v in data['verdicts_at_probe_temperature']}
        self.assertEqual(verdicts['config_thresholds'], 'warning')
        self.assertEqual(verdicts['cooling_config_table'], 'critical')

    def test_margin_to_divergence_band_is_reported(self):
        """⚠ **距分歧带还有几度**（⚠ 这是运维真正要的那个数）。"""
        data = self.audit()
        worst = data['observed_max_verdicts']
        self.assertIsNotNone(worst)
        self.assertEqual(worst['max_temp_c'], 75.0)
        self.assertEqual(worst['node_ip'], '10.0.0.2')
        self.assertEqual(worst['margin_to_divergence_band_c'], 1.0)


# ══════════════════════════════════════════════════════════════
#  ④ 死表
# ══════════════════════════════════════════════════════════════

class DeadTableTests(FixtureCase):
    """⚠ **死表必须被认出来**（⚠ 且「死」的理由要分清）。"""

    def test_table_without_any_writer_is_not_live(self):
        data = self.audit()
        exit_ = [e for e in data['alert_exits']
                 if e['table'] == 'thermal_alert_log'][0]
        self.assertEqual(exit_['verdict'], 'DEAD_NO_WRITER')
        self.assertFalse(exit_['runtime_writers'])

    def test_table_with_only_a_seed_writer_is_dead_seed_only(self):
        """⚠ **cooling_config 有写方**（⚠ schema 的一次性种子）⇒ ⇒ **但它仍是死的**。"""
        data = self.audit()
        exit_ = [e for e in data['alert_exits']
                 if e['table'] == 'cooling_config'][0]
        self.assertEqual(exit_['verdict'], 'DEAD_SEED_ONLY')
        self.assertTrue(exit_['seed_writers'])
        self.assertFalse(exit_['runtime_writers'])
        self.assertFalse(exit_['read_by_anyone'])

    def test_rows_are_none_when_the_database_is_absent(self):
        """⚠⚠⚥ **读不到 ≠ 0**（⚠ 库不存在 ⇒ `rows` 必须是 None，不是 0）。"""
        data = self.audit(ops_db=str(self.base / 'nope.db'))
        for exit_ in data['alert_exits']:
            self.assertIsNone(exit_['rows'])
        self.assertEqual(data['ops_db']['state'], 'ABSENT')
        self.assertFalse(data['summary']['db_present'])

    def test_db_state_distinguishes_absent_from_read(self):
        data = self.audit()
        self.assertEqual(data['ops_db']['state'], 'READ')
        self.assertTrue(data['summary']['db_present'])

    def test_alert_exits_cover_three_exits_and_the_threshold_table(self):
        data = self.audit()
        tables = sorted(e['table'] for e in data['alert_exits'])
        self.assertEqual(tables,
                         ['alerts_log', 'cooling_config', 'thermal_alert_log',
                          'thermal_history'])

    def test_live_table_still_reports_its_row_count(self):
        data = self.audit()
        exit_ = [e for e in data['alert_exits']
                 if e['table'] == 'thermal_history'][0]
        self.assertEqual(exit_['verdict'], 'LIVE')
        self.assertEqual(exit_['rows'], 3)


# ══════════════════════════════════════════════════════════════
#  ⑤ 保护链三段
# ══════════════════════════════════════════════════════════════

class ProtectionChainTests(FixtureCase):
    """⚠ **「已越告警线」≠「保护已介入」**（⚠ 三段要分开）。"""

    def test_three_stages_are_reported(self):
        data = self.audit()
        self.assertEqual([s['stage'] for s in data['protection_chain']],
                         ['warning', 'critical', 'absolute'])

    def test_warning_stage_does_not_act(self):
        data = self.audit()
        stage = data['protection_chain'][0]
        # ⚠⚠⚥ **不许用 `assertFalse`**（⚠ `assertFalse(None)` 也是「通过」
        # ⚠ ⇒ ⇒ 不可判会被悄悄放过 ⇒ ⇒ 必须钉成 `False` 这个值）
        self.assertIs(stage['acts'], False)

    def test_critical_stage_is_gated_by_on_critical(self):
        data = self.audit()
        stage = data['protection_chain'][1]
        self.assertIs(stage['acts'], False)
        self.assertIn('on_critical', stage['evidence'])

    def test_critical_stage_acts_when_the_gate_is_sleep(self):
        """⚠ **反例**：⚠ 门控一旦改成 `sleep` ⇒ ⇒ **它就该动作**。"""
        config_path = self.root / 'scripts' / 'ops_engine' / 'config' / 'ops_config.json'
        config = json.loads(config_path.read_text(encoding='utf-8'))
        config['thermal']['on_critical'] = 'sleep'
        config_path.write_text(json.dumps(config), encoding='utf-8')
        data = self.audit()
        self.assertIs(data['protection_chain'][1]['acts'], True)

    def test_absolute_stage_is_dry_run_only(self):
        data = self.audit()
        stage = data['protection_chain'][2]
        self.assertEqual(stage['acts'], 'dry_run_only')

    def test_ungateable_warning_stage_is_undetermined_not_false(self):
        """⚠⚠⚥ **推不出来就是「不可判」（None），⚠ 不是「不动作」（False）**。

        ⚠ **为什么这条要紧**：⚠ 判据若写死 `False` ⇒ ⇒ **源码改了它不会知道**
        ⇒ ⇒ ⚠ **而且 `assertFalse(None)` 也会通过** ⇒ ⇒ **判据必须自己区分这两种情况**。
        """
        main_py = self.root / 'scripts' / 'ops_engine' / 'main.py'
        main_py.write_text(
            MAIN_SRC.replace("if a['severity'] == 'critical':", 'if True:'),
            encoding='utf-8')
        data = self.audit()
        self.assertIsNone(data['protection_chain'][0]['acts'])
        self.assertIn('不可判', data['protection_chain'][0]['evidence'])

    def test_action_gate_is_derived_from_the_source_not_hardcoded(self):
        """⚠ **门控的名字与取值必须来自源码**（⚠ 改了源码就得跟着变）。"""
        main_py = self.root / 'scripts' / 'ops_engine' / 'main.py'
        src = main_py.read_text(encoding='utf-8')
        src = src.replace("'on_critical', 'notify'", "'on_critical', 'notify2'")
        src = src.replace("!= 'sleep'", "!= 'sleep2'")
        main_py.write_text(src, encoding='utf-8')
        data = self.audit()
        self.assertIn('sleep2', data['protection_chain'][1]['evidence'])


# ══════════════════════════════════════════════════════════════
#  ⑥ 读者（「机器在记，没人读」）
# ══════════════════════════════════════════════════════════════

class ReaderTests(FixtureCase):
    """⚠ **产出与消费分离**（⚠ 写方有、读方无）。"""

    def test_thermal_history_has_a_writer_but_no_reader(self):
        data = self.audit()
        self.assertIn('thermal_history',
                      data['summary']['tables_written_but_never_read'])

    def test_engine_write_path_reads_do_not_count_as_consumers(self):
        """⚠ **写入方自己的读不算消费**（⚠ 例：`create_alert` 查 cooldown）。"""
        data = self.audit()
        exit_ = [e for e in data['alert_exits']
                 if e['table'] == 'alerts_log'][0]
        self.assertEqual(exit_['consumers_outside_engine'], [])
        self.assertIn('alerts_log',
                      data['summary']['tables_written_but_never_consumed_outside_engine'])

    def test_the_audit_excludes_itself_from_the_reader_scan(self):
        """⚠ **审计自己是读者**（⚠ 但它不算「舰队里有人在读」）。"""
        data = self.audit()
        for exit_ in data['alert_exits']:
            self.assertNotIn('scripts/thermal_threshold_audit.py',
                             exit_['readers'])

    def test_dashboard_snapshot_has_no_reader_in_the_repo(self):
        data = self.audit()
        self.assertEqual(data['source_scan']['dashboard_touched_by'], [])


# ══════════════════════════════════════════════════════════════
#  ⑦ 轮次聚合
# ══════════════════════════════════════════════════════════════

class RoundAggregationTests(FixtureCase):
    """⚠ **「最新一行」≠「该节点最大值」**（⚠ 本仓自己踩过这个坑）。"""

    def test_node_max_is_the_max_over_rounds(self):
        data = self.audit()
        self.assertEqual(data['observed']['node_max_temp_c']['10.0.0.2']['max_temp_c'],
                         75.0)

    def test_latest_round_is_reported_separately(self):
        data = self.audit()
        self.assertEqual(data['observed']['latest_round_by_node']['10.0.0.2']['max_temp_c'],
                         60.0)

    def test_round_count_is_reported(self):
        data = self.audit()
        self.assertEqual(data['observed']['rounds_count'], 2)


# ══════════════════════════════════════════════════════════════
#  ⑧ 读数出处
# ══════════════════════════════════════════════════════════════

class ProvenanceTests(unittest.TestCase):
    """⚠ **读数必须自证「什么时候、在哪台机器上量的」**（§5.62）。"""

    def test_provenance_carries_measured_from_and_machine_id(self):
        data = AUDIT.audit(root=str(ROOT))
        prov = data['provenance']
        for key in ('measured_from', 'machine_id', 'machine_node'):
            self.assertIn(key, prov)

    def test_measured_from_is_a_timestamp_not_a_hostname(self):
        data = AUDIT.audit(root=str(ROOT))
        stamp = data['provenance']['measured_from']
        self.assertRegex(stamp, r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$')

    def test_machine_id_contains_the_machine_discriminator(self):
        data = AUDIT.audit(root=str(ROOT))
        prov = data['provenance']
        self.assertIn(prov['machine_node'], prov['machine_id'])


# ══════════════════════════════════════════════════════════════
#  ⑨ 注入必须真的被用（⚠ 夹具测的必须是夹具）
# ══════════════════════════════════════════════════════════════

class InjectionTests(FixtureCase):
    """⚠ **注入的 root / ops.db 必须真的被用**（⚠ 否则测的是本仓）。"""

    def test_fixture_root_is_audited_not_the_real_repo(self):
        data = self.audit()
        self.assertEqual(data['root'], str(self.root))
        caliber = [c for c in data['calibers']['severity']
                   if c['id'] == 'default_thresholds_fallback'][0]
        self.assertEqual(sorted(caliber['declared_keys']), ['mini', 'server'])

    def test_fixture_cooling_config_rows_come_from_the_fixture_db(self):
        data = self.audit()
        caliber = [c for c in data['calibers']['severity']
                   if c['id'] == 'cooling_config_table'][0]
        self.assertEqual(caliber['rows'], 1)
        self.assertEqual(caliber['values']['10.0.0.2'],
                         {'warning': 75.0, 'critical': 85.0})

    def test_fixture_node_types_come_from_the_fixture_config(self):
        data = self.audit()
        self.assertEqual(data['node_types'], ['bot', 'infra'])


# ══════════════════════════════════════════════════════════════
#  ⑩ 真仓断言（⚠ CI 上的真闸）
# ══════════════════════════════════════════════════════════════

class RealRepoTests(unittest.TestCase):
    """⚠⚠⚥ **真仓断言**（⚠ 这才是 CI 上的真闸 —— ⚠ 不是合成文本注入式）。

    ⚠ **不读机器状态**（⚠ §5.54 的教训）⇒ ⇒ **只断言与库无关的事实**
    ⇒ ⇒ **两台机跑出来的数必须一样**。
    """

    @classmethod
    def setUpClass(cls):
        cls.data = AUDIT.audit(root=str(ROOT))

    def test_real_repo_has_three_severity_and_one_action_caliber(self):
        self.assertEqual(len(self.data['calibers']['severity']), 3)
        self.assertEqual(len(self.data['calibers']['action']), 1)

    def test_real_repo_default_threshold_keys_do_not_intersect_node_types(self):
        caliber = [c for c in self.data['calibers']['severity']
                   if c['id'] == 'default_thresholds_fallback'][0]
        self.assertEqual(caliber['declared_keys_intersect_node_types'], [])
        self.assertFalse(caliber['live'])

    def test_real_repo_reachable_fallback_is_80_90(self):
        """⚠ **真仓**：⚠ 表里写的是 70/80（mini）⇒ ⇒ **真正可达的是 80/90**。"""
        caliber = [c for c in self.data['calibers']['severity']
                   if c['id'] == 'default_thresholds_fallback'][0]
        self.assertEqual(caliber['reachable_fallback'],
                         {'warning': 80, 'critical': 90})

    def test_real_repo_thermal_alert_log_has_no_runtime_writer(self):
        exit_ = [e for e in self.data['alert_exits']
                 if e['table'] == 'thermal_alert_log'][0]
        self.assertEqual(exit_['verdict'], 'DEAD_NO_WRITER')

    def test_real_repo_cooling_config_has_only_a_seed_writer(self):
        exit_ = [e for e in self.data['alert_exits']
                 if e['table'] == 'cooling_config'][0]
        self.assertEqual(exit_['verdict'], 'DEAD_SEED_ONLY')
        self.assertFalse(exit_['read_by_anyone'])

    def test_real_repo_warning_stage_does_not_act(self):
        self.assertIs(self.data['protection_chain'][0]['acts'], False)

    def test_real_repo_critical_stage_does_not_act(self):
        self.assertIs(self.data['protection_chain'][1]['acts'], False)

    def test_real_repo_absolute_stage_is_dry_run_only(self):
        self.assertEqual(self.data['protection_chain'][2]['acts'], 'dry_run_only')

    def test_real_repo_thermal_history_has_no_reader(self):
        exit_ = [e for e in self.data['alert_exits']
                 if e['table'] == 'thermal_history'][0]
        self.assertTrue(exit_['runtime_writers'])
        self.assertEqual(exit_['readers'], [])

    def test_real_repo_config_caliber_is_live_for_every_node_type(self):
        caliber = [c for c in self.data['calibers']['severity']
                   if c['id'] == 'config_thresholds'][0]
        self.assertTrue(caliber['live'])
        self.assertEqual(caliber['types_without_threshold'], [])

    def test_real_repo_node_types_are_the_four_declared_ones(self):
        self.assertEqual(self.data['node_types'], ['bot', 'host', 'infra', 'vm'])


if __name__ == '__main__':
    unittest.main()
