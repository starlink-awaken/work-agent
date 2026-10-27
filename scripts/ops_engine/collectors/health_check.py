#!/usr/bin/env python3
"""
LocalBrain Ops Engine - Collector Layer
负责从远程节点/本机提取指标并生成标准 JSON 数据
"""

import subprocess
import json
import os
import sys
from datetime import datetime
from typing import Dict, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源


class HealthChecker:
    """网络和服务健康度检查模块"""

    def __init__(self, ssh_key_path: str = None):
        self.ssh_key_path = ssh_key_path or os.path.expanduser("~/.ssh/id_ed25519_um870")
        # 探针脚本用绝对路径定位：launchd 的 CWD 是 /，相对路径一律找不到
        self.probe_script = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'scripts', 'node_health.sh'
        )

    def check_node(self, ip: str) -> Dict:
        """执行一次完整节点健康检查并返回结果字典"""
        if not os.path.isfile(self.probe_script):
            return {
                "ip": ip,
                "ping_ok": False,
                "ssh_port_open": False,
                "status": "error",
                "error": f"probe script missing: {self.probe_script}"
            }

        # 显式经 bash 调用：不依赖脚本自身的可执行位，也避免 shell 字符串插值
        cmd = ['bash', self.probe_script, ip, self.ssh_key_path]

        try:
            result = _br.run_compat(
                cmd, capture_output=True, text=True, timeout=20
            )

            stdout = (result.stdout or '').strip()
            if result.returncode == 0 and stdout:
                # 探针契约：stdout 只出一行 JSON
                output_json = json.loads(stdout.splitlines()[-1])
                output_json['checked_at'] = datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
                return output_json

            return {
                "ip": ip,
                "ping_ok": False,
                "ssh_port_open": False,
                "status": "error",
                "error": (result.stderr or 'probe failed').strip()[:200]
            }

        except subprocess.TimeoutExpired:
            return {"ip": ip, "status": "timeout", "error": "check timed out"}
        except (json.JSONDecodeError, ValueError) as e:
            return {"ip": ip, "status": "error", "error": f"bad probe output: {e}"}
        except Exception as e:
            return {"ip": ip, "status": "error", "error": str(e)}

    def is_node_alive(self, ip: str, timeout_sec: int = 3) -> bool:
        """简化版：仅判断是否存活（Ping + TCP 探测）"""
        try:
            # ⚠⚠⚥⚠▣ **⚠ `Popen.communicate(timeout=)` 是【同一个陷阱】**
            #   ⚠ **POSIX 上超时后它调 `self.wait()`（无限等）**
            #   ⇒ ⇒ ⚠ **⇒ 一律走共享实现那个「杀完就走、放弃回收」的形状**
            proc_ping = _br.run_compat(['ping', '-c', '1', '-W', '2', ip],
                                       timeout=timeout_sec + 2)

            
            is_ping_ok = (proc_ping.returncode == 0)
            
            if not is_ping_ok:
                return False
                
            # 如果 Ping 成功，进一步探测 SSH 端口
            proc_nc = _br.run_compat(['nc', '-z', '-w', '2', ip, '22'],
                                     timeout=timeout_sec)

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
