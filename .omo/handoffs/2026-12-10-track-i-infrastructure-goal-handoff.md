# Track-I 基础设施 Goal Handoff

- 日期：2026-12-10（Asia/Shanghai）
- Goal：Genesis 基础设施专业组织独立建设与持续运行
- Goal 状态：**PAUSED**（由创造者明确要求暂停）
- 当前身份：Track-I / Infrastructure Codex
- 战略责任：B01 Creator Office 负责整体协调；B03 Infrastructure Director 负责基础设施专业组织。
- 服务变更权：各实际服务属主保留对应平台的权威变更权限；Track-I 的协调角色不扩大底层权限。

## 1. 暂停点与当前决定

本轮创造者选择：**暂停 J03 外盘模型导入，准备 Model 卷挂载保护**。随后要求暂停整个 goal。收到暂停要求后，隔离候选基线刷新工作已停止。

现役设备没有因本轮被改动：没有导入模型、改 oMLX 设置、重载/重启服务、编辑 LaunchDaemon、挂载/卸载/格式化卷、重启机器或运行模型推理。没有提交、合并或推送候选。

本文件创建时的暂停状态已被创造者 2026-12-14「继续吧」指令取代。当前 goal 正在继续；恢复后已刷新相关实时状态与授权。除带新观察时间的补记外，本文较早设备事实仍是历史快照，不能当作当前状态。

## 2. J03：128GB Studio / `unit-mac-04`

### 后续现场复核（2026-12-12 17:11 CST）

本次读数补充并更新上方 12 月 10 日快照，不改变“外盘导入暂停”的决定：

- `/Volumes/Model` 仍挂载，APFS UUID 仍为 `74AFF121-F175-4001-BC1B-41108B19DB9B`。
- `127.0.0.1:8000/health` 返回 healthy，报告默认模型 `MiniCPM5-1B-MLX`、5 个模型、0 个已加载模型。认证目录 `/v1/models` 返回 401；未读取凭据或响应正文，因此没有证明外盘模型已进入目录或可推理。
- 系统 LaunchDaemon `com.local.work-agent.studio-omlx-headless` 当前 `active_count=0`、`spawn scheduled`、`last_exit_code=1`、累计 `runs=1799`。占据 8000 端口的 PID 56783，其父进程链来自 12 月 11 日 SSH 会话，不是该系统 LaunchDaemon；健康响应不能证明受管服务正在运行。
- 当前 settings 的 `model_dirs` 同时包含内置目录和 `/Volumes/Model/models`，但 `model_dir` 仍为内置目录、`default_model` 字段为空。已安装 runner SHA-256 为 `25cac5ea639748b86b65fcef8635e0d3b2807ae63678dfc4ac2f8334a6da3976`；其前置条件要求 `model_dirs` 精确等于仅内置根，与当前双根配置不符。这是源代码条件与现场状态相符的失败原因诊断；没有捕获到对应 traceback，故不称为已由异常日志直接证明。
- `com.work-agent.model-volume-mount` 最近一次读数为未运行（间隔式任务）、累计 6188 次、上次退出码 0。此次没有触发或修改它。
- 没有改配置、读取认证目录、加载模型、重启/停止进程或服务，也没有测试冷启动、TCC、外盘读取和缺盘恢复。

证据：[J03 运行平面分叉现场读回](/Users/xiamingxing/Project/work-agent/.omo/evidence/tracki-unit-mac04-j03-runtime-split-live-readback-20261212T1711CST.json)。

下一步仍需在明确的生产操作授权下，先恢复并验证受管 internal-only 服务生命周期；外盘导入保持暂停，直到挂载保护、认证目录映射、MiniCPM5 默认保持及回退均可实际验收。不得通过手工 SSH 子进程的健康响应代替 LaunchDaemon 验收。

### 隔离候选交付（2026-12-12）

- 已在 `/private/tmp/work-agent-j03-mount-guard-20261210` 的独立分支 `tracki/j03-mount-guard-20261210` 提交 v2 fail-closed 启动候选：`15aa3ef feat(j03): preserve fail-closed Model guard candidate`。候选及对应独立 Review、离线验证记录一并提交；未 push、合并、安装或部署。
- 既有验证记录为 11 项离线测试通过及独立代码复核 APPROVE（候选级）。候选在外部模型根配置下先做有界卷身份/模型文件清单探测，随后因缺少经批准的认证目录映射合同而 fail closed，不会调用 oMLX 启动；它不证明 TCC、外盘模型发现、推理、冷启动、缺盘恢复或当前 LaunchDaemon 已修复。
- 当前候选 worktree 仍有 v1 与其他未提交审查文件，须保留。此前 Fleet Ops 候选工作树 `/private/tmp/fleet-ops-j03-model-mount-retry-20261210` 也仍独立存在且带未提交修改；两个候选不可混为一项，也不可清理或覆盖。
- 本轮尝试通过 Orca 向 B03 发送状态时，因会话未提供 `ORCA_TERMINAL_HANDLE` 被拒绝；没有借用其他终端身份、没有假报 ACK。恢复协作时须从有效 Orca sender 入口重发状态和请求。

### 现场观察（2026-12-10 15:03–15:08 CST）

- Model 卷当前挂载：UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，挂载点 `/Volumes/Model`。
- 机器上有两个不同的模型运行平面，不能混为一谈：
  - 原生 oMLX system daemon `com.local.work-agent.studio-omlx-headless` 在 `127.0.0.1:8000` 运行。认证只读 catalog 显示默认模型 `MiniCPM5-1B-MLX`，原生模型根为 `/Users/xiamingxing/.local/share/work-agent/models`；外盘 Model 根未加入原生 catalog。
  - 旧的集群/legacy `com.omlx.resident`、`com.omlx.gateway`、`com.omlx.autostart` 均在运行，进程从 `/Volumes/Model/omlx` 取运行文件，通过 localhost SSH forced command 启动。故不能说外盘未使用；也不能据此推断 native Qwen 已指向外盘。
- 当前挂载守护 `com.work-agent.model-volume-mount` 是 system LaunchDaemon，声明 `RunAtLoad=true` 和 60 秒周期。实装 helper 先看挂载点，再用 `diskutil info` 查 UUID；若卷不可用就结束；三项外盘依赖服务按 `RunAtLoad` 启动，并配有 `KeepAlive SuccessfulExit=false` 和 `WatchPaths`。
- 冷启动顺序仍未被证明。当前服务运行只说明本次观察时点可用。特别是依赖服务若因卷未挂载而以成功码退出，`SuccessfulExit=false` 不会因此保证重试；`WatchPaths` 也不是已验证的挂载到达保证。

### 隔离候选

- 工作树：`/private/tmp/fleet-ops-j03-model-mount-retry-20261210`
- 分支：`tracki/j03-model-mount-retry-20261210`
- 候选最初基线：`f6308774721bc1a33733f25275184e57ef3bee7b`
- 记录时该分支落后当前 `origin/main` 13 个提交。因此虽经独立代码复核 **APPROVE / WATCH**，仍不是可直接集成的最新基线；刷新基线的后续工作在暂停时已中断。
- 修改范围：`hosts/unit-mac-04/omlx/`、已有部署入口 `scripts/sync_omlx_volume.sh`，以及现有 plist 清单合同 `tests/test_omlx_service_stack.py`；未新增测试。
- 候选方案：新建只按登记 UUID 操作的挂载守护；给三个 legacy runner 增加卷身份、路径、最小配置可读性前置检查；对 `diskutil info`、`diskutil mount` 和配置读使用有界子进程；不确定的超时/错误 fail closed；未回收子进程通过 root-only `/var/run/work-agent/` PID+命令锁阻止后续周期重复触碰磁盘；部署脚本以 staging、备份、安装、加载及回滚事务处理 bundle，并先启挂载守护。
- 最新静态检查通过：shell 语法、plist lint、`git diff --check`。没有行为测试，也没有 macOS 冷启动、真实外盘卡 I/O、TCC/SSH 内容读取或现场回退验收。
- 复核遗留 MEDIUM：同一命令的 PID 复用无法完全区分，采取 fail-safe 会造成保守阻塞、需人工恢复；行为覆盖缺失；冷启动/TCC/真实外盘 I/O/回退仍待实测。LOW：运行中拔盘后的持续检测不在该启动守护范围。

证据：

- [J03 现场运行平面与挂载状态](/Users/xiamingxing/Project/work-agent/.omo/evidence/tracki-j03-unit-mac04-model-mount-and-runtime-split-live-20261210T1508CST.json)
- [J03 认证 catalog 只读回执](/Users/xiamingxing/Project/work-agent/.omo/evidence/tracki-j03-unit-mac04-omlx-authenticated-catalog-live-20261210T1503CST.json)
- [挂载保护候选说明](/private/tmp/fleet-ops-j03-model-mount-retry-20261210/.omo/evidence/j03-model-volume-startup-guard-candidate-20261210.md)
- [独立代码复核](/Users/xiamingxing/Project/work-agent/.omo/evidence/j03-model-mount-retry-candidate-review-code-review.md)

## 3. Track-I 当前工作包状态

以下是近期证据摘要；只作续接索引，不替代各权威仓库的任务状态。状态均须恢复时刷新。

| 工作包 | 最近证据/状态 | 未完成事项与边界 |
|---|---|---|
| **J01 Fleet Ops / 网络服务健康** | `unit-mac-03` 的普通 Fleet Ops cron 每 5 分钟执行；13:54 证据显示 host snapshot 为 36 台且较新。 | `cycle.sh` 当前 dirty，且没有 `unit_endpoint_health` / `service_health_monitor` 调用；周期性服务健康发布缺口仍在。普通节点 UP 不等于网络服务健康。要先确定实际属主和最新源码，再做获准的隔离集成。证据：[J01 periodic cycle](/Users/xiamingxing/Project/work-agent/.omo/evidence/tracki-j01-mac03-periodic-cycle-current-cron-and-sampler-gap-20261210T1354CST.json)。 |
| **J02 Bot-02/03 Worker 可靠性** | 14:54 只读复核：两台 `worker.service` 活跃，Tailnet/LAN `/health` 均 200，空闲；服务以 root 运行。 | 多项 systemd 隔离未启用，task isolation 字段缺失，端点监听/访问面仍需按最新报告复核。隔离候选未部署，Worker 未获正式准入；不得把健康 200 当成安全验收或准入。证据：[J02 live readback](/Users/xiamingxing/Project/work-agent/.omo/evidence/tracki-j02-bot02-03-live-systemd-and-dual-path-health-20261210T1454CST.json)、[listener/firewall readback](/Users/xiamingxing/Project/work-agent/.omo/evidence/tracki-j02-bot02-03-listener-and-host-firewall-readonly-20261210T1457CST.json)。 |
| **J03 Studio Model/oMLX** | 见第 2 节。12 月 12 日现场确认卷挂载，但健康接口由 SSH 会话子进程提供；系统 LaunchDaemon 无活跃实例，runner 内置根前置条件与双根 settings 不匹配。认证目录、模型加载及推理未验证。 | 导入保持暂停。需按授权恢复并验收受管 internal-only 服务，再刷新隔离候选基线；之后才可评估挂载守护、TCC/读取、外盘模型发现、默认模型保持、冷启动和缺盘恢复。不得把手工进程健康响应或历史 restricted canary 当作生产资格。 |
| **J04 记忆中心物理环境** | `unit-mac-02` 14:42 只读证据：memory-hub 两个 loopback API 均 200；memory store 在系统 Data 卷；外部 MODEL-STORE 卷只读挂载；launchd plist 在但对应 jobs 未加载；cron 每 5 分钟运行维护脚本。 | 专用记忆数据卷、远程 Tailscale Serve、独立备份/恢复和冷启动仍未证明。不得凭 loopback 200 宣称数据耐久或正式纳管。证据：[J04 physical readback](/Users/xiamingxing/Project/work-agent/.omo/evidence/tracki-j04-unit-mac02-memory-hub-physical-readback-20261210T1442CST.json)。 |
| **J05 备份与恢复** | 2026-12-12，按已批准的四证前置完成临时验证 VM 99110 清理：VM 配置、两块 LVM 卷及防火墙文件已移除；随后 MBP 经严格 SSH 对 `exec-host-01` 做只读复核，确认 VM/配置/LV/PVE 卷/防火墙文件均不存在，源 VM 101 仍运行。 | PBS 快照 prune 未做，仍需单独权限；Time Machine 首备、NAS 原生计划、独立故障域及应用级恢复仍未证明。清理验证 VM 不等于完成备份恢复验收。证据：[清理回执](/Users/xiamingxing/Project/work-agent/.omo/evidence/tracki-j05-vm99110-cleanup-completed-20261212T1310CST.json)、[清理后现场复核](/Users/xiamingxing/Project/work-agent/.omo/evidence/tracki-j05-vm99110-cleanup-live-reverify-20261212T1656CST.json)、[NAS empty targets](/Users/xiamingxing/Project/work-agent/.omo/evidence/tracki-j05-nas-backup-live-empty-targets-20261210T1435CST.json)。 |
| **J06 / D0 基础设施证据** | 本轮未执行新的 LIFE-01/02 或 D0 任务。 | 不能从当前设备健康、candidate review 或本 handoff 推断正式 D0、数字生命履职或 OMO Task/Grant/Claim 已成立。恢复后由 Track-A 的原生治理权威提供具体任务与授权；Track-I仅提供物理、网络、服务和恢复证据。 |

## 4. 组织、权威与协作边界

- Track-I 继续负责 Fleet Ops、节点/服务/卷事实、网络与故障域、Tailscale 身份/访问、oMLX 物理资源、NAS/PBS/Time Machine、Worker 环境与隔离、配置漂移、回滚及可靠性证据。
- B01 负责战略协调；B03 负责基础设施组织。外部工程派工已交由 AGY 日常协调，但 Track-I 不等待其额度或工程队列才能做自身已授权的基础设施工作。
- 不创建新的任务权威、运维台账、Dispatcher、记忆权威或观察台。Fleet Ops 和各被管理平台继续维护自身真实源；OMO Task/Grant/Claim 仍归 Track-A/OMO 权威。
- Tailscale 在线/ACL、DNS、Service 和设备标签都不自动赋予主机登录、OS 管理或服务写权限。任何跨层变更需具体对象、服务属主、独立恢复路径和回退。
- 聊天中曾出现临时 Tailscale API/auth key。handoff 不保存密钥值；恢复时应在 Tailscale 管理权威检查其撤销/过期状态，不能把聊天历史当凭据存储。

## 5. 工作树与文件保护

- work-agent 主仓 `/Users/xiamingxing/Project/work-agent` 位于 `main...origin/main`，存在既有脏改和大量 untracked `.omo/evidence`、`Plans`、`deliverables` 等文件。本 handoff 只新增于 `.omo/handoffs/`；不得 `reset`、`clean`、批量格式化或清理这些内容。
- J03 隔离候选工作树 `/private/tmp/work-agent-j03-mount-guard-20261210` 已有 v2 本地提交 `15aa3ef`，但仍有 v1/审查文件未提交；Fleet Ops 候选工作树 `/private/tmp/fleet-ops-j03-model-mount-retry-20261210` 也有未提交候选修改，且远端主线已大幅前进。暂停期间不要清理、重置或混合这两个 worktree。
- 原 Fleet Ops 主 checkout 有自身 dirty 状态；按原团队协作边界保留，不在暂停 handoff 中改写。
- 2026-12-12 收尾提交只纳入本 handoff 的 J05 状态及对应清理/复核证据；本次补充 J03 现场读回及其 JSON 证据。提交不包含 push、merge 或生产部署授权。

## 6. 恢复后的最短续接顺序

1. 等创造者明确恢复 goal；再次确认时间、设备在场与最新维护窗口。
2. 先读本文件和 J03 最近实测回执；检查 `work-agent` 当前分支/脏状态、Fleet Ops 主 checkout，以及候选工作树，不清理任何已有状态。
3. 在新的隔离工作树从**最新** `origin/main` 建立刷新候选；逐文件移植当前 reviewed diff，检查上游改动和目标文件冲突。旧基线候选保留为历史证据。
4. 根据服务属主及适用测试规则补齐确定性行为覆盖；重新运行静态检查并安排独立只读复核。不能把上次 APPROVE/WATCH 延伸到新基线版本。
5. 若候选仍可采纳，先准备具名恢复路径、安装前后状态采样、受控安装与回滚步骤；另行取得具体生产安装/维护窗口授权。仅检查部署脚本不等于安装。
6. 安装后先验挂载守护和错误行为，再安排有人可恢复的冷启动测试；只有验证 external volume 识别/身份/读取、三个 legacy 服务按预期恢复、native oMLX仍保留 MiniCPM5 默认，才考虑继续模型导入。
7. 单独评估 J01 和 J02 的当前属主工作区与授权；J04/J05以真实数据属主、独立故障域及恢复窗口推进。一个工作包阻塞不应停止无依赖工作。

## 7. 尚未完成/不可宣称

- 无生产挂载保护已安装或已启用的证据。
- 无最新基线集成；候选未提交、未合并、未推送。
- 无行为测试、实机冷启动、外盘卡 I/O、TCC、现场回退验收。
- 无本轮模型导入、native Qwen catalog 映射或 formal model qualification。
- J05 临时验证 VM 99110 已清理并经现场复核；PBS prune 仍未执行，Time Machine 首备及应用级恢复仍未完成。另无 J02 Worker 正式准入、J04 独立记忆备份或 J06/D0 结果。
- 本文件和它引用的快照不是自动更新读面。恢复后以 Fleet Ops/服务权威的当前状态为准。

## 8. Goal resumed and J03 live confirmation (2026-12-13 CST)

创造者已恢复基础设施 goal。2026-12-13 00:03 CST 经严格 SSH 只读复核，获批的 Mac-04 内置 oMLX 恢复目标仍成立：system LaunchDaemon `com.local.work-agent.studio-omlx-headless` 为 running、active_count=1、PID 83487，持有 `127.0.0.1:8000`；认证 API `/api/status` 与 `/v1/models` 均 HTTP 200，发现两款内置模型，当前 loaded=0。设置仍仅指向 `~/.local/share/work-agent/models`，`model_fallback=false`，默认模型未改。Mac-04 `/Volumes/Model` 仍挂载（UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`），但没有加入原生 oMLX model_dirs；`com.omlx.server` GUI LaunchAgent 当前未加载。

本次仅远端只读复核，没有重启、加载模型、推理或改设置。`runs=2171`、`last_exit_code_field=3` 是历史字段；当前进程仍运行并持有监听。此前日志中存在无时间戳的 `Address already in use` 行，无法一一归因，保留为未解释的历史故障。当前服务恢复不等于模型可推理。外盘导入、启动保护安装、模型加载及冷启动/缺盘恢复继续暂停，需各自满足授权与验收条件。详见 [J03 新鲜读回](../evidence/tracki-j03-mac04-internal-omlx-restored-live-20261212T1603Z.json)。

下一步优先查看刷新后的 J03 挂载保护隔离候选和内部模型可用性；不改变现役配置、不加载模型，也不碰其他脏工作树。J02 生产 canary 仍待明确批准，故只推进隔离候选/契约完善，不改 Bot 服务。

## 9. J03 refreshed mount-guard candidate review (2026-12-13 CST)

在 `/private/tmp/work-agent-j03-mount-guard-refresh-20261212`（基线 `e92babe`）复验刷新候选：隔离单测 11/11 通过，`git diff --check` 通过。独立只读复核认定新增的活锁恢复说明与 `flock` 继承机制一致，禁止删除活锁、强制卸载、误杀其他 oMLX 进程或未经维护决策重启；发现验证说明使用旧绝对 worktree 路径后，已改为仓根相对指令，并由复核者确认该项解决。当前候选结论为 WATCH / APPROVE，仅限隔离候选保存。

剩余低优先级限制：可移动卷发生真实不可中断 I/O 卡死时，运维恢复流程尚未现场演练。故候选仍不能安装生产；外盘导入、设置改动、服务重启、模型加载/推理、TCC 与冷启动/缺盘恢复仍未授权或未验收。精确摘要与范围见 [J03 候选复核证据](../evidence/tracki-j03-mount-guard-refresh-candidate-review-20261213T0010CST.json)。

## 10. Fleet Ops snapshot authority recheck (2026-12-13 CST)

2026-12-13 00:15–00:16 CST 只读复核确认，周期采集器在权威 hub `unit-mac-03` 正常运行：`cycle.log` 记录 16:15:06Z 完成采集（30 up、`bwg2` 与 `compute-i9-01` down、2 skipped），16:15:36Z heartbeat age 10s；权威 `state.json` mtime 为 00:15:26 CST，字节数 95,529。直接在 hub 执行 `maintenance_check.py` 得到 `snapshot=FRESH`、age 98.7s、`PASS=0 PENDING=24 BLOCKED=14 INVALID=0`。

之前在 `home-mac-01` 执行维护检查读到的 `STALE` 来自其本地副本（mtime 2026-12-03 21:02:26 CST，68,949 bytes）。该主机配置 `host=control-01`、`hub=unit-mac-03`，而 `tools/cycle.sh` 合同规定非 hub 只转交心跳、不产生权威采集快照。因此这次不是周期采集器停摆；没有改调度、同步、采集范围或权威状态。最新回执：[Fleet Ops 权威与本地副本对账](../evidence/tracki-fleetops-hub-authority-vs-mini-stale-cache-20261213T0016CST.json)。

## 11. J01/J03 live refresh and Track-I coordination (2026-12-13 CST)

只读复核时间 2026-12-13 00:26 CST。J03 `unit-mac-04` 可经 SSH 到达；受管 `com.local.work-agent.studio-omlx-headless` 当前运行，Mac-04 本机 `127.0.0.1:8000/health` 返回 healthy，默认模型为 `MiniCPM5-1B-MLX`。`/Volumes/Model` 当前挂载，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`；原生 oMLX 的 `model_dirs` 与 `model_dir` 仍仅指向内部模型目录。此次未改配置、重启服务、加载模型、执行推理或安装挂载保护。外盘导入和冷启动/缺盘资格仍未完成。

J01 权威 Fleet Ops hub `unit-mac-03` 的 `state.json` 最近修改时间为 00:25:27 CST；直接运行维护检查显示 `snapshot=FRESH`、age 67.8s、`PASS=0 PENDING=24 BLOCKED=14 INVALID=0`。该读数不代表生产采纳或全节点通过。J02 本轮无生产变更；worker 生产 canary 仍未获准。

最新只读证据：[J01/J03 刷新读数](../evidence/tracki-live-j01-j03-refresh-20261213T002654CST.json)。已在既有 Genesis 协作邮箱追加 B01 状态及 B03 下一验收请求：`genesis-collaboration/mailbox/orchestrator-to-b01/tracki-infra-status-and-b03-next-acceptance-20261212T162654Z-001.json`。消息已按现有 envelope 要求验证并落入邮箱；当前没有 ACK 证据。Orca 当前会话缺少自己的 sender terminal，且 Bot item 写入拒绝非 Bot 会话；未冒用 Bot 身份，也未修改已有事项。

状态维持 ACTIVE。下一步在等待 ACK 的同时，继续 J01/J03 不依赖跨组织决策的只读资格工作；生产设置、外盘导入、模型加载、服务安装/重启和网络权限变更均不在本次动作范围。

## 12. J03 internal default model inference qualification (2026-12-13 CST)

2026-12-13 00:32–00:36 CST 经严格 SSH 对 unit-mac-04 做了两次短回环请求，目标仅为现行默认内置模型 MiniCPM5-1B-MLX。第一次使用 4 个输出 token 时 HTTP 200 且原生返回 model_load_duration=1.8s，但可见内容为空（reasoning 消耗输出预算）；第二次显式关闭 thinking、上限 16 token，HTTP 200，返回 4，实际输出 1 token，响应约 0.05s。由此确认这台机器现役 headless oMLX 可以冷态加载当前内置默认模型并完成一次本地推理；它不证明机器重启后的冷启动恢复。

推理后 /health 仍 healthy，loaded_count=1、current_model_memory≈638 MB；lsof 确认 8000 端口仅监听 127.0.0.1。系统内存读数 free 63%、swap 已用约 5.6 GB；没有请求前同口径基线，不能把 swap 用量归因于本次加载。授权 API key 只从受保护的原生设置在目标进程内存读取，未输出或进入 argv。没有改配置、路径、权限或服务启动方式。

外置 /Volumes/Model 仍挂载但未加入原生模型根；外置目录发现、外盘模型加载、缺盘行为及重启恢复仍未验证。最新回执：[J03 实际推理与 J01 新鲜度](../evidence/tracki-j03-inference-and-j01-refresh-20261213T003624CST.json)。J01 unit-mac-03 当前快照仍新鲜（00:35:25 CST，95,729 bytes；维护检查 PASS=0 PENDING=24 BLOCKED=14 INVALID=0）。

协作状态增量已追加到既有 B01 mailbox：`tracki-infra-j03-inference-status-20261212T163624Z-001.json`，引用前一条请求并附本次证据；截至观察时仍无 ACK。

## 13. J03 external Model volume identity refresh (2026-12-13 CST)

2026-12-13 00:44 CST 经严格 SSH 对 `unit-mac-04` 只读复核：`/dev/disk7s1` 以 APFS 挂载到 `/Volumes/Model`，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，容量约 1.9 TiB、已用 1.0 TiB、可用 894 GiB；按路径调用 `diskutil info -plist /Volumes/Model` 本次退出码 0。此前一次相同路径查询报告 `Could not find disk`，现已恢复成功，但原因未查明。只枚举 `models/` 下的即时报名，未读取模型配置或权重。

当前原生 oMLX settings 仍仅包含内置目录 `/Users/xiamingxing/.local/share/work-agent/models`，`model_fallback=false`；JSON 无 `default_model` 字段，运行健康接口先前读到的 MiniCPM5 默认状态与该字段分开记录。外盘候选 v2 的 `--probe-external-volume` 会打开外置元数据及权重分片，因此本轮没有在生产机执行。候选仍是隔离态；本读数不证明外盘模型已被 oMLX 发现、加载、可推理或可冷启动。

证据：[J03 Model 卷身份只读复核](../evidence/tracki-j03-model-volume-live-identity-refresh-20261213T0044CST.json)。外盘导入仍暂停，挂载守护未安装，真实不可中断 I/O 卡死恢复未演练。

## 14. J01 periodic Fleet Ops network/service health live readback (2026-12-13 CST)

2026-12-13 00:46 CST 在权威 hub `unit-mac-03` 只读复核：crontab 每 5 分钟以 `/bin/sh` 运行 `~/Project/fleet-ops/tools/cycle.sh`；`state.json` 更新于 00:45:27 CST（95,792 bytes），服务健康快照更新于 00:45:43 CST（708 bytes）。最近 `unit_endpoint_health` 与 `service_health` 事件均为 `ok`/rc=0。当前三个登记端点 `infra-net-01-coredns`、`infra-ops-01-coredns`、`infra-net-01-ops-https` 均为 `PASS`，当前回执 `delivery_failures=0`。本机 `cycle.sh` 和 `service_health_monitor.py` SHA-256 与 hub 部署副本逐字一致。

这证明 J01 的当前周期采样在运行，不证明全舰队可用、故障切换、故障状态下通知送达或 World Observatory 正式采纳。Fleet Ops 本地 checkout `main` 为 `833c70d`，相对 `origin/main` 显示 ahead 53 / behind 139；本轮未在该仓执行合并、重置或其他写入。证据：[J01 周期健康采样现场复核](../evidence/tracki-j01-hub-periodic-network-health-live-20261213T0046CST.json)。

## 15. J01 isolated candidate full offline validation (2026-12-13 CST)

在已有 `/Users/xiamingxing/Project/fleet-ops-worktrees/2026-12-06-network-health-cycle` 候选工作树运行 Python 3.13 定向监控测试，12/12 通过；`make check` 通过，`generated/` 与清单同步。第一次 `make test` 共 706 项，其中 705 通过、1 跳过，另有 `test_root_owner_is_allowed` 的临时子进程超过 20 秒而报错。单项复跑用时 0.338 秒通过；第二次整套 `make test` 用时 68.953 秒，706 项通过、1 跳过。超时原因未确定，不记为已修复。

该候选工作树仍有 `tests/test_service_health_monitor.py`、`tools/cycle.sh`、`tools/service_health_monitor.py` 的 staged/unstaged 修改，本轮未改写、提交或部署它们。已有独立审查记录为 APPROVE，但没有记录当前混合暂存/工作区差异的内容摘要，因此不把该审查扩展为逐字节绑定的当前版本批准。详见：[J01 候选验证回执](../evidence/tracki-j01-network-health-candidate-validation-20261213.json)。

## 16. J01 isolated replay-time and malformed-result repair (2026-12-13 CST)

独立复核在候选中发现 pending 回执重放会使用当前时间重记告警生命周期，以及非字符串检查结果可静默跳过。已在现有隔离候选中修复：pending 与当前快照均将源端 `observed_at` 传入告警发送/解决；时间戳缺失或非法时拒绝重放；注册检查的 null/非字符串结果计入 unknown 且不 resolve。新增四项保护测试，Python 3.13 定向套件 16 项通过，`py_compile` 与暂存/工作树 `git diff --check` 均通过。

候选工作树 `codex/network-health-cycle` 仍有三个文件的 staged/unstaged 差异；暂存摘要保持 `7f9597b1…`，HEAD→工作树摘要 `f3f87f50…`。没有 stage、commit 或部署。修复后的完整差异正在独立复核；之前的 review 不适用于新摘要。此前全套测试回执仍为 706 passed/1 skipped，但另一次初次超时原因未知，未宣称已修复。详情：[J01 replay 修复验证回执](../evidence/tracki-j01-network-health-replay-fix-validation-20261213T0107CST.json)。

## 17. J01 second independent review and remaining candidate blockers (2026-12-13 CST)

对修复后候选的第二次独立复核绑定到 `git diff HEAD --binary | shasum -a 256` 摘要 `f3f87f50…`，结论 WATCH / REQUEST_CHANGES（无 HIGH/CRITICAL）。原两个实质缺陷已闭合；另确认三个 MEDIUM：损坏的 endpoint result row 应按 unknown 处理而不抛错；需要补 bool/非数值/±inf 时间戳测试；周期调用合同测试不应依赖多行命令空白。已交由限定工作者在同一隔离候选修复，之后需对新摘要再做独立复核。暂存区保持 `7f9597b1…`。无合并、服务安装或生产部署。详见：[J01 二次独立复核](../evidence/tracki-j01-network-health-second-independent-review-20261213T0111CST.json)。

## 18. J01 final isolated candidate validation (2026-12-13 CST)

第三次独立只读复核与本机复算绑定到完整 HEAD→工作树 SHA-256 `196f2dade3fe127017fdcce347963c34dafa18434e5d4f8ebda06418f69c987a`，给出 CLEAR / APPROVE；无剩余 HIGH/MEDIUM。原暂存区摘要仍为 `7f9597b1…`。18 项 service-health 定向测试通过，`py_compile` 与 diff checks 通过；完整 `make test` 为 712 passed / 1 skipped（69.729s），`make check` 通过。候选保留三文件 staged/unstaged 差异；没有提交、合并、安装或部署。

此结论仅是隔离候选代码复核/离线验收。它不证明当前生产服务运行、故障通知/回切现场验收、World Observatory 消费合同完成或生产部署已批准。B01/B03 接收与下一项正式消费验收点仍待 ACK。详情：[J01 最终候选验收回执](../evidence/tracki-j01-network-health-final-candidate-validation-20261213T0116CST.json)。

## 19. J01 live periodic snapshot after candidate review (2026-12-13 CST)

2026-12-13 01:16:17 CST 对 `unit-mac-03` 权威服务健康 JSON 做只读复核：快照 mtime 为 01:16:17，observer=`unit-mac-03`；三个登记 endpoint（两台 CoreDNS 与 ops HTTPS）状态均为 PASS。该 JSON 不含 `delivery_failures` 字段，所以此查询不证明通知成功/失败。只证明这三个 endpoint 的周期快照在读时新鲜，不证明全舰队、故障切换或告警投递。证据：[J01 review 后现役周期状态](../evidence/tracki-j01-live-post-review-refresh-20261213T0116CST.json)。

## 20. J02 current worker readback and exact candidate review (2026-12-13 CST)

MBP 于 01:23 CST 通过固定主机密钥的 Tailnet SSH 对 `unit-bot-02/03` 做只读复测：两台 `worker.service` 均 active/running、User=root、NRestarts=0；本机 `/health` 均报告正确 worker_id、`lb-task/0.1`、running=0、queued=0。部署中的 app/unit SHA 仍为 `4e6eea40…` / `d997b446…`，与隔离候选不同，确认生产服务未采用隔离候选。未提交任务、重启服务或修改主机。

隔离 worktree `/private/tmp/work-agent-task-isolation` 的当前候选 SHA 为 app `107b835a…`、测试 `238547c9…`、workflow `2b6587c2…`，对应 2026-12-12 临时 systemd denylist 演练回执及本轮独立只读复审 `CLEAR / APPROVE`。本轮 26 项定向测试通过，`scripts/project_check.py` 与 `git diff --check` 通过。结论仅适用于隔离候选源码与离线验证；不构成 Worker 准入或生产安装许可。

仍需解决的明确阻塞：生产 task 专用非 root 身份及附加组/ACL/socket 基线未建立；生产 unit 仍以 root 运行且 isolation guard 未启用；API 仅有有界文本输出，没有持久工件引用/上传合同；任何生产集成仍需具体维护操作授权、独立恢复路径、回退及目标机重验。J02 证据：[当前节点与候选复核](../evidence/tracki-j02-current-readback-20261213T0123CST.json)。

## 21. J05 PBS-to-MBP append-only sync and sampled hash verification (2026-12-13 CST)

补跑既有 `scripts/sync-backups.sh`，源端 preflight 通过，回执 `SYNC_OK`；MBP 获得 2026-12-12 的 QEMU 101、QEMU 102 与 LXC 110 归档，以及 `pve-etc-2026-12-13.tar.gz` 主机配置归档。脚本用 `rsync --ignore-existing` 追加，不删除源端归档或覆盖 MBP 文件。

随后运行 `pve_backup_integrity_audit.py --sample-size 3 --json`，三份最新日归档的源端/本地 SHA-256 均匹配；三份归档通过 `zstd -t`，共解码 6,629,892,608 bytes。`pve-etc-2026-12-13.tar.gz` 通过本地 tar 成员表读取。两端归档名集合为 22/22 共有，远端独有归档为 0；MBP 有 18 份源端已轮转的旧 QEMU 归档，因此覆盖态为 `local_retention_only`。最新归档时间均为 2026-12-12，MBP 最新归档年龄约 0.11 天。该结果验证最新日三份样本与本地副本逐字节一致、压缩流可解码，不表示对全部 40 份本地归档全量重哈希，也不证明 PBS prune、所有归档的应用级恢复或物理异地故障域。详情：[J05 同步与三归档哈希证据](../evidence/tracki-j05-pbs-sync-and-three-archive-hash-20261213T0154CST.json)。


## 15. J03 approved internal oMLX recovery target rechecked (2026-12-13 CST)

创造者批准恢复 Mac-04 内置 oMLX 服务后，于 2026-12-13 01:59 CST 经严格 SSH 做只读复核。目标状态已经存在，因此未重复写入设置、未创建含 API 凭据的设置副本，也未重启服务。system LaunchDaemon `com.local.work-agent.studio-omlx-headless` 为 running、active_count=1，PID 83487 持有 `127.0.0.1:8000`；`/health` 返回 HTTP 200。认证 `/api/status` 与 `/v1/models` 均返回 HTTP 200，status 为 `ok`，API 报告默认模型 `MiniCPM5-1B-MLX`，目录有两项。原生 `model_dirs` 仅为 `/Users/xiamingxing/.local/share/work-agent/models`，`model_fallback=false`；设置中没有 `default_model` 字段，默认选择以认证 API 返回为准。

`launchctl` 仍显示历史 `runs=2171`、`last exit code=3`；当前服务为运行状态，但该历史字段原因仍未解释。外置 `/Volumes/Model` 未加入原生模型根。本次没有加载/卸载模型、发起推理、改启动策略、导入外盘模型或验证重启恢复。

证据：[J03 获批目标现场复核](../evidence/tracki-j03-mac04-internal-omlx-approved-state-live-20261213T0159CST.json)。


## 16. J04 memory-hub live read and store permission narrowing (2026-12-13 CST)

2026-12-13 02:01 CST 经严格 SSH 对 `unit-mac-02` 做只读现状核验：记忆存储 `store.json` 位于内部 Data 卷，大小 11,099 bytes；`MODEL-STORE` 仍以只读方式挂载，不是记忆专用卷。两个网关进程由 `xiamingxing` 运行，分别监听 `127.0.0.1:8090/8091`，两个 `/api/memory/status` 均 HTTP 200、版本 0.10.0、`raw_events=5`、`theta_docs=4`。对应 LaunchAgent plist 在磁盘，但没有匹配的 launchd job；观察到每五分钟运行的 `maintain.sh` cron，它不是独立备份。没有读取记忆记录正文。

发现 `store.json` 原 POSIX mode 为 `0644`，而网关进程属主均为 `xiamingxing`。依据创造者此前允许直接修复已确认的问题，仅将该单文件收紧为 `0600`；未改目录、ACL、文件内容、服务或调度。变更后两个只读状态接口仍为 HTTP 200，回滚命令为对该精确文件执行 `chmod 0644`。这项权限读数不证明其他账户实际能穿过 macOS TCC 读取文件。

独立备份/恢复、专用记忆数据卷及冷启动仍未证明；没有选择或写入备份目标，因为当前记录未确认适用的独立故障域及授权。证据：[J04 现状与权限收紧回执](../evidence/tracki-j04-unit-mac02-live-and-store-permission-fix-20261213T0201CST.json)。


## 17. J04 runtime privacy and backup destination facts (2026-12-13 CST)

在前次将 `store.json` 单文件收紧后，继续核验同一 `memory-hub/runtime` 下的 `.bak-l3`、身份映射及服务日志。它们也曾为 `0644`；同一运行账户持有全部文件与目录，因此将这个精确的 `runtime/` 树收敛为目录 `0700`、普通文件 `0600`。不跟随 symlink（树内无 symlink），未读任何文件内容。用显式绕过代理的本机 GET 复测，8090/8091 两个状态端点均 HTTP 200、`ok=true`、版本 0.10.0。

备份目标只读复核：Mac-02 `tmutil destinationinfo` 为 `No destinations configured`，无运行中的 Time Machine 备份。NAS `unit-nas-01` 的 Btrfs `/volume1` 容量 11 TB、已用约 41 GB；现有 PVE、fleet-state、models-archive 目标目录均为空且 root:root 0755，`xiamingxing` SSH 用户无目录写权限、无免密 sudo。NAS 上另有属主私有的 `/home/xiamingxing`（位于同一 `/volume1` 数据卷，11 TB 可用），可作为单独主机的候选落点；但 at-rest 加密未知，且仍属于同一 NAS/站点故障域。NAS `syncbackup_serv.service` 当前 active、enabled=disabled；未发现可见的 OS 级备份 timer/cron，UGOS 原生计划未核验。

没有把记忆数据复制到 NAS，也未改现有 NAS 目录权限或调度。待决操作是是否批准仅备份 `runtime/mos/store.json` 到 NAS 用户私有目录，做 SHA-256 与临时目录文件级还原校验；该操作不包括 identity-map、日志、剪枝或生产恢复。状态及证据：[J04/J05 备份落点现读](../evidence/tracki-j04-j05-backup-destination-current-readback-20261213T0207CST.json)。

## 18. J01 live periodic cycle refresh (2026-12-13 CST)

2026-12-13 02:13:52 CST 经 `unit-mac-03` 只读复核，五分钟 cron 仍以 `/bin/sh` 调用 `~/Project/fleet-ops/tools/cycle.sh`；该当前部署文件在 checkout `8b54b20` 下相对工作树干净，SHA-256 为 `0cef28074b3c8985ea48552032c31b26dc2ecc1c4f71935f42712ebfdb7cb449`。周期入口明确调用 `unit_endpoint_health.py --sample` 与 `service_health_monitor.py`。

实际服务快照 mtime 为 02:10:39 CST、采样年龄约 193 秒；observer 为 `unit-mac-03`。三条登记服务记录均为 `PASS`：两条 CoreDNS 的 address/TCP/UDP 检查通过，ops HTTPS 的 address/HTTPS/TLS expiry 与 gateway liveness/readiness 检查通过。独立 endpoint 快照 mtime 为 02:10:06 CST；列出的 6 个 worker/PBS 端点均为 `UP/VERIFIED`。周期日志末尾记录 18:10:37Z 的 `SAMPLED` 事件。

这是现役周期写者及其当前快照的正向证据；不证明故障注入时的告警投递、WAN/DNS 接管、全舰队可用或 World Observatory 正式采纳，也不构成对其他隔离候选的生产授权。本次没有更改 Fleet Ops、服务配置或网络。证据：[J01 周期采集现场复核](../evidence/tracki-j01-live-periodic-cycle-refresh-20261213T0213CST.json)。

## 19. J03 authenticated runtime catalog mapping refresh (2026-12-13 CST)

2026-12-13 02:21 CST 对 `unit-mac-04` 进行只读复核：系统 LaunchDaemon `com.local.work-agent.studio-omlx-headless` 为 running、active_count=1；`/health` 为 HTTP 200，`loaded_count=1`，实际默认模型为 `MiniCPM5-1B-MLX`。设置仍只含内置模型根，`model_fallback=false`。历史 `last exit code=3` 字段仍存在，但当前实例处于运行状态。

通过只读 OpenAPI 与认证 GET，确认 `GET /admin/api/models` 返回模型记录含 `id`、`is_default`、`loaded`、`model_path`、`source_path`。无认证 `GET /v1/models` 返回 401；使用现存凭据只在 Authorization Bearer 请求头内完成读取，未记录或输出凭据值。目录显示 MiniCPM5 为默认且已加载；Qwen 条目当前映射到内置盘、未加载。由此解决了候选对“接口能否提供模型路径及实际默认值”的未知项；并未证明外盘配置下同一接口返回的路径、外盘 TCC/LaunchDaemon 访问、外盘模型可加载或重启恢复。

隔离候选仍 fail-closed；没有写现役设置、启动外盘模型、修改 LaunchDaemon、重载服务或读取模型权重。下一步是在隔离候选中设计并独立复核受界限的启动后目录/default 验证和失败停止/回退；只有这套候选闭环通过后，才重新评估是否需要具体生产安装批准。证据：[J03 认证目录与当前映射](../evidence/tracki-j03-mac04-authenticated-catalog-current-mapping-20261213T0221CST.json)。

## 20. J03 creator-approved internal-only service recovery verification (2026-12-13 CST)

创造者批准将 Mac-04 受管 oMLX 服务恢复为仅使用内置模型目录。实施前复核发现目标配置已经生效：`model.model_dirs` 仅含 `~/.local/share/work-agent/models`，`model.model_dir` 指向同一目录，`model_fallback=false`，设置文件权限为 `0600`。受管 LaunchDaemon `com.local.work-agent.studio-omlx-headless` 当前 `running/active_count=1`；PID 83487 自 2026-12-12 23:22:48 CST 运行，且本机 `127.0.0.1:8000` listener PID 与之相同。

`/health` 返回 200/healthy，默认模型 `MiniCPM5-1B-MLX`，已加载 1 个。认证 catalog 确认 MiniCPM5 是默认且已加载，模型路径存在并位于内置模型根内。`launchctl` 仍显示 `last exit code=3`，该字段是历史退出值；与当前 running 状态并存，本次不据此判定故障或清除历史。由于授权目标状态已存在，本次没有备份或写设置、加载外盘模型、修改启动项、重载或重启服务。外置 Model 导入仍暂停；冷启动、外盘推理和缺盘恢复仍未验收。详情：[Mac-04 内置模型服务批准状态复核](../evidence/tracki-j03-approved-internal-omlx-state-live-20261213T0230CST.json)。

## 21. J03 external catalog supervisor candidate independent review (2026-12-13 CST)

对隔离候选 runner 与测试文件的独立复核绑定到 runner SHA-256 `6499c47962c7ec8ed76f1c5c1c9f18fcb90f9b83a576662b70f3ef42a88869e8`、测试 SHA-256 `a289b502bca624f67a60a90d0098a425ed93a1319141e7ce94146fcfa2859917`，结论 BLOCK / REQUEST_CHANGES。HIGH：启动后的认证 catalog 来自固定 `127.0.0.1:8000`，候选没有证明 listener 属于本次启动的子进程组；若已有兼容 listener 占用端口，可能误通过。MEDIUM：README 仍描述已被候选代码替换的旧 fail-closed 行为。14 项隔离测试主控复跑通过，但不覆盖竞争 listener。

已将仅限隔离 runner/test 的修复交回候选作者：需要在有界条件下验证启动前端口空闲及启动后 listener owner 属于新 child process group，并加竞争 listener 回归测试；现役 oMLX 服务、设置和 LaunchDaemon 不触碰。复审通过前候选保持 BLOCK，不得安装或导入外盘模型。完整审查文件：`/private/tmp/work-agent-j03-mount-guard-refresh-20261212/.omo/evidence/j03-model-volume-guard-v2-code-review.md`。

## 22. J03 supervisor lifecycle candidate repair (2026-12-13 CST)

第二轮独立复核确认 listener ownership race 已修复，但发现 initial CLI parent 退出后 child listener 可能留在同一进程组、脱离 LaunchDaemon wrapper 生命周期。隔离候选已增加处理：捕获本次 child PGID；catalog 通过后等待 parent 退出，再有界读取 listener；仍有本组 listener 时只杀本组并报告 `EXTERNAL_RUNTIME_ORPHANED_LISTENER`，foreign-only 不杀任何组并报错，无 listener 则保留原退出码。新增三条 parent-exit 回归测试。

主控在候选 worktree 对当时 runner/test 复跑 22 项，全部通过；该版本摘要分别为 runner `88320b8f8278a620d99849c4b3262c8c8e1779bb99d4c34775997be292d5ec68`、test `5f6e86b1401c4fe24d3cb998f9c70bbddba53fce21b5f381d5d437ad8e9cb202`。README 已从过时的旧 fail-closed 描述更新为当前候选行为及未验收边界。第三轮独立复核仍为 BLOCK：父进程/进程组退出后仅凭数值 PID/PGID 调用 `killpg` 有编号复用误杀风险；另缺 mixed owned+foreign 直接回归测试。因此 22 项通过只适用于该隔离候选测试，不能采纳为安全结论。下一步采用存活 anchor/supervisor 设计，外层不再对可能已退出的旧组号发 kill。候选仍不得安装；外盘冷启动、TCC、推理、恢复仍未现场验证。该版本 hash-bound 回执：`/private/tmp/work-agent-j03-mount-guard-refresh-20261212/.omo/evidence/tracki-j03-supervisor-candidate-validation-20261213T0250CST.json`。

## 23. J03 final isolated anchor candidate review (2026-12-13 CST)

J03 外置 Model 启动保护候选完成最终隔离修复。runner SHA-256 `c4dec37fe239af679e55fdb593ed877f61cc6844fa5634727d7f5ea10a2d6a37`，测试 SHA-256 `0fb74eaf895da6a9be9154a86041b3b1a65898272d3ebb51708c72064607425a`。定向套件 26/26 通过，`py_compile` 通过；独立审查对这两个精确摘要给出 CLEAR / APPROVE，未发现 HIGH/MEDIUM/LOW。审查确认外层只通过私有 socket 请求停止，只有仍存活且自证为 session/process-group leader 的 anchor 清理自身进程组；不存在父进程退出后用缓存 PID/PGID 发 kill 的路径。owned、foreign-only、mixed listener、anchor EOF、CLI parent exit 与停止信号均有回归覆盖。

该结论只覆盖隔离候选代码质量与离线验证，不是生产授权或安装许可。没有修改 Mac-04 设置、导入 Model 卷、重载 LaunchDaemon 或加载 Qwen。Mac-04 内置模型配置/服务最近一次只读健康验证为 02:30 CST，后续使用前需刷新。剩余生产资格包括 system LaunchDaemon 的 TCC/可移动卷访问、冷启动与缺盘行为、获准 Qwen 推理、Fleet Ops 降级原因消费及回退演练；均未验证。详见：[J03 最终 anchor 候选复核回执](../evidence/tracki-j03-final-anchor-candidate-independent-review-20261213T0312CST.json)。

## 24. J03 approved internal-only oMLX live refresh (2026-12-13 CST)

03:15 CST 通过 `unit-mac-04` 只读复核：`com.local.work-agent.studio-omlx-headless` 为 running / active_count=1，listener PID 83487；`/health` HTTP 200、status=healthy、默认 MiniCPM5-1B-MLX。设置权限 0600，`model_dir` 与 `model_dirs` 仅指向内置目录，`model_fallback=false`。外置 Model 导入仍暂停。本次无配置写入、服务重载/重启、模型加载或卷操作。证据：[Mac-04 oMLX 当前只读状态](../evidence/tracki-j03-internal-omlx-live-refresh-20261213T0315CST.json)。

## 25. J04 NAS backup destination live refresh (2026-12-13 CST)

03:22 CST 通过 SSH 对 `unit-nas-01` 进行只读核验。此前登记的候选路径 `/volume1/home/xiamingxing` 不存在；实际用户私有目录是 `/home/xiamingxing`，owner/group/mode 为 `xiamingxing:admin 0700`，位于同一 NAS Btrfs 数据卷的 `@home` 子卷。卷容量约 11.1 TB，使用约 41 GB。NAS 的 `syncbackup_serv.service` 当前 active/running、unit file disabled；可见系统 timer 中只匹配到系统包数据库 `dpkg-db-backup.timer`，用户 crontab 为空。at-rest 加密未能从非特权读数确认，UGOS 原生备份计划也未检查。

本次未读取记忆中心 `store.json` 内容、未复制任何数据、未改权限或设置备份任务。该目录只是同一 NAS/站点故障域中的候选副本位置，未建立异机恢复证明。下一步需 B03/实际 NAS 属主确认加密政策、NAS 备份服务职责、保留策略及该路径的数据接收合同；随后再向创造者提交是否允许仅备份 `store.json` 的具体操作。证据：[J04 NAS 备份落点现读](../evidence/tracki-j04-nas-backup-destination-live-refresh-20261213T0322CST.json)。

## 26. J01 natural periodic refresh (2026-12-13 CST)

03:26 CST 只读读取 `unit-mac-03` 的权威快照及 crontab。现役 `/bin/sh .../tools/cycle.sh` 仍为每 5 分钟周期入口；service-health 快照在 03:26:09 更新、读取时年龄约 25 秒，三条已登记服务均 `PASS`；unit endpoint 快照在 03:25:05 更新、读取时年龄约 89 秒，六个登记的 Worker/PBS 端点均 `UP`。未手动触发 cycle、故障告警或切换。

这证明本次读数时周期写者仍推进且快照新鲜；不证明故障期间告警投递、WAN/DNS 接管恢复、全舰队可用或 World Observatory 正式采纳。证据：[J01 自然周期刷新](../evidence/tracki-j01-natural-cycle-refresh-20261213T0326CST.json)。

## 27. J05 Mac-04 Time Machine destination current state (2026-12-13 CST)

03:28 CST 在 `unit-mac-04` 只读运行 `tmutil destinationinfo` 与 `tmutil latestbackup`。系统返回 `No destinations configured`；destination mount error 为 backupd Error Code 17；未返回 latest-backup 路径。当前不能声称这台机已经配置 Time Machine 或存在可验证的备份。此次没有挂载、格式化、选择或擦除磁盘，也没有开始备份。

证据：[Mac-04 Time Machine 目标现读](../evidence/tracki-j05-studio-time-machine-destination-live-refresh-20261213T0328CST.json)。若后续配置弹出抹盘或接管备份提示，需先保留在该确认页面并核对现有数据。

## 28. J04 NAS syncbackup service ownership boundary (2026-12-13 CST)

03:31 CST 对 NAS systemd 服务做受限只读读取：`syncbackup_serv.service` 的描述为 “Sync and Backup Server”，启动程序为 `/var/targets/syncbackup_serv`；服务当前 active/running、unit file 状态 disabled，状态时间为 2026-12-02 10:37:34 CST。systemd 未显式设置 User/Group，当前主进程的有效 UID/GID 为 0/0。没有输出命令参数，也没有读取服务数据。

这证明 NAS 有一个以 root 运行的同步/备份服务，不证明它是记忆中心获准的接收端，也不证明认证、落盘目录、保留、开机启动、恢复合同或数据加密。不要让记忆中心数据交给该服务，直到 NAS 服务属主提供实际接口与权限合同。证据：[J04 NAS 服务元数据](../evidence/tracki-j04-nas-syncbackup-service-metadata-20261213T0331CST.json)。

## 29. J05 Time Machine disk presence and encryption readback (2026-12-13 CST)

03:33 CST `unit-mac-04` 只读盘点确认 1 TB USB 机械盘在线（SMART `Verified`），APFS 卷 `TimeMachine`、UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF` 挂载在 `/Volumes/TimeMachine`。卷占用约 979 KB，APFS/FileVault 加密状态为 `No`。同机 `tmutil` 仍返回 `No destinations configured`，没有 latest-backup 路径。因此硬件和卷已接入，Time Machine 目标尚未配置，现存数据备份未证明。

遵守创造者先前“暂时只接盘，稍后再设置”的决定；没有选择目标、启用加密、挂载/卸载、格式化或写入备份。若未来设置，需在本机明确选择是否启用加密，并在遇到抹盘/接管已有备份提示时暂停确认。证据：[Time Machine 磁盘现状与加密](../evidence/tracki-j05-timemachine-disk-present-unencrypted-20261213T0333CST.json)。

## 30. J02 management auth and J03 oMLX live refresh (2026-12-13 CST)

03:38:58 CST 只读复核 J02 的现有管理入口：对 `unit-bot-02`（100.82.35.75）和 `unit-bot-03`（100.105.254.65）均使用已登记 HostKeyAlias 与 `StrictHostKeyChecking=yes`，主机密钥匹配，但 SSH 公钥认证返回 `DENIED_PUBLICKEY`。因此本轮无法读取 systemd 或服务账户；节点与 Worker 当前状态保持 `UNKNOWN`，不能报告为离线。没有改密钥、提交任务或更改节点。

同一时刻经 Tailnet 只读读取 `unit-mac-04`：受管 LaunchDaemon `system/com.local.work-agent.studio-omlx-headless` 为 running、active_count=1、PID 83487；本地健康端点 HTTP 200，状态 healthy，默认模型 MiniCPM5-1B-MLX。设置权限为 0600，`model_dirs` 仅含内置模型目录，`model_fallback=false`。外置 `/Volumes/Model` UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 当前已挂载，但未纳入模型目录。未认证的 `/v1/models` 返回 401；受控读取未找到 SSH 账户的 `~/.omlx/admin_api_key`，因此未验证已加载模型列表。没有获得或输出 API key 值、调用推理、修改配置或重启服务。LAN SSH 路径超时，但 Tailnet SSH 可用。

证据：[J02/J03 live 状态刷新](../evidence/tracki-j02-j03-live-status-refresh-20261213T0339CST.json)。该次读数当时尚未获得模型清单；03:47 CST 已在 §31 用现有受保护设置完成认证只读查询。J02 的普通账户入口受拒，但 §31 证明既有 root 管理入口可用；J03 的冷启动/缺盘恢复仍未验证。

## 31. J02 root management readback and J03 authenticated model status (2026-12-13 CST)

03:47:47 CST 使用严格固定 HostKeyAlias 进行只读复核。J02 的普通 `xiamingxing` SSH key 被拒，但已存在的 root SSH 管理入口在 bot-02/03 均可用。两台 `worker.service` 都 active/running、NRestarts=0，服务及主进程 UID/GID 为 0/0。`NoNewPrivileges=no`、`ProtectSystem=no`、`ProtectHome=no`、`PrivateTmp=no`，ReadWrite/ReadOnly/Inaccessible paths 均未配置；检查的 `lb-worker`、`svc-lb-worker`、`worker` 服务账号均不存在。凭据文件只检查元数据、不读取内容。当前是生产运行中的 root 权限与隔离缺口，不是节点离线。未新增账号、改 unit、重启或派工。

J03 在 Mac-04 经现有受保护设置中的 API key 做了一次仅 GET 的模型状态读取：密钥只在目标机进程内存及 HTTP Authorization header 中使用，没有回显或保存。结果为 2 个内置目录模型、1 个已加载：`MiniCPM5-1B-MLX` loaded；`Qwen3-4B-Instruct-2507-MLX-4bit` unloaded。外置 Model 卷仍 mounted，但不在 `model_dirs`。没有加载模型、跑推理、改配置或重启。证据：[J02/J03 认证只读状态刷新](../evidence/tracki-j02-j03-authenticated-status-refresh-20261213T0347CST.json)。

J02 下一步应在隔离候选内完成可审查的非 root Worker 身份、最小文件访问与 systemd hardening 变更包，以及逐节点回滚步骤；生产 unit/账号变更和服务重启仍需具体维护批准。J03 内部模型服务与 MiniCPM5 加载状态已实证；外置模型导入、冷启动和缺盘恢复继续保持未验证且暂停。

## 32. J02/J03 live refresh and bot-02 canary gate (2026-12-13 CST)

03:55–03:59 CST 从 MBP 经严格固定 SSH 主机密钥只读复核三台设备。Tailscale reports `unit-bot-02`, `unit-bot-03`, and `unit-mac-04` online. Bot-02/03 的 `worker.service` 均 active/running、NRestarts=0、User=root；`/health` 当前明确返回 running=0、queued=0，`task_isolation` 未启用；metrics total/succeeded/failed/rejected 均为 0，运行中的 `lb-worker-job-*.service` 为 0。两台部署源码 SHA 均仍为 `4e6eea40f201e8ace24891f539c2e79c4264f466b699ba7e6a8a2eaf5bae1239`，服务 unit SHA 均为 `d997b44675c5ccdb1bc65a963f98804eede122ca4b8c31ba9bfe1644f85a46ba`。这些是本次读数时队列/运行槽位为空的直接证据，不代表未来没有新提交。

J02 隔离候选仍为 `/private/tmp/work-agent-task-isolation`，工作树保持原有 dirty 状态；本轮没有修改候选、生产文件或服务。候选 `app.py` SHA 为 `107b835ad893c402bc3f687978f2c2848ab5dcfb6d652f8440c5e4523c97688f`，reviewed test SHA 为 `238547c98992e89981ff9f09406c9bee94fa15640f8edcbca3137fd61fabeb8f`，workflow SHA 为 `2b6587c2cea344f5196f7fd7027f98e210a0d3fb913f42326548b77f3de9972a`。精确源码独立复核结论为 CLEAR / APPROVE；既有 bot-02/03 transient systemd drill 是 PASS。两项证据均不等于生产安装或正式 Worker 准入。

Mac-04 的受管 oMLX LaunchDaemon 当前 running/active_count=1，`/health` healthy、默认模型为 MiniCPM5-1B-MLX、loaded_count=1；`/Volumes/Model` 当前 mounted。最近一次认证模型状态读数仍显示两项模型均指向内置目录，MiniCPM5 已加载、Qwen 未加载。外置导入保持暂停；本轮无模型加载、推理、配置写入或服务重启。

可提交给创造者审阅的下一操作边界已具体化为 bot-02 单机 W1 canary：保存当前 app/unit/drop-in/账户状态及摘要；立即复核 running/queued=0 后创建无登录 task 专用 UID/GID；安装以上精确 reviewed `app.py`，仅增加 `LB_GUARD_TASK_ISOLATION=1`、`LB_TASK_USER`、`LB_TASK_GROUP` 的 systemd drop-in；daemon-reload/restart `worker.service`；验证服务健康、一个无网络/无敏感数据的短 `python3` canary、实际 UID/GID/附加组与 transient cgroup/namespace 限制；任何门槛失败即经现有 root SSH 回退原 app/drop-in 并重启。该动作会带来一次短暂 Worker 不可用，并创建/删除系统服务身份；本轮未执行，等待该精确生产维护操作批准。bot-03 不变，网络/防火墙、其他 Worker 准入及任务权威不变。

证据：[J02/J03 live 状态与 bot-02 canary 边界](../evidence/tracki-j02-j03-live-refresh-and-bot02-canary-gate-20261213T0359CST.json)。

## 33. J05 append-only PBS sync and current sampled integrity (2026-12-13 CST)

04:03 CST 在 MBP 执行既有 `scripts/sync-backups.sh`，退出码 0，回执 `SYNC_OK newest=vzdump-qemu-102-2026_12_12-21_00_19.vma.zst hostcfg=pve-etc-2026-12-13.tar.gz`。该脚本按既有 append-only 规则同步；本轮没有删除源归档、覆盖本地归档、解包或改变 PVE VM 状态。主机配置归档 `pve-etc-2026-12-13.tar.gz` 为 0600、23,760 bytes，本地 tar 成员表可读取。MBP 备份卷可用 657 GiB、使用率 64%。

只读完整性抽样从 22 份两端共有的 VM/LXC 归档中取最新 3 份，三者 SHA-256 全部匹配；最新归档年龄约 0.2 天。MBP 当前保留 40 份、源端有 22 份；18 份 local-only 是源端轮转后仍留在本地的旧归档，远端独有归档为 0，覆盖状态为 `local_retention_only`。这次只抽样 3/22，不代表全量重哈希、跨站点独立故障域、PBS prune 已执行或所有应用均可恢复。此前 VM 99110 隔离启动、应用级校验及清理属于单独的恢复证据，本次没有重做。详情：[J05 当前同步及三份归档抽样证据](../evidence/tracki-j05-pbs-sync-current-hash-sample-20261213T040337CST.json)。

## 34. J03 creator-approved internal oMLX recovery target recheck (2026-12-13 CST)

04:07 CST 在创造者批准“恢复内置模型服务”后，经 MBP 以严格主机密钥 SSH 只读复核 `unit-mac-04`。受管 `system/com.local.work-agent.studio-omlx-headless` 为 running、active_count=1；设置里的 `model_dirs` 只有内置模型目录，`model_fallback=false`；回环健康端点 HTTP 200、状态 healthy，报告默认模型 `MiniCPM5-1B-MLX`。获批目标在复核时已经生效，所以没有重复写设置、创建含凭据的设置副本或重启服务。外置 Model 导入仍暂停；本次不证明新推理、重启冷启动或外盘缺失恢复。详情：[J03 获批内置 oMLX 现态复核](../evidence/tracki-j03-mac04-approved-internal-omlx-live-recheck-20261213T040722CST.json)。

## 35. J03 Model guard exact candidate review and runtime-path reconciliation (2026-12-13 CST)

04:13 CST 复核隔离分支 `/private/tmp/work-agent-j03-mount-guard-refresh-20261212`：精确候选 `run-local-omlx.py` SHA-256 为 `c4dec37fe239af679e55fdb593ed877f61cc6844fa5634727d7f5ea10a2d6a37`，测试文件 SHA-256 为 `0fb74eaf895da6a9be9154a86041b3b1a65898272d3ebb51708c72064607425a`。最终独立代码 Review 对这两个精确文件给出 `CLEAR / APPROVE`，报告 26/26 离线测试及 py_compile 通过；旧 19 项 BLOCK 报告对应的是更早哈希，原件保留，不用于裁决当前精确版本。此次没有重跑测试或修改候选。

该裁决仅允许保留隔离候选，不代表生产安装授权。最新挂载卷浅层目录读数（见 00:44 CST 证据）没有列出候选期望的 `/Volumes/Model/LMStudio/lmstudio-community`，而更早的实测曾记录该 Qwen 路径；路径现态未解决，不能据浅层读数断言数据缺失。考虑到外置卷 I/O 可能卡住，本轮没有继续访问卷。外盘导入保持暂停；真实 LaunchDaemon TCC、精确路径确认、冷启动、不可中断 I/O 恢复、经批准的推理验证、回退及 Fleet Ops 消费仍未验收。详情：[J03 Model guard 候选与路径差异证据](../evidence/tracki-j03-model-volume-guard-final-candidate-reconciliation-20261213T041323CST.json)及[最终独立 Review](/private/tmp/work-agent-j03-mount-guard-refresh-20261212/.omo/evidence/j03-model-volume-guard-v2-code-review.md)。

## 36. J01 central maintenance read and i9 dual-path reachability (2026-12-13 CST)

约 04:20 CST 从 MBP 经严格既有 SSH alias 在权威 `unit-mac-03` 运行只读 `maintenance_check.py`：inventory `OK`、snapshot `FRESH`、38 个资产 `PASS=0 / PENDING=24 / BLOCKED=14 / INVALID=0`。抽样时快照年龄约 31 秒。Mac-03、Mac-04、infra-net-01 样本为 UP 且 identity PASS，但整体仍 PENDING；bot-02/03 样本为 UP、管理访问 BLOCKED；unit-nas-01 样本 UP 但维护回执缺失。MBP 本地 Fleet Ops checkout 位于 `main`、`ahead 53 / behind 139`，本地读数的 38 项缺回执不作为中央权威结论；本轮未合并或修改 Fleet Ops 工作区。

对 active `compute-i9-01` 做独立路径复核：权威样本为 DOWN；从 M4 到 Tailnet `100.99.19.109:22` 的 BatchMode SSH 超时，到 LAN `192.168.77.215:22` 的 TCP 22 探测失败。当前没有经这两条既有路径验证成功的远程管理通道；本轮未尝试重启、改网或发送唤醒。需物理检查/开机或由现场提供经验证的救援入口后才能继续远程修复。

Mac-04 只读复核：受管 `system/com.local.work-agent.studio-omlx-headless` running、active_count=1，回环健康为 `healthy`，默认模型仍是 `MiniCPM5-1B-MLX`。该响应未提供 `loaded_count`，因此不据此声称发生过推理；外盘导入仍暂停，未访问外置卷、未写配置、未重启服务。

详情：[本轮权威维护账、i9 双路径及 Mac-04 内置 oMLX 读数](../evidence/tracki-live-refresh-20261213T0421CST.json)。

## 37. B01/B03 owner routing request after live refresh (2026-12-13 CST)

20:26:51Z 依现有 `track-b-collab-v1` mailbox 发出增量 `REQUEST`，收件人为 B01 Creator Office、抄送 B03 Infrastructure Director，`reply_to` 关联前一条 J03 owner/window request。内容只提交新鲜读数并请求两项责任信息：J03 当前模型路径、Studio/TCC 属主、维护窗与独立回退联系人；i9 的现场恢复责任人与恢复远程管理的验证条件。请求明确不授予外盘导入、推理、重启、网络/权限改动或生产写入。实际接收/ACK 尚未证实；收到真实 ACK 前 Track-I 保持任务主责。消息：[B01/B03 增量路由请求](/Users/xiamingxing/Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/orchestrator-to-b01/tracki-infra-owner-routing-live-refresh-20261212T202651Z-001.json)。

## 38. J01 exact-candidate and natural-cycle refresh; J03 approved target already active (2026-12-13 CST)

04:33 CST 从 MBP 经严格 SSH 只读读取 `unit-mac-03` 当前状态（周期快照实测 mtime 04:31:09；端点快照 04:30:05）：现役 `*/5` cron 仍调用 `/bin/sh .../tools/cycle.sh`；周期服务健康快照年龄 128.7 秒，三个登记端点 `infra-net-01-coredns`、`infra-net-01-ops-https`、`infra-ops-01-coredns` 均为 PASS。端点快照年龄 192.1 秒，六个登记 worker/PBS 端点均为 UP。没有注入故障或发送测试告警，故本读数不证明故障告警送达、WAN/DNS 接管回切、全舰队可用或 World Observatory 正式采纳。

J01 隔离 Fleet Ops 候选工作树仍精确为三文件，HEAD 到工作树完整 diff SHA-256 `196f2dade3fe127017fdcce347963c34dafa18434e5d4f8ebda06418f69c987a`。对应独立评审 `CLEAR / APPROVE` 且无 critical/high/medium finding；既有精确哈希验证记录列明定向 18 项通过、全套 712 项通过/1 项跳过、`make check` 通过。本轮复核三个文件摘要与完整 diff 摘要仍一致，没有改写候选、提交、合并、安装或部署。正式集成的下一门槛是 Fleet Ops 实际属主确认目标基线/维护窗口及具体获准操作；保留原候选与评审绑定。

04:32 CST 按创造者批准“恢复内置模型服务”只读复核 Mac-04：受管 `system/com.local.work-agent.studio-omlx-headless` 为 active/running、active_count=1、PID 83487；设置权限 0600，`model_dirs` 与 `model_dir` 均仅指向内置 `/Users/xiamingxing/.local/share/work-agent/models`，`model_fallback=false`，默认 MiniCPM5-1B-MLX。受管服务健康端点 HTTP 200，`model_count=2`、`loaded_count=1`。因此批准目标已实际生效，本轮未重复改写含认证字段的设置或重启服务。外置 Model 导入保持暂停，本轮未访问外盘。证据：[J01/J03 当前读数及精确候选状态](../evidence/tracki-j01-j03-live-refresh-20261213T0433CST.json)。

## 39. J01 current M4 main integration correction and replay timestamp delta (2026-12-13 CST)

04:42 CST 再次只读 SSH 复核权威 M4 `unit-mac-03`。Fleet Ops `main` HEAD 为 `8b54b20dbecd59435d05286286d9509aadc0a843`，J01 三个目标文件相对 HEAD 无未提交修改；集成提交 `2bc2e6f7226855a76a9cda707819d96f377e746d` 是当前 HEAD 祖先。现役 `*/5` cron 调用当前仓库 `tools/cycle.sh`，该周期实际调用 `service_health_monitor.py`。因此第 38 节关于“正式集成等待 owner 确认”的判断已被本次权威源码读数纠正：网络健康周期已在 M4 当前代码与运行调度中集成，当前不需要再申请一次安装/部署。

最新健康快照 mtime 为 04:40:39、读取时年龄 114.2 秒，3 个登记 DNS/HTTPS 服务全部 PASS；端点快照 mtime 04:40:06、年龄 147.1 秒，6 个 Worker/PBS 端点全部 UP。未做故障注入，未验证告警送达或故障切换。

原 12/06 隔离候选仍完整保留且不适用于整体移植：它基于较旧 `5e3995d`，完整 diff 会移除后来进入周期的 Serve guard 与 DERP map 检查、将当前 service-health 状态输出路径改为另一处，并丢弃当前源码已具备的畸形 receipt quarantine 保护。原候选的 CLEAR 评审仍只绑定原旧基线 diff，不作为当前 M4 HEAD 的集成授权。

在当前 HEAD 的源码中确认一项窄差异：重放 pending receipt 时调用 `reconcile(previous, endpoints)` 未传 `now`，而 `reconcile` 默认为 `time.time()`；这会使延迟重放按请求时间而非保存样本的 `observed_at` 处理。正在独立工作树按当前 HEAD 制作最小候选，仅处理有限数值 source timestamp 与回放，不改现役服务。当前生产不变。证据：[J01 当前源码集成、周期与样本](../evidence/tracki-j01-m4-current-source-and-live-cycle-20261213T0442CST.json)；已向 B01、抄送 B03 发出状态更正，消息：[J01 集成状态更正](</Users/xiamingxing/Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/orchestrator-to-b01/tracki-infra-j01-current-main-integration-correction-20261212T204250Z-001.json>)。

## 40. J01 replay timestamp candidate independent review and J03 authorized restoration target (2026-12-13 CST)

04:57 CST 再读 `unit-mac-03` 权威 Fleet Ops：HEAD 仍为 `8b54b20dbecd59435d05286286d9509aadc0a843`，J01 周期目标文件相对 HEAD 干净；现役每 5 分钟 `/bin/sh .../tools/cycle.sh` 保持不变。自然周期快照年龄约 90 秒，三项 DNS/HTTPS 端点为 PASS。该样本不构成故障注入、告警送达或接管验收。

J01 源端时间修复候选基于当前生产 HEAD，仅改 `tools/service_health_monitor.py` 与 `tests/test_service_health_monitor.py`，diff SHA-256 `3c3d9f5991af11269f09aa95e054812ead78871d4400830b3b7aa0faa0b3812c`。定向 18 项通过，`make check` PASS；独立只读 review 为 CLEAR / APPROVE，无阻塞。一个 LOW 证据措辞发现：测试把 `observed_at` 设为 `None`，不是字面省略该键；实现通过 `.get()` 正确把两种情况都拒绝，但测试不能声称已直接覆盖键缺失。全量 `make test` 未全绿：unittest 1485 通过、3 跳过；pytest 因真实 Genesis 邮箱 `STATUS_AND_REQUEST` 条目被 `tests/test_world_observatory_agy.py` 判为非法而失败，该路径不在此候选修改范围。候选保留隔离且未提交、合并或部署；历史失败回执保留。候选验证及 Review 原件见隔离树：[`validation`](</private/tmp/fleetops-j01-source-time-20261213/.omo/evidence/j01-source-observed-at-validation-20261212T204932Z.json>)、[`independent review`](</private/tmp/fleetops-j01-source-time-20261213/.omo/evidence/j01-source-time-code-review.md>)。

04:54 CST 依创造者“恢复内置模型服务”批准复核 Mac-04：受管 `system/com.local.work-agent.studio-omlx-headless` active/running、active_count=1；设置文件权限 0600，模型根仅为内置 `/Users/xiamingxing/.local/share/work-agent/models`。受保护设置只用于目标机回环 GET，`/v1/models` 返回两个目录模型（MiniCPM5-1B-MLX、Qwen3-4B-Instruct-2507-MLX-4bit），健康为 healthy，默认模型 MiniCPM5-1B-MLX。当前端点不暴露 loaded 状态，故保持 UNKNOWN；没有做推理。另观察到仍有单独引用 `/Volumes/Model` 的旧 auto-start/resident/gateway 进程，本轮未停止或改动这些独立链路，也未访问外置卷。批准的“内置目录单根、受管服务恢复”目标已满足，因此无需写设置或重启。

证据：[J01/J03 复核状态](../evidence/tracki-j01-j03-reviewed-status-20261213T0457CST.json)。

## 41. J02 fresh Bot-02/03 isolation gate readback (2026-12-13 CST)

05:02 CST 通过 Tailnet 对 bot-02/03 使用严格固定 HostKey 的只读 root SSH；两台 `worker.service` 均 active/running、User=root、NRestarts=0。健康接口均报告正确 worker_id、`lb-task/0.1`、running=0、queued=0，现有协议 guard flags 全为 true，但没有 `task_isolation` 字段。两台 `systemd-analyze security worker.service` 都是 `9.6 UNSAFE`；NoNewPrivileges、ProtectSystem、ProtectHome、PrivateTmp、PrivateDevices、ProtectKernelTunables/Modules/ControlGroups、RestrictSUIDSGID 均未启用，IPAddressDeny 未设置；监听 `0.0.0.0:8080`。监听地址不等同互联网可达，未做 WAN 测试。

已核对隔离候选工作树仍绑定独立复审的精确源码：app SHA `107b835ad893c402bc3f687978f2c2848ab5dcfb6d652f8440c5e4523c97688f`、测试 SHA `238547c98992e89981ff9f09406c9bee94fa15640f8edcbca3137fd61fabeb8f`、CI workflow SHA `2b6587c2cea344f5196f7fd7027f98e210a0d3fb913f42326548b77f3de9972a`；候选独立 Review 为 CLEAR / APPROVE，但仅代表隔离源码候选。之前 transient systemd scope 演练不证明专用任务账号、线上服务的有效隔离或正式 Worker 准入。

下一真实步骤仍是 bot-02 单机 W1 canary：建立无登录专用 UID/GID、安装已评审 app、启用精确 isolation drop-in 并重启 worker；失败时通过两节点刚验证成功的 root SSH 回滚。该动作会改生产账号/unit 且造成短暂 worker 中断，需针对该精确操作的批准；本轮没有执行。用户授权的全局基础设施目标继续推进，J02 保持可执行候选、生产 canary 未授权；没有把它记为全局等待。证据：[Bot-02/03 当前隔离与恢复入口读数](../evidence/tracki-j02-bot02-03-live-readback-20261213T0502CST.json)。

## 42. Mac-04 Time Machine target current state (2026-12-13 CST)

05:04 CST 通过 SSH 只读执行 `tmutil destinationinfo`、`tmutil status`、`tmutil latestbackup`。系统报告 `No destinations configured`，无运行中的备份会话；latestbackup 报备份目标挂载失败、Error Code 17。因此当前没有已配置 Time Machine 目标，也没有可验证的最新备份。本轮没有选目标、擦盘、挂载/卸载、启动备份或写存储，遵守先前“先接盘，稍后设置”的决定。

证据：[Mac-04 Time Machine 目标当前读数](../evidence/tracki-j05-mac04-timemachine-destination-20261213T0504CST.json)。

## 43. J05 PVE staging and MBP backup copy current readback (2026-12-13 CST)

05:09 CST 只读读取 `unit-hv-02` 的 PVE `backup-staging` 元数据并与 MBP 本地副本对照。PVE 与 MBP 系统时钟均为 CST、偏差在本次秒级取数中未见；LXC 110 最新归档为 12/12 23:15，QEMU 101/102 最新归档为 12/12 21:00；三份对应 MBP 文件名称、大小、mtime 一致。主机配置归档 `pve-etc-2026-12-13.tar.gz` 为 23,760 bytes，MBP 副本权限 0600。04:03 CST 对上述三份 VM/LXC 归档已有 SHA-256 相符及压缩流完整性证据；本次只读元数据，没有重新读取/哈希 payload。

本条仅证明 PVE staging 与 MBP 追加副本的最新可见归档元数据相符；它不是 PBS datastore/prune/verify 读数，也不证明同站点以外故障域或新的应用级还原。未修改源端或本地归档。详情：[PVE staging 与 MBP 副本现读](../evidence/tracki-j05-pve-staging-and-mbp-current-readback-20261213T0509CST.json)。

## 44. J01 natural periodic cycle remains fresh (2026-12-13 CST)

05:11 CST 从 MBP 只读读取 `unit-mac-03` 的周期快照和 crontab。现役每 5 分钟 `/bin/sh .../tools/cycle.sh` 保持不变；自然写入的 service-health 快照年龄 41.7 秒，三个登记 DNS/HTTPS 服务的 address/TCP/UDP/HTTPS/TLS expiry/readiness 检查全部 PASS。没有手动触发 cycle、发送告警、注入故障或执行接管。本次只证明当前时点周期写入与检查结果，不证明告警送达、WAN/DNS 接管回切或 Observatory 消费者验收。证据：[J01 自然周期现读](../evidence/tracki-j01-natural-cycle-current-20261213T0511CST.json)。

## 45. J03 internal inference blocked on missing local credential (2026-12-13 CST)

05:17 CST 在 `unit-mac-04` 对受管 oMLX loopback `127.0.0.1:8000/v1/chat/completions` 发送一条无敏感输入的 MiniCPM5 请求，未认证返回 HTTP 401。按既有安全合同检查的 `~/.omlx/admin_api_key` 不存在；未读取 `settings.json`、未复制/创建凭据、未改配置或访问外置卷，因此没有运行推理。下一实际门槛是由创造者通过获准本地凭据流程恢复或授权一个安全来源，再重试一次有界直接 loopback 推理。证据：[J03 内置推理鉴权阻塞](../evidence/tracki-j03-internal-inference-auth-block-20261213T0517CST.json)。


## 46. J03 approved internal service state already satisfied (2026-12-13 05:22 CST)

创造者批准备份设置、将原生 oMLX 模型根收敛为内置目录并验证受管服务。执行前严格 SSH 复核发现目标状态已经存在，因此没有重写设置、创建设置副本或重载服务。`~/.omlx/settings.json` 权限为 0600，model_dir/model_dirs 均仅为内置目录，`model_fallback=false`，默认模型字段未设置；没有读取或输出认证密钥值。

系统 LaunchDaemon `com.local.work-agent.studio-omlx-headless` 当前 `running`、`active_count=1`，PID 83487 的父进程为 `/sbin/launchd`；8000 仅监听 `127.0.0.1`，健康接口 HTTP 200/healthy，报告 MiniCPM5 默认模型及 `loaded_count=1`。`last_exit_code=3` 是服务记录字段，当前 running 与活跃进程证明不能据此判定为当前失败。`~/.omlx/admin_api_key` 镜像仍缺失，因此未尝试认证推理；外盘仍未导入，本轮未改默认选择、启动项或服务。

证据：[Mac-04 批准目标现读](../evidence/tracki-j03-mac04-approved-internal-service-state-20261213T052231CST.json)。


## 47. J05 PVE/PBS schedule and latest snapshots (2026-12-13 CST)

05:23 CST 通过严格 SSH 只读读取 PVE `exec-host-01`。PVE 配置了 5 个启用的 vzdump 计划，其中两个目标为 PBS `bot-05-pbs`：CT 110 每日 00:45、VM 101/102 每日 01:30。经 PVE 配置的 PBS 存储接口读取到三者各 8 个快照；最新一批对应北京时间 12 月 13 日 00:45/01:30。最近 PVE vzdump task 列表返回的状态为 OK。此证据表明计划和快照近期在写入，不等于 PBS verify job 已通过，也不等于完成隔离还原。

本机名为 `backup-staging` 和 `backup-hdd` 的两个目录实测均落在 `/dev/mapper/pve-backup--staging`、ext4、major:minor `252:7`；二者不是独立本地故障域。PBS 存储本身在 PVE 侧显示 active，配置接口可列出快照；直连 PBS 主机 SSH 22 超时，故没有读取 PBS 的 verify-job/task 历史。没有触发 verify、prune、restore 或任何备份写入。

证据：[PVE/PBS 计划与快照现读](../evidence/tracki-j05-pve-pbs-schedule-and-snapshots-20261213T052617CST.json)。


## 48. J03 Mac-04 native MiniCPM5 inference requalified (2026-12-13 05:29 CST)

按仓内鉴权合同在目标机进程内存读取原生 `settings.json` 中的 `auth.api_key`，只放入 `Authorization: Bearer` 请求头；没有将密钥放入 SSH argv、输出、回执或新文件。先确认设置 `model_dir/model_dirs` 都仅指向内置模型根、`model_fallback=false`，并确认服务默认仍为 MiniCPM5，然后对 `127.0.0.1:8000/v1/chat/completions` 发送一次非敏感短请求。HTTP 200，返回 `4`，`finish_reason=stop`，之后 `/health` 报告 `loaded_count=1`。未调用 gateway、外盘或云端 fallback；没有改配置或重启。

这解决“本机推理鉴权待恢复”的功能阻塞，但不创建 `~/.omlx/admin_api_key` 镜像。仓内周期健康探针目前只读该镜像文件，因此它的自动认证探测仍需与服务实际凭据来源对齐。此次没有证明重启/冷启动恢复、外盘模型发现或缺盘行为。证据：[Mac-04 本机推理回执](../evidence/tracki-j03-mac04-native-minicpm-inference-20261213T052906CST.json)。


## 49. J05 Mac-04 Time Machine drive present, destination unset (2026-12-13 05:30 CST)

只读复核 `tmutil destinationinfo/status/latestbackup` 与 `/Volumes/TimeMachine`：1 TB USB APFS 卷 UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF` 已挂载，SMART 为 Verified；但 Time Machine 仍 `No destinations configured`，无运行中备份，`latestbackup` 返回 mount destination Error Code 17。因此盘可见不等于备份已配置或已产生。本轮没有选择目标、擦除/接管、启动备份或写入卷；沿用“稍后设置”的决定。证据：[Mac-04 Time Machine 当前读数](../evidence/tracki-j05-mac04-timemachine-current-20261213T053000CST.json)。


## 50. J03 Mac-04 local health receipt job absent (2026-12-13 05:32 CST)

只读查询 `gui/501/com.local.work-agent.studio-health` 返回 label 不存在；`launchctl list` 与 `~/Library/LaunchAgents` 均未发现对应任务，预期的 `health-latest.json` 在 WorkAgent 两个常用状态路径也不存在。因此不能把 `~/.omlx/admin_api_key` 缺失说成一个正在运行的周期 job 的故障；目前没有本地周期回执 job 的运行证据。系统 oMLX LaunchDaemon 和本机推理是另一条链，不能替代该健康回执任务或 Fleet Ops 外部采集。没有安装/重载 agent。证据：[Mac-04 健康回执任务现读](../evidence/tracki-j03-mac04-health-agent-live-state-20261213T053216CST.json)。


## 51. J01 periodic network health and hub-cron classification (2026-12-13 05:39 CST)

从 `unit-mac-03` 的现役 Fleet Ops checkout 只读复核：`cron` 守护进程在运行，实际 crontab 每五分钟调用 `/bin/sh .../tools/cycle.sh`；周期写者由该 cron 驱动，LaunchAgent label 不存在。`tools/cycle.sh` 包含 `service_health_monitor.py` 写入当前 health snapshot 的调用。自然快照观测时间 05:36:09 CST，取读时约 52 秒；3 个登记端点全部 PASS：A/B DNS 的 address/TCP/UDP，以及网络节点 HTTPS/TLS/liveness/readiness。J01 的周期采集目前有新鲜运行证据；该读数不证明通知送达、网络故障接管/回切或 Observatory 消费者验收。

同一现役工作树只读运行 `tools/hub_crontab.py --check` 得到退出码 1：它把 `service-inventory` 判为 missing，同时把实机 `service_inventory.py --write --max-nodes 8` 的 `*/30` crontab 条目判为 undeclared。实机条目确实存在，期望与实际命令体只在尾部重定向附近不一致；所以“作业已死”的 CRIT 文案不准确，实际问题是登记/命令漂移。检查也报另外 3 个 unmanaged cron 条目。远端 Fleet Ops checkout 在 `8b54b20` 上有大量无关脏改，未修改 crontab、登记或巡检器；不按误报执行 `--install`。

证据：[J01 网络自然周期与 cron 分类读回](../evidence/tracki-j01-network-cycle-and-cron-classification-20261213T0539CST.json)。


## 52. Hub cron classification root cause corrected (2026-12-13 05:50 CST)

独立复核否决了隔离候选中的“唯一脚本路径回配”：脚本路径并不能证明一条 cron 行归哪个声明项所有，按它做 `--install` 替换/去重可能覆盖另一条有意的调用。候选补丁已在隔离 worktree 恢复，worktree 回到干净基线；现役 checkout、crontab 与定时服务均未修改。独立评审为 BLOCK / REQUEST_CHANGES，证据见 [评审报告](../evidence/hub-crontab-classifier-code-review.md)。

根因也已精确修正：清单声明的 `service_inventory.py` 命令带 `--max-nodes 8`，现役 `*/30` 行未带该参数；脚本默认 `max_nodes=0`，表示无上限。因此这不是单纯重定向差异。当前“声明任务缺失 + 实机行无主”是保守且可解释的精确命令身份结果，不应通过脚本路径模糊匹配消掉。尚需确定这项任务期望保留 8 节点上限还是采用实机无上限调用，再由权威清单与获准运行配置对齐；在该决定前不运行安装器。未运行测试；隔离候选的 `git diff --check` 在撤回前通过。

证据：[cron 分类根因与审查裁决](../evidence/tracki-hub-cron-classifier-root-cause-20261213T0550CST.json)。


## 53. Service-inventory cron declaration candidate aligned (2026-12-13 05:55 CST)

经源代码核对，`--max-nodes` 在 `tools/service_inventory.py` 中明确是调试限制；默认 `0` 不截断扫描目标。此前实机 crontab 的 30 分钟任务为 `--write` 且无该调试参数。已在隔离 worktree 只调整 `config/hub-crontab.toml` 的这一行，使声明跟随当前有效执行语义。独立复核 CLEAR / APPROVE，仅覆盖该配置行；评审没有重读生产 crontab，现役命令依据是本会话前序只读读回。

此前按唯一脚本路径回配的代码候选已被 BLOCK 并恢复，避免将同脚本的其他合法调用误替换或删除。现役 Fleet Ops checkout、crontab、服务频率及工具均未改；配置候选未提交、未安装或部署。`git diff --check` 通过；未运行测试或生产工具。采纳此候选仍需后续按该仓已有变更流程进入权威 checkout 并做适当验收。

证据：[cron 声明对齐候选与独立复核](../evidence/tracki-hub-service-inventory-declaration-alignment-20261213T0555CST.json)。


## 54. Candidate declaration matches live service-inventory cron (2026-12-13 05:57 CST)

用隔离候选 manifest 对当前实机 crontab 做只读对账，并显式以现役 canonical repo/home 展开路径。`service-inventory` 从之前的 missing + undeclared 变为 `ok`，没有该脚本的无主行；全局仍有 3 条其他 undeclared cron，未逐项处理。本次只调用 `read_crontab`/`diff`，没有运行 `--install`、没有执行服务脚本或测试。候选仍只在远端独立 worktree，未提交或安装。


## 55. J03 Mac-04 model volume mount guard current state (2026-12-13 05:58 CST)

只读复核 Mac-04：Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 当前挂载于 `/Volumes/Model`。oMLX 配置实际只引用内部目录 `/Users/xiamingxing/.local/share/work-agent/models`，`model_fallback=false`；headless LaunchDaemon 正在运行，健康端点为 healthy，报告 MiniCPM5 默认模型、2 个模型、1 个已加载。

`com.work-agent.model-volume-mount` 系统 LaunchDaemon 确实已加载，`RunAtLoad=true`、每 60 秒运行一次，当前 job 为周期性退出状态、累计 6955 次、最近退出码 0。脚本只在该 UUID 已出现但未挂载时调用 `diskutil mount`；它没有 gate/order oMLX 服务。因此当前 oMLX 对外置卷无依赖，外盘导入仍暂停；未来若把 `/Volumes/Model` 加入 `model_dirs`，仍需先验证开机时序和缺盘行为。未重启、卸载卷、改设置或重载服务，冷启动仍未验收。

证据：[Mac-04 Model 卷与挂载守护现读](../evidence/tracki-j03-mac04-model-mount-guard-current-20261213T0558CST.json)。


## 56. Hub Tailnet guards and standby observation current (2026-12-13 06:01 CST)

在 unit-mac-03 只读运行 `standby_uptime.py --status`、`serve_guard.py --check` 与 `vip_guard.py --check`。备用中枢 10/10 样本、2 天、成功率 100%，每次覆盖 28/32 节点，耗时 126.5–184.5 秒；这只证明数据面采集持续出数，不是接管演练。普通 serve 检查 PASS（3000、18633、18634、18636、18637 五个 listener）；VIP 检查 PASS（hawkui-fleet、ops-console、world-observatory 三项）。这些配置检查不等于应用级可用或故障切换成立。

`standby_uptime.py` 与 `vip_guard.py` 当前为 Fleet Ops 权威 checkout 中的 untracked 文件；`serve_guard.py` 已受 Git 跟踪。三条 cron 实际在跑但 `hub-crontab` 尚有 3 条 undeclared。未登记这三项：前两项缺少权威跟踪源；serve guard 虽有跟踪源，仍需确认其服务属主和持久声明范围。未触发 guard 修复模式或任何 Tailnet 配置变更。

证据：[hub Tailnet guard 与备用采集现读](../evidence/tracki-j01-hub-tailnet-guards-and-standby-current-20261213T0601CST.json)。


## 57. Hub cron source declarations aligned for tracked jobs (2026-12-13 06:10 CST)

Fleet Ops 权威 checkout 的 `config/hub-crontab.toml` 当前包含两项现役声明对齐：`service-inventory` 移除 debug-only `--max-nodes 8`；`serve-guard` 登记现役 */5 作业及其精确日志重定向。后者源码 `tools/serve_guard.py` 已跟踪，Git 历史显示其由 Fleet Ops 运维中枢引入；默认运行模式会执行 Tailscale Serve 自愈，`--check` 才是只读。新增仅为源清单工作树改动，不改现役 crontab，不触发自愈。最终独立复核 CLEAR / APPROVE，未提交/安装；评审报告见 [serve-guard 独立复核](../evidence/serve-guard-manifest-code-review.md)。

权威 checkout 的只读 `tools/hub_crontab.py --check --json` 返回 `missing=[]`、`mismatched=[]`、`duplicated=[]`；仍有 2 条 undeclared（`standby_uptime.py`、`vip_guard.py`），两者源文件均未受 Git 跟踪；`live_count=18`、`declared_count=16`。`git diff --check -- config/hub-crontab.toml` 通过；未运行测试。证据：[cron 声明和来源状态](../evidence/tracki-hub-cron-canonical-alignment-and-ownership-20261213T0610CST.json)。

## 58. Mac-04 internal oMLX recovery state and remaining runtime signals (2026-12-13 06:05 CST)

对 Mac-04 做只读复核以响应恢复内置服务批准。设置已符合目标：`model_dirs` 仅包含内部模型目录，`model_fallback=false`；system LaunchDaemon `com.local.work-agent.studio-omlx-headless` 当前 running，PID 83487 独占监听 `127.0.0.1:8000`，`/health` 返回 healthy，默认 MiniCPM5-1B-MLX，2 项模型、1 项 loaded。两次查询均读到 `runs=2171`、`last exit code=3`，检查间计数未增加；stderr 文件共 3,705 行，其中 184 行为 `Errno 48 Address already in use`；末组位于第 3,632–3,640 行且错误行本身无时间戳，随后第 3,642 行记录 `Uvicorn running on http://127.0.0.1:8000`。当前 PID 已运行约 6 小时 48 分且 health 正常；可确认同一日志随后成功监听，但无法确定此前端口竞争来源，仍需后续冷启动窗口取证。

同机还运行从 `/Volumes/Model` 启动的其他模型相关进程，监听 8082、8083、9000、4000 等独立端口；未停止或改动这些进程。Model 卷当前挂载。没有重载/重启服务，没有导入或删除模型；未做冷启动验证。证据：[Mac-04 当前模型服务和监听读数](../evidence/tracki-j03-mac04-internal-service-and-model-processes-20261213T0605CST.json)。


## 59. Mac-04 Time Machine destination remains unconfigured (2026-12-13 06:14 CST)

在 Mac-04 对此前的现场状态进行只读刷新：`tmutil destinationinfo` 仍为 `No destinations configured`；`tmutil latestbackup` 返回 Error 17、无法挂载目标；备份会话 `Running=0`。此前用户决定先只接盘、稍后设置，因此未添加目标、擦除磁盘或启动首备。现有 `tasks/USER-ACTIONS.md` 已有该操作待办，本次不重复登记。证据：[Mac-04 Time Machine 目标现读](../evidence/tracki-j05-mac04-time-machine-no-destination-20261213T0614CST.json)。

## 60. Creator-approved Mac-04 internal oMLX recovery rechecked (2026-12-13 08:04 CST)

创造者批准备份设置、恢复内置模型目录并验证受管服务。最新只读复核显示目标已满足：`~/.omlx/settings.json`（0600）中的 `model.model_dir` 和唯一 `model.model_dirs` 均指向内置 `/Users/xiamingxing/.local/share/work-agent/models`，`model.model_fallback=false`。系统 LaunchDaemon `com.local.work-agent.studio-omlx-headless` 为 running，PID 83487 监听 `127.0.0.1:8000`；健康端点 HTTP 200，状态 healthy，默认 MiniCPM5-1B-MLX，2 个模型、1 个已加载。LaunchDaemon `runs=2171` 与上一次实读相同，未观察到新的重启循环。因现状已经满足批准目标，本次没有重写设置、备份副本、重载/重启服务、导入外盘模型、改默认模型/启动项或读取凭据。证据：[Mac-04 恢复目标现读](../evidence/tracki-j03-mac04-internal-service-recovery-approved-current-20261213T0804CST.json)。冷启动、外盘模型导入及缺盘恢复仍未验收。

## 61. J01 periodic health refreshed; two live Hub jobs still lack source ownership (2026-12-13 08:07 CST)

从 unit-mac-03 只读刷新：自然周期 service-health snapshot 时间为 08:05:38 CST；A/B CoreDNS 的 address/TCP/UDP、网络节点 HTTPS/TLS expiry 共 3 个登记服务面均 PASS。`hub_crontab.py --check --json` 仍为 18 条 live / 16 条 declared，missing/mismatched/duplicated 均为空；两条未声明项仍是 `standby_uptime.py` 与 `vip_guard.py`。Hub checkout HEAD `8b54b20`，`config/hub-crontab.toml` 仍为既有脏改，两个源文件仍未跟踪，摘要未变。`vip_guard.py` 默认模式在 VIP 缺失时会调用 Tailscale Serve 重广告，属于网络配置写操作。B01 责任路由仍待回执；未安装 cron、未运行 guard、未采纳源码、未提交或变更网络。证据：[J01 周期健康与 Hub cron 来源阻塞现读](../evidence/tracki-j01-hub-periodic-health-and-cron-owner-block-20261213T0805CST.json)。

## 62. J01 read-only service-health consumer contract delivered to AGY (2026-12-13 08:15 CST)

基于 unit-mac-03 当前权威周期产物定义只读消费合同：`~/.local/state/fleet-ops/service-health/service-health.json` 是 schema 1，文件 0600，由 `unit-mac-03` 观察并内含源 `observed_at`；端点以登记 ID 为键，字段为 `host/status/checks/observed_at`，网关 `gateway_checks` 可选。源实现明确 `status=PASS` 当且仅当该端点所有 checks 为 PASS，否则为 `DEGRADED`。消费者按嵌入的 `observed_at` 判断新鲜度，不能用文件 mtime 或消息交付时间代替；缺失、不可读、陈旧或未出现的端点不得折成 PASS。08:10:38 CST 实读三个登记端点均 PASS。以现有 collaboration mailbox 交付一份只读快照与字段合同；未创建新 API、未授予直接跨主机读取权限。该快照不证明故障接管/回切、失败通知送达、全舰队健康或 Observatory 已采纳。证据：[J01 AGY 消费合同与真实快照](../evidence/tracki-j01-agy-readonly-service-health-contract-20261213T081038CST.json)。
## 63. J03 internal inference result and J05 Track-I feedback (2026-12-13 CST)

11:35 CST 在 `unit-mac-04` 对已运行的受管 oMLX 内置 MiniCPM5 做两次有界 loopback 请求，均为无敏感算术输入。认证值仅在目标 Python 进程内存中从既有受保护设置读取，并仅进入 HTTP Authorization 头；未输出、保存或改变配置。首次 HTTP 200 但 16 个 completion token 全为 reasoning、没有可见答案；第二次显式关闭 thinking 后 HTTP 200，返回 `4`，耗时 0.052 秒。没有加载/卸载模型、重启服务、访问外置卷或写目标端文件。该证据补上内置模型短请求可用性，不证明外盘模型资格、冷启动/重启恢复、缺盘行为、gateway 路由或 D0。详见[本次推理回执](../evidence/tracki-j03-mac04-internal-inference-live-20261213T1135CST.json)。

同日对 Track-A 的 J05 / ISC-13 试用材料给出**部分采用**：把这次克隆级恢复、限定应用路径验证与逐文件全量完整性、当前服务可用性、快照恢复能力分开表述。本次反馈只读 `acceptance.md` 与 `j05-projection.json`，未重算三份原件摘要、未操作备份/设备/看板。投影所列 12:28:06 至 13:03:04 是 34 分 58 秒事件时间窗，不代表实际工时；实际核验工时及返工量未测。PBS 快照保留/prune 仍归其实际属主处理。该反馈未改变备份恢复执行或清理状态。
## 64. J01 natural service-health cycle refreshed after prior receipt (2026-12-13 CST)

11:43 CST 从 MBP 经既有严格 `unit-mac-03` SSH alias 只读刷新 Fleet Ops 周期产物。源 `observed_at=11:40:41.781 CST`，文件年龄约 142 秒；三个登记端点均 PASS：A/B CoreDNS 的 address/TCP/UDP，以及网络节点 HTTPS/TLS expiry。未手动触发 cycle、改配置、发告警或进行接管。相比 08:05 CST 的先前样本，本次证明后续自然周期仍产出新鲜状态；仍不证明物理上游独立、A/B 接管回切、告警送达或 Observatory 消费验收。证据：[J01 11:40 CST 自然周期读数](../evidence/tracki-j01-natural-cycle-live-20261213T1140CST.json)。

## 65. J05 PBS scheduled verification read-only status (2026-12-13 11:50 CST)

从 MBP 经 Fleet Ops `bot-05` alias 只读连接。先比对现存 SSH 主机密钥 pin 与当前端点 Ed25519 指纹一致，再强制 `StrictHostKeyChecking=yes`。PBS 在 `proxmox-backup-server` 容器中运行；读取容器内 `verify-job list` 和最近 100 条 task 摘要，没有启动 verify、prune、restore，也没有读取备份载荷或任务日志。登记有 `verify-backup1`，目标 `backup1`，计划 `18:15`，`ignore-verified=true`、`outdated-after=30`。最近 100 条中找到 10 次 verificationjob，10 次均为 `OK`；最新三次分别为 2026-12-12、11、10 日 18:15 UTC（即次日 02:15 CST）。这是定时验证作业成功的证据，不证明所有归档/历史快照均已验证，也不证明应用级恢复、完整保留或异机故障域独立。无配置变更。证据：[PBS 验证作业及近期状态](../evidence/tracki-j05-pbs-verification-jobs-live-20261213T1150CST.json)。

## 66. J05 latest PBS verification task log coverage (2026-12-13 11:54 CST)

只读读取上节最新一次 `verificationjob` 的任务日志。该次任务发现 `backup1` 中 3 个组：`ct/110`、`vm/101`、`vm/102`，各 8 个快照。每组最新快照均执行对象校验，日志报告 0 errors；其余 21 个快照因 “recently verified” 跳过。结合 `outdated-after=30`，本次任务是滚动刷新最新快照并依赖近期验证记录跳过旧快照，不是每次重读全部 24 个快照。没有启动任务、读取备份载荷或变更配置。该日志增强了定时校验覆盖证据，但仍不证明 21 个跳过项的精确上次校验时间、完整历史归档范围、应用级恢复或独立故障域。详见[同一 PBS 验证回执的任务日志补充](../evidence/tracki-j05-pbs-verification-jobs-live-20261213T1150CST.json)。

## 67. J05 PVE backup scope and VM 99110 reappearance (2026-12-13 12:00 CST)

从 MBP 经 `exec-host-01` 的严格 host-key pin 只读读取 PVE 备份任务、VM 状态、配置和任务历史。当前登记 5 个启用的 snapshot job：101/102 各有 `backup-staging` 与 `bot-05-pbs` 目标，110 同样有这两个目标；它们与 PBS 当前可见的 `vm/101`、`vm/102`、`ct/110` 三组相符。此项是配置范围，不单独证明各 job 本次窗口均成功；`backup-staging` 与 `backup-hdd` 故障域独立仍未证实。

VM 99110 当前再次存在但为 stopped、`onboot=0`、无虚拟网卡；cloud-init `ipconfig0` 仍保留 `192.168.77.11/24`。`vm-fast` 上 64 GiB 系统卷和 4 MiB cloud-init 卷仍在，防火墙文件也存在。PVE 任务历史显示 12/12 05:02 UTC `qmdestroy OK` 后，12/12 15:32 UTC 又发生 `qmrestore OK`，来源是 PBS `vm/101/2026-12-11T17:30:05Z`，随后 `qmstart OK`、`qmshutdown OK`。因此 12/12 的清理回执描述的是更早的实例，当前克隆是之后重新恢复并隔离启动的实例。`root@pam` 任务记录不能辨认具体发起者或授权引用。当前实例没有再次删除；需要清理时必须按此具体实例核实属主与有效授权。无网络或存储配置变更。证据：[VM 99110 现态及重新恢复任务链](../evidence/tracki-j05-vm99110-reappeared-after-cleanup-current-20261213T1200CST.json)。

## 68. J05 Mac-04 Time Machine destination remains absent (2026-12-13 12:02 CST)

通过严格 host-key pin 的 `unit-mac-04` SSH alias 只读复核：`tmutil destinationinfo` 仍为 `No destinations configured`，备份会话 `Running=0`，`tmutil latestbackup` 返回挂载失败 Error 17。`/Volumes/TimeMachine` 当前已挂载为 1 TB USB/APFS 卷，SMART 为 `Verified`。与用户此前“稍后再设置”的决定一致，没有在 Time Machine 中选择/接管、擦除或写入目标盘，也没有启动首备。当前尚无可证明的 Time Machine 恢复点。证据：[Mac-04 Time Machine 现读](../evidence/tracki-j05-mac04-timemachine-current-20261213T1202CST.json)。

## 69. J03 Mac-04 internal inference quality recheck (2026-12-13 12:08 CST)

从 MBP 经严格 SSH alias 只读核验 `unit-mac-04`：系统启动时刻仍为 2026-12-08 09:58:30 CST；受管 oMLX LaunchDaemon 为 running、PID 83487、runs=2171、health healthy、默认 MiniCPM5-1B-MLX、loaded_count=1。Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 当前已挂载，SMART Verified。60 秒周期挂载守护最近退出码 0，但这不证明它为 oMLX 提供启动顺序或缺盘门控。

为复核当前原生推理质量，对已加载内置 MiniCPM5 向仅回环地址发出四次有界、无敏感内容请求（温度 0、关闭 thinking）：同一算术提示重复两次、改写算术提示且提高 token 上限一次、固定词 BLUE 指令一次。四次均 HTTP 200；三个算术提示均返回 `2` 而非预期 `4`，固定词指令正确返回 `BLUE`。这说明端点和基本固定词遵循可用，但当前算术质量样本失败；这是小型诊断样本，不是广义基准。凭据只在目标 Python 进程内存中从受保护设置读取并放入 HTTP Authorization 头，未回显、落盘或改配置。此次未加载/卸载模型、访问外置卷文件、改设置、重启服务或改 LaunchDaemon。不能把上一次单次正确算术响应扩展成稳定推理资格；外置模型、冷启动、缺盘恢复及 gateway 路由仍未验收。

证据：[Mac-04 原生模型推理质量复核](../evidence/tracki-j03-mac04-native-inference-quality-recheck-20261213T1208CST.json)。

同轮后续只读核对设置与 catalog：`model_dir`/唯一 `model_dirs` 均为内置目录，fallback=false；oMLX catalog 两个 ID 与内置目录名一致。MiniCPM5 的 `config.json` 声明 `LlamaForCausalLM`，与 OpenBMB 官方 MLX 模型卡一致，因此不能把该架构名本身当作错载证据；没有散列或校验权重内容。当前仍无法定位算术错误根因，也没有因该读数重载模型或服务。

## 70. J01 Hub schedule declaration and live service-health delta (2026-12-13 12:14 CST)

在 `unit-mac-03` 以仓库所需 Python 3.13 运行 `hub_crontab.py --check --json`。首次使用系统 `python3`（3.9）失败于 `tomllib` 不存在；改用已安装的 `/opt/homebrew/bin/python3.13` 后只读校验成功：live/declaration 均 18，missing/mismatched/undeclared/duplicated 全为空。与§61旧快照的 18 live/16 declared、两项 undeclared 已不同，说明该历史状态已被实物/声明更新，不应继续当作当前阻塞。

同机只读读取 Fleet Ops service-health 快照：源快照年龄 239 秒；3 个登记端点均 `PASS`，A/B CoreDNS 均通过地址、TCP、UDP，网络入口通过地址、HTTPS、TLS expiry，且网关 liveness/readiness 通过。没有安装/改 cron、调用 guard 自愈、改网络配置或跑测试。此读数不证明 A/B 实际故障切换、告警送达、全舰队健康或消费者采纳。

证据：[Mac-03 运维中枢声明和周期健康现读](../evidence/tracki-j01-mac03-hub-cron-and-service-health-live-20261213T1214CST.json)。

紧接着由 `unit-mac-03` 对登记的 A/B CoreDNS 地址做独立 DNS 查询：`ops.remote.svc.unit.internal A` 经 UDP 与 TCP 分别查询 `100.127.82.84` 和 `100.111.221.105`，四次均收到相同答案 `100.127.82.84`。这补充了对源快照的直接协议读数，但没有进行服务失效/接管，不证明故障域独立或完整 zone 正确。证据：[Mac-03 A/B DNS 直接查询](../evidence/tracki-j01-mac03-direct-ab-dns-queries-20261213T1216CST.json)。

## 71. J05 live PVE backup window and failure-domain recheck (2026-12-13 12:26 CST)

从 MBP 通过仓内 `pve_backup_integrity_audit.py` 使用既有 PVE SSH 只读身份、严格主机密钥 pin 读取源端归档目录；以 sample-size 0 避免读取/哈希大型归档。随后按 PVE 本机 `/nodes/exec-host-01/tasks` 的真实接口只读读取最近 `vzdump` 任务及对应任务日志，并读取 PBS storage content 与 storage/mount 元数据。观察到最近五个任务均为 OK：01:30 VM101/102→`bot-05-pbs`、00:45 CT110→`bot-05-pbs`、23:15 CT110→`backup-staging`、22:00 VM101/102→`backup-hdd`、21:00 VM101/102→`backup-staging`。`bot-05-pbs`/`backup1` 为 active；可见 `ct/110`、`vm/101`、`vm/102` 各 7 个快照，最新分别为 12/12 16:45:00Z、17:30:01Z、17:30:03Z。

本地 MBP 归档 40 份、PVE 源端 22 份，22 份同名配对，18 份仅本地保留、0 份仅源端存在；两端最新归档名一致，为 `vzdump-lxc-110-2026_12_12-23_15_01.tar.zst`。未做哈希，本地/源端字节一致性本次仍是 UNJUDGEABLE。实测 `backup-hdd` 路径为 `/mnt/pve/backup-staging/hdd`，位于 `backup-staging` 的 ext4 挂载 `/dev/mapper/pve-backup--staging` 下，二者是同一故障域，不能算独立副本。PVE 的 `root@pam` task actor 不能识别具体发起者或授权。此次没有读取备份载荷、恢复、删除、prune、改存储、改 VM99110 或 Time Machine 设置。PBS verify 的较早同日读数单独留存，本轮未刷新其任务状态。证据：[J05 PVE 备份窗口与故障域现读](tracki-j05-live-pve-backup-window-20261213T1226CST.json)。

## 72. J05 VM 99110 isolated clone current state (2026-12-13 12:29 CST)

在 PVE 只读复核 VMID 99110：当前 `stopped`、`onboot=0`，配置无虚拟 NIC，仍保留 64 GiB `vm-fast:vm-99110-disk-0` 和 cloud-init 卷；cloud-init `ipconfig0` 仍指向 `192.168.77.11/24`。因此当前实例是停止且无虚拟网卡的克隆，不是清理完成，也不是应用在线。未启动、修改配置、挂网、分离磁盘或删除；此前关于是否清理的选择仍未收到答复，继续保留现状。证据：[VM 99110 当前隔离状态](../evidence/tracki-j05-vm99110-isolated-clone-current-20261213T1229CST.json)。

## 73. J05 PBS service owner registry check (2026-12-13 12:31 CST)

只读解析 Fleet Ops `inventory/hosts.toml`：`bot-05` 登记为 `role=backup`、`node_types=[bot,storage]`、active；端点 `bot-05-pbs` 登记为 `pbs-api:8007`、active。两条记录均无 `owner` 字段，因此 PBS 的实际服务属主仍为 UNKNOWN；Track-I 保持基础设施事实采集和交接责任，不代签 PBS 专项变更或 prune。此前 mailbox 消息已向 B01 并抄送 B03 请求现有属主/核验入口；截至本读数仅确认消息已落邮箱，尚无 ACK。证据：[PBS 责任登记缺口](../evidence/tracki-j05-pbs-service-owner-registry-read-20261213T1231CST.json)。

## 74. J01 natural service-health cycle refreshed (2026-12-13 12:30 CST source sample)

从 MBP 通过 `unit-mac-03` 严格 SSH alias 只读获取现有自然周期快照，不手动调用 collector。schema 1 源 `observed_at=2026-12-13 12:30:40.866 CST`，读取时约 166 秒；三个登记端点均 PASS：`infra-net-01-coredns` address/TCP/UDP、`infra-net-01-ops-https` address/HTTPS/TLS expiry、`infra-ops-01-coredns` address/TCP/UDP。顶层没有统一 status，`gateway_checks` 为空；不把空值解释为 gateway PASS。没有发生接管、回切、告警发送或配置变更。证据：[J01 自然周期健康读数](../evidence/tracki-j01-natural-cycle-live-20261213T1234CST.json)。

## 75. J03 Mac-04 managed internal oMLX service live check (2026-12-13 12:38 CST)

从 MBP 经严格 host-key 校验的 `unit-mac-04` SSH 只读复核。`com.local.work-agent.studio-omlx-headless` LaunchDaemon 为 running、active count 1；本机回环 `/health` 返回 HTTP 200、`status=healthy`、默认 `MiniCPM5-1B-MLX`、model_count=2、loaded_count=1。安全摘要显示唯一 `model_dirs` 为内置路径 `/Users/xiamingxing/.local/share/work-agent/models`，`model_fallback=false`。因此先前批准的内置模型服务恢复当前实际运行正常；这次没有触发推理、载入/卸载模型、访问外置 Model 卷、重启服务或修改配置。该读数不证明推理质量、冷启动、Model 卷启动顺序/缺盘行为、网关路由或备份恢复。证据：[Mac-04 内置 oMLX 服务现读](../evidence/tracki-j03-mac04-native-service-live-20261213T1238CST.json)。


## 76. J01 gateway checks absent from latest natural snapshot (2026-12-13 12:47 CST)

MBP 通过既有 `unit-mac-03` SSH alias 只读检查 Fleet Ops 权威文件 `~/.local/state/fleet-ops/service-health/service-health.json`。源快照 `observed_at=2026-12-13T04:45:43.016378Z`，读取年龄 107 秒；三个登记端点仍为 3/3 PASS，但 `gateway_checks` 缺失/为空（0 项）。12:14 CST 的先前快照曾报告 gateway liveness/readiness；12:30 CST 快照已为空，因此不能把当前缺项解释为网关健康，也不足以判定网关故障。生产采集器是否漏采或 schema/source 改变仍 UNKNOWN。没有手动运行 collector、触发切换/告警、改配置或重启服务。证据：[最新网关监测缺项现读](../evidence/tracki-j01-gateway-checks-absent-live-20261213T1247CST.json)。


## 77. J01 gateway readback correction: nested endpoint checks PASS (2026-12-13 12:52 CST)

更正§76及其同步状态：Fleet Ops schema 将 `gateway_checks` 放在 `endpoints[endpoint_id]` 内；§76 的读数投影只查顶层字段，不能据此声称网关检查缺失。12:45:43Z 快照未保留嵌套字段读数，其嵌套值为 UNKNOWN。随后 12:50:46Z 的新鲜源快照明确显示 `infra-net-01-ops-https.gateway_checks={liveness: PASS, readiness: PASS}`，三个登记端点均 PASS；该周期 reconciler 的 `unknown=0`、`delivery_failures=0`。因此撤回“J01 当前网关检查缺失”的判断，不需要据该误读派发源端修复。没有调用 collector、触发切换/告警或改变配置。证据：[网关嵌套字段读数纠错](../evidence/tracki-j01-gateway-checks-readback-correction-20261213T1252CST.json)。


## 78. J02 bot-02/03 current worker service isolation readback (2026-12-13 12:55 CST)

从 MBP 经登记 Tailscale IP，以 `BatchMode=yes`、`StrictHostKeyChecking=yes` 对 bot-02/03 只读查询。两机 `worker.service` 均 active，`User=root`；已有 CPUQuota=150%、MemoryMax=4 GiB、TasksMax=100、Restart=always、KillMode=control-group，但 `NoNewPrivileges=no`、`PrivateTmp=no`、`ProtectSystem=no`、`ProtectHome=no`，kernel tunables/modules 保护也为 no。故当前存在资源上限，但未启用这些 systemd 权限/文件系统/内核隔离项；这不等同于任务级宿主隔离或正式 Worker 准入。没有重启服务、修改 unit/drop-in、投递任务或签发准入。后续生产 hardening 需核实单机 canary 的具体授权与维护窗口。证据：[bot-02/03 worker 隔离现读](../evidence/tracki-j02-bot02-03-worker-isolation-live-20261213T1255CST.json)。

## 79. J03 Mac-04 internal managed oMLX live recheck (2026-12-13 13:01 CST)

从 MBP 经严格 SSH 对 `unit-mac-04` 只读刷新。`/Volumes/Model` 当前已挂载；受管 `system/com.local.work-agent.studio-omlx-headless` 为 running、active count 1，启动器位于内置应用/Work-Agent 路径。设置只登记一个内置模型根、`model_fallback=false`；health 为 healthy，默认 `MiniCPM5-1B-MLX`，目录模型数 2、已加载 1。另有 4 条进程命令行引用 `/Volumes/Model`；本轮未把它们归属于受管 LaunchDaemon 或其他已确认服务，也未停止/重启。未读 API 凭据、未发起推理或模型导入。证据：[Mac-04 受管 oMLX 与外置卷进程现读](../evidence/tracki-j03-mac04-managed-omlx-recheck-20261213T1301CST.json)。该读数确认内置受管服务此刻健康，不证明冷启动、缺盘恢复、外盘模型资格或推理质量；外置引用进程仍是待归属的运行态事实。

## 80. J03 follow-up: active oMLX LaunchDaemon attribution (2026-12-13 13:04 CST)

补充§79：只读查询确认 `com.omlx.autostart`、`com.omlx.gateway`、`com.omlx.resident` 三个系统 LaunchDaemon 均为 running、active count 1；其 PID 分别对应此前看到的持久 SSH 客户端进程。仍有 4 条命令行引用 `/Volumes/Model`。因此外置运行引用不是简单的孤儿命令；但仅凭这些读数尚未证明每个外置运行子进程与哪个具体服务脚本之间的完整调用关系。它们与 `com.local.work-agent.studio-omlx-headless` 内置模型受管服务并行存在。没有读取凭据/环境变量，没有改 plist、重启或终止服务。证据：[Mac-04 oMLX LaunchDaemon 归属现读](../evidence/tracki-j03-mac04-omlx-launchd-attribution-20261213T1304CST.json)。未获具体停用授权前保留现状；外置模型导入和冷启动验证继续暂停。

## 81. J03 follow-up: external runtime is launched through local SSH daemons (2026-12-13 13:08 CST)

继续以只读 socket 与进程父子关系对账：`com.omlx.autostart` 的 SSH 客户端连接本机 `[::1]:22`，对应的 sshd session 子进程启动 `/Volumes/Model/omlx` 下的 autostart；`com.omlx.gateway` 同样自连本机 sshd，并启动 `/Volumes/Model/omlx/gateway` 下的 LiteLLM。`com.omlx.resident` 的本机 SSH session 启动内部 `run-resident.sh`。四条 `/Volumes/Model` 命令行引用中另有一条仍未归属。故外盘 autostart 与 gateway 确实由常驻 LaunchDaemon/本机 SSH 管理，不是孤儿；但其与内置 Work-Agent 服务并行的业务用途还未裁决。`tasks/USER-ACTIONS.md` 现有授权门仍要求在可观察设备且有本机恢复入口的维护窗口，当前没有执行该变更。没有停启进程、改服务或加载模型。证据：[Mac-04 oMLX 本机 SSH 启动链](../evidence/tracki-j03-mac04-self-ssh-runtime-chain-20261213T1308CST.json)。

## 82. J03 correction: Model volume also serves LM Studio runners (2026-12-13 13:10 CST)

更正§81 对 4 条外置卷进程命令行引用的归类：逐条读到两条 oMLX 引用（PID 39786 autostart、PID 63219 gateway）以及两条 `/Volumes/Model/LMStudio` 模型路径引用（PID 524、537）。用户域 LM Studio LaunchAgent 为 active，应用 PID 39373；两个 runner 自身 PPID=1，故本轮不把该 LaunchAgent 与 runner 父子关系写成已证明。此前“另有一条未归属”的表述由此次更细分类替代。结论是 Model 卷当前同时承载 oMLX 与 LM Studio 模型路径，不能视为仅供 oMLX 的卷。未停止服务、卸载卷、改配置或请求加载模型。证据：[Model 卷消费者分类纠正](../evidence/tracki-j03-mac04-model-volume-consumers-correction-20261213T1310CST.json)。冷启动/缺盘保护候选仍需按 `tasks/USER-ACTIONS.md` 的现场可观察与本机恢复入口要求，等待维护窗口，不在本轮安装。

## 83. J03 correction: model directory name did not establish LM Studio ownership (2026-12-13 13:13 CST)

更正§82及其邮箱状态：PID 524、537 的解释器来自 oMLX app bundled Python，模块均为 `mlx_lm.server`，其模型路径落在 `/Volumes/Model/LMStudio/...`。`launchctl blame` 对这两个仍可见的 PID 返回“not managed by launchd or does not exist”，PPID 均为 1，因此直接父级/创建方仍不可判。用户域 LM Studio GUI LaunchAgent 虽 active，但没有证据证明它启动了这两个 runner；目录名不能当作服务归属。当前最准确分类是 4 个 oMLX 栈相关 Model 卷引用（autostart、gateway、两个 bundled `mlx_lm.server`），其中后两者的直接创建方未证明。未停启或改动服务。证据：[运行时属主纠正](../evidence/tracki-j03-mac04-runtime-owner-correction-20261213T1313CST.json)。

## 84. J03 mount guard deployment scope and live partial-install readback (2026-12-13 13:20 CST)

只读核对隔离候选 `fleet-ops-j03-model-mount-refresh-fix-20261213`：HEAD `5a15489f14d6ff730684beb17cbb11a9a9d28681` 与当前远端 `origin/main` 相同；候选工作树仍有未提交改动，原样保留。部署脚本不是 mount-guard-only：除三个 runner、用户态/系统态 helper 和 mount LaunchDaemon 外，还会写三组 localhost-only forced-command key 与 `authorized_keys`，事务重载四个系统 LaunchDaemon，默认执行备份裁剪并只保留最近 3 份。`--no-launchd` 路径不会安装 system mount guard。因此当前实现不能直接用于仅部署守护的窄操作。

从 MBP 严格 SSH 对 Mac-04 做只读复核：`/Volumes/Model` 已挂载；mount plist 与 `/usr/local/libexec/work-agent-model-volume-mount.sh` 存在，但系统 helper `/usr/local/libexec/work-agent-model-volume-common.sh` 及两个用户态 guard helper 缺失。`sudo -n launchctl print` 被拒绝（需要现场 sudo），所以本次系统域 LaunchDaemon 运行态及 managed oMLX 状态标 UNKNOWN，不沿用其他时点读数代替。未修改设置、SSH 授权、LaunchDaemon 或备份，未重载服务。生产安装暂缓至有本机恢复入口的可观察维护窗口；当前可继续准备一个不触碰 `authorized_keys`、不重载无关 LaunchDaemon、且保留历史备份的窄部署方式。证据：[挂载守护部署范围与现场现读](../evidence/tracki-j03-mount-guard-scope-review-20261213T1320CST.json)。

## 85. J03 mount guard candidate final review and Mac-04 current readback (2026-12-13 14:06 CST)

隔离候选 `/private/tmp/fleet-ops-j03-model-mount-refresh-fix-20261213` 的 mount-guard-only installer 完成限定修复。作者用单一 `ssh -tt` 会话运行 `sudo -v && sudo -n`，事务脚本先放在远端 staging 文件，不再由 stdin/TTY 混输。`--check` 对已加载、明确缺失、launchd 查询未知、sudo 不可用给不同结果；事务 fixture 实际运行提取出的远端 payload，验证备份 copy 失败时目标原样、恢复失败时 `ROLLBACK_INCOMPLETE` 并退出 70，成功路径只 bootstrap 专用守卫 label。独立只读终审为 `WATCH / APPROVE`，仅代表候选质量，不是生产安装批准。MBP 独立复验 shell syntax、安装器 14 项、相关 82 项、inventory check、JSON 与 whitespace 均通过。原候选 evidence 的生成时间曾写为未来时刻，已更正为文件实测 mtime 14:02:04 CST。

同一时段对 Mac-04 只读检查：Model 卷已挂载；`~/.omlx/settings.json` 当前唯一模型根是内置 `/Users/xiamingxing/.local/share/work-agent/models`；`127.0.0.1:8000` 有 listener，`/v1/models` 与 `/api/status` 返回 401（认证要求），`/api/v1/models` 为 404。当前用户域 `launchctl list` 未列出 `com.omlx`，不能据此推断 system 域状态。当前读数表明内置模型根配置和受保护 HTTP listener 存在，但 API ready、模型 loaded 和推理质量仍未知；因此本次不改配置或重载服务。未读取 API 凭据、未发起模型加载/推理，也未改变设备。

生产守护安装仍等待可观察维护窗口及现场本机恢复入口；Mac 冷启动、Model 延迟挂载、缺盘安全失败及真实 launchd 验收尚未完成。详见[隔离候选终审与 Mac-04 现读](../evidence/tracki-j03-final-candidate-and-mac04-live-20261213T140639CST.json)。候选实现证据位于 `/private/tmp/fleet-ops-j03-model-mount-refresh-fix-20261213/.omo/evidence/j03-narrow-mount-guard-installer-20261213.json`，独立终审位于 `/private/tmp/fleet-ops-j03-model-mount-refresh-fix-20261213/.omo/evidence/j03-narrow-mount-guard-final-review2.md`。

## 86. J03/J04 live continuation (2026-12-13 14:14 CST)

从 MBP 只读复核 Mac-04：Model 与 TimeMachine 卷均已挂载，`system/com.local.work-agent.studio-omlx-headless` running、active count 1，loopback `/health` 为 HTTP 200。对隔离 mount-guard installer 执行 `--check` 返回 3：8 个目标文件均与候选不同，LaunchDaemon 状态为 UNKNOWN（远端 sudo 不可用）；没有执行 apply、读取凭据或更改设备。故 J03 内置推理当前有服务响应，启动保护仍未部署。

J04 只读查询显示 `unit-mac-02` 的 `memory-hub/runtime/mos/store.json` 位于内部 APFS Data 卷，卷水位 16%，目录/文件权限分别为 0700/0600。NAS `/volume1` 当前约 1% 已用，但先前拟用的 `/home/xiamingxing/.local/backups/memory-hub` 目录不存在，其上级 `.local` 为 0777；未做写入测试、建目录、读取或复制记忆数据。该目的地合同需要改为属主私有目录并取得数据副本的具体批准，NAS 静态加密仍 UNKNOWN。原读数详见[本轮 J03/J04 只读现读](../evidence/tracki-j03-j04-live-continuation-20261213T1414CST.json)。

## 87. J01 authoritative network health current read (2026-12-13 14:18 CST)

从 MBP 经严格 SSH 直接读取 `unit-mac-03` Fleet Ops 权威文件 `~/.local/state/fleet-ops/service-health/service-health.json`，文件 mtime/source observation 为 14:16:17.783 CST，读取时年龄 104.2 秒。3 个登记端点均 PASS：A/B CoreDNS address/TCP/UDP，网络中枢 HTTPS address/HTTPS/TLS expiry；HTTPS 的 gateway liveness/readiness 也均 PASS。本次未触发 collector、周期任务、故障注入、告警或配置变更。此读数证明当前源快照新鲜且健康，不证明独立 WAN/物理故障域、故障切换与回切、通知送达或 World Observatory 采纳。详见[权威网络健康现读](../evidence/tracki-j01-authoritative-network-health-live-20261213T1418CST.json)。

## 88. J04/J05 NAS backup service boundary live read (2026-12-13 14:22 CST)

经 SSH 只读核验 NAS `syncbackup_serv.service`：`active/running`、`Restart=on-failure`、`UnitFileState=disabled`，unit 位于 `/lib/systemd/system/syncbackup_serv.service` 且 `root:root 0664`；`User=` 与 `Group=` 均未设置，因此 systemd 默认以 root 运行。`dpkg-query -S` 未报告该 unit 的软件包属主。未发现匹配的 systemd timer 或操作员用户 crontab 项；UGOS 原生计划未检查，仍 UNKNOWN。服务实际属主、备份源与消费者合同未知。没有读备份载荷、写目标目录或更改服务/调度。

这使旧 J04 提案目标 `/home/xiamingxing/.local/backups/memory-hub/` 明确不适合批准：目标不存在且 `.local` 上级为 `0777`。USER-ACTIONS 中该提案已改为等待属主、保留期及安全目录合同，不触发数据复制。详见[NAS 备份服务边界现读](../evidence/tracki-j04-j05-nas-backup-service-boundary-live-20261213T1422CST.json)。

## 89. DS-19 / J05 redacted evidence feedback delta (2026-12-13 14:25 CST)

Track-I 部分采用 `acceptance.md` 与 `j05-projection.json` 的限定证据口径，并重申原裁决：它们只支持 2026-12-12 第一代 VM99110 克隆的四项限定应用验证，不证明逐文件完整性、当前应用可用、所有备份可恢复或 PBS 快照处置。新增的运行证据显示，同一源快照 `vm/101/2026-12-11T17:30:05Z` 后续于 15:32:54Z 再次恢复至 VM99110、15:33:45Z 隔离启动、15:34:02Z 关机；这是清理之后的新一代实例，不由前一代应用探针/独立评审覆盖。后一次只证明隔离生命周期，不是应用验收；当前清理授权仍未确认。原流程耗时和本次复核耗时未计时，均 UNKNOWN；本次未重复恢复或实现，历史返工 UNKNOWN。未读备份载荷、未改 VM/备份/看板。证据：[J05 DS-19 反馈补充](../evidence/tracki-j05-ds19-owner-feedback-delta-20261213T1425CST.json)。

## 90. DS-19 / J05 source-snapshot and timezone correction (2026-12-13 14:30 CST)

§89 及同步 mailbox delta 的“同一源快照”表述有误，保留原件并由本节订正：2026-12-12 四项应用验证适用的首代克隆源快照是 `2026-12-08T17:30:02Z`（原始 12-09 restore 回执与 12-12 验证回执相互一致）；清理发生于 `2026-12-12T05:03:04Z`（13:03:04 CST）。后续恢复到复用 VMID 99110 的克隆使用的是不同快照 `2026-12-11T17:30:05Z`，任务时点为 15:32:54Z，随后隔离启动/关机。因此不能把首代应用验证外推到后代。投影中的 04:28:06Z、04:37:52Z 分别对应 12:28:06、12:37:52 CST；这两处是上一补充的时区标签误读。中间是否存在未被所阅任务序列记录的克隆代次为 UNKNOWN。原流程与复核耗时均未记录，本次没有重做恢复；未读备份载荷、未改 VM/备份/看板。详见[J05 源快照和时区订正](../evidence/tracki-j05-ds19-source-and-time-correction-20261213T1430CST.json)。

## 91. J04/J05 NAS system schedule current reread (2026-12-13 14:29 CST)

在 NAS 上再次只读核对 `syncbackup_serv.service`：active/running、MainPID 17025、`ActiveEnterTimestamp=2026-12-02 10:37:34 CST`、Restart=on-failure、UnitFileState=disabled/Preset=enabled，`User=`/`Group=` 未设置；`multi-user.target.wants` 中无该服务项。可见 timer 有系统数据库维护项 `dpkg-db-backup.timer`，未找到可归属 NAS 用户数据的 timer；service 名称筛查还包含 `async.service`、`rsync.service` 等匹配项，但未确认它们是用户备份作业。未发现匹配的 `/etc/cron.*` 文件名。root crontab 与 UGOS 应用计划未检查，仍 UNKNOWN；不能由 daemon 长驻推断周期备份成功或数据已写入。未读取备份载荷、未改服务/计划/目录。详见[NAS 当前服务与系统调度读回](../evidence/tracki-j04-j05-nas-scheduler-live-reread-20261213T1429CST.json)。

## 92. J03 Mac-04 approved internal oMLX target already active (2026-12-13 14:37 CST)

从 MBP 以严格 SSH 只读复核 `unit-mac-04`。受管 LaunchDaemon `system/com.local.work-agent.studio-omlx-headless` 为 running、active count 1，PID 83487 持有 `127.0.0.1:8000`；`/health` 为 HTTP 200/healthy，报告默认模型 `MiniCPM5-1B-MLX`、目录 2 项、已加载 1 项。设置的 `model_dir`/唯一 `model_dirs` 均为内置模型路径，`model_fallback=false`；`default_model` 未持久写入该设置字段。由此，先前批准的恢复内置服务目标当前已满足，无需重复写配置或重启。LaunchDaemon 读数仍记 `runs=2171`、`last exit code=3`；本次无法解释历史退出原因，也不证明长期稳定性或重启恢复。未读凭据、未发推理、未加载/卸载模型、未触碰外置卷及其进程。详见[Mac-04 内置 oMLX 实时复核](../evidence/tracki-j03-mac04-internal-omlx-live-refresh-20261213T1437CST.json)。
## 93. J01 authoritative network health fresh source read (2026-12-13 14:39 CST)

从 MBP 只读读取 `unit-mac-03` Fleet Ops 权威源 `~/.local/state/fleet-ops/service-health/service-health.json`。源观测时间为 14:35:45 CST，读取时年龄 210.3 秒；三个登记 endpoint 均为 PASS。`infra-net-01-ops-https` 的 liveness/readiness 均 PASS。未手动调用 collector，因此这只是当前新鲜源样本，不是自然周期递增证明；亦未验证独立 WAN/故障域、告警通知、切换与恢复或 World Observatory 采纳。没有改配置、服务或告警状态。详见[网络健康权威源现读](../evidence/tracki-j01-authoritative-network-health-fresh-live-20261213T1439CST.json)。
## 94. J05 Mac-04 Time Machine destination still unset (2026-12-13 14:44 CST)

从 MBP 只读复核 `unit-mac-04`：`/Volumes/TimeMachine` 已挂载，APFS UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`，容量约 1 TB；但 `tmutil destinationinfo` 返回 `No destinations configured`，`tmutil status` 为 `Running=0`。因此当前没有配置备份目标，也没有首备/还原点。遵守此前“先只接盘，稍后再设置”的选择，没有新增目标、启动备份、抹盘或读取/复制源数据。该事项在配置目标并完成首备、抽样还原前仍不算备份恢复能力。详见[Mac-04 Time Machine 当前状态](../evidence/tracki-j05-unit-mac04-timemachine-current-20261213T1444CST.json)。
## 95. J01 source timestamp advances in line with cycle schedule (2026-12-13 14:45 CST)

在未手动调用采集器的情况下，再次只读 `unit-mac-03` Fleet Ops 权威健康文件：`observed_at` 从上一读数 `14:35:45.308 CST` 推进到 `14:40:48.923 CST`，相隔 303.6 秒；源文件读取时年龄 254.5 秒，三个登记端点均 PASS，网络中枢 HTTPS liveness/readiness 均 PASS。只读 crontab 元数据确认 `*/5 * * * *` 的 `cycle.sh` 声明。该时间戳进展与五分钟周期相符，但不证明每次调度均成功，也未验证告警投递、真实故障切换/回切、独立物理故障域或观察台采纳。未触发 collector 或更改生产配置。详见[J01 周期对齐源时间推进](../evidence/tracki-j01-cycle-aligned-source-progression-20261213T1445CST.json)。
## 96. J03 Mac-04 listener and helper-launchd attribution (2026-12-13 14:47 CST)

只读运行态复核显示，内部 `com.local.work-agent.studio-omlx-headless` 正在 `127.0.0.1:8000` 监听；外盘 `com.omlx.gateway` 通过 `ssh → sshd-session → /Volumes/Model/omlx/gateway/venv/bin/python` 进程链在 `127.0.0.1:4000` 监听，两者端口不同。同时 `com.omlx.autostart`、`com.omlx.gateway`、`com.omlx.resident` 三个 launchd wrapper 虽为 running，其历史 `last exit code` 分别为 1、255、1。内部服务 stderr 累计有 184 条 `Errno 48 Address already in use`，随后出现 Uvicorn 成功监听 8000/启动完成；这些历史行没有时间戳，无法把冲突归因到某个进程或当前状态。当前冲突根因及 wrapper 的历史退出原因均 UNKNOWN。没有停止进程、重启服务或改 launchd/config；在归因和属主/回退合同明确前不应据此关闭外盘 helper。详见[Mac-04 运行链与监听归属](../evidence/tracki-j03-mac04-runtime-listeners-and-launchd-errors-20261213T1447CST.json)。

## 97. J01 periodic event matches health snapshot (2026-12-13 14:51 CST)

只读轮询发现 `unit-mac-03` 的最新 `service_health` 事件在 `14:50:42 CST` 成功（status `ok`、rc=0），权威健康快照 `observed_at=14:50:41.837828 CST`，两者相差约 0.17 秒；轮询结束时快照年龄约 60 秒。未手动触发 collector。结合前一时段连续 8 轮 `unit_endpoint_health`、`collect`、`service_health` 均成功的 job 事件，可以确认这些观测窗口中的自然周期确实写入该健康源；本次没有复核 14:50 快照的逐 endpoint 明细。此前 14:45 样本三端点均 PASS。仍未验证告警投递、故障恢复、WAN/节点切换、独立物理故障域或 World Observatory 消费验收。没有配置、服务或告警变更。详见[J01 周期事件与健康快照对齐](../evidence/tracki-j01-cycle-event-and-snapshot-match-20261213T1451CST.json)。

## 98. J01 current endpoint detail and alert reconciliation cycle (2026-12-13 14:56 CST)

继续只读复核 `unit-mac-03`：14:55:40.833 CST 权威快照中的三个登记端点及 9 个检查项均为 PASS，`reason/error` 均为空，当前 lifecycle active 集合与三端点一致。自然周期事件依次为 `unit_endpoint_health` 14:55:06.065、`alert_recover` 14:55:06.477、`service_health` 14:55:41.032，均 status `ok`、rc=0；快照与最后事件相差约 0.199 秒。`alert_recover` 成功只说明 reconciliation 作业完成，未证明外发通知实际送达或收件人收到。本轮未手动采集、注入故障、切换网络或改服务。告警投递、恢复语义、独立故障域及观察台消费者验收仍未证实。详见[J01 当前端点细节与告警协调周期](../evidence/tracki-j01-current-endpoints-and-alert-reconcile-live-20261213T1456CST.json)。

## 99. J01 separate listener-registration incidents remain open (2026-12-13 15:02 CST)

15:00:55.634 CST 当前健康快照仍显示三项网络服务 PASS；但独立的 listener-registration feed 状态仍有两条 `LISTENER_REVIEW` firing：`infra-ops-01` 的源事件 seq 235 与 `infra-net-01` 的 seq 308，当前源 feed high_seq=310，后续均无 RESOLVE。消费 checkpoint 已到 310 且 pending=null，15:00:55.004 的 `service_incidents` 周期作业 rc=0，因此不是因 feed 未消费。两条条件必须由源端 listener 登记观察者经实际校验后产生 RESOLVE；当前没有依据手动清除。Fleet Ops `notify.py` 对服务事件限定本地 `log`/`swiftbar` 通道，alert 状态中的 `delivered` 仅代表这些本地通道记账，本轮没有查看 SwiftBar 实际呈现或创作者收件凭据。下一步交由服务属主核对预期 listener registry 与当前 Tailscale Serve/监听事实，修复源端或确认保留原因；不将健康端点 PASS 折成 listener PASS。详见[J01 listener-registration 未结告警](../evidence/tracki-j01-listener-registration-alerts-unresolved-20261213T1502CST.json)。

## 100. J01 SwiftBar consumer readback (2026-12-13 15:08 CST)

MBP 本地 SwiftBar 进程在运行；三个本地插件中，唯一匹配 `unit-mac-03` 的 `cluster.10s.py` 消费的是 `compute-cluster-vitals.json`，显示该节点的算力/SSH/Ollama 状态。未找到读取 Fleet Ops 服务事件 feed 或 `alerts.json` 的插件，因此 Hub 上记录的 `swiftbar` 通道尚未证明可见于 MBP 菜单栏；也未证明其他设备不存在通知消费者。无插件、调度或告警状态变更，未发送通知。B01/B03 属主核查请求已写入现有协作邮箱，尚未观察到对应 ACK/回复；这只证明已形成请求文件，不证明对方已读。证据：[MBP SwiftBar consumer 只读核验](../evidence/tracki-j01-swiftbar-consumer-readonly-20261213T1508CST.json)。

## 101. J01 source listener and registry readback (2026-12-13 15:16 CST)

经严格 SSH 只读读取两台 235H：`infra-net-01` 当前 Tailscale Serve 有 `svc:alerts` TCP 80；Hub 同时在线的 Fleet Ops 配置登记该服务为 host `infra-net-01`、local_port 9210、`expose=serve`，但没有结构化 `vip` 字段，仅 note 提到 `svc:alerts`。Hub `fleet-ops` HEAD 为 `8b54b20`，该配置文件在工作树已有修改；当前只有 `svc:hawkui-fleet`、`svc:world-observatory`、`svc:ops-console` 三个结构化 VIP 登记。此差异是 seq 308 `LISTENER_REVIEW` 的合理候选原因，尚无源检查器证据证明因果。`infra-ops-01` 当前 Serve 为空；其网络观察 timer 15:13:02 执行成功，但该结果未证明 listener 检查或 seq 235 已恢复。两事件仍未有 RESOLVE，保留活动状态。已向原属主请求追加精准核实；未改 registry、运行自愈守护、改 Serve、重启服务或清告警。证据：[J01 source Serve/registry 只读对账](../evidence/tracki-j01-listener-serve-registry-current-readonly-20261213T1516CST.json)。

## 102. J03/J05 Mac-04 live refresh (2026-12-13 15:20 CST)

MBP 经既有严格 SSH 对 128GB Studio 只读刷新。Model 外置 APFS 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载、SMART Verified。受管 `system/com.local.work-agent.studio-omlx-headless` 当前 running，oMLX `/health` 为 healthy，报告默认 `MiniCPM5-1B-MLX`；LaunchDaemon 保留的 last exit code=3 是历史字段，本轮没有把它解释为当前服务失败。health 端点不提供 loaded/model count，故不能证明当前加载数、外盘模型发现或推理。TimeMachine 卷 `123E6409-F3CC-4154-B5C3-94952AF1DCDF`（EZEX-60WN4A2，USB APFS 1TB）已挂载、SMART Verified；`tmutil destinationinfo` 无目标，未运行备份，`latestbackup` 返回 mount destination error 17。因此 J05 未有备份或恢复证据。此前创造者已选择“暂时只接盘，稍后再设置”，本轮保持此边界，没有配置/启动 Time Machine 或加载外置模型。详见[Mac-04 J03/J05 只读复核](../evidence/tracki-j03-j05-unit-mac04-readonly-refresh-20261213T1520CST.json)。

## 103. J05 PVE staging 与 MBP 镜像新鲜度及覆盖读数 (2026-12-13 15:29 CST)

通过现有 `pve_backup_integrity_audit.py --sample-size 0 --json` 做只读清单与时间检查，另按 `kind/vmid` 对源端和本地文件名分组。MBP 镜像有 40 个归档，最新本地 mtime 年龄 0.68 天；PVE `/mnt/pve/backup-staging/dump` 有 22 个归档。两端共享 22 个，无 remote-only；本地多出的 18 个对应旧保留集。LXC 110 两端各 16 份；VM 101 和 102 两端各自最新归档均为 2026-12-12，PVE 各保留 3 份，MBP 镜像各保留 12 份。`sample_size=0` 明确未读取或哈希任何归档载荷，因此审计 verdict 是 `unjudgeable`：本次仅证明文件名覆盖与本地 mtime 新鲜度，未证明内容一致、PBS datastore 状态、应用一致性或恢复能力。证据：[PVE staging 与 MBP 镜像只读现读](../evidence/tracki-j05-pve-mbp-mirror-current-20261213T1529CST.json)。

## 104. J05 两份最新归档的跨端哈希抽样匹配 (2026-12-13 15:32 CST)

继§103后，使用本仓只读审计器以独立读法比较 MBP 本地 `hashlib` 与 PVE staging 端 `sha256sum`。抽样文件 `vzdump-lxc-110-2026_12_12-23_15_01.tar.zst`（203,356,003 bytes）和 `vzdump-qemu-101-2026_12_12-21_00_07.vma.zst`（1,003,897,815 bytes）两端 SHA-256 均一致。该结果把 J05 从“仅清单/新鲜度”推进到“两份所选归档字节匹配”；仍不是 22 份全量哈希、PBS datastore 审计、Guest 启动或应用级恢复证明。发现 VM 101/102 的 PVE staging 各保留 3 份而 MBP 镜像各保留 12 份，保留策略是否有意及属主待 B03 核实；未剪枝、删除或更改任何备份。证据：[J05 两份跨端样本哈希匹配](../evidence/tracki-j05-pve-mbp-mirror-sampled-hashes-20261213T1532CST.json)。

## 105. J05 当前 PVE staging 归档全量镜像哈希 (2026-12-13 15:36 CST)

运行现有只读 `pve_backup_integrity_audit.py --sample-size 22 --json`。本次列到 PVE staging 22 个归档，MBP 本地 40 个；22/22 staging 文件均在本地有对应文件，22/22 两端 SHA-256 一致，0 mismatch、0 unjudgeable；另有 18 个 local-only 历史归档。故该时点 PVE staging 当前文件集与 MBP 镜像在字节层一致，且最新本地 mtime 年龄为 0.68 天。它不覆盖 local-only 的 18 份，也不读取 PBS datastore。尝试通过既有 SSH 管理路由读取 PVE 正在运行任务的只读查询返回 rc 255，运行任务状态保持 UNJUDGEABLE；没有尝试其他凭据或管理入口。镜像保留策略属主仍待 B03 回复；没有修改、删除、恢复任何归档。详见[当前 staging 22/22 全量哈希回执](../evidence/tracki-j05-pve-mbp-mirror-full-hash-20261213T1536CST.json)。

## 106. J01 Tailscale Serve 实时状态补读 (2026-12-13 16:00 CST)

通过已登记 Tailnet IP 和严格 SSH 主机密钥校验只读读取：`infra-net-01` 仍发布 tailnet-only `svc:alerts` 并代理至 `127.0.0.1:9210`；`infra-ops-01` 当前没有 Serve 配置。该读数与 15:16 的 Serve 样本相符，但当前事件 feed 仍不可从此运行环境读取，seq 235/308 的 resolution 继续为 UNKNOWN；不得将服务存在或健康误作事件 RESOLVE。没有改 Serve、Fleet Ops registry、VIP、ACL、事件 feed 或服务。已向 B01/B03 发出补充属主核对消息，等待其实际 ACK。证据：[J01 Serve 实时刷新](../evidence/tracki-j01-serve-live-refresh-20261213T1600CST.json)。

## 107. J05 VM99110 后代的授权与现场重新对账 (2026-12-13 16:05 CST)

逐项核对 `DEC-20261209-09`、`DEC-20261212-06`、decisions/045 及当前线程批准：存在对一次恢复至 VMID 99110（拆网卡、保持关机、不改源备份）和一次隔离启动/随后关机的明确批准；后一次审批题未指定快照，PVE 任务仅记录 `root@pam`，故任务执行者/审批引用无法由 PVE 日志独立绑定。四项应用级验证和 Track-I 清理授权已对首代 `2026-12-08T17:30:02Z` 完成并结单；后代 `2026-12-11T17:30:05Z` 只有 restore/start/shutdown 生命周期证据，不得复用首代四证。16:05 现场复核仍见 VM stopped、onboot=0、无网卡、两卷及 firewall 文件在位，Cloud-init IP 配置残留；PBS 源快照仍列出，但未验证载荷。隔离启动批准本身不覆盖应用探针或删除。当前不清理，等 B01 对后代四项验证的具体裁决，并请 B03 确认若获准则延期清理窗口。证据：[J05 授权与现场对账](../evidence/tracki-j05-vm99110-authorization-reconciliation-live-20261213T1605CST.json)。

## 108. J01 受限只读 feed 命令拒绝本机身份 (2026-12-13 16:11 CST)

为避免触发本地 `service_alert_feed.py` 的 checkpoint 写入和事件应用，直接用严格主机密钥策略调用 infra-ops-01 的 `fleet-service-incidents-feed` 只读入口。远端响应 `Only the service incident feed command is allowed.`，未返回 feed JSON。当前 MBP 缺少专用 reader 配置；没有尝试其他密钥或命令。seq 235/308 的 resolution 仍为 UNKNOWN；不改 registry、告警、Serve、ACL 或服务。详见[J01 只读 feed 入口拒绝](../evidence/tracki-j01-feed-readonly-command-denied-20261213T1611CST.json)。

## 109. J03 Mac-04 内置 oMLX 受管服务当前读回 (2026-12-13 16:11 CST)

经严格 SSH 只读刷新，已批准的内置模型服务恢复目标已满足：`system/com.local.work-agent.studio-omlx-headless` running、active count 1；`127.0.0.1:8000/health` 返回 HTTP 200/healthy，默认模型仍为 `MiniCPM5-1B-MLX`。当前健康响应没有提供 `model_count` 或 `loaded_count`，故不能由此推断加载数量、推理质量、冷启动或重启恢复。LaunchDaemon `runs=2171`、历史 `last exit code=3` 仍在；本次没有解释历史退出原因。未写配置、重启服务、发推理请求或触碰外置模型。详见[Mac-04 内置 oMLX 当前读回](../evidence/tracki-j03-mac04-approved-internal-service-live-refresh-20261213T1611CST.json)。

## 110. J05 Mac-04 Time Machine 目标只读刷新 (2026-12-13 16:15 CST)

经严格 SSH 只读查询 `tmutil`：无已配置目标、当前未运行备份，`latestbackup` 返回无法挂载目标错误 17。没有读取备份内容，也没有配置/启动备份或抹盘。此前创造者选择“暂时只接盘，稍后设置”，本轮保持此决定；当前不能声称该 1TB 盘已有 Time Machine 备份或恢复点。详见[Mac-04 Time Machine 只读刷新](../evidence/tracki-j05-mac04-timemachine-live-refresh-20261213T1615CST.json)。

## 111. i9 Tailnet、同网段 LAN 与一次 WOL 复查 (2026-12-13 16:24 CST)

Fleet Ops 16:15 轮次将 `compute-i9-01` 记为 SSH timeout；Tailnet peer `unit-node-04` 为 offline，last seen 为 12-12 13:01 CST。为区别 Tailnet 与主机状态，经在线 `unit-mac-03`（192.168.77.203）从单位 LAN 直读 `192.168.77.215`：ARP incomplete、ping 1/1 丢失、TCP 22/8000 不可达。库存 WOL MAC 与 12-04 实测现场 MAC 一致；经 `unit-mac-03` 广播 3 个 magic packet 并等 30 秒后，ARP 与 SSH 仍不可达、Tailnet 仍 offline。故目前确定是 Tailnet 与单位 LAN 均不可达；断电、线缆/交换机、NIC/BIOS WOL 或主机启动故障之间无法区分。未重复发送 WOL、改配置或作破坏性操作。需要现场查看 i9 电源、网线/交换机链路和屏幕启动状态。详见[i9 双路径与 WOL 复查](../evidence/tracki-i9-tailnet-lan-wol-recheck-20261213T1624CST.json)。

## 2026-12-13 15:43 CST · J01 listener feed 刷新不可判

- 尝试只读刷新 15:02 CST 样本中两条 `LISTENER_REVIEW` 告警的源端恢复状态。当前执行环境缺少 Fleet Ops 受限 reader 配置，现有 `mbp` SSH 别名也不可解析，因此本轮未取得 feed；不推断告警仍打开或已恢复。
- 未读取替代凭据/路由，未消费或清除告警，也未写 checkpoint。当前 resolution state 保持 `UNKNOWN`。
- 证据：[J01 listener feed 刷新不可用](../evidence/tracki-j01-listener-feed-refresh-unavailable-20261213T1543CST.json)。

## 2026-12-13 15:48 CST · J05 VM99110 清理后再次出现

- 经登记的 PVE Tailnet 端点及固定主机密钥只读复核：VMID 99110 当前 stopped、onboot=0、无网卡，但 Cloud-init IP 配置仍在；两块克隆卷及 `/etc/pve/firewall/99110.fw` 仍存在。
- PVE 任务序列显示此前清理后又于 2026-12-12 23:32:54 CST 从 `vm/101/2026-12-11T17:30:05Z` 执行 `qmrestore`，随后启动并关机。任务账户为 `root@pam`，不标识实际发起人。此代与已完成应用级验证并清理的 `2026-12-08T17:30:02Z` 源快照代不同，原验证不能外推。
- 现有 cleanup 授权只绑定此前代次；没有证据表明它覆盖后续恢复。本轮不删除 VM、卷或防火墙文件，保持隔离并待核后续恢复授权及清理责任。
- 证据：[VM99110 清理后复现只读回执](../evidence/tracki-j05-vm99110-reappeared-live-20261213T1548CST.json)。已向 B01/B03 现有协作邮箱请求归属核实；邮件文件不代表对方已读或 ACK。
- 15:49 CST 再次经同一固定 SSH 路径复核：仍为 stopped、onboot=0、无网卡；两块卷及 firewall 文件仍在。更新点时复核时间记于同一回执；无任何写操作。
- 15:50 CST 只读检查 `pvesm list bot-05-pbs --vmid 101`：后代克隆所用 `vm/101/2026-12-11T17:30:05Z` 快照仍在 PBS 列表，报告大小 68,719,477,975 bytes。此项只证明元数据列出，不等于 payload 校验或恢复能力验收；详见同一回执补充读数。

## 2026-12-13 15:55 CST · J03 Mac-04 模型目录授权上下文

- 只读刷新：Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍已挂载；受管 `system/com.local.work-agent.studio-omlx-headless` running，内部 oMLX `/health` healthy。
- 当前 SSH 身份 `xiamingxing` 的 `~/.omlx/admin_api_key` 不存在，因此本轮没有查询认证模型目录；未搜索其他账户或凭据存储。模型发现、已加载模型、推理资格及冷启动仍 UNKNOWN。
- 外盘模型导入保持暂停，MiniCPM5 默认值未变；没有改设置、重载或重启服务。详见[J03 Mac-04 模型目录授权上下文](../evidence/tracki-j03-unit-mac04-model-catalog-auth-context-20261213T1555CST.json)。

## 2026-12-13 16:30 CST · bwg2 预期离线复核

- MBP 直连公网 IPv6 TCP/22 失败；经现有 SSH alias `mini` 确认跳板在线且 Tailscale backend 为 Running，但 mini 上对 bwg2 的 5 秒 TCP/22 探测超时。
- Fleet Ops 库存已将 bwg2 标记 `optional`、`expected_offline=true`，并记录用户曾确认疑似欠费到期、暂不续费；本次读数与既定预期离线状态一致，不能据此断言主机断电或确认账单状态。未重试 SSH、读取凭据或改配置。
- 证据：[bwg2 预期离线复核](../evidence/tracki-bwg2-expected-offline-recheck-20261213T1630CST.json)。

## 2026-12-13 16:40 CST · J01 源事件 feed 与 Hub 登记副本对账

- 经 unit-mac-03 已登记 reader 配置和 SHA-256 校验后的官方 feed 读取路径，只在内存解析，未运行 checkpoint/告警消费者。最新 feed `high_seq=310`，更新于 16:34:09 CST；seq 235（infra-ops-01，12-04 11:04:02 CST）和 seq 308（infra-net-01，12-11 14:34:01 CST）仍为 `OPEN / LISTENER_REVIEW`，此后没有 listener 事件。
- 当前本地 Fleet Ops 登记 commit `e3e9021` 已有 `alerts.vip=svc:alerts`；unit-mac-03 的 Fleet Ops checkout 是 `8b54b20` 且该 registry 有既存脏修改，live `alerts` 条目仍无 `vip`，其脏 diff 正在给其他服务增加 vip。这个具体源/Hub 工作树差异值得属主核对，但尚未证明它就是 seq 308 的原因；也不能解释 seq 235。没有覆盖或改动该脏工作树、登记、Serve 或告警。
- 已通过现有 genesis-collaboration 邮箱向 B01/B03 发出基于新读数的增量核对请求；需由实际属主处理 dirty Hub checkout 与当前 canonical 的对账，并在源观察通过后自然产生 RESOLVE。详见[J01 当前 feed 与登记副本对账](../evidence/tracki-j01-feed-and-hub-registry-drift-20261213T1640CST.json)。

## 2026-12-13 16:42 CST · i9 单次 WOL 后延迟恢复复查

- 经 unit-mac-03 同网段复查：192.168.77.215 的 ping、TCP/22、TCP/8000 均不可达；ARP 工具本次未能提供可用读数。unit-mac-03 的 Tailscale backend 为 Running，但 `unit-node-04` peer 仍 offline，last seen 仍是 12-12 13:01 CST。
- 这是此前单次 WOL 后的只读复查；没有再发 WOL、改网络或触发重启。现场检查仍是区分断电、网线/交换机、NIC/WOL 和启动问题的必要步骤。详见[i9 WOL 后复查](../evidence/tracki-i9-post-wol-live-recheck-20261213T1642CST.json)。


## 2026-12-13 16:45 CST · Mac-04 swap 临界读数

- Fleet Ops `unit-mac-03` 快照（采样于 2026-12-13T16:45:25.650031+08:00）记录 `unit-mac-04` online，内存占用 36%，swap 总量 6144 MB、剩余 533 MB、已用 91.3%，`breaches.swap=crit`。
- 对照 Fleet Ops `config/thresholds.toml`：临界线为 90%；历史换出残留降级还要求 swap 余量至少 1024 MB。本次只有 533 MB，故不能降为 info；低 RAM 占用本身不足以证明安全残留。
- 此为周期快照读数，未直接 SSH 复核主机；没有停止推理、清理 swap、重启或更改阈值。若后续连续周期仍临界，需属主安排只读主机核验，再评估内存/模型负载。
- 证据：[Mac-04 swap 临界快照与阈值对照](../evidence/tracki-unit-mac04-swap-critical-live-20261213T1645CST.json)。


## 2026-12-13 16:49 CST · Mac-04 主机 swap 只读确认

- 经现有 `unit-mac-04` SSH 别名只读执行 `sysctl -n vm.swapusage`、`memory_pressure -Q`、`vm_stat`。主机报告 6144 MB swap 总量、5610.94 MB 已用、533.06 MB 剩余；系统级 memory free 为 64%。这确认周期快照数值，并表明当前读数未显示 RAM 即时耗尽。
- 533 MB 仍低于 `[swap_residue].min_headroom_mb=1024`，91.3% 仍越过 `crit=90`；按现行规则不能降级为历史残留。`vm_stat` 的 pageouts/swapouts 为累计计数，本次未据此推导速率或根因。
- 未查看进程列表或命令行，未停止模型进程、清理 swap、重启或改阈值。下一步若该信号持续，应先取得连续周期趋势及服务属主判断，再评估模型/内存工作负载；当前保持受管服务运行。
- 证据：[Mac-04 主机 swap 只读确认](../evidence/{p.name})。


## 2026-12-13 16:51 CST · J02 bot-02/03 隔离字段直读不可用

- 对 `unit-bot-02` 与 `unit-bot-03` 使用已有 SSH 别名，仅查询 `worker.service` systemd sandbox 与资源字段。两台均在远端命令执行前返回 `Permission denied (publickey)`；本轮没有成功读取当前字段。
- 未尝试其他密钥、口令、Agent 转发或凭据位置，也未更改节点。Fleet Ops 周期快照仍报两节点 up，但这不能证明运行时隔离或资源上限。
- J02 需要通过已批准的管理入口重新核验，或由节点授权属主运行只读字段采集。详见[bot-02/03 隔离读回入口结果](../evidence/tracki-bot02-03-isolation-live-read-denied-20261213T1651CST.json)。


## 2026-12-13 16:50–16:52 CST · Mac-04 swap 短间隔趋势

- 16:50:25 Fleet Ops 新周期仍报告 Mac-04 up、swap 91.3% / 533 MB free、`swap=crit`；i9 仍 timeout。
- 主机只读样本 16:49:12 与 16:52:44 对比：swap used/free、系统级 memory free 64%、Pageouts 1954、Swapins 3986、Swapouts 362684 均未变化；压缩器存储页计数下降 9。3 分 32 秒内未观察到新的 pageout/swapout 增长。
- 这不解除现有 crit：533 MB 仍低于 1 GB 残留降级门槛。证据支持“当前短窗口无增长”，不证明全天稳定，也不识别高 swap 的历史来源。没有停止服务或改阈值。详见[Mac-04 swap 短间隔读数](../evidence/tracki-unit-mac04-swap-stable-short-interval-20261213T1652CST.json)。


## 2026-12-13 16:59 CST · B07 Gateway / Tailscale Serve 只读复核

- 经 `ops@unit-net-01` 只读复核：nginx 与 `fleet-gateway-reload.timer` 均 active；staged、installed、applied、last-good 摘要均为 `e3721020…`，与 Fleet Ops `config/fleet-gateway.conf` 当前源文件 SHA-256 完全一致。
- readiness 于 16:59 CST 新鲜生成，5/5 后端返回 200（HawkUI、World Observatory、Ops Console、Services API、Fleet Hub）。
- 无凭据访问业务路由均返回 401（含未知路径），因此不能从本轮证明历史 504 已完全消失或未知路径最终为 404；没有读取或使用 Basic Auth 凭据。
- `tailscale serve status --json` 现在包含 `Services`，但只列出 `svc:alerts`；不能据此认定 VIP/Services 配置完整。
- 本轮无生产变更、无测试。逐路由状态与边界见[只读证据](../evidence/tracki-b07-gateway-and-serve-readonly-recheck-20261213T1659CST.json)。


## 2026-12-13 17:07 CST · B07 三 VIP 主机归属更正

- 更正 16:59 读数的适用范围：当时查询的是 `unit-net-01`，它的 `svc:alerts` 与自身登记一致；该读数不能回答 B07 Item 2 指定的 `unit-mac-03` 三 VIP 状态。原证据保留不改。
- 现场只读复核 `unit-mac-03`：09:05:25Z 的 `tailscale serve status --json` 显示 `svc:hawkui-fleet`、`svc:ops-console`、`svc:world-observatory` 均在 TCP/80；对应 loopback 后端 3000、18634、18633 均返回 200。MBP 系统解析器将三个服务名解析为 Tailscale VIP；09:07:43Z 从 MBP 直连 `http://<service>.starling-lungfish.ts.net/` 三个 GET 均为 200，未保留响应正文。
- `vip-guard.log` 最近 252 行反复记录三 VIP 完整，文件 mtime 为 17:05:02 CST；日志没有逐行时间戳，故最初恢复时刻仍 UNKNOWN。历史移除的具体命令/操作者也未查明。HTTPS/443 超时是探测了不同协议/端口；登记配置实际为 HTTP/80，不据此判 VIP 不可用。
- 证据：[B07 unit-mac-03 VIP 更正与当前只读复验](../evidence/tracki-b07-unit-mac03-vip-correction-20261213T1706CST.json)。无配置变更、无测试。


## 2026-12-13 17:14 CST · B07 Gateway 504 上游连接阶段证据

- 只读查阅 `unit-net-01` 的 Nginx 日志：12 月 12 日 19:05–19:07（对应 11:05–11:07Z）记录 `/`、`/v1/services`、`/gaps`、`/tasks`、`/v1/alerts` 及未知路径的 504；错误均为 `upstream timed out (110: Connection timed out) while connecting to upstream`。日志给出目标分别为 `unit-mac-03` 的 18636/18637，说明请求在 TCP 连接阶段失败，未到应用 HTTP 处理阶段。
- 12 月 13 日 08:30 CST 又记录一次 `/services` → `100.93.88.38:18636/v1/services` 连接超时。09:12Z 新鲜 readiness 为 5/5，09:14Z 从网关主机直连：Fleet Hub `18637` 的 `/` 和 `/v1/services` 返回 200、未知路径返回 404；Services API `18636/v1/services` 返回 200。故当前读数显示恢复，但仍有一次间歇性复发。
- 已确认直接根因是 Nginx 连接上游超时；造成上游在这些时点不可达的更深层原因仍 UNKNOWN，现有日志不足以归因到主机、进程、路由或 Tailscale peer。未知路径当时没有到达 Fleet Hub 的 404 处理器；当前从网关主机直连 Fleet Hub 验证为 404。经网关的端到端路径仍因 Basic Auth 返回 401 而未验收，未使用凭据。
- 未改配置/服务、未运行测试。详见[Gateway 504 只读诊断证据](../evidence/tracki-b07-gateway-504-cause-20261213T1714CST.json)。


## 2026-12-13 17:18 CST · Gateway 504 与 Tailscale peer 超时同刻关联

- 进一步只读查 `unit-net-01` tailscaled journal：Gateway `/services` 504 的 08:30:01 CST 后两秒，同机记录 `open-conn-track timeout`，方向 `100.127.82.84 → 100.93.88.38:18636`；peer 当时标记 online，但 `lastRecv=1m54s`。该记录与 Nginx 连接同一个 peer/端口的超时相互印证，说明直接失效点位于 Tailscale peer transport/open-connection 路径。
- 同一窗口前后有 home DERP 从上海切至北京、peer DERP 通道开闭及 endpoint refresh。时间相关不证明 DERP 切换是根因；unit-mac-03 侧对应 unified-log 未返回可用事件，故 peer 为什么近两分钟没有收到数据仍未知。
- 当前 17:12 CST 从网关 ping unit-mac-03 通过 `192.168.77.203:41642` 用时 1ms，`18636/v1/services`、`18637/` 和 `18637/no-such-path-xyz` 依次为 200、200、404。没有改 Tailscale 或服务配置。详见[Tailscale peer 超时关联证据](../evidence/tracki-b07-tailscale-peer-timeout-correlation-20261213T1718CST.json)。

## 2026-12-13 17:22 CST · Mac-04 oMLX 深浅健康读数并列

- 经现有 SSH 别名直连 unit-mac-04：受管 `system/com.local.work-agent.studio-omlx-headless` LaunchDaemon 为 running；loopback `:8000/health` 返回 HTTP 200。Fleet Ops 快照于 17:20:27 CST 报 Model 卷 mounted、2 个模型 / 32 GB loaded；同一结构化观测 `status=success` 表示采集成功，而 `readiness=unavailable` 是服务就绪判定。浅层 `/health` 200 不等于深层 readiness 合同，不能据此称两项读数矛盾。该 unavailable 仍待通过合法的 probe 详情核因。
- 主机 swap 仍为 6144 MB 总量、5610.94 MB 已用、533.06 MB 可用，memory pressure free 64%；仍低于 1 GB 残留降级余量，不调整告警等级。没有查看模型目录或凭据。
- 进程、健康端点及快照均不足以证明模型身份、权重来自 Model 卷或原生推理资格；J03 冷启动与模型目录核验仍未完成。没有加载/卸载模型、重启服务、改设置或改阈值，也未运行测试。
- Fleet Ops 源码 `tools/collect.py` 也区分采集状态 `status` 与服务字段 `readiness`，允许 `ready/unready/unavailable/invalid` 四值；本轮只读源码确认语义，未运行源码探针或测试。进程、浅层健康端点及快照均不足以证明模型身份、权重来自 Model 卷或原生推理资格。
- 证据：[Mac-04 oMLX 深浅健康只读刷新](../evidence/tracki-j03-mac04-runtime-health-refresh-20261213T1722CST.json)。

## 2026-12-13 17:33 CST · J03 Fleet readiness 探针合同根因

- 经 unit-mac-03 当前 Fleet Ops checkout 的只读服务探针读到 `status=success`、`readiness=unavailable`、`model_volume=mounted`。该 checkout 当前为 dirty HEAD `8b54b20dbecd59435d05286286d9509aadc0a843`，本次没有改写或清理其工作区。
- Mac-04 专用只读 forced-command 脚本 SHA-256 为 `fa461647acba349f0103b5db34e76eb9de0c10803faa7cb3e26ac52eeba19cf8`。它要求 GUI job `gui/501/com.local.work-agent.studio-omlx` 与 GUI plist；该 job 当前不存在，因此 `listener_pid` 在进行 HTTP 检查前抛出 unavailable。
- 同一时点实际 system LaunchDaemon `system/com.local.work-agent.studio-omlx-headless` 为 running，PID 83487 与 loopback `:8000` listener PID 相同；`/health` HTTP 200、匿名 `/v1/models` HTTP 401，Model 卷 UUID 为 `74AFF121-F175-4001-BC1B-41108B19DB9B`。这解释探针分类，不证明模型目录/权重来源、catalog 身份、推理、冷启动或缺盘恢复。
- 根因是只读 readiness observer 的服务身份合同滞后于当前 headless 部署；不是已证明的 oMLX 故障。未使用 catalog 凭据，未加载模型、推理、编辑配置、重启服务、改权限或运行测试。
- 已按现有协作协议向 B01 发送状态及探针代码属主/候选修复路径确认请求，并抄送 B03、Track-A、AGY；发送不等于收到 ACK。后续由实际代码属主在隔离候选中修复 observer 合同并独立复核，再评估是否可进行模型资格验收。
- 证据：[J03 readiness 探针合同根因](../evidence/tracki-j03-mac04-readiness-probe-contract-root-cause-20261213T1733CST.json)。

## 2026-12-13 17:40 CST · J03 readiness 脚本来源差异确认

- 经现有 strict SSH alias 再读 Mac-04 现役脚本：仍要求 `gui/501/com.local.work-agent.studio-omlx`；SHA-256 `fa461647acba349f0103b5db34e76eb9de0c10803faa7cb3e26ac52eeba19cf8`，mtime `2026-12-04T10:11:06+08:00`，mode 0600，owner `xiamingxing:staff`。
- 对本机 closeout 中所有同名 `studio-readiness.py` 求摘要，唯一归档副本为 12-03 的 `cc33888c941b0ceb84e3f23d1b5c1f72f54089c07052ac77a257098665b81f7d`，与现役脚本不同；当前未找到匹配现役摘要的源码副本。旧归档不得作为现役脚本的直接覆盖源，现役脚本的规范源码归属仍 UNKNOWN。
- 未改目标文件、服务、权限或网络，未使用凭据，未运行测试。B01 属主确认请求仍待 ACK。
- 证据：[J03 readiness 脚本来源差异](../evidence/tracki-j03-mac04-readiness-script-source-provenance-20261213T1740CST.json)。

## 2026-12-13 17:42 CST · J03 无提权探针修复可行性

- 从 Mac-04 普通 SSH 用户（无 sudo）读取 `launchctl print system/com.local.work-agent.studio-omlx-headless` 成功：状态 running、PID 83487。`lsof` 将同一 PID 与 `127.0.0.1:8000` listener 对上，loopback `/health` 返回 200。
- 这证明修正 readiness observer 的 launchd 查询目标不需要提权或扩大访问；仍须先定位现役脚本的规范源码属主。未改脚本、服务、权限、网络或模型，未运行测试。
- 证据：[J03 无提权 probe preflight](../evidence/tracki-j03-mac04-unprivileged-headless-readiness-preflight-20261213T1742CST.json)。

## 2026-12-13 17:44 CST · J03 已部署 probe 精确来源找到

- 修正 17:40 结论的搜索范围：虽然没有同名 `studio-readiness.py` 副本摘要匹配现役文件，但在 12-04 发布包中，`studio.py` 的 SHA-256 与 Mac-04 现役脚本完全相同（`fa461647…`）；`publish.py` 目标即现役路径。`studio.before.py` 是部署前摘要 `cc33888…`。
- 差异显示该次发布增加了 Model 卷挂载/UUID 状态字段，但没有改 `JOB` / `PLIST` 的 GUI LaunchAgent 绑定。因此精确部署来源和当前误报成因已连上。仍未确认这份 closeout 之外是否存在长期规范源码仓；没有擅自把 closeout 当作权威仓或修改历史材料。
- 未编候选、未发布、未改目标、未重启、未跑测试。B01/B03 请求仍无新 ACK。
- 证据：[J03 已部署 probe 来源匹配](../evidence/tracki-j03-mac04-readiness-deployed-source-match-20261213T1744CST.json)。

## 2026-12-13 17:51 CST · J03 headless readiness probe 隔离候选

- 在 detached worktree `/private/tmp/work-agent-j03-readiness-contract-20261213` 建立本地可维护探针源码与合同测试：`ops/studio/studio_readiness.py`、`tests/test_studio_readiness_contract.py`。修复仅将 launchd job/plist 从已退役 GUI 标识切换为已实测的 system LaunchDaemon；保留 Model UUID、launchd 程序与参数核对、PID 与 127.0.0.1:8000 listener 绑定、`/health`、匿名 catalog 401 门槛、超时与 `ready/unready/unavailable/invalid` 分类。
- 隔离定向测试 `python3 -B -m unittest tests.test_studio_readiness_contract` 为 9/9；`py_compile` exit 0。候选证据：[J03 headless readiness 候选](../evidence/j03-headless-readiness-contract-candidate-20261213.json)。
- 独立只读代码复核正在进行。候选未连接到 release manifest/publisher，未提交、未部署；Mac-04 当前 receiver 与服务均未改变。正式安装仍需实际属主裁决、受控更新/回退材料及运行验收。


## 2026-12-13 18:07 CST · J03 headless readiness 候选复审收敛

- 将上一轮指出的两项 MEDIUM 补齐：独立字面值固定服务身份；恢复错误响应 framing/size/HTTP、transport、SSH authority、子进程超时回收及 watchdog 单行 JSON 覆盖。
- 当前隔离候选定向验证 14/14 通过，`py_compile` exit 0；独立复审 `CLEAR / APPROVE`，无剩余 HIGH/MEDIUM。复审者未重跑测试；本协调者已重跑并确认通过。源码相对已部署副本仅 `JOB`、`PLIST` 两项功能差异，另有 docstring 文案变化。
- 证据：[候选复审对账](../evidence/tracki-j03-readiness-candidate-rereview-20261213T1807CST.json)；独立复审报告位于候选 worktree `/private/tmp/work-agent-j03-readiness-contract-20261213/.omo/evidence/j03-readiness-contract-fix-rereview.md`。
- 边界：仅隔离候选代码质量批准；未提交、未接入发布器、未安装/重载服务或触碰 Mac-04。正式变更仍需服务属主、回退材料及现场强制命令验收。

## 2026-12-13 18:15 CST · J01 周期新鲜度与 i9 可达性增量

- 经 MBP → unit-mac-03 只读复核，Fleet Ops 周期实际由 Mac-03 用户 crontab 每 5 分钟调用 `tools/cycle.sh`；18:15:26 CST 状态快照新鲜（`maintenance_check`: `PASS=0 PENDING=24 BLOCKED=14 INVALID=0`, snapshot `FRESH`, age 69.1s）。最新快照中 compute-i9-01 为 `down / timeout`，原因字段为固定 SSH 连接超时；该周期记录网络采样 `SAMPLED`，快照写入与 published 摘要一致。
- 同时从 Mac-03 对 i9 登记 LAN `192.168.77.215` 做只读探测：TCP 22 `No route to host`，单包 ping 100% loss。MBP Tailnet SSH 仍超时；未发送新 WOL。当前仍无法区分供电、交换链路、NIC/WOL 或启动故障，需现场查看电源/链路灯和屏幕状态。
- 本轮没有改服务、网络、权限、资产登记或电源。J01 实际周期运行已确认，但不代表物理 WAN 故障切换或外部通知已验收。证据：[J01/i9 18:15 现场增量](../evidence/tracki-j01-cycle-and-i9-live-delta-20261213T1815CST.json)。
- J03 headless readiness 隔离候选的 14/14 定向验证及独立 CLEAR/APPROVE 仍只代表候选代码质量；未接入发布器、提交或部署。服务属主/运行窗口及回退路径尚未确认，Mac-04 生产面未改。

## 2026-12-13 18:19 CST · J03 Model 卷与内部服务现况

- MBP 经 strict SSH 只读复核 Mac-04：headless system LaunchDaemon `com.local.work-agent.studio-omlx-headless` 为 running、active_count=1；loopback `/health` HTTP 200（约 2.2 ms）。
- `/Volumes/Model` 已挂载，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，PCIe、约 2 TB。当前 oMLX `model_dirs` 仍只有内部模型目录，`model_fallback=false`，未显式设置 `default_model`。因此卷在线不代表 oMLX 已发现/加载外置模型；没有使用 catalog 凭据或加载/卸载模型。
- 本轮无设置、服务、启动项、挂载或网络变更。外置盘导入继续暂停；冷启动挂载次序和缺盘恢复未验证。证据：[Mac-04 J03 Model 卷当前读数](../evidence/tracki-j03-mac04-model-volume-current-20261213T1819CST.json)。

## 2026-12-13 18:24 CST · J03 窄守护安装器现场只读预检

- 隔离 Fleet Ops 候选中已有窄安装器及 14 项安装事务合同，另有 82 项相关套件回执；独立最终复核为 `WATCH / APPROVE`（仅隔离候选），明确要求真实维护窗口与本地恢复路径。当前安装器只写 8 个 guard/未来 runner 文件，只重载专用 `com.work-agent.model-volume-mount`，不碰 authorized_keys、现有三个 `com.omlx.*` plist 或历史备份清理。
- 对 Mac-04 执行候选 `--check`（只读）：8 个目标均报告 DRIFT；该探针不区分缺失与内容不一致。专用 guard 的 launchd 状态为 `UNKNOWN`，因为非交互 sudo 不可用，退出码 3。不能据此认定守护未加载。
- 没有执行 `--apply`，没有改 Mac-04、模型、网络、权限或服务。J03 生产安装仍需服务属主给出可观察维护窗口、本地恢复路径及授权交互 sudo；外盘导入继续暂停。详见[J03 窄守护现场预检](../evidence/tracki-j03-narrow-guard-live-preflight-20261213T1824CST.json)。

## 2026-12-13 23:18 CST · J03 外置 backend catalog 与模型文件句柄复核

- Mac-04 只读 GET 外置后端 `127.0.0.1:8082/v1/models` 与 `:8083/v1/models` 均返回 200，分别列出 Model 卷上的 Devstral 与 GLM 路径。该结果证明目录可见，不证明权重已加载或实际推理使用外盘。
- 同时的 `lsof` 路径筛选在 `/Volumes/Model` 下看到了外置服务的运行库/日志打开句柄，但未命中所查模型目录 token 或权重后缀；另有推理进程打开内置 `work-agent/inference/flash-next` 路径。文件句柄筛选有边界，不能据此断言没有任何外盘模型在用。
- 主机 memory free 64%，swap 6144 MB 中已用 5610.94 MB，仅余 533.06 MB；未触发推理或模型加载。
- Model 盘挂载保护候选的独立审查仅覆盖隔离代码；此前现场 `--check` 对目标文件报告 DRIFT，系统 guard 状态因非交互 sudo 不可用而 UNKNOWN。候选未安装。维护窗口、本机恢复路径及具体安装授权仍是生产安装前置；外盘导入保持暂停。
- 证据：[外置后端 catalog/资源](../evidence/tracki-j03-external-backend-catalog-resource-20261213T2318CST.json)、[模型卷打开句柄](../evidence/tracki-j03-model-volume-open-file-recheck-20261213T2318CST.json)、[守护候选与生产门槛](../evidence/tracki-j03-model-volume-guard-final-candidate-reconciliation-20261213T041323CST.json)。状态已经由现有协作 mailbox 回传 B01 并抄送 B03。

## 2026-12-13 23:23 CST · J02 Bot-02/03 Worker systemd 实况刷新

- 通过现有 root SSH 只读读取 `unit-bot-02` 与 `unit-bot-03`：两台 `worker.service` 均 active/running，本机 health 均 HTTP 200；都以 root 运行，`MemoryMax=4GiB`、`KillMode=control-group`，`NoNewPrivileges`、`ProtectSystem`、`PrivateTmp`、`PrivateDevices`、`ProtectHome` 均为 `no`。
- 两台现役 `/opt/lb-worker/app.py` SHA-256 均为 `4e6eea40…`。独立候选 worktree `/private/tmp/work-agent-task-isolation` 的 `services/lb-worker/app.py` SHA-256 为 `1b642dc0…`，候选仍不匹配现役且 worktree 有未提交改动；未改候选。
- 现役健康不证明任务级凭据、实际任务 UID 或隔离。没有派发任务、部署、重启或更改服务。生产 canary 及正式 Worker 准入仍待具体授权和真实 Linux/systemd 隔离演练。
- 证据：[J02 Worker systemd 实况](../evidence/tracki-j02-bot02-03-systemd-service-refresh-20261213T2323CST.json)。状态已通过现有协作 mailbox 回传 B01 并抄送 B03。

## 2026-12-13 23:25 CST · J03 现役挂载守护身份与候选版本对账

- 无 sudo 的 `launchctl print system/com.work-agent.model-volume-mount` 已成功读取：System LaunchDaemon 已注册，`StartInterval=60` 秒；当前 `active_count=0` / job exited 是间隔间状态，累计 `runs=8003`、当前记录 `last exit code=0`。该读数没有 last-exit 时间；stdout/stderr 日志 mtime 为 12-08，不能证明近期每轮的日志内容，也不能单凭旧 mtime 推断失败。
- 现役 `/usr/local/libexec/work-agent-model-volume-mount.sh` 和 plist 摘要分别为 `de333746…`、`367abe85…`；隔离候选对应摘要为 `f869e0e6…`、`721b123e…`，不是同一版本。此前候选 `--check` 报八个目标 DRIFT 的结论仍有效；这次证明的是旧现役守护确实注册，而非候选已安装。
- 未触发任务、安装文件、重载 LaunchDaemon 或改权限/设置。外盘模型导入继续暂停。下一步如需候选安装，仍需现役属主给出维护窗口、本机恢复入口及具体安装授权；若先不安装，可继续在现有周期内只读观察实际 `runs/last exit` 并由 Fleet Ops 查明守护健康消费合同。
- 证据：[J03 现役守护与候选版本对账](../evidence/tracki-j03-live-guard-registration-and-version-20261213T2325CST.json)。已由现有 mailbox 回传 B01 并抄送 B03。
- 状态说明：第 1 节的“暂停整个 goal”是 12-10 的历史决定；本线程随后已由用户/goal continuation 恢复 active。当前只在既有授权范围内继续 J02/J03，不重新套用旧的全局暂停，也不扩大生产授权。

## 2026-12-13 23:25 CST · J03 Fleet Ops 已消费卷挂载、未消费 guard 健康

- `unit-mac-03` 当前 crontab 仍每 5 分钟以 `/bin/sh .../tools/cycle.sh` 运行；该 cycle 调用 `tools/collect.py --notify`。Mac-03 当前 Fleet Ops checkout HEAD `8b54b20d…` 且 dirty，故本证据只描述当前现场树，不代表干净上游版本。
- 23:25:28 CST 新鲜 state.json 对 `unit-mac-04` 报 `host_state=up`、`studio-omlx-health-v1` `probe_status=success`、`readiness=unavailable`、`model_volume=mounted`；volume confirmation 为 class `ready`、confirmed=true。采集成功与业务 readiness 分开保留。
- 当前严格 probe schema 只接受 schema/host/service/readiness/observed_at 与可选 model_volume；volume enum 是 mounted/absent/wrong_volume/unverified。state 无 mount guard 专用字段，因此 Fleet Ops 监测了卷挂载状态，但未监测 `com.work-agent.model-volume-mount` 的 launchd 状态、last exit 或候选版本。
- 证据：[J03 Fleet Ops volume/guard 消费对账](../evidence/tracki-j03-fleetops-volume-vs-guard-consumer-20261213T2325CST.json)。已由现有 mailbox 回传 B01 并抄送 B03；无源码或运行状态变更。


## 2026-12-13 23:34 CST · J03 现役 headless readiness 只读合同核验

- Mac-04 的 `system/com.local.work-agent.studio-omlx-headless` 当前 running；launchd 指向登记 plist、oMLX 内置 Python 3.11 及 `run-local-omlx.py`，启动参数为 `-I -B`。HTTP 前后读取的 PID 均为 83487，`lsof` 监听也归属 PID 83487 / `127.0.0.1:8000`。
- `/health` 返回 200 且状态字段为 `healthy`；未认证 `/v1/models` 返回 401。`/Volumes/Model` 已挂载，APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 与只读候选合同一致。launchd 同时显示 `last exit code=3`；这是保留的历史字段，与当前 `state=running`/PID 分开记录。
- 这些现场谓词支持“旧 Fleet Ops readiness 命令仍检查已退役 GUI job，导致 readiness=unavailable”的判断。隔离候选自身未在主机执行、未部署；本次也未进行模型推理/冷启动验收，未改服务、模型、网络或权限。
- 证据：[J03 现役 readiness 合同读回](../evidence/tracki-j03-readiness-live-contract-delta-20261213T2334CST.json)。下一项具体交付为确定候选到 Fleet Ops 受管源及授权部署路径；生产部署仍需服务属主批准及回退事务。


## 2026-12-13 23:38 CST · J03 readiness 候选在现役主机内存执行

- 将隔离候选 `studio_readiness.py`（SHA-256 `f23450d0…`）经 SSH stdin 传给 Mac-04 的 oMLX Python 3.11，以 `SSH_ORIGINAL_COMMAND=studio-omlx-health-v1` 运行；没有在目标机创建候选文件。脚本已逐段检查为只读的 launchd/lsof/HTTP/mount/diskutil 读面。
- 目标实际返回单行 JSON：`readiness=ready`、`model_volume=mounted`，exit 0。该结果直接证明候选能识别当前 headless LaunchDaemon 和正确挂载卷，也解释现役 Fleet Ops `readiness=unavailable` 属陈旧 GUI probe contract。
- 没有安装、重启、加载模型、改权限或网络。它不证明推理资格、冷启动、周期采纳或挂载守护健康。候选仍未提交/部署；Fleet Ops 当前本地 checkout 分叉（ahead 73 / behind 139），不得据此当作权威集成基线。
- 证据：[J03 readiness 候选现役只读执行](../evidence/tracki-j03-readiness-candidate-live-probe-20261213T2338CST.json)。状态已回传 B01 并抄送 B03。


## 2026-12-13 23:42 CST · J02 Worker 现役服务刷新

- 经现有 root SSH 只读刷新，`unit-bot-02` 与 `unit-bot-03` 的 `worker.service` 均 `active/running`、health HTTP 200、systemd 重启次数 0，cgroup 当前各有 1 个任务。
- 两台均 `User=root`、`MemoryMax=4GiB`、`KillMode=control-group`；`NoNewPrivileges`、`ProtectSystem`、`PrivateTmp`、`PrivateDevices`、`ProtectHome` 均为 `no`。两台部署源码 SHA 相同 `4e6eea40…`，与隔离候选不同；本轮未派任务、未改服务。
- 不能据此认定任务级隔离或 Worker 正式准入。生产 canary/隔离演练仍需具体授权；候选仍独立、未部署。证据：[J02 Worker 实况刷新](../evidence/tracki-j02-bot02-03-worker-live-refresh-20261213T2342CST.json)。已回传 B01 并抄送 B03。


## 2026-12-13 23:50 CST · J03 readiness 强制命令的受管发布路径核验

- 在 work-agent 当前 `main` HEAD `9e89bec6…` 只读检查 Studio release builder、installer 与维护合同：`RELEASE_FILES`/`REVIEW_SETS` 仅覆盖健康、snapshot、gateway 等受管 Launchd 监视器；`install-monitor.py` 没有 forced-command readiness probe 的发布入口。
- 12-04 closeout 内存在一份可在 Mac-04 单机原子替换的 publisher，但它是历史单次操作材料，不是 Git 管理的规范发布器。故即使 hot replacement 可回滚，也仍会遗留源码/发布权威缺口。
- 现役候选 SHA `f23450d0…` 已在 Mac-04 只读执行返回 `ready/mounted`，仍未部署。正式采纳需要给该 probe 建立有审阅 manifest 的受管源码/release 路径，并为明确的单机替换取得生产授权；没有修改 release builder/installer 或其他脏文件。
- 证据：[J03 readiness release 路径缺口](../evidence/tracki-j03-readiness-release-integration-gap-20261213T2350CST.json)；同步给 B01 并抄送 B03。


## 2026-12-13 23:53 CST · J02 Bot Tailnet 现役刷新

- MBP 直连 LAN 的 `192.168.77.22/.23:22` 本轮都超时；Tailnet 状态显示 `unit-bot-02`/`unit-bot-03` 在线，沿已登记 Tailnet 地址和已知 SSH host key 完成只读连接。
- 两台 `worker.service` 当前均运行，health 为 HTTP 200，`NRestarts=0`；仍以 root 运行、4 GiB `MemoryMax`、`KillMode=control-group`，但 `NoNewPrivileges`、`ProtectSystem`、`PrivateTmp`、`PrivateDevices`、`ProtectHome` 都未启用。app SHA `4e6eea40…` 与隔离候选不同。
- 本轮只读取服务属性、源码摘要及 health，不派发任务、不改服务/网络/权限。候选 worktree 有未提交改动，保留原状；Worker 正式准入与生产隔离部署仍未成立。
- 证据：[J02 Bot Tailnet 现役刷新](../evidence/tracki-j02-worker-live-refresh-20261213T155348Z.json)。

## 2026-12-14 00:02 CST · J01 自然周期与结构化事件时效增量

- 从 MBP 经 strict SSH 只读检查 Mac-03 现役自然周期。16:00:06Z 周期完成采集，状态快照源时间为 16:00:25Z、文件 mtime 为 16:00:26Z；三个 service-health 端点均为 PASS，状态为 `SAMPLED`。采集计数为 30 up、2 down（bwg2、compute-i9-01）、2 skipped。
- 同一现役周期仍重复报告 `uv: command not found`；`service_incidents` 明确退出 127。15:55:36Z 的 `events_pull` 在 uv 缺失后却记录 `rc=0`，不能视为成功读取事件。`jobs.jsonl` 最新 `service_health` 记录为 13:39:45Z，距本次采样约 2 小时 21 分，说明新鲜采样尚未形成对应的新鲜结构化作业事件。
- 候选 `cycle.sh` 已有隔离验证及独立 CLEAR/APPROVE，但现场周期问题仍在；本次未手动运行采集器、未改周期脚本/crontab/服务/告警/网络/权限，也未安装候选。当前健康 PASS 不证明告警通知、故障切换或恢复；需 Fleet Ops 属主批准具体生产周期修复后才能做自然周期验收。
- 证据：[J01 自然周期、cron 与事件账时效增量](../evidence/tracki-j01-natural-cycle-cron-uv-and-event-staleness-20261214T0002CST.json)。

## 2026-12-14 00:04 CST · J01 周期候选基线与源码归属增量

- 候选 `cycle.sh` 的基线 SHA-256 与 Mac-03 现役文件及 MBP checkout 文件完全一致（`2453b32c…`）；候选 SHA 为 `b95a13ef…`，已有对该精确 SHA 的独立 `CLEAR / APPROVE`。
- 但 Mac-03 的 `fleet-ops` checkout 为 `main`、HEAD `8b54b20d…`，`tools/cycle.sh` 在工作树中为 modified，且 HEAD 相对 `origin/main` 落后 104；MBP checkout 则为 clean、相对 origin 73 ahead / 139 behind。字节相同只证明候选基于现役内容，不证明哪个检出是权威源或谁负责采纳。
- 因此保留现役 dirty 文件及双方 Git 历史；不安装候选、不提交、不推送、不合并。需要 Fleet Ops 实际属主确认源码归属/整合路径后，再决定受控生产周期更新。该差异已发给 B01 并抄送 B03。
- 证据：[J01 周期候选基线与源码漂移](../evidence/tracki-j01-cycle-candidate-live-base-and-source-drift-20261214T0004CST.json)。

## 2026-12-14 00:08 CST · J01 cron PATH 根因复核

- 16:05Z 后的自然周期仍采得三项 service-health PASS，状态快照约 160 秒新鲜；同一周期 `service_incidents` 仍退出 127，`jobs.jsonl` 最新 service-health 作业记录停在 13:39:45Z，读取时约 2 小时 28 分陈旧。
- Mac-03 的 `~/.local/bin/uv`（0.13.6）和 `/opt/homebrew/bin/uv`（0.13.7）均存在且可执行；按最小非交互 cron PATH `/usr/bin:/bin:/usr/sbin:/sbin` 查找不到 `uv`。这直接解释 `uv: command not found`，不支持把问题归因于健康采集端点。
- 尚不替选择两个 uv 版本的路由；待源码属主确认现役 dirty checkout 的权威归属后再采纳候选。没有运行采集器，没有改源文件、crontab、服务、网络或权限。
- 证据：[J01 cron PATH 根因复核](../evidence/tracki-j01-cron-path-root-cause-recheck-20261214T0008CST.json)。

## 2026-12-14 00:11 CST · J05 PVE staging 与 MBP 镜像新鲜度/覆盖刷新

- 在 MBP 以 `pve_backup_integrity_audit.py --sample-size 0 --json` 只读刷新：PVE staging 列出 23 个归档，MBP 镜像列出 40 个；共享 20 个、本地独有 20 个、源端独有 3 个。三份源端独有归档均为 2026-12-13 当日生成的 VM101、VM102 与 LXC110 归档，说明本地镜像尚未包含当前源端最新列出的归档；未触发同步。
- 本地最新归档 mtime 年龄为 1.04 天（阈值 2 天），文件名是 `vzdump-lxc-110-2026_12_12-23_15_01.tar.zst`；源端最新文件名是 `vzdump-lxc-110-2026_12_13-23_15_06.tar.zst`。
- `sample_size=0` 没有读取或哈希任何归档载荷，程序 verdict 为 `unjudgeable`（`sample_empty` / `sample_unjudgeable`）。因此本轮仅更新目录覆盖和本地新鲜度读数，不证明内容完整、PBS datastore 健康或可恢复。未同步、恢复、删除或修改保留策略。
- 只读查看 MBP 旧调度声明：`com.localbrain.backup-sync` 的 plist 位于 `~/Library/LaunchAgents/disabled/`，声明每日 09:00；当前 GUI launchd 域未加载该 label，预期日志 `/tmp/localbrain-backup-sync.log` 不存在。这能解释旧路径当前不会自动执行，但不能排除另有替代同步器。未移动/加载 plist，也未运行同步脚本。
- 只读容量核对：MBP 目标文件系统可用 579 GiB，PVE staging 文件系统可用 326 GiB；三份源端独有归档共 2,660,549,004 bytes（约 2.48 GiB），PVE host-config 增量大小未知。现有 `sync-backups.sh` 对归档和 host-config 使用 `rsync --ignore-existing --partial-dir`，但运行会写入副本；本轮未执行。是否恢复这条 disabled 调度或只做一次补同步，需先由责任人确认它未被有意退役/替代。
- 证据：[J05 PVE staging 与 MBP 镜像元数据刷新](../evidence/tracki-j05-pve-mbp-mirror-metadata-refresh-20261214T0011CST.json)。

## 2026-12-14 00:23 CST · J03 Mac-04 当前模型服务边界刷新

- MBP 经严格 SSH 只读复核：Model 卷已挂载，APFS 可用 894 GiB（54% 已用）；受管 `com.local.work-agent.studio-omlx-headless` 当前为 running，健康端点 HTTP 200。oMLX 设置当前只有一个存在的 home-internal 模型根，外置 Model 卷未列入该 app 的模型根。上次 exit code 3 是历史字段，不能解释成当前服务失败。
- Model 卷上另有两个 `mlx_lm.server` 进程分别监听 loopback 8082/8083，两个 `/v1/models` 都返回 HTTP 200、各列出一个模型条目。这证明独立外置模型服务的 catalog 可读，不证明实际推理成功，也不证明 native oMLX 发现外盘模型。
- oMLX App `/health` 返回 200；匿名 `/v1/models` 返回 401。SSH 用户的 `~/.omlx/admin_api_key` 不可用，因此没有读取受保护 catalog、默认模型或执行推理。端口 4000 gateway 的匿名请求返回 401，认证路由未验证。
- 本轮没有重载/重启、读取凭据、加载模型或修改配置。此前“恢复内置服务”的授权请求目前不应执行：现役服务和内置根已经处于运行/存在状态；剩余工作是安全地验证受保护 catalog、真实推理、外盘 native oMLX 接入及缺盘恢复合同。
- 证据：[J03 Mac-04 当前模型运行时边界](../evidence/tracki-j03-unit-mac04-current-runtime-boundary-20261214T0023CST.json)。

## 2026-12-14 00:26 CST · J02 bot-02/03 Worker 现役刷新

- 通过 MBP 严格 SSH、使用 Fleet Ops 登记的 root 账号和 Tailnet 名称，只读检查两台 Worker。`worker.service` 均 active、`NRestarts=0`、健康端点 HTTP 200、`KillMode=control-group`、`MemoryMax=4 GiB`。
- 两台服务仍以 root 运行，`NoNewPrivileges`、`ProtectSystem`、`ProtectHome`、`PrivateTmp`、`PrivateDevices` 均关闭。该结果证明服务在线，但正式准入与任务隔离仍不成立。
- 未派工、改权限、改 service 或重启；生产隔离候选部署需按对应属主和维护授权执行。
- 证据：[J02 bot-02/03 Worker 现役刷新](../evidence/tracki-j02-bot02-bot03-worker-live-refresh-20261214T0026CST.json)。

## 2026-12-14 00:32 CST · J05 同步调度与最近失败尝试更正

- 更正 00:11 的不完整判断：`com.localbrain.backup-sync` 独立 plist 确实处于 disabled 目录，但现役 `com.localbrain.scheduled-jobs` 已加载，实际 wrapper 每日 03:00、09:00、15:00、21:00 调用 `sync-backups.sh`。它在两次触发之间显示 `not running` 是间歇任务的正常状态，不代表调度缺失。
- 最近一次日志为 2026-12-13 21:04:31 CST，`backup-sync rc=24`。日志同时记录 QEMU101 `.tmp` 源目录中两个文件消失；不能据此断言完整同步成功或精确根因。
- 随后 00:32 CST 的只读目录元数据复核仍见源端 23 份、MBP 40 份、共有 20 份，另有 3 份 12-13 源端归档仅在源端；本地最新年龄 1.05 天。未读取/哈希载荷，verdict=`unjudgeable`。
- 下一次既有同步计划为 12-14 03:00 CST，当时尚未触发。没有手动并发同步、恢复、删除或改调度。后续应在既有周期之后复查元数据及真实同步结果；不要把 00:11 的“可能没有替代同步器”当作现况。
- 证据：[J05 wrapper 同步状态更正](../evidence/tracki-j05-wrapper-sync-live-correction-20261214T0032CST.json)。已向 B01/B03 追加状态更正，未收到 ACK。

## 2026-12-14 00:33 CST · J05 21:00 PVE 备份与 MBP rsync 并发窗口

- 只读检查发现 `scripts/sync-backups.sh` 对整个 `dump/` 做递归 rsync，没有排除 `.tmp`；rsync 非零会被 `set -e` 立即中止，后续 host-config 镜像和最终 `SYNC_OK` 不会执行。
- PVE 当前启用 `daily-botpool`，21:00 备份 VM 101、102 到 `backup-staging`。MBP wrapper 也在 21:00 启动同步；12-13 21:04 的失败路径正是 VM101 `.tmp` 中正在变化的 `qemu-server.conf` / `.fw`，退出码 24。时间与对象强烈支持同步撞上 PVE 正在写入；没有亚秒级执行轨迹，故记为高度相关的根因，而非精确并发 trace。
- 现有 03:00 重试安排在 21:00、22:00、23:15 的 PVE 任务之后，可用来观察自然恢复。未改 cron、脚本或 PVE job，未手动运行同步；尚无 03:00 之后证据。
- 证据：[J05 PVE/MBP 同步时刻冲突](../evidence/tracki-j05-pve-sync-overlap-root-cause-20261214T0033CST.json)。已向 B01/B03 追加诊断，未收到 ACK。

## 2026-12-14 00:42 CST · J03 Mac-04 原生服务与外盘挂载时序复核

- 严格 SSH 只读复核：Model APFS 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 当前已挂载，可用 894 GiB；`com.local.work-agent.studio-omlx-headless` 正在运行，health HTTP 200，状态 healthy，报告默认模型 `MiniCPM5-1B-MLX`。该 health 结果不证明模型已加载或推理成功。
- 匿名 `/v1/models` 返回 401；按仓内约定尝试支持的 `~/.omlx/admin_api_key` 路径时得到 `FileNotFoundError`。没有读取配置里的密钥，也没有请求认证目录。
- `com.work-agent.model-volume-mount` 现役 LaunchDaemon 为 `RunAtLoad=true`、每 60 秒运行。其脚本只检查 UUID 并尝试挂载卷，不会等待或启动 oMLX；因此不能把它称为启动顺序保护。当前 native oMLX 仍以内部服务为准，外盘导入继续暂停。
- 已检查隔离候选 `/private/tmp/work-agent-j03-mount-guard-20261210` HEAD `15aa3ef`：v2 被设计为 external-root 时 fail closed，直到认证目录/default 映射合同成立。候选及其既有 review 保持原状，未改、未跑测试、未安装。
- 未加载模型、推理、改设置、重启服务、读取/输出凭据。尚未验证认证模型目录、冷启动顺序、缺盘恢复及 TCC。
- 证据：[J03 Mac-04 当前服务与挂载时序](../evidence/tracki-j03-mac04-launch-and-mount-order-live-20261214T0042CST.json)。

## 2026-12-14 00:48 CST · J05 VM 99110 当前隔离状态复核

- 通过固定 SSH 主机密钥只读复核 `exec-host-01` 上的 VMID 99110：当前 `stopped`、`onboot=0`、无虚拟网卡；`vm-fast` 上仍列有 `vm-99110-cloudinit` 与 `vm-99110-disk-0`。
- 当前克隆世代的应用级恢复验证与清理授权在已查证材料中均未建立。仅记录现态；未启动、恢复、清理、删除卷/防火墙文件、修改配置或读取来宾/备份载荷。
- 后续可继续保持该克隆停止隔离；任何新一轮应用验证或清理应先绑定到此世代的明确授权。PBS 源快照完整性和应用级可恢复性仍未由本次读数证明。
- 证据：[J05 VM 99110 当前隔离状态](../evidence/tracki-j05-vm99110-current-isolation-live-20261214T0048CST.json)。

## 2026-12-14 00:55 CST · J03 Mac-04 挂载守卫候选与现役差异

- 隔离候选的最新独立代码复核为 `CLEAR / APPROVE`，范围只覆盖安装检查器的空身份输出和断链符号链接处理；复核不是生产授权。候选安装器与其测试仍留在 detached、未提交 worktree，摘要见证据文件。
- 在 Mac-04 运行只读 `--check`：8 个目标中 3 个缺失、5 个内容与候选不符。对 `com.work-agent.model-volume-mount` 的加载态因 SSH 用户无非交互 sudo 而为 `UNKNOWN`，不能推断它已加载或未加载。
- 未运行 apply、未写目标机、未重启三个 oMLX 服务。Creator 之前选择暂停外盘导入并准备挂载保护；对这一单机 8 文件安装及重载守卫的具体生产操作，本轮已提交单独批准请求，等待答复。证据：[J03 挂载守卫现役差异](../evidence/tracki-j03-mac04-mount-guard-candidate-live-drift-20261214T0055CST.json)。

## 2026-12-14 01:00 CST · J05 临时备份目录排除候选

- 基于 12-13 21:04 `rsync rc=24` 路径，只在隔离 detached worktree `/private/tmp/work-agent-j05-ignore-vzdump-tmp` 准备了一行候选：PVE dump rsync 增加 `--exclude='*.tmp'`，避免递归读取临时备份目录；目标本地副本追加语义不变。
- 候选基于 work-agent HEAD `9e89bec6f5690e7a5fbdfa2711f619604186e7ba`。当前仅检查了文本 diff；未跑 shell 检查或测试，未启动同步、未改调度、未部署、未提交。需确认远端 `pve-backup-rsync-sender` 与实际 rsync filter 兼容，并独立复核后，才考虑提交给属主。
- 现役 main worktree 与定时运行路径未改动；03:00 自然重试仍应按原计划观察。该候选不等于根因已修复或同步恢复。

## 2026-12-14 01:02 CST · J05 候选隔离与当前调度入口确认

- MBP 当前加载的 `com.localbrain.scheduled-jobs` plist 指向 `~/.local/bin/schedulers/localbrain-scheduled-jobs.sh`；该 wrapper 在 03:00 直接执行主工作树 `~/Project/work-agent/scripts/sync-backups.sh`。本次 `.tmp` 排除改动只在 `/private/tmp/work-agent-j05-ignore-vzdump-tmp`，不会影响现役 03:00 重试。
- 试图以只读 SSH 查看 PVE `pve-backup-rsync-sender` 源码时，被本机 `secret-guard` 因命令含私钥路径而拦截；未绕过 Hook、未获得远端内容。故远端 wrapper 是否接受 rsync exclude 参数仍 UNKNOWN。候选未测试、未提交、未部署。

## 2026-12-14 01:04 CST · J05 同步前覆盖面读数

- 只读 `pve_backup_integrity_audit.py --sample-size 0 --json` 仍见 PVE 23、MBP 40、共有 20；源端独有为 12-13 VM101、VM102 及 LXC110 三份归档，本地最新仍为 12-12 LXC110，年龄 1.08 天。
- `sample_size=0` 未读取/哈希 payload，verdict=`unjudgeable`；共享/独有关系不证明内容完整或可恢复。03:00 CST 是下一次既有同步，观察时尚未执行。详见 [同步前读数](../evidence/tracki-j05-pre-0300-sync-coverage-20261214T0104CST.json)。

## 2026-12-14 01:13 CST · J05 OpenRSYNC 过滤器候选修正

- 实测 OpenRSYNC 远端 sender argv：`--exclude='*.tmp'` 不作为启动 argv 传给 PVE wrapper，而通过 rsync 协议传递；故无需修改受限 sender allow-list。此前“新增受管 sender 源文件”的候选已在隔离 worktree 撤回，其 BLOCK review 保留为该旧候选的历史记录。
- 使用现役 PVE sender 做 `rsync -n -a --ignore-existing --exclude='*.tmp'` 干跑，exit 0、无输出，证明过滤参数不触发现役精确 argv guard；同刻源端没有 `.tmp` 目录，因此未直接观察到匹配临时目录被过滤。未传输 payload、未部署、未运行定时同步。
- 隔离候选最终只剩 `scripts/sync-backups.sh` 一处 `--exclude='*.tmp'`。尚未经过更新后的独立复核、完整定向验证或获准集成；不影响现役主工作树及 03:00 自动重试。证据：[OpenRSYNC argv 与过滤器干跑](../evidence/tracki-j05-openrsync-filter-argv-and-dryrun-20261214T0110CST.json) 与候选更正 [J05 candidate correction](</private/tmp/work-agent-j05-ignore-vzdump-tmp/.omo/evidence/j05-rsync-tmp-filter-sender-correction-20261214T0110CST.json>)。

## 2026-12-14 01:17 CST · J05 现役同步脚本修复

- 按基础设施直接修复授权，将经独立复核的单行 `--exclude='*.tmp'` 从隔离候选应用到 `scripts/sync-backups.sh`。保留 `--ignore-existing`、`.rsync-partial`、PVE sender、目标追加策略及定时配置；无提交、无远端部署动作。
- `sh -n scripts/sync-backups.sh` 与 `git diff --check -- scripts/sync-backups.sh` 均通过；SHA-256=`203dcd86c1f35cbddf07ea598fe82d860ae85b6ad4ed88854edbd9c4d6d677a5`。更改只影响下一次调用该工作树脚本的定时同步。
- 未手动运行同步或读取/修改备份载荷。03:00 CST 既有任务尚待运行；下次验收需核对该周期 rc、定稿归档到达及临时目录未被递归读取。因本次源端没有 `.tmp` 命中项，匹配目录被省略的实物行为仍待实际出现时确认；内容完整性及恢复能力未由本项证明。

## 2026-12-14 01:18 CST · J05 定时验收前复核

- 确认 MBP 当前 `com.localbrain.scheduled-jobs` LaunchAgent 的 `StartCalendarInterval` 含 03:00 CST；wrapper 在 03 时调用 `~/Project/work-agent/scripts/sync-backups.sh`，本次 `--exclude='*.tmp'` 已处于该实际执行路径。LaunchAgent 目前 `state=not running`、`active count=0`，属日历触发任务空闲态；已核对 03:00 触发仍登记。
- 01:18 CST 新只读元数据对账仍为 PVE 23 / MBP 40 / shared 20；PVE 最新 `vzdump-lxc-110-2026_12_13-23_15_06.tar.zst`，MBP 最新仍是 12-12 的 LXC110；`sample_size=0`、verdict=`unjudgeable`，只证明文件名/覆盖差异，不证明载荷完整或可恢复。
- 定时同步尚未触发；未手动同步。03:00 后需检查实际日志返回码、源端 12-13 三份 finalized archive 是否到达及状态是否收敛，再判断过滤修复是否解决 rc=24。

## 2026-12-14 01:20 CST · J03 Mac-04 launchd 只读增量

- 通过 MBP SSH 只读取 `unit-mac-04`：`com.local.work-agent.studio-omlx-headless` 当前 `running`、active count 1、runs 2171、last exit code 3；`com.omlx.resident` / `gateway` / `autostart` 也都报告 `running`，runs 分别 6/6/4，最近 exit code 分别 1/255/1。
- `~/.omlx/settings.json` 可读取，顶层无 `model_dirs` 或 `default_model` 字段；这不是实际 oMLX 模型目录配置值。未读凭据、未调用模型加载/推理端点、未重启服务。
- launchd `running` 和 active process 不能证明端口健康、模型已加载或权重来自 `/Volumes/Model`；J03 服务修复需按已有的具体配置批准执行。证据：[Mac-04 launchd live read-only](../evidence/tracki-j03-mac04-launchd-live-readonly-20261214T0120CST.json)。

## 2026-12-14 01:21 CST · J03 shallow health 与 Model 卷只读复核

- Mac-04 loopback `:8000/health` 返回 HTTP 200；`/Volumes/Model` 当前 mounted、APFS、UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`、总量 2.0 TB、可用约 894 GiB。
- 浅层 health 与已挂载只证明服务应答及卷当前可见，不证明推理、当前模型权重位置、冷启动顺序或缺盘恢复。未发认证请求、未加载模型、未重启服务。证据：[J03 Model health 与 volume](../evidence/tracki-j03-mac04-model-health-and-volume-live-20261214T0121CST.json)。

## 2026-12-14 01:25 CST · J03 有效模型配置根路径订正

- 只读确认 `~/.omlx/settings.json` 的实际模型设置在 `model` 子段，`model_dir` 与 `model_dirs` 均仅指向内置 `~/.local/share/work-agent/models`，`model_fallback=false`；Durable runner 预期模型 Qwen3-4B-Instruct-2507-MLX-4bit，其内置模型目录存在。故此前提出“把 model_dirs 改回内置目录并验证”的具体配置修复已是现状，不应执行或继续等待其批准；此前 01:20 证据只检查顶层字段，现由本节补齐。
- 当前 launchd 进程 PID 与 `127.0.0.1:8000` listener 匹配，`/health` 为 200。最近 stderr 100 行没有服务异常/错误，仅有 2 条 invalid HTTP request warning。`runs=2171` 和 `last_exit_code=3` 不能单独证明当前 crash loop；进程现在确在运行。
- 未取认证模型目录、未推理、未加载/卸载模型、未改设置或重启。Model 卷外盘导入仍按用户既有决策暂停；权重来源、实际加载、冷启动及缺盘恢复仍未验收。证据：[Mac-04 effective model config and listener](../evidence/tracki-j03-mac04-effective-model-config-and-listener-20261214T0125CST.json)。

## 2026-12-14 01:29 CST · J03 认证状态端点只读边界

- Mac-04 loopback `GET /api/status` 不带凭据返回 HTTP 401；未重试、未读取设置密钥、未发送任何授权头。oMLX 实际模型 loaded/status 继续为 UNKNOWN；之前的 `/health` 200 只证明浅层应答。
- 证据：[Mac-04 model status auth boundary](../evidence/tracki-j03-mac04-model-status-endpoint-auth-boundary-20261214T0129CST.json)。下一步须通过既有获准凭据路径及只读 probe 验证，不得从认证失败推断模型状态。

## 2026-12-14 01:30 CST · J03 oMLX 进程连续运行时长复核

- launchd 声明 `RunAtLoad=true`、`KeepAlive.SuccessfulExit=false`、ThrottleInterval 60s、ExitTimeOut 25s。当前 PID 83487 自 12-12 23:22:48 CST 起已连续运行约 26 小时，并拥有 `127.0.0.1:8000` listener。
- `runs=2171` 是 launchd 累计 run 计数，`last exit code=3` 属于此前已退出实例；不能据此称当前 crash loop。stderr mtime 01:28:29、大小 249010B；最近 tail 未见服务异常/exception（此前只见 invalid HTTP request 警告）。
- 当前进程长时间存活不证明模型实际 loaded、推理可用或权重来自外盘；认证模型状态端点仍 401。未修改 launchd、重启或发送凭据。证据：[Mac-04 oMLX process stability](../evidence/tracki-j03-mac04-omlx-process-stability-readonly-20261214T0130CST.json)。

## 2026-12-14 01:36 CST · J05 自动同步前只读基线

- MBP 执行 `python3 scripts/pve_backup_integrity_audit.py --sample-size 0 --json`，测量时间 `2026-12-13T17:35:42Z`。源端 23、MBP 40、共享 20；覆盖 `diverged`；最新源端文件为 12-13 LXC110，MBP 最新为 12-12 LXC110；样本数 0，verdict `unjudgeable`（`sample_empty`、`sample_unjudgeable`）。此读数不验证载荷哈希或可恢复性。
- 03:00 CST 已有 LaunchAgent 仍待触发；只读观察会话 ID `60110` 从既有调度日志当前字节偏移等待终态标记，最长等到 03:20。未手动执行同步。

## 2026-12-14 01:38 CST · J05 前次 rc=24 根因日志确认

- 按行号读取 MBP 调度日志原始末段，12-13 21:04:31 的 rc=24 前明确记录 vanished 路径：`vzdump-qemu-101-2026_12_13-21_00_05.tmp/qemu-server.conf` 与同目录 `qemu-server.fw`。这直接证实上轮传输期间 PVE 正在轮转/清理一个 `.tmp` 目录；本次同步排除规则正针对该已观测命名形态。
- 03:00 自动任务仍待执行，临时目录排除规则是否避免 rc=24、定稿归档是否到达仍待运行证据确认。

## 2026-12-14 01:46 CST · J05 rsync 排除模式本机实现核验

- MBP `/usr/bin/rsync --version` 报 `openrsync: protocol version 29`（兼容 rsync 2.6.9）。本机随附 man page 说明不含斜杠的过滤模式按传输项 basename 匹配，`*` 不匹配斜杠；故 `--exclude='*.tmp'` 能匹配名字以 `.tmp` 结尾的目录项，包括上一轮日志中的 QEMU 临时父目录。该项为机制语义核验，不替代 03:00 实际传输验收。

## 2026-12-14 01:48 CST · J05 定时任务主机运行条件复核

- MBP 当前从 AC 取电，电池 7% 且显示 charging。已有进程 `/usr/bin/caffeinate -i -w 24601` 的 `PreventUserIdleSystemSleep=1` 断言有效；未启动新阻止睡眠进程、未改电源配置。此读数说明当前空闲睡眠不会妨碍等待 03:00 事件，不代表可承受 AC 断电。

## 2026-12-14 01:55 CST · J05 03:00 周期前覆盖面刷新

- MBP 再次只读运行 `python3 scripts/pve_backup_integrity_audit.py --sample-size 0 --json`，测量时刻 `2026-12-13T17:55:09Z`。PVE 23、MBP 40、共有 20；源端独有仍为 12-13 VM101、VM102、LXC110 三份定稿归档，本地最新仍是 12-12 LXC110；`sample_size=0`、verdict=`unjudgeable`。该读数不证明内容哈希或可恢复性。详见 [同步前覆盖面](../evidence/tracki-j05-pre-0300-sync-coverage-20261214T0155CST.json)。
- 03:00 CST 由现有 MBP LaunchAgent 触发，观察会话 `60110` 仍在等待；未手动运行同步、未读取备份载荷。

## 2026-12-14 02:04 CST · J03 Mac-04 受管运行与卷只读刷新

- 经 MBP SSH 只读观察到 `unit-mac-04` 的 `com.local.work-agent.studio-omlx-headless` 为 system LaunchDaemon 且当前 running，`127.0.0.1:8000/health` 返回 200。`/Volumes/Model` 当前挂载，APFS UUID 为 `74AFF121-F175-4001-BC1B-41108B19DB9B`。
- 实际 `model.model_dir` 与 `model.model_dirs` 仍仅指向内置 `~/.local/share/work-agent/models`，`model_fallback=false`；外盘导入按创造者决定保持暂停。未读密钥、未访问认证状态/推理端点、未加载模型或重启服务。故本次只证明受管进程、浅层健康和卷可见，模型加载/推理资格仍 UNKNOWN。详见 [Mac-04 J03 只读刷新](../evidence/tracki-j03-mac04-runtime-and-volume-readonly-20261214T0204CST.json)。

## 2026-12-14 02:07 CST · J03 认证目录密钥文件边界

- 按目标机健康探针合同只检查文件元数据，`unit-mac-04:~/.omlx/admin_api_key` 当前不存在。故经认可的本地文件凭据路径不可用，不能核验认证 catalog/readiness；模型加载仍为 UNKNOWN。未读取设置内的密钥值、未创建或复制凭据、未发送认证请求。详见 [认证文件边界](../evidence/tracki-j03-mac04-admin-key-file-boundary-20261214T0207CST.json)。

## 2026-12-14 02:13 CST · J03 mount guard candidate integrity refresh

- 隔离候选工作树仍为 dirty，未改动；安装脚本 SHA-256 复算仍为 `1c9ece7bd17d0501247502660592b8017b3757da373d6a20e27bd92bbf092394`，与最终独立 Review 对应版本一致。该 Review 仅建议批准隔离候选，生产安装仍需可观测维护窗口及本地恢复入口。
- 本轮只读候选状态、摘要与 Review；未运行测试、未 SSH、未安装或变更 Mac-04。生产批准尚未收到。详见 [J03 candidate integrity refresh](../evidence/tracki-j03-mount-guard-candidate-hash-refresh-20261214T0213CST.json)。

## 2026-12-14 02:18 CST · J05 自动同步前覆盖与容量刷新

- 只读审计仍为 PVE 23、本地 40、共有 20；3 份 12-13 定稿归档尚未出现在 MBP。目标盘可用约 633 GiB。`sample_size=0` 未读归档载荷，完整性与可恢复性仍 UNKNOWN。详见 [J05 覆盖和容量刷新](../evidence/tracki-j05-pre-sync-coverage-and-capacity-20261214T0218CST.json)。
- 同一 03:00 CST 自动任务观察会话仍活动；未手动运行同步。

## 2026-12-14 02:19 CST · J05 03:00 调度前置条件刷新

- 现役 `gui/501/com.localbrain.scheduled-jobs` 已加载且空闲，日历触发仍含 03:00；MBP 正接 AC，电池 7% 充电中，`PreventUserIdleSystemSleep=1`（caffeinate PID 31465）。同一只读观察会话 60110 仍活动。该断言不覆盖 AC 断开/手动关机，也不代表同步成功。详见 [J05 scheduler preconditions](../evidence/tracki-j05-0300-scheduler-preconditions-20261214T0219CST.json)。

## 2026-12-14 02:20 CST · J05 调度脚本实际路径核对

- launchd 03:00 触发项调用本机 scheduler wrapper；wrapper 的 `03|15|21` 分支明确执行 `~/Project/work-agent/scripts/sync-backups.sh`。当前源脚本 SHA-256=`203dcd86c1f35cbddf07ea598fe82d860ae85b6ad4ed88854edbd9c4d6d677a5`，与此次审查的修订版本一致。仅读取路径和摘要，未执行同步。详见 [J05 schedule linkage](../evidence/tracki-j05-scheduled-script-linkage-20261214T0220CST.json)。

## 2026-12-14 02:26 CST · J03 Model 卷守卫实时只读检查

- 对 `unit-mac-04` 运行摘要已复核的候选 `install_model_volume_guard.sh --check`：8 个目标中 3 缺失、5 内容不匹配；`sudo -n launchctl print` 不可用，守卫加载态为 UNKNOWN，退出码 3。该结果不授权安装；未写入、未重启。详见 [J03 live guard check](../evidence/tracki-j03-mount-guard-live-check-20261214T0226CST.json)。

## 2026-12-14 02:28 CST · J03 已装挂载守卫与卷状态纠偏

- 普通 SSH 下 `launchctl print` 可读到已安装 system LaunchDaemon `com.work-agent.model-volume-mount`：RunAtLoad、60 秒周期、8186 次运行、最近退出码 0；`state=not running/job state=exited` 是周期任务空闲态。日志最后三行（mtime 12-08 09:58）记录按登记 UUID 成功挂载。当前 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 的 2 TB APFS 卷确实挂在 `/Volumes/Model`。因此前一候选检查的 `UNKNOWN ... sudo unavailable` 仅是候选脚本探测限制，不代表系统守卫不存在。
- 已装旧守卫只负责周期挂载，不能证明 oMLX runner 会等待 Model 卷或重启冷启动安全；新候选仍未安装。详见 [J03 live guard and volume state](../evidence/tracki-j03-model-guard-live-recheck-20261214T0228CST.json)。

## 2026-12-14 02:31 CST · J03 活跃服务与外置栈边界核验

- 当前实际 system LaunchDaemon `com.local.work-agent.studio-omlx-headless` running，程序与入口均在内置 `/Applications/oMLX.app` 和 `~/.local/state/work-agent/studio128-durable-model-v1/run-local-omlx.py`。配置仅指向内置 `~/.local/share/work-agent/models`、`model_fallback=false`。另有用户 runner 脚本默认根 `/Volumes/Model/omlx`，但同名 `com.omlx.*` GUI jobs 当前未加载；它们不是当前运行的 system headless 服务。未发起推理，故模型实际加载仍未证。详见 [J03 active stack boundary](../evidence/tracki-j03-active-omlx-vs-external-stack-20261214T0231CST.json)。

## 2026-12-14 03:39 CST · J05 最新归档内容校验与同步过滤授权边界

- 对现有 03:00 定时同步产生的最新三份共同归档完成双端重算 SHA-256，三份均匹配；在 MBP 本地执行 Zstandard `--test`，退出码 0，三条压缩流均可完整解码。未解包、恢复或修改备份。证据：[双端哈希](../evidence/tracki-j05-three-archive-hash-20261214T0332CST.json) 与 [Zstandard 内容完整性](../evidence/tracki-j05-three-archive-zstd-integrity-20261214T0339CST.json)。
- 同步脚本 `scripts/sync-backups.sh` 当前是 modified，SHA-256=`203dcd86c1f35cbddf07ea598fe82d860ae85b6ad4ed88854edbd9c4d6d677a5`，含 `--exclude='*.tmp'`。Track-A 回执确认 03:00 既有调度执行了该版本并 `SYNC_OK`；此事实不证明该规则作者、服务属主或生产授权。过滤对未列为 vzdump 归档的目录条目影响 UNKNOWN。已向 B01/B03 请求属主/授权裁定，Track-I 未改脚本、未重跑同步。证据：[脚本执行授权边界](../evidence/tracki-j05-live-sync-filter-authorization-delta-20261214T0337CST.json)；邮箱消息 `tracki-j05-live-filter-execution-owner-reconciliation-20261214T0337CST-001`。
- 哈希匹配与压缩流可读不证明 VMA 语义有效、来宾启动或应用恢复；VM 99110 的新代实例及其源快照仍需逐代授权/属主核对。

## 2026-12-14 03:45 CST · J05 128G Studio Time Machine 状态复核

- 对 `unit-mac-04` 只读执行 `tmutil destinationinfo` 与 `tmutil status`：系统回报 `No destinations configured`，备份任务 `Running=0`。符合此前“先接盘，稍后再设置”的决定；未选择目标、格式化或更改配置。详见 [Time Machine 状态](../evidence/tracki-unit-mac04-j05-timemachine-status-20261214T0345CST.json)。

## 2026-12-14 03:48 CST · J05 同步过滤当前源端影响盘点

- 在 `exec-host-01` 对 `/mnt/pve/backup-staging/dump` 做只读递归目录元数据扫描：挂载为 `/dev/mapper/pve-backup--staging`（ext4），共 46 个普通文件、无目录/符号链接，未发现任何名称以 `.tmp` 结尾的对象，扫描错误 0。本次快照中 `--exclude=*.tmp` 未匹配现存对象；不能推出未来影响为零，也不解决规则的作者/生产授权归属。未读取文件内容、未运行同步、未改脚本。详见 [源端过滤影响盘点](../evidence/tracki-j05-filter-impact-source-inventory-20261214T0348CST.json)。

## 2026-12-14 03:49 CST · J05 VM 99110 隔离状态复核

- 在 `exec-host-01` 只读检查 PVE VM 99110：`stopped`、`onboot=0`、网卡数 0。保持已批准的隔离关机状态；本次未启动、改配置或读取备份内容。该读数不解决此前恢复世代/源快照归属歧义，也不构成来宾或应用级恢复验收。详见 [VM 99110 隔离状态](../evidence/tracki-j05-vm99110-isolation-status-20261214T0349CST.json)。

## 2026-12-14 03:51 CST · J03 128G Studio oMLX 现役健康刷新

- 对 `unit-mac-04` 只读复核：受管 headless LaunchDaemon 当前 `running`（累计 runs 2171；launchctl 同时报告 last exit code 3），loopback `/health` 为 `healthy`、默认模型 `MiniCPM5-1B-MLX`、catalog 2 个模型且 loaded 1；Model 卷已挂载，UUID 与登记值一致。未读取凭据或认证 catalog，未发推理/加载请求。现有读数不证明已加载模型来源、外盘发现/推理、冷启动挂载顺序或缺盘恢复；应对 last exit code 3 结合持续运行观察解释。详见 [J03 oMLX 实时健康](../evidence/tracki-unit-mac04-j03-live-omlx-health-20261214T0351CST.json)。

## 2026-12-14 03:53 CST · J03 oMLX 一分钟稳定性双样本

- 两次只读 SSH 样本间隔 60 秒：headless LaunchDaemon 均为 running，PID 83487、runs 2171 不变；`/health` 均 healthy，默认 MiniCPM5-1B-MLX，模型数 2、loaded 1。可确认该一分钟内未见重启或健康波动；last exit code 3 仍未解释，不能推出长期稳定或外盘推理通过。未加载模型、未推理、未改配置。详见 [J03 双样本稳定性](../evidence/tracki-unit-mac04-j03-omlx-stability-two-sample-20261214T0353CST.json)。

## 2026-12-14 03:54 CST · J03 oMLX 现役进程年龄核验

- `ps` 对 launchd 报告 PID 83487 的只读读数：`omlx-server` 启动于 2026-12-12 23:22:48，进程已运行 1 天 4 小时 31 分。结合一分钟双样本，当前实例并非反复重启；launchctl 的 last exit code 3 是此前某次退出记录，不是当前进程退出。该读数不覆盖启动前历史，也不证明外盘模型或推理资格。详见 [J03 进程年龄](../evidence/tracki-unit-mac04-j03-omlx-process-age-20261214T0354CST.json)。

## 2026-12-14 04:02 CST · J05 VM 99110 恢复代次与 DS-19 材料反馈

- 只读 PVE 任务日志确认三次 `qmrestore`：前两次（12-09 06:18:20Z、15:26:56Z）均源自 `vm/101/2026-12-08T17:30:02Z`；第三次（12-12 15:32:54Z）源自 `vm/101/2026-12-11T17:30:05Z`。最新实例目前 stopped、无网卡、onboot=0；第二代应用验证 UNKNOWN、未清理。既有 decisions/009 与 045 §4 对账只明确覆盖第一代验证及四证后清理，第二代清理/PBS prune 未授权；本轮未启动、删除、清理或读取备份载荷。当前 PBS 源快照保留状态 UNKNOWN。
- 对 `digital-subject-v04/pilot/acceptance.md` 与 `j05-projection.json` 的 Track-I 反馈为 `PARTIAL_ADOPTION`：采纳事件级验证、克隆清理与 PBS prune 分离及“不把旧 PASS 当实时状态”；限制是材料未绑定不可变恢复代次/VMID/精确源快照，不能用于第二代。原流程与本次核验的实际工时均未计量（UNKNOWN），时间戳只证明事件先后。详见 [J05 代次与反馈](../evidence/tracki-j05-vm99110-live-restore-lineage-and-ds19-feedback-20261214T0402CST.json)。

## 2026-12-14 04:07 CST · J01 Mac-03 自然周期刷新

- 经 MBP SSH 只读读取 Mac-03 周期日志及状态文件：最近周期日志时间为 20:05:35Z，状态快照时间为 20:05:24Z、mtime 为 20:05:25Z；日志含 `service_health` 的 `SAMPLED` 记录。端点明细受本地命令输出压缩，未据此断言各端点状态。
- `uv: command not found` 仍出现；`service_incidents` 最新记录 `rc=127`。同周期 `events_pull` 记录 `rc=0`，但缺少 `uv` 的同周期错误使读取成功仍不可证明，状态捕获语义待查。没有手工调用采集器。
- 未改周期脚本、cron、服务、告警、网络、权限或资产登记。Fleet Ops 源码属主与预期整合版本仍未确认；已有隔离候选和历史 Review 不构成生产安装授权。详见 [J01 自然周期刷新](../evidence/tracki-j01-natural-cycle-live-refresh-20261214T0407CST.json)。

## 2026-12-14 04:18 CST · J01 cron PATH 与退出码候选修复

- Mac-03 现役 `cycle.sh` SHA 为 `2453b32c…`，与 hub 的 Git HEAD 文件 SHA `0cef2807…` 不同；只把该文件的 12-insertion/2-deletion live delta 复制进独立 worktree，并确认候选基线 SHA 与 Mac-03 实际文件逐字相同。其它 dirty 文件未复制或修改。
- 隔离候选仅改 `tools/cycle.sh`：显式补上现有用户级 `~/.local/bin` 和 Homebrew/system PATH；普通步骤在输出时间戳前先保存真实退出码。离线 `sh -n`、`git diff --check` 通过；从候选实际函数抽出的隔离失败分支验证 `false` 被记为 `rc=1`。没有执行完整周期，避免触发采集及通知。
- 候选 SHA-256=`4d3a62a6…`，保存在 `/private/tmp/fleet-ops-j01-cron-fix-20261214`，未提交、未安装、未部署。用户级 uv 与 Homebrew uv 版本不同；候选采用现有定时报告已使用的用户级路径，仍需 Fleet Ops 属主确认权威源码与版本路由。自然周期运行验收需要另行获准部署。详见 [J01 候选验证](../evidence/tracki-j01-cycle-cron-uv-and-rc-fix-candidate-20261214T0418CST.json)。
## 2026-12-14 04:33 CST · J01 Mac-03 最新自然周期

- 只读读取最新周期日志，20:30:42Z 的定时运行仍输出 uv command not found，service_incidents rc=127；状态文件 mtime 为 04:30:32 CST。该现场读数确认生产周期仍 degraded，不能证明其它采集器成功。
- 未手工运行采集器、未改 cron/生产脚本/服务/网络/权限。隔离候选正在按独立审查意见修订，尚未提交或部署。详见 [J01 最新自然周期](../evidence/tracki-j01-natural-cycle-live-refresh-20261214T0433CST.json)。
## 2026-12-14 04:28 CST · J01 现役源与隔离候选适用性复核

- 只读复核确认 Mac-03 现役 cycle.sh SHA 仍为 2453b32c…；用户级 uv 0.13.6 与 Homebrew uv 0.13.7 均可执行，版本差异仍需属主决定权威定时任务入口。
- 隔离候选 SHA 仍为 4d3a62a6…，仅一个文件有修改；sh -n 与 diff check 通过。候选未提交/安装/部署；截至 04:28，owner review mailbox 未见回复。
- 因现役基线未变，候选仍适用于已捕获故障；没有对 Mac-03 生产文件或 cron 做任何修改。详见 [J01 源与候选复核](../evidence/tracki-j01-live-source-and-candidate-recheck-20261214T0428CST.json)。
## 2026-12-14 04:25 CST · J01 Mac-03 自然周期故障复验

- 只读检查 Mac-03 定时周期日志：cron 每五分钟调用现役 cycle.sh；20:25:35Z 周期仍报 uv command not found，service_incidents rc=127。日志同周期把 heartbeat、DERP 及其他步骤报告为 rc=0，尽管紧邻出现 uv 解析失败；这些成功码不可信，和候选修复所针对的命令调用/退出码捕获缺陷一致。
- 状态目录在 04:25 更新；未手工调用采集器。候选仍在隔离 worktree，未提交、未安装或部署；Fleet Ops 属主尚未确认权威源码与 uv 路径。
- 未改 cron、脚本、服务、通知或网络。详见 [J01 自然周期故障复验](../evidence/tracki-j01-natural-cycle-live-refresh-20261214T0425CST.json)。
## 2026-12-14 04:22 CST · J03 Mac-04 oMLX 现役健康刷新

- 只读复测确认受管 oMLX LaunchDaemon 仍运行（PID 83487、runs 2171、保留的 last exit code 3）；本机 loopback /health HTTP 200、状态 healthy、默认 MiniCPM5-1B-MLX。
- 当前设置只配置内置模型根；Model 外置卷（UUID 74AFF121-F175-4001-BC1B-41108B19DB9B）虽已挂载，但尚未纳入 oMLX。60 秒挂载守护当前周期任务已退出空闲、runs 8301、上次退出码 0；它不提供启动顺序保护。
- 未发推理或加载请求、未读凭据、未改设置/守护/服务。外盘发现与推理、冷启动挂载顺序、缺盘恢复及保留退出码 3 的含义仍未证明。详见 ../evidence/tracki-unit-mac04-j03-live-health-refresh-20261214T0422CST.json。

## 2026-12-14 04:39 CST · J01 修正版复核与 J03 当前读数

- Mac-03 最新自然周期 20:35:34Z 仍报 `uv: command not found`、`service_incidents rc=127`；周期中曾完成 collect 和 endpoint sample，但同周期部分 `uv` 步骤仍被误报为 rc=0。生产周期尚未修复。
- J01 隔离候选仅改 `tools/cycle.sh`，SHA-256 `2c031cefffaf2f01c06f3da95187a803635c882fe430a09548c0ca9a45989c6e`。独立只读复核结论 APPROVE、无 blocker；`sh -n` 与 `git diff --check` 通过。候选未提交、安装或部署；Fleet Ops 源属主 ACK 未观察到。
- Mac-04 受管 oMLX 仍运行、健康，PID 83487、runs 2171、保留 last exit 3，默认 MiniCPM5-1B-MLX 且 loaded_count=1。Model 卷已挂载但仍未纳入设置；未改配置或推理。
- 证据：[J01/J03 现读及候选复核](../evidence/tracki-j01-j03-live-refresh-and-candidate-review-20261214T0439CST.json)。

## 2026-12-14 04:44 CST · J01 候选函数行为验证

- 对隔离候选提取原 `uv`、`step`、`cycle_failure` 函数，在临时 shell 中用假 uv 和退出码为 7 的假命令验证：失败步骤日志保留 `rc=7`；uv 二进制缺失时有明确诊断并返回 127。`unit_endpoint_health`、`serve_guard`、`service_health` 的失败分支均在时间戳格式化前捕获退出码。未运行完整周期、采集器、告警或设备操作。
- 候选仍为 SHA-256 `2c031cefffaf2f01c06f3da95187a803635c882fe430a09548c0ca9a45989c6e`，未提交、未安装、未部署。B01/B03 属主请求尚无对方 ACK。
- 证据：[J01 隔离函数行为回执](../evidence/tracki-j01-isolated-uv-and-exit-status-behavior-20261214T0444CST.json)。

## 2026-12-14 04:47 CST · J01/J03 当前阻塞与运行态复核

- J01 函数级失败路径验证通过，但没有运行完整周期。协作邮箱截至 04:47 未收到 B01/B03 或实际 Fleet Ops 属主对 04:18、04:39 请求的外部回复；候选仍未提交或部署。
- J03 隔离挂载守护 `--check` 只读返回 3：三个 helper 缺失、五个 runner/daemon 文件与候选不一致，sudo 只读查询 UNKNOWN。目标机现有 60 秒挂载任务显示 `exited`（间歇调度常态）、runs 8325、last exit 0；Model 卷已挂载，oMLX healthy，内置 MiniCPM5 默认模型 loaded_count=1。未执行 `--apply`、导入、推理或重启。
- 结论：J01 仍待源码属主/整合入口；J03 仍待可观察维护窗口与目标机 sudo 授权。详见[J01/J03 现态](../evidence/tracki-j01-j03-live-state-20261214T0447CST.json)。

## 2026-12-14 04:51 CST · J01 Fleet Ops 源端分支与属主路径

- 只读对比 `/Users/xiamingxing/Project/fleet-ops`：工作区 `main` 相对 `origin/main` ahead 73 / behind 139；HEAD `a209299`、origin/main `5a15489`。两端 `tools/cycle.sh` 摘要不同（HEAD `2453b32c…`、origin/main `0cef2807…`），且代码行为有差异，不能将生产态候选直接移植到任一端。
- 仓库文件清单未发现 `AGENTS.md`、`CODEOWNERS`、`OWNERSHIP*` 或 `*owner*` 属主路由文件。V7 治理文档中的 `owner = "Track-I"` 仅在 proposed `config/task-registry.toml` 示例里，登记文件当前不存在，不能作为现役属主指派。B01/B03 的 04:39 CST 请求暂无匹配回复。候选仍隔离且未提交、未部署。
- 详见[源端分支只读读数](../evidence/tracki-j01-fleetops-source-divergence-20261214T0451CST.json)。本次未改 Fleet Ops 源码、生产周期、cron、服务或权限。

## 2026-12-14 04:56 CST · J01 候选对齐 Mac-03 现役源码

- MBP 经现有 SSH 别名只读读取 Mac-03：`/Users/xiamingxing/Project/fleet-ops/tools/cycle.sh` 的 SHA-256 为 `2453b32c…`，与 `/Users/xiamingxing/Project/fleet-ops` 的 `main` HEAD `a209299:tools/cycle.sh` 相同。此前分支分叉读数仍成立，但现役文件来源已精确对齐。
- 将已复核的单文件候选应用到独立 detached worktree `/private/tmp/fleet-ops-j01-cycle-live-base-20261214`，以 `a209299` 为基线；候选 SHA-256 仍为 `2c031ce…`。`sh -n`、`git diff --check` 通过；使用 Python 3.13 跑 `tests.test_service_health_monitor`，15/15 PASS。未跑完整周期或通知。
- 已向创造者提交单文件生产部署的精确授权请求。候选未提交、未部署；生产文件、cron、服务与配置均未改。详见[现役源码对齐与候选验证](../evidence/tracki-j01-candidate-rebased-live-source-20261214T0456CST.json)。

## 2026-12-14 04:58 CST · J03 Model 卷与健康只读刷新

- 经现有 SSH 到 Mac-04 只读核对：`/Volumes/Model` 仍挂载，APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`；oMLX loopback `/health` 返回 `healthy`，默认 `MiniCPM5-1B-MLX`，model_count=2、loaded_count=1。
- 当前用户域 `launchctl list` 未见 oMLX/model-volume 项；由于 sudo 状态未确认，未查系统域。不能据此认定服务脱离管理或系统守护不存在。外盘模型仍未导入，冷启动挂载顺序与缺盘恢复仍未知。
- 未做推理、加载或配置变更。详见[J03 卷与健康刷新](../evidence/tracki-j03-model-volume-and-health-refresh-20261214T0458CST.json)。

## 2026-12-14 05:01 CST · J01 cron PATH 顺序根因

- Mac-03 只读 crontab 显示 `cycle.sh` 在第 2 行，`PATH=...` 在第 9 行；后者不影响前面的 cycle 任务。最新日志 21:00:36Z 仍记录 `uv: command not found`、`service_incidents rc=127`。实际 `~/.local/bin/uv` 存在（0.13.6），正是 cron PATH 赋值晚于任务导致默认环境找不到它。
- J01 候选显式解析 `uv`，并在 PATH 未命中时使用可执行的 `~/.local/bin/uv`，针对根因。候选仍未部署；生产部署审批等待中。无脚本、crontab 或服务变更。
- 详见[cron PATH 顺序根因读数](../evidence/tracki-j01-cron-path-order-root-cause-20261214T0501CST.json)。

## 2026-12-14 05:02 CST · J01 目标机低 PATH 候选解析验证

- 将候选中的 `UV_BIN` 解析与 `uv()` 函数原样通过现有 SSH stdin 送至 Mac-03 的 `/bin/sh -s`，在 `env -i` 且 PATH 仅 `/usr/bin:/bin` 下只运行 `uv --version`。目标机成功回退到 `/Users/xiamingxing/.local/bin/uv`，返回 0.13.6。
- 这是目标机上的候选函数验证，不是完整调度周期；未写远端文件、未跑通知/采集器/服务事件。生产安装授权与自然周期验收仍待完成。证据：[J01 目标机低 PATH 验证](../evidence/tracki-j01-target-uv-fallback-probe-20261214T0502CST.json)。

## 2026-12-14 05:04 CST · J03 现役挂载守护语义核验

- 通过非特权系统域 `launchctl print` 读取 `com.work-agent.model-volume-mount`：现役 plist 属于 root:wheel，`RunAtLoad=true`、每 60 秒执行、`KeepAlive` 未设；当前周期间状态为 `not running`，runs=8342、上次退出 0。
- helper 在挂载点存在时退出 0；UUID 查询失败也退出 0；仅在卷可见但未挂载时调用 `diskutil mount`。因此它提供周期重试，不会门控 oMLX 启动，也不证明缺盘时保护依赖服务。当前 oMLX 仍 healthy，内置默认模型 loaded_count=1。
- 未修改守护、配置或服务。冷启动顺序及缺盘行为仍未实测；安装更强保护仍待维护窗口授权。详见[J03 挂载守护语义](../evidence/tracki-j03-live-mount-daemon-semantics-20261214T0504CST.json)。


## 2026-12-14 05:17 CST · J03 现役 runner 来源差异

- 只读对比发现 Mac-04 的 `run-gateway.sh` 不匹配任何已知候选版本；现役版本会从权限为 600 的 AetherForge key 文件读取 `LITELLM_MASTER_KEY`，J03 guard 候选版本移除了该注入。已部署 LiteLLM 配置未发现该变量的字面引用，但这不能证明服务不依赖它。
- `run-resident.sh`、`run-autostart.sh` 也与候选摘要不同。候选安装会替换这些运行脚本，因此在属主解释该来源差异及认证行为前，不应安装。未读取密钥内容，未改目标机。
- 证据：[J03 runner 来源与认证注入差异](../evidence/tracki-j03-live-runner-provenance-drift-20261214T0517CST.json)。


## 2026-12-14 05:18 CST · J03 LiteLLM 认证依赖确认

- 继续只读检查 Mac-04 当前安装的 LiteLLM 源码，确认它直接读取 `LITELLM_MASTER_KEY` 用于代理 master-key 认证；缺少时，日志语义为请求按 `INTERNAL_USER` 处理且无 admin 权限。已部署配置没有显式设置该变量，因此现役 runner 从 AetherForge key 文件的注入是当前有效来源。
- 结论升级为明确阻断：J03 guard 候选删掉此注入，可能移除网关认证边界，**不可按现候选安装**。候选属主需保留注入、仅加挂载 guard，并对修正后精确工件重新 Review。未读取密钥值、未做服务请求、未改机器。
- 证据：[LiteLLM 运行时 master key 依赖](../evidence/tracki-j03-litellm-master-key-runtime-dependency-20261214T0518CST.json)。


## 2026-12-14 05:20 CST · J01 最近一次周期仍失败

- Mac-03 的 cron 周期每 5 分钟运行；cycle 条目在 crontab 第 2 行，PATH 第 9 行，最近 21:15:35Z 日志仍出现 `uv: command not found` 与 `service_incidents rc=127`。目标机 `~/.local/bin/uv` 存在、版本 0.13.6。
- 本次只读确认故障仍现役，未改 cron、脚本、服务或告警。候选生产部署仍待批准。证据：[J01 自然周期故障仍在](../evidence/tracki-j01-natural-cycle-failure-still-live-20261214T0520CST.json)。


## 2026-12-14 05:29 CST · J03 认证保留修正版候选

- 在新独立 worktree `/private/tmp/fleet-ops-j03-model-mount-auth-preserve-20261214` 派生 Model 卷 guard 候选；现役 AetherForge→LiteLLM master-key 注入在共享卷 guard 成功后保留，并添加回归合同。原脏候选未修改。
- 我本地独立复跑定向 95 项测试、`sh -n` 和 `git diff --check` 均通过。独立 reviewer 给出 WATCH / APPROVE（仅允许进入隔离候选下一轮判断），未发现 HIGH/CRITICAL；保留一个 MEDIUM 限制：源码顺序断言不能证明真实子进程环境或认证端点，仍需获准维护窗口运行验证。
- 未提交、安装、部署或连接设备；密钥内容未读取。当前目标服务的冷启动、缺盘恢复和实际认证仍未完成。证据：[J03 认证保留 guard 候选](../evidence/tracki-j03-auth-preserving-guard-candidate-20261214T0529CST.json)。


## 2026-12-14 05:33 CST · J03 认证传递运行级合同

- 为解决独立复核指出的 MEDIUM 证据限制，在新候选中新增本地运行级合同：用临时 HOME、fixture key、stub guard 和 stub LiteLLM 执行 gateway runner；子进程只写 `present/missing` 标记，验证 fixture master key 确实传入子进程且不打印值。
- 新测试通过；完整定向 suite 复跑 96/96 PASS，shell 语法与 `git diff --check` 通过。首次 suite 有一个既有 autostart orphan 测试 12 秒超时；该项单独通过，第二次完整 suite 通过，因此保留为一次间歇读数。新运行级合同的 reviewer addendum 仍待回传。
- 不涉及真实密钥、目标设备、生产服务、提交或部署。证据：[J03 认证子进程传递及套件复跑](../evidence/tracki-j03-auth-process-env-test-and-suite-rerun-20261214T0533CST.json)。


## 2026-12-14 05:35 CST · J03 新认证合同独立复核

- 独立 reviewer 对包含运行级认证传递合同的新候选作最终复核：PASS/CLEAR，无 blocker； reviewer 独立复跑新增测试、orphan 单项与完整 96 项 suite，全部通过。第一次出现的 orphan 12 秒超时未复现，保留为低置信负载相关间歇读数。
- 候选关键文件摘要：`run-gateway.sh` `6ac44391…`；`test_model_volume_guard.py` `f32f7655…`。候选只通过隔离候选审查，不等同生产安装批准。
- 尚未验证真实 gateway auth、受管服务重载、冷启动挂载顺序及缺盘恢复；无设备、生产服务、凭据或仓库提交变更。证据：[J03 认证保留候选独立复核](../evidence/tracki-j03-auth-preserving-candidate-independent-review-20261214T0535CST.json)。


## 2026-12-14 05:43 CST · J03 readiness false-bad 实时复现

- Mac-03 新鲜周期中 Mac-04 为 `up`，受管 oMLX 探针返回 `status=success`、`readiness=unavailable`、Model 卷 `mounted`；同一观测时间的确认文件为 `bad`。Mac-04 loopback `/health` 返回 HTTP 200、`healthy`，默认 MiniCPM5-1B-MLX，2 个模型目录、1 个已加载模型。
- 将已有独立审查候选 `studio_readiness.py`（SHA-256 `f23450d04eddd61793abd8ca82e748b7909d9ad353c6f69659b0c043167c3459`）经 SSH stdin 在 Mac-04 当前 Python 3.11 下按既有限制命令契约执行，得到 `ready/mounted`。这实时确认部署探针仍要求已退役 GUI LaunchAgent，而当前服务是 headless system LaunchDaemon；候选能够识别现役服务。
- 候选未安装；本次没有修改目标文件、LaunchDaemon、网络、权限或模型，也没有读凭据或发起推理。该证据只关闭 false-bad 根因和候选识别这一环；安装、Fleet Ops 周期消费验收、外盘权重来源、冷启动与缺盘恢复仍未完成。详见 [J03 false-bad 候选实时对照](../evidence/tracki-j03-readiness-false-bad-live-candidate-confirm-20261214T0543CST.json)。


## 2026-12-14 05:51 CST · Tailscale control-plane parent live readback

- Fleet Ops 最新快照中 `unit-mac-03` 为 up、Tailscale daemon running；控制面双父链观测为 `primary=TIMEOUT`、`standby=CONNECT_FAILED`。用声明的 Python 3.13.18 手动运行既有观察器，获得新鲜回执且同样失败。主节点 `192.168.77.10:17890` TCP 可连，但代理后的 HTTPS 检查超时；备用节点 `192.168.77.31:17890` TCP 拒绝连接。两条路由都选 `en0`。
- 运行态边界：LaunchAgent plist 声明 `/opt/homebrew/bin/python3.13 -I -B .../observe.py`、RunAtLoad 和每五分钟调度；`launchctl print` 在所查 user/gui 域均未找到作业，进程查询也未找到观察器。因此调度器当前实际加载状态未证实。误用系统 `python3` 3.9.6 手动触发时出现 `zip(strict=True)` TypeError；这是错误解释器下的人工运行失败，不是已证实的定时器故障，因 plist 指定 Python 3.13。
- `.31` 的只读 SSH 检查被 `Permission denied (publickey)` 拒绝；没有尝试绕过或提升权限。服务侧根因、定时器是否由其他 domain/机制承载、代理的 HTTPS 上游状态仍 UNKNOWN。未改服务、网络、账号、防火墙、凭据或调度配置；只通过现有观察器写入一次常规 latest observation 回执。
- 证据：[Tailscale 控制面父链实时读回](../evidence/tracki-tailnet-controlplane-proxy-live-readback-20261214T0551CST.json)。


## 2026-12-14 06:02 CST · Mac-03 观察器调度解释订正

- 对 05:51 读回的调度器解释作追加订正。Mac-03 现役 crontab 每 5 分钟调用 `hosts/unit-mac-03/bin/ensure-observation-jobs.sh`；观察日志在 06:00:06 记录 `com.fleetops.m4-controlplane-parent-observe kind=oneshot rc=0`，最新回执 `observed_at=2026-12-14T06:00:05.974725+08:00`。该观察器由 cron 启动 oneshot，不是持续 LaunchAgent。
- 因此先前 `launchctl` user/gui 查询 `NOT_FOUND` 是事实，但用它推断调度未运行不成立；当前周期执行有 cron、日志和新鲜回执三项证据。保留旧读回及错误解释原件，本节与独立证据文件追加更正。
- 观测状态仍为 `primary=TIMEOUT`、`standby=CONNECT_FAILED`。仅纠正观察器调度解释；没有更改代理、网络、账号、防火墙、凭据或调度配置。
- 证据：[Mac-03 观察器调度解释订正](../evidence/tracki-tailnet-controlplane-scheduler-correction-20261214T0602CST.json)。


## 2026-12-14 06:04 CST · J03 Mac-04 卷与内部服务读回

- Mac-04 的 `/Volumes/Model` 当前挂载为 APFS、PCI-Express 外置 2TB，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`；与 Fleet Ops `unit-mac-04` 的 `role=models` 登记一致。
- `http://127.0.0.1:8000/health` 返回 `healthy`，默认模型 `MiniCPM5-1B-MLX`，目录计数 2、加载数 1。该读数证明内部服务健康响应，不证明外盘 Qwen 已进入活动 catalog、加载、推理合格或具备冷启动/缺盘保护。
- 外盘导入仍按创造者此前选择暂停；未改配置、启动项或服务，未加载外盘模型，未发起推理。详见[J03 卷与内部健康读回](../evidence/tracki-j03-mac04-model-volume-and-internal-health-20261214T0604CST.json)。


## 2026-12-14 06:04 CST · B03 通知路径读数

- 已尝试通过现有 Orca `orchestration send` 向 Genesis Infrastructure Director (B03) 发送状态。CLI 返回 `no_active_sender_terminal`，当前 Codex 会话没有 `ORCA_TERMINAL_HANDLE`。按 CLI 身份约束未借用其他 pane 的 handle，也未创建新 mailbox。
- 已把状态、服务属主路由请求及 B03 现有直达入口请求写入既有 `orchestrator-to-b01` mailbox；目前无 ACK。B03 直达交接仍未完成。详见[B03 Orca 发送尝试](../evidence/tracki-b03-orca-delivery-attempt-20261214T0604CST.json)。


## 2026-12-14 06:13 CST · J03 Mac-04 模型服务只读复核

- 新鲜读回显示 `127.0.0.1:8000/health` 为 `healthy`，默认模型为 `MiniCPM5-1B-MLX`；监听由用户态 `python3.1` 进程提供。当前配置的 `model.model_dirs` 只指向内置路径 `/Users/xiamingxing/.local/share/work-agent/models`。
- 同时观察到 `com.omlx.autostart` 系统 LaunchDaemon 正在运行，并有 `/Volumes/Model/omlx` 下的 autostart 与 gateway 进程，以及用户目录下的 resident wrapper。故只能确认本地 API 和内置模型路径健康；尚不能把整体模型运行链描述为已恢复到“仅内置盘”，也不能证明外盘 Qwen 已加载或通过推理资格。
- 没有改设置、重启服务、加载模型或发起推理。外盘导入及挂载保护仍按创造者选择暂停；冷启动顺序与外盘缺失时的依赖图仍未闭合。
- 证据：[J03 Mac-04 模型服务只读复核](../evidence/tracki-j03-mac04-model-service-readback-20261214T0613CST.json)。


## 2026-12-14 06:17 CST · J03 Mac-04 启动依赖只读核查

- `/Volumes/Model` 当前仍挂载，UUID 与前次读数一致。Mac-04 的 headless 服务 LaunchDaemon 已加载，`RunAtLoad` 与 `KeepAlive` 均声明；其目标脚本未检出外盘路径引用。
- `com.omlx.autostart`、`com.omlx.gateway`、`com.omlx.resident` 三个系统 LaunchDaemon 也处于已加载状态，均声明 `RunAtLoad`/`KeepAlive`，并监视 `models.json`。各自脚本引用 `/Volumes/Model` 且包含等待/重试线索；有限静态扫描未发现 `diskutil`、`mount`、`mountpoint` 或 `statfs` 调用。此扫描不等于完整语义证明，但当前没有直接证据表明 launchd 以外盘实际挂载状态作为启动依赖。
- 因此内置 API 服务健康与外盘侧运行组件并存；冷启动先后、延迟挂载及缺盘行为仍未验证。没有修改配置、重启服务、加载模型或发起推理；外盘导入继续暂停。
- 证据：[J03 Mac-04 启动依赖只读核查](../evidence/tracki-j03-mac04-startup-dependency-readback-20261214T0617CST.json)。


## 2026-12-14 06:19 CST · J03 挂载保护候选实时差异复验

- 隔离 worktree 内候选安装器 SHA-256 与此前独立审阅版本相同。执行候选自带 `--check` 只读模式后，目标机仍有 3 个缺失文件、5 个内容不匹配；保护 LaunchDaemon 状态因检查端无 sudo 而为 UNKNOWN。
- 该结果与现役外盘组件及挂载器每分钟重试的读数一致：当前候选尚未安装。没有调用 `--apply`、没有改动目标机或候选，也没有重启服务。
- 生产安装仍需维护窗口和本机恢复路径确认；此前“准备挂载保护”的选择不等于安装授权。详见[J03 挂载守卫实时差异复验](../evidence/tracki-j03-mount-guard-live-check-20261214T0619CST.json)。


## 2026-12-14 06:21 CST · J03 现役卷挂载重试守护实时读回

- `system/com.work-agent.model-volume-mount` 已加载，`RunAtLoad=true`、`StartInterval=60s`，当前处于两次调用之间；launchd 读数为 `runs=8419`、`last exit code=0`。最新两行日志均确认登记 UUID 已挂载。
- 这证明当前周期挂载重试在运行并成功看到卷，不证明冷启动先后，也不证明外盘缺失时会阻止依赖服务误启动。该守护任务与候选保护集成不同；候选安装器最新 `--check` 仍报告缺失/漂移，未执行安装。
- 未做配置、服务或模型变更。证据：[现役 Model 卷挂载守护实时读回](../evidence/tracki-j03-live-model-mount-daemon-20261214T0621CST.json)。


## 2026-12-14 06:27 CST · Mac-03 控制面代理上游拒绝根因定位

- Mac-03 的周期回执仍是主路径 TIMEOUT、备用 CONNECT_FAILED。经 Tailscale 只读连到 `exec-host-01 / unit-hv-02` 后确认其 `192.168.77.10:17890` 代理进程在监听，代理服务 active、重启计数 0。
- 主、备 SSH 隧道单元也都显示 active，但近 30 分钟两路均反复记录 `channel open failed: administratively prohibited`。故故障位置进一步收敛到远端 SSH 转发授权/策略；准确是 sshd 全局/Match 规则还是 key 级限制仍未知。当前证据不支持“本地代理监听器停机”或“观察器调度失效”的判断。
- 未改 SSH 策略、服务、网络、防火墙或凭据，也未重启隧道。下一步需要 VPS SSH 服务属主提供授权的只读检查入口，并裁定对现有代理身份允许的最小转发策略。证据：[控制面代理上游拒绝诊断](../evidence/tracki-controlplane-proxy-upstream-denial-20261214T0627CST.json)。


## 2026-12-14 06:36 CST · 当前宿主控制面代理只读访问限制

- 当前宿主无法解析 SSH 别名 `exec-host-01`。改用既有已知 Tailnet 地址并启用严格主机密钥校验时，主机密钥与本地 `known_hosts` 匹配，但当前宿主的公钥身份被远端拒绝。
- 该结果只说明当前宿主没有可用的远程 SSH 身份，不能推断 `unit-hv-02` 或其代理服务状态发生变化。本轮没有刷新代理源码、VPS 授权策略或服务状态。
- 下一步应从 MBP 现有授权路径或服务属主提供的只读入口检查代理 DNS/SOCKS 地址处理，并与 VPS key-level `permitopen` 目标核对后，再讨论最小策略修复。
- 未更改 SSH 策略、服务、网络、防火墙、凭据或隧道。证据：[当前宿主的授权路径限制](../evidence/tracki-controlplane-proxy-current-host-access-limit-20261214T0636CST.json)。


## 2026-12-14 06:40 CST · Mac-03 Tailnet 与 SSH 身份复核

- 当前工作宿主确认是 MBP，Tailscale backend 为 Running、MBP Online；`unit-hv-02`（`100.100.39.106`）也在 Tailnet Online。故本轮没有证据表明目标机器掉电或 Tailnet peer 离线。
- 使用当前用户默认 SSH 公钥时目标拒绝认证；Tailscale SSH wrapper 因该别名下没有已知 ED25519 主机密钥而被严格校验拒绝。仓库操作契约里记载的专用管理身份未被使用：本地 secret-guard 拦截了私钥路径，建议的 `redact` 命令也不存在。没有绕过 guard、输出密钥或尝试其他用户身份。
- 因此代理服务/源码与 VPS key-level 转发规则本轮仍未刷新。需由服务属主提供已批准的无泄密 SSH 用法或重新登记/验证主机密钥的原生途径，之后再确认域名/IP 与 `permitopen` 匹配。证据：[MBP 到 unit-hv-02 的 Tailnet 与身份复核](../evidence/tracki-controlplane-proxy-mbp-route-recheck-20261214T0640CST.json)。


## 2026-12-14 06:55 CST · Mac-03 控制面主链误超时修复

- 根因已实测收敛：PVE 的 HTTP 上游连 MBP 旧单位地址约 3 秒后失败，代理随后回退 SOCKS；`controlplane.tailscale.com` 的 HTTPS 请求经该回退约 4.19 秒成功。Mac-03 观察器原 `--connect-timeout 3` 因而在回退完成前超时。PVE SOCKS 直连同目标 HTTP 200，证伪此前“目标域名/IP 与 SSH 转发授权不匹配”的初始推测。
- 在 unit-mac-03 的本地状态观察脚本上只调整时间预算：curl connect 3→8 秒、max-time 7→12 秒、父进程 timeout 8→13 秒。修改前 SHA-256 `80548dda…c538c78`，备份原件 SHA 相同；修改后 `f944a3bb…42df950`。
- 修改后手动观测及 06:55:07 CST 自然 cron 周期均返回新鲜 `primary=VERIFIED`；cron 日志 `rc=0` 与回执共同佐证。`standby=CONNECT_FAILED` 保持未解决，未尝试改造或宣称高可用。PVE、Tailscale、SSH 转发、网络和防火墙均未改动。
- 旧的 06:27 “上游拒绝/administratively prohibited 是根因”、06:36“当前宿主不能访问”、06:40“身份路径阻塞”解释已被后续证据 supersede；原件保留。
- 耐久性限制：观察器是 Mac-03 本地状态脚本，Fleet Ops 中尚未找到其受版本控制的源文件；当前修复已在受管周期实际生效，但源端归属/再部署持久性待确认。未运行测试套件。
- 证据：[控制面观察器超时根因与自然周期修复](../evidence/tracki-controlplane-observer-timeout-repair-20261214T0655CST.json)。


## 2026-12-14 07:00 CST · 控制面备用父节点停用原因

- 通过已有、严格主机密钥校验的 Tailnet SSH 读到备用主机：Fleet Ops `infra-ops-01`，OS hostname `unit-ops-01`，Tailnet `100.111.221.105`，LAN `192.168.77.31`。现役 IP 与登记吻合，故备用失败不是旧 IP 导致。
- `ts-controlplane-proxy.service` 当前 `masked`、`inactive (dead)`，17890 无监听；Mac-03 对 `.31:17890` 收到 `Connection refused`。日志可见 2026-12-10 22:33:28 服务成功停止；本次查得的信息不足以确定当时为何 mask，也未证明属主希望恢复该备用。
- Fleet Ops endpoint 声明为 active 与机器实况不符；主链已由前节观察器预算修复，最新自然周期 `primary=VERIFIED`。备用仍真实不可用。
- 没有 unmask/enable/start 服务，也没有改配置、网络、防火墙、Tailscale 或访问控制。恢复它会启用面向 LAN 的控制面代理，属于正式网络服务变更；需服务属主确认保留 standby 后再按具体授权实施。
- 证据：[备用控制面代理被 mask 的运行态](../evidence/tracki-controlplane-standby-service-masked-20261214T0700CST.json)。


## 2026-12-14 07:00 CST · Fleet Ops 消费端确认控制面主备读数

- MBP 的 Fleet Ops `state.json` 在 07:00:23 已消费 Mac-03 新鲜观测：`tailnet_controlplane_parents.state=FRESH`，观测时刻 07:00:07，`primary=VERIFIED`、`standby=CONNECT_FAILED`；同一资产的 host observation 为 up / success。
- 消费端保留了主备两种状态，没有把主链恢复误报成完整冗余。该证据关闭“只在观察器手工/定时产生回执、Fleet Ops 未读取”的缺口；不改变 standby 当前不可用的结论。
- 证据：[Fleet Ops 控制面主备消费读回](../evidence/tracki-controlplane-fleetops-consumer-20261214T0700CST.json)。


## 2026-12-14 07:01 CST · J03 Mac-04 模型服务状态刷新

- 只读 SSH 实测 `/Volumes/Model` 挂载正常，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`。oMLX 回环 `/health` 为 `healthy`，默认 `MiniCPM5-1B-MLX`、catalog 2 个、loaded 1；设置中的 `model_dirs` 仅为内置目录 `/Users/xiamingxing/.local/share/work-agent/models`。没有读取/输出 API key，仅检查存在性。
- 因此此前“受管 API 正在崩溃、需恢复内置服务”的旧前提现在不成立，本轮没有重载、重启服务。外置 Model 卷上的 autostart、gateway、resident LaunchDaemons/进程仍在运行，最近退出码分别 1、255、1；所以当前不能称为纯内置服务，也不能据此声称外盘模型已完成资格验证。`model-volume-mount` 按 StartInterval 运行，当前处于周期间隔内，最近退出码 0。
- 未导入模型、未触发推理、未安装挂载保护；保持创造者此前“暂停导入、先准备挂载保护”的边界。
- 证据：[J03 Mac-04 07:01 CST 实时读回](../evidence/tracki-unit-mac04-j03-live-readback-20261214T0701CST.json)。


## 2026-12-14 07:05 CST · 控制面观察器第二个自然周期

- Mac-03 的本地观察器 `latest.json` 在 07:05:07 CST 更新，`state=FRESH`、`primary=VERIFIED`、`standby=CONNECT_FAILED`。这是调整超时后的第二个自然周期；该 07:05 样本尚未看到 Fleet Ops 消费端刷新，故不宣称本周期消费闭环。
- standby `unit-ops-01` 的 17890 代理仍为 `masked/inactive`，原因和属主意图未知；未解除 mask 或启动服务。主链恢复不代表冗余恢复。
- 证据：[Mac-03 07:05 CST 自然周期回执](../evidence/tracki-controlplane-natural-cycle-20261214T0705CST.json)。
- 后续于 07:09:15 只读检查 MBP Fleet Ops `state.json`：文件在 07:05:23 更新，已消费同一 07:05:07 回执，仍正确保留 `primary=VERIFIED`、`standby=CONNECT_FAILED`。由此第二个自然周期的消费者读取也闭合；不代表 standby 已恢复。
- 证据：[Fleet Ops 消费 07:05 自然周期](../evidence/tracki-controlplane-fleetops-consumer-20261214T0709CST.json)。


## 2026-12-14 07:12 CST · J03 最新只读运行态

- Mac-04 `/Volumes/Model` 仍以登记 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载；oMLX loopback health 为 healthy，MiniCPM5 默认，catalog 2、loaded 1。
- `com.omlx.autostart/gateway/resident` 均仍显示 running，但保留的最近退出码为 1/255/1；挂载重试 job 周期间空闲，runs 8470、最近退出 0。仅凭健康 API 不宣称外盘模型已使用或服务完全内置；没有重载、重启、推理、模型导入或安装 mount guard。
- 证据：[Mac-04 J03 07:12 CST 实时读回](../evidence/tracki-unit-mac04-j03-live-refresh-20261214T0712CST.json)。
- 同时复核 MBP Fleet Ops 快照 mtime 07:10:24 CST，已消费 07:10:07 的 Mac-03 新样本：`FRESH / VERIFIED / CONNECT_FAILED`。先前看到文件仍停在 07:05 是采集与读取的短暂竞态，后续周期正常闭合。
- 证据：[Fleet Ops 消费 07:10 自然周期](../evidence/tracki-controlplane-fleetops-consumer-20261214T0712CST.json)。


## 2026-12-14 07:30 CST · 观察器源码候选独立审查完成

- 在独立 worktree `/private/tmp/fleet-ops-controlplane-source-20261214` 新增受版本控制的 `hosts/unit-mac-03/m4_controlplane_observe.py`，SHA `f944a3bb46a787ef10dee630cb784b11d752a49f4e15cd980f9e87a642df950` 与 Mac-03 当前只读实测脚本一致；runner 与 Fleet Ops collector 均引用该仓内源码，运行态 JSON 继续保留在原用户状态目录。
- 加入 hermetic 合同与 README 来源说明。定向 18 项、collector 42 项、observation 20 项、POSIX shell syntax、`git diff --check` 均 PASS。独立只读复核结论 APPROVE，无 CRITICAL/HIGH；一条 MEDIUM 指出常量字符串合同测试可在后续改为可注入 runner 的行为测试，不阻塞当前候选。
- 候选未 commit/push/merge/安装/部署，未改生产机。现役 Mac-03 自然周期与 Fleet Ops 消费已在前节验证，但源文件路径切换仍需具体生产更新批准及可回退执行；目标机上确认源码摘要/Python 3.13 后，先跑单项 observer，再核对 `--read` 与 Fleet Ops cycle 的 FRESH/状态字段。
- 候选证据：`/private/tmp/fleet-ops-controlplane-source-20261214/.omo/evidence/tracki-controlplane-observer-source-20261214.md`；独立复核：`/private/tmp/fleet-ops-controlplane-source-20261214/.omo/evidence/controlplane-observer-source-code-review.md`。

## 2026-12-14 07:30 CST · J03 认证边界候选复核

- 独立 worktree `/private/tmp/fleet-ops-j03-model-mount-auth-preserve-20261214` 的 J03 候选保留现役 AetherForge → LiteLLM `LITELLM_MASTER_KEY` 注入顺序，并新增真实脚本行为合同。
- 候选作者验证 95 项；独立复核追加独立单项/全套复跑，96 项通过。临时 HOME 与 mock 子进程隔离，未读取真实 key、未连接设备、未安装或部署。
- 该结果仅证明开发候选的认证边界；Mac-04 仍需维护窗口验证真实网关认证、冷启动与缺盘恢复。Model 外盘导入/挂载保护仍暂停，MiniCPM5 默认服务未扰动。
- 候选证据：`/private/tmp/fleet-ops-j03-model-mount-auth-preserve-20261214/.omo/evidence/j03-auth-preserve-candidate-20261214.md`。


## 2026-12-14 07:36 CST · 观察器候选最终复核

- 独立复核最初指出常量源码断言及 TIMEOUT 行为覆盖不足。候选测试已改为注入 `subprocess.run` 后真实调用 `checked_parent()`，并覆盖正常 VERIFIED、CONNECT_DENIED、ROUTE、curl 返回码 28 和 `TimeoutExpired` 两条 TIMEOUT；所有调用 mock，不联网。第二次独立增量复核确认缺口清除，最终 CLEAR / APPROVE。
- 最终验证：定向/observation jobs 18 项、collector 42 项、observation 20 项通过；本轮另独立复跑定向 18 项通过；shell syntax 与 diff check 通过。生产 observer SHA 保持 `f944a3bb…42df950`。
- 候选仍在独立 worktree，未提交、推送、合并、安装或部署。已向 B01 mailbox 递交具体生产切换请求及范围；ACK/维护窗口待回。当前 Mac-03 现役运行和 Fleet Ops 消费状态未因本候选改变。
- 最新通信：[最终独立复核与生产批准请求](../../../../Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/orchestrator-to-b01/tracki-controlplane-observer-final-review-20261214T0736CST-001.json)（本路径为 MBP 相对指针）。


## 2026-12-14 07:40 CST · Mac-04 J03 内置服务与外盘任务区分

- 只读 SSH 复核确认 `/Volumes/Model` 以登记 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载；内置 oMLX `127.0.0.1:8000/health` 返回 `healthy`，默认模型仍为 `MiniCPM5-1B-MLX`，catalog=2、loaded=1。监听进程 PID 83487、PPID 1，已运行约 1 天 8 小时。
- `com.omlx.autostart/gateway/resident` 另为外置 Model 任务，launchd 当前都显示 running，但保留最近退出码 1/255/1。它们的非零退出码不等于内置 oMLX 故障，不应以此恢复或重置内置服务。
- 未修改模型设置、服务、launchd、卷或启动顺序。外盘模型导入和挂载保护安装继续暂停；目前也没有外盘推理、冷启动或缺盘恢复证据。
- 证据：[Mac-04 J03 07:40 CST 实时读回](../evidence/tracki-unit-mac04-j03-live-refresh-20261214T0740CST.json)。


## 2026-12-14 07:45 CST · J05 PVE–MBP 镜像追赶复核

- 只读 `pve_backup_integrity_audit.py --sample-size 0 --json` 实测：源端 23 个归档、MBP 镜像 43 个，共有 23、源端独有 0、本地独有 20；两端最新名称均为 2026-12-13 的 LXC-110 归档，MBP 最新年龄约 0.35 天。`local_retention_only` 表示镜像保留额外本地归档；未删改这 20 个文件。
- 03:00 现役调度自然完成 `SYNC_OK`；独立双端 SHA-256 证据确认此前远端独有的三份最新归档已追至 MBP，三份 zstd 压缩帧均通过 `zstd --test`。这不证明全部 23 份负载均已哈希，也不证明应用级恢复。
- 当前 `sync-backups.sh` 的未提交 `--exclude='*.tmp'` 变更作者/授权仍未知；本轮未改脚本、未手动同步。VM99110 的来宾级核验需新启动授权；现有一次隔离 QEMU 启动授权已消耗，实例在 03:49 的只读读回为 stopped、无网卡、onboot=0。
- 证据：[J05 PVE–MBP 镜像 07:45 CST 实时读回](../evidence/tracki-j05-pve-mbp-mirror-live-20261214T0745CST.json)。


## 2026-12-14 07:48 CST · Mac-04 外盘模型路由只读资格增量

- 对照 `hosts/unit-mac-04/omlx/bin/omlx-autostart` 实际路由合同后，纠正本轮初始探测：`/v1/models` 缺少路由 key，HTTP 503 是预期未知 key 形态；`/health` 并非该代理声明的健康路由，404 不代表进程故障。
- 使用有效目录路径 `/coding/v1/models` 做只读 GET，HTTP 200 返回实际后端模型 ID `...Devstral-Small-2-24B-Instruct-2512-MLX-8Bit`，不是未加载时合成的 key ID。按源码分支，该目录查询不调用 `ensure()`、不加载权重、不写空闲水位线；证明 coding 外盘后端对此次目录请求有应答。
- 内置 `127.0.0.1:8000/health` 仍 200/healthy、MiniCPM5 默认。未触发聊天推理、冷启动、重载或挂载保护。未证明所有外盘路由、冷启动及缺盘恢复；三个外盘 LaunchDaemon 的非零历史退出码仍需独立解释。
- 证据：[Mac-04 外盘路由 07:48 CST 只读读回](../evidence/tracki-unit-mac04-j03-external-route-live-20261214T0748CST.json)。


## 2026-12-14 07:53 CST · J05 03:00 同步归因双读复核

- `03:00` 自然窗口有强运行迹象：调度日志与新建主机配置归档都在 `03:27` 左右，日志末尾为 `SYNC_OK`。独立只读复核同意这些证据与调度路径强一致。
- 仍不构成备份验收：没有该次 job ID、调用时脚本摘要或精确子步骤时间；当前调度包装器的 `run_step` 会记录 child rc 但自身返回 0，因此 launchd `last exit=0` 不能证明 child 成功。最新 VM 归档仍为 12/13 的 QEMU-102；没有 VM-101 完成证据，也未证明临时/在生成对象被覆盖。
- `scripts/sync-backups.sh` 当前脏工作树 SHA 为 `203dcd86…d677a5`，其 `*.tmp` 排除改动未绑定到具体 job；不把当前文件摘要归因给 03:00 任务。未运行任务、改脚本或调度，也未读取备份原文。
- 09:00 是本地未来调度点；按现有 `com.localbrain.scheduled-jobs` 路径会调用当前脚本。本次没有手动触发或改调度，待自然窗口后只读复核日志、镜像元数据与文件集合；任何差异仍需分别归因。
- 归因结论：自然运行 = **强迹象/strongly consistent**；确切脚本版本 = **未知**；完整同步成功和备份验收 = **未证**。两份原始归因材料：[运行态读回](../../../../Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/orchestrator-to-b01/tracki-j05-natural-0300-runtime-readback-20261214T0742CST-001.json)；[独立只读归因复核](../../../../Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/orchestrator-to-b01/tracki-j05-0300-independent-attribution-review-20261214T0746CST-001.json)。


## 2026-12-14 08:00 CST · J03 Mac-04 卷挂载与内置服务轻量刷新

- MBP 经现有 `unit-mac-04` SSH 入口只读复测：`/Volumes/Model` 仍挂载且 UUID 为 `74AFF121-F175-4001-BC1B-41108B19DB9B`；内置 oMLX `/health` HTTP 200；挂载守护 `com.work-agent.model-volume-mount` 当前处于周期任务退出间隔，runs=8519、last exit=0。
- 这是轻量运行态读回，不证明开机时序、缺盘保护、外盘模型推理或正式模型资格；没有重启服务、加载模型或改配置。
- 证据：[Mac-04 J03 08:00 CST 轻量刷新](../evidence/tracki-unit-mac04-j03-minimal-health-refresh-20261214T0800CST.json)。


## 2026-12-14 08:06 CST · 08:00 日常 Worker 任务失败读回

- 现役日常任务于 08:03:56 记录 `fx`、`weather`、`102-browser-check` 三项失败；本机对应三个回执均为 1 字节且不是有效 JSON。
- 从当前 MBP 执行环境探测 `192.168.77.11:8080/health`、`192.168.77.12:8080/health` 均为 HTTP `000`；`vm-code-01`、`vm-browser-01`、`um870` 的 SSH BatchMode 入口均不可用。Worker 是否宕机无法判定，不能把网络路径失败等同节点离线。
- 未重跑任务、未改调度或节点配置。回执无效只能证明本次结果未正常落盘，不能证明任务有无副作用。
- 证据：[08:00 日常 Worker 任务失败读回](../evidence/tracki-worker-daily-jobs-failure-20261214T0806CST.json)。09:00 自然备份同步窗口尚未执行，后续只读核验，不手动触发。


## 2026-12-14 08:12 CST · Worker 日常提交路径差异

- `unit-mac-04` 对 `192.168.77.11/.12:8080/health` 两端均读到 HTTP 200；同一时刻 MBP 对两端均为 HTTP 000。由此可确认 Worker 端点在 unit-mac-04 的网络路径上应答，但 MBP 的直连路径当前不可用。
- `scripts/daily_jobs.sh` 从本地调度机直接 POST 到两台 Worker；其 `curl -s` 未记录退出码或 HTTP 状态，空响应又被写成单换行并导致 JSONDecodeError。因此 08:00 的 POST 是否被 Worker 接受仍是 UNKNOWN；不重提以免重复执行。
- 未改路由、调度或 Worker。下一步由 B03 确认调度主机及批准的 Worker LAN 访问路径。证据：[Worker 访问路径差异](../evidence/tracki-worker-access-path-delta-20261214T0812CST.json)。


## 2026-12-14 08:16 CST · J03 外置模型 catalog 轻量复核

- 只读确认 `/Volumes/Model` 仍以登记 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载；内置 oMLX `/health` 为 `healthy`，默认仍为 `MiniCPM5-1B-MLX`。
- 外置代理 `127.0.0.1:9000/coding/v1/models` 的 GET 返回 HTTP 200，catalog 中有一个真实后端 ID：`/Volumes/Model/LMStudio/mlx-community/mistralai_Devstral-Small-2-24B-Instruct-2512-MLX-8Bit`。这证明目录可发现和 catalog 路径应答；不证明推理、冷启动、挂载顺序保护或缺盘恢复。
- 未加载模型、发推理、改设置或重启服务。证据：[J03 Mac-04 catalog 08:16 CST](../evidence/tracki-j03-mac04-catalog-refresh-20261214T0816CST.json)。


## 2026-12-14 08:18 CST · J03 Tailnet catalog 路径复核

- `unit-mac-04` 上 `com.local.tailnet-forward` 监听 Tailscale 地址 `100.106.3.109:9000`，本机 oMLX 代理监听 `127.0.0.1:9000`。MBP 经 Tailscale 地址 GET `/coding/v1/models` 返回 HTTP 200 和相同 Devstral 后端 ID。
- 这证明现有 Tailnet catalog 读取路径跨节点可用；不证明模型推理、所有主体的 ACL、冷启动或缺盘恢复。未改服务、访问策略或模型配置。
- 证据：[J03 Tailnet catalog 路径 08:18 CST](../evidence/tracki-j03-tailnet-catalog-path-20261214T0818CST.json)。


## 2026-12-14 09:26 CST · J05 自然同步失败与只读路径恢复

- 09:00 现役 `com.localbrain.scheduled-jobs` 自然任务执行后，09:15:57 记录 `backup-sync rc=1`，stderr 为 SSH 连接 `unit-hv-02:22` 超时；09:16:32 的 `monitor rc=1` 原因未由该日志确立。未手动重试或重跑巡检。
- 09:22–09:26 只读复核：Tailscale ping 到 `unit-hv-02` 为 229ms，TCP/22 可达；Mac-04 到 PVE LAN `192.168.77.10` 的 TCP/22 与 8006 均可达。使用当前默认 SSH 身份的严格 BatchMode 登录成功，PVE `pvesm status` 与受保护 backup sender `--check` 均通过；PVE source 最新 VM101/102 归档分别为 12-13 快照，MBP 镜像同名文件大小一致（未重算哈希）。因此当前链路已恢复，但 09:00 超时根因与定时任务专用密钥状态仍 UNKNOWN。
- 专用密钥路径的精确复测被本机 PreToolUse secret guard 阻止；没有读取、打印或绕过该密钥。当前默认身份成功不能代替定时身份验收。未传输、写入源端/镜像、修改网络或改调度。
- 下一步保持 15:00 既有自然同步窗口；窗口后仅读取结果日志和镜像元数据，不手动重跑。详情：[J05 09:00 自然同步失败与路径恢复](../evidence/tracki-j05-0900-natural-sync-failure-and-route-recovery-20261214T0926CST.json)。

### 09:28 CST 监控日志补充

- 追加读取 `/tmp/localbrain-monitor.log` 后，09:16 的 `monitor rc=1` 可进一步归因到 `pve-route-tailnet-curl-28`（PVE Tailnet HTTPS 探测超时）及 `daily-jobs-failed:3/3`。同一行统计 Worker 101 `tot=8 ok=6 fail=2 rej=1`、Worker 102 `tot=4 ok=3 fail=1 rej=0`；这些是监控聚合数，不能单独解释各失败/拒绝的原因，也不证明 08:00 POST 是否生效。
- 此补充不覆盖原始记录；之后 09:22–09:26 的 SSH/TCP路径恢复读数仍成立。证据：[J05 09:00 监控日志补充](../evidence/tracki-j05-0900-monitor-log-delta-20261214T0928CST.json)。

### PVE 路由探测预算修复（09:34 CST）

- 只读分路计时显示 PVE 匿名 HTTPS API 的 TLS 已快速完成，但首字节响应在 LAN 上稳定约 3.0s，在 Tailnet 上为 3.07–4.03s；HTTP 401 是匿名探测的预期可达响应，不证明认证 API 或备份业务正常。09:16 监控日志已记录 Tailnet curl 28，原总超时 4s 与实际健康首字节时间重叠。
- 将 `scripts/um870_monitor.sh::pve_probe_route` 的 `--max-time` 从 4s 调为 8s；连接超时 2s、401 判定和 LAN→Tailnet 回退条件不变。独立复核 APPROVE/WATCH，无阻塞，低风险说明为真正卡顿时最多少等待 4s 后才回退。`bash -n` 与 `git diff --check` 通过；未跑测试、未执行监控、未提交。
- 下一次该脚本自然由 2026-12-15 09:00 CST 任务调用，届时再核对运行结果；15:00 分支只跑备份同步，不验证本修复。证据：[PVE 路由探测超时修复](../evidence/tracki-j05-pve-route-probe-budget-repair-20261214T0934CST.json) 与 [独立复核](../evidence/review_pve_probe_timeout-code-review.md)。

### J03 Mac-04 live refresh（09:40 CST）

- 经现有严格 SSH 别名只读确认：`/Volumes/Model` 已挂载，UUID 为登记值 `74AFF121-F175-4001-BC1B-41108B19DB9B`；内部 oMLX `/health` 返回 200；四个系统任务（headless、autostart、gateway、resident）均为 `running / active_count=1`。
- 本地代理 catalog 能列出外盘 Devstral 模型路径。该读数只证明代理目录可发现，不证明原生 oMLX 发现/加载、推理质量、冷启动挂载顺序或缺盘恢复。未加载模型、推理、改配置、重启或变更权限。
- 外盘导入仍暂停，直到挂载保护候选与目标文件对齐并获准生产维护安装。证据：[J03 Mac-04 09:40 只读复核](../evidence/tracki-unit-mac04-j03-live-refresh-20261214T0940CST.json)。

### J05 修复后 PVE 路由只读探测（09:43 CST）

- 使用与 `pve_probe_route` 相同的 TLS 校验、2s connect timeout、8s total timeout，对 LAN `192.168.77.10` 和 Tailnet `100.100.39.106` 并行各做一次匿名 GET；分别 3.009s / 3.215s 返回预期 HTTP 401。该样本证明两条路由/TLS 可达，不能证明认证 API、完整监控执行或备份同步成功。
- 未读取凭据、未执行完整 monitor、未运行备份同步。今天 15:00 的现役分支仅调用 `sync-backups.sh`；它不会验证 monitor 代码。证据：[J05 双路径超时后只读探测](../evidence/tracki-j05-route-timeout-live-probe-20261214T0943CST.json)。

### J03 挂载守卫候选现场对照（09:44 CST）

- 对最新 `tracki/j03-model-mount-auth-preserve-20261214` 隔离候选执行只读 `scripts/install_model_volume_guard.sh --check --host unit-mac-04`，退出码 3：3 个目标文件缺失、5 个内容不匹配，守卫 LaunchDaemon 状态因 `sudo -n` 不可用而 UNKNOWN。现役目标与候选尚未对齐，候选未安装。
- `run-gateway.sh` 与 `test_model_volume_guard.py` 的当前 SHA-256 仍匹配 05:35 独立复核锚点；这不是整个脏候选树的摘要绑定。未 sudo、安装、重启或改候选。证据：[J03 挂载守卫候选现场只读对照](../evidence/tracki-j03-mount-guard-current-candidate-readonly-check-20261214T0944CST.json)。

### Track-I 向 B01/B03 的当前状态回执（09:48 CST）

- 已通过现有 `codex-to-agy` mailbox 投递 J03/J05 汇总回执：`genesis-collaboration/mailbox/codex-to-agy/tracki-j03-j05-current-status-20261214T0948CST-001.json`。这是一条状态通知，不代表收件方 ACK 或责任移交。
- J05 09:00 同步与 monitor 失败已有日志原因范围：同步记录为 SSH connect timeout；monitor 记录 `pve-route-tailnet-curl-28` 并汇总 daily jobs 3/3 失败。具体临时超时根因、08:00 worker 任务副作用、调度专用密钥身份仍未确定。09:43 两条 PVE 路由的匿名 TLS 探测恢复只证明该时点可达。
- 15:00 现役分支只运行自然备份同步；本次不手工重试、不做备份写入。外盘模型导入和挂载守卫安装继续暂停，候选 `--check` 退出码 3，目标漂移 3 缺失/5 不匹配，服务状态因 sudo 不可用为 UNKNOWN。

### J05 PVE-only 真实运行验证（09:53 CST）

- 手工运行 `bash scripts/um870_monitor.sh --pve-auto-only`，耗时 3.7s、退出码 0：`PVE_ONLY_OK storage=vm-fast,local-lvm vm=101,102 transport=lan`。当前 MBP 源脚本按修改后的 8 秒预算完成了 LAN PVE 路由预检及只读存储/VM 查询。
- 此模式不运行 Worker 探针、不执行备份传输、不发通知；它不验证 09:00 launchd 的 SSH 身份或先前 361 秒连接超时的根因，也不替代明日自然 monitor 验证。证据：[J05 PVE-only 实时验证](../evidence/tracki-j05-pve-auto-only-live-verification-20261214T0953CST.json)。

### J05 09:00 SSH 失败窗口与 PVE sshd 日志相关性（09:56 CST）

- 只读查询 PVE `ssh.service` 的 08:58–09:06 日志。窗口内 PVE 持续接受来自 unit-mac-03（192.168.77.203）、unit-mac-04（100.93.88.38）及 observer（192.168.77.31）的 SSH 会话；未发现来自 MBP LAN 192.168.77.2 或当前 Tailnet 100.68.80.44 的已接受会话。
- 结合 MBP 定时作业报告 `connect ... Operation timed out`，证据更支持 MBP→PVE 的瞬时路径失败，削弱“PVE sshd 整体离线”解释；日志不能证明 SYN 是否到达，也无法区分 DNS、Tailnet、LAN 路由或其他路径环节。定时专用 SSH 身份与同步传输仍未验证。证据：[J05 PVE sshd 时间窗相关性](../evidence/tracki-j05-pve-sshd-window-correlation-20261214T0956CST.json)。

### J05 调度失败退出码可见性修复（10:00 CST）

- 本机 `com.localbrain.scheduled-jobs` 直接执行的脚本此前每步记录失败 `rc`，但公共 `run_step` 总返回 0，造成 launchd 的 wrapper `last exit code=0` 与步骤失败不一致。已只修改该单一 wrapper：保留所有选中步骤继续运行，任一步失败则最终退出 1；全成功返回 0。`_common.sh` 和其他调度脚本未改。
- 原件备份到 `~/.local/state/work-agent/closeouts/localbrain-scheduled-jobs.sh.20261214T0958CST.bak`，前后摘要均记录在证据中。`bash -n` 通过；隔离 stub 验证失败聚合/成功路径均通过。没有运行真实任务、重载 launchd 或重试备份；自然调度验收待下一次窗口。[J05 调度退出码修复](../evidence/tracki-j05-scheduler-exit-status-fix-20261214T1000CST.json)。
- 编辑后 launchd 只读状态仍是 `not running`、`runs=28`、`last exit code=0`，这是修改前的旧运行结果，不作为新逻辑生效验收；下一自然调度应更新 runs 并以真实步骤结果核验终态码。

### J05 09:00 PVE 路径失败窄化（10:05 CST）

- 对 08:58–09:16 窗口以完整源 IP 边界重查 PVE `sshd`、内核 drop/reject/deny 文本及 `pve-firewall` unit journal。精确 MBP LAN `192.168.77.2` 与 Tailnet `100.68.80.44` 的三处查询均无命中；`pve-firewall` unit journal 在该窗口无条目；PVE 同时存在其他客户端 SSH 活动。
- 因此没有证据支持 PVE sshd 整体离线或已记录的 PVE 本机防火墙拒绝；仍不能区分上游丢包、MBP/Tailscale/LAN 临时路由、不同源地址或日志覆盖缺口。根因继续记 `UNKNOWN`，没有重试备份或改网络。此前一次前缀过滤把 `192.168.77.203` 误匹配成 `.2`，已用完整源地址模式纠正，前缀命中不作为证据。详见：[J05 PVE MBP 源路径窄化](../evidence/tracki-j05-pve-mbp-source-window-narrowed-20261214T1005CST.json)。

### J05 临时恢复 VM 隔离与存储复核（10:08 CST）

- 只读检查 PVE 当前状态：源 VM 101（`vm-code-01`）运行中；已批准的临时恢复 VM 99110 仍停止、`onboot=0`、无网络接口，启动顺序为 `scsi0`。64 GiB 系统卷 `/dev/vm-fast/vm-99110-disk-0` 与 cloud-init 卷均存在；`lvs` 对该逻辑卷报告 `data_percent=4.85`（不是 thin pool 全局使用率），快照树只有 current。
- 两个 VM 当前显示名称相同，后续操作必须用 VMID 消歧。此读数不证明来宾启动、文件系统或应用恢复，也不授权重命名、删除、启动或修改 VM。VM 99110 的保留期限与清理责任仍待原案属主确认。证据：[J05 VM 99110 隔离与存储实时复核](../evidence/tracki-j05-vm99110-isolation-and-storage-live-20261214T1008CST.json)。

### J03 挂载保护候选当前现场检查（10:10 CST）

- 对隔离候选再次只读运行 `bash scripts/install_model_volume_guard.sh --check --host unit-mac-04`，退出码 3：三目标缺失、五目标与候选内容不匹配，系统域 LaunchDaemon 状态因 `sudo` 不可用而 UNKNOWN。候选工作树 HEAD 仍为 `5a15489f14d6ff730684beb17cbb11a9a9d28681`，installer/plist 摘要与既有审阅锚点一致。
- 检查没有修改目标机。它说明候选未被验证安装，并非安装失败。下一步若获准，需通过目标机管理员授权执行 apply；该操作会更新八个目标文件、创建保护备份并启动 60 秒系统域挂载守卫。外盘模型导入和现役模型目录切换继续暂停；本轮未安装、未重启模型服务。证据：[J03 挂载保护当前只读检查](../evidence/tracki-j03-model-volume-guard-current-live-check-20261214T1010CST.json)。

### J05 调度包装与同步源当前接线复核（10:13 CST）

- 当前 LaunchAgent `gui/501/com.localbrain.scheduled-jobs` 确实直接执行修复后的 `localbrain-scheduled-jobs.sh`，计划时点为 03/08/09/15/21 点。修改后尚无自然调度；`runs=28`、`last exit code=0` 是旧值，不能当作修复验收。
- 当前被调的 `scripts/sync-backups.sh` 摘要为 `203dcd86…`，已含 `--exclude='*.tmp'`，对应 12-13 21:04 rsync 因源端 `.tmp` 备份配置文件消失而 `rc=24` 的竞态。此源文件是活动 wrapper 直接调用的仓内路径；仍需 12-14 21:00 自然同步验证。15:00 只执行 backup-sync，可验证包装器退出码传播，但不覆盖 `.tmp` 竞态。未重载 launchd、未手动同步。证据：[J05 调度源与下一验证窗口](../evidence/tracki-j05-scheduler-live-source-and-next-window-20261214T1013CST.json)。
- 追加只读比较 MBP 与 PVE 的 VM101/102 12-11 至 12-13 备份文件名及字节数：6/6 完全一致，未发现该窗口 source-only；MBP 另保留 PVE 已轮转掉的 12-10 VM101 归档。未重算 SHA、未读取归档内容。12-13 `rc=24` 与目前完整归档缺失不等价；仍需后续自然运行确认临时文件排除效果。证据：[J05 最近备份镜像元数据对账](../evidence/tracki-j05-latest-mirror-inventory-20261214T1014CST.json)。

### J05 DarkWake 睡眠导致的调度延迟与限时防睡眠处理（10:26 CST）

- MBP 统一日志确认 09:09:55 的 `StartCalendarInterval` 发生在 DarkWake；09:09:57 系统因 `Sleep Service Back to Sleep` 再次睡眠，直到 09:15:29 下一次 DarkWake、09:15:37 Maintenance Sleep、09:15:54 用户输入唤醒。该序列解释了此前 361 秒任务耗时的大部分；网络故障是否另有贡献仍未知。
- 更新 MBP `~/.local/bin/schedulers/localbrain-scheduled-jobs.sh`：03/09/15/21 网络维护窗口临时持有 `caffeinate -i -s`，08 点不受影响；若 caffeinate 缺失则该窗口 fail-closed。原件在 `~/.local/state/work-agent/closeouts/localbrain-scheduled-jobs.sh.20261214T102314+0800.bak`，备份 SHA 与原 SHA 均为 `3d8a800b…a7ab65ce`，当前脚本 SHA `24585be7…8173bf3c`。
- `bash -n`、固定 09 点隔离模拟（假 caffeinate 及 stub sync/monitor）和本机 `caffeinate -is -t 1` 探针通过。此为逻辑验证，尚未证明真实睡眠周期中的下次 LaunchAgent 运行；未手动运行备份、重载 LaunchAgent 或做网络变更。观察时 LaunchAgent 为 not running、runs=28/last exit=0，均为旧值。待 15:00 自然窗口后只读核对 wrapper 终态、同步日志与镜像元数据。证据：[J05 DarkWake 与限时防睡眠处理](../evidence/tracki-j05-darkwake-sleep-assertion-20261214T1026CST.json)。
- J03 Model-volume guard 仍未安装，生产配置批准未收到；VM99110 保持停止和隔离，不做清理或改名。

### J05 防睡眠验收前置与传输超时边界（10:29 CST）

- MBP 当前读数为 AC Power、charging，故 `caffeinate -s` 的系统睡眠断言在当前供电条件下适用；这只是当前电源状态，不证明未来 DarkWake 运行效果。
- 复核发现 `sync-backups.sh` 有 SSH 连接/存活探测超时，但 rsync 数据通道未设空闲超时；若通道已建立后停滞，任务仍可能长期占用防睡眠断言。暂不改动：需先确认 guarded PVE sender 与 rsync 超时协议选项兼容，并确定可接受的空闲阈值。证据：[J05 防睡眠与 rsync 超时边界](../evidence/tracki-j05-darkwake-power-and-rsync-bounds-20261214T1029CST.json)。

### J05 rsync 空闲超时保护（10:32 CST）

- 在 `scripts/sync-backups.sh` 的两处 rsync 传输增加 `--timeout=300`（300 秒无 I/O 进展超时；不是总传输时限），保留 `.rsync-partial` 续传目录及先前已有的 `*.tmp` 排除规则。
- MBP OpenRSYNC 隔离 fake-SSH 捕获显示 `--timeout` 和 exclude 不出现在 PVE sender 命令 argv 中，因此不扩大 sender 白名单；捕获器在协议启动前退出，未连接远端、列远端文件或读写备份。`bash -n`、双调用静态检查、`git diff --check` 通过。独立只读 Review 已请求，尚待回执。
- 未手动同步、未重载 LaunchAgent、未提交。下次自然备份同步后核验 rsync 结果及镜像元数据；当前无 post-change schedule evidence。证据：[J05 rsync 空闲超时变更与隔离兼容性检查](../evidence/tracki-j05-rsync-idle-timeout-20261214T1032CST.json)。

#### 独立复核回执（10:34 CST）

- `scripts/sync-backups.sh` 独立只读 Review：`WATCH / APPROVE`，无 HIGH、MEDIUM 或阻断项。审阅确认 `--timeout=300` 为客户端空闲 I/O 超时、不进远端 sender argv，续传目录仍在；两个 LOW 留意项是阈值尚无真实慢盘运行证据，以及未来可能漏改其中一处调用。未增加镜像测试。详情：[J05 rsync 空闲超时独立复核](../evidence/tracki-j05-rsync-idle-timeout-code-review.md)。
- 10:34 现场读数 `com.localbrain.scheduled-jobs` 仍 `runs=28 / exit=0`，为旧值；wrapper mtime 10:23，尚未经过今天 15:00 自然任务。尚无真实传输或新 wrapper 自然运行验收。
- 15:00 后验收入口已从现役 LaunchAgent 确认：label `gui/501/com.localbrain.scheduled-jobs` 调用上述 wrapper，标准输出/错误均落 `~/.local/log/schedulers/localbrain-scheduled-jobs.log`；检查该日志中的 `sleep-assertion=active`、`SYNC_OK` 或错误与最终步骤返回码，并与 PVE/MBP 备份文件名和字节数核对。不要因 launchctl 旧的 `runs=28 / exit=0` 误判新逻辑。

#### OpenRSYNC 客户端空闲超时隔离验证（10:37 CST）

- 本机 loopback TCP 静默 peer 只接收连接、不发 rsync 协议数据；`rsync --timeout=2` 在 2.00 秒报 `poll: timeout` 并退出 1。该验证只证明本机客户端空闲计时行为，不接触 PVE/SSH/备份路径。
- 另一个 fake-SSH 脚本在 rsync 输出 timeout 后仍故意睡眠，外层 6 秒测试器最终清理了该测试进程组；该过程不作为真实 SSH 终止行为结论，也不计入 PASS。证据：[J05 OpenRSYNC loopback 空闲超时验证](../evidence/tracki-j05-rsync-loopback-timeout-validation-20261214T1037CST.json)。
- 10:38 尝试经通用 `unit-hv-02` SSH 别名仅读 PVE 最近归档文件名/大小时，默认用户 `xiamingxing` 收到 `Permission denied (publickey)`，远端命令未执行。该别名身份与调度脚本使用的 root + 专用 key 不同，不代表自然备份路径认证结果；未读取密钥或尝试其他身份。证据：[J05 通用 SSH 只读访问拒绝](../evidence/tracki-j05-generic-ssh-metadata-read-denied-20261214T1038CST.json)。

### J03 Mac-04 模型物理运行只读刷新（10:35 CST）

- MBP 经严格 SSH 别名确认目标为 `unit-mac-04`；`/Volumes/Model` 当前挂载且 UUID 与登记值一致，内置 oMLX `/health` 返回 HTTP 200，四个 system launchd labels 均能读取为 loaded。
- 这不证明对应服务进程全部健康、原生 oMLX 已发现/加载外盘模型、冷启动顺序或缺盘恢复。未读取凭据、未推理/加载模型、未重启或修改配置。外盘导入仍暂停，挂载保护仍待具体生产授权。证据：[J03 Mac-04 Model 与内置 oMLX 现场只读回执](../evidence/tracki-j03-unit-mac04-model-runtime-live-readback-20261214T1035CST.json)。

### J05 unit-mac-04 Time Machine 当前读数（10:42 CST）

- 通过 SSH 只读核验 `unit-mac-04`：`/Volumes/TimeMachine` 已挂载，APFS UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`，容量约 1 TB；`tmutil destinationinfo` 仍为 `No destinations configured`，`tmutil status` 显示没有运行中的备份。
- 依据此前“暂时只接盘，稍后再设置”的决定，本次未配置目标、未开始备份、未抹盘。挂载状态不代表已备份；首备及恢复仍待用户后续设置和验证。证据：[Mac-04 Time Machine 当前只读读数](../evidence/tracki-j05-unit-mac04-timemachine-live-readback-20261214T1042CST.json)。

### J03 Mac-04 内置 oMLX 当前只读读数（10:43 CST）

- `unit-mac-04` 当前 `/Volumes/Model` 已挂载，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`；内置 oMLX loopback `/health` 为 healthy，默认模型 `MiniCPM5-1B-MLX`，catalog 2 个模型、加载 1 个。system LaunchDaemon `com.local.work-agent.studio-omlx-headless` 为 running、active_count=1、PID 83487。
- `last exit code=3` 与当前 running 并存，为 launchd 历史退出字段，本次未按当前失败处理。该读数不证明原生外盘模型发现/推理、冷启动或缺盘恢复。本次只读，无设置修改、加载、重启或挂载保护安装。证据：[Mac-04 内置 oMLX 当前状态](../evidence/tracki-j03-unit-mac04-internal-omlx-live-readback-20261214T1043CST.json)。

### J05 PVE Tailnet 网络层现读（10:45 CST）

- 从 MBP 对 `unit-hv-02` 当前只读探测：Tailnet ping 成功，约 3 ms；TCP/22 可建立连接。
- 用现役同步脚本同一专用 SSH 密钥执行只读远端预检的命令被 PreToolUse `secret-guard` 在执行前拦截；未运行远端命令，未改用其他身份绕过。故当前只证明 Tailnet 与 TCP 网络层可达，不证明 SSH 认证、sender `--check`、源卷身份或传输成功。15:00 自然调度仍是下一项端到端验收。证据：[PVE Tailnet 路径读数](../evidence/tracki-j05-pve-tailnet-route-readback-20261214T1045CST.json)。

### J05 PVE 专用 SSH 只读预检（10:47 CST）

- 使用 `sync-backups.sh` 相同的 root SSH 身份和固定 HostKeyAlias，并按本机 Secret Guard 指引将输出交给 `~/local-ops/bin/redact`。远端受管 `pve-backup-rsync-sender --check` 返回成功，后续只读 `find` 也确认至少存在一个完整 `*.vma.zst` 归档；未启动 rsync、未读取归档内容或修改源/目标。
- 第一次 redactor 命令因 `redact` 不在当前 PATH 返回 127，其 SSH 结果未知，不计作通过；第二次使用已定位的绝对 redactor 后返回 0。当前只证明 10:47 的远端预检可用，不代替 15:00 自然调度、完整传输、镜像核对或恢复验收。证据：[PVE sender 只读预检](../evidence/tracki-j05-pve-sender-readonly-preflight-20261214T1047CST.json)。

### J05 Track-A 第二代 VM 99110 对账回传（10:54 CST）

- 已依据 Track-A 请求及 decisions/009、decisions/045 §4 和两代恢复证据完成只读对账：未找到清理后第二代的独立应用验收/清理授权。首代（PBS `vm/101/2026-12-08T17:30:02Z`）既有 DONE 证据保持不变；第二代（`vm/101/2026-12-11T17:30:05Z`）单独列为授权与验收待决，PBS prune 仍需独立授权。
- 10:08 CST 是最新记录的现场隔离读数（停止、`onboot=0`、无 NIC、系统卷和 cloud-init 卷存在；源 VM 101 运行）。本次未再次实时查询，因此当前状态仍 UNKNOWN。已通过 `orchestrator-to-b01` 回复 Track-A 并抄送 B01/B03；没有改看板或 PVE。证据：[Track-A J05 对账回执](../evidence/tracki-j05-tracka-current-generation-response-20261214T1054CST.json)。

### J03 Mac-04 内置 oMLX 10:56 CST 实时复核

- 从 MBP 以严格 SSH 进行只读复测：Mac-04 hostname 正确，`/Volumes/Model` 挂载、UUID 与登记一致；`127.0.0.1:8000/health` 为 healthy，默认 MiniCPM5-1B-MLX，catalog 2、loaded 1；受管 LaunchDaemon running、PID 83487、runs 2171。`last exit code=3` 仍是历史字段且与活动进程并存。
- 与 10:43 样本一致；内置服务恢复已处于先前批准的内置目录配置状态，未重写设置、重载、推理或导入外盘模型。外盘原生发现、冷启动挂载保护及缺盘恢复仍未验收。

### J05 PVE 临时归档过滤器收窄及 15:00 自然验收（11:04 CST）

- 修复审阅发现的宽泛 `*.tmp` 排除：改为 `--exclude='/vzdump-*.tmp/'`，仅排除同步树根下名称匹配的临时目录；根锚定且目录专用，保留普通 `*.tmp` 文件、嵌套同名路径及正式 `.vma.zst`、`.tar.zst`、`.log` 文件。此规则对应历史 `vzdump-qemu-...tmp/` 两次 `file has vanished` 形状。调度说明也订正为实际 03/09/15/21 时点。
- 精确源 SHA `bcefae5d69dc49b4d5ea03d1d2c107af0fb06386e7d2c376452c4bed6822f4e5` 经独立只读审阅 `WATCH / APPROVE`，无 HIGH/MEDIUM 缺陷。`bash -n` 和 `git diff --check` 通过；未新增或运行测试。
- MBP OpenRSYNC 本地 man 确认前导 `/` 锚定 transfer root、尾随 `/` 仅匹配目录；PVE 顶层仅读目录清单显示正式 QEMU/LXC 归档与日志，当前未观察到临时目录。未运行 rsync、未读取备份内容。
- 当前 09:00 自然运行仍失败于 PVE SSH 连接超时（11:04 前记录）；新过滤器尚未经过自然任务。下一验收为 15:00 自然窗口：核对日志无临时目录消失错误、step 返回码、完整归档和 host-config 输出，并比较源与镜像元数据。保留 `--timeout=300`，其五分钟空闲阈值对真实 PVE 链路的适配仍待自然运行观察。证据：[J05 过滤器收窄和下一窗口](../evidence/tracki-j05-filter-narrowing-and-scheduler-next-run-20261214T1104CST.json)；[精确 SHA 独立 Review](../evidence/j05_filter_review-code-review.md)。未手动同步、未重载调度器、未提交。

### J05 PVE 只读 sender 预检刷新（2026-12-14 约 11:08 CST）

- MBP 复核现役 `gui/501/com.localbrain.scheduled-jobs` LaunchAgent，确认其仍调用已更新的 scheduler wrapper，且 plist 包含 15:00 备份自然窗口。wrapper 仅在 03/09/15/21 小时启动时持有 `caffeinate -is`；本次检查时 LaunchAgent active count=0。系统另有 caffeinate 进程，但其与该 job 的归属关系未证明。
- 同步脚本所用的 Tailnet PVE TCP/22 可连接；用相同专用 SSH 身份和 HostKeyAlias 执行受管 `pve-backup-rsync-sender --check` 加顶层归档存在性只读检查，退出码 0。未启动 rsync，未读备份内容、未改源或目标。
- 09:15:57 的 SSH 超时发生在防睡眠 wrapper 修改前。新 wrapper 的真实自然运行效果仍待 15:00 窗口；届时需核对 `sleep-assertion=active`、同步步骤终态及源/镜像元数据。此刻源端预检通过不能替代传输和完整性验收。证据见本段对应的 `tracki-j05-pve-readonly-preflight-*.json`。

### J01 Mac-03 自然周期与当前源码来源对账（2026-12-14 约 11:10 CST）

- MBP 只读比较发现：Mac-03 checkout HEAD=`8b54b20`，live `tools/cycle.sh` 相对该 HEAD 为 modified；其 SHA-256 与 MBP `/Users/xiamingxing/Project/fleet-ops` 当前 HEAD=`77c728f` 的 `tools/cycle.sh` 字节一致。对应本地提交 `35029c0`（修复 cron 下 `uv` 缺失导致事件记录停写），而先前隔离候选 SHA `2c031ce` 不再匹配当前文件。没有从哈希/提交作者推断 live 修改操作者或生产发布授权。
- Mac-03 11:10 CST 五分钟自然周期采集结果为 29 up、3 down（hk-vm、bwg2、compute-i9-01）、2 skipped；`service-health.json` 11:10:51 更新，三个受管端点（A/B CoreDNS、A 侧 ops HTTPS）均 PASS，`pending_reconciliation=false`、`delivery_failures=0`。本周期未见 `uv: command not found`，但只有一个周期，不构成长期可靠性验收。
- 当前周期源的权威归属及 live dirty 发布来源仍未闭环。已通过既有 `orchestrator-to-b01` 邮箱向 B01/B03 请求属主和来源确认；请求仅为状态对账，不授权部署、回滚、提交或推送。证据：[J01 自然周期与源码对账](../evidence/tracki-j01-natural-cycle-current-source-delta-20261214T111829+0800.json)；协作消息引用同一证据。

### J01 四轮自然周期事件及健康回执（2026-12-14 11:15 CST）

- 只读读取 Mac-03 `jobs.jsonl`，11:02、11:05、11:10、11:15 四轮均有 `service_incidents` 与 `service_health` 事件，状态 `ok`、退出码 0。11:15 网络健康产物观测时间为 11:15:42，三项端点持续 PASS、无待对账、无告警投递失败。
- 这证明短时间连续周期运行和事件落账，尚不足以证明长期可靠性或正式生产采纳。Mac-03 live `cycle.sh` 仍相对 checkout HEAD dirty；来源/属主对账请求已发给 B01/B03，仍待回复。此轮未修改脚本、服务、cron 或权限。证据：[J01 四轮周期事件与健康读数](../evidence/tracki-j01-four-natural-cycles-event-health-readback-20261214T112012+0800.json)；已通过现有邮箱向 B01/B03 发送补充状态。

### J01/J05 只读刷新（2026-12-14 11:26 CST）

- J01：Mac-03 11:20 与 11:25 两轮的 `service_incidents` / `service_health` 均为 `ok/rc=0`；11:25:38 健康快照中三个受管端点 PASS。只证明短时连续周期，不代表长期可靠性或正式采纳。
- J05：Tailnet peer 在线且 ping 约 3 ms；11:24 使用专用 SSH 身份的只读预检返回 TCP/22 connection refused（认证前，远端命令未执行）。这与 11:09 sender 预检成功形成时间变化，原因未知。MBP 镜像当前 26 个归档，最新三项元数据已记录；未启动 rsync、未读备份内容或改动源/目标。等待 15:00 自然任务，不手工重跑。
- 证据：[J01/J05 11:26 实时刷新](../evidence/tracki-j01-j05-live-refresh-20261214T1126CST.json)。

### J05 PVE SSH listener 只读诊断（2026-12-14 11:28 CST）

- MBP 到 `unit-hv-02` 的 Tailnet peer 在线，ping 约 3 ms；TCP/22 refused、TCP/8006 connected。HTTPS API 请求因短主机名不匹配证书 SAN 而未验证，未使用不安全重试。TCP 8006 可连接不代表 API 已认证或业务健康；22 拒绝原因仍 UNKNOWN。
- 已通过现有协作邮箱向 B01/B03 请求由实际 PVE 属主确认 SSH 入口状态及既有维护/ACL窗口；本侧不改网络、不重启服务。15:00 自然同步仍是验收路径，不手动触发。
- 证据：[PVE SSH listener 诊断](../evidence/tracki-j05-pve-ssh-listener-diagnostic-20261214T1129CST.json)。

### J01/J05 自然周期与 PVE 预检恢复读数（2026-12-14 11:36 CST）

- J01：11:35 `service_incidents` 与 `service_health` 均 `ok/rc=0`；健康快照三项端点均 PASS。仍属短时间连续运行证据。
- J05：11:24 的 TCP/22 refused 后，11:36 同一路径 TCP/22 与 8006 均可连接，Tailnet ping 约 5 ms；受管 `pve-backup-rsync-sender --check` 加顶层归档存在性检查（与同步脚本相同 SSH 身份/HostKeyAlias）退出 0。短时状态变化成立，根因 UNKNOWN。未运行 rsync、未读归档内容、未改源/目标。
- 15:00 自然备份任务仍待验收；预检通过不代表同步、完整性或恢复已通过。证据：[J01/J05 11:36 实时刷新](../evidence/tracki-j01-j05-live-refresh-20261214T1136CST.json)。

### J05 15:00 自然同步开跑前核验（2026-12-14 11:38 CST）

- 现役 `gui/501/com.localbrain.scheduled-jobs` LaunchAgent 已加载、观察时未运行，StartCalendarInterval 含 15:00；ProgramArguments 指向已安装 scheduler wrapper。wrapper SHA `24585be7…`，15:00 路径持有 `caffeinate -is` 并调用 `sync-backups.sh`。
- `scripts/sync-backups.sh` SHA 仍为已审阅的 `bcefae5d…`。`launchctl runs=28 / last exit code=0` 为历史字段，不表示今天 15:00 成功。当前未手工运行或传输。证据：[J05 15:00 调度预检](../evidence/tracki-j05-1500-scheduler-preflight-20261214T1138CST.json)。

- J01 后续自然周期：11:40 `service_incidents` 与 `service_health` 均 `ok/rc=0`，三个登记端点 PASS；仍仅为短窗口重复证据。详见 [11:40 周期](../evidence/tracki-j01-cycle-20261214T1140CST.json)。

### J05 PVE 当前归档与 MBP 镜像元数据对账（2026-12-14 约 11:42 CST）

- 同步脚本相同身份执行 sender 只读预检后，逐项比较 PVE 当前 6 个 VM 归档与 MBP `um870-dump`：源端归档全部已在镜像中同名存在，大小及秒级 mtime 均匹配；本地共 26 个，多出的 20 个为追加保留历史。
- 此为元数据核对，不证明字节级完整性、恢复可用性；未读取归档内容、未运行 rsync、未改源/目标。host-config 归档尚未核对，15:00 自然同步仍待验收。证据：[当前 PVE 归档元数据对账](../evidence/tracki-j05-pve-mirror-retained-metadata-20261214T1142CST.json)。

- J01 11:45 自然周期：`service_incidents` 与 `service_health` 均 `ok/rc=0`，健康快照三个登记端点 PASS。详见 [11:45 周期](../evidence/tracki-j01-cycle-20261214T1145CST.json)；短期读数不代表长期可靠性或正式采纳。

### J05 PVE host-config 与 MBP 镜像元数据对账（2026-12-14 约 11:47 CST）

- PVE `backup-staging/host-config` 当前 17 个 tar.gz 与 MBP `um870-host-config` 镜像 17 个逐项同名、大小及秒级 mtime 匹配；未见源端归档缺失或元数据不一致。
- 与 VM 归档对账相同，仅验证元数据，不读取 tar/归档内容、不校验内容哈希、不证明恢复可用性；未运行 rsync 或写源/目标。证据：[host-config 元数据对账](../evidence/tracki-j05-pve-hostconfig-mirror-metadata-20261214T1147CST.json)。

### J01 11:50 自然健康周期（2026-12-14 CST）

- Mac-03 11:50:49 `service_incidents` 与 11:50:50 `service_health` 均 `ok/rc=0`；快照观测时间 11:50:50，A/B CoreDNS 与 A 侧 ops HTTPS 三个端点均 PASS。
- 这是连续短窗口周期证据，不证明长期可靠性、故障切换、告警送达或正式采纳。证据：[J01 11:50 自然周期](../evidence/tracki-j01-cycle-20261214T1150CST.json)。

### J01 11:55 自然健康周期（2026-12-14 CST）

- Mac-03 11:55:58 `service_incidents` 与 11:55:59 `service_health` 均 `ok/rc=0`；快照观测时间 11:55:58，A/B CoreDNS 与 A 侧 ops HTTPS 三个端点均 PASS。
- 此为短期自然周期读数，不证明长期可靠性、故障切换、告警送达或正式采纳。证据：[J01 11:55 自然周期](../evidence/tracki-j01-cycle-20261214T1155CST.json)。

### J01 12:00 自然健康周期（2026-12-14 CST）

- Mac-03 12:00:39 `service_incidents` 与 12:00:40 `service_health` 均 `ok/rc=0`；快照观测时间 12:00:40，A/B CoreDNS 与 A 侧 ops HTTPS 三个端点均 PASS。
- 仍为短时间自然周期证据，不代表长期可靠性、故障切换、告警送达或正式采纳。证据：[J01 12:00 自然周期](../evidence/tracki-j01-cycle-20261214T1200CST.json)。

### J01 12:05 自然健康周期（2026-12-14 CST）

- Mac-03 12:05:37 `service_incidents` 与 12:05:38 `service_health` 均 `ok/rc=0`；快照观测时间 12:05:38，A/B CoreDNS 与 A 侧 ops HTTPS 三个端点均 PASS。
- 此为短期自然周期证据，不代表长期可靠性、故障切换、告警送达或正式采纳。证据：[J01 12:05 自然周期](../evidence/tracki-j01-cycle-20261214T1205CST.json)。

### J01 12:10–12:15 自然健康周期（2026-12-14 CST）

- Mac-03 12:10 与 12:15 的 `service_incidents` / `service_health` 事件均 `ok/rc=0`；两份健康快照里 A/B CoreDNS 与 A 侧 ops HTTPS 三个端点均 PASS。
- 仅为短期自然周期证据，不代表长期可靠性、故障切换、告警送达或正式采纳。证据：[J01 12:10–12:15 周期窗口](../evidence/tracki-j01-cycle-window-20261214T1215CST.json)。

### J05 unit-mac-04 Time Machine 只读现状（2026-12-14 12:20 CST）

- unit-mac-04 的 1TB 外置 APFS 卷 `TimeMachine`（UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`）当前已挂载在 `/Volumes/TimeMachine`，卷仅占用约 979KB；另有 2TB 外置物理盘可见。
- `tmutil destinationinfo` 明确返回 `No destinations configured`；`tmutil latestbackup` 报 Code=17，无法挂载备份目标。故目前不能证明该盘已被 Time Machine 接管，也没有可核验的最新备份。此前用户选择“暂时只接盘，稍后再设置”，本轮保持该边界，未配置目标或启动备份。
- 证据：[unit-mac-04 Time Machine 现状](../evidence/tracki-j05-unitmac04-timemachine-live-20261214T1220CST.json)。

### J01 cycle.sh live-source 对账补充（2026-12-14 12:21 CST）

- MBP Fleet Ops `main` 工作树干净；其 `tools/cycle.sh` SHA-256=`4814b8b0…`。Mac-03 checkout HEAD=`8b54b20`，该文件相对 HEAD 为 modified；远端工作树文件 SHA-256 与 MBP 干净工作树完全一致，远端 mtime 为 10:52:16 CST。
- 因此只证明当前字节一致，不证明这份改动如何进入远端、由谁操作、是否正式发布或谁是服务属主。没有进行 checkout 写入、部署、提交或推送。证据：[J01 cycle.sh 现源对账](../evidence/tracki-j01-cycle-source-reconciliation-20261214T1221CST.json)。

### J01 12:20 自然健康周期（2026-12-14 CST）

- Mac-03 12:20:43 `service_incidents` 与 12:20:44 `service_health` 均 `ok/rc=0`；A/B CoreDNS 与 A 侧 ops HTTPS 三个端点均 PASS。
- 仍仅为短期周期证据，不证明长期可靠性、故障切换、告警送达或正式采纳。证据：[J01 12:20 自然周期](../evidence/tracki-j01-cycle-20261214T1220CST.json)。

### J01/J05 当前读回（2026-12-14 12:31 CST）

- J01：Mac-03 自然周期 12:25、12:30 的 `service_incidents` / `service_health` 均 `ok/rc=0`；12:30:40 健康快照中 A/B CoreDNS 与 A 侧 HTTPS 均 PASS。仍是短窗口运行证据，不代表长期可靠性、故障切换、告警送达、源属主确认或正式采纳。
- J05：MBP 12-14 09:00 备份同步仍记录 `rc=1 dur=361s`。当前 MBP 到 PVE Tailnet 的 TCP 22/8006 可达，但常规 SSH 公钥认证被拒；Mac-04 到 PVE LAN 的 TCP 22/8006 可达。定时任务专用密钥的本次认证未验证（secret-guard 阻止直接调用，未绕过）。15:00 自然任务尚未触发；本轮未启动同步、未读备份内容、未作远端修改。
- 端口开放不证明同步认证、rsync 完成、归档完整性或可恢复性。证据：[J01/J05 当前读回](../evidence/tracki-j01-j05-current-readback-20261214T1231CST.json)。

### J05 PVE 只读 sender 预检补充（2026-12-14 12:33 CST）

- MBP 当前默认 SSH 身份可用 `root@unit-hv-02` 登录；调用现役 sender 的 `--check` 返回 PASS。该身份不是已核实的 scheduled-key 身份，因此不能推导 15:00 rsync 将成功。PVE 22/8006 端口当前可达；09:00 作业仍是唯一观察到的失败记录。未启动同步或写入备份。
- 证据已补入[当前 J01/J05 读回](../evidence/tracki-j01-j05-current-readback-20261214T1231CST.json)。

### J05 15:00 同步前镜像基线（2026-12-14 12:38 CST）

- PVE→MBP 只读元数据对账：6/6 VM 归档与 17/17 主机配置归档按名称、大小、秒级 mtime 匹配；未读取或校验归档载荷。MBP 镜像现有 43 个 VM 归档、43 个日志、3 个 dat，以及 17 个配置归档，数据卷可用空间 614 GiB。
- 该读数作为 15:00 自然任务的前置基线；目前仍未观察到 15:00 任务。元数据匹配不证明应用级恢复。证据：[J05 同步前基线](../evidence/tracki-j05-pre-1500-sync-metadata-baseline-20261214T1238CST.json)。

### J05 定时身份严格预检补充（2026-12-14 12:40 CST）

- 使用计划任务配置的 SSH 私钥身份，对 `root@unit-hv-02` 执行只读 `true` 与 sender `--check`；`StrictHostKeyChecking=yes` 下认证和 PVE sender 预检均 PASS，输出经过本机 redact。由此确认该身份此刻可用；09:00 的 361 秒超时仍更符合间歇性链路故障，但原因仍待 15:00 自然任务验证。
- 此次预检不证明长时传输会完成。没有手动运行同步。详见[J05 同步前基线](../evidence/tracki-j05-pre-1500-sync-metadata-baseline-20261214T1238CST.json)。

### J01 12:40 自然健康周期（2026-12-14 CST）

- Mac-03 `service_incidents` 与 `service_health` 均 `ok/rc=0`；健康快照时间 12:40:41，A/B CoreDNS 与 A 侧 HTTPS 均 PASS。仍为短窗口证据，不证明长期可靠性、故障切换、告警送达、owner provenance 或正式采纳。证据：[J01 12:40 周期](../evidence/tracki-j01-cycle-20261214T1240CST.json)。

## 22. J01 来源对账与 J05 当前代际复核（2026-12-14 CST）

12:51 CST 严格只读 SSH 显示 Mac-03 Fleet Ops `main` HEAD 为 `8b54b20dbecd59435d05286286d9509aadc0a843`，相对 origin/main ahead/behind 为 `104/0`；`tools/cycle.sh` 相对该 HEAD 仍是修改状态（29 行新增、14 行删除），SHA-256 为 `4814b8b042c2c18dfe5bafc3a730eeedb5c05768a7268587ca74673eb9809a5a`。12:52 CST，MBP canonical `main` HEAD `f1cc2a1fd1778e2a814f897d07c023815bfaf6e7` 的该文件为 clean，字节摘要相同。这只证明当前字节一致；没有证据证明已走 canonical 集成/发布路径。未改 checkout 或服务。证据：[J01 当前来源对账](../evidence/tracki-j01-source-provenance-live-reconcile-20261214T1252CST.json)。

12:51 CST，PVE 只读读回显示 VMID 99110 为 stopped、`onboot=0`、无配置网卡；`vm-fast` 上仍有 cloud-init 卷与 64G 磁盘卷，firewall 配置文件仍存在。所查决策记录只授权一代验证与清理，且已由第一代消费；当前代应用验证及清理授权未建立。保留第一代 DONE，不执行恢复、启动、清理、PBS prune 或任务板变更。证据：[J05 当前代隔离读回](../evidence/tracki-j05-vm99110-current-isolation-live-20261214T1252CST.json)。

## 23. J01 来源对账后的自然周期复核（2026-12-14 CST）

12:50:39–12:50:40 CST，Mac-03 自然完成 `service_incidents` 与 `service_health` 周期任务，均为 `status=ok`、`rc=0`。健康快照 mtime 为 12:50:39 CST；两路登记 CoreDNS 与 ops HTTPS 端点均 PASS，分别包含 TCP/UDP 或 HTTPS/TLS/liveness/readiness 检查。本轮仅读取既有 jobs 与健康投影，没有手动触发周期任务。该证据只代表当时运行状态，不证明长期可靠性、故障切换、告警送达或正式采纳。证据：[J01 12:50 自然周期](../evidence/tracki-j01-natural-cycle-live-20261214T1255CST.json)。

## 24. J01 第二轮连续自然周期（2026-12-14 CST）

12:55:39–12:55:40 CST，Mac-03 再次自然完成 `service_incidents` 与 `service_health`，均 `status=ok`、`rc=0`；健康快照更新时间推进至 12:55:39，三个登记 DNS/HTTPS 端点仍 PASS。这是继 12:50 周期后的第二轮连续成功读数，不代表长期可靠性、故障切换、告警送达或正式采纳。未手动触发任务。证据：[J01 12:55 自然周期](../evidence/tracki-j01-natural-cycle-live-20261214T1258CST.json)。

## 25. J05 移除 21:00 备份同步重叠（2026-12-14 13:08 CST）

- 依据两次历史 21:00 rsync `rc=24` 且 PVE 临时备份文件在复制期间消失的日志，以及 PVE 21:00 staging 备份计划，移除 MBP `com.localbrain.scheduled-jobs` 的 21:00 触发项及 wrapper 中对应的保活/同步分支。保留 03:00、08:00、09:00、15:00。修改前线上文件与收尾快照逐字一致。
- 变更已原子替换；`bash -n`、`plutil -lint`、LaunchAgent bootout/bootstrap 均通过，job 已加载且 idle。未手动运行同步、未改 PVE/NAS/PBS，也未读备份载荷。
- 该修复处理已证实的 21:00 时间冲突；12-14 09:15 的 SSH 超时是不同问题，仍未解决。下一个 15:00 自然同步待观察，不能提前视作通过。修改前备份保留于 `/Users/xiamingxing/.local/state/work-agent/closeouts/tracki-j05-sync-schedule-overlap-20261214T1303CST`。证据：[J05 21:00 重叠移除及在线验证](../evidence/tracki-j05-sync-21-overlap-removal-live-20261214T130812CST.json)。

## 26. J05 PVE 当前 SSH 可达性补充（2026-12-14 13:10 CST）

严格主机密钥校验下，对 `root@unit-hv-02` 当前执行只读 no-op，返回 `exec-host-01`、远端时间 `2026-12-14T13:10:50+08:00`、SSH 服务 `active`。探测使用 MBP 当前 SSH 默认配置，不等于同步脚本显式私钥身份，也不证明长时 rsync；故 09:15 超时目前看不是持续不可达，但原因仍 UNKNOWN。另核对遗留 `com.localbrain.backup-sync` plist 在 disabled 目录且 launchctl 显示未加载；当前活动触发方是 `com.localbrain.scheduled-jobs`。证据：[J05 PVE 当前 SSH 可达性](../evidence/tracki-j05-pve-ssh-current-reachability-20261214T131050CST.json)。

## 27. J01 13:05–13:10 自然健康周期（2026-12-14 CST）

- Mac-03 `service_incidents` 与 `service_health` 在 13:05 及 13:10 自然执行，四条任务记录均 `status=ok`、`rc=0`。13:10 快照中两路 CoreDNS 与 ops HTTPS 三端点检查均 PASS。只读查看自然周期结果，未手动触发任务。该证据不代表故障切换、告警送达、长期可靠性或正式采纳。证据：[J01 13:10 自然周期](../evidence/tracki-j01-natural-cycle-live-20261214T1310CST.json)。

## 28. J05 每日 Worker 提交失败取证与诊断改进（2026-12-14 13:19 CST）

- 12-14 08:04 CST 的 `daily-jobs` 报 fx/weather/102-browser-check 三项 `curl-fail`，三份结果文件各 1 字节。VM101/102 在 07:55–08:10 CST 的 `worker.service` 日志各只有 16 条 `/health` GET 200，未见 `/jobs` POST；当前两机 `worker.service` active 且 health 返回 200。该证据支持当时提交请求未到应用层的瞬时链路故障，确切根因仍 UNKNOWN。
- `scripts/daily_jobs.sh` 原来用 `curl -s` 且未记录 HTTP code，无法区分连接错误、拒绝及空响应。现在 `submit()` 输出 curl 诊断和 HTTP 状态；传输中断、5xx、成功码但响应不可解析均标记 `outcome_unknown`，不自动重试以避免重复副作用。`bash -n` 与 `git diff --check` 通过；未手动重交任何任务，未运行测试。
- 下次 08:00 自然运行是实际验收点；改动尚未经过下一次调度的运行验证。证据：[J05 Worker 提交失败与诊断改进](../evidence/tracki-j05-daily-jobs-transport-diagnostics-20261214T131909CST.json)。

## 29. J03 Mac-04 原生模型服务当前状态（2026-12-14 13:21 CST）

- 只读核验 `system/com.omlx.resident` 为 running；`/Volumes/Model` 已挂载，但 oMLX `model_dirs` 仅含内置目录 `/Users/xiamingxing/.local/share/work-agent/models`，fallback 关闭。回环 `/health` 返回 HTTP 200、`healthy`、默认模型 MiniCPM5-1B-MLX，engine pool 2 模型、1 个已加载。`/api/status` 返回 401，未读取或使用凭据。
- 当前不需要执行“恢复内置服务”写操作；没有重启或配置变更。此读数不证明实际推理、模型质量、冷启动、重启恢复，也不授予外盘模型导入。证据：[Mac-04 J03 当前运行状态](../evidence/tracki-j03-mac04-native-service-current-20261214T132135CST.json)。

## 30. J05 提交分类器最终源码摘要（2026-12-14 13:22 CST）

在 J05 提交失败诊断修复后补齐无 HTTP write-out 时的默认 `000` 状态，防止 curl 早期退出时空值覆盖初始化值。最终 `scripts/daily_jobs.sh` SHA-256 `fbe2d26e9cab48db74eff2e0cd1a95dbce9c3d1010d02db0613cbcfe4f979b81`；`bash -n` 与 `git diff --check` 通过，未运行任务或测试。证据：[J05 提交分类器最终静态校验](../evidence/tracki-j05-daily-submit-classifier-final-check-20261214T132247CST.json)。


### J01/J05 当前读回（2026-12-14 13:25 CST）

- J01：Mac-03 13:25 自然周期的 `service_incidents` 与 `service_health` 均 `ok/rc=0`；三个登记端点（两路 CoreDNS、A 侧 HTTPS）全部 PASS。仅为单时点自然运行证据，不证明故障切换、告警送达、长期可靠性或正式采纳。
- J05：MBP 现行只读 PVE 检查 `--pve-auto-only` 返回 `PVE_ONLY_OK`，存储 `vm-fast/local-lvm` 与 VM 101/102 可见，传输路径为 LAN；按当前 SSH 配置的只读 root 检查返回 `exec-host-01`、`sshd active`。另有 12:40 CST 的定时 SSH 身份 strict preflight 已 PASS；本次 SSH 配置检查不替代该证据，长时间 rsync 传输仍未验证。09:15 Tailnet 超时在当前 LAN API 检查中未复现，原因仍未定。
- `com.localbrain.scheduled-jobs` 已加载，03/08/09/15 CST 计划有效。等待 15:00 自然同步，不手动触发。证据：[J01/J05 13:25 当前读回](../evidence/tracki-j01-j05-current-readback-20261214T1325CST.json)，SHA-256 `5a77d437a346f8e908d87ec698c8b2f9a242927e3a97a58e4b9fda09305ce525`。


### J05 VM 99110 第二代恢复源与隔离状态读回（2026-12-14 13:30 CST）

- 使用真实 PVE 存储 ID `bot-05-pbs` 查询，PBS 清单仍列有恢复源 `vm/101/2026-12-11T17:30:05Z`（约 64 GiB）。因此之前“当前源快照是否存在 = UNKNOWN”已由目录清单读回更新为“条目存在”；这不是载荷完整性或可恢复性证明。
- VM 99110 当前 `stopped`、`onboot=0`、配置网卡数为 0；两个 `vm-fast` 克隆卷仍存在。第二代克隆清理授权未建立，本次未清理、未启动、未读取来宾或备份内容。
- 证据：[VM 99110 源快照与隔离读回](../evidence/tracki-j05-vm99110-source-snapshot-present-current-20261214T1330CST.json)，SHA-256 `dc9366743e94f9da93f35a3bf3a60332bb12028f87123b93a162816df09e6407`。
- 14:14 CST 复核 VM 99110 仍为 stopped、`onboot=0`、无网卡；仅做只读当前隔离状态核验，没有启动或改配置。该读回不构成应用级恢复验收。见[当前隔离状态](../evidence/tracki-j05-vm99110-current-isolation-live-20261214T1414CST.json)。


### J05 PBS 精确源快照校验与服务运行形态（2026-12-14 13:43 CST）

- PVE 的 `bot-05-pbs` storage 实际指向 `192.168.77.25`；PBS 运行在 `unit-bot-05` 的 Docker 容器 `proxmox-backup-server` 中，而非宿主机 systemd PBS units。容器 `running`、`restart=always`、host network，数据集以持久挂载 `/var/lib/proxmox-backup/datastore1 => /backups` 提供；未配置 Docker healthcheck。没有更改该生产容器。
- PBS `verify-backup1` 每日 18:15 运行，最近四次（12/10–12/13）均 `OK`。精确源 `vm/101/2026-12-11T17:30:05Z` 在 12/11 18:15 验证任务中报告 `0 errors`、`TASK OK`；12/12 任务将它标记为 `recently verified`。
- 这证明 PBS 对该精确快照的块校验通过，不证明应用级还原。当前恢复克隆仍保持 stopped、无网卡、onboot=0；未手动运行验证任务或读取备份载荷。
- 证据：[PBS 精确源快照验证及运行形态](../evidence/tracki-j05-pbs-verify-source-snapshot-live-20261214T1343CST.json)，SHA-256 `81679e715d61c77fe686ac5a79945019f1759800a284648514a33ce26f9205a3`。


### J05 Mac-04 Time Machine 当前状态（2026-12-14 13:45 CST）

- 128GB Mac Studio 的外置卷 `TimeMachine` 当前挂载于 `/Volumes/TimeMachine`，APFS、UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`、未加密。`tmutil destinationinfo` 明确返回 `No destinations configured`；最近备份查询无法挂载目标，当前 `Running=0`。
- 因此前已决定先接盘、稍后配置，本次只记录，不指定目标、不启动首备、不加密或格式化。该卷的挂载不等于 Time Machine 已配置或有备份。
- 证据：[Mac-04 Time Machine 当前状态](../evidence/tracki-j05-mac04-timemachine-current-20261214T1345CST.json)，SHA-256 `4b3243fc5e3e850026621442322b93b7ef1dff90178f8bc5090543d80a18a7c3`。


### J01 Mac-03 自然周期读回（2026-12-14 13:45 CST）

- `service_incidents` 与 `service_health` 自然运行均 `ok/rc=0`；三项端点（两路 CoreDNS、A 侧 HTTPS）全部 PASS。此为单时点运行证据，不代表故障切换、告警送达或正式采纳。
- 证据：[J01 13:45 自然周期](../evidence/tracki-j01-natural-cycle-live-20261214T1345CST.json)，SHA-256 `6e9fd8e51288aadc3ad384b8eca5b438e4e870cf56c71ac8ac7c15900bcb4e65`。


### J01 13:50 CST 自然健康周期（2026-12-14）

- Mac-03 于 13:50:43–13:50:44 自然完成 `service_incidents` 与 `service_health`，均 `status=ok`、`rc=0`；三个登记端点（两路 CoreDNS、A 侧 HTTPS）均 PASS。此为单时点自然运行读数，不证明故障切换、告警送达、长期可靠性或正式采纳。未手动触发任务。
- 证据：[J01 13:50 自然周期](../evidence/tracki-j01-natural-cycle-live-20261214T135044+0800.json)，SHA-256 `f58c17d270bd7a61c1848ae08ffdd4cbc863fbff5f338dcc27e6d137b62648e0`。


### J05 15:00 同步前路径与接收盘复核（2026-12-14 13:58 CST）

- PVE auto-only 只读检查 PASS：`storage=vm-fast,local-lvm vm=101,102 transport=lan`。交互式默认 SSH 身份对 `unit-hv-02` 返回 publickey 拒绝；这是默认认证路径，与 12:40 CST 已 PASS 的定时身份 strict preflight 不同。一次显式私钥路径检查被本机 secret-guard 在执行前拦截，没有读取密钥内容，也没有触发目标命令。
- MBP 接收端有 26 个 `.vma.zst`，文件系统 67% 使用率、可用空间约 614 GiB；最新 VM 归档仍为 12-13 21:00。LaunchAgent 配置含 15:00 触发，但当前观察尚未到 15:00。未手动运行同步。
- 只读证据：[J05 同步前路径和接收端复核](../evidence/tracki-j05-scheduled-sync-preflight-live-20261214T0558Z.json)，SHA-256 `e5e6857693fba3ef3dc8c5e6e36b17d8dfa7c34a22edf49a113fe422657abcfa`。已通过现有 `orchestrator-to-b01` 通道向 B01/B03 投递状态回执，不要求 ACK。


### J05 SSH 用户归因订正与当前源端镜像元数据对账（2026-12-14 14:00 CST）

- 订正前一条记录：返回 `Permission denied (publickey)` 的交互命令使用默认本地用户名 `xiamingxing`，而非同步目标 `root`；不能据此推断同步密钥失效。随后 `root@unit-hv-02` 只读 no-op 成功返回 `exec-host-01`。
- PVE 受控 sender `--check` PASS。对当前 PVE staging 与 MBP 目标逐项比对，6/6 VM 归档和 17/17 主机配置归档的 basename、字节数、秒级 mtime 均匹配。当前没有待镜像的源档案差异；15:00 定时运行仍需自然验收。
- 元数据相同不等于载荷 hash 校验或应用级恢复。未手动运行同步。证据：[J05 源端与接收端元数据对账](../evidence/tracki-j05-source-destination-metadata-parity-20261214T0600Z.json)，SHA-256 `61bc55c4f3e6d83cad66536f7045a062ba8903783d4503036bcd862ce0bd84e8`。已通过原有 `orchestrator-to-b01` 通道向 B01/B03 追加订正。


### J05 15:00 与下一次实际传输的验收边界（2026-12-14 14:02 CST）

- PVE 暂存区当前有 6 个 VM 归档、17 个主机配置归档，全部已有 MBP 元数据匹配副本；当前无 `vzdump-*.tmp` 临时目录。故 15:00 自然同步若成功，只能验调度/认证及幂等无差异路径，不能验过滤规则或 300 秒 rsync idle timeout 的真实传输。
- 下一次实际大文件复制候选是 12-14 21:00 PVE 备份完成后的 12-15 03:00 自然同步；此时间只是候选，不代表保证运行。未手动创建测试文件或执行同步。
- 证据：[J05 同步验收边界](../evidence/tracki-j05-sync-acceptance-envelope-20261214T0602Z.json)，SHA-256 `8d161014679fbd6d9beccbc3a653939ae36c1b7313aafa99ea8ba959ac823c3e`。已向 B01/B03 追加既有通道状态。


### J01 14:00 自然周期（2026-12-14）

- Mac-03 于 14:00:45–46 自然完成 `service_incidents` 与 `service_health`，均 `status=ok`、`rc=0`；三项登记端点全部 PASS。此为点时读数，不证明故障切换、告警送达、长期可靠性或正式采纳。
- 证据：[J01 14:00 自然周期](../evidence/tracki-j01-natural-cycle-live-20261214T140046+0800.json)，SHA-256 `6578f4b53e0ea7a1cd0306b64dc0bd0487c8b7ae42271f976d09a00c5c240ec0`。J01/J05 当前合并状态已沿既有邮箱通道发给 B01/B03。


### J01 14:06 自然周期：调度检查误报（2026-12-14）

- Mac-03 自然周期中 `service_incidents` 与 `service_health` 均 `ok/rc=0`，三项登记端点 PASS。
- 同周期 `schedule_check` 以 `rc=1` 产生活动告警 `schedule-schedule-missing-station-gateway-observer`。只读核对确认实际 `crontab` 已有 `*/5` 观测器条目；当前 Mac-03 脏工作树的 `tools/schedule_check.py` 只把 `cycle.sh` 和 `daily_report.py` 识别为 cron-backed，因此该已运行 cron 作业落入缺 LaunchAgent 分支。属于检查器/声明路径不一致，不是观测器调度缺失的证据。
- Mac-03 的 `tools/schedule_check.py` 与 `config/hub-crontab.toml` 均相对 HEAD 有未提交修改；本次保持只读，没有更改共享工作树、crontab、plist 或告警状态。待对应属主在其工作区调和后，再观察自然周期恢复；不以手动 resolve 告警代替修复。
- J01 证据：[14:06 调度检查与服务状态](../evidence/tracki-j01-schedule-check-false-positive-live-20261214T140606CST.json)。本周期不改变 J05 15:00 自然同步计划。
- 补充：observer 日志于 14:10:01 更新，实际 `14:10` 样本为 ICMP/TCP 443/TCP 80 均 `ok`、`alert=false`，进一步确认误报不等于观测器未运行；见[14:10 观测器样本](../evidence/tracki-j01-station-gateway-observer-live-20261214T1410CST.json)。

### J01 14:15 自然观测（2026-12-14）

- Mac-03 的 cron-backed station-gateway observer 于 14:15 记录网关 `192.168.77.1`：ICMP/TCP 443/TCP 80 均 `ok`，`alert=false`。只读核验 state JSONL 末行与 observer 日志末行相同；未改告警、调度或共享源码。
- 该新样本不消除 `schedule_check` 检查器误报，也不代表长期可靠性或正式采纳。对应工作树属主尚未回覆误报修复责任及时间。
- 证据：[14:15 网关观测](../evidence/tracki-j01-station-gateway-live-sample-20261214T1415CST.json)。

### J01 14:20 自然观测（2026-12-14）

- 第二个连续五分钟样本于 14:20:01 记录网关 `192.168.77.1`：ICMP/TCP 443/TCP 80 均 `ok`，`alert=false`；自然周期 `service_incidents` 与 `service_health` 均 `ok/rc=0`。
- 这证明观测器与两项服务采集在当前时点正常运行；`schedule_check` 的误报原因及其工作树所有权仍待属主处理。证据：[14:20 观测与服务周期](../evidence/tracki-j01-station-gateway-live-sample-20261214T1420CST.json)。

### J01 检查器工作树回退根因（2026-12-14 14:28 CST）

- 在 Mac-03 运行检出 `HEAD=8b54b20` 中，受跟踪的 `tools/schedule_check.py` 会从 `config/hub-crontab.toml` 动态派生 cron-backed 脚本名，且该跟踪版清单含 `station-gateway-observer` 条目。
- 当前运行工作树该 Python 文件为未提交改动：以硬编码 `("cycle.sh", "daily_report.py")` 替代动态派生，所以 observer 误走 LaunchAgent 缺失分支。该差异解释了误报；不等于允许丢弃整份脏文件或推断编辑者身份。
- 本机 Fleet Ops checkout `484593f` 与其 `origin/main=5a15489` 为 ahead 88 / behind 139，且并非 Mac-03 运行基线；不得用它覆盖或合并运行工作树。
- 本轮没有改动任何检出。仍待 B01/B03 确定脏工作树属主，并在归属明确的工作区协调现有未提交修改。证据：[检查器脏工作树回退对比](../evidence/tracki-j01-schedule-check-dirty-reversion-live-20261214T1428CST.json)。

### J01 14:30 自然观测（2026-12-14）

- 网关 ICMP/TCP 443/TCP 80 均 `ok`、`alert=false`；自然 `service_incidents` 和 `service_health` 均 `ok/rc=0`。`schedule_check` 的属主修复仍未回覆，告警保持可见。
- 证据：[14:30 观测与服务周期](../evidence/tracki-j01-station-gateway-live-sample-20261214T1430CST.json)。

### J05 15:00 自然同步前归档差异（2026-12-14 14:39 CST）

- 现役 MBP 调度器已加载，15:00 调用点仍是原有 `localbrain-scheduled-jobs`；未手动运行同步。使用现有 PVE SSH 路径只读列举源端与 MBP 镜像中的 VMA/TAR.ZST 归档名称和字节数：源端 23 份、镜像 43 份，23 份源端归档均在镜像且大小一致，镜像另保留 20 份 PVE 已轮转旧归档；源端当前没有 `vzdump-*.tmp` 目录。
- 这证明 14:39 的文件名/大小覆盖状态，不证明全部内容哈希、恢复有效性或 15:00 同步结果。此前独立同步脚本路径因 Secret Guard 阻止读取密钥路径而未复用；本次只读 SSH 使用默认身份配置，不能证明生产脚本指定身份的长时 rsync 已通过。
- 证据：[J05 15:00 前归档元数据对账](../evidence/tracki-j05-pre-1500-archive-metadata-20261214T1439CST.json)。

### J01 14:40 自然网关观测（2026-12-14）

- Mac-03 自然 observer 记录 `192.168.77.1`：ICMP `ok`（25.242 ms）、TCP 443/80 `ok`、`alert=false`。该样本确认 observer 仍在持续写入，但不清除独立 `schedule_check` 误报，也未达到 24 小时可靠性窗口。
- 证据：[14:40 网关自然观测](../evidence/tracki-j01-station-gateway-live-sample-20261214T1440CST.json)。

### J01 14:45 自然网关观测（2026-12-14）

- Mac-03 下一条五分钟 observer 样本仍记录 `192.168.77.1`：ICMP `ok`（1.026 ms）、TCP 443/80 `ok`、`alert=false`。误报责任与工作树归属仍待确认。
- 证据：[14:45 网关自然观测](../evidence/tracki-j01-station-gateway-live-sample-20261214T1445CST.json)。

### J05 15:00 自然备份同步（2026-12-14）

- MBP 现有 LaunchAgent 于 15:00:06 CST 自然启动 `sync-backups.sh`，日志产生 `SYNC_OK`，LaunchAgent 最后退出码为 0；未手动重跑。成功回执报告最新 VM 归档仍为 12-13、主机配置归档为 12-14。
- 本轮没有做同步后完整归档清单/哈希复核；默认 SSH 身份的只读源端盘点被拒绝（publickey）。因此该结果证明计划任务本轮成功返回，不证明新增归档产生、全部归档内容一致或应用级恢复。
- 证据：[15:00 自然同步回执](../evidence/tracki-j05-natural-sync-20261214T1500CST.json)。

### J01 15:02 调度误报仍在触发（2026-12-14）

- Mac-03 `alerts.json` 在 15:00:57 更新后仍记录 `schedule-missing-station-gateway-observer` 为 `firing`、`count=1`，通知已送达日志和 SwiftBar；但 15:00:01 observer 的 ICMP/TCP 443/TCP 80 均正常、`alert=false`。这确认的是调度检查器误报仍活跃，不是网关故障。
- `tools/schedule_check.py` 与 `config/hub-crontab.toml` 在运行 checkout 中已有未归属脏改动；其中当前脏版 checker 使用不完整的硬编码 cron 清单。未改共享运行工作树，继续等待源属主 ACK/明确干净集成入口。
- 证据：[15:02 调度误报告警读数](../evidence/tracki-j01-schedule-check-firing-live-20261214T1502CST.json)。

### J03 15:05 Mac-04 内置 oMLX 复核（2026-12-14）

- Mac-04 受管 `com.local.work-agent.studio-omlx-headless` 正在运行，回环 `/health` 为 healthy；oMLX 仍只使用内置模型目录，`model_fallback=false`，默认 `MiniCPM5-1B-MLX`，catalog 2 个、已加载 1 个。此前获准的内置服务目标已经满足，本轮未写设置、备份配置或重启服务。
- 外置 `/Volumes/Model` 导入仍暂停；本次状态不代表外盘模型资格或重启冷启动资格。
- 证据：[Mac-04 内置 oMLX 现状](../evidence/tracki-j03-mac04-internal-omlx-live-20261214T1505CST.json)。

### J05 15:08 最新归档抽样完整性（2026-12-14）

- 复用仓内只读 `pve_backup_integrity_audit.py`，通过现有 SSH 配置以 root 读取 PVE，未读取私钥文件。最新共有样本 `vzdump-lxc-110-2026_12_13-23_15_06.tar.zst` 的源端和 MBP SHA-256 相同，审计 verdict `green`。源端 23 份、MBP 43 份、共有 23 份、远端独有 0、MBP 保留源端已轮转旧归档 20 份；coverage 为 `local_retention_only`，两端最新归档名一致，MBP 最新归档年龄 0.66 天。
- 本次仅抽查一份内容哈希；不证明其余归档字节完整、可解压、应用可恢复或拥有独立故障域。
- 证据：[J05 最新归档抽样完整性](../evidence/tracki-j05-pve-integrity-sample-20261214T150846CST.json)。

### J05 15:11 三份最新归档抽样完整性（2026-12-14）

- 扩大同一只读审计到三份最新共有归档（LXC 110、QEMU 102、QEMU 101）。三份源端与 MBP SHA-256 全部匹配；覆盖/新鲜度状态与 15:08 读数一致：源端 23 份、MBP 43 份、共有 23 份、远端独有 0、MBP 仅保留旧归档 20 份、最新归档 0.66 天，判定 `green`。
- 这仍是三份抽样；其余 20 份共有归档的全量内容校验、解压和应用级还原未由本次证明。
- 证据：[J05 三份归档抽样完整性](../evidence/tracki-j05-pve-integrity-sample3-20261214T151137CST.json)。

### J05 15:15 恢复克隆隔离与源快照目录复核（2026-12-14）

- 对 `exec-host-01` 只读复核：VMID 99110 为 `stopped`、`onboot=0`、无 `net*` 设备，64G 系统卷及 cloud-init 卷仍在；PBS 目录仍列有源快照 `vm/101/2026-12-11T17:30:05Z`。
- 该读数只确认克隆保持关机隔离及目录项存在，不证明快照内容可恢复、来宾/应用数据正确。较早 2026-12-08 快照代次的应用验证与清理回执不能套用于 2026-12-11 代次；最新代次的清理没有明确授权，本轮未清理。
- 证据：[99110 隔离与源快照当前读回](../evidence/tracki-j05-vm99110-current-isolation-and-source-snapshot-20261214T151523CST.json)。

### J02 15:20 Worker 健康双路径读数（2026-12-14）

- 通过现有 SSH 管理路径从 Mac-04 对 `unit-bot-02` 与 `unit-bot-03` 的 `/health` 做有界只读 GET，两台均返回 HTTP 200，响应正文未落盘。
- 这不验证从 MBP 的直接 Worker 路径、SSH 管理认证、systemd 沙箱/资源限制、任务隔离或正式 Worker 准入；既有管理 SSH `publickey denied` 缺口仍未解决。
- 证据：[J02 经 Mac-04 的健康读数](../evidence/tracki-j02-bot02-03-health-via-mac04-20261214T152004CST.json)。

### J01 15:22 自然探针与误报告警同时读回（2026-12-14）

- Mac-03 的 `station-gateway.jsonl` 最新样本（15:20）记录网关 ICMP/TCP 443/TCP 80 均正常、`alert=false`；同一周期 `service_incidents` 与 `service_health` 均 `ok` / rc 0。
- 独立 `schedule-missing-station-gateway-observer` 告警仍为 `firing`，计数升至 2，alerts 源文件 mtime 为 15:22。当前证据指向调度检查器误报，并非网关不可用；告警历史保留，未消除或改写。
- 运行 checkout 中相关 checker/config 仍为未归属脏改动；本次未改源码、cron、告警或服务配置。
- 证据：[J01 15:22 自然探针与调度告警读回](../evidence/tracki-j01-current-observer-and-schedule-alert-20261214T152217CST.json)。

### J01 15:25 连续自然周期复核（2026-12-14）

- 15:25:01 新周期再次记录 `192.168.77.1` ICMP/TCP 443/TCP 80 正常、`alert=false`；该周期 `service_incidents` 与 `service_health` 均 `ok` / rc 0。
- 调度检查误报仍为 `firing`、计数 2。连续自然周期进一步支持告警条件错误；未清除告警或更改调度/源码。
- 证据：[J01 15:25 自然周期读回](../evidence/tracki-j01-current-natural-cycle-20261214T152501CST.json)。


### J03 15:29 Mac-04 只读运行复核（2026-12-14）

- 受管 `com.local.work-agent.studio-omlx-headless` 当前为 running，PID 83487，运行时长约 1 天 16 小时；同一进程持有回环 8000 监听，`/health` 为 healthy。`launchd runs=2171` 与 `last exit code=3` 是累计/最近历史字段，不能单独证明当前仍在重启。
- 现有 stderr 含 `Address already in use` 记录；本轮未能把这些记录与当前进程失败建立时间关联。既有日志在 12:12 记录 `MiniCPM5-1B-MLX` 完成真实短推理（2 tokens / 0.05s）。本轮没有发起推理请求。
- 同时看到 Model 卷已挂载，以及两个指向外卷模型路径的旧后端进程（端口 8082、8083）。其用途与当前外盘导入暂停决策的关系仍为 UNKNOWN；未停止进程、卸载卷或改配置。
- 当前只确认内置受管服务的健康与近期推理日志，不证明冷启动/重启恢复，也不确认外卷模型导入或运行授权。
- 证据：[Mac-04 15:29 只读运行读回](../evidence/tracki-j03-mac04-live-readonly-20261214T152911CST.json)。


### J03 15:36 Mac-04 外卷服务属主追踪（2026-12-14）

- 8082/8083 两个外卷模型服务不是未登记孤儿：主机上有 `com.omlx.autostart`、`com.omlx.gateway`、`com.omlx.resident` 三个运行中的 system LaunchDaemon，分别指向 `/Users/xiamingxing/.local/share/omlx/run-{autostart,gateway,resident}.sh` 的本机 SSH runner；autostart runner 明确以 `/Volumes/Model/omlx` 为根。Model 挂载检查另有 `com.work-agent.model-volume-mount` 定时 LaunchDaemon。
- 两个模型服务 PID 524/537 正在回环 8082/8083 监听并从 `/Volumes/Model/LMStudio/...` 读取权重。进程 PPID 为 launchd；当前证据能确认服务族与外卷配置存在，但不能证明两个服务进程分别由哪个 runner 直接创建。
- 这是既有外卷运行服务的登记读回，不是新原生 oMLX 导入批准。没有停止进程、卸载卷或改设置。
- 证据：[Mac-04 外卷服务属主读回](../evidence/tracki-j03-mac04-model-volume-service-ownership-20261214T153609CST.json)。


### J03 15:37 Mac-04 外卷服务只读端点复核（2026-12-14）

- 对 8082/8083 各自有界 GET `/health` 与 `/v1/models`，四个请求均 HTTP 200；响应正文未读取/保存。当前可确认外卷服务端点能应答，不能据此认定模型推理、权限、质量或冷启动恢复通过。
- 未发起推理、停止服务、卸载卷或更改配置。
- 证据：[Mac-04 外卷后端只读端点](../evidence/tracki-j03-mac04-external-backend-readonly-health-20261214T153711CST.json)。


### J03 15:39 Mac-04 Model 卷看护自然周期（2026-12-14）

- `com.work-agent.model-volume-mount` 是每 60 秒执行一次的系统 LaunchDaemon；launchd 计数从 8973 增至 8977、最近退出码 0，当前卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载在 `/Volumes/Model`。按间隔任务的形态，采样间歇显示 `not running` 属正常完成态。
- 日志 mtime 仍为 12-08，说明本次周期没有更新这份短日志；不能把 launchd 计数解释为每次均执行了有效挂载/恢复，也不能证明冷启动依赖顺序或延迟挂载接管。
- 本轮未重启、卸载卷、改变服务或配置。
- 证据：[Mac-04 Model 卷看护自然周期](../evidence/tracki-j03-mac04-model-volume-mount-guard-live-20261214T153911CST.json)。

### J03 15:45 Mac-04 Model 卷看护假绿根因及候选边界（2026-12-14）

- 直接读取现役 `/usr/local/libexec/work-agent-model-volume-mount.sh`，SHA-256 `de333746019ecf0e51fe56fe1513089fc53fe0282680e5c8438d707b84cce144`。若 `/Volumes/Model` 上挂有任意卷即返回 0，没有校验 UUID；预期 UUID 的 `diskutil info` 失败也返回 0；`diskutil` 调用无显式硬超时。故 launchd 成功退出码不能证明目标卷已挂载。此刻目标 UUID 仍实际挂载。
- 找到已有隔离修复候选 `/private/tmp/fleet-ops-j03-model-mount-retry-20261210`，HEAD `f6308774721bc1a33733f25275184e57ef3bee7b`，工作区原有脏改动保持不动。候选以登记 UUID 校验挂载身份，对 `diskutil` 采用有界执行，未知/超时状态失败关闭，并对未回收子进程做 single-flight 保护。候选评审为 WATCH/可进入隔离集成阶段，不是生产部署授权或运行验收。
- 另一个 `/private/tmp/work-agent-j03-mount-guard-refresh-20261212`（HEAD `e92babe4f87a9d7acb2ec460b55ed1e961d728b4`）里的 v2 是 `run-local-omlx` 外卷预检候选，与系统卷挂载 LaunchDaemon 不同，不能当作现役 guard 修复。
- 本轮无生产改动、服务停止、卸载或测试。宽范围 `scripts/sync_omlx_volume.sh` 会碰多个服务/runner，未作为窄范围安装器使用。当前剩余的实际施工项是准备/评审仅替换卷守卫的备份、安装、读回及回退事务；正式写入前需满足相应生产变更授权。
- 证据：[现役 Model 卷守卫与隔离候选对比](../evidence/tracki-j03-mac04-model-volume-guard-false-green-and-candidate-compare-20261214T1545CST.json)。

### J03 15:50 Mac-04 最新挂载守卫候选与只读预检（2026-12-14）

- 复核最新隔离工作区 `/private/tmp/fleet-ops-j03-model-mount-auth-preserve-20261214`，HEAD `5a15489f14d6ff730684beb17cbb11a9a9d28681`，脏候选原样保留。安装器 SHA `1c9ece7b…b092394` 与既有最终安装器评审锚点一致；AetherForge `LITELLM_MASTER_KEY` 注入修复及回归测试的两份文件摘要与独立 `PASS_CLEAR` 评审锚点一致。原安装器评审结论仍为 `WATCH/APPROVE`（仅候选），不代表生产许可。
- 本轮只读执行候选 `--check --host unit-mac-04`，退出码 3：五个目标文件内容不匹配、三个路径缺失；候选无法通过 `sudo -n` 确认 LaunchDaemon 加载态，故该面为 UNKNOWN。不能据此宣称守卫未加载；此前普通用户 `launchctl print` 曾读到旧守卫存在。当前候选尚未安装。
- 候选安装事务覆盖 8 个目标：五个用户态 guard/runner 文件、两个系统 helper 和一个专用 LaunchDaemon plist；建立逐次受保护备份，只重载 `com.work-agent.model-volume-mount`。不重载既有三个 `com.omlx.*` 作业；runner 修改要到其后续受控重启才生效。生产操作仍需维护窗口、本机恢复入口及具体批准。
- 本轮未写目标机、重载服务、卸载卷、导入模型或运行测试。详见[最新候选与只读预检](../evidence/tracki-j03-auth-preserving-guard-current-preflight-20261214T1550CST.json)。

### J01 15:58 当前源与五个自然周期复核（2026-12-14）

- unit-mac-03 的 Fleet Ops 当前为 `main` HEAD `8b54b20dbecd59435d05286286d9509aadc0a843`，相对 `origin/main` ahead 104 / behind 0。现行 crontab 每 5 分钟通过 `/bin/sh` 运行 `tools/cycle.sh`。该周期脚本 SHA-256 `4814b8b042c2c18dfe5bafc3a730eeedb5c05768a7268587ca74673eb9809a5a`，相对 HEAD 的工作区差异为 29 additions / 14 deletions；修改的作者、操作者和规范采纳入口仍 UNKNOWN。未从提交元数据推断责任人，也未动该脏工作区。
- 15:35 至 15:55 的五次站点自然样本中，网关 ICMP/TCP 80/TCP 443 均为 `ok` 且 `alert=false`。计划告警 `fleet/schedule-schedule-missing-station-gateway-observer` 仍为 `firing`、count 2，已送达日志和 SwiftBar，提示对应 LaunchAgent plist 不存在。此处记录“网络探针健康”与“调度声明告警仍活跃”两项独立事实，不裁定告警 predicate 已修复。
- 已向 B01、B03、Track-A 请求周期源和观察器调度的实际属主、变更来源和受控集成入口；等待属主 ACK。未改源码、cron、LaunchDaemon、告警或服务。
- 证据：[J01 当前源与自然周期只读刷新](../evidence/tracki-j01-source-and-natural-cycle-live-refresh-20261214T1558CST.json)；协作请求：[Track-I J01 状态与属主请求](../../../../Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/orchestrator-to-b01/tracki-j01-source-and-natural-cycle-live-refresh-20261214T1558CST-001.json)。

### J03 16:02 Mac-04 Model 卷与 oMLX 运行态刷新（2026-12-14）

- `/Volumes/Model` 当前挂载，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，协议 PCI-Express。系统 LaunchDaemon `com.work-agent.model-volume-mount` 已加载，间隔 60 秒，runs 9000、最近退出码 0、当前处于 interval idle。由于现役守卫存在 UUID/查询失败假绿，退出码 0 不能证明每次运行均验证了预期卷。
- 受管 `com.local.work-agent.studio-omlx-headless` 当前 running，回环 health 返回 healthy，报告默认模型 MiniCPM5-1B-MLX、catalog 2、loaded 1。其 `last exit code=3` 是历史状态字段，不代表当前正在失败。本次未发起推理、冷启动或模型目录导入。
- J03 生产安装候选依然未安装；本轮只读刷新未重启服务、改设置或卸载卷。单机候选生产安装仍需明确批准及维护窗口。
- 证据：[Mac-04 Model/oMLX 当前运行态](../evidence/tracki-j03-mac04-live-model-runtime-refresh-20261214T1602CST.json)。

### J01 调度误报的隔离候选（2026-12-14 16:10 CST）

- 已在独立 worktree `/private/tmp/fleet-ops-j01-schedule-check-candidate-20261214`、基线 `8b54b20dbecd59435d05286286d9509aadc0a843` 准备 `tools/schedule_check.py` 候选，内容摘要 `5010022a33def6d4150195fdce2ee5a3d481248193434ded33cf7f971231b0a3`。相对基线仅改 shebang 为 `/opt/homebrew/bin/python3.13`，保留 `config/hub-crontab.toml` 清单驱动 cron 分类及清单读取失败时 fail-closed 的逻辑。
- 现场 dirty checker SHA `39dd9772…` 的差异是 11 additions / 67 deletions：它把清单推导退回 `cycle.sh`、`daily_report.py` 两项硬编码名单。tracked HEAD 的 manifest 和现场 crontab 都确有 `station-gateway-observer`；现场 16:00、16:05 自然样本仍正常，但单独 schedule 告警仍 firing/count 2。
- 候选独立 Review pending；本轮未跑测试，未提交候选，未改现场 checkout、cron、LaunchAgent 或告警。生产安装还需实际服务属主 ACK 与适用授权。
- 证据：[J01 schedule-check 隔离候选与现场差异](../evidence/tracki-j01-schedule-check-isolated-candidate-20261214T1610CST.json)。

### J01 schedule-check 候选独立审查完成（2026-12-14 16:12 CST）

- 候选 SHA `5010022a33def6d4150195fdce2ee5a3d481248193434ded33cf7f971231b0a3` 独立审查结论 `WATCH / APPROVE`，无源码阻断；审查确认保留 manifest-driven cron 识别及 manifest 不可读时 fail-closed 语义。`git diff --check` 通过。现场 `/opt/homebrew/bin/python3.13` 可执行，版本 3.13.18，live cycle 同路径调用脚本。
- 候选只获隔离候选级评审，不等于运行安装授权。运行 checkout 的属主仍未知且现有 dirty edit 尚未认领；已向 B01/B03 请求责任人与隔离集成入口，生产写入保持停止。
- 未运行测试，未提交、合并、安装、改 cron/LaunchAgent 或清除告警。详情见[候选评审与目标预检](../evidence/tracki-j01-schedule-check-candidate-review-and-python-preflight-20261214T1612CST.json)及[独立审查报告](../evidence/j01-schedule-check-candidate-code-review.md)。

### J01/J03 远程可达性刷新（2026-12-14 16:16 CST）

- 从 MBP 只读连接 `unit-mac-03` 与 `unit-mac-04` 的 Tailscale SSH 均在 5 秒连接超时内失败。此结果只代表本次远程管理路径不可达，不足以判定机器关机或服务故障；现场电源/网卡状态 UNKNOWN。
- J01 单文件候选仍在独立 worktree，SHA-256 `5010022a33def6d4150195fdce2ee5a3d481248193434ded33cf7f971231b0a3`，未提交/安装；不能基于这次不可达刷新宣称告警已恢复或仍处于原状态。
- J03 最近一次成功现场读回仍是 16:02：Model 卷已挂载、oMLX 健康；16:16 远程读回失败，因此当前卷与服务状态 UNKNOWN。待恢复管理链路后再验证，不作冷启动或服务写入。
- B01/B03 邮箱尚无针对本候选/本次可达性刷新回复；B03 的中心 Owner ACK 仍标“待本人 ACK”。
- 本次没有设备、配置、服务或网络变更。证据：[J01/J03 远程可达性刷新](../evidence/tracki-j01-j03-connectivity-refresh-20261214T1616CST.json)。

### J01/J03 管理链路恢复及现场读回（2026-12-14 16:21 CST）

- Tailscale status/ping 及 SSH 均已恢复，成功只读进入 `unit-mac-03` 和 `unit-mac-04`。因此 16:16 超时是暂时管理链路中断，不是关机证据。
- J01 当前 cycle 自然样本 16:15、16:20 均显示网关 ICMP/TCP 80/TCP 443 `ok` 且 `alert=false`；真实 crontab 每 5 分钟运行 `station-gateway-observer`，登记也存在于 `config/hub-crontab.toml`。然而现役 `schedule_check.py` SHA `39dd9772…` 仍报告对应 LaunchAgent plist 缺失，独立 schedule 告警继续 `firing`、count 3。已确认这是把 cron 服务按 LaunchAgent 存在性检查的误报路径。未改 checker、告警或调度。
- J03 现场确认 Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载；受管 oMLX `running`，health `healthy`，默认 MiniCPM5-1B-MLX、catalog 2、loaded 1。未做推理、冷启动、服务重载或模型导入。
- J01 的已审候选仍未提交/安装；J03 guard/service 写入仍未授权。证据：[J01/J03 在线状态刷新](../evidence/tracki-j01-j03-live-refresh-20261214T1621CST.json)。

### J03 实际推理认证前置核对（2026-12-14 16:25 CST）

- 受管 oMLX 的 `/health` 返回健康，但匿名访问 `/v1/models` 为 HTTP 401。当前 SSH 用户 `xiamingxing`（uid 501）的文档约定凭据路径 `~/.omlx/admin_api_key` 不存在，因此未发送推理请求。
- 这只能证明当前账户的该路径缺失，不证明其他获准凭据来源不存在；未搜索其他凭据、未读取 `settings.json` 中任何认证值。要继续真实推理需由服务属主按现有安全机制提供/修复本机 API 凭据入口，之后只发一条合成提示验证。
- 证据：[J03 推理认证前置核对](../evidence/tracki-j03-inference-auth-preflight-20261214T1625CST.json)。未改服务、设置或凭据。

### J03 本机认证推理通过及外盘注册边界（2026-12-14 16:32 CST）

- 订正上节结论的后续状态：虽然 `~/.omlx/admin_api_key` 文件不存在，现有 `~/.omlx/settings.json` 内 `auth.api_key` 可在 Mac-04 本地进程中读取并只用于 loopback HTTP 头。没有输出或持久化其值；本次调用没有离开本机。
- 使用当前驻留默认模型 `MiniCPM5-1B-MLX` 发送一条合成中文短答。按仓内 `verify-node.py` 的既有调用合同设置 `chat_template_kwargs.enable_thinking=false` 后，HTTP 200、精确回答匹配、2 completion tokens、约 0.068 秒。前一条未关闭 thinking 的相似请求 HTTP 200 但精确匹配失败，故只把后一条记为该合成推理 PASS。
- 现场 `settings.json` 的 `model.model_dirs` 只有内置目录 `/Users/xiamingxing/.local/share/work-agent/models`；API catalog 只有 `MiniCPM5-1B-MLX` 和 `Qwen3-4B-Instruct-2507-MLX-4bit`。`/Volumes/Model` 已挂载且有 `LMStudio`、`omlx`、`models` 等模型资产目录及权重文件，但不在当前 oMLX model_dirs 中。故已证明的是内置 resident 模型可做一次本机推理，外盘模型发现/加载/冷启动仍未验证。
- 没有导入外盘路径、加载外盘模型、重启服务或冷启动。证据：[J03 本机推理和外盘目录状态](../evidence/tracki-j03-native-inference-and-volume-catalog-20261214T1632CST.json)。

### J01/J03 16:35 自然状态复读（2026-12-14）

- Mac-03 16:30:01 的最新网关样本仍是 ICMP/TCP80/TCP443 `ok`、`alert=false`；schedule checker 仍报告缺 LaunchAgent plist，schedule 告警仍 `firing`/count 3。
- Mac-04 16:34:57 oMLX 仍为 `healthy`，默认 MiniCPM5、catalog 2、loaded 1。此次只复读运行状态，未重复推理或改动服务。
- 证据：[J01/J03 16:35 状态刷新](../evidence/tracki-j01-j03-live-refresh-20261214T1635CST.json)。

### J01 隔离候选定向回归（2026-12-14 16:43 CST）

- 在既有 Fleet Ops 隔离 worktree 对候选 `tools/schedule_check.py` 运行定向单测：`tests.test_drift_schedule` 与 `tests.test_station_gateway_observer_liveness`，共 42 项，全部通过。
- 候选摘要仍为 `5010022a33def6d4150195fdce2ee5a3d481248193434ded33cf7f971231b0a3`，相对候选基线仅改 shebang；cron 服务识别仍从 `config/hub-crontab.toml` 派生，缺失清单仍 fail-closed。
- 这只证明隔离候选通过离线回归，不代表现场告警已清除或服务已安装。未提交、合并、安装、修改 cron/LaunchAgent 或告警。
- 证据：[J01 定向回归结果](../evidence/tracki-j01-schedule-candidate-targeted-tests-20261214T1643CST.json)。

### J03 Mac-04 16:46 只读复测（2026-12-14）

- 从 MBP 经现有 Tailnet SSH 复读：`/Volumes/Model` 仍以 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载；现役 mount-guard LaunchDaemon 存在，周期执行次数 9043，最近退出码 0，采样时处于一次性任务运行后的 idle 状态。
- 受管 oMLX LaunchDaemon 当前 `running`，本机 `/health` 返回 HTTP 200；`model_dirs` 仍只有内置模型目录。因此这证明了当前内置服务健康和卷已挂载，不证明外盘模型已发现、加载或冷启动安全。
- 未安装新 guard 候选、未重载服务、未导入模型、未卸载卷。生产安装仍需此前待决的明确操作批准及维护恢复条件。
- 证据：[Mac-04 J03 16:46 只读复测](../evidence/tracki-j03-mac04-live-refresh-20261214T1646CST.json)。

### J03 挂载保护候选离线回归（2026-12-14 16:51 CST）

- 在既有隔离候选 worktree `/private/tmp/fleet-ops-j03-model-mount-auth-preserve-20261214`、HEAD `5a15489f14d6ff730684beb17cbb11a9a9d28681` 运行 `tests.test_install_model_volume_guard`、`tests.test_model_volume_guard`、`tests.test_omlx_service_stack`：96 项通过，无失败或错误；`git diff --check` 通过，测试前后候选脏文件清单一致。
- 16:48 CST 现场只读刷新仍显示 Mac-04 Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载、受管 oMLX LaunchDaemon running、health HTTP 200；`model_dirs` 仍只含内置模型目录。
- 这仅证明隔离候选离线回归及当前现场健康，不证明外盘模型导入、冷启动恢复或候选已部署。未安装候选、重载服务、导入模型、卸载卷、提交或推送；生产安装授权仍待明确批准。
- 证据：[J03 挂载保护候选 96 项离线回归](../evidence/tracki-j03-mount-guard-offline-tests-20261214T1651CST.json)。

### J03 同时争抢空锁目录的回归覆盖（2026-12-14 16:57 CST）

- 针对独立 Review 指出的 MEDIUM 覆盖缺口，在既有候选 `tests/test_model_volume_guard.py` 增加真实双进程竞争用例：用夹具 `mkdir` 在两个守卫都抵达同一空锁目录创建点后同步释放，断言仅一个进程进入 `dd`，另一个安全返回，完成后锁释放。
- 新用例单独通过；完整目标套件 `tests.test_install_model_volume_guard`、`tests.test_model_volume_guard`、`tests.test_omlx_service_stack` 共 97 项通过，无失败或错误；文件尾随空白检查通过。独立复审已请求，结论待回；在收到复审前不宣称 MEDIUM 已正式关闭。
- 仅改隔离候选测试；生产脚本、Mac-04、外盘模型及服务均未触碰，未提交或推送。
- 证据：[J03 空锁并发竞争回归](../evidence/tracki-j03-content-lock-simultaneous-acquisition-20261214T1657CST.json)。

### J03 并发锁回归独立复核完成（2026-12-14 17:08 CST）

- 在隔离候选 worktree `/private/tmp/fleet-ops-j03-model-mount-auth-preserve-20261214` 修正并发测试清理：cleanup 于启动首个 guard 前注册，guard 独立进程组运行，超时仅终止仍存活的组并回收管道。
- 新并发测试定向通过；完整相关候选套件 `tests.test_install_model_volume_guard`、`tests.test_model_volume_guard`、`tests.test_omlx_service_stack` 共 97 项通过。`git diff --check` 通过。
- 独立只读复核裁决 `CLEAR / APPROVE`，无剩余缺陷：[复核报告](../evidence/j03-concurrency-test-code-review.md)。本轮复核未运行测试、未改工作树。
- 这只关闭并发锁测试的清理风险，不等于关闭安装事务边界 MEDIUM，也不构成生产采纳。Studio、模型服务和外盘设置均未修改；未 commit/push。
- 证据：[并发锁回归复核回执](../evidence/tracki-j03-content-lock-concurrency-rereview-20261214T1708CST.json)。

### J03 安装事务边界回执补齐及独立复核（2026-12-14 17:18 CST）

- 隔离候选的同步脚本原本在 staging 分支覆盖外层 `EXIT` trap，可能导致先前卷文件、网关配置或 SSH 授权变更后续失败时漏掉部分应用回执。
- 已将 staging 清理与 `PARTIAL_APPLY` 统一到同一退出处理器；失败时保留原退出码、先清理本地临时目录，再列出此前尝试写入项、运行标识和备份后缀。回执只表示尝试，不声称远端确认落盘；不包含凭据值。README 同步说明非自动回滚边界。
- 增加行为测试：模拟失败退出码 9，确认 staging 删除、恢复线索回执输出、退出码保持及不泄露 `secret`。
- `bash -n scripts/sync_omlx_volume.sh` 通过；相关测试 98/98 通过，`git diff --check` 通过。此前一次套件运行中一个 mount-fixture 测试超时；该测试单独通过，随后完整套件重跑通过。
- 独立只读复核为 `CLEAR / APPROVE`，原 trap 覆盖 MEDIUM 关闭：[复核报告](../evidence/j03-concurrency-test-code-review.md)。
- 此结果只证明隔离候选的脚本及本地行为，不证明真实 SSH/远端回滚、Studio 冷启动或模型发现。生产仍未安装或 reload；未 commit/push。
- 证据：[J03 部分应用回执复核](../evidence/tracki-j03-partial-apply-receipt-review-20261214T1718CST.json)。

### J03 远端启动包回滚故障补强及独立复核（2026-12-14 17:43 CST）

- 独立复核发现完整 `REMOTE_BUNDLE` 对 `cp -p` 备份失败及回滚复制失败的处理不足。隔离候选现已要求所有文件快照和 loaded marker 成功后才开始目标写入；marker 写入失败在 install/bootout 前 fail-closed；恢复、bootout、bootstrap 或 stage 清理失败显式报告 `STARTUP_BUNDLE_ROLLBACK_INCOMPLETE`。
- 从真实远端 heredoc 提取到临时沙箱的行为测试覆盖备份失败、loaded marker 失败和恢复失败；最终相关套件 97/97 通过，`bash -n scripts/sync_omlx_volume.sh` 与 `git diff --check` 通过。早前有一次完整套件运行中的挂载夹具超时；单测单独通过，最终完整套件通过。
- 为保持本候选只负责挂载保护，移除未获独立授权的 `LITELLM_MASTER_KEY` 注入及相应候选测试；不对网关认证行为作此候选结论。
- 独立只读复核最终 `CLEAR / APPROVE`，无 CRITICAL/HIGH/MEDIUM；唯一 LOW 是 marker 失败夹具未单独记录 `launchctl bootout` 调用，当前失败顺序在 bootout 前中止。[完整复核报告](../evidence/j03-concurrency-test-code-review.md)。
- 结果仅适用于隔离候选。未提交、未安装、未 reload、未触碰 Mac-04；真实远端回滚、模型外盘发现、冷启动及推理仍未验证。
- 证据：[J03 远端启动包回滚修复](../evidence/tracki-j03-remote-bundle-rollback-fix-20261214T1743CST.json)。

### J03 Mac-04 17:45 只读状态刷新（2026-12-14）

- 经现有 SSH 别名只读复核：`/Volumes/Model` 仍挂载，APFS UUID 为 `74AFF121-F175-4001-BC1B-41108B19DB9B`；oMLX health 返回 HTTP 200。
- 系统域 LaunchDaemon 状态不可判：`sudo -n launchctl print` 要求密码，未尝试交互认证。HTTP 200 和卷挂载不证明外盘模型发现、推理或 LaunchDaemon 状态。
- 未安装候选、reload 服务、导入模型、卸载卷或改网络。证据：[Mac-04 J03 17:45 只读刷新](../evidence/tracki-j03-mac04-readonly-refresh-20261214T1745CST.json)。

### J03 Mac-04 17:48 只读复核（2026-12-14）

- 复读显示 `/Volumes/Model` 挂载、oMLX health HTTP 200；当前 `settings.json` 的 `model.model_dirs` 仍仅指向内置目录 `/Users/xiamingxing/.local/share/work-agent/models`，`model_fallback=false`。因此此前“恢复内置模型服务”的配置目标已由现态满足，没有再写配置或 reload。
- 系统域 LaunchDaemon 仍不可判：免密 sudo 被拒绝，未交互认证。未验证外盘模型发现、推理、冷启动或守护进程状态。
- 证据：[Mac-04 J03 17:48 只读复核](../evidence/tracki-j03-mac04-readonly-refresh-20261214T1748CST.json)。
- 已按现有协作 mailbox 向 B01 追加 J03 当前实测、候选审查和 B03 服务属主/恢复入口确认请求：[消息](../../../../Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/orchestrator-to-b01/tracki-j03-live-candidate-status-and-b03-route-20261214T1748CST-001.json)。该文件已通过 JSON/必需字段检查；尚无 B01/B03 ACK，未视为交接或授权。

### J03 Mac-04 17:57 只读复核（2026-12-14）

- 通过现有 SSH 别名、不使用 sudo，读取系统 launchd：`com.local.work-agent.studio-omlx-headless` 当前 `state=running`、`active_count=1`，运行程序为 oMLX App 内 Python。其 `last exit code=3` 是历史字段；当前 running 状态优先，不据此判为当前故障。
- Model 卷当前挂载在 `/Volumes/Model`，APFS UUID 为 `74AFF121-F175-4001-BC1B-41108B19DB9B`；oMLX health HTTP 200。`model_dirs` 仍仅为内置目录，`model_fallback=false`。
- `com.work-agent.model-volume-mount` 为 60 秒间隔任务；本次读取时不在运行，累计 runs=9115、last exit code=0。该退出状态不证明守护程序每次都正确核验 UUID；此逻辑仍待直接验证。
- 相比 17:48 回执，系统 LaunchDaemon 状态已由 UNJUDGED 更新为实测 RUNNING；旧回执保留，不改写。外盘模型发现、推理、冷启动和守护程序 UUID 判定仍未验收。未改设置、服务、卷、模型或网络。
- 证据：[Mac-04 J03 17:57 只读刷新](../evidence/tracki-j03-mac04-readonly-refresh-20261214T1757CST.json)。已向 B01 追加请其转交 B03/实际服务属主的责任及恢复入口确认；尚无 ACK，不视为交接或授权：[消息](../../../../Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/orchestrator-to-b01/tracki-j03-live-candidate-status-and-b03-route-20261214T1757CST-001.json)。

### J03 部署漂移只读对照（2026-12-14 17:59 CST）

- 对隔离候选执行 `scripts/install_model_volume_guard.sh --check`，只通过 SSH 读取对照，没有写入或重载远端。检查显示 3 个候选 helper 缺失、5 个 runner/guard/plist 文件内容不匹配；launchd 特权查询因 sudo 不可用为 UNKNOWN，命令退出码 3。完整路径见 [漂移回执](../evidence/tracki-j03-model-volume-guard-drift-20261214T1759CST.json)。
- 读取当前部署的 guard 源码确认它是旧版短实现：检查登记 UUID 是否可查询，随后按 UUID 请求挂载；没有候选中的有界查询、挂载点身份复核及卡住子进程 single-flight 保护。oMLX 当前仍运行、卷已挂载、服务健康 200，模型目录保持内置盘。
- 候选安装器 `--apply` 会暂存并写 8 个文件，且对挂载守护执行 bootout/bootstrap；未运行。当前“准备挂载保护”的工作还不能视作部署完成。外盘导入继续暂停，候选无 commit，未生产安装。
- 已向 B01 追加漂移事实并请求转交 B03/服务属主确认责任及恢复入口；尚无 ACK，不视为交接或生产授权：[消息](../../../../Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/orchestrator-to-b01/tracki-j03-live-candidate-status-and-b03-route-20261214T1759CST-001.json)。

### J03 三文件挂载守卫安装器收敛、回退边界修复及复核（2026-12-14 18:25 CST）

- 将 `install_model_volume_guard.sh` 安装事务收敛为仅三个系统目标：`/usr/local/libexec/work-agent-model-volume-common.sh`、`/usr/local/libexec/work-agent-model-volume-mount.sh`、`/Library/LaunchDaemons/com.work-agent.model-volume-mount.plist`；只重载专用 `com.work-agent.model-volume-mount`。不改五个用户态 runner 或 oMLX 模型设置。
- 独立复核先发现符号链接/非普通文件目标可能无法精确回滚。候选现已在检查阶段将符号链接标为 `UNKNOWN`，在 apply 备份前拒绝符号链接和非普通文件；增加相应行为覆盖。
- `bash -n` 通过；`tests.test_install_model_volume_guard` 24 项通过；`git diff --check` 及尾随空白检查通过。独立只读复核 `PASS`，未访问设备、未运行测试。
- 更新后的 `--check` 于 18:25 CST 远端只读实测：共享 helper 缺失，挂载守护脚本和 LaunchDaemon plist 与候选不一致；系统域 launchd 读取因 sudo 不可用为 `UNKNOWN`，退出码 3。未执行安装或 reload。
- 17:59 CST 记录“旧安装器会写 8 个文件”描述的是上一版安装器；现候选已收敛到上述 3 个目标。该历史记录保留，当前范围以本节及本节证据为准。
- 17:57 CST 最近一次现场读数显示 Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载、oMLX health 200、模型目录仍仅指向内置盘；这是时间戳读数，不是本次 18:25 重新采集。
- 候选保持 dirty 且未 commit；没有生产安装、服务重载、模型导入或配置更改。外盘模型导入继续暂停。证据：[J03 三文件守卫复核与漂移读数](../evidence/tracki-j03-narrow-mount-guard-review-and-drift-20261214T1825CST.json)。

### J05 VM 99110 当前恢复代次与源快照任务记录（2026-12-14 18:29 CST）

- 经 MBP 固定主机密钥 SSH 只读读取 exec-host-01：VMID 99110 仍为 stopped、`onboot=0`、配置虚拟网卡数 0；cloud-init `ipconfig0` 仍留有源 VM 的 192.168.77.11/24，但当前无 `net*` 设备。系统盘与 cloud-init 卷仍存在。
- PVE 的最新 `qmrestore` task log 明确记录 2026-12-12 15:32:54Z 从 PBS `vm/101/2026-12-11T17:30:05Z` 恢复 68,719,476,736 bytes，结果 `TASK OK`；随后隔离启动与关机任务分别为 15:33:45Z、15:34:02Z。现有 PBS verification 证据对同一快照报 0 errors。PBS 目录当前列出 2026-12-06 至 12-13 的 8 份源快照。
- 这确认当前克隆代次及源快照、恢复任务成功和当前无虚拟网卡/关机状态；不证明该代来宾文件系统或应用级恢复。此前一次性隔离启动授权已消耗；本轮未启动、恢复、清理 VM/备份或读取来宾/备份正文。
- 证据：[VM 99110 恢复代次与隔离读回](../evidence/tracki-j05-vm99110-source-generation-live-20261214T1829CST.json)。

### J03 Mac-04 最新运行态与三文件安装预检（2026-12-14 18:36 CST）

- 通过现有 SSH 别名只读复核：Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载；oMLX 当前 `running`、active count 1，loopback `/health` HTTP 200。挂载守卫 runs 9154、最近退出码 0，采样时处于周期任务间歇态；该退出码仍不能替代卷身份故障处理验收。
- 最新隔离安装器 `--check --host unit-mac-04` 退出码 3：共享 helper 缺失、挂载脚本和 LaunchDaemon plist 内容不匹配；因 sudo 不可用，系统域服务状态为 UNKNOWN。没有写入或 reload。
- 安装器已收敛到三个系统文件并只 reload 专用挂载守卫；不改 oMLX 配置、外盘模型导入、用户态 runner 或其他服务。隔离候选独立复核 PASS，目标只读预检如上；生产写入仍未获具体批准，B03/服务属主及独立恢复入口 ACK 未收到。未 commit/push。
- 证据：[Mac-04 运行态与三文件安装预检](../evidence/tracki-j03-live-status-and-three-file-install-preflight-20261214T1836CST.json)。

### J05 Mac-04 Time Machine 目标只读复核（2026-12-14 18:38 CST）

- 通过现有 SSH 别名读取 `tmutil destinationinfo` 与 `tmutil status`：无已配置备份目标；备份 session 未运行（`Running=0`）。
- 未启动备份、设置目的地或读取备份内容；这不证明机械盘健康、历史备份存在或可恢复。此前用户选择“暂时只接盘，稍后再设置”的边界继续生效。
- 证据：[Mac-04 Time Machine 目标状态](../evidence/tracki-j05-mac04-timemachine-destination-live-20261214T1838CST.json)。

### J05 修复后的自然同步周期验收（2026-12-14 18:42 CST）

- MBP 上现役 `com.localbrain.scheduled-jobs` 于 15:00 调用主工作树 `scripts/sync-backups.sh`；18:42 只读状态显示任务已退出、`last exit code=0`。调度日志最后一次修改时间为 15:00:11，最新备份结果为 `SYNC_OK`，记录最新 VM102 归档为 12-13、PVE 配置归档为 12-14，后续无失败告警。
- 当前脚本保留 `--ignore-existing` 追加语义，并排除 `vzdump-*.tmp`；本次自然周期成功是 `.tmp` 修复后的运行证据。目标目录元数据可见 QEMU101、QEMU102、LXC110 最新 finalized 归档均为 12-13。
- 此次没有读取或哈希归档载荷；`SYNC_OK`、文件名及调度退出码不证明副本字节一致、应用一致性或实际恢复能力。12-14 21:00 PVE 备份窗口尚未发生，下一次 MBP 同步排程为 12-15 03:00 CST。
- 未手动触发同步、读取备份正文、删除/覆盖文件、修改调度或 PVE 状态。证据：[J05 .tmp 排除后的自然同步结果](../evidence/tracki-j05-natural-sync-success-after-tmp-exclusion-20261214T1842CST.json)。

### J05 MBP 副本故障域与 Time Machine 目标匹配复核（2026-12-14 18:45 CST）

- `~/Backups/um870-dump` 与 `~/Backups/um870-host-config` 实际落在 MBP 内置 `/dev/disk3s5` APFS Data 卷，物理位置为 Internal；SMART 状态 Verified、约 591 GiB 可用。PVE 归档副本共 43 个、合计约 35.5 GB。该追加副本与 MBP 主机共用同一内置盘，不能作为 MBP 整机故障的独立故障域副本。
- `tmutil destinationinfo -X` 返回一个 `Kind=Local`、名称 `HD`、配额 595 GB 的目标记录；`tmutil status` 为 `Running=0`。当前已挂载卷列表没有名为 HD 的卷；可见外置盘的 APFS 卷名为 `MEDIA`、UUID `5E7B08C2-01A4-4DDD-B76C-9454DD6EB29B`，无法把该卷与 TM 的 HD 目标记录匹配，因此当前目标可用性保持 UNKNOWN，不把登记记录算作可用备份。
- 18:49 CST 的只读 `tmutil latestbackup` 进一步尝试读取最近备份元数据，但系统报 `com.apple.backupd` 错误码 18：`Failed to mount backup destination`；`tmutil listlocalsnapshots /` 没有返回快照标签。由此确认当前无法从登记的 HD 目标挂载读取最近备份元数据；仍不能据此断言历史备份数据已丢失。
- `tmutil latestbackup` 命令本身触发了系统自动挂载目标的尝试，该尝试以错误码 18 失败；未执行单独挂载/卸载命令、启动备份、读备份载荷或更改目标。HD 目标不可用的具体原因及历史备份存在性仍未知，需后续核对目标介质身份及连接路径。证据：[MBP 备份副本故障域及 TM 目标读回](../evidence/tracki-j05-mbp-backup-fault-domain-and-tm-target-live-20261214T1845CST.json)、[MBP TM 目标挂载失败回执](../evidence/tracki-j05-mbp-tm-destination-mount-failure-20261214T1849CST.json)。
- 已向 B01 发送补充读数并请其转交 B03/实际 Time Machine 属主确认 HD 目标介质和恢复入口；消息 `tracki-j05-mbp-tm-mount-failure-20261214T1849CST-002.json`。截至本次读数无服务属主 ACK，未尝试修复挂载或变更目标。

### J05 MBP Time Machine 配置根因增量（2026-12-14 18:52 CST）

- 只读解析 `/Library/Preferences/com.apple.TimeMachine.plist`：`AutoBackup=0`（自动备份关闭）；`LastBackupActivity=2026-10-06-191240`；目标登记为 `HD`，目标卷 UUID `5745E302-E1BE-44BB-A844-3705E21BC4C9`。当前已核对的内置 Data UUID `A967C413-E7EC-4E4F-B195-577EE3AA8AAB` 与外置 `MEDIA` UUID `5E7B08C2-01A4-4DDD-B76C-9454DD6EB29B` 均不匹配目标 UUID。
- 偏好文件缓存一条 2026-10-06 的快照/一致性扫描时间、约 411.5 GB 已用及约 183.5 GB 可用；这些是缓存记录，不是当前卷读数或数据完整性证明。结合 `tmutil latestbackup` 自动挂载失败（backupd 18），当前可确定自动备份关闭且目标介质不可达；历史备份实际存在性、可读性与可恢复性仍 UNKNOWN。
- 未启用自动备份、选择新目标或进行再次挂载尝试。证据：[MBP TM 自动备份关闭与旧目标 UUID 漂移](../evidence/tracki-j05-mbp-tm-autobackup-disabled-stale-destination-20261214T1852CST.json)。
- 已经现有 Track-B 协作 mailbox 向 B01 报告自然同步成功、MBP 内置盘副本的故障域限制和 TM `HD` 目标 UNKNOWN，请 B01 转交 B03/实际备份属主确认独立副本的目标及恢复责任；消息为 `tracki-j05-sync-and-backup-fault-domain-20261214T1846CST-001.json`。截至 18:46 CST 尚无 ACK；消息发送不等于属主接单或恢复目标获批。

### J05 PBS 异机副本抽样摘要复核（2026-12-14 18:58 CST）

- 使用现有只读审计 `python3 scripts/pve_backup_integrity_audit.py --json`，在 PBS 源端与 MBP 本地各自重新计算一份最新共有归档 `vzdump-lxc-110-2026_12_13-23_15_06.tar.zst` 的 SHA-256，结果均为 `f7297dc1bc12446a57ee7aee9ef8c3955db0d656b9069a257e305fa19d307890`，该样本 `match`。
- 源端当前列出 23 份归档，本地保留 43 份；其中 23 份同名共有、20 份仅本地保留、0 份仅源端存在。总体 `coverage_state=local_retention_only`。抽样只核验 1 份，不代表其余 22 份的逐字节完整性，也不证明应用级恢复；20 份旧本地归档的保留目的和恢复价值仍待属主确认。
- 未运行同步、未写远端、未改备份、未读取来宾文件内容。证据：[PBS/MBP 最新共有归档抽样摘要复核](../evidence/tracki-j05-pbs-cross-copy-sample-hash-20261214T1858CST.json)。

### J05 PBS/MBP 当前共有归档全量摘要复核（2026-12-14 19:02 CST）

- 使用同一只读审计，对源端与 MBP 当前所有 23 份共有归档分别重算 SHA-256；23/23 均逐字节摘要匹配，审计 `verdict=green`、`coverage_state=local_retention_only`。未发现本地或远端共有文件摘要漂移。
- 覆盖面仍是源端 23 份、本地 43 份、20 份仅本地保留、0 份仅源端存在。20 份 local-only 归档是较旧的 VM101/102 备份；本次确认它们不在当前源端列表，但未推断其保留责任或恢复价值。`green` 只代表 23 份当前共有归档通过全量双方哈希，不代表 20 份旧归档有独立副本、源端压缩内容可恢复、或应用级恢复通过。
- 未启动同步、未写入/删除/覆盖源或副本、未读取来宾内容。证据保存了 23 项源端/本地摘要及覆盖列表：[全量 PBS/MBP 摘要复核](../evidence/tracki-j05-pbs-cross-copy-full-hash-20261214T1902CST.json)。

### J01 Mac-03 网络健康与调度告警只读刷新（2026-12-14 19:09 CST）

- 通过 MBP 严格 SSH 读取 Mac-03 现役状态。19:05 的站点网关 cron 采样为 ICMP/TCP 443/TCP 80 全部成功、`alert=false`；同一自然周期 `service_incidents` 与 `service_health` 均 `ok/rc=0`，3 个登记 DNS/HTTPS endpoint 均 PASS。
- 独立 `schedule-schedule-missing-station-gateway-observer` 告警仍为 firing，count=5，最后告警时间 18:26，投递状态 delivered。Mac-03 当前 `tools/schedule_check.py` 工作副本相对 HEAD 有本地改动，SHA 为 `39dd9772…`；它把 cron-backed 列表硬编码为两个脚本，因此把 manifest 和 crontab 都已声明/运行的 station gateway observer 错误送入 LaunchAgent 检查。属检查器回归，不是观察任务缺失。
- 现役 Fleet Ops checkout 含大量未归属 dirty/untracked 改动；隔离候选基于相同 HEAD，仅一文件，已有候选级独立 Review 与历史定向测试，但没有服务属主 ACK，也未部署。未替换共享工作树文件、未清除告警或改调度。
- 已通过现有 B01 mailbox 请求协调源端属主确认及干净的应用路径；该请求不含生产安装授权。证据：[J01 19:09 运行态与调度告警刷新](../evidence/tracki-j01-runtime-and-schedule-alert-refresh-20261214T1909CST.json)。消息：`tracki-j01-schedule-check-owner-ack-20261214T1910CST-001.json`。

### J03 Mac-04 oMLX 监听身份增量只读核验（2026-12-14 19:13 CST）

- `/Volumes/Model` 当前挂载；非特权 `diskutil info -plist` 未能读取卷 UUID，保持 UNKNOWN。`127.0.0.1:8000/health` 返回 HTTP 200，监听 PID 83487 的进程名为 `omlx-server`，PPID=1。
- `~/Library/LaunchAgents/com.omlx.server.plist` 的 Label 虽为 `com.omlx.server`，其 ProgramArguments 实际声明 `/usr/bin/ssh` 客户端；检查的 `system` 与 `gui/501` 域均未找到该 label。故该 plist 不是 oMLX 服务所有权证据，HTTP 200 也不证明推理/模型就绪。
- 只读查询未能确认监听服务的受管属主和卷 UUID；未改设置、未重载服务、未加载模型。证据：[Mac-04 oMLX 服务身份读回](../evidence/tracki-j03-mac04-service-identity-readonly-20261214T1913CST.json)。

### J03 Mac-04 无头运行态与模型根只读复核（2026-12-14 19:18 CST）

- 更新此前“内置 oMLX 服务停止”的判断：系统域 `com.local.work-agent.studio-omlx-headless` 当前 `running`，`RunAtLoad=true`、`ProcessType=Background`、以 `xiamingxing` 身份运行，程序来自 `/Applications/oMLX.app` 内置 Python runtime。`/health` HTTP 200。系统 daemon 已证明不依赖 GUI LaunchAgent 才能运行；重启后 FileVault 解锁/冷启动仍未验证。
- `~/.omlx/settings.json` 有效 `model_dir` 与唯一 `model_dirs` 都指向现存的内置路径 `/Users/xiamingxing/.local/share/work-agent/models`，`model_fallback=false`；外置 `/Volumes/Model` 虽挂载但未纳入目录。因此当前配置符合暂停外盘导入、保留内置服务的状态，无需执行先前讨论的恢复配置操作。
- `/v1/models` 未带鉴权返回 401；既有健康约定的 `~/.omlx/admin_api_key` 在该用户 home 下缺失。未读取或回显其他密钥来源；模型 catalog、加载模型、推理和冷启动仍未验收。已通过 B01 mailbox 请求转交 B03/实际 oMLX 属主确认预期模型根和只读 catalog 的批准凭据入口。证据：[Mac-04 无头运行态与模型根复核](../evidence/tracki-j03-mac04-headless-runtime-and-model-root-20261214T1918CST.json)。

### J03 Mac-04 FileVault 与无头服务复核（2026-12-14 19:23 CST）

- 经现有 SSH 只读复核：FileVault 当前为 Off；系统域 `com.local.work-agent.studio-omlx-headless` 为 running，PID 83487，`/health` HTTP 200。目标机报告启动时间为 12-08 09:58 CST，因此本次没有验证重启后行为或登录窗口状态。
- 这排除了当前需要 FileVault 预启动解锁这一特定阻塞；系统域 LaunchDaemon 的配置与当前运行也支持它不依赖图形 LaunchAgent。仍不将此点时读数视作冷启动验收。`launchd` 保留的 `last exit code=3` 与当前 running 并存，需属主结合日志解释，不据此判为当前故障。
- 未重启、未读凭据、未触发模型加载/推理、未变更服务或设置。证据：[Mac-04 FileVault 与受管无头服务读回](../evidence/tracki-j03-mac04-filevault-managed-daemon-readback-20261214T1923CST.json)。

### J03 Mac-04 Model 卷身份与 oMLX 模型池健康复核（2026-12-14 19:25 CST）

- 只读确认 `/Volumes/Model` 已挂载，APFS、2.0 TB、UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，与此前登记 UUID 匹配。oMLX `/health` JSON 为 healthy，默认 `MiniCPM5-1B-MLX`，模型池 2 个、已加载 1 个。
- 有效 `model_dir` 与唯一 `model_dirs` 仍仅为内置 `~/.local/share/work-agent/models`，`model_fallback=false`；外置卷尚未加入。系统 LaunchDaemon `RunAtLoad=true`。这证明当前已有一个模型在服务进程内加载，但没有发起新推理，不能据此证明模型推理、外盘模型发现或重启后恢复。
- 未读密钥、未加载/卸载模型、未重启服务、未更改设置或卷。证据：[Mac-04 Model 卷身份与模型池健康读回](../evidence/tracki-j03-mac04-model-volume-and-pool-health-20261214T1925CST.json)。

### J03 历史内置推理证据订正（2026-12-14 19:30 CST）

- 复核原始回执 `.omo/evidence/tracki-j03-mac04-native-minicpm-inference-20261213T052906CST.json`：12-13 05:29 CST 在 `unit-mac-04` 使用内置默认 MiniCPM5 发送一次有界 loopback 请求，HTTP 200、返回 `4`、`finish_reason=stop`，随后 `loaded_count=1`。认证值只在目标机进程内存读取并置于 Authorization header，没有回显或落盘。
- 因此“内置模型实际推理”已有真实成功证据；12-14 的只读刷新只是没有重发推理，不能表述成从未验证或功能阻塞。12-14 当前推理未重验；外盘模型发现/推理与重启后冷启动仍未验证。原始证据保留不改。
- 订正证据：[J03 历史推理资格状态对账](../evidence/tracki-j03-prior-native-inference-evidence-reconciliation-20261214T1930CST.json)。

### J01 Mac-03 checker 误报与站网关自然样本刷新（2026-12-14 19:31 CST）

- 现役 `tools/schedule_check.py --json` 仍以 SHA `39dd9772…` 输出 1 条 `schedule-missing`：station-gateway-observer 被当作缺失 LaunchAgent。19:30 自然样本中的 192.168.77.1 ICMP、TCP 443/80 均为 ok，`alert=false`。
- 结合此前已确认的 manifest 与 crontab 声明，当前运行告警仍是 checker 误报，未证明站点网关故障。19:10 属主确认请求尚无回执；未替换共享工作树、未部署隔离候选、未改告警或调度。证据：[J01 现役 checker 与 19:30 网关样本](../evidence/tracki-j01-live-checker-and-gateway-sample-20261214T1931CST.json)。

### J03 Mac-04 鉴权原生 catalog 现读（2026-12-14 19:34 CST）

- 使用目标机原生 `settings.json` 中的 API key，在目标进程内存读取后仅放入 loopback Authorization Bearer 头，对 `/v1/models`、`/v1/models/status`、`/admin/api/models` 执行只读 GET；三个接口均 HTTP 200。没有把 key 或原始模型路径写入输出。
- 当前 catalog 有 MiniCPM5（默认且已加载）及 Qwen3-4B（未加载），两者路径都归类到内置 `~/.local/share/work-agent/models`；外置 Model 卷未用于任何模型条目。此前“认证 catalog 不可读”的阻塞已解除；缺失 `~/.omlx/admin_api_key` 镜像仅影响旧 health script 的自动鉴权路径，不代表原生服务没有凭据。
- 未加载模型、未发推理、未改设置或重启服务。外盘模型发现/推理、重启后恢复仍未验收，外盘导入继续暂停。证据：[Mac-04 鉴权原生 catalog 现读](../evidence/tracki-j03-mac04-authenticated-native-catalog-live-20261214T1934CST.json)。


### J03 Mac-04 受管服务与 stderr 有界诊断（2026-12-14 19:39 CST）

- 只读刷新确认 `com.local.work-agent.studio-omlx-headless` 当前 `running`，运行计数 2171，launchd 最近一次退出码仍为 3；有效模型根为一个内置根，未配置 `/Volumes/Model`。已批准的“恢复内置模型目录”目标状态当前已经成立，因此本轮没有写设置或 reload。
- 脱敏统计最近 100 行 stderr 有 35 次 HTTP 401、2 次 5xx，没有 Traceback、权限错误、缺路径、端口绑定或连接错误；最近 120 行的 401 集中在 `/v1/models`（25）、`/api/status`（7）及一次 `/v1/chat/completions`。这与旧健康探针未带 API 鉴权相符，但仍不足以证明历史 launchd 退出码 3 的原因。未输出原始日志或凭据。
- 退出码 3 的归因仍 UNKNOWN；外盘导入继续暂停。外盘发现/推理、重启后冷启动及当前推理未验证。本轮未触发推理、模型装载或服务重启。证据：[Mac-04 stderr 与受管服务有界诊断](../evidence/tracki-j03-mac04-daemon-stderr-bounded-diagnostic-20261214T1939CST.json)。


### J03 Mac-04 当前进程连续运行时间与退出码语义（2026-12-14 19:41 CST）

- 对 launchd PID 83487 作只读 `ps` 复核：进程启动于 2026-12-12 23:22:48，当时已连续运行约 1 天 20 小时；`launchctl` 当前仍报告 running、runs=2171、last exit code=3。由此，退出码 3 是此前终止记录，不表示现役进程当前正循环崩溃；此前退出原因仍 UNKNOWN。
- 结合 19:39 现读，内置模型根配置已处于单根状态、无外盘根；本轮不再应用先前已批准的配置恢复，也不重启。外盘导入仍暂停，挂载守护候选尚未生产安装；外盘推理和真正冷启动/缺盘恢复仍未验收。
- 证据：[Mac-04 当前进程时长与历史退出码](../evidence/tracki-j03-mac04-process-uptime-and-historical-exit-code-20261214T1941CST.json)。


### J03 Mac-04 401 客户端来源排查（2026-12-14 19:44 CST）

- 从 stderr 只取脱敏形状后，最近 401 内容为 `API key required`，端点是 `/v1/models` 与 `/api/status`；服务日志未包含可用于归因的客户端地址或身份。
- 只读检查 Mac-03 当前 Fleet Ops `unit_endpoint_health.py`（SHA `4f7b07b…376c25c`）：可见端点字面量是 `/health`，没有凭据引用；它不能解释这两条受保护 API 的 401。来源仍 UNKNOWN，不把原生 oMLX 密钥复制到采集节点，也不据此改健康判据。证据：[J03 401 客户端来源排查](../evidence/tracki-j03-auth-401-client-attribution-20261214T1944CST.json)。


### J01 Mac-03 checker、cron 与自然样本现读（2026-12-14 19:50 CST）

- 现役 `tools/schedule_check.py --json` 仍报一条 `station-gateway-observer` 的 `schedule-missing`，SHA `39dd9772…654fd` 与 19:30 一致；Mac-03 实际 crontab 中有一条每 5 分钟运行的观察器项。
- 19:50 自然样本 ICMP、TCP 443、TCP 80 均 `ok`，`alert=false`。这支持“当前告警是 checker 误报”，不证明观察器所有功能或更广泛网络健康。
- Fleet Ops 源属主 ACK 仍未收到；依据现有请求，未修改共享 checkout、schedule 或告警。证据：[J01 checker、cron 与自然样本](../evidence/tracki-j01-checker-cron-and-natural-sample-live-20261214T1950CST.json)。


### J01 Candidate 与现役脏检查器的替换边界（2026-12-14 19:55 CST）

- 只读核对既有隔离候选 `/private/tmp/fleet-ops-j01-schedule-check-candidate-20261214`：基线为 `8b54b20d…`，唯一改动文件是 `tools/schedule_check.py`，相对该基线仅将 shebang 改为 `/opt/homebrew/bin/python3.13`；文件 SHA-256 为 `5010022a…b0a3`。该基线本身已有从 `config/hub-crontab.toml` 派生 cron-backed 名单并对清单读取失败 fail-closed 的实现。
- 当前 Mac-03 现役文件 SHA `39dd9772…` 仍将 `station-gateway-observer` 报为缺失；19:50 真实 cron 项与自然样本已确认 observer 在运行且网络探测健康。将候选应用到现役环境意味着替换整个现役脏文件为基线逻辑加解释器变更，不能把它描述成在现役文件上只改一行。
- 该操作需先取得 Fleet Ops 源属主 ACK、确认现役脏文件可保全及干净恢复路径。当前未改候选、共享 checkout、运行文件、告警或调度；未运行测试。证据：[候选与现役替换边界](../evidence/tracki-j01-candidate-vs-live-replacement-boundary-20261214T1955CST.json)。


### J03 Mac-04 内置服务与既有外盘 Runtime 共存（2026-12-14 20:01 CST）

- 使用正确的 macOS `/bin/launchctl` 复核后，系统域 `com.local.work-agent.studio-omlx-headless` 为 running（PID 83487，健康端点 200；默认 MiniCPM5，模型池 2、加载 1）。此前用不存在的 `/usr/bin/launchctl` 查询没有有效结果，现以正确路径订正；未改服务。
- 同机既有 `com.omlx.autostart`、`com.omlx.gateway`、`com.omlx.resident` 三个系统 LaunchDaemon 也在运行；另有两个模型进程从 `/Volumes/Model/LMStudio/` 启动并监听 loopback 8082/8083，健康 GET 均 200。4000 gateway 的 `/health` 返回 401，说明端点要求认证，不能据此判定业务健康。
- 因此“外盘模型目录导入暂停”与“现有外盘服务停止”是两件事：外盘服务仍活动。本次未停止或重配任何服务、卷或模型；尚未核验这些服务的启动顺序、卷 UUID/缺盘恢复或外盘推理。已请求属主确认这些现役服务是否属预期运行，以及由谁负责 Model 卷冷启动和缺盘恢复。证据：[Mac-04 内置与外盘运行时共存只读读回](../evidence/tracki-j03-mac04-coexisting-native-and-external-runtimes-live-20261214T2001CST.json)。


### J03 外盘运行时启动器归属收敛（2026-12-14 20:07 CST）

- 只读读取 Mac-04 三个 `com.omlx.*` 系统 LaunchDaemon 的指定 plist 字段及运行进程：它们配置为 `xiamingxing` 用户、`RunAtLoad=true`、`KeepAlive SuccessfulExit=false`，以 SSH 回环调用同一用户目录下的三个 runner。runner 由该本地账号拥有，但这不证明实际服务属主。
- 两个外盘模型进程由 `/Applications/oMLX.app` 随附 Python 运行，UID 为 `xiamingxing`，分别监听 loopback `8082/8083`、路径在 `/Volumes/Model/LMStudio/`；其 PPID=1。`launchctl procinfo` 要求 root，因此没有进一步提升权限；具体 runner 与模型进程的父子/创建关系仍未知。
- 这确认了三个外盘 SSH wrapper 与内置系统域 oMLX 服务是不同运行路径，但不能判定是否符合“暂停外盘导入”的原意。未读取 runner 正文、私钥或 API 凭据，未停止/重载服务、未加载模型、未推理、未运行测试。下一步仍需实际服务属主确认保留运行及冷启动/缺盘恢复责任。证据：[外盘启动器与进程身份只读读回](../evidence/tracki-j03-external-runtime-launcher-attribution-20261214T2007CST.json)。


### J03 外盘模型目录与加载状态端点实测（2026-12-14 20:10 CST）

- Mac-04 现有 `127.0.0.1:8082` 和 `:8083` 的 `/health`、`/v1/models`、`/v1/models/status` 均返回 200；catalog 分别列出 Devstral 24B 8-bit 与 GLM-4.7-Flash MLX 8-bit 的 `/Volumes/Model/LMStudio/` 路径。两个服务的 `/api/ps` 和 `/api/status` 均 404；`/v1/models/status` 只返回 catalog，不证明已加载。
- 同时读到系统物理内存约 128 GiB、free pages 188,731（约 2.88 GiB）；8082/8083 Python 进程 RSS 分别约 0.30/8.56 GiB。由于加载状态不明且强制推理可能触发大权重加载，本轮未发 POST，也未用 RSS 推断加载成功。
- 外盘导入保持暂停；没有加载模型、推理、改设置、重启或卸载卷。下一步需要实际属主确认可用的短时推理窗口、服务提供的加载态字段与内存中止阈值。证据：[外盘模型端点与加载状态只读读回](../evidence/tracki-j03-external-model-endpoints-and-load-state-20261214T2010CST.json)。


### J03 Fleet Ops 外盘运行时源端与部署漂移对账（2026-12-14 20:16 CST）

- Fleet Ops 的 `hosts/unit-mac-04/omlx/README.md` 将外置 Model-volume 栈定义为独立于原生 oMLX 的预期运行路径，并声明仓内目录为源、`/Volumes/Model` 为部署产物。当前 Fleet Ops checkout 为 `main`，比 `origin/main` ahead 2；因此本地声明可定位，但尚不能证明已与远端权威同步。
- 对 Fleet Ops 运行 `scripts/sync_omlx_volume.sh --check`：模型清单、`run-autostart.sh`、`run-resident.sh` 一致；`run-gateway.sh` 漂移（源 `e1aba6f6…`、部署 `f54ed1b5…`），gateway fallback block 也漂移。`com.omlx.gateway` 单项只读状态为 running；其余 launchd 状态因目标机没有 sudo 票据而被检查器跳过。检查还报告 50 个历史备份归档，未读取或清理。
- 未运行 `--push`：其实现会同步外置卷文件并 bootstrap/kickstart 三个 LaunchDaemon，范围大于单一 gateway 差异。未写文件、重载/重启服务、加载模型、推理、卸载卷或清理备份。下一步需由实际服务属主确认源端版本及维护窗口，并为 gateway runner/fallback 准备单面、可回退的精确变更。
- 证据：[Fleet Ops 源端与 Mac-04 部署漂移只读核验](../evidence/tracki-j03-mac04-fleetops-declared-vs-deployed-drift-20261214T2016CST.json)。


### J03 20:16 漂移结果根因订正（2026-12-14 20:23 CST）

- 订正 20:16 记录中的 fallback `DRIFT` 解读：读取源端及部署端 fallback 片段后以 YAML 解析器比较，六条映射语义完全一致。检查器把 flow sequence 与 block sequence 的等价写法当成漂移；先前 `--check` 的 fallback 红项是假阳性，不代表模型级联不同。
- runner 的 SHA 差异则是真实行为差异：部署版额外从本机凭据文件读取值并导出 `LITELLM_MASTER_KEY`。没有读取凭据内容、没有记录路径；源端仓库配置中没有该环境变量引用。它是否被运行时或客户端依赖仍为 UNKNOWN，因此不可直接用仓内 runner 覆盖部署版。
- 未改 runner、fallback、服务、客户端认证或检查器。下一步应先由服务属主确认额外认证注入的用途及权威归属；再分别处理语义比较误报与 runner 的受控源端化。证据：[Gateway 漂移根因与 fallback 语义对账](../evidence/tracki-j03-mac04-gateway-drift-root-cause-20261214T2023CST.json)。

### J03 Mac-04 内置服务 20:31 CST 现读

- 只读复核 `system/com.local.work-agent.studio-omlx-headless`：running、active_count=1、runs=2171、PID 83487，保留字段 `last exit code=3`。设置权限 0600，唯一 `model_dirs` 条目及 `model_dir` 都是内置模型目录，`model_fallback=false`；loopback 健康 HTTP 200、healthy、默认 MiniCPM5-1B-MLX。
- 现态仍满足此前明确批准的内置模型服务恢复范围；没有改设置、重载服务、读取凭据、加载模型或触碰外置卷。last exit code 3 的来源仍未知；本读数不证明推理质量、模型来源、冷启动或缺盘恢复。
- 证据：[Mac-04 内置服务 20:31 CST 现读](../evidence/tracki-j03-mac04-internal-service-live-refresh-20261214T2031CST.json)。

### J03 Fleet Ops fallback 检查器候选复核（2026-12-14 21:03 CST）

- 在独立 Fleet Ops worktree `/private/tmp/fleet-ops-j03-fallback-semantic-20261214`（基线 `1a83d80fde5a44c4276f694a55e127c1661e4ced`）收敛 fallback 语义比较。单一 `scripts/omlx_fallback_block.awk` 同时用于本地提取、通过 SSH stdin 的远端提取及行为夹具；解析或读取失败保持 `UNJUDGEABLE`，不折成 MATCH。独立只读复核为 CLEAR / APPROVE，报告位于候选 worktree `.omo/evidence/j03-fallback-semantic-check-code-review.md`。
- `bash -n`、py_compile、`git diff --check` 通过；四个定向测试模块共 30 项通过。实际只读 `bash scripts/sync_omlx_volume.sh --check` 现报 fallback `MATCH`，确认此前 fallback DRIFT 为 flow/block YAML 等价表达导致的误报。真实 runner 漂移仍在（源 `e1aba6f6009e`、部署 `f54ed1b51ce8`），目标机无 sudo 票据所以 launchd 检查仍 SKIP；整体检查退出码 1。runner 额外认证环境变量的使用依赖仍 UNKNOWN。
- 候选尚未 commit/push/安装/部署；未重载服务、未触发模型加载或推理。未执行广范围 `--push`。不得用本候选的独立复核替代生产采纳授权或 J03 完整验收。证据：[fallback 检查器候选与现场只读结果](../evidence/tracki-j03-fallback-semantic-check-candidate-20261214T2103CST.json)。

### J03 21:03 runner 认证依赖状态订正（2026-12-14 21:05 CST）

- 订正 21:03 候选回执中“run-gateway.sh 的 `LITELLM_MASTER_KEY` 依赖 UNKNOWN”：此前 05:18 CST 只读检查已确认安装版 LiteLLM 会直接读取该环境变量用于代理 master-key 认证；部署 runner 的 AetherForge key 注入是现役有效来源。没有读取或回显密钥值。当前仍未知的是实际哪些客户端依赖该认证，以及规范源端应如何保留该注入。
- 因而不可用当前源端 runner 做广范围 `--push`，这可能移除现行认证边界。此次 fallback 检查器候选不修改 runner；fallback `MATCH` 不解决 runner 源/部署漂移。没有生产变更。证据：[runner 认证依赖订正](../evidence/tracki-j03-fallback-semantic-status-correction-20261214T2105CST.json)，原始运行时证据：[LiteLLM master-key 依赖](../evidence/tracki-j03-litellm-master-key-runtime-dependency-20261214T0518CST.json)。


### J03 LiteLLM 网关认证源端候选（2026-12-14 21:16 CST）

- 在隔离 Fleet Ops worktree `/private/tmp/fleet-ops-j03-gateway-auth-source-20261214` 基于 `1a83d80fde5a44c4276f694a55e127c1661e4ced`，将现役 gateway runner 的本地凭据注入行为纳入 canonical source：仅当凭据文件可读时向 LiteLLM 子进程导出 `LITELLM_MASTER_KEY`，不输出值；缺少凭据时保持原行为。仅修改 runner 与 `GatewayExitCodeContractTests`。
- 真实执行候选脚本的隔离行为测试使用临时 HOME、测试 sentinel 及 curl 替身；验证 LiteLLM 收到变量且 stdout/stderr 不包含 sentinel。定向测试 6/6 PASS，`sh -n` 与 `git diff --check` PASS。独立只读审查 CLEAR / APPROVE，报告位于候选 worktree `.omo/evidence/j03-gateway-auth-source-code-review.md`。
- 候选未提交、未推送、未安装、未部署。没有读取真实凭据值或改动远端主机/服务。该本地测试不代表生产验收；客户端依赖清单仍未知，现役源/部署差异仍待实际服务属主的变更窗口与精确部署授权。证据：[网关认证源端候选与验证](../evidence/tracki-j03-gateway-auth-source-candidate-20261214T2116CST.json)。

### J03 网关认证与 fallback 组合候选复审（2026-12-14 21:36 CST）

- 独立组合审查最初为 BLOCK：fallback 提取器可能把渲染配置内的嵌套注释带回本机。已在同一隔离候选中修复：输出前剥离整行及行内 YAML 注释，保留引号内 `#`；补充 header/nested/inline secret-sentinel 负向测试。原 BLOCK 报告保留。
- 最新独立复审 CLEAR / APPROVE，无 HIGH/MEDIUM；复审只读、未跑测试或访问设备。最终定向套件 60/60 PASS，shell 语法、py_compile、diff check PASS。
- 现役 `bash scripts/sync_omlx_volume.sh --check`：fallback `MATCH`；runner 仍为真实 DRIFT（候选 `f34bc4fd2dee`，部署 `f54ed1b51ce8`）；launchd 检查因无 sudo 票据 `SKIP`，因此状态仍不可判；整体退出 1。远端状态未改变；50 份历史备份仅计数、未读未清理。
- 候选仍未提交、未部署或重载。CLEAR 只适用于六文件本地组合候选，不构成生产授权。真实客户端认证边界、LaunchDaemon HOME/key 可读、HTTP 匿名拒绝/持钥允许及重启后行为仍需具备恢复路径的维护窗口验收。证据：[J03 组合候选复审与现场只读核验](../evidence/tracki-j03-gateway-composed-candidate-20261214T2136CST.json)；独立复审：[组合候选修复复审报告](/private/tmp/fleet-ops-j03-gateway-auth-source-20261214/.omo/evidence/j03-gateway-auth-source-composed-recheck-code-review.md)。
- 已通过现有 Genesis collaboration mailbox 向 B01 发送状态/属主路由请求并抄送 B03，要求确认 `com.omlx.gateway` 实际属主及该 runner 精确变更的接收人与维护窗口。消息已写入邮箱待 ACK，不表示对方已读取或接单；不含部署授权。消息：[J03 组合候选状态与属主路由](../../../../Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/orchestrator-to-b01/tracki-j03-gateway-composed-review-status-20261214T2138CST-001.json)。

### J05 12 月 14 日 PBS 备份镜像同步（2026-12-14 21:48 CST）

- 发现 15:00 定时同步早于 PVE 当晚备份；远端有 12 月 14 日 VM101/VM102 两份新归档而 MBP 尚未镜像。按既有 append-only `scripts/sync-backups.sh` 手动补跑，单一 rsync 进程自然完成，`SYNC_OK`，最新归档 VM102；同步器同时生成/镜像当日 PVE 配置归档。无覆盖或删除。
- 随后 `pve_backup_integrity_audit.py --sample-size 2 --json` 对最新两份 VM 归档分别在本地和 PVE 重算 SHA-256，均匹配。镜像现有 45 份、源端 23 份、共同 23 份；没有 remote-only 归档。22 份较旧 local-only 归档保留，未做清理。总体 `coverage_state=local_retention_only`，表示历史保留集不同，不代表双向镜像完全相同。
- 随后对两份最新归档执行只读 `zstd -t`，两份压缩流均完整，合计解压流长度 5,958,248,960 bytes，退出码 0。
- 再在 PVE 端分别将两份归档流式解压到 `vma verify /dev/stdin -v`：VM101 读取完整 64 GiB 虚拟盘数据，VM102 读取完整 48 GiB，均覆盖配置、磁盘及 VMA 校验并以退出码 0 结束。未写恢复目标、未启动来宾。
- 这是传输哈希、压缩流和 VMA 容器记录完整性证据，不是客户机启动、文件还原或应用级恢复证明。未触发 PBS prune，未运行 VM99110，也未改 PVE 配置/备份策略。证据：[J05 12 月 14 日追加同步与校验](../evidence/tracki-j05-dec14-pbs-mirror-sync-20261214T2148CST.json)。
- 22:00 CST 只读预检显示 `exec-host-01` 上 VMID 100 不存在且为 PVE 当前 `nextid`，`vm-fast` 可用 1,951,763,782 KiB；现有 VM99110 保持 stopped/onboot=0/无网卡。VM101/102 归档原配置均包含 vmbr0 网卡及 onboot=1，guest agent=1。准备的有界恢复合同为将最新 VM101 归档恢复至 VMID 100、先删全部网卡并禁自启、隔离启动一次后查询 guest agent、再关机并保留隔离副本；尚未执行，需创造者对这一具体存储/运行操作明确批准。证据：[J05 隔离恢复预检](../evidence/tracki-j05-dec14-isolated-restore-preflight-20261214T2201CST.json)。

### Mac-04 模型卷与 Time Machine 只读复核（2026-12-14 21:54 CST）

- 从 MBP 严格 SSH 只读实测：2TB 外置 `Model` 卷仍挂载，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`；系统 LaunchDaemon `com.local.work-agent.studio-omlx-headless` 为 running/active_count=1，`:8000/health` HTTP 200；独立 `:4000/health/readiness` HTTP 200。未调用可能触发模型加载的 `/v1/models`。这些读数不证明加载权重、推理、冷启动或外盘模型已被 oMLX 采纳；`:8000/health/readiness` 返回 404，仅说明该路径未建立，不能据此判服务故障。
- `TimeMachine` 卷也仍挂载，但 `tmutil destinationinfo` 为 `No destinations configured`。按创造者此前“暂缓设置”的决定，本轮未配置目标、启动备份或访问卷内容；用户动作保留在 `tasks/USER-ACTIONS.md` 既有条目。
- 复核确认 `TimeMachine` 卷仍挂载（UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`）；`tmutil` 仍无目标。证据：[Mac-04 Model 与 Time Machine 当前只读状态](../evidence/tracki-mac04-live-model-volume-and-timemachine-20261214T2149CST.json)。

### Mac-04 鉴权模型状态及服务实际配置订正（2026-12-14 22:11 CST）

- 追加核验发现，SSH 用户家目录没有独立 `~/.omlx/admin_api_key` 文件，但 `~/.omlx/settings.json` 的 `auth.api_key` 已配置。仅在目标机 Python 进程内读入，并只放入状态请求的 Bearer 头；不输出、不写入回执。此前未鉴权请求的 401 不能解释为缺少可用密钥，已在后续证据中订正。
- 同一只读取证确认受管 LaunchDaemon 指向 `studio128-durable-model-v1/run-local-omlx.py`，设置中 `model_dirs` 仅含内置目录 `/Users/xiamingxing/.local/share/work-agent/models`；`/Volumes/Model` UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载，但尚未配置为该服务模型根。
- 鉴权 `GET /v1/models/status` 返回 HTTP 200、`loaded_count=1`、`model_count=2`：MiniCPM5-1B-MLX 报告 loaded，Qwen3-4B-Instruct-2507-MLX-4bit 报告未加载。此次没有调用 catalog/load 或推理端点。只证明测量时刻的服务状态，不证明新推理、冷启动、外盘发现、缺盘回退或恢复。
- J03 证据：[Mac-04 鉴权模型状态与实际目录配置](../evidence/tracki-j03-mac04-authenticated-model-status-20261214T2211CST.json)。J03 隔离 gateway runner 候选仍未提交/部署，服务属主路由仍未获 ACK；J05 VM100 隔离恢复仍待本次操作的明确批准。

### Mac-04 受管 oMLX 监听归属与资源现读（2026-12-14 22:28 CST）

- 当前 system LaunchDaemon `com.local.work-agent.studio-omlx-headless` 为 running，PID 83487，`/health` 返回 healthy；`127.0.0.1:8000` 唯一监听者 PID 与该受管服务一致。当前模型状态仍为默认 MiniCPM5、2 项 catalog、1 项 loaded；本轮未发起推理或模型加载。
- 日志中累计存在 `Address already in use` 文本，但这是历史累计计数且不能归因到当前进程。本次只有一个 8000 监听者，现役端口冲突未复现。LaunchDaemon `runs=2171`、`last exit code=3` 是历史生命周期读数，不足以证明当前仍重启或服务故障。
- 主机 swap 已用 5610.94/6144 MiB、系统空闲内存 63%；不能仅凭 swap 占用认定当前内存压力。两条外置 MLX 与 LiteLLM 进程只确认存在，未探测业务端点。外盘导入仍暂停；未重启服务、改设置或触碰卷。证据：[Mac-04 受管服务归属及资源现读](../evidence/tracki-j03-mac04-managed-service-owner-and-resource-readback-20261214T2228CST.json)。
- J05 刷新受阻：Tailscale 显示 `unit-hv-02` 在线，但本机对其 SSH 返回 publickey 拒绝，PVE API/CLI 当前读回未完成；此前 VMID 100 与存储余量预检仍是 22:00 CST 历史读数，不作为本时点授权或新操作的现场前提。

### Mac-04 双模型状态面的口径对账（2026-12-14 22:33 CST）

- 对照 22:30 CST Fleet Ops 快照中的外置 `omlx_loaded_models=2` 与 22:28 CST 原生 oMLX 的 `loaded_count=1`。只读 GET 复测显示受管原生服务 8000 `/health` 和鉴权 `/v1/models/status` 均为 200，目录模型 2、已加载 1、默认 MiniCPM5；外置卷独立服务 8082/8083 的 `/health` 与 `/v1/models/status` 均为 200，每端点目录模型 1。
- Fleet Ops 的 `omlx_loadplan.py` 通过 `Model/omlx` 中各槽位端口是否监听计算外置加载量；与受管原生服务端口 8000 属于不同运行面。因此 2 与 1 不是互相矛盾的读数。Fleet Ops 快照读取时约 108 秒龄，非同时采样；8082/8083 的 status 只给目录数量，加载量口径来自端口监听。
- 本轮仅 GET，无模型加载/推理、服务重启、配置写入或卷操作。凭据仅在远端 Python 进程内读取并放入 Authorization 请求头，没有打印或保存。仍未证明推理质量、冷启动、缺盘恢复或原生服务采纳外盘模型。证据：[Mac-04 双模型服务面与加载计数口径](../evidence/tracki-j03-mac04-runtime-surfaces-and-load-count-reconcile-20261214T2233CST.json)。

### Mac-04 原生 MiniCPM5 有界推理验收（2026-12-14 22:38 CST）

- 在健康检查通过、默认模型 `MiniCPM5-1B-MLX` 已加载的前提下，通过其受管本地 oMLX `POST /v1/chat/completions` 验证一次实际推理。16-token 与 64-token 请求均 HTTP 200，但因 `finish_reason=length` 且没有最终文本，只记 PARTIAL；第三次 256-token 上限返回 `READY`、`finish_reason=stop`，耗时 0.384 秒，记 PASS。请求均为简单无敏感指令。
- 调用前后 `/health` 均为 healthy，认证模型状态始终为 `loaded_count=1`。API key 只在远端进程内读取并放入请求头，没有输出或保存。没有触发模型加载，没有变更配置、重启服务或触碰 Model 卷。
- 这只证明测量时刻的内置 MiniCPM5 可完成一次有界推理，不是质量/持续负载基准；外置模型加载、冷启动、缺盘恢复和原生服务采纳外盘模型仍未验收。证据：[Mac-04 原生 MiniCPM5 实际推理](../evidence/tracki-j03-mac04-native-minicpm-inference-20261214T2238CST.json)。

### Mac-04 Readiness 现役复测与候选摘要对账（2026-12-14 22:46 CST）

- 经 MBP strict SSH 只读运行 Mac-04 当前安装的 `studio-readiness.py`：部署 SHA `fa461647…`，返回 `readiness=unavailable`、`model_volume=mounted`、exit 0。部署副本仍为 12-04 closeout 来源，未更新。
- 已核候选 `/private/tmp/work-agent-j03-readiness-contract-20261213/ops/studio/studio_readiness.py` SHA `f23450d0…` 与独立 CLEAR/APPROVE 复审及 12-13 只读候选实机输出一致；复审者没有重跑 14 项测试。候选仍未提交/部署。
- 本轮没有在 Mac-04 写文件、重启服务、加载模型、修改网络或权限；没有重跑测试。该问题是 Fleet Ops 采集器依赖的强制命令仍使用过期 GUI LaunchAgent 身份。准确的维护源/发布器尚未建立或确认，服务属主 ACK 及有回退的发布事务仍缺。证据：[J03 readiness 现役复测](../evidence/tracki-j03-readiness-current-recheck-20261214T2246CST.json)、[候选复审](../evidence/tracki-j03-readiness-candidate-rereview-20261213T1807CST.json)、[候选只读实机验证](../evidence/tracki-j03-readiness-candidate-live-probe-20261213T2338CST.json)。

### J03 Fleet Ops 新鲜消费者样本增量（2026-12-14 22:49 CST）

- MBP 本地 Fleet Ops 状态快照由 `unit-mac-03` 采集器于 22:45:25 CST 写入；读取时约 241 秒龄。Mac-04 host=`up`，oMLX `status=success`、传输=`tailnet`，但 `readiness=unavailable`、Model 卷=`mounted`。这是新鲜消费者读数，不是旧本地缓存。
- 与 22:46 CST 直接 strict SSH 探针同向，确认故障已进入实际 Fleet Ops 读面；采集成功不等于业务 readiness 成功。没有手动触发采集周期，也未执行告警/故障切换测试。证据：[J03 Fleet Ops readiness 新鲜样本](../evidence/tracki-j03-fleetops-readiness-fresh-sample-20261214T2249CST.json)。

### J03 Forced-command 目标路径核验（2026-12-14 22:58 CST）

- strict SSH 只读确认 `work-agent-m4-studio-omlx-v1` 对应单一受限公钥行：`restrict`，并强制调用 Mac-04 的 Python 3.11 与 `~/.local/state/work-agent/studio128-readiness-v1/studio-readiness.py`。现役文件 SHA `fa461647…`、8588 bytes；与 12-13 隔离候选路径/解释器执行合同一致。
- 该读数定位了精确的单文件替换面，但没有证明候选已进入 canonical publisher；维护责任人 ACK、具体发布授权及替换前备份/原子回退事务仍未落实。未读回公钥材料，未写目标文件、改权限/网络、重启服务或部署。
- 证据：[J03 forced-command 目标路径核验](../evidence/tracki-j03-readiness-forced-command-target-20261214T2258CST.json)。

### J03 Mac-04 内置 oMLX 服务现读（2026-12-14 23:03 CST）

- strict SSH 只读确认 `system/com.local.work-agent.studio-omlx-headless` 为 running、active_count=1、PID 83487；`127.0.0.1:8000/health` HTTP 200 且 status=`healthy`。
- `~/.omlx/settings.json` 的模型根为单一内置目录 `/Users/xiamingxing/.local/share/work-agent/models`，`model_fallback=false`，配置权限 `0600`。此前提出的“恢复内置模型服务”目标当前已经满足，无需写配置或重启。
- 本读数不证明模型推理、外盘发现、冷启动或缺盘恢复。未读取凭据，未改设置、服务、模型或卷；未运行测试。证据：[Mac-04 内置 oMLX 服务现读](../evidence/tracki-j03-mac04-internal-service-current-20261214T2303CST.json)。

### J05 VM 99110 只读 API 通道复核（2026-12-14 23:06 CST）

- PVE HTTPS API 经 `192.168.77.10:8006` 可达且启用 TLS 校验。使用既有、权限为 `0600` 的 `fleet-monitor@pve!um870-monitor` 只读监控凭据，对 VM 99110 的状态和配置各发起一次 GET，均返回 HTTP 403；凭据值未打印、保存或放入参数。
- 该监控身份无法读取 99110，故当前 VM 状态仍未刷新；精确 ACL 原因未判定。没有改 VM、存储、PVE 配置或凭据。此前 SSH 的 publickey 拒绝仍未解决，不能据旧快照继续 VM 操作。证据：[VM 99110 只读 API 通道](../evidence/tracki-j05-vm99110-readonly-api-access-20261214T2306CST.json)。

### J03/J05 当前运行面增量（2026-12-14 23:10–23:12 CST）

- Mac-04 外置 `Model` 卷经 strict SSH 只读确认已挂载，APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，约 2.05 TB，剩余约 894 GiB；`/Volumes/Model/omlx`、`models-active`（6 个一级目录）及 `weights-local`（1 个一级目录）存在。原生受管 oMLX 仍健康，但配置仅指向内置模型目录。未导入/加载外盘模型、改设置或重启服务。证据：[Model 卷现读](../evidence/tracki-j03-mac04-model-volume-current-20261214T1510Z.json)。
- J05 现有 PVE 访问再次收敛：monitor token 的 VM GET 返回 403，另一既有 `agent@pve!localbrain` token 返回 401；专用 SSH key 路径被 secret-guard 拦截，已登记的 `um870` 别名在当前 MBP 不存在。没有通过旧快照推断 VM 99110 当前状态。MBP 本地目录有 2026-12-14 21:00 的 VM 101/102 归档，但这不能证明 VM 99110 的备份世代、归档完整性或应用恢复。证据：[J05 现有认证路径复核](../evidence/tracki-j05-vm99110-existing-auth-paths-20261214T1512Z.json)。

### J03/J05 只读资格增量（2026-12-14 23:22–23:23 CST）

- J03：外置 Model 卷 `omlx/models-active` 下 6 个分类共 27 个模型目录符号链接；27/27 目标存在、为目录、解析仍在 Model 卷内，且对 SSH 用户可读。仅证明目录元数据可见；不证明权重完整、oMLX catalog 发现、加载、推理、冷启动或缺盘恢复。未读取权重内容或改目标机。证据：[Model 卷模型目录链接读数](../evidence/tracki-j03-model-volume-symlinks-live-20261214T1522Z.json)。
- J05：通过 `unit-hv-02` SSH 别名的 BatchMode 只读连接到达 SSH 认证，但默认公钥被拒；远端 hostname/id 命令未运行。VM 99110 当前状态仍未知。证据：[unit-hv-02 默认 SSH 身份读数](../evidence/tracki-j05-unit-hv02-ssh-default-auth-denied-20261214T1523Z.json)。
- J03 当前补读：`system/com.local.work-agent.studio-omlx-headless` 的 `/health` 为 HTTP 200/healthy，默认模型报告 `MiniCPM5-1B-MLX`；读取实际嵌套设置后确认 `model.model_dir` 与 `model.model_dirs` 都仅指向内置目录，`model.model_fallback=false`。凭据字段未输出；未请求推理或重启。证据：[Mac-04 oMLX 现读](../evidence/tracki-j03-mac04-runtime-current-20261214T1525Z.json)。

### Fleet Ops 周期采集与状态镜像现读（2026-12-14 23:30–23:36 CST）

- unit-mac-03 是当前实际采集节点：用户 crontab 每 5 分钟运行 `tools/cycle.sh`，cycle 日志新于 23:30，状态文件于 23:35:25 更新。其 maintenance summary 为 `PASS=0 / PENDING=24 / BLOCKED=14 / INVALID=0`，snapshot 为 FRESH。控制台之前读取的陈旧状态并不表示采集全局停摆。
- control-01 的本地状态镜像原停在 2026-12-03 21:02。配置中的 hub 已指向 unit-mac-03；原有 state sync 脚本先输出 `PLAN_ONLY`，已先将七类现存状态文件保存在 control-01 的 `~/.local/state/fleet-ops/manual-sync-backup-20261214T1536Z/`，随后仅执行一次 `/bin/sh tools/sync_state.sh --sync`。7 个文件传输均成功；源与目标 `state.json` 的 mtime、字节数和 SHA-256 完全相同（48,668 bytes，`94cee79f…`）。同步后 control-01 maintenance summary 仍为 `PASS=0 / PENDING=24 / BLOCKED=14`，snapshot 已 FRESH。未安装周期状态同步作业。
- 调度读数另有一项待修正/复核：unit-mac-03 crontab 已存在 `station-gateway-observer.sh` 的 `*/5` 项，但实际部署的 `schedule_check.py` 报 `station-gateway-observer` 缺少 plist。unit-mac-03 的文件 SHA 与本地/control-01 检出不同，且其 checkout `main` ahead 104、工作树脏；未触碰该共享目录或作业。当前结果表明检查器与真实 cron 部署形态不一致，不能据单条 warning 宣称观测进程失效。
- 证据：[Fleet Ops 实际采集及状态镜像同步回执](../evidence/tracki-fleetops-cycle-snapshot-sync-live-20261214T1536CST.json)。下一项需要采集责任人处理：在受控 worktree 审查 unit-mac-03 部署检查器与本地候选版本差异，并决定是否纳入现有发布流程；周期状态镜像是否常设同步，应由实际 Fleet Ops 属主确认调度和保留策略。

### J05 Mac-04 Time Machine 目标现读（2026-12-14 23:40 CST）

- unit-mac-04 上 `tmutil destinationinfo` 返回 `No destinations configured`；`tmutil latestbackup` 报无法挂载备份目标，`tmutil status` 显示当前没有备份运行。
- 1 TB USB APFS 卷 `TimeMachine` 已挂载，SMART 为 Verified，UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`。这只证明介质可见和健康，不证明已登记备份目标、已有备份或可恢复。
- 未改变 Time Machine 设置、未启动首备、未抹除/格式化磁盘、未读取备份内容。登记动作仍待明确授权与服务属主确认。证据：[Mac-04 Time Machine 目标现读](../evidence/tracki-j05-unit-mac04-timemachine-current-20261214T1540Z.json)。

### J05 单位 NAS 登记备份目标现读（2026-12-14 23:43 CST）

- 通过现有 SSH 只读访问确认单位 NAS `unit-nas-01` 在线，`/volume1` 约 11 TB、使用 1%、剩余约 10.8 TB。
- 递归检查登记的 `/volume1/backups/pve-vzdump`、`fleet-state`、`models-archive`：目录均存在，但各自文件数为 0、体量为 0；`/volume1/backups` 根下也没有文件。目录更新时间均停留在 2026-12-02 08:57 CST。
- 结论仅限于这三个登记目标为空；不能据此断言备份没有存放在其他位置，也没有成功恢复证据。没有读取备份内容或写入/删除文件。证据：[单位 NAS 备份目标现读](../evidence/tracki-j05-unit-nas-backup-targets-empty-20261214T1543Z.json)。
- 下一步由 B03/实际存储属主核验备份源、目标映射、同步/保留策略及责任人；在确认授权前不自行搬运或创建备份作业。
- 补充源端现读：MBP 的 `~/Backups/um870-dump` 有 12-14 21:00 的 VM 102（1,456,672,168 bytes）与 VM 101（1,004,593,085 bytes）归档，以及 12-13 23:15 的 LXC 110（203,347,923 bytes）归档；同日单位 NAS 的 PVE 目标目录仍为 0 文件。此读数仅用 `stat` 取元数据，没有读取归档字节、计算哈希、复制或恢复。证据：[MBP PVE 归档与 NAS 空目标对照](../evidence/tracki-j05-local-pve-archives-vs-empty-nas-20261214T1544Z.json)。
- 同一 NAS 现读显示三个备份目录均为 `root:root 0755`，当前 SSH 身份 `xiamingxing` 对三处均不可写。没有尝试写入或改权限；要建立异机副本需由 NAS 属主指定获准的服务身份/写入路径并确认保留合同。证据：[NAS 备份目标写入资格](../evidence/tracki-j05-unit-nas-backup-target-write-access-20261214T1546Z.json)。
- MBP 本地最新 VM101、VM102 与 LXC110 压缩归档均通过 `zstd -t` 流完整性检查。此项不验证内层 VMA/tar 结构、NAS 复制、来宾启动、文件还原或应用恢复；归档未解包或改写。证据：[MBP 本地 PVE 归档 zstd 校验](../evidence/tracki-j05-mbp-local-pve-archives-zstd-integrity-20261214T1548Z.json)。


## 2026-12-14 J05 PVE-to-MBP archive sync restored and sampled integrity verified

23:54 CST 只读读取 `unit-hv-02`：`backup-staging` 为 active（约 12% used）；PVE 上已存在 12/14 的 VM101、VM102 与 LXC110 新归档。此前 09:15 的自然同步因 PVE SSH 超时中止；15:00 自然同步成功但发生在当日备份生成前。随后按现有追加式 `scripts/sync-backups.sh` 完成同步，回执 `SYNC_OK`，MBP 最新归档更新为 `vzdump-lxc-110-2026_12_14-23_15_08.tar.zst`。

使用既有 `pve_backup_integrity_audit.py --sample-size 3 --json` 复核：当日最新 VM101、VM102、LXC110 三份归档的源端/本地 SHA-256 全部相同；三份 zstd 流均通过 `zstd -t`。`pve-etc-2026-12-14.tar.gz` 的 tar 成员表可读，源端与 MBP SHA-256 同为 `20d94923…3381c`。当前源端 24 份、MBP 46 份，共享 24、源端独有 0、MBP 保留源端轮转后的旧归档 22 份；覆盖状态为 `local_retention_only`。详情：[J05 本次同步与完整性回执](../evidence/tracki-j05-pve-to-mbp-sync-and-integrity-20261214T1556Z.json)。

本次是 PVE 到 MBP 的本地追加副本，不是异地故障域副本；未执行恢复，也未证明应用级可恢复。NAS 备份目录仍沿用此前读到的空状态，本次没有写入 NAS。


## 2026-12-14 J03 Mac-04 internal oMLX current-state recheck

23:57 CST 只读复核 `unit-mac-04`。受管 LaunchDaemon `com.local.work-agent.studio-omlx-headless` 当前 running、active_count=1、PID 83487；`/health` 返回 HTTP 200 / `healthy`，API 报告默认模型 `MiniCPM5-1B-MLX`、目录模型 2 项、已加载 1 项。因此此前批准的“恢复内置 oMLX 服务”目标此刻已满足，本次未改设置、未重启服务、未导入外盘模型。launchd 历史 `runs=2171`、`last exit code=3` 仍未解释，但不影响本时点健康事实。另观察到两个 `mlx_lm.server` 进程和 `omlx-autostart` 脚本引用 `/Volumes/Model`；未据此将它们归属为受管内置服务，也未操作。详情：[Mac-04 oMLX 当前读数](../evidence/tracki-j03-mac04-omlx-current-healthy-20261214T1557Z.json)。


## 2026-12-14 J05 Mac-04 Time Machine volume remains unconfigured

23:58 CST 只读检查 `unit-mac-04`：外置 USB 卷 `TimeMachine`（UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`，约 1 TB）已挂载，SMART `Verified`；`tmutil destinationinfo` 明确为 `No destinations configured`，当前无运行备份。遵照“暂时只接盘，稍后再设置”的既有决定，未设置目的地、未启动备份。详情：[Mac-04 Time Machine 目标状态](../evidence/tracki-j05-mac04-timemachine-target-status-20261214T1558Z.json)。


## 2026-12-15 J05 VM99110 generation-2 source snapshot confirmed present

08:00 CST 只读复核 PVE：VM99110 当前 stopped、`onboot=0`、没有 network device，保留 `vm-fast:vm-99110-disk-0` 与 cloud-init 卷；PBS Storage ID `bot-05-pbs` active，准确列出 VM101 快照 `vm/101/2026-12-11T17:30:05Z`。这确认 VM99110 当前第二代恢复源快照仍在 PBS catalog 中，订正此前的 `source_snapshot_current_presence=UNKNOWN`。它不等于新鲜 PBS payload verify，也不改变第二代应用验证仍 UNKNOWN 的结论。既有 VM99110 隔离启动授权已消耗；12/14 VM101 归档到 VMID100 的新隔离恢复候选仍是 `PENDING_CREATOR_APPROVAL`，本轮未恢复、启动、检查来宾或清理任何 VM。详情：[VM99110 当前状态与第二代源快照读数](../evidence/tracki-j05-vm99110-generation2-source-current-20261215T000025CST.json)。


## 2026-12-15 J01 live periodic health cycle readback

00:04 CST 从 Fleet Ops 实际采集器 `unit-mac-03` 只读读回：5 分钟 cron 仍用 `/bin/sh` 执行 `tools/cycle.sh`。fleet snapshot 年龄约 165 秒、覆盖 34 hosts，采集器状态 up；unit endpoint snapshot 年龄约 243 秒，覆盖 6 个 worker endpoint，6/6 `UP`。最新 service-health 记录年龄约 203 秒，覆盖 3 个 endpoint 的 9 项检查，9/9 `PASS`；reconcile 状态 `complete`。详情：[J01 live health cycle](../evidence/tracki-j01-live-health-cycle-20261215T0004CST.json)。

这证明当前周期与已登记健康端点新鲜且成功，不等于对全舰队所有服务覆盖、独立网络故障切换或恢复演练。此次未手动触发 cycle、未部署或改配置。


## 2026-12-15 compute-i9-01 dual-path reachability failure and LAN-address conflict

00:08 CST 复核 i9：Tailnet 对等节点 `unit-node-04` 当前 offline，最后在线时间为 12/12 13:01 CST；从 MBP 的 SSH 连接超时。Fleet Ops 当前周期也报 `compute-i9-01 state=down / timeout`。第二观测点为单位采集机 `unit-mac-03`：其 `en0=192.168.77.203/24`、网关 `192.168.77.1` ping 正常；对登记候选 LAN 地址 `.215` 与备注历史地址 `.238` 均 TCP/22 不通且 ARP incomplete。权威 inventory 当前写 `.215`，历史备注写 `.238`；两者均无响应，真实租约/MAC 绑定未核到。结论仅为当前两条管理路径都不可达；不能据此判定断电、线缆故障或设备损坏。未登录任何候选 IP，未改网络、DHCP 或 inventory。详情：[i9 双路径可达性与地址冲突](../evidence/tracki-i9-dual-path-current-unreachable-20261215T0008CST.json)。


## 2026-12-15 00:15 CST J01 independent MBP service health sample

- 从 MBP 直接只读探测两台 DNS 节点和网络中枢 HTTPS：两处 Tailnet 私有 DNS 的系统解析均得到登记 A 地址；对每个 DNS 节点分别执行 UDP/TCP 权威 A 与 SOA 查询，均通过。网络中枢 HTTPS 使用登记 Tailnet IP 并发送服务域名 SNI；证书叶 SHA-256 与 Fleet Ops pin 一致，summary 新鲜且来源为 unit-mac-03，gateway liveness 为 unit-node-02，readiness 来源正确且 age=250 秒，全部通过。
- 第一次 HTTPS 探测未带 SNI，返回默认站点证书；该读数作废。按登记 SNI 重测后证书 pin 与三个 HTTPS 端点均通过，没有据第一次探测报故障。
- 这是第二观测点的一次性健康样本，不代表 WAN 故障切换、主机停机接管或回切验收。未写服务端状态、未触发告警、未修改配置。
- 证据：[MBP 独立网络健康样本](../evidence/tracki-j01-mbp-independent-network-health-20261215T001551+0800.json)。

## 2026-12-15 00:15 CST J03 Mac-04 internal oMLX and Model volume current readback

- 经 MBP SSH 只读检查：unit-mac-04 的 `/Volumes/Model` 当前 UUID 为 `74AFF121-F175-4001-BC1B-41108B19DB9B`；受管 LaunchDaemon `com.local.work-agent.studio-omlx-headless` 仍为 running、active_count=1；`/health` 返回 healthy，默认模型 MiniCPM5-1B-MLX，catalog 2 项、loaded 1 项。
- launchd 历史 runs=2171、last exit code=3 仍未解释；本时点实际服务健康，未重载、未改 model_dirs、未触发加载或推理。外盘模型导入仍暂停，尚无冷启动/缺盘恢复证据。
- 详情与边界见 [Mac-04 当前模型服务读数](../evidence/tracki-j03-mac04-omlx-live-readback-20261215T001551+0800.json)。


## 2026-12-15 00:19 CST i9 LAN candidate .239 positively identified as unit-node-03

- 从单位采集机对 `192.168.77.239` 做有界 ping/ARP/TCP22；再从已授权的 `unit-mac-01` 以既有 root 公钥和严格主机密钥校验执行只读身份采集。主机指纹 `SHA256:c2d6fxz1wYlvsvCkxSwmuQdq1EcKHAj9AvHSCx4azIE` 与此前用户接受的指纹一致。目标自报 `hostname=unit-node-03`、Debian 13，地址 `.239/24`，盘清单与 Fleet Ops 登记的 X99/PVE 节点一致；inventory 也将 `unit-node-03` 登记为 `.239`。
- 因此 `.239` 不是 i9；其余 i9 候选 `.215`（当前 inventory）与 `.238`（历史备注）在此前 00:08 的二层/SSH 探测均无响应。i9 的 LAN 地址尚未确定，不能推断断电或故障原因。未改地址、inventory、路由器或目标机。
- 证据：[192.168.77.239 身份订正](../evidence/tracki-i9-lan-239-identity-correction-20261215T001927+0800.json)。


## 2026-12-15 00:24 CST J01 natural periodic cycle remains fresh

- 00:23 CST 从 unit-mac-03 只读确认 5 分钟 cron 仍以 `/bin/sh` 运行权威 `tools/cycle.sh`；没有手动触发。最新自然服务快照时间为 00:20:46，读回年龄约 176 秒，登记的 3 个网络端点 9/9 检查 PASS（CoreDNS 两节点 UDP/TCP/A/SOA、主节点 HTTPS 与 TLS expiry）。
- 这只证明登记端点的周期采样继续运行；不代表 WAN 切换/回切或全舰队应用恢复已验收。未改服务、状态、调度或告警。证据：[J01 00:20 自然周期](../evidence/tracki-j01-periodic-natural-cycle-0020CST-20261215T002404+0800.json)。

## 2026-12-15 00:29 CST — J01 natural cycle read-forward

Read-only inspection from MBP of `unit-mac-03`'s authoritative `~/.local/state/fleet-ops/service-health/service-health.json` shows the natural five-minute producer advanced again: source observation `2026-12-15T00:25:38.639730+08:00`, age 203.2s at read, 3 endpoints / 9 checks / 9 PASS. All three registered endpoints remain PASS (two CoreDNS nodes and ops HTTPS). No cycle was manually triggered and no device/configuration changed. This confirms the periodic readout is advancing at this point in time; WAN failover/failback, notification delivery, other services, and application recovery remain unproven. Evidence: [natural cycle 00:25 CST](../evidence/tracki-j01-periodic-natural-cycle-0025CST-20261215T002906+0800.json).

## 2026-12-15 00:30 CST — J03 headless runtime and Model mount refresh

Read-only SSH to `unit-mac-04` confirms `/Volumes/Model` remains mounted, the existing headless oMLX LaunchDaemon is active/running (active_count=1), and unauthenticated loopback `/health` reports `healthy` with default `MiniCPM5-1B-MLX`. `launchctl` still reports historical `runs=2171`, `last exit code=3`; that exit remains unattributed. This probe does not expose model counts, so no catalog/loaded-count claim is made. No service/configuration changes, external import, model load, inference, or restart occurred. External-volume cold boot and missing-volume recovery remain unverified. Evidence: [J03 runtime and mount refresh](../evidence/tracki-j03-mac04-headless-mount-runtime-20261215T003016+0800.json).

## 2026-12-15 00:33 CST — J01 next natural sample

A subsequent read-only check of the same authoritative Fleet Ops health snapshot found it advanced naturally to `2026-12-15T00:30:44.796476+08:00`, age 96.8s at read; 3 endpoints / 9 checks / 9 PASS. No manual cycle or configuration change. Scope remains the registered CoreDNS pair and ops HTTPS endpoint only. Evidence: [J01 natural sample 00:30 CST](../evidence/tracki-j01-periodic-natural-cycle-0030CST-20261215T003306+0800.json).

J03 installer candidate independent read-only review returned `CHANGES_REQUIRED / BLOCK`: installer source SHA `67299ec9dfc16ba88b9048314d5af2b4ad4f1e596e7cb5c834693da6e0987c8d` is not bound to the older preflight evidence SHA `1c9ece…`; additionally the installer deploys/reloads only `com.work-agent.model-volume-mount` and three guard files, while live service is `com.local.work-agent.studio-omlx-headless`. The current candidate does not establish that the live oMLX launcher waits for or invokes the guard, so it cannot claim cold-start or missing-volume protection. No tests, device changes, service reload, install, commit or push were performed. External import remains paused. Exact-scope production install is still not approved; next engineering step is an isolated, SHA-bound integration contract connecting the live runner/LaunchDaemon to the guard and a corresponding offline independent review, without altering the live service.

## 2026-12-15 00:34 CST — J03 live runner boundary clarified

Read-only inspection of the live system LaunchDaemon showed `com.local.work-agent.studio-omlx-headless` executes `~/.local/state/work-agent/studio128-durable-model-v1/run-local-omlx.py`; the runner explicitly requires the internal model root `~/.local/share/work-agent/models` and does not invoke a Model-volume guard. Its launch policy is RunAtLoad, KeepAlive on unsuccessful exit, and 60s throttle. The candidate label `com.work-agent.model-volume-mount` is a separate mount-preparation daemon; it should not be represented as protecting the currently running internal-root oMLX service. External Model import remains paused, so this is not a live-service outage. Evidence: [J03 live launcher boundary](../evidence/tracki-j03-live-launcher-boundary-20261215T003420+0800.json).

## 2026-12-15 00:38 CST — J03 external/internal runtime separation

A fresh read-only check of `unit-mac-04` confirms two coexisting stacks: external-Model processes listen on `100.106.3.109:9000`, `127.0.0.1:9000`, and `127.0.0.1:4000` (the gateway executable path is `/Volumes/Model/omlx/gateway/venv/bin/python`); the internal-root `omlx-server` listens on `127.0.0.1:8000`. `/Volumes/Model` is mounted. The installed `/usr/local/libexec/work-agent-model-volume-mount.sh` is still an older 274-byte file dated Dec 5, not the isolated candidate. Therefore the guard contract should protect the external 9000/4000 stack while leaving the 8000 internal-model service independent. Listener/process presence does not prove readiness, routing, or recovery. No changes or model operations. Evidence: [J03 external/internal runtime separation](../evidence/tracki-j03-external-and-internal-omlx-runtime-separation-20261215T003757+0800.json).

## 2026-12-15 00:39 CST — J01 periodic sample continued

The natural Fleet Ops snapshot advanced to `2026-12-15T00:35:40.048857+08:00`; age was 203.5s at read, with all 3 registered endpoints and 9/9 checks PASS. No manual cycle or configuration change. Scope remains only the two CoreDNS nodes and ops HTTPS. Evidence: [J01 natural cycle 00:35 CST](../evidence/tracki-j01-periodic-natural-cycle-0035CST-20261215T003916+0800.json).

## 2026-12-15 00:40 CST — J05 Mac-04 Time Machine destination check

Read-only `tmutil` inspection reports no configured Time Machine destinations; `tmutil latestbackup` fails to mount a destination (ErrorDomain `com.apple.backupd` Code 17), and Time Machine is not running. The external 1.0 TB physical disk is present with APFS container and `/Volumes/TimeMachine` mounted. Thus the disk is connected but not currently established as a Time Machine backup target. No destination was configured and no backup started; no erase/takeover occurred. Evidence: [J05 Time Machine current state](../evidence/tracki-j05-mac04-timemachine-current-20261215T004021+0800.json). User previously requested only connecting the disk and setting it up later, so destination configuration remains a user-action/approval item.

## 2026-12-15 00:42 CST — J05 PVE backup freshness and sample hash

The read-only `scripts/pve_backup_integrity_audit.py --sample-size 1 --json` returned `green`: local and remote latest archive are both `vzdump-lxc-110-2026_12_14-23_15_08.tar.zst`, local age 0.06 days, and the selected local/remote SHA-256 values match. Inventory shows 46 local archives vs 24 remote, 24 shared, 22 local-only older archives, and no remote-only archives (`coverage_state=local_retention_only`). This verifies freshness and one latest sample only; it does not prove all archive hashes, guest/app-level recovery, RPO/RTO, or an independent physical failure domain. Separately, Mac-04 Time Machine still has no configured destination. Evidence: [J05 latest PVE backup sample](../evidence/tracki-j05-pve-backup-freshness-and-latest-sample-20261215T004208Z.json).

## 2026-12-15 00:43 CST — J01 00:40 natural sample

The natural service-health producer advanced to `2026-12-15T00:40:44.825316+08:00`; age 169.2s at read, 3 registered endpoints / 9 checks / 9 PASS. No manual cycle or configuration change. Evidence: [J01 natural cycle 00:40 CST](../evidence/tracki-j01-periodic-natural-cycle-0040CST-20261215T004333+0800.json).

## 2026-12-15 00:45 CST — J01 fresh natural sample

The five-minute service-health cycle advanced naturally to `2026-12-15T00:45:38.877721+08:00`; it was 3.3 seconds old when read, with 3 registered endpoints / 9 checks / 9 PASS. No manual trigger or configuration change. Evidence: [J01 fresh natural sample 00:45 CST](../evidence/tracki-j01-periodic-natural-cycle-0045CST-20261215T004542+0800.json).

## 2026-12-15 00:58 CST — J03 external startup bundle review blocked

An independent read-only review of the current isolated candidate (`/private/tmp/fleet-ops-j03-model-mount-auth-preserve-20261214`, HEAD `5a15489f14d6ff730684beb17cbb11a9a9d28681`) returned `BLOCK / REQUEST_CHANGES`. Findings: (1) `--startup-bundle-only --push` skips the sole remote install/rollback transaction, so the restricted entry does not actually install; (2) existing tests did not execute the restricted positive path; (3) the authorized_keys preflight matches only a comment/tag and does not validate the forced command and restrictions. The 80 offline tests therefore do not establish this entrypoint works. The candidate remains isolated; no host access, install, reload, inference, commit, or push occurred. The candidate worker was asked to fix these items in the same worktree and produce a fake-transport behavior test; then a fresh independent review must bind to the new exact diff. Production installation remains separately unauthorized. Evidence: [J03 bundle review BLOCK](../evidence/tracki-j03-external-startup-bundle-review-20261215T0058CST.json); full review is in the candidate worktree.

## 2026-12-15 01:00 CST — J01 natural service-health cycle advanced

A read-only SSH check of the authoritative `unit-mac-03` snapshot found the existing cycle advanced naturally to `2026-12-15T01:00:43.437816+08:00`; at read time it was 11.1 seconds old. The same three registered endpoints had 9/9 checks PASS. No manual cycle, service/configuration change, failover, or notification test. Evidence: [J01 natural cycle 01:00 CST](../evidence/tracki-j01-periodic-natural-cycle-0100CST-20261215.json).

## 2026-12-15 01:02 CST — J03 second candidate review still blocked

The second independent review bound to v2 `scripts/sync_omlx_volume.sh` SHA `f42675efd8d35d4dc59815928bd058d3f83b32699e97ae2ccc7443cac36cbfbc` and independently confirmed the earlier transaction and exact forced-command fixes plus 82 passing offline tests. It returned `BLOCK / REQUEST_CHANGES` for a new HIGH: three external RunAtLoad LaunchDaemons use `StrictHostKeyChecking=accept-new` to SSH to localhost, which can implicitly write `~/.ssh/known_hosts` during bootstrap and violate the restricted mode boundary. The candidate owner was asked to switch to strict known-host verification with a matching read-only preflight before any staging/write; missing entries must fail closed. No host access or production change. Evidence: [J03 bundle review v2 BLOCK](../evidence/tracki-j03-external-startup-bundle-review-v2-20261215T0102CST.json); full review remains in the candidate worktree.

## 2026-12-15 01:04 CST — J05 three-archive cross-copy hash sample

The existing read-only `pve_backup_integrity_audit.py --sample-size 3 --json` returned green. The three latest shared local/remote archives (LXC 110, QEMU 102, QEMU 101, all dated 2026-12-14) had matching SHA-256 values. Local/remote inventory remains 46/24 with 24 shared, 22 older local-only archives, no remote-only archives, and `coverage_state=local_retention_only`. This adds three current samples; it does not establish full archive coverage, application restore, RPO/RTO, or an independent physical failure domain. No backup/source data was changed. Evidence: [J05 three-archive hash sample](../evidence/tracki-j05-pve-backup-freshness-and-three-sample-hash-20261215T170403Z.json).

## 2026-12-15 01:06 CST — J01 next natural cycle

The authoritative `unit-mac-03` service-health snapshot advanced naturally to `2026-12-15T01:05:40.669924+08:00`; it was 47.4 seconds old at read time, with the same three registered endpoints and 9/9 checks PASS. No manual trigger or configuration change. This does not establish failover or notification delivery. Evidence: [J01 natural cycle 01:05 CST](../evidence/tracki-j01-periodic-natural-cycle-0105CST-20261215.json).

## 2026-12-15 01:11 CST — J03 third candidate review blocked on preflight ordering

The third independent review bound to v3 sync SHA `336becdc23281fed360397d3036f6513c57f3b75fbb526befb5db8ff879f02f4` confirmed the strict localhost host-key policy, read-only key comparison, fake-transport positive path, and 84 offline tests. It returned `BLOCK / REQUEST_CHANGES` because remote `sudo -v` still precedes host-key/forced-command qualification and changes the sudo timestamp even when a prerequisite fails. The candidate owner was asked to move all read-only checks before sudo authentication and test that failure invokes no sudo, mkdir, scp, or transaction. No device access or installation occurred. Evidence: [J03 bundle review v3 BLOCK](../evidence/tracki-j03-external-startup-bundle-review-v3-20261215T011100CST.json).

## 2026-12-15 01:13 CST — J03 isolated startup-bundle candidate cleared

Final independent review returned `CLEAR / APPROVE` for v4, with exact digests for the contract evidence (`79a2611a…fd02e`), `scripts/sync_omlx_volume.sh` (`59d6e578…3885c5`), and focused test (`f2c367ac…a5faf`). The reviewer independently verified 84 related offline tests, shell syntax and diff integrity. The candidate transaction covers three external Model-dependent daemons plus the mount guard and deliberately excludes the internal `com.local.work-agent.studio-omlx-headless` service. It fails closed before sudo/staging if read-only host-key or forced-command prerequisites fail. No Mac-04 access, installation, service reload, inference, commit or push occurred. Approval is only for the isolated candidate to proceed to separate production authorization review; actual on-host install, cold boot, missing-volume/TCC, model discovery/inference and rollback remain unverified. Evidence: [J03 final v4 review](../evidence/tracki-j03-external-startup-bundle-review-v4-final-20261215T011300CST.json); full review and candidate remain in the isolated worktree.

## 2026-12-15 01:15 CST — J02 bot-02/03 current worker readback

Using the existing generated root SSH management configuration with pinned `unit-bot-02` / `unit-bot-03` host keys, read-only checks found both hosts reachable, `worker.service` active, `NRestarts=0`, `MemoryMax=4GiB`, `TasksMax=100`, and local `/health` reporting the correct `lb-task/0.1` worker with zero running/queued jobs. Both still run as root; this does not establish task-level isolation or formal Worker admission. No task was submitted and no service/host changed. Evidence: [J02 bot-02/03 live readback](../evidence/tracki-j02-bot02-03-live-worker-readback-20261215T0115CST.json).

## 2026-12-15 01:20 CST — J01 timestamp-order anomaly; freshness not accepted

A read-only inspection of the authoritative `unit-mac-03` service-health snapshot found three endpoints reporting PASS, but the top-level `observed_at` was 308.6 seconds old while endpoint timestamps and file mtime were about 11 seconds old. Local and deployed `service_health.py` SHA-256 values match; that source records top-level `observed_at` after the endpoint loop, so the observed ordering is inconsistent with its write order. Root cause is unknown; a wall-clock discontinuity is possible but unproven. This sample is therefore `UNJUDGEABLE` for freshness; its PASS counts are not accepted as a fresh healthy cycle. No manual cycle, remote write, service restart, or network change occurred. Inspect the next naturally scheduled cycle and clock-adjustment evidence before modifying the writer or freshness contract. Evidence: [J01 timestamp-order anomaly](../evidence/tracki-j01-timestamp-order-anomaly-0120CST-20261215.json).

## 2026-12-15 01:23 CST — J03 native model status refreshed

Read-only Mac-04 checks confirm the registered 2 TB PCIe Model volume (UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`) is mounted. Native oMLX on port 8000 returns health 200 and authenticated model status 200: `MiniCPM5-1B-MLX` is loaded; `Qwen3-4B-Instruct-2507-MLX-4bit` is present but unloaded. The verified native model root remains internal-only. Port 4000 health returned 401 (authentication required); the separate port-9000 forwarded service returned 503 on `/api/status` and `/v1/models`. No model load, inference, service restart, or configuration change occurred. This does not validate external Model discovery or startup recovery. Evidence: [J03 native model status](../evidence/tracki-j03-mac04-native-model-live-0123CST-20261215.json).

## 2026-12-15 01:26 CST — J01 next natural cycle time ordering normal

The next naturally produced `unit-mac-03` snapshot advanced to `2026-12-15T01:25:38.839496+08:00`; top-level, endpoint and file timestamps are now consistent. Three registered endpoints returned 9/9 primary checks and 2/2 gateway checks PASS. The earlier 01:20 timestamp-order anomaly remains unexplained and retained as-is. This is one fresh cycle for three endpoints only; it does not establish WAN failover, notification delivery, whole-fleet coverage or recovery. No manual cycle or configuration change. Evidence: [J01 natural cycle 01:25 CST](../evidence/tracki-j01-periodic-natural-cycle-0125CST-20261215.json).

## 2026-12-15 01:27 CST — J03 router health path corrected

Follow-up against the registered Fleet Ops probe path for `omlx-router` (`unit-mac-04:9000/coding/v1/models`) returned HTTP 200 and one catalog entry under `/Volumes/Model/LMStudio/...`. The previously observed 503s were responses from non-registered paths `/api/status` and `/v1/models`; they do not establish router failure. This proves external-volume catalog visibility through the registered router, not model load/inference, cold start, or missing-volume recovery. No model was loaded and no inference was triggered. Evidence: [J03 router health-path correction](../evidence/tracki-j03-mac04-router-health-path-correction-0127CST-20261215.json).

## 2026-12-15 01:29 CST — J03 Tailnet router read through direct path

MBP DNS resolved `unit-mac-04.starling-lungfish.ts.net` to the registered Tailnet IP `100.106.3.109`. The registered catalog endpoint returned 200 by direct Tailnet-IP and by a MagicDNS request with the default proxy path bypassed; the default URL opener returned 502. This establishes direct Tailnet access to the catalog endpoint and attributes the 502 to a client request path, without claiming its exact proxy cause. No device or service was changed and no inference was triggered. Evidence: [J03 Tailnet router direct read](../evidence/tracki-j03-mac04-tailnet-router-direct-read-0129CST-20261215.json).

## 2026-12-15 01:34 CST — J01/J03 current status and owner routing

The natural J01 snapshot from `unit-mac-03` at 01:30:40 CST was 164 seconds old when read at 01:33, with consistent top-level/file timing, 3 registered endpoints, 9/9 primary checks and 2/2 gateway checks PASS. The 01:20 timestamp anomaly remains unexplained and preserved. On Mac-04, the Model volume was mounted; native oMLX health and authenticated model status were 200 (MiniCPM5 loaded, Qwen unloaded), and the registered external router catalog probe returned 200. The isolated external startup-bundle candidate's HEAD and reviewed script hashes still match the independent CLEAR/APPROVE report; no production installation or service change occurred. A point-in-time status and explicit request for B03/actual-owner ACK on authority, release path, maintenance window, rollback contact, and J01 anomaly owner was sent through the existing `orchestrator-to-b01` mailbox with B03 copied. No B03 ACK is claimed. Evidence: [current J01/J03 status](../evidence/tracki-active-j01-j03-status-0134CST-20261215.json); [existing mailbox status/request](../../../../Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/orchestrator-to-b01/tracki-active-j01-j03-status-20261215T0134CST-001.json).

## 2026-12-15 01:42 CST — J01/J03 natural refresh

The next natural Fleet Ops cycle advanced to `2026-12-15T01:40:41+08:00`; the read at 01:41:42 found 3 registered endpoints, 9/9 primary checks PASS, and consistent top-level/endpoint/file timestamp ordering. The 01:20 anomaly did not recur in this sample; cause remains unknown. On `unit-mac-04`, read-only checks still found the registered PCIe Model volume mounted (UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`), the authorized internal oMLX LaunchDaemon running (PID 83487), and loopback health HTTP 200. The historical last exit code 3 remains visible; current health does not establish cold-start recovery or external-model eligibility. No service/config/model/network change. Evidence: [J01/J03 natural refresh](../evidence/tracki-j01-j03-natural-refresh-0142CST-20261215.json).

## 2026-12-15 01:47 CST — J01 next natural cycle and clock-log check

The 01:45:38 natural `unit-mac-03` snapshot was read at 01:46:47 CST: 3 endpoints, 9/9 primary checks PASS, and top-level/endpoint timestamp ordering consistent. A targeted read-only unified-log query for process `timed` over 01:15–01:25 returned no matching entries; this does not explain the 01:20 timestamp-order anomaly. No manual sample, restart, or configuration change. Evidence: [J01 natural cycle and clock-log check](../evidence/tracki-j01-natural-cycle-and-clock-log-0147CST-20261215.json).

## 2026-12-15 01:49 CST — J03 external runtime process boundary

Read-only Mac-04 checks found internal native oMLX still running on `127.0.0.1:8000` (health 200) with the registered Model volume mounted. External runtime listeners were present on loopback ports 8082 and 8083; gateway port 4000; `omlx-autostart` PID 39786 listened on loopback 9000 and had parent PID 39785 (`sshd-session`); a separate router process listened on Tailnet `100.106.3.109:9000`, and `/coding/v1/models` returned 200. The GUI domain query `gui/502` was unavailable from this SSH observation; GUI login state is not inferred. Socket/listener presence does not prove inference readiness. No SSH-session-loss test, model load, inference, service restart, or configuration change. External startup installation remains unauthorized. Evidence: [J03 runtime process boundary](../evidence/tracki-j03-mac04-runtime-process-boundary-0149CST-20261215.json).

## 2026-12-15 01:56 CST — J01 four natural cycles and source comparison

Four natural cycles after the 01:20 anomaly (01:40, 01:45, 01:50, 01:55 CST) each covered 3 endpoints with 9/9 primary checks PASS and consistent top-level/endpoint timestamps. Canonical and deployed `service_health.py` and `service_health_monitor.py` SHA-256 match. Deployed `cycle.sh` differs only in the `step()` event-write error-reporting block; its `service_health` invocation is unchanged. The scheduled-cycle log shows one regular 5-minute sequence and short successful service-health steps in the sampled interval; the targeted `timed` log query returned no match. These observations do not explain the 01:20 mixed timestamps; root cause remains UNKNOWN. No source/config/service changes. Evidence: [J01 four natural cycles/source comparison](../evidence/tracki-j01-four-natural-cycles-source-investigation-0156CST-20261215.json).

## 2026-12-15 02:02 CST — J01/J03 read-only continuation

J01 advanced naturally to `02:00:59 CST`: all three registered endpoints passed (9/9 checks), and snapshot/endpoint/file timestamps agree. This is a fifth consistent natural cycle after the 01:20 anomaly; cause remains UNKNOWN and failover/notification delivery are untested. On Mac-04, the Model UUID remains mounted and the internal oMLX health, external catalog, and gateway root responded. All four system launchd jobs showed active counts and listeners. The `sshd-session` parent for `omlx-autostart` matches the existing Fleet Ops source contract: launchd deliberately uses localhost SSH to obtain removable-volume TCC access. This corrects the prior implication that the parent relationship itself was anomalous. Session-loss/reconnect, cold-start/mount-delay recovery, external model loading, and inference remain unverified. No device or service change. External model import and production installation remain paused. Evidence: [J01/J03 read-only refresh](../evidence/tracki-j01-j03-readonly-refresh-20261215T0202CST.json).

## 2026-12-15 02:06 CST — J03 deployed gateway source comparison

Fleet Ops `sync_omlx_volume.sh --check` found nine matching deployed artifacts, a `run-gateway.sh` source difference, and a fallback-block difference. Exact runner diff: deployed file adds a conditional read of `.config/aetherforge/api_key` and exports `LITELLM_MASTER_KEY`; the credential value was not read. The running gateway is active, but intent/owner/source provenance for this deployed addition is unknown, so do not run the blanket `--push` sync. The fallback warning is a checker false positive: parsed YAML shows canonical inline-list and deployed block-list forms are semantically equal. The checker skipped launchd comparison without a sudo ticket; separate launchctl reads showed jobs active. Fifty backup files were counted, not pruned. No production change. Evidence: [J03 deployed source drift](../evidence/tracki-j03-mac04-deployed-source-drift-20261215T0206CST.json).

## 2026-12-15 02:06 CST — J01 next natural cycle

The authoritative `unit-mac-03` snapshot advanced naturally to `02:05:39 CST`: 3 endpoints, 9/9 checks PASS, and snapshot/endpoint/file timestamps consistent. The 01:20 anomaly remains unexplained. No manual sample, failover, notification test or source/config change. Evidence: [J01 natural cycle 02:05 CST](../evidence/tracki-j01-natural-cycle-20261215T0205CST.json).

## 2026-12-15 02:14 CST — J01 natural cycle and J03 service boundary refresh

The authoritative `unit-mac-03` service-health file was read at 02:14:15 CST. Its natural snapshot mtime is 02:10:40 CST, about 215 seconds old; three registered endpoints report 9/9 checks PASS, and source timestamps precede file mtime in a consistent order. This is another consistent sample after the preserved 01:20 anomaly; it does not explain that anomaly or prove failover/notification delivery. On `unit-mac-04`, read-only SSH confirms the registered Model volume is mounted and the internal oMLX LaunchDaemon is running with loopback health HTTP 200, default MiniCPM5, model_count 2 and loaded_count 1. The separate external catalog endpoint also returned HTTP 200; that is not inference or external-model qualification. A deliberately unauthenticated local inference request returned HTTP 401 before model execution; no credential was read or sent. Prior authenticated MiniCPM5 inference evidence remains the latest positive inference acceptance. The deployed gateway runner's extra AetherForge key-file read remains unowned/untraced; no blanket sync or production modification was performed. Evidence: [J01 natural cycle 02:10 CST](../evidence/tracki-j01-natural-cycle-20261215T0210CST.json). No tests, service restart, model load/import, network change, or backup mutation.

## 2026-12-15 02:14 CST — J05 current-state access attempt

A read-only `unit-hv-02` query for VM 99110 and the PBS source catalog was denied by the current SSH identity (`Permission denied (publickey)`). No alternate credential or route was attempted and no PVE/PBS action occurred. The newest available VM-generation read remains the 00:00 CST snapshot: stopped, `onboot=0`, no virtual NIC, with the 2026-12-11 source snapshot catalogued. Treat VM 99110's current state as UNKNOWN until the existing authorized MBP/PVE read path is available; the proposed new restore to VMID 100 remains pending specific approval.

## 2026-12-15 02:21 CST — J01 natural cycle and J03 gateway runner lineage

The authoritative `unit-mac-03` snapshot advanced naturally to 02:20:44 CST and was read 13 seconds later: 3 endpoints, 9/9 checks PASS, timestamps ordered. On Mac-04, the deployed gateway runner SHA is `f54ed1b5…254135c`; the exact Fleet Ops canonical source and preserved pre-change backup both hash to `e1aba6f6…2c5da94`. The deployed copy adds config-missing retry behavior, orphaned SSH-session detection, rescue-proxy selection, and conditional `LITELLM_MASTER_KEY` export from the local AetherForge key file. The available Project path on Mac-04 has no Git metadata. Runner mtime (11:33:36 CST) and key-file mtime (11:33:35 CST) are within one second, but do not prove actor, intent, approval, or a shared transaction. The gateway process started later and remains running. No secret content was read, no blanket sync was run, and no file/service was changed. Preserve the deployed variant until its owner/source is identified. Evidence: [J01/J03 runtime lineage](../evidence/tracki-j01-j03-live-lineage-20261215T0221CST.json).

## 2026-12-15 02:31 CST — J01/J03 continued live readback

The natural `unit-mac-03` J01 cycle at 02:30:39 CST was read at 02:31:01 (21.5 seconds old): 3 registered endpoints, all 9 checks PASS, and top-level/file timestamps agree. The 01:20 anomaly remains unexplained; failover and notification delivery remain unverified. On `unit-mac-04`, read-only authenticated catalog access at 02:29:20 confirmed internal oMLX health 200, `MiniCPM5-1B-MLX` remains default and loaded, and both catalog model paths resolve to the single internal model root. `/Volumes/Model` is mounted but remains unconfigured as a model root; Qwen remains unloaded. No inference, model load, reboot, configuration edit, or service restart. External cold-start/missing-volume qualification remains outstanding. Evidence: [J01/J03 continued readback](../evidence/tracki-j01-j03-continued-readback-20261215T0231CST.json).

## 2026-12-15 02:34 CST — J01 timestamp anomaly source check

Rechecked `service_health.py` and `service_health_monitor.py` locally and on `unit-mac-03`; both SHA-256 pairs match. The writer records endpoint timestamps inside the observation loop, then records top-level `observed_at`, and the monitor atomically writes that returned snapshot. Therefore the 01:20 five-minute inversion is not explained by the consumer projection; under an uninterrupted wall clock this code path should not produce it. A wall-clock discontinuity or unobserved alternate/mixed writer remains possible, not proven. Targeted `timed`/`ntpd` and clock-step message queries for 01:15–01:25 returned no lines. Later natural cycles, including 02:30:39, are ordered and 9/9 PASS. Root cause stays UNKNOWN; no changes made. Evidence: [J01 anomaly source check](../evidence/tracki-j01-timestamp-anomaly-source-check-20261215T0234CST.json).

## 2026-12-15 02:41 CST — J03 deployed gateway lineage follow-up

Read-only search covered 29 `run-gateway.sh` candidates in closeout snapshots and `/private/tmp`, yielding six unique hashes and no exact match for deployed SHA `f54ed1b5…254135c`. Two candidates contain only partial technical lineage: one has the Model-volume guard/retry behavior, another the conditional LiteLLM key export and rescue-proxy reference. Genesis records document the key-injection operation and rollback, but no matching owner response or approval/actor proof was found. These fragments do not establish the deployed composite's authoritative source or authorization. Preserve the live runner; no blanket sync or service change. Evidence: [J03 gateway lineage follow-up](../evidence/tracki-j03-gateway-lineage-followup-20261215T0241CST.json).

## 2026-12-15 02:44 CST — J03 exact runner diff correction

A direct read-only SSH comparison of Mac-04's live runner (`f54ed1b5…254135c`) against Fleet Ops `HEAD` `1a83d80` (`e1aba6f6…2c5da94`) shows the only code difference is the five-line conditional `LITELLM_MASTER_KEY` injection from the AetherForge key file. Retry, orphan detection, and rescue-proxy logic are already in canonical `HEAD`; this corrects the broader 02:21/02:41 delta description. The 12-13 11:33 production change record matches the exact remaining code delta and documents rollback; no separate creator/service-owner approval or actor record was found in the searched decision, mailbox, report, or closeout materials. No secret was read and no production change was made. Preserve the live script pending owner confirmation. Evidence: [J03 exact diff correction](../evidence/tracki-j03-gateway-exact-diff-correction-20261215T0244CST.json).

The previous 02:06 B01 status has been corrected through the existing mailbox: `tracki-j03-exact-gateway-diff-correction-20261215T0248CST-001.json`. Owner ACK remains pending; sending the correction is not an ACK or approval.

## 2026-12-15 02:46 CST — J01 natural cycle and J05 Time Machine readback

J01 `unit-mac-03` advanced naturally to 02:45:39; read one second later, all 3 endpoints and 9/9 checks were PASS, and the reconcile receipt state was `complete`. This does not test failover or notification delivery and does not explain the preserved 01:20 timestamp anomaly. J05 read-only status on `unit-mac-04` found `/Volumes/TimeMachine` mounted as external APFS UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`, but `tmutil destinationinfo` reports no configured destination, `tmutil status` is idle, and `tmutil latestbackup` fails with Code 17. No backup or volume changes were attempted; setup remains deferred under the prior user instruction. Evidence: [J01/J05 live readback](../evidence/tracki-j01-j05-live-readback-20261215T0246CST.json).

## 2026-12-15 02:57 CST · J02 candidate lineage and J03 native runtime refresh

- J02: `unit-bot-02` and `unit-bot-03` remain reachable with `worker.service` active, restart count 0, `MemoryMax=4 GiB`, `TasksMax=100`; both still run as root, the listed systemd hardening controls remain off, and `systemd-analyze security` reports `9.6 UNSAFE`. Current `/health` is HTTP 200 and identifies the correct `lb-task/0.1` worker, but its response has no queue/running/task-isolation fields; this read therefore does not prove no in-flight task or task isolation.
- The latest independent J02 path-safety review (2026-12-13 21:39 CST) hashes match the current exported candidate files exactly: app `1b642dc0…` and test `43affe54…`. The candidate directory is not a Git worktree; its registered worktree entry is prunable and points to a missing gitdir. Registered HEAD `770ae48…` contains the baseline app, not the reviewed fix. Preserve the snapshot and review; do not deploy from it or claim a fix commit. No candidate was changed, no task submitted, no restart or test run.
- J03: live read confirms `/Volumes/Model` UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` mounted (2 TB). Managed native oMLX LaunchDaemon is running, health and authenticated status are HTTP 200; it reports MiniCPM5 loaded and Qwen cataloged but unloaded. External model import remains paused. No load, inference, setting edit, or restart performed.
- Evidence: [J02/J03 live refresh](../evidence/tracki-j02-j03-live-refresh-20261215T0257CST.json).

## 2026-12-15 03:00 CST · J02 candidate worktree restored

- Preserved `/private/tmp/work-agent-task-isolation` unchanged and created a new Git worktree `/private/tmp/work-agent-task-isolation-rebound-20261215` on branch `tracki/bot-task-isolation-rebound-20261215` at baseline `770ae48…`.
- Copied the current app, regression test and CI workflow byte-for-byte; app/test hashes match the latest narrow path-safety review and workflow hash matches the original full-candidate review. The original full review's app/test hashes differ from current files, so a fresh independent review of the composed candidate remains required. No tests were run and no commit/push/deploy occurred.
- Evidence: [J02 candidate worktree rebound](../evidence/tracki-j02-candidate-worktree-rebound-20261215T0300CST.json).
- Production gate remains open: bot services still run as root, the `/health` contract does not prove zero in-flight work, and there is no specific creator-approved canary window in the current record.

## 2026-12-15 03:02 CST · J02 in-flight counter interpretation correction

- Correction to the 02:57 note: the top-level `/health` field list omitted nested `guards` members. Direct current reads show both workers report `guards.running=0` and `guards.queued=0`; this is an instantaneous application counter and supports a zero-in-flight preflight at this sample time. The deployed response has no `task_isolation` guard key. No task or service action occurred.
- Evidence: [J02 in-flight health counts correction](../evidence/tracki-j02-inflight-health-counts-correction-20261215T0302CST.json). The older receipt is retained; this correction supersedes only its interpretation of in-flight state.

## 2026-12-15 03:09 CST · J02 rebound candidate independent review

- Fresh independent read-only review of the complete rebound candidate returned `CLEAR / APPROVE`, bound to base `770ae48…` and exact app/test/workflow hashes. No CRITICAL/HIGH/MEDIUM findings. LOW: test file remains untracked and must be deliberately included in any later commit. Review did not run tests or authorize deployment.
- At 03:02 CST, the workers' nested health counters reported `running=0, queued=0`; this is a point-in-time preflight only. Repeat immediately before any canary. Service-owner confirmation and specific creator authorization remain required; target-host UID/GID, ACL, cgroup, rollback and recovery behavior remain unverified.
- Evidence: [J02 rebound independent review](../evidence/tracki-j02-rebound-independent-review-20261215T0309CST.json). Full review: `/private/tmp/work-agent-task-isolation-rebound-20261215/.omo/evidence/j02-rebound-20261215-code-review.md`.


## 2026-12-15 03:13 CST · J02 bot-02/03 只读复核

- 经 MBP 现有 Fleet Ops SSH 配置再次只读检查：两台 `worker.service` 均 active/running，`NRestarts=0`，health HTTP 200；瞬时 `queued=0/running=0`。
- 两台仍以 root 运行，`NoNewPrivileges`、`ProtectSystem`、`ProtectHome`、`PrivateTmp`、`PrivateDevices` 均为 `no`，`MemoryMax=4 GiB`、`TasksMax=100`、`KillMode=control-group`。health 未提供 `task_isolation`（读数为 null）。零队列/运行计数只是当前采样，不证明持久静默或任务级隔离。
- 本轮未派工、改配置/权限、重启、部署、运行测试或提交。生产 canary 仍待具体创造者授权；执行前须再次做新鲜 no-inflight 预检，并确认服务属主及回退入口。
- 证据：[J02 bot-02/03 只读复核](../evidence/tracki-j02-live-recheck-20261215T0313CST.json)。


## 2026-12-15 03:18 CST · J03 挂载保护候选与 Mac-04 现读

- MBP strict SSH 只读复核：`/Volumes/Model` 已挂载，APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`；受管 internal oMLX LaunchDaemon running，health HTTP 200。当前 `model_dir` 与 `model_dirs` 仅指向内置目录，外盘模型导入保持暂停。
- J03 startup-bundle v4 的当前代码摘要与最终独立 Review 完全匹配；最终裁决 CLEAR / APPROVE，候选记录 84 项离线测试通过。该 Review 仅针对隔离候选，不是生产安装批准。
- 候选拟变更 `com.omlx.autostart`、`com.omlx.gateway`、`com.omlx.resident` 三个外盘相关 LaunchDaemon，并安装 `com.work-agent.model-volume-mount`；明确排除 `com.local.work-agent.studio-omlx-headless`。仍需具体生产授权、属主维护窗口、现场回执及冷启动/缺盘恢复验收。
- 本轮未导入/加载模型、推理、改服务配置、安装/重载 LaunchDaemon、重启、提交或推送。证据：[J03 Mac-04 与挂载保护候选现状](../evidence/tracki-j03-mac04-mount-candidate-readiness-20261215T0318CST.json)。


## 2026-12-15 03:24 CST · J03 Mac-04 只读续检

- 新鲜 SSH BatchMode 只读读数：`/Volumes/Model` 仍挂载，APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`；internal oMLX LaunchDaemon 状态为 running，`127.0.0.1:8000/health` 可达，配置的模型根仍仅为内置目录。
- 外盘模型导入继续暂停。此读数不证明外盘模型 catalog/load/inference、冷启动顺序或缺盘恢复。
- 未运行候选 `--check`：其路径会调用远端 `sudo -n true`，为避免可能刷新目标机 sudo 时间戳，本轮只使用不带 sudo 的只读 SSH 读取。未安装/重载服务、未改配置或运行模型。
- 证据：[J03 Mac-04 只读续检](../evidence/tracki-j03-mac04-live-readback-20261215T0324CST.json)。生产 startup-bundle 安装仍需具体批准、服务属主维护窗口和回退确认。


## 2026-12-15 03:27 CST · J01 最新自然周期读回

- 从 unit-mac-03 直接只读 Fleet Ops 服务健康源：自然周期快照时间 03:25:39 CST、文件 mtime 03:25:39 CST；3 个登记端点、9 项检查均 PASS，reconcile `complete`。
- 01:20 的源端时间倒序异常根因仍 UNKNOWN；本轮不做重采/改时钟/改写者。此样本不覆盖故障转移、通知投递或持续可靠性。
- 未修改服务、调度、告警、网络或配置。证据：[J01 最新自然周期读回](../evidence/tracki-j01-natural-cycle-refresh-20261215T0327CST.json)。


## 2026-12-15 03:28 CST · J05 Mac-04 Time Machine 目标复核

- strict SSH 只读复核：`/Volumes/TimeMachine` 为 APFS，UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`，仍已挂载；`tmutil destinationinfo` 明确返回 no destinations，当前无备份在跑；`latestbackup` 报 ErrorDomain Code 17。
- 判定：当前问题是 Time Machine 目的地尚未配置；此报错本身不证明磁盘损坏。此前用户选择先接盘、稍后设置，本轮不把“继续”解释为配置授权；无备份/恢复成功证据。
- 未配置目的地、启动备份、抹盘或恢复。证据：[J05 Mac-04 Time Machine 目标复核](../evidence/tracki-j05-mac04-timemachine-destination-readback-20261215T0328CST.json)。


## 2026-12-15 03:38 CST · J02 rebound 隔离候选定向测试

- 在 `/private/tmp/work-agent-task-isolation-rebound-20261215` 运行 `tests/test_worker_task_isolation.py`：32 passed，3 subtests passed；`git diff --check` PASS。
- 测试前复核 app/test/workflow SHA-256 与独立复核报告相符；候选 HEAD 仍为基线 `770ae48…`，工作区改动保持未提交。
- 该验证只覆盖本地候选和隔离测试，不证明目标机 systemd 属性、有效 UID/GID、ACL、cgroup、进程树终止或恢复。未提交任务、未接触 Bot、未改生产配置、未提交/推送/部署。
- 上线仍需具体 canary 批准及服务属主确认。证据：[J02 候选定向测试](../evidence/tracki-j02-candidate-tests-20261215T0338+0800.json)。


## 2026-12-15 03:41 CST · J02 测试结果回传与属主请求

- 已通过既有 `orchestrator-to-b01` 邮箱向 B01/B03 回传隔离候选测试结果和精确摘要，要求确认 worker 属主、no-inflight 信号、canary 授权/窗口、UID/GID 前置条件及回退责任。发送不等于 ACK。
- 协作回执：[J02 测试结果与属主请求](/Users/xiamingxing/Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/orchestrator-to-b01/tracki-j02-candidate-test-result-20261215T034152CST-001.json)。
- 未派发 Bot 任务，未改主机/服务/权限，未提交/推送/部署。

### 2026-12-15 03:46 CST — J02 management-route correction and live readback
- Corrected the 03:41 status statement: current host is MBP (`hostname=mbp`); the regular `~/.ssh/config` has Fleet Ops Include scoped within `Host unit-mac-04`, so generated Bot aliases do not apply there. Direct use of the existing `/Users/xiamingxing/Project/fleet-ops/generated/ssh_config.fleet` succeeded for both Bot 02 and 03 with strict host-key verification.
- Fresh read-only checks at 03:45 CST: both `worker.service` active/running, `NRestarts=0`, root service identity, MemoryMax=4GiB, TasksMax=100, KillMode=control-group; `NoNewPrivileges`, `ProtectSystem`, `ProtectHome`, `PrivateTmp`, `PrivateDevices` are disabled. `/health` returned each expected worker identity and `ok=true`; `task_isolation=null`. systemd job list empty; application in-flight queue was not queried in this check.
- No production changes made. Candidate remains uncommitted and separate. Sent correction/request for service owner, accepted no-inflight signal, target UID/GID preconditions, effective authorization and rollback owner to B01/B03 in `genesis-collaboration/mailbox/orchestrator-to-b01/tracki-j02-live-readback-correction-20261215T0346CST-001.json`.

### 2026-12-15 03:49 CST — J03 internal oMLX live state
- Fresh read-only `unit-mac-04` check: `/Volumes/Model` mounted; `~/.omlx/settings.json` has only internal `model.model_dirs` (`/Users/xiamingxing/.local/share/work-agent/models`), file mtime Dec 12 20:17 CST; earlier config backups remain. oMLX health returns `healthy`, `default_model=MiniCPM5-1B-MLX`, `model_count=2`, `loaded_count=1`.
- The previously approved internal-only restoration target is already reflected; no edit/restart was necessary and none was performed. This does not prove external Model volume model discovery/load, cold boot ordering, or missing-volume recovery. External import remains paused.
- Sent current evidence and owner-routing request to B01/B03: `genesis-collaboration/mailbox/orchestrator-to-b01/tracki-j03-internal-omlx-current-status-20261215T0349CST-001.json`.
- Follow-up app-level `/health` at 03:48 CST (read-only) on both Bot 02 and 03 returned `running=0, queued=0`; source `services/lb-worker/app.py` confirms those are current `RUNNING` and `QUEUE` lengths. This is a point-in-time no-inflight observation, not service-owner ACK or canary authorization. Addendum sent to B01/B03 as `genesis-collaboration/mailbox/orchestrator-to-b01/tracki-j02-application-inflight-current-20261215T0349CST-001.json`.


### 2026-12-15T03:59:10+08:00 — J03 candidate-vs-live drift and operational impact
- Strict SSH read-only compared the v4 reviewed startup-bundle candidate against Mac-04. All 11 target artifacts are either missing or differ from the candidate hashes: three external runners differ; two user helpers and one system helper are missing; the mount helper and four LaunchDaemon plists differ. Existing hashes and exact candidate hashes are recorded in [J03 candidate/live drift evidence](../evidence/tracki-j03-model-guard-live-drift-20261215T0359CST.json). Candidate installer and sync-script hashes still match the v4 final independent review.
- Current internal native oMLX remains healthy (`default_model=MiniCPM5-1B-MLX`, `model_count=2`, `loaded_count=1`); its configured directory is internal-only. The Model volume is mounted with UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`.
- The three external services are currently loaded/running. The candidate transaction reloads all four system labels, including those three; this can interrupt external model/gateway consumers. It excludes `com.local.work-agent.studio-omlx-headless`, does not alter model contents or credentials, and has a transactional backup/rollback path.
- No install or reload occurred. User instruction to prepare mount protection and prior internal-only restoration approval do not authorize this separate external production service reload. Await exact service-owner confirmation and a production maintenance window before applying.


### 2026-12-15 04:06 CST · J05 VM99110/PBS 只读现场复核

- 经 Fleet Ops 生成的 SSH 配置、严格主机密钥验证访问 `unit-hv-02`：VM 99110 名称为 `vm-code-01`，当前 stopped、`onboot=0`，配置无网卡，磁盘卷为 `vm-fast:vm-99110-disk-0`，cloud-init 卷仍在。
- PBS 存储 `bot-05-pbs` 当前 active；VM 101 的 `2026-12-11T17:30:05Z` 快照仍列于存储目录。此读数证明存储/目录可读，不证明该快照载荷当前通过校验，也不证明应用可恢复。
- 继续只读核验 PBS 端口 8007 的 listener 与匿名版本 API：当前 API 返回 401（需要认证），TLS 证书 SHA-256 与 PVE `storage.cfg` 中登记 pin 一致。`proxmox-backup-manager` CLI 不在 `bot-05` 的 PATH；未使用凭据查询任务或校验状态。
- 沿用前次已消耗的隔离启动授权，不对当前世代再次启动或恢复；无新授权推定。未检查来宾内容、未改变 VM/PBS、未清理或修改备份。
- 证据：[J05 VM99110 与 PBS 实时只读复核](../evidence/tracki-j05-vm99110-live-readback-20261215T0406CST.json)。


### 2026-12-15 04:11 CST · J01 健康快照实时读回

- 经 unit-mac-03 严格 SSH 只读读取 Fleet Ops 的 `service-health.json`：文件 mtime 与源端 `observed_at` 均为 04:10:56 CST；登记的 3 个端点状态均为 PASS。
- 当前快照的 `reconcile` 字段为空/null；本次未核实其生产者调度或字段语义，因此不把它推断为 reconcile 完成。
- 未改服务、调度、告警、网络或配置；本样本不证明故障切换、通知投递、持续可靠性或未登记端点。
- 证据：[J01 健康快照实时读回](../evidence/tracki-j01-health-snapshot-live-readback-20261215T0411CST.json)。


### 2026-12-15 04:16 CST · J01 实际写者与五分钟周期确认

- 在 unit-mac-03 查到当前用户 crontab 的 `*/5` `cycle.sh` 项；旧 `com.fleetops.cycle` plist 已改名为 `.disabled-by-cron`，launchd 无该 label。周期日志在 20:15:38Z（04:15:38 CST）有 `SAMPLED` 结果，随后快照 mtime 为 04:15:41 CST。
- 本次 3 个登记端点均 PASS；监测器输出 `pending_reconciliation=false`、`delivery_failures=0`、`opened_or_refreshed=0`、`resolved=0`、`unknown=0`。因此此前快照中的 `reconcile:null` 是 snapshot 本身未包含该字段；完成状态来自 cycle stdout 回执。没有据此宣称告警端到端投递或 WAN 故障切换已验证。
- 源端 `tools/cycle.sh` 与 `tools/service_health_monitor.py` 同时确认此采集和回执分层。未改 crontab、launchd、服务、网络或配置。
- 证据：[J01 周期写者与运行读回](../evidence/tracki-j01-cycle-writer-live-20261215T0416CST.json)。


### 2026-12-15 04:22 CST · J05 PBS 精确快照验证历史补读

- 通过现有 `unit-bot-05` root SSH 只读进入宿主 Docker 的 PBS 容器，读取 `proxmox-backup-manager task list/log`；未使用 API token或修改作业。
- 目标 `vm/101/2026-12-11T17:30:05Z` 最后一次实际验证发生于 2026-12-11 18:15:00Z，任务 18:15:23Z 以 `TASK OK` 结束；目标块日志覆盖 `qemu-server.conf.blob`、`fw.conf.blob`、`drive-scsi0.img.fidx`，记录 `verified 1011.23/3184.00 MiB`、0 errors。2026-12-12、13、14 的 `verify-backup1` 任务整体均 OK，但对这个目标逐次标注 `recently verified` 并跳过。
- 因此该快照有历史 PBS chunk 校验成功证据，但本次没有新鲜重验；也不证明恢复后客体文件或应用功能。VM99110 已批准的隔离启动不重复执行；VMID 100 新隔离恢复仍按既有待批项处理。
- 证据增补：[J05 VM99110 与 PBS 实时读回](../evidence/tracki-j05-vm99110-live-readback-20261215T0406CST.json)，并与既有 [J05 PBS 精确源快照校验记录](../evidence/tracki-j05-pbs-verify-source-snapshot-live-20261214T1343CST.json)互相对照。


### 2026-12-15 04:29 CST · J01 告警消费与悬挂事件读回

- unit-mac-03 最新健康样本为 04:25:40 CST，3 个登记端点及 9 项检查均 PASS；对应 reconcile receipt 为 `complete`，完成时间 04:25:40.945 CST。
- 告警事件账有 450 条服务事件（`sent=224`、`resolved=197`、`cooldown=3`、`no_change=26`）。仍有两条 `listener-registration` 告警处于 firing：`infra-ops-01` 最后事件为 12-05 04:12 CST / source seq 235，`infra-net-01` 为 12-11 14:36 CST / seq 308；已接受的源序列到 318，未见这两条后续 resolve。它们不在当前 3 个端点健康快照内，不能据快照 PASS 自动清除。
- `notify.apply_service_event` 强制服务事件走本地 `log` 与 `swiftbar` 通道；`delivery_status=delivered` 仅证明本地消费路径接受通道，不证明桌面实际通知被用户看到。本轮没有制造告警或进行外发测试。
- 观测到 `~/.local/state/fleet-ops` 为 0755，`alerts.json` 和 `events.jsonl` 为 0644；只记录，不改权限。建议由状态目录属主单独评估本地服务元数据的可读范围。
- 结论：周期采集与本地告警账运行；当前端点健康为 PASS；端到端通知投递未验证；两条 listener 告警待对照源端当前状态。未 resolve 告警、未变更配置/权限/网络、未运行测试。
- 证据：[J01 告警消费与 firing 读回](../evidence/tracki-j01-alert-consumer-and-firing-delta-20261215T0429CST.json)。

- **04:29:03 CST 源端补核**：经 unit-mac-03 已配置的只读 Feed Reader 直接读取当前源 Feed，max seq=318；`infra-ops-01` seq 235 与 `infra-net-01` seq 308 的最新 listener 事件都仍为 `OPEN / LISTENER_REVIEW`，没有后续 `RESOLVE / PASS`。因此两条 firing 是源端当前状态，不应当作陈旧缓存或自动清除；它们处于单独的 listener review 状态，不包含在本轮 3 个 service-health endpoint 快照里。证据已补入同一 J01 告警读回文件。


### 2026-12-15 04:38 CST · J01 listener 源状态及属主路由补核

- 直接读取 infra-ops-01 上现役 `fleet-listener-status.py`：listener 快照观测于 04:35:05 CST，年龄 167 秒、FRESH；`infra-ops-01` 为 REVIEW（1 PASS、6 MISSING、2 BIND_MISMATCH、3 未知监听），`infra-net-01` 为 REVIEW（2 PASS、5 未登记监听）。Tailscale Serve 实测：infra-net-01 提供 `svc:alerts` TCP/80 → `127.0.0.1:9210`；infra-ops-01 Serve 为空。
- systemd 读回：`work-agent-network-observer.service`（服务账户 `work-agent-network-observer`）04:33:09–04:33:10 CST 成功；`work-agent-service-incidents.service`（ops）04:34:09 CST 成功。源事件流 high_seq=318、updated_at 04:34:09 CST；seq235 与 seq308 仍为 OPEN/LISTENER_REVIEW，无后续 listener 事件。部署代码以新鲜源状态 PASS 才发 RESOLVE；因此不在消费者侧手工清警。
- 现有 Owner 证据：B03 曾对 J01 维护Owner回复 UNKNOWN；B01 发起的中心 Owner ACK 尚待本人回复，源/登记属主仍未识别。已沿原 task `TRACK-I-J01-LISTENER-REGISTRATION-RECONCILIATION` 向 B01/B03 发送补充只读证据及具名属主请求；未新建任务。
- 无生产配置、Serve、网络或告警修改；无测试。证据：[J01 listener 当前源读回](../evidence/tracki-j01-listener-source-current-readback-20261215T0438CST.json)，协作补件：[原 J01 任务的属主路由补充](../../../../Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/orchestrator-to-b01/tracki-j01-listener-source-current-readback-20261215T0438CST-001.json)。


## 2026-12-15 04:44 CST · J03 Mac-04 internal oMLX service stability readback

- Strict SSH read-only check: `system/com.local.work-agent.studio-omlx-headless` is a running LaunchDaemon, active count 1, PID 83487 (`omlx-server`), and PID/run count remained unchanged across 12 seconds. Loopback `:8000/health` is healthy with `MiniCPM5-1B-MLX` default. Selected settings fields show only the internal model root and `model_fallback=false`.
- `launchctl` retains `runs=2171` and `last exit code=3`; these are historical fields while the current PID stayed stable. Their cause was not established. A separate `/Volumes/Model/omlx/bin/omlx-autostart` process is also visible; it is a separate runtime path.
- No inference, model load/unload, settings edit, restart/reboot, external model import, or mount-guard install. Cold-start, missing-volume recovery, and external model qualification remain unverified. Evidence: [J03 Mac-04 internal service stability](../evidence/tracki-j03-mac04-internal-service-stability-20261215T0444CST.json).


## 2026-12-15 04:48 CST · J03 mount-guard v4 review binding and live drift

- Recomputed all seven SHA-256 entries in the v4 candidate contract; 7/7 match the current candidate, including the installer. The independent final review is `CLEAR / APPROVE` for the isolated candidate only. The source worktree remains dirty and uncommitted; it was not modified.
- Ran the candidate's read-only `--check` against `unit-mac-04`: exit 3, eleven startup-bundle file entries differ (external runners/plists and guard/helper files); privileged LaunchDaemon state is UNKNOWN because no sudo ticket was available. No write or reload occurred.
- An apply would install/replace the three external oMLX runners/plists plus shared mount helpers and a new mount-guard LaunchDaemon, then bootout/bootstrap all four external labels in one rollback-capable transaction. The internal `com.local.work-agent.studio-omlx-headless` service is excluded. Backup root is `/var/backups/work-agent/omlx-startup-<timestamp>`.
- Production install and physical cold-start/missing-volume/rollback acceptance remain unauthorized and outstanding. Evidence: [J03 v4 guard current check](../evidence/tracki-j03-mount-guard-v4-current-live-check-20261215T0448CST.json).

## 2026-12-15 04:55 CST · J01 cross-registry listener readback

04:55 CST 对权威 listener 状态、Fleet Ops Tailscale service registry 与 `infra-net-01` 的实时 Serve 配置进行只读交叉核验。源状态仍为 `FRESH / REVIEW`。`infra-net-01` 的 `127.0.0.1:9210` 虽未出现在 listener monitor 的 `inventory/hosts.toml` 投影中，但 Fleet Ops `tailscale-service-registry.toml` 将其登记为 `alerts`，实时 Serve 也将 `svc:alerts:80` 代理至该端口；因此它是跨登记面的已知监听，不属于无解释监听。该对账不证明应用健康，也不改变总体 `REVIEW`：该节点仍有四个其他未配对候选；`infra-ops-01` 仍有六个缺失端点、两个绑定不匹配及三个未配对候选。尚无具名属主裁定，本轮未改生产配置、Serve、告警或网络。证据：[J01 跨登记面监听复核](../evidence/tracki-j01-listener-cross-registry-current-readback-20261215T0455CST.json)。

## 2026-12-15 04:58 CST · J03 approved internal-service state verification

04:58 CST 按创造者批准的“恢复内置模型服务”范围进行只读前置核验。`~/.omlx/settings.json:model` 当前 `model_dir` 仅指向内部 `/Users/xiamingxing/.local/share/work-agent/models`，该目录存在；`model_fallback=false`。`system/com.local.work-agent.studio-omlx-headless` 当前 running，PID 83487、launchd runs 2171；本机 `/health` 返回 HTTP 200、`healthy`、默认 `MiniCPM5-1B-MLX`。与 04:44 样本相比 PID/run count 未变、进程时间增加约 14 分钟，目标状态已经满足，故本轮未写配置或重启服务。Launchctl 保留的 `last exit code=3` 是历史字段，不等同当前失败。此次没有推理、冷启动、重启、缺卷或回退验收；外盘导入及生产挂载保护仍暂停。证据：[J03 内置模型服务授权状态复核](../evidence/tracki-j03-mac04-internal-service-approved-state-readback-20261215T0458CST.json)。

## 2026-12-15 05:01 CST · J05 Mac-04 Time Machine destination readback

05:01 CST 对 `unit-mac-04` 执行只读检查：Time Machine 显示 `No destinations configured`，当前没有备份会话；`TimeMachine` APFS 卷（UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`，约 1 TB）已挂载，SMART 状态为 `Verified`。这不证明备份内容或可恢复性。创造者此前选择“先接盘，稍后设置”，因此未配置目标、未启动首备、未改卷。当前依赖现场在系统设置中选定备份目的地；创建或加密目标前需遵守屏幕提示，若提示抹盘或接管既有备份应停止并复核。证据：[J05 Mac-04 Time Machine 当前状态](../evidence/tracki-j05-mac04-timemachine-target-live-20261215T0501CST.json)。

## 2026-12-15 05:06 CST · J01 infra-net-01 listener cross-source refresh

05:06 CST 的 listener snapshot 仍为 `FRESH / REVIEW`。在不改配置的情况下，将候选监听与 Fleet Ops service registry、`config/fleet-gateway.conf`、实时 Serve 及 user systemd unit 交叉核验：`9210` 的 `python3` listener 对应已登记 `alerts` 服务，且实时 Serve 路由 `svc:alerts:80` 至该端口；`18640` 对应 active/running `gateway-readiness.service`，并被网关源配置引用，但不是登记端点；`9100` 对应 active/running `node_exporter.service`，但 infra-net-01 未登记该监控服务。80/8443 有运行中的 nginx master 以及 Fleet Ops 网关源配置声明，但无法把 live socket 直接关联到 nginx PID，且没有验证部署配置身份；仍待属主核对。故不能以“服务看起来已知”清除 source alert。`infra-ops-01` 同一快照仍为 6 MISSING、2 BIND_MISMATCH、3 个未登记监听；J01 具名属主 ACK 仍未收到。本轮未改 inventory、service registry、nginx、Serve 或告警。证据：[J01 infra-net-01 跨源监听复核](../evidence/tracki-j01-infra-net-listener-cross-source-readback-20261215T0506CST.json)。


## 2026-12-15 05:15 CST · J01 Nginx deployed-config reconciliation readback

- 新鲜 Fleet Ops listener 投影仍为 `FRESH / REVIEW`（source `observed_at=2026-12-14T21:15:26Z`）：`infra-net-01` 两条登记端点 PASS，五个候选监听仍未登记；`infra-ops-01` 有 6 个 MISSING、2 个 BIND_MISMATCH。
- `unit-net-01` 上 Nginx systemd active、MainPID 1283944；观察到 `0.0.0.0:80` 和 `0.0.0.0:8443` 监听，部署配置包含 `listen 80`/`listen 8443 ssl`。暂不能证明 socket 的 PID 归属：非特权 `ss` 不显示进程，`sudo -n` 被拒。非特权 `nginx -T` 因无法读取私钥而未能完成有效配置解析；不把这当作 Nginx 配置错误或通过。
- 暂存配置、`/etc/nginx/conf.d/fleet-gateway.conf` 与 `last-applied.sha256` 三者一致（`0d18f9e3…`，重载 timer active/enabled），但当前 Fleet Ops checkout 的 `config/fleet-gateway.conf` 摘要为 `e3721020…`。该部署版本的来源/是否为有意专用版本尚未核实；不覆盖、不回滚、不重载。无服务、登记、Serve、网络或告警变更。证据：[J01 Nginx 配置实时读回](../evidence/tracki-j01-infra-net-nginx-live-config-readback-20261215T0515CST.json)。

- 05:18 CST 对两份可读配置做只读 diff：部署版新增五个 upstream（console/services/hub/hawkui/observatory 主备）、`/console-health`、`/observatory-health` 与 `@observatory_standby`；注释标注 F4 及 12/13–14，但注释不能证明审批或规范采纳。Fleet Ops 当前 checkout HEAD 为 `1a83d80`，源文件干净。部署来源仍 UNKNOWN；保留运行版本，待 Nginx/服务属主裁决。补充证据：[J01 源与部署配置差异](../evidence/tracki-j01-infra-net-nginx-repo-vs-deployed-diff-20261215T0518CST.json)。


## 2026-12-15 05:26 CST · J03 Model volume and native oMLX status refresh

- Strict read-only refresh on `unit-mac-04`: `/Volumes/Model` is mounted as APFS on PCIe device `disk7s1`, UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`; native oMLX health/API status return 200, status `ok`, default `MiniCPM5-1B-MLX`.
- Authenticated `GET /v1/models/status` shows one loaded model (MiniCPM5); Qwen3-4B is catalogued but unloaded, and its resolved model root is the internal home path with the path present. The mounted external Model volume is therefore not currently serving this Qwen catalog entry. No load or inference was triggered.
- Creator pause on external import remains in force. No settings, service, disk, or launch configuration changed. External-volume inference, cold-start and missing-volume recovery remain unqualified. `~/.omlx/admin_api_key` is absent while the service key exists inside settings; the local probe code expects the helper file, but its default receipt path is absent, so active monitoring impact is UNKNOWN. Evidence: [J03 Mac-04 Model volume and native oMLX refresh](../evidence/tracki-j03-mac04-model-volume-and-runtime-refresh-20261215T0526CST.json).


## 2026-12-15 05:36 CST · J03 native/Fleet Ops readiness disagreement

- Re-read the local Fleet Ops snapshot and reran its fixed observer from `unit-mac-03`: `unit-mac-04` host/transport observation succeeded, `/Volumes/Model` remained mounted, but projected oMLX readiness was `unavailable`.
- A separate read-only loopback check on `unit-mac-04` returned `/health` 200, authenticated `/api/status` 200 (`ok`, version 0.8.4), and `/v1/models/status` 200 with one loaded model and two catalog entries. These sources disagree on readiness; cause not established. No load, inference, config change, restart, or reboot.
- Corrected scope: the Work-Agent `ops/studio/health.py` helper-file/receipt gap is not evidence that Fleet Ops lacks coverage. The Fleet Ops heartbeat named `studio-health` is bound to inventory host `studio-01` → `unit-mac-01`, not 128GB `unit-mac-04`; unit-mac-01 had a fresh receipt. Mac-04 has a separate Fleet Ops fixed-observer signal, currently reporting readiness unavailable.
- External model import remains paused. The proposed internal-only `model_dirs` recovery/reload was not performed; production config/service restart remains pending the specific authorization already requested. Evidence: [J03 native versus Fleet Ops readiness](../evidence/tracki-j03-mac04-native-vs-fleet-readiness-20261215T0536CST.json).

## 2026-12-15 05:43 CST · J03 readiness root-cause reconciliation

- Correction to the 05:36 interpretation: the cause is established in the prior direct read-only evidence, not unknown. The deployed fixed observer requires the retired GUI job `gui/501/com.local.work-agent.studio-omlx`; it returns `unavailable` before HTTP checks while the actual system LaunchDaemon is headless and running. The 2026-12-14 installed observer hash is unchanged from that contract. Today's 05:34 fixed-observer sample and 05:36 native API sample reproduce the same projection disagreement.
- The previously reviewed isolated candidate recognized the headless service and returned `ready/mounted`; it remains uncommitted and undeployed. The canonical source/publisher and service-owner deployment ACK remain UNKNOWN/not found. No production change or restart was made; external model import remains paused.
- Preserve the older records as historical evidence. This addendum corrects the current interpretation only; it does not establish model inference, cold-start, missing-volume recovery, or production acceptance. Evidence: [J03 readiness source-contract reconciliation](../evidence/tracki-j03-readiness-source-contract-reconciliation-20261215T0543CST.json).

## 2026-12-15 05:47 CST · J01 natural network-health refresh

- Read the existing Fleet Ops service-health snapshot from `unit-mac-03`; source sample age was 119 seconds at read. All three registered endpoints PASS: A/B CoreDNS address/TCP/UDP, network HTTPS address/TLS expiry, and gateway liveness/readiness.
- No cycle was triggered, fault injected, link switched, or configuration changed. This is current point-in-time health only; it does not establish WAN failover, independent failure domains, alert delivery, or Observatory consumption. Evidence: [J01 live network service health](../evidence/tracki-j01-network-service-health-live-20261215T0547CST.json).

## 2026-12-15 05:50 CST · J01 Nginx deployed-source hash search

- Read-only SHA search found no exact copy of deployed `unit-net-01` Nginx config hash `0d18f9e3…` in the primary Fleet Ops checkout (`e3721020…`), two inspected Fleet Ops worktrees (`d8c9888d…`), or the located Genesis L4 source snapshots (`49d38bc…` / `2a4581a7…`). The primary tracked config file is clean. This is bounded to those paths and does not prove global absence or approval status.
- Preserve the active deployment: no source edit, Nginx reload, registry change or network operation. The Nginx/service owner must identify the canonical deployed revision and its intended registration before reconciliation. Evidence: [J01 deployed config source search](../evidence/tracki-j01-nginx-deployed-hash-source-search-20261215T0550CST.json).

## 2026-12-15 05:53 CST · J03 external Model startup-guard candidate

- The isolated Fleet Ops candidate at `/private/tmp/fleet-ops-j03-model-mount-auth-preserve-20261214` is bound to HEAD `5a15489f14d6ff730684beb17cbb11a9a9d28681`; its working tree remains dirty and uncommitted. The final read-only review is `CLEAR / APPROVE` for candidate code only, with exact hashes recorded in the review and v4 contract receipt. The receipt reports 84 offline tests passed; they were not rerun in this continuation.
- The candidate guards external Model volume startup and explicitly excludes internal `com.local.work-agent.studio-omlx-headless`. No Mac-04 access, install, service reload, model change, commit, or push occurred. Production install, maintenance/recovery window, on-host receipt, cold-boot/missing-volume/model discovery/inference/rollback remain separate gates. Evidence: [J03 startup-guard candidate status](../evidence/tracki-j03-model-volume-startup-guard-candidate-20261215T0553CST.json).

## 2026-12-15 05:57 CST · J03 internal oMLX recovery authorization follow-through

- After the creator's “继续吧” response to the exact internal-service recovery request, a strict SSH readback found the desired internal-only `model.model_dirs` already in place. The managed headless LaunchDaemon is running; authenticated `/api/status` and `/v1/models/status` returned 200, status `ok`, one loaded MiniCPM5 model and two catalog entries. The current process has run continuously for over two days; the historical `runs=2171` counter alone was not a current crash-loop signal.
- No config write, backup, service reload, model load/inference, or external import was needed. The external startup-guard remains a separately reviewed isolated candidate, not installed. Evidence: [J03 internal oMLX live recovery readback](../evidence/tracki-j03-internal-omlx-live-recovery-readback-20261215T0557CST.json).

## 2026-12-15 06:00 CST · J02 bot-02/03 Worker live readback

- From MBP using the Fleet Ops generated SSH config with strict host-key verification, both workers are reachable; `worker.service` is active/running with `NRestarts=0`, health HTTP 200, and matching worker identity. Both still run as root; `NoNewPrivileges`, `ProtectSystem`, `ProtectHome`, `PrivateTmp`, and `PrivateDevices` remain off. `MemoryMax=4GiB`, `TasksMax=100`, `KillMode=control-group`.
- Systemd job lists were empty, but `/health` exposed no application queue/running counters; this does not establish no in-flight task. No task was submitted and no service, account, network, or host changed. Production isolation canary remains gated on the actual service owner, accepted no-inflight signal, a one-node maintenance window, specific authorization, and independent stop/rollback. Evidence: [J02 bot-02/03 live readback](../evidence/tracki-j02-bot02-03-worker-live-readback-20261215T0600CST.json).

## 2026-12-15 06:02 CST · J01 natural periodic service-health refresh

- Re-read the existing collector file over strict SSH without triggering a cycle. The source sample at 06:00:40 CST was 95 seconds old at read; all three registered endpoints PASS, including A/B CoreDNS UDP/TCP, network HTTPS/TLS, and gateway liveness/readiness.
- This proves a fresh natural periodic sample only. It does not prove WAN failover, independent failure domains, alert delivery, or Observatory consumption. No cycle, fault injection, failover, or configuration change occurred. Evidence: [J01 live network health](../evidence/tracki-j01-network-service-health-live-20261215T0602CST.json).

## 2026-12-15 06:10 CST · J01 five-minute cycle continuity readback

- Read the existing `jobs.jsonl` and service-health snapshot on `unit-mac-03` over strict SSH without triggering the collector. The crontab declares `cycle.sh` every five minutes; the latest five `service_health` records span 05:45:40–06:05:38 CST, each `status=ok`, `rc=0`. At 06:10:20 CST the snapshot age was 282.5 seconds; all three registered endpoint statuses remained `PASS`.
- This is bounded evidence for five recent natural cycles, not indefinite continuity or failover/alert/consumer acceptance. No cycle, fault injection, configuration change, or service operation occurred. Evidence: [J01 cycle continuity readback](../evidence/tracki-j01-network-health-cycle-continuity-20261215T0610CST.json).

## 2026-12-15 06:12 CST · J05 Mac-04 Time Machine destination status

- Read `tmutil status` and `tmutil destinationinfo` on `unit-mac-04` over strict SSH. `tmutil` returned successfully; no backup is running and no Time Machine destination is configured.
- This matches the earlier instruction to defer Time Machine setup. No disk was erased/adopted, no destination was configured and no backup was started. Next gate is configuring/confirming the intended target on the Mac, then verifying a real backup and restore evidence. Evidence: [J05 Mac-04 Time Machine current status](../evidence/tracki-j05-mac04-timemachine-current-20261215T0612CST.json).

## 2026-12-15 06:14 CST · J03 Mac-04 runtime and authentication boundary

- Rechecked `unit-mac-04` over strict SSH without loading models. `/health` returned 200; unauthenticated `/v1/models` and `/api/status` returned 401. The settings projection (excluding auth fields) still contains only the internal model root, `model_fallback=false`, and no explicit `default_model`. The external Model volume is mounted, but not configured as a model root; `omlx-server` owns `127.0.0.1:8000`.
- Current loaded-model/catalog state is UNKNOWN because authenticated readback was not performed in this pass. This does not qualify external-volume loading, cold start, or missing-volume recovery. No model load, inference, config write, restart, or reboot occurred. Evidence: [J03 Mac-04 runtime/auth boundary](../evidence/tracki-j03-mac04-internal-runtime-auth-boundary-20261215T0614CST.json).

## 2026-12-15 06:16 CST · J05 Mac-04 TimeMachine volume visibility

- Read-only `diskutil info /Volumes/TimeMachine` reports the 1 TB APFS volume mounted at `/Volumes/TimeMachine`, UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`; device SMART status reports `Verified`. The prior `tmutil destinationinfo` read still reports no configured destination.
- The disk is visible; the remaining step is selecting/configuring this target in Time Machine and later verifying a completed backup plus an actual restore sample. SMART status alone is not a reliability or restore guarantee. No volume contents were read and no backup setting or data was changed. Evidence: [J05 Mac-04 volume visibility](../evidence/tracki-j05-mac04-timemachine-volume-live-20261215T0616CST.json).

## 2026-12-15 06:19 CST · J02 bot-02/03 worker queue counters and prior-evidence correction

- Re-read each worker's complete `/health` response over strict SSH. Both reported HTTP 200, matching worker identity, `running=0`, `queued=0`, and concurrency guard enabled with `max_concurrency=1` at 06:19:16 CST.
- Correction: the 06:00 receipt captured only selected identity fields, not the complete `/health` response. Its statement that task counters were not exposed was unsupported; this addendum supersedes that specific limitation without altering the historical receipt. The new counters establish a point-in-time empty in-memory queue only, not a maintenance window or owner approval. Both workers still run as root and retain the previously measured disabled systemd hardening flags. No task/config/service was changed. Evidence: [J02 current queue readback and correction](../evidence/tracki-j02-bot02-03-current-worker-queue-readback-20261215T0619CST.json).

## 2026-12-15 06:28 CST · J02 Worker live refresh and rebound-candidate review

- Corrected the earlier SSH invocation to the fleet-declared `root` account and connected from MBP over the registered Tailnet IPs. At 06:27:56 CST both bot-02 and bot-03 returned health HTTP 200 with matching identity, `running=0`, `queued=0`, concurrency guard enabled and `max_concurrency=1`; both `worker.service` units were active/running with `NRestarts=0`.
- Both deployed app files still have SHA-256 `4e6eea40…`. Each service still runs as root; `NoNewPrivileges`, `ProtectSystem`, `ProtectHome`, `PrivateTmp`, and `PrivateDevices` are disabled; `MemoryMax=4GiB`, `TasksMax=100`, `KillMode=control-group`.
- Read the rebound worktree's exact independent review. It reports no CRITICAL/HIGH/MEDIUM source findings and recommends APPROVE for isolated candidate source only; LOW notes cover deliberate untracked-test commit hygiene and the host-specific AF_UNIX denylist boundary. The worktree remains dirty/uncommitted. Review and candidate hashes are recorded in the companion evidence.
- No tests, task submissions, host/service/config/network changes, commit or deployment were performed. Empty queue is a point-in-time observation, not a maintenance window or service-owner approval. Production enablement still needs the named service owner, accepted no-inflight signal, one-node window, specific authorization, and independent stop/rollback. Evidence: [J02 live refresh and candidate review binding](../evidence/tracki-j02-bot02-03-worker-live-refresh-20261215T0627CST.json).

## 2026-12-15 06:31 CST · J01 natural health cycle continuity refresh

- Read Mac-03's existing job log and health snapshot over strict read-only SSH; no cycle was triggered. Five consecutive `service_health` jobs from 06:10 through 06:30 CST completed `status=ok`, `rc=0` on the declared five-minute schedule. At 06:31 CST the snapshot was 38.3 seconds old; all three registered endpoints reported PASS.
- This extends only the bounded natural-cycle evidence. It does not prove indefinite continuity, control-plane standby recovery, source listener-alert resolution, human-visible notification, failover, or Observatory consumption. The last direct source listener feed read remains 04:38 CST; current alert source state was not refreshed in this action. Evidence: [J01 natural cycle continuity refresh](../evidence/tracki-j01-network-health-cycle-continuity-20261215T0631CST.json).

## 2026-12-15 06:34 CST · J01 listener incident feed source refresh

- The MBP does not have the configured reader credential/config, so the official reader correctly refused there; no fallback was used. Re-ran the same verified read-only protocol on `unit-mac-03` using its existing `~/.config/fleet-ops/service-incidents.json`; `protocol.read_feed(_ssh_feed(...))` succeeded against the source. Did not call `accept_feed`, write the accepted checkpoint, apply notifications, or mutate the source.
- At 06:33:15 CST the source feed was fresh (updated 06:29:09 CST), high sequence 318, window 191–318. Latest listener events remain `infra-ops-01` seq 235 OPEN/LISTENER_REVIEW and `infra-net-01` seq 308 OPEN/LISTENER_REVIEW; there are no later listener events in the current window. This confirms the incidents remain open in the source event stream, but does not refresh the producer listener snapshot itself or identify the registration/service owner.
- Exact task/request-reference search found no matching owner ACK for the 04:38 route request. No manual clear or additional owner request was issued. Evidence: [J01 listener feed direct read](../evidence/tracki-j01-listener-feed-current-readonly-20261215T0633CST.json).

## 2026-12-15 10:18 CST · J01 natural 235H observer and role-summary cycle

- Read the active five-minute `work-agent-network-observer.timer` and its naturally produced state on `infra-ops-01`; did not invoke either oneshot service. The 10:18:08 CST probe used the Tailnet path and succeeded. `infra-net-01`'s sample reports synchronized clock, Nginx/Tailscale/CoreDNS units active, load 0.0, memory 8%, root 9%. The role-summary bridge published both nodes as `available`; `infra-ops-01` metrics were sampled at 10:17:10 CST.
- This verifies the current read-only collector and local summary projection are running as managed services with fresh evidence. The exact deployed source and state hashes are in [J01 natural observer and role summary](../evidence/tracki-j01-role-summary-natural-cycle-20261215T1018CST.json). It does not establish LAN fallback, WAN failover, business-level readiness, alert delivery, or World Observatory consumption. No production service, network, account, configuration, or data was changed.
- A local exact-string search of the Fleet Ops checkout found no direct reference to either role-summary/observer state path. Indirect/API consumption and other repositories remain unchecked, so consumer integration is still unproven.
- The existing `ops` account (uid/gid 1000, primary group `ops`) can directly read `/var/lib/work-agent-role-summary/status.json`; the snapshot published at 10:28:10 CST reports both roles `available`, with the Tailnet sample at 10:28:10 and the ops sample at 10:27:10. This verifies the current file-level read contract for that account, not integration by Fleet Ops or World Observatory.

## 2026-12-15 10:30 CST · J03 Mac-04 internal service and Model volume refresh

- Read `com.local.work-agent.studio-omlx-headless` in the system launchd domain; it is running with one active instance. Local `http://127.0.0.1:8000/health` returned 200. `/Volumes/Model` is mounted as a 2 TB APFS PCIe volume, UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`, SMART `Verified`.
- The non-sensitive `~/.omlx/settings.json` projection still points the managed oMLX catalog only at the internal work-agent model directory, with `model_fallback=false` and no explicit default. Separate processes referencing `/Volumes/Model` (oMLX server, autostart, LiteLLM gateway) were visible; their relationship to the managed catalog was not established. Do not treat the external disk as imported into the managed oMLX service. No authenticated model-status request was made and no service/model/volume setting changed. Evidence: [J03 Mac-04 runtime and volume refresh](../evidence/tracki-j03-mac04-runtime-and-model-volume-refresh-20261215T1030CST.json).

## 2026-12-15 10:39 CST · J01 listener source refresh and consumer path check

- Re-read the official service-alert feed on `unit-mac-03` through its configured reader and checksum-verified protocol, calling only `read_feed`. The 128-event window is seq 198–325, updated 10:34:09 CST; all five `LISTENER_REVIEW` events in the window are OPEN, with latest seq 308 for `infra-net-01` and seq 235 for `infra-ops-01`; no corresponding close event appears through seq 325. This remains feed evidence, not a refresh of either producer listener snapshot. No checkpoint, notification, or incident state was changed.
- The 10:38 natural 235H collector succeeded over Tailnet; role summary is current and readable by `ops`. `tailscale serve status --json` on `infra-ops-01` returned `{}`, so the file has no current Serve publication. Fleet Ops/Workspace source also has no direct exact-path reference in the prior search. A consumer route is therefore unproven, not assumed. Evidence: [J01 listener and consumer-path refresh](../evidence/tracki-j01-consumer-path-and-listener-feed-refresh-20261215T1039CST.json).
- The node's `tailscale services --help` returns `unknown subcommand: services`. Current official Tailscale documentation places Service definition/host approval in the admin console and requires a tag-based host and applicable access policy; therefore no local CLI shortcut was used. See [Tailscale Services](https://tailscale.com/docs/features/tailscale-services) and [Tailscale Serve CLI](https://tailscale.com/docs/reference/tailscale-cli/serve). No new Serve or Service advertisement was created.

## 2026-12-15 10:45 CST · J01 bounded Cockpit consumer source check

- Read the existing Cockpit eCOS API and UI source. `cockpit/src/cockpit/web/api_ecos.py` declares `protocols/port-registry.yaml` and the eCOS M0 snapshot as sources for `/api/ecos/status`; `/api/ecos/health` is a generic endpoint response. `cockpit-ui/src/views/governance/SystemAssuranceWorkbench.tsx` reads `/api/ecos/status`, `/api/ecos/health`, and `/api/omos/health`.
- The bounded search across `Workspace/projects/cockpit` and `Workspace/projects/cockpit-ui` found no direct 235H/Fleet Ops observer or role-summary consumer route. This does not establish absence in other repositories, indirect adapters, or deployed consumers. Evidence: [J01 source and consumer-path refresh](../evidence/tracki-j01-consumer-path-and-listener-feed-refresh-20261215T1039CST.json).
- The consumer integration remains unproven. No source, UI, production service, Tailnet publication, or configuration was changed.

## 2026-12-15 10:49 CST · J01 natural observer cycle confirmation

- A second live read after the 10:39 check confirms the five-minute timer remains active: last trigger 10:48:09 CST, next 10:53:00 CST. The oneshot completed `Result=success`, exit status 0; the timer is active while the oneshot is inactive after completion, as expected.
- The role summary published at 10:48:10 CST; `infra-ops-01` and `infra-net-01` both report `available`, and the network node sample used Tailnet. This confirms another natural cycle, not failover or business readiness. Evidence: [J01 natural observer cycle](../evidence/tracki-j01-network-observer-natural-cycle-20261215T1048CST.json).
- J01's remaining integration gap is a real consumer: the bounded Cockpit source check found only eCOS/OMO health APIs, while no approved Tailnet Serve/Service publication exists on `infra-ops-01`. No deployment or network change was performed.

## 2026-12-15 10:55 CST · J01/J03 current operational readback

- J01 natural observer advanced again: at 10:53:09 CST the timer-triggered service succeeded with exit 0; the timer remains active with next trigger 10:58:00. The 10:53:10 role summary reports `infra-ops-01` and `infra-net-01` available, with Tailnet sampling for the network node. No manual run or production change. Evidence: [J01 10:53 natural cycle](../evidence/tracki-j01-network-observer-natural-cycle-20261215T1053CST.json).
- J03 `unit-mac-04` readback at 10:54:46 CST: managed system LaunchDaemon `com.local.work-agent.studio-omlx-headless` running, active count 1; loopback health returned 200. `/Volumes/Model` remains mounted, external PCIe/APFS volume UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`, SMART `Verified`. No catalog read/model operation/configuration change. External import, cold-start ordering and missing-volume recovery remain unqualified and paused. Evidence: [J03 internal service and volume refresh](../evidence/tracki-j03-mac04-internal-service-and-model-volume-refresh-20261215T1054CST.json).

## 2026-12-15 11:01 CST · J01 10:58 natural cycle confirmation

- A strict known-host read via Tailnet IP `100.111.221.105` confirmed the observer timer active; last trigger `10:58:09 CST`, next `11:03:00 CST`. The timer-triggered observer returned success/exit 0, and the dependent role-summary service returned success/exit 0 at `10:58:10 CST`. The current host could not resolve the `infra-ops-01` SSH alias, so this read used the registered Tailnet IP; the role-summary payload was not read. No manual trigger, config/network change, or alert clearance.
- Evidence: [J01 10:58 natural cycle](../evidence/tracki-j01-network-observer-natural-cycle-20261215T1058CST.json).

## 2026-12-15 11:07 CST · J03 startup-order and mount-guard readback

- Strict SSH readback on `unit-mac-04`: the managed system oMLX LaunchDaemon is running (`RunAtLoad=true`, `KeepAlive.SuccessfulExit=false`) and loopback `/health` is healthy/200. Effective `model_dirs` and `model_dir` contain only `/Users/xiamingxing/.local/share/work-agent/models`; `model_fallback=false`. The external Model volume (UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`) is currently mounted and SMART `Verified`.
- Existing `com.work-agent.model-volume-mount` is a system LaunchDaemon with `RunAtLoad=true`, `StartInterval=60`; its installed helper hash is `de333746019ecf0e51fe56fe1513089fc53fe0282680e5c8438d707b84cce144`. The helper only attempts UUID-based mounting; it does not gate/order oMLX startup. Current internal-only configuration has no observed external-volume model-root dependency. Future external import still requires fail-closed readiness and boot-order handling. This read did not test catalog, inference, cold boot or missing-volume behavior.
- Evidence: [J03 startup and mount-guard readback](../evidence/tracki-j03-mac04-startup-and-model-volume-guard-live-readback-20261215T1106CST.json). No service/settings change or model operation was performed.

## 2026-12-15 11:09 CST · J01 11:08 natural cycle terminal readback

- The timer-triggered observer started at 11:08:09 CST and, on same-service re-read at 11:08:19, was inactive/dead with `Result=success`, exit 0; timer remained active with next trigger 11:13:00. The dependent role-summary service also completed with result success/exit 0 at 11:08:09. Payload was not read; this does not assert node role states or consumer acceptance. No manual trigger or configuration change.
- Evidence: [J01 11:08 natural cycle](../evidence/tracki-j01-network-observer-natural-cycle-20261215T1108CST.json).

## 2026-12-15 11:12 CST · J01 role-summary payload readback

- Read the publisher output `/var/lib/work-agent-role-summary/status.json` from infra-ops-01 (415 bytes; mtime 11:08:09.671 CST; schema 1; published 11:08:09). It reports `infra-ops-01=available` sampled 11:07:10 direct and `infra-net-01=available` sampled 11:08:09 over Tailnet. This is the actual summary payload, but does not prove a downstream Fleet Ops/Observatory consumer, notification, failover, or resolution of OPEN listener-review alerts. No config/network change.
- Evidence: [J01 role-summary payload](../evidence/tracki-j01-235h-role-summary-payload-readonly-20261215T1111CST.json).

## 2026-12-15 11:13 CST · J01 publisher-to-consumer and owner-ACK gap

- The actual 235H role-summary payload is readable on infra-ops-01, but bounded source search across Fleet Ops, Cockpit, and Cockpit UI found no direct reference to its publisher file/service. This is limited to those checked roots; it does not establish absence in other deployed consumers. The current B01/B03 owner request has no matching response in the checked collaboration mailbox; the prior Dec 10 AGY ACK predates and does not answer it. No consumer integration, Serve publication, resend, network/config change, or alert clearance.
- Evidence: [J01 publisher/consumer and owner-ACK gap](../evidence/tracki-j01-publisher-consumer-and-owner-ack-gap-20261215T1112CST.json).

## 2026-12-15 11:20 CST · J01 natural cycle and J03 current service reconciliation

- J01: At 11:19:58 CST, the five-minute observer timer remained active (last trigger 11:18:06, next 11:23:00); its prior invocation completed successfully with exit 0. The role-summary publisher reported `infra-ops-01=available` (sample 11:17:06) and `infra-net-01=available` via Tailnet (sample 11:18:07). This is publisher-side evidence only; Fleet Ops/World Observatory consumption, notification, failover, and alert clearance remain unproven.
- J03: On `unit-mac-04`, the managed oMLX LaunchDaemon is running as PID 83487 since Dec 12 23:22:48 CST; that same PID owns `127.0.0.1:8000`, health returned HTTP 200, and the no-mutation native preflight returned `STUDIO_LOCAL_OMLX_PREFLIGHT_OK`. Current settings still point only to the internal model directory with fallback disabled. The `launchd` run counter is 2171 and its last-exit-code field is 3; it is not the current process exit status. Historical stderr has 1,985 preflight-failure and 184 address-in-use lines and mtime 06:14 CST, but their timing/cause relationship to the long-running current PID is unresolved. No settings/service/volume change or model inference was performed; external Model import remains paused.
- Evidence: [J01/J03 continuation readback](../evidence/tracki-j01-j03-continuation-20261215T1119CST.json).

## 2026-12-15 11:34 CST · J01 HawkUI 真实消费链复核

- Mac-03 `/api/service-health` 返回 HTTP 200、正文 UNAVAILABLE；现役配置引用已不存在的收尾证书。用现役虚拟环境及现有持久状态 PEM 执行只读投影，TLS 叶证书指纹匹配，投影 FRESH，三登记端点 PASS，角色状态 FRESH。此前无直接引用的结论不能排除经 HawkUI 的间接消费。
- 当前 HawkUI 由 watchdog 启动，用户 cron 每两分钟运行；旧 GUI LaunchAgent 重启方案不适用。仅修改 `service_health.cert_path` 的预期配置摘要及回退见 [具体变更合同](../evidence/tracki-j01-hawkui-trust-proposal-20261215T113446CST.json)。证书轮换属主和生产变更授权仍待确认；本轮未改配置、重启或发布。

## 2026-12-15 11:43 CST · J03 内置模型物理文件核验

- Mac-04 认证原生状态返回 MiniCPM5 已加载、Qwen3 已发现且未加载。两模型的权重、配置与索引均在内置根目录所在设备，索引引用分片齐全。外盘已挂载且为独立设备。
- 未读取权重内容或触发推理。外盘导入、冷启动和缺盘恢复仍待独立授权与验收。证据 [tracki-j03-mac04-native-catalog-physical-files-20261215T114343CST.json](../evidence/tracki-j03-mac04-native-catalog-physical-files-20261215T114343CST.json)，SHA-256 `a969a7e19b25d8f109463a19cbf44a84016087c5ca2a9b50cecaeb9ee5598b35`。

## 2026-12-15 11:56 CST · J01 HawkUI 修复预检

- 单字段证书路径修复脚本已在 Mac-03 以默认只读模式通过预检。核对配置、服务源码、watchdog、cron、监听进程和 TLS 叶证书。未执行 `--apply`，未改生产配置或重启。
- 脚本 SHA-256 `429ad200194e77494c5fb552eacfcf03aa7855dc618f5ed8e99bed2c26dcd04e`，预检证据 [文件](../evidence/tracki-j01-hawkui-repair-preflight-20261215T115615CST.json)，SHA-256 `27a7752450223a9ccf3387720968eb98a7dbe8bde55a9c4585dcc795fabb0479`。实际回滚与重启尚未验证。
- 已向 B01/B03 投递具体属主及授权请求 `tracki-j01-hawkui-repair-preflight-20261215T115637CST-001.json`。等待实际回执；投递不代表批准。

## 2026-12-15 12:02 CST · J01 HawkUI 修复完成

- 创造者批准后，Mac-03 仅变更 `service_health.cert_path`，受控重启成功。备份权限 0600，原配置摘要匹配。
- 实际健康接口 FRESH，三个端点与源端一致。下一次自然采集周期的源端及界面时间戳同步前进，角色状态 FRESH。
- [运行证据](../evidence/tracki-j01-hawkui-repair-applied-20261215T120243CST.json)，SHA-256 `edd0b16f19df65873b281c6d24525ef05adf9bd6e6451501c2f1b96c307648f2`。未演练回滚，证书轮换属主仍待确认。已向 B01/B03 投递结果。

## 2026-12-15 12:30 CST · J01 自然周期恢复与链路波动

- 12:17 源端 infra-net-01 DNS/HTTPS 降级，HawkUI 如实呈现。12:22、12:27 两个自然周期恢复 PASS；mini、B、经 A 的源接口与 HawkUI 时间戳及三个端点状态一致。
- 手工探测期间家庭 mini 与 Mac-03 到 A:9443 出现连接超时，后续连接成功；根因 UNKNOWN，尚未证明链路长期稳定。未改网络或服务配置。
- 证据 [自然周期复核](../evidence/tracki-j01-postrepair-natural-cycles-20261215T1230CST.json)，SHA-256 `c1239644dc1a7235f87e2445460349beb93663849a7b1721eb22c28e2fcff9c2`。证书轮换属主与独立回滚演练仍未确认。

## 2026-12-15 · J03 挂载保护替代候选已复核

- 原 v4 工作树缺失且无法恢复精确字节。已在持久隔离工作区建立替代候选，保留原评审历史。新版独立复核 CLEAR，修复 root 用户目录竞态、系统 ACL 风险与 PID 自动回收风险。
- Python 3.9/3.13 各 21 项通过，脚本、plist 和清单检查通过。Mac-04 只读执行目标前置检查分支通过；未安装、重载或导入外盘。
- [候选及验收证据](../evidence/tracki-j03-startup-guard-replacement-20261215T1250CST.json)，SHA-256 `26456c82b92d464609e59aed6b346d69e2853612b2a8a8e6fe129e91fb2b748a`。包 `j03-startup-guard-4e09f6dc7bf4.tar.gz` SHA-256 `e3079a4e71f7606c9d9f6e2916e7dee04195a5aa5743bb5d6486891a20d90cb0`。
- 现场安装将重启外盘 autostart/gateway/resident 与挂载作业，需服务属主明确批准维护窗口和独立恢复入口。内置 oMLX 不在变更范围。冷启动、缺盘及回退验收仍需另行安排。

## 2026-12-15 · J02 W1 隔离候选 v8 与准入边界

- v8 冻结包位于 `~/.local/state/work-agent/closeouts/20261215-j02-w1-replacement-v8/j02-w1-replacement-v8.tar`，SHA-256 `e82d6b5ba2ab82c25e2522c47064edc69f3048a00cfb8695974f3a85a4e58cc5`。工作树基线 `770ae48c88f6f478deb5790b7f31436e5c51631d`，仅工作流、worker 与隔离测试三文件。
- 本机 Python 3.9/3.13 定向测试通过，Linux 集成测试在 macOS 跳过。临时 Fedora VM 的 SELinux Enforcing 下 29 通过、1 失败，内层 systemd-run 连接重置。仅在该临时 VM 切换 Permissive 后 30/30 通过；随后读回 Enforcing，临时根目录数量 0，探针服务 inactive。
- [边界原始日志](../evidence/tracki-j02-w1-v8-boundary-journal-20261215.jsonl) SHA-256 `7bd92e918c3ca22ddad9222eaeb47f558a1e74600918dcf166bd871b3f17410a`，探针 UID 61677、NoNewPrivs 1、有效及边界 capabilities 均为 0、Seccomp 2。[读回](../evidence/tracki-j02-w1-v8-boundary-readback-20261215.json) SHA-256 `e897bba8a37fe57d9ef1b4bacaf502be05e6d765685260985ea0ebfd7d3d17c9`。
- 生产准入仍 BLOCK。unit-bot-02 仅只读确认 Debian 13 / systemd 257，尚未在目标执行。需属主批准隔离的临时目标验证，限定自身临时目录及 transient unit，验证停止及清理；不改现役 worker、网络或凭据。独立评审见 `../evidence/j02-w1-replacement-code-review.md`。

- 运行后 guest 三文件 SHA 与冻结归档一致，见 [运行后源文件读回](../evidence/tracki-j02-w1-v8-postrun-source-20261215.json)，SHA-256 `49a7842b33b1ce13c8b7481ecffba8eaac3925ca21a236b35907d9411ff5c44a`。执行时摘要未采集。独立复核仍为 BLOCK / REQUEST_CHANGES。
- 已向 B01/B03 投递 `tracki-j02-w1-v8-qualification-20261215T144956+0800-001`，等待目标验证授权。自建隔离 VM `work-agent-j02-probe-20261215` 已停止，保留以供复核；未删除其磁盘。

## 2026-12-15 · J02 W1 v10 隔离资格与 J05 PBS 清单回传

- v8 的 Debian 257 失败源于未识别 systemd 的 `/run/systemd/incoming`。v9 错将目录权限写成 0700，实测为 0600。保留两版失败日志，v10 仅修正权限并增加拒绝 0700/0755 的负控。
- [v10 资格回执](../evidence/tracki-j02-w1-v10-qualification-20261215.json)记录独立 Debian 13 arm64、systemd 257.13 的 31/31 通过、前后摘要一致、临时 unit 和根目录均为零。源码独立复核 CLEAR。Fedora 45 Enforcing 的嵌套 systemd-run 仍失败，生产 x86_64 未执行，正式准入 BLOCK。两台自建测试 VM 已停止，磁盘保留。
- v10 归档 SHA-256 `219ab14249cfdaaf488f54d0632d0429127347dd0269042b1385d38eb06aeab9`。生产临时目标验证仍需具体授权及独立恢复路径；不改现役 worker、权限或网络。
- 按 Track-A 指定范围执行一次 [PBS Gen2 快照清单](../evidence/tracki-j05-pbs-gen2-snapshot-manifest-20261215.json)，[版本补充](../evidence/tracki-j05-pbs-gen2-snapshot-manifest-version-20261215.json)确认客户端 4.2.0。5 个归档条目，无校验和字段。未读来宾载荷、未操作 VM99110、未恢复或清理。J05 应用基线与授权门仍 BLOCKED。
- 两项结果已回传现有 B01/B03 邮箱及对应 Track-A。投递不构成正式采纳。

## 2026-12-16T15:10:38.923472+08:00 · J03/J05 接续

- 04 root 受限导出已安装，固定请求成功，空请求及其他请求拒绝。M6 发布切换通过，真实单次恢复验证 4 项；04:05 自然周期待验。回退事务保留。见 [部署回执](../evidence/tracki-j05-role-activation-20261216.json)。
- 04 的 Model UUID 挂载且内置 oMLX healthy，外盘导入仍暂停。TimeMachine 卷已挂载、SMART Verified，系统无配置目标且无备份运行。遵守此前仅接盘的决定。见 [只读回执](../evidence/tracki-j05-mac04-tm-live-20261216.json)。
- 已投递 B01/B03 状态及 J03 既有维护窗口决策关联请求。投递不代表 ACK 或新授权。

## 2026-12-16T15:30:43.277445+08:00 · J05 双节点与 F4 只读续接

- M6 现役新发布对 03 的单次真实备份及恢复通过，3 项工件；04 为 4 项。自然 04:05 周期待验。见 [03 回执](../evidence/tracki-j05-m6-mac03-bounded-restore-20261216.json)。
- F4 按请求只读连接成功，但部署 manifest 与指定摘要、部署 HEAD 和缓存 origin/main 均不一致。权威版本 UNKNOWN，停止比较，未恢复或写入现场。见 [回执](../evidence/tracki-f4-mac03-manifest-unknown-20261216.json)。
- PROTO-1 原候选邮件格式更正、预检及回传已完成。原件保留。


## 2026-12-16 · J01 真实状态投影核验

- 现役 HawkUI 源端三个网络端点通过；既有观察台集成树的统一评估器对同一响应给出 ANOMALY/FRESH，保留影子覆盖 0/5 配对及两项未关闭服务事件。源端观测时间不由请求时间替代。见 [现场证据](../evidence/tracki-j01-live-projection-20261216T081303Z.json)。
- 独立复核发现新建的简化候选缺少既有统一评估器的嵌套覆盖处理，暂不采纳。既有评估器对空端点的 EMPTY/UNKNOWN 区分仍需属主处理。未合并、部署或更改现役服务。
- 已通过协议预检并投递 B01、抄送 B03，消息 tracki-j01-live-projection-20261216T081303Z-001。投递不代表采纳或授权。

## 2026-12-16 · J03 常驻加载检查修复接续

- 将既有修复移植到 Fleet Ops 当前基线 `0a615fbec43e4bb345e2413cdd083f8b7f593a6c` 的独立工作树，仅涉及 `run-resident.sh` 和对应测试。原函数因续行后的注释导致退出 127；修复后空及非空预算参数测试通过。
- 独立复核 CLEAR，Shell 语法、定向测试和 diff 检查通过。两文件补丁对当前本地基线 `git apply --check` 通过。见 [回执](../evidence/tracki-j03-resident-loadcheck-current-20261216.json)及[补丁](../artifacts/tracki-j03-resident-loadcheck-0a615fb-20261216.patch)。
- 已通过协议预检，向 B03 抄送 B01 提交属主采纳裁决请求，消息 `tracki-j03-resident-loadcheck-current-20261216-001`。未提交、部署、重启或加载模型。生产实施仍需单独批准及恢复窗口。

## 2026-12-16 · J01 源绑定冲突定位

- 现场只读核验发现：B 的发布器使用配置中的 hub `unit-mac-03`，自然同步成功且样本新鲜；影子比较器仍硬要求 `control-01`，因此拒绝输入。M6 当前作为非 hub 执行心跳，其本地状态仍是 12 月 14 日的 unit-mac-03 采集结果。
- [源绑定证据](../evidence/tracki-j01-shadow-source-binding-20261216T113604Z.json)。已通过协议预检并向 B01、B03 投递 `tracki-j01-shadow-source-binding-20261216T113916Z-001`，请求沿原合同裁定独立 M6 采样与现 hub 基线的选择。投递不代表采纳。
- 未修改源身份、比较器或生产服务。独立性合同未裁定前不放宽配对条件。

## 2026-12-16 · J05 计划任务登录域核验

- M6 的 `com.work-agent.mac-role-config-backup` 已加载到 GUI 域，计划 04:05；系统域同名任务未加载，用户 crontab 无匹配条目。现役 plist 引用已验证发布版本。
- GUI 任务运行计数为 0，尚无自然执行回执。独立的其他兜底入口未核验，免登录运行未获证明。见 [运行域证据](../evidence/tracki-j05-launch-domain-20261216T120444Z.json)。
- 已按协议预检并投递 B03、抄送 B01，消息 `tracki-j05-launch-domain-20261216T121217Z-001`。请求沿原合同确认免登录要求。未退出登录、重启或改变调度。

## 2026-12-16 · J03 真实预算 CLI 合同补验

- 使用隔离临时配置运行仓内真实 `omlx_loadplan.py`，通过原版与修复版 shell 函数对照。原版退出 127，修复版默认预算放行，低预算与未知 key 均拒绝。
- [补验回执](../evidence/tracki-j03-real-cli-contract-20261216T122413Z.json)已通过协议预检并回传 B03，抄送 B01。未启动模型，目标机 oMLX 解释器和生产运行仍未验证。

## 2026-12-16 · J03 目标部署前核验

- 04 的现役 `run-resident.sh` 与补丁父版本 SHA-256 一致，实际 `omlx_loadplan.py` 与仓内一致，Model UUID 匹配。常驻服务运行中，最近退出码记录为 1。近期日志末段未发现目标 shell 错误，影响范围仍未知。
- 现役常驻配置为 coding、reasoning，声明权重合计 32 GB。重启守护可能加载或回收模型，须先核验在途任务、预算和恢复窗口。
- [预检证据](../evidence/tracki-j03-target-deploy-preflight-20261216T124337Z.json)已通过协议预检并投递 B03、抄送 B01，消息 `tracki-j03-target-deploy-preflight-20261216T124503Z-001`。未变更目标文件或重启。

## 2026-12-16 · J03 目标解释器合同补验

- 04 的 oMLX Python 3.11.10 使用现役预算 CLI、隔离临时模型配置验证：原函数退出 127，修复版默认预算放行，低预算及未知 key 拒绝。临时目录已清理。
- [目标回执](../evidence/tracki-j03-target-cli-contract-20261216T130040Z.json)。未加载模型、重启或更改生产；生产采纳和维护窗口仍待批准。

## 2026-12-16 · M01-B 权重结构补验

- Mac-01 只读检查 14 个模型目录。12 个有顶层 safetensors 索引，10 个索引与权重头一致，2 个不一致。Qwen3-VL-8B-Instruct-MLX-4bit 和 Qwen3-Embedding-8B-mxfp8 的索引引用 4 个不存在的分片，实际各有 2 个分片，索引与权重张量名无交集。源机索引摘要与目标相同，异常已存在于源端。
- 传输 SHA-256 一致不证明模型可加载。另 2 个模型无顶层索引，运行兼容性未验证。未修改模型、服务或配置。
- 证据：genesis-collaboration/evidence/mac01-model-deploy-m01b-20261216/index-structure-20261216T152639Z.json。已向 B03 抄送 B01 和原派工方回传 tracki-mac01-index-structure-20261216T152639Z，请模型库属主裁定匹配制品。目录切换及逐模型加载仍待授权与实际验证。

## 2026-12-16 · M01-B 索引候选

- 公开仓主版本及本地权重分片的摘要一致。两模型的公开索引仍引用不存在的四分片。Qwen3-VL 前一完整版本的索引摘要也相同。
- 在 .omo/artifacts/tracki-mac01-index-candidate-20261216T153811Z 生成两份独立索引候选。独立复核确认张量名、分片映射、total_size 及摘要一致。分别为 1258 和 651 个张量。
- 仅验证权重头结构，模型加载及推理未验证。源和目标模型、服务配置均未修改。已通过协议投递 tracki-mac01-index-candidate-20261216T154232Z，待属主决定目标索引替换及 LM Studio 目录切换。


## 2026-12-17 · 接班入口

本轮精简交接见 [Track-I 基础设施交接](2026-12-17-track-i-infrastructure-handoff.md)。自然周期失败及待裁决事项以该交接和关联证据为准。
