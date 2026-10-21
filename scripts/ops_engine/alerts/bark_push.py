#!/usr/bin/env python3
"""
LocalBrain Ops Engine - Alert Pusher Module (Bark for iOS)
将检测到的异常推送到手机应用 Bark（支持 webhook, pushover 等）
"""

import requests
import json
import os
from typing import Optional


class BarkNotifier:
    """iOS Bark 消息推送封装类"""

    def __init__(self, base_url: str = None):
        self.base_url = base_url or os.getenv("BARK_BASE_URL", "")
        
        # 如果没有配置 URL，仅记录日志不实际发送
        if not self.base_url:
            print("[Alert] Bark URL not configured. Skipping push notifications.")

    def send_alert(self, title: str, content: str, severity: str = "warning"):
        """向用户设备推送一条告警消息"""
        if not self.base_url:
            return False
            
        # 根据严重程度选择不同的声音/图标
        icon_map = {
            'info': 'info.solid',
            'warning': 'exclamationmark.triangle.fill',
            'critical': 'bell.fill'
        }
        
        payload = {
            'title': f"[{severity.upper()}] LocalBrain Ops",
            'body': content,
            'icon': icon_map.get(severity, 'info.solid'),
            'group': 'localbrain-ops-alerts',
            'level': 'active'  # active / timeSensitive / passive
        }
        
        url = f"{self.base_url}/{title}/{content.replace(' ', '%20')}"
        
        try:
            response = requests.post(url, json=payload, timeout=10)
            if response.status_code == 200:
                print(f"[Alert] Pushed successfully: {title}")
                return True
            else:
                print(f"[Alert] Push failed: {response.status_code} - {response.text[:100]}")
                return False
                
        except Exception as e:
            print(f"[Alert] Push exception: {e}")
            return False


# ==================== 高级封装 ====================

def check_and_send_alert(db_engine, node_ip: str, alert_type: str, message: str, severity: str = "warning"):
    """
    通用函数：记录到数据库 + 触发 Bark 推送
    包含防抖机制 (cooldown)
    """
    alert_id = db_engine.create_alert(node_ip, severity, alert_type, message)
    
    if alert_id > 0:  # 成功创建未处理的新告警
        engine_config = {'alerts': {'bark_base_url': ''}}  # Placeholder
        
        notifier = BarkNotifier(engine_config['alerts']['bark_base_url'])
        result = notifier.send_alert(
            title=f"Node {node_ip}", 
            content=message,
            severity=severity
        )
        
        return result != False  # 推送成功视为无错
    else:
        print(f"[Alert] Cooldown prevented duplicate alert for {node_ip} ({alert_type})")
        return False


if __name__ == '__main__':
    # 测试代码（需先配置 Bark URL）
    test = BarkNotifier()
    test.send_alert("Test Ops Engine", "This is a sample alert message.")
