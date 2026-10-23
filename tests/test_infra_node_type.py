#!/usr/bin/env python3
"""bot-05 CHECK 约束事故的回归测试。

事故：bot-05 登记为 type=infra 后，旧 CHECK(type IN ('host','vm','bot')) 让
upsert 每周期失败，异常分支把健康节点反复标离线 → 翻转告警每 10 分钟刷屏。
两个锁定点：① 旧库自动迁移且数据不丢；② 落库失败绝不改判在线状态。
"""
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

ENGINE_DIR = Path(__file__).resolve().parents[1] / 'scripts' / 'ops_engine'
sys.path.insert(0, str(ENGINE_DIR))

from db.models import OpsDatabase  # noqa: E402
import main as engine_mod  # noqa: E402

OLD_SCHEMA = """
CREATE TABLE nodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ip TEXT UNIQUE NOT NULL,
    hostname TEXT,
    type TEXT CHECK(type IN ('host', 'vm', 'bot')),
    name TEXT,
    role TEXT DEFAULT 'idle',
    os_version TEXT,
    kernel TEXT,
    cpu_cores INTEGER,
    memory_gb REAL,
    disk_total_gb REAL,
    machine_id TEXT,
    first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_heartbeat TIMESTAMP,
    is_active BOOLEAN DEFAULT 1,
    is_online BOOLEAN DEFAULT 0
);
"""


class InfraTypeMigrationContract(unittest.TestCase):

    def _old_db(self, td):
        db_path = os.path.join(td, 'ops.db')
        conn = sqlite3.connect(db_path)
        conn.executescript(OLD_SCHEMA)
        conn.execute("INSERT INTO nodes (ip, hostname, type) VALUES ('192.168.77.25','bot-05','bot')")
        conn.commit()
        conn.close()
        return db_path

    def test_old_check_rebuilt_infra_writable_data_kept(self):
        with tempfile.TemporaryDirectory() as td:
            db_path = self._old_db(td)
            db = OpsDatabase(db_path)
            db.init_db()
            # infra 现在可写（事故里这一步每周期炸）
            db.upsert_node({'ip': '192.168.77.25', 'hostname': 'bot-05', 'type': 'infra'})
            conn = sqlite3.connect(db_path)
            rows = conn.execute("SELECT ip, type FROM nodes").fetchall()
            check = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name='nodes'").fetchone()[0]
            conn.close()
            self.assertIn(('192.168.77.25', 'infra'), rows)   # 迁移后类型已更新
            self.assertIn('infra', check)                      # 新 CHECK 生效

    def test_fresh_schema_allows_infra(self):
        with tempfile.TemporaryDirectory() as td:
            db = OpsDatabase(os.path.join(td, 'ops.db'))
            db.init_db()
            db.upsert_node({'ip': '10.0.0.9', 'hostname': 'pbs-x', 'type': 'infra'})

    def test_migration_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            db_path = self._old_db(td)
            db = OpsDatabase(db_path)
            db.init_db()
            db.init_db()   # 第二次不应报错或重复搬运

    def test_migration_preserves_online_state(self):
        with tempfile.TemporaryDirectory() as td:
            db_path = self._old_db(td)
            conn = sqlite3.connect(db_path)
            conn.execute("UPDATE nodes SET is_online=1 WHERE ip='192.168.77.25'")
            conn.commit()
            conn.close()
            db = OpsDatabase(db_path)
            db.init_db()
            conn = sqlite3.connect(db_path)
            online = conn.execute(
                "SELECT is_online FROM nodes WHERE ip='192.168.77.25'").fetchone()[0]
            conn.close()
            self.assertEqual(online, 1)


class PersistFailureContract(unittest.TestCase):
    """落库失败不得把健康节点标成离线。"""

    def _engine(self):
        eng = engine_mod.LocalBrainOpsEngine.__new__(engine_mod.LocalBrainOpsEngine)
        eng.thermal_cfg = {'enabled': False}
        eng.config = {
            'nodes': [{'ip': '192.168.77.25', 'hostname': 'bot-05', 'type': 'infra'}],
            'bots_fleet': [],
            'monitoring_thresholds': {},
        }
        eng.db_engine = MagicMock()
        eng.db_engine.get_online_states.return_value = {'192.168.77.25': True}
        eng.health_checker = MagicMock()
        eng.health_checker.check_node.return_value = {'ping_ok': True, 'ssh_port_open': True}
        eng.resource_monitor = MagicMock()
        eng.resource_monitor.collect_all_metrics.return_value = {}
        eng.generate_dashboard_summary = MagicMock(return_value={})
        eng._notify_local = MagicMock()
        return eng

    def test_upsert_failure_keeps_node_online(self):
        eng = self._engine()
        eng.db_engine.upsert_node.side_effect = Exception(
            "CHECK constraint failed: type IN ('host', 'vm', 'bot')")
        eng.run_full_cycle()   # 不得抛出
        # upsert 先炸，同 try 内的 update_node_status 不会执行——
        # 关键行为：绝没有以 False 落库，在线态保持原值不动
        for c in eng.db_engine.update_node_status.call_args_list:
            self.assertIsNot(c[0][1], False)

    def test_upsert_failure_emits_no_offline_alert(self):
        eng = self._engine()
        eng.db_engine.upsert_node.side_effect = Exception("CHECK constraint failed")
        eng.run_full_cycle()
        for c in eng.db_engine.create_alert.call_args_list:
            self.assertNotEqual(c[0][2], 'node_offline')


if __name__ == '__main__':
    unittest.main()
