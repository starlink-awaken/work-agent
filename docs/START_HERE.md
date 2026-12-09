**2026-12-06 23:27 CST：**J01 隔离集成候选基于当前 M4 `f6a1ca53` 完成独立复审 `CLEAR / APPROVE`。修复项包含首次运行私有状态子目录、坏 pending receipt 隔离后继续采样，并以 `python -I` 增加真实 CLI 启动回归。`make check` 通过；全仓 `unittest discover` 为 709 项通过、1 项跳过；J01 定向测试 15/15，Shell 语法、Python 编译及 diff whitespace 检查通过。候选留在独立 worktree，未提交/合并/部署；生产 cycle/launchd/状态/告警未改。正式上线仍需 Fleet Ops owner 按具体验收窗授权；AGY 已指出 V0.2 当前消费字段与上游健康合同不匹配，部署后仍需单独修复/验收消费者投影。详见[USER-ACTIONS](../tasks/USER-ACTIONS.md)与[独立复审报告](../.omo/evidence/network-health-integration-final-code-review.md)。

**2026-12-06 23:12 CST：**J01 网络健康周期候选已在独立 Fleet Ops worktree 基于当前 M4 权威版本 `f6a1ca5` 重放，原候选 worktree 未改。重放时发现并修正 Python `-I` 隔离模式下本地 `fleetlib` 导入路径缺失；两个 CLI 以 `-I -B` 实测可启动，定向合同测试 12/12 通过，py_compile、`sh -n`、`git diff --check` 通过。M4 现役手动健康采样 3/3 PASS；生产 `cycle.sh`、launchd、状态与告警均未改。新集成候选正在独立复审，需 Fleet Ops owner 按具体授权部署后才能验收自然周期、AGY 消费及恢复语义。详见[待办记录](../tasks/USER-ACTIONS.md)。

**2026-12-06 21:04 CST：**重新读取权威 M4 Fleet Ops 后，发现正式周期已前进到 `5e3995d`，旧周期证据需作废；M4 工作树只有维护手册改动。当前 `cycle.sh` 调用 `unit_endpoint_health.py` 与可选 `service_alert_feed.py`，未调用通用 DNS/HTTPS `service_health.py`；因此手动健康读数仍不进正式服务健康周期。MBP Fleet Ops checkout 仍旧且多处脏改，暂不在其上集成或部署。详见[21:04 周期与工作树复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-2104-cst-fleet-ops-权威周期与配置仓状态重核)。

**2026-12-06 20:59 CST：**MBP 经严格 SSH 在权威 M4 `unit-mac-03` 刷新维护账与网络服务即时读数：维护账仍 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，inventory/snapshot 有效；A/B CoreDNS 地址/UDP/TCP 与 B HTTPS/TLS/liveness/readiness 本次 3/3 endpoint PASS。该样本没有进入正式周期/告警，也没有做 WAN、节点停机或回切演练；不代表物理容错或 HA 已验收。详见[20:59 M4 网络即时复测](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-2059-cst-m4-运维账与网络中枢即时复测)。

**2026-12-06 20:56 CST：**MBP 只读运行工作区的部署漂移审计候选：`agora` 与 `knowledge/kairon` 相对本机缓存的 `origin/main` 为 pointer drift，`cockpit` 有两处 dirty 文件且 HEAD 也不同；`agora` 哨兵文件字节不一致。该工具不 fetch，因此不能证明与远端最新主线的差异；仅比较三处代码仓哨兵，不代表全舰队配置审计。候选尚未提交/验收，未分发或改源仓。后续须由各仓 owner 先核对缓存上游和在途改动，再决定对齐方式。详见[20:56 部署副本漂移审计](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-2056-cst-部署副本漂移只读审计)。

**2026-12-06 20:51 CST：**在 M4 权威 Fleet Ops 上用 Python 3.13 手动运行现有 `service_health.py`，未指定 `--output`，只输出终端：A/B CoreDNS address/UDP/TCP 均 PASS；B 运维 HTTPS address/TLS/liveness/readiness 均 PASS（3/3 endpoint）。这只是即时可达与服务健康，未写周期状态、历史回执或告警，也未模拟 WAN/节点故障切换；网络中枢尚未进入正式周期监控。详见[20:51 网络即时复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-2051-cst-网络即时健康复核)。

**2026-12-06 20:46 CST：**在权威 M4 `unit-mac-03` 通过既有严格 SSH 重新运行 Fleet Ops `maintenance_check.py --json`。37 个登记对象：`PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory `OK`、snapshot `FRESH`。JSON 显示 13 项 `management_access=BLOCKED`、1 项 `aly` 更新 `BLOCKED`；其中 11 项管理受阻设备采样仍 `UP`，因此 BLOCKED 是验收/权限状态，不是掉线结论。快照 `DOWN` 为 `compute-i9-01`（active）、`embp2014` 与 `bwg2`（optional）；`y7000p` skipped，不能当作 DOWN。身份 20/37 PASS、网络性能 0/37 PASS。该命令只读，不写正式周期、维护回执或告警；下一步先处理 active i9 的在线/身份与双路径验收，再补有实测的管理访问回执，不能为了消除 BLOCKED 改写状态。详见[20:46 维护账复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-2046-cst-权威维护账与网络容错缺口复核)。

**2026-12-06 20:38 CST：**Tailnet 官方 API 再读后，`unit-mac-04` 已从上一份短时 offline 状态恢复为 connected；MBP 严格 HostKey SSH 实测通过 Tailnet `100.106.3.109`。离线清单现为 `unit-node-04` 与 `夏明星的MacBook Pro (2)`。128G Studio Model UUID 卷已挂载；现役系统 oMLX LaunchDaemon 与 `/health` 正常，但原生 catalog 仍是两个内置模型、`loaded_count=0`。oMLX 随附 Python 可只读打开外盘模型配置和权重样本，尚未证明现役服务外盘发现或推理。已暂存的 GUI 安装器会因 8000 已占用拒绝，勿运行/覆盖；下一步需独立回环 canary。见[20:38 在线复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-2038-cst-tailnet-与-128g-studio-在线复核)。

**2026-12-06 20:29 CST：**通过 MBP 既有只读 OAuth 客户端刷新 Tailscale 官方视图：九类 API 均 HTTP 200，Policy ETag 与 19:51 快照相同；27 台设备全部授权、25 台 connected，`unit-node-04` 与 `夏明星的MacBook Pro (2)` 未连接控制面。当前自定义人员组 0、25 条 Grants、10 个 tagOwner（全部 `autogroup:admin`），Services 为 0；MagicDNS 与 `remote.svc.unit.internal` Split DNS 保持配置。OAuth scope 不能读用户/Owner 名册，也没有 Apps Connector 专用读取视图，故对应状态记为不可判。没有写策略、创建组、服务或标签。详见[20:29 Tailnet API 快照](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-2029-cst-tailnet-官方-api-只读刷新)。

**2026-12-06 20:24 CST：**在 MBP 本机用 Tailscale CLI 只读取数：本机 Backend Running/Online，Serve 本地配置为空；system LaunchDaemon 配为 RunAtLoad/KeepAlive。network map 有 24 条 peer 记录（含 localhost），其中 22 online、2 offline（`unit-node-04` 与 `夏明星的MacBook Pro (2)`）。此 CLI 不是全局 roster/policy/API 读取，且 Serve 状态只属于 MBP；不能据此判断全 Tailnet 没有 Services/Apps/Grants。管理台浏览器通道仍不可用，未改设备或策略。另发现 MBP Tailscale daemon 配有 `127.0.0.1:7890` 代理依赖，后续需单独核验无 GUI 冷启动时代理与 Tailnet 的恢复顺序。详见[MBP 本地 Tailscale CLI 只读现状](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-2024-cst-mbp-本地-tailscale-cli-只读现状)。

**2026-12-06 19:24 CST：**通过 MBP 严格 SSH 复核 128G Studio：当前 console owner 为 `root`（loginwindow），Model UUID 对应卷挂载在 `/Volumes/Model`，oMLX 进程存在且 `/health` 为 `healthy`；当前 `~/.omlx/settings.json` 的 `model.model_dirs` 仍只有内置路径。仓内 `ops/studio/install-backend.py` 支持 `--extra-model-dir`，但安装的是用户级 LaunchAgent；现场现役 oMLX 是系统 LaunchDaemon，不能直接使用该入口覆盖或重启现役服务。建议后续以独立端口/用户级 canary 验证外盘目录权限、模型发现和真实推理，再决定迁移；本轮只读未改服务或卷。详见[19:24 Model 盘与 oMLX 现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1924-cst-model-盘与-omlx-配置路径复核)。

**2026-12-06 19:22 CST：**从 MBP 经严格 SSH 在权威 M4 重新执行 Fleet Ops 只读端点探测：A/B CoreDNS 地址、UDP/TCP，以及 B HTTPS/TLS/liveness/readiness 全部 PASS；维护账仍 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、`inventory=OK snapshot=FRESH`。这次样本与蓝图中较早的 B `DEGRADED` 样本不同，按时间保留两次读数；即时探测不写入生产周期状态或告警，不能代表持续监控、自动恢复或网络切换已完成。详见[19:22 网络中枢即时复测](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1922-cst-网络中枢即时复测与状态变化)。

**2026-12-06 19:20 CST：**重新核对网络健康周期候选：Fleet Ops 远端主线已更新到 `7b77dcc`，候选仍基于 `2abfed6`（落后 68 个提交）；候选包含 cycle hook 和 `network_service_monitor.py`，但此前审查要求补告警去重/恢复、观察器异常、端点退役及私有快照覆盖。当前不新增或运行测试，因此不移植、不部署、不重启现役 M4 周期；手动健康 PASS 仍不等于持续监控。候选需由 Fleet Ops owner 在新主线重放、补齐隔离覆盖并复审后，才进入维护窗。详见[网络健康接线候选复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1920-cst-网络健康周期候选的基线与准入复核)。

**2026-12-06 19:16 CST：**从 MBP 经严格 SSH 在 M4 手动复测：维护摘要 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`；A/B CoreDNS UDP/TCP 与 B HTTPS/TLS/readiness 全 PASS，但网络探针尚未进入正式周期，不能据此认定持续监控或容错完成。MBP Tailnet 24 peer 中 23 在线、1 离线；离线 `home-mac-02` 对应 `embp2014` 且权威清单标注 `expected_offline=true`，不计为意外故障。MBP 的 Fleet Ops checkout 落后远端 68 提交且多处脏改，本轮未修改该仓。详见[19:16 运维与 Tailnet 交叉核对](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1916-cst-mbp-m4-运维摘要与-tailnet-离线节点交叉核对)。

**2026-12-06 19:13 CST：**补齐断网情形下的入口顺序、恢复验收门和 Tailscale Services/App Connector 采用边界。目标顺序是独立物理上游→Tailnet 稳定身份入口→CoreDNS/受控 TCP Service→权威运维台账；各层都需真实故障演练。当前 A/B 共用 `.77.1`，没有独立 WAN 备路；Tailnet Services/Apps 仍未创建。本轮只更新设计与准入，未改网络、ACL、账号、服务或盘。详见[断网恢复与 Tailscale 服务能力边界](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1913-cst-断网恢复顺序与-tailscale-服务能力边界)。

**2026-12-06 19:08 CST：**128G Studio 的 Model 外置 APFS 卷仍以登记 UUID 挂载；原生 oMLX 配置仍只指向内置模型目录，health 为 healthy，但没有证明外盘模型发现或真实推理。物理迁盘已完成，原生 oMLX 迁根仍需本机 TCC 授权、单模型验证、回滚及冷启动验收；未改服务或磁盘。详见[Model 盘与原生 oMLX 再核对](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1908-cst-128g-studio-model-盘与原生-omlx-再核对)。

**2026-12-06 19:06 CST：**M4 运维账即时刷新仍为 `PASS=0 / PENDING=23 / BLOCKED=14`、inventory/snapshot 正常；A/B CoreDNS 与 B HTTPS/TLS/readiness 当前 3 个登记端点均 PASS。A/B 只剩一条有载波的物理口且默认路由都经 `192.168.77.1`，备用口无 carrier、Wi‑Fi DOWN；所以当前健康不等于物理网络容错。详见[网络中枢与正式运维账即时复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1906-cst-网络中枢与正式运维账即时复核)。

**2026-12-06 19:05 CST：**将“配置中心”定为联邦式配置控制面：只统一配置来源引用、责任人、漂移/新鲜度、审批与恢复回执；机器/服务仍由 Fleet Ops 登记，任务仍由 OMO Broker/Ledger 管理，配置正文仍归平台源仓，秘密不进入中心，执行能力先关闭。路线按事实/恢复底图→只读目录→账号组与恢复→单目标变更回执→Tailscale TCP Service 试点→存储/记忆/Model 恢复→全舰队推广。Tailnet Services 不承载 UDP DNS；Apps Connector 需真实 SaaS 路由需求；Tailnet 不算独立 WAN。当前无自定义人员组、Apps 或 Services；128G Studio 的 Model 盘已物理挂载但原生 oMLX 仍未切到外盘。详见[全体系配置控制面决策与实施路线](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1905-cst-全体系配置控制面决策与实施路线)。

**2026-12-06 19:05 CST：**通过已登录的 Tailscale 管理台只读核对：0 个自定义人员组、10 种 tag、25 条 Grants；Apps/Services 当前均无资源。MagicDNS 与 `remote.svc.unit.internal` Split DNS 已配置，两台解析器分别为 A/B；Global DNS Override 关闭，HTTPS certificates 开启。现有规则含 `autogroup:admin` 全端口全设备访问，暂不改 ACL；后续先补完整策略/设备映射、访问允许拒绝矩阵和回滚，再做人员组最小权限收敛。详见[Tailscale 管理台策略与资源面复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1905-cst-tailscale-管理台策略与资源面只读复核)。

**2026-12-06 18:45 CST：**MBP 经严格 SSH 复核 A 的只读 Tailnet observer timer active、最近执行成功；快照 `ok` 且新鲜（18:45:10–19:15:10 CST）：27 devices、25 grants、1 split-DNS、0 Services、0 App Connector。observer 仅存摘要计数/哈希，不含完整 groups/tagOwners/grants、设备授权关系或 Apps 域名清单；不据此修改策略。详见[只读 observer 新鲜度复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1845-cst-tailscale-只读-observer-新鲜度复核)。



**2026-12-06 18:43 CST：**当前 MBP Tailnet 在线、24 peers，但本机没有 Serve 配置。A/B 均为 Tailscale 1.104.7，分别带 `tag:ops` / `tag:net`，两端都没有 Service 广告或 Serve 配置；它们具备 Services 的客户端版本/tag 基础条件，但全局 service definition、Grants 与审批策略未核。Apps Connector 需要 Linux、IP forwarding 和明确域名清单；Services 是 TCP 入口，不能替代 CoreDNS UDP 53。详见[Tailscale 试点准入现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1843-cst-tailscale-servicesapp-connector-试点准入现读)。



**2026-12-06 18:40 CST：**MBP 以严格 SSH 复核 A/B 与 128G Studio：A/B 的 Tailscale、CoreDNS active，但两台都只经 `enp171s0 → 192.168.77.1` 出口，`enp170s0` 无载波、Wi‑Fi DOWN；A 通用 Nginx inactive，B active。128G Studio Model UUID 仍挂载，oMLX 模型目录仍在内置盘，`tmutil` 没有 destination。当前可连不等于冗余验收；外盘在线不等于 oMLX 已迁移。详见[网络与 Studio 现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1840-cst-mbp-对网络中枢与-128g-studio-的严格-ssh-现读)。



**2026-12-06 18:45 CST：**把全局配置中心方案推进为首批配置域接入映射与执行契约：明确资产/端点、端口语义、OMO 任务、Linux、macOS、平台设备、账号秘密、网络和存储各自权威来源；中心第一期只存引用、责任、摘要、观测状态、备份/恢复和变更回执，不复制配置内容、机器台账、秘密或任务状态。定义 MATCH/DRIFT/UNREADABLE/STALE 等不可折叠状态，以及单目标 check→授权 apply→独立验证→回执/回滚流程。此为设计接入契约；没有建服务、schema、适配器或生产分发。详见[配置中心首批域映射](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1845-cst-配置中心首批配置域映射与准入契约)。



**2026-12-06 18:23 CST：**128G Studio Model UUID 仍挂载。oMLX `/health` 为 200，但认证目录现读为 2 个模型路径、均来自内置盘，外置路径数为 0；当前 `model.model_dirs` 也指向内置盘。因此 Model 盘已物理迁移，不代表原生 oMLX 已用外盘。Time Machine 仍无 destination，本次未配置或启动备份。详见[Model 与原生 oMLX 目录复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1823-cst-128g-studio-model-卷与原生-omlx-认证目录复核)。



**2026-12-06 18:19 CST：**MBP 本地 i9 Wi-Fi 输入文件权限为 `0600`，3 组 profile 字段完整；未读取或记录任何凭据值。资料尚未下发，i9 `wlo1` 的最近只读读数仍为 DOWN，因此不能视为备用链路已启用。热点实际可用及独立上游需维护窗口按有界回滚流程验证，列入 USER-ACTIONS P2。详见[i9 Wi-Fi 备用资料记录](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1819-cst-i9-wi-fi-备用资料状态补记)。



**2026-12-06 18:13 CST：**经 M4 的既有严格 SSH 信任路径只读复核 i9：有线 `enp3s0` 当前为 `.77.215` 且默认路由 `.77.1`，Tailnet `100.99.19.109` Online；无线 `wlo1` DOWN。机器锚点里旧 LAN 地址已订正为实测 `.215`，`.239` 确认属于 X99。i9 尚无已验证的物理备用网络；没有改远端网络配置。详见[i9 主备网络地址复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1813-cst-i9-主备网络地址与机器锚点复核)。



**2026-12-06 18:04 CST：**将网络兜底原则与当前缺口写入总蓝图：LAN/Tailscale 共用站点上游不算独立冗余；无线/USB 备用链路必须以真实断主链路、恢复、重启与回切验收；A/B DNS 健康不等于后端 HA。复核确认备份脚本为追加模式，保留旧副本；`--ignore-existing` 和本地新鲜度检查不能发现同名损坏归档或证明可恢复。`docs/RECOVERY.md` 的镜像措辞已订正。账号分组和 Model 移交仍按现有逐机矩阵与维护窗待办推进，本轮未改机器权限、网络或数据。详见[网络/备份兜底记录](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1804-cst-网络兜底备份与中枢推进记录)。



**2026-12-06 18:00 CST：**M4 权威 Fleet Ops 只读复测：A/B CoreDNS 地址、UDP、TCP 与 B HTTPS/TLS/liveness/readiness 全 PASS；维护账 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，inventory/snapshot 为 `OK/FRESH`。这是手动样本，没有写周期状态、告警或验收回执，也没有测试 WAN 或后端故障切换。详见[网络中枢复测](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1800-cst-网络中枢与运维总账即时复测)。



**2026-12-06 17:58 CST：**复核 128G Studio：Model APFS 卷按 UUID 正常挂载，2.0 TB、已用约 982 GB；外盘 MLX 8082/8083 与 oMLX/LiteLLM 正确 liveness/readiness 路由均 HTTP 200。第一次对 LiteLLM 请求 `/health` 超时，改为服务契约路由后正常，判为探测路径不匹配而非故障。TimeMachine 卷已挂载但 `tmutil` 仍无 destination；未配置备份或修改模型/服务。原生 oMLX 外盘模型使用、真实推理和冷启动仍需分别验收。详见[Model 与备份即时复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1758-cst-128g-studio-model-与-time-machine-即时复核)。



**2026-12-06 17:54 CST：**将已核实的跨平台账号现状归并为一张实施矩阵：PVE 四节点具名 `Sys.Audit` 只读样例已验；A/Linux `ops` 全 sudo、A 的免密全 sudo、macOS admin、Bot root/ops 差异、NAS 本地/Web/SMB 分权，以及 Tailnet 完整策略关系缺口都标注了证据时间和准入步骤。没有改任何生产账号或组。详见[身份实施矩阵](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1754-cst-跨平台身份实施矩阵)及 USER-ACTIONS P1。



**2026-12-06 17:51 CST：**从 MBP 经 `unit-mac-03` 权威观测端即时运行现有只读 `service_health.py`，A、B CoreDNS 地址/UDP/TCP 及 B HTTPS/TLS/证书有效期/Nginx liveness/readiness 共 3 个登记端点全部 PASS。`maintenance_check.py --summary` 仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。本次结果只输出到会话，没有写入持久监控快照、周期告警或维护回执；它不证明故障切换，也不改变 17:47 的生产接线审查阻塞。详见[即时网络健康复测](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1751-cst-m4-网络中枢即时只读复测)。



**2026-12-06 17:47 CST：**网络健康周期候选已独立审查：review 为 `BLOCK / REQUEST_CHANGES`。审查发现新增 `tools/network_service_monitor.py` 原为 untracked，若只带 cycle 修改会漏掉依赖文件；现已在临时候选分支暂存该文件，使完整差异可审。另缺少告警保留/恢复、观察器故障、退役端点与私有快照行为的隔离覆盖。按当前会话约束不新增/运行测试，因此不部署、不安装或重启 M4 cycle。详见蓝图 17:47 复核记录和 USER-ACTIONS P1。



**2026-12-06 17:37 CST：**复查 Fleet Ops 网络健康接线：M4 当前权威工作树 `main` 为 `2abfed6`，只有 `docs/RUNBOOK-machine-maintenance.md` 有在途改动；既有网络健康 worktree `codex/network-health-cycle-integration` 为 `58eb1d1`，目前仅含此前 inventory 修订。现役 `tools/cycle.sh` 未运行 `service_health.py`；该探针即使端点 degraded 也返回 0，不能直接套现有 `step` 记录为健康。已把接入候选交给独立 worktree 评估，未触碰生产周期、未安装或重启 launchd。详见[健康周期接线复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1737-cst-fleet-ops-网络健康周期接线语义复核)。



**2026-12-06 17:32 CST：**收紧 MBP 巡检/派工的凭据处理：`um870_monitor.sh` 读取 worker 指标、`daily_jobs.sh` 派发任务时，认证头改由标准输入交给 curl，不再进入 curl 参数列表；UM870 恢复演练标记缺失时不再自动写入历史日期，改报 `restore-drill-marker-missing`。这是代码级修正；本轮未运行测试或生产巡检，尚需按 TODO 做离线检查与受控实跑。详见[网络与备份兜底蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md)。



**2026-12-06 17:10 CST：**继续复查 NAS 配置备份权限：`/volume1/@home/xiamingxing/backup-mbp/conf-backups` 全部对象均属 `xiamingxing`、无符号链接；文件名筛查出 157 个凭据/令牌类候选，但未读取内容。为隔离整个约 35G 专用备份树，仅将根目录从 `777` 收至 `700`，没有递归改写内部约 11 万个对象的权限。所有者仍可列举原有 111,650 个对象；28 私钥 `600`、28 公钥 `644` 均保持；NAS SSH/Samba 仍 active。权限前后回执保存在 MBP `~/.local/state/work-agent/closeouts/20261206-nas-ssh-key-permissions/`。详见[NAS 备份目录访问收口](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1710-cst-nas-配置备份树访问面收口)。



**2026-12-06 17:08 CST：**从 MBP 以严格主机密钥校验抽查，A/B 网络中枢（明确 Tailnet IP + HostKeyAlias）、`unit-mac-01..04`、`unit-nas-01` 共 7 个目标 SSH 均通过；NAS SSH/Samba 服务仍 active。i9、UM870 本轮没有可直接验证的受信 alias/key 路径，标记 `UNVERIFIED`，不据此判离线。此为当下管理入口样本，不是断网/重启/故障切换验收。详见[网络入口现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1708-cst-mbp-到关键管理中枢与存储的严格-ssh-可达样本)。



**2026-12-06 17:05 CST：**NAS `unit-nas-01` 配置备份树内的 28 个私钥副本原为 `777`，所在 14 个 SSH 目录也为 `777`。本轮仅对这 14 个 SSH 目录设为 `700`、私钥设为 `600`、公钥设为 `644`；复核 56/56 文件与 14/14 目录符合目标，NAS SSH/Samba 仍 active。改动前权限名册与改后回执仅保存在 MBP `~/.local/state/work-agent/closeouts/20261206-nas-ssh-key-permissions/`。未读取密钥内容、未删除或轮换密钥。范围限定在 SSH 子目录；其他配置备份/令牌文件仍需单独盘点和分批收敛，NAS 备份作业及恢复链也未验收。详见[NAS 权限收敛记录](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1705-cst-nas-ssh-密钥备份权限收敛)。



**2026-12-06 16:52 CST：**单位 A 的 Tailnet observer 新鲜快照为 27 台设备（27 已授权、26 已连接）、25 grants、0 ACL 条目、0 Services、1 条 split-DNS，策略摘要 unchanged。observer 只保存数量和摘要，不含完整 groups/tagOwners/grants 与设备标签引用关系；Chrome 管理台控制入口当前不可用。i9 `unit-node-04` 虽登记为 compute，现有 `tag:worker` 的权限影响尚不能判定，因此未改标签或策略。待恢复策略只读入口后做全量影响核对。详见[Tailnet 标签变更边界](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1652-cst-tailnet-observer-新鲜快照与标签变更边界)。



**2026-12-06 15:46 CST：**单位四台 Mac 的 `xiamingxing` 均属 `admin`，均可用交互认证后执行全量 sudo `(ALL) ALL`；免密权限目前仅限三条精确 `powermetrics` 命令。只读复核未改账号/权限。详见[账号实权复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1546-cst-单位四台-mac-管理员与-sudo-实权复核)。



**2026-12-06 15:42 CST：**从 MBP 严格 SSH 到单位 `unit-mac-01..04` 全部成功，四台均观察到 `tailscaled` 进程；01–03 console 属于 `xiamingxing`，04 为 loginwindow 的 root console。该现读不证明 Tailnet 后端 Online 或重启恢复，需逐台维护窗验收。详见[四台 Mac 现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1542-cst-单位四台-mac-ssh-与控制台状态现读)。



**2026-12-06 15:40 CST：**MBP 的 `unit-mac-04` SSH 别名已通过真实 MagicDNS SSH 验证，固定 HostKeyAlias 和严格校验保留；128G Studio 的 Model APFS 卷仍挂载，外盘 8082 健康 HTTP 200。Time Machine 仍无目标；Fleet Ops SSOT 中旧 Tailnet IP 需 owner 整合工作树后修正。详见[现场复验](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1540-cst-unit-mac-04-magicdns-ssh-与-model-盘只读复验)。



**2026-12-06 15:33 CST：**进一步收敛 HawkUI 令牌落盘：确认 Fleet Ops 的 Git HEAD 跟踪 `hawkui/config.json` 且含有令牌字段；活动配置已从仓库移至 `~/.config/fleet-ops/hawkui-runtime.json`（目录 `0700`、文件 `0600`），仓库内路径为相对软链。重启后的 `/api/overview` 仍为 HTTP 200，远程执行仍关闭。旧活动令牌已经轮换失效，但其历史版本仍在 Git 历史；协同仓库 owner 评估历史清理与协作者更新方案，不直接改写共享历史。



**2026-12-06 15:30 CST：**处理 HawkUI 控制令牌曾进入终端输出的问题：在 MBP 上先以 `0600` 留存旧配置备份，换发新随机令牌并将现行 `hawkui/config.json` 收紧为 `0600`；`exec.enabled=false` 保持关闭。重启 `com.local.hawkui-fleet` 后只读 `/api/overview` 返回 200、collector 为 `unit-mac-03`。没有打印新旧令牌；因执行开关关闭，未启用远程执行做令牌授权试验。另确认网络中心的 `service_health.py` 仍未接入唯一正式周期，Fleet Ops MBP checkout 落后远端 65 提交且脏改较多，不能直接同步/覆盖；该项仍按 USER-ACTIONS 由仓库 owner 整合工作树后推进。



**2026-12-06 15:14 CST：**NAS `syncbackup_serv` 当前 active/running（PID 17025、Result=success、NRestarts=0），但 systemd disabled；PVE、fleet-state、models-archive 三个目标目录现读为空且归 root 所有。配置备份顶层 mtime 仍为 11 月 9 日。daemon 在线不代表有近期备份或可还原；本轮未读密钥、未写备份或改权限。详见[NAS 备份 daemon 与目标现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1514-cst-nas-备份-daemon-与-目标目录现读)。



**2026-12-06 15:12 CST：**M4 手动复测 A/B DNS UDP/TCP 与 B HTTPS/TLS/liveness/readiness，3/3 endpoint PASS；维护账仍 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`。该探针没有接入周期、告警或历史回执，因此这是实时单次通过，不代表持续监控或故障切换已验收。详见[网络健康手动复测](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1512-cst-m4-网络中枢手动健康与维护账复测)。



**2026-12-06 15:08 CST：**128G Studio 原生 oMLX 的现役启动脚本强制模型根位于内置盘固定路径，且要求与 home 同一设备；直接将 `model_dir` 改到 Model 外置卷会导致服务启动预检拒绝。oMLX 与使用外盘的 LMStudio/MLX/LiteLLM 是不同链路，不能混为一谈。切换原生模型根前需设计卷离线、挂载和服务身份权限处理及回滚。未改配置或服务。详见[oMLX 外置模型根约束](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1508-cst-128g-studio-原生-omlx-外置模型根启动约束)。



**2026-12-06 15:06 CST：**核对正式 Fleet Ops 工作树：MBP 本地 `main`（`2a9011e`）落后 `origin/main` 65 个提交，且有跨配置、生成物、HawkUI、周期采集和测试的多处在途改动；权威 M4 为 `1e67d34`、与远端一致，仅 runbook 脏改。M4 生产 `cycle.sh`/`collect.py` 尚未接入 `service_health.py`。因此周期健康接线应等工作树由 owner 安全整合后再做，本轮未同步、回滚或覆盖任何改动。详见[Fleet Ops 工作树边界](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1506-cst-fleet-ops-正式工作树整合边界复核)。



**2026-12-06 15:04 CST：**128G Studio 当前可经 Tailnet SSH 管理，Model PCIe/APFS 卷 UUID 仍挂载，2.0 TB、已用约 915 GiB；oMLX `/health` 返回 healthy。健康响应没有给出模型路径或加载数量，当前证据仍不足以证明原生 oMLX 已使用外盘或完成真实推理。未加载模型或修改配置。详见[Model 卷和 oMLX 现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1504-cst-128g-studio-model-卷与-omlx-健康现读)。



**2026-12-06 15:02 CST：**A/B 网络中枢账号只读复核：两机 `ops` 都是 UID 1000 且在 sudo 组；A 明确为 `(ALL) NOPASSWD: ALL`，SSH 禁密码认证但允许公钥 root（`prohibit-password`）。B 的非交互 sudo 检查要求交互认证，实际 sudoers 范围及 sshd 有效策略未判。未读取凭据或改权限。已把独立恢复入口、自动化消费者和最小权限收敛列为 P1 TODO；不在未验收 break-glass 前锁紧 A。详见[账号权限复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1502-cst-a-b-网络中枢-ops-账号只读权限复核)。



**2026-12-06 14:54 CST：**继续分层 B→A：两端互相 ARP `REACHABLE`，路由同走 `enp171s0`；B 到 A 的 TCP/22、/18080 可连，/9443 超时。A `/9443` 正监听，A 已读入站过滤未见该端口丢弃；B 出站防火墙需交互 sudo，交换机/路由 ACL 尚未排除。结论只到端口级超时，不能归因 Nginx ACL。详见[14:54 端口级连通性](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1454-cst-b-a-9443-端口级连通性定位)。



**2026-12-06 14:51 CST：**M4 手动运行网络中心健康探针，A/B CoreDNS UDP/TCP 与 B HTTPS/TLS/readiness 共 3/3 PASS；源码复核确认该探针尚未接入 M4 五分钟 cycle。M4 对 A standby 用精确 leaf 指纹 pin 做标准 TLS 验证，`/healthz` HTTP 200；B 到 A 的 TCP 请求超时（HTTP 000），属于未定位的路由/防火墙路径问题。未改配置。详见[14:51 网络健康与 A/B 探测差异](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1451-cst-m4-网络中枢健康复测与-a-b-探测差异)。



**2026-12-06 14:42 CST：**MBP 经 Tailnet 发现 `unit-mac-04` 当前为 `100.106.3.109`；旧 SSH alias 指向 `.85.45` 并超时。使用新地址和原固定 HostKey 已成功只读连接。128G Studio 的 Model 卷仍挂载、占用 915 GiB；oMLX health healthy、13 模型/1 loaded，LiteLLM readiness 200；Time Machine 仍无目标。未发起推理，故还不能确认 loaded 权重来自外盘。详见[14:42 Studio 现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1442-cst-128g-studio-tailnet-名址与-model-现读)。



**2026-12-06 14:41 CST：**已从 M4 的现役受信目录核实 PEM 指纹只匹配 B 的 `ops.remote.svc.unit.internal` 自签证书，不匹配 A 的 `ops-standby.remote.svc.unit.internal` 自签证书；A 仍无标准 TLS 健康验收，尚不能加入自动接管。MBP 当前使用的 128G Studio SSH alias 连接超时，因它可能指向旧 Tailnet 地址，只记 endpoint timeout，不判 Studio 离线。未改远端服务或证书。详见[14:41 TLS 信任核验](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1441-cst-a-standby-tls-信任材料交叉核验)。



**2026-12-06 14:35 CST：**A 主 `nginx.service` 为 masked，但 9443 由独立、enabled/running 的 `work-agent-lan-standby-https.service` 提供；仅监听 LAN `.31`，只允许 M4 `.203` 与 MBP `.2`。从 M4 对 A 的 `/healthz`、`/readyz`、`/ops/summary` 均 HTTP 200；标准 TLS 验证失败（自签证书，verify 18），`-k` 仅证明应用响应。B `.237` 不在允许列表，从 B 发起请求超时，原因未定位。因此 A 是可响应的 LAN standby 路径，尚未证明 B 可探测、证书受信或可接管生产服务。已细化服务入口 TODO；未修改服务、ACL 或证书。详见[14:35 A standby 路径](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1435-cst-a-lan-standby-https-服务路径复核)。



**2026-12-06 14:31 CST：**从 MBP 经 IP 主机密钥严格 SSH 复测 A/B：两台 tailscaled active、默认路由都走 `192.168.77.1` 的 `enp171s0`；备用 `enp170s0` 无 carrier，Wi‑Fi `wlo1` down。Tailnet 目前仍依赖同一有线故障域，物理 WAN 冗余未完成。A nginx inactive、B active，A 的备用入口设计关系待核，本轮不据此判故障。已更新现场网络兜底 TODO；未改接口/路由/服务。详见[14:31 网络中枢复测](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1431-cst-ab-网络中枢物理上联复测)。



**2026-12-06 14:27 CST：**进一步验证 NAS 权限边界：`getfacl` 显示备份树没有扩展 ACL，POSIX `other::rwx` 对所有本地身份生效；Samba `personal_folder` 以 `%H` 映射 home 且只允许 `@ughomeusers`，当前该组和 `admin` 组唯一普通成员均为 `xiamingxing`。因此暂未证实其他 SMB 用户可访问，但 NAS 本地服务/OS 身份仍受 `777` 影响；容器挂载与 UGOS Web ACL 未核验。已修订 TODO，保留备份，不改权限。详见[NAS 权限边界复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1427-cst-nas-私钥备份共享授权边界复核)。



**2026-12-06 14:25 CST：**NAS 存储复核发现配置备份约 35G、最新文件停在 11 月 9 日；其中 56 个 `id_ed25519*` 私钥副本的 POSIX 权限为 `777`，上级目录也为 `777`。未读取密钥内容，UGOS/SMB ACL 的实际叠加范围仍待查。`syncbackup_serv` 当前运行但 systemd disabled，三个 PVE/舰队状态/模型备份目标目录均为 0 文件。已将密钥轮换、共享 ACL 核验、备份新鲜度及恢复演练记为高优先级 TODO；保留现有备份，不要直接删除或批量改权限。详见[NAS 备份与密钥权限复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1425-cst-nas-备份存量私钥副本权限与运行状态)。



**2026-12-06 14:21 CST：**网络中枢摘要读取客户端现读发现协议漂移：B 的标准受信 HTTPS `/ops/summary` 返回 200、`stale=false`、样本年龄约 112 秒，但返回 `source=unit-mac-03`，而本地 `fleet_ops_summary.py` 仍硬编码要求 `control-01`，于是报 `primary-malformed` 且不会尝试 M6 SSH 回退；单独 M6 回退当前报 `m6-stale`。这是客户端 schema 与回退新鲜度缺口，不是 B 服务宕机证据。待 Fleet Ops owner 整合 MBP/M4 两份在途 checkout 后统一契约并分别验证主备与恢复切回。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1421-cst-摘要主备读取客户端契约复核)。



**2026-12-06 12:56 CST：**网络健康进正式周期的接线尚未安全实施：M4 Fleet Ops 为 `58eb1d1`、ahead 4，runbook 有未提交改动；MBP checkout 为 `2a9011e`、behind 51，且 `cycle.sh`、`collect.py`、`schedule.toml` 等多项文件有未提交变更。先由 owner 整合现有工作树，再把网络健康接入唯一周期；不在任一脏 checkout 直接落代码。详见[周期集成边界](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1256-cst-正式运维周期集成的仓库一致性边界)。



**2026-12-06 12:52 CST：**运维中枢实时刷新仍为 `PASS=0 / PENDING=23 / BLOCKED=14`，inventory 和 snapshot 正常；5 条调度声明一致。A/B DNS 与 B HTTPS/TLS/readiness 当前实时检查 PASS，但 `service_health.py` 未接入正式周期；现有周期覆盖的单位 worker/PBS 端点不等于全网服务持续监控。详见[运维周期与实时健康复验](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1252-cst-运维中枢当前周期与实时网络健康复验)。



**2026-12-06 12:51 CST：**单位四台 Mac 本地账号只读普查：01/02/04 的 `xiamingxing` 都在本机 admin 组；03 另有可交互账号 `admin`（也在 admin 组）和禁用登录 shell 的 `yuanchenggongxiang`，`xiamingxing` 同时属于 admin 与 SSH access 组。先确认 03 账号所有者和服务依赖，再做最小权限调整；未改账号。详见[四台 Mac 账号普查](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1251-cst-单位四台-mac-本地登录账号只读普查)。



**2026-12-06 12:49 CST：**A/B 的 DNS UDP/TCP 查询均正常，但 `ops.remote.svc.unit.internal` 四次查询都指向 B (`100.127.82.84`)。解析器有冗余，服务后端没有切换；B 故障时 A 仍会答出 B 地址。详见[DNS 回答复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1249-cst-ab-dns-回答一致性复核)。



**2026-12-06 12:48 CST：**NAS 外接 USB ext4 卷 UUID 已读为 `a2f2d57b-97b0-465a-83df-529620260cd3`，当前 rw 挂载；桥接器型号为 RTL9201，NAS 未安装 SMART 工具，盘的用途和介质健康仍未判定。128G Studio 的 `tmutil destinationinfo` 显示尚无备份目标。X99 `192.168.77.239` 经 B 可见 SSH/8006 端口，但当前 MBP SSH 身份被拒；不等于节点离线。详见[NAS 与 X99 复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1248-cst-nas-卷身份-timemachine-目标与-x99-管理链路复核)。



**2026-12-06 12:46 CST：**只读抽查 A/B/04 账号：两台 Linux 均由 `ops`（UID 1000）加入本机 sudo 组；A 确认为全量 `NOPASSWD: ALL`，B 的实际 sudo 规则仍不可判。04 的 `xiamingxing` 是 macOS admin。统一角色组目前仍是规划模型；先补齐逐机身份、密钥、恢复入口和实际授权矩阵，再逐条收敛权限。详见[账号只读抽查](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1246-cst-ab04-本地账号组只读抽查)。



**2026-12-06 12:43 CST：**MBP 只读复核 A/B、NAS、i9 和 128G Studio 均可 SSH。A/B 目前只有 `enp171s0` 有线默认上游，`enp170s0` 无载波、Wi-Fi down；Tailscale ping 当前 37ms，但共享同一上游，尚无物理自动故障切换。NAS RAID5 `[4/4][UUUU]`，额外挂载的 12.7 TiB USB 盘角色未登记。128G Studio 的 Model 与 TimeMachine 卷均挂载；8082/8083 旧 MLX 服务、8000 headless oMLX 和 LiteLLM 4000 的正确健康路径均返回 HTTP 200。Model 盘已有活动推理服务使用，但原生 oMLX 模型发现/推理仍需分别验收。详见[本轮中枢和存储现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1243-cst-中枢链路-nas-与-128g-model-盘现读)。



**2026-12-06 12:39 CST：**账号分层复核补到 X99：Fleet Ops 当前仍将 `unit-node-03` 标为 `proposed` / `role_deployed=false`，旧资产备注记载 `audit@pve!monitor` 服务 token 曾通过 API，但不能证明该身份当前有效或具体 ACL。它与四台现役 PVE 已验收的 `xiamingxing-audit@pve` 不同，分别管理；X99 纳入现役维护前需重审 token consumer、最小权限、撤销与恢复路径。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1239-cst-x99-pve-服务身份边界复核)。



**2026-12-06 12:33 CST：**NAS 新读数发现一块约 12.7 TiB USB/ext4 卷以读写方式挂载于 `/mnt/@usb/sda`，当前仅用了约 2.1 MiB；Inventory 未登记它的 UUID/用途，旧核验中的三个备份目录为空，且无作业成功/恢复证据。暂不把它认定为备份盘、不写入也不格式化；需先确认物理盘身份与角色，再纳入 Fleet Ops 卷台账并做恢复验收。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1233-cst-nas-外接-usb-盘角色待核)。



**2026-12-06 12:31 CST：**运维中枢正式五分钟周期有独立单位端点采集；最新 capsule 时间 12:26:09，6 项（bot-01/02/03/04/06 worker、bot-05 PBS）均 `UP/VERIFIED`。A/B CoreDNS 与 B HTTPS/TLS 仍由单独 `service_health.py` 手动探测，本轮全 PASS，但未接入周期；维护账仍 `PASS=0 / PENDING=23 / BLOCKED=14`。M4 checkout ahead 4 且有 runbook 脏改，本轮未修改。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1231-cst-运维周期的单位端点就绪覆盖复核)。



**2026-12-06 12:26 CST：**云端 7 台可达 VPS 当前均只有单一 `eth0` 和一条默认路由；6 台 Tailscale 守护进程 inactive，`hk-vm` 守护进程 active 但 Tailnet online 未证实。`tencent-light-01` 没有可解析 SSH alias，本轮未判其状态。云主机单 NIC 的恢复依赖云控制台与跨供应商备份路径；需先恢复身份/控制台链路并演练，未改服务或路由。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1226-cst-云-vps-网络兜底现读)。



**云 VPS 账号只读补查（2026-12-06 12:26 CST）：**当前 SSH alias 以 root 登录。五台成功读取 sshd 配置的节点都允许公钥 root 登录；其中两台 Tencent Rocky Linux 仍允许密码认证，三台其他 VPS 禁用密码认证。香港节点本轮 SSH 超时、`aly` 的 sshd 配置未能读出，状态未知。先保留 root 恢复路径；待验证云控制台和具名管理员后再逐台收敛。详见上方[云端兜底现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1226-cst-云-vps-网络兜底现读)。



**2026-12-06 12:20 CST：**核心 PVE 与 i9 当前均没有已接通的主机侧备用上联：285h-01/03/04 的 `nic0` DOWN，285h-02 只见一张物理口，`vmbr1` 是虚拟桥；i9 `enp3s0` 承载默认路由、Wi‑Fi DOWN。Tailnet 在线不等于独立物理出口。先现场确认空闲网卡、交换机/VLAN 与不同故障域上游，再做有线切换演练；本轮无配置变更；`ethtool` 现读 A/B、285h-01、exec-host-01、unit-hv-03、i9 为 1Gb/s，unit-hv-04 仅 100Mb/s，建议现场优先查线缆/交换机协商。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1220-cst-pve-与-i9-主机物理备用网卡现读)。



**2026-12-06 12:19 CST：**M4 权威 Fleet Ops 手动复验 A/B CoreDNS 地址/UDP/TCP 与 B HTTPS、TLS、liveness、readiness 全 PASS。结果只输出到终端，`service_health.py` 尚未接入五分钟正式周期/鲜度告警；这是健康现读，不是持续监控验收。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1219-cst-m4-发起的网络中心端点复验)。



**2026-12-06 12:15 CST：**Tailnet 观察器在 235H A 上完成第三个连续自然周期：12:15:01 由 timer 触发，journal `TAILNET_OBSERVATION ok`、退出码 0，下一轮 12:30。M4 同时在 12:15:12 从独立主机采到 A=up；告警账有 12 月 4 日历史送达记录，但本轮未测试通知，M4 周期仍依赖用户会话和单位网络。此证明确实在定时运行；A 整机仍是 A 自身观察链的单点。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1215-cst-tailnet-观察器第三个自然周期)。



**2026-12-06 12:10 CST：**235H A/B 主口 `enp171s0` 在线且承载默认路由；备用口 `enp170s0` 均无载波，Wi‑Fi 均 DOWN。Tailnet 当前在线，但依赖同一现场上游，不能替代独立物理链路；路由器/主 WAN 故障下还没有已验收的主机侧自动接管。A 上的 Tailnet observer timer 是 Persistent 且 service 有失败重启，但它与被观察网络同在 A，外部告警送达未验；A 整机故障仍需独立观察者。需要现场接通独立上游后逐机演练，不盲配 bonding。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1210-cst-235h-网络中枢实时备用链路读数)。



**2026-12-06 12:08 CST：**MBP 的 NAS SSH 别名已恢复：Fleet Ops Include 被放在 `Host unit-mac-04` 之后导致生成别名未生效；现已备份配置并前移 Include，同时对 NAS 使用已固定 HostKey 的严格校验。`ssh unit-nas-01 hostname` 返回 `DH4300PLUS-F517`。128G Studio Model 卷在线，但 oMLX 仍只看到内置模型且没有模型加载，不能视为 Model 迁移已接入推理。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1208-cst-mbp-nas-ssh-别名恢复与-128g-model-状态复核)。



**2026-12-06 12:01 CST：**Tailnet 观察器完成下一次原生周期验收：12:00:03 触发、12:00:09 exit 0，日志 `TAILNET_OBSERVATION ok`；`latest.json` 为 `status=ok`、fresh_until 12:30 CST，目录 0700/文件 0600。第二个连续周期确认 28 台设备（26 connected）、25 grants、1 split-DNS；Tailscale Services=0、App Connector definitions/routes/selectors=0。观察器持续工作已由两次真实定时触发证明，但 Apps/Services 未配置、告警送达未验证；不能宣称 Tailscale 全面纳管完成。详见中枢蓝图 12:01 条目。



**2026-12-06 11:56 CST：**235H A 的 Tailnet 只读观察器已确认原生定时运行：timer enabled/active，11:45 service exit 0 且日志 `TAILNET_OBSERVATION ok`；受限状态目录的 `latest.json` 为 `status=ok`，fresh_until 12:15 CST，28 devices/25 grants/1 split-DNS route，Tailscale Services 0。服务以 systemd DynamicUser、加密 OAuth credential、状态目录 0700/文件 0600 运行。下一轮自然触发定于 12:00，仍待观测；Tailscale Services 尚未配置。同步手工 service_health 为 A/B DNS 和 B HTTPS 3/3 PASS，maintenance 账 `PASS=0/PENDING=23/BLOCKED=14`、schedule 5 项无 finding。详见中枢蓝图 11:56 条目。



**2026-12-06 11:51 CST：**云节点继续只读普查：`hk-vm` 虽有 `tailscaled` active 与 `tailscale0`，实际状态 `NeedsLogin`、无 Tailnet IP；`bj-aly`、`aly`、`bd-bj`、`bwg3` 当前未见活动 Tailscale 地址/接口。`aly` 的 firewalld public zone 暴露 SSH、Cockpit、443、8444；`bwg3` 暴露 SSH、80、443；两台 root SSH 均 key-only。尚不能做公网 SSH 的统一限源。详见中枢蓝图 11:51 条目。



**2026-12-06 11:49 CST：**云端网络兜底只读核查：`tencent-sv` 是 Rocky Linux，公网/云内网 `eth0` 仍承载默认路由，`tailscale` 不在 PATH/未安装；firewalld 的 public zone 对 `eth0` 开放 SSH 和 `8443/tcp`，sshd 允许 root key 登录、禁用密码。未改防火墙，因为尚无第二条 Tailnet 管理通路。`tencent-sh` 同样未发现 Tailscale，SSH 仅 root key 登录且密码认证关闭。结论：公网 SSH 面的收敛必须逐台先加入并验收 Tailnet/云控制台回退，再设带自动回滚的来源限制；不能把这两台当作已由 Tailnet 兜底。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1149-cst-云端管理链路回退核验)。



**2026-12-06 11:41 CST：**续查账号、存储与短暂断连：A `unit-ops-01` 的 `ops` 仍有全 sudo + NOPASSWD，B `unit-net-01` 的 `ops` 仍需交互 sudo；未改权。PVE `backup-hdd` 与 `backup-staging` 同落一文件系统，PBS 独立存储 active；NAS RAID5 `[4/4][UUUU]`、USB 13T 盘在线挂载。MBP unified log 未检出可归因的 Tailscale 事件，因此前次管理超时仍未知因。服务健康 3/3 与维护账不变，不能替代定时采集或恢复演练。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1141-cst-账号-存储与中断归因复核)。



**2026-12-06 11:38 CST：**此前 MBP 到单位节点的多目标超时已自行恢复；当前 `tailscale ping` 到 M4 与 B 均以对端 UDP endpoint 约 43ms 返回，严格 SSH 到 M4/04 成功。M4 正式 `service_health.py` 需要传入信任目录，本次用现役 `~/.local/state/fleet-ops/service-health-trust` 后 3/3 endpoint PASS：A/B CoreDNS 地址与 UDP/TCP、B HTTPS/TLS。A/B DNS 及 A standby HTTPS systemd 服务均 active。维护账保持 `0/23/14`，schedule_check 五条无 finding。04 仍在 loginwindow（console=root），Model APFS 卷已挂载，oMLX healthy 但仅 2 个模型且 0 个已加载。短暂断连的根因和自动恢复机制仍未查明；服务健康/挂载不等于故障切换或 Model 接入完成。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1138-cst-多目标管理超时后恢复与中枢复验)。



**2026-12-06 11:35 CST：**本机 MBP 的 Tailscale daemon 为 Running，`netcheck` 显示 UDP 与 IPv4/IPv6 出口可用、北京 DERP 22ms；但对 M4、A/B、128G Studio、NAS 的 Tailscale ping 均超时，SSH 也均超时。Tailnet 本地状态缓存仍把这些 peer 标成 online，但这不是当前可达证明。11:32 曾短暂从 M4 刷到维护总账 `PASS=0 / PENDING=23 / BLOCKED=14` 及 `schedule_check` 无 finding；随后同一 M4 连接也超时。现只能判“当前 MBP 到单位节点管理路径不可用/原因未判”，不能据此声称目标节点都离线。未对任何节点做写操作。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1135-cst-当前观察端到单位管理面的连接丢失)。



**2026-12-06 11:27 CST：**M4 `schedule_check.py` 通过，5 条声明与 schedule.toml 一致；launchd `com.fleetops.cycle` 已加载、300 秒周期、475 次运行、最近退出码 0，日志最后周期于 11:23 CST 完成采集/心跳/DERP。周期中仍没有 `service_health.py` 步骤。完整维护账 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`；M4 Fleet Ops `58eb1d1` ahead 4、只维护手册未提交；MBP Fleet Ops checkout behind 51 且相关实现有大量并行脏改。下一步是协调在途变更并把健康读数纳入现有周期、告警与正式回执，不能另建 scheduler。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1126-cst-正式维护待办与健康采集接线状态)。

**2026-12-06 11:14 CST：**本轮用 MBP 直连 A/B DNS 的 UDP/TCP 查询均成功，两个服务器都把 `ops.remote.svc.unit.internal` 解析到 B `100.127.82.84`；所以 DNS 双副本在线，业务后端仍单点。M4 正式探针 A/B DNS 与 B HTTPS/readiness 全 PASS，维护账仍 `PASS=0 / PENDING=23 / BLOCKED=14`。A 的 DNS 服务在 Tailnet 地址监听，备用 9443 只绑定 LAN 地址；从 MBP 对 LAN 地址的尝试超时，不能据此判服务故障或健康。04 Model UUID 仍挂载，oMLX healthy、2 个模型且 0 个加载，Time Machine 无目标。只读复测，无配置变更。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1114-cst-dns-后端与-model-当前状态复测)。

**2026-12-06 11:11 CST：**04 自 23:47 启动后约 11 小时 22 分无新增 panic，Tailnet Running；M4 复测 A/B CoreDNS address/UDP/TCP 与 B HTTPS/TLS/readiness 全 PASS。维护摘要仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`。当前可用不代表 panic 根因、DNS 业务接管或物理链路故障切换已通过。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1111-cst-04-稳定性与中枢健康复测)。

**2026-12-06 11:05 CST：**04 在同一 macOS 27.2.1 build 上于 12 月 5 日出现三次 panic：WindowServer watchdog 123 秒无 check-in，随后 watchdogd 两次分别 94/93 秒无响应；三份取样的 `memoryPressure=false`，不足以排除此前瞬时内存问题。23:47 启动后当前 loginwindow 下 SSH/Tailscale 正常，但重复 panic 根因未明，不能算已修复。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1105-cst-04-panic-复发记录与无头恢复复核)。

**2026-12-06 11:02 CST：**经 MBP 严格 SSH 调用权威 M4 `unit-mac-03` 的维护摘要，仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory `OK`、snapshot `FRESH`。这确认账本读取正常，不代表待验收项已完成；详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1102-cst-运维中枢维护账刷新)。

**2026-12-06 11:00 CST：**128G Studio 在 loginwindow 时仍可经严格 SSH 管理；Model 卷身份正确且已挂载，oMLX 系统 LaunchDaemon 以 `xiamingxing` 运行且 liveness healthy，但仍只有 2 个内置模型、`loaded_count=0`，现役启动器的模型根限于内置盘。最近 45 分钟没有匹配到 TCC 拒绝日志，不等于权限已解决。未改权限/路径、未加载模型、未推理或重启；Model 迁移仍待现场授权与原生推理验收。详情见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1100-cst-128g-studio-model-盘与-headless-服务复核)。

**2026-12-06 09:58 CST：**恢复 MBP 到 A/B、四台 PVE、i9 的严格 SSH 直连：补齐 MagicDNS 主机名、正确用户、现有 HostKeyAlias 和 MBP `id_ed25519`，强制 `StrictHostKeyChecking=yes`，并以 BatchMode 逐台成功验收；四台 Mac 复验也通过。备份 SSH config，配置仅改 MBP 客户端，远端账号/密钥/ACL 未改。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0958-cst-mbp-到单位-linux-的严格-ssh-直连恢复)。

**2026-12-06 09:51 CST：**128G Studio 的 Model APFS UUID 已挂载、读写，oMLX LaunchDaemon active/health healthy；但 `model_count=2`、`loaded_count=0`、当前模型仍为内置 1B，外置模型迁移尚未验收。无需碰模型 API key；最小 Removable Volumes 授权与单模型推理仍待本机 GUI 操作。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0951-cst-128g-studio-model-盘运行态复核)。

**2026-12-06 09:50 CST：**刷新网络兜底现状：A/B 第二口均无载波，Wi‑Fi 均未关联；285h-01/03/04 第二口 DOWN，i9 Wi‑Fi DOWN，四台 Mac Wi‑Fi 都未关联。已接通的路径是主有线和 Tailnet 管理链。04 Tailnet 在线，但需显式指定 `/var/run/tailscale.brew.sock` 才能读状态；观测器应从 LaunchDaemon 发现 socket。MBP 到 Linux 主机别名因 HostKey 校验失败停止，经 M4 严格 SSH 中继可达。没有改路由、无线或 SSH 信任。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0950-cst-网络链路与-tailnet-兜底现读)。

**2026-12-06 09:46 CST：**只读复核单位账号权限：四台 Mac 的 `xiamingxing` 都在 admin 组；01/02/04 只有精确 `powermetrics` 免密项，M4 另有 ServBay 与 `networksetup` 项。B `unit-net-01` 的 ops 需交互 sudo；A `unit-ops-01` 仍有 `NOPASSWD: ALL`，暂不撤权，先迁移消费者并验双恢复路径。四台 PVE 的 `xiamingxing-audit@pve` 均在 `fleet-auditors`，只获本节点 `FleetNodeObserver`。蓝图新增现役账号基线和分阶段收权条件。

**2026-12-06 09:38 CST：**从权威 M4 `unit-mac-03` 只读读取 Fleet Ops `inventory/hosts.toml`：67 个 service endpoint，64 active、3 planned；active 中只有 3 个健康契约，61 个缺少 health 定义。关键缺口：`control-01` 11、A `infra-ops-01` 8、PVE 1、128G Studio 3、i9 2；B 两项都有契约。M4 checkout 为 `6835d1f`、ahead 3，唯一可见脏文件仍是维护 runbook；`tools/service_health.py` 在位，但正式 `cycle.sh`/`collect.py` 尚未调用它。当前先保持 Fleet Ops 作为唯一服务台账与 scheduler；由 owner 整理并行改动后，把通用 health producer 接入唯一正式周期，先补 T0/中枢契约，再做 T1/T2 覆盖。账号分层为具名日常、独立恢复、最小只读审计、无交互服务身份；网络路径需区分主链路、独立物理备用、Tailnet/DERP 管理通路与应用故障切换。详情见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0938-cst-服务登记与自动健康覆盖现读)。

**2026-12-06 09:32 CST：**从 M4 严格 SSH 只读复核 128G Studio：Model APFS 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍已挂载；oMLX `127.0.0.1:8000/health` healthy，但 `model_count=2`、`loaded_count=0`，外盘模型没有加载证据。1TB TimeMachine APFS 卷 UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF` 已挂载，`tmutil destinationinfo` 仍为 `No destinations configured`。遵守此前“暂时只接盘，稍后设置”，没有改 TCC、模型根、Time Machine 目标或启动备份。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0932-cst-128g-studio-model-与-time-machine-状态复核)。



**2026-12-06 09:30 CST：**从 M4 经已登记 PVE SSH 别名只读复核 UM870 `exec-host-01` 存储与备份对象。`backup-staging`、`backup-hdd` 虽为两个 storage ID，路径都在同一 `/dev/mapper/pve-backup--staging` ext4 文件系统；不可计作两份独立本地副本。远端 PBS `bot-05-pbs` 当前 active，PVE 可列出 VM 101/102、CT 110 的 12 月 5 日最新备份对象。对象存在不等于 PBS verify 或隔离恢复通过；正式维护 `backup_restore` 仍为 2/37 PASS（目前仅 vm-code-01、vm-browser-01）。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0930-cst-pve-备份副本与故障域复核)。



**2026-12-06 09:29 CST：**用 M4 上已登记且严格校验 HostKey 的 `unit-node-04` 别名复核 i9，Machine ID 与锚点一致；`enp3s0` 为 1000Mb/s 全双工、Link detected yes，当前累计 RX/TX errors/drops 均为 0；Wi‑Fi 未连接，默认路由仍经 `.215 → 192.168.77.1`。此前 2.5G 脚本直连 IP 的 HostKey 错误属于探测目标未沿用别名密钥身份，不是节点离线。i9 当前仍低于登记的 2.5G 目标，单接口读数也不证明吞吐或切换。详见[网络规划](2026-12-02-FLEET-NETWORK-OPTIMIZATION-PLAN.md#2026-12-06-0929-cst-i9-别名路径复核)。



**2026-12-06 09:26 CST：**从权威 M4 运行现役只读 `tools/verify_25g_cutover.py` 刷新 12 个单位网络节点的协商速率：5/12 达到登记目标。A/B 与 285h-01/03 为 1GbE，285h-02 仅 100MbE；它们的第二口均 DOWN。两台 Studio 与 NAS 为 2.5GbE，M4 为 1GbE。i9 因 `Host key verification failed` 未采到，不能当作网卡故障。脚本未写配置；该结果补足速率基线，但不证明吞吐、双口切换或上游故障接管。详见[网络规划](2026-12-02-FLEET-NETWORK-OPTIMIZATION-PLAN.md#2026-12-06-0926-cst-m4-全舰队以太网速率复测)。



**2026-12-06 09:17 CST：**B `unit-net-01` 的 Hub Access 更新已用固定 HostKey 复核：CoreDNS/Nginx active，正确 SNI 的 HTTPS health 为 up；M4 权威探针复核 A/B DNS 地址、UDP/TCP 与 B HTTPS/TLS/readiness 全 PASS。维护准入仍 `PASS=0 / PENDING=23 / BLOCKED=14`。128G Studio 的 Model 卷已挂载，外盘目录对 SSH 可读，但 oMLX 0.8.4 模型重扫日志明确报 `PermissionError: [Errno 1] Operation not permitted`；后台服务缺少外置卷访问授权。临时增量配置已回滚，catalog 仍为原 2 个模型；保留两份权限 0600 的设置备份。未加载模型、发推理或重启。下一步需在 Studio GUI 为实际 oMLX 应用/身份授予最小的 Removable Volumes 权限，再重扫验收。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0917-cst-b-hub-access-与-model-目录扫描复核)。



**2026-12-06 09:24 CST：**M4 权威维护明细刷新：37 条登记资产，`PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、inventory OK、snapshot FRESH。按验收维度统计：network_performance 37/37 PENDING，backup_restore 35 PENDING/2 PASS，management_access 24 PENDING/13 BLOCKED，service_health 33 PENDING/4 PASS，monitoring 31 PENDING/6 PASS。部分 management_access 被 BLOCKED 的机器样本仍是 UP，不能把在线误当已获管理准入。下一轮优先网络性能与备份恢复证据、再逐类补管理入口回执。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0924-cst-全舰队维护证据缺口复盘)。



**2026-12-06 09:06 CST：**128G Studio 的 Model 卷已挂载，oMLX 系统 LaunchDaemon running；liveness 有回应，但 readiness 同时报告 `db: Not connected`，根 `/health` 在 5 秒内超时。只读常驻审计也无法读取 peer catalog/status；因此不能宣称外盘模型已发现或可推理。未加载模型、改配置或重启。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0906-cst-128g-studio-model-运行态复核)。



**2026-12-06 09:03 CST：**M4 现役 `service_health.py` 对 A/B CoreDNS address/UDP/TCP、B HTTPS/TLS/请求/liveness/readiness 均判 PASS；权威维护账仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、inventory OK、snapshot FRESH。A/B DNS 仍指向同一个 B 后端，因此没有业务故障接管证据。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0903-cst-b-网络中枢正式探针复验)。



**2026-12-06 08:58 CST：**四台 Mac 的 Wi-Fi 电源均为 On，但仍未关联；系统保存了大量历史 preferred networks（141–142 个条目），无法据此判断哪些 SSID 是当前获准的备用上游。为避免故障时自动连入未知网络，尚未打开自动切线或改变 Wi-Fi 服务顺序。下一步需先指定可信的单位/个人热点网络，现场逐台关联并验证网关、DNS、Tailnet 和回切。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0858-cst-wi-fi-备用网络的授权缺口)。



**2026-12-06 08:56 CST：**从 M4 正式维护检查器获取逐项读数：总计 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、inventory OK、snapshot FRESH。A/B 的 identity、service_health、monitoring、updates 为 PASS，但管理访问、网络性能、备份恢复仍 PENDING；04 的 identity、service_health、monitoring PASS，管理访问、网络性能、更新、备份恢复 PENDING；单位 NAS 与三台 285H 均仍缺多项正式回执。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0856-cst-核心中枢维护验收缺项刷新)。



**2026-12-06 08:54 CST：**继续检查 A 的备用 HTTPS：A 上 `work-agent-lan-standby-https.service` 运行且监听 `192.168.77.31:9443`，仅使用名称 `ops-standby.remote.svc.unit.internal`。M4 经 LAN 正确 SNI 可得到健康响应，但证书为自签名；A 的 Tailnet 地址 `100.111.221.105:9443` 无法连接。它是一个局域网备用健康入口，不是 Tailnet 上受信、可自动承接 B 业务的服务。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0854-cst-a-备用-https-入口验收)。



**2026-12-06 08:52 CST：**MBP 通过严格 SSH 复测单位四台 Mac：全部当前用 `en0`、默认路由 `192.168.77.1`，Wi-Fi `en1` 均未关联无线网络，因此目前没有已生效的无线备用路径。A `unit-ops-01` 的宽 sudo 规则来源已确认为 `/etc/sudoers.d/ops`；最近 7 天共 666 条 sudo 记录中，`ops` 266 条、独立观察身份 398 条、root 2 条，均无 TTY。该日志不说明具体命令是否用了免密认证，也无法区分人工远程命令与自动化，暂不撤销规则。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0852-cst-无线备用与-a-账号权限审计)。



**2026-12-06 08:44 CST：**用户完成 B `unit-net-01` 的受控网络中枢更新。MBP 以固定 HostKey 登录后确认 DNS pilot/Nginx active；B 本机正确 SNI 的 `/healthz` 与 `/readyz` 均返回 up，MBP 直连 B HTTPS health 也返回 up；A/B 的 DNS UDP/TCP 查询都解析到 B。M4 正式维护账刷新为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory OK、snapshot FRESH。注意当前远程 HTTPS 读数用了 `--insecure`，服务端身份信任须以 M4 正式 TLS 探针为准；DNS 故障切换与 A HTTPS 接管仍未验证。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0844-cst-b-网络中枢应用后的实时复验)。



**2026-12-06 07:36 CST：**A `ops` 仍有全 sudo 与 `NOPASSWD: ALL`，B `ops` sudo 要交互认证；未改 sudoers，待个人 SSH 身份和恢复会话验收后逐条收紧。128G Studio 仍在 loginwindow，Model UUID 挂载，oMLX health healthy 但 `loaded_count=0`，外盘推理未验收。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0736-cst-中枢账号权限与-128g-model-运行态复核)。



**2026-12-06 07:34 CST：**经 M4 严格 SSH 到 A 复核：DNS pilot active、Tailnet observer timer enabled/active，最近一次 oneshot 07:30:03 正常退出；A DNS 绑定 Tailnet UDP/TCP 53，但备用 HTTPS 仍只监听 LAN `192.168.77.31:9443`。这不证明 observer 数据/告警新鲜，也不构成 Tailnet HTTPS 故障转移。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0734-cst-经-m4-复核-a-网络中枢与观察器)。



**2026-12-06 07:32 CST：**M4 权威 `service_health.py` 复验 A/B DNS 地址与 UDP/TCP、B HTTPS/TLS/liveness/readiness 全 PASS；`maintenance_check.py` 仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory OK、snapshot FRESH。样本 UP 不代表阻断的管理/恢复准入已通过；当前没有断点切换证据。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0732-cst-网络中枢正式服务与维护准入复验)。



**2026-12-06 07:30 CST：**用户在 B 执行受控网络中枢修复后，我用固定 HostKey 复核 `work-agent-dns-pilot`/Nginx active、B UDP/TCP 53 监听，以及 B 本机健康与就绪 HTTP 200；从 MBP 向 A、B 查询均返回 NOERROR，但答案仍都指向 B，因此 DNS 双节点尚无后端故障转移。A 的 SSH 公钥未通过，未读取 A observer 状态。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0730-cst-b-网络中枢应用后复核)。



**2026-12-06 07:25 CST：**从 M4 正式刷新：A/B DNS 地址、UDP、TCP 全 PASS；B HTTPS/TLS、liveness、readiness 全 PASS。维护准入 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory 正常、snapshot 新鲜。若节点样本 UP 但准入仍 BLOCKED，代表管理访问/身份等项未验收，不是离线数。当前未做 DNS 故障注入，物理上联仍无冗余证明。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0725-cst-中枢服务与正式维护准入刷新)。



**2026-12-06 07:24 CST：**Tailscale 管理台只读复核：MagicDNS 开启；`remote.svc.unit.internal` Split DNS 同时登记 A `100.127.82.84` 与 B `100.111.221.105`；Global DNS override 关闭；HTTPS Certificates 开启。Apps 与 Advertised Services 均为空。策略有 25 条 grant、10 个设备标签、0 个人员自定义组；Users 只有 1 名 Owner。设备标签不等于人员组；不因功能可用就贸然启用 Apps/Services，也未改全网 ACL。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0724-cst-tailnet-dnsappsservices-与-acl-页面复核)。

**账号分组规范统一（2026-12-06）：**Tailnet 预审组名统一为 `fleet-recovery-admins`、`fleet-system-admins`、`fleet-operators`、`fleet-auditors`、`fleet-service-users`，与既有策略校验候选一致。现网仍只有 1 名 Owner、0 自定义组、观察 OAuth 只读，当前未写入空组或变更权限；每项服务负责人留在 service catalog `owner` 字段。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#账号与权限分层)。



**2026-12-06 07:22 CST：**Tailnet 管理台 Users 页当前仅 1 名 Owner 用户，因此暂无多人 roster 可配置人员组；不以机器标签代替人员角色。04 通过严格 HostKey SSH 再验可达，macOS 27.2.1、console owner 为 root/loginwindow，Model 卷以登记 UUID 挂载，Tailscale 控制台显示 Connected。该读数不代表重启验收或 oMLX 外盘推理。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0722-cst-tailnet-人员-roster-与-04-无头链路复核)。



**2026-12-06 07:16 CST：**04 Model 修正版候选 `run-local-omlx-v2.py` 已在目标机用现役 oMLX Python 隔离环境通过只读 `--check`，识别到正确 UUID 卷并继续保留内部盘配置。脚本仅暂存 `/tmp/work-agent-studio128-omlx-v2.py`，未替换现役启动器、未重启服务。它避免由启动器读取 TCC 保护的外盘文件，但还没有证明原生 oMLX 获得卷授权或能完成模型推理。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0716-cst-04-model-修正版候选只读预检)。



**2026-12-06 07:13 CST：**从 M4 现役 Fleet Ops 正式 `service_health.py` 复测，A/B DNS 的地址/UDP/TCP 全 PASS，B HTTPS/TLS/liveness/readiness 全 PASS。它只证明 M4→A/B 服务链健康，不代表 04 获准访问 B HTTPS，也不代表 WAN 冗余或跨故障域 HA。另核实 04 oMLX 0.8.4 原生支持 `OMLX_MODEL_DIR` 多目录环境配置；现候选错误地要求预先改 `settings.json`，并由启动器直接扫描 TCC 保护的外盘。未改现役配置，下一版候选应避免启动器读取外盘内容，再由原生 oMLX 会话验证 TCC 与推理。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0713-cst-b-变更后正式服务复验)。



**2026-12-06 06:55 CST：**已从 MBP 用 B 的已知主机密钥严格直连 `100.127.82.84`，`ops` 登录及 PTY 均成功；先前 PTY 错误只发生在嵌套 M4 跳板。B 的哈希保护 ACL 修复脚本仍未执行，待在直连终端交互输入 ops sudo 密码。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0655-cst-b-网络中枢交互式直连路径复核)。



**2026-12-06 06:54 CST：**Tailnet 官方只读复核：28 台设备授权、25 台带 tags、10 个 tag owner、25 条 grant、无 wildcard；人员 `groups` 为空，Services API 的 `vipServices=0`。Users API 因观察 OAuth 没有 `users:read` 返回 404，人员 roster 不可判。相较旧候选，`derpMap/grants/ssh/tagOwners` 已变，旧 ACL 候选被安全跳过；ETag 与策略前后未变，本次没有写入。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0654-cst-tailnet-现役策略与身份范围只读复核)。



**2026-12-06 06:47 CST：**单位 Mac 01–04 严格 SSH 均在线；系统 Tailscale LaunchDaemon 均 running，04 留在 loginwindow 仍可管理，系统休眠/复电设置为 `sleep=0`、`autorestart=1`、`womp=1`。四台 Wi-Fi 都未关联，主路由仍走 `en0 → 192.168.77.1`，没有无线备用出口。04 Model 已挂载但 oMLX 仍为 2 个模型、0 个加载，Time Machine 无目标。M4 实测 A DNS PASS、B DNS UDP/TCP 失败，B HTTPS TLS 身份正常而 HTTP 探针仍失败；04 直接问 A 仍得到指向 B 的记录，问 B 无答案，且到 A/B 的 9443 都超时。B 的预审 ACL 修复脚本未执行，本轮嵌套 PTY 请求被 M4 拒绝。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0647-cst-单位-mac-无头管理与网络中枢复核)。



**2026-12-06 05:48 CST：**四台单位 Mac 的个人 `xiamingxing` 都在本机 admin 组；01/02/04 有 `NOPASSWD: ALL`，03 有广泛管理员权限及额外免密命令。本轮未改 sudoers。NAS RAID5 健康，但登记的三个备份目录仍各为 0 文件，syncbackup 服务 active、24 小时 journal 无记录；没有启动数据复制。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0548-cst-四台单位-mac-权限与-nas-备份目标复核)。



**2026-12-06 05:45 CST：**网络中枢 B 的现役健康复验仍失败：04 对 A 的 DNS UDP/TCP 为 `NOERROR`，但答案指向 B；04 直查 B 的 DNS UDP/TCP 均 `REFUSED`。M4 只读探针显示 A DNS PASS、B DNS DEGRADED，B HTTPS TLS 身份 PASS 但 HTTP/存活/就绪请求失败。B 的最小 ACL 修复仍待 `ops` 交互 sudo；未绕过 ACL。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0545-cst-04-与-m4-对网络中枢实时复验)。



**2026-12-06 05:41 CST：**04 现在线上且停在登录窗口；系统 Tailscale SSH 正常，另经 M4 跳板的 Thunderbolt Bridge 路径也通过。Wi-Fi 显示地址但没有关联 AP，因此不是可用的无线备用上联。Model 外盘已挂载，但现役 oMLX 启动脚本和设置仍强制使用内部盘，健康读数为 2 个模型、0 个加载；需按可回滚变更准备外盘运行接入，不能把挂载等同推理可用。此前待办的 B sudo 修复仍未应用；详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0541-cst-04-在线状态与-model-实际接线复核)。



### 2026-12-06 05:26 CST 证书信任修复后服务健康复测



M4 在 `~/.local/state/fleet-ops/service-health-trust/` 新增了一个由库存 `ca_sha256` 固定、从 B 正确 SNI TLS 握手取得并逐字验证指纹的公开 leaf certificate（目录 0700、文件 0644）；未复制私钥。再次运行 M4 现役 `service_health.py` 后，A DNS UDP/TCP 仍 PASS 且仍解析到 B，B DNS UDP/TCP 仍失败；B HTTPS `tls_expiry` 现在 PASS，证明 M4 到 B 的 TLS 握手及证书身份有效，但健康请求仍为 `REQUEST_FAILED`。进一步用相同证书、SNI、`100.127.82.84:9443` 读状态码，`/healthz`、`/readyz`、`/ops/summary` 均 HTTP 403，精确定位为 B 的来源 allowlist 拒绝 M4 `100.93.88.38`，不是路由、TLS 或服务进程故障。已审核的 `/tmp/work-agent-b-hub-access.py` 正是为此只加入 M4 的只读 HTTPS 来源并补 DNS 客户端；脚本还未执行，需 B `ops` 交互 sudo。执行后需从 M4 重跑健康采样并从 04 验证 DNS 的客户端授权。



### 2026-12-06 05:20 CST 中枢服务探测与 04 Model/Time Machine 实况



在 M4 现役 `~/Project/fleet-ops` checkout 直接运行 `tools/service_health.py` 的一次性只读采样（省略 `--output`，故仅 stdout）：当前清单只有 3 个 `active` health endpoints（2 DNS、1 HTTPS summary）。`infra-ops-01-coredns` 的 UDP/TCP 都 PASS，但把 `ops.remote.svc.unit.internal` 指向 B `100.127.82.84`；`infra-net-01-coredns` 的 UDP/TCP 均为 `REFUSED`。B 的 `/tmp/work-agent-b-hub-access.py` 仍在且 SHA256 未变，`ops` 不能免密 sudo；未执行配置变更。B 本机通过正确 TLS SNI 检查 `/healthz` 与 `/readyz` 均 HTTP 200；此前对 `https://127.0.0.1` 的 HTTP 421 是探测用了 IP 作 SNI，不能当作服务故障。B DNS 来源 ACL 的修复仍待交互 sudo 后从 M4复验。



HTTPS summary 由于现役探针 trust-dir 里没有对应 PEM，报告 `TRUST_UNAVAILABLE`；这代表证书信任材料缺失、不能判定，不等于端点已坏或可用。本轮没有改服务或写探测回执。04 继续处于 loginwindow，系统 oMLX LaunchDaemon 和 `http://127.0.0.1:8000/health` 为 healthy；健康 JSON 显示 `model_count=2`、`loaded_count=0`。Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载，但没有已加载模型证据。Time Machine `destinationinfo` 是 `No destinations configured`，`Running=0`。这些仍是推理接入和备份闭环缺口。



**2026-12-06 05:12 CST：**单位四台 Mac 严格 SSH 复核均在线；FileVault Off、`sleep=0`、`autorestart=1`。01–03 Tailscale `Running`；04 虽默认 CLI socket 报连接失败，经其 LaunchDaemon 实际 socket `/var/run/tailscale.brew.sock` 复核仍为 `Running`，并在 loginwindow 保持 SSH 管理。四台默认 LAN 路由均走 `en0 -> 192.168.77.1`；Wi-Fi `en1` 均有地址且绑定接口访问 Tailscale 控制端成功（HTTP 302），但自动切换和上游故障域独立性未实测。macOS 没有 Linux 式受支持 CLI-only 服务器目标；维持系统 LaunchDaemon 无图形登录运行，逐机做冷启动/断链验收。04 WindowServer/watchdog panic 根因仍未明。通用 Fleet Ops service_health 采集器尚未接入现役周期；Model 仍挂载但未证明现役模型使用，Time Machine 仍无目标。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0512-cst-单位-mac-无图形会话与链路基线)。



**2026-12-06 05:05 CST：**从 04 实测 A DNS 成功但仍把服务解析到 B；B DNS 对 04 返回 `REFUSED`；04 到 A/B 的 `:9443` 都超时。A/B 的备用网口均无载波、Wi-Fi DOWN，默认网关相同，因此还没有第二物理出口。B 上哈希保护、自动回滚脚本已核实但未运行，需要 `ops` 在 B 本机交互 sudo；运行只修 DNS 来源 ACL 和 M4 的只读 HTTPS allowlist，仍需再查 9443 的 Tailnet/防火墙路径。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0505-cst-235h-中枢实时客户端路径复核)。



**2026-12-06 05:00 CST：**04 现读确认停在 loginwindow 仍可 SSH/Tailscale 管理；FileVault Off，AC 自动复电开启，Model UUID 已挂载，系统 oMLX LaunchDaemon 的健康端点 200。外盘模型是否可由后台加载仍未通过，WindowServer panic 根因也未查明。单位 01–03 的 Tailscale CLI 也在线；02 使用 `sh.brew.tailscale` 与不同 socket，不能按通用 label/socket 判离线。全舰队正式维护账仍 `PASS=0 / PENDING=23 / BLOCKED=14`，这些 BLOCKED 不是离线数。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0500-cst-04-与全舰队启动面复核)。



**2026-12-06 04:55 CST：**单位网络兜底实测矩阵已补齐。四台 Mac 中，01/03/04 的备用接口均可单独访问 Tailscale 控制面，但默认路由仍走主接口；仅 04 做过真实切换。02 的第二活动接口只有 169.254 链路本地地址。235H A/B 的第二有线口和 Wi-Fi 均 DOWN，主机侧暂无物理备用上联。M4 维护总账仍 `PASS=0 / PENDING=23 / BLOCKED=14`，不能把 BLOCKED 直接读成设备离线。详见中枢实施账 04:55。



**2026-12-06 04:37 CST：**NAS 的 UGREEN syncbackup 服务虽长驻，但过去 24h journal 为 0；`/volume1/backups/fleet-state`、`models-archive`、`pve-vzdump` 均为空，文件数为 0。当前没有这些类别的备份副本证据；先定义各来源/保留/删除策略，再小样本恢复，不触发未知的全量同步。详见中枢实施账 04:37。



**2026-12-06 04:36 CST：**网络中枢 B 的 Corefile/Nginx 摘要仍与已审核候选基线一致，脚本未应用；B 本机 SNI health=200，但从运维中枢 03 测得 A DNS 仍只返回 B、B DNS 返回 REFUSED、A HTTPS 无连接、B HTTPS 403。DNS/HTTPS 仍是单后端且运维中枢不能访问；需在 B 通过 ops 交互 sudo 执行 `/tmp/work-agent-b-hub-access.py` 后复验。详见中枢实施账 04:36。



**2026-12-06 04:26 CST：**04 当前在 loginwindow 仍可严格 SSH 管理；系统 Tailscale 与 oMLX LaunchDaemon 均运行、oMLX health=200，AC 自动恢复开启。采样内存 95% 空闲、swap=0，但历史有多份 WindowServer 崩溃/spin 报告和 watchdog panic，根因未确认。01–04 均有系统级 Tailscale LaunchDaemon；只有 04 已实测未登录时在线，四台冷启动/断链切换未逐机验收。Model 外盘已挂载但尚未进入现役 oMLX；Time Machine 仍无目标。详见中枢实施账 04:26。



**2026-12-06 04:23 CST：**单位 NAS 只读实测：四盘 RAID5 为 `[4/4] [UUUU]`，Btrfs 可用约 10.83 TiB；USB ext4 备份候选盘约 13 TiB、挂载在 `/mnt/@usb/sda`，当前仅使用约 2.1 MiB。UGREEN `syncbackup_serv` 正在运行，但尚无作业成功回执或恢复演练证据，不能判为已备份。详见中枢实施账 04:23。



**2026-12-06 04:21 CST：**补查到 M4 (`unit-mac-03`) 当前 Fleet Ops 周期是 `gui/502` 下的 `com.fleetops.cycle` LaunchAgent，`StartInterval=300`；目前周期日志最近成功，但它依赖用户图形会话，不能作为用户注销后的无人值守采集证明。04 的 oMLX API 当前列出两个内置模型；Model 外盘自管目录有 23 个停止的 endpoint、27 条有效 symlink（0 条断链），仍未接入现役服务。详见蓝图与中枢实施账 04:21 记录。



**2026-12-06 04:16 CST：**04 当前停在 macOS loginwindow，严格 SSH 可达，系统 Tailscale LaunchDaemon 在线，Model UUID 已挂载，系统级 headless oMLX `/health`=200。现役 oMLX 的模型根仍是内部盘（两模型），外置 `/Volumes/Model/omlx` 有独立 23 模型配置，尚未接入现役服务；Time Machine 仍无 destination。网络中枢 B 的 DNS 对 03/04 来源拒绝，B 私有 HTTPS 对 03 返回 403；已准备 hash-guarded 修复脚本，需 ops 交互 sudo 后才能应用。详见[中枢实施账](docs/2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-06-0416-cst-04-无头服务与外置-model实际接线复核)。



**2026-12-06 03:14 CST：**M4 正式维护快照仍 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`。服务登记在 Fleet Ops 唯一 SSOT，但 M4 现役周期未调度全量通用服务健康探针；当前仅有 6 个固定单位工作/PBS 端点样本。MBP 的 Fleet Ops checkout 落后远端 46 commits 且有多文件并行改动，未部署，先由 Fleet Ops owner 整合审阅再接线。04 的 Model 盘仍有约 993 GiB 空闲，但后台 oMLX 访问受 TCC 限制；1TB TimeMachine 已挂载，`tmutil` 仍显示无备份目标。遵守此前“暂时只接盘、稍后设置”，没有更改生产配置。详见[中枢实施账](docs/2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-06-0314-cst-全舰队服务健康调度与-04-存储复核)。



**2026-12-06 03:07 CST：**用户报告 04 开机后实测主机停在 macOS 登录窗口，系统 Tailscale `Running/Online=true`、AC `autorestart=1`、Model UUID 已挂载，oMLX LaunchDaemon health 为 `healthy`。这证明当前管理 daemon 与本机健康服务不需要用户图形登录；不证明冷启动和链路自动切换，也不代表外置 Model 已接入（TCC 仍阻止后台卷访问）。不把 macOS 改成所谓 CLI-only：只保留“无用户登录运行系统服务”，不禁用图形登录栈、不启用自动登录、不改 FileVault。详见[中枢实施账](docs/2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-06-0307-cst-04-开机登录窗口无头管理即时复核)。



**2026-12-06 02:58 CST：**04 的 Model 卷后台访问根因已由 macOS TCC 日志确认：oMLX (`app.omlx`) 的 LaunchDaemon 在 background session 对 `kTCCServiceSystemPolicyRemovableVolumes` 被拒；该机未注册 MDM，不能远程代写授权。Tailnet 与经 03 的 Thunderbolt 双管理路径当前均通，oMLX 内置模型 health 正常；外置 Muse 尚未接入现役服务。需在本机用户会话中通过 oMLX 文件选择器选择模型目录并批准，然后在 loginwindow 后台服务上重新验收；Apple 的 PPPC 可移动卷授权仍要求用户批准，MDM 不能被当成免用户同意的保证。现阶段保持内置模型服务，不改 TCC 数据库。全舰队快照仍 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`。详见[中枢实施账](docs/2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-06-0258-cst-04-外置-model-权限根因与无人值守选项)。



**2026-12-06 02:53 CST：**恢复后复核 04：Tailnet SSH 与经 03 的 Thunderbolt SSH 两条路径都通，当前在 loginwindow，oMLX 系统 LaunchDaemon running，Model UUID 已挂载；现役推理仍仅使用内置盘。M4 最新权威维护读数 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory 与 snapshot 均 OK/FRESH；仍未达到维护验收完成。详见[中枢实施账](docs/2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-06-0253-cst-04-双管理路径与全舰队维护快照)。



**2026-12-06 02:50 CST：**04 上的 Muse 模型已在临时隔离 oMLX 实例完成真实推理；但挂入现役系统 LaunchDaemon 时，后台启动上下文读取 `/Volumes/Model` 遇到 `PermissionError`，不能据此宣称 Model 已迁移/接入。所有试验配置已从已验证备份恢复；最终复核现役服务健康 200、匿名模型请求 401、认证模型列表 200，仍只使用两个内置模型，监听仍仅为 `127.0.0.1:8000`。后续需先解决 macOS 后台进程访问可移动卷的授权/运行边界，再实施外盘接入。详见[中枢实施账](docs/2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-06-0250-cst-04-model-影子推理成功但后台卷权限未解决)。



**2026-12-06 02:27 CST：**04 仍在 loginwindow，系统域 oMLX LaunchDaemon 健康 200；但其现役 `model_dirs` 仍指向内置盘。Model 卷已挂载且约余 993 GiB，盘内旧自管 oMLX 当前报告无运行服务，仅确认一个视觉模型目录，尚未证明被现役推理接入。未改配置/未重启/未加载模型；需先核对安装版 0.8.4 和后台 wrapper 的兼容性，再做影子发现与推理验收。详见[中枢实施账](docs/2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-06-0227-cst-04-model-盘当前推理接线复核)。



**2026-12-06 02:11 CST：**修正 B 管理密钥恢复路径：MBP→B Tailnet SSH 只接受公钥，`ssh-copy-id` 不能走密码；MBP→04→B LAN 的 SSH 提供 `publickey,password`，两端 host keys 均已固定。请经 `ProxyJump=unit-mac-04` 到 B LAN `192.168.77.237` 运行 `ssh-copy-id`，在终端输入 B 密码；不要用之前直连 Tailnet IP 的命令。详见中枢实施账 02:11。



**2026-12-06 02:09 CST：**进一步直测 A/B 服务面：A `100.111.221.105:9443` 连接失败，B `100.127.82.84:9443/healthz` 在不校验证书时 HTTP 200；B TLS 严格校验仍失败。A/B DNS 都回 B IP，所以 HTTPS 入口当前只有 B。B 的 pinned host key 已在 MBP `known_hosts`，但公钥认证拒绝；用固定 IP 和 `HostKeyAlias=100.127.82.84` 恢复密钥，不用无法解析的短别名。详见中枢实施账 02:09。



**2026-12-06 02:08 CST：**单位 4 台 Mac 本地账号只读实读：01/02/04 各有 `xiamingxing` 管理员；03 有 `admin` 与 `xiamingxing` 两个管理员，并有标准用户 `yuanchenggongxiang`。这只证明 `admin` 组关系，不证明密码、SecureToken/FileVault 解锁能力或账号责任人；未改账号/组。Tailnet 人员组仍需 roster 与写权限。详见中枢蓝图“单位 Mac 本地账号实读”。



**2026-12-06 02:04 CST：**MBP 到 A/B 的 DNS UDP/TCP 均正常应答，但 `ops.remote.svc.unit.internal` 两边都返回 B `100.127.82.84`，仍是单后端；B 的 Nginx `/healthz` 通过临时跳过证书校验返回 200，严格 TLS 校验仍因自签名证书失败。B SSH 公钥登录仍被拒，short alias `unit-node-02` 在 MBP 当前无法解析。详见中枢实施账 02:04。



**2026-12-06 02:02 CST：**01 的独立连接复核：`unit-mac-01-tb` 在禁用 SSH multiplex 后仍成功返回主机名与 console 用户；SSH 配置显示该别名经 `ProxyJump=unit-mac-03` 到 01 的 Thunderbolt 地址 `10.251.247.1`，因此它是独立于 01 Tailnet 地址的管理路径，但依赖 03 与 Thunderbolt bridge。01 上系统 Tailscale daemon 为 running、CLI status 列出节点 `100.85.78.34`，SSH 到该 MagicDNS 地址仍超时。详见中枢实施账 02:02。



**2026-12-06 01:59 CST：**单位 Mac 无头状态复核：02、03、04 的系统域 Tailscale 守护进程均在运行（02 `sh.brew.tailscale`，03/04 `com.tailscale.tailscaled`）；04 仍在 loginwindow，oMLX LaunchDaemon 运行且健康 200，Model 卷挂载。01 的 MagicDNS SSH 本轮超时。02–04 同时仍注册着版本不同的 Tailscale Network Extension（02 1.104.5、03 1.104.1、04 1.106.4）；未切换/卸载，避免在没有充分恢复通道和维护窗口时切断远程入口。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 01:59。



**2026-12-06 01:55 CST：**从 M4 运行只读维护检查，最新 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，库存和快照新鲜。04 维护账为 UP/身份 PASS/服务健康 PASS/监控 PASS，但管理访问与网络性能仍 PENDING；维护分类未独立证明本轮 oMLX 后台服务。多个 Bot 仍 BLOCKED，三台 285H 的管理/网络/服务/备份仍有 PENDING。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 01:55。



**2026-12-06 01:50 CST：04 对网络中枢的 peer 可达，但 DNS/业务访问仍受限。** 从 04 的 Tailnet ping 到 A `100.111.221.105`、B `100.127.82.84` 成功；A/B 的 UDP/TCP DNS 查询均返回 `REFUSED`，split DNS 解析失败，Tailnet TCP/9443 均超时。B 的 LAN `.237:22/:9443` 可达但 04 公钥 SSH 被拒；A LAN `.236` 端口不可达。当前与来源白名单/ACL 缺口相符但拒绝层尚未定位，本轮没有放宽规则。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 01:50 小节。



**2026-12-06 01:48 CST：04 的 oMLX 已具备登录前后台服务。** 从 MBP 严格 SSH 在登录窗口状态部署系统 LaunchDaemon `com.local.work-agent.studio-omlx-headless`，以 UID 501 运行，Loopback `127.0.0.1:8000` health 200、匿名模型请求 401、原生认证模型列表 200，预期内置 4B 模型在册。原 GUI LaunchAgent 已备份并移出自动加载目录以防双启动。当前未做重启后验收和真实推理；此后端使用内置模型，不使用 `/Volumes/Model` 权重，也未向 Tailnet 暴露。TimeMachine 仍未加密/设目标。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 01:48 小节。



**2026-12-06 01:36 CST：**04 的 1TB TimeMachine APFS 卷按 UUID 无损挂载到 `/Volumes/TimeMachine`；没有设置 TM 目标，且卷尚未加密，首备未启动。A/B 的 UDP/TCP DNS 都将 `ops.remote.svc.unit.internal` 指向 B；Tailnet 上 A:9443 不可连接，B:9443 自签名证书校验失败，业务入口尚无 HA。Fleet Ops 另有大批未提交工作且落后远端 46 提交，保留不动。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 01:36。



**2026-12-06 01:30 CST：**04 登录窗口下 Tailnet 与 Thunderbolt SSH 均可用，Model UUID 已挂载；Time Machine 未配置目标，推理端口无监听。四台单位 Mac 均 FileVault Off、AC 自动恢复开机为 1；02 实际服务标签为 `sh.brew.tailscale` 且在线。01 Tailnet TCP/22 从 MBP 与 04 均超时，但 LAN SSH 可达，继续保留 Thunderbolt/LAN 救援，不改 ACL/防火墙。维护摘要仍 `PASS=0 / PENDING=23 / BLOCKED=14`。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 01:30。



**2026-12-06 01:22 CST：**04 的 Tailnet pending 设备已获用户批准；严格 SSH 当前在登录窗口可达（`100.106.3.109`），未做冷重启验收。01 的 `.85:22` SYN 已到 `utun5` 但无响应；01 同时残留旧 `utun2=100.74.244.58` 与 CLI `utun5=100.85.78.34`，扩展/CLI 版本不一致。根因仍待确认，配置与 ACL 未改；Thunderbolt 救援有效。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 01:22。



**2026-12-05 23:31 CST：**04 的有线→Wi‑Fi 兜底已在现场网络实测：临时停用 Ethernet 后，默认路由切至 Wi‑Fi `en1`/`192.168.1.1`，Tailnet SSH 与控制面可达；50 秒 root 自动回滚恢复 Ethernet 和默认路由 `en0`。当前 04 Tailnet 地址为 `100.106.3.109`，MBP `tailscale ping` 经 `utun0` 成功。注意 04 的系统 LaunchDaemon 使用 `/var/run/tailscale.brew.sock`；用默认 socket 读状态会误报 `NeedsLogin`，指定实际 socket 后读数为 `Running/Online=True`。此验收仅覆盖 04，不代表其他机器已配置 Wi‑Fi 备援。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 23:31。



**2026-12-05 23:36 CST：**M4 正式维护检查刚完成：`PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory 有效、snapshot 新鲜（78 秒）。多台 Bot/worker 虽网络样本 UP，管理访问仍 BLOCKED。A、B 两台 DNS 的 UDP/TCP 53 都在监听，直接查询返回一致；但 `ops.remote.svc.unit.internal` 仍仅解析到 B `100.127.82.84`，尚无服务端冗余切换验收。账号组继续等待权威成员 roster 与策略回滚路径，不据设备标签猜人员身份。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 23:36。



**2026-12-05 23:17 CST：**`unit-mac-04` 已确认在无图形用户会话状态仍能经系统 Tailscale LaunchDaemon 与 SSH 访问；Model 卷正常挂载，当前内存压力正常、swap 为 0。旧 WindowServer watchdog spin 的主线程卡在 SkyLight/QuartzCore/IOMobileFramebuffer/IOKit 等待栈，显示路径是待验证方向而非定论。下一步保留 panic 原件，记录显示器/线材/刷新率，最小外设直连复测并跑 Apple Diagnostics；本轮没有重启或改配置。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 23:17。



**2026-12-05 23:18 CST：**04 的 Ethernet `en0` 与 Wi-Fi `en1` 当前都 active，分别绑定源地址都能触达 Tailscale control plane；默认路由仍走 Ethernet。拔线自动切换尚未实测，不计为链路故障切换验收。详见中枢实施账 23:17。



**2026-12-05 23:06 CST：**Fleet Ops 正式维护快照新鲜：`PASS=0 PENDING=23 BLOCKED=14 INVALID=0`；当前多台中枢、NAS、i9、PVE、Mac 与 Bot 网络样本 UP，但维护验收尚无 PASS，部分 worker 管理面仍 BLOCKED，`bwg2`/`embp2014` 样本 DOWN。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 23:06。



**2026-12-05 23:10 CST：**四台单位 Mac 都残留 activated/enabled 的 Tailscale Network Extension，同时运行 Homebrew `tailscaled`；01 扩展版本 1.104.2 与 CLI 1.106.3 不匹配。官方 CLI daemon 走 `utun` 而非 Network Extension，因此这是客户端变体未清理的证据，但还不能证明它导致 01 TCP/22 故障。需保留 Thunderbolt/本地回退，在维护窗口按官方切换流程逐台处理；本轮未卸载扩展或重启。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 23:10。



**2026-12-05 23:05 CST：**01 当前 Tailscale IP 为 `100.85.78.34`，MBP 及 02/03/04 的 Tailnet ping 成功但 TCP/22 均超时；本机 22 在监听，过滤根因未定。Fleet Ops inventory 仍记旧 IP `100.74.244.58`，需在那个有大量共享未提交改动且落后远端的工作树安全整合后再修正，不能就地覆盖。继续保留 Thunderbolt 救援，不放宽 ACL/防火墙。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 23:02。



**2026-12-05 23:02 CST：**单位 02/03/04 从 MBP 严格 SSH 可达；01 仍保留 Thunderbolt 救援，Tailnet SSH/22 根因未定。macOS “CLI-only”按无需桌面用户登录即可远程 SSH/Tailscale 管理处理，不关闭 WindowServer/loginwindow、不自动登录，也不直接迁移用户 LaunchAgent。04 先前 WindowServer watchdog panic 仍待取证/现场冷启动验收。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 23:02。



**2026-12-05 22:57 CST：**四台单位 Mac 的 AC `autorestart=1`、FileVault Off、Tailscale 系统 LaunchDaemon 当前均已逐台读回为正常运行；04 登录窗口仍可经 Tailnet SSH 管理。01 的 sshd 本机 `*.22` 在监听但 Tailnet TCP/22 仍超时，根因未证实，不放宽 ACL/防火墙。04 Model 卷挂载正常但无推理监听，Time Machine 无目标；遵守“稍后设置”，未启动负载或配置磁盘。PVE auto-only 从家庭侧选 Tailnet 通过。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 22:57。



**2026-12-05 22:51 CST：**家庭侧巡检兜底更新到 MBP `scripts/um870_monitor.sh`：Bot 通过 MagicDNS 检 TCP/22；worker `/health` 在 LAN 直查失败时经固定主机密钥的 PVE Tailnet SSH 代查，VM ShieldsUp 保持不变。实测 5 个 Bot SSH 端口可达、两台 worker 返回 HTTP 200，脚本语法与 diff 检查通过。完整定时巡检尚未自然触发；每日任务提交和备份同步仍依赖单位 LAN。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 22:51。



# 织星落地筹备入口



**2026-12-05 22:34 CST：**网络中枢 A/B 的 UDP、TCP DNS 均把 `ops.remote.svc.unit.internal` 指向 B `100.127.82.84`；标准 HTTPS 证书校验失败（self-signed，verify 18）。现状仍是双 DNS、单后端、TLS 未验收，不把它计为故障切换。没有修改 DNS、Nginx、证书或 ACL。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 22:34。



**2026-12-05 22:32 CST：**M4 正式维护检查重新读取，仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、`inventory=OK`、`snapshot=FRESH`；本轮只读。全舰队实施与维护验收仍未完成。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 22:32。



**2026-12-05 22:28 CST：**单位 Mac 无头管理链复核：04 正在 macOS 登录窗口，系统 Tailscale LaunchDaemon `Running/Online`，MBP 到其 Tailnet SSH 22 成功；因此该管理链当前无需 GUI 登录。01–04 均有 Homebrew Tailscale 系统守护且不在运行 GUI App，但尚未逐台做受控重启验收。修复了 01 用户目录里指向已删除 App 的旧 CLI 包装器，并留有 `.pre-headless-20261205` 备份。随后交叉测试确认 01 的 Tailscale ping 正常，但 MBP 到 01 的五个本机监听 TCP 端口均超时，问题聚焦在入站 TCP 数据面；Thunderbolt SSH 救援仍有效。02→01 受现行最小权限策略拒绝是预期行为，不放宽 ACL。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 22:28。



**2026-12-05 22:02 CST：**用户完成 unit-mac-04 Tailnet 授权后即时复核，system Tailscale 已 `Running/Online`，MagicDNS SSH 成功。04 停在登录窗口，`launchctl` 证实 Tailscale 由系统 LaunchDaemon 运行，因此当前不依赖 GUI 登录；受控重启持久性与 panic 根因仍待验。单位 Mac 02/03/04 的 MagicDNS SSH 成功；01 仍 TCP/22 超时，根因未定位。未动防火墙、ACL、账号或服务配置。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 22:02。



**2026-12-05 21:56 CST：**单位 Mac 01–04 的 `tailscaled` 均为 `Running/Online`。MBP 标准 SSH 别名已切为 MagicDNS 并保留固定 LAN 主机密钥；02–04 的 DNS SSH 通过，01 虽可解析、Tailnet ping 通但 TCP/22 超时，根因仍未确定。默认 Tailscale CLI 在 01/03/04 连接了错误 socket，后续须按真实 socket 读取状态。M4 最新正式检查仍 `PASS=0 / PENDING=23 / BLOCKED=14`；04 此次 sample UP、`service_health=PASS`，尚未做受控重启验收。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 21:56。



**2026-12-05 21:44 CST：**128G Studio `unit-mac-04` 已通过 MBP Thunderbolt SSH 再次可达，但 Tailnet 状态仍为 `NeedsLogin`、`Online=false`，等待设备批准。最新 panic 摘要为 watchdogd 93 秒无 checkin，并伴随 compressor segments 100%、100 个 swapfiles、swap LOW；与前次 WindowServer watchdog 一样有资源压力相关读数，但根因仍未证实。Model 盘 UUID 已自动挂载，尚无推理服务；Time Machine 未设目标。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 21:44。



**2026-12-05 20:08 CST：**M4 权威维护检查刷新为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、`inventory=OK`、`snapshot=FRESH`。已建立[全舰队中枢/身份/网络兜底蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md)；各类实机切换仍按回执和阶段闸逐台执行。



**2026-12-05 19:44 CST：网络中枢与运维中枢交叉读数。** A `unit-ops-01` 与 B `unit-net-01` 的 CoreDNS 服务均 active；从 MBP 对两个 Tailnet DNS 地址分别做 UDP 与 TCP 查询，A/B 都把 `ops.remote.svc.unit.internal` 返回到 B `100.127.82.84`。A 的 `:9443` 仍仅监听 LAN `192.168.77.31`，B 的 Nginx `:9443` 监听 `0.0.0.0`。结论仍是双 DNS 应答、B 单业务后端；未发生故障接管。M4 正式维护读数 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、库存 `OK`、快照 `FRESH`。M4 AC `autorestart=1` 已读回。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 19:44。



**2026-12-05 19:42 CST：最新 M4 快照与 128G Studio 服务状态复核。** M4 原生维护快照仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、`inventory=OK`、`snapshot=FRESH`。从 MBP 的 `unit-mac-04-tb` 读取：Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载；Tailnet `Online=false`、`:4000` 无监听，且没有 `gui/501` 登录域。04 现有 `com.local.work-agent.studio-omlx` 启动脚本只允许用户目录内部模型并只绑定 `127.0.0.1:8000`，不是外置 `/Volumes/Model` 的远端推理入口。不能把现有 LaunchAgent 直接改成系统服务并宣称 Model 盘已提供服务；要先对齐目标模型、服务绑定、鉴权与访问者，再做单独 shadow/回滚验收。完整读数见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 19:42 记录。



**2026-12-05 19:40 CST：四台单位 Mac 的 Thunderbolt 管理备用链已在 MBP 固化为 SSH 别名并实连验收。** MBP `~/.ssh/config` 新增 `unit-mac-01-tb` 至 `unit-mac-04-tb`，统一经 M4 `unit-mac-03` 跳转到 `10.251.247.1–.4`；逐台严格校验既有 LAN 主机密钥并读回正确主机名/账号。原配置已备份为 `~/.ssh/config.pre-unit-mac-thunderbolt-20261205`。这条链与 `.77` 有线地址分离，桥上 ICMP 丢包，SSH/TCP 才是验收面；地址持久性和登录窗口冷启动恢复仍未验，暂作备用管理通道。



04 现读：FileVault Off、AC `autorestart=1`、Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载；Wi-Fi `en1=192.168.1.75` 与有线 `en0=192.168.77.204` 分别绑定源地址访问 Tailscale 控制面均获 HTTP 302，证明两条当前出网路径可用，但没有做拔线自动切换测试。04 GUI Tailscale 没有登录前进程/CLI daemon，Tailnet 仍不可达；Thunderbolt SSH 是现有救援通道。不要远程卸载/替换 Tailscale App 或重启。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 19:38–19:40 记录。Fleet Ops `inventory/hosts.toml` 当前有他人未提交更改，桥地址尚未写入其 SSOT；合并前先由该仓 owner 审核，勿手改生成物。



**2026-12-05 19:24 CST：中枢与全舰队现读未显示状态变化。** M4 原生维护快照仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，库存 `OK`、快照 `FRESH`。A `unit-ops-01` 与 B `unit-net-01` 的专用 DNS pilot 均 active，UDP/TCP 53 监听各自 Tailnet IP；A 的专用 HTTPS standby active 但只监听 LAN `.31:9443`，B 的 Nginx active 且监听 `0.0.0.0:9443`。这只是入口/监听状态，尚未验证本轮 TLS 信任或故障切换，业务 DNS 仍需独立确认后端指向与健康接管。当前人员组与跨设备账号矩阵也未完成，不能以设备可达或 host 标签代替人员授权。



**2026-12-05 19:23 CST：单位 Mac 的自动复电设置已补齐可远程两台。** 从 MBP 新鲜严格 SSH 读回，01/02/03 在线、04 本轮不可达。01、02 的 AC `autorestart` 实测原为 0；已分别执行 `sudo pmset -a autorestart 1` 并再次读回 `AC Power: autorestart 1`。03 的 AC 设置仍待现场管理员 sudo；04 上次已设置为 1，但本轮不可达、需复验。01/02 FileVault Off、03 On。Tailscale 方面 02/03 已有 system LaunchDaemon，02 的 launchd 状态 active；01 仍是 GUI App、无 Homebrew `tailscaled`。04 状态未知。没有重启或切换客户端；01/04 的跨变体迁移仍需现场按官方顺序逐台做，02/03 需登录窗口冷启动验收。CLI-only Tailscale 可登录前启动，但不绕过 FileVault，也不会自动启动依赖 GUI 会话的 oMLX/用户级调度。



**2026-12-05 19:17 CST：128G Studio Model 盘已加入登录前自动挂载。** 04 上部署 `com.work-agent.model-volume-mount` LaunchDaemon，按 Model 的 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 定位；开机执行并每 60 秒重试，卷已挂载时不做操作，物理盘尚未出现时安全退出。plist `plutil -lint` 通过，launchd 显示已加载，kickstart 后最近退出码 0；只做挂载，不更改盘数据或 TimeMachine。04 的 AC `autorestart` 已由 0 改为 1 并读回。01/04 Tailscale GUI→CLI-only 切换尚需现场按官方步骤逐台完成，FileVault 解锁仍是单独前置。



**2026-12-05 19:14 CST：128G Studio 断电恢复已启用；单位 Mac 的 Tailscale CLI-only 迁移仍需现场分阶段完成。** 经 M4 LAN SSH 跳转在 04 执行 `sudo pmset -a autorestart 1`，随后读回 AC `autorestart=1`。04 当前可经 LAN 管理，Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载、未加密；这只处理断电复电，不修复 WindowServer panic 本身。01/04 仍运行图形版 Tailscale，CLI-only Homebrew daemon 未安装；02/03 已有系统级 CLI-only daemon。官方要求跨变体先移除图形 App、清空废纸篓、重启后再装 CLI-only，因此保留现场逐台切换，不远程先删 App。FileVault 仍开启，启动盘解锁需另行演练。当前未重启任何机器。



**2026-12-05 19:07 CST：网络中枢 A 的备用入口仅在单位 LAN 有效，Tailscale 侧尚未接管。** 只读复查确认 A `unit-ops-01` 的 CoreDNS systemd 服务 active，并监听 Tailnet `100.111.221.105:53`；B 同样提供 DNS。两份 zone 中 `ops.remote.svc.unit.internal` 仍解析到 B `100.127.82.84`，无健康切换。A 的 Nginx standby 监听 `192.168.77.31:9443`，从 M4 `.203` 经 LAN 访问 `/healthz`、`/readyz` 均 200（用 `curl -k`，仅证明 HTTP 端点响应）；普通 TLS 因自签证书失败。A 的 9443 未监听 Tailnet IP，MBP 从 Tailnet 不能连接；B 9443 可应答但标准 TLS 同样因自签证书失败。故现在是双 DNS / 单业务后端，A 的 standby 不是 Tailnet 上可用的故障切换入口。本轮没有改 DNS、Nginx、证书或 ACL。



**2026-12-05 19:02 CST：04 的 Model 盘已在 LAN SSH 会话下恢复读写挂载。** 复测仍经 M4 跳转可登录；机器运行约 6 分钟，唯一可见会话是来自 `192.168.77.203` 的 SSH，`/dev/console=root`，没有 `gui/501` 用户域。Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 正常读写挂载于 `/Volumes/Model`，约 993 GiB 可用；oMLX 文件树存在，但 GUI LaunchAgent 未加载，`:4000`/`:8000` 均无服务。盘已恢复可读写，但自动挂载和无登录服务恢复仍未解决。TimeMachine 保持未挂载、未配置。没有启动推理或修改启动配置。



**2026-12-05 19:00 CST：128G Studio 发生 watchdog 自动重启，当前停在登录窗口。** MBP 经 `unit-mac-03` 的 LAN SSH 跳转可登录 04；`uptime` 为约 2 分钟、`/dev/console=root`、`who=0 users`，FileVault On。18:57 的 ResetCounter 记录 `Boot faults: wdog,reset_in_1`、`Boot failure count: 0`，与先前 WindowServer watchdog panic 一致支持这是 watchdog 重启；具体 WindowServer 根因仍待日志分析。AC `autorestart=0`。两块外置 APFS 盘均被识别但未自动挂载：Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，TimeMachine UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`。我将 Model 以只读方式临时挂载核对后已卸载恢复原状态；未触碰 TimeMachine 内容。此时 oMLX LaunchAgent/端口均未运行，符合没有用户会话时 GUI 域服务未启动的现象。LAN 恢复链可用，Tailnet 仍不可达。



**2026-12-05 18:56 CST：四台单位 Mac 启动兜底现读。** MBP 以 SSH 读取到 01–04 均有 `xiamingxing` 控制台会话；AC `autorestart=1` 的是 01/02/03，04 仍为 `0`（另见 `autorestartatconnect`，它不是断电恢复设置）。02/03 有运行中的 Tailscale CLI 系统 LaunchDaemon；01/04 仍依赖图形 App，04 当前 Tailnet SSH 不可达。01–03 的 Wi-Fi 电源均为 On，但系统报告未关联无线网络，因此不能当成可用备用链路；有 IPv4 地址也不等于验证了独立上游。尚未迁移客户端、改网序或重启。CLI-only 跨变体要先有现场恢复和重新认证安排，按官方流程逐台操作，不能远程批量切换。



**2026-12-05 18:53 CST：128G Studio oMLX 端口读法已纠正。** 对 `unit-mac-04` 的 `127.0.0.1:4000`，`lsof` 和 `netstat`（经 `sh`）都确认监听，`nc` 可建立 TCP；网关 `/`、`/health/liveliness`、`/health/readiness` 均返回 200。此前 `/health` 超时是路径不匹配，不能据此判定服务故障。系统 App 的 `:8000/health` 也返回 200，匿名 `/v1/models` 返回 401（符合鉴权要求）；本轮没有发起真实模型推理，因此推理能力仍待单独验收。



**2026-12-05 18:48 CST：M4 运维采集器仍依赖图形用户域。** 严格 SSH 读回 `unit-mac-03`：`/dev/console=xiamingxing`，`com.fleetops.cycle` 位于 `gui/502`，plist 是 300 秒 `StartInterval` LaunchAgent；累计运行 298 次、最近退出码 0，维护快照 mtime 为 18:46:49 CST。LaunchAgent 当前 `not running` 是周期任务空闲态，不能单独判故障。由于本机仍有用户会话，此次不能证明登录窗口时仍有采集；也没有并行启动第二个写入方。下一步须在受控维护窗将同一写入方迁移到系统 LaunchDaemon，并做停留登录窗口的实测。未改调度配置。



**2026-12-05 18:47 CST：网络与存储中枢现读仍有明确单点。** MBP 到 A `unit-ops-01` 与 B `unit-net-01` 的 Tailnet ping 均成功且走公网直连；A/B DNS 的 UDP、TCP 查询及 MBP 原生解析仍统一将服务域指向 B `100.127.82.84`。B `:9443/healthz` 的标准 HTTPS 校验仍失败（自签证书），未验证 A 接管。128G Studio Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载、SMART `Verified`，可用约 1.07 TB；Time Machine 仍无已配置目标，Studio `autorestart=0`。本轮只读，无网络、证书、磁盘、备份或电源配置变更。



**2026-12-05 18:44 CST：正式维护快照已从 M4 原生采集端复核。** 经严格 SSH 在 `unit-mac-03` 上运行 Fleet Ops `maintenance_check.py --summary`，结果为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，`inventory=OK`、`snapshot=FRESH`。同一工具在 MBP 本地运行返回 `PENDING=38` 且全部无维护回执，这是本机作用域的读数，不是 M4 正式维护状态；两者不可合并。暂未修改机器、ACL、账号、DNS、卷或调度配置。



**2026-12-05 18:39 CST：128G Studio 恢复在线，Model/oMLX 可应答，Mac 无登录冷启动仍未验收。** MBP 严格 SSH 复核 04：`Model`（UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`）与 `TimeMachine` 都已挂载，oMLX LaunchAgent/进程存在，回环 health 200、匿名模型列表 401；真实模型加载/推理及 TimeMachine 首备未证明。FileVault On、`autorestart=0`。四台单位 Mac 中 02/03 已有运行中的 CLI-only 系统 daemon，但都仍处于登录用户会话；01/04 仍为 GUI Tailscale App。未远程切换或重启。现场应先逐台验 02/03 登录窗口冷启动，再在保留 LAN SSH 恢复链下单台切换 01/04，最后启用并验收 04 断电自动恢复。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 18:39 小节。



**2026-12-05 18:31 CST：Tailscale 标签已广泛落地，人员组与服务 VIP 尚未落地。** 现役控制面只读复核为 28 台获准设备、25 台有标签、10 个 tag owner、25 条 grants；具名人员组与 VIP Services 均为 0，未发现通配 grant。M6 `mini-home-01` 已报告双栈默认路由；`unit-mac-04` 离线。ACL 自 12 月 4 日后已有变化，旧候选不适用；观察凭据没有 `users:read`，具体成员名册不可判。没有改 ACL。详见中枢实施账 18:31 小节。



**2026-12-05 18:28 CST：MBP 家庭有线与 Wi-Fi 都能到网关。** 默认路由走有线 `en7`；有线和 Wi-Fi 各自定源 ping 网关均无丢包，有线 RTT 约 3–5ms、Wi-Fi 约 19–22ms。`AX88179A` 仍有单位静态地址配置但当前适配器缺席；保留它作为单位 LAN 恢复配置，未改服务顺序。未验证拔线自动切换或外网连续性。详见中枢实施账 18:28 小节。



**2026-12-05 18:27 CST：A/B DNS 双点在线，但业务仍单点。** A/B 尾网可达，两个 DNS 服务的 UDP/TCP 查询与 MBP 原生解析都返回 B 地址 `100.127.82.84`；B 健康端点业务层 HTTP 200，但标准 TLS 校验因自签证书失败。DNS 双点不能接管 B 的业务故障；后续先修受信 HTTPS，再验 A 的业务副本/入口，之后再做服务级健康切换。详见中枢实施账 18:27 小节。本轮只读，无 DNS/ACL/证书/Nginx 变更。



**2026-12-05 18:21 CST：单位 Mac CLI-only Tailscale 现场顺序已准备。** 当前 01 仍是图形版；02/03 已有系统 LaunchDaemon 且 Tailnet 在线，但都尚未验证停在登录窗口的冷启动；04 仍离线。到单位后先 02，再切换并验收 01，最后重启验收 M4 03 并刷新权威维护快照。02/03 不重复安装；01 切换前要留 LAN SSH 恢复路、管理员交互认证及重新尾网授权。FileVault On 的机器仍须独立解决启动盘解锁，CLI-only 不能绕过 FileVault。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 18:21 小节。此轮没有在 Mac 上安装、卸载或重启。



**2026-12-05 18:15 CST：单位 Mac 无登录冷启动验收仍待现场逐台完成。** MBP 复测 01/02/03 的 `/dev/console` 所属用户都为 `xiamingxing`，所以它们当前在用户会话内；02/03 的 tailscaled/LaunchDaemon 当前活着，但这还不是停在 loginwindow 的冷启动验收。Tailscale 官方 CLI-only 变体确实无 GUI、可在登录前运行，但不会自动更新；从现有 App 切换需先移除 App、清空废纸篓、重启，再装另一变体。故不在远程会话中一键卸载/重启：01 先保留 GUI 现役，等单机维护窗做两阶段切换并重新登录尾网；02/03 不重复安装，只在用户现场逐台重启并停在登录窗口验证；03 是 Fleet Ops 权威采集器，最后做重启验收。04 仍离线且 SSH key 不匹配，现场修复账号后再核对 FileVault。Apple 文档指出 Apple Silicon/macOS 26+ 可在 Remote Login 开启且网络可用时 SSH 解锁 FileVault，作为后续可实测的恢复路线；本轮未更改任何 Mac。参考：[Tailscale macOS variants](https://tailscale.com/docs/concepts/macos-variants)、[Apple FileVault SSH unlock](https://support.apple.com/guide/deployment/dep82064ec40/1/web/1.0)。



**2026-12-05 18:09 CST：单位 4 台 Mac 的 Tailscale 启动形态已逐台盘清。** 从 MBP 严格主机密钥 SSH 读取：`unit-mac-01` macOS 27.0.1、FileVault Off，运行 `/Applications/Tailscale.app` 图形客户端，LAN `.202`；`unit-mac-02` macOS 27.2、FileVault On，应用包不存在，`/Library/LaunchDaemons/sh.brew.tailscale.plist` 的 `RunAtLoad=true` / `KeepAlive=true`，`tailscaled` 1.104.5 正在运行，LAN `.200`；M4 `unit-mac-03` macOS 27.0、FileVault On，应用包不存在，`/Library/LaunchDaemons/com.tailscale.tailscaled.plist` 同样 `RunAtLoad=true` / `KeepAlive=true`，`tailscaled` 正在运行，LAN `.203`。这确认 02/03 已是 CLI-only 开机服务，但尚未证实登录窗口冷启动后的真实连通性。04（128G Studio）Tailnet 当前 Offline；经 M4 到 LAN `.204:22` 可收 OpenSSH banner，但 MBP 管理公钥认证失败。下一步只考虑 01 做受控切换、02/03 做重启验收、04 现场先修授权并验证 FileVault 远程恢复，保留逐台回滚和独立 LAN 通道。



**2026-12-05 18:00 CST：M4 权威维护账刷新，04 的维护采样与 SSH 诊断口径出现分层。** 经 MBP 严格 SSH 到 `unit-mac-03` 重跑 Fleet Ops `maintenance_check.py --json`，`inventory=OK`、`snapshot=FRESH`、`PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`；全网维护采样中 04 仍为 `NO_ACCESS`，样本年龄约 276 秒。与 17:58 独立探测合并判断：04 的 sshd/经 M4 的 LAN TCP 路径可达，但当前公钥认证失败；维护账目前把这两类状态合成一个 NO_ACCESS，需在后续健康/可观测性设计中分列 `transport_reachable` 与 `auth_accepted`。这次未改 M4 或 04。



**2026-12-05 17:58 CST：128G Studio 的 LAN SSH 已经通过 M4 中继到达，阻塞点是账号认证。** 从 MBP 经 `unit-mac-03` 对 `192.168.77.204:22` 建立严格 SSH TCP 转发，收到 `SSH-2.0-OpenSSH_10.5`，转发退出码 0；随后使用已知 Tailnet 主机密钥别名和 MBP 现有公钥尝试登录，被目标拒绝 `publickey,password,keyboard-interactive`。因此这次可以排除“网线/交换链路完全不通”和“sshd 未监听”，但不能远程恢复目标账号授权；周一在目标桌面登录后补装/核验管理公钥，再复测 LAN 与 Tailnet。没有改动 04。



**2026-12-05 17:50 CST：追加尾网路径复测确认核心节点可直连。** 对 NAS 与 i9 将 `tailscale ping` 扩展到最多 10 次后，两台都先经 `DERP(bjc)`，随后切换为直连；严格 SSH 均成功。结合 17:49 对 A/B/M4 的测量，当前 MBP 到 A/B/M4/NAS/i9 的尾网管理均可建立直连，DERP 可作建链初始路径。该结果不代表单位 WAN/备用网卡断链后的物理回切。



**2026-12-05 17:45 CST：最新权威维护快照确认关键节点在线，04 仍无法 SSH。** 从 MBP 运行 M4 `unit-mac-03` 上正式 Fleet 维护检查，快照年龄约 35 秒，`PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`；A/B、i9、NAS、三台 PVE、bot 池和其他多数关键资产样本为 `UP`。`unit-mac-04` 样本为 `NO_ACCESS`，随后从 MBP 直连尾网地址 `100.73.85.45:22` 也超时。在线样本不等于完成加固验收；04 需周一现场恢复后处理。



**2026-12-05 17:43 CST：NAS 备份 daemon 是 UGOS 包管理服务，但周期作业仍待从管理面核验。** M4 只读查看 NAS：`syncbackup_serv` 进程已运行约 3 天 7 小时，systemd 状态为 active/running、UnitFileState `disabled`；同时存在 UGOS 包路径 `/var/lib/ugb/com.ugreen.syncbackup` 与 `init.d` 启动入口，systemd 定时器中未见备份作业。由此不能把 `disabled` 单独解释成服务故障，也不能证明有计划任务或有效备份；需在 UGOS 备份应用看任务列表/最近运行/保留策略，再选小样本恢复。没有读取包配置正文、改任务或写入 NAS 数据。



**2026-12-05 17:43 CST：128G Studio 仍无访问。** M4 正式维护账再次返回 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、库存有效、快照新鲜；`unit-mac-04` 最新网络样本 `NO_ACCESS`（约 208 秒前），管理访问仍 PENDING。Model、oMLX、FileVault、断电恢复和 TimeMachine 配置当前都不能远程安全验收或修改，留待现场恢复管理链。



**2026-12-05 17:37 CST：M4 最新权威快照仍将 128G Studio 判为无访问。** 在 M4 `unit-mac-03` 严格 SSH 运行正式维护检查：库存有效、快照新鲜，`PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`；`unit-mac-04` 最近样本为 `NO_ACCESS`（约 303 秒前），其身份/服务/监控及备份条目是历史回执，管理访问、网络性能与更新仍未验收。因此本周末不能远程做 04 的 FileVault、自动开机、Model/oMLX 或 Time Machine 变更，周一现场先恢复管理链。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



**2026-12-05 17:36 CST：bd-bj Fleet 快照已完成独立读回和隔离恢复演练。** M4 `unit-mac-03` 与 bd-bj 接收端文件 SHA-256 一致（`926e9fa01970d88cb15ac072a2f29f202828bc54946dcf5025a9005d024ee587`，78,108 字节）；将远端副本读入临时目录、保留 mtime 后运行 Fleet Ops 维护检查，结果 `inventory=OK snapshot=FRESH`，临时目录已自动清理。隔离目录没有维护回执，因此 `PENDING=37` 是预期，不代表权威 M4 的账发生变化；M4 现役检查仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、快照新鲜。此次证明副本可读且可被检查器恢复使用，不证明 bd-bj 会接管采集或提供完整配置/回执灾备。详情见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



**2026-12-05 17:30 CST：NAS 阵列在线，备份计划仍未验证。** 经 M4 对 NAS 只读复核：RAID5 为 `[4/4] [UUUU]`，11TB Btrfs 数据卷挂载、使用 41GB；13TB USB ext4 盘挂载、仅使用约 2.1MB。Samba、NFS、`syncbackup_serv` 当前 active，但该 systemd unit disabled，systemd timers 未见备份计划。此状态不能证明备份在定期运行或可恢复；须查 UGOS 计划并做抽样恢复。没有改 NAS 配置或写数据。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



**2026-12-05 17:26 CST：A/B 私有 DNS 双点实测通过，B HTTPS 信任未通过。** 从尾网允许客户端 M6 分别用 UDP/TCP 查询 A `100.111.221.105` 与 B `100.127.82.84`，两边均权威回答 `ops.remote.svc.unit.internal → 100.127.82.84`；M6 macOS 原生解析也返回该地址。M4 地址 `100.93.88.38` 查询 B 得到 `REFUSED`，与 B 只允许登记来源的 ACL 一致，不是 DNS 故障。B `:9443/healthz` 可返回业务 200（跳过 TLS 验证时），标准 curl 因自签名证书失败（verify 18）；证书 SAN 匹配服务名，问题在信任链。物理备用口仍无载波。详情见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



**2026-12-05 17:19 CST：订正 M4 SSH 认证依赖结论。** 只读核对 `tools/collect.py` 发现固定观察 SSH 显式设置 `IdentityAgent=none`，身份从状态目录 profile 指定的密钥文件读取；因此虽 launchd 环境存在 `SSH_AUTH_SOCK`，不能据此说采集认证依赖 GUI SSH agent。剩余迁移风险是用户态 profile/私钥路径与权限、`HOME`/PATH、`uv` 及通知步骤，仍需影子验证。无 GUI 登录的迁移策略已补入 M4 维护手册；现役 LaunchAgent 未变更。



**2026-12-05 17:15 CST 历史初判已由 17:19 证据订正。** M4 `com.fleetops.cycle` 位于 `gui/502`，环境中虽有 `SSH_AUTH_SOCK`，但固定观察 SSH 显式禁用 agent 并读取 profile 指定密钥文件。真正未验证的是系统域能否安全读取 profile/密钥、用户态 `uv` 与通知/状态路径；不能因此直接复制 LaunchDaemon 或启动第二写方。见下方 17:19 订正及[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



**2026-12-05 17:12 CST：修订 Fleet Ops 维护查询手册。** 权威 M4 `unit-mac-03` 的维护检查入口已写入 `fleet-ops/docs/RUNBOOK-machine-maintenance.md`；手册明确状态由运行主机本地读取、M6 旧快照不可代替 M4 权威状态，并补全回执与验收规则。新命令实跑成功，仍为 `PASS=0 / PENDING=23 / BLOCKED=14`。M4 `main` 只有此文档未提交变更，未改现役服务；owner 审阅/提交仍待办。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



**2026-12-05 17:08 CST：M4 采集仍依赖图形登录，副本有写入确认但未验恢复。** `unit-mac-03` 的 300 秒 `com.fleetops.cycle` 在 `gui/502`；17:05 M4 维护检查仍是 `PASS=0 / PENDING=23 / BLOCKED=14`，快照新鲜。MBP 文件与 M4 同摘要，bd-bj 返回同摘要 `PUBLISHED`，但未远端读回/恢复。不要迁移现役任务或启动重复采集器；system 域迁移要先拆依赖并做登录窗口冷启动与回滚验收。完整证据见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



**2026-12-05 17:00 CST：M4 状态快照三处副本摘要一致。** M4 16:59:41 快照经受限 SSH 写入器获 bd-bj `PUBLISHED` 回执；MBP 每 60 秒同步后与 M4 文件 SHA-256 相同。当前 M4、MBP HawkUI 镜像、bd-bj 接收回执三处对应同一摘要。云端只有写入确认，尚无独立读回/恢复演练；副本可保留最后状态，不会在 M4 故障时自动接管采集。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



**2026-12-05 16:57 CST：MBP HawkUI 数据链已核实。** MBP 的 HawkUI 正在 `127.0.0.1:3000` 提供服务；系统 LaunchDaemon `com.fleetops.sync` 每 60 秒从 hub `unit-mac-03` 同步，最近状态为 `SUCCESS`，M4/MBP 快照 SHA-256 一致，采集器字段为 `unit-mac-03`。所以 MBP 看板当前使用 M4 的权威采集结果；M6 本地旧快照只是 M6 的维护检查问题，不能据此说 HawkUI 旧。M4 仍是新鲜度单点；界面 `age_s/stale` 必须作为 M4 离线时的过期标记。未改配置。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



**2026-12-05 16:55 CST：M6 已能查询 M4 权威维护快照。** 从 `mini-home-01` 经严格 SSH 到 `unit-mac-03` 执行只读维护检查，实测快照新鲜、样本约 31 秒，`PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`；04 仍 `NO_ACCESS`。可在 M6 运行：`ssh -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=yes unit-mac-03 'cd ~/Project/fleet-ops && /opt/homebrew/bin/uv run --offline --script tools/maintenance_check.py'`。M6 可作入口、M4 作数据权威端；这不代表 M6 本地 HawkUI/SwiftBar 已切源。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



**2026-12-05 16:50 CST：Fleet Ops 权威采集源复核。** M4 `unit-mac-03` 的 `com.fleetops.cycle` 正常按 300 秒周期运行，最新状态文件 16:48 更新；在 M4 运行维护检查为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、库存有效、快照新鲜，128G `unit-mac-04` 仍为 `NO_ACCESS`。在 M6 `mini-home-01` 跑同一检查会读到 M6 自己约 43.8 小时前的本地快照并报 `STALE`，不代表 M4 采集器停了。正式维护检查请在 M4 上运行；跨机看板需标明来源和生成时间。未改调度或写维护回执。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



**2026-12-05 16:02 CST：128G Studio 重启后管理恢复。** MBP Tailscale 后端为 `Running`，`unit-mac-04`（Tailnet `100.73.85.45`）离线，最近在线 15:30 CST，SSH 超时；目前不能远程安全切启动形态或重启。macOS 图形版 Tailscale 依赖用户登录；官方 CLI-only `tailscaled` 可登录前运行，但需要现场受控迁移并保留回滚。周一现场先核实系统/FileVault/Remote Login/Tailscale 启动域，启用并复核 AC `autorestart=1`，演练预启动 SSH 解锁；只有确需登录窗口 Tailnet 时再评估 CLI-only 迁移。FileVault 保持开启、不启用自动登录，Model/TimeMachine 盘不动。细节与官方参考见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。

**2026-12-05 16:06 CST：全舰队维护与 Tailnet 现读。** M4 正式检查为 `PASS=0 / PENDING=23 / BLOCKED=14`，库存有效、采样新鲜。04 当前 `NO_ACCESS`；其 PASS 项是较早回执，不代表今天在线。MBP Tailscale 读到 25 个 peers、23 个已打设备 Tag；人员组、KeyExpiry 和 ACL 收敛仍未由此证明。M4 可继续做只读全网筛查；04 目前仍需周一现场。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



## 当前运维接续（2026-12-02）



2026-12-02 单位现场网络兜底、账号与三中枢投产实测详见[舰队网络兜底、账号与各中枢投产验收](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)及[两台 235H 单位接线与交接](superpowers/plans/2026-11-27-235h-office-cutover-handoff.md)；全网优化总方案（含 8 台 VPS 实跑图谱、DERP 迁移、28 节点 KeyExpiry 倒排与 W1–W6 实施路线）见[全舰队网络体系 V6.3 优化规划与实施方案](2026-12-02-FLEET-NETWORK-OPTIMIZATION-PLAN.md)。当日核心实证：A（`unit-ops-01`）固定网口 `.77.31` 验收通过并完成主备口永久 MAC 绑定与 Netplan 有线导出，M6 正式归档扩充至 A 145 项 / B 24 项；B（`unit-net-01`）完成 Nginx 恢复策略、闲置 LXD 禁用及反向 DNS 停机演练（A 实际接管）；i9（`unit-node-04`）装回 2TB 后经 MAC 匹配 Netplan 恢复有线 DHCP `.77.215` 与 Tailnet worker 健康，离线恢复包已同步 MBP 与 M6；MBP 的 `fleet-ops-summary` 与 HawkUI 服务健康区已上线 B HTTPS → A SSH → M6 SSH 顺序回退；UM870 CT 110 已启用每日 00:45 独立 PBS 快照并完成原生非特权容器还原验收。待决与后续窗口：单位 Studio LAN 地址口径裁定、飞鱼星 LAN DNS 补登与多 WAN 切换、A 免密 `sudo` 物理控制台收口、i9 独立热点备用链路及 Tailnet ACL 从通配收紧。



**单位 Mac 登录依赖复核（2026-12-05 15:57 CST）：**`unit-mac-03` 当前 Fleet Ops 周期采集器 `com.fleetops.cycle` 位于用户 `LaunchAgents`，重启停在登录窗口时不能假定采集会运行；`unit-mac-01/02` 的 oMLX 与健康 plist 位于系统 `LaunchDaemons` 且 `RunAtLoad=true`，配置可不等图形登录启动，但锁屏后端口/模型就绪未验。`unit-mac-04` 当前 SSH 不可用，启动域未核实。FileVault 仍保持开启，不以自动登录替代；恢复后优先设计 M4 采集器的守护进程迁移和 Studio 无头启动演练。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



**最新接续（2026-12-05 15:46 CST）：**M4 `unit-mac-03` 仍是实际 Fleet Ops 周期采集端：维护账 `PASS=0 / PENDING=23 / BLOCKED=14`、库存有效、快照新鲜，`com.fleetops.cycle` 已加载。Fleet Ops 维护手册仍指向 `control-01`，但该别名解析为 `mini-home-01` 且没有该采集器；其仓工作树有大量未提交改动并落后远端 13 个提交，本轮未改动。128G Studio `.204` 的 LAN 可达、SSH 公钥登录被拒；暂不可判 FileVault/登录状态。详见上述[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



**FileVault 恢复路径补充（2026-12-05 14:46 CST）：**Apple 芯片 Mac 在 macOS 26+、Remote Login 预先启用且重启后网络可用时，支持通过 SSH 解锁 FileVault；`unit-mac-04` 当前版本与解锁前网络尚未核实，当前 Tailnet 离线且 SSH 超时，不能假定远程解锁已可用，也不能断言一定要本人到场。恢复后先做受信任 LAN 上锁定状态的受控 SSH 解锁演练，再核验 Tailscale、Model 卷与网关；自动断电启动和 UPS 分别改善复电开机与供电连续性，不能替代磁盘解锁。细节见上述中枢实施账。



**最新 FileVault 远程恢复复测（2026-12-05 14:56 CST）：**MBP Tailscale 后端正常，但 `unit-mac-04` 仍离线，最后在线时间 14:02 CST。现无法区分 FileVault 锁屏、系统未启动、供电或物理网络故障；不能承诺当前可远程恢复，也不能推断必定要到场。恢复后分开核验断电自动开机、锁屏时 LAN 可达、SSH FileVault 解锁、登录后服务恢复；完成受监看解锁演练前，现场处理仍是兜底。详见中枢实施账。



**M4 全网维护账复测（2026-12-05 14:57 CST）：**在 `unit-mac-03` 权威账主机上的最新只读检查仍是 `PASS=0 / PENDING=23 / BLOCKED=14`，库存有效、快照新鲜；`unit-mac-04` 仍 `NO_ACCESS`。多台 Bot 虽有 `UP` 样本，管理访问仍被阻断；在线不等于账号已准入。下一步优先做已在线节点的具名账号/管理访问验收，再逐个处理 NAS 回执、网络性能与恢复项。细节见中枢实施账。



**Tailnet 只读策略审计（2026-12-05 14:43 CST）：**官方 API 快照读取到 25 条 Grants、无 `groups` 定义，且 `autogroup:admin → * / ip:*` 权限范围宽；设备 Tag 是机器角色，不等于人员分组。生产 ACL 暂未修改，需先核对成员/MFA/设备归属、完成允许与拒绝用例和独立恢复验证，再逐步收窄通配规则。`dns-split` 保留 A/B 两个 CoreDNS 地址；独立 nameserver 列表为空需按 API schema 解释后再判断。详见中枢实施账。



**账号治理增量（2026-12-05 14:53 CST）：**PVE 四节点 `unit-hv-01` 至 `unit-hv-04` 的 `xiamingxing-audit@pve` 均通过 HTTPS 权限边界验收：匿名 `401`、节点状态 `200`、系统日志 `403`。新增目标账号矩阵，区分 Tailnet 人员组候选、机器 Tag、本机管理员、服务身份和应急账号；除 PVE 本地 `fleet-auditors` 外，Tailnet 人员组尚未创建或分配。独立复核 5 项事实通过。详见中枢实施账。



**i9 账号修复（2026-12-05 14:27 CST）：**M4 经严格 SSH 读取单位域 19 个带管理别名的在役/可选节点，17 台可读；128G Studio 当前不可达。i9 `unit-node-04` 上已有 `ops` 账号已加入 Ubuntu `sudo` 组，新进程组列表、有效权限查询与 sudoers 语法均核验通过；旧 ops 会话需重新登录。Root SSH 保留作独立恢复路径，详见中枢实施账。



**网络预检复验（2026-12-05 14:36 CST）：**将已退役的 `control-01` 摘要来源改为当前正式维护账主机 `unit-mac-03` 后，家庭侧只读预检的 DNS、B HTTPS 新鲜摘要及 A/B Tailnet SSH 均通过；整体验收仍为 false，仅因当前家庭网络无法验证单位路由器及 LAN SSH。该报告不能用来宣称单位 LAN 备援已验，也不能将其误报为 DNS/记忆服务故障。对应代码验证：现场摘要判据和负向测试已更新，专用 235H 预检 22 项通过。



**Bot 账号与 worker 权限基线（2026-12-05 15:09 CST）：**MBP 严格 SSH 只读盘点 bots 01–08 为 8/8 可达，root SSH 密钥集合一致。具名 `ops` 账号只在 bot-01 试点通过；bots 02–08 均未安装 sudo，批次预检因此中止且无账号/文件残留。活跃 worker.service 仅在 bot-01–04、bot-06，均以 root 运行；bot-05/07/08 不属于当前 worker.service 运行集合。不得将 bot-01 试点等同全池账号治理完成；后续先做 rootless worker 影子验证与恢复路径核验，再逐台部署。详见上述[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



**Worker 入站与任务执行风险复核（2026-12-05 15:13 CST）：**5 台 active Bot 现场均在 `0.0.0.0:8080` 监听、nftables INPUT 默认 ACCEPT；`/health` 显示 HMAC/租约/域/目标主机等守卫开启，当前 `running=0 / queued=0`。仓内正式派工端目前只向两台 PVE VM 发送任务，离线代码扫描未发现 Bot 客户端，但不能排除仓外调用方。通过 HMAC 与任务守卫的请求仍可指定 Python/shell/Node 命令；服务 root 运行，因此需先查明密钥持有者和实际调用源，再分批限制入站、降权和改用固定任务入口。上游 ACL 未核实，不能宣称公网可达；也不得盲目封端口。详见中枢实施账。



**128G Studio 与 Model/TimeMachine 盘（2026-12-05 15:20 CST）：**`unit-mac-04` 已在线，LAN `.204` 与 Tailnet SSH 可达；2TB Model 卷已挂载，oMLX 程序、模型目录均在 `/Volumes/Model/omlx`，健康检查 HTTP 200，但 `loaded_count=0`，还未证明加载或推理。1TB TimeMachine 卷已挂载、SMART Verified，但 `tmutil destinationinfo` 无备份目标。下一步是通过受支持入口完成一次模型加载/推理，再配置并验证 Time Machine；本轮没有改服务、卷或备份设置。详见中枢实施账。



**Mac 重启与断电恢复（2026-12-05）：**128G Studio 当前 FileVault 为 On、AC 睡眠关闭，但 `autorestart=0`，即断电恢复后自动开机尚未启用；Tailscale system extension 进程当前存在。需将自动开机、计划内授权重启和意外冷启动时的 FileVault 解锁分开设计与验收；不能把关闭 FileVault或自动登录作为默认兜底。本轮只读取，没有改电源、FileVault 或登录设置。详见中枢实施账。



**四台单位 Mac 断电恢复普查（2026-12-05 15:25 CST）：**`unit-mac-01` 至 `unit-mac-04` 均可 SSH；FileVault 状态为 Off/On/On/On，AC `autorestart` 为 1/1/1/0。04 是唯一未启用断电恢复后自动开机的节点。远程 `sudo -n` 要求管理员密码，所以没有改动；ops 可通过交互式 SSH 输入该机管理员密码完成，之后复核。该开机设置不代替 FileVault 解锁。详见中枢实施账。



**单位 Mac Tailscale CLI-only 迁移（2026-12-05 20:28 CST）：**02/03 已运行系统级 `tailscaled`；01/04 的旧 App 已可回滚地移出 `/Applications`，Homebrew CLI 已安装，扩展当前仍活动。卸载扩展命令受 SIP 阻止，未关闭 SIP；01/04 需先现场重启到登录窗口，再经 Thunderbolt SSH 检查扩展是否自然卸载，之后才能启新 daemon 和重新授权 Tailnet 节点。现场只需重启 01/04 并停在登录窗口，不用输入图形账户；若旧扩展仍 active，先停止迁移并恢复 App。四台 Thunderbolt SSH 目前均可达。详见中枢实施账。



**单位 Mac 多路径现读（2026-12-05 20:38 CST）：**四台 Ethernet 默认路由均为 `192.168.77.1`；四台 Wi‑Fi 网关 ping 与强制从 Wi‑Fi 接口访问 Tailscale 控制面均成功。Thunderbolt 管理桥四台均可 SSH；02 USB LAN 当前无 IP。以上证明各备用接口此刻可用，不证明有线失效后自动切换，SSID/上游是否独立也未确认。待登录窗口 Tailscale 验收后，在现场维护窗口逐台做 Ethernet 中断/恢复与 Tailnet 重连测试。详见中枢实施账。



**全舰队维护快照刷新（2026-12-05 20:39 CST）：**在 M4 权威采集端刷新为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，库存有效、快照新鲜，采样约 61 秒。多数纳管节点有 `UP` 样本，但整机维护尚未 PASS；主要缺口是多台 Bot/VM/studio 的管理访问，另外含离线/跳过的可选资产和 VPS 更新阻断。详见中枢实施账与 M4 原始维护输出。



**128G Studio 双 oMLX 运行面（2026-12-05 15:32 CST）：**系统 oMLX App 模型目录在内置盘，当前无已加载模型；Model 盘另有自管 `/Volumes/Model/omlx`，之前读到 11 个模型服务 active，网关只监听本机回环。尝试一条 `coding-fast` 推理后 SSH 中断；MBP 与 `unit-mac-03` 随后都无法连 `unit-mac-04`，原因未知，推理未获成功回执。暂不重发或重启，机器恢复后先查启动时间和服务日志。详见中枢实施账。



**128G Studio LAN 链路更新（2026-12-05 15:35 CST）：**经 `unit-mac-03` 可 ping `.204` 且 TCP 22 建连，SSH 公钥认证被拒；SSH host key 与此前已登记的 Tailnet 指纹一致。故不是已证实掉电，可能处于 FileVault 预启动/锁盘阶段，但尚未看到现场画面。需由 ops 使用交互式 SSH 在本机输入密码尝试解锁；不可在聊天中发送密码。详见中枢实施账。

**128G Studio 远程复测（2026-12-05 15:43 CST）：**通过 M4 中继再次测得 `.204` 两个 ping 成功且 TCP 22 开放；受控 ProxyJump SSH 仍返回 `Permission denied (publickey,password,keyboard-interactive)`。当前能证明 LAN 和 sshd 存活，不能证明 SSH 可解锁或 Model 盘/Omlx 服务已恢复。待用户在本机终端进行交互式认证后，再只读检查启动时间、FileVault、Model 卷、Time Machine 与推理服务。

**Fleet Ops 权威入口交叉核验（2026-12-05 15:46 CST）：**M4 的 `com.fleetops.cycle` 已加载；`control-01` 实际为 `mini-home-01` 且没有该采集器。`RUNBOOK-machine-maintenance.md` 的维护账主机指向已漂移。其工作树有大量共享脏改动，暂不修订/同步；确认由 Fleet Ops 仓 owner 处理前，不写官方维护回执。详见中枢实施账。



**服务登记与健康覆盖（2026-12-05 20:49 CST）：**Fleet Ops 的 `hosts.toml` 已登记 58 条服务端点，通用 DNS/HTTPS 探测代码尚未接入 M4 五分钟周期；当前周期探测 6 个单位工作/PBS 端点，最新只读回执六项均 `UP/VERIFIED`。01/04 尚未完成现场重启后的 CLI-only Tailscale 登录窗口验收，当前保留 Thunderbolt SSH 救援路径。详见中枢实施账与[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md)。



## 较早运维接续（2026-11-26）



两台 235H、UM870 与整个舰队的部署顺序、错峰维护、网络接入和故障验收见[全舰队三中枢实施与验收方案](superpowers/plans/2026-11-26-235h-system-integration-and-commissioning.md)。UM870 的现有 VM、数据卷与独立备份参见[数据中枢实施计划](superpowers/plans/2026-11-26-um870-data-center-commissioning.md)。



两台 235H 的全体系职责、SwiftBar 后端迁移和多标签设计见[运维中枢、网络中枢与节点类型](superpowers/plans/2026-11-26-fleet-centers-and-node-types.md)。



两台 235H 按[设置与入网实施计划](superpowers/plans/2026-11-26-235h-operations-setup.md)推进。先断网认出旧运维主机，再决定第二台保留系统或新装 Ubuntu。



网络加固、三台 PVE 的 LAN/Tailnet 对照、可达主机实测和后续分角色切换顺序见[网络加固与舰队运维核查](superpowers/plans/2026-11-26-network-fleet-hardening.md)。



新机器、服务与算力的 Tailnet 管理、自动发现和准入流程见[新增节点约定](superpowers/plans/2026-11-27-tailnet-dns-and-nginx.md#新设备服务和算力的准入约定)，各角色的指标、日志和任务证据见[可观测性方案](superpowers/plans/2026-11-27-tailnet-dns-and-nginx.md#主机服务和算力的可观测性)。现有采集和首批服务运行中，自动纳管与算力派工按新约定单独试点。



### 新机器、服务与算力的硬性准入约束



- Tailnet 可用时，新机器、DNS、应用、服务入口和算力节点都必须登记稳定资产/服务 ID、负责人、站点、角色、授权来源及可经 Tailnet 验收的管理入口。Tailscale 身份与设备状态是发现和远程控制依据；自报、Webhook、API 发现或 MagicDNS 解析只能建立“候验”记录，不能自动授予访问、发布服务或开放派工。

- 正式纳管须核验 Tailnet 设备身份、SSH 主机密钥或等效硬件身份、清单归属、最小权限、管理可达性及服务健康，再由现有 `fleet-ops` 权威清单登记。DNS、访问策略、探针和面板投影从该权威记录派生；不得另建冲突的资产台账或调度器。

- Tailnet 是跨站身份与管理控制面，不是所有数据都必须走的传输面。同站点存储、备份、模型传输和虚拟机迁移优先使用经登记和性能验收的 LAN 路径；跨站管理、授权服务发现及低带宽观测使用 Tailnet。Tailscale Services / App Connector 仅按业务需要和独立验收启用。

- 节点和服务未登记、身份冲突、权限未验、观测过期或恢复路径未验证时，标记 `PENDING`/`BLOCKED`，不得显示为健康、生产可用或可派工。计划关机、暂时失联、管理面断开、服务未就绪和真实故障分别呈现；保留最近有效读数并显式显示新鲜度与失败原因。

- 可观测记录至少关联稳定资产 ID、服务/任务 ID（适用时）、来源节点、站点、采样时间、传输路径、结果状态与证据引用。统一覆盖身份/链路、主机资源、服务就绪与依赖、任务执行、日志/告警及备份恢复；M6 在正式迁移验收前继续保留既有正式告警写入职责。



详细的自动发现、自报、人工批准、迁移/退役、防重复与可观测字段见[准入与观测实施细则](superpowers/plans/2026-11-27-tailnet-dns-and-nginx.md#新设备服务和算力的准入约定)。自动纳管仍属待试点能力；此条是后续任务的治理约束，不代表自动注册服务已上线。



已有机器补做逐机验收。新增设备登记稳定 ID 后，按 fleet-ops 的 [逐机网络加固与性能验收](../../fleet-ops/docs/RUNBOOK-machine-maintenance.md) 核查并归档回执。每台设备的待验项由原清单自动生成。



## 当前接续入口（2026-11-25）



**2026-12-05 16:16 CST 节点类型台账复核：**从 M4 上 Fleet Ops 权威清单读取 37 个节点、67 个 endpoint，37/37 主机都有一个或多个 `node_types` 标签（compute 13、network 10、bot 10、app 10、ops 7、storage 7、memory 1；多选计数）。唯一 `memory` 标签目前在 `studio-01` / `unit-mac-01`，需结合当前记忆中枢实际服务复核语义。该标签只用于资产分类，不代表 Tailnet ACL、OS 组或服务账号授权。详情见[中枢投产总账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-05-1616-cst-节点类型标签权威清单复核)。



**2026-12-05 16:20 CST Tailnet 账号面复核：**官方只读 API 确认 28 台设备、25 台有 Tag、Tailnet `groups` 为空、Services 发布数为 0；`users:read` 不在观察凭据范围内，用户清单不可读。25 台已打 Tag 节点均关闭 Key Expiry；例外是未打 Tag 的活跃 `mbp`、`tag:client-limited` 的活跃 `mbp-5-rex`、以及 11 月 4 日后未见的旧 `localhost`。现役 ACL ETag 前后相同，本轮未写策略；旧候选已过期。需要先核实人员归属和旧设备退役意图，才适合配置人员组或处理 Key Expiry。详情见[账号复核记录](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-05-1620-cst-tailnet-管理面与账号例外复核)。



**2026-12-05 16:28 CST 在线链路复测：**A/B、M6 可连接；A/B 主网口在线但备用网口均无载波，Wi-Fi 均 DOWN。A 的 Tailnet observer timer 和 LAN standby HTTPS 服务都正常；observer oneshot 显示 inactive 是正常成功退出，通用 `nginx.service` 被 mask，但专用备用 HTTPS 进程仍只监听 A 的 LAN `192.168.77.31:9443`。B 的 DNS/Nginx/Tailscale 服务正常运行，但 MBP 验证 B HTTPS 仍报自签证书（verify 18）。两台 DNS 都把远端名指向 B，尚不构成服务故障转移；04 仍超时。详情见[链路复测](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-05-1628-cst-ab-与家庭-m6-在线链路复测)。



**2026-12-05 16:31 CST NAS 复核：**NAS 在线，11 TiB Btrfs 主卷已挂载，四盘 RAID5 当前 `[4/4] [UUUU]`；12.7 TiB USB ext4 盘也挂载，但可见根目录仅有系统保留/测试目录。Samba、NFS、同步备份服务进程 active；`syncbackup_serv.service` 的 systemd enable 状态是 disabled，需查 UGOS 的真实启动/调度方式。挂载和阵列状态不等于备份已完成或可恢复；下一步要确认 USB 盘用途、备份计划并做恢复样本。详情见[NAS 存储复核](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-05-1631-cst-nas-存储与备份服务在线面复核)。



**2026-12-05 16:31 CST 运维调度器复核：**M4 的 `com.fleetops.cycle` 当前正常产出新鲜快照（16:31:09），但 job 仍在用户 `gui/502` 的 LaunchAgent 域，最近退出码 0、累计 274 次。机器在登录窗口时不能保证调度运行；无图形会话迁移尚未验收，不能退出/重载当前会话去试。详见[调度器运行域复核](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-05-1631-cst-m4-调度器当前运行域复核)。



**2026-12-05 16:32 CST 尾网只读快照：**A 上观察器刚成功刷新（有效期至 17:00）：28 台授权、25 台在线、25 条 grants；Tailnet Services=0、Apps 连接器定义=0、split-DNS 路由=1，策略和设备等均 unchanged。没有写 ACL。人员 roster 仍不可读，因此不能安全落地人员分组。NAS 的 `syncbackup_serv` 是 UGOS 服务端进程，systemd timer 也没有显示用户备份作业；尚需现场在 UGOS 页面确认任务计划与恢复能力。详情见[尾网快照](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-05-1632-cst-尾网观察器新鲜快照)和[NAS复核](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-05-1631-cst-nas-存储与备份服务在线面复核)。



**16:34 CST 新增可达性边界：**128G Studio `unit-mac-04` Tailnet SSH 仍超时。Chrome 虽在运行，但本会话浏览器接入宿主不可用，无法通过管理台取得 Tailnet 成员 roster。周一现场需先恢复 04 管理链路，并通过已登录管理台导出成员/组映射或调整只读观察权限后，再完成账号分组和 04 Model/oMLX 复核；不得用主机名猜组成员，也不要移动/卸载 Model 卷。



**16:41 CST 复测：**M4 正式维护账仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、库存正常且快照新鲜；从 M4 peer 视图确认 04 仍离线，最后在线时间 15:30 CST。该记录刷新了离线时间，不代表 04 或 Model 盘已恢复。详见[16:41在线状态复核](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-05-1641-cst-继续接续前的在线状态复核)。



**16:44 CST 账号权限实读：**A 上 `ops` 拥有 `NOPASSWD:ALL`（`visudo` 检查通过），B 的 `ops` sudo 需交互认证，i9 的 `ops` 可执行完整 sudo。PVE 四节点 `xiamingxing-audit@pve` 均属于 `fleet-auditors`，自定义角色仅为 `Sys.Audit` 且 ACL 限定单节点、不传播。A 的免密全权权限依既有流程需在本机/KVM 经 15 分钟自动回退收敛，本轮未远程改。详情见[账号权限实读](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-05-1644-cst-核心-linux-与-pve-账号权限实读)。



**16:45 CST Bot 账号复核：**Bot-01 至 08 只有 bot-01 存在 `ops` 且在 sudo 组；02–08 没有 `ops`。worker.service 在 01/02/03/04/06 以 root 运行，05/07/08 没有该 unit。没有批量创建全权账号，也没有动 worker；后续按独立运维身份、恢复路径与 rootless 影子验证分批收敛。详见[Bot权限复核](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-05-1645-cst-bot-运维账号与-worker-运行身份复核)。



**16:48 CST i9 Wi-Fi 复核：**三个已填写的备用无线配置仍在 MBP 私有文件，权限 600；未读取或回显口令。i9 有线 `enp3s0` 正常、Wi-Fi `wlo1` DOWN，临时 Wi-Fi 试点和五分钟回退均未运行。只读预检因 MBP 当前不在单位 LAN、连 `.215:22` 超时而停止，没有改配置。回单位后再运行限定来源的预检并演练。详情见[i9 无线复核](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-05-1648-cst-i9-wi-fi-备用链路重验)。



**2026-12-05 16:08 CST 现状校准：** A、B、i9、NAS、四台 PVE 可从 MBP 严格 SSH 到达；128G Studio `unit-mac-04` 仍离线。Fleet Ops fresh 汇总 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`。A/B 主网口共用同一网关，备用网口均无载波；i9 有线 DHCP 可用，Wi-Fi DOWN。两台 DNS 都把远端服务名指向 B；B HTTPS 健康端点返回 200，但 MBP curl 不信任当前自签证书；A standby HTTPS 只绑定 LAN，不能宣称 Tailnet 自动接管。PVE 声明存储 active 只证明 PVE 可见存储，不证明 NAS 业务卷或恢复链健康。128G Model 盘/Omlx 最近成功结果仍是较早读数，04 离线期间保持未知。账号与中枢详细现读、未完成项及周一现场清单见[投产验收总账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-05-1608-cst-网络与中枢在线面复核)；网络决策基线见[网络优化计划](2026-12-02-FLEET-NETWORK-OPTIMIZATION-PLAN.md)。



**21:26 现场更新：飞鱼星单 WAN 与三台 285H 已完成运维基线验证。** WAN1 为唯一上联，LAN1–LAN4 与 T1 同网，新增 `unit-hv-03` 和 `unit-hv-04` 内网 DNS，三台均实测 DNS、外网 HTTPS、签名 APT、PVE 管理和 Tailscale。第三台 `285h-02` 已装 PVE 并改名 `unit-hv-04`，`192.168.77.34` 与 `100.110.196.119` 已跨重启验证；首台 R3 当前检查 PASS。第二、第三台均已实行 SSH 仅公钥，中央的 5 分钟巡检已带两台新节点实际完成，沿用现有告警规则，同批状态已同步到 MBP。第三台已执行获准的 14 项基础包升级和 3 项新增，R5 实机检查 PASS。详见[单 WAN 与三台 PVE 实施回执](superpowers/plans/2026-11-25-single-wan-three-pve-live.md)。下方较早记录保留作历史。



**第三台285H新安排：也安装独立PVE，现阶段尚未实施。** 用户已确认新机可清空；资产身份仍为`285h-02`，拟用`unit-hv-04`与`192.168.77.34`，先逐机验内存/盘身份、确认LAN接线及地址冲突，再按[第三台装机与Agent交接](superpowers/plans/2026-11-25-third-285h-pve-install-handoff.md)推进。现R4对`285h-02`仍为audit，hv-04预置适配须单独审验；第二台已验结果与故障资料盘HOLD边界保留如下。



**最新状态：第二台主机基线、R4、Tailscale及重启已验，资料U盘读错误单独HOLD。** `unit-hv-03`在本次正常重启后，LAN`.77.35`与TS`100.115.136.50`均通过fresh严格公钥SSH并匹配同一身份，新增公钥跨重启持久性已验；Tailscale同node ID自动Running，MagicDNS与Tailnet HTTPS200通过，同LAN样本direct约1ms。R4真实完整向导报告`run-1ghqc2q8/report.json`为PASS、重启后check仍PASS、无缺包；用户后续已授权14项util-linux族受控升级并实际验收，累计9新增/仅该14项已有包变化/0移除，PVE9.2.2及kernel7.0.2-6-pve不变。五服务/存储、七项保护文件SHA、NTP保持；nomodeset live参数保持，物理显示仅沿用此前用户YES，本次重启无新显示确认。TS不接管DNS、不接受子网路由、不启用TS SSH，无advertise/exitnode；AutoUpdate Apply=true保留原Tailnet默认。严格APT仅已验借MBP临时代理传输成功，临时文件/配置/17890监听已清理，不等于直连或路由已修复。



**资料盘异常不能并入主机验收：** 本次启动内核有SanDisk/FLEET-SETUP（30,784,094,208字节、vfat UUID `587D-9FD0`）的Medium Error/Unrecovered read error：当次sda的sector2592/2760，另有sda1 Buffer I/O error；不是内置ShiJi NVMe。资料盘未挂载或写入，本次sysfs写统计0；进入只读备份/救援与换盘评估HOLD，不格式化、repair或压测，也不据此认定永久报废。内置NVMe critical/media/log errors仍0、unsafe9是历史累计；不能写内核零错。本次R4来自主机内部已校包，不依赖该U盘。正式库存仍proposed、`role_deployed=false`；hub监控准入、跨网迁移、硬件burn-in/GPU及备份恢复仍待验。6400两错/5600用户四轮Errors0后Pass5但第五轮Errors未重报、首台、Studio v4暂停、TOOLS-64未格式化及告警pending边界保持。接续及证据看[第二台页首](superpowers/plans/2026-11-24-second-285h-install-live-handoff.md)。



### 三工具验收后、14项升级与Tailscale授权前（历史保留）



以下“14升级待答/nvme-cli或TS未装/R4 PARTIAL/公钥跨重启未验”为此前截面，已由上方最终回执覆盖；不能继续作为当前待办。



**最新进度：第二台三项工具已实际安装验收，R4仍为PARTIAL，nvme-cli升级决策待答。** `unit-hv-03`原生固定版本安装jq/tmux/lm-sensors及libjq1/libonig5，全包差精确5新增、0已有版本变化、0移除；dpkg audit空、四服务与存储active，PVE9.2.2/kernel不变、无新重启。sensors实际CPU44°C/NVMe40.85°C是本次读数，不是burn-in。严格签名APT首轮与v2均exit100；v3通过MBP既有代理、strictSSH loopback单域临时传输取得native success/exit0，不代表主机直连或路由已修复。临时配置按inode/SHA核对删除，APT配置无残留；本次SSH隧道已关闭、17890监听消失，三工具fresh模拟0新增/0升级/0移除。四工具模拟曾因`nvme-cli→uuid-runtime`同版依赖牵出14项util-linux族升级，未执行；已向用户询问是否允许，尚未收到选择，不预批。R4真实`--check`为PARTIAL，仅缺nvme-cli，未guided apply；Tailscale未装、正式proposed/`role_deployed=false`保持。资料USB仍插第二台未挂载/改写。nomodeset重启与用户显示确认、fresh MBP公钥SSH通过但追加后跨重启未验，以及6400两错/5600用户四轮Errors0后Pass5但第五轮Errors未重报等边界保持。当前细节及证据取[第二台页首](superpowers/plans/2026-11-24-second-285h-install-live-handoff.md)；首台、Studio v4暂停、TOOLS-64未格式化及告警pending不变。



### 显示与SSH验收后、三工具安装前（历史保留）



以下“仍缺四工具/严格APT v2待排查”为当时截面，由上方最新结果覆盖；历史正文保留。



**最新进度：第二台显示与公钥SSH已分别验收，R4已传主机但尚未初始化。** `unit-hv-03`（`.77.35`）已实际追加nomodeset、单次正常重启，live启动参数核验通过；用户确认已自动显示登录界面或管理网址，无新照片。仅追加MBP既有公钥、保留PVE授权文件原前缀/符号链接/权限，fresh严格公钥SSH身份核验通过；这次追加后的跨重启持久性尚未验，不把此前启动验收挪作SSH持久性证明。R4已真实传入主机且完整读回、只读plan为READY，仍缺`jq/tmux/nvme-cli/lm-sensors`，尚未apply。FLEET-SETUP资料盘已插第二台：SanDisk 3.2Gen1、30,784,094,208字节、vfat、UUID `587D-9FD0`，未挂载或改写。原生GUI已禁用两项企业源并新增官方no-subscription源，Debian源/keyring未改；严格APT首轮连接超时exit100且包未改，v2仍由主执行者排查验收，本摘要不判已通。Tailscale未装，正式库存仍proposed、`role_deployed=false`。6400两错历史保留；5600为用户报告四轮Errors=0后Pass5，第五轮Errors未独立重报。下一步先收口严格APT，再按[第二台页首](superpowers/plans/2026-11-24-second-285h-install-live-handoff.md)和[硬件准入与接续](superpowers/plans/2026-11-25-hardware-qualification-and-install-resume.md)推进有限初始化，不重复装机；首台、Studio v4暂停、TOOLS-64未格式化及告警pending边界保持。



### 首次网页基线阶段摘要（历史保留）



以下“nomodeset正在准备/SSH未添加/R4仅在MBP”等为此前阶段原文，由上方最新摘要覆盖；其他未完成工作不因第二台显示与SSH通过自动销账。



**最新现场先读[硬件准入与装机接续](superpowers/plans/2026-11-25-hardware-qualification-and-install-resume.md)。** 第二台已安装并从内置盘启动：MBP en7已通`.77.35`及22/8006，Chrome以`root@pam`实际登录；网页root shell核得`unit-hv-03.unit.internal`、管理MAC`c8:ff:bf:0d:3a:db`、PVE9.2.2及唯一ShiJi 1TB NVMe，存储/四服务active、dpkg audit为空。SMART PASSED、critical/media/log错误计数均0；固件报告24GB LPDDR5、Configured Memory Speed5600MT/s。6400两错历史保留；用户报告四轮Errors=0后轮数到5，第五轮Errors未重报、无新照片。拔安装盘后屏幕无信号仍待收口：当前启动与GRUB仅quiet，nomodeset最小变更正在准备，尚未apply、重启或显示验收。SSH仅可信公钥指纹匹配和私有known_hosts准备，未添加authorized_keys或认证；Tailscale未装，正式库存保持proposed、`role_deployed=false`，由原owner逐项准入。首台仍为空载基线，未代替同批硬件验收。Studio原60秒同步已恢复并实核与中枢同批30条状态，SSH/iTerm持久适配v4为ISSUES、暂停发布。首台F3/exFAT检测工具已装并独立核验，64GB盘已从MBP正常弹出，尚未转插确认、格式化或容量验收。R4仅在MBP内部构建通过，未写USB或在目标机执行；温度采集与出口探针修复的生产发布仍等待现有自动告警范围选择。



以下配置与故障段保留复测及安装成功前的历史原文；第二台当前状态以上方最新实测及交接页为准。



**11月25日配置与故障接续**：先读[飞鱼星与现有舰队配置交接](superpowers/plans/2026-11-25-router-and-fleet-tuning-handoff.md)。已导出路由修改前后完整备份、新增首台统一LAN域名，仅调整WAN3自定义主DNS；当前解析样本改善、管理链保持，负向DNS及四WAN稳态仍待验。34项清单中13台已严格SSH核查；Mac客户端按本机兼容边界小批推进。两支PVE盘现已区分：31.5GB ProductCode的三个挂载文件SHA匹配原ISO，62.9GB USB DISK 2.0的installer摘要不匹配；这些读数不等于全盘或硬件稳定性验收。用户使用32GB仍安装失败，最新照片已确认失败提示包名为`libtry-tiny-perl_0.32-1_all.deb`；相邻libtpms0的unpacking只是进度，照片未见底层dpkg错误。最新dmesg末段又见连续9个bash进程general protection fault，确认安装环境进程崩溃；该末段未见SquashFS/NVMe错误不等于全日志没有，Memtest86+随后在用时0:29:08时显示Failed、Errors=2（完成Pass计数1、当前轮56%、Test #8），已指导停止测试、先关机并暂停安装，下一步只记录BIOS内存设置再决定处理；此前1个完整Pass零错保留为历史，不能据此定位某根内存或认定bash崩溃已完全解释，详见第二台交接。64GB已获准清空改为exFAT `TOOLS-64`并做全容量写入、拔插后读回测试，但因新失败暂停，尚未格式化或测试；不继续盲重装，不预判内存、NVMe或USB故障。以下为11月24日阶段记录，最新状态取本条交接。



### 11月24日21时阶段记录



**21时阶段v5：首台已通过SSH准入与重启验收，中枢原生采集→MBP自动同步→面板链已实证；第二台停在安装失败诊断。** 首台访问名`unit-hv-01`，OS仍`285h-01`，LAN`.77.33`、TS`100.101.117.120`保持。



| 面 | 当前结果与边界 |

|---|---|

| 首台SSH与重启 | MBP的LAN/TS及中枢均通过严格公钥SSH；`21:13:46`真实重启后身份、77网络、nomodeset和authorized_keys保持；PVE的authorized_keys符号链接保留，仅加入两把既有管理员公钥，无私钥复制 |

| SSH认证策略 | `21:38`仅新增`00-work-agent-keyonly.conf`，关闭SSH密码和键盘交互认证；sshd配置检查、两地fresh SSH、四服务及HTTPS复验通过，平台PAM密码未改 |

| 正式入口 | 首台`active`、`reach=tailnet`、root与受控key入口已落；`role_deployed=false`且无生产负载。iTerm新增首台后为30 profiles，旧GUID保留，App GUI重载仍单列未验 |

| 中枢发布 | hub原main guarded发布22文件，MBP合入12兼容文件；34稳定ID、43端点及6卷保持，家庭mini真实LAN为`.31.184`。库存SHA`5cce6806024f8e7a58564b72aabb69c78266d5619ba1039f6517ab9bc2048737`；hub生成检查及166项fleet测试通过，未commit/push |

| 原生监控链 | hub既有300秒周期生成30条host记录；批次`ts=1795528279.491282`，collector=`control-01`。MBP既有自动同步和HawkUI收到同一批次，`stale=false`，首台`state=up/pwauth=0/fails=0`、breaches全null；温度/互联网字段null仍未验，30条记录不等于30台全部健康。面板`exec_enabled=false` |

| 告警处理 | 按新实测核MagicDNS MATCH、旧finding消失后，仅将过时的“unit-hv-01未登记”告警本地销账；hub/MBP同步一致，其他告警未变，无外发或silence，不计发送告警验收 |

| 当前接线 | MBP在LAN1；WAN4“不使用”成为LAN2供首台；WAN2“不使用”成为物理LAN4/WAN2供第二台，用户已接线。WAN1/3保持；新增端口变更后的完整路由备份因登录过期仍待导出 |

| 第二台 | 用户确认未编号新285H可清空装PVE，现场指派`285h-03 / unit-hv-03`、计划`.77.35`；随后报告`Installation failed`，确认使用此前校验通过的32GB PVE盘。确切最后报错待取，尚无在线IP/MAC，仍proposed，先保留失败界面/日志，不猜USB坏或盲目重装 |



逐项结果和下一agent入口读[首台closeout](superpowers/plans/2026-11-24-285h-01-first-boot-closeout.md)、[第二台安装诊断交接](superpowers/plans/2026-11-24-second-285h-install-live-handoff.md)、[统一命名方案](superpowers/plans/2026-11-24-fleet-naming-and-access-plan.md)与[路由现场交接](superpowers/plans/2026-11-24-volans-router-configuration-handoff.md)。首台本阶段私有证据在MBP的`~/.local/state/work-agent/closeouts/20261124-pve-ssh-admission/`；16时初始化和20时命名回执保留各自测量时刻，不作为当前未准入状态。



**下一步**：先取得第二台安装器最后错误原文并按日志定位；并行恢复路由登录、导出含WAN2变更的完整备份与继续DNS间歇故障定位。其余Mac客户端分批发布、Windows认证过期、muse待核、其余设备装机及完整四WAN/恢复/告警发送仍分别待验。已完成首台准入及中枢原生链无需重做。



资料盘已验证的根入口为`START-FLEET-SETUP.sh`，指向R3；它是安装后资料盘，官方PVE安装盘负责启动安装。R3交付及原文件保留结果见下方介质历史与[初始化向导](../ops/fleet-setup/README.md)。本站完整自治、四WAN、双交换机和全舰队业务仍未验收，设计取[四WAN方案](superpowers/specs/2026-11-24-volans-four-wan-fleet-design.md)与[77切换历史](superpowers/plans/2026-11-24-unit-lan77-cutover.md)。



**介质阶段历史快照：V2_READY_USB_VERIFIED_EJECT_BLOCKED（2026-11-24 11:01 CST）。** 安装后初始化向导v2已实现并写入FLEET-SETUP的新目录`FLEET-SETUP-20261124`，45个清单文件/390,083字节逐一读回通过；旧`FLEET-SETUP-20261123`的33文件前后SHA一致，官方Ubuntu/PVE安装盘未改。正常弹出两次exit1，11:01:59 CST详细回执显示loginwindow阻止卸载；未force、未结束系统/用户进程，资料盘仍挂载。关闭相关窗口后从Finder正常弹出，未成功前不要直接拔盘。



当前资料盘优先从盘根运行`START-FLEET-SETUP.sh`，它指向R3；R3修复Mac在FAT目录生成AppleDouble元数据导致旧v2校验误拒的问题。旧包保留作历史。当前安装后入口见[初始化向导](../ops/fleet-setup/README.md)：Ubuntu在新包目录运行`sudo bash setup.sh`，PVE root运行`bash setup.sh`；支持只读`--plan`/`--check`和TTY预览确认后的guided apply。需可用发行版官方包源、网络及Python3.9+，缺Python按说明人工最小引导；不是选盘或自动安装系统工具。02、UM870、未定235B只读，旧NAT/guard、现有PVE VM/集群保护继续生效。



main定向67项合同通过（94.891秒），61+6项独立双解释器复核CLEAR；真实Ubuntu24基线、SSH首次socket激活及幂等已覆盖，Ubuntu26最终包实际首装/check/repeat均PASS，专用QA容器和VM已停止。以上不是全仓全绿或六台现场验收；截至该介质批次，PVE实机、Tailscale真实登录、x86启动及六台安装尚未进行。随后现场已完成285h-01安装、基础初始化和两次实际重启；随后本人授权及TS后台10台统一更名已完成；当前按PVE SSH准入→其余装机→远端客户端受控发布接续，路由公网DNS故障仍待处理，取本页顶部最新接续。 介质证据见[较晚交接](superpowers/plans/2026-11-23-usb-media-and-preload-handoff.md)。USB内docs/legacy-v1是生成快照，当前指令取本仓最新向导、任务书与交接页，不重写成品安装盘。



**下一步先装机**：交给其他Agent的[装机任务书](superpowers/plans/2026-11-23-fleet-install-agent-tasks.md)与[可复制启动指令](superpowers/plans/2026-11-23-fleet-install-agent-prompt.md)已拆分首批工作及预置清单；从INSTALL-00盘点和离线准备开始，按逐机已获准范围实施。



**整体规划统一从[总方案v3](2026-11-23-FLEET-SITE-AUTONOMY-MASTER-PLAN.md)进入。** 已整合用户指定的[五台装机交接子计划](superpowers/plans/2026-11-23-235h-285h-install-handoff.md)，六台现场顺序取[预配置手册](2026-11-23-FLEET-PRECONFIGURATION-RUNBOOK.md)。当前分工为i9优先、285h-02首批盘点保留、01/03独立PVE、UM870保护既有系统；第二235H先裁路由A/B/C，不能默认先装Ubuntu。站点LAN/DHCP/DNS自治与受控Tailnet继续适用；原规划批次未改设备或原ADR，本日实际路由变更见顶部网络接续。



先读[舰队现况与任务接续](2026-11-23-FLEET-CURRENT-STATE.md)和[网络与安装计划](2026-11-23-FLEET-NETWORK-AND-INSTALL-PLAN.md)。用户确认 MBP 已回家，6台待上线主机为3台285H、2台235H、1台UM870，休假几天在家临时配置，完成后用于单位，不是家庭常驻节点。单位现留双Studio、M4 Pro、i9、x99、10台bot（含2台未初始化）和NAS。逐台旧资产映射仍待核；物理位置不表示在线健康或授权域变更。



以下“本轮目标”为 2026-10-19 的原始筹备目标，“最新实施输入”为 2026-11-07 当时输入；11 月 18 日的 V6.1 审计也保留原观测时刻。不得继续将“新主机未到货”或“MBP 常在单位”作为今天的实施前提。原历史交付、FIB 和正式 Broker 状态分别保留，本轮整理不代表 runtime、恢复或业务价值验收完成。



原Fleet清单记录一台235H于11月10日装好Ubuntu及单位备出口netplan/NAT/guard，UM870也有PVE/VM自启和vzdump历史；两台235H哪台对应原记录仍待核，不能推定两台均已安装。“在家未上线”不等于未装系统，不将单位转发守护直接接家网复用。11月23日盘点阶段尚无逐机擦盘许可，默认保留现有磁盘/数据；11月24日首台执行结果与第二台新机的单机授权取顶部及对应交接，不扩展到其他设备。285H预登记名和占位地址不代替实物验机，详见[既有装机与网络配置](2026-11-23-FLEET-CURRENT-STATE.md#既有装机与网络配置必须保留复核)。



本轮3处Git冲突已逐项合并，历史锚点/端口配置保留原证据日期，不据此宣布现场身份已核；220项定向合同通过、project_check退出0，但Python3.15.2完整unittest的4418项中8项失败、7项跳过（exit1），全仓检查未通过。Python3.13.18仅复验原8个失败case，8/8同样失败（errors0/skips0），排除3.15特有因素；原备份/HEAD比对确认8项失败条件本轮前已存在，但原树有语法冲突，不能声称此前已实际跑出同样结果，本轮未修这些代码/基线。仓库整理与运行验收分别记录，详见[仓库整理与历史证据](2026-11-23-FLEET-CURRENT-STATE.md#仓库整理与历史证据)。



本轮目标：从 mbp 复制 `work-agent` 到 mini，整合五份织星资料、建立可维护的 GitHub 交付路径、识别缺口，形成可执行计划，并准备新 Mac Studio。



本轮实物和运行结果见[交付回执](2026-10-19-DELIVERY.md)。



最近的 Studio 与 SwiftBar 现场状态见[2026-10-20核验](2026-10-20-STUDIO-SWIFTBAR-STATUS.md)、[Studio 模型与恢复迭代](2026-10-20-STUDIO-MODEL-ITERATION.md)、[三机互联与配置差距审计](2026-10-20-FLEET-CONNECTIVITY-AUDIT.md)和[SwiftBar 数据链交接](SWIFTBAR_C2_HANDOFF.md)；历史交付回执仍保留原观测时间，不由新状态覆盖。



外置卷角色收敛见[盘点与收敛方案](2026-11-10-FLEET-VOLUME-ROLE-INVENTORY.md)与[第 1 步实施账](2026-11-12-VOLUME-ROLE-CONVERGENCE-STEP1.md)—— ⚠ mini 的 2 TB 权重卷 2026-11-12 起离线（⚠ 2026-11-11 换机未跟随）；⚠ **2026-11-14 用户已裁决：盘已挪离 mini、后续直接挂给 Studio**（⚠ 116 G 唯一副本风险在挂上并校验前不解除 · ⚠ 挂上后按 UUID 认身份并迁台账条目）。第 1 步「按角色解析」已于 2026-11-14 全部收口（⚠ 见实施账 §9）。



后续范围已扩展到reports全部材料、本地与云端机器、配置、硬件及算力持续运维。从[持续落地计划](ITERATION_PLAN.md)、[报告目录](../reports/README.md)、[资产与观测机制](FLEET_OPERATIONS.md)继续；Studio日常使用见[工作站说明](STUDIO_WORKSTATION.md)。



## 最新实施输入（2026-11-07）



在保持原架构的前提下，家庭与单位执行包 v3 已纳入[目标与任务整合规划](architecture/infrastructure-landscape/HOME_OFFICE_V3_INTEGRATION.md)及[29项来源任务对照](architecture/infrastructure-landscape/HOME_OFFICE_V3_TASK_CROSSWALK.md)。用户最新确认：双 Studio 已在单位、新主机尚未到货、家庭 Mac mini 与 HA 暂不迁移。位置报告不等于服务验收；安装等待到货，HA 迁移执行延期，已有中心、原清单和正式工作状态权威继续沿用。



## 基建分类与多中心服务全景



[基建分类体系与多中心服务全景](architecture/infrastructure-landscape/README.md)将现有能力整理为三类部署域、七类资源池和四组十五个中心，包含服务目录、权威矩阵、证据缺口与场景验收。跨平面先读哪一面、谁可以写，见[顺序契约](architecture/infrastructure-landscape/SEQUENCING.md)。本目录属于分类规划，不变更既有项目、正式工作状态、分域授权或部署权威；候选位置与历史记录不代表现网已建成或已验收。



当前整合候选与阶段进度从全景[实施阶段入口](architecture/infrastructure-landscape/README.md#实施阶段入口)进入；首批候选基线、第三阶段历史与第四阶段续核分开记录，不能把阶段性实测或历史回执当作当前全量验收。



算力专项的资产分层、节点分工、模型承载和阶段路线见[全局两地异构算力规划](architecture/2026-11-06-COMPUTE-FABRIC-COMPREHENSIVE-PLAN.md)。该文档是目标架构与实施候选；机器、网络、服务和权限的当前状态以带机器与测量时间的现场证据为准。



## 阅读顺序



1. [资料版本与权威](../materials/README.md)：先明确什么是设计、样例和真实部署。

2. [现状与差距](2026-10-19-GAP-ANALYSIS.md)：含可复现的参考代码问题及需要现场核实的项目。

3. [全面实施计划](../.omo/plans/2026-10-19-landing-plan.md)：B0–B6 顺序、交付物、验收、回退与停止条件。

4. [Studio 配置说明](../ops/studio/README.md)：已部署软件、运行方式与恢复边界。

5. [GitHub 维护约定](GITHUB_MAINTENANCE.md)：候选工作包、Issue、PR、CI 和部署回执的关系。

6. [任务总表](../.omo/TASK_POOL.md) 与 [状态](../.omo/STATE.md)。

7. [存储分配建议](STORAGE_LAYOUT.md)：mini的三块物理盘、应用依赖与Studio迁移顺序。

8. [验收来源](ACCEPTANCE_REGISTRY.md)、[原生派工交接](OMO_EXECUTION_HANDOFF.md)与[旧fleet收敛](FLEET_CONVERGENCE_PLAN.md)：后续正式执行的缺口与落位顺序。

9. [被动运维摘要](OPS_REPORTING.md)：汇总已有回执，区分过期、维护、休眠与采集失败。

10. [主线来源复核](AUTHORITY_SOURCE_REVIEW.md)、[首批准入草案](NATIVE_TASK_ADMISSION.md)及[云维护批次](CLOUD_OPERATIONS.md)：当前Plan/ADR证据、三项具体输入和云端待核身份/费用。

11. [N2动作门禁候选](../ops/native-fleet/n2/README.md)、[N3离线候选](../ops/native-fleet/n3/README.md)及[读者合同](FLEET_CACHE_READER_PLAN.md)：离线实施、实际切换和活跃入口分开记录；历史N1不能单独用于部署。



12. [N4完整版本候选](../ops/native-fleet/n4/README.md)、[固定启动器与验收边界](../ops/native-fleet/launch/README.md)及[安装切换计划](NATIVE_FLEET_RELEASE_PLAN.md)：非活跃准备、启动依赖和真实周期切换分别验收。



13. [C2 Task1冻结快照](../ops/native-fleet/n4-c2/README.md)、[Task2A固定启动器](../ops/native-fleet/n4-c2/launch/README.md)、[端口和通知实施计划](../.omo/plans/2026-10-20-native-fleet-c2.md)及[固定启动与非活跃安装子计划](../.omo/plans/2026-10-20-native-fleet-c2-launch.md)：已审源码、固定安装与实际调度分别验收。Task1快照中的“Task2/3未实施”描述其归档阶段，当前状态以子计划为准；当前不发送通知、不切换旧周期。



14. [独立出口切换预案](WISP-CUTOVER.md)与[Ops Engine 运维说明](../scripts/ops_engine/README.md)：单位实验网出网路径的收口方案。

    **设备与目标网络经现场确认、并确认 SSH 主机指纹已登记后，再跑 `bash scripts/wisp-preflight.sh`。它会主动 ping 候选网关/公网 IP 并通过 SSH 读取 PVE/VM；不改配置、不清 ARP 缓存、不接受未知主机密钥。exit 0 仅表示本轮阻断项无 FAIL，不构成切换授权。切换后跑 `bash scripts/wisp-verify.sh` 确认出口真的收口。**

    §2.1 说明 `101.fw` 的 `policy_out: DROP` 是切换的硬前置：出向被封时换网关也没用。



15. [记忆组件普查台账](MEMORY-INVENTORY.md)、[记忆层只读探针](../scripts/memory_layer_probe.py)与[密钥暴露面扫描器](../scripts/memory_secret_scan.py)：

    记忆层的结构基线、摄入边界读数，以及两档密钥闸（Tier1 已登记指纹阻断 / Tier2 未登记形态报告）。

    **⚠️ 台账的体量数字不是 mini 的** —— 采样机未标注导致的引用错误已于 2026-10-22 在台账 §9 订正；

    用 `python3 scripts/memory_layer_probe.py --mode inventory` 复核本机实况，`--mode ingest` 看单位域/家庭域

    是否落在个人检索层覆盖范围内。

    **§8 记录 2026-10-22 的复核结论与四个「静默零」：全机 Tier1 约 1,933 处

    （活体 agent 会话与配置面 1,060 处 + 脱敏前副本 873 处）。**

    处置记录见 [施工总账](../tasks/PROGRESS.md)「记忆体系密钥暴露面」段。



16. [全舰队中枢、身份与网络兜底蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md)：网络/运维/存储/记忆/任务调度/推理职责、人员与服务账号分层、Tailscale 标签、服务发现、Model 盘角色和分阶段验收闸。本文只定义目标和实施边界；当前机器证据与真实回执见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)。



## 项目归属



| 位置 | 职责 | 本轮边界 |

|---|---|---|

| `work-agent` | 舰队运维、配置、筹备、来源索引 | 本轮编辑与 GitHub 管理对象 |

| 既有 `Workspace/projects/omo` | 正式 Mesh/Broker、任务状态 | 先做版本与 owner 对账；后续在该仓治理流程中修复 |

| `Workspace/projects/omlxc` / `aetherforge` | 物理推理管理 / 逻辑模型网关 | Studio 作为受管推理节点接入，不新增业务网关 |

| `Project/home-agent` | Home Assistant 与家居集成 | 独立运行；本轮不改设备与自动化 |



任何“用户已采纳”“服务已切换”“备份可恢复”都需要对应实物或运行证据。旧 ROADMAP/PROGRESS 中的历史百分比仅用于定位待核项。



**全舰队维护快照再刷（2026-12-05 20:52 CST）：**正式检查仍为 `PASS=0 / PENDING=23 / BLOCKED=14`，快照新鲜。本轮 235H、285H、i9、128G Studio、M4 与多数 Bot/VM 都有 UP 样本；多台 Bot/VM/单位 Studio 的管理访问仍阻断，NAS 维护回执缺失，少数 optional 节点 DOWN/SKIPPED。上线样本不是整机运维验收。详见中枢实施账。



**PVE 链路回退与异机备份脚本（2026-12-05 20:57 CST）：**MBP 只读巡检自动选择 Tailnet 后通过存储与 VM 检查；LAN 探测未作为健康链路。备份同步脚本中的远端归档命令已修正为受身份守卫的校验后原子发布，本地旧副本不删除；语法与差异检查通过，尚未实际运行归档或同步。详见中枢实施账。



**128G Studio Model 当前状态（2026-12-05 21:00 CST）：**Model UUID 仍已挂载，但 `/dev/console=root`、无可操作图形域，oMLX/LM Studio 进程及 4000/8000/1234 监听均未发现。推理迁移尚未上线；先登录后再确定运行时并验收原生推理和鉴权。未改模型文件或启动配置。详见中枢实施账。



**04 登录窗口链路复核（2026-12-06 02:15 CST）：**用户报告开机后，MBP 严格 SSH 读到 04 处于 loginwindow、system Tailscale `Running/Online`（`100.106.3.109`）、Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载、oMLX health 200。01–03 本轮均 SSH 可达且 Tailscale Running，但处于 `xiamingxing` 用户会话。没有重启或修改 ACL/路由/账号；当前读数不代表自动故障切换或 panic 根因已解决。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-06-0215-cst-04-登录窗口管理链及-model-服务即时复核)。



**单位 Mac 辅助接口复测（2026-12-06 02:19 CST）：**01–04 的 en1 网关源地址 ping、en1 scoped route 和绑定 en1 的控制面 HTTPS 请求均通过；默认路由仍走有线 en0。系统网络工具同时报告 en1 未关联 AirPort 网络，所以上游/无线身份独立性和 en0 断开后的自动切换仍未验证。M4 权威维护检查为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、快照新鲜。四台 Tailscale CLI daemon 均已在系统 LaunchDaemons，AC `autorestart=1`、FileVault Off；未重启或改配置。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-06-0219-cst-单位-mac-辅助接口和维护账刷新)。



**CLI-only 清理边界（2026-12-06 02:22 CST）：**四台无 Tailscale GUI App 且现役 Homebrew `tailscaled` 在线，但旧 Standalone Network Extension 在 `systemextensionsctl` 中仍是 `activated enabled`（版本各异）。Tailscale 官方变体页与 unattended 页对 macOS 登录前 system daemon 支持表述不一致；Homebrew CLI 无 `tailscale sysext` 子命令，当前无法用该入口核验/卸载残留扩展。故保留 CLI daemon 和现有恢复通道，不批量停用扩展；不把残留扩展认定为 01 Tailnet SSH 故障根因。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-06-0219-cst-单位-mac-辅助接口和维护账刷新)。



**235H 账号边界读回（2026-12-05 21:01 CST）：**A `unit-ops-01` 的 `ops` 具有 `NOPASSWD: ALL`，B `unit-net-01` 的 `ops` 需要交互 sudo。A 的高权尚未收窄，需先确认独立 root/控制台回退，再分阶段落地最小权限。Tailnet 人员成员目录尚未读到，不能猜测人员映射。详见中枢实施账。



**单位 Linux/PVE/worker 账号范围（2026-12-05 21:06 CST）：**PVE 继续用 root SSH，另有独立 `xiamingxing-audit@pve` 审计身份；i9 有需交互 sudo 的 `ops`；Bots 01–08 可 root SSH，只有 bot-01 有全权免密 sudo 的 `ops`。活跃的 5 个 worker 服务仍以 root 运行，需先做任务调用方与文件/网络依赖审计，不能只创建账号就算降权。详细结果和回退要求见中枢实施账。



**SSH 登录面补查（2026-12-05）：**A、i9、Bot 及已查 PVE 节点的 sshd 均禁用密码认证、启用公钥；PVE-01..03 仍允许 root 公钥登录。B 的有效 sshd 策略本轮未能读取。别把“密码登录已禁”误作“账号已最小化”；具名账号迁移和逐服务 key 归属仍待完成。详见中枢实施账。



**PVE 异机备份实际同步（2026-12-05 21:27 CST）：**`scripts/sync-backups.sh` 经 `um870` Tailnet SSH 路径成功运行，结果 `SYNC_OK`；补齐 4 份 MBP 缺少的 VM 归档，逐份 SHA-256 与 PVE 源相同；当日 PVE 配置归档也通过 tar 内容校验。MBP 保留 10 份 VM 归档，PVE 当前保留 6 份；没有删除或覆盖。该结果尚未替代隔离恢复演练，也未建立第二个独立异地副本。详见[备份验收](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-05-2127-cst-pve-异机备份补齐与完整性验收)。



**128G Studio 开机检查（2026-12-05 21:35 CST）：**04 已可通过 Thunderbolt SSH 管理；AC `autorestart=1`、FileVault Off、Model 卷已挂载。系统 Tailscale daemon 正在运行但状态 `NeedsLogin`，等待你通过已发出的链接授权设备；当前登录窗口无 GUI 用户域，oMLX 未运行，Time Machine 未配置目标。详见[04 启动复核](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-05-2135-cst-128g-studio-启动后恢复与-tailnet-登录)。



**DNS 中枢双节点实测（2026-12-05）：**A/B 的 UDP/TCP DNS 均把 `ops.remote.svc.unit.internal` 指向 B；A 的 9443 不可达，B 使用的证书不受信任（TLS verify 18）。现在是解析器双节点、业务后端单节点；尚不具备服务故障切换条件。详见 04 启动复核小节中的网络中枢读数。



**单位 Mac 无图形登录管理链与 04 冷启动验收（2026-12-05 23:49 CST）：**04 受控重启后约 16 秒恢复 MagicDNS SSH/Tailscale，控制台仍无已登录用户；FileVault Off、AC 断电恢复开机启用、system sleep 0。启动约 26 秒检查时 Model APFS 已识别但尚未挂载；现有按 UUID 的 LaunchDaemon 每 60 秒重试，但我们在下次重试前手工挂载，自动挂载结果因此未判定。02/03 系统 Tailscale LaunchDaemon 运行；01 Tailnet SSH 仍超时，但经 03 的 Thunderbolt 救援链可管理。随后全舰队正式检查仍是 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`；04 网络样本 UP、身份 PASS，但管理验收仍 PENDING。未停用 GUI 栈、未设自动登录、未改 ACL/防火墙。详见[中枢实施账](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-05-2349-cst-04-无图形登录冷启动与-model-卷恢复验收)。

**2026-12-06 02:27 CST：**04 仍在 loginwindow，系统域 oMLX LaunchDaemon 健康 200；但其现役 `model_dirs` 仍指向内置盘。Model 卷已挂载且约余 993 GiB，盘内旧自管 oMLX 当前报告无运行服务，仅确认一个视觉模型目录，尚未证明被现役推理接入。未改配置/未重启/未加载模型；需先核对安装版 0.8.4 和后台 wrapper 的兼容性，再做影子发现与推理验收。详见[中枢实施账](docs/2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md#2026-12-06-0227-cst-04-model-盘当前推理接线复核)。

**2026-12-06 06:42 CST：**235H A/B 仍各自只有一个有载波物理口，且默认路由共用 `192.168.77.1`；第二 Ethernet 均 `NO-CARRIER`，Wi-Fi 均 DOWN，没有主机侧物理备用出口。B ACL 修复脚本尚未执行，最新健康复测仍显示 A DNS PASS、B DNS 失败、B HTTPS 被 ACL 拒绝。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0642-cst-235h-双节点物理故障域复核)。

**2026-12-06 06:38 CST：**网络中枢 B 复测中，DNS UDP/TCP 仍失败；以已 pin 的证书和正确 SNI 访问 `/healthz`、`/readyz`、`/ops/summary` 均为 403，确认 HTTPS 应用入口拒绝请求，TLS 身份本身有效。经 M4 固定 HostKey 跳板确认 B 上已有 hash-guarded、带备份及回滚的最小 ACL 修复脚本，尚未执行；`ops` sudo 要求交互认证。当前执行端对 B 的直连 host-key 校验未通过，未绕过校验或写配置。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0638-cst-网络中枢-b-https-与-dns-授权复测)。

**2026-12-06 06:35 CST：**M4 权威服务目录还有 61 个 active 端点没有健康契约：HTTP 51、HTTPS 2、SSH 2、TCP 4、UDP 2。现役通用探针只支持权威 DNS 和固定证书 HTTPS，且未接入五分钟正式周期；不能直接把这 61 项当作可健康检查。要先扩展受限 schema、定义每类服务的 liveness/readiness 和告警恢复语义，再分批接入核心管理、worker/NAS、推理与开发服务。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0635-cst-服务健康探针能力与未覆盖端点拆解)。

**2026-12-06 06:31 CST：**04 有 8 份同日 WindowServer `WATCHDOG` 超时报告（14:30–15:26），与曾发生的 WindowServer check-in 超时/panic 相符；panic 时压缩内存和 swap 压力较高，但当前重启后内存空闲约 95%、swap 为 0，不能据此判定根因是内存。WindowServer 根因仍未定位，保留诊断报告并继续按系统域维持 SSH/Tailscale 管理。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0631-cst-04-windowserver-watchdog-复发证据)。

**2026-12-06 07:54 CST：**经官方文档和 A/B 现役只读检查，Tailscale Services 可作为管理 HTTPS 稳定入口候选（TailVIP/MagicDNS，TCP；A/B 版本 1.104.7，当前 `serve status` 为空），默认 active-passive 故障切换按 host 上线先后，不能替代应用级 readiness。A/B 当前服务/API 并未证明等价，故本轮不创建 Service、不改全局路由选择、ACL 或 DNS；先统一只读 HTTPS 服务契约并做受控切换演练。CoreDNS UDP 53 继续由 split DNS 管理，不能迁入只支持 TCP 的 Service。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0754-cst-tailscale-services-管理入口方案核验)。



**2026-12-06 07:50 CST：**用户执行 B 中枢访问修复后，严格 HostKey 复验 `unit-net-01` DNS pilot/Nginx active，Tailnet UDP/TCP 53 可用，健康与就绪端点正常；从 MBP 向 A、B 发出的 UDP 与 B 的 TCP 查询均返回 `ops.remote.svc.unit.internal → 100.127.82.84`。尚无停止 DNS 或物理断网切换证据；Nginx 检查跳过了自签名证书验证，客户端信任链未验。账号组名历史草案已标注更正，canonical 名称见中枢蓝图。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0750-cst-b-中枢现役复核)。



**2026-12-06 07:47 CST：**128G Studio 04 当前在 loginwindow；Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载，oMLX health healthy、发现 2 个模型、`loaded_count=0`；Time Machine `No destinations configured`。Model 外盘授权/真实推理及 Time Machine 目标和首备仍未完成。未改配置、未加载模型、未启动备份。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0747-cst-128g-studio-model-与-time-machine-即时复核)。

**2026-12-06 07:44 CST：**存储中枢 NAS 现读：RAID5 为 `[4/4] [UUUU]`、Btrfs 可用约 10.83 TiB；SSH/SMB/同步备份守护和 Docker active。但三个已登记备份目录均为空，定时器列表没有备份 timer，无法证明 NAS 已收到 PVE、fleet-state 或 Model 副本。NAS `xiamingxing` 不是免密 sudo。尚未启动大容量复制，先明确数据源/排除/保留/恢复责任，再做小范围恢复验收。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0744-cst-存储中枢-nas-与账号当前复核)。

**2026-12-06 07:40 CST：**B `unit-net-01` 已应用网络中枢访问修复，`B_HUB_ACCESS_APPLIED` 回执包含配置前后摘要和备份。MBP 当前复核 A/B 的 DNS UDP/TCP 都解析服务名到 B；B 的 CoreDNS、Nginx active，本机正确 SNI 下 health/readiness 正常。当前 HTTPS 命令用了 `-k`，TLS 正式信任以 07:32 M4 探针 PASS 为准。网络物理兜底仍未闭环：四台 Mac Wi-Fi 均未关联，Mac 02 的 USB Ethernet 接口不存在，235H A/B 第二网口无载波且无线 DOWN；未做拔线切换。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0740-cst-b-网络中枢应用回执与当前服务复核)。

**2026-12-06 07:08 CST：**网络中枢 B 修复后，M4 正式探针验证 A/B DNS UDP/TCP 与 B HTTPS/TLS/liveness/readiness 全通过；04 的 A/B DNS 查询也恢复。04 到 B 的 9443 仍不可达，服务白名单/尾网授权范围尚未包含 04。正式维护账仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，说明中枢服务修复不代表节点运维各项完成。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0708-cst-网络中枢验收与全舰队维护账复查)。

**2026-12-06 07:06 CST：**B 网络中枢受控 ACL/DNS 修复已应用并留备份。M4 正式健康探针现测 A/B DNS UDP/TCP 全 PASS，B HTTPS、TLS、liveness、readiness 全 PASS；04 从 A/B 都能查询到指向 B 的服务记录。04 自身 TCP/9443 仍超时，当前 B HTTPS 白名单只覆盖获准运维客户端；如需让 04 读取摘要，要再审 Tailscale grant 和源地址白名单。物理 WAN 故障域及后端 HA 未改变。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0706-cst-b-网络中枢修复后验收)。

**2026-12-06 07:03 CST：**04 的外置 Model 候选启动器只读 `--check` 失败：现役 oMLX `model_dirs` 只有内置目录，候选要求内置与外置视觉模型目录同时列入；外盘虽挂载且模型目录存在，但还不能切换。没有改配置或重启服务。需先修正候选配置契约并获得后台外置卷 TCC 许可，再做可回退的单模型推理验收。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0703-cst-04-外置-model-候选启动器复核)。

**2026-12-06 06:58 CST：**04 已再次开机并可经 MBP SSH/Tailscale 管理，当前仍停在 loginwindow；Tailscale 系统 LaunchDaemon 在线。Model UUID 已挂载，oMLX healthy、识别 2 个模型但 `loaded_count=0`，活动模型根仍未接到外置盘；Time Machine 仍未配置目标。未做现场登录、磁盘或推理配置变更。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0658-cst-04-再次开机后的无头管理与-model-接线)。

**2026-12-06 06:28 CST：**四台单位 Mac 均可 SSH，默认路由都走有线 en0，Wi‑Fi 均未关联；`xiamingxing` 均在本机 admin 组。01/03/04 的系统 Tailscale LaunchDaemon 正在运行；02 使用不同服务标签，原生 CLI 确认为 `Running/Online`。04 停在 loginwindow 时仍可管理，Tailscale 在线；Model 卷已挂载，oMLX health 为 healthy，但 `loaded_count=0`，不能算模型推理验收。当前没有已验证的备用物理上联，Tailnet 不能替代它。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0628-cst-四台单位-mac-登录前网络与本地管理员复核)。

**2026-12-06 05:30 CST：**04 当前停在 loginwindow，MBP 严格 SSH 实连成功；Tailscale 经其实际 socket 为 `Running/Online`，MagicDNS 为 `unit-mac-04.starling-lungfish.ts.net`。系统 LaunchDaemon 配置 `RunAtLoad + KeepAlive`，FileVault Off、sleep=0、AC 恢复自动开机开启，支持启动后无桌面登录恢复管理；没有主动重启做冷启动验收，WindowServer panic 根因未知。Model 卷已挂载，但 oMLX `loaded_count=0` 且没有显式 `model_dirs`；Time Machine 仍未配置。04 查询 A DNS 成功，查询 B 仍 `REFUSED`。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0530-cst-04-登录窗口下的远程恢复复验)。

**2026-12-06 05:38 CST：**M4 正式维护账刷新为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory 和 snapshot 有效/新鲜；这不是离线机器计数。手动通用 service-health 读数：A DNS 全部 PASS；B DNS `DNS_ERROR`，HTTPS 的 TLS 身份 PASS 但请求/liveness/readiness 失败。M4 现役 300 秒周期尚未调用通用服务探针，仍没有该探针的周期告警闭环。B 修复需 `ops` 交互 sudo，后续由 M4 和 04 复验。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0538-cst-m4-维护账与网络服务探针刷新)。

**2026-12-06 07:59 CST：**04 仍在 loginwindow，但 MBP 严格 SSH 实连 Tailnet 地址 `100.106.3.109`；系统 `tailscaled` LaunchDaemon 和 headless oMLX 服务均运行。Model UUID 已挂载，运行中的 Python 解释器来自 `/Volumes/Model`；oMLX 健康但 `loaded_count=0`，外盘模型推理仍待实测。当前已证明无桌面登录时 Tailnet SSH 可用，尚未替代下一次冷启动/panic 验收。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0759-cst-04-登录窗口下的-tailscale-与外置-model-运行态复核)。

**2026-12-06 08:01 CST：**A/B DNS UDP/TCP 都解析运维名到 B，B liveness/readiness 应答正常；04 登录窗口仍可经 Tailnet 管理，但 Wi-Fi 未关联，不能作为有线备用出口；1TB Time Machine 盘仍未选择为目标。服务入口与单后端状态、TLS 信任边界及现场链路限制见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0801-cst-网络中枢修复与-04-双路径现况复核)。

**2026-12-06 08:03 CST：**M4 现役服务探针再次验证 A/B DNS UDP/TCP 与 B HTTPS/TLS/liveness/readiness 全部 PASS；全舰队维护账仍为 `PASS=0 PENDING=23 BLOCKED=14`。该结果不证明物理链路或后端具备自动故障切换。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0803-cst-ab-与服务入口正式健康复验)。

**2026-12-06 08:10 CST：**PVE 最近备份任务和 PBS 校验均通过，但 `backup-staging`/`backup-hdd` 是同一系统 NVMe 上的同卷目录；独立 PBS 副本落在另一台主机的 238.5GB 系统 SSD。NAS 大容量存储尚未证实接入，且代表性隔离还原未验。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0810-cst-pve-备份任务校验与介质故障域审计)。

**2026-12-06 08:15 CST：**B `unit-net-01` 用户应用访问修复后，复核 DNS pilot/Nginx active、正确 SNI 的 `/healthz` HTTP 200，A/B DNS UDP/TCP 都解析到 B；后端仍是单点。四台单位 Mac 的 `xiamingxing` 都在 admin 组，01/04 有 `NOPASSWD: ALL`，02/03 未见全权免密规则但有单命令免密项。下一步先盘明 sudoers 来源和恢复入口，再最小化收敛。Wi‑Fi 无已验证备用链路；Model 外盘启动器已运行但无已加载模型/推理证据；PBS/NAS 恢复链的缺口见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0815-cst-b-网络中枢应用后即时复核与单位-mac-本地管理员审计)。

**2026-12-06 08:18 CST：**01/04 的 `NOPASSWD: ALL` 均来自 `/etc/sudoers.d/99-remote-setup-tmp`，`visudo -c` 通过；02/03 非交互 sudo 拒绝，未能读到其规则来源。暂不删可能影响恢复的临时规则，待查创建来源、任务依赖及备用管理员后再做受控最小化。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0818-cst-单位-mac-sudoers-来源追溯)。

**2026-12-06 08:22 CST：**235H A/B 的备用 `enp170s0` 均 NO-CARRIER、Wi‑Fi `wlo1` 均 DOWN；仅 `enp171s0` 有载波，默认路由共用 `192.168.77.1`。Tailnet 管理在线，但没有已接通的第二物理链路或独立路由器故障域。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0822-cst-235h-网络中枢双节点接口与上联故障域复核)。

**2026-12-06 08:24 CST：**运维中枢 M4 正式探针复验 A/B DNS UDP/TCP、B HTTPS/TLS/liveness/readiness 全 PASS；全舰队准入账仍为 `PASS=0 PENDING=23 BLOCKED=14`。端点健康通过不等于其余节点已完成维护准入。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0824-cst-运维中枢正式健康与维护账刷新)。

**2026-12-06 08:27 CST（字段核对更正）：**04 的 Model 卷已挂载，存在 `muse-glimmer-30b-4bit` 权重目录；oMLX LaunchDaemon 使用 App 内部 Python，正确字段 `settings["model"]["model_dirs"]` 只有内部模型根，`loaded_count=0`。先前顶层查询 `model_dirs=[]` 是字段读错。未取 API 密钥、未加载 30B 模型。候选 v2 预检通过，但超时实现不符合有界子进程合同，不可直接部署；外置 Model 推理迁移未完成。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0827-cst-128g-studio-model-当前运行时与模型根复核)。

**2026-12-06 08:33 CST：**用户在 B `unit-net-01` 应用网络中枢访问修复并收到 `B_HUB_ACCESS_APPLIED`，包含配置前后摘要与备份路径；随后严格 HostKey SSH 读回 CoreDNS/Nginx active、B 本机正确 SNI 的 `/healthz` 为 up。M4 随后正式服务探针复核 A/B DNS UDP/TCP 和 B HTTPS/TLS/liveness/readiness 全部 PASS，维护账仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`。这仍不证明后端自动故障切换；Model 配置的字段读法更正及候选部署限制详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0827-cst-128g-studio-model-当前运行时与模型根复核)。

**2026-12-06 08:38 CST：**已在 04 安装版 oMLX 0.8.4 源码确认 `OMLX_MODEL_DIR` 与多目录发现行为；候选 v3 改用有界子进程实现，已在目标机通过 stdin 执行只读预检，确认登记 UUID 的 Model 卷已挂载。现役 LaunchDaemon 仍是 v1，未切换；后台 TCC 外置卷授权、模型发现和真实推理未验收。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0838-cst-04-model-启动器候选-v3-预检)。

**2026-12-06 08:45 CST：**精确检索仍未找到 01/04 `99-remote-setup-tmp` 的创建者。旧 A 回滚包的 15 分钟回退尚缺现场终端恢复验收；2026-12-03 sudo 普查的 662 条命令来源归属不明，不能直接撤销免密权限。30 天统一日志查询已因无输出中断，未做账号变更。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-0845-cst-mac-sudo-规则来源追踪与权限收敛门槛)。

**2026-12-06 10:02 CST：**从 M4 正式服务健康观察器实测 A/B DNS（地址＋UDP/TCP）与 B HTTPS（TLS 指纹/有效期＋健康＋readiness），3 个登记端点均 PASS。与此同时 A/B 第二物理口无载波、Wi-Fi 未关联；285h-01/03/04 第二口 DOWN，i9 Wi-Fi DOWN，exec-host-01 只有一个实体 NIC。故这是服务健康通过，不是故障接管通过；需现场接通独立链路并逐台实测。维护账仍 `PASS=0 / PENDING=23 / BLOCKED=14`。详见[网络中枢与链路复测](2026-12-02-FLEET-NETWORK-OPTIMIZATION-PLAN.md#2026-12-06-1002-cst-中枢网络健康与物理链路复测)。

**2026-12-06 10:05 CST：**从 M4 严格 SSH 只读复核单位 NAS：4 盘 RAID5 当前 `[UUUU]`，约 11 TB Btrfs 已用 41 GB；12.7 TB USB ext4 已挂载但仅约 2.1 MB 已用。管理 SSH/HTTPS 的 LAN 与 Tailnet 路径可达，SMB/NFS 仅 LAN 端口可达；端口可达不等于共享鉴权/恢复通过，同机 USB 盘也不等于独立故障域备份。详见[NAS 存储面复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1005-cst-单位-nas-存储面与备用管理入口复核)。

**2026-12-06 10:06 CST：**在 `exec-host-01` 核对 PVE 存储目标：`backup-staging` 与 `backup-hdd` 是同一 ext4 文件系统上的父目录/子目录；`bot-05-pbs` 是另一台主机；PVE 当前未配置 NAS 为备份目标。NAS 数据阵列和 USB 盘在线/挂载，不代表已纳入备份或恢复链。详见[存储目标接线复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1006-cst-pve-实际备份目标与-nas-接线复核)。

**2026-12-06 10:10 CST：**MBP 的 Tailscale peer 视图为 25 peers/23 online/23 tagged；本机 `mobile-mac-01`、在线 `mbp-5-rex` 和离线 `mobile-phone-01`（旧名 `localhost`）仍启用 KeyExpiry。已把规则改为按设备所有者/用途逐台判断：人的终端保留到期保护，机器 Tag 不能作为批量关闭依据。07:24 管理台快照仍是单一 Owner、无人员组；因此先不创建虚构用户组，也不改密钥到期、Tag 或离线设备。详见[Tailnet 身份现读](2026-12-02-FLEET-NETWORK-OPTIMIZATION-PLAN.md#2026-12-06-1010-cst-tailnet-设备身份与-keyexpiry-现读)。

**2026-12-06 10:15 CST：**B `infra-net-01` 收到 `B_HUB_ACCESS_APPLIED` 后已通过独立只读 SSH 复核：CoreDNS/Nginx active，DNS UDP/TCP 监听、B HTTPS health 应答正常，A/B DNS 查询都指向 B。当前执行端系统信任库不信任该自签证书，`curl -k` 不作为 TLS 验收；正式 TLS 结果以 Fleet Ops 专用 trust-dir 探针为准。两台 DNS 仍将业务名解析到同一 B 后端，未验证故障接管。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1015-cst-b-网络中枢访问修复后独立复核)。

**2026-12-06 10:17 CST：**128G Studio 的 Model APFS 卷已挂载、oMLX LaunchDaemon running，但只读查看现役配置发现 `model_dir`/`model_dirs` 仍指向内置盘 `/Users/xiamingxing/.local/share/work-agent/models`，readiness 的 `db` 仍为 `Not connected`。尚未切换外置模型根、授权 TCC、加载或推理。详见[Model 盘接线复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1017-cst-128g-studio-model-盘接线配置现读)。

**2026-12-06 10:19 CST：**M4 正式维护账仍 `PASS=0 / PENDING=23 / BLOCKED=14`，登记的 A/B DNS、B HTTPS 三项 service health PASS。但权威 M4 的五分钟 `tools/cycle.sh`/`collect.py` 没有调用 `tools/service_health.py`，服务健康还不是持续自动采集；M4 checkout ahead 4 且维护 runbook 有脏改，本轮没有改它。后续由 Fleet Ops owner 整合 checkout 后，再接入唯一周期并补告警/超时/不可判验收。详见[全舰队健康采集接线复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1019-cst-运维中枢全舰队健康采集接线复核)。

**2026-12-06 10:20 CST：**四台 PVE 的具名 `xiamingxing-audit@pve` HTTPS 只读审计权限已另行验收，但 maintenance ledger 的 `management_access` 仍 PENDING。只读代码确认 `maintenance_check.py` 仅消费逐机 maintenance receipts，不读取 PVE ACL/API，因此这不是“审计账号验证失败”，也不能自动把只读审计权限记成运维准入 PASS。需先由 Fleet Ops owner明确该状态代表只读管理观察还是执行维护权限，再走官方回执流程。详见[维护准入与 PVE 审计证据边界](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1020-cst-维护准入账与具名-pve-审计账号的证据边界)。

**2026-12-06 10:22 CST：**M4 只读链路复测为 5/12 节点达到各自目标；A/B、UM870、i9 只有 1GbE，285h-02 只有 100Mb/s，多台第二口/Wi-Fi 未连接。i9 的脚本分支因 IP 主机密钥不匹配报 ERR，但通过权威 `compute-i9` 别名并显式严格校验后确认在线、有线 1Gbps、Wi-Fi DOWN。详见[有线速率与物理备用口复测](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1022-cst-全站有线速率与物理备用口复测)；不得把链路速率达标当作故障接管通过。

**2026-12-06 10:25 CST：**128G Studio 的 Model 与 TimeMachine 两个 APFS 卷都在线；Model 1.9 TiB 中已用 915 GiB、可用 993 GiB，且含 LMStudio、SteamLibrary、DockerDesktop、Microsoft 等多种数据，不能格式化为纯模型盘。TimeMachine 卷仅用约 956 KiB，`tmutil` 仍无已配置目标；oMLX 模型目录仍指向内置盘。详见[存储现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1025-cst-128g-studio-model-与-time-machine-存储现读)。

**2026-12-06 10:28 CST：**从运维中枢复验，A/B CoreDNS UDP/TCP 与 B HTTPS/TLS/readiness 三项健康全 PASS；全舰队维护账仍 `PASS=0 / PENDING=23 / BLOCKED=14`。网络速率基线未变：A/B 与 285H-01/03 为 1GbE、285H-02 为 100MbE，备用以太网/Wi-Fi 尚未接通。注意 `verify_25g_cutover.py --json` 的 `ok=true` 仅表示 SSH 采集成功，不代表 `expect` 速率达标；i9 硬编码 IP 触发 HostKey 错误也不代表离线。详见[网络规划](2026-12-02-FLEET-NETWORK-OPTIMIZATION-PLAN.md#2026-12-06-1028-cst-网络探针语义与中枢健康复验)。

**2026-12-06 10:31 CST：**在中枢蓝图增加管理路径依赖矩阵，区分 Tailnet、单位 LAN、M6、Thunderbolt、DNS/Nginx 服务入口和现场 break-glass 的共享故障域。当前两台 DNS 与 B HTTPS 健康，但业务后端仍单点 B；MBP/M6 的 Tailnet 管理仍依赖目标单位有可出网上联，Thunderbolt 只覆盖 Mac 救援。不能把多个连接地址计成端到端高可用。详见[管理路径依赖矩阵](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#管理路径依赖矩阵)。

**2026-12-06 10:35 CST：**补齐当前存储副本/故障域矩阵：PVE 两个本地 storage ID 实际共用一个文件系统，PBS 有近期备份对象但尚无 verify/隔离还原证据；NAS 与其机箱 USB 盘未成为已验证 PVE 备份目标；Studio TimeMachine 卷已接入但尚无 destination/首备。Model 卷含混合数据，不作为备份介质或抹盘候选。详见[存储副本与故障域](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#当前存储副本与故障域)。

**2026-12-06 10:37 CST：**MBP 实测家庭侧 PVE LAN 不通、Tailnet HTTPS 匿名 `401` 且证书校验通过；`um870_monitor.sh --pve-auto-only` 实际走 Tailnet 并完整读回存储和 VM 检查 `PVE_ONLY_OK`。M4 单位 LAN 同样通过严格 HTTPS 证书校验。128G Studio Model 卷仍挂载但 oMLX 正式模型根仍在内置盘、仅发现 2 个且未加载；TimeMachine 仍无已配置 destination。详见[双路径与 Model 现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1037-cst-pve-双路径-https-与-128g-studio-model-现读)。

**2026-12-06 10:39 CST：**M4 手动健康探针复核 A/B DNS 与 B HTTPS/TLS/readiness 全 PASS，维护账仍 `PASS=0 / PENDING=23 / BLOCKED=14`。正式 Fleet Ops 周期仍未调用 `service_health.py`；M4 checkout ahead 4 且维护 runbook 有未提交改动，本轮没有编辑它或写入回执。详见[中枢健康与正式周期接线](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1039-cst-中枢健康现读与正式周期接线复核)。

**2026-12-06 10:42 CST：**A/B CoreDNS 均 enabled/active；B 的正式 Nginx 入口 active。A 的通用 Nginx unit 被 mask，但独立 LAN standby HTTPS 单元 active，只提供自签证书 health 页；MBP 经 A Tailnet IP 请求该端口被拒绝，不能视为跨站业务冗余。两台 Tailscale Services 列表为空。详见[网络服务现役复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1042-cst-ab-网络服务现役与-tailnet-service-复核)。

**2026-12-06 10:47 CST：**从 M4 只读 PVE task API 刷新最近 30 个任务：11 条 `vzdump` 全部 `OK`，最新一条为今天 01:30 CST。PBS 最新 verify 本轮未能独立读取；不能用 PVE 作业状态代替 PBS 校验或隔离恢复验收。详见[备份任务状态刷新](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1047-cst-pve-近期备份任务状态刷新)。

**2026-12-06 10:49 CST：**权威 M4 刷新维护账仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，inventory/snapshot `OK/FRESH`；A/B DNS UDP/TCP 与 B HTTPS/TLS/readiness 全 PASS。此为端点健康现读，不代表正式周期持续采集或故障切换已验收。详见[运维中枢与网络端点健康刷新](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1049-cst-运维中枢与网络端点健康刷新)。

**2026-12-06 10:50 CST：**维护账逐节点读数中，14 个 BLOCKED 有 12 个样本为 UP、2 个分别为 DOWN/SKIPPED；BLOCKED 代表准入证据缺口，不等同设备断电。可选 `bwg2` 虽样本 DOWN 仍在 PENDING。详见[维护账逐节点分布](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1050-cst-全舰队维护账逐节点分布)。

**2026-12-06 10:54 CST：**通过 M4 → PBS 容器只读复核最新 `verify-backup1`：任务状态 OK，3 个备份组各自最新快照均为 0 errors；旧快照按 `recently verified` 策略跳过。PVE 最近 11 条备份任务亦全 OK。尚未做 VM/CT 隔离还原及应用数据核验。详见[PBS 最新 verify 日志](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1054-cst-pbs-最新-verify-任务日志复核)。

**2026-12-06 10:56 CST：**128G Studio 的 Model 卷仍已挂载、容量 2TB 且含混合数据；现役 headless LaunchDaemon 包装脚本只允许 oMLX 使用内置模型根，外盘尚未迁入推理路径，`loaded_count=0`。Time Machine 仍未配置目标。详见[Model 盘迁移状态](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1056-cst-128g-studio-model-盘迁移状态复核)。

**2026-12-06 12:59 CST：**只读抽查四台 PVE：285h-01、unit-hv-03、unit-hv-04 目前各只有 `nic1` 有 carrier，`nic0` down；exec-host-01 `nic0` 有 carrier。四台默认路由均经 `vmbr0 → 192.168.77.1`。可达不等于双链路冗余；备用口接线与交换机故障域待现场确认。详见[宿主物理链路抽查](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1259-cst-pve-宿主物理链路冗余只读抽查)。

**2026-12-06 13:01 CST：**128G Studio 的 Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载，LM Studio/MLX 与 oMLX/LiteLLM 相关端口都在本机监听；健康/models 接口均返回 200，但未发起真实推理验收。Time Machine 仍无已配置目的地。Model 盘是现役服务依赖，不能视为空盘或随意卸载；TimeMachine 仍需现场配置目标并验证首备/恢复。详见[Model 与 Time Machine 现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1301-cst-128g-studio-model-与-time-machine-即时复核)。

**2026-12-06 13:02 CST：**128G Studio 当前停在 loginwindow 时，Tailscale 与四个推理相关系统 LaunchDaemon 均为 running；Model 挂载任务配置为开机触发/每 60 秒重试，卷此刻已挂载。说明服务当前不依赖 Aqua 登录，但未完成断电冷启动和真实推理验收。详见[loginwindow 服务启动链](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1302-cst-128g-studio-loginwindow-下系统服务启动链复核)。

**2026-12-06 13:04 CST：**单位四台 Mac 当前 SSH/22 和 Tailnet 均可用；01–03 有用户桌面会话，04 停在 loginwindow。四台 LaunchDaemon label/socket 形态有差异；仅 04 当前证明无 Aqua 登录仍可管理，不能把这个结果套到其他三台。详见[Mac 管理链复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1304-cst-单位四台-mac-管理链横向复核)。

**2026-12-06 13:05 CST：**Fleet Ops 总账再刷新仍为 `PASS=0 / PENDING=23 / BLOCKED=14`，inventory/snapshot `OK/FRESH`；5 条调度声明一致，较 12:52 无变化。详见[总账刷新](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1305-cst-fleet-ops-总账与调度声明刷新)。

**2026-12-06 13:07 CST：**四台 PVE 均有具名审计主体 `xiamingxing-audit@pve`，本地 `fleet-auditors` 组映射 `FleetNodeObserver`（仅 `Sys.Audit`），ACL 仅授予各自节点路径。PVE 审计层已形成一致基线；不代表其他 Linux/macOS/Tailnet 账号治理完成。详见[PVE 审计组复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1307-cst-四台-pve-审计组与节点-acl-复核)。

**2026-12-06 13:08 CST：**订正 i9 账号记录：`ops` 在 sudo 组且可全量 sudo（需交互认证），`lbworker` 不可 sudo；235H A 的 `ops` 还有 `NOPASSWD: ALL`，B 需交互认证。未改权限；任何收敛前先核自动化消费者和恢复入口。详见[Linux 管理账号复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1308-cst-i9-与-235h-linux-管理账号权限刷新)。

**2026-12-06 13:11 CST：**修复 MBP 的 Fleet Ops SSH Include 顺序并先备份原配置；`bot-01..08` 全部在严格 HostKey 下 SSH 可达。当前别名均用 root；仅 bot-01 有全量 `NOPASSWD: ALL` 的 ops，02–08 没有 ops/lbworker 与 sudo。bot-05 是 PBS 基础设施节点，不属 worker。详见[Bot 账号与别名复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1311-cst-bot-账号面与-mbp-ssh-别名恢复)。

**2026-12-06 13:13 CST：**交叉检查 `/sys/class/net/*/device` 确认 bot-01..08 每台只有一张设备型物理网卡，8 台默认路由均经 `192.168.77.1`；Tailscale 依赖同一上游，不能覆盖网关/交换机/WAN故障。现场网络故障切换事项已登记到 `tasks/USER-ACTIONS.md`。详见[Bot 物理链路复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1313-cst-bot-物理上联与默认路由只读抽查)。

**2026-12-06 13:16 CST：**补全跨平台逻辑账号角色模型和逐机准入步骤：PVE 节点级审计组是当前已验证样例；Bot/Linux/macOS/NAS/云主机与 Tailnet 的组/权限不能按同名视为等价，批量收权需先确认 owner、服务消费者和独立恢复通道。详见[账号角色准入模型](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1316-cst-跨平台账号角色与逐机准入模型)。

**2026-12-06 13:20 CST：**NAS 本地只读账号抽查看到 `xiamingxing` UID 1000 属于 `admin/users/ughomeusers`，非交互 sudo 要求密码；这不能替代 UGOS Web 管理或 SMB ACL 验收，尚未改账号。详见[NAS 管理身份复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1320-cst-nas-本地账号与管理组只读抽查)。

**2026-12-06 13:21 CST：**运维中枢总账刚刷新为 `PASS=0 / PENDING=23 / BLOCKED=14`，inventory `OK`、snapshot `FRESH`；维护准入仍无 PASS 项。详见[维护总账刷新](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1321-cst-运维中枢只读总账刷新)。

**2026-12-06 13:24 CST：**128G Studio 当前 SSH/Tailscale 可达，Model 已挂载且被现役接口使用；TimeMachine 卷仍未注册为备份目标。`unit-mac-04` 生成 SSH alias 的 Tailnet IP 已过期，MagicDNS 手写覆盖未生效；Fleet Ops checkout 落后且有未提交改动，已登记先整合再修 SSOT。详见[128G Studio 与名址复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1324-cst-128g-studio-model备份与-ssh-名址复核)。

**2026-12-06 13:27 CST：**网络中枢 A/B CoreDNS 地址、UDP/TCP 与 B HTTPS/TLS/liveness/readiness 现读全 PASS；运维维护总账仍 `PASS=0 / PENDING=23 / BLOCKED=14`。通用服务探针尚未接入正式周期，所以这是手动健康快照，不是持续监控或故障切换验收。详见[网络中枢健康与运维总账复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1327-cst-网络中枢健康与运维总账复核)。

**2026-12-06 13:31 CST：**已核对唯一 hub 周期、`service_health.py --output`、collector 告警确认和 HawkUI 投影的接线接口；当前仍未把 A/B DNS 与 B HTTPS 读数写入正式周期状态。M4 Fleet Ops checkout ahead 4 且维护 runbook 有未提交改动，本轮未修改现役 checkout；已把隔离工作树实现与验收步骤加入 TODO。详见[网络健康周期接线接口复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1331-cst-网络健康周期接线接口复核)。



**2026-12-06 15:16 CST：**NAS `syncbackup_serv` 虽 active，但 unit disabled；运行约 4 天 4 小时，systemd timers 中未见备份/同步 timer（仅 `dpkg-db-backup.timer`）。三个登记目标目录为空，配置备份 mtime 停在 11/09。尚不能判定实际应用调度/写方；未启服务、未写备份或改权限。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md)。



**2026-12-06 15:19 CST：**新增现场故障快速处置卡，覆盖单机 SSH、DNS 单解析器、B 服务单点、站点出口、Mac 登录窗口和 NAS 备份六类故障；每类分开写判别、当前可用恢复入口、停止条件与复原验收。当前仍未具备 A/B 后端自动切换或独立 WAN 的现场条件；所有需现场演练项进入 `tasks/USER-ACTIONS.md`。本轮仅整理运行步骤，未更改生产网络/设备配置。

**2026-12-06 15:24 CST：**128G Studio 的 `/Volumes/Model` 上 Devstral Small 2 24B 8-bit 经本机 8082 完成一次限量真实推理（HTTP 200、非空、stop，0.45 秒）；确认外盘 MLX 服务确实工作。原生 oMLX 是否用外盘、冷启动全链路和 Time Machine 仍待独立验收。详见[Model 外盘真实推理验收](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1524-cst-128g-studio-model-外盘真实推理验收)。

**2026-12-06 15:26 CST：**从 MBP 严格固定主机密钥连接 M4，手动复测 A/B CoreDNS UDP/TCP 与 B HTTPS/TLS/liveness/readiness，3/3 endpoint PASS。结果仅在终端输出，未接入周期或告警，自动故障切换仍未验收。详见[网络中枢健康现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1526-cst-m4-网络中枢健康现读)。

# 2026-12-06 15:49 CST Tailnet 服务发布面现读



 MBP 的 Tailscale backend 为 Running、本机 Online；单次快照为本机加 24 peers 共 25 台，当前本机加 23 peers 在线（`home-mac-02` 最近出现 39 分钟前）。MBP 的 `tailscale serve status --json` 为空，`tailscale service list` 无服务，当前没有从 MBP 发布 Serve/Service 的证据。已记入中枢蓝图和 USER-ACTIONS P2：先选择一个只读服务受控试点，测试允许/拒绝和撤销，再扩展。此快照不是业务健康或 HA 证明。

# 2026-12-06 15:53 CST 单位 Mac Tailscale 状态现读



从 MBP 以严格 SSH 逐台读取 unit-mac-01..04，使用各自 daemon 的正确 socket 后四台均为 Backend Running、Online=true，MagicDNS 身份与机器相符。01/03/04 默认 CLI socket 会报连不上本地 daemon，是读错 socket，不是 Tailnet 离线。此读数不证明无人值守冷启动恢复；仍需维护窗口逐台验收。详见[中枢蓝图](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1553-cst-单位四台-mac-的-tailscale-控制面状态复核)。

# 2026-12-06 15:54 CST 128G Studio 存储现读



`unit-mac-04` 的 Model 与 TimeMachine 两个 APFS 卷均按原 UUID 挂载；Time Machine 尚无已配置目标。oMLX 8000 与外盘 MLX 8082 健康路径均 HTTP 200，但没有据此推断原生 oMLX 正在使用 Model 盘或已完成冷启动验收。详见[存储与服务复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1554-cst-128g-studio-存储挂载与服务即时复核)。

# 2026-12-06 15:56 CST NAS 备份调度追查



NAS `syncbackup_serv` daemon active 但 unit disabled，进程自 12-02 启动；当前未发现 systemd timer、反向依赖或 `/etc/cron.*` 备份条目。该 daemon 是 UGOS 厂商服务，管理用户读不到 journal，故应用内任务调度仍未知。TODO 已写明需要从 UGOS 页面核对调度/最近执行，再做备份与单文件恢复；未改服务或权限。详见[NAS 调度证据](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1556-cst-nas-备份守护服务调度来源追查)。

# 2026-12-06 15:57 CST Tailnet 设备标签现读



MBP peer snapshot 显示 Tailnet 已使用 `hub/hv/inference/net/ops/storage/worker` 七类设备 tag。注意 `tag:worker` 包含 compute-i9-01 的 `unit-node-04`，职责分类疑似偏差；peer snapshot 不含 ACL/grants，且两种身份主体不等于 Owner 数或人员组。已登记 owner 对照 Fleet Ops SSOT 和官方 policy 校准的 P1，未改标签/策略。详见[Tailnet 分类审计](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1557-cst-tailnet-设备标签与角色分类只读盘点)。



# 2026-12-06 16:50 CST Tailnet tag 与 Fleet Ops 多职能节点对账



已用 `fleet-ops/inventory/hosts.toml` 复核标签职责：`unit-node-04`（compute-i9-01）确实是 `compute` 而被标为 `worker`；`unit-mac-03` 为 `compute/ops/app` 多职能节点，保留 `hub/inference` 多标签合理。尚未读取正式 policy 的 `tagOwners/grants`，因此没有改标签或 ACL。详见[Tailnet 多职能节点对账](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1650-cst-tailnet-tag-与-fleet-ops-多职能节点对账)。

**2026-12-06 19:29 CST：**A 上 Tailscale 只读 observer timer 每 15 分钟成功刷新；19:15 快照仍在有效期内，安全落盘。授权设备 27/连接 26，Grants 25、Split DNS route 1；Services 与 App Connector 均为 0。observer 未提供人员组/成员映射，也不负责发布 Service；不把自动观察误当成自动配置。详见[Tailnet observer 与服务目录现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1929-cst-tailnet-observer-自动刷新与服务目录现读)。

**2026-12-06 19:37 CST：**128G Studio 存在 4 个 oMLX 相关系统 LaunchDaemon；headless 原生服务明确限制使用内置模型目录，另有 Model 盘内运行的独立 gateway。外盘已承载代码环境不等于原生 oMLX 已切换或外盘模型推理已通过。先查清四个 launchd 项及消费者，再隔离 canary；本轮未改配置、服务或触发推理。详见[128G Studio oMLX 多启动项复核](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1937-cst-128g-studio-omlx-多启动项与-model-盘运行关系复核)。

**2026-12-06 19:42 CST：**A 的 Tailnet observer timer active，19:30 周期成功、快照新鲜至 20:00：设备 27/在线 26/Grants 25，Services 和 App Connector 均 0。observer 报 `policy=changed`，但不存规则正文，变化内容和影响面未知；暂不修改人员组、tag、Grants 或发布 Service，先取完整现役策略与审计版本。详见[Tailnet observer 策略变化摘要](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1942-cst-tailnet-observer-刷新与策略摘要变化)。

**2026-12-06 19:47 CST：**M4 `com.fleetops.cycle` 正在运行（PID 8490、最近退出码 0），单位网探针 capsule 在 19:46:05Z 被刷新，5 个 Bot worker 与 PBS 均 `UP/VERIFIED`；`maintenance_check --summary` 仍是 `PASS=0 PENDING=23 BLOCKED=14`。此现役探针不覆盖 A/B DNS/HTTPS 告警闭环。详见[M4 连续周期与维护账现读](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-1947-cst-m4-现役周期连续样本与维护账复核)。

**2026-12-06 20:24 CST：**在 MBP 本机用 Tailscale CLI 只读取数：本机 Backend Running/Online，Serve 本地配置为空；system LaunchDaemon 配为 RunAtLoad/KeepAlive。network map 有 24 条 peer 记录（含 localhost），其中 22 online、2 offline（`unit-node-04` 与 `夏明星的MacBook Pro (2)`）。此 CLI 不是全局 roster/policy/API 读取，且 Serve 状态只属于 MBP；不能据此判断全 Tailnet 没有 Services/Apps/Grants。管理台浏览器通道仍不可用，未改设备或策略。另发现 MBP Tailscale daemon 配有 `127.0.0.1:7890` 代理依赖，后续需单独核验无 GUI 冷启动时代理与 Tailnet 的恢复顺序。详见[MBP 本地 Tailscale CLI 只读现状](2026-12-05-FLEET-HUBS-IDENTITY-AND-RESILIENCE-BLUEPRINT.md#2026-12-06-2024-cst-mbp-本地-tailscale-cli-只读现状)。
