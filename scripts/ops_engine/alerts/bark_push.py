#!/usr/bin/env python3
"""
LocalBrain Ops Engine - Alert Pusher Module (Bark for iOS)
将检测到的异常推送到手机应用 Bark（支持 webhook, pushover 等）

只用标准库：系统自带 /usr/bin/python3 没有 requests，
且 Homebrew 的 python3 在 launchd 下会被 macOS 本地网络隐私拦掉（EHOSTUNREACH）。
"""

import json
import os
import urllib.request
import urllib.error
from typing import Optional


class BarkNotifier:
    """iOS Bark 消息推送封装类"""

    def __init__(self, base_url: str = None):
        self.base_url = base_url or os.getenv("BARK_BASE_URL", "") or self._read_secret_file()

        # 如果没有配置 URL，仅记录日志不实际发送
        if not self.base_url:
            print("[Alert] Bark URL not configured. Skipping push notifications.")

    @staticmethod
    def _read_secret_file() -> str:
        """读取项目既有的 Bark 凭据文件（与 scripts/push_alert.sh 同源）。

        凭据只在本机读取，不落盘到配置、不打印内容。
        查找顺序：仓库 .secrets/push-url → ~/.localbrain/secrets/push-url
        """
        candidates = [
            os.path.expanduser("~/Project/work-agent/.secrets/push-url"),
            os.path.expanduser("~/.localbrain/secrets/push-url"),
        ]
        for path in candidates:
            try:
                if os.path.isfile(path):
                    with open(path, 'r') as f:
                        value = f.readline().strip()
                    if value:
                        return value
            except OSError:
                continue
        return ""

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
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode('utf-8'),
                headers={'Content-Type': 'application/json'},
                method='POST',
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                if resp.status == 200:
                    print(f"[Alert] Pushed successfully: {title}")
                    return True
                print(f"[Alert] Push failed: {resp.status}")
                return False

        except urllib.error.HTTPError as e:
            print(f"[Alert] Push failed: {e.code} - {str(e.read()[:100], 'utf-8', 'ignore')}")
            return False
        except Exception as e:
            print(f"[Alert] Push exception: {e}")
            return False


# ==================== 高级封装 ====================

def check_and_send_alert(db_engine, node_ip: str, alert_type: str, message: str,
                         severity: str = "warning", bark_base_url: str = "",
                         cooldown_sec: int = 600):
    """
    通用函数：记录到数据库 + 触发 Bark 推送
    包含防抖机制 (cooldown)

    bark_base_url 由调用方从引擎配置传入；此前这里写死为空占位，
    导致即使配置了 Bark 地址也永远不会真正推送。
    """
    alert_id = db_engine.create_alert(node_ip, severity, alert_type, message, cooldown_sec)

    if alert_id > 0:  # 成功创建未处理的新告警
        notifier = BarkNotifier(bark_base_url)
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
