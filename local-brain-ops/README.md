# 🏠 LocalBrain Ops Engine - 统一运维控制台 v0.1

> 本地智慧大脑基础设施全景可视化与管理中枢

## 📌 项目简介

这是一个为 **UM870 Proxmox VE + Mac mini Bot 集群** 量身打造的轻量级运维监控引擎。它将散落在各个节点的 Bash 探针、告警规则和 SSH 管理流程封装成统一的 Python 后端服务，并通过 SwiftBar 插件在前端提供直观的可点击式 macOS 菜单栏视图。

### ✅ 已集成的原生资产
- `scripts/node_health.sh` (Ping/SSH TCP 探测层)
- `scripts/bot-init.sh` (标准化装机与加固层)
- `.secrets/` 下的 SSH 私钥映射体系
- SQLite 数据库持久化存储 (替代追加式日志)
- Bark iOS 推送告警网关

---

## 🧱 架构模块概览

```text
[SwiftBar UI] <--> [ops-menu.sh / main.py] <--> [Engine Orchestrator]
      |                       |                         |
      |                   JSON Output               └──→ DB Models / Collectors
      |                                              └──── Bark Notifier
      └──────────── Alerts & Status Display
```

### 1️⃣ **采集器层 (Collectors)**
位于 `src/collectors/`，通过 `ssh -o StrictHostKeyChecking=no` 拉取各节点指标并生成标准 JSON。
*   `health_check.py`: 负责基础连通性探测 (ICMP Ping + TCP:22 Open)。
*   `resource_monitor.py`: 通过远程执行 `uptime`, `free`, `df -BG` 抓取 CPU/Mem/Disk 实时水位。

### 2️⃣ **存储层 (Database)**
基于 `config/ops_schema.sql` 的 **SQLite 实例**。相比旧版纯文本追加日志，它支持多维查询（如按时间跨度查历史磁盘曲线），并在底层实现了防抖机制 (`cooldown`)。

### 3️⃣ **调度引擎 (Core Engine)**
`main.py` 作为常驻后台脚本 (`launchctl load`) 每 5 分钟触发一次全量扫描循环，并将汇总后的快照输出到 `latest_dashboard.json`。SwiftBar 读取此文件绘制动态下拉菜单。

---

## 🛠️ 安装与部署

### 前置依赖
确保 MBP 已安装以下依赖：
```bash
cd ~/local-brain-ops && pip3 install -r requirements.txt
```

### 注册常驻巡检进程
将其注册到 macOS `~/Library/LaunchAgents/com.localbrain.ops-engine.plist`：

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN">
<plist version="1.0"><dict>
<key>Label</key><string>com.localbrain.ops-engine</string>
<key>ProgramArguments</key>
<array>
<string>/usr/local/bin/python3</string>
<string>/Users/xiamingxing/local-brain-ops/main.py</string>
</array>
<key>StandardOutPath</key><string>/tmp/localbrain-engine.log</string>
<key>StandardErrorPath</key><string>/tmp/localbrain-engine-error.log</string>
<key>RunAtLoad</key><true/>
<key>KeepAlive</key><true/>
</dict></plist>
```

启用后运行命令生效：
```bash
launchctl load ~/Library/LaunchAgents/com.localbrain.ops-engine.plist
```

### SwiftBar 菜单接入
在 SwiftBar 插件配置栏中，指定自定义 Shell 路径为：
`~/local-brain-ops/ops-menu.sh` (需赋予执行权限 `chmod +x`)。

---

## ⚙️ 阈值调优指南

所有告警临界点均集中定义在 `config/ops_config.json` 内，可按需自行调整：

```json
{
    "monitoring_thresholds": {
        "disk_usage_critical_pct": 85,   // 磁盘低于该值触发 Critical 级别告警
        "heartbeat_timeout_sec": 900,    // 心跳断联超过设定秒数视为离线
        "service_down_alert": true       // 开启对 SSH/WASM 服务状态掉线的实时捕获
    }
}
```

---

## 🔮 后续迭代方向 (Roadmap)
* [ ] Phase 2: 引入 Grafana InfluxDB 对接，构建 Web 端趋势图仪表盘。
* [ ] Phase 2.5: 开发 Swift 原生 UI 替代 Shell 渲染，提升交互性能。
* [ ] Phase 3: 增加对家庭侧 NAS(HA) 及云端 VPS 节点的统一纳管逻辑。
* [ ] Release v1.0: 开放 `access_mappings` 权限矩阵，实现一键分发公钥/批量重启集群。
