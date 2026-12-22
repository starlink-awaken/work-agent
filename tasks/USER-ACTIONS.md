# 人工输入、运维待办与筹备边界

> **活跃入口声明（2026-12-09）**：当前活跃执行以 [START_HERE.md](../docs/START_HERE.md) 头部最新时间戳条目与本文正文 P0/P1/P2 实时表为准（J01–J06 轨道与 FLEET-HUBS 现场验收体系）。旧计划入口已标 SUPERSEDED（`docs/ITERATION_PLAN.md` 等，见 2026-12-09 治理波次冻结登记）。

**来源时间（历史声明，截至）：** 主线运维与家庭盘点截至 2026-10-20；Studio/舰队筹备回执见下方原文档。2026-10-21 仅作仓库合流，未复测现场。完成勾选只覆盖对应证据，不等于后续网络、认证或部署变更授权。

## 2026-12-07 Track-I P0.4+ 原生任务治理交接

AGY 已 ACK Track-I 的 J01–J06 责任边界，并将交接转给 Track-A 处理原生 OMO Task/Grant/Claim。AGY 在 00:16 CST 的只读读回中确认 J01–J06 当前活动 Claim/Grant 为 0；该 ACK 不是任务准入或生产操作授权。现有关联任务仅为：J01 `TASK-3F57B20A` / `TASK-0447BAE6`（观察台候选）、J02 `TASK-A66153C7`（mini-home-01 合成隔离验证，`NOT_VERIFIED_BLOCKED`）、J04 `KOS-Q-GROWTH-ROLLING`（不含 Genesis 域写入）、J05 `TASK-FF108266`（合成 M6 隔离恢复）；J03、专用记忆卷/Genesis KOS 域、PBS 实际验证与恢复、LIFE-01 尚无对应原生任务。所有列出的任务都没有 owner assignment/claim/run。后续由 Track-A 在原生权威中裁定任务与授权；Track-I 不另建任务账、不据协作 ACK 执行生产变更。

证据：Genesis 协作交接 [Track-I J01–J06 HANDOFF](../../../Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/codex-to-agy/track-i-p04-unified-j01-j06-handoff-20261207T0011CST-011.json)，以及 [AGY ACK 与原生任务读回](../../../Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/agy-to-codex/agy-ack-track-i-p04-unified-j01-j06-handoff-20261207T0016CST-030.json)。

## 📋 2026-12-06 后续现场 TODO

| **P1** | 撤销已在聊天中暴露的 Tailscale API key 并核对单机 SSH 策略 | 2026-12-10 06:04 CST：已获准的精确规则 `100.85.78.34 → 100.93.88.38 tcp:22` 有 API 读回证据；06:00 左右从 unit-mac-01 实测 Tailscale ping 与公钥 SSH 均通过。此前回执只证明交易用临时凭据已撤销；聊天中粘贴的 API key 是另一项凭据，其撤销状态仍未核实，本轮未再次使用或记录该值。 | 在 Tailscale 管理台 Keys → API access tokens 中按创建时间/用途定位聊天中暴露的那把 key 并撤销；不要把 key 再发到聊天。然后在 Access controls 核对精确规则仍为 `100.85.78.34 → 100.93.88.38 tcp:22`，保留策略读回回执。 |

| **P1** | 为关键节点建立真实独立管理链路与网络接管演练 | 2026-12-06 18:40 CST 严格 SSH 现读确认 A/B `tailscaled` 与 CoreDNS 均 active，但两机默认路由都经 `enp171s0 → 192.168.77.1`，`enp170s0` 为 NO-CARRIER、Wi‑Fi DOWN；A 通用 Nginx inactive、B active。当前 A/B、Bot 的 Tailscale 管理路径仍共用单位有线网关/站点上游；DNS/HTTPS 手动健康 PASS 只代表当下服务响应。第二网卡或 Wi‑Fi 未关联独立上游前不算冗余。2026-12-08 网络健康集成已进入 Fleet Ops `unit-mac-03` 正式周期：部署后自然采样发布 `state.json`，网络事件采样 `infra-net-01`、`infra-ops-01` 的 CoreDNS 与 ops HTTPS 均 PASS，0 个新/刷新事件、7 个已解决事件、0 个 UNKNOWN；见 `.omo/evidence/network-health-option2-deploy-cleanup-20261208T1558CST.json`。2026-12-08 17:38 CST 再次从 MBP核对 unit-mac-03 自然周期：36 台资产的 state.json 已更新，采集结果 `up=27/down=5/skipped=3`（DOWN：`infer-01`、`embp2014`、`285h-02`、`bwg2`、`compute-i9-01`）；CoreDNS 两端及 `infra-net-01` ops HTTPS 三项探针均 PASS，当前活动服务生命周期 3 项。维护检查仍为 `PASS=0/PENDING=23/BLOCKED=14`、inventory OK、snapshot FRESH；2026-12-09 01:49 CST 定点复核：从 M4 对 285h-02（.34 LAN / 100.110.196.119 Tailnet）和 compute-i9-01（.215 LAN / 100.99.19.109 Tailnet）的 SSH/22 四项均超时；本机 Tailnet 视图也将两个 peer 标为 offline。是否为预期关机仍未知；本轮未发送 WOL、未下电/上电、未改配置。 | 维护窗逐台记录网卡 MAC、交换机端口、上游和供电故障域；先选非关键节点验证独立 CPE/热点链路。分别演练拔主链路、管理 SSH/Tailscale 恢复、主链路恢复、重启及回切；再做 A/B DNS 服务切换与业务客户端 TLS/健康验证。全程保留现役入口和物理控制台，禁止把同一路由器的不同 LAN 口或静态双 DNS 记录计为 HA。周期服务已经由 M4 owner 部署；外部上游/WAN、真实链路接管和回切仍须维护窗、现场恢复路径与独立验收。  2026-12-06 23:53 CST：A/B 网络中枢实时复核确认两台 DNS 通过 Tailnet UDP/TCP 均返回权威 NOERROR，但 `ops.remote.svc.unit.internal` 均只解析到 B `100.127.82.84`；B 正确 SNI `/healthz` HTTP 200（本次 `-k` 仅作存活探测，不证明证书信任）。A/B 默认路由仍共用 `192.168.77.1`，每台只有 `enp171s0` 有 carrier，`enp170s0` 无 carrier、`wlo1` down。结论：解析器有双点，业务后端与站点上游仍单点；无故障切换演练。详见 `genesis-collaboration/evidence/track-i-network-hub-current-readback-20261206T235300CST.json`。|
| **P1** | 完善 PVE 追加副本的完整性审计与恢复覆盖 | `sync-backups.sh` 已避免源端轮转删除 MBP 历史副本，但 `rsync --ignore-existing` 会跳过同名本地文件，即使此前已损坏；监控的新鲜度判据不核对哈希，也不证明还原成功。2026-12-05 的哈希对照只是当日样本。 | 在不覆盖/删除现有归档的前提下，建立只读源/目标清单与 SHA-256 差异报告；对损坏或缺失件先复制到隔离候选目录再比对，不自动替换归档。2026-12-09 14:20 CST 经批准从 `bot-05-pbs` 的 VM101 快照 `2026-12-08T17:30:02Z` 恢复到 VMID 99110 / `vm-fast`，移除克隆网卡并保持关机；14:23 CST 经独立批准完成一次隔离启动，QEMU Guest Agent 返回 Debian 13 / x86_64，之后已关机。只读复核确认 VM 99110 `stopped`、无网络接口、`onboot=0`，源 VM101 仍运行。 2026-12-09 15:31 CST 再次从 MBP 经 pinned strict SSH 只读确认 VM 99110 仍 `stopped`、无 `net*` 配置、`onboot=0`，VM101 仍运行；记录见 `.omo/evidence/tracki-j05-vm99110-final-state-readback-20261209T1531CST.json`。未重启、未改配置。该时点证据证明恢复副本可启动；此后 DEC-20261209-09 已授权一次隔离网络条件下的应用验证及精确克隆清理，应用级验证通过且克隆已删除（见下方“2026-12-09 Track-I J05 应用恢复交付”）。PBS 源快照删除仍受当前 ACL 阻止。2026-12-09 14:49 CST 逐个重算 PVE 与 MBP 按归档文件名共有的 18 个 PVE vzdump 压缩归档 SHA-256，18/18 MATCH、0 mismatch；MBP 另保留 10 个源端已轮转的历史 VM 备份。旧版审计器按本地 mtime 抽 18 个时曾混入 6 个本地独有文件并返回 `unjudgeable`，原回执保留。2026-12-09 15:01 CST 已修复本地审计器：哈希样本只从两端共有文件名中选择；没有共有样本时明确返回 `unjudgeable`。本轮实测 `python3 scripts/project_check.py` PASS（61 个候选任务、DAG、来源、文档、shell 语法），`python3 -B -m unittest tests.test_pve_backup_integrity_audit` 22/22 通过，指定差异 `git diff --check` PASS；独立只读复审 `CLEAR / APPROVE`。证据 `.omo/evidence/tracki-j05-pve-backup-audit-candidate-verification-20261209T172650CST.json`。MBP 只读实跑历史回执：本地归档 28、源端 18、共有样本池 18、仅本地保留 10，18/18 SHA-256 MATCH，`verdict=green`。证据 `.omo/evidence/tracki-j05-pve-common-archive-audit-live-20261209T1501CST.json`；历史共有归档逐项回执见下列文件。未部署服务或改动备份源数据。见 `.omo/evidence/tracki-j05-pve-common-archive-sha256-all18-20261209T1449CST.json` 与 `.omo/evidence/tracki-j05-pve-mbp-crosscopy-sha256-sample18-20261209T1448CST.json`。旧名时间标签有误，原始回执保留；原始核验仍不证明独立故障域；应用级恢复验证与克隆清理完成，但 PBS 源快照精确删除因权限仍阻塞。第三个独立故障域副本仍待选址与验收。 |

| **P1** | 验收 MBP 网络巡检与任务派工的凭据/恢复标记修正 | 已将 worker token 认证头改为经标准输入传给 curl，避免出现在进程参数；巡检不再自动伪造恢复演练日期，缺标记会明确告警。2026-12-06 17:22 CST 实跑 `scripts/um870_monitor.sh --pve-auto-only` 返回 `PVE_ONLY_OK ... transport=tailnet`，证明从 MBP 到 PVE 的当前自动路径可经 Tailnet 完成只读 API 核查。 | 仍需做 shell 语法和离线检查；在维护窗口运行完整巡检并核对日志/告警；审阅后再验收 `daily_jobs.sh`，不制造真实工单。恢复演练标记仅在取得对应演练回执后更新，不能据旧日期推定成功。 |
| **P1** | 将网络中枢 A/B/DNS/HTTPS 健康纳入 Fleet Ops 唯一正式周期与告警 | 2026-12-06 17:37 CST 曾核实旧周期没有 `service_health.py` 调用；21:04 CST 从权威 M4 重读后确认现役周期使用 `unit_endpoint_health.py` 与 endpoint capsule，手动 DNS/HTTPS 仍未入通用服务健康周期。随后在独立 worktree `codex/network-health-cycle-20261206` 基于 `5e3995d088dabbe2995ad4f4f2b5b25f86c6d0a9` 完成网络健康 monitor/cycle 候选与证书信任目录修订；该候选保持原样。另建隔离集成 worktree `codex/network-health-cycle-integrated-20261206`，从当前权威 M4 `f6a1ca53dccada4ad301e91ce868d6055a9a1e7e` 重新应用候选。独立复审曾发现并要求修复首次状态目录权限与坏 pending receipt 卡死；现已改写到新建私有 `0700` 子目录，坏 JSON/坏结构回执原件改名隔离并继续新采样，同时加固 reconcile 对坏 endpoint 行的处理。最终独立复审 `CLEAR / APPROVE`，仅留 cycle shell 格式断言偏脆弱的非阻断观察。真实 `python -I` CLI 回归与定向合同测试 15/15 通过；`make check` 通过；全仓 `unittest discover` 709 项通过、1 项跳过；Shell 语法、Python 编译、`git diff --check` 通过。M4 现役手动健康最近已读 3/3 PASS，但这不是周期采样/切换验收。候选仍仅在隔离 worktree，未提交、合并或部署；生产 cycle、launchd、状态、告警未改。AGY 的既有诊断确认 Observatory V0.2 消费 `age_s/ts/generated_at/stale` 与 600s 判据，而上游提供 `age_seconds/observed_at/state` 与 300s 周期，并漏判嵌套退化；只接入新健康采样不会自动修复该消费者，必须分别验收。
| 新集成候选的本地实现与独立审查已完成；下一步需 Fleet Ops 实际 owner 在现役 M4 checkout 中按具体授权重放/部署。随后验证自然周期、告警去重/恢复、通知失败可见、回滚及重启恢复，并由 AGY/Track-A 处置 V0.2 消费合同不匹配和 `UNKNOWN` 投影。当前尚无正式部署或生产监控验收。网络性能与真实物理 failover 需另做具备独立恢复路径的维护窗演练；不得据代码测试宣称网络冗余已生效。2026-12-08 14:09 CST 严格 HostKey 只读验收显示这一历史部署结论已有实际变化：M4 权威 Fleet Ops HEAD=`f66459e`（提交主题为网络健康周期集成，精确四文件为 `tools/cycle.sh`、`tools/service_health.py`、`tools/service_health_monitor.py`、`tests/test_service_health_monitor.py`）；现役 `com.fleetops.cycle` 标签已加载，StartInterval=300 秒。周期 hook 限定 `unit-mac-03` 为唯一采样写者；本轮自然回执 `service-health.json` 的观察时间为 14:06:16 CST、核读时年龄约 193 秒，三个中枢端点均 `PASS`，reconcile=`complete`，jobs 记录含连续 `service_health=ok`。这证明 J01 四文件集成已进入实际受管周期，而非仅隔离候选；未手动触发采样、未写状态/告警。告警去重/恢复、通知失败、回滚/重启恢复、真实网络切换及 Observatory 消费合同仍未在本轮验证，不能标记为完整生产验收。证据：`.omo/evidence/agy-standin-tracki-j01-m4-natural-cycle-readback-20261208T1409CST.json`。

| 优先 | 事项 | 现场动作与关键参数 | 完成后回写 / 后续 |
|---|---|---|---|
| **P1** | **unit-mac-03 Tailscale LaunchDaemon 恢复** | ✅ 2026-12-08 15:48 CST 用户经 unit-mac-01 交互 SSH 执行原 plist bootstrap；严格 SSH 新会话现读 `system/com.tailscale.tailscaled state=running`、PID `11029`，Tailscale `BackendState=Running`、`Self.Online=true`、MagicDNS 为 `unit-mac-03.starling-lungfish.ts.net`。当前 plist SHA-256 与原备份一致（`0c5a05fe20b6e73d750f8e1ec53f234e0248128b6cd8d7008babb1aa7c001835`），`plutil -lint` 通过；原代理配置仍在，NO_PROXY 绕过候选未应用。 | 恢复后再以严格 SSH 连续复核成功；2026-12-08 16:05 CST 从 MBP 访问 MagicDNS/Tailnet SSH 成功，节点报告 `BackendState=Running`、`Online=true`；`tailscale ping --c=1` 返回 `pong ... via DERP(bjc)`，证明 DERP 中继路径可用，但从 MBP 尚未建立直连路径。unit-mac-01 可直接经 LAN Tailscale 路径到该节点。2026-12-08 16:31 CST 后续现场回执：用户从 unit-mac-01 的 LAN SSH 执行原 plist `launchctl bootstrap system` 成功；本轮新建 `ssh unit-mac-03` 再次确认系统 LaunchDaemon running、`BackendState=Running`、`Online=true`，并在该机只读运行维护检查，回报 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、inventory 和 snapshot 均 OK/FRESH。从 unit-mac-03 只读探测 `.10:17890` TCP、经代理与直连访问 `controlplane.tailscale.com` 均成功（HTTP 302）。首次短暂连接超时后路径恢复，需把“服务进程运行”与“外部管理路径可用”分别检查。当时将 launchd bootout 后立即 bootstrap 的竞态列为可能原因，但未独立证实；原始 plist 与配置保持，NO_PROXY 绕过候选未应用。保留失败脚本与原备份，不再原样重试；若后续仍需改代理，先等旧 job 完全退出再 bootstrap，并验证控制面、DERP/SSH 后才结束维护。2026-12-08 17:23 CST 最新交叉核验：MBP 经 `ssh unit-mac-03` 成功，显式指向 plist 的 socket `/var/run/tailscale.brew.sock` 后 CLI 读到 `BackendState=Running`、`Self.Online=true`、Tail IP `100.93.88.38`；不带 `--socket` 的 CLI 会错误寻找 `/var/run/tailscaled.socket` 并报不存在，今后探针须读 plist 声明的 socket。当前 plist `plutil -lint` 通过、root:wheel 0644、`RunAtLoad=true`、`KeepAlive=true`。 2026-12-08 17:58 CST：代理绕过脚本的本次 bootstrap 再次返回 `Input/output error`，脚本恢复原 plist；用户随后经 unit-mac-01 LAN 手动 bootstrap 原 plist，`launchctl print` 显示 LaunchDaemon `running`、PID `11029`。本轮从 MBP 只读复核 `plutil -lint` 通过、Tailscale `BackendState=Running`、Tail IP `100.93.88.38`；MBP 到该 IP 的 TCP/22 成功，unit-mac-01 的 `tailscale ping` 经 `DERP(bjc)` 成功，但 unit-mac-01 到该 IP 的 TCP/22 超时。故 Tailnet 控制面/中继恢复，SSH 可达性依来源路径不同；本次 EIO 根因仍未查明，冷启动持久性及直连链路未验。 2026-12-08 18:20 CST：使用 unit-ops-01 的受限只读观察凭据经官方 API 复核现行 ACL，ETag `7e1274809124f55a87415abbf0295bf04aba14e4e9ffd84c460273c02789b111`、25 grants；当前 `unit-mac-01` 仅 `tag:inference`，`unit-mac-03` 为 `tag:hub`+`tag:inference`。匹配规则仅含 `tag:hub→{tag:ops,tag:net,tag:hv,tag:inference,tag:storage,tag:worker}:tcp:22` 与 `tag:hub→tag:hub:tcp:22`（另有 autogroup:admin 通配规则）；没有 inference→hub SSH 授权。因此 unit-mac-01 的 Tailnet TCP/22 超时是现行 ACL 的预期拒绝，不是 mac03 daemon 故障；LAN SSH 成功。未改 ACL。 | 2026-12-09 16:41 CST MBP 严格 SSH 新读：LaunchDaemon 仍 running，显式使用 plist socket `/var/run/tailscale.brew.sock` 得 `BackendState=Running`、`Self.Online=true`、IPv4 `100.93.88.38`；不带 `--socket` 的 CLI 会错误寻找 `/var/run/tailscaled.socket` 并报不存在。MagicDNS SSH 成功。结论：管理链在线；CLI 默认 socket 不匹配是本地读法问题，未改服务/配置/ACL。证据 `.omo/evidence/tracki-unit-mac03-tailscale-live-20261209T1641CST.json`。
| **P1** | 审计 Tailnet 身份组、设备标签与访问矩阵，再决定最小权限改造 | 2026-12-06 22:56 CST 经 `unit-ops-01` 严格主机密钥 Tailnet 路径刷新：27/27 设备授权、24 台带标签；策略 25 Grants、0 自定义人员组、10 个 tagOwner，Services=0。没有完整 `* -> *` 规则，但存在 1 条 `autogroup` 来源、目标 `*`、协议 `any` 的宽目标规则。设备记录只报一个 user 标识，不能代替人员名册；观察凭据缺 `users:read`，Users API 返回 404。与 12-02 前像相比 policy 字段和设备角色均漂移，旧候选未重放/验证；未改策略。 23:05 CST 通过 MagicDNS+严格 HostKey 连接 unit-mac-04 成功；同时发现 Fleet Ops 生成 SSH 配置和 inventory 仍登记其 Tailnet IP `100.73.85.45`，实时 Tailscale/MagicDNS 为 `100.106.3.109`，显式 MagicDNS SSH 入口可用。Fleet Ops checkout 脏且落后 71 个提交，未在此树修正/生成。 | 先由有权管理员通过 Tailscale Users 管理面核对人员、Owner、共享成员和第二恢复责任人；再逐条映射人员/设备标签/Grants/端口与服务 Owner，并解释或替换宽目标规则。之后基于最新 ETag 设计、原生 validate 与回退候选，完成 allow/deny/revoke 与恢复演练。人员和 break-glass 映射完成前不改 Grant、不建组/改 tag、不发布 Service；Apps Connector 仅在确认具体 SaaS/FQDN 路由需求后评估；由 Fleet Ops owner 在当前权威、干净 checkout 修复稳定地址发现/SSH alias 生成，并在 DNS 名称解析、HostKey 校验与跨网络恢复验证通过后更新投影。
| **P1** | 完成跨平台账号与权限组准入矩阵并分批落地 | 已把 PVE、Linux、macOS、NAS、Bot、Tailnet、云节点的已知身份与缺口归并到[跨平台身份实施矩阵](../docs/2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1754-cst-跨平台身份实施矩阵)：PVE 四节点已有节点级 `Sys.Audit` 只读角色；A `ops` 有 `NOPASSWD: ALL`，B/i9 `ops` 为全 sudo；四台单位 Mac 的 `xiamingxing` 是 admin；Bot root/ops 现状不一致；NAS shell/Web/SMB 授权面不同。20:38 CST Tailnet API 再读仍显示自定义人员组为 0、tagOwner 全由 `autogroup:admin` 管理；当前 OAuth 无用户/Owner 名册读取权限，因此组成员、Owner 数量与第二恢复人不可判。没有统一账号或组，也不能跨平台把同名账号视为同一身份。 | 逐机建立账号、逻辑角色、平台组/ACL、服务消费者、owner、恢复入口、密钥保管/撤销和正反向验证回执；再按“Linux、Mac、Bot/PBS、NAS、云 IAM”小批次实施。Tailnet 人员组先按真实用户/恢复责任建模，设备角色另用 tag；PVE 只读范例可复用。尤其 A 的无口令全 sudo 必须先找齐自动化消费者与第二恢复路径；禁止批量删除 root/key 或仅凭同名组作等权映射。 |
| **P1** | 限制 NAS 配置备份里的 SSH 私钥副本并验收备份链 | 14:25 POSIX 只读检查显示 56 个 `id_ed25519*` 文件与相关目录为 `777`；14:27 `getfacl` 确认无扩展 ACL，`other::rwx` 生效。17:05 已将 14 个含 key 的目录 `700`、28 个私钥副本 `600`、28 个公钥副本 `644`；17:10 将专用 `conf-backups` 根目录 `777→700`，以 owner 验证仍能列举 111,650 个内部对象；SSH/Samba 仍 active。只改根访问边界与 SSH key 子集模式，未改内部其他文件模式/内容。权限回执在 MBP `~/.local/state/work-agent/closeouts/20261206-nas-ssh-key-permissions/`。文件名筛查有 157 个 token/credential 类候选，未读内容、未轮换/删除。2026-12-08 当前 Fleet Ops 快照仍报 `sshhome_mode=777`、`sshkey_perm_bad=1`/critical；经严格主机密钥 SSH 的元数据只读复核，精确不合规对象是 `/home/xiamingxing`（`777`），而 `.ssh` 为 `700`、`authorized_keys` 为 `600`，均属 `xiamingxing:admin`。采集器同时检查 home、`.ssh` 与 `authorized_keys`，因此此告警不等于私钥文件内容或单个 key 文件模式问题。 | 在 owner-only 边界内核对候选凭据的 owner/用途/有效期与备份消费者，决定保留、更新或迁移，不根据文件名自动轮换；确认哪些 keypair 仍在用后，为对应 keypair 分批生成新密钥、部署并验证新公钥可登录，再逐个撤销旧公钥。对于 `/home/xiamingxing=777`，先核清 SMB/UGOS home-share 消费者和独立恢复入口，并保存 stat/ACL 前像；只有 NAS 属主明确批准后，才考虑只将该 home 目录改为属主确认的 `750`/`700`，保持 owner/group、不改 `.ssh`/`authorized_keys`。验收须同时覆盖 SSH 公钥登录、SMB/UGOS 流程、未授权用户无法写 home、guard 返回 `sshkey_perm_bad=0` 与可执行回滚；未完成前不得直接 chmod。另核实 `syncbackup_serv`：15:56 CST active/running、Result=success、NRestarts=0，但 systemd unit disabled；未发现可见 systemd timer/reverse dependency 或 `/etc/cron.*` 任务，UGOS 应用内调度仍未知。三个目标目录 `/volume1/backups/pve-vzdump`、`fleet-state`、`models-archive` 曾读为空且归 root；配置备份最新 mtime 停在 11-09。请在 UGOS 管理界面核对任务列表、最近运行时间/结果、源/目标与调度，再生成测试备份并单文件恢复。2026-12-08 14:24 CST 再经严格 HostKey 只读：`syncbackup_serv` 仍 active/running，Result=success、NRestarts=0，主进程自 12-02 起持续运行且 systemd unit 仍 disabled；未发现 systemd timer、reverse dependency 或标准 cron 排程。三个登记目标均位于同一 Btrfs `/volume1` UUID `eb26f4d0-1e92-41c4-999c-789813ed87a9`，可用约 10.83 TiB，但各自一级目录 entry_count=0、无 newest mtime。发现 UGOS syncbackup 内部标记文件和服务日志元数据，但未读取其内容；没有经验证的只读 UGOS API/CLI 任务目录合同，故任务定义、排程、最近任务成功和可恢复性均仍为 UNKNOWN，常驻服务成功不等于备份任务成功。唯一最小下一步是 NAS/UGOS 属主在管理面导出或受控展示任务 ID、启用状态、排程、源/目标 UUID/路径、最近开始/结束/结果、保留策略；获授权后再只读核验并安排独立单文件恢复。证据：`.omo/evidence/agy-standin-tracki-nas-backup-task-readback-20261208T1424CST.json`。详见蓝图“NAS 配置备份树访问面收口”。 |
| **已完成** | 轮换 HawkUI 控制令牌并收紧配置权限 | 2026-12-06 15:30 CST 在 MBP HawkUI 主机完成：旧配置备份落在 `~/.local/state/work-agent/closeouts/hawkui-token-rotation-20261206/`，仅当前用户可读；换发新随机令牌。新运行配置移出仓库到 `~/.config/fleet-ops/hawkui-runtime.json`（目录 `0700`、文件 `0600`），仓库路径 `hawkui/config.json` 为相对软链；`exec.enabled=false` 保持关闭。重启 `com.local.hawkui-fleet` 后 `/api/overview` 返回 HTTP 200。令牌值未写入回执或聊天。 | 面板只读恢复已验收。由于执行功能保持关闭，本轮没有打开执行开关来做旧/新令牌授权试验。Git HEAD 原本也跟踪该运行配置和已失效令牌；现有差异只删除 tracked JSON 内容、不含新令牌。需由仓库 owner 审核远端历史清理策略；不擅自改写共享历史。将来若单独批准启用执行，须从受控本机渠道交付新令牌给消费者，并验证拒绝/接受矩阵。 |
| **P1** | 协调清理 Git 历史中已失效的 HawkUI 令牌 | 2026-12-06 15:33 CST 只读确认 Fleet Ops `HEAD:hawkui/config.json` 本身包含 `exec.token`，此前活动配置也受 Git 跟踪；旧活动值已轮换失效。新令牌只存在仓库外 `~/.config/fleet-ops/hawkui-runtime.json`（0600），仓库当前运行路径为相对软链。未打印令牌或提交改动。 | 仓库 owner 先核查远端可见历史、克隆/缓存和受影响协作者；决定是否要对共享 Git 历史做协调式清理（需明确批准并制定 force-push/克隆更新方案）。无论是否改写历史，旧令牌保持作废；后续把模板与运行凭据分离，禁止配置密钥进入版本库。 |
| **P1** | 验清 M6→A 网络健康快照短时发布中断并整合健康读数 | 已定位唯一生产发布链：M6 `com.fleetops.service-health-pilot` 每 300 秒采样，经 `publish_transport.py` 发布健康与监听快照；A `/ops/summary` 投影给 HawkUI，660 秒判陈旧。13:39 左右一轮发布曾出现 `m4-office-relay:AUTHENTICATION_OR_SSH`，原生周期随后恢复；此前 M4 连续自然样本为 `PUBLISHED route=tailnet`。14:16 从权威 M4 复核维护账仍 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、inventory/snapshot 正常，5 条 schedule 声明一致。15:06 实测正式 Fleet Ops MBP checkout `2a9011e` 落后 `origin/main` 65 个提交，且包含多处在途配置、生成物、HawkUI、采集/周期与测试改动；权威 M4 checkout 为 `1e67d34`、与 `origin/main` 一致，仅 `docs/RUNBOOK-machine-maintenance.md` 有未提交改动。M4 当前 `tools/cycle.sh` 与 `tools/collect.py` 都没有 `service_health.py` 引用。14:21 的历史只读摘要读数曾为 HTTP 200、样本年龄 112 秒，但 `source=unit-mac-03` 与旧客户端硬编码的 `control-01` 不符，客户端报 `primary-malformed`；直接 M6 回退当时为 `m6-stale`。这些旧样本只说明契约曾不一致，不代表当前中枢宕机。 | 保持唯一生产发布链，不改 ACL/authorized_keys，不新增 scheduler/状态写方、不写主 `state.json`。先由 Fleet Ops owner 对齐 MBP/M4 分叉并逐项保留在途改动；当前 MBP checkout 不可直接同步或覆盖。再由该仓 owner 对齐摘要 schema 的 `source` 身份和新鲜度判据，区分协议/身份错误与可回退传输错误，确认 direct SSH 回退确实读到新鲜 M6 样本后再启用。14:49 从 M4 以 Python 3.13 运行现役 `service_health.py --trust-dir ...`，A/B 两套 CoreDNS 地址/UDP/TCP 与 B HTTPS/TLS/liveness/readiness 共 3/3 PASS；此为单次手动采样。15:06 复核确认它仍未接入 M4 正式 cycle/collect。15:12 在 M4 再次手动运行网络健康：A/B CoreDNS 与 B HTTPS/TLS/liveness/readiness 均 PASS（3 endpoint）；维护账仍 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`。结果只输出终端，未进入周期、告警或历史回执。 15:26 经严格固定主机密钥直连权威 M4 再次采样，A/B CoreDNS 地址/UDP/TCP 与 B HTTPS/TLS/liveness/readiness 仍 3/3 PASS；仍为手动 stdout 样本，不写生产状态或告警。 17:18 CST 从 MBP 再次通过严格 SSH 在 M4 运行正式 service_health 只读命令，A/B DNS 与 B HTTPS/TLS/readiness 仍全 PASS；维护账为 PASS=0/PENDING=23/BLOCKED=14。17:26 CST 再以 `--json` 复核 37 台记录：PASS=0/PENDING=23/BLOCKED=14/INVALID=0，inventory=OK、snapshot=FRESH；management_access 为 BLOCKED 13/PENDING 24，network_performance 37 台全 PENDING，service_health PASS 4/PENDING 33。BLOCKED 不代表节点离线。以上是单次读数，仍未证明周期接线或故障切换。20:14 CST 再从权威 M4 只读复核，maintenance 仍为 PASS=0/PENDING=23/BLOCKED=14，`cycle.sh`/`collect.py` 仍只接 `unit_endpoint_health.py`；现存周期健康 JSON 仅有 Bot worker/PBS 端点，网络中枢 DNS/HTTPS 仍未入周期。之后将 A/B DNS、B HTTPS/TLS/readiness 及已 pin 的 A standby HTTPS 纳入唯一正式周期，明确超时/不可判/恢复语义与告警去重，验证主路径及自然恢复。 |
| **P1** | 给关键中枢与 Bot 池建立独立网络故障域兜底 | 到机柜后逐机盘点备用 PCIe/USB 网卡、交换机空闲口与供电；为至少一个管理入口接入与主路由/主 WAN 独立的上游（备用 CPE/热点）。一次只改一台、保留当前主链路；先在 1 台 Bot 验证拔主链路后 SSH/Tailscale 可达、自动恢复与回切，再决定是否扩至全部 Bot、A/B、i9。不要把同一交换机上的第二根线或同一路由器另一 LAN 口记作 WAN 故障冗余。 | A/B 现读仍是 `enp171s0` 有 carrier、默认 `.77.1`，`enp170s0` 无 carrier、`wlo1` DOWN；Bot-01..08 此前抽查均只有一张设备型物理网卡且共用 `.77.1`。2026-12-06 18:13 经 M4 严格 SSH 复核 i9：`enp3s0` `.77.215`/默认 `.77.1`，Tailnet `100.99.19.109` Online，但无线 `wlo1` DOWN、无地址；目前没有独立物理备用路径。到机柜后记录接口 MAC/交换机端口/VLAN/上游/供电故障域；择一接入真正独立上游，演练断开、恢复、重启和回切耗时，再决定是否扩至 Bot、A/B、i9。 |
| **P2** | 给网络中枢的服务入口补真正的后端健康切换 | 14:17 的 `ops.remote.svc.unit.internal` UDP/TCP DNS 查询均指向 B `.84`，TTL 60；B `:9443` 可达。14:35 发现 A 有独立 `work-agent-lan-standby-https.service`（enabled/running），由单独 Nginx 实例监听 LAN `.31:9443`，仅 allowlist `.203`（M4）和 `.2`（MBP）；A 主 `nginx.service` 是 masked。由 M4 `.203` 对 `ops-standby.remote.svc.unit.internal` 的 `/healthz`、`/readyz`、`/ops/summary` 请求均 HTTP 200；但标准 curl TLS 验证失败（self-signed，verify 18），`-k` 请求仅用于验证应用响应。B `.237` 不在该 allowlist，从 B 发起的请求超时（超时原因未定位），所以 A 当前不是 B 可直接探测/切换的同契约后端；该服务也只绑定 LAN 地址，Tailnet 地址不可直连。 | 确认证书颁发/信任、A standby 的 owner、来源限制设计与数据源 `source`/freshness/ready 语义；确定 A 是否需要获准供 B 做健康检查。若要扩大 allowlist，先定义最小源/端口、ACL 与回滚并单独批准；再评估入口主动探测、切换和恢复策略。真实客户端完成 B 故障、A 接管、恢复回切后才可称服务 HA。不要仅加静态双 A 记录或依赖 60 秒 TTL 宣称负载均衡/自动故障转移。 |
| **P2** | 为 A 的备用 HTTPS 入口补可验证的 TLS 信任 | 14:41 CST 对照 A 备用证书与 M4 现役 Fleet Ops 信任目录：A 的自签证书 SAN 仅 `ops-standby.remote.svc.unit.internal`，指纹 `8E:78:30:7D:05:0F:AF:95:E5:6B:F7:D2:79:7A:65:C9:D5:33:99:AE:A8:F1:0E:56:F1:AF:C1:D6:C1:1F:60:EA`；M4 目录只含 B 的证书指纹 `AB:7E:D1:93:6B:01:90:51:F5:22:6A:84:0F:DC:97:E7:1E:11:89:F0:5F:2C:36:BE:90:B5:E0:3B:60:26:B9:4C`、身份 `ops.remote.svc.unit.internal`。因此 M4 当前受信材料不能验证 A；A 之前只有 `curl -k` 的应用层验证。MBP 到 `unit-mac-04` 的旧 SSH endpoint 本轮超时，不能当作目标机当前在线/离线结论。 | 由网络服务 owner 确定 A standby 的正式服务名与证书方案：给 A 配正式名称证书，或按受控流程向需要的客户端分发并固定 A 的精确证书；随后从 M4/B 以标准 TLS 校验验证 SAN/指纹、HTTP 与只读权限矩阵。不要用 `-k` 作为生产健康判据，也不要在证书和客户端信任闭环前把 A 纳入自动切换。 |
| **P1** | X99（`unit-node-03`）纳入中枢管理并验收只读身份 | 14:02 从 B 读到 TCP/22、8006 开放及匿名 API `401`；B 的 Tailscale peer 表未观察到 X99，MBP 的 SSH alias 仍不解析。14:05 从 A 的现役 pinned-endpoint timer 读到 `reason=VERIFIED/http_status=401`，样本约 210 秒，证明 A 使用专用 CA 并匹配证书指纹成功确认 X99 身份。B 的通用系统 CA 对同一自签链返回验证错误 20，不推翻 A 的固定信任结果，也不要求重签证书。主机响应仍不等于 X99 已获准加入 Tailnet 或当前 MBP 身份已能登录。维护时由资产 owner 确认账号/密钥来源与带外恢复路径；不要把口令贴进聊天。 | 使用 A 现有 pinned-endpoint 作为证书身份监测，另由固定 SSH HostKey 确认交互目标；核对 X99 的 Tailscale daemon、审批/标签和可用管理 alias。之后确认 `audit@pve!monitor` token 的唯一 consumer、权限与撤销/轮换路径，做匿名拒绝、具名只读允许、写操作拒绝测试；证据齐备后才更新 Fleet Ops `proposed`/`role_deployed`。不复用其他节点 token、不开放 root/password SSH。 |
| **P1** | 修复 `unit-mac-04` SSH endpoint 的 SSOT 漂移 | Fleet Ops `inventory/hosts.toml` 与生成 SSH stanza 仍将 `unit-mac-04` 指向旧 Tailnet IP `100.73.85.45`。2026-12-06 15:40 CST 已在 MBP 将严格 MagicDNS 覆盖移到生成配置 Include 前；`ssh -G unit-mac-04` 现解析为 `unit-mac-04.starling-lungfish.ts.net`，`HostKeyAlias=192.168.77.204`、严格主机密钥校验开启、`UpdateHostKeys=no`、无复用控制连接。实际密钥 SSH 登录成功。 | 本地 MBP 路径已可用；仍需 Fleet Ops owner 在安全整合其落后且含并行改动的 checkout 后，更新 `inventory/hosts.toml`/生成器并重生成，消除 stale IP 与客户端手写覆盖依赖。之后从 M4 复核 `ssh -G`、MagicDNS 和固定 HostKey；另在受控维护窗实测 Tailnet 不通时的 LAN/Thunderbolt 救援和恢复。不要手改 generated 文件或放宽 HostKey 校验。 |
| **P1** | 全舰队逻辑角色映射与最小权限账号治理 | 汇总人员身份、Tailnet 用户组/设备 tags、Linux/macOS 本地账号与组、PVE ACL、NAS Web/SMB ACL、SSH key 和服务运行身份，逐台确认 owner、目的、调用方与独立恢复通道。Bot 01–08 的 key/worker/PBS 消费者仍待盘点；已知 bot-01 的 `ops` 有全量 NOPASSWD sudo，02–08 当前没有 `ops`/`lbworker` 与 sudo；bot-05 是 PBS 基础设施节点。NAS `xiamingxing` 属 `admin/users/ughomeusers`，SMB `personal_folder` 仅允许 `@ughomeusers`（当前仅有该普通用户）；NAS sudo、UGOS Web ACL、容器挂载仍未判定。2026-12-06 15:46 CST 现读单位 Mac 01–04：四台 `xiamingxing` 均为 admin，sudo 列表均为 `(ALL) ALL`（需交互认证）；仅三条精确 powermetrics 调用免密，03 另有本地 admin 成员。PVE 节点级只读审计已验收，但不代表其余平台已治理。 | 形成“人员—机器—服务身份—权限—凭据 owner/轮换—恢复方式”矩阵；逐机审阅 sudoers/ACL 来源和自动化调用方，建立独立应急恢复入口，再做允许/拒绝测试与撤销演练。未盘清依赖和 break-glass 前不删除账号、不撤 root、不批量加组或改 sudo/ACL。详见中枢蓝图“单位四台 Mac 管理员与 sudo 实权复核”。 |
| **P1** | 校准现有 Tailnet 设备 tag 与职能 SSOT | 2026-12-06 15:57 快照显示已有 `hub/hv/inference/net/ops/storage/worker` 七类 tag；16:50 对照 `fleet-ops/inventory/hosts.toml` 确认 `unit-node-04`（资产 `compute-i9-01`，`node_types=[compute]`）错误带 `tag:worker`。`unit-mac-03` 是 `compute/ops/app` 多职能节点，同时带 `hub/inference`，多标签符合职责。快照另显示个人身份与 `tagged-devices` 主体，但不暴露 ACL/grants，也不能判定 Owner 数或人员组。 | 由 owner 核对正式 policy 的 `groups`、`tagOwners`、`grants/ACL` 及引用旧 tag 的设备，确认每个 tag 的实际授予主体和撤销影响；保留 `unit-mac-03` 的多职能标签，先评估 i9 移除 `worker` 的管理/服务影响，再逐台更正并做允许/拒绝验证。不能把 peer snapshot 当作 ACL 已最小权限的证据。详见蓝图“Tailnet tag 与 Fleet Ops 多职能节点对账”。 |
| **P1** | 核验两台网络中枢的 `ops` 管理权限并建立独立恢复账号 | 15:02 CST 只读 SSH 复核：A `unit-ops-01` 的 `ops` 为 UID 1000、在 sudo 组；`sudo -n -l -U ops` 显示 `(ALL) NOPASSWD: ALL`，SSH 禁 root 密码登录、禁密码认证、允许公钥。B `unit-net-01` 的 `ops` 同为 UID 1000、在 sudo 组；非交互 sudo 检查要求交互认证，具体 sudoers 命令范围尚未读取。未读取口令散列、私钥或 sudoers 全文，未改账号/权限。 | 维护窗由资产 owner 确认 A 的全量免密 sudo 是否确属必需、B 的 sudo 授权范围及两机 SSH key owner/撤销流程；先核实带外/本地恢复入口、自动化调用依赖和第二具名管理员，再决定是否分离 `fleet-system-admins` 与 `fleet-operators`。保留已验证 SSH 与 break-glass，逐机实施并用允许/拒绝命令验收；不得直接批量收紧 A 或更改 root 登录。 |
| **P2** | 试点 Tailscale Service 作为受控 TCP 服务入口，并核验 Apps/App Connector 需求 | 20:38 CST 再读官方只读 Services 视图仍返回 `vipServices=0`；MagicDNS + `remote.svc.unit.internal` 双 Split DNS 保持配置。当前 OAuth scope 无 App Connector 专用读取视图，Apps 状态不可判。网络中枢 A/B 手工健康通过，但健康尚未接入唯一正式周期，且共用站点上游，不能视为 HA 就绪。 | 先核实人员 Owner/组、tagOwners、grants、源端口和 readiness，再验证新旧会话、未授权拒绝、单 host drain、后端失败与恢复回切；之后才考虑只读 HTTPS `svc:ops-portal` 试点，保留 LAN/SSH 恢复链。App Connector 仅在确认具体 SaaS/FQDN 路由需求后评估，不把它当 DNS、反向代理或 WAN 备援。详见[20:29 Tailnet API 快照](../docs/2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-2029-cst-tailnet-官方-api-只读刷新)。 |
| **P1** | 建立全局配置管理控制面并纳入 Tailscale Services/Apps 治理 | 新蓝图决策明确复用 Fleet Ops 资产/服务登记与现有周期作为只读控制面；配置内容仍归平台 owner，秘密不进入资产清单或配置仓。Services 用于受控内部 TCP 服务入口；Apps/App Connector 用于明确域名应用的网络路由，不能互相替代。当前两者均无可证明的生产发布；Tailnet 完整人员组与策略关系仍待核。20:56 CST 在 MBP 只读运行未提交的部署漂移审计候选，三个代码仓读到 2 pointer drift、1 dirty；canonical 引用是本地缓存且未 fetch，故该样本仅用于发现本机部署副本差异，不是远端最新差异或全舰队配置状态。20:57 CST 检查 MBP Fleet Ops 本地 `main` 对本地 `origin/main` 落后 70 个提交，inventory、生成物、HawkUI、采集及周期文件均有未提交修改；本地 tracking ref 新鲜度未验证。 | 先由各源仓 owner 核对 `agora`、`cockpit`、`knowledge/kairon` 的缓存上游与在途改动，尤其保留 `cockpit` 两个 dirty 文件；不得自动同步/覆盖。Fleet Ops owner 需先在隔离 worktree 对齐最新主线并逐项保留共享脏改，再确定只读目录适配器的归属、数据契约和完整目标覆盖，补上主机配置、服务、秘密引用、备份/恢复与 Tailnet 策略的证据边界。不得在 MBP 当前旧脏 `main` 直接接入或部署。之后先验只读目录/漂移状态，再验证独立故障域备份和一个 Linux Ansible canary；随后按策略审计→单个只读 TCP Service→确有需求时单个 App Connector 的顺序试点。逐项做授权/拒绝、节点失效、恢复、回滚和客户端验收，不建立第二库存或 scheduler。详见[全局配置管理与 Tailscale Services/Apps 架构决策](../docs/2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1830-cst-全局配置管理与-tailscale-servicesapps-架构决策)。  2026-12-07 00:07 CST M4 权威 Fleet Ops `main`（HEAD `f6a1ca53dccada4ad301e91ce868d6055a9a1e7e`，工作树仅维护手册一处修改）只读核验：`inventory/hosts.toml` 声明为资产唯一 SSOT，endpoint 表登记服务和连接事实；现有 tracked checkout 未找到 `config_id/authority_ref/desired_revision/observed_revision/drift_state/last_verified_at/recovery_status` 字段。11 字段目前见于 Genesis Track-B 只读消费者契约，不能据此说 Fleet Ops 已实现联邦配置投影。未 fetch，远端 origin 新鲜度未证明；未修改源码或配置。回执 `genesis-collaboration/evidence/track-i-federated-config-projection-readback-20261207T0007CST.json`。 |
| **P1** | 消除 Tailnet 管理唯一 Owner 单点 | 最近一次只读管理面读取显示只有 1 个 Owner；此人失联、账户锁定或 MFA 设备丢失时，可能无法管理设备、ACL 和服务。由资产 owner 选定另一位真实、具名且可信的恢复管理员，为其使用独立个人账号和 MFA，并确认官方恢复流程；不得共用登录、邮箱、密码或 MFA 设备。 | 在不改现有 ACL 的窗口内完成第二 Owner 邀请、本人首次登录、管理面可见性确认及恢复演练；记录两位 Owner 的责任人、MFA 恢复/轮换方式和审计路径。随后才以两人 roster 建立 `fleet-recovery-admins` 与其他人员组，做策略 validate 和允许/拒绝矩阵；保持现有管理员可访问，直到新路径独立通过。 |
| **P1** | 复核 Tailnet 角色 tag 与资产职能的映射 | 2026-12-06 20:02 CST 用 Tailnet 19:51 设备快照与 M4 权威 Fleet Ops `tailnet_name` 配对：27 个设备匹配 26 项；Tailnet 独有在线设备 `mobile-phone-01`，Fleet Ops active 资产 `mbp-5-rex` 未在设备快照。需要 owner 解释/核准的分类：i9 `unit-node-04`（compute）挂 `tag:worker`；备份节点 `unit-bot-07/08`（backup/storage）挂 `tag:worker`；Y7000P 与 `unit-mac-04` 都是 compute 类型但挂 `tag:inference`；`unit-mac-03` 的 compute/ops/app 类型与 `hub/inference` 标签需按能力 tag 语义确认。没有改 tag/ACL。 | 逐项确认设备归属和 tag 是主角色还是能力标签；Tailnet 独有移动设备补入 Fleet Ops 或撤销已批准登记；未见的 `mbp-5-rex` 核查是否应启用 Tailnet。建立 tag→设备→grant→服务端口→owner 图后，先验证管理恢复与政策 diff，再逐台校正有明确错误的标签，做允许/拒绝/撤销验证。详见[设备与资产映射快照](../docs/2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-2002-cst-tailnet-设备与-fleet-ops-角色逐项映射)。 |
| **P2** | 逐台复核 Mac headless 重启管理链 | `unit-mac-04` 已有一次 loginwindow 下验收：SSH 可达、`/dev/console` owner=root 且 `who` 为空、Tailscale system LaunchDaemon 与 oMLX 运行；FileVault Off。2026-12-06 15:42 CST 从 MBP 严格 SSH 到 01–04 全部成功；01–03 console owner 为 `xiamingxing`，04 为 `root`。15:53 通过正确 system daemon socket 复核四台均 `BackendState=Running`、`Self.Online=true`；01/03/04 普通 CLI 默认 socket 会误报，必须按 system socket 取证。此为当前在线快照，不等于断电重启后的无人登录恢复。20:24 在 MBP 本机确认 Tailscale system LaunchDaemon 的 `HTTP_PROXY/HTTPS_PROXY` 指向 `127.0.0.1:7890`；同一时点 Tailscale Online、ClashX Meta GUI 进程存在，但 `lsof` 未发现 7890 TCP listener，因此实际代理依赖尚未证实，且无 GUI 冷启动仍未验收。2026-12-08 14:34 CST 严格 HostKey 只读复核当前可达的 03/04：两台均 FileVault Off；`com.openssh.sshd` 均在 system 域，以 `SockServiceName=ssh` 的按需 socket 激活，不能把空闲 `state=not running` 误判为 SSH 停止。两台 `com.tailscale.tailscaled` 均为 system LaunchDaemon、root 进程 PPID=1、无对应 user LaunchAgent。04 的本地控制台正处登录窗口（`/dev/console` owner=root）时严格 SSH 仍成功，证明已启动系统下无需图形登录即可远程管理；03 当前有控制台会话，但服务同样在 system 域。故 03 为“具备系统启动条件/无 FileVault 预启动阻塞”、04 为“登录窗口下远程访问已证/无 FileVault 预启动阻塞”；均尚未做真实冷启动验收。systemsetup 的 Remote Login 偏好读需管理员权限，Tailscale 本地 CLI socket 本轮不可用，不能由本轮独立证明控制面 Online。证据：`.omo/evidence/agy-standin-tracki-unit-mac-headless-startup-readback-20261208T1434CST.json`。2026-12-08 14:50 CST 另经严格 HostKey 读取：03 的 system Tailscale LaunchDaemon 配置/运行态均有代理变量，指向 `192.168.77.10:17890`；该端点在登记代理宿主 `exec-host-01 / unit-hv-02` 上由 root systemd 服务监听（`ss`/`lsof` 交叉确认）。04 配置和运行态均无代理变量。未验证控制面 Online、外部可达性或独立故障域。证据：`.omo/evidence/agy-standin-tracki-unit-mac-tailscale-proxy-readback-20261208T1450CST.json`。 | 仍需择维护窗逐台退出 GUI/冷启动，验证 FileVault/启动解锁边界、代理依赖启动顺序、Tailscale 在线、SSH/监控恢复时间；不能同时重启多台。MBP 上先只读确认无头代理的 system/user launchd 域、启动条件和实际 listener，再设计不影响当前在线路径的故障演练；不得先改 `tailscaled` 代理或同时重启。验收命令须读取 daemon 实际 socket，不能把普通 CLI 默认 socket错误记为节点离线；不要仅凭 LaunchDaemon 文件或进程存在就判服务开机可用。详见蓝图“MBP 本地 Tailscale CLI 只读现状”及“单位四台 Mac 的 Tailscale 控制面状态复核”。 |
> **P2 Mac 启动链补充（2026-12-08 15:06 CST）**：01/02 已按固定 MagicDNS 名称和严格 HostKey 读取。两台均 `FileVault Off`，`sshd` 均为 system 域 socket 激活；`state=not running` 是空闲态，严格 SSH 实测成功。02 在登录窗口时 SSH 仍可达，且其 `tailscaled` 为 root/PPID 1；但其预期 Tailscale label/plist 不可读/缺失，代理状态必须保持 `UNKNOWN`，不得按“无代理”处理。01 的 system `tailscaled` 正在运行且已证没有代理键。两台均未进行冷启动验收，也未证明控制面 Online。02 的服务属主先确认实际安装/launchd label 与代理契约，之后维护窗逐台冷启动验收；不得改现役服务。证据：`.omo/evidence/agy-standin-tracki-unit-mac01-02-headless-startup-readback-20261208T1506CST.json`。

| **P2** | 配置 128G Studio 的 Time Machine 目标 | 13:50 CST 只读核实 `unit-mac-04` 的 APFS `TimeMachine` 卷 UUID=`123E6409-F3CC-4154-B5C3-94952AF1DCDF`、1.0 TB、已挂载；`tmutil destinationinfo` 仍为 `No destinations configured`（14:42 再次复核仍无目标）。在 Studio 打开“系统设置 → 通用 → 时间机器 → 添加备份磁盘”，选 `TimeMachine`；加密由你本机决定。若提示抹掉或接管已有备份，先取消。Model 卷为 2.0 TB、已挂载，勿默认纳入整卷。2026-12-09 05:03 CST 从 MBP 严格 SSH 现读：`tmutil destinationinfo` 为 `No destinations configured`，`tmutil latestbackup` 无法挂载目标；`diskutil list external physical` 仅看到 Model 用 2TB Lexar SSD，原计划 1TB TimeMachine HDD 当前未枚举。15:24 CST 再次只读核实仍只有 2TB 外置 Model 盘，且 `tmutil destinationinfo` 仍为 `No destinations configured`。故先在 unit-mac-04 实物接回该 HDD 并确认系统识别，再选为备份目标；本轮未挂载、格式化、抹除或配置，磁盘故障未证实。2026-12-10 03:11 CST 经 unit-mac-04 再次只读核对：外置物理盘仍仅枚举 2TB Model 盘；`tmutil destinationinfo` 仍为 `No destinations configured`，`/Volumes/TimeMachine` 不存在。待现场接回 1TB HDD 后再选作目标，当前无需改系统设置。证据：`.omo/evidence/tracki-j05-unit-mac04-timemachine-live-20261210T0311CST.json`。 | 配置后确认 `tmutil destinationinfo` 有目标，完成首备并抽查备份日期/容量；另安排文件恢复演练。 | 2026-12-10 04:02 CST 再次经严格 SSH 只读核对：`tmutil destinationinfo` 仍无目标，外置物理盘只有 Lexar 2TB Model 盘，1TB TimeMachine HDD 未枚举；需现场接回 HDD 后再配置。证据：`.omo/evidence/tracki-j05-unit-mac04-timemachine-current-readback-20261210T040255CST.json`。
| **P1** | 验收 128G Studio 的 Model 盘实际推理链 | 14:14 CST 只读复核 `unit-mac-04`：Model UUID=`74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载；`/Volumes/Model/models` 约 272G、`/Volumes/Model/omlx` 约 19G。两个 MLX server 正从外盘 `LMStudio` 路径提供模型，LiteLLM 也从外盘运行，8082/8083 `/v1/models` 与 4000 readiness 均返回 200。与此同时原生 oMLX 的 `model_dir`/`model_dirs` 仍是内置路径，旧样本只发现 2 个内置模型、`loaded_count=0`。14:42 现读 oMLX health 已变为 `default_model=mythos-fast`、`model_count=13`、`loaded_count=1`，LiteLLM readiness 200；未发起推理，不能证明该 loaded 模型来自外盘或已完成推理验收。15:04 现读确认卷仍挂载（2.0 TB，已用约 915 GiB），oMLX `/health` 为 healthy，但此次响应未含模型目录/加载数。15:08 检查现役启动脚本发现它强制 `model_dir/model_dirs` 指向内置盘，且要求模型目录与 home 同一设备；直接改到 `/Volumes/Model` 会令启动预检拒绝。需区分原生 oMLX 与外盘 LMStudio/MLX/LiteLLM 服务，不得仅改配置试切。15:24 对外盘 Devstral Small 2 24B 8-bit 的 8082 端点完成限量真实推理：HTTP 200、非空响应、stop，0.45 秒；已证明外盘 MLX 服务真实可推理，但没有证明原生 oMLX 迁根或冷启动恢复。三个外盘 LaunchDaemon 有 RunAtLoad/KeepAlive/WatchPaths；Model 挂载 daemon 每 60 秒查 UUID 并尝试挂载。17:58 CST 复测 Model UUID 仍挂载（已用约 982 GB）；8082/8083、8000 与 LiteLLM 4000 的正确健康路由和模型清单均 HTTP 200。错误路径 `4000/health` 超时后以正确 liveness/readiness 路径通过，属于探测路径不匹配。未读取 API 凭据或触发推理。18:23 CST 进一步用已配置 SSH 身份只读查询 oMLX 认证 catalog（凭据仅在远端进程内存，不入输出）：当前目录 2 个模型，均为内置盘路径，外置路径数 0；`model.model_dirs` 指向内置盘。Time Machine 仍无 destination。勿格式化、清理或卸载这块混合数据盘。 18:40 CST 以严格 SSH 复核：Model APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载；原生 oMLX `model.model_dirs` 仍只指向内置盘，`tmutil` 仍无 destination。 19:37 CST 经严格 SSH 只读取证发现四个 oMLX 相关系统 LaunchDaemon 并存；原生 headless 启动器明确拒绝外置模型根，另一个独立 gateway 的代码环境运行在 Model 卷。此为外盘代码环境使用证据，不等于原生 oMLX 外盘模型发现/推理通过；下步先盘清四个启动项和消费者，再隔离 canary，不停止或覆盖现役服务。 19:40 CST 补读：四项当前均 running；headless runs=1/从未退出，autostart runs=12/最近退出码 255/监听 9000，gateway runs=6/最近退出码 255/监听 4000，resident runs=4；autostart/gateway/resident 监视同一 Model 配置文件。运行计数显示历史重启/重连，不等于当前故障；继续逐项映射远端目标、触发与消费者。 19:42 CST 源脚本只读显示这三个 SSH 标签调用 `localhost` 的受限 authorized_keys 命令，分别对应 9000 按需代理、4000 LiteLLM 网关和常驻模型看护；是外盘权限隔离的分工设计，不可整体当作重复服务删除。 20:38 CST 最新只读 SSH 快照：Model UUID 仍挂载；现役系统 `com.local.work-agent.studio-omlx-headless` running，`127.0.0.1:8000/health` healthy，认证 catalog 仅见两个内置模型且 `loaded_count=0`。oMLX 随附 Python 在该 SSH 用户上下文可只读打开外盘配置和权重样本；这不证明现役 LaunchDaemon 可发现外盘或推理。已暂存 GUI 安装器因 8000 被现役服务占用而拒绝，勿运行/覆盖。后续应在独立 loopback 端口做 canary，保留当前服务并验证真实推理、冷启动与恢复。  2026-12-06 23:59 CST 通过 MBP 严格主机密钥 SSH 新读：UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载于 `/Volumes/Model`；oMLX `model.model_dirs` 仍只有内置路径；loopback `/health` HTTP 200、监听 `127.0.0.1:8000`。本次不读模型内容/凭据、不加载或推理；外盘原生发现、冷启动和缺盘恢复仍未验收。证据：`genesis-collaboration/evidence/track-i-studio-model-physical-qualification-20261206T2359CST.json`。 2026-12-09 15:18 CST strict pinned Tailnet 现读：Model UUID 仍挂载；native oMLX system LaunchDaemon running，127.0.0.1:8000 health=200/healthy，匿名认证 catalog=401；该健康响应不含模型数/加载数。另有 127.0.0.1:4000/9000/8082/8083 监听，属 Model 卷上的另一组 cluster 服务；其 23 槽注册表未匹配到 Qwen3-4B key/alias，不能替代 native 服务身份映射。`vm_stat` 原始页计数已保存，但本读数未宣称满足 32 GiB 门槛。密钥内容未读取，文档密钥文件不存在，限定助手路径未找到；未发认证请求、加载、推理或改动服务/卷。J03 仍待服务属主提供批准的内存认证助手及 model-id→路径映射，并在执行前刷新加载/内存基线。证据：`.omo/evidence/tracki-unit-mac04-j03-crossplane-runtime-readback-20261209T1518CST.json`。 | 维护窗前确认 oMLX 原生模型根与 LMStudio/MLX/LiteLLM 的职责边界、目录容量/哈希与回滚副本；无需改现役路径即可先核对启动日志与 volume 权限。再测试一次断电冷启动后的挂载和服务恢复；单独选择目标模型做真实推理与结果验收。原生 oMLX 外盘发现或切根需先解决服务身份的可移动卷读取授权，成功后再变更模型根。Time Machine 目标配置仍按“暂缓设置”选择保留；待用户安排窗口后在 Studio 本机登记目的地，再验首备与单文件恢复。 21:56 CST 从 MBP 严格 SSH 只读复核：登记 UUID 对应 Model 卷仍以 APFS/PCIe 挂载于 `/Volumes/Model`、2.0 TB；健康端点返回 `healthy`，原生 `~/.omlx/settings.json` 的 `model.model_dirs` 仍只指向内部模型目录；进程/入口显示外盘 gateway 与 autostart 组件仍在运行。该次 health 响应没有 `loaded_count`，不能据此判定外盘原生模型加载或推理通过；无服务、配置、权限或卷变更。 2026-12-06 22:08 CST 通过 MBP 严格主机密钥 SSH 到当前 Tailnet 地址 `100.106.3.109` 复核：登记 Model UUID 已挂载、APFS/PCIe、SMART Verified、1.9Ti 总量/915Gi 已用；oMLX `/health` healthy、模型数 2 但 `loaded_count=0`，`model_dir/model_dirs` 仍仅指向内置模型目录。仅确认物理卷在线；未加载/推理、未做冷启动/缺盘恢复，也未改配置。 2026-12-06 23:05 CST 再通过固定 MagicDNS 名称 `unit-mac-04.starling-lungfish.ts.net` 严格 HostKey SSH 现读：主机在线，UUID 仍挂载、2.0 TB/约 915Gi 已用；原生 oMLX health HTTP 200，设置仍仅指向内置模型目录，认证 catalog 响应 `loaded_count=0`；未触发加载/推理、冷启动/缺盘恢复，也未改服务或卷。另发现 Fleet Ops 生成 SSH 别名仍指向 `100.73.85.45`，实时 Tailscale map 与 MagicDNS 为 `100.106.3.109`；本机显式 MagicDNS + 固定 HostKey 入口可用。该生成别名/资产地址需由 Fleet Ops owner 对齐，不能把旧 IP 当现时地址。 2026-12-08 13:52 CST 再次以同一严格 HostKey 路径元数据只读：UUID 仍为 `74AFF121-F175-4001-BC1B-41108B19DB9B`，APFS/PCIe 已挂载，2.0 TB（已用约 915 GiB、可用约 993 GiB）。可安全抽取的原生 oMLX 配置模型路径仅为内置 `~/.local/share/work-agent/models`；8000 listener 健康端点 HTTP 200，进程打开的外盘和该内置模型文件路径计数均为 0，匿名 `/v1/models` 返回 401。故本轮不能证明当前已加载模型来自 Model 卷；未读认证目录、未加载/卸载模型、未发起推理或变更配置。证据：`.omo/evidence/agy-standin-tracki-unit-mac04-model-readback-20261208T1352CST.json`。 | 维护窗前确认 oMLX 原生模型根与 LMStudio/MLX/LiteLLM 的职责边界、目录容量/哈希与回滚副本；无需改现役路径即可先核对启动日志与 volume 权限。再测试一次断电冷启动后的挂载和服务恢复；单独选择目标模型做真实推理与结果验收。原生 oMLX 外盘发现或切根需先解决服务身份的可移动卷读取授权，成功后再变更模型根。 2026-12-09 05:28 CST J03 更新：Model UUID 仍挂载，原生 oMLX health healthy、model_count=2、loaded_count=0；最近只读门禁仍无已批准的内存认证 helper，也未证明精确外盘 model ID→路径映射。需由 oMLX 服务属主提供该 helper 与映射合同后，才能执行已批准的一次性资格操作；不要读取/复制 API key，也不要临时改 model_dirs 或触发加载。 2026-12-09 05:35 CST 现读：Model UUID 仍挂载，oMLX healthy、loaded_count=0；匿名 catalog 401，admin key 文件不存在（只查存在性），Qwen 外盘路径存在；认证 model-ID 映射未验证。 订正：2026-12-07 已完成并独立裁定 v9 隔离新进程 canary PASS，真实发现/加载/合成推理/卸载了该 Qwen 外盘候选；它不是现役生产 LaunchDaemon 的认证加载验收，也未做机器冷启动或缺盘恢复。不要重复该 canary；生产 API 身份映射与启动/缺盘恢复仍单独待验。Time Machine 目标配置仍按“暂缓设置”选择保留；待用户安排窗口后在 Studio 本机登记目的地，再验首备与单文件恢复。 21:56 CST 从 MBP 严格 SSH 只读复核：登记 UUID 对应 Model 卷仍以 APFS/PCIe 挂载于 `/Volumes/Model`、2.0 TB；健康端点返回 `healthy`，原生 `~/.omlx/settings.json` 的 `model.model_dirs` 仍只指向内部模型目录；进程/入口显示外盘 gateway 与 autostart 组件仍在运行。该次 health 响应没有 `loaded_count`，不能据此判定外盘原生模型加载或推理通过；无服务、配置、权限或卷变更。 2026-12-06 22:08 CST 通过 MBP 严格主机密钥 SSH 到当前 Tailnet 地址 `100.106.3.109` 复核：登记 Model UUID 已挂载、APFS/PCIe、SMART Verified、1.9Ti 总量/915Gi 已用；oMLX `/health` healthy、模型数 2 但 `loaded_count=0`，`model_dir/model_dirs` 仍仅指向内置模型目录。仅确认物理卷在线；未加载/推理、未做冷启动/缺盘恢复，也未改配置。 2026-12-06 23:05 CST 再通过固定 MagicDNS 名称 `unit-mac-04.starling-lungfish.ts.net` 严格 HostKey SSH 现读：主机在线，UUID 仍挂载、2.0 TB/约 915Gi 已用；原生 oMLX health HTTP 200，设置仍仅指向内置模型目录，认证 catalog 响应 `loaded_count=0`；未触发加载/推理、冷启动/缺盘恢复，也未改服务或卷。另发现 Fleet Ops 生成 SSH 别名仍指向 `100.73.85.45`，实时 Tailscale map 与 MagicDNS 为 `100.106.3.109`；本机显式 MagicDNS + 固定 HostKey 入口可用。该生成别名/资产地址需由 Fleet Ops owner 对齐，不能把旧 IP 当现时地址。

> **2026-12-08 15:52 CST Model 盘身份复核：** 128G Studio 的登记 Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍由 `unit-mac-04` 挂载；MBP 本机没有 `/Volumes/Model`。MBP 当前外接盘 `RTL9210B-CG` 是另一块 2TB USB/APFS 盘，卷名 `MEDIA`、UUID `5E7B08C2-01A4-4DDD-B76C-9454DD6EB29B`、仅约 819KB 已用。身份与协议均不同，不能认作 Studio Model 盘或擅自格式化/迁移；Model 盘物理迁移已完成，剩余是原生 oMLX 外盘资格、冷启动/缺盘恢复与真实推理验收。`diskutil list`/`diskutil apfs list` 只读，未改卷或服务。

> **2026-12-08 16:35 CST 128G Studio 现读：** `unit-mac-04` 的 `/Volumes/Model` 仍以 APFS 挂载，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`。`/v1/models` 未认证请求返回 401；当前 native oMLX 8000 listener 和外盘 `omlx-autostart`/LiteLLM 进程存在，但这不足以证明原生 oMLX 外盘模型资格。另有两个 `mlx_lm.server` 进程的 `--model` 路径分别指向外盘 Devstral Small 2 24B 8-bit 与 GLM-4.7-Flash MLX 8-bit，日志也落在 Model 卷；这证明服务进程配置指向外盘，不等同本次触发推理或冷启动恢复验收。`tmutil destinationinfo` 仍为 `No destinations configured`；未读取凭据、发起推理、改配置/服务/卷或触发备份。

### 2026-12-09 现场/后台待办

- [ ] 在 Tailscale 管理后台撤销 2026-12-09 粘贴到聊天中的 API key；不要把 key 写入任务记录。
- [ ] 在 NAS 的 UGOS TaskManager 页面只读查看备份/同步任务及最近执行结果，记录任务名称、最近成功时间、目标路径和状态；不要改任务、导出凭据或启动恢复。
  2026-12-10 07:47 CST 服务器侧补充：TaskManager 服务 active/enabled，syncbackup 服务 active/running 但 disabled；可见 systemd timer 未发现对应调度，root crontab 不可读。UGOS 内任务、最近成功时间与目标路径仍待只读确认，不能据服务运行认定备份成功。回执：`.omo/evidence/tracki-j05-nas-syncbackup-taskmgr-gate-20261210T0747CST.json`。
- [ ] 将 1TB Time Machine 机械盘及其 USB 线/供电重新接到 128GB Studio（unit-mac-04），确认系统能枚举该盘后告知；先不要抹盘、格式化或添加备份目标，等待核验现有盘身份与数据。

> **2026-12-09 16:12 CST J03 最新读回：** 登记 Model UUID 仍挂载，原生 oMLX LaunchDaemon 与健康端点正常；认证目录报告 2 个模型、0 个已加载。尚不能证明生产服务中的外盘模型身份映射。12:30 源码核验未找到服务属主认可的内存认证 helper；12:38 预检也未建立符合 Decision 006 的可用内存门槛。未读凭据、发认证请求、加载模型、重启或改配置。下一步依赖服务属主提供并认可窄范围认证入口及内存测量合同；两项满足后，执行已批准的单次资格操作（最晚 2026-12-10 23:59 CST）。证据：[16:12 现役读回](../.omo/evidence/tracki-unit-mac04-j03-live-readback-20261209T1612CST.json)、[认证入口核验](../.omo/evidence/tracki-j03-existing-helper-source-audit-20261209T123011CST.json)、[预检](../.omo/evidence/tracki-j03-preflight-refresh-20261209T1238CST.json)。

> **2026-12-09 16:49 CST Fleet Ops 路径差异：** M4 最新 Fleet Ops 快照仍将 `unit-mac-04` 记为 `DOWN`，原因 `lab-connect errno=65`，SSH 别名解析至 `192.168.77.204:22`。随后从 unit-mac-03 只读连接该 LAN 地址和登记 Tailnet 地址 `100.106.3.109:22` 均成功；同一 Python `socket.create_connection` 到 LAN 端口也成功。SSH 请求到达远端 `collector-guard`，但直接 `hostname` 命令被其命令策略拒绝，因此这不构成 Fleet Ops 授权探针通过。现证据支持“采样时或采集上下文中的瞬时/路径差异”，根因未定；未运行采集周期、改 inventory、重启或改网络。见[现场读回](../.omo/evidence/tracki-unit-mac04-fleetops-path-mismatch-20261209T1649CST.json)。

> **2026-12-09 17:05 CST Fleet Ops 路径恢复读回：** M4 手动 SSH 配置中的 `Host unit-mac-04` 曾先匹配到 LAN 地址，覆盖 Fleet Ops 生成配置里的 Tailnet 路由；现仅将 unit-mac-03 该客户端别名改为登记的 Tailnet FQDN，保留严格主机密钥校验和 `HostKeyAlias 192.168.77.204`，显式 `unit-mac-04-lan` 别名仍指向 LAN。随后三轮自然采集（17:05:25、17:11:01、17:22:25 CST）均记录 `unit-mac-04 state=up`、`observation_result=success`、`fails=0`；最近一轮 `probe_ms=3113`。此结果提高了路径恢复的连续性证据，但不证明长期可靠性、独立网络冗余、外置 Model 盘模型映射或真实推理。第二、三轮 Fleet Ops 读数报告 oMLX `loaded_models=2`；与 16:12 直接读数 `loaded_model_count=0` 分开保留，不把它们解释为外置模型已验证。未修改 Fleet Ops 源码、inventory、服务或远端网络。修改前配置备份位于 M4 `~/.ssh/fleet-hub-lan.conf.pre-tailnet-20261209T085937Z`。见[首轮恢复读回](../.omo/evidence/tracki-unit-mac04-fleetops-tailnet-alias-recovered-20261209T1705CST.json)、[第二轮连续性补证](../.omo/evidence/tracki-unit-mac04-fleetops-tailnet-alias-continuity-20261209T1711CST.json)及[第三轮自然周期](../.omo/evidence/tracki-unit-mac04-fleetops-tailnet-alias-third-cycle-20261209T172225CST.json)。

> **2026-12-09 17:15 CST J02 隔离候选复核订正：** `/private/tmp/work-agent-task-isolation` 的当前三文件 SHA 与修复清单一致；最新 16:10 独立源代码复核为 `CLEAR / APPROVE`、无 HIGH/MEDIUM 源缺陷，较早 BLOCK 报告保留不改。修复清单报告定向 26 项、`project_check` 和 diff-check 通过，但本会话与该独立 reviewer 均未重跑测试。候选仍 default-off、未提交、未部署。Linux/systemd Bot 现场 drill 尚未执行；需单独授权并验收 UID/GID/补充组、特权 socket ACL、cgroup/资源限制、cwd/环境、输出/退出/取消/超时、systemd 管理器故障恢复及回退后，才可讨论部署或 Worker 准入。见[最新独立复核](</private/tmp/work-agent-task-isolation/.omo/evidence/task-isolation-supplementary-groups-code-review.md>)与[候选证据清单](</private/tmp/work-agent-task-isolation/.omo/evidence/task-isolation-fix-20261209/EVIDENCE.md>)。

> **2026-12-10 05:25 CST J02 管理入口与 live 隔离复核：** Fleet Ops `ssh_user=root` 的清单路径有效，使用已有密钥和严格 HostKey 校验成功管理 bot-02/03；此前 `xiamingxing` key 拒绝是账号不匹配。两台 `worker.service` 均以 root 运行、监听 `0.0.0.0:8080`，systemd-analyze security 为 9.6 UNSAFE，多个 sandbox 属性关闭；单位 LAN 上 MBP 对两台 `/health` 的 GET 均 200。此证明当前 LAN 可访问健康端点，不推断 WAN 暴露，也不构成正式 Worker 准入。未改配置、未重启、未发任务。需服务属主确认非 root 服务身份、允许写路径/凭据路径及维护窗口，再做隔离部署与独立停止/回退验收。证据：[J02 当前读数](../.omo/evidence/tracki-j02-bot02-03-root-ssh-systemd-and-lan-exposure-20261210T052505CST.json)；[B01/B03 状态请求](../../../Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/codex-to-agy/tracki-j02-bot02-03-root-ssh-systemd-and-lan-exposure-20261210T052505CST-005.json)。 2026-12-10 08:00 CST 复核仍为 root、0.0.0.0:8080、9.6 UNSAFE；持久化与凭据目录为 root:root 0700。健康字段 running/queued 是 null，不能视为空闲。属主须确认非 root 身份、读写路径与维护/回退合同。新回执：`.omo/evidence/tracki-j02-bot02-03-worker-current-readonly-20261210T0800CST.json`。

## 📋 2026-12-03 单位现场 TODO（2026-12-02 晚整理 · 方案见[网络体系 V6.3 优化方案](../docs/2026-12-02-FLEET-NETWORK-OPTIMIZATION-PLAN.md)）

| 优先 | 事项 | 现场动作与关键参数 | 完成后回写 / 后续 |
|---|---|---|---|
| **P1** | **排查 `unit-hv-04` (`285h-02`) 百兆退化**（12-02 实测 `nic1=100Mb`） | 检查 `unit-hv-04` 网线与交换机端口，更换六类线或改插 24 口 2.5G 核心交换机；顺手核查 A/B 与 `unit-hv-01/03` 迁至 2.5G 口 | 验收 `cat /sys/class/net/nic1/speed` ≥ `1000`（目标 `2500`） |
| **P1** | ~~**飞鱼星后台一次性配置与全面优化**（`http://192.168.77.1`）~~ **✅ 2026-12-03 11:15 已全部闭环** | ① 全部 8/8 在线 DHCP 终端原位设静态保留（共 10 条，含 B `unit-net-01` `.77.237`、交换机 `TEG2208D` `.77.201`、`unit-mac-01..04`、`unit-node-04`、`unit-nas-01`）；② 新增 11 条 LAN DNS（共 16 条，含 `ops.svc.unit.internal → .77.237` 与全站 `*.unit.internal`），UDP/TCP 全验通；③ 实测 4G/5G WAN1 抖动易误触公网 ping 切换，已将 WAN 检测与过严防火墙项回滚至稳态（保留 `SENDARP_ENABLE=YES` 与 `ENABLE_BLOCK_BROADCAST=YES`）；④ LAN1 DHCP 租期 60 分钟→1 天（`-1`）；⑤ 已同步 `fleet-ops` / `machine-anchors.json` / `ops_config.json` 中 `unit-studio-01` LAN 口径至 `.77.200` | 私有备份与回执见 `~/.local/state/work-agent/closeouts/20261203-volans-router-config/`（`router.ops-dns-after.dat`）；`ops.svc.unit.internal` 已激活并验通 HTTP 200 |
| **P1** | ~~**收窄 MBP `:3425`（magpie）监听**~~ **✅ 2026-12-03 11:25 已全部闭环**（`tencent-sh`/`aly` SSH 仅公钥 + `bwg2` 归档 + MBP `:3425` 收窄全部验通） | ① MBP `sh -c 'netstat -an -p tcp \| grep \.3425'` 实测仅听 **`127.0.0.1.3425`**（不再暴露 `*.3425` / IPv6）；② `tencent-sh` 与 `aly` SSH 仅公钥均双正一反验通；③ `bwg2` 已调为 `unregistered` 留档止噪 | P1 软件安全项已全部清零 |
| **P2** | ~~**自建 DERP 切换与 12 月撤收前置（W2）**~~ **✅ 2026-12-03 10:11 切换闭环，已可随时撤收旧机** | ① 定位并根治 `bd-bj`（`120.48.23.127`）百度云未备案 SNI TCP-RST 拦截：改为 10 年 IP 自签证书 + Tailscale `CertName: sha256-raw:...` 钉扎；② 同步修复 UM870 `ts-controlplane-proxy` 白名单漏 `derp-bj2`/`120.48.23.127` 导致的单位网 403；③ 给 Region 900（`tencent-sh`）补齐 `"STUNPort": 3478`；④ 实证 `tencent-light-01` `:3000` 仅为 2024 出厂 `Hello World` 示例（零生产依赖），已从 Tailscale `derpMap` 移除 Region 903，全网 21+ 在线节点零中断收敛至 `bd-bj` (901) + `tencent-sh` (900)；⑤ 更新 `fleet-ops` `derp_tls_check.py` 适配 IP 证书指纹拨测 | 可随时在云控制台释放/不续费 `tencent-light-01` 与 `bj-aly`（零业务影响）；ACL 前后像归档于 `~/.local/state/work-agent/closeouts/20261203-derp-and-tailnet-hardening/` |
| **P2** | **A 节点免密 `sudo` 物理控制台收口** | 在 A（`unit-ops-01`）本地接键鼠（或接入已有的 KVM-HI100）登录 `ops` 文本控制台，执行 `sudo -k -- /usr/local/sbin/work-agent-a-sudo-console apply`（带 15 分钟自动回退）；MBP 验新 SSH 与自然采样通过后在 A 控制台执行提示的 `confirm` | 私有回执与手动回退见 `~/.local/state/work-agent/closeouts/20261127-a-sudo-console.U0WM50YI` |
| **P2** | ~~**Tailnet 最小 ACL 收口与控制面高可用（W3 + L2/L4）**~~ **⚠ 2026-12-03 曾记录闭环；当前需重核** | ① **W3-1/W3-4**：25/25 常驻机关闭 KeyExpiry 并完成 25 台角色打标（`unit-mac-03` M4 Pro 主采集器双标签 `["tag:hub", "tag:inference"]`，`mbp-5-rex` 归 `tag:client-limited`，`unit-bot-05` PBS 归 `tag:storage`，3 台管理员终端不打标）；② **W3-2**：已撤销 `unit-node-04` 僵尸 `192.168.77.0/24` 子网宣告（回读 `null`）；③ **W3-3**：最小权限 ACL（最新 ETag `4120304c...`，含 `tag:ops→tag:hub:22`、`tag:hub↔tag:hub:22` 及 `tag:hub→autogroup:member/client-limited:22`），经官方 `/acl/validate` 双控与现场验收（MBP/M6/M4/UM870 正向全通，`unit-bot-03` 访问 `MBP/M6/M4/A:22、B:9443、PVE:8006、PBS:8007` 7/7 全被 Tailnet 层拦截，仅放行 DNS `:53`）；④ **L2+L4 抗 RST 双活控制面**：部署 `hk-vm ↔ UM870/A` 点对点 WireGuard UDP 底层隧道（`wg-tsproxy:51820`，实测连续 70+ 分钟 0 断连）+ A 节点（`.77.31:17890`）独立备代理（UM870 与 A 节点精确 20/20 双活分摊 + `--no-direct-fallback` + TCP Keepalive + `vm101/102` 接入 A 代理 + 2 分钟自愈守护 `ts-proxy-watchdog.timer`） 2026-12-06 20:38 CST 官方 API 最新只读策略 ETag 已不同于本行旧回执 `4120304c...`；当前显示 25 Grants、0 自定义人员组、10 个 tagOwner，且存在 `autogroup:admin` 通配访问。旧回执只证明当时切换和验收，不证明当前策略仍最小；待全量人员/Owner roster 与 grants 重新对账前，不能称现役 ACL 已完成最小权限。 | 前后像与回执见 `~/.local/state/work-agent/closeouts/20261203-w3-acl-rollout/`；换 2.5G 交换机验收脚本见 `fleet-ops/tools/verify_25g_cutover.py` |
| **P2** | **i9（`unit-node-04`）备用热点与恢复包演练**（✅ 12-03 实测 `extra_routes=[]`，已无生效的 `192.168.77.0/24` 子网宣告） | i9 本机当前只读复核：有线 `enp3s0` 经 `.77.1` 在线，Tailnet 在线但共用站点上游；`wlo1` DOWN。20:46 CST M4 权威维护报告显示 `compute-i9-01`（unit-node-04）为 active、采样 `DOWN`，样本年龄约 3.9 分钟；identity 回执 PASS 不能证明现场链路当前在线。X99 `unit-node-03` 是另一资产，勿混记。 MBP 本地权限为 `0600` 的无线资料文件已填 3 组 profile（不在台账或回执记录 SSID/密码），但尚未下发到 i9，也不代表热点当前可用。维护时接入与主路由上游独立的 Wi-Fi 热点，按现有 5 分钟自动回滚试点验断主链路、LAN/Tailnet 新连接、默认路由、DNS、恢复与回切；另择机用资料 U 盘实机演练 `20261202-i9-network-recovery.aZ2llR`。 | 详情见 [2026-12-02 韧性投产文档](../docs/2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) |
| **P3** | **家庭小米 NAS 顺手确认**（✅ M6 `fleet-ops` 已同步零漂移） | 回家顺手确认小米 NAS（`192.168.31.180`）供电/开机状态，决定是否作为 M6 的家庭 SMB 冷备目标 | 小米 NAS 无 SSH/Tailscale，仅可由 M6 走家庭 LAN SMB 挂载做加密冷备 |

### 后续中短期收尾备忘（W4–W6，按窗口推进）

- ~~**明早自动调度顺手回看**~~ **✅ 2026-12-03 11:00 双项实测 PASS**：① 今晚 `00:45` UM870 CT 110 PBS 快照 `bot-05-pbs:backup/ct/110/2026-12-02T16:45:01Z`（639 MB）PASS；② 今早 `05:20` M6 `com.work-agent.235h-config-backup` 首次自然运行 `LastExitStatus=0`，A/B 归档 `2026-12-03.*.tar.gz` 均已落盘 `~/.local/state/work-agent-235h-config-backup/`。
- **网络中长期演进（W4–W6）**（✅ **`ops.svc.unit.internal` 站内运维 HTTPS 入口已于 12-03 11:15 全链路激活**；✅ **W5-1 Cloudflare DNS-01 通配正式 Let's Encrypt 证书 `*.unit.fshwjw.top` 已于 12-03 16:34 部署至 B 节点 `ops.unit.fshwjw.top:9443` 及全部 4 台 PVE `pve/hv01/hv03/hv04.unit.fshwjw.top:8006`，5/5 原生绿锁 `HTTP=200, ssl_verify=0`，配套自动续期与 PVE 分发 LaunchAgent `com.work-agent.acme-renew` 每周一 `04:15` 运行；PBS `:8007` 因 UM870 `storage.cfg` 绑定固定指纹刻意保持原证不动**；✅ **W6 同站观测自治已于 12-03 16:49 闭环：A 节点 `fleet-ops-view` 已切至单位内网直连 M4 Pro `192.168.77.203`，`ops.unit.fshwjw.top:9443/readyz` & `/ops/summary` 实测 `source=unit-mac-03, stale=false, HTTP=200`；注：HawkUI 正在并发重构，后续可直接消费该原生绿锁摘要源，按需也可追加 `hawk.unit.fshwjw.top` 复用通配证书**）：① 有线宽带切主 WAN1、4G/5G 降备 WAN2 + 换 2.5G 核心交换机（验满脚本 `fleet-ops/tools/verify_25g_cutover.py` 已就绪）+ 235H A/B 与 3×285H 接通第二 2.5G 网口做 L2 `active-backup`；② 家庭 M6 部署第 3 套只读 CoreDNS 副本实现跨站 DNS 容灾；③ 择机清理 Cloudflare 已退役域名记录（`bwg2`/`vps`/`vps2`/`derp-light`）并为 PVE Web UI 启用 2FA。
- **存储、记忆与调度**（✅ **UM870 VM 101/102 每日 `01:30` 异机 PBS 备份 + `bot-05-pbs` 令牌收敛至 `DatastoreBackup` + 服务端 Prune/Verify/GC 已于 12-03 11:29 全部落地验通**）：① MBP 外置 Model 盘（1.83 TB）迁往 `unit-mac-04`（先切回 Docker 映像位置、核 32 条符号链接、安全弹出后接入验 oMLX）；② M6 共享记忆从 `unit-mac-02` 一致性 SQLite 副本回迁并验 MOS 召回；③ 单位 NAS 备份目录写权限按需开放；④ OMO 常驻调度器 `be1a900b` 窄范围发布并初始化生产队列。
- **主机与仓库小尾巴**（✅ 12-03 复测 `unit-studio-01` `mihomo`/`code-server`/`omlx` 凭据权限已全为 `600`，`studio-01` `proxy.zsh` 已 `unset` 死代理）：① MBP Tailscale CLI (`1.104.7`) / daemon (`1.104.5`) 择窗重启对齐；② `studio-01` root 级死代理 plist 与 `unit-studio-01` `code-server` A-D30 交互 sudo 遗留；③ 待 Codex `baf6` 会话收工后再同步一次最新 12-02 文档增量并清理旧 worktree/stash。

## 🔴 高优先（解锁被阻塞的流程）

- [ ] **1. 确认带网口随身 WiFi 型号与 LAN 地址能力**（见 #9b）：2026-10-20 用户已改选「随身 WiFi + 交换机」，360 P1 降为备选。独立出口、撤 MBP 临时 NAT 与 WISP 切换按 `docs/WISP-CUTOVER.md` 核准窗口、影响和回退后执行。
- [x] **2. bot-04/05 接线与装机窗口**：保留单位实验网的腾达交换机口 4–8 接线来源，先核实端口与目标设备，不把历史接线建议作为家庭接线指令；其余已登记节点不重复要求盘点。
  > **✅ 2026-10-21 完成：** bot-04(77.24) / bot-05(77.25) 已用 U 盘 Autoinstall 装机上线，**bot 池 5/5 全满**。2026-10-21 16:20 复测 5 台 TCP:22 全部可达，巡检无 bot-down 项。证据见 `tasks/PROGRESS.md` 与 `reports/PROJECT-STATUS-20261021-1600.md`。
  > ⚠️ **2026-10-21 变更（已执行，见 `tasks/PROGRESS.md` §C）：** preseed 预置文件 HTTP 服务已从 `--bind 0.0.0.0` 收紧到 **192.168.77.2**（单位实验网接口），tailnet / 家庭办公网 / loopback 均已断开（实测 000）。**装机必须从单位实验网内的机器下载预置文件**；若装机改在别处进行，需先 `bash scripts/preseed-http-bind.sh --rollback` 临时放开，装完再收紧。
  > **遗留：** `~/.localbrain-bot-expected-offline` 仍列 bot-03（注释称「已关机入机柜」），但该机现已可达 —— 该行已过期，掉线不再会被豁免，需删除。
- [x] **3. 手机推送配置（Bark）**：2026-10-20 核实 `.secrets/push-url` 未配置；当时巡检告警、每日简报及备份告警只覆盖 macOS 本地通知，手机推送尚无成功回执。
  > **✅ 2026-10-26 完成 [已验证]：** 用户提供 Bark 设备 key，`.secrets/push-url` 已写入完整 URL（权限 600，gitignore 不入库）。直连与经代理（`-x 127.0.0.1:7890`，即 `push_alert.sh` 实际出网路径）两次测试推送均 `{"code":200,"message":"success"}`；`push_alert.sh "验收" "链路通"` exit 0。**Ops Engine 的 Bark 通道与防抖早已就绪 ⇒ 巡检告警/每日简报/备份告警的手机推送即刻生效。**
  > **2026-10-21 决定：暂不配置**（用户当次明确指示，保留为待办）—— 2026-10-26 已解除。
  > **同期进展：** Ops Engine v0.2 的 Bark 通道已改为读同一份 `.secrets/push-url`（不再另设配置项），
  > 标准库实现、告警防抖 600s 就绪 —— **凭据一录入即生效，无需改代码**（本次已验证）。
  > **代价（原已确认接受）：** 巡检能发现故障但告警出不去 —— **已随本配置解除**。
  > **⚠ 2026-11-06 复核发现并已修复**：⚠ 那份 `.secrets/push-url` **只在 mini 上**（`/Users/xiamingxing/Project/work-agent/.secrets/push-url`，Oct 26 写入）⇒ ⚠ **MBP 上一直没有** ⇒ ⚠ MBP 侧的巡检/简报/备份告警**手机推送实际是断的**（只落本地日志）⇒ ⚠ 已按「两机同一份 .secrets」的既有模式（`pve-token` / `worker-token-*` 都是两台各一份）补到 MBP（权限 600 · `.gitignore` 第 1 行 `.secrets/` 覆盖 · 不入库）⇒ ⚠ 直连实测 `{"code":200,"message":"success"}` ⇒ ⚠ `runtime-guard` 的告警现在真能到手机（自检日志：`推送已投递（通道: bark=ok）`）。
- [x] **3b. DeepSeek 密钥轮换（P1，2026-10-25 登记自 fleet 深度检查）**：明文 `sk-7e07…` 存在于 `~/.claude/LIFEOS/USER/CONFIG/settings.user.json`（源头，在 dotfiles 仓内）· `~/.claude/settings.json`（生成物）· `~/.config/magpie/providers.json`（＋`.bak` 另有 3 把历史明文：`sk-iVW8S2…`/`sk-magpie…`/`sk-vfguar…`）· MBP 同名文件同步副本。
  > **✅ 2026-10-25 完成：** 用户在平台作废 `sk-7e07…` 并在 magpie 更新。Agent 终验 [已验证]：① 旧 key 平台侧已作废（`/v1/models` 实测 `Authentication Fails ****384b`）② magpie DeepSeek 条目用 `sk-7370…3176`（**另一把活 key**，实测返回模型列表 ✓——`sk-7370` 与 `sk-7e07` 是两把并存 key，前者未轮换且仍有效）③ magpie 占位符已换新（`phiv2qoa` → `ley2kibv`/`rs2wcv2n`，vault 脱敏在收敛）④ Keychain 临时条目已删 ⑤ MBP settings.json 已无旧指纹。
  > **遗留（低风险，不阻塞）**：源头 `settings.user.json` 与 providers.json 偶见 `sk-7e07` 竞态中间态（magpie 后台改写窗口）；`.bak` 里 3 把**其他服务**历史 key（kimi/magpie-key/openrouter 等，非 DeepSeek）——现行文件同款在用，属 magpie 正常存储非泄漏面。
  > drift 仍报 2 项「明文密钥」＝检测口径问题（`sk-` 前缀永远命中 magpie 自有 key 格式），**非泄漏**——见操作指引中的方案 A/B 讨论，待 dotfiles 侧裁决。

## 🟡 一分钟操作（安全加固）

- [ ] **4. PVE Web UI 开 2FA**：右上角 root → **TFA → Add TOTP** → 手机验证器扫码 → 输一次动态码 → 完成（SSH 不受影响）
  > **不必人在单位。** 2026-10-20 查证：PVE 的 TOTP 只能走 Web UI（`pveum user tfa` 只有 list/unlock/delete，API 无写入路径），但 MBP 常年在单位且连着实验网 → **你可以在家通过 Tailscale 隧道打开它**：
  > ```bash
  > # 在家里的机器上执行，然后浏览器开 http://localhost:8006
  > ssh -L 8006:192.168.77.10:8006 xiamingxing@100.68.80.44
  > ```
  > （PVE 是自签证书，浏览器会告警，点继续即可）
  > ⚠️ 别再配 **ServerChan**：脚本只认 Bark 格式（见 #3）
- [x] **4b. SSH 私钥设 passphrase** → ✅ **2026-10-21 归档为「不做」**（2026-10-20 已复核判定不是必须，此处正式出清，不再挂在待办里）。
  | 已有的防线 | 值 |
  |---|---|
  | MBP FileVault | **On** ✅（整机丢失时私钥是加密的） |
  | 私钥文件权限 | `-rw-------` (600) ✅ |
  | PVE SSH | `PermitRootLogin prohibit-password`（仅密钥） |
  | PVE 防火墙 | `policy_in: DROP` + 77.0/24 白名单 |
  | 私钥灾备 | PVE 上有 `recovery-key/id_ed25519_um870.bak` |
  | 依赖该私钥的作业 | **仅 `sync-backups.sh`（09:00）**；每日任务与巡检都是纯 curl，不受影响 |
  > **归档理由：** passphrase 真正多挡的只有「以你身份运行的恶意进程」一种威胁；而它有**打挂备份作业**的实际风险（`sync-backups.sh` 依赖该私钥），风险收益比不划算。
  > **不做就记住一条：** 私钥一旦丢失，用 PVE 上的 `recovery-key/id_ed25519_um870.bak` 恢复。若将来真的要做，顺序必须是 **先建用户级 ssh-agent → 再 `ssh-add --apple-use-keychain` → 再改 `~/.ssh/config` 的 `Host *`（脚本用裸 IP 调，单独 `Host um870` 段不生效）→ 最后才 `ssh-keygen -p` → 最后验证 `sync-backups.sh` 仍跑通**，缺一步就会打挂备份作业。（已用一次性测试密钥实测：密钥在 agent 内时 `BatchMode=yes` 下会走 `Offering public key: ... explicit agent`，不会提示口令）
## 🟠 需要你批准的动作（Agent 已备好方案，等你点头）

- [x] **14. VM101 出网被 PVE 防火墙全封 —— 已修复（2026-10-23 出口切换一并定稿）**（**P0，2026-10-21 发现 → 10-23 关闭**）
  > **✅ 2026-10-23 17:0x 切换执行完毕，出网实测恢复：** CPE-S01 随身 WiFi LAN 改 `192.168.77.1`
  > （浏览器自动化登后台改的）→ 网线入交换机 → `wisp-cutover.sh --apply --yes`（快照+防火墙备份先行）→
  > 双 VM 网关/DNS 切 `.1` → **每日闭环重跑 3/3 全绿**（fx/weather/browser-check 拿到真实数据）→
  > `wisp-verify.sh` VM 出网/NTP/转发全 PASS。
  > **执行中发现并修复一个脚本缺陷**：`--nameserver "77.1,223.5.5.5"` 逗号串被 cloud-init 渲染成单个
  > 字符串 → netplan malformed → VM 无默认路由。已在两台 VM 内重写 netplan（地址拆列表）+
  > 禁用 cloud-init 网络管理（长寿静态 VM 用手工 netplan 更稳）。
  > **101.fw 最终形态**：`policy_in: DROP` + 入站仅实验网 22/8080/icmp/123；出站开放（方案 A）。
  > 防火墙改动前有备份（`/root/fw-backups/rehearse-20261023100200/`，含快照回滚点）。
  > **剩余尾巴**：撤 MBP pf 残留规则需 sudo（见 B4 提示），转发已关、功能上 NAT 早已失效。
  > **⏸ 2026-10-21 决定：暂缓修复，等随身 WiFi 到货后与出口切换一并处理**（用户当次明确指示）。
  > **为何暂缓是对的（不是搁置）：** 出口切换（`docs/WISP-CUTOVER.md`）本来就要重定出向路径
  > （撤 MBP 临时 NAT、新增随身 WiFi 出口），届时 `101.fw` 的 `policy_out` 需要按新架构一次性定稿。
  > 现在改等于改两遍，且中途会开一个不属于目标架构的出向窗口。
  > **复查点：随身 WiFi 到货并确定型号后（见 #9b），立即回来做方案 A/B 选择。**
  > **已补齐的前置分析：** `docs/WISP-CUTOVER.md` §2.1 —— 本项是出口切换的**硬前置**，
  > 网关换成 `192.168.77.1` 也一样出不了网；含新拓扑下的候选 OUT 规则集与前置/收尾检查脚本
  > （`scripts/wisp-preflight.sh` / `scripts/wisp-verify.sh`）。
  > **暂缓期间的已知代价（明确接受）：** 每日闭环持续 3/3 失败，巡检持续 exit 1（唯一问题项即此）。
  > 这不影响引擎观测——引擎读的是节点可达性与资源水位，不依赖 VM101 出网。
  >
  > **✅ 2026-10-22 16:4x：改动来源已溯源定案（原「请确认是不是你做的」一问作废）。**
  > 2026-10-21 00:20:17 那次给 `101.fw` 加 `policy_out: DROP` 的改动，
  > **不是你在 Web UI 里的误操作，也不是任何脚本的批量配置**。证据链（全部 `[已验证]`）：
  >
  > | 证据 | 结果 |
  > |---|---|
  > | PVE 认证日志 | 00:19:56–00:20:08，6 个来自 `192.168.77.2`（**本 MBP**）的公钥 SSH 会话 |
  > | 密钥指纹 | `SHA256:xJJvohciNgadBRqo1akA0zewqPnH5h+6yUGg0Lu2UI0` = **本仓 `~/.ssh/id_ed25519_um870`** |
  > | 会话形态 | 无 TTY、秒级断开（64648/64652/64654/64655/64689/64694）→ 一次性命令，非交互式 shell |
  > | PVE `/root/.bash_history` | mtime 停在 **10-20 09:47** → 这次不是交互式 shell（否则会写 history） |
  > | pveproxy access.log | 全时段**零条 firewall 请求**（GET/PUT/POST 均无）→ **不是经 Web UI / API** |
  > | 同期 pveproxy | 有 PVE 仪表盘每 2 秒轮询、来自同一 IP → 当时本机浏览器开着 PVE 控制台 |
  > | 仓内 `scripts/security/harden-firewall.sh` | 是 **UFW**（bot/UM870）脚本，不碰 PVE，且 19:03 才入库 → 排除 |
  > | 同构先例 | mcode 会话里存在 `ssh um870 'cat > /etc/pve/firewall/cluster.fw' <<'EOF'`；cluster.fw mtime = **10-21 16:39**，含 sandboxvms IPSET 与 DROP 规则 → **同一手法** |
  >
  > **结论：这是本机上的一条 agent 线用本仓密钥直接写 PVE 防火墙文件造成的，不是你的手误。**
  > （写入命令原文在本机各 agent 会话面均已不可追溯：mcode / Claude Code / Codex / Gemini /
  > Copilot / Grok / Factory 全检索过，只命中 10-21 的调查文本，无原始写入命令 —— 不编造更细的归因。）
  >
  > **方案定性随之改变：这是误配，不是有意加固 → 方案 A（恢复默认）是正解。**
  > 理由：既然 `policy_out: DROP` 从来不是一次有意的安全决策，恢复**已记录在案的 10-20 之前状态**
  > 比新造一份 OUT 白名单更保守；方案 B 的白名单若不全，任务照样超时（`docs/WISP-CUTOVER.md` §2.1 已警告）。
  > `scripts/wisp-cutover.sh` 已把方案 A 设为默认，方案 B 用 `--keep-policy-out` 切换。
  >
  > **⚠️ 仍不能单独只改 101.fw（这一点比原来更硬）：** 单独去掉 `policy_out: DROP` 后，
  > VM101 出向虽放开，但**第二层 NAT 仍断**（en10→en11），VM101 依旧没有出口；
  > 而一旦有人临时修好 MBP NAT（"临时续命"路径），VM101 就会**经单位办公网出网** —— 正是要避免的跨域通路。
  > 即单独改会制造「出向已开、出口未通」的半开状态，且堵着的那层一旦被绕过就跨域了。
  > **正确顺序：WISP 切换（网关直指 77.1）→ 定稿 101.fw → 最后撤 MBP NAT。**
  > **已备好明早的执行包：`scripts/wisp-cutover.sh`（默认 dry-run，只打印将要执行的动作）。**
  >
  > **✅ 2026-10-23 10:20 预演发现并已修**：用 PVE 自己的解析器做零副作用真预演，抓出候选 OUT 规则集里
  > **8 处 `-destination` 全部无效**（PVE 认的是 **`-dest`**）—— PVE 对无法解析的规则**只 warn 并丢弃**，
  > 于是「配置看起来生效、实则 OUT 白名单一条都没进去」，而 `policy_out: DROP` 还在，
  > 表现与没加白名单完全一样。**若直接上线，切换会半失败**（网关改了、VM 起了，VM101 出向仍全封），
  > 现场会误判成「随身 WiFi 不行」。
  > **已修**：`docs/WISP-CUTOVER.md` §2.1 与 `scripts/wisp-cutover.sh` 的 `-destination` 全部改 `-dest`；
  > 新增 `scripts/security/pve-fw-validate.sh`（用 PVE 解析器校验候选 .fw，零写入，有告警即退出码 1），
  > 并接成 `wisp-cutover.sh` 第 3 步的**硬闸** —— 校验不通过就一个字节都不写。
  > 详见 `docs/WISP-CUTOVER.md` §2.4 与 `tasks/PROGRESS.md`「2026-10-23」段。
  >
  > **⚠️ 2026-10-22 补充：还有第二层阻断，此前未记录。** MBP 的临时 NAT 规则
  > `nat on en10 from 192.168.77.0/24 to any -> (en10)` **双向硬绑在接口名 en10 上**。
  > 2026-10-22 15:13 实测：en10 接口已不存在（同一物理网卡现为 en11，硬件端口 `USB 10/100/1G/2.5G LAN`），
  > 规则静默失效 —— VM102 也随之出网 000（今日 08:00 它还成功，因当时 en10 尚在）。
  > **即「每日闭环成功率」随 MBP 物理位置和网卡编号漂移，不能当稳定健康信号。**
  > 详见 `docs/WISP-CUTOVER.md` §2.2、§2.3；诊断脚本 `scripts/mbp-nat-anchor.sh`（只读，退出码 1 = 前置条件不满足或不可判），
  > 完整变更单见 `docs/MBP-NAT-ANCHOR.md`。
  > **但请先看 §2.3 的红线提示**：这条 NAT 把实验网经**单位办公网**出网，修好它等于恢复跨域通路，
  > 须单独批准；正解是随身 WiFi 切换后整层撤除。
  >
  > **现象：** 今日 08:00 每日任务 3/3 全失败，三个错误都是出网超时。根因是 PVE 的 `/etc/pve/firewall/101.fw` 里有 **`policy_out: DROP`** 而 `[RULES]` 中**一条 OUT 规则都没有** → VM101（77.11）出向流量被全封（ARP 正常、入向 SSH 正常、出向 ICMP/TCP 全断）。`102.fw` 未受影响。
  > **改动来源：** 该文件 mtime = **2026-10-21 00:20:17**；PVE 日志显示 **00:19:56 有一次从 MBP(192.168.77.2) 发起的公钥 SSH 登录**，用的正是本线密钥 `local-brain-um870`。MBP 上**没有** 00:19 的定时任务 → 是一次交互式会话。**是不是你或另一条线在那个时间点做的？请确认** —— 这直接决定选哪个方案。
  > **方案 A（若 `policy_out: DROP` 是误配）：** 去掉 `101.fw` `[OPTIONS]` 里的 `policy_out: DROP`，恢复 10-20 之前的行为。
  > **方案 B（若是有意加固）：** 保留 `policy_out: DROP`，在 `[RULES]` 显式补 `OUT ACCEPT`（到 MBP NAT 路径 + DNS 53）。
  > **两个方案的回滚与验证相同：** 先 `cp -a /etc/pve/firewall/101.fw /root/101.fw.bak-<stamp>` → 改 → `pve-firewall reload` → 验证 VM101 `ping 192.168.77.2` 通、`curl https://quotes.toscrape.com` 得 200、重跑 `scripts/daily_jobs.sh` 得 3/3 ok、巡检 exit 0 → 回滚则还原备份再 reload。
  > ⚠️ 改 PVE 防火墙是仓库明文红线，**未获你逐项批准前我不执行**。另外：本故障暴露了「巡检能发现但告警只到本机通知」的问题（`.secrets/push-url` 未配置，故障从 00:20 潜伏到 08:00），与 #3 的 Bark 配置是同一件事的两面。
- [ ] **11. vmbr1 沙盒网迁移**（把两台执行 VM 从管理网挪到隔离沙盒网）—— 步骤已写完：`docs/VMBR1-MIGRATION-RUNBOOK.md`
  > 动 `/etc/network/interfaces`、PVE 防火墙、VM 网卡与地址，属 **R3 高风险**，按 `local-brain-agent-handoff-v4/docs/06-SECURITY-APPROVAL.md` 必须逐项批准。
  > 三个阻断项已查明（详见 runbook §2）：ipset 写死旧 IP / VM 级 .fw 放行源 / **MBP 缺静态路由导致流量走单位办公网网关**。
  > ⏸ 与出口切换的合并方案**待出口设备定下来再定**（见 #9b）—— 原计划的 360 P1 可能不用了
- [x] **12. git 历史改写** → **2026-10-20 决策：不做。** 理由：①仓库是私有的 ②泄露的那条口令**已轮换作废**（连同 5 台共用的那个），即便从历史里翻出来也无法认证任何机器 ③`origin/main` 当前版本已无明文 ④改写要 `git filter-repo` 动全部 SHA + force push，不可逆且可能影响你其他克隆
  > **2026-10-21 实测订正（结论不变，理由更准）：** ①历史提交 `561cac9` / `4d388a9` **确实含明文预置口令**（上一轮「零残留」只覆盖工作树，git 历史仍可检出）；②**删除远端分支不能消除暴露**——删分支后 `git fetch origin 64a913d` **仍然成功**（GitHub 允许按 SHA 拉取未引用对象，至 GC 前有效），本次已删除的 3 个分支即属此类；③安全前提因此是「**口令已作废**」而非「分支已删」或「历史干净」，该前提成立（5 台 bot 已各自 24 位独立随机口令，5 个 `.seed` 内的旧口令哈希与当前口令**逐条不匹配**）。
  > **残留风险：低但非零** —— 暴露的是已作废口令；唯一实际危害是旧口令格式可被猜测并复用于**未来新装机**的设备，故 `.seed` 必须在装机后作废或重写。留档即可，无需再动。

- [ ] **15. 单位 UOS 办公电脑的接入意向**（2026-10-22 用户问起；仓内已有档案，无新授权）
  > **现状（`04-ASSET-INVENTORY.csv:15`）**：`office-uos-01` / 单位业务网 / 架构**疑似 LoongArch**（待 `uname -m` 核）/
  > 版本、地址、内存、磁盘、工具链**全部待核** / `uos_readonly_audit.sh` **从未执行过**。
  > **仓内既有立场（9 处文档一致，非临时判断）**：不映射、不与本体系连通；禁止连接个人实验网/云端读取业务资料；
  > 禁止不经批准建立路由/桥接/NAT/代理/Tailscale 出口；仅作「单位业务域中经授权的独立执行节点」。
  >
  > **需要你先回答三问（决定后续路径）：**
  > 1. 「连接」具体指哪种？**纳管观测** / **在单位用它干授权的活** / **只是盘点它是什么**？
  > 2. 单位给的**正规通道**是什么？跳板机 / 单位 VPN / 只能物理到机器前？
  > 3. 你打算用它**做什么**？若是「用它的能力」，最省事也最不越界的形态是
  >    **让它作为单位域内的独立执行节点**（活在那儿干、结果留在那儿）。
  >
  > **Agent 可立刻做、零授权**：把 `uos_readonly_audit.sh` 整理成可直接拷过去的清单 + 结果回填模板，
  > 你获单位许可后在**那台机器本机**跑一遍、输出贴回来，我据此把台账里的「待核」全部填实
  > （架构/版本/内存/磁盘/工具链）并给出 LoongArch 兼容性结论。**不需要从本机连过去。**
  >
  > **若选「纳管观测」**：需先解决三件事 —— 单位书面许可；跨域红线（与 §11/#9b 的出口方案绑定评估）；
  > 以及 LoongArch 上工具链重建（现成 x86_64 二进制不可直接用）。
  > **现状前提（2026-10-22 16:00 复测订正）**：MBP **当前已在单位网路上** ——
  > 单位网卡的接口名已从 `en10` 漂成 `en11`，地址 `192.168.17.248`，且是默认路由出口。
  > 但 **UOS 的地址至今未知**（台账「待核」），所以「UOS 可不可达」当前卡在「不知道它在哪」，
  > 而不是「怎么连过去」—— 这正是盘点要解决的问题。

- [x] **16. bot-05（192.168.77.25）曾整机掉线 8 小时 —— 已恢复、自启正常；它其实是 PBS 备份宿主**（2026-10-22 08:36 → 16:38，P3）
  > **✅ 2026-10-25 结案（用户拍板：意外掉的）**：非有意关机 ⇒ 登记供电/网线观察项 ——
  > `en8` 侧 USB 网卡 `ierrors` 历史累计约 **343 万**（3 秒采样无增长，但**下次掉线或 ierrors 再涨需查线缆/供电**）；
  > 温度已排除（最后读数 70°C，远低于 80/90 阈值）；断电恢复后 PBS 自启正常（开机后 11 秒）。
  > ⚠ **结案保留的关键事实**：那 8 小时＝**备份服务器整机不可达**，且 **PBS 无异地副本**——
  > 「存储是全局最脆弱环节」再添一条实证（缓解：PBS 当时无作业指向它，无备份可漏）。
  > **不动 `~/.localbrain-bot-expected-offline`**（那是「有意关机豁免」机制，意外掉线应保持告警敏感）。

- [x] **17. kems 蒸馏链：补调度 ＋ 定义产物回流**（2026-10-22 实测发现，属方案 W1 ② 的真缺口，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.6）
  > **✅ 2026-10-25 调度已补（用户授权「依次推进」）：** mini crontab 新增 **3 条**（04:35 `kems-pipe-accept.py` 全链验收重算 · 04:45 `kems-follow.py --domains all` R1-R8 校验 · 04:50 `kems-frontmatter.py --domain work-weijian` 治理），日志 `~/.local/log/kems-daily.log`，改前 crontab 已备份 `/tmp/cron_backup.txt`。三条命令全部 `/usr/bin/python3`(3.9) 实测可跑（accept 冒烟 `total=12, pipe_fails=0` 落日志）。
  > ⚠ **原 crontab「35 条」读数已过期**：2026-10-24 起被换成「hub-only 4 条」（drift-check/clash-speed×2/anchor 巡检）—— AGENTS.md 快照滞后，加调度的动作没有覆盖任何条目（备份核对 4+3=7 条）。
  > **回流仍未定义（保持未做）**：`kems-follow.py:163` 显式排除 `_knowledge` 不扫的结构问题归 omostation 侧；且 `kems-pipe-accept.py:26` 的 `ASOF` 是**硬编码常量** `"2026-10-09"`（每次重跑不滚动）⇒ `kems_pipeline_probe` 的 `asof` 读数仍显示过期 —— 这是**上游脚本缺陷**，已登记此条不修（改动落 omostation 仓）。
  > gate=ALERT 为「真实逾期信号」（控制面停更 14-16 天），非管道失败 —— 调度跑起来后 ALERT 是否消除取决于**控制面有没有人更新**，蒸馏链只能报告不能代替写作。

- [x] **18. 卡片系统恢复成「活的燃料」：回灌 SSOT ＋ 补两侧调度 ＋ 修不清陈旧**（2026-10-23 实测发现，是 A3 主环「周回顾」的**第 4 个前置**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.10）
  > ⚠⚠⚥ **2026-10-26 订正（§5.106）**：本条「回灌前先算清代价」用的那个预演工具，
  >   **有一条判据在真实系统上永远测不出来** —— ⚠ **真实迁移器逐行打戳（秒级）⇒ 导入 392 张必然跨秒
  >   ⇒ `updated_at` 必然多个取值** ⇒ ⚠ **旧的「假新鲜 = 不同取值只有 1 个」口径永远不成立**
  >   ⇒ ⚠⚥ **而工具的 `created_before_import_stamp` 在跨秒时会报 0**（那是【没量到】，不是【没有】）
  >   ⇒ ✅ **工具侧已修**（`stamp` 取 max ＋ 口径订正 ＋ 确定性回归测试，work-agent 本波合入）
  >   ⇒ ⇒ ⚠ **但这不改变已落库的事实**：**392 行的「假新鲜」缺陷仍在**（下面那条三缺陷清单里的第 1 件）
  >   ⇒ ⇒ ⚠ **「修复落 omostation 仓」那三件不在本波授权范围**，且**第 1 件（假新鲜）现在已经是实物事实**。
  >
  > **✅ 2026-10-26 第 1 件「回灌 SSOT」已完成（用户点头，Agent 建议①先回灌不改代码）：** 备份 `/tmp/cards.db.bak-pre-migrate-20261026` 后执行 `cmd_migrate`：**Imported 392 / skipped 17**，与 §5.37 预演逐项一致（纯新增 0 冲突）。验收 [已验证]：SSOT 2→394 行 · 孤儿 392→**0** · **裁决链 UNREACHABLE → REACHABLE（周回顾 10/10 可见，覆盖率 1.0）** —— 环 I「走一次真实裁决」的第一步解锁。card_history 392 行全是导入行（探针判据正确区分：**裁决回执 = 0**）。三缺陷按预演保留（假新鲜/假绿/域边界，修复落 omostation 仓）。**剩三件未做**：补发布侧调度 · 补创建侧调度 · 修 `cmd_generate` 不清陈旧。
  > **✅ 2026-10-28 ②③「补两侧调度」完成（用户拍板两侧都开）：** mini crontab +2 条（05:20 `cards generate` 发布侧 ＋ 05:50 `mof-enforce` 创建侧，日志 `~/.local/log/cards-daily.log`，改前 crontab 备份 `/tmp/cron_b2.txt`）。两侧冒烟实测 [已验证]：generate 视图 **394→396**；mof-enforce 造 **2 张** DEBT-ENFORCE 新卡落库（当前存量违规 9 个，同日同资产幂等去重）。探针复核：**两侧调度均被检出 · SSOT 与 md 视图一致（0 孤儿）**。⚠ mof-enforce CLI 带「已弃用请用 cockpit」警告但功能完好。**④ 修 cmd_generate 不清陈旧仍未做**（落 omostation 仓）。
  > **✅ 2026-10-28 ④「修不清陈旧」以本仓方案完成（不动 omostation 源码——那边 detached HEAD + 24 dirty 是并行会话现场）：** 新增 `scripts/cards_prune_orphans.py`（只删带 `cards generate` 生成标记且 SSOT 已无对应行的 md；手写卡/README 永不删；删前留名册 `_pruned-orphans.txt`；干跑默认）。首跑实测：**清 31 个**（全是 8–9 月旧 DEBT-ENFORCE 生成物残留）→ 探针复核 **「可见记录与 SSOT 一致」✓、最新 mtime 0 天前**。挂 cron 05:30（generate 后 10 分钟）。**#18 四件事全部闭环。**
  > **实测结论 `[已验证]`**：`~/Documents/@驾驶舱/CARDS/` 有 **408** 张卡片 md，
  > 最新 mtime 停在 **2026-09-17**（停更 **35 天**）；而每张卡头都自报
  > 「SSOT 在 `data/cards/cards.db`」—— 那个库**只有 2 行** ⇒ **392 张孤儿记录**
  > （SSOT 里已经没有它们了）。**产出链上有三处断点**：
  > ① **创建侧无调度** —— 唯一还在写库的 `projects/ecos/src/ecos/ssot/tools/mof-enforce.py:253`
  > 无 cron 也无 launchd；② **发布侧无调度** —— `cards generate` / `cards daemon` 同样 0 条；
  > ③ **发布侧不清陈旧** —— `cmd_generate` **只写不删** → 孤儿 md 永远留盘。
  > 外加：**卡片审计从未审计过任何东西** —— `omo_audit_cards.py:22-26` 的 3 个候选路径
  > **全不存在**（真库由 `omo_cards.py:23` 的 `parents[4]` 推导）。
  >
  > **需要你点头的四件事（按顺序，前两件有写操作）**：
  > 1. **回灌 SSOT** —— `omo_cards_migrate.py` 的 `cmd_migrate` 把 392 张孤儿导回库
  >    （**写 SSOT**；需先确认与现有 2 行 `DEBT-ENFORCE-*` 的冲突处理）。
  >    ⚠ **2026-10-23 再订正（§5.23）**：这件事**不只是「让燃料变新」，是「让裁决通道通」** ——
  >    实测**周回顾选出来的 10 张卡，裁决写方一张也看不到**（读 md 视图 vs 写 SQLite SSOT，
  >    **交集 = 0**），而 `omo_cards update` 查不到 id 就 `Card not found` ⇒ 返回 1
  >    ⇒ **裁决这一步现在必然失败**。**不回灌，「走一次真实裁决」连第一步都迈不出去**
  >    （哪怕裁决人、回执、署名全都齐了）。
  > 2. **补发布侧调度** —— 一条 cron 定期跑 `cards generate`（**写 md 视图**）。
  > 3. **补创建侧调度** —— 让 `mof-enforce` 之类定期造卡（**写库**）。
  > 4. **修 `cmd_generate` 不删陈旧文件**的缺陷（否则孤儿会再攒一轮）——
  >    **落在 omostation 仓**，那边当前 39 条 dirty、落后 origin/main 114 commit → 需先协调。
  >
  > **Agent 可立刻做、零授权**：只读盘点已做完（`scripts/card_records_probe.py`，
  > **118 项合同测试、变异 57/57 抓住、已接 CI**）。
  >
  > **✅ 2026-10-23 沙箱预演（§5.37）—— 你的点头单子从此是**实测过的**，不是推导的**：
  > 在 **SSOT 副本**上真跑了一遍 `cmd_migrate`（生产库全程 0 写入，两道守卫复核过）：
  >
  > | 读数 | 实测值 |
  > |---|---|
  > | **实际导入** | **392 张**（`.md` 410 个 ⇒ README 1 · 无 id 1 · 重复 id 16 行被跳过 ⇒ skipped 17） |
  > | **覆盖既有回执** | **0 张**（新导入的行 ∩ 既有 2 行 `DEBT-ENFORCE-*` ＝ **0**）⇒ §5.23 那个「冲突处理」遗留问题**实测不存在** |
  > | ⚠ **`card_history`** | **0 → 392 行**，但 note **全是 `imported from v1`**（一个常量）⇒ **批量导入不是裁决回执** |
  > | ⚠ **卡片新鲜度** | 392 张的 `updated_at` **只有 1 个不同取值**（＝导入时刻）· 其中 **377 张**的创建时间早于它 ⇒ **陈旧卡会看起来是新的** |
  > | ⚠ **没落库的字段** | `description` · `author` · `author_alias` · `author_id` · `last_reviewed` · `owner` —— ⚠ 这 6 个字段**根本不在 `cards` 表的 15 列里**（不是「写了但清空」）；`summary` 则是 **392 张全空** |
  > | ⚠ **域边界** | 导入后域分布 `meta` 354 · `infra` 13 · **`family` 11** · `ai-research` 6 · `opc` 3 · **`personal` 2** · `shared`/`vault`/`creative` 各 1 ⇒ **家庭域 11 张 ＋ 个人域 2 张会进大脑 SSOT**，而卡上**没有 `data_class`** 可区分 |
  > | 导入后 status | `identified` 303 · `closed` 47 · `planned` 26 · `active` 10 · `in_progress` 5 · `published` 1（`planned` 的 42 − 16 ＝ 26，差的 16 张正是重复 id 被跳过的那批） |
  >
  > ⇒ **点头前要修的三处**（每处都能单独修、单独验证）：
  > **① 假新鲜** —— `cmd_migrate` 的 `updated_at` 写导入时刻 ⇒ 应取卡自己的 frontmatter；
  > **② 假绿** —— `card_history` +392 行而 note 是常量 ⇒ 判「有没有裁决回执」时**必须排除 `imported from v1`**；
  > **③ 域边界** —— 回灌器**不写 `data_class`** ⇒ 家庭域 11 张 ＋ 个人域 2 张会混进大脑 SSOT 且不可区分。
  >
  > ⚠ **生产 `cards.db` 至今是 2 行、`card_history` 0 行、`-wal` 0 字节** —— 预演与读取全程没有写它。
  > **在你点头前不会写 SSOT、不会动 crontab。**
  >
  > ⚠ **本波同时修掉了预演脚本自己的一个盲区**（§5.37 ⑥）：生产库是 **WAL 模式**，
  > 而取副本与守卫②都用 `immutable=1` 读 ⇒ **看不见 `-wal` 里未 checkpoint 的行**
  > ⇒ 副本会少行、守卫会瞎 ⇒ 已改成 **WAL 感知**（`mode=ro`）。
  > ⇒ **所有读数与修之前完全一致**（这次修复只改变了「读的是不是同一个库」，**没改结论**）。
  > ⚠ **诚实披露**：WAL 感知的读会**刷新** `cards.db-shm` 的 mtime（`cards.db` 本体 mtime 未变、
  > **不写任何行**）—— 这是读操作的副产物。
  >
  > **守卫不是注释**：预演脚本 **24 项合同测试 ＋ 变异 13/13 全部被抓住**（含「守卫①恒为真」
  > 「守卫②恒为真」「守卫②少查一项」「守卫读的是过期镜像」四类**安全件**变异）。

  >
  > **⚠ 2026-10-23 实测「点头之后会发生什么」（§5.34，探针只读推导，**未执行回灌**）**：
  >
  > | 读数 | 值 |
  > |---|---|
  > | **实际会导入** | **392 张**（`.md` 410 个 ⇒ README 1 · 无 id 1 · 重复 id 16 行被跳过） |
  > | **与现有 2 行 `DEBT-ENFORCE-*` 的 id 交集** | **0** ⇒ **纯新增，不会覆盖** ⇒ ✅ **「冲突处理」这个遗留问题实测不存在** |
  > | **周回顾批次裁决可见** | **0 张 → 10 张**（今天 0% ⇒ 回灌后 100%）—— **真的** |
  > | ⚠ **`card_history`** | **0 → 392 行**，但 note 全是 `imported from v1` ⇒ **批量导入不是裁决回执**（假绿） |
  > | ⚠ **卡片新鲜度 `updated_at`** | 全部写成**导入时刻** ⇒ 392 张**陈旧卡**看起来是新的（假新鲜） |
  > | ⚠ **被丢掉的字段** | **6 个**：`author` · `author_alias` · `author_id` · `description` · `last-reviewed` · `owner` ⇒ 摘要全空、复习新鲜度丢失 |
  > | ⚠ **域边界** | 卡上 **16 个**字段里**没有 `data_class`**、回灌器写的 **15 列**里也没有 ⇒ SSOT 的唯一域标记是 `domain`（`family` **11** · `personal` **2** ⇒ **家庭域卡会进大脑 SSOT 且不可区分**） |
  >
  > ⇒ **你的点头因此从「回灌 SSOT」变成一张有内容的单子**（**三处可分别修的缺陷**）：
  >
  > **① 假新鲜** —— 要么接受，要么**先修 `cmd_migrate`**（`updated_at` 改取 frontmatter 的
  > `last-reviewed`/`created`）—— 落 omostation 仓，**需窗口**；
  > **② 假绿** —— 回灌后 `card_history` 有 392 行，**但没有一条是裁决回执**
  > ⇒ 判据必须**排除 `note='imported from v1'`** 才不算假绿；
  > ✅ **2026-10-23 探针侧已修（§5.46）** —— `card_records_probe` 现在把回执拆成**四个数**：
  > **总行数 / 导入行 / 真正的裁决回执 / 署了名的**（＋ note 分布）
  > ⇒ **回灌之后它会直接报「导入行 392 · 裁决回执 0」**，不会再把导入行冒充裁决回执。
  > ⚠ **但那 392 行本身还在** ⇒ **回灌器那侧要不要改，仍在你点头的范围里**。
  > **③ 丢字段 ＋ 域边界** —— 要么接受，要么**先给卡补 `data_class` 并让回灌器写这一列**
  > ⇒ **这是两处改卡 ＋ 一处改回灌器**，都落 omostation 仓。
  >
  > **Agent 的建议**：**分两步走** —— ① 先只回灌**不改代码**（拿到「裁决通道真通」这个事实，
  > 把环 I 的分子解锁），② **紧接着**修 `cmd_migrate` 的 `updated_at` ＋ 回灌器写 `data_class`，
  > 并**把 `card_history` 的判据改成排除 `imported from v1`**。
  > ⇒ **这样你点头的那一下，拿到的是真收益（通道通）而不是三个假读数。**

- [x] **19. 周回顾口径裁决：这一周该看哪几类卡片**（2026-10-23 实测发现，是 A3 主环的**规则缺口**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.11）
  > **实测结论 `[已验证]`**：周回顾要裁决的是**事项**不是**卡片** —— 15 张在动的卡
  > 其实是**几件事**，此前没有任何读数能回答。探针实测三个口径：
  >
  > | 口径 | 类型范围内 | 合并疑似同项后 |
  > |---|---|---|
  > | **A（默认）** `debts+tasks+deliverys` | 10 张 | **6 件事** |
  > | **B** 加上 `habits` | 12 张 | **7 件事** |
  > | **C** 全类型 | 15 张 | **10 件事** |
  >
  > **✅ 2026-10-27 落地完成：** 口径 B（§5.33 已拍板）的探针默认值已切换
  > （`REVIEW_TYPES` ＋合同测试钉住 ＋ AGENTS.md 登记行同步）—— 回灌完成后裁决链 REACHABLE，
  > B 口径从此不只是「数字」而是**实际行为**。实测 B 口径：12 张 → 合并后约 **7 件事**。
  >
  > **另需你知道的一条规则边界**：去重是**词面**信号，不是语义判断 ——
  > 「双架构统一并入 Workspace P53」与「双架构模型统一路线图」多半是同一件事，
  > 但公共子串只有「双架构」3 字 ⇒ **探针判不出**。**疑似同项只能当线索，不能当结论。**
  >
  > **✅ 已落定（2026-10-23，§5.33）**：**采用口径 B（`debts+tasks+deliverys+habits`，12 张 → 7 件事）**。
  > **依据**：A 与 B **只差一件事** —— `SIGNALS 人类信号每周写入`（一个**周仪式**）；
  > 「排除 habits（不算本周的活）」这个理由**对债务/任务/交付成立，对周仪式不成立** ——
  > **周回顾恰恰是每周仪式该被检视的地方**；而 C 会把「域依赖图可视化」「域冻结机制」
  > 这类**还没立项的念头**混进来。
  > **可推翻**：改口径只需改探针默认（**一行**）＋ 收敛 §5.11 的表 —— **代价极低，所以这个决定不锁死**。
  > ⚠ **探针默认值仍是 A**，改到 B **随 W1 第 0 步一起做**（主环还不存在，现在改**只改数字不改行为**）——
  > 所以 §0.1 / §7 里那些「10 张卡」**仍是 A 口径的实测**，不是矛盾。

- [x] **20. 卡片回执链：让 4 个写方记回执 ＋ `changed_by` 要不要署名**（2026-10-23 实测发现，是 W1「一条可机读回执」这条验收线的**前提**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.12）
  > **实测结论 `[已验证]`**：回执的载体是现成的 —— SSOT 的 `card_history` 表
  > （`old_status → new_status` ＋ `changed_at` ＋ `changed_by` ＋ `note`）。
  > 但这条链**四处全断**：
  > ① **写**：**6 个生产写方里 4 个绕过回执** —— `mof-enforce.py:266` / `mof-audit.py:173` /
  >    `audit_unified.py:239` / `opc-product-pipeline.py:40` 全是裸 `INSERT INTO cards`；
  >    只有 `cmd_create` 与 `cmd_migrate` 走 `_record_history`；
  > ② **存**：`card_history` **0 行**；
  > ③ **读**：5 处读方，**1 处是死读方**（`omo_audit_cards.py` 找不到库 —— §5.10）；
  > ④ **辨**：`changed_by` **从未被写入**（`_record_history` 的 INSERT 只写 5 列）→ 永远取默认 `'cli'`。
  >
  > **要紧的一句**：`card_history` 0 行**不是「还没裁决过」，是「写方绕过了它」** ——
  > 两者在读数上长得一模一样。而绕过的 4 个里有 **3 个正是自动造债的**
  > （`mof-enforce` / `mof-audit` / `audit_unified`）——
  > **卡库里最吵的那批债卡，恰恰是最没有回执的一批。**
  >
  > ⚠ **2026-10-23 再订正（§5.23）**：**回执机制本身是好的** ——
  > `omo_cards.py:357`（`cmd_update` 里）**确实**在状态变化时写 `_record_history`。
  > 真正的问题是**另一件**：**周回顾选出来的那 10 张卡，裁决写方一张也看不到**
  > （读 md 视图 vs 写 SQLite SSOT，**交集 = 0**）⇒ `cmd_update` 查不到 id 就
  > `Card not found` ⇒ 返回 1。
  > ⇒ **所以「回执链断在写」这个结论要再精确一层**：不是回执坏了，
  > **是它写的那张表里没有周回顾要裁决的卡** —— 回灌 SSOT（#18）之前，
  > **回执这一环根本轮不到触发**。修 #20 的前提是修 #18。
  >
  > **需要你拍板两件事**：
  > 1. **要不要让这 4 个写方改走 `_record_history`？** —— 改 **omostation 仓**（3 个文件 ＋
  >    1 个脚本），那边当前 **39 条 dirty、落后 origin/main 114 commit** → **需与另一条会话协调**。
  > 2. **`changed_by` 要不要真的署名？** —— 表里**已经有这一列**，只是没人写。
  >    若要署名，还要定「周回顾裁决人」写成什么（人名？`weekly-review`？）。
  >    ⚠ 署名会牵出**谁有权改卡片状态**的问题 —— 这一条我建议**先只加参数、默认仍写 `cli`**，
  >    把口径留到你第一次真跑周回顾时再定。
  >
  > **Agent 可立刻做、零授权**：只读体检已做完（`scripts/card_records_probe.py` 的
  > `receipt_chain` 段 ＋ `adjudication_fuel` 段 ＋ `--fail-on-broken-receipt` 退出码 6；
  > **118 项合同测试、变异 57/57 抓住、已接 CI**）。
  > **在你点头前不会改 omostation 仓的任何文件。**

- [ ] **21. 双网关共用 `AETHERFORGE_API_KEY` —— 换成分机两把（安全项，不是风格项）**（2026-10-23 实测发现，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §4.1）
  > **实测结论 `[已验证]`**：mini 与 MBP **各跑一个 aetherforge 网关**（均监听 `:4000`），
  > 却**共用同一把 `AETHERFORGE_API_KEY`**；而 `OMLX_MODE` 一个 `legacy` 一个 `shadow`。
  > 后果比「配置不统一」严重 —— **同一个 model id 在两个实例上落到不同物理机**：
  > mini 的 `localhost:1234` 是 mini，MBP 的是 MBP。
  > 路由表 200 条里 `ENG-LMSTUDIO-MACBOOKPRO` 占 **79** 条、`ENG-LMSTUDIO-Y7000P` **79** 条、
  > `ENG-LMSTUDIO-MACMINI` 仅 **1** 条（`gpt-4o`）——
  > **同一个对外模型名背后是三台不同的机器**。这是当前最大的隐性故障面。
  >
  > **需要你拍板/动手的两件事**：
  > 1. **换 key** —— 生成**两把独立 key**（mini 一把、MBP 一把）并各自下发，
  >    同时清掉 minimax/MBP 上的**两份明文**。
  >    ⚠ **这是安全项**：共用一把 key 意味着**任何一台机器泄露就等于两台都泄露**，
  >    且无法从服务端区分调用来源。
  > 2. **定唯一网关宿主** —— 建议 **MBP 唯一**（128 GiB 内存；**唯一能到达
  >    `192.168.77.0/24` 的机器** —— mini 对该网段 ping/22 全失败；派工端本来也必须在 MBP），
  >    mini 降为 client。*若你更看重 mini 作为 Broker 宿主，也可反向 —— 但 key 仍必须分机。*
  >
  > **Agent 可立刻做、零授权**：~~把 §4.1 的现状做成可复跑的只读探针~~
  > → **已做**：`scripts/model_gateway_probe.py`（2026-10-23 合入，见方案 §5.15）。
  > **在你给出新 key 之前，Agent 不会改任何网关配置、不会碰任何明文密钥。**
  >
  > **2026-10-23 机检确认（§5.15）** —— 原「一次性盘点」已变成**可复跑读数**：
  > - **共用 key 确认**：双机运行进程的 `AETHERFORGE_API_KEY` 指纹**逐字相同**
  >   （`sha256` 前 16 位 = `342c14172eaa08ef`）⇒ **安全项成立**。
  >   ⚠ **key 不在配置文件里** —— 由 `~/.local/bin/aetherforge-gw-guard` 从
  >   **macOS Keychain** 取。**只看 Keychain 会误判**：MBP 的条目存在但在 SSH
  >   上下文里**读不到**（keychain 锁着）⇒ 判据必须取**运行进程 env**。
  > - **「路由表 200 条」不准**：omlxcd 路由表实测是 **28 模型 / 33 落点 / 6 后端**；
  >   而**推理端点实况是 97 个模型名**，其中 **80 个跨机器同名**
  >   ⇒ **落点不由路由表决定**（LM Link 池三机互联，各端点都能看到全部模型）。
  >   **64 个模型名在路由表之外** —— 这部分就是「同一模型名落在不同机器」的那部分。
  > - **收口动作第 2 条（换 key）更急**：共用已机检确认，而「同一模型名落点不确定」
  >   **同时**是正确性问题与安全问题。
  > - **复跑方式**：`python3 scripts/model_gateway_probe.py --peer mbp --mode fleet`
  >   （在 mini 上跑；`--fail-on-shared-key` 退出码 3 可直接当安全门禁用）。

- [ ] **22. bot 池接不接进派工？bot-04/05 的声明过期了**（2026-10-23 实测发现，是 §4.5 降本结论的落地点，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.14）
  > **实测结论 `[已验证]`**（`scripts/bot_dispatch_probe.py`，从派工端宿主 MBP 发起）：
  > bot-01…04 **worker 在监听**、`worker_id` 与注册表逐台相符、`GET /metrics` 的工单数**真的是 0**；
  > bot-05 **端口拒连**（主机在、端口无服务）；`scripts/daily_jobs.sh` 的派工目标只有
  > `W101`/`W102`（`.11`/`.12`）—— **目标里 0 个 bot** ⇒ **这 4 台买回来至今没接过一个工单**。
  >
  > **需要你拍板的三件事**：
  > 1. **bot 池要不要接进派工目标** —— 这是「算力白买」这个降本结论的**落地点**。
  >    ⚠ **先做物理处置**：bot-02/03/04 **最近一轮 74–78 °C**（⚠ **§5.120 已订正**：⚠ 原写的「空载 73–75 °C」**既无出处又偏低** —— ⚠ **实测历史最高 82 / 81 / 79 °C** · `measured_from 2026-10-27` · MBP），
  >    **散热问题未解之前不建议派重活**。派工端位置没有选择余地 —— **必须在 MBP**
  >    （mini 到 `192.168.77.0/24` 全不通，这是结构性约束）。
  > 2. ✅ **bot-04 的声明已订正（§5.40 结案）** —— 权威清单 CSV 的 `evidence` 原写
  >    「**已购; 未盘点**」，实测 **bot-04 在跑**（`/opt/lb-worker` 在位、监听 `:8080`）。
  >    **要更新的是声明，不是实物** ⇒ 已回写：CSV 与 `tasks/MINI-INVENTORY.md`
  >    两处活台账都改成实测值（machine-id `e3881f39…`、Macmini5,2 / i5-2520M 4C /
  >    **根分区 207G** —— 原台账写 256G，一并订正），`SHA256SUMS.txt` 已重生成（26 项校验全 OK）。
  >    ⚠ **bot-05 这一半已结案（§5.39）**：它**实测是 PBS 备份宿主**（`/opt/lb-worker/` 不存在、
  >    监听 `:8007`、跑 `proxmox-backup-*`）⇒ **它压根不是 worker** ⇒ 已从执行池移出
  >    （`bots_fleet` 5 → **4** 台，改登记为 `nodes` 里的 `type: infra`）。
  >    ⚠ **bot-05 的台账同一轮回写**（原写「待装、256GB」⇒ 实测已装机、**根分区 221G**）。
  > 3. ✅ **「登录通道断了」是测法问题，不是真的断了**（§5.39 实测订正）——
  >    **`~/.ssh/id_ed25519_um870` 直连 bot-01…05 全部可用**（本次实测 5 台的 machine-id 全部 READ）。
  >    早先那条 `Permission denied` 用的是**默认 key** ⇒ **要改的是探针的取钥路径**（已改：新增 `--identity`），
  >    **不是**去注入公钥、也不是恢复密码认证。
  >    ⇒ 附带解掉两件事：① 逐机身份**从此可核到 machine-id 那一层**（声明侧 CSV 也在本仓）；
  >    ② 「分不清 bot-05 是没装还是装了没起」—— **它压根不是 worker**。
  >
  > ✅ **登记改动已生效（2026-10-23 07:58）**：ops engine **在启动时**才读配置 ⇒ 已重启它
  > （MBP，launchd 托管 `RunAtLoad`+`KeepAlive`）：
  > `launchctl kickstart -k gui/$(id -u)/com.localbrain.ops-engine`
  > ⇒ 实测 **PID 69188 → 74033**、**错误日志为空**、仪表里 **bot-05 的 `role` 已是 `pbs`**
  > 且**仍在监控覆盖内**（**64 °C**）⇒ **仓库与运行中系统不再有缝隙**。
  >
  > **Agent 可立刻做、零授权**：把「派工端有没有送出过工单」保持成**可复跑读数**
  > （探针已就绪，`--mode fleet --ssh mbp`）；**在你就上面三件事拍板前，
  > Agent 不会改 `daily_jobs.sh`、不会往 bot 派任何工单、不会动 bot 的登录配置。**

- [ ] **23. 机器锚点已补齐（§5.40 结案）；剩下的只有 `y7000p`/`nas` 采集授权**（2026-10-23 实测发现，是 §4.4 收口动作 1/6 的**前置**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.16 / **§5.40**）
  > **实测结论 `[已验证]`**（`scripts/compute_capability_probe.py`）：
  > 「谁有什么能力」不是分散在**三处**，是**五处** ——
  > work-agent `config/assets.json`（23）、omostation `nodes.yaml`/`engines.yaml`（4/4）、
  > local-ops `services.yaml`（3）、omlxcd `config.toml` 后端表（6）、`ops_config.json` bot 池（5）。
  >
  > **三处订正**：
  > 1. §4.4 第 8 条「5 台 bot 完全不在表内」**已过期** —— 它们现在**在**表内，
  >    但叫 `intel-mini-0N` 而 bot 池叫 `bot-0N` ⇒ **补是补了，补成了「同名不同名」**。
  >    ⚠ **2026-10-23 续（§5.40）**：这一条**已解决** —— 逐机实测确认 `intel-mini-0N` ＝ `bot-0N`
  >    （machine-id 一一对上），且这 5 条的 `domain` 原写 `home`（**把计划态当成了事实态**）
  >    ⇒ 已订正为 `work_lab`。
  > 2. §4.4 收口动作 1 引用的 `dynamic_nodes.json` **全工作区已不存在**。
  > 3. **`y7000p` 与 `nas` 的 `reachability` 说可达，但 `allowed_actions` 为空**
  >    ⇒ 读起来像「能用」，实际采集仍被挡住。
  >
  > ✅ **第 1 问已落定（§5.40，Agent 代拍：纯口径、无外部副作用）**：
  > **锚点表已补 ⇒ 不合表，用锚点裁决。**
  > 落点：**`config/machine-anchors.json`**（新建）—— **11 台机器逐台钉住物理身份**
  > （5 bot ＋ 2 VM ＋ PVE 宿主 ＋ 3 台 Mac，**全部只读实测**），
  > 把「同一台机器有几种叫法」（`mini`/`macmini`/`NODE-MACMINI`/`macmini-m4pro-24g`/`intel-mini-01`…）
  > 归到**一个物理身份**上。
  > ⚠ **为什么不合表**：`docs/DOC-LAYERS.md` §4.4 明写「两域两张表，**不得合并**」——
  > 合表会把单位域塞进家庭域的观测管道、**授权边界在一个文件里变模糊**；
  > 锚点表**跨线只读、不授予任何动作** ⇒ 它能裁决「是不是同一台」，又不动授权边界。
  > ⚠ 探针现已把这件事**变成可复跑读数**：锚点 ↔ 资产注册表 ↔ 权威清单**三方对账**
  > （**矛盾判红、缺口只报告**，不加退出码）⇒ 实测 **11 条锚点、矛盾 0、缺口 0**，
  > 逐机连线强度由**池级**升为 **`PER_MACHINE`**。
  >
  > **仍需你拍板的一件事**：
  > **「`y7000p` / `nas` 要不要开采集授权？」** 两者 `reachability` 已是 `*_VERIFIED`
  > （Y7000P 是**全网唯一独显**、NAS 是存储落点），但 `allowed_actions` 仍是空。
  > **开授权前先看 §4.4 第 4 条**：NAS 实测 HTTP 451（不可读），
  > Y7000P 是单位域外的家庭设备，**边界要先确认**。
  >
  > **Agent 可立刻做、零授权**：把「谁有什么能力」「能不能用」保持成**可复跑读数**
  > （探针已就绪；`--probe-usability` 只测**已授权**的 12 项，
  > 未授权的 11 项**一个都不碰**，探针还自查、碰了即退出码 3）。
  > **在你拍板前，Agent 不会开任何采集授权。**
  >
  > **2026-10-25 复测（§5.98）**：本机 mini 权威口径刷新为
  > `one_place_assets=18` / `coverage_gap_total=24`；已登记资产仍 23 项、
  > 授权面仍 12/11。本轮未运行 `--probe-usability`，未访问未授权的 11 项，
  > `y7000p` / `nas` 授权仍待你拍板。

- [ ] **24. 闭合标志：判据在、能用的仪表也在，但「一次真裁决」缺两环 ⇒ 愿景证伪永远测不出来**（2026-10-23 实测发现，**§5.17 的建议已被 §5.18 推翻**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.17/§5.18）
  > **实测结论 `[已验证]`**（`scripts/goal_vision_probe.py`，只读）：
  > **① 候选仪表有 4 个，只有 1 个读的是真实 schema —— 而设计文档点名的那个恰好是坏的：**
  >
  > | 仪表 | 读什么 | 判定 |
  > |---|---|---|
  > | `bin/bc-os/weekly-value-report.py`（**设计文档与 bet `BET-Y1Q4-T4-03` 点名的**） | `signal_event`/`outcome_event`/`events` ＋ `signal.ingested`/`outcome.resolved` | **`SCHEMA_DRIFT`** —— 这 3 张表与 2 个事件类型**全工作区从无写入方** |
  > | `bin/bc-os/north_star_meter_v2.py` | **`Outcome.Human.v1`**（`LedgerBroker` ＋ `PersonalEpisodeService`，校验链哈希） | **`READS_LEDGER_OK`** —— **唯一能跑的** |
  > | `bin/bc-os/north_star_meter_v3.py` | 同上，另 JOIN `journey_instance` | `SCHEMA_DRIFT` |
  > | `bin/bc-os/north_star_meter_v4.py` | 读 **bet 台账**（shell 调 `bet-ledger.py status`） | `NO_LEDGER` —— 不是闭合标志的仪表 |
  >
  > **② v2 能跑，但要用对命令**：`python3 …v2.py --json` 报 `observer_unavailable`
  > （= 缺 `pydantic`，**看起来像「没数据」**）；用文档写的
  > `uv run --project projects/omo python bin/bc-os/north_star_meter_v2.py --json` 跑 ⇒
  > `status: not_ready`、`integrity.ok: true`、`tip_hash` 与探针读到的最后事件**逐字一致**，
  > 且**未写入任何文件**（台账 md5 前后一致）。
  >
  > **③ 权威口径「合格个人 episode」＝ 0 / 门槛 30**：一个 episode 要 Decision ＋ **Evidence** ＋ Outcome
  > 三环齐备（判据从 `projects/omo/src/omo/personal_episode.py` 推导，门槛 `QUALIFYING_EPISODE_TARGET = 30`）。
  > 事件台账实测 **Decision 3 · Evidence 0 · Outcome 2 · Mandate 1** ⇒ **三环一个都凑不齐**。
  > ⇒ **证据那一环（`Evidence.LocalDraft.v1` / `EvidenceRecorded.v1`）今天一条都没有**。
  > 快照链 `docs/reports/weekly-value-snapshots.jsonl` 停在 `2026-W36`（2 条，2026-09-05），
  > **47 天没动**，且**没有任何调度**。
  >
  > **需要你点头的四件事**（**全部落在 omostation 仓，`~/Workspace` 39 条 dirty ＋ 落后 114 commit，需你给窗口**）：
  > 1. **换用 `north_star_meter_v2.py` 当权威仪表**（**不用改事件台账**，成本 ≈ 0）——
  >    并把设计文档/bet 里指向 `weekly-value-report.py` 的**声明**改成它。
  > 2. **让一次真实裁决产出「三环齐备」的个人 episode** —— Decision 与 Outcome 已有，
  >    **缺的是 Evidence 那一环**（裁决的证据对象）。这才是「接通一次真实裁决链」的**真正落点**。
  >    ⚠ **2026-10-23 §5.21 订正**：**产出方已经找到了，不用造机制** ——
  >    `cockpit workflow mesh personal confirm` → `draft` → `feedback --verdict accept`
  >    三个子命令就够，**只是从来没被走过一次**。详见 **#27**。
  > 3. **定义并生产「信号面」** —— `signal.ingested` **从无写入方** ⇒ `signals_count` 恒 0 ⇒
  >    状态仍会是 `not_ready`。**信号从哪来是产品决定**，不是改几行代码。
  > 4. **给周采纳快照补调度** ＋ **订正 `BET-Y1Q4-T7-01` 的登记处**（`verify` 命令指向
  >    **不存在**的 `docs/scene-cards/v2/document-review.yaml` ⇒ 那条「测试计划」永远返回 0；
  >    `done_note` 声称交付的 `docs/operations/document-review-outcome-tracking.md`
  >    已被搬进 `.omo/_archive/operations-2026H1/`；**7 个 `receipt://` 回执全在**）。
  >
  > ⚠ **另有一个口径分歧要你拍板**：蓝图 §0 的证伪线是「连续 **12** 周每周 ≥3 条」，
  > 而 v2 的门槛是「**30** 个合格 episode ＋ 连续 **4** 周每周 ≥3」—— **两者不是同一个**（v2 更松）。
  > **用哪个当验收线？**
  >
  > **Agent 可立刻做、零授权**：把这条读数保持成**可复跑门禁**
  > （探针已就绪：`--fail-on-meter-drift` 退出码 4 / `--fail-on-ledger-drift` 退出码 3 /
  > `--fail-on-claim-drift` 退出码 5；新增**仪表普查**与**权威采纳口径**两段）。
  > **在你点头前，Agent 不改 omostation 仓的任何文件。**

- [ ] **25. 模型侧：33 条落点里只有 19 条现在真能服务；4 条模型压根没有**（2026-10-23 实测发现，是 §4.1 收口动作的**落地点**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.19）
  > **实测结论 `[已验证]`**（`scripts/model_gateway_probe.py --mode fleet --peer mbp`，只读）：
  > **「端点活着」≠「它供得上路由表要的模型」** —— 6/6 端点全 READ（端点层 100%），
  > 但**逐条核对 33 条落点**（用 `backend_model_id`，也就是**后端认的名字**）：
  >
  > | 判定 | 条数 | 含义 |
  > |---|---|---|
  > | **`EXACT`** | **19** | **真能服务** ⇒ 当前可服务率 **57.6%** |
  > | `NOT_LOADED` | **9** | **装了没加载**（LM Studio 库存 **96** 个、只加载 **2** 个）⇒ JIT 按需加载**能救** ⇒ **缺口，不判红** |
  > | `NOT_LOADED_MAYBE` | 1 | 名字近似（量化/发布者前缀不同）⇒ 需人工确认 |
  > | **`HARD_MISSING`** | **4** | **端点与库存里都没有 ⇒ 模型压根不存在** ⇒ **矛盾** |
  >
  > **4 条真缺陷**（全在 Ollama 后端 —— Ollama 没有 JIT，不在 `ollama pull` 过的就是没有）：
  > `qwen3.5:9b-32k`（mini Ollama，**被 2 条落点同时引用**）·
  > `glm-4.7-flash:q4_k_m`（MBP Ollama）· `qllama/bge-reranker-v2-m3:q4_k_m`（MBP Ollama）。
  >
  > **唯一 100% 健康的是 omlx_app（8/8）**；LM Studio 那 12 条**不是坏了，是没加载**。
  > **反向缺口**：端点上有货但路由表**没有落点**的 **160 条**（85 个不同模型名）。
  >
  > **需要你点头的四件事**（**全部落在 omostation 仓的 `~/.config/omlxc/config.toml`，需你给窗口**）：
  > 1. **4 条真不存在的落点怎么处置** —— 改路由表指向真实存在的模型（推荐）／
  >    在对应机器上 `ollama pull` 那三个模型（**会下载几十 GB，是运行时变更，需你当次授权**）／
  >    删掉这几条落点。**在 omostation 仓里改路由表之前，Agent 一个字都不动。**
  > 2. **10 条「装了没加载」的要不要现在加载** —— LM Studio 的 JIT 按需加载本该兜住，
  >    但**实测这些模型当前就是不可服务**（JIT 是否真开着**未验证**）。加载会吃内存
  >    （MBP swap 已用 6.8G/8G，mini 空闲仅 135 MiB）⇒ **运行时变更，需你当次授权**。
  > 3. **落点漂移要不要升级成门禁** —— 本轮**故意没加**（遵守 §4.9「不再加门禁」），
  >    只报告不拦。要拦的话需要一个新的退出码 ⇒ **要你点头**。
  > 4. **「路由表」与「LM Link 池」到底谁当家** —— 端点上有 **85 个**模型路由表完全没提
  >    （两个 LM Studio 各有 79 个在服务、只被路由 3 个）。要么把路由表补全，
  >    要么**承认路由表不是唯一的落点决定者**（改 §4.1 的判据口径）。
  >
  > **Agent 可立刻做、零授权**：这条读数已做成**可复跑**（探针 `placement_verification` 段，
  > 合同测试 **98 项**、变异 **40/40 全被抓住**）。**在你点头前，Agent 不改路由表、不加载模型。**

- [ ] **26. 记忆侧「默认可执行率」实测是 0%：开关没人设、排程没有、包不在默认解释器上**（2026-10-23 实测发现，是 B3 记忆侧试点的落地点，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.20）
  > **实测结论 `[已验证]`**（`python3 scripts/memory_layer_probe.py --mode recall`，只读）：
  > **§7 里那句「记忆侧 recall live 仍 `unmeasured`」是没有信息量的** ——
  > 判据、门禁、观测面**三样早就齐了**：
  > `bin/gac/check-memory-os-surfaces.py` 的 `check_default_execution_seam()`
  > （读 `<state-root>/runtime/mos/observations.jsonl`，**已进 CI surfaces 注册表**）。
  > 那个观测文件**只在真实（非 fixture）执行被证明时才写** ⇒
  > **文件不存在 = 实测 0 次**（**不是「读不到」**）。
  >
  > **实测：默认 env 下的真实召回执行 = 0 次。**「谁负责让它非 0」三问答完：
  >
  > | 问 | 实测答案 |
  > |---|---|
  > | 谁设 `MOS_LIVE_*`？ | **没有人** —— launchd **0 处**、crontab **0 处**、当前 env 全关 |
  > | 谁在排程里跑 MOS？ | **没有任何排程** —— crontab 里 **0 条**碰 MOS |
  > | 默认解释器能 import `mos` 吗？ | **不能** —— 只装在 `projects/kairon/.venv`（`ModuleNotFoundError: No module named 'mos'`） |
  >
  > ⚠ **连带一条静默失败链**：omostation 的 `minerva` CLI 里
  > `from mos.service import MemoryOS` 被包在 `except Exception` 里 ⇒
  > 用**默认解释器**跑时它抛 ImportError，**被就地吞掉、只打印一行「mos 跳过」** ——
  > **失败不会变成错误，只会被降级。**
  >
  > **需要你点头的四件事**（**全部落在 omostation 仓，需你给窗口；且前三条里两条是运行时变更**）：
  > 1. **默认 env 要不要真的开 `MOS_LIVE_KOS=1` / `MOS_LIVE_GBRAIN=1`** ——
  >    默认惰性是 **ADR-0464 的设计**（不硬失败），改它要有理由；
  >    且开了就**每次真实召回都吃 KOS/gbrain 的延迟**。
  > 2. **`mos` 怎么进默认解释器** —— 装进系统 python / 让所有调用方走 `kairon/.venv` /
  >    或改 `minerva` 那个 `except Exception`（**至少让它别静默**：失败要变成一条可见的告警）。
  > 3. **「默认 env 下有没有真实执行」要不要升级成硬门禁** ——
  >    门禁自己的注释写明了前置条件：**「先在生产里观察到一条基线记录、
  >    并作为该 BET 的证据提交」** ⇒ **顺序不能颠倒**：
  >    **先有第 1/2 条，才谈得上把 WARN 翻成 ERROR。**
  > 4. **4 个记忆 MCP（kos / gbrain / cockpit / funes）要不要收进统一召回** ——
  >    §7 的「统一召回入口数 4 ⇒ 1」，和 B3/B4 是同一件事。
  >    ⚠ **2026-10-23 追加订正（§5.24）**：**收进统一召回之前，链本身是断的** ——
  >    实测**记忆链四层都断**：① 源在（台账 70 条 / 本机存在 38 条 / 实测 **5.3 GiB**）
  >    ② **索引文件不在**（kos MCP 的 `KOS_HOME` 目录不存在、`~/Documents/.kos-index.db` 不存在）
  >    ③ **索引调度是 `manual`**（`kos-index.yaml` 自己写的）⇒ 0 条调度
  >    ④ **聚合通道 `status: provisioned`**（**Agora 尚未实现双索引聚合**）
  >    ⑤ **召回执行 = 0 次**（本条 #26 的实测）
  >    ⇒ **「4 个入口」达标，但「哪份索引是权威」没定过** ⇒ **先修链，再谈统一入口**。
  >    具体三件事见 **#29**。
  >    ⚠ **2026-10-23 跨机订正（§5.24）**：**上面的 ② 必须分机器说** ——
  >    **mini 上** `~/.kos` 是 **73 KB 空壳（连 `documents` 表都没有 ⇒ 0 篇）**，
  >    而 **MBP 上同一个路径是 213 MB / 13,588 篇**；**kos MCP 实际读的那份在 MBP 上
  >    是 382 MB / 29,682 篇**（mtime 10-21，**已 2 天没更新**），
  >    **在 mini 上那个目录都不存在**。
  >    ⇒ **「索引不存在」是 mini 的事实，不是全局事实** ⇒ **读数必须带 `measured_from`**。
  >
  > **Agent 可立刻做、零授权**：这条读数已做成**可复跑**（探针 `--mode recall` 段，
  > 合同测试 **62 项**、变异 **25/25 全被抓住** —— 这个探针此前**没有**变异验证，本轮补上）。
  > **在你点头前，Agent 不改 omostation 仓、不开开关、不装包。**

- [ ] **27. 「一次真实裁决」的机制早就齐了，只是**从来没被走过一次**；而台账里那 2 条 `Outcome.Human.v1` **一条都不是人做的**（2026-10-23 实测发现，**这是 #24 第 2 件事的确切落点**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.21）；**2026-10-23 再订正（§5.25）：「合格 episode」的真正判据是规范链 12 段，台账里一段都没有 ⇒ 做法必须是「新建 episode + 五步」，不是「三步」**
  > **实测结论 `[已验证]`**（只读源码 + 只读台账）：
  > **① Evidence 那一环的产出方找到了 —— 不用造机制：**
  > `record_evidence()`（`projects/omo/src/omo/personal_episode.py:751`）的
  > **唯一生产调用方**是 `cockpit/src/cockpit/web/api_workflow_mesh_operations.py:1140`
  > （`POST /api/workflow-mesh/personal-episode/execute`），背后是**六个 CLI 子命令**：
  > `cockpit workflow mesh personal setup / ingest / **confirm** / **draft** / **feedback** / status`。
  > ⇒ **走一次 `confirm` → `draft` → `feedback --verdict accept` 就能产出三环齐备的 episode。**
  > **但 `record_evidence()` 的实际调用次数是 0**（台账里连 `Evidence.LocalDraft` 都是 0）。
  >
  > **② 更严重的事：台账里那 2 条 `Outcome.Human.v1` 一条都不是人做的。**
  >
  > | episode | Decision→Outcome 间隔 | 载荷 | 判定 |
  > |---|---|---|---|
  > | `episode_d3f0b2f6…` | **1.62 毫秒** | `verdict: accept`、`review_duration_seconds: **45.0**`；Decision 的 `why_now` 明写「**测试**北极星 v2 因果事件流」 | **不是人做的** |
  > | `episode-9cfa3ec3…` | **1.15 毫秒** | `source: **scene-outcome-bridge**`、`verdict` **硬编码** `accept`、`review_duration_seconds: null` | **不是人做的** |
  >
  > ⚠ **「复核 45 秒」与「间隔 1.62 毫秒」自相矛盾** —— 那 45.0 是**填进去的**。
  > ⇒ **只要在台账里数一下 `event_type = 'Outcome.Human.v1'`，就会得到「本人裁决 2 次」这个
  > **错误结论**，并据此以为环 I 已经启动** —— **这比「0 次」更危险：它看起来像进展。**
  >
  > **需要你点头 / 动手的四件事**：
  > 1. **走一次真实裁决链**（**这一步只能你本人做** —— 裁决必须是真人，Agent 不能代劳）。
  >    ⚠ **2026-10-23 订正（原写法「走三步」是错的）** —— 详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` **§5.25**：
  >    ① **必须** `setup` → `ingest` → `confirm` → `draft` → `feedback` **五步**
  >       （CLI：`cockpit workflow mesh personal setup / ingest / confirm / draft / feedback`），
  >       **不是三步** —— `ingest` 不走，第 4 段 `DecisionProposed.v1` 就不存在，
  >       `confirm()` 里的 `decision_row` 为 `None` ⇒ **第 5 段 `HumanAdjudication.v1` 根本不写**。
  >    ② **必须新建 episode**，不能复用台账里那 3 个旧的 ——
  >       `_ensure_canonical_mandate()` 要求 **授权的 sequence > 裁决的 sequence**，
  >       而旧 episode 的 `Mandate.Granted.v1` 停在 **seq 15** ⇒ **第 6 段永远补不上** ⇒ 那个 episode 永久不合格。
  >    ③ **走完要核对规范链读数**，不能只看「裁决段从 0 变 1」：
  >       `scripts/goal_vision_probe.py` 的 **`canonical_chain` 段**应从 `CANONICAL_CHAIN_EMPTY`
  >       变成 **`HAS_QUALIFYING_EPISODE`**，且该 episode **12 段逐段计数全部非 0**。
  >       （⚠ 顺序/因果的细校验在 omo 环境，探针只读 SQLite 验不了。）
  >    前置：cockpit 要在跑 ＋ omostation 仓要能执行（`~/Workspace` 仍 **39 条 dirty ＋ 落后 114 commit**）。
  >    ✅ **机制是齐的**：`projects/cockpit/src/cockpit/tests/test_api_personal_episode.py` 的 golden flow
  >    **已经逐字断言过** 12 段顺序相等 ＋ `causation_id` 逐段串联 ＋ `verify_chain().ok`。
  > 2. **自动桥 `scene-outcome-bridge` 硬编码 `verdict: accept` 要不要改** ——
  >    它把机器 closeout 写成 `Outcome.Human.v1`，**这是命名层的错误**，会持续污染台账
  >    （要么换一个事件类型，要么在载荷里显式标 `actor=machine`）。**落 omostation 仓，需窗口。**
  >    ⚠⚠⚠ **2026-10-24 追到根（§5.56）：这件事比「硬编码 verdict」更大，而且有三条子问题。**
  >    实测（MBP，只读）：`scene-outcomes.jsonl` **391** 行 ＋ 台账 `Outcome.Human.v1` **170** 行。
  >    | 子问题 | 实测 | 性质 |
  >    |---|---|---|
  >    | ① **镜像行按设计就是「每条署名裁决写一行」** | 台账里带 `feedback_id` 的（=**内核落地**）**0** 条 | **命名层**（复盘 `BET-Y2Q4-SH-5.3` 已写明，follow-up 1 点名 `BET-Y2Q4-SH-5.4`：count rows that carry `feedback_id`） |
  >    | ② **生产证据面被测试污染** | 面 1 里那 **115** 条 `actor='human'` 记录 **100% 是测试夹具行**（`run-001` / `val-win-*`）；`~/Workspace/tests/test_scene_outcome_episode_bridge.py` **只 hermetic 了台账**、`OUTCOME_LOG` 仍指向生产 ⇒ 污染直落生产 | **测试隔离缺失** |
  >    | ③ **桥写台账不可靠 ＋ jsonl 无幂等** | 台账只接住 **110**/313 个唯一对（其中 **93** 条发生在台账存在之后）⇒ 桥丢了行；面 1 **391 行只有 313 个唯一对**（**78 行重复**）⇒ 虚增产出 | **写方可靠性** |
  >    ⇒ **三条子问题各有各的修法**，**不要当成一件事**：
  >    - **A（读侧，最小）**：把 `check-episode-pipeline.py` 改成「只数带 `feedback_id` 的行」⇒ 不改台账内容，**这是复盘自己点名的做法**；
  >    - **B（写侧，治本）**：镜像行**换一个事件类型**或载荷标 `actor=machine` ⇒ 这就是上面那个「命名层的错误」的正解；
  >    - **C（治标）**：让 recorder 的 `OUTCOME_LOG` **可注入**（测试走 tmp）＋ 清理生产文件里那 **115** 条污染行（**不可逆写，先备份**）。
  >    ⇒ **三条都落 `~/Workspace`（27+ 条 dirty、他人改动）⇒ 需窗口 ＋ 需你点头。**
  >    ⇒ ⚠ **探针侧已先堵住**：环 I 闭环判据已改用**权威面**（台账 ＋ 严格判据），
  >    `actor`/`adjudication`/`revision_diff` 降级为**自述** ⇒
  >    MBP 的 `closure.verdict` 已从 **`ESTABLISHED` 订正为 `NOT_ESTABLISHED`**（§5.56）。
  > 3. **「真实裁决通过判据」要不要升级成门禁** —— 本轮**故意没加**（遵守 §4.9「不再加门禁」），
  >    只报告不拦；要拦需要新的退出码 ⇒ **要你点头**。
  > 4. **#24 第 2 件事的口径订正** —— 从「造 Evidence 机制」改成「**走一次那五个子命令**」，
  >    成本从「造机制」降到「跑一次」。**这一条已经落进 #24，不需要额外决定，只是同步。**
  >
  > **Agent 可立刻做、零授权**：这条读数已做成**可复跑**（探针 `adjudication` 段 ＋ **新增 `canonical_chain` 段**
  > ＋ **§5.55/§5.56 新增 `adoption_rate_kernel` / `evidence_faces` / `established_on` / `scene_to_ledger`**，
  > 合同测试 **135 项**、变异 **70/70 全被抓住**）。
  > **在你点头前，Agent 不代你裁决、不改 omostation 仓。**

  >
  > **✅ 2026-10-23 机制已验掉（§5.34，**只跑那一个金标准 e2e，未碰 dirty**）** ——
  > **「机制好不好」这件事已经不用再猜了**：
  >
  > | 核验项 | 结果 |
  > |---|---|
  > | 金标准 e2e `test_personal_setup_ingest_system_draft_feedback_e2e` | ✅ **1 passed / 0.98 秒** |
  > | 五个 CLI 子命令 `personal setup/ingest/confirm/draft/feedback` | ✅ **五个都在** |
  > | 五个 API 路由 `/api/workflow-mesh/personal-episode/{setup,confirm,execute,feedback}` · `/personal-signal/ingest` | ✅ **五个都在** |
  > | 隔离性 | 四个路径全 monkeypatch 到 `tmp_path` ⇒ **写不进生产目录** |
  > | `~/Workspace` 副作用 | ✅ **零**（dirty **41 → 41**、`git status` 的 **md5 前后完全相同**；omo 子仓 **22 → 22**） |
  > | §5.25 记的端点路径 | ✅ **全对**（是 `/api/workflow-mesh/…` 全路径） |
  >
  > ⇒ **风险从「链路可能是坏的」降级为「链路是好的，只是没人走过」** ——
  > **你要做的是走一遍，不是调试。**（仍**只能你本人走**：环 I 的分子只能由你产生。）

- [ ] **28. 「真在跑的 agent cell」= 0；读数里那个 1 是**冒烟产的**，而写方目录里还躺着**单元测试写进去的数据**（2026-10-23 实测发现，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.22）
  > **实测结论 `[已验证]`**（只读源码 ＋ 只读状态目录）：
  >
  > **① 真 0，而且「读不到」与「真 0」必须严格分开：**
  > 写方（由 `projects/omo/src/omo/resident/cell_state.py:12` 的
  > `ROOT = Path(__file__).resolve().parents[3]` **推导**，不写死）是
  > `projects/omo/.omo/state/agent-cell/cell_states.json` ——
  > **文件存在、内容 `{}`（2 字节）⇒ 真 0**（不是未知）。
  > ⚠ 若文件**不存在**才是「读不到」；两者混起来就会造出一个假 0。
  >
  > **② 读方那个 1 是冒烟测试产的 —— W1 验收线的两条都不成立：**
  >
  > | 读数 | 采集器读到的 | 真相 |
  > |---|---|---|
  > | `agent_cells` | 1 个 cell `cell-0ae88a78b6bc` | `context.intent.schema = "agent-cell-smoke-intent/v1"`；同目录 receipt 写着 **`value_claim: "NOT_PROVEN"`**、`smoke_id: smoke-20261022T155431Z-…`；文件 mtime 与 receipt 的 `finished_at` **逐秒吻合** |
  > | `persistent_roles` | 2 条 | `role:agent-cell-semantic-planner` / `-executor` —— 是 `bin/ssot/agent-cell-semantic-smoke.py:27-28` 的**硬编码常量** |
  >
  > ⇒ **`agent_cells.active ≥ 1` 与 `persistent_roles.total ≥ 1` 在当前状态下都不成立。**
  >
  > **③ 更扎眼的一条：单元测试把数据写进了生产状态目录。**
  > `projects/omo/tests/test_age_v2_memory_network.py` 里的 `MemoryNetwork()` **不带路径参数**
  > ⇒ 默认目录 `ROOT=parents[3]` 正好是**写方那个目录**
  > （`cell_memory_network.py:19-22`）。逐字比对：`published.jsonl` 的 8 条记录内容
  > （`"Architecture decision: use microservices"` / `"Use Python for backend"` /
  > `"Database optimization completed"` / `"Use React for frontend"`）
  > **在整个工作区里只出现在两个地方**：那个测试文件，和这个生产状态目录。
  > ⇒ **写方目录里的任何内容都不能默认当成生产事实。**
  >
  > **④ 「为什么是 0」的成因也要说准**：生产写方路径**存在**
  > （`cell_pool.py:398` → `state_manager.save_state`，`enable_persistence` 默认 True），
  > 但**没有任何在跑的生产进程持有 CellPool** —— 本机唯一在跑的
  > `bin/ssot/resident-orchestrator-daemon.py`（pid 1435，自 10-18 起）里
  > **零个** `CellPool` / `cell_handler` / `cell_state` 引用。
  > ⇒ **真 0 是真的，但成因是「生产上没有活的写方路径」，不是「跑过又清零」。**
  >
  > **需要你点头 / 动手的五件事**：
  > 1. **状态目录收敛** —— 运行时写 `projects/omo/.omo/state/agent-cell`，
  >    采集器读 `~/Workspace/.omo/state/agent-cell` ⇒ **分叉**，
  >    运行时的真实 cell 永远到不了读数。**落 omostation 仓，需窗口。**
  > 2. **冒烟脚本不要写进采集器读的目录** ——
  >    `bin/ssot/agent-cell-pool-live-smoke.py:22` 的 `DEFAULT_STATE_FILE`
  >    正好指向那个目录 ⇒ 冒烟产物**直接污染读数**（本轮那个 1 就是它）。
  >    建议：冒烟默认写临时目录，读数目录只留给生产。**落 omostation 仓，需窗口。**
  > 3. **单元测试不得写生产状态目录** —— `MemoryNetwork()` / `CellStateManager()`
  >    的默认路径要改成**必须显式注入**（或测试里统一指向临时目录）。
  >    **落 omostation 仓，需窗口。**
  > 4. **B4「第 0 号 agent cell」缺一条真实的生产 cell 生命周期** ——
  >    要不要在 daemon（或某条真实业务链）里接一条真 cell？
  >    这是 B4 的前置，**落 omostation 仓，需窗口**。
  > 5. **「真在跑的 agent cell = 0」要不要升级成硬门禁** —— 本轮**故意没加**
  >    （遵守 §4.9「不再加门禁」），只报告不拦；要拦需要新的退出码 ⇒ **要你点头**。
  >
  > **Agent 可立刻做、零授权**：这条读数已做成**可复跑**
  > （`python3 scripts/agent_cell_probe.py --mode liveness`，
  > 合同测试 **56 项**、变异 **36/36 全被抓住**）。
  > **在你点头前，Agent 不改 omostation 仓、不动状态目录。**

- [ ] **29. 记忆链的「两端交集」：mini 上 0 篇、MBP 上 29,682 篇，**但两份索引并存互不一致，「哪份是权威」从没定过**（2026-10-23 实测发现，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.24）
  > **实测结论 `[已验证]`**（`python3 scripts/memory_layer_probe.py --mode fuel` 只读 ＋
  > **MBP 侧分别只读核对**）：
  >
  > **① 同一路径，两台机器两个世界**：
  >
  > | 索引路径 | 角色 | mini | MBP |
  > |---|---|---|---|
  > | `~/Workspace/data/kos/kos-index.sqlite` | **kos MCP 实际读的** | **目录不存在** | **382 MB · `documents` 29,682 篇**（mtime 10-21） |
  > | `~/.kos/kos-index.sqlite` | 包默认 | **73 KB · 连 `documents` 表都没有 ⇒ 0 篇** | 213 MB · `documents` 13,588 篇（mtime 10-13） |
  > | `~/Documents/.kos-index.db` | **L4 专用**（`kos-index.yaml`） | **不存在** | **不存在** |
  >
  > ⇒ **两处索引在 MBP 上并存、互不一致**（29,682 vs 13,588 篇，**mtime 差 8 天**）
  > ⇒ **「哪一份是权威」从来没被定过**；而 **`~/Documents/.kos-index.db` 两台都不存在**
  > ⇒ **`kos-index.yaml` 声明的 8 个 L4 源（`@驾驶舱`/`@工作文档`/`@学习进化`/…）没进任何索引。**
  >
  > **② mini 上那一份是空壳**：73 KB / 3 张表（`kos_entities` 37 · `kos_relations` 0 ·
  > `kos_entity_docs` 0）—— **连 `documents` 表都没有** ⇒ **文档索引从未在这台机器上建过**；
  > 那 37 个实体 `label` **100% 以 `bos://` 开头**、`created_at` 全落在
  > 2026-08-19T07:17:59 的 **156 毫秒**内 ⇒ **一次性注册快照，不是逐条摄入**。
  >
  > **③ 那份声明自己就写着三处「还没实现」**：
  > `strategy.schedule: manual`（「手动触发：`kos index --config kos-index.yaml`」⇒ **0 条 cron/launchd**）·
  > `bridge.status: provisioned`（「**Agora 尚未实现双索引聚合**」）· `bridge.target_mcp_tool: kos_search`。
  >
  > **④ 即便在索引最好的 MBP 上，链也还是断的**：
  > **实体↔文档交叉表 `kos_entity_docs` 三处索引全是 0 行** ⇒ 2.9 万篇文档只有 62 个实体、
  > **实体层与文档层没连起来**；索引停在 10-21（**已 2 天没更新**）；**没有调度**；**没有聚合**。
  >
  > ⚠ **一条方法论上的自曝（本轮真实犯过的错）**：
  > 我第一版拿 `kos_entity_docs` 当「有文档来源的实体」的判据，在 mini 上读到 0，
  > 差点把「**0 个文档实体**」写成结论 ——
  > **而 MBP 上同一张表也是 0，但那台机器的 `documents` 表里有 29,682 篇。**
  > ⇒ **那张表从未被写过，拿它当判据只会把「有索引」误报成「没索引」。**
  > ⇒ **「索引不存在」是 mini 的事实，不是全局事实** ⇒ **读数必须带 `measured_from`**。
  >
  > **需要你拍板的五件事**（**顺序：先定权威，再谈调度与聚合**）：
  > 1. **哪一份索引是权威？** —— MCP 读的那份（MBP 29,682 篇、mtime 10-21）
  >    还是包默认那份（13,588 篇、10-13）？
  >    **另一份要降级 / 删除 / 改成软链** —— **这是架构口径裁决，不是 Agent 能替你定的。**
  > 2. **kos MCP 的 `KOS_HOME` 指到哪？** —— 现在指 `~/Workspace/data/kos`
  >    （**mini 上那个目录根本不存在** ⇒ **mini 上 kos MCP 是个空入口**）；
  >    要么在 mini 上也建起来，要么**承认「召回只在 MBP 上有」**并写进台账。
  > 3. **L4 专用索引 `~/Documents/.kos-index.db` 要不要建？** ——
  >    不建 ⇒ **`@驾驶舱`/`@工作文档`/`@学习进化` 等 8 个源永远进不了索引**；
  >    建 ⇒ 要跑一次 `kos index --config ~/Documents/@驾驶舱/_control/kos-index.yaml`
  >    （**写 `~/Documents/`、吃 IO 与磁盘**）。
  > 4. **索引调度要不要从 `manual` 改成自动？** —— 现在 **0 条 cron/launchd**，
  >    MBP 那份已 2 天没更新 ⇒ **索引建了也会立刻过期**。**落 omostation / kairon 仓，需窗口。**
  > 5. **双索引聚合（Agora `kos_search`）要不要现在实现？** ——
  >    `kos-index.yaml` 自己标着 `provisioned`，**至今没有实现**；
  >    不实现 ⇒ **L4 的知识与 Workspace 的工程知识搜不到一起**。
  >
  > **Agent 可立刻做、零授权**：这条读数已做成**可复跑**
  > （`python3 scripts/memory_layer_probe.py --mode fuel`，
  > 合同测试 **78 项**、变异 **48/48 全被抓住**）。
  > **在你点头前，Agent 不建索引、不改 `KOS_HOME`、不删任何索引文件、不碰 omostation / kairon 仓。**

- [ ] **30. 规划层：「一套日历 + 三个读数 + 一个入口」—— 三个读数里**只有一个是活的**，日历是蓝图里一张 markdown 表，入口页停更是**跑错了东西**（2026-10-23 实测发现，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.26）
  > **实测结论 `[已验证]`**（`python3 scripts/planning_probe.py --mode all` 只读）：
  >
  > **① 日历层：「Plan 日历」不是日历，是一张 markdown 表；A1 重同步没做。**
  > 它的实体是 `~/Workspace/docs/plans/2026-08-25-y1-value-loop-phase.md` 里
  > 的一张表（`MARKDOWN_TABLE_IN_BLUEPRINT`），蓝图自己把战略时间标成 **`DESYNCED`**。
  > 今天（2026-10）在 **Y1Q1**（2026-08→10），而台账是 **Y1Q1 23/23 · Y1Q2 38/38 ·
  > Y1Q3 170/170 · Y1Q4 147/147** ⇒ **日历还没到的三个季度（355 条 bet）被记成了 done**。
  > 这正是蓝图 §2.2「时间作弊：Ledger 季度 ≠ Plan 季度」要治的病。
  > 另：台账有 **10** 个窗口，日历只定义 **5** 行（Y2Q1–Y3H2 在日历里没有对应行）。
  >
  > **② 读数层：「不同义」成立，「都是读数」不成立。**
  > | 读数 | 真实来源 | 成色 |
  > |---|---|---|
  > | ① 台账 = 工程产出量 | `docs/plans/3y-bet-ledger.yaml`（SSOT） | **活的 yaml**（544 / done 534） |
  > | ② 目标覆盖 = 能力达成度 | `agent-brief.json` → `objective_coverage`，`source` 写着**同一个 yaml** | **① 的快照**，停更 31 天，口径 **441/438** ⇒ **与实时台账矛盾** |
  > | ③ 七域完成度 = 基建成熟度 | 本仓 `docs/ROADMAP.md` | **手写 markdown 里的字面百分比**，无生成器 |
  >
  > ⇒ **三个读数里只有一个是活的**（`ONE_LIVE_TWO_STATIC`）。
  >
  > **③ 日历表自带「唯一验收问题」列，而三个读数没有一个在回答它** ——
  > Y1Q1「过去一周真实工作信号 > 0」/ Y1Q2「接受了几条建议」/ Y1Q3「MOS 唯一读写」/
  > Y1Q4「六项冗余清零」/ 愿景「连续 12 周每周 ≥ 3 条」—— **当前全部没有对应的活读数。**
  >
  > **④ 入口页停更 31 天的根因是两层**（不是「忘了跑」）：
  > - **跑的是别的文件**：crontab 里那条 `*/5` 的链**确实 import 了产出方**
  >   `panorama-collect.py`，但**它自己写的是 `panorama_cache.json`**，
  >   **不是**目标产物 `agent-brief.json` ⇒ **就算不崩，产出的也不是「人看的唯一一页」。**
  > - **而且每 5 分钟崩一次**：cron 的裸 `python3` 解析到 **`/usr/bin/python3` = 3.9.6**，
  >   而 `panorama-collect.py:31` 要 `from datetime import UTC`（**3.11+**）
  >   ⇒ `/tmp/panorama_cron.log` 已 **1,064,550 字节**，从 09-15 起没停过。
  >   ⚠ **不是个案**：整个 crontab **15 条裸 `python3`（全是 3.9.6）· 6 条绝对路径（3.15.0）**。
  >
  > **⑤ 台账没有可用的机读出口**：`list --json` 缺 `default=` 而 **364 条** bet 的
  > `done_at` 是 YAML `date`/`datetime` ⇒ **必崩**；`status` 又**没有 `--json`**。
  >
  > **需要你拍板的四件事**：
  > 1. **A1 的「台账窗口按日历重同步」要不要真做？** ——
  >    做法是把日历还没到的 Y1Q2/Y1Q3/Y1Q4 共 **355 条** bet 从 `done` 退回未完成，
  >    或者**改判据**：以日历为准、done 只当「工程产出量」。
  >    **这是改 355 条台账记录（写 SSOT）⇒ 需要你点头。**
  > 2. **三个读数要不要真的都做成「活的」？** ——
  >    ② 目标覆盖要接实时台账（去掉 agent-brief 缓存），
  >    ③ 七域完成度要么**接生成器**、要么**降级为「手写文档」**（不再叫读数）。
  >    ⚠ **降级是零成本的，收成活读数是新工作量。**
  > 3. **入口页怎么修？** —— 建议两件事一起做：
  >    ① 让那条 cron **直接产出 `agent-brief.json`**（或让 `panorama_cache.py` 也写它）；
  >    ② **cron 里的 `python3` 改成绝对路径**（`/opt/homebrew/bin/python3`）。
  >    **这是运行时变更（改 crontab）⇒ 需你当次授权。**
  > 4. **15 条裸 `python3` 的 cron 要不要一起收敛到绝对路径？** ——
  >    现在它们跑的都是 **3.9.6**，凡是用到 3.10+ 语法的都在静默失败。
  >    **建议一次性收敛**（改 crontab，**需授权**）。
  >
  > **Agent 可立刻做、零授权**：这条读数已做成**可复跑**
  > （`python3 scripts/planning_probe.py --mode all`，
  > 合同测试 **57 项**、变异 **24/24 全被抓住**）。
  > **在你点头前，Agent 不改台账、不改 crontab、不碰 `~/Workspace` 仓。**

- [ ] **31. 环 II 闭合标志「bin 与调度入口数下降」—— 三个分项没有一个能复现；而且 6 条 cron 一次都没成功过，**病源在排程编译器里**（2026-10-23 实测发现，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.27）
  > **实测结论 `[已验证]`**（`python3 scripts/channel_probe.py --mode all` 只读）：
  >
  > **① 口径不可复现 ⇒ 这个闭合标志今天算不出来。**
  >
  > | 分项 | 声明 | 实测（各种口径） | 可复现？ |
  > |---|---|---|---|
  > | **launchd** | 38 | 用户级 **38** ✅ · 系统级另有 **2 + 12 = 14** 未计入 | ✅ |
  > | **bin** | **812** | 全部文件 **2003** · py/sh **924** · py **857** · sh **67** · 带可执行位 **610** | ❌ **没有口径是 812** |
  > | **调度器** | **9** | crontab **35** · launchd 带调度 **25** · 合计 **60** · launchd 全部 **52** | ❌ **没有口径是 9** |
  >
  > ⇒ 判定 **`NOT_REPRODUCIBLE`**：**「数下降」数不出来 ⇒ 环 II 既不会被判达成、
  > 也不会被判未达成 ⇒ 它悬着。**
  >
  > **② 「通道数」数的是条目，不是活着的通道：6 条一次都没成功过。**
  > 60 条排程条目里 **6 条静态不可达** —— cron 的**裸 `python3` 解析到
  > `/usr/bin/python3` = Python 3.9.6**，而脚本要 **3.11**
  > （模块级裸 `from datetime import UTC`）⇒ 实测全部 `ImportError`：
  >
  > | 脚本 | 频率 |
  > |---|---|
  > | `bin/ssot/scene-signal-poller.py` | **工作日 9–18 点每 15 分钟** |
  > | `bin/ops/cli.py` | 每天 06:20 |
  > | `bin/gac/debt-review-scheduler.py` | 每天 07:13 |
  > | `bin/ssot/scene-v3-registry.py` | 每天 06:15 |
  > | `bin/ssot/calibration-engine.py` | 每周一 06:00 |
  > | `projects/ecos/src/ecos/ssot/tools/mof-kems-bridge.py` | 每天 04:30 |
  >
  > ✅ **launchd 侧是干净的**：11 个指向 `.py` 的作业**全部用绝对路径**（3.11–3.15），
  > **0 硬失败** ⇒ **是 cron 的问题，不是 launchd 的。**
  >
  > **③ ⚠ 病源在排程入口的编译器里 —— 只改 crontab 不够。**
  > `bin/scheduler-compile.py:66` 生成的 launchd 作业写死 **`/usr/bin/python3`**
  > ⇒ **谁再跑一次 `--generate`，这个病就被写回去**；
  > 而**已安装**的 plist 全是绝对路径 ⇒ **有人手改过、生成器没同步**；
  > `crontab.new`（生成器产物）里还有 **42 处 `python3`**；
  > `scheduler-compile.py --check`（登记↔安装一致性校验）**存在但没有任何调度在跑它**。
  >
  > **④ 判据可被口径操纵**：同一个「调度入口数」按条目算 **60**、按静态可达算 **54**、
  > 按声明算 **9** —— §7 没写用哪个 ⇒ **环 II 可以在通道一条没少的情况下被判达成。**
  >
  > **需要你拍板的四件事**：
  > 1. **「通道数」的三个口径怎么定？** ——
  >    ① launchd **要不要把系统级 14 个算进去**？② bin 选哪个口径
  >    （全部文件 / py·sh / 带可执行位）？③ 「调度器」指什么
  >    （crontab 条目 / launchd 带调度 / 两者合计）？
  >    **口径必须写进方案，这个判据才能机检 —— 这是你的口径裁决。**
  > 2. **「通道数下降」要不要改成「活通道数下降」？** ——
  >    环 II 真正要的是「通道少了」，不是「条目少了」。
  >    建议**改成活通道**，并把判据写成 **「静态可达的排程条目数」**。
  > 3. **6 条死 cron 修不修？** —— 建议**连 `scheduler-compile.py:66` 一起改**
  >    （生成器写绝对路径 ＋ 已安装的 crontab 的裸 `python3` 改成
  >    `/opt/homebrew/bin/python3`）。**改 crontab 需你当次授权**；
  >    落在 `~/Workspace` 仓（**39 条 dirty + 落后 114 commit**）⇒ **还需一个窗口**。
  > 4. **`scheduler-compile.py --check` 要不要挂上调度？** ——
  >    「登记↔安装一致性」**没人跑** ⇒ 生成器与已安装的会一直漂移
  >    （现在就已经漂了）。**挂调度是运行时变更，需你当次授权。**
  >
  > **Agent 可立刻做、零授权**：这条读数已做成**可复跑**
  > （`python3 scripts/channel_probe.py --mode all`，
  > 合同测试 **38 项**、变异 **16/16 全被抓住**）。
  > **在你点头前，Agent 不改 crontab、不改生成器、不碰 `~/Workspace` 仓。**

- [ ] **32. 派工链：派工端**其实早就在跑**，缺的是 **bot 的目标与身份**；而且**全工作区没有一个 `lb-task` 客户端**（2026-10-23 实测发现，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.28）
  > **实测结论 `[已验证]`**（`python3 scripts/bot_dispatch_probe.py --mode fleet --ssh mbp` 只读）：
  >
  > **① §4.5 的标题「协议已部署，缺的只是派工端」已不准确 —— 派工端早就在跑。**
  > 现役派工端是 **`scripts/daily_jobs.sh`**（已入 `origin/main`，commit `7c25b54`），
  > 跑在 MBP 的 launchd `com.localbrain.daily-jobs.plist` 上：
  > `curl -X POST "$1/jobs" -H "X-Token: $2"`，payload `{"cmd":"python3",…,"data_class":"public"}`，
  > v0 同步执行、**只有 `succeeded` 才算通过**、失败 `exit 1`（不再静默）。
  > ⚠ 它缺的只是 **① 目标**（**写死常量** `W101=.11` / `W102=.12`，**两台 PVE VM，bot 0 个**）
  > **与 ② bot 的身份**。
  >
  > **② 全工作区零个 `lb-task` 客户端。** 扫 `~/Workspace` 下 `projects/ packages/ bin/ scripts/`
  > 的 `.py/.sh/.js/.ts`：**9,999 个代码文件，零个讲 `lb-task`**。
  > 找到的 `dispatcher.py` 讲的是 **compute_mesh provider**，**且无 daemon 在跑** ——
  > **与 `lb-task` 不是同一个协议** ⇒ **「找到了派工器代码」≠「派工端可用」**。
  > ⇒ ⚠ **照 §4.5 原文改（让 OMO Broker 去发）会撞「不新建 dispatcher」边界**
  > ⇒ **正解：派工端保持现役形态，由 Broker **投递**任务给它**，不是 Broker 直接发协议。**
  >
  > **③ 身份：派工端要的都配齐了，但 bot 一台都没有。**
  > `.secrets/` 只有 **2 个** worker token（`worker-token-101/102`），
  > 派工端要的**正是这 2 个** ⇒ 判定 **`PAIRED`**（**不是**缺 token 导致的失败）。
  > 但**执行池 4 台 ⇒ 缺口 2**，且**那 2 个是 VM 的、不是 bot 的**。
  > （探针**只数文件名与存在性，绝不读 token 内容**。）
  >
  > **④ `data_class` 边界**：协议层**拒收** `unit-restricted` / `home-private`
  > ⇒ **bot 池实际只能接 `public`**（及合规 `internal`）
  > ⇒ **「知识策展链的重活放 bot 池」只在资料为 public 时成立**（这不是配错，是守第 2 条不变量）。
  >
  > **⑤ 接 bot 进派工目标清单的真实前置**（不是「加一个目标」那么便宜；⚠ **bot-05 已从执行池移出** ⇒ 前置里没有它了）：
  >
  > | # | 前置 | 性质 |
  > |---|---|---|
  > | 1 | 造 5 个 bot token ＋ 与 bot 上 `/opt/lb-worker/app.py` 配对 | 要 **SSH 进 bot**（通道断，见 #22） |
  > | 2 | bot-05 登录通道 ＋ **bot-02/03/04 散热处置（最近一轮 74–78 °C · 历史最高 82/81/79 °C · ⚠ **§5.120 已订正**）** | **派工前必须先处置**（需你批准） |
  > | 3 | `data_class` 边界（bot 只能接 `public`） | 设计如此，不是缺陷 |
  > | 4 | 目标/token 是**写死常量** ⇒ 加 bot 是**改代码**不是改配置 | 要动 `daily_jobs.sh` |
  > | 5 | 派工端必须落在 **MBP** | mini 到 `192.168.77.0/24` 全失败（结构性约束） |
  > | 6 | ⚠ **把修好的 `app.py` 重新下发到 bot-01…04**（⚠ 实测：节点上跑的还是修好之前那份 ⇒ ⚠ 含 1 处**活的** POSIX 陷阱） | ⚠ **派工前必须先做**（⚠ 见 #67） |
  >
  > **需要你拍板的事**：
  > 1. **bot 池接不接进派工目标清单？**（与 #22 合并决策）
  >    ⚠ **⚠ 而前置表里的第 6 条（⚠ #67）必须先做完** —— ⚠ **现在节点上跑的那份含 1 处活的 POSIX 陷阱，⚠ 派工一旦真的压上去就会踩到**
  > 2. **`data_class` 的口径要不要写进方案？** —— 建议写明「**bot 池 = public 专用**」，
  >    免得以后把单位域资料排给它、然后被协议层拒收、还以为 worker 坏了。
  > 3. **目标清单要不要从写死常量改成配置？**（改 `daily_jobs.sh` 读一份 targets 文件）
  >    —— 这会动现役派工脚本，**建议先不动**，等真的接 bot 时一起改。
  >
  > **Agent 可立刻做、零授权**：这两段读数已做成**可复跑**
  > （探针**扩展**而非新建：合同测试 **71 → 94 项**、变异 **22 → 41/41 全被抓住**，
  > **未新增任何门禁/退出码**）。
  > **在你点头前，Agent 不造 token、不改 `daily_jobs.sh`、不动 bot、不碰物理处置。**

- [ ] **33. §0.1「一页底片」刷新后：「三件事」的收敛口径要你确认** —— 这一页是**你唯一会整页读**的方案内容，它是行动的依据；而它刚刚被发现**落后三波**（2026-10-23 实测发现，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.29）
  > **实测结论 `[已验证]`**：§0.1「一页底片」**落后了至少两波、§7 落后三波**，
  > 且**全程没有任何信号** —— 因为**没有任何机制会去核对它**。
  >
  > | 腐化形态 | 实测 |
  > |---|---|
  > | 探针数声明过期 | **8 处**（§0.1 ×3 · §7 ×2 · §10 ×2）—— 实物是 **12 个** |
  > | §7 腐得更早 | 写「**九个**只读探针」—— **那是在还有 10 个探针的时候** |
  > | 重算成本过期 | 写「≈ 23 秒/轮」；12 探针实测 **24.2 秒**（fleet ≈ 27 秒） |
  > | 一句话读数没有出处 | **6 行**追不到属于自己的 §5.x |
  > | ⚠ **判定被推翻**（最严重） | ① §4.5「**派工端缺位**」→ 实为**派工端已在跑，缺的是目标与身份** ② §4.7 停在「选取规则」→ **规划层本身是坏的** ③ §4.9「**治理侧已闭合**」→ **环 II 的闭合标志口径不可复现 ⇒ 悬着** |
  >
  > **刷新后的三件事**（§0.1 已改）：
  > 1. **没有一次真实裁决**（§4.6 燃料坏 → §4.7 采到自己的产物 → §4.8 本人裁决 0）
  > 2. **算力买了，但接线缺** —— §4.5 bot 工单 0 / 派工目标 0 个 bot / worker token 缺口 3 / **全工作区零个 `lb-task` 客户端**；§4.1 双网关共用一把 key；§4.4 能力表 5 处声明
  > 3. **读数与判据都在腐** —— §4.2 读数过期到读不到 · §4.3 台账跨机失真 · §4.8 仪表与台账 schema 对不上 · §4.6 卡片审计找不到库 · §4.7 日历是 markdown 表 / 入口页跑错文件 · §4.9 **通道数口径不可复现**
  >
  > **需要你确认的三件事**：
  > 1. **这三件事就是你认可的收敛吗？** —— 还是你更想**九个角度各修一点**？
  >    （Agent 的判断是「九件会一件都修不完」，所以收敛成三件；但**这是你的口径裁决**。）
  > 2. **第 ② 件的形态对不对**：现役派工端（`daily_jobs.sh`）**已经在跑**，
  >    所以不是「接一个派工目标」，而是「**补目标与身份**」—— 这样理解对吗？
  > 3. **第 ③ 件现在包含「定死『通道数』口径」（#31）** —— 把一个**判据口径**算进「三件事」，
  >    你同意吗？（不放进去的话，环 II 会一直悬着。）
  >
  > **Agent 可立刻做、零授权**：底片**已刷新**，并**已接上机器检查** ——
  > 方案自审探针新增「§0.1 一页底片」段（探针数声明 == 实物 · 九角度齐备 ·
  > **每行追得到属于自己的 §5.x**，防**角度串味**）；
  > 合同测试 **24 → 41 项**、变异 **12 → 27/27 全被抓住**。
  > ⚠ **§5.x 是过程记录，不算漂移** —— 否则历史会被追着改，那是最不该发生的事。
  >
  > **✅ 已落定（2026-10-23，§5.33）** —— 三个子问题分别答：
  > 1. **「这三件事就是你认可的收敛吗？」→ 是。** 依据：**九件会一件都修不完**，
  >    而这三条**每一条都能追到已实测的断点**（不是愿望清单，是读数）；
  >    你要改成别的收敛，改的是 **§0.1 的表**，不是执行顺序。
  > 2. **「第 ② 件的形态对不对？」→ 对。** 是「**补目标与身份**」不是「接一个派工目标」——
  >    §5.28 实测：派工端（`daily_jobs.sh`）**已经在跑**，缺的是 bot 的目标与身份。
  > 3. **「第 ③ 件包含『定死通道数口径』（#31）同意吗？」→ 同意。**
  >    依据：环 II 之所以**悬着**，正是因为判据口径不可复现（`NOT_REPRODUCIBLE`）——
  >    不放进去 ⇒ **环 II 既不会被判达成、也不会被判未达成**（那不是「更聚焦」，那是**没有判据**）。

- [ ] **35. §2 的 **A2 已经被实测推翻了**，而它还是一条「工作假设」 —— 要不要翻案**（2026-10-23 实测发现，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.31）
  > **背景**：§2 的四项是**蓝图 §10 列出的四件待拍板的事**，2026-08-25 写下至今未答，
  > 本轮以**问卷超时自动采纳**的方式全部取推荐项，**并明写「它们是工作假设，不是你亲口确认过的结论」**。
  > **本波发现**：**其中 A2 已经被 §5.28 的实测推翻了**，而没人通知过它。
  >
  > **A2 原文**：是否接受 1 dispatcher + N backends → **接受**：**OMO Broker 唯一入口**；
  > AGE-v2 / resident / BCOS / SEMA / 各 cron / 各 launchd / aetherforge 双实例 / magpie 三实例
  > 冻结为后端、投影或仪表。
  >
  > **⚠ 实测与它不符（§5.28）**：**现役派工端是 `scripts/daily_jobs.sh`**
  > （shell 脚本，跑在 MBP 的 launchd `com.localbrain.daily-jobs.plist` 上）——
  > **既不是 Broker、也不是 dispatcher**。
  > 而 **Broker（`omo.resident.service_runner`）管的是「任务状态」，不是算力派工**；
  > 全工作区**零个 `lb-task` 客户端**（扫 9,999 个代码文件）。
  > ⇒ **「OMO Broker 唯一入口」这句话，今天与现役实现不符。**
  >
  > **三选一**：
  > 1. **翻案成「派工端保持现役形态，Broker **投递任务**给它」**
  >    —— 与 §8「**不新建 dispatcher**」一致，也与实测一致；
  >    代价：**§3.1 与 §5 W0 的通道收敛清单要跟着改措辞**。
  > 2. **维持 A2（Broker 唯一入口）**
  >    ⇒ 那就**需要新建 dispatcher**（Broker 直接发 `lb-task`）⇒ **撞 §8 的负向清单**
  >    ⇒ 需要你**明确豁免** §8 的那一条。**Agent 不会擅自豁免。**
  > 3. **只澄清不翻案**：把「OMO Broker 唯一入口」这句话**限定到「任务只从 Broker 进」**
  >    （而不是「协议由 Broker 发」）⇒ 语义上与现役实现兼容（`daily_jobs.sh` 确实跑在 Broker 旁边），
  >    但**§6 B2 的输入数字仍要按 §5.27 订正**（那是另一件事，已改）。
  >
  > **顺带已改的（不用你点头）**：§6 **B2** 的输入数字按 §5.27 订正
  > （「5 条 cron + 9 个调度脚本」→ **crontab 35 · launchd 带调度 25 · 合计 60**），
  > **B5** 补上 §5.28 的 **5 个真实前置**；§2 四项与 §6 五个 bet **全部补上了 §5.x 出处**。
  >
  > **Agent 可立刻做、零授权**：方案自审探针新增「§2/§6 假设层与 bet 层」段
  > （合同测试 **41 → 53 项**、变异 **27 → 37/37 全被抓住**，
  > **未新增任何门禁**）⇒ **以后「假设被推翻却没人知道」会被机器抓到。**
  > **在你拍板前，Agent 不改 §8 的负向清单、不新建任何 dispatcher。**
  >
  > **✅ 已落定（2026-10-23，§5.33）：选 3「只澄清不翻案」。**
  > **依据**：这是三个选项里**唯一不需要新代码、也不需要豁免 §8** 的那个 ——
  > ① 要改 §3.1 与 §5 W0 的措辞；② 要**新建 dispatcher**（＝撞 §8 负向清单，且要你豁免，
  > **Agent 不会擅自豁免**）；③ 只需**把「唯一入口」这个词限定清楚**，**语义与现役实现兼容**。
  > ⇒ **A2 的措辞已按 §5.33 改写**：**「唯一入口」限定为「任务只从 Broker 进（状态口径）」**，
  > **算力派工端保持现役形态 `scripts/daily_jobs.sh`**（**不新建 dispatcher**，§8 不动）。
  > ⚠ **这不等于「假设被推翻后没人管」** —— §5.31 加的机器检查照旧会抓
  > 「A# 条目追不到 §5.x 出处」，**这条纪律保留**。
  > **可推翻**：若你后来要让 Broker 真的投递 `lb-task`，那才走选项 ①（改措辞 ＋ 改 §3.1）。

- [ ] **34. 家庭域（`home-agent`）：**它在你点名的四个仓里，但方案里**一直没有它的位置** —— 现在有了读数，**要不要真的建**由你拍板**（2026-10-23 实测发现，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.30）
  > **为什么突然冒出来**：方案的「适用范围」**一开始就列了** `home-agent`（家庭域），
  > 但 §4 的九个角度、§6 的五个 bet、§5 的三个波次里**都没有它**。
  > 前面八波每一波都检查过「九角度 9/9 覆盖」—— **而四个仓里有一个从头到尾没有角度**。
  > ⇒ **推广规则第二十九版**：**覆盖度必须对着「适用范围」查，不是对着「角度列表」查**，
  > 否则**新加的对象永远不会被发现**（它不在那张列表里）。
  >
  > **实测结论 `[已验证]`**（`python3 scripts/home_domain_probe.py --mode reachability`，只读）：
  >
  > | 读数 | 值 |
  > |---|---|
  > | **仓的版本控制** | ❌ **`~/Project/home-agent` 不是 git 仓**（70 文件 / 2.8 MB）⇒ **零版本历史，改坏了无法回滚** |
  > | **报告新鲜度** | ⚠ **停更 8.3 天**（最新 2026-10-14 22:01）；最后状态是**「第四批已完成，全面目标未完成」**，阻塞＝**本机 Chrome 绑定失败**（`cgWindowNotFound`） |
  > | **HA 地址一致性** | ✅ **`ALIGNED`** —— 代码与文档**都只认 `192.168.31.5`**（提到该端口的行里 24 处都是它）⇒ **不是文档漂移，是设备不在了** |
  > | **家庭域调度** | ❌ **0 条**（本机 crontab ＋ launchd 用户级 ＋ 系统级）⇒ 报告里宣称的「巡检闭环 / kems-health 良好 / cross-check PASS」**没有调度在跑** |
  > | **知识面体量** | ⚠ `_knowledge` **8.2 GB / 2,923 文件**（占家庭域 **99.5%**），全是原始件（png 1451 · pdf 971 · **ape 316** 音频 …），**近 30 天只动 10 个** |
  > | **设备可达性** | ❌ **`DEVICE_OFFLINE`** —— 盒子不通，**但对照组（网关 ＋ NAS）都通** ⇒ **本机能到家庭网段 ⇒ 设备真的离线，不是「读不到」** |
  > | **接线度** | **0 / 3** |
  >
  > ✅ **但知识面是干净的**：域内 SSOT **声明与实物逐项对上**
  > （7 实例 ＝ 7 条 · 13 边 ＝ 13 条 · facts **14** · 模型 **3** · **零老化**）。
  > ⇒ **家庭域不是「坏了」，是「卡住 ＋ 单点 ＋ 没人看」。**
  >
  > ⚠ **真正的风险不是「没接线」，是「恢复点是单点」**：
  > 交付报告自己写着「上次自动备份 **2026-10-14 05:01** · **下次计划 2026-10-21 05:42**」，
  > 而**今天已是 10-23** ⇒ **那个备份窗口过去了，盒子又离线**
  > ⇒ **HA 恢复点停在 9 天前**，而**唯一那份加密后只在本机**
  > （**独立副本未做** —— NAS 暂缓、SSH 关闭只能 Web/SMB）⇒ **单点**。
  >
  > **需要你拍板（三选一）**：
  > 1. **纳入本轮建设** —— 那顺序是
  >    **① 盒子可达 ＋ 恢复点独立副本 → ② `home-agent` 仓进版本控制 → ③ 补调度 → ④ 才轮到 Agent 接入**。
  >    ⚠ 前两条**都要你本人动手**（物理接电/改地址；`git init` ＋ 推到某处）；
  >    ⚠ 我**不会**擅自 `git init` 一个不在范围内的仓，**也不会**擅自去改盒子。
  > 2. **不纳入**（长期独立） —— 那 §4.10 就变成一句**范围声明**，
  >    并把「**恢复点单点 ＋ 已 9 天没更新**」记成**独立风险**：
  >    **不占 §6 的 bet 名额，但要有人认领**（否则它会一直烂在那儿）。
  > 3. **先只做「恢复点」这一件事**（把 1 和 2 的差别缩小）——
  >    代价最小：**先让 HA 的自动备份有第二个落点**，其它全部以后再说。
  >
  > **Agent 可立刻做、零授权**：读数已做成**可复跑**
  > （`scripts/home_domain_probe.py`，**13 个探针**；合同测试 **48 项**、
  > 变异 **30/30 全被抓住**；**本轮不接 CI 门禁**，遵守 §4.9「不再加门禁」）。
  > **在你拍板前，Agent 不 `git init`、不改盒子、不动任何家庭域文件。**
  >
  > **✅ 已落定（2026-10-23，§5.33）：选 2「不纳入本轮建设」。**
  > **依据**：§6 的 bet 名额只有 5 个且**必须留给环 I**（蓝图 §10 的防复发条款）；
  > 家庭域的**接线**要 4 步（盒子可达 → 恢复点独立副本 → 仓进版本控制 → 补调度），
  > 其中**前两步必须你本人动手**（物理接电/改地址、`git init` ＋ 推送）⇒
  > **在本轮开工前它动不了** ⇒ 塞进本轮只会占一个名额却推进不了。
  > **由此产生的三条硬要求**：
  > 1. §4.10 变成一句**范围声明**（家庭域在本轮**不建设**），但**角度与读数保留** —— 探针照跑，
  >    家庭侧盘点照做（`reports/HOME-INVENTORY-*.md`）。
  > 2. **「恢复点单点 ＋ 已 9 天没更新」记为独立风险**（**不占 bet 名额**）：
  >    唯一副本加密后**只在本机**、NAS 暂缓且 SSH 关闭 ⇒ 要一个**独立落点**。
  >    ⚠ **这个风险 Agent 消不掉**（要做备份得先有第二个落点）⇒ **认领人 = 你本人**。
  > 3. **复查点**：每次家庭侧盘点时复核「盒子是否回来 / 恢复点是否更新」——
  >    `home_domain_probe --mode reachability` 已能判**真离线**（带对照组），可直接用。
  > **可推翻**：你说「纳入」我就把顺序倒过来 —— 但**前两步仍要你动手**。

- [ ] **36. §9「行动页」的覆盖范围：这一页只接住了「方案产生」的待办，老运维清单里还有 8 条未完成的不在这一页** —— 是有意的范围声明，还是漏（2026-10-23 实测发现，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.32）
  > **本轮实测**：§9 的引用清单停在 **#31**，而 §5.28–§5.31 又产生了 **#32 / #33 / #34 / #35**，
  > **加上更早漏掉的 #17** ⇒ **5 个方案待办在你的行动入口上到不了**。
  > ⚠ 其中 **#33 / #34 / #35 是要你拍板的事** —— 它们此前**根本不在 §9 上**。
  >
  > **探针现在的判据**：凡是**正文引用了方案文档**、且**未完成**的待办，都必须能从 §9 到达。
  > ⇒ 这条判据是**从文档推导**的（**不写死条目编号**），以后新加的方案待办会自动进检查。
  >
  > **于是还剩一层范围问题**：`tasks/USER-ACTIONS.md` 里**未完成的非方案待办**共 **10 条**，
  > 其中 **#14** 与 **9b** 已在 §9 上，**另 8 条不在**：
  > **#1 随身 WiFi 型号 / #3 Bark 推送 / #4 PVE 2FA / #9e NAS 到底是哪台 / #10 VPS 清单 /
  > #11 vmbr1 沙盒网迁移 / #15 UOS 办公电脑 / #16 bot-05 掉线原因**。
  >
  > **需要你拍板（二选一）**：
  > 1. **有意的范围声明** —— §9 只管「本方案产生的待办」，老运维清单**不进这一页**
  >    （它们另有 `tasks/PROGRESS.md` 承载）。
  >    ⚠ 代价：**#16 bot-05 掉线原因**（与 §5.28 直接相关）与 **#9b 随身 WiFi 型号**
  >    （明天就要动）**不会从 §9 的清单里冒出来**。
  > 2. **要接进来** —— 那 §9 的清单再加 8 条。
  >    ⚠ **但这会让 §9 从「四件事」变成「十几条」** ⇒ 真要接，**建议另开一页**
  >    （§9 留「本方案的动作」，老运维清单另立一页并互相链接），
  >    **而不是把这一页撑成一个总清单** —— 撑大就等于没有入口。
  >
  > **Agent 的建议**：选 **1（有意的范围声明）**，并把 **#16 与 9b** 这两条
  > （**与方案直接相关** / **明天就要动**）**显式提到 §9 的正文里**（不占编号清单）——
  > 这样**页还是四件事**，但**你要动的东西不会漏**。
  >
  > **✅ 已落定（2026-10-23，§5.33）：选 1（有意的范围声明）**，并**照上面那条建议执行** ——
  > **#16**（bot-05 掉线原因，已与 §5.28 的「bot-05 worker 未监听 ＋ 登录通道断」并到一起）
  > 与 **9b**（随身 WiFi 型号，明天就要动）**已写进 §9 的正文**（不占编号清单）。
  > **依据**：这一页的职责是「**本方案产生的动作**」，不是运维总清单 ——
  > 把 8 条老运维待办塞进来 ⇒ **页从「四件事」变成「十几件事」** ⇒ **等于没有入口**。
  > ⚠ **代价写明**：老运维清单的推进靠 `tasks/PROGRESS.md` 与每日巡检，**不靠这一页**。
  > **可推翻**：你说要合并，我就把 §9 拆成两页（方案动作 / 运维动作）并互相链接。

- [ ] **37. 路由链断在**版本上界** —— 主因已修（可路由 8/28 → 15/28），剩下 3 条坏引用 ＋ W0-7 内存**（2026-10-23 实测发现并**三次订正**，**§5.44**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.42 ＋ §5.43 ＋ §5.44）
  > **⚠ 本条被自查推翻过三次 —— 下面是第四版（最终版）。**
  > **第一版**（错）：「客户端要的档位 `reasoning` 不在路由表 ⇒ 每次 `no_candidate` ⇒ 要补一条 `reasoning` 档位」。
  > **实测证伪**：`routes/plan model_id=reasoning` → **`E404 model not configured`** ⇒ `reasoning` **不是 omlxcd 的模型名**，
  > 它是**网关自己的档位名**（门面 opus/reasoning/general 三档），网关**本地映射**成 `mythos-fast` 再发给 omlxc；
  > 且**网关日志里 `no_candidate` 出现 0 次** ⇒ **那 6,364 次失败根本不是网关发起的**。
  > **第二版**（也错）：「真正卡的是路由链 15% 成功率」⇒ **口径错**：omlxcd 层 15%，**网关层 100%**（POST 全部 200）——
  > 但**每一次都先在本地失败、再花钱走云端**。
  > **第三版**（还是错，**§5.44 推翻**）：「根因是 oMLX App 的**推理整台挂死**」⇒ **只对了一半**：
  > 挂死是真的（外置卷 `/Volumes/Model` 文件系统卡死，MBP 重启后自愈），但**挂死解释不了「探活超时」** ——
  > 实测真实推理 **0.09–0.12 s**、`/api/status` **3 ms**、`/v1/models` **6.6 ms** ⇒ **端点全快、模型完全正常**。
  > ⇒ **真正的持久根因是版本上界**（见下面「第四次订正」）。
  >
  > **最终版（第三版）实测结论 `[已验证]`**（全部只读，MBP）：
  >
  > | 读数 | 值 |
  > |---|---|
  > | 路由表声明模型数 | **28** |
  > | **真能选出候选**（`available ∧ ready`） | **8 = 28.6%** |
  > | **MBP 本机落点 → 可路由** | **22 → 1（4.5%）**；mini + y7000p 是 **11 → 8（72.7%）** |
  > | **加载着却不可路由** | **1** —— `mythos-fast`（`loaded=True` 却 `available=False`） |
  > | omlxcd 请求账 | 成功 **23,218**（最后一次 **2026-10-22T08:22:51Z**）· **`no_candidate` 6,364（至今仍在持续）**；其余错误码全在 10-21 前停 |
  > | 网关层 | `POST /v1/chat/completions` **全部 200**；**`cloud_upstream` 兜底 418 次** |
  >
  > **根因链（每一环只读实测）**：
  > ① **oMLX App 的推理整台挂死** —— 对 `127.0.0.0:8000` 发 `max_tokens=1`：`mythos-fast` 首字节 2.86s 后卡住、
  > **90s 超时、返回体为空**；`coding-next`/`qwen-3.6-35b`/`gemma-4-e2b-it-mlx-8bit`/`embedding` **全部 25s 挂死**；
  > **同机 LM Studio 0.049s 返回**。进程：`omlx.server` **0.0% CPU、RSS 366 MB、无子进程**；
  > MBP `swap 13.25G/14G`、`PhysMem 137G used / 仅 2516M unused`。
  > ② **探活必然超时** —— `config.toml` 里 `probe_model_id="mythos-fast"`、`probe_timeout_seconds=10.0`。
  > ③ **omlxcd 一票否决整个后端** —— `backend probe timed out/failed: mbp-m5-max-128g-omlx-app`
  > ⇒ 该后端 **8 个落点全灭** ⇒ 路由表里 **27/28 选不出候选** ⇒ **`no_candidate`**。
  > ④ **全部落云端** —— 网关反复 `mythos-fast failed [cloud_upstream]: oMLX App/legacy 本地后端不可用,
  > 无 LM Link 兜底, 无 Ollama 兜底` ⇒ **用户看不出异常，但账单在涨**。
  > ⑤ **断点不是配置改出来的** —— `config_revision` 恒为 `scheduler-v1`、`config.toml` mtime **2026-10-10**；
  > 成功时间线：**10-22 08:00Z 前** 11–12 次/小时零失败 → **08:00Z 起** 33–36 次/小时零成功。
  > ⚠ **这个病 6 周前就写在配置注释里了**（`config.toml` 的 **2026-09-25** 那段逐字描述了同一失败模式并写了修法）
  > ⇒ **修法写进去了，同一个病还在** ⇒ 「注释里写着已修」**不是读数**。
  >
  > **需要你点头的事（顺序不可颠倒）**：
  > **【⚠⚠ 2026-10-23 夜第四次订正（§5.44）—— 主因已定位并已修，本条剩下的是次要项】**
  > **根因不是「推理挂死」，是**版本上界**：omlxcd 的 `omlx_app` 适配器里有一行**硬编码**
  > `DEFAULT_MAXIMUM_VERSION = (0, 7, 0)`，而 oMLX App 已是 **`0.7.2`**
  > ⇒ 判定越界（比较是**严格小于** `(0,5,0) <= v < (0,7,0)`）⇒ `_incompatible_snapshot()`
  > ⇒ **整个 `mbp-m5-max-128g-omlx-app` 后端的 8 个落点全灭** ⇒ **可路由模型只剩 8/28（28.6%）**。
  > ⚠ **`composition.py` 构造适配器时不传版本参数 ⇒ 没有任何配置可以覆盖 ⇒ 只能改源码。**
  > ⚠ **同一个病复发过两次**：2026-08-26（App `0.6.2` / 上界 `(0,6,0)`，当时把上界提到 `(0,7,0)` 修的，
  > adapter 注释里逐字写着）→ **2026-10-22**（App `0.7.2` / 上界 `(0,7,0)`，**无人记得改**）。
  >
  > **已修（获当次授权）**：改两处的一行常量 `(0,7,0) → (0,8,0)`
  > （**已安装副本 ＋ 源码仓，各留一个带时间戳的 `.bak`**）＋ 重启 omlxcd。
  > **验证（修前 → 修后）**：可路由 **9/28 → 15/28**（32.1% → 53.6%）· **该后端落点 0/8 → 8/8** ·
  > 「加载着却不可路由」**1 → 0** · `mythos-fast` 由 `loaded=True/available=False` → **available+ready** ·
  > **请求账修后 15 分钟窗 3/3 = 100%**（最后一次成功 **2026-10-23T13:10:10Z**；此前 32 小时零成功）。
  > ⚠ **从今往后有机检**：探针第 7 层（`read_version_compat` / `summarize_version_compat`）
  > ⇒ **越界并入既有 `config_drift`（退出码 2，未加新退出码）**
  > ⇒ 「需要人记得改的常量」从此不再靠人记得（推广规则第六十七版）。
  >
  > **所以本条剩下的是**（顺序已按 §5.45 订正）：
  > 1. ⚠⚠ **【§5.45 订正：3 条坏引用的性质变了】** —— 全仓 grep 查实：**omlxcd 的 `policies` 整块
  >    **没有运行时消费方**（`presets` / `fallbacks` / `ollama_fallbacks` / `resident_models` /
  >    `sampling_defaults` / `legacy_extensions` 只出现在 schema、migration、测试、文档里；
  >    生产代码**只有 `daemon/composition.py:1459` 读 `policies.idle_ttl_seconds`**）。
  >    ⇒ **真正决定路由的是 `models` ＋ `placements` ＋ `backends` ＋ `nodes`**；
  >    ⇒ **兜底链不是 `policies.fallbacks`，是 `scheduler/planner.py` 的 `candidate_ids`**。
  >    ⇒ ⇒ **改这 3 条不影响任何运行时行为** ⇒ 它们是**死配置里的悬空引用**，不是「兜底链断了」。
  >    ⇒ ⇒ **也订正 §5.42/§5.43 的两条归因**：①「兜底链自己也是断的」❌（真话是「**根本没接**」）；
  >    ②「splash 是被 `fallbacks.coding-next` 按需拉起的」❌（它引用的是死配置块 ⇒ 真凶另找）。
  >    ⇒ **所以这 3 条从「次因」降级为「最后做」**，处置见 **[#40](tasks/USER-ACTIONS.md)**。
  > 2. **W0-7 的内存优先级要翻回来**（§5.43 推翻 §5.42）—— MBP 的内存压力是**上游**：
  >    `swap 13.25G/14G` ＋ `PhysMem 137G used / 仅 2516M unused` ⇒ **内存止血不是假优先级，是真上游**。
  > 3. **「补一条 `reasoning` 档位」继续降级 —— 而且理由要换**：`reasoning` 是**网关的档位名**，
  >    网关**已经能映射**（近 5000 行日志里 **52 次 `model=reasoning` 全部成功**）；
  >    ⚠ **omlxcd 根本没有档位概念**（`policies.presets` 没人读）⇒ `E404` 是**设计如此**，不是「映射断了」。
  >    ⇒ **补进 omlxcd 的 models 表解决不了任何一个失败请求**。
  > 4. **本波新增的两个收尾动作**（`:8000` 宿主 ＋ 源码仓推不推）⇒ 已立为独立条目 **[#38](tasks/USER-ACTIONS.md)**。
  > 5. ⚠⚠ **【§5.45 订正】剩下的最大缺口不是「模型没加载」，是**后端被判死**：**
  >    `mbp-m5-max-128g-lm_studio` 的 **12 条落点一条都不能用**，而 §5.43 记的「库存 75 → 1」
  >    **把因果搞反了**。真因是 **omlc 自己的一个 pydantic 校验 bug**：
  >    `readiness_probe` 默认 `"state"` ⇒ 适配器声明 `generation_ready=True`，
  >    但 `CapabilitySnapshot` 的校验器要求「`generation_ready=True` ⇒ 必须有 model」，
  >    而本机 LM Studio 此刻清单为空 ⇒ **`discover()` 抛 ValidationError ⇒ 整个后端被一票否决**
  >    ⇒ **连加载着的 `qwen3.6-35b-a3b-splash` 一起灭**。
  >    ⇒ **而且它自锁**（被判死 ⇒ 不派活 ⇒ 没流量 ⇒ JIT 不加载 ⇒ 清单更空 ⇒ 更失败）。
  >    ⇒ **修法与授权见新条目 [#39](tasks/USER-ACTIONS.md)**。
  >
  > **Agent 可立刻做、零授权**：这两层读数已做成**可复跑**
  > （探针 `summarize_model_availability` / `read_model_availability`，**只用 `GET` ＋ Unix socket**；
  > 版本层 `summarize_version_compat` / `read_version_compat`，**只** `GET /api/status` ＋ 读一个源码文件），
  > 合同测试 **152 项**、变异 **10/10 ＋ V01–V10 10/10 全被抓住**；
  > ⚠ **可路由层不并入 `config_drift`**（运行时可用性 ≠ 配置漂移）⇒ **未加新退出码**；
  > ⚠ **版本层并入 `config_drift`**（声明与实测互相矛盾 ⇒ 必须红）⇒ **沿用退出码 2**。
  > **在你点头前，Agent 不重启任何进程、不加载任何模型、不改路由表。**
  > ⚠ **本条与 #25 是两件事**：#25 查的是**落点**（模型在不在它声明的端点上）；
  > 本条查的是**运行时能不能选出候选**（选出来了没有）—— **两者可以同时为真**。
  > ⚠⚠⚠ **2026-10-24 再订正（§5.64）—— 本条「内存」那一半的结论整个变了**：
  > - **MBP 的 swap 49 350.62M / 50 176M（98.4%）是**历史残留**，不是当前压力**：
  >   内存压力 **37%** · 空闲页 **≈ 11.1 GB** · `omlx-server` **只换出 175.9 MB（1%）** ⇒
  >   **那 49 GB 里没有 omlx**（macOS 不主动收缩 swap ⇒ 峰值旧账一直挂着）⇒
  >   ⇒ **「内存不足」不是当前约束** ⇒ **本条紧迫性下降**。
  > - ⚠ **口径订正（这条本身就是病灶）**：§5.41 记的三台内存（8.7 / 10 / 19 GB）是 **`ps` 的 RSS**，
  >   **在 macOS 上不可信** ⇒ 同一进程 `vmmap -summary` 的 **Physical footprint** 差 **2.5 倍**
  >   （MBP **7.7 GB vs 19.2 GB**；mini 更极端：**RSS 0.05 GB vs footprint 8.5 GB**）。
  >   ⇒ **§5.41 的三台数字作废**（重算见方案 §4.1 拍板项 6 与 §5.64 ②）。
  > - ⇒ **剩下的「W0-7 内存」不再是「止血」**，而是「**查清谁在每 47 秒拉起一个必失败的后端**」
  >   （病根见 **[#39](tasks/USER-ACTIONS.md)**）⇒ **W0-7 的验收标志「MBP swap 归零」随之作废**
  >   （回收它要重启/系统动作）⇒ 换成「**MBP 内存压力 < 50% 且 `omlx-server` 无重复实例**」。
  > - ⇒ **3 条坏引用仍降级为死配置**（§5.45 结论不变）⇒ 处置见 **[#40](tasks/USER-ACTIONS.md)**；
  >   ⚠ 但 **§5.64 实测：`policies.fallbacks` 里另有 3 条指向「存在但当前不可用」的模型**
  >   ⇒ **「死配置」不等于「无害」**（将来一旦接线，它们会立刻变成 3 条真死链）。
  > - ⇒ **「补 `reasoning` 档位」继续降级**（理由不变：网关已经能映射，omlxcd 没有档位概念）。
  >
  > ⚠⚠⚠ **2026-10-24 13:2x 补（§5.75）—— 这条降级的**代价**现在被量出来了**：
  > - ⚠ **「omlxcd 没有档位概念」这件事，在 omlxcd 的请求账里留下了一个 29 小时的洞**：
  >   实测（MBP `state.db`，`measured_from 2026-10-24T05:2xZ`）：
  >   **24 小时里 295 次失败中 273 次是 `no_candidate`**
  >   ⇒ **每一次的 33 个落点都写着 `model_mismatch`** ⇒ **要的模型一个落点都没有**
  >   （⚠⚠⚠ **§5.76 订正：这句话只对**事故段**（`10-22T08 → 10-23T12`）成立 —— 近 24h 的失败是另一种形状，见下面 §5.76 补**）。
  > - ✅ **肇事者已查实**：`~/.local/log/com.local.aictl-verify-daily.out.log` 里
  >   `"kind": "quick"` 那条写着 **`"fail": 3, "fallback": 1`**
  >   ⇒ ⇒ **与请求账「3 失败 + 1 成功」精确吻合**
  >   ⇒ ⇒ **仪表 `aictl-verify` 每 5 分钟验 3 个目标 ＋ 1 次兜底**；
  >   **那 3 个目标是 `virtual_targets`（phosphene 图像/视频，由 `phosphene_adapter` 直接处理）**
  >   ⇒ ⇒ **按设计就不在任何后端清单里** ⇒ ⇒ **必然 `no_candidate`**。
  > - ⚠⚠⚠ **⇒ 代价有两条**：
  >   ① **「端到端成功率」这一格从来不是业务成功率**（分母里混着仪表自检流量）
  >      ⇒ 方案 §0.1/§7 已按 §5.75 改口径（**干净窗 ＋ 污染标志 ＋ 「不可归因」声明**）；
  >   ② ⚠ **仪表验的是「别名」**（`重推理(opus)` / `日常编码(sonnet)` / `视觉思考(vision-think)` /
  >      `向量(embedding)` / `语音合成(tts)` / `决策(decide)`）
  >      ⇒ ⇒ **这些名字在 omlxcd 路由表里一个都没有** ⇒ ⇒ **「别名 → 目标」只存在于门面**
  >      ⇒ ⇒ **⇒ 仪表要么改去验「目标 → 后端」那一环，要么让 omlxcd 认识别名**
  >      ⇒ ⇒ **这是「哪一层负责别名解析」的产品取舍**（**属拍板，不是实现细节**）
  >      ⇒ ⇒ **本波没有动它**（探针只把「不可归因」变成可机检的事实）。
  >
  > ⚠⚠⚠ **2026-10-24 14:0x 补（§5.76）—— 上面那条「273 次全是 `model_mismatch`」只对事故段成立**：
  > - ✅ **失败现在可归因了（治本做完）**：omlcx 上游 **PR 104**（`4fcc19e`，schema **v4 → v5**）给
  >   `request_metrics` ＋ `route_audits` 各加一列 `requested_model` ⇒ **两台机已换包、活库已迁移（行数零丢失）**
  >   ⇒ ⇒ **能力位已变绿**，实测「点名」生效：升级后 5 笔请求**全部**带 `requested_model = mythos-fast`
  >   （而落点是 `mythos-fast-local` ⇒ ⇒ **「要的模型」与「实际落点」从此可分开看**）。
  > - ⚠⚠⚠ **订正上面那条补**：实测（MBP，`measured_from 2026-10-24T06:1xZ`）**滚动 24h 窗内 262 次失败
  >   按当次 `route_audits` 判定 ⇒ 全部是「业务失败」** —— **231 次**是「唯一理由 `unavailable`」
  >   （= **要的模型有落点、落点当时不可用**）、**18 次**是「选中后失败」、**3 次**是「选中后 `authorization_denied`」
  >   ⇒ ⇒ **近 24h 里没有一次是「要的模型一个落点都没有」** ⇒ ⇒ **那 45.5% 不是被仪表自检污染的数，
  >   它就是业务成功率**（⚠ **§5.77 二次订正：事故段里也是配置洞型那句是错的** —— 实测**事故段
  >   990/990 是「落点不可用型」，`CONFIG_HOLE` = 0** ⇒ **故障形态从未变过**）。
  > - ⇒ **「哪一层负责别名解析」这个取舍本身不变**（仪表验**别名**、omlxcd 只有**物理面** ⇒ **两边从根上不相交**），
  >   **但理由换了一条**：**「3 个虚拟目标」并不是近 24h 那 262 次失败** ⇒ ⇒ **要重估的是「落点不可用」这条线**
  >   （⇒ 与 #43「45 秒 `loaded` 缓存窗口」相邻）⇒ **待拍板项保持不变**。
  > - ⚠ **存量不可回溯**：那 262 次失败**全发生在加列之前** ⇒ `requested_model` 为 `NULL`
  >   ⇒ ⇒ **老数据永远不可归因** ⇒ 探针只能报「**业务成功率上界**（排除项不可审计）」。
  > - ⚠⚠⚠⚠⚠ **2026-10-24 07:2x 补（§5.77）—— 这一波否证了 §5.76 自己的两条结论**：
  >   - ❌ **「事故段＝配置洞型」是错的**：实测**事故段 990 次失败 990/990 是 `BUSINESS`**；
  >     ⚠⚠⚠ **全账 8284 次失败**（`2026-08-11T22:53:09Z → 2026-10-24T01:17:03Z`，**371 个有失败的小时**）
  >     里 **`CONFIG_HOLE` = 0**、`UNCLASSIFIED` = 0、`NO_AUDIT` = 0 ⇒ ⇒ **形状从未变过**。
  >   - ❌ **「重启清掉了 `unavailable` 状态」这个假设被否证**：**最后一次失败 `2026-10-24T01:17:03.596Z`**
  >     **比 omlxcd 重启（`2026-10-24T05:52–05:53Z`）早 4 小时 35 分** ⇒ ⇒ **失败先停、重启后到**。
  >   - ✅ **【已验证】29 小时黑箱的根因**：oMLX App `0.7.2` **> 适配器硬编码上界 `(0,7,0)`**
  >     ⇒ **`_incompatible_snapshot()` ⇒ `compatible=False` ＋ `model_available=False`**
  >     ⇒ ⇒ ⚠ **`capability.*` 是后端级布尔，却被 AND 进每一条落点** ⇒ **12 条落点全灭**
  >     ⇒ ⇒ ⚠ **planner 先判 `model_id`** ⇒ **其余 11 条连「不可用」都没留下**（爆炸半径不可见）
  >     ⇒ ⇒ ⚠ **`mythos-fast` 当时只有一条落点** ⇒ ⇒ **每笔请求都 `no_candidate`**（988/990）。
  >   - ✅ **【已验证】恢复不是自愈**：真正恢复时刻 **`2026-10-23T12:54:53.400Z`**，
  >     与 §5.44 **版本上界修复的部署**（commit `1f75cf5`，`12:56:00Z`）**相差 67 秒**。
  >   - ⚠⚠ **探针侧查出一个自己的 bug**：**可审计性算错了分母**（挂在「点不出名字」上，
  >     而分类判据**不需要** `requested_model`）⇒ ⇒ **排除集本来就是空的** ⇒ **那个率其实是实测值**
  >     ⇒ ⇒ **§5.77 已修**（`business_rate_auditable` 改按「分不出来的失败」判；
  >     `UNCLASSIFIED`/`NO_AUDIT` 不许从分母消失；两类分列报）。
  >   - ⚠⚠ **新增「失败 → 后端归因」层**：**爆炸半径** ＋ **「所有落点都不可路由、而端点其实活着」**
  >     ⇒ ⇒ **整个后端被判死这一类现在能机检**（§5.44 那一类）；**只报、不拦**。
  >   - ⇒ **「哪一层负责别名解析」这个取舍本身仍然不变**（仪表验**别名**、omlxcd 只有**物理面**
  >     ⇒ **两边从根上不相交**）—— ⚠ **但理由再换一条**：现在查清的是「**落点不可用**」这条线的
  >     **根因**（**后端级判死**，不是模型不在路由表）⇒ ⇒ **要重估的是「后端级判死怎么变成可观测的」**
  >     （上游要不要给落点写**后端级原因** ⇒ **属上游 PR，尚未做**）⇒ **待拍板项保持不变**。

- [ ] **38. §5.44/§5.45 的两个收尾：**`:8000` 归谁保活** ＋ 源码仓那一行推不推**（2026-10-23 夜，**§5.44 ＋ §5.45**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.44 ＋ §5.45）
  > **背景（都是这两波的副产品，Agent 不能替你决定）**：
  > ① ⚠⚠ **【§5.45 订正】「删守卫」这件事本身问错了 —— 该问的是「`:8000` 归谁保活」**
  >    `~/.local/bin/omlx-ensure-loop.sh` 有**两件事**，不是一件：
  >    · **(A) `:8000` 保活**（`port_up` 失败 ⇒ `omlx start`）
  >    · **(B) `placement_stuck` 守卫**（源码里逐字写着「**TODO: omlxc 修复后删除守卫**」）
  >    ⇒ **(B) 现在永远不会触发**（那正是 §5.44 修掉的病）⇒ **可以退役**；
  >    ⇒ ⚠ **但只删 (B) 会丢掉 (A)**；而 **(A) 现在也失效** —— `:8000` 一直 up（`port_up` 恒真），
  >    就算 down，`"$OMLX" start` 也**连不上 oMLX.app 的 control socket（GUI 进程已死）**
  >    ⇒ `~/.omlx/logs/ensure-loop.log` 里三次「守卫触发 … 重启 oMLX」
  >    **全部失败于 `Port 8000 is in use by PID 8967`** ⇒ **它从来没成功重启过任何东西**。
  >    ⚠ **而且它现在压根没在跑** —— 由 `.zprofile` 播种（每开一个登录终端播种一次），
  >    MBP 重启后没有新的登录 shell ⇒ `ps` 里没有这个进程。
  >    ⇒ **真正的抉择点在别处（`:8000` 的宿主不唯一）**：
  >    · `com.local.omlx-headless`（launchd，`KeepAlive=true`）**`runs = 3768`**、
  >      `last exit code = 3`、`state = spawn scheduled` ⇒ **它在疯狂重试并失败**；
  >    · **实际在服务 `:8000` 的是 `omlx-server` PID 925，其父进程是 oMLX.app 的 GUI（PID 735）**
  >      ⇒ **launchd 的 KeepAlive 根本没保住 `:8000`，是 GUI 在保** ⇒ **两个保活机制在抢同一个端口**。
  >    ⇒ ⚠ **这也解释了 §5.43 那次「重启后 `:8000` 一度 120+ 秒未起」** ——
  >    `launchctl kickstart -k gui/501/com.local.omlx-headless` **踢的是那个正在失败重试的 job**，
  >    真正服务的进程是 GUI 派生的那个 ⇒ **两个竞争者互相踩**。
  >    ⇒ **所以要你定的不是「删不删脚本」，而是三选一**：
  >    ① **oMLX.app GUI**（现在的事实）② **launchd headless**（需先查清它为什么 `exit 3`）
  >    ③ **ensure-loop**（需先让它真能拉起）。
  >    ⇒ **无论选哪个**，退役动作都包括：删 `placement_stuck` 段 ＋ 清 `.zprofile:52-53` 的播种
  >    ＋ 清 `~/.omlx/run/ensure-loop.pid` 与 `/tmp/.omlx-server-ensure.lock` 残留锁
  >    ＋ 归档 `~/.omlx/logs/ensure-loop.log`。
  >    ⚠ **动 launchd / `.zprofile` / 调度入口 ⇒ 需你点头。**
  > ② **源码仓 `~/Workspace/projects/omlxc` 的那一行要不要推远端** ——
  >    本波在 MBP 上开了分支 **`fix/omlx-app-version-bound-0.8`**（commit **`1f75cf5`**，
  >    **只含 1 个文件 / 1 行**，他人未提交改动**未被卷入**），**未推远端**。
  >    ⚠ **为什么不自作主张推**：那个仓 **本地 `main` 落后 origin/main 14 个提交**，
  >    且工作区有**他人未提交的改动**（`~/Workspace/projects/omlxc/scripts/compute-mesh-pulse.py`）⇒ 推之前要先确认怎么合。
  > ③ ⚠ **顺带发现的一处不一致（要你选口径）**：**mini 上也有同一份源码副本**
  >    （`~/Workspace/projects/omlxc/src/omlxc/adapters/omlx_app.py`），
  >    **本波只改了 MBP 的两处** ⇒ **mini 那份仍是 `(0, 7, 0)`**。
  >    ⚠ **运行上无影响**（mini 没有 omlxcd，也没有那个 uv 工具安装），
  >    **但两机源码副本现在不一致** ⇒ **正确修法是让两台从同一个 commit 取**
  >    （推了远端之后，两台都 fetch 那个分支）⇒ **如果你不推远端**，至少要知道 mini 那份**还是坏的**。
  >
  > **Agent 可立刻做、零授权**：**探针第 7 层已机检版本兼容性**
  > （`read_version_compat` / `summarize_version_compat`，
  > **只** `GET /api/status` ＋ 读一个源码文件）⇒ **越界会判红**
  > （并入既有 `config_drift`，**退出码 2，未加新退出码**）。
  > ⇒ **「再升一次 oMLX App 又静默毒死整个后端」这件事，现在会被自动发现。**
  >
  > ⚠⚠⚠ **2026-10-24 升级（§5.67）—— ② 这一条已经不是「推不推」，是「D0 的地基」**
  > - **实测（MBP，只读）**：**已装的 `omlxc 3.4.0` 里那一行是手工改的** ——
  >   `~/.local/share/uv/tools/omlxc/lib/python3.13/site-packages/omlxc/adapters/omlx_app.py`
  >   的 `DEFAULT_MAXIMUM_VERSION` = **`(0, 8, 0)`**，而同目录留着
  >   `.bak-20261023T205254`（**实测 diff 就这一行**：`(0,7,0)` → `(0,8,0)`）。
  > - **app 自报 `version: "0.7.2"`**（`GET :8000/api/status`）；
  >   判据是 `not (self._minimum_version <= version < self._maximum_version)` ⇒ **上界是开区间**。
  > - ⇒ ⇒ **原上界 `(0,7,0)` 下 app 不兼容** ⇒ `omlx_app.discover()` 直接返回 `_incompatible_snapshot`
  >   ⇒ **整个 `omlx-app` 后端 stale** ⇒ **8 条（现 12 条）落点全灭**。
  > - ⇒ ⇒ **任何人重装 / 升级 omlxc，主力后端就没了** —— **而且 §5.67 刚做的 D0″ 那 4 条新落点也跟着没。**
  > - ⇒ **`#38` 的 ② 从「可选项」变成「耐久性前提」**：
  >   **推远端（或至少出一版可重装的发行包）＝ 让这套配置在重装后仍然成立。**
  >   ⚠ **但推之前仍要先解决**：那个仓 **本地 `main` 落后 origin/main 14 个提交** ＋ **他人未提交改动**。
  > - ⇒ **③ mini 那份副本仍是 `(0, 7, 0)`** ⇒ 结论不变：**两机必须从同一个 commit 取**。
  > - ⇒ **顺带**：`omlx daemon reload` **是被文档化的空操作**（CLI docstring 承诺「in-place reload」，
  >   实现只做「磁盘配置 vs 进程已加载配置」的 sha256 比对 ⇒ 回你一句「run `omlxc daemon restart` to apply it」）
  >   ⇒ **改配置必须 `restart`**；但 `reload` 是个好仪器（改完报 `stale`、重启完报 `reloaded`）。
  >
  > ⚠⚠⚠ **2026-10-24 再订正（§5.68）—— ② 的分支已经推上去了，但「合进 main」仍待你拍板**
  > - **已推远端**：`fix/omlx-app-version-bound-0.8`（`1f75cf5`，1 文件 1 行）·
  >   **`fix/runtime-compat-20261024`（`dc70cab`，3 commit）** —— 后者含「版本上界 ＋ E1/E2 ＋ API 异常日志」三件事。
  >   ⚠ **推法**：在**独立 worktree** `/Users/xiamingxing/Project/omlcx-compat-20261024` 上做的
  >   ⇒ **主工作区 `~/Workspace/projects/omlxc` 的他人 dirty（`~/Workspace/projects/omlxc/scripts/compute-mesh-pulse.py`）一行没碰**。
  > - ⚠⚠⚠ **顺带查实一件更值得记的事：那一行改动「从未跑过测试」** ——
  >   2026-10-23 手工改已装包 ＋ 开源码分支，**两处都没跑过测试套件**。
  >   §5.68 全量跑出来：`tests/unit/test_omlx_app_adapter.py::test_discovery_fails_closed_on_status_or_version_drift[status_response6]`
  >   **红** —— 拒绝清单里还写着 `0.7.0` 不合法，而**新上界 `(0,8,0)` 下 `0.7.0` 已合法** ⇒ 夹具已对齐到 `0.8.0`。
  >   ⇒ ⇒ **一行改动 ＋ 一句注释 ＋ 零测试 ⇒ 它悄悄改了一个契约。**
  >   ⇒ ⇒ **这比我这次改的两处更值得记**：前两处是「写错了」，这一处是「写对了也没人知道它对不对」。
  > - ⇒ **现在只剩两件要你定**：
  >   ① **要不要把这两个分支合进 `omlcx` 的 `main`** ——
  >   ⚠ **该仓 `main` 落后 origin/main 14 个提交**，且主工作区有他人未提交改动 ⇒ **合并口径要你定**（我不会去动他人 dirty）。
  >   ⇒ **不合并的代价**（要你知道，不是吓你）：**已装包的补丁仍然是手工改的** ⇒ **重装 `omlxc` 即全灭**（⚠⚠⚠ **⚠ 这一段已是历史** —— ✅ **上游 `365648f`（PR 99）已把上界改成 `(0,8,0)`**，两台机已装包也都是 `(0,8,0)` ⇒ ⇒ **现在不再靠手改补丁撑着**；⚠ **但「重装即全灭」这个教训仍然成立** ⇒ **别再手改已装包**）；
  >   ⇒ **合并的收益**：重装后配置仍成立，且 `omlx-app` 后端不再依赖「某个人记得手动改一行」。
  >   ② **`:8000` 归谁保活三选一**（GUI 在保 · launchd headless 退出码 3 · ensure-loop 需先修）—— **结论不变**。
  > - ✅ **Agent 可立刻做、零授权**：探针第 7 层的版本兼容性机检**已生效**（越界并入 `config_drift`，**退出码 2，未加新退出码**）——
  >   ⇒ **「再升一次 oMLX App 又静默毒死整个后端」现在会被自动发现。**
  > - ⇒ **本波在 omlxc 仓做的改动全部有据可查**：源码分支已推 ＋ 已装包留了带时间戳的备份
  >   （`adapters/lmstudio.py.bak-20261024T063807` · `api/app.py.bak-20261024T064551`）⇒ **每一步都能回滚**。
  >
  > ⚠⚠⚠⚠ **2026-10-24 订正（§5.69）—— 本条缩小了一大截：「版本上界」那块已经不需要你了**
  > - ✅ **版本上界的源码修复已经上游** —— `origin/main` 有
  >   **`365648f fix(omlx-app): allow 0.7.x app version`**（上游 PR 99，2026-10-24 **07:07**）
  >   ⇒ `DEFAULT_MAXIMUM_VERSION = (0, 8, 0)` **已在源码里**。
  >   ⇒ ⇒ **我那个 `fix/omlx-app-version-bound-0.8`（`1f75cf5`）分支作废、不必合并。**
  >   ⇒ ⇒ **「重装即全灭」的地基其实已经补上了**（前提：重装的版本 ≥ `365648f`）。
  > - ⇒ **本条现在只剩两件**：
  >   ① **把 `fix/lm-local-control-20261024` 合进 `omlcx` 的 `main`** ——
  >     分支已推远端（`d7a0b03`，含 **E1/E2 ＋ API traceback ＋ 本地控制通道**）；
  >     ⚠ **冲突只有一处**：`omlcx` 仓的 `omlcx:tests/unit/test_omlx_app_adapter.py` 的**注释日期**
  >     （**值两边都是 `0.8.0`** ⇒ 取任一边都能过）⇒ **合并成本已经很低**。
  >     ⚠ **另一条并发会话同时在改这个仓**（新 worktree 路径 ＋ `fix/omlx-app-version-bound-0.8-regression`）
  >     ⇒ **合并前要确认它有没有也动同一片**。
  >   ② **`:8000` 归谁保活三选一**（结论不变）。
  > - ✅ **本轮新加的备份**：已装包 3 个文件 `.bak-20261024T073553`
  >   ＋ 配置 `config.toml.bak-20261024T073553` ⇒ **本波同样每一步都能回滚**。
- [ ] **39. MBP 的 `lm_studio` 后端 12 条落点全灭 —— 病根在 omlc 适配器，且「装好了」这个前提有 5 条是假的**（2026-10-23 夜，**§5.45 → §5.47 → §5.50 三次定位**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.47 与 §5.50）
  > **⚠⚠⚠ 2026-10-23 再订正（§5.50）：本条最早的版本说「那 12 条落点的模型**早已装在库存里**」—— 那是错的，已作废。**
  > ⇒ **「装好了」这个前提，对 12 条里的 5 条不成立。**
  >
  > **实测结论 `[已验证]`**（MBP，只读，探针第 9 层「模型归属层」已机检）：
  >
  > | 桶 | 条数 | 含义 | 能不能救 |
  > |---|---|---|---|
  > | ✅ `LOCAL_PRESENT` | **7** | 实物**在这台机器**上（外置卷 `/Volumes/Model/LMStudio`），只是没加载 | **能**（要加载通道或加载动作） |
  > | ❌ `PHANTOM` | **4** | LM Studio 的**索引**里有、**这台机器上没有文件** | **不能** —— 连「装一下」都不成立 |
  > | ❌ `ABSENT` | **1** | `zai-org/glm-4.6v-flash` 连清单里都没有 | **不能** |
  > | ⚠ `REMOTE_ONLY` | **0**（本机后端） | 实物在**别的设备**上（LM Link 引用） | ⚠ 路由挂本机就是错的 |
  >
  > ⇒ **「加载一个模型就恢复 12 条」被量化证伪：最多救 7 条。**
  > ⇒ 另：**15 条**其它 kind 的落点（`omlx_app` 8 ＋ `ollama` 7）与 **6 条远端**后端的落点 ⇒ **不可判**
  > （它们的模型不在这份清单里／那台机器的清单我们问不到 ⇒ **不猜**）。
  >
  > **病根（三层，全是「声明与实物不一致」）**：
  >
  > 1. **适配器把「装没装」实现成了「在不在」**（§5.47）—— 清单只含**已加载** ⇒ `model_available=False`
  >    ⇒ 与 state 模式无条件声明的 `generation_ready=True` **矛盾** ⇒ 校验器抛 ⇒ **整个后端判死** ⇒ 自锁；
  >    **而代码自己的三处说明（schema 注释 · 适配器注释 · 错误消息）都说的是「库存」** ⇒ **实现与自己的声明相反**；
  >    **决定性对照**：同后端层里**健康的 `omlx_app` 适配器列的就是库存** ⇒ `omlx-app` 8/8 全可路由。
  > 2. **按需加载也走不通**（§5.47）—— `lms load` 的前置检查「清单里没有 ⇒ 拒绝加载」，
  >    且 **MBP 这条后端没有 `control_endpoint`** ⇒ omlxcd **发不出 `lms load`**。
  > 3. **「库存」这个口径本身是混的**（§5.50）—— LM Studio 的 `/api/v1/models` 是**索引**，
  >    **混着**「已下载」「索引残留」「另一台设备的 LM Link 引用」；
  >    **权威的「已下载清单」是 `lms ls --json`**（带 `path`，相对 `settings.json` 的 `downloadsFolder`）
  >    ⇒ **探针第 4 层拿「索引」当「装没装」的判据 ⇒ 把 4 条索引残留判成了「装了没加载 ⇒ JIT 能救 ⇒ 缺口」**
  >    ⇒ **假绿，且处方不成立**。
  >
  > **⇒ 三条路（代价已按新的分类重算）**：
  >
  > | 路 | 做什么 | 能救回 | 代价 / 风险 |
  > |---|---|---|---|
  > | **A′** | MBP 本机 `lms load <某个>`（**必须是那 7 条里的一个**） | **1 条**（35B 主力 `qwen3.6-35b-a3b-splash` ≈20 GB） | ⚠ 吃 Broker 宿主内存（MBP 现 swap **43.2G/44G**）⇒ 需先复算余量；**回滚 `lms unload`** |
  > | **C1** | 改适配器：state 模式列**库存** | 10 条会变 `loadable` | ⚠⚠ **单独做 = 假绿**（见下）⇒ **且这版 C1 还不够**：只把**文件真在**的算 `AVAILABLE` 才不算假绿 |
  > | **C2** | 给 MBP 这条后端补 `control_endpoint` ＋ `known_hosts_file`（照 y7000p 那条） | — | ⚠ **新开到 MBP 自己的 SSH 通道** ⇒ 属「访问控制」红线 ⇒ **要你的当次批准** |
  >
  > ⚠⚠⚠ **C1 单独上线 = 假绿**：可路由数会从 **14/28 好看地涨**，**但端到端成功率纹丝不动**
  > （模型还是加载不了）；**C1+C2 一起上线 ⇒ 那 7 条才真能自动按需加载**
  > ⇒ 但 **4 条索引残留 + 1 条压根没有 ⇒ 无论哪条路都救不回来** ⇒ **那 5 条要么真下载、要么删落点**。
  >
  > **⇒ 拍板建议**：**先 A′（救 1 条主力，代价可控、一条命令可回滚）**，
  > **再决定要不要走 C1+C2（要你批 SSH 通道）**，
  > **同时把 5 条救不回来的落点从路由表里摘掉或换成有文件的模型**（属配置改动 ⇒ 也要你点头）。
  >
  > **Agent 可立刻做、零授权**：**探针第 9 层「模型归属层」已机检**
  > （`read_model_ownership` / `audit_model_ownership`；数据源 `lms ls --json`，**只读**；
  > **必须跑在对机上** —— §5.41 实测本机 `lms` 会跨机命中 MBP；
  > **四个桶分开报**；**只报告、不拦** ⇒ 未加新退出码；
  > 合同测试 **+10**、变异 **V46–V54 9/9**；**远端脚本本地真跑**（假 `lms` ＋ 临时 settings ⇒ hermetic））。  > ⚠⚠⚠⚠⚠ **2026-10-24 重大订正（§5.64）—— 病根首次被**带时间戳的实锤**钉住，
  > 而**三条旧路（A′ / C1 / C2）因此全部作废** ⇒ 本条变成**真二选一**。
  >
  > **① 病根实锤**（MBP，`measured_from 2026-10-24`）：
  > `~/.local/log/com.omlxc.daemon.err.log`（**52.3 MB**）里
  > `backend probe failed: mbp-m5-max-128g-lm_studio` 出现 **3 223 次**，
  > **首 2026-10-05 10:37:19 · 末 2026-10-24 05:01:39 · 每 47 秒一次、至今仍在**，每次前面都跟着：
  > ```
  > pydantic_core.ValidationError: 1 validation error for CapabilitySnapshot
  >   Value error, generation_ready requires reachability, compatibility, and a model
  > ```
  > **源码链**（`~/Workspace/projects/omlxc`，HEAD `1f75cf5`）：
  > `adapters/lmstudio.py`（`generation_ready` 声明为 True 却无 reachability）
  > → `daemon/composition.py:396-400`（`except Exception` ⇒ `_fail_stale` ⇒ `PROBE_FAILED`）
  > → `composition.py:558-569`（`_fail_stale` 把**该后端所有**落点标 `fresh=False, available=False`）
  > → `scheduler/planner.py:125`（`evaluate()` 拒因顺序里 **STALE 在 UNAVAILABLE 之前** ⇒ STALE 一命中就全拒）。
  > ⇒ **实测落点表**（只读 `GET ~/.config/omlxc/omlxcd.sock/api/v1/models`，33 条）：
  > `lm_studio` **12/12 `available=false`** · `omlx-app` **8/8 `available=true`** · 模型级 **14/28**。
  >
  > **② 三条旧路全部作废**：
  > | 路 | 为什么作废 |
  > |---|---|
  > | **A′** `lms load` | 改的是**加载状态** ⇒ 适配器「`generation_ready=True` 却无 reachability」的**矛盾一字不变** ⇒ probe 照样抛 ⇒ 后端照样 stale |
  > | **C1** 改适配器列库存 | 治不了 **schema 校验矛盾**（`generation_ready` 与 reachability 自相矛盾） |
  > | **C2** 补 `control_endpoint` ＋ `known_hosts_file` | 那是**授权**通道，与 stale 无关 |
  > ⇒ ⇒ **本条从「A′/C1/C2 三选一」变成「D（绕过）vs E（治本）」的真二选一**。
  >
  > **③ ⚠⚠⚠ 顺带翻案：「5 条救不回来」是探针自己造出来的** —— **11/12 实物在磁盘上**。
  > §5.47/§5.50 的分桶用的是 **`lms ls --json` 的 `path` 字段**，它有**两层坑**：
  > ① 它是**相对** `settings.json` 的 `downloadsFolder`（`/Volumes/Model/LMStudio`）⇒ 读错基准则 12 条全判 PHANTOM；
  > ② **即使读对基准，字段本身对 4 条是过时/异形的** ——
  > `qwen/qwen3-coder-next` 给了错的仓库名（实物在 `lmstudio-community/` 44.9 GB）·
  > `gemma-4-e2b-it-mlx-8bit` **压根不在清单里**（实物 5.9 GB）·
  > `qwopus3.8-27b-flash-1m` 指向一个**文件**而实物是**目录**（18.5 GB）·
  > `google/gemma-4-26b-a4b-qat` 指向一个**不存在的仓库目录**（实物 15.6 GB）。
  > ⇒ ⇒ **§5.47/§5.50 的「最多救 7 条 / 5 条救不回来」被证伪**；
  > ⇒ **唯一真没有的是 `zai-org/glm-4.6v-flash`**（全盘搜 `glm-4.6` 零命中）。
  > ⇒ **根因**：「拿索引当实物」的**第二层** —— 清单里的 `path` **本身就是一层索引**，而它对 4 条是坏的
  > ⇒ **判「实物在不在」必须落到文件系统**（解析真实路径 ＋ 递归求和 ＋ 必要时全盘搜关键词）。
  >
  > **④ 两条有效路**（**都要你点头**；**Agent 本波一步都没执行**）：
  > | 路 | 做什么 | 代价 | 能救回 |
  > |---|---|---|---|
  > | **D（绕过）** | 把要用到的模型**落点挪到 `mbp-m5-max-128g-omlx-app`**：① `~/omlx/models-active/<分类>/<名字>` 建软链 → `/Volumes/Model/LMStudio/…`（**git 跟踪 ⇒ 持久**）② `~/omlx/conf/models.json` 加 `alias` ③ `omlx app sync --apply` ④ `config.toml` 加 `[[placements]]`（`resident=false`）⑤ **`omlxc daemon restart`（重启服务 ⇒ 需当次批准）** | **零下载**（权重已在盘上）· **零常驻内存**（按需 JIT）· 不动被治理系统 · 可回滚 | **最多 11 条** |
  > | **E（治本）** | 修 `~/Workspace/projects/omlxc` 的 lmstudio 适配器 / `CapabilitySnapshot` 校验一致性 | 需窗口（该仓**落后 14 + 他人 dirty**）＋ 点头 | 12 条，且**以后不再复发** |
  > ⇒ **建议 D 先走、E 排进 W0-5 窗口**（两条不冲突，可以都做）。
  > ⇒ ⚠ **D 的持久性风险（成因已实测出）**：`app-models/` 是**运行时产物、故意 gitignore**，
  >   `~/omlx/bin/omlx:634` 注释原文：「release 切版本**永远不会自动重建**它 —— 只能靠**人肉**记得跑 `omlx app sync --apply`」
  >   ⇒ **oMLX App 一升级，D 加的软链全消失** ⇒ 「升级后跑一次 sync」必须进升级清单（挂 **#38**）
  >   ⇒ 且 `_app_projection_health()` **只在全空时告警** ⇒ **部分塌陷不告警**。
  > ⇒ ⚠ **D 的执行面**（三件都要授权）：改 `~/omlx`（**独立仓、当前 dirty ⇒ 需窗口**）＋ 改 `~/.config/omlxc/config.toml` ＋ **重启 omlxcd**。
  > ⇒ ✅ **附带收益**：D 会一并修掉 **`policies.fallbacks` 里 3 条指向不可用模型的死链**（见 **[#40](tasks/USER-ACTIONS.md)**）。

  > ⚠⚠⚠ **2026-10-24 再订正（§5.65）—— 探针本身也修了：它以前在报「只有 7 条能救」的假读数**
  > - **旧读数 `LOCAL_PRESENT 7 · PHANTOM 4 · ABSENT 1` 是假的** ——
  >   `PHANTOM`/`ABSENT` 被当「实物没有」用 ⇒ 而 §5.64 证伪了它。
  > - **新读数（MBP，`measured_from 2026-10-24`）**：`LOCAL_PRESENT 7 · INDEX_STALE 4 · NOT_INDEXED 1`
  >   ＋ **4 条在文件系统上找到了候选目录** ⇒ ⇒ **「有实物」的下界 = 7 + 4 = 11**
  >   ⇒ **与 §5.64 的手工逐条核对完全一致**（唯一没有候选的正是 `zai-org/glm-4.6v-flash`）。
  > - **顺带修了一个真 bug**：LM Link 条目的路径带 `<deviceId>:` 前缀，
  >   **旧实现没剥就拼路径 ⇒ 凡是 LM Link 条目都判「实物不在」** ⇒ 系统性低估「本机有实物」。
  > - ⚠ **桶名变了**（`PHANTOM`/`ABSENT` → `INDEX_STALE`/`NOT_INDEXED`）⇒ **旧桶名在说自己已经不再是的东西**
  >   ⇒ **历史读数不可与新读数直接比较**。
  > - ⇒⇒ **本条「最多救 7 条 / 5 条救不回来」的旧说法**，
  >   **在探针层面也一并作废**（不再是「文档与探针各说各话」⇒ **两边收敛到 11**）。

  > ⚠⚠⚠ **2026-10-24 再订正（§5.66）—— 路径 D 的形状算准了：「最多救 11 条」其实是「最多救 6 条」**
  > - **「实物在」要问三层**：**在不在（L1 · 文件系统）· 是不是同一份（L2 · realpath/哈希）· 能不能被目标运行时加载（L3）**
  >   ⇒ **只答 L1 ⇒ 必然高估「能救」** ⇒ 实测 **L1 过 11 条，L3 只过 6 条**。
  > - ⚠ **L3 的实锤（app 自己的源码）**：`/Applications/oMLX.app/Contents/Resources/omlx/model_discovery.py:1793`
  >   的 `_SPLASH_PACKAGE_REPLACEMENTS` **写明 Splash 包在 1.3.1 起不再加载、直接跳过**
  >   ⇒ 那 4 条 splash 模型（`manifest.format.name` = `splash-packed-q4` / `splash-packed-q4-moe`）
  >   **软链进 `app-models` 也加载不了** ⇒ **4 条直接判死**。
  > - ⚠ **GGUF 也不是这条路**：同文件 `:417` 写着 `model_format="gguf": served by an external engine only`
  >   ⇒ `qwopus3.8-27b-flash-1m` **挪后端也不被 omlx-app 服务**。
  > - ⇒⇒ **路径 D 的精确形状**：
  >   | 档 | 条数 | 要做什么 |
  >   |---|---|---|
  >   | **D0** | **4** | **只改 `~/.config/omlxc/config.toml` 一个文件 · 8 行**（`google/gemma-4-e2b`→`gemma-4-e2b-it-mlx-8bit` · `qwen/qwen3-coder-next`→`coding-next` · `baai-bge-reranker-v2-m3-mlx`→`baai-bge-reranker-v2-m3-mlx-fp16` · `qwen3.6-35b-a3b-splash`→`qwen-3.6-35b`）⇒ **零软链 · 零下载 · 不碰 `~/omlx`** |
  >   | **D1** | **2** | `minicpm-v-4.6` · `google/gemma-4-26b-a4b-qat` ⇒ 要建软链 ＋ `omlx app sync --apply`（**要碰 `~/omlx`，需窗口**）|
  >   | ❌ | **5** | 3 条 splash（替代物本地没有 ⇒ 要真下载）· 1 条 GGUF · 1 条真没有 |
  >   | — | 1 | `gemma-4-e2b-it-mlx-8bit`（模型级已可用 ⇒ 无收益）|
  > - ⇒ **收益**：模型级可路由 **14/28 → 18/28（D0）→ 20/28（D0+D1）**。
  > - ⚠ **D0 的确切 diff 已在方案 §5.66 ⑥ 算好（沙箱算的，真实配置一个字节没动）** ⇒ **点头即可执行**。
  > - ⚠⚠ **D 不修 `lm_studio` 的病根**（pydantic 校验 ⇒ 后端级 stale）⇒ **D0 之后那 8 条仍全灭**
  >   ⇒ ⇒ **路径 E（治本）依然要做**，两条不冲突。
  > - ⚠ **一处要你判断的语义**：D0 第 4 条把 `qwen3.6-35b-a3b-splash`（splash 微调包）
  >   改指等价的 `qwen-3.6-35b`（`weights-local/reasoning/qwen3.6-35b-a3b-4bit`）⇒
  >   **是「等价替代」不是「同一份」** ⇒ **会丢掉那个微调** ⇒ **这是产品判断，要你点头**。

  > ⚠⚠⚠ **2026-10-24 再订正（§5.67）—— D0 已经真做完了（运行时改动，已备份/已回滚可还原）**
  > - ⚠⚠⚠ **上一段那个「点头即可执行」的 diff 有三处错，照做会得到「假绿」**：
  >   | # | §5.66 的说法 | 实测 | 后果 |
  >   |---|---|---|---|
  >   | ① | 「只改一个文件 8 行」 | **要 12 行**（8 行改指向 ＋ **4 行 `memory_gb`**）| 缺 `memory_gb` ⇒ 4 条落点**报表全绿、真请求全 500** |
  >   | ② | diff 改 `gemma-4-e2b-it-mlx-8bit--…lm_studio` | **改错了那一行** —— 那个 `model_id` **已经**有一条活的同后端落点 | 造出**重复落点**（全库原本 0 个）**且收益为 0** ⇒ 真要改的是**兄弟**那条 `google/gemma-4-e2b--…lm_studio` |
  >   | ③ | 「收益 14/28 → 18/28」 | **全局口径会飘**：同一台机同一份配置实测 **11/28 与 14/28** 都出现过 | 验收要改用**稳态分母**（本机落点 **6/18 → 10/18**）|
  > - ⚠ **`omlx daemon reload` 是空操作**（CLI docstring 承诺「in-place reload」，实现只做身份比对）⇒ **改配置必须 `restart`**。
  > - ⇒ **已执行（D0″）**：改 1 个文件 · 12 行值变更 ＋ 12 行注释 · 备份 `config.toml.bak.20261024-055757`（26 704 B，**与改前逐字节一致**）·
  >   `omlxc daemon restart --yes --confirm-impact` · 只读验证 ＋ **真实冷启动请求**。
  > - ⇒ **实测结果**：本机落点可路由 **6/18 → 10/18** · 全局 **14/28 → 18/28** · **退化 0 条** · 新增 4 条
  >   （`google/gemma-4-e2b` · `qwen3.6-35b-a3b-splash` · `qwen/qwen3-coder-next` · `baai-bge-reranker-v2-m3-mlx`）·
  >   重复落点 **0** · **真实冷启动请求 3/3 → HTTP 200**（17.3 s / 4.3 s / 19.2 s）· `daemon reload` = `reloaded` · `err.log` **无新错误种类**。
  > - ⚠⚠⚠ **本波最重要的发现（新推广规则 140–144）**：
  >   **`available=true` ≠ 能服务** —— 只改 8 行那会儿，4 条落点**全绿**但真请求**全 500**；
  >   病根 = `composition.py:686-687` 的 `ValueError("placement memory budget is required for lifecycle operations")`
  >   ⇒ 被 `orchestrator.py:587-604` 放过 ⇒ 被 `api/app.py:293-295` 的裸 `except Exception` 吞成**没有 traceback 的 500**。
  >   ⇒ **改落点时 `memory_gb` 不是可选字段**；**验收必须含一次真实冷请求，不能只看 `available`**。
  > - ⚠ **产品判断我替你定了（你说过「其他的你来决定」）**：splash 那条改指 `qwen-3.6-35b` ——
  >   理由不是「差不多」，而是 **app 自己的 `_SPLASH_PACKAGE_REPLACEMENTS` 就是这么规定的**
  >   （`splash-packed-q4-moe` → `Qwen3.6-35B-A3B-4bit`，而本地的 `weights-local/reasoning/qwen3.6-35b-a3b-4bit` 正是它）；
  >   ⇒ **splash 包在 app 侧 1.3.1 起就加载不了** ⇒ **保留原指向就是保留一条永远死的路由**。
  >   ⇒ **要反悔**：把该落点的 `backend_id`/`backend_model_id` 改回 `lm_studio` ＋ 删掉新增的 `memory_gb` 即可（备份还在）。
  > - ⚠ **两个不是 D0 造成的既有问题（对照组已分离）**：
  >   **rerank 路径本来就坏**（新落点与既有 `-fp16` 落点**都** 503 E300）·
  >   **`coding-next` 真实体积 43.85 GB**（声明 17.2 GB，差 2.5 倍）⇒ 顶爆 app 动态内存上限并驱逐其它模型 ⇒ **它可用但不稳**。
  > - ⚠ **副作用已清理**：验证期间加载的 `coding-next` 已卸载；app 回到 `['embedding','mythos-fast','qwen-3.6-35b']` / 38.06 GB / 101.51 GB。
  > - ⇒ **本条现在只剩两件事没做**：**D1 两条**（`minicpm-v-4.6` · `google/gemma-4-26b-a4b-qat` ⇒ 建软链 ＋ `omlx app sync --apply` ⇒ **要碰 `~/omlx`，需窗口**）
  >   与 **路径 E**（修 omlxc 源码 ⇒ 治 `lm_studio` 的病根 ⇒ **剩下 8 条**）。
  >   ⚠⚠⚠ **但 E 现在多了一层前置**：见 **#38** —— **`omlx-app` 后端整体靠一个「手改已装包」的补丁撑着**，**重装即全灭**。
  >
  > ⚠⚠⚠⚠⚠ **2026-10-24 重大进展（§5.68）—— 路径 E 已治本三层，`lm_studio` 后端从「整片死」变成「全部 fresh」**
  > - **病根是三层，不是一层**（逐层读到了源码）：
  >   ① **崩溃本身** —— `adapters/lmstudio.py` 的 `discover()` 在 `readiness_probe="state"` 分支
  >     **无条件**写 `generation_ready = True`；而 `domain/protocols.py` 的 `CapabilitySnapshot` 校验器规定
  >     「`generation_ready` 必须同时有 reachability ＋ compatibility ＋ **a model**」
  >     ⇒ LM Studio 空闲时库存为空 ⇒ **校验失败 ⇒ `ValueError` 逃逸出探活 ⇒ `_fail_stale` ⇒ 整个后端级 stale**。
  >   ② **库存取错了「面」** —— 适配器读的是 `GET /v1/models`，那是 **OpenAI 兼容面、只列当前已加载的模型**，
  >     空闲时是**空数组**（实测 MBP：**磁盘上 96 个已下载模型，`/v1/models` 的 `data` 是 `[]`**）；
  >     而原生面 `GET /api/v1/models` 列**全部已下载**，**它的 `key` 就是路由表用的那个 id**
  >     （**与 12 条落点的 `backend_model_id` 逐字对得上**）。
  >   ③ **加载路径另需一条通道** —— `_run_control` → `_ssh_argv` ⇒ **没有 `ssh_target` ＋ `known_hosts_file`，
  >     连 `lms load` 都发不出去**；且 **LM Studio 没有 REST 加载端点**
  >     （`/api/v1/models/load` · `/api/v1/models/{key}/load` · `/api/v1/load` **全 404**，OpenAPI 文档 `paths` 为空）
  >     ⇒ ⇒ **JIT 加载只能走 SSH 控制通道**。
  > - **⇒⇒⇒ 路径 E 的完整形状是四层，本波做了三层**：
  >   | 层 | 在哪 | 是什么 | 状态 |
  >   |---|---|---|---|
  >   | **E1** | omlxc 源码 | `generation_ready = model_available`（1 行）⇒ 不再无模型而宣称能生成 | ✅ **已上线** |
  >   | **E2** | omlxc 源码 | 空库存时用原生面 `/api/v1/models` 兜底（约 20 行）⇒ 「已下载但未加载」不再凭空消失 | ✅ **已上线** |
  >   | **E3** | `config.toml` | **全部 14 条**缺 `memory_gb` 的落点补上 | ✅ **已上线**（**9 条有实测值**；**5 条的模型根本不在那台机上 ⇒ 留空是诚实的**）|
  >   | **C2** | `config.toml` | 给 MBP 这条后端补 `control_endpoint` ＋ `known_hosts_file` | ⛔ **新开 MBP 自己的 SSH 通道 ⇒ 访问控制红线 ⇒ 要你点头** |
  > - ⇒ ⇒ **E1＋E2＋E3 让这批落点「说实话」（可见、可判、失败可诊断），但没有 C2 它们仍然「加载不了」**
  >   ⇒ ⇒ **C2 才是让它们真能服务的钥匙**（**而且它改不了 E1/E2 已带来的收益 —— 那部分是独立成立的**）。
  > - ⇒ **实测（`measured_from 2026-10-24 06:54` · MBP）**：
  >   | 项 | 改前 | 改后 |
  >   |---|---|---|
  >   | **`lm_studio` 探活失败**（每 47 秒一次）| **3346 次**（末次 06:37:49）| **3346 次，delta = 0**（200 秒 / 4 个探活周期零新增）⇒ **停了** |
  >   | `err.log` 体积 | 55 102 278 B | 55 107 539 B（**只多了我那一条请求的日志**）|
  >   | **模型级可路由** | 14/28 | **23/28** |
  >   | **本机落点可路由**（稳态分母）| 6/18 | **15/18** |
  >   | **全舰队 stale 落点数** | **12**（一个后端整片死）| **0**（**六个后端全部 fresh**）|
  >   | **诚实性** | 坏模型和好模型一起死 | **`zai-org/glm-4.6v-flash` 单独不可用**（它**真的不在盘上**）⇒ 系统第一次能区分「模型不在」与「后端坏了」|
  >   | 新可见 lm_studio 路由请求 | —— | 返回 **409 `insufficient_capacity`（可读）** 而非 500 |
  > - ⇒ ⚠ **那 5 条没补 `memory_gb` 的落点（诚实留空）**：`qwen3.5:9b-32k`×2 · `zai-org/glm-4.6v-flash` ·
  >   `glm-4.7-flash:q4_k_m` · `qllama/bge-reranker-v2-m3:q4_k_m` ⇒ **它们的模型根本不在那台机上 ⇒ 无从测量**。
  > - ⚠ **顺手修掉一个「不可诊断」缺口**：`api/app.py` 的**裸 `except Exception`** 把真异常整个吞掉
  >   ⇒ 客户端只看到 `E900 internal service error`，**日志里一行都没有、连 request-id 都查不到**
  >   ⇒ 已改成 `_logger.exception(...)`（带方法、路径、request-id；**响应体不变**，仍不泄漏内部细节）
  >   ⇒ **这次能定位根因，全靠这一行。**
  > - ⇒ **本条现在只剩两件要你点头/给窗口**：
  >   **① C2**（补 `control_endpoint` ＋ `known_hosts_file` ⇒ **新开 MBP 自己的 SSH 通道 ⇒ 访问控制红线**）
  >   **② D1 两条软链**（`minicpm-v-4.6` · `google/gemma-4-26b-a4b-qat` ⇒ 建软链 ＋ `omlx app sync --apply` ⇒ **要碰 `~/omlx`，需窗口**）。
  > - ⇒ **本波没做的**（不声称完成）：**没开 SSH 控制通道**（C2）· **没合并到 `omlcx` 的 `main`**（见 **#38**）·
  >   **没碰 `~/Workspace` 主工作区的他人 dirty** · **没改 `~/omlx`** · **没下载权重** ·
  >   **没在 work-agent 加探针 / 退出码 / 门禁 / 台账·ADR·bet**。
  > - ⇒ **新推广规则**（§5.68 ⑧）：**145**「后端级 stale 是最贵的故障形态 —— 一个探活断言的错误会把整个后端的所有落点判死，
  >   而且每 45 秒重演、每 47 秒写一条日志、19 天写下 3346 条 ⇒ 探活里每个布尔量都要与快照校验器逐条对齐」·
  >   **146**「同一个系统的两个面可能给出互相矛盾的答案（`/v1/models` 空 vs `/api/v1/models` 有 96 个，
  >   差别是『已加载』与『已下载』）⇒ 动手前先确认你读的是哪个面」。
  >
  > ⚠⚠⚠⚠⚠ **2026-10-24 订正（§5.69）—— C2 作废：那道「访问控制红线」被拆掉了，不用你点头**
  > - ✅ **为什么不必跨那条红线**：`LmStudioAdapter` 原先**只有 SSH 一条**控制通道，
  >   而 `composition.py` 的既有约定**早就写着「loopback ⇒ 不用 SSH」**
  >   ⇒ **缺的是「本地控制」这个功能**，不是缺一条 SSH 通道。
  > - ✅ **E4（本地控制）已上线并实测**（omlcx 源码 `fix/lm-local-control-20261024` / `d7a0b03`）：
  >   loopback ⇒ `lms` **直跑**（argv 里没有 `ssh`）＋ **端口同一性校验**（fail-closed）
  >   ＋ schema 新增 `lms_executable`（**绝对路径**）＋ **默认关 / SSH 优先**。
  > - ⇒ **实测（`measured_from 2026-10-24 07:45` · MBP）**：
  >   **mbp lm_studio 落点 fresh 8/8 · available 7/8**（第 8 条是真不在盘上的 `glm-4.6v-flash`）·
  >   **路由 `minicpm-v-4.6` 改选 MBP 落点**（macmini 降为候选）·
  >   **真实冷启动 HTTP 200 / 14 秒**（2.03 GB）·
  >   `lms ps` 显示 **`ttlMs: 900000` ＋ `identifier: minicpm-v-4.6`**
  >   ⇒ **确认是「受控加载」**（裸 JIT 不会给 TTL 与 identifier）。
  > - ⇒ **本条现在只剩一件**：**D1 两条软链**（`minicpm-v-4.6` · `google/gemma-4-26b-a4b-qat`
  >   ⇒ 建软链 ＋ `omlx app sync --apply` ⇒ **要碰 `~/omlx`，需窗口**）。
  > - ⚠⚠⚠⚠ **另加一条新的（#42）**：本地控制让「受控加载」真的发生了，
  >   **但 `context_limit` 全是 None ⇒ 代码里的 `min(..., default=None)` ⇒ 压根不传 `-c`**
  >   ⇒ **加载落在 LM Studio 全局默认 262144** ⇒ **「收紧」退化成了「放行」** ⇒ **要你定数**。
  > - ⚠ **本波踩到的坑（值得你知道）**：第一次装上去 **8 条落点集体 unavailable** ——
  >   真机 `lms server status` 把状态写 **stderr**（`ps/ls --json` 写 stdout）
  >   ⇒ **单测全绿、真机全灭** ⇒ 已修 ＋ 已加合同测试钉住。
  > - ⚠⚠⚠⚠ **本波自己引入的回归，被真机逮到**（已修）：§5.68 的 E2 写成了
  >   「`/v1/models` **空**才用原生面兜底」⇒ 而它**只列已加载的模型**
  >   ⇒ **一旦有模型被加载** ⇒ **其余 7 个已下载模型从库存里整体消失**
  >   ⇒ **available 7/8 → 1/8**（而 fresh 仍 8/8、**err.log 零新错误**）
  >   ⇒ ⇒ **「后端级 stale 的另一种形态」：后端 fresh，但库存少一大截**
  >   ⇒ **已改为并集**；复核：**模型仍加载着** ⇒ **available 回到 7/8**
  >   ⇒ 且**既有测试把错误假设写成了「契约」** ⇒ 已一并改掉（**规则 150**）。
  >
  > ⚠⚠⚠ **2026-10-25 上午实测补充（独立观察，1 小时 / 12 采样）——「未加载 ⇒ 不可路由」的持续态复现，且量到了持续时间**：
  > - 观察窗（MBP daemon `/api/v1/models`，5 分钟采样）：`08:48–08:58 21/21` → `09:03–09:43+ **11–12/21 持续低位**（≥40 分钟未自愈）。
  > - 归因：不可路由 9 模型的落点全在三个 `lm_studio` 后端（MBP 5 · mini 2 · y7000p 2）；
    MBP 本机 LM Studio 当时**只 served 一个模型** `mlai3-ornith-122b`（69.64 GB，GENERATING 中，TTL 8h/8h 钉满）⇒ 其余全掉出清单。
  > - 落点状态 `fresh=True / stale=False / available=False` ⇒ **不是 stale 判死，是「装了未驻留」形态**（本条病根第 1 层的另一半）。
  > - 端点全通（mini:1234 本机 2ms · MBP→mini 47ms）⇒ **网络无辜**；今晨 tailscale 授权拒绝（UNKNOWN_NODE/OFFLINE，err.log 47 次）为 snapshot TTL 瞬态、下轮自愈，与本持续态无关。
  > - ⇒ **C1+C2（列库存 + 控制通道 ⇒ JIT 按需加载）的必要性有了持续态证据**；在它落地前，「21/21 全绿」只在没有大模型占用 LM Studio 时成立。

- [ ] **40. 路由表里有一整块配置**根本没人读** —— `policies` 的 9 个字段 + `legacy_extensions` 全是死配置**（2026-10-23 夜，**§5.45**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.45）
  > **实测结论 `[已验证]`**（omlc 全仓 grep，排除 `.venv`/`.git`/`__pycache__`）：
  > | 配置 | 有没有运行时消费方 |
  > |---|---|
  > | `models`（28）· `placements`（33）· `backends`（6）· `nodes`（3） | ✅ **真正决定路由的就是这四块** |
  > | `policies.idle_ttl_seconds` | ✅ **唯一一个**（`daemon/composition.py:1459`） |
  > | `policies.presets`（7 档位）· `fallbacks`（6 条）· `ollama_fallbacks` · `resident_models` · `sampling_defaults` · `default_profile` · `thinking_enabled` · `remote_resident` · `thinking_settings` · `legacy_extensions` | ❌ **全都没有** —— 只出现在 `~/Workspace/projects/omlxc/src/omlxc/config/schema.py`（定义）· `~/Workspace/projects/omlxc/src/omlxc/config/migration.py`（legacy 导入）· `~/Workspace/projects/omlxc/src/omlxc/config/loading.py`/`~/Workspace/projects/omlxc/src/omlxc/config/io.py`（解码与写回）· `~/Workspace/projects/omlxc/tests/unit/test_config_*` · 文档 |
  >
  > ⇒ **兜底链不是 `policies.fallbacks`，是 `scheduler/planner.py` 的 `candidate_ids`（候选落点链）**。
  > ⇒ ⇒ **那 3 条「名字对账」的红是死配置里的悬空引用** ⇒ **改它不影响任何运行时行为**。
  > ⇒ ⇒ ⚠ **假红会淹没真红**：§5.44 刚把「版本越界」并进 `config_drift`，而 `config_drift` 里**常驻着这 3 条假红**
  > ⇒ **真红会看不见**（推广规则第七十五版）。
  >
  > **要你定的**（三条路，各有代价）：
  > ① **清理死配置** —— 把 `policies` 那块没用的字段从 `~/.config/omlxc/config.toml` 删掉，
  >    路由表从此**只说它真会做的事**（推荐：零行为变更、少一份会误导人的声明）。
  > ② **真正接线** —— 改 omlxc 让 `presets`/`fallbacks` 生效（档位名进 omlxc）⇒
  >    **这是产品口径**：档位归**网关**（现状，已验证 52 次全成功）还是归 **omlxcd**？
  >    ⇒ **我倾向 ①**：网关已经在做档位映射了，omlxcd 再做一套就是**两处真相**。
  > ③ **让探针不再为死配置判红** —— 判据要跨仓（omlc 源码不在本仓，CI 上无法自证）
  >    ⇒ 需要把「哪些 `policies` 字段有消费方」做成**本仓可机检的登记**，探针据此降级；
  >    ⚠ **这会改既有退出码行为**（MBP 上 `--fail-on-config-drift` 从 2 变 0）⇒ **需你点头**。
  >
  > **⚠⚠⚥ 2026-10-27 实测订正（§5.118 的门禁面全景带出来的）** ——
  > ⚠ **本条待决的【前提与范围】都变了**（⚠ **实测两机 · `measured_from 2026-10-27`**）：
  > | | mini | MBP |
  > |---|---|---|
  > | `model_gateway --fail-on-config-drift` | ⚠ **exit 2**（3 处悬空引用） | ✅ **exit 0（真绿）** |
  > ⇒ ⚠ **⇒ MBP 现在就是 0** ⇒ ⇒ ⚠ **⇒ 那 3 处悬空名（`bge-m3-mlx` / `qwythos-9b-claude-mythos-5-1m-mlx-oq8-mtp` / `qwen-3.8-27b`）只存在于 mini 的 `~/.config/omlxc/config.toml`**
  > ⇒ ⇒ ⚠ **⇒ 本条的待决范围从「MBP」缩小到「mini 一台」**
  > ⇒ ⇒ ⚠ **⇒ 而那 3 处都在 `[policies.fallbacks/presets]` 下** ⇒ ⇒ ⚠ **⇒ omlxc 运行时只读 `policies.idle_ttl_seconds`** ⇒ ⇒ ⚠ **⇒ 确认是死配置 ⇒ ⇒ 确认是假红**（⚠ **未代改**：⚠ **改退出码行为要你点头**）
  > ⇒ ⇒ ⚠ **⇒ 读法变了**：⚠ **「MBP 上从 2 变 0」这句已经过期** ⇒ ⇒ ⚠ **现在只有 mini 会变**
  > ⇒ ⇒ ⚠ **⇒ 顺带**：`model_gateway` 在 41 个门禁面里是【两机判定不一致】的 4 个之一（⚠ **exit 2 vs exit 0**）⇒ ⇒ ⚠ **⇒ 「两机都红」那个数不能拿来当「普遍坏了」的证据**
  >
  > **Agent 可立刻做、零授权**：**§5.42/§5.43 的两处归因已在方案里订正**
  > （「兜底链自己也是断的」⇒「**根本没接**」；「splash 是被 `fallbacks.coding-next` 拉起的」⇒ **归因错**）。
  > ⚠ **本波没有改探针的判定** —— 改它要跨仓取证 ＋ 会改既有退出码行为 ⇒ 等你定。  > ⚠⚠ **2026-10-24 订正（§5.64）—— 「死配置」不等于「无害」**：
  > `policies.fallbacks` 6 条的实况（MBP，`measured_from 2026-10-24`）：
  > | fallback | 指向 | 实况 |
  > |---|---|---|
  > | `coding-next` | `qwen3.6-35b-a3b-splash` | ❌ **目标模型整体不可用**（只有 lm_studio 那一条落点）⇒ **真死链** |
  > | `gemma-4-e2b-it-mlx-8bit` | `google/gemma-4-e2b` | ❌ **目标模型整体不可用**（同上）⇒ **真死链** |
  > | `baai-bge-reranker-v2-m3-mlx-fp16` | `baai-bge-reranker-v2-m3-mlx` | ❌ **目标模型整体不可用**（同上）⇒ **真死链** |
  > | `vision` | `minicpm-v-4.6` | ⚠ **模型级可用**（macmini 的落点 `available=true`）⇒ 不是死链，但 **MBP 本机那条走不通 ⇒ 跨机兜底** |
  > | `mythos-fast` | `qwythos-9b-claude-mythos-5-1m-mlx-oq8-mtp` | ⚠ **悬空**（路由表里没有这个模型 id） |
  > | `embed-bge-m3` | `bge-m3-mlx` | ⚠ **ollama 名字空间**（不在 `models` 里 ⇒ 不是路由表模型） |
  > ⇒ **6 条里 3 条真死 ＋ 1 条降级跨机 ＋ 2 条不在路由表模型空间**。
  > ⇒ ⚠ **注意与 §5.45 的「3 条悬空引用」不是同一批**：那 3 条是**指向不存在的模型**
  >   （死配置里，改它不影响运行时）；**这 3 条是「指向存在但当前不可用的模型」**
  >   ⇒ **今天无害（没人读），一旦接线就是 3 条真死链**。
  > ⇒ ✅ **它们的目标实物都在盘上**（20.9 GB / 5.9 GB / 2.3 GB）⇒ **路径 D（见 #39）可一并修掉这 3 条**。
  > ⇒ ⇒ **给「① 清理 / ② 接线」补一条判据**：**接线之前先问「兜底目标现在可不可用」**
  >   ⇒ **死配置里的「悬空引用」不可怕，死配置里的「指向不可用」才可怕**（它一接线就变成真死链）。

- [x] **41. MBP 上「两个探针的 YAML 层」是死的 —— 只差一个包**（2026-10-23 夜，**§5.52**；**2026-10-24 实测：包已装上 ⇒ 本条关闭**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.52）
  > ✅ **2026-10-24 实测：包已经装上了（机器上已有的，不是我装的）** ⇒ **本条关闭**。
  > - **实测（MBP）**：`/usr/bin/python3`（3.9.6）**和** `/opt/homebrew/bin/python3`（3.15.0）
  >   **都能 `import yaml`** ⇒ 版本 **6.0.3**（装在用户级 site-packages：
  >   `~/Library/Python/3.9/lib/python/site-packages` 与 `~/Library/Python/3.15/lib/python/site-packages`）。
  > - ⇒ **「验证」那一栏的预言兑现了**：全量套件在 MBP 上 **skipped 从 47 降到 7**
  >   ⇒ **与 mini 逐项一致**（mini = **1560 项 OK / skipped=7**；MBP 用 3.15 = **1560 项 OK / skipped=7**）。
  > - ⚠ **但装上的版本与声明钉的不一样**：仓库 `requirements-dev.txt` 钉的是 **`PyYAML==6.0.2`**，
  >   机器上实测是 **6.0.3** ⇒ **版本漂了**（§5.52 的理由是「换机器不该换读数」⇒ **这条没守住**）
  >   ⇒ **要么把机器降到 6.0.2，要么把声明改成 6.0.3** —— **这是一句话的事，我不替你改版本钉**。
  > - ⚠ **还有一处没补上**：`pytest` 在 MBP 上**仍未装**（两个解释器都没有）
  >   ⇒ **场景卡那 17 条断言在 MBP 上仍然没跑过**（`unittest discover` 不收 pytest 风格的用例）。
  >   ⚠ **但它不是红的来源** —— 缺依赖一律显式 skip 带理由 ⇒ **两边都 0 红**。
  > - ⇒ **本条原来那条批准动作（装包）已经不需要了**。
  >
  > **实测结论 `[已验证]`**（MBP，只读）：
  > | 项 | 值 |
  > |---|---|
  > | 系统 `python3` | **3.9.6**（**无 `tomllib`**）⇒ 探针的路由表整层读不到 |
  > | `python3.12` / `python3.11` / `/opt/homebrew/bin/python3` | **3.12.13 / 3.11.14 / 3.15.0**（都在） |
  > | `PyYAML` | ❌ **没装** ⇒ `compute_capability_probe` / `goal_vision_probe` / `lib/scene_card_document` 的 **YAML 层整层不可用** |
  > | `pytest` | ❌ **没装**（⇒ 场景卡那 17 条断言在 `unittest discover` 下**从来没跑过**） |
  >
  > ⇒ **「1414 项全绿」这句话，此前只对 mini 成立** —— 同一次提交在 MBP 上是 **25 条红**
  > ⇒ ⇒ **仓库侧的缝已经补上**（§5.52：探针自己选带 `tomllib` 的解释器 ＋
  > 依赖声明收进 `requirements-dev.txt` ＋ 缺依赖显式 skip ＋ 6 份漏接的测试接进 CI）。
  > ⇒ ⇒ **剩下的是环境缺口，只差一条命令**。
  >
  > **要你批准的（属「动软件」，本轮没做）**：
  > ```
  > ssh mbp 'python3 -m pip install --user -r ~/Project/work-agent/requirements-dev.txt'
  > ```
  > | 项 | 说明 |
  > |---|---|
  > | 影响 | 只往**用户级 site-packages** 装 **PyYAML==6.0.2**（**不碰系统目录**、不碰 `/usr/bin/python3`） |
  > | 回滚 | `python3 -m pip uninstall --user PyYAML` |
    > | 验证 | `ssh mbp 'python3 -c "import yaml; print(yaml.__version__)"'` ⇒ 期望 `6.0.2`；再跑一遍全量套件 ⇒ **skipped 应从 47 降到 7**（40 条 YAML 依赖的跳过会变成真跑） |
  >
  > ✅ **仓库侧的缝已经补完（§5.52 实测）** —— 装不装这个包，**MBP 现在都是 0 红**：
  >
  > | 环境 | 全量套件 |
  > |---|---|
  > | mini（python 3.15） | **1448 项 OK**（skipped=7） |
  > | **MBP（3.12，未装 PyYAML）** | **1448 项 OK（skipped=47）** ⇒ **0 红** |
  > | **MBP（系统 3.9，未装 PyYAML）** | **1448 项 OK（skipped=17）** ⇒ **0 红** |
  >
  > ⇒ ⇒ **skip 计数三处不一样，正是设计意图**：差异摆在明面上，
  > **不是混成一句「OK」** —— 「缺 PyYAML」「缺 tomllib」「这台机器在跑 omlxcd」
  > **各自留下带理由的跳过记录**。
  >
  > ⚠⚠⚠ **订正本条早先的一处说法**（§5.52 实测推翻）：早先写「装完仍有 2 条红，
  > **病因不是缺包**」⇒ ❌ **错的**：那 2 条（`test_goal_vision_probe.TestGates`
  > 的台账/登记处退出码断言）**就是缺 PyYAML** —— 台账读不到 ⇒ 按探针既有设计
  > 「**不算矛盾，只算缺口**」⇒ 退出 0 ⇒ 断言不成立。
  > ⇒ 现在这 4 条已加 **`@requires_yaml`** ⇒ **缺依赖时带理由跳过** ⇒ **两边都 0 红**。

- [x] **138. MBP 的 `crontab` 写入损坏 —— 机器级，需 root 才能修**（2026-11-07 实测，**P1**）—— ⚠⚠⚥ **2026-11-08 复测：已恢复可写，本条可关闭**
  > **2026-11-08 复测结论（mini 侧实测，MBP 本机执行）**：`crontab` 写入**已恢复正常** —— ① 追加一条带注释的探针条目 ⇒ `crontab -` 写入 **rc=0**；② 装上每日日志轮转条目（`40 3 * * * … rotate_logs.py`）⇒ rc=0 且 `crontab -l` 里查得到；③ 探针条目已撤销、原 62 条作业条数不变、关键作业（resident-agent-schedule / magpie-quota-patrol / magpie-key-watch / test-all）逐条复核**仍在位**。
  > ⇒ **2026-11-07 那次 EINTR 已不复现**；最可能的原因：**2026-11-07 20:29 的整机断电复位重建了 `/usr/lib/cron` 下的 tmp/tabs**（此前 2026-11-05 17:33 新建的状态与系统其余部分不同步）。
  > ⇒ ⇒ **本条状态改为已解决**；⚠ **保留一条低优先级观察**：那个「权限与时间戳不同步」的目录状态是否还会漂 ⇒ **是否复发只能等下一次 MBP 重启后再测**（**测不到就不是坏了** ⇒ 不预设结论）。
  > ⚠ **仍然成立的那半条**：**launchd 的自启路径在该机不可用**（⇒ 见 #139 的 2026-11-08 订正）⇒ ⇒ **cron 现在反而成了那台机上少数还能用的常规自启路径** ⇒ **新增周期作业优先用 cron，不要再绕道 launchd**。
  > **以下为 2026-11-07 的原始记录（保留作对照）**：
  > **症状**：任何 `crontab <file>` 都报 `crontab: tmp/tmp.XXXXXX: Interrupted system call` —— 装回**完全相同**的内容也一样失败 ⇒ 与内容无关。
  > **根因**：`/usr/lib/cron/tmp` 与 `/usr/lib/cron/tabs` 都是 `drwx------ root wheel`、**2026-11-05 17:33 新建**，
  > 与 `/usr/lib/cron` 其余部分（2026-10-23 安装态）不同步 ⇒ ⇒ **该机装不进任何新的 cron 条目**。
  > **本轮已绕开**：MBP 的 Respire supervisor 兜底改走 launchd（gui 域 · `StartInterval=300` · 实测拉回成功 · 验收见 `ops/respire/launch/README.md`）
  > ⇒ **功能不受影响**，但**这台机今后加不了新的 cron 条目**。
  > **要修需要**：用 root 把那两个目录的权限与状态修回系统原状（该机**无免密 sudo**）⇒ **要么你给一次 sudo，要么让管理员修**。
  > ⚠ **不修的后果只有一条**：加不了新 cron 条目；**既有 62 条仍照原节奏跑**（读得到，不受影响）。
- [x] **139. MBP 重启后若没有图形登录，supervisor 不会被拉起**（gui 域限制，**P2**）—— **2026-11-07 已按「加 mini 侧看护」落地**
  > ⚠⚠⚥ **2026-11-08 订正：launchd 在该机的真实形态比原记录更细 ——「不是 gui 域装不上，是 SSH 会话根本不在能写作业的域里」**：
  > - 实测 `launchctl managername`（MBP，SSH 会话）= **`Background`** ⇒ ⇒ **SSH 会话里没有 gui/501，也没有 user/501 这两个可写域**；
  > - `launchctl bootstrap user/501 <plist>` ⇒ **EIO（Input/output error）**；
  > - `launchctl load -w <plist>` ⇒ ⚠⚠⚥ **rc=0 但静默不注册**（**连一行错误都没有**）⇒ `launchctl list` 里查不到、`launchctl print user/501/...` 与 `gui/501/...` 也都查不到 ⇒ ⇒ **原记录里「legacy load 能装载且作业真跑」这一条，在【无图形会话的 SSH 里】不成立**（它成立的前提是**有图形会话**时）；
  > - ⇒ ⇒ **已跑着的作业在 SSH 里看不见**（如 `com.local.respire-supervisor-ensure` 的进程在，`launchctl print` 两个域都查不到）⇒ ⇒ **「查不到」≠「没在跑」**（四态）。
  > ⇒ ⇒ **结论（比原记录更硬）**：该机**在无图形会话时，launchd 三条常规自启路径全部不可用**（gui 域不存在 / user 域 EIO / legacy load 静默 no-op）⇒ ⇒ **唯一可用路径是【脱离式进程】**（本仓已用它拉起 magpie 网关、decision-svc、omlxc 守护）。
  > ⇒ ⇒ **新增周期作业在那台机上优先用 cron**（⚠ 2026-11-08 实测 cron 写入已恢复正常，见 #138）⇒ **不要再绕道 launchd**。
  > **事实**：`launchctl bootstrap user/501` 在该机一律 EIO；legacy `launchctl load -w` 虽然**能装载且作业真跑**，但**同样落进 `gui/501`**
  > ⇒ ⇒ **`gui/501` 是唯一可装载作业的域**，而 **gui 域只在图形会话存在时才有**。
  > ⇒ **图形登录即自愈**（launchd 会自动装载 `~/Library/LaunchAgents/` 里的作业）；**没有图形登录就不会拉起**。
  > ✅ **已落地（经用户点头选②）**：本仓 `scripts/respire_mbp_supervisor_watchdog.sh` —— mini 每 5 分钟 SSH 到 MBP，
  > 按 **pidfile ＋ `kill -0`** 判 supervisor 在不在，不在就拉起。
  > ⚠ **判据不用 `pgrep -f`**（会匹配到调用它的那条命令行本身 ⇒ 永远判「在」）；**MBP 不可达时静默跳过、不判故障**。
  > **实测**：`kill -9` 后 **4.2 秒拉回**（新 pid 42799）· runtime 全程未断 · 不可达目标静默跳过并记「不可达」。
  > **登记面**：omostation `.omo/cron/registry.yaml` 的 `work-agent-respire-mbp-watchdog`（PR 见本仓记录）；
  > mini crontab 已装该行（其余 52 行逐字未变）。
  > **临时手工拉起**：`ssh mbp 'nohup ~/.local/bin/respire-supervisor.sh >>~/Library/Logs/respire-supervisor.log 2>&1 &'`
- [x] **140. `~/.local/bin/clash-speed` 包装脚本缺失 —— 补回等于让一个「从未生效过」的行为开始生效**（2026-11-07 复核，**P2**）—— **2026-11-07 已按「补回软链 → dry-run 验一轮 → 放手」落地**
  > **实测订正上一波的记法**：它在 **mini 的 crontab 里**（**不是 studio**）—— 第 2/3 行每 20 分钟调一次 `/opt/homebrew/bin/python3 ~/.local/bin/clash-speed {active,sweep}`。
  > ⚠ **它从未成功跑过一次**：无 `~/.local/state/clash-speed.json`、无 `clash-speed.log` ⇒ `clash-speed.err` 已 **1056 行**报错（`No such file or directory`）≈ **断了 14 天**。
  > **源在 dotfiles**：`~/dotfiles/sharedconf/ClashConfig/scripts/clash_speed.py`（可执行）—— 缺的只是 `~/.local/bin/` 软链农场里的那一条（其余 33 个都是软链）。
  > ✅ **已落地**：软链 `~/.local/bin/clash-speed → dotfiles/.../clash_speed.py` 已建（照农场范式）。
  > **dry-run 那一轮**（用 cron 同一个解释器）：实测 5 个节点 **8.8–10.7 Mbps** ⇒ **「无变化」** ⇒ **不会停任何节点**。
  > ⚠ **dry-run 只拦「停用＋deploy＋通知」，测量照样计入「连续两次」的计数** —— 所以第二轮真跑时**恢复分支**被触发：
  > **搬瓦工2-VMess-IPv6（10.7/10.2）** ＋ **HKVM-Reality（9.4/9.2）** 从自动停用清单里放回并 **已 deploy**；
  > 慢的 **腾讯云硅谷-Reality（0.1–0.5）** 保持停用 ⇒ **停用语义按设计生效**（`build.py` 是「从分组里摘除」不是「从配置里删除」，
  > 运行时核对：该节点只剩在 GLOBAL 全量列表里，**已不在任何路由分组**；两个恢复节点已回到 AI服务/大流量/池-搬瓦工2-CF优选）。
  > ⚠ **顺带修掉一个会让状态丢失的缺陷**：真跑时 `notify()` 调 `~/.local/bin/clashctl`（mini 上也不存在）⇒ 抛异常 ⇒
  > **脚本在写状态文件之前就退出**（状态文件丢一轮读数）。已补软链 `~/.local/bin/clashctl → dotfiles/.../clashctl.py`
  > （与 MBP 上那份 **sha256 逐字相同**）⇒ 复跑无异常、状态正常落盘。
  > ⇒ **这条不再挂待办**；⚠ 剩下的只是「推送通道未配」（`clashctl notify` 提示没配 webhook/TG）⇒ **macOS 本地通知仍会弹**。
- [x] **141. `/Volumes/Model` 在 mini 上的归属 —— 前提被推翻，按事实订正**（2026-11-07，**P3**）
  > **你的更正**：**mini 上已经没有 Model 盘了，模型权重与 `rsrs` 数据都挪到了 Lex** ⇒ ⇒ **「把 PCIe 盘插回 mini」这个前提不成立**（那块盘已退役，不是「没插」）。
  > **实测印证**：mini 的 `/Volumes/Model` 与 `/Volumes/Model/LMStudio` **都不存在**；11 条软链现在指向 **`/Volumes/Lex/omlx-weights/**`**（**逐条可解析**）⇒ **mini 的本地推理挂在 Lex 上**。
  > **已做的订正**：AGENTS.md 契约表 `/Volumes/Model` 与 `/Volumes/Model/LMStudio/**` 由「双机 · 存在」改成 **「MBP 归属 · mini 上不存在」** ⇒ **合同测试由红转绿（14/14）**；§5.78 另起一条 2026-11-07 订正段（旧过程记录一字未改）。
  > ⚠ **顺带纠正我自己的一个说法**：上一版写「保持声明不变、插回即自愈」⇒ **那是在为一个不存在的前提找解** ⇒ ⇒ **正确的做法是把声明改成事实**（契约表登记的是【路径→主机归属】，不是【当前插拔状态】）。
- [x] **142. MBP 的外置介质卡在目录 `open()` —— ✅ 已修复（2026-11-07 20:29 复验：三个外置卷全部 `open OK`）**（2026-11-07 19:25 实测 → **20:22–20:29 已解决**，**P1**）　　（⚠⚠⚥⚠⚥⚠⚥ **标题第 4 次订正**：原题「两块外置 2TB SSD 都卡死了 —— 需要物理断电重插」**不成立**（尺子坏了的读数）→ 第 2 版「先重启 MBP」**不可执行** → 第 3 版「物理拔插是唯一手段」**已被更优解取代** ⇒ ⇒ **真正的解是 `fdesetup authrestart` 做的【整机断电重启】，而它【不需要人到场】**）
  > ⚠⚠⚥ **2026-11-07 15:20–16:00 订正（同一晚，证据更全）：本条的「设备级 I/O 卡死 ⇒ 必须物理断电」判定建立在一个【被证伪的测量】上 ⇒ ⇒ 「必须物理断电重插」这个结论【降级】，处置顺序改为【先重启 MBP，物理拔插退到第二步】**。
  > **订正的依据（这一段是本条最重要的事）**：
  > - **上一轮的核心证据是 `dd if=/dev/disk9s1` 报 `Interrupted system call`（EINTR）⇒ 推断「设备级 I/O 死」**。
  >   ⚠⚠⚥ **本轮把同一个探针打到【健康内盘】上，它也报 EINTR**：`dd if=/dev/rdisk0`（内盘 · 整机正在跑的盘）⇒ **`Interrupted system call`**；
  >   `dd if=/dev/disk3s1`（内盘已挂卷）⇒ 同样 EINTR；**只有普通文件 `/etc/hosts` 读得动**。
  >   ⇒ ⇒ **这个 EINTR 是【MBP 这台机上裸设备读的普遍表现】，不是「这两块盘坏了」的证据** ⇒ **尺子坏了**（§5.60：先问「尺子坏了还是东西坏了」）。
  >   ⇒ ⚠ **对照组**：同一探针在 **mini** 上报的是 `Permission denied`（mini 用户不在 `operator` 组 ⇒ 根本进不到 I/O 层）⇒ **两机读数不可直接对比**。
  > - **真正的症状是「目录 `open()` 永不返回」，不是「读不到数据」**：`sample` 抓挂住的 `ls` 的调用栈 ⇒ **2393/2393 采样帧全在 `open$NOCANCEL` → `__open_nocancel`**（`fts_build → __opendir2 → open`）⇒ **卡在 `open()` 系统调用里**，不是卡在 readdir。
  >   ⇒ **分层实测（同一台机、同一时刻）**：
  >   | 操作 | `/Volumes/Macintosh HD`（内盘） | `/Volumes/Model`（PCIe 外置） |
  >   |---|---|---|
  >   | `stat`（getattrlist） | OK | **OK**（0s） |
  >   | `statvfs`（statfs） | OK | **OK**（bsize/blocks 都读得到） |
  >   | 裸 `open(dir, O_RDONLY)` | OK | **挂死（>10s 不返回）** |
  >   | `listdir`（readdir） | OK（22 项） | **EINTR** |
  >   ⚠⚠⚥ **这条最关键**：**`stat` 和 `statvfs` 都秒回**（元数据层正常、能读到容量）⇒ ⇒ **文件系统结构本身是好的、能挂载、能读元数据** ⇒ ⇒ **不是「盘坏了」**（坏盘/坏道不会表现为「元数据读得到、只有目录 open 卡住」）。
  > - ⚠ **而且不是这两块盘的问题**：`/Volumes/USBDISPLAY`（**USB 显示适配器的 8.3MB 小盘**，跟 2TB SSD 毫无关系）**同样 open() 挂死**；`/Volumes/MODEL-STORE`（USB 那块 2TB）**同样挂死**；
  >   而 `/Volumes/Macintosh HD`（内盘）与 `/Volumes/ThinkRail`（**Disk Image 协议 · 非物理外置**）**open() 正常** ⇒ ⇒ **凡是【物理外置介质】上的卷都卡，内置与磁盘映像都正常** ⇒ ⇒ **这是【MBP 这台机上外置介质这一层的统一故障】，不是「两块盘同时坏」**。
  > - **介质健康度是好的**：PCIe Lexar `SMART Status: Verified`（`system_profiler SPNVMeDataType` 也读出 `Link Width x4 / Link Speed 16.0 GT/s / S.M.A.R.T. status: Verified`）；**macOS 自己在 15:38–15:44 对该卷跑过的 `fsck_apfs` 结果是 `Success`**（`storagekitd` 日志 `repairdisk_fsck.verify.end: IsOK=1 AgrSig="Success"`）⇒ ⇒ **没有坏道证据，也没有「判过不干净」**。
  > - **无僵死进程、无内核错误**：`ps` 里 **0 个 D/U 态线程**；近 6 小时 error 级日志里 **0 条** disk/nvme/usb/apfs 错误（只有 launchd/biomesyncd 的噪音）。
  > - **顺带排除一个怀疑**：CleanMyMac 的 `GetAPFSVolumeRole error`（10 分钟 180 条）看着像元凶 ⇒ **杀进程后复测，Model 的 open() 仍挂死** ⇒ **它只是受害者，不是元凶**。
  > ⇒ ⇒ **新的结论**：**不是「盘坏了」，也不是「必须物理断电」；是 MBP 上「物理外置介质」的 I/O 通路整体僵住（挂载/元数据正常，只有目录 open 卡死）** ⇒ ⇒ **最省事的复位手段是【重启 MBP】** —— 它会重新枚举 PCIe/USB、把这条僵住的通路整体重建。
  > **处置顺序（订正后 · 请照这个做）**：
  > ① **先重启 MBP**（不用拔插；`sudo shutdown -r now` 或图形界面重启都行 —— ⚠ 重启会断 Respire 链路几分钟，mini 侧看护会在 MBP 回来后把 supervisor 拉回）；
  >    ⚠⚠⚥⚠⚥ **但必须有人在 MBP 键盘上输一次 FileVault 密码**（2026-11-07 18:36 实测补正）：**MBP 的 FileVault 是开的**（`fdesetup status` → `FileVault is On.`；内盘系统卷与数据卷都标 `FileVault: Yes (Unlocked)`）⇒ ⇒ **重启后机器会停在【pre-boot 解锁界面】**，**在那之前系统卷没解开 ⇒ launchd 不起 ⇒ Tailscale 与 sshd 都不起 ⇒ 远程彻底断**。
  >    ⇒ ⚠ **不是「重启后我就连不上」，是「重启后你必须在机器前敲一次密码，我才能连上」**；⚠ **mini 侧看护救不了这个**（它靠 SSH ⇒ sshd 没起来就是死的）。
  >    ⇒ ⚠ **【不需要关 FileVault】** —— 那是安全降级（这台机存着共享记忆凭据与模型权重），且 macOS 上关闭要 root＋整卷解密，代价远大于「重启后敲一次密码」。
  >    ⇒ ⇒ **正确做法**：重启 → **在 MBP 键盘上用你的账号密码解锁**（`xiamingxing` 或 `admin` 任一授权用户）→ 等系统起来 → 告诉我一声，我立刻复验。
  >    ⚠ 顺带核对过：**重启后我能连上的三个前提都成立** —— ① Tailscale 是 `/Library/LaunchDaemons/com.tailscale.brew.plist`（**系统级 LaunchDaemon**、root 跑、PPID=1）② sshd 在 **system 域**（`system/com.openssh.sshd`，不在 gui/501）③ 我的公钥在 `~/.ssh/authorized_keys`（4 条，持久）⇒ ⇒ **解锁之后不需要你图形登录，隧道与 SSH 会自己起来。**
  > ② 回来告诉我一声，我立刻复验：`diskutil mount` → **裸 `open()` 是否还挂** → `ls` → **验 11 条 oMLX 软链是否解析**；
  >    （⚠ **你也可能自己就能验**：本仓 `scripts/respire_mbp_external_volume_recheck.sh` 会**等 MBP 回来 → 等 60 秒让外置设备重新枚举完 → 自动复验并打印「活了/还没好」**；
  >    在 mini 上跑 `bash scripts/respire_mbp_external_volume_recheck.sh` 即可 —— 它已装到 MBP 的 `~/.local/bin/mbp-external-volume-check.sh`）；
  > ③ **只有重启后仍然卡**，才需要你在 MBP 旁做物理操作：拔插 **RTL9210B-CG** 那个 USB 扩展坞的电源/线缆（复位桥接芯片）＋ 拔插 **PCIe Lexar 那块**的 Thunderbolt/PCIe 线；
  > ④ **到那一步仍然卡**，才轮到「介质是不是真坏了」的判断（需 `sudo fsck_apfs -l -n`，**且要区分「卡死」与「坏道」—— 这两者的处置完全不同**）。
  > **关于密码**：⚠ **挂载不需要密码**（`diskutil mount` 以控制台用户身份直接成功，本轮实测）；重启也不需要我这边有密码（你在 MBP 上执行即可）。
  > 只有 `fsck`/裸设备读写这类需要 root 的动作才要密码 ⇒ **那种请在 MBP 的终端里自己跑**（macOS 的 sudo 票据默认按 tty 计，我的 SSH 会话拿不到你终端里的票据）；
  > 或者你在 MBP 上先 `sudo -v` 之后我再试（窗口期约 5 分钟）。
  > ⚠ **当前状态已收拾干净**：两个挂死的卷都已卸载（`/Volumes` 下只剩 `ThinkRail` 与 `USBDISPLAY`），**不留悬着读的挂载点** ⇒ 不会再有进程卡在 `open()` 上（那正是 11-06 那次 8 小时记忆中断的根因）。
  > ⚠⚠⚥⚠⚥⚠⚥ **2026-11-07 19:00–19:25 再订正（处置顺序第 3 版）：「先重启 MBP」这条【不可执行】，而它的替代方案「睡眠/唤醒」【已被实测证伪】⇒ ⇒ 唯一有效的复位手段是【物理拔插】**。
  > **① 为什么「重启」是做不到，而不是不建议**：
  > - MBP 在办公室（LAN `192.168.77.100` · 有线），**人不在它旁边**（你在家的 mini 是 `192.168.31.x` ⇒ 两个网段，mini 到 MBP 的备用 LAN IP 全不通）。
  > - `profiles status -type enrollment` → **MDM enrollment: No** ⇒ **无 escrow key ⇒ 远程解锁 FileVault 不可能**。
  > - FileVault On ＋ 无自动登录 ⇒ **重启后停在 pre-boot 解锁界面 ⇒ 系统卷未解开 ⇒ launchd 不起 ⇒ Tailscale 与 sshd 都不起** ⇒ ⇒ **「重启」= 永久失联**（⚠ **连 WoL 也救不了**：唤醒后只会停在解锁界面，系统没起来 ⇒ 隧道依然不通）。
  > **② 「睡眠/唤醒」已被实测证伪**（19:16–19:25 实测，全过程留了日志）：
  > - 在**干净的挂载态**（挂死卷已全部卸载）下用 root 执行 `pmset sleepnow` ⇒ **真的挂起了 77 秒**（复位脚本进程被冻结 77s、19:18:23 自行恢复）⇒ ⇒ **醒来后立刻复验：`/Volumes/Model`、`/Volumes/MODEL-STORE`、`/Volumes/Model/LMStudio` 仍然 `open()` 挂死**。
  > - ⚠ **设备号没变** ⇒ **外置设备没有被重新枚举** ⇒ **USB4/雷雳主控在常供电域，睡眠不碰它** ⇒ ⇒ **睡眠这条路修不好这个故障**（⚠ 这条同时也排除了「短暂挂起就够」的想法）。
  > **③ 同轮排除的其他手段**：**全新挂载点仍挂死**（`diskutil mountDisk` 挂出新的 `/Volumes/Model` 后立刻探针 ⇒ 仍挂死 ⇒ **不是「挂载点中毒」，是设备/驱动层**）；**`diskutil eject` 无效**（报 ejected 但设备仍留在 IOKit）；**用户态没有可重启的 USB 块设备守护进程**（`launchctl list` 只有 `usbnotificationagent` 与 `DiskArbitrationAgent` ⇒ 存储栈在内核里 ⇒ **Software 层没有把手**）。
  > **④ 「睡眠被拒」的两个机制（供下次别再踩）**：① `screensharingd` 持有的 `PreventSystemSleep` 断言会**静默否决** root 的 `pmset sleepnow` ⇒ **必须先在【客户端侧】断开屏幕共享**（⚠ **只杀服务端的 `screensharingd` 没用 —— 客户端会在 ~2 秒内自动重连把它复活**）；② **自排的 RTC 唤醒离 `sleepnow` 太近会把睡眠腰斩**（⚠ 5 秒 ⇒ 看起来像「没睡成」）⇒ **每次复位前必须 `pmset schedule cancelall` 清旧闹钟**（⚠ **正确语法不带参数**：`cancelall wake` 会报 Usage 错误）。
  > **⑤ 处置顺序（第 3 版 · 请照这个做）**：
  > ① **在 MBP 旁做物理拔插**：拔插 **RTL9210B-CG** 那个 USB 扩展坞的电源/线缆 ＋ **PCIe Lexar 那块**的 Thunderbolt/PCIe 线 —— ⚠ **不需要重启、不需要解锁 FileVault、连接不断**（这是它比「整机断电重启」好的地方）；
  > ② 拔插后告诉我一声，我在 mini 侧跑 `scripts/respire_mbp_external_volume_recheck.sh` 自动复验；
  > ③ **若整机有人到场**，断电重启是更强的复位（⚠ 但**必须有人在键盘上敲 FileVault 密码**，否则机器失联）；
  > ④ **到那一步仍卡**，才轮到「介质是不是真坏了」（需 `sudo fsck_apfs -l -n`，且必须区分「卡死」与「坏道」—— 处置完全不同）。
  > **⑥ 可并行的绕过路（不需要任何人到场，随时可做）**：**MBP 的 11 条 oMLX 软链里有 10 条指向那两块坏盘**（⚠ **不是原先以为的 4 个**）⇒ **mini 的 `/Volumes/Lex` 上有同一套镜像库、其中 9 个目标目录都在**（总约 34GB；⚠ **唯一 mini 上没有的是 `coding-next`**）⇒ ⇒ **把权重复制到 MBP 内盘（剩余 817GiB）并改指软链，可直接救回 9/10 个模型**，代价约 1.8 小时（实测 mini→MBP 吞吐约 5.3MB/s，走 DERP 中继）。
  > ⚠ **本轮做过的机器级动作（已全部回滚/收拾干净）**：root 执行 `pmset sleepnow` 一次（真挂起 77 秒后自行恢复）· `pmset schedule cancelall` 清过一次唤醒事件（⚠ **系统自有的 `acmd.alarm` / `calaccessd` 定时器已被它们自己的守护进程自动重新登记**，实测无残留）· 终止过 `screensharingd` 与 `caffeinate`（⚠ **屏幕共享客户端已在 mini 上断开，你可以随时重开 Screen Sharing.app**；`com.apple.screensharing => enabled` 未被改动）· **密码文件已从 mini 抹除**（`~/.mbp-sudo-pass` 先覆写后删除）。
  > ⚠ **本轮修掉我自己写的三个脚本 bug**（`scripts/respire_mbp_external_volume_check.sh`）：**硬编码 `/dev/diskN`**（设备号会漂 ⇒ 挂死卷根本没卸掉，一直留在 `/Volumes`，违反了「不留悬着读的挂载点」）· **`diskutil mount` 挂整盘**（APFS 容器的卷根本挂不上 ⇒ 那几轮探针是残缺的，必须 `mountDisk`）· **卸载时无差别卸 `/Volumes` 下所有卷**（会误卸 Disk Image 协议的农场盘 ⇒ 改用 `BusProtocol` 判据：外置物理盘 = USB/PCI-Express/Thunderbolt、磁盘映像 = `Disk Image`、内盘 = `Internal=true`）。
  > ⚠⚠⚥ **2026-11-07 19:40 补记：拔插这件事已经定成「用户下次到办公室自己做」，现场照做的一页纸在 `docs/2026-11-07-MBP-EXTERNAL-RESET-RUNBOOK.md`**（拔哪三样、怎么认、别拔什么、四条禁令、拔完等多久、回来告诉我一声）。
  > ⚠ **要拔的三样（认设备，不认端口号）**：**A** = 叫 **TB504 mini** 的 USB4 小扩展坞（Lexar 2TB）· **B** = USB-SATA/NVMe 转接盒（RTL9210B-CG 2TB）· **C** = USB 显示/视频类小适配器（8.3MB `UDISK`）。
  > ⚠⚠⚥ **两条雷（写进指南了）**：① ⚠ **MBP 没有内置网口** —— `en0` 就是 ASIX `AX88179A` 这只 USB 2.5G 网卡（`192.168.77.100` 靠它）⇒ **别拔整只扩展坞的上行线**（会连带把网拔掉），**只拔设备自己那一头**；② ⚠ **拔插时网络会闪断几秒**（网卡被连带复位）⇒ Tailscale/SSH 会自己回来，**不用管**。
  > ⚠ **权重复制本轮不做**（2026-11-07 19:40 用户裁决：等拔插后一次性解决）⇒ ⇒ **MBP 上 11 条 oMLX 软链里 10 条仍指向坏盘**，这 10 个模型在拔插完成前不可用（⚠ 拔插成功即自动恢复，不需要额外动作）。
  > ⚠ **「cua-driver 是不是元凶」的排除结论**：**不是，不要 kill** —— 它不持有任何块设备/USB 句柄、线程没卡住、**MBP 上的实例 11-07 才启动（故障 11-06 就已存在）**、且同款驱动在 mini 上连跑 1 天 23 小时 USB 全程健康；⚠ 实测**五个外置盘设备节点全部无人持有** ⇒ **不存在"该 kill 哪个进程"这个选项**。
  > ⚠⚠⚥⚠⚥ **✅ 2026-11-07 20:22–20:29 解决段（真正的解，也推翻了我自己 20:22 的一个误判）**：
  > **① 突破口**：`fdesetup` 的 `authrestart` 命令（本机 `man fdesetup` 原文：**「it restarts the system, bypassing the initial unlock」**）⇒ ⇒ **「整机断电重启」第一次变成【可无人值守执行】**，**不需要人到 MBP 键盘前敲 FileVault 密码** ⇒ ⇒ **第 3 版结论（拔插是唯一手段）作废**。
  > **② 两个必须记住的坑**：
  > - ⚠⚠⚥ **plist 必须同时带 `Username` 和 `Password`** —— 只给 `Password` ⇒ `Error: Authentication failed`（**sudo 只要密码、FileVault 要「谁+密码」**）；
  > - ⚠ `-delayminutes 0` = 立即重启 / `-1` = **只上膛不重启**（⚠ **可当安全试跑**：先用 -1 验证认证通过，再用 0 真重启）。
  > **③ 执行与结果**：20:22:13 `authrestart` 认证通过并打印 `Shutdown NOW!` ⇒ 20:22:21 断线 ⇒ **约 20:23 自动上电** ⇒ ⚠ **FileVault 用 SMC 里那把密钥【自动解锁成功】**（**我的公钥直接登录即证**）⇒ **20:29 复验：三个外置卷全部 `open OK`**（`/Volumes/Model`、`/Volumes/MODEL-STORE`、`/Volumes/USBDISPLAY`、`/Volumes/Model/LMStudio`），⚠ **且设备号全变**（Lexar `disk8→disk6`、UDISK `disk10→disk8`）⇒ **外置设备被真正重新枚举** ⇒ ⇒ **证实卡住的是「USB4/雷雳主控那一层」，而睡眠不碰它**（睡眠后设备号没变）。
  > ⚠ **我自己 20:22 的一处误判（已订正）**：当时我看到「无 ping 回应 + 端口全关」就判定它**只是关机没上电** ⇒ **其实它是在启动**（我读成了「没电」）⇒ ⇒ **教训：判「机器断电」之前必须先区分「没上电」与「在启动」—— 用 Tailscale 的 `offline, last seen` + 同网段端口扫 + **等够时间** 三件事一起看**。
  > **④ 重启后的遗留（只影响自动运维，不影响外置介质）**：无图形登录 ⇒ **ClashX Meta 没起来 ⇒ 7890 代理无人监听 ⇒ `tailscaled` 连不上控制面 ⇒ 节点 logged out** ⇒ **mini 侧看护（走 Tailscale）暂时够不着它**；⚠ **控制面直连在本地网络不可达（curl 超时 10 秒）、走代理 302 正常 ⇒ 代理是必需品，不能靠清系统代理绕过**。
  > **⑤ Respire 没受影响**：`rsrs --runtime-internal` 与 `--core-worker-internal` **均在跑** —— ⚠ **master password 不在钥匙串里**，在 `~/.rsrs/respire-credentials.env`（600 明文，键 `addr`/`user`/`login_pass`/`super_pass`）⇒ **supervisor 自己读它拉起 runtime ⇒ 不需要图形登录** ⇒ ⇒ **记忆链路不依赖 GUI 会话**。
  > **⑥ ⚠⚠⚥ 已被第 ⑦ 段取代（不必做）**：**在 MBP 图形界面登录一次** —— ⚠ **路径已备好**：mini 上已开端口转发 `ssh -N -L 5901:192.168.77.100:5900 studio-01` ⇒ 在 mini 上用 Screen Sharing 连 **`vnc://localhost:5901`** ⇒ 输你的密码登录 ⇒ **ClashX 起来 → Tailscale 回来 → mini 侧看护恢复自愈**（⚠ 你的 Screen Sharing.app 客户端先前被我关掉了，重开即可）。⇒ ⇒ **它不再必要**（见 ⑦：**代理已能脱离 GUI 自己跑 ⇒ Tailscale 已回来 ⇒ 看护已恢复自愈**）。
  > **⑦ ✅ 2026-11-07 20:35–20:52 解决段（不用人操作 · 代理无头接管 ⇒ 剩余阻塞项清零）**：
  > - **① 突破口**：MBP 上**本来就装着 Homebrew 的 mihomo 1.19.33**（`/opt/homebrew/bin/mihomo`）⇒ ⇒ **代理内核可以脱离 GUI 单独跑**；⚠⚠⚥ **而 ClashX Meta 的 App 包里【没有】独立内核**（包内只有 GUI 二进制 + ProxyConfigHelper ⇒ **它的内核内嵌在 GUI 进程里**）⇒ ⇒ **这才是「没有图形会话 ⇒ 代理起不来」的真正机制**（⚠ 之前只记了「ClashX 没起来」，没追到这一层）。
  > - **② 配置现成，不用重造**：Clash 自己的 `work.yaml` 是**静态出口**（⚠ **没有 `proxy-providers`** ⇒ **不需要联网拉订阅** ⇒ 无图形会话也能起）· `mixed-port: 7890`（**正好等于系统代理指向的端口**）· `tun.enable: false`（⚠ 不抢 utun）· `dns.listen: 127.0.0.1:6053`（⚠ **非 root 可绑** ⇒ 不需要 sudo）；⚠ `mihomo -t` 校验**通过**（`test is successful`）。
  > - **③ 落地（20:37）**：新脚本 `scripts/respire_mbp_headless_proxy.sh`（已部署到 MBP 的 `~/.local/bin/mbp-headless-proxy.sh`，⚠ **两处 sha256 逐字相同** ⇒ 仓内是权威副本）⇒ 无头内核监听 7890 ⇒ ⇒ **`tailscaled` 立刻连上控制面**（Health 从「logged out … connection refused」变成 `BackendState: Running`）⇒ ⇒ **mini 上 `ssh mbp` 直连恢复**（节点 `100.68.80.44` active · relay `bjc`）⇒ ⇒ **看护恢复自愈**；⚠ **ClashX GUI 一出现就自动让位退出**（1 秒粒度 ⇒ 把 7890 交回 GUI 托管）。
  > - **④ 闭环补全（本次仓内改动）**：看护原本**只能走 Tailscale** ⇒ 而 Tailscale 又依赖那个代理 ⇒ **MBP 再重启一次就会永久瞎**（代理起不来 ⇒ 看护够不着 ⇒ 没人拉代理 ⇒ 循环卡死）⇒ ⇒ **已给看护加【兜底通道】** `ssh -J studio-01 192.168.77.100`（跳板进办公室网段的 LAN 地址）⇒ **两条通道都实测过**（⚠ 主通道**超时的真实形态**也测了：24 秒内切到兜底并判 ALIVE）⇒ **看护现在还会顺手保代理在跑**（实测：把无头内核与它的守护一起杀掉 ⇒ 下一轮即拉回，7890 重新有人监听）。
  > - **⑤ 一个值得记住的机制订正**：**代理是「（重）连控制面时必需」，不是「持续必需」** —— 实测**杀掉无头内核后 Tailscale 仍然在线**（`tailscaled` 已建立的连接还在）⇒ ⇒ 「代理没了 ⇒ 节点立刻 logged out」**不成立**；**真正 logged out 的是【重启后要重新连控制面】那一刻** ⇒ ⇒ **看护要保的是「下次重连时它在」**。
  > - **⑥ 记忆链路口径必须分三层（不许折）**：① **常驻 runtime 在不在** —— ✅ 在（`rsrs --runtime-internal` + `--core-worker-internal`，口令由 supervisor 从凭据文件注入 ⇒ **不依赖图形会话**）；② **CLI 级探针通不通** —— ⚠⚠⚥ **无图形会话时【登录钥匙串是锁着的】**（`security show-keychain-info` → `User interaction is not allowed.`）⇒ `rsrs` 取不到本地会话密钥（它要**五把**：PASS/SECRET/KDF_SALT/WRAPPED_URK/URK_NONCE）⇒ CLI 一律报 `need RSRS_PASS (master password)` ⇒ ⇒ **那是【读不到】，不是【链路坏了】** ⇒ **仓内复验脚本第 7 节已改成三分态如实报告**（⚠ 之前它直接把这条印成 `status=fail` ⇒ **是探针选错了**）。
  > - **⑦ 最终验收（20:47）**：`/Volumes/Model`、`/Volumes/MODEL-STORE`、`/Volumes/USBDISPLAY`、`/Volumes/Model/LMStudio` **全部 `open OK`** · **11 条 oMLX 软链 11/11 可解析 · 断链 0** · 挂载点已清理（不留悬着读）· supervisor 与两条 runtime 进程都在跑。
  > - **⇒ 本条现在的状态**：**外置介质故障 ✅ 已修复** · **自动运维 ✅ 已闭环** · **只剩「锦上添花」= 有空时在 MBP 图形界面登录一次**（⚠ 目的只剩【用户级 LaunchAgent 加载】与【让 GUI 接管代理】，**不再是为了 Tailscale**；⚠ **不做也不影响任何自动运维**）。
- [x] **143. MBP 上 claude 报 `ECONNREFUSED` —— 不是被墙，是 magpie 没跑**（2026-11-07 21:05 实测 → **21:15 已解决**，**P1**）
  > **症状**：你在 MBP 上用 claude（`auto/GLM-5.3[1m]`）发消息 ⇒ `API Error: Connection refused — a firewall or proxy may be blocking it (ECONNREFUSED)`。
  > **根因（三步各查一次）**：
  > - ① **claude 要连谁**：`~/.claude/settings.json` ⇒ ⚠ **`ANTHROPIC_BASE_URL = http://127.0.0.1:3425`**（**本地**端口 ⇒ 所以报的是「连接被拒」不是超时）；
  > - ② **3425 是谁**：**magpie 应用**（mini 上实测 PID 37131 监听 `*:3425` ⇒ 它是本地 Claude 路由器）；
  > - ③ **MBP 上 3425 有没有主**：❌ **无人监听** ⇒ **magpie 根本没在跑**（⇒ 与 mini 对照差异 = **magpie 在 mini 跑、在 MBP 没跑**）。
  > ⚠⚠⚥ **顺带排掉「被墙」**：同一时刻 MBP 上直连 `api.anthropic.com` 返回 **403**（403 = **到了服务端**）⇒ ⇒ **直连是通的** ⇒ ⇒ **清系统代理/清环境变量都没用**，问题纯粹是「本地 3425 没人在听」。
  > **为什么 magpie 起不来**：和 Respire supervisor **同一堵墙** —— GUI 版 magpie 由 **Aqua 域** LaunchAgent（`com.yetone.magpie` · `LimitLoadToSessionType=Aqua`）拉起 ⇒ **无图形会话 ⇒ 该作业根本不在 launchd 名册里**（`launchctl list | grep magpie` 为空）⇒ ⇒ **没图形会话 ⇒ 起不来**。
  > **解法（不需要图形登录）**：magpie 自带 **`magpie serve`**（只跑网关、不需要桌面；⚠ `magpie tui` **要真 TTY** ⇒ 实测报 `could not open a new TTY` ⇒ 不可用）⇒ ⚠ **真源在 dotfiles 仓**：`~/dotfiles/bin/magpie-gateway-ensure.sh`（拉起 + 判就绪）+ `magpie-gateway-supervise.sh`（60s 脱离式守护循环）⇒ **本仓不另造第二份**；⚠⚠⚥ **那套脚本自己也有个真因级 bug**：旧实现「起 tui → `sleep 2` 就判就绪」⇒ **必然判失败**（TUI 要几十秒才绑端口）⇒ 守护每 60s 重拉 ⇒ **端口永远起不来** ⇒ ⇒ **这才是「脚本明明在位、网关却一直是死的」的真因（脚本在位 ≠ 起得来）** ⇒ **已修**：默认用 `magpie serve` + **轮询等就绪**（`MAGPIE_READY_TIMEOUT`，默认 45s）· serve 没绑上再退 tui · 存活判定仍用 TCP `nc -z`。
  > **验收**：3425 有主 ⇒ `/v1/models` → **200** · `/v1/messages` → **400 带业务错误**（在应答，不是拒连）⇒ **端到端真实请求（`model=auto/glm-5.3`）拿到真实模型响应**（`model=zcode/GLM-5.3`）⇒ ⇒ **claude 链路打通**；⚠ **自愈演练**：杀掉网关与守护 ⇒ **mini 侧看护下一轮即拉起**（新 PID · 200）；⚠ **21:20 收敛到 dotfiles 事实源后复验仍通过**（由 dotfiles 的脱离式守护持有 3425）。
  > **⇒ 本条现在的状态**：**✅ 已解决**；⚠ **代价**：MBP 现在**没有图形会话** ⇒ Aqua 域的服务（magpie GUI、用户级 LaunchAgent）都不会自动起 ⇒ **要它们起得来，仍需你在这台机上图形登录一次**（走 Screen Sharing 连 `vnc://localhost:5901`；⚠ 那条通道实测是通的：RFB 握手正常、MBP 侧 `screensharingd` 在画帧）。

## 🟢 家庭侧盘点（2026-10-20 已由 Agent 只读完成，见 `reports/HOME-INVENTORY-20261020.md`）


- [ ] **42. 「收紧上下文」在没人声明时**退化成了放行** —— 实测加载落在 LM Studio 全局默认 262144**（2026-10-24，**§5.69**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.69 ⑦）
  > **实测结论 `[已验证]`**（MBP，2026-10-24 07:45）：
  > - `composition.py` 的注释**逐字**写着：
  >   「LM Studio 系后端: 数据面 ensure_loaded 触发的 lms load **必须显式带上上下文限制**……
  >   否则裸 lms load 落到 LM Studio 全局 defaultContextLength 设置 —— 本机曾被观察到按模型最大值
  >   (262144/852736) 加载, **28GB+ 权重直接打穿统一内存** …… **取 min 是刻意收紧**」
  > - 但实现是 `min((placement.context_limit for ... if placement.context_limit), default=None)`
  >   ⇒ ⇒ **MBP 那 8 条 lm_studio 落点的 `context_limit` 全是 `None`** ⇒
  >   ⇒ **min = None ⇒ 压根不传 `-c`** ⇒ LM Studio 用**全局默认 262144**。
  > - ⇒ **实测**：本波那次冷启动，`lms ps` 显示 **`contextLength: 262144`** ⇒
  >   **正是那段注释警告过的形态**（今天这个模型只有 2 GB，尚未打穿；**43.85 GB 的 `coding-next` 就是那个量级**）。
  >
  > ⇒ **「收紧」在「没人声明」时变成了「放行」** ⇒ **fail-open**。
  >
  > ✅⚠⚠⚠ **2026-10-24 08:45 订正（§5.70）——「分支」我已经定了，「数」还是你的**：
  > - **机制确实有效**（实测）：声明 32768 ⇒ 加载时 `lms ps` 显示 `contextLength: 32768`
  >   ⇒ **但 33 条落点只有 8 条声明过**（全在 `omlx_app`）⇒ **21 条 LM Studio/Ollama 一条没声明**
  >   ⇒ **「收紧」在 LM Studio 后端上从未生效过**。
  > - **病根是「两处各算各的」**：路由侧兜底 **32768**，加载侧 `min(..., default=None)`
  >   ⇒ **没人声明就不带 `-c`** ⇒ 实到 **262144** ⇒ **承诺 32768、实到 262144**。
  > - **已修并上真机**（omlcx PR 101 → `a65a201`，CI 双平台绿）：
  >   新增 `domain/context.py` 作**唯一真源**（`min(声明, 实物)` / `min(实物, 32768)` / `32768`）
  >   ＋ 适配器读原生面 `max_context_length` 作**物理上限**（fail-closed 封顶）
  >   ＋ 加载侧改成**逐模型**算 `-c` ⇒ **永远有值**。
  >   ⇒ **真机实测 `contextLength: 32768`**（修前 262144）⇒ **承诺 = 实到**。
  >   ⇒ **catalog 侧算法一个字没动 ⇒ 零路由行为变化**。
  >   ⇒ 护栏：合同 **15 项** · **变异 6/6** · omlcx 全量 **1280 passed / 1 skipped**。
  > - ⇒ ⇒ **「分支」不用你定了**（fail-closed，32768 沿用既有同值口径），
  >   **而且声明超过物理上限会被自动截断 ⇒ 填错也伤不到物理**。
  >   ⇒ **剩下的只有一件事：给哪几条落点声明多少** —— 那是**纯粹的产品选择**
  >   （收得越紧 ⇒ 长文请求越早被截断）。
  >
  > **要你定的一件事**：**剩下那 25 条落点，各声明多少？**
  > - 我的建议：**先只给「大上下文模型」声明**（按物理上限给，如 262144），
  >   **其余保持不声明**（⇒ 自动按 32768 加载，内存最省）⇒ **先解掉「长文请求被截断」的痛**。
  > - ⚠ **另一条路**：什么都不声明 ⇒ 全部按 **32768** ⇒ 最省内存，但**超过 32k 的请求会被截断**。
  > - ⚠ **注意粒度**：声明是**逐落点**的（键 = `backend_model_id`）⇒
  >   **一个 8194 的声明不会再把同后端的其他模型一起拖到 8194**（§5.69 的老行为已修）。
  >
  > **Agent 可立刻做、零授权**：**本条已经落盘**（§5.70 ①–⑩）· **合同测试已把「收紧」这条口径钉住**
  > ⇒ **改起来是有护栏的**；**只差你定那些数**。
  >
  > ✅⚠⚠⚠ **2026-10-24 12:05 补（§5.73）——「25 条各填多少」这个问题本身问错了**：
  > - ⚠⚠⚠ **§5.70 的机制只覆盖了三条后端路径里的**一条**（`lm_studio`）**：
  >   **`ollama` 与 `omlx_app` 两条路上，客户端根本控制不了上下文**
  >   ⇒ ⇒ **「填了声明」也不等于「实到会变」** ⇒ ⇒ **三组必须分开处理**：
  >   ① **`lm_studio` 那 14 条**：填了**就生效**（§5.70 已把 `-c` 修好）
  >      ⇒ ⇒ **建议值 = min(该模型原生 `max_context_length`, 32768)**
  >      ⇒ ⇒ **这是唯一「填了就有用」的一组**；
  >   ② **`ollama` 那 7 条**：**填了也不改实到**（适配器从不传 `num_ctx`）
  >      ⇒ ⇒ **必须先上上游 PR 103**（读 `details.context_length` ＋ chat/load/tune/embed 四处带 `num_ctx`）
  >      ⇒ ⇒ **上线后填一个数就够**：声明一个数 ⇒ **两台机器都按这个数服务**（不再依赖各机 VRAM）；
  >   ③ **`omlx_app` 那 12 条**：**加载端点没有 body 参数** ⇒ **客户端改不了**（服务端没这个入口）
  >      ⇒ ⇒ 只能**收窄承诺去迁就实到**（而实到**现在读不到**）
  >      ⇒ ⇒ **要么先测出 app 的真实窗口，要么把声明明确成「上限承诺」而不是「服务窗口」**。
  > - ⚠⚠⚠ **优先级要反过来**：**风险不在「没声明的那些」，在「声明了 262144 的那 4 条 `omlx_app` 落点」**
  >   （含 `qwen-3.6-35b-local`，权重 20.4 GB）
  >   ⇒ ⇒ **内存守卫完全不看 `context_limit`** ⇒ ⇒ **KV cache 不在预算里**（#47 的第三个面）
  >   ⇒ ⇒ **在 24 GB 的 mini 上：守卫判「放行」，实际需求远超 24 GB ⇒ 活的风险**。
  > - ⇒ **要你定的是三件事**：
  >   ① **那 4 条 262144 的声明要不要收窄**（收窄 = 收承诺；不收 = 留一条活的风险）；
  >   ② **`omlx_app` 那 12 条**：声明成「上限承诺」还是「服务窗口」；
  >   ③ **`lm_studio` 那 14 条**：按建议值填（`min(原生, 32768)`）还是只给大上下文模型填。
  > - ⇒ **Agent 侧已做**：探针第 10 层「上下文承诺层」已把这三组**机检化**
  >   （实测 **19/33 条 `NOT_CONTROLLABLE`**）· ⚠ **上游 PR 103 已开**（⚠⚠⚠ **已合入并已部署到两台机** —— ⚠ **不是「已开」**）· 合同测试 240 → 256 · 变异 10/10。
  >
  > ✅✅⚠⚠⚠ **2026-10-24 12:50 已执行（§5.74）—— 你要定的三件事我定了、落了配置、上了真机**：
  > - **依据你那句「其他的，你来决定，我给你授权，推送吧。以及处理」**
  >   ⇒ ⇒ **#42 从「待拍板」变成「已执行 ＋ 可机检」**：
  >   ① **那 4 条 262144 的 `omlx_app` 声明 ⇒ 收窄到 32768**（天花板）
  >      （`qwen-3.6-35b-local` / `coding-next-local` / `vision-local` / `gemma-4-e2b-it-mlx-8bit-local`）
  >      ⇒ `embedding-local` 的 40960 也一并收到 32768；`mythos-fast-local`（32768）与两条 8194 **不动**
  >      （8194 是**模型原生面**，比天花板更精确）；
  >   ② **`omlx_app` 那 12 条 ⇒ 声明成「上限承诺」**（客户端控制不了 ⇒ 只能承诺「不超过 32768」）
  >      · 4 条未声明的补齐为 32768；
  >   ③ **`lm_studio` 那 14 条 ⇒ 全部 32768** —— 实测三台机（MBP / mini / y7000p）的原生上限
  >      **全部 ≥ 131072** ⇒ ⇒ `min(原生, 32768)` 恒等于 32768
  >      ⇒ ⇒ **与「不填」在路由侧零差别 ⇒ 零路由行为变化**；
  >   ④ **`ollama` 那 7 条 ⇒ 4096** —— ⚠ **因为声明会随请求走到另一台机器**
  >      （`mbp-m5-max-128g-ollama` 的 `base_url` 是 `127.0.0.1` ⇒ 在 mini 上它指 mini 的 ollama ⇒ #45）
  >      ⇒ ⇒ 取两台机 ollama **自报**窗口的**最小值**（mini **4096** / MBP **262144**）
  >      ⇒ ⇒ **代价如实记账**：MBP 的 ollama 面被暂时收到 4096，**但代价实测为 0**
  >      （那 2 条落点指的两个模型**两台机的 ollama 库存里都没有**）⇒ **解除条件 = #45 的机器维度落地**。
  > - **已落两台机**（`measured_from 2026-10-24`）：**33/33 条落点全部显式 `context_limit`**
  >   （分布 **32768 × 24 ＋ 8194 × 2 ＋ 4096 × 7**，两台机**逐字段相同**）
  >   ＋ omlcx **`4871135`**（PR 101/102/103）已装到两台机 ＋ 守护进程重启（均 `HEALTHY`）（⚠ **这是 §5.74 那天的状态** —— ⚠⚠⚠ **当前值见方案 §5.80 ①**：**mini = `dff3abf`（PR 107）** · ⚠ **MBP = `4fcc19e`（PR 104）**）
  >   ⇒ ⇒ 备份三件套：mini `~/omlcx-backups/20261024T043845Z/`、MBP `~/omlcx-backups/20261024T044052Z/`
  >   ⇒ ⇒ **回滚 = 逐字节还原**。
  > - **探针当场抓到并清掉 2 条假红**：换包后第一次复跑，MBP 视角报 2 条 `PROMISE_UNDER`
  >   ⇒ ⚠ **那 262144 是「服务器自己算的默认窗口」＝ 反事实**（客户端已显式下发 `num_ctx` ⇒ 不会被使用）
  >   ⇒ ⇒ **同一份承诺，在「默认窗口大」的机器上假红、在小的机器上不红**
  >   ⇒ ⇒ 修后两台视角**判定分布一致**（12 `NOT_CONTROLLABLE` ＋ 21 `UNDECIDABLE`，**over/under 各 0**）。
  > - ⚠ **本条仍开着的原因（属 #45 / #47，不是 #42）**：
  >   **守卫仍读声明值、仍不看 `context_limit`** ⇒ **KV cache 仍不在预算里**（#47 的三个面）
  >   ⇒ ⇒ **上游 PR**；**#45 的机器维度**也要你点头（配置级修法已实测不可行：MBP 的服务**只绑回环**）。
  >   ⇒ ⇒ **#42 本身的三个数已定并落地，剩下的是「守卫」与「机器维度」两件别的事。**

- [ ] **43. 手工卸载模型后，紧接着的那次请求必然 503** —— 病根是适配器的「已加载」缓存每 45 秒才刷新一次**（2026-10-24，**§5.70 ⑥**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.70 ⑥）
  > **实测结论 `[已验证]`**（MBP，2026-10-24 08:40，对照实验 A/B）：
  > - 手工 `lms unload minicpm-v-4.6` ⇒ **立刻**发请求 ⇒ **503 `backend_unavailable`**；
  >   **等一个探针周期（45 秒）**再发 ⇒ **HTTP 200**。
  > - ⇒ ⇒ **两次请求的差 = 缓存窗口的宽度 = 45 秒**。
  > - ⇒ **对照实验 A 是在逐字节还原的干净配置上做的** ⇒ **与 §5.70 的改动无关**，
  >   是**既有**缺陷。
  > - ⇒ ⚠ **这很可能就是 §5.54 那个「MBP 上偶发 error、未复现、未查清」的真因**
  >   —— 它「偶发」是因为**只在「外部卸载后、缓存刷新前」这个窗口里发生**。
  > - 病根：适配器维护一份「当前已加载模型」的缓存，每轮 `discover()` 刷新；
  >   ⇒ 缓存说「已加载」时 chat 路径**不加载直接打 HTTP** ⇒ LM Studio 说没加载 ⇒ 503。
  >
  > **要你定的**（三条路，各有代价）：
  > ① **不动** —— 影响面小（只在「外部手工卸载」后出现一次）⇒ 但 §5.54 那种「偶发 error」会一直背锅不清。
  > ② **失败时回退**：HTTP 报「模型未加载」⇒ **作废缓存 + 强制加载一次 + 重试一次**
  >    ⇒ 修掉这个窗口，但**改了请求路径的重试语义**（多一次重试 ⇒ 延迟与幂等都要看）。
  > ③ **缓存缩短**：把 `loaded` 缓存的过期窗口从 45 秒压到几秒 ⇒ 窗口变小但没消掉，且**多几次 `lms ps`**。
  >
  > **Agent 可立刻做、零授权**：**本条已落盘**（§5.70 ⑥）· **复现办法已经写死**
  > ⇒ **只差你选哪条路**。

- [ ] **44. 跨机算力事实上是断的 —— 11 条跨机落点自 2026-10-04 起全部 stale**（2026-10-24，**§5.70 ⑦**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.70 ⑦）
  > **实测结论 `[已验证]`**（MBP，2026-10-24 08:40）：
  > - 落点 **33 条 / fresh 22 / available 19** ⇒ ⇒ **恰好只有 MBP 自己的 22 条 fresh**
  >   ⇒ **macmini 8 条 + y7000p 3 条全部 stale**。
  > - `com.omlxc.daemon.err.log` 里 **`Tailscale status has an invalid shape`**，
  >   **首次出现 2026-10-04 15:37** ⇒ 累计 **25503 次** ⇒ **不是本波造成的**。
  > - 手工探 `/var/run/tailscale.brew.sock` ⇒ 返回 **`invalid localapi request`**
  >   ⇒ ⇒ **取不到 tailscale 快照 ⇒ 远端后端拿不到授权 ⇒ 跨机落点全 stale**。
  >
  > ⇒ ⇒ **「算力/集群」这个角度，目前只兑现了本机**（方案 §4 算力角度的读数一直按「舰队」算，
  > **但跨机那 11 条其实一直不可用** ⇒ 那些数字要按本波的口径重读）。
  >
  > **要你定的**：
  > ① **先查 tailscale.brew 侧**（`/var/run/tailscale.brew.sock` 的 localapi 为什么不给 status）
  >    —— **Agent 可做**（只读探测，不改配置）。
  > ② **若 tailscale 侧正常** ⇒ 改 omlxc 的 tailscale 适配器取法 ⇒ **要开上游 PR**。
  > ③ **或**：接受「跨机算力这一期不兑现」，把方案里的算力角度**改成只算本机** ⇒ **要改方案口径**。
  >
  > ✅⚠⚠⚠ **2026-10-24 10:03 订正（§5.71）—— ①② 已做完并上真机；③ 已不必选**：
  > - **病根不是 tailscale 侧坏了，是我们的解析器过严** —— tailscale 对**认不出操作系统**的 peer 报
  >   **`OS: ""`**（实测那条叫 **`muse`**，其余 4 条都有 `macOS`/`windows`；`muse` 创建于 **2026-09-28**，
  >   而第一条授权失败日志是 **2026-10-04 15:37** ⇒ **相差 7 天，时间对得上**）
  >   ⇒ 适配器把「OS 非空」当成**快照有效性的前提** ⇒ ⇒ **一条 peer 加入，整份快照 invalid，全舰队授权失守**
  >   （累计 **25644 次**）⇒ **单点否决形态，不是部分降级**。
  > - ⚠ **我自己在 §5.70 ⑦ 判错过一次**：手工探 socket 拿到 `invalid localapi request`
  >   ⇒ 误判「tailscale 坏了」⇒ **其实是我探法错了**（localapi 需要带 `Host: local-tailscaled.sock` 头）。
  > - ✅ **已治本并上真机**（omlcx **PR 102 → `34a375a`**，CI 双平台绿）：
  >   删掉 `or not os_name`、**保留 `or not isinstance(os_name, str)`**
  >   ⇒ ⇒ **零授权语义变化**（`_full_match`/`_partial_match` **都不看 OS**）⇒ **身份字段一个都没放松**
  >   ⇒ **护栏**：合同测试 **25 → 30 项**（tailscale 全族 46 → 51）· **变异 6/6 全被抓住、6 种不同的红法**
  >   ⇒ omlcx 全量 **1288 passed / 1 skipped**。
  > - ⇒ ⇒ **真机验收**：**fresh 22 → 33/33** · **available 19 → 28/33** · **stale 11 → 0** · **授权 33/33**
  >   ⇒ **跨机 11 条全部回到 fresh**（macmini 8 + y7000p 3）
  >   ⇒ **「算力/集群」这个角度第一次兑现了跨机**。
  > - ⇒ **剩下 5 条 unavailable 逐条查实全是「模型真不在盘上」** ⇒ **舰队第一次「available 是在说实话」**。
  > - ⇒ **错误日志归零**（最后一条带时间戳的失败是 **09:15:20**，守护进程 **09:15:34** 重启 ⇒ **此后 0 次**）。
  >
  > ⚠ **本条现在只剩一件事**（**跨机 LM Studio 仍然「加载不了」**）：
  > macmini / y7000p 两个节点实测 **`control_endpoint = null`** ⇒ **没有控制通道**
  > ⇒ omlxc 无法在远端下 `lms load` ⇒ ⇒ **「available」但「加载不了」**（§5.68 规则 140 的老形态，
  > **现在只剩跨机这一处**）。
  >
  > **要你定的（只剩这一组）**：
  > ① **给跨机 LM Studio 配控制通道**（＝ **新开 MBP 自己的 SSH 通道** ⇒ **访问控制红线**，
  >    要你**当次批准**）·
  > ② **或：只把跨机 Ollama 当可用面**（跨机 Ollama 走自己的后端 API ⇒ **不需要控制通道** ⇒ 零红线）·
  > ③ **或：跨机算力这一期不兑现**（把方案里的算力角度**改成只算本机** ⇒ **要改方案口径**）。
  >
  > **Agent 可立刻做、零授权**：**本条已落盘**（§5.71 ①–⑩）· **治本那一半已经上线并验收**
  > ⇒ **只差你选 ①②③**。

- [ ] **45. 同一份 `config.toml` 拷到两台机器 ⇒ 落点指错机器**（2026-10-24，**§5.70 ⑧**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.70 ⑧）
  > **实测结论 `[已验证]`**（mini，2026-10-24 08:40）：
  > - mini 的 `~/.config/omlxc/config.toml` 里，`mbp-m5-max-128g-lm_studio` 的
  >   `base_url` = **`http://127.0.0.1:1234`** ⇒ ⇒ **在 mini 上它指向 mini 自己，不是 MBP**。
  > - mini 的守护进程**是健康的**（socket 在 `~/Library/Application Support/omlxc/omlxcd.sock`
  >   ⇒ `/api/v1/models` 正常返回）⇒ ⇒ **但 mini 跑的是旧包**（没有 §5.69 的本地控制）。
  >
  > ⇒ ⇒ **「同一份配置在两台机器上语义不同」** —— 这是**声明与执行之间的缝隙**的又一例，
  > 而且**这次是配置本身在说谎**（`mbp-*` 这个名字在 mini 上是假的）。
  >
  > **要你定的**：
  > ① **拆成两份配置**（mini 一份、MBP 一份，各自只写自己真有的后端）⇒ **最诚实**。
  > ② **mini 不跑 omlxcd**（它只是这台机器上的一个开发副本）⇒ 停掉即可。
  > ③ **配置里加机器维度**（同一份文件按 `uname().node` 分段）⇒ **改动最大**。
  >
  > **Agent 可立刻做、零授权**：**本条已落盘**（§5.70 ⑧）· **mini 的包可以先对齐到上游 main**
  > （**不动 mini 的配置**，只换包 + 重启）。
  >
  > ⚠⚠⚥⚠⚠⚠ **2026-10-24 23:5x 再订正（§5.82 实测）—— 上面那条前提【已经腐了】，但根因仍然成立**：
  > - ⚠⚠⚥ **两机的 `config.toml` 并不逐字节相同**：
  >   mini `3520842d…`（**28 模型 / 33 落点**）· MBP `d5b387d0…`（**21 模型 / 26 落点**）
  >   ⇒ ⇒ ⚠ **mini 多 7 个模型**（`gemma-4-e2b-it-mlx` · `glm-4.7-flash:q4_k_m` ·
  >   `qllama/bge-reranker-v2-m3:q4_k_m` · `qwen-3.5-9b-flash` · `qwen-3.5-9b-pro` ·
  >   `qwen-3.6-35b` · `zai-org/glm-4.6v-flash`）**＋ 一整段 `policies`**（MBP 的 `policies` 是空的）
  >   ⇒ ⇒ ⚠⚠ **⇒ 所以「同一份配置在两台上指向不同机器」这个说法要改成**：
  >   **两份配置里的回环落点节点名都写死成 `mbp-m5-max-128g-*`**
  >   ⇒ ⇒ **mini 上 22 条回环落点全错、MBP 上 18 条全对**（差 4 条 ＝ mini 独有的那 4 条回环落点）
  >   ⇒ ⇒ ✅ **根因（回环落点的节点名写死）仍然成立 ⇒ ①（拆两份）②（加机器维度）两条路仍然成立**
  > - ⚠⚠⚥⚠⚠⚠ **但多出一条更省事、也更该先做的路**（§5.82 实测）：
  >   **mini 那 7 个「多出来的模型」像是「为了迁就探针」而加进配置的** ——
  >   ⚠ **它们的落点全部指向别的节点**（`macmini-m4pro-24g-lm_studio` / `mbp-m5-max-128g-ollama` /
  >   `mbp-m5-max-128g-omlx-app` / `mbp-m5-max-128g-lm_studio`）
  >   ⇒ ⇒ ⚠ **§5.69/§5.72 记的「7 条探针自己的假红」，被「改事实」而不是「改尺子」处理掉了**
  >   ⇒ ⇒ ⇒ **第三种路（Agent 可先做、但要你点头，因为它动运行时）**：
  >   **③′ 清掉 mini 配置里那 7 条「为探针而加的」条目 ＋ 让探针真正认本地控制（§5.69 的 `lms_executable` 判据）**
  >   ⇒ ⇒ **做完两台机的配置就会一致 ⇒ ⇒ 「拆两份配置」也许就不必了**
  >   ⇒ ⇒ ⚠ **而「mini 22/33 挂错节点」这个数字里混着这 7 条的成分 ⇒ ⇒ **跨机比率不可比**
  > - ⚠ **旧的那条「两机的 `config.toml` 逐字节相同」已登记撤回**（§5.80 ③-2 的 `<!-- retracted: -->`）
  >   ⇒ ⇒ **机器检查会盯住 §0.1/§9/§10/§11 不再断言它**（§5.82 把撤回检查扩到了 §0.1）。
  >
  > ⚠⚠⚥⚠⚠⚠ **2026-10-24 21:1x 补证（§5.80 ③-2）—— 「为什么必须二选一」的机制查实了**：
  > - **两机的 `config.toml` 逐字节相同** ⇒ ⇒ ⚠ **同一行 `base_url` 在两台机上指向两台不同的机器**：
  >   `mbp-m5-max-128g-lm_studio` = `127.0.0.1:1234` ⇒ **在 mini 上它指向 mini 自己**；
  >   `macmini-m4pro-24g-lm_studio` = `100.64.110.118:1234` ⇒ **在 MBP 上它是跨机的**。
  > - ⚠⚠⚠ **而且 `lms_executable` 的有无决定了 `local_control`**
  >   （判据：`composition.py:1642` = `control_endpoint is None AND loopback AND lms_executable is not None`）
  >   ⇒ ⇒ **同一份配置在两台机上「能不能本地控制」也不同**
  >   （mini 那份 `lms_executable` 是 `null` ⇒ 全部 `local_control=false`）。
  > - ⇒ ⇒ ⚠⚠⚠ **「拷一份配置到两台机」在有 loopback 落点的架构里是错的** ⇒ ⇒ **必须把机器身份显式化**
  >   ⇒ ⇒ **这就是 ①（拆两份）②（配置加机器维度）两条路必须二选一的原因**（③「mini 不跑 omlxcd」也可行，但只解 mini 一侧）。
  > - ⚠ **连带解释了一条并发实测到的失败**：加载 `qwen3.8-27b-splash` 报 `unsupported` ⇒
  >   ⚠ **不是「本地控制没启用」，而是「那条落点在 MBP 上本来就跨机」** ⇒ ⇒ 要它能加载，
  >   ⚠ **要么给它一条控制通道（访问控制红线），要么在 MBP 上不选它**。
  >
  > ⚠⚠⚠⚠ **2026-10-24 10:07 订正（§5.71）—— 病根不是「配置抄错了」，是三层，顺序不能反**：
  > - **层 1 · loopback 短路绕过全部身份校验**：
  >   `composition.py:425-427` 是 `if is_loopback_url(backend.base_url): return True, True`
  >   ⇒ **直接返回「已授权」，不做任何身份核对**；而 `is_loopback_url`（`:1748`）要求主机名能解析成 IP
  >   且 `is_loopback` ⇒ ⇒ **触发短路的只有字面量 `127.0.0.1`**（`localhost` **不**触发）。
  >   ⇒ ⇒ **「这台机器上的后端」＝「配置里写着 `127.0.0.1`」—— 一个字面量，没有别的证据**。
  > - **层 2 · `Self` 条目被解析、被唯一性校验，却从不参与匹配**：
  >   `tailscale.py:266-278` 的匹配循环只遍历 `peers`（`Self` 里的自己不在里面）
  >   ⇒ ⇒ **一台机器永远无法通过 tailscale 授权「自己」** ⇒ ⇒ **本机只能靠层 1 的短路**
  >   ⇒ ⇒ **本机的身份因此从来没有被证明过**。
  > - **层 3 · `nodes[].id` 对本机是装饰性的**：
  >   MBP 的本机节点**根本没有 `tailscale` 块**；mini 的本机节点写的**恰恰是 mini 自己的**
  >   `peer_id` / `public_key` / `100.64.110.118` ⇒ ⇒ **本机节点要么没身份，要么身份是自己**。
  > - ⇒ ⇒ ⇒ **三层合起来 = 一句话：「本机」不是一个地址，是一个必须被证明的身份 ——
  >   而这套系统从来没有证明过它。**
  >
  > ⚠⚠⚠⚠ **第四类盲区 `WRONG_TARGET` 的实测（mini 自己的节点视图 ⇒ 真值完全颠倒）**：
  > | 节点 | 真实身份 | `fresh` | `authorized` | `available` | `health` |
  > |---|---|---|---|---|---|
  > | `macmini-m4pro-24g` | **mini 自己** | **false** | **false** | **false** | **degraded / stale** |
  > | `mbp-m5-max-128g` | **另一台机器** | **true** | **true** | **true** | healthy |
  > | `y7000p-rtx4070-8g` | y7000p | false | false | false | degraded / stale |
  > - ⇒ **7 条落点绿着标「MBP · 128 GB」，实际由 mini 自己的 LM Studio（:1234）服务**
  >   ⇒ **mini 的守护进程当前对舰队是「净负贡献」**：它贡献的 7 条 available **全是 `WRONG_TARGET`**，
  >   而**它自己那 8 条 macmini 落点全红**。
  > - ⚠ **为什么会颠倒**（不是玄学）：mini 跑的是**旧包**（还有 `or not os_name`
  >   ⇒ `muse` 的空 OS 让**整份快照**失效 ⇒ **mini 一个节点都授权不了**）
  >   ⇒ **唯一还被授权的，恰恰是那三个走 loopback 短路的后端** ⇒ ⇒ **错的永远是绿的，对的永远是红的**。
  > - ⚠ **不是共享挂载**（本来也以为可能是共享，差点误判）：mini 的 `~/omlx` 是**本机磁盘**；
  >   两边 LM Studio **98 vs 96** 个模型（各自独立下载过）；两边 ollama 清单**几乎不相交**
  >   （只有 `gemma4:31b-mlx` 同一个）⇒ ⇒ **同名 ≠ 同物 ≠ 同机器**。
  >
  > **要你定的（与 §5.70 ⑧ 同一组三选一，现在多了两层依据）**：
  > ① **拆成两份配置**（mini 一份、MBP 一份，各自只写自己真有的后端）⇒ **最诚实**。
  > ② **mini 不跑 omlxcd**（它只是这台机器上的一个开发副本）⇒ 停掉即可。
  > ③ **配置里加机器维度**（同一份文件按 `uname().node` 分段）⇒ **改动最大**。
  > ⚠ **新增的判断依据**：**方案 ② 现在有实测支撑** —— mini 的守护进程目前**只会把错的报成绿的**，
  > **对舰队是净负贡献**；但**方案 ① 也需要你点头**（mini 停掉 omlxcd 之前，
  > **它自己那 8 条 macmini 落点会一起没**，而那才是 mini 该有的）。
  >
  > **Agent 可立刻做、零授权**：**本条已落盘**（§5.71 ⑥⑦）· **mini 的包可以先对齐到上游 main**
  > （**不动 mini 的配置**，只换包 + 重启）⇒ ⚠ **但换包本身不会自动纠正 `WRONG_TARGET`**：
  > **换了新包之后 mini 会从「错的是绿的」变成「自己那 8 条能授权、但 `mbp-*` 仍是错的」**
  > ⇒ ⇒ **换包前要知道这一点**（它会把 7 条错的从红变绿）。
  >
  > ✅⚠⚠⚠ **2026-10-24 11:01 补（§5.72）—— 本条已经成机检了，不再只是人工读数**：
  > - `model_gateway_probe` 新增**第四类盲区 `WRONG_TARGET`** 判定（**只报告、不拦 · 不新增退出码**）⇒
  >   **mini 侧实测：33 条落点里 22 条挂错节点**；**端点层可用率 76.2%**，
  >   而**严格口径（加上「而且是对的那台机器」）只有 28.6%** ⇒ ⇒
  >   **端点层那个数衡量的是「模型在不在那个端点」，不衡量「那个端点是不是它该在的机器」**。
  > - ⚠ **mini 的本机身份这一波被证明出来了**（`macmini-m4pro-24g` · 用**唯一地址**认）⇒
  >   ⇒ **判据是「可判」的**；而 **MBP 侧本机身份不可判**（见 #46）⇒
  >   ⇒ **严格口径在 MBP 上报的是「不可判」，不是「没问题」**。
  > - ⇒ **这不改变本条的三选一**，但**把「② mini 不跑 omlxcd」的依据从推断变成实测**：
  >   ⚠⚠ **口径要写准**：mini 的 **16 条 `EXACT`（= available）里有 7 条是 `WRONG_TARGET`**
  >   （本机 `http://127.0.0.1:1234` 那批）⇒ **这 7 条对舰队是净负贡献**
  >   （另 9 条是跨机后端，**判得对**）⇒ ⇒ **不是「mini 全部是错的」**。
  >
  > ⚠⚠⚠ **2026-10-24 12:50 补（§5.74）—— 「配置加机器维度」这条现在有实测结论了**：
  > - ⚠ **配置级的修法（把 `base_url` 从 `127.0.0.1` 改成 tailnet 地址）**实测**不可行**：
  >   **MBP 的 `:8000` / `:1234` / `:11434` 在它的 tailnet IP `100.68.80.44` 上全部 `000`**
  >   （**三个服务都只绑回环**）⇒ ⇒ 要让 `mbp-m5-max-128g-*` 那 12 条落点在 mini 上指到 MBP，
  >   就得**改服务的 bind** ＝ **改访问控制面 ＝ 红线**（需你当次批准）⇒ ⇒ **本波没有做**。
  > - ⇒ **⇒ 「三选一」收敛成两选一**：**① 拆两份配置** 或 **② 配置加机器维度（代码侧）**
  >   ⇒ ⇒ **② 仍是正解**（一次实现，两台机都受益），但它**必须落在 omlxc 上游**（本波没做）。
  > - ⚠ **本波做的止血**：ollama 那 2 条 `mbp-m5-max-128g-ollama` 落点的声明取 **4096**
  >   （= 两台机自报窗口的最小值）⇒ ⇒ **承诺不会跨机转嫁成 262144**
  >   ⇒ ⇒ **#45 升级为「内存安全问题」的那条风险被按住了**。
  > - ✅ **mini 的已装包已追平**（omlcx `4871135`，§5.74 —— ⚠ **那是那天的值**；⚠⚠⚠ **当前 mini = `dff3abf`（PR 107）**）⇒ ⇒ §5.73 记的
  >   「mini 承诺层与 `WRONG_TARGET` 层在 mini 上都不可判」**已解除**
  >   ⇒ ⇒ ⚠ **但换包本身不纠正 `WRONG_TARGET`**（仍是 22/33 条挂错节点）⇒ **本条仍要你点头**。

- [ ] **46. 一台机器永远无法授权自己 —— `Self` 条目从不参与匹配 ⇒ 本机身份从来没被证明过**（2026-10-24，**§5.71 ⑥**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.71 ⑥）
  > **实测结论 `[已验证]`**（读 omlcx 源码 `src/omlxc/adapters/tailscale.py:266-278` · measured_from 2026-10-24 10:00 · mini）：
  > - `snapshot()` 里 `self_peer, peers = _parse_document(document)`，
  >   `_validate_global_identity_uniqueness((self_peer, *peers))` —— **`self_peer` 只进了唯一性校验**；
  >   而匹配循环 `for index, peer in enumerate(peers):` —— **只遍历 `peers`**。
  > - ⇒ ⇒ **自己（tailscale 快照里的 `Self` 条目）永远不会被匹配到任何 node 策略**
  >   ⇒ ⇒ **一台机器无法通过 tailscale 授权「自己」**。
  > - ⇒ **后果**：本机**只能**走 `composition.py:426` 的 loopback 短路
  >   ⇒ ⇒ **短路成了本机唯一的授权路径** ⇒ ⇒ **身份校验被整体绕过**（= #45 的层 1 + 层 2）。
  > - ⇒ **实测佐证**：mini 的 `macmini-m4pro-24g` 节点声明的 tailscale 身份**恰恰是 mini 自己**
  >   （`peer_id` / `public_key` / `100.64.110.118`）⇒ **即便装上新版包，它也永远匹配不上**
  >   ⇒ ⇒ **mini's 8 条 macmini 落点会一直 0 available**。
  > - ⇒ ⇒ **这和 §5.41 的「回环绑定 ⇒ 不可核」是同一族的坑，但这次在授权层**。
  >
  > ✅⚠⚠⚠ **2026-10-24 11:01 补（§5.72）—— 本条从「读源码推出来的推断」升级成「两台机器都机检确认的事实」**：
  > - `model_gateway_probe` 新增**本机身份**判定：**只有用唯一地址证明了自己是本机的节点**才能当本机
  >   ⇒ ⇒ **认不出来 ⇒ 不可判**（**不判红**）。
  > - ⇒ **实测：MBP 的本机节点 `mbp-m5-max-128g` 只用 `addresses = ['127.0.0.1']` 声明**
  >   ⇒ ⇒ **MBP 认不出「本机是哪个节点」** ⇒ ⇒ **本条不是 mini 独有的毛病，两台机器都有**。
  > - ⇒ ⇒ 而这正好解释了 §5.71 那个「mini 判 `mbp-*`、不判自己的」现象：
  >   **回环不是身份** ⇒ **只有 loopback 的节点永远认不出自己** ⇒
  >   ⇒ **本机只能靠 loopback 短路授权** ⇒ ⇒ **身份永远没被证明过**。
  > - ⇒ ⚠ **代价已经能量化**：**MBP 侧的「严格口径」因此报「不可判 `None`」**
  >   （而不是等于端点口径）⇒ ⇒ **它判不出 MBP 自己有没有「挂错机器」的落点**。
  >   ⚠⚠ **但这不等于 MBP 有错** —— **MBP 视角实测 `WRONG_TARGET` = 0**；
  >   ⇒ ⇒ **这是「没判过」，不是「判过没问题」** ⇒ **哪天 MBP 的本机节点改成写真实地址，
  >   这条立刻能判** ⇒ ⇒ **#46 的修法方向由此更明确**：
  >   **不是「让本机也能被授权」，而是「让本机有一个能被证明的身份」。**
  >
  > **要你定的**：
  > ① **在上游修**：把 `self_peer` 也纳入匹配候选（**需开 omlcx 上游 PR** ⇒ 我可以起草，
  >   但**发 PR / 合入要你当次授权**）—— ⚠ **要同时保证不放松「身份字段必须严格」**
  >   （`ID` / `PublicKey` / `HostName` / `DNSName` / `TailscaleIPs` ＋ **字典键 == PublicKey** 那道绑定，
  >   **一个都不许放松**）。
  > ② **或**：接受「本机身份由配置声明，不做二次证明」⇒ **把它写成明文边界**（不是 bug，是口径）
  >   ⇒ **那 #45 就必须走「拆两份配置」**（因为没有任何机制能发现错配）。
  > ③ **或**：把「本机」从 fleet 概念里**拿掉**（只有一台机器跑 omlxcd，其余只当推理节点）⇒ **改动最大**。
  >
  > **Agent 可立刻做、零授权**：**本条已落盘**（§5.71 ⑥）· **判据已从源码推导出来**
  > ⇒ **只差你选哪条路**（选 ① 的话我出 PR 草稿）。

- [ ] **48. 版本漂移的守卫**不在调度里** ⇒ **下一次 App 升级仍可能黑箱 29 小时**（2026-10-24，**§5.77 ⑦**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.77 ⑦）
  > **问题 `[已验证]`**：`scripts/model_gateway_probe.py` 的**第 7 层「后端版本 vs 兼容上界」**
  > （§5.44 加的）**能把「App 版本越上界」判成红**（并进 `config_drift` ⇒ 退出码 2）——
  > ⚠ **但这个探针在本机/对机都**没有任何调度**（`~/Library/LaunchAgents/` **0 处** ·
  > `crontab` **0 条** · 本仓 `ops/` `config/` **0 处**）⇒ ⇒ **它只在人手动跑的时候才会跑**。
  > ⇒ ⇒ **29 小时那次事故的根因（`0.7.2` > 上界 `(0,7,0)`）本该在升级那一刻就变红，
  > 而实际上它红了 29 小时都没人看见**（因为没人跑它）。
  > **这才是「29 小时黑箱」的最后一环** —— 前面的根因（硬编码常量）已经修掉，
  > 但**「守卫不跑 ⇒ 没人看见」这一环还没修**。
  > **三条路（要你定一条）**：
  > ① **把探针挂进已有的调度**（⚠ **只读、不加门禁、不改退出码** —— 最省事，也最符合 §4.9）
  > ② **上游**：让 daemon 自己在版本越界时**拒绝启动并留下日志**（⚠ **改运行时** ⇒ 要当次授权）
  > ③ **什么都不做**（⚠ 那就承认「App 升级后必须手动跑一次探针」是**操作规程**，
  >    而规程不是机器 ⇒ ⇒ **黑箱可能再来**）
  > ⚠⚠⚠⚠⚠⚠ **⚠⚠⚠ 2026-10-24 21:3x 补证（§5.80 ⑤-2）：这条比「没人跑」更深一层 ——「有一条调度，但它跑的是【没有探针的冻结快照】」**：
  > - **mini** 有 `com.local.work-agent.studio-pull-backup`（每日 **03:30**）
  >   ⇒ ⇒ ⚠ **它跑的是 `~/.local/share/work-agent/releases/be0d7cac5278/ops/studio/pull-backups.sh`** —— ⚠ **一个 release 快照**
  > - ⚠⚠⚠⚠ **那个快照里只有 `config/` 与 `ops/`，探针数 = 0** ⇒ ⇒ **而 main 里有 13 个探针**
  >   ⇒ ⇒ ⚠ **任何新探针都不可能挂进那条 LaunchAgent**（它跑的是**不含探针的冻结副本**）
  > - ⚠ **MBP 上根本没有** work-agent 的 LaunchAgent（只有 `com.lmstudio.server`）⇒ ⇒ **两机调度不对称**
  > - ⇒ ⇒ ⚠⚠⚠ **所以「把探针挂进已有调度」这条路，光做是不够的** ——
  >   ⚠ **得先回答「调度跑的是仓里的代码，还是某个 release 快照」**
  >   ⇒ ⇒ ⚠ **若是 release 快照 ⇒ 那是一条「发布」链路 ⇒ 与 `#38` 的「重装即全灭」是同一个问题的两面**
  >   ⇒ ⇒ ⚠⚠⚠⚠⚠⚠ **⚠ 但查下去发现：它【不是疏漏，是刻意的架构】** ——
  >     `ops/studio/README.md` 明写「**运行服务不追随任意工作树编辑**」＋「`releases/<SHA>` = **固定源码 pin**」
  >     ＋ `install-monitor.py` 的纪律（「**保留已安装固定 pin**…**不切换 release**；**无差异时不写文件**」）
  >     ⇒ ⇒ ✅ **「调度跑冻结快照」是设计**，⚠ **不是 bug**
  >     ⇒ ⇒ ⚠⚠⚠ **所以正确形态是：探针要走同一条「pin → 安装」链路**，
  >       ⚠ **不是**「在 crontab 里直接跑仓里的脚本」
  >     ⇒ ⇒ ⚠ **`#48` 与 `#51` 是同一类问题**：「代码到了没有」与「代码跑起来没有」
  >       ⇒ ⇒ ⚠ **两者都缺同一样东西：一条「发布 / 部署链」的守卫**
  >       ⇒ ⇒ ⚠ **§5.80 已做出那条守卫的探针侧（探针第 13 面）** ⇒ **只差「挂进调度」，而那一步要授权**

  >
  > ⚠⚠⚥⚠⚠⚠ **⇒ ⇒ 2026-10-24 21:4x：**`#48` 的**可执行路径被查实了**（从「三选一」变成「明确步骤 + 明确授权点」）——
  > `ops/studio/install-monitor.py` 的安装契约：
  > ① `--script-root` **必须指向一个 release 目录**（`releases/<SHA>/`）
  > ② ⚠ **必须带「caller-reviewed source manifest」**（**逐文件 sha256**，格式也校验）
  > ③ ⚠ **不匹配就 `ValueError` 拒绝安装** ⇒ ⇒ **这条链路自带「字节没变」的守卫**（纪律比想象中严）
  >
  > | 步 | 做什么 | ⚠ 动什么 |
  > |---|---|---|
  > | 1 | 探针进 release 目录（`releases/<SHA>/scripts/`） | ⚠⚠⚠ **仓库里没有「构建 release」的工具** ⇒ **要先有发布器**（§5.81 ⑤） |
  > | 2 | manifest 补上探针的 sha256 | ⚠ **「caller-reviewed」＝ 要人审**；⚠⚠⚠ **且 `required` 里只有 3 个文件 ⇒ 探针不在被校验清单里** |
  > | 3 | 重新 pin（`install-monitor.py --replace`） | ⚠⚠⚠ **改运行时 ⇒ 要授权 + 窗口**；⚠⚠⚠ **`--replace` 换不了 pin**（§5.81 ⑤） |
  > | 4 | 把第 13 面的判定接进已有回执/告警面 | ⚠ **只报告、不拦**（§4.9） |
  >
  > ⚠⚠⚥⚠⚥⚠ **⇒ ⇒ 2026-10-24 23:3x（§5.81 ⑤ 订正）：上面三步逐条对着源码核了一遍 ⇒ 三步要改写** ——
  > ① `release_root()` 要求 release 目录名是 **12–40 位十六进制**，而**仓库里没有任何构建 release 的工具**
  > ⇒ ⇒ ⚠ **步 1 不是「复制文件」，是「新增一条发布器」**；
  > ② `plan_agent()` 的 `required` **只有 3 个文件**（`ops/studio/<suffix>.py` ＋ health 的 `studio_config.py`
  > ＋ `config/studio.json`）⇒ ⇒ ⚠ **步 2 补了探针的 sha256 也不会被校验**（要么改 `required` 的构成，
  > 要么探针不走这条链）；
  > ③ ⚠⚠⚠ **`--replace` 换不了 pin**：已有 plist 时 `plan_agent()` 走 `mode='existing'`，
  > 传了不同的 `--script-root` ⇒ **`raise ValueError('Maintenance does not replace the installed script root')`**；
  > 不传时**沿用旧 argv** ⇒ ⇒ **必须先卸载旧 monitor ⇒ 就变成 fresh 路径 ⇒ ⇒ 步 2 的 manifest 就不是可选项了**
  > ⇒ ⇒ ⚠⚠ **所以步 2 与步 3 是同一条路上的连续动作，不是可选的两步**；
  > ⇒ ⇒ ⚠ **`#48` 的真正前置比原先写的多一条（发布器）**。
  >
  > ⇒ ⇒ ⚠ **本波做到步 4 的探针侧**（第 13 面 + 合同测试 + 变异）；⚠ **步 1–3 动运行时 ⇒ 要你点头**
  >
  > ⚠ **本波没有做** —— 加调度 = **动调度入口** ⇒ 按规矩**需要你点头**。
  >
  > ✅ **2026-10-25 源码链已闭合（§5.102）**：发布器、精确 gateway manifest、
  > `install-monitor.py` fresh 计划、GUI / 03:30 / `--mode offline --json` argv、
  > 既有 6 文件 exact release 整体补齐与 partial 拒绝均有合同测试。
  > ⚠ **仍不等于已安装**：未执行 installer、未创建 release / manifest / LaunchAgent，
  > 部署与真实周期验收仍需当次授权。
  >
  > ⚠ **2026-10-25 维护合同收紧**：`plan_agent()` 保留既有 health/snapshot 双元素 argv 合同；
  > gateway 的既有维护合同显式钉住脚本 + offline/json 两参数，错误形状拒绝。

- [ ] **49. 仓库那份软链农场已经过期** ⇒ **下一次 `app sync --apply` 会把 App 的模型清单带塌**（2026-10-24，**§5.78 ③**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.78 ③）
  > **问题 `[已验证]`**（MBP，measured_from 2026-10-24 08:0x）：omlcx 仓里的 `models-active/`
  > 是**故意入库**的「alias → 真实权重目录」软链农场（`.gitignore` 明写；**30 条 git 跟踪软链，mode 120000**），
  > 而 `app-models/` 是**故意 gitignore** 的机器本地投影 ⇒ ⇒ **`bin/omlx app sync --apply`
  > 正是从农场投影出投影** ⇒ ⇒ **农场过期 ⇒ 下一次物化会把 App 的清单带塌**。
  > ⚠⚠⚠ **实测：30 条软链里 20 条是断链**（⚠ 探针第一版报 **11** —— 那是假数，真值 **20**，
  > 已用**三个互不相同的判据**逐条复核、零分歧：`os.path.exists` 逐条 · 列目标目录本身 · 探针的「列父目录」。
  > ⚠⚠⚠ **mini 上是 21 条**（同一路径名，但**各机各的 checkout**、不同步 ⇒ ⚠ **两个数不能合成一个**；mini 那份目录 mtime 停在 **2026-09-20**）。
  > ⚠ **断链形态**：**目标模型目录不存在**（父目录在、那个模型目录不在）⇒ ⇒ **可判定的事实**，不是「不可判」。
  > ⚠ **上游 README 自己写着**：「**There is no automated step that rebuilds it**」，
  > 而且记了同型先例（**2026-08-15**：`app-models` 静默塌陷 ⇒ 清单空 ⇒ 生成/路由全失败且无提示）。
  > ⚠⚠⚠ **「守卫写了，但没人跑」**：`bin/omlx` 里**已经有**漂移守卫 `_app_projection_health()`
  > （`bin/omlx:633`，判定 `live*10 < wanted*7` ⇒ 实测 30% **会触发**）——
  > ⚠ **但它只在 `bin/omlx` 被调用时跑**（`bin/omlx:2719`）⇒ ⇒ **与 #48 是同一个病**。
  > ⚠⚠ **范围已收窄（这一条是订正，不是扩大）**：**路由表里那 8 条 `model_path` 是死字段**
  > —— `PlacementSnapshot(...)`（`daemon/composition.py:1623`）**根本没有传 `model_path`**
  > ⇒ ⇒ 它恒为 `None` ⇒ ⇒ **omlcx 运行时零消费** ⇒ ⇒ **它们断链不影响任何运行时行为**
  > ⇒ ⇒ **风险面只有「农场 → App 物化」这一条**。
  > **三条路（要你定一条）**：
  > ① **重生成农场**（把断链指回盘上真实存在的模型目录）——
  >    ⚠ **改软链 = 动 `/Volumes/Model` 侧** ⇒ **需要授权 + 窗口**
  > ② **退役手工农场，改用 App 自己物化**（改 `bin/omlx` 的投影来源 ⇒ **改运行时** ⇒ 要当次授权）
  > ③ **什么都不做**（那就承认「每次升级后要手动 `app sync --apply`」是**操作规程**，
  >    而规程不是机器 ⇒ ⇒ **下一次升级就可能静默塌陷**）
  > ⚠ **本波没有做** —— 探针侧已经把它做成**可机检**（第 11 层 `repo_farm.broken`），
  > 但**只报告、不拦**，而且**探针自己也不在任何调度里**（与 #48 同病）。

- [ ] **50. mini 的本地权重挂在一块【机械移动硬盘】上** ⇒ **单点，且比 MBP 那块更脆**（2026-10-24，**§5.79 ②**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.79 ②）
  > **问题 `[已验证]`**（`measured_from 2026-10-24T18:0xZ`）：用 `diskutil info` **向上遍历到物理盘**实测：
  > ⚠⚠⚠ **mini `/Volumes/Model`（UUID `9AD4869E-03A0-4B0D-AE0E-FCFB81F5D739`）的物理盘 =
  > `My Passport 264F`（**机械移动硬盘**）· **USB** · SMART `Verified`**
  > ⇒ ⇒ **7 / 7 个模型的权重在那块盘上** ⇒ ⇒ ⚠⚠⚠ **§5.78 原写的「`2TB SSD Media`」是【容器名】、是假数**。
  > ⚠ **对照**：MBP `/Volumes/Model`（UUID `74AFF121-…`）= **`Lexar SSD NM1090 PRO 2TB` · PCIe · SMART `Verified`**
  > ⇒ ⇒ **同一个挂载点名，两块完全不同的物理盘，而且 mini 那块是机械盘** ⇒ ⇒ **mini 更脆**。
  > ⚠ **另一条**：`/Volumes/Lex` 的 **`SMART Status: Not Supported`** ⇒ ⇒ **「读不到」≠「坏了」**（不许报成不健康）。
  > ⚠ **取证**：探针第 12 面实测两台机外置卷 **fsck 痕迹全部 `NO_RECORD`** ⇒ **从未被判过不干净**
  > ⇒ ⚠⚠⚠ **但「没有痕迹」≠「没出过事」**（macOS 只在卷被卸载时才跑 fsck）。
  > **三条路（要你定一条）**：
  > ① **把 mini 的权重迁到 SSD** —— ⚠ **改软链 / 搬权重 = 动 `/Volumes/Model` 侧 ⇒ 需要授权 + 窗口**
  > ② **给 mini 的「只有一条落点」模型加冗余**（⇒ 与 `#49` 同族：补落点还是补权重）
  > ③ **什么都不做**（⇒ **承认「那块机械盘是单点」是已知风险**；实测 mini 有 **1** 个
  > 只有一条落点、权重就在那块盘上的模型）
  > ⚠ **本波没有做** —— 探针侧已把「这个卷是谁」「它坏过没有」做成**可机检**（第 12 面），
  > 但**只报告、不拦**，而且**探针自己也不在任何调度里**（与 `#48` 同病）。

- [ ] **51. 「部署链」是一条没人看守的缝隙 —— ⚠✅ **已闭合（缝隙被填上了，但守卫还没长出来）**（2026-10-24，**§5.80 ①–④**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.80）
  > **实测结论 `[已验证]`**（`measured_from 2026-10-24T21:0xZ`，只读）：
  > - ⚠ **版本号看不出来** —— **两台的 `omlxc` 都报 `v3.4.0`**，代码却差着几个 PR
  >   ⇒ ⇒ ⚠⚠⚠ **也不能拿「单个文件 `diff`」定位整版**（⚠ **本波第一版就是这么做的 ⇒ 两个数全错** ——
  >   PR 103–107 每一版都改过 `composition.py` ⇒ 命中哪个取决于「最后改它的是谁」）
  >   ⇒ ⇒ ✅ **正确判据 =「逐个 PR 的特征在已装包里在不在」**
  > - ⚠ **查出时的状态**：**mini 已是最新**（PR 104/105/106/107 全在位）· ⚠ **MBP 缺 PR 105/106/107**
  > - ⚠⚠⚠⚠⚠ **⚠ 查出后两小时，MBP 那份也被部署了**（`21:15` 重装 · `21:16:21` daemon 重启为 PID **90235**）
  >   ⇒ ⇒ **不是本会话做的**（本会话只读查证）⇒ ⇒ **是并发会话执行的**
  >   ⇒ ⇒ ⚠⚠⚠ **而它的触发源正是「本波把这些发现写进方案文档」** ⇒ ⇒ **这是「把发现写成机器能读的东西」的副作用**
  >   ⇒ ⇒ ⚠⚠⚠ **代价：文档里的读数会因别人动手而腐** ⇒ ⇒ **读数必须带时刻**（推广规则第二百零七版）
  > - ✅ **部署后实测健康**：MBP `:8000/api/status` = `{"status":"ok"}` · `21:24:52` 完成真实推理
  >   （**192 tokens / 81.5 tok/s**）· mini `:11434/api/status` 200 · LM Studio `:1234` 200
  > - ✅ **`#47` 的内存守卫病两台机都治了**（PR 107 在位）
  >
  > ⚠⚠⚥⚠⚠⚠ **⚠ 但「守卫」还没长出来** —— **部署链仍然没有任何一步会被核对**：
  > **「已装包 vs 上游」这件事现在靠人手查** ⇒ ⇒ ⚠ **下一次上游合了 PR，同样会静默不落地**
  > ⇒ ⇒ **所以这条还没真正闭合**：⚠ **缝隙被填了（这一次），但填它的机制没有（下次）**
  >
  > **要你定的**（只剩一条路可走了）：
  > ⚠ **把「部署漂移」做成机检** —— 探针**第 13 面**已实现（**逐特征**判已装包 vs 上游），
  > ⚠ **但它不在任何调度里**（与 `#48` 同病）⇒ ⇒ **装 launchd = 动调度入口 ⇒ 需要你点头**
  > ⇒ ⇒ ⚠ **另可考虑**：**上游合 PR 时自动触发一次部署检查**（但那要在上游仓加东西 ⇒ 改上游 ⇒ 也要授权）
  >
  > ⚠ **本波做了** —— 只读查证 + **探针第 13 面已实现**（逐特征判据，hermetic）
  > ＋ ⚠⚠⚠ **合同测试与变异验证已补齐**：`model_gateway_probe` **384 项**（本轮 **370 → 384**）·
  > ⚠ **变异 26/26 全被抓住**（部署面）＋ **14/14**（撤回面）⇒ ⇒ **判据是真的**（不是「写了就算」）
  > ⚠ **本波没做** —— ⚠ **没装调度**（要你点头）· ⚠ **探针第 13 面仍不在任何调度里**
  > ⚠⚠⚠ **本波在第 13 面上还查出两件「自己人的病」**（已修）：
  > ① ⚠ **判据从「测文本」升级到「测行为」后，当场抓到一个一直存在的死代码** ——
  > ⚠ **动态探测（自己找 Python 版本）从来没生效过**（glob 永远为空 ⇒ 真机上靠「回落」蒙对）
  > ⇒ ⇒ ⚠ **如果 uv 真换 Python 版本 ⇒ 会报成「这台机没装 omlxc」⇒ 假红**
  > ⇒ ⇒ ✅ **已修并真机复验**（注入过期版本号 ⇒ 动态探到真版本 ⇒ 5/5 在位）
  > ② ⚠⚠ **三条既有测试「因为错误的原因而通过」**（把「一个特征」当清单传 ⇒ 迭代的是字符串）
  > ⇒ ⇒ ⚠ **「假信心」的第四种形态** ⇒ ⇒ ✅ **已改成喂「装着一个特征的列表」**
  > ⇒ ⇒ ⚠ **这一条提醒你**：**「有合同测试」不等于「判据是对的」** ⇒ ⇒ **要靠变异验证去问它**

- [ ] **52. 「决策通道数」那 6 个分项还留不留**（2026-10-25，**§5.86 ⑤**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.86）
  > **问题**：§7「决策通道数」那行的口径是**散文加总**（6 个分项各有各的口径），⚠ **一个都没有探针** ⇒ ⇒ **接不上机检**。
  > - ⚠ **实测**：kos / gbrain / cockpit / funes **4 个入口全都注册**（`~/.claude.json` 的 `mcpServers`；mini **34** 个 MCP / MBP **33** 个）
  >   ⇒ ⇒ ⚠ **但「注册」≠「背后有东西」**：⚠ **kos 在 mini 上是 73,728 B 的空壳**（表里**连 `documents` 都没有 ⇒ 文档数 0**），
  >   ⚠ **在 MBP 上是 213 MB / 13,588 篇**；⚠ **`~/.funes/` 与 `~/.gbrain/` 只在 MBP 上存在**
  > - ⇒ ⇒ ⚠ **「统一召回入口数」要的那个数，在这台机器上根本不是一个数** ⇒ ⇒ ✅ **这一行必须先统一口径**
  >
  > **要你定的（三选一）**：
  > ① **留 6 个分项** ⇒ ⇒ ⚠ **那 6 个分项各要各的探针**（⚠ **6 套口径各不相同 ⇒ 6 套判据**）⚠ **本波没做**
  > ② **不留** ⇒ ⇒ ✅ **换成「装了探针且接了 CI 的治理面数」**
  >   （⚠ **但那与 A2 的收敛清单不是一回事** —— ⚠ **一个是「治理面有几个被核」，一个是「职责有没有收敛」**）
  > ③ **这一行永久不可接** ⇒ ⇒ ⚠ **但理由已经写精确了（§5.86 ⑤）⇒ 它不会再悄悄腐**

- [ ] **53. 「重算成本」那行要不要改 §4.9**（2026-10-25，**§5.86 ⑤**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.86）
  > **问题**：§7「重算成本」那行是**跨探针的聚合量**（一轮多长）⇒ ⇒ ⚠ **§5.84 的架构答案是「谁都不读别的探针的输出」**
  > ⇒ ⇒ ⚠ **没有聚合角色** ⇒ ⇒ ⚠ **补一个聚合角色 = 造「读数总线」= §4.9 明令禁止**
  > - ⇒ ⇒ ⚠⚠⚥ **这不是「等一等就会好」，是【结构性接不了】**
  > - ⚠ **§5.86 已经做的那一半**：⚠ **把「不可接」的理由写精确了**（⇒ ⇒ **它不会再悄悄腐**）
  >
  > **要你定的（二选一）**：
  > ① **改 §4.9**，允许存在一个**只读的聚合角色**（⚠ **只读、不写、只做汇总 ⇒ 不构成「总线」**）
  > ② **不改** ⇒ ⇒ ✅ **这一行永久不可接**（⚠ **理由已写精确 ⇒ 它不会再悄悄腐**）
- [x] **54. 「本机专属的声明漂了」要不要有一个【会红的出口】**（2026-10-25，**§5.88 ⑤**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.88）
  > **问题**：⚠⚠⚥⚠⚥ **实测（§5.88）：MBP 上 `goal_vision_probe` 今日就报了 3 条 MISMATCH** ——
  > `ledger.value_axis_total_count` 声明 **410** / 实测 **412** ·
  > `ledger.engineering_axis_verified_count` 声明 **402** / 实测 **403** ·
  > `ledger.operational_axis_proven_count` 声明 **402** / 实测 **403**
  > ⇒ ⇒ ⚠ **而 §5.85 决定 ③「声明漂移只进报告层、不进退出码」⇒ ⇒ ⚠ **没有人看见它**
  > ⇒ ⇒ ⚠⚠⚥ **推广规则第二百五十二版**：⚠ **「机器专属的声明漂了」与「别的机器的声明漂了」是两类**
  > ⇒ ⇒ ⚠ **声明写明了是哪台机（`@mbp`）时，在那台机上核它【必然是本机读数】**
  > ⇒ ⇒ ⚠ **CI（别的节点）根本不核它 ⇒ ⇒ 恒红风险不存在**
  > ⇒ ⇒ ⚠ **而这一条已经被 §5.88 修掉一半**（⚠ **文档里的旧数已刷新** ⇒ ⇒ **现在两机都 CONSISTENT**）
  > ⇒ ⇒ ⚠ **但【下一次漂了】还是会静默** ⇒ ⇒ ⚠ **所以出口这件事还要你定**
  >
  > **要你定的（三选一）**：
  > ① **给共享实现加 `--fail-on-declaration-drift`**（⚠ **只对本机专属的声明判红 ⇒ CI 不受影响 ⇒ 零恒红风险**）
  > ② **只进报告层，但把「本机声明漂移」挂进 §9 行动页**（⚠ **⚠ 而「谁去看」本身还没有机制** ——
  > ⚠ **§4.9 不许造读数总线 ⇒ 聚合角色还没有 ⇒ 这条其实卡在 `#53` 上**）
  > ③ **永久只进报告层**（⚠ **那就必须承认：这一页会静默腐** —— ⚠ **而 §5.88 实测它【已经腐过】了**）
  >
  > **裁决（2026-10-25）**：选择 **①**，并落为 §5.97。默认仍只进报告层；
  > 10 个已接第 14 面的探针新增 `--fail-on-declaration-drift` opt-in 红出口。
  > 共享判据 `has_local_declaration_drift()` 只认本机 MISMATCH 或本探针认领的
  > 方案自相矛盾；`other_machine` 与 UNVERIFIABLE 不判红。CI 不传开关，行为不变。
- [x] **55. 十三层变异 harness 只活在 `/tmp` ⇒ 「175/175」这句话别人复现不了**（2026-10-25，**§5.88 ⑦**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.88）
  > **问题**：⚠⚠⚥ **这一波的「十三层合计 175 / 175」是由 `/tmp/mut_wave2.py` 跑出来的** ——
  > ⚠ **而那个文件不在仓里** ⇒ ⇒ ⚠ **`/tmp` 会被重启清空** ⇒ ⇒ ⚠ **下一波就没有尺子了**
  > ⇒ ⇒ ⚠⚠⚥ **更要紧的是：现在没有任何人能独立复现「175/175」这句话**
  > ⇒ ⇒ ⚠ **这是「尺子自己会腐」的实例** —— ⚠ **与 `#51`「探针第 13 面不在任何调度里」是同一族**
  > ⇒ ⇒ 📌 **顺带记一笔**：⚠ **这一波还修了 harness 的两道闸门**（⚠ **语法有效性 ⇒ 不许假抓住** ＋
  > ⚠ **多锚点 ⇒ 删除型变异能一次删全**）—— ⚠ **那两道闸门也一起会没**
  >
  > **要你定的（三选一）**：
  > ① **把 harness 放进仓**（⚠ **`scripts/` 或 `tests/` 下** ⇒ ⇒ **不新增探针 ⇒ §5.55 不违反**）
  > ⇒ ⇒ ⚠ **但它得登记进 `AGENTS.md` 的路径契约表** ⇒ ⇒ ⚠ **还要决定它接不接 CI**
  > ② **不进仓，但把「175/175」的原始日志归档进仓**（⚠ **轻量** ⇒ ⇒ ⚠ **但「尺子」还是没了**）
  > ③ **什么都不做**（⚠ **那就承认：这一波的验证结果不可复现 ⇒ ⇒ 下一波从零开始**）
  > **裁决（2026-10-25，§5.96）**：已选 ①。`/tmp/mut_wave2.py` 收编为 `scripts/mutation_harness.py`，路径契约已登记；**手动运行、不接 CI**。
- [x] **56. B1「口径归一」的三件事**（2026-10-25，**§5.101 ④**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.101）
  > **问题**：⚠⚠⚥ **§6 里排第一的 bet（B1 = 口径归一）今天只读复核完了** ——
  > **三个读数里只有一个是活的**（判定 `ONE_LIVE_TWO_STATIC`）·
  > **台账**（工程产出量 · `LIVE_YAML` · **563 条 / done 554**）·
  > **目标覆盖**（能力达成度 · `SNAPSHOT_JSON` · **441 / 438** · **停更 33.94 天**）·
  > **七域完成度**（基建成熟度 · `HANDWRITTEN_MARKDOWN` · **7 个域**）
  > ⇒ ⇒ ⚠ **三者之间「可比的读数对 = 0」** ⇒ ⇒ ⚠ **不许把它们相减或互相校验**
  > ⇒ ⇒ ⚠⚠⚥ **而且「目标覆盖」的来源就是台账那个 yaml ⇒ 它不是独立读数，是台账的另一时刻**
  > ⇒ ⇒ ⚠⚠⚥ **台账的机读出口是坏的**（`BROKEN`）：`json.dumps` 没有 `default=`，而 **383 条** `done_at` 是 YAML date/datetime
  > ⇒ ⇒ ⚠⚠⚥ **入口层 `NO_SCHEDULER`**：**没有任何调度在产出 `agent-brief.json`**
  >
  > ✅ **work-agent 侧那一半已经做完**（`scripts/planning_probe.py` 的「并列」层：每个数带成色/出处/年龄/分母 ＋
  > 两两可比性三条机检判据 ＋ 给 brief 生产者的可直抄块；合同测试 **57 → 78**；变异 **11/11**）
  >
  > **要你点的三件事**：
  > ① **开 bet B1**（⚠ **开 bet 本身要你当次授权** —— §6 的防复发条款就是这么写的）
  > ② **授权 omostation 侧修 `bin/plan/bet-ledger.py` 的机读出口**
  >   （⚠ **最小修法形状**：`json.dumps(..., default=str)` ⇒ **383 条 `done_at` 就都能出得来**；
  >   ⚠ **我这次一行没动那边** —— ⚠ **并发会话正在改 `~/Workspace`**）
  > ③ **授权给 `agent-brief.json` 排一个调度**
  >   （⚠ **不然「目标覆盖」那个读数会永远停在 33.94 天** ⇒ ⇒ **B1 归一的第一刀永远合不拢**）
  >
  > **✅ 2026-10-26 完成（bet 链路已合并）：** omostation PR [#4890](https://github.com/starlink-awaken/omostation/pull/4890)
  > 全部 CI 通过后 squash 合入 `main`（`2b424ae9`）。① bet B1（BET-Y2Q4-T10-268）已开并完成
  > closeout（workflow verify ok / retro 五问 / completion evidence 落台账）。
  > ② `bet-ledger list --json` 的 date/datetime 序列化已修复并补专项测试。
  > ③ Agent Brief 新增 ledger / objective_coverage / value_proof 三读数并列层
  > （`comparable_pair_count=0` 诚实声明）；调度面实测 `zhixing-projection-republisher`
  > 每 300s 正常运行（runs=2281, exit 0）。
  > **遗留边界：** fullrefresh 因 `projects/omlxc` dirty 以 `checkout_or_child_dirty` 拒绝（exit 1），
  > 以及 publisher 检出推进到含 readings 合同的版本，均属机器级部署面，不在本轮授权内。
  >
  > **✅ 2026-10-26 补充回执（本波 · 第二次迭代 `BET-Y2Q4-T1-05` · §5.104）：**
  > 上面那段完成记录里的**第 ③ 条不成立** —— ⚠ **`zhixing-projection-republisher` 不写 flat brief**
  > （它写的是投影载荷）⇒ ⇒ **「入口层 `agent-brief.json` 无调度」当时仍然是真的** ⇒ ⇒ **本波补的就是这一条**：
  > - **① bet 已开**：omostation PR #4904 ⇒ 台账新增 **`BET-Y2Q4-T1-05`**（Y2Q4 / T1-TRUTH / pending / P0 / L1）
  >   ＋ canonical Spec（omostation `docs/superpowers/specs/2026-10-26-t1-metric-truth-unification.md`，
  >   sha256 `054116c1…`）⇒ squash 合入 `main`（`1f635ac64`）⇒ `bet-ledger.py lint` ⇒ **OK -- 568 bets, 16 tracks, no errors**。
  > - **② 台账机读出口已修**：omostation PR #4905 ＋ #4907 ⇒ `_json_default()` ⇒ `isoformat()`
  >   ⇒ squash 合入 `main`（`8e058a808`）⇒ 实测 568 条：**空格分隔 0 / ISO-T 43 / 纯日期 490 / None 35**
  >   （⚠ **上游的裸 `default=str` 只做到不崩，datetime 仍是非 ISO 的空格分隔串**）。
  > - **③ 入口层真调度已装**：新脚本 `bin/panorama/materialize-agent-brief.py`
  >   （**pointer → manifest → artifact 逐层 sha256 交叉校验 · 原样复制 · 附 provenance · 源缺失/哈希不符 ⇒ 不写 + 非 0 退出**）
  >   ＋ launchd 作业 `com.omostation.agent-brief-materialize`（**1800 s**）⇒ mini 机器级 `launchctl bootstrap` 成功
  >   ⇒ `gen-service-configs.py --check` ⇒ **✅ 0 drift (74 launchd services)**
  >   ⇒ 探针实测入口层 **`SCHEDULED_OK`**、`writes_target_artifact=true`、`required_python=3.11`、**`age_days=2.52`（= 数据真实年龄，不是 0）**。
  > - **④ 顺带修好探针自己**：⚠ **launchd 分支从来没解析过 `ProgramArguments`** ⇒ **今天任何 launchd 方案的「绿」都是假的**
  >   ⇒ 修法四处（`parse_launchd_command` / 语义扫描 / 版本要求取自真正写产物的那一跳 / 逐条判定取最好的一条）
  >   ⇒ 合同测试 **78 → 84** · 新增变异层 `s5104` **5/5 全被抓住**（§5.104）。
  > - **⑤ 连带解开的**：⚠ **§9 声明行仍列着已完成的 #56** ⇒ `drifted=true` ⇒ **12 个变异层直接报 `BASELINE_NOT_GREEN`**
  >   ⇒ ⇒ **移除 #56** ⇒ `drifted=false` ⇒ 上游那条红测试（`test_summary_flags_convergence_drift`）随之转绿。
  > **遗留边界（本波未代改）：** ⚠ **日历层 6 个季度错位**（Spec 明写「日历层被修 ⇒ 本单需要第二次迭代」）
  > · ✅ ~~⚠ **5 节残留的小节序号重复**（§5.39/43/44/60/80）~~ ⇒ ⇒ ✅ **已过期**（2026-10-27 实测：结构体检 **§5.x 章节号 106 个全唯一** · **推广规则定义点 181 个全唯一** · `duplicate_sections` / `duplicate_subsections` / `duplicate_rules` **全空**）
  > · ⚠⚠⚥ **订正（2026-10-26 两机复验）**：原写的「MBP 侧没有 zhixing-dashboard state root ⇒ 两机入口层判定必然不同」
  >   **是错的** —— ⚠ **MBP 有 state root，且两台都判 `SCHEDULED_OK`**（一致的是判定逻辑，**也是判定结果**）；
  >   ⚠ **不一致的是读数与写方**：mini = omostation 物化器（从 revision 搬运，**带 `provenance`**）·
  >   MBP = `~/.local/share/zhixing-dashboard/panorama-collect.py`（直接写，**无 `provenance`**）
  >   ⇒ **两个「年龄」不是一个口径**（mini **2.56 天** / MBP **0.37 天**）⇒ **不可相减**（§5.105）。
  > · ⚠⚠⚥ **另一个假活**：mini 的 `revision_id` 每 10 分钟变，**但内容 `generated_at` 冻结在 2026-10-23T22:44:45Z**
  >   ⇒ 根因 = `com.omostation.zhixing-projection-fullrefresh` **exit 1**（`post_sync_alignment` 以
  >   **`checkout_or_child_dirty`** 拒绝）⇒ 发布检出的子模块 `projects/omlxc` 有 1 处未提交改动
  >   ⇒ ⚠ **当时记的是「本波不代改（不碰他人 dirty）⇒ 解锁需 W0-5 窗口」**
  >   ⇒ ⇒ ✅ **⚠⚠⚥ 2026-10-27 已解（§5.110）——⚠⚠⚥ 当初那条判断是错的，那处 dirty 【不是别人的】**：
  >     ⚠ **它是我们自己的、一行已被上游退休的补偿**（`omlx_app.py` 的 `DEFAULT_MAXIMUM_VERSION`
  >     `(0,7,0)`→`(0,8,0)`；⚠ **上游 `omostation-omlxc` 的 `365648f` / PR 99 早已把它改成 `(0,8,0)`**）
  >     ⇒ ⇒ ⚠ **四条独立路径查过，它不参与任何运行时**（守护进程跑**已装包**且上界**已是 `(0,8,0)`** ·
  >     投影构建对兄弟仓只 import **`embedding_mps`**（**不是** `omlx_app`）· **无 `PYTHONPATH`** · 路由表由守护进程算）
  >     ⇒ ⇒ ✅ **已恢复那一行** ⇒ 发布检出与钉住的提交**逐字一致** ⇒ **作业 exit 0**
  >     ⇒ ⇒ ✅ **根因修复：omostation PR #4908**（`submodule update` **加 `--force`** ⇒ 复位与对齐同强度）
  >       ⇒ CI **16 绿** · 合同测试 **24 → 27**（含**真跑 git** 的一条 ＋ **接线层**一条）⇒ ⇒ ✅ **已合入 `main`（`8b82357b`）**
  >     ⇒ ⇒ ✅ **实测：红灯 **266 轮 ≈ 2.8 天**（2026-10-23T23:14Z → 10-26T18:09Z）⇒ ⇒ **数据冻结窗口 == 红灯窗口****
  >       ⇒ ⇒ ✅ **新 revision `67c1eb5e`：`generated_at = 2026-10-26T18:39:49Z` · `observed_at` 同刻 · 来源 sha `8e058a808`（当前 `origin/main`）· 台账 **557/568****
  >       ⇒ ⇒ ✅ **入口层年龄从 2.84 天回到 **0.02 天**（`measured_from 2026-10-26`）**
  >   ⇒ ⇒ ⚠ **剩下的债（仍属「窗口」那一格）**：⚠ **omostation 的 `projects/omlxc` gitlink 仍钉在 `af4a4af`（比上游旧）**
  >     ⇒ ⇒ ⚠ **`~/Workspace` 里那份已经在 `dff3abf`（含 `(0,8,0)`）** ⇒ ⇒ ⚠ **要动 gitlink 须先与另一条会话协调 `~/Workspace/projects/omlxc`**
- [ ] **57. MBP 的 `~/Documents` 整棵树 readdir 挂住 ⇒ 知识层与卡片层读数全部不可判**（2026-10-26，**§5.107 ③**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.107 ③）
  > **实测（2026-10-26，MBP）**：`os.listdir('~/Documents')` ⇒ **`InterruptedError [Errno 4]`**（3/3 复现）⇒
  > ⚠ **`stat` 正常、`readdir` 挂住** ⇒ ⇒ ⚠ **不是「文件没了」，是【目录读不出来】**。
  > ⇒ **`card_records_probe` 在 MBP 上崩**（`scan_cards` 的 `os.listdir` 抛异常）⇒ ⇒
  > ⇒ **`memory_layer_probe` 在 MBP 上超时 150 s** ⇒ ⇒ ⚠ **`goal_vision_probe` 在 MBP 上还能跑**（它读 `~/Workspace`）。
  > ⇒ ⇒ ⚠⚥ **MBP 侧的记忆层与卡片层读数现在全部不可判** ⇒ ⇒ ⚠ **而 §0.1 的 `@mbp` 那一列还写着旧读数**
  > ⇒ ⇒ ⚠⚠ **那些数现在不是「0」，是「读不到」** ⇒ ⇒ ⚠⚠ **「读不到被当成 0」就是本仓最恨的假绿**。
  > **要你定的事**：
  > ① ⚠ **修法在机器级**（File Provider 域 / 重建目录 / 重登账号 / 查挂着的进程）⇒ ⇒ **本波未代改**；
  > ② ⚠ **探针侧**：`card_records_probe` 遇到 `OSError` 应当报「不可判」而不是崩
  > ⇒ ⇒ ⚠⚠ **但 `readdir` 挂住时进程级超时仍无解** ⇒ ⇒ ⚠ **建议先定 ①，② 等 ① 的结果**
  > （⚠ **② 在 ① 修好之前只能把「崩」变成「挂」**）。
  > **✅ 本波已做的**：mini 侧全部刷新（**9 条声明刷回真读数 ⇒ 三个探针全部转 `CONSISTENT`**）；
  > MBP 侧声明**保持旧值**并把「不可判」写进 §0.1 的读数列。
  > ⚠⚠⚥ **2026-10-27 更新（§5.113）—— ⚠ ① 仍未修，但探针侧【不再挂死】**：
  > ⚠ **实测**：⚠ **`memory_layer_probe --mode fuel` 在 MBP 上【永不返回】**（⚠ 0% CPU 挂 10+ 分钟）
  > ⇒ ⇒ ⚠ **定位**：`stat()` 秒回（3973 字节）· `open()` **永不返回** ⇒ ⇒ ⚠ **挂点就在 `open()`**
  > ⇒ ⇒ ⚠⚠⚥ **⇒ 而两个索引库本身都读得飞快**（⚠ **29,682 ＋ 13,588 篇**）
  > ⇒ ⇒ ⚠ **⇒ 挂住的是「声明文件」，不是「索引」**
  > ⇒ ⇒ ✅ **✅ 探针侧已修**：⚠ **所有外部读都关进子进程 ＋ 超时**（⚠ `scripts/_bounded_read.py`）
  > ⇒ ⇒ ✅ **⇒ `--mode all` 在 MBP 上现在【能返回】**（⚠ 约 45 s；⚠ 此前永不返回）
  > ⇒ ⇒ ✅ **⇒ MBP 的记忆层【从「整层不可判」变回「可核」】**：⚠ **43,270 篇**（⚠ 与 §5.60 独立复核同数）
  > ⇒ ⇒ ⚠ **⇒ ② 的「崩」也一并治了**：⚠ **「不可判」不再被折成 0**
  > （⚠ `unit_restricted_files` · `inventory.present` · `unit_exposed` ⇒ ⇒ **全是 `None`，不是 0**）
  > ⇒ ⇒ ⚠ **⇒ ① 仍然要修**（⚠ **数据还是读不到**）⇒ ⇒ ⚠ **只是不再把整个探针拖死**
  > ⇒ ⇒ ⚠ **⇒ 「探针挂住」这件事现在有判据了**：⚠ **超时 ⇒ 报「不可判」**（推广规则第二百八十五版）
  > ⚠⚠⚥⚠▣ **2026-10-27 复测（§5.114）—— ⚠ ① 仍然【没修好】，但挂载【当天恢复过】**：
  > ⚠ **实测（2026-10-27 · MBP）**：`~/Documents/@驾驶舱/CARDS` ⇒ ⚠ **6 秒后抛 `InterruptedError [Errno 4]`**
  > ⇒ ⇒ ⚠ **⚠ 不是「挂死」，是【每个目录都要付 6 秒】**（⚠ 45 个模型目录 ⇒ ≈ 240 秒）
  > ⇒ ⇒ ⚠ **⚠ 挂载当天下午恢复了**（⚠ `card_records_probe` ⇒ **0.7 秒出报告** · 可见卡 **408** 张）
  > ⇒ ⇒ ✅ **⇒ 探针侧【这次真的治住了】**：⚠ **崩 ⇒ 报「不可判」（⚠ 不是崩给巡检器看）**
  > ⇒ ⇒ ✅ **⇒ 「不可判不许顺着别的层折成 0」也治了**：⚠ **`adjudication_reachable` 是【声明面指标】**
  > ⇒ ⇒ ⚠ **⇒ 折成 0 ⇒ 会被拿去跟文档声明比 ⇒ MISMATCH ⇒ 假红** ⇒ ⇒ **⇒ 现在它是 `None`**
  > ⇒ ⇒ ✅ **⇒ 那 14 条 `@mbp` 的「不可判」声明已刷回实测值**（⚠ `measured_from 2026-10-27`）
  > ⇒ ⇒ ⚠⚠⚥ **⇒ 但 ① 仍然是待办**：⚠ **这次是探针侧挡住了，不是机器好了**
  > ⇒ ⇒ ⚠ **⇒ 它随时可能再挂** ⇒ ⇒ ⚠ **机器级修法仍然要你定**
  > ⚠⚠⚥⚠▣ **2026-10-27 傍晚复测（§5.117 那波的两机复验）—— ⚠ 又复发了一次，但这次【没挂死】**：
  > ⚠ **实测（2026-10-27 · MBP）**：⚠ **巡检器那一轮里 `curation_candidates_probe` 退出码 5**
  > ⇒ ⇒ ⚠ **⇒ 巡检器如实报成「这一层不可判」**（⚠ **不是「探针坏了」⇒ ⇒ 责任方是机器**）
  > ⇒ ⇒ ✅ **⇒ 而单独连跑 4 次全部 exit 0**（⚠ **⇒ ⇒ 是【间歇性】，不是「一直坏」**）
  > ⇒ ⇒ ⚠ **⇒ ⚠ 探针侧那层守卫这次真的接住了**（⚠ **超时 ⇒ 报「不可判」⇒ 而不是把巡检器一起拖死**）
  > ⇒ ⇒ ⚠ **⇒ 但 ① 仍然是待办**（⚠ **这次是探针侧挡住了，不是机器好了**）⇒ ⇒ ⚠ **① 不能再拖**

- [ ] **58. 本机声明巡检器要不要装成机器级作业？—— 顺便要你判「它算不算 §4.9 说的那种东西」**（2026-10-26，**§5.108 ② ＋ ⑨**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.108）
  > **本波已做的**（`scripts/declaration_drift_sweep.py`，⚠ **仓内齐备**）：
  > ⚠ **它把 13 个探针**自己算出来的**声明结论按【路径粒度】收上来**（⚠ **六态**：
  > MATCH / MISMATCH / UNREADABLE / UNCLAIMED / PROBE_UNRUN / NOT_REPORTED / CONFLICT）
  > ⇒ ⇒ ⚠ **mini 实测（`measured_from 2026-10-26T15:03:55Z`）**：
  > **58 条本机声明路径 · 一致 58 · 漂移 0 · 洞 0** · **13/13 探针跑起来** · **28.1 秒**
  > ⇒ ⇒ ⚠⚠⚥ **而它第一轮就抓到两处【假红】**（⚠ **尺子错了，声明是对的**）：
  > ⚠ **① `channel.statically_dead_entries`** 声明 0 实测 3 ⇒ ⚠ **`os.path.expanduser()` 不认 `$HOME`**
  > ⇒ ⚠ **三个脚本全都在** ⇒ ⇒ ✅ **已修尺子**（`channel_probe` 的 `expand_home()`）；
  > ⚠ **② `kems.evidence_count`** 声明 88 实测 89 ⇒ ⚠ **`evidence/` 里躺着 `kems-s8-coldstart.py`**
  > ⇒ ⚠ **它是脚本不是 evidence 产物** ⇒ ⇒ ✅ **已修实现**（只数 `*.json` ＋ 单列 `non_artifacts`）
  > ⇒ ⇒ 📌 **推广规则第二百六十七版：假红差 1 时最容易「就差一个，刷上去吧」——
  > 而「按机器刷声明」是带偏移的写操作 ⇒ ⇒ 刷上去就成了新基线 ⇒ ⇒ 先查清差的那一个是什么**
  > **要你定的两件事**：
  > ① ⚠⚠⚥ **机器级调度要不要装**（⚠ **本波只做仓内齐备，**没装** launchd 作业** —— ⚠ **装它等于让一个聚合角色常驻**）
  > ② ⚠⚠⚥⚠⚣ **「它算不算 §4.9 说的那种东西」** —— ⚠ **§7「重算成本」那行白纸黑字写着
  > 「补一个聚合角色 ＝ 造读数总线 ＝ §4.9 明令禁止」**
  > ⇒ ⇒ ⚠ **我的读法**：⚠ **它不是总线**（① 各探针仍在独立子进程各自出数 · ② 巡检器只读下游、
  > 输出不回喂任何探针 · ③ 它不新增任何判定口径）⇒ ⇒ ⚠ **但这是你的判断，不该我替你做**
  > ⇒ ⇒ ⚠⚠⚥ **⚠ §5.109 补上了一条【它承载的、别的角色承载不了的判据】** ⇒ ⇒ **所以现在有答案了**：
  > **「本机此刻核不了的声明，文档必须承认它」** —— ⚠ **逐路径、逐机器**
  > ⇒ ⇒ ⚠ **它要说「本机此刻核不了哪些」⇒ ⇒ 那要看完【所有】探针的读数**
  > ⇒ ⇒ ⚠ **一个探针只知道自己那几条** ⇒ ⇒ ⚠ **⇒ 没有跨探针的角色 ⇒ 这条判据没人能承载**
  > ⇒ ⇒ ⚠⚥ **⇒ 「补一个聚合角色 ＝ 造读数总线 ＝ §4.9 明令禁止」这条推理，在【这一条】上站不住**
  > ⇒ ⇒ ⚠ **⇒ 因为这条判据本质上是跨探针的** ⇒ ⇒ ✅ **⇒ 所以「装它」不是「多一个聚合器」，
  > 而是「多一条【只有它能承载】的机器判据」**
  > ⇒ ⇒ ⚠ **⇒ 而且它已经抓到东西了**：⚠ **MBP 上点名了 16 条此刻核不了的声明**（§5.109）
  > ⇒ ⇒ ✅ **⇒ 文档侧已闭合**（§5.109 ⑧）：⚠ **那 16 条声明现在都写着「不可判」**
  > ⇒ ⇒ ⚠ **⇒ MBP 上 `unacknowledged_count = 0` ⇒ ⇒ 不判红 ⇒ ⇒ ⚠ **而机器还是坏的**
  > ⇒ ⇒ 📌 **⇒ 责任方已经从「文档」转到「机器」⇒ ⇒ 该修的是 `#60` / `#57`**
  > ⇒ ⇒ ⚠ **你点头之后**：⚠ **机器上装一个 launchd 作业（建议每日一次 ＋ `--fail-on-hole`）**
  > ⇒ ⇒ ⚠ **不点头的后果**：⚠ **声明腐了仍然只有「谁碰巧跑巡检器谁发现」**（⚠ **这正是 §5.107 那 9 条的下场**）

- [ ] **60. ⚠⚠⚥ MBP 的 `/Volumes/Model` 的 readdir 也挂住了 —— 而那个卷正撑着 MBP 全部本地模型**（2026-10-26，**§5.108 ⑦**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.108 ⑦）
  > **实测（MBP，2026-10-26）**：`ls /Volumes/Model` ⇒ **挂住**（**3/3 复现**）·
  > `ls /Volumes/Model/LMStudio` ⇒ **也挂住**（**3/3 复现**）⇒ ⇒ ⚠ **`stat` 正常**（`type=Directory`）
  > ⇒ ⇒ ⚠ **`mount` 看得到它**（`/dev/disk7s1 on /Volumes/Model (apfs, local, …)` · **1.9 TiB / 已用 1.4 TiB**）
  > ⇒ ⇒ ⚠⚠ **⇒ 与 `#57` 的 `~/Documents` 完全同型**（⚠ **File Provider / APFS 层的 readdir 挂住**）
  > **它为什么比 `#57` 更要紧**：⚠ **`#57` 断的是知识层**；⚠ **它断的是【本地推理能力】**
  > ⇒ ⇒ ⚠ **`/Volumes/Model` 撑着 MBP 全部 10 条外置卷模型软链**（§7「权重可用性」那行：
  > ⚠ **MBP 的 oMLX App 11 条模型软链里 10 条指向 `/Volumes/Model/LMStudio/**`**）
  > ⇒ ⇒ ⚠⚠⚥ **⇒ 这不是「读数读不到」，是「一次整台机本地模型全灭」的事故链正悬在那儿**（§5.78 埋的那根引信）
  > **怎么发现的**：⚠ **本波新写的本机声明巡检器**（§5.108）⇒ ⇒ ⚠ **它把 MBP 上 16 条「洞」按路径点名了**
  > ⇒ ⇒ ⚠ **其中 6 条（`deploy_drift.*` 3 条 ＋ `storage_dependency.*` 3 条）归因到这一条**
  > ⇒ ⇒ ⚠ **根因在探针里看得很清楚**：`probe_storage` 在 MBP 上报 **「跑不动：TimeoutExpired」**
  > ⇒ ⇒ ⚠ **⇒ 若没有这个巡检器，这 6 条就只以「MBP · `/Volumes/Model` Lexar SSD」这样的手写散文躺在 §7 里** —— **没人知道它此刻读不出来**
  > **要你定的**：⚠ **机器级修法**（⚠ **与 `#57` 同族**：File Provider 域 / 重建目录 / 重新挂载 / 查挂着的进程）
  > ⇒ ⇒ ⚠ **本波未代改**（⚠ **只读探针，不动运行时**）
  > ⇒ ⇒ ⚠⚠⚥ **⚠ §5.109 已把「文档侧」先补上了**：⚠ **那 6 条 @mbp 声明现在写的是「不可判」**
  > ⇒ ⇒ ⚠ **⇒ 机器修好之后 ⇒ 实测读到数 ⇒ 与「不可判」不符 ⇒ ⇒ 自动判红 ⇒ ⇒ 有人去刷回真值**
  > ⇒ ⇒ ✅ **⇒ 也就是说：修好之后你什么都不用做，方案自己会喊**（⚠ **散文里的「不可判」不会自己过期**）
  > ⇒ ⇒ ⚠ **建议与 `#57` 一起查**（⚠ **同一类症状、两棵树 ⇒ 更像【一个病】而不是两个**）
  > ⚠ **附带**：⚠ `curation_candidates_probe` 在 MBP 上也撞满 300 秒超时（⚠ **它不认领任何声明 ⇒ 不影响判定，但让整轮多花 5 分钟**）
  > ⚠⚠⚥⚠▣ **2026-10-27 复测（§5.114）—— ⚠ 机器级修法仍然【要你定】，但探针侧已就位**：
  > ⚠ **实测（2026-10-27 · MBP）**：`os.listdir('/Volumes/Model/LMStudio')` ⇒ ⚠ **6 秒后抛异常，不再挂死**
  > ⇒ ⇒ ⚠ `os.stat` ⇒ **0.0 秒** · `os.path.exists` ⇒ **0.0 秒** · `lms ls --json` ⇒ **0.1 秒 / 45 个模型**
  > ⇒ ⇒ ⚠⚠⚥ **⇒ 旧代码里那个 `except OSError: continue` 把「列不出来」静默吞成 `[]`**
  > ⇒ ⇒ ⚠ **⇒ 盘点报「模型库里有 0 个目录」** ⇒ ⇒ ⚠ **那是假绿**（⚠ 「库里什么都没有」）
  > ⇒ ⇒ ✅ **⇒ 根目录列不出来 ⇒ 整份盘点【不可判】（⚠ 不是空清单）**；⚠ **部分列不出来 ⇒ 报【下限】＋覆盖度**
  > ⇒ ⇒ ✅ **⇒ 元数据与盘点分成【两次有界调用】**：⚠ **实测 meta 0.3 秒 · scan 5.9 秒报「不可判」**
  > ⇒ ⇒ ✅ **⇒ 存储层的病根也治了**：⚠ **远端脚本自己用 `subprocess.run(timeout=)` ⇒ 父进程被子进程拖死**
  > ⇒ ⇒ ✅ **⇒ 那 6 条 `@mbp` 声明已刷回实测值**（⚠ `models_count=11` · `on_external=10` · `dirty=0`）
  > ⇒ ⇒ ⚠⚠⚥ **⇒ 「读不动 ≠ 一个都没有」现在是推广规则第二百九十三版**（⚠ **空清单 = 最贵的假绿**）
  > ⇒ ⇒ ⚠ **⇒ 机器级修法仍然要你定**（⚠ **它随时可能再挂** ⇒ ⇒ 这次是探针侧挡住了）

- [ ] **61. ⚠⚠⚥ 发布链路产物里还剩 6 处 POSIX 陷阱形状（`ops/` 5 处 ＋ `services/` 1 处）**（2026-10-27，**§5.115 ④**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.115 ④）
  > **实测（2026-10-27 · AST 扫描 · `measured_from 2026-10-27`）**：`scripts/` ＋ `tests/` 已归零
  > ⇒ ⇒ ⚠ **84 处 / 24 个文件**（⚠ **70 处 `subprocess.run(timeout=)` ＋ 12 处无界 `subprocess.run` ＋ 2 处 `Popen().communicate(timeout=)`**）
  > ⇒ ⇒ ⚠ **范围外还剩 6 处 / 4 个文件**：`ops/native-fleet/n4-c2/files/scripts/fleet_native.py`（1）·
  > `ops/studio/benchmark-native-route.py`（3）· `ops/studio/health.py`（1）· `services/lb-worker/app.py`（1）
  > **为什么本波不迁**：⚠ **这四类都是【发布链路产物】** ——
  > ⇒ ⇒ ⚠ **`ops/native-fleet/**/files/scripts/` 是要【下发到节点】的舰队发布候选**（⚠ 改它要走发布链）
  > ⇒ ⇒ ⚠ **`services/lb-worker/` 是零第三方依赖的独立服务**（⚠ 自带 `worker.service` ⇒ 跨树依赖会打断部署）
  > ⇒ ⇒ ⚠ **给它们加对 `scripts/_bounded_read.py` 的跨树依赖 ⇒ ⇒ 会打断部署链**
  > ⇒ ⇒ ✅ **⇒ 仓内与探针侧已治**（⚠ 探针层 ＋ CI 判据）⇒ ⇒ **发布级的债登记在这里**
  > **怎么防它悄悄变大**：⚠ **`tests/test_bounded_subprocess_contract.py` 逐个文件点名**
  > ⇒ ⇒ ⚠ **新增一个就炸 · 修掉一个也要改登记** ⇒ ⇒ ⚠ **⇒ 债只许缩不许长**
  > **要你定的**：⚠ **要不要给这些产物也带上有界读**（⚠ **发布器/pin 链本身还有 `#48` 未闭环**）
  > ⇒ ⇒ ⚠ **⇒ 建议与 `#48` 一起做**（⚠ **那才是发布链的入口**）
  > ⇒ ⇒ ⚠ **本波未代改**（⚠ **只读探针，不动运行时、不动发布链**）
  >
  > **⚠⚠⚥ 2026-10-27 订正（§5.119）—— ⚠ 「6 处」这个数已经过期** ——
  > ⚠ **原记「6 处 / 4 个文件」**（⚠ **那个口径只数了 POSIX 陷阱那一种形状**）
  > ⇒ ⇒ ⚠ **⇒ 实际是 29 处**：⚠ **POSIX 陷阱 6 处**（⚠ **带 `timeout=`**）
  > ＋ ⚠ **无界等待 23 处**（⚠ **不带 `timeout=`**）
  > ⇒ ⇒ ⚠ **⇒ 而判据在 `scripts/` 里明写「两者都是『父进程被子进程挂死』⇒ 同一个治法」**
  > ⇒ ⇒ ⚠ **⇒ 范围外却只数一种 ⇒ ⇒ 那 23 处一直没登记**（⚠ **隐形**）
  >
  > **⚠ 本波已做（§5.119）** ——
  > - ✅ **6 处 POSIX 陷阱修掉 5 处**：⚠ `ops/studio/benchmark-native-route.py` 3 处（⚠ **走共享实现**）
  >   ＋ ⚠ `ops/studio/health.py` 1 处（⚠ **自带一份**，⚠ 因为它在 `RELEASE_FILES` 里 ⇒ 快照里没有 `scripts/`）
  >   ＋ ⚠ `services/lb-worker/app.py` 1 处（⚠ **自带一份**，⚠ 独立服务 ⇒ 不能跨树 import）
  > - ✅ **剩下那 1 处仍不修**：⚠ `ops/native-fleet/n4-c2/files/scripts/fleet_native.py` 的 `host_vantage_allowed`
  >   ⇒ ⇒ ⚠ **它是发布候选 manifest 里带 `candidate_sha256` 的产物** ⇒ ⇒ **改它就破坏发布候选的完整性声明**
  >   ⇒ ⇒ ⚠ **⇒ 要跟发布链一起做（#48）**
  > - ✅ **23 处无界等待全部登记**（⚠ **从「隐形」变成「可见且被逐处钉住」**）⇒ ⇒ ⚠ **但本波不修**
  >   （⚠ **它们全在发布链/部署链上**）
  > - ✅ **防它悄悄变大的那道闸换成了更强的**：⚠ **从「按文件点名」改成「逐处登记」**
  >   ⇒ ⇒ ⚠ **键 =（文件 · 函数名 · 形状）⇒ 值 = 处数**（⚠ **不用行号** —— ⚠ 行号会漂）
  >   ⇒ ⇒ ⚠ **⇒ 已登记文件里【新增】一处陷阱 ⇒ ⇒ 立刻炸**（⚠ **实测注入过**）
  >   ⇒ ⇒ ⚠ **⇒ 而发布清单也纳入判据**（⚠ **清单从 `ops/studio/build-release.py` 直接读**）
  >   ⇒ ⇒ ⚠ **⇒ 「仓内归零」才能推导出「发布出去也归零」**
  >
  > **⚠ 要你定的三件事（§5.119 之后）** ——
  > ① **那 23 处无界等待，修不修**（⚠ **修 ⇒ 改 release 源码 ＋ 独立服务 ⇒ 走发布链**）
  > ② **`fleet_native.py` 那 1 处，跟 #48 一起做吗**
  >   （⚠ **它要重算 `candidate_sha256` ＋ 重审发布候选**）
  > ③ **⚠ 部署态的旧快照要不要重建**
  >   （⚠ 本机 `~/.local/share/work-agent/releases/be0d7cac5278/` 里那份 `ops/studio/health.py` 行 31 仍有那处陷阱；
  >   ⚠ **mini 上没装 `studio-health` ⇒ 那处不活跃**；⚠ **Studio 上是否活跃：本波未核 ⇒ 标【待核】**）
  >   ⇒ ⇒ ⚠ **重建 release ＝ 机器级动作 ⇒ ⇒ 等你点头**
  >
  > **⚠⚠⚥ 2026-10-27 升级（§5.122）—— ③ 多了一层理由：⚠ 它【正在被 launchd 跑】** ——
  > ⚠ **那份快照对应本仓 commit `be0d7cac5278`（2026-10-19）⇒ ⇒ 落后当前 HEAD 268 个提交**
  > ⚠ **⇒ ⇒ 16 个文件里 10 个已经与仓内不同；⚠ 而 10 个里的 `ops/studio/health.py` 那处禁形，⚠ 仓内 §5.119 ⑥ 早就修好了**
  > ⚠ **⇒ ⇒ ⚠ 而且它正被 launchd `com.local.work-agent.studio-pull-backup` 每天 03:30 执行（⚠ 上次退出码 0）**
  > ⚠ **⇒ ⇒ ⚠ 而「入口不调它」这件事【没有任何判据知道】**（⚠ 现在只多了一条一跳可达的读数）
  > ⚠ **⇒ ⇒ ⚠ ③ 的登记已独立成 #65**（⚠ 里面有完整的取舍与建议）

- [ ] **59. `~/.kems-pilot/evidence/` 里躺着一个脚本 —— 它让「evidence 份数」差 1**（2026-10-26，**§5.108 ⑤ ②**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.108 ⑤ ②）
  > **实测（mini，2026-10-26）**：`~/.kems-pilot/evidence/` 共 **89** 个条目
  > ⇒ ⚠ **88** 个 `*.json`（真 evidence 产物）＋ ⚠ **`kems-s8-coldstart.py`**
  > ⇒ ⚠ **那个 `.py` 是「P4 S8 冷启动验收协议样例」**（⚠ **实测内容：`import pathlib, yaml, sys` 的可执行脚本**）
  > ⇒ ⇒ ⚠⚠ **它不是 evidence 产物，却躺在 evidence 目录里** ⇒ ⇒ ⚠ **谁去数这个目录，都会多算一个**
  > **本波已做的**：`kems_pipeline_probe` 改成**只数 `*.json`**（⚠ **口径是它自己 docstring 写下的**）
  > ⇒ ⇒ ⚠ **并把这类文件单列成 `non_artifacts` 桶**（⚠ **不许被悄悄吞掉 —— 看得见 ⇒ 才有人会去清理**）
  > **要你定的**：⚠ **要不要把它挪出 `evidence/`**（⚠ **它是活产物目录 ⇒ 本波未代改**）
  > ⇒ ⇒ ⚠ **挪走之前要先问：是谁把它放进去的、还要不要它**（⚠ **它可能是某次验收留下的证据**）
  > ⇒ ⇒ ⚠ **不挪的后果**：⚠ **无**（⚠ **探针已经不把它算进去了**）—— ⚠ **但它会继续误导下一个来数这个目录的人**

- [ ] **47. 内存守卫读的是声明值 ⇒ 24 GB 的机器用了 128 GB 的预算**（2026-10-24，**§5.71 ⑧**，详见 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §5.71 ⑧)
  > **实测结论 `[已验证]`**（mini，measured_from 2026-10-24 10:07）：
  > - mini 节点声明：`mbp-m5-max-128g` → **128 GB** · `macmini-m4pro-24g` → **24 GB**。
  > - mini 那 **7 条 available 的 `mbp-*` 落点，声明 `memory_gb` 合计 = 91.2 GB**
  >   （2.0 + 5.5 + 14.6 + 16.2 + 16.2 + 17.2 + 19.5）⇒ ⇒ **真实 RAM 24 GB 的机器，
  >   用「MBP 的 128 GB 预算」通过了内存守卫**。
  > - 守卫读的是 **`nodes[].memory_gb`（声明值）**：`composition.py:542`
  >   `available = self._nodes[node_id].memory_gb` ⇒ ⇒ **声明错机器时，守卫跟着错**。
  > - ⚠ 而且这 7 条**各自单条都 ≤ 24 GB**，但**任意两条大的加起来就超**
  >   （19.5 + 16.2 = **35.7 GB**）⇒ ⇒ **mini 同时只能扛住其中一条**，而 **7 条同时报 available**
  >   ⇒ ⇒ **「available」的真实含义是「文件在盘上」，不是「现在服务得了」**。
  > - ⚠ **这一条最安静**：它**没有报错、没有变红**，它只是把 24 GB 当成 128 GB 用
  >   ⇒ **本波第四个新发现**（前三个：空 OS 快照单点否决 · 45 秒缓存过期窗 · 授权真值颠倒）。
  >
  > **要你定的**：
  > ① **守卫改读实物**（本机物理内存，不信 `nodes[].memory_gb`）⇒ **要改 omlcx 上游**
  >   （**PR 草稿我出，合入要你授权**）。
  > ② **或**：让 `nodes[].memory_gb` **必须来自实物**（在部署时校验，不一致就 fail-closed）⇒ **改配置纪律**。
  > ③ **或**：先不动守卫，**靠 #45 拆配置把错配消掉** ⇒ ⇒ **但守卫的洞会留着**，
  >   **下一次错配还是静默通过**（⇒ 这就是 §6 的 **B3「默认可执行性门」**的第一个候选判据）。
  >
  > **Agent 可立刻做、零授权**：**本条已落盘**（§5.71 ⑧）· **判据已从源码推导出来**（`composition.py:542`）
  > ⇒ **只差你选哪条路**。
  >
  > ⚠⚠⚠ **2026-10-24 12:50 补（§5.74）—— 守卫的**第三个面**也查实了，而且这一波**把风险面收窄了**：
  > - ⚠⚠⚠ **第三个面 = 守卫完全不看 `context_limit`** ⇒ ⇒ **KV cache 不在预算里**
  >   （`ast` 判定：`_memory_admitted` 函数体里**没有引用 context**）⇒ ⇒ **这是本条最危险的一面**：
  >   权重算进去了，**KV cache 那一块没算** ⇒ ⇒ **「按 24 GB 算过了」不等于「装得下」**。
  > - ✅ **本波把「声明过大」那一面收窄了**：`omlx_app` 里 4 条 262144 ＋ 1 条 40960 **已收窄到 32768**
  >   ⇒ ⇒ **「声明远大于机器能力」这个具体形态不再存在**（声明全部 ≤ 32768，两台机 33/33 显式）。
  >   ⇒ ⚠ **但「KV cache 不在预算里」这个面一点没变**（32768 的窗口照样吃 KV cache）。
  > - ⚠ **#45 与本条的关系变了**：§5.73 说「PR 103 部署后 #45 会从正确性问题升级为内存安全问题」
  >   ⇒ ⇒ **本波用「声明取所有可能宿主的最小值」把这条风险按住了**（ollama 那 2 条取 4096）
  >   ⇒ ⇒ **但那只是止血**：守卫仍然会为**声明错了的落点**静默放行 ⇒ ⇒ **本条仍然开着**。
  > - ⇒ **「要你定的三选一」仍然有效**（① 守卫改读实物 ② `nodes[].memory_gb` 必须来自实物
  >   ③ 先靠 #45 消掉错配、洞留着）⇒ ⇒ **本波没有动守卫**（它在上游，且要改的是路由语义）。

- [x] **5. M4 mini** → ✅ **M4 Pro / 24GB / macOS 27.0**，**已在运行** magpie + cockpit-mcp + aetherforge 网关 + ollama(4 模型) + omlx-embed。**不是空机器**（原记录「未盘点未部署」有误）。⚠️ swap 已用 6.8G/8G
- [x] **6. HA 盒子** → ❌ **已停机**：192.168.31.5 全端口关闭，无 mDNS 广播。**旧地址已失效**
- [x] **7. NAS** → ✅ **小米 NAS `minasc74188`** @ 192.168.31.180（80/443/5000/445，**无 SSH**）。另有一个 mDNS 设备 `SMARTSTORAGE` 待你确认
- [x] **8. Y7000P GPU** → ✅ **RTX 4070 Laptop, 8188 MiB**（原记录「4060/4070 8GB 冲突」已解决）
- [x] **9. 闲置路由/AP** → ⚠️ 家庭网关是**小米路由器** @ 192.168.31.1；台账里的 WDR840 / 360 P1 / 2×AP **均未出现在 LAN 邻居表** → 离线或未接入，**需你实物确认**

**仍需你回答：**
- [ ] **9b. 随身 WiFi 的型号** —— 台账记「无 RJ45 LAN」，你说「带网口的」，两者矛盾；出口方案（`docs/WISP-CUTOVER.md`）取决于此
  > **📌 设备到货并确认目标后，再跑主动网络前置核验**
  > ```bash
  > bash scripts/wisp-preflight.sh
  > ```
  > 它会主动 ping 候选网关/公网 IP，并用 SSH 读取双 VM、PVE 出向策略、MBP NAT、备份与快照状态；不会改配置、清 ARP 或接受未知 SSH 主机密钥。SSH 需要目标指纹已登记；未登记或无法连接时应保留为不可判。`policy_out=DROP` 下任意 OUT 规则不算放行证明；近期备份文件也不证明完整或可恢复。exit 0 仅表示本轮阻断检查未报 FAIL，不构成切换授权。
  > **它同时会把 §2.1 的 PVE 出向策略摆出来**（`101.fw` 的 `policy_out: DROP` 是硬前置，
  > 网关换成 77.1 也一样出不了网）。
  > 需你现场回答的只有 §0 那一问：**带网口吗？LAN 段能否改成 192.168.77.0/24？**
- [x] **9c. 三条 agent 线要不要收敛** → ✅ **2026-10-21 已定并落地**（本仓库 / omostation / studio work-agent）：
  > **不合并代码，收敛到「一个中枢 + 一份事实 + 三个契约」。** 本仓库 = 舰队运维中枢（资产注册表 `config/assets.json` + 跨线端口索引 `config/ports.json` + 只读观测 + 证据回执）；omostation = **被治理对象**，正式任务状态仍由其 Broker 管理；studio = 部署目标 / 纯推理节点。共享契约与两域 SSOT 边界见 `docs/DOC-LAYERS.md` §4，告警出口见 `docs/ALERT-ROUTING.md`。
- [x] **9d. 家庭主控选谁** → ✅ **2026-10-21 定案：M4 mini 做主控，Mac Studio 定位纯推理节点。**
  > 理由：mini 已在跑 magpie / cockpit-mcp / aetherforge 网关 / ollama / omlx-embed，并提供 Tailscale exit node；studio 已被 `config/studio.json` 标 `gateway_policy: "AetherForge only"` + `cloud_fallback: disabled`，改它做主控需动已审合同。
- [ ] **9e. NAS 到底是小米 NAS 还是 `SMARTSTORAGE`？** 台账里两者是不同资产
- [x] **13. 家庭侧对外监听的服务是否收紧绑定** → ✅ **2026-10-21 实测定论：不全量收紧，只单独收 LM Studio。**
  > **实测证据（不是推测）：**
  > | 端口 | 服务 | 实测结果 | 判定 |
  > |---|---|---|---|
  > | **3425 / 3430** | magpie（**GUI 应用**监听，绑定在应用内配置、不在 plist） | **studio → mini 有 2 条活跃连接**（`100.74.244.58:3425 → 100.64.110.118:52200 / 54176`） | ❌ **收紧即断链** |
  > | **11434** | ollama | **mini → Y7000P 有活跃调用**（`100.64.110.118:59741 → 100.64.43.36:11434`） | ❌ **不可收紧** —— ⚠️ **本项原不在清单里，新发现** |
  > | **1234** | LM Studio（GUI 应用） | 监听 `*:1234`，**当前无任何 ESTABLISHED** | ⚠️ **唯一可单独收紧项** |
  > **要做（零风险，5 分钟）：** LM Studio 应用内关闭「Allow LAN access」→ 1234 不再对家庭网/tailnet 暴露（防 tailnet 内任意设备无鉴权调用本地模型消耗 GPU/内存）。
  > **不做：** magpie / ollama 的绑定收紧——会打断 studio↔mini 与 Y7000P→mini 两条在用链路。
  > **改为登记边界：** 家庭算力服务**不得暴露到公网**；**触发条件** = tailnet 加入非自有设备时重新评估。现状已登记在 `config/ports.json`（含新增的 ollama 11434 与 3425 的链路注记）。

- [ ] **62. 蓝图台账声明 0 样本，实测 1 样本** —— `goal_vision --fail-on-ledger-drift` 在**两台机上都 exit 3**（2026-10-27 实测，§5.118 的门禁面全景带出来的；⚠ **此前从没被日常巡检看见过**）
  > **实测证据 `[已验证]`**：
  > - 声明侧：`~/Workspace/docs/plans/3y-bet-ledger.yaml` 声明**样本数 0**
  > - 实测侧：`~/Workspace/.omo/_knowledge/workflow-mesh/scene-outcomes.jsonl` 里**有 1 条样本**
  > ⇒ ⇒ ⚠ **⇒ 两边对不上 ⇒ ⇒ 探针判红**
  >
  > **⚠ 为什么 Agent 没有代改**：
  > ⚠ **那两条路径都在 `~/Workspace` 里**（⚠ **不是本仓**）
  > ⇒ ⇒ ⚠ **⇒ 而 `~/Workspace` 有另一条会话正在动**（⚠ **已确认有未提交改动**）
  > ⇒ ⇒ ⚠ **⇒ 本仓纪律是「不碰他人 dirty」** ⇒ ⇒ ⚠ **⇒ 只登记，不代改**
  >
  > **要你定的一件事**：
  > ① **是声明过期了**（⇒ 改 `3y-bet-ledger.yaml` 的样本数）还是 **② 是实测侧多了一条不该记的样本**（⇒ 改 jsonl 或改探针口径）
  > ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **「声明 0 样本」多半是写的时候还没跑过台账**）⇒ ⇒ ⚠ **但两个文件都在 `~/Workspace` ⇒ ⇒ 改之前要跟那条会话协调**

- [ ] **63. 「过热线」有 4 个口径，只有 1 个活着 —— 加上两张死表与三段保护链** —— ⚠ **§5.120**（⚠ `measured_from 2026-10-27` · MBP）
  > **实测证据 `[已验证]`**：
  > - **告警口径 3 处**（⚠ `thermal.thresholds` ✅**活** / ⚠ `DEFAULT_THRESHOLDS` ❌**死** / ⚠ `cooling_config` ❌**死**）＋ **动作口径 1 处**（⚠ `thermal.absolute.shutdown_c` ✅**活** · ⚠ `dry_run=true` ⇒ 只演练）
  > - ⚠ **`DEFAULT_THRESHOLDS` 的键（`server`/`workstation`/`mini`）与真实 node type（`bot`/`host`/`infra`/`vm`）零交集** ⇒ ⇒ **它永不命中**；⚠ **且真正生效的兜底是硬编码的 80/90**，⚠ **不是表里写的 70/80**
  > - ⚠ **分歧带（可机检）**：⚠ bot/infra **[76, 80] ＋ [86, 90]** · ⚠ host **[81, 85] ＋ [91, 95]** ⇒ ⇒ ⚠ **同一个 86 °C：活口径说 `warning`、已死的 `cooling_config` 说 `critical`**
  > - ⚠ **实测最高 83 °C**（⚠ `192.168.77.25` · `type: infra` · `2026-10-25 09:52:06`）⇒ ⇒ ⚠ **距分歧带只有 3 °C**
  > - ⚠ **两张死表**：⚠ `thermal_alert_log`（**零写方** ⇒ 永远 0 行）· ⚠ `cooling_config`（**只有 schema 的一次性种子** ⇒ `last_updated` 停在 `2026-10-22 07:25:43` ⇒ ⇒ **仓内零读方**）
  > - ⚠ **保护链三段**：⚠ `warning` **只记录** · ⚠ `critical` 受 `on_critical=notify` 门控 ⇒ **不动作** · ⚠ `absolute` 受 `dry_run=true` 门控 ⇒ **只演练** ⇒ ⇒ ⚠ **「已越 80 告警线」≠「保护已介入」**
  > - ⚠ **机器一直在记，没人读**：⚠ `thermal_history` **有写方、零读方**；⚠ `alerts_log` 的消费者是 dashboard 快照，⚠ 而那份快照**仓内也零读方**
  >
  > **⚠ 为什么 Agent 没有代改**（⚠ 四条都越过了「只读」的边界）：
  > ⚠ **① 删死配置 `DEFAULT_THRESHOLDS`** ＝ **改运行时** ⇒ ⇒ **需你点头**
  > ⚠ **② 删 / 改两张死表**（⚠ `thermal_alert_log` / `cooling_config`）＝ **改 DB schema** ⇒ ⇒ **机器级** ⇒ ⇒ **需你点头**
  > ⚠ **③ 改 `ops_config.json` 里的阈值** ＝ **改运行时** ⇒ ⇒ **需你点头**
  > ⚠ **④ 重建部署态旧 release 快照** ⇒ ⇒ **机器级** ⇒ ⇒ **需你点头**（⚠ 已登记在 **#61 第 3 问**）
  >
  > **要你定的一件事**：
  > ⚠ **「过热线」要不要收敛成一个数？**
  > ① **收敛**：⚠ 删死配置 ＋ 删两张死表 ＋ **把 `cooling_config` 那份死表的数并进活配置**（⚠ **这要动运行时与 schema ⇒ 要点头**）
  > ② **只登记**：⚠ 三处死口径留着，⚠ 但**所有引用它们的地方都改成引用活口径**（⚠ **本波已把文档里四处温度引用改了**）
  > ⇒ ⇒ ⚠ **我倾向 ②**（⚠ **① 要动运行时与 schema**；⚠ **而 ② 已经能消掉「同一个温度不同结论」**）
  > ⇒ ⇒ ⚠⚠ **⚠ 但有一条必须先说清**：⚠ **bot 散热处置（#22）正压在这道缝上** —— ⚠ **实测最高 83 °C 距分歧带只有 3 °C**
  > ⇒ ⇒ ⚠ **⇒ 若 ② 不收敛口径，⚠ 那条待批决策里的「越没越线」本身就是有歧义的**

- [ ] **64. 候选链的「基线」是一条自我引用的链 —— 而「纯新增」的声明是假的** —— ⚠ **§5.121**（⚠ `measured_from 2026-10-27` · 源树 `~/dotfiles`）
  > **实测证据 `[已验证]`**：
  > - **5 个候选阶段 · 30 个条目**（⚠ N1 · N2 · N3 · N4 · N4-C2）⇒ ⇒ ⚠ **包内副本 23/23 自洽**（⚠ **`project_check` 的保证是真的 —— ⚠ 别把这条说成缺陷**）
  > - ⚠ **基线归属**：⚠ **活文件只有 7** · ⚠ **别的阶段的候选 9** · ⚠ **失联 1** · ⚠ **声明为无（null）13** ⇒ ⇒ ⚠ **17 个非 null 基线里只有 7 个真的指向一份活文件**
  > - ⚠ **N4 的 9 个 `base_sha256` 全部等于同链里别的阶段的 `candidate_sha256`** ⇒ ⇒ ⚠ **「基线」这条链是自我引用的**（⚠ N2 候选 → N3 依赖 → N4 基线 → N4-C2 候选）⇒ ⇒ ⚠ **它指的不是任何一份【部署过的活文件】**
  > - ⚠ **N4-C2 把 9 个文件的 `base_sha256` 全写成 `null`（=「纯新增」）⇒ ⇒ 而那 9 个目标路径里【6 个现在确实存在】** ⇒ ⇒ ⚠ **「纯新增」是假的 ⇒ ⇒ 部署会静默覆盖 6 份活文件**
  > - ⚠ **20 个条目会覆盖一份活文件 ⇒ ⇒ 其中 13 个【没记下被覆盖的是什么】**
  > - ⚠ **N3 的 `swiftbar/proxy-fleet.30s.sh` 的基线 `b0988448…` 失联**（⚠ 源仓整个历史 2877 个 blob 里没有 · ⚠ 本仓历史里没有 · ⚠ mini 与 MBP 的活文件都是 `ad991709…`）
  > - ⚠ **同一个字段名 `source_base_sha`：⚠ N1/N2/N3/N4 指向【源仓 `~/dotfiles`】的 commit · ⚠ N4-C2 指向【本仓 work-agent】的 commit** ⇒ ⇒ ⚠ **同名不同义**（⚠ 而「同一个 sha 两个仓都能解析」这个歧义实测 **0 个** ⇒ ⇒ ⚠ **必须按【字段】跨阶段判**）
  >
  > **⚠ 危害要单独说（⚠ 别把这条说成「候选链坏了」）** ——
  > ⚠ **三个阶段的 `deployment_enabled` 全是 `false` ⇒ ⇒ 【现在没有任何东西被破坏】**
  > ⚠ **⇒ ⇒ 风险在【下一次部署】⇒ ⇒ 而 #48（发布器/pin 链四步）正要动那一层**
  >
  > **⚠ 为什么 Agent 没有代改**：
  > ⚠ **改任何 manifest** ＝ **改发布链** ⇒ ⇒ **需你点头**
  > ⚠ **重建候选** ＝ **改发布链** ⇒ ⇒ **需你点头**
  > ⚠ **源仓 `~/dotfiles` 只读** ⇒ ⇒ **一行都没写**
  > ⚠ **部署** ⇒ ⇒ **不动**（⚠ `deployment_enabled` 全是 false）
  >
  > **要你定的一件事**：
  > ⚠ **「候选」这个词要不要加上第二道保证？**
  > ① **加**：⚠ 给 manifest 补一个字段（⚠ 例如 `target_sha256` = ⚠ 目标路径现在的内容）⇒ ⇒ **部署时就能判「覆盖的是什么」**（⚠ **要改 manifest schema ⇒ ⇒ 改发布链 ⇒ 要点头**）
  > ② **不加**：⚠ 只在【文档与判据】里写清「基线指的是哪一份」，⚠ 发布时人工对一遍（⚠ **零改动，但靠人**）
  > ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **② 的「靠人」正是这一波揭出来的那类洞**）
  >
  > **⚠⚠⚥ 2026-10-27 升级（§5.123）—— ⚠ 「重建」这个词有歧义，而且答案变了** ——
  > ⚠ **隔离模拟实测（⚠ 真机一个字都没动）**：⚠ **发布器【不会覆盖】已存在的 release**（⚠ 它按 release id ＝ 源码 HEAD 命名）
  > ⇒ ⇒ ⚠ **「重建那份旧的」＝【另发一份新的】，⚠ 旧的 `be0d7cac5278` 原地不动**
  > ⇒ ⇒ ⚠ **而 launchd 仍指着旧的** ⇒ ⇒ **发布完，调度跑的还是旧的**
  > ⇒ ⇒ ⚠ **⚠ 而新发布里【没有】`ops/studio/pull-backups.sh`** ⇒ ⇒ **⚠ 若把 launchd 指过去，那条调度立刻失效**
  > ⇒ ⇒ ⚠ **⇒ ⇒ 所以这一问不再是「重建不重建」，⚠ 而是「按什么顺序切换」**
  > ⇒ ⇒ ⚠ **⚠ 四步顺序不能颠倒**：⚠ **① 清单覆盖入口 ＋ 【依赖闭包】**（⚠ 改发布链 ⇒ ⇒ #66 ＋ **#68**）→ ⚠ **② 发布新的一份**（⚠ 机器级）→ ⚠ **③ 把 launchd 指过去**（⚠ 机器级）→ ⚠ **④ 最后才删旧的**（⚠ ⚠ 删早了就断调度）
  > ⚠⚠⚥ **⚠ 而第 ② 步现在多了一个硬前置**（⚠ §5.125 实测）：⚠ **照现在这份清单发布出来的那份是坏的**（⚠ `ModuleNotFoundError`）⇒ ⇒ **不先补依赖闭包就发布，⚠ 等于发出一份坏的**
  > ⇒ ⇒ ⚠ **⚠ 而无论选哪个，⚠ N4-C2 那 6 个「假纯新增」在部署前必须先对一遍**

- [ ] **65. ⚠⚠⚥ 实际在跑的那棵树在仓外 —— 它落后 HEAD 268 个提交、正在被 launchd 执行、里面还有 1 处仓内已禁的禁形** —— ⚠ **§5.122**（⚠ `measured_from 2026-10-27` · 机器 `Mac-mini`）
  > **实测证据 `[已验证]`**：
  > - ⚠ **仓外唯一快照**：`~/.local/share/work-agent/releases/be0d7cac5278/`（⚠ **2026-10-19 创建**）
  >   ⇒ ⇒ **目录名就是本仓的 commit `be0d7cac5278`**（⚠ 在本仓可解析 ⇒ ⇒ **不是猜的**）
  > - ⚠ **落后当前 HEAD 268 个提交**；⚠ **16 个文件里 10 个已与仓内不同**、⚠ **0 个仓内已无**
  > - ⚠ ⚠ **它正被 launchd `com.local.work-agent.studio-pull-backup` 定期执行**（⚠ 每天 **03:30** · ⚠ `launchctl list` 实测**上次退出码 0**）
  > - ⚠ ⚠ **里面还有 1 处仓内已禁的 POSIX 陷阱**：`ops/studio/health.py:31` 的 `subprocess.run([...], timeout=10)`
  >   ⇒ ⇒ ⚠ **而仓内那份 `ops/studio/health.py` 早就修好了（§5.119 ⑥）⇒ ⇒ 差异【本身】就是那处禁形**
  > - ⚠ **而仓里的判据一眼都不看这棵树**（⚠ POSIX 陷阱契约只扫 `scripts/` ＋ `tests/`）
  >
  > **⚠ 危害要单独说（⚠ 别把这条说成「已经坏了」）** ——
  > ⚠ **入口 `pull-backups.sh` 不调 `health.py`** ⇒ ⇒ **一跳口径下那处禁形【不可达】**
  > ⇒ ⇒ ⚠ **「它不活跃」目前【成立】**
  > ⚠ **⇒ ⇒ ⚠ 而洞在于：⚠「它不活跃」这件事【没有任何判据知道】** —— ⚠ **下次有人改调用关系，⚠ 没人会发现**
  > ⚠ **⇒ ⇒ ⚠ 多跳不可判**（⚠ 静态口径到不了那儿）
  >
  > **⚠ 为什么 Agent 没有代改**：
  > ⚠ **重建快照** ＝ **写 `~/.local/share/`** ⇒ ⇒ **机器级 ⇒ ⇒ 等你点头**
  > ⚠ **改任何 manifest** ＝ **改发布链** ⇒ ⇒ **等你点头**
  > ⚠ **改 launchd 注册** ＝ **机器级** ⇒ ⇒ **等你点头**
  > ⚠ **部署** ⇒ ⇒ **不动**（⚠ `deployment_enabled` 全是 false）
  >
  > **要你定的一件事**（⚠ **这是 #61 第 3 问的升级版**）：
  > ⚠ **「部署态旧快照 `be0d7cac5278` 要不要重建」**
  > ① **重建**：⚠ 用仓内当前代码重打一份快照（⚠ **写 `~/.local/share/` ⇒ ⇒ 机器级动作**）
  >    ⇒ ⇒ ⚠ **好处：那 1 处禁形随之消失，⚠ 而且仓里的判据从此覆盖得到它**
  >    ⇒ ⇒ ⚠ **代价：⚠ 它是发布产物（⚠ `RELEASE_FILES` 那套）⇒ ⇒ 动它要走发布链**
  > ② **不重建**：⚠ 只保留这份审计读数（⚠ **零改动**）
  >    ⇒ ⇒ ⚠ **代价：⚠「仓里全绿」这句话永远不覆盖那棵树**（⚠ 推广规则第三百一十二版）
  > ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **② 就是这一波揭出来的那个洞本身**）
  > ⇒ ⇒ ⚠ **⚠ 而无论选哪个，⚠ 下一次部署前都必须先对一遍**（⚠ 沿用 #64 的纪律）

- [ ] **66. ⚠⚠⚥ 「被判过的那份发布」不覆盖正在被跑的东西 —— 而那份旧快照压根不是这份清单产出的** —— ⚠ **§5.123**（⚠ `measured_from 2026-10-27` · 机器 `Mac-mini`）
  > **实测证据 `[已验证]`**：
  > - ⚠ **发布清单** ＝ `ops/studio/build-release.py` 的 `RELEASE_FILES`（⚠ **12** 个文件）
  > - ⚠ **正在被 launchd 执行的入口** ＝ `ops/studio/pull-backups.sh`（⚠ job `com.local.work-agent.studio-pull-backup`）
  >   ⇒ ⇒ ⚠ **那个入口【不在清单里】** ⇒ ⇒ **「被判过的那份发布」不覆盖实际在跑的东西**
  > - ⚠ **而发布器本身是对的**（⚠ 实测：它产出的发布**恰好**是清单那 12 个文件）⇒ ⇒ ⚠ **问题不在发布器，在【清单没覆盖到入口】**
  > - ⚠ **清单与快照的文件集**：⚠ **两边都有 5** · ⚠ **清单里有、快照里没有 7** · ⚠ **快照里有、清单里没有 11**（⚠ 而 `pull-backups.sh` 正在被跑）
  > - ⚠ **而那份快照根本不是这份清单产出的**：⚠ 快照目录名 ＝ 本仓 commit `be0d7cac5278`（⚠ 2026-10-19）⇒ ⇒ 问 git ⇒ **`ops/studio/build-release.py` 在那笔 commit 上【不存在】**（⚠ 它是后来 `b57f787` 才进仓的 ⇒ ⇒ 而那比快照那笔 commit 晚）⇒ ⇒ 那份快照里是【当时整个 `ops/studio/` 子树】＋ `config/studio.json`
  > - ⚠ **而且事后无法自证**：⚠ 发布器把清单写在 `~/.local/share/work-agent/release-staging/<id>/`，**不写进 release 目录**；⚠ 实测那台机器上 `release-staging/` **压根不存在** ⇒ ⇒ **快照目录里读不出任何「它被判过什么」的证据**（⚠ 「能被证明是清单产出的」＝ **0 / 1**）
  >
  > **⚠ 危害要单独说（⚠ 别把这条说成「已经坏了」）** ——
  > ⚠ **现在没有任何东西被破坏**（⚠ 那个入口跑的是 rsync 备份，⚠ 上次退出码 0）
  > ⚠ **⇒ ⇒ ⚠ 风险在【下一次发布切换】**
  > ⚠ **⇒ ⇒ ⚠ 而「重建」这个词有歧义**（⚠ **隔离模拟实测，⚠ 真机一个字都没动**）：⚠ **发布器【不覆盖】已存在的 release**（⚠ 按 release id ＝ 源码 HEAD 命名）⇒ ⇒ **「重建那份旧的」＝【另发一份新的】，旧的原地不动**；⚠ **而 launchd 仍指着旧的**；⚠ **⚠ 而新发布里【没有】`ops/studio/pull-backups.sh`** ⇒ ⇒ **⚠ 若把 launchd 指过去，那条调度立刻失效**
  >
  > **⚠ 为什么 Agent 没有代改**：
  > ⚠ **改 `RELEASE_FILES`（清单）** ＝ **改发布链** ⇒ ⇒ **需你点头**
  > ⚠ **发布** ＝ **写 `~/.local/share/`** ⇒ ⇒ **机器级 ⇒ ⇒ 需你点头**
  > ⚠ **改 launchd 注册** ＝ **机器级** ⇒ ⇒ **需你点头**
  > ⚠ **删旧快照** ＝ **机器级** ⇒ ⇒ **需你点头**
  > ⚠ **⚠ 隔离模拟只在 `/tmp` 里做，⚠ 做完已清零**（⚠ 真机 release 目录已核：仍只有 `be0d7cac5278`）
  >
  > **要你定的一件事**（⚠ **这是 #65 的前置**）：
  > ⚠ **「发布清单要不要覆盖那个入口」**
  > ① **覆盖**（⚠ 把 `ops/studio/pull-backups.sh` ＋ 它要用的东西纳入 `RELEASE_FILES`）
  >    ⇒ ⇒ ⚠ **这是「切换到新发布」的前提** —— ⚠ 不做它，⚠ 新发布里根本没有那个入口
  >    ⇒ ⇒ ⚠ **代价：⚠ 改发布链 ⇒ ⇒ 要点头**
  > ② **不覆盖**（⚠ 清单只管「被判过的发布」，⚠ 那个入口继续留在仓外快照里）
  >    ⇒ ⇒ ⚠ **代价：⚠ 「被判过」这句话永远覆盖不到实际在跑的那个文件**（⚠ 推广规则第三百一十四版）
  > ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **② 就是这一波揭出来的那个洞本身**）
  > ⚠⚠⚥ **⚠ 而这一问的形状已升级（⚠ §5.125）**：⚠ **覆盖入口** ＋ **【依赖闭包】**
  > ⇒ ⇒ ⚠ **实测：清单里【已经有的】那个脚本就缺一个依赖**（⚠ `_bounded_read.py`）⇒ ⇒ **只覆盖入口不够**
  > ⇒ ⇒ ⚠ **⚠ 好消息：⚠ `ops/studio/pull-backups.sh` 自己零依赖**（⚠ 自包含 bash ＋ rsync ＋ 内联 python）
  > ⇒ ⇒ ⚠ **⇒ ⇒ 所以 ① 的增量成本只有「补依赖闭包」这一项**（⚠ 见 #68）
  > ⇒ ⇒ ⚠ **⚠ 而无论选哪个，⚠ 切换必须是【四步且顺序不能颠倒】** ——
  > ⚠ **① 清单覆盖入口**（⚠ 改发布链）→ ⚠ **② 发布新的一份**（⚠ 机器级）→ ⚠ **③ 把 launchd 指过去**（⚠ 机器级）→ ⚠ **④ 最后才删旧的**（⚠ ⚠ 删早了就断调度）

- [ ] **67. ⚠⚠⚥ 节点上跑的那份，还是仓里修好之前的副本 —— 而它含 1 处【活的】POSIX 陷阱** —— ⚠ **§5.124**（⚠ `measured_from 2026-10-27T15:02:20Z` · 机器 `Mac-mini` · 经 MBP 中转）
  > **实测证据 `[已验证]`**：
  > - ⚠ **节点清单从 `config/machine-anchors.json` 自动发现**（⚠ `domain == 'work_lab'` ⇒ **8** 个）⇒ ⇒ **读到 7 · 连不上 1**（⚠ `vm-code-01` SSH `Connection reset` ⇒ **不可判**，⚠ **不是「没有」**）
  > - ⚠ **bot-01…04 上的 `app.py` 四台 sha256 完全一致** ＝ `8cd6d5fa…`（⚠ mtime **2026-10-21 16:40/16:41**）；⚠ 仓里那份 ＝ `1945313d…`（⚠ **2026-10-27 17:53** 修过）⇒ ⇒ **不同**
  > - ⚠ **节点那份里有 1 处 `subprocess.run(timeout=)`**，⚠ 仓里那份 **0 处**（⚠ §5.119 把它换成了自管超时的 `_run_bounded`）
  > - ⚠ **而那处陷阱在 `execute_job_async`（⚠ 执行派工作业的那个函数）⇒ ⇒ 它是【活的】**（⚠ 函数级对拍：⚠ 节点那份只缺 `_run_bounded`，⚠ 其余 6 个函数与仓里一致）
  > - ⚠ **单元文件是同步的**：⚠ 节点上那个 `worker.service` 的 sha256 ＝ 仓内那份 ⇒ ⇒ **只有 `app.py` 落后**，⚠ 单元不用重发
  > - ⚠ **⚠ 而且四台上的暂存件都不存在** ⇒ ⇒ **是「改完没重跑」，⚠ 不是「scp 了没生效」**
  > - ⚠⚠⚥ **⚠ 而「按单元名认机器」是错的**：⚠ `worker.service` 在 **bot-01…04** ＝ lb-task Worker，⚠ 在 **vm-browser-01** ＝ `uvicorn app:app`（⚠ 浏览器服务，⚠ 另一个东西）⇒ ⇒ **必须按【单元文件内容】认**
  >
  > **⚠ 危害要单独说（⚠ 别把这条说成「已经坏了」）** ——
  > ⚠ **⚠ 现在还踩不到**：⚠ **零工单**（⚠ 那条路径没被真实流量压过）
  > ⚠ **⇒ ⇒ ⚠ 风险在【第一次派工】—— 而 #22 正要撞上它**
  >
  > **⚠ 为什么 Agent 没有代改**：
  > ⚠ **把节点上那份重新下发到 bot-01…04** ＝ **机器级动作** ⇒ ⇒ **需你点头**
  > ⚠ **改任何下发脚本 / manifest / 发布链** ⇒ ⇒ **需你点头**
  > ⚠ **⚠ 真机 release 目录与四个节点，⚠ 一个字节都没动**
  >
  > **要你定的一件事**：
  > ⚠ **「节点上那份要不要重新下发」**
  > ① **重新下发**（⚠ 仓里已经修好 · ⚠ 单元已经同步 · ⚠ 只差这一步）
  >    ⇒ ⇒ ⚠ **好处：#22 一旦把 bot 池接进派工，⚠ 第一次派工就不会踩到那处陷阱**
  >    ⇒ ⇒ ⚠ **代价：机器级动作（⚠ scp ＋ 在节点上跑一次下发脚本 ＋ 重启那个单元）**
  > ② **不下发**
  >    ⇒ ⇒ ⚠ **代价：⚠「仓里的债表归零」永远覆盖不到节点上跑的那份**（⚠ 推广规则第三百一十七版）
  > ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **② 就是这一波揭出来的那个洞本身**）
  > ⇒ ⇒ ⚠ **⚠ 而它应当是 #22 的【前置】**（⚠ 不是「加一个目标」那么便宜）

- [ ] **68. ⚠⚠⚥ 照现在这份发布清单发布，发布出来的那份跑起来就是坏的 —— 而「发布」从来没有被端到端验证过** —— ⚠ **§5.125**（⚠ `measured_from 2026-10-27T15:36:17Z` · 机器 `Mac-mini`）
  > **实测证据 `[已验证]`**：
  > - ⚠ **清单** ＝ `ops/studio/build-release.py` 的 `RELEASE_FILES`（⚠ **12** 个文件 · ⚠ **8** 个是 Python）
  > - ⚠ **依赖闭包（一阶本地 import · ⚠ AST 扫）＝ 7 条 · ⚠ 6 条在清单里 · ⚠ 缺 1 条**
  > - ⚠ **缺的那一条**：`scripts/model_gateway_probe.py`（⚠ **在清单里**）需要 `scripts/_bounded_read.py`
  >   ⇒ ⇒ ⚠ **而 `_bounded_read.py` 不在清单里**（⚠ 它是 §5.113/§5.114/§5.115 的**唯一真源**）
  > - ⚠ **隔离模拟**（⚠ `/tmp` · ⚠ 用完即删 · ⚠ 真机一个字都没动）：⚠ 按清单那 12 个文件原样发布
  >   ⇒ ⇒ ⚠ **`ModuleNotFoundError: No module named '_bounded_read'`**
  > - ⚠ **静态与动态给出同一个答案**（⚠ 交叉验证 ⇒ ⇒ 一条错另一条会响）
  > - ⚠ **清单 ∩ 债台账** ＝ `ops/studio/agent_support.py`（⚠ 在清单里）的 **4 处**登记在案的无界等待
  >   ⇒ ⇒ ⚠ **发布链每次都在复制那 4 处债，⚠ 而它自己从没读过那张台账**
  >
  > **⚠ 危害要单独说（⚠ 别把这条说成「已经炸了」）** ——
  > ⚠ **⚠ 此刻还没被触发**：⚠ **已发布的那份（`be0d7cac5278`）压根没有 `scripts/` 目录**
  > ⇒ ⇒ ⚠ **那 12 个文件一个都没发出去**；⚠ 而 §5.122 的一跳可达 ＝ 空 ⇒ ⇒ **没有调度跑它**
  > ⇒ ⇒ ⚠ **风险在【下一次发布】—— 而那正好卡在 #65 四步顺序的第 ② 步上**
  >
  > **⚠ 为什么 Agent 没有代改**：
  > ⚠ **改 `RELEASE_FILES`** ＝ **改发布链** ⇒ ⇒ **需你点头**
  > ⚠ **发布** ＝ **写 `~/.local/share/`** ⇒ ⇒ **机器级 ⇒ ⇒ 需你点头**
  > ⚠ **⚠ 真机 release 目录与四个节点，⚠ 一个字节都没动**
  >
  > **要你定的一件事**：
  > ⚠ **「发布清单的依赖闭包怎么补」**
  > ① **把 `scripts/_bounded_read.py` 纳入 `RELEASE_FILES`**（⚠ **清单补齐 ⇒ ⇒ 发布物自洽**）
  >    ⇒ ⇒ ⚠ **代价：⚠ 改发布链 ⇒ ⇒ 要点头**
  >    ⇒ ⇒ ⚠ **⚠ 而这应当是「发布一个目录」那个尚未定的问题的一个特例**（⚠ 清单是文件列表还是目录 ⇒ ⇒ 待定）
  > ② **把 `scripts/model_gateway_probe.py` 从清单里去掉**
  >    ⇒ ⇒ ⚠ **代价：⚠ 它为什么在清单里得先搞清楚**（⚠ 而 §5.123 已记「清单与部署态分三个桶」⇒ ⇒ 它现在【压根没发出去过】）
  > ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **② 解决的是「这一份」，⚠ 而 ① 解决的是「以后每一份」**）
  > ⇒ ⇒ ⚠ **⚠ 而它应当是 #65 第 ② 步「发布新的一份」的硬前置**（⚠ 否则发布出来还是坏的）
  >
  > ⚠⚠⚥ **⚠ 2026-10-27 形状升级（§5.126）—— 这条现在问的是「按【安装单元】补齐依赖闭包」** ——
  > ⚠ **⚠ 起因：⚠ §5.126 实测发现「发布清单」有【两份】，⚠ 而它们是【包含关系】**
  > ⚠ **⚠（② 安装器那份 `GATEWAY_RELEASE_FILES` ⊂ ① 发布器那份 `RELEASE_FILES`）**
  > ⚠ **⇒ ⇒ ⚠ 「差集对账」【永远抓不到】那个洞 ⇒ ⇒ ⚠ 而【按单元算闭包】抓得到**
  > ⚠ **⇒ ⇒ ⚠ 实测三个单元各缺什么已经算出来（⚠ `health` 完整 · `snapshot` 完整 · ⚠ `gateway` 缺 `_bounded_read`）**
  > ⚠ **⇒ ⇒ ⚠ 所以只补 ① 是不够的 ⇒ ⇒ ⚠ **② 那份（安装器验的那份）也得一起补**
  > ⚠ **⇒ ⇒ ⚠ 具体的形状（⚠ 要点头）：**
  > ⚠ **A. 补 ① 那份的 `RELEASE_FILES`**（⚠ 加 `scripts/_bounded_read.py`）
  > ⚠ **B. 补 ② 那份的 `GATEWAY_RELEASE_FILES`**（⚠ ⚠ **⚠ 而 §5.126 实测它已经缺了 ⇒ ⇒ 这一份就是坏的**）
  > ⚠ **C. 两份都按【同一个闭包】生成**（⚠ ⇒ ⇒ **不手工维护两份** ⇒ ⇒ **改发布链**）
  > ⚠ ⇒ ⇒ ⚠ **我倾向 A ＋ B**（⚠ **C 才是根治，但要改发布链的结构 ⇒ ⇒ 更大的口子**）
  > ⚠ ⇒ ⇒ ⚠ **⚠ 而这应当是 #65 第 ② 步「发布新的一份」的硬前置**（⚠ 否则发布出来还是坏的）
  > ⇒ ⇒ ⚠ **⚠ 而 #66 的形状也随之升级**（⚠ 见 #66）
  > ⚠⚠⚥ **⚠ 2026-10-30 形状升级（§5.150）—— 这条现在问的是「按【同一份依赖】一起补齐」** ——
  > ⚠ **⚠ 起因：⚠ §5.150 波把仓内 6 处 `plistlib.load` 收敛成一个共享读法 `scripts/_plist_reader.py`**
  > ⇒ ⇒ ⚠ **`scripts/model_gateway_probe.py` 于是多了一条本地 import 依赖** ⇒ ⇒ **而它同样不在那两份清单里**
  > ⇒ ⇒ ⚠ **实测（2026-10-30 · 机器 `Mac-mini`）：⚠ `python3 scripts/release_unit_audit.py` ⇒ ⇒ `gateway`（清单 6 个文件）⇒ ⇒ ⚠ 闭包缺口从 1 处变成 2 处**
  >   ⇒ ⇒ ⚠ ① `scripts/model_gateway_probe.py` 需要 `_bounded_read`（⚠ 既有 · §5.125）
  >   ⇒ ⇒ ⚠ ② `scripts/model_gateway_probe.py` 需要 `_plist_reader`（⚠ **本波新增** · §5.150）
  > ⇒ ⇒ ⚠ **⇒ ⇒ 所以「A ＋ B」那两步要补进清单的文件是【两个】，不是一个** ⇒ ⇒ **只补 `_bounded_read.py` ⇒ ⇒ 补完还是坏的**
  > ⇒ ⇒ ⚠ **本波的处理**：⚠ **走「登记」路径**（⚠ 改的是**测试里的已登记缺口表** ⇒ ⇒ **不改发布链** ⇒ ⇒ 在授权内）
  >   ⇒ ⇒ ⚠ **与 `_bounded_read` 的既有先例一致**（⚠ `d321171` 建立登记机制 · ⚠ `a14a5ab` 引入依赖时就是走登记）
  > ⇒ ⇒ ⚠ **⚠ 而「把 `scripts/_plist_reader.py` 加进那两份常量」仍属「改发布链」⇒ ⇒ 仍需单独点头**（⚠ 本波未代改）
  > ⇒ ⇒ ⚠ **⚠ 诚实标注**：⚠ **本波没有让发布物变好也没有变坏**（⚠ `_bounded_read` 那条缺口本来就坏着 ⇒ ⇒ **发布物里的 `model_gateway_probe.py` 早就缺依赖**）⇒ ⇒ **变的是「缺口从 1 处变成 2 处」这个事实被登记下来了**
  > ⇒ ⇒ ⚠ **⇒ ⇒ 修完这三条缺口（⚠ `_bounded_read` ＋ `_plist_reader` ＋ §5.126 的两份清单同源）⇒ ⇒ 才能谈「发布物自洽」**

- [ ] **69. ⚠⚠⚥ 两份清单「对得上」，而它们一致地缺同一个依赖 —— 而【差集】永远查不出来** —— ⚠ **§5.126**（⚠ `measured_from 2026-10-27T23:56Z` · 机器 `Mac-mini`）
  > **实测证据 `[已验证]`**：
  > - ⚠ **「发布清单」有【两份】**：⚠ **① 发布器搬的那份** ＝ `ops/studio/build-release.py` 的 `RELEASE_FILES`（⚠ **12** 个文件）
  >   ＋ ⚠ **② 安装器验的那份** ＝ `ops/studio/install-monitor.py` 的 `GATEWAY_RELEASE_FILES`（⚠ **6** 个文件）
  > - ⚠ **⇒ ⇒ 差集：② ⊂ ①（⚠ ① 多 6 个：`ops/studio/` 五个 ＋ `config/studio.json`）⇒ ⇒ 【差集干净】**
  >   ⇒ ⇒ ⚠ **⚠ 也就是说「两份清单对得上」这句话【是真的】⇒ ⇒ ⚠ 而【它不说明任何事】**
  > - ⚠ **⇒ ⇒ ⚠ 而按【安装单元】算依赖闭包**：⚠ `health`（3 个文件）✅ 完整 · `snapshot`（1 个文件）✅ 完整
  >   ⇒ ⇒ ⚠ **`gateway`（6 个文件）⚠⚠⚥ 缺 1 个：`_bounded_read`**（⚠ §5.113/§5.114/§5.115 的**唯一真源**）
  >   ⇒ ⇒ ⚠ **⚠ 而那个缺口【两份清单都缺】⇒ ⇒ 所以「对账」抓不到它，⚠ 只有【闭包】能抓**
  >   ⇒ ⇒ ⚠ **⚠ 而且它就是 §5.125 实测的那个坏 —— 同一处，⚠ 从另一个角度看**
  > - ⚠ **⚠ 而「正确答案」其实早就在仓里写好了**：`ops/studio/install-monitor.py` 里那套
  >   「**按单元的精确清单 ＋ 逐字节 sha256 校验**」（⚠ 那是 §5.115 的正解形态）
  >   ⇒ ⇒ ⚠ **但它要吃的证据文件（`--reviewed-*-source-manifest`）在真机上【压根不存在】**
  >   ⇒ ⇒ ⚠ **⚠ `release-staging/` 目录在真机上都不存在 ⇒ ⇒ 那套机制【从没被喂过】**
  >   ⇒ ⇒ ⚠ **⇒ 「发布物是不是好的」这个问题，⚠ 在真机上从来没被回答过**
  > - ⚠ **⚠ 而「已知取舍」不能只是一行注释**：`ops/studio/install-monitor.py:149` 有一行**自认**的注释
  >   （⚠ 「只守护已观测到的文件，⚠ 而不是【所有可能的解释器 / import 依赖】」）
  >   ⇒ ⇒ ⚠ **⇒ 而 §5.125 实测证明那个缺口不是理论上的 —— ⚠ 它真的坏着**
  >   ⇒ ⇒ ⚠ **⇒ ✅ ⇒ 本波已把它升级成【一条登记】（⚠ 实测缺口 ＝ 已登记缺口 ⇒ ⇒ 缺口只许缩不许长）**
  >
  > **⚠ 危害要单独说（⚠ 别把这条说成「已经炸了」）** ——
  > ⚠ **⚠ 此刻还没被触发**：⚠ **已发布的那份（`be0d7cac5278`）压根没有 `scripts/` 目录**
  > ⇒ ⇒ ⚠ **那 12 个文件一个都没发出去；⚠ 而 §5.122 的一跳可达 ＝ 空 ⇒ ⇒ 没有调度跑它**
  > ⇒ ⇒ ⚠ **风险在【下一次发布】—— 而那正好卡在 #65 四步顺序的第 ② 步上**
  >
  > **⚠ 为什么 Agent 没有代改**：
  > ⚠ **改 `RELEASE_FILES`** ＝ **改发布链** ⇒ ⇒ **需你点头**
  > ⚠ **改 `ops/studio/install-monitor.py` 的清单** ＝ **改发布链** ⇒ ⇒ **需你点头**
  > ⚠ **让发布器把 `reviewed-source-manifest.json` 写进 release 目录** ＝ **改发布链** ⇒ ⇒ **需你点头**
  > ⚠ **⚠ 真机 release 目录与四个节点，⚠ 一个字节都没动**
  >
  > **要你定的一件事**：
  > ⚠ **「这三件事要不要做（⚠ 都属于改发布链）」**
  > ① **让发布器把出处证明写进 release 目录**（⚠ ⇒ ⇒ **那套「精确清单 ＋ 逐字节校验」的机制才真的能跑**）
  >    ⇒ ⇒ ⚠ **代价：⚠ 改发布链 ⇒ ⇒ 要点头**
  > ② **让安装器验的那份清单（`GATEWAY_RELEASE_FILES`）也补齐闭包**（⚠ ⚠ **⚠ 现在它是坏的**）
  >    ⇒ ⇒ ⚠ **代价：⚠ 改发布链 ⇒ ⇒ 要点头**
  > ③ **先不动，⚠ 只把缺口登记在案**（⚠ ⇒ ⇒ **缺口只许缩不许长 ⇒ ⇒ 以后每次发布都能看见它还在**）
  > ⇒ ⇒ ⚠ **我倾向 ① ＋ ②**（⚠ **③ 只是「知道它坏着」，⚠ 而 ① ＋ ② 才是「让它不坏」**）
  > ⇒ ⇒ ⚠ **⚠ 而 ② 是 #65 第 ② 步「发布新的一份」的硬前置**（⚠ 否则发布出来还是坏的）
  > ⇒ ⇒ ⚠ **⚠ 与 #68 是同一件事的两半**（⚠ #68 问「发布器那份怎么补」· ⚠ 本条问「安装器那份怎么补 ＋ 出处证明怎么产」）

- [ ] **70. ⚠⚠⚥ 备份存的是【仓内工作树】，而发布链发的是【发布物】—— 两棵不同的树，备份救不回发布物** —— ⚠ **§5.127**（⚠ `measured_from 2026-10-27T17:10:25Z` · 机器 `Mac-mini`）
  > **实测证据 `[已验证]`**：
  > - ⚠ `ops/studio/snapshot.py` 的白名单里有两项**指向仓内**：
  >   ⚠ **`~/Project/work-agent/config/studio.json`** ＋ ⚠ **`~/Project/work-agent/ops/studio`**（⚠ 整个目录 · `recursive=True`）
  > - ⚠ **⚠ 而那个机制【真的在跑】**：⚠ 归档目录 3 份归档 ＋ 3 份回执（⚠ 2026-10-27 23:42）
  >   ⇒ ⇒ ⚠ **回执 sha256 逐份自校验：全部对得上 ✅**
  > - ⚠ **⚠ 解开最新那份：26 个成员 —— ⚠ ⚠⚥ 全是 `Project/work-agent/…` 这个前缀**
  >   ⇒ ⇒ **⚠ 那个前缀就是【工作树】⇒ ⇒ 而发布物在 `~/.local/share/work-agent/releases/<id>/`**
  >   ⇒ ⇒ **⇒ 【两棵不同的树】**
  > - ⚠ **三方对账（发布清单 12 个文件）**：
  >   ⚠ 两边都有 **5** · 只在归档里 **0** · 只在部署态里 **1** · ⚠⚠⚥ **两边都没有 6**
  > - ⚠ **⚠ 而那 6 个是「备份【救不回】」的**：⚠ `scripts/model_gateway_probe.py` ·
  >   `scripts/_provenance.py` · `scripts/_declared_vs_measured.py` · `config/ports.json` ·
  >   `config/machine-anchors.json` · `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md`
  >   ⇒ ⇒ ⚠ **那正是发布清单里【最要紧的那几个】**（⚠ `scripts/` 三个 ＋ `config/` 两个）
  >   ⇒ ⇒ ⚠ **备份能救回的是【发布物的边角】，⚠ 救不回的是【发布物的主体】**
  > - ⚠ **⚠ 而字节对比**：⚠ 归档 ＝ 仓内工作树 ✅ 逐字节一致 · ⚠ **部署态那份：⚠ 与工作树【全部不同】**
  >
  > **⚠ 危害要单独说（⚠ 别把这条说成「已经炸了」）** ——
  > ⚠ **⚠ 此刻还没被触发**：⚠ **已发布的那份（`be0d7cac5278`）压根没有 `scripts/` 目录**
  > ⇒ ⇒ ⚠ **那 12 个文件一个都没发出去；⚠ 而 §5.122 的一跳可达 ＝ 空 ⇒ ⇒ 没有调度跑它**
  > ⇒ ⇒ ⚠ **风险在【下一次发布】—— 而那正好卡在 #65 四步顺序的第 ② 步上**
  >
  > **⚠ 而「备份」的现状比想象的更值得说** ——
  > ⚠ **① 归档机制活着**（⚠ 3 份 · 回执全对得上 ✅）· **② 第二台机器也有一份**（⚠ 16 份 ＋ `last-sync.json`）
  > ⚠ **③ ⚠ 而 `last-sync.json` 写着 `restore_drill: NOT_RUN` —— ⚠⚠⚥⚠ 但那是【写死的常量】⇒ ⇒ **它说的不是读数**（⚠ **§5.129 订正**：⚠ 同一件事【另有两份回执说【做过】】⇒ ⇒ ⇒ **⇒ 所以「从没演练过」这句话是错的**）**
  > ⚠ **④ ⚠ 而更要紧的是：⚠ 就算演练了，⚠ ⚠ 那份备份里【压根没有】发布物的主体**
  > ⇒ ⇒ ⚠ **⚠ 所以结论不是「备份坏了」，⚠ 而是「备份的是【另一棵树】」**（⚠ 机制合规 ≠ 救得回）
  >
  > **⚠ 为什么 Agent 没有代改**：
  > ⚠ **改 `snapshot.py` 的白名单** ＝ **改运行时** ⇒ ⇒ **需你点头**
  > ⚠ **动归档目录** ＝ **动机器上的备份** ⇒ ⇒ **需你点头**（⚠ 本波 ⚠ **只读**，⚠ 一个文件都没删没改）
  > ⚠ **跑恢复演练** ＝ **机器级动作** ⇒ ⇒ **需你点头**
  >
  > **要你定的一件事**：
  > ⚠ **「备份要不要覆盖【发布物那棵树】」**
  > ① **让 `snapshot.py` 也归档【发布物目录】**（⚠ ⇒ ⇒ **⇒ 备份能救回发布物**）
  >    ⇒ ⇒ ⚠ **代价：⚠ 改运行时 ⇒ ⇒ 要点头**
  >    ⇒ ⇒ ⚠ **⚠ 而它还牵扯一件更大的事**：⚠ **发布物目录名是 sha ⇒ ⇒ 每次发布都换一个目录**
  >    ⇒ ⇒ ⚠ **⇒ ⇒ 那意味着「备份发布物」要跟着发布历史走 ⇒ ⇒ ⚠ 【归档会越积越多】**
  > ② **不改白名单，⚠ 而是把「发布物」纳入【另一条备份链】**（⚠ ⇒ ⇒ **⇒ 发布链自带归档**）
  >    ⇒ ⇒ ⚠ **代价：⚠ 改发布链 ⇒ ⇒ 要点头**（⚠ **而且它与 #68 / #69 是同一片**）
  > ③ **只登记，⚠ 保持现状**（⚠ ⇒ ⇒ **⇒ 缺口被看得见**，⚠ 而「备份救不回发布物」这件事有据可查）
  > ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **③ 只是「知道它坏着」，⚠ 而 ① 才是「让它不坏」**）
  > ⇒ ⇒ ⚠ **⚠ 而无论选哪个，⚠ 【恢复演练】都该单独做一次**（⚠ ⚠⚠⚥ **§5.129 订正**：⚠ **2026-10-19 那次已经做过了**（⚠ 还原 31 个文件到隔离目录）⇒ ⇒ ⚠ 而 `restore_drill` 那个 `NOT_RUN` 是【写死的常量】⇒ ⇒ ⇒ **⇒ 它【不能】当「没演练过」的证据**）

- [ ] **71. ⚠⚠⚥ 「备份成功」不是一个数，是一个【每台机不同的集合】—— 而回执把它报成了一个布尔量** —— ⚠ **§5.128**（⚠ `measured_from 2026-10-27T18:02:52Z` · 机器 `Mac-mini` · ⚠ 远端读数 `machine_node studio`） · ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**：
  > - ⚠ **同一套备份机制（`ops/studio/snapshot.py`），在两台机器上是两份不同的代码**：
  >   ⚠ mini 部署态 `releases/be0d7cac5278/ops/studio/snapshot.py` ＝ ⚠ **8 项**白名单
  >   ⚠ · studio 部署态 `releases/ededb1300e66/ops/studio/snapshot.py` ＝ ⚠ **12 项**白名单
  >   ⚠ · 仓内工作树 `ops/studio/snapshot.py` ＝ ⚠ **12 项**白名单
  > - ⚠ **⇒ ⇒ 覆盖度由【跑的那份代码】决定，⚠ 不由「机制名」决定**
  > - ⚠ **⚠ 而回执只有 3 个字段**：`archive` · `scope` · `sha256`
  >   ⇒ ⇒ ⚠ **覆盖度（⚠ 备下了几个 · 哪几项缺席 · 是哪份代码产出的）一个字都没写**
  > - ⚠ **⚠ 而三台机的「回执 sha256 逐份对得上 ✅」覆盖的是三批不同的文件**：
  >   ⚠ **studio 每份 31 个**（⚠ 含 `.config/work-agent/` 5 份 dotfiles ＋ `starship.toml` ＋ iTerm2 ＋ VSCode ＋ Cursor ＋ `.code-workspace` ＋ 工作树 21）
  >   ⚠ · **mini / MBP 每份 26 个**（⚠ 只有 `Code` ＋ `Cursor` 两份 settings ＋ `config/studio.json` ＋ 工作树 23）
  > - ⚠ **⚠ 而且 mini / MBP 上【压根没有那支备份脚本的调度】**（⚠ 39 个 LaunchAgent ＋ 35 条 crontab 里 **0 条**）
  >   ⇒ ⇒ ⚠ **mini 的 3 份归档时间戳是 `15:42:22.340` / `15:42:22.745` / `15:42:23.145` ⇒ ⚠ 同一秒里挤了 2 份**
  >   ⇒ ⇒ ⚠ **⇒ 那不是备份历史，⚠ 是一次性产物**
  >   ⇒ ⇒ ⚠ **⚠ 而 mini 那个 launchd job 叫 `studio-pull-backup` ⇒ ⇒ 它跑的是【拉取】，⚠ 不是【备份】**
  >   ⇒ ⇒ ⚠ **⇒ 所以【真正在跑备份的只有 studio 一台】⇒ ⇒ mini 是它的接收端**
  >
  > **⚠ 危害要单独说（⚠ 别把这条说成「已经炸了」）** ——
  > ⚠ **⚠⚠⚥ 「静默少备」那个数 ＝ 1 个文件**
  > ⚠ **那 4 项差异里有 3 项在 mini 上压根不存在 ⇒ ⇒ 命中集只差一项：**
  > ⚠ **`Library/Application Support/Cursor/User/settings.json`**（⚠ mini 上**存在**）
  > ⇒ ⇒ ⚠ **换成那份 8 项的旧版 ⇒ 归档会从 26 个文件变成 25 个** ⇒ ⇒ ⚠ **而回执照样「sha256 对得上 ✅」**
  > ⇒ ⇒ ⚠ **⇒ 而这正好咬住 #61③（⚠ 部署态旧快照要不要重建）** ——
  > ⇒ ⇒ ⚠ **① 重建**（⚠ 按 §5.123 四步）⇒ ⇒ **新发布的那份从工作树取 ⇒ 白名单 12 项 ⇒ 覆盖面不变** ✅
  > ⇒ ⇒ ⚠ **② 不重建、⚠ 只把 launchd 指过去或只给 mini 装调度** ⇒ ⇒ **跑的就是 8 项旧版 ⇒ 静默少备 1 个文件** ❌
  > ⇒ ⇒ ⚠ **⇒ ⇒ 「哪个该选」现在有答案了**
  >
  > **⚠ 为什么 Agent 没有代改**：
  > ⚠ **装调度 / 改 launchd plist** ＝ **机器级动作** ⇒ ⇒ **需你点头**
  > ⚠ **重建发布物** ＝ **改发布链** ⇒ ⇒ **需你点头**（⚠ 那是 #61③ 的范围）
  > ⚠ **改 `snapshot.py` 的白名单** ＝ **改运行时** ⇒ ⇒ **需你点头**
  > ⚠ **动归档目录** ＝ **动机器上的备份** ⇒ ⇒ **需你点头**（⚠ 本波 ⚠ **只读**）
  > ⚠ **跑【全量】恢复演练** ＝ **机器级动作** ⇒ ⇒ **需你点头**（⚠ ⚠⚠⚥ **§5.129 订正**：⚠ 2026-10-19 那次只还原了【配置类】31 个文件 ⇒ ⇒ ⚠ 而 `restore_drill` 那个 `NOT_RUN` 是【写死的常量】⇒ ⇒ ⇒ **⇒ 不能拿它当「没演练过」的证据**）
  >
  > **要你定的一件事**：
  > ⚠ **「mini / MBP 要不要有自己的快照调度」**
  > ① **给 mini 装上快照调度，⚠ 但【同时】按 #61③ 重建发布物**（⚠ ⇒ ⇒ 白名单 12 项 ⇒ 覆盖面与今天一致）
  >    ⇒ ⇒ ⚠ **代价：⚠ 机器级动作 ＋ 改发布链 ⇒ ⇒ 要点头**
  >    ⇒ ⇒ ⚠ **⚠ 而它必须和 #61③ 一起做**（⚠ 否则装上调度就跑的是 8 项旧版）
  > ② **给 mini 装上快照调度，⚠ 先不重建**（⚠ ⇒ ⇒ **静默少备 1 个文件** ⇒ ⇒ **Cursor 的编辑器配置从那一刻起不在备份里**）
  >    ⇒ ⇒ ⚠ **代价：⚠ 机器级动作 ⇒ ⇒ 要点头**（⚠ ⚠ **而这一条我明确不推荐**）
  > ③ **先不装调度，⚠ 只把覆盖度登记在案**（⚠ ⇒ ⇒ **缺口被看得见**，⚠ 而「备份覆盖了什么」从此有数）
  >    ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **③ 只是「知道它缺」，⚠ 而 ① 才是「让它不缺」**）
  > ⇒ ⇒ ⚠ **⚠ 而无论选哪个，⚠ 【恢复演练】都该单独做一次**（⚠ ⚠⚠⚥ **§5.129 订正**：⚠ 2026-10-19 已经做过一次【配置类】的 ⇒ ⇒ ⚠ 而 `NOT_RUN` 是写死的常量 ⇒ ⇒ ⇒ **⇒ 要做的是【按新覆盖度】的全量演练**）
  > ⇒ ⇒ ⚠ **⚠ 与 #70 是同一片**：⚠ #70 问「备份存的是哪棵树」，⚠ 本条问「备份【覆盖了什么】」

- [ ] **72. ⚠⚠⚥ 「恢复演练」有三个记账方 —— 而每天刷新的那一份，⚠ **值是写死的**（⚠ 顺带订正了 #70 / #71 里「从没演练过」那句话）** —— ⚠ **§5.129**（⚠ `measured_from 2026-10-27T18:38:14Z` · 机器 `Mac-mini` · ⚠ 对端读数 `machine_node studio`） · ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**：
  > - ⚠ **① studio** `~/.local/share/work-agent/second-host-backup.json` ⇒ ⚠ **`restore_drill: PASS_CONFIG_FILES_TO_ISOLATED_DIRECTORY`**（⚠ **2026-10-19 22:32 冻结**）
  >   ⇒ ⇒ ⚠ `restored_files: 31` ＋ `restore_directory: /var/folders/…` ⇒ ⇒ ⚠ **那是一次真还原到隔离目录的演练**
  > - ⚠ **② mini** `~/Backups/studio-work-agent/last-sync.json` ⇒ ⚠ **`restore_drill: NOT_RUN`**（⚠ **每日刷新** · `observed_at` = 2026-10-26 19:30）
  > - ⚠ **③ 仓内** `reports/local/ops-inputs/second-host-backup.json` ⇒ ⚠ **`status: CONFIGURATION_RESTORE_VERIFIED`**（⚠ **键名都不一样** · ⚠ 2026-10-19 23:46 冻结）
  > - ⚠ **① ③ 的 `observed_at` 完全一样** ⇒ ⇒ ⚠ **同一次演练的两个投影** ⇒ ⇒ ⚠ **真相是一致的** ⇒ ⇒ ⚠ **而 ② 是异类**
  > - ⚠ **而 ② 那个 `NOT_RUN` 是写死的常量** —— ⚠ `ops/studio/pull-backups.sh` 的 dict 字面量 ＋ `ops/studio/health.py` 的 `.get('restore_drill', 'NOT_RUN')` 默认值 ⇒ ⇒ **两处**
  > ⇒ ⇒ ⚠ **而那份脚本【每天 rsync 完就重写一遍回执】⇒ ⇒ ⇒ ⚠⚠⚥ **【⇒ 唯一被自动化更新的那份回执，⚠ 恰恰是唯一说假话的那份】**
  > - ⚠ **而且没人发现**：⚠ 仓内 ops 汇总的输入表里有 ③、⚠ **没有 ②**；⚠ `ops/studio/health.py` 读的是 ① ⇒ ⇒ ⚠ **② 既不在汇总输入里，⚠ 又只被写它的那份脚本认识**
  >
  > **⚠ 为什么 Agent 没有代改**：
  > ⚠ **改 `pull-backups.sh` 里那个写死的值** ＝ **改运行时** ⇒ ⇒ **需你点头**
  > ⚠ **动任何一份回执文件** ＝ **动机器上的记账** ⇒ ⇒ **需你点头**（⚠ 本波 ⚠ **只读**）
  > ⚠ **跑恢复演练** ＝ **机器级动作** ⇒ ⇒ **需你点头**
  >
  > **要你定的一件事**：
  > ⚠ **「`restore_drill` 这个字段该怎么来」**
  > ① **让它从【演练记录】里读出来**（⚠ ⇒ ⇒ **要么真跑一次，⚠ 要么从①③那两份回执里继承**）
  >    ⇒ ⇒ ⚠ **代价：⚠ 改运行时 ⇒ ⇒ 要点头**
  >    ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **② 只是「知道它假着」，⚠ 而 ① 才是「让它不再说假话」**）
  > ② **先不改，⚠ 只把「这个字段不可信」登记在案**（⚠ ⇒ ⇒ **判据已经能报出它是硬编码的**）
  >    ⇒ ⇒ ⚠ **代价：⚠ 每天还在覆写 ⇒ ⇒ 真相每天被盖一次**
  > ③ **删掉 `restore_drill` 这个字段**（⚠ ⇒ ⇒ **没有这个字段就不会说假话** ⇒ ⇒ ⚠ ⚠ **而【缺字段】现在会被 health.py 的默认值说成 `NOT_RUN`** ⇒ ⇒ ⇒ ⚠ **⇒ 所以 ③ 必须连默认值一起处理**）
  > ⇒ ⇒ ⚠ **⚠ 而无论选哪个，⚠ 【恢复演练】都该单独做一次**（⚠ ⚠⚠⚥ **§5.129 订正**：⚠ 2026-10-19 已经做过一次【配置类】的 ⇒ ⇒ ⚠ 而 `NOT_RUN` 是写死的常量 ⇒ ⇒ ⇒ **⇒ 要做的是【按新覆盖度】的全量演练**）
  > ⇒ ⇒ ⚠ **⚠ 与 #70 / #71 是同一片**：⚠ 那两条问「备份存的是哪棵树」「备份覆盖了什么」，⚠ 本条问「**备份的记账方说的是不是真相**」

- [ ] **73. ⚠⚠⚥ 「模型常驻」有三个记账方 —— 而没有一个在判它（⚠ 而唯一能判的那个面，⚠ 仓内没人读）** —— ⚠ **§5.130**（⚠ `measured_from 2026-10-27T19:45:20Z` · 机器 `Mac-mini` · 对端读数 `machine_node studio`） · ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**：
  > - ⚠ **① 仓内 `ops/studio/health.py`** ⇒ 端点 `:8000/v1/models` ⇒ **清单面** ⇒ 退出码依赖 `node`/`status` ⇒ **`service` 不在退出码里** ⇒ ⇒ **后端挂了也 exit 0**
  > - ⚠ **② 对端 `~/.local/bin/studio-keepwarm.py`** ⇒ ⚠ **仓外孤儿**（⚠ 不在仓内 · 不在发布清单 · 不在备份白名单）⇒ 端点 `:3425/v1/chat/completions` ⇒ 推理面 ⇒ **退出码只有 `[0]`** ⇒ **非零退出码 0 个** ⇒ ⚠ 且它的 `security` 调用**没有超时**
  > - ⚠ **③ launchd `com.local.studio-keepwarm`**（900 秒一次）⇒ 只看退出码 ⇒ ⇒ **上面两条的失败被一起吃掉**
  > - ⚠ **能判常驻的面存在**：`:8000/v1/models/status` ⇒ `loaded`/`loaded_count`/`actual_size`/`last_access` ⇒ 实测 `loaded_count: 3` ⇒ ⇒ **仓内没有任何一处读它**（⚠ 仓内那个读 `loaded` 的探针走的是【MBP 的 omlxcd Unix socket】⇒ ⇒ 覆盖不到 studio 的 `:8000`）
  > - ⚠⚠⚥ **两个面连模型集都不一样**：清单面 **43** 条 ＋ 常驻面 **44** 个 ⇒ 只在常驻面的 `Qwen3-0.6B-4bit` 住在 **`~/.local/share/work-agent/models`** ⇒ ⇒ **那正是 `config/studio.json` 声明的内部基线模型根** ⇒ ⇒ ⇒ **⇒ health 查的那个面看不见仓内声明的模型**
  > - ⚠⚠⚥ **危害（单独验，同一份读数里就有对照组）**：`last_access` 是系统里唯一能回答「谁真的在用这个模型」的字段 ⇒ 保活每 900 秒把它刷成自己的时间戳 ⇒ 而**不在保活名单里**的那个常驻模型（⚠ `Jev-Style-Qwen3.5-2B-Decision-MLX-bf16`）的 `last_access` 是**真实业务时间** ⇒ ⇒ **两类不可比** ⇒ ⇒ ⇒ **⇒ 保活机制抹掉了「模型是不是真的在被用」这个唯一的信号**
  > - ⚠ 另：keepwarm 日志 1306 行 ＝ **1304 ok ＋ 2 error ＋ 0 跳过**；那 2 条 error（⚠ `timed out`）在调度层**完全不可见**
  >
  > **⚠ 为什么 Agent 没有代改**：
  > ⚠ **改 `ops/studio/health.py`** ＝ **改运行时** ⇒ ⇒ **需你点头**
  > ⚠ **动对端那个仓外脚本** ＝ **动机器上的东西**（⚠ 且它不在仓内 ⇒ ⇒ 改了就没人审得了）⇒ ⇒ **需你点头**
  > ⚠ **改 launchd 注册** ＝ **改调度** ⇒ ⇒ **需你点头**
  > ⚠ **触发模型加载/卸载** ＝ **有副作用** ⇒ ⇒ **本波只读那两个面**
  >
  > **要你定的一件事**：
  > ⚠ **「『模型常驻』这件事，要用哪个面来判」**
  > ① **让 health 改查常驻面**（⚠ `/v1/models/status` ⇒ ⇒ 给出 `loaded` ＋ `loaded_count` ＋ `last_access`）⇒ ⇒ **代价：改运行时 ⇒ 要点头**
  >    ⇒ ⇒ ⚠ **而 health 的部署态文件在 `releases/ededb1300e66/` ⇒ ⇒ 改它要连带重建发布物**（⚠ ⇒ ⇒ **与 #61③ 是同一片** ⇒ ⇒ 顺序：清单覆盖入口 → 发新的 → launchd 指过去 → 最后才删旧的）
  >    ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **② 只是「知道它没判」，⚠ 而 ① 才是「让它真的判」**）
  > ② **先不改，⚠ 只把「模型常驻没处在被判」登记在案**（⚠ ⇒ ⇒ 判据已经能报出「health 查的不是常驻面」＋「两个面模型集不一样」）
  >    ⇒ ⇒ ⚠ **代价：还是没人判 ⇒ ⇒ 而保活污染 `last_access` 这件事会继续**
  > ③ **把保活脚本收进仓内**（⚠ ⇒ ⇒ 它现在是仓外孤儿：不在仓内 · 不在发布清单 · 不在备份白名单 ⇒ ⇒ **它坏了没人知道**）
  >    ⇒ ⇒ ⚠ **代价：⚠ 那是个【自包含】脚本（⚠ 钥匙串 ＋ 网关）⇒ ⇒ 要单独审**
  > ⇒ ⇒ ⚠ **而 ① 与 ③ 不该混着做** ⇒ ⇒ **① 是【发布链】那一片（⚠ #61③）· ③ 是【仓外孤儿】那一片（⚠ #67 的同族）**
  > ⇒ ⇒ ⚠ **无论选哪个，⚠ 都该先跑一次判据留下基线读数**（⚠ ⇒ ⇒ 判据已经能报出这些）

- [ ] **74. ⚠⚠⚥ 「推广规则定义点 181 个」是【部分口径】—— ⚠ 而文档实际引用了 **291** 个规则号（⚠ **2026-10-28 订正**：⚠ 原写 272）；⚠ 且「同号两次定义且标题一样」两层体检都看不见（⚠ **2026-10-28 订正**：⚠ **那个洞已经发生了 1 处**）** —— ⚠ **§5.130 顺带实测** · ⚠ **§5.137 补上只读判据** · ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-27` · 机器 `Mac-mini`）：
  > - ⚠ §5.103 的结构体检（`scripts/plan_coverage_probe.py::audit_structure`）数「推广规则定义点」＝ **181 个（唯一 181）· 判定 UNIQUE**
  > - ⚠ 而文档里被【引用】到的规则号是 **291** 个（⚠ **2026-10-28 订正**：⚠ 原写 272 · ⚠ 最大 352）⇒ ⇒ **⇒ 110 个号对这层体检【不可见】**（⚠ **2026-10-28 订正**：⚠ 原写 91）
  > - ⚠ **⚠ 根因**：`RULE_DEF_RE` 只认**一种形状**（`**推广规则第X版**：`）⇒ ⇒ 而 300 号之后的新规则大多是另一种形状（`**推广规则第X版：「标题」**`）⇒ ⇒ ⇒ **⇒ 它们根本不进那个桶**
  > - ⚠ ⚠ **§7 的度量表**（⚠ 机检那张表）写的是「**推广规则定义点 181 个（唯一 181）**」⇒ ⇒ **读起来像「规则总数」** ⇒ ⇒ ⇒ **⇒ 那个数是【部分口径】，⚠ 却被放在声明面上**
  > - ⚠⚠⚥ **⚠ 底下那个洞更实**：⚠ §5.112 的台账只报【同号两说】（⚠ 标题逐字不一致）⇒ ⇒ **同号两次定义、而标题【一样】的** ⇒ ⇒ **两层体检都看不见** ⇒ ⇒ ⇒ **⇒ 「按号找节」找不到唯一的那一条 ⇒ ⇒ 而没人报**
  > - ⚠ ⚠ **实测（⚠ 2026-10-27）：当时没有真重号**（⚠ 53 条该形状的定义点全唯一）⇒ ⇒ **⇒ 当时是【潜伏的洞】，⚠ 不是现存缺陷**
  > - ⚠⚠⚥ **⚠ 2026-10-28 订正（⚠ 自己的结论错了要在同一波里订正）**：⚠ **那个洞【已经发生了 1 处】** —— ⚠ **推广规则第二百八十二版**（⚠ 标题逐字一致）⇒ ⇒ **出现 2 次**（⚠ 行 12995 · 行 13216）⇒ ⇒ ⇒ **⇒ 「按号找节」找不到唯一的那一条** ⇒ ⇒ ⇒ **⇒ 所以它从【潜伏的洞】变成了【现存缺陷】**（⚠ `measured_from 2026-10-28T06:45:00Z` · 机器 `Mac-mini`）
  >   ⇒ ⇒ ⚠ **而 §5.103 与 §5.112 两层体检【都看不见它】**（⚠ 前者不在定义点口径内 · ⚠ 后者查的是「同号【两说】」）⇒ ⇒ **⚠ §5.137 补的只读判据把它报出来了**
  >
  > **⚠ 为什么 Agent 没有代改**：
  > ⚠ **改 §7 那一行的措辞/数字** ＝ **改【声明面】** ⇒ ⇒ **那一整套机检都要重跑** ⇒ ⇒ **且这不是本波的主题**
  > ⚠ **改 `RULE_DEF_RE` 让它认两种形状** ＝ **改判据** ⇒ ⇒ **⚠ 那会动到 §5.103 的定义点计数口径** ⇒ ⇒ **⚠ 而那个口径是被别的合同测试钉着的**
  >
  > **要你定的一件事**：
  > ⚠ **「『推广规则总数』这个数，要怎么对外说」**
  > ① **只改 §7 那一行的措辞**（⚠ 把它明确成「§5.103 口径下的定义点」⚠ 而不是「规则总数」）⇒ ⇒ **代价：改声明面 ⇒ 要点头**
  >    ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **② 只是「知道那个数不全」，⚠ 而 ① 才是「不让它被误读」**）
  > ② **把 `RULE_DEF_RE` 扩成认两种形状**（⚠ ⇒ ⇒ 那个数就接近真实总数了）⇒ ⇒ **代价：改判据 ⇒ ⇒ 动到 §5.103 的计数口径 ⇒ ⇒ 要点头**
  >    ⇒ ⇒ ⚠ **而且要顺带补上「同号两次定义且标题一样」那个洞**（⚠ ⇒ ⇒ 要么让 §5.112 也报它，⚠ 要么让 §5.103 认全形状）
  > ③ **先不改，⚠ 只把「那个数是部分口径」登记在案**（⚠ ⇒ ⇒ 判据已经能报出「被引用 272 vs 定义点 181」）
  >    ⇒ ⇒ ⚠ **代价：§7 的度量表还是会被误读**
  > ⇒ ⇒ ⚠ **而 ① 与 ② 不该混着做** ⇒ ⇒ **① 是【声明面】那一片（⚠ 本仓「不再加门禁」的边界）· ② 是【判据】那一片（⚠ §5.103 的口径）**
  >
  > **⚠ 2026-10-28 补（§5.137 · ⚠ 不需要点头的那一半已经做完）**：
  > - ⇒ ⇒ ⚠ **新只读判据 `scripts/rule_registry_scope_audit.py`**（⚠ 只读 · 非探针 · 不判红 ⇒ ⇒ **探针数仍 13** · ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ **把三个口径并排放进一个读数面**
  > - ⇒ ⇒ ⚠ **今天实测**（⚠ `measured_from 2026-10-28T06:45:00Z` · 机器 `Mac-mini`）：⚠ **定义点 181 · 带标题的号 291 · 带标题的出现 292** ⇒ ⇒ **体检覆盖面 181 / 291 = 62.2% · 逃逸号 110 个**
  > - ⇒ ⇒ ⚠ **而规模与危害分开报**：⚠ **规模**（⚠ 逃逸 110 · ⚠ 号空间空洞 55）· ⚠ **危害**（⚠ **同号同话 1** ⇒ ⇒ **逃逸域里真撞号 0**）⇒ ⇒ ⇒ **⇒ 覆盖面窄【今天无害】**（⚠ 形态 ≠ 危害）
  > - ⇒ ⇒ ⚠ **而对外发布面「部分腐」**：⚠ **声明「推广规则定义点 181 个」对得上** ⇒ ⇒ **但同一行的「章节号 99 个」实测是 132 ⇒ 已腐** ⇒ ⇒ **仓里没有任何一处会报它**
  > - ⇒ ⇒ ⚠ **⇒⇒⇒⇒⇒ ①②③ 仍然等你点头**（⚠ ① 改 §7 措辞 ＝ 改声明面 · ⚠ ② 扩 `RULE_DEF_RE` ＝ 改判据 · ⚠ ③ 什么都不改）⇒ ⇒ **本波【没有替你选】**

- [ ] **75. ⚠⚠⚥ 9 个 job 驱动同一个大脑状态机 —— 而它们跑的是【同一脚本的两份副本】，⚠ 代码根按 job 分裂（⚠ 6 个安装位 ＋ 4 个检出根），⚠ 状态根却只有一个** —— ⚠ **§5.131**（⚠ `measured_from 2026-10-27T20:45:33Z` · 机器 `Mac-mini`） · ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-27` · 机器 `Mac-mini`）：
  > - ⚠ **① 声明面**（⚠ omostation 仓 `.omo/_truth/registry/services.yaml` · 377 条服务 · 常驻族 10 条）⇒ ⚠ **它没撒谎**：⚠ 6 条声明 `runtime_root: install` ⇒ ⇒ 实际就跑安装位 · 间隔 10/10 · 入口 10/10
  > - ⚠ **② 实际面** ⇒ ⚠ **registry 说 `enabled: false` 的 4 条，⚠ 实际全都加载着**（⚠ `com.l4.resident.orchestrator` 此刻有活 PID）⇒ ⇒ ⚠ 而它们 `disabled_reason` 点名的那个替身 `com.omostation.resident-daemon` **plist 不存在 · launchctl 命中 0** ⇒ ⇒ ⇒ **两个面同时错**
  > - ⚠ **③ 代码面** ⇒ ⚠ 6 个 job 跑 `~/.local/opt/omostation`（⚠ **detached HEAD** `1e78c25b`）· 4 个跑 `~/Workspace`（⚠ `main` `8b82357b`）⇒ ⇒ ⚠ **两个根差 21 个提交** ⇒ ⚠ **`projects/omo` 子模块同一个 gitlink `980b9cb`，⚠ 而检出根那份脏 24 处**（⚠ 含 `src/omo/resident/`）
  > - ⚠ **④ 守卫面** ⇒ ⚠ cron 每天 08:37 跑 `anchor-install-root.sh --check` ⇒ ⚠ 日志写着「**锚点落后 ? 个提交**」＋「**常驻族在跑旧代码**」⇒ ⇒ ⚠ **它只报不修，⚠ 而它连落后几个提交都数不出来**（⚠ 目标 SHA 不在安装位仓里 ⇒ `rev-list` 失败 ⇒ 写 `?`）
  > - ⚠⚠⚥ **危害（单独验）**：⚠ 守卫脚本自己的注释写着「不重锚则常驻族 6 条服务会**静默跑旧代码**」⇒ ⇒ ⚠ **这句话现在是真的** ⇒ ⇒ ⚠ 危害不是「可能会发生」，⚠ 是「已经在发生，⚠ 只是没人看」
  > - ⚠ **旁证**：⚠ 那 4 个「声明禁用却加载着」的 plist，⚠ mtime 是 **2026-09-21**（⚠ orchestrator 是 2026-10-17）⇒ ⇒ **早于** registry 里那条禁用决定（⚠ `TASK-F54F176A, 2026-09-28`）⇒ ⇒ ⇒ 与「建好之后一直没卸载」一致（⚠ mtime 只是旁证）
  > - ⚠ **关键**：⚠ **代码根分裂了，⚠ 状态根没分裂** ⇒ ⇒ 10 个 job 的状态根只有一个（`~/Workspace`）⇒ ⇒ ⇒ **同一个状态机被两份差 21 个提交的代码驱动，⚠ 而其中一份还是脏的**
  > - ⚠ **顺带**：⚠ 两个根的 `projects/omlxc` 子模块**钉在不同 commit**（⚠ `dff3abfe` vs `af4a4afa`）⇒ ⇒ 那是 **W0-5** 那笔 gitlink 债；⚠ 而 registry 里 **46** 条服务声明的 `config_source` 在这台机上不存在 ⇒ ⇒ 「声明了但文件不在」是常态 ⇒ ⇒ **所以「替身不在」必须靠【点名】来钉**
  >
  > **⚠ 为什么 Agent 没有代改**：
  > ⚠ **改 launchd 注册**（⚠ 启停那 4 个 job）＝ **改调度** ⇒ ⇒ **需你点头**
  > ⚠ **重锚安装位**（⚠ `checkout --detach`）＝ **改检出** ⇒ ⇒ **需你点头**
  > ⚠ **改 cron**（⚠ 把 `--check` 换成真重锚）＝ **改调度** ⇒ ⇒ **需你点头**
  > ⚠ **改 registry 里那 4 条 `enabled`** ＝ **改另一个仓的声明面** ⇒ ⇒ **需你点头**
  > ⚠ **改 omostation 仓的脚本** ＝ **改另一个仓** ⇒ ⇒ 改了就没人审得了 ⇒ ⇒ **本波只读**
  >
  > **要你定的一件事**：
  > ⚠ **「这 10 个 job 到底该跑哪份代码」**
  > ① **全部切到检出根**（⚠ 取消那 6 条的 `runtime_root: install` ⇒ ⇒ 三个面一致）⇒ ⇒ **代价：改另一个仓的 registry ＋ 改 plist ⇒ ⇒ 要点头**
  >    ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **② 只是「知道它分裂」，⚠ 而 ① 才是「让它不分裂」**）
  >    ⇒ ⇒ ⚠ **但那要先解决 W0-5 那笔 gitlink 债**（⚠ `projects/omlxc` 两个根钉在不同 commit ⇒ ⇒ 切过去之前得先对齐）
  > ② **全部切到安装位**（⚠ 那 6 条已经在了 ⇒ ⇒ 改那 4 条 + 让检出根那份脏的子模块先干净）⇒ ⇒ **代价：改 plist ⇒ ⇒ 要点头；⚠ 且安装位是 detached ⇒ ⇒ 还得把重锚自动化接上**
  > ③ **先不改，⚠ 只把「它分裂」登记在案**（⚠ ⇒ ⇒ 判据已经能报出：代码根 2 种 · 状态根 1 种 · 安装位 detached 且落后数不出来 · 守卫在报警但没人看）
  >    ⇒ ⇒ **代价：危害继续**（⚠ 那 6 个服务继续跑旧代码，⚠ 而告警出口是一个没人看的日志）
  > ⇒ ⇒ ⚠ **而 ① 与 ② 不该混着做** ⇒ ⇒ **① 是【改另一个仓的声明面】· ② 是【改调度】**
  > ⇒ ⇒ ⚠ **无论选哪个，⚠ 都该先跑一次判据留下基线读数**（⚠ ⇒ ⇒ 判据已经能报出这些）

- [ ] **76. ⚠⚠⚥ 「方案产生」这个判据只认【文件名】—— 而最近几波的行动项只引【小节号】⇒ ⇒ 守卫的覆盖面比它自称的窄** —— ⚠ **§5.132**（⚠ `measured_from 2026-10-27T22:10:31Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-27` · 机器 `Mac-mini`）：
  > - ⚠ **① 守卫的自述**：它写「**N 条方案待办全部可达**」⇒ ⇒ 而 N = **它认成「方案产生」的那批** ⇒ ⇒ ⚠ **改之前实测 40**（⚠ 总条目 **81** · 未完成 **60**）⇒ ⇒ ⚠ **零批准那半做完之后**：**45**（⚠ 总条目 **83** · 未完成 **60** · 已完成 **23** · ⚠ `measured_from 2026-10-27T23:39:22Z` · ⚠ 机器 `Mac-mini`）
  > ⇒ ⇒ ⇒ ⚠ **⚠ 稳定的那个数是【宽 15 条】**（⚠ 绝对数会随别的会话完成条目而变 ⇒ ⇒ 本波测量期间 **#18** 与 **#20** 先后完成 ⇒ ⇒ 「挂着 61 → 60 → 59」）
  > ⇒ ⇒ ⇒ ⇒ **⇒⇒⇒⇒ 而【守卫覆盖 44 · 挂着 59 ⇒ ⇒ 宽 15 条】这件事一分钟没变**
  > - ⚠ **② 根因**：`scripts/plan_coverage_probe.py::parse_action_items` 判「方案产生」= **正文含方案文档的文件名** ⇒ ⇒ 而 **13 条**（⚠ **改之前**的数）挂着的行动项**只引小节号** ⇒ ⇒ ⇒ **不被漏项检查覆盖** ⇒ ⇒ ⇒ ⚠ **零批准那半做完之后 ⇒ ⇒ 剩 8 条**（⚠ **#71–#75 已补上文件名** ⇒ ⇒ 剩下的就是 **#62–#69**）
  > - ⚠ **③ 危害（单独验）**：把 **#75** 从 §9 声明行拿掉 ⇒ ⇒ **守卫的 verdict 仍是 `CONSISTENT`** ⇒ ⇒ ⇒ 「看得见的」也能悄悄掉下去
  > - ⚠ **④ 根因会自己长大**：**每一波**新写的行动项只要不引文件名 ⇒ ⇒ 覆盖面就缩一截 ⇒ ⇒ ⇒ **⇒⇒⇒ 「越新的行动项越没人管」**
  > - ⚠ **⑤ 你的行动页上少了 15 条待办**（⚠ 其中 8 条是 #62–#69 ⇒ ⇒ 它们**是**方案产生的，⚠ 只是守卫认不出）
  >
  > **要你定的一件事**（⚠ **改判据 ⇒ ⇒ 要点头**）：
  > ⚠ **「『方案产生』这个判据，要不要扩成也认【本方案真实存在的小节号】的引用」**
  > ① **扩**（⇒ ⇒ 守卫自己认得 ⇒ ⇒ 以后新写的条目自动被覆盖）⇒ ⇒ **代价：它会要求 #62–#69 八条也上 §9 行动页**（⚠ 而那八条现在页上没有）
  >    ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **② 只是「知道它漏」**，⚠ **而 ① 才是「让它不漏」**）
  > ② **不扩**（⚠ 保持现状）⇒ ⇒ **代价：覆盖面继续缩** ⇒ ⇒ ⇒ 而每一波的行动项都会落在保护之外
  > ⇒ ⇒ ⚠ **本波只登记，不执行**（⚠ 改 `plan_coverage_probe` 的判定逻辑 = **改门禁面** ⇒ ⇒ 需你点头）
  > ⇒ ⇒ ⚠ **零批准的那半已经做完**：**#71–#75 五条的正文补上了方案文档文件名** ⇒ ⇒ 立即被现有守卫覆盖（⚠ 且守卫仍然绿）

- [ ] **77. ⚠⚠⚥ MBP 上的本地全量是【红的】—— 而根因不是本波：MBP 的 `git submodule add` 对一个【单文件本地仓】要 **2 分 23 秒** ⇒ ⇒ §5.131 那波那个夹具的 **30 秒**超时【必然】超时 ⇒ ⇒ 22 条 error** —— ⚠ **§5.131**（⚠ `measured_from 2026-10-27T23:53:50Z` · 机器 `Mac-mini` · ⚠ 对端读数 `machine_node studio`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-27` · 机器 `Mac-mini` · ⚠ 对端读数 `machine_node studio`）：
  > - ⚠ **① 现象**：MBP 上 `python -B -m unittest discover -s tests -p 'test_*.py'` ⇒ ⇒ **22 个 error**（⚠ skipped 7）⇒ ⇒ ⚠ **全部在 `test_resident_tick_audit.TestAuditIntegration`** ⇒ ⇒ ⚠ **同一个 traceback 根** ⇒ ⇒ ⇒ **⇒ 不是 22 个独立问题，是 1 个**
  > - ⚠ **② 根因**：那个夹具的 `_git` 超时是 **30 秒** ⇒ ⇒ 而 MBP 上一个**单文件本地仓**的 `git submodule add` 实测 **2 分 23 秒**（⚠ `measured_from 2026-10-27T23:53:50Z` · ⚠ 对端读数 `machine_node studio`）⇒ ⇒ ⇒ **⇒ 必然超时** ⇒ ⇒ ⇒ **⇒⇒⇒ 而 mini 上同一份代码 2851 全绿**
  > - ⚠ **③ 与本波无关**（⚠ 三条硬证据）：⚠ ① 本波**一个字没碰** `tests/test_resident_tick_audit.py` / `scripts/resident_tick_audit.py` / `scripts/_bounded_read.py`（⚠ `git diff` 空）⚠ ② mini 上同一份代码全绿 ⚠ ③ 22 条 error **同一个根**
  > - ⚠ **④ CI 绿**：⚠ GitHub runner 上快 ⇒ ⇒ 绿 ⇒ ⇒ **⇒ 所以这道红只咬【本地慢机器】** ⇒ ⇒ ⚠ **「两机都绿」这句话在 MBP 上现在不成立**
  >
  > **要你定的一件事**：
  > ① **查 MBP 的 git 为什么这么慢**（⚠ **2 分 23 秒**做一个单文件本地克隆 ⇒ ⇒ **这本身就不正常**）⇒ ⇒ ⚠ **属于机器级排查 ⇒ ⇒ 要点头**
  > ② **只放宽夹具超时**（⚠ 30 → 180 秒）⇒ ⇒ ⚠ 代价：MBP 的全量会变成【几十分钟】⇒ ⇒ ⚠ 但它至少是绿的
  > ③ **先不动**（⚠ 记录在案）⇒ ⇒ ⚠ 代价：MBP 本地全量一直红 22 条
  > ⇒ ⇒ ⚠ **我倾向 ①**（⚠ ② 只是把症状按住，⚠ 而 2:23 做一个本地克隆**本身就不正常** ⇒ ⇒ 真因不查，⚠ 下一个依赖 git 的夹具还会撞同一堵墙）
  > ⇒ ⇒ ⚠ **本波只登记，不执行**（⚠ 改夹具超时 = 改 §5.131 那波的测试；⚠ 查 MBP 的 git = 机器级）
- [ ] **78. ⚠⚠⚥「外来章节号必须带来源标注」那条规则【从来没看过用户入口文件】—— 而入口文件里有一个**真洞**：`AGENTS.md` 台账里裸写的 `§5.92`（⚠ 它其实是 `Studio §5.92`）—— ⚠ **§5.133**（⚠ `measured_from 2026-10-28T00:40:43Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-28` · 机器 `Mac-mini`）：
  > - ⚠ **① 现象**：守卫的 §5.116 / §5.117 **只读方案文档自己** ⇒ ⇒ 入口文件（⚠ `AGENTS.md` 台账 ＋ `tasks/USER-ACTIONS.md` 行动页）**从来没被扫过** ⇒ ⇒ 实测入口文件里 **12 条**外来章节号引用，⚠ **守卫一条都看不见**
  > - ⚠ **② 那 12 条的三桶**（⚠ **判据认不出 ≠ 没标注**）：**1** 条合规（⚠ `蓝图 §2.2`）· **6** 条**指名了来源但不在守卫那份名单里**（⚠ `docs/WISP-CUTOVER.md`）· **5** 条**候选**（⚠ 连来源形状都没有）
  > - ⚠ **③ 真洞只有 1 条**：`AGENTS.md` 台账那一行裸写着 `§5.92` ⇒ ⇒ 而本方案的 `§5.x` 序列是 **5.0–5.88 ⇒ 5.94–5.132** ⇒ ⇒ **本方案没有 Studio §5.89–§5.93**（⚠ 其中 `§5.92` 经方案文档 11686 / 11750 行可证是 `Studio` 那一族的号）⇒ ⇒ **同一行里 `§5.95`（本方案的）与 `§5.92`（Studio 的）混着写** ⇒ ⇒ 读者按号找节 ⇒ ⇒ **落空**（⚠ 本方案里没有 Studio §5.92）
  > - ⚠ **④ 另 4 条候选不是洞**：⚠ 1 条是占位号 `§5.900`（⚠ 该放反引号）· 1 条是反例句（⚠ 「不能假设有 `§12`」）· 2 条的来源名在**上一行**（⚠ 不合「紧邻」）
  > - ⚠ **⑤ 假红的根因在判据侧，不在文档侧**：守卫那份 `FOREIGN_SECTION_SOURCES` **只有 5 个条目** ⇒ ⇒ **清单落后于现实** ⇒ ⇒ **直接把规则扩到外部文件会立刻得到约 10 条假红**
  >
  > **要你定的一件事**：
  > ① **只报数，⚠ 不改守卫那份名单**（⚠ 本波已这么做）⇒ ⇒ **代价**：那条规则**仍然看不见入口文件**（⚠ 但现在**有读数**了）
  > ② **把守卫那份来源名清单补齐**（⚠ 加 `docs/WISP-CUTOVER.md` 等）⇒ ⇒ **代价**：⚠ **那是改判据** ⇒ ⇒ **要点头**
  > ③ **把 §5.116 那条规则正式扩到外部文件**（⚠ `AGENTS.md` ＋ `tasks/USER-ACTIONS.md`）⇒ ⇒ **代价**：⚠ **必须先做 ②**，⚠ 否则 **约 10 条假红**
  > ⇒ ⇒ ⚠ **我倾向 ① 先落地（⚠ 本波已做），⚠ 然后 ②③ 一起做**（⚠ ② 与 ③ 有先后依赖 ⇒ ⇒ **单独做 ③ 必假红**）
  > ⇒ ⇒ ⚠ **另有一件顺带的事（⚠ 危害低，⚠ 不急）**：`AGENTS.md` 台账里那个占位号 `§5.900` **该放反引号**（⚠ 反引号内才算字面量）⇒ ⇒ ⚠ **而 `§5.92` 那个真洞该补上来源标注**（⚠ 写成 `Studio §5.92`）⇒ ⇒ ⚠ **⚠ 但共享主检出此刻处于索引冲突未合并状态 ⇒ ⇒ ⇒ 本波一个字没碰那个台账**
  > ⇒ ⇒ ⚠ **本波只登记，不执行**
- [x] **93. ✅ **2026-10-30 已执行**：同一个量在方案文档里被声明了 **6** 次，而判据一道都看不见 —— ⚠ **一条只读判据的【实物主语】锚点族 ＋ 合同测试 ＋ 变异层** —— ⚠ **§5.148**（⚠ `measured_from 2026-10-30T11:06:11Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-30T11:06:11Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64` · `machine_node Mac-mini`）：
  > - ⚠ **① 现象**：「资产注册表的条数」在方案文档里被声明了 **6** 次（⚠ §3.2 · §4.4 · §4.9 · §10 · §11）⇒ ⇒ **全是 23** ⇒ ⇒ 而实测是 **26** ⇒ ⇒ ⇒ ⇒ **六处全腐**
  > - ⚠ **② 同族还有四处**：跨线端口索引（12 → 21）· bot 池（4 → 7）· 规格字段为空（8 → 2）· 没有观测时间（7 → 1）
  > - ⚠ **③ 而仓内另一份声明是对的**（⚠ `docs/DOC-LAYERS.md` 写 **26 / 21**）⇒ ⇒ **声明面内部矛盾** ⇒ ⇒ 而判据只认那一册 ⇒ ⇒ ⇒ **这道矛盾永远看不见**
  > - ⚠ **④ 教科书案例**：§4.4 那句「**5 台 bot 完全不在表内**」⇒ ⇒ 实测 bot 池 **7** 台**全部在表内** ⇒ ⇒ ⚠ **§5.40 那波订正了 §3.2，却没订正 §4.4**
  > - ⚠ **⑤ 为什么判据看不见**：§5.146 那轮的 **6** 个锚点只认「N 项资产」这类形状 ⇒ ⇒ 「以实物为主语」的声明（⚠ 文件路径 · 字段名）**一道都不在射程里**
  > - ⚠ **⑥ ✅ 2026-10-30 已交付**（⚠ §5.148 波 · 按 2026-10-28 的授权「按最优解处理」自决并记录）：⚠ **① 新增【实物主语】锚点族**（⚠ `SOURCE_ANCHORS` · ⚠ **6** 个形状 · ⚠ 单独成表不并进 `ANCHORS`）⇒ ⇒ **② 把 §3.2 的历史订正说明拆成表下脚注**（⚠ 带着「原先」⇒ ⇒ 整格被当历史 ⇒ ⇒ 同格的现役声明会跟着被吃掉）⇒ ⇒ **③ 逐条订正 7 处腐声明**（⚠ §3.2 / §4.4 / §4.9 / §10 / §11）⇒ ⇒ **④ §5.141 那波的老读数不许改**（⚠ 当时确实是真的 ⇒ ⇒ 改它就是篡改历史）
  > - ⚠ **⑦ 复验**：⚠ 合同测试 **73** 项（⚠ 65 ＋ 8）· ⚠ 变异 **42/42**（⚠ 30 ＋ 12 · ⚠ **0 等价 · 0 崩溃型**）· ⚠ 方案文档面 ① **6 行全对得上** · ⚠ 在册文档读数**一字未变**
- [x] **94. ✅ **2026-10-30 已执行**：判据的【射程】是隐式的 —— 手工指错一册，它会拿错的实物去对账 —— ⚠ **一册【在册声明面清单】 ＋ 射程外的册【拒判】 ＋ 射程体检** —— ⚠ **§5.149**（⚠ `measured_from 2026-10-30T12:04:19Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-30T12:04:19Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64` · `machine_node Mac-mini`）：
  > - ⚠ **① 现象**：⚠ 把判据指向仓内每一册 Markdown ⇒ ⇒ 只有 **6** 册被锚点认领 ⇒ ⇒ 而判据**从来没有被指向过**其中 **4** 册 ⇒ ⇒ **第三个声明面（`AGENTS.md`）从来没被走过**
  > - ⚠ **② 那 4 册一旦被指向 ⇒ ⇒ 报出 4 处红 / 破 ⇒ ⇒ 逐条查过 ⇒ ⇒ 0 处是真腐**：⚠ `.omo/STATE.md`（**越权认领** · 两句根本不是资产条数）· ⚠ `AGENTS.md`（**历史引用**）· ⚠ `tasks/PROGRESS.md`（**过程记录**）· ⚠ `tasks/USER-ACTIONS.md`（**完成记录里引用的旧值**）
  > - ⚠ **③ 而第三册里真有一处真腐**（⚠ 判据当时够不着 ⇒ ⇒ 只报不判）：⚠ `AGENTS.md` 的运维清单那一行写着 bot 池 **4** ⇒ ⇒ 而实物是 **7** ⇒ ⇒ **真腐**
  > - ⚠ **④ ✅ 2026-10-30 已交付**（⚠ §5.149 波 · 按 2026-10-28 的授权「按最优解处理」自决并记录）：⚠ **① 射程显式化**（⚠ `DECLARED_SURFACES` **3** 册 ＋ `NON_SURFACES` **3** 册 ＋ 逐册写明理由）⇒ ⇒ 指向不在册的一册 ⇒ ⇒ **拒判**（⚠ `doc.state = OUT_OF_SCOPE`）⇒ ⇒ **② 锚点补【主语】**（⚠ `asset_total` 加 `context`）⇒ ⇒ **③ 射程体检 `survey()`**（⚠ 只读扫全仓 ⇒ ⇒ 报「漏登记的一册」⇒ ⇒ 只报不判）
  > - ⚠ **⑤ 一个反向发现**（⚠ **同一个量不许分叉成两个锚点**）：⚠ bot 池那个量本可以再开一个锚点 ⇒ ⇒ **但那与 `bots_fleet_len` 是同一个量** ⇒ ⇒ 两个锚点＝两份实现 ⇒ ⇒ ⇒ **改文档去说那个认得的形状**（⚠ 形状是实现细节 · 量不许分叉）⇒ ⇒ 只为**真正的新量**（⚠ `nodes`）开一个新锚点
  > - ⚠ **⑥ 复验**：⚠ 合同测试 **92** 项（⚠ 73 ＋ 19）· ⚠ 变异 **52/52**（⚠ 42 ＋ 10 · ⚠ **0 等价 · 0 崩溃型**）· ⚠ **3** 个在册声明面面 ① 全 `INTACT` · ⚠ 射程外的 **3** 册全部拒判 · ⚠ 全量 **3658** 项 OK（skipped=7）· ⚠ 守卫 exit 0
  > - ⚠ **⑦ 遗留**：⚠ 面 ② 仍报着若干「没人认领的条数声明」（⚠ **不可判 ≠ 没坏**）⇒ ⇒ 其中 USER-ACTIONS **#91** 那一条要等 **#91** 结项才会消失
- [x] **95. ✅ **2026-10-30 已执行**：一个 launchd 自己读得动、Python 读不动的 plist，让整条规划链的读数全灭 —— ⚠ **一条共享读法 ＋ 三态不许折 ＋ 不许崩 ＋ 不许写盘** —— ⚠ **§5.150**（⚠ `measured_from 2026-10-30T13:17:01Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 现象**：⚠ 13 个探针全跑 ⇒ ⇒ `planning_probe.py` 在真机上崩（⚠ `ExpatError: XML declaration not well-formed: line 1, column 14`）⇒ ⇒ **整条规划链的读数全灭** ⇒ ⇒ 而它**没有任何调度** ⇒ ⇒ 崩了完全静默
  > - ⚠ **② 根因**：⚠ `~/Library/LaunchAgents/com.local.studio-bridge.plist` 的前 3 行有三处**不带引号**的写法 ⇒ ⇒ **Apple 接受**（⚠ `plutil -lint` = OK · ⚠ `state = running` · ⚠ `pid = 48132`）⇒ ⇒ **expat 不接受** ⇒ ⇒ **41 个 plist 里只有这 1 个是那个形状** ⇒ ⇒ 而仓内 **6 处** `plistlib.load` 里**只有 `planning_probe.py` 那处会崩**（⚠ 它写的是 `except (OSError, ValueError)` ⇒ ⇒ 挡不住 `ExpatError`）
  > - ⚠ **③ 修法**：⚠ 新增 `scripts/_plist_reader.py`（⚠ 唯一真源）⇒ ⇒ **仓内 6 处调用点全改走它** ⇒ ⇒ 归一化**只在内存里做**（⚠ 盘上那一件一个字都不动）⇒ ⇒ 三态（`OK`/`MISSING`/`UNREADABLE`）不许折 ⇒ ⇒ 读不动不抛 ⇒ ⇒ 合同测试 **13** 项 ＋ 变异层 `s5146` **14** 点
  > - ⚠ **④ 边界**：⚠ **没有改那个 plist、没有改 launchd 注册、没有碰 runtime**（⚠ 那些要单独授权）⇒ ⇒ **那一件在盘上仍是那个形状** ⇒ ⇒ 本仓改的只是**读法**
  > - ⚠ **⑤ 顺带订正**：⚠ AGENTS.md 的「五十四层、**874** 个变异点」⇒ ⇒ 实测（⚠ AST 数 `origin/main` 的 harness）**五十四层、884 个** ⇒ ⇒ **874 是 §5.149 那波加的 10 点之前的数 ⇒ ⇒ §5.149 当时漏登记了** ⇒ ⇒ 本波订正为「五十五层、**898** 个变异点」
  > - ⚠ **⑥ 复验**：⚠ 合同测试 **107** 项 OK · ⚠ 变异 **148** 点全被抓住（⚠ 12 层 · ⚠ 锚点失配 **0**）· ⚠ 只读面 **严格 27 · 宽松 27 ⇒ 差集归零**（⚠ ⇒ **#88 达成**）
- [ ] **96. ⚠⚠⚥ 声明面里还有【没人认领的量】—— ⚠ 判据的射程之外的东西会腐，而连 `survey()` 都看不见它** —— ⚠ **§5.150**（⚠ `measured_from 2026-10-30T13:17:01Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ 订正 AGENTS.md 时发现「变异 harness 的层数/点数」这个量**没人核** ⇒ ⇒ 声明 **874** · 实物 **884**（⚠ `origin/main` 的 harness 用 AST 数）⇒ ⇒ 腐了 **10** 点而**没有人发现**
  > - ⚠ **② 为什么没人发现**：⚠ §5.149 波把 AGENTS.md 认作第三个声明面并建了 `DECLARED_SURFACES` / `NON_SURFACES` ＋ `survey()` ⇒ ⇒ **但那个机制只认领「资产条数」那一族量** ⇒ ⇒ **层数/点数根本不在射程内** ⇒ ⇒ **连 `survey()` 也看不见它** ⇒ ⇒ ⚠ **一个判据的判据也有射程**
  > - ⚠ **③ 要你点头的**：⚠ **给判据扩射程**（⚠ 把「层数/点数」这类【仓内可数出来的量】纳入认领）⇒ ⇒ **那是改判据 ⇒ ⇒ 要点头** ⇒ ⇒ ⚠ ⚠⚥ **同一个量不许分叉成两个锚点**（⚠ 推广规则）⇒ ⇒ ⇒ **扩的时候必须一个量只留一个锚点**
  > - ⚠ **④ 危害**：⚠ **低**（⚠ 那是仓内的登记数，不是运行时读数）⇒ ⇒ ⚠ **但它说明「射程之外就没人管」这件事本身需要一个机制**
  > - ⚠ **⑤ 本波做了什么**：⚠ **只把那个数订正了**（⚠ 874 ⇒ 898）⇒ ⇒ ⚠ **没有动判据**（⚠ 改判据要点头）⇒ ⇒ ⚠ **这一条留给下一波**
- [ ] **97. ⚠⚠⚥ CI 的真闸是合同测试，而其中 **6** 条 native 断言【一次都没跑过】—— ⚠ 闸的覆盖面是个【分母不明】的数** —— ⚠ **§5.151**（⚠ `measured_from 2026-10-30T14:20:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ `tests/test_studio_native_benchmark.py` 的 `NativeFixtures` **6 条** ⇒ ⇒ **CI 上恒跳过**（⚠ 它要环境变量 `STUDIO_BENCH_WORKSPACE` ＋ **严格 3.13** ⇒ ⇒ 而 **CI 的工作流一个环境变量都没设**）⇒ ⇒ CI 那一步是 `OK (skipped=6)` ⇒ ⇒ **「全绿」里没有它们**
  > - ⚠ **② 但它们不是坏的**：⚠ mini 上补齐条件（⚠ `~/Workspace/projects/omlxc/.venv/bin/python3.13` ＋ ⚠ `STUDIO_BENCH_WORKSPACE=~/Workspace`）⇒ ⇒ **16/16 全过** ⇒ ⇒ **是没人给条件，不是写坏了**
  > - ⚠ **③ 照 AGENTS.md 原来那条命令跑 ⇒ ⇒ 不是跳过、是报错**（⚠ PATH 上那个 `python3.13` 没装依赖 ⇒ ⇒ 真因被 `except Exception: raise SafeFailure(...) from None` 吞掉 ⇒ ⇒ 报成 `NATIVE_IMPORT_OR_API_CONTRACT_FAILED`）⇒ ⇒ **文档给的那条路是错的**
  > - ⚠ **④ 本波已交付**：⚠ **只读判据** `scripts/skip_surface_audit.py`（⚠ 枚举每一个 skip 面 ＋ 两态不许折）⇒ ⇒ **登记表**（⚠ 新增一个面 ⇒ CI 红 ⇒ 必须先登记）⇒ ⇒ **合同测试 20 项**（⚠ 夹具 8 种形状）⇒ ⇒ **变异层 `s5147` 12 点 · 12/12 全被抓住**⇒ ⇒ **AGENTS.md 已改成事实**（⚠ 明说这 6 项不在 CI 闸内 ＋ 给可复现三件套）
  > - ⚠ **⑤ 还没定的一件事**：⚠ **那 6 条到底在不在闸上**
  >   - ⚠ **① 接受它不在闸内**（⚠ 当集成套件 ⇒ ⇒ 每次发布前在 mini 上手动跑一遍 ⇒ ⇒ **留痕要有人做**）
  >   - ⚠ **② 给它造一个 CI 形态的 fixture**（⚠ `load_native` 要真源码 ⇒ ⇒ CI 里得有一份最小可用的 omlxc/aetherforge 副本 ⇒ ⇒ **维护成本 ＋ 漂移风险**）
  >   - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ ② 解决的是「让 CI 也跑」；⚠ ① 解决的是「别假装它在跑」—— ⚠ 而**分母不明**这件事本波已经治好：⚠ **现在仓里说得清哪些不在闸上**）
  > - ⚠ **⑥ 危害**：⚠ **中**（⚠ 不是假绿 —— ⚠ 断言本身是对的、也真跑得动；⚠ 但「CI 全绿」这句话**不包含它们** ⇒ ⇒ 而仓内的契约表按 **mini 为基准** ⇒ ⇒ 那 6 条一旦漂了，⚠ **CI 不会响**）
- [ ] **98. ⚠⚠⚥ MBP 上有 **11** 项合同测试是红的 —— 而从来没人跑过 MBP 的全量** —— ⚠ **§5.151**（⚠ `measured_from 2026-10-30T14:45:00Z` · 机器 `mbp`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ MBP 上跑全量（⚠ **3691** 项）⇒ ⇒ **3 failures ＋ 8 errors** ⇒ ⇒ 全在 `tests/test_model_gateway_probe`（⚠ **10** 项）＋ `tests/test_compute_capability_probe`（⚠ **1** 项）
  > - ⚠ **② 归因已证**：⚠ 在 **`origin/main`（`a215771`）** 上**逐项复现** ⇒ ⇒ **不是本波引入的** ⇒ ⇒ **是既有账**
  > - ⚠ **③ 为什么一直没人看见**：⚠ CI 只在 **CI 形态**上跑（⚠ ubuntu ＋ Python 3.13 ＋ **没有那台机的状态**）⇒ ⇒ 而那些断言读的是**那台机的已装模块与注册表** ⇒ ⇒ **换台机器就不成立** ⇒ ⇒ ⚠ 而**从来没人跑过 MBP 的全量**（⚠ 历次双机复验只跑**单个模块**；⚠ §5.150 波跑的是 `tests.test_planning_probe`）
  > - ⚠ **④ 危害**：⚠ **中**（⚠ 那些断言本身是对的、⚠ 也没假绿；⚠ 但 **「MBP 上全绿」这句话从来没成立过** ⇒ ⇒ 而仓内的契约表按 **mini 为基准** ⇒ ⇒ **那台机的真实状态没人守**）
  > - ⚠ **⑤ 要你定的一件事**：⚠ **「MBP 上那 11 项红，要不要修」**
  >   - ⚠ ① **修**（⚠ 要看那台机上的已装模块／注册表与契约表**哪边对得上** ⇒ ⇒ **改仓内还是改机器要先定** ⇒ ⇒ **改运行时 ⇒ ⇒ 要点头**）
  >   - ⚠ ② **改成【按机器显式声明】**（⚠ 那些断言本来就只在某一台机上成立 ⇒ ⇒ 该像 `test_agents_md_contracts` 那样**在另一台上显式跳过并写明理由** ⇒ ⇒ **而不是红着** ⇒ ⇒ **这是仓内改动 ⇒ ⇒ 也要点头**）
  >   - ⚠ ⇒ ⇒ ⚠ **我倾向 ②**（⚠ ① 要动那台机的运行时状态；⚠ ② 是仓内改动 ⇒ ⇒ **而且它把「不可判」如实说出来** ⇒ ⇒ 符合「不可判不许折成通过」）
- [ ] **99. ⚠⚠⚥ 同一个数有【三份副本】，机器只核一份 —— ⇒ 哪一份要跟着订正、哪一份必须保持原样，目前全靠人记** —— ⚠ **§5.152**（⚠ `measured_from 2026-10-30T16:20:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ bot 池台数这一个数在方案文档里有 **3 份** —— ⚠ **① 机检标签**（⚠ 当前口径区 · ⚠ **机器核这一份**）· ⚠ **② §7 的读数列**（⚠ 当前口径区 · ⚠ **人读这一份**）· ⚠ **③ §5.85 过程记录里的 mini / mbp 值对表**（⚠ **记的是 2026-10-25 当时的数** ⇒ ⇒ **不该跟着改**）
  > - ⚠ **② 本波真的差点犯这个错**：⚠ 订正真腐时 ⚠ **把 ③ 也一起改了** ⇒ ⇒ **那等于篡改历史**（⚠ §5.82：只扫当前口径区 ⇒ 过程记录记的是「当时」）⇒ ⇒ ✅ **已回退**（⚠ 回退后守卫仍 exit 0）
  > - ⚠ **③ 为什么值得单列一条**：⚠ **机器只核 ①** ⇒ ⇒ ② 只能靠人（⚠ 本波 ② 也一起腐了 ⇒ **说明它会腐**）⇒ ⇒ ③ **必须不动**（⚠ 动它就是造假）⇒ ⇒ ⇒ ⚠⚠⚥ **⇒ 「哪一份归哪一类」这件事必须有一层登记，否则每个订正动作都是在赌**
  > - ⚠ **④ 要你点头的**：⚠ **副本归属要不要进判据**
  >   - ⚠ ① **先只在文档里写清三份副本的分工**（⚠ 不加工具 ⇒ ⇒ 零风险；但下一次订正还得靠人记）
  >   - ⚠ ② **给判据加一层「副本归属」登记**（⚠ 哪一份跟订正 / 哪一份必须原样 ⇒ ⇒ **改判据 ⇒ ⇒ 要点头**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ ② 的价值在第二次、第三次订正时才兑现；⚠ 而本波已经证明**人会赌错**，所以 ② 的长期价值是真实的 —— ⚠ **但它属于改判据**）
  > - ⚠ **⑤ 危害**：⚠ **中**（⚠ ② 那份不核 ⇒ ⇒ 它的腐只能靠人眼发现；⚠ ③ 那份若被误改 ⇒ ⇒ **历史被改写** ⇒ ⇒ 而**没人会发现**）
  > - ⚠ **⑥ 本波做了什么**：⚠ **只回退了那 4 处误改**（⚠ §5.85 的值对表）⇒ ⇒ **没有动判据**（⚠ 改判据要点头）⇒ ⇒ **这一条留给下一波**
- [x] **100. ✅ **2026-11-02 已订正并结项**：⚠⚠⚥ 门禁基线里那条 `bot_dispatch_probe::--fail-on-declaration-drift` 的 `exit 10` 已经是【陈旧快照】—— ⇒ 而基线本身现在在说谎** —— ⚠ **§5.152**（⚠ `measured_from 2026-10-30T16:20:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ 基线（⚠ `declared_at 2026-10-29T14:38:52Z`）里那条面在**两台机**都记着 `exit_code: 10`（⚠ 红）⇒ ⇒ 而它被收进了 **`accepted_red`** ⇒ ⇒ **在册红 = 45 条**（⚠ Mac-mini 24 · mbp 21 · ⚠ 声明漂移类 13 条）
  > - ⚠ **② 本波订正后的真值**：⚠ mini 上跑同一面 ⇒ ⇒ **exit 0**（⚠ 「声明/实测矛盾: 0 台」）⇒ ⇒ **那条红是 2026-10-29 的旧观测** ⇒ ⇒ ⚠ **基线现在说谎**（⚠ 它还在说「红」）
  > - ⚠ **③ 为什么不能顺手改**：⚠ **刷新基线属「改基线」** ⇒ ⇒ **要点头**；⚠ 而且整份刷新会把**别的面的观测变化一起卷进来**（⚠ 快照必腐 ⇒ ⇒ 别的面也早变了）⇒ ⇒ ⇒ **只能做定点替换**（⚠ #100 波对 `probe_sha256` 就是这么做的）
  > - ⚠ **④ 要你点头的**：⚠ **基线要不要定点刷新**
  >   - ⚠ ① **定点刷新**（⚠ 只换那一条的观测退出码 10 ⇒ 0 ＋ 把它从 `accepted_red` 里摘掉 ⇒ ⇒ **别的一律不动** ⇒ ⇒ 保持「快照必腐」的诚实标注）
  >   - ⚠ ② **先不动**（⚠ 靠新判据的面 ④ 提示「这是陈旧快照」⇒ ⇒ 代价是基线继续说谎）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **基线是别人读的第一手** ⇒ ⇒ 它说谎比它过期更糟 ⇒ ⇒ ② 会让「在册红」永远停在 45 ⇒ ⇒ 而真值只有 44）
  > - ⚠ **⑤ 危害**：⚠ **中**（⚠ 不影响任何闸 ⇒ ⇒ 不产生假绿；⚠ 但**新腐落在同一面上会被当成老红放过** ⇒ ⇒ 正是「在册红盖住新腐」那个病）
  > - ⚠⚠⚥⚠▣ **⑥ ⚠⚠⚥ **2026-11-02 订正（本条的前提今天【不成立】了 —— ⚠ §5.171 波）** ——
    >   - ⚠⚠⚥ **⚠ 本条的前提是「真值是 exit 0、基线在说谎」** ⇒ ⇒ **⚠ 2026-11-01 与 11-02 两次实测（⚠ mini）：那一面现在仍然是 `exit 10`** ⇒ ⇒ **⇒ 基线此刻【说的是实话】** ⇒ ⇒ **⇒ 本条的前提已被实测推翻**
    >   - ⚠⚠⚥⚠▣ **⚠⚠⚥ 而更要紧的是：那一面在 mini 上【会摆动】** —— ⚠ **10-29 ＝ 10**（⚠ 基线记的）· ⚠ **10-30 ＝ 0**（⚠ #100 当天量的）· ⚠ **11-01 ＝ 10**（⚠ 今天两次独立跑、逐条一致）
      ⇒ ⇒ ⚠ **⇒ ⇒ 「基线有没有说谎」对它而言【不是一个二值问题】** ⇒ ⇒ **⇒ 一次观测说明不了它** ⇒ ⇒ **⇒ 只有【多次观测】才说明得了**
      ⇒ ⇒ ⚠ **⇒ ⇒ 而「在册红」这个概念本身对【间歇性红】也不够用**（⚠ 它在册 ⇒ ⇒ 闸放过它；⚠ 它不在册 ⇒ ⇒ 闸当成新事故）⇒ ⇒ **⇒ 那要另开一波**（⚠ 登记在 **#125** 的同族里 ⇒ ⇒ ⚠ **§5.177 已另立 #134**）
    >   - ⚠ **⇒ ⇒ 而「基线有没有腐」这件事并没有因此消失** ⇒ ⇒ **⚠ 只是本条抓错了那一面** ⇒ ⇒ **⇒ 真病在别处**：⚠ **全库有 8 条（mini）/ 7 条（mbp）都变了**（⚠ 老红转绿 ＋ 新红）⇒ ⇒ **⇒ 而日常入口里一个都看不见**
    >   - ⚠⚠⚥ **⚠ 真病是什么**：⚠ **「在册红账本」体检的守恒面拿基线【自己】的快照跟它自己比** ⇒ ⇒ **⇒ 它永远自洽 ⇒ ⇒ 「有没有腐」在数据里从来没被问过** ⇒ ⇒ **⇒ 假绿**（⚠ 真值是「假账 5 + 漏登 3」⇒ ⇒ 它报的是 `CONSISTENT`）
    >   - ⚠ **⇒ ⇒ 而且「谁会刷基线」也没有答案** ⇒ ⇒ **⇒ 刷新基线是【改仓内声明文件】⇒ ⇒ 要人点头** ⇒ ⇒ **⇒ 那正是「没人刷」的那个洞**
    >   - ⚠ **⑥ ✅ 2026-11-02 已结项（⚠ §5.171 波 · 按 2026-11-02 的裁决「整份刷新机器段」）**：
    >     - ⚠ **① 整份刷新了机器段**（⚠ 两台机都重测：⚠ mini `measured_from 2026-11-01T15:05:53Z` · ⚠ mbp `2026-11-02T00:00:50Z`）⇒ ⇒ **在册红 mini 24 → 22 · mbp 21 → 18（⚠ 合计 45 → 40）** ⇒ ⇒ `declared_at 2026-11-02T00:22:38Z`
    >     - ⚠ **② 本条那一面**（⚠ `bot_dispatch_probe::--fail-on-declaration-drift`）⇒ ⇒ **在册红里仍然有它**（⚠ mini 仍是 `exit 10`）⇒ ⇒ **⇒ 刷成 0 才是把真话改成假话** ⇒ ⇒ **⇒ 没有刷**
    >     - ⚠ **③ 「基线腐了没人知道」这件事被治了**（⚠ 那才是本条真正指向的病）：⚠ **新判据 `scripts/gate_baseline_audit.py`**（⚠ 四面 · 四态）· ⚠ **`opt_in_faces.py --out-dir`** 让「今天」这个输入真的存在 · ⚠ **每日读数清单 35 → 36** · ⚠ **机器级编排**（⚠ mini `40 6 * * *` · ⚠ MBP `40 6 * * *`）
    >     - ⚠ **④ 诚实边界**：⚠ **基线仍然会腐** ⇒ ⇒ **刷新它仍然是人工动作** ⇒ ⇒ **那一条另登记（⚠ #125）** · ⚠ **跨机那一段仍然没人判**（⚠ mini 判 Mac-mini · MBP 判 mbp）⇒ ⇒ **也在 #125**
- [ ] **101. ⚠⚠⚥ 「bot 池」在【资产注册表】与【派工表】之间是两个口径 —— ⇒ 而没有任何判据对账这两个集合** —— ⚠ **§5.152**（⚠ `measured_from 2026-10-30T16:20:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ `config/assets.json` 的 `observed_specs.fleet_name` 覆盖 **bot-01…08**（⚠ **8** 台）⇒ ⇒ 而 `ops_config.json` 的 `bots_fleet` 是 **7** 台可派工 worker ⇒ ⇒ ⚠ 第 8 台 `bot-05` 在 `nodes` 里登记为 `type: infra` / `role: pbs`（⚠ 物理上它是 PBS 宿主 ⇒ ⇒ 故意不进执行池）
  > - ⚠ **② 探针自己也知道**：⚠ `bot_dispatch_probe` 的 `asset_links.assets` = **8**、`bot_pool.bots` = **7** ⇒ ⇒ ⚠ 而 `registry_drift` 与 `registry_gaps` 都是 **空** ⇒ ⇒ **没有任何判据说这两个集合该不该相等**
  > - ⚠ **③ 它不是矛盾、但它是口径**：⚠ **8 = 舰队全体**（含备份宿主）· **7 = 可派工**（不含 bot-05）⇒ ⇒ ⇒ ⚠⚠⚥ **⇒ 问题不是「哪个对」，是「没人写下哪个对」** ⇒ ⇒ ⇒ 读者只能自己猜
  > - ⚠ **④ 要你点头的**：⚠ **注册表那侧的语义要不要写死并配对账**
  >   - ⚠ ① **写清两个口径并在文档里标注**（⚠ 「舰队全体 8」vs「可派工 7」⇒ ⇒ **不加工具** ⇒ ⇒ 零风险）
  >   - ⚠ ② **给判据加一条「注册表 ⊇ 派工表」的对账**（⚠ 差集必须恰好是那台 infra 机 ⇒ ⇒ **改判据 ⇒ ⇒ 要点头**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ ② 的形状是好的，但**它要求「差集恰好等于某台」这件事被写死** ⇒ ⇒ 将来加机器就会红 ⇒ ⇒ **得先有 ① 才有 ②**）
  > - ⚠ **⑤ 危害**：⚠ **低**（⚠ 两个数各自都对 ⇒ ⇒ 没有假红也没有假绿；⚠ 但**读者会把 8 和 7 当成矛盾** ⇒ ⇒ 而 §4.5 那行刚被本波订正过 ⇒ ⇒ **同一个页面上有两个「池子」**）
- [ ] **102. ⚠⚠⚥ 「不可判」这一个桶里混着三件事 —— ⇒ 本机判不了 / 归别的探针管 / 真·读不到** —— ⚠ **§5.152**（⚠ `measured_from 2026-10-30T16:20:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ 探针自己的声明面报「本机 6 条可比对的声明，其中 1 条读不到」⇒ ⇒ 而同一次输出里另有 **50+ 条** `UNKNOWN_METRIC`（⚠ **归别的探针管**）⇒ ⇒ ⇒ ⚠ **「不可判」把「这台机读不到」与「这条不归我管」装进了同一个桶**
  > - ⚠ **② 为什么它有危害**：⚠ 「不可判」被读成「这台机有洞」⇒ ⇒ 而真相比它**乐观得多**（⚠ 大部分只是「别的探针在管」）⇒ ⇒ ⇒ ⚠ **同一个词 ⇒ 两个相反的处置**（⚠ 一个要修机器 · 一个什么都不用做）
  > - ⚠ **③ 本波做到哪一步**：⚠ **新判据把这两类分开了**（⚠ 面 ③ 里的 `UNJUDGEABLE`（⚠ 读不到）· ⚠ `UNKNOWN_METRIC`（⚠ 归别人管）· ⚠ `UNDECLARED`）⇒ ⇒ **但共享实现那一份仍然是混着的** ⇒ ⇒ ⇒ ⚠ **改共享实现 = 改判据 ⇒ ⇒ 要点头**
  > - ⚠ **④ 要你点头的**：⚠ **「不可判」要不要在共享实现里拆三桶**
  >   - ⚠ ① **在共享实现里拆**（⚠ 本机判不了 / 归别的探针管 / 真·读不到 ⇒ ⇒ **三态** ⇒ ⇒ **改判据 ⇒ ⇒ 要点头** ⇒ ⇒ ⚠ **但它会让每个探针的「第 14 面」输出都变** ⇒ ⇒ 连带影响 12 个探针的报告)
  >   - ⚠ ② **只在汇总层拆**（⚠ 共享实现不动 ⇒ ⇒ 新判据已经这么做了 ⇒ ⇒ **零风险** ⇒ ⇒ 但单探针的报告里仍是混着的）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ②**（⚠ ① 才是根治；但 ② 已经让**全局视角**说得清 ⇒ ⇒ 而 ① 要动 12 个探针的报告面 ⇒ ⇒ **代价与收益还不匹配**）
  > - ⚠ **⑤ 危害**：⚠ **中**（⚠ 不产生假绿；⚠ 但**读数会被误读** ⇒ ⇒ 而 §4.5 那行的「不可判」口径刚刚被本波用来判 mini 的 token 缺口 ⇒ ⇒ **这个桶的歧义已经有实际后果了**）
- [ ] **103. ⚠⚠⚥ 「在册红」这一个数把三件事折成了一件（还红 / 已修但没人销账 / 新出现还没登记）—— ⇒ 而账本与现实在两个方向上共差 5 条** —— ⚠ **§5.153**（⚠ `measured_from 2026-10-30T16:47:22Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ 账本登记 **45** 条（⚠ Mac-mini **24** · mbp **21** · ⚠ `declared_at 2026-10-29T14:38:52Z`）⇒ ⇒ **双机实测**（⚠ `measured_from 2026-10-30T16:47:22Z` / `2026-10-30T16:46:03Z`）⇒ ⇒ **还红 44**（⚠ 24 / 20）· ⚠ **已修但没人销账 3**（⚠ 2 / 1）· ⚠ **新出现还没登记 2**（⚠ 2 / 0）⇒ ⇒ ⚠⚠⚥ **「45 − 44 = 1」的差额同时盖住了 3 条假账与 2 条真红**
  > - ⚠ **② 为什么它有危害**：⚠ 一个数遮住了**两个方向** ⇒ ⇒ 「在册红」既不是事故清单、也不是已知清单 ⇒ ⇒ **谁拿它当现状读，谁就读错**
  > - ⚠ **③ 本波做到哪一步**：⚠ 新判据 `scripts/accepted_red_link_audit.py` 把这四份读数做成**机器可核的面**（⚠ 面 ② 守恒面证明**账本自身没算错** —— ⚠ 错的不是「怎么算」，⚠ 是「算了什么」）⇒ ⇒ **但账本的数据结构本身仍是一个列表**
  > - ⚠ **④ 要你点头的**：⚠ **账本要不要把在册红拆成三栏**
  >   - ⚠ ① **拆成三栏**（⚠ 还红 / 已修未销账 / 新出现未登记 ⇒ ⇒ **改基线 schema ⇒ ⇒ 要点头** ⇒ ⇒ 但基线是别人读的第一手）
  >   - ⚠ ② **不拆**（⚠ 只在新判据里报这三个数 ⇒ ⇒ 零风险 ⇒ ⇒ **但账本本身仍然只有一个数**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ ② 已经让**全局视角**说得清；① 才是根治 ⇒ ⇒ 而它只是**改数据形状**，不改任何闸）
  > - ⚠ **⑤ 危害**：⚠ **高**（⚠ 不产生假绿；⚠ 但**真事故藏在「在册红」外面** ⇒ ⇒ 而账本没有任何地方说这一点）
  > - ⚠ **⑥ 本波做了什么**：⚠ **只做机器无关的核算层**（⚠ 不改账本数据 ⇒ ⇒ 改基线要点头）
- [ ] **104. ⚠⚠⚥ 账本从来没存过【观测时的指纹】—— ⇒ 「这 45 条现在还红吗」在数据里【无从判断】** —— ⚠ **§5.153**（⚠ `measured_from 2026-10-30T16:47:22Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ 账本的**活表段**每个面都带 `probe_sha256`（⚠ 指向**现在**这份代码）⇒ ⇒ 而**观测段**每台机 49 次调用**一条都没带指纹** ⇒ ⇒ ⚠⚠⚥ **「当时红」与「现在红」在数据里分不开**
  > - ⚠ **② 为什么它有危害**：⚠ 「已知红」这个词**隐含「现在还红」** ⇒ ⇒ 而数据支撑不了 ⇒ ⇒ **每次都得双机重跑 41 面才能知道**
  > - ⚠ **③ 本波做到哪一步**：⚠ 新判据面 ④ **逐条**报「缺指纹」（⚠ **45 / 45 不可核**）⇒ ⇒ ⚠ **要真能核 ⇒ ⇒ 观测快照必须带指纹 ⇒ ⇒ 改基线 schema ⇒ ⇒ 要点头**
  > - ⚠ **④ 要你点头的**：⚠ **观测记录要不要带指纹字段**
  >   - ⚠ ① **要**（⚠ `observed` 每条调用记下当时探针的 `probe_sha256` ⇒ ⇒ 以后「还红 / 已修 / 新红」**不必重跑全量**也能算 ⇒ ⇒ **改基线 ⇒ ⇒ 要点头**）
  >   - ⚠ ② **不要**（⚠ 继续靠实测 ⇒ ⇒ 零风险 ⇒ ⇒ 但每波都要两台机各跑一次 41 面）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ ② 的成本是**每波一次双机全量观测**；⚠ ① 是一次性字段）
  > - ⚠ **⑤ 危害**：⚠ **中**（⚠ 不产生假绿；⚠ 但**新腐落在同一面上会被当成老红放过** ⇒ ⇒ 正是「在册红盖住新腐」那个病）
  > - ⚠ **⑥ 本波做了什么**：⚠ **只报缺口**（⚠ 不改账本）
- [ ] **105. ⚠⚠⚥ 本波实测到 3 条【已经修好、但账本没销账】的在册红 —— ⇒ 而这不是一条、是一类** —— ⚠ **§5.153**（⚠ `measured_from 2026-10-30T16:47:22Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ `bot_dispatch_probe::--fail-on-declaration-drift`（⚠ **mini ＋ mbp 各一条** ⇒ ⚠ **正是 §5.152 订正的那条真腐** ⇒ ⇒ **修好了，账本没跟上**）· ⚠ `home_domain_probe::--fail-on-unwired`（⚠ mini）⇒ ⇒ **共 3 条现在 exit 0，账本还记着红**
  > - ⚠ **② 与 `#100` 的关系**：⚠ `#100` 说的是**那一条**的定点刷新；⚠ **本波证明「已修未销账」是一类而不是一条** ⇒ ⇒ ⚠ **建议在同一次基线刷新里一起处理**（⚠ 否则又是一次只修一条、下一波再发现三条）
  > - ⚠ **③ 要你点头的**：⚠ **销不销**
  >   - ⚠ ① **销**（⚠ 从 `accepted_red` 摘掉这 3 条 ＋ 更新对应观测退出码 ⇒ ⇒ **改基线 ⇒ ⇒ 要点头**）
  >   - ⚠ ② **不销**（⚠ 留作「已知红」的历史痕迹 ⇒ ⇒ 零风险 ⇒ ⇒ **但基线继续说谎** ⇒ ⇒ 新腐落在同一面上会被当成老红放过）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **基线继续说谎比它过期更糟**）
  > - ⚠ **④ 危害**：⚠ **中**
  > - ⚠ **⑤ 本波做了什么**：⚠ **只报**（⚠ 不改账本）
- [ ] **106. ⚠⚠⚥ 本波实测到 2 条【新出现、还没登记】的真红 —— ⇒ 之前没人知道** —— ⚠ **§5.153**（⚠ `measured_from 2026-10-30T16:47:22Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**（⚠ mini · ⚠ `measured_from 2026-10-30T16:47:22Z` · ⚠ `machine_id Mac-mini-Darwin-27.0.0-arm64` · ⚠ `machine_node Mac-mini`）：⚠ `card_records_probe::--fail-on-ssot-divergence` · ⚠ `home_domain_probe::--fail-on-declaration-drift`（⚠ ⚠ **与 `home_domain_probe::--fail-on-unwired` 同时变了** ⇒ ⇒ **同一件事换了表现形式** —— ⚠ 从「没接线」变成「声明漂移」）
  > - ⚠ **② 为什么它有危害**：⚠ 这两条**不在 `accepted_red` 里** ⇒ ⇒ **「在册红」从来不是事故清单** ⇒ ⇒ **真事故藏在它外面** ⇒ ⇒ 而没人知道
  > - ⚠ **③ 要你点头的**：⚠ **怎么处置**
  >   - ⚠ ① **先只读查清这两条红的成因，再决定改仓内文件还是改那台机**（⚠ ⚠ **查清可能要碰运行时 ⇒ ⇒ 要点头**）
  >   - ⚠ ② **直接登记进 `accepted_red`**（⚠ ⚠ **等于把它们变成「已知红」⇒ ⇒ 那正是本波在打的病**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ ② 是「把事故登记成已知」⇒ ⇒ **它会让「在册红」这个数继续失真**）
  > - ⚠ **④ 危害**：⚠ **高**（⚠ **真事故**，⚠ 且**当前无人知晓**）
  > - ⚠ **⑤ 本波做了什么**：⚠ **只报**（⚠ 没改任何运行时文件）
- [x] **107. ✅ **2026-10-31 已执行**：双机实测发现【12 条红是「声明腐」】—— 实物是好的，是方案文档没跟上 ⇒ ⇒ 而两台机的清单【不一样】** —— ⚠ **§5.154**（⚠ `measured_from 2026-10-31T01:40:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ mini **24** 条红里 **6** 条是声明腐 · mbp **20** 条红里 **6** 条是声明腐 ⇒ ⇒ ⚠ **清单不一样** —— ⚠ mini 有 `episodes.qualifying_count` / `episodes.canonical_qualifying_count` / `memory.inventory_paths_present` / `card_records.history_rows*` · ⚠ mbp 有 `compute_capability.one_place_assets` / `route_table.backends` / `memory.recall_registered_entries` / `closure.curation_output_count`
  > - ⚠ **② 为什么它有危害**：⚠ **声明腐的方向是反的** —— ⚠ **实物是好的**（⚠ 家庭域真接了一条线、⚠ 资产注册表真多了几台）⇒ ⇒ **处置不是修机器，是改文档** ⇒ ⇒ ⚠ 而若按「红 = 机器坏」去处置 ⇒ ⇒ **会白修机器、还改坏文档**
  > - ⚠ **③ 为什么不能一刀切订正**：⚠ **声明是逐机器的**（⚠ §5.82：两份配置本来就不一样）⇒ ⇒ **两台机的清单已经证明它们不一样** ⇒ ⇒ **一刀切改声明 = 造假**（⚠ 这正是 `#99` 那条「副本归属」问题在声明面上的显形）
  > - ⚠ **④ 要你点头的**：⚠ **这 12 条声明腐要不要逐机器核对后订正**
  >   - ⚠ ① **逐机器核对后订正**（⚠ 每个路径两台机各核一次实物值 ⇒ ⇒ **改的是 §0.1 / §7 口径区的机检标签** ⇒ ⇒ **改声明要点头**）
  >   - ⚠ ② **先只把清单登记下来，不改文档**（⚠ 零风险 ⇒ ⇒ 但 §0.1 里那些声明会继续腐）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ ② 只是把「我们知道它腐」写下来，⚠ **腐还在那儿**）
  > - ⚠ **⑤ 危害**：⚠ **中**（⚠ 不产生假绿；⚠ 但**红 = 机器坏**这个默认读法会让处置方向反过来）
  > - ⚠ **⑥ ✅ 2026-10-31 已交付**（⚠ §5.156 波 · 按 2026-10-28 的授权「按最优解处理」自决并记录）：⚠ **① 逐机器核对完成**（⚠ 29 条声明腐 · mini 16 ＋ mbp 13）⇒ ⇒ **加进出口与实测都是 12 分钟的两次读**⇒ ⇒ **逐机器订正 26 条**（⚠ 19 个声明体 / 39 个条目）⇒ ⇒ **改完两机探针转绿**⇒ ⇒ **② 3 条口径问题根因查清并在文档注明**（⚠ `fuel_documents` 重复计数 / ⚠ `indexes` 两机相反 / ⚠ `recall_registered` 两个数不是一个东西）⇒ ⇒ **③ 7 条累计型照常订正并逐条标「建议移出声明面」**⇒ ⇒ **④ card_records 那 3 条【不订正】**（⚠ 实测出「间歇性增长」⇒ ⇒ 改声明就是追移动靶⇒ ⇒ **开口转为 #113**）⇒ ⇒ **⑤ 用户的「逐机器核对后订正」已点头并执行完**（⚠ 本条账由本波覆盖）
- [ ] **108. ⚠⚠⚥ `card_records_probe::--fail-on-ssot-divergence` 的病因在【仓外】—— omostation 侧两份路径口径分叉 ⇒ ⇒ 卡片子系统从未被真正审计过** —— ⚠ **§5.154**（⚠ `measured_from 2026-10-31T01:40:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ `omo_cards.py` 声明的 SSOT 是 `~/Workspace/data/cards/cards.db`（⚠ **实物在** · 491 KB · 2026-10-30 05:50 写）⇒ ⇒ 而 `omo_audit_cards.py` 的候选路径已迁到 `~/Documents/@驾驶舱/data/cards/cards.db`（⚠ **那个路径不存在**）⇒ ⇒ ⚠ `audit_can_find_ssot: false` ⇒ ⇒ **审计工具永远找不到库**
  > - ⚠ **② 为什么它有危害**：⚠ 卡片是**大脑侧的任务载体** ⇒ ⇒ **审计工具报「找不到库」⇒ ⇒ 等于那张卡从未被审计过** ⇒ ⇒ ⚠ 而且这**不是 work-agent 的病** ⇒ ⇒ **work-agent 的账本却记着它红** ⇒ ⇒ **work-agent 对仓外演化毫无抵抗力**
  > - ⚠ **③ 本波做到哪一步**：⚠ **只读查清了根因**（⚠ 探针自己的注释里早就写着这句话）⇒ ⇒ ⚠ **新判据把它归为【不可判】**（⚠ 形态逐面而异）⇒ ⇒ **它落在「说得不清」的那七成里**
  > - ⚠ **④ 要你点头的**：⚠ **要不要修 omostation 侧那两份路径口径**
  >   - ⚠ ① **修**（⚠ 把 `omo_audit_cards.py` 的候选路径对齐到真正的 SSOT ⇒ ⇒ **改另一个仓（omostation）⇒ ⇒ 要点头**；⚠ ⚠ **而且要确认「知识层搬到 `~/Documents/@驾驶舱/`」这件事本身是不是既定方向** —— ⚠ **否则可能会修反**）
  >   - ⚠ ② **先不动 omostation**（⚠ 只在 work-agent 侧登记这条「仓外病因」⇒ ⇒ 零风险 ⇒ ⇒ 但卡片审计继续失效）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ② 先登记、① 待方向确认后再做**（⚠ ⚠ **方向没确认就改路径 ⇒ 可能把审计接到一个以后会被迁走的目录上** ⇒ ⇒ 那就是造一个新的「必腐」）
  > - ⚠ **⑤ 危害**：⚠ **高**（⚠ 卡片审计实际失效 ⇒ ⇒ 而这件事此前无人知晓）
  > - ⚠ **⑥ 本波做了什么**：⚠ **只读查清**（⚠ 没改 omostation、⚠ 没改任何运行时）
- [ ] **109. ⚠⚠⚥ 可归因率只有 25% / 30% —— ⇒ 32 条红连「是什么红」都说不清 ⇒ ⇒ 「在册红」不能当处置清单用** —— ⚠ **§5.154**（⚠ `measured_from 2026-10-31T01:40:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ 双机合计 **44** 条红 ⇒ ⇒ **12** 条能归因（⚠ 声明腐）· ⚠ **32** 条不可判（⚠ 形态逐面而异 ⇒ ⇒ **不是「没问题」，是「说不清」**）
  > - ⚠ **② 为什么它有危害**：⚠ `#105`（销 3 条已修未销账）与 `#106`（处置 2 条新红）**都要求「逐面知道这条红是什么」** ⇒ ⇒ 而**七成红说不清** ⇒ ⇒ ⇒ **「在册红 45 条」这个总数不能用来做任何处置决策**
  > - ⚠ **③ 本波做到哪一步**：⚠ 新判据**面 ④ 逐条点名**了 32 条不可判的红与理由（⚠ 「这个面不是声明漂移面 ⇒ 它的形态逐面而异」）⇒ ⇒ **缺口第一次变成了可数的清单**
  > - ⚠ **④ 要你点头的**：⚠ **要不要给那 32 条逐面写形态**
  >   - ⚠ ① **逐面写形态登记**（⚠ 41 个面逐个写清「这个面红了意味着什么」⇒ ⇒ **这是人工登记 ⇒ ⇒ 工作量实打实**；⚠ 但它把「不可判」变成「可判」）
  >   - ⚠ ② **不写**（⚠ 保持「形态逐面而异」⇒ ⇒ 每次要处理某条红时再单独查 ⇒ ⇒ **慢，但不用一次投入那么多**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ②**（⚠ ① 是一次性大投入；⚠ 而**只有真正要处置某条红时，才需要知道那条红的形态** ⇒ ⇒ ② 与「按需处置」一致）
  > - ⚠ **⑤ 危害**：⚠ **中**（⚠ 不产生假绿；⚠ 但**「在册红」会被当成事故清单用** ⇒ ⇒ 而它七成是说不清的）
  > - ⚠ **⑥ 本波做了什么**：⚠ **只点名，不改口径**
- [x] **113. ✅ **2026-10-31 已执行**：⚠⚠⚥ 「声明腐」第三类：【间歇性增长】—— ⚠ 1 分钟内两次读一字不差、4.5 小时后 +2 ⇒ ⇒ 「两次读」分不出它 ⇒ ⇒ 改声明就是追一个移动靶** —— ⚠ **§5.156**（⚠ `measured_from 2026-10-31T00:22:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：`card_records.history_rows` 家族（⚠ `history_rows` / `history_rows_signed` / `history_rows_adjudication`）⇒ ⇒ ⚠ **19:49→19:51（1 分钟）⇒ 398/6/398 不变**；⚠ **19:51→次日 00:22（4.5 小时）⇒ 400/8/400（+2）**
  > - ⚠ **② 为什么它重要**：⚠ **#105 波的判据（两次读）把它判成「追一次就稳」** ⇒ ⇒ ⚠ **如果照那条结论去订正声明 ⇒ ⇒ 就是追一个移动靶**
  > - ⚠ **③ 本波已做**：⚠ **这三条【本波不订正】** ⇒ ⇒ mini 的 `card_records` 探针**仍红（exit 7）** ⇒ ⇒ **那是预期的红**（⚠ §5.156 已写明是哪 3 条）
  > - ⚠ **④ 要你点头的**：⚠ **这三条【该不该留在声明面】**
  >   - ⚠ ① **移出声明面**（⚠ **声明面只放【稳定的量】**⇒ ⇒ ⚠ 但**会少一格「卡片库现在多少行」的核对**）
  >   - ⚠ ② **留，但写成【会长的量】的形态**（⚠ 比如「≥ 392 且随回灌增长」⇒ ⇒ **它就不会因为增长而变红**⇒ ⇒ **但也失去了「核对绝对值」的能力**）
  >   - ⚠ ③ **留着，每次回灌后刷一次**（⚠ 维持现状 ⇒ ⇒ **简单，但会反复腐**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **一个每次都腐的格子 ⇒ ⇒ 久了就没人信它**⇒ ⇒ **而那比没有更坏**；⚠ 且**它现在就在腐**⇒ ⇒ **不是假想问题**）
  > - ⚠ **⑤ 危害**：⚠ **中**（⚠ 不产生假绿；⚠ 但**它会污染「在册红」**⇒ ⇒ 处置清单被稀释）
  > - ⚠ **⑥ 本波做了什么**：⚠ **只查清 + 登记，不订正**（⚠ **没有改声明面形态**⇒ ⇒ **裁决仍在你手上**）
  > - ⚠ **⑦ ✅ 2026-10-31 已交付（⚠ §5.157 波 · 按 2026-10-28 的授权「按最优解处理」自决并记录）**：⚠ **① 三次读确认它是【间歇性增长】**（⚠ 398/6/398 → 398/6/398 → 400/8/400）⇒ ⇒ **② 这三条改成【下限声明 ≥ 400 / ≥ 400 / ≥ 8】**（⚠ **不是移出声明面** —— ⚠ 用户点的是「下限形态」）⇒ ⇒ **③ mini `card_records` 探针 ⇒ ⇒ exit 7 ⇒ exit 0**（⚠ **缩水仍然会红**）
- [x] **114. ✅ **2026-10-31 已执行**：⚠⚠⚥ `memory.fuel_documents` 在 mini 上是【同一个物理库被两个角色各计一次】（1,102 × 2 = 2,204）—— ⇒ 那是探针口径的重复计数，不是声明漂移** —— ⚠ **§5.156**（⚠ `measured_from 2026-10-31T00:22:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ mini 的 `fuel.indexes` 有 **3 个角色**（⚠ `KOS_MCP` / ⚠ `KOS_DEFAULT` / ⚠ `L4_DECLARED`）⇒ ⇒ ⚠ **前两个指向同一路径** `~/Workspace/data/kos/kos-index.sqlite` ⇒ ⇒ ⚠ 探针**把它的 documents 累加了两次**（⚠ `memory_layer_probe` 的 `documents += ...` 逐路径累加）⇒ ⇒ **1,102 × 2 = 2,204**
  > - ⚠ **② 为什么它重要**：⚠ **本波按实测值把声明订成了 2,204** ⇒ ⇒ **那是在给一个【重复计数】背书** ⇒ ⇒ **真正的修法是探针按物理库去重**
  > - ⚠ **③ 要你点头的**：⚠ **要不要改 `memory_layer_probe` 的 `fuel.documents` 口径**（⚠ **按物理库去重**⇒ ⇒ **它会变成 1,102**⇒ ⇒ 声明要再改回来）
  >   - ⚠ ① **改探针（按物理库去重）**（⚠ **口径变干净**⇒ ⇒ **声明改回 1,102**⇒ ⇒ **但这是改判据 ⇒ ⇒ 要单独授权**）
  >   - ⚠ ② **不改探针，承认「2,204 = 两个角色各计一次」这个口径**（⚠ **声明已是 2,204**⇒ ⇒ **但它记的是「角色视角」不是「库视角」**⇒ ⇒ **换个读法就会又对不上**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **「一个物理库有几篇文档」只有一个答案**⇒ ⇒ **2,204 这个数没有意义**；⚠ 而**留着它 ⇒ ⇒ 下一个人一定会再算一遍**）
  > - ⚠ **④ 危害**：⚠ **中**（⚠ 不产生假绿；⚠ 但**这个数被当成「文档总量」引用**⇒ ⇒ **会误导任何基于它的判断**）
  > - ⚠ **⑤ 本波做了什么**：⚠ **只查清 + 登记**（⚠ **探针一个字没改**⇒ ⇒ **裁决仍在你手上**）
  > - ⚠ **⑦ ✅ 2026-10-31 已交付（⚠ §5.157 波 · 按 2026-10-28 的授权「按最优解处理」自决并记录 · ⚠ 这是【改判据】已单独授权】）**：⚠ **① 改 `memory_layer_probe` 按物理库去重**（⚠ `realpath` ⇒ 软链也算同一个库）⇒ ⇒ **mini 真值 1,102**（⚠ 旁证：`documents_physical_libraries` = **1** · `documents_duplicate_roles` = [**`KOS_MCP`, `KOS_DEFAULT`**]）⇒ ⇒ **② 声明改成 ≥ 1,102 / ≥ 13,588**（⚠ **MBP 侧不变**）⇒ ⇒ **③ 基线只换 `probe_sha256`**（⚠ **observed 一个字节没动** ⇒ ⇒ **门禁面仍 41**）
- [x] **115. ✅ **2026-10-31 已执行**：⚠⚠⚥ 声明面里还有【7 条会自己长的累计量】—— ⚠ 订正一次只能撑到下一次写入 ⇒ ⇒ 建议按「声明面只放稳定的量」把它们移出去** —— ⚠ **§5.156**（⚠ `measured_from 2026-10-31T00:22:00Z` · 机器 `Mac-mini` ＋ `mbp`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：`closure.curation_output_count`（⚠ mbp 391→421）· ⚠ `episodes.canonical_total_count`（⚠ mini 3→5 · mbp 172→202）· ⚠ `ledger.engineering_axis_verified_count`（⚠ →423）· ⚠ `ledger.operational_axis_proven_count`（⚠ →423）· ⚠ `ledger.value_axis_total_count`（⚠ →423）· ⚠ `memory.unit_restricted_files`（⚠ mini 19682→19695）· ⚠ `card_records.history_rows*`（⚠ 另见 `#113`）
  > - ⚠ **② 本波已做**：⚠ **这 7 条【照常订正了】**（⚠ 让当前转绿）⇒ ⇒ **并在 §0.1 与 §7 各标了「建议移出声明面」**
  > - ⚠ **③ 要你点头的**：⚠ **要不要把它们【整体移出声明面】**（⚠ 这与 `#111` / `#112` 是同一件事 ⇒ ⇒ **建议一起定**）
  >   - ⚠ ① **移出**（⚠ 声明面只放稳定的量 ⇒ ⇒ **会少 7 格核对**）
  >   - ⚠ ② **留着但改成【会长的量】形态**（⚠ 「≥ N」⇒ ⇒ **不会因增长而变红**）
  >   - ⚠ ③ **维持现状**（⚠ 每次涨了刷一次）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **同 #113 / #112 的理由**：⚠ **反复腐的格子会让人习惯忽略它**）
  > - ⚠ **④ 危害**：⚠ **低到中**（⚠ 不产生假绿；⚠ 但**每次基线刷新都要重刷 7 格**⇒ ⇒ **成本会一直付**）
  > - ⚠ **⑤ 本波做了什么**：⚠ **照常订正 + 逐条标注**（⚠ **没有移出声明面**⇒ ⇒ **裁决仍在你手上**）
- [x] **116. ✅ **2026-10-31 结项**（⚠ §5.165 波 · 处置＝**④ 补账**）：`memory.unit_restricted_files` 在 mini 上从 **19,695** 缩到 **19,535** —— ⚠⚠⚥ **§5.159 已查清：不是「文件不见了」，是【一次后台作业让 160 个条目离开了单位域】⇒ ⇒ 逐个下落【不可判】** —— ⚠ **§5.157 / §5.159 / §5.165**（⚠ `measured_from 2026-10-31` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **⑧ ✅ 2026-10-31 结项（⚠ §5.165 波）**：⚠ **处置＝④ 补账**（⚠ §5.159 结论指向的正解）⇒ ⇒ **① 只读查清已交付（§5.159）＋ ④ 补账已交付（§5.165 ⇒ ⇒ 指向 `#117`）** ⇒ ⇒ **本条结项**
  >   - ⚠ **④ 具体交付了什么**（⚠ 两侧并排才「逐条对得上」）：⚠ **omostation 侧**＝域变更作业往事件账本写一条（⚠ 谁在什么时候动了这个域 · ⚠ PR #4992 · ⚠ 全部 CI 绿）· ⚠ **work-agent 侧**＝逐文件基线 ＋ 与上一次的差（⚠ `scripts/documents_change_audit.py` · ⚠ 32 项 hermetic 合同测试 · ⚠ 变异层 `s5155` **10/10**）
  >   - ⚠ **② 认账（把下限刷成新值）不做**（⚠ **与 ④ 互斥**）：⚠ 认账会把「结构性不可判」**永久固化** ⇒ ⇒ 而 ④ 给的是「以后有账」⇒ ⇒ ⚠ **下限仍是 ≥ 19,535**（⚠ 收缩的方向仍然会被看见 ⇒ ⇒ 保守的那一侧留着）
  >   - ⚠⚠⚥ **诚实边界（⚠ 结项 ≠「账已经在长」）**：⚠ 那 **160 个条目逐个下落仍是永久不可判**（⚠ 数据已经没了 ⇒ ⇒ 补账只能保证「**以后**」）· ⚠ **且 §5.165 插桩的那一族作业目前【没有生产调用点】**（⚠ 实测：⚠ `--l4-executable` 全仓只有测试在用 ⇒ ⇒ **账暂时还不会长**）· ⚠ **且 08:52 那个作业至今没被点名**（⚠ `wip-snapshot` 快照的是 `~/Workspace` 的脏文件 ⇒ ⇒ 那个分秒不差是**巧合**）⇒ ⇒ **三条遗留已登记为 `#122`**
  > - ⚠ **① 实测**：⚠ mini **19,695**（§5.156 波声明）→ **19,535**（⚠ §5.157 波四份读数全同 ⇒ ⇒ **不是抖动**）⇒ ⇒ **少了 160 个条目**
  > - ⚠ **①-② §5.159 只读查清的结论**（⚠ **已验证** · ⚠ 六条事实 ＋ 一条不可判）：
  >   - ⚠ **不是探针坏了**：⚠ 当前 **19,535** = 19,413 常规 ＋ 122 符号链接（⚠ 独立 `find` 复算**逐项吻合**）· ⚠ 字节 **17,730,568,268**（⚠ 独立复算**逐字节吻合**）⇒ ⇒ **探针忠实 ⇒ ⇒ 现在没有「文件不见」**
  >   - ⚠ **不是口径变了**：⚠ 探针的 `ingest` / `measure_paths_bounded` / `exposure` 三段在 **10-27 12:36 → 10-31 15:21** 之间**一个字节没改** ⇒ ⇒ **两次读数用的是同一把尺子**
  >   - ⚠ **不是走废纸篓**：⚠ macOS 废纸篓里**没有任何** `@工作文档` 条目 ⇒ ⇒ **程序化搬运/删除**
  >   - ⚠ **时间窗钉在 08:52:13**：⚠ **20 个父目录 mtime 全部变成 08:52:16/17**（⚠ **删条目必然改父目录 mtime**）· ⚠ **omostation 的 wip-snapshot 恰好 00:52:13Z 生成**（⚠ 本地 08:52:13 · 分秒不差）· ⚠ 同时 `@个人` ＋ `@学习进化` 也在动 ⇒ ⇒ **一次跨域整理作业**
  >   - ⚠ **不可判**：⚠ **无用户数据快照 · Time Machine 挂不上 · 无废纸篓条目 · 无逐文件基线** ⇒ ⇒ **那 160 个条目的逐个下落 = 不可判**（⚠ **不许折成「没丢」**）
  >   - ⚠ **另有一处「字节 −2.46 GB 而条目数一条没动」**：⚠ **15:05 的 22 个真文件被换成指向树内 canonical 副本的符号链接**（⚠ 同一文件的重复副本 ⇒ **去重**）⇒ ⇒ **字节掉的是重复副本，不是损失** ⇒ ⇒ **「单口径会误判」的实证**（⚠ §5.159 推广规则第四百一十七版）
  > - ⚠ **② 为什么它重要**：⚠ **等值声明只会说「19,695 ≠ 19,535 ⇒ 腐了 ⇒ 改文档」** ⇒ ⇒ **它把一次事故说成了文档债** ⇒ ⇒ ⚠ **这正是 §5.157 的下限声明能抓住的那类事**（⚠ 实测下限 ≥ 19,535 ⇒ ⇒ **缩水的方向仍然会被看见**）⇒ ⇒ ⚠ **而 §5.159 把「变了」拆成了三种病因**（⚠ 真丢 / 被搬走 / 只是变成链接）⇒ ⇒ **单看一个口径就会误判**
  > - ⚠ **③ 要你点头的**：⚠ **怎么处置这 160 个条目**（⚠ **① 只读查清已完成** ⇒ ⇒ **只剩处置与是否补账**）
  >   - ⚠ ① **先只读查清**（⚠ **§5.159 已交付** ⇒ ⇒ 结论：**一次后台作业 · 逐个下落不可判**）
  >   - ⚠ ② **认账**：⚠ **就是后台作业 ⇒ ⇒ 把下限刷成新值 ⇒ ⇒ 不再追**（⚠ 便宜，但**没有账 ⇒ 下次还是不可判**）
  >   - ⚠ ③ **再观察**：⚠ **过一轮回灌再看它动不动**（⚠ ⚠ **短窗口看不见增长** ⇒ ⇒ 这一条**不能**用来证明稳定）
  >   - ⚠ ④ **补账**（⚠ **§5.159 结论指向的正解**）：⚠ **要么让后台作业留痕 · 要么给单位域建一本【逐文件可对账的清单】** ⇒ ⇒ **下一次再有变动 ⇒ 逐条对得上**（⚠ **⇒ 已登记为 `#117`**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ④**（⚠ ② 会把「结构性不可判」永久固化；⚠ ③ 已被实测证过不可靠）
  > - ⚠ **④ 危害**：⚠ **中**（⚠ 不产生假绿；⚠ 但**「单位域少了 160 个条目」没人能逐条说清** ⇒ ⇒ 而它可能是台账、备份或摄入链出了问题）⇒ ⇒ ⚠ **§5.159 已把「不知道」缩小到「逐个不可判」，但没消除它**
  > - ⚠ **⑤ 本波做了什么**：⚠ **§5.159：只读查清（①）已完成 ＋ 机制固化**（⚠ 下限仍是 ≥ 19,535 · ⚠ 探针已证实忠实 · ⚠ 新增 `companions` 表 ⇒ ⇒ **以后存量读数变了 ⇒ 有同伴可并排看**）⇒ ⇒ **处置（②/③/④）仍在你手上**
  > - ⚠ **⑦ ✅ 2026-10-31 已交付（⚠ §5.159 波 · 按 2026-10-28 的授权「按最优解处理」自决并记录）**：⚠ **① 只读查清已做完**（⚠ 六条已验证事实 ＋ 一条不可判）⇒ ⇒ **结论不是「文件没了」，是【一次作业让 160 个条目离开单位域】⇒ ⇒ 逐个下落不可判** ⇒ ⇒ ⚠ **并把「变了」拆成三种病因的机制落进仓内**（⚠ `companions` 表 ＋ 第五条判据 ＋ 合同测试 ＋ 变异层）
- [x] **117. ✅ **2026-10-31 已交付**（⚠ §5.165 波 · 选的是 **③ 两条都做**）：知识域的存量变动【没有账】⇒ ⇒ 事后追查结构性不可判 —— ⚠ omostation 的事件账本 0 行 · Time Machine 挂不上 · 无逐文件基线** —— ⚠ **§5.159 / §5.165**（⚠ `measured_from 2026-10-31` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ 今天 **08:52:13** ＋ **15:05:05** 两次作业改了 `~/Documents/@工作文档`（⚠ 20 个目录 mtime 变更 · 22 个真文件变链接）⇒ ⇒ ⚠ **omostation 事件账本 0 行**（⚠ 权威副本最后写入停在 **10-29**）⇒ ⇒ **这些改动一笔都没进账**
  > - ⚠ **② 为什么它重要**：⚠ **没有账 ⇒ 任何「变了」都只能靠【快照 / 时间戳 / 目录 mtime】反推** ⇒ ⇒ **这次还能推到「一次作业 · 08:52:13」是因为运气好**（⚠ 目录 mtime ＋ wip-snapshot 恰好同刻）⇒ ⇒ **下一次可能连这都推不出来** ⇒ ⇒ **而知识域是「个人数字大脑」的原料层**
  > - ⚠ **③ 要你点头的**：⚠ **选哪条补账**
  >   - ⚠ ① **让后台作业留痕**（⚠ omostation 侧 `documents_*.py` 写进事件账本 / manifest ⇒ ⇒ 声明面能直接读）⇒ ⇒ ⚠ **改动在 `~/.local/opt/omostation/` ⇒ ⇒ 不在本仓 ⇒ ⇒ 需要你授权动那棵树**
  >   - ⚠ ② **给单位域建【逐文件可对账的清单】**（⚠ 本仓只读探针产出一份「路径 ＋ 大小 ＋ mtime」基线 ⇒ ⇒ 下次变动逐条对得上）⇒ ⇒ ⚠ **代价：一份会腐的基线**（⚠ 要给它自己的下限声明）
  >   - ⚠ ③ **两条都做**（⚠ ①治本 · ②治标）⇒ ⇒ **工作量最大**
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **基线会腐** ⇒ ⇒ 而 ① 是把账放回产生它的地方）
  > - ⚠ **④ 危害**：⚠ **高**（⚠ 不是假绿，是**系统性不可判** —— ⚠ 知识域变了没人知道 ⇒ ⇒ 而它是原料层）
  > - ⚠ **⑤ 本波做了什么**：⚠ **只登记**（⚠ 本波全程只读 ⇒ ⇒ 没有动 omostation 侧任何文件 ⇒ ⇒ **裁决仍在你手上**）
  > - ⚠ **⑥ ✅ 2026-10-31 已交付（⚠ §5.165 波 · 处置＝③ 两条都做）**：⚠ **① 让后台作业留痕**（⚠ omostation 侧 `lib/documents_change_ledger.py` ＋ `bin/gac/documents-domain-owner-job.py` · ⚠ PR #4992 · ⚠ 全部 CI 绿）＋ **② 给单位域建【逐文件可对账的清单】**（⚠ 本仓 `scripts/documents_change_audit.py` · ⚠ 基线落仓外 `~/.local/state/work-agent/baselines/unit-domain/` · ⚠ 实测 **19,535** 个文件逐字对上）⇒ ⇒ **两条都做了**
  >   - ⚠⚠⚥ **诚实边界**：⚠ **① 留痕那一族作业目前没有生产调用点**（⚠ `--l4-executable` 全仓只有测试在用）⇒ ⇒ **账暂时还不会长** · ⚠ **② 这份清单只比【大小 ＋ mtime】**（⚠ 内容哈希太贵）· ⚠ **③ 这份清单还没接进每日读数包**（⚠ 每天一份 **4.8 MB** 的副本 ⇒ ⇒ 留存策略要先定）⇒ ⇒ **三条遗留已登记为 `#122`**
- [x] **118. ✅ **2026-10-31 已执行**：⚠ 入口文档 `AGENTS.md` 的运行态快照被实测推翻 —— ⚠ LaunchAgent **41 → 43** · ⚠ `com.local.*` **9 → 11** · ⚠ crontab **35 → 13** · ⚠ `y7000p` 已不可达 —— ⚠ **§5.162**（⚠ `measured_from 2026-10-31` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**（⚠ 全只读）：⚠ `ls ~/Library/LaunchAgents/` ⇒ ⇒ **43** 个（⚠ `com.local.*` **11** 个 · ⚠ `com.fleetops.*` **2** 个）· ⚠ `crontab -l` ⇒ ⇒ **13** 条（⚠ **6** → `~/Workspace` · ⚠ **3** → `~/.local/bin` · ⚠ **4** → 本仓）· ⚠ SSH 实探 ⇒ ⇒ `mbp` ✅ `studio` ✅ `y7000p` ❌ `embp2014` ❌
  > - ⚠ **② 那 22 条 crontab 去哪了**：⚠ crontab 头部写着「**Hub-only maintenance（2026-10-24 single-direction）**」⇒ ⇒ ⚠ **是有意瘦身，不是丢失** ⇒ ⇒ ⚠ **但 AGENTS.md 一直写着旧数 ⇒ ⇒ 读者会以为调度丢了 22 条**
  > - ⚠ **③ 本波做了什么**：⚠ `AGENTS.md` **五处**过期快照（⚠ 契约表 **2** 处 ＋ 本机实际状态 **3** 处）⇒ ⇒ 全部改成「**带日期的实测快照 ＋ 实时以 `bash scripts/mini_inventory.sh` 为准**」⇒ ⇒ **没有一个数字是无主的**
  > - ⚠ **④ 诚实边界**：⚠ **本波只订正一次** ⇒ ⇒ ⚠ **下一次还会腐**（⚠ 仓里**没有探针量「AGENTS.md 快照与实物一不一致」** ⇒ ⇒ **这是下一个洞**）· ⚠ 本波**没有动任何 plist**（⚠ 全只读）· ⚠ **探针数仍 13 · 门禁面仍 41**

- [x] **119. ✅ **2026-10-31 已执行**：⚠ **「快照必腐」从结构上治** —— ⚠ 运行态数字从 `AGENTS.md` 正文搬进机读册子 `config/runtime-snapshot.json`（⚠ **机器相对** · ⚠ 每份带 `measured_from`）⇒ ⇒ 正文只留【指针 ＋ 自查命令】⇒ ⇒ ⚠ 配一条只读体检 `scripts/runtime_snapshot_audit.py`（⚠ **只产读数 · 不判红**）—— ⚠ **§5.163**（⚠ `measured_from 2026-10-31` · 机器 `Mac-mini` ＋ `mbp`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 触发它的洞**：⚠ §5.162 自己写明「⚠ 本波只订正一次 ⇒ ⇒ 下一次还会腐（⚠ 仓里没有探针量『AGENTS.md 快照与实物一不一致』）⇒ ⇒ **这是下一个洞**」⇒ ⇒ ⚠ **本波就是去填那个洞**
  > - ⚠ **② 当场撞上的实证**：⚠ §5.162 订正完写下 **43** ⇒ ⇒ ⚠ **18 分钟**后（⚠ `19:55:52`）装了 `com.fleetops.magpie-audit` ⇒ ⇒ 变 **44** ⇒ ⇒ ⚠ **正文里那个数当场就旧了**
  > - ⚠ **③ 本波做了什么**：⚠ **新文件三件**（⚠ 快照册 ＋ 只读体检 ＋ **28** 项 hermetic 合同测试）· ⚠ `AGENTS.md` **五处**改成**指针** · ⚠ 契约表新增 **3** 条路径登记 · ⚠ 变异层 `s5153` **7/7**（⚠ 层数 **61 → 62** · ⚠ 变异点 **977 → 989** · ⚠ **其中 5 点是 §5.161 当时漏登记的**，本波一并订正）
  > - ⚠ **④ 诚实边界**：⚠ **体检只报漂、不自动刷新册子**（⚠ 漂了还得人去改）· ⚠ **体检不被任何日常入口调用**（⚠ 没人跑它就没人知道漂了 —— ⚠ 同 **#80 / #81** 那个形状）· ⚠ **只处理了入口文档那一批行**（⚠ 仓里其他文档正文还没搬）· ⚠ **SSH 那一族只出读数**（⚠ 瞬时量 · 不判漂）· ⚠ **CI 抓到一次本机没抓到的洞**：⚠ 第一跑 **红**（⚠ `41203878410`）⇒ ⇒ ⚠ 那条测试**依赖「本机在册子里」**（⚠ **mini ＋ MBP 都绿** ⇒ ⇒ **CI 第三台机红**）⇒ ⇒ ⚠ 改成**夹具自带假册子 ＋ 显式传 `node`** ⇒ ⇒ ⚠ **「两台机一致」≠「处处一致」** · ⚠ **口径订正**：⚠ §5.162 记的 MBP「**87**」是**目录条目数** ⇒ ⇒ 真口径「已安装 LaunchAgent」是 `*.plist` 数 ⇒ ⇒ **83**（⚠ 差的 4 个 = `archived/` ＋ `disabled/` 两个目录 ＋ 2 个备份文件）· ⚠ **探针数仍 13 · 门禁面仍 41**（⚠ 没有加任何 `--fail-on-*`）
- [x] **120. ✅ **2026-10-31 已执行**：⚠ **「判据写了但从不起作用」被治** —— ⚠ 新建日常巡检入口 `scripts/daily_readings.py`（⚠ **29 条只读体检各跑一遍** ⇒ ⇒ 收成一份带时间戳的读数包）· ⚠ **两台机各装一条每日 cron**（⚠ `30 7 * * *`）—— ⚠ **§5.164**（⚠ `measured_from 2026-10-31` · 机器 `Mac-mini` ＋ `mbp`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 触发它的洞**：⚠ §5.163 自己写着「⚠ **体检不被任何日常入口调用** ⇒ ⇒ ⚠ **没人跑它就没人知道漂了**」⇒ ⇒ ⚠ 而仓里**一大批只读体检**（`scripts/*_audit.py`）**一个都没被调过**（⚠ `docs/OPT-IN-FACES.md` 那行自己写着「⚠ **日常巡检实际调用的门禁面 = 0**」）
  > - ⚠ **② 本波做了什么**：⚠ **新文件三件**（⚠ 入口 ＋ **24** 项 hermetic 合同测试 ＋ 仓外读数包目录）· ⚠ 契约表 **2** 条登记 · ⚠ 变异层 `s5154` **7/7**（⚠ 层数 **62 → 63** · ⚠ 变异点 **989 → 996**）· ⚠ CI 步骤 **78 → 79** · ⚠ **机器级调度已装**（⚠ #58 / #86 ③ 的那一份 · ⚠ mini ＋ MBP 各一条 cron）
  > - ⚠ **③ 四条硬边界**：⚠ **只产读数不判红** · ⚠ **退出码不承载红不红** · ⚠ **清单里不带任何 `--fail-on-*`**（⇒ ⇒ **门禁面仍 41**）· ⚠ **清单里不带探针**（⇒ ⇒ **探针数仍 13**）
  > - ⚠ **④ 闭环当场转起来**：⚠ **两台机装上作业 ⇒ ⇒ 册子当场漂**（⚠ mini **13 → 14** · ⚠ MBP **39 → 40**）⇒ ⇒ ⚠ **刷新册子 ⇒ ⇒ 体检回到 `INTACT`** ⇒ ⇒ ⚠ **「一个从不漂的册子要么是没错、要么是没人跑」**
  > - ⚠ **⑤ 诚实边界**：⚠ **本波没有让任何一个【门禁面】被日常入口调到**（⚠ `docs/OPT-IN-FACES.md` 那行仍是 **0**）⇒ ⇒ **#80 / #81 / #86 那条债没有结项**（⚠ 硬闸还差「一份基线」）· ⚠ **读数包落在仓外 ⇒ ⇒ 还没有任何东西消费它**（⚠ **有读数、没回执**）· ⚠ **退出码永远 0**（⚠ cron 不会因某个体检失败而报警）· ⚠ **本波没有加任何 `--fail-on-*`**
- [x] **121. ✅ **2026-10-31 已执行**：⚠ **「知识域的存量变动没有账」被治** —— ⚠ omostation 侧给域变更作业插留痕（⚠ 谁在什么时候动了这个域）＋ work-agent 侧建逐文件基线（⚠ 到底哪些文件变了）⇒ ⇒ **两侧并排才「逐条对得上」** —— ⚠ **§5.165**（⚠ `measured_from 2026-10-31T14:23:20Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 触发它的洞**：⚠ §5.159 实测 **2026-10-31 08:52 ＋ 15:05** 两次作业改了 `~/Documents/@工作文档` ⇒ ⇒ ⚠ **omostation 事件账本 0 行** ⇒ ⇒ ⚠ 那些改动一笔都没进账 ⇒ ⇒ ⚠ 任何「变了」都只能靠【快照 / 时间戳 / 目录 mtime】反推
  > - ⚠ **② omostation 侧**（⚠ PR #4992 · ⚠ 两笔）：⚠ `lib/documents_change_ledger.py` ＋ `bin/gac/documents-domain-owner-job.py` ⇒ ⇒ 作业跑完往事件账本写一条（⚠ **留痕是旁路** · ⚠ 失败只报不抛 · ⚠ 一条作业一条事件 · ⚠ 幂等键＝域 ＋ 作业 ＋ 开始时刻）· ⚠ **7** 项 pytest
  > - ⚠ **③ 本波当场自踩并修掉的洞**（⚠ **我引入的缺陷** ⇒ ⇒ 本波最贵的一课）：⚠ 既有测试以子进程调作业 ⇒ ⇒ ⚠ 作业自己解析账本落点 ⇒ ⇒ **解析到的就是真账本** ⇒ ⇒ **跑一次测试就在真账本里编一条事实**（⚠ 实测 **5** 条 · ⚠ 4 个用例 · 其中一个跑两次）⇒ ⇒ ⚠ 真账本是 **append-only** ⇒ ⇒ 删不掉 ⇒ ⇒ 只能「先 DROP TRIGGER ⇒ 删 ⇒ 原样重建 TRIGGER」⇒ ⇒ 账本复原 **0** 行 · 触发器逐字一致 · `verify()` 通过 · 备份 `/tmp/event-ledger.before-cleanup-2.bak` ⇒ ⇒ **修法**：⚠ `db_path` 改**必填**（⚠ 不许有默认落点）＋ 新增 `resolve_ledger_path()`（⚠ 显式 > `OMO_EVENT_LEDGER_DB` > state root）＋ 既有测试显式点名临时账本 ⇒ ⇒ **修完之后跑完整套测试 ⇒ ⇒ 真账本仍是 0 行**
  > - ⚠ **④ work-agent 侧**：⚠ `scripts/documents_change_audit.py`（⚠ **只读 · 不判红** · ⚠ **非探针**）＋ **32** 项 hermetic 合同测试 · ⚠ 契约表 **2** 条登记 · ⚠ 变异层 `s5155` **10/10**（⚠ 层数 **63 → 64** · ⚠ 变异点 **996 → 1006**）· ⚠ CI 步骤 **79 → 80**
  > - ⚠ **⑤ 四条硬边界**：⚠ **四态不许折**（`COMPARED` / `BASELINE_WRITTEN` / `UNJUDGEABLE` / `DEGRADED`）· ⚠ **「第一次」不许折成「对上了」**（⚠ 没有上一次时那句话是**假话**）· ⚠ **「读不到」不许折成「没变」** · ⚠ **退出码不承载红不红**
  > - ⚠ **⑥ 诚实边界**：⚠ **job_id 那一族作业目前只有测试在调**（⚠ **没有生产调用点** ⇒ ⇒ 生产账本会一直是 0 行 ⇒ ⇒ 「留痕能力已就位」≠「账已经在长」）· ⚠ **这份对账没有接进每日读数包**（⚠ 清单仍 **29** 条 ⇒ ⇒ 每次写基线 **4.8 MB** ⇒ ⇒ 留存策略要先定）· ⚠ **账本落点不在作业的 `--state-root` 下**（⚠ 那是运行态隔离根 ⇒ ⇒ 会把因果账本打碎）· ⚠ **本波没有加任何 `--fail-on-*`**（⇒ ⇒ **门禁面仍 41 · 探针数仍 13**）· ⚠ **本波没有动 KOS 索引 / cockpit / 任何域的可见性**（⚠ 那是**下一波**：⚠ **#89① 检索层收窄**）

- [ ] **122. ⚠⚠⚥ 知识域的账【机制已就位 · 但账还没在长】—— ⇒ ⇒ **三条腿都还差一截** —— ⚠ **§5.165**（⚠ `measured_from 2026-10-31` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 腿一：留痕插在了一个【没有生产调用点】的作业上**：⚠ 留痕插在 `documents-domain-owner-job` 的 **job_id 那一族** ⇒ ⇒ ⚠ **实测：全仓只有 omostation 仓的 `~/.local/opt/omostation/tests/test_documents_domain_owner_job.py`（⚠ **不在本仓**） 用 `--l4-executable` 调它** ⇒ ⇒ ⚠ cron 注册表里 **0** 条 documents 作业 ⇒ ⇒ **生产账本会一直是 0 行** ⇒ ⇒ ⚠ **「留痕能力已就位」≠「账已经在长」**
  > - ⚠ **② 腿二：08:52 那个作业至今没被点名**：⚠ §5.159 把时间窗钉在 **08:52:13**（⚠ 20 个父目录 mtime 全变）⇒ ⇒ ⚠ 当时**点名的是 `wip-snapshot`**（⚠ `bin/gac/workspace-wip-guard.py snapshot`）⇒ ⇒ ⚠ **但它快照的是 `~/Workspace` 的脏文件**（⚠ 不是知识域）⇒ ⇒ ⚠ **那个分秒不差是巧合** ⇒ ⇒ ⚠ **谁动了 `@工作文档` 仍然不知道**
  > - ⚠ **③ 腿三：这份逐文件清单还没接进每日读数包**：⚠ `daily_readings.py` 清单仍 **29** 条 ⇒ ⇒ ⚠ 它**只在有人手调时**刷新 ⇒ ⇒ ⚠ 而每次写基线是 **4.8 MB**（⚠ 逐文件路径 ＋ 大小 ＋ mtime）⇒ ⇒ ⚠ **每天一份副本 ⇒ ⇒ 一年 3.5 GB** ⇒ ⇒ ⚠ **留存策略要先定**（⚠ 留几份？只留 latest？）
  > - ⚠ **④ 要你点头的**：⚠ **① 留痕接到谁身上**（⚠ 接 job_id 那一族？还是先找出 08:52 那个真凶再给它插？）· ⚠ **② 清单的留存策略**
  > - ⚠ **⑤ 危害**：⚠ **中**（⚠ 不产生假绿 —— ⚠ 现在是**如实说「还没有账」**）· ⚠ **⑥ 边界**：⚠ **§5.165 已交付的是【机制】**（⚠ 留痕模块 ＋ 逐文件清单 ＋ 四态 ＋ 合同测试 ＋ 变异层）⇒ ⇒ **「以后有账」这句话要等这三条腿补上才成立**
- [x] **123. ✅ **2026-11-01 已执行**：⚠⚠⚥ 「日常入口」的覆盖面被治了 —— ⇒ ⇒ 但【读数有了、没人看】那一半还在 ⇒ ⇒ 而且**四条腿**都差一截** —— ⚠ **§5.168**（⚠ `measured_from 2026-11-01T11:52:40Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md` · ⚠ **⇒ ⇒ §5.169 已结项**（⚠ 三条腿各自的处置见 ⑩）
  > - ⚠ **① 本波已交付**：⚠ **成员面**（⚠ 候选 34 · 清单 29 ⇒ ⇒ **4 条候选一个都没被认领** ⇒ ⇒ **已补齐**）· ⚠ **形状面**（⚠ **清单里没有一条带 `--json`** ⇒ ⇒ **包里每一条的 `payload` 都是 `null`** ⇒ ⇒ **⇒ 「有读数 28」那个数只是「退出码是 0」** ⇒ ⇒ **已修**）· ⚠ 新判据 `scripts/daily_reading_coverage_audit.py`（⚠ 五态 · 只产读数）· ⚠ 30 项新合同测试 ＋ 变异层 `s5156` 11/11
  > - ⚠ **② 腿一：读数包仍然【落仓外 · 没有任何东西消费它】** —— ⚠ §5.164 ⑤ 那句「⚠ **有读数、没回执**」**本波只解决了前半句** ⇒ ⇒ ⚠ **现在包里有真读数了 ⇒ ⇒ 「回执」那一半反而更显眼** ⇒ ⇒ **谁消费它，还是没人**
  > - ⚠ **③ 腿二：候选规则【没有扩】** —— ⚠ 仓里还有 **3** 条只读体检不在命名约定（`scripts/*_audit.py`）里 ⇒ ⇒ **也就不在候选集里** ⇒ ⇒ `section_number_registry`（⚠ §5.134 立的那条）· `memory_secret_scan`（⚠ **它输出密钥指纹** ⇒ ⇒ **刻意不进日常包**）· `secret_rotation_checklist`（⚠ **它要扫描器的 JSON 作输入**）⇒ ⇒ ⚠ **⇒ 扩不扩是【声明面】⇒ ⇒ 要点头**
  > - ⚠ **④ 腿三：`red_attribution_audit` 每天跑不了** —— ⚠ 它与 `declaration_stability_audit` **同型**（⚠ 要两份已存在的观测产物）⇒ ⇒ **日常入口表达不了【体检之间的依赖】** ⇒ ⇒ ⚠ **⇒ 归因读数不会每天刷新** ⇒ ⇒ ⚠ **⇒ `#109` 那个「可归因率 25% / 30%」不会自动更新**
  > - ⚠ **⑤ 腿四：MBP 上那份部署检出还是旧清单** —— ⚠ §5.164 在 MBP 上另开了一份**专用部署 worktree**（`~/Project/work-agent-readings`）⇒ ⇒ ⚠ **本波改了仓里的清单 ⇒ ⇒ MBP 上那份不会自动跟着变** ⇒ ⇒ **⇒ 那个 cron 跑的还是「29 条」⇒ ⇒ 「29 条」那句话在 MBP 上今天仍然是假的** ⇒ ⇒ ⚠ **机器级同步**（⚠ **本波不代改**）
  > - ⚠ **⑥ 腿五：留存策略仍未定** —— ⚠ 读数包每天落一份（⚠ 目录 `~/.local/state/work-agent/daily-readings/`）⇒ ⇒ ⚠ **修前是「每人 ≤ 4000 字符」⇒ ⇒ 修后是真载荷**（⚠ 实测 **28** 条体检合计 **≈ 394 KB**）⇒ ⇒ **⇒ 每天一份 ⇒ ⇒ 一年 ≈ 140 MB** ⇒ ⇒ ⚠ **留几份？只留 latest？**（⚠ 与 `#122` ③ 同族）
  > - ⚠ **⑦ 要你点头的**：⚠ **① 候选规则要不要扩到那 3 条**（⚠ 声明面）· ⚠ **② 读数包的留存策略** · ⚠ **③ MBP 上那份部署检出的同步**（⚠ 机器级）· ⚠ **✅ 2026-11-01 已点头**（⚠ 「按照最优方案全面推进」⇒ ⇒ **三条腿各自的最优解见 ⑩**）
  > - ⚠ **⑧ 危害**：⚠ **中**（⚠ 本波不产生假绿 —— ⚠ 反而**把一处假绿拆掉了** ⇒ ⇒ 「29 条」与「有读数 28」这两句**当时都不成立**）· ⚠ **⑨ 边界**：⚠ **本波只治了「清单」** ⇒ ⇒ **「读数有了、没人看」那一半没治**（⚠ **⇒ ⇒ §5.169 已治那一半** · ⚠ 见 ⑩）
  > - ⚠ **⑩ ✅ 2026-11-01 已交付（⚠ §5.169 波 · 按 2026-11-01 的授权「按照最优方案全面推进」自决并记录）**：⚠ **① 候选规则** ⇒ ⇒ **三个各有归属、不是三个都进来**（⚠ `section_number_registry` **进清单** · ⚠ 清单 34 → **35** 条 · ⚠ `memory_secret_scan` **显式射程外**（⚠ **它输出密钥指纹** ⇒ ⇒ 不许落进每天一份的包里）· ⚠ `secret_rotation_checklist` **显式射程外**（⚠ **它要扫描器的 JSON 作输入**））⇒ ⇒ ⚠ **⇒ 处置是【登记】、不是【猜】**；⚠ **② 留存策略** ⇒ ⇒ **保留最近 14 份 ＋ `latest.json`**（⚠ **只剪 `readings-*.json`** ⇒ ⇒ **绝不碰 `latest.json`**）⇒ ⇒ ⚠ **⇒ 剪了哪几个写进包**；⚠ **③ MBP 那条链** ⇒ ⇒ ⚠ **当场验通**（⚠ 包装脚本**自带** `git reset --hard origin/main` ⇒ ⇒ **新提交自动到** ⇒ ⇒ **⇒ 那条链本来就通**）⇒ ⇒ ⚠ **⇒ MBP 那份脏主检出（13 个未提交改动）一个字没碰**；⚠ **④ 顺带治掉「有读数、没回执」那一半** ⇒ ⇒ 新判据 `scripts/readings_receipt_audit.py`（⚠ 四态 `COMPARED` / `FIRST_RUN` / `UNJUDGEABLE` / `DEGRADED` · ⚠ **回执是包级字段、不是清单里的一条** ⇒ ⇒ 「回执不与自己比」）⇒ ⇒ ⚠ **⇒ 留存的意义就是【能比】**；⚠ **⑤ 顺带治掉「命名约定有盲区」** ⇒ ⇒ 覆盖面判据新增**目录面**（⚠ 四类分区盖住整个 `scripts/` · ⚠ **「射程外」优先于命名约定** · ⚠ 第五态 `UNCLASSIFIED` ＝「归属没人判」）⇒ ⇒ ⚠ **实测：目录 73 个脚本 · 归属没人判 0 · 未认领 0 · 候选 35 · 清单 35**；⚠ **⑥ 仍差什么**（⚠ **诚实边界**）：⚠ `red_attribution_audit` **仍然每天跑不了**（⚠ 要两份已存在的观测产物 ⇒ ⇒ 得先解 `opt_in_faces` 那一层 ⇒ ⇒ **另开一波**）· ⚠ 本波只把它登记成**显式射程外**并写清理由（⚠ **不再是「忘了」**）
- [x] **124. ✅ **2026-11-04 已结项**（⚠ **裁决＝④③** · ⚠ **§5.177** · ⚠ `measured_from 2026-11-03T23:13:27Z`（⚠ 本地日 **2026-11-04**）· 机器 `Mac-mini`）：⚠⚠⚥ 【保证类句子】写在 §5.x 过程记录区里 ⇒ ⇒ 没有任何判据会看它 ⇒ ⇒ 假保证可以永远留着** —— ⚠ **§5.170 的复盘量出来的**（⚠ `measured_from 2026-11-01T14:20:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ §5.169 自己写过一句「⚠ **四类要盖住整个 `scripts/` 目录**」⇒ ⇒ **⚠ 而它当时实际只盖了仓顶层的 73 个**（⚠ 整棵树 **86** 个）⇒ ⇒ **⇒ ⇒ 那是一句假声明**（⚠ §5.170 已把它改成「覆盖整棵树」并把读数订正为 86）
  > - ⚠ **② 为什么没人抓**：⚠ §5.x 是**过程记录区** ⇒ ⇒ 按 §5.145 / §5.149 的规矩 **不参与对账**（⚠ 记的是「当时」的数）⇒ ⇒ **⇒ 假声明在那一节里【是合法的】** ⇒ ⇒ ⚠ **⇒ 而【保证类句子】不是「当时的数」，它是【当下的承诺】** ⇒ ⇒ **⇒ 两者被同一把尺子盖住了**
  > - ⚠ **③ 危害**：⚠ **中**（⚠ 不产生假绿 —— ⚠ **但后来的人会读它** ⇒ ⇒ 「覆盖面已经盖住整个目录了」⇒ ⇒ **那是一个假前提** ⇒ ⇒ 而 §5.170 的目录面正是从那个假前提上长出来的）
  > - ⚠ **④ 要你点头的**：⚠ **① 开一条新判据**（⚠ 扫「保证类句子」＋ 当场复核 ⇒ ⇒ **⚠ 但「历史计数」与「当下承诺」在散文里很难自动分开** ⇒ ⇒ 要么误红、要么漏）· ⚠ **② 不开**（⚠ 保持 §5.x 不参与对账的规矩 ⇒ ⇒ **代价：假保证会留在过程记录区**）· ⚠ **③ 换个做法**（⚠ **保证类句子一律不许写在 §5.x** ⇒ ⇒ 写进 §7 的声明面 ⇒ ⇒ **那里有对账**）
  > - ⚠ **⑤ 我倾向 ③**：⚠ **「哪儿能对账，声明就放哪儿」** ⇒ ⇒ **比「造一条判不出来的判据」便宜** ⇒ ⇒ 且 **§4.9 明令不再加门禁、不再派生台账**
  > - ⚠ **⑥ 本波做了什么**：⚠ **只登记**（⚠ §5.170 没有改 §5.x 的规矩 ⇒ ⇒ **裁决仍在你手上**；⚠ 而 §5.169 那句假声明已被订正成 86）
  > - ⚠ **⑦ ✅ 2026-11-04 结项（⚠ 裁决＝④③ · ⚠ §5.177）**：⚠ **「保证类句子」一律不许写在 §5.x 过程记录区** ⇒ ⇒ **一律写进 §7 的声明面** ⇒ ⇒ ⚠ **⇒ ⇒ 「哪儿能对账，声明就放哪儿」**（⚠ §4.9 明令不再加门禁、不再派生台账 ⇒ ⇒ **所以不造一条判不出来的判据** ⇒ ⇒ **⇒ ⇒ 而是把【去处】钉死**）· ⚠ **本波只做【去处】、不做【检测】**（⚠ 散文里「历史计数」与「当下承诺」很难自动分开 ⇒ ⇒ 要么误红、要么漏 ⇒ ⇒ **那正是选项 ① 被否掉的理由**）· ⚠ **声明的住处**：`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` 的 §7 声明面（⚠ §5.x 里不许有第二份）· ⚠ **诚实边界**：⚠ 新写的保证类句子【仍可能】留在 §5.x ⇒ ⇒ **⇒ 那要人读**（⚠ 本块钉住的是【住哪儿】）
- [x] **125. ✅ **2026-11-04 已结项**（⚠ **裁决＝⑤① 人工刷 ＋ ⑤② 跨机不做** · ⚠ **§5.177** · ⚠ `measured_from 2026-11-03T23:13:27Z` · 机器 `Mac-mini` ＋ `mbp`）：⚠⚠⚥ 「基线腐了」现在每天看得见了 —— ⇒ ⇒ 但它【每天都会腐】⇒ ⇒ **刷新它仍然是【人工动作】** ⇒ ⇒ 没人负责 ⇒ ⇒ 而且【跨机那一段】永远没人判** —— ⚠ **§5.171**（⚠ `measured_from 2026-11-02T00:22:38Z` · 机器 `Mac-mini` ＋ `mbp`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ §5.171 刷新之前，⚠ 基线声明于 **2026-10-29** ⇒ ⇒ **3.4 天** ⇒ ⇒ **mini 8 条变了 · mbp 7 条变了**（⚠ 两次独立跑、间隔 9 分钟、逐条一致 ⇒ ⇒ **不是抖动**）⇒ ⇒ **老红转绿 5+5 · 新红 3+2**
  > - ⚠ **② 治到哪儿了**：⚠ **「腐」现在每天被读一次**（⚠ `gate_baseline_audit` 进每日读数清单 ⇒ ⇒ 36 条）⇒ ⇒ **⇒ 可见了**；⚠ **但「刷」仍然是人工动作**（⚠ 刷基线＝改仓内 `docs/GATE-BASELINE.json` ＋ 提交 ⇒ ⇒ **要人点头**）⇒ ⇒ **⇒ 可见 ≠ 有人刷**
  > - ⚠ **③ 跨机那一段没人判**：⚠ **mini 判 `Mac-mini` 那一段 · MBP 判 `mbp` 那一段** ⇒ ⇒ **没有任何一份读数同时对两台机** ⇒ ⇒ **⇒ 「两台机加起来在册红多少」这件事仍然【没有读数】**（⚠ 今天的数是 22 + 18 = 40 · ⚠ 但那是**手工合的**）
  > - ⚠⚠⚥⚠▣ **③ 之二：「在册红」这个概念对【间歇性红】不够用** —— ⚠ 实测：`bot_dispatch_probe::--fail-on-declaration-drift` 在 mini 上 **10-29 ＝ 10 · 10-30 ＝ 0 · 11-01 ＝ 10**（⚠ 今天是两次独立跑、逐条一致）
    ⇒ ⇒ ⚠ **⇒ ⇒ 「在册红」是二值的（⚠ 在册 / 不在册）⇒ ⇒ **⇒ 而那一面在两个值之间摆** ⇒ ⇒ **⇒ 两种登记都会出错**：⚠ 在册 ⇒ ⇒ 闸放过它 · 不在册 ⇒ ⇒ 闸把它当成新事故
    ⇒ ⇒ ⚠ **⇒ ⇒ 而「一次观测」说明不了它** ⇒ ⇒ **⇒ 只有【多次观测】才说明得了** ⇒ ⇒ **⇒ 「在册红」也许该有一个【抖动率】的口径**（⚠ 本波**没做** ⇒ ⇒ **要另开一波**）
  > - ⚠ **④ 危害**：⚠ **中**（⚠ **不产生假绿** —— ⚠ 新红每天会被点名；⚠ 但**没人刷 ⇒ ⇒ 基线只会越来越旧** ⇒ ⇒ 而「在册红」越旧 ⇒ ⇒ **它挡新事故的能力越弱** ⇒ ⇒ **⇒ 老红占位 ⇒ ⇒ 新红被当成老红放过** ⇒ ⇒ 正是 #100 说的那个病）
  > - ⚠ **⑤ 要你点头的**：⚠ **① 谁刷、什么时候刷**（⚠ **自动刷**＝改仓内声明文件 ⇒ ⇒ 机器级写仓 ⇒ ⇒ **要点头**；⚠ **人工刷**＝靠每日读数里那条 `DRIFT` 提醒人）· ⚠ **② 跨机那一份读数要不要做**（⚠ **要做**＝把两台机的观测产物汇总到一处再对账 ⇒ ⇒ **那是一条新读数**；⚠ **不做**＝承认「每台机只对自己那一段负责」）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ① 的人工刷 ＋ ② 的不做**（⚠ **自动刷会把「今天的红」直接写进声明** ⇒ ⇒ **⇒ 那就把「新事故」写成了「已知」** ⇒ ⇒ **⇒ 比不刷更坏**；⚠ 而跨机汇总要么多一条读数、要么多一条同步通道 ⇒ ⇒ **在 §4.9「不再加台账」的红线下** ⇒ ⇒ **不做更省**）
  > - ⚠ **⑥ 本波做了什么**：⚠ **只交付「可见」那一半**（⚠ 判据 ＋ 产物 ＋ 接线 ＋ 机器级编排）⇒ ⇒ **⇒ 「刷」那一半留给裁决**
  > - ⚠ **⑦ ✅ 2026-11-04 结项（⚠ 裁决＝⑤① 人工刷 ＋ ⑤② 跨机不做 · ⚠ §5.177）**：⚠ **【刷】是人工动作**（⚠ 触发条件＝每日读数里 `scripts/gate_baseline_audit.py` 报 `DRIFT` ⇒ ⇒ **要人点头**）⇒ ⇒ ⚠ **自动刷会把「今天的红」直接写进声明** ⇒ ⇒ **⇒ ⇒ 那就是把「新事故」写成了「已知」⇒ ⇒ ⇒ 比不刷更坏** · ⚠ **【跨机那一段：不做】**（⚠ mini 判 `Mac-mini` 那一段 · ⚠ MBP 判 `mbp` 那一段 ⇒ ⇒ **每台机只对自己那一段负责** ⇒ ⇒ **⚠ 这是【裁决】、不是【缺漏】**）· ⚠ **声明的住处**：`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` 的 §7 声明面 · ⚠ **③之二另立**（⚠ 「在册红」对【间歇性红】不够用 ⇒ ⇒ **抖动率口径**那条 ⇒ ⇒ **已另立 #134**）⇒ ⇒ ⚠ **⇒ ⇒ 本条结项只结【谁刷 ＋ 跨机那两问】**
- [x] **127. ✅ **2026-11-04 已结项**（⚠ **裁决＝⑤②** · ⚠ **§5.177** · ⚠ `measured_from 2026-11-03T23:13:27Z` · 机器 `Mac-mini`）：⚠⚠⚥ 「红的归因」的天花板是 **6 / 22** —— ⇒ ⇒ 那 16 条【采集补得再全也归不了】⇒ ⇒ 因为它们【本来就不是声明漂移面】** —— ⚠ **§5.172**（⚠ `measured_from 2026-11-02T12:15:54Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测（mini · 2026-11-02）**：⚠ 红面 **22** ⇒ ⇒ **够得着声明面的 6 条**（⚠ 天花板）⇒ ⇒ **缺口 16 条** ⇒ ⇒ **采集侧 0 · 形态侧 16**
  > - ⚠ **② 缺口为什么全是形态侧**：⚠ 那 16 条**本来就不是 `--fail-on-declaration-drift` 面** ⇒ ⇒ **⇒ 归因那条判据对它们【无话可说】** ⇒ ⇒ **⇒ 「不是声明腐」≠「不是声明腐」**
  > - ⚠ **③ 所以采集侧已经【没法再修了】**：⚠ 采集面 **13 个探针采到 13 个 · 缺 0** ⇒ ⇒ **⇒ 缺口不在采集** ⇒ ⇒ **⇒ 在【形态】**
  > - ⚠ **④ 危害**：⚠ **中**（⚠ 不产生假绿 —— ⚠ 它逐条点名「这不是声明漂移面」）⇒ ⇒ 但**⇒ ⇒ 「红的成因」在 16 条上仍然看不见** ⇒ ⇒ **⇒ 而这 16 条占红面的 73%**
  > - ⚠ **⑤ 要你点头的**：⚠ **① 要不要给那 16 条【逐面写形态】**（⚠ 即为每个非声明漂移面写清楚【它红是因为什么】）⇒ ⇒ **⚠ 那是 16 个新的判据面 ⇒ ⇒ 很贵** · ⚠ **② 还是接受「归因率有天花板」这件事**（⚠ 归因率 27% ⇒ ⇒ **⇒ 那是一个【已知的数】⇒ ⇒ 不是「说不清」**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ②**（⚠ ① 是 16 个新面 ⇒ ⇒ **⚠ 而 §4.9 说「不再加门禁」** ⇒ ⇒ **⇒ 而「归因率 27% 且【那 16 条是形态侧】」这个读数【已经够用】** ⇒ ⇒ **⇒ 除非某天要处置某一条红，否则不值得为它写一个面**）
  > - ⚠ **⑥ 本波做了什么**：⚠ **只交付【可见】那一半**（⚠ 判据 ＋ 采集产物 ＋ 接线 ＋ 机器级编排）⇒ ⇒ **⇒ 「形态那一半」留给裁决**
  > - ⚠⚠⚥ **⑦ ⚠⚠⚥ 活体样本（⚠ 2026-11-02T12:46:40Z · mini）**：⚠ 中途进来一个不相干的提交（⚠ `5599896` ⚠ 改 `assets.json` ＋ `machine-anchors.json` ＋ `ops_config.json`）⇒ ⇒ **观测刷新后「门禁基线」立刻判出 3 条新红**（⚠ `agent_cell_probe::--fail-on-stale` · ⚠ `goal_vision_probe::--fail-on-claim-drift` · ⚠ `goal_vision_probe::--fail-on-ledger-drift`）⇒ ⇒ **而它们【不是声明腐】**（⚠ 两个探针的声明面都报 `CONSISTENT` · ⚠ 零条 `MISMATCH`）⇒ ⇒ **⇒ 归因链给的答案是「形态侧 · 不可判」** ⇒ ⇒ **⇒ 这三条就是本条的活体样本**（⚠ 采集补得再全也归不了）
  > - ⚠ **⑧ ✅ 2026-11-04 结项（⚠ 裁决＝⑤② 接受「归因率有天花板」 · ⚠ §5.177）**：⚠ **归因率 27%（6 / 22）是一个【已知的数】** ⇒ ⇒ **⇒ ⇒ 那不是「说不清」** ⇒ ⇒ **⇒ ⇒ 不再追那 16 条形态面**（⚠ 选项 ①＝16 个新判据面 ⇒ ⇒ §4.9 说「不再加门禁」⇒ ⇒ **代价太大**）· ⚠ **触发条件**：⚠ 某天真要处置某一条红 ⇒ ⇒ 那时才值得为它写一个面 · ⚠ **声明的住处**：`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` 的 §7 声明面
- [x] **133. ⚠⚠⚥ 读数的出处【只到机器，不到代码】—— ⇒ ⇒ 而 cron 读的是【工作树】⇒ ⇒ ⇒ 同一份包对应哪一提交，包本身判不出来 —— ⚠ **§5.174**（⚠ `measured_from 2026-11-02T23:33:16Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测（那一轮的包）**：⚠ `~/.local/state/work-agent/daily-readings/readings-20261102T233316Z.json` 的 `provenance` ⇒ ⇒ 只有 `machine_id` / `machine_node` / `measured_from` / `os_system` / `os_release` / `os_machine` / `python_version_raw` ⇒ ⇒ **没有提交号**
  > - ⚠ **② `tree_root` 也救不了**：⚠ 它给的是 `/Users/xiamingxing/Project/work-agent` ⇒ ⇒ **是路径，不是提交** ⇒ ⇒ ⇒ 从包本身判不出「这份读数对应哪一版代码」
  > - ⚠ **③ 而这不是某一版的疏漏，是契约里就没有这一维**：⚠ `scripts/_provenance.py`（⚠ 读数出处的**唯一真源**）⇒ ⇒ **通篇没有 `git` / `commit` / `sha` / `dirty`** ⇒ ⇒ **⇒ 它只声明了三件事：测量时刻 · 机器身份 · 解释器版本**
  > - ⚠ **④ 活体样本就在这一轮（⚠ 本波亲手撞上的）**：⚠ 那条 cron 是 `30 7 * * *` ⇒ ⇒ 直接跑 `$HOME/Project/work-agent/scripts/daily_readings.py` ⇒ ⇒ **读的是工作树**；⚠ 而那一轮跑在 **`2026-11-02T23:33:16Z`** ⇒ ⇒ **`b7da1ca` 的提交时刻是 23:54Z** ⇒ ⇒ **⇒ 那份包对应的代码【没有对应的提交】**（⚠ 它对应的是当时那个尚未提交的工作树）
  > - ⚠ **⑤ 后果**：⚠ 同一台机、同一份包，**两次读数之间的差异归因不到「代码变了」还是「钟走了 / 环境变了」** ⇒ ⇒ **⇒ 而 §5.173 刚把「易变面 / 出处面」搬进唯一真源 ⇒ ⇒ ⇒ 缺口在真源上、不在消费者上**
  > - ⚠ **⑥ 危害**：⚠ **中**（⚠ 不影响红不红 · ⚠ **影响「这份读数能不能当趋势看」**）⇒ ⇒ **⇒ 而「能不能当趋势看」正是 §5.170–§5.173 连着四个波在做的事**
  > - ⚠ **⑦ ⚠⚠⚥ §5.175 订正这一条（⚠ 我原来写的处置方案【有一半是错的】）** ——
  >   - ⚠ **原来写的是「`provenance` 加 `git_head` ＋ `git_dirty`」⇒ ⇒ 而那【是错的】**：⚠ `provenance()` 的字段会被回执**逐条比对**（⚠ §5.173）⇒ ⇒ 而 `git_head` / `git_dirty` **既不是「钟走了」、也不是「换解释器了」**（⚠ 两面都不许收）⇒ ⇒ ⇒ **放进去会变成【假变化】**（⚠ 那正是 §5.173 抓到的那个病）⇒ ⇒ **⇒ 正确做法是【包顶层的独立一块】**（⚠ 与 `tree_root` 同级）
  >   - ⚠ **⚠ 而「工作树脏 ⇒ ⇒ 那份读数天然不可比」这句话也【不准确】** ⇒ ⇒ **脏 ⇒ ⇒ 是【代码身份不可判】，不是【不可比】**（⚠ 「不可判 ≠ 没变」⇒ ⇒ 两种原因不许折）⇒ ⇒ ⇒ **⇒ 而「不可比」那件事本身是【另一条语义决策】⇒ ⇒ 归在 ⑧**
  > - ⚠ **⑧ ⚠⚠⚥ 剩下的要你点头的（⚠ §5.175 只做了前半）**：
  >   - ⚠ **【前半 · 本波已做】**：⚠ 读数包现在带**代码身份**（⚠ `code_identity` ⇒ ⇒ `git_head` ＋ `git_dirty` ＋ `code_state`（⚠ **三态不许折**）⇒ ⇒ **包顶层 · 不进 `provenance()`**）⇒ ⇒ **⇒ 「这份读数对应哪一份代码」现在【可判】**（⚠ 脏树 ⇒ ⇒ 明确报【不可判】）
  >   - ⚠ **【后半 · 仍在你手上】**：⚠ **「代码变了 ⇒ ⇒ 两份包还算不算【可比】」** —— ⚠ **① 代码变了 ⇒ ⇒ 判 `INCOMPARABLE`**（⚠ 那是 §5.170 那条纪律的直译：⚠ 不是同一份代码 ⇒ ⇒ 不是同一个东西）· ⚠ **② 代码变了 ⇒ ⇒ 照旧比、但把「代码身份不同」报出来**（⚠ **本波做的就是这个**）· ⚠ **③ 承认跨提交不可比 ⇒ ⇒ 那 cron 得改成一个【固定干净的检出】**（⚠ ⇒ ⇒ **机器级动作**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ②**（⚠ **理由是【① 会让回执在活跃仓上天天报 `INCOMPARABLE` ⇒ ⇒ 而 §5.170–§5.173 那一整条趋势链就断了】** ⇒ ⇒ **⇒ 而 ② 至少把「代码身份不同」摆到台面上** ⇒ ⇒ **⇒ 等哪天真的要看跨提交的趋势，再上 ①**）
  > - ⚠ **⑨ 本波（§5.174）做了什么**：⚠ **只量出来 · 只登记 ⇒ ⇒ 没改任何脚本、没动任何 cron**
  > - ⚠ **⑩ 本波（§5.175）做了什么**：⚠ **前半已做**（⚠ `scripts/_provenance.py` 的 `code_identity()` ＋ `scripts/daily_readings.py` 的包顶层字段 ＋ `scripts/readings_receipt_audit.py` 报出两份包的代码身份）· ⚠ **后半没动** ⇒ ⇒ **⇒ 裁决还在你手上**
  > - ⚠ **⑪ ✅ §5.176 结项（⚠ 前半已做 ＋ 后半按裁决）**：⚠ **前半**：⚠ 读数包现在带**代码身份**（⚠ `code_identity` ⇒ ⇒ `git_head` ＋ `git_dirty` ＋ `code_state`（⚠ **三态不许折**））⇒ ⇒ **⇒ 「这份读数对应哪一份代码」现在【可判】**（⚠ 脏树 ⇒ ⇒ 明确报【不可判】）· ⚠ **后半**（⚠ **你的裁决：照旧比、但把「代码身份不同」报出来**）⇒ ⇒ **⇒ 不改可比性语义** ⇒ ⇒ **⇒ 而「代码变了算不算【不可比】」是【可以以后再开的】，不是被否决** ⇒ ⇒ **⇒ 而「照旧比＋报出来」本波已在回执里落地**（⚠ `readings_receipt_audit` 的 `render()` 每次都报新旧两份包的代码身份）
- [x] **132. ⚠⚠⚥ MBP 上「大脑常驻族」那一族合同测试【22 项 error】—— ⇒ ⇒ 而 mini 上同族全绿 ⇒ ⇒ **「全量套件全绿」这句话本身也是【机器相关】的** —— ⚠ **§5.174**（⚠ `measured_from 2026-11-03T00:45:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测（MBP · 2026-11-03 · 检出 `b7da1ca`）**：⚠ `/opt/homebrew/bin/python3.13 -B -m unittest discover -s tests` ⇒ ⇒ **Ran 4177 · FAILED（errors 22 · skipped 7）** ⇒ ⇒ ⚠ **22 个 error 全在同一个类**：`tests/test_resident_tick_audit.py::TestAuditIntegration`（⚠ 22 / 22 ⇒ ⇒ **不是 22 个分散的洞，是一处**）
  > - ⚠ **② 根因（⚠ 逐条追到那行）** —— ⚠ **`setUp` 里抛的异常**（⚠ ⇒ ⇒ **一个异常连坐 22 个测试**）：
  >   ⚠ `subprocess.TimeoutExpired: Command '['git', '-C', '…/checkout', …, 'submodule', 'add', '-q', '…/sub_src', 'projects/omo']' timed out after 30 seconds`
  >   ⇒ ⇒ ⚠ **⚠ 夹具要跑一条真的 `git submodule add`**（⚠ 本地 clone）⇒ ⇒ **30 秒不够就炸** ⇒ ⇒ ⚠ **⇒ setUp 炸 ⇒ ⇒ 那个类的 22 条全部 error**
  >   ⇒ ⇒ ⚠ **⚠ 而 mini 上同一条命令没超时 ⇒ ⇒ 同族全绿** ⇒ ⇒ **⇒ 「同一份仓、同一条命令、两台机 ⇒ 一个绿一个红」**
  > - ⚠ **③ 为什么 MBP 慢**（⚠ 实测）：⚠ MBP 那会儿 **load average 3.3 ～ 4.1**（⚠ 9 个登录用户）⇒ ⇒ ⚠ `git submodule add`（⚠ 本地 clone ＋ 对象写盘）⇒ ⇒ **超了那个 30 秒上限**
  > - ⚠ **④ 连带效应（⚠ 数字对得上）**：⚠ **22 × 30 秒 ＝ 660 秒** ⇒ ⇒ ⚠ **MBP 全套耗时 844 秒**（⚠ 而平常是 **174 秒**）⇒ ⇒ ⚠ **⇒ 那多出来的 11 分钟全是这 22 条各超时 30 秒** ⇒ ⇒ **⇒ 超时把那台机上的整套验收拖垮了**
  > - ⚠ **⑤ 不是本波带进来的**（⚠ **逐条核过**）：⚠ `git diff 2970648 b7da1ca -- tests/test_resident_tick_audit.py scripts/resident_tick_audit.py` ⇒ ⇒ **空**（⚠ **一个字节都没碰**）⇒ ⇒ **⇒ 与 §5.174 无关** ⇒ ⇒ **⇒ 与 §5.170 那条「MBP 11 项红」是同一族病（⚠ git 子进程在真机上超时）但不是同一条**
  > - ⚠ **⑥ 危害**：⚠ **中-高**（⚠ **它红 ⇒ ⇒ 「MBP 全量套件全绿」这句话今天是假的**）· ⚠ **但更要紧的是它【污染时长】** ⇒ ⇒ **⇒ 一台慢机器能把整套验收拖慢 5 倍** ⇒ ⇒ **⇒ 而 §5.174 刚立的判据量的正是【时长无关的分母】⇒ ⇒ ⇒ 【分母是机器无关的，红与时长不是】**
  > - ⚠ **⑦ 要你点头的**：⚠ **① 那个 30 秒上限要不要按机器放宽 / 改成【先做一次、再复用】**（⚠ 即：⚠ 夹具里那条 `git submodule add` ⇒ ⇒ **改成【建一次、缓存到夹具目录】** ⇒ ⇒ **⇒ 红与超时一起没了**）· ⚠ **② 那一族要不要在两台机上【各自判】**（⚠ 同 #132 的前一版倾向）· ⚠ **③ 先查 MBP 为什么慢**（⚠ **⇒ ⇒ 那是机器态 ⇒ ⇒ 要动真机 ⇒ ⇒ 得点头**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **理由是【那一族本来就不该每次跑都做一次本地 clone】** ⇒ ⇒ **⇒ 它是夹具的【实现细节】⇒ ⇒ 把它从【每次现做】改成【一次做对】⇒ ⇒ 红与超时一起消失** ⇒ ⇒ **⇒ 而 §4.9 说「不再加门禁」⇒ ⇒ **① 零加面**）
  > - ⚠ **⑧ 本波（§5.174）做了什么**：⚠ **① 把 22 条逐条点名**（⚠ 全在一个类里）· ⚠ **② 追到那行 `git submodule add` 超时**（⚠ 一条 traceback ⇒ ⇒ **22 条连坐**）· ⚠ **③ 证明与本波无关**（⚠ 一字节未碰）· ⚠ **④ 没动真机、没动那一族、没改那个超时**
  > - ⚠ **⑨ ✅ §5.175 结项（⚠ 处置已落地 · ⚠ 机器级动作一次没做）**：
  >   - ⚠ **根因治法**：⚠ 夹具里那条**真 `git submodule add`**（⚠ 一次本地 clone）⇒ ⇒ **改用 git 底层命令搭出同形的子模块状态**（⚠ `.gitmodules` ＋ `update-index --add --cacheinfo 160000,<sha>,<rel>` ＋ 一个自带 git 目录的子模块工作区）⇒ ⇒ **零 clone ⇒ ⇒ 零超时 ⇒ ⇒ 零连坐**
  >   - ⚠ **⚠ 而「判据读到的东西一样没少」**：⚠ `rev-parse HEAD` / `status --porcelain` / `.gitmodules` 里的 `path` —— ⚠ **三样都还是真 git 读出来的** ⇒ ⇒ **不是行为巧合**（⚠ §5.52）
  >   - ⚠ **⚠ 而我原来写的处置（「建一次、复用」）被自己否掉了** ⇒ ⇒ **那会破坏测试隔离**（⚠ 这一族里有测试会**改 / 删**夹具里的 plist ⇒ ⇒ 共用一份 ⇒ ⇒ 后面的测试会读到前面改过的现场）⇒ ⇒ ⇒ **⇒ 所以是「零 clone」，不是「建一次」**
  >   - ⚠ **新增合同测试 4 项**（⚠ `TestTheFixtureDoesNotClone`）⇒ ⇒ ⚠ **运行期**合同（⚠ 造夹具的整个过程里不许跑任何 `submodule` 子命令 ⇒ ⇒ **真 clone 不可能发生**）
  >   - ⚠ **⚠ 结项说法是【成因已消除】**（⚠ 不是「陈旧结论」、⚠ 也不是「从来没红过」）—— ⚠ **⇒ ⇒ 而 MBP 上那 22 条 error 与 660 秒超时，本波【当场】不复现**（⚠ 见 §5.175 的验收）
- [x] **130. ⚠⚠⚥ 声明的依赖版本与实装的版本【漂了】—— ⇒ ⇒ §5.52 的「换机器不该换读数」今天没兑现 —— ⚠ **§5.174**（⚠ `measured_from 2026-11-02T14:41:07Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测（2026-11-02 · mini ＋ MBP）**：⚠ 声明 `requirements-dev.txt` 写的是 **`PyYAML==6.0.2`** ⇒ ⇒ ⚠ **mini 实装 6.0.3**（⚠ 默认 `python3` ＝ 3.15.2 那套）· ⚠ **MBP 实装 6.0.3**（⚠ `/opt/homebrew/bin/python3.13`）⇒ ⇒ ⚠ **两台机都漂了** ⇒ ⇒ ⚠ **⇒ 「同一段解析在两台机上给出同一个答案」这条纪律，在【依赖版本】这一层今天不成立**
  > - ⚠ **② 后果（⚠ 本波量出来的）**：⚠ 新判据 `scripts/suite_denominator_audit.py` 的**依赖实装面**在两台机上都报 **`VERSION_MISMATCH`** ⇒ ⇒ ⚠ **⇒ 而 CI 装的是 6.0.2（⚠ 那才是声明的那份）** ⇒ ⇒ ⚠ **⇒ 三处的读数前提又不一样**
  > - ⚠ **③ 危害**：⚠ **低-中**（⚠ 6.0.2 与 6.0.3 之间本仓没踩到行为差异 ⇒ ⇒ **不产生假绿**）· ⚠ **但它让「换个机器读数会不会变」这件事【没法用依赖面自证】**
  > - ⚠ **④ 要你点头的**：⚠ **① 把两台机都装成 `6.0.2`**（⚠ 与声明、与 CI 一致 ⇒ ⇒ **最省事** · ⚠ 代价：⚠ 每次 homebrew 升级可能又漂回去 ⇒ ⇒ **⇒ 治法要配一条巡检**）· ⚠ **② 把声明放宽成 `PyYAML>=6.0.2`**（⚠ 则「版本对不对」这一面【不可判】⇒ ⇒ **判据会报 `UNPINNED`** · ⚠ 代价：⚠ 那条 §5.52 的「单一来源钉版」纪律就松了）· ⚠ **③ 维持现状、只让依赖面盯着**（⚠ 现状已在本波落地 ⇒ ⇒ **每次读数都会报 `VERSION_MISMATCH`**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **理由不是「整齐」⇒ ⇒ 是【可复现】** —— ⚠ §5.52 的纪律：⚠ **同一段解析在两台机上必须给出同一个答案** ⇒ ⇒ **⇒ 而依赖版本是最容易悄悄换掉的那一格**）⇒ ⇒ ⚠ **⚠ 而且这是机器级动作 ⇒ ⇒ 本波【没动】⇒ ⇒ 等你点头**
  > - ⚠ **⑤ 本波做了什么**：⚠ **① 让这件事【看得见】**（⚠ 新判据的**依赖实装面** ⇒ ⇒ `OK` / `MISSING` / `VERSION_MISMATCH` / `UNPINNED` / `UNJUDGEABLE` **五态不许折**）· ⚠ **② 没动任何机器上的包**（⚠ 机器级动作 ⇒ ⇒ **裁决在你手上**）
  > - ⚠ **⑥ ✅ §5.176 结项（⚠ 机器级动作 · 你已点头）**：⚠ **四套解释器的 PyYAML 全部对齐到 `==6.0.2`**（⚠ mini 3.15.2 · ⚠ mini 3.13.18 · ⚠ MBP 3.15.1 · ⚠ MBP 3.13.18）⇒ ⇒ **⇒ 两台机的依赖声明面都从 `VERSION_MISMATCH` 变成 `OK`**（⚠ §5.174 那把尺子读的）⇒ ⇒ **⇒ 而 §5.52 的「换机器不该换读数」，在依赖版本这一层今天兑现了** · ⚠ **⚠ 而 Homebrew 的 Python 是 PEP 668「externally-managed」⇒ ⇒ 四次安装都带 `--break-system-packages`** ⇒ ⇒ **⇒ 而那正是这台机上既有那个 6.0.3 的装法**（⚠ `Location: /opt/homebrew/lib/python3.15/site-packages`）⇒ ⇒ **⇒ 与既有实践一致** · ⚠ **结项说法是【声明与实装已对齐】**（⚠ 不是「今天没漂」）
- [x] **131. ⚠⚠⚥ mini 钉住的那条解释器【压根没装声明过的依赖】—— ⇒ ⇒ 35 条整层跳过 ⇒ ⇒ 「全绿」的覆盖面小了一大块 —— ⚠ **§5.174**（⚠ `measured_from 2026-11-02T14:41:07Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测（mini · 2026-11-02）**：⚠ `/opt/homebrew/bin/python3.13` ⇒ ⇒ **`import yaml` ⇒ `ModuleNotFoundError`** ⇒ ⇒ ⚠ 而仓里绝大多数命令用的就是它（⚠ §5.173 记的 `#129` 那条浮动指针指向的也是 `/opt/homebrew/bin/python3`）⇒ ⇒ ⚠ **⇒ 全套 4133 项里，48 项被跳过**（⚠ 装饰器面 45 ＋ 运行时面 3）
  > - ⚠ **② 跳过的都是哪一族**（⚠ 逐条量过）：⚠ **场景卡文档 17** ＋ **目标愿景 16** ＋ **算力能力 6** ⇒ ⇒ ⚠ **⇒ 35 条整层不可用**（⚠ 理由写着「**不可用 ≠ 通过**」）⇒ ⇒ ⚠ **⇒ 运行时那 3 条**：⚠ `test_ops_engine`（⚠ 本机未装该 plist）· ⚠ `test_compute_capability_probe`（⚠ 本机无 PyYAML）· ⚠ `test_memory_secret_scan`（⚠ 本机没有 PyYAML）
  > - ⚠ **③ 对照**：⚠ **MBP 的 `python3.13` 装了 PyYAML ⇒ ⇒ 只跳 7 条** ⇒ ⇒ ⚠ **CI 装了 `==6.0.2` ⇒ ⇒ 跳 7 条** ⇒ ⇒ ⚠ **⇒ 同一份仓、同一条命令 ⇒ 三处的分母是三个数**
  > - ⚠ **④ 危害**：⚠ **中**（⚠ **不产生假绿** —— ⚠ 「不可用 ≠ 通过」这句话写在理由里、且 §5.151 那张面表把这件事登记了）· ⚠ **但它让 mini 上的「全量套件全绿」这句话【覆盖面小 41 条】** ⇒ ⇒ ⚠ **⇒ 而那 41 条里没有任何一条被当成红**
  > - ⚠ **⑤ 要你点头的**：⚠ **① 给 `/opt/homebrew/bin/python3.13` 装上声明那份依赖**（⚠ `/opt/homebrew/bin/python3.13 -m pip install -r requirements-dev.txt` ⇒ ⇒ **mini 的分母就与 CI/MBP 对齐**）· ⚠ **② 就这样**（⚠ 则 mini 永远是最小的那份分母 ⇒ ⇒ **⇒ 但现在它【看得见了】**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **理由是【两台机必须给出同一个读数】** —— ⚠ §5.52 的纪律：⚠ **同一段解析在两台机上必须给出同一个答案** ⇒ ⇒ ⚠ **⇒ 而依赖没装 ⇒ ⇒ 那 35 条连「跑过」都算不上**）⇒ ⇒ ⚠ **⚠ 而且这是机器级动作 ⇒ ⇒ 本波【没动】⇒ ⇒ 等你点头**
  > - ⚠ **⑥ 本波做了什么**：⚠ **① 让这件事【看得见】**（⚠ 新判据的**依赖实装面** ＋ **分母面报区间**）· ⚠ **② 没动任何机器上的包**（⚠ 机器级动作 ⇒ ⇒ **裁决在你手上**）
  > - ⚠ **⑦ ✅ §5.176 结项（⚠ 机器级动作 · 你已点头）**：⚠ **mini 的 `/opt/homebrew/bin/python3.13` 装上 `PyYAML==6.0.2`** ⇒ ⇒ **⇒ 那 35 条整层恢复可跑**（⚠ 实测：⚠ mini 3.13 的**装饰器跳从 45 降到 6**· ⚠ **skipped 从 48 降到 7** · ⚠ 全套 **4199 项全绿**）⇒ ⇒ **⇒ 而这正是 §5.174 量出来的那个洞被真机器堵上的样子** · ⚠ **结项说法是【那一层已装上】**
- [x] **129. ⚠⚠⚥ cron 与包装脚本的【解释器】是浮动指针 —— ⇒ ⇒ 读数包会在【某一天】悄悄换解释器 ⇒ ⇒ 而 §5.173 的环境面会从那天起【每一轮都报「不能直接当趋势看」】** —— ⚠ **§5.173**（⚠ `measured_from 2026-11-02T13:45:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测（mini · 2026-11-02）**：⚠ mini 的 crontab 第 **16** 条（⚠ 读数包）与第 **56** 条（⚠ 观测产物）用的都是 **`/opt/homebrew/bin/python3`** ⇒ ⇒ **⚠ 那是个浮动指针**（⚠ 实测它现在指向 **3.15.2**，而仓里跑的多数命令用 **`/opt/homebrew/bin/python3.13`** ⇒ ⇒ **3.13.18**）⇒ ⇒ **⇒ CI 那边钉的是 `python-version: '3.13'`** ⇒ ⇒ **⇒ 三处不是同一个解释器**
  > - ⚠ **② MBP 侧同样**：⚠ `~/.local/bin/work-agent-daily-readings` · `~/.local/bin/work-agent-face-observations` · `~/.local/bin/work-agent-declaration-faces` ⇒ ⇒ **三条全是 `/opt/homebrew/bin/python3`**
  > - ⚠ **③ 它已经发生了（⚠ 不是假想）**：⚠ 本波我在 mini 上**手动**用 **3.13.18** 跑了一份读数包 ⇒ ⇒ **而 cron 那条跑的是 3.15.2** ⇒ ⇒ **⇒ 新包的回执当场报：「⚠ 解释器从 `3.15.2` 换到了 `3.13.18`」** ⇒ ⇒ **⇒ 环境面把它抓住了**（⚠ **这是 §5.173 的环境面第一次真机抓到东西**）⇒ ⇒ **⇒ 但代价是：那一轮判 `NOISY`**
  > - ⚠ **④ 危害**：⚠ **中**（⚠ **不产生假绿** —— ⚠ §5.173 的环境面与「只因出处变了」把噪声分出来了）⇒ ⇒ **但它让每一轮都带一个前提** ⇒ ⇒ **⇒ 趋势判据会一直喊 `NOISY`** ⇒ ⇒ **⇒ 那就是另一种噪声**（⚠ §5.170 的老教训：⚠ 一个恒真的判据等于没有判据）
  > - ⚠ **⑤ 要你点头的**：⚠ **① 把这几条的解释器【钉死】**（⚠ mini 的第 16 / 56 条 ＋ MBP 那三个包装脚本 ⇒ ⇒ 全部改成 **`/opt/homebrew/bin/python3.13`** ⇒ ⇒ **⇒ 与 CI 同一个解释器**）⇒ ⇒ **⚠ 代价**：⚠ 若将来 3.13 被卸载 ⇒ ⇒ cron 会**报错**（⚠ **⇒ 而那比「静默换解释器」好** —— ⚠ §5.52：⚠ **静默零比红更危险**）· ⚠ **② 就这样**（⚠ 让它浮动 ⇒ ⇒ 每次 homebrew 升级都会换一次解释器 ⇒ ⇒ 那一轮会报 `NOISY`）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **钉死的理由不是「好看」⇒ ⇒ 是【可复现】** —— ⚠ §5.52 的纪律：⚠ **同一段解析在两台机上必须给出同一个答案** ⇒ ⇒ **⇒ 而现在连【同一台机的两天之间】都不保证同一个解释器**）⇒ ⇒ **⚠ 而且这是机器级动作 ⇒ ⇒ 本波【没动】⇒ ⇒ 等你点头**
  > - ⚠ **⑥ 本波做了什么**：⚠ **① 让这件事【看得见】**（⚠ 环境面 ＋ 「只因出处变了」这一态 ⇒ ⇒ **⇒ 从前它藏在那个≈恒真的数里**）· ⚠ **② 没动任何 cron**（⚠ 机器级动作 ⇒ ⇒ **裁决在你手上**）
  > - ⚠ **⑦ ✅ §5.176 结项（⚠ 机器级动作 · 你已点头）**：⚠ **读数族那几条的解释器钉成 `/opt/homebrew/bin/python3.13`**（⚠ mini crontab 三行 · ⚠ MBP 三个包装脚本）⇒ ⇒ **⇒ 与 CI 同一个解释器** ⇒ ⇒ **⇒ 「换 homebrew 解释器」这件事不再自己发生** · ⚠ **⚠ 代价（如实记）**：⚠ **若 3.13 被卸载 ⇒ ⇒ cron 会直接报错** ⇒ ⇒ **⇒ 而那比「静默换解释器」好**（⚠ §5.52：⚠ **静默零比红更危险**）· ⚠ **备份**：⚠ mini 的 crontab ⇒ ⇒ `/tmp/crontab_backup_20261103.txt` · ⚠ MBP 的三个脚本 ⇒ ⇒ `~/.local/bin/backup-20261103/` · ⚠ **⚠ 而本波比本条登记【多改了 mini 的第 56 行】**（⚠ `declaration_drift_sweep`）—— ⚠ 登记只点了两行（⚠ 读数包 ＋ 观测产物）⇒ ⇒ **而那一行同样产读数产物、同样是那个浮动指针** ⇒ ⇒ **⇒ 留着它等于浮动指针还在** ⇒ ⇒ **⇒ 所以一并钉了**（⚠ **⇒ 要回退就是一行**）· ⚠ **⚠ 而 mini 上还有 4 行 work-agent 的 cron 仍浮动**（⚠ `cards_prune_orphans` · ⚠ `kems_reflux_candidates` · ⚠ `sched_health_check` · ⚠ `weekly_adjudication_check`）⇒ ⇒ ⚠ **它们不产读数产物** ⇒ ⇒ **⇒ 不在本条的射程内 ⇒ ⇒ 本波【没动】**· ⚠ **⚠ 而别的项目的 cron 一行没动** · ⚠ **结项说法是【指针已钉死】**（⚠ 不是「今天没漂」）
- [x] **128. ✅ **2026-11-04 已结项**（⚠ **裁决＝⑤② 只把平铺的那一家拉齐** · ⚠ **§5.177** · ⚠ `measured_from 2026-11-03T23:13:27Z` · 机器 `Mac-mini`）：⚠⚠⚥ 体检层的出处字段【形状不统一】—— ⇒ ⇒ **287 份读数用 `provenance` 块** · ⚠ **9 份把它【平铺在顶层】** ⇒ ⇒ **同一个东西两种形状** ⇒ ⇒ **精确路径登记盖不住** —— ⚠ **§5.173**（⚠ `measured_from 2026-11-02T13:01:34Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测（mini · 2026-11-02）**：⚠ 扫全部读数包的每一条读数 ⇒ ⇒ **带 `provenance` 块的 287 次** · ⚠ **平铺在顶层的 9 次** ⇒ ⇒ **只有 `rule_registry_scope_audit` 一家是平铺的**（⚠ `measured_from` / `machine_id` / `machine_node` / `os_system` / `os_release` / `os_machine` / `python_version_raw` 全在顶层 · ⚠ **它连 `provenance` 块都没有**）
  > - ⚠ **② 后果**：⚠ 登记是**精确路径匹配** ⇒ ⇒ `provenance.python_version_raw` 那条**盖不住**顶层那条 ⇒ ⇒ **⇒ 那一条读数会被算成「真变化」** ⇒ ⇒ **⇒ 而它是被 §5.173 新判据的【漏登记面】当场抓到的**
  > - ⚠ **③ 为什么会漏**：⚠ §5.62 立的「读数必须自带出处」契约**只覆盖探针**（⚠ `tests/test_probe_provenance_contract.py` 查 `*_probe.py`）⇒ ⇒ **体检不在它的射程内** ⇒ ⇒ **⇒ 体检可以不带 `provenance` 块**
  > - ⚠ **④ 危害**：⚠ **中**（⚠ 不产生假绿 —— ⚠ 它不会把「没变」说成「变了」⇒ ⇒ **但它把噪声带进了信号里** ⇒ ⇒ **⇒ 而「那个数≈恒真」这件事正是本波要治的** ⇒ ⇒ **⇒ 下一轮它若没有真变化，就会被误判成「真变化」**）
  > - ⚠ **⑤ 要你点头的**：⚠ **① 要不要把 §5.62 的出处契约【从探针扩到体检层】**（⚠ 即：凡产出读数的体检都必须带 `provenance` 块）⇒ ⇒ **⚠ 那要逐个体检改形状** ⇒ ⇒ **⚠ 而那会动到清单里每一条的读数形状** · ⚠ **② 只把平铺的那一家拉齐**（⚠ 治标 · ⚠ 一次改动）⇒ ⇒ **③ 维持现状、只让漏登记面盯着**（⚠ 现状已在本波落地）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ③（已做）→ ②**：⚠ **③ 零成本且已经落地**（⚠ 本波把平铺那条登记进了出处面 · ⚠ 且漏登记面能抓到它）⇒ ⇒ **② 才是把唯一的例外拉齐**（⚠ 一次改动）⇒ ⇒ **① 代价太大**（⚠ 要动 38 条读数的形状 ⇒ ⇒ **⚠ 那是改口径 ⇒ ⇒ 要点头**）
  > - ⚠ **⑥ 本波做了什么**：⚠ **① 把平铺那条登记进出处面**（⚠ 治标 ⇒ ⇒ 那个数从 33 降到 11）· ⚠ **② 让漏登记面能抓到它**（⚠ 防回归 · ⚠ 判据相对【仓级约定】判而不是相对登记本身）· ⚠ **③ 没动任何体检的读数形状**（⚠ 裁决仍在你手上）
  > - ⚠ **⑦ ✅ 2026-11-04 结项（⚠ 裁决＝⑤② 只把平铺的那一家拉齐 · ⚠ §5.177）**：⚠ **形状收进唯一一份实现**（⚠ `scripts/rule_registry_scope_audit.py` 的 `with_provenance()`）⇒ ⇒ ⚠ **合同测试以前自己拼了一遍平铺形状 ⇒ ⇒ 那是在照抄那个 bug** ⇒ ⇒ **⇒ 现在测试与生产引同一份** ⇒ ⇒ **⇒ 改一处就够** · ⚠ **出处面登记里那一条平铺路径随之作废**（⚠ `ENVIRONMENT_FIELDS` 只剩 `provenance.python_version_raw`）⇒ ⇒ ⚠ **谁再平铺 ⇒ ⇒ 漏登记面当场抓到它** · ⚠ **真机实测（mini）**：⚠ `scripts/rule_registry_scope_audit.py --json` ⇒ ⇒ **顶层只有 `provenance` 一个出处键** · ⚠ 块内 **7** 个键齐（⚠ `python_version_raw = 3.13.18`）· ⚠ **合同测试 33 ＋ 53 项全绿** · ⚠ **变异层 `s5164` 8/8**（⚠ 一层跨三个文件 · ⚠ 0 等价 · ⚠ 0 崩溃型）· ⚠ **⚠ 诚实边界**：⚠ 改形状之后旧包（平铺）与新包（块）之间的那一轮比较会报【真变了】⇒ ⇒ **那是【形状真的变了】⇒ ⇒ 不是假变化** ⇒ ⇒ **⇒ 再下一轮就干净**（⚠ 待真机跑两轮复核）· ⚠ **声明的住处**：`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` 的 §7 声明面
- [x] **126. ✅ **2026-11-02 已结项**（⚠ **§5.172** · ⚠ `measured_from 2026-11-02T12:15:54Z` · 机器 `Mac-mini`）：⚠⚠⚥ `red_attribution_audit` 的两半输入都齐了 ⇒ ⇒ **它从「永远 `SKIPPED`」改成「每天真跑」** ⇒ ⇒ **「红的归因」第一次真的每天刷新** —— ⚠ **§5.171**（⚠ `measured_from 2026-11-02T00:22:38Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 为什么它一直跑不了**：⚠ 清单里那一条写着「⚠ 需要两份已存在的观测产物（`--observations/--collect-dir`）⇒ ⇒ 本次没有 ⇒ ⇒ 不可判」⇒ ⇒ **⇒ 根因就是 §5.171 治的那一条**：⚠ **没人产观测产物**
  > - ⚠⚠⚥ **② ⚠⚠⚥ 订正：这一条登记时写下的前提【已被实测推翻】** —— ⚠ **② 原文写「采集目录那一半 ＝ 读数包目录 ⇒ ⇒ 它本来就有」⇒ ⇒ 【错】**
    ⇒ ⇒ ⚠ **实测（2026-11-02）**：⚠ 读数包里那 **36 条全是清单里的体检**（⚠ 探针**不在**清单里 ⇒ ⇒ 清单明文禁止）⇒ ⇒ **⇒ 包里零份探针载荷** ⇒ ⇒ **⇒ 没有一处 `declared_vs_measured`**
    ⇒ ⇒ ⚠ **⇒ ⇒ 所以 ③ 那个「改消费那一侧 vs 改采集那一侧」是个【假二选一】**（⚠ 消费那一侧【改成什么样】都对 ⇒ ⇒ 因为采集那一侧压根是空的）
    ⇒ ⇒ ⚠ **⇒ ⇒ 台账里的「已有什么」也会腐**（⚠ 登记时写下、没人复测 ⇒ ⇒ 半个波之后就不成立了）
  > - ⚠ **④ 危害**：⚠ **低**（⚠ **不产生假绿** —— ⚠ 它报的是 `SKIPPED` ＋ **写清了原因** ⇒ ⇒ **不是「折成没发现问题」**）⇒ ⇒ 但**「红的归因」每天都不刷新** ⇒ ⇒ **⇒ 「还红 / 已修未销账 / 新出现」这三者的【成因】看不见**
  > - ⚠ **⑤ 要你点头的**：⚠ **① 改消费那一侧**（⚠ 让 `_collect_payloads` 认读数包那种形状 ⇒ ⇒ **⚠ 那是改判据 ⇒ ⇒ 要点头**）· ⚠ **② 改采集那一侧**（⚠ 让读数包另外落一份 `探针名.py.json` ⇒ ⇒ **⚠ 那是多一份产物 ⇒ ⇒ §4.9「不再派生台账」**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **② 是为了一条判据多造一份产物** ⇒ ⇒ **那正是 §4.9 禁止的**）
  > - ⚠ **⑥ 本波（§5.172）做了什么**：⚠ **① 补上真正的生产者**（⚠ `declaration_drift_sweep --collect-dir` ⇒ ⇒ **落一份【机器可读的声明面】到仓外**）· ⚠ **② 消费那一侧只改【默认路径】**（⚠ 形状一个字没动 ⇒ ⇒ **§5.154 那个夹具第一次真的像生产里的东西**）· ⚠ **③ 解冻**（⚠ 清单里从 `SKIPPED` 挪到能跑）· ⚠ **④ 新判据 `scripts/attribution_readiness_audit.py`**（⚠ 判「这条链此刻跑不跑得通」）· ⚠ **⑤ 机器级各一条 `0 6 * * *`**
    ⇒ ⇒ ⚠ **⚠ 真机读数（mini）**：⚠ 红面 **22** ⇒ ⇒ **声明腐 6 · 不可判 16** · ⚠ 可归因率 **27%**（⚠ **此前这一栏恒是 0/22**）
    ⇒ ⇒ ⚠ **⚠ 而且那份合同测试此前在验一个【谁都不产出】的形状**（⚠ 夹具注释写着「同实际采集器一致」⇒ ⇒ **而那个实际采集器此前不存在**）⇒ ⇒ **⇒ 现在有了 ⇒ ⇒ **⇒ 且这条合同被【机检】钉死**
  > - ⚠ **⑦ 剩下的**：⚠ **那 16 条永远归不了因**（⚠ 全是形态侧 ⇒ ⇒ **采集补得再全也归不了**）⇒ ⇒ **⇒ 那是 #127**
- [ ] **134. ⚠⚠⚥ 「在册红」这个概念对【间歇性红】不够用 —— ⇒ ⇒ 一次观测说明不了它 ⇒ ⇒ 也许该有一个【抖动率】的口径** —— ⚠ **§5.171 / §5.172**（⚠ `measured_from 2026-11-03T23:13:27Z`（⚠ 本地日 **2026-11-04**）· 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 为什么另立**：⚠ 这一条原先写在 **#125 ③之二** 里 ⇒ ⇒ ⚠ **#125 已于 2026-11-04 按裁决结项**（⚠ 裁决＝⑤① 谁刷 ＋ ⑤② 跨机不做）⇒ ⇒ **⇒ ⇒ 那条观察不许跟着 #125 一起消失** ⇒ ⇒ **⇒ 本条是它的去处**
  > - ⚠ **② 实测（mini · 2026-11-01）**：⚠ `bot_dispatch_probe::--fail-on-declaration-drift` 在 mini 上 **10-29 ＝ 10 · 10-30 ＝ 0 · 11-01 ＝ 10**（⚠ 两次独立跑、逐条一致）⇒ ⇒ **⇒ 那一面在两个值之间摆** ⇒ ⇒ **⇒ 而「在册红」是二值的**（⚠ 在册 ⇒ ⇒ 闸放过它 · ⚠ 不在册 ⇒ ⇒ 闸把它当成新事故）⇒ ⇒ **⇒ 两种登记都会出错**
  > - ⚠ **③ 为什么难**：⚠ **只有【多次观测】才说明得了** ⇒ ⇒ ⚠ **抖动率＝一个时间窗内的口径** ⇒ ⇒ ⚠ **⇒ ⇒ 而那要新的观测产物** ⇒ ⇒ ⚠ **⇒ ⇒ §4.9 说「不再加台账 / 不再造读数总线」** ⇒ ⇒ **⇒ ⇒ ⇒ 本条默认【不开】**
  > - ⚠ **④ 危害**：⚠ **中**（⚠ 不产生假绿 —— ⚠ 但它让间歇性红在登记层被误读）· ⚠ **⑤ 触发条件**：⚠ 某天真要处置某一条在册红 ⇒ ⇒ 那时才值得为它写一个面 · ⚠ **⑥ 本波（§5.177）做了什么**：⚠ **只登记**（⚠ 不造判据、不加面）
- [ ] **135. ⚠⚠⚥ mini 的 `/Volumes/Model` 此刻【不存在】—— ⇒ ⇒ 而契约表说「本机存在＝是」⇒ ⇒ 合同测试当场报出 ⇒ ⇒ 而 mini 的 oMLX 权重现在在 `/Volumes/Lex/omlx-weights/**`** —— ⚠ **§5.177 顺带撞上的**（⚠ `measured_from 2026-11-03T23:20:36Z`（⚠ 本地日 **2026-11-04**）· 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测（mini · 2026-11-04）**：⚠ `ls /Volumes` ⇒ ⇒ **只有 `Lex`**（⚠ `Macintosh HD` 是软链 · ⚠ `Bionic` 是系统镜像）⇒ ⇒ **`/Volumes/Model` 不存在** ⇒ ⇒ `tests/test_agents_md_contracts.py::MiniPresenceContract::test_declared_presence_matches_reality` ⇒ ⇒ **红**（⚠ 契约表两行：`/Volumes/Model` ＋ `/Volumes/Model/LMStudio/**`）
  > - ⚠ **② 而权重没丢**：⚠ `~/omlx/app-models` 的软链（⚠ 11 条 · 落点 `Nov 3 12:57`）⇒ ⇒ **全部指向 `/Volumes/Lex/omlx-weights/lmstudio/**`** ⇒ ⇒ ⚠ **目标全部可达** ⇒ ⇒ **⇒ 权重搬到了 `Lex` 那块卷上**
  > - ⚠ **③ 身份对得上**：⚠ `/Volumes/Lex` 的 APFS UUID = `69B4517B-C234-404A-B774-2D693E87EB33` ⇒ ⇒ **与 §5.79 记录的 mini `/Volumes/Lex` 是同一个卷** ⇒ ⇒ ⚠ **⇒ ⇒ 不是「新卷」、是「同一块卷上又搬了权重」**
  > - ⚠ **④ 那块盘是什么**：⚠ `diskutil` ⇒ ⇒ `/dev/disk6`（external · physical · **2.0 TB**）⇒ ⇒ APFS 容器 `disk7` ⇒ ⇒ ⚠ **容器里只有 `Lex` 一个卷（144.3 GB 已用 / 1.9 TB 未分配）**
  > - ⚠ **⑤ 两种可能，本仓判不了**：⚠ **① 那次搬迁是「最终落位」** ⇒ ⇒ ⚠ **契约表那两行该改写（mini ＝ 权重在 `/Volumes/Lex`）** · ⚠ **② 那次搬迁是「临时腾挪」**（⚠ `My Passport` 还没接回来）⇒ ⇒ ⚠ **那契约表没说错，是机器态**
  > - ⚠ **⑥ 要你点头的**：⚠ **① mini 的权重卷以哪个为准**（⚠ 若以 `/Volumes/Lex` 为准 ⇒ ⇒ ⚠ **契约表两行 ＋ §5.78/§5.79 的两机对照都要跟着改**）· ⚠ **② 还是等 `My Passport` 接回来再看**（⚠ ⇒ ⇒ **那本条就挂着**，⚠ 而**合同测试会一直红** ⇒ ⇒ **⇒ ⇒ 那是一条【已知的红】** ⇒ ⇒ **⇒ 要不要登记进 `docs/GATE-BASELINE.json` 的在册红** ⇒ ⇒ **⇒ 那是另一问**）
  > - ⚠ **⑦ 危害**：⚠ **中**（⚠ 不产生假绿 —— ⚠ 它把「契约表说存在、实物不存在」当场点出来）· ⚠ **但它让「mini 全量套件全绿」这句话今天不成立**（⚠ 4203 项里那 1 处失败就是它）
  > - ⚠ **⑧ 本波（§5.177）做了什么**：⚠ **只登记**（⚠ **没改契约表那两行** ⇒ ⇒ **因为「① 还是 ②」是机器级事实 ⇒ ⇒ 本仓判不了** ⇒ ⇒ **⇒ 要人点头**）
- [ ] **136. ⚠⚠⚥ MBP 的读数链被换道了 —— ⇒ ⇒ 于是今天 07:30 那一轮【39 条体检一次都没被比较过】⇒ ⇒ 而那【不是判据坏了、是链条指错了树】** —— ⚠ **§5.178**（⚠ `measured_from 2026-11-04T10:09:48Z` · 机器 `mbp`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测（MBP · 2026-11-04）**：⚠ crontab 第 55 行 ＝ `30 7 * * * /opt/homebrew/bin/python3.13 $HOME/Project/work-agent/scripts/daily_readings.py` ⇒ ⇒ **读的是【主检出】**
  > - ⚠ **② 而主检出是别人的活儿**：⚠ 分支 **`feat/compute-i9-01-onboarding`** @ `4952a6d`（⚠ `2026-11-02 16:16:17`）· ⚠ **8 处未提交改动** ⇒ ⇒ ⚠ **⇒ ⇒ 本波一个字没碰**
  > - ⚠ **③ 后果**：⚠ 那个包的 `tree_root = /Users/xiamingxing/Project/work-agent` · ⚠ `code_identity = null`（⚠ 那棵树的 `daily_readings.py` 里 `code_identity` 出现 **0** 次 ⇒ ⇒ **早于 §5.175**）⇒ ⇒ **⇒ 「读数对应哪一份代码」在 MBP 上判不出来**
  > - ⚠ **④ 而回执直接判「不可比」**：⚠ `state = INCOMPARABLE` · ⚠ `compared = 0` · ⚠ 被跳过 **8** 份 ⇒ ⇒ 其中 **4** 份理由是「**不是同一棵树**（`…work-agent-readings` ≠ `…work-agent`）」⇒ ⇒ ⚠ **读数机制本身判对了**（⚠ 「不可比 ≠ 没变」逐条点名）⇒ ⇒ **⇒ ⇒ 坏的不是判据，是【链条指错了树】**
  > - ⚠ **⑤ 换道的时间线**：⚠ `readings-20261103T043608Z.json`（⚠ = 11-03 12:36 local）＝ 部署检出 ⇒ ⇒ `readings-20261103T233052Z.json`（⚠ = 11-04 07:30 local）＝ 主检出 ⇒ ⇒ **换道发生在两者之间**
  > - ⚠ **⑥ 而包装脚本【没坏】**：⚠ `~/.local/bin/work-agent-daily-readings`（⚠ §5.164 建的）**还在** ⇒ ⇒ ⚠ 在 cron 的最小 PATH 下实测 `git fetch -q origin main` ⇒ ⇒ **`exit 0`**（⚠ 凭据助手报 `gh: command not found` ⇒ ⇒ **但仓库公开 ⇒ ⇒ 不致命**）⇒ ⇒ **⇒ ⇒ 「绕过它」不是被迫的**
  > - ⚠ **⑦ 本波已把修法【当场验通】**：⚠ 实跑一次包装脚本（⚠ 前置自查：部署检出 **0** 个本地提交 ⇒ ⇒ `reset --hard` 不丢东西）⇒ ⇒ **exit 0** ⇒ ⇒ 新包 `readings-20261104T100948Z.json`：`tree_root` 回到部署检出 · ⚠ `code_identity = CLEAN`（⚠ `git_head = 18fd899`）· ⚠ 回执 `state = COMPARED` · ⚠ **`compared = 39`**（⚠ **从 0 回到 39**）⇒ ⇒ ⚠ **⇒ ⇒ 明天 07:30 那条 cron 仍是裸脚本 ⇒ ⇒ ⇒ 换道会再来一次 ⇒ ⇒ ⇒ 所以要改的是【cron 那一行】**
  > - ⚠ **⑧ 要你点头的**：⚠ **① 把 MBP crontab 第 55 行改回 `~/.local/bin/work-agent-daily-readings`**（⚠ **机器级写 crontab** ⇒ ⇒ **⇒ ⇒ 本波不代改**）· ⚠ **② 或者**：⚠ **承认「MBP 的读数读的是主检出」** ⇒ ⇒ ⚠ **⇒ ⇒ 那就得让主检出也「身份可判」**（⚠ 它在别人的分支上 ⇒ ⇒ **⇒ ⇒ 做不到** ⇒ ⇒ **⇒ ⇒ ⇒ 所以这条路代价更大**）
  > - ⚠ **⑨ 危害**：⚠ **中-高**（⚠ 不产生假绿 —— ⚠ 回执如实报了 `INCOMPARABLE`）· ⚠ **但「MBP 的读数每天在跑、看起来很热闹」这件事今天是假的** ⇒ ⇒ **⇒ ⇒ 39 条体检的「变了没有」在 MBP 上没人知道**
  > - ⚠ **⑩ 本波（§5.178）做了什么**：⚠ **量清了 ＋ 实跑验通了修法 ＋ 登记** ⇒ ⇒ **没改 MBP 的 crontab** ⇒ ⇒ **没碰主检出那 8 处改动**
- [ ] **110. ⚠⚠⚥ 「声明腐」分成两种 —— 【追一次就稳】改文档就行；【追完立刻又腐】改文档【解决不了】，它问的是【这个指标该不该进声明面】** —— ⚠ **§5.155**（⚠ `measured_from 2026-10-31T02:30:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ **一次读**只看得见「声明 ≠ 实测」⇒ ⇒ **看不出这个差是【一次性的】还是【一直在动】** ⇒ ⇒ **分两类必须靠【两次读】**
  > - ⚠ **② 本波已做**：⚠ **一条声明的订正 ＋ 实证**（⚠ mini `home.wired_lines` 声明 0 ⇒ 实测 1 ⇒ ⚠ **改声明 ⇒ 探针 exit 3 ⇒ exit 0** ⇒ ⇒ **该面由红转绿**）· ⚠ **只改 mini 那一份**（⚠ mbp 实测 0 = 声明 0 ⇒ ⇒ **逐机器订正**）
  > - ⚠ **③ 本波还订正了上一波（§5.154）的一条结论**：⚠ 那里说 `card_records.history_rows*` 属「追完立刻又腐」⇒ ⇒ **那是从「回灌器会写」推出来的、不是量出来的** ⇒ ⇒ **本波两次读相隔 12 分钟实测一字不差** ⇒ ⇒ **它其实也是「追一次就稳」** ⇒ ⇒ **§5.154 那句话是错的，已在本波订正**
  > - ⚠ **④ 要你点头的**：⚠ **那 32 条不可判的红，要不要再按【追一次就稳 / 追完立刻又腐】分一遍**（⚠ 判据已经写好：`scripts/declaration_stability_audit.py` ⇒ ⚠ **吃两份已存在的观测产物** ⇒ ⚠ **只读**）
  >   - ⚠ ① **分**（⚠ 一次读只能看出「声明 ≠ 实测」⇒ ⇒ **要分就得有两份观测**⇒ ⇒ **得先有第二份快照**⇒ ⇒ **先只对能取到两份的那几条做**）
  >   - ⚠ ② **不分**（⚠ 保持「形态逐面而异」⇒ ⇒ 每次要处理某条红时再单独查）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ②**（⚠ **没有第二份快照就分不了** ⇒ ⇒ ① 在快照补齐前是空的 ⇒ ⇒ **② 与「按需处置」一致**；⚠ 而 `home.wired_lines` 那条已经证明了：**能分的时候，处置差别很大**）
  > - ⚠ **⑤ 危害**：⚠ **中**（⚠ 不产生假绿；⚠ 但**拿错药**—— ⚠ 对「追完立刻又腐」的指标去改文档 ⇒ ⇒ **改完还会腐 ⇒ ⇒ 白忙**）
  > - ⚠ **⑥ 本波做了什么**：⚠ **改了能改的那一条 ＋ 把两类分开的判据写出来 ＋ 订正了上一波的错误结论**（⚠ **没改任何口径声明的处置规则** ⇒ ⇒ **口径裁决仍在你手上**）
  > - ⚠ **⑦ ✅ 2026-10-31 已交付（⚠ §5.157 波 · 按 2026-10-28 的授权「按最优解处理」自决并记录）**：⚠ **① 7 条全部改成【下限声明 ≥ N】**（⚠ **不是移出声明面** —— ⚠ 用户点的是「下限形态」）⇒ ⇒ **② 旧的「建议移出声明面」标记已逐条换成「已写成下限」**⇒ ⇒ **③ 两机 5/5 探针 exit 0**
- [x] **111. ✅ **2026-10-31 已执行**：⚠⚠⚥ `card_records.history_rows*` 那三条的【漂移周期】还没量出来 —— ⇒ 「12 分钟内没动」不等于「追一次就稳」** —— ⚠ **§5.155**（⚠ `measured_from 2026-10-31T02:44:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ 两次读相隔 **12 分钟** ⇒ ⇒ `history_rows` **398 ⇒ 398** · ⚠ `history_rows_imported` **392 ⇒ 392** · ⚠ `history_rows_adjudication` **6 ⇒ 6** · ⚠ `history_rows_signed` **398 ⇒ 398** ⇒ ⇒ **一字不差**
  > - ⚠ **② 但这不能直接说「追一次就稳」**：⚠ **12 分钟窗口内没动 ≠ 永远不动** ⇒ ⇒ **真要下那个结论，得先知道这个量的更新周期**（⚠ 声明写的是 392 ⇒ ⇒ **它已经动过一次**（392 ⇒ 398）⇒ ⇒ **它是一个会长的量**）
  > - ⚠ **③ 要你点头的**：⚠ **要不要为这类「会长的量」在声明面里换一种写法**（⚠ ⚠ **注意：这是改口径 ⇒ ⇒ 要点头**）
  >   - ⚠ ① **给「会长的量」单列一种声明形态**（⚠ 比如「≥ 392 且随回灌增长」⇒ ⇒ **它就不会因为增长而变红** ⇒ ⇒ 但**它也就失去了「核对绝对值」的能力**）
  >   - ⚠ ② **每次刷**（⚠ 维持现状：回灌后手工刷一次声明 ⇒ ⇒ **简单，但会反复腐**）
  >   - ⚠ ③ **把这类指标从声明面拿掉**（⚠ **声明面只放【稳定的量】** ⇒ ⇒ **最干净，但少了一层核对**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ③**（⚠ **声明面的价值在于「能长期对得上」**⇒ ⇒ **一个每次都腐的格子在那里 ⇒ ⇒ 只会让人习惯忽略它** ⇒ ⇒ **而那比没有更坏**；⚠ 但**这要你先确认：这些格子有没有人真的在看**）
  > - ⚠ **④ 危害**：⚠ **低**（⚠ 不产生假绿；⚠ 只是**一个会反复腐的格子** ⇒ ⇒ **久了就没人信它**）
  > - ⚠ **⑤ 本波做了什么**：⚠ **只量了两次读 ＋ 把边界说清**（⚠ **没改声明面形态** ⇒ ⇒ **裁决仍在你手上**）
  > - ⚠ **⑦ ✅ 2026-10-31 已交付（⚠ §5.157 波 · 按 2026-10-28 的授权「按最优解处理」自决并记录）**：⚠ **① 三次读把漂移周期量出来了**（⚠ 1 分钟 / 4.5 小时 / 35 分钟 ⇒ ⇒ 398/6/398 → 400/8/400）⇒ ⇒ **② 判据升级成【下限声明 ≥ N】**（⚠ mini `card_records` 探针 ⇒ ⇒ **exit 7 ⇒ exit 0**）⇒ ⇒ **③ 而「短窗口看不见」这件事本身成了新证据**（⚠ §5.157：两机各跑两遍全 13 探针 ⇒ ⇒ **63/59 条路径全部不变** ⇒ ⇒ **而它 4.5 小时后才动** ⇒ ⇒ **两次读不足以当准入判据**）
- [x] **112. ✅ **2026-10-31 已执行**：⚠⚠⚥ 声明面的【准入】没规矩 —— ⇒ 一个会自己长的指标进来，就会一直腐 ⇒ ⇒ 而「该不该进声明面」这件事没人判** —— ⚠ **§5.155**（⚠ `measured_from 2026-10-31T02:30:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > - ⚠ **① 实测**：⚠ 声明面现有 **64** 条去重路径（⚠ 191 个实例）⇒ ⇒ **其中会自己长的那些没有单独标记** ⇒ ⇒ **它们每次回灌后都变成一条红**
  > - ⚠ **② 本波已做**：⚠ **新判据 `scripts/declaration_stability_audit.py`**（⚠ 只读 · ⚠ 非探针 · ⚠ **不加判红面** ⇒ ⇒ **门禁面仍 41 · 探针数仍 13**）⇒ ⇒ **它能分开「追一次就稳」与「追完立刻又腐」** ⇒ ⇒ **但【该不该进声明面】是口径裁决 ⇒ ⇒ 判据不替你判**
  > - ⚠ **③ 要你点头的**：⚠ **要不要给声明面加一条准入规矩**
  >   - ⚠ ① **加**（⚠ 「**会自己长的量不进声明面**」⇒ ⇒ **或进来就必须写成「≥ N」这种不会腐的形态** ⇒ ⇒ **代价：少了几格绝对值核对**）
  >   - ⚠ ② **不加**（⚠ 保持现状 ⇒ ⇒ **每次回灌后刷一次** ⇒ ⇒ **简单，但会反复腐**）
  > - ⚠ ⇒ ⇒ ⚠ **我倾向 ①**（⚠ **理由与 `#111` 一样**：⚠ **一个每次都腐的格子 ⇒ ⇒ 久了就没人信它 ⇒ ⇒ 而那比没有更坏**；⚠ 且**它现在就在腐** ⇒ ⇒ **不是假想问题**）
  > - ⚠ **④ 危害**：⚠ **中**（⚠ 不产生假绿；⚠ 但**「在册红」里混着【本该刷的】与【真坏了的】** ⇒ ⇒ **处置清单会被稀释**）
  > - ⚠ **⑤ 本波做了什么**：⚠ **把两类分开 ＋ 给出实证**（⚠ **没改准入规矩** ⇒ ⇒ **裁决仍在你手上**）
- [x] **92. ✅ **2026-10-30 已执行**：散文里的【条数声明】现在有机器校核了 —— ⚠ **一条只读判据 ＋ 合同测试 ＋ 变异层** —— ⚠ **§5.146**（⚠ `measured_from 2026-10-30T09:22:08Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-30T07:58:04Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64` · `machine_node Mac-mini`）：
  > - ⚠ **① 现象**：`docs/DOC-LAYERS.md` §4 写着「登记 **23** 项资产」「单位实验网的 **8** 项」⇒ ⇒ 而 `config/assets.json` 实测是 **26** 项资产、其中 `work_lab` **11** 项（⚠ `um870` 三项 ＋ `intel-mini-01..08`）⇒ ⇒ **声明面与实物差着 3 项**
  > - ⚠ **② 本波已按实物订正**（⚠ 共 **10** 处）⇒ ⇒ 但 ⚠ **订正动作本身是手工的** ⇒ ⇒ ⚠ **下一次加资产时它会再腐** ⇒ ⇒ ⚠ **没有任何判据盯着它**
  > - ⚠ **③ 顺带查实同族的另一条**：`scripts/ops_engine/config/ops_config.json` 的节点数声明写着「**8** 项」⇒ ⇒ 实测是 **11** 项（⚠ `nodes` 4 台 ＋ `bots_fleet` 7 台）⇒ ⇒ 同一类腐
  > - ⚠ **④ 要你点头的三件**：⚠ **① 给散文的条数声明配机检**（⚠ 纯读数 · ⚠ 不改措辞 · ⚠ 判据从【实物】推）· ⚠ **② 只手工订正，先不配机检** ⇒ ⇒ 那它会再腐 · ⚠ **③ 先不动**
  > - ⚠ **⑤ 我倾向 ①**（⚠ 代价是又一条只读判据 · ⚠ 但这类腐**每次都靠人眼发现** ⇒ ⇒ 人眼不是机制）
  > - ⚠ **⑥ ✅ 2026-10-30 已交付（⚠ §5.146 波 · 按 2026-10-28 的授权「按最优解处理」选了 ①）**：⚠ **① 一条只读判据**（⚠ `scripts/declared_count_audit.py`）⇒ ⇒ **三个面分开报**（⚠ `anchored` 认领了的逐条对账 · ⚠ `unanchored` 没人认领的报原文 · ⚠ `historical` 不参与对账但要报数）⇒ ⇒ **四态**（⚠ `INTACT` / `DRIFT` / `BROKEN` / `UNJUDGEABLE` ⇒ ⇒ **漂 ≠ 破 · 不可判 ≠ 没坏**）；⚠ **② 只产读数、不判红 ⇒ ⇒ 退出码恒 0 ⇒ ⇒ 门禁面仍 41 · 探针数仍 13**；⚠ **③ 合同测试 54 项**（⚠ hermetic ＋ 真仓断言 ＋ 仓规）· ⚠ **变异层 `s5145` 25 点 · 25/25 全被抓住**（⚠ **0 等价 · 0 崩溃型**）⇒ ⇒ **真仓断言钉住「每个量都还被认领」**（⚠ **锚点失配会让声明静默消失** —— ⚠ 本波真踩到过）；⚠ **④ 判据当场抓到两处真腐并已订正**（⚠ 「11 条锚点」⇒ ⇒ **14** · ⚠ 「（前三项）」⇒ ⇒ 「（`um870` 三项）」⇒ ⇒ 那一格才够得着 `group_count` 那个锚点）；⚠ **⑤ 本波自己修掉两个洞**（⚠ **加粗的数字不算「像条数声明」⇒ ⇒ 真机上漏掉了两处** · ⚠ **历史叙述只要长着现役声明的形状就会混进对账面**）；⚠ **⑥ 真机读数**（⚠ `measured_from 2026-10-30T09:22:08Z` · 机器 `Mac-mini`；⚠ **MBP 同款**：`measured_from 2026-10-30T09:51:03Z` · `machine_id mbp-Darwin-27.0.0-arm64` · `machine_node mbp` ⇒ ⇒ **两机逐项一致**）⇒ ⇒ 裁决 **`UNJUDGEABLE`**（⚠ 面 ① `INTACT`（⚠ 6 个量 · 14 条声明全对得上）· ⚠ 面 ② `UNJUDGEABLE`（⚠ **2 处没人认领**）· ⚠ 面 ③ `INTACT`（⚠ 3 处历史叙述））；⚠ **⑦ 另一条待办**：⚠ 面 ② 报出的其中一处**就是 USER-ACTIONS #91 的那一条**（⚠ 「其余 **10** 条无名」）⇒ ⇒ **它会一直报到 #91 被结项为止**
- [ ] **91. ⚠⚠⚥ §3.1 第 ② 条的「各归各的 L1 台账」现在有判据了 —— ⚠ 而真机读数判出【两处漂】 —— ⚠ **§5.144**（⚠ `measured_from 2026-10-30T07:58:04Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-30T07:58:04Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64` · `machine_node Mac-mini`；⚠ **MBP 同款**：`measured_from 2026-10-30T07:59:39Z` · `machine_id mbp-Darwin-27.0.0-arm64` · `machine_node mbp` ⇒ ⇒ **两机逐项一致**）：
  > - ⚠ **① 现象**（⚠ **漂 ≠ 破**）：⚠ **家庭域台账写的是别名 `macmini`，而注册表写 `mini`**（⚠ token 边界口径 ⇒ ⇒ 点名点不到）· ⚠ **单位域的域级台账 `reports/UM870_AUDIT.md` 只点名了 `um870`**（⚠ 其余 **10** 条越域资产无名）
  > - ⚠ **② 为什么是「漂」不是「破」**：⚠ **两域的权威指针不交**（⚠ 面 ④ 那一条 `INTACT`）⇒ ⇒ 「各归各的」这件事**没被破**；⚠ 漂的是**台账的逐条点名**（⚠ 台账太粗 ／ 用了别名）
  > - ⚠ **③ 危害**：⚠ 域级台账只点名 **1 / 11** ⇒ ⇒ **那 10 条单位域资产的「谁裁决过它」没有回执可追** ⇒ ⇒ ⚠ 而这正是 §3.1 第 ② 条要防的那件事（⚠ 单位域事实进家庭域管道）
  > - ⚠ **④ 要你点头的**：⚠ **① 改台账**（⚠ 家庭域那份点名 `mini` · ⚠ 单位域那份逐条点名 11 条）⇒ ⇒ ⚠ **改动落在仓外**（⚠ `local-ops` 与单位域台账）⇒ ⇒ **不是本仓能单干的** · ⚠ **② 改注册表**（⚠ 把 `mini` 改成 `macmini`）⇒ ⇒ ⚠ **那是改声明面** ⇒ ⇒ 要点头 · ⚠ **③ 先不动** ⇒ ⇒ 那条漂继续存在（⚠ 但**现在有人看着了**）
  > - ⚠ **⑤ 我倾向 ①**（⚠ 台账才是裁决路径的那一份 ⇒ ⇒ 让注册表跟着别名走 ⇒ ⇒ 等于把「别名」升成事实）
- [x] **90. ✅ **2026-10-30 已执行**：方案文档的【§5.x 小节被追加进了 §7 的正文】那个洞已经从根上堵掉 —— ⚠ **纯搬移 ＋ 一条结构契约** —— ⚠ **§5.145**（⚠ `measured_from 2026-10-30T09:05:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-29T14:38:52Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64` · `machine_node Mac-mini`）：
  > - ⚠ **① 现象**：⚠ §5.141（⚠ `###` 标题在 §5 区里）的小节体**一路跨过 `## 6.` 与 `## 7.`** ⇒ ⇒ ⇒ **§5.142 与 §5.143 都被物理地放在 §7 的正文范围内** ⇒ ⇒ ⇒ **⇒ 而 `plan_coverage_probe.audit_sheet` 扫的是「当前口径区」＝ §0.1 / §7 / §10** ⇒ ⇒ ⇒ **⇒ 它会把 §5.x 的【过程记录】当成【现役声明】**
  > - ⚠ **② 本波当场踩到**：⚠ §5.143 里那句「11 个探针全部 `CONSISTENT`」⇒ ⇒ **被读成「声明 11 个探针」** ⇒ ⇒ 与仓里实物的 **13** 个对不上 ⇒ ⇒ **守卫 `plan_coverage_probe --fail-on-plan-drift` 当场红（exit 2）** ⇒ ⇒ ⚠ **⇒ 而这句话本身是【对的】**（⚠ 那一轮确实有 11 个探针参与交叉验证）⇒ ⇒ **⇒ 这就是【过程记录被当现役声明】的典型形态**
  > - ⚠ **③ 判据自己的意图就写着「§5.x 是过程记录」**（⚠ `plan_coverage_probe.audit_sheet` 的注释：⚠ 「**§5.x 是过程记录**，⚠ 当年写「10 个探针」是对的，⚠ **不算漂移**」）⇒ ⇒ **⇒ 而实现没排除落在 §7 范围内的 §5.x 小节** ⇒ ⇒ **⇒ 意图与实现对不上**
  > - ⚠ **④ 要你点头的两件**：⚠ **① 把 §5.140–143 那几节挪回 §5 区**（⚠ **纯搬移，不改一个字** · ⚠ 结构面）· ⚠ **② 给判据加一条「§5.x 小节不参与当前口径区扫描」**（⚠ **改判据 ⇒ ⇒ 要点头**）
  > - ⚠ **⑤ ✅ 2026-10-30 已交付（⚠ §5.145 波）**：⚠ **① 纯搬移** ⇒ ⇒ §5.140–144 那 **5** 节（⚠ **460** 行）从文档尾部搬回 **§5 区末尾**（⚠ **一个字未改**）⇒ ⇒ **§7 区间里 §5.x 小节 = 0 个** ⇒ ⇒ 守卫的 §7 那项从 **DRIFTED** 回到 **CONSISTENT**；⚠ **② 一条仓规合同测试** ⇒ ⇒ 钉在 `tests/test_plan_coverage_probe.py`（⚠ hermetic 三项 ＋ **真仓断言两项**）⇒ ⇒ 下一波再把 §5.x 追加在尾部 ⇒ ⇒ **CI 当场红**；⚠ **③ 判据逻辑一个字没改**（⚠ 门禁面仍 41 · ⚠ 探针数仍 13 · ⚠ CI 的 run 块仍 70）；⚠ **④ 另一个选项【没做】**（⚠ 「给判据加一条排除规则」⇒ ⇒ **那是改判据 ⇒ ⇒ 要点头**）⇒ ⇒ 按 2026-10-28 的授权选了**成本更低、风险更小**的那条（⚠ 结构面修好 ＋ CI 钉住）⇒ ⇒ **改判据那条留着**；⚠ **本条结项**
  > - ⚠ **⑤ 危害**：⚠ **低**（⚠ 最多让措辞被读成声明、守卫假红）· ⚠ **但它是【每加一波就会复发】的形状** ⇒ ⇒ ⚠ **⇒ 不修的话，下一波的 §5.144 大概率再踩一次**
- [ ] **89. ⚠⚠⚥§【方案自己给自己的数据分级承诺】今天是破的 —— 单位域 `work-docs` 正落在个人检索层的覆盖里** —— ⚠ **§5.142**（⚠ `measured_from 2026-10-29T13:45:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-29T13:45:00Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64` · `machine_node Mac-mini`）：
  > - ⚠ **① 这条是什么**：⚠ §3.1 第 **6** 条「知识摄入与索引必须带 `data_class`；**单位域资料默认不进个人检索层与个人记忆体**」—— ⚠ **2026-10-29 你已点头** ⇒ ⇒ 它是**既有不变量**了（⚠ USER-ACTIONS **#85** 的 ①）
  > - ⚠ **② 机器读数（⚠ §5.142 的 `unit_exposure` 那一条）**：⚠ **破了** —— ⚠ 单位域 **`work-docs`** 落在个人检索层的覆盖里（⚠ 摄入根：`kos.l4_root` ＋ `cockpit.l4_documents_root`）⇒ ⇒ **⚠ 这正是 §5.107 那份 S9 实测的复现**（⚠ `KOS_L4_ROOT` 默认 `~/Documents` ＋ cockpit `L4_DOCUMENTS_ROOT` 都指着它）
  > - ⚠ **③ 判定面的三个数**：⚠ **守住 12 · 破了 1 · 不可判 3**（⚠ 仓内确定性那一份：**12 / 0 / 3**）⇒ ⇒ ⚠ **不可判 ≠ 零 ≠ 没破**
  > - ⚠ **④ 不可判的 3 条（⚠ 逐条点名）**：⚠ `omostation:.omo/_truth/registry/memory-rbac.yaml`（⚠ 记忆 RBAC 没有域维度）· ⚠ `omostation:omo_cards_migrate.py`（⚠ 回灌器不写那一列）· ⚠ `local-ops:bin/funes-push.sh`（⚠ 出境闸只查密钥形态）⇒ ⇒ **本仓判不了**
  > - ⚠ **⑤ 连带的撤回**：⚠ §8 负向清单里那条「不把单位域资料喂进个人检索层（除非你否掉第 6 条不变量）」**已撤** ⇒ ⇒ **那条风险从此不再被「接受」** ⇒ ⇒ 而现实是**它正在发生** ⇒ ⇒ **这条不许再被折成「已知且接受的风险」**
  > - ⚠ **⑥ 要你点头的三件**（⚠ 本波【不替你选】）：
  >   - ⚠ **① 把单位域挪出个人检索层覆盖**（⚠ 改 `KOS_L4_ROOT` / cockpit `L4_DOCUMENTS_ROOT` ⇒ ⇒ **改运行时行为 ⇒ ⇒ 要点头**；⚠ 代价：要重新建 KOS 索引）
  >   - ⚠ **② 先只收窄【索引层】不动配置**（⚠ 给 KOS 索引项加 `data_class` ＋ 单位域条目默认拒答 ⇒ ⇒ 改动在**别的仓** ⇒ ⇒ 要连仓）
  >   - ⚠ **③ 先不动** ⇒ ⇒ 那这条继续报「破了」（⚠ **⚠ 而 §8 那一行已经撤了 ⇒ ⇒ 撤了还继续破 ⇒ ⇒ 那是【已知且未接受的风险】** ⇒ ⇒ 建议别选这条）
  > - ⚠ **⑦ ⚠ §5.160 波补录（2026-10-31）**（⚠ **破约没修，但破约现在机器可见**）：
  >   - ⚠ **① 家庭域那一半现在也守了**：⚠ 新判据 `home_private_exposure` 上线（⚠ **之前机器上只有单位域那一条 ⇒ ⇒ 家庭域静默破约**）⇒ ⇒ **实测（2026-10-31 · mini · `measured_from 2026-10-31`）：守住 12 · 破了 2 · 不可判 3**（⚠ 比 §5.142 多的那一条就是家庭域 `family` ⇒ ⇒ **3,519** 个文件 / **7.87 GB** 落在个人检索层覆盖里）
  >   - ⚠ **② 「暴露了几个域」进了声明面**：⚠ §7 新增一行〔机检 `memory.unit_restricted_domain_count=1` `memory.home_private_domain_count=1` @Mac-mini〕〔机检 `memory.unit_restricted_domain_count=1` `memory.home_private_domain_count=1` @mbp〕⇒ ⇒ **承诺从此有机器每天在守**（⚠ 变了 ⇒ 自动判红 ⇒ 有人回来刷文档）
  >   - ⚠ **③ ⑥ 那三件的 ① 现在要同时涵盖【单位域与家庭域】**：⚠ 修法不变（⚠ 把 `work-docs` ＋ `family` 挪出摄入根覆盖）⇒ ⇒ **改运行时 ⇒ ⇒ 仍要点头**（⚠ 代价：要重新建 KOS 索引）
  >   - ⚠ **④ 诚实边界**：⚠ **本波只让破约可见，没有修破约** ⇒ ⇒ **① 那条仍待点头** ⇒ ⇒ **⚠ 也不许折成「已修」**
  > - ⚠ **⑧ ⚠ §5.161 波补录（2026-10-31）**（⚠ **「MBP 不可判」是假的 —— 那不是读不到，是没找对地方**）：
  >   - ⚠ **① 真因**：⚠ 探针的注册表回落路径**少了 `Documents/`** ⇒ ⇒ 解析成 `~/@公共/_control/…` ⇒ ⇒ **那个文件不存在**；⚠ 而真实位置 `~/Documents/@公共/_control/L4-DOMAIN-REGISTRY.yaml` **读得到**（⚠ 2784 字节 · 有界读 **OK** · **0.0 秒**）
  >   - ⚠ **② 为什么会掉进回落**：⚠ 解析顺序 ① `--registry` ⇒ ② MCP `cockpit.env.L4_DOMAIN_REGISTRY` ⇒ ③ 回落；⚠ **MBP 的 `~/.claude.json` 里没有 cockpit** ⇒ ⇒ ② 取不到 ⇒ ⇒ 掉进 ③ ⇒ ⇒ **mini 上有 cockpit ⇒ ② 直接命中 ⇒ 回落那段在 mini 上从来没被执行过**
  >   - ⚠ **③ 后果**：⚠ §5.160 记的「MBP 不可判」⇒ ⇒ **盖住了真实的破约**；⚠ 修好后 **MBP 上也是 1 / 1** ⇒ ⇒ **破约在两台机上都是破约**
  >   - ⚠ **④ 已修**：⚠ `scripts/memory_layer_probe.py` 的回落改到 `~/Documents` 下面 ＋ 解析顺序抽成可测函数 ＋ 合同测试 **6** 项 ＋ 变异点 **5** 个（⚠ `s587` **20/20** 全中）⇒ ⇒ **两台机复验一致**
  >   - ⚠ **⑤ 诚实边界**：⚠ **破约仍然没修**（⚠ 两台机上单位域 **1** / 家庭域 **1** 仍在覆盖里）⇒ ⇒ **① 那条仍待点头** ⇒ ⇒ ⚠ **不许折成「已修」**
- [x] **88. ✅ **2026-10-30 已结项**：⚠「声明为只读」的那份台账有一行【严格口径认不出】—— ⚠ 差集就是【声明面漏掉的那些】** —— ⚠ **§5.141**（⚠ `measured_from 2026-10-28T13:04:27Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-28T13:04:27Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64` · `machine_node Mac-mini`）：
  > - ⚠ **① 现象**：⚠ `AGENTS.md` 契约表里 `scripts/_ro_sqlite.py` 那行的说明写的是「WAL **感知只读**连接」⇒ ⇒ **「只读」嵌在词里** ⇒ ⇒ **严格口径（独立 token）认不出它**
  > - ⚠ **② 两个口径的数**：⚠ 严格 **20** · 宽松 **21** ⇒ ⇒ **差的那 1 个就是它** ⇒ ⇒ ⇒ **⇒ 只报严格口径 ⇒ ⇒ 那个数就是【下界】**（⚠ 推广规则第三百六十七版）
  > - ⚠ **③ 要你点头的**：⚠ **改一行台账措辞**（⚠ 把那行说明改成含【独立的】「只读」二字）⇒ ⇒ ⚠ **改声明面 ⇒ ⇒ 要点头** ⇒ ⇒ ⚠ 改完 **严格口径会变成 21** ⇒ ⇒ **⚠ 那个数会变 ⇒ ⇒ 改的时候要把 §5.141 记的读数一并订正**
  > - ⚠ **④ 危害**：⚠ **低**（⚠ 它本来就是只读的 ⇒ ⇒ 判据只是【认不出】不是【不是】）⇒ ⇒ ⚠ **不急**
  > - ⚠ **⑤ ✅ 2026-10-30 已结项（§5.150 波 · 按 2026-10-28 的授权「按最优解处理」自决并记录）**：⚠ **差集归零** ⇒ ⇒ 实测 **严格 27 · 宽松 27**（⚠ `origin/main` 上是 **严格 24 · 宽松 25** ⇒ ⇒ 差的那 1 个就是它）⇒ ⇒ **改的是 AGENTS.md 那一行**（⚠ 「WAL 感知只读连接」⇒ ⇒ 「WAL 感知（只读）连接」）⇒ ⇒ **严格口径现在认得出它了**
  >   - ⚠⚠⚥ **⚠ ③ 里那个「改完会变成 21」的预期数已经过时**（⚠ 当时是 **20/21**；⚠ 中间 §5.148 / §5.149 又加了新的只读声明 ⇒ ⇒ **实际是 24/25 ⇒ 27/27**，⚠ **不是 21**）⇒ ⇒ ⚠ **§5.141 记的 20/21 是 2026-10-28 的历史读数 ⇒ ⇒ 不许改**（⚠ 改它就是篡改历史）⇒ ⇒ **新读数记在 §5.150**
- [x] **87. ✅ **2026-10-30 已执行**：§3.1 第 ② 条（单位域事实不自动进家庭域管道）现在有跨仓对账判据了 —— ⚠ 四个面 · 四态 · 只读只产读数 —— ⚠ **§5.144**（⚠ `measured_from 2026-10-30T07:58:04Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-28T13:04:27Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64` · `machine_node Mac-mini`）：
  > - ⚠ **① 现象**：⚠ §3.1 第 ② 条的桶是 **`CROSS_REPO`** ⇒ ⇒ **本仓判不了** ⇒ ⇒ ⚠ **不可判 ≠ 没破**
  > - ⚠ **② 本仓看得见的只有声明**：⚠ `config/assets.json` 的 `coverage.reconciliation` 在（⚠ 声明在不在：在）⇒ ⇒ ⚠ **「声明 ≠ 执行」**
  > - ⚠ **③ 为什么最贵**：⚠ 要判就得**连别的仓**（⚠ 单位域台账在 omostation 那一侧）⇒ ⇒ ⚠ **范围要点头 ＋ 成本要点头**
  > - ⚠ **④ 要你点头的**：⚠ **① 给它补一条跨仓对账判据**（⚠ 跨仓读数 ⇒ ⇒ CI 拿不到 ⇒ ⇒ 要设计【真机跑】那条路）· ⚠ **② 先不动** ⇒ ⇒ 那条继续报「不可判」
  > - ⚠ **⑤ ✅ 2026-10-30 已交付（⚠ §5.144 波）**：⚠ **① 判据已落库** ⇒ ⇒ 新判据 `scripts/domain_boundary_audit.py`（⚠ 只读 · 非探针 · ⚠ 门禁面仍 41 · 探针数仍 13）⇒ ⇒ **四个面**（⚠ 授权 / 边界自洽 / 回执 / 各归各的台账）**四态**（⚠ `INTACT` / `BROKEN` / `UNJUDGEABLE` / `DRIFT`）⇒ ⇒ ⚠ **CI 上恒绿**（⚠ 跨仓那一半在 CI 上是【不可判】）· ⚠ **真机读数**：⚠ 面 ①②③ `INTACT` · ⚠ 面 ④ `DRIFT`（⚠ **漂 ≠ 破**）⇒ ⇒ ⚠ **判出两处漂**（⚠ 家庭域台账写别名 `macmini` 而注册表写 `mini` · ⚠ 单位域域级台账只点名 `um870`）⇒ ⇒ 转 **#91** · ⚠ ② **散文里的条数声明没有机器校核** ⇒ ⇒ 转 **#92** · ⚠ **本条结项**
- [ ] **86. ⚠⚠⚥ 仓里那 **41** 个「可判红的面」今天**一个都没被日常入口调到** —— ⚠ 而「退出码语义」**已经能纯 AST 推导出来了** ⇒ ⇒ **缺的只是一份基线** —— ⚠ **§5.118**（⚠ 原证据）· ⚠ **§5.143**（⚠ ①② 已交付 · ⚠ 只剩 ③）（⚠ `measured_from 2026-10-29` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ 本会话已推导并交叉验证，⚠ **尚未落库**）：
  > - ⚠ **① 「红」的定义**：⚠ **一个退出码由某个 `--fail-on-*` 旗标【守卫的分支】返回** ⇒ ⇒ ⚠ **旗标本身就是「红」的定义** ⇒ ⇒ ⚠ **纯 AST 可推导**（⚠ 显式处理 `ast.If`（body 算守卫 · orelse 不算）与 `ast.Return` / `ast.Expr`（`sys.exit(N)`））
  > - ⚠ **② 覆盖面**：⚠ **41 个面 100% 覆盖（0 个推导不出）· 0 个面一个旗标对应多个码** ⇒ ⇒ ⚠ **⇒ 「41 个面能不能变成闸」的答案是「能」**
  > - ⚠ **③ 交叉验证**：⚠ 推导结果与 `docs/OPT-IN-FACES.md` 的人工表一致（⚠ bot_dispatch：2/7/8/9/10 · ⚠ plan：plan-drift→2 · declaration-drift→3 · ⚠ curation：unit-exposure→2 / self-reference→3 / no-fuel→4；⚠ 其 `return 5`＝不可判**不在任何旗标分支** ⇒ ⇒ **不是红**）
  > - ⚠ **④ 为什么还不能直接变硬闸**：⚠ **退出码语义逐探针不同**（⚠ `exit 1` 全局是「没跑起来」；⚠ `exit 5` 在 `agent_cell` 是红、在 `curation_candidates` 是不可判）⇒ ⇒ **结构性的**
  > - ⚠ **⑤ 还缺的**：⚠ **一份基线**（⚠ **已知在册的红不算事故**）⇒ ⇒ ⚠ **没有基线 ⇒ ⇒ 硬闸上线那天会把【已知的老红】当成新事故** ⇒ ⇒ ⇒ **⇒ 基线是这件事的真正前置**
  > - ⚠ **⑥ 三层缺口（⚠ 本会话实测）**：⚠ 本机 **41** 个 launchd plist（`~/Library/LaunchAgents/`，⚠ **无 `declaration_drift_sweep`**）＋ **12** 行 cron（⚠ 唯一一条 work-agent 的是 `cards_prune_orphans.py --apply`，⚠ 是**动作**不是闸）⇒ ⇒ **跑器没人调 · 跑器退出码永远 0 · 巡检器没装**
  > - ⚠ **⑦ 要你点头的三件**：⚠ **① 交付「红可从源码推导」的判据**（⚠ 纯 AST · ⚠ 只产读数）· ⚠ **② 交付一份基线**（⚠ 已知在册的红不算事故）· ⚠ **③ 机器级 launchd 安装**（⚠ **#58 仍需点头** —— ⚠ 本条**不覆盖**它）
  > - ⚠ **⑫ ✅ 2026-10-29 已交付 ①②（⚠ §5.143 波）**：⚠ **①「红可从源码推导」的判据已落库** ⇒ ⇒ 新判据 `scripts/gate_semantics_audit.py`（⚠ 只读 · 非探针 · ⚠ 门禁面仍 41 · ⚠ 探针数仍 13）⇒ ⇒ 读数：**41 个面全部推导得出**（⚠ 推导 **41** · 死旗标 **0** · 不可判 **0**）· ⚠ **每个面恰好一个红码**（⚠ **0** 个面一个旗标对应多个码）· ⚠ 人工表交叉验证 **11/11** 探针一致 ⇒ ⇒ ⚠ **② 一份基线已落库**（⚠ `docs/GATE-BASELINE.json`）⇒ ⇒ **静态段 41 个面**（⚠ 机器无关 ⇒ ⇒ 两机逐字相同）＋ **机器段 2 台机 × 49 次调用**（⚠ 必腐）⇒ ⇒ **在册红 mini 24 / mbp 21** ⇒ ⇒ ⚠⚠⚥ **MBP 那 25 个非零里有 4 个是「没跑起来」（`exit 1`）⇒ ⇒ 不是红** ⇒ ⇒ **「非零」当红就是形态当危害** ⇒ ⇒ ⚠ **③ 仍未做**（⚠ 机器级 launchd 安装 ⇒ ⇒ 仍属 **#58**）⇒ ⇒ **本条仍待办**（⚠ 只剩 ③）
- [x] **85. ✅ **2026-10-29 已执行**：方案【自己给自己的架构承诺】终于有了机器判据（⚠ §5.142 · ⚠ §3.1 第 6 条已点头生效） —— §3.1 那 **6** 条不变量里 today 只有 **4** 条在本仓能判 · **0** 条被破 · **2** 条不可判（⚠ **1** 条跨仓 · **1** 条还等着点头）· 「不变量被守着」这件事此前是 **0** 条判据** —— ⚠ **§5.141**（⚠ `measured_from 2026-10-28T13:04:27Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-28T13:04:27Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64` · `machine_node Mac-mini`）：
  > - ⚠ **① §3.1 不变量 6 条**（⚠ 待点头 **1** 条）⇒ ⇒ **桶：仓内可判 4 · 跨仓 1 · 待点头 1**
  > - ⚠ **② 判定：守住 4 条 · 破了 0 条 · 不可判 2 条** ⇒ ⇒ **不可判 ≠ 没破**
  > - ⚠ **③ 写能力面**：⚠ **声明只读 21 个**（⚠ 严格 20 · 宽松 21）⇒ ⇒ **写业务状态 0 处** · ⚠ **写临时副本 5 处**（⚠ `scripts/fleet_worker_drift_audit.py` 2 处 · ⚠ `scripts/release_closure_audit.py` 3 处）
  > - ⚠ **④ ①「登记 ≠ 采集授权」**：⚠ **23 条**记录全是「登记态 + 授权态」两个字段 · ⚠ **8 条越域记录（work_lab）全部未授权** · ⚠ 两份台账各登记各的
  > - ⚠ **⑤ ④「家庭域授权独立」**：⚠ 本仓 **0** 个 `home-agent` 副本 · ⚠ **6 条**家庭域记录都带寻址锚点（⚠ 是登记，⚠ 不是内嵌）
  > - ⚠ **⑥ ⑤「端口台账不并入」**：⚠ 外部登记是 `reference-only`（⚠ 只引用不内嵌）· ⚠ 本仓 **0** 处写 `port-registry`
  > - ⚠ **⑦ 声明面漏掉的那一条**：`scripts/_ro_sqlite.py`（⚠ 说明写的是「WAL **感知只读**连接」⇒ ⇒ 「只读」嵌在词里 ⇒ ⇒ **严格口径认不出**）
  > - ⚠ **⑧ 本波【已做】**：⚠ **只读读数面 ＋ 一条只读判据**（⚠ `scripts/invariant_audit.py`）⇒ ⇒ **没改方案文档的任何措辞 · 没加任何门禁面（⚠ 门禁面仍 41）· 没动运行时**；⚠ 另立 **3** 条推广规则（**365 / 366 / 367**）
  > - ⚠ **⑨ 要你点头的三件（⚠ 本波【不替你选】）**：
  >   - ⚠ **① 给 §3.1 的第 6 条（知识摄入与索引必须带 `data_class`）点头** ⇒ ⇒ **改声明面 ⇒ ⇒ 要点头** ⇒ ⇒ ⚠ 点头后那一条从「不可判」变成「可判」⇒ ⇒ ⚠ **而它一旦生效，⚠ §8 负向清单里那条「已知且接受的风险」就要撤**
  >   - ⚠ **② 给 §3.1 的第 ② 条（单位域事实不自动进家庭域管道）补一条跨仓对账判据** ⇒ ⇒ **要连别的仓 ⇒ ⇒ 本仓单干不了 ⇒ ⇒ 范围也要点头** ⇒ ⇒ ⚠ **成本最高的那个**
  >   - ⚠ **③ 先不动** ⇒ ⇒ 那两条继续报「不可判」；⚠ 而 §3.1 的**架构承诺**从此有了一个机器仪表：⚠ **守住 4 · 破了 0 · 不可判 2**
  > - ⚠ **⑪ ✅ 2026-10-29 已执行（⚠ §5.142 波）**：⚠ **① 已点头并落地** ⇒ ⇒ §3.1 第 6 条从「建议新增」变成**既有不变量**（⚠ §3.1 标题改为「六条 · 2026-10-29 起第六条已生效」）⇒ ⇒ **§8 那条「已知且接受的风险」已撤**（⚠ 同波一起做）⇒ ⇒ 新判据 `scripts/data_class_audit.py`（⚠ 只读 · 非探针 · 门禁面仍 41）⇒ ⇒ 读数：**守住 12 · 破了 1 · 不可判 3**（⚠ 仓内那份 12/0/3）⇒ ⇒ ⚠ **破了的那一条是检索层那半**（⚠ 单位域 `work-docs`）⇒ ⇒ 转 **#89**；⚠ ②（§3.1 第 ② 条的跨仓对账判据）⇒ ⇒ 转 **#87**；⚠ ⑩（`_ro_sqlite.py` 那行措辞）⇒ ⇒ 转 **#88**
  > - ⚠ **⑩ 另有一件顺带的小事（⚠ 危害低，⚠ 不急）**：⚠ `AGENTS.md` 里 `scripts/_ro_sqlite.py` 那行的说明**没写「只读」二字**（⚠ 写的是「WAL **感知只读**连接」）⇒ ⇒ **严格口径认不出它** ⇒ ⇒ ⚠ **改一行台账措辞**（⚠ **改声明面 ⇒ ⇒ 也要点头**）
- [ ] **84. ⚠⚠⚥ 方案【自己开的凭证】从来没被机器看过 —— §11「证据索引」那 **211** 行里，today 只有 **35** 行的出处在本仓打得开 · **8** 行的出处【按字面打不开】· **72** 行【按号找节落空】** —— ⚠ **§5.140**（⚠ `measured_from 2026-10-28T11:45:45Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-28T11:45:45Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64` · `machine_node Mac-mini`）：
  > - ⚠ **① §11 证据索引 211 行** ⇒ ⇒ **有节号指路 139 行 · 有路径指路 151 行**（⚠ 两样都有 **92** · ⚠ **两样都没有 13**）
  > - ⚠ **② 可达面 35 行**（⚠ 本仓打得开的出处 ⇒ ⇒ **这才是「可复核的已验证」**）
  > - ⚠ **③ 危害面 8 行**（⚠ 行 36 · 37 · 48 · 59 · 65 · 147 · 195 · 211）—— ⚠ **按字面在本仓打不开**；⚠ 逐个查过 ⇒ ⇒ **全部是「别的仓的裸路径」**（⚠ omlc 的 `config/*.py` · ⚠ omlxc 的 `tests/unit/*` · ⚠ omo 的 `.omo/_knowledge`）⇒ ⇒ **不是失效，⚠ 是写法不足以定位**
  > - ⚠ **④ 不可判面 105 行**（⚠ 出处只在仓外 / 机器上 ⇒ ⇒ 本仓复核不了）· ⚠ **60 行**的出处一个路径形状都没有（⚠ 机器指不到）
  > - ⚠ **⑤ 连线面 72 行**没有节号指路（⚠ 按号找节落空）
  > - ⚠ **⑥ 本波【已做】**：⚠ **只读读数面 ＋ 一条只读判据**（⚠ `scripts/evidence_index_audit.py`）⇒ ⇒ **没改方案文档的任何措辞 · 没加任何门禁面（⚠ 门禁面仍 41）· 没动运行时**；⚠ **另修 §5.138 / §5.139 留下的一个坏接口**（⚠ `--now` ⇒ ⇒ `scripts/_provenance.py` 补解析 ＋ 合同测试 **15 → 19** 项）
  > - ⚠ **⑦ 要你点头的三件（⚠ 本波【不替你选】）**：
  >   - ⚠ **① 给 §11 的行补「节号指向 ＋ 可打开的路径形状」** ⇒ ⇒ **改声明面 ⇒ ⇒ 要点头** ⇒ ⇒ ⚠ **成本最低**（⚠ 改的是索引的**写法**，⚠ 不是那些结论本身）⇒ ⇒ ⚠ **而这是三条里唯一能立刻把「证据索引」变成真索引的一件**
  >   - ⚠ **② 把 §11 的「出处」拆成两列**（⚠ **结论出处** ＋ ⚠ **可复核出处**）⇒ ⇒ **改声明面 ⇒ ⇒ 要点头** ⇒ ⇒ ⚠ **收益最大**（⚠ 今天的「出处」一列里，⚠ **混着「可复核」与「不可复核」**）
  >   - ⚠ **③ 先不动** ⇒ ⇒ **本波做完** ⇒ ⇒ **§11 那 8 行的出处照旧按字面打不开，⚠ 而那 72 行照旧按号找节落空**
- [ ] **83. ⚠⚠⚥ 方案【自己声明的「我没验的东西」】从来没被机器看过 —— §10 那 **11** 条「待核」里 today 只有 **6** 条能判 · **2** 条的数被别处当事实用（⚠ 其中 **1** 条那处**没有诚实限定词**）· 「在核面」**0** 条** —— ⚠ **§5.139**（⚠ `measured_from 2026-10-28T10:39:32Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-28T10:39:32Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64` · `machine_node Mac-mini`）：
  > - ⚠ **① §10 待核清单 11 条**（⚠ 有强指纹 **6** · 只有弱指纹 **4**）⇒ ⇒ **能判 6 条 · 不可判 5 条**（⚠ 第 1 · 6 · 7 · 8 · 11 条）
  > - ⚠ **② 六桶**：⚠ A **1**（仓内可判）· B **6**（机器状态）· C **4**（跨仓 / 外部）· D **1**（自陈不可读）· E **1**（连对象都没有）· F **1**（未定位）⇒ ⇒ **可多值 ⇒ ⇒ 合计 14 > 11**
  > - ⚠ **③ 依赖面 2 条**（⚠ 第 2 条 · 第 10 条）⇒ ⇒ **其中 1 条（第 10 条）那处没有诚实限定词**（⚠ 第 2 条那处带了「待核」二字 ⇒ ⇒ **它是诚实的引用**）
  > - ⚠ **④ 缺口面 3 条**（⚠ 第 4 · 5 · 9 条）—— ⚠ 有强指纹（⇒ 能核）· 但**生产脚本里 0 处提到**
  > - ⚠ **⑤ 在核面 0 条** —— ⚠ **生产脚本里【同一行 · 同一个对象 ＋ 同一个数】的共现 = 0 处**；⚠ 而**文件级的「提到」有 21 处** ⇒ ⇒ **「提到」≠「在核」**
  > - ⚠ **⑥ 本波【已做】**：⚠ **只读读数面 ＋ 一条只读判据**（⚠ `scripts/pending_item_audit.py`）⇒ ⇒ **没改方案文档的任何措辞 · 没加任何门禁面（⚠ 门禁面仍 41）· 没动运行时**
  > - ⚠ **⑦ 要你点头的三件（⚠ 本波【不替你选】）**：
  >   - ⚠ **① 给 §10 的待核项配一条机检** ⇒ ⇒ **改判据 ⇒ ⇒ 要点头** ⇒ ⇒ ⚠ **成本最低**（⚠ 判据已经写好，⚠ 接线就行）⇒ ⇒ ⚠ **而这是三条里唯一能立刻把「我回头再验」变成「有人验」的一件**
  >   - ⚠ **② 给那 5 条不可判的定口径 ＋ 给基线** ⇒ ⇒ **声明面 ＋ 判据 ⇒ ⇒ 要点头** ⇒ ⇒ ⚠ **收益最大**（⚠ 今天 11 条里只有 6 条能判）
  >   - ⚠ **③ 先不动** ⇒ ⇒ **本波做完** ⇒ ⇒ **§10 那 11 条依然一条都没人在核，⚠ 而那 2 条依赖面照旧站着**
- [ ] **146. ⚠⚠⚥ `unit-studio-01` 的 code-server（A-D30）—— **可稳定复现**了，但根因仍未查明，最后一步要放行** —— ⚠ **§11.16**（⚠ `measured_from 2026-11-10T06:27Z` · 机器 `unit-studio-01`）
  > **实测证据 `[已验证]`**（⚠ 2026-11-10 06:27~06:29 · mini 侧只读）：
  > - ⚠ **① 二次复现** —— ⚠ code-server 在 **今天 06:00:44** 又自动起了一次（⚠ PID 78519 · `ps lstart` 实测）⇒ ⇒ ⚠ **仍是 0 字节**（⚠ `http://100.124.50.75:3000/` ⇒ `http=000` · 8 s 超时 · 0 字节；⚠ `127.0.0.1:3000` ⇒ `000` · 0.0002 s ⇒ **连不上**，⚠ 因为它只绑 tailnet 地址）
  > - ⚠ **② 关键信号** —— ⚠ `Extension host agent started.` **仍不出现**（⚠ 历史 11 次启动里「出现 ⇒ 能应答 · 不出现 ⇒ 不应答」的判别式**继续成立**）⇒ ⇒ ⚠ **不是偶发**
  > - ⚠ **③ 仍未查明的** —— ⚠ **为什么这次 extension host 没起来**（⚠ 前一实例被 launchd 以 `service inactive`/`inefficient` 干净停掉 · exit 0）⇒ ⇒ ⚠ **坐实只剩「重启复现」这一步**
  > - ⚠ **④ 本波【没做】** —— ⚠ **零写动作**（⚠ 没重启、没 kill、没动任何文件）⇒ ⇒ **本次复现是它自己发生的，不是我们制造的**
  > - ⚠ **⑤ 要你点头的**：⚠ **① 放行「重启 code-server 做复现」**（⚠ 写动作 ⇒ ⇒ 会断掉那个 Web IDE 的会话 ⇒ ⇒ **若有人在用它，要先说一声**）· ⚠ **② 或者先不追**（⚠ A-D30 记为「已知故障 · 待窗口」）
  > - ⚠ **⑥ 边界**：⚠ **这是 3000 端口这一个服务的问题** ⇒ ⇒ ⚠ **不影响同机 omlx 8000**（⚠ 实测 `401` ⇒ 在应答）⇒ ⇒ ⚠ **推理面没被它带崩**
- [ ] **145. ⚠⚠⚥ studio-01 的 daemon plist 指向一个【死代理】—— omlx 的出网请求全部走不通** —— ⚠ **§11.16**（⚠ `measured_from 2026-11-10T06:26Z` · 机器 `studio-01`）
  > **实测证据 `[已验证]`**（⚠ 2026-11-10 06:26 · mini 侧只读）：
  > - ⚠ **① plist 里写着** —— ⚠ `HTTP_PROXY` / `HTTPS_PROXY` = **`http://127.0.0.1:7890`**（⚠ `NO_PROXY` 含 `localhost,127.0.0.1,::1,.local,.ts.net`）
  > - ⚠ **② 而 studio-01 没有代理** —— ⚠ **7890 不在听**（⚠ 采集器端口面：22/88/443/445/3425/3430/3437/3491/5000/5900/7000/**8000**/8001/8002/19514/44047/48526/54819/54859/55729 ⇒ **无 7890**）
  > - ⚠ **③ 后果** —— ⚠ omlx 的**任何出网请求**（⚠ 模型下载 · HF/MS 下载器）⇒ ⇒ **走一个死代理** ⇒ ⇒ **必然失败或超时**（⚠ 注意：它启动时已实录 `/Volumes/SHAREDMODEL/lmstudio` 因 `PermissionError (Operation not permitted)` 被跳过 ⇒ **本地模型目录本来就少一半** ⇒ ⇒ 两个缺口叠在一起）
  > - ⚠ **④ 为什么不能直接改** —— ⚠ `/Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist` 是 **root 拥有**（⚠ `-rw-r--r-- root wheel`）⇒ ⇒ **改它要 sudo** ⇒ ⇒ ⚠ **该机没有免密 sudo** ⇒ ⇒ **需人工到场**
  > - ⚠ **人工修复步骤与回滚命令见 [studio-01 · omlx daemon plist 人工修复手册](../docs/2026-11-10-STUDIO-01-OMLX-DAEMON-PLIST-RUNBOOK.md)**
  > - ⚠ **⑤ 要你点头的**：⚠ **① 人工到场改 plist**（⚠ 删掉那两行代理环境变量 · ⚠ 顺带把 `--model-dir` 里读不到的 `/Volumes/SHAREDMODEL/lmstudio` 处理掉 ⇒ ⇒ **要判是给 root daemon 开 TCC 权限还是把它从模型目录里去掉**）· ⚠ **② 或者先不管**（⚠ 推理链当前靠本地模型 + 内网跑得通 ⇒ ⇒ **出网能力这条线本来就是断的**）
- [ ] **147. ⚠⚠⚥ studio-01 的【登录 shell】把每个请求都发往一个【不存在的代理】—— 本机上的一切代理感知工具都在报假失败** —— ⚠ **§11.16 ⑦**（⚠ `measured_from 2026-11-10T06:51Z` · 机器 `studio-01`）
  > **实测证据 `[已验证]`**（⚠ 2026-11-10 06:50~06:52 · mini 侧只读 + studio-01 只读）：
  > - ⚠ **① 注入链** —— ⚠ `~/.zshenv` ⇒ source `~/.config/work-agent/env.zsh` ⇒ ⇒ **无条件** source `~/.config/work-agent/proxy.zsh` ⇒ ⇒ 导出 `HTTP_PROXY` / `HTTPS_PROXY` = `http://127.0.0.1:7890`、`ALL_PROXY` = `socks5h://127.0.0.1:7890`（⚠ `NO_PROXY` 只含 localhost/`.ts.net`/两个 192.168.31.x，⚠ **不含尾网段**）
  > - ⚠ **② 那台机没有代理** —— ⚠ 7890 不在听（⚠ 端口面实测）⇒ ⇒ 而文件注释写着「代理由 WorkAgent 经 SSH 隧道提供在 127.0.0.1:7890」⇒ ⇒ **那条隧道现在不在** ⇒ ⇒ **代理变量指向空端口**
  > - ⚠ **③ 假失败的读数** —— ⚠ `curl http://100.74.244.58:8000/v1/models`（默认走代理）⇒ **`http=000` · exit 7 · 0.0004 s**；⚠ 加 `--noproxy '*'` ⇒ ⇒ **`http=401`**（⚠ 再带 key ⇒ **`200`**）⇒ ⇒ ⚠ **同一个服务、两种读数** ⇒ ⇒ ⚠ **不是服务挂了，是读法错了**
  > - ⚠ **④ 影响面** —— ⚠ **凡走代理的进程都中招**（⚠ curl / node / pip / npm / git …）⇒ ⇒ ⚠ 且 `NO_PROXY` **不含尾网段** ⇒ ⇒ **连对端 studio 与 mini 的尾网地址也走代理**（⚠ 实测两处都秒拒）⇒ ⇒ ⚠ **这正是「读不到 ≠ 坏了」的一个现成样本**
  > - ⚠ **⑤ 与 plist 是同一个病根** —— ⚠ daemon plist 里烤着同一组值（⚠ USER-ACTIONS #145）⇒ ⇒ **修 plist 不会自动修 shell** ⇒ ⇒ **两处都要各自修**
  > - ⚠ **人工修复步骤与回滚命令见 [studio-01 · omlx daemon plist 人工修复手册](../docs/2026-11-10-STUDIO-01-OMLX-DAEMON-PLIST-RUNBOOK.md)**
  > - ⚠ **⑥ 要你点头的**：⚠ **① 改成「代理活着才导出」**（⚠ `env.zsh` 里加一次端口存活判断，或干脆在这台机不导出）⇒ ⇒ **成本最低** · ⚠ **② 或者给尾网段加进 `NO_PROXY`**（⚠ 只治尾网直连，⚠ 出网仍走死代理）· ⚠ **③ 或者恢复那条 SSH 隧道**（⚠ 若当初的设计就是「隧道提供代理」⇒ ⇒ 那要问隧道为什么不在了）
  > - ⚠ **⑦ 边界**：⚠ **不阻塞本轮 plist 修复**（⚠ 手册里的 curl 全部加了 `--noproxy '*'`）⇒ ⇒ ⚠ **但它会让任何不看手册的人误判 studio-01 的服务状态**
- [ ] **144. ⚠⚠⚥ P-5 裁决留下的缺口 —— omlx 【干净退出】就不再有人拉起** —— ⚠ **§11.16**（⚠ `measured_from 2026-11-10T06:30Z` · 机器 `studio-01`）
  > **实测证据 `[已验证]`**（⚠ 2026-11-10 06:30 · mini 侧只读 + 远端一次脚本替换）：
  > - ⚠ **① 裁决内容** —— ⚠ 用户 2026-11-10 拍板：**留 system LaunchDaemon，哨兵不再起 omlx** ⇒ ⇒ cron 哨兵已摘掉对 8000 的管辖（⚠ 零 sudo）⇒ ⇒ ⚠ **哨兵退成观测者**（⚠ 仍管挂载外置阵列 ＋ 保 Tailscale）
  > - ⚠ **② 代价** —— ⚠ daemon 的 `KeepAlive{SuccessfulExit=false}` ⇒ ⇒ **只在【非零退出】时重启** ⇒ ⇒ ⚠ **omlx 若干净退出（exit 0），两个监管者都不会拉起它** ⇒ ⇒ **这一路没有兜底**
  > - ⚠ **③ 为什么不能顺手补** —— ⚠ 改 `KeepAlive` 语义要改那个 **root 拥有的 plist** ⇒ ⇒ **需 sudo** ⇒ ⇒ **需人工到场**
  > - ⚠ **人工修复步骤与回滚命令见 [studio-01 · omlx daemon plist 人工修复手册](../docs/2026-11-10-STUDIO-01-OMLX-DAEMON-PLIST-RUNBOOK.md)**
  > - ⚠ **④ 现在有观测了** —— ⚠ 哨兵每分钟落一条记录（⚠ `~/Library/Logs/WorkAgent/sentinel.log`）⇒ ⇒ ⚠ **「没在听」会被记成 `verdict=WARN`** ⇒ ⇒ ⚠ **缺的不是【发现】是【自动恢复】**
  > - ⚠ **⑤ 要你点头的**：⚠ **① 人工到场把 `KeepAlive` 改成「总是重启」**（⚠ ⚠ 注意：这会让 omlx **在正常退出时也被无限拉起** ⇒ ⇒ 得先想清楚「什么算该退出」）· ⚠ **② 或者接受现状**（⚠ ⚠ **omlx 现在健康、daemon 在跑、`runs=1` 从未退出过** ⇒ ⇒ **风险是「万一干净退出」**，⚠ 而哨兵日志会告诉你）
  > - ⚠ **⑥ 边界**：⚠ **本项不阻塞推理链**（⚠ omlx 在跑 · 8000 在听 · 跨机 401）⇒ ⇒ **优先级低于 #84 与 #85**
- [ ] **82. ⚠⚠⚥ 方案【自己写给自己的上限】从来没被机器看过 —— §8 的 **17** 条禁令里 today 只有 **2** 条能判 · §6 的「只开 5 个 bet」**从来没被人比过** · §7 的五条「目标为零」只有 **2** 条真能判** —— ⚠ **§5.138**（⚠ `measured_from 2026-10-28T09:24:06Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-28T09:24:06Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64` · `machine_node Mac-mini`）：
  > - ⚠ **① §8 禁令表 17 条**（⚠ 表 18 行含表头）⇒ ⇒ **桶 A 6（仓内可判）· 桶 B 5（机器状态）· 桶 C 6（授权 / 物理类）**
  > - ⚠ **② 能判 2 条**（⚠ 第 2 行「不新建统一记忆网关」· ⚠ 第 5 行「不合并 `assets.json` 与 `ops_config.json`」）⇒ ⇒ **破了 0 条** ⇒ ⇒ **不可判 15 条**
  > - ⚠ **③ §6 bet 上限**：⚠ 声明 **5** · 实际 **5** 行（`B1`–`B5`）⇒ ⇒ **没超**；⚠ **但生产脚本里的比较 = 0 处 · 测试里的比较 = 0 处** ⇒ ⇒ **「只开 5 个」从来没被人比过**（⚠ `BET_ROW_RE` 全仓只用来查出处）
  > - ⚠ **④ §7 负向指标五条**：⚠ **能判 2 条**（`ADR` · `bet`）· ⚠ **不可判 3 条**（`文档` · `台账` · `治理表格`）⇒ ⇒ **「目标为零」里今天只有两条真能判**
  > - ⚠ **⑤ 缺口面**：⚠ **机器能拦却没人拦 = 2 条**（⚠ 否定项级 **7** 项）· ⚠ **缺基线卡住 = 2 条**（⚠ 第 1 行 · ⚠ 第 9 行）
  > - ⚠ **⑥ 本波【已做】**：⚠ **只读读数面 ＋ 一条只读判据**（⚠ `scripts/self_limit_audit.py`）⇒ ⇒ **没改任何禁令的措辞 · 没加任何门禁面（⚠ 门禁面仍 41）· 没动运行时**
  > - ⚠ **⑦ 要你点头的三件（⚠ 本波【不替你选】）**：
  >   - ⚠ **① 给 §6 的 bet 上限配一条断言** ⇒ ⇒ **改判据 ⇒ ⇒ 要点头** ⇒ ⇒ ⚠ **成本最低**（⚠ 判据已经写好，⚠ 接线就行）⇒ ⇒ ⚠ **而这是三条里唯一能立刻把「装饰条款」变成「条款」的一件**
  >   - ⚠ **② 给 §7 的负向指标定口径 ＋ 给基线** ⇒ ⇒ **声明面 ＋ 判据 ⇒ ⇒ 要点头** ⇒ ⇒ ⚠ **收益最大**（⚠ 今天 5 条里只有 2 条能判；⚠ 而「新增」缺基线 ⇒ ⇒ **不给基线就永远只能报【不可判】**）
  >   - ⚠ **③ 先不动** ⇒ ⇒ **本波做完** ⇒ ⇒ ⚠ **§8 那张表的实际约束力仍然是 2/17，⚠ 「只开 5 个 bet」仍然没人守**
- [ ] **81. ⚠⚠⚥「CI 全绿」的第二层 —— 而**那道闸【能红吗】在 CI 上【不可判】**：CI 里 9 个脚本步骤 ⇒ ⇒ 有判红面 **5** 个 ⇒ ⇒ **面踩得到 3** 个 ⇒ ⇒ 喂假树 **2** 个 ⇒ ⇒ **没有面 4** 个（⚠ 1 个恒绿 ＋ 2 个靠退出码 ＋ 1 个判不出来）⇒ ⇒ **CI 里没有一道闸量的是【真机活体】** —— ⚠ **§5.136**（⚠ `measured_from 2026-10-28T05:30:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-28` · 机器 `Mac-mini`）：
  > - ⚠ **① 现象**：⚠ **CI 里那 9 个步骤，没有一个量的是【真机活体】**（⚠ 2 个喂假树 · ⚠ 2 个 `--mode offline` · ⚠ 2 个只读仓内 · ⚠ 1 个只列清单）
  > - ⚠ **② 而第三层【不可判】**：⚠ **「那道闸【这次】红过吗」⇒ ⇒ 静态判不了**（⚠ CI 里只有那一个输入）⇒ ⇒ **⇒⇒⇒⇒⇒ 「CI 全绿」的覆盖面，⚠ 【不可判】**
  > - ⚠ **③ 而这不是「CI 有假绿」**：⚠ **CI 全绿是真的**（⚠ 那 3 道闸在 CI 上是有效的）· ⚠ **洞在【别的那一面】—— ⚠「它排除了什么」这件事，仓里【没有任何一处】说得清**
  > - ⚠ **④ 一道【恒绿】的闸**：`declaration_drift_sweep.py --list`（⚠ **只列清单** ⇒ ⇒ 那条分支 `return EXIT_OK` ⇒ ⇒ **它绿了不代表它核过什么**）⇒ ⇒ **而它绿了，仓里没人看得见**
  > - ⚠ **⑤ 本波【没做】**：⚠ **没改 CI 的任何一步**（⚠ 只加了合同测试那一步）· ⚠ **没改任何门禁的判定逻辑** · ⚠ **没改任何探针** ⇒ ⇒ **只报数**
  > - ⚠ **⑥ 要你点头的三件**：
  >   - ⚠ **① L3 要一个可机检的答案** ⇒ ⇒ **要么是「真机闸」（⚠ 不在 CI 里）· 要么是「CI 里喂一个会红的输入」（⚠ 改 CI 行为）** ⇒ ⇒ **两条都要点头**
  >   - ⚠ **② 真机活体那一面要不要接一道闸** ⇒ ⇒ **改 CI ⇒ 要点头** ⇒ ⇒ ⚠ **而正解不是「塞进 CI」（⚠ CI 拿不到真机）⇒ ⇒ 而是把真机读数接回声明面**（⚠ **与 #80 的 ② 是同一件事**）
  >   - ⚠ **③ `fleet_observe` 那一步的活体性判不出来**（⚠ 它没有 `--mode` 这个概念）⇒ ⇒ **要不要给它一个统一的「活体 / 离线」口径**？⇒ ⇒ **那是改运行时行为 ⇒ ⇒ 要点头**
- [ ] **80. ⚠⚠⚥「CI 全绿」覆盖的不是【真机】—— 而**真机上有一道闸红着**：`goal_vision_probe` 在 CI 形态下退出码 0，⚠ 在真机上退出码 3（⚠ 三条声明腐了）—— ⚠ **§5.135**（⚠ `measured_from 2026-10-28T04:05:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-28` · 机器 `Mac-mini`）：
  > - ⚠ **① 现象**：CI 里那两道闸喂的是 `/nonexistent` ⇒ ⇒ **一切「不可判」⇒ ⇒ 必然绿** ⇒ ⇒ **而真机读的是真树**
  > - ⚠ **② 差在哪**：`goal_vision_probe` ⚠ **CI 形态退出码 0**（⚠ 零条判红）· ⚠ **真机形态退出码 3**（⚠ 三条声明腐了 ＋ 台账样本漂移 ＋ 仪表 schema 漂移）
  > - ⚠ **③ 而这不是「CI 有假绿」**：⚠ **门禁本身是好的**（⚠ 合同测试证过它真能判红）· ⚠ **CI 喂假树是故意的**（⚠ hermetic 的正当做法）⇒ ⇒ **洞在【别的那一面】**
  > - ⚠ **④ 真洞**：⚠ **CI 证明了「空树上不误炸」，⚠ 而【真机上也是绿的】这件事，⚠ 没有任何一处被钉** ⇒ ⇒ **⇒⇒⇒ 「CI 全绿」这句话在真机上不成立**
  > - ⚠ **⑤ 那三处腐了的声明**：⚠ 声明 **407** / 实测 **412**（⚠ 两条）· ⚠ 声明 **417** / 实测 **420**（⚠ 一条）⇒ ⇒ **方案里的「现在」已经腐了**（⚠ 要么改方案，要么改实物）⇒ ⇒ ⚠ **那是【声明面】⇒ ⇒ 要你点头**
  > - ⚠ **⑥ 另一条洞**：`compute_capability_probe` 的 CI 形态**连形状都没有合同测试钉**（⚠ 那个合同测试用的是临时真树）⇒ ⇒ **CI 里跑着的那道闸，没被钉**（⚠ 它恰好没红 ⇒ ⇒ 差点就没人看见它）
  > - ⚠ **⑦ 要你点头的**：⚠ **① 改那三条腐了的声明**（⚠ 声明面）· ⚠ **② 把真机那道闸的结果接回仓里**（⚠ ⚠ **正解不是「塞进 CI」—— CI 拿不到真机 ⇒ ⇒ 而是把真机读数接回声明面**）· ⚠ **③ 给 `compute_capability_probe` 那道闸补一条形状合同测试**（⚠ 纯仓内 ⇒ ⇒ 不改任何判定 ⇒ ⇒ **但仍是改 CI ⇒ ⇒ 一并要点头**）
- [ ] **79. ⚠⚠⚥「章节号唯一」是【单文档内】的性质 —— 而**全仓同名不同物是常态**：⚠ 「已证洞」**3 处**（⚠ 指名的那份文件确实没有这一号）—— ⚠ **§5.134**（⚠ `measured_from 2026-10-28T03:20:00Z` · 机器 `Mac-mini`）· ⚠ 登记于 `2026-10-22-GLOBAL-ITERATION-PLAN.md`
  > **实测证据 `[已验证]`**（⚠ `measured_from 2026-10-28` · 机器 `Mac-mini`）：
  > - ⚠ **① 现象**：`§5.103` 那条体检查的是【**单份文档内部**】的章节号重复 ⇒ ⇒ 它管不到「两份文档各有自己的 `§2.1`」⇒ ⇒ **同名不同物在全仓级不是【边缘 case】，是【常态】**（⚠ 而那条体检在单份文档内是绿的 ⇒ ⇒ **它守的不是读者面对的那棵树**）
  > - ⚠ **② 结构面**（⚠ **规模**）：全仓 **120** 份 markdown（⚠ 现行 116 · 归档 4）· 号空间 **176** 个 ⇒ ⇒ 只有一个主人 **144** · ⚠⚠⚥ **多个主人 25**（⚠ 顶级号几乎人手一份）· ⚠ 本仓没有主人 **7**（⚠ **⚠ 这些绝对数会变** —— ⚠ 别的会话加一份文档就变 ⇒ ⇒ 推广规则第三百三十九版⇒ ⇒ **结论只挂在【已证洞那 3 条】与【多个主人存在】这两个【形态】上**）
  > - ⚠ **③ 危害面**（⚠ **逐处引用 · 七类不许折**）：⚠ **已证洞 3** · ⚠ **待裁形状 321**（⚠ `bare_shared` 270 · ⚠ `no_owner_in_repo` 30 · ⚠ `named_unresolved` 21）（⚠ **同样会变**，⚠ 但**七类不许折**这个口径不变）
  > - ⚠ **④ 那 3 条「已证洞」逐条手工核过**：`docs/2026-10-22-SYNC-RETROSPECTIVE.md` 第 109 行（⚠ 指名 `docs/ITERATION_PLAN.md`，⚠ 而它只定义 `§1`–`§5`）· `.omo/STATE.md` 第 702 行 ＋ `tasks/PROGRESS.md` 第 1239 行（⚠ 都指名 `docs/START_HERE.md`，⚠ 而它**一个编号章节都没有**）⇒ ⇒ **按名找过去 ⇒ ⇒ 落空**
  > - ⚠ **⑤ 第三条那个号的来历查清了**：`docs/START_HERE.md` 里那个「15」是**有序列表的序号** ⇒ ⇒ **章节号被用在了【非标题】的地方** ⇒ ⇒ 而 `§5.103` 那条体检防的正是这个，⚠ **它管不到**
  > - ⚠ **⑥ 本波踩到并修掉的四处**：⚠ **规模与危害混成一个数**（⚠ 「号有三十几份主人」与「号只有一份主人」混在一起 ⇒ ⇒ 等于没信息）· ⚠ **分类顺序错**（⚠ 「指错了」被降级成「本仓无主」⇒ ⇒ 「机检即成立」那个信号被冲掉）· ⚠ **一段死代码**（⚠ 「逐号的两面」算完**根本没进输出**）· ⚠ **裸文件名的假阳**（⚠ 判「指错了」必须有【路径限定】，⚠ 否则别的仓的同名文件会被当成洞）
  > - ⚠ **⑦ 要你点头的两件**（⚠ **本波没做**）：⚠ **扩 `§5.103` 的作用域到全仓**（⚠ 那是【改判据】）· ⚠ **改 `plan_coverage_probe` 的来源名清单**（⚠ 那是 **#78**，⚠ 上一波就登记了）

## 🟢 云端盘点（有账号就能查）

- [ ] **10. VPS 清单**：每台厂商/配置/到期时间/现有用途/是否有重要数据（7–10 台，不用全查，先列名字和用途）
- [ ] **137. 家庭网段的 DHCP 静态保留（y7000p / mini）** —— 路由器端一次操作（小米路由器 `http://192.168.31.180` 之外的 `http://192.168.31.1` 网关后台）：y7000p `40:C2:BA:7D:58:10` → `192.168.31.36`、mini `d0:11:E5:0C:E6:40` → `192.168.31.237`；**不阻塞现有功能**（推理链只依赖 Tailscale 地址）
  > - ⚠ **为什么**：⚠ 推理链**当前只依赖 Tailscale 地址**（omlxc 配置里登记的都是 `100.64.x`）⇒ ⇒ **不做也不影响现有功能**；⚠ 这一步是**防将来踩坑**（以后若新增「按 LAN 直连」的入口，DHCP 换地址就会断）。
  > - ⚠ **路由器**：⚠ **小米路由器**（OpenWrt/luci）· 管理地址 `http://192.168.31.1` · 家庭网段 `192.168.31.0/24` · 网关 `192.168.31.1`。
  > - ⚠ **做法**：⚠ 浏览器开 `http://192.168.31.1`（**用你自己的管理密码**）→ ⚠ 新版 miwifi：`高级设置`→`网络设置`→`DHCP 服务`→`静态 IP 分配`→`添加`；⚠ luci：`网络`→`接口`→`LAN`→`DHCP 服务器`→`静态租约`→`添加` → ⚠ 填上表里两条 → ⚠ 保存后让两台机续租（各重启一次最省事）。
  > - ⚠ **两个坑**：⚠ ① **不许在主机里写静态 IP**（会和 DHCP 池冲突）；⚠ ② **先在后台看到当前地址再填**（DHCP 若已换过地址，填错等于把设备推到别的地址上）。
  > - ⚠ **怎么验**：⚠ Agent 侧 `arp -an | grep -E '192\.168\.31\.(36|237)'` 核对 MAC↔IP 绑定。
  > - ⚠ **配套文档**：`local-ops/runbooks/rb-007-inference-node-persistence-and-network-boundary.md` §4（同一事项的运行手册版）。

## 说明

- 以上全部是**只读登记**，不涉及任何变更授权
- #5–#10 的历史依赖以各自新回执复核；未核身份与授权不据假设补齐。跨域协作仍需具体网络边界与单独准入，不由勾选自动解锁。
- 完成任何一项直接在对话里说结果即可，Agent 负责更新本文件和台账

## 舰队与 Studio 筹备：已落实的回执范围

- Studio SSH 地址、系统安装步骤及必要管理员操作已收到完成回复，具体软件和配置范围见[工作站说明](../docs/STUDIO_WORKSTATION.md)及[Studio 操作说明](../ops/studio/README.md)。
- 2026-10-19 扩展坞和 4TB 盘已接 Studio 并核对，mini 键鼠接收器保留；卷与存储分工见[存储记录](../docs/STORAGE_LAYOUT.md)。
- mini 硬件和既有服务已有盘点，Docker 搬盘依赖已有修复复查，见[恢复记录](../docs/MINI_DOCKER_RECOVERY.md)。不再重复要求手工盘点已知型号；保留本文件 2026-10-20 家庭盘点的后续订正。

以上仅覆盖原回执的时间、主机与操作范围；整机冷启动、完整备份恢复、正式原生任务投递和真实业务验收尚不能据此打勾。单位实验网的授权不扩展到家庭网络，复制仓库不启用原 MBP 的定时任务。

## 筹备仍待补的输入

| 输入 | 当前缺口 | 可接受的提供方式 | 后续动作 |
|---|---|---|---|
| 剩余 Intel mini 与 NAS | bot-04/05 待装；NAS 已有 2026-10-20 盘点，但 SMARTSTORAGE 身份、容量、现有数据及保留要求仍待核 | 已知设备身份或 SSH 别名；不重复收集已核实型号 | 逐台只读核验后规划，不自动重装或清盘 |
| 已登记云主机 | 账户/项目/实例对应、计费/续费/流量、重要业务与恢复点；现有 gcloud 项目尚未匹配已登记 gcp | 本人登录后的只读控制台资料或脱敏账单 | 将 SSH 别名与控制面交叉对齐，不自动采购或释放 |
| 首条真实业务 | 实际输入、成果接收人、成功/拒绝标准与独立裁决 | 具体样本及判定要求 | 按[业务准入合同](../docs/SLICE_ADMISSION.md)准备；原生 Task/Claim 未批准前不投递 |
| 需本人完成的应用操作 | 账号登录、系统隐私授权、冷启动时的 FileVault/外盘解锁 | 仅在遇到实际阻断时给出精确操作 | 不把已安装等同已登录，不重复要求已完成步骤 |
| 单位 Studio 地址登记订正 | 地址来源存在冲突，尚不能确定现行权威 LAN 地址：`~/.config/aictl/services.yaml` 的 `unit_studio.direct_host` 是 `192.168.77.110`；本仓 `config/machine-anchors.json` 的 `unit-studio-01.endpoints.primary` 是 `192.168.77.112`；fleet-ops `inventory/hosts.toml` 将 `192.168.77.112` 登记为 `lan_ip`，并将 `192.168.77.203`、`192.168.77.200` 列为 `lan_ips`；2026-12-01 17:16 对 `unit-mac-02` 的实测记录观察到 `192.168.77.200`，仅为该时点观测，不证明稳定分配。fleet 身份名为 `unit-studio-01`，`access_name`/`tailnet_name` 为 `unit-mac-02`；锚点 hostname 字段仍写 `unit-studio-01`，身份 UUID 相符但不裁决哪个 LAN 地址现行。另 `studio-01` 的实测 `192.168.77.202` 是另一台机器，不并入本项 | 请裁定 `192.168.77.110`、`.112`、`.203`、`.200` 的来源与权威性；若 DHCP 不固定，请确认按 tailnet 地址作为主端点 | 裁定后再按批准修改 fleet-ops `inventory/hosts.toml` 并 `make gen`，需要时同步本仓锚点表；未获裁定前不改地址 SSOT、不做网络操作 |
  > - ⚠ **⑦ ✅ 2026-10-31 已交付（⚠ §5.157 波 · 按 2026-10-28 的授权「按最优解处理」自决并记录）**：⚠ **① 仓内一份准入册**（`docs/DECLARATION-ADMISSION.json` · **64** 条路径 · 等值 **54** / 下限 **10**）⇒ ⇒ **② 一条只读判据**（`scripts/declaration_admission.py` · 三条判据：**未准入 / 形态不符 / 已退出**）⇒ ⇒ **③ 合同测试 21 项 ＋ 变异层 `s5152` 11/11**（⚠ **0 等价 · 0 崩溃型**）⇒ ⇒ **④ 只产读数、不判红**（⚠ 遵守「不再加门禁」⇒ ⇒ **门禁面仍 41**）⇒ ⇒ **CI 上的真闸是合同测试**
| **P1** | 按故障快速处置卡完成一次网络/服务分层演练 | 已新增 [Fleet 网络与服务故障快速处置卡](../docs/FLEET-INCIDENT-QUICK-RUNBOOK.md)，将单机管理失败、DNS 单节点故障、B 服务单点、站点 WAN 故障、Mac 登录窗口与 NAS 备份异常分开处理，并列出停止条件。当前不具备安全地远程模拟整站断网/改 DNS 的条件。 | 维护窗由 MBP 与 M4 双观察点开始，先选可回退的单节点或隔离探针，逐项记录 DNS UDP/TCP、TCP、严格 TLS、业务健康、新会话和回切；物理 WAN/网关演练必须等独立上游和现场控制台就绪。更新后关闭对应机器 `network_performance` / `service_health` 回执；不得一次切 A/B 或整站默认路由。 |
| **P0** | 请通过现有 OMO 治理入口，要求 `governance-team` 身份属主提供 `agent:wg-life-01` 的正式恢复/继任合同 | 当前 Genesis 履职档案确认历史主体，但 OMO 与 Workspace 当前远端主线均未发现 LIFE-01 的 `digital_agent/v2` 身份或现役登记流程；现有 `RoleRegistry` 仅管理 `role:`，不能替代数字生命身份。2026-12-08 MBP 只读盘点未发现 Decision 004 历史候选 Qwen3.5 4B：LM Studio 清单及已检查本地模型目录均无该候选，`/Volumes/Model` 与 `/Volumes/Data` 未挂载；这不授权替换模型或下载权重。 | 合同须明确保留原身份还是签发继任身份、身份连续性证据、唯一身份属主、能力与数据/模型范围、独立停止责任及正式登记入口；在该合同进入现有 OMO 权威并核验前，不创建身份记录、Task、Grant 或 Claim。治理属主/创造者还需明确指定模型及主机：若沿用历史 Qwen3.5 4B 候选，先在已批准范围内使其可用并核验 model ID、runtime/version、weights SHA、route 与 `external fallback=false`；若改用其他候选，先取得针对精确模型、主机及数据范围的明确决定。此前置满足且新鲜操作级授权、独立 reviewer 与停止控制齐备前，不签发原生任务或运行推理。 |


## 2026-12-09 Track-I J05 应用恢复交付

应用级恢复验证已通过：PBS 快照 `bot-05-pbs:backup/vm/101/2026-12-08T17:30:02Z` 恢复出的 VM 99110 在隔离桥 `vmbr1`、无 IPv4/IPv6 默认路由、出站 DROP 的条件下，`http://10.77.0.91:8080/health` 返回 HTTP 200 / `{"ok":true}`。随后已删除克隆 VM、临时网卡和克隆磁盘；源 VM 101 仍运行，7 个 VM101 PBS 快照仍在。精确快照清理被 PBS ACL 拒绝（缺少 `/datastore/backup1` 的 `Datastore.Modify|Datastore.Prune`），未尝试绕过权限。

证据：`.omo/evidence/tracki-j05-vm99110-app-restore-action-contract-20261209T1620CST.json`、`.omo/evidence/tracki-j05-vm99110-app-restore-validation-20261209T1628CST.json`。

- [ ] 由具备 `/datastore/backup1` `Datastore.Modify|Datastore.Prune` 的 PBS 管理身份，按 DEC-20261209-09 清理且只清理 `bot-05-pbs:backup/vm/101/2026-12-08T17:30:02Z`；完成后复核源 VM 101 与其余快照未受影响。

2026-12-09 17:21 CST：收到对 VM 99110 的一次隔离启动批准时，现有 J05 应用恢复回执已记录该克隆、临时网卡和克隆磁盘均删除。该批准仅覆盖启动现存克隆，不包含重新从 PBS 恢复；因此未重建或启动 VM。当前主机经 `unit-hv-02` 的 SSH 主机密钥校验失败，未接受新指纹，不能提供本轮 PVE 实时复核。若仍需启动验证，须先对重新恢复克隆取得新的具体授权。

18:09 CST 现场校正：使用已登记的 PVE 主机密钥别名 `HostKeyAlias=100.100.39.106` 后，严格 SSH 只读复核成功。VM 99110 配置不存在，VM 101 仍运行，指定 PBS 快照 `bot-05-pbs:backup/vm/101/2026-12-08T17:30:02Z` 仍存在。故此前所述“不能提供本轮实时复核”已由本次读回替代；没有恢复、启动、删除或权限变更。证据：`.omo/evidence/tracki-j05-vm99110-current-post-cleanup-readback-20261209T180940CST.json`。


## 2026-12-09 Track-I J01 网络健康周期现况

M4 的 Fleet Ops `state.json` 在 17:33 CST 仍更新（36 台、collector `unit-mac-03`），但独立 `service-health.json` 最后观测为 16:25:46，复核时已陈旧约 69.5 分钟。已加载的 `com.fleetops.cycle` 第 317 次运行退出码为 0；当前实际脚本没有 `service_health` 或 `unit_endpoint_health` 调用，脏 diff 显示两处旧调用被移除。限定检查的仓库、用户 LaunchAgents、周期日志及用户 crontab 未发现替代的定时健康写者；历史三端点 PASS 不能表示当前健康。Fleet Ops 权威 checkout 有并行脏改动且 `main` ahead 7 / behind 116，本轮未修改。已通过现有协作邮箱请求 AGY/B03 确认是否迁移及当前写者：`genesis-collaboration/mailbox/codex-to-agy/track-i-sdr007-j01-live-dns-pass-https-trust-gap-b01-b03-20261209T175616CST-092.json`（该消息被后续更正 094 取代）。现场证据：`.omo/evidence/tracki-j01-readonly-network-health-20261209T175431CST.json` 与 `.omo/evidence/tracki-j01-health-readonly-correction-20261209T175947CST.json`。

2026-12-09 18:12 CST HawkUI 消费者读面补充：`http://127.0.0.1:3000/api/service-health` 现场返回 `UNAVAILABLE`。HawkUI 运行配置 `service_health.cert_path` 指向已不存在的 `/Users/xiamingxing/.local/state/work-agent/closeouts/20261127-dns-pilot.llZasI/pilot-public.pem`；使用已存在的 Fleet Ops trust PEM 调用既有 HTTPS GET 投影函数得到 `FRESH`（观测时间 `1796810824`，年龄 283 秒）。这证明消费者运行配置证书路径不匹配，不证明可以自行修改生产配置或重启。AGY/B01/B03 已收到新的精确属主确认请求；活动 cycle 缺少周期采集调用仍是独立问题。本轮未写 HawkUI 配置、未改 Fleet Ops 权威 checkout、未重启服务。证据：`.omo/evidence/tracki-j01-hawkui-consumer-cert-path-mismatch-20261209T181211CST.json`；通信：`genesis-collaboration/mailbox/codex-to-agy/track-i-sdr007-j01-hawkui-cert-path-mismatch-owner-action-b01-b03-20261209T181211CST-096.json`；精确路径更正：`genesis-collaboration/mailbox/codex-to-agy/track-i-sdr007-j01-cert-path-exact-correction-b01-b03-20261209T181523CST-098.json`。

2026-12-09 18:13 CST 周期复核：`com.fleetops.cycle` 仍已加载，`cycle.log` 在 18:13:16 CST 记录周期采集、serve_guard、heartbeat、DERP 等步骤；当前 `tools/cycle.sh` 中 `service_health` / `unit_endpoint_health` 调用数仍为 0，正式服务健康快照 mtime 仍为 16:25:46（约陈旧 1 小时 47 分）。不是整个采集周期停摆，而是健康子采集未接入当前周期。M4 权威工作树的相关差异仍为脏改动，本轮保持不触碰。证据：`.omo/evidence/tracki-j01-current-cycle-snapshot-stale-20261209T181316CST.json`。AGY/B01/B03 的属主确认与恢复周期写者请求待回应。

2026-12-09 18:21 CST 相关 LaunchAgent 复核：`com.fleetops.lan-sampler` 与 `com.fleetops.lan-sampler2` 是 `RunAtLoad=true` 的一次性 TCP/路由诊断任务；两者均无 `StartInterval`、`StartCalendarInterval` 或 `KeepAlive`，现已退出且没有对应进程，只写 `/tmp/lan_sampler*.launchd.log`。它们不是周期健康快照写者，也不能替代 J01 采集。未启动或修改任何任务。证据：`.omo/evidence/tracki-j01-lan-sampler-oneshot-not-periodic-writer-20261209T182120CST.json`。

2026-12-09 18:24 CST J01 根因确认：M4 权威工作树 `tools/cycle.sh` 相对 HEAD 为脏改动；HEAD 原有 `unit_endpoint_health` 与 `service_health` 两个调用块，当前活动文件恰好移除了这两块。`com.fleetops.cycle` 按 LaunchAgent 的 `StartInterval=300` 每 5 分钟运行；周期服务仍在运行，但正式服务健康快照因此继续陈旧。未覆盖或恢复共享脏改动；已向 AGY/B01/B03 请求确认该差异属主及是否恢复原有调用。证据：`.omo/evidence/tracki-j01-health-sampler-present-in-head-removed-from-live-worktree-20261209T182446CST.json` 与 `.omo/evidence/tracki-j01-current-cycle-snapshot-stale-20261209T181316CST.json`；通信：`genesis-collaboration/mailbox/codex-to-agy/track-i-sdr007-j01-active-diff-removes-existing-samplers-owner-confirmation-b01-b03-20261209T182446CST-099.json`。


## 2026-12-09 Track-I J03 Model 盘与原生 oMLX 路径复核

现场只读复核：`/Volumes/Model` 已挂载，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`；原生 oMLX `/health` 为 healthy、目录模型数 2、已加载模型数 0。设置中的 `model.model_dir` 指向内置 Data 卷路径 `~/.local/share/work-agent/models`，其中可见 `MiniCPM5-1B-MLX` 与 `Qwen3-4B-Instruct-2507-MLX-4bit`；未证明外置 Model 盘已被原生 oMLX 使用。未认证 `/v1/models` 返回 401。未加载模型、未推理、未更改配置或服务。后续需由服务属主确认模型存储权威并提供获准的内存态认证目录读取方法；任何加载/推理单独核定资源上限与停止/恢复条件。证据：`.omo/evidence/tracki-unit-mac04-j03-live-model-path-mismatch-20261209T173954CST.json`；已向现有 Track-I 协作收件人发送状态：`/Users/xiamingxing/Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/codex-to-agy/track-i-sdr007-j03-model-path-mismatch-b01-b03-20261209T173954CST-087.json`。

补充 J03：内置与外置盘上的 Qwen3-4B-MLX 候选目录有相同 12 个相对文件名及字节数，但未哈希 2.2GB 权重，不能判定内容相同；外置盘 max-depth-7 未找到当前默认 `MiniCPM5-1B-MLX`。整体切换 `model_dir` 可能使默认模型不可发现。属主确认存储权威与默认模型兼容策略前不改配置。证据 `.omo/evidence/tracki-unit-mac04-j03-model-volume-inventory-20261209T174135CST.json`；协作补充 `/Users/xiamingxing/Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/codex-to-agy/track-i-sdr007-j03-model-volume-inventory-b01-b03-20261209T174135CST-088.json`。


## 2026-12-09 Track-I J05 Time Machine 现场状态

经 unit-mac-04 只读复核：`tmutil destinationinfo` 为 `No destinations configured`；`tmutil latestbackup` 因无法挂载目标而失败（Error 17），当前备份会话未运行。`/Volumes/TimeMachine` 不存在；外置物理设备列表只看到 2TB Model 盘，未发现预期的 1TB TimeMachine 盘，原因未知。遵守此前“只接盘，稍后设置”的决定，未配置、擦除、修复或启动备份。证据 `.omo/evidence/tracki-unit-mac04-j05-timemachine-live-no-destination-20261209T174420CST.json`；已向现有协作收件人更新 `/Users/xiamingxing/Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/codex-to-agy/track-i-sdr007-j05-timemachine-live-no-destination-b01-b03-20261209T174420CST-089.json`。

J03 认证门槛补充：仓内 `ops/studio/health.py` 是安全的存在性/健康辅助器，但只读取 `~/.omlx/admin_api_key` 且只返回 HTTP 状态，不提供模型 ID/路径映射；unit-mac-04 当前该文件不存在。无认证 `/v1/models` 返回 401。静态 `model_settings.json` 的两个模型 `is_default=false`，与 runtime health 报告的默认模型 MiniCPM5-1B-MLX 不完全相符，需属主核定。未读取或输出凭据值，未改配置/服务。证据 `.omo/evidence/tracki-unit-mac04-j03-auth-helper-and-catalog-gate-20261209T174734CST.json`；协作更新 `/Users/xiamingxing/Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/codex-to-agy/track-i-sdr007-j03-auth-helper-catalog-gate-b01-b03-20261209T174734CST-090.json`。

J03 认证目录路径复核：Studio 无发现可用 oMLX CLI；loopback GET `/api/status` 与 `/v1/models/status` 未认证均为 401，`/api/ps` 与 `/api/v1/nodes` 为 404，未找到无密钥模型目录/已加载模型路径。凭据值未读取或输出。需服务属主提供获准内存态读方式或只读输出，之后再做模型加载批准与资格验证。证据 `.omo/evidence/tracki-unit-mac04-j03-unauthenticated-catalog-paths-20261209T175015CST.json`；协作追加 `/Users/xiamingxing/Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/codex-to-agy/track-i-sdr007-j03-unauth-catalog-confirmation-b01-b03-20261209T175015CST-091.json`。


J01 即时只读复测（2026-12-09 17:54:31 CST）：通过 `service_health.observe()` 直接输出、未调用会写快照/告警的 monitor wrapper。主/备 CoreDNS 地址与 UDP/TCP 记录检查均 PASS。`infra-net-01` HTTPS 摘要端点为 DEGRADED，原因是观察端 `~/.config/fleet-ops/service-trust` 目录及登记的 pin 证书文件都不存在（`TRUST_UNAVAILABLE`）；该结果不能推断网关服务本身失效。Fleet Ops 总状态文件 mtime 为 17:50:42，服务健康正式快照 mtime 仍为 16:25:46。未写正式状态、未发送告警、未更改配置。证据：`.omo/evidence/tracki-j01-readonly-network-health-20261209T175431CST.json`。

J01 TLS 只读确认（2026-12-09 17:57:18 CST）：`infra-net-01-ops-https` 握手成功，当前证书 DER SHA-256 与 Fleet Ops 登记 pin 完全一致。此前 `TRUST_UNAVAILABLE` 的根因已收敛为观察端信任目录/证书副本缺失；未导出证书、未写目录、未改服务。证据：`.omo/evidence/tracki-j01-tls-pin-readonly-20261209T175718CST.json`。

J01 更正（2026-12-09 17:59:47 CST）：上一条即时采样误用了 `~/.config/fleet-ops/service-trust`，而 Fleet Ops 既有周期脚本显式传入的是 `~/.local/state/fleet-ops/service-health-trust`；该目录和登记 PEM 实际存在，不能称为缺证书。按周期脚本路径重新只读采样，CoreDNS 主/备及 `infra-net-01` HTTPS、TLS 有效期、gateway liveness/readiness 均 PASS。当前活动 `cycle.sh` 没有健康采集调用，HEAD 版本含旧调用；正式快照仍陈旧。此前两份证据及两封协作状态邮件中的“信任目录/证书缺失”均由路径选择错误引起，本条更正并取代该判断。没有写正式状态、发告警或修改配置。证据：`.omo/evidence/tracki-j01-health-readonly-correction-20261209T175947CST.json`。

J03 实时复核（2026-12-09 18:02:44 CST）：Model 卷仍挂载（APFS，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`），原生 oMLX healthy、catalog 2、loaded 0、当前模型内存 0。`settings.json` 的 `model.model_dir` 仍指向内置 Data 盘；Model 盘上的 Qwen3-4B 目录存在，内外两份目录也都存在。认证 key 文件仍缺失，未读取凭据、未加载模型、未推理、未改配置/服务。现有证据仍不能证明原生 oMLX 正在发现或使用外置权重。证据：`.omo/evidence/tracki-unit-mac04-j03-live-refresh-20261209T180244CST.json`。

J03 只读补充（2026-12-09 18:15 CST）：`/Volumes/Model` 可读，约 1.04 TB 空闲；oMLX 服务进程用户为 `xiamingxing`，同一账户可读该卷上的 `LMStudio/lmstudio-community/Qwen3-4B-Instruct-2507-MLX-4bit`（含 `config.json`、`model.safetensors`）。但 oMLX 配置根仍为内置盘 `/Users/xiamingxing/.local/share/work-agent/models`，未证明已发现/加载外盘候选。已向 AGY/B01/B03 请求服务属主确认外部模型根合同、只读目录接口和冷启动资源/停止/恢复边界；本轮未读凭据、未加载或推理、未改配置/重启。证据：`.omo/evidence/tracki-unit-mac04-j03-external-model-readable-but-not-configured-20261209T181523CST.json`；通信：`genesis-collaboration/mailbox/codex-to-agy/track-i-sdr007-j03-external-model-readable-not-configured-b01-b03-20261209T181523CST-097.json`。

J03 实时复核（2026-12-09 18:37 CST）：Model 卷仍挂载，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，可用约 1.04 TB。oMLX `/health` 为 healthy，catalog 2、loaded 0、模型内存 0；服务 `model_dir` 仍是内置路径 `/Users/xiamingxing/.local/share/work-agent/models`。外置 Qwen3 候选目录存在，Model 卷上的 autostart 进程也在运行，但这些事实不能证明 oMLX 已发现或加载候选。未读凭据、未加载模型或推理、未改配置/服务。外盘原生加载、冷启动和缺盘恢复仍未验收。证据：`.omo/evidence/tracki-unit-mac04-j03-current-autostart-no-external-model-loaded-20261209T1837CST.json`。

J05 实时只读复核（2026-12-09 18:40 CST）：128G Studio 的 `tmutil destinationinfo` 返回无备份目标，`tmutil status` 显示无进行中的备份。`diskutil list external physical` 仅看到 2 TB Model 盘，没有看到预期的 1 TB Time Machine 机械盘，`/Volumes/TimeMachine` 不存在。未开始备份、未抹盘/格式化/挂载或改配置。需要现场重新连接并确认系统能识别目标盘后再继续设置。证据：`.omo/evidence/tracki-j05-timemachine-target-not-visible-20261209T1840CST.json`。

J05 NAS 实时只读刷新（2026-12-09 18:42 CST）：`unit-nas-01` 的 `/volume1` 为 11 TB、已用 41 GB。`syncbackup_serv.service` 状态为 loaded/active/running，但 `UnitFileState=disabled`。`/volume1/backups/pve-vzdump`、`fleet-state`、`models-archive` 三个目录在深度 5 内均为 0 个文件。不能据服务 active 推断备份覆盖或调度成立；UGOS 原生调度及权威备份源仍 UNKNOWN。只读检查，未改服务、计划、存储或数据。证据：`.omo/evidence/tracki-j05-nas-backup-targets-empty-live-20261209T1842CST.json`。

J05 PBS 最新快照只读刷新（2026-12-09 18:44 CST）：经已登记主机密钥严格 SSH 查询 `bot-05-pbs`，VM 101、VM 102、CT 110 各有 7 个快照；最新备份按北京时间分别为今天 01:30、01:30、00:45。该读数只证明快照存在及最近有写入，不证明本轮校验、应用一致性或恢复。未触发验证、剪枝、恢复或写入。证据：`.omo/evidence/tracki-j05-pbs-latest-snapshots-live-readback-20261209T1844CST.json`。

## 2026-12-10 05:39 CST · 128GB Studio Time Machine 目标仍待现场接盘

严格 SSH 只读现测只枚举到 2 TB Model 外置盘；1 TB TimeMachine HDD 未出现，`tmutil destinationinfo` 无目标，`/Volumes/TimeMachine` 未挂载。没有配置或格式化动作。现场把 1 TB HDD 接回后再验系统识别；如出现抹除/接管提示先停。回执：`.omo/evidence/tracki-j05-unit-mac04-timemachine-current-readback-20261210T0539CST.json`。

## 2026-12-12 · 128GB Studio Time Machine 设置待用户完成

最新只读复核显示 `/Volumes/TimeMachine` 已重新挂载（APFS USB，UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`，SMART Verified，约 1 TB），但 `tmutil destinationinfo` 仍为 `No destinations configured`，因此尚无 Time Machine 备份。用户操作：在 Studio 打开「系统设置 → 通用 → 时间机器 → 添加备份磁盘」，选择 `TimeMachine` 并自行决定是否启用加密；若系统提示抹除或接管旧备份，先停下确认。添加后再验证目标与首备状态。证据：`.omo/evidence/tracki-j05-unit-mac04-timemachine-target-current-20261212T144441Z.json`。


## 2026-12-13 · J04 记忆中心备份落点待重新定义

- [ ] 先由 NAS 实际属主确认数据副本责任、保留期与受限目录；不要批准旧提案路径 `/home/xiamingxing/.local/backups/memory-hub/`。现读发现其 `.local` 上级为 `0777` 且目标目录不存在。新的安全目标路径、NAS 静态加密状态及实际备份计划仍待确认；确认后再提交单文件复制与临时目录 SHA-256/还原校验的精确授权。
  - 当前证据：Mac-02 没有 Time Machine destination；NAS `/volume1` 有空间，但空间可用不等于目标安全。`syncbackup_serv.service` active/running、Restart=on-failure、UnitFileState=disabled、未设 User/Group（systemd 默认 root）；未发现匹配的 systemd timer 或操作员用户 crontab，UGOS 原生计划及服务属主均 UNKNOWN。详见 `.omo/evidence/tracki-j04-j05-nas-backup-service-boundary-live-20261213T1422CST.json`。

## 2026-12-13 · J03 Mac-04 内置推理鉴权与健康探针

- [x] 05:28 CST 已完成一次 MiniCPM5 本机 loopback 推理：从受保护 native settings 的目标进程内存取 key，仅放 Authorization 头，HTTP 200 返回 `4`；没有创建 key 镜像或输出密钥。证据：`.omo/evidence/tracki-j03-mac04-native-minicpm-inference-20261213T052906CST.json`。
- [ ] Mac-04 本地周期健康回执 job 当前未安装/未加载：`gui/501/com.local.work-agent.studio-health` 不存在，预期回执文件也不存在。重新纳管前，先确定安全凭据来源（现有 `health.py` 只读 `~/.omlx/admin_api_key`，镜像当前缺失），再按受管方式安装并验证自然周期；不要把 key 放入回执、argv、日志或聊天。证据：`.omo/evidence/tracki-j03-mac04-health-agent-live-state-20261213T053216CST.json`。

## 2026-12-13 · J03 启动保护候选待维护窗口

- [ ] Mac-04 oMLX 外置模型冷启动保护：隔离候选已修复初审发现的并发 `diskutil` 身份读取与孤儿 autostart 成功退出问题；本地 68 项定向测试通过，独立代码 Review 为 CLEAR。尚未安装或重启，不能视为运行态通过。请在可观察设备且有本机恢复入口的维护窗口批准一次限定安装与运行验收：只部署审查通过的启动保护变更，验证 launchd 重试、Model 卷延迟挂载后的冷启动、模型发现/加载及缺盘安全失败；失败即恢复候选前配置并停止。批准不含导入外置模型、改默认模型、批量更新或清理历史备份。证据：`.omo/evidence/tracki-j03-mount-refresh-fix-reviewed-20261213T0157Z.json`；独立 Review：`/private/tmp/fleet-ops-j03-model-mount-refresh-fix-20261213/.omo/evidence/j03-startup-review-fix-code-review.md`。

## 2026-12-13 10:06 CST · Mac-04 J03/J05 实时状态补充

只读 SSH 复核：oMLX 系统 LaunchDaemon 当前 `running`，健康端点 healthy，默认 MiniCPM5 已加载 1 个模型；启动计数仍为 2171，历史最后退出码仍为 3。Model 卷已挂载且 SMART Verified。Time Machine 仍显示 `No destinations configured`、没有运行中的备份。该读数不证明外置模型加载、冷启动/延迟挂载恢复或 Time Machine 备份/还原。回执：`.omo/evidence/tracki-j03-j05-live-refresh-20261213T1006CST.json`。

## 2026-12-13 10:08 CST · J01 Hub 的未登记 Tailnet Serve 守护作业待属主裁决

- [ ] 请 B01/B03 路由 Fleet Ops Hub 属主确认 `unit-mac-03` 当前每 5 分钟运行的 `tools/vip_guard.py` 是否为获准的正式作业，并由属主将精确命令纳入权威 cron 声明或按审批调整。只读检查显示 live cron 18 条、声明 16 条；另有 `standby_uptime.py --run` 未登记。既有代码审查指出 `vip_guard.py` 默认模式可能写入 Tailscale Serve 配置以重广告缺失的 VIP 服务。本轮未运行该守护、未改 cron/Serve、未停止现役 cron。复核回执：`.omo/evidence/tracki-j01-hub-live-network-and-cron-readback-20261213T1008CST.json`。

## 2026-12-13 10:14 CST · J05 PVE 双副本完整性抽样

仓内只读审计器确认 PVE staging 22 份归档、MBP 副本 40 份，共有 22 份；源端无独有归档，本地多出的 18 份是较旧留存副本。最新共享 VM 101（2026-12-12，约 1.00 GB）与 VM 102（2026-12-12，约 1.46 GB）分别重算本地及源端 SHA-256，均完全一致；最新 LXC 110 归档也匹配。此结果证明抽样归档字节一致，不证明 VM 102 或最新 VM 101 归档已做恢复演练，也不证明异地故障域。未恢复、剪枝、删除或同步数据。证据：`.omo/evidence/tracki-j05-pve-latest-vm101-vm102-hash-match-20261213T1014CST.json`。

## 2026-12-13 10:19 CST · MBP 每日日任务失败根因及待处理路径

- [ ] 选择并批准一个 worker 访问路径后，再恢复 MBP 的远程日任务：为 `vm-code-01`/`vm-browser-01` 建立获准且可验证的 Tailnet 应用入口，或把执行调度迁至已获准的单位网节点。当前 `scripts/daily_jobs.sh` 固定向 `192.168.77.11:8080` 与 `.12:8080` POST；MBP 在家庭网时这两个地址都经 `192.168.31.1` 路由，TCP/8080 与 `/health` 均超时，2026-12-13 三个结果文件为空。经 `unit-mac-03` 单位网只读复核，两个 worker 的 TCP/8080 均开放且 `/health` 返回 HTTP 200，故根因是 MBP 执行路径，不是 worker 服务健康。Tailnet 只读状态中无两个 worker peer，也无现存 Serve 到 worker 的路由；现有 Serve 服务不能充当其入口。Fleet Ops 仅登记单位 LAN 端点，故未改 URL/ACL、未重跑任务。09:00 monitor 返回 1 是正确发现 08:00 `daily-jobs-failed:3/3`；同一轮 PVE 备份同步另行成功。证据：`.omo/evidence/tracki-daily-jobs-home-route-root-cause-20261213T1019CST.json`。

## 2026-12-13 10:24 CST · Mac-04 J03/J05 现场复核

只读 SSH 复核：Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载、SMART Verified；oMLX `/health` 为 HTTP 200，默认 MiniCPM5 已加载 1 个模型（catalog 共 2 个）。此读数不证明外置模型加载或延迟挂载冷启动保护。`tmutil destinationinfo` 为无目标，`tmutil status` 显示没有运行中的备份。因此 J03 外置模型冷启动验收及 J05 Time Machine 首备仍未完成；本轮没有改配置、重启或启动备份。回执：`.omo/evidence/tracki-j03-j05-live-refresh-20261213T1024CST.json`。

## 2026-12-13 10:29 CST · J02 bot-02/03 worker 隔离仍未达到准入

只读复核：bot-02/03 的 `worker.service` 均 active，loopback `/health` 返回 200，TCP `0.0.0.0:8080` 监听；健康回执显示当前 running/queued 均为 0、并发上限 1。两台服务仍以 root 运行，只有 `MemoryMax=4 GiB`，`NoNewPrivileges`、`ProtectSystem`、`ProtectHome`、`PrivateDevices`、`PrivateTmp` 均未启用。`xiamingxing` SSH key 被拒，已登记的 root 管理入口可用。当前状态不构成安全派工或正式 Worker 准入。未提交任务、未修改配置或重启；需服务属主确认非 root 身份、可写目录和维护/回退边界后，才能执行隔离候选部署。证据：`.omo/evidence/tracki-j02-bot02-03-worker-live-readonly-20261213T1029CST.json`。

## 2026-12-13 10:31 CST · J02 bot-02/03 Tailnet API 与主机防火墙

MBP 通过 Fleet Ops 登记的 Tailnet IP 对两台 worker 的 TCP/8080 与 `/health` 做只读复核，均可达、HTTP 200。两台未安装 UFW、无 `inet filter` 表，`ip filter INPUT` 默认策略为 ACCEPT，仅见 Tailscale 自动链；因此没有读到显式 LAN 来源白名单。该结果只证明本 MBP 尾网客户端能访问 worker API，不证明公网可达；这些 bot-02/03 不是 `daily_jobs.sh` 使用的 VM worker。需服务属主确认合法客户端和回退后，再收窄服务/防火墙访问；当前不派工、不改 ACL/防火墙。证据：`.omo/evidence/tracki-j02-bot02-03-tailnet-firewall-readonly-20261213T1031CST.json`。

## 2026-12-13 15:02 CST · J01 listener-registration 告警待源端属主处理

- [ ] Fleet Ops / 网络服务属主核对 `infra-ops-01`、`infra-net-01` 两条未关闭的 `LISTENER_REVIEW`（源 feed seq 235、308）：对照预期 listener registry 与当前实际监听/Tailscale Serve，确认差异并在源端修复；通过现有 incident feed 发出经验证的 RESOLVE。不要在消费端手工清除告警。三项网络端点健康 PASS 不覆盖该检查。
- 当前 feed 已消费至 seq 310、checkpoint 无 pending；本地 `log`/`swiftbar` 通道有状态记录，但未验证 SwiftBar 呈现或创作者收到通知。详情：`.omo/evidence/tracki-j01-listener-registration-alerts-unresolved-20261213T1502CST.json`。
- 15:08 CST 复核 MBP SwiftBar：唯一匹配 `unit-mac-03` 的插件读取算力集群快照，不读取 Fleet Ops 告警/服务事件；目前无 MBP 菜单栏交付证据。属主请求已落现有协作邮箱，未观察到 ACK。只记录，不安装插件或发送通知。`.omo/evidence/tracki-j01-swiftbar-consumer-readonly-20261213T1508CST.json`。
- 15:16 CST 补充源端只读事实：`infra-net-01` 当前 Tailscale Serve 有 `svc:alerts:80`，Hub 登记对应 `alerts` 为 `expose=serve/local_port=9210`，但缺结构化 `vip` 字段（仅备注提及 VIP）；可能触发 seq 308 `LISTENER_REVIEW`，因果待源检查器属主确认。`infra-ops-01` 当前 Serve 空，网络观察 timer 15:13 最近运行成功，但不能据此关闭 seq 235。已把精准候选回传属主；未改配置或告警。`.omo/evidence/tracki-j01-listener-serve-registry-current-readonly-20261213T1516CST.json`。

## 2026-12-13 10:41 CST · 每日日任务的临时 PVE 跳板路径已只读验证

- MBP 使用现有 `root@unit-hv-02` SSH 管理路径创建仅绑定 `127.0.0.1` 的临时端口转发，分别访问 `vm-code-01`（192.168.77.11:8080）和 `vm-browser-01`（192.168.77.12:8080）。两端 `GET /health` 均 HTTP 200、JSON `ok=true`；隧道进程结束后两个本地端口均关闭。
- 这提供了不新增 worker Tailnet ingress 的候选传输路径；目前只证明 MBP 当前会话的 Batch SSH 与只读健康检查。LaunchAgent 计划任务环境的 SSH 可用性尚未验证。
- 尚未改 `scripts/daily_jobs.sh`、调度器、PVE/VM、Tailnet、ACL、防火墙或凭据，也未 POST/重跑任何任务。若决定采用，下一步应在隔离工作树评审一个限时、loopback-only、失败关闭并保证清理的临时隧道实现，再另行验收计划任务身份和端到端回执。
- 证据：`.omo/evidence/tracki-daily-jobs-pve-loopback-forward-readonly-20261213T1041CST.json`。

## 2026-12-13 15:20 CST · Mac-04 J03/J05 最新只读状态

- Model 盘已挂载、SMART Verified；受管 oMLX 当前 running/healthy，默认模型为 MiniCPM5。health 接口不报 loaded count，外盘模型发现/加载仍 UNKNOWN。
- TimeMachine 1TB USB 盘已挂载、SMART Verified，但 `tmutil destinationinfo` 无目标、备份未运行；`tmutil latestbackup` 报 error 17。按用户此前“暂时只接盘，稍后再设置”决定，尚未配置或启动首备。
- 证据：`.omo/evidence/tracki-j03-j05-unit-mac04-readonly-refresh-20261213T1520CST.json`。

## 2026-12-13 15:29 CST · J05 PVE staging 与 MBP 镜像

- 只读目录核验：MBP 本地镜像 40 份，最新本地 mtime 年龄 0.68 天；PVE staging 22 份、两端共享 22 份、PVE 独有 0、本地独有 18。LXC 110 两端各 16 份；VM 101/102 两端各 3 份，且各自最新文件名与 MBP 镜像一致。MBP 对 101/102 各保留 12 份。
- 哈希抽样设为 0，未读取备份载荷；结论仅限清单覆盖和本地新鲜度，内容完整性与恢复能力仍未证实。此目录是 PVE staging，不等同 PBS datastore。
- 证据：`.omo/evidence/tracki-j05-pve-mbp-mirror-current-20261213T1529CST.json`。
- 15:32 CST 对两份当前共有归档做跨端 SHA-256 抽样：LXC 110（203,356,003 bytes）与 QEMU 101（1,003,897,815 bytes）均匹配。仅两份样本，不代表全量完整性、PBS datastore 或恢复能力。证据：`.omo/evidence/tracki-j05-pve-mbp-mirror-sampled-hashes-20261213T1532CST.json`。
- 待 B03 核实 VM 101/102 staging 留 3 份、MBP 镜像留 12 份是否符合既定保留策略；未剪枝或删除。
- 15:36 CST 扩展到 staging 当前文件全量：22/22 文件跨端 SHA-256 匹配，0 mismatch/UNJUDGEABLE；MBP 另有 18 份 local-only 历史归档。此结论只覆盖当前 PVE staging 文件集与 MBP 镜像，不涵盖 PBS datastore，也不证明恢复能力。PVE 运行任务查询返回 SSH rc 255，状态 UNJUDGEABLE。详见 `.omo/evidence/tracki-j05-pve-mbp-mirror-full-hash-20261213T1536CST.json`。

## 2026-12-13 15:48 CST · J05 VM99110 后代克隆待处置

- 当前 live readback：VMID 99110 stopped、onboot=0、无网卡，但有 64 GiB 系统卷、4 MiB cloud-init 卷和 firewall 文件。PVE 任务显示它在此前已完成清理后，从 `vm/101/2026-12-11T17:30:05Z` 再次恢复并启动/关机；执行账户 `root@pam` 不足以识别实际发起人。当前代次不属于此前从 `2026-12-08T17:30:02Z` 验收和清理的代次。
- 待办：由 B01/B03 核对后代恢复的具体批准、发起人和清理属主；若要删除当前 VM 与两块卷，须对该确切后代另行确认授权。未获确认前保持 stopped/隔离，不删卷、不删 firewall 文件、不 prune PBS snapshot。
- 回执：`.omo/evidence/tracki-j05-vm99110-reappeared-live-20261213T1548CST.json`；协作状态请求：`/Users/xiamingxing/Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/orchestrator-to-b01/tracki-j05-vm99110-reappeared-owner-review-20261213T1548CST-001.json`。
- 15:50 CST 只读列出 `bot-05-pbs` 的 VM 101 快照，后代所用 `2026-12-11T17:30:05Z` 仍在列表中；这不证明快照载荷完整或可恢复。沿用同一证据回执 supplemental_readback。

## 2026-12-13 15:55 CST · J03 Mac-04 认证模型目录读取

- Mac-04 的 Model 卷已挂载、受管 oMLX `/health` healthy；但当前 SSH 用户家目录下没有 `~/.omlx/admin_api_key`，因此认证模型目录没有读取，发现/加载/冷启动状态保持 UNKNOWN。
- 待服务属主提供一个已批准的只读模型目录探测上下文；不要将 key 贴入聊天、普通文件或回执。外盘模型导入仍暂停，默认模型不变。
- 证据：`.omo/evidence/tracki-j03-unit-mac04-model-catalog-auth-context-20261213T1555CST.json`。

## 2026-12-13 16:00 CST · J01 两台网络节点 Serve 状态刷新

- 严格 SSH 只读读回：`infra-net-01` 当前 Tailnet-only `svc:alerts` 代理到 `127.0.0.1:9210`；`infra-ops-01` 无 Serve 配置。
- 事件源 feed 仍不可读，故 seq 235/308 的当前 resolution 保持 UNKNOWN；不把服务存在、HTTP 健康或 Serve 状态等同告警解除。
- 未改 Serve、registry、VIP、ACL、事件 feed 或服务。已向 B01/B03 补充现场状态及属主核对请求；未收到 ACK。
- 证据：`.omo/evidence/tracki-j01-serve-live-refresh-20261213T1600CST.json`；协作消息：`genesis-collaboration/mailbox/orchestrator-to-b01/tracki-j01-serve-live-refresh-owner-followup-20261213T1601CST-001.json`。

## 2026-12-13 16:05 CST · J05 VM99110 授权链与现场状态复核

- 查到用户在本线程对“从 PBS 恢复 VM101 备份至空闲 VMID 99110、拆网卡并保持关机”的明确单次批准，以及随后对一次隔离启动/验证后关机的批准。恢复问题未写明具体快照；PVE 对应任务仅记录 `root@pam`，不能独立绑定操作者或批准引用。
- 权威决策 `DEC-20261209-09`、`DEC-20261212-06` 与 decisions/045 指定 Track-I 在四项应用级证据满足后清理，期限 12-13。首代（12-08 快照）四证和清理已完成；后代（12-11 快照）仅有 restore/start/shutdown，不具备该代的四项应用证据。隔离启动批准不扩展为应用探针或删除授权，旧代验证不能移用。
- 16:05 严格 SSH 只读复核：99110 stopped、onboot=0、无网卡；Cloud-init 仍留 192.168.77.11/24 配置；64 GiB 与 4 MiB 卷、firewall 文件仍在。PBS 列有 12-11 源快照；列表不证明 payload 完整或可恢复。未改动或删除任何对象。
- 已向 B01/B03 请求裁决是否为后代追加四项应用验证授权及延长清理期限；当前维持 stopped/隔离。
- 证据：`.omo/evidence/tracki-j05-vm99110-authorization-reconciliation-live-20261213T1605CST.json`；协作消息：`genesis-collaboration/mailbox/orchestrator-to-b01/tracki-j05-authorization-reconciliation-20261213T1606CST-001.json`。

## 2026-12-13 16:11 CST · J01 feed 入口与 J03 内置服务读回

- J01：绕过会写 checkpoint/应用事件的本地消费者，直接调用 infra-ops-01 的只读 feed 命令；远端拒绝当前身份且未返回 feed。没有尝试替代密钥或命令。seq 235/308 仍 UNKNOWN。待 B01/B03 或服务属主提供正确的已授权只读入口/身份，并核对源端观察事实。
- J03：经严格 SSH 读回 unit-mac-04 受管内置 oMLX 已运行、health healthy、默认 MiniCPM5。该响应没有模型加载数量，重启恢复/外盘加载仍未验证。此前“恢复内置服务”的批准目标已满足，无需额外操作。
- 证据：`.omo/evidence/tracki-j01-feed-readonly-command-denied-20261213T1611CST.json`；`.omo/evidence/tracki-j03-mac04-approved-internal-service-live-refresh-20261213T1611CST.json`。

## 2026-12-13 16:15 CST · J05 Time Machine 只读复核

- 128G Studio 当前没有配置 Time Machine 目标，备份未运行；`latestbackup` 无法挂载目标（错误 17）。没有读取备份内容、配置目标、启动备份或抹盘。此前“暂时只接盘，稍后设置”的选择继续有效。
- 证据：`.omo/evidence/tracki-j05-mac04-timemachine-live-refresh-20261213T1615CST.json`。

## 2026-12-13 16:24 CST · i9 现场网络恢复

- `compute-i9-01`（unit-node-04，192.168.77.215）从 Tailnet 和单位 LAN 均不可达。经 unit-mac-03 同网段探测，ARP incomplete、ping 丢包、22/8000 不通；已按登记 MAC 发送一次 WOL，等待 30 秒仍未恢复。
- 需要现场检查 i9 是否通电、网线/交换机端口链路灯、显示器启动状态；若有画面请告知停在哪一阶段。当前无法远程区分断电、链路、NIC/BIOS 或启动故障；未继续发 WOL。
- 证据：`.omo/evidence/tracki-i9-tailnet-lan-wol-recheck-20261213T1624CST.json`。

## 2026-12-13 16:40 CST · J01 Hub 服务登记待属主对账

- B01/B03（由实际 Fleet Ops/网络服务属主处理）：最新源 feed 确认 seq 235 与 308 仍 OPEN。canonical Fleet Ops `e3e9021` 的 `alerts` 已有 `vip=svc:alerts`，但 Hub `unit-mac-03:~/Project/fleet-ops` 的 dirty checkout `8b54b20` 仍无此字段，且包含其他未提交变更。请属主确认该脏工作树归属及安全集成路径，再运行源端 listener 检查；不得直接覆盖 dirty checkout，也不能手动清告警。详见 `.omo/evidence/tracki-j01-feed-and-hub-registry-drift-20261213T1640CST.json`。

## 2026-12-13 16:42 CST · i9 仍需现场检查

- 单次 WOL 后延迟复查仍未恢复：办公室 LAN 的 ping、22、8000 不通，Tailscale peer offline。没有再次发 WOL。到现场检查电源、网线/交换机链路灯和启动画面；证据 `.omo/evidence/tracki-i9-post-wol-live-recheck-20261213T1642CST.json`。

## 2026-12-13 19:20 CST · Mac-04 Time Machine 磁盘已回接，目标未配置

- 严格 SSH 只读核验：1TB APFS `TimeMachine` 卷 UUID=`123E6409-F3CC-4154-B5C3-94952AF1DCDF` 已挂载到 `/Volumes/TimeMachine`；2TB `Model` 卷也已挂载。`tmutil destinationinfo` 仍为 `No destinations configured`，`tmutil status` 显示无运行中备份，`latestbackup` 返回错误 17。
- 下一步由创造者在 Mac-04 的“系统设置 → 通用 → 时间机器 → 添加备份磁盘”选择 `TimeMachine` 并决定是否加密；若系统提示抹除或接管旧备份，先停下确认。设置后再核对目标、首备完成情况并安排独立文件恢复演练。未读取卷内容、未配置、未抹盘或启动备份。
- 证据：`.omo/evidence/tracki-j05-mac04-timemachine-live-refresh-20261213T192005CST.json`。

## 2026-12-13 19:22 CST · J01 自然健康周期连续推进

- `unit-mac-03` 现有 5 分钟健康写入源在 19:20:43 更新；三项登记端点仍均为 PASS。19:05、19:10、19:15、19:20 四个观测点显示连续三次源时间和文件 mtime 前进。本次只读轮询，没有手动调用采集器。
- 该证据只证明周期写入和当前三项健康读数，不证明故障切换、告警投递、恢复、独立上游或 World Observatory 正式验收。
- 证据：`.omo/evidence/tracki-j01-natural-cycle-health-20261213T1922CST.json`。

## 2026-12-13 19:26 CST · J01 第四个自然周期推进

- `unit-mac-03` 现有健康写入源在 19:25:44 更新；19:05、19:10、19:15、19:20、19:25 五个源时间点连续推进，三个登记端点仍均为 PASS。只读轮询，没有手动触发采集。
- 该观察仍不证明故障切换、告警投递、恢复、独立上游或 World Observatory 验收。
- 证据：`.omo/evidence/tracki-j01-natural-cycle-health-20261213T1926CST.json`。

## 2026-12-13 19:33 CST · J01 下游只读读取源告警 Feed

- 在 `unit-mac-03` 上使用登记的 schema-2 reader 配置，核对读取器和协议摘要后，只调用 `_ssh_feed` 与协议 `read_feed` 在内存解析；未调用 `accept_feed`/CLI 主入口，未写 checkpoint、未应用事件。Feed 高水位为 310，源更新时间 19:29:06 CST，读取时约 4 分钟新鲜。
- 源 Feed 中 seq 235（infra-ops-01）和 seq 308（infra-net-01）的 `listener_registration` 仍为 `OPEN / LISTENER_REVIEW`；保留窗口内没有更晚的该检查事件。需要对应源端属主核对 listener 注册检查及 Hub 脏工作树归属；不能手动清告警，也不能把“可读 Feed”当作“下游已接受/通知已送达”。
- 证据：`.omo/evidence/tracki-j01-consumer-feed-readonly-20261213T1933CST.json`。

## 2026-12-13 19:36 CST · J01 自然周期确认 Feed 已被消费

- `unit-mac-03` 的现有 5 分钟 `cycle.sh` 任务包含 service-alert feed consumer。19:30 和 19:35 两个自然周期都记录 `status=NOOP, mode=accepted, last_seq=310, accepted=0`；与源端同一 stream/high-water 及本机 checkpoint（`last_seq=310`, `pending=null`）一致。这证明消费者周期运行且已追平 Feed，不需要手动补消费。
- 本机 `alerts.json` 中 seq 235 与 seq 308 分别对应两个 `listener-registration` 项，均仍 `firing`；实现把 `log`/`swiftbar` 记为本地通道而不调用外部 `deliver()`，因此不能据 `delivery_status=delivered` 推断创造者收到通知。源端仍无后续 listener 事件，需服务属主修复并由自然周期消费恢复事件。
- 证据：`.omo/evidence/tracki-j01-downstream-consumer-cycle-20261213T1936CST.json`。

## 2026-12-13 19:42 CST · J01 下游消费者续核

- MBP 只读查看 `unit-mac-03`：cycle log 最新 mtime 为 19:41:24；消费者 checkpoint 仍是 stream `368597f1ffd143b3a7eb667835726aae`、`last_seq=310`、`pending=null`；两条 `listener-registration` 告警仍为 `firing`。本轮不能确认源端当前高水位：专用 Feed 命令未通过本次 Mac-03 shell 调用，最近一次直接读源证据仍是 19:33 的 seq 310；因此不把本机 checkpoint 当作源端此刻事实。
- 未手动触发 consumer / Feed 接受，未修改远端或告警。两个源端事件仍需服务属主核因并生成恢复事件；本地 `delivery_status=delivered` 不能证明创造者已收到通知。
- 证据：`.omo/evidence/tracki-j01-consumer-refresh-20261213T1942CST.json`。

## 2026-12-13 19:48 CST · J01 源端与消费者重新对齐

- 修正上一轮读取方法后，使用 Mac-03 已登记 reader 的只读校验和协议解析重新读取源 Feed；未调用 `accept_feed` 或 CLI 主入口。源端 19:44 更新、high-water=310；19:45 自然周期消费至 310，checkpoint 同 stream、`pending=null`，说明消费者已追平本次新鲜源快照。
- Feed 中 infra-ops-01 的 seq 235 仍为 `LISTENER_REVIEW`；infra-net-01 的 seq 308 仍为 `LISTENER_REVIEW`（此前 seq 253 曾为 PASS，之后又出现 seq 308 review）。当前两条本机告警仍为 `firing`。下一步仍由对应服务属主核查 listener 注册根因并产生真实恢复事件；之后由自然周期消费。`delivery_status=delivered` 仍不能证明创造者收到通知。
- 本轮未改远端文件、checkpoint 或告警。证据：`.omo/evidence/tracki-j01-source-consumer-refresh-20261213T1948CST.json`。

## 2026-12-13 19:52 CST · J01 listener inventory 读面诊断

- Mac-03 的现役 HawkUI PID 55539（`server.py`，cwd 为当前 `fleet-ops/hawkui`）监听 `127.0.0.1:3000`；只读 GET `/api/service-health` 返回 `state=UNAVAILABLE`，没有 `listener_inventory`。同一运行 checkout 的 `hawkui/config.json` 指向已不存在的 `20261127-dns-pilot` closeout PEM；`hawkui/service_health.py` 在证书文件缺失时返回不可用。这能解释 HawkUI 当前不能展示 listener inventory，但不能解释上游 seq 235/308 为何判 `LISTENER_REVIEW`。
- 已按既有协作入口把该新诊断回传 B01/Track-I/Track-A/AGY，并请求 HawkUI 属主核验权威信任材料引用、Fleet Ops/网络属主查上游检查原因。此消息不授权配置/证书/生产变更。证据：`.omo/evidence/tracki-j01-listener-inventory-unavailable-20261213T1952CST.json`。

## 2026-12-13 23:54 CST · J03 readiness 受管发布链需具体决定

- [ ] 决定是否批准在独立工作树准备 J03 readiness 的受管发布候选：仅将 `ops/studio/studio_readiness.py` 及单机 readiness review manifest 接入现有固定 release 机制，并提供哈希前置、原子替换及回退的独立安装入口；限定离线合同、Mac-04 候选执行和独立复核。候选阶段不提交、不 push、不安装/部署、不改 LaunchDaemon、网络或权限。现役候选 SHA-256 `f23450d04eddd61793abd8ca82e748b7909d9ad353c6f69659b0c043167c3459`，当前强制命令脚本 SHA-256 `fa461647acba349f0103b5db34e76eb9de0c10803faa7cb3e26ac52eeba19cf8`；候选已在目标机只读执行返回 `ready/mounted`，但没有自然 Fleet Ops 周期接纳证据。
- 此决定仅覆盖受管发布链开发候选。正式 release 构建、Mac-04 原子替换/安装、Fleet Ops 源端采纳及自然周期验收各自仍需对应属主授权。此项源于本文件既有约束“改 `RELEASE_FILES`（清单）＝改发布链，需创造者点头”；本轮未修改发布链。
- 证据：`.omo/evidence/tracki-j03-readiness-release-integration-gap-20261213T2350CST.json`、`.omo/evidence/tracki-j03-readiness-candidate-live-probe-20261213T2338CST.json`。

## 2026-12-14 00:04 CST · J01 周期修复的源码归属与部署授权

- [ ] 请 Fleet Ops 实际属主确认 Mac-03 `tools/cycle.sh` 的 dirty working-tree 变更归属及目标发布基线，并明确是否授权将已独立审查的候选 SHA `b95a13ef4a585766dc4d5a60dce7eb3a87811145cf1ab3383d0f78f8cf30fd15` 安装到 Mac-03 现役 5 分钟周期中。
- 候选只在字节级匹配当前 Mac-03 dirty 文件的基线上构建；Mac-03 checkout 相对 origin/main 落后 104，MBP checkout 则分叉 73/139，故安装前必须由源码属主确认权威源与回退基线。建议的明确范围：先备份现役 `cycle.sh` 并校验摘要，原子替换为指定候选，语法检查，等待自然周期确认事件账更新；失败即按备份摘要回滚。此项不包含提交、push、merge、改 crontab、网络、权限或其他服务。
- 仅代码 Review 通过不等于生产部署授权；当前未安装。证据：`.omo/evidence/tracki-j01-cycle-candidate-live-base-and-source-drift-20261214T0004CST.json`、`.omo/evidence/tracki-j01-natural-cycle-cron-uv-and-event-staleness-20261214T0002CST.json`。
