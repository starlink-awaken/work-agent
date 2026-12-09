### 2026-12-06 18:23 CST 128G Studio Model 卷与原生 oMLX 认证目录复核

通过 `unit-mac-04` 现有严格 SSH alias 只读核验：Studio 主机名正确；Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载在 `/Volumes/Model`，2.0 TB。oMLX `127.0.0.1:8000/health` HTTP 200；使用本机配置中的认证凭据，在内存中访问只读 `/v1/models`，只输出路径计数，不输出密钥或模型名：目录共 2 个，两个均报告内部路径，外置 `/Volumes/Model` 路径为 0。当前 `~/.omlx/settings.json` 的 `model.model_dirs` 为内置 `/Users/xiamingxing/.local/share/work-agent/models`。因此当前 Model 盘已经物理迁至并挂载在 128G Studio，但原生 oMLX 目录发现/推理链尚未迁到外盘；这不否定此前外盘 MLX 服务的真实推理证据。另 `tmutil destinationinfo` 仍为 `No destinations configured`，本次未选择备份盘或启动备份，遵循“暂缓设置”决定。下一步仅在具备维护窗口并先完成模型根权限/TCC、回滚及冷启动方案后，单独验收 oMLX 外盘接入；Time Machine 目标与首备另行处理。

### 2026-12-06 18:19 CST i9 Wi-Fi 备用资料状态补记

检查 MBP 本机 `~/.local/state/work-agent/i9-wifi-input.tNr2sGlD/wifi-profiles.toml` 的文件权限与 TOML 结构，没有读取或输出 SSID、用户名、密码等值。该文件归属 UID 501、权限 `0600`，其中有 3 组 profile 且必需字段已填写。它只是 MBP 上的本地输入资料，不代表凭据已安装到 i9，也不证明热点在 i9 当前地点可用。结合 18:13 经 M4 的只读实测，i9 的 `wlo1` 仍 DOWN；没有启动网络切换，也没有远程写入凭据。将现场备用热点试点保留为 P2：维护时确认独立于 `.77.1` 的真实上游，再用现有有界自动回滚流程验断线、重新连入、DNS、回切和复原。不得把 profile 值复制到仓库、工单、共享记忆或终端回执。

### 2026-12-06 18:13 CST i9 主备网络地址与机器锚点复核

从 MBP 严格 SSH 到权威 M4 `unit-mac-03`，再使用 M4 上已登记的主机密钥、root SSH 身份只读登录 i9 `unit-node-04`。主机名与资产相符；`enp3s0` 为 UP，MAC `00:e0:4c:b5:03:41`，LAN 地址 `192.168.77.215/24`，默认路由经 `192.168.77.1`。Tailscale `BackendState=Running`、`Online=true`，地址 `100.99.19.109`，这是另一种管理寻址方式，但仍依赖同一站点出口。无线 `wlo1` 为 DOWN、无地址；`nmcli` 未安装，故不推断无线配置是否已保存，但当前没有第二条活动物理上网路径。MBP 上 `192.168.77.239` 的已知主机密钥属于 Fleet Ops 登记的 X99 `unit-node-03`，不属于 i9。现将本仓机器锚点旧 LAN `.109` 更新为实测 `.215`，保留 Tailnet 地址并注明其共用故障域；未改 i9 网卡、路由、无线凭据或 Tailscale 配置。无线独立上游与拔线切换、回切、冷启动仍需现场验收。

### 2026-12-06 18:10 CST 128G Studio oMLX 健康路径纠正复核

从 MBP 经严格 HostKey SSH 以 `sh` 执行本机回环只读探测：oMLX PID 10511 正在 `127.0.0.1:8000` 监听；`GET /health` HTTP 200，`GET /api/status` 与未认证 `GET /v1/models` 均 HTTP 401，符合服务有响应且 API 要求认证的状态。此前用 `8000/health/liveliness` 与 `8000/health/readiness` 得到 HTTP 404，说明这两条路径不适用于当前 oMLX 实例，不能据此判断服务故障；同日 17:58 记录为 200 的对应路径与本次不一致，保留原始时间点，不据此推定版本或配置变化。没有读取 API key、没有触发模型加载/推理或修改服务。Model 卷仍挂载；其余 MLX/LiteLLM 服务与 Time Machine 状态沿用各自记录，本次没有复测。后续健康监控应按服务分别登记有效路径与认证期望，避免把 401、404 和连接失败折成同一状态。

### 2026-12-06 18:04 CST 网络兜底、备份与中枢推进记录

复核现有运维改动与现场证据后，网络容错按故障域逐层建设：节点管理入口保留有线 LAN 与 Tailscale 两种寻址，但它们共用同一上游时只算同一路径；独立 Wi‑Fi/USB 网卡只有关联独立上游、拿到地址和路由，并完成断主链路、自动恢复、重启及回切演练后才算第二路径；A/B DNS 双节点不等于业务后端 HA，需在受信 TLS、健康语义、告警恢复和真实接管/回切完成后再宣称高可用。A/B 目前仍共用单位路由/上游，健康周期候选处于 review BLOCK，未部署，网络故障切换未验收。

脚本审查确认 `scripts/sync-backups.sh` 当前改为 MBP 追加副本，避免 PVE keep-last 轮转或源端临时不可达时删除旧副本；配置归档先校验再原子发布。局限是 `--ignore-existing` 不会修复同名但内容损坏的本地归档，当前新鲜度检查也只确认本地 48 小时内存在 `.vma.zst`，不能证明源/副本完整或可还原。2026-12-05 曾有逐份哈希吻合的真实同步样本，但不能替代持续校验、隔离恢复演练或独立站点副本。`docs/RECOVERY.md` 的“镜像”描述已订正为追加副本；第三副本、哈希审计和恢复演练仍保留待办。

账号角色矩阵、中枢责任与 128G Studio Model 使用边界已有记录；本轮未变更账号/ACL、网络配置、备份数据或模型服务。Model 卷仍按 UUID 挂载，外盘 MLX/LiteLLM 探针正常，但原生 oMLX 外盘推理、冷启动及 Time Machine 均未验收。下一步由正式 Fleet Ops owner 先解决网络健康候选的审查阻塞；随后做分批链路切换演练、NAS/异地副本恢复、跨平台身份正反向验证，并在 Studio 维护窗口完成原生模型授权与真实推理。此记录区分计划、手动健康样本和生产验收，不把其互相替代。

### 2026-12-06 18:00 CST 网络中枢与运维总账即时复测

从 MBP 严格 SSH 至权威观察端 `unit-mac-03`，用其现役 Fleet Ops 脚本只读运行 `service_health.py --trust-dir ~/.local/state/fleet-ops/service-health-trust`。A/B CoreDNS 地址、UDP、TCP 全部 PASS；B HTTPS 地址、TLS 有效期、liveness、readiness 全 PASS，3 个登记端点整体 PASS，退出码 0。随后只读运行 `maintenance_check.py --summary`，仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。该网络探针仍是手动采样，未写周期状态/告警/维护回执，亦未做上游断链或 DNS/HTTPS 后端接管演练；不得将这次健康读数当作网络容错验收。

### 2026-12-06 17:58 CST 128G Studio Model 与 Time Machine 即时复核

从 MBP 以严格 HostKey SSH 只读连接 `unit-mac-04`。Model 卷仍以登记 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载在 `/Volumes/Model`，APFS 2.0 TB、已用约 982 GB、剩余约 1.1 TB；TimeMachine 卷也挂载，`tmutil destinationinfo` 仍为 `No destinations configured`。本机 8000、8082、8083、4000 均有 loopback listener；正确路由下 oMLX `8000/health/liveliness`、`8000/health/readiness`、`8000/v1/models`，外盘 MLX `8082/8083/health` 与 `/v1/models`，以及 LiteLLM `4000/health/liveliness`、`/health/readiness`、`/v1/models` 均返回 HTTP 200。最初探测 `4000/health` 超时，改用已知健康契约后通过，不能据该错误路径判服务故障。此轮没有读取模型 API 凭据，也未触发推理、改模型目录、改卷权限、配置 Time Machine 或重启服务。因此证明外盘服务当前可应答，但不证明原生 oMLX 正在使用外盘模型或冷启动恢复完成；Time Machine 仍未形成备份目的地。

### 2026-12-06 16:52 CST Tailnet observer 新鲜快照与标签变更边界

从单位网络中枢 A `unit-ops-01` 使用严格 HostKey、显式 `ops` 账号只读读取现役 Tailnet observer 快照。快照 `checked_at=2026-12-06T08:45:05Z`（16:45:05 CST）、`fresh_until=09:15:05Z`，采样时仍新鲜：27 台设备、27 台已授权、26 台连接、25 条 grants、0 ACL 条目、0 Tailscale Services、1 条 split-DNS 路由；policy/device/services/split-DNS 摘要均 unchanged。observer 使用受控临时凭据读取官方 Tailnet policy、设备、DNS 与 Services API，但只保留策略摘要/哈希与数量，不持久化 `groups`、`tagOwners`、grants 内容或“哪些设备标签被哪些规则引用”的关系。故快照能证明当前数量与摘要未变化，不能证明变更 `unit-node-04`（资产 `compute-i9-01`）的 `tag:worker` 不会撤销现有 SSH/管理授权；虽 Fleet Ops 职责是 compute，暂不改 tag，也不改 ACL。Chrome browser access host 当前不可用，未取得已登录的官方策略编辑界面；隔离浏览器没有用户登录态。严格 SSH 到 A 的主机密钥验证通过，正确显式 `ops` 身份可访问；首次默认身份访问拒绝不代表主机离线。未做任何生产策略、设备或账号写入。

后续动作：恢复已登录 Chrome 管理台，或建立经批准的最小权限 policy-read API 读取链；核对 `groups`、`tagOwners`、所有 ACL/grants 的来源/目标以及 27 台设备 tag 分布，并对 i9 标签变更先做影响表和回滚方案，再小范围实施。不得把 counts-only observer 快照当成权限影响分析。当前设备/组策略核验受阻，不影响继续做不依赖此策略的文档、网络故障域、账号基线和存储审计。

### 2026-12-06 13:13 CST Bot 物理上联与默认路由只读抽查

通过刚恢复的严格 HostKey SSH 别名读取 bot-01..08，并用 `/sys/class/net/*/device` 交叉确认实体设备接口：每台只枚举到一张物理网卡且均有 carrier（bot-01..05 为 `enp2s0f0`，bot-06..08 为 `enp1s0f0`）；没有第二张 PCI/USB 设备型网卡。8 台默认 IPv4 路由均经 `192.168.77.1`，Tailscale overlay 的互联网/控制面路径依赖同一现场有线网关。由此可确认当前 SSH/Tailnet 正常，但不能抗交换机、路由器/网关或站点 WAN 故障。现场 TODO 已登记：盘点可用备用口和交换机端口，补独立上游（例如独立 CPE/热点）后，先单机验证故障切换、恢复与回切；不可在仅一条物理链路的节点上通过软件声明出真实冗余。本次只读取口和默认路由，无网络配置变化。

### 2026-12-06 13:16 CST 跨平台账号角色与逐机准入模型

为避免把相同角色名误当成所有系统上可直接复用的 Unix 组，账号管理按逻辑授权模型统一、按平台映射实施：`fleet-recovery-admins` 代表具名应急管理员及独立 break-glass；`fleet-system-admins` 代表日常具名系统管理员；`fleet-operators` 只执行登记过的服务维护动作；`fleet-auditors` 只读核验；`fleet-service-users` 不是人类登录组，而是为每个服务单独建立的运行身份/凭据归属目录。PVE `fleet-auditors` + `FleetNodeObserver(Sys.Audit)` + 节点级 ACL 是当前已实测的只读实现样例；Bot `ops`、root、macOS admin、Tailnet user group/tag 与 Linux 本地组各属不同授权平面，不能按名字推断等价。

每个身份入册前须有唯一 owner、用途、平台主体、作用范围、认证方式、密钥/凭据来源与轮换、恢复入口、自动化消费者、到期/撤销责任和最近验证证据。Tailnet 人员组只表达人员授权；设备 tags 表达机器身份，不能把个人设备、服务身份或机器 tag 填成用户组。服务账号按服务隔离，不复用人员 SSH key；自动化凭据不默认获得交互 shell 或通用 sudo；每项 sudo/PVE/API 权限都须用一个允许动作和至少一个拒绝动作验证。逻辑角色只有在逐机实测映射完成后才能标记 active，不因文档创建或组名存在而算部署。

实施顺序：① 先完成逐机身份/组/ACL/密钥/服务消费者矩阵及 owner 认领；② 为每台目标验证现有恢复入口和第二个具名管理员；③ 小批次创建/映射最低权限角色，保留原入口与带时限回滚；④ 正反向权限测试、非交互自动化测试和撤销演练；⑤ 回执通过后才收敛 root、全量 sudo、旧 key 或个人共享账号。当前只完成四台 PVE 审计角色和部分节点只读盘点；Bot、Linux、macOS、NAS、云主机及 Tailnet 人员组仍未形成完整统一落地。本节是准入模型，不是已授权的远端改权操作。

### 2026-12-06 17:54 CST 跨平台身份实施矩阵

将现有逐机只读盘点收敛为下表，供后续准入、最小化和撤销逐批执行。**同一逻辑角色不是跨系统的同一授权**；行内测量时间是证据时效的一部分，旧观察只用于定位目标，不代表当前在线或当前仍有权限。

| 平台 / 范围 | 已核实的权限现状 | 可用角色映射 | 尚缺的准入证据 / 下一步 |
|---|---|---|---|
| Tailscale 人员与设备策略 | 16:52 observer 快照只含计数与策略摘要，未留完整 `groups`、`tagOwners`、grants 与设备标签引用关系；16:50 SSOT 对账确认 i9 (`unit-node-04`) 为 compute，却带 `tag:worker`。 | 人员只进 `fleet-system-admins`、`fleet-operators`、`fleet-auditors`、`fleet-recovery-admins` 等人员组；机器身份只用经授权的设备 tag。 | 先取得完整只读 policy 与设备映射，再做来源/目标影响表；每个角色至少做一项允许和一项拒绝验证。当前不改 tag 或 ACL。 |
| PVE 四宿主 | 13:07 核到四台具名 `xiamingxing-audit@pve` 位于 `fleet-auditors`，自定义角色只有 `Sys.Audit`，ACL 限在各自 `/nodes/<node>`；hv01–04 的 HTTPS 权限验证分别已记录，hv04 返回匿名 401 / 节点 200 / syslog 403，其他三台也有同样的只读正反向结果。 | `fleet-auditors` + 节点级 `FleetNodeObserver(Sys.Audit)` 是目前可复制的只读映射范例。 | 保留 root 恢复入口；定期核实 ACL 未扩到 `/`，审计账号 owner/密码保管/离职撤销流程纳入身份册。 |
| A/B 与 i9 Linux | 13:08 核到 A `ops` 全 sudo 且 `NOPASSWD: ALL`；B `ops` 全局 sudo 需交互认证；i9 `ops` 全局 sudo 需交互认证；i9 `lbworker` 无 sudo。 | `ops` 作为日常具名管理员；`lbworker` 作为无 sudo 的服务身份；应急恢复身份须与日常身份分开。 | A 无口令全 sudo 风险最高，但先查自动化消费者、独立恢复入口与第二管理员；再按单命令授权逐项收窄，必须验证允许/拒绝与回滚，不批量撤权。 |
| 单位 Mac 01–04 | 15:46 核到四台 `xiamingxing` 均为 `admin` 且可交互认证后全量 sudo；免密范围为三条精确 `powermetrics` 命令。console/loginwindow、Tailscale 启动域与冷启动状态各机不同。 | 日常具名管理员继续独立于 launch daemon/service identity；只读核验身份不需要管理员授权。 | 分机验 FileVault 解锁后的无人值守网络恢复、系统域 daemon、SSH 正反向权限；不要把 GUI 自动登录当成 daemon 免登录方案。恢复身份与密钥交接尚未验收。 |
| NAS | 13:20 仅发现普通账号 `xiamingxing`，主组 `admin`、补充组 `users`/`ughomeusers`；sudo 要密码；UGOS Web ACL 与 SMB 共享 ACL 未核。17:05–17:10 仅收紧专用配置备份树与 SSH key 副本权限，不改变 NAS 账号。 | SSH 管理、UGOS Web 管理、SMB 数据访问分别建权限面；备份服务使用独立运行身份。 | 从 UGOS 管理界面确认角色、恢复管理员及共享 ACL；核对 `syncbackup_serv` 的应用内调度、最近成功时间与恢复演练，再决定是否需要专用只读账号。 |
| Bot 01–08 | 13:11 只读核到 8 台均经 root 管理；bot-01 另有 `ops` 全量免密 sudo；bot-02..08 未见 `ops`/`lbworker` 且没有 sudo 命令。bot-05 是 PBS 基础设施节点，不是执行 worker。 | 区分执行池 worker、PBS/backup infra 与管理身份；服务任务身份不可继承 root 管理身份。 | 逐机确认 worker/PBS 服务消费者、SSH keys 与救援路径后，先在一台非关键节点建立具名管理身份并按服务调用验证，再滚动铺开。 |
| 云 VPS / 其余登记节点 | 本轮没有可比的逐机完整账号/组/sudo/API 读数；不能把 Tailnet peer 在线或 SSH 可达当作权限已清点。 | 沿用逻辑角色词汇，映射仍须基于各 OS/云平台权限模型逐台裁定。 | 建立资产→账号→组→密钥→自动化消费者关系表，先只读盘点 SSH root、sudo、云 IAM、Tailnet tag，再安排变更。 |

**推进闸门：**账号/组创建或撤权前，先填全“资产 ID、登录主体、逻辑角色、平台本地组/ACL、授权路径、服务消费者、密钥存放与轮换、break-glass、最近正向和拒绝验证、owner”；任一字段未知就保持 `PENDING`，不得以同名组、peer 在线或成功登录补齐。按 PVE 已验证只读角色 → 非关键 Linux 单机 → Mac 系统服务 → Bot/PBS → NAS/云 IAM 的次序推进；A 的 `NOPASSWD: ALL` 要单独维护窗处理。所有变更先保存权限快照并保留第二条恢复通路，验证新身份可用后才撤销旧授权。

### 2026-12-06 13:20 CST NAS 本地账号与管理组只读抽查

通过 MBP 的固定 SSH alias、严格 HostKey 和 BatchMode 登录 `unit-nas-01`，只读列出本地 UID≥1000 的账号与选定组：当前唯一普通账号为 `xiamingxing` UID 1000、主目录 `/home/xiamingxing`、shell `/bin/bash`；其主组是 `admin`，补充组包括 `users` 与 `ughomeusers`。NAS 的 `sudo -n -l -U xiamingxing` 要求密码，因此未从本轮证明其实际 sudo 权限范围；组名 `admin` 也不足以推断厂商管理界面的全部 ACL。未读取 shadow、口令、密钥或共享内容，没有执行 sudo 或改账户。账号矩阵应把 NAS 的本地 shell 管理、UGOS Web 管理、SMB 共享 ACL 分开验收，并确认是否存在独立恢复管理员与本机救援入口，再决定是否增加只读/自动化身份。

### 2026-12-06 13:21 CST 运维中枢只读总账刷新

从 MBP 经严格 HostKey SSH 在权威 M4 `unit-mac-03` 运行 Fleet Ops `maintenance_check.py --summary`，结果为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。总账仍没有任一条目被判为维护 PASS；inventory 与快照有效。它是当前维护登记/证据缺口状态，不代表机器全部宕机，也不等于中枢或各机器当前服务健康失败。未写维护回执、未调度任何变更。本轮不再重复拷贝总账；逐项交付仍以各节点的原生验收和官方回执为准。

### 2026-12-06 13:24 CST 128G Studio Model/备份与 SSH 名址复核

Fleet Ops 生成 SSH alias `unit-mac-04` 当前指向 Tailnet IP `100.73.85.45`，同机手写段指定 MagicDNS 主机名，但由于生成段先匹配，该手写主机名没有生效；`tailscale ping unit-mac-04` 当前看到的 peer 地址为 `100.106.3.109`，旧 SSH 地址超时。用当前 Tailnet 地址直连并以已固定 LAN 主机身份 `HostKeyAlias=192.168.77.204` 严格校验成功，返回 `unit-mac-04`。因此刚才的 SSH 失败来自过期端点映射，不是 Studio 当前离线。`fleet-ops/inventory/hosts.toml` 的该节点 `tailnet_ip` 仍为 `100.73.85.45`；该仓 `main` 落后 55 个提交且存在多处未提交改动，故本轮未改 inventory 或生成物。应由 Fleet Ops owner 在整合现有工作后把设备名/MagicDNS 设为稳定连接目标、保留 LAN HostKey 锚点，再生成并从 MBP/M4 两端验收。

同一严格只读 SSH 会话确认 `/Volumes/Model` UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载，容量 1.9 TiB、占用 915 GiB；`/Volumes/TimeMachine` UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF` 仍挂载、占用约 956 KiB，`tmutil destinationinfo` 仍为 `No destinations configured`。oMLX `/health`、MLX `8082/8083 /v1/models`、LiteLLM `4000 /health/readiness` 均 HTTP 200；oMLX `/v1/models` 在未带 API key 时返回 401，这是授权面响应，不等于服务不可用。本轮没有真实推理或 Time Machine 备份操作。Model 卷仍是生产服务依赖，TimeMachine 仍需本机配置、首备和恢复验证。

### 2026-12-06 13:11 CST Bot 账号面与 MBP SSH 别名恢复

MBP 本机 `~/.ssh/config` 中 Fleet Ops 生成配置的 Include 原先位于 `Host unit-nas-01` 之后，导致被包含文件中的 Bot `Host` 条目未生效；`ssh -G bot-01` 实际退回默认主机名/用户。已先保留原文件备份 `~/.ssh/config.pre-fleet-include-fix-20261206T131146`，再将既有生成 Include 移到全文件首行。验证 `ssh -G bot-01` 现在解析到 `100.99.63.14`，并以显式 `StrictHostKeyChecking=yes` 成功 SSH 返回 `unit-bot-01`。修复本机客户端配置，没有改 Fleet Ops 生成物或远端 SSH。

随后以显式严格 HostKey 对 `bot-01` 至 `bot-08` 逐一只读查询：8 台均 SSH 成功且返回 `unit-bot-01..08`。8 台均有 root 账号，现有生成别名使用 root；仅 bot-01 有 `ops`（UID 1001），且该账号属于 `sudo` 组并有全量 `(ALL : ALL) NOPASSWD: ALL`。bot-02 至 bot-08 未发现 `ops`/`lbworker` 账号，且 `sudo` 可执行文件不存在。Fleet Ops 清单中 bot-05 是 PBS 基础设施节点，不应当作 worker 计算池节点，但它目前也通过 root 管理别名接入。此证据支持建立具名最小权限管理身份并分离服务账号，但不能据此删除 root 或收窄 bot-01 权限；需先逐节点盘清服务消费者/派工依赖并准备恢复密钥。

### 2026-12-06 13:08 CST i9 与 235H Linux 管理账号权限刷新

从 MBP 严格 SSH 只读查询 `unit-node-04`、`unit-ops-01`、`unit-net-01`：三机均有 UID 1000 `ops` 且在 sudo 组。i9 `ops` 可运行 `(ALL : ALL) ALL`，需要交互认证；A `unit-ops-01` 同样全 sudo，且额外有 `(ALL) NOPASSWD: ALL`；B `unit-net-01` 的非交互 sudo 查询明确要求交互认证。i9 的 `lbworker` UID 1001、单独在 `lbworker` 组且不允许 sudo。现役风险顺序是 A 无口令全 sudo 最紧急，其次 i9 全 sudo，再次 B 的规则需交互认证但仍是全局 sudo；不可在缺少 break-glass/服务消费者盘点时直接撤权。纠正本蓝图账号表中“unit-node-04 没有 sudo 组成员”的过期表述。本轮只读，无账户或 sudoers 变更。

### 2026-12-06 13:07 CST 四台 PVE 审计组与节点 ACL 复核

从 MBP 只读执行四台 PVE 的 `pveum user/group/role/acl list` 筛选：285h-01、exec-host-01、unit-hv-03、unit-hv-04 均存在具名 `xiamingxing-audit@pve`；每台本地 `fleet-auditors` 组的成员为该审计主体；`FleetNodeObserver` 自定义角色只含 `Sys.Audit`；对应 ACL 分别限定到本节点路径 `/nodes/285h-01`、`/nodes/exec-host-01`、`/nodes/unit-hv-03`、`/nodes/unit-hv-04`，未观察到将该组授予 `/` 的记录。这验证了 PVE 节点级审计权限已按同一最小权限模式铺设；它不等于整个舰队的人类账号组、sudo、Tailnet ACL 已统一，也未在本轮重跑每个 HTTPS 端点正反向权限探测。本轮只读，无 ACL/账号写入。

### 2026-12-06 13:05 CST Fleet Ops 总账与调度声明刷新

从权威观察端 `unit-mac-03` 重新执行 Fleet Ops 只读汇总：maintenance `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，inventory `OK`、snapshot `FRESH`；`schedule_check.py` 显示 5 条调度声明与 `schedule.toml` 一致。相较 12:52 基线没有状态变化。该总账不代表 23 个 PENDING 已完成，也不代表 14 个 BLOCKED 均为断电；只读，无任务/调度配置写入。

### 2026-12-06 13:04 CST 单位四台 Mac 管理链横向复核

从 MBP 逐台严格 SSH 读取 `unit-mac-01` 至 `04`：四台 SSH/22 本地 listener 均通；四台 Tailscale 后端状态均 `Running` 且 `Online=true`。系统 LaunchDaemon label 在 01/03/04 为 `com.tailscale.tailscaled`，02 为 Homebrew label `sh.brew.tailscale`；01/03/04 需通过 `/var/run/tailscale.brew.sock` 读取状态，02 的默认客户端路径可读取。01–03 console owner 当前是 `xiamingxing`，04 为 `root`（loginwindow）。因此四台当前均可远程管理且 Tailnet 在线，但只有 04 这次现读到 loginwindow 状态，其他三台依赖当前用户会话；它们未完成退出登录与冷启动验证。不同 plist label/socket 形态应纳入后续统一基线，不以 `launchctl list` 一个 label 或 tailscale 默认 socket 失败作为离线判据。本轮只读，没有调整 daemon、用户会话或网络。

### 2026-12-06 13:02 CST 128G Studio loginwindow 下系统服务启动链复核

从 MBP 经严格 SSH 检查 `unit-mac-04`：当前 `/dev/console` owner 为 `root`（loginwindow），但 `/Library/LaunchDaemons` 中 `com.local.work-agent.studio-omlx-headless`、`com.omlx.autostart`、`com.omlx.gateway`、`com.omlx.resident` 与 `com.tailscale.tailscaled` 均为 launchd `running`，且对应监听/健康端点本轮正常。Model volume mount daemon 的 plist 为 `RunAtLoad=true`、`StartInterval=60`，launchd 当前显示 `not running`（定时触发型短任务，不能用它的常驻状态推断挂载故障）；卷此刻已挂载。由此证明当前 loginwindow 下服务不依赖 Aqua 用户会话；仍未证明 AC 断电恢复后的完整冷启动、后台外置卷授权稳定性或一次真实推理。下次恢复验收按顺序检查卷 UUID/挂载、launchd 各服务状态、端点 readiness、授权推理请求，并单独核验 Time Machine destination/首备；本轮无变更。

### 2026-12-06 13:01 CST 128G Studio Model 与 Time Machine 即时复核

从 MBP 严格 SSH 只读复核 `unit-mac-04`：Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 当前已挂载于 `/Volumes/Model`，APFS，容量 2.0 TB。端口 `127.0.0.1:8000`、`:8082`、`:8083`、`:4000` 均有本机 listener；`/health`（8000）、`/v1/models`（8082/8083）与 `/health/readiness`（4000）本轮均返回 HTTP 200。LM Studio/MLX 与 Model 路径有关的本机服务进程存在；这证明 Model 盘已进入现役服务依赖，不能当作空盘、迁移源或随意卸载。HTTP readiness/models 清单不等于已完成真实推理验收，本轮未发起推理请求。`tmutil destinationinfo` 仍明确为 `No destinations configured`，因此已接入的 1 TB TimeMachine 卷尚未形成备份目标/首备。后续要以 UUID 保持 Model 角色并单独确认卸载/启动依赖、运行时推理和备份排除规则；Time Machine 目标需在本机授权窗口配置并验证首备及恢复。只读，无服务或卷变更。

### 2026-12-06 12:59 CST PVE 宿主物理链路冗余只读抽查

从 MBP 使用现有严格 SSH 别名对四台 PVE 宿主读取物理接口载波状态和默认路由：285h-01 的 `nic1` 有 carrier、`nic0` down；exec-host-01 的 `nic0` 有 carrier；unit-hv-03 与 unit-hv-04 的 `nic1` 有 carrier、`nic0` down。四台默认路由都经 `vmbr0` 到 `192.168.77.1`。这证明目前每台至少一条 LAN 管理路径可用；其余列出的 `nic0` 没有 carrier，无法构成现役双上联。执行只读抽查未改 PVE 网络配置。网络兜底优先级应是：先辨认备用口是否物理接线、交换机是否接入独立供电/故障域，再按单台维护窗口配置备用 DHCP/静态管理路径，最后做拔主链路的 SSH/API 恢复演练；不得直接把空载口纳入 bond 或改默认路由。Tailscale 是覆盖层，只在节点能经任一上游到达控制面时提供替代管理地址，不能替代备用物理上联。

### 2026-12-06 12:56 CST 正式运维周期集成的仓库一致性边界

为推进 `service_health.py` 持续纳入运维中心，本轮复核两个 Fleet Ops checkout 的真实状态。单位权威观察端 `unit-mac-03` 当前 `main` 为 `58eb1d1`、比其 `origin/main` ahead 4，且 `docs/RUNBOOK-machine-maintenance.md` 有未提交变更；MBP 本地 Fleet Ops `main` 为 `2a9011e`、behind 51，并有多项工作区变更，其中包括 `tools/cycle.sh`、`tools/collect.py`、`config/schedule.toml` 与多项测试。MBP 脏改的 cycle 目前主要调整 snapshot_push 失败码行为，schedule 将 cycle 迁为 M4 用户域；collect 已有边界/跳板逻辑变更。两处 checkout 的 HEAD、治理状态和未提交内容都不一致，无法安全地直接把网络健康探针接入其中任一现役工作树，也不应创建第二套调度器或复制代码。故本轮保留设计决策：在 owner 整合两处已有工作树后，把 `service_health.py` 的 A/B DNS 与 B HTTPS/readiness 接到唯一 5 分钟周期，定义超时/不可判/告警去重及恢复，保留现有 endpoint capsule，再验证故障注入与回切。当前官方维护摘要、5 条 schedule、手动网络健康结果见 12:52 记录。本轮只读仓库状态与差异，没有修改 Fleet Ops。

### 2026-12-06 12:52 CST 运维中枢当前周期与实时网络健康复验

在权威观察端 `unit-mac-03` 重新运行 `maintenance_check.py --summary`：`PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，inventory `OK`、snapshot `FRESH`。运行 `schedule_check.py` 得到 5 条声明与 `config/schedule.toml` 一致。实时运行现役 `service_health.py`（使用原生信任目录）后，A/B CoreDNS 地址、UDP、TCP 与 B HTTPS、TLS 有效期、liveness、readiness 均为 PASS。随后只读检查 `tools/cycle.sh`、`tools/collect.py`、`config/schedule.toml`：正式周期已运行隔离的 `unit_endpoint_health.py --sample` 并由 collector 形成周期告警；`service_health.py` 没有被正式周期调用，故 A/B DNS 与 B HTTPS 当前仍是手动实时探测，无持续周期告警证据。观察端状态在本次刷新时正常，但维护总账仍无 PASS 项，不能折成全舰队验收通过。本次只读，无 Fleet Ops checkout 修改、配置变更或任务调度写入。

### 2026-12-06 12:51 CST 单位四台 Mac 本地登录账号只读普查

从 MBP 经现有 SSH 路径读取四台 Mac 的本地目录服务账号（只输出用户名、UID、home、shell 与组成员，不读口令/凭据字段）。`unit-mac-01`、`unit-mac-02`、`unit-mac-04` 各自当前只列出常规用户 `xiamingxing`（UID 501）；三机本机 admin 组均包含 `xiamingxing`，其中 01/02 还列出 `_mbsetupuser`，04 列出 `root`。`unit-mac-03` 有 `admin`（UID 501，`/Users/admin`，`/bin/zsh`）、`xiamingxing`（UID 502，`/Users/xiamingxing`，`/bin/zsh`）和 `yuanchenggongxiang`（UID 504，home `/dev/null`，shell `/usr/bin/false`）。03 本机 admin 组包含 `admin`、`xiamingxing`；`com.apple.access_ssh` 当前包含 `xiamingxing`。账号名 `admin` 表示可交互本机用户，不等同于应删除的系统残留；`yuanchenggongxiang` 的禁用 shell 也不证明它未被服务依赖。此普查未检查 GUI 登录历史、密码/钥匙串状态、自动化消费者、其他组 ACL 或全部系统域 daemon。账号分层实施前应向资产 owner 核实 03 `admin` 的所有者与用途、共享账号的责任人、自动化身份及回滚通道；不要统一改名、删除账号或撤销 SSH 组。本次只读，没有改账号、组或 SSH 配置。

### 2026-12-06 12:49 CST A/B DNS 回答一致性复核

从 MBP 分别向 A `100.111.221.105` 和 B `100.127.82.84` 以 UDP、TCP 查询 `ops.remote.svc.unit.internal A`，四次请求均成功并返回 B 地址 `100.127.82.84`。因此解析器双点可用，但记录内容将业务固定指向 B；这不是后端负载均衡或故障切换。A 故障时 B DNS 可继续回答；B 服务故障时，A DNS 仍会返回故障的 B 地址。A 当前 LAN standby 健康页不是同一 HTTPS/应用契约，不能直接纳入切换池。网络中枢的下一步应先让 A 建立与 B 一致、受信任且只暴露必要接口的业务后端，再增加有 readiness 闸的切换策略并做 B 停机/恢复回切演练；在这之前保留现有稳定 DNS 记录。本轮只查询 DNS，没有改解析记录或服务。

### 2026-12-06 12:48 CST NAS 卷身份、Time Machine 目标与 X99 管理链路复核

从 NAS 只读读取到外接 ext4 卷 UUID `a2f2d57b-97b0-465a-83df-529620260cd3`，仍挂载为 `/mnt/@usb/sda` 且为 `rw,nosuid,nodev,noatime,nobarrier`。设备桥接型号显示 RTL9201；NAS 未安装 `smartctl`，因此本轮没有可信介质健康/实体盘序列号证据。卷 UUID 可供资产登记，但不推断其业务角色或把它加入备份目标。128G Studio 的 `tmutil destinationinfo` 明确返回 `No destinations configured`：TimeMachine 卷虽挂载，尚未配置为 Time Machine 目的地。

X99 `unit-node-03` 在权威 Fleet Ops inventory 中登记为 `192.168.77.239`、`proposed`、`role_deployed=false`，永久 MAC `22:24:4d:05:c0:22`。MBP 当前 SSH alias `unit-node-03` 不解析；经可达的 B `unit-net-01` 探测，X99 的 TCP 22 和 8006 均开放，严格 HostKey SSH 到 PVE 8006 所在主机也已通过主机密钥校验，但当前执行端的默认 SSH 身份被拒绝（`Permission denied (publickey,password)`）。B 的 Tailscale 本机 peer 表未返回 `unit-node-03`，因此该节点当前从 B 侧没有已观察到的 Tailnet peer；是否因未审批、屏蔽或通告范围不可判。可判为主机和管理端口在 LAN 上响应，但当前 MBP 身份未获准，不能当作节点离线或管理访问通过。已登记的 MBP 专用密钥路径触发本地 secret-guard 阻断，未尝试读取密钥内容或绕过守卫。后续应由资产 owner 将 `unit-node-03` 接入经批准的 SSH alias/专用只读身份，验证账号权限和回滚入口后再推进 PVE API、Tailscale 与存储验收。本轮未修改 SSH、凭据、主机或 inventory。

### 2026-12-06 12:46 CST A/B/04 本地账号组只读抽查

从 MBP 严格 SSH 只读查看 A `unit-ops-01`、B `unit-net-01` 与 128G Studio `unit-mac-04`：A/B 均存在 `ops`（UID 1000）并属于本机 `sudo` 组；A 的 `sudo -n -l -U ops` 明确返回 `(ALL : ALL) ALL` 和 `(ALL) NOPASSWD: ALL`，当前管理人和自动化共用高权限身份，尚未达到最小权限。B 的 `ops` 同样在 sudo 组，但非交互 sudo 列表未返回规则，故其是否需要密码/实际规则仍不可判，不能假定与 A 相同。04 上 `xiamingxing`（UID 501）是本机 `admin` 成员。此抽样不代表所有 Mac、PVE、NAS、云主机的账号已盘清，也不证明 Tailnet 人员组已经建立。当前统一规划组 `fleet-recovery-admins`、`fleet-system-admins`、`fleet-operators`、`fleet-auditors`、`fleet-service-users` 仍是目标角色模型，不是现役配置。下一步先建立逐机“人员身份—自动化身份—本机组—sudo/PVE ACL—密钥来源—恢复方式”矩阵，给每台确认具名恢复管理员和密钥登录后再逐项收敛高权；保留 A 当前回滚入口，任何删除/改写 `NOPASSWD` 前先验证独立恢复路径。本次未修改账户、组、sudoers 或 ACL。

### 2026-12-06 12:43 CST 中枢链路、NAS 与 128G Model 盘现读

从 MBP 以现有 SSH alias、BatchMode 和 5 秒连接上限只读复核：`unit-ops-01`、`unit-net-01`、`unit-nas-01`、`unit-node-04`、`unit-mac-04` 均可登录且主机身份分别吻合。A/B 的 `enp171s0` 当前 UP；`enp170s0` 为 NO-CARRIER，`wlo1` 为 DOWN；两机默认路由仍经 `192.168.77.1` 的单一有线口。A 的 `tailscaled`、DNS pilot 与 LAN standby HTTPS active，通用 nginx inactive；B 的 `tailscaled`、nginx 与 DNS pilot active。NAS `md1` RAID5 为 `[4/4][UUUU]`，`/volume1` Btrfs 约 11 TiB、使用 41 GiB；12.7 TiB RTL9201 USB ext4 卷挂载 `/mnt/@usb/sda`、当前约 2.1 MiB 使用量，仍缺用途/UUID/备份策略登记。i9 当前 `enp3s0` UP、默认路由经 `192.168.77.1`，Wi-Fi down；Tailscale daemon active。

128G Studio 的 `/Volumes/Model`（1.9 TiB，已用约 915 GiB）和 `/Volumes/TimeMachine`（931 GiB，几乎空）均已挂载。Model 盘不只是待迁入 oMLX 的权重盘：现场进程表显示旧的 LM Studio MLX 服务在 8082、8083 返回健康 200，headless oMLX 8000 返回 200；LiteLLM gateway 4000 的进程正在监听回环接口，两个 MLX 进程的参数明确指向 Model 卷内 `LMStudio/mlx-community/...`。另有 `/Volumes/Model/omlx/gateway`、resident/autostart 进程。初始探测了不适用的 `/health` 路径并超时；改测 LiteLLM `/health/liveliness`、`/health/readiness` 和 `/v1/models` 后均在 5 秒内 HTTP 200。故不能据初始路径超时判 gateway 故障；已证明至少旧 MLX 服务在使用外盘权重，但 oMLX 模型发现、默认路由选择和真实推理仍需分别核实。`TimeMachine` 当前仅证实卷挂载，未在本轮检查其备份目标注册状态。未更改服务、路由、模型、卷、账号或系统设置。

这轮现场读数再次证实现阶段网络兜底是“多入口管理可达”，不是“物理自动切换”：A/B 的 spare NIC 无载波且 Wi-Fi 未关联，Tailscale 也依赖默认以太网上游和路由器；MBP 到 B 当前 Tailscale ping 37 ms 只证明现有路径可用，未测试物理上游切换。只有先接入独立故障域上游，再逐台验证路由切换/Tailscale/SSH 与业务恢复，才可标记网络容错完成。下一步优先核对两个网络中心各自真实网卡归属与独立上游可用性、NAS USB 盘角色/UUID/备份目标、Studio Model 上旧 MLX 与 headless oMLX 的权重归属和真实推理路径；生产改路由、关停服务、迁移权重或格式化介质仍需按维护窗口与恢复证据分步进行。

### 2026-12-06 12:31 CST 运维周期的单位端点就绪覆盖复核

在权威 M4 的 Fleet Ops checkout 只读查看正式 `tools/cycle.sh`：hub 每个 5 分钟周期调用隔离部署的 `unit_endpoint_health.py --sample`，并由采集器写入独立 capsule；M4 checkout 仍 `main...origin/main [ahead 4]` 且 `docs/RUNBOOK-machine-maintenance.md` 有未提交改动，不在该共享 checkout 修改。最新 capsule `unit-endpoint-health.json` 的 `sampled_at=2026-12-06 12:26:09 CST`，六项均为 `UP/VERIFIED`：bot-01、02、03、04、06 的 worker 与 bot-05 PBS；相应 readiness receipts 均为 confirmed。12:30 再次运行正式摘要仍 `PASS=0/PENDING=23/BLOCKED=14/INVALID=0`。这证明单位侧六个指定端点有独立五分钟就绪采集，不代表它们的备份/还原、监控/更新等完整维护项都 PASS。另行运行 `service_health.py` 的 A/B CoreDNS UDP/TCP 与 B HTTPS/TLS/liveness/readiness 在本轮全 PASS，但该脚本未接入当前 `cycle.sh`；网络中心服务目前只有手动探针现读，不是正式周期持续采集。下阶段应由 Fleet Ops owner 整合共享 checkout 后，将这三项健康及告警/超时/不可判语义接入唯一周期，并保留当前六项端点 capsule，不复制第二套状态源。本轮未改生产 checkout 或写运行态。

### 2026-12-06 12:26 CST 云 VPS 网络兜底现读

从 MBP 以 SSH alias、批处理模式、单次 5 秒连接超时只读检查 7 台当前可达 VPS：`tencent-sv`、`hk-vm`、`tencent-sh`、`bj-aly`、`bd-bj`、`bwg3`、`aly`。七台均只有一张 UP 的 `eth0` 和一条默认 IPv4 路由，网关为各云厂商私网地址；这些节点的 Tailnet 即便可用，也与各自云厂商的虚拟网卡/区域/控制台故障域不同，不能据此声称第二物理链路。六台 `tailscaled` 当前 inactive；`hk-vm` 为 active，`tailscale0` 与 `wg-tsproxy` 接口 UP，但先前读到的 `tailscale0` 只有 link-local IPv6，且本轮 CLI JSON 未能解析出在线证据，因此只登记为“守护进程 active，Tailnet 就绪未知”。`tencent-light-01` 当前无 SSH alias/DNS 解析，未测成不可达或不存在。未启停服务、未改路由/防火墙。云端兜底下一步是先恢复/核对 Tailscale identity 与云控制台恢复入口，再在不同区域/供应商间实测 SSH/健康端点切换；不能把单机 eth0 或另一个云私网默认网关当成已完成容错。

同批 SSH alias 当前均以 `root` 登录，这是眼下可用的恢复入口，但不是已完成的人类账号分层。对本轮成功读到 `sshd -T` 的五台，均为 `PermitRootLogin without-password`、公钥认证启用；其中 `tencent-sv`/`tencent-sh` 的 `PasswordAuthentication` 仍为 yes，`bj-aly`/`bd-bj`/`bwg3` 为 no。`hk-vm` 本轮 SSH 超时、`aly` 未返回有效 sshd 配置，均保持未知。尚未核验控制台恢复、第二个具名管理员、逐服务 SSH key 来源及自动化依赖，因此不改 root SSH、密码认证或 sudoers。账号治理下一步是先逐云厂商验证带外控制台/快照恢复，建立并验证具名管理员与受限自动化身份，再逐台按来源收敛 root/password 登录并保留可回滚恢复凭据。

### 2026-12-06 10:42 CST A/B 网络服务现役与 Tailnet Service 复核

从 MBP 以严格 SSH 只读检查 A `unit-ops-01` 与 B `unit-net-01`：两机 `work-agent-dns-pilot.service` 均 enabled/active，CoreDNS 由系统服务管理。A 的通用 `nginx.service` 为 masked/inactive；另一个独立的 `work-agent-lan-standby-https.service` 当前 enabled/active，以 `www-data` 运行并只监听 LAN `192.168.77.31:9443`。M4 按 `ops-standby.remote.svc.unit.internal` 正确 SNI 请求 `/healthz`，标准 TLS 因自签证书失败（verify 18）；仅在明确跳过信任检查的诊断请求中得到 `{"status":"up","node":"unit-ops-01","role":"standby-lan"}`。MBP 再对 A Tailnet IP `100.111.221.105:9443` 发起正确 SNI 的同一路径请求，57ms 内 TCP connection refused，与监听地址读数相符。该健康页与 B 上 `ops.remote.svc.unit.internal` 的正式 TLS/业务摘要不是同一服务契约，也不能从 Tailnet 访问，故不能计作业务接管后端。B 的 Nginx enabled/active。两机 `tailscale service list` 均无服务，`tailscale serve status --json` 均为空。当前确切状态是双解析器、B 的正式 HTTPS 入口、A 的 LAN-only 自签名 standby health 页；没有已发布的 Tailscale Service/TailVIP。未执行停机、配置更改或服务发布。后续先将 A standby 扩展为与 B 相同的受控 HTTPS/业务契约，完成标准 TLS、来源/拒绝矩阵、readiness 依赖和实测停机/恢复回切后，才可启用 DNS/Nginx/Tailscale Service 的业务接管。

### 2026-12-06 10:39 CST 中枢健康现读与正式周期接线复核

从 M4 `unit-mac-03` 运行 Fleet Ops 现役 `service_health.py`：A/B CoreDNS 地址、UDP、TCP，以及 B HTTPS/TLS 有效期、liveness、readiness 均 PASS。紧接运行 `maintenance_check.py --summary`，结果仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory `OK`、snapshot `FRESH`。随后只读检查该机 Fleet Ops checkout：HEAD `58eb1d1`、`main...origin/main [ahead 4]`，`docs/RUNBOOK-machine-maintenance.md` 有未提交改动；正式 `tools/cycle.sh` 仍只调用 `maintenance_check.py`，未调用 `service_health.py`，`tools/collect.py` 也无此接线。因此本轮手工健康通过不能算持续自动监控；不在有并行改动的 checkout 上直接改周期或写回维护状态。应由 Fleet Ops owner 整合改动后，将探针接入唯一正式周期并验收失败告警、超时、不可判和恢复。

### 2026-12-06 10:37 CST PVE 双路径 HTTPS 与 128G Studio Model 现读

从 MBP 对 PVE `unit-hv-02.unit.fshwjw.top:8006` 做严格 TLS 只读探测：单位 LAN 地址 `192.168.77.10` 从当前家庭 MBP 超时；Tailnet 地址 `100.100.39.106` 返回匿名预期 `401`，证书验证结果为 0。再从单位 M4 经 LAN 探测，同样返回 `401` 且证书验证为 0。随后在 MBP 执行 `bash scripts/um870_monitor.sh --pve-auto-only`，输出 `PVE_ONLY_OK storage=vm-fast,local-lvm vm=101,102 transport=tailnet`，退出码 0。由此实际验证了此脚本的 LAN→Tailnet 传输回退、HTTPS 证书校验、只读 Token API、两个存储水位与 VM 清单检查；没有验证完整巡检中的 worker/Bot 探测或告警投递。

同一窗口最新只读复核 `unit-mac-04`：Model APFS 卷仍挂载（UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`），oMLX 健康端点返回 healthy、发现 2 个模型、`loaded_count=0`；现役 `model.model_dir` 仍为内部 `/Users/xiamingxing/.local/share/work-agent/models`。`tmutil destinationinfo` 仍为 `No destinations configured`。因此 Model 物理盘在线但未接入现役模型目录，TimeMachine 卷也未注册为备份目标。没有配置变更、模型加载、备份启动或远端重启。

### 2026-12-06 10:25 CST 128G Studio Model 与 Time Machine 存储现读

从 MBP 经固定主机密钥严格 SSH 只读复核 `unit-mac-04`：`/Volumes/Model` 与 `/Volumes/TimeMachine` 两个 APFS 卷都仍挂载。Model 卷容量 1.9 TiB、已用 915 GiB、可用 993 GiB；TimeMachine 931 GiB，仅用 956 KiB。Model 卷是混合数据盘，顶层可见 `LMStudio`、`models`、`SteamLibrary`、`DockerDesktop`、`Microsoft`、下载暂存和废纸篓等目录，不能当作可随意格式化的纯模型盘。`tmutil destinationinfo` 当前仍为 `No destinations configured`，所以 Time Machine 卷在线但未被注册为备份目标。oMLX `settings.json` 的 `model_dir` 与 `model_dirs` 仍指向内部 `/Users/xiamingxing/.local/share/work-agent/models`。本轮未读文件内容、未改目标、未启动备份/推理或重启。

### 2026-12-06 10:22 CST 全站有线速率与物理备用口复测

在权威 M4 运行并检查现役 `tools/verify_25g_cutover.py` 源码：该脚本为只读采集。12 台候选节点中 5 台达到各自登记目标；单位 Mac 01/02 与 NAS 2.5GbE，03/04 各达到登记目标。235H A/B、285h-01/03、UM870、i9 仅 1GbE；285h-02 为 100Mb/s。A/B 第二口、285h-01/02/03 次口均 down；A/B/i9 Wi-Fi down；UM870 只有单实体网口。2.5G 工具的 i9 行因 `root@192.168.77.215` 的 host-key 校验失败报 ERR；从 M4 用权威 `compute-i9` 别名并显式 `StrictHostKeyChecking=yes` 成功只读复核，目标身份 `unit-node-04`，`enp3s0` Full Duplex 1000Mb/s，Wi-Fi DOWN。故 i9 未离线，但速率与备用链路都不达标；正式验收工具的 IP/root 硬编码需改由 Fleet Ops owner 按权威清单别名/用户名生成，并强制严格 HostKey。没有改配置或做物理切换。

### 2026-12-06 10:20 CST 维护准入账与具名 PVE 审计账号的证据边界

刷新后的全量维护账里，四台 PVE 的 `management_access` 仍为 `PENDING`。只读检查 M4 `tools/maintenance_check.py` 确认：它按每台主机的 `~/.local/state/fleet-ops/maintenance/<host_id>.json` 回执状态计算 verdict；脚本不会读取 PVE 用户、ACL 或 HTTPS 审计 API。此前四台 PVE 的 `xiamingxing-audit@pve` 已单独验证匿名 401、登录后节点状态 200、系统日志 403，这证明只读 `Sys.Audit` 权限边界，但不自动写入 Fleet Ops 维护回执，也不等于可执行维护的管理权限。因此两种证据目前彼此独立，不应把“有审计账号”直接折成 `management_access=PASS`，也不应把 receipt PENDING 解读为 PVE 审计登录失败。需由 Fleet Ops owner 明确 `management_access` 的验收定义：若该项仅要求被授权的只读管理观察，应生成带时间和证据路径的回执；若要求执行获批维护，则保留 PENDING，另建一条最小权限操作身份验收。回执只写入官方流程，不手工伪造状态。本轮未写状态目录。

### 2026-12-06 10:19 CST 运维中枢全舰队健康采集接线复核

从权威运维端 `unit-mac-03` 重新运行 Fleet Ops 正式入口：`maintenance_check.py --summary` 返回 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory `OK`、snapshot `FRESH`；`service_health.py` 的现役三个端点 A/B DNS 与 B HTTPS/TLS/liveness/readiness 全部 PASS。随后只读检查该机 `~/Project/fleet-ops` 的正式周期代码：checkout 为 `main...origin/main [ahead 4]`，唯一已见改动是 `docs/RUNBOOK-machine-maintenance.md`；`tools/cycle.sh` 每小时执行 maintenance_check，但没有调 `tools/service_health.py`，`tools/collect.py` 同样未出现 service_health 调用。故服务健康目前是独立手工读数，不是正式周期持续覆盖；67 个登记端点只有 3 个具备健康契约的既有缺口仍成立。由于 M4 checkout 有未提交改动且领先远端 4 个提交，本轮不在该仓直接改周期，也不改写生产读数。下一步由 Fleet Ops owner 先整理并行提交，再用唯一正式周期接入 service_health；先补 T0 与中枢服务健康契约，并验证失败时告警、不可达四态及调用时限后再逐步扩展全端点。

### 2026-12-06 10:15 CST B 网络中枢访问修复后独立复核

用户报告在 B `unit-net-01` 完成 `work-agent-b-hub-access.py`，回执 `B_HUB_ACCESS_APPLIED`，包含 Corefile/Nginx 前后摘要及备份目录 `/var/backups/work-agent-b-hub-access-20261205T230529Z`。本轮从当前管理端以固定 HostKey、严格校验和 BatchMode SSH 直连复核：主机身份仍为 `unit-net-01.starling-lungfish.ts.net`；`work-agent-dns-pilot.service`、`nginx` 均 active；B 的 UDP/TCP 53 均监听 Tailnet 地址，Nginx 监听 TCP 9443。向 A `100.111.221.105` 与 B `100.127.82.84` 分别执行 DNS UDP/TCP 查询，四次均将 `ops.remote.svc.unit.internal` 解析到 B `100.127.82.84`；B HTTPS `/healthz` 返回 `status=up`。当前执行端系统信任库不信任该端点证书；`curl -k` 只验证应用层应答，TLS 信任仍以运维中枢 Fleet Ops 的专用 trust-dir 正式探针结果为准。本次未改远端配置。A/B 两个解析器仍指向同一业务后端，未做 B 故障注入或恢复演练，因此不构成 DNS/业务高可用验收。

### 2026-12-06 10:17 CST 128G Studio Model 盘接线配置现读

经 MBP 以固定 HostKey 只读复核 `unit-mac-04`：`/Volumes/Model` 仍为已挂载 APFS；`com.local.work-agent.studio-omlx-headless` LaunchDaemon 为 running（PID 10511）。oMLX `/health/readiness` 为 `{"status":"healthy","db":"Not connected"}`。只读取 `~/.omlx/settings.json` 的非凭据模型路径字段，`model_dir` 与 `model_dirs` 均仍指向 `/Users/xiamingxing/.local/share/work-agent/models`，未指向外置 `/Volumes/Model`；没有输出或读取 API key 值。故当前状态是外置盘挂载、守护进程运行，但现役模型根仍为内置路径，尚未证明外置模型发现或推理。未改配置、未授予 TCC、未加载模型或重启。后续应先影子发现并核对模型清单/哈希，再由用户在原生界面授权运行时，单模型做推理与回滚验收后才切正式路径。

### 2026-12-06 09:06 CST 128G Studio Model 运行态复核

经已登记 SSH 路径只读核验 `unit-mac-04`：Model APFS 卷挂载于 `/Volumes/Model`，`com.local.work-agent.studio-omlx-headless` LaunchDaemon 为 running（PID 10511）。对 `127.0.0.1:4000` 的 `/health/liveliness` 返回 `I'm alive!`；`/health/readiness` 返回 `{"status":"healthy","db":"Not connected"}`，根 `/health` 在 5 秒上限内无响应。仓内 `model_residency_audit.py --peer unit-mac-04` 的只读对端 catalog/status 读取为 `PEER_UNREADABLE`，所以本轮没有加载模型数或外盘模型发现的可验证读数。综合结论是进程/卷在线，但服务健康端点语义不一致，Model 实际发现与推理仍未验收；没有触发探针写回执、鉴权读取、模型加载、配置修改或重启。

### 2026-12-06 09:03 CST B 网络中枢正式探针复验

在用户完成 `B_HUB_ACCESS_APPLIED` 后，从 MBP 以固定 HostKey、BatchMode SSH 再次验证 `unit-net-01`：`work-agent-dns-pilot.service` 与 `nginx` 均 active；B 本机正确业务 SNI 下 `/healthz` 和 `/readyz` 均返回 up，readiness 样本来源 `unit-mac-03`。随后从 M4 运行 Fleet Ops 现役 `service_health.py`，A/B CoreDNS 的 address、UDP、TCP 均 PASS，B HTTPS address、标准 TLS 信任、证书有效期、请求、liveness、readiness 均 PASS；紧接着权威维护检查仍是 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，`inventory=OK`、`snapshot=FRESH`。A、B 解析器答案仍都指向同一 B 后端；本次只确认服务健康，不代表 A 业务接管或 DNS 自动故障切换，全舰队正式维护账也未因此改变。本轮只读，没有再次改配置。

### 2026-12-06 07:54 CST Tailscale Services 管理入口方案核验

依据 [Tailscale Services 官方文档](https://tailscale.com/docs/features/tailscale-services)、[Route selection](https://tailscale.com/docs/features/route-selection) 与 [高可用配置](https://tailscale.com/docs/how-to/set-up-high-availability)，确定管理 HTTPS 可以采用 Tailnet Service + TailVIP/MagicDNS 作为稳定入口候选：Service host 必须使用设备 tag 身份；定义/批准需要 Owner/Admin/Network Admin 权限；当前服务端点仅支持 TCP；默认路由策略是全 Tailnet 的 active-passive，首选 host 离线后按加入顺序切换，明确执行 `tailscale down` 时文档给出的切换约为 15 秒。

现役只读检查 A `unit-ops-01` 与 B `unit-net-01` 的 Tailscale 版本均为 1.104.7，`tailscale serve status --json` 均为空；二者现有设备 tag 分别为 `tag:ops`、`tag:net`。版本满足官方最低 1.86.0，但目前没有 Service 被定义或发布。不能把这套机制用于 CoreDNS 的 UDP/TCP 53；现有 split DNS 保留。也不能将 Tailscale Service 在线状态当成应用健康：当前文档确认的是活跃广告 host/Service 状态，实际故障切换还需应用 readiness 守卫在后端失败时 drain/撤销广告，并通过故障演练验证。

本轮不发布 Service、不改全局路由选择、不改 ACL/DNS。A 与 B 目前角色/API 内容不同，尚无证据证明其 HTTPS `/healthz`、`/readyz` 与实际 ops 功能可互换；只有先把同一个只读 HTTPS 服务契约在 A/B 同时部署、验证相同响应和依赖，再以 `svc:<service-name>` 做单服务试点，才可进入候选。现有 `ops.remote.svc.unit.internal → B` 继续工作；待盘清客户端后再迁至稳定 TailVIP 名称，并保留旧 DNS 名为过渡别名。

### 2026-12-06 07:59 CST 04 登录窗口下的 Tailscale 与外置 Model 运行态复核

MBP 经严格 HostKey 的 `unit-mac-04` 别名实际连接到 `unit-mac-04.starling-lungfish.ts.net`（`100.106.3.109:22`），验证当前管理 SSH 走 Tailnet。目标机 `/dev/console=root`，仍在 loginwindow；系统 `com.tailscale.tailscaled` LaunchDaemon 为 running，`/opt/homebrew/bin/tailscaled` PID 313。该现场证据说明本次启动后不登录图形桌面也能恢复 Tailnet SSH 管理；不等同于已完成下一次冷启动或 panic 根因修复。

Model APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载。系统 `com.local.work-agent.studio-omlx-headless` LaunchDaemon 正在运行，oMLX 相关系统任务也为 running；UID 501 的 oMLX Python 进程实际从 `/Volumes/Model/omlx/gateway/venv/bin/python` 启动。健康接口仍报 `healthy`、`model_count=2`、`loaded_count=0`、当前模型内存 0。由此可确认外置卷上的 oMLX 运行环境已被启动并能提供健康响应，但不能证明外置模型已加载或完成推理。没有启动推理、改模型根、改 TCC、重启服务或写磁盘。Time Machine 之前仍无配置目标，需另行复核/设置。

### 2026-12-06 08:01 CST 网络中枢修复与 04 双路径现况复核

从 MBP 实测 A `100.111.221.105`、B `100.127.82.84` 的 DNS UDP/TCP 均返回 `ops.remote.svc.unit.internal → 100.127.82.84`；B `/healthz` 返回 network/up，`/readyz` 返回 up、来源 `unit-mac-03`、样本年龄 57 秒。HTTPS 检查使用 `curl -k`，只证明应用响应，不构成证书信任验证；TLS/证书验收以 M4 正式 service-health 的既有 PASS 为准。本次 DNS 结果相同不代表 DNS 自动切换，业务记录仍指向单一后端 B。

04 从 loginwindow 仍可经 Tailnet SSH 管理。主路由为 `192.168.77.1 → en0`；`en1` 虽有 `192.168.1.75` 且接口 active，但 AirPort 明确未关联网络，因此它不是已证实的备用上联。`tmutil destinationinfo` 仍返回 `No destinations configured`，1TB Time Machine 盘按用户此前“暂时只接盘”的选择继续保留，不擅自选盘/抹盘/启动首备。全程只读，未改路由、Wi-Fi、DNS、ACL、备份或服务配置。

### 2026-12-06 08:03 CST A/B 与服务入口正式健康复验

从权威观察端 `unit-mac-03` 运行 Fleet Ops 现役 `tools/service_health.py --trust-dir ~/.local/state/fleet-ops/service-health-trust`，只输出到终端：A/B CoreDNS 地址、UDP、TCP 均 `PASS`；B HTTPS 地址、证书有效期、请求、liveness、readiness 均 `PASS`。随后 `maintenance_check.py --summary` 返回 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，`inventory=OK`、`snapshot=FRESH`。这确认 B 应用修复在本轮仍健康，但服务探针只覆盖已登记的三端点，不能推出物理 WAN 已冗余、DNS 后端自动切换或所有主机都完成维护准入。本轮没有写入状态文件、调整路由或改配置。

### 2026-12-06 10:47 CST PVE 近期备份任务状态刷新

从 M4 经 `exec-host-01` 以只读 PVE task API 查询最近 30 个任务，其中返回 11 条 `vzdump`，11 条状态均为 `OK`；最新任务开始于 2026-12-06 01:30 CST，其余最新任务覆盖 12 月 5 日 21:00 至 23:15 等时段。此证据只说明 PVE 备份作业近期成功，不证明 PBS 在本轮的 verify 任务结果、归档可读性或恢复成功。当前无法从这条只读链路独立读取 PBS 最新 verify 回执，因此 08:10 所记 PBS 校验结果是历史证据，不作为本轮新鲜验收。没有触发备份、校验、prune 或 restore，也没有写目标机。

### 2026-12-06 11:11 CST 04 稳定性与中枢健康复测

MBP 再以严格 SSH 复核 04：boot time 未变化，uptime 约 11 小时 22 分，panic 目录最新仍为 2026-12-05 18:57 的 watchdogd 报告（无新 panic 文件）；系统 Tailscale LaunchDaemon/正确 socket 查询状态为 Running，MagicDNS 名仍是 `unit-mac-04.starling-lungfish.ts.net`。从该机再次运行 M4 权威 Fleet Ops `tools/service_health.py`：A/B CoreDNS address/UDP/TCP 与 B HTTPS/TLS/liveness/readiness 全 PASS；`maintenance_check.py --summary` 为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、inventory `OK`、snapshot `FRESH`。这说明本时点 04 管理链和中枢服务可用；没有进行 panic 复现、服务/网络切换或配置变更，故不证明故障根因已解决，也不证明 DNS 后端或物理链路故障接管。

### 2026-12-06 11:05 CST 04 panic 复发记录与无头恢复复核

MBP 通过严格 SSH 只读检查 `unit-mac-04`。`/Library/Logs/DiagnosticReports/Retired/` 中有 2026-12-05 15:18:54、18:32:56、18:57:08 三份内核 panic，均为同一 Mac17,14、macOS 27.2.1 build 26B131。第一份为 WindowServer userspace watchdog timeout：两次诱发崩溃后 123 秒无成功 check-in；后两份均为 watchdogd watchdog timeout，分别 94 秒、93 秒无 check-in。三份结构化 `memoryStatus.memoryPressure` 字段均为 `false`；这表示 panic 取样时未标记系统内存压力，不足以排除此前瞬时内存/压缩器异常，也不能把内存定为根因。主机在 2026-12-05 23:47 启动，且有同一时刻的 `shutdown_stall` 诊断报告。当前仍在 loginwindow，严格 SSH 成功，系统 Tailscale LaunchDaemon 为 running，使用正确 socket 查询的 Tailnet 状态为 Running。故无头管理链在当前启动周期恢复正常，但重复 watchdog panic 根因尚未确认，不能称为已修复；本轮未重启、改启动项、调电源策略或改图形设置。后续需由 macOS panic/spindump 原生诊断进一步分析，并在维护窗口对系统更新/外围设备/后台负载作受控分离验证；不以关闭 GUI 或屏蔽 watchdog 规避。

### 2026-12-06 11:02 CST 运维中枢维护账刷新

从 MBP 经严格 SSH 调用权威 M4 `unit-mac-03` 上的 `tools/maintenance_check.py --summary`，返回 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory `OK`、snapshot `FRESH`，退出码 0。该摘要确认维护账和快照读取成功，不代表 23 项待验收已完成，也不能把 14 个 BLOCKED 全部解释为机器离线；继续按节点与验收维度查看明细。没有写入 Fleet Ops 状态或远端配置。

### 2026-12-06 11:00 CST 128G Studio Model 盘与 headless 服务复核

从 MBP 以现有严格 SSH 别名只读连接 `unit-mac-04`。当前控制台仍为 `root`（loginwindow）；`com.local.work-agent.studio-omlx-headless` 是系统 LaunchDaemon、状态 `running`，实际以用户 `xiamingxing` 运行其随 oMLX App 提供的 Python 3.11 启动器。Model 卷仍为已登记 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`、APFS、PCI-Express、已挂载。oMLX `/health` 为 healthy，但只发现 2 个内置模型、`loaded_count=0`，当前默认仍是 MiniCPM5-1B-MLX。最近 45 分钟该启动器对应的系统日志过滤未发现 PermissionError/Operation-not-permitted 记录；这只表示本时间窗没有匹配日志，不能证明 TCC 权限已授予。现役启动器仍将模型根限定在内部目录，故把外盘设为推理目录尚未完成。未改权限、路径、配置或服务，未触发模型加载/推理或重启。下一步应在维护窗口为实际运行身份做最小可移动卷授权，并以单模型只读目录扫描、hash 对账和一次受控原生推理逐关验收；若 GUI 授权需用户在场，先不改服务。

### 2026-12-06 10:54 CST PBS 最新 verify 任务日志复核

随后从 M4 严格 SSH 到 `unit-bot-05`，只读读取 PBS 容器 `proxmox-backup-server` 的任务列表与 `verify-backup1` 最新任务日志。容器时区为 UTC，verify job 配置为每天 `18:15`（即北京时间 02:15）；最新任务 2026-12-06 02:15 CST 结束，PBS task status 为 `OK`。日志报告 3 个组（CT 110、VM 101、VM 102），三个组各验证最新的 12 月 5 日快照，均为 `0 errors`；同组较旧快照因 `recently verified` 被跳过。PVE 最近 11 条 `vzdump` 也全部 `OK`。这证明本次新鲜备份对象通过 PBS chunk/索引校验，不等于把 VM/CT 隔离恢复、开机并做应用数据核验。未触发任何 verify/备份任务或更改配置。

### 2026-12-06 10:56 CST 128G Studio Model 盘迁移状态复核

从权威 M4 以严格 SSH 只读连接 `unit-mac-04`。Model 卷仍是登记 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，APFS/PCI-Express/SSD、挂载于 `/Volumes/Model`、未加密；总计 2.0 TB，已用 982.2 GB、可用 1.1 TB，盘上是混合数据而非可清空的纯模型盘。oMLX `/health` 返回 `healthy`，默认模型 `MiniCPM5-1B-MLX`，`model_count=2`、`loaded_count=0`。系统 LaunchDaemon `com.local.work-agent.studio-omlx-headless` 当前运行，PID 10511；其实际启动包装脚本 `run-local-omlx.py` 明确要求 `settings.model.model_dir` 和 `model_dirs` 都只指内置 `/Users/xiamingxing/.local/share/work-agent/models`，并在此约束下调用原生 `omlx-cli serve`。当前状态是外置盘已接入但未加入现役 oMLX 模型路径，且没有已加载模型/推理证据。Time Machine 仍 `No destinations configured`。未改模型根、TCC、启动项或 Time Machine，也未触发推理/备份。

### 2026-12-06 10:49 CST 运维中枢与网络端点健康刷新

从权威观察端 `unit-mac-03` 重新运行 Fleet Ops 现役只读入口：`maintenance_check.py --summary` 为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，`inventory=OK`、`snapshot=FRESH`；`service_health.py` 中 A/B CoreDNS 地址、UDP、TCP 均 PASS，B HTTPS 地址、TLS 有效期、liveness、readiness 均 PASS。读数时间为 10:49:38 CST。与此前结果一致，没有显示端点健康变化；这不是正式周期持续采集、网络故障切换或全舰队准入完成的证据。本轮只读，没有写状态或变更服务。

### 2026-12-06 10:50 CST 全舰队维护账逐节点分布

同一观察端刷新逐节点 `maintenance_check.py` 明细，摘要仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`。14 个 BLOCKED 中 12 个的当前样本为 UP（bot-01–05、bot-06–08、vm-code-01、vm-browser-01、unit-studio-01 与 aly）；它们阻断原因分别需看 `management_access` 或 `updates` 等独立字段，不能称为机器离线。其余两个是 `embp2014` 样本 DOWN 与 `y7000p` 样本 SKIPPED。另有可选 `bwg2` 样本 DOWN 仍处于 PENDING；这也说明状态分类与采样状态不是一回事。该次是约 10:50 CST 的新鲜快照，不能推出所有节点的实时在线状态。本轮未更改任何节点。

### 2026-12-06 08:10 CST PVE 备份任务、校验与介质故障域审计

经 M4 到 `exec-host-01` 只读检查 PVE：当前配置 5 个日常备份任务，分别覆盖 VM 101、102、CT 110 到 `backup-staging`、`backup-hdd` 和 PBS `bot-05-pbs`；最近 12 条 vzdump 任务状态均 `OK`。PBS 上 `verify-backup1` 每日 18:15 运行，最近一次 task `OK`；日志报告 3 个组、共 12 个快照，最新 CT 110、VM 101、VM 102 快照各自验证 0 errors，其余近期已验证快照按策略跳过。该项证明备份作业与校验在运行，不替代实际还原演练。

介质映射显示 `backup-staging` 挂载在 PVE 的 LVM `pve-backup-staging`（400 GiB），其 backing PV 是系统盘 `/dev/nvme0n1p3`；`backup-hdd` 实际是 `/mnt/pve/backup-staging/hdd` 子目录，并要求同一个挂载点。因此两者不构成两份独立介质或独立主机副本。PBS 虽在独立 `unit-bot-05` 主机，但其容器 datastore `/var/lib/proxmox-backup/datastore1` 来自主机 `/dev/sda2`（LITEON 238.5 GiB 系统 SSD）；PBS storage 当前约使用 7.2 GiB、可用约 212 GiB。单位 NAS 的大容量 Btrfs/USB 卷尚未被证明接入本组 PVE 备份任务，NAS 主机 `systemd` 当前只查到 dpkg 数据库 timer，未见备份 timer；其他 UGOS/UI 调度面未在本次检查范围内。

因此现有恢复链的强项是 PBS 独立主机与最近校验通过；主要缺口是 PBS 小容量系统盘、PVE 本机的双目录被误当多份介质，以及缺少最新的隔离还原证据。下一步应先将 NAS 作为独立的二级副本/归档目标做协议与访问身份准入，规划 PBS 容量增长/迁移；再在有明确 VMID、隔离网络、目标存储与回滚的窗口做一台代表性隔离还原。当前未改备份配置、未搬数据、未执行恢复。

### 2026-12-06 07:50 CST B 中枢现役复核

针对用户执行的 `work-agent-b-hub-access.py` 回执 `B_HUB_ACCESS_APPLIED`，再次经固定 HostKey 的非交互 SSH 只读复核：`unit-net-01` 的 DNS pilot 与 Nginx 均为 active/running；B 的 DNS 同时监听 Tailnet `100.127.82.84:53` 的 UDP/TCP；本机 `/healthz` 返回 `status=up`，`/readyz` 返回 `status=up`、来源 `unit-mac-03`、样本年龄 65 秒。由 MBP 对 A、B 分别做 UDP DNS、对 B 做 TCP DNS，三次查询均返回 `ops.remote.svc.unit.internal → 100.127.82.84`。Nginx 健康接口在当前探针中需要跳过自签名证书校验才能读取，因此服务端应答已证实、客户端证书信任未证实；本轮未做停止任一 DNS、断网或恢复演练，不能据此宣称高可用。无目标机配置写入。

### 2026-12-06 07:47 CST 128G Studio Model 与 Time Machine 即时复核

MBP 以已登记 SSH 主机密钥只读连接 04 `unit-mac-04`：主机当前 `/dev/console=root`（loginwindow）；`/Volumes/Model` 为 APFS，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，已挂载。oMLX `/health` 返回 `healthy`、默认模型 `MiniCPM5-1B-MLX`、发现 2 个模型但 `loaded_count=0` 且当前模型内存为 0；这不证明外置 Model 盘的模型已经接入或推理可用。`tmutil destinationinfo` 返回 `No destinations configured`，1TB Time Machine 盘尚未启用为备份目标。未读取密钥、未改 TCC/模型设置/服务、未启动推理或备份。

当前下一步仍分别受原生权限和用户选择约束：Model 盘需在明确运行时进程身份下取得 macOS 可移动卷访问授权，再做单模型推理验收；Time Machine 需用户在 Studio 本机选择目标盘并决定加密。不能把 Model 挂载或机械盘接入写成完成。

### 2026-12-06 07:44 CST 存储中枢 NAS 与账号当前复核

从 MBP 以已登记的 NAS Tailnet 地址/固定 ED25519 HostKey 严格 SSH 只读连接，目标身份为 `DH4300PLUS-F517`。`md1` 为四盘 RAID5 `[4/4] [UUUU]`；`/volume1` Btrfs 总量约 10.87 TiB、已用 40.72 GiB、估算可用约 10.83 TiB；独立挂载的 USB ext4 `/mnt/@usb/sda` 总量约 13 TiB、已用约 2.1 MiB。SSH、SMB、`syncbackup_serv.service`、Docker 当前均 active。已登记的 `/volume1/backups/pve-vzdump`、`fleet-state`、`models-archive` 目录均为 `root:root`，顶层常规文件数均为 0；`systemctl list-timers --all` 当前输出未见备份 timer。该命令只读，不代表全 NAS 没有其他未登记作业。

NAS 上 `xiamingxing` 为 UID 1000、主组 `admin`，附属组 `users`、`ughomeusers`；`sudo -n -l` 要求密码，未发现免密 sudo。非特权 `journalctl` 只能读当前用户可见日志，未据此判定系统服务没有作业日志。结论：RAID5 健康只证明存储卷可用，不能证明 NAS 备份在跑；目前已登记的三类备份目标没有副本证据。USB 盘也尚未证明包含独立备份，且与 NAS 共机，不能替代异机副本。

下一步先只读梳理已批准的数据源、目标目录、排除项、保留周期、加密/访问身份与恢复负责人，再建立一类小范围可恢复作业并做隔离恢复验收；在源/目标范围与恢复边界明确前，不启动覆盖式同步或大容量复制。本轮未改 NAS、文件权限或调度。

### 2026-12-06 07:40 CST B 网络中枢应用回执与当前服务复核

用户通过固定 Tailnet HostKey 的 SSH 在 B `unit-net-01` 上应用 `work-agent-b-hub-access.py`，回执 `B_HUB_ACCESS_APPLIED`，同时记录 Corefile/Nginx 前后摘要与备份目录。随后从 MBP 只读复核：B 的 `work-agent-dns-pilot.service`、`nginx.service` 均 active；UDP/TCP DNS 查询 A `100.111.221.105` 与 B `100.127.82.84` 都解析 `ops.remote.svc.unit.internal` 为 B 地址；B 本机用正确 SNI 请求 `/healthz`、`/readyz` 返回 up。该会话的 HTTPS curl 使用 `-k`，只证明应用端点当前应答；TLS 信任与 Fleet Ops 正式 HTTPS 探针结果沿用 07:32 CST 已验证的 PASS，不把本地 `-k` 读数当 TLS 验收。第一次使用错误 SNI 得到 421，改正 SNI 后恢复预期响应。

本次没有改 A/B 配置或 Tailnet 策略。物理故障域仍未冗余：四台 Mac Wi-Fi 均未关联 AP，Mac 02 的登记 USB Ethernet 服务对应的接口不存在；235H A/B 第二网口仍无载波且无线 DOWN。故当前不能安全执行拔线切换演练，也不能把 Tailnet/DNS 双节点等同独立上游 HA。待现场接入真实的第二条上联后，再逐台验证默认路由接管、管理会话恢复及回切。

### 2026-12-06 07:36 CST 中枢账号权限与 128G Model 运行态复核

从 M4 经严格 SSH 只读复查 A/B 的 `ops`：两台均为 UID/GID 1000 并在 `sudo` 组。A `unit-ops-01` 仍允许 `(ALL : ALL) ALL` 与 `(ALL) NOPASSWD: ALL`，属于 root 等价免密权限；B `unit-net-01` 的 sudo 仍要求交互认证。本轮没有改账号或 sudoers，避免在尚未新增并验证具名恢复身份、且没有密码在终端设置流程时削弱 A 的恢复能力。建议的下一步是先以个人具名 SSH 身份完成双会话验收，再逐命令收紧 A 的 sudoers，保留 `ops` break-glass 并做新会话负向测试。

MBP 严格 SSH 复查 128G `unit-mac-04`：当前 `/dev/console=root`（loginwindow）；登记 Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载；oMLX `/health` 为 healthy、`model_count=2`、`loaded_count=0`。因此外盘当前在位但没有外盘模型加载/推理证据；GUI 用户未登录的状态也不能完成需要原生交互授权的可移动卷 TCC 授权。本轮未改 TCC、服务或模型配置。

### 2026-12-06 07:34 CST 经 M4 复核 A 网络中枢与观察器

从 M4 `unit-mac-03` 经严格 SSH HostKey 跳板到 A `unit-ops-01` 只读检查：A `work-agent-dns-pilot.service` active，`work-agent-tailnet-observer.timer` enabled/active，observer oneshot 最近一次执行于 07:30:03 CST 并以 `ExecMainStatus=0` 结束；A 的 DNS UDP/TCP 绑定在 Tailnet `100.111.221.105:53`。A 的专用备用 HTTPS 仍只绑定 LAN `192.168.77.31:9443`，运维摘要监听 LAN、Tailnet 与 loopback 的 18080。

因此 A 的观测定时器和 DNS 副本当前在运行，前一条“本执行端未读取 A observer”的结论仅指 MBP 直连密钥失败；通过正式 M4 路径已读到。该检查不证明 observer 快照正文新鲜、告警闭环或 A 的 Tailnet HTTPS 业务回退可用。没有启动/停止服务或修改 A 配置。

### 2026-12-06 07:32 CST 网络中枢正式服务与维护准入复验

从权威运维端 `unit-mac-03` 运行现役 Fleet Ops `service_health.py`（既有只读 trust-dir、未指定 `--output`）：A/B CoreDNS 地址、UDP、TCP 均 PASS；B HTTPS 地址、TLS 有效期、HTTPS、liveness、readiness 均 PASS。随后运行正式 `maintenance_check.py`，仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory OK、snapshot FRESH。多个 BLOCKED 节点的样本已 UP，说明阻断项是相应管理/维护准入证据未完成，不能解读成整机离线。

这次服务探针证明运维中枢到 DNS/HTTPS 端点的业务健康，不证明断开 B、Tailnet 控制面、上游 WAN 或现场网线后的自动切换。网络兜底后续须分层完成：管理通道（Tailnet、LAN/Thunderbolt）保持至少两条可恢复路径；主机第二网卡与 Wi-Fi 逐设备实测；上游 WAN 及回切验证；DNS 答案与服务后端的健康联动；账号/设备分组的正向和拒绝验证。

### 2026-12-06 07:30 CST B 网络中枢应用后复核

用户已在 B `100.127.82.84` 上执行受控 `work-agent-b-hub-access.py`，终端回执为 `B_HUB_ACCESS_APPLIED`，记录了 Corefile 与 Nginx 前后摘要及 `/var/backups/` 回退位置。随后从 MBP 使用已固定的 B HostKey 只读复核：`work-agent-dns-pilot.service` 与 `nginx.service` 均 active；B 的 UDP/TCP 53 都监听在 Tailnet 地址 `100.127.82.84`；从 MBP 分别向 A `100.111.221.105` 与 B 查询 `ops.remote.svc.unit.internal`，UDP 均为权威 `NOERROR`，答案仍是 B `100.127.82.84`；B 本机用正确 SNI 检查 `/healthz` 与 `/readyz` 均 HTTP 200。B 的 `ops` 仍需交互式 sudo，本轮未读取或改 ACL。

这证明 B 当前 DNS/HTTPS 本机健康与两端 DNS 查询可用，不证明 A/B DNS 故障转移（答案仍都指向 B）、04/M4 等所有消费者授权、Tailnet/路由器 WAN 故障切换或物理备用链路。A 的登录凭据路径未能从本执行端通过公钥认证，因此本轮未读取 A 的 observer timer 或独立端点状态。

### 2026-12-06 07:25 CST 中枢服务与正式维护准入刷新

从 M4 `unit-mac-03` 并行只读刷新两份正式读数。`tools/service_health.py` 再次确认 A/B DNS 地址、UDP、TCP 全 PASS，B HTTPS/TLS、liveness、readiness 全 PASS。`tools/maintenance_check.py` 为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory `OK`、snapshot `FRESH`。多台过去显示不可达的节点本次样本为 UP，但它们仍可能因身份、管理访问或备份等独立准入项而 BLOCKED；不要把 `BLOCKED` 当作断电/离线。DNS 双节点服务面健康，不等于客户端故障切换已做故障注入，也不代表物理上联已冗余。

### 2026-12-06 07:24 CST Tailnet DNS、Apps、Services 与 ACL 页面复核

在 Tailscale 管理台只读核对：MagicDNS 已启用，Tailnet 域为 `starling-lungfish.ts.net`；`remote.svc.unit.internal` 的 Split DNS 同时登记 A `100.127.82.84` 与 B `100.111.221.105`；Global DNS override 关闭；HTTPS Certificates 已启用。Apps 页面没有已登记的 SaaS App Connector；Services 页面显示尚未定义 Advertised Service。两者属于可选能力，当前不应为了“用上功能”而启用，未来只有存在具体 SaaS 路由需求或经审批、具备多宿主健康验证的内部服务时再准入。

Definitions 页面有 10 个 device tags（MBP、hub、ops、net、hv、inference、storage、worker、client-limited、unit-ops-pilot），Tag owner 均为 `autogroup:admin`；用户自定义组为 0，Autogroup 仅有 1 个 Owner/Admin/Member。Users 页面只有 1 名 Owner。General access 页面有 25 条 grant；其中页面显示 `autogroup:admin` 的广域规则，以及对 hub/ops/net/hv/storage/worker/inference 的分服务授权。设备 tags 是机器身份，不能代替人员组。人员组应在实际增加成员后按日常运维、只读审计、观测、紧急管理职责最小化映射；全网 ACL 收敛需先构建保留双条管理路径的候选并完成正负向测试，再单独审批提交，当前未改策略。

### 2026-12-06 07:22 CST Tailnet 人员 roster 与 04 无头链路复核

**名称更正（2026-12-06 07:46 CST）：**本节后文所列组名是较早草案，仅保留历史上下文，不作为实施标识。统一采用“账号与权限分层”中的 `fleet-recovery-admins`、`fleet-system-admins`、`fleet-operators`、`fleet-auditors`、`fleet-service-users`；当前仅有一名 Owner，均未创建或授权。

在已登录的 Tailscale 管理台只读打开 Users 页：Tailnet 当前只有 1 名用户，该用户为 Owner，状态 Connected；因此目前没有第二个人员身份可映射到人员组。策略中的 `groups` 为空与该 roster 相符。暂不创建虚构成员或把设备 tag 当人员组。待有第二名用户时建议按职责设置 `group:infra-admins`（少量紧急管理者）、`group:fleet-operators`（日常节点运维）、`group:auditors`（只读审计）、`group:observers`（监控查看），每组按最小服务和端口授权；不得把 Owner 身份扩散给机器或服务。

从本机以严格 HostKey 校验 SSH 到 `unit-mac-04` 再次只读核验：SSH 可达、macOS 27.2.1、当前 console owner 为 `root`（停在 loginwindow）、Model 卷已挂载且 UUID 为 `74AFF121-F175-4001-BC1B-41108B19DB9B`。Tailscale 控制台同时显示 04 为 Connected。该结果证明当前登录前管理链和 Model 卷在线，不证明重启后恢复或 oMLX 外盘推理；本轮未改权限、策略、磁盘或服务。

### 2026-12-06 07:16 CST 04 Model 修正版候选只读预检

保留原候选，另建 `run-local-omlx-v2.py`：移除对 Model 卷内配置/权重的启动器读取；只用 `diskutil info -plist` 核验挂载点与登记 UUID；原生 `settings.json` 继续要求内部模型目录单独配置；若 UUID 匹配则通过受支持的 `OMLX_MODEL_DIR` 向 oMLX 提供内外两个根，否则只提供内置根。候选按现役 oMLX Python 3.11 隔离环境执行只读 `--check`，结果 `STUDIO_LOCAL_OMLX_PREFLIGHT_OK model_volume=MOUNTED`。候选暂存到 04 `/tmp/work-agent-studio128-omlx-v2.py`，权限 0600；未覆盖现役启动器、未改 LaunchDaemon、未重启服务。该预检只证明策略/设置/CLI/卷身份可用，不证明 oMLX 的 TCC 许可、外盘模型发现或推理。下一步仍需由本机 GUI 用户授权 oMLX 访问模型目录，之后在受控候选服务里做单模型发现和真实推理，再考虑可回滚切换。

### 2026-12-06 07:13 CST B 变更后正式服务复验

从 M4 `unit-mac-03` 以现役 Fleet Ops `tools/service_health.py`、正式 trust-dir 做只读复验，A/B 两台 CoreDNS 的地址、UDP、TCP 均 `PASS`；B HTTPS 的地址、TLS 有效期、HTTPS 请求、liveness、readiness 均 `PASS`。这是 M4 运维中枢到 B 的正式服务路径验收；不证明 04 已获准访问 B 的 9443，也不构成 WAN/网关故障切换或两个节点独立故障域。未改 Tailnet grants、B ACL、Model 或用户账号。

04 Model 候选启动器的当前预检契约还需修正：04 原生设置仅声明内置模型目录；安装版 oMLX 0.8.4 确认 `OMLX_MODEL_DIR` 环境变量支持逗号分隔模型根，并由 `get_effective_model_dirs()` 消费。现候选把未来的内外盘联合设置当作运行前置条件，导致 `--check` 提前失败；同时候选启动器直接扫描外置卷权重会在它自己的 TCC 身份下读盘，不能作为 oMLX 已获可移动卷授权的证明。后续候选应保持原生设置不变，只按已核验 UUID/mount 状态选择内置根或内外盘根，并在原生 oMLX 进程上下文单独验证 TCC、模型发现及真实推理。当前未改启动器或现役服务。

### 2026-12-06 07:08 CST 网络中枢验收与全舰队维护账复查

B 的受控修复后，M4 权威服务探针全部通过：A/B DNS 地址、UDP、TCP 均 `PASS`；B HTTPS 地址/TLS/请求/liveness/readiness 均 `PASS`。04 查询两台解析器均返回指向 B 的服务记录，但从 04 经 Tailnet ping 仅证明 peer 可达，TCP/9443 仍超时；B SNI 服务白名单未包含 04 Tailnet 地址，因此该 HTTPS 范围仍仅对已批准运维客户端开放。修复脚本回执与备份路径见 07:06 记录。

同时从正式维护端 M4 运行权威 `tools/maintenance_check.py`，得到 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory 正常、snapshot 新鲜。B 网络服务健康通过不会自动清除节点身份、管理访问、网络性能、更新、监控或备份恢复等其他准入项；后续仍需按节点与能力逐项完成回执。

### 2026-12-06 07:06 CST B 网络中枢修复后验收

用户通过直连 B 的严格主机密钥 SSH 会话执行了受控 `work-agent-b-hub-access.py`。回执为 `B_HUB_ACCESS_APPLIED`，保留备份 `/var/backups/work-agent-b-hub-access-20261205T230529Z`，CoreDNS 与 Nginx 配置均记录变更前后摘要。随后从正式维护端 M4 运行 `tools/service_health.py`：A、B CoreDNS 的地址、UDP、TCP 均 `PASS`；B HTTPS 地址、TLS 有效期、HTTPS 请求、liveness、readiness 均 `PASS`。从 04 分别查询 A/B，均得到预期服务记录 `ops.remote.svc.unit.internal → 100.127.82.84`。B DNS/运维入口现已从核心维护端通过验收。

服务访问范围仍需准确说明：04 经 Tailscale ping 可达 B，DNS 可查询，但 04→B TCP/9443 超时；B 的 SNI vhost allowlist 当前没有 04 的 Tailnet 地址，现有 TLS HTTPS 验收客户端为 M4。若 04 需要读取 HTTPS 运维摘要，还需在 Tailscale grants 与 B 的源地址白名单两处单独授权并做负向验证；本次未扩大该范围。B 的修复不改变其与 A 共用 `192.168.77.1` 的物理故障域，也不构成后端服务 HA。

### 2026-12-06 07:03 CST 04 外置 Model 候选启动器复核

04 的 2 TB Model 卷仍以登记 UUID 挂载，可用空间约 993 GiB；卷挂载 LaunchDaemon 最近一次退出码 0，属于成功的一次性挂载任务。现役 oMLX system LaunchDaemon 仍在运行，但 `loaded_count=0`。原生设置字段位于 `settings["model"]["model_dirs"]`；先前读取顶层 `model_dirs` 得到空列表是字段路径错误，不能据此说配置为空。嵌套目录当前仍只有内置模型根。外置目录存在 `muse-glimmer-30b-4bit`，但尚无候选启动器可用的运行配置与外置卷访问授权组合，因此没有切换或重启服务。候选 v2 的只读 `--check` 通过了挂载和内部模型预检，但其 `subprocess.run(timeout=...)` 违反仓库有界子进程契约，不得部署。后续已修复为候选 v3：采用有界 `Popen` 超时处理，04 上只读 `--check` 返回 Model 卷 `MOUNTED`。现役服务未切换；仍需通过后台服务身份的 TCC 授权并完成发现、受限单模型推理与回退验收。

### 2026-12-06 06:55 CST B 网络中枢交互式直连路径复核

MBP 本地 SSH 配置没有 `infra-net-01` LAN alias，但 `100.127.82.84` 的 ED25519 主机密钥已在本地 `known_hosts`；使用 `HostKeyAlias=100.127.82.84`、严格主机密钥校验和 `ops` 用户从 MBP 直接连接 B 成功，并实际拿到远端 PTY（`tty=yes`）。此前的 PTY 错误仅发生于 MBP→M4→B 嵌套跳板，不代表 B 拒绝交互终端。B 上已预审 ACL 修复脚本 SHA 仍为 `9bc1ec379936e465c21ed6c876428e62fc304958e0b0220cfd65c7d388ce86b4`；脚本尚未运行，尚需用户只在交互式 sudo 提示中输入 B 的 `ops` 密码。直连执行命令列在本轮交付中；完成后仍须从 M4 和 04 分别复验。

### 2026-12-06 06:54 CST Tailnet 现役策略与身份范围只读复核

通过单位 A `unit-ops-01` 的现役 TPM 封存观察身份，再次调用官方只读控制面 GET 与 ACL validate；采样时刻 `2026-12-06T06:53 CST`。结果摘要：28 台设备均获授权，25 台带 machine tags，`tagOwners` 有 10 个声明，ACL 有 25 条 grant，未见完全 wildcard grant；policy `groups` 为空；Tailscale Services API 的 `vipServices` 为 0。Users 端点 HTTP 404（`not found`），观察 OAuth scope 不含 `users:read`，所以不能确定 Tailnet 成员、共享用户或实际人员角色，也不能实施人员组映射。

现役策略相对 12 月 2 日已验证候选的 `derpMap`、`grants`、`ssh`、`tagOwners` 四面均有漂移；观察器因此不重用旧候选、没有发起 ACL validate，避免基于过期设备身份/策略出结论。采样期间 ACL ETag 和策略前后相同，确认本次仅读取、未提交控制面变更。下一步要以当前完整策略和现役设备身份重新构建、验证收敛候选；用户分组要等具有 `users:read` 的有权管理员导出并确认成员。Apps 管理面未由此 API 范围覆盖，仍需独立读取管理台证据。

### 2026-12-06 06:47 CST 单位 Mac 无头管理与网络中枢复核

从 MBP 对 unit-mac-01/02/03/04 逐台严格 SSH 读取：四台均可达，01–03 console owner 为 `xiamingxing`，04 为 `root`（loginwindow）；四台 Tailscale 系统域 LaunchDaemon 均为 running，其中 02 使用独立 label `sh.brew.tailscale`，其余使用 `com.tailscale.tailscaled`。系统设置读回四台均 `sleep=0`、`autorestart=1`、`womp=1`。04 当前启动时间为 2026-12-05 23:47 CST，仍停在 loginwindow 且 SSH/Tailscale 可用；因此本轮又证明一次无人登录时管理链可用，但没有把它标成受控冷启动验收。四台 Wi-Fi 均显示未关联 AirPort 网络，默认路由仍为 `en0 → 192.168.77.1`，所以当前没有可用的无线备用上联。

04 的 `/Volumes/Model` 仍挂载（APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`），oMLX 健康为 `healthy`、识别 2 个模型但 `loaded_count=0`；Time Machine 仍无 destination。未改活动模型根、TCC、磁盘或备份配置。

M4 正式 `service_health.py` 最新读数仍是 A CoreDNS PASS、B CoreDNS DEGRADED（UDP/TCP `DNS_ERROR`）、B HTTPS 地址与 TLS 身份 PASS 但 HTTPS/liveness/readiness `REQUEST_FAILED`。 从 04 客户端再直查：问 A 的 DNS 可得记录但仍指向 B `100.127.82.84`，问 B 没有答案；04 到 A/B 的 `:9443` 均连接超时。这与 M4 侧探针一致，当前业务 HTTPS 入口无可用接管路径。已复核 B 上待执行 ACL 修复脚本 SHA 与预审一致，但通过 MBP→M4 发起需要交互认证的嵌套 SSH 时，M4 通道返回 `PTY allocation request failed on channel 0`，未执行脚本，未绕过 sudo/主机密钥校验。恢复办法仍是从有交互终端的 MBP 运行预审命令并在提示时输入 B 的 `ops` sudo 密码；随后从 M4 与 04 分别复验。

账号治理继续区分人员 Tailnet 组、机器 tags、节点 OS 运维账号、逐服务 Unix 身份和只读审计账号。当前不能从设备名称推断人员 roster；单位 Mac 个人账号具有过宽 sudo 权限的既有读数仍待逐机盘点真实 sudo 调用并准备救援身份后收敛。本轮没有修改账户、ACL、Wi-Fi、路由或 sudoers。

### 2026-12-06 06:42 CST 235H 双节点物理故障域复核

经 M4 固定 SSH 身份只读读取 A `unit-ops-01` 与 B `unit-net-01` 的接口和默认路由：两台均仅 `enp171s0` 有载波；第二个 Ethernet `enp170s0` 为 `NO-CARRIER`，无线 `wlo1` 为 DOWN。A 的默认路由静态指向 `192.168.77.1`，B 通过 DHCP 也指向同一网关。当前两台共享 LAN 网关/上联故障域，没有主机侧第二物理出口；Tailscale 接口在线不改变此结论。没有改接口、路由、NetworkManager 或 Wi-Fi 设置。

B 的 DNS/Nginx 配置摘要仍等于待执行脚本的原始 guard SHA，ACL 文本仍未增加 M4/04 来源；M4 最新健康探针仍为 A DNS PASS、B DNS `DNS_ERROR`、B HTTPS 请求失败。故脚本尚未应用。经 M4 可严格验证的 B SSH 跳板正常，但 `ops` sudo 需要交互认证，保留给用户在本地终端输入。

### 2026-12-06 06:38 CST 网络中枢 B HTTPS 与 DNS 授权复测

从 M4 权威采集端重新运行 `tools/service_health.py`：A CoreDNS UDP/TCP 均 PASS；B CoreDNS UDP/TCP 仍 `DNS_ERROR`。B 的 HTTPS TLS 身份检查 PASS，但 HTTP、liveness、readiness 仍 `REQUEST_FAILED`。为区分 HTTP 状态与 TLS 问题，使用库存 `ca_sha256` 对证书做 pin，并用正确服务 SNI 直查 B `100.127.82.84:9443`；`/healthz`、`/readyz`、`/ops/summary` 三处均明确返回 HTTP 403。由此确认当前请求被应用入口授权/来源 ACL 拒绝，不是 TLS 信任错误或端口不可达；DNS B 仍有独立 `REFUSED/DNS_ERROR` 故障。

本执行端的 B SSH 直连未通过 strict host-key verification；没有接受新密钥或关闭校验。变更仍需沿已登记的固定主机密钥路径完成，并由 B 上 `ops` 交互式 sudo 执行已审阅的最小 ACL 修复，再从 M4/04 分别复验 DNS 与 HTTPS。A 仍是可用 DNS 节点，但现有记录仍把远端服务指向 B，不能称为服务 HA。

通过 M4 已固定 HostKey 的 `unit-net-01` 跳板只读核对了 B 上的待执行脚本：`/tmp/work-agent-b-hub-access.py` SHA-256 为 `9bc1ec379936e465c21ed6c876428e62fc304958e0b0220cfd65c7d388ce86b4`，当前 `ops` 无 sudo 免密。脚本只在原始 Corefile/Nginx SHA 匹配时继续；先在 `/var/backups/` 备份两份配置，再把 DNS 查询来源限制增加 M4 `100.93.88.38` 和 04 `100.106.3.109`，HTTPS 只增加 M4 的只读源 `100.93.88.38`，校验 Nginx 并 reload、重启 DNS；任一步失败就恢复两份原文并重载服务。脚本未执行。可由用户在 MBP 的交互终端通过 M4 跳板输入 B 的 `ops` sudo 密码：`ssh -tt -o StrictHostKeyChecking=yes unit-mac-03 'ssh -tt -o StrictHostKeyChecking=yes unit-net-01 "sudo /usr/bin/python3 /tmp/work-agent-b-hub-access.py"'`；密码只在交互提示输入，完成后再分别从 M4/04 验证。

### 2026-12-06 06:35 CST 服务健康探针能力与未覆盖端点拆解

在 M4 权威 `fleet-ops` 主线只读解析 `inventory/hosts.toml` 与探针源码：61 个 active、无 health 声明的端点传输分布为 HTTP 51、HTTPS 2、SSH 2、TCP 4、UDP 2。当前 `fleetlib._validate_endpoint_health` 只接受 `dns` 和 `https-summary`，`service_health.py` 也只执行权威 DNS UDP/TCP 查询及固定证书的 HTTPS JSON 检查；因此它目前不能直接健康检查 51 个 HTTP 服务、SSH/TCP/UDP socket。服务清单虽包含 transport/api/bind/note，但未给这 61 个服务声明有效探针语义。

M4 `tools/cycle.sh` 每五分钟运行的是隔离的 `unit_endpoint_health.py`，没有调用通用 `service_health.py`；周期末只有当 `service-incidents.json` 存在时才调用事件读取器。故缺口不是简单地把一条命令加入周期：还要按 transport/API 扩展受限 probe schema、为各服务登记可证明的 liveness/readiness、给 HTTP/HTTPS 定义超时/身份/授权策略、为 TCP/SSH/UDP 清楚区分“端口可达”与应用健康，并将结果接入有去重和恢复语义的事件/告警通道。不要将端口开放判作服务健康，也不要对未知鉴权接口发探测请求。

实施顺序应先覆盖核心管理和控制链（DNS、PVE API、入口代理、集群 worker 与 NAS 协议），再扩展推理/GUI/开发服务；每批只加入经过源码或真实服务文档确认的 endpoint contract，保留未覆盖状态，不因“已登记”自动探测。正式接入周期前先完成探针覆盖与告警状态机的源码审查；现役 M4 checkout 只有 `docs/RUNBOOK-machine-maintenance.md` 脏改，主线代码干净，可另建隔离候选分支。此轮只读盘点，未创建分支、修改 inventory 或部署定时任务。

### 2026-12-06 06:31 CST 04 WindowServer watchdog 复发证据

04 的 `DiagnosticReports` 中有 8 份 `WindowServer-2026-12-04-*.ips`，时间分布在 14:30 至 15:26；逐份读取报告元数据后，均为 `procName=WindowServer`、`termination.namespace=WATCHDOG`、`indicator=monitoring timed out for service`。同一时段另有多份 WindowServer spin 报告。该序列证明图形服务曾反复失去响应，符合之后 WindowServer check-in 超时并导致整机 watchdog panic 的故障路径。

panic 文本还记录 compressor segments limit 100%、90 个 swapfiles 和 swap 占用；当前重启后的实时状态为 128 GiB、空闲约 95%、swap 0。历史压力是可能的促发因素，但这些读数无法证明它是 WindowServer 卡死的根因；现有报告元数据也没有把故障指向具体外设、驱动或应用。故 WindowServer panic 根因仍未确定。防复发措施应先保留崩溃报告、补采触发前的 GUI/外设/模型负载与内存压力，并让 Tailscale/SSH 等管理服务继续运行于系统域；不要通过禁用 GUI、自动登录或清空诊断记录来“修复”。

### 2026-12-06 06:28 CST 四台单位 Mac 登录前网络与本地管理员复核

MBP 对 `unit-mac-01..04` 做了新一轮只读 SSH 检查：四台均可达，默认路由均经有线 `en0`，Wi‑Fi `en1` 均未关联 AirPort 网络；四台当前 `xiamingxing` 都在本机 `admin` 组。01、03、04 的系统 `com.tailscale.tailscaled` LaunchDaemon 为 running；02 使用不同的服务标签/默认 socket，直接查询 Tailscale CLI 得到 `Running / Online=true`，MagicDNS 为 `unit-mac-02.starling-lungfish.ts.net`。因此没有证据表明 02 的 Tailscale 停止，不能仅按 LaunchDaemon 标签缺席判故障。

04 当前 console owner 为 `root`（macOS loginwindow），FileVault Off，Tailscale 为 `Running / Online=true`、MagicDNS `unit-mac-04.starling-lungfish.ts.net`，地址 `100.106.3.109`；系统 Tailscale LaunchDaemon 正在运行。`/Volumes/Model` 已挂载，卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`；oMLX 健康接口返回 `healthy`，但 `loaded_count=0`，所以只证明服务就绪，未证明模型已经装载或推理成功。

这轮证明了当前登录前管理链路及服务恢复状态，不证明拔掉有线后的远程可达性。四台机器共用 en0 默认上联，且 Wi‑Fi 均未关联；Tailscale 是覆盖层，不能替代第二条物理上联。恢复策略应分开验证 AC 来电自动开机、FileVault 可否解锁、登录窗口系统服务、第二物理网络链路，以及最终应用 readiness；任何拔线/切换演练都需要现场窗口和回退路径。

### 2026-12-06 06:12 CST 服务发现健康覆盖盘点

在正式运维端 `unit-mac-03` 的 Fleet Ops checkout 上只读解析权威 `inventory/hosts.toml`：共 67 个服务端点，64 个标记 active、3 个 planned；只有 3 个声明了 `[endpoint.health]`（2 个 DNS、1 个 HTTPS summary），另有 64 个没有健康契约，其中 61 个 active 端点分布在 17 台主机。当前 `tools/service_health.py` 的现役采样也只产生 3 项结果。核心主机中，`infra-ops-01` 有 8 个 active endpoint 缺少健康定义，`unit-mac-04` 缺 3 个，`exec-host-01` 缺 1 个，`compute-i9-01` 缺 2 个；`infra-net-01`、`unit-mac-03`、`unit-nas-01` 当前没有登记端点缺健康字段。

因此“服务已在目录”不代表运维中枢能监控它。下一阶段应以服务目录中的现役 active 端点逐个补健康契约，按服务类型选真实探针（TCP/协议握手/经认证 API/应用 readiness），并区分 reachability、liveness、readiness 和业务正确性；认证材料只使用受限 trust-dir/现有凭据注入，绝不把密钥放进清单或输出。随后再把覆盖完整的只读健康采集接入 M4 正式周期，并让 A 作为站内独立观察者进行对照。`fleet-ops` MBP checkout 当前落后且有大量并行修改，本轮没有改它的权威 inventory、探针或调度文件，也没有把 3 项探针包装成全舰队服务发现完成。

### 2026-12-06 06:10 CST 单位四台 Mac 的登录前管理与默认路由复验

MBP 严格 SSH 逐台读取 `unit-mac-01..04`：四台系统 Tailscale LaunchDaemon 均为 running，FileVault 均 Off，AC `autorestart=1`；01–03 当前 console owner 为 `xiamingxing`，04 为 `root`（loginwindow）。四台默认路由均经 `192.168.77.1`、接口 `en0`；Wi-Fi `en1` 均未关联 AirPort AP，因此没有可用的无线备用上联。当前数据支持“系统服务在用户登录前可运行”的状态判断，但 01–03 仍处于已登录桌面，尚未逐台完成登录窗口冷启动验收；不能把 Tailscale 在线等同于完整链路容错。

### 2026-12-06 05:48 CST 四台单位 Mac 权限与 NAS 备份目标复核

通过严格 SSH 逐台复核 `unit-mac-01..04`：个人账号 `xiamingxing` 在四台上都属于 `admin`。01、02、04 的 `sudo -l -U xiamingxing` 还给出 `(ALL) NOPASSWD: ALL`；03 给出 `(ALL) ALL`，并另有 ServBay `SETENV NOPASSWD` 与免密 `networksetup` 规则。当前这是 root 等价的个人权限配置，不能满足最小权限目标；本轮只读未改 sudoers。收敛前要列出实际运维命令依赖、建立并验证具名恢复身份与第二管理路径、逐台留备份和回滚，不能直接批量撤权。

经 M4 严格 SSH 复核单位 NAS `DH4300PLUS-F517`：RAID5 `[4/4] [UUUU]`，`/volume1` 约 11 TiB（约 41 GiB 已用），USB `/mnt/@usb/sda` 约 13 TiB；`syncbackup_serv` 为 active，但过去 24 小时该 unit journal 没有记录。`/volume1/backups/fleet-state`、`models-archive`、`pve-vzdump` 三个已登记目标当前均为 0 个文件、0 占用。故这三类 NAS 目标现在没有副本证据；服务 active 不能等价为作业成功或恢复可用。没有启动同步、覆盖或恢复操作。

### 2026-12-06 05:45 CST 04 与 M4 对网络中枢实时复验

从 04 直接查询：A `100.111.221.105` 的 DNS UDP/TCP 均返回 `NOERROR`，但 `ops.remote.svc.unit.internal` 仍解析到 B `100.127.82.84`；B 同名 DNS UDP/TCP 均为 `REFUSED`。从 M4 运行只读 `tools/service_health.py`：A DNS `PASS`，B DNS `DEGRADED`（`DNS_ERROR`），B HTTPS 地址与 TLS 身份检查 `PASS`，HTTP/存活/就绪请求均 `REQUEST_FAILED`。该结果与前次 403 现象一致，说明 TLS/证书路径已通而访问请求仍未通过；不能把 DNS 双机登记或 HTTPS TLS 握手当作业务可用/HA。B 上已审阅的最小 ACL 修复尚未执行，仍需 `ops` 在 B 交互式 sudo。

### 2026-12-06 05:41 CST 04 在线状态与 Model 实际接线复核

04 当前 SSH 可达，`/dev/console=root`，严格 Tailscale 状态为 `Running/Online=true`、`100.106.3.109`；系统 `com.tailscale.tailscaled` LaunchDaemon 正在运行。经 `unit-mac-04-tb` 也连接成功，`ssh -G` 证实此路径为 `unit-mac-03` 跳板到 04 的 Thunderbolt Bridge 地址 `10.251.247.4`，所以当前有 Tailnet 与 M4→Thunderbolt 两条已验证管理路径。04 的 `en0` 当前是默认路由 `192.168.77.1`；`en1` 虽显示 `192.168.1.75`，实际未关联 Wi-Fi，不能把它计为可用备用上联。没有执行拔线切换。

Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载正常；但本机受控启动脚本 `studio128-durable-model-v1/run-local-omlx.py` 和 `~/.omlx/settings.json` 都把活动模型根限定在内部盘 `/Users/xiamingxing/.local/share/work-agent/models`，且启动预检明确拒绝非该内部路径。外置盘 `/Volumes/Model/omlx/models-active` 有独立的模型分类目录；oMLX 健康接口当前报告默认模型 `MiniCPM5-1B-MLX`、`model_count=2`、`loaded_count=0`，服务日志也只发现内部盘两个模型。故盘已迁入并挂载，但尚未成为活动推理存储；若要接入，需先为外置卷身份、挂载先后、服务账户/TCC、缺盘回退、单模型真实推理和恢复路径设计一个可回滚切换，不能只改模型目录字段。Time Machine 仍按用户此前决定暂缓配置。

### 2026-12-06 05:26 CST 证书信任修复后服务健康复测

M4 在 `~/.local/state/fleet-ops/service-health-trust/` 新增了一个由库存 `ca_sha256` 固定、从 B 正确 SNI TLS 握手取得并逐字验证指纹的公开 leaf certificate（目录 0700、文件 0644）；未复制私钥。再次运行 M4 现役 `service_health.py` 后，A DNS UDP/TCP 仍 PASS 且仍解析到 B，B DNS UDP/TCP 仍失败；B HTTPS `tls_expiry` 现在 PASS，证明 M4 到 B 的 TLS 握手及证书身份有效，但健康请求仍为 `REQUEST_FAILED`。进一步用相同证书、SNI、`100.127.82.84:9443` 读状态码，`/healthz`、`/readyz`、`/ops/summary` 均 HTTP 403，精确定位为 B 的来源 allowlist 拒绝 M4 `100.93.88.38`，不是路由、TLS 或服务进程故障。已审核的 `/tmp/work-agent-b-hub-access.py` 正是为此只加入 M4 的只读 HTTPS 来源并补 DNS 客户端；脚本还未执行，需 B `ops` 交互 sudo。执行后需从 M4 重跑健康采样并从 04 验证 DNS 的客户端授权。

### 2026-12-06 05:20 CST 中枢服务探测与 04 Model/Time Machine 实况

在 M4 现役 `~/Project/fleet-ops` checkout 直接运行 `tools/service_health.py` 的一次性只读采样（省略 `--output`，故仅 stdout）：当前清单只有 3 个 `active` health endpoints（2 DNS、1 HTTPS summary）。`infra-ops-01-coredns` 的 UDP/TCP 都 PASS，但把 `ops.remote.svc.unit.internal` 指向 B `100.127.82.84`；`infra-net-01-coredns` 的 UDP/TCP 均为 `REFUSED`。B 的 `/tmp/work-agent-b-hub-access.py` 仍在且 SHA256 未变，`ops` 不能免密 sudo；未执行配置变更。B 本机通过正确 TLS SNI 检查 `/healthz` 与 `/readyz` 均 HTTP 200；此前对 `https://127.0.0.1` 的 HTTP 421 是探测用了 IP 作 SNI，不能当作服务故障。B DNS 来源 ACL 的修复仍待交互 sudo 后从 M4复验。

HTTPS summary 由于现役探针 trust-dir 里没有对应 PEM，报告 `TRUST_UNAVAILABLE`；这代表证书信任材料缺失、不能判定，不等于端点已坏或可用。本轮没有改服务或写探测回执。04 继续处于 loginwindow，系统 oMLX LaunchDaemon 和 `http://127.0.0.1:8000/health` 为 healthy；健康 JSON 显示 `model_count=2`、`loaded_count=0`。Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载，但没有已加载模型证据。Time Machine `destinationinfo` 是 `No destinations configured`，`Running=0`。这些仍是推理接入和备份闭环缺口。

# 全舰队中枢、身份与网络兜底蓝图

### 2026-12-06 06:24 CST Tailscale 人员与设备分组只读现状

通过 A `unit-ops-01` 上既有隔离观察凭据执行官方只读 API 快照及策略原生校验；本次没有写入 Tailnet 策略。结果为 28 台授权设备、25 台带标签、现行 `groups` 为空、`tagOwners` 有 10 项、发布的 VIP Services 为 0。设备记录只报告一个 user 归属值，不能当作人员 roster。Users API 返回 HTTP 404，观察凭据不具备 `users:read`，因此无法基于该凭据确认真实成员、角色或安全映射到人员组。

现役策略与旧候选输入已有差异（包含 grants、SSH、tagOwners、DERP），设备角色输入也有变化；只读原生校验因此没有产生可部署候选。旧候选不能沿用或直接提交，避免以过期 ACL 覆盖现役策略。下一步需由有权管理员提供当前成员与共享/设备归属 roster，并通过官方管理面或单独授权的 `users:read` 观察身份补齐成员只读证据；再按最新策略前像重新生成、验证和审批组策略。

### 2026-12-06 06:20 CST 正式维护端与 Model 接入候选复核

从正式采集端 `unit-mac-03` 重新读取维护摘要：`PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，inventory 与 snapshot 均正常/新鲜。现役 `tools/service_health.py` 再次读到 A CoreDNS UDP/TCP 均 PASS；B DNS UDP/TCP 均 `DNS_ERROR`；B HTTPS 地址与 TLS 身份可检查，但 HTTPS/liveness/readiness 均 `REQUEST_FAILED`。A/B 的实际修复验收仍未完成。

M4 的权威 Fleet Ops checkout 为 `main`、HEAD `7c62d4d`，本次确认只存在此前已有的 `docs/RUNBOOK-machine-maintenance.md` 脏改；`inventory/hosts.toml`、`tools/service_health.py`、`tools/cycle.sh` 当前无脏改。M4 仍是服务健康采样的权威执行端，尚未将通用 67 端点健康采样接入正式周期。

04 上现役 `com.local.work-agent.studio-omlx-headless` LaunchDaemon 使用 `run-local-omlx.py`，其硬性检查将 `model_dirs` 限定为内部盘且启动模型必须位于内部文件系统。另有未生效的候选 `run-local-omlx.py.candidate`，按已登记 Model 卷 UUID 识别外盘模型并在外盘不可用时回退内部模型；候选启动器与候选安装路径均未应用。既有 removable-volume consent probe 的回执为 `REMOVABLE_ACCESS_DENIED`。因此当前能证明 Model 盘已挂载、候选有降级路径，但没有可移动卷读取授权或外盘模型加载证据。安全接入还需先在目标服务身份下获得受支持的 TCC 授权，再以备份/回滚保护切换 LaunchDaemon，并验证匿名/无效凭据拒绝、认证模型发现、单模型推理和拔盘回退。

### 2026-12-06 06:16 CST 04 登录窗口远程恢复验证

用户确认 unit-mac-04 已开机。从 MBP 使用严格 SSH 直接连接后，机器停在 macOS 登录窗口（`/dev/console=root`），无需 GUI 用户会话仍可执行远程命令。`com.tailscale.tailscaled` 是 `RunAtLoad=true`、`KeepAlive=true` 的系统 LaunchDaemon，进程由 root 运行；经其实际 socket 查询，Tailnet 为 `Running/Online=true`，地址 `100.106.3.109`。SSH 当前可用；`sleep=0`、`autorestart=1`、`tcpkeepalive=1`、`womp=1`。

Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载，oMLX `/health` 返回 healthy，但 `loaded_count=0`，所以没有推理验收。`en1` 未关联 Wi-Fi，实际路由仍为 `192.168.77.1 → en0`；无线上联不构成备用链路。此次证明 04 当前可在登录窗口进行 SSH/Tailscale 管理，不证明冷启动、物理断网切换、WindowServer panic 根因已解决，也没有改动账号、GUI 或网络配置。其余单位 Mac 的无头登录前路径此前仅是系统服务读数，仍需逐机登录窗口和冷启动验收。

### 2026-12-06 05:12 CST 单位 Mac 无图形会话与链路基线

从 MBP 经严格 SSH 逐台读取 unit-mac-01..04：四台均可连接；FileVault 均 Off；睡眠 `sleep=0`、断电恢复 `autorestart=1`。01–03 当前 console owner 为 `xiamingxing`，Tailscale CLI 均为 `Running`；04 当前 console owner 为 `root`，已通过实际 Homebrew socket `/var/run/tailscale.brew.sock` 读取到 `Running`、Tailnet IPv4 `100.106.3.109`。04 系统 `com.tailscale.tailscaled` LaunchDaemon 与 `com.openssh.sshd` 均已加载；因此它此刻停在 loginwindow 时仍可 SSH/Tailnet 管理。刚才的 Tailscale CLI 默认 socket 失败属于客户端 socket 选择问题，不是 daemon 离线。

四台 Mac 的 LAN 默认路由都指向 `192.168.77.1`、接口为 `en0`；Network Service Order 均把 Ethernet 排第一，Wi-Fi 排在 Thunderbolt Bridge 后面。Wi-Fi 此刻均有地址（01 `192.168.177.102`；02 `192.168.1.168`；03 `192.168.1.145`；04 `192.168.1.75`）；将 HTTPS 探测明确绑定 `en1` 后，四台均能访问 `login.tailscale.com`（HTTP 302）。这验证了 Wi-Fi 接口本身有外网连通性，但没有验证拔掉 Ethernet 后 macOS/Tailscale 自动切换、连回管理端并回切，也没有证实 Wi-Fi 上游与有线 WAN 的运营商/供电故障域独立。本次没有改 Network Service Order、Wi-Fi、路由、ACL、FileVault 或 GUI 登录设置。macOS 不按 Linux 的 `multi-user.target` 提供受支持的 CLI-only 服务器切换；当前适当目标是保留登录窗口、用 LaunchDaemon 承载远程管理/业务服务，并逐项验证冷启动和网络恢复，而不是禁用 WindowServer。04 的历史 WindowServer/watchdog panic 原因仍未定位，以上在线读数不能保证故障不再发生。

Fleet Ops M4 现役周期仍只运行 `unit_endpoint_health.py` 的固定端点采集；通用 `tools/service_health.py` 未接入 `tools/cycle.sh`。该通用采集器源码默认仅输出 JSON 到 stdout，但会主动探测登记的 DNS/HTTPS/TLS 健康端点；`--output` 才会写文件。本轮没有运行它：现役 trust-dir 路径未能从有限目录检索确认，且 Fleet Ops MBP checkout 落后并有脏改动。不得直接从过期 checkout 部署，也不将 `PASS=0/PENDING=23/BLOCKED=14` 误读成在线数量。

04 的 Model 卷仍以 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载于 `/Volumes/Model`；Time Machine 目标仍未设置。Model 接入推理与首备启动保持为分开的后续门：先确认后台服务对外卷的 TCC 访问，再做真实模型推理；备份盘须由用户选定目标/加密策略后再建立首备。本轮未移动或重配任何盘。

### 2026-12-06 05:05 CST 235H 中枢实时客户端路径复核

经固定 SSH host-key 别名连接 A `100.111.221.105` 与 B `100.127.82.84`，两台身份与已登记 LAN 公钥均匹配。此前直接用未登记短别名导致的 host-key error 是调用别名没有映射固定 host key，不是接受或替换了新主机密钥。A/B 均以 `ops` 登录且在 sudo 组；未运行 sudo 命令。A 的专用 `work-agent-dns-pilot.service` 与尾网观察器 active，通用 `coredns.service`/`nginx.service` inactive；B 的 DNS pilot、Nginx 与 tailscaled active。A/B 的 `enp171s0` 是唯一有载波/地址的物理口，各自默认路由都经过 `192.168.77.1`；`enp170s0` 显示 `NO-CARRIER`，`wlo1` DOWN。两节点没有第二物理上联，尾网提供的是覆盖层管理路径而非独立出口。

从 04 按客户端来源实查：A `100.111.221.105` UDP/TCP DNS 均 `NOERROR` 并返回 B `100.127.82.84`；B 对同一记录 UDP/TCP 均 `REFUSED`。04 到 A/B TCP/9443 均超时。B 上的 `/tmp/work-agent-b-hub-access.py` 哈希为 `9bc1ec379936e465c21ed6c876428e62fc304958e0b0220cfd65c7d388ce86b4`，脚本内部会要求 Corefile 与 Nginx 配置分别匹配固定前像 SHA，备份两文件、扩充精确 DNS 客户端 `100.93.88.38/32` 与 `100.106.3.109/32`，并仅向 `100.93.88.38` 开放现有只读 HTTPS；配置漂移或服务验证失败会停止并恢复前像。此脚本尚未运行，B 的 `ops` sudo 需要交互认证。运行后仍必须从 04 验收 DNS 和 HTTPS；它不能解决 9443 的尾网路径/防火墙拒绝，也不能把单一 B 后端变成 HA。

### 2026-12-06 05:00 CST 04 与全舰队启动面复核

04 `unit-mac-04` 再次通过严格 SSH 在线读取：`/dev/console=root`、FileVault Off；系统 `com.tailscale.tailscaled` 为 running，CLI 返回 `BackendState=Running` 与 `100.106.3.109`；AC `sleep=0`、`autorestart=1`、`womp=1`。Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 当前挂载；`com.local.work-agent.studio-omlx-headless` 为系统 LaunchDaemon，进程用户 `xiamingxing`，回环 `/health`=200。此前异常诊断仍有多份 WindowServer crash/spin 与 panic 索引；本次未取得可把 panic 归因到唯一组件的新证据，也未做重启/断网试验。`com.work-agent.model-volume-mount` 是已完成挂载后退出的 one-shot，不代表守护失效。Model 盘挂载与健康端点均不证明外盘模型已加载或推理成功。

单位 01–03 复读：01/03 系统 Tailscale daemon 与 CLI 均在线；02 的默认 Homebrew socket 不适用，但按实际默认 socket 查询到 `Running`、`100.124.50.75`，launchd 服务名为 `sh.brew.tailscale`。不能只按 `com.tailscale.tailscaled` 标签判断 02 离线。四台已具备当前登录窗口可管理的证据；尚未完成每台冷启动/故障切换验收，且 01–03 仍有用户桌面会话。

官方 Tailnet 人员组仍无 roster 证据，且已有只读策略读取没有写入 scope；不创建猜测成员的 `group:*`，也不改变 ACL。OS 权限只验证了 04 的 `xiamingxing` 属于本机 admin；本轮 `systemsetup` 需要管理员授权而未运行，不能据此给出 SSH 开关或 sudoers 结论。单位正式 Fleet Ops 维护快照由 M4 原生采集端新读为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，`inventory=OK`、`snapshot=FRESH`；该数字是全舰队验收分布，不是离线主机数。

**状态：架构基线 + 分阶段实施蓝图；生产切换仍按下文证据门逐项验收。**

## 目标与约束

这份蓝图将网络、运维、存储、记忆、任务调度和服务发现纳入同一套运维闭环。机器和服务的唯一登记仍归 `fleet-ops/inventory/hosts.toml` 与其服务登记；正式任务状态仍归 Workspace 的 OMO Broker/Ledger。本文是职责和实施顺序，不另建机器清单、任务账或调度器。

设计约束：

1. 管理入口至少有两条独立路径；一条故障时不能要求通过故障本身恢复。
2. DNS、Tailscale、LAN、路由器 WAN、Thunderbolt 管理桥是不同故障域，不能把一个覆盖层说成全部冗余。
3. 账号按人、机器、服务分开；设备标签不能代替人员授权；密钥、OAuth 凭据、模型 API key 不写入文档、命令行参数或观测回执。
4. 重要数据必须有独立备份与已验证恢复；“磁盘已挂载”“副本存在”“HTTP 200”都不等于可恢复或业务可用。
5. 逐项变更先保存可回滚前像，再小范围试点；不能为了消除一个告警同时切断唯一管理路径。

## 中枢职责与事实来源

| 中枢 | 主职责 | 建议承载 | 不拥有的职责 / 事实来源 |
|---|---|---|---|
| 网络中枢 | Tailnet 接入、内部 DNS、入口代理、证书、路由与链路健康 | 235H `unit-net-01` 为主；`unit-ops-01` 提供备用解析/受控入口 | 不管理人员身份目录；Tailnet 策略真源仍是 Tailscale 管理面；LAN 地址真源是路由器/DHCP 登记 |
| 运维中枢 | 资产采集、健康/告警、事件与变更记录、维护窗口、服务目录和运行手册 | 235H `unit-ops-01` 负责单位自治；家庭 M6 `control-01` 负责跨站总览/协调 | 不另建任务 Broker；正式任务生命周期仍走 OMO；Fleet Ops 是资产与维护状态的权威入口 |
| 数据/备份中枢 | PVE/PBS 数据保护、备份副本、恢复演练和容量 | UM870/`exec-host-01` 承担既有 PVE/PBS 数据路径；NAS 提供独立存储目标 | 不把 NAS 单独当作已验证备份；备份与源端应分主机/电源/凭据故障域 |
| 存储中枢 | 文件、归档、共享、容量与卷角色 | 单位 NAS `unit-nas-01`；单位 PVE/PBS 按用途承接虚拟机备份 | 不把所有模型运行时写入 NAS；外置盘角色由 UUID 与卷台账确定 |
| 记忆中枢 | 受控知识摄入、索引、召回、出处与脱敏边界 | 现有 Respire/KOS/Funes 等按其各自权威仓与主机承载；运行节点由服务目录标注 | 不复制第二份 MEMORY/知识 SSOT；个人、单位和服务数据分域授权 |
| 任务与调度中枢 | 任务准入、排队、派工、结果和重试 | Workspace OMO Broker/Ledger 为正式控制面；Fleet Ops 只采集与运维 | 不将脚本 cron、SwiftBar、dashboard 变成并列派工权威 |
| 推理中枢 | 模型权重、推理服务、鉴权、调用策略和容量 | 128G `unit-mac-04` 为高内存推理候选；64G Studio 与 i9 按能力登记 | Model 盘是介质/模型资产，不自动等于运行服务；应用服务和运行时策略归 omlxc/AetherForge 等已有仓 |

每个服务必须登记：唯一 service ID、owner、运行节点、监听协议/端口、访问身份、依赖、健康语义、数据级别、备份/恢复路径、告警路由、变更回滚、Tailscale DNS 名称。未登记服务只能处于候选状态，不加入正式路由或调度。

## 账号与权限分层

### 人员组（Tailnet 与服务授权）

先用真实成员目录核实登录邮箱、管理员标记、MFA、设备归属，再映射到以下组；不得根据设备 `UserID` 推断人员身份。

| 组 | 权限边界 |
|---|---|
| `group:fleet-recovery-admins` | 少数具名应急恢复者；保留独立恢复路径与定期复核，不作为日常身份 |
| `group:fleet-system-admins` | 具名系统管理员；按职责管理获批的系统/尾网变更，日常操作另用运维身份 |
| `group:fleet-operators` | SSH/HTTPS 日常运维、只读监控和获批维护动作；不自动获得 PVE 管理权或 Tailnet 策略编辑权 |
| `group:fleet-auditors` | 具名只读审计；只授予节点状态/服务状态等最小接口，不授予日志、控制台、重启或凭据读取 |
| `group:fleet-service-users` | 仅访问登记的业务服务端口，例如经鉴权的模型 API；不访问 SSH、PVE、网络管理端口 |

以上五个组名统一沿用既有 Tailnet 人员角色预审包；每个具体服务的负责人继续登记在 service catalog 的 `owner` 字段，不另外创建覆盖全网的 `service-owners` 组。逻辑分组模板不代表成员已配置。2026-12-06 从 MBP 通过现有只读 OAuth 凭据实时读取 Tailscale 官方 ACL API：HTTP 200，当前 `groups` 为 0，Grants 为 25，旧式 ACL 为 0，`tagOwners` 为 10；Users 页仅有 1 名 Owner。只读读取不返回完整人员 roster，OAuth 也没有策略写权限。当前不创建空组、不虚构成员；实际加入组前需取得权威 roster 和身份责任人，再经受控写入流程验证允许/拒绝矩阵并保留策略回滚；在此之前不移除/覆盖现有管理员放行规则。

**管理平面恢复不变量**：Tailnet 至少要有两名独立的具名 Owner/恢复管理员，分别持有个人账号与独立 MFA/恢复渠道；一个 Owner 失联或丢失 MFA 后，另一个人仍应能进入管理面。该目标须先由资产 owner 确认第二人的真实身份，再邀请并验证其首次登录、设备归属与恢复路径；禁止共享邮箱、密码、MFA 或机器人账户充当第二 Owner。当前观察到 1 名 Owner，故仍是单人故障域；新增 Owner 未完成双人登录与恢复演练前，不改变 ACL、不删除原 Owner，也不声明管理平面具备高可用。

### 机器与服务身份

- Tailscale 标签表达设备角色，例如 `tag:hub`、`tag:net`、`tag:ops`、`tag:storage`、`tag:hv`、`tag:inference`、`tag:worker`；每个 tag 必须有明确 `tagOwners`。
- `tagOwners` 管理设备可被谁赋予标签；人员组管理谁能连接服务；二者分开审查。
- Linux 主机：具名 `ops` 管理账号 + SSH 公钥；高权限通过 sudoers 最小命令集/交互认证；root SSH 只作为已批准的 break-glass，并单独记录。
- PVE：每人具名 `@pve` 账号与 PVE ACL；禁止共用 root 凭据。审计账号只授权 `Sys.Audit`，需分别验证预期 200 与禁止的 401/403。
- macOS：个人管理员账号与专用自动化/服务账号分开；`ops` 不直接持有所有服务密钥。需要开机运行的系统服务用 LaunchDaemon/服务管理器，GUI 依赖明确列出，不能假定用户已登录。
- 服务凭据：每服务独立、可轮换、最小 scope；不得跨 bot/服务共享 HMAC key。凭据路径/权限可观测，值不可观测。
- 自动化密钥按用途、目标、到期/轮换、创建者、撤销办法登记；节点 auth key 优先短期/一次性、带 tag 与设备审批，不把长期个人登录令牌塞进脚本。

### 现有账号基线与收敛顺序

以下是 2026-12-05 起通过 MBP/M4 的只读账号审计与本轮回执整理出的基线；它是迁移输入，不代表已完成统一账号目录。

| 资产组 | 已观察到的身份 | 当前风险/状态 | 收敛目标 |
|---|---|---|---|
| 235H 网络/运维中枢 | 两台均有 `ops` UID 1000 且在 sudo 组；`unit-ops-01` 为全 sudo 且 NOPASSWD，`unit-net-01` 需交互 sudo | 人员 roster 尚未映射；运维 A 的无密码全 sudo 权限过宽 | 保留独立 break-glass；建立具名运维用户，服务账号不交互登录，逐条收窄 sudo 命令并双路径验收后才撤旧权 |
| PVE 宿主 | 四台已实测启用 `xiamingxing-audit@pve`，分别只授予本节点 `Sys.Audit`；X99 `unit-node-03` 的资产备注另记录 `audit@pve!monitor` 只读 token | X99 当前资产仍标为 `proposed`，其 12 月 5 日旧备注不是现役账号/有效权限的本轮证明；不能将两个身份或权限并成一组 | 定期复核四台审计 ACL；将 X99 当前部署状态、token consumer 与有效权限单独实测后再纳入同一身份标准；自动化凭据分离轮换，不把只读审计账号升级为操作账号 |
| Linux 节点/NAS | `unit-node-04` 有 `ops`（sudo 组，全量 sudo、交互认证）与 `lbworker`（无 sudo）；NAS 观察到 `xiamingxing` UID 1000 且无 sudo 组成员；235H 与 bot 权限存在差异 | 不应假设统一用户名就代表统一权限；A 235H 另有 NOPASSWD 全 sudo；部分服务仍 root 运行 | 先按用途列服务 owner、sudo 需求和恢复入口，再逐服务降权；服务迁移前不批量改 sshd/sudoers |
| Bot/基础设施节点 | 现有 8 个 SSH alias 均用 root；仅 bot-01 有 `ops` UID 1001 且全量 NOPASSWD sudo，bot-02..08 无 `ops`/`lbworker` 和 sudo；其中 bot-05 为 PBS 基础设施，不属于 worker 执行池 | root 远程管理普遍化；bot-01 另有过宽免密 sudo；控制身份与服务身份需逐机确认 | 保留 root break-glass 与现有派工；逐机建具名运维身份、逐服务 Unix 用户，先验双路径/服务归属再迁移权限 |
| macOS | 单位 `unit-mac-01..04` 均观察到 `xiamingxing` 属本地 `admin` 组；03 另有本地 `admin` 管理员。四台 `sudo -n -l` 均为 `(ALL) ALL` 加三条精确 NOPASSWD `powermetrics` 例外；因此全量 sudo 需交互认证，但本地管理员权限仍是全权。Tailnet loginwindow/GUI/session 与系统 LaunchDaemon 混合 | 账号用途/owner、FileVault/SecureToken 恢复责任和个人管理员与服务身份边界仍未建立；图形登录影响用户域服务，重启恢复能力需逐台验收 | 保留具名日常管理员与独立恢复入口；把 LaunchDaemon 服务身份与个人账号分离；先核清 sudoers 来源、服务消费者和冷启动恢复，再逐台按最小授权收敛。任何改权保留回滚并做允许/拒绝验收 |

#### 2026-12-06 02:08 CST 单位 Mac 本地账号实读

从 MBP 通过 SSH 只读读取 01–04 的本地用户 UID≥500 和 `admin` 组成员关系。01：`xiamingxing` UID 501，属于 admin；02：`xiamingxing` UID 501，属于 admin；03：`admin` UID 501 与 `xiamingxing` UID 502 均属于 admin，`yuanchenggongxiang` UID 504 不属于 admin；04：`xiamingxing` UID 501，属于 admin。该读数只证明当前目录服务组成员关系，不证明 SecureToken/FileVault 解锁能力、密码掌握情况、账号当前由谁使用或 break-glass 可用。03 存在第二个管理员账号及一个普通账号，应在权限矩阵里分开记录，不能从用户名推断其用途。未新增/移除账号或改变组成员。

### 2026-12-06 12:39 CST X99 PVE 服务身份边界复核

只读核对 Fleet Ops 权威 `inventory/hosts.toml`：X99 `unit-node-03` 当前仍为 `status=proposed`、`role_deployed=false`，资产备注却记录曾建立 PVE `audit@pve!monitor` 的只读 token 并通过 API HTTP 200。该备注最后更新时间为 2026-12-05，不能证明当前 token 仍有效、有效 ACL 具体范围或 X99 已转为现役主机。四台现役 PVE 的 `xiamingxing-audit@pve` 则有本轮 2026-12-05/06 的逐节点 `Sys.Audit` 与 HTTPS 401/200/403 验收，两类身份应分别登记：前者是候选宿主上的服务 token，后者是具名审计用户。没有读取、打印或操作 token，也未改 X99 的状态或权限。X99 进入正式维护/存储规划之前，应先由 Fleet Ops owner 刷新主机准入，再单独核对 token 消费者、最小 ACL、撤销/轮换方式和匿名/允许/拒绝测试。

当前 macOS 身份治理仍缺：账号 owner/用途确认、密码与恢复责任人、FileVault/SecureToken 恢复能力以及管理 SSH 身份是否绑定个人；不能因 `xiamingxing` 在四台主机均为管理员就视为具名服务账号或尾网组已完成。Tailnet 官方 API 当前 groups=0 且 OAuth 只读，人员分组仍等待权威成员 roster 与经授权写入路径。

账号迁移顺序固定为：身份清点与负责人确认 → 第二条恢复会话 → 新身份创建 → 正反向权限验证 → 服务切换 → 观察窗口 → 撤销旧身份。PVE realm、Linux PAM、macOS 本地账号、Tailnet groups 是不同授权系统；同名账号/组不自动互通。Tailnet 成员名单与 `groups` 当前仍未取得完整权威读取，逻辑组表只能作为待映射模板。

#### 2026-12-06 00:35 CST Bot/VM root 管理面现役复核

从正式采集端 `unit-mac-03` 使用其现役 SSH 别名只读连接 8 台 Bot、2 台 VM：十台均以 `root` 返回主机身份。`sshd -T` 实测全部 `PermitRootLogin without-password`、`PasswordAuthentication no`、`PubkeyAuthentication yes`；`/root/.ssh/authorized_keys` 均为 `600 root:root`、3 行，且 10 台的 3 个公钥指纹集合完全相同。这里证明 root 公钥 SSH 当前可用、口令认证关闭；不证明这些共享公钥各自归属/仍需保留，也不等于完成了管理权限负向测试。

同批检查发现仅 `bot-01` 有 `ops` 本地账号（UID 1001、`sudo` 组），`sudo -l -U ops` 明确为 `(ALL : ALL) ALL` 与 `(ALL : ALL) NOPASSWD: ALL`，即 root 等价权限；其余 7 台 Bot 与 2 台 VM 没有 `ops` 账号。`unit-studio-01` 通过 `unit-studio` SSH 别名实际登录身份为 macOS `xiamingxing` 管理员。y7000p 的 SSH 连接和 `hostname` 成功，但 Linux `sh -s` 查询失败（远端是 Windows 命令环境），不能把它折成掉线。`embp2014-ts` 本次从 M4 连接超时，保持不可达。

维护 JSON 里 13 条 `management_access=BLOCKED` 都引用 `20261126-maintenance-initial-evidence.json#...`；在 M4 当前 `~/.local/state`（最多 8 层）及 `~/Project/fleet-ops` 中未找到该证据文件或引用，属于待回查的历史证据。当前 8 台 Bot、2 台 VM、unit-studio-01、y7000p 的只读 SSH 已由 M4 复验成功；`management_access` 仍不改判 PASS，因为尚未完成 SSH 来源/固定主机密钥与非授权入站负向验证。不能以文件缺失为由清掉原回执或批量替换现役 root key。

账号收敛的下一步必须先在节点级逐个比对现有 3 把 root 公钥的真实持有方和用途，再用已验证的具名非 root 运维账号建立并测试第二条会话，继而移除未认领的共享 root 公钥；bot-01 的全 NOPASSWD 账号也应收窄或拆分。保留至少一条受控 break-glass 恢复路径，之后逐台验证，而不是批量覆盖 `authorized_keys` 或一次性禁用 root SSH。

## 网络兜底与命名

### 远程管理路径

1. 主路径：Tailscale + MagicDNS 节点名，优先以主机名连接；固定 Tailscale IP 只作诊断/兼容字段。
2. 同站备用：有线 LAN + 固定 DHCP 保留/主机密钥；仅用于现场/同站恢复，LAN ACL 与 Tailnet ACL 都要限制。
3. 单位 Mac 的独立恢复：Thunderbolt 管理桥（MBP 到 M4，再跳转到目标 Mac）作为现场/同站救援路径。它只作为 SSH/TCP 管理面，不承载业务流量；冷启动、登录窗口和地址持久性逐台验收。
4. 外网中继：健康的多区域 DERP 用于 NAT 穿透失败的控制连接；DERP 不是公网出口，也不能修复断电/启动盘未解锁。
5. 电源：关键 Mac 开启 AC 恢复自动开机；FileVault 开机解锁仍是独立门槛，必要时配现场解锁流程或避免将 FileVault 主机当唯一无人值守中枢。

### 管理路径依赖矩阵

多条连接命令不等于多条独立恢复路径。每条路径按“源端、被管设备、站点上联、名称解析、身份/密钥、供电”六类依赖核算；只要共享一项关键故障域，就只算部分冗余。

| 路径 | 可绕过的故障 | 仍共享/依赖 | 当前定位与验收状态 |
|---|---|---|---|
| MBP → Tailnet MagicDNS → Linux/Mac | 单台目标 LAN 地址或 LAN DNS 故障；不要求目标暴露公网入站 | MBP 本身、目标供电/系统 daemon、目标仍需有可用互联网出口；Tailnet ACL/身份/控制面，NAT 不直连时依赖 DERP | Linux Strict SSH 别名已恢复并实测；目标站点 WAN/替代上联接管尚未全体验证，因此不等于摆脱单位路由器故障 |
| M6 → Tailnet → 单位节点 | MBP 故障时更换管理源；可从家庭发起管理 | 单位目标仍依赖单位供电与至少一条能到 Tailnet 的上联；共享目标 Tailnet 身份/ACL/DERP 控制链 | M6 在线与策略只读数据已有记录；未验证单位站点断 WAN 时 M6 仍可管理 |
| MBP → 单位 LAN → 固定保留地址 | Tailnet 控制面、MagicDNS 或 DERP 故障 | MBP、同一单位交换机/路由器、目标供电、地址保留与严格 HostKey | 仅同站救援通道；不能覆盖交换机/网关/站点供电同时故障 |
| MBP → Thunderbolt 管理桥 → unit-mac-03 → Mac 目标 | 对应 Mac 的 Wi-Fi/Tailnet 或单位 LAN 故障；不要求这台目标加入 Tailnet 才能从跳板访问 | MBP、TB 物理桥、M4 跳板与其供电/SSH；目标 Mac 本机仍须启动并有系统 SSH | 已有逐机路径记录，但只有实际做过切换的设备可算验收通过；只适用于单位 Mac，不能当 Linux/PVE 救援网 |
| `ops.remote.svc.unit.internal` → A/B CoreDNS → B Nginx/服务 | 单个 DNS 查询地址故障（两台 DNS 均应答时） | 两个解析器当前都给同一个 B 服务后端；共享单位网络/Tailnet、ACL、B 主机与 B 服务进程 | DNS UDP/TCP、B HTTPS/TLS/readiness 当前 PASS；这是双解析器、单业务后端，B 故障时不会自动转至 A |
| 现场显示器/键盘或电源控制 | Tailnet、SSH、LAN、系统启动网络配置故障 | 人员到场、显示/USB/电源物理可用；FileVault/本地账号恢复凭据 | 保留为 break-glass，不以远程可达替代现场恢复验收 |

只有配置并实测“另一条独立运营商/蜂窝 WAN → 管理节点/目标”后，才能把远程管理从单位主路由器故障域中解耦。双网口连接同一交换机、同一路由器的 Wi-Fi、两个 DNS 指向同一个应用后端，都只改善局部可用性，不构成端到端 HA。

### 故障分流与恢复顺序

发生“机器掉线”时先分清主机、链路、名称解析、服务和电源五层，不直接重启或改 ACL。运维中枢从独立站点/M6 逐层检查；每步只使用当前已验证的路径，保留严格 SSH 主机密钥。

| 现象/故障层 | 首选检查与恢复路径 | 现状证据 | 验收门 / 当前限制 |
|---|---|---|---|
| 单台 Mac 的 Tailnet 名称或 SSH 失败 | 先用已知 Tailnet IP/主机名检查 peer 与 22；再试 LAN 管理地址；单位 Studio 再经 `unit-mac-03` 的 Thunderbolt 跳板 | 04 于 2026-12-06 02:58 Tailnet 与 TB SSH 均通；01 同日 02:02 的 Tailnet SSH 曾超时，但经 03 的 TB 别名可达 | 双路径通不等于自动切换；逐台固定 host key、冷启动和退出登录验收；04 之外不借用其结果 |
| 单台网卡/线缆故障 | 若备用接口已接线且有载波，才验证 active-backup；Mac 可在现场窗口逐台验证 Wi-Fi 作为次级默认路由；否则通过另一个独立上游的 Tailnet 回连 | 235H A/B 的备用物理口此前均无载波；四台 Mac 的 Wi-Fi en1 均有地址，并可绑定接口访问 Tailscale 控制端；自动接管未实测；285H active-backup 未全体验收 | 目前不得宣称自动接管；逐机一次只切一条链路，保留现场控制台/Thunderbolt，记录切换、重连和回切时间，不同时动两条路径 |
| 单位 LAN/交换机故障 | 优先走可用互联网的 Tailnet；同机房维护再用不同交换机/Thunderbolt/现场串口或显示器 | A、B 与部分设备仍共用 `192.168.77.1` 和同一站点交换故障域；Mac 04 的 TB 属另一物理管理路径但依赖 03 | Tailnet 在线也依赖主机有互联网出口；若共享网关/供电同时故障，必须有现场恢复入口，不能把 Tailnet 视为独立物理链路 |
| 内网服务 DNS/后端故障 | 以 MagicDNS 直连节点做诊断；不要把 IP 临时改成业务入口，也不要继续重试失效的 service name | 04 最新复核时 A DNS 返回 B 地址、B DNS 无答案；A/B 的 9443 从 04 均超时。A 仅对 04 的 DNS ACL 已放行，B 尚未同步 | 当前业务入口仍是单后端且 04 无可用 HTTPS 入口；只有 A/B 都具备受信 TLS、健康探测、ACL 正反用例及断一恢复一演练后，才能宣称服务 HA |
| Tailnet 控制面/DERP 路径问题 | 检查节点本地 daemon、`tailscale status`、`tailscale netcheck`；能直连则保留直连，不能时查 DERP 区域与出口，不先重置设备身份 | 站内 LAN/Thunderbolt 不依赖 Tailnet；DERP 只转发加密 Tailnet 流量，不提供互联网出口 | 备用 DERP 必须从家庭 M6、单位节点和外部探针分别测通；单机 `Running` 不证明其它节点能互连 |
| WAN/ISP 故障 | 路由器按健康探测切到已确认的不同运营商/CPE 上游；恢复后验证回切，再测 Tailnet、DNS/TLS 和业务访问 | 用户此前确认 WAN1 接 CPE、WAN2 接随身 Wi-Fi、WAN3 手工配置；当前各 WAN 的独立性与策略状态需从路由器现读确认 | 三个 WAN 口不自动等于三条故障域；配置备份、管理口恢复和每条上游来源确认是变更前置 |
| WindowServer panic 或登录窗口 | 依赖系统域 SSH/Tailscale LaunchDaemon，不启用自动登录；先取 panic 与服务启动日志，再分别检查图形域和后台服务 | 04 已在 loginwindow 验证 Tailscale Online、SSH、oMLX 内置模型 health；出现过 WindowServer watchdog panic，但根因尚未被解释 | 每台 Mac 都需独立冷启动与 loginwindow 验收；后台 TCC、GUI/钥匙串依赖逐服务验证，不能凭 SSH 在线宣称业务恢复 |
| 断电/启动盘锁定 | AC 恢复开机后由 M6/外部观察器轮询；若 FileVault 要求解锁，则走现场解锁或配置独立解锁责任人 | 04 当前 FileVault Off、AC autorestart 曾实测开启；不能推断所有 Mac 状态相同 | 供电恢复不等于磁盘解锁；UPS/供电故障域及每台冷启动验收仍需登记 |

**总恢复顺序：**确定主机仍有电/启动 → 检查系统服务与主机身份 → Tailnet/MagicDNS → LAN → Thunderbolt 跳板 → 现场控制台；服务故障再查 DNS、证书、ACL 和后端。禁止先扩大 ACL、删密钥、改 TCC 数据库或同时重启多个中枢。每次演练都记录失效检测时间、接管时间、恢复时间、回切时间和剩余单点。

### macOS 无头运行边界

这里的“CLI-only”定义为**无需桌面用户登录即可 SSH/Tailscale 运维**，不是关闭 macOS 图形系统或伪造 Linux 式 multi-user target。macOS 仍会运行 WindowServer/loginwindow；在没有现场回退前，不 bootout/禁用 `loginwindow`、不启用自动登录，也不把用户 LaunchAgent 机械搬到系统域。自动登录会扩大本地物理访问风险，且不能修复 WindowServer 崩溃。

无头管理的必要链路按顺序为：AC 恢复自动开机 → FileVault 状态/解锁门槛明确 → 系统 launchd 域的 Tailscale daemon 在线 → Remote Login/SSH 可达 → 两条独立救援通道可用。用户 GUI 域作业（Fleet Ops cycle、模型 GUI、钥匙串凭据等）要逐项分离：只有确认不依赖登录钥匙串、用户目录权限和 Aqua 会话，且 system-domain 启动/日志/回滚均实测后，才可改成 LaunchDaemon。不得将 GUI 域采集器“配置在位”当作登录窗口仍会执行。

04 曾出现 WindowServer watchdog timeout 并触发内核 panic；报告同时记载 compressor segments 达上限、90 个 swapfiles。该证据说明系统承受过显著内存/图形会话压力，但尚不能单独证明根因。维持无自动登录和当前系统级网络/SSH 管理路径；保留 panic 原件，并在下一次现场窗口检查 panic 前后内存压力、WindowServer 崩溃日志、外设和模型服务负载。验收必须分别覆盖：受控冷启动停在 loginwindow 后 SSH/Tailnet 恢复；用户会话退出后系统级管理仍可用；GUI 域任务的暂停/恢复已被登记。远程管理在线不等于 WindowServer panic 已修复。

### 出口链路

- 飞鱼星主 WAN 与备用 WAN 必须来自不同故障域（不同运营商/CPE/蜂窝），按路由器 WAN 健康检测切换；WAN3 只有上游和接口角色确定后才纳入。
- 主备切换与回切分别验收：DNS/TLS/Tailnet 控制面、SSH、业务出口、丢包/恢复时间。路由器配置导出与 LAN 控制台恢复先于写配置。
- 主机 Wi-Fi 只有接入独立上游、DHCP/默认路由优先级清晰、拔有线后实测恢复，才算备用链路；同一 LAN 的 Wi-Fi AP 不构成独立 WAN。
- 2.5G 交换机和多网卡提升站内带宽；LACP/active-backup 只在链路/交换配置及 MTU 验收后逐机启用。不能把双口但同一交换机/供电当成完整故障域冗余。

### DNS、服务与应用

- 节点管理使用 Tailscale MagicDNS 名称；应用使用 `*.svc.unit.internal` 服务名，不直接固化节点 IP。
- CoreDNS 已是双节点部署。最新 M4 正式服务探针确认 A/B 的 DNS 地址、UDP、TCP 均 PASS，且从两台解析器得到的 `ops.remote.svc.unit.internal` 答案都指向 B `100.127.82.84`；B HTTPS、TLS 有效期、请求、liveness、readiness 也均 PASS。当前属于“两个可查询解析器 + 单一业务后端 B”，不是后端 HA；不能把相同答案当成健康切流。A 的 `ops-standby.remote.svc.unit.internal` 仍是 LAN-only、自签证书的健康入口，并未证明可承载 B 业务。逐客户端 Tailnet ACL/9443 可达性和标准 TLS 信任仍要按正式探针逐条验收。下一步先定义 A/B 等价的业务契约和健康接管机制，再考虑 Tailscale Service/VIP；门槛是客户端正反向授权、标准 TLS、后端故障切流、恢复回切与 DNS 缓存 TTL 测试全通过。
- Tailscale Services/VIP 可以作为后续服务入口候选；当前观察快照为 `services=0`，不应宣称已用。Apps/App Connector 只在确有外部 SaaS 私网访问需求时启用，当前 `app_connectors=0`，没有必要为了“用全功能”而部署。
- Nginx 只作为登记服务的受控入口/反向代理；上游使用 DNS/service identity、健康检查与 TLS；禁止用一个共享通配入口绕过服务 ACL。

## 数据和 Model 盘

### 128G Studio Model 卷

当前目标卷身份：APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，挂载点 `/Volumes/Model`。现读表明盘已在 128G Studio 并由按 UUID 的 LaunchDaemon 自动挂载；已有模型与缓存目录约占 1TB，未执行过本轮移动/复制/清理。该卷角色定义为“推理模型/缓存热数据”，不能兼作唯一备份，也不能只因盘挂载就判定推理完成。

后续顺序：盘内目录清单与模型 manifest/hash → 选定一套实际服务运行时 → 只读配置审查 → 单模型/小流量 shadow → 管理 API key 0600 与服务用户 → 只绑定 Tailnet/受控地址且 TLS/ACL 完整 → 原生请求成功/失败鉴权 → 登录窗口/重启后恢复 → 备份清单与恢复抽样。Time Machine 机械盘单独配置和验证；不得在没有确认卷/提示语义前抹盘或接管既有备份。

### 备份规则

- 至少一个不与源主机同盘、同机、同一电源故障域的副本；关键目录须有第二个独立故障域副本。
- 每个备份保留源、目标、加密、保留策略、最近成功时间、最新恢复演练时间和恢复负责人。
- 用随机样本和完整性校验完成恢复演练；恢复到隔离位置，不覆盖生产数据。
- NAS/Time Machine/PBS 各自负责不同数据集合，禁止把一个服务状态扩展成全数据保护状态。

#### 当前存储副本与故障域

| 数据/目标 | 已核实状态 | 故障域判断 | 完成保护所缺的证据 |
|---|---|---|---|
| PVE VM/CT（UM870） | `backup-staging` 与 `backup-hdd` 都在同一 ext4 文件系统；PBS `bot-05-pbs` active，PVE 可列出 VM 101/102、CT 110 的近期备份对象 | 两个本地 storage ID 是同一底层盘；PBS 是另一主机，但同站电源/网络故障域仍需评估 | PBS verify 结果、隔离恢复成功、服务启动与数据抽查；本地介质故障单独演练 |
| NAS 文件/跨机副本 | NAS RAID5 当前 4/4 在线，USB ext4 盘已挂载；登记的 `fleet-state`、`models-archive`、`pve-vzdump` 曾实测为空；PVE 未配置 NAS 目标 | RAID 与机箱 USB 盘同机，不是异机副本；USB 盘也未有目标数据证据 | 明确来源和数据集、NAS 共享读写身份、计划/回执、容量与留存、端到端校验及隔离还原 |
| 128G Studio Model/设置 | 2TB Model 卷已在 Studio 挂载且为混合用途；TimeMachine APFS 卷已挂载，但 `tmutil` 尚无 destination；oMLX 仍使用内置模型根 | Model 热数据盘与 Studio 同机；TimeMachine 盘虽独立介质仍同机/同供电，且尚未成为有效备份目标 | 用户在 Studio 选择并配置 Time Machine 目标；首备完成后抽样恢复。模型清单/hash、应用配置/密钥恢复责任另行定义；不抹盘或重分卷 |
| 运维/记忆中枢状态 | 当前维护账的 `backup_restore` 大多 PENDING/BLOCKED，不能由节点 UP 或存储在线推导完成 | 中枢配置、凭据、事件/任务账本与数据副本是否异地，目前没有一个已验证的全量恢复链 | 逐服务登记状态文件/数据库/密钥的归属、加密副本、RPO/RTO、恢复顺序、恢复负责人和演练回执 |

在业务 owner 给出每类数据的 RPO/RTO 和保留要求前，只维持“现状登记与安全恢复”阶段，不启动 NAS 全量同步、不配置未知覆盖规则，也不把模型盘作为备份盘。

## 记忆、任务与可观测性

- 记忆域先标数据级别与来源，单位数据与个人知识库隔离；索引有数据目录、删除/过期策略、召回引用和授权边界。记忆组件按现有 SSOT 登记，不复制个人 MEMORY。
- Fleet Ops 负责机器/服务 inventory 与维护检查；M4/A 的采集器负责产生观测；M6 可汇总跨站状态。采集器必须有唯一写方、系统启动依赖、心跳/新鲜度与本地落盘保护。
- OMO Broker/Ledger 负责正式任务准入、派工、状态与结果；机器服务目录可声明“可派工能力”，但不能自行提交/重试正式任务。
- 所有告警带节点身份、服务身份、来源与时间；分开显示 UP、登录可管理、服务可用、备份可恢复四个层面。
- 运维中枢自身必须有外部看护（M6/独立云探针）、数据异地备份与可人工恢复步骤，避免让告警系统成为唯一知道自己坏了的系统。

### 2026-12-06 03:16 CST 网络兜底现测补充

单位 01–04 的 Tailscale netcheck 均显示 UDP 可用、IPv4 可用、IPv6 不可用，最近 DERP 为北京；04 到 01/03 为 LAN 直连、到 02 仍经北京 DERP。04 当前已在 loginwindow 下由系统 Tailscale daemon 保持 Online，并可分别从 MBP 经 Tailnet 与经 03 Thunderbolt 跳板 SSH 管理。它证明“无人 GUI 登录时管理服务可用”，不证明冷启动、双 WAN 接管、链路故障自动切换或 DNS 服务级 HA。执行节点容错要分成三类：同机物理第二网卡（需实际接线并验证）、同站备用 SSH（LAN/TB）、不同出口的 Tailnet/DERP；只有前两条当前有节点级实测，尾网的外部出口独立性仍未证明。

本阶段运行口径继续遵守：每台主机、每个网卡、每条上游分别读载波/地址/默认路由/实际连接与服务响应；路径不可用不能折成机器离线，空输出不能折成无配置。维护窗采用一条链路一次切换，保留固定主机密钥和现场恢复；记录检测/接管/恢复/回切时延，未演练的策略只标为候选。04 已经 Tailnet 批准并重新验证双路径；其账号组、Model 外盘推理 TCC、TimeMachine 目标、冷启动和故障切换仍分别未结项。

2026-12-06 03:20 CST 从 04 对 A/B 的现读补充：两台 UDP/TCP 53 端口连接可建立，但 `ops.remote.svc.unit.internal` 的 UDP 与 TCP 查询都返回 DNS `REFUSED`；A/B 的 TCP/9443 未建立。DNS 端口可连与查询获准是不同检查面。MBP 此前能解析同名记录，说明要从策略/来源范围继续排查；在读到现行 ACL/服务器 allowlist 前，不改宽泛授权、不把 DNS 或 HTTPS 记为已可用。

2026-12-06 03:28 CST 已把 A CoreDNS ACL 精确增加 04 `100.106.3.109/32`，保留原允许源并备份；从 04 对 A UDP/TCP 查询与 Tailscale DNS stub 查询均成功。B 仍未修改，已准备受哈希保护、仅需 ops sudo 交互认证的脚本；在执行并验收前，DNS 双点对 04 仍未闭环。A 的 Nginx inactive、A/B 的 04→9443 未建立，业务 HTTPS 入口仍不可用。DNS 答案现在指向 B，不能将这一修复包装成业务服务高可用。

2026-12-06 03:34 CST 入口复核：A 的 Nginx unit 被显式 mask（`/etc/systemd/system/nginx.service -> /dev/null`，链接时间 12 月 3 日），因此没有恢复它；B 虽监听 9443，但 SNI server block 的应用 allowlist 也未含 04。04→B TCP/9443 仍不通，还需单独确认 Tailnet grants/主机防火墙。不要以 CoreDNS NOERROR 代替 HTTPS 服务验收。

2026-12-06 03:35 CST 正式维护账刷新仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`（inventory OK、snapshot FRESH）。`infra-ops-01` 和 `infra-net-01` 的服务健康/监控/更新读数已 PASS，但管理访问、网络性能、备份恢复未完成；04 的身份/服务健康/监控 PASS，其管理访问、网络性能、更新与备份恢复仍 PENDING；i9 可达但除 identity 外仍 PENDING。不可用实时可达或单条探测替代维护回执。

## 分阶段实施与退出闸

| 阶段 | 范围 | 允许进入下一阶段的证据 |
|---|---|---|
| 0. 身份/事实底图 | 现役 Tailnet 成员、策略、tagOwners、设备标签、各主机 OS 账号、地址/主机密钥、服务目录对齐 | 人员身份来自管理端 roster；每台机器有 owner/角色/管理路径；未知项保留为未知，不猜测 |
| 1. 救援和无人值守 | Mac CLI-only 迁移（逐台）、FileVault/AC 策略、Thunderbolt/LAN 备用、A/B/DNS/Nginx 只读健康 | 两条恢复路径验证；登录窗口下 SSH/Tailnet 冷启动测试；禁用 GUI 客户端前保留物理救援与回退 |
| 2. 账号与 ACL | 建组、PVE 具名账号、Linux/macOS 服务账号、Tailnet 最小权限 | ACL 正向/负向矩阵通过；双管理会话可用；策略 ETag 前像和回滚通过；无未登记宽泛 grant |
| 3. 服务发现与网络 HA | DNS 名称、TLS、Nginx、A/B健康切流、Tailscale Services 评估 | 模拟单服务/单 DNS 失效和回切；客户端系统解析、证书、ACL 通过；服务登记与运行事实一致 |
| 4. 存储、Model 与记忆 | 128G Model 推理试点、Time Machine/PBS/NAS 分工、数据级别与恢复演练 | 原生推理可用、匿名请求被拒；容量/SMART/模型 hash 通过；恢复样本成功且来源/目标清楚。04 的外置卷已确认被 macOS TCC 在后台会话拒绝，先完成一次用户授权，再在 loginwindow 服务上下文验收；PPPC 的可移动卷授权仍要求用户批准，不能把 MDM 当成静默授权承诺。 |
| 5. 调度与舰队铺开 | 服务发现注册、节点自动注册报告、所有 active 节点分批维护 | 入网节点先 quarantine/identity check，再登记标签、owner、能力与维护计划；每个节点有当前回执和剩余缺口 |

每轮只写现役总账的证据与缺口，不因离线候选、SSH 可达、服务 active、API HTTP 200、设备在线或配置文件存在而宣称整机完成。

## 本次继续执行的现状基线

### 2026-12-06 04:37 CST NAS 实际备份缺失

NAS 上 UGREEN `syncbackup_serv` 是运行中的常驻服务，不代表备份作业发生。该 service 的 journal 过去 24h 为 0 条；`/volume1/backups/fleet-state`、`models-archive`、`pve-vzdump` 均为空、文件数 0。当前备份副本缺失；需先明确三类来源的责任人、路径/范围、排除、运行频率、保留和删除传播，再做小样本还原验收。不得直接让未知来源覆盖目标。

### 2026-12-06 04:36 CST 网络中枢入口复验

B 的 DNS 与 Nginx pilot 仍 active；配置摘要维持已审候选脚本基线，尚未应用。B 本机正确 SNI health 为 200，但从 M4 运维中枢 03 实测 B DNS `REFUSED`、B HTTPS 403；A DNS 仍解析到 B，A HTTPS 不可连接。B 目前不是 HA 服务；单点与来源准入问题须先修复并验证用户路径，再谈 DNS/HTTPS 自动切换。

### 2026-12-06 04:26 CST 04 崩溃后无 GUI 管理复验

04 当前 `loginwindow`，严格 SSH/Tailnet 可达；Tailscale 系统 LaunchDaemon、oMLX 系统 LaunchDaemon 均运行，oMLX health=200，AC `autorestart=1`、`sleep=0`、FileVault Off。当前采样内存 95% 空闲、swap=0，但诊断目录保留多份 WindowServer crash/spin 报告与 12 月 5 日更新的 panic 索引；本轮不能将该索引与用户粘贴的 panic 一一绑定，也不能归因到唯一根因。一份 12 月 4 日 15:25 的 stackshot 记录了 WindowServer 主线程 12/12 样本停在未符号化的 SkyLight 调用链，CPU 时间和 footprint 较低；这排除不了内存压力以外的因素，也不足以确定具体责任组件。01–03 当前也可分别经现存管理链 SSH，且各自有系统域 Tailscale daemon，但它们目前都在登录用户桌面。上述结果不能替代每台冷启动、登录窗口与链路切换演练。

Model 卷当前挂载在 04，但现役 oMLX 仍使用内置盘模型；Time Machine 尚未配置目标。没有改动 TCC、推理配置、账号、网络或备份状态。

### 2026-12-06 03:07 CST 单位四台 Mac 无头管理现读

MBP 对 unit-mac-01 至 04 逐台以严格主机密钥 SSH 读取主机身份、`/dev/console`、系统域 Tailscale LaunchDaemon 与实际 daemon socket，并读取 AC `autorestart`。四台 SSH 均成功；四台 Tailscale 均为 `Running/Online=true`，AC `autorestart=1`。01/02/03 当前 console owner 为 `xiamingxing`，04 为 `root`（登录窗口）。04 的 Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载；系统 oMLX LaunchDaemon 的健康端点为 healthy。02 的 Tailscale 一次默认 socket 查询不可读，随后由 `/var/run/tailscaled.socket` 正确读取为在线；按默认 socket 失败不能判节点掉线。

这个读数支持把“登录窗口下可用的系统管理服务”作为单位 Mac 的目标，无须启用自动登录。它不支持把 macOS 改成所谓 CLI-only/禁用 WindowServer：macOS 仍保留图形登录栈，而 LaunchDaemon 独立于已登录桌面运行。四台尚未逐台证明故障后冷启动恢复、拔线切换、节点入站 SSH、panic 根因及自动切换；01 的 Tailnet 入站 TCP/22 历史仍需单独验收。下一轮依次安排一台一窗的受控重启和用户会话退出测试，期间保持 03 Thunderbolt 跳板、固定主机密钥、现场电源/显示器恢复入口，任何一台验收失败都暂停下一台。

- 2026-12-05 M4 权威维护检查：`PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，`inventory=OK`、`snapshot=FRESH`。在线采样不等于维护验收；具体节点和证据见 commissioning log。
- Tailnet observer 现有安全快照可以报告设备/策略计数和摘要，但不返回人员 roster、完整 groups/tagOwners 内容；现阶段不能安全地猜成员组。
- 2026-12-05 22:38 CST 官方资料与现场状态复核：04 仍停在登录窗口（`/dev/console=root`），系统 LaunchDaemon `com.tailscale.tailscaled` 的 plist 有 `RunAtLoad=true`、`KeepAlive=true`，当前 daemon `Running`、Tailnet `Online=true`，MagicDNS `unit-mac-04.starling-lungfish.ts.net`；MBP SSH 通道可用。官方文档存在口径冲突：macOS variants 页面称 CLI `tailscaled` 可在登录前运行且只推荐由有经验管理员管理的无人值守安装；官方 unattended 指南又写 macOS standalone daemon 当前不受支持，并明确 unattended mode 仅 Windows。故本机当前在线是现场实证，不等于官方承诺的冷启动支持；必须在有两条恢复路径和现场回退条件下做受控重启验收。当前未重启、未改配置。Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载 `/Volumes/Model`。
- 2026-12-05 22:28 CST 复测：单位 01–04 均有系统级 Homebrew Tailscale daemon，且当前没有 `/Applications/Tailscale.app`。04 现停在登录窗口（`/dev/console=root`、FileVault Off）仍 Tailnet Online，MBP→04 Tailnet SSH 成功；该事实证明未登录时管理路径此刻有效，仍不替代受控重启验收。01 的默认 `~/.local/bin/tailscale` 已修复为连接 Homebrew daemon socket，原包装器保留备份；01 的 SSH/22 对 MBP 与 `tag:hub` 仍超时，原因未明，保持策略最小权限并继续排障。四台 AC `autorestart=1`，FileVault 均 Off；这是登录前可启动的必要条件之一，不等于 panic 修复或用户域服务启动。
- A/B CoreDNS 当前都可经 UDP/TCP 应答；`ops.remote.svc.unit.internal` 仍只解析到 B。A 已具备并通过 M4 故障隔离演练的 LAN HTTPS 摘要备用入口，B 不可达时该客户端切到 A、恢复后切回；这只覆盖 Fleet Ops 摘要消费者，业务 DNS 与其他应用仍没有通用健康切流。
- 2 TB Model 盘已物理迁至 128G Studio、UUID 和挂载点在受控重启后复核通过；当前 oMLX/LM Studio 没有进程或监听，LaunchAgent 停在未登录的用户域，外盘模型接入、访问授权及无头推理均未完成。1 TB TimeMachine 卷已接入但 macOS 尚无备份目标，未产生首备。
- 22:28 CST 04 存储复核：Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍以 `/Volumes/Model` 挂载；按 UUID 的 LaunchDaemon 周期运行且最近退出码 0。1TB TimeMachine 卷虽然已接入，但 `tmutil destinationinfo` 返回 `No destinations configured`；因此备份盘还未成为 Time Machine 目标，也没有首备证据。配置目标需现场选择既定磁盘并确认加密选项，不能把已插盘当作已备份。
- 服务登记已有 Fleet Ops 唯一真源：`fleet-ops/inventory/hosts.toml` 内登记 58 条端点，`generated/ports.json` 是生成投影。M4 现役 checkout 为 commit `7c62d4d`，`com.fleetops.cycle` 已加载；2026-12-06 03:07 CST 现场复核 `tools/cycle.sh`/`tools/collect.py` 都没有调用通用 `tools/service_health.py`，状态目录仅有 `unit-endpoint-health.json`、没有通用 service-health reading。M4 当前的 `unit_endpoint_health.py` 只覆盖 6 个固定单位工作/PBS 端点，不能代替已登记的其他健康端点。故服务发现的登记面已存在，通用服务健康生产、调度与全舰队覆盖仍未闭环。Fleet Ops 本机 checkout 当前落后 `origin/main` 46 commits 且有大批并行未提交改动（包含 service health/HawkUI/cycle 等文件）；这些改动尚未部署至 M4。继续接线前须由 Fleet Ops owner 先同步审阅该并行改动，再为唯一周期增加受控 producer、鲜度/失败告警及恢复回执；不得将当前脏工作树误认为生产能力，不另建注册表或调度器。
- 2026-12-06 00:16 CST 追加只读核验：Tailscale Services API HTTP 200、`vipServices=0`。04 的 Model UUID 当前仍挂载；对应 LaunchDaemon 为 `RunAtLoad=true`、每 60 秒重试，脚本按 UUID 检查并尝试挂载。冷启动自动挂载仍未独立验收，且本轮未发现 oMLX/LM Studio 进程。详情及判定边界见 commissioning log。
- 2026-12-06 00:22 CST 从 MBP 严格 SSH 复核 04：控制台未登录（`console=root`），system Tailscale LaunchDaemon running；用其实际 socket `/var/run/tailscale.brew.sock` 查询得到 `BackendState=Running`、`Online=true`。这确认当前 headless Tailnet 管理链仍在线，不代替后续重启/断网容错验收。正式维护状态须从 M4 采集端读取；当前仍是 `PASS=0 PENDING=23 BLOCKED=14`（37 台）。
- 2026-12-06 00:23 CST 对 Model 卷做在线恢复演练：无推理进程/监听时卸载后触发系统 LaunchDaemon，约 2 秒自动挂回，UUID 一致。在线守护自愈通过；冷启动自动挂载仍待验收。
- 2026-12-06 00:24 CST 从 MBP 严格 SSH 验证 04 的两条管理路径：Tailnet MagicDNS 直连与经 `unit-mac-03` 的 Thunderbolt Bridge `unit-mac-04-tb` 均成功，固定主机密钥一致。当前具备两条已验证入口；自动故障切换能力未由此证明。
- 2026-12-06 03:41 CST 04 在 loginwindow 且未登录 GUI 时 SSH 可达，系统 Tailscale LaunchDaemon 返回 `Running`，Tailnet IP `100.106.3.109`；AC `sleep=0`、`autorestart=1`、`womp=1`、`tcpkeepalive=1`，FileVault Off。Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载，oMLX system LaunchDaemon running、`/health` 200。它证明此刻无 GUI 用户会话仍可运维，不能证明 panic 根因已修、冷启动免现场已验或 Model 权重确已被运行时加载。04 的 A DNS 答案指向 B、B 无答案，04 到 A/B 9443 均超时；业务 DNS/HTTPS HA 未成立。详见 commissioning log 的 03:41 实测。
- 2026-12-06 03:48 CST M4 正式维护账再次刷新，样本年龄 43 秒，inventory/snapshot 仍为 OK/FRESH，汇总 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`。这次快照显示 bot-01–05、06–08 与 VM worker 样本已 UP；`bwg2` 为 DOWN；`nas` 与 `unit-nas-01` 因回执缺失仍 PENDING；其他分项没有因此自动转 PASS。单节点现场状态与跨舰队维护验收保持分开。
- 2026-12-06 03:50 CST 对单位四台 Mac 逐机只读复核：01–04 的 SSH 通道均可用、Tailnet daemon 在线，Tailscale CLI 对 01/02/03/04 分别返回 `Running`，AC 设置均为 `sleep=0`、`autorestart=1`、`womp=1`；01/02/03 console owner 为 `xiamingxing`，04 为 `root`。服务标签不同：01/03/04 使用 `com.tailscale.tailscaled`，02 使用 `sh.brew.tailscale`，不能用一个 label 判断全体。
- 同批 `sudo -n -l` 发现 `xiamingxing` 在 unit-mac-01、02、04 均有 `(ALL) NOPASSWD: ALL`；03 有 `(ALL) ALL`，并有 ServBay、`networksetup` 等额外免密命令。该个人账号具备 root 等价能力，不符合目标最小权限。尚未改 sudoers；须先审计 launchd/运维命令的真实 sudo 依赖、准备具名救援身份与回滚，再逐机收窄，不能批量撤权。
- 2026-12-06 00:27 CST 低负载基线：16 MiB SSH 数据传输 Tailnet 6.01 MiB/s、Thunderbolt 5.02 MiB/s；Tailnet 当前通过中继约 35 ms。仅单次基线，网卡协商/错误计数、重复波动与代表性负载资源样本未补齐，所以 `network_performance` 暂不 PASS。
- 04 接口交叉读数：`en0` active 2.5GbE full-duplex，LAN 默认路由 `192.168.77.1`；Thunderbolt `bridge0` active，`10.251.247.4/28`；`en6` 是 100baseTX 链路本地地址；Wi-Fi 未关联 AP。错误计数尚无可用读数，不能据一条链路样本关闭网络性能验收。

### 2026-12-06 04:21 CST 运维调度与 Model 运行态复核

M4 (`unit-mac-03`) 的正式 Fleet Ops 周期 `com.fleetops.cycle` 当前是 `gui/502` 下的用户 LaunchAgent，`StartInterval=300`，最近运行退出码 0。它能在当前用户会话提供周期采集，但不能据此承诺注销或无头重启后持续采集；在 Fleet Ops 并行改动整合前不部署替代调度。128G Studio 04 当前在 loginwindow，系统 Tailscale 与原生 oMLX headless LaunchDaemon 在线；原生认证模型列表为两个内部盘模型。外置 Model 卷中另一套 23 模型 endpoint 均停止，27 条 active symlink 目标存在；尚未启动、选择或接入外盘模型。Time Machine 仍无 destination。以上需要继续作为不同验收项处理。

### 2026-12-06 04:23 CST 单位 NAS 存储基线复核

四盘 RAID5 当前全员在线，Btrfs 卷约 10.87 TiB、空闲约 10.83 TiB；另有约 13 TiB USB ext4 卷挂载，当前空用接近零。SSH、Samba、UGREEN sync-backup 守护进程 active，但维护回执缺失，且没有作业级完成、数据一致性抽样和恢复演练证据。应将 RAID5 视为可用容量/单机冗余，把 USB 盘当作“候选副本目标”而非已验证备份；下一阶段只读确认同步备份的源、目标、范围、保留与作业记录，再做小样本恢复，避免直接将全部 NAS 数据覆盖写入未知 USB 目标。

### 2026-12-06 05:30 CST 04 登录窗口下的远程恢复复验

从 MBP 严格 SSH 实连 04，当前 console owner 为 `root`（loginwindow），证明无需登录图形桌面即可管理。Homebrew Tailscale CLI 通过 `/var/run/tailscale.brew.sock` 返回 `BackendState=Running`、`Online=true`、Tailnet IPv4 `100.106.3.109`、MagicDNS `unit-mac-04.starling-lungfish.ts.net`，设备不是 exit node。`com.tailscale.tailscaled` 的系统 LaunchDaemon 为 `RunAtLoad=true`、`KeepAlive=true`；本机 SSH 22 端口可连。FileVault Off、系统 sleep=0、断电恢复 `autorestart=1`。因此当前配置支持系统启动后不经桌面登录恢复 SSH/Tailscale；尚未做主动重启后的冷启动验收，也不能据此断言 WindowServer panic 根因已修复。

Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载；oMLX `http://127.0.0.1:8000/health` 返回 healthy、识别 2 个模型但 `loaded_count=0`，后台模型推理仍未验收。Time Machine 仍为 `No destinations configured`，没有启动备份。此次仅复验，没有改系统设置、模型配置或备份目标。

05:30 再从 04 做 DNS 客户端复核：A `100.111.221.105` 能解析到 B `100.127.82.84`；直接查询 B `100.127.82.84` 返回 `REFUSED`。修复仍待 B 上交互 sudo 应用。

另只读检查 `~/.omlx/settings.json`。先前顶层字段查询未发现 `model_dirs`，属于字段路径错误；正确字段 `settings["model"]["model_dirs"]` 当前只有内置模型根。oMLX 健康仍是 2 个模型已发现、0 个加载。尝试核对 Model 卷目录与应用版本的组合读数超过 10 秒，已中断；不据此推断外盘损坏，也不把“盘已挂载”判为“模型已接入”。

### 2026-12-06 05:38 CST M4 维护账与网络服务探针刷新

从权威 M4 `unit-mac-03` 运行 Fleet Ops 正式 `maintenance_check.py`：`inventory=OK`、`snapshot=FRESH`，`PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，采样年龄约 86 秒。多个此前显示不可达的 worker 当前网络样本为 `UP`，但其管理权限仍 `BLOCKED`；在线样本不自动改判维护通过。`bwg2` 样本为 `DOWN`。该维护账是 37 项全舰队分项状态，不代表 37 台都离线。

从 M4 运行通用 `tools/service_health.py --trust-dir ~/.local/state/fleet-ops/service-health-trust`（stdout-only，无 `--output` 写回）：`infra-ops-01-coredns` 全部 `PASS`；`infra-net-01-coredns` 的地址可达，但 UDP/TCP 查询为 `DNS_ERROR`；`infra-net-01-ops-https` 的 TLS 到期/身份检查 `PASS`，业务请求、liveness、readiness 为 `REQUEST_FAILED`。与 B 本机 SNI `/healthz`=200 及 HTTPS 403 相互印证：B 服务本身可应答，M4 的客户端访问仍被授权策略拒绝。

现役 `tools/cycle.sh` 会周期运行固定 `unit_endpoint_health.py`、维护检查与其他采集步骤，但源码没有调用通用 `service_health.py`；已有 `service_alert_feed.py` 只在显式配置 `service-incidents.json` 时运行。故当前通用探针仍是手动运行，不是周期健康/告警闭环。`com.fleetops.cycle` launchd 最近执行退出码 0、周期 300 秒、当前 `not running`（间歇任务的空闲态）；仍属于 `gui/502`，不能证明登出后持续调度。

B 的 access repair 尚未执行：Tailnet SSH 可达，B 本机 health=200，修复脚本仍是原 SHA-256 `9bc1ec379936e465c21ed6c876428e62fc304958e0b0220cfd65c7d388ce86b4`。修复需要 `ops` 在 B 交互 sudo；M4/04 需要随后分别复验 DNS 客户端策略与 HTTPS 读接口。

### 2026-12-06 05:53 CST 04 恢复后与全舰队中心服务复验

MBP 通过固定主机密钥重新连到 `unit-mac-04`：当前 console owner 为 `xiamingxing`，系统 Tailscale daemon 进程运行，使用实际 socket 查询为 `BackendState=Running`、`Online=true`、Tailnet IPv4 `100.106.3.109`。Model APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载于 `/Volumes/Model`。oMLX 回环健康为 `healthy`，默认模型 `MiniCPM5-1B-MLX`，已发现 2 个模型但 `loaded_count=0`；因此当前恢复的是管理和服务进程，不是 Model 盘推理验收。

从权威运维中枢 `unit-mac-03` 新跑维护账：`PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，`inventory=OK snapshot=FRESH`；多个此前管理受阻的目标现在有 `UP` 样本，`BLOCKED` 仍表示准入/验收受阻，不能折成设备离线。随后用 Fleet Ops 的只读 `service_health.py` 对三个现役端点复验：A（`infra-ops-01-coredns`）仍 `PASS`；B（`infra-net-01-coredns`）为 `DEGRADED`，UDP/TCP 均 `DNS_ERROR`；B 的 HTTPS 地址与 TLS 到期检查 PASS，但 HTTPS/liveness/readiness 请求均 `REQUEST_FAILED`。尚未应用 B 的 sudo 修复，也没有更改 Tailnet 策略、账号或网络配置。

本轮确认 Fleet Ops 正式 checkout `unit-mac-03:~/Project/fleet-ops` 为 `main`、HEAD `7c62d4d`，仅有既存的 `docs/RUNBOOK-machine-maintenance.md` 修改。其现役 `tools/cycle.sh` 仍由用户域 `gui/502` 的 `com.fleetops.cycle` 每 5 分钟调用；服务健康只读程序没有接入此周期，且周期依赖用户图形会话。未修改该 checkout、未安装新调度器，也未运行测试。

本轮未收敛 macOS 管理员/NOPASSWD、Linux root SSH 或 Tailnet 人员组：现有账号/密钥用途与人员 roster 尚未形成可验证映射。Tailnet 写 OAuth、B 端交互 sudo、NAS 备份源范围、Model 可移动卷 TCC 授权分别仍是变更门；当前证据不足以安全地自动写入。恢复顺序仍按既有蓝图：先固定恢复通道和前像，再逐项变更，保留失败回执并做正反向验收。

### 2026-12-06 05:59 CST 四台单位 Mac 无线备用链路复核

从 MBP 经固定 SSH 主机密钥并行只读检查 `unit-mac-01..04`：四台 Wi-Fi 均为 Power On，接口 `en1` 均显示旧 IPv4 地址且接口 status active，但 `networksetup -getairportnetwork en1` 四台都报告未关联 AirPort 网络；每台已有约 140 条首选网络记录。虽然接口绑定的 Tailscale 登录页探测返回 HTTP 302，但在未关联 AP 的情况下，这不足以证明流量实际从 Wi-Fi 出口，更不能证明有线断开时 Tailscale 自动接管。服务顺序均为 Ethernet 优先、Thunderbolt Bridge 次之、Wi-Fi 靠后。当前结论：四台都没有已证实可用的无线备用上联，未执行 Wi-Fi 自动加入、服务顺序调整或拔线测试。

本轮用于取默认路由的筛选命令没有得到 `gateway/interface` 字段，所以默认路由仍应从原生 `route -n get` 完整输出复核；不以本次命令的空结果推断没有默认路由。Mac 的下一步应在现场保持显示器/键盘和 Thunderbolt 跳板可用时，先连接明确获准且故障域独立的 Wi-Fi，再核对实际默认路由与公网管理会话；确认路径后才做受控断线和回切计时。

### 2026-12-06 06:00 CST 235H 网络中枢物理故障域复核

从 MBP 使用已登记的主机密钥别名和 `ops` 身份分别读取 A `unit-ops-01`、B `unit-net-01`：两台 Tailscale 与 DNS pilot 均 active；A 的 Nginx inactive（A 的既有 standby HTTPS 单元另行管理），B 的 Nginx active。两台唯一有载波的物理口均为 `enp171s0`；第二口 `enp170s0` 和无线 `wlo1` 均 DOWN。A 的默认路由是静态 `192.168.77.1`，B 的默认路由由 DHCP 指向同一 `192.168.77.1`。当前两节点仍共享网关与 LAN 故障域，主机侧没有现成的物理备用出口；不能把 Tailnet 覆盖层当成第二上游。

两台身份、SSH 主机密钥和只读采样均成功；本次没有进入 `sudo`、更改服务或接口。接入第二上游仍需要现场布线/获准 Wi-Fi 与配置窗口。若要在保持用户在线的情况下做真正的路径容错，先为 A、B 至少一台接入独立故障域的 WAN/上游并验证回连，记录默认路由接管与回切，再滚动处理另一台；不要同时改两台。

### 2026-12-06 06:01 CST Mac 实际路由选择复核

针对上一轮 `route get default` 过滤未读到输出的问题，在四台 Mac 上改用原生 `/sbin/route -n get 1.1.1.1` 并交叉读取 `netstat -nr -f inet`。四台均有 Ethernet 默认路由 `192.168.77.1 → en0`，另有 Wi-Fi 默认路由 `192.168.177.1`（01）或 `192.168.1.1`（02–04）→ `en1`；当前真实目标路由都选择 Ethernet 的 `en0`。结合 05:59 的四台 Wi-Fi 未关联状态，第二默认路由不是已证实的可用容错：没有 AP 关联时不能保证网关邻居、DNS、Tailscale 会话接管。未做拔线或服务顺序修改。

### 2026-12-06 06:06 CST 04 获批后启动面与中枢入口复测

用户已在 Tailnet 管理端批准 `unit-mac-04`。从 MBP 用严格主机密钥 SSH 实测设备在线：`BackendState=Running`、`Online=true`、Tailnet DNS 名 `unit-mac-04.starling-lungfish.ts.net`、IPv4 `100.106.3.109`；`/dev/console=root`，当前停留登录窗口。FileVault Off，AC `autorestart=1`，系统 `com.tailscale.tailscaled` LaunchDaemon 处于 running，因此这次运行中的管理链不依赖 GUI 登录。此读数不替代一次新的受控冷启动验收。

Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载于 `/Volumes/Model`；模型卷挂载 LaunchDaemon 是一次性任务，当前 job 已退出且 `last exit code=0`，不应把 `state=not running` 单独判为故障。oMLX `/health` 返回 healthy，但当前 `model_count=2`、`loaded_count=0`，故磁盘挂载与模型推理仍未闭环。Time Machine 仍报告 `No destinations configured`；没有把 1TB 盘启用为备份目标。

从 04 当前网络视角再次查询网络中枢：A `100.111.221.105` 对 `ops.remote.svc.unit.internal` 返回 B 地址 `100.127.82.84`；B DNS 未返回答案。对 A/B HTTPS 的本轮 curl 均未建立 HTTP（状态码 `000`），只证明这两个管理入口从 04 当前不可用，尚不足以区分链路、ACL 或客户端环境原因。网络中枢 DNS/HTTPS 仍不能宣称高可用，B 的交互式 ACL 修复尚未回执。

06:09 CST 又从 M4 现役采集端运行只读 `tools/service_health.py --trust-dir ...`：A DNS UDP/TCP `PASS`；B DNS UDP/TCP `DNS_ERROR`；B HTTPS 地址及 `tls_expiry` `PASS`，但 HTTPS 请求、liveness、readiness 均 `REQUEST_FAILED`。此前的 B 最小 ACL 修复仍未回执，故障面仍在 B 的服务访问/授权路径；没有修改现役配置。

### 2026-12-06 06:58 CST 04 再次开机后的无头管理与 Model 接线

MBP 经严格 SSH 再次读取 `unit-mac-04`：主机在线，当前 SSH 用户 `xiamingxing`，`/dev/console=root` 且无交互用户会话；系统 Tailscale LaunchDaemon `com.tailscale.tailscaled` running，CLI 通过 `/var/run/tailscale.brew.sock` 确认 `Running/Online=true`，MagicDNS `unit-mac-04.starling-lungfish.ts.net`，IPv4 `100.106.3.109`。默认路由 `en0 → 192.168.77.1`。这再次证明当前 loginwindow 下管理入口可用，不证明 Wi-Fi 或其他独立上联接管。

Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载；UUID 挂载 LaunchDaemon 本身为一次性任务，最近一次退出码 0。系统 oMLX LaunchDaemon 正在运行，`/health` 返回 healthy，发现 2 个模型但 `loaded_count=0`；活动目录未显式配置，现役启动器仍把模型搜索根限定在内部盘，因此外置 Model 盘仍未接入推理。Time Machine 仍无目标。只读查看未发现需立即改动的启动服务故障；本轮未更改账号、磁盘、TCC、推理配置或启动项。

### 2026-12-06 08:15 CST B 网络中枢应用后即时复核与单位 Mac 本地管理员审计

用户已通过 MBP 对 `unit-net-01` 应用 `work-agent-b-hub-access.py`，终端回执为 `B_HUB_ACCESS_APPLIED`。本轮严格 HostKey SSH 只读复核确认主机身份为 `unit-net-01`，`work-agent-dns-pilot.service` 与 `nginx.service` 均 active；本机使用 `ops.remote.svc.unit.internal` 正确 SNI 请求 `/healthz` 返回 HTTP 200（误用 `ops.svc.unit.internal` 返回 421，符合 SNI 守卫）。MBP 对 A `100.111.221.105` 与 B `100.127.82.84` 的 DNS UDP/TCP 查询全部应答，并都将 `ops.remote.svc.unit.internal` 解析到 B `100.127.82.84`。这证明当前解析与 B 的应用端点可用，不证明 DNS 答案按后端健康切换，也不证明业务服务在 B 故障时可迁移；业务仍是单后端。

对四台单位 Mac 的 SSH 只读盘点显示，`xiamingxing` 在四台都属于 `admin`；`sudo -n -l -U xiamingxing` 的精简结果在 `unit-mac-01` 与 `unit-mac-04` 明确列出 `(ALL) NOPASSWD: ALL`，而 `unit-mac-02` 与 `unit-mac-03` 未显示该全权免密规则，但仍有免密单命令授权（如 `powermetrics`；03 还需单独审阅网络配置授权）。这是当前账号治理的高优先级收敛项：先逐机导出 sudoers 来源、SSH key 指纹/用途与自动化依赖，建立并验证恢复管理员入口，再按最小权限撤销 01/04 的全权免密；不能直接删除账号/规则，以免破坏远程恢复。Tailnet 仍只有一名 Owner，人员组尚无真实成员 roster；设备 tag 继续用于机器身份，不冒充人员组。推荐分开日常运维、恢复管理员、只读审计、服务身份，服务身份不得继承人的全权 sudo。

网络兜底结论：Tailnet SSH 在 04 停于 loginwindow 时已实际可用，四台 Mac 的服务与网络读数此前均表明主路由使用有线 `en0`，但 Wi‑Fi 未关联；因此没有第二条已验证的主机上联。LAN/Tailnet 目前提供远程管理的路径冗余，但仍共享电源、单位路由器和部分上游故障域。需要把 Wi‑Fi/USB Ethernet/Thunderbolt 作为候选链路逐台记录身份、路由优先级和恢复入口，只在有实际备用上游并能做拔线/回切演练时才标记为容错完成。DNS 双节点当前都返回同一 B 后端地址；后端健康联动或 Tailscale Service 尚未部署，不能称作业务 HA。

Model 盘角色保持为 128G `unit-mac-04` 的外置模型运行卷候选：本机 APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载，运行中的 oMLX Python 来自该卷，服务 health 正常，但 `loaded_count=0`、当前模型内存为 0；尚无外盘模型发现与真实推理证据。不得把“盘已迁移/挂载”写成“模型已迁移/可用”。存储中心现有 PVE 备份读数显示 PBS 校验健康，但 `backup-staging` 与 `backup-hdd` 共用同一 NVMe 故障域；PBS 位于另一主机但 datastore 只在约 238.5GB 系统 SSD，NAS 尚未证明承接该备份集，隔离还原也未验。下一阶段先做 NAS 备份目标身份与容量准入、PBS 容量规划，再以非冲突 VMID 和隔离网络做代表性还原演练。

### 2026-12-06 08:18 CST 单位 Mac sudoers 来源追溯

对四台单位 Mac 只读执行 `visudo -c` 与来源查找：01/04 的 sudoers 均有效，`NOPASSWD: ALL` 唯一命中 `/etc/sudoers.d/99-remote-setup-tmp`，规则主体是 `xiamingxing ALL=(ALL) NOPASSWD: ALL`；同目录另有 `hawkui-powermetrics` 精确采样规则。02/03 的只读命令未能通过非交互 sudo（返回 `a password is required`），所以没有读取其 sudoers 文件，也不把先前 `sudo -l` 里未显示全权规则等同于完整审计。现阶段不删除 01/04 的临时命名规则：须先查明何时/由哪个初始化流程创建、是否仍有任务依赖，并确认第二个可恢复管理员与 SSH/物理恢复路径后，在变更窗口做备份、精确授权替换和反向验证。

### 2026-12-06 08:22 CST 235H 网络中枢双节点接口与上联故障域复核

从 MBP 使用固定 HostKey 的 Tailnet SSH 只读连接 A `unit-ops-01` (`100.111.221.105`) 与 B `unit-net-01` (`100.127.82.84`)。两机硬件接口状态一致：`enp170s0` 备用口 `NO-CARRIER`，`wlo1` 无线 `DOWN`，仅 `enp171s0` 有载波并取得 LAN 地址；默认路由分别为静态 `192.168.77.1 dev enp171s0`（A）及 DHCP `192.168.77.1 dev enp171s0`（B）。Tailscale 虚拟接口在线。结论是两节点目前能从 Tailnet 管理，但各自没有可用的第二物理口/Wi‑Fi 上联，且默认网关共用同一台家用/实验网路由器；A/B 的主机冗余不消除路由器、上游、供电或机柜故障。下一步网络兜底需先取得独立上游与现场链路，再逐链路做受控拔线、路由收敛、DNS 查询和恢复回切实测；当前未改接口、路由、无线或防火墙。

### 2026-12-06 08:24 CST 运维中枢正式健康与维护账刷新

从现役权威观察端 `unit-mac-03` 通过其本机 Fleet Ops checkout 运行只读 `tools/service_health.py --trust-dir ~/.local/state/fleet-ops/service-health-trust`：A/B CoreDNS 的地址、UDP、TCP 均 PASS；B HTTPS 地址、TLS 有效期、请求、liveness、readiness 均 PASS。紧接着运行 `tools/maintenance_check.py --summary`，返回 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。维护总账仍有较多准入缺证；这三个服务健康端点不代表所有 active 服务均已登记健康契约，也不代表节点维护项目完成。没有请求持久化输出，也未改 Fleet Ops 状态或设备。

### 2026-12-06 08:27 CST 128G Studio Model 当前运行时与模型根复核

在 unit-mac-04 的新一轮只读核验中，Model 盘仍是登记 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`、APFS、PCI-Express 外置卷，挂载 `/Volumes/Model`，总量约 1.9 TiB、可用 993 GiB。当前系统 LaunchDaemon `com.local.work-agent.studio-omlx-headless` 的程序是 `/Applications/oMLX.app/Contents/Resources/Python/cpython-3.11/bin/python3.11`，PID 10511、UID 501；并非从 Model 盘上的 Python 启动。`~/.omlx/settings.json` 的正确字段 `settings["model"]["model_dirs"]` 只有内置模型根；先前查询顶层 `model_dirs` 得到空列表是字段路径错误。健康接口为 `model_count=2`、`loaded_count=0`、`current_model_memory=0`。外置目录 `/Volumes/Model/omlx/weights-local/vision/muse-glimmer-30b-4bit` 存在，SSH 用户对父目录具备 POSIX 读/搜索权限。未鉴权请求 `/v1/models` 返回 401，因此本轮不尝试读取模型 API 清单或任何密钥；也未启动 30B 模型、变更配置/TCC/服务。当前只能确认盘已到位且有候选权重，不能确认现役推理已迁到该盘。候选 v2 的 `subprocess.run(timeout=...)` 不符合本仓有界子进程契约，已停止使用。现有候选 v3 改用有界 `Popen`，且 04 上只读 `--check` 通过；本机 oMLX 0.8.4 源码也确认 `OMLX_MODEL_DIR` 支持逗号分隔多根。现役服务未切换；仍需后台服务身份的受支持卷授权、服务发现/单模型推理及失败回退验收。


### 2026-12-06 08:33 CST B 网络中枢现场执行后复核

用户通过固定主机密钥 SSH 在 B `unit-net-01` 执行 `work-agent-b-hub-access.py`，终端报告 `B_HUB_ACCESS_APPLIED`，备份路径 `/var/backups/work-agent-b-hub-access-20261205T230529Z`，并给出 CoreDNS/Nginx 前后摘要。随后 MBP 严格 HostKey、BatchMode SSH 只读复核：`work-agent-dns-pilot.service` 与 `nginx` 均 active；B 本机正确 SNI `/healthz` 返回 `{"role":"network","node":"unit-node-02","service":"nginx","status":"up"}`。该读数证明进程与本机健康端点可用；正式维护端的完整 TLS/readiness 探针和 A/B 故障接管演练未在此步重跑，仍不宣称网络 HA。未改动 B 配置。

### 2026-12-06 08:38 CST 04 Model 启动器候选 v3 预检

在 04 的 oMLX 0.8.4 安装源码中确认 `settings.py` 读取 `OMLX_MODEL_DIR`，以逗号分隔并写入有效模型根；`get_effective_model_dirs()` 保留配置中的后续模型目录。CLI `serve --help` 也确认使用原生 headless server。此前候选 v2 的 `subprocess.run(timeout=...)` 已在本机 closeout 中修为有界 `Popen.communicate(timeout)`、超时 kill 并有限等待的候选 v3。经 SSH stdin 将候选送入 04 执行只读 `--check`，返回 `STUDIO_LOCAL_OMLX_PREFLIGHT_OK model_volume=MOUNTED`；没有向目标写文件。现役 LaunchDaemon 仍指向 v1，health 正常、`model_count=2`、`loaded_count=0`。因此只证明候选和本机 oMLX 版本契约相容、Model UUID 已挂载；后台进程对卷内文件的 TCC 权限、外置模型发现与推理尚未证明。下一步取得受支持的 TCC 用户授权后，先暂存并备份 v3，切换时保留原 v1 一键回滚，再核验启动日志、认证模型列表、单模型加载/推理及拔盘时内部模型回退。

### 2026-12-06 08:45 CST Mac sudo 规则来源追踪与权限收敛门槛

在工作仓及本地 closeout 对精确名称 `99-remote-setup-tmp` 做检索，没有找到创建它的初始化脚本，因此来源仍未知。检出 A `unit-ops-01` 的旧恢复封存包：它提供受控、15 分钟独立回退的 `work-agent-a-sudo-console`，但当时尚未完成真实物理终端 root/ops 恢复验证；另一份 2026-12-03 A sudo 消费者普查记录 43 个服务、662 条可识别 sudo COMMAND 日志均来自登录会话 cgroup，未能确认自动化/人工来源；这说明免密权限不能直接撤销。此处是历史 12-03 证据，不代表当前运行负载。未运行 30 天宽范围 unified-log 查询（10 秒仍无输出后已中断），未改 Mac 账号或 sudoers。账号分组仍按人员日常运维、独立 break-glass、节点范围只读审计、非登录服务身份分离；Tailnet 真实成员 roster 未取到前不创建猜测人员组或收窄 ACL。
### 2026-12-06 08:44 CST B 网络中枢应用后的实时复验

用户在 `unit-net-01` 执行候选后报告 `B_HUB_ACCESS_APPLIED`。从 MBP 经 `ssh -F /dev/null`、固定 `HostKeyAlias=100.127.82.84`、严格 HostKey 与 BatchMode 重新连接，确认主机身份为 `unit-net-01`，`work-agent-dns-pilot.service`、`nginx` 均为 active。B 本机通过正确 SNI 请求 `/healthz` 与 `/readyz` 均返回 `status=up`，后者样本来源 `unit-mac-03`、年龄约 217 秒。MBP 对 A `100.111.221.105`、B `100.127.82.84` 分别执行 DNS UDP/TCP 查询，均返回 `ops.remote.svc.unit.internal → 100.127.82.84`；MBP 直连 B HTTPS health 也返回 up。随后经 M4 执行权威 `maintenance_check.py --summary`，状态为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，`inventory=OK`、`snapshot=FRESH`。

注意：本次验证 B HTTPS 使用了 `curl --insecure`，只能确认端点响应，不能证明客户端信任服务证书；证书链继续以 M4 正式 TLS 探针为准。一次错误 SNI 的探针得到 421，修正为 vhost 的 `ops.remote.svc.unit.internal` 后得到预期结果。当前 DNS 与业务后端仍单点指向 B，A 的 HTTPS 服务端接管、业务级故障检测、断点切换及恢复演练均未通过本次验证。未改远端配置。

### 2026-12-06 08:52 CST 无线备用与 A 账号权限审计

从 MBP 经严格 SSH 只读采集单位 `unit-mac-01` 到 `unit-mac-04`：四台 `en0` 均 active，当前地址分别为 `192.168.77.202/.200/.203/.204`，实际公网目标路由均选择 `192.168.77.1` 经 `en0`。`networksetup -getairportnetwork en1` 四台均返回未关联 AirPort 网络，所以当前没有已经验证可用的 Wi-Fi 备用链路；本轮没有改服务顺序、无线、路由或网络配置。

从 MBP 以 A 的固定 Tailnet HostKey 登录 `unit-ops-01`，确认 `ops` 同时拥有发行版 `%sudo ALL=(ALL:ALL) ALL` 与 `/etc/sudoers.d/ops` 中的 `ops ALL=(ALL) NOPASSWD:ALL`。B `unit-net-01` 的 `ops` 执行 `sudo -n -l -U ops` 时要求交互认证。A 最近 7 日最多 2000 条 sudo 日志中检出 666 条含命令的调用：`ops` 266、独立 `fleet-dev-observer` 身份 398、root 2；可见调用均无 TTY。观察器实际使用的命令 `/usr/local/libexec/work-agent/tailnet-observer/device-discovery-export` 已有独立命令级 sudoers 规则，说明专用服务身份与收窄命令授权已在使用。

日志不记录每次调用是否走免密，也不凭无 TTY 就区分人工远程 SSH 与自动化。`ops` 调用涉及 Python、`systemd-run`、`systemctl`、`passwd`、`visudo` 等多个类别；因此本证据尚不足以安全移除 `/etc/sudoers.d/ops`。后续应先逐项将长期自动化迁到专用非登录服务身份及明确命令白名单，再保留具名人工管理账号的交互认证与独立恢复身份，逐项回归后才删除宽免密规则。本轮未更改账号、组或 sudoers。

### 2026-12-06 08:54 CST A 备用 HTTPS 入口验收

通过 A `unit-ops-01` 固定 HostKey SSH 只读确认 `work-agent-lan-standby-https.service` active/running、Nginx 正在监听 `192.168.77.31:9443`。其有效 vhost 是 `ops-standby.remote.svc.unit.internal`，自签名 TLS 证书；以错误主业务 SNI `ops.remote.svc.unit.internal` 请求会返回 TLS unrecognized name。M4 `unit-mac-03` 经 LAN 对正确 standby SNI 请求 `/healthz`：系统默认信任校验失败（证书 self signed），`--insecure` 后返回 `{"status":"up","node":"unit-ops-01","role":"standby-lan"}`。A 的 Tailnet 地址 `100.111.221.105:9443` 从 MBP 无法建立连接；Nginx 明确只绑定 LAN 地址。

因此 A 有一个 LAN 内、未通过标准 TLS 信任的 standby 健康入口，但未证实能承载 B 的业务 API 或管理面，也没有共用业务 DNS、健康控制切流或自动故障转移。本次只读，没有启用通用 Nginx、修改证书、DNS、ACL 或防火墙。

### 2026-12-06 08:56 CST 核心中枢维护验收缺项刷新

从 M4 `unit-mac-03` 在 Fleet Ops 权威检出运行 `tools/maintenance_check.py --json`，`inventory=OK`、`snapshot=FRESH`，总计 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`。核心节点当前分项：

| 节点 | 已 PASS | 仍 PENDING |
|---|---|---|
| A `infra-ops-01` | identity、service_health、monitoring、updates | management_access、network_performance、backup_restore |
| B `infra-net-01` | identity、service_health、monitoring、updates | management_access、network_performance、backup_restore |
| M4 `unit-mac-03` | identity、monitoring | management_access、network_performance、service_health、updates、backup_restore |
| 128G Studio `unit-mac-04` | identity、service_health、monitoring | management_access、network_performance、updates、backup_restore |
| NAS `unit-nas-01` | 无 | identity、management_access、network_performance、service_health、monitoring、updates、backup_restore |
| 285H `285h-01/02/03` | identity | management_access、network_performance、service_health、monitoring、updates、backup_restore |

这些是正式回执状态，不等同于此刻的 SSH/HTTP 单项探测。B 本次网络入口手工复验没有自动补写维护回执；单项检查通过仍需按各自责任面完成并生成正式回执。本轮未更改节点或维护账。

### 2026-12-06 09:17 CST B Hub Access 与 Model 目录扫描复核

用户报告在 B `unit-net-01` 应用 Hub Access，脚本输出 `B_HUB_ACCESS_APPLIED` 并创建备份 `/var/backups/work-agent-b-hub-access-20261205T230529Z`。随后以 `ssh -F /dev/null`、固定 `HostKeyAlias=100.127.82.84`、严格 HostKey 复核，CoreDNS/Nginx 均 active，正确 SNI 请求 B 的 HTTPS `/healthz` 返回 `status=up`。从 M4 原生 Fleet Ops 维护端重新运行现役 `service_health.py`：A/B DNS address/UDP/TCP、B HTTPS/TLS expiry/liveness/readiness 全 PASS；`maintenance_check.py --summary` 仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。这是核心网络服务健康读数，不是 DNS 业务故障接管或全网准入完成。

128G Studio `unit-mac-04` 的 Model 卷挂载，oMLX 0.8.4 OpenAPI 显示 `GlobalSettingsRequest.model_dirs` 为字符串数组，且 `/admin/api/reload` 支持目录重扫。Model 权重目录 `/Volumes/Model/omlx/weights-local/vision/muse-glimmer-30b-4bit` 与配置/权重索引文件存在，SSH 用户有 POSIX 读/搜索权限。保留原 `settings.json` 备份后，通过 main-key Bearer 请求尝试将目录父级增量加入并调用 reload；接口报告 `runtime_applied=["model_dirs"]`、`reload=ok`，但认证 catalog 仍只有原 2 个模型，没有任何 `model_path`/`source_path` 与外盘候选匹配。故已通过 API 恢复原 `model_dirs` 并再次 reload；随后读回确认外盘根不在配置，catalog 仍为 2。Studio 上保留两份权限 0600 的前置备份：`~/.omlx/settings.json.pre-model-root-20261206T091429` 和 `~/.omlx/settings.json.pre-model-root-retry-20261206T091604`。没有加载模型、发推理请求、修改 TCC 或重启服务。

随后从正在运行的 headless LaunchDaemon stderr 对 reload 事件做过滤，只输出脱敏后的错误分类：6 条外盘路径均为 `PermissionError: [Errno 1] Operation not permitted`，无 `No such file`。因此已证实是后台服务主体访问外置卷遭 macOS 隐私/文件访问策略拒绝，而不是卷没挂载或 POSIX 权限不足；究竟由哪个 TCC 代码身份（oMLX App、其 bundled Python 或 helper）请求，以及 UI 中可授予的精确项仍需现场核实。下一步在 Studio GUI 里为实际请求方授予最小 Removable Volumes 权限（Apple 的 Files and Folders / Removable Volumes 控制），再增加外置模型根并重扫；若系统未给出精确可授权项，不用 Full Disk Access 代替最小授权，也不重启或加载模型。Apple 说明 Removable Volumes 属于 Files and Folders 隐私控制，首次访问由用户授权；见[Apple 支持文档](https://support.apple.com/en-mide/guide/security-pdf/secddd1d86a6/1/web/1)与[NSRemovableVolumesUsageDescription](https://developer.apple.com/documentation/bundleresources/information-property-list/nsremovablevolumesusagedescription?language=objc)。

### 2026-12-06 09:24 CST 全舰队维护证据缺口复盘

在权威 M4 `unit-mac-03` 的 Fleet Ops checkout 运行 `tools/maintenance_check.py --json`，只在本地聚合各验收面状态、不打印节点私密信息：37 条登记资产，`PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory OK、snapshot FRESH。维度计数：`network_performance=37 PENDING`；`backup_restore=35 PENDING, 2 PASS`；`management_access=24 PENDING, 13 BLOCKED`；`service_health=33 PENDING, 4 PASS`；`monitoring=31 PENDING, 6 PASS`；`identity=20 PASS, 17 PENDING`；`updates=2 PASS, 34 PENDING, 1 BLOCKED`。多个 sample=UP 的节点仍有 management_access=BLOCKED，说明可达采样并不等于管理身份/授权已验收。该检查只读，没有改 Fleet Ops 的维护回执或资产清单。

执行边界：当前 MBP `~/Project/fleet-ops` 工作树落后远端 50 commits，且 inventory、服务健康、collector、cycle、SwiftBar、调度与测试等有并行未提交改动。该仓是舰队唯一资产与维护事实源，本轮不能在这份落后且脏的 checkout 上写入维护凭据、改清单或部署。需要 Fleet Ops owner 先整合工作树，或通过权威 M4 原生工作流提交逐机维护回执。下阶段优先补网络性能（尚无任何资产正式验收）、备份恢复（仅 2/37 PASS）和 management_access 的受控逐类准入；保留 `UP` 与验收状态的分离。

### 2026-12-06 09:26 CST M4 全舰队以太网速率复测

从权威 M4 `unit-mac-03` 运行现役只读 `tools/verify_25g_cutover.py`。12 台目标中 5 台达到脚本为该节点登记的目标速率：单位 Studio 01/02 和 NAS 为 2.5GbE；M4 与 UM870 为 1GbE。A/B 主口协商 1GbE、备用口 DOWN；`285h-01/03` 主口 1GbE、备用口 DOWN；`285h-02` 主口仅 100MbE、备用口 DOWN。i9 因 M4 到其 SSH 固定主机密钥校验失败而未读到接口，属于 `UNVERIFIED`，不是 `DOWN`。该只读测量未写配置。

这组读数给出了具体网络性能缺口，但仍不是 Fleet Ops 正式 `network_performance` PASS：没有双向 iperf/代表性传输、切换时间、备用路径管理会话恢复和回切证据。现场优先恢复 285h-02 的千兆以上协商，再为 A/B 与 285H 接通经确认的备用口；i9 的 HostKey 需先由合法资产/主机密钥记录核实，不关闭严格校验。不要把同网段双口直接配置成无保护 bonding，也不要在远程会话中切换默认路由。

### 2026-12-06 09:29 CST i9 别名路径复核

2.5G 脚本直连 i9 LAN IP 时遇到 HostKey 校验失败。用 M4 上已登记且严格校验 HostKey 的 `unit-node-04` 别名重试，并比对远端 `/etc/machine-id` 与权威锚点一致；确认 SSH 别名路径连接的是登记的 compute-i9-01。当前 `enp3s0` 为 1000Mb/s 全双工、链路存在；累计 RX/TX errors/drops 读数为 0。`wlo1` 未连接，默认路由仍走 `192.168.77.1`。因此是在线的千兆单链路节点，低于登记的 2.5GbE 目标；尚无持续窗口的错误计数差分、有效吞吐或备用链路/回切测试。没有更改 SSH 信任、网络配置或接口状态。

### 2026-12-06 09:30 CST PVE 备份副本与故障域复核

从 M4 经 `unit-hv-02` 既有 SSH 路径只读运行 `pvesm status`、`pvesm list` 并读取 storage.cfg 的非凭据字段。`backup-staging` 与 `backup-hdd` 分别配置为 `/mnt/pve/backup-staging` 和其子目录 `/mnt/pve/backup-staging/hdd`，`findmnt` 显示两者都落在 `/dev/mapper/pve-backup--staging` 同一个 ext4 文件系统。两套目录有不同保留策略与近期副本，但不是独立介质/故障域。

远端 `bot-05-pbs` (`backup1`) 报告 active，PVE 可列出 VM 101、VM 102、CT 110 的 2026-12-05 最新 PBS 备份对象；本地 staging/hdd 也能列出 12-05 的近期备份对象。这证明目录/远端存储里有对象，不证明 PBS verify、归档内容完整性或实际恢复成功。本次未触发 verify、备份、prune 或 restore。全舰队正式 maintenance `backup_restore` 读数仍 `PASS=2/PENDING=35`，其中两个 PASS 仅为 vm-code-01 与 vm-browser-01；PVE、PBS 与 NAS 的备份/还原验收仍需单独补齐。下一步先用受控隔离目标验证一个 PVE 备份恢复和服务启动，再把 NAS 真正挂入并建立独立副本前确认数据范围、容量、保留与回滚。

### 2026-12-06 09:32 CST 128G Studio Model 与 Time Machine 状态复核

从权威 M4 `unit-mac-03` 严格 SSH 只读连接 128G Studio `unit-mac-04`：Model APFS 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载；oMLX `127.0.0.1:8000/health` 返回 `healthy`，默认模型为内置 `MiniCPM5-1B-MLX`，catalog `model_count=2`、`loaded_count=0`、当前模型内存 0。没有外盘模型加载或推理证据。1TB TimeMachine APFS 卷 UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF` 已挂载，但 `tmutil destinationinfo` 仍为 `No destinations configured`。

按用户先前“暂时只接盘，稍后再设置”的选择，没有接管 Time Machine 目标或启动首备；也未更改 TCC、oMLX `model_dirs`、服务或模型状态。Model 接入仍需在本机 GUI 授权实际后台访问身份，然后重扫和单模型推理验收；Time Machine 需本机选定目标（如启用加密由用户本机设定）后，才做首备及还原抽查。

### 2026-12-06 09:38 CST 服务登记与自动健康覆盖现读

从权威 M4 `unit-mac-03` 的 Fleet Ops checkout 只读导出 `inventory/hosts.toml`，在 MBP 用 Python 3.13 `tomllib` 解析；登记共 67 个服务端点，64 active、3 planned。只有 3 个 active endpoint 有健康契约：A/B CoreDNS 与 B 的 HTTPS 摘要；其余 61 个 active endpoint 没有 health 字段。M4 checkout 当前为 `6835d1f`、`main...origin/main [ahead 3]`，只有 `docs/RUNBOOK-machine-maintenance.md` 显示未提交；本轮只读，没有改它。

关键中心缺口按权威主机键分布：`control-01` 11/11 active 无 health；A `infra-ops-01` 8/9 无 health；PVE `exec-host-01` 1/1；128G `unit-mac-04` 3/3；i9 `compute-i9-01` 2/2。B `infra-net-01` 的 2 个 active endpoint 均有契约。`unit-mac-03` 与 NAS 没有登记 active endpoint；这不能解释成它们没有运行服务，说明要先盘清组件与登记关系。当前 T0 等级的无健康契约端点至少包含家庭 `control-01` 与 UM870 PVE，需重新看 endpoint 所属 host 的 tier/priority，而不能把“现有 3 条都 PASS”当成全网服务健康。

进一步只读核对 M4 当前 `tools/cycle.sh` 和 `tools/collect.py`：两处均未调用已存在的 `tools/service_health.py`；通用工具文件在位，但尚未接入正式 5 分钟采集。此前 M4 周期只覆盖少量固定 endpoint 的记录仍适用。故下一阶段先不增第二张台账或第二个 scheduler：由 Fleet Ops owner 审阅其并行改动后，以 `inventory/hosts.toml` 为唯一服务声明源，先为 T0 和中枢服务补齐有界、只读、带 TLS/认证边界与 readiness 依赖语义的健康契约；在 Fleet Ops 唯一正式周期中接入通用健康 producer，再验证鲜度、告警、失败保留和恢复回执。随后按 T1、T2 分批覆盖，并逐端点做身份/正反向访问测试。端口开放、进程存在与 HTTP 200 不单独算服务健康。

### 2026-12-06 09:38 CST 账号分组与网络兜底的落地顺序

账号模型按职责分为四类并保持相互独立：人员日常操作（具名、MFA/SSH key、交互 sudo、Tailnet 人员组）、恢复管理员（独立凭据、离线保管、双恢复路径验证）、只读审计（节点/路径最小权限）、服务身份（无交互登录、仅所需文件/命令和端口）。设备 `tag:*` 只代表机器身份，不把人放进设备 tag；共享 `ops/root` 仅作受控 break-glass，确认消费者迁出、恢复入口验收后逐机收权。第一步仅做 SSH key 指纹/账号组/sudo 来源/实际消费者的只读映射；禁止批量删 key、全舰队撤权或将服务账号授予人的 sudo。

网络容错按四层独立验收：①主有线链路与默认路由；②真实接通且来自独立交换/供电或独立 AP/CPE 的第二路径；③跨站 Tailscale/DERP 管理路径；④DNS/TLS/应用入口故障转移。当前接口速率读数和 Tailnet 在线样本不等于物理故障切换。用户不在设备旁时只做读数与候选方案；配置切换仅在保留带外/现场回退的一次一链维护窗内实施，记录失效检测、接管、恢复与回切时间。家庭/单位多 WAN 由路由器分别识别上游并按真实故障域设优先级；主机侧不对同一 LAN 双口盲配 bonding。

### 2026-12-06 09:46 CST 账号分组的现役权限复核

本轮通过已登记 SSH 路径只读采集有效账号与 sudo 输出。四台单位 Mac（`unit-mac-01` 至 `unit-mac-04`）均存在同名人员账号 `xiamingxing` 且属于 `admin` 组；01/02/04 当前列出的免密权限仅是三种精确 `powermetrics` 调用。M4 `unit-mac-03` 另有 ServBay LaunchServices 路径规则与 `/usr/sbin/networksetup` 免密项；这些是命令级授权，不能归并成一般免密 root。过往笔记中的 01/04 `NOPASSWD: ALL` 与现读不一致，应以本次有效权限为当前基线，保留历史记录但不再据此授权。

235H 网络中枢 B（`unit-net-01`）的 `ops` 在 `sudo -n -l` 返回 `sudo: interactive authentication is required`，当前无可用免密 sudo；A（`unit-ops-01`）的 `ops` 有 `(ALL : ALL) ALL` 与 `NOPASSWD: ALL`，这是本轮最宽的活动管理员权限。没有删除或修改它：A 仍承载运维服务，需先从 Fleet Ops 权威服务清单核清执行消费者，验证具名日常账号、独立 root/控制台恢复路径及第二管理链路，再在维护窗内撤掉免密全权并进行正反向验收。i9 仍用 `ops` 作日常账号且在 sudo 组、`xiamingxing` 不存在；root SSH 可经 M4 已登记别名访问，但该别名在 M4 上提示 MBP 专属 identity 路径缺失，需单独修复客户端身份配置，不能放宽 HostKey 校验。

Proxmox 四节点（285h-01、exec-host-01、unit-hv-03、unit-hv-04）均有启用的 `xiamingxing-audit@pve`；该账号在 `fleet-auditors` 组中，逐台 ACL 只授予对应 `/nodes/<本机节点名>` 的 `FleetNodeObserver`，未发现跨节点继承。历史 HTTPS 验收记录为匿名 401、节点状态 200、系统日志 403；本轮只重新核实原生账号/组/ACL，不重复验证密码登录。

人员身份、机器标签和 service identities 保持不同空间：`fleet-auditors` 是人的只读组，Tailscale `tag:*` 只描述设备与服务角色；共享 `ops` 不作为永久的人类身份，也不能在尚有自动化消费者时批量撤权。下一阶段应按“逐服务迁移 → 双 SSH/控制台恢复路径验收 → 撤最宽规则 → 验证服务和告警”的顺序推进。当前账户表只覆盖本轮能读到的 Mac、235H、i9 与 PVE，不代表云端、家用 NAS、Windows 或路由器账户已完成盘点。

### 2026-12-06 09:50 CST 网络链路与 Tailnet 兜底现读

从 MBP 到单位 Linux 节点的直连 SSH 因 HostKey 校验失败而停止；未关闭严格校验。经已登记 M4 `unit-mac-03` 的 SSH 路径并继续严格核对目标主机身份，A/B、四台 PVE 和 i9 均有现役管理 SSH。A `unit-ops-01`、B `unit-net-01` 的第二物理口 `enp170s0` 均 `NO-CARRIER`，Wi‑Fi `wlo1` 均 DOWN；两台默认路由都走主口 `enp171s0 → 192.168.77.1`。四台 PVE 中 285h-01/03/04 的第二口 `nic0` 均 DOWN、主口 `nic1` 有载波；i9 `enp3s0` 在线而 `wlo1` DOWN。`exec-host-01` 同样经 M4 可达，但本次输出未单独核验其物理备用口速度/链路，不推断其具备冗余。

四台 Mac 的 `en1` Wi‑Fi 均未关联任何 AirPort 网络，默认网关仍为 `192.168.77.1`。01/02/03 的 Tailnet daemon 与 CLI 在线；04 的 Tailnet 也在线，地址 `100.106.3.109`，但默认 CLI socket 指向错误位置。实际 daemon 使用 `/var/run/tailscale.brew.sock`，显式 `tailscale --socket=/var/run/tailscale.brew.sock status` 才能读到真实状态。观测器必须从 daemon LaunchDaemon 配置发现 socket，不能把默认 CLI 的连接失败误报为 Tailnet down。此问题只影响状态读取，不代表网络流量未走 Tailscale。

结论：当前可证明的是“主有线链路 + Tailnet 管理面在线”，不是主机级物理链路冗余；如果主网关/互联网故障，Tailnet 也不能凭空提供另一条互联网出口。下一次有线维护窗应先按物理标签接通 A/B 与 285H 的第二口，再逐机做断主口/恢复/回切演练；独立 Wi‑Fi 路径必须先由 owner 指定可信 SSID 与凭据、现场关联并检查它是否使用独立 AP/CPE/上游，不能把同一路由器下的 Wi‑Fi 算第二故障域。i9 个人热点也仅在真实切换成功、DNS 与 Tailnet 重连后才计入容错。另需修复 MBP 到 Linux 别名的 HostKey 锚点/路径，使其与 M4 中继共同成为可验证的双管理路径；不以关闭 HostKey 检查规避故障。本轮未更改链路、路由、Wi‑Fi、Tailnet 或 SSH 信任。

### 2026-12-06 09:51 CST 128G Studio Model 盘运行态复核

MBP 以已登记严格 HostKey SSH 只读连接 `unit-mac-04`。Model 卷仍挂载且身份符合登记（APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，可写）；`com.local.work-agent.studio-omlx-headless` LaunchDaemon active。oMLX `127.0.0.1:8000/health` 返回 `healthy`，但 catalog 摘要仍是 `model_count=2`、`loaded_count=0`、`current_model_memory=0`，默认模型为内置 `MiniCPM5-1B-MLX`。因此物理盘迁移/挂载已完成，外盘模型接入与运行迁移未完成。过去观察到的 TCC `Operation not permitted` 需要本机 GUI 授权实际服务身份；本次 30 分钟系统日志过滤未发现新的同类记录，但这不证明权限已授予，也没有模型加载行为。没有读取 API key、改模型根、触发扫描/加载/推理或重启。

### 2026-12-06 09:58 CST MBP 到单位 Linux 的严格 SSH 直连恢复

根因是 MBP 的 `~/.ssh/config` 没有 235H/PVE/i9 当前 OS 别名与账号/HostKey 锚点；此前 `ssh unit-ops-01` 按默认人名连接且把逻辑别名当 HostKey，导致严格校验拒绝。逐项用已存在的 MBP `known_hosts` 指纹做 `HostKeyAlias`，经一次性严格 SSH 验证后，写入独立权限 0600 配置 `~/.ssh/work-agent-linux-strict.conf`，并将 Include 放在第一个 Host 块之前。备份为 `~/.ssh/config.pre-fleet-linux-strict-20261206`。配置为 A/B 使用 `ops`、PVE/i9 使用 `root`，固定 `id_ed25519`、`IdentitiesOnly yes`、`StrictHostKeyChecking yes`、`UpdateHostKeys no`、`ControlPath none`，目标名使用 Tailnet MagicDNS。

应用后从 MBP 逐台完成 BatchMode 严格 SSH：A `unit-ops-01`、B `unit-net-01`、四台 PVE `unit-hv-01..04`、i9 `unit-node-04` 均返回真实远端 hostname；四台单位 Mac 的既有 SSH 连接也全部复验通过。只修改 MBP SSH 客户端配置；未改服务器账号、authorized_keys、HostKey、Tailnet ACL 或防火墙。恢复了独立于 M4 中继的第二管理端路径，但它仍依赖相同 MBP 和 Tailnet 连接，不能计作独立物理上游；第二链路/Wi‑Fi 与 WAN 故障切换依旧待现场验证。

### 2026-12-06 10:05 CST 单位 NAS 存储面与备用管理入口复核

从 M4 使用已固定的 NAS SSH HostKey、`xiamingxing` 公钥只读登录 `unit-nas-01`。NAS 报告 `/dev/md1` 为 RAID5，4/4 成员在线 (`[UUUU]`)；`/volume1` 为约 11 TB Btrfs，当前约 41 GB 已用。外接 `/dev/sda` 约 12.7 TB、型号 RTL9201，当前以 ext4 挂载到 `/mnt/@usb/sda`，已用约 2.1 MB。该读数证明阵列当前成员在线与外接盘已挂载，不证明 SMART 健康、阵列 scrub/校验完成或备份可还原；同机 USB 盘与 NAS 不构成机箱/供电故障域隔离。

对 NAS LAN `192.168.77.235` 与 Tailnet `100.78.228.91` 的有限 TCP 连通性检查显示：22/443 在两条路径都开放；445/2049 仅 LAN 可连接，Tailnet 地址上 TCP 连接拒绝。NAS SSH 用户 `xiamingxing` 属 `admin` 与 `ughomeusers`；本轮未执行 sudo、读取共享目录/文件、尝试 SMB/NFS 认证或写入测试。因此管理面存在跨 Tailnet 备用入口，但 SMB/NFS 数据面仍限单位 LAN；不能宣称跨站备份路径已通。后续要把 NAS 纳入存储中枢验收，应先盘明现役备份消费者与共享授权，再对登记的 SMB/NFS 端点补只读健康契约、阵列/SMART 读数和隔离恢复演练；不要为打开 Tailnet SMB/NFS 而直接扩大 ACL。

### 2026-12-06 10:06 CST PVE 实际备份目标与 NAS 接线复核

在 `exec-host-01` 上只读查看 `pvesm status`、已筛掉凭据字段的 `/etc/pve/storage.cfg`，并用 `findmnt -T` 核对目录底层。PVE 中 `backup-staging` 是 `/mnt/pve/backup-staging`，`backup-hdd` 是其子目录 `/mnt/pve/backup-staging/hdd`；两者 `findmnt` 都落在同一个 `/dev/mapper/pve-backup--staging` ext4 文件系统，状态/容量读数也相同。`bot-05-pbs` 当前 active，属于另一台主机。当前 PVE storage config 没有 NAS (`unit-nas-01`) 目标，也没有将 NAS 的 `/mnt/@usb/sda` 纳入备份链。因此 NAS RAID5 与 USB 盘虽然在线/挂载，尚未成为已验证的 PVE 备份落点；两条目录名也不能当成两份本地副本。未修改存储、备份任务、保留策略或任何凭据。

### 2026-12-06 10:28 CST Fleet Ops 读数边界复核

从 M4 `unit-mac-03` 刷新维护账：`PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory/snapshot 均 OK/FRESH。现役官方服务健康探针的 A/B CoreDNS UDP/TCP 与 B HTTPS/TLS/readiness 均 PASS；这些是当下服务健康，未验证物理链路、DNS 后端或出口的故障接管。

重新跑 `verify_25g_cutover.py --json` 并检查远端源码，确认 JSON `ok` 仅代表 SSH 读取成功，不能作速率达标判断。A/B 与 285h-01/03 当前 1GbE，285h-02 100MbE；UM870/i9 1GbE。只有 2 台 Studio 与 NAS 达 2.5GbE，M4 达登记的 1GbE。i9 失败是该探针对固定 IP 使用错误 HostKey 语境，canonical `compute-i9` 严格别名先前已成功。探针消费者须区分 `reachable` 与 `speed_target_met`；修复应进入 Fleet Ops 整合后的权威工作树，本仓不维护第二份实现。

### 2026-12-06 11:14 CST DNS 后端与 Model 当前状态复测

MBP 直连 A `100.111.221.105`、B `100.127.82.84` 分别执行 DNS UDP 和 TCP 查询，四次都成功，且 `ops.remote.svc.unit.internal` 均只返回 B `100.127.82.84`。M4 权威 `service_health.py` 同轮显示 A/B DNS 地址、UDP、TCP 均 PASS，B HTTPS/TLS/liveness/readiness 均 PASS；因此当前解析服务有双副本，业务后端仍指向单台 B，没有后端健康联动或应用故障转移证据。维护账维持 `PASS=0 / PENDING=23 / BLOCKED=14`、inventory OK、snapshot FRESH。

04 `unit-mac-04` 本轮严格 SSH 只读复核仍为 `unit-mac-04`；Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载于 `/Volumes/Model`。oMLX `/health` healthy，但只发现 2 个模型、`loaded_count=0`，默认模型仍为 `MiniCPM5-1B-MLX`；`tmutil destinationinfo` 仍为 `No destinations configured`。A 的备用 HTTPS 监听在 LAN `192.168.77.31:9443`；经 M4 用正确 SNI 对 `/healthz` 发起只读请求，跳过证书信任检查后返回 HTTP 200 与 `status=up`。该入口只证明备用 LAN 健康页可响应，不代表业务应用已切换；MBP 的 LAN 探测超时不作健康判据。本轮未改网络、权限、模型配置或 Time Machine 设置。

### 2026-12-06 11:26 CST 正式维护待办与健康采集接线状态

M4 权威 `maintenance_check.py` 完整刷新为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory OK、snapshot FRESH。多数 active 节点身份已 PASS 或采样 UP，但 `management_access`、`network_performance`、`service_health`、`updates`、`backup_restore` 仍有大量 PENDING；BLOCKED 节点中多个执行池成员此刻 sample=UP，故 BLOCKED 主要表示管理验收缺证，不等于机器离线。当前能判的 service_health PASS 只覆盖 A、B、exec-host-01 和 128G Studio 等少量端点。

M4 正式 Fleet Ops checkout 是 `58eb1d1`、`main...origin/main [ahead 4]`，只有 `docs/RUNBOOK-machine-maintenance.md` 存在未提交改动；对其现役 `tools/cycle.sh`、`tools/collect.py`、`tools/schedule_check.py` 检索均无 `service_health`/`service-health` 调用。因此健康契约目前仍是显式单次采样，尚未接入正式周期、告警与鲜度账。本机另一份 Fleet Ops checkout 是 `main...origin/main [behind 51]` 且采集、周期、服务健康、网络/HawkUI、库存、调度文件均有共享未提交改动；不在这棵并行脏树上另做实现。下一步应先由该在途工作 owner 完成其变更核对与整合，再在唯一权威 checkout 中把健康 producer 接入现有周期并验 freshness/alert/recovery receipt，避免服务目录、调度器或告警面分叉。本轮未改 Fleet Ops 代码或设备。

随后只读复核 M4 `schedule_check.py` 为 5 条声明一致；`launchctl print gui/<uid>/com.fleetops.cycle` 显示 job 已加载、每 300 秒运行、`runs=475`、最近 `last exit code=0`。`~/Library/Logs/fleet-ops/cycle.log` 的最新周期于 11:23 CST 完成主机采集、`fleet-collect` heartbeat 和 2 个 DERP TLS 检查；cycle 中没有服务健康步骤。故 task/scheduler 中枢现役且持续执行，当前短板是服务健康尚未进入该正式周期和持续告警账，而不是缺少第二个 scheduler。

### 2026-12-06 11:35 CST 当前观察端到单位管理面的连接丢失

11:32 CST 从 MBP 首次读取 M4 `unit-mac-03` 成功，远端 Fleet Ops 为 `58eb1d1`、ahead 4、唯一脏文件是维护 runbook；正式维护账 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、inventory OK、snapshot FRESH；`schedule_check.py` 有 5 项且无 finding。随后同一 SSH 别名到 M4 连续超时；交叉尝试单位 B `unit-net-01`、A `unit-ops-01`、04 `unit-mac-04` 与 NAS `unit-nas-01` 的 SSH 也超时。

MBP 本地 Tailscale 为 `BackendState=Running`。本地 `tailscale status --json` 将上述五台 peer 标为 `Online=true`，但各自 `LastSeen` 都是零时间；逐台 `tailscale ping --timeout=4s` 全部超时。`tailscale netcheck` 同时报告 UDP、IPv4、IPv6 可用，北京 DERP 22ms。综合只能判定**当前 MBP 到单位节点的端到端管理路径失败、根因未知**；本地 peer 在线位是缓存/控制面状态，不能盖过实时 ping/SSH 失败，也不能据此将单位机器记为离线。此观察与“Tailnet 管理本身就是独立物理备用链路”的假设相冲突：DERP 可达与本地控制面 Running 都不保证到目标 peer 的数据面可通。

对兜底策略的直接增补：管理可达性必须分别保留并采集控制面状态、DERP 可达、逐目标隧道探测、SSH/TLS 应用连接四层；任一层不可判时，不折算成 peer 在线/离线。跨站管理验收除 Tailnet 外，还需有可独立验证的第二管理端或现场带外路径；当前 MBP Tailnet 到多台单位设备的同时超时说明，多个 Tailnet 地址不等于多条故障域独立路径。待同一观察端管理路径恢复后，先复验单台目标并对照 M4/另一网络观察端，再继续任何远端配置。此轮无主机或策略写入。

### 2026-12-06 11:38 CST 多目标管理超时后恢复与中枢复验

本机 MBP 当前重新可达单位节点。`tailscale ping` 到 M4 `unit-mac-03` 与 B `unit-net-01` 均返回成功，路径显示为对端 UDP endpoint（约 43ms）；严格 SSH 到 M4 与 04 成功。A/B 的 `work-agent-dns-pilot.service`、A 的 standby HTTPS unit、B 的 Nginx 均为 active。M4 正式 `service_health.py` 必须指定现役信任目录 `~/.local/state/fleet-ops/service-health-trust`；按该现役入口重新采样，3 个 active endpoint 全 PASS：A/B CoreDNS 地址/UDP/TCP，B HTTPS/TLS expiry。`maintenance_check.py --summary` 仍为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory/snapshot OK/FRESH；`schedule_check.py` 五条声明无 finding。

04 `unit-mac-04` 仍处于 loginwindow（`/dev/console` owner 为 root）；Model UUID 对应卷仍挂载在 `/Volumes/Model`；oMLX health healthy，但只发现 2 个内置模型且 `loaded_count=0`。这只验证当前节点和服务读数；未验证外盘模型访问/推理、Time Machine 配置、DNS 后端切换或断线期间的服务自愈。

因此 11:35 左右记录的多目标连接超时已在数分钟内消失，但没有观察到执行了任何恢复动作，也没有另一网络观察端或事件日志能定根因。将此记作“短暂管理路径中断后恢复、根因与恢复机制未知”，不可升级为 Tailscale/DERP 自动故障恢复 PASS。后续应在正式观测中把 `tailscale ping` 与管理端口探测配对，记录失败首次出现/恢复时间及当时的本地出口/DERP；若复发，从 M6 或单位 LAN 独立观察端同时取样，区分 MBP 本地路径、单位出口和目标节点。全程只读，未修改配置。

### 2026-12-06 11:41 CST 账号、存储与中断归因复核

严格 SSH 复核 A/B 的中枢账号：A `unit-ops-01` 的 `ops` UID 1000 属 `sudo` 组，`sudo -l -U ops` 仍为全 sudo 且 `NOPASSWD: ALL`；B `unit-net-01` 同为 `ops` UID 1000、属 `sudo` 组，但免密 sudo 不可用、需交互认证。两台权限仍明显不对称，未改账号或 sudoers。因 A 服务与自动化执行消费者尚未完成迁移、break-glass 双路径未验收，继续禁止批量撤权；Tailnet 人员组也不能由机器账号推导。

经 PVE `unit-hv-02` 只读 `pvesm status --content backup`：`backup-staging` 与 `backup-hdd` 的容量/使用量完全相同（约 411.7M KiB 总量、11.27% 使用），延续此前 `findmnt` 证明它们是同一文件系统、不是两份独立副本；`bot-05-pbs` 另为 active 存储项。通过 M4 已登记的 NAS SSH 路径读取 `/proc/mdstat` 与容量：`md1` RAID5 仍为 `[4/4][UUUU]`，`/volume1` 约 11T，外接 USB `/mnt/@usb/sda` 约 13T 且已挂载。这里只证在线与容量，不证明阵列 scrub、SMART、备份作业成功或可还原；本轮未写数据、触发 verify 或 restore。

本机 MBP unified log 最近 20 分钟未返回可归因到 Tailscale 的记录。管理路径从超时恢复后，`tailscale ping` 到 M4/B 显示对端 UDP endpoint 可达，但日志面没有解释为何先前五个单位 peer 同时无响应。维护账仍 `0/23/14`；服务登记实际 67 endpoints（64 active、3 planned）但仅 3 条带 health 契约，现役 cycle/collect 无通用 `service_health` 引用；手工 3/3 PASS 仍不是持续覆盖。

### 2026-12-06 12:01 CST Tailnet 观察器第二个自然周期验收

同一 A `work-agent-tailnet-observer.timer` 于 12:00:03 CST 自然触发，service 12:00:09 以 exit 0 结束，journal 为 `TAILNET_OBSERVATION ok`；timer 继续 active，下一次为 12:15 CST。新 `latest.json` 读回 `status=ok`，`checked_at=2026-12-06T04:00:09Z`、`fresh_until=04:30:09Z`、mode 0600。连续两次自然触发成功，证明观察器不是仅手动运行或陈旧快照。

12:00 样本摘要：28 devices（28 authorized、26 connected）、25 grants、0 ACL entries、1 split-DNS route、0 Tailscale Services。官方策略摘要中 App Connector `definitions=0`、domain patterns/routes/connector selectors 均为 0。故目前 Tailnet 具备设备/策略/DNS 的受限只读观测，但 Tailscale Services 与 App Connectors 尚未配置；API 观察成功也未证明告警投递。本轮未更改策略或设备。

### 2026-12-06 11:56 CST A Tailnet 观察器现役状态与观察面读数

从 MBP 经严格 SSH `unit-mac-03 → unit-ops-01` 只读复核现役服务。`work-agent-tailnet-observer.timer` enabled/active，11:45:03 CST 自然触发 service，11:45:08 以 `ExecMainStatus=0` 退出，journal 记录 `TAILNET_OBSERVATION ok`；下次排程为 12:00 CST。观察器运行在 systemd `DynamicUser`，`NoNewPrivileges=yes`、`ProtectSystem=strict`、`ProtectHome=yes`、私有临时目录；OAuth 通过 `LoadCredentialEncrypted` 装载，不读取凭据内容。其状态目录实际位于 `/var/lib/private/work-agent-tailnet-observer`，目录 0700、`latest.json` 与 `last-good.json` 均为 0600。

latest snapshot 的状态为 `ok`，`checked_at=2026-12-06T03:45:08Z`，`fresh_until=04:15:08Z`；摘要计数为 devices 28（authorized 28、connected 26）、grants 25、split-DNS routes 1、Tailscale Services 0。该观察器已有真实、周期性只读采集和加密凭据，证明了 API 数据面的基础监控，不证明 Tailnet 的 Services/Apps 已配置，也不证明其自身告警已送达。12:00 的下一轮尚未发生，因此持续触发需要再等一个周期验收。

同一时段从 M4 正式 Fleet Ops 复核：maintenance `PASS=0/PENDING=23/BLOCKED=14/INVALID=0`，schedule 5 条无 finding；手动 `service_health.py` 3/3 PASS（A/B CoreDNS 地址/UDP/TCP，B HTTPS/TLS/readiness）。这些探针仍不在 `tools/cycle.sh` / `tools/collect.py` 的正式周期内。观察器健康与中枢业务服务健康是两条独立链，不能相互替代。

### 2026-12-06 11:51 CST 其余可达 VPS 的 Tailnet 与入口只读核验

继续只读查询 `hk-vm`、`bj-aly`、`aly`、`bd-bj`、`bwg3`。`hk-vm` 安装且启用 `tailscaled`，接口 `tailscale0` 存在，但 daemon 明确 `NeedsLogin` 且无 Tailscale IP；其余四台本轮未显示可用 tailscale 命令/接口。当前登录路径仍是公网 SSH key；这不是 Tailnet 管理已经成功。

`aly` firewalld public zone 对 eth0 开 SSH、Cockpit、443、8444；`bwg3` 开 SSH、80、443；二者都有 IPv4/IPv6 SSH listener，root SSH 使用公钥且密码认证关闭。`bj-aly` 与 `bd-bj` 的 sshd 也是 root key-only；本轮未读到其活动防火墙状态。无一台实施配置变化。`bwg2` 的 SSH 代理端口异常与 `tencent-light-01` 别名解析失败仍是观察路径限制，不能据此标记为主机离线。

当前云端管理状态可分成：tencent-sv、tencent-sh 无 Tailnet；hk-vm daemon 有但未认证；bj-aly、aly、bd-bj、bwg3 没有本轮证据证明 Tailnet 已运行；bwg2 与 tencent-light-01 不可通过现有别名读数。后续按每台机器分别完成身份/服务 owner 盘点、Tailnet admission 与设备身份复核、控制台救援验证、严格 HostKey 下的第二会话验收，之后才允许计划限缩公网入口。`aly`/`bwg3` 还要先明确被公网服务消费者使用的端口，不能因 SSH 要加固而影响应用面。

### 2026-12-06 11:49 CST 云端管理链路回退核验

为推进网络中枢的全域兜底，先从本机严格 SSH 只读核查两台可达 VPS，没有改服务或防火墙。

- `tencent-sv`（远端 `VM-0-3-rockylinux`）`eth0` 地址为云内网 `10.4.0.3/22`，默认路由经 `10.4.0.1`；未找到 `tailscale` 命令或 Tailnet 接口。firewalld 的 `public` zone 绑定 `eth0`，对所有来源开放 SSH 与 `8443/tcp`，另有 2 条来源拒绝规则。sshd 当前 `PermitRootLogin yes`、公钥认证启用、密码与 keyboard-interactive 认证关闭。
- `tencent-sh`（远端 `VM-0-11-rockylinux`）`eth0` 在线；未找到 Tailscale。sshd 监听 IPv4/IPv6 的 22 端口，root key 登录开启，密码和 keyboard-interactive 认证关闭。本轮没能读取其防火墙/控制台救援配置，不推断没有防火墙。

两机现有 root key SSH 是唯一已验证的远程管理入口，未证明有 Tailnet、云厂商控制台救援或独立跳板回退。不可直接禁用公网 SSH、改 source allowlist 或变更 SSH 用户。可执行顺序：①从权威 `fleet-ops/inventory/hosts.toml` 查清 Tailnet 状态和角色；②确认云控制台/救援模式入口可登录并记录恢复步骤；③安装/加入 Tailnet，核对设备身份、HostKey 和 root-key 管理连接；④部署带自动恢复计时器的 firewall change，先限制为 Tailnet/经确认的固定管理来源；⑤用第二会话验证新旧路径、服务 8443、IPv6 行为与回滚；⑥结束计时器并更新权威 inventory、维护回执。任一步缺少确证即保持现状。

此项属于云端公网管理面与全局兜底，不因单位网的 Tailscale 核心策略自动覆盖；公网服务端口要逐项按服务 owner、实际消费者与来源需求核验。没有配置变更，也没有把有限的两台 VPS 读数外推到其他云节点。

### 2026-12-06 12:08 CST MBP NAS SSH 别名恢复与 128G Model 状态复核

定位到 MBP `~/.ssh/config` 的 Fleet Ops 生成配置 `Include` 位于前置 `Host unit-mac-04` 段之后，OpenSSH 因此以 parse-only 方式读取生成段，`unit-nas-01` 实际退回默认 hostname。已先备份原配置为 `~/.ssh/config.pre-fleet-include-20261206T120709`，把生成段 Include 移至第一个 Host 段之前，并在其前为 NAS 加入精确别名的严格 HostKey 覆盖：已验证 Tailnet IP `100.78.228.91` 作为 HostKeyAlias、`StrictHostKeyChecking yes`、`UpdateHostKeys no`、无连接复用。`ssh -G unit-nas-01` 显示最终 `hostname=100.78.228.91`、严格校验生效；BatchMode SSH 成功返回真实 hostname `DH4300PLUS-F517`。未改变 NAS 或 Fleet Ops 文件。

同轮只读复核 128G Studio：Model APFS 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载；现役 `com.local.work-agent.studio-omlx-headless` LaunchDaemon running，oMLX `/health` healthy，但默认仍是内置 `MiniCPM5-1B-MLX`，模型数 2、已加载 0、当前模型内存 0。由此只能确认盘已连接与服务存活，不能宣称 Model 盘已接入推理。未触发扫描/加载、未改 TCC 或模型根。

### 2026-12-06 12:10 CST 235H 网络中枢实时备用链路读数

经 MBP 对 A `unit-ops-01` 和 B `unit-net-01` 使用严格 SSH 只读采集链路状态。两台 `enp171s0` 均 UP/LOWER_UP，分别持有 `192.168.77.31/24` 和 `192.168.77.237/24`，默认 IPv4 路由均经 `192.168.77.1`；B 也有 IPv6 默认路由经同一主口。第二口 `enp170s0` 两台均为 DOWN/NO-CARRIER，Wi‑Fi `wlo1` 两台均 DOWN；A/B 的 Tailscale `tailscale0` 地址仍分别为 `100.111.221.105` 与 `100.127.82.84`。所以 Tailnet 只证明当前管理隧道可用，无法替代独立上游：当前两个网络中枢都没有已接线的主机侧物理备用路径，路由器/主WAN故障时不能承诺自动恢复。下一步需现场确认第二口接到哪个交换机/上游、独立供电与网段后，逐机建立独立路由/策略并实测主路断开、管理恢复、回切；不启用盲目 bonding。A 上的 observer timer 同时复核为 `Persistent=yes`、service `Restart=on-failure`、`DynamicUser=yes`、`NoNewPrivileges=yes`、`ProtectSystem=strict`；但 timer 与被观察网络共处同一 A 主机，且外部告警送达尚未验证，A 整机/供电故障仍需要独立站点观察者。本轮未改接口/路由。

### 2026-12-06 14:08 CST A/B 物理链路与 Tailnet 依赖复核

再从 MBP 对 A `unit-ops-01` 与 B `unit-net-01` 只读核对接口与默认路由：A 的 `enp171s0` 为 `192.168.77.31/24`、默认路由走 `192.168.77.1`；B 的 `enp171s0` 为 `192.168.77.237/24`、默认路由也走 `192.168.77.1`。两台的 `enp170s0` 和 Wi‑Fi `wlo1` 都为 DOWN。A、B 的 Tailscale 均在线，A 另有 WireGuard overlay，但这些隧道仍依赖同一现场有线出口；不能视为独立 WAN 或主路由故障接管。该结果与 12:10 的读数一致。没有切换路由或接口。后续必须现场确认第二接口接线、上游、交换机/VLAN、供电是否独立，再设计单节点、可回滚的故障切换演练。

### 2026-12-06 12:15 CST Tailnet 观察器第三个自然周期

从 MBP 经严格 SSH 读取 A `unit-ops-01` 的 systemd timer/service 与 journal。`work-agent-tailnet-observer.timer` 于 12:15:01 CST 自然触发，service journal 为 `TAILNET_OBSERVATION ok`，`Result=success`、`ExecMainStatus=0`，timer 保持 active，下一轮排程 12:30 CST。三次连续自然运行（11:45、12:00、12:15）证明 A 的只读 Tailnet API 观察周期持续执行；本次输出没有泄露 API 凭据，也未手动触发服务。仍未证明外部告警送达、A 主机故障时的独立观测、或 Tailnet Services/App Connector 已配置。

同一轮再从独立 M4 `unit-mac-03` 读取现役 Fleet Ops 产物：`state.json` 的采集时间为 12:15:12 CST，collector=`unit-mac-03`、A `infra-ops-01` 状态为 `up`。`alerts.json` 中 A reach 有 3 次历史严重告警（最后记录 2026-12-04 15:01 CST），历史 `delivery_status=delivered`，渠道摘要为 `log`、`swiftbar`、`push-ok`。这是 M4 曾独立观察并送达 A 可达性告警的证据，不是本轮告警投递测试；此周期依赖 M4 的 LaunchAgent/用户会话及单位网络，也不构成异地/独立 WAN 兜底。

### 2026-12-06 12:19 CST M4 发起的网络中心端点复验

从 M4 `unit-mac-03` 使用其 Fleet Ops checkout 与现役信任目录手动运行只读 `tools/service_health.py`。采集时间 12:19:04 CST，A/B CoreDNS 的地址、UDP、TCP 共 6 项均 PASS；B 网络入口地址、严格 HTTPS、TLS 有效期与 gateway liveness/readiness 均 PASS。此次是权威 M4 发起的原生端点读数，不是模拟探针。其现役 `tools/cycle.sh`/`collect.py` 尚未调用通用 `service_health.py`，本结果只输出到终端，没有进入持续产物、鲜度告警或正式维护回执；因此服务状态当前通过，但健康中枢周期接线仍未完成。未写配置或输出文件。

### 2026-12-06 12:20 CST PVE 与 i9 主机物理备用网卡现读

MBP 通过各自严格 SSH 别名只读检查 285h-01/02/03/04 与 i9 `unit-node-04` 的 `ip -brief link/address` 和默认路由。285h-01、03、04 的 `nic1`/`vmbr0` 为主路径，默认路由均走 `192.168.77.1`；`nic0` 三台均 DOWN。285h-02（`exec-host-01`）只看到一张物理接口 `nic0` 承载 `vmbr0` 默认路由；`vmbr1` 是 `10.77.0.1/24` 虚拟桥，不能当第二物理上联。i9 `enp3s0` 承载 IPv4/IPv6 默认路由，`wlo1` DOWN。五台 Tailnet 接口均有地址，但仍依赖现场主网络出站。此样本证明这些核心节点当前没有已接通的主机侧第二有线/Wi‑Fi 上联；不代表交换机端口本身损坏，也未实测链路速率/掉线切换。后续需先查实物空口、网卡能力、交换机/VLAN 与独立上游，再安排现场接线与逐机故障演练。同期 `ethtool` 只读速率：A、B、285h-01、exec-host-01、unit-hv-03、i9 当前 1Gb/s 全双工；unit-hv-04 主口只有 100Mb/s 全双工，应优先现场检查线缆/交换机协商与端口配置。速率读数不是备用链路或故障切换证据。本轮未写接口配置、未切路由。

### 2026-12-06 12:33 CST NAS 外接 USB 盘角色待核

从 M4 经已固定 HostKey 的 NAS SSH 路径只读复查：NAS 型号 DH4300 Plus，`/volume1` Btrfs 约 10.9 TiB，RAID5 四成员 `[UUUU]`；另有 `/dev/sda`、约 12.7 TiB 的 USB/ext4 卷，以读写方式挂载在 `/mnt/@usb/sda`，已用约 2.1 MiB。USB 设备型号读数为 RTL9201（桥接器标识），未取得可信物理盘序列号、SMART 结果或介质健康证据。Fleet Ops 的 NAS inventory 只声明 NAS 与 `/volume1/backups/{pve-vzdump,fleet-state,models-archive}` 目录就绪，没有登记 USB 卷身份/角色；此前同日读取到这三个备份目录均为空、同步服务近期无成功回执。因此不能推断 USB 盘就是已配置备份目标，也不能把 RAID/USB 的在线状态说成备份或可恢复。没有写入、格式化、SMART 长测、启动同步或修改挂载。后续先由资产所有者确认这块 USB 盘用途及盘体型号/序列，再将其 UUID、故障域、写方与读方、保留策略、加密和恢复演练登记到 Fleet Ops 单一卷台账；在此之前禁止向其导入备份作业。
### 2026-12-06 13:27 CST 网络中枢健康与运维总账复核

从权威观察端 `unit-mac-03` 运行 Fleet Ops 现役 `tools/service_health.py --trust-dir ~/.local/state/fleet-ops/service-health-trust`，只输出到终端。A/B CoreDNS 地址解析、UDP、TCP 均 PASS；B HTTPS 地址、受信 TLS/证书有效期、liveness、readiness 均 PASS。随后运行 `maintenance_check.py --summary` 得到 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`，inventory `OK`、snapshot `FRESH`。这证明本时点三个登记网络服务健康，但维护验收仍无 PASS；service_health 仍未接入正式周期，故当前读数不等于持续监控、物理链路冗余或 DNS/入口故障自动接管。本轮无远端配置变化、无状态文件写入。

### 2026-12-06 13:31 CST 网络健康周期接线接口复核

为推进手动网络健康读数进入正式运维闭环，只读核对 M4 当前 Fleet Ops `tools/cycle.sh`、`tools/service_health.py`、`tools/collect.py`、`hawkui/service_health.py`。`cycle.sh` 已有唯一 5 分钟 hub 周期和 `$FLEET_OPS_STATE`，M4 使用系统 Python 3.13 调用现役 collector；`service_health.py` 已支持 `--output` 原子写 JSON；`collect.py` 已有受限来源、样本新鲜度及两次确认/resolve 的告警模式，可作为实现参照；HawkUI 已有 `service_health` 投影。当前正式周期未运行 service_health，也没有把其结果写入 state 或 HawkUI，因此仍是“探针活着、产品化观测未接通”。M4 checkout `main...origin/main [ahead 4]` 且 `docs/RUNBOOK-machine-maintenance.md` 未提交；本轮未在该 checkout 写代码。实现应在隔离工作树完成，复用现有唯一周期/collector/state/UI，不另造调度器；候选至少覆盖 capsule 身份与新鲜度、缺样/错误输出状态、连续失败与恢复告警、HawkUI 真机显示，然后再考虑部署。当前没有用户现场操作阻断，待办已加入 `tasks/USER-ACTIONS.md`。

### 2026-12-06 13:40 CST 周期接线边界与运维控制凭据处置

进一步核对发现 HawkUI `/api/service-health` 从独立 HTTPS 摘要源取数并做投影，而 Fleet Ops 5 分钟 cycle 中的 collector 会原子重写 `state.json`。在没有确定单一写方、数据合并契约及连续告警/恢复归属前，不能把 service-health 结果直接追加到主快照或复制第二套 API。本轮未改 Fleet Ops 源码、生产调度或状态文件；隔离 worktree 仅供后续审查，不能视为已部署补丁。另一次只读配置检查的命令输出包含了 HawkUI 现役控制令牌；值没有复制到文档或 TODO，已将本机令牌轮换与旧令牌失效验证登记为待办。轮换完成前将该控制凭据按待处置看待。

### 2026-12-06 13:38 CST 服务健康快照真实读取路径与当前验收

在 M4 `unit-mac-03` 上再次只读运行权威 `tools/service_health.py --trust-dir ~/.local/state/fleet-ops/service-health-trust --emit-lifecycle`，13:38:19 CST 的三个登记端点均 PASS：A/B DNS 的 address、UDP、TCP，以及 B HTTPS、TLS、liveness、readiness。紧接 `maintenance_check.py --summary` 仍是 `PASS=0/PENDING=23/BLOCKED=14/INVALID=0`、inventory OK、snapshot FRESH；该单点健康不能替代全舰队维护验收。

为找出健康快照消费者，沿只读 SSH 到 A `unit-ops-01` 检查 `/usr/local/libexec/work-agent/fleet-ops-health.py`：`/ops/summary` 的 `service_health` 投影读取 `/home/ops/.local/state/work-agent-service-monitor/snapshot.json`，schema 要求 observer=`mini-home-01`、最长新鲜窗口 660 秒，HawkUI 从此摘要读取该字段。A 上实物文件存在，owner=`ops`、mode `0600`、mtime 13:34:42、大小 1017 字节；周期采样时文件在有效窗口。尚未找到这个文件的生产者/传输方及其调度声明，不能把 M4 的手动 13:38 结果说成已经进入 HawkUI 或生产持续告警。下一步应追唯一写方，按现有 schema 和投影接入，而不是直接竞争写 `state.json` 或部署第二套 scheduler。本轮只读，无生产配置/快照写入。
# 2026-12-06 13:43 CST 健康发布链补充核验

追加追查后修正本节早先“尚未找到生产者”的判断：M6 `mini-home-01` 已装载 `com.fleetops.service-health-pilot` LaunchAgent，300 秒周期运行 `collect-and-publish.sh`；脚本生成本地 `snapshot.json` 后，调用 `publish_transport.py` 将健康与监听结果发布到 A。M6 的本地 observer 日志此前多轮记录 `PUBLISHED`，说明原路径曾成功运行。当前 M6 本地样本仍更新，但 A 快照末次更新时间约 13:34，最新健康和监听发送均失败并归类为 `m4-office-relay:AUTHENTICATION_OR_SSH`，HawkUI 数据可能已陈旧。

从 M6 只读检查 transport 的固定 A/M4 主机地址、受限发布动作及严格 HostKey 参数；公钥认证探针分别确认 A 与 M4 接受了预期 SSH 身份，且 pinned 与当前扫描到的主机公钥指纹一致。测试命令 `true` 只用于验证 SSH 身份，受限远端命令按预期拒绝该任意命令；这不能证明实际 publish 动作成功。transport 把所有 SSH 255 归并成 `AUTHENTICATION_OR_SSH`，因此现阶段只能把根因定位为“受限发布动作或代理执行失败、具体阶段未判明”，不能说是 key 或 HostKey 错误。下一步须只读审查 A 接收端与 M4 relay 的允许命令/回执契约，再用真实新鲜采样按原路径验收；不得放宽 HostKey、改成 unrestricted SSH、另建周期或并行快照。本轮未修改远端配置或状态。

随后从 M6 原生 `observer.log` 读到后续周期健康与监听都恢复为 `PUBLISHED route=tailnet`；A 两份快照 mtime 为 13:44:50/13:44:52 CST，13:49 复测健康样本年龄约 289 秒，小于 660 秒陈旧阈值。故障属于已自恢复的短时发布中断，目前服务新鲜；尚未通过 HawkUI 的 `stale` 字段确认当时的 UI 表现，根因也未确定。本记录不构成 ACL/SSH 权限变更理由。后续观察多个自然周期并核对 UI freshness，不对现有生产发布链做重复修复。

### 2026-12-06 13:52 CST 128G Studio headless、Model 与 Time Machine 现状

从 MBP 使用现存 `known_hosts` 中 `192.168.77.204` 的固定 HostKey，以 strict checking 连接当前 Tailnet peer `unit-mac-04` (`100.106.3.109`)；身份匹配，SSH 成功。旧 SSH stanza 仍指向 `100.73.85.45` 并超时，说明该端点漂移在 M6 侧也存在；本轮未改 generated config，也未新信任未知主机密钥。Studio uptime 约 14 小时，`/dev/console` owner=`root` 且 `who` 无交互用户；Tailscale `system` LaunchDaemon active，oMLX server 与模型相关 gateway/resident/autostart 进程存在。`fdesetup status` 为 Off。此时设备无需 Aqua 登录即可 SSH 管理，证明本次启动后的 headless 路径可用；不代表其余单位 Mac 已通过同样验收。

存储方面，`/Volumes/Model` 当前为 2.0 TB PCI-Express APFS SSD，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，已挂载；oMLX 相关进程正在运行。`/Volumes/TimeMachine` 为 1.0 TB USB APFS 机械盘，UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`，已挂载，但 `tmutil destinationinfo` 返回 `No destinations configured`。Model 盘目前就位且相关服务活跃，但尚无真实推理回执；Time Machine 盘仍未设为目的地或完成备份。本轮均为只读核验，未设置/抹盘/写入备份。

13:54 CST 再次只读检查 M6 observer 日志，最近三组健康/监听发布均为 `PUBLISHED route=tailnet`；A 健康快照 mtime 更新到 13:49:54，样本年龄约 276 秒。该链路已连续多个自然周期恢复，原短暂 relay 报错可观察为历史异常；没有证据表明需要调整权限或 SSH 信任。
### 2026-12-06 13:57 CST 快照链与 X99 准入复核

从 M6 只读查看 service-health observer 原生日志，最近四组健康/监听均为 `PUBLISHED route=tailnet`；A `unit-ops-01` 上 `/home/ops/.local/state/work-agent-service-monitor/snapshot.json` 的 mtime 距本次读取约 180 秒。该快照 schema 没有顶层 `stale` 字段，因此这只证明采集/传输持续运行且文件较新，不替代 HawkUI 消费端显示验收或各服务自身的维护检查。

本 MBP 的 SSH alias `unit-node-03` 当前不能解析。经 B `unit-net-01` 发起有界只读 TCP 探测，X99 `192.168.77.239` 的 22 与 8006 均开放；对匿名 `/api2/json/version` 的请求没有取得可解析 JSON，故 API 身份/授权仍未验证。端口开放不能证明 SSH 登录或 PVE 审计访问已批准。本轮未尝试密钥读取、密码登录或权限修改。按既有 HostKey 和专用身份准入流程验证前，不将 X99 从 `proposed` 提升为 active，也不复用其他 PVE 的 token。

13:58 CST 从 M4 `unit-mac-03` 再运行 Fleet Ops 原生 `maintenance_check.py --summary`，结果 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory `OK`、snapshot `FRESH`。该数字是当前维护账摘要，不代表各项均已完成，也不改变既有阻塞项的 adjudication。

### 2026-12-06 14:02 CST X99 HTTPS 与 Tailnet 现读

从 MBP 经 B `unit-net-01` 只读复测 X99 `192.168.77.239`：TCP/22 与 8006 开放；`/api2/json/version` 返回匿名 HTTP 401，符合认证保护，但 TLS 验证结果为 20（证书链不受当前客户端信任）。该 `curl -k` 仅取匿名状态码，不能证明 PVE TLS 身份安全。B 的 `tailscale status --json` peer 集合未找到 HostName `unit-node-03` 或该 LAN IP；这只能说明该 peer 当前未出现在 B 的 peer 表，不能单独判定设备未审批还是 daemon 未运行。MBP 的 SSH alias 仍无法解析。本轮没有登录、读取密钥、绕过证书校验做授权 API 调用或改变设备状态。下一步应先以 pinned SSH HostKey 确认目标，再由已验证运维身份核对证书与 Tailnet 状态；保持 `proposed`，不把 401/开放端口误记为已纳管。

### 2026-12-06 14:06 CST X99 身份监测信任锚校正

进一步核对 A `unit-ops-01` 上现役 `/usr/local/libexec/work-agent/x99-pve-endpoint/observe.py`：探针绑定 A 的单位 LAN 接口与源地址，使用随探针部署的 `pve-ca.pem` 验证 TLS，并单独比对服务器证书 SHA-256 固定指纹；仅当身份验证通过且 `/api2/json/nodes/unit-node-03/status` 匿名返回 401 时才发布 `reason=VERIFIED`。A 上 `work-agent-x99-pve-endpoint.timer` 当前 active，最近一次 14:02:29 运行退出码 0；从 root-owned latest receipt 只读输出 allowlisted 字段，读取时 `reason=VERIFIED, http_status=401, age≈210s`。因此 14:02 从 B 用通用系统 CA 得到 `verify=20`，只说明 B 没有该私有信任锚，不代表证书身份未验证，更不应触发无依据的重签证书。此处信任范围目前是 A 探针持有的专用 CA+固定指纹；并未验证 MBP/B 的系统信任或 X99 Tailnet 成员资格。B peer 列表仍未观察到 X99，MBP SSH alias 仍不解析。修正 TODO：保留管理路径/Tailnet/账号准入缺口，不再把证书列为未验证。没有读取 CA 私钥、PVE token、root 凭据，也未修改生产配置。

### 2026-12-06 14:10 CST 128G Studio Model 卷与实际推理配置复核

从 MBP 使用显式 Tailnet 地址、固定 LAN HostKeyAlias、`StrictHostKeyChecking=yes` 和 `BatchMode=yes` 严格 SSH 到 `unit-mac-04`，只读检查卷身份、系统 LaunchDaemon、oMLX 非凭据配置字段与本机健康端点。外置 PCIe APFS `/Volumes/Model` 仍挂载，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`；`com.local.work-agent.studio-omlx-headless` running。oMLX `/health` 返回 healthy，但 `model_dir` 与 `model_dirs` 仍指向内置 `/Users/xiamingxing/.local/share/work-agent/models`，只发现 2 个模型、`loaded_count=0`、当前模型内存为 0；本次 `/health/readiness` 返回 404，表示该端点路径不受此服务支持，不能当成 readiness 成功或失败。结论：Model 盘物理迁移、挂载和 oMLX 服务运行已确认；模型根切换、外盘模型发现、真实推理与冷启动接续尚未验收。未读取 API key、未扫描模型内容、未修改配置、未加载模型或发起推理。后续先盘点目录/消费者与可回滚副本，再在维护窗口授权后影子发现、哈希对账、小模型试推理及重启验收。

### 2026-12-06 14:14 CST Model 盘消费者与开机恢复声明复核

经 MBP 严格 HostKey SSH 对 `unit-mac-04` 做只读盘点：`/Volumes/Model/models` 约 272G，包含多个模型目录；`/Volumes/Model/omlx` 约 19G。两条 `mlx_lm.server` 进程分别从外盘 `LMStudio` 路径提供模型，LiteLLM 进程从外盘 `omlx/gateway` 运行；8082/8083 `/v1/models` 和 4000 `/health/readiness` 均返回 200。这证明部分模型服务实际依赖外盘，不等于已发起推理请求。原生 `oMLX` headless LaunchDaemon 仍由 `run-local-omlx.py` 校验内置模型根，health 显示 2 个内置模型、0 loaded；因此 native oMLX 与外盘 LMStudio/MLX 服务是不同链路，不能混称为同一个“Model 已迁移”。

另只读解析 LaunchDaemon plist 与启动脚本：Model UUID 专属挂载任务 `RunAtLoad=true` 且每 60 秒触发；外盘 gateway/resident/autostart 三个 job 声明 `RunAtLoad=true`、失败重启及监视 `/Volumes/Model/omlx/conf/models.json`，脚本在卷不可见时会成功退出。配置显示有恢复意图，但尚无断电冷启动下卷挂载、TCC 可读、所有消费者恢复顺序的现场验收；WatchPaths 也不等于完整的卷挂载事件保证。未读取凭据、未推理、未修改任何任务或配置。下一步先在维护窗核对冷启动日志和外盘权限，再执行一次小模型原生请求与结果校验；native oMLX 切根需单独授权并准备回滚。

### 2026-12-06 14:16 CST 运维总账、调度与 Fleet Ops 工作树复核

从 MBP 经固定 HostKey 严格 SSH 在权威 M4 `unit-mac-03` 使用离线 `uv` 入口只读运行维护摘要与 schedule 检查：`PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`；5 条 schedule 声明与 `schedule.toml` 一致。总账没有任何维护项为 PASS，不能把 inventory/snapshot 正常解释成各节点已完整配置。再核对 MBP 与 M4 两份 Fleet Ops checkout：MBP `main=2a9011e`，落后 `origin/main` 58 个提交且多个代码、配置及测试文件有未提交修改；M4 `main=5e47fbb`，超前 6 个提交且 runbook 有未提交修改。因为两树分叉且均有在途工作，本轮未把 A/B DNS 与 B HTTPS/readiness 检查直接写入周期，也未执行任何合并/重置。应先保存并整合两边既有变更，再只在权威工作树接入现有周期与告警、鲜度和恢复判据。

### 2026-12-06 14:17 CST 网络服务 DNS 后端单点复核

从 MBP 同时向 A `100.111.221.105`、B `100.127.82.84` 的 CoreDNS 查询 `ops.remote.svc.unit.internal A`：两边均只返回 B `100.127.82.84`，TTL 60 秒；没有 AAAA 答案。独立 TCP 探测显示 B `:9443` open，A `:9443` closed，A/B `:443` 均 closed。由此可确认 DNS 服务本身双副本不等于入口后端冗余，当前该服务 FQDN 指向单一 B 后端；DNS TTL 也不能保证客户端缓存到期前自动切换。没有修改 DNS、Nginx 或 Tailscale。后续需先确认消费者、TLS/SNI、认证和 RTO，再比较支持主动健康判断的反向代理主备与 Tailscale service VIP；通过真实客户端的后端故障/恢复验收后，才称为业务故障转移。
### 2026-12-06 14:21 CST 摘要主备读取客户端契约复核

从 MBP 只读调用 `ops/network-recovery/fleet_ops_summary.py`：受信 TLS 的 B `/ops/summary` 返回 HTTP 200、JSON schema 字段齐全、`stale=false`、样本年龄约 112 秒，但生产 `source` 是 `unit-mac-03`，客户端常量 `SOURCE` 仍要求 `control-01`，故本地 reader 判为 `primary-malformed`。该错误不标记为可回退，因此常规 `collect()` 不会试 M6 SSH 路径。单独 `--direct` 的 M6 strict SSH 读取返回 `m6-stale`。对 B 返回体只输出了 allowlist 元数据/字段类型，未打印节点清单内容或凭据。当前是客户端 schema/降级语义不匹配与备用样本陈旧；不能据此说 B HTTPS、A 汇总服务或整个管理面离线。此前该客户端要求 source=`control-01`，与现役统一摘要 `source=unit-mac-03` 已漂移；M6 fallback 的 `FRESH` 判定还需确认其来源时钟及当前发布链。Fleet Ops MBP/M4 checkout 有在途改动且分叉，本轮没有改客户端、发布代码、服务、调度或状态文件。后续待 Fleet Ops owner 整合 checkout 后，统一 schema/source 契约；将纯 schema 身份不匹配作为可显式报告的兼容/错误状态，不可盲目掩盖服务身份冲突；校准 M6 新鲜度后，分别验收 B primary、M6 direct fallback、恢复切回及坏身份拒绝。

### 2026-12-06 14:25 CST NAS 备份存量、私钥副本权限与运行状态

从 MBP 用 NAS 已登记 alias 的 SSH 主机密钥严格只读连接 `unit-nas-01`。`/volume1` Btrfs 卷约 11T、当前占用 41G；配置备份根 `/volume1/@home/xiamingxing/backup-mbp/conf-backups` 共 14 个日期目录（2026-10-23 至 11-09，中间有缺日），合计约 35G，最新文件 mtime 为 2026-11-09。只读统计发现 56 个 `id_ed25519*` 文件副本的 POSIX mode 均为 `777`，其上级 `/volume1/@home/xiamingxing`、`backup-mbp`、`conf-backups` 也为 `777`；没有读私钥内容。POSIX 模式表明本地权限过宽，但 UGOS/SMB ACL 的有效叠加范围尚未核实，因此不能直接断言所有共享用户可读。`/volume1/backups/pve-vzdump`、`fleet-state`、`models-archive` 当前均无文件。`syncbackup_serv.service` 当前 active/running，主进程从 12-02 启动，systemd unit disabled；无匹配的 systemd backup timer，过去 7 天该 unit 无 journal 记录。服务可能有应用内调度，故这里只能说当前配置备份目录停更、运行态服务不是 systemd 开机启用，不能推断所有备份机制停止。

已将 P1 现场事项加入 TODO：先验证 SMB/UGOS 有效 ACL 与该服务的调度/消费者，再判断 56 份私钥中哪些仍在用；按 keypair 分批换钥、验证新钥登录后撤旧钥，修复流程避免明文私钥进入共享备份，并生成新备份及单文件恢复演练。未读取任何私钥、未改远端权限/配置、未删除现有恢复材料；不要直接批量 chmod 或删目录，以免破坏备份还原与服务权限。

### 2026-12-06 14:27 CST NAS 私钥备份共享授权边界复核

继续通过 NAS 严格 SSH 只读读取授权元数据：`getfacl` 显示相关备份路径无扩展 ACL，mode `777` 的 `other::rwx` 生效。有效 Samba 配置显示 `[personal_folder] path=%H`、`valid users=@ughomeusers`，并继承权限；当前 NAS 普通 UID≥1000 只看到 `xiamingxing`，`ughomeusers` 与 `admin` 组当前成员也只有 `xiamingxing`。所以可确认本地 POSIX DAC 对所有本地身份开放读写；目前登记的 SMB home-share 仅向该组开放，不能据此说所有 SMB 用户都能读取这些备份。Samba 状态命令要求 root，未尝试绕过权限；容器挂载与 UGOS Web ACL 尚未核验。此前 TODO 已据此缩窄暴露描述。未读私钥内容，未改权限或配置。

### 2026-12-06 14:31 CST A/B 网络中枢物理上联复测

从 MBP 对 A `unit-ops-01`（`100.111.221.105`）和 B `unit-net-01`（`100.127.82.84`）使用已登记 IP 主机密钥、`StrictHostKeyChecking=yes`、无连接复用及批处理模式做只读 SSH。两台均在线，`tailscaled` active；A 的 `nginx` inactive，B 的 `nginx` active。两台的 `enp171s0` 均有 carrier，唯一默认 IPv4 路由仍经 `192.168.77.1`；`enp170s0` 均 `NO-CARRIER`，`wlo1` 均 down。该读数再次确认 Tailnet 管理通道目前依赖同一有线接口/路由器/上游，尚不存在可接管的独立物理 WAN。A 的 nginx inactive 与其备用入口设计相符性尚未验证，本轮不据此判故障；未启停服务、未改路由或接口。现场 TODO 仍是先接入独立故障域上游，再一次只演练一台的断链、Tailscale/SSH 接管、恢复和回切。

### 2026-12-06 14:35 CST A LAN standby HTTPS 服务路径复核

继续只读核验发现，A 的 system `nginx.service` 实际为 masked/inactive，但 9443 并非无服务：专用 `work-agent-lan-standby-https.service` 为 enabled/running，独立 Nginx master/worker 均归该 unit cgroup，配置 `nginx -t` 通过。监听只绑定 `192.168.77.31:9443`，未绑定 Tailnet 地址；Nginx 的 SNI 为 `ops-standby.remote.svc.unit.internal`，且只允许来源 `192.168.77.203`（M4）与 `192.168.77.2`（MBP）。从固定 HostKey 的 M4 严格 SSH 后发起请求，三个端点 `/healthz`、`/readyz`、`/ops/summary` 均返回 HTTP 200（探活返回数据；不等于它们共享 B 的业务源或 freshness 语义）。随后对 `/healthz` 的标准 curl 校验返回 exit 60、TLS verify code 18（self signed certificate）；此前 `-k` 请求不能作为受信 TLS 验收。B `.237` 不在来源 allowlist；从 B 发出的相同请求超时，不能声称 B 已能健康检查 A，超时原因未定位。A 的专用 readiness/summary 当前只能证明其自身 standby 应用路径响应，不证明与 B 同一业务后端、同一 source/freshness 语义或生产可切换。没有启停服务、改 ACL/allowlist/证书或发起故障切换。后续先部署/信任正确证书并验证数据源契约；若要让 B 探测 A，再单独审阅最小来源授权、网络防火墙与回滚，最后用真实消费者验收故障接管与恢复回切。


### 2026-12-06 14:41 CST A standby TLS 信任材料交叉核验

在 M4 `unit-mac-03` 只读列出 Fleet Ops 当前 `service-health-trust` 中公开 PEM 的证书元数据：目录现有证书为 B 的自签 leaf，Subject/SAN 对应 `ops.remote.svc.unit.internal`，SHA-256 `AB:7E:D1:93:6B:01:90:51:F5:22:6A:84:0F:DC:97:E7:1E:11:89:F0:5F:2C:36:BE:90:B5:E0:3B:60:26:B9:4C`；它与 A standby leaf 指纹不同。此前从 A 公开证书文件读到的 A leaf 指纹为 `8E:78:30:7D:05:0F:AF:95:E5:6B:F7:D2:79:7A:65:C9:D5:33:99:AE:A8:F1:0E:56:F1:AF:C1:D6:C1:1F:60:EA`，SAN 仅为 `ops-standby.remote.svc.unit.internal`。因此 M4 现役 trust-dir 不能验证 A；`curl -k` 结果只证明 TLS 之后的应用曾响应，不是受信健康证据。本轮从 MBP 用生成别名连接 128G Studio 超时；该别名可能仍指向已知旧 Tailnet 地址，当前读数只能记为“此端点路径超时”，不据此判定 Studio 离线。未改远端证书、信任目录、服务或 DNS。下一步先恢复正确 MagicDNS/SSH endpoint，再由服务 owner 决定是否给 A 签发正式名称证书或受控分发精确 leaf；完成标准 TLS、来源拒绝/允许矩阵和同一 readiness/source/freshness 契约之前，不把 A 纳入自动接管。

### 2026-12-06 14:42 CST 128G Studio Tailnet 名址与 Model 现读

MBP `tailscale ping unit-mac-04` 先经 DERP 后建立 direct 路径，当前 peer 为 `100.106.3.109`。生成的 SSH alias 仍指向旧地址 `100.73.85.45` 并超时；显式覆盖当前地址后，沿用 `HostKeyAlias=192.168.77.204` 与严格已知 HostKey，可成功登录，证明 Studio 在线，也证明 alias/库存仍有漂移。没有改 ssh config 或 Fleet Ops checkout。对 Studio 做只读复核：当前 `console=root`（loginwindow）；Model APFS 卷 `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载在 `/Volumes/Model`，容量 2.0 TB、已用 915 GiB；oMLX `/health` 返回 `healthy`、`default_model=mythos-fast`、`model_count=13`、`loaded_count=1`，LiteLLM readiness HTTP 200；Time Machine 仍为 `No destinations configured`。因此 Model 盘确实已经接到 128G Studio 且推理服务当前有一个模型处于 loaded 状态，但本轮没有真实请求，不能证明该模型权重来自外盘或完成推理验收。后续在有维护窗口时核实该活动模型的实际文件路径/UUID 和单次原生推理，再单独配置 Time Machine、设置排除项并完成首备与恢复验证。未重启服务、未加载/卸载模型或改存储设置。

### 2026-12-06 14:51 CST M4 网络中枢健康复测与 A→B 探测差异

在 M4 `unit-mac-03` 使用其已安装 Python 3.13 和现役 `service-health-trust`，手动运行 `tools/service_health.py`：A/B 两个 CoreDNS endpoint 的地址、UDP、TCP 检查全 PASS；B HTTPS endpoint 的 address、HTTPS、TLS expiry、liveness、readiness 全 PASS，总计 3 个 endpoint 均 PASS。该脚本只输出此次 JSON，没有写回文件。随后读 M4 `tools/cycle.sh` 与 `tools/collect.py` 的现行源码，均未引用 `service_health.py`，因此这次健康通过尚未进入五分钟生产监控/告警周期；该 checkout 当前 `main...origin/main`，唯一可见在途改动为 `docs/RUNBOOK-machine-maintenance.md`，没有在此处编辑。

另从 M4 访问 A `192.168.77.31:9443`：临时读取服务端公开 leaf 后先与此前独立记录的 SHA-256 指纹逐字比对，匹配；再把该精确 leaf 作为临时 CA pin，以正确 SAN/SNI 请求 `/healthz`，标准 TLS 校验通过并返回 HTTP 200。临时证书文件和响应体在命令结束时清除，未写入现役 trust-dir。该结果比 `curl -k` 强，证明 M4 可对准确证书身份完成一次原生 TLS 校验，但不证明该证书已持久分发或自动轮换。

从 B `unit-net-01` 对同一 A LAN endpoint 发起受控只读请求，TCP 在 3 秒内超时，得到 HTTP 000；不是可观察到的 HTTP 403，因此不能归因为应用层 allowlist 拒绝。当前需要检查 B→A 的路由、站点 ACL 或 A 主机防火墙，再决定是否只为 B 的健康探针开放最小只读路径。没有修改服务、信任库、ACL、DNS 或周期任务；自动故障转移尚未实现或验证。

### 2026-12-06 14:54 CST B→A 9443 端口级连通性定位

从 B `192.168.77.237` 到 A `192.168.77.31` 查询路由，B 通过 `enp171s0` 直连，ARP 对端 MAC `c8:ff:bf:0d:2f:87` 为 `REACHABLE`；A 到 B 的反向路由亦经 `enp171s0`，A 邻居表中的 B MAC `c8:ff:bf:0d:2f:6f` 为 `REACHABLE`。从 B 发起纯 TCP connect：A 的 22 与 18080 成功，9443 超时。A 上 `ss -ltn` 确认 `192.168.77.31:9443` 有监听；A 当前 nftables/iptables filter INPUT policy 为 ACCEPT、对应 UFW 链为空、UFW unit inactive，已读规则未见 9443/该源地址的 drop。B 的 `sudo -n nft list ruleset` 返回需交互认证，故 B 自身 OUTPUT/firewall 未判；switch/router port ACL、tc/eBPF 等路径仍未排除。最可靠结论是“TCP/9443 对 B 超时、其他测试端口可达”，不能据此声称已被 Nginx `deny all` 拒绝，也不能归因单一防火墙。下一步在维护/授权窗口读取 B 的本机过滤规则和网络设备 ACL；确定丢弃点后只开最小健康探测源，且重新执行 TCP/TLS/HTTP 与拒绝源测试。本轮没有改规则或端口。

### 2026-12-06 15:02 CST A/B 网络中枢 ops 账号只读权限复核

通过现存 SSH alias 对 A `unit-ops-01` 与 B `unit-net-01` 做只读检查，未读口令散列、私钥或 sudoers 全文。两机 `ops` 均为 UID 1000、本地主组 `ops`，并属于 `sudo`、`adm`、`users` 等默认系统组。A 的 `sudo -n -l -U ops` 明确显示 `(ALL) NOPASSWD: ALL`；A 的 `sshd -T` 为 `PermitRootLogin prohibit-password`、`PubkeyAuthentication yes`、`PasswordAuthentication no`。B 的 SSH 成功且 `ops` 在 sudo 组，但 `sudo -n -l -U ops` 返回 `sudo: interactive authentication is required`，因此不能据此推断其实际命令范围；B 的 sudoers 与 sshd 有效策略未判。

此结果揭示 A 的交互运维账号具备全量免密提权，而 B 的实际 sudo 授权透明度不足。尚未确认自动化消费者、带外控制台与第二具名恢复管理员，所以本轮不收紧 A、不改 B。待办要求先建立“人员/机器/服务身份/权限/凭据 owner/恢复路径”矩阵，确认恢复入口和调用方，再分离系统管理员、日常操作员、只读审计员及服务身份，并逐机做允许/拒绝测试与撤销演练；设计中的逻辑角色组不是现有系统组或 Tailnet 组的实测证明。

### 2026-12-06 15:04 CST 128G Studio Model 卷与 oMLX 健康现读

经 Tailnet `unit-mac-04` 使用显式当前地址 `100.106.3.109`、固定 `HostKeyAlias=192.168.77.204` 与 strict host-key 检查完成只读复测。`/Volumes/Model` 当前挂载，仍为 APFS/PCI-Express，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，2.0 TB，约 915 GiB 已用；Tailscale 当前经 DERP(bjc) 46ms，尚未建立 direct。系统 LaunchDaemon 指向应用内的 `run-local-omlx.py`，本机 `127.0.0.1:8000/health` 返回 `status=healthy`，但该返回未包含本次读取的 `model_count`、`loaded_count`、`model_dir` 字段。不能据此确认原生 oMLX 使用外置 Model 卷，也未发起真实推理。保留既有待办：检查有效模型目录/服务日志，在不触碰混合盘其他目录的前提下单模型验证推理与冷启动恢复；未修改配置或加载模型。

### 2026-12-06 15:06 CST Fleet Ops 正式工作树整合边界复核

从 MBP 读取正式 `~/Project/fleet-ops` 工作树：本地 `main` HEAD `2a9011e` 落后 `origin/main` 65 个提交，且存在跨配置、生成物、HawkUI、采集/周期、测试等大量已修改文件和新增测试。通过 SSH 对权威 M4 `unit-mac-03` 只读查看：其 `~/Project/fleet-ops` HEAD `1e67d34` 与 `origin/main` 一致，只有 `docs/RUNBOOK-machine-maintenance.md` 有未提交修改。M4 当前 `tools/cycle.sh` 与 `tools/collect.py` 均没有 `service_health.py` 引用。故周期接入健康探针这项工作已有明确实现位置与缺口，但必须先由 Fleet Ops owner 安全整合 MBP/M4 工作树；不可在 MBP checkout 上 pull/rebase/reset 或覆盖生成物。M4 现有 runbook 也保持原样。此为仓库状态/接线读数，不改变现役运行行为。

### 2026-12-06 15:08 CST 128G Studio 原生 oMLX 外置模型根启动约束

对 `unit-mac-04` 只读查看现役系统 LaunchDaemon 调用的 `~/.local/state/work-agent/studio128-durable-model-v1/run-local-omlx.py` 及 `.omlx/settings.json` 的非凭据模型字段。当前原生 oMLX 配置仍指向内置 `/Users/xiamingxing/.local/share/work-agent/models`。启动脚本还硬编码固定内置模型目录，并要求模型目录 `st_dev` 与用户 home 一致；仅把 `model.model_dir/model_dirs` 改成 `/Volumes/Model` 会在启动前被拒绝（`internal model root unavailable`），外置卷另有服务身份/TCC 读取许可问题。当前 8000 health 显示健康，但响应只有 `default_model`、`engine_pool`、`mcp`、`status`，不含当前加载数量或目录，因此不能据此证明外置盘承载原生 oMLX 推理。原生 oMLX 与此前观察到的外盘 LMStudio/MLX/LiteLLM 消费者是不同服务链。后续先厘清是否需要原生 oMLX 迁根；若要做，必须设计可移动卷离线/挂载/权限失败时的安全启动、回滚与恢复，再在维护窗验证，而不是直接改配置。本轮未改模型根、脚本或服务，未读取 API key、未加载模型。

### 2026-12-06 15:12 CST M4 网络中枢手动健康与维护账复测

从权威 M4 `unit-mac-03` 按 Fleet Ops 现役 Python 3.13 执行 `tools/service_health.py --trust-dir ~/.local/state/fleet-ops/service-health-trust`：A/B CoreDNS 地址、UDP、TCP 共 6 项均 PASS；B 运维 HTTPS 地址、TLS 有效期、HTTPS、liveness、readiness 共 5 项均 PASS，合计 3 个 endpoint PASS。紧接着 `tools/maintenance_check.py --summary` 返回 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。健康结果只在本次 SSH 终端输出，没有进入正式 schedule/告警/历史回执；因此它证明当前探测成功，不证明持续监控、DNS 后端自动切换或 A standby 可由 B 探测。本轮只读，没有改服务或写维护账。

### 2026-12-06 15:14 CST NAS 备份 daemon 与目标目录现读

从 MBP 经现有 SSH alias 对 NAS 只读检查 systemd 状态与目录元数据：`syncbackup_serv.service` 为 ActiveState=`active`、SubState=`running`、MainPID=`17025`、Result=`success`、NRestarts=`0`，systemd enablement=`disabled`；进程由 root 运行。其配置的 `pve-vzdump`、`fleet-state`、`models-archive` 三个目标目录当前均为空且归 root 所有。用户个人配置备份目录的顶层 mtime 仍停在 2026-11-09。当前证据只能证明守护程序在运行，无法证明近期调度、目标写入、备份完整性或还原可用。未读取密钥内容、未启动备份、未改服务开机策略、未改 ACL/权限。

### 2026-12-06 15:16 CST NAS systemd 调度面补查

通过 NAS systemd 只读查询备份/同步相关 timers，并读取 `syncbackup_serv` 进程 elapsed time。未发现备份/同步 timer，仅显示无关的 `dpkg-db-backup.timer`；服务进程运行约 4 天 4 小时。结合其 unit disabled、三个登记目标目录为空及配置备份最新 mtime 停在 2026-11-09，当前不能证明备份调度有效或近期有写入。触发机制可能位于 NAS 应用/容器内，尚未读取确认。本轮未启用服务、未创建备份、未修改权限或计划任务。

### 2026-12-06 15:24 CST 128G Studio Model 外盘真实推理验收

从 MBP 经 128G Studio Tailnet SSH，只向本机 `127.0.0.1:8082/v1/chat/completions` 发出一次限量请求：指定外盘上的 Devstral Small 2 24B 8-bit 模型，提示要求单词响应，`max_tokens=8`、`temperature=0`、客户端超时 90 秒；接口 HTTP 200，响应非空，`finish_reason=stop`，耗时 0.45 秒。请求只输出脱敏状态、模型 ID、完成标志和时间，不打印回答正文、凭据或响应体。这证明 Model 盘上的 LM Studio/MLX 服务链至少一条能实际推理，不只是 `/v1/models` 列表可读。它不证明原生 oMLX 使用外盘、所有服务冷启动恢复、Time Machine 已配置或备份可恢复。未改配置、未重启、未卸载/格式化 Model 卷。

### 2026-12-06 15:26 CST M4 网络中枢健康现读

从 MBP 以固定 LAN 主机密钥别名、Tailnet 当前地址直连权威 M4 `unit-mac-03`，只读运行现有 `tools/service_health.py --trust-dir ~/.local/state/fleet-ops/service-health-trust`。A/B CoreDNS 的地址、UDP、TCP 检查均 PASS；B 运维 HTTPS 的地址、TLS 有效期、HTTPS、liveness、readiness 均 PASS，3/3 endpoint 通过。该命令没有 `--output`，所以只是一次手动观察，没有写生产快照、事件或告警；它也未验证 A/B 失效切换。全局周期接线仍需等待 Fleet Ops 脏分支整合，不能新建第二写方或独立 scheduler。本轮仅读取，无远端配置变更。

### 2026-12-06 15:40 CST unit-mac-04 MagicDNS SSH 与 Model 盘只读复验

MBP 的 `~/.ssh/config` 已先备份到 `~/.local/state/work-agent/closeouts/ssh-unit-mac-04-magicdns-20261206/`，并在 Fleet Ops 生成 SSH 配置的 `Include` 前加入 `unit-mac-04` 严格覆盖。`ssh -G unit-mac-04` 现解析 `HostName=unit-mac-04.starling-lungfish.ts.net`、`HostKeyAlias=192.168.77.204`、`StrictHostKeyChecking=yes`、`UpdateHostKeys=no`；随后使用该别名实际 SSH 成功。Mac 配置与身份校验未放宽。通过 SSH 只读读到主机 `unit-mac-04`、`/Volumes/Model` APFS 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载、`127.0.0.1:8082/health` 返回 HTTP 200；`tmutil destinationinfo` 当前目的地计数为 0。此项只修复 MBP 本地客户端优先级，Fleet Ops `inventory/hosts.toml` 与生成器的旧 Tailnet IP SSOT 尚未修正；仍需 owner 合并在途 checkout 后修正 SSOT。此次未修改 Studio 服务/卷、未做断网恢复演练，也未配置 Time Machine。

### 2026-12-06 15:42 CST 单位四台 Mac SSH 与控制台状态现读

从 MBP 使用既有 SSH 别名逐台读取 `unit-mac-01..04`：四台均实际 SSH 成功，hostname 与目标别名一致，均观察到 `tailscaled` 进程。`/dev/console` owner：01–03 为 `xiamingxing`，04 为 `root`（符合 loginwindow 形态）。这次只证明当下管理会话可用与进程存在，不等价于 Tailscale 后端 Online 状态，也不证明其他三台 GUI 退出后或重启后的恢复能力。没有更改任何 Mac 配置；维护窗逐台冷启动/无 GUI 验收仍列在 TODO。

### 2026-12-06 15:46 CST 单位四台 Mac 管理员与 sudo 实权复核

从 MBP 经固定 SSH 身份只读读取 `admin` 组和当前 `xiamingxing` 的 `sudo -n -l`。四台均将 `xiamingxing` 列为 `admin` 成员；03 另列 `admin`（本地短名），root 与系统账户亦在组结果中。四台 sudo 列表均显示 `(ALL) ALL`，即用户可交互认证后取得全量 sudo；额外的免密授权只有 root 下三条精确 `powermetrics` 命令。该结果修正早前容易把免密例外误当作全部 sudo 权限的简化描述：免密权限是有限的，但普通 sudo scope 是全权。未读取口令、未修改账号/组/sudoers。收敛前须逐机审阅 sudoers 来源和自动化消费者、建立具名应急恢复路径，保留逐机回滚，并用正向/拒绝测试；不得因为有 admin 组或角色设计就推断账号已最小权限。

### 2026-12-06 15:49 CST MBP Tailnet 服务发布面只读复核

在 MBP `mbp` 上读取当前 Tailscale 状态：backend 为 `Running`，本机 `Online=true`；CLI 返回 24 个 peer（含本机共 25 个设备），其中本机加 23 个 peer 当前报告在线；`home-mac-02` 最近出现为 39 分钟前。其余 peer 状态含 active/idle。此为单次客户端快照，不等于逐台业务健康。执行 `tailscale serve status --json` 返回空对象 `{}`，`tailscale service list` 返回 `No Tailscale Services are available to this node.`，因此本机没有发布 Serve 配置，也没有注册 Tailscale Service；不能据 DNS 可解析或设备在线宣称已有 Tailscale 应用入口/服务发现。没有读取控制台凭据、没有更改 tailnet policy、DNS、Serve 或服务。后续先由 tailnet owner 选定一个低风险内部只读服务作试点，定义 tag/ACL、HTTPS 身份、健康与回滚，再发布单一受限 Serve/Service；完成客户端正反向访问和撤销测试后，才逐步纳入中枢入口。不要把所有服务一次性发布到 tailnet。

### 2026-12-06 15:53 CST 单位四台 Mac 的 Tailscale 控制面状态复核

从 MBP 通过现存严格 SSH alias，对 `unit-mac-01..04` 分别读取本机 Tailscale CLI JSON，明确使用 system daemon socket `/var/run/tailscale.brew.sock`（`unit-mac-02` 的 daemon 使用单独 socket，因此用其默认 CLI socket）。四台均报告 `BackendState=Running`、`Self.Online=true`，DNSName 分别与各自 MagicDNS 身份相符。01/03/04 若不显式指定正确 socket，普通 CLI 会误报无法连接本机 tailscaled；这是 CLI/socket 选择差异，不代表 Tailnet 离线。当前在线快照仍不能证明重启后的无人登录恢复；04 此刻登录窗口下在线，01–03 仍须逐台退出会话/维护窗冷启动验收，并测量 SSH/业务恢复时间。未重启、未改 Tailscale/launchd 或 SSH 配置。

### 2026-12-06 15:54 CST 128G Studio 存储挂载与服务即时复核

从 MBP 严格 SSH 只读查询 `unit-mac-04`：Model 外置卷仍挂载在 `/Volumes/Model`，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`；TimeMachine 卷仍挂载在 `/Volumes/TimeMachine`，UUID `123E6409-F3CC-4154-B5C3-94952AF1DCDF`。`tmutil destinationinfo` 仍显示 `No destinations configured`。oMLX `127.0.0.1:8000/health` 与外盘 MLX 服务 `127.0.0.1:8082/health` 当前均 HTTP 200；健康只证明进程端点应答，不证明原生 oMLX 使用外盘、真实推理或冷启动恢复。先前针对 Model 外盘 MLX 的真实推理已通过，仍不能推广到 oMLX。未触碰盘、服务或 Time Machine 设置；Time Machine 配置/首备和 oMLX 实际模型根验收仍在 TODO。

### 2026-12-06 15:56 CST NAS 备份守护服务调度来源追查

从 MBP 严格 SSH 只读检查 NAS `DH4300PLUS-F517` 的 `syncbackup_serv.service`：仍为 `active/running`、`Result=success`、`NRestarts=0`，unit state 是 `disabled`；主进程启动于 2026-12-02 10:37 CST。`list-timers` 仍只见无关的 `dpkg-db-backup.timer`；systemd 反向依赖、WantedBy/RequiredBy/TriggeredBy 均为空，相关 `/etc/cron.{d,daily,hourly,weekly}` 路径未找到备份项。unit 本身启动的是 NAS 厂商 daemon `/var/targets/syncbackup_serv`，需 `/etc/sysconfig/syncbackup_serv.sh` 存在；journal 对当前 ops 用户不可读，未见本轮服务日志。可确认 systemd timer/cron 没有暴露可见调度者，但不能断言 UGOS Web/厂商 job manager 内没有任务；也不能从 daemon active 推断发生过备份。下一步需在 UGOS 管理界面核对任务列表、最近运行时间/结果、源/目标与调度，再生成测试备份并单文件恢复。没有读取 sysconfig 的变量值、备份内容、私钥或凭据；未启停 daemon、未改 systemd/权限。

### 2026-12-06 15:57 CST Tailnet 设备标签与角色分类只读盘点

在 MBP 读取 `tailscale status --json` 的 peer 自述字段：24 peers（另含本机），显示两个身份主体（`xiamingxing725@gmail.com` 与 `tagged-devices`）及七个已用设备 tag：`tag:hub`（mini-home-01、unit-mac-03）、`tag:hv`（unit-hv-01..04）、`tag:inference`（unit-mac-01/03/04、unit-studio-01、win-y7000p-01）、`tag:net`（unit-net-01）、`tag:ops`（unit-ops-01）、`tag:storage`（unit-bot-05、unit-nas-01）、`tag:worker`（unit-bot-01..04、06..08、unit-node-04）。分类覆盖了不少机器职能，但 `tag:worker` 中的 `unit-node-04` 实际是 compute-i9-01，不符合 worker 定义；`tag:hub` 里的 mini-home-01 与家庭域控制中心的具体责任需要按当前资产 SSOT 核对。该 CLI peer snapshot 不暴露 tailnet ACL/grants 规则，两个身份主体也不等于“两个管理员/Owner”或人员组，因此不能据此宣称访问策略已最小权限。只记录读数，未修改 tags、身份或 ACL。后续由 tailnet owner 对照 Fleet Ops SSOT 校准 tag 命名/责任，查询官方 ACL policy 与设备 grants，再做逐服务允许/拒绝验证；不在未核实 ACL 影响前批量改 tag。

### 2026-12-06 16:50 CST Tailnet tag 与 Fleet Ops 多职能节点对账

本轮只读读取权威 `fleet-ops/inventory/hosts.toml` 对照 15:57 的 Tailnet peer 快照：`unit-node-04` 的资产 `id=compute-i9-01`、`node_types=[compute]`、`role=compute`，而当前快照将它归入 `tag:worker`，确认是角色错配；`unit-mac-03` 登记 `node_types=[compute, ops, app]`，同时出现在 `tag:hub` 与 `tag:inference`，因此多标签本身并非错误，须保留其多职能语义。`unit-net-01`、`unit-ops-01`、`unit-nas-01` 和 `unit-bot-05` 的 SSOT 职责分别为 network、ops、storage、backup（bot+storage），与当前同名/存储类标签大体吻合。该对账不读取正式 Tailscale policy 的 `tagOwners`/`grants`，也不证明这些 tags 是按最小权限设计；本轮没有改标签、策略或 ACL。修正前须确认实际授权主体与策略引用，评估撤销旧 tag 会否切断管理路径，然后一次改一台并以服务正向访问和越权拒绝两类测试验收。

### 2026-12-06 15:30 CST HawkUI 控制令牌收敛与正式周期边界

本轮在 MBP HawkUI 运行主机处理先前终端输出意外含有控制令牌的问题。只读取 `hawkui/config.json` 元数据确认 `exec.enabled=false`、令牌字段存在、原权限 `0644`，没有回显值；随后将原配置复制到用户状态目录并设为 `0600`，生成新随机令牌替换现值，现行配置设为 `0600`，重启 `gui/501/com.local.hawkui-fleet`。重启后 `/api/overview` HTTP 200，返回 `collector=unit-mac-03`，launchd 进程重新加载。没有开启远程执行，也没有用 API 验证旧/新令牌，因为启用执行会扩大本轮授权面；后续若要使用，需单独核对安全交付与消费者。

另复核正式 Fleet Ops MBP checkout：`main` 落后 `origin/main` 65 个提交且多个配置、生成物、HawkUI、采集器与周期文件有在途修改；现行 `tools/cycle.sh` 已有其他周期步骤（含单位端点健康 capsule），但未调用 `service_health.py` 的 A/B DNS 与 HTTPS 健康检查。网络中心连续探测仍需要合并已有 owner 改动后再纳入唯一正式周期、状态回执和告警。本轮未触碰这些脏改、未运行测试、未写第二套调度器。

### 2026-12-06 15:33 CST HawkUI 运行配置与 Git 凭据分离

追加安全收敛：当前 Fleet Ops 的 Git HEAD 跟踪 `hawkui/config.json`，其中包含 `exec.token` 字段；本机原运行文件也因此处于版本控制路径。已将现行配置搬到仓库外 `~/.config/fleet-ops/hawkui-runtime.json`，父目录 `0700`、文件 `0600`，并将 `hawkui/config.json` 变为相对软链 `../../../.config/fleet-ops/hawkui-runtime.json`，使现行轮换令牌不进入工作树 diff。重启 HawkUI 后 `/api/overview` 返回 200、collector 为 `unit-mac-03`，`exec.enabled=false`。旧活动令牌已失效；其原值仍存在 Git 历史，未打印。共享历史改写可能影响协作者，因此登记为需仓库 owner 协调的 P1，不擅自 force-push。
# 2026-12-06 17:05 CST NAS SSH 密钥备份权限收敛

从 MBP 经严格 SSH 连接 `unit-nas-01`，确认当前账号 `xiamingxing` 是目标备份树所有者且无免密 sudo；无需提权即可对自己拥有的文件收敛权限。操作前只记录权限/所有者/路径元数据，名册保存在 MBP `~/.local/state/work-agent/closeouts/20261206-nas-ssh-key-permissions/before.tsv`（SHA-256 `3c82509103bfa35b3905a125fac882ef645971dd84035f0796052666eda0d49e`）。未读取任何密钥内容。

范围仅为 `/volume1/@home/xiamingxing/backup-mbp/conf-backups` 下 14 个包含 `id_ed25519*` 文件的 `ssh` 目录：14 个目录设为 `700`，28 个私钥副本设为 `600`，28 个公钥副本设为 `644`。复核得到 `key_files=56`、`private_bad=0`、`public_bad=0`、`dirs_bad=0`；NAS SSH 与 Samba 仍为 active。内容、所有者、组和文件名均未改动，没有删除/轮换密钥。

这只是对明确的 SSH key 子集做权限修复。配置备份树包含大量其他普通文件，整体递归改权限可能影响备份读取和恢复，因此未扩大范围；其中其他令牌/配置文件的敏感性、备份程序消费者、UGOS 任务调度与实际恢复仍待单独确认。USER-ACTIONS 中的 NAS P1 已更新：先识别剩余敏感文件和消费者，再确认备份恢复链并按受控范围收敛，不把 NAS daemon active 当成备份成功。

# 2026-12-06 17:08 CST MBP 到关键管理中枢与存储的严格 SSH 可达样本

从 MBP 通过现有 SSH alias、显式 Tailnet 地址或固定 HostKeyAlias，使用 `StrictHostKeyChecking=yes`、`BatchMode=yes`、`ControlPath=none` 对关键节点作短超时只读连接。A `unit-ops-01` (`100.111.221.105`) 与 B `unit-net-01` (`100.127.82.84`) 以对应 Tailnet IP 作为 HostKeyAlias 验证通过；`unit-mac-01..04` 与 NAS `unit-nas-01` 的现有严格 alias 也全部通过，共 7 个目标。NAS SSH 与 Samba 状态仍为 active。

本轮没有获得 i9 `unit-node-04` 与 UM870 的可信 SSH alias/key 组合，二者保持 `UNVERIFIED`，不折成“离线”。之前用 `-F /dev/null` 直连别名时触发已知主机密钥拒绝，随后对 A/B 使用明确的已登记 IP HostKeyAlias 才通过；没有接受新密钥或关闭严格校验。该快照证明当下 SSH 管理入口可用，不证明备用 WAN、断链接管、重启登录前恢复或业务探针能持续通过。网络故障域和自动接管仍需逐链路维护窗演练。

# 2026-12-06 17:10 CST NAS 配置备份树访问面收口

继续只读盘点 NAS 专用 `conf-backups` 树：约 111,650 个文件/目录均归属当前用户 `xiamingxing`，没有符号链接；文件名匹配 token/credential/secret/env/password/private-key 等筛查模式的候选共 157 个。没有读取任何文件内容，筛查名只代表候选，不能据此断言其中均含有效密钥。POSIX ACL 前读为无扩展 ACL；Samba `personal_folder` 只允许 `@ughomeusers`，当前普通成员仍只有该 owner。

为封住整个混合配置备份树的 group/other 访问，同时避免改写 11 万个内部文件的模式，将专用根目录 `/volume1/@home/xiamingxing/backup-mbp/conf-backups` 从 `777` 收至 `700`。变更前仅记根目录模式与对象数；变更后以 owner 身份仍能列举全部 111,650 个对象。先前 SSH key 子集的 14 个目录为 `700`、28 个私钥为 `600`、28 个公钥为 `644`，复核仍通过；SSH 与 Samba 服务仍 active。没有改内容、所有者、组、文件名、内部其他文件模式，也没有删除或轮换密钥。操作前后回执位于 MBP `~/.local/state/work-agent/closeouts/20261206-nas-ssh-key-permissions/`。

该权限封锁不等于备份链验收：目录最新内容仍旧，UGOS 内部调度、目标路径写入和单文件恢复尚未验证。剩余 157 个文件名候选需在 owner-only 边界下按消费者与有效期分类；不要因名称匹配而自动轮换或删除。NAS P1 TODO 保留备份任务/恢复链检查。


### 2026-12-06 17:18 CST M4 网络服务现役健康复测

从 MBP 经严格 HostKey SSH 连接权威 M4 `unit-mac-03`，在 Fleet Ops 工作树以现役 Python 3.13 和正式 trust-dir 只读执行 `tools/service_health.py`。观测时间 `2026-12-06T09:18:44Z`：A、B CoreDNS 的 address/UDP/TCP 均 PASS；B 运维 HTTPS 的 address/TLS expiry/HTTPS/liveness/readiness 均 PASS。随后维护总账摘要为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。这证明当前登记服务路径正常，不证明 WAN/网关故障切换、A/B 业务后端接管或完整舰队逐机准入通过；正式持续调度仍未接入。全程只读，未写快照、未改配置。

### 2026-12-06 17:21 CST 128G Studio Model 与 Time Machine 现读

从 MBP 通过已配置 `unit-mac-04` MagicDNS SSH alias、严格 HostKey 与公钥登录只读检查：`/Volumes/Model` 仍挂载为 APFS，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，容量 2.0 TB；`/Volumes/TimeMachine` 也挂载，但 `tmutil destinationinfo` 仍为 `No destinations configured`。一次显式尝试用 `ops` 用户被远端拒绝；改回 alias 登记的 `xiamingxing` 后 SSH 成功，前者只说明账号主体不匹配，不是主机离线。Model 盘的身份/挂载已确认；Time Machine 仍须在 Studio 本地 UI 添加目标、完成首备与文件还原抽查。本轮未改卷、服务或备份设置。

### 2026-12-06 17:22 CST MBP 到 PVE 的自动网络路径现测

从 MBP 运行 `scripts/um870_monitor.sh --pve-auto-only`，得到 `PVE_ONLY_OK storage=vm-fast,local-lvm vm=101,102 transport=tailnet`。本次自动路径最终使用 Tailnet，并通过严格 TLS/API 只读核对存储与 VM；这证明当前 Tailnet 管理路径能用，不代表 LAN 路径、独立 WAN 或断链后的自动恢复已验收。本轮没有做故障注入、改路由、重启或写入 PVE。

### 2026-12-06 17:26 CST 正式维护账 JSON 复核

从 MBP 经严格 SSH 在权威 M4 `unit-mac-03` 运行现役 `tools/maintenance_check.py --json`，以本地只读解析器仅汇总状态字段：`hosts=37`、`inventory=OK`、`snapshot=FRESH`、`PASS=0 PENDING=23 BLOCKED=14 INVALID=0`。与 17:18 的摘要一致。逐项类别计数为：identity `PASS=20/PENDING=17`、management_access `BLOCKED=13/PENDING=24`、network_performance `PENDING=37`、service_health `PASS=4/PENDING=33`、monitoring `PASS=6/PENDING=31`、updates `BLOCKED=1/PASS=2/PENDING=34`、backup_restore `PASS=2/PENDING=35`。14 个节点级 BLOCKED 包括 13 个管理入口 BLOCKED 与 1 个 updates BLOCKED；这不是 14 台都离线。当前最大覆盖缺口是 37 台网络性能均未验收，其次是管理入口和服务健康。不能用 inventory/snapshot 新鲜或端点单次健康替代逐项验收。未输出逐节点详情、未写快照或状态、未修改服务与策略。

### 2026-12-06 17:29 CST 128G Studio Model 服务现读

从 MBP 经严格 SSH 只读检查 `unit-mac-04`：Model 外置 APFS 卷以 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载于 `/Volumes/Model`，容量 1.9 TiB、使用约 915 GiB。`oMLX /health` 返回 healthy，默认模型字段为 `MiniCPM5-1B-MLX`，但响应未提供 `model_count/loaded_count`，不能确认原生 oMLX 是否使用外盘或正在推理。外盘服务 `8082/health`、`8083/health` 与 LiteLLM `4000/health/readiness` 均 HTTP 200；这是健康端点响应，不能替代本轮真实推理或冷启动恢复验收。`tmutil destinationinfo` 仍为 `No destinations configured`。未扫描模型内容、读取密钥、触发推理、修改服务或配置备份目标。

### 2026-12-06 17:30 CST 235H 网络中枢备用接口现读

使用已登记的 A/B Tailnet 地址和 `HostKeyAlias`、严格主机密钥校验只读复核 `unit-ops-01` 与 `unit-net-01`。两台唯一有载波接口均为 `enp171s0`；`enp170s0` 为 `NO-CARRIER`，`wlo1` 为 DOWN。A 默认路由静态经 `192.168.77.1`，B 默认路由 DHCP 经同一网关。两台均有 Tailscale 虚拟接口，但该覆盖路径仍依赖共同有线出口；尚无独立 WAN/蜂窝上联证据。先前无 HostKeyAlias 的短别名连接被严格校验拒绝；改用已登记的 IP HostKeyAlias 后连接成功，未接纳新密钥或放宽校验。没有改接口、路由或网络策略。

### 2026-12-06 17:37 CST Fleet Ops 网络健康周期接线语义复核

从 MBP 经严格 SSH 读取 `unit-mac-03` 上 Fleet Ops 的现役 `main` 工作树：HEAD `2abfed6`，仅 `docs/RUNBOOK-machine-maintenance.md` 有未提交改动。该树的 `tools/cycle.sh` 含统一 `step` 事件记录与既有告警恢复流程，但没有调用 `tools/service_health.py`；健康脚本输出端点状态 `PASS/DEGRADED`，而脚本自身只在输入/执行错误时失败、即使所有端点 degraded 仍返回 0。故直接将它交给 `step` 会产生“成功”事件，不能作为监控接线方案。既有 `service_alert_feed.py` 是接收 A/B 上报事件的专用验签/幂等入口，也不能把本地探针快照直接伪装成该协议数据。

M4 上另有干净的 `codex/network-health-cycle-integration` worktree，HEAD `58eb1d1`，当前仅有 inventory 地址/端口相关提交，没有健康周期改动。为避免改写它、M4 主工作树的 runbook 修改或现场 launchd，本轮只安排独立 worktree 的接线候选审阅；没有写生产快照、状态、告警配置，没有安装或重启调度。候选至少须把每端点 degraded 可判为失败、调用现有告警状态机做到去重与恢复、保留探针自身故障可见，并保持单一 Fleet Ops cycle 写入路径。生产部署、断点/恢复演练、用户通知与变更回滚尚未验收。

### 2026-12-06 17:51 CST M4 网络中枢即时只读复测

从 MBP 通过严格 SSH 的 `unit-mac-03` 运行 Fleet Ops 现有 `tools/service_health.py`，不指定 `--output`，结果仅回显当前会话。三个登记端点均为 PASS：A `infra-ops-01` 与 B `infra-net-01` CoreDNS 的 resolver 地址、权威 UDP 与 TCP 查询通过；B HTTPS 的 resolver 地址、证书指纹/有效期、业务 HTTPS、Nginx liveness 与 readiness 通过。随后 `maintenance_check.py --summary` 仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。

这是新的端点可达样本，不写入周期快照、事件告警或维护回执，因此不能证明持续监控、故障通知、DNS 后端切换、A HTTPS 接管或独立 WAN/Tailnet 恢复。17:47 的周期接线候选审查阻塞仍有效；本轮未更改生产网络、服务、调度或策略。

### 2026-12-06 17:47 CST 网络健康周期候选审查结果

独立只读代码审查对候选分支 `codex/network-service-health-monitor`（基于 `2abfed6`）给出 `BLOCK / REQUEST_CHANGES`。第一项是 `tools/network_service_monitor.py` 为 untracked，而 `tools/cycle.sh` 已引用它；只带跟踪 diff 会漏掉脚本，导致 cycle 调用缺失文件。现已在隔离候选 worktree 将该脚本暂存，完整 diff 共 2 个文件、130 行；未提交。第二项是缺少告警重复/恢复、总观察器失败、退役 endpoint 和私有原子快照的隔离覆盖。此轮指令明确不新增或运行测试，因此该候选保持未准入，不能部署到 M4 生产 cycle。

候选此前完成 AST/脚本语法及 `git diff --check` 静态检查，但静态检查不能代替上述行为覆盖和真实告警/恢复验收。未执行探针、未写生产状态、未改告警配置、未安装或重启 launchd。待后续可加测试时补齐覆盖、复审，再做隔离演练和维护窗部署。

### 2026-12-06 18:30 CST 全局配置管理与 Tailscale Services/Apps 架构决策

**建议建设配置管理能力，不建设一套与现有清单并行的“第二事实源”。**将其作为运维中枢的逻辑控制面，先复用 `fleet-ops`：`inventory/hosts.toml` 继续管理资产、端点及卷；已有服务/端口登记继续作为服务身份入口；各平台的实际配置由其所有者仓库或平台配置面维护。配置管理视图聚合来源路径、版本/摘要、目标资产、敏感级别、依赖、备份回执、最近部署/漂移/回滚证据；不复制私钥、令牌或整机秘密配置，不接管 OMO 等既有调度器，不另造机器清单或周期写者。

配置按“声明、凭据引用、目标机实测、分发回执”四面记录：目标声明只保存受审配置源与版本；秘密材料单独存于本机钥匙串或经批准的秘密管理边界，清单只记录凭据 ID/owner/轮换与恢复责任；目标机回报当前版本/摘要及服务运行事实；部署记录包含变更人、批准范围、候选差异、目标、时间、结果和回滚证据。读不到、陈旧和真实漂移必须分开呈现，不能因一次观察失败自动覆盖目标机。

| 层 | 事实源/执行方 | 职责边界 |
|---|---|---|
| 资产与服务登记 | Fleet Ops `inventory/hosts.toml` 与现有 endpoint/port 登记 | 稳定资产/服务 ID、站点、负责人、职责标签、配置源、依赖和验收方法；生成访问名与消费投影。 |
| 配置内容 | 按平台归属的代码仓/平台配置 | 不另复制成中心版；Linux 先复用现有 Ansible，macOS 使用已审阅脚本与 launchd 配置，PVE/NAS/路由器/云平台走各自受控接口。 |
| 凭据与账号 | 各平台身份源及本地受控秘密存储 | 人员、机器、服务运行身份分开；为人建立具名账号和恢复方式，平台组/ACL/Tailnet 组分别映射，不共用密码或私钥。 |
| 备份与恢复 | 现有配置归档、NAS/PBS 等备份目标及其作业 | 中心登记备份位置、时间、哈希、保留与恢复回执；备份文件与来源至少跨独立故障域，并以实际恢复证明可用。 |
| 分发与漂移 | 平台适配器 + 现有 Fleet Ops/M4 周期 | 先只读采集/差异预览，再按单机 canary、分批和维护窗应用；重用唯一正式周期和状态写方，不创建第二 scheduler。 |
| Tailscale 网络入口 | Grants、MagicDNS/Split DNS、Services、Apps | 提供受控身份、解析和网络转发；不保存主机期望配置，不代替备份、配置分发、应用健康监控或任务调度。 |

**Services 与 Apps 不是同一类入口。**Tailscale Services 用于给 Tailnet 内可迁移的 TCP 服务提供稳定服务身份/TailVIP；适合在访问策略收敛后试点一个只读中枢 HTTPS 入口。它当前不能承载 CoreDNS 的 UDP 53 服务，也不能因入口可连就推断后端业务健康。CoreDNS 继续按现有 UDP/TCP 53、Split DNS 和客户端授权单独管理。Apps 页面对应 App Connector：由专用 Linux 节点按明确域名路由至 SaaS、自建或云上应用；只在存在真实域名访问/固定出口需求时按应用启用，需核对同 IP 共享影响、实际出口、允许与拒绝、Connector 离线及冗余路径。Apps 不用来发布本体系自己的 TCP 管理服务。官方说明和限制见 [Tailscale Services](https://tailscale.com/docs/features/tailscale-services)、[App Connectors](https://tailscale.com/docs/features/app-connectors) 与 [Grants/访问控制](https://tailscale.com/docs/features/access-control)。

**统一授权模型**分三种主体：人员组（管理员、运维、只读审计、服务使用者）、设备安全标签（hub、network、storage、compute 等）和业务职责标签（可多值且只用于分类）。通过 Tailnet Grants 显式连接人员/设备到服务端口；按机器平台权限另配 Linux sudoers、macOS admin/sudo、PVE ACL、NAS Web/SMB ACL、云 IAM。任何 tag/组调整先以完整现役策略和成员清单生成影响表，验证旧管理入口仍可用及未授权路径拒绝，再分批提交。现有记录仍显示 Services/App Connectors 未发布，policy 只读快照不包含完整人员 roster/设备引用关系；不能据旧快照直接写策略或宣称最小权限。

网络兜底需保持多路径而非把所有管理都压到 Tailnet：站点内保留经实测的 LAN/控制台恢复路径，异地用 Tailnet，关键入口另有现场/带外恢复办法。Tailnet 与 LAN 若共用同一电源、交换机、路由器或 WAN，不能计作独立故障域；Services/App Connector 也不能解决失去所有上游后的访问问题。配置中心每个关键配置都要登记独立恢复入口及最后一次恢复演练，而非只登记“有备份”。

**实施阶段与准入：**

1. 盘清每个配置域的唯一 owner/source、机器/服务身份、账号组、秘密引用、备份故障域和现场恢复方式；清单只能产生一个可判定 owner。
2. 先发布只读配置目录和漂移页，接入现有资产、服务登记和 Fleet Ops 观测；标清时间戳、读取状态与来源，不改机器。
3. 补配置归档完整性、秘密排除和抽样恢复演练；特别先核 NAS 作业、PVE/宿主配置和 Studio Model/TimeMachine 边界。Model 盘以 APFS UUID 登记；现已在 128G Studio 的外盘 MLX 真实推理通过，但原生 oMLX 当前模型目录仍指内置盘，Time Machine 尚无 destination，二者不可误标完成。
4. 先选一个可回退 Linux 节点做 Ansible check/diff 与小范围配置分发，验证重试幂等、失败停止、备份恢复和新旧管理链路；之后再扩 macOS、PVE、NAS、云和网络设备。
5. Tailnet 先审计 groups/tagOwners/grants 与全量用户/设备，再做一项内部只读 TCP Services 试点；Apps 独立选择一个确有需要的域名应用。两者分别验证设备身份、授权客户端成功、未授权客户端拒绝、真实依赖健康、节点/Connector 故障和撤销回滚。服务发布若不能证明策略最小范围，保持现有 DNS/HTTPS/SSH 入口，不上线新服务。
6. 将配置变更、备份/恢复、Tailnet 策略、服务健康与任务执行回执关联到稳定资产/服务/任务 ID，接入既有 HawkUI/SwiftBar 投影和告警流程；所有周期由现有 owner 接入唯一正式采集链。

**本节为架构决策与分阶段计划，不表示配置中心、Services 或 Apps 已落地。**截至本节撰写，本轮未修改生产 Tailnet、机器账号、配置或网络设备；实施仍受相应 owner、策略只读入口和恢复路径验收约束。

### 2026-12-06 18:40 CST MBP 对网络中枢与 128G Studio 的严格 SSH 现读

在 MBP 以批处理 SSH、严格 HostKey 和显式 `ops` 用户分别连接 A `100.111.221.105` 与 B `100.127.82.84`：两端 `tailscaled` 与 `work-agent-dns-pilot.service` 均 active；A `nginx.service` inactive，B active。两台 `enp171s0` 当前 UP，`enp170s0` 为 DOWN/NO-CARRIER，`wlo1` 均 DOWN；两边默认路由都经 `192.168.77.1` 的 `enp171s0`。因此 A/B 当前管理可达、DNS 服务活着，但没有第二条物理上联，也不能把 Tailscale 计为独立 WAN 冗余。

以既有 MagicDNS SSH 别名严格连接 128G Studio `unit-mac-04`：`/Volumes/Model` 按 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载，容量 2.0 TB；`tmutil destinationinfo` 返回 `No destinations configured`；oMLX `model.model_dirs` 当前只有内置路径 `/Users/xiamingxing/.local/share/work-agent/models`。Model 盘仍未接入原生 oMLX 模型目录，Time Machine 目标仍未配置。本次均为只读现读，没有改网络、挂载、服务、模型或备份设置。

### 2026-12-06 18:43 CST Tailscale Services/App Connector 试点准入现读

从 MBP 只读采样，当前本机 `mobile-mac-01.starling-lungfish.ts.net` 的 Tailscale `BackendState=Running`、Online=true，24 个 peers；`tailscale serve status` 返回 `No serve config`。分别以严格 SSH 读取 A/B：两台 Tailscale 均为 1.104.7，A `unit-ops-01` Online、标签 `tag:ops`，B `unit-net-01` Online、标签 `tag:net`；两台 `tailscale service list` 都是 `No Tailscale Services are available to this node`，`tailscale serve status --json` 都为 `{}`。所以客户端版本和 tag-based identity 满足 Tailscale Services 的基础主机要求，但服务尚未定义、配置或发布。此检查没有读取 Tailnet 全局 policy、grants/tagOwners 或 approval 状态，也没有证明 Service 可被授权客户端访问。

按 Tailscale 官方现行说明，Service 要先由管理面定义资源和 TCP endpoint，再由 tag 身份节点配置/advertise；无自动批准策略时需 Owner/Admin/Network admin 审批。Service 是 TCP 入口，UDP 仅有需要 Linux OS 配置的 L3 endpoint 例外；因此不能拿它替代 CoreDNS UDP 53 / Split DNS。Service host 可以有一个或多个后端；上线前仍需确认其 host 选择/故障切换语义、真正的健康契约和依赖端点，不能把稳定 TailVIP 当成业务健康证明。App Connector 是 Linux 路由节点，要求 IP forwarding、策略标签和明确的域名清单；多个 FQDN 共用已路由 IP 时可能一起被导入，失去全部可用 Connector 会导致解析/路由失败。只有对应应用确有固定出口或域名路由需求时才启用，不把它当作内部服务发布。

本次只做只读版本/标签/端点检查；未修改 Tailnet policy、服务定义、批准策略、节点配置或 DNS。下一步先通过现有只读 observer 或获准 admin policy 入口读取完整 `groups`、`tagOwners`、`grants`、全量设备 tag 和 Services/Apps 清单；对一个低风险只读 HTTPS 服务做影响评估和最小 grant，再由管理员审批小范围试点。官方资料：[Tailscale Services](https://tailscale.com/docs/features/tailscale-services)、[App Connectors](https://tailscale.com/docs/features/app-connectors)、[Grants](https://tailscale.com/docs/features/access-control/grants)。

### 2026-12-06 18:45 CST Tailscale 只读 observer 新鲜度复核

从 MBP 经严格 HostKey SSH 只读复核 A `unit-ops-01`：`work-agent-tailnet-observer.timer` 为 active，oneshot 最近一次结果 `Result=success`、退出码 0、启动时间 18:45:05 CST；`latest.json` 状态 `ok`，`checked_at=18:45:10 CST`、`fresh_until=19:15:10 CST`。摘要为 27 台设备、27 authorized、26 connected、25 grants、0 ACL、1 条 split-DNS、0 Services、0 App Connector，各摘要 digest 与上次一致。

该 observer 的 `latest.json` 只保留摘要计数、哈希与时间，不含 groups/tagOwners/grants 规则正文、设备 tag 与授权规则的映射，也不含 Apps 域名和连接器关联明细。因此 observer 在线且新鲜不代表可以判断改标签/改 grant 的影响面；仍需已批准的完整只读策略读取面。此次未手动重跑 observer，未改 Tailnet 策略、节点、DNS 或服务。

### 2026-12-06 18:45 CST 配置中心首批配置域映射与准入契约

为避免配置中心再形成一套内容型 SSOT，第一版只登记“谁拥有、在哪里、怎么核对、怎么恢复”，不存完整配置正文，也不自动分发。源映射以当前仓库治理说明为依据；不确定项保持 `UNVERIFIED`，不能因文件路径存在就宣称配置有效。

| 配置域 | 权威内容/事实来源 | 配置控制面第一阶段保存 | 第一阶段明确不做 |
|---|---|---|---|
| 资产、端点、卷 | Fleet Ops `inventory/hosts.toml`；本仓 `config/assets.json` 仅负责授权范围/跨域引用；生成文件均为投影 | `asset_id`、`service_id`、来源仓/相对路径、责任 owner、更新时间、读取状态、来源版本/摘要 | 复制机器清单；手改生成 inventory/ports/SSH 文件 |
| 端口语义与跨域关系 | Fleet Ops 为端口事实源；本仓 `config/ports.json` 只保留域语义、转发和消歧 | 来源行/稳定 ID 的引用、消费方、经审计的语义差异与责任人 | 新建第二份可写端口台账 |
| OMO 任务与调度 | Workspace 正式 Broker/Ledger；`work-agent` 工程边界明确不建 dispatcher 或生产任务库 | 任务/变更的外键 ID、回执链接、时间和状态来源 | 将运维计划写成第二任务状态源或新增 scheduler |
| Linux 主机配置 | 对应平台配置仓及已有 Ansible role/playbook；目标机器实测作为观测面 | 源仓提交、目标选择器、Ansible check/diff 回执、目标摘要、失败/回滚引用 | 未做 diff、备份和恢复验证时批量 apply |
| macOS 配置和后台服务 | 各产品代码仓/受审发布物；目标机 LaunchDaemon/LaunchAgent 实际加载态 | 发布物版本、目标机、launchd label 与观察证据、恢复步骤引用 | 仅凭 plist 文件存在判为运行；借用 GUI 登录态作为唯一管理前提 |
| PVE、NAS、路由器、云平台 | 各平台自身配置/管理面；平台专属恢复入口 | 管理身份引用、只读查询/导出回执、配置备份 ID、平台回滚步骤及最近恢复演练 | 共用 Linux Ansible 语义；把浏览器导出文件或旧快照当现态 |
| 秘密与账号 | Keychain/获批秘密存储、平台身份源和逐机账号授权 | 仅保存 secret reference、owner、权限范围、轮换/撤销与恢复责任 | 保存秘密值、口令、私钥、API token 或能重建秘密的明文副本 |
| 网络与 Tailscale | 路由器运行配置、Fleet Ops 网络观察；Tailscale 官方 policy/DNS/Services/App Connector 控制面 | 域名/Service/App 身份、端点引用、授权矩阵版本、允许/拒绝/撤销验收回执 | 把 TailVIP、DNS 或 Connector 当配置分发系统或独立 WAN |
| 存储、模型与备份 | Fleet Ops 卷 UUID 登记；各存储/模型服务自己的配置源与备份任务 | 卷 UUID、角色、挂载/消费者引用、备份范围/最新回执/恢复回执 | 只按卷名或路径定位；将“卷已挂载”视为迁移或备份完成 |

**最小登记对象（只做引用与证据）**：`config_item_id`、`owner`、`domain`、`source_repo`、`source_path`、`source_revision`、`target_asset_ids`、`service_ids`、`sensitivity`、`secret_refs[]`、`dependency_ids[]`、`backup_policy_ref`、`restore_evidence_ref`、`observed_revision/hash`、`observed_at`、`observation_state`、`change_receipt_ref`、`rollback_ref`。状态至少区分 `MATCH`、`DRIFT`、`UNREADABLE`、`STALE`、`NOT_APPLICABLE`；观测失败不得变成 `MATCH`，缺失恢复证据不得默认为“可回滚”。字段正式化前由对应 SSOT owner 评审，不在本仓生成并维护一份平行实例数据库。

**配置变更的执行契约**：先获取经授权的来源 revision 与当前目标摘要 → 对比并展示精确变更 → 确认目标、影响范围、备份/恢复入口和维护窗口 → 单目标 dry-run/check → 人工批准后才 apply → 用第二种独立读法核对实际目标与服务行为 → 写入含目标、revision/hash、退出状态、操作者、时间和 rollback reference 的回执 → 若状态未知则停止并先对账，禁止盲目重试。密钥仅按目标最小权限注入，不经过 shell argv、日志、回执或普通备份归档。

**首批落地顺序据此收窄为**：

1. 先由 Fleet Ops owner 在安全整合其当前并行工作树后，提供现役 `hosts.toml` / health-contract 读取接口；此处已记录有 67 个端点、但仅 3 个健康契约，目录接入不能伪装成已完成健康治理。
2. 只读归并上述来源指针，按配置域标记 owner 与 `UNVERIFIED` 缺口；只登记一个样例变更，不把 secrets 内容拉到中心。
3. 完成中心目录导出/快照备份，并在与生产不同的故障域恢复一份；未完成恢复演练前不授予中心写权限。
4. 用现有 Ansible 对一台低影响 Linux 目标做 check/diff 与 dry-run；真实 apply 需候选经过代码审查、节点恢复路径验证和具体维护授权，随后按上述回执契约验收。
5. 只有在只读观测与回执链稳定后，再评估将一个内部 TCP Service 接入 Tailnet；Apps/App Connector 仍须对应一个真实的域名路由需求，不能为了“用上功能”而创建。

**本节为配置目录的边界和接入契约，不表示已建目录服务、schema、适配器或自动分发能力。**本轮只更新设计资料，未写 Fleet Ops/Workspace SSOT、未触发生产部署、未更改 Tailnet 或节点配置。

### 2026-12-06 19:05 CST Tailscale 管理台策略与资源面只读复核

在 MBP 已登录的 Tailscale 管理台只读查看 Definitions、General access rules、Apps、Services 与 DNS 页面，没有编辑或保存策略。当前 tailnet 显示：没有 user-defined groups；内置 autogroup 中 `member=1`、`owner=1`、`admin=1`，`it-admin`、`network-admin`、`billing-admin`、`device-admin`、`auditor` 均为 0。存在 10 种 tag 定义，owner 均为 `autogroup:admin`：`MBP`、`hub`、`ops`、`net`、`hv`、`inference`、`storage`、`worker`、`client-limited`、`unit-ops-pilot`。管理台可见 25 条 Grants；其中有 `autogroup:admin → All users and devices + autogroup:internet / All ports and protocols`，另有按 tag 分区的 24 条规则，以及先前添加的 M6 `100.64.110.118 → i9 100.99.19.109 / tcp:443` 受限规则。不能只看规则数量就得出整体安全结论：需结合完整源/目标设备集合、tag 分配、Tailscale SSH 策略、服务监听与实测允许/拒绝矩阵。

Apps 页显示尚无 App Connector；Services 页显示尚无已发布 Service。DNS 页显示 MagicDNS `100.100.100.100` 已开，Tailnet 名为 `starling-lungfish.ts.net`；`remote.svc.unit.internal` Split DNS 发送至 `100.127.82.84` 和 `100.111.221.105`；Global nameserver Override 关闭，Search Domain 为 tailnet 域；HTTPS certificates 已启用。该设置可以提供 Tailnet 内机器名解析和私有服务域名解析，但不能让动态 LAN DHCP 地址成为稳定身份，也不能单独形成独立 WAN 冗余。

**账号分组建议**：先保留现有 Owner 管理身份，暂不添加新人员或改变 ACL。角色模型分为 `fleet-owners`（Owner/策略变更与恢复）、`fleet-operators`（设备运维但不管理 Tailnet 策略）、`fleet-auditors`（只读审计）、`fleet-service-users`（指定服务消费者）；每人使用个人身份，自动化使用独立的短生命周期/可撤销身份或设备标签，不共享个人账号。Tailscale 人员组只承载人的身份授权；设备职能用 tags，OS/PVE/NAS 的本机账号另按平台最小权限分组，不混成同一目录。由于当前 Owner/管理员均为 1 人且没有自定义组，先完善离线 break-glass 和策略回滚导出，再小范围验证人组授权；不要把 `autogroup:admin → all` 误认为普通日常操作权限，也不要先删该规则造成 Owner 锁出风险。

**当前操作建议**：`Services` 只选一个低影响、内部 HTTPS 管理入口做发现/审批/节点健康与接管试点；DNS/UDP CoreDNS 继续由当前 Split DNS 解析器承载。`Apps/App Connector` 当前没有已确认的第三方 SaaS 域名路由需求，先保持未配置。服务入口不代替配置分发、备份、调度、ACL 管理或身份系统。策略 GitOps/API 自动化也先只做只读导出和差异摘要；完整策略与访问矩阵评审、ACL 测试和回滚材料通过后，才申请修改规则。

本轮只读管理台观察于 2026-12-06 19:05 CST；没有改 users/groups/tags/grants/DNS、没有创建 Apps/Services，也没有读取或保存 API 凭据。

### 2026-12-06 19:05 CST 全体系配置控制面决策与实施路线

#### 决策

需要建设“配置控制面”，但采用**联邦式控制面**：统一索引配置在哪里、谁负责、适用于哪些机器、当前是否漂移、如何审批和恢复；实际配置正文仍归各自源仓/平台，变更由对应原生工具执行。它是 Fleet Ops 资产与服务登记、Workspace OMO 任务/审批、各平台配置源和 Tailscale 控制面之间的**引用与执行衔接层**，不建第二份机器清单、配置内容库、秘密库、任务账或调度器。

配置控制面首期只读。未经来源 owner 同意，不向 Fleet Ops、Workspace、Tailscale 或目标机写入新 schema/适配器；先确认各仓在途改动已由 owner 整合，再确定实现归属。未来如果需要可视化入口，优先把只读状态和变更回执接到既有 HawkUI/Fleet Ops；正式任务继续由 OMO Broker/Ledger 管理。远程执行开关维持关闭，先让审计和恢复链形成证据。

#### 中枢职责与依赖

| 中枢 | 事实源/运行主体 | 首要职责 | 依赖与恢复边界 |
|---|---|---|---|
| 网络 | 路由器控制面、Tailscale 管理面；A `unit-ops-01` 与 B `unit-net-01` 承载内部解析/入口 | 稳定名称、访问策略、DNS、TLS、入口与物理链路健康 | Tailnet 与 LAN 若走同一站点 WAN，不算独立路径；A/B DNS resolver 不代表业务后端双活；路由器/WAN 需现场恢复方案 |
| 运维/配置观察 | Fleet Ops；家庭 `control-01` 与单位 M4 `unit-mac-03` 负责各自观察域 | 资产/服务状态、漂移、事件、维护回执和只读配置目录 | 不持有正式任务状态；采集端不能依赖单一 GUI LaunchAgent；observer 故障必须显式变成 stale/unreadable |
| 配置变更 | 各源仓与平台原生配置面；变更任务引用 OMO Broker/Ledger | diff、目标选择、审批、单点 apply、独立读回、回滚回执 | 控制面不保存秘密；不做无审阅批量分发；观测与执行身份分离 |
| 任务/调度 | Workspace OMO Broker/Ledger | 准入、派工、重试、结果裁决与扩缩容任务 | Fleet Ops 监测任务执行所需机器/服务，不另建 scheduler/dispatcher |
| 存储/备份 | NAS、PVE/PBS、各平台备份原生配置；卷角色由 Fleet Ops UUID 登记 | 副本、容量、保留、恢复演练 | NAS RAID 不是备份；运行服务不是作业成功；恢复需落到隔离目标并验证内容 |
| 记忆/知识 | Respire/KOS/Funes 及各自权威仓、数据域 | 摄入、索引、召回、出处与权限边界 | 不创建新的统一记忆数据库；配置中心只登记服务、来源、授权与健康引用 |
| 推理/Model | 128G Studio `unit-mac-04` 与既有 MLX/oMLX 配置源 | 模型根、运行服务、鉴权和推理验收 | Model SSD 已物理在 128G Studio；外盘 MLX/LiteLLM 与原生 oMLX 分开验收；当前原生 oMLX 仍用内置模型目录 |

#### 配置控制面的最小闭环

1. **发现/登记**：以 `asset_id`、`service_id` 和配置来源稳定引用为键；记录 owner、来源仓/路径/版本、适用目标、依赖、敏感等级、秘密引用、备份与恢复引用。资产/服务定义只从 Fleet Ops 读取，任务只存 OMO ID。
2. **观察/对账**：周期只读采集目标实际摘要、服务健康、身份与时间戳；使用 `MATCH / DRIFT / UNREADABLE / STALE / NOT_APPLICABLE`。读不到不得当作一致；陈旧状态不能显示为正常。
3. **提出变更**：在 OMO 建立正式变更任务，绑定来源 revision、目标集合、依赖影响、精确 diff、维护窗口、备份/恢复方案和回滚命令。当前 CLI/HawkUI 不执行生产写操作。
4. **小范围执行**：由目标平台原生工具做 check/dry-run；经负责人批准后只改一个低影响目标。每次只使用短时、目标限定凭据；凭据不进 argv、日志、Git 或回执。
5. **独立验收/恢复**：执行身份与读回观察身份分离；用另一种机制验证配置、端口、TLS/授权正反向、业务行为和重启恢复。失败/未知即停止，回滚后也要独立核验。
6. **收敛后扩展**：单节点稳定观察后再扩同角色批次；跨故障域恢复演练和撤销测试通过前，不授予中心批量写权限。

#### 账号分组实施模型

逻辑角色保持 `fleet-recovery-admins`、`fleet-system-admins`、`fleet-operators`、`fleet-auditors`；`fleet-service-users` 仅指每服务独立运行身份，不是人类登录组。将逻辑角色逐个平台映射为 Tailscale group/grant、Linux 本地组/sudoers、macOS admin/服务账号、PVE realm/ACL、NAS shell/应用/SMB ACL、云 IAM role。相同名字不构成权限继承，也不自动开通权限。每项授权须能回答“谁、以何身份、对哪个目标、能做什么、如何撤销、谁可恢复”。

实施顺序：先导出权威 Tailnet roster/policy 和平台账号实读 → 确认第二名真实、独立的恢复 Owner 与 MFA 渠道 → 建逻辑矩阵及每平台允许/拒绝/撤销用例 → 选一个非关键节点建立新的具名身份并保留旧入口 → 观察期与恢复演练 → 才逐批收窄旧权限。现存 `autogroup:admin` 广域规则在完成访问映射和锁出恢复演练前不删除；不猜测成员，不共享个人账号，不把设备 tag 当人员组。

#### Tailscale 的定位与启用顺序

- **当前启用的能力**：MagicDNS 做设备名解析；Split DNS `remote.svc.unit.internal` 指向 A/B CoreDNS；HTTPS certificates 提供受信域名证书候选；Grants 管理最小网络访问。地址稳定性以 Tailnet 设备身份/名称为主，LAN DHCP 仅作现场路径，不把某个网卡 IP 当唯一机器身份。
- **Services**：用于经验证的内部 **TCP** 服务稳定入口与 active-passive 主机切换，不能承载 CoreDNS UDP 53，也不会自动检查应用 readiness。先修复 A/B 同契约 HTTPS 入口、来源授权、标准 TLS、health/readiness 与告警，再选一个低风险服务试点；完成首节点失效、接管、恢复回切和撤销后才扩大。当前 Services 数量为 0，暂不为了“用上功能”发布资源。
- **Apps/App Connector**：只在确有某个 SaaS/私网域名需从 Tailnet 路由，且域名清单、DNS 解析路径、出口身份、日志/故障责任明确时启用。当前没有确认的目标应用，保持 0 Connector。
- **独立网络兜底**：Tailnet 是安全管理覆盖层，不是独立 WAN。A/B、Bot、i9 的当前物理网络仍以单位 `.77.1` 为共同故障域；第二网卡只有连接到独立交换机/上游/供电并通过断主链路、DNS、SSH、新会话、重启、回切实测后，才可登记为备用。
- **权限变更**：先完整读取现役成员、设备、tagOwners、Grants、Tailscale SSH 和 Services/App 规则，再逐条建矩阵；任何 ACL/Tailscale SSH 写入都需要策略前像、validate、双会话恢复路径和明确变更任务。策略 API 只读 observer 不能代替授权写入。

#### 交付批次与验收门

| 批次 | 交付内容 | 验收门；未通过时保持状态 |
|---|---|---|
| A. 事实与恢复底图 | Fleet Ops 来源指针、现役设备/成员/组、服务与接口故障域；配置源清单；恢复入口清单 | 来源 owner/机器归属可追溯；读不到/过期显式呈现；第二恢复路径实连 |
| B. 只读目录与观察 | 配置引用 schema、只读 adapter、差异/新鲜度状态、observer 失效告警 | 一台 Linux、一台 Mac、一个网络服务、一项存储/备份服务的状态与来源可独立对账；凭据/秘密值零泄漏；恢复目录快照成功 |
| C. 身份治理 | 真实 roster、逻辑组到平台权限映射、Owner/recovery 演练、PVE/Linux/Mac 逐批身份准入 | 正向/负向/撤销都通过；新身份独立登录；旧身份尚未提前撤销；break-glass 真实可用 |
| D. 变更回执 | OMO 任务引用、diff/check、人工批准、单目标原生 apply、独立读回与回滚记录 | 成功和失败两种路径均实测；任务 ID、实际 revision、目标摘要和 rollback ref 可对账；默认执行仍关闭 |
| E. 网络与 Tailscale 服务 | A/B 业务等价、受信 TLS、真实健康切换；再试一个 TCP Tailscale Service | 新 DNS/HTTPS 会话可达、未授权请求仍拒绝、故障接管/恢复回切成功；CoreDNS UDP 继续由 split DNS；App Connector 必须有真实业务需求 |
| F. 存储/记忆/Model | NAS/PBS 小样本备份与隔离恢复；记忆服务来源/权限和召回健康；Model 原生/外盘分别验收 | 备份可还原、数据分级未越域；128G Model 卷按 UUID 挂载、实际目标模型推理通过并完成冷启动；Time Machine 目的地按原决定另行等维护窗口 |
| G. 全舰队扩展 | 对所有 active 机器分角色批次纳管、维护/恢复窗口与失败回执 | 每个适用节点都有身份、管理路径、服务/配置来源、备份/恢复和网络检查回执；不可达与不适用明确分桶，不以数量或 HTTP 200 代替验收 |

**当前真实起点**：配置控制面尚无服务、schema 或分发适配器；Tailnet 自定义人组 0、Apps 0、Services 0；现役 split DNS 与 MagicDNS 在用。账号与 ACL 不做全面写入的前置是完整成员/设备映射和第二独立恢复 Owner；网络 HA 前置是独立上游及 A/B 业务健康契约；存储/记忆/Model 的扩大操作以前置备份与冷启动验收为门。优先顺序因此为 **A 事实/恢复底图 → B 只读目录 → C 身份组与恢复 → D 单目标变更回执 → E 服务入口 → F 数据/Model 恢复 → G 全舰队推广**。

本路线图将配置中心视为待实施控制能力，不宣称该控制面已经部署；本次仅补充决策与分批验收路线，没有变更生产服务、账号、Tailnet、磁盘或配置分发。

### 2026-12-06 19:13 CST 断网恢复顺序与 Tailscale 服务能力边界

#### 故障时的管理入口顺序

| 故障 | 仍可用的入口 | 不能假设的事 | 恢复/验收判据 |
|---|---|---|---|
| 单节点主网卡或网线故障 | 同机第二物理接口（仅当已接独立上游）→ Tailnet → 现场控制台 | 同一交换机/路由器的第二个口不是独立上游；Tailnet 在线状态不代表新会话一定可用 | 主接口断开后新 SSH 会话、DNS 与目标管理 API 成功；恢复主接口后默认路由回切且无双路由冲突 |
| `.77.1` 路由器、交换机或站点 WAN 故障 | 连接到独立 CPE/蜂窝热点的第二链路 → Tailnet；本地现场控制台 | LAN + Tailnet 都可能同时断；两台 DNS 在不同机器上不代表能跨站点解析 | 断主上游时仍可从外部建立新的 Tailnet/SSH 会话；恢复/重启/回切通过，并记录中断时长 |
| A 或 B 单节点故障 | 对端 CoreDNS 与现有 split DNS 配置；HTTPS 业务端由已验收的备用后端承接 | DNS 两端都在同一站点 WAN 下，不能承担 WAN 故障；DNS 可解析不等于 HTTPS 后端健康 | 分别停 A、停 B，验证 UDP/TCP DNS、新 HTTPS TLS/应用 readiness、恢复后回切；已有连接与新会话分开观察 |
| 身份/策略锁出或 Tailnet 控制面暂不可用 | 已验证的 LAN SSH 与现场管理员/物理控制台；独立 Owner 恢复账号 | 不能把一份 Tailnet 登录、同一 MFA 设备或同一台管理 Mac 当作独立恢复路径 | 第二具名 Owner 可独立登录；从非主工作站验证 SSH/控制台恢复并完成一次授权撤销演练 |
| 中枢主机重启/崩溃 | 每个节点的本机开机服务、持久化配置/备份、独立管理路径 | 单个运维中枢不是所有节点开机的依赖；不能让恢复中枢必须先经其自身服务上线 | 冷启动后网络、SSH、Tailscale、关键服务按顺序自动恢复；恢复流程能在中枢不可用时执行 |

#### 目标链路分层

1. **身份与名称层**：Tailnet 设备身份 + MagicDNS 用于稳定管理寻址；LAN 地址仅作现场局部路径，不作为唯一身份。Split DNS 两台解析器分散故障，但须再消除共同上游故障域。
2. **物理承载层**：关键管理节点至少有一条不同 WAN/上游的备用接入。备用上游建议独立 CPE/蜂窝数据；物理上分开供电/接入条件可行时再补。第二网卡、Wi‑Fi profile 或 Tailscale 节点列表本身都不算已实现冗余。
3. **服务入口层**：Tailscale Service 为 Tailnet 内 TCP 服务提供稳定 `svc`/MagicDNS/TailVIP 入口，让多个带 tag 的主机广告同一个服务，适合低风险 HTTPS 运维入口试点。官方当前文档标注标准 endpoint 为 TCP；另有 Linux 专用 Layer 3 endpoint 可承载 UDP，但需要额外 OS 网络配置，所以 CoreDNS UDP/TCP 53 继续留在现有 CoreDNS/Split DNS 路径，本次不把它塞进 Service。Service host 必须是 tag identity；管理员需审批广告或显式配置 auto-approval。Service 的 `Connected` 只说明至少一个 host 正在广告，不等于应用 readiness 或后端依赖已通过；读数和 drain/恢复演练仍由 Fleet Ops 监测。停机前按官方方法 drain，再改/移除 host。
4. **应用路由层**：Tailscale App Connector 将明确的 SaaS/私有 FQDN 流量经 Linux connector 转发，可为同一应用部署多个 connector 并按 Tailnet route-selection 选择；每个域名、DNS、出口 IP allowlist、route acceptance 和服务所有者必须先登记。它用于应用流量路由，不是内部 DNS 服务目录、反向代理或 WAN 备援；connector 故障且无健康替代时访问会失败。
5. **运营记录层**：机器/端口/服务仍在 Fleet Ops 单一资产登记，任务/审批仍在 OMO Broker/Ledger；HawkUI/SwiftBar 只显示这些权威状态。配置中心留来源引用、版本摘要、漂移、备份/恢复和变更回执，第一阶段不写机器、不保存秘密、不接管调度。

#### 采用 Tailscale 能力的准入

- **近期先做 Service pilot**：候选限定为网络中枢已有 TLS 的只读运维 HTTPS 状态端点，先确认 A/B 上后端路径、证书/主机名、请求源 ACL 和 readiness 一致；为 `svc:ops-portal` 设专用 tag/grant，双节点各广告一个 host。管理员先手动批准，先不启用自动批准。做允许/拒绝、单 host drain、剩余 host 新会话、应用故障但代理活着、恢复/撤销的演练。当前浏览器管理入口无法读取最新策略、完整 roster/owner 也未齐，因此本轮不创建该 Service 或写策略。
- **暂缓 App Connector**：先从服务登记/实际工作流确定一个明确痛点（例如一组必须经单位固定出口的 SaaS 域名）。若没有特定域名访问、出口 IP allowlist 或网络边界需求，保持 0 connector。若批准试点，两个 connector 分在不同物理上游/故障域，并核验域名全集、学习到的 A/AAAA 路由、客户端 accept-routes、最小 grant、双 connector 故障切换与撤销。Tailscale 官方指出可为同一应用配置多个 connector，并由 route selection 选可用路径；这仍不会替代物理 WAN 备援。
- **HTTP/HTTPS 静态入口与 HA 分开**：HTTPS 成功、MagicDNS 名称可解析、Tailnet Service 有 host，都不能单独证明服务可用；验收同时读取真实应用 readiness 和依赖状态，并做 host drain/后端停止试验。

官方能力参考： [Tailscale Services](https://tailscale.com/docs/features/tailscale-services)（Service 命名入口、host tag、审批、drain 与端点层次）；[How app connectors work](https://tailscale.com/docs/features/app-connectors)（域名路由、多个 connector 与故障语义）；[App connector best practices](https://tailscale.com/docs/reference/best-practices/app-connectors)（DNS/路由选择与准入）。以上是能力边界，不代表已在本 Tailnet 启用。

### 2026-12-06 19:06 CST 网络中枢与正式运维账即时复核

MBP 经 `unit-mac-03` 的固定 HostKey SSH alias，在 Fleet Ops 权威工作树以现役离线入口只读运行 `maintenance_check.py --summary` 与 `service_health.py --trust-dir ~/.local/state/fleet-ops/service-health-trust`。维护账仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0`、`inventory=OK`、`snapshot=FRESH`。A/B 两个 CoreDNS 的 address、UDP、TCP 均 `PASS`；B 运维 HTTPS 的 address、TLS expiry、HTTPS、liveness、readiness 均 `PASS`。这是当前路径健康，不代表业务后端故障接管、站点上游冗余或 37 项全舰队验收通过。

对 A `unit-ops-01` 与 B `unit-net-01` 使用各自已登记的 Tailnet 固定 HostKey、显式 `ops` 身份只读检查接口/默认路由/服务：两台仅 `enp171s0` 有 carrier，`enp170s0` 为 `NO-CARRIER`，`wlo1` 均 DOWN；默认路由分别为 A 静态经 `192.168.77.1`、B DHCP 经同一 `192.168.77.1`。A/B 的 `tailscaled` 和 CoreDNS pilot 均 active；B Nginx active，A 通用 Nginx inactive（A 的独立 standby HTTPS 服务不由此命令覆盖）。因此眼下两节点的物理出口仍共用同一个网关/上游，没有第二条可验收的现场链路。首次用旧别名访问因未匹配 HostKey 失败，未绕过验证；随后改用已知 Tailnet IP 与固定 HostKey 后成功。

没有改网络、账号、服务、路由或 Tailnet 策略。下一步不应在软件里伪造冗余：需现场为一台中枢接入独立上游并实测断主链路、SSH/Tailnet 新会话、DNS、恢复和回切；通过后滚动处理另一台。网络健康检查仍未接入正式周期，这是 Fleet Ops owner 的在途接线事项，本仓不另建调度器。

### 2026-12-06 19:08 CST 128G Studio Model 盘与原生 oMLX 再核对

MBP 通过 `unit-mac-04` 现有严格 SSH HostKey alias 只读查询：Model 卷仍是外置 APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，2.0 TB，已挂载。只读读取 `~/.omlx/settings.json` 的模型字段，`model_dir` 和 `model_dirs` 仍只有内置 `/Users/xiamingxing/.local/share/work-agent/models`，外置路径计数为 0。oMLX `127.0.0.1:8000/health` 返回 `status=healthy` 与 `default_model=MiniCPM5-1B-MLX`；这份 health 响应没有给出模型目录或 loaded 数，因此不能证明原生 oMLX 已读取外盘模型或完成真实推理。

本轮未读取 API key、未扫描/加载模型、未触发推理、未改配置或重启服务。实际尚未完成的是原生 oMLX 的外盘接入，而不是 SSD 的物理迁移/挂载。现有运维记录指出后台 LaunchDaemon 对可移动卷的 TCC 访问尚需在原生 macOS 隐私设置里授权；不得用修改 TCC 数据库或关闭保护机制绕过。取得用户在 128G Studio 本机授权后，才可继续做模型清单/哈希对账、单模型真实请求、服务身份权限复验、失败回滚及冷启动验收；Time Machine 目的地继续按“暂缓设置”决定保留不动。

### 2026-12-06 19:16 CST MBP→M4 运维摘要与 Tailnet 离线节点交叉核对

从 MBP 使用已登记的 `unit-mac-03` SSH alias（`StrictHostKeyChecking=yes`、固定 HostKeyAlias）连接运维观察端，远端执行 Fleet Ops 现役只读入口。`maintenance_check.py --summary` 返回 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。`service_health.py` 最新观测中 A/B CoreDNS 的 address/UDP/TCP 均 `PASS`，B 运维 HTTPS 的 address/HTTPS/TLS expiry/liveness/readiness 均 `PASS`。这是 19:16 左右的一次手工采样；摘要仍说明没有完整验收项 PASS，且该网络探针未接入正式周期，不能视为持续监控、上游冗余或故障接管通过。

MBP 本机 Tailscale CLI 返回 `BackendState=Running`、本机在线、24 个 peer 中 23 个在线、1 个离线。离线节点为 `home-mac-02`，Tailnet IP `100.65.44.118`；Fleet Ops `inventory/hosts.toml` 将其映射到 `embp2014`（家庭备用 MacBook Pro）并声明 `expected_offline=true`。因此该采样不应计作故障或意外离线；是否继续保留该设备作为有效备援仍需按其用途和维护窗口决定。

本次为只读复测，无生产配置或策略变化。MBP Fleet Ops checkout 当前落后 `origin/main` 68 提交且有多文件未提交改动；未在该工作树实施网络周期接线或覆盖改动。正式周期接入仍需权威仓 owner 安全整合后按既有 TODO 推进。


### 2026-12-06 19:20 CST 网络健康周期候选的基线与准入复核

只读刷新 Fleet Ops 的 `origin/main` 后，远端主线为 `7b77dcc`，旧候选 `codex/network-service-health-monitor` 仍在 `2abfed6`，相差 68 个提交。候选分支包含两个文件：`tools/cycle.sh` 调用 hook，以及新建的 `tools/network_service_monitor.py`；因此此前“hook 引用了未纳入交付的脚本”的缺口在候选工作树里已被补齐，但该分支仍没有完成审查要求的隔离行为覆盖。此前 `BLOCK / REQUEST_CHANGES` 的其他阻塞仍有效：告警触发/恢复与重复、观察器异常不误清警报、退役端点处理、私有原子快照等行为尚未由测试证明。

本轮只读确认了候选状态、当前远端基线及两个差异文件，没有触碰 Fleet Ops 脏主工作树，也没有重写候选 worktree。按当前会话的测试约束，本轮不新增或运行测试，故不在过时基线上移植代码、不接入正式周期、不安装或重启 M4 服务。正确后续顺序为：Fleet Ops owner 在最新主线建立独立 worktree → 重放最小接线 → 补齐隔离行为覆盖并由独立审查通过 → 静态检查 → 在 M4 staging 观察告警/恢复回执 → 维护窗单目标部署和回滚演练 → 更新 `maintenance_check.py` 的正式验收收据。

这条阻塞不改变其他中枢设计：配置中心仍是联邦控制视图，不复制资产/任务/秘密 SSOT；Tailscale Services 只作为有明确 TCP 服务契约的稳定入口候选，不能替代 UDP DNS 或独立 WAN；Apps Connector 仅在明确 SaaS/FQDN 出口路由需求后采用；网络恢复需要物理独立链路与断链演练。


### 2026-12-06 19:22 CST 网络中枢即时复测与状态变化

从 MBP 使用严格 SSH 连接权威观测端 `unit-mac-03`，只运行 Fleet Ops 已有 `tools/service_health.py` 和 `tools/maintenance_check.py --summary`，没有 `--output`，未写入运行态快照、告警或维护回执。实时观测中三个登记 endpoint 均 PASS：A/B CoreDNS 的 resolver 地址、权威 UDP 查询与 TCP 查询通过；B HTTPS 的 resolver 地址、TLS 证书有效性、HTTPS 响应、Nginx liveness/readiness 均通过。维护总账为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。

这次全 PASS 与蓝图中较早的 B DNS `DNS_ERROR`、B HTTPS `REQUEST_FAILED` 样本不同；不能把前一条历史故障样本覆盖掉，也不能仅凭一次新 PASS 推断它已自动恢复或故障原因已消除。它证明当前三端点可应答；仍没有周期采集、告警触发/恢复、后端失效接管或 WAN/物理链路演练的证据。健康周期候选的 review blocker 与“不部署”决定仍有效。


### 2026-12-06 19:24 CST Model 盘与 oMLX 配置路径复核

从 MBP 经严格 SSH 只读连接 `unit-mac-04`：console owner 是 `root`（loginwindow），`/Volumes/Model` 仍由 APFS UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载；oMLX 相关进程存在，回环 `/health` 返回 `{"status":"healthy"}`。在目标用户的 `~/.omlx/settings.json` 中，`model.model_dirs` 当前只有 `/Users/xiamingxing/.local/share/work-agent/models`，没有外置 Model 路径。Health 响应没有 loaded model / inference 字段，故本读数不证明外盘模型已加载或能推理。

复核仓内 `ops/studio/configure-omlx.py` 和 `ops/studio/install-backend.py`：工具具备 `--extra-model-dir`，并把本地默认模型根保留为第一项；`install-backend.py` 会创建用户域 LaunchAgent，并允许明确端口。现场 04 当前 oMLX 服务由系统域 LaunchDaemon 托管，因此这个仓内入口不能直接替换当前服务；同端口安装会冲突，盲改 `settings.json` 也可能不影响系统 daemon。若推进，应先读清系统 daemon 的 `ProgramArguments`、运行 UID、模型卷目录权限和实际守护入口，再在维护窗用不同端口建立非生产 canary；独立证明外盘模型发现、认证、非空推理、服务重启和卷缺失时的失败行为后，才评估切换。保留现有服务和内置模型根作为回滚路径。

本轮没有写配置、启动/停止服务、加载模型、修改卷权限或启动 Time Machine。外盘已有 MLX/LiteLLM 历史推理验收不等同于原生 oMLX 的验收。

### 2026-12-06 19:29 CST Tailnet observer 自动刷新与服务目录现读

从 MBP 使用严格 SSH HostKey 连接 A（`100.111.221.105`）只读检查 observer：`work-agent-tailnet-observer.timer` 为 active，15 分钟周期，19:15:01 触发并在 19:15:06 成功退出；下一次计划 19:30。快照写在 root 私有状态目录，目录权限 700、快照文件 600；`latest.json` 与 `last-good.json` 均为 `status=ok`，检查时间 19:15:06，fresh-until 19:45:06。观察器使用只读 Tailscale API 权限，没有写 Tailnet 策略或创建/发布资源。

本次脱敏摘要：授权设备 27、连接状态 26；Grants 25、旧 ACL 条目 0、Split DNS route 1；Tailnet Services 0、App Connector 定义/域名/路由/connector 选择均为 0。这里的 ACL 数量 0 不代表没有访问规则，因为当前策略使用 Grants。自动刷新和安全落盘已经有证据，但服务目录仍为空；观察器未输出完整人员组/成员映射，也不提供服务发布，因此账号分组与 Services/Apps 应用仍未完成配置。现阶段优先为有真实需求的 HTTPS 服务准备低风险 Service pilot；CoreDNS UDP/TCP 留在 Split DNS；没有明确 SaaS/FQDN 出口需求时不启用 App Connector。任何创建操作仍需先完成目标身份、策略全量复核与恢复路径验收。

按[Tailscale Services 官方说明](https://tailscale.com/docs/features/tailscale-services)，Service 需要在管理面定义资源、由使用 tag 身份的主机广告 TCP endpoint；`Connected` 只表示至少一个主机在广告，不替代应用 readiness。故可把它用作 Tailnet 内稳定的只读 HTTPS 运维入口，但不把它当 DNS UDP/TCP 代理或自动健康检查器。[App Connector 官方说明](https://tailscale.com/docs/features/app-connectors)将其定义为 Linux connector 按 FQDN 路由到 SaaS/私有应用；客户端需接收路由，多个 connector 的选择由 route-selection 决定。它可以承接“单位出口访问特定 SaaS/私有域名”的需求，不能替代内部服务目录、nginx 反向代理或 WAN 容错。按目前已知需求，Service 可以进入受控试点准备；App Connector 保持停用，待发现真实 FQDN/出口限制后再评估。

### 2026-12-06 19:37 CST 128G Studio oMLX 多启动项与 Model 盘运行关系复核

从 MBP 以既有严格 HostKey SSH 只读读取 128G Studio 的 `/Library/LaunchDaemons`、系统 launchd 状态、进程父子关系和 Model 盘目录权限。确认当前至少存在四个 oMLX 相关系统 LaunchDaemon：`com.local.work-agent.studio-omlx-headless`、`com.omlx.autostart`、`com.omlx.gateway`、`com.omlx.resident`；其中本机 headless 服务的 PID 10511 由 PID 1 托管，启动器 `run-local-omlx.py` 明确只接受内置模型根 `/Users/xiamingxing/.local/share/work-agent/models`，并绑定回环 8000。另有 PID 91112 的 gateway 子进程，其 Python/服务入口位于 `/Volumes/Model/omlx/gateway/venv`；Model 卷根及 `/Volumes/Model/omlx/gateway` 属于用户 `xiamingxing`。这证明外盘被独立 gateway 使用来运行其代码环境，不证明原生 headless oMLX 已发现外盘模型，也不证明有外盘推理。

本次没有读取 API key、模型内容或 SSH 私钥参数，没有启动/停止服务、读取秘密环境变量、改设置或触发推理。多个开机服务同时存在，且其中包含依赖 Model 卷的 gateway；因此不得直接覆盖 plist、原生配置或重启整组服务。下一步应先逐个确认四个 launchd 项的进程/端口/后端依赖与真实消费者，盘点外置模型目录的文件权限和完整性，再在非生产端口运行隔离 canary；原生 oMLX 外盘发现、认证推理、daemon 可读、外盘缺失保护和重启恢复通过后，才拟定逐项收敛方案。此机器级状态属 19:37 CST 瞬时观察，之后需要复测。

### 2026-12-06 19:40 CST 128G Studio oMLX LaunchDaemon 运行计数补读

再次只读 `launchctl print system/<label>` 与本机 TCP listener：四个 LaunchDaemon 当前均为 `running`。`com.local.work-agent.studio-omlx-headless` 当前 PID 10511、`runs=1`、从未退出，监听 `127.0.0.1:8000`；`com.omlx.autostart` 当前 PID 82821、`runs=12`、最近退出码 255，监听 `127.0.0.1:9000`；`com.omlx.gateway` 当前 PID 91107、`runs=6`、最近退出码 255，监听 `127.0.0.1:4000`；`com.omlx.resident` 当前 PID 96977、`runs=4`。三个 `com.omlx.*` 项均 watch `/Volumes/Model/omlx/conf/models.json`，使用 KeepAlive-on-unsuccessful-exit 语义；运行计数与退出码提示存在重启/重连历史，但当前进程在运行，不能仅凭 255 判为当前服务故障。gateway stderr 最近有 LiteLLM 初始化后 Uvicorn 在 `127.0.0.1:4000` 启动的记录。以上未读取秘密环境变量或密钥值，也没有重启/停止任何项。

在厘清这些 SSH 子进程各自远端命令、WatchPaths 触发语义、下游消费者和监督关系前，不将多个 LaunchDaemon 直接合并/禁用。按端口与健康契约逐一做身份映射，再检查日志时间窗内的退出原因及对应后端可用性，最后才设计以现役内置服务为回滚基线的单项变更。

### 2026-12-06 19:42 CST 128G Studio 外盘服务受限启动链复核

继续只读检查三个 `com.omlx.*` LaunchDaemon 的 `ProgramArguments` 与本地真实启动脚本。它们不是直接由 system launchd 执行外盘二进制，而是通过 `ssh` 到 `localhost`，分别调用用户级 authorized_keys 中的受限命令 `/Users/xiamingxing/.local/share/omlx/run-autostart.sh`、`run-gateway.sh`、`run-resident.sh`；脚本注释说明此做法为了让 sshd 上下文访问 `/Volumes/Model`，因为普通 LaunchDaemon 上下文虽可看到挂载元数据，却曾无法读取/执行外盘文件。对应职责是 `:9000` 按需加载代理、`127.0.0.1:4000` LiteLLM 网关、基于 Model 卷 `models.json` 的常驻模型看护。故这些标签有明显分工，不应按“重复服务”整体清理。

四个标签共享 Model 卷配置文件的 WatchPaths；`KeepAlive.SuccessfulExit=false` 会在非成功退出后重新拉起。launchd 的 `runs` 与最近退出码 255 需结合 WatchPaths 变化、脚本/日志时间窗和实际消费者判断，单独不足以证明故障抖动。`run-gateway.sh` 的脚本注释提到预期由 Tailscale Serve 暴露，但本机当前没有可用 Tailscale CLI 路径，因此本轮没有从目标机验证 Serve 广告；Tailnet 管理面先前 0 Services/0 App Connector 的快照仍是较早时点证据，后续应经权威 observer 刷新。

这次没有读取 authorized_keys 公钥行、SSH 私钥或 API 凭据，没有更改任何启动项。下一步应从源仓/安全的只读输出核对每条受限 key 的 `command=` 指向、脚本哈希、目录权限与当前 PID 对应关系；再查 Model 卷挂载恢复、端口消费者和现役 Service 暴露面。任何退出/失联演练均需先保存证据并确认可回滚。

### 2026-12-06 20:06 CST Model 卷记录 ID 保留意图复核

先前将 `infer-01-models` 怀疑为需改名的主机归属漂移；随后核对了 Fleet Ops 最新 `origin/main`，该卷备注明确写有“保留原卷登记 ID 和 UUID”。Fleet Ops README 还规定 `id` 是永久资产身份，继续供本机 identity、状态索引、告警和历史使用；卷解析器按当前 `host + role` 选卷，并用 UUID 验证实际挂载，`volume_id` 只是结果字段。因此 `infer-01-models` 是有意保留的稳定记录键，`unit-mac-04` 是当前归属，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 是物理卷核验值。当前记录不构成需要改名的漂移。

已撤回“由 Fleet Ops owner 改卷记录键”的误导性待办；不改该 ID。未来只有确认稳定 ID 语义本身变更、并评估历史状态/告警/外部消费者后，才可提出迁移。实际应用应继续以当前主机与角色解析，并验证 UUID，不能只靠 `/Volumes/Model` 或旧 ID 定位。

### 2026-12-06 19:42 CST Tailnet observer 刷新与策略摘要变化

经 MBP 使用 `~/.ssh/work-agent-linux-strict.conf` 的固定 HostKeyAlias 严格 SSH 到 A `unit-ops-01`，只读检查 timer/service 和权限受限快照。`work-agent-tailnet-observer.timer` active，下一轮计划 19:45；service 最近一次 `Result=success`，启动于 19:30。`latest.json`/`last-good.json` 均 `status=ok`、测量时间 19:30:07、`fresh_until=20:00:07` CST。摘要：设备 27、已授权 27、在线 26、Grants 25、旧 ACL 0、Split DNS routes 1、Tailscale Services 0、App Connector definitions/domain patterns/selectors 0。

与上一周期相比，observer 将 `policy` 标为 `changed`，当前快照只保存摘要哈希，没有保存组、tagOwners、Grants 或设备映射正文；故无法从该回执判断变化内容、来源或权限影响。此处不是“发现了未经授权的改动”，也不能断言为误报。继续保持只读，要求权威策略 owner 提供带版本/ETag 的完整策略与变更审计记录后，重新建立账号组/设备访问矩阵；在此之前不新增组、不改 tag/Grant、不发布 Service。快照由 timer 覆盖刷新，因此需在后续读取前保留安全证据副本或通过受控接口取得前后版本，且不得复制 OAuth secret。

### 2026-12-06 19:42 CST M4 现役周期的单位网健康采样验读

经严格 SSH 读取 M4 权威 Fleet Ops 工作树：`main` 与 `origin/main` 同为 `8b8928e`，分叉为 0；唯一未提交改动是 `docs/RUNBOOK-machine-maintenance.md`，未修改该工作树。现役 `tools/cycle.sh` 每 5 分钟包含 M4-only `unit_endpoint_health.py --sample` 步骤，其安装副本位于 `~/.local/lib/fleet-ops-readonly/`，不在 Git tracked source 中。该脚本限定从 M4 `en0/192.168.77.203` 探测 Bot worker 与 PBS，只做 HTTP health/身份响应及 PBS TLS 证书 pin 验证；`--check` 只读私有 0600 原子快照。

使用现有 `--check` 验读 19:37:09 CST 样本，约 296 秒新，未超过 660 秒上限；`bot-01..04`、`bot-06` worker 及 `bot-05-pbs` 均为 `UP/VERIFIED`。这是有效的单位 LAN 端点健康周期证据，但不覆盖 A/B DNS、网络 HTTPS、Tailnet、WAN 故障转移或 Bot 以外全舰队。当前主线 `tools/cycle.sh` 没有 `service_health.py` 调用，旧网络监控候选尚未合入；M4 另有 `codex/network-health-cycle-integration` worktree（`58eb1d1`），但它不是已发布的 A/B 健康采样证据。没有运行 `--sample`、写入状态或改变周期。

因此正式运维周期已有一个边界清楚的 M4 单位网采样器，网络中枢健康告警仍未闭合。后续应在 Fleet Ops 独立 worktree 对最新 `8b8928e` 评估复用/扩展契约，避免再部署第二个重叠周期；A/B endpoint 的 alert preserve/resolve/deduplication、observer failure、retired endpoint 与快照权限/原子性仍须审查和验收后才能进入正式主环。

### 2026-12-06 19:47 CST M4 现役周期连续样本与维护账复核

从 M4 `launchctl list com.fleetops.cycle` 只读确认正式周期 job 当前正在运行（PID 8490，`LastExitStatus=0`）；周期日志有连续 fleet collect、heartbeat、DERP TLS 与快照发布步骤。安装的单位网 capsule 被下一个周期更新为 19:46:05Z，读取时年龄 75 秒，六个 Bot/PBS endpoint 均 `UP/VERIFIED`，说明本机周期确实再次运行了既有单位网探针。随即运行正式只读摘要 `maintenance_check.py --summary`，账面仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。

连续周期采样强化了“Bot/PBS 单位网观测在跑”的证据，但该探针范围与 A/B 网络中枢健康不同。M4 cycle 的 0 exit/collector freshness 也不能代表中枢 DNS/HTTPS 的 alert lifecycle 已纳管；这一覆盖缺口及 review blockers 保持未结。

### 2026-12-06 20:38 CST Tailnet 与 128G Studio 在线复核

20:38:04 CST 再次刷新 Tailscale 官方只读 API：九类策略、DNS、设备和 Services 视图均 HTTP 200，policy ETag 仍为 `947e5097…3e4081`。27 台设备均已授权、25 台 connected；此时离线的是 `unit-node-04` 与 `夏明星的MacBook Pro (2)`。同一快照里 `unit-mac-04` 已变为 connected，`lastSeen=12:38:05Z`。随后 MBP 通过 MagicDNS 解析到 Tailnet 地址 `100.106.3.109`，使用严格 HostKey alias `192.168.77.204` 的 SSH 公钥认证成功。因此 20:29 快照中 `unit-mac-04` 的离线状态已过期；不要用设备快照的短时延迟覆盖当前 SSH 实测。

同一 SSH 会话确认 128G Studio 的登记 Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 已挂载，APFS/PCI-Express/SSD，挂载点 `/Volumes/Model`，owner `xiamingxing:staff`、mode `0775`。现役 `com.local.work-agent.studio-omlx-headless` 系统 LaunchDaemon 为 running；`127.0.0.1:8000/health` 为 healthy，认证 catalog 为两个内置盘模型，`loaded_count=0`。oMLX 随附 Python 3.11 进程通过只读 `open/pread` 能读取外盘一份模型 `config.json` 和一份 2.27 GB safetensors 权重的 4 KiB 样本；这证明当前 Unix/TCC 调用上下文能够读到样本文件，但不证明现役 LaunchDaemon 已发现外盘模型或完成原生推理。

现役启动器仍强制使用内置模型根；已暂存的 `install-local-backend.py` 预检因系统服务占用 8000 端口而拒绝，且试图注册相同 label 的 GUI LaunchAgent，不可直接运行或覆盖现役服务。oMLX CLI 支持独立 host/port/model-dir/base-path 参数；下一步要设计回环绑定、独立端口、单独配置和秘密安全的原生 canary，再验证外盘模型发现/推理、资源占用与回滚，不能只改现役配置。Time Machine 仍按用户选择“暂时只接盘，稍后设置”保持未配置。

本轮没有改 Tailnet、服务、模型设置或磁盘；OAuth 凭据只用于官方 GET，model API key 只在目标机进程内存/HTTP 请求头使用。Fleet Ops 本地 checkout 当前落后 `origin/main` 70 个提交且多处脏改；不在该旧脏树中补接服务监控或改唯一正式周期，后续需先由 Fleet Ops owner 整合并复审。

### 2026-12-06 20:29 CST Tailnet 官方 API 只读刷新

通过 MBP 上既有只读 OAuth 客户端刷新 Tailscale 官方 API，快照时间 `2026-12-06T12:29:23Z`（20:29:23 CST）；九类策略、DNS、设备和 Services 视图全部 HTTP 200。Policy ETag 仍为 `947e5097…3e4081`，与 19:51 CST 快照一致；本次没有写 API。当前设备 27 台均已授权、25 台 connected，未连接控制面的为 `unit-node-04`（Fleet Ops 资产 `compute-i9-01`）和 `夏明星的MacBook Pro (2)`。这是 API 设备清单状态，不替代 LAN/Tailnet SSH 实测。

策略当前为 25 条 Grants、`groups` 为空（0 自定义人员组）、10 个 `tagOwners` 定义，且所有 tag 均由 `autogroup:admin` 管理；`autogroup:admin` 仍有目标和端口通配访问。设备清单含 27 个设备，仍须将主体、设备 tag、grant、实际服务端口和 owner 逐项关联，不能单看规则条数推断真实权限。

DNS 仍启用 MagicDNS 与 `remote.svc.unit.internal` Split DNS；Tailscale Services `vipServices=0`。本次 OAuth 读取范围没有用户/Owner 名册，也没有 Apps Connector 专用配置视图，因此账号分组成员、Owner 数量及 Apps Connector 是否存在均为 `UNJUDGEABLE`，不能把不可读当成空配置。现有策略与 19:51 快照一致；没有证据表明这次之前疑似新增的 `tag:inference` 自访问 `tcp:4000` 又变化。下一步先补足人员和恢复责任名册，再建立权限矩阵与 break-glass 复验；完成前不更改通配 admin Grant、不添加组/标签、不发布 Service。Apps Connector 只有出现明确 SaaS/FQDN 路由需求后才评估。

快照保存在 MBP 权限受限目录：`~/.local/state/work-agent/closeouts/20261128-tailnet-api-handoff.Tryfsp/20261206T122923Z-snapshot-oz50sw88/`。凭据未进入快照回执或仓库。

### 2026-12-06 19:51 CST Tailnet 完整策略与设备快照

在 MBP 上使用现有只读 OAuth 客户端，从钥匙串取凭据后直接向 Tailscale 官方 API 刷新完整视图；令牌只在进程内存中使用，快照写入权限受限的本地 closeout 目录。Policy、policy settings、DNS preferences/nameservers/search paths/split DNS、devices 和 services 九类视图均 HTTP 200。最新策略 ETag 为 `"947e50976f40761c59328113f90fb6cca8d8cacd2e7f370c23ce7db13e3d4081"`，采集时刻 `2026-12-06T11:51:20Z`。与前一份完整策略对比，唯一 grant 变化是 `tag:inference` 到自身的模型端口规则增加 `tcp:4000`；其余 grant、tagOwners、nodeAttrs、SSH rule 和 DERP policy 均相同。只有策略版本变化，没有对应的管理审计事件，因此不能归因修改操作者或目的。

当前策略有 25 条 grants、0 个自定义人员组，10 种设备 tag；`autogroup:admin` 仍有通配设备/端口许可。设备共 27 台、27 台授权、26 台 connected；标签计数：hub 2、hv 4、inference 5、net 1、ops 1、storage 2、worker 10，3 台无 tag。设备、grant 与管理主体尚未逐项连成授权图，不能只由规则文本断言每台机器的实权。DNS 已开 MagicDNS，Split DNS 为 `remote.svc.unit.internal` 且含两个 resolver；搜索域为空。Tailscale Services `vipServices=0`。`policy-settings` 当前显示 ACL 非外部管理；现有只读 API 视图没有 App Connector 专用配置读取端点，因此本轮不把旧 observer 的零计数当成这次完整实时 Apps 验证。

此快照明确了此前 `policy=changed` 的实际差异，但没有审计日志来判定该变化是否经过预期审批。没有写策略或创建资源。应继续保留该变化，先对照 128G Studio 的 `127.0.0.1:4000` LiteLLM 网关与已批准消费端，确认自访问授权是否为预期；随后完成所有 tag→设备与 grant→端口/服务/owner 映射。`autogroup:admin` 通配规则和当前人员组缺席需纳入分步权限设计，禁止盲目添加人员组或直接收窄规则，以免管理账号锁出。Service pilot 仍需完整矩阵、应用 TLS/健康验收与回退准备后再发布；App Connector 暂无明确 SaaS 域名路由需求，不启用。
### 2026-12-06 19:51 CST 128G Studio Model 卷与服务的再次只读抽验

经严格 SSH 访问 `unit-mac-04`：APFS Model 卷仍挂载于 `/Volumes/Model`，UUID 仍为 `74AFF121-F175-4001-BC1B-41108B19DB9B`。本机当前可读的五个回环端口 `4000/8000/8082/8083/9000` 均在监听；oMLX 8000、外盘 MLX 8082/8083 与 LiteLLM 4000 的契约健康端点均返回 HTTP 200。进程列表显示原生 `omlx-server` 及两个从 `/Volumes/Model/LMStudio` 启动的 MLX server；LiteLLM 入口及其 venv 位于 `/Volumes/Model/omlx/gateway`。受限 SSH keys 的三条 `command=` 分别固定为 Model 卷上的按需代理、LiteLLM gateway 和 resident 守护脚本，来源限制为 loopback 且启用 `restrict`；另有一条独立 readiness 命令允许已登记观察源。没有显示私钥内容。

该现读证明 Model 盘被当前 MLX/LiteLLM 服务使用且对应本机健康端点可应答；不证明原生 oMLX 使用外盘，因为此前现读仍显示原生 `model.model_dirs` 只指向内置路径。普通 SSH 用户没有 sudo 权限读取 system launchd job 定义，因此本次不能确认这些 SSH 子进程的准确 launchd 父作业状态；正在运行的进程/健康端点与过去的 plist 观察需分开记录。`/opt/homebrew/bin/tailscale` CLI 存在，但 `tailscale serve status` 在 4 秒硬超时内没有输出，退出码 124；这是 CLI/daemon 查询未完成，不是 Serve 已关闭的证据。没有改服务、权限、挂载或配置，也未触发推理。下一步仍是本机 TCC 授权后的独立 canary、单模型请求、外盘缺失保护与冷启动验收；需本机授权时记入用户行动项。

### 2026-12-06 20:02 CST Tailnet 设备与 Fleet Ops 角色逐项映射

从 Tailnet 完整设备快照（19:51 CST）按 `tailnet_name` 与 M4 权威 Fleet Ops `inventory/hosts.toml` 的 `tailnet_name` 只读配对：27 个已命名 Tailnet 设备中 26 个与 Fleet Ops 资产一一对应；Tailnet 侧独有 `mobile-phone-01`（iOS，在线），Fleet Ops 侧有一个 Tailnet 名为 `mbp-5-rex` 的 active 资产未出现在这份设备快照。`home-mac-02` 对应 `embp2014`，Tailnet 离线且 Fleet Ops 标记 `expected_offline=true`；其余匹配设备在快照时均在线。不得将 Tailnet 快照设备数或 Fleet Ops 资产总数直接当成同一分母。

已发现的分类关系：`unit-node-04` ↔ `compute-i9-01`（Fleet 类型 compute）却标 `tag:worker`；`unit-bot-07`、`unit-bot-08` 的 Fleet 角色为 backup 且类型含 storage，却标 `tag:worker`；`unit-bot-05` 的 backup/storage 角色则标 `tag:storage`。`home-pc-01` ↔ `y7000p` 是 compute 类型但标 `tag:inference`；`unit-mac-04` 是 compute 类型但标 `tag:inference`；`unit-mac-03` 的 Fleet 类型为 compute/ops/app、Tailnet 同时标 hub/inference。后面三项可能反映“能力 tag”与主角色不同的分类方式，需由服务 owner 明确 tag 语义；不能仅靠名称自动重标。

本次为基于现役资产名和 Tailnet 设备快照的身份对账，不等于 ACL/grant 实际访问矩阵，也没有变更设备 tags。Tailscale 官方建议在多 tag 设备上显式记录 tag 约定，因为任何一个 tag 都可能参与访问策略匹配。[设备标签最佳实践](https://tailscale.com/docs/features/tags) 下一步把 26 个匹配项、一个 Tailnet 独有设备和一个登记未见设备写入授权图，逐项追踪 tagOwner → tag → grant → 真实端口/服务 → owner，并保留 unknown 桶；经 owner 确认后才分批校正 i9 与 bot-07/08 等 tag，逐项做允许/拒绝、撤销和管理恢复验证。


### 2026-12-06 20:14 CST M4 网络中枢健康是否进入正式周期复核

### 2026-12-06 20:24 CST MBP 本地 Tailscale CLI 只读现状

在原始运行环境 MBP (`mbp`, MacBook Pro M5 Max) 检查本机 Tailscale CLI 与 system LaunchDaemon：`BackendState=Running`、本机 `Online=true`、MagicDNS 后缀为 `starling-lungfish.ts.net`；本机 `tailscale serve status --json` 返回空配置；`/Library/LaunchDaemons/com.tailscale.brew.plist` 存在且 `RunAtLoad=true`、`KeepAlive=true`。状态 CLI 返回 24 条 peer 记录，其中包含 `localhost`；记录中 22 条 Online、2 条 Offline，离线项显示为 `unit-node-04` 与 `夏明星的MacBook Pro (2)`。这只是 MBP 当前 network map 的设备读数，不能当作权威 roster，也不能证明尾网全局没有 Services、Apps、人员组或 Grants。

CLI 回执只暴露设备名、tag、在线状态与 exit-node-option 等字段；本轮没有读取 policy/API 凭据，没有改策略或设备设置。Chrome 管理控制通道不可用时，CLI `serve status` 只回答当前 MBP 本机 Serve，不回答 tailnet Services 定义；全局 Services/Apps/grants 与账号组仍需官方管理面完整只读快照。基于这一边界，不以本机 `serve_configured=false` 创建或撤销全局资源。MBP 的 Tailscale LaunchDaemon 环境变量引用本地 `127.0.0.1:7890` 代理；随后用 `lsof` 交叉核对时没有 7890 TCP listener，ClashX Meta GUI 进程存在，Tailscale 仍 Online。故当前只证明 daemon 的环境配置有代理值，尚未证明它实际依赖该 listener；GUI 登录窗口下的启动顺序也未验收。不更改代理或 Tailscale daemon，另择维护窗观察无 GUI 冷启动与控制面恢复。

从 MBP 通过严格 SSH 在权威 M4 checkout 运行只读 `maintenance_check.py --summary`，结果仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。只读源码核对 `tools/cycle.sh` 与 `tools/collect.py`：正式周期仍只调用 `unit_endpoint_health.py`，现存 `unit-endpoint-health.json` 顶层端点仅为 Bot worker 与 PBS 项；没有登记 A/B CoreDNS UDP/TCP 或网络中枢 HTTPS/TLS/readiness 的周期读数。故此前手动 3/3 PASS 仍只是即时探测，不能算持续监控或切换验收。

本轮未改 M4/Fleet Ops、未改调度/告警/生产状态、未新增或运行测试。网络健康接入仍由 Fleet Ops owner 在最新干净工作树处理：先解决旧候选缺少故障恢复告警、observer 异常、端点退役与原子私有快照覆盖的审查项；接入唯一正式周期后，再分别验证 A/B DNS、HTTPS/TLS、故障告警、恢复消警和采样器自身失败可见性。


### 2026-12-06 20:46 CST 权威维护账与网络容错缺口复核

通过 MBP 严格 SSH 连接 `unit-mac-03`，在其当前 Fleet Ops checkout 以离线 uv 执行只读 `tools/maintenance_check.py --json`。本机 Fleet Ops checkout 仍落后 70 个提交且有大量未提交工作，未拿它代替 M4 权威运行态，也未编辑该仓。

本次报告 37 个对象，`PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory `OK`、snapshot `FRESH`，采集样本年龄约 3.9 分钟。逐项聚合：identity `PASS=20/PENDING=17`；management access `BLOCKED=13/PENDING=24`；network performance `PASS=0/PENDING=37`；service health `PASS=4/PENDING=33`；monitoring `PASS=6/PENDING=31`；updates `PASS=2/PENDING=34/BLOCKED=1`；backup/restore `PASS=2/PENDING=35`。14 个 BLOCKED 中，13 个由 management access 字段导致，另一个是 `aly` updates；13 个里 11 个采样仍 UP。另有 `compute-i9-01` 为 active 且样本 DOWN；`embp2014`、`bwg2` 为 optional 且样本 DOWN；`y7000p` 是 SKIPPED。当前 0 PASS 不等于节点全掉线，BLOCKED 也不等于在线检查失败。

`maintenance_check.py` 源码确认它只读取各节点 `maintenance/<id>.json` 回执和 `state.json` 快照，按检查项显式的 `PENDING/BLOCKED/PASS` 归纳；缺回执会保持 PENDING，不能通过重跑探针把历史回执或完成状态自动补出来。本次只读命令没有写周期快照、告警或维护回执。

**对全局落地的影响：**现在有 fresh 的可达性与维护账基线，但网络性能容错没有任何节点取得验收 PASS。A/B 与 LAN/Tailnet 的旧单次健康样本不构成独立链路，仍需独立 WAN/供电/交换故障域及恢复演练。下一步：①在现场重新确认 `compute-i9-01` 的电源、物理链路和尾网状态，并验证身份后再纳入；②针对 13 个管理受阻节点逐台审查授权入口、账号 owner、恢复路由，只在真实允许/拒绝/撤销测试后写回执；③为每类网络角色补实际吞吐/丢包/切换证据；④重核 Tailscale 当前全量成员、Owner、grant/tag 映射后再谈分组或 Services 发布。Apps Connector 无明确 SaaS/FQDN 需求时继续不启用。配置控制面与账号模型仍是计划层，不将此次读取写成已部署能力。


### 2026-12-06 20:51 CST 网络即时健康复核

在 M4 权威 Fleet Ops checkout 执行现役 `tools/service_health.py --trust-dir ~/.local/state/fleet-ops/service-health-trust`，没有传 `--output`，仅输出 stdout。A `infra-net-01` 与 B `infra-ops-01` CoreDNS 的地址、UDP、TCP 共 6 项均 PASS；B 运维 HTTPS 的地址、TLS 有效期、HTTPS、liveness、readiness 均 PASS；3 个登记 endpoint 全 PASS。

这是从观察端到三类服务的即时通路读数，不写正式周期状态、历史回执或告警；没有停用 A/B、断开 WAN 或模拟设备/上游故障，也没有证明 DNS/HTTPS 后端切换、独立物理故障域或告警自愈。因此网络健康探针仍需由 Fleet Ops owner 在权威主线做正式周期接入并完成监控行为审查；本次结果不得折算为 37 台网络性能维护 PASS。

### 2026-12-06 20:56 CST 部署副本漂移只读审计

在 MBP 对现有候选 `scripts/deploy_drift_audit.py --json` 做一次只读运行，未 fetch、未改任何源仓或部署仓。结果为 `agora=pointer_drift`（部署 HEAD `e9edba1`，canonical checkout 缓存的 `origin/main=ce1e0b7`，哨兵 `etc/bos-services.yaml` 内容不同）；`cockpit=dirty`（工作树有 `bos_invoker.py`、`api_knowledge.py` 两处未提交改动，同时 HEAD `1ebbab9` 与缓存的 `origin/main=bbff93c` 不同）；`knowledge/kairon=pointer_drift`（部署 HEAD `e31c2742`，缓存上游 `a9a842f1` 不同）。三仓 summary 是 2 个 pointer drift、1 个 dirty。

该结果让配置控制面的只读漂移面有了实际样本，但不能直接当作远端最新主线差异：审计不 fetch，比较的是本机 canonical checkout 的缓存引用；哨兵文件也只覆盖少数代码文件，没覆盖主机配置、服务状态、秘密引用、备份/恢复或 Tailnet 策略。尤其 `cockpit` 有未提交改动，任何同步/覆盖前必须由对应 owner 审查并保留工作。该工具仍是工作区未提交候选，合同测试尚未运行；不应安装调度或据此批量分发配置。

### 2026-12-06 20:59 CST M4 运维账与网络中枢即时复测

从 MBP 通过已配置的严格 SSH alias `unit-mac-03`，只读运行 M4 Fleet Ops `maintenance_check.py --summary` 与 `service_health.py --trust-dir ...`。维护账仍为 `PASS=0 PENDING=23 BLOCKED=14 INVALID=0 inventory=OK snapshot=FRESH`。即时网络读数中 A/B CoreDNS 的地址、UDP、TCP 均 PASS；B 运维 HTTPS 的地址、TLS 有效期、liveness、readiness 均 PASS，3 个登记 endpoint 全部 PASS，测量约为 20:59:30 CST。

这次只证明该时刻 M4 到 A/B 的 DNS 与 B HTTPS 服务可应答。它没有写入维护回执或正式周期，也未执行断 WAN、停服务、独立上游或故障恢复/回切演练；所以网络性能验收仍没有 PASS，A/B 也不能据此标记为 HA。命令未修改路由、DNS、Tailnet、配置或目标节点。

### 2026-12-06 21:04 CST Fleet Ops 权威周期与配置仓状态重核

此前使用的 M4 周期证据版本已过期。经严格 SSH 在权威 `unit-mac-03` 重新读取 Fleet Ops：HEAD=`5e3995d`，`main...origin/main` 无 ahead/behind 标记；工作树只有既有 `docs/RUNBOOK-machine-maintenance.md` 改动。远端不提供 `rg`，本次改用系统 `grep` 与 `sed`。当前 `tools/cycle.sh` 在 M4 分支仍显式调用独立 `unit_endpoint_health.py --sample`，以及有配置文件时的 `service_alert_feed.py`；`tools/collect.py` 也消费 endpoint capsule。它没有调用通用 `tools/service_health.py`，所以 20:59 手动 DNS/HTTPS 健康样本仍没有进入正式周期采样。正式周期可收已持久化事件，但不能据此证明服务观察器及状态转换已接线。

Fleet Ops MBP checkout 仍停在 `2a9011e`、比本地 `origin/main` 落后 70 个提交，且 inventory、生成物、HawkUI、collector/cycle 等多文件有在途改动；不要在该树同步、覆盖或部署。已有 detached `/private/tmp/fo-main` 与权威 M4 当前提交相同，可作为只读参考，但这不构成已认领的实现 worktree。下一步应由 Fleet Ops owner 在基于 `5e3995d` 的独立 worktree 盘清现有 `unit_endpoint_health`、`service_alert_feed` 与 `service_health` 的职责和状态契约，再接入 DNS/HTTPS 告警生命周期；未完成失败/恢复/观察器故障语义的复审前不改正式周期。此次只读读取，未改周期、服务、快照或告警。
