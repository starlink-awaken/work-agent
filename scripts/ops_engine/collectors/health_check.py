#!/usr/bin/env python3
"""
LocalBrain Ops Engine - Collector Layer
负责从远程节点/本机提取指标并生成标准 JSON 数据
"""

import subprocess
import json
import os
from typing import Dict, Optional


class HealthChecker:
    """网络和服务健康度检查模块"""

    def __init__(self, ssh_key_path: str = None):
        self.ssh_key_path = ssh_key_path or os.path.expanduser("~/.ssh/id_ed25519_um870")

    def check_node(self, ip: str) -> Dict:
        """执行一次完整节点健康检查并返回结果字典"""
        cmd = [
            'bash', '-c', 
            f'scripts/node_health.sh {ip} {self.ssh_key_path}'
        ]
        
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=15
            )
            
            if result.returncode == 0 and result.stdout.strip():
                output_json = json.loads(result.stdout.strip())
                output_json['checked_at'] = None  # Will be filled by caller
                
                return output_json
            else:
                return {
                    "ip": ip,
                    "ping_ok": False,
                    "ssh_port_open": False,
                    "status": "offline",
                    "error": "Script failed"
                }
                
        except subprocess.TimeoutExpired:
            return {"ip": ip, "status": "timeout", "error": "Check timed out"}
        except Exception as e:
            return {"ip": ip, "status": "error", "message": str(e)}

    def is_node_alive(self, ip: str, timeout_sec: int = 3) -> bool:
        """简化版：仅判断是否存活（Ping + TCP 探测）"""
        try:
            proc_ping = subprocess.Popen(['ping', '-c', '1', '-W', '2', ip], 
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            _, _ = proc_ping.communicate(timeout=timeout_sec+2)
            
            is_ping_ok = (proc_ping.returncode == 0)
            
            if not is_ping_ok:
                return False
                
            # 如果 Ping 成功，进一步探测 SSH 端口
            proc_nc = subprocess.Popen(['nc', '-z', '-w', '2', ip, '22'],
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            _, _ = proc_nc.communicate(timeout=timeout_sec)
            is_ssh_open = (proc_nc.returncode == 0)
            
            return is_ssh_open
            
        except Exception:
            return False


# 实例化一个全局可用的检测器
health_checker = HealthChecker()


if __name__ == '__main__':
    import sys
    target_ip = sys.argv[1] if len(sys.argv) > 1 else "192.168.77.10"
    print(json.dumps(health_checker.check_node(target_ip), indent=2))
