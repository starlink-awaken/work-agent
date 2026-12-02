# Studio 配置与操作

节点`ai-infer-01`，Apple M5 Max / 64GB；物理推理后端由既有omlxc/AetherForge后续接管。本仓不新增生产模型网关或OMO writer。

## 已安装与配置

日常软件、iTerm/Zsh、编辑器、Git及按需容器环境的后续补齐见[Studio工作站说明](../../docs/STUDIO_WORKSTATION.md)；声明式安装清单为`workstation.Brewfile`，增量用户配置入口为`configure-workstation.py --apply`。

- Apple CLT、Homebrew 7.0.9、uv 0.12.23、Python 3.12.15、Node 24.22.0 LTS、Git、gh、jq、ripgrep、tmux、现代rsync、shellcheck、Poppler、Pandoc、Bun。
- Chrome、iTerm、VS Code与中文/Python/Ruff/Remote SSH扩展、LM Studio（标准`/Applications`位置，已初始化）、oMLX 0.6.4、Tailscale 1.104.1。
- Codex 0.163.0、Claude Code 2.1.303、OpenCode 1.19.3。账户认证未从其他主机复制；仓库使用专用deploy key，读写权限仅本仓。
- 防火墙与隐身模式开启，FileVault/SIP/Gatekeeper保留；AC防休眠、断电自动恢复、上海时区。macOS 27.0.1更新需要重启，尚未执行。
- 依赖精确锁见`requirements.lock`，软件来源/校验见`toolchain.lock.json`；运行事实另见交付回执。

## 服务与代理

| 用户LaunchAgent | 用途 |
|---|---|
| `com.local.work-agent.studio-proxy` | Studio通过受限SSH密钥连接mini，在本机127.0.0.1:7890借用mini代理；支持断线重连 |
| `com.local.work-agent.studio-omlx` | oMLX原生CLI；历史安装端口18080，当前观察端口8000，配置策略为2并发、48GB内存上限 |
| `com.local.work-agent.studio-health` | 配置每15分钟写本地健康回执，无通知；已迁user域并观察到单次900秒自然周期 |
| `com.local.work-agent.studio-snapshot` | 每日03:15追加配置快照，无自动清理 |

Ethernet/Wi-Fi系统HTTP/HTTPS代理与终端环境均使用7890；Node开启环境代理。LAN与本机目标绕过代理。mini必须保持开机、网络与Clash运行。SSH密钥仅允许转发mini的127.0.0.1:7890，禁止shell与其他端口。

Tailscale已登录并通过SSH核验。用户LaunchAgents依赖用户登录；FileVault冷启动仍需解锁，未验证重启后的全无人值守恢复。

2026-10-20T15:19:39Z读回：后端仍为原PID61661；health仅增加`LimitLoadToSessionType=Background`并从gui/501迁到user/501，URL为`http://127.0.0.1:8000/v1/models`。首次RunAtLoad自动生成新HTTP200回执；此前GUI定时请求被on-demand-only模式挂起。15:34:47Z延后读回runs1→2/exit0，新回执相隔900.149047秒、HTTP200，该窗口没有手动触发。只验了单次自然周期，跨登录/重启和长期稳定性仍未验证。[接入计划](../../docs/V34_WORKSPACE_INTEGRATION.md#健康监控已迁域单次900秒自然周期已观察)记录审查、备份及验收。这次迁域没有改变backend或snapshot。

## 模型与使用

oMLX同时扫描内置模型目录和外盘`/Volumes/SHAREDMODEL/lmstudio`，内置目录优先，同名默认模型保持原副本。外盘现发现41个模型条目；LM Studio索引52个本地条目，格式支持分别验收。

已有库的`Qwen3.6-27B-MLX-4bit`复制到Studio内置盘：15文件/16.08GB，逐文件散列与源一致。目录名不代表已验证的上游版本，原始revision尚未建立。默认16K上下文、4K最大输出，关闭远程代码信任、自动模型回退和图形App自启服务；小型0.6B模型隐藏。

当前管理入口为`http://127.0.0.1:8000/admin`；桌面“Studio模型管理”快捷方式已于2026-10-20T15:34:21Z仅修正URL，保留原名和644模式、备份旧文件；15:35:17Z读回新文件及admin200。未通过UI打开验收；原安装器的地址默认值仍需修正。内置27B与外盘Ornith 9B各通过7项历史合成检查，包含模型目录、算术、中文、JSON、未知模型拒绝、SSE和双并发；尚无真实业务质量、长期稳定性、能耗/P95或生产网关准入验收。

oMLX应用包的代码完整性校验通过，但Apple公证未建立，spctl拒绝图形App可用签名；未关闭Gatekeeper或删除隔离属性。实际运行并验证的是包内原生CLI，不声称图形App首次打开已通过。

## 目录和部署

| 用户目录下路径 | 内容 |
|---|---|
| `Project/work-agent` | Git源码；运行服务不追随任意工作树编辑 |
| `.local/share/work-agent/releases/<SHA>` | 固定源码pin，健康/快照服务从此启动 |
| `.local/share/work-agent/venv` / `tools` | Python依赖与Node等工具 |
| `.local/share/work-agent/models` | Studio本机模型副本 |
| `.config/work-agent` | 私有环境与依赖锁，目录700/文件600 |
| `.omlx` | 原生配置；认证字段不导出 |
| `Library/Application Support/WorkAgent` | 运行回执、配置快照与变更前备份 |
| `Library/Logs/WorkAgent` | 日志 |

辅助Python安装脚本要求Python 3.12；mini系统Python 3.9不用于执行安装助手，需使用`uv run --python 3.12 --no-project python <脚本>`。`health.py`/`snapshot.py`由`.local/share/work-agent/venv`（Studio实测3.12.15）启动；`verify-node.py`/`configure-workstation.py`属上述辅助脚本。`benchmark-native-route.py`依赖`asyncio.timeout`（3.11+），低于该版本会**立即报错退出**而不是产出看似正常的错误基准。

`bootstrap-system.sh`和`install-system-apps.sh`已由用户在本机管理员认证后执行；无需重复执行。`bootstrap-user.py`增量加载PATH；`configure-omlx.py`只管理审阅字段，备份原值。`install-monitor.py --only health`保留已安装固定pin、Env、session及实际加载域，不切换release；无差异时不写文件、备份或重载，真正有差异才经审查加`--replace`；`install-backend.py --engine omlx --model-name Qwen3.6-27B-MLX-4bit --extra-model-dir /Volumes/SHAREDMODEL/lmstudio --replace`只在后端配置需要变更时执行。重新配置`configure-omlx.py`时同样传`--extra-model-dir /Volumes/SHAREDMODEL/lmstudio`；目录缺失会拒绝变更。不要无故重启已加载模型。

## 备份与恢复

Studio配置快照是追加副本。mini的`com.local.work-agent.studio-pull-backup`每天03:30拉取，`pull-backups.sh`仅`--ignore-existing`，验证SHA，无delete/prune。已实际在隔离目录恢复配置文件。范围不含私钥、模型权重、完整原生认证配置或整机恢复；NAS/P10异地备份仍未验证。

系统变更前原值在`Library/Application Support/WorkAgent/backups/`，恢复时逐项核对，不做全局reset。Shell备份为`.zprofile.pre-work-agent`/`.zshrc.pre-work-agent`。暂停本仓服务前先查询精确标签的实际加载域（`gui/$(id -u)`或`user/$(id -u)`），再对确认的域及完整标签执行`launchctl bootout <已核实的域>/<完整Label>`，保留plist和日志；代理停用前先恢复系统与终端代理，否则联网会受影响。模型生产回退由原生omlxc/AetherForge治理流程处理。

外置盘与扩展坞迁移见[存储计划](../../docs/STORAGE_LAYOUT.md)，已完成实际迁移、mini路径切换及接盘后的功能检查。

## 原生路由基准候选

`benchmark-native-route.py` 是离线审议中的验证入口，不安装服务、不创建SSH、不读取生产配置；默认只检查。使用已有Python3.13依赖环境与明确的原生检出，避免`.pth`加载旧副本。例如在本机已存在的依赖环境中运行：

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/xiamingxing/Workspace/projects/omlxc/.venv/bin/python3 -B ops/studio/benchmark-native-route.py --workspace /Users/xiamingxing/ws-v34-goal04-20261020 --check-only --fixture-tests
```

这里的路径是本轮审阅位置示例，不是安装路径声明；移动检出后应显式更新参数。check-only检查导入根、源码摘要和既有依赖；fixture使用MockTransport，不发送真实推理。native fixture须显式原生检出；标准库环境中的跳过不算通过。

真实执行须另行显式`--inference`，并提供已核实的Studio backend私有UDS、`--expected-source-digest`、5分钟内且至少12GiB可用内存的外部前检、`--prerequisite-bindings`。后者绑定WP-301所依赖的HW-P0/WP-008真实七字段回执路径/SHA与有效期，不能用本工具fixture收据补造。文件检查不是正式Broker授权，也不证明全Goal前置条件已经满足。

预算固定1次warm、1次单路、1组双路；每请求最多128输出token，流读取预算最多120秒，流清理及各资源清理分别最多等待2秒，所有并发层上限2。流预算不是完整调用的硬截止；清理超时只证明已请求取消，不能证明资源或远端解码已停止。所有请求经过候选AF→omlxc→oMLX链，候选无云provider或fallback、不启动完整production composition或数据库。TTFT计首个非空content（含空白），包括路由与后端等待；decode速率保持未知，另报的全请求completion速率含等待、reasoning、传输和有界流清理。缺失usage与原生补零无法区分时token及速率均为null，不能用流事件数代替token。此入口不交付P95、冷启动、完整ABI、生产准入或远端取消确认。

原生接入与未满足的前置条件见[接入计划](../../docs/V34_WORKSPACE_INTEGRATION.md)。真实Studio基准仍NOT_RUN，候选源码与独立fixture审查不能替代现场验收。

## 源码维护合同

端口声明、自定义值覆盖、health-only维护、fresh固定release来源及仅维护工作台入口见[Studio维护说明](../../docs/STUDIO_MAINTENANCE.md)。这些是源码合同，不自动修改现有安装或继承历史周期验收。

## 本地备份校验与回执边界（源码加固，未代表下发）

`pull-backups.sh` 保留无参数同步入口与 `WORK_AGENT_STUDIO_SSH`、
`WORK_AGENT_STUDIO_BACKUP_ROOT`。同步仍须遵守原授权、执行窗口和源版本约束；
修复源码不证明 mini 已下发，也不证明两台 Studio 已恢复。远端固定路径仍是
`.local/share/work-agent/config-snapshots/`（保留 bootstrap 创建的原软链契约）。
SSH 固定 `StrictHostKeyChecking=yes`、`UpdateHostKeys=no`、`BatchMode=yes`、
`ConnectTimeout=12`；未知或变化的主机密钥必须在原信任流程中处理，工具不自动接纳。
目标只接受 SSH alias 或 `user@host`；需要跳板或端口时在已有 SSH config 中声明。

只验证已有历史配置包，不发网络请求或更新业务文件：

```bash
bash ops/studio/pull-backups.sh --verify-only --root "$HOME/Backups/studio-work-agent"
```

stdout 为 JSON，成功退出 0，缺失、损坏、不可读、超时退出非 0；失败没有部分成功数。
根必须已存在且不是软链。验证仅检查平面目录中每个 `*.tar.gz` 与对应
`*.tar.receipt.json` 的 basename、正规文件类型及 SHA-256；保留旧 writer 的 receipt
格式，不要求补造机器身份。拒绝路径逃逸、链接、FIFO、冲突、单边产物、畸形 receipt；
receipt 上限 64 KiB，目录上限 10,000 项，archive 以 1 MiB 分块 hash，整个只读校验
由子进程限制为 30 秒。大包/慢存储可因此超时，超时不等于损坏。verify-only 不 mkdir、
chmod、写回执、修改包或运行 SSH/rsync；读取可能按文件系统策略更新 access time。

同步依然 `rsync -a --ignore-existing`，只接收根目录的 tar.gz 与 receipt，
不删除、不 prune、不覆盖既有包。关闭 rsync 的权限/owner/group 与目录时间传播，
不改已有目录权限；新目录用私有 umask 创建。先验证已有状态，再传输，再完整验证；
任何失败都不更新旧 `last-sync.json`，已拉到的追加文件留待人工处理，不自动修复坏包。
传输上限 300 秒，整个同步子进程上限 360 秒。成功回执经同目录 fd 绑定的私有临时文件、
flush/fsync 和 atomic replace 写入；非正规或变化的目标拒绝替换。

`last-sync.json` 只证明“本地 archive 与 receipt 摘要一致”，不能证明源可信、完整覆盖、
独立物理故障域或可恢复性：相应字段为 `UNKNOWN`/`UNPROVEN`。
本次同步只记 `restore_validation_performed=false`，不再写全局 `restore_drill=NOT_RUN`；
旧历史回执不迁移。health 读取的原 `second-host-backup.json` 路径不变，有限字段仅作为
receipt 自报，新鲜状态为 `RECENT_BACKUP_RECEIPT_UNVERIFIED`；缺失恢复字段为 `UNKNOWN`，
畸形、不可读/超时、未来或过期时间各自降级，不因回执异常退出整条 health。

备份入口的完整依赖是同一源码树中的 `ops/studio/pull-backups.sh`、
`ops/studio/backup_pull.py`、`scripts/_bounded_read.py`，以及 Bash、Python 3.9+
标准库；只有真实同步需要系统 rsync、SSH 与已可信的 SSH config/known_hosts。
不能只复制 shell 入口部署。health 仍自包含有界读取实现，沿用原发布单元的
`ops/studio/health.py`、`ops/studio/studio_config.py`、`config/studio.json` 三文件依赖集合；
不依赖新备份 helper，不改变原 HTTP/pmset 行为，也不改源冻结或发布清单。
