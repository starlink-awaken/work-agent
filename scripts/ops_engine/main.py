#!/usr/bin/env python3
"""
LocalBrain Ops Engine - Main Scheduler & Orchestrator
整合采集器、数据库和告警系统，实现定时巡检与状态汇总。
这是整个运维控制台的核心控制塔 (Core Tower)。
"""

import os
import sys
import time
import json
import subprocess
from datetime import datetime
from db.models import OpsDatabase
from collectors.health_check import HealthChecker, health_checker
from collectors.resource_monitor import ResourceMonitor, monitor
from alerts.bark_push import check_and_send_alert


class LocalBrainOpsEngine:
    """核心引擎：统一调度和决策层"""

    def __init__(self, config_path=None):
        self.config = self._load_config(config_path)
        
        # 初始化子系统
        db_path = os.path.expanduser(self.config['database']['path'])
        self.db_engine = OpsDatabase(db_path)
        self.db_engine.init_db()  # 确保创建表结构
        
        self.health_checker = HealthChecker()
        self.resource_monitor = ResourceMonitor()
        
        print(f"[Engine] Initialized with config: {config_path}")

    def _load_config(self, config_path: str = None) -> dict:
        """加载 JSON 配置文件"""
        if not config_path:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            config_path = os.path.join(base_dir, 'config', 'ops_config.json')
            
        with open(config_path, 'r') as f:
            return json.load(f)

    def run_full_cycle(self):
        """执行一次完整的巡检循环：Ping -> SSH Check -> Gather Metrics -> Store Alerts"""
        print("\n--- [Cycle Start] Full Ops Check ---")
        
        all_nodes = []
        nodes_config = self.config.get('nodes', [])
        bots_fleet = self.config.get('bots_fleet', [])
        
        # 合并节点列表
        for n in nodes_config:
            all_nodes.append(n)
        for b in bots_fleet:
            all_nodes.append(b)
            
        processed_count = 0
        
        for node in all_nodes:
            ip = node.get('ip')
            if not ip:
                continue
                
            # Step 1: 健康度检查 (网络连通 + SSH 端口)
            try:
                status_data = self.health_checker.check_node(ip)
                
                is_online = status_data.get('ping_ok', False) and status_data.get('ssh_port_open', False)
                
                # 更新节点状态到 DB
                node.update({'is_online': is_online})
                self.db_engine.upsert_node(node)
                self.db_engine.update_node_status(ip, is_online)
                
                processed_count += 1
                
            except Exception as e:
                print(f"[Error] Failed checking {ip}: {e}")
                self.db_engine.update_node_status(ip, False)
                
        # Step 2: 收集资源水位 (CPU/Mem/Disk)
        metrics_snapshot = self.resource_monitor.collect_all_metrics(all_nodes)
        
        for ip, m in metrics_snapshot.items():
            # 存储时间序列指标用于 SwiftBar 画图
            for metric_name, value in m.items():
                if value is not None and isinstance(value, (int, float)):
                    self.db_engine.insert_metric(ip, metric_name, value, raw_json=json.dumps(m))
                    
        # Step 3: 清理旧数据并生成简报输出
        self.db_engine.cleanup_old_data(days_to_keep=7)
        
        # Step 4: 生成最终 JSON 简报供 SwiftBar 解析
        output_data = self.generate_dashboard_summary(all_nodes, metrics_snapshot)
        
        print("--- [Cycle Complete] ---\n")
        
        return output_data

    def generate_dashboard_summary(self, nodes: list, metrics: dict) -> dict:
        """生成面向 SwiftBar UI 的扁平化快照"""
        summary = {
            "timestamp": datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
            "total_nodes_checked": len(nodes),
            "nodes_online": sum(1 for n in nodes if self.db_engine.get_connection().execute(
                "SELECT 1 FROM nodes WHERE ip=? AND is_active=1", [n['ip']]).fetchone()),
            "latest_alerts": [],
            "node_details": {}
        }
        
        # 提取最新未处理告警
        recent_alerts = self.db_engine.get_recent_unack_alerts(limit=5)
        summary['latest_alerts'] = recent_alerts
        
        # 组装每个节点的详细数据
        for node in nodes:
            ip = node['ip']
            node_metrics = metrics.get(ip, {})
            
            cpu_load = node_metrics.get('cpu_load', -1)
            disk_free = node_metrics.get('disk_free_gb', -1)
            
            # 触发阈值判断逻辑
            if cpu_load > 0.90:
                check_and_send_alert(self.db_engine, ip, 'high_cpu', 
                                     f"Node {ip} CPU load average exceeded threshold ({cpu_load})", "critical")
            
            if disk_free >= 0 and disk_free < (node.get('disk_total_gb', 10) * 0.15):
                check_and_send_alert(self.db_engine, ip, 'disk_low_space', 
                                     f"Node {ip} running low on disk space ({disk_free}GB left)", "warning")
                                
            summary['node_details'][ip] = {
                "role": node.get("role"),
                "metrics": node_metrics
            }
                
        # 写入输出文件 (SwiftBar Plugin 将读取此 JSON)
        base_dir = os.path.dirname(os.path.abspath(__file__))
        output_path = os.path.join(base_dir, 'data', 'latest_dashboard.json')
        
        # 显式创建文件夹，解决 FileNotFoundError
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(summary, f, indent=2)
            
        print("[Engine] Dashboard snapshot written to data/latest_dashboard.json")
        return summary


if __name__ == '__main__':
    print("Starting LocalBrain Ops Engine...")
    
    engine = LocalBrainOpsEngine()
    
    while True:
        try:
            # 执行完整巡检周期
            result = engine.run_full_cycle()
            
            # 根据配置间隔休眠（默认 300 秒/5 分钟）
            interval = engine.config.get('engine', {}).get('update_interval_sec', 300)
            print(f"Next cycle scheduled in {interval} seconds...\n")
            time.sleep(interval)
            
        except KeyboardInterrupt:
            print("\n[Engine] Shutting down gracefully.")
            break
        except Exception as e:
            print(f"\n[FATAL] Engine loop error: {e}")
            time.sleep(10)  # 异常恢复等待
