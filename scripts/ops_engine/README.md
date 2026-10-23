# 🏠 LocalBrain Ops Engine - 统一运维控制台 v0.3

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
| `collectors/temp_sensor.py` | 硬件温度 | 直读 `/sys/class/hwmon`；已知 Linux 节点免 `uname` 探测，省一次 SSH |
| `alerts/thermal_alert.py` | 过温判定 | 阈值按节点类型；写库走 `create_alert`（自带 cooldown 防抖） |
| `scripts/bot_sleep.sh` / `bot_wake.sh` | 休眠/唤醒 | 睡前查忙碌进程；唤醒发 WoL 魔术包（零依赖 Python），可选验证是否真醒 |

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


## 🌡️ 温度监控与过温策略（v0.3）

**采集**：`collectors/temp_sensor.py` 经 SSH 直读 `/sys/class/hwmon`（纯 POSIX shell + 整数运算，
不要求节点装 lm-sensors，也不用 awk/bc）。配置里已标明 Linux 的节点免 `uname` 探测，
每节点每周期只 1 次 SSH；无 hwmon 的节点（VM）返回空，属正常。

**落库与展示**：每个传感器一行 `thermal_history`（含阈值与 `normal/warning/critical` 状态），
随 `cleanup_old_data` 按 7 天清理。快照新增 `max_temp_c`（全舰队最高温）与每节点
`metrics.max_temp_c` / `metrics.temp_sensors`（前 3 高）；SwiftBar 菜单栏显示 `🌡75.0°C`，≥80°C 换 🔥。

**过温动作**：`thermal.on_critical` 决定危急温度时做什么。

| 值 | 行为 | 当前状态 |
|---|---|---|
| `notify` | 只记库 + 走既有告警通道（Bark 未配置时仅本地通知） | **默认，生效中** |
| `sleep` | SSH 让该节点 `systemctl suspend -i` | 已实现，**未启用** |

`sleep` 未启用的原因：策略观望（休眠动作本身已就绪：`bot_sleep.sh` / `bot_wake.sh`，
WoL 唤醒已于 **2026-10-23 在 bot-01 实测通过**——挂起→魔术包 ×3→5 秒内响应，uptime 连续非重启）。
切到 `sleep` 前建议再观察绝对上限闸演练期无异常，切换动作本身随时可做。

**空闲休眠**：`thermal.idle_sleep_enabled` 默认 `false`，引擎不实现自动空闲休眠。
当前没有任何派工器向 bot 池下发任务，「无任务」对 5 台 bot 恒成立——
一旦打开等于整池睡死，而没有「派工前唤醒」就没人能叫醒它们。

### 🔥 物理绝对上限（硬件安全闸）

与上面的预警/危急阈值无关，这是**最后一道硬件保护**，不受 `on_critical` 门控：
任一传感器读数达到 `thermal.absolute.shutdown_c`（host 98 / vm 93 / bot 93 °C）→
**本机弹通知 + 逐步关机**。多节点同时超限时按 **bot → vm → 宿主** 顺序卸载负载。

误杀防护（三重，任一命中即不关机）：

1. 读数 > `sensor_sanity_max_c`(125°C) 视为**传感器故障**（物理上不可能），只告警；
2. 关机前对同一节点**独立复测**一次，复测已回落则取消，取不到读数则只告警（宁漏勿杀）；
3. `dry_run=true` 时只打印将执行的命令，不真正关机。

宿主机特殊处理：先优雅关掉全部 VM 卸载负载，等 `host_recheck_wait_sec` 后复测，
仍超限才关宿主（此时全舰队离线，通知标题会写明）。

**当前 `dry_run=true`（演练模式）**：功能已上线并单测覆盖，但不会真的关机。
确认无误后把 `thermal.absolute.dry_run` 改为 `false` 即转入实战。

通知通道：`osascript` 本机弹窗（Bark 未配置时这是唯一能到达用户的通道，必须保留）。

**未跑项**：真实高温触发未实测（`dry_run` 开启，且没有节点达到 93°C）；
挂起路径已于 2026-10-23 在 bot-01 实测通过（含 WoL 唤醒，uptime 连续）。

## ⚙️ 阈值调优

集中在 `config/ops_config.json`：

| 键 | 含义 | 计算方式 |
|---|---|---|
| `cpu_load_critical: 0.90` | 每核负载比 | `load_average / cpu_cores > 0.90` |
| `disk_usage_critical_pct: 85` | 磁盘使用率 | `(disk_total - disk_free) / disk_total` |
| `disk_usage_warning_pct: 75` | 磁盘预警 | 同上 |
| `alerts.cooldown_seconds: 600` | 告警防抖 | 同节点同类型 10 分钟内不重复推 |
| `state.dir` | 状态根 | DB 与快照落点，默认 `~/.localbrain/ops` |
| `thermal.thresholds.host: 85/95` | PVE 宿主预警/危急 | 取该节点 hwmon 最高读数 |
| `thermal.thresholds.bot: 80/90` | bot mini 预警/危急 | 同上；实测空载 47–77°C，故预警设 80 而非常见 75，避免常态刷告警 |
| `thermal.on_critical: notify` | 危急动作 | `sleep` 需先验证 WoL 唤醒 |
| `thermal.idle_sleep_enabled: false` | 空闲自动休眠 | 关闭，原因见「温度监控与过温策略」 |
| `thermal.absolute.shutdown_c` | 物理绝对上限 | bot/vm 93°C、host 98°C；达到即关机，与预警阈值无关 |
| `thermal.absolute.sensor_sanity_max_c` | 读数合理上限 | 125°C，超过判传感器故障不关机 |
| `thermal.absolute.host_recheck_wait_sec` | 宿主卸载后等待 | 关完 VM 等 20s 再复测宿主 |
| `thermal.absolute.dry_run` | 演练开关 | `true`=只打印命令；当前为 true，转实战改 false |

节点的 `disk_total_gb` 由采集自动回填，无需在配置里写死。

### 🔕 掉线告警与日志时间戳（v0.3）

**掉线不再静默**：主循环每周期对比 DB 里的上一周期 `is_online`，发生翻转即告警——
掉线记 `node_offline`（critical）并本机弹窗，恢复记 `node_recovered`（warning）。
此前 bot-05 掉线近 9 小时 `alerts_log` 一条未写，保护机制在观测层就失效了；本特性堵住这个洞。
首周期（DB 无历史状态）不误报。

**日志带时间戳**：引擎 stdout 经 `_TimestampedStdout` 包装，每行前缀 `[YYYY-mm-dd HH:MM:SS]`（本地时区）。
注意 `alerts_log.timestamp` 存的是 **UTC**，与日志的本地时区差 8 小时，对时间线时留意。

## 🔍 排障

| 现象 | 先查 |
|---|---|
| 快照里 `nodes_online: 0` | 探针是否报 `Permission denied` → 脚本可执行位；`check_node` 已改用 `bash` 调用，不受可执行位影响 |
| 全部指标为 `None` | 日志里搜 `SSH failed`；若是 `No route to host` → 检查 plist 的解释器与 PATH |
| 日志没有新行 | 确认 `PYTHONUNBUFFERED=1`；否则 stdout 会被块缓冲 |
| 告警不推送 | `.secrets/push-url` 是否存在且格式为 Bark URL；未配置时只记数据库不外发 |
| 菜单空白 | 快照是否存在：`~/.localbrain/ops/latest_dashboard.json` |
| 某节点没有温度读数 | VM 无 hwmon 属正常；实体机查 `ls /sys/class/hwmon/*/name` 与 SSH 可达性 |
| 菜单栏没有 🌡 | 快照 `max_temp_c` 是否为 `null`（全部节点无读数），或 `thermal.enabled` 被关 |
| 温度告警刷屏 | 阈值是否低于该机型空载温度（bot 实测 47–77°C）；靠 `alerts.cooldown_seconds` 防抖 |
| 节点掉线没告警 | 查 `alerts_log` 有无 `node_offline`；v0.3 起掉线=critical 并弹窗。若整段时间日志都没有行，是引擎没在跑（见下） |
| 日志整段空白 | 引擎跑在 MBP 上，MBP 睡眠即停巡；`sleep 0` 只是当前被 caffeinate 阻止，非永久配置 |
| 健康节点反复 `node_recovered` 刷屏 | 查日志有无 `[DB] persist failed` / `CHECK constraint`——落库失败曾把健康节点反复标离线（bot-05 `type=infra` 撞旧 CHECK，已由 `_migrate_nodes_type_infra` 重建表修复）；`upsert` 失败现在只记日志、不改判在线态 |

## 🔮 后续方向

- [ ] 把 `~/.localbrain-bot-expected-offline` 的「有意离线」语义接进 `nodes` 表（`is_active=0`）
- [ ] 备份/同步链（`daily_jobs.sh`、`sync-backups.sh`）纳入同一快照，做端到端闭环视图
- [ ] 家庭侧 NAS 与云端 VPS 的统一纳管
- [x] ~~WoL「睡一台、醒一台」实测~~ **2026-10-23 已通过**（bot-01：挂起→魔术包→5 秒唤醒，uptime 连续）；`on_critical=sleep` 的前置已达成
- [ ] 派工侧接入「派工前唤醒」后，再评估 `idle_sleep_enabled`
- [ ] 把引擎迁到常在线宿主（PVE/永久开机节点），脱离 MBP 睡眠依赖
- [ ] 按厂商 Tjunction 规格校准 `thermal.absolute.shutdown_c`（当前 93/98 为经验值）
