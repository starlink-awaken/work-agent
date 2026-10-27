#!/usr/bin/env python3
"""
LocalBrain Ops Engine - Resource Monitor Collector
通过 SSH 远程获取各节点 CPU/内存/磁盘使用率并返回结构化数据

约定：
  - 一次 SSH 取回三项指标，避免每节点三次连接
  - 远端 awk 程序一律用单引号包裹，$N 不被远端 shell 当作变量展开
  - 取不到数据时返回 None（表示未知），不用 -1 冒充真实读数
"""

import json
import os
import shutil
import sys
from typing import Dict, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源


# 远端命令：逐行输出 load / mem / disk
#  - load : "0.05, 0.10, 0.08"
#  - mem  : "used_kb total_kb"（free -m 输出的是 MiB，这里只取比值，结果同为百分比）
#  - disk : "avail_kb total_kb"（df -Pm 输出 POSIX 1K 块）
REMOTE_METRICS_CMD = (
    "cut -d' ' -f1-3 /proc/loadavg ; "
    "awk '/^MemTotal:/ {t=$2} /^MemAvailable:/ {a=$2} END {print t-a, t}' /proc/meminfo ; "
    "df -Pk / | awk 'NR==2 {print $4, $2}'"
)


class ResourceMonitor:
    """资源水位采集模块 (CPU, RAM, Disk)"""

    def __init__(self, ssh_key_path: str = None):
        self.ssh_key_path = ssh_key_path or os.path.expanduser("~/.ssh/id_ed25519_um870")
        # launchd 的 PATH 不含 /usr/bin 之外的所有系统目录，且 PATH 可被外部改写
        self.ssh_bin = shutil.which('ssh') or '/usr/bin/ssh'

    def _ssh(self, host_ip: str, remote_cmd: str, timeout: int = 10) -> Optional[str]:
        """执行一次远端命令；失败返回 None，并把失败原因打进日志（静默失败不可查）"""
        cmd = [
            self.ssh_bin,
            '-o', 'StrictHostKeyChecking=no',
            '-o', 'BatchMode=yes',
            '-o', 'ConnectTimeout=5',
            '-i', self.ssh_key_path,
            f'root@{host_ip}',
            remote_cmd,
        ]
        try:
            result = _br.run_compat(cmd, capture_output=True, text=True, timeout=timeout)
            if result.returncode != 0:
                err = (result.stderr or '').strip().replace('\n', ' ')[:200]
                print(f"[Resource] SSH failed {host_ip} rc={result.returncode}: {err}", flush=True)
                return None
            return result.stdout
        except Exception as e:
            print(f"[Resource] SSH error {host_ip}: {type(e).__name__}: {e}", flush=True)
            return None

    @staticmethod
    def _to_float(value) -> Optional[float]:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def collect_metrics(self, host_ip: str) -> Dict[str, Optional[float]]:
        """一次 SSH 取回该节点的 cpu_load / mem_usage_pct / disk_free_gb / disk_total_gb"""
        out = self._ssh(host_ip, REMOTE_METRICS_CMD)
        metrics = {
            'cpu_load': None,
            'mem_usage_pct': None,
            'disk_free_gb': None,
            'disk_total_gb': None,
        }
        if not out:
            return metrics

        lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
        if len(lines) < 3:
            return metrics

        # 1) load average：取 1 分钟值
        load_parts = [p.strip() for p in lines[0].replace(',', ' ').split() if p.strip()]
        if load_parts:
            metrics['cpu_load'] = self._to_float(load_parts[0])

        # 2) 内存使用百分比
        mem_parts = lines[1].split()
        if len(mem_parts) >= 2:
            used = self._to_float(mem_parts[0])
            total = self._to_float(mem_parts[1])
            if used is not None and total:
                metrics['mem_usage_pct'] = round(used / total * 100, 2)

        # 3) 磁盘：df -Pm 给出 1K 块，除以 1024*1024 得 GB
        disk_parts = lines[2].split()
        if len(disk_parts) >= 2:
            avail_kb = self._to_float(disk_parts[0])
            total_kb = self._to_float(disk_parts[1])
            if avail_kb is not None:
                metrics['disk_free_gb'] = round(avail_kb / 1024 / 1024, 2)
            if total_kb is not None:
                metrics['disk_total_gb'] = round(total_kb / 1024 / 1024, 2)

        return metrics

    def get_cpu_load_avg(self, host_ip: str) -> Optional[float]:
        return self.collect_metrics(host_ip)['cpu_load']

    def get_memory_usage_pct(self, host_ip: str) -> Optional[float]:
        return self.collect_metrics(host_ip)['mem_usage_pct']

    def get_disk_free_gb(self, host_ip: str) -> Optional[float]:
        return self.collect_metrics(host_ip)['disk_free_gb']

    def collect_all_metrics(self, nodes: list) -> Dict[str, dict]:
        """收集指定 IP 列表中所有节点的完整指标"""
        results = {}
        for node in nodes:
            ip = node.get('ip')
            if not ip:
                continue
            metrics = self.collect_metrics(ip)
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
