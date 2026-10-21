"""
LocalBrain Ops Engine - Database Models Layer
用于管理 SQLite 数据的 CRUD 操作和 Schema 迁移
"""

import sqlite3
import os
import json
from datetime import datetime, timedelta
from typing import Optional, List, Dict


class OpsDatabase:
    """Ops Engine 的数据库封装类"""

    def __init__(self, db_path: str):
        # 确保目录存在
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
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
            conn.commit()
            print(f"[DB] Initialized database at {self.db_path}")
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    # ==================== Node Operations ====================

    def upsert_node(self, node_data: dict):
        """更新或插入节点信息"""
        sql = """INSERT OR REPLACE INTO nodes 
                 (ip, hostname, type, name, role, os_version, kernel, cpu_cores, memory_gb, last_heartbeat, is_active)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"""
        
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
            datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
            int(node_data.get('is_online', False))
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
        query = "SELECT * FROM nodes WHERE is_active=? ORDER BY type, ip" if not include_inactive else "SELECT * FROM nodes ORDER BY type, ip"
        
        conn = self.get_connection()
        try:
            cursor = conn.execute(query, [int(include_inactive)])
            rows = [dict(row) for row in cursor.fetchall()]
            
            # 额外填充最近指标统计
            for row in rows:
                metrics = self.get_latest_metrics_for_node(row['ip'])
                row['latest_metrics'] = metrics
                
            return rows
        finally:
            conn.close()

    def update_node_status(self, ip: str, is_online: bool):
        """更新节点在线状态和心跳时间"""
        sql = """UPDATE nodes SET is_active=?, last_heartbeat=? WHERE ip=?"""
        now = datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
        
        conn = self.get_connection()
        try:
            conn.execute(sql, [int(is_online), now, ip])
            conn.commit()
        finally:
            conn.close()

    # ==================== Metrics Operations ====================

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
        cutoff_time = (datetime.now() - timedelta(hours=limit_hours)).strftime('%Y-%m-%d %H:%M:%S')
        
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

    def create_alert(self, node_ip: str, severity: str, alert_type: str, message: str) -> int:
        """创建告警并检查是否需要推送（防抖）"""
        conn = self.get_connection()
        try:
            # 检查最近是否有相同类型的未读告警 (Cooldown Check)
            cooldown_sec = 600  # 默认配置
            cutoff_time = (datetime.now() - timedelta(seconds=cooldown_sec)).strftime('%Y-%m-%d %H:%M:%S')
            
            check_sql = """SELECT id FROM alerts_log 
                           WHERE node_ip=? AND alert_type=? AND timestamp>? AND is_acknowledged=0
                           LIMIT 1"""
                           
            existing = conn.execute(check_sql, [node_ip, alert_type, cutoff_time]).fetchone()
            
            if existing:
                return 0  # 触发防抖，不重复创建
                
            # 插入新告警
            sql = """INSERT INTO alerts_log 
                     (node_ip, severity, alert_type, message, is_acknowledged)
                     VALUES (?, ?, ?, ?, ?) RETURNING id"""
                     
            result = conn.execute(sql, [node_ip, severity, alert_type, message, 0]).fetchone()
            conn.commit()
            return result['id'] if result else -1
            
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
        cutoff_date = (datetime.now() - timedelta(days=days_to_keep)).strftime('%Y-%m-%d %H:%M:%S')
        
        sql = """DELETE FROM metrics_history WHERE timestamp < ?"""
        
        conn = self.get_connection()
        try:
            conn.execute(sql, [cutoff_date])
            count_deleted = conn.total_changes
            conn.commit()
            print(f"[DB] Cleaned up {count_deleted} old metrics records")
        finally:
            conn.close()


if __name__ == '__main__':
    db = OpsDatabase('~/localbrain-ops/data/ops.db')
    db.init_db()
    print("[Engine] Database initialized successfully.")
