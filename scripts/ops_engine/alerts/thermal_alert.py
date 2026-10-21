#!/usr/bin/env python3
"""
LocalBrain Ops Engine - Thermal Alert Manager
基于温度数据的告警管理器 (集成到 OpsEngine 核心中)
当检测到异常高温时触发 Bark 推送
"""

import os
import json
from datetime import datetime


class ThermalAlertManager:
    """硬件温度异常检测与告警处理"""

    # 默认阈值配置 (可根据节点类型覆盖)
    DEFAULT_THRESHOLDS = {
        'server': {'warning': 80, 'critical': 90},  # PVE/服务器级别
        'workstation': {'warning': 75, 'critical': 85},  # Y7000P工作站级别
        'mini': {'warning': 70, 'critical': 80}  # Mac mini 级别
    }

    def __init__(self, engine=None):
        self.engine = engine
        self.active_alerts = {}  # 活跃告警缓存 (ip -> {temp, timestamp, status})

    def set_threshold(self, node_ip, warning_temp, critical_temp):
        """为特定节点设置个性化温度阈值"""
        if not hasattr(self, 'custom_thresholds'):
            self.custom_thresholds = {}
        self.custom_thresholds[node_ip] = {
            'warning': warning_temp,
            'critical': critical_temp
        }

    def check_temperature(self, node_ip, sensor_name, temp_value, node_type='server'):
        """检查某个传感器的温度是否超限"""
        thresholds = self.custom_thresholds.get(node_ip, {})
        
        warning_temp = thresholds.get('warning', self.DEFAULT_THRESHOLDS.get(node_type, {}).get('warning', 80))
        critical_temp = thresholds.get('critical', self.DEFAULT_THRESHOLDS.get(node_type, {}).get('critical', 90))

        severity = None
        message = ""

        if temp_value > critical_temp:
            severity = "critical"
            message = f"Node {node_ip} Sensor '{sensor_name}' temperature exceeded CRITICAL threshold: {temp_value}°C > {critical_temp}°C"
        elif temp_value > warning_temp:
            severity = "warning"
            message = f"Node {node_ip} Sensor '{sensor_name}' temperature exceeded WARNING threshold: {temp_value}°C > {warning_temp}°C"

        return severity, message

    def process_thermal_data(self, thermal_results, nodes_data):
        """处理所有采集到的温度数据并生成告警"""
        alerts = []
        
        for node in nodes_data:
            ip = node.get('ip')
            node_type = node.get('type', 'server')
            
            if ip in thermal_results and isinstance(thermal_results[ip], dict):
                for sensor_name, temp_value in thermal_results[ip].items():
                    if isinstance(temp_value, (int, float)) and temp_value > -20:
                        severity, message = self.check_temperature(ip, sensor_name, temp_value, node_type)
                        
                        if severity:
                            alert_info = {
                                'node_ip': ip,
                                'severity': severity,
                                'sensor_name': sensor_name,
                                'temperature_c': temp_value,
                                'message': message,
                                'timestamp': datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
                            }
                            
                            alerts.append(alert_info)
                            
                            # 写入数据库记录历史异常
                            try:
                                # models.py 实际提供的是 create_alert（带 cooldown 防抖）
                                self.engine.db_engine.create_alert(
                                    node_ip=ip,
                                    severity=severity,
                                    alert_type='thermal_high_temp',
                                    message=f"{sensor_name}: {temp_value}°C"
                                )
                            except Exception as e:
                                print(f"[ThermalAlert] Failed to log alert: {e}")

        return alerts
