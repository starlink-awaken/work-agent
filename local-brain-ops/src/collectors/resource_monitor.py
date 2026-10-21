#!/usr/bin/env python3
"""
LocalBrain Ops Engine - Resource Monitor Collector
通过 SSH 远程获取各节点 CPU/内存/磁盘使用率并返回结构化数据
"""

import subprocess
import json
from typing import Dict


class ResourceMonitor:
    """资源水位采集模块 (CPU, RAM, Disk)"""

    def __init__(self, ssh_key_path: str = None):
        self.ssh_key_path = ssh_key_path or "~/.ssh/id_ed25519_um870"

    def get_cpu_load_avg(self, host_ip: str) -> float:
        """通过 uptime 命令提取 1 分钟平均负载"""
        cmd = ['ssh', '-o', 'StrictHostKeyChecking=no', 
               '-i', self.ssh_key_path, f'root@{host_ip}', 
               'uptime | head -1']
               
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=6)
            if result.returncode != 0:
                return -1.0
                
            # uptime 输出类似 "14:23:45 up 2 days, load average: 0.05, 0.10, 0.08"
            parts = result.stdout.strip().split(',')
            if len(parts) >= 3 and 'load' in parts[-3]:
                value = float(parts[-1].strip())
                return round(value, 2)
                
            return -1.0
            
        except Exception as e:
            print(f"[Resource] Error getting CPU for {host_ip}: {e}")
            return -1.0

    def get_memory_usage_pct(self, host_ip: str) -> float:
        """获取内存使用百分比"""
        cmd = ['ssh', '-o', 'StrictHostKeyChecking=no', 
               '-i', self.ssh_key_path, f'root@{host_ip}', 
               'free | grep Mem | awk "{print \$3/\$2*100}"']
               
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=6)
            if result.returncode == 0 and result.stdout.strip():
                return round(float(result.stdout.strip()), 2)
            return -1.0
            
        except Exception:
            return -1.0

    def get_disk_free_gb(self, host_ip: str) -> float:
        """获取根目录可用空间 (GB)"""
        cmd = ['ssh', '-o', 'StrictHostKeyChecking=no', 
               '-i', self.ssh_key_path, f'root@{host_ip}', 
               'df -BG / | tail -1 | awk "{print $(NF-1)}"']
               
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=6)
            if result.returncode == 0 and result.stdout.strip():
                val = int(result.stdout.strip().replace('G', ''))
                return float(val)
            return -1.0
            
        except Exception:
            return -1.0

    def collect_all_metrics(self, nodes: list) -> Dict[str, dict]:
        """收集指定 IP 列表中所有节点的完整指标"""
        results = {}
        
        for node in nodes:
            ip = node.get('ip')
            if not ip:
                continue
                
            metrics = {
                'cpu_load': self.get_cpu_load_avg(ip),
                'mem_usage_pct': self.get_memory_usage_pct(ip),
                'disk_free_gb': self.get_disk_free_gb(ip)
            }
            
            results[ip] = metrics
            print(f"[Resource] Metrics collected for {ip}: {metrics}")
            
        return results


# 实例化全局监控对象
monitor = ResourceMonitor()


if __name__ == '__main__':
    sample_nodes = [
        {"ip": "192.168.77.10"},
        {"ip": "192.168.77.11"}
    ]
    
    data = monitor.collect_all_metrics(sample_nodes)
    print(json.dumps(data, indent=2))
