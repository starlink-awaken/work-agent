"""
LocalBrain Ops Engine - Database Models Layer
用于管理 SQLite 数据的 CRUD 操作和 Schema 迁移
"""

import sqlite3
import os
import json
from datetime import datetime, timedelta, timezone
from typing import Optional, List, Dict


def now_utc() -> str:
    """统一的时间戳来源。

    SQLite 的 CURRENT_TIMESTAMP 是 UTC，而 datetime.now() 是本地时间。
    两者混用会让「最近 N 秒」类查询的截止点落到未来：
    告警冷却因此永不触发，历史清理因此清空全部记录。
    这里统一用 UTC，与表内默认值同源。
    """
    return datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')


class OpsDatabase:
    """Ops Engine 的数据库封装类"""

    def __init__(self, db_path: str):
        # 确保目录存在；db_path 可能是裸文件名（无目录部分），dirname 为空时不建目录
        db_dir = os.path.dirname(os.path.abspath(db_path))
        os.makedirs(db_dir, exist_ok=True)
        self.db_path = db_path

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        """初始化数据库 (Schema Migration)"""
        schema_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'ops_schema.sql')
        with open(schema_path, 'r') as f:
            schema_sql = f.read()

        conn = self.get_connection()
        try:
            conn.executescript(schema_sql)
            # 附加 schema（全为 IF NOT EXISTS，幂等，可重复迁移）
            thermal_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'ops_schema_thermal.sql')
            if os.path.exists(thermal_path):
                with open(thermal_path, 'r') as f:
                    conn.executescript(f.read())
            self._migrate_nodes_columns(conn)
            self._migrate_nodes_type_infra(conn)
            conn.commit()
            print(f"[DB] Initialized database at {self.db_path}")
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @staticmethod
    def _migrate_nodes_columns(conn: sqlite3.Connection):
        """补齐历史库缺失的列。

        v0.1 早期把「在线状态」写进了 is_active，导致注册态与在线态两个语义混用，
        且历史库没有 is_online 列。此处做幂等迁移，保留既有数据。
        """
        existing = {row['name'] for row in conn.execute('PRAGMA table_info(nodes)')}
        if 'is_online' in existing:
            return  # 已是新结构，不再重复搬运，避免每次启动覆写真实在线态
        conn.execute('ALTER TABLE nodes ADD COLUMN is_online BOOLEAN DEFAULT 0')
        print('[DB] Migration: nodes.is_online added')
        # 旧数据里 is_active 存的是在线态；迁移后在线态统一由 is_online 承载
        conn.execute('UPDATE nodes SET is_online = is_active WHERE is_active IN (0, 1)')
        conn.execute('UPDATE nodes SET is_active = 1')

    @staticmethod
    def _migrate_nodes_type_infra(conn: sqlite3.Connection):
        """旧 CHECK(type IN ('host','vm','bot')) 不认 'infra'。

        bot-05 是 PBS 备份宿主，2026-10-23 被登记为 type=infra 后，upsert_node
        每周期撞约束失败，健康节点被异常分支反复标成离线（告警刷屏的根因）。
        SQLite 不能改 CHECK，检测到旧约束时重建表搬运数据。
        """
        row = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='nodes'").fetchone()
        if not row or 'infra' in (row['sql'] or ''):
            return  # 已是新约束
        old_sql = row['sql']
        new_sql = old_sql.replace(
            "type IN ('host', 'vm', 'bot')", "type IN ('host', 'vm', 'bot', 'infra')")
        conn.executescript(f'''
            DROP TABLE IF EXISTS nodes_new;
            CREATE TABLE nodes_new {new_sql[new_sql.index('('):]}
            ;
            INSERT INTO nodes_new SELECT * FROM nodes;
            DROP TABLE nodes;
            ALTER TABLE nodes_new RENAME TO nodes;
        ''')
        print('[DB] Migration: nodes.type CHECK now includes infra')

    # ==================== Node Operations ====================

    def upsert_node(self, node_data: dict):
        """登记或更新节点档案（静态描述字段）。

        不写 is_online —— 在线态由 update_node_status 独占，避免两处写同一语义。
        用 ON CONFLICT 取代 INSERT OR REPLACE：后者会删行重插、连带清空
        last_heartbeat 与 is_online。
        """
        sql = """INSERT INTO nodes
                 (ip, hostname, type, name, role, os_version, kernel, cpu_cores, memory_gb, last_heartbeat, is_active)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                 ON CONFLICT(ip) DO UPDATE SET
                     hostname=excluded.hostname,
                     type=excluded.type,
                     name=excluded.name,
                     role=excluded.role,
                     os_version=excluded.os_version,
                     kernel=excluded.kernel,
                     cpu_cores=excluded.cpu_cores,
                     memory_gb=excluded.memory_gb,
                     last_heartbeat=excluded.last_heartbeat"""

        values = (
            node_data['ip'],
            node_data.get('hostname'),
            node_data.get('type', 'bot'),
            node_data.get('name', ''),
            node_data.get('role', 'idle'),
            node_data.get('os_version', ''),
            node_data.get('kernel', ''),
            node_data.get('cpu_cores', 0),
            node_data.get('memory_gb', 0),
            now_utc(),
            1  # is_active = 已纳管资产；在线态另存 is_online
        )
        
        conn = self.get_connection()
        try:
            conn.execute(sql, values)
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def get_all_nodes(self, include_inactive=False) -> List[dict]:
        """获取所有活跃/非活跃节点列表"""
        query = "SELECT * FROM nodes WHERE is_active=1 ORDER BY type, ip" if not include_inactive else "SELECT * FROM nodes ORDER BY type, ip"
        
        conn = self.get_connection()
        try:
            cursor = conn.execute(query)
            rows = [dict(row) for row in cursor.fetchall()]
            
            # 额外填充最近指标统计
            for row in rows:
                metrics = self.get_latest_metrics_for_node(row['ip'])
                row['latest_metrics'] = metrics
                
            return rows
        finally:
            conn.close()

    def update_node_status(self, ip: str, is_online: bool):
        """更新节点在线状态和心跳时间（只写 is_online，不动 is_active）"""
        sql = """UPDATE nodes SET is_online=?, last_heartbeat=? WHERE ip=?"""
        now = now_utc()
        
        conn = self.get_connection()
        try:
            conn.execute(sql, [int(is_online), now, ip])
            conn.commit()
        finally:
            conn.close()

    def get_online_states(self) -> dict:
        """返回 {ip: bool(is_online)}，供主循环做「在线态翻转」检测"""
        conn = self.get_connection()
        try:
            rows = conn.execute("SELECT ip, is_online FROM nodes").fetchall()
            return {r[0]: bool(r[1]) for r in rows}
        finally:
            conn.close()

    # ==================== Metrics Operations ====================

    def update_node_capacity(self, ip: str, disk_total_gb: Optional[float] = None):
        """回填节点容量基线（磁盘总量），供磁盘水位阈值计算基数"""
        if disk_total_gb is None:
            return
        conn = self.get_connection()
        try:
            conn.execute("UPDATE nodes SET disk_total_gb=? WHERE ip=?", [float(disk_total_gb), ip])
            conn.commit()
        finally:
            conn.close()

    def count_online_nodes(self) -> int:
        """统计当前在线节点数（is_online=1）"""
        conn = self.get_connection()
        try:
            row = conn.execute("SELECT COUNT(*) AS n FROM nodes WHERE is_online=1").fetchone()
            return int(row['n']) if row else 0
        finally:
            conn.close()

    def insert_metric(self, node_ip: str, metric_name: str, value: float, raw_json: Optional[str] = None):
        """存储单条指标数据"""
        sql = """INSERT INTO metrics_history 
                 (node_ip, metric_name, value, raw_json)
                 VALUES (?, ?, ?, ?)"""
                 
        conn = self.get_connection()
        try:
            conn.execute(sql, (node_ip, metric_name, value, raw_json))
            conn.commit()
        finally:
            conn.close()

    def insert_thermal(self, node_ip: str, sensor_name: str, temperature_c: float,
                       threshold_warning: Optional[float] = None,
                       threshold_critical: Optional[float] = None,
                       status: str = 'normal', raw_json: Optional[str] = None):
        """存储一条温度读数（thermal_history）"""
        sql = """INSERT INTO thermal_history
                 (node_ip, sensor_name, temperature_c, threshold_warning, threshold_critical, status, raw_data)
                 VALUES (?, ?, ?, ?, ?, ?, ?)"""

        conn = self.get_connection()
        try:
            conn.execute(sql, (node_ip, sensor_name, temperature_c,
                               threshold_warning, threshold_critical, status, raw_json))
            conn.commit()
        finally:
            conn.close()

    def get_latest_metrics_for_node(self, node_ip: str) -> Dict[str, Optional[float]]:
        """获取某个节点的最新指标快照"""
        metrics = {'cpu_load': None, 'mem_usage_pct': None, 'disk_free_gb': None}
        
        sql = """SELECT metric_name, value 
                 FROM metrics_history 
                 WHERE node_ip=?
                   AND metric_name IN ('cpu_load', 'mem_usage_pct', 'disk_free_gb')
                 ORDER BY timestamp DESC"""
                 
        conn = self.get_connection()
        try:
            cursor = conn.execute(sql, [node_ip])
            rows = cursor.fetchall()
            
            for row in rows[:3]:  # 取最新的前三条记录去重
                m = dict(row)
                metrics[m['metric_name']] = round(m['value'], 2)
                
            return metrics
        finally:
            conn.close()

    def get_trend_data(self, node_ip: str, metric_name: str, limit_hours: int = 24) -> List[dict]:
        """获取某个节点在指定时间段内的指标趋势"""
        cutoff_time = (datetime.now(timezone.utc) - timedelta(hours=limit_hours)).strftime('%Y-%m-%d %H:%M:%S')
        
        sql = """SELECT timestamp, value 
                 FROM metrics_history 
                 WHERE node_ip=? AND metric_name=? AND timestamp>?
                 ORDER BY timestamp ASC LIMIT ?"""
                 
        conn = self.get_connection()
        try:
            cursor = conn.execute(sql, [node_ip, metric_name, cutoff_time, 100])  # 最多返回 100 个点
            return [{'timestamp': dict(r)['timestamp'], 'value': dict(r)['value']} for r in cursor.fetchall()]
        finally:
            conn.close()

    # ==================== Alerts Operations ====================

    def create_alert(self, node_ip: str, severity: str, alert_type: str, message: str, cooldown_sec: int = 600) -> int:
        """创建告警并检查是否需要推送（防抖）"""
        conn = self.get_connection()
        try:
            # 检查最近是否有相同类型的未读告警 (Cooldown Check)
            cutoff_time = (datetime.now(timezone.utc) - timedelta(seconds=cooldown_sec)).strftime('%Y-%m-%d %H:%M:%S')
            
            check_sql = """SELECT id FROM alerts_log 
                           WHERE node_ip=? AND alert_type=? AND timestamp>? AND is_acknowledged=0
                           LIMIT 1"""
                           
            existing = conn.execute(check_sql, [node_ip, alert_type, cutoff_time]).fetchone()
            
            if existing:
                return 0  # 触发防抖，不重复创建
                
            # 插入新告警
            sql = """INSERT INTO alerts_log
                     (node_ip, severity, alert_type, message, is_acknowledged)
                     VALUES (?, ?, ?, ?, ?)"""

            cursor = conn.execute(sql, [node_ip, severity, alert_type, message, 0])
            conn.commit()
            return cursor.lastrowid if cursor.lastrowid else -1
            
        finally:
            conn.close()

    def get_recent_unack_alerts(self, limit: int = 20) -> List[dict]:
        """获取最近未处理的告警"""
        sql = """SELECT *, strftime('%Y-%m-%d %H:%M:%S', timestamp) as ts 
                 FROM alerts_log 
                 WHERE is_acknowledged=0
                 ORDER BY timestamp DESC LIMIT ?"""
                 
        conn = self.get_connection()
        try:
            cursor = conn.execute(sql, [limit])
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def acknowledge_alert(self, alert_id: int):
        """标记告警已处理"""
        conn = self.get_connection()
        try:
            conn.execute("UPDATE alerts_log SET is_acknowledged=1, ack_by='swiftbar_ui' WHERE id=?", [alert_id])
            conn.commit()
        finally:
            conn.close()

    # ==================== Utility Methods ====================

    def cleanup_old_data(self, days_to_keep: int = 7):
        """清理历史指标数据，保留指定天数（用于控制 DB 体积）"""
        cutoff_date = (datetime.now(timezone.utc) - timedelta(days=days_to_keep)).strftime('%Y-%m-%d %H:%M:%S')
        
        sql = """DELETE FROM metrics_history WHERE timestamp < ?"""
        
        conn = self.get_connection()
        try:
            cursor = conn.execute(sql, [cutoff_date])
            count_deleted = cursor.rowcount
            thermal_deleted = conn.execute(
                "DELETE FROM thermal_history WHERE timestamp < ?", (cutoff_date,)).rowcount
            conn.commit()
            print(f"[DB] Cleaned up {count_deleted} old metrics / {thermal_deleted} thermal records")
        finally:
            conn.close()


if __name__ == '__main__':
    db = OpsDatabase(os.path.expanduser('~/.localbrain/ops/ops.db'))
    db.init_db()
    print("[Engine] Database initialized successfully.")
