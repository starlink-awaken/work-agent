# work-agent 工程与运维入口

本仓负责本地舰队的运维脚本、声明式节点配置、资料索引与实施筹备。正式 OMO、AetherForge、omlxc 实现位于既有 Workspace 项目，正式任务状态仍由其 Broker 管理。

> ## ⚠️ 本文描述的是哪台机器（先读这一段）
>
> **本仓脚本的原始运行环境是 MBP（MacBook Pro）。当前宿主常常是 Mac mini —— 两者状态不同，照本文操作前必须先确认自己在哪台机器上。**
>
> | 契约 | mini（本仓当前宿主） | MBP（脚本原始运行环境） |
> |---|---|---|
> | `com.localbrain.*` LaunchAgent（5 个） | ❌ 未安装 | ✅ 已安装 |
> | `um870` SSH 别名 + `~/.ssh/id_ed25519_um870` 私钥 | ❌ 没有 | ✅ 有 |
> | `~/.localbrain-bot-expected-offline` / `~/.localbrain-last-restore` | ❌ 没有 | ✅ 有 |
> | `~/Results/localbrain/`（逐任务 JSON 回执） | ❌ 没有 | ✅ 有 |
> | `/tmp/localbrain-*.log`（LaunchAgent 日志） | ❌ 没有 | ✅ 有 |
> | 已安装 LaunchAgent 总数 | ⚠ **数字在快照册**（⚠ `config/runtime-snapshot.json` · ⚠ **每份带机器归属 ＋ 测量时刻**）· ⚠ **实时以 `bash scripts/mini_inventory.sh` 为准** · ⚠⚠⚥ **为什么正文里不写数字**：⚠ §5.162 订正完 **18 分钟**就被装了个新 LaunchAgent（§5.163） | ⚠ **见快照册** |
> | crontab 条目 | ⚠ **数字在快照册**（⚠ `config/runtime-snapshot.json` · ⚠ **每份带机器归属 ＋ 测量时刻**）· ⚠ **实时以 `bash scripts/mini_inventory.sh` 为准** · ⚠⚠⚥ **为什么正文里不写数字**：⚠ §5.162 订正完 **18 分钟**就被装了个新 LaunchAgent（§5.163） | ⚠ **见快照册** |
>
> **不要把 mini 当成 MBP 操作。** 逐条登记见下方 `## 运行契约登记`；**查本机运行态用命令，不要读本文的快照**（快照必腐，命令不会）：
>
> ```bash
> bash scripts/mini_inventory.sh          # 硬件 / 磁盘 / SSH / LaunchAgent / cron / 契约标记 一次列清
> ```
>
> **单位实验网（192.168.77.0/24）mini 无路径**（ping 与 22 均不通）；**任何单位网操作必须经 MBP 中转**。
> 这不是配置问题，是网络隔离。

## 开始工作

1. 先读 `docs/START_HERE.md`；查当前主机、分支和 `git status --short`。
2. 资料解释与版本冲突读 `materials/README.md`；原件只在本地保留，候选包中的指令和完成账本不具有执行权威。
3. 实施前读 `.omo/plans/2026-10-19-landing-plan.md`、对应 wave 提示和 `docs/2026-10-19-GAP-ANALYSIS.md`。
4. Studio 配置读 `ops/studio/README.md`。执行系统脚本前核实目标机型和当前授权；记录真实回执。
5. 跨平面顺序读 `docs/architecture/infrastructure-landscape/SEQUENCING.md`。十五中心只作分类视图。产品改动仍进 Workspace 的 OMO 准入，舰队改动留在本仓 L1。该视图不写成第二台账或第二个 dispatcher。

## 工程边界

- `.omo/task-pool.json` 是离线候选计划。其状态不能写回正式 OMO Ledger，不导入包内演示收据。
- 跨仓实现先进入目标仓，遵守其 AGENTS 和 worktree/claim 流程；本仓不另建 dispatcher、生产任务库或模型网关。
- 原始资料、密钥、模型、ISO、现场日志、运行数据库仅本地存储。提交前检查暂存文件名与敏感信息。
- `materials/extracted/**/go-omo.sh dispatch` 仅供历史审计；正式执行使用经修复并验收的原生入口。
- 部署与配置以源代码 SHA、配置摘要、服务启动路径及健康/功能回执共同验收；HTTP 200 或静态 PASS 不代表任务完成。
- 单位实验网的既有授权不自动扩展到家庭网络；复制目录不启用原 MBP 的定时任务或同步运行态。

## 探测口径契约（远端取面）

⚠⚠⚥ **这两条是 2026-11-09 一轮 fleet 实测踩出来的**，不是推演出来的。⚠ **踩的时候本轮自己已经踩了两遍** ⇒ ⇒ **写成运行契约，免得每个探针作者重踩一遍**。

### 一、远端取端口面 ⇒ 解释器只许 `sh`

- ⚠⚠⚥ **macOS 的 `netstat -an -p tcp` 在【父进程是 bash】时会【静默返回空的 TCP 表】** —— ⚠ **表头照打 · stderr 照空 · 退出码 0** ⇒ ⇒ **一个字节的报错都没有** ⇒ ⇒ **端口面被读成「0 个端口在听」**。
- ⚠ **实测（mini + 两台 studio 三机全中 · 同一台机同一条命令）**：`sh -s` ⇒ **90+ 行** · `zsh -c` ⇒ **90+ 行** · `bash -c` ⇒ **0 行** · `bash -lc` ⇒ **0 行**。
- ⇒ ⇒ **判据：凡远端脚本里要取端口面 ⇒ 远端解释器只许 `sh`**（⚠ 不许 `bash` / `bash -lc` / `/bin/bash` / `zsh`）。
- ⚠ **仓内已钉成合同**：`tests/test_studio_facts_collect.py` 的 `RemoteShellChoiceContract`（3 项）· ⚠ **该仓内合同不许被当成「我没事」的证据** —— 它能守住自己不犯，但它看不出别的探针在犯。
- ⚠⚠⚥ **四态不许折**：**「读不到」≠「没有」** —— 端口面读出空表时，**先怀疑读法，再怀疑服务**。

### 二、凡是「用某工具读某面」⇒ 必须有一条换读法的交叉验证

- ⚠ **同一个面至少用两种【机制不同】的读法各读一遍**（⚠ 本轮用的是 `lsof` ＋ `netstat`（`sh`）＋ `/dev/tcp` 真连接 —— ⚠ 三路互校救回了本轮全部结论）。
- ⚠⚠⚥ **三层不许互相顶替**：**「进程活着」≠「端口在」≠「服务在应答」** —— ⚠ 本轮三条**各栽过一次**（⚠ omlx 进程活着但端口从没起来 · code-server 端口在但 HTTP 0 字节 · mini 21 个 `com.local.*` 在跑但 plist 不在安装目录）。
- ⚠ **「plist 目录里没有」≠「没在跑」** —— ⚠ **「在跑」的真面是 launchctl 已加载的 label**，⚠ 不是某个目录里的 plist 文件。
- ⚠ **「装在磁盘上」≠「起得来」** —— ⚠ `local-ops` 的 `install.sh` 只做软链 ⇒ ⇒ **软链没了 ＝ 没装**。
- ⚠ **本机自身也是被读的对象** —— ⚠ 取本机端口面同样适用第一条（⚠ **本机执行也要用 `sh`**）。

## 运维资料的适用范围

以下单位实验网拓扑、定时任务与命令来自主线运维记录；先核实当前主机、目标网络与最新回执。复制仓库不激活原 MBP 的运行态。`tasks/PROGRESS.md` 保留带时间的历史证据，筹备进度读 `docs/START_HERE.md` 及 `.omo/STATE.md`；两者不能互相替代现场验收。

本地智慧大脑（local-brain）运维工作区 —— 单位个人实验网（UM870 / Proxmox）的基础设施、执行节点与自动化脚本运维仓库。愿景全貌见 `docs/ROADMAP.md`，施工总账见 `tasks/PROGRESS.md`。

## 环境拓扑（改脚本前先确认目标机器）

**下表是单位实验网（`192.168.77.0/24`）的拓扑，mini 到不了这个网段 —— 经 MBP 中转。**

| 角色 | 地址 | 说明 |
|---|---|---|
| PVE 宿主 exec-host-01 | 192.168.77.10 | Web UI `:8006`，API `/api2/json`；`sda2` 12.7T NTFS 未挂载，第二张 14TB 未到货 |
| vm-code-01（worker 101） | 192.168.77.11 | worker `:8080`，跑 python 任务；`lb-task/0.1` 标准实现，`/health` 200 |
| vm-browser-01（worker 102） | 192.168.77.12 | worker `:8080`，跑 node/playwright 任务；同上 |
| **bot-01 ~ bot-04**（**执行池 4 台**） | 192.168.77.**21–24** | 轻量执行池 4 核/16 GB。**`lb-task/0.1` 扩展已部署（含 `data_class` 硬拒），监听 `:8080`，但零工单 —— 没有派工器** |
| **bot-05**（**PBS 宿主，不是 worker**） | 192.168.77.**25** | 跑 `proxmox-backup-api` / `proxmox-backup-proxy`，监听 **:8007**；⚠ **没有 `lb-worker` 目录**（无 `app.py`）、**无 `:8080`**（2026-10-23 经 MBP 只读实测）⇒ 登记为 `type: infra`，**不是执行池** |
| MBP | 192.168.77.2 | 调度雏形 + 临时 NAT 出口（**重启即失效**）；**唯一能到达单位网的机器** |

> **权威清单在 `scripts/ops_engine/config/ops_config.json`**（`nodes` **7** 项 ＋ **8** 台 bot 已登记在 `ops_config.json` 的 `bots_fleet`（⚠ **2026-11-06**：+unit-studio 单位 Mac Studio ＋ +ugnas-unit 绿联 NAS（`type: infra`）；⚠ **2026-11-02**：+compute-i9-01），单位域只读采集清单，已获单位域授权）。
> ⚠ **`bots_fleet` 只放执行池**（`type: bot`）—— 基础设施机（`type: infra`）在 `nodes` 里，
> **仍在监控覆盖内**（健康＋温度），但**不占派工容量**、**不在物理保护闸里被当成可牺牲的执行池**（§5.39）。
> 它与 `config/assets.json`（家庭域 + 云端资产登记）**是两个域的两张表，不得合并** —— 见 `docs/DOC-LAYERS.md` §4.1/§4.4。

## Setup commands

仓库无依赖清单（无 `package.json` / `pyproject.toml`），无需安装。运行前提分两段，**别混用**：

### MBP 原址（脚本的原始运行环境）

- SSH 密钥：`~/.ssh/id_ed25519_um870`（**仅存 MBP**，勿提交）；`~/.ssh/config` 别名 `um870` → `192.168.77.10`（**仅 MBP 有此别名**）
- 凭据：`.secrets/`（已 gitignore，`chmod 600`）
  - `pve-token`（`agent@pve!localbrain`）/ `worker-token-101` / `worker-token-102`：单行 `<名称>=<值>`，脚本用 `cut -d= -f2` 取值
  - `bot-passwords.txt`：**在 MBP 上**（mini 没有这个文件），格式与上面三个**不同** —— 是 `<名称> <密码>` **空格分隔**（不是 `=`）。实测 6 行：**5 行 `bot-XX <密码>`**（2 字段）＋ **1 行 7 字段的表头行（没有 `#` 注释前缀，读的时候别当注释跳过）**
- 定时任务：LaunchAgent plist 装在 `~/Library/LaunchAgents/`（**不在仓库内**）
  - `com.localbrain.daily-jobs.plist` 08:00 → `scripts/daily_jobs.sh`
  - `com.localbrain.backup-sync.plist` 09:00 → `scripts/sync-backups.sh`
  - `com.localbrain.monitor.plist` 09:30 → `scripts/um870_monitor.sh`
  - `com.localbrain.ops-engine.plist` → `scripts/ops_engine/`（5 分钟一周期只读观测）
  - ⚠ **物理绝对上限保护闸的关机顺序**（§5.39）：`CRITICALITY_RANK` ＝ `bot` → `vm` → `host` → **`infra`**；
    **`infra` 排在最后**（它守着唯一一份备份，无异地副本）⇒ 备份服务器**不会比执行池先死**。
    ⚠ 每种 `type` **必须**同时出现在 `thermal.thresholds` 与 `thermal.absolute.shutdown_c` 里 ——
    缺阈值 ⇒ 该类型在保护闸里**不设防**（`limits.get(type)` 为 None ⇒ 直接跳过 ⇒ 永不关机）。
    ⚠ `infra` 机器上**没有 VM** ⇒ 它的过温处理走「直连断电」，**不会**牵连别的宿主上的 VM（`host` 才会先卸 VM）
  - `com.localbrain.preseed-http.plist` 预置文件 HTTP 服务（8088，开机自启）
- 加载/重载：`launchctl load -w ~/Library/LaunchAgents/com.localbrain.<name>.plist`；日志在 `/tmp/localbrain-*.log`（**MBP 才有**）

### 本机（Mac mini）实际状态

- **没有** `com.localbrain.*` LaunchAgent、没有 `um870` 别名、没有 `id_ed25519_um870`、没有 `~/.localbrain-*` 标记文件、没有 `~/Results/localbrain/`
- `.secrets/` 只有 3 个文件：`pve-token` / `worker-token-101` / `worker-token-102`（`bot-passwords.txt` 不在此机）
- 本机在跑的 `com.local.*` LaunchAgent（⚠ **名单与总数都在快照册**（⚠ `config/runtime-snapshot.json`）· ⚠ **实时以 `bash scripts/mini_inventory.sh` 为准**）：⚠⚠⚥ **2026-11-09 21:0x 订正**（⚠ ⚠ **下面这份名单是【声明面】不是【在跑面】** —— ⚠ 实测 mini 的 `~/Library/LaunchAgents/` 里 `com.local.*` 已是 **0** 个，⚠ 但 **21 个仍在跑**（⚠ 它们的 plist 在 `dotfiles/launchd/` 与 `local-ops/launchd/`，⚠ **加载后 plist 被移走也照跑**）· ⚠ 另有 3 个在**系统域** `/Library/LaunchDaemons/`）：`cockpit-dashboard` / `decision-svc` / `disk-keepalive` / `dotfiles-drift` / `hot-tier-resilience` / `hot-tier-resilience-daily` / `magpie-backup-prune` / `magpie-webdav` / `studio-bridge` / `tc-doctor` / `work-agent.studio-pull-backup`
- 本机调度（⚠ **条数与构成都在快照册**（⚠ `config/runtime-snapshot.json`）· ⚠ **实时以 `bash scripts/mini_inventory.sh` 为准**）：⚠ **6** 条指向 `~/Workspace`（⚠ 由 omostation `scheduler-compile.py` 生成）· ⚠ **3** 条指向 `~/.local/bin`（⚠ Clash 带宽闸 ＋ 漂移巡检）· ⚠ **4** 条指向本仓 `~/Project/work-agent`
- 可连 SSH 别名（⚠ **逐台的可达性在快照册**（⚠ `config/runtime-snapshot.json`）· ⚠⚠⚥ **可达性是瞬时的**（⚠ 对面可能只是睡着了）⇒ ⇒ **以现场实测为准**（⚠ `ssh <别名> true`））
- **fleet-ops 仓**（`~/Project/fleet-ops`，2026-10-23 装）：多机运维单一事实源（`inventory/hosts.toml` ＋ 生成物），**跨 mini/MBP/单位网/云 VPS 共 29 台主机**（⚠⚠⚥ **2026-11-07 订正**：原文写「22 台」⇒ 那是 **2026-10-25 的旧数**（SSOT 当时 22→23）⇒ 此后清单随「bot 群纳管 / unit-studio 更名 / tencent-light-01 纳管 / KiwiVM 等」**自然长到 29**（⚠ **注意：是清单自己长出来的，不是本轮对账加的** —— 本轮 21:27 的对账只补别名与可达方式，**台数 29→29 未变**）⇒ ⇒ **权威台数与逐台备注看 `~/Project/fleet-ops/generated/INVENTORY.md`**（由清单自动生成的可读投影：29 台表 ＋ 域×状态汇总 ＋ 每台备注 ⇒ ⚠ **它不是第二个事实源**，要改机器还是改 `inventory/hosts.toml`）；本机装 2 个 LaunchAgent（`com.fleetops.cycle` 每 5 分钟采集 → `~/.local/state/fleet-ops/state.json` · `com.fleetops.logrotate`）—— ⚠⚠⚥ **2026-11-07 21:57 实测（旧的 2026-10-25 数字已作废）**：**采集 27 台**（⚠ 清单 29 台 ⇒ **`lab-gw-01`「设计中」与 `muse`「未纳管」不在采集范围** ⇒ ⚠ **不可达 ≠ 不存在**）⇒ **25 up / 1 down（`embp2014` ⇒ `ssh` 连接 100.65.44.118:22 超时）/ 1 skipped（`y7000p` ⇒ windows/optional）**；⚠ **`control-01` 磁盘 60% · `infer-01` 磁盘 54%**（⚠ 旧文写的「82–83% 已到 warn」是 2026-10-25 的数 ⇒ **已回落，别再照着那条报警**）。监控细节以该仓 README 为准，本仓不重复建
- **查实时状态用 `bash scripts/mini_inventory.sh`**，别用本文的快照

## 运行契约登记（本文提到的每个路径都有主机归属）

> **本文不再散落「路径即契约」的写法**：凡是路径型 token，必须在下表登记**主机归属**与**本机是否存在**。
> `tests/test_agents_md_contracts.py` 会校验：① 本文里出现的每个路径型 token 都在表内；② 标「本机存在＝是」的行在本机确实存在；③ **契约表里声明的【项数】必须等于该文件的静态 `def test_` 计数**（⚠ **§5.175 新增** —— ⚠ **这条是当场抓到两处真腐才立的**）。
> **新增路径时先加表，再写正文** —— 这条规则是防止「文档说谎」复发的闸。

<!-- contract-table:start -->
| 路径 | 主机 | 本机存在 | 说明 |
|---|---|---|---|
| `~/.ssh/config` | 双机 | 是 | SSH 别名清单；`um870` 别名**只在 MBP** |
| `~/.ssh/id_ed25519_um870` | MBP | 否 | 单位实验网 SSH 私钥，仅存 MBP，勿提交 |
| `~/.localbrain-bot-expected-offline` | MBP | 否 | 有意关机 bot 名单，掉线不告警 |
| `~/.funes/memory/chunks.lance` | MBP | 否 | funes 的记忆分块数据集（台账记 8.8 GB）；⚠ **mini 上不在** |
| `~/.gbrain/brain.pglite` | MBP | 否 | gbrain 的海马体后端（PGlite）；⚠ **mini 上不在** |
| `~/.workspace/data.db` | 双机 | 是 | cockpit 研究库（sqlite；⚠ **它自己的默认 home，不是 MCP 的 `WORKSPACE_ROOT`**） |
| `~/.localbrain-last-restore` | MBP | 否 | 最近一次 ISO 还原演练日期 |
| `~/Library/LaunchAgents/` | 双机 | 是 | LaunchAgent plist 安装目录（不在仓库内） |
| `/bin/bash` | 双机 | 是 | ⚠ **macOS 系统 bash 解释器**（⚠ **本仓明令不许用它取远端端口面** —— ⚠ 见「探测口径契约」第一条：⚠ 父进程是 bash 时 `netstat -an -p tcp` 会**静默返回空 TCP 表** ⇒ ⇒ **零报错假阴性**） |
| `/dev/tcp` | 双机 | 否 | ⚠ **bash 的伪设备**（⚠ **不是磁盘文件** ⇒ ⇒ 契约表里「本机存在＝否」）—— ⚠ 用它做**真连接复核**（⚠ `exec 3<>/dev/tcp/host/port` ⇒ ⇒ **不依赖 netstat 的第三条读法**） |
| `~/Results/localbrain/` | MBP | 否 | 逐任务 JSON 回执落盘位置 |
| `/tmp/localbrain-*.log` | MBP | 否 | MBP 上 LaunchAgent 的日志 |
| `/etc/pve/firewall/*.fw` | UM870 | 否 | PVE 防火墙；改前必须先 `scripts/security/pve-fw-backup.sh` |
| `/etc/network/interfaces` | 目标机 | 否 | 危险动作清单里的示例路径，改它需单独批准 |
| `$HOME/Project/work-agent` | 双机 | 是 | 脚本路径基准 |
| `~/Workspace` | 双机 | 是 | omostation 大脑仓；crontab 25 条指向它 |
| `scripts/rehearse_card_migration.py` | 双机 | 是 | **回灌预演**（§5.37）：在 **SSOT 副本**上真跑一遍 `cmd_migrate`；⚠ **会执行**被检查的代码 ⇒ 只在沙箱副本上跑、**不接 CI** |
| `scripts/respire_mbp_supervisor_watchdog.sh` | 双机 | 是 | **mini 侧看护**（2026-11-07）：每 5 分钟 SSH 到 MBP，按 pidfile ＋ `kill -0` 判 supervisor 在不在，不在就拉起；⚠ **MBP 的 crontab 写入已损坏**、gui 域 LaunchAgent 只在图形会话存在时才有 ⇒ 这条是那两层的兜底；⚠ 判据**不用 `pgrep -f`**（会匹配到调用它的那条命令行本身）；登记面在 omostation 的 `.omo/cron/registry.yaml`（`work-agent-respire-mbp-watchdog`） |
| `/Library/LaunchDaemons/com.tailscale.brew.plist` | MBP | 否 | ⚠ **MBP 的 Tailscale 开机自启凭据**（§5.79 第 1 环订正）—— **系统级 LaunchDaemon**（root 跑 · PPID=1）⇒ ⇒ **开机即起、不依赖图形登录** ⇒ ⇒ **这是「MBP 重启后我能连上」的三个前提之一**；⚠ **前提是 FileVault 已解锁**（`fdesetup status` → `FileVault is On.`）⇒ ⇒（详记于 git log） |
| `~/.omlx/admin_api_key` | studio | 否 | ⚠ **两台 studio 的 omlx admin key**—— ⚠ **它就是 `~/.omlx/settings.json` 的 `auth.api_key` 的落盘**（⚠ 实测两机指纹完全一致 ⇒ ⇒ **一把失守 ⇒ 两机同时失守**）；⚠ **只进 HTTP 头**（⚠ 不进 argv、不进日志、**不进回执**）⇒ ⇒ 回执只报「有没有」＋「权限」；⚠ **mini / MBP 上没有这个文件**（⚠ 那两台的 `~/.omlx/` 目录在，但没这个凭据文件） |
| `~/.local/share/work-agent/node-id` | studio | 否 | ⚠ **每机自持的节点身份**—— ⚠ **落它 ⇒ 健康回执的 `node_id_state` 才是 `PROVEN`**；⚠ **不落 ⇒ 只能取 `config/studio.json` 里那个声明值**（⚠ 那份配置随 release 下发到每台机 ⇒ ⇒ **两台机共用一个 id ⇒ 回执串机**）⇒ ⇒ 回执会把 `node_id_state=declared` ＋ `node_id_conflict=true` 报出来 |
| `scripts/project_check.py` | 双机 | 是 | **CI 的第一步**（§5.99）：计划 · 资料 · 候选代码与 **shell 语法**检查（⚠ **纯静态、不碰机器状态**）—— ⚠ **它是 CI 里唯一一步在 unittest 之前的 ⇒ ⇒ 本地跑它比跑 pytest 更早发现问题** |
| `scripts/model_gateway_probe.py` | 双机 | 是 | **网关声明自洽体检**（§5.43 / §5.50 · ⚠ `--mode offline` ⇒ 不联网）：⚠ 路由表引用的模型名必须在 `models` 里在（⚠ 否则报 `route_name_missing`）· ⚠ **死配置里的悬空引用报但【不判红】**（⚠ `#40` 决议 2026-11-13 ⇒ 落在 `dead_config_drift` 里照实报）· ⚠ **模型归属层**（§5.50）（详记于 git log） |
| `scripts/compute_capability_probe.py` | 双机 | 是 | **算力声明自洽体检**（⚠ `--fail-on-registry-drift`）：⚠ 比对算力登记表与实物索引 ⇒ ⇒ **声明与实物对不上就红** |
| `scripts/goal_vision_probe.py` | 双机 | 是 | **目标/愿景声明自洽体检**（⚠ `--fail-on-vision-drift --fail-on-ledger-drift --fail-on-meter-drift --fail-on-claim-drift`）：⚠ 四面各自判（⚠ **不许折**） |
| `scripts/plan_coverage_probe.py` | 双机 | 是 | **方案自审**（§5.168 · ⚠ `--fail-on-plan-drift`）：⚠ **读数式地查「文档有没有说谎」**—— 声明的条数对不上实际 · 引用的文件不存在 · 探针没在 AGENTS.md 登记 · 探针没有合同测试 · §7/§8 结构与出处 ⇒ ⇒ **⚠ 它不在 `unittest discover` 里** ⇒ ⇒ **只跑 pytest 会漏掉它**（⚠ **2026-11-08 实测：本地 pytest 全绿 ＋ CI 红，就是这条**） |
| `scripts/bot_dispatch_probe.py` | 双机 | 是 | **bot 派单注册自洽体检**（⚠ `--mode offline --fail-on-registry-drift`）：⚠ 派单注册表与实际可派单目标是否对得上 |
| `scripts/volume_role_audit.py` | mini | 是 | **外置卷角色与依赖体检**（⚠ 2026-11-10 新增 · ⚠ §11.16 卷角色收敛）：⚠ **卷名不是身份、UUID 才是** ⇒ ⇒ 判「角色 ↔ UUID ↔ 挂载点 ↔ 依赖」⇒ ⇒ **改名没改声明**判红 · ⚠ **读不到 ≠ 坏了**判不可判 · ⚠ **台账没登记 ≠ 台账腐**判信息 · ⚠ **只读**（⚠ 不走 shell · ⚠ 无写动作）· ⚠⚠⚥（详记于 git log） |
| `scripts/fleet_observe.py` | 双机 | 是 | **资产登记体检**（⚠ CI 步骤名是「against its own invariants」）：⚠ 把采集到的实物与登记的资产表对账 ⇒ ⇒ **登记与实物对不上就报出来** |
| `scripts/local_ci_mirror.sh` | 双机 | 是 | **本地镜像 CI 的可执行入口**（⚠ **交 PR 前跑一遍可省一轮往返**）—— ⚠ 它跑的是 **CI 的两个面**：① **测试面**（⚠ `unittest discover`）＋ ② **脚本面**（⚠ **9 个步骤【不在】`unittest discover` 里** ⇒ ⇒ **只跑 pytest 会漏掉它们** ⇒ ⚠ **2026-11-08 实测：本地 pytest 全绿 ＋ CI 红，就是漏了这一面**）· ⚠ **只读/离线**（⚠ 不写仓库、不碰机器状态）· ⚠ **它把【已知本机/CI 差异】单独列出**（⚠ 那一类在 CI 上恒绿 ⇒ ⇒ **它们的绿没有信息量** ⇒ ⇒ 不该混进失败数） |
| `tests/test_bounded_read_semantics_contract.py` | 双机 | 是 | **有界读的【语义等价】合同**（**5 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 5 项** ⇒ ⇒ **两个口径一致**））：⚠ **补的是仓里已有那层的另一半** —— ⚠ AST 层（⚠ `test_bounded_subprocess_contract.py`）钉的是**形状**（⚠ 忘了杀 ⇒ 红）⇒ ⇒（详记于 git log） |

| `scripts/respire_mbp_external_volume_recheck.sh` | 双机 | 是 | ⚠ **mini 侧的一键复验包装**（2026-11-07 新增）—— **轮询等 MBP 重启回来**（最多 12 分钟）→ **再等 60 秒让外置设备重新枚举完** → 转调上面的复验脚本；⚠ **在 mini 上跑**（它是 SSH 客户端侧的东西）⇒ 契约表里它是「双机存在」但**功能只对 mini 有意义** |
| `scripts/respire_mbp_external_volume_check.sh` | 双机 | 是 | ⚠ **MBP 外置介质复验脚本**（⚠ **脚本文件两台机都有，但只在 MBP 上跑** —— mini 侧用 `ssh mbp` 转发）（2026-11-07 15:20 新增）—— 跑在 **MBP 上**（mini 用 `ssh mbp` 转发）：**按物理盘型号**列盘（⚠ 设备号会漂）· **裸 `open()` 判定卷还卡不卡**（核心判据：卡死的卷 `open()` 永不返回 ⇒ 探针**必须带硬超时**）· 挂载后再判（详记于 git log） |
| `scripts/respire_mbp_external_volume_reset.sh` | 双机 | 是 | ⚠ **MBP 外置介质复位脚本**（2026-11-07 19:00 新增）—— 跑在 **MBP 上**且**必须 root**（`pmset schedule wake` / `pmset sleepnow` 要 root）：**先卸掉挂死的外置物理卷**（按 `BusProtocol` 判据，不误卸磁盘映像）→ **`pmset schedule cancelall` 清掉旧唤醒事件**（⚠ **语法不带参数**）→（详记于 git log） |
| `~/.local/log/` | 双机 | 是 | local-ops cron 日志目录 |
| `~/.rsrs/respire-credentials.env` | 双机 | 是 | ⚠ **Respire 的账号凭据**（600 明文 · 键 `addr`/`user`/`login_pass`/`super_pass`）—— ⚠⚠⚥ **含口令，绝不提交**；⚠ **master password 不在钥匙串里** ⇒ supervisor 从这里读它注入 `RSRS_SUPER`/`RSRS_PASS` ⇒ ⇒ **记忆链路的常驻 runtime 不依赖图形会话**（⚠ 但**登录钥匙串**没它 ⇒ **无图形会话时钥匙串是锁着的** ⇒ `rsrs` 的 CLI 级探针**不可判定**，见 §5.79 第 5 环） |
| `scripts/respire_mbp_headless_proxy.sh` | 双机 | 是 | ⚠ **无头代理守护脚本**（2026-11-07 20:37 新增）—— 跑在 **MBP 上**（mini 侧只是 SSH 客户端）：用 Homebrew 的 mihomo 内核**脱离 GUI 接管 7890** ⇒ 让 `tailscaled` 连得上控制面；⚠ 配置沿用 ClashX 自己的**静态出口**配置（**不联网拉订阅**）· `tun` 关闭（不抢 utun）· `external-controller` 改到 9091（不与 ClashX 抢 9090）；⚠ **ClashX Meta GUI 一出现就自动让位退出**（1 秒粒度） |
| `~/.local/bin/mbp-headless-proxy.sh` | MBP | 否 | 上面那个脚本在 MBP 上的部署副本（⚠ **与仓内副本 sha256 逐字相同** ⇒ 仓内是权威） |
| `~/.config/clash/profiles/work.yaml` | MBP | 否 | ⚠ **Clash 的静态出口配置**（⚠ **没有 `proxy-providers`** ⇒ 无需联网拉订阅 ⇒ **无图形会话也能起**）· `mixed-port: 7890`（**正好等于系统代理指向的端口**）· `tun.enable: false` · `dns.listen: 127.0.0.1:6053`（⚠ **非 root 可绑** ⇒ 不需要 sudo） |
| `/opt/homebrew/bin/mihomo` | MBP | 否 | ⚠ **MBP 上 Homebrew 装的 mihomo 内核（1.19.33）** —— ⚠⚠⚥ **ClashX Meta 的 App 包里【没有】独立内核**（它的内核**内嵌在 GUI 进程里** ⇒ 没有图形会话它就绑不上 7890）⇒ ⇒ **这个二进制才是「代理能在无图形会话下起来」的支点** |
| `~/.local/share/mbp-headless-proxy.log` | MBP | 否 | 无头代理的运行日志（启动 / 让位 / 退出） |
| `/Applications/magpie.app` | 双机 | 是 | ⚠ **magpie 应用**（GUI 壳 ＋ 内置网关）—— ⚠ **GUI 版由 Aqua 域 LaunchAgent 拉起**（`com.yetone.magpie` · `LimitLoadToSessionType=Aqua`）⇒ ⇒ **无图形会话 ⇒ 它起不来** ⇒ ⇒ 它提供的 **`127.0.0.1:3425` 网关就没人** ⇒ ⇒ **claude 直接 ECONNREFUSED**（§5.79 第 5 环）⇒ ⇒ **解法是 `magpie serve`**（只跑网关、不需要桌面） |
| `~/.claude/settings.json` | 双机 | 是 | ⚠ **claude 的配置**（⚠⚠⚥ **含 `ANTHROPIC_AUTH_TOKEN`，绝不提交**）—— ⚠ `ANTHROPIC_BASE_URL` 指向 **`http://127.0.0.1:3425`**（magpie 网关）⇒ ⇒ **magpie 没起 ⇒ claude 必然 ECONNREFUSED**（⚠ **这不是被墙** —— 同机直连 `api.anthropic.com` 实测能到服务端） |
| `~/dotfiles/bin/magpie-gateway-ensure.sh` | 双机 | 是 | ⚠ **magpie 网关自愈脚本**（**真源在 dotfiles 仓**，本仓不另造一份）—— 拉起无头网关并**轮询等就绪**；⚠⚠⚥ **2026-11-07 21:20 订正**：旧实现是「起 `magpie tui` → `sleep 2` 就判就绪」⇒ **必然判失败** ⇒ 守护每 60s 重拉 ⇒ **端口永远起不来** ⇒ 这才是「脚本明明在位、网关却一直是死的」的真因（**脚本在位 ≠ 起得来**）⇒ 现在默认用（详记于 git log） |
| `~/dotfiles/bin/magpie-gateway-supervise.sh` | 双机 | 是 | ⚠ **magpie 网关守护循环**（真源同在 dotfiles · 60s 脱离式）—— ⚠ **MBP 的 launchd user 域 bootstrap 报 EIO / gui 域报 125 / crontab 写入报 EINTR ⇒ 三条常规自启路径都不可用** ⇒ ⇒ 靠**脱离式循环** ＋ 本仓 mini 侧看护（兜底通道 `ssh -J studio-01` ⇒ 不依赖 Tailscale）保这条链 |
| `~/.local/bin/magpie-gateway-supervise.sh` | MBP | 否 | 上面那个脚本在 MBP 上的软链（⚠ **mini 不需要** —— 它有 GUI 版 magpie，3425 由 GUI 托管） |
| `~/.local/bin/` | 双机 | 是 | 本机可执行入口（`clash-*.sh` 等） |
| `~/.config/l4-kernel/` | MBP | 否 | Documents 域清单的投影之一（真源在 `@公共/_control/`）；**只在 MBP 上**，mini 没有 |
| `~/Documents` | 双机 | 是 | 知识库根；`KOS_L4_ROOT` 与 cockpit `L4_DOCUMENTS_ROOT` 默认都指向它 |
| `/usr/bin/python3` | 双机 | 是 | macOS 系统解释器（3.9.6）；脚本用系统 Python 是为绕开本地网络隐私的代码签名归属 |
| `/Volumes/Model` | mini | 是 | ⚠ **mini 侧今天实测在**（2026-11-10 14:2x `diskutil info` ⇒ **APFS · USB · 1.0 TB · SSD · UUID `9AD4869E-03A0-4B0D-AE0E-FCFB81F5D739`**）· ⚠⚠⚥ **⚠ MBP 上也有一个同名 `/Volumes/Model`**（⚠ **Lexar NM1090 PRO 2 TB · PCIe · 容器 `disk7`**）⚠（详记于 git log） |
| `/Volumes/Data` | mini | 是 | ⚠⚠⚥ **⚠ 2026-11-12 21:3x 实测：⚠ 此刻【未挂载】**（⚠ `diskutil list external physical` 只认出 `disk6`＝1.0 TB 那块 ⇒ ⇒ **2 TB 盘不在系统视野里** ⇒ ⇒ `diskutil info` 读不到 ⇒ ⇒ **不是「坏了」，是「不在线」**）· ⚠ **成因**：⚠ fleet-ops 台账 `control-01.notes` 记「⚠（详记于 git log） |
| `/Volumes/Lex` | mini | 否 | ⚠ **⚠ 2026-11-10 14:47 已不存在** —— ⚠ **原地改名为 `/Volumes/Data`**（⚠ 用户拍板「原地改卷名, 内容不动」· ⚠ **UUID 不变** · ⚠ **数据指纹逐项相同**：⚠ 759,099 文件 / 19,540,128 KB）⇒ ⇒ **这一行留着是为了让正文里的历史叙述仍然有归属**（⚠ §5.79 那段记的是改名前的实况）⇒ ⇒ **本机存在＝否**（⚠ 契约表不许说谎） |
| `/Volumes/Model/LMStudio/**` | MBP | 否 | ⚠ **App 软链指向的权重根**（§5.78）—— 断链的父目录多在**作者目录不存在**处（`FileNotFoundError` ⇒ **可判定为断链**，不是「不可判」）· ⚠⚠⚥ **2026-11-10 订正**：那句「**mini 侧的对应软链已改指 `/Volumes/Lex/omlx-weights/**`**」**已腐** —— ⚠ **今天实测 mini 上那 30 条 git 跟踪软链（详记于 git log） |
| `~/.local/share/omlxc/releases/v3.0.14/app-models` | MBP | 否 | ⚠ **oMLX App 的模型根**（§5.78）—— **机器本地投影**（故意 `.gitignore`）⇒ ⇒ **只报告它的状态，不许当权威**（权威是仓库那份 `models-active/`） |
| `~/.lmstudio/models` | 双机 | 是 | LM Studio 的模型目录（**内部盘**）⇒ ⇒ **LM Studio 那条路不依赖外置卷**（§5.78） |
| `~/omlx/app-models` | mini | 是 | ⚠ **mini 的 oMLX App 模型根**（§5.78）—— ⚠ **与 MBP 的 `~/.local/share/omlxc/releases/*/app-models` 形态不同** ⇒ ⇒ **探针必须读 `settings.json` 的字段、不许硬编码路径** |
| `/var/log/fsck_apfs_error.log` | 双机 | 是 | ⚠⚠⚠ **APFS 取证日志**（§5.79）—— ⚠ **名字骗人：里面全是 `result=0` 的行** ⇒ ⇒ **判据只能看内容**；⚠ **判据必须按卷 UUID**（⚠ **`/dev/rdiskN` 会漂**） |
| `/Volumes/Macintosh HD` | 双机 | 是 | ⚠ **启动卷的软链别名**（指向 `/`，§5.79）⇒ ⇒ **它不是「另一个卷」** ⇒ ⇒ **软链一律跳过**（否则同一块盘被数成两个） |
| `/Volumes/MODEL-STORE` | MBP | 否 | ⚠ **MBP 的 USB 外置卷名**（§5.79 第 1 环订正）—— 物理盘 = **RTL9210B-CG · USB**（⚠ 设备号会漂 ⇒ **判身份按物理盘**）· ⚠⚠⚥ **2026-11-07 实测：与 PCIe 那块同样卡在目录 `open()`** ⇒ ⇒ **判「设备坏了」之前必须先在同一台机上打健康对照** |
| `/Volumes/USBDISPLAY` | MBP | 否 | ⚠ **MBP 的 USB 显示适配器小卷**（§5.79 第 1 环订正）—— ⚠⚠⚥ **2026-11-07 实测：它也卡在目录 `open()`** ⇒ ⇒ **它与两块 2TB SSD 毫无关系却同症状** ⇒ ⇒ **这是「物理外置介质这一层」的统一故障，不是「盘坏了」** |
| `/Volumes/ThinkRail` | MBP | 否 | ⚠ **MBP 的 Disk Image 协议卷**（§5.79 第 1 环订正）—— ⚠⚠⚥ **2026-11-07 实测：它的目录 `open()` 正常** ⇒ ⇒ **它是「非物理外置」的对照组** ⇒ ⇒ **内盘 + 磁盘映像都正常、只有物理外置盘卡** |
| `/var/log/fsck_apfs.log` | 双机 | 是 | ⚠ **APFS 检查详情日志**（§5.79）—— ⚠ **按 `rdiskN` 分行，而编号会漂** ⇒ ⇒ **只能当辅助证据**（权威归属按 UUID） |
| `/opt/homebrew/bin/python3.13` | 双机 | 是 | Homebrew 的 **3.13** 解释器（mini **3.13.16** / MBP **3.13.17**）—— ⚠ **规划「入口层」在 MBP 上解析到的就是它**（`interpreter_verdict=OK`），而 **mini 上解析到 `/usr/bin/python3`（3.9.6）⇒ `TOO_OLD`** ⇒ **同一个入口两机一活一死**（§5.57 · 推广规则第一百零四版） |
| `/usr/bin` | 双机 | 是 | cron / launchd 的**搜索路径首段**（`channel_probe` 用它解析裸 `python3`）⇒ ⚠⚠ **它的 `python3` 版本因机器而异**（macOS 3.9.6 · Ubuntu 3.12）⇒ **判定不许依赖它** ⇒ 路径**可注入**（§5.52） |
| `~/.localbrain-*` | MBP | 否 | `~/.localbrain-bot-expected-offline` 与 `~/.localbrain-last-restore` 的通配写法 |
| `~/.kems-pilot/` | mini | 是 | kems 蒸馏链的**数据面**（`domains/<域>/instances.yaml` ＋ `evidence/`）；**只在 mini 上存在**（MBP 无此目录），且**无调度**（crontab 35 条里 0 条跑它） |
| `/etc/machine-id` | bot | 否 | 逐机身份的**地面真值**；bot 派工端探针 `--probe-ssh` 只读它（**默认关** —— bot 的登录通道当前是断的） |
| `~/.config/omlxc/config.toml` | 双机 | 是 | omlxc 守护进程的**路由表**（模型→落点→后端），是模型层「声明的表」；⚠⚠⚠ **2026-10-24 07:22 起 mini 上也有了**（另一条并发会话在 mini 上重装了 omlxc，留有 `config.toml.pre-rebuild-20261024T073412` / `config.toml.prebaseline-20261024T072352` 备份）⇒ **原「只在 MBP 上」的声明已过期**；⚠ **两台各有一份，内容不同** ⇒ 读数必须按机器取 |
| `~/.config/omlxc/state.db` | 双机 | 是 | omlxc 的**请求账**（§5.42）—— `request_metrics`（近 24h 成功率）＋ `route_audits`（拒因）；⚠ **只读**（**`mode=ro`**，WAL 库不能 `immutable=1`）；⚠⚠⚠ **2026-10-24 07:37 起 mini 上也有了**（随那次第重装一并出现）⇒ **原「只在 MBP 上」的声明已过期**；⚠ **两台各有一份，读数不同源** ⇒ **跨机对账前先确认读的是哪台** |**只在 MBP 上** |
| `~/.claude.json` | 双机 | 是 | MCP 注册清单（**kos / gbrain / cockpit / funes** 四个记忆入口的声明处）；**读数必须按机器取** —— ⚠ **2026-10-26 实测：两台的 `mcpServers.kos.env.KOS_HOME` 都指向 `~/Workspace/data/kos`，且两处都存在** ⇒ ⇒ ⚠ **「一份存在一份不存在」这句已过期** ⇒ **两台仍须分别取数**（mini **1102 篇** / MBP **29,682 篇**） |
| `~/.kos` | MBP | 否 | KOS 索引的**包默认 home**（`kos-index.sqlite`）—— ⚠ **2026-10-26 实测（mini）：mini 上已不存在** ⇒ **两台机的 `~/.claude.json` 都把 `KOS_HOME` 指向 `~/Workspace/data/kos`** ⇒ **包默认 home 已不在 MCP 读取路径上**；⚠ **MBP 上仍在**（`kos-index.sqlite` **213 MB / 13,588 篇**，mtime **2026-10-13** ⇒ ⚠ **已 13 天没更新**）⇒ ⇒ 📌 **活索引见下一行** |
| `~/Workspace/data/kos` | 双机 | 是 | KOS 索引的**当前 MCP 读取路径**（`~/.claude.json` → `mcpServers.kos.env.KOS_HOME`）· 索引文件 `kos-index.sqlite` —— ⚠ **2026-10-26 实测（mini）**：**13.8 MB**（mtime 2026-10-25 20:34）⇒ **已索引文档 1102 篇**（`documents` 表存在）· ⚠ **MBP 同路径 382 MB / 29,682 篇**（mtime 2026-10-23 10:55）⇒ ⇒ ⚠ **「mini 空壳（0 篇）」这句已过期** —— mini 现在有活索引 |
| `~/Project/fleet-ops/generated/volumes.json` | 双机 | 是 | **外置卷角色台账的投影**（⚠ 2026-11-10 由 `tools/inventory_gen.py` 从 `inventory/hosts.toml` 的 `[[volume]]` 段生成 ⇒ ⇒ **请勿手改**）：⚠ **角色 → UUID → 挂载点 → 依赖面**（⚠ **UUID 才是身份** · ⚠ 挂载点会随改名漂）⇒ ⇒ **卷角色台账的唯一真源在 fleet-ops**（⚠ 本仓**不许**再存第二份 ⇒ ⚠ ）（详记于 git log） |
| `config/machine-anchors.json` | 双机 | 是 | **机器锚点表**（§5.40）：跨线的「同一台机器」判定基准 —— `asset_id` ⇄ `fleet_name` ⇄ `hostname` ⇄ **物理身份**（machine-id / IOPlatformUUID）⇄ 端点；**只读、不授予任何动作** |
| `~/.config/omlxc/omlxcd.sock` | MBP | 否 | omlxcd 的 **Unix socket API**（§5.43 第 6 层读数源：只 `GET` `/api/v1/models`）—— ⚠ **绝不调** `/models/{id}/load`、**绝不调** `routes/plan`（后者可能触发按需加载 ⇒ **有副作用**）⇒ 有合同测试钉住；**只在 MBP 上** |
| `~/.local/share/uv/tools/omlxc/lib/python3.13/site-packages/omlxc/adapters/omlx_app.py` | 双机 | 是 | **版本兼容上界就在这个文件里**（§5.44）：`DEFAULT_MINIMUM_VERSION` / `DEFAULT_MAXIMUM_VERSION` —— ⚠ **改了必须重启 `com.omlxc.daemon` 才生效**；⚠⚠⚠ **2026-10-24 07:22 起 mini 上也有了**（另一条并发会话在 mini 上重装了 uv 工具）⇒ **原「只在 MBP 上」的声明已过期**；⚠ **实测两台上界都已是 `(0, 8, 0)`**（MBP 是手改的，mini 是重装带来的）⇒ **「手改已装包」的补丁不再只在一台** |
| `~/Workspace/projects/omlxc/src/omlxc/adapters/omlx_app.py` | 双机 | 是 | **同一个文件的源码仓副本**（两台各一份）—— ⚠⚠⚠ **2026-10-24 实测：两台上界都已是 `(0, 8, 0)`** ⇒ **「§5.44 只改了 MBP 那份、mini 那份仍是 `(0, 7, 0)`」这句话已过期**（mini 那份随那次第重装一并更新） |
| `tests/test_data_class_audit.py` | 双机 | 是 | **「知识摄入与索引必须带 `data_class`」体检的合同测试**（§5.142 · **59 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 59 项** ⇒ ⇒ **两个口径一致** · ⚠ **§5.160 新增 3 项**：⚠ **读不到时域名单不许折成空列表** ＋ ⚠ **家庭域暴露判据**））：⚠ **hermetic**（⚠ 夹具自带假协议契约 ＋ 假方）（详记于 git log） |
| `tests/test_gate_semantics_audit.py` | 双机 | 是 | **「门禁面的退出码语义」体检的合同测试**（§5.143 · **48 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 48 项** ⇒ ⇒ **两个口径一致**））：⚠ **hermetic**（⚠ 夹具自带假探针 ＋ 假人工表 ＋ 假基线 ⇒ ⇒ **不读真仓、不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）· ⚠ **夹具的码必须互不相同**（⚠ 否则换位）（详记于 git log） |
| `tests/test_domain_boundary_audit.py` | 双机 | 是 | **「两域边界对账」体检的合同测试**（§5.144 · **77 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 77 项** ⇒ ⇒ **两个口径一致**））：⚠ **hermetic**（⚠ 夹具自带假注册表 ＋ 假台账 ＋ 假外仓 ⇒ ⇒ **不读真仓、不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）· ⚠ **尺子够不着用【行为探针】判**（⚠ 不写死尺）（详记于 git log） |
| `tests/test_declared_count_audit.py` | 双机 | 是 | **「散文里的条数声明」体检的合同测试**（§5.149 · **92 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 92 项** ⇒ ⇒ **两个口径一致**））：⚠ **hermetic**（⚠ 夹具自带假文档 ＋ 假注册表 ＋ 假锚点表 ＋ 假端口表 ＋ 假节点表 ⇒ ⇒ **不读真仓、不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）· ⚠（详记于 git log） |
| `config/runtime-snapshot.json` | 双机 | 是 | **本机运行态快照册**（§5.163 · ⚠ **机器相对** · ⚠ **每个数带机器归属 ＋ 测量时刻**）：⚠ **AGENTS.md 正文里的运行态数字全部搬到这里**（⚠ 「快照必腐」⇒ ⇒ 正文里的数一定会腐 ⇒ ⇒ 正文只留指针 ＋ 自查命令）· ⚠ **实测：本册写下后 18 分钟就被追平**（⚠ 19:55 装了 `com.fleetops.magpie-audit`） |
| `scripts/runtime_snapshot_audit.py` | 双机 | 是 | **运行态快照体检**（§5.163 · ⚠ **只读 · 非探针** · ⚠ **不加判红面** ⇒ ⇒ **探针数仍 13 · 门禁面仍 41**）：⚠ 把快照册与实物对账 ⇒ ⇒ **INTACT / DRIFT / UNJUDGEABLE**（⚠ 不可判 ≠ 没坏）· ⚠ **机器相对**（⚠ 对不上机器 ⇒ ⇒ 不可判）· ⚠ **SSH 可达性只出读数不判漂**（⚠ 瞬时量）· ⚠ **探测失败 ⇒ 「读不到」≠「不可达」**（⚠ 三桶不许折成两桶） |
| `tests/test_runtime_snapshot_audit.py` | 双机 | 是 | **运行态快照体检的合同测试**（§5.163 · **33 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 28 项** ⇒ ⇒ **两个口径一致**）· ⚠ **hermetic** · ⚠ 夹具自带假册子 ＋ 假机器态 ⇒ ⇒ **不读真机** ⇒ ⇒ **两台机跑出来的数必须一样**）：⚠ **四态不许折**（⚠ 声明缺字段 / 实测读不到 ⇒ ⇒ ）（详记于 git log） |
| `scripts/daily_readings.py` | 双机 | 是 | **只读体检的读数包**（§5.164 · ⚠ **只产读数 · 不判红** · ⚠ **非探针** ⇒ ⇒ **探针数仍 13** · ⚠ **清单里不带任何 `--fail-on-*`** ⇒ ⇒ **门禁面仍 41**）：⚠ **仓里一大批只读体检从没有入口调过**（⚠ #80 / #81 / #86 那个洞）⇒ ⇒ ⚠ **本脚本是那个入口** —— ⚠ **44 条体检各跑一遍**（⚠ 2026-12-08：43 → 44，＋ `pve_backup_integrity_audit`）（详记于 git log） |
| `scripts/daily_reading_coverage_audit.py` | 双机 | 是 | **「日常入口的覆盖面」体检**（§5.168 · ⚠ **只读 · 不判红** · ⚠ **非探针** ⇒ ⇒ **探针数仍 13** · ⚠ **不带任何 `--fail-on-*`** ⇒ ⇒ **门禁面仍 41**）：⚠ **清单是手写的 ⇒ ⇒ 而它已经和实物对不上了**（⚠ 实测：⚠ 候选 34 · 清单 29 ⇒ ⇒ **4 条候选一个都没被认领**）⇒ ⇒ ⚠（详记于 git log） |
| `tests/test_daily_reading_coverage_audit.py` | 双机 | 是 | **「日常入口的覆盖面」体检的合同测试**（§5.168 · **45 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 45 项** ⇒ ⇒ **两个口径一致** · ⚠ **§5.169：30 → 40 → 45**）· ⚠ **hermetic**（⚠ 夹具自带假候选集 ＋ 假清单 ＋ **假仓根** ⇒ ⇒ **不读真仓、不读机器状态** ⇒ ⇒ ））（详记于 git log） |
| `scripts/studio_facts_collect.py` | 双机 | 是 | **两台 studio 的【只读事实采集器】**：⚠ 经 SSH 采「身份（⚠ 含 `io_platform_uuid`）＋ 监听 ＋ 监管 ＋ 三仓 HEAD ＋ 凭据文件的存在性/权限/大小」⇒ ⇒ **远端一个字都不改**（⚠ 只跑 ）（详记于 git log） |
| `scripts/studio_ledger_anchor_audit.py` | 双机 | 是 | **「台账锚点 vs 实测」的对账体检**：⚠ **它补的是既有链条上【缺的那一环】**（⚠ 前两条对账链比的都是【声明 × 声明】⇒ ⇒ **实物一直不在端点那条链里**）⇒ ⇒ **本条＝台账 × 机器上的实测事实** · ⚠（详记于 git log） |
| `tests/test_studio_facts_collect.py` | 双机 | 是 | **「只读事实采集器」的合同测试**（**39 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 39 项** ⇒ ⇒ **两个口径一致** · ⚠ 2026-11-09 28 → 31 · ⚠ **2026-11-10 31 → 39**）· ⚠ **hermetic**（⚠ 夹具自带假远端输出 ＋ 假 runner ⇒ ⇒ **不连任何机器** ⇒ ⇒ *））（详记于 git log） |
| `tests/test_studio_ledger_anchor_audit.py` | 双机 | 是 | **「台账锚点 vs 实测」对账体检的合同测试**（**26 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 26 项** ⇒ ⇒ **两个口径一致**）· ⚠ **hermetic**（⚠ 夹具自带假锚点表 ＋ 假端点台账 ＋ 假实测事实 ⇒ ⇒ **不读真仓、不连机器**））：⚠ **四态不许折**（⚠ 不可达 ⇒ 那一台**不许**被折成「它没有这些服） · 只读（详记于 git log） |
| `scripts/readings_receipt_audit.py` | 双机 | 是 | **「读数包」的回执**（§5.169 · §5.170 · **§5.173** · ⚠ **只读 · 不判红** · ⚠ **非探针** ⇒ ⇒ **探针数仍 13** · ⚠ **不带任何 `--fail-on-*`** ⇒ ⇒ **门禁面仍 41**）：⚠ **「有读数、没回执」那一半**（⚠ §5.164 ⑤ 自己写下的那句话）⇒ ⇒ ⚠ **逐条比【状态 ＋ 读数摘要】** ⇒ ⇒ **「自上一次以来哪个体检变了」**· ⚠（详记于 git log） |
| `tests/test_readings_receipt_audit.py` | 双机 | 是 | **「读数包」的回执的合同测试**（§5.169 · §5.170 · **§5.173** · **§5.177** · **53 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 53 项** ⇒ ⇒ **两个口径一致** · ⚠ **§5.170：19 → 34 · §5.173：34 → 47 · §5.177：52 → 53**）· ⚠ **hermetic**（⚠ ））（详记于 git log） |
| `scripts/readings_trend_audit.py` | 双机 | 是 | **「回执报的『变了』能不能当趋势看」体检**（§5.173 · ⚠ **只读 · 不判红** · ⚠ **非探针** ⇒ ⇒ **探针数仍 13** · ⚠ **不带任何 `--fail-on-*`** ⇒ ⇒ **门禁面仍 41**）：⚠ **「有读数、没回执」那半的治法**（⚠ §5.170 遗留的结项）· ⚠ **它是【回执的消费者】**（⚠ 直接调回执 ⇒ ⇒ **不许自己重算一遍** ⇒ ⇒ 那是复制）· ⚠（详记于 git log） |
| `tests/test_readings_trend_audit.py` | 双机 | 是 | **「回执报的『变了』能不能当趋势看」体检的合同测试**（§5.173 · **18 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 18 项** ⇒ ⇒ **两个口径一致**）· ⚠ **hermetic**（⚠ 夹具自带假包 ＋ 临时目录 ⇒ ⇒ **不读真包、不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**））：⚠ **两个维度不许折** · ⚠（详记于 git log） |
| `scripts/suite_denominator_audit.py` | 双机 | 是 | **「套件分母」体检**（§5.174 · ⚠ **只读 · 非探针** · ⚠ **不加判红面** ⇒ ⇒ **探针数仍 13 · 门禁面仍 41**）：⚠ **「套件全绿」是一个【分母不明】的绿**（⚠ §5.151：⚠ **CI 上到底跑了多少条断言从来没被查过**）· ⚠ **两把尺子量的不是同一件事**（⚠ §5.151 那把只认装饰器 ⇒ ⇒ **方法内 `self.skipTest()` 它一条都看不见** ⇒ ⇒ ）（详记于 git log） |
| `tests/test_suite_denominator_audit.py` | 双机 | 是 | **「套件分母」体检的合同测试**（§5.174 · **54 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行是 45 项** · ⚠ **差值来源：夹具字符串常量里 9 个假 `def test_` 被静态计数算进去** ⇒ ⇒ **两个口径的差是已知的**）· ⚠ **hermetic**（⚠ 夹具自带假仓根 ＋ 假声明文件 ＋ 假工作流 ＋ 假依赖模块 ＋ ））（详记于 git log） |
| `tests/test_state_dir_hermeticity.py` | 双机 | 是 | **「合同测试不许写真实状态目录」的合同测试**（§5.170 · **5 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 5 项** ⇒ ⇒ **两个口径一致**）· ⚠ **hermetic**（⚠ 只读 `tests/` 源码 ⇒ ⇒ **不跑体检、不写东西**））：⚠ **⚠ 这是 §5.170 的复盘量出来的洞**（⚠ 真包目录里有 **2 份包来自临时树** ⇒ ）（详记于 git log） |
| `tests/test_daily_readings.py` | 双机 | 是 | **只读体检读数包的合同测试**（§5.164 · **43 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 42 项** ⇒ ⇒ **两个口径一致** · ⚠ **§5.168：24 → 28 · §5.169：28 → 38**）· ⚠ **hermetic**（⚠ 夹具自带假体检 ＋ 假 runner ⇒ ⇒ **不读真仓、不读机器状态** ⇒ ⇒ ））（详记于 git log） |
| `scripts/documents_change_audit.py` | 双机 | 是 | **知识域的变更对账**（§5.165 · ⚠ **只读 · 不判红** · ⚠ **非探针** ⇒ ⇒ **探针数仍 13** · ⚠ **不带任何 `--fail-on-*`** ⇒ ⇒ **门禁面仍 41**）：⚠ **知识域的存量变动没有账**（⚠ §5.159 实测两次作业改了 `~/Documents/@工作文档` ⇒ ⇒ **omostation 事件账本 0 行**）⇒ ⇒ ⚠ **没有账 ⇒ 任何「变了」都只能靠【快照 / 时间戳 / 目录 mtime】反推** ⇒ ⇒ ⚠ **本脚本是那本「逐文件可对账的清单」**（⚠ USER-ACTIONS #117 的 ②）· ⚠ **两半并排才「逐条对得上」**（⚠ omostation 那一侧记「谁在什么时候动了这个域」· ⚠ 本仓这一侧记「到底哪些文件变了」）· ⚠ **四态不许折**（`COMPARED` / `BASELINE_WRITTEN` / `UNJUDGEABLE` / `DEGRADED`）· ⚠ **「第一次」不许折成「对上了」**（⚠ 没有上一次时那句话是**假话**）· ⚠ **基线落仓外** `~/.local/state/work-agent/baselines/unit-domain/`（⚠ 不进仓 ⇒ ⇒ 不触发「未复核报告入库」那条）· ⚠ **退出码不承载红不红** · ⚠ **差值清单封顶而计数不封顶**（⚠ §5.168：⚠ 清单封顶 **200** 条 ＋ **截断逐项写明** ⇒ ⇒ 不许静默截）
| `tests/test_documents_change_audit.py` | 双机 | 是 | **知识域变更对账的合同测试**（§5.165 · **41 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 41 项** ⇒ ⇒ **两个口径一致** · ⚠ **§5.168：32 → 41**）· ⚠ **hermetic**（⚠ 夹具自带假注册表 ＋ 假域目录 ＋ 假账本 ⇒ ⇒ **不读真仓、不读真机器** ⇒ ⇒ **两台机跑出来的数必须一样**）· ⚠ **四态不许折** · ⚠ **「第一次」不许折成「对上了」** · ⚠ **「读不到」不许折成「没变」** · ⚠ **嵌套域不许被数两遍**（⚠ 单位域 5 个里有 4 个**嵌在** `work-docs` 里面）· ⚠ **基线落仓外** · ⚠ **退出码不承载红不红** · ⚠ **差值清单封顶而计数不封顶**（⚠ §5.168：⚠ 清单封顶 200 条 ＋ **截断必须看得见** ⇒ ⇒ 不许静默截）· ⚠ **真仓只钉关系**（⚠ 两个路径必须在契约表里登记 ＋ 变异层必须声明）· ⚠ **变异层 `s5155`**（⚠ **10** 点 · ⚠ §5.168 并入 `s5156`）
| `scripts/mutation_harness.py` | 双机 | 是 | **七十一层变异验证 harness**（§5.96，收编自 `/tmp/mut_wave2.py`；⚠ **§5.101 新增 `s5101` 层**；⚠ **§5.103 新增 `s5103` 层**；⚠ **§5.104 新增 `s5104` 层**；⚠ **§5.108 新增 `s5108` 层**：⚠ **巡检器 ＋ 两处假红修复 · 16 点**；⚠ **§5.109 新增 `s5109` 层**：⚠ ）（详记于 git log） |
| `tests/test_mutation_harness.py` | 双机 | 是 | **变异 harness 自身的合同测试**（§5.99）：⚠ **尺子必须有尺子量** ⇒ ① **作用域静态体检**（⚠ **模块级函数不许引用未在模块级定义的名字**）② **尺子能跑**（⚠ **最小夹具真跑 `one_mutation()`**）③ **锚点体检**（41 层 × 每个点）④ **登记自洽** ⇒ ⚠ **它进 CI**（⚠ **harness 本体仍不接 CI** —— ⚠ **部署层含活体 SSH**） |
| `scripts/_bounded_read.py` | 双机 | 是 | **有界外部读的唯一真源**（§5.113）：⚠ **所有可能挂住的读都关进【子进程】＋【超时】＋【杀】** —— ⚠ **信号闹钟打不断它**（⚠ **信号处理器只在解释器拿回控制权时才跑** ⇒ ⇒ **卡在 C 调用里就永远跑不到** ⇒ ⇒ **那是假的安全感**）⇒ ⇒ ⚠ **唯一的硬边界是【进程边界】**⇒ ⇒ ⚠ **超时不回收子进程**（⚠ ）（详记于 git log） |
| `scripts/_provenance.py` | 双机 | 是 | **读数出处的唯一真源**（§5.62）：`measured_from`（**只许是时间戳**）＋ `machine_id`（**必须含机器区分位 `uname().node`**）＋ `machine_node` ＋ OS 三字段；**13 个探针的 JSON 顶层都带这一块**（`_provenance` 的 import 必须是**真模块级 import** —— 探针内嵌着发到远端执行的采集脚本，注进字符串会让远端 ）（详记于 git log） |
| `scripts/declaration_drift_sweep.py` | 双机 | 是 | **本机声明巡检器**（§5.108）：⚠ **它不是探针**（⚠ **不产读数、不接门禁**）⇒ ⇒ ⚠ **探针数仍是 13**；⚠⚠⚥ **它把各探针**自己算出来的**结论按**路径粒度**收上来（⚠ **只在下游收，不回喂任何探针 ⇒ ⇒ 不是「读数总线」**）⇒ ⇒ ⚠⚠⚥⚠⚣ **§5.109：它承载一条【只有跨探针才承载得了】的判据 ——「本机此刻核不了的声明，文档必须承认它」**（⚠ **逐路径、逐机器）（详记于 git log） |
| `tests/test_declaration_drift_sweep.py` | 双机 | 是 | **巡检器的合同测试**（§5.108 · **§5.109 ＋7 项**）**58 项**（⚠ **§5.113：38 → 40**，新增「**读探针的那一层也得有界**」**2 项** · ⚠ **§5.172：46 → 58**，新增「**采集产物**」**12 项**（⚠ 9 项落盘 ＋ 3 项【探针 → 载荷 → 落盘】那一整段））—— ⚠ **hermetic**（⚠ **不跑真探针**（runner 可注入）· ⚠ ）（详记于 git log） |
| `tests/test_bounded_subprocess_contract.py` | 双机 | 是 | **「子进程不许用 POSIX 陷阱形状」的合同测试**（§5.115 · **19 项**（⚠ **§5.119：13 → 19**））：⚠ **`scripts/` ＋ `tests/` 里不许再出现 `subprocess.run` / `check_output` / `check_call`**（⚠ **带 `timeout=` 是 POSIX 陷阱**：⚠ 超时后调 `process.wait()`（无限等）⇒ 父进程跟着一）（详记于 git log） |
| `tests/test_module_hygiene_contract.py` | 双机 | 是 | **「模块卫生」合同测试**（§5.115 · **3 项**）：⚠ **当属性根用的标准库名（`X.y` 里的 X）必须 import 过或在模块里绑定过**⇒ ⇒ ⚠ **没绑定 ⇒ 运行时 `NameError`**⇒ ⇒ ⚠⚠ **本波被 CI 抓到一次**（⚠ `scripts/project_check.py` 缺 `import sys`/`import os` ⇒ ⚠ **CI 8 秒就红**）⇒ ⇒ ⚠ ⚠（详记于 git log） |
| `scripts/thermal_threshold_audit.py` | 双机 | 是 | **「过热线」的口径审计**（§5.120）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读源码文本（**不执行**被扫的脚本）＋ JSON 配置 ＋ **WAL 感知**只读 SQLite ＋ 两份文档文本 ⇒ ⇒ **不写任何文件、不建表、不触发任何动作**；⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ⇒ ⇒ ）（详记于 git log） |
| `scripts/_plist_reader.py` | 双机 | 是 | **launchd plist 的读法唯一真源**（§5.150）：⚠ **只读**（⚠ 归一化只在内存里做 ⇒ ⇒ 盘上那一件一个字都不动）· ⚠ **读法比 expat 宽松、但和 launchd 一样**（⚠ Apple 容忍的三处不带引号的写法 ⇒ ⇒ expat 不认 ⇒ ⇒ 真机上那一个 plist 因此崩过整条规划链）· ⚠ **读不动 ⇒ ⇒ 报不可判，不许抛**（⚠ 抛出去 ⇒ ⇒ 那一轮的读数全丢）· ⚠（详记于 git log） |
| `scripts/planning_probe.py` | 双机 | 是 | **规划层只读探针**（§4.7「一套日历 + 三个读数 + 一个入口」）：⚠ **只读 · 只产读数 · 不加退出码**（⚠ 遵守「不再加门禁」）· ⚠ **⚠ §5.150：它此前在真机上崩**（⚠ 一个 launchd 自己读得动、expat 读不动的 plist ⇒ ⇒ **整条规划链的读数全灭** ⇒ ⇒ 而它**没有被任何调度** ⇒ ⇒ 崩了完全静默）· ⚠ **⚠ 修好后它报出**：日历与蓝图 **DESYNCED**（详记于 git log） |
| `scripts/_ro_sqlite.py` | 双机 | 是 | **WAL 感知（只读）连接的唯一真源**（§5.120 · ⚠ **§5.150 结项 USER-ACTIONS #88**：⚠ 原来写「WAL 感知只读连接」⇒ ⇒ 「只读」嵌在词里 ⇒ ⇒ **严格口径认不出** ⇒ ⇒ 改完之后**声明面没有【认不出】的了**）：⚠ **`immutable=1` 看不见 `-wal` 里未 checkpoint 的行** ⇒ ⇒ **宁可报错也不给过期镜像**（§5.46 的规矩）⇒ ⇒ ⚠ **`card_records_probe` 那份已搬过来** ⇒ ⇒ **「唯一实现不许复制」** |
| `tests/test_thermal_threshold_audit.py` | 双机 | 是 | **「过热线」口径审计的合同测试**（§5.120 · **58 项**）：⚠ **hermetic**（⚠ 夹具仓 ＋ 夹具 SQLite ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 11 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5120`：9 点** |
| `~/.localbrain/ops/ops.db` | MBP | 否 | ⚠ **ops engine 的运行库**（§5.120）—— ⚠ **温度读数的唯一来源**（⚠ `thermal_history` **29,265** 行）＋ ⚠ **两张死表**（⚠ `thermal_alert_log` **零写方** · ⚠ `cooling_config` **只有 schema 的一次性种子**）；⚠ **只在 MBP 上**（⚠ mini 无 `com.localbrain.*` ⇒ ⇒ **读数是机器相对的**）⇒ ⇒ ⚠ **只读**（⚠ **WAL 感知**） |
| `scripts/candidate_source_audit.py` | 双机 | 是 | **候选链基线归属审计**（§5.121）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ ⚠ **问的是「候选」这两个字到底保证了什么**（⚠ `project_check` 验的是【包的自洽】⇒ ⇒ **包里没被偷换是真的**；⚠ ）（详记于 git log） |
| `scripts/deploy_tree_audit.py` | 双机 | 是 | **部署态快照审计**（§5.122）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读本仓 git 历史 ＋ **仓外**的快照目录 ＋ 可注入的 launchd 注册 ⇒ ⇒ **不写任何文件、不重建快照、不改注册、不执行快照里的任何脚本**；⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ⇒ ⇒ ）（详记于 git log） |
| `scripts/deploy_drift_audit.py` | 双机 | 是 | **部署副本漂移只读体检**（2026-12-06 · ⚠ 2026-12-07 扩面）：⚠ **非探针**（文件名非 `*_probe.py` ⇒ 探针数仍 13 · 门禁面仍 41）⇒ ⚠ **只读**：⚠ **自动发现**部署根下两层内的 git 仓（`_discover_repos`，`--repo` 可显式覆盖；发现面进报告的 `discovery_used`）＋ 修掉上溯误判（判仓根只认部署根内的 `.git`，`_is_repo_root` 不再被外层仓接管）＋ 新增 **supermodule pin 面**（repo 级 `supermodule_pin` 三态：`pin_drift` / `in_sync` / `None`＝deployed superroot 无 gitlink 不判）⇒ verdict `in_sync` / `pointer_drift` / `content_drift` / `dirty` / `supermodule_pin_drift` / `undecidable`（⚠ 不可判 ≠ 没漂）⇒ ⚠ **superroot 面**（`--superroot-face`）：superroot HEAD vs origin/main ＋ behind 计数 ＋ 逐 gitlink pin 对比（canonical origin/main 的 gitlink 为基准；读不到 ≠ 漂）⇒ ⚠ 只产读数、不判红（退出码恒 0，判红消费方是 cron/人）；git 全走 `_br.run_compat`（禁裸 subprocess），报告带 `provenance()` |
| `tests/test_deploy_drift_audit.py` | 双机 | 是 | **部署副本漂移体检的合同测试**（2026-12-06 · **20 项**（⚠ 守卫口径＝静态 `def test_` 计数 · ⚠ unittest 实际执行也是 20 项 ⇒ ⇒ 两个口径一致 · ⚠ 2026-12-07：9 → 20，＋ 自动发现 / 上溯误判 / supermodule_pin 三态 / superroot 面））：⚠ **hermetic**（⚠ 夹具树与实物同构：deploy-super/projects/repo 与 canon-super/projects/repo，子仓真实嵌在 gitlink 路径上、gitlink 经 `update-index --cacheinfo` 提交进 HEAD 树 ⇒ 不读真仓、无网络）⇒ 覆盖 in_sync / dirty / pointer_drift / content_drift / supermodule_pin_drift / 仓缺失→undecidable / 自动发现（含嵌套组）/ 非 git 目录不误判 / superroot 面（pointer_drift+behind+pin_drift / dirty 优先 / canonical 缺失→undecidable）/ provenance / JSON 可解析 / 退出码恒 0 / git 调用全走 `_br` |
| `scripts/pve_backup_integrity_audit.py` | 双机 | 是 | **PVE 异机备份完整性只读体检**（2026-12-08）：⚠ **非探针**（文件名非 `*_probe.py` ⇒ 探针数仍 13 · 门禁面仍 41）⇒ ⚠ **只读**：⚠ 抽样比对本地与远端 PVE 备份的 sha256 校验和 ＋ 本地与远端备份年龄新鲜度审计 ＋ 允许配置 `--fail-on-stale` / `--fail-on-hash-mismatch` 旗标（默认纯读数退出码 0，判红由消费方显式启用）· 报告带 `_provenance` |
| `tests/test_pve_backup_integrity_audit.py` | 双机 | 是 | **PVE 异机备份完整性体检的合同测试**（2026-12-08 · **23 项**（⚠ 守卫口径＝静态 `def test_` 计数 · ⚠ unittest 实际执行也是 20 项 ⇒ ⇒ 两个口径一致））：⚠ **hermetic**（⚠ 夹具自带假本地目录与假远端 runner ⇒ 不依赖真 SSH / 假机器状态）⇒ 覆盖 match / mismatch / stale / missing_sample / local_only 归档保留 / provenance / JSON 格式与退出码分支 |
| `scripts/release_manifest_audit.py` | 双机 | 是 | **发布清单 ⇄ 部署态快照 接缝审计**（§5.123）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读本仓 git 历史 ＋ **仓外**的快照目录 ＋ 可注入的 launchd 注册 ⇒ ⇒ **不写任何文件、不发布、不改清单、不改注册、不执行快照里的任何脚本**；⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ）（详记于 git log） |
| `scripts/fleet_worker_drift_audit.py` | 双机 | 是 | **节点上那份 worker ⇄ 仓里修好的那份 对账**（§5.124）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读锚点表 ＋ **可注入的**下发脚本 ＋ **可注入的**远端通道 ⇒ ⇒ **不写任何文件、不下发、不重启服务、不改单元**；⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ⇒ ⇒ ）（详记于 git log） |
| `tests/test_fleet_worker_drift_audit.py` | 双机 | 是 | **节点 worker 副本漂移审计的合同测试**（§5.124 · **51 项**）：⚠ **hermetic**（⚠ 夹具自带锚点表 ＋ 夹具下发脚本 ＋ 夹具仓内副本 ＋ **注入的 runner** ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 5 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5124`：13 点** |
| `scripts/release_closure_audit.py` | 双机 | 是 | **发布清单依赖闭包 ⇄ 发布物可加载性 审计**（§5.125）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读仓内源码 ＋ **复制的副本**（⚠ 副本落 `/tmp` · ⚠ 用完即删）⇒ ⇒ **不写仓内任何文件、不发布、不改清单、不执行【部署态快照】里的任何脚本**（§5.122 纪律）；⚠ **只产读数、不判红**（⚠ ）（详记于 git log） |
| `tests/test_release_closure_audit.py` | 双机 | 是 | **发布清单闭包审计的合同测试**（§5.125 · **38 项**）：⚠ **hermetic**（⚠ 夹具自带清单 ＋ 夹具模块 ＋ 夹具债台账 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 7 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5125`：14 点** |
| `scripts/release_unit_audit.py` | 双机 | 是 | **发布单元 ⇄ 依赖闭包 审计**（§5.126）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读仓内源码（⚠ AST）＋ **可注入的**仓外目录 ⇒ ⇒ **不写任何文件、不发布、不改任何清单、不执行任何脚本**（§5.122 纪律）；⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ⇒ ⇒ ）（详记于 git log） |
| `tests/test_release_unit_audit.py` | 双机 | 是 | **发布单元闭包审计的合同测试**（§5.126 · **43 项**）：⚠ **hermetic**（⚠ 夹具自带安装器 ＋ 夹具仓 ＋ **注入的两份清单** ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 9 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5126`：15 点** |
| `scripts/backup_release_audit.py` | 双机 | 是 | **备份归档 ⇄ 发布清单 ⇄ 部署态 三方对账**（§5.127）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读归档目录（⚠ **只读 tar 成员表，不解包到磁盘**）＋ 发布清单（⚠ 从 §5.123 的唯一真源读）＋ 部署态快照目录（⚠ 只读文件 sha256）⇒ ⇒ **不写任何文件、不解包、不部署、不改任何清单、不执行任何脚本**（§5）（详记于 git log） |
| `tests/test_backup_release_audit.py` | 双机 | 是 | **备份与发布物对账的合同测试**（§5.127 · **33 项**）：⚠ **hermetic**（⚠ 夹具自带归档 ＋ 夹具发布树 ＋ **注入的清单** ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 5 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5127`：13 点** |
| `scripts/backup_scope_audit.py` | 双机 | 是 | **备份机制覆盖面审计**（§5.128）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读 launchd plist（⚠ 只读 ProgramArguments）＋ 归档目录（⚠ **只读 tar 成员表，不解包到磁盘**）＋ 回执 json ＋ 部署态各份的白名单源码 ⇒ ⇒ **不写任何文件、不解包、不部署、不改任何清单、不执行任何脚本**（§）（详记于 git log） |
| `tests/test_backup_scope_audit.py` | 双机 | 是 | **备份机制覆盖面审计的合同测试**（§5.128 · **54 项**）：⚠ **hermetic**（⚠ 夹具自带假仓根 ＋ 假家目录 ＋ 夹具归档 ＋ 夹具发布树 ＋ 夹具 launchd ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 5 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5128`：16 点** |
| `scripts/restore_drill_audit.py` | 双机 | 是 | **恢复演练回执对账**（§5.129）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读回执 json ＋ 仓内脚本源码（⚠ Python 侧按 AST）＋ 对端机器的一份回执（⚠ ssh 读文件，⚠ 走 `scripts/_bounded_read.py::run_compat`）⇒ ⇒ **不写任何文件、不改任何回执、不跑任何演练**；⚠（详记于 git log） |
| `scripts/resident_tick_audit.py` | 双机 | 是 | **「大脑常驻族」四面对账的判据**（§5.131 · **只读 · 非探针**）：⚠ **声明面**（registry `services.yaml`）· ⚠ **实际面**（launchd plist ＋ `launchctl list`）· ⚠ **代码面**（两个检出根的只读 git 读数）· ⚠ **守卫面**（cron 里的 `--check` 观察者 ＋ 它的日志）⇒ ⇒ ⚠ **代码根按 job 分裂**（⚠ 路径归类 ）（详记于 git log） |
| `scripts/model_residency_audit.py` | 双机 | 是 | **「模型常驻」记账方对账的判据**（§5.130 · **只读 · 非探针**）：⚠ **每个记账方查的是【哪个面】**（⚠ 清单面 ≠ 常驻面 ≠ 推理面）· ⚠ **成功能不能落到退出码上** · ⚠ **两个记账方在不在同一个服务同一个面** · ⚠ **保活脚本是不是仓外孤儿** · ⚠ **保活模型与非保活模型分组**（⚠ ⇒ ⇒ 才看得出谁污染了 `last_access`）· ⚠ **两个面的模型集差**；⚠（详记于 git log） |
| `scripts/action_page_coverage_audit.py` | 双机 | 是 | **「行动页」的覆盖面审计**（§5.132 · **只读 · 非探针**）：⚠ **引守卫那份实现**（⚠ `plan_coverage_probe` · ⚠ 一个字都不复制）· ⚠ **覆盖面三分**（⚠ 引文件名 / ⚠ 只引小节号 / ⚠ **不可判**）· ⚠ **「拿掉一条还绿吗」**（⚠ **在内存里做** · ⚠ 不碰磁盘 · ⚠ **受保护 vs 不受保护同批跑**的对照组）· ⚠ **你的行动页上没列的待办**（⚠ 最贴近用户的那一条）⇒ ⇒ ⚠ **不写死任何路径字面量**（⚠ 守卫模块名由脚本自身位置推导） |
| `scripts/section_pointer_audit.py` | 双机 | 是 | **「章节锚点」的外部入口审计**（§5.133 · **只读 · 非探针**）：⚠ **引守卫那份实现**（⚠ `plan_coverage_probe` · ⚠ 一个字都不复制）· ⚠ **影子文档法**（⚠ **方案文档全文在前** ⇒ ⇒ **号空间由守卫自己算**）· ⚠ **入口文档的 `#` 全被抹成空格** ⇒ ⇒ **入口文档不许定义号**（⚠ 否则外来号会被「洗成」本方案的号 ⇒ ⇒ **假绿**）· ⚠（详记于 git log） |
| `tests/test_resident_tick_audit.py` | 双机 | 是 | **「大脑常驻族」四面对账的合同测试**（§5.131 · **79 项**）：⚠ **hermetic**（⚠ 夹具自带假仓根 ＋ 假 registry ＋ 假 plist ＋ 假 crontab ＋ 假 git 仓 ⇒ ⇒ **不读机器状态**）⇒ ⇒ ⚠ **真仓断言 11 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5131`：24 点** |
| `tests/test_action_page_coverage_audit.py` | 双机 | 是 | **「行动页」的覆盖面审计的合同测试**（§5.132 · **67 项**）：⚠ **hermetic**（⚠ 夹具自带假方案文档 ＋ 假 USER-ACTIONS ＋ **注入的角度个数** ⇒ ⇒ **不读机器状态**）⇒ ⇒ ⚠ **真仓断言**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5132`：25 点** |
| `scripts/section_number_registry.py` | 双机 | 是 | **「号归属台账」—— 一个号在全仓有几份文档定义它**（§5.134 · **只读 · 非探针**）：⚠ **引上游那两份实现**（⚠ `section_pointer_audit` 的 `own_numbers` ＋ `nearest_source_token` · ⚠ 一个字都不复制）· ⚠ **两个面分开**（⚠ **结构面**＝一个号几个主人 / ⚠ **危害面**＝这一处引用落不落得下）· ⚠ **七类不许折**（⚠ ）（详记于 git log） |
| `scripts/ci_scope_audit.py` | 双机 | 是 | **「CI 作用域」体检**（§5.135 · **只读 · 非探针**）：⚠ **CI 里每道闸，⚠ 量的是哪棵树** · ⚠ **三态不许折**（⚠ `gate_on_real_tree` / ⚠ `gate_on_fake_tree` / ⚠ `gate_on_mixed`）· ⚠ **只报【CI 量的是哪棵树】，⚠ 不下「真机红了」那个结论**（⚠ 那是【另一条读数】）· ⚠ **静态读数 ⇒ hermetic ⇒ CI 上可跑** · ⚠ **「钉住那个形状」要三条件**（⚠ 点名 ＋ 旗标齐全 ＋ 含哨兵）⇒ ⇒ ⚠ **不按旗标名过滤路径**（⚠ 名单会过期 ⇒ ⇒ 判据自己假绿） |
| `scripts/ci_gate_reachability_audit.py` | 双机 | 是 | **「CI 闸可达性」体检**（§5.136 · **只读 · 非探针**）：⚠ **CI 里那一步，⚠ 有没有判红面？⚠ 那个面踩不踩得到？** · ⚠ **三层不许折**（⚠ L1「哪棵树」引 §5.135 · ⚠ L2「有没有面 / 踩不踩得到」本层 · ⚠ L3「这次红过吗」⇒ ⇒ **不可判**）· ⚠ **五个桶**（⚠ `face_on_real_tree` / ⚠ `face_on_fake_tree` / ⚠ ）（详记于 git log） |
| `scripts/_skip_surface.py` | 双机 | 是 | **skip 面扫描的唯一真源**（§5.151 · 只读）：⚠ AST 扫 `tests/` ⇒ ⇒ 抽出每一个 skip 面的（条件 · 理由 · 环境变量依赖 · 版本门槛）· ⚠ **别名式装饰器也要认**（⚠ `@requires_yaml` ⇒ ⇒ 不认就枚举不全 ⇒ ⇒ 登记表会跟着少一条）· ⚠ **条件里藏的名字要解析到底**（⚠ `A and B` ⇒ ⇒ 环境变量藏在 `B` 后面 ⇒ ⇒ 不解析就看不见）· ⚠（详记于 git log） |
| `scripts/skip_surface_audit.py` | 双机 | 是 | **「断言可达性」体检**（§5.151 · **只读 · 非探针**）：⚠ **CI 的真闸是合同测试** ⇒ ⇒ 而【合同测试在 CI 上到底跑了多少条断言】从来没被查过 ⇒ ⇒ ⇒ **「CI 全绿」是一个【分母不明】的绿** · ⚠ **两态不许折**（⚠ `CI_UNREACHABLE` 可证 · ⚠ `UNKNOWN` 不可判 ⇒ ⇒ **不许把不可判折成「CI 上可达」**）· ⚠（详记于 git log） |
| `scripts/declared_surface_audit.py` | 双机 | 是 | **「声明面」体检**（§5.152 · **只读 · 非探针**）：⚠ **「方案是不是腐了」这件事没有单一裁决** —— ⚠ 声明面被 **12** 个探针分散认领 ⇒ ⇒ ⇒ **一条真腐（bot 池 4 ⇒ 7）一直没人修** · ⚠ **四个面分开报**（⚠ ① 结构面 ② 归属面 ③ **CI 可算面（机器无关）** ④ 在册红总账）· ⚠ **面 ③ 登记的是【谁算】不是【算式】** ⇒ ⇒ **算式永远只有一份**（⚠ ）（详记于 git log） |
| `scripts/accepted_red_link_audit.py` | 双机 | 是 | **「在册红账本」体检**（§5.153 · **只读 · 非探针**）：⚠ **「在册红」不是一个数，是三个数** —— ⚠ **还红 / 已修但没人销账 / 新出现还没登记** ⇒ ⇒ 账本只存了「当时的红」⇒ ⇒ **「现在红不红」在数据里无从判断**（⚠ 只能实测）· ⚠ **四个面分开报**（⚠ ① 键域面 ② 守恒面 ③ 覆盖面 ④ 时代面）· ⚠ **直查查空 ≠ 真断链**（⚠ 同一面、两种拼法 ⇒ 7 条直查查空 / ）（详记于 git log） |
| `scripts/red_attribution_audit.py` | 双机 | 是 | **「红的归因」体检**（§5.154 · **只读 · 非探针**）：⚠ **「红」不是一种东西** —— ⚠ **声明腐 / 不是声明腐 / 不可判** ⇒ ⇒ ⚠ **声明腐意味着【实物是好的】**（⚠ 修文档不是修机器）· ⚠ **两台机的声明腐清单不一样** ⇒ ⇒ **一刀切订正会造假**（⚠ §5.82）· ⚠ **可归因率只有 25% / 30%** ⇒ ⇒ 其余红面连形态都说不清 · ⚠ **唯一实现不许复制** ⇒（详记于 git log） |
| `tests/test_red_attribution_audit.py` | 双机 | 是 | **「红的归因」体检的合同测试**（§5.154 · **25 项**（⚠ **§5.172：14 → 25**，新增「**输入解析**」**7 项** ＋ 「**【生产者 ↔ 消费者】形状合同**」**2 项** ＋ 「**采集缺失的两种理由**」**2 项**））：⚠ **hermetic**（⚠ 夹具自带假账本 ＋ 假观测 ＋ 假采集目录 ⇒ ⇒ **不读机器状态**）· ⚠ **夹具必须真的像它要抓的那个形状**（⚠ 假观测是 ）（详记于 git log） |
| `scripts/declaration_stability_audit.py` | 双机 | 是 | **「声明腐稳定性」体检**（§5.155 · **只读 · 非探针**）：⚠ **「声明腐」不是一个数** —— ⚠ 它分成 **【追一次就稳】**（⚠ 实测稳定 ⇒ ⚠ **改声明一次即长期对上**）与 **【追完立刻又腐】**（⚠ 实测自己在长 ⇒ ⚠ **改完声明还会腐**）⇒ ⇒ ⚠ **后者不是订正文档能解决的** ⇒ ⇒ 它问的是【**这个指标该不该进声明面**】· ⚠ **分两类必须靠【两次读】**（⚠ 一次读只看得出「）（详记于 git log） |
| `tests/test_declaration_stability_audit.py` | 双机 | 是 | **「声明腐稳定性」体检的合同测试**（§5.155 · **13 项**）：⚠ **hermetic**（⚠ 夹具自带假观测 ⇒ ⇒ **不读机器状态**）· ⚠ **夹具必须真的像它要抓的那个形状**（⚠ 假观测是探针自己产的 `declared_vs_measured`（⚠ 带 `machine_node` ＋ `checks`））· ⚠ **靶心钉住**（⚠ 两次读同值 ⇒ 追一次就稳 · ⚠ 两次读异值 ⇒ 追完立刻又腐 · ）（详记于 git log） |
| `scripts/declaration_admission.py` | 双机 | 是 | **「声明面准入」体检**（§5.157 · **只读 · 非探针**）：⚠ **声明面只收【不该自己变】的量**（⚠ §5.156 实测：会自己长的量写成等值声明 ⇒ ⇒ 每写一次就腐一次 ⇒ ⇒ 反复腐 ⇒ ⇒ 没人信它）⇒ ⇒ ✅ **累计量必须写成【下限声明 `路径≥N`】**（⚠ **只增时不红 · 缩水才红** · ⚠ 缩水是真事故 ⇒ ⇒ 不许一起丢掉）⇒ ⇒ ⚠ **「哪些量是累计量」靠【语义】判定**（⚠ 实测：两机各）（详记于 git log） |
| `tests/test_declaration_admission.py` | 双机 | 是 | **「声明面准入」的合同测试**（§5.157 · **21 项 ⇒ §5.158 26 项 ⇒ §5.159 31 项 ⇒ §5.160 32 项**）：⚠ **hermetic**（⚠ 夹具自带假文档 ＋ 假准入册 ⇒ ⇒ **不读机器状态**）· ⚠ **夹具必须真的像它要抓的那个形状**（⚠ 假文档带【真声明区】§0.1 ＋ §7 ⇒ ⇒ 不然「扫不到声明区」会被误当成「合规」）· ⚠ **下限语义四点**：⚠（详记于 git log） |
| `tests/test_accepted_red_link_audit.py` | 双机 | 是 | **「在册红账本」体检的合同测试**（§5.153 · **24 项**）：⚠ **hermetic**（⚠ 夹具自带假账本 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）· ⚠ **夹具必须真的像它要抓的那个形状**（⚠ 活表用 `探针::旗标` / 观测与在册红用 `探针::--mode X 旗标` ⇒ ⇒ **两种拼法都在**）· ⚠ **靶心钉住**（⚠ 直查查空被点名 / 映射后仍对不上才算断链 / ）（详记于 git log） |
| `tests/test_declared_surface_audit.py` | 双机 | 是 | **「声明面」体检的合同测试**（§5.152 · **18 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 18 项** ⇒ ⇒ **两个口径一致**））：⚠ **hermetic**（⚠ 夹具自带假方案文档 ＋ 假探针 ⇒ ⇒ **不读真仓、不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）· ⚠ **夹具必须真的像它要抓的那个形状**（⚠ 假仓提供）（详记于 git log） |
| `tests/test_skip_surface_audit.py` | 双机 | 是 | **「断言可达性」体检的合同测试**（§5.151 · **26 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 26 项** ⇒ ⇒ **两个口径一致**））：⚠ **hermetic**（⚠ 夹具自带假模块 ⇒ ⇒ **两台机跑出来的数必须一样**）· ⚠ **夹具 8 种形状自检**（⚠ 直接写 / 别名式 / `get('X')` / `get('X',默认)` / ）（详记于 git log） |
| `scripts/rule_registry_scope_audit.py` | 双机 | 是 | **「推广规则登记面」体检**（§5.137 · **只读 · 非探针**）：⚠ **「推广规则」这条机制自己有几条、几个口径、谁在看着它** · ⚠ **三个口径并排**（⚠ `canon_definition` ＝ §5.103 定义点口径 · ⚠ `titled_number` ＝ §5.112 带标题的号 · ⚠ `titled_occurrence` ＝ 带标题的出现）· ⚠ **规模 ≠ 危害**（⚠ `scale` ＝ 逃）（详记于 git log） |
| `scripts/self_limit_audit.py` | 双机 | 是 | **「方案自限条款」体检**（§5.138 · **只读 · 非探针**）：⚠ **方案自己写给自己的约束** —— ⚠ §8 的禁令表 ＋ §6 的「只开 5 个 bet」＋ §7 的五条「目标为零」⇒ ⇒ ⚠ **三个面分开报**（⚠ 已破了什么 · 机器能拦却没人拦 · 本来就拦不了）· ⚠ **三桶**（⚠ A 仓内可判 · B 机器状态 · C 授权·物理）· ⚠ **三态**（⚠ `INTACT` / `VIOLATED` ）（详记于 git log） |
| `scripts/pending_item_audit.py` | 双机 | 是 | **「待核清单」体检**（§5.139 · **只读 · 非探针**）：⚠ **方案自己声明的「我没验的东西」** —— ⚠ §10 那份「待核」清单（⚠ **11 条**）⇒ ⇒ ⚠ **三个面分开报**（⚠ **依赖面**（那个数被当事实用）· ⚠ **缺口面**（没人核）· ⚠ **不可判**（连核什么都定位不到 ⇒ ⇒ **不可判 ≠ 零**））· ⚠ **三个口径纪律**（⚠ **强指纹 vs 弱指纹**（⚠ 路径 · 哈希 ））（详记于 git log） |
| `scripts/evidence_index_audit.py` | 双机 | 是 | **「证据索引」体检**（§5.140 · **只读 · 非探针**）：⚠ **方案自己开的凭证** —— ⚠ §11「证据索引」那 **211** 行 ⇒ ⇒ ⚠ **两种指法**（⚠ **节号指路**（`§5.41`）· ⚠ **路径指路**（`config/schema.py`）· ⚠ **两样都没有 ⇒ ⇒ 那一行无处可查**）⇒ ⇒ ⚠ **四个面分开报**（⚠ **可达面**（⚠ 本仓打得开 ⇒ ⇒ ））（详记于 git log） |
| `scripts/invariant_audit.py` | 双机 | 是 | **「方案不变量」体检**（§5.141 · **只读 · 非探针**）：⚠ **方案自己给自己的架构承诺** —— ⚠ §3.1「不变量」那 **6** 条（⚠ **6** 条既有 ＋ ⚠ **0** 条待点头）⇒ ⇒ ⚠ **此前本仓守着它们的判据是 0 条**（⚠ `self_limit_audit` 只看 §6/§7/§8）· ⚠ **四个面分开报**（⚠ 声明 / 可判 / 判定 / 写能力）· ⚠ **三桶**（⚠ ）（详记于 git log） |
| `tests/test_ci_scope_audit.py` | 双机 | 是 | **「CI 作用域」体检的合同测试**（§5.135 · **59 项**（⚠ **守卫口径＝静态 `def test_` 计数**）· ⚠ **unittest 实际执行 58 项**）：⚠ **hermetic**（⚠ 夹具自带假工作流 ＋ 假测试目录 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5135`：27 点** |
| `tests/test_ci_gate_reachability_audit.py` | 双机 | 是 | **「CI 闸可达性」体检的合同测试**（§5.136 · **43 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 43 项** ⇒ ⇒ **两个口径一致** · ⚠ **§5.174：42 → 43**））：⚠ **hermetic**（⚠ 夹具自带假工作流 ＋ 六个假脚本 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **夹具必须能认出一个「活体的面」**（⚠ 否则真仓那个 0 是【判据瞎了】）⇒ ⇒ ⚠ **变异层 `s5136`：27 点** |
| `tests/test_rule_registry_scope_audit.py` | 双机 | 是 | **「推广规则登记面」体检的合同测试**（§5.137 · **§5.177** · **33 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 33 项** ⇒ ⇒ **两个口径一致**））：⚠ **hermetic**（⚠ 夹具自带假方案文档 ⇒ ⇒ **不读真仓** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓只钉关系**（⚠ 绝对数只在夹具里钉 ⇒ ⇒）（详记于 git log） |
| `tests/test_self_limit_audit.py` | 双机 | 是 | **「方案自限条款」体检的合同测试**（§5.138 · **52 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 52 项** ⇒ ⇒ **两个口径一致**））：⚠ **hermetic**（⚠ 夹具自带假方案文档 ＋ 假实物索引 ＋ 假源码快照 ⇒ ⇒ **不读真仓** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓只钉关系**（⚠ 绝对数只在夹具里钉 ⇒ ⇒ **每加一条禁令就红是不许的**）⇒ ⇒ ⚠ **夹具必须像真的**（⚠ 一行含多个否定项 · 一行含跨仓项 · 一行是授权类 ⇒ ⇒ 三个桶都能被测到）· ⚠ **变异层 `s5138`** |
| `tests/test_pending_item_audit.py` | 双机 | 是 | **「待核清单」体检的合同测试**（§5.139 · **57 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 57 项** ⇒ ⇒ **两个口径一致**））：⚠ **hermetic**（⚠ 夹具自带假方案文档 ＋ 假行动页 ＋ 假源码快照 ＋ 假仓内文件清单 ⇒ ⇒ **不读真仓** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **夹具必须像真的**（⚠ 一行「含 strong 不含 weak」· ⚠ 一个生产脚本里真的写下了那个数 · ⚠ 一个测试夹具里也写下了 ⇒ ⇒ **两者必须分得开**）· ⚠ **变异层 `s5139`** |
| `scripts/data_class_audit.py` | 双机 | 是 | **「知识摄入与索引必须带 `data_class`」体检**（§5.142 · **只读 · 非探针**）：⚠ **方案自己给自己的那条数据分级承诺**（⚠ §3.1 第 **6** 条）· ⚠ **五个面分开报**（⚠ 声明 / 可判 / 判定 / 跨仓 / 机器）· ⚠ **三桶**（⚠ `REPO` / ⚠ `MACHINE` / ⚠ `CROSS_REPO`）· ⚠ **三态**（⚠ `INTACT` / `VIOLATED`）（详记于 git log） |
| `scripts/gate_semantics_audit.py` | 双机 | 是 | **「门禁面的退出码语义」体检**（§5.143 · **只读 · 非探针**）：⚠ **「红」＝ 某个退出码由某个 `--fail-on-*` 旗标【守卫的分支】返回** ⇒ ⇒ **旗标本身就是「红」的定义** ⇒ ⇒ **纯 AST 可推导**（⚠ 不跑任何探针）· ⚠ **五个面分开报**（⚠ 推导 / 探针 / 人工表 / 基线 / 机器）· ⚠ **三态**（⚠ `DERIVED` / `NO_RED_CODE` / ）（详记于 git log） |
| `scripts/gate_baseline_audit.py` | 双机 | 是 | **「门禁基线」体检**（§5.171 · **只读 · 非探针**）：⚠ **「这份基线声明此刻还成不成立」** ⇒ ⇒ **四个面分开报**（⚠ ① 陈旧度 ② 静态段 ③ 今天 ④ 内部自洽）· ⚠ **四态**（⚠ `INTACT` / `DRIFT` / `BROKEN` / `UNJUDGEABLE` ⇒ ⇒ **不可判 ≠ 没腐**）· ⚠ **⚠ 本波测到的真病**：⚠ 日常入口里的「在册红账本」体检**恒绿** ⇒ ⇒（详记于 git log） |
| `tests/test_gate_baseline_audit.py` | 双机 | 是 | **「门禁基线」体检的合同测试**（§5.171 · **44 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 44 项** ⇒ ⇒ **两个口径一致**））：⚠ **hermetic**（⚠ 夹具自带假探针 ＋ 假人工表 ＋ 假基线 ＋ 假观测产物 ⇒ ⇒ **不读真仓、不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）· ⚠ **靶心钉住**（⚠ 四态不许折）（详记于 git log） |
| `scripts/_retention.py` | 双机 | 是 | **状态目录留存的唯一真源**（§5.171）：⚠ **留存策略不是某个脚本的私有细节**（⚠ 读数包那一族 `readings-*.json` · ⚠ 观测产物那一族 `faces-*.json` 都用同一条规矩）⇒ ⇒ **⇒ 两份实现 ⇒ ⇒ 两条规矩 ⇒ ⇒ 将来只会剩一条** ⇒ ⇒ **⇒ 所以它是共享实现**· ⚠ **六条硬边界**（⚠ 只剪那一族 · 给新来的留位置 · 剪最旧的 · **剪了哪几个必须写出来** · ）（详记于 git log） |
| `scripts/attribution_readiness_audit.py` | 双机 | 是 | **「归因链就绪」体检**（§5.172 · **只读 · 非探针**）：⚠ **「红的归因」那条链此刻跑不跑得通** ⇒ ⇒ **四个面分开报**（⚠ ① 输入面 ② 采集完整面 ③ 可达面 ④ 缺口面）· ⚠ **四态**（⚠ `READY` / `PARTIAL` / `BLOCKED` / `UNJUDGEABLE` ⇒ ⇒ **不可判 ≠ 就绪**）· ⚠ **⚠ 本波测到的真病**：⚠（详记于 git log） |
| `tests/test_attribution_readiness_audit.py` | 双机 | 是 | **「归因链就绪」体检的合同测试**（§5.172 · **33 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 33 项** ⇒ ⇒ **两个口径一致**））：⚠ **hermetic**（⚠ 夹具自带假账本 ＋ 假观测 ＋ 假采集目录 ＋ **假探针实物**（⚠ 临时仓里放三个 ⇒ ⇒ 「该有三个」）⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）（详记于 git log） |
| `scripts/domain_boundary_audit.py` | 双机 | 是 | **「两域边界对账」体检**（§5.144 · **只读 · 非探针**）：⚠ **方案自己给自己的那条「两域分开」的承诺**（⚠ §3.1 第 ② 条）· ⚠ **四个面分开报**（⚠ 授权 / 边界自洽 / 回执 / 各归各的台账）· ⚠ **两桶**（⚠ `REPO` / ⚠ `CROSS_REPO`）· ⚠ **四态**（⚠ `INTACT` / `BROKEN` / `UNJUDGEABLE` / `DRIFT` ⇒ ⇒ ）（详记于 git log） |
| `scripts/declared_count_audit.py` | 双机 | 是 | **「散文里的条数声明」体检**（§5.149 · **只读 · 非探针**）：⚠ **方案自己给自己的那条「声明不许腐」的承诺**（⚠ USER-ACTIONS **#92** · ⚠ 由来见表下脚注）· ⚠ **四个面分开报**（⚠ `anchored` 认领了的逐条对账 · ⚠ `unanchored` 没人认领的报原文 · ⚠ `historical` 不参与对账但要报数 · ⚠ `process_record` 过程记录区不参）（详记于 git log） |
| `tests/test_evidence_index_audit.py` | 双机 | 是 | **「证据索引」体检的合同测试**（§5.140 · **48 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 48 项** ⇒ ⇒ **两个口径一致**））：⚠ **hermetic**（⚠ 夹具自带假索引表 ＋ 假仓内文件清单 ⇒ ⇒ **不读真仓** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **夹具必须能区分两个面**（⚠ 首跑一个**等价变异** ⇒ ⇒）（详记于 git log） |
| `tests/test_invariant_audit.py` | 双机 | 是 | **「方案不变量」体检的合同测试**（§5.141 · **89 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 88** ⇒ ⇒ **两个口径一致**））：⚠ **hermetic**（⚠ 夹具自带假方案文档 ＋ 假台账 ＋ 假仓根 ⇒ ⇒ **不读真仓** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓只钉关系**（⚠ 绝对数只在夹具里钉 ⇒ ⇒ ） · 只读（详记于 git log） |
| `tests/test_section_number_registry.py` | 双机 | 是 | **「号归属台账」的合同测试**（§5.134 · **65 项**）：⚠ **hermetic**（⚠ 夹具自带假仓 ＋ 四份 markdown ＋ **两份同名基名文档** ＋ 一份归档件 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **「已证洞」逐条独立复核**（⚠ 那份文件确实存在 ＋ 确实没有这一号）⇒ ⇒ ⚠ **完整性断言**（⚠ 一处引用都不许漏）⇒ ⇒ ⚠ **变异层 `s5134`：28 点** |
| `tests/test_section_pointer_audit.py` | 双机 | 是 | **「章节锚点」的外部入口审计的合同测试**（§5.133 · **84 项**）：⚠ **hermetic**（⚠ 夹具自带假方案文档 ＋ 假入口文档 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5133`：30 点** |
| `tests/test_model_residency_audit.py` | 双机 | 是 | **「模型常驻」记账方对账的合同测试**（§5.130 · **67 项**）：⚠ **hermetic**（⚠ 夹具自带假仓根 ＋ 假对端 ⇒ ⇒ **不读机器状态**）⇒ ⇒ ⚠ **真仓断言 6 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5130`：21 点** |
| `tests/test_restore_drill_audit.py` | 双机 | 是 | **恢复演练回执对账的合同测试**（§5.129 · **37 项**）：⚠ **hermetic**（⚠ 夹具自带假仓根 ＋ 假回执 ＋ 夹具声明方脚本 ⇒ ⇒ **不读机器状态**）⇒ ⇒ ⚠ **真仓断言 6 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5129`：15 点** |
| `tests/test_release_manifest_audit.py` | 双机 | 是 | **发布清单接缝审计的合同测试**（§5.123 · **31 项**）：⚠ **hermetic**（⚠ 夹具自带 git 仓 ＋ 夹具快照 ＋ 夹具 plist ＋ **注入的清单** ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 6 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5123`：12 点** |
| `tests/test_deploy_tree_audit.py` | 双机 | 是 | **部署态快照审计的合同测试**（§5.122 · **43 项**）：⚠ **hermetic**（⚠ 夹具自带 git 仓 ＋ 夹具快照 ＋ 夹具 plist ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 6 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5122`：12 点** |
| `tests/test_candidate_source_audit.py` | 双机 | 是 | **候选链基线归属审计的合同测试**（§5.121 · **34 项**）：⚠ **hermetic**（⚠ 夹具仓 ＋ 夹具源树 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 9 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5121`：10 点** |
| `~/Project/fleet-ops/` | mini | 是 | 多机运维单一事实源仓（2026-10-23 装）：`inventory/hosts.toml` 唯一清单 ＋ Ansible/SwiftBar/看板全部生成；**独立于本仓**，本仓只登记不维护 |
| `~/Project/fleet-ops/generated/INVENTORY.md` | 双机 | 是 | **机器清单的可读投影**（2026-11-07 新增，由 `tools/inventory_gen.py` 从 `inventory/hosts.toml` 生成 ⇒ ⚠ **请勿手改**）：29 台表 ＋ 域×状态汇总 ＋ 每台备注；⚠ **不是第二个事实源** —— 要改机器改 `inventory/hosts.toml` 再 `make gen` |
| `~/.local/state/fleet-ops/state.json` | mini | 是 | fleet-ops 5 分钟周期采集产物（`com.fleetops.cycle`）：⚠ **27 台**（清单 29 台 ⇒ `lab-gw-01`/`muse` 不在采集范围）up/down/水位/告警；**只读引用**，写者唯一属 fleet-ops |
| `scripts/cards_prune_orphans.py` | 双机 | 是 | **卡片视图孤儿清理**（#18④，2026-10-28）：只删「带 `cards generate` 生成标记且 SSOT 已无对应行」的 md（手写卡/README 永不删）；干跑默认，`--apply` 真删并留名册 `_pruned-orphans.txt`；mini cron 05:30（generate 后）
| `scripts/kems_reflux_candidates.py` | 双机 | 是 | **kems 周审回灌候选清单生成器**（方案 B，2026-10-30 拍板）：扫 `~/.kems-pilot/domains/*/instances.yaml`，滤敏感域（`work-*`）与已裁决（`reflux/_adjudicated.txt`）→ `~/.kems-pilot/reflux/weekly-<ISO周>.md`（上限 30）；**零写入 `~/Documents`**（accept 落 `_knowledge/` 的写方是下一步，未实现）；mini cron 周一 06:10 |
| `~/.kems-pilot/reflux/` | mini | 是 | 周审清单与已裁决名单（append-only `_adjudicated.txt`）；**人逐条裁决的唯一入口**（方案 B：机器只出候选，accept 才回流） |
| `scripts/sched_health_check.py` | 双机 | 是 | **调度链健康守卫**（2026-10-30）：cards/kems 两条日链的日志 mtime ≤30h，超期 Bark 推送 + 退出码 2（「守卫不跑没人看见」§5.77 的对策，本守卫自身也挂 cron 09:00）；日志 `~/.local/log/sched-health.log`；⚠ 2026-11-08 增 crontab 完全重复条目检测（读 `crontab -l`，忽略空行与注释行，完全相同的行每条只报一次并给出现次数；有重复 Bark 推送 + 退出码 2，无重复通过，⚠ crontab 读不到只报「不可判」不许折成「无重复」） |
| `scripts/weekly_adjudication_check.py` | mini | 是 | **周裁决进度守卫**（2026-10-30）：本周合格 episode（12 段链完整，`mode=ro` 查 event-ledger）< 3 则 Bark 推送补办提醒；cron 周日 20:00 |
| `scripts/closeout_retention_audit.py` | 双机 | 是 | **closeout 收尾快照的超龄只读审计**（2026-12-09 治理波次立项 · 同日降级为非探针定位）：⚠ **非探针**（文件名非 `*_probe.py` ⇒ 探针数仍 13 · 门禁面仍 41）⇒ ⚠ **只读 · 只报告不删除**（清理必须人工批准——2026-12-09 的 11 月 161 份 / ~10G 清理即人工批准后执行）：扫 `~/.local/state/work-agent/closeouts/`（`CLOSEOUT_ROOT` 环境变量可注入 ⇒ CI 可 hermetic），逐快照报 mtime / `age_days` / 子条目数（`--measure-bytes` 才递归求体量）；根目录不存在 ⇒ 退出码 3「不可判」，不许折成 0 份；超龄（默认 >30 天，`--max-age-days` 可调）⇒ 退出码 2；`age_days` 每次跑必变 ⇒ 已登记 `VOLATILE_FIELDS` |
| `tests/test_closeout_retention_audit.py` | 双机 | 是 | **closeout 超龄审计的合同测试**（2026-12-09 · **9 项**（⚠ **守卫口径＝静态 `def test_` 计数**））：⚠ **hermetic**（⚠ 夹具自带假 `CLOSEOUT_ROOT` ⇒ ⇒ **不读本机真实快照目录** ⇒ ⇒ **两台机跑出来的数必须一样**）· ⚠ **只读合同**（⚠ 审计跑完前后夹具 mtime / 条目逐项不变）· ⚠ **零 skip 面**（⚠ 本文件不写 skipUnless ⇒ ⇒ 不触发 `KNOWN_SKIP_SURFACE` 登记） |
| `~/.local/state/work-agent/closeouts/` | 双机 | 是 | 会话收尾快照目录（2026-12-09 实测 480 份 / 21G；治理波次人工批准清理 11 月 161 份 / ~10G）；超龄读数工具 `scripts/closeout_retention_audit.py` |
| `scripts/decision_sync_audit.py` | 双机 | 是 | **决策同步对账审计**（2026-12-10 体系优化 W-S1 · 非探针）：比对 Genesis `registry/decisions.md` 工程指针表与看板 `global-command-board.json` 的 pending/history，三态读数 SYNCED / DRIFTED_PENDING / DRIFTED_HISTORY（读数不是锁，对齐 DEC-20261209-12 候选的双向对账腿）；`GENESIS_ROOT` 可注入 ⇒ CI 可 hermetic；根不可判 ⇒ 退出码 3，有漂移 ⇒ 2 |
| `tests/test_decision_sync_audit.py` | 双机 | 是 | **决策同步审计的合同测试**（2026-12-10 · **10 项**（守卫口径＝静态 `def test_` 计数））：hermetic（假 decisions.md + 假看板 JSON 三态夹具）· 只读合同（夹具逐字节不变）· 零 skip 面 |
| `tests/test_j05_isolation_contract.py` | 双机 | 是 | **J05 隔离回执的合同测试**（2026-12-10 W-X2 · L2→L3 SOP 首个用例 · **7 项**（守卫口径＝静态 `def test_` 计数））：夹具为回执形状（非实时数据）——四字段完整性 + 诚实边界声明（"Does not establish"）+ 隔离三断言（stopped / 无网卡 / 不自启）· 零 skip 面 | 会话收尾快照目录（2026-12-09 实测 480 份 / 21G；治理波次人工批准清理 11 月 161 份 / ~10G）；超龄读数工具 `scripts/closeout_retention_audit.py` |
| `tests/test_plan_lifecycle_contract.py` | 双机 | 是 | **计划文档生命周期的合同测试**（2026-12-09 治理波次 B2 立项 · **8 项**（⚠ **守卫口径＝静态 `def test_` 计数**））：盯 SUPERSEDED 声明持续存在（防静默复活）· KNOWN_PLANS 登记与文件实况一致 · 活跃入口 ≤1（防第二事实源）· ⚠ **hermetic**（只读本仓文件与字符串夹具）· ⚠ **零 skip 面** |
| `tests/test_session_leases_contract.py` | 双机 | 是 | **会话占用租约的合同测试**（2026-12-09 治理波次 B3 立项 · **8 项**（⚠ **守卫口径＝静态 `def test_` 计数**））：盯 `config/session-leases.json` schema 形状 · 活跃租约同路径冲突读数 · 过期 stale 读数 · ⚠ **读数不是锁**（占用的执行纪律仍在多会话并发提交纪律条，本合同只报告供人裁决）· ⚠ **hermetic** · ⚠ **零 skip 面** |
| `~/Library/LaunchAgents/com.omostation.cockpit-dashboard.plist` | mini | 是 | **裁决链入口守护**：cockpit dashboard 端口 **8090**（部署副本 `cockpit dashboard` 的 `COCKPIT_DASHBOARD_PORT` 设计默认 8090；gui 域 LaunchAgent `com.omostation.cockpit-dashboard`，程序 = `~/.local/opt/omostation/projects/cockpit/.venv/bin/python -m cockpit.dashboard_server`，`KeepAlive.Crashed`）。⚠ **2026-12-06 实测订正**：8090 `/api/health` 200、8091 无监听；2026-10-30 旧登记「`/Library/LaunchDaemons/com.local.cockpit-dashboard.plist` + 8091」与现装置不符（详见 git log） |
<!-- contract-table:end -->

> ⚠ **§5.147 那条的由来**：`docs/DOC-LAYERS.md` 里的**资产条数声明**曾长期腐着（⚠ 那是本判据的起因；⚠ **§5.149 已把四册登记成【在册声明面】**（⚠ 2026-11-09 加进 `docs/2026-11-08-STUDIO-FLEET-GOVERNANCE-PLAN.md` ⇒ ⚠ 因为批次 1 让它第一次有了【可认领的条数声明】⇒ ⇒ 按「**有认领的册必须被登记**」补进去），⚠ 那句「登记 **23** 项资产」从此只作历史叙述）。

## 常用命令

- 巡检（健康闸门，exit 0 = 全绿）：`scripts/um870_monitor.sh`
  - 覆盖：存储水位 / VM 存活 / 备份新鲜度 / 双 worker 健康 / 每日闭环结果 / bot 存活 / 还原演练 90 天
  - `~/.localbrain-bot-expected-offline` 列出**有意关机**的 bot，掉线不告警（只在日志标注）
  - `~/.localbrain-last-restore` 存 ISO 日期，演练后用 `date +%F > ~/.localbrain-last-restore` 更新
- 每日真实闭环：`scripts/daily_jobs.sh` → 末行 `DONE <summary> :: <detail>`；**有任务失败则退出码非零**（stderr 打印 `FAILED_TASKS=n`）
- 异机备份：`scripts/sync-backups.sh` → `SYNC_OK newest=...`；48h 内无新备份或源端不可达则 exit 1（**源端异常时中止，本地副本保持不动**）
- 建 VM（**改 PVE，需批准**）：`scripts/new-vm.sh <vmid> <name> <cores> <mem_mb> <disk_gb> <ip_last_octet>`
- bot 节点初始化（目标机上执行）：`scripts/bot-init.sh <bot名> [--pubkey <文件>] [--fresh-identity]`
- macOS mini 只读盘点：`scripts/mini_inventory.sh`
  - 输出硬件 / 磁盘 / SSH 别名 / **已装 LaunchAgent 清单** / **crontab 清单** / `~/.localbrain-*` 契约标记的存在性
  - **查运行态用这条命令，不要读本文的快照** —— 快照必腐
- 决策同步对账审计（**非探针 · 只读读数，对齐 DEC-20261209-12 候选**）：
  - `python3 scripts/decision_sync_audit.py` —— Genesis decisions.md 工程指针 vs 看板 pending/history 三态对账（SYNCED / DRIFTED_PENDING / DRIFTED_HISTORY）；漂移 ⇒ 退出码 2，GENESIS_ROOT 不可判 ⇒ 3
- closeout 收尾快照超龄只读审计（**非探针 · 只报告、不删除、不写任何文件**）：
  - `python3 scripts/closeout_retention_audit.py` —— `~/.local/state/work-agent/closeouts/` 逐快照报 mtime / 年龄（`age_days`）/ 超龄清单（默认 >30 天，`--max-age-days` 可调，`--measure-bytes` 递归求体量）
  - `CLOSEOUT_ROOT` 可注入（CI 可 hermetic）；超龄 ⇒ 退出码 2；根目录不存在 ⇒ 退出码 3「不可判」；非 CI 门禁（无 workflow 步骤 ⇒ 门禁面仍 41）
- 记忆层只读探针（**不写文件、不碰记忆面**）：
  - `python3 scripts/memory_layer_probe.py --mode inventory` —— 台账声明的每条路径在本机是否存在、实测体量
  - `python3 scripts/memory_layer_probe.py --mode ingest` —— 谁在读 `~/Documents`、覆盖了哪些 `@域`、单位域/家庭域暴露体量
  - `python3 scripts/memory_layer_probe.py --mode recall` —— §4.3 的**第三个读数**：**默认 env 下有没有被证明的真实召回执行**（读 omostation 自己写的只追加观测文件 `<state-root>/runtime/mos/observations.jsonl`）＋ **判据存不存在** ＋ **谁负责让它非 0**
  - `--fail-on-unit-exposure` 时检出单位域暴露即退出码 2（CI 用）；`--fail-on-declaration-drift` 时本机专属声明漂移即退出码 3
  - `python3 scripts/memory_layer_probe.py --mode fuel` —— §4.3 的**第四个读数**：**记忆链的「两端交集」** —— 摄入根声明可检索的资料 ⇒ **索引里已索引了多少文档**
  - `python3 scripts/memory_layer_probe.py --mode entries` —— §4.3 的**第五个读数**（**§5.87**）：**统一召回入口** —— **四个 MCP 召回入口（kos / gbrain / cockpit / funes）用【同一把尺子】量「有没有可召回的内容」**
  - **登记**（可机检）：合同测试 **121 项** · 变异 52/52  · 退出码 2 / 3（演进史见 git log）
- **读数出处合同**（`scripts/_provenance.py`）：统一注入 `measured_from` / `machine_id` / `machine_node`，合同测试见契约表。
- **读数出处合同**（`scripts/_provenance.py`）：统一注入 `measured_from` / `machine_id` / `machine_node`，合同测试见契约表。
- **非探针只读审计工具**（`scripts/candidate_source_audit.py`、`scripts/deploy_drift_audit.py`（部署副本漂移：三部署仓 dirty/指针/哨兵字节 vs canonical）、`scripts/deploy_tree_audit.py`、`scripts/fleet_worker_drift_audit.py`、`scripts/model_residency_audit.py`、`scripts/pve_backup_integrity_audit.py`、`scripts/action_page_coverage_audit.py`、`scripts/section_pointer_audit.py`、`scripts/section_number_registry.py`、`scripts/ci_scope_audit.py`、`scripts/ci_gate_reachability_audit.py`、`scripts/rule_registry_scope_audit.py`、`scripts/self_limit_audit.py`、`scripts/pending_item_audit.py`、`scripts/evidence_index_audit.py`、`scripts/data_class_audit.py`、`scripts/domain_boundary_audit.py`、`scripts/gate_semantics_audit.py`、`scripts/declared_count_audit.py`、`scripts/suite_denominator_audit.py`）：均为只读工具（探针数仍 13、门禁面仍 41），逐项路径与合同测试项数见上方契约表（配套合同测试含 `tests.test_deploy_tree_audit`、`tests.test_fleet_worker_drift_audit`、`tests.test_model_residency_audit`、`tests.test_release_manifest_audit`、`tests.test_release_closure_audit`、`tests.test_release_unit_audit`、`tests.test_backup_release_audit`、`tests.test_backup_scope_audit`、`tests.test_restore_drill_audit`；Studio 分组演进另见 §5.92）。
- **变异 harness**（§5.96，`scripts/mutation_harness.py`）：**七十二层、1124** 个变异点的**手动尺子**（`CAUGHT`/`CRASH`/`INVALID`/`POINT_COUNT`/`MISSED` 五类判定，不接 CI）；用法 `python3 scripts/mutation_harness.py <repo> <target> [base_sha]`（演进史见 git log 与 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md`）。
- Agent Cell / W1 验收线读数只读探针（**不写文件、不调用 verifier**）：
  - `python3 scripts/agent_cell_probe.py --mode all` —— 那几条读数到底是「**真的是 0**」还是「**读不到**」，＋ 读数产物新鲜度（`generated_at`），＋ 写方/读方路径与 verifier 的接线状态
  - `--fail-on-stale` 读数过期退出码 2 / `--fail-on-unreadable` 存在「被当成 0 的读不到」退出码 3（CI 用）
  - `--fail-on-path-divergence` **状态目录分叉**退出码 5 —— 运行时（`projects/omo/src/omo/resident/cell_state.py` 的 `ROOT=parents[N]`）与采集器读的不是同一个目录；探针**从源码推导**写方路径，不写死
  - `--fail-on-declaration-drift` 时本机专属声明漂移即退出码 6
  - **登记**（可机检）：合同测试 **57 项** · 变异 **36/36 全被抓住** · 退出码 2 / 3 / 5 / 6
- 知识策展候选集只读探针（**不写文件、不读文件内容**，只看路径与 mtime）：
  - `python3 scripts/curation_candidates_probe.py` —— W1 ①「选取规则」的实测：按 mtime 窗口（7/14/30 天）× 类型限制（docx/pdf/md）算出**每个域**的候选数；**单位域与家庭域默认排除**
  - `--max-per-domain N` 输出候选清单（路径 + mtime + 大小 + 来源层）；`--fail-on-unit-exposure` 检出单位域候选即退出码 2（CI 用）
  - ⚠⚠⚠ **读数自带判定**（§5.63）：`verdict` / `verdict_conditions` / `verdict_notes` —— **无条件计算**（不依赖 `--fail-on-*`）⇒ **退出码行为一字不变**
  - **登记**（可机检）：合同测试 **58 项** · 变异 5/5  · 退出码 2 / 3 / 4 /（演进史见 git log）
- kems 蒸馏链只读探针（**不写文件、不跑 kems 脚本、不读域内原始资料内容**）：  - `python3 scripts/kems_pipeline_probe.py` —— W1 ② 的实测：每域实例数（读 `~/.kems-pilot/domains/<域>/instances.yaml`）、管道状态快照年龄（`asof`）、域控制面年龄 —— **三者分开报，「停更」≠「从来没有」**
  - `--fail-on-stale` 快照过期退出码 2 / `--fail-on-gate-alert` 门禁告警退出码 3 / `--fail-on-stale-control` 控制面停更退出码 4（CI 用）；`--fail-on-declaration-drift` 时本机专属声明漂移即退出码 5
  - ⚠⚠⚠ **读数自带判定**（§5.63）：`verdict` / `verdict_conditions` / `verdict_detail` —— **无条件计算**（不依赖 `--fail-on-*`）⇒ **退出码行为一字不变**
  - **登记**（可机检）：合同测试 **49 项** · 变异 5/5  · 退出码 2 / 3 / 4 / 5（演进史见 git log）
- 卡片记录只读探针（**不写文件、不跑 `cards migrate`、只读 frontmatter 不读正文**）：
  - `python3 scripts/card_records_probe.py` —— **A3 主环（周回顾）的燃料**读数：可见卡片数 ＋ 唯一 id ＋ status 分布 ＋ 最新 mtime，**＋ 与 SSOT 库（`~/Workspace/data/cards/cards.db`）是否一致**
  - `--fail-on-ssot-divergence` 退出码 2（可见记录与 SSOT 不一致）/ `--fail-on-stale` 退出码 3（超过阈值天数没有新增）
  - `--fail-on-no-scheduler` 退出码 4（**产出链两侧都没有 cron/launchd 条目** —— 实测：发布侧与创建侧**都没有**调度，卡片不会自己更新）；并检查**代码声明的 SSOT 路径**与审计工具的候选路径是否一致（实测**不一致** → 卡片审计从未跑成过）
  - **登记**（可机检）：合同测试 **158 项** · 变异 **75/75  · 退出码 2 / 3 / 4 / 5 / 6 / 7 /（演进史见 git log）
- 方案自审只读探针（**不写文件、不跑测试、只读文档与源码文本**）：
  - `python3 scripts/plan_coverage_probe.py` —— 把「**声明与执行之间的缝隙**」这条规律用在**方案自身**：`AGENTS.md` 的登记条目与实物对账（探针在不在、合同测试项数对不对、退出码源码里有没有），外加 §4 十个角度的**探针覆盖缺口**（哪些角度只有文字声明、没有机器可判的读数）
  - `--fail-on-plan-drift` 退出码 2（缺引用 / 未登记探针 / 项数对不上 / 退出码对不上 / **说多了** / **底片漂移**（含**太长的行**） / **假设层漂移** / **行动页漂移** / **§7·§8 漂移** / **清单自身漂移** / **收敛漂移** / **撤回残留** / **§7 重跑锚点漂移**）
  - ⚠ **「门禁面」段**（§5.118）：⚠⚠⚥ **绿灯的边界必须被写下来，也必须被机检** —— ⚠ **13 个探针的源码里共有 41 个唯一门禁面**（⚠ **11 个探针有面** · ⚠ **探针 × `--fail-on-*` 旗标**）⇒ ⇒ ⚠ **49 个调用组合**（⚠ **多出的 8 个是 `--mode` 变体 ⇒ 变体不是新面**）⇒ ⇒ ⚠ **⇒ 而日常巡检跑的是 `[探针, --json]` ⇒ ⇒ 41 个面一个都不被调用** ⇒ ⇒ ⚠ **⇒ 「漂 0」只覆盖【声明 vs 实测】那一层**⇒ ⇒ ⚠ **⇒ 而 14 个「两机都红」的面一直是静默的…
  - **登记**（可机检）：合同测试 **340 项** · 变异 **108/108** · 退出码 2 / 3（演进史见 git log）
- **回灌预演脚本**（`scripts/rehearse_card_migration.py`，非探针，仅沙箱副本运行、不接 CI）：在 SSOT 副本上实跑 `cmd_migrate` 并验证回灌结果。
- 家庭域只读探针（**不写文件、不执行被检查的脚本、不扫全网段、不打印任何响应正文**）：
  - `python3 scripts/home_domain_probe.py` —— §4.10 家庭域角度的**第一个读数**：**只问「接线」三面**，**不重复**知识面的读数（`kems_pipeline_probe` 已覆盖 `family` 域）—— ① `home-agent` 仓**在不在版本控制下** ② 交付状态报告**停更几天** ③ **HA 地址**代码与文档是不是同一个 ④ 本机**有没有调度**在跑家庭域 ⑤ `_knowledge` 占家庭域多少 ⑥ **设备还在不在**
  - `--mode offline`（默认，**CI 跑这个**：不发任何网络请求）/ `--mode reachability` / `--mode all`；全部外部路径可注入（`--home-agent/--family-doc/--crontab-file/--launchd-dir/--inventory/--root/--port`）
  - `--fail-on-unwired` 退出码 2（家庭域**一条接线都没有**）—— ⚠ **本轮不接进 CI 门禁**（§4.9「不再加门禁」；且要等口径裁决）；`--fail-on-declaration-drift` 时本机专属声明漂移即退出码 3
  - **登记**（可机检）：合同测试 **48 项** · **变异 5/5 全被抓住**（§5.53 层 H1–H5） · 退出码 2 / 3
- bot 派工端只读探针（**不写文件、不派工单、不 SSH 进 bot**）：
  - `python3 scripts/bot_dispatch_probe.py` —— §4.5 集群（bot 池）角度的**第一个读数**：权威清单声明几台 bot、`scripts/daily_jobs.sh` 的派工目标里**有没有 bot**、派工器代码的**真实路径**（从 `~/Workspace` 源码推导，不写死）、以及**两份注册表**（`scripts/ops_engine/config/ops_config.json` ↔ `config/assets.json`）的连线强度
  - `--mode offline`（默认，**CI 跑这个**：GitHub runner 上没有 bot 网段，跑 fleet 是假红）/ `--mode fleet` ＋ `--ssh mbp` / `--probe-ssh`（追加只读 `/etc/machine-id`，**默认关**）
  - `--fail-on-registry-drift` 退出码 2（**声明自相矛盾**）／`--fail-on-worker-down` 退出码 7／`--fail-on-identity-mismatch` 退出码 8／`--fail-on-unwired-dispatch` 退出码 9；`--fail-on-declaration-drift` 时本机专属声明漂移即退出码 10
  - **登记**（可机检）：合同测试 **131 项** · 变异 6/6  · 退出码 2 / 7 / 8 / 9 / 10（演进史见 git log）
- 模型/网关层只读探针（**不写文件、不改配置、输出里只有 key 指纹没有明文**；只读 HTTP 端点含 `/v1/models`、`/api/v1/models`、`/api/status`、`/api/v1/nodes`、`/v1/models/status`、`/api/v1/nodes/{id}/diagnostics`、`/api/tags`、`/api/ps`，显式不调用 `/models/{id}/load`）：
  - `python3 scripts/model_gateway_probe.py` —— §4.1 模型角度的**第一个读数**：双网关清单（进程/端口/launchd/guard）、**key 指纹对账**、路由表（`~/.config/omlxc/config.toml` 的模型/落点/后端 ＋ **多落点模型**）、各推理端点的模型清单、**逐条落点存在性核对**、**端口归属（§5.41）**
  - `--mode offline`（默认，**CI 跑这个**：runner 上既没有网关进程也没有 omlxc 路由表）／`--mode fleet` 加测端点／`--peer mbp` 加测对机
  - `--fail-on-config-drift` 退出码 2（**声明与实测自相矛盾**）／`--fail-on-shared-key` 退出码 3（**共用同一把 key**，安全项）／`--fail-on-route-ambiguity` 退出码 4；`--fail-on-declaration-drift` 时本机专属声明漂移即退出码 5。**落点漂移只报告、不拦**（§4.9「不再加门禁」）
  - ⚠ **「跨探针接线」段**（§5.84）：⚠ **共享实现 `scripts/_declared_vs_measured.py` ＋ 合同测试 `tests/test_declared_vs_measured.py` **65 项**（⚠ **§5.109：59 → 65**，新增「**「不可判」这个声明取值**」**6 项** —— ⚠ **读不到不许变 MATCH**（假绿）· ⚠ **读到数 ⇒ 判红（自过期）** · ⚠ **不许算进 machine_relative**） ＋ 契约测试 `tests/test_declaration_drift_exit.py` **7 项…
  - **登记**（可机检）：合同测试 **419 项** · 变异 **7/7  · 退出码 2 / 3 / 4 / 5（演进史见 git log）
- 算力层只读探针（**不写文件、只测已授权资产、不碰未授权**）：
  - `python3 scripts/compute_capability_probe.py` —— §4.4 算力角度的**第一个读数**：**五处**声明处对账（work-agent `config/assets.json` ＋ omostation `nodes.yaml`/`engines.yaml` ＋ local-ops `services.yaml` ＋ omlxc `config.toml` ＋ `ops_config.json` 的 bot 池）＋ **声明健康** ＋ **「能不能用」**
  - `--fail-on-registry-drift` 退出码 2 / `--fail-on-coverage-gap` 退出码 4；`--fail-on-declaration-drift` 时本机专属声明漂移即退出码 5
  - **登记**（可机检）：合同测试 **91 项** · 变异 16/16  · 退出码 2 / 3 / 4 / 5（演进史见 git log）
- 目标与愿景只读探针（**不写文件、只读源码文本推导仪表要什么**）：
  - `python3 scripts/goal_vision_probe.py` —— §4.8 目标与愿景角度的**第一个读数**：北极星**声明处对账**（同一组数字被 6 处各写一遍）＋ 环 I 闭合标志判定（**产出 ∩ 本人裁决 ∩ 据裁决改进**）＋ 闭合标志**仪表**与事件台账的 **schema 对账** ＋ bet 台账三轴分布 ＋ 目标 bet 的**登记处对账**
  - `--fail-on-vision-drift` 退出码 2（声明处数值不一致，**或本方案擅自改了愿景**）／`--fail-on-ledger-drift` 退出码 3（台账样本数 ≠ 实测）／`--fail-on-meter-drift` 退出码 4（仪表与台账 schema 对不上）／`--fail-on-claim-drift` 退出码 5（bet 引用的路径在实物里不存在）；`--fail-on-declaration-drift` 时本机专属声明漂移即退出码 6
  - **登记**（可机检）：合同测试 **135 项** · 退出码 2 / 3 / 4 / 5 / 6 · **变异 70/70 全被抓住**（§5.55 层 **V63–V68 6/6** ＋ §5.56 层 **V69–V75 7/7**）
- 规划层只读探针（**不写文件、只读蓝图/台账/快照/cron 文本，不执行被检查的脚本**）：
  - `python3 scripts/planning_probe.py --mode all` —— §4.7 规划角度的**第一个读数**：**日历层**（Plan 日历到底是什么 · 今天在哪个窗口 · 台账窗口有没有按 A1 重同步 · 日历表自带的「唯一验收问题」列）＋ **读数层**（三个读数各自**是不是活的**）＋ **入口层**（Panorama Agent Brief 停更的**根因**）
  - **登记**（可机检）：合同测试 **107 项** · 变异 49/49 （演进史见 git log）
- 治理层只读探针（**不写文件、不改配置、不执行被检查的脚本**，只编译不运行）：
  - `python3 scripts/channel_probe.py --mode all` —— §4.9 环 II 闭合标志「**bin 与调度入口数下降**」的**可复现性** ＋ **活通道普查**（每条排程条目判「它到底能不能真跑」）
  - **登记**（可机检）：合同测试 **51 项** · 变异 16/16 （演进史见 git log）
- 手机推送：`scripts/push_alert.sh "标题" "内容"`（未配 `.secrets/push-url` 则自动跳过）

## Project layout

- `docs/` — 架构与运维文档：`ROADMAP.md`（愿景地图 · **七域 SSOT**）、`DOC-LAYERS.md`（资料分层与权威性 · **先读**）、`VMBR1-MIGRATION-RUNBOOK.md`（沙盒网迁移步骤 · **执行前必读**）、`TASK-PROTOCOL.md`（lb-task/0.1 规范）、`SSH_ACCESS.md`、`NETWORK_SECURITY.md`、`RECOVERY.md`、`DEPLOYMENT_PLAN.md`、`WISP-CUTOVER.md`
- `scripts/` — MBP 侧运维脚本（Bash）；`scripts/tasks/` 是投喂给 worker 的任务源：`*.py` → 101，`102/*.js` → 102
- `tasks/` — `PROGRESS.md`（施工总账，每项带证据）、`USER-ACTIONS.md`（需用户动手的事：实物/凭证/家庭登记）、各类登记表与步骤卡
- `reports/` — 盘点与审计证据
- `preseed/` — Debian 预置种子与公钥（`*.seed` 含口令，已 gitignore）
- `local-brain-agent-handoff-v4/` — 原始交接包，**自带 `AGENTS.md`**（只读优先、变更机制、事实标注、交付标准）；**该目录为 L3 冻结基线**，施工依据以根目录为准；在该目录内工作时以它的规则为准

## Code style

- Bash：`#!/bin/bash` + 首行中文注释说明用途与用法
- 只读脚本用 `set -uo pipefail`（优雅降级），变更类脚本用 `set -euo pipefail`（快速失败）
- 凭据一律从 `.secrets/` 读，不硬编码、不落盘；JSON 解析用内联 `python3 -c`；`curl` 一律带 `--max-time`
- 路径基准 `$HOME/Project/work-agent`；IP 与设备名集中在脚本顶部变量，便于扩缩
- 任务脚本（`scripts/tasks/`）必须自包含、只输出**单行 JSON**（worker 按行取 stdout）
- 无 tab；注释用中文

## Testing instructions

本仓已配置 `.github/workflows/project-check.yml`，在 PR 与指定分支 push 时运行离线检查；不以离线检查替代现场验收：

- 先运行 `python3 scripts/project_check.py`（计划、资料、候选代码与 shell 语法检查）；新增运行能力按任务的负向、超时与恢复验收执行，记录未跑项。
- **变异 harness 合同**（§5.99）：`python3 -B -m unittest tests.test_mutation_harness` 当前 **5 项**；⚠ **尺子必须有尺子量** —— ① **作用域静态体检**：⚠ **模块级函数不许引用未在模块级定义的名字**（⚠ **§5.99 的现场：收编时把 `PROBE` 挪进 `main()` ⇒ 成了局部变量 ⇒ `one_mutation()` 每层都 NameError**）② **尺子能跑**：最小夹具真跑一遍 `one_mutation()` ③ **锚点体检**：19 层 × 每个变异点的锚点都必须命中当前源码（⚠ **「点失效」是静默的**）④ **登记自洽**：每层都要有探针路径 ＋ 判据集合；⚠ **两道防假绿**：⚠ **不许给模块赋 `PROBE`（那会凭空创建全局 ⇒ 把 bug 抹掉）** ＋ ⚠ **基线必须先全绿（红基线 ⇒ 是夹具坏了，不是尺子抓到了）**；⚠ **它进 CI**（⚠ **目标源码演进而锚点没跟上 ⇒ CI 红**）
  - **Studio 维护与 release builder 合同**（§5.94–§5.95 / §5.102 gateway monitor）：`python3.13 -B -m unittest tests.test_studio_maintenance` 当前 **68 项**；其中 `ReleaseBuilder` 合同 **28 项**，钉住 12 文件 exact release 可补写缺失 review manifest、既有 6 文件 exact release 可补齐 6 个 gateway 文件、partial gateway 拒写、不覆盖既有文件/manifest、
  - **Studio 健康探针合同**：`python3 -B -m unittest tests.test_studio_health_probe` 当前 **20 项**；⚠ 钉住三件事 —— ① **401 与「连不上」不许折**（⚠ `urllib.error.HTTPError` 是 `URLError` 的子类 ⇒ ⇒ 旧实现 `except (OSError, URLError): pass` 把 401 一起吞了 ⇒ ⇒ **后端活着也报「不可达」⇒ ⇒ 恒假阴性**；⚠ 实测：2026-11-08 两台 studio 的 omlx 都活着，回执却一直在说「不在」）② **凭据只进 HTTP 头**（⚠ 读 `~/.omlx/admin_api_key` ⇒ 不进 argv、不进日志、不进回执 ⇒ 只报存在性与权限）③ **身份不许硬编码**（⚠ `node_id` 解析链：`WORK_AGENT_NODE_ID` → `~/.local/share/work-agent/node-id`（每机自持 ⇒ **PROVEN**）→ `config/studio.json`（随 release 下发 ⇒ **DECLARED**，⚠ 区分不了机器）→ 主机名（**HOSTNAME**））· ⚠ **hermetic**（⚠ 回环临时后端 ＋ 临时 home ⇒ ⇒ **不读真机态**）· ⚠ **CI 跑的是 `python3 -B`（⚠ ⇒ 不落字节码）⇒ ⇒ 涉及「会不会写文件」的判据不许依赖执行器默认行为**
  - **有界读的【语义等价】合同**：`python3 -B -m unittest tests.test_bounded_read_semantics_contract` 当前 **5 项**；⚠ **补的是仓里已有那层的另一半** —— ⚠ AST 层（⚠ `test_bounded_subprocess_contract`）钉的是**形状**（⚠ 忘了杀 ⇒ 红）⇒ ⇒ **但它抓不住「两份实现的【行为】不一样」**（⚠ ⚠ 形状对了、语义分叉了 ⇒ 它照样绿）⇒ ⇒ **本层把同一组行为判据同时压在两份实现上**（⚠ 仓内共享实现 ＋ 随 release 下发的自包含副本）· ⚠ **判据按【可观察行为】写**（⚠ 两份实现回 `dict` / `(out, err)` ⇒ ⇒ **不许把「返回类型一样」当判据**）· ⚠ **hermetic**（⚠ 场景全是本地子进程 ⇒ 不碰任何真机）manifest 写失败无残留、源漂移零写入、新 release manifest 失败无 target、copy 校验失败整体回滚；`FreshReleaseContract` 合同 **12 项**，钉住 health/snapshot/gateway 必须分别使用精确 manifest、gateway fresh 与既有安装均为 `python + model_gateway_probe.py --mode offline --json`，错误组合或 argv 形状在任何安装写入前拒绝。构建器仍不部署、不切换 release、不触碰运行态。
  - **两台 studio 的【只读事实采集器】合同**：`python3 -B -m unittest tests.test_studio_facts_collect` 当前 **39 项**（⚠ 2026-11-09 28 → 31 · ⚠ **2026-11-10 31 → 39**）；⚠ 钉住五件事 —— ① **不可达 ≠ 不存在**（⚠ 一台机读不到 ⇒ ⇒ **不许把另一台也折掉**）② **读不到 ≠ 坏了**（⚠ 输出为空 ⇒ ⇒ 判 `UNREADABLE`）③ **凭据边界**（⚠ 远端脚本里**不许出现 `cat`** · ⚠ 凭据面只许 `ls -ld` ＋ `wc -c` ⇒ ⇒ **永不回显任何凭据值**）④ **远端脚本走 stdin 不进 argv**（⚠ argv 会在 `ps` 里公开）⑤ ⚠⚠⚥ **远端解释器只许 `sh`、不许 bash**（⚠⚠⚥ **A-D28**：⚠ macOS 的 `netstat` 在【父进程是 bash】时**静默返回空的 TCP 表**（⚠ 三机全中 · ⚠ 零报错）⇒ ⇒ **端口面被读成「0 个端口在听」**⇒ ⇒ **这条是【防假阴性】的，不是风格问题**）· ⚠ **hermetic**（⚠ 夹具自带假远端输出 ＋ 假 runner ⇒ ⇒ **不连任何机器**）
  - **「台账锚点 vs 实测」对账体检合同**：`python3 -B -m unittest tests.test_studio_ledger_anchor_audit` 当前 **26 项**；⚠ 钉住五件事 —— ① **不可达 ≠ 不存在**（⚠ 那一台**不许**被折成「它没有这些服务」· ⚠ 裁决不许折成「一致」）② **读不到 ≠ 不同**（⚠ 身份读不到 ⇒ ⇒ **不可判 ≠「台账指错了机器」**）③ **台账没登记 ≠ 台账腐**（⚠ 实测多出来的端口只作信息 ⇒ ⇒ **不判红**）④ **裁决优先级**（⚠ 红 > 不可判 > 一致）⑤ **只读**（⚠ 体检不许改它体检的东西）· ⚠ **hermetic**（⚠ 夹具自带假锚点表 ＋ 假端点台账 ＋ 假实测事实 ⇒ ⇒ **不读真仓、不连机器**）
- **本地镜像 CI**（⚠ **交 PR 前跑一遍可省一轮往返**）：`bash scripts/local_ci_mirror.sh`
  - ⚠ **⚠ CI 的绿 ≠ 本地 pytest 的绿**（⚠ **两个方向都会骗人**）：① **本地绿、CI 红** —— ⚠ CI 里有 **9 个脚本步骤**（⚠ 计划自审、声明漂移那类）**不在 `unittest discover` 里** ⇒ ⇒ **只跑 pytest 会漏掉它们**（⚠ **2026-11-08 实测：本地 pytest 全绿 ＋ CI 红 ⇒ 就是漏了那一面**）② **CI 绿、本地红** —— ⚠ 有些探针在 CI 上**读不到本机配置** ⇒ 报 `UNDECIDED` ⇒ 绿（⚠ **CI 那一步的绿没有信息量**）
  - ⚠ **⚠ 本机与 CI 的两处已知差异**（⚠ **本地红不一定是自己改坏的**）：① 网关探针在 **CI 上恒绿**（⚠ ubuntu 上没有本机 omlxc 配置 ⇒ 读不到 ⇒ 不判红）而在 **mini 上真跑报 3 处 `route_name_missing`**（⚠ **既有漂移**，⚠ 脚本会把它单独列成「已知差异」而不是混进失败数）② 套件分母体检的字节码行为受 `-B` 影响（⚠ 已修成两种环境一致）
- **CI 的 run 长时间不出现时不要干等**（2026-10-23 实测）：本仓的 Actions 会出现
  「`push` 事件不产生 run、PR 的 `head.sha` 不更新」的卡死状态 ——
  判据是 `gh api repos/<owner>/<repo>/actions/runs?branch=<branch>` 里**查不到该 commit 的 run**
  （不是 `queued`，是**根本没有**）。
  此时**换一个新分支名重新开 PR**（`git push origin <sha>:refs/heads/<新分支>` → `gh pr create`），
  `pull_request` 事件会正常触发并出 run；旧的 PR 直接 close。
  ⚠ 别把「PR 的 `head.sha` 还停在旧 commit」当成推送失败 —— 用 `git ls-remote` 核对远端分支真实指向。
- **解释器版本 ＋ 哪几条真的在闸上**（⚠ **§5.151 订正**）：CI 的 `Project checks` **确实有一步**跑 `tests/test_studio_native_benchmark.py`，⚠ **但那一步只跑了一半** ——
  ⚠ `PureContracts`（⚠ 只依赖 `asyncio.timeout` ⇒ ⇒ **3.11+ 即可**）在 CI 上**真跑**；
  ⚠ `NativeFixtures`（⚠ 要走 `ops/studio/benchmark-native-route.py` 的 `load_native`）在 CI 上**恒跳过** ——
  ⚠ 它要环境变量 `STUDIO_BENCH_WORKSPACE` ＋ **严格 3.13**，⚠ 而 **CI 的工作流没有设那个环境变量**
  ⇒ ⇒ **⇒⇒⇒ 那 6 项【不在 CI 闸内】⇒ ⇒⇒⇒ 「CI 全绿」是一个【分母不明】的绿**
  ⇒ ⇒ **判据**：`python3 scripts/skip_surface_audit.py`（⚠ 仓内每一个 skip 面都在它的清单里 ⇒ ⇒ **面数会变 ⇒ ⇒ 别把数抄进文档**）
  ⇒ ⇒ **要在这台机器上真跑那 6 项**（⚠ 实测 **16 项全过**）：

  `STUDIO_BENCH_WORKSPACE=~/Workspace ~/Workspace/projects/omlxc/.venv/bin/python3.13 -B -m unittest discover -s tests -p test_studio_native_benchmark.py`

  ⚠ **别用 PATH 上的 `python3.13`** —— ⚠ 它没装 `httpx`/`pydantic`/`typer`/`anyio` ⇒ ⇒ **那不是「跳过」，是 `NATIVE_IMPORT_OR_API_CONTRACT_FAILED`**（⚠ 真因被脚本里的 `except Exception: raise SafeFailure(...) from None` 吞掉 ⇒ ⇒ 看不出真因）
  ⚠ 版本要求是**严格 3.13**（⚠ `load_native` 硬要求 ⇒ ⇒ 3.11/3.12/3.15 上它**不会跳过、而是硬炸**）⇒ ⇒ 那个门槛现在**从脚本源码推导**（⚠ 唯一实现不许复制 ⇒ ⇒ 不许在测试里手写版本号）
  ⚠ 其余套件 3.9 可跑；`ops/studio/` 的脚本在 3.9 与 3.11+ 均可运行。
- ⚠⚠⚠⚠ **依赖声明只有一处：`requirements-dev.txt`**（§5.52）。
  以前依赖只写在 `.github/workflows/project-check.yml` 里 ⇒ **本机没有任何声明**
  ⇒ 「每台机器自己猜装什么」⇒ **同一次提交在两台机器上读数不同**
  （实测：MBP 上 25 条红，mini 上全绿）⇒ ⇒ **「套件全绿」这句话只对 mini 成立**。
  ⇒ **装法**：`python3 -m pip install --user -r requirements-dev.txt`（CI 装同一份）。
  ⇒ ⚠ **`tomllib` 不是依赖，是「解释器下限」**（3.11+ 标准库）⇒
  **探针自己选带 tomllib 的解释器**，不靠这台机器装了什么。
- ⚠⚠⚠⚠ **测试套件必须「换台机器也是同一个判定」**（§5.52）——
  ⚠ **断言不许依赖「这台机器恰好在跑什么」**（例：「没给对机 ⇒ 不可判」
    必须**显式注入** socket 路径，否则 mini 绿、**MBP 红**）。
  ⚠ **缺依赖 ⇒ 显式 skip 并写明理由**，不是 error、更不是静默 0 条
    （`scripts/memory_secret_scan.py` 早有先例：它自己写明了
    「换台机器（CI、/usr/bin/python3、别人的账号）import yaml 就失败」）。
  ⚠ **探针不许因「解释器版本」给出不同判定** —— 典型是
    `datetime.fromisoformat`：**3.11 前只认 3/6 位小数秒**
    ⇒ `'...T09:00:00.5Z'` 在 **3.9** 上直接 ValueError
    ⇒ **五个探针**（`goal_vision` / `compute_capability` / `model_gateway` /
    `planning` / `agent_cell`）现在**统一把小数秒补到 6 位**再解析。
  ⚠ **裸 `except Exception` 是「静默零」的制造机** ⇒ 远端脚本里宁可
    `except (ValueError, TypeError)`：让「代码坏了」**红出来**，
    而不是变成一个没人看的 0（推广规则第九十三版）。
  ⚠ 这几条由 `tests/test_portability_contract.py` 机检钉住。
- ⚠⚠⚠⚠ **机器身份必须跨解释器逐字相同**（§5.61）——
  ⚠ **为什么**：§5.57 的跨机对账**要靠稳定键配对** ⇒
    任何**随解释器版本变**的标识（`platform.platform()` / `sys.version`）
    ⇒ **同一台机器在两个解释器上被认成两台** ⇒ **配对键会漂**
    ⇒ ⇒ **实测**：3.9 给 `'macOS-27.0-arm64-arm-64bit'`、3.15 给 `'…-Mach-O'`。
  ⇒ **判据**：机器身份只许由 **`uname()` 的字段**拼成
    （`system` + `release` + `machine`）—— **3.9 与 3.15 逐字一致**。
  ⇒ ⚠ **原值可以留**（标成 `*_raw` 供审计），但**不许拿它当身份/配对键**。
  ⇒ ⚠ **「同一台机器两个解释器跑出来的读数必须逐字相同」** ——
    **这条必须真的在两台上各跑一遍才算数**（推广规则第一百一十三版）。
  ⇒ 这条由 `tests/test_portability_contract.py` 机检钉住（变异 V95–V96）。
- ⚠⚠⚠⚠ **哨兵环境变量名是跨进程契约**（§5.61）——
  `WORK_AGENT_COMPUTE_PROBE_REEXEC`（算力探针「重启一次」的防环哨兵）
  ⇒ **父进程设、子进程读** ⇒ **它是对外契约，不是实现细节**
  ⇒ ⚠ **测试里不许用符号引用去测它**（`PROBE.REEXEC_SENTINEL`）——
    **改名后测试跟着改 ⇒ 变异永远抓不住**
  ⇒ ⇒ **必须用字面量钉住**（合同测试里有）。
- ⚠⚠⚠⚠ **测试不许读机器状态**（§5.54）——
  典型：`memory_layer_probe.main()` 会读 **`~/.claude.json`** 的 MCP 声明
  （kos / cockpit 的 `KOS_HOME` / `L4_DOCUMENTS_ROOT`）⇒ **MBP 上那台机器真的有**
  （kos 索引里 **29682 篇**文档）⇒ ① 断言会随机器变 ② 那个真索引**正被系统写**
  ⇒ 并发读可能 `database is locked` ⇒ **一个偶发的 error**（不是 failure）⇒ 最难查。
  ⇒ ⇒ **模块级隔离 `HOME`**（`setUpModule` / `tearDownModule`，用完还原）
  ⇒ **一处不漏**，比逐个用例加 `patch.dict` 更难漏。
  ⇒ ⚠⚠⚠ **一次偶发只记「未复现、未查清」，不许写「已修」**（推广规则第九十五版）。
- ⚠⚠⚠⚠ **自述的字段不是证据**（§5.56）——
  `actor` / `adjudication` / `revision_diff` / `verdict` 都是**写方自己写的字段**
  ⇒ **谁写谁说了算** ⇒ 只能算**自述**。
  ⚠ 实测（MBP）：面 1 的 **115** 条 `actor='human'` 记录 **100% 是测试夹具行**
  （测试只 hermetic 了台账、没隔离 jsonl）⇒ 「闭环成立」曾**完全由测试数据撑着**。
  ⇒ **证据必须是另一个面能对上的东西** ⇒ 探针新增 `closure.self_asserted`
  （自述面）／`closure.evidence_faces`（证据面账）／`closure.established_on`（三态：
  `authoritative_face` / `self_asserted_only` / `none`）。
  ⇒ ⚠ **读不到 ≠ 成立**：判据读不到时 **fail-closed**（判「不成立」），
  不许把「不可判」当「成立」（推广规则第一百版）。
  ⇒ ⚠ **写方的测试不许往生产证据文件里写** —— 这是**另一个仓**的缺陷
  （`~/Workspace/bin/ssot/scene-outcome-recorder.py` 的 `OUTCOME_LOG` 是模块级常量，
  只认生产 `ROOT`）⇒ **治本要改那边 ⇒ 需当次批准**。
- ⚠⚠⚠⚠ **读数必须逐条标机器**（§5.55）——
  ⚠ **跨机比较读数前，先确认该字段是不是机器作用域的** ——
  不然会把「两个世界」当成「两个结论」（推广规则第九十六版）。
  实测：同一个探针在 mini 与 MBP 各跑一次，**10 个探针里 9 个有差异**；
  卡片 SSOT **2 行 vs 36 行** · agent cell **读不到 vs 359**
  `~/Documents` **两份不同的知识库** · **调度器集合都不同**
  ⇒ **同一路径在两台机器上是两个世界**。
  ⚠ **「不可比」不等于「相同」** —— MBP 上 `kems_pipeline_probe` 因
  **kems 根目录不存在**而 **exit 1 且无 JSON** ⇒ 那一格是**不可比**。
  ⚠ **下标展平会造出假差异** —— 列表必须**按稳定键配对**；
  按下标比对时 `memory_layer` 的假差异占 **113 / 338**。
  ⚠ **别急着说「被上限截断」** —— 实测 `scanned_files=10000` 看着像截断，
  独立复算却是 `8587 + 927 + 486 = 10000` ⇒ **恰好 10000**，是巧合。
  ⇒ ⚠ **跨机差异分三类**（§5.57）：**① 仓库属性**（换机还是同一判定，实测
  `plan_coverage` **1014 项零差异** ⇒ 可跨机引用）· **② 机器作用域**（必须标机器）·
  **③ 互补**（一机有一机无 ⇒ **「不可判」可能是「对面才有」**）。
  ⇒ ⚠⚠⚠ **「这个数是什么时候测的」必须写在数字旁边**（§5.58）——
  **不带测量时刻的读数 = 无法判断它是不是已经腐了**；
  而「**在哪台机器**」是同一件事的另一半 ⇒
  **测量时刻 ＋ 机器归属，两样都要**（推广规则第一百零五版）。
  ⇒ ⚠⚠⚠ **一个数字离开分母就没有意义**（§5.59）——
  实测：差点把 `day` 里的「10-22 → ok=**98**」读成「10-22 不算差」
  ⇒ **98/626 = 15.7%** ⇒ 10-22 正是断点 ⇒ **先看分母，再下结论**
  （推广规则第一百零八版）。
  ⇒ ⚠ **窗口会朝对的方向漂，漂移本身会被误读成恢复**（§5.59）——
  实测：故障自 10-22 起已连续两天，滚动窗读数 1.7% → 10.2%
  ⇒ **那是窗口在滑出故障期，不是「恢复了」** ⇒ 判「恢复了」要看**短窗**。
- ⚠⚠⚥⚠▣⚠▣ **外部读必须有界；「挂住」不许被当成「读不到」**（§5.113）——
  ⚠ **实测（2026-10-27 · MBP）**：`memory_layer_probe --mode fuel` **永不返回**
  （⚠ **两个进程 0% CPU 挂了 10+ 分钟** ⇒ ⇒ **那一轮读数全丢**）
  ⇒ ⇒ ⚠ **定位**：`stat()` **秒回**（3973 字节）· `open()` **永不返回**
  ⇒ ⇒ ⚠⚠⚥ **⇒ 而两个索引库本身都读得飞快**（⚠ **29,682 ＋ 13,588 篇**）
  ⇒ ⇒ ⚠ **⇒ 挂住的是「声明文件」，不是「索引」** ⇒ ⇒ **⇒ 每次外部读都得有界**
  ⇒ ⇒ ✅ **共享实现：`scripts/_bounded_read.py`**（⚠ **一份字节**）——
  **子进程 ＋ 超时 ＋ 杀** ⇒ ⇒ ⚠ **超时不回收**（⚠ **子进程可能卡在不可中断的 I/O 里
  ⇒ ⇒ 再 `wait()` 就是再挂一次**）⇒ ⇒ ⚠ **信号闹钟打不断它**
  （推广规则第二百八十七版：⚠ **信号处理器只在解释器拿回控制权时才跑**
  ⇒ ⇒ **卡在 C 调用里就永远跑不到**）
  ⇒ ⇒ ⚠ **CI 上能复现**：⚠ **命名管道的 `open()` 永不返回** ⇒ ⇒ **合同测试自带那个夹具**
  ⇒ ⇒ ⚠ **三态不许混**：「读不到」≠「挂住」≠「没有内容」⇒ ⇒ **超时单报 `TIMEOUT`**
  ⇒ ⇒ ⚠⚠⚥ **「不可判」不许被折成 0**（推广规则第二百八十六版）——
  ⚠ **实测本波治掉三处**：⚠ `unit_restricted_files`（⚠ **注册表读不到 ⇒ 域一个都没列出来**
  ⇒ ⇒ **朴素算法算出 0** ⇒ ⇒ **「0 个单位域文件进了个人索引」是一句【假话】**）
  · ⚠ `inventory.summary.present` · ⚠ `unit_exposed`
  ⇒ ⇒ ⚠ **读不到 ⇒ `None`**（⚠ **0 会被读成「一个都没有」** ⇒ ⇒ **那是最贵的一种假绿**）
  ⇒ ⇒ ⚠⚠⚥ **报一个【部分覆盖】的数，必须同时报覆盖了多少**（推广规则第二百八十八版）——
  ⚠ **实测**：mini 声明 **3** 处索引 · 存在 **1** · 读得到 **1** · 不可判 **0**；
  ⚠ **MBP 3/2/2/1** ⇒ ⇒ ⚠ **「已索引 43,270 篇」离开「覆盖了 2/3 处」
  就只是一句【上限未知的话】** ⇒ ⇒ ✅ **⇒ 报数必须带覆盖率；
  覆盖不全的那个数必须自称【下限】**
- ⚠⚠⚠ **每份测试文件都必须接进 CI**（§5.52）——
  实测曾有 **6 份**（`test_channel_probe` / `test_home_domain_probe` /
  `test_infra_node_type` / `test_node_alerts` / `test_planning_probe` /
  `test_thermal_guard`）**从来没出现在 CI 里** ⇒ 「有合同测试」但**从不起作用**。
  ⇒ 由 `tests/test_ci_contract.py` 机检钉住（含「不许在 workflow 里内联钉版本」）。

- 改 shell 脚本先过语法检查：`bash -n scripts/<name>.sh`（本机未装 shellcheck，装了可加 `shellcheck scripts/*.sh`）
- 端到端闭环看 `scripts/daily_jobs.sh` 末行 `DONE`，逐任务结果在 `~/Results/localbrain/<date>/*.json`（**MBP 原址**，mini 无此目录）
- 运维实施改动把**实际命令输出**登记进 `tasks/PROGRESS.md`（每行带证据）；涉及冻结交接包的变更再同步其 `docs/07-CHANGE-LOG.md`。仅筹备与合流检查记录范围、时间与未跑项，不改写历史现场回执。
- **改了交接包内任何文件后必须重生成 `local-brain-agent-handoff-v4/SHA256SUMS.txt`**，否则完整性校验必然漂移（重生成命令见 `docs/DOC-LAYERS.md` §3）
- 报告事实须标注来源：`[已验证]`（真实读数）/ `[用户陈述]` / `[设计]` / `[待核实]`

## PR & commit conventions

- 提交信息用 conventional commits（仓库实际前缀：`feat:` `fix:` `docs:` `ops:` `chore:`）
- 使用隔离分支与 PR，按 `docs/GITHUB_MAINTENANCE.md` 审查并通过当前 CI 后再合并；commit、push 与合并以用户当次明确授权为准。主线旧的直接推送方式不作为本批执行路径。
- 提交前确认 `git status` 无意外文件：`.secrets/`、`preseed/*.seed`、`*.iso` 不得入库
- **多会话并发提交纪律**（2026-12-08 实测踩坑）：
  - 共享索引不是你的：提交前先 `git status --short` 看清已暂存项；别的会话可能已经 `git add` 了无关文件。**禁用 `git add -A` / `git add .`**，一律显式 pathspec。
  - 提交前确认 `git branch --show-current` 与 `git log -1 origin/main..HEAD` —— 若 HEAD 停在别人的分支上，直接提交会把你的改动叠进对方的 PR。
  - 索引可能在你两条命令之间被别的会话重置（`git add` 后文件仍显示 `??`）。此时**不要**反复重试；改用临时索引：`GIT_INDEX_FILE=/tmp/x git read-tree origin/main && GIT_INDEX_FILE=/tmp/x git add -- <paths> && git commit-tree <tree> -p origin/main -m "<msg>"`，再把该 SHA 推到新分支。
  - ⚠ **临时索引的副作用**：提交后工作区文件仍是 `untracked`，而远端同路径已存在 ⇒ 下一次 `git merge --ff-only` 会被拒（`untracked working tree files would be overwritten`）。**收尾必须二选一**：`git read-tree HEAD` 让索引跟上，或 `git checkout -- <path>` 覆盖工作区文件；若两边内容不同，先 `diff` 再决定保留哪个，不要直接删。

## Security

- `.secrets/`、`preseed/*.seed`、`*.iso` 已 gitignore；私钥只留 MBP，`.secrets` 权限 600
- 单位业务数据不进本体系任何节点；worker 协议层拒收 `unit-restricted` / `home-private`
- 改 PVE 防火墙文件（`/etc/pve/firewall/*.fw`）**必须先跑 `scripts/security/pve-fw-backup.sh`** 留副本，并在 `tasks/PROGRESS.md` 登记改动原因；**agent 不得在没有备份和登记的情况下直接写这些文件**（2026-10-21 00:20 一次无备份的直写导致 `101.fw` 出向被全封，至今无法判定是有意加固还是误配）
- 跨域通道（家庭↔单位↔云）未经明确批准不建立；未获许可不跨网路由/桥接/代理/转发
- vmbr1 迁移并验收隔离前，worker 不暴露到管理网之外
- 危险动作先获批再执行：`wipefs` `mkfs` `lvremove` `vgremove` `pvcreate`、分区清除、磁盘初始化、PVE 重装、VM 删除、`rm -rf`、改 `/etc/network/interfaces`、防火墙批量清空、关系统审计、SSH root 公网访问、刷固件/内核、一键脚本、全局 Codex 配置覆盖
- 默认只读：动硬件/网络/访问控制/软件/外部系统前，先给出「目标 + 执行路径 + 影响 + 命令 + 备份条件 + 回滚 + 验证」，等用户对**具体动作**批准
- 不把「建议」升级为「已完成」；不报告未实际执行的成功
