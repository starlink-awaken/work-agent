#!/usr/bin/env python3
"""
LocalBrain Ops Engine - Main Scheduler & Orchestrator
整合采集器、数据库和告警系统，实现定时巡检与状态汇总。
这是整个运维控制台的核心控制塔 (Core Tower)。

约定：
  - 代码根 = 本仓库 scripts/ops_engine/；状态根 = config.state.dir（默认 ~/.localbrain/ops）
  - 巡检结果只写状态根，不写代码根（代码根受 Git 管理，运行产物不入库）
  - 支持 --once 单次巡检，供 SwiftBar 插件与人工核验调用
"""

import os
import sys
import time
import json
import argparse
from datetime import datetime
from db.models import OpsDatabase
from collectors.health_check import HealthChecker
from collectors.resource_monitor import ResourceMonitor
from alerts.bark_push import check_and_send_alert


class LocalBrainOpsEngine:
    """核心引擎：统一调度和决策层"""

    def __init__(self, config_path=None, state_dir=None):
        self.config = self._load_config(config_path)

        # 状态根：DB 与 dashboard 快照的落点，与代码根物理隔离
        self.state_dir = os.path.expanduser(
            state_dir or self.config.get('state', {}).get('dir', '~/.localbrain/ops')
        )
        os.makedirs(self.state_dir, exist_ok=True)

        db_path = os.path.join(self.state_dir, 'ops.db')
        self.db_engine = OpsDatabase(db_path)
        self.db_engine.init_db()  # 确保创建表结构

        self.health_checker = HealthChecker()
        self.resource_monitor = ResourceMonitor()

        print(f"[Engine] Initialized. state_dir={self.state_dir}", flush=True)

    def _load_config(self, config_path: str = None) -> dict:
        """加载 JSON 配置文件"""
        if not config_path:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            config_path = os.path.join(base_dir, 'config', 'ops_config.json')

        with open(config_path, 'r') as f:
            return json.load(f)

    def run_full_cycle(self):
        """执行一次完整的巡检循环：健康检查 -> 资源采集 -> 告警 -> 快照"""
        print("\n--- [Cycle Start] Full Ops Check ---", flush=True)

        all_nodes = []
        for n in self.config.get('nodes', []):
            all_nodes.append(n)
        for b in self.config.get('bots_fleet', []):
            all_nodes.append(b)

        online_count = 0

        for node in all_nodes:
            ip = node.get('ip')
            if not ip:
                continue

            try:
                status_data = self.health_checker.check_node(ip)
                is_online = bool(status_data.get('ping_ok')) and bool(status_data.get('ssh_port_open'))
                node.update({'is_online': is_online})
                if is_online:
                    online_count += 1

                # 登记静态档案 + 在线态
                self.db_engine.upsert_node(node)
                self.db_engine.update_node_status(ip, is_online)

            except Exception as e:
                print(f"[Error] Failed checking {ip}: {e}", flush=True)
                self.db_engine.update_node_status(ip, False)

        # 资源水位采集
        metrics_snapshot = self.resource_monitor.collect_all_metrics(all_nodes)

        for ip, m in metrics_snapshot.items():
            for metric_name, value in m.items():
                if isinstance(value, (int, float)):
                    self.db_engine.insert_metric(ip, metric_name, value, raw_json=json.dumps(m))
            # 回填磁盘总量基线，供磁盘水位阈值使用
            if m.get('disk_total_gb') is not None:
                self.db_engine.update_node_capacity(ip, m['disk_total_gb'])

        # 清理旧数据
        self.db_engine.cleanup_old_data(days_to_keep=7)

        # 生成快照
        output_data = self.generate_dashboard_summary(all_nodes, metrics_snapshot)

        print("--- [Cycle Complete] ---", flush=True)
        return output_data

    def generate_dashboard_summary(self, nodes: list, metrics: dict) -> dict:
        """生成面向 SwiftBar UI 的扁平化快照"""
        thresholds = self.config.get('monitoring_thresholds', {})
        alert_cfg = self.config.get('alerts', {})
        bark_base_url = alert_cfg.get('bark_base_url', '') or os.getenv('BARK_BASE_URL', '')
        cooldown = int(alert_cfg.get('cooldown_seconds', 600))

        summary = {
            "timestamp": datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
            "total_nodes_checked": len(nodes),
            "nodes_online": self.db_engine.count_online_nodes(),
            "latest_alerts": [],
            "node_details": {}
        }

        # 提取最新未处理告警
        summary['latest_alerts'] = self.db_engine.get_recent_unack_alerts(limit=5)

        for node in nodes:
            ip = node['ip']
            node_metrics = metrics.get(ip, {})

            cpu_load = node_metrics.get('cpu_load')
            mem_pct = node_metrics.get('mem_usage_pct')
            disk_free = node_metrics.get('disk_free_gb')
            disk_total = node_metrics.get('disk_total_gb')

            # —— 阈值判断 ——
            # cpu_load 是 load average，按核数归一后再比阈值
            cores = node.get('cpu_cores') or 0
            cpu_ratio = None
            if cpu_load is not None and cpu_load >= 0 and cores:
                cpu_ratio = cpu_load / cores
                if cpu_ratio > float(thresholds.get('cpu_load_critical', 0.9)):
                    check_and_send_alert(
                        self.db_engine, ip, 'high_cpu',
                        f"Node {ip} 每核负载 {cpu_ratio:.2f} 超过阈值 "
                        f"{thresholds.get('cpu_load_critical', 0.9)}（load={cpu_load}, cores={cores}）",
                        "critical", bark_base_url, cooldown
                    )

            # 磁盘使用率 = (总量 - 可用) / 总量
            if disk_free is not None and disk_total:
                used_pct = (disk_total - disk_free) / disk_total * 100
                crit = float(thresholds.get('disk_usage_critical_pct', 85))
                warn = float(thresholds.get('disk_usage_warning_pct', 75))
                if used_pct > crit:
                    check_and_send_alert(
                        self.db_engine, ip, 'disk_critical',
                        f"Node {ip} 磁盘使用率 {used_pct:.1f}% 超过临界 {crit}%",
                        "critical", bark_base_url, cooldown
                    )
                elif used_pct > warn:
                    check_and_send_alert(
                        self.db_engine, ip, 'disk_warning',
                        f"Node {ip} 磁盘使用率 {used_pct:.1f}% 超过预警 {warn}%",
                        "warning", bark_base_url, cooldown
                    )

            if mem_pct is not None and mem_pct > 95:
                check_and_send_alert(
                    self.db_engine, ip, 'high_memory',
                    f"Node {ip} 内存使用率 {mem_pct:.1f}%",
                    "warning", bark_base_url, cooldown
                )

            summary['node_details'][ip] = {
                "role": node.get("role"),
                "hostname": node.get("hostname"),
                "is_online": bool(node.get("is_online")),
                "metrics": {
                    "cpu_load": cpu_load,
                    "cpu_ratio": round(cpu_ratio, 3) if cpu_ratio is not None else None,
                    "mem_usage_pct": mem_pct,
                    "disk_free_gb": disk_free,
                    "disk_total_gb": disk_total,
                }
            }

        # 写入状态根下的快照（SwiftBar 插件读取此文件）
        output_path = os.path.join(self.state_dir, 'latest_dashboard.json')
        with open(output_path, 'w') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

        print(f"[Engine] Dashboard snapshot written to {output_path}", flush=True)
        return summary


def main():
    parser = argparse.ArgumentParser(description='LocalBrain Ops Engine')
    parser.add_argument('--once', action='store_true',
                        help='只跑一个巡检周期后退出（供 SwiftBar 插件与人工核验使用）')
    parser.add_argument('--config', default=None, help='指定配置文件路径')
    args = parser.parse_args()

    engine = LocalBrainOpsEngine(config_path=args.config)

    if args.once:
        engine.run_full_cycle()
        return 0

    while True:
        try:
            engine.run_full_cycle()

            interval = engine.config.get('engine', {}).get('update_interval_sec', 300)
            print(f"Next cycle scheduled in {interval} seconds...", flush=True)
            time.sleep(interval)

        except KeyboardInterrupt:
            print("\n[Engine] Shutting down gracefully.", flush=True)
            break
        except Exception as e:
            print(f"\n[FATAL] Engine loop error: {e}", flush=True)
            time.sleep(10)  # 异常恢复等待


if __name__ == '__main__':
    sys.exit(main())
