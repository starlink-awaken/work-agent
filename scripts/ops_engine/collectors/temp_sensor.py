#!/usr/bin/env python3
"""
LocalBrain Ops Engine - Thermal Telemetry Collector
跨平台硬件温度数据采集模块 (Linux/macOS/Windows)
统一输出标准 JSON 格式供主引擎持久化存储
"""

import json
import os
import sys
from typing import Dict, Optional, List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源


class ThermalCollector:
    """硬件温度采集器 - 支持 Linux/macOS/Windows 三种平台"""

    def __init__(self, ssh_key_path: str = None):
        self.ssh_key_path = ssh_key_path or os.path.expanduser("~/.ssh/id_ed25519_um870")

    # ==================== Linux 平台采集 ====================

    def collect_linux_temps(self, host_ip: str) -> Dict[str, float]:
        """采集 Linux 节点温度 (PVE & Bot-Pool)。
        优先直读 hwmon：fleet 节点均未装 lm-sensors，sensors 路径必然失败；
        hwmon 无读数时再试 lm-sensors（若日后安装，命名更友好）。"""
        temps = self._collect_linux_sysfs(host_ip)
        if temps:
            return temps

        cmd = [
            'ssh', '-o', 'StrictHostKeyChecking=no',
            '-i', self.ssh_key_path, f'root@{host_ip}',
            "sensors --json 2>/dev/null | python3 -c \"import sys,json; d=json.load(sys.stdin); result={}; [result.update({k.split()[0].rstrip(':'):v[0]['value'] if isinstance(v,list) and len(v)>0 else v}) for k,v in d.items() if any(x in k.lower() for x in ['core','tctl','tdie','package','thermal_zone'])]; print(json.dumps(result, indent=2))\""
        ]

        try:
            result = _br.run_compat(cmd, capture_output=True, text=True, timeout=8)

            if result.returncode == 0 and result.stdout.strip():
                temps_json = json.loads(result.stdout.strip())
                return {f"temp_{k}": v for k, v in temps_json.items() if isinstance(v, (int, float)) and v > -20}
        except Exception as e:
            print(f"[Thermal] Error collecting linux temps for {host_ip}: {e}")
        return {}

    def _collect_linux_sysfs(self, host_ip: str) -> Dict[str, float]:
        """备用方案: 直读 /sys/class/hwmon（Linux 内核真实温度源，k10temp/coretemp/nvme 等）。
        lm-sensors 本身就是读 hwmon；这里用纯 POSIX shell + 整数运算，不依赖 awk/bc。"""
        # 单次 SSH 内完成遍历；温度毫摄氏度 → 度（保留 1 位小数）
        remote_cmd = (
            "for h in /sys/class/hwmon/hwmon*; do "
            "[ -e \"$h/name\" ] || continue; "
            "n=$(cat \"$h/name\" 2>/dev/null); [ -n \"$n\" ] || continue; "
            "for t in \"$h\"/temp*_input; do "
            "[ -e \"$t\" ] || continue; "
            "b=${t##*/}; b=${b%_input}; "
            "l=$(tr ' ' '_' < \"$h/${b}_label\" 2>/dev/null); "
            "v=$(cat \"$t\" 2>/dev/null); "
            "case \"$v\" in ''|*[!0-9]*) continue;; esac; "  # 仅收非负整数读数
            "printf '%s_%s:%s.%s\\n' \"$n\" \"${l:-$b}\" \"$((v/1000))\" \"$(((v%1000)/100))\"; "
            "done; done"
        )
        cmd = [
            'ssh', '-o', 'StrictHostKeyChecking=no',
            '-i', self.ssh_key_path, f'root@{host_ip}',
            remote_cmd
        ]

        try:
            result = _br.run_compat(cmd, capture_output=True, text=True, timeout=6)
            temps = {}
            for line in result.stdout.strip().splitlines():
                if ':' not in line:
                    continue
                name, _, temp = line.partition(':')
                try:
                    value = float(temp)
                except ValueError:
                    continue
                if value > -20:
                    temps[f"hwmon_{name}"] = value
            return temps
        except Exception:
            pass
        return {}

    # ==================== macOS 平台采集 ====================

    def collect_macos_temps(self, host_ip: str) -> Dict[str, float]:
        """采集 macOS (MBP/Mac mini) 温度。
        现状：`pmset -g therm` 只输出散热压力（CPU speed limit），不含温度数值；
        真实温度需节点上以 root 跑 `powermetrics` 或安装 osx-cpu-temp 等第三方工具，
        当前 fleet 未部署。在拿到真实数据源之前不做无依据的解析，直接返回空。"""
        return {}

    # ==================== Windows 平台采集 ====================

    def collect_windows_temps(self, host_ip: str) -> Dict[str, float]:
        """采集 Windows (Y7000P) GPU + CPU 温度"""
        cmd = [
            'ssh', '-o', 'StrictHostKeyChecking=no',
            '-i', self.ssh_key_path, f'root@{host_ip}',
            "powershell.exe -Command \"nvidia-smi --query-gpu=temperature.gpu,name --format=csv,noheader,nounits\""
        ]
        
        try:
            result = _br.run_compat(cmd, capture_output=True, text=True, timeout=8)
            temps = {}
            if result.returncode == 0 and result.stdout.strip():
                lines = result.stdout.strip().split('\n')
                for line in lines:
                    parts = [p.strip() for p in line.split(',')]
                    if len(parts) >= 2:
                        try:
                            gpu_name = parts[1].split(':')[0] if ':' in parts[1] else "GPU0"
                            temps[f"wsl_gpu_{gpu_name}_temp"] = float(parts[0])
                        except ValueError:
                            pass
            # 尝试获取 CPU 温度 (如果安装了 Open Hardware Monitor)
                cmd_cpu = ['ssh', '-o', 'StrictHostKeyChecking=no', '-i', self.ssh_key_path, f'root@{host_ip}', 
                           "wmic cpu get currentload,cputemperature /format:list 2>/dev/null"]
                result_cpu = _br.run_compat(cmd_cpu, capture_output=True, text=True, timeout=6)
                if result_cpu.returncode == 0:
                    for line in result_cpu.stdout.split('\n'):
                        if 'CurrentTemperature' in line:
                            val = line.split(':')[1].strip()
                            try:
                                # WMI CurrentTemperature 单位是 0.1 K（如 3010 = 27.9°C）
                                temps['wsl_cpu_temp'] = round(float(val) / 10 - 273.15, 1)
                            except ValueError:
                                pass
            return temps
        except Exception as e:
            print(f"[Thermal] Error collecting windows temps for {host_ip}: {e}")
            return {}

    # ==================== 统一调度层 ====================

    def detect_os_type(self, host_ip: str) -> str:
        """检测远程节点操作系统类型"""
        cmd = ['ssh', '-o', 'StrictHostKeyChecking=no', '-i', self.ssh_key_path, 
               f'root@{host_ip}', 'uname -a']
        
        try:
            result = _br.run_compat(cmd, capture_output=True, text=True, timeout=5)
            uname = result.stdout.lower()
            
            if 'linux' in uname:
                return 'linux'
            elif 'darwin' in uname:
                return 'macos'
            elif 'windows' in uname or 'win32' in uname:
                return 'windows'
            return 'unknown'
        except Exception:
            return 'unknown'

    def collect_all_nodes(self, nodes: list) -> Dict[str, Dict[str, float]]:
        """收集所有节点的温度数据"""
        results = {}
        
        for node in nodes:
            ip = node.get('ip')
            if not ip:
                continue

            # 配置里已标明 Linux 的节点免探测，省一次 SSH
            os_hint = f"{node.get('os_version') or ''} {node.get('type') or ''}".lower()
            if 'debian' in os_hint or 'linux' in os_hint or 'pve' in os_hint:
                os_type = 'linux'
            else:
                os_type = self.detect_os_type(ip)
            
            try:
                if os_type == 'linux':
                    temps = self.collect_linux_temps(ip)
                elif os_type == 'macos':
                    temps = self.collect_macos_temps(ip)
                elif os_type == 'windows':
                    temps = self.collect_windows_temps(ip)
                else:
                    temps = {}
                    
                if temps:
                    results[ip] = temps
                    
            except Exception as e:
                print(f"[Thermal] Failed to collect temps from {ip}: {e}")
                results[ip] = {'error': str(e)[:50]}
                
        return results


# 全局实例
thermal_collector = ThermalCollector()
