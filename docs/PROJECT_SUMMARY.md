# LocalBrain Ops - 基础设施现状与交接说明

**校订：** 2026-10-21 16:20 CST（原 2026-10-21 版本有 7 条与实测冲突的说法，已按核验证据逐条订正）
**核验依据：** [项目现状核验报告](../reports/PROJECT-STATUS-20261021-1600.md)
**核验主机：** mbp ／ 核验时 HEAD：`04e0567`
**标注约定：** `[已验证]`＝真实读数；`[设计]`＝计划或约定；`[待核实]`＝需现场或本人确认。

---

## 🏗️ 架构总览

观测栈为 **Python（仅标准库）+ SQLite + SwiftBar**，代码根在仓库内，状态根在用户目录：

1. **代码根** `<repo>/scripts/ops_engine/main.py`：调度引擎，每 5 分钟一个巡检周期，由 launchd 拉起。
2. **状态根** `~/.localbrain/ops/`：`ops.db`（SQLite）与 `latest_dashboard.json`（快照）。运行产物不入 Git。
3. **`db/models.py`**：持久化与 schema 迁移。
4. **`collectors/health_check.py`**：健康探针（ICMP + TCP:22 + 远端系统信息）。
5. **`collectors/resource_monitor.py`**：资源水位（`/proc/loadavg`、`/proc/meminfo`、`df -Pk`）。
6. **`alerts/bark_push.py`**：Bark 推送，标准库 `urllib`。
7. **SwiftBar 插件** `<repo>/scripts/ops_engine/localbrain-ops.5m.sh`，
   以软链装到 `~/Library/Application Support/SwiftBar/Plugins/localbrain-ops.5m.sh`。
   `[已验证]` 插件已安装并渲染正常（8/8 在线 + 各节点真实水位）。

> ⚠️ 原文档写的 `~/.swiftbar/plugins/localbrain-ops.plugin/` 路径并不存在，已订正。

### 运行约束（踩过的坑，改动前先读）

- **必须用 `/usr/bin/python3`**：macOS 本地网络隐私（TCC）按代码签名归属，
  Homebrew 的 python3 由 launchd 拉起时 `connect()` 返回 `EHOSTUNREACH`，
  表现为 `ssh: connect to host …: No route to host`。系统解释器不受此限。`[已验证]`
- **PATH 必须含 `/sbin` 与 `/usr/sbin`**：`ping`/`nc` 在这两处，缺失会让全部节点被误判离线。`[已验证]`
- **零第三方依赖**：系统 Python 无 `requests`，Bark 改用 `urllib`。`[已验证]`
- **远端命令不依赖 locale**：bot 的 `free` 输出是中文（`内存：`），
  故内存与负载一律读 `/proc`。`[已验证]`

---

## 🌐 节点实况

### 1. Proxmox 宿主 exec-host-01（UM870）

- IP `192.168.77.10` ／ Proxmox VE 9.2
- 角色：虚拟化宿主，承载 2 台执行 VM
- 实测：在线，load 0.07–0.27，内存 12.2%，磁盘可用 83.1 GB / 93.93 GB `[已验证]`
- 防火墙：`/etc/pve/firewall/101.fw` 目前为 `policy_in: DROP` + `policy_out: DROP`，
  `[RULES]` 只有 4 条 IN、**无 OUT 规则** → VM101 出向被全封。`[已验证]`
  修复方案与暂缓决定见 `tasks/USER-ACTIONS.md` #14。

### 2. 执行 VM（PVE 内）

| 主机 | IP | 规格 | 状态 |
|---|---|---|---|
| vm-code-01 | 192.168.77.11 | 6C / 12G / 64G | 在线 ✅，load 0.0，内存 3.3%，磁盘 58.62/62.79 GB |
| vm-browser-01 | 192.168.77.12 | 4C / 8G / 48G | 在线 ✅，load 0.0，内存 4.5%，磁盘 42.48/47.04 GB |

> vm-code-01 的**出向**被上面的 `policy_out: DROP` 封死，
> 入向（SSH、worker API）正常。`[已验证]`

### 3. Bot 池（Intel Mac mini 2011，Debian 13）

| ID | IP | 磁盘 | 状态 | 可达性 |
|---|---|---|---|---|
| bot-01 | 192.168.77.21 | 207G | idle | SSH/Ping OK ✅ |
| bot-02 | 192.168.77.22 | 207G | idle | SSH/Ping OK ✅ |
| bot-03 | 192.168.77.23 | 312G | idle | SSH/Ping OK ✅ |
| bot-04 | 192.168.77.24 | 207G | idle | SSH/Ping OK ✅ |
| bot-05 | 192.168.77.25 | 221G | idle | SSH/Ping OK ✅ |

规格：i5-2520M（4 核）/ 16G。`[已验证]` 5 台 TCP:22 全通。
bot-04 / bot-05 于 2026-10-21 装机上线，bot 池已满 5/5。

> 原文档称「bot-02 与 bot-03 在机柜、需人工上电」与实测不符，已订正为 5/5 全部可达。
> `~/.localbrain-bot-expected-offline` 中仍有 bot-03 一行需清理（见 `tasks/USER-ACTIONS.md`）。

---

## ⚙️ 运维操作

### 手动跑一次巡检

```bash
cd ~/Project/work-agent/scripts/ops_engine
/usr/bin/python3 main.py --once
```

产出：`~/.localbrain/ops/latest_dashboard.json`（约 3 秒，8 节点全量）。

### 常驻服务

```bash
launchctl kickstart -k gui/$(id -u)/com.localbrain.ops-engine   # 重启
launchctl print   gui/$(id -u)/com.localbrain.ops-engine          # 查看状态
```

日志：`/tmp/localbrain-engine.log`（stdout）、`/tmp/localbrain-engine-error.log`（stderr）。

### 新增节点

1. 在 `config/ops_config.json` 的 `nodes` 或 `bots_fleet` 追加条目
   （`ip` / `hostname` / `type` / `cpu_cores` / `memory_gb` / `role`）。
2. 确认该节点可被 `~/.ssh/id_ed25519_um870` 免密登录。
3. 下一个周期自动纳管；SwiftBar 菜单即出现该节点。

### 关键配置

- `config/ops_config.json`：节点清单、阈值、告警通道、状态根位置。
- `config/ops_schema.sql`：SQLite 结构（`is_active`=纳管，`is_online`=在线）。
- 凭据：`.secrets/push-url`（Bark URL，权限 600）。
  **SSH 私钥不在 `.secrets/`，在 `~/.ssh/id_ed25519_um870`**（原文档此处有误，已订正）。

---

## 🔍 排障

| 现象 | 查什么 |
|---|---|
| 快照 `nodes_online: 0` | 日志搜 `probe script missing` / `Permission denied`；探针经 `bash` 调用，不受可执行位影响 |
| 全部指标 `None` | 日志搜 `SSH failed`；`No route to host` → 查 plist 解释器与 PATH |
| 日志长时间无新行 | 确认 `PYTHONUNBUFFERED=1`；否则 stdout 块缓冲 |
| 告警不外发 | `.secrets/push-url` 未配置时只入库不推送 |
| 菜单空白 | 快照 `~/.localbrain/ops/latest_dashboard.json` 是否存在 |

---

## 📝 交接备忘

- **Git 历史与凭据**：本仓**没有**执行过 `git filter-repo`，历史提交中仍含明文预置口令
  （如 `561cac9`）。这是**有意决策**：口令已全部轮换作废，5 台 bot 各自独立随机口令，
  旧口令无法认证任何机器；改写历史会动全部 SHA + force push 且不可逆。
  残留风险低但非零 —— 旧口令格式可被猜测并复用于未来新装机设备，装机后应作废 `.seed`。
  详见 `tasks/USER-ACTIONS.md` #12。`[已验证]`
- **备份链**：PVE 侧 21:00 自动备份正常，`vzdump-*-2026_10_20-21_00_*.vma.zst`，
  48h 内 6 个新备份；异机同步 09:00。`[已验证]`
- **未完成项**：
  - VM101 出网修复待批（`USER-ACTIONS.md` #14，与随身 WiFi 出口切换合并处理）
  - Bark 推送凭据待录入（`USER-ACTIONS.md` #3）
  - bot 池角色分配待定；`config/ops_config.json` 中 3 台 VM 的 `role` 仍为 `pending`
