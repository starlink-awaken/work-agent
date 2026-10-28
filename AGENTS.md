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
> | 已安装 LaunchAgent 总数 | **41**（9 个 `com.local.*`；另有 `com.fleetops.*` 2 个属 fleet-ops 仓，见「常用命令」） | 87 |
> | crontab 条目 | **35**（25 条指向 omostation Workspace，5 条指向 local-ops） | — |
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

## 工程边界

- `.omo/task-pool.json` 是离线候选计划。其状态不能写回正式 OMO Ledger，不导入包内演示收据。
- 跨仓实现先进入目标仓，遵守其 AGENTS 和 worktree/claim 流程；本仓不另建 dispatcher、生产任务库或模型网关。
- 原始资料、密钥、模型、ISO、现场日志、运行数据库仅本地存储。提交前检查暂存文件名与敏感信息。
- `materials/extracted/**/go-omo.sh dispatch` 仅供历史审计；正式执行使用经修复并验收的原生入口。
- 部署与配置以源代码 SHA、配置摘要、服务启动路径及健康/功能回执共同验收；HTTP 200 或静态 PASS 不代表任务完成。
- 单位实验网的既有授权不自动扩展到家庭网络；复制目录不启用原 MBP 的定时任务或同步运行态。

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

> **权威清单在 `scripts/ops_engine/config/ops_config.json`**（`nodes` **4** 项 ＋ `bots_fleet` **4** 项，单位域只读采集清单，已获单位域授权）。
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
- 已安装的 9 个 `com.local.*` LaunchAgent：`decision-svc` / `disk-keepalive` / `dotfiles-drift` / `hot-tier-resilience` / `hot-tier-resilience-daily` / `magpie-backup-prune` / `magpie-webdav` / `tc-doctor` / `work-agent.studio-pull-backup`
- 本机调度是 **crontab 5 条 local-ops 任务**（`observer-daily` / `todo-sync` / `magpie-key-watch` / `test-all` / `magpie-quota-patrol`），**由 omostation `scheduler-compile.py` 生成**；另有 25 条指向 `~/Workspace`
- 可连 SSH 别名：`mbp` / `studio` / `y7000p`；`embp2014` 当前不可达
- **fleet-ops 仓**（`~/Project/fleet-ops`，2026-10-23 装）：多机运维单一事实源（`inventory/hosts.toml` ＋ 生成物），**跨 mini/MBP/单位网/云 VPS 共 22 台主机**；本机装 2 个 LaunchAgent（`com.fleetops.cycle` 每 5 分钟采集 → `~/.local/state/fleet-ops/state.json` · `com.fleetops.logrotate`）—— 2026-10-25 实测 11 up / 1 down（`embp2014`，fails 137）/ 10 skipped；**mini `control-01` 与 MBP `infer-01` 磁盘 82–83% 已到 warn**。监控细节以该仓 README 为准，本仓不重复建
- **查实时状态用 `bash scripts/mini_inventory.sh`**，别用本文的快照

## 运行契约登记（本文提到的每个路径都有主机归属）

> **本文不再散落「路径即契约」的写法**：凡是路径型 token，必须在下表登记**主机归属**与**本机是否存在**。
> `tests/test_agents_md_contracts.py` 会校验：① 本文里出现的每个路径型 token 都在表内；② 标「本机存在＝是」的行在本机确实存在。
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
| `~/Results/localbrain/` | MBP | 否 | 逐任务 JSON 回执落盘位置 |
| `/tmp/localbrain-*.log` | MBP | 否 | MBP 上 LaunchAgent 的日志 |
| `/etc/pve/firewall/*.fw` | UM870 | 否 | PVE 防火墙；改前必须先 `scripts/security/pve-fw-backup.sh` |
| `/etc/network/interfaces` | 目标机 | 否 | 危险动作清单里的示例路径，改它需单独批准 |
| `$HOME/Project/work-agent` | 双机 | 是 | 脚本路径基准 |
| `~/Workspace` | 双机 | 是 | omostation 大脑仓；crontab 25 条指向它 |
| `scripts/rehearse_card_migration.py` | 双机 | 是 | **回灌预演**（§5.37）：在 **SSOT 副本**上真跑一遍 `cmd_migrate`；⚠ **会执行**被检查的代码 ⇒ 只在沙箱副本上跑、**不接 CI** |
| `~/.local/log/` | 双机 | 是 | local-ops cron 日志目录 |
| `~/.local/bin/` | 双机 | 是 | 本机可执行入口（`clash-*.sh` 等） |
| `~/.config/l4-kernel/` | MBP | 否 | Documents 域清单的投影之一（真源在 `@公共/_control/`）；**只在 MBP 上**，mini 没有 |
| `~/Documents` | 双机 | 是 | 知识库根；`KOS_L4_ROOT` 与 cockpit `L4_DOCUMENTS_ROOT` 默认都指向它 |
| `/usr/bin/python3` | 双机 | 是 | macOS 系统解释器（3.9.6）；脚本用系统 Python 是为绕开本地网络隐私的代码签名归属 |
| `/Volumes/Model` | 双机 | 是 | ⚠⚠⚠ **oMLX App 的权重外置卷**（§5.78）—— APFS `Model` 1.7 TB（容器 `disk7`）⇒ 整盘 = **Lexar NM1090 PRO 2TB · External · PCIe**；⚠ **10/11 个模型的权重在上面** ⇒ ⇒ **那盘一挂 ⇒ 4 个单点模型 100% 不可用** |
| `/Volumes/Lex` | mini | 是 | ⚠⚠⚠ **mini 的另一个外置卷**（§5.78/§5.79）—— 物理盘 `AppleAPFSMedia` · **USB** · ⚠ **`SMART Status: Not Supported`**（⇒ **「读不到」≠「坏了」**）|
| `/Volumes/Model/LMStudio/**` | 双机 | 是 | ⚠ **App 软链指向的权重根**（§5.78）—— 断链的父目录多在**作者目录不存在**处（`FileNotFoundError` ⇒ **可判定为断链**，不是「不可判」） |
| `~/.local/share/omlxc/releases/v3.0.14/app-models` | MBP | 否 | ⚠ **oMLX App 的模型根**（§5.78）—— **机器本地投影**（故意 `.gitignore`）⇒ ⇒ **只报告它的状态，不许当权威**（权威是仓库那份 `models-active/`） |
| `~/.lmstudio/models` | 双机 | 是 | LM Studio 的模型目录（**内部盘**）⇒ ⇒ **LM Studio 那条路不依赖外置卷**（§5.78） |
| `~/omlx/app-models` | mini | 是 | ⚠ **mini 的 oMLX App 模型根**（§5.78）—— ⚠ **与 MBP 的 `~/.local/share/omlxc/releases/*/app-models` 形态不同** ⇒ ⇒ **探针必须读 `settings.json` 的字段、不许硬编码路径** |
| `/var/log/fsck_apfs_error.log` | 双机 | 是 | ⚠⚠⚠ **APFS 取证日志**（§5.79）—— ⚠ **名字骗人：里面全是 `result=0` 的行** ⇒ ⇒ **判据只能看内容**；⚠ **判据必须按卷 UUID**（⚠ **`/dev/rdiskN` 会漂**） |
| `/Volumes/Macintosh HD` | 双机 | 是 | ⚠ **启动卷的软链别名**（指向 `/`，§5.79）⇒ ⇒ **它不是「另一个卷」** ⇒ ⇒ **软链一律跳过**（否则同一块盘被数成两个） |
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
| `config/machine-anchors.json` | 双机 | 是 | **机器锚点表**（§5.40）：跨线的「同一台机器」判定基准 —— `asset_id` ⇄ `fleet_name` ⇄ `hostname` ⇄ **物理身份**（machine-id / IOPlatformUUID）⇄ 端点；**只读、不授予任何动作** |
| `~/.config/omlxc/omlxcd.sock` | MBP | 否 | omlxcd 的 **Unix socket API**（§5.43 第 6 层读数源：只 `GET` `/api/v1/models`）—— ⚠ **绝不调** `/models/{id}/load`、**绝不调** `routes/plan`（后者可能触发按需加载 ⇒ **有副作用**）⇒ 有合同测试钉住；**只在 MBP 上** |
| `~/.local/share/uv/tools/omlxc/lib/python3.13/site-packages/omlxc/adapters/omlx_app.py` | 双机 | 是 | **版本兼容上界就在这个文件里**（§5.44）：`DEFAULT_MINIMUM_VERSION` / `DEFAULT_MAXIMUM_VERSION` —— ⚠ **改了必须重启 `com.omlxc.daemon` 才生效**；⚠⚠⚠ **2026-10-24 07:22 起 mini 上也有了**（另一条并发会话在 mini 上重装了 uv 工具）⇒ **原「只在 MBP 上」的声明已过期**；⚠ **实测两台上界都已是 `(0, 8, 0)`**（MBP 是手改的，mini 是重装带来的）⇒ **「手改已装包」的补丁不再只在一台** |
| `~/Workspace/projects/omlxc/src/omlxc/adapters/omlx_app.py` | 双机 | 是 | **同一个文件的源码仓副本**（两台各一份）—— ⚠⚠⚠ **2026-10-24 实测：两台上界都已是 `(0, 8, 0)`** ⇒ **「§5.44 只改了 MBP 那份、mini 那份仍是 `(0, 7, 0)`」这句话已过期**（mini 那份随那次第重装一并更新） |
| `scripts/mutation_harness.py` | 双机 | 是 | **四十五层变异验证 harness**（§5.96，收编自 `/tmp/mut_wave2.py`；⚠ **§5.101 新增 `s5101` 层**；⚠ **§5.103 新增 `s5103` 层**；⚠ **§5.104 新增 `s5104` 层**；⚠ **§5.108 新增 `s5108` 层**：⚠ **巡检器 ＋ 两处假红修复 · 16 点**；⚠ **§5.109 新增 `s5109` 层**：⚠ **「不可判」进声明层 ＋ 跨探针判据 · 8 点**；⚠ **§5.111 新增 `s5110` 层**：⚠ **「生产侧还活着吗」判据 · 7 点**；⚠ **§5.112 新增 `s5111` 层**：⚠ **「规则号的两副面孔」· 6 点**；⚠ **§5.113 新增 `s5112` 层**：⚠ **「外部读必须有界」＋「索引覆盖率」· 11 点**；⚠ **§5.114 新增 `s5113` 层**：⚠ **「不可判不许折成 0」· 10 点**；⚠ **§5.114 新增 `s5114` 层**：⚠ **「读不动 ≠ 一个都没有」· 7 点**；⚠ **§5.115 新增 `s5115` 层**：⚠ **「探针跑过了 ⇒ 报告算数」＋「POSIX 陷阱形状归零」· 8 点**；⚠ **§5.116 新增 `s5116` 层**：⚠ **「同名」不等于「同一个东西」· 9 点**；⚠ **§5.122 新增 `s5122` 层**：⚠ **「实际在跑的那棵树」在仓外 · 12 点**；⚠ **§5.123 新增 `s5123` 层**：⚠ **「被判过的那份发布」与「实际发布出去的那棵」之间没有接缝 · 12 点**；⚠ **§5.124 新增 `s5124` 层**：⚠ **「仓里修好的那份」没到节点上 · 13 点**；⚠ **§5.125 新增 `s5125` 层**：⚠ **「照这份清单发布」出来的那份能不能被加载 · 14 点**；⚠ **§5.126 新增 `s5126` 层**：⚠ **「清单对得上」不等于「清单够」· 15 点**；⚠ **§5.127 新增 `s5127` 层**：⚠ **「备份」存的是【哪棵树】· 13 点**；⚠ **§5.128 新增 `s5128` 层**：⚠ **「备份覆盖了什么」· 16 点**；⚠ **§5.129 新增 `s5129` 层**：⚠ **「恢复演练」的记账方说的是不是真相 · 15 点**；⚠ **§5.130 新增 `s5130` 层**：⚠ **「模型常驻」的记账方说的是不是真相 · 21 点**；⚠ **§5.131 新增 `s5131` 层**：⚠ **「常驻族」的四面对账 · 24 点**；⚠ **§5.132 新增 `s5132` 层**：⚠ **「行动页」的覆盖面 · 25 点**；⚠ **§5.133 新增 `s5133` 层**：⚠ **「章节锚点」的外部入口 · 30 点**；⚠ **§5.134 新增 `s5134` 层**：⚠ **「号归属台账」· 28 点**；⚠ **§5.135 新增 `s5135` 层**：⚠ **「CI 作用域」· 27 点**；⚠ **§5.136 新增 `s5136` 层**：⚠ **「CI 闸可达性」· 27 点**）⇒ ⇒ ⚠ **§5.115：判定分【五类】**（⚠ `CAUGHT` / ⚠ **`CRASH`（只有崩溃 ⇒ 假抓住）** / ⚠ `INVALID` / ⚠ `POINT_COUNT` / ⚠ `MISSED`）：手动运行，**不接 CI**（部署层会做活体 SSH 读数）；用法 `python3 scripts/mutation_harness.py <repo> <target> [base_sha]`，支持 `--only` / `--guards` / `MUT_WORKERS` |
| `tests/test_mutation_harness.py` | 双机 | 是 | **变异 harness 自身的合同测试**（§5.99）：⚠ **尺子必须有尺子量** ⇒ ① **作用域静态体检**（⚠ **模块级函数不许引用未在模块级定义的名字**）② **尺子能跑**（⚠ **最小夹具真跑 `one_mutation()`**）③ **锚点体检**（41 层 × 每个点）④ **登记自洽** ⇒ ⚠ **它进 CI**（⚠ **harness 本体仍不接 CI** —— ⚠ **部署层含活体 SSH**） |
| `scripts/_bounded_read.py` | 双机 | 是 | **有界外部读的唯一真源**（§5.113）：⚠ **所有可能挂住的读都关进【子进程】＋【超时】＋【杀】** —— ⚠ **信号闹钟打不断它**（⚠ **信号处理器只在解释器拿回控制权时才跑** ⇒ ⇒ **卡在 C 调用里就永远跑不到** ⇒ ⇒ **那是假的安全感**）⇒ ⇒ ⚠ **唯一的硬边界是【进程边界】**⇒ ⇒ ⚠ **超时不回收子进程**（⚠ **它可能卡在【不可中断】的 I/O 里 ⇒ ⇒ 再 `wait()` 就是再挂一次**）⇒ ⇒ ⚠ **三态不许混**：「读不到」≠「挂住」≠「没有内容」⇒ ⇒ ⚠ **⚠ 秘密不许走 argv**（⚠ **argv 在 `ps` 里是公开的**）⇒ ⇒ ⚠ **§5.114：它支持 `input=`（⚠ 远端脚本走 stdin ⇒ ⚠ **比 argv 安全**）**⇒ ⇒ ⚠⚠⚥ **⚠ 「量东西的尺子自己也得有界」**（§5.114）⇒ ⇒ ⚠⚠⚥ **⚠ 「谁会挂」必须【串行】复测**（⚠ 并发扫描会造出假阳性 HANG）⇒ ⇒ ⚠ **远端脚本必须【自包含】⇒ ⇒ 那是一份【第二实现】**（⚠ 判据必须两个都钉住）⇒ ⇒ ⚠⚠⚥ **§5.115：加 `ran`**（⚠ **「子进程真的执行了、并把输出交回来了」** ⇒ ⇒ ⚠ **`status` 分不清「跑完了但退出码非 0」与「压根没跑起来」** ⇒ ⇒ ⚠ **要判「它跑过了吗」看 `ran`**）⇒ ⇒ ⚠⚠⚥ **§5.115：加 `run_compat`**（⚠ **`subprocess.run(timeout=)` 的等价替代品** ⇒ ⇒ ⚠ **超时照抛 `TimeoutExpired` · 起不来照抛 `OSError` · `check=True` 照抛 `CalledProcessError` · 不给 `text` 给 `bytes`** ⇒ ⇒ ⚠ **换形状不许换语义**）|
| `scripts/_provenance.py` | 双机 | 是 | **读数出处的唯一真源**（§5.62）：`measured_from`（**只许是时间戳**）＋ `machine_id`（**必须含机器区分位 `uname().node`**）＋ `machine_node` ＋ OS 三字段；**13 个探针的 JSON 顶层都带这一块**（`_provenance` 的 import 必须是**真模块级 import** —— 探针内嵌着发到远端执行的采集脚本，注进字符串会让远端 `ImportError`） |
| `scripts/declaration_drift_sweep.py` | 双机 | 是 | **本机声明巡检器**（§5.108）：⚠ **它不是探针**（⚠ **不产读数、不接门禁**）⇒ ⇒ ⚠ **探针数仍是 13**；⚠⚠⚥ **它把各探针**自己算出来的**结论按**路径粒度**收上来（⚠ **只在下游收，不回喂任何探针 ⇒ ⇒ 不是「读数总线」**）⇒ ⇒ ⚠⚠⚥⚠⚣ **§5.109：它承载一条【只有跨探针才承载得了】的判据 ——「本机此刻核不了的声明，文档必须承认它」**（⚠ **逐路径、逐机器** · ⚠ **文档没承认 ⇒ 判红 exit 3（文档的错）** · ⚠ **文档承认了 ⇒ 洞 exit 4（机器的错）**）⇒ ⇒ ⚠ **它的机器级调度仍要你点头**（USER-ACTIONS **#58**）⇒ ⇒ ⚠ **它不重算任何判定**（只搬运探针自己的状态 ＋ 归属）⇒ ⇒ ⚠⚠⚥ **⚠ §5.113：它跑探针这一层也【必须有界】** —— ⚠ **实测（2026-10-27 · MBP）：`subprocess.run(timeout=)` 杀不掉卡在不可中断 I/O 里的探针**（⚠ **POSIX 上它超时后 `process.wait()` 无限等**）⇒ ⇒ ⚠ **巡检器自己挂了 17 分钟**⇒ ⇒ ✅ **⇒ 改用 `scripts/_bounded_read.py`**⇒ ⇒ · ⚠ **六个状态不许混**（MATCH / MISMATCH / UNREADABLE / UNCLAIMED / PROBE_UNRUN / NOT_REPORTED）⇒ ⇒ ⚠⚠⚥ **§5.115：探针跑过了 ⇒ 它的报告就是真相**（⚠ **退出码只是门禁标志 ⇒ 不许当丢弃报告的借口**⇒ ⇒ ⚠ **先解析 JSON、再看退出码** ⇒ ⇒ ⚠ **「没跑起来」与「跑了但说不可判」分开数、分开点名**（⚠ **责任方不一样**）） **0 / 3 / 4**（⚠ **CI 上本机没有声明 ⇒ 恒 0 ⇒ 它的价值在真机上**） |
| `tests/test_declaration_drift_sweep.py` | 双机 | 是 | **巡检器的合同测试**（§5.108 · **§5.109 ＋7 项**）**40 项**（⚠ **§5.113：38 → 40**，新增「**读探针的那一层也得有界**」**2 项**）—— ⚠ **hermetic**（⚠ **不跑真探针**（runner 可注入）· ⚠ **不读真方案文档**（plan_path 可注入）· ⚠ **不扫真仓**（claim_map 可注入））⇒ ⇒ ⚠ **洞不许算成「一致」**（§5.60）· ⚠ **别台的声明不许在这里判红**（§5.80 ③-2）· ⚠ **巡检器不许自己重算判定**⇒ ⇒ ⚠ **变异层 `s5108`：16/16 全被抓住** |
| `tests/test_bounded_subprocess_contract.py` | 双机 | 是 | **「子进程不许用 POSIX 陷阱形状」的合同测试**（§5.115 · **19 项**（⚠ **§5.119：13 → 19**））：⚠ **`scripts/` ＋ `tests/` 里不许再出现 `subprocess.run` / `check_output` / `check_call`**（⚠ **带 `timeout=` 是 POSIX 陷阱**：⚠ 超时后调 `process.wait()`（无限等）⇒ 父进程跟着一起挂死⇒ ⇒ ⚠ **实测（2026-10-27 · MBP）：巡检器挂了 17 分钟没返回**；⚠ **不带 `timeout=` 是无界等待**）⇒ ⇒ ⚠ **同一个坑的第二种写法 `Popen().communicate(timeout=)` 只许出现在 `*_bounded` 的函数里**（⚠ **两份实现：`run_bounded` ＋ `_run_bounded`**）⇒ ⇒ ⚠ **形状判据一律用 AST**（⚠ **按文本判会假红**：⚠ 注释里解释「为什么不用它」就把自己弄红）⇒ ⇒ ⚠ **范围外的债逐个文件点名**（⚠ `ops/` 5 处 ＋ `services/` 1 处 ⇒ 登记在 `tasks/USER-ACTIONS.md`；⚠ **新增一个就炸 · 修掉一个也要改登记**）⇒ ⇒ ⚠ **变异层 `s5115`：8/8 全被抓住** |
| `tests/test_module_hygiene_contract.py` | 双机 | 是 | **「模块卫生」合同测试**（§5.115 · **3 项**）：⚠ **当属性根用的标准库名（`X.y` 里的 X）必须 import 过或在模块里绑定过**⇒ ⇒ ⚠ **没绑定 ⇒ 运行时 `NameError`**⇒ ⇒ ⚠⚠ **本波被 CI 抓到一次**（⚠ `scripts/project_check.py` 缺 `import sys`/`import os` ⇒ ⚠ **CI 8 秒就红**）⇒ ⇒ ⚠ ⚠ **而本地 2159 项合同测试全绿也没抓到**⇒ ⇒ ✅ **⇒ 这条把它变成【本地也看得见】**⇒ ⇒ ⚠ **判据不许只看「用了却没 import」**（⚠ **局部变量会遮蔽模块名**：⚠ `stat = (...)`）⇒ ⇒ ⚠ **⇒ 判据必须问「这个名字【有没有被绑定】」**⇒ ⇒ ⚠ **并且判据自己必须有效**（⚠ **喂一个故意缺 import 的片段 ⇒ 必须报出来**） |
| `scripts/thermal_threshold_audit.py` | 双机 | 是 | **「过热线」的口径审计**（§5.120）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读源码文本（**不执行**被扫的脚本）＋ JSON 配置 ＋ **WAL 感知**只读 SQLite ＋ 两份文档文本 ⇒ ⇒ **不写任何文件、不建表、不触发任何动作**；⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ ⚠ **口径的活/死由 AST 推导**（⚠ 不许写死）⇒ ⇒ ⚠ **分歧带可机检**（⚠ bot/infra **[76,80] ＋ [86,90]**）⇒ ⇒ ⚠ **实测（2026-10-27 · MBP）：「过热线」有 4 个口径，只有 1 个活着** |
| `scripts/_ro_sqlite.py` | 双机 | 是 | **WAL 感知只读连接的唯一真源**（§5.120）：⚠ **`immutable=1` 看不见 `-wal` 里未 checkpoint 的行** ⇒ ⇒ **宁可报错也不给过期镜像**（§5.46 的规矩）⇒ ⇒ ⚠ **`card_records_probe` 那份已搬过来** ⇒ ⇒ **「唯一实现不许复制」** |
| `tests/test_thermal_threshold_audit.py` | 双机 | 是 | **「过热线」口径审计的合同测试**（§5.120 · **58 项**）：⚠ **hermetic**（⚠ 夹具仓 ＋ 夹具 SQLite ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 11 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5120`：9 点** |
| `~/.localbrain/ops/ops.db` | MBP | 否 | ⚠ **ops engine 的运行库**（§5.120）—— ⚠ **温度读数的唯一来源**（⚠ `thermal_history` **29,265** 行）＋ ⚠ **两张死表**（⚠ `thermal_alert_log` **零写方** · ⚠ `cooling_config` **只有 schema 的一次性种子**）；⚠ **只在 MBP 上**（⚠ mini 无 `com.localbrain.*` ⇒ ⇒ **读数是机器相对的**）⇒ ⇒ ⚠ **只读**（⚠ **WAL 感知**） |
| `scripts/candidate_source_audit.py` | 双机 | 是 | **候选链基线归属审计**（§5.121）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ ⚠ **问的是「候选」这两个字到底保证了什么**（⚠ `project_check` 验的是【包的自洽】⇒ ⇒ **包里没被偷换是真的**；⚠ **而它【改的是哪一份活文件】没人答**）⇒ ⇒ ⚠ **基线归属分四类**：⚠ 活文件 · 别的阶段的候选 · 失联 · **查不了**（⚠ 「失联」≠「查不了」）⇒ ⇒ ⚠ **「纯新增」的声明可以被现实推翻** ⇒ ⇒ ⚠ **`source_base_sha` 是【字段名】⇒ 同名不同义要【跨阶段】判** |
| `scripts/deploy_tree_audit.py` | 双机 | 是 | **部署态快照审计**（§5.122）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读本仓 git 历史 ＋ **仓外**的快照目录 ＋ 可注入的 launchd 注册 ⇒ ⇒ **不写任何文件、不重建快照、不改注册、不执行快照里的任何脚本**；⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ ⚠ **形状判定【复用】仓内契约测试那一份**（⚠ `唯一实现不许复制`）⇒ ⇒ ⚠ **入口从 launchd 注册【解析】**（⚠ 不许写死文件名）⇒ ⇒ ⚠ **实测（2026-10-27 · mini）：仓外快照 `be0d7cac5278` 落后 HEAD 268 个提交、16 个文件里 10 个已不同、它正被 launchd 定期执行、里面还有 1 处仓内已禁的 POSIX 陷阱** |
| `scripts/release_manifest_audit.py` | 双机 | 是 | **发布清单 ⇄ 部署态快照 接缝审计**（§5.123）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读本仓 git 历史 ＋ **仓外**的快照目录 ＋ 可注入的 launchd 注册 ⇒ ⇒ **不写任何文件、不发布、不改清单、不改注册、不执行快照里的任何脚本**；⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ ⚠ **清单【复用】仓内那份唯一真源读法**（⚠ `RELEASE_FILES` 不许复制）⇒ ⇒ ⚠ **快照发现与 launchd 解析【复用】§5.122 那一份** ⇒ ⇒ ⚠ **实测（2026-10-27 · mini）：正在被 launchd 执行的入口 `ops/studio/pull-backups.sh` 不在发布清单里 ⇒ ⇒ 「被判过的那份发布」不覆盖实际在跑的东西** |
| `scripts/fleet_worker_drift_audit.py` | 双机 | 是 | **节点上那份 worker ⇄ 仓里修好的那份 对账**（§5.124）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读锚点表 ＋ **可注入的**下发脚本 ＋ **可注入的**远端通道 ⇒ ⇒ **不写任何文件、不下发、不重启服务、不改单元**；⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ ⚠ **节点清单【自动发现】**（⚠ 从锚点表按域取 ⇒ ⚠ 不许写死 IP）⇒ ⇒ ⚠ **部署映射【从下发脚本读】**（⚠ 不许复制一份）⇒ ⇒ ⚠ **按【单元文件内容】认机器**（⚠ 单元名在舰队里撞形 ⇒ ⚠ 不许按名字认）⇒ ⇒ ⚠ **形状判定【复用】仓内契约测试那一份**（⚠ `唯一实现不许复制`）⇒ ⇒ ⚠ **实测（2026-10-27 · mini · 经 MBP 中转）：bot-01…04 上跑的那份还是修好之前的副本 （sha256 与仓里那份不同 · 含 1 处活的 POSIX 陷阱），⚠ 而单元文件是同步的** |
| `tests/test_fleet_worker_drift_audit.py` | 双机 | 是 | **节点 worker 副本漂移审计的合同测试**（§5.124 · **51 项**）：⚠ **hermetic**（⚠ 夹具自带锚点表 ＋ 夹具下发脚本 ＋ 夹具仓内副本 ＋ **注入的 runner** ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 5 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5124`：13 点** |
| `scripts/release_closure_audit.py` | 双机 | 是 | **发布清单依赖闭包 ⇄ 发布物可加载性 审计**（§5.125）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读仓内源码 ＋ **复制的副本**（⚠ 副本落 `/tmp` · ⚠ 用完即删）⇒ ⇒ **不写仓内任何文件、不发布、不改清单、不执行【部署态快照】里的任何脚本**（§5.122 纪律）；⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ ⚠ **清单【复用】发布器那一份**（⚠ `RELEASE_FILES` 不许复制）⇒ ⇒ ⚠ **债台账【复用】§5.119 的逐处登记**（⚠ 不许复制）⇒ ⇒ ⚠ **依赖闭包用 AST 扫**（⚠ 兄弟 import 不算缺口）⇒ ⇒ ⚠ **隔离加载必须像真跑一样**（⚠ 兄弟目录进 `sys.path` ＋ `run_name=__not_main__`）⇒ ⇒ ⚠ **实测（2026-10-27 · mini）：照现在这份清单发布 ⇒ `ModuleNotFoundError: No module named _bounded_read`（⚠ `_bounded_read.py` 不在清单里）；⚠ 而清单 ∩ 债台账 ＝ `ops/studio/agent_support.py` 的 4 处登记在案的债** |
| `tests/test_release_closure_audit.py` | 双机 | 是 | **发布清单闭包审计的合同测试**（§5.125 · **37 项**）：⚠ **hermetic**（⚠ 夹具自带清单 ＋ 夹具模块 ＋ 夹具债台账 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 7 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5125`：14 点** |
| `scripts/release_unit_audit.py` | 双机 | 是 | **发布单元 ⇄ 依赖闭包 审计**（§5.126）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读仓内源码（⚠ AST）＋ **可注入的**仓外目录 ⇒ ⇒ **不写任何文件、不发布、不改任何清单、不执行任何脚本**（§5.122 纪律）；⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ ⚠ **两份清单都【读】出来，不许复制**（⚠ 发布器那份 ＋ 安装器那份）⇒ ⇒ ⚠ **按【安装单元】算闭包**（⚠ 不许拿发布器那份当所有单元的清单）⇒ ⇒ ⚠ **闭包口径【复用】§5.125 那把尺子**（⚠ 唯一实现不许复制 ⇒ ⇒ **引它**）⇒ ⇒ ⚠ **认不出来的形态 ⇒ 不可判**（⚠ 不是猜，⚠ 不是空）⇒ ⇒ ⚠ **实测（2026-10-27 · mini）：两份清单是【包含关系】⇒ ⇒ 差集【永远抓不到】那个洞；⚠ 而按单元算闭包：health 完整 · snapshot 完整 · ⚠ gateway 缺 `_bounded_read`（⚠ 两份都缺）** |
| `tests/test_release_unit_audit.py` | 双机 | 是 | **发布单元闭包审计的合同测试**（§5.126 · **42 项**）：⚠ **hermetic**（⚠ 夹具自带安装器 ＋ 夹具仓 ＋ **注入的两份清单** ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 9 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5126`：15 点** |
| `scripts/backup_release_audit.py` | 双机 | 是 | **备份归档 ⇄ 发布清单 ⇄ 部署态 三方对账**（§5.127）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读归档目录（⚠ **只读 tar 成员表，不解包到磁盘**）＋ 发布清单（⚠ 从 §5.123 的唯一真源读）＋ 部署态快照目录（⚠ 只读文件 sha256）⇒ ⇒ **不写任何文件、不解包、不部署、不改任何清单、不执行任何脚本**（§5.122 纪律）；⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ ⚠ **四方分桶**（⚠ 两边都有 / 只在归档 / 只在部署态 / ⚠ **两边都没有**＝**备份救不回**）⇒ ⇒ ⚠ **实测（2026-10-27 · mini）：备份存的是【仓内工作树】而发布链发的是【发布物】⇒ ⇒ 两棵不同的树 ⇒ ⇒ 清单 12 个里【6 个两边都没有】** |
| `tests/test_backup_release_audit.py` | 双机 | 是 | **备份与发布物对账的合同测试**（§5.127 · **33 项**）：⚠ **hermetic**（⚠ 夹具自带归档 ＋ 夹具发布树 ＋ **注入的清单** ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 5 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5127`：13 点** |
| `scripts/backup_scope_audit.py` | 双机 | 是 | **备份机制覆盖面审计**（§5.128）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读 launchd plist（⚠ 只读 ProgramArguments）＋ 归档目录（⚠ **只读 tar 成员表，不解包到磁盘**）＋ 回执 json ＋ 部署态各份的白名单源码 ⇒ ⇒ **不写任何文件、不解包、不部署、不改任何清单、不执行任何脚本**（§5.122 纪律）；⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ ⚠ **机制版本要点名**（⚠ 同一套机制在两台机器上是两份不同的代码：⚠ 8 项 vs 12 项）⇒ ⇒ ⚠ **静默少备**（⚠ 换成旧版机制 ⇒ ⇒ 归档会少 1 个文件）⇒ ⇒ ⚠ **实测（2026-10-28 · mini）：三台机的「回执对得上 ✅」覆盖的是三批不同的文件（⚠ 31 / 26 / 26）** |
| `tests/test_backup_scope_audit.py` | 双机 | 是 | **备份机制覆盖面审计的合同测试**（§5.128 · **54 项**）：⚠ **hermetic**（⚠ 夹具自带假仓根 ＋ 假家目录 ＋ 夹具归档 ＋ 夹具发布树 ＋ 夹具 launchd ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 5 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5128`：16 点** |
| `scripts/restore_drill_audit.py` | 双机 | 是 | **恢复演练回执对账**（§5.129）：⚠ **它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）⇒ ⇒ ⚠ **只读**：⚠ 只读回执 json ＋ 仓内脚本源码（⚠ Python 侧按 AST）＋ 对端机器的一份回执（⚠ ssh 读文件，⚠ 走 `scripts/_bounded_read.py::run_compat`）⇒ ⇒ **不写任何文件、不改任何回执、不跑任何演练**；⚠ **只产读数、不判红**（⚠ **不加 `--fail-on-*` 面** ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ ⚠ **四个读数**：⚠ 几个记账方 · ⚠ 同一键名下有没有矛盾 · ⚠ 那个值是不是硬编码 · ⚠ 哪些键是孤儿键 ⇒ ⇒ ⚠ **实测（2026-10-28 · mini ＋ studio）：⚠ 「恢复演练」三个记账方 · ⚠ 同一键名下 1 处矛盾（⚠ `PASS_…` vs `NOT_RUN`）· ⚠ ⚠ `NOT_RUN` 在仓里被写死 2 处** |
| `scripts/resident_tick_audit.py` | 双机 | 是 | **「大脑常驻族」四面对账的判据**（§5.131 · **只读 · 非探针**）：⚠ **声明面**（registry `services.yaml`）· ⚠ **实际面**（launchd plist ＋ `launchctl list`）· ⚠ **代码面**（两个检出根的只读 git 读数）· ⚠ **守卫面**（cron 里的 `--check` 观察者 ＋ 它的日志）⇒ ⇒ ⚠ **代码根按 job 分裂**（⚠ 路径归类 · ⚠ 不按「在本仓吗」）· ⚠ **状态根共享**· ⚠ **禁用理由点名的替身**（⚠ 名字从声明面长出来）· ⚠ **落后几个提交数不出来**（⚠ `?` ≠ `0`）⇒ ⇒ ⚠ **第三个桶叫 `outside_known_roots`**（⚠ 四仓布局下 ⚠「不在本仓」≠「没人审」）⇒ ⇒ ⚠ **不写死任何清单路径字面量** |
| `scripts/model_residency_audit.py` | 双机 | 是 | **「模型常驻」记账方对账的判据**（§5.130 · **只读 · 非探针**）：⚠ **每个记账方查的是【哪个面】**（⚠ 清单面 ≠ 常驻面 ≠ 推理面）· ⚠ **成功能不能落到退出码上** · ⚠ **两个记账方在不在同一个服务同一个面** · ⚠ **保活脚本是不是仓外孤儿** · ⚠ **保活模型与非保活模型分组**（⚠ ⇒ ⇒ 才看得出谁污染了 `last_access`）· ⚠ **两个面的模型集差**；⚠ **仓内路径与清单【全部推导】出来**（⚠ 健康脚本靠【它自己定义了 `health_endpoint`】认出来 · 清单从发布器里【读】 · 白名单从【会归档的模块】里【读】）⇒ ⇒ ⚠ **不写死任何清单路径字面量** |
| `scripts/action_page_coverage_audit.py` | 双机 | 是 | **「行动页」的覆盖面审计**（§5.132 · **只读 · 非探针**）：⚠ **引守卫那份实现**（⚠ `plan_coverage_probe` · ⚠ 一个字都不复制）· ⚠ **覆盖面三分**（⚠ 引文件名 / ⚠ 只引小节号 / ⚠ **不可判**）· ⚠ **「拿掉一条还绿吗」**（⚠ **在内存里做** · ⚠ 不碰磁盘 · ⚠ **受保护 vs 不受保护同批跑**的对照组）· ⚠ **你的行动页上没列的待办**（⚠ 最贴近用户的那一条）⇒ ⇒ ⚠ **不写死任何路径字面量**（⚠ 守卫模块名由脚本自身位置推导） |
| `scripts/section_pointer_audit.py` | 双机 | 是 | **「章节锚点」的外部入口审计**（§5.133 · **只读 · 非探针**）：⚠ **引守卫那份实现**（⚠ `plan_coverage_probe` · ⚠ 一个字都不复制）· ⚠ **影子文档法**（⚠ **方案文档全文在前** ⇒ ⇒ **号空间由守卫自己算**）· ⚠ **入口文档的 `#` 全被抹成空格** ⇒ ⇒ **入口文档不许定义号**（⚠ 否则外来号会被「洗成」本方案的号 ⇒ ⇒ **假绿**）· ⚠ **三个桶**（⚠ 合规 / ⚠ **判据认不出** / ⚠ **候选**）· ⚠ **候选 ≠ 洞**（⚠ 本判据不下结论，⚠ 只报位置 ＋ 上下文）⇒ ⇒ ⚠ **不写死任何路径字面量**（⚠ 守卫模块名由脚本自身位置推导） |
| `tests/test_resident_tick_audit.py` | 双机 | 是 | **「大脑常驻族」四面对账的合同测试**（§5.131 · **75 项**）：⚠ **hermetic**（⚠ 夹具自带假仓根 ＋ 假 registry ＋ 假 plist ＋ 假 crontab ＋ 假 git 仓 ⇒ ⇒ **不读机器状态**）⇒ ⇒ ⚠ **真仓断言 11 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5131`：24 点** |
| `tests/test_action_page_coverage_audit.py` | 双机 | 是 | **「行动页」的覆盖面审计的合同测试**（§5.132 · **67 项**）：⚠ **hermetic**（⚠ 夹具自带假方案文档 ＋ 假 USER-ACTIONS ＋ **注入的角度个数** ⇒ ⇒ **不读机器状态**）⇒ ⇒ ⚠ **真仓断言**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5132`：25 点** |
| `scripts/section_number_registry.py` | 双机 | 是 | **「号归属台账」—— 一个号在全仓有几份文档定义它**（§5.134 · **只读 · 非探针**）：⚠ **引上游那两份实现**（⚠ `section_pointer_audit` 的 `own_numbers` ＋ `nearest_source_token` · ⚠ 一个字都不复制）· ⚠ **两个面分开**（⚠ **结构面**＝一个号几个主人 / ⚠ **危害面**＝这一处引用落不落得下）· ⚠ **七类不许折**（⚠ `self_local` / `resolved` / ⚠ **`misnamed`** / ⚠ `named_unresolved` / `bare_unique` / ⚠ `bare_shared` / ⚠ `no_owner_in_repo`）· ⚠ **「已证」与「待裁」不许混**（⚠ **只有 `misnamed` 是机检即成立**）· ⚠ **判「指错了」要有【路径限定】**（⚠ 裸文件名可能是【别的仓】的同名文件 ⇒ ⇒ 假阳）· ⚠ **来源从【仓里】解析**，⚠ **不引守卫那份硬编码清单**（⚠ 那份落后于现实 ⇒ ⇒ 假红的根因在判据侧）⇒ ⇒ ⚠ **不写死任何路径字面量**（⚠ 模块名由脚本自身位置推导） |
| `scripts/ci_scope_audit.py` | 双机 | 是 | **「CI 作用域」体检**（§5.135 · **只读 · 非探针**）：⚠ **CI 里每道闸，⚠ 量的是哪棵树** · ⚠ **三态不许折**（⚠ `gate_on_real_tree` / ⚠ `gate_on_fake_tree` / ⚠ `gate_on_mixed`）· ⚠ **只报【CI 量的是哪棵树】，⚠ 不下「真机红了」那个结论**（⚠ 那是【另一条读数】）· ⚠ **静态读数 ⇒ hermetic ⇒ CI 上可跑** · ⚠ **「钉住那个形状」要三条件**（⚠ 点名 ＋ 旗标齐全 ＋ 含哨兵）⇒ ⇒ ⚠ **不按旗标名过滤路径**（⚠ 名单会过期 ⇒ ⇒ 判据自己假绿） |
| `scripts/ci_gate_reachability_audit.py` | 双机 | 是 | **「CI 闸可达性」体检**（§5.136 · **只读 · 非探针**）：⚠ **CI 里那一步，⚠ 有没有判红面？⚠ 那个面踩不踩得到？** · ⚠ **三层不许折**（⚠ L1「哪棵树」引 §5.135 · ⚠ L2「有没有面 / 踩不踩得到」本层 · ⚠ L3「这次红过吗」⇒ ⇒ **不可判**）· ⚠ **五个桶**（⚠ `face_on_real_tree` / ⚠ `face_on_fake_tree` / ⚠ `no_face_and_constant_green` / ⚠ `no_face_exit_code_only` / ⚠ `unverifiable`）· ⚠ **「没有判红面」≠「不是闸」**（⚠ `project_check` / `fleet_observe` 靠退出码）· ⚠ **「判不出来」不许折成「不能红」**（⚠ 那正是 L3 要报的）· ⚠ **旗标两个口径**（⚠ 「面旗标」与「全部旗标」⇒ ⇒ **同名不同义** ⇒ ⇒ **归一到一种**）· ⚠ **唯一实现不许复制**（⚠ 引 §5.135 ＋ §5.118）· ⚠ **不声明判红面 ⇒ ⇒ 门禁面仍 41** |
| `scripts/rule_registry_scope_audit.py` | 双机 | 是 | **「推广规则登记面」体检**（§5.137 · **只读 · 非探针**）：⚠ **「推广规则」这条机制自己有几条、几个口径、谁在看着它** · ⚠ **三个口径并排**（⚠ `canon_definition` ＝ §5.103 定义点口径 · ⚠ `titled_number` ＝ §5.112 带标题的号 · ⚠ `titled_occurrence` ＝ 带标题的出现）· ⚠ **规模 ≠ 危害**（⚠ `scale` ＝ 逃逸号 ＋ 号空间空洞 · ⚠ `harm` ＝ 同号同话 ⇒ ⇒ **不许折成一个数**）· ⚠ **同号两说 ≠ 同号同话**（⚠ 前者引 §5.112 · ⚠ 后者两层体检都看不见）· ⚠ **唯一实现不许复制**（⚠ 引 `plan_coverage_probe`）· ⚠ **不声明判红面 ⇒ ⇒ 门禁面仍 41** |
| `scripts/self_limit_audit.py` | 双机 | 是 | **「方案自限条款」体检**（§5.138 · **只读 · 非探针**）：⚠ **方案自己写给自己的约束** —— ⚠ §8 的禁令表 ＋ §6 的「只开 5 个 bet」＋ §7 的五条「目标为零」⇒ ⇒ ⚠ **三个面分开报**（⚠ 已破了什么 · 机器能拦却没人拦 · 本来就拦不了）· ⚠ **三桶**（⚠ A 仓内可判 · B 机器状态 · C 授权·物理）· ⚠ **三态**（⚠ `INTACT` / `VIOLATED` / `UNJUDGEABLE` ⇒ ⇒ **不可判 ≠ 零 ≠ 没破**）· ⚠ **「不合并」用结构判据**（⚠ 顶层键不相交 ＋ 记录不串味 ⇒ ⇒ **不用「谁提到谁的名字」** ⇒ ⇒ 那是假阳性）· ⚠ **闸的形状是窄口径**（⚠ 必须把键写进被比较的表达式 ⇒ ⇒ **提到 ≠ 会判红**）· ⚠ **唯一实现不许复制**（⚠ 引 `plan_coverage_probe`）· ⚠ **不声明判红面 ⇒ ⇒ 门禁面仍 41** · ⚠ **实测（2026-10-28 · mini）：§8 **17 条**禁令 ⇒ ⇒ **能判 2 条 · 破了 0 条 · 不可判 15 条**；⚠ bet 上限 **5 / 5** ⇒ ⇒ **没超**，⚠ 但**生产脚本里一处比较都没有**；⚠ §7 负向指标 **5 条里只有 2 条能判** |
| `tests/test_ci_scope_audit.py` | 双机 | 是 | **「CI 作用域」体检的合同测试**（§5.135 · **59 项**（⚠ **守卫口径＝静态 `def test_` 计数**）· ⚠ **unittest 实际执行 58 项**）：⚠ **hermetic**（⚠ 夹具自带假工作流 ＋ 假测试目录 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5135`：27 点** |
| `tests/test_ci_gate_reachability_audit.py` | 双机 | 是 | **「CI 闸可达性」体检的合同测试**（§5.136 · **42 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 42 项** ⇒ ⇒ **两个口径一致**））：⚠ **hermetic**（⚠ 夹具自带假工作流 ＋ 六个假脚本 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **夹具必须能认出一个「活体的面」**（⚠ 否则真仓那个 0 是【判据瞎了】）⇒ ⇒ ⚠ **变异层 `s5136`：27 点** |
| `tests/test_rule_registry_scope_audit.py` | 双机 | 是 | **「推广规则登记面」体检的合同测试**（§5.137 · **30 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 30 项** ⇒ ⇒ **两个口径一致**））：⚠ **hermetic**（⚠ 夹具自带假方案文档 ⇒ ⇒ **不读真仓** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓只钉关系**（⚠ 绝对数只在夹具里钉 ⇒ ⇒ **每加一条规则就红是不许的**）· ⚠ **夹具必须像真的**（⚠ 标题粗体 · ⚠ 下一行形态带 `>` · ⚠ 行内形态带 `📌`）⇒ ⇒ ⚠ **变异层 `s5137`** |
| `tests/test_self_limit_audit.py` | 双机 | 是 | **「方案自限条款」体检的合同测试**（§5.138 · **52 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 52 项** ⇒ ⇒ **两个口径一致**））：⚠ **hermetic**（⚠ 夹具自带假方案文档 ＋ 假实物索引 ＋ 假源码快照 ⇒ ⇒ **不读真仓** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓只钉关系**（⚠ 绝对数只在夹具里钉 ⇒ ⇒ **每加一条禁令就红是不许的**）⇒ ⇒ ⚠ **夹具必须像真的**（⚠ 一行含多个否定项 · 一行含跨仓项 · 一行是授权类 ⇒ ⇒ 三个桶都能被测到）· ⚠ **变异层 `s5138`** |
| `tests/test_section_number_registry.py` | 双机 | 是 | **「号归属台账」的合同测试**（§5.134 · **65 项**）：⚠ **hermetic**（⚠ 夹具自带假仓 ＋ 四份 markdown ＋ **两份同名基名文档** ＋ 一份归档件 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **「已证洞」逐条独立复核**（⚠ 那份文件确实存在 ＋ 确实没有这一号）⇒ ⇒ ⚠ **完整性断言**（⚠ 一处引用都不许漏）⇒ ⇒ ⚠ **变异层 `s5134`：28 点** |
| `tests/test_section_pointer_audit.py` | 双机 | 是 | **「章节锚点」的外部入口审计的合同测试**（§5.133 · **84 项**）：⚠ **hermetic**（⚠ 夹具自带假方案文档 ＋ 假入口文档 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5133`：30 点** |
| `tests/test_model_residency_audit.py` | 双机 | 是 | **「模型常驻」记账方对账的合同测试**（§5.130 · **67 项**）：⚠ **hermetic**（⚠ 夹具自带假仓根 ＋ 假对端 ⇒ ⇒ **不读机器状态**）⇒ ⇒ ⚠ **真仓断言 6 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5130`：21 点** |
| `tests/test_restore_drill_audit.py` | 双机 | 是 | **恢复演练回执对账的合同测试**（§5.129 · **37 项**）：⚠ **hermetic**（⚠ 夹具自带假仓根 ＋ 假回执 ＋ 夹具声明方脚本 ⇒ ⇒ **不读机器状态**）⇒ ⇒ ⚠ **真仓断言 6 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5129`：15 点** |
| `tests/test_release_manifest_audit.py` | 双机 | 是 | **发布清单接缝审计的合同测试**（§5.123 · **31 项**）：⚠ **hermetic**（⚠ 夹具自带 git 仓 ＋ 夹具快照 ＋ 夹具 plist ＋ **注入的清单** ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 6 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5123`：12 点** |
| `tests/test_deploy_tree_audit.py` | 双机 | 是 | **部署态快照审计的合同测试**（§5.122 · **43 项**）：⚠ **hermetic**（⚠ 夹具自带 git 仓 ＋ 夹具快照 ＋ 夹具 plist ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 6 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5122`：12 点** |
| `tests/test_candidate_source_audit.py` | 双机 | 是 | **候选链基线归属审计的合同测试**（§5.121 · **34 项**）：⚠ **hermetic**（⚠ 夹具仓 ＋ 夹具源树 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）⇒ ⇒ ⚠ **真仓断言 9 项**（⚠ 那才是 CI 上的真闸）⇒ ⇒ ⚠ **变异层 `s5121`：10 点** |
| `~/Project/fleet-ops/` | mini | 是 | 多机运维单一事实源仓（2026-10-23 装）：`inventory/hosts.toml` 唯一清单 ＋ Ansible/SwiftBar/看板全部生成；**独立于本仓**，本仓只登记不维护 |
| `~/.local/state/fleet-ops/state.json` | mini | 是 | fleet-ops 5 分钟周期采集产物（`com.fleetops.cycle`）：22 台主机 up/down/水位/告警；**只读引用**，写者唯一属 fleet-ops |
| `scripts/cards_prune_orphans.py` | 双机 | 是 | **卡片视图孤儿清理**（#18④，2026-10-28）：只删「带 `cards generate` 生成标记且 SSOT 已无对应行」的 md（手写卡/README 永不删）；干跑默认，`--apply` 真删并留名册 `_pruned-orphans.txt`；mini cron 05:30（generate 后）
<!-- contract-table:end -->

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
- 记忆层只读探针（**不写文件、不碰记忆面**）：
  - `python3 scripts/memory_layer_probe.py --mode inventory` —— 台账声明的每条路径在本机是否存在、实测体量
  - `python3 scripts/memory_layer_probe.py --mode ingest` —— 谁在读 `~/Documents`、覆盖了哪些 `@域`、单位域/家庭域暴露体量
  - `python3 scripts/memory_layer_probe.py --mode recall` —— §4.3 的**第三个读数**：**默认 env 下有没有被证明的真实召回执行**（读 omostation 自己写的只追加观测文件 `<state-root>/runtime/mos/observations.jsonl`）＋ **判据存不存在** ＋ **谁负责让它非 0**
  - ⚠ **观测文件不存在 ≠ 读不到**：这个 seam **只在真实执行被证明时才写**（`data_mode == "fixture"` 一条都不写）⇒ **文件不存在 = 实测 0 次**，是**已判**，不是未知
  - ⚠ **「有真实执行」≠「默认 env 下有」**：`default_env=false` 的记录只说明有人**显式开了开关**；默认 env 仍未被证明
  - ⚠ **过期读数 ≠ 现状**：`--freshness-days`（默认 7）之外的老记录只判 `PROVEN_STALE`
  - ⚠ **它证明的是「有没有被证明过」，不是「每次调用都是 live」的比例** —— 观测文件按 `MOS_SEAM_MIN_INTERVAL` 限流，**per-call 比例它给不出来**
  - `--omostation-dir` / `--seam` / `--freshness-days` 可注入路径（**CI 与本机读数必须一致**）
  - `--fail-on-unit-exposure` 时检出单位域暴露即退出码 2（CI 用）；`--fail-on-declaration-drift` 时本机专属声明漂移即退出码 3
  - `python3 scripts/memory_layer_probe.py --mode fuel` —— §4.3 的**第四个读数**：**记忆链的「两端交集」** —— 摄入根声明可检索的资料 ⇒ **索引里已索引了多少文档**
    - ⚠ **判据在文档层，不在实体层**：文档被索引进去没有，看的是 **`documents` 表**（＋ 它的 FTS 影子表）；**`kos_entity_docs`（实体↔文档交叉表）在三处索引上全是 0 行 —— 它从未被写过，拿它当判据会把「有索引」误报成「没索引」**
    - ⚠ **索引有三处声明**，**只查第一处会漏掉唯一能用的那一处**，也会把「读不到」误报成「没有内容」：`KOS_MCP`（`~/.claude.json` 的 `KOS_HOME`）· `KOS_DEFAULT`（包默认 `~/.kos`）· `L4_DECLARED`（`@驾驶舱/_control/kos-index.yaml` 的 `index.db_path`）
    - **三态严格分开**：`UNRESOLVABLE`（一个索引都读不到 ⇒ 不可判）· `NO_INDEXED_DOCUMENTS`（读到了但 `documents` 0 行或表不存在）· `HAS_INDEXED_DOCUMENTS`
    - ⚠ **实测（mini，`measured_from 2026-10-26`）**：**活索引是 `~/Workspace/data/kos`**（**13.8 MB** · **已索引文档 1102 篇** · `documents` 表存在）· ⚠ **「`~/.kos` 是 73 KB 空壳 ⇒ 0 篇」已过期** —— mini 上 `~/.kos` 现在**根本不存在**（包默认 home 已不在 MCP 读取路径上）· ⚠ **今天的实体读数 = 0**（其中非 `bos://` 的 = 0）· 另两处索引**不存在**
    - ⚠ **读数带 `measured_from`**（推广规则第十一版）：**同一路径在 MBP 上是 382 MB / 29,682 篇** —— **同一路径两个世界**
    - ⚠ **只报告、不加退出码**（遵守「不再加门禁」）
  - `python3 scripts/memory_layer_probe.py --mode entries` —— §4.3 的**第五个读数**（**§5.87**）：**统一召回入口** —— **四个 MCP 召回入口（kos / gbrain / cockpit / funes）用【同一把尺子】量「有没有可召回的内容」**
    - ⚠ **「统一」不是「同一个单位」，是【同一把尺子】** —— 四个入口的「有燃料」各有各的单位（篇 / 条 / chunk / 份）⇒ ⇒ **异构没法加 ⇒ ⇒ 只折成「有 / 没有」这一个布尔量再计数**
    - ⚠⚠⚥ **四种状态不许互相顶替**：`HAS_FUEL`（可读且有内容）· `NO_FUEL`（**可读但空 —— 空壳**）· `NO_STORAGE`（**落点根本不在**）· `UNRESOLVABLE`（**落点在但读不懂 ⇒ 不可判 ≠ 0**）
    - ⚠⚠⚥ **「注册」读的是 `mcpServers` 的【键】，不是 env 字典** —— ⚠ **gbrain 与 funes 的 MCP 配置里没有 env** ⇒ ⇒ ⚠ **从 env 字典里根本看不出它们注册过** ⇒ ⇒ ⚠ **那会把「注册」错报成「没注册」**
    - ⚠ **kos 的判定复用已有的 `fuel` 段**（⚠ **一份实现，两个去处** —— ⚠ **不重写一遍 KOS 的读法，否则两个数各自漂**）
    - 实测（**2026-10-25**）：mini **注册 4 · 有燃料 1**（⚠ kos 空壳 · funes 与 gbrain 落点不在）/ MBP **注册 4 · 有燃料 4**
    - ⚠⚠⚥ **判定要用 `--mode all`** —— ⚠ **单跑某个 mode 时，其余白名单指标对应的段没算 ⇒ 读不到 ⇒ 整体 verdict 变成 `UNVERIFIABLE`**（⚠ **这是部分模式的既有行为，不是这一段引入的**）⇒ ⇒ ⚠ **不许拿单模式的 verdict 当结论**
    - ⚠ **只报告、不加退出码**（遵守「不再加门禁」）
  - **登记**（可机检）：合同测试 **112 项**（⚠ **§5.87：82 → 96**，新增「**统一召回入口**」**14 项**；⚠ **§5.113：96 → 112**，新增「**有界外部读** ＋ **索引覆盖率**」**16 项** —— ⚠ **含 FIFO 夹具** ⇒ ⇒ **CI 上能复现 MBP 那个「`open()` 永不返回」**）· 退出码 2 / 3 · **变异 52/52 ＋ `s5112` 10/10 全被抓住**（§5.53 层 M1–M4 ＋ **§5.61 层 V91–V93 3/3** ＋ **§5.87 层 S01–S10 共 10/10** ＋ **§5.113 层 `s5112` 共 10/10**）
    · ⚠⚠⚠ **机器身份不许用 `platform.platform()`**（§5.61 实测）—— **同一台机器、同一份数据**，3.9 给 `'macOS-27.0-arm64-arm-64bit'`、3.15 给 `'…-Mach-O'` ⇒ **同一台机器被认成两台** ⇒ **跨机对账的配对键会漂** ⇒ 改用 **uname 三字段**（`system` + `release` + `machine`）拼成（**跨版本逐字一致**）；原值保留在 `platform_raw` 供审计但**不许拿它配对**
    · ⚠⚠⚠ **§5.62 订正：uname 三字段**不是机器身份** —— 实测 mini 与 MBP 上 `Darwin-27.0.0-arm64` **逐字相同** ⇒ 拿它跨机配对 ⇒ **两台不同的机器被认成一台** ⇒ **机器身份必须含机器区分位 `uname().node`**（= hostname，实测 mini=`Mac-mini` / MBP=`mbp`，**跨解释器逐字稳定、跨机器唯一**）⇒ `host` 里新增 `machine_id` / `node`；`platform` 降级为**OS 身份**、**不许配对**
- **读数的出处合同**（§5.62 新增，`scripts/_provenance.py`）：
  - **每个探针的 JSON 顶层都带 `provenance`** —— `measured_from`（**ISO 8601 UTC 时间戳**）＋ `machine_id`（node ＋ OS 三字段）＋ `machine_node` ＋ `os_system`/`os_release`/`os_machine` ＋ `python_version_raw`（⚠ 刻意的 `_raw`：只许审计，不许当身份）
  - ⚠⚠⚠ **`measured_from` 这个键名在本仓一度装着主机名**（4 处：channel / planning 用 `os.uname().nodename`、memory_layer 用 `gethostname()`、model_gateway 用 `route_host`）⇒ 而**文档机检**把同一个键名当**日期**用 ⇒ **同名不同义**、**且不报错** ⇒ 现在**一律是时间戳**，「哪台机器」归 `machine_id` / `measured_on_host`
  - **登记**（可机检）：`tests/test_probe_provenance_contract.py` **15 项** ＋ `test_portability_contract` **12 项**（⚠ **+1：「把声明层的测试换一台机器身份再跑一遍」** —— ⚠ **CI 抓到过一条机器相对的测试，mini 上全绿、CI 上红**）· **变异 V97–V104 = 8/8 全被抓住**
- **候选链基线归属审计**（§5.121，⚠ **它不是探针** —— ⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**；⚠ **也不加 `--fail-on-*` 面** ⇒ ⇒ **门禁面仍是 41**）：
  - `python3 scripts/candidate_source_audit.py --source-root ~/dotfiles` —— ⚠ **只读**：⚠ 只读本仓的 manifest ＋ 包内副本 ＋ **可注入的**源树 ⇒ ⇒ **不写任何文件、不改 manifest、不部署、不执行候选脚本**；⚠ **⚠ 没给源树 ⇒ 与源树有关的判定一律「不可判」（⚠ 不是「没有」）**
  - **登记**（可机检）：合同测试 `tests.test_candidate_source_audit` 当前 **34 项**（⚠ **hermetic**：⚠ 夹具仓 ＋ 夹具源树 ⇒ ⇒ **不读机器状态**）—— ⚠ **基线归属分四类**（⚠ 活文件 · 别的阶段的候选 · 失联 · **查不了**）· ⚠ **「失联」≠「查不了」** · ⚠ **「纯新增」的声明可以被现实推翻** · ⚠ **「会覆盖」只取决于【目标路径现在有没有东西】** · ⚠ **`source_base_sha` 是【字段名】⇒ 同名不同义要【跨阶段】判** · ⚠ **真仓断言 9 项**（⚠ 那才是 CI 上的真闸）
  - `python3 scripts/deploy_tree_audit.py` —— ⚠ **只读**：⚠ 只读本仓 git 历史 ＋ **仓外**的快照目录 ＋ **可注入的** launchd 注册 ⇒ ⇒ **不写任何文件、不重建快照、不改注册、不执行快照里的任何脚本**；⚠ `--json` ＋ `--root` ＋ `--releases-root` ＋ `--launchagents-dir`（⚠ 全部可注入 ⇒ 夹具可测）；⚠ ⚠ **形状判定【复用】仓内契约测试那一份**（⚠ `唯一实现不许复制`）；⚠ ⚠ **入口从注册【解析】**（⚠ 不许写死文件名）；⚠ ⚠ **「抄得旧」≠「抄的是禁形」**（⚠ 分叉 ＝ 同一种形状，⚠ 仓里已经没有了）；⚠ ⚠ **禁形在不在被执行的路径上**用【一跳静态可达】单独判（⚠ 多跳明说不可判）
  - **登记**（可机检）：合同测试 `tests.test_deploy_tree_audit` 当前 **43 项**（⚠ **hermetic**：⚠ 夹具自带 git 仓 ＋ 夹具快照 ＋ 夹具 plist ⇒ ⇒ **不读机器状态**）—— ⚠ **目录名不是 sha ⇒ 不可判** · ⚠ **「抄得旧」≠「抄的是禁形」** · ⚠ **两侧用【同一个】形状口径**（⚠ 否则合法豁免被误报 ⇒ ⇒ 假红）· ⚠ **入口从注册解析**（⚠ 写死文件名 ⇒ ⇒ 换台机器就看不见）· ⚠ **注册读不出来 ⇒ 不可判**（⚠ 不是「没人指向它」）· ⚠ **一跳可达是静态口径** · ⚠ **真仓断言 6 项**（⚠ 那才是 CI 上的真闸）
  - `python3 scripts/release_manifest_audit.py` —— ⚠ **只读**：⚠ 只读本仓 git 历史 ＋ **仓外**的快照目录 ＋ **可注入的** launchd 注册 ⇒ ⇒ **不写任何文件、不发布、不改清单、不改注册**；⚠ `--json` ＋ `--root` ＋ `--releases-root` ＋ `--launchagents-dir`（⚠ 全部可注入 ⇒ 夹具可测）；⚠ ⚠ **清单【复用】仓内那份唯一真源**（⚠ `RELEASE_FILES` 不许复制）；⚠ ⚠ **快照发现与 launchd 解析【复用】§5.122 那一份**；⚠ ⚠ **文件集对账分三个桶**（⚠ 合成一个差集 ⇒ ⇒ 两个问题混成一个）；⚠ ⚠ **「正在被 launchd 执行的入口在不在清单里」是单独一条**（⚠ 最尖锐的那条）；⚠ ⚠ **「它是不是清单产出的」要问 git**（⚠ 快照目录名就是 commit）；⚠ ⚠ **出处证明在不在发布物旁边**（⚠ 事后能不能自证）
  - `python3 scripts/fleet_worker_drift_audit.py` —— ⚠ **只读**：⚠ 只读锚点表 ＋ **可注入的**下发脚本 ＋ **可注入的**远端通道 ⇒ ⇒ **不写任何文件、不下发、不重启、不改单元**；⚠ `--json` ＋ `--root` ＋ `--anchors` ＋ `--provisioner` ＋ `--peer` ＋ `--identity` ＋ `--timeout` ＋ `--nodes`（⚠ 全部可注入 ⇒ 夹具可测）；⚠ ⚠ **节点清单【自动发现】**（⚠ 从锚点表按域取 ⇒ ⚠ 不许写死 IP）；⚠ ⚠ **部署映射【从下发脚本读】**（⚠ 不许复制一份）；⚠ ⚠ **按【单元文件内容】认机器**（⚠ 单元名在舰队里撞形 ⇒ ⚠ 不许按名字认）；⚠ ⚠ **「是不是同一个」不可判时 ⇒ 不许去比代码**（⚠ 那是另一个问题）；⚠ ⚠ **节点上那份用【仓内同一把尺子】扫禁形**；⚠ ⚠ **三态分开**（⚠ 读到 / 那个文件没有 / 连不上）
  - **登记**（可机检）：合同测试 `tests.test_fleet_worker_drift_audit` 当前 **51 项**（⚠ **hermetic**：⚠ 夹具自带锚点表 ＋ 夹具下发脚本 ＋ 夹具仓内副本 ＋ **注入的 runner** ⇒ ⇒ **不读机器状态**）—— ⚠ **节点清单不许写死 IP** · ⚠ **部署映射不许复制** · ⚠ **按【单元内容】认机器** · ⚠ **「是不是同一个」不可判 ⇒ 不许比代码** · ⚠ **节点上的禁形用仓内同一把尺子** · ⚠ **三态分开** · ⚠ **不可判不许折成 0 / False** · ⚠ **真仓断言 5 项**（⚠ 那才是 CI 上的真闸）
  - `python3 scripts/restore_drill_audit.py` —— ⚠ **只读**：⚠ 只读回执 json ＋ 仓内脚本源码（⚠ Python 侧按 AST）＋ 对端机器的一份回执（⚠ ssh）⇒ ⇒ **不写任何文件、不改任何回执、不跑任何演练**；⚠ `--json` ＋ `--root` ＋ `--home` ＋ `--receipt` ＋ `--now` ＋ `--ttl` ＋ `--focus-key` ＋ `--peer` ＋ `--peer-receipt`（⚠ 全部可注入 ⇒ 夹具可测）；⚠ **同一个键名下有没有矛盾** ＋ **那个值是不是硬编码** ＋ **哪些键是孤儿键**
  - **登记**（可机检）：合同测试 `tests.test_model_residency_audit` 当前 **67 项**（⚠ **hermetic**）—— ⚠ **面 ≠ 状态**（⚠ 清单面 / 常驻面 / 推理面）· ⚠ **退出码是调度层唯一能看见的东西** · ⚠ **两个记账方要能互相证明 ⇒ 必须同服务同面** · ⚠ **仓外孤儿三问** · ⚠ **保活模型与非保活模型要分组**（⚠ ⇒ ⇒ 才看得出谁污染了 `last_access`）· ⚠ **两个面的模型集差也是读数**
  - `python3 scripts/action_page_coverage_audit.py` —— ⚠ **只读**：⚠ **引守卫那份实现**（⚠ `plan_coverage_probe`）⇒ ⇒ **不写任何文件、不改声明行、不改任何判据**；⚠ `--json` ＋ `--root` ＋ `--plan-doc` ＋ `--actions-doc` ＋ `--angle-count` ＋ `--now`（⚠ 全部可注入 ⇒ 夹具可测）；⚠ ⚠ **「拿掉一条还绿吗」那个实验在内存里做**（⚠ 不碰磁盘）；⚠ ⚠ **必须同时报【守卫自称的覆盖数】与【实际挂着的数】**
  - **登记**（可机检）：合同测试 `tests.test_action_page_coverage_audit` 当前 **67 项**（⚠ **hermetic**：⚠ 夹具自带假方案文档 ＋ 假 USER-ACTIONS ＋ **注入的角度个数** ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）—— ⚠ **「方案产生」这个判据是【按文件名】认的** · ⚠ **只引小节号 ⇒ ⇒ 守卫认不出** · ⚠ **什么都没引 ⇒ ⇒ 不可判**（⚠ 不许折成「不是方案产生的」）· ⚠ **「拿掉一条还绿吗」必须带对照组**（⚠ 受保护 vs 不受保护**同批跑** ⇒ ⇒ ⇒ 排除任何与编号无关的红）· ⚠ **别拿形态当危害**
  - **登记**（可机检）：合同测试 `tests.test_section_pointer_audit` 当前 **84 项**（⚠ **hermetic**：⚠ 夹具自带假方案文档 ＋ 假入口文档 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）—— ⚠ **影子文档法**：⚠ 方案文档全文在前 ⇒ ⇒ **号空间由守卫自己算**；⚠ **入口文档的 `#` 全被抹成空格** ⇒ ⇒ **入口文档不许定义号**（⚠ 否则外来号被「洗成」本方案的号 ⇒ ⇒ **假绿**）· ⚠ **「判据认不出」≠「没标注」**（⚠ 两桶必须分开）· ⚠ **候选 ≠ 洞**（⚠ 机器不猜语义，⚠ 裁决留在文档里）· ⚠ **局部指向在入口文档里不可判**（⚠ 只报数，不许折成 0）
  - `python3 scripts/section_pointer_audit.py` —— ⚠ **只读**：⚠ **引守卫那份实现**（⚠ `plan_coverage_probe`）⇒ ⇒ **不写任何文件、不改守卫那份来源名清单、不改任何判据**；⚠ `--json` ＋ `--root` ＋ `--plan-doc` ＋ `--entry-doc`（⚠ 可重复）＋ `--now`（⚠ 全部可注入 ⇒ 夹具可测）；⚠ ⚠ **三个桶不许折成一个**（⚠ 合规 / ⚠ **判据认不出** / ⚠ **候选**）；⚠ ⚠ **必须同时报【稳定的数】与【会变的数】**（⚠ 绝对数带 `measured_from`）
  - **登记**（可机检）：合同测试 `tests.test_section_number_registry` 当前 **65 项**（⚠ **hermetic**：⚠ 夹具自带假仓 ＋ 四份 markdown ＋ **两份同名基名文档** ＋ 一份归档件 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）—— ⚠ **规模 ≠ 危害**（⚠ **两个面必须分开报**）· ⚠ **七类不许折** · ⚠ **「已证」与「待裁」不许混**（⚠ **只有 `misnamed` 是机检即成立**）· ⚠ **判「指错了」要有【路径限定】**（⚠ 裸文件名可能是【别的仓】的同名文件 ⇒ ⇒ 假阳）· ⚠ **归档件也是【真的文档】**（⚠ 排除它 ⇒ ⇒ 凭空多出一批假的「本仓无主」）· ⚠ **完整性断言**（⚠ 一处引用都不许漏）· ⚠ **真仓断言**（⚠ 那才是 CI 上的真闸）
  - `python3 scripts/section_number_registry.py` —— ⚠ **只读**：⚠ **引上游那两份实现**（⚠ `own_numbers` ＋ `nearest_source_token`）⇒ ⇒ **不写任何文件、不改任何判据、不改守卫那份来源名清单**；⚠ `--json` ＋ `--root` ＋ `--now`（⚠ 全部可注入 ⇒ 夹具可测）；⚠ ⚠ **「规模」与「危害」分开报**（⚠ **别拿形态当危害**）；⚠ ⚠ **必须同时报【稳定的数】与【会变的数】**（⚠ 绝对数带 `measured_from`）
  - **登记**（可机检）：合同测试 `tests.test_ci_scope_audit` 当前 **59 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行 58 项** · ⚠ **差值来源：夹具字符串常量里 3 个假 `def test_` 被静态计数算进去 ＋ mixin 的 2 个方法被两个类各收一次** ⇒ ⇒ **两个口径都得写出来**）（⚠ **hermetic**：⚠ 夹具自带假工作流 ＋ 假测试目录 ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）—— ⚠ **「CI 全绿」要带一句「量的是哪棵树」** · ⚠ **三态不许折**（⚠ 真树 / ⚠ 假树 / ⚠ **真假混**）· ⚠ **只报【CI 量的是哪棵树】，⚠ 不下「真机红了」那个结论**（⚠ 那是另一条读数）· ⚠ **「钉住那个形状」要三条件**（⚠ 点名 ＋ 旗标齐全 ＋ 含哨兵）· ⚠ **不按旗标名过滤路径**（⚠ 名单会过期 ⇒ ⇒ 判据自己假绿）· ⚠ **真仓断言**（⚠ 那才是 CI 上的真闸）
  - `python3 scripts/ci_scope_audit.py` —— ⚠ **只读**：⚠ **只读仓库里那份 workflow 文本 ＋ `tests/` 目录**⇒ ⇒ **不写任何文件、不改任何判据、不改 CI 的任何一步**；⚠ `--json` ＋ `--root` ＋ `--now`（⚠ 全部可注入 ⇒ 夹具可测）；⚠ ⚠ **静态读数 ⇒ hermetic ⇒ CI 上可跑**；⚠ ⚠ **必须同时报【稳定的数】与【会变的数】**（⚠ 绝对数带 `measured_from`）
  - `python3 scripts/ci_gate_reachability_audit.py` —— ⚠ **只读**：⚠ **只读仓库里那份 workflow 文本 ＋ CI 里那些脚本的源码**⇒ ⇒ **不写任何文件、不改任何判据、不改 CI 的任何一步**；⚠ `--json` ＋ `--root` ＋ `--now`（⚠ 全部可注入 ⇒ 夹具可测）；⚠ ⚠ **静态读数 ⇒ hermetic ⇒ CI 上可跑**；⚠ ⚠ **必须同时报【稳定的数】与【会变的数】**（⚠ 绝对数带 `measured_from`）；⚠ ⚠ **「能不能红」与「这次红过吗」是两个面**（⚠ 后者不可判 ⇒ ⇒ **不许折**）
  - **登记**（可机检）：合同测试 `tests.test_ci_gate_reachability_audit` 当前 **42 项**（⚠ **hermetic**：⚠ 夹具自带假工作流 ＋ 六个假脚本 ⇒ ⇒ **不读机器状态**）—— ⚠ **「量的是哪棵树」≠「是不是一道闸」** · ⚠ **「没有判红面」≠「不是闸」** · ⚠ **「判不出来」不许折成「不能红」** · ⚠ **旗标两个口径必须归一**（⚠ 同名不同义）· ⚠ **L3 报「不可判」**（⚠ 那不是「不能红」）
  - `python3 scripts/rule_registry_scope_audit.py` —— ⚠ **只读**：⚠ **只读方案文档那一份文本**⇒ ⇒ **不写任何文件、不改任何判据、不改 CI 的任何一步**；⚠ `--json` ＋ `--root` ＋ `--now`（⚠ 全部可注入 ⇒ 夹具可测）；⚠ ⚠ **读数必须带 `measured_from` ＋ `machine_id`**；⚠ ⚠ **规模面与危害面分开报**（⚠ `scale` / `harm`）
  - **登记**（可机检）：合同测试 `tests.test_rule_registry_scope_audit` 当前 **30 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 30 项** ⇒ ⇒ **两个口径一致**）（⚠ **hermetic**：⚠ 夹具自带假方案文档 ⇒ ⇒ **不读真仓**）—— ⚠ **「有一个口径」和「有两个口径」是两件事** · ⚠ **规模 ≠ 危害**（⚠ 不许折成一个数）· ⚠ **「同号两说」和「同号同话」是两个病**（⚠ 后者两层体检都看不见）· ⚠ **真仓只钉关系不钉绝对数** · **变异 27/27 全被抓住**（§5.137 层 **`s5137`**）
  - `python3 scripts/self_limit_audit.py` —— ⚠ **只读**：⚠ **只读方案文档那一份文本 ＋ 仓内文件清单 ＋ `scripts/` 与 `tests/` 的源码快照**⇒ ⇒ **不写任何文件、不改任何判据、不改 CI 的任何一步**；⚠ `--json` ＋ `--root` ＋ `--plan` ＋ `--now`（⚠ 全部可注入 ⇒ 夹具可测）；⚠ ⚠ **读数必须带 `measured_from` ＋ `machine_id` ＋ `machine_node`**；⚠ ⚠ **规模面与危害面分开报**（⚠ `scale` / `harm`）
  - **登记**（可机检）：合同测试 `tests.test_self_limit_audit` 当前 **52 项**（⚠ **守卫口径＝静态 `def test_` 计数** · ⚠ **unittest 实际执行也是 52 项** ⇒ ⇒ **两个口径一致**）（⚠ **hermetic**：⚠ 夹具自带假方案文档 ＋ 假实物索引 ＋ 假源码快照 ⇒ ⇒ **不读机器状态**）—— ⚠ **「写了上限」与「上限被守着」是两件事** · ⚠ **存在 ≠ 新增 ⇒ ⇒ 命中数 > 0 只能落成【不可判】** · ⚠ **「提到」≠「会判红」** · ⚠ **不可判 ≠ 零** · ⚠ **规模 ≠ 危害** · **变异 28/28 全被抓住**（§5.138 层 **`s5138`**）
  - **登记**（可机检）：合同测试 `tests.test_resident_tick_audit` 当前 **75 项**（⚠ **hermetic**：⚠ 夹具自带假仓根 ＋ 假 registry ＋ 假 plist ＋ 假 crontab ＋ 假 git 仓 ⇒ ⇒ **不读机器状态**）—— ⚠ **「声明开没开」与「实际加载没加载」是两个面** · ⚠ **禁用理由点名的替身要单独问**· ⚠ **代码根分裂与状态根共享要同时报** · ⚠ **落后几个提交数不出来是个读数**（⚠ `?` ≠ `0`）· ⚠ **「不在已声明的两个根里」≠「没人审」**
  - **登记**（可机检）：合同测试 `tests.test_restore_drill_audit` 当前 **37 项**（⚠ **hermetic**）—— ⚠ **只比【同一个键名】**（⚠ `observed_at` / `schema` 那些本来就该不同的不算矛盾）· ⚠ **硬编码认两种形状**（⚠ dict 字面量 ＋ `.get(key, 默认值)`）· ⚠ **按【路径】归组**（⚠ 同名 ≠ 同一个东西）· ⚠ **「提到」≠「读」** · ⚠ ⚠ **本波订正了自己前两波的四处结论**（⚠ 「从没演练过」那句话是从假回执读出来的）· ⚠ **真仓断言 6 项**（⚠ 那才是 CI 上的真闸）
  - `python3 scripts/backup_scope_audit.py` —— ⚠ **只读**：⚠ 只读 launchd plist ＋ 归档目录（⚠ 只读 tar 成员表，不解包到磁盘）＋ 回执 json ＋ 部署态各份的白名单源码 ⇒ ⇒ **不写任何文件、不解包、不部署、不改任何清单**；⚠ `--json` ＋ `--root` ＋ `--home` ＋ `--archive-dir` ＋ `--releases-root` ＋ `--launchd-dir`（⚠ 全部可注入 ⇒ 夹具可测）；⚠ **机制版本点名** ＋ **静默少备** ＋ **回执不说覆盖度**
  - **登记**（可机检）：合同测试 `tests.test_backup_scope_audit` 当前 **54 项**（⚠ **hermetic**：⚠ 夹具自带假仓根 ＋ 假家目录 ＋ 夹具归档 ＋ 夹具发布树 ＋ 夹具 launchd ⇒ ⇒ **不读机器状态**）—— ⚠ **AST 读白名单**（⚠ 形状认不出 ⇒ ⇒ 不可判，⚠ 不许折成空）· ⚠ **机制版本要点名**（⚠ 同一套机制在两台机器上是两份不同的代码）· ⚠ **「存在却没备」vs「这台机器上不存在 ⇒ 被跳过」**（⚠ 混在一起是假读数）· ⚠ **静默少备**（⚠ 换成旧版机制 ⇒ ⇒ 归档会少几个文件）· ⚠ **回执只自证「备下来的没坏」** · ⚠ **目录型白名单项必须带分隔符**（⚠ 否则同前缀的兄弟路径会被算进来）· ⚠ **真仓断言 5 项**（⚠ 那才是 CI 上的真闸）
  - `python3 scripts/release_closure_audit.py` —— ⚠ **只读**：⚠ 只读仓内源码 ＋ **复制的副本**（⚠ 副本落 `/tmp` · ⚠ 用完即删）⇒ ⇒ **不写仓内任何文件、不发布、不改清单**；⚠ `--json` ＋ `--root` ＋ `--no-simulate` ＋ `--timeout`（⚠ 全部可注入 ⇒ 夹具可测）；⚠ ⚠ **清单【从发布器读】**（⚠ 不许复制）；⚠ ⚠ **债台账【从 §5.119 的登记读】**（⚠ 不许复制）；⚠ ⚠ **依赖闭包用 AST**（⚠ 兄弟 import 不算缺口 ⇒ ⇒ 否则每个兄弟 import 都成假缺口）；⚠ ⚠ **隔离加载必须像真跑一样**（⚠ 兄弟目录进 `sys.path` ＋ `run_name=__not_main__`）—— ⚠ **⚠ 漏了前者就会报假缺口 ⇒ ⇒ 假红比不判更坏**；⚠ ⚠ **清单 ∩ 债台账 ＝ 每次发布都会带出去的债**（⚠ 逐处：函数 ＋ 形状 ＋ 处数）
  - **登记**（可机检）：合同测试 `tests.test_release_closure_audit` 当前 **37 项**（⚠ **hermetic**：⚠ 夹具自带清单 ＋ 夹具模块 ＋ 夹具债台账 ⇒ ⇒ **不读机器状态**）—— ⚠ **清单不许复制** · ⚠ **债台账不许复制** · ⚠ **模块名 ↔ 清单路径不是一回事** · ⚠ **兄弟导入不算缺口** · ⚠ **⚠ 隔离模拟必须像真跑一样**（⚠ 夹具里放了真会踩坑的形状）· ⚠ **只跑仓内副本 · 不跑 `__main__`** · ⚠ **不可判不许折成 0 / False** · ⚠ **缺口只许缩不许长**（⚠ 实测缺口 ＝ 已登记缺口）· ⚠ **真仓断言 7 项**（⚠ 那才是 CI 上的真闸）
  - `python3 scripts/release_unit_audit.py` —— ⚠ **只读**：⚠ 只读仓内源码（⚠ AST）＋ **可注入的**仓外目录 ⇒ ⇒ **不写任何文件、不发布、不改任何清单、不执行任何脚本**；⚠ `--json` ＋ `--root` ＋ `--installer`（⚠ 全部可注入 ⇒ 夹具可测）；⚠ ⚠ **两份清单都【从源码读】**（⚠ 不许复制）；⚠ ⚠ **按【安装单元】算闭包**（⚠ 不许拿发布器那份当所有单元的清单）；⚠ ⚠ **闭包口径【复用】§5.125 那把尺子**（⚠ 唯一实现不许复制）；⚠ ⚠ **认不出来的形态 ⇒ 不可判**（⚠ 不是猜，⚠ 不是空）
  - **登记**（可机检）：合同测试 `tests.test_release_unit_audit` 当前 **42 项**（⚠ **hermetic**：⚠ 夹具自带安装器 ＋ 夹具仓 ＋ **注入的两份清单** ⇒ ⇒ **不读机器状态**）—— ⚠ **两份清单都不许复制** · ⚠ **⚠ 差集抓不到【两边一致地缺】**（⚠ 「清单对得上」≠「清单够」）· ⚠ **按【安装单元】算闭包** · ⚠ **闭包口径复用 §5.125 那把尺子** · ⚠ **认不出来的形态 ⇒ 不可判**（⚠ **「部分已知」也要整体不可判**）· ⚠ **⚠ docstring 里提一句文件名 ≠ 会写那个文件**（⚠ §5.65 的坑）· ⚠ **缺口只许缩不许长**（⚠ 实测缺口 ＝ 已登记缺口）· ⚠ **真仓断言 9 项**（⚠ 那才是 CI 上的真闸）
  - `python3 scripts/backup_release_audit.py` —— ⚠ **只读**：⚠ 只读归档目录（⚠ **只读 tar 成员表，不解包到磁盘**）＋ 发布清单（⚠ 从 §5.123 的唯一真源读）＋ 部署态快照目录 ⇒ ⇒ **不写任何文件、不解包、不部署、不改任何清单**；⚠ `--json` ＋ `--root` ＋ `--releases-root` ＋ `--archive-dir` ＋ `--release-id`（⚠ 全部可注入 ⇒ 夹具可测）；⚠ ⚠ **四方分桶**（⚠ 两边都有 / 只在归档 / 只在部署态 / ⚠ **两边都没有**＝**备份救不回**）；⚠ ⚠ **桶名指的是【哪一侧独有】**（⚠ 不是【哪一侧缺失】）
  - **登记**（可机检）：合同测试 `tests.test_backup_release_audit` 当前 **33 项**（⚠ **hermetic**：⚠ 夹具自带归档 ＋ 夹具发布树 ＋ **注入的清单** ⇒ ⇒ **不读机器状态**）—— ⚠ **四方分桶**（⚠ 第四个桶＝**备份救不回**）· ⚠ **桶名不许有歧义**（⚠ 沿用 §5.123 的口径）· ⚠ **⚠ 归档成员名带【工作树前缀】**（⚠ ⇒ ⇒ 与发布物是【两棵不同的树】）· ⚠ **⚠ 回执要能自证**（⚠ 校验不到任何一份 ⇒ ⇒ 不可判）· ⚠ **⚠ 坏归档往后找能读的那个**（⚠ 不是说「整个不可判」）· ⚠ **⚠ 按目录名取 release**（⚠ 不用 mtime ⇒ ⇒ 读数不随机器状态变）· ⚠ **⚠ 不许解包到磁盘**（⚠ 解包就是写）· ⚠ **真仓断言 5 项**（⚠ 那才是 CI 上的真闸）
  - **登记**（可机检）：合同测试 `tests.test_release_manifest_audit` 当前 **31 项**（⚠ **hermetic**：⚠ 夹具自带 git 仓 ＋ 夹具快照 ＋ 夹具 plist ＋ **注入的清单** ⇒ ⇒ **不读机器状态**）—— ⚠ **清单不许在本仓复制一份** · ⚠ **文件集对账分三个桶** · ⚠ **正在被执行的入口在不在清单里** · ⚠ **「是不是清单产出的」要问 git** · ⚠ **出处证明在不在旁边** · ⚠ **不可判不许折成 0 / False** · ⚠ **真仓断言 6 项**（⚠ 那才是 CI 上的真闸）
  - ⚠⚠⚥ **实测（2026-10-27 · `measured_from 2026-10-27` · mini ＋ MBP）**：⚠ **5 个候选阶段 · 30 个条目** ⇒ ⇒ ⚠ **包内副本 23/23 自洽**（⚠ **`project_check` 的保证是真的**）⇒ ⇒ ⚠ **基线归属**：⚠ **活文件只有 7** · ⚠ **别的阶段的候选 9**（⚠ **⇒ 「基线」这条链是自我引用的**）· ⚠ **失联 1** · ⚠ **声明为无 13** ⇒ ⇒ ⚠ **20 个条目会覆盖一份活文件** ⇒ ⇒ ⚠ **其中 13 个【没记下被覆盖的是什么】** ⇒ ⇒ ⚠ **N4-C2 的 9 个文件全写 `base_sha256: null`（=「纯新增」）⇒ ⇒ 而目标路径现在【确实有 6 个存在】** ⇒ ⇒ ⚠ **⚠ 危害要单独说**：⚠ **三个阶段 `deployment_enabled` 全是 `false` ⇒ ⇒ 【现在没有任何东西被破坏】⇒ ⇒ 风险在【下一次部署】（⚠ #48 正要动那一层）**
- **「过热线」的口径审计**（§5.120，⚠ **它不是探针** —— ⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**；⚠ **也不加 `--fail-on-*` 面** ⇒ ⇒ **门禁面仍是 41**）：
  - `python3 scripts/thermal_threshold_audit.py` —— ⚠ **只读**：⚠ 只读源码文本（**不执行**被扫的脚本）＋ JSON 配置 ＋ **WAL 感知**只读 SQLite ＋ 两份文档文本 ⇒ ⇒ **不写任何文件、不建表、不触发任何动作**；⚠ `--json` ＋ `--node-type` ＋ `--temperature` ＋ `--ops-db`（⚠ 全部可注入 ⇒ ⇒ 夹具可测）
  - **登记**（可机检）：合同测试 `tests.test_thermal_threshold_audit` 当前 **58 项**（⚠ **hermetic**：⚠ 夹具仓 ＋ 夹具 SQLite ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**）—— ⚠ 口径的活/死**由 AST 推导**（⚠ 不许写死）· ⚠ **docstring 提一句表名不算引用**（§5.65 的坑）· ⚠ **不可判不许折成 0** · ⚠ **保护链三段分开** · ⚠ **节点温度按轮次聚合**（⚠ 不是「最新一行」）· ⚠ **真仓断言 11 项**（⚠ 那才是 CI 上的真闸）
  - ⚠ **共享实现 `scripts/_ro_sqlite.py`**（⚠ **WAL 感知只读连接的唯一真源** —— ⚠ `card_records_probe` 那份已搬过来 ⇒ ⇒ **「唯一实现不许复制」**）
  - ⚠⚠⚥ **实测（2026-10-27 · `measured_from 2026-10-27` · MBP）**：⚠ **「过热线」有 4 个口径，只有 1 个活着** ⇒ ⇒ ⚠ **告警口径 3 处 ＋ 动作口径 1 处**（⚠ **拿动作口径比告警口径 = 拿两个问题当一个答**）⇒ ⇒ ⚠ **分歧带可机检**：⚠ bot/infra **[76,80] ＋ [86,90]** · ⚠ host **[81,85] ＋ [91,95]** ⇒ ⇒ ⚠ **实测最高 83 °C 距分歧带只有 3 °C** ⇒ ⇒ ⚠ **两张死表**（⚠ `thermal_alert_log` **零写方** · ⚠ `cooling_config` **只有 schema 的一次性种子 ＋ 仓内零读方**）⇒ ⇒ ⚠ **保护链三段**：⚠ warning **只记录** · ⚠ critical 受 `on_critical=notify` 门控 **不动作** · ⚠ absolute 受 `dry_run=true` 门控 **只演练** ⇒ ⇒ ⚠ **「已越 80 告警线」≠「保护已介入」** ⇒ ⇒ ⚠ **机器一直在记，没人读**（⚠ `thermal_history` 有写方、**零读方**；⚠ `alerts_log` 的消费者是 dashboard 快照，⚠ 而那份快照仓内也零读方）⇒ ⇒ ⚠ **变异层 `s5120`：7 点**
- **变异 harness**（§5.96，`scripts/mutation_harness.py`）：四十五层、617 个变异点的**手动尺子**（⚠ **§5.101 新增 `s5101` 层：11 点**；⚠ **§5.103 新增 `s5103` 层：5 点**；⚠ **§5.104 新增 `s5104` 层：5 点**；⚠ **§5.108 新增 `s5108` 层：16 点**（⚠ **一层跨三个文件** —— ⚠ **巡检器 ＋ 两处【假红】修复**）；⚠ **§5.109 新增 `s5109` 层：8 点**（⚠ **「不可判」进声明层 ＋ 跨探针判据**）；⚠ **§5.111 新增 `s5110` 层：7 点**（⚠ **「生产侧还活着吗」判据**）；⚠ **§5.112 新增 `s5111` 层：6 点**（⚠ **「规则号的两副面孔」**）；⚠ **§5.113 新增 `s5112` 层：11 点**（⚠ **「外部读必须有界」＋「索引覆盖率」**—— ⚠ **一层跨两个文件** —— ⚠ **共享实现 ＋ 探针接线**）；⚠ **§5.114 新增 `s5113` 层：10 点**（⚠ **「不可判不许折成 0」** —— ⚠ **一层跨两个探针** —— ⚠ **策展 ＋ 卡片**）；⚠ **§5.114 新增 `s5114` 层：7 点**（⚠ **「读不动 ≠ 一个都没有」** —— ⚠ **远端盘点 ＋ 存储层覆盖度**）；⚠ **§5.115 新增 `s5115` 层：8 点**（⚠ **「探针跑过了 ⇒ 报告算数」＋「POSIX 陷阱形状归零」**—— ⚠ **判据 = 巡检器合同测试 ＋ AST 形状判据**）；⚠ **§5.116 新增 `s5116` 层：9 点**（⚠ **「同名」不等于「同一个东西」** —— ⚠ **外来章节号必须带来源标注** —— ⚠ **判据 = 方案自审探针的合同测试**）；⚠ **§5.117 新增 `s5117` 层：11 点**（⚠ **「债台账也要能被复现」** —— ⚠ **小节号三个口径 ＋ 指向能不能落地** —— ⚠ **判据 = 方案自审探针的合同测试**）；⚠ **§5.118 新增 `s5118` 层：10 点**（⚠ **「绿灯的边界必须可见」** —— ⚠ **探针的门禁面不许悄悄长出来** —— ⚠ **判据 = 方案自审探针的合同测试** —— ⚠ **一层跨两个文件** —— ⚠ **runner ＋ 判据接线**）；⚠ **§5.119 新增 `s5119` 层：7 点**（⚠ **「已登记的债」要能逐处钉住** —— ⚠ **判据 = 子进程形状合同测试** —— ⚠ **一层跨四个文件** —— ⚠ **三份自包含副本 ＋ 一个已登记文件**）；⚠ **§5.120 新增 `s5120` 层：9 点**（⚠ **「过热线」的口径不止一个** —— ⚠ **判据 = 温度口径审计的合同测试** —— ⚠ **一层一个文件** —— ⚠ **死配置 ＋ 死表 ＋ 不可判 ＋ docstring ＋ 门控 ＋ 轮次聚合**）；⚠ **§5.121 新增 `s5121` 层：10 点**（⚠ **「候选」到底保证了什么** —— ⚠ **判据 = 候选链基线归属审计的合同测试** —— ⚠ **一层一个文件** —— ⚠ **基线归属四类 ＋ 覆盖 ＋ 同名不同义 ＋ 阶段发现**）；⚠ **§5.122 新增 `s5122` 层：12 点**（⚠ **「实际在跑的那棵树」在仓外** —— ⚠ **判据 = 部署态快照审计的合同测试** —— ⚠ **一层一个文件** —— ⚠ **目录名不是 sha ＋ 抄得旧 ≠ 抄的是禁形 ＋ 合法豁免 ＋ 入口解析 ＋ 一跳可达 ＋ 两类挂死形状分开报**）；⚠ **§5.123 新增 `s5123` 层：12 点**（⚠ **「被判过的那份发布」与「实际发布出去的那棵」之间没有接缝** —— ⚠ **判据 = 发布清单接缝审计的合同测试** —— ⚠ **一层一个文件** —— ⚠ **清单唯一真源 ＋ 三桶对账 ＋ 入口覆盖 ＋ 问 git ＋ 出处证明 ＋ 不可判**）；⚠ **§5.124 新增 `s5124` 层：13 点**（⚠ **「仓里修好的那份」没到节点上** —— ⚠ **判据 = 节点 worker 副本漂移审计的合同测试** —— ⚠ **一层一个文件** —— ⚠ **域过滤 ＋ 下发映射 ＋ 按内容认机器 ＋ 不可判 ＋ 三态 ＋ 远端退出码**）；⚠ **§5.125 新增 `s5125` 层：14 点**（⚠ **「照这份清单发布」出来的那份能不能被加载** —— ⚠ **判据 = 发布清单闭包审计的合同测试** —— ⚠ **一层一个文件** —— ⚠ **清单唯一真源 ＋ 债台账唯一真源 ＋ 模块名 vs 路径 ＋ 兄弟导入 ＋ 隔离加载 ＋ 债交集**）；⚠ **§5.126 新增 `s5126` 层：15 点**（⚠ **「清单对得上」不等于「清单够」** —— ⚠ **判据 = 发布单元闭包审计的合同测试** —— ⚠ **一层一个文件** —— ⚠ **两份清单都读不许复制 ＋ 差集抓不到两边一致地缺 ＋ 按单元算闭包 ＋ 闭包口径复用 ＋ 认不出就不可判 ＋ docstring 不算引用 ＋ 缺口只许缩不许长**）；⚠ **§5.127 新增 `s5127` 层：13 点**（⚠ **「备份」存的是【哪棵树】** —— ⚠ **判据 = 备份与发布物对账的合同测试** —— ⚠ **一层一个文件** —— ⚠ **四方分桶 ＋ 桶名不许有歧义 ＋ 工作树前缀 ＋ 坏归档往后找 ＋ 按目录名取 release ＋ 回执自证 ＋ 不可判不许折成空**；⚠ **§5.128 新增 `s5128` 层：16 点**（⚠ **「备份覆盖了什么」** —— ⚠ **判据 = 备份机制覆盖面审计的合同测试** —— ⚠ **一层一个文件** —— ⚠ **AST 读白名单 ＋ 机制版本点名 ＋ 「存在却没备」vs「被跳过」 ＋ 静默少备 ＋ 回执不说覆盖度 ＋ 目录分隔符**；⚠ **§5.129 新增 `s5129` 层：15 点**（⚠ **「恢复演练」的记账方说的是不是真相** —— ⚠ **判据 = 恢复演练回执对账的合同测试** —— ⚠ **一层一个文件** —— ⚠ **同键名才谈矛盾 ＋ 硬编码两种形状 ＋ 按路径归组 ＋ 孤儿键 ＋ 跨机对账**）；⚠ **§5.130 新增 `s5130` 层：21 点**（⚠ **「模型常驻」的记账方说的是不是真相** —— ⚠ **判据 = 模型常驻记账方对账的合同测试** —— ⚠ **一层一个文件** —— ⚠ **面 ≠ 状态 ＋ 退出码是唯一的失败出口 ＋ 孤儿三问 ＋ 两侧 basename 归约 ＋ 两个面的模型集差**）;⚠ **§5.131 新增 `s5131` 层：24 点**（⚠ **「常驻族」的四面对账** —— ⚠ **判据 = 常驻族四面对账的合同测试**—— ⚠ **一层一个文件** —— ⚠ **两个面分开读 ＋ 代码根分裂与状态根共享 ＋ 替身点名 ＋ 落后数不出 ＋ 守卫只报不修**）);⚠ **§5.132 新增 `s5132` 层：25 点**（⚠ **「行动页」的覆盖面** —— ⚠ **判据 = 行动页覆盖面审计的合同测试** —— ⚠ **一层一个文件** —— ⚠ **引守卫那份实现 ＋ 覆盖面三分 ＋ 拿掉一条还绿吗 ＋ 对照组同批跑**）;⚠ **§5.133 新增 `s5133` 层：30 点**（⚠ **「章节锚点」的外部入口** —— ⚠ **判据 = 章节锚点审计的合同测试** —— ⚠ **一层一个文件** —— ⚠ **影子文档法 ＋ 三桶不许折 ＋ 入口文档不许定义号 ＋ 不可判不许折成 0**）；⚠ **§5.134 新增 `s5134` 层：28 点**（⚠ **「号归属台账」** —— ⚠ **判据 = 号归属台账的合同测试** —— ⚠ **一层一个文件** —— ⚠ **规模与危害分面 ＋ 七类不许折 ＋ 已证与待裁分开 ＋ 路径限定 ＋ 基名不唯一不许瞎猜**）；⚠ **§5.135 新增 `s5135` 层：27 点**（⚠ **「CI 作用域」** —— ⚠ 判据 = CI 作用域体检的合同测试 —— ⚠ **一层一个文件** —— ⚠ **三态不许折 ＋ 假树哨兵 ＋ 钉住形状要三条件 ＋ 不按旗标名过滤路径**）；⚠ **§5.136 新增 `s5136` 层：27 点**（⚠ **「CI 闸可达性」** —— ⚠ **判据 = CI 闸可达性的合同测试** —— ⚠ **一层一个文件** —— ⚠ **五个桶 ＋ 旗标两个口径 ＋ 「能不能红」与「这次红过吗」分开 ＋ 不可判不许折**）)））。基线判据集合必须先全绿；锚点必须精确命中（多锚点全替换）；变异后先确认语法有效；`CAUGHT` / `POINT_COUNT` / `INVALID` / `MISSED` 分开报；⚠ **§5.115：另加第五类 `CRASH`**（⚠ **只有崩溃、没有真断言失败 ⇒ 那是【假抓住】⇒ 不算抓住**—— ⚠ 原来只看退出码 ⇒ ⚠ 崩溃会被算成「抓住了」**）。§5.97 补修：无第三方目标文件时，`PROBE_MAP` 的目标必须作为默认变异路径传入工作函数，避免局部 `PROBE` 崩溃。**不接 CI**；目标源码演进时必须同步更新对应层锚点。
- Agent Cell / W1 验收线读数只读探针（**不写文件、不调用 verifier**）：
  - `python3 scripts/agent_cell_probe.py --mode all` —— 那几条读数到底是「**真的是 0**」还是「**读不到**」，＋ 读数产物新鲜度（`generated_at`），＋ 写方/读方路径与 verifier 的接线状态
  - `python3 scripts/agent_cell_probe.py --mode liveness` —— **「真在跑的 agent cell」到底是几个**：判据只看**写方**（由 `projects/omo/src/omo/resident/cell_state.py` 的 `ROOT=parents[N]` 推导，即 `projects/omo/.omo/state/agent-cell`）的 `cell_states.json` 并**剔掉冒烟**；**读方那个 cell 是 `agent-cell-smoke-*` 冒烟产物 —— 看着有东西、实际是 0**；**写方文件不存在 ⇒ 不可判，空对象 ⇒ 真 0**（两者严格分开）；另对账写方旁证（`memory-network/published.jsonl`）与主账是否一致
  - ⚠ **liveness 段只报告、不加退出码**（遵守「不再加门禁」）—— 是否升级成门禁待用户拍板
  - `--fail-on-stale` 读数过期退出码 2 / `--fail-on-unreadable` 存在「被当成 0 的读不到」退出码 3（CI 用）
  - `--fail-on-path-divergence` **状态目录分叉**退出码 5 —— 运行时（`projects/omo/src/omo/resident/cell_state.py` 的 `ROOT=parents[N]`）与采集器读的不是同一个目录；探针**从源码推导**写方路径，不写死
  - `--fail-on-declaration-drift` 时本机专属声明漂移即退出码 6
  - **登记**（可机检）：合同测试 **57 项** · 变异 **36/36 全被抓住** · 退出码 2 / 3 / 5 / 6
- 知识策展候选集只读探针（**不写文件、不读文件内容**，只看路径与 mtime）：
  - `python3 scripts/curation_candidates_probe.py` —— W1 ①「选取规则」的实测：按 mtime 窗口（7/14/30 天）× 类型限制（docx/pdf/md）算出**每个域**的候选数；**单位域与家庭域默认排除**
  - 域与 data_class 判定**复用** `scripts/memory_layer_probe.py`，域注册表 `L4-DOMAIN-REGISTRY.yaml` 是唯一 SSOT
  - **来源分层**（依据域内权威模型 `~/Documents/@公共/_control/DOMAIN-META-MODEL.md` §3）：每条候选标出是「管道自己的产物」还是「真正的待策展资料」
    - 实测：纳入集近 14 天 108 条候选**自指 100%、文档燃料 0** —— 只按时间窗选会**让主环自转**
    - `--exclude-layers control,facts,knowledge,transient,deliverable` 排除自指层；`--fail-on-self-reference` 退出码 3（自指率超阈值）；`--fail-on-no-fuel` 退出码 4（有候选但文档燃料 = 0）
  - `--max-per-domain N` 输出候选清单（路径 + mtime + 大小 + 来源层）；`--fail-on-unit-exposure` 检出单位域候选即退出码 2（CI 用）
  - ⚠⚠⚠ **读数自带判定**（§5.63）：`verdict` / `verdict_conditions` / `verdict_notes` —— **无条件计算**（不依赖 `--fail-on-*`）⇒ **退出码行为一字不变**
    - ⚠ **`UNIT_EXPOSURE` 是「事实」不是「失败」** —— 源码里它在 `unit-restricted` 分支追加，而那些候选**同时被计入 `excluded_unit_by_window`** ⇒ **边界守住了**（压根没进候选集）⇒ 它进 `verdict_notes`，**不进** `verdict`
    - ⚠ **`--fail-on-unit-exposure` 的退出码 2 仍在**（那是**审计红线**，口径比判定更严）
  - **登记**（可机检）：合同测试 **58 项**（⚠ §5.63：39 → **45**；⚠ **§5.114：45 → 58**，新增「**有界外部读 ＋ 不可判不许折成 0**」**13 项** —— ⚠ **含 FIFO 夹具** ⇒ ⇒ **CI 上能复现 MBP 那个「`open()` 永不返回」**） · **变异 5/5 全被抓住**（§5.53 层 U1–U5） ＋ **§5.63 层 V105–V108 4/4** ＋ **§5.114 层 `s5113` 10/10**（⚠ **「不可判不许折成 0」**） · 退出码 2 / 3 / 4 / **5**（⚠ **5 = 本层不可判**，⚠ **优先于一切 `--fail-on-*`**）
- kems 蒸馏链只读探针（**不写文件、不跑 kems 脚本、不读域内原始资料内容**）：  - `python3 scripts/kems_pipeline_probe.py` —— W1 ② 的实测：每域实例数（读 `~/.kems-pilot/domains/<域>/instances.yaml`）、管道状态快照年龄（`asof`）、域控制面年龄 —— **三者分开报，「停更」≠「从来没有」**
  - 蒸馏输入可见（`_control/*` 控制面为主 ＋ 少量 `_knowledge/` 原始件）→ ① 与 ② 之间缺「人工整理」这一步
  - `--fail-on-stale` 快照过期退出码 2 / `--fail-on-gate-alert` 门禁告警退出码 3 / `--fail-on-stale-control` 控制面停更退出码 4（CI 用）；`--fail-on-declaration-drift` 时本机专属声明漂移即退出码 5
  - ⚠⚠⚠ **读数自带判定**（§5.63）：`verdict` / `verdict_conditions` / `verdict_detail` —— **无条件计算**（不依赖 `--fail-on-*`）⇒ **退出码行为一字不变**
    - ⚠ **`NO_STATUS` 是「读不到」不是「没问题」** —— 状态快照**不存在**时 `pipeline_status_age_days` 是 `None` ⇒ `pipeline_status_stale` 本来就是 `False` ⇒ **光看 stale 会把「读不到」当成「没异常」** ⇒ 必须显式报
  - **登记**（可机检）：合同测试 **49 项**（⚠ §5.63：40 → **47**；⚠ **§5.108：47 → 49**，新增「**脚本不算 evidence 产物**」＋「**但它必须被看见**」**2 项** —— ⚠ **实测的假红：`evidence/` 里那个 `kems-s8-coldstart.py` 让读数差 1**） · **变异 5/5 全被抓住**（§5.53 层 K1–K5） ＋ **§5.63 层 V109–V114 6/6** · 退出码 2 / 3 / 4 / 5
- 卡片记录只读探针（**不写文件、不跑 `cards migrate`、只读 frontmatter 不读正文**）：
  - `python3 scripts/card_records_probe.py` —— **A3 主环（周回顾）的燃料**读数：可见卡片数 ＋ 唯一 id ＋ status 分布 ＋ 最新 mtime，**＋ 与 SSOT 库（`~/Workspace/data/cards/cards.db`）是否一致**
  - 实测：可见 **408** 张（唯一 id **392**，**7 个 id 重复 ＝ 16 张重复副本**）、最新 mtime 停在 **2026-09-17**、SSOT 只有 **2** 行 → **392 张孤儿记录**（卡片头自报 SSOT 在库里，但已不在）
  - ⚠ **只读连接必须 WAL 感知**（§5.46）：原来这里**无条件**用 `mode=ro&immutable=1` —— 而 `immutable=1` **看不见 `-wal` 里尚未 checkpoint 的行** ⇒ 读的是**过期镜像** ⇒ **假读数**（预演脚本 `scripts/rehearse_card_migration.py` 早就踩过并写下了规则，这里没跟上 ⇒ **同一个坑在两个文件里各埋一次**）⇒ 现在**先试 `mode=ro`（WAL 感知）**，**只有 `-wal` 确实为空时**才允许退回 `immutable` —— **宁可报错，也不要给出假读数**；仍然绝不写库、也不生成 `-wal`/`-shm`
  - `--fail-on-ssot-divergence` 退出码 2（可见记录与 SSOT 不一致）/ `--fail-on-stale` 退出码 3（超过阈值天数没有新增）
  - `--fail-on-no-scheduler` 退出码 4（**产出链两侧都没有 cron/launchd 条目** —— 实测：发布侧与创建侧**都没有**调度，卡片不会自己更新）；并检查**代码声明的 SSOT 路径**与审计工具的候选路径是否一致（实测**不一致** → 卡片审计从未跑成过）
  - `--crontab-file` / `--agents-dir` 可注入调度表（复核备份与门禁测试用）
  - **周回顾批次**（`review_batch` 段）：`status ∈ {active,in_progress}` → 类型范围 → 剔除 `DEBT-ENFORCE-*` → **两级去重**（确定同项＝归一化标题全同；疑似同项＝公共子串 ≥6 字且覆盖率 ≥50% 且非纯数字，**只报告不合并**）
    - **默认口径 = B**（`debts+tasks+deliverys+habits`，§5.33 拍板 2026-10-23、随回灌落地 2026-10-27）：状态集合内 **15** 张 → B 口径 **12 张 → 合并后约 7 件事**；旧 A 口径（无 habits）10 张 → 6 件事；全类型 C 口径 15 张 → 10 件事（**口径不同数字不同**；`--review-types` 可查任意口径）
    - ⚠ **卡片类型有两个互不认账的字段**：目录名**复数**（`tasks`/`debts`）vs frontmatter `type` **单数**（`task`/`debt`），且 `_manual/` 是**来源标记不是类型**（实测住着 4 张 `type: task` 的卡）→ 探针按 `resolve_type()` 判定：**目录优先、`_manual` 回落到 frontmatter**；只按一个字段过滤会**丢卡或得到假 0**
    - `--review-statuses` / `--review-types`（`all`＝不限）/ `--dedup-min-chars` / `--dedup-min-coverage` 可调；`--fail-on-empty-review` 退出码 5（**读不到**与**真的是 0 件事**分开报错，两者都判红）
  - **回执链**（`receipt_chain` 段，**只读源码文本，不执行被扫的脚本**）：W1 验收线要「一条可机读回执」，载体是 SSOT 的 `card_history` 表（`old_status→new_status` ＋ `changed_at` ＋ `changed_by` ＋ `note`）。这条链**四处都要通** —— **写**（改状态要不要记回执）／**存**（表里有没有行）／**读**（有没有生产代码读）／**辨**（能不能分清人裁决与自动）
    - 实测：**6 个生产写方里 4 个绕过回执**（`mof-enforce.py:266` / `mof-audit.py:173` / `audit_unified.py:239` / `opc-product-pipeline.py:40` 全是裸 `INSERT INTO cards`）；`card_history` **0 行**；读方 5 处里 1 处是**死读方**（审计工具找不到库）；`changed_by` **从未被写入**（`_record_history` 的 INSERT 只写 5 列）
    - ⚠ **`card_history` 0 行 ≠「还没裁决过」**，而是「**写方绕过了它**」—— 两者读数上长得一样，**必须同时查写方**
    - ⚠⚠ **「回执」不是一个数，是三个**（§5.46）：回灌器（`omo_cards_migrate.py:96`）写的是 **note = `imported from v1`** 的**导入行** —— 那是**一次性的迁移痕迹**，**不是「一次裁决产生一条回执」** ⇒ 回灌 392 张卡后 `card_history` 有 **392** 行，若只报「行数 = 392」⇒ 读起来像「**有 392 次裁决回执**」而实际是**一次都没有** ⇒ **假绿** ⇒ 现在拆成**总行数 / 导入行 / 真正的裁决回执**，并另报**署了名的**（`changed_by` 非空）—— **没有署名的回执证明不了是人裁决的**；**note 分布也一并报**，让迁移器改标记这件事看得见
    - ⚠ **源码找不到 ≠ 库读不到**（§5.46）：源码扫描找不到根时**早退**曾把**库侧读数一起丢掉** ⇒ 明明读到 1 行却报「不可判」⇒ **假阴性**（读数比事实更保守 ⇒ **会淹没真问题**）⇒ 现在库侧读数**与源码扫描是两条独立的路**
    - `--fail-on-broken-receipt` 退出码 6（有写方绕过回执 → 判红）；只扫生产代码（跳过 `tests/` 与 `test_*.py`）；**扫不到源码时 `changed_by_written` 保持 `None`（「读不到」≠「真的没写」）
  - **裁决链燃料对账**（`adjudication_fuel` 段，**只读源码文本 + 只读库**）：**周回顾选出来的那批卡，裁决写方看得见几张？**
    - ⚠ **两边读的不是同一份卡**：周回顾批次与 `cockpit cards` 读 **md 视图**（`~/Documents/@驾驶舱/CARDS/`），而**唯一能改卡片状态的** `omo_cards update` 读 **SQLite SSOT**（`~/Workspace/data/cards/cards.db`）
    - 写方库路径**从源码推导**（`omo_cards.py` 的 `DB_PATH = Path(__file__).resolve().parents[N] / …`），**不写死**；推导不出来 ⇒ **不可判**。写方对「不在库里的卡」的行为也**从源码文本判定**（`REJECT_UNKNOWN`），**不执行它**
    - **四态严格分开**：`UNRESOLVABLE`（读不到 ⇒ 不可判，≠ 不可达）· `NO_FUEL`（批次 **0 张卡** ＝ 已知的 0）· `UNREACHABLE`（有卡但写方一张也看不到）· `REACHABLE`（同时报覆盖率）
    - 实测：周回顾 **10** 张卡 vs 写方库 **2** 张 ⇒ 判定 **`UNREACHABLE`**（可见 **0** / 不可见 **10**，覆盖率 **0.0**）⇒ **裁决这一步现在必然失败**（`Card not found` ⇒ 返回 1）
    - ⚠ **只报告、不加退出码**（遵守「不再加门禁」）
  - ⚠ **「回灌影响面」段**（§5.34）：**点头之前先算清「点头之后会发生什么」** —— **只读**（源码文本 ＋ 只读扫卡 ＋ 只读读库），**绝不执行回灌**（写 SSOT 要用户点头）。判据**全部从 `omo_cards_migrate.py` 的源码推导**：跳过分支 · 冲突键 · INSERT 的**列/值对位** · 每列默认值 · 回执那行的 note。⚠ **口径跟着被检查的代码走** —— 回灌器走 `rglob('*.md')`，而 `scan_cards` 走**类型目录** ⇒ 两个「卡数」不是同一个口径。⚠ **before/after 必须成对报** —— 单报「回灌后可达 100%」是**恒真**的（恒等式不是读数）
  - **登记**（可机检）：合同测试 **158 项**（⚠ **§5.114：150 → 158**，新增「**崩 ⇒ 不可判** ＋「**不可判不许顺着别的层折成 0**」**8 项** —— ⚠ **含 FIFO 夹具**） · 变异 **75/75 全被抓住**（另加 §5.46 层 **V27–V31 5/5** ＋ **§5.114 层 `s5113` 10/10**） · 退出码 2 / 3 / 4 / 5 / 6 / 7 / **8**（⚠ **8 = 卡片层不可判**，⚠ **opt-in 闸**）
- 方案自审只读探针（**不写文件、不跑测试、只读文档与源码文本**）：
  - `python3 scripts/plan_coverage_probe.py` —— 把「**声明与执行之间的缝隙**」这条规律用在**方案自身**：`AGENTS.md` 的登记条目与实物对账（探针在不在、合同测试项数对不对、退出码源码里有没有），外加 §4 十个角度的**探针覆盖缺口**（哪些角度只有文字声明、没有机器可判的读数）
  - ⚠ **「规则登记体检」段**（§5.112）：⚠ **规则号不只要【唯一】，还要【只说一句话】** —— ⚠ **§5.103 只数「定义点」（规则号独占一行）⇒ ⇒ 它看不见「节内那一句」** ⇒ ⇒ ⚠ **三条判据**：① **同号两说**（一个号 ⇒ 标题逐字不一致）② **悬挂引用**（号被引用、却【没有任何带标题的出现】⇒ 「按号找节」找不到）③ **缺前缀**（号被陈述了、却没写「推广规则」前缀 ⇒ 体检器看不见它）⇒ ⇒ ⚠ **只产读数、不判红**（⚠ **遵守「不再加门禁」**）
  - ⚠ **「外来章节号」段**（§5.116）：⚠⚠⚥ **「同名」不等于「同一个东西」** —— ⚠ **本文档引用【别的文档】的章节号时，必须说清那是谁的号**（⚠ **写法 =「来源名 §号」**）⇒ ⇒ ⚠ **实测（改前）：全文 2650 处 `§` 引用里 18 处是【本文档没有的号】，其中 14 处没带来源标注**（⚠ **Studio 族 11 处 ＋ `DOMAIN-META-MODEL.md` 1 处 ＋ 两处散文**）⇒ ⇒ ✅ **改后未标注数 = 0**。三条判据：① **号必须是【本文档没有的】**（⚠ 否则它本来就属于本文档）② **前面必须【紧邻】一个登记过的来源名**（⚠ **中间不许夹汉字** ⇒ ⚠ **夹了 ⇒ 那是「另一句话里的另一个号」**）③ **来源名与号之间的间隔 ≤ 30 字符**（⚠ **否则那个来源名配到的其实是【另一句】的号**）。⚠ **反引号里的 `§N` 是字面量**（⚠ 夹具里的假号）⇒ ⇒ **不算引用**（⚠ **抹的时候只许抹【号本身】** —— ⚠ **来源名可能就在反引号里** ⇒ 抹整段 ⇒ 假红）。⚠ **只产读数、不判红**（⚠ 遵守「不再加门禁」）⇒ ⇒ ⚠ **CI 上的真闸是 `ForeignSectionRefTests` 的真仓断言**
  - ⚠ **「小节号与指向」段**（§5.117）：⚠⚠⚥ **债台账里的每个数，都要能被机器复现** —— ⚠ **「小节序号重复」有三个口径**（⚠ **A 真重复**（逐字相同）· ⚠ **B 槽位复用**（同层同圈号：本体 ＋ 续号）· ⚠ **C 同号再现**（含更深一层的子项））⇒ ⇒ ⚠ **而「5 节残留 · 仍未修」那句话混了 A 与 B、且在 #172 那波修掉 2 节后没人回头改** ⇒ ⇒ ⚠ **危害则单独验**：⚠ **全文的指向逐条核过 ⇒ 落空 0 · 歧义 0** ⇒ ⇒ ✅ **⇒ 债已关（理由是【核对过】，不是【改号】）**。⚠ **判据的关键口径：层级就是判据**（⚠ **同层同圈号 = 槽位被复用** · ⚠ **更深一层 = 子项**（合法）· ⚠ **⚠ 形态判不了 `-N` 是子项还是续段 ⇒ 层级才能判**）⚠ **两条防假红**：⚠ **举例（反引号 / 「」 / 『』 / “”）不是指向** · ⚠ **裸号按本节解析 ⇒ 跨节指向必须写出节号** · ⚠ **本节没有带圈号的小节 ⇒ 不可判 ⇒ 不报**。⚠ **只产读数、不判红** ⇒ ⇒ ⚠ **CI 上的真闸是 `SubsectionIntegrityTests` 的真仓断言**
  - 归属规则：**顶层 bullet 块**（块内第一个探针脚本路径）—— 散文里按「最近提及」归属不可靠（策展条目**复用**了记忆层探针，会把退出码记错）
  - ⚠ **「§0.1 一页底片」段**（§5.29）：§0.1 是**唯一会被人整页读**的方案内容 —— 它落后了没人会发现。三条判据：① **探针数声明 == 实物**（只扫「当前口径区」＝ §0.1 / §7 / §10；**§5.x 是过程记录，不算漂移**）② **角度齐备** ③ **每行追得到属于它自己的 §5.x**（§4.5 的行引用 §5.27 ⇒ **角度串味**；归属锚定**小节标题**，不是正文提及）
  - ⚠ **「§2/§6 假设层与 bet 层」段**（§5.31）：**当前口径区不止一个** —— §2 的**工作假设**与 §6 的**验收判据**同样会腐（实测 A2 已被推翻、B2 的输入数字全过期、9 条追不到出处）。两条判据：① **每个 A#/B# 条目必须引用至少一个 §5.x** ② **「角度个数」的声明必须一致**（**从 §4 标题推导，不写死**）。⚠ **只扫标题行与表格行 —— 散文不参与核对**（那里常是历史叙述）；⚠ **§5.x 是过程记录，不参与核对**
  - ⚠ **「§9 行动页一致性」段**（§5.32）：§9 是**用户唯一会照着做的入口** —— 它落后了，你要做的事**根本不会出现在你面前**（实测漏了 5 个待办，其中 3 个是要用户拍板的）。四条判据：① **漏项**（「**方案产生且未完成**」的待办必须能从 §9 到达；「方案产生」= 该条目**正文引用了本方案文档**，**从文档推导、不写死编号**）② **幽灵**（§9 引用的编号必须在 `tasks/USER-ACTIONS.md` 里真实存在）③ **角度个数**（§9 刷新说明块里声明的「N 角度」== §4 的实际角度数）④ **条数自洽**（§9 标题声明的「N 件事」== §9 实际列出的条数）。⚠ **声明缺失也判红**（删一句就能让检查空转 ＝ 静默的洞）；⚠ **「已完成仍在列」只报告不判红**（用户每勾一个盒子就让 CI 变红 ＝ 制造噪声）；⚠ **读不到 `tasks/USER-ACTIONS.md` ⇒ 不可判**，不拿空当「没漏项」；⚠ **裸编号只在声明行取**（`9b` 没写 `#`；散文里的「12 张 → 7 件事」「73–75 °C」不是编号）
  - ⚠ **「§7 度量表 / §8 负向清单」段**（§5.35）：**当前口径区最后两块** —— §0.1（§5.29）· §2/§6（§5.31）· §9（§5.32）都接了机检，**§7 度量表**与**§8 负向清单**此前还是纯手写（实测 §7 有**一行挤了三个指标**（列数 17 ≠ 5）· §8 有 **13/17 行追不到出处**）。十条判据：① **§7 每行列数 == 表头列数** ② **指标名唯一** ③ **方向非空且含 ↑/↓/—** ④ **出处可达**（来源列的探针 / 章节 / 文档必须**真实存在**）⑤ **§7 声明的行数 == 实际行数** ⑥ **负向指标五词齐备**（文档 / ADR / 台账 / bet / 治理表格）⑦ **§8 每行有出处** ⑧ **「不做」列是否定句** ⑨ **§7 的每个负向指标词都要在 §8 有对应禁止条款** ⑩ **掉出表格的行**（行首 `|` 丢了 ⇒ markdown 在那里截断表格 ⇒ 表格少了一半）。
  - ⚠ **本段刻意不查「数字对不对」** —— 那要拿探针实测值来比，而 CI runner 上那些读数**必然不同**（路径 / 主机 / 环境都不一样）⇒ 那是**恒红**，不是检查 ⇒ 只查**结构与出处**（推广规则第三十四版）。⚠ **「上轮实测」这类诚实声明只报告不判红**；⚠ **「锚点坏了」≠「没有出处」**（两桶分开）。
  - ⚠ **「USER-ACTIONS 清单自身」段**（§5.36）：§9 段只把这张清单当**被引用方** —— 清单自己的毛病没人管。实测抓到**两个条目被整段复制成重复**（PR #69 追加 §5.34 实测时插了完整副本，而不是往已有条目里追加）⇒ **用户勾掉一条、另一条还挂着 ⇒ 那件事永远清不掉**。四条判据：① **编号唯一** ② **条目有内容**（⚠ 不能拿闭合的 `**` 判边界 —— 标题里本身可能带 `**…**`）③ **`#N` 交叉引用必须存在** ④ **本仓路径必须存在**（⚠ **只查本仓自有前缀** `tasks/` `scripts/` `config/` `tests/`；**跨仓**（`projects/` `bin/`）与**远端绝对路径**（如 opt/lb-worker 这类）机器判定不了 ⇒ 不纳入核对范围）。
  - ⚠ **「§0.1 ↔ §9 三件事收敛」段**（§5.38）：§0.1（**底片**，给人整页读）与 §9（**行动页**，给人照着做）都自称「三件事」，却**从来没有对过账** ⇒ 改了一页，另一页照样「看着完整」，而**没有一处会变红**。五条判据：① **§0.1 必须声明收敛成几件事**（⚠ **三处**声明都要查：散文行 / 收敛标题 / 收敛表标题 —— **只查第一处 ⇒ 改声明反而测不出来**，本轮实测踩过）② **§0.1 收敛表的行数 == 声明的件数** ③ **两边的编号序列一致**（①②③ 一一对应、顺序相同）④ **bet 对账**（§0.1 每一行承诺的 bet，§9 对应的条目里必须都提到）⑤ **§9 第 1 项必须引用 §0.1**（否则两页之间没有连线）。
  - ⚠ **本段的判据由「**谁声称了收敛**」驱动** —— 两侧都没声称 ⇒ **`NOT_APPLICABLE`（不判红）**；一侧有、一页无 ⇒ 由「编号序列对不上」判红。⚠ **只查结构，不查数字对不对**（同 §5.35 的边界）；⚠ **散文不参与核对**（§0.1 侧只看表行、§9 侧只看结构化 bullet）；⚠ **条目的「块」到下一个同级 bullet 为止**（后面那条 bullet 提到某个 bet，**不能**替前一条圆场）。
  - ⚠ **「撤回登记 vs 当前口径区」段**（§5.80 审计逼出来的一条）：⚠⚠⚠⚠⚠ **同一份文档内部自相矛盾，而没有任何机器检查发现它** —— 本波第一版在 §5.80 写下了一个**错的结论**、随后**自己订正**了 ⇒ ⇒ **但 §9 行动页 ＋ §10 ＋ §11 仍在逐字断言那个错结论** ⇒ ⇒ ⚠ **人眼只审一处 ⇒ 另一处照抄 ⇒ 分叉**。判据：① §5.x 里用 `<!-- retracted: 关键词 -->` **显式登记**撤回 ⇒ ⇒ ② 扫 **§0.1 / §9 / §10 / §11**（**当前口径区**）里**是否还出现那个关键词** ⇒ ⇒ ③ 出现 ⇒ **判红**。⚠⚠⚠ **只扫当前口径区，不扫 §5.x**（§5.x 是**过程记录** ⇒ 撤回的那句话**留在那里是对的** ⇒ 扫它必然误报）；⚠ **§11 是最后一节** ⇒ 它的区间要**到文件末尾**（不能假设有 §12）；⚠ **机制刻意做成显式登记**，不靠启发式猜。⚠⚠⚠⚠⚠ **§5.82：§0.1 也纳入**（那一页最容易被 §9/§10/§11 照抄）⇒ ⇒ ⚠ **并且把「扫到哪几个区」分成了三种情况，不许混**：**起点找不到 ⇒ 这一节不存在（不是矛盾，不判红）** · **起点在、终点不在 ⇒ 这一节【切不干净】（切出来的是别的内容）⇒ ⇒ 判【不可判】，不许报「没有残留」** · **起终点都在 ⇒ 才算被完整扫过** ⇒ ⇒ ⚠ **「没扫过却说自己扫过了」＝假绿**。 ⚠⚠⚠⚠⚠⚠ **§5.82 补测：登记必须【独占一行】** —— ⚠ **行内出现的那一律是散文/示例，不算登记**（⚠ **本波实测**：文档里讲解登记语法的那一行被自己当成了登记 ⇒ **空关键词 ⇒ 关键词是一个空格 ⇒ 一个空格匹配整个文档 ⇒ 假红 ⇒ 护栏 exit 2**）⇒ ⇒ ⚠ **而【独占一行却关键词为空】⇒ 写错了 ⇒ 报出来 ⇒ 不可判**（不许静默）。
  - ⚠ **「§0.1 一页底片的体量上限」段**（§5.81 逼出来的一条）：⚠⚠⚠⚠⚠ **「一页底片」早就不是一页了，而没有任何机器检查发现它** —— §0.1 是**给「还没完全想清楚」的读者整页读**的那一页 ⇒ ⇒ **它一旦长到几千字，就没有读者了**；⚠ **而它是被「就地追加」长大的**（每一波都把自己的**订正史**塞进 §0.1 的同一个表格单元 ⇒ ⇒ 线性增长 ⇒ ⇒ **§5.x 的过程记录跑进了「当前口径区」** ⇒ ⇒ **口径分层被绕过**）⇒ ⇒ ⚠ **实测：读数列合计 11,066 字符**（模型那一行独占 **5,460 / 19 个分句**）⇒ ⇒ ✅ **现在每行读数列 ≤ 420 字符，超了 ⇒ 判红**（进 `summary` / 进 `render` / 进**退出码 2 的那一行摘要** ⇒ **判红要看得见原因**）⇒ ⇒ ⚠ **只量「读数列」**（判定列是结论，本来就该长）⇒ ⇒ ⚠ **量的时候必须取【第一个竖线之前】的部分**（取最后一个之后 ⇒ 量到的是判定列 ⇒ **假绿**）⇒ ⇒ ✅ **另有一条合同测试盯住方案自己**（不许悄悄长回去）⇒ ⇒ ⚠ **压缩是去重不是丢信息**（细节回 §5.x；**判定列不许跟着压缩**）。
  - ⚠ **「§7 重跑锚点」段**（§5.83 逼出来的一条）：⚠⚠⚠⚠⚥⚠⚠ **§7 那张表有 28 行「现在」的格子 —— 其中 24 行说不出自己是哪天量的** ⇒ ⇒ ⚠ **而 §0.1 的十行每行都带 `measured_from`** ⇒ ⇒ **同一份文档里两页纪律不一样** ⇒ ⇒ ⚠ **那些格子会悄悄腐**（不是「已经腐了」，是**没人知道它什么时候会腐**）⇒ ⇒ ✅ **所以 §7 加一列「重跑锚点」，逐行写一档**：**已接**（已接上〔机检〕声明）· **可接**（有探针能读、尚未接线）· **不可接**（接不了，**必须写原因**）⇒ ⇒ ⚠⚠⚠ **「不可接」也必须写出来 —— 没有理由的「不可接」＝藏起来** ⇒ ⇒ ✅ **于是「隐形腐格子」被点名**。**五条违规全部判红**：① **标签坏了** ② **「已接」却没有〔机检〕声明** ③ ⚠ **缺 `measured_from`（三档都要** —— ⚠ **「可不能核对」与「哪天量的」是两个维度**）④ **「不可接」没写原因**（⚠ **时刻不算理由** —— ⚠ **长度判据会被凑数蒙过去**）⑤ **「不可接」却有〔机检〕声明（自相矛盾）**⇒ ⇒ ⚠ **表里没有这一列 ⇒ 不逐行判**（缺口不判红）⇒ ⇒ ⚠ **「真方案必须有这一列」由真实仓那条测试钉住**（不许悄悄把这一列删掉）⇒ ⇒ ✅ **覆盖率三数进 `summary` / 进 `render` / 进退出码 2 的那一行摘要**（判红要看得见原因）。
  - `--fail-on-plan-drift` 退出码 2（缺引用 / 未登记探针 / 项数对不上 / 退出码对不上 / **说多了** / **底片漂移**（含**太长的行**） / **假设层漂移** / **行动页漂移** / **§7·§8 漂移** / **清单自身漂移** / **收敛漂移** / **撤回残留** / **§7 重跑锚点漂移**）

  - ⚠ **「门禁面」段**（§5.118）：⚠⚠⚥ **绿灯的边界必须被写下来，也必须被机检** —— ⚠ **13 个探针的源码里共有 41 个唯一门禁面**（⚠ **11 个探针有面** · ⚠ **探针 × `--fail-on-*` 旗标**）⇒ ⇒ ⚠ **49 个调用组合**（⚠ **多出的 8 个是 `--mode` 变体 ⇒ 变体不是新面**）⇒ ⇒ ⚠ **⇒ 而日常巡检跑的是 `[探针, --json]` ⇒ ⇒ 41 个面一个都不被调用** ⇒ ⇒ ⚠ **⇒ 「漂 0」只覆盖【声明 vs 实测】那一层**⇒ ⇒ ⚠ **⇒ 而 14 个「两机都红」的面一直是静默的**。⚠ **两个数必须分开**（⚠ **唯一面 41** · ⚠ **调用组合 49**）—— ⚠ **混成一个就是 §5.102 那种「还没想清楚的债」**。⚠ **退出码不是「红不红」**：⚠ **exit 1 ＝ 探针自己没跑起来**（⚠ **探针的错**：⚠ MBP 的 kems 四个面全是 1）· ⚠ **exit 5 在 `curation_candidates` 里 ＝ 本层不可判**（⚠ **机器的错**）⇒ ⇒ ⚠ **⇒ 同一段代码里不同面用不同码；不同探针里同一个码也不同义** ⇒ ⇒ ⚠ **判红之前必须逐面对照**。⚠ **判据的两个口径**（⚠ **判「没被调用」必须用宽口径**）：⚠ **紧口径**（`called_flags`）只认进程启动函数的实参 ⇒ **确证被调用** · ⚠ **宽口径**（`wired_flags`）认源码里任何一个非 docstring 的旗标字面量 ⇒ **可能被调用**⇒ ⇒ ⚠ **宁可多报「可能被调用」，也不要把「调了」说成「没调」**（⚠ **假绿优先堵**）。⚠ **只产读数、不判红** ⇒ ⇒ ⚠ **CI 上的真闸是 `OptInFacesTests` 的真仓断言**
  - ⚠ **「逐处钉住」段**（§5.119）：⚠⚠⚥ **豁免必须逐处钉住，不能按文件整体放行** —— ⚠ **上一波把 `scripts/` 与 `tests/` 的 POSIX 陷阱形状归了零** ⇒ ⇒ ⚠ **⇒ 而 `ops/` 与 `services/` 被【显式豁免】（理由：改它要走发布链/部署链）** ⚠ **⇒ ⇒ ⚠ **那个豁免一直是一份【按文件的白名单】** ⇒ ⇒ ⚠ **⇒ 而白名单是最容易藏洞的地方**。⚠ **实测（2026-10-27）**：⚠ **判据眼里 = 4 个文件**；⚠ **实测 = 29 处**（⚠ **POSIX 陷阱 6 处 ＋ 无界等待 23 处**）⇒ ⇒ ⚠ **⇒ 那 23 处是【没登记的债】**（⚠ **判据在 `scripts/` 里把两种形状当同一件事，范围外却只数一种**）。⚠ **注入实测**：⚠ **往已登记文件里新增 1 处陷阱 ⇒ ⇒ 判据全绿** ⇒ ⇒ ⚠ **⇒ 洞①（假绿）**。⚠ **洞②**：⚠ **判据扫【工作树】而机器跑【release 快照】** ⇒ ⇒ ⚠ **快照里的陷阱不在任何仓内判据的视野内** （⚠ 实测本机快照 `be0d7cac5278` 的 `ops/studio/health.py` 行 31 有 1 处）⇒ ⇒ ⚠ **⇒ 而 `health.py` 在 `build-release.py` 的 `RELEASE_FILES` 里 ⇒ ⇒ 每一份 release 都带着它**。⚠ **洞③（本波新发现）**：⚠ **AST 判据看不见【字符串里嵌的】实现** ⇒ ⇒ ⚠ **⇒ `scripts/model_gateway_probe.py` 的远端脚本那份 `_run_bounded` 一直没人管形状**。⚠ **判据升级四条**：⚠ **① 债改成逐处登记（键 = 文件 · 函数名 · 形状 ⇒ 值 = 处数；⚠ 不用行号，⚠ 行号会漂）** ⚠ **② 两种形状都数** ⚠ **③ 发布清单也受管（清单从 `build-release.py` 直接读，⚠ 不复制一份）** ⚠ **④ 副本不许分叉（扫【文件里的】＋【字符串里嵌的】⇒ ⇒ 4 份副本全部被找到；两条安全不变量：到点就杀 ＋ 有界回收）**。⚠ **本波修掉 6 处 POSIX 陷阱里的 5 处**：⚠ `benchmark-native-route.py` 3 处（⚠ 走共享实现）⚠ ＋ `health.py` 1 处（⚠ 自带一份，⚠ 因为它在 release 里）⚠ ＋ `lb-worker/app.py` 1 处（⚠ 自带一份，⚠ 独立服务）⚠ ⇒ ⚠ **`fleet_native.py` 那 1 处不修**（⚠ 发布候选 manifest 带 `candidate_sha256` ⇒ ⇒ 改它破坏完整性声明）
  - **登记**（可机检）：合同测试 **335 项**（⚠ **§5.119：13 → 19**（⚠ **`tests/test_bounded_subprocess_contract.py` 那一支**，⚠ **不是本文件**），新增「**逐处钉住 ＋ 副本不许分叉**」**6 项**（⚠ **逐处登记对账** · ⚠ **两种形状都要登记** · ⚠ **发布清单不许带未登记的陷阱**· ⚠ **发布清单非空（判据自己必须有效）** · ⚠ **副本必须到点就杀 ＋ 有界回收** · ⚠ **副本一个都不能少**）；⚠ **§5.118：313 → 335**，新增「**绿灯的边界必须可见**」**22 项**（⚠ **面从源码推导** · ⚠ **docstring 提及不算面** · ⚠ **mode 变体不是新面** · ⚠ **非定义点的旗标不算面** · ⚠ **巡检器旗标从调用点推导** · ⚠ **宽口径能认 `argv.append` 形态** · ⚠ **读不到 ≠ 零个面** · ⚠ **真仓断言 = CI 上的真闸**）；⚠ **§5.117：294 → 313**，新增「**小节号三个口径 ＋ 指向能不能落地**」**19 项**（⚠ **真重复 0 · 槽位复用 5 处 / 3 节 · 指向落空 0 · 指向歧义 0** —— ⚠ **真仓断言 = CI 上的真闸**）；⚠ **§5.116：281 → 294**，新增「**外来章节号必须带来源标注**」**13 项**（⚠ **「同名」不等于「同一个东西」** —— ⚠ **本文档没有的号必须说清是谁的号** · ⚠ **反引号里的 `§N` 是字面量** · ⚠ **来源名与号之间不许夹汉字** · ⚠ **间隔上限 30 字符** · ⚠ **真仓断言 = CI 上的真闸**）；⚠ **§5.112：268 → 281**，新增「**规则登记体检**」**13 项**（⚠ **同号两说 · 悬挂引用 · 缺前缀**）；⚠ **§5.103：245 → 257**；⚠ **复位跟进：257 → 259**，新增「历史规则重定义显式豁免只报不红」＋「未登记规则重定义判漂移」**2 项**；⚠ **复位跟进 2：259 → 268**，新增「同父级小节号唯一」**9 项** —— 不同父子作用域不误报 · 同圈号同级判红 · 续节分型不误报 · 双圈号嵌套清单不判小节号 · 作用域报告可见 · 真仓零重复 —— ⚠ **上游 PR #167 的「章节号重号」守卫 3 项**（新增重号判红 · 已登记历史重复只报不红 · 唯一章节保持绿）＋ ⚠ **本波「编号唯一性」9 项**（⚠ **合成文本注入式** ＋ ⚠ **一条【真仓零重复】断言** ⇒ ⚠ **那才是 CI 上的真闸**）（⚠ **两份实现已并成【一份实现、两个出口】** —— ⚠ **上游的 `audit_section5_duplicates()` 改为委托本波的 `audit_structure()`** ⇒ ⇒ ⚠ **豁免表清零**（上游 PR #169 的决定）⇒ ⇒ ⚠ **上游那三条合同测试原样通过**）；⚠ **上游 PR #169：真实历史豁免清零，测试夹具改用 §5.900，不再依赖现行章节号**；⚠ §5.95：**241 → 245**，新增 `tests.<module>` 总数/类级子集/缺文件/漂移**4 项**；⚠ §5.92：**228 → 230**，新增「行动入口过期也判红」＋「干净行动页无已完成条目」＋「历史关闭引用不是行动入口」**3 项**；⚠ **§5.88：231 → 241**（新增「**§0.1 机检列**」**10 项**：真仓十行每行都有声明 · 声明值不在散文里判红 · 对照组不判红 · 缺口不判红但要报 · **420 上限把续行算进去** · 续行长度要报出来 · 报告要看得见逐行声明 · **summary 要报出那三个数** · **报告要看得见缺口** · **报告要看得见矛盾**）；⚠ **§5.95 合并重演后基线为 241**）；⚠ §5.87：**227 → 228**（⚠ **§5.86 写死的「四行不可接」在 §5.87 立刻过期 ⇒ ⇒ 改成【派生】＋【钉住本波结果】**）；⚠ §5.86：**220 → 227**，新增「**「不可接」的理由不许只是含糊词**」**7 项** —— ⚠ **「时变」两个字把四种完全不同的缺口混成了一个**（推广规则第二百四十五版）⇒ ⇒ ⚠ **判据是【整段等值】，不是包含**（⚠ **「不只因为『时变』—— 是【没有聚合角色】」这种行必须放过**）· 判红看得见原因（推广规则第二百一十四版）· 真实仓那四行不许有机检声明 · 四行的理由不许雷同）；⚠ §5.84：**214 → 220**，新增「**§7 ⑪ 声明路径的认领关系**」**6 项** —— ⚠ **有探针认领 ⇒ 通过** · ⚠ **谁都不认 ⇒ 判红** · ⚠ **认领表是自动发现的** · ⚠ **认领数要报出来** · ⚠ **报告里看得见**）；⚠ §5.80：**168 → 176**，新增「撤回登记 vs 当前口径区」**8 项**；⚠ **§5.80 补测：176 → 178**，新增「报告里的判定/条数必须是真的」＋「找不到当前口径区 ⇒ 不可判」**2 项**；⚠ **§5.81：178 → 185**，新增「§0.1 每行读数列 ≤ 420 字符」**7 项**；⚠ **§5.82：185 → 191**，新增「撤回检查的**扫区边界**」**6 项**（§0.1 残留判红 · §0.1 真的被扫 · **切不干净 ⇒ 不可判** · 区不存在 ≠ 矛盾 · 汇总要看得见扫了几区 · 报告要看得见扫了哪几区）；⚠ **§5.82 补测：191 → 193**，新增「报告要看得见**切不干净**／**这一节不存在**」**2 项**（⚠ **第一轮变异有 2 个 MISSED 就是因为这两条没人盯**）；⚠ **§5.82 补测 2：193 → 198**，新增「**撤回登记的语法本身**」**5 项**（⚠ **行内的标记不算登记** · ⚠ **空关键词 ⇒ 不可判** · 汇总要数得出来 · 报告要看得见 · 真登记照旧生效）；⚠ **§5.83：198 → 211**，新增「**§7 重跑锚点**」**13 项**（⚠ **12 项锚点判据** ＋ ⚠ **1 项真实仓钉住「真方案必须有这一列且每行都写了」**）；⚠ **§5.83 补测：211 → 214**，新增「**『已接』却说不出哪天量的 ⇒ 判红**」＋「**『不可接』也必须带 `measured_from`**」＋「**把时刻抄一遍不算『理由』**」**3 项**（⚠ **变异 A04 摘掉「已接」分支的时间戳检查时没人抓住 ⇒ 补上**；⚠ **而收紧契约时当场抓到本波自己造的一个假绿** —— **「不可接 · measured_from 2026-01-01」把理由的长度检查蒙过去了**）） · 变异 **108/108**（§5.58 层 **V76–V78 3/3** ＋ §5.59 层 **V79–V81 3/3** ＋ **§5.60 层 V87–V90 4/4**） ＋ **§5.80 撤回检查层 R01–R14 共 14/14** ＋ **§5.81 底片体量层 S01–S07 共 7/7** ＋ **§5.82 撤回检查层 R01–R28 共 28/28** ＋ **§5.83 重跑锚点层 A01–A14 共 14/14** ＋ **§5.86 层 S09–S13 共 5/5** ＋ **§5.88 层 S01–S13 共 13/13**（⚠ **机检列 1 · 矛盾判据 2 · 报告 5 · 续行 2 · 算力层接线 3**） ⇒ ⇒ 📌 **十八层合计 219 / 219**（⚠ **§5.101 新增 `s5101` 层 11 点 ＋ §5.103 新增 `s5103` 层 5 点 ＋ §5.104 新增 `s5104` 层 5 点**）（⚠ **⚠ 收尾复跑的第一轮【没全绿】—— 172 个点里 3 个没被抓住**⇒ ⇒ ⚠ **其中两处的根因是【§5.88 让同一路径有了两处声明 ⇒ 「撤一处」成了等价变异】**⇒ ⇒ ⚠ **修的是【尺子】不是【判据】⇒ ⇒ 详见 §5.88 ⑦**） · 退出码 2 / 3
  - ⚠ **§0.1 的第五项对账**（§5.59）——
    **角度行里不许出现不带窗口定义的「近 24h」** ⇒ 同行写了
    「日历窗 / 真滚动 / 滚动窗 / `rolling_24h` / `calendar_from` / 窗口起点」即算写清。
    ⚠ **出处**：§5.42 立了「**两层端到端成功率必须分开报**」并点名
    「**老标签「近 24h」指的其实是日历窗**」⇒ 可 §0.1 一直还在写老标签
    ⇒ 读者拿它跟 §7 的「真滚动窗」比 ⇒ **看着矛盾，其实口径不同**。
  - ⚠⚠⚠ **测一条新判据时，被测的那行必须只踩那一条判据**（§5.59）——
    实测（V81 第一轮）：那行**同时缺 `measured_from`** ⇒ 去掉 ⑤ 之后 ④ 仍然让它红
    ⇒ **它是用错误的原因通过的** ⇒ **等价变异** ⇒ 修夹具后才真的守住。
  - ⚠ **§0.1 的第四项对账**（§5.58）——
    **每个角度行都必须带 `measured_from <日期>`** ⇒ 少一行就判红。
    ⚠ **只写「measured_from」三个字而没有日期，等于没写**（变异 V76 专门钉这条）。
    ⇒ 实测依据（§5.55–§5.57）：同一行「入口层停更 31 天」在 mini 上成立、
    在 **MBP 上是活的**；「产出 8」是 mini 的、MBP 是 **391**；
    「默认可执行率」量的是 **MBP 的路由表** ⇒
    **不带测量时刻的读数 = 无法判断它是不是已经腐了**。
- **回灌预演脚本**（⚠ **不是探针**：它**会执行**被检查的代码 ⇒ **只在沙箱副本上跑**、
  **绝不碰生产 `cards.db`**、**不接 CI**）：
  - `python3 scripts/rehearse_card_migration.py` —— §5.37：**点头之前先在副本上真跑一遍**，
    把 §5.34 的**推导**变成**实测**（导入 392 张 · 覆盖既有 0 张 · `card_history` +392 行
    而 note 是常量 · ⚠ **392 张的 `updated_at` 全被写成导入时刻**（本机当时只有 1 个不同取值 ⇒
    **377 张**陈旧卡看起来是新的）· 6 个字段
    根本没落库 · `family` 11 / `personal` 2 会混进大脑 SSOT）
  - ⚠ **两道守卫**：① **目标守卫** —— 回灌器**实测**出来的 `DB_PATH` 必须就是副本路径
    （`DB_PATH` 由 `parents[4]` 推导 ⇒ **层级数错一位就会写到别处去**）
    ② **生产守卫** —— 跑完复查生产库的**行数 / `card_history` 行数 / `-wal` 字节数**逐项不变
  - ⚠⚠⚥ **§5.106（2026-10-26）订正其中一条口径**：假新鲜 ＝ **每张新卡的 `updated_at` 都晚于它自己的
    `created_at`**（⇒ `updated_at` 被写成了导入时刻）—— ⚠ **不是「`updated_at` 只有 1 个不同取值」**
    （⚠ **那条依赖「全部落在同一秒」这个运气**：392 张在一次事务里提交 ⇒ 本机当时成立，
    ⚠ **但慢机/CI 上跨秒 ⇒ 旧实现把证据 `created_before_import_stamp` 直接报成 0** ⇒ ⚠ **假绿出口**）
    ⇒ ✅ **已修**：`stamp` 取 `max` ⇒ 跨秒也能量出证据；口径写死为「证据恒在」）
  - ⚠ **三条口径写错就是量出假读数**：覆盖 ＝ **新导入的行** ∩ 既有行（**不是** `after ∩ before`，
    那恒等于既有行数）；假新鲜 ＝ **每张新卡的 `updated_at` 都晚于它自己的 `created_at`**（**不是**
    `updated_at == created_at`，那量的是「卡有多旧」）；丢字段 ＝ 那些列**根本不在表里**
    （**不是**「写了但清空」）
  - ⚠ **读生产库必须 WAL 感知**（§5.37 踩到的第四个真缺陷）：生产 `cards.db` 是 **WAL 模式**
    ⇒ `immutable=1` **看不见 `-wal` 里未 checkpoint 的行** ⇒ 那样**副本会少行**（预演量的是另一个库）、
    **守卫②会瞎**（报「没被动过」）⇒ 取副本与守卫复查都走 `mode=ro`；
    只有 `-wal` 确实为空时才退回 `immutable`（⚠ 唯一副作用：会**刷新** `cards.db-shm` 的 mtime，
    **`cards.db` 本体与任何行都不动**）
  - **登记**（可机检）：合同测试 **24 项** · 变异 **13/13** 抓住 · 不接 CI

- 家庭域只读探针（**不写文件、不执行被检查的脚本、不扫全网段、不打印任何响应正文**）：
  - `python3 scripts/home_domain_probe.py` —— §4.10 家庭域角度的**第一个读数**：**只问「接线」三面**，**不重复**知识面的读数（`kems_pipeline_probe` 已覆盖 `family` 域）—— ① `home-agent` 仓**在不在版本控制下** ② 交付状态报告**停更几天** ③ **HA 地址**代码与文档是不是同一个 ④ 本机**有没有调度**在跑家庭域 ⑤ `_knowledge` 占家庭域多少 ⑥ **设备还在不在**
  - ⚠ **四处「读不到」与「真的是 0」分开**：目录不存在 ⇒ **不可判**；存在但**没有 `.git`** ⇒ **真 0 个版本历史**；HA 源码读不到 ⇒ **不可判**；**设备不通但对照组通** ⇒ **设备真的离线**，**对照组也不通** ⇒ **本机不在家庭网段 ⇒ 不可判**（**读不到 ≠ 设备死**）
  - ⚠ **端点必须归位测**：本机跑着共享代理 ⇒ 探针**显式绕过代理**（等价 `curl --noproxy '*'`），否则**测到的是代理**（推广规则第十版）
  - ⚠ **判据锚定「HA 上下文」**（含该**端口**的行），**不是**「文档里所有私网 IP」—— 文档里本来就有网关/AP/NAS 的地址（推广规则第二十四版）
  - ⚠ **对照组从权威盘点报告推导**（`reports/HOME-INVENTORY-20261020.md` 里**标记为在线**的行），**不写死 IP**、**不做全网段扫描**
  - `--mode offline`（默认，**CI 跑这个**：不发任何网络请求）/ `--mode reachability` / `--mode all`；全部外部路径可注入（`--home-agent/--family-doc/--crontab-file/--launchd-dir/--inventory/--root/--port`）
  - `--fail-on-unwired` 退出码 2（家庭域**一条接线都没有**）—— ⚠ **本轮不接进 CI 门禁**（§4.9「不再加门禁」；且要等口径裁决）；`--fail-on-declaration-drift` 时本机专属声明漂移即退出码 3
  - **登记**（可机检）：合同测试 **48 项** · **变异 5/5 全被抓住**（§5.53 层 H1–H5） · 退出码 2 / 3
- bot 派工端只读探针（**不写文件、不派工单、不 SSH 进 bot**）：
  - `python3 scripts/bot_dispatch_probe.py` —— §4.5 集群（bot 池）角度的**第一个读数**：权威清单声明几台 bot、`scripts/daily_jobs.sh` 的派工目标里**有没有 bot**、派工器代码的**真实路径**（从 `~/Workspace` 源码推导，不写死）、以及**两份注册表**（`scripts/ops_engine/config/ops_config.json` ↔ `config/assets.json`）的连线强度
  - 实测（**必须在派工端宿主 MBP 上跑**）：bot 的 `GET /health` 自报 `worker_id` ＋ `GET /metrics` 的 `total/succeeded/failed/rejected` ⇒ **「派工端有没有送出过工单」成为可复跑读数**，不必 SSH 进 bot
  - ⚠ **四处「读不到」与「真的是 0」分开**：未测（`jobs_total=None`）≠ 工单数 0（`/metrics` 读到了、值就是 0）；`refused`（主机在、端口无服务）≠ 不可达；声明「未盘点」≠ 机器没装
  - ⚠ **判定不许假绿**：离线模式判 `OFFLINE_ONLY`、全 timeout 判 `NETWORK_UNREACHABLE`（**宿主选错** —— mini 不在 bot 网段上），**只有真读到且无漂移才判 `OK`**
  - **声明 vs 实测**分三态：`CONSISTENT` / `DRIFT`（声明「未盘点」实测在跑）/ `UNDECIDED`（声明「未盘点」＋ 端口关 ⇒ 分不清没装还是装了没起）；两处声明的 machine-id 也互相比对（**前缀相容不算矛盾**）
  - `--mode offline`（默认，**CI 跑这个**：GitHub runner 上没有 bot 网段，跑 fleet 是假红）/ `--mode fleet` ＋ `--ssh mbp` / `--probe-ssh`（追加只读 `/etc/machine-id`，**默认关**）
  - ⚠ **machine-id 探测必须用对 identity**（§5.39 实测订正）：单位实验网用 **`~/.ssh/id_ed25519_um870`**（**仅存 MBP**，用 `--identity` 指定）⇒ 不指定它 ⇒ ssh 拿**默认 key** ⇒ `Permission denied` ⇒ **看起来像「通道断了」，其实是测法问题**。⚠ 实测：换对 key 后 **5 台 machine-id 全部 READ**（且**声明侧 CSV 就在本仓** `local-brain-agent-handoff-v4/docs/04-ASSET-INVENTORY.csv`）⇒ **逐机身份对账从此可做实**
  - `--fail-on-registry-drift` 退出码 2（**声明自相矛盾**）／`--fail-on-worker-down` 退出码 7／`--fail-on-identity-mismatch` 退出码 8／`--fail-on-unwired-dispatch` 退出码 9；`--fail-on-declaration-drift` 时本机专属声明漂移即退出码 10
  - **矛盾判红、缺口不判红**：「逐机还没连线」是**已登记的缺口**（`config/assets.json` 自己写着「尚未确认」），进 `registry_gaps` 不进 `registry_drift`
  - ⚠ **第二层读数（§5.28）**：**协议客户端**（扫 `~/Workspace` 的 `.py/.sh/.js/.ts` 找讲 `lb-task` 的代码 —— **`.md` 不算客户端**；**「没扫到」报 `UNKNOWN` 不报 `NO_CLIENT`** ⇒ 不许假 0）＋ **身份（token）覆盖**（**只数 `.secrets/` 里的文件名与存在性，绝不读内容**；只算 `worker-token-*`；「要哪些 token」**从 `daily_jobs.sh` 源码推导**；三态 `PAIRED`/`MISSING`/`UNKNOWN` ＋ `NO_TOKEN_REQUIRED`）。⚠ **「找到了派工器代码」≠「派工端可用」**（`compute_mesh` 与 `lb-task` 不是同一个协议）
  - ⚠ **第三层读数（§5.40）：机器锚点三方对账** —— `config/machine-anchors.json`（**跨线、只读、不授予动作**）把「同一台机器的几种叫法」与**物理身份**钉在一起；探针核对**锚点 ↔ `config/assets.json` ↔ `ops_config.json`** 三方：域不一致 / machine-id 不一致 / 端点不一致 / `asset_ref` 反向指错 / 两台机器共用一个物理身份 / 锚点指向不存在的条目 ⇒ **矛盾判红**；某台机器没锚点 / 锚点没物理身份 / **未锚定清单没覆盖全表** ⇒ **缺口只报告**。⚠ **锚点表读不到 ⇒ 报一条「不可判」，不刷 N 条「没锚点」**
  - ⚠ **逐机连线只能走物理身份**：`config/assets.json` **禁止**存 IPv4（`fleet_observe.registry_errors`）⇒ 「按 IP 连线」与「同 IP 不同 hostname」**结构上不可达** ⇒ 那两条判据**已删**（不是新增门禁，是把不可达的口径换成可达的）⇒ 连线强度档位：`POOL_LEVEL_ONLY` → **`PER_MACHINE`**
  - ⚠⚠⚥⚠▣⚠▣ **§5.86：「闲置算力」那行的可复现折计数** —— ⚠ **口径 = 池里声明了、但没有任何派工目标点名的 bot 数**（纯本地：`scripts/ops_engine/config/ops_config.json` ＋ `scripts/daily_jobs.sh` ⇒ ⇒ **离线也能算**）⇒ ⇒ ⚠⚠⚥ **必须按【去重后的 IP 集合】算**（⚠ **同一个 bot 被两个目标点名时，按目标数算会多减**）⇒ ⇒ ✅ `summary.idle_declared_bots` ＋ `summary.targeted_declared_bots` ＋ 白名单 `bot_pool.idle_declared_bots`（⚠ **散文里的「load 0.00–0.16」是时变的 ⇒ 不作声明**）
  - **登记**（可机检）：合同测试 **131 项**（⚠ §5.86：**125 → 131**，新增「**闲置算力折计数**」**6 项** —— ⚠ **按【去重后的 IP 集合】算**（⚠ **一个 bot 被两个目标点名时按目标数算会多减**）· 折计数在 `summary` 里（⚠ **不许只存在于渲染出来的那行字里**）· 白名单认领它 · 报告里看得见 · **离线也能算**）· **变异 6/6 全被抓住**（§5.53 层 B1–B6） ＋ **§5.86 层 S06–S08 共 3/3** · 退出码 2 / 7 / 8 / 9 / 10
- 模型/网关层只读探针（**不写文件、不改配置、输出里只有 key 指纹没有明文**）：
  - `python3 scripts/model_gateway_probe.py` —— §4.1 模型角度的**第一个读数**：双网关清单（进程/端口/launchd/guard）、**key 指纹对账**、路由表（`~/.config/omlxc/config.toml` 的模型/落点/后端 ＋ **多落点模型**）、各推理端点的模型清单、**逐条落点存在性核对**、**端口归属（§5.41）**
  - ⚠⚠⚠ **模型层读数必须在「有路由表的那台机器」上取**（§5.57）——
    实测：**mini 不带 `--peer` 时整层 `UNDECIDED`**（`model_availability` / `model_ownership` /
    `placement_verification` 全是「读不到路由表」）；**MBP 上模型层全有**，
    但 `keys.verdict=UNDECIDED`（「没测对机 ⇒ 无法判定是否共用」）。
    ⇒ ⇒ **两机各有一半**：**mini 拿密钥侧**（keychain ＋ 进程 env 指纹）· **MBP 拿路由侧**。
    ⇒ ⇒ ⚠ **「不可判」有时是「对面才有」，不是「这台机器缺东西」**（推广规则第一百零二版）。
    ⇒ ⇒ **引用模型层读数必须写清「路由表在哪台」**（§7「默认可执行率」那一行量的是 **MBP 的路由表**）。
  - ⚠ **端口归属＝第三层**（§5.41）：**监听归属 ≠ 服务归属**。`config/ports.json` 的每条声明经 `config/machine-anchors.json` 归到**哪台机器**；`forward_to` 标**跨机转发**（实测 `mini:18080` 是 `ssh -L 18080:127.0.0.1:8000 studio` ⇒ **监听在 mini、服务在 studio**）。⚠ **回环绑定（`127.0.0.1`）不指向任何一台机器 ⇒ 只能判「不可核」，判矛盾就是假红**；机器未锚定（`nas`）⇒ 不可判
  - ⚠ **同一服务多机各一份 = 多份常驻内存**：实测 `omlx` 在 mini/mbp/studio 各一份（约 8.7/10/19 GB ≈ 38 GB）⇒ 「端点层可连率 100%」**不含「内存记在谁头上」**
  - **key 只出指纹**（sha256 前 16 位 ＋ 长度），**绝不输出明文**；判据取**运行进程 env**，**不取 Keychain** —— Keychain 锁着时读不到（实测 MBP 就是这样），只看它会得出「MBP 没有 key」的**错误结论**
  - ⚠ **三处「读不到 ≠ 没有」分开**：Keychain `UNREADABLE` ≠ 没有 key；没测对机 ⇒ `UNDECIDED`（**不是**「各有一把」）；路由表读不到 ⇒ **不是**「0 个模型」
  - ⚠ **端点必须归位测**：`127.0.0.1` 的端点只在**它所属的宿主**上测；在 mini 上测 `127.0.0.1` 量的是 mini 自己
  - ⚠⚠ **`lms` 是跨机命中的（安全事实，§5.41 实测）**：mini 与 Studio 上的 `lms` 命中的是 **MBP 的 LM Studio**（经 `lmlink-co` `*:39855`）⇒ **在 mini 上执行 `lms unload` 卸掉的是 MBP 上的模型** —— 而 **MBP 正是 omo Broker 宿主**（`omo.resident.service_runner --daemon` PID 69648）⇒ **别为了「腾本地内存」在 mini 上 unload**
  - ⚠ **落点存在性核对**（§5.19）：**「端点活着」≠「它供得上路由表要的模型」**。逐条拿落点的 `backend_model_id`（**后端认的名字**，不是路由层的 `model_id` —— 两个名字空间）去它**自己声明的端点**上对。实测 33 条落点：**当前可服务 19（57.6%）／装了没加载 10／模型压根没有 4**
  - ⚠ **路由名字对账（§5.42，第 4 层）**：`presets` / `fallbacks` / `resident_models` 里**按名字**引用的模型必须在 `models` 里。实测 **19 条模型名引用 / 3 条缺失** ⇒ `DRIFT`
    - ⚠⚠⚠ **§5.49 订正**：**「引用不存在 ⇒ 请求在候选阶段就被拒」这句话是错的** ——
      这 4 个桶**全部位于 `policies` 之下**，而 §5.45 已查实 **`policies` 整块在 omlxc 里没有运行时消费方**
      （只有 `daemon/composition.py:1459` 读 `policies.idle_ttl_seconds`）⇒ **这些名字从来不会被解析**
      ⇒ **它们不导致任何请求被拒** ⇒ **它们是「死配置里的悬空引用」** ⇒ **假红**。
      ⇒ **请求被拒的真因另有其人**：客户端要的档位 **`reasoning` 不在路由表里**（§5.43 订正）。
      ⇒ ⇒ **MBP 上这 3 条「一条真红都没有」** ⇒ 现在分开报：**死配置里的悬空引用 3 条 · 真红 0 条**。
    - ⚠ **分类来自常量 `DEAD_CONFIG_BUCKETS`（不是写死在函数里）** ⇒ 改表即生效；**「数据驱动」被合同测试钉住**。
    - ⚠⚠ **本波刻意不动退出码**：这 3 条**仍留在 `config_drift` 里** ⇒ `--fail-on-config-drift` 在 MBP 上**仍是 exit 2**
      ⇒ **「要不要不再为死配置判红」属于 `#40`**（会改退出码行为 ⇒ 要你点头）⇒ **该行为被合同测试钉死**（变异 V44 专门破坏它）。
    - ⚠ **探针自己的注释也会说错** ⇒ **注释里的因果断言也要被改、被测试覆盖**（第八十六版）
  - ⚠⚠ **「档位名」与「模型名」是两个名字空间**：`presets` 的**键**（dev/coding/chat）是**档位名**、`ollama_fallbacks` 属 **ollama 名字空间** ⇒ **只查 `fallbacks_keys`/`fallbacks_values`/`presets_values`/`resident_models`**，查错桶就是**满屏假红**（第一版把 30 条当缺陷，复算后真实只有 3 条）
  - ⚠ **端到端请求成功率（§5.42，第 5 层）**：只读读 omlxc 请求账（`~/.config/omlxc/state.db`，**`mode=ro`**）算 24h 成功率 ＋ 拒因分布。实测 **102 / 1092 = 9.3%**（`measured_from 2026-10-23T13:12:59Z`），拒因 **`no_candidate` × 988** ⇒ **端点可达 / 落点存在 ≠ 请求能成**。⚠ **窗口内数字会变** —— 同口径复跑读到 **98/659 = 14.9%**（×561）；**成功数 98 与最后成功时刻都没变，变的是分母** ⇒ **引用这个数必须带测量时刻**（推广规则第六十版）
  - ⚠⚠⚠ **两个窗口，两个口径，不许混用（§5.46）**：`window_*` ＝ **日历窗**（昨天零点起 ≈ **37 小时**，SQL 用 `substr(observed_at,1,10) >= date('now','-1 day')` 判）· `rolling_24h_*` ＝ **真滚动 24 小时**（远端用 Python 按**真实时刻**切，因为 `observed_at` 形如 `2026-10-23T13:10:10.197135+00:00` —— **带微秒带时区偏移** ⇒ 纯字符串比较会错序）。⚠ **老标签「（近 24h）」在说谎** —— 它指的是日历窗（≈37h）⇒ 现在老标签**改名**为 `calendar_from_yesterday_midnight`，**两个数都报、渲染里都写清楚哪个是哪个**。实测同一时刻：真滚动 **14 / 815 = 1.7%**（窗口起点 `2026-10-22T14:15:25Z`）vs 日历窗 **112 / 1108 = 10.1%**
  - ⚠ **日期过滤必须按分隔符对齐**：`observed_at` 是 **`T`** 分隔 ⇒ **不能**与空格分隔的 `datetime('now','-1 day')` 直接字符串比（会把全部历史算进来 ⇒ **假读数**）⇒ 用 `substr(observed_at,1,10) >= date('now','-1 day')`
  - ⚠ **读不到 ≠ 0 ≠ 空**：非 `READ` 的账，`window_total` / `window_success` / `rolling_24h_*` 必须是 **`None`**（未知），**不是 0**（0 会被当成「窗口内零请求」写进台账）
  - ⚠⚠ **可路由模型数（§5.43，第 6 层）**：`GET ~/.config/omlxc/omlxcd.sock` 的 `/api/v1/models`（**只走 Unix socket + GET**）⇒ 量「路由表声明的模型里**真能选出候选**的有几个」（`available ∧ ready`）。⚠ **§5.44 订正**：故障期实测 **8 / 28 = 28.6%**，**MBP 本机 22 落点只有 1 个能路由（4.5%）**，mini+y7000p **11 → 8（72.7%）**；**根因修后复测 = 15 / 28 = 53.6%**（`measured_from 2026-10-23T13:12:59Z`），**`mbp-m5-max-128g-omlx-app` 落点 8/8 全可路由**
  - ⚠ **「加载着」≠「可路由」**：`mythos-fast` 是 `loaded=True` + `authorized=True` 却 `available=False` ⇒ **声明与实物之间的缝有第二个方向**（实物在、声明说不行）⇒ 单独计数（**修后已归零**）
  - ⚠⚠ **探活超时会一票否决整个后端**：omlxcd 的 `_apply` 在探活失败时否决**该后端全部已加载的 placement** ⇒ 单点故障被复制成全后端故障（实测 `mbp-m5-max-128g-omlx-app` 8 个落点全灭）
  - ⚠⚠ **端到端成功率必须分层报**：omlxcd 层 **15%** 与网关层 **100%** **可以同时为真** —— 网关把每个失败都**兜到云端** ⇒ **只看最外层会把「本地推理全废、全走云端」藏起来**
  - ⚠⚠⚠ **后端版本兼容性（§5.44，第 7 层）**：读 oMLX App 的 `/api/status` 版本 ＋ 适配器里的兼容区间 ⇒ 判「**声明（兼容上界）与实测（应用版本）自相矛盾**」。⚠ **这个组合会把整个后端判死而端到端仍 100% 成功**（云兜底）⇒ **属于「静默零比红更危险」⇒ 必须红** ⇒ **并入既有 `config_drift`**（**退出码 2，未加新退出码**）。⚠ **只读**：一次 `GET /api/status` ＋ 读一个源码文件；**读不全 ⇒ 不可判，不判红**
  - ⚠ **「能跑的接口」与「被判兼容」是两回事**：实测热态推理 **0.09–0.12 s**、`/api/status` **3 ms**、`/v1/models` **6.6 ms** —— **端点全快、模型完全正常**，仍然可以因为一个**版本号**被判死
  - ⚠ **需要人记得改的常量就该变成机检**：`DEFAULT_MAXIMUM_VERSION` 在 `~/.local/share/uv/tools/omlxc/lib/python3.13/site-packages/omlxc/adapters/omlx_app.py` 里，**同一个病复发过两次**（2026-08-26、2026-10-22）；源码仓那份在 `~/Workspace/projects/omlxc/src/omlxc/adapters/omlx_app.py`
  - ⚠ **只用 `GET`**：绝不调 `/models/{id}/load`、**绝不调 `routes/plan`**（后者可能触发按需加载 ⇒ **有副作用**）⇒ 有合同测试钉住
  - ⚠ **第 6 层不并入 `config_drift`** —— 那是**运行时可用性**不是配置漂移（并进去会把「内存紧张」误报成「配置写错了」）⇒ **只报告、不拦**（§4.9）；**第 7 层要并入** —— 那是**声明与实测互相矛盾**
  - ⚠⚠⚠ **后端探活健康（§5.45，第 8 层）**：读 omlxcd 的 `/api/v1/nodes` ＋ `/api/v1/nodes/{id}/diagnostics` ⇒ **「后端死了」与「模型不在」必须分两桶报**：**后端级**（`probe_failed` / `timeout` / `authorization_denied` / `incompatible` / `unreachable` / `stale`）⇒ **整个后端的落点全灭** ⇒ 修后端；**模型级**（`model_unavailable` / `generation_not_ready` / `runtime_unknown` / `not_probed`）⇒ 只有那一个模型不可用 ⇒ 修模型。⚠ **混报 ⇒ 处置方向直接错**（第七十二版）。⚠ **只报、不拦**（运行时状态）；⚠ **不猜是哪个后端**（诊断按节点聚合，不带 `backend_id`）
  - ⚠ **「一个探针失败就否决整个后端」时，先问「它否决的是谁」** —— `probe_failed` 与 `model_unavailable` 长得极像，但一个是整端端死、一个是单个模型缺席（第七十三版）
  - ⚠ **「同一个探针在 A 上失败、在 B 上成功」⇒ 问题在实例不在接口** —— macmini / y7000p 的 LM Studio 后端**一个模型都没加载却 `available=True`** ⇒ 排除「接口坏了」这种解释（第七十四版）
  - ⚠ **「端点没有」≠「没装」**：`/v1/models` 在 LM Studio 上只列**已加载**的 ⇒ 还要读一份**库存清单**（`/api/v1/models` 列**已下载**的）。库存里有 ⇒ **装了没加载**；库存里也没有 ⇒ **模型压根没有**（**矛盾，判红**）。没有库存接口的后端（Ollama）⇒ served 清单就是全部
  - ⚠⚠⚠ **「装了没加载」还要再分一层：它**能不能被救回来**（§5.48）** —— 判据**从 omlxc 源码推导**，不是假设：
    · **`lm_studio` / `lm_link`** 的 `lms load` **必须**走 SSH 控制通道（`adapters/lmstudio.py:802` `_run_control` → `_ssh_argv:277-283`：无 `ssh_target` ⇒ 抛 `UNSUPPORTED`）
    · **`omlx_app`** 走 oMLX 自己的 API（`omlx_app.py:433`）· **`ollama`** 走 `POST /api/generate`（`ollama.py:542`）⇒ **都不需要控制通道**
    ⇒ **该 kind 需要控制通道、而该后端没有 `control_endpoint` ⇒ 装好了也永远用不上 ⇒ 矛盾，判红**（新桶 `NOT_LOADED_UNREACHABLE`）；
    ⇒ 否则仍是**缺口**（JIT 真能救）⇒ **不判红**。
    ⇒ ⚠ **读不到 kind 或控制通道 ⇒ 按缺口处理**（**读不到 ≠ 判定**）。
    ⇒ ⚠⚠⚠ **「含未加载」的可用率分子必须剔掉这一桶** —— 实测 MBP：剔掉后可用率 **84.8% → 51.5%**（那 33 个百分点是假的）。
    ⇒ ⚠ **这一层不进 `config_drift`** ⇒ **改分桶不改任何退出码**（§4.9「不再加门禁」）
  - ⚠ **库存相似度有门槛**：`embedding` 是 `embeddinggemma-2:latest` 的**子串** —— 不设门槛就会把一个**真没有**的模型误判成「已下载未加载」
  - ⚠ **反向缺口也要报**：端点上有货但路由表**没有落点**（实测 160 条／85 个不同模型名）—— 这**不等于坏**（LM Link 池可能自行分流），但**路由表视角下这些模型不可达**
  - ⚠⚠⚠ **`lm_studio` 适配器把「装没装」实现成了「在不在」**（§5.47，omlc 源码读出来的病根）——
    它的模型清单**只含已加载**（`GET /v1/models` ＋ 只从 `loaded_instances` 取行）⇒ `model_available = bool(models)`
    ⇒ **一个都没加载 ⇒ False** ⇒ 与 state 模式无条件声明的 `generation_ready = True` **矛盾**
    ⇒ 校验器抛 `generation_ready requires reachability, compatibility, and a model`
    ⇒ **整个后端判死** ⇒ **自锁**（被判死 ⇒ 不派活 ⇒ 不加载 ⇒ 清单更空 ⇒ 更失败）。
    ⚠ **而代码自己的三处说明都说的是「库存」**（schema 注释 · 适配器注释点名 `/api/v1/models` ·
    甚至**错误消息**就写着「not present in the LM Studio **inventory**」）⇒ **实现与自己的声明相反**
    ⇒ **查适配器时要把注释、schema 说明、错误消息三处一起读**（第八十一版）。
    ⇒ **决定性对照**：同一后端层里**健康的 `omlx_app` 适配器列的就是库存**
    （`/api/v1/models` 全量 ＋ `/v1/models/status` 给 loaded 标记）⇒ `omlx-app` 8/8 全可路由。
    ⚠⚠ **落点可用性有**两层**判据**（`composition.py:480-490`）：**后端级 `model_available`**
    ＋ **落点级 `model is not None`** ⇒ **「加载一个模型」买不到可路由数**（第八十版）——
    它只能让后端**不再判死**，那 12 条落点仍 `model is None` ⇒ 仍不可路由。
    ⚠ **按需加载（JIT）也被同一个 bug 掐死**：`lmstudio.py:764-776` 的 `lms load` 前置检查
    「清单里没有 ⇒ 拒绝加载」；且 `_run_control` 需要 `ssh_target`
    ⇒ **MBP 的 `lm_studio` 后端没有 `control_endpoint`**（全表只有 `y7000p` 有）⇒ **根本发不出 `lms load`**。
    ⇒ 实测：那 12 条落点的 **10/11 个模型已在库存里**（`zai-org/glm-4.6v-flash` 压根没装）
    ⇒ **这不是「没装」，是「装好了却用不上」**。
    ⚠⚠⚠ **只修适配器（C1）会制造「假绿」**：可路由数会从 **14/28 涨到 ≈24/28**，
    **但端到端成功率纹丝不动**（没控制通道 ⇒ 模型仍加载不了）⇒ **必须与「补控制通道」一起上线**（第八十二版）。
  - ⚠⚠⚠⚠ **「库存」这个口径本身是混的**（§5.50）—— LM Studio 的 `/api/v1/models` 是**索引**，
    **混着**「已下载」「**索引残留**」「**另一台设备的 LM Link 引用**」⇒ **拿它当「装没装」的判据就是假绿**。
    ⇒ **权威的「已下载清单」是 `lms ls --json`**（带 `path`，相对 `settings.json` 的 `downloadsFolder`）
    ⇒ ⇒ **探针第 9 层「模型归属层」**（`read_model_ownership` / `audit_model_ownership`，**只读**）：
    · ⚠⚠ **必须跑在对机上** —— §5.41 实测**本机的 `lms` 会跨机命中 MBP** ⇒ 在本机跑会拿到别的机器的清单
    · ⚠⚠ **只判「peer 本机」且「kind 是 LM Studio 系」的落点** —— 用本机清单判**远端后端**（y7000p/macmini）
      ⇒ **必然假红**（归属的主体是「**哪个设备拥有这个文件**」）⇒ 别的 **明确不可判**（不猜）
    · **四个桶分开报**（处置方向完全不同）：`LOCAL_PRESENT`（本机有实物、只是没加载 ⇒ **✅ 能救**）·
      `REMOTE_ONLY`（实物在别的设备 ⇒ ⚠ **路由挂本机就是错的**）·
      `PHANTOM`（索引有、**本机无文件** ⇒ ❌ **连「装一下」都不成立**）· `ABSENT`（清单里压根没有）
    · **只报告、不拦** ⇒ 未加新退出码；**远端脚本本地真跑**（假 `lms` ＋ 临时 settings ⇒ hermetic）
    · ⚠⚠⚠⚠⚠ **§5.65 语义纠正：桶只说「索引层面」，不说「实物层面」** ——
      旧桶名 `PHANTOM`（索引有、路径解析不到）／`ABSENT`（索引里没有）
      **被 §5.64 证伪**：MBP 上 12 条 lm_studio 落点里 **11 条实物在盘上**
      （只是索引指到了错的地方）⇒ ⇒ **「索引说没有」≠「机器上没有」**
      ⇒ 桶改为 **`LOCAL_PRESENT` / `REMOTE_ONLY` / `INDEX_STALE` / `NOT_INDEXED`**，
      「实物在不在」改由 **只读文件系统盘点**（`fs_inventory`）＋
      **确定性 token 候选**（`candidate_matched`）回答 ⇒ **判据落到文件系统**（第一百二十八版）
    · ⚠ **同时修了一个真 bug**：LM Link 条目的路径带 `<deviceId>:` 前缀，
      **旧实现没剥就拼路径 ⇒ 凡是 LM Link 条目都判「实物不在」**
      ⇒ 系统性低估「本机有实物」⇒ 现剥前缀后再解析
    · 实测（MBP 本机 12 条 lm_studio 落点，`measured_from 2026-10-24`）：
      **`LOCAL_PRESENT` 7 · `INDEX_STALE` 4 · `NOT_INDEXED` 1**
      ＋ **4 条在文件系统上找到了候选目录** ⇒ **7 + 4 = 11 条有实物**
      ⇒ **与 §5.64 的手工逐条核对完全一致**（唯一没有候选的正是 `zai-org/glm-4.6v-flash`）
      ⇒ ⚠ **旧结论「最多救 7 条」作废**（第八十七版据此订正）
      ⇒ ⚠ **另有 1 个候选目录被两个落点同时指向**（`google/gemma-4-e2b` 与
      `gemma-4-e2b-it-mlx-8bit` 都指向同一个 5.9 GB 目录）⇒ **路由表声明了同一个实物两次**
  - `--mode offline`（默认，**CI 跑这个**：runner 上既没有网关进程也没有 omlxc 路由表）／`--mode fleet` 加测端点／`--peer mbp` 加测对机
  - `--fail-on-config-drift` 退出码 2（**声明与实测自相矛盾**）／`--fail-on-shared-key` 退出码 3（**共用同一把 key**，安全项）／`--fail-on-route-ambiguity` 退出码 4；`--fail-on-declaration-drift` 时本机专属声明漂移即退出码 5。**落点漂移只报告、不拦**（§4.9「不再加门禁」）
  - **矛盾判红、缺口不判红**：「共用 key」是**安全项**（单独判定），**不是**声明漂移
  - ⚠ **「方案声明 vs 本机读数」段**（§5.82 第 14 面）：⚠⚠⚠ **§7 那张表的「现在」列是纯手写的 —— 一个数都机检不到** ⇒ ⇒ ⚠ **而「读数会腐 ⇒ 要有机检」（规则 207）的那次机检只能在【那台机】上跑** ⇒ ⇒ ⇒ **所以声明必须带【机器身份】** ⇒ 声明写法 ＝ 〔机检 `指标路径=值` @机器〕，**指标路径必须走白名单** ⇒ ⇒ ✅ **三态**：`MATCH` / `MISMATCH`（**同机不一致 ⇒ 判红**） / `UNVERIFIABLE`（**不可判**）⇒ ⚠ **别台的声明 ⇒ 本机不可判（不许判红）** ⇒ ⚠ **跨机差异 ⇒ 只报「配置是机器相对的」，不判红** ⇒ ⚠ **fleet 模式下路由表是对机读的 ⇒ 比错了对象 ⇒ 不可判** ⇒ ⇒ ⚠⚠⚠ **声明只从「当前口径区」（§0.1 / §7）读** —— **§5.x 是过程记录 ⇒ §5.x 里讲解声明语法的示例不算声明**（否则示例会被自己当成输入 ⇒ 本波实测：mini 的 3 条被数成 6 条 ⇒ **示例里若写过期数字 ⇒ 直接假红**）。 ⚠ **§5.83：白名单 3 → 9 条**（`route_table.models/placements/backends` ＋ `deploy_drift.expected_count/present_count/missing_count` ＋ `storage_dependency.models_count/models_on_external_volume_count/volumes_dirty_count`）⇒ ⇒ ⚠ **清单型判据要先折成计数才能写进 `路径=值`**（折错 ⇒ 声明是假的）⇒ ⇒ ⚠ **折出来的计数只在【读到了】的时候给**（⚠ **0 会被读成「一个都没有」** ⇒ **那是「读不到」被说成了「不存在」**）。
  - ⚠ **「跨探针接线」段**（§5.84）：⚠ **共享实现 `scripts/_declared_vs_measured.py` ＋ 合同测试 `tests/test_declared_vs_measured.py` **65 项**（⚠ **§5.109：59 → 65**，新增「**「不可判」这个声明取值**」**6 项** —— ⚠ **读不到不许变 MATCH**（假绿）· ⚠ **读到数 ⇒ 判红（自过期）** · ⚠ **不许算进 machine_relative**） ＋ 契约测试 `tests/test_declaration_drift_exit.py` **7 项**（⚠ **§5.97：共享判据 59 项不变，新增独立契约模块 7 项＝本机漂移判据 4 项＋接线 3 项** ⇒ ⇒ ⚠ **登记数自己也会腐**⇒ ⇒ ✅ **每次改测试都要回来改这一行**）** ⇒ ⇒ ⚠ **它不是探针**（不产读数、不接门禁）⇒ ⇒ ⚠ **但它是「声明 vs 读数」的唯一真源** ⇒ ⇒ ✅ **既被探针调用、又被合同测试直接执行** ⇒ ⇒ ⇒ **不可能再分叉**（推广规则第二百一十版）。⚠⚠⚥⚠⚥⚠⚥ **「谁来读别的探针的输出」—— 答案：谁都不读** ⇒ ⇒ ⚠ **那就去核另一个探针的读数，最自然的做法是让一个探针去读另一个的输出** ⇒ ⇒ ⚠⚠⚠ **那就要造「读数总线 / 生产任务库 / 模型网关」⇒ ⇒ §4.9 明令禁止** ⇒ ⇒ ✅ **正解：把【比较逻辑】抽成一份共享实现**（`scripts/_declared_vs_measured.py`）—— ⚠ **既被各探针调用、又被合同测试直接执行** ⇒ ⇒ ⇒ **不可能再分叉**（推广规则第二百一十版）⇒ ⇒ ✅ **每个探针只读【自己】的读数 ＋ 各持各的白名单**（白名单是安全边界，规则第二百一十九版）⇒ ⇒ 📌 **白名单是各探针自持的，但「认领关系」是全局的** ⇒ ⇒ ✅ **「谁都不认的声明路径」归 `plan_coverage_probe` 管**（§7 ⑪）⇒ ⇒ ⚠ **认领表是【自动发现】的**（扫各探针的 `DECLARED_METRICS` ⇒ **真值，不是文本解析** ⇒ **零维护 ⇒ 不可能分叉**）⇒ ⇒ ⚠ **一个探针都没有 ⇒ 不可判（不判红）**（同「读数 8.5 万行里找不到出处 ⇒ 不判红」那一条纪律）⇒ ⇒ ⚠ **判定只算【本探针认领的声明】**（⚠ **否则一个探针的声明会拖垮另一个的判定**）⇒ ⇒ ⚠ **但「认领了却读不到」仍然拦住 CONSISTENT**。⚠⚠⚥⚠⚥ **「补了测试」不等于「变异被抓住」**（推广规则第二百三十六版）—— ⚠ **判据集合 = 引用被测文件的全部测试模块** ⇒ ⇒ ⚠ **补测试时要同时问「它在这一层的判据集合里吗」** ⇒ ⇒ 📌 **被提到 ≠ 会被执行**（与 CI 契约同一条纪律）。⚠⚠⚥⚠⚥⚠⚥ **§5.85：8 个探针接上第 14 面**（`agent_cell_probe` / `card_records_probe` / `kems_pipeline_probe` / `memory_layer_probe` / `planning_probe` / `bot_dispatch_probe` / `home_domain_probe` / `plan_coverage_probe`）⇒ ⇒ ⚠ **各持各的白名单 ＋ 自己的读数段** ⇒ ⇒ ⚠ **认领者探针数 2 → 10（§5.85）→ 11（§5.86 · `channel_probe` 也接上了）→ **12（§5.88 · `compute_capability_probe` 也接上了** —— ⚠ **实测：§0.1 §4.4 那一行是十行里唯一一行零声明的，而它恰好就是腐了的那一行**）**⇒ ⇒ ⚠ **§7 声明路径 24 → 49（§5.85）→ 51（§5.86 · 两行新契约）→ 53（§5.87 · 统一召回入口的两个数）→ **58（§5.88 · 算力层 5 条 ＋ §0.1 底片十行的机检声明）⇒ 58/58 被认领****⇒ ⇒ ⚠ **【渲染】也必须是共享实现那份**（推广规则第二百三十八版 —— ⚠ **model 侧只显示不一致的、goal 侧把 25 条全列** ⇒ ⇒ **当场就分叉了**）⇒ ⇒ ⚠ **【声明漂移默认只进报告层；`--fail-on-declaration-drift` 是按机 opt-in 的红出口，判据见共享实现 `has_local_declaration_drift`，`other_machine` 不判红】**（⚠ **CI 不传 ⇒ 行为一字不变；⚠ **本机传 ⇒ 本机专属漂移与方案自相矛盾会红**）⇒ ⇒ ⚠⚠⚥⚠⚥ **§7 ⑫「同一路径不许被两个探针认领」**（推广规则第二百三十九版 —— ⚠ **认领关系要的是【归属图】不是【并集】** ⇒ ⇒ **并集查不出「两个探针认领同一路径名」⇒ 静默错配**）⇒ ⇒ ⚠ **变异三层：接线 16/16 ＋ 冲突 7/7 ＋ 渲染 4/4 ＝ 27/27**（⚠ **两轮：2/24 → 24/24** —— ⚠ **第一轮只抓住 2 个**）· ⚠ **连同既有七层重跑 ⇒ 十层合计 139 / 139** ⇒ ⇒ ⚠⚠⚥⚠⚥ **「加了判据」不等于「有人盯」**（推广规则第二百四十版））⇒ ⇒ ⚠ **断言要指到【只有那一条分支才有的措辞】**（推广规则第二百四十一版 —— ⚠ **分支被跳过时，另一条分支可能仍含同样的关键词**）⇒ ⇒ ⚠⚠⚥ **「MISSED 有三种」这条规则，工具本身也得做到**（推广规则第二百四十二版 —— ⚠ **变异 harness 原先把「点失效」算成「漏网」** ⇒ ⇒ ⚠ **假漏网** ⇒ ⇒ 📌 **每条规则都要问「我的工具做到没有」**）⇒ ⇒ ⚠⚠⚥⚠⚥ **§5.85 收尾：同一份声明只算一次**（`dedupe_declarations`）⇒ ⇒ ⚠ **§7 的表格里一个指标可以出现在不止一行**（实测：「修订率」那行要引用「署名产出数」那行的分母）⇒ ⇒ ⚠⚠⚥ **十个探针 own 计数之和 = 50，而归属图路径总数 = 49 ⇒ 两个数对不上，而没有任何判据会发现**（⚠ **那 1 条重复【两遍都是 MATCH】⇒ 既不是假绿也不是假红，是「口径不自洽」**）⇒ ⇒ ✅ **折叠键 = 路径 + 机器 + 值**（⚠ **同一路径写两个不同值不许折叠 ⇒ 那是方案自相矛盾 ⇒ 判红并点名**）⇒ ⇒ ⚠ **§7 ⑬「同一条声明不许写两个不同的值」**（⚠ **机器无关 ⇒ 可以进退出码**；⚠ **而「重复」只报不判红**）⇒ ⇒ ⚠ **口径两个数都报**（**实例 / 去重路径**）⇒ ⇒ ⚠⚠⚥ **全局不变量：「各探针 own 计数之和 == 本机声明的路径数」**（⚠ **这条就是抓到 50 vs 49 的那条**；⚠ **按机器**：⚠ **mini 49 / MBP 46** —— ⚠ **差的 3 条正是 kems 那三条，⚠ **MBP 上那个探针跑不起来 ⇒ 那边没有声明**）⇒ ⇒ 📌 **推广规则第二百四十三版：「口径不自洽」是第三类问题 —— 每个数单看都是对的，只有把两边的数加起来才发现 ⇒ 两个独立算出来的数，必须有一条判据说「它们必须相等」**
  ⇒ ⇒ ⚠⚠⚥⚠▣⚠▣ **§5.86：剩下那 6 行「不可接」** ⇒ ⇒ ⚠ **「不可接」不是「接不上」，是「可以悄悄腐」**（⚠ **实测：两天里 launchd 38 → 52 · crontab 35 → 4 · bin 2003 → 2031 · 静态不可达 6 → 0，没有一个字被改过，也没有任何一层会告诉你**）⇒ ⇒ ✅ **接得上的接上**：`channel_probe` 接第 14 面（契约 = **静态不可达的排程条目 = 0**）＋ `bot_dispatch_probe` 折出「**闲置算力 = 池里声明了但没被任何派工目标点名的 bot 数**」⇒ ⇒ ⚠ **两行接的都是【本该恒为 0 / 本该不漂】的契约，不是趋势读数**（⚠ **趋势照报，但不作声明**）⇒ ⇒ ⚠⚠⚥ **接不上的四行必须把「接不上的哪一种」写精确**（口径未统一 / 依赖未恢复外网 / 没有聚合角色 / 散文加总待拍板）⇒ ⇒ 📌 **推广规则第二百四十五／二百四十六／二百四十七版**⇒ ⇒ ⚠ **新增判据：「不可接」的理由不许只是那一个含糊词**（⚠ **判据是【整段等值】，不是包含** ⇒ **「不只因为『时变』—— 是【没有聚合角色】」必须放过**）
  - **登记**（可机检）：合同测试 **415 项**（⚠ **§5.114：407 → 415**，新增「**盘点读不到 ≠ 空盘点** ＋「**存储层覆盖不全 ⇒ 不可判**」**8 项** —— ⚠ **含 `chmod 000` 夹具** ⇒ ⇒ **CI 上能复现「列不出来」**）；⚠ **本次硬ening：406 → 407**，新增「**Fixture 隔离全部外联入口**」**1 项**；⚠ §5.72：**224 → 240**；⚠ **§5.73：240 → 256**；⚠ **§5.74：256 → 261**；⚠ **§5.75：261 → 271**；⚠ **§5.76：271 → 281**；⚠ **§5.77：281 → 299**；⚠ **§5.78：299 → 337**；⚠ **§5.79：337 → 349**；⚠ **§5.79 补测：349 → 355**；⚠ **§5.80 第 13 面：355 → 370**；⚠ **§5.80 第 13 面补测：370 → 384**；⚠ **§5.82 第 14 面：384 → 398**；⚠ **§5.82 第 14 面补测（报告层）：398 → 401**；⚠ **§5.82 第 14 面补测 2（当前口径区）：401 → 404**；⚠ **§5.83：404 → 406**，新增「**计数版必须真的是列表的长度**」**2 项**（存储层 ＋ 部署层各一 —— ⚠ **折错了 ⇒ 声明是假的**）） · 变异 **7/7 全被抓住**（另加版本层 **V01–V10 10/10** ＋ 探活层 **V11–V18 8/8** ＋ §5.46 层 **V19–V26 8/8** ＋ §5.48 层 **V32–V39 8/8** ＋ §5.49 层 **V40–V45 6/6** ＋ §5.50 层 **V46–V54 9/9** ＋ §5.52 层 **V55–V61 7/7** ＋ **§5.65 层 V115–V126 12/12** ＋ **§5.72 层 M1–M10 10/10** ＋ **§5.73 层 M1–M10 10/10** ＋ **§5.74 层 M1–M6 6/6** ＋ **§5.75 层 M1–M7 7/7** ＋ **§5.76 层 M1–M6 6/6** ＋ **§5.77 层 M1–M8 8/8** ＋ **§5.78 层 M01–M25 ＋ N01–N05 共 30/30** ＋ **§5.79 层 F01–F15 ＋ F16–F22 共 52/52** ＋ **§5.80 第 13 面层 D01–D20 共 20/20** ＋ **§5.84 共享实现层 Y01–Y17 共 17/17**（⚠ **那一层搬走了 §5.82 的 X01–X08/X10–X14/X18–X21 共 17 个点** —— ⚠ **它们不是漏网，是搬家了** ⇒ ⇒ **编号保留不重排**）＋ **§5.84 认领层 P01–P07 共 7/7** ＋ **§5.84 模型侧层 X09–X27 共 10/10**（⚠ **§5.82 那层的 X01–X23 共 23/23 仍是历史记录**）） · 退出码 2 / 3 / 4 / 5
  - ⚠⚠⚠⚠⚠ **§5.77：失败归因的第二层 —— 「失败 → 后端」＋「声明 vs 执行」对账**
    - ① **可审计性的分母**：分类判据（`BUSINESS` vs `CONFIG_HOLE`）**只用当次 `route_audits` 的拒绝理由集合**，
      **不需要 `requested_model`** ⇒ ⇒ **「点不出名字」只影响点名，不影响分类** ⇒ ⇒
      `business_rate_auditable` **必须**按「**分不出来的失败**」（`UNCLASSIFIED` ＋ `NO_AUDIT`）判，
      ⚠ **不是**按「点不出名字的失败」判（**§5.76 那版算错了**）⇒ ⇒
      ⚠ **`UNCLASSIFIED` / `NO_AUDIT` 必须留在 `business_rate_total` 的分母里**（不许悄悄消失）。
    - ② **失败 → 后端归因**：远端脚本要带回**落点名**（`pr`＝非 `model_mismatch` 的拒绝 ＋ `spid`＝选中过的落点）
      ⇒ ⇒ 纯函数 `attribute_failures_to_backends()` 出**爆炸半径**（那个后端有几条落点不可路由）
      ＋ **「所有落点都不可路由、而端点其实活着」** ⇒ ⇒ **整个后端被判死这一类能机检**。
    - ③ ⚠ **只报告、不拦**（§4.9）：不进 `config_drift`、不改退出码、不加门禁、不新增台账/ADR/bet。
  - ⚠⚠⚠⚠ **§5.72：这一层多了三件事（都不新增退出码 —— §4.9「不再加门禁」）**
    - ① **控制通道有两种**（⚠ **§5.72 修掉的假红**）：**SSH**（`control_endpoint`）**或本地**
      （§5.69 的 E4：回环 ⇒ `lms` 直跑，**不开 SSH**）⇒ ⇒ **只认 SSH ⇒ 把「能用」判成
      「永远用不上」**（实测 MBP 本机 7 条 ⇒ 「落点层可用率」被压低 **21 个百分点**）。
      ⚠ **本地控制三条硬前提**：回环 · `lms_executable` 存在 · **是绝对路径**
      （launchd 的 `PATH` 不含 `~/.local/bin` ⇒ 相对路径**找不到 `lms`** ⇒ 判「有」就是假绿）。
      ⚠ **`localhost` 不算回环** —— 口径必须与 omlxc 的 `is_loopback_url`
      （`composition.py:1748`）**逐字一致**（它要求主机名能解析成 IP）。
    - ② **本机身份**：**回环地址不是身份**（推广规则第一百五十七版）⇒ **只有用唯一地址
      证明了自己是本机的节点**才能当本机 ⇒ ⇒ **认不出来 ⇒ 不可判** ⇒ **绝不判红**。
      ⚠ **本机唯一地址有三种取法，缺一不可**：`ioctl SIOCGIFADDR`（纯标准库）／
      `ifconfig`（⚠ **tailscale 的 IP 在 macOS 的 POINTOPOINT `utun` 上，ioctl 取不到**）／
      `ip -o -4 addr`（Linux）⇒ **一次读不全 ⇒ 整层变成「不可判」**。
    - ③ ⚠⚠⚠ **第四类盲区 `WRONG_TARGET`**（§5.71 实测 · §5.72 落成机检）：
      **回环后端必须挂在「本机」那个节点下**；挂到别的节点下 ⇒ **连上了，但不是那个东西**
      ⇒ ⇒ **端点层可用率与「严格口径」必须并排报**（⚠ **本机身份不可判时严格口径报
      `None`（不可判），不许报成等于端点口径** —— 「没判过」≠「没问题」）。
      ⇒ ⇒ ⚠⚠ **回环端点必须在「读到路由表的那台机器」上测**（对机读的 ⇒ 经对机 SSH；
      **本机读的 ⇒ 本机直接测**）⇒ **用主机名去 SSH 一个别名 ⇒
      「Host key verification failed」⇒ 整批端点静默变成「不可判」**
      （⚠ **而它在 MBP 上碰巧是对的** —— hostname 恰好 == 别名 ⇒ §5.15 第十六例原地复发）。
  - ⚠⚠⚠⚠⚠ **§5.73：探针第 10 层「上下文承诺层」**（`probe_context` / `summarize_context_promise`，**只读**）
    - ⚠⚠⚠ **它回答的是「承诺 = 实到」在**每条**后端路径上成不成立** ——
      §5.70 把承诺与实到并到了**同一个函数**上，但**只覆盖了三条路径里的一条**（`lm_studio`）
      ⇒ ⇒ `ollama` 与 `omlx_app` 两条路上**承诺与实到之间没有契约**
      ⇒ ⇒ **实测 19/33 条落点的客户端根本控制不了上下文**。
    - **承诺**：`importlib` **直接加载已装的** `omlxc/domain/context.py` 并调用**同一个**
      `effective_context_limit()` ⇒ **不抄一份算法** ⇒ 上游改了这里自动跟上（零漂移）；
      **天花板**也从那儿读（实测 32768）⇒ **不许硬编码**。
    - **「客户端能不能控制上下文」**：**从已装适配器源码用 `ast` 推导**
      （lm_studio 看 `-c` · ollama 看 `num_ctx` · omlx_app 看 payload 空不空）
      ⇒ **不会被注释或字符串骗** ⇒ 上游改了适配器这里自动跟上。
      ⚠ **`async def` 是 `AsyncFunctionDef` 不是 `FunctionDef`** —— 只认后者 ⇒
      `async def _change_model_state` 整个找不到 ⇒ **端点收不收 body 判成「判不出」**
      ⇒ ⇒ **一个假的不可判**（§5.73 实测踩到）。
    - **原生上限**：lm_studio ← `/api/v1/models` 的 `max_context_length`；
      ollama ← `/api/tags` 的 **`details.context_length`**（⚠ **ollama 放在 `details` 里，
      适配器读顶层 ⇒ 永远读不到** —— §5.73 实测四模型顶层全是 `None`）。
    - **实到**：lm_studio ← `lms ps --json` 的 `contextLength`；ollama ← `/api/ps` 的
      `context_length`，**未加载时取服务端日志里的 `default_num_ctx`**（⚠ **那个默认值由
      「那台机器有多少 VRAM」决定** —— MBP `112.0 GiB ⇒ 262144`；mini `17.8 GiB ⇒ 4096`
      ⇒ ⇒ **同一份承诺 32768 在两台机器上是两个方向相反的实到**）。
    - **归位**：实到**只在读到路由表的那台机器**上量 ⇒ 远端端点报**不可判**
      ⇒ ⇒ **判定层自己再挡一次**（不能只靠远端脚本自觉）。
      ⚠ **判定次序**：**结构性结论优先**（`NOT_CONTROLLABLE` 比任何测量问题都硬、都可行动）。
    - ⚠ **「没判过」与「判出没有契约」是两个数**（`UNDECIDABLE` ≠ `NOT_CONTROLLABLE`）
      ⇒ ⇒ **汇总里必须分开报**。
    - ⚠ **只报告、不拦** ⇒ 未加新退出码；**hermetic**（自带假安装包 + 假配置 + 回环端点
      + 隔离 `HOME`）⇒ CI 可跑；⚠ **必须 `sys.dont_write_bytecode = True`**
      （否则 `importlib` 会往**已装的包**里写 `__pycache__` ⇒ 违反只读边界）。
  - ⚠⚠⚠⚠⚠ **§5.78：探针第 11 层「权重存储依赖层」**（`probe_storage` / `summarize_storage_dependency`，**只读**）
    - ⚠⚠⚠ **它回答的是事故链里那一环**：**卷挂 ⇒ 权重读不到 ⇒ 后端判死 ⇒
      只有一条落点的模型 100% 不可用**（§5.77 查清了前几环，**这一环从来没人核过**）。
    - ⚠⚠⚠ **实测（MBP）**：oMLX App 的模型根 = `~/.local/share/omlxc/releases/v3.0.14/app-models`，
      **11 条软链里 10 条指向 `/Volumes/Model/LMStudio/**`** ⇒ ⇒ **整个本地对话能力挂在一个外置 SSD 上**
      （MBP `/Volumes/Model` = APFS `Model` 1.7 TB，物理身份 = **Lexar NM1090 PRO 2TB · External · PCIe**）；
      ⚠⚠⚠ **mini 上 `/Volumes/Model` 也挂着**（**1.0 TB** · **USB**），
      ⚠⚠⚠⚠ **但它的物理盘是 `My Passport 264F`（机械移动硬盘！§5.79 订正 —— §5.78 原写的
      「`2TB SSD Media`」是**容器名**、是假数**）⇒ ⇒ **同一个挂载点名在两台机上指两块完全不同的物理盘**
      ⇒ ⇒ **「同名不等于同物」** ⇒ ⇒ **两台机的本地权重都在各自的外置盘上**（⚠ **mini 7/7 · MBP 10/11**）；
      ⚠ **LM Studio 那条路不依赖外置卷**（模型在 `~/.lmstudio/models`，内部盘）。
    - ⚠⚠⚠ **单点故障判据**：**只有一个落点**的模型，其权重又在外置卷上 ⇒ ⇒ **那个卷一挂 ⇒ 这个模型 100% 不可用**
      ⇒ ⇒ 实测 **MBP 4 个**（`baai-bge-reranker-v2-m3-mlx-fp16` · `coding-next` · `mythos-fast` · `vision`）**· mini 1 个**。
      ⚠⚠⚠ **这一格是「同名匹配」出来的下界** —— **App 的模型名与路由表的 `model_id` 不是同一个命名空间**
      （⚠ **mini 的 App 里叫 `mythos`，路由表里叫 `mythos-fast`**）⇒ ⇒ ⚠ **连不上名字的必须单列**
      （`unmatched_external_models`；实测 **MBP 3 个 / mini 5 个**）⇒ ⇒ **不许悄悄算成「不是单点」**。
    - ⚠⚠⚠ **仓库那份软链农场**（`models-active/`，**故意入库**的 git 跟踪软链）**是过期的**：
      实测 **MBP 30 条软链里 20 条断链**（⚠ **mini 是 21 条** —— ⚠ **两机各有一份 checkout、不同步 ⇒ 两个数不能合成一个**）
      ⇒ ⇒ `bin/omlx app sync --apply` 会把它们**物化进 App 的清单**
      ⇒ ⇒ **App 的模型清单会塌掉**；⚠ **`bin/omlx` 里已有漂移守卫 `_app_projection_health()`**，
      **但它只在 `bin/omlx` 被调用时跑** ⇒ ⇒ **「守卫不跑 ⇒ 没人看见」**（与 `#48` 同病）。
      ⚠ **路由表那 8 条 `model_path` 是死字段**（`PlacementSnapshot` 构造**根本不传**它 ⇒ 运行时零消费）
      ⇒ ⇒ **它们断链不影响运行时** ⇒ ⇒ 归 `#40`（死配置），**不是**新的待办。
    - ⚠⚠⚠ **四条口径不许混**（§5.60：「测不出来」≠「测不动」≠「不在」）：
      `READ`（列得出来）· `MISSING`（**那个东西根本不存在 ⇒ 可判定的事实**）·
      `UNREADABLE`（**超时 ⇒ 那个卷挂着**）· `UNDECIDED`（读不到但不知道为什么 ⇒ **不可判**）。
      ⚠ **混在一起 ⇒ 断链数被少报**：探针第一版把 `FileNotFoundError` 当「不可判」⇒ **报 11，真值 20**。
    - ⚠⚠⚠ **软链必须解链**（只 `readlink`，**绝不 stat 目标**）：农场里有
      `reasoning/current -> reasoning/mythos-fast -> /Volumes/Model/...` 这种**两跳**的链
      ⇒ ⇒ 只解一跳 ⇒ **断链被漏判成好链**（实测 **19 vs 真值 20**）。
      ⚠ **安全边界**：**只在农场/`app-models` 之内继续解链** ⇒ ⇒ **卡死的卷不会把这一层挂住**。
    - ⚠ **只读边界**：`settings.json` 的**白名单字段** `model.model_dir`（**绝不打印 `auth.api_key`**）·
      **带硬超时的目录列举**（卡死的卷上 `ls` 会挂 ⇒ 必须隔在子进程里）· **只 `readlink` 不 stat 目标** ·
      **读仓库农场目录**。⚠ **子进程解释器由宿主指定**（argv[3]）—— **不许取当前解释器**
      （既有可移植性合同：「在 3.9 上跑探针 ⇒ 整层静默死掉」）。
      ⚠⚠⚠ **路径里的 `~` 必须由脚本自己展开** —— **远端 `ssh` 会让 shell 展开、本地不会**
      ⇒ ⇒ **同一个脚本两条路径读的不是同一个文件** ⇒ ⇒ **本机那条恒为「不可判」**
      ⇒ ⇒ ⚠ **一个尺子的 bug 会伪装成一条事实**（§5.60：先问「尺子坏了还是东西坏了」）。
    - ⚠ **只报告、不拦**（§4.9）：不改退出码、不加门禁、不新增台账/ADR/bet。
      ⚠⚠⚠ **探针第 11 层不在任何调度里**（LaunchAgents 0 处 / crontab 0 条 / 本仓 `ops/`·`config/` 0 处）
      ⇒ ⇒ **与 `#48` 同病**：「守卫不跑 ⇒ 没人看见」。
  - ⚠⚠⚠⚠⚠ **§5.79：第 12 面「卷的身份 + 取证痕迹」**（**只读** · 扩展同一层）
    - ⚠⚠⚠⚠⚠ **它订正了根因链的第 1 环** —— §5.44/§5.77 写的「**外置卷 `/Volumes/Model` 的文件系统卡死**」
      现在降级为「**一次未复现、未查清的观测**」⇒ ⇒ ⚠ **`Model` 卷的 UUID `74AFF121` 在整份 `fsck_apfs` 日志里 0 条**
      ⇒ ⇒ **从未被判过不干净**；⚠⚠⚠ **但 macOS 只在卷被卸载时才跑 fsck ⇒ 「没有痕迹」≠「没坏过」**
      ⇒ ⇒ **那一环是【不可判】，不是【否证】**；⚠ **主结论不受影响**（根因不依赖第 1 环；**恢复 ± 67 秒**是独立证据）。
    - ⚠⚠⚠⚠⚠ **它也订正了 §5.78 的一处假数** —— ⚠ **mini 的权重盘是【机械移动硬盘】**（`My Passport 264F` · USB · **7/7** 个模型），
      ⚠ **§5.78 原写的「`2TB SSD Media`」是【容器名】** ⇒ ⇒ **mini 比 MBP 更脆**；
      ⚠ **MBP 那块是 SSD · PCIe**（`Lexar SSD NM1090 PRO 2TB`）。
    - ⚠ **卷的身份**：`diskutil info`（**只读**）**实测**，**向上遍历到物理盘**
      （卷 → `APFS Physical Store` → 容器 → `Part of Whole` → 物理盘 ⇒ ⚠ **介质名只在物理盘上**）。
      ⚠ **「外置」由实测的 `Device Location` 决定**（⚠ **不是靠路径猜**）；
      ⚠⚠⚠ **身份读不到的卷根必须留下**（⚠ **「读不到就当系统盘」＝ 假归属**）；
      ⚠ **软链不是「另一个卷」**（`/Volumes/Macintosh HD` → `/`）。
    - ⚠ **取证痕迹**：`fsck_apfs` 日志（**路径可注入** ⇒ CI hermetic）⇒ ⇒ **按卷 UUID 归属**
      ⇒ ⇒ 「最后检查时间 / result / repairs / 判过不干净没有」；
      ⚠⚠⚠ **设备级行（`uuid=0000…`）不得算到任何卷头上**（⚠ **算上去 = 编造证据**）；
      ⚠⚠⚠ **「无痕迹」≠「没坏过」**（⚠ **本层最容易被误读的一格**）；
      ⚠ **UUID 必须验格式**（⚠ **不验 ⇒ 日志噪声会凭空造出一个卷**）。
    - ⚠ **只报告、不拦**（§4.9）· ⚠ **第 12 面不在任何调度里**（与 `#48` 同病）。
    - ⚠⚠⚠⚠⚠ **第 13 面「部署漂移」（§5.80）—— 已装运行时 vs 上游**：
      ⚠ **判据是「逐特征」，不是「版本号」**（两机都报 `omlxc v3.4.0`，代码却差着几个 PR）
      ⇒ ⇒ ⚠ **也不能拿「单个文件 `diff`」定位整版**（⚠ **本波第一版就是这么做的 ⇒ 两个数全错** ——
      每个 PR 都改过同一文件 ⇒ 命中哪个取决于「最后改它的是谁」）
      ⇒ ⇒ ✅ **正确判据 =「逐个 PR 的特征在已装包里在不在」**（`DEPLOY_FEATURES` 在本仓声明 ⇒ CI hermetic）
      ⇒ ⇒ ⚠⚠⚠ **三条铁律**：① **特征清单在**本仓**声明**（⚠ **清单本身也要有守卫** ——
      ⚠ **「清单没更新」与「已装包没更新」长得一模一样**）② **「读不到」≠「缺」**（⇒ 两条分列 ⇒ **不许假红**）
      ③ **一条什么都不查的特征 = 永远「在位」= 假绿**（⇒ 「文件不存在 ＋ 字面量为空」判非法）
      ⇒ ⇒ ⚠ **它不在任何调度里**（与 `#48` 同病）⇒ ⇒ **要它真能守住，得挂进已有调度**（要授权）。
    - ⚠⚠⚠⚠⚠ **第 12 面自己踩过的三个坑（§5.79 变异 F11/F12/F13/F15/F21/F22 逼出来的）**：
      - ⚠⚠⚠ **两条数据路在汇总层互相兜底 ⇒ 只测汇总层 ⇒ 两条变异都打不中** ——
        远端脚本把卷身份**分两路**带走（`volumes[v]["identity"]` 逐卷 · `volume_identity_all` 全量），
        而 `summarize_storage_dependency()` 里**一路断了另一路还能兜回来**
        ⇒ ⇒ **判据必须直接读远端脚本吐出来的 JSON** ⇒ ⇒ **两路分别咬住**。
      - ⚠⚠⚠⚠ **测试自己抄了一份「填事实」的代码 ⇒ 测的是测试自己那份，不是生产那份** ——
        ⇒ ⇒ 变异把**生产那份**的 `__VOLINFO__` / `__FSCK_LOG__` 填成空
        ⇒ ⇒ **整套测试照样全绿** ⇒ ⇒ 「合同测试全过」是**假的**（§5.78 同一个教训）
        ⇒ ⇒ **构造脚本只许一个入口**（`_fill_storage_script()`）：生产与测试都从它走。
      - ⚠⚠⚠⚠ **判据打在「被调方」⇒ 绕过了「调用方 → 被调方」那条接线** ——
        ⇒ ⇒ 变异「**宿主那层把参数丢掉**」打不中
        ⇒ ⇒ ⚠ **同一个病第二副面孔**（① 抄了生产代码 ② 绕过了接线）
        ⇒ ⇒ **判据必须从最外层入口进**（宿主实测 → 宿主函数 → 填充器 → 脚本），
        ⇒ ⇒ **每一层都要有至少一条判据从它的入口进**。
  - ⚠⚠⚠⚠⚠ **「本机」也必须选一个带 `tomllib` 的解释器**（§5.52）——
    对机早就有 `pick_remote_python`，**本机却没有** ⇒ **尺子不对称**：
    MBP 的**系统 `python3` 是 3.9**（无 `tomllib`）⇒ 用它跑探针 ⇒
    **路由表整段读不到**（`NO_TOMLLIB`）⇒ 而**探针自己不会红** ⇒ **静默降级**
    ⇒ 「读不到」被当成了「没有」⇒ **又一处「声明与执行之间的缝隙」**。
    ⇒ ⇒ **本机与对机用同一把尺子**（`pick_local_python` / `pick_remote_python`），
    **候选路径可注入** ⇒ 单测不依赖「这台机器装了哪些 python」。
  - ⚠⚠ **`policies` 整块在 omlxc 里没有运行时消费方**（§5.45 实测，omlc 全仓 grep）——
    `presets` / `fallbacks` / `ollama_fallbacks` / `resident_models` / `sampling_defaults` / `legacy_extensions`
    **只出现在 schema、migration、测试、文档里**；生产代码里**只有 `daemon/composition.py:1459` 读 `policies.idle_ttl_seconds`**。
    ⇒ **真正决定路由的是 `models` ＋ `placements` ＋ `backends` ＋ `nodes`**；
    ⇒ **兜底链不是 `policies.fallbacks`，是 `scheduler/planner.py` 的 `candidate_ids`（候选落点链）**；
    ⇒ ⇒ **那 3 条「名字对账」的红是死配置里的悬空引用** ⇒ **改它不影响运行时** ⇒ **假红会淹没真红**（第七十五版）。
- 算力层只读探针（**不写文件、只测已授权资产、不碰未授权**）：
  - `python3 scripts/compute_capability_probe.py` —— §4.4 算力角度的**第一个读数**：**五处**声明处对账（work-agent `config/assets.json` ＋ omostation `nodes.yaml`/`engines.yaml` ＋ local-ops `services.yaml` ＋ omlxc `config.toml` ＋ `ops_config.json` 的 bot 池）＋ **声明健康** ＋ **「能不能用」**
  - ⚠ **登记 ≠ 采集授权**（不变量 ①）：只测「域在 `in_scope_domains` 内 **且** `collection_policy == authorized_read_only`」的资产；其余**明确标「不测」**，一个都不碰。探针**自查**，万一碰了未授权的**退出码 3**（安全门禁）
  - ⚠ **域的边界优先于策略**：`domain` 不在范围内时，**即使写着 `authorized_read_only` 也不探**
  - ⚠ **差集才是真缺口**（§5.15 第十二版）：只在一处出现的机器 ＝ 别处没人知道它；「一台机器几个写法」用**明示的归一规则**算，**不猜**别名（⚠ **§5.40 订正**：跨库**现在有客观锚点**了 —— `config/machine-anchors.json` 把同一族钉在**物理身份**上；**没有锚点的族仍只算「编号对应」，不判定是同一台**）
  - ⚠ **「这台文件认识谁」与「执行池有几台」是两视图**（§5.39）：**执行池**＝ `bots_fleet` 里 `type == 'bot'` 的那些（**可派工容量**）；**认识的机器**＝ `nodes` ＋ `bots_fleet`（**权威清单里出现的全部机器**）⇒ 只拿执行池当「认识的机器」，会让一台**被移出执行池**的机器（bot-05：PBS 宿主）凭空变成「别处没人知道它」的**假差集**
  - ⚠ **矛盾判红、缺口不判红**：重复 `asset_id` / 授权了却没动作 ＝ **矛盾**（退出码 2）；TTL 过期 / 可达却没给动作 / `control`·`billing`·`backup` UNKNOWN ＝ **缺口**（不判红）
  - ⚠ **逐条观测新鲜度**（§5.40）：文件级 `updated_at` **会掩盖逐条过期** —— 今天改过那张表，不代表每条资产都是今天观测的 ⇒ **逐条 TTL 单独计数**（实测 **17** 条已超 24 h）；**没观测过（`observed_at` 为 null）≠ 观测过期** ⇒ 两档严格分开
  - `--probe-usability` 加测**已授权**资产的连通性（远端**只跑 `true`**，不读数据）；`--omostation-dir` / `--local-ops-dir` / `--omlxcd-config` 可注入路径（**CI 与本机读数必须一致**）
  - `--fail-on-registry-drift` 退出码 2 / `--fail-on-coverage-gap` 退出码 4；`--fail-on-declaration-drift` 时本机专属声明漂移即退出码 5
  - ⚠⚠⚥⚠▣⚠▣ **§5.88：接上第 14 面**（⚠ **声明 vs 本机读数**）—— ⚠ **5 条声明**：`compute_capability.declared_assets` / `authorised_assets` / `unauthorised_assets` / `one_place_assets` / `coverage_gap_total` ⇒ ⇒ ⚠ **§0.1 §4.4 那一行从「一个声明都没有」变成「每个数都有人核」** ⇒ ⇒ 📌 **§5.55：不新建探针 ⇒ 扩展它**
  - **登记**（可机检）：合同测试 **91 项**（⚠ **§5.100：84 → 91**（新增「**尺子必须读得全**」**7 项**：选择器跳过缺 `PyYAML` 的候选 · 缺 `PyYAML` 也换解释器 · 两个依赖都齐则不换 · 源码地板不许删 · 降级要点名注册表 · 全读得到则不标降级 · 降级必须带原因）；⚠ **§5.88：79 → 84**（新增「**接第 14 面**」**5 项**：白名单有那五个数 · 判定走共享实现 · 读数段接对了 · 读不到 ≠ 0 · 真实仓的数对得上）；⚠ §5.68：73 → **79**） · **变异 16/16 全被抓住**（§5.53 层 C1–C6 ＋ **§5.60 层 V82–V86** ＋ **§5.61 层 V94 1/1** ＋ **§5.68 层 V127–V130 4/4**） · 退出码 2 / 3 / 4 / 5
  - ⚠⚠⚥⚠▣⚠▣ **§5.100：尺子必须【读得全】—— 缺 `PyYAML` 也得换解释器** ——
    ⚠ **实测（mini）**：`/opt/homebrew/bin/python3.13` **有 `tomllib`、没有 `PyYAML`**
    ⇒ ⇒ ⚠ **旧口径只看 tomllib ⇒ 不重启** ⇒ ⇒ ⚠ **四张 YAML 注册表整层 `NO_PYYAML`**
    ⇒ ⇒ ⚠ **差集少报 2 台（`one_place_assets` 16→18 / `coverage_gap_total` 22→24）**
    ⇒ ⇒ ⚠ **而 §0.1 的声明恰好等于那个【降级读数】⇒ 假绿**（⚠ **MBP 三个解释器都有 PyYAML ⇒ 这条是 mini 专属**）
    ⇒ ⇒ ✅ **选择器现在要求两个依赖都齐**（⚠ **半套尺子比没有尺子更危险**）
    ⇒ ⇒ ✅ **`summary` 增 `reader_degraded` / `reader_degraded_registries`**（⚠ **读不到必须显式点名，不许静默**）
  - ⚠⚠⚠⚠⚠ **「本机」也必须选一个带 `tomllib` 的解释器**（§5.60 补齐）——
    `model_gateway_probe` 早在 §5.52 就有 `pick_local_python()`，**本探针当时没有**
    ⇒ **§5.52 的病在第二个探针上复发**：MBP 的**系统 `python3` 是 3.9**（无 `tomllib`）
    ⇒ 用它跑本探针 ⇒ **omlxc 后端表整层读不到**（`NO_TOMLLIB`）⇒ 而**探针自己不会红**
    ⇒ **静默降级** ⇒ **能力表从 6 处塌成 5 处**、差集少报 3 台机器
    ⇒ ⇒ **本探针自己选尺子**：缺 `tomllib` ⇒ **用选出的解释器重跑整个探针**
    （**不是**只换读 TOML 那一步 ⇒ 判据其余部分也依赖解释器版本 ⇒ 尺子要整个换）
    · **哨兵防环**（`WORK_AGENT_COMPUTE_PROBE_REEXEC`）· **候选清单与 `model_gateway_probe` 一致**（同一把尺子）
    · ⚠ **`NO_TOMLLIB`（尺子问题）≠ `UNREADABLE`（数据问题）** —— 混为一谈 ⇒ 静默降级（推广规则第一百一十版）
    · ⚠⚠⚠ **「重跑整个探针」只许发生在脚本入口**（§5.68 实测）——
      重跑用的是 `os.execve` ⇒ **它替换整个进程映像**
      ⇒ 有人**进程内**调 `main()`（**合同测试就是**）而当前解释器又**没有 `tomllib`**
      ⇒ ⇒ **调用方的进程被直接换掉** ⇒ **它后面的代码一行都不执行**、
      **退出码变成探针的退出码（常常是 0）**
      ⇒ ⇒ **测试套件「跑完了」却一行 summary 都没有** ⇒ **静默零比红更危险**
      ⇒ ⇒ **入口闸**（`_is_script_entrypoint()`）：**不是脚本入口 ⇒ 绝不换进程** ⇒
      退回当前解释器 ⇒ 那一层报 **`NO_TOMLLIB`（尺子问题）**，而不是换掉调用方
      ⇒ ⚠ **判据落在「换进程有没有被调用」上** —— 只断言「返回值是 False」**打不中真正的变异**
      （`os.execve` 失败时也返回 False ⇒ **等价变异**）
- 目标与愿景只读探针（**不写文件、只读源码文本推导仪表要什么**）：
  - `python3 scripts/goal_vision_probe.py` —— §4.8 目标与愿景角度的**第一个读数**：北极星**声明处对账**（同一组数字被 6 处各写一遍）＋ 环 I 闭合标志判定（**产出 ∩ 本人裁决 ∩ 据裁决改进**）＋ 闭合标志**仪表**与事件台账的 **schema 对账** ＋ bet 台账三轴分布 ＋ 目标 bet 的**登记处对账**
  - 实测：**北极星 6 处声明完全一致（0 漂移）**，三元组 = `2027-12-31` / `12 周` / `3 条`；环 I 闭合标志 **NOT_ESTABLISHED** —— 署名产出 **8** → 本人裁决 **0** → 据裁决改进 **0** ⇒ **合格记录 0**；连续达标周数 **0 / 12**
  - ⚠ **闭合标志永远测不出来**：仪表 `bin/bc-os/weekly-value-report.py` 找 `signal_event` / `outcome_event` / `events` 三张表，而事件台账**只有一张 `event_log`**（`event_type='Outcome.Human.v1'`）⇒ 仪表恒为 `unmeasured`，「连续 12 周」的计数器**从来没启动过**
  - ⚠ **判据不重新发明**：采纳率/状态公式**复用** `BET-Y1Q4-T4-03` 已有的仪表设计（`docs/superpowers/specs/2026-09-05-weekly-adoption-meter-design.md`），探针只回答「它今天测得出来吗」
  - ⚠ **仪表不止一个** —— 探针**普查** `bin/bc-os/` 下所有候选仪表并逐个对账，三态分类：**`READS_LEDGER_OK`**（读的是真实 schema）／**`SCHEMA_DRIFT`**（要的表从没有被写过）／**`NO_LEDGER`**（根本不碰事件台账，不是闭合标志的仪表）。实测 4 个候选里**只有 `north_star_meter_v2.py` 对得上** —— 而**设计文档点名的是对不上的那个**
  - ⚠ **权威采纳口径＝合格个人 episode**（Decision ＋ **Evidence** ＋ Outcome 三者齐备），**不是**「裁决事件条数」；判据**从 omostation 源码推导**（`personal_episode.py` 的常量与门槛），源码读不到时用**带标注的默认值**
  - ⚠ **事件类型名写着 `Human` ≠ 人做的**（§5.21）：探针新增 **`adjudication` 段** —— 逐条裁决事件判「**是不是人做的**」，四条可机检判据：① 载荷有 `review_duration_seconds` ② 载荷**没有**自动桥标记（`source`）③ Decision→Outcome 间隔 ≥ **人类反应下限**（默认 1 秒，**辅证**）④ Decision 的 `why_now`/`request_id` **不是测试**标记。实测台账里那 2 条 `Outcome.Human.v1` **一条都不是人做的**（1 条 Decision 标着「测试」、1 条来自 `scene-outcome-bridge` 硬编码 `accept`；两条 Decision→Outcome 间隔都 **< 1.2 毫秒**）⇒ **本人裁决的真实计数是 0**。⚠ **读不到台账 ⇒ 分母也报「未知」，不是 0**
  - ⚠ **「合格 episode」的真正判据是**规范链 12 段**（§5.25）：探针新增 **`canonical_chain` 段** —— 判据**从源码推导**（`personal_episode_helpers.py` 的 `leg_types` 顺序 ＋ `personal_episode.py` 的事件常量，**一个事件名都不硬编码**），四态判定 `UNRESOLVABLE`／`CANONICAL_CHAIN_EMPTY`／`NO_QUALIFYING_EPISODE`／`HAS_QUALIFYING_EPISODE`；**legacy 形态（`Episode.Decision.v1`／`Outcome.Human.v1`／`Evidence.LocalDraft.v1`）单列计数且**不让 episode 合格**（`omo_adjudication.py:73`：「legacy projection cannot qualify」）。实测台账 20 行里**规范链 12 段一段都没有** ⇒ 合格 0/3，**§5.18 的「决策 3 条」按规范链算是 0 条**。⚠ **读不到台账/读不到判据源码 ⇒ `UNRESOLVABLE`，不许报成「空」**；⚠ 本段**只验「齐备」，顺序/因果的细校验在 omo 环境**，探针只读 SQLite 验不了
  - ⚠ **采纳率必须与「严格判据下的人裁决数」并排**（§5.55）——
    实测（MBP）：`closure.adoption.adoption_rate=170.0`、`principal_outcomes=170`，
    而同一份输出里 `episodes.adjudication.human_verified=0`、`machine_authored=170`
    ⇒ **分子全是假的 ⇒ 整个比率作废**（推广规则第八十四版）。
    ⚠ **根因在写方**：`scene-outcome-bridge` 把**自动生成**的 `scene_outcomes`
    复制进台账的 `Outcome.Human.v1` 命名空间；**115 条 `actor='human'` 的署名裁决
    一条都没进台账** ⇒ 闭环判定的四个条件**全部来自面 1（`actor` 字段 = 自述）**，
    面 3（自称权威的事件台账）**未参与**。
    ⇒ 探针因此新增 `adoption.human_verified` / `adoption_rate_mixed`（**三态**）／
    `adoption.outcome_event` ＋ `closure.evidence_faces` / `closure.evidence_conflict`
    ⇒ **只报不拦**（不改正文判定、不加退出码）。
  - ⚠ **并排的两个数必须出自同一条 SQL 条件**（§5.55）——
    `audit_closure` 原来**写死** `Outcome.Human.v1`，而 `audit_episodes` 用
    **源码推导**的事件名 ⇒ 两个口径量的可能不是同一个事件类型
    ⇒ 现在两边**共用同一个推导值**（推广规则第九十八版）。
  - ⚠ **闭环判据改用权威面**（§5.56）——
    实测（MBP）：环 I 闭环判定原本只看面 1（`scene_outcomes` 的 `actor` 字段），
    而面 1 里那 **115** 条 `actor='human'` 记录 **100% 是测试夹具行** ——
    `~/Workspace/tests/test_scene_outcome_episode_bridge.py` 与
    `~/Workspace/tests/test_scene_outcome_value_v2_bridge.py` 直接调 `record_outcome()`，
    **只 hermetic 了台账**（`OMO_EVENT_LEDGER_DB` 指向 tmp），
    **`OUTCOME_LOG` 仍指向生产文件** ⇒ 污染直落生产证据面；
    并且它们**在台账里一条也没有**（写台账时用的是 tmp 库）。
    ⇒ ⇒ 探针改判据：**「本人裁决」只认权威面**（事件台账 + 四条「是人做的」判据），
    `actor` / `adjudication` / `revision_diff` 都降级为**自述**。
    ⇒ 读数变化（MBP）：`closure.verdict` **ESTABLISHED → NOT_ESTABLISHED**。
  - ⚠ **「本人采纳」的真口径 ＝ 内核落地行**（§5.56）——
    recorder 的**镜像行**（每条署名裁决都写一行，`source: scene-outcome-bridge`）
    是**按设计**的，**不是**本人裁决；**内核落地行** = 载荷带 **`feedback_id`** 的那种
    （recorder 源码 ＋ 另一个仓的 `~/Workspace/tests/test_scene_outcome_episode_bridge.py`
    的 `_kernel_outcomes()`
    + 复盘 `BET-Y2Q4-SH-5.3` **三处一致声明**）⇒ 探针新增
    `adoption.kernel_outcomes` / `mirror_rows` / **`adoption_rate_kernel`**。
    ⚠ 实测（MBP）：内核落地 **0** 条 / 镜像 **170** 条 ⇒ **本人采纳率 = 0.0**。
  - ⚠ **面 1 ↔ 台账要对账**（§5.56）—— 实测（MBP）：面 1 **391** 行，台账只接住
    **110** 个唯一对 ⇒ **链条本身是断的**；且 **391 行只有 313 个唯一对**
    （**78 行重复**）⇒ **jsonl 侧没有幂等键**（台账侧有 `idempotency_key`）⇒
    重复行会**虚增「署名产出」**。
  - ⚠ **矛盾判红、缺口不判红**：蓝图/台账/快照链**读不到**是**缺口**；声明处数值不一致 / 仪表 schema 对不上 / 台账样本数与实测不符 / bet 引用的路径在实物里不存在 ⇒ **矛盾**
  - `--fail-on-vision-drift` 退出码 2（声明处数值不一致，**或本方案擅自改了愿景**）／`--fail-on-ledger-drift` 退出码 3（台账样本数 ≠ 实测）／`--fail-on-meter-drift` 退出码 4（仪表与台账 schema 对不上）／`--fail-on-claim-drift` 退出码 5（bet 引用的路径在实物里不存在）；`--fail-on-declaration-drift` 时本机专属声明漂移即退出码 6
  - **登记**（可机检）：合同测试 **135 项** · 退出码 2 / 3 / 4 / 5 / 6 · **变异 70/70 全被抓住**（§5.55 层 **V63–V68 6/6** ＋ §5.56 层 **V69–V75 7/7**）
- 规划层只读探针（**不写文件、只读蓝图/台账/快照/cron 文本，不执行被检查的脚本**）：
  - `python3 scripts/planning_probe.py --mode all` —— §4.7 规划角度的**第一个读数**：**日历层**（Plan 日历到底是什么 · 今天在哪个窗口 · 台账窗口有没有按 A1 重同步 · 日历表自带的「唯一验收问题」列）＋ **读数层**（三个读数各自**是不是活的**）＋ **入口层**（Panorama Agent Brief 停更的**根因**）
  - ⚠⚠⚠ **「停更」与「从来没跑起来过」是两句话**（§5.57）——
    实测：`entry.interpreter_verdict` **mini = `TOO_OLD`**（`/usr/bin/python3` = 3.9.6 ⇒
    `from datetime import UTC` ⇒ `ImportError`）· **MBP = `OK`**（`/opt/homebrew/bin/python3.13`）；
    `entry.age_days` **mini = 32.26 天** / **MBP = 0.0 天**
    ⇒ ⇒ **「入口层停更 31 天」只对 mini 成立**，MBP 上它**今天刚产出过**（推广规则第一百零四版）。
  - ⚠ **bet 台账的「两机同一份吗」会随同步腐**（⚠ **实测（2026-10-25 · §5.101 重测）：两机已经是同一份** —— `3y-bet-ledger.yaml` 的 sha256 前 16 位 = **`f4fdddfdfe7419e0`**（两机相同）· **563 条 / done 554**）
    ⇒ ⇒ ⚠ **但它 2026-10-23 还是「两机不是同一份」（mini 544 / MBP 561）** ⇒ ⇒ ✅ **任何「台账里 N 条」的引用必须带机器 ＋ 带测量时刻**（§5.57 ＋ 推广规则第二百零五版）—— ⚠ **抄旧数就是抄了一个已经腐的数**。
  - 实测（mini，**2026-10-25 · §5.101 重测**）：日历层 = **`MARKDOWN_TABLE_IN_BLUEPRINT`**（**不是**可执行的日程源，就是蓝图里一张 markdown 表）· 蓝图自标战略时间 **`DESYNCED`** · 今天在 **Y1Q1** · A1 重同步 **NOT_RESYNCED** —— **台账把日历还没到的 Y1Q2/Y1Q3/Y1Q4（355 条 bet）记成了 done**；台账另有 **6 个窗口**在日历里**没有对应行**
  - ⚠ **三个「读数」里只有一个是活的**（判定 `ONE_LIVE_TWO_STATIC`）：① 台账 = **活的 yaml**（**563 条 / done 554**）· ② 目标覆盖 = **① 的一份快照**（`objective_coverage.source` 指的就是同一个 yaml；快照口径 **441/438** ⇒ **与实时台账矛盾**）· ③ 七域完成度 = **手写 markdown 里的字面百分比**
  - ⚠ **台账的机读出口是坏的**：`list --json` 用 `json.dumps(rows)` **没有 `default=`**，而 **383 条** bet 的 `done_at` 是 YAML `date`/`datetime` 对象 ⇒ **必崩**；`status` **也没有 `--json`** ⇒ 没有替代出口
  - ⚠ **入口层停更曾有【三层】原因**（判定 `SCHEDULED_BUT_WRONG_ARTIFACT`）：⚠ **①② 已于 #56 波修好**（① crontab 那条链**写的是别的文件** ⇒ 改由 launchd `agent-brief-materialize` 写 `agent-brief.json`；② cron 的裸 `python3` 解析到 `/usr/bin/python3`（3.9.6）⇒ 改用 `/opt/homebrew/bin/python3.13`）⇒ ⇒ ⚠⚠⚥ **③ 生产侧冻结（2026-10-27 已修好 · §5.110）**：⚠ **「搬运侧绿灯」不等于「链路活」** —— ⚠ `zhixing-projection-republisher` 每 5 分钟把**同一份数据**重新包一层（`data_observed_at_preserved: true`）⇒ ⇒ **revision sha 每轮都变、内容却冻结在 10-23** ⇒ ⇒ ⚠ **真凶是 `zhixing-projection-fullrefresh` 红了 266 轮（`checkout_or_child_dirty`）** ⇒ ⇒ ⚠ **根因：它的【对齐契约】比【复位序列】严**（`submodule update` 不带 `--force` ⇒ 复位不了「已在正确 commit 上的脏文件」）⇒ ⇒ ✅ **omostation PR #4908 已修** ⇒ ⇒ ⚠ **入口层年龄已从 2.84 天回到 0.02 天**（`measured_from 2026-10-26`）crontab 里那条 `*/5` 的链**确实 import 了产出方** `panorama-collect.py`，但**它自己写的是 `panorama_cache.json`**、不是目标产物 `agent-brief.json`；而且 cron 的裸 `python3` 解析到 **`/usr/bin/python3`（3.9.6）**，而 `panorama-collect.py` 需要 **Python 3.11**（`from datetime import UTC`）⇒ **每 5 分钟崩一次**
  - ⚠ **判据纪律**：**日志 mtime 与「日志文件在不在」都不是「cron 死没死」的判据**（脚本静默成功时 `>>` **不更新** mtime；`&&` 链尾重定向时前面失败就**根本不创建**文件）⇒ 探针判的是「**有没有调度在产出目标产物**」＋「**解释器版本够不够**」
  - ⚠⚠⚥⚠▣ **§5.101：三个读数【并列】时，每个数必须带【成色 / 出处 / 截至时刻 / 可比性】** —— ⚠ **B1 的题眼（§5.26）**：⚠ **「不同义、不混用」是对的，但「都是读数」是错的** ⇒ ⇒ ✅ **并列块**（`readings.comparison`）把三个数并排列出，**每个数标成色（`LIVE_YAML` / `SNAPSHOT_JSON` / `HANDWRITTEN_MARKDOWN`）＋ 出处 ＋ 年龄**
    ⇒ ⇒ ⚠ **两两之间能不能比，机检三条判据**：① **同源**（`objective_coverage.source` 指的就是台账那个 yaml）⇒ **`NOT_COMPARABLE` / `SAME_SOURCE_SNAPSHOT`**（⚠ **那不是两个独立读数**）② **不同义**（台账 = 工程产出量 · 目标覆盖 = 能力达成度 · 七域 = 基建成熟度）⇒ **`ORTHOGONAL` / `DIFFERENT_MEANING`**（⚠ **不许互相校验、不许相减**）③ 其余 ⇒ **`COMPARABLE`**
    ⇒ ⇒ ✅ **实测（2026-10-25）：三者之间「可比的读数对 = 0」** ⇒ ⇒ ✅ **并列块末行明写「不许把任何一个数与另一个相减或互相校验」**
    ⇒ ⇒ ✅ **`brief_block` 是给 Agent Brief 生产者的【可直抄块】**（⚠ **一份实现，两个去处** —— 推广规则第二百一十版）⇒ ⇒ ✅ **口径字典 `READING_MEANINGS` 可注入**（⚠ **否则「同义 ⇒ 可比」那条分支永远走不到 ⇒ 测不了**）
  - **登记**（可机检）：合同测试 **94 项**（⚠ **§5.101：57 → 78**，新增「**三读数并列层**」**21 项**；⚠ **§5.104：78 → 84**，新增「**launchd 判定层**」**6 项**；⚠ **§5.111：84 → 94**，新增「**生产侧判据**」**10 项**）· **变异 16/16 全被抓住**（⚠ **§5.101 层 `s5101` S01–S11** ＋ ⚠ **§5.104 层 `s5104` S5104_01–S5104_05 共 5 点**；⚠ **命令：`python3 scripts/mutation_harness.py <repo> s5101`**；⚠ **⚠ 历史上的「27/27」来自 §5.96 收编之前的 `/tmp` 临时轮次 ⇒ 仓内从没有过那批变异集 ⇒ 今天跑不出来 ⇒ 按推广规则第二百五十五版，只登记【今天能重跑】的那个数**） · ⚠ **刻意不加退出码**（遵守「不再加门禁」）
- 治理层只读探针（**不写文件、不改配置、不执行被检查的脚本**，只编译不运行）：
  - `python3 scripts/channel_probe.py --mode all` —— §4.9 环 II 闭合标志「**bin 与调度入口数下降**」的**可复现性** ＋ **活通道普查**（每条排程条目判「它到底能不能真跑」）
  - 实测（mini，**2026-10-25 重测 · §5.86**）：⚠ **旧口径整体作废** —— 声明的 `38 launchd + 812 bin + 9 调度器` **三个分项没有一个可复现**（launchd 全量 **52** · crontab **4** · bin 全文件 **2031** · py **862** · 带可执行位 **614**）⇒ ⚠ **连「launchd 可复现（38）」这句本身也已腐**
  - ⚠⚠⚥⚠▣⚠▣ **§5.86：接第 14 面 ＋ 口径定死**（推广规则第二百四十五／二百四十六版）—— ⚠ **白名单只有一条**：`channel.statically_dead_entries` → `('reachability', 'statically_dead_count')` ⇒ ⇒ ⚠ **契约 =「排程里不许有静态不可达的条目」= 0**（⚠ **一条每 5 分钟崩一次的 cron，在通道数里算一个，却一次都没成功过**）⇒ ⇒ ⚠ **「通道数」本身是趋势读数**（排程入口 mini **31** / MBP **77**）⇒ ⇒ ⚠ **只报、不作声明** ⇒ ⇒ ✅ **复用已有的 `--plan`**（⚠ **不另开 `--plan-doc`** ⇒ **两个参数指向两份文档就是一处分叉**）⇒ ⇒ ⚠ **声明漂移只进报告层、不进退出码**
  - ⚠ **「通道数」数的是条目，不是活着的通道**：**60 条排程条目里 6 条静态不可达** —— cron 的裸 `python3` 解析到 **`/usr/bin/python3`（3.9.6）**，而脚本要 **Python 3.11**（模块级裸 `from datetime import UTC`）⇒ **每条一次都没成功过**（其中 `scene-signal-poller.py` 是**工作日 9–18 点每 15 分钟**）
  - ✅ **launchd 侧是干净的**：11 个指向 `.py` 的作业**全部用绝对路径**（3.11–3.15）⇒ **是 cron 的问题，不是 launchd 的**
  - ⚠ **判据纪律**：**被 `try/except ImportError` 兜住的 `from datetime import UTC` 在 3.9 上是好的** ⇒ 静态判据用 **AST** 分清「有没有被兜住」（推广规则第二十三版）；**`uv run` 自带解释器** ⇒ 不用系统 python 判它；**语法层检查必须无条件跑**（不能被别的判据短路 —— 第四十四例）；**声明值必须锚定「首格就是通道数」那一行**（方案里多行提到通道数）
  - ⚠⚠⚠⚠ **cron 的搜索路径必须可注入**（§5.52）—— 判据要是读**硬编码的**
    `/usr/bin:/bin:/usr/sbin:/sbin`，那它就**依赖这台机器的 `/usr/bin/python3`
    是什么版本**（macOS **3.9.6** ⇒ 判「太老」· Ubuntu **3.12** ⇒ 不判）
    ⇒ **同一条断言在两台机器上一个绿一个红** ⇒ **测的是机器，不是行为**。
    ⇒ ⇒ `audit_reachability(..., cron_path=..., launchd_path=...)` **两个路径都能注入**
    （默认值不变 ⇒ **运行时行为零变化**）；⚠ 这条断言**以前根本没进过 CI**，
    是 §5.52 把它接进 CI 时**当场抓出来的**。
  - **登记**（可机检）：合同测试 **51 项**（⚠ §5.86：**39 → 46**；⚠ **§5.108：46 → 51**，新增「**`$HOME` 必须被展开**」**5 项** —— ⚠ **实测的假红：`os.path.expanduser()` 只认开头的 `~` ⇒ 脚本明明在却判「找不到」**；⚠ §5.86新增「**第 14 面接线**」**7 项** —— 白名单只有一条 · 读数段真的递下去 · 判定走共享实现 · 报告里真的有第 14 面 · **不另开 `--plan-doc`** · **声明漂移不改退出码** · **渲染是共享那份**）· **变异 16/16 ＋ §5.52 层 V62 1/1 全被抓住** ＋ **§5.86 层 S01–S05 共 5/5** · ⚠ **刻意不加退出码**（遵守「不再加门禁」）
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
  - **Studio 维护与 release builder 合同**（§5.94–§5.95 / §5.102 gateway monitor）：`python3.13 -B -m unittest tests.test_studio_maintenance` 当前 **64 项**；其中 `ReleaseBuilder` 合同 **24 项**，钉住 12 文件 exact release 可补写缺失 review manifest、既有 6 文件 exact release 可补齐 6 个 gateway 文件、partial gateway 拒写、不覆盖既有文件/manifest、manifest 写失败无残留、源漂移零写入、新 release manifest 失败无 target、copy 校验失败整体回滚；`FreshReleaseContract` 合同 **12 项**，钉住 health/snapshot/gateway 必须分别使用精确 manifest、gateway fresh 与既有安装均为 `python + model_gateway_probe.py --mode offline --json`，错误组合或 argv 形状在任何安装写入前拒绝。构建器仍不部署、不切换 release、不触碰运行态。
- **本地镜像 CI 的完整命令**（CI 跑的就是这两条，交 PR 前本地跑一遍可省一轮往返）：
  `python3 scripts/project_check.py` ＋ `python3 -B -m unittest discover -s tests -p "test_*.py"`
  （`-B` 必带；`discover -s tests -t .` 在本仓会报 `Start directory is not importable`）
- **CI 的 run 长时间不出现时不要干等**（2026-10-23 实测）：本仓的 Actions 会出现
  「`push` 事件不产生 run、PR 的 `head.sha` 不更新」的卡死状态 ——
  判据是 `gh api repos/<owner>/<repo>/actions/runs?branch=<branch>` 里**查不到该 commit 的 run**
  （不是 `queued`，是**根本没有**）。
  此时**换一个新分支名重新开 PR**（`git push origin <sha>:refs/heads/<新分支>` → `gh pr create`），
  `pull_request` 事件会正常触发并出 run；旧的 PR 直接 close。
  ⚠ 别把「PR 的 `head.sha` 还停在旧 commit」当成推送失败 —— 用 `git ls-remote` 核对远端分支真实指向。
- **解释器版本**：CI 的 `Project checks` 用 Python 3.13 跑 `tests/test_studio_native_benchmark.py`；该套件依赖 `asyncio.timeout`（3.11+），在 macOS 默认的 `/usr/bin/python3`（3.9.6）下会**整体跳过并给出原因**，不产生失败结论。其余套件 3.9 可跑；要覆盖该套件请用 `python3.13 -B -m unittest discover -s tests -p test_studio_native_benchmark.py`。`ops/studio/` 的脚本在 3.9 与 3.11+ 均可运行。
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
  卡片 SSOT **2 行 vs 36 行** · agent cell **读不到 vs 359** ·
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

## Security

- `.secrets/`、`preseed/*.seed`、`*.iso` 已 gitignore；私钥只留 MBP，`.secrets` 权限 600
- 单位业务数据不进本体系任何节点；worker 协议层拒收 `unit-restricted` / `home-private`
- 改 PVE 防火墙文件（`/etc/pve/firewall/*.fw`）**必须先跑 `scripts/security/pve-fw-backup.sh`** 留副本，并在 `tasks/PROGRESS.md` 登记改动原因；**agent 不得在没有备份和登记的情况下直接写这些文件**（2026-10-21 00:20 一次无备份的直写导致 `101.fw` 出向被全封，至今无法判定是有意加固还是误配）
- 跨域通道（家庭↔单位↔云）未经明确批准不建立；未获许可不跨网路由/桥接/代理/转发
- vmbr1 迁移并验收隔离前，worker 不暴露到管理网之外
- 危险动作先获批再执行：`wipefs` `mkfs` `lvremove` `vgremove` `pvcreate`、分区清除、磁盘初始化、PVE 重装、VM 删除、`rm -rf`、改 `/etc/network/interfaces`、防火墙批量清空、关系统审计、SSH root 公网访问、刷固件/内核、一键脚本、全局 Codex 配置覆盖
- 默认只读：动硬件/网络/访问控制/软件/外部系统前，先给出「目标 + 执行路径 + 影响 + 命令 + 备份条件 + 回滚 + 验证」，等用户对**具体动作**批准
- 不把「建议」升级为「已完成」；不报告未实际执行的成功
