# 🏠 LocalBrain Ops Engine - 统一运维控制台 v0.2

> 单位实验网（UM870 Proxmox + 2 台执行 VM + 5 台 bot mini）的只读观测与告警引擎

## 📌 架构定位

本引擎是**只读观测层**：采集节点健康与资源水位、写入本地快照、触发告警。
它不下发业务任务、不改远端配置、不做单位业务数据处理。

```
[SwiftBar 插件 localbrain-ops.5m.sh]
        │  读快照
        ▼
~/.localbrain/ops/latest_dashboard.json   ← 状态根（运行产物，不入库）
        ▲
        │  写
[main.py 调度] → [collectors/health_check.py  健康探针]
             │  → [collectors/resource_monitor.py  资源采集]
             │  → [db/models.py  SQLite 持久化]
             │  → [alerts/bark_push.py  告警推送]
```

### 三根物理隔离

| 根 | 位置 | 内容 |
|---|---|---|
| 代码根 | `<repo>/scripts/ops_engine/` | 源码、配置、schema、探针、SwiftBar 插件 |
| 状态根 | `~/.localbrain/ops/` | `ops.db`、`latest_dashboard.json` |
| 凭据 | `<repo>/.secrets/`（600） | `push-url`（Bark）；SSH 私钥在 `~/.ssh/` |

运行产物**不写进代码根**，Git 里不出现数据库与快照。

### 模块

| 模块 | 职责 | 关键点 |
|---|---|---|
| `collectors/health_check.py` | 连通性 + 系统信息 | 探针脚本用**绝对路径**定位，不依赖 CWD；经 `bash` 调用，不依赖可执行位 |
| `collectors/resource_monitor.py` | CPU/内存/磁盘 | 一节点一次 SSH；读 `/proc/loadavg`、`/proc/meminfo`、`df -Pk` |
| `db/models.py` | SQLite 持久化 | `is_active`（纳管）与 `is_online`（在线）语义分离；连接用完即关 |
| `alerts/bark_push.py` | 告警推送 | 标准库 `urllib`；凭据读 `.secrets/push-url` |
| `scripts/node_health.sh` | 远端探针 | stdout **只出一行 JSON**；诊断走 stderr |

## 🚨 三个必须知道的运行约束

### 1. 必须用系统解释器 `/usr/bin/python3`

macOS 本地网络隐私（TCC Local Network）按代码签名归属。
Homebrew 的 `/opt/homebrew/bin/python3` 是 ad-hoc 签名，由 launchd 拉起时它自己
就是责任进程且无本地网络授权 → `connect()` 返回 `EHOSTUNREACH`，
表现为 `ssh: connect to host 192.168.77.x: No route to host`。
系统自带 `/usr/bin/python3` 不受此限制。**换解释器前先在 launchd 下实测。**

### 2. 零第三方依赖

`requirements.txt` 只做说明，不再需要 `pip install`。
系统 Python 没有 `requests`，Bark 推送已改用 `urllib.request`。

### 3. 远端命令不依赖 locale

bot 的 `free` 输出被本地化成中文（`内存：`），按英文关键字 `/Mem:/` 匹配会失败。
因此内存与负载一律读 `/proc/meminfo` 与 `/proc/loadavg`（内核提供，与 locale 无关）。

## 🛠️ 安装与部署

### 注册常驻巡检进程

服务定义**以仓内模板为唯一来源**：`ops/ops-engine/com.localbrain.ops-engine.plist`
（模板中的 `__REPO_ROOT__` 由安装脚本替换为本仓绝对路径）。

```bash
bash scripts/ops_engine/install-service.sh          # 渲染 + 写入 + 重载
bash scripts/ops_engine/install-service.sh --no-reload   # 只写文件不重启
```

关键项（完整文件见模板）：

```xml
<key>ProgramArguments</key>
<array>
    <string>/usr/bin/python3</string>
    <string>__REPO_ROOT__/scripts/ops_engine/main.py</string>
</array>
<key>WorkingDirectory</key>
<string>__REPO_ROOT__/scripts/ops_engine</string>
<key>EnvironmentVariables</key>
<dict>
    <!-- 含 /sbin 与 /usr/sbin：ping/nc 在这两处，缺失会导致全部节点误判离线 -->
    <key>PATH</key>
    <string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
    <key>PYTHONUNBUFFERED</key>
    <string>1</string>
</dict>
```

> 换机时只需 `bash scripts/ops_engine/install-service.sh`，
> 不再需要手工回忆解释器与 PATH 这两个坑。

### SwiftBar 菜单接入

插件源码在本目录 `localbrain-ops.5m.sh`，安装为**软链**以保持单一来源：

```bash
ln -sf "$HOME/Project/work-agent/scripts/ops_engine/localbrain-ops.5m.sh" \
       "$HOME/Library/Application Support/SwiftBar/Plugins/localbrain-ops.5m.sh"
```

插件只读快照；快照超过 10 分钟未更新时显示「过期」并提供「立即刷新」动作项
（执行一次 `main.py --once`）。

## 🧪 合同测试

```bash
python3 -B -m unittest discover -s tests -p test_ops_engine.py -v
```

**离线合成夹具，不连接任何节点、不发送任何通知。** 覆盖：
探针单行 JSON 契约与工具绝对定位、`/proc` 采集解析、`is_active`/`is_online` 语义分离、
旧库迁移幂等、告警冷却、状态根与代码根隔离、每核负载比与磁盘使用率阈值、
`--once` 单次语义、零第三方依赖、plist 模板的解释器与 PATH 约束。

已接入 CI（`.github/workflows/project-check.yml`）。
**时间戳统一用 UTC**：表内 `CURRENT_TIMESTAMP` 是 UTC，若用本地时间做「最近 N 秒」比较，
截止点会落到未来 —— 告警冷却会永不触发、历史清理会每周期清空全部记录。


## ⚙️ 阈值调优

集中在 `config/ops_config.json`：

| 键 | 含义 | 计算方式 |
|---|---|---|
| `cpu_load_critical: 0.90` | 每核负载比 | `load_average / cpu_cores > 0.90` |
| `disk_usage_critical_pct: 85` | 磁盘使用率 | `(disk_total - disk_free) / disk_total` |
| `disk_usage_warning_pct: 75` | 磁盘预警 | 同上 |
| `alerts.cooldown_seconds: 600` | 告警防抖 | 同节点同类型 10 分钟内不重复推 |
| `state.dir` | 状态根 | DB 与快照落点，默认 `~/.localbrain/ops` |

节点的 `disk_total_gb` 由采集自动回填，无需在配置里写死。

## 🔍 排障

| 现象 | 先查 |
|---|---|
| 快照里 `nodes_online: 0` | 探针是否报 `Permission denied` → 脚本可执行位；`check_node` 已改用 `bash` 调用，不受可执行位影响 |
| 全部指标为 `None` | 日志里搜 `SSH failed`；若是 `No route to host` → 检查 plist 的解释器与 PATH |
| 日志没有新行 | 确认 `PYTHONUNBUFFERED=1`；否则 stdout 会被块缓冲 |
| 告警不推送 | `.secrets/push-url` 是否存在且格式为 Bark URL；未配置时只记数据库不外发 |
| 菜单空白 | 快照是否存在：`~/.localbrain/ops/latest_dashboard.json` |

## 🔮 后续方向

- [ ] 把 `~/.localbrain-bot-expected-offline` 的「有意离线」语义接进 `nodes` 表（`is_active=0`）
- [ ] 备份/同步链（`daily_jobs.sh`、`sync-backups.sh`）纳入同一快照，做端到端闭环视图
- [ ] 家庭侧 NAS 与云端 VPS 的统一纳管
