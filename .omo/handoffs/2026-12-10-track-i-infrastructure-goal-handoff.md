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

恢复 goal 前不要继续工程执行。恢复时先刷新所有实时状态和授权；本文的设备事实是 2026-12-10 定点观察，可能已经过期。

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
