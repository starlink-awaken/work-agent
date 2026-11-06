# 实例清单与引用式对账

返回[全景入口](README.md)｜事实写方见[权威矩阵](AUTHORITY.md)｜链路见[观测链](OBSERVATION_LINEAGE.md)｜后续见[首批整合任务](FIRST_INTEGRATION_BATCH.md)。

本页属于第二阶段，重点为 C04、C05、C08；沿用十五个中心 ID。
它将既有原始 ID、逻辑关联和一次元信息采样并排展示，供后续在原 owner 仓执行整合。
**本页是公开分析摘要；全量逐记录 projection 留在私有证据中，不成为第二生产清单。**

## 本次证据基线

私有采证运行号：`20261105T064812Z`，采证宿主 MBP；下文时间均为 UTC。
复核通过运行号、文件名、JSON 字段／原 ID 和来源摘要定位，不链接私有 packet 或复制其原始内容。
第一阶段文档采用提交 `4952a6d649fffdf6122da6668f7fcc73e5371519`；第二阶段读取的是本次冻结的当前工作树文件。
两者提交号可以相同，未提交来源内容仍须按摘要区分，不能把旧基线当成本次所有字节的证明。

| 引用 | 证据文件与时间 | 本页使用范围 |
|---|---|---|
| I0 | `manifest.json`；开始 `2026-11-05T06:48:50.750657+00:00` | 原来源摘要及仓库 HEAD |
| I1 | `static_inventory.json`；`2026-11-05T06:56:47.695508+00:00` | 全量引用、计数、差集、角色分面与候选归类 |
| I1-R | `static_inventory_report.md`；引用 I1 时间 | 阅读摘要；数值以 I1 为准 |
| I2 | `remote_results.json`；完成 `2026-11-05T07:05:10.170442+00:00` | 全部 28 个 fleet 对象的一次采样结果 |
| I3 | `local_services.json`；`2026-11-05T06:51:49.031912+00:00` | MBP 16 个选定服务的安装与进程元信息 |
| I4 | `lineage.json`；`2026-11-05T06:56:42.342586+00:00` | 三条链的来源、调度、产物和消费者关系 |
| I4-R | `lineage_report.md`；引用 I4 时间 | 观测链摘要；详细分析见观测链文档 |

| 原来源（逻辑位置） | SHA-256（I0/I1） |
|---|---|
| work-agent `config/assets.json` | `3ab746b0adc909fcd7d930377282117e8055053e17895da2bb794ff35d39e28f` |
| work-agent `config/machine-anchors.json` | `6336fdb861ff3bb987ff2f8c747b2574e1cae6bbe23dcac6f40c897b29c583a8` |
| work-agent `scripts/ops_engine/config/ops_config.json` | `c0f73f4170d5227aaf4aa231c610278d98da5facd50b06a7fb60829473e0feb3` |
| fleet-ops `inventory/hosts.toml` | `87129b483410188044da1494850421090c837a41168418653087f6f42468ea30` |
| Workspace `.omo/_truth/registry/services.yaml` | `a361bd09c3eb368d5945bb175c9c1b12bb37a55edd593d788e4f7d5ba726f263` |
| 本目录 `CENTERS.md` | `4578c64f259a90bf8666bc93c54acd8a1ada16df80ad28c8c0ca53bec87c7e58` |
| 本目录 `AUTHORITY.md` | `bb4311b6916e9b4e3ce5d67370c07786a2bdaa18e82288fcdc6f2412fbf63bd4` |

I1 的 7 份来源均与冻结摘要一致，读取前后及产物完成时未观察到来源改变。
I2 绑定上述 fleet 摘要；已审元信息 payload 的 SHA-256 为 `078bf4979b50ab80fc25bca29d9466b7284034116a999b0c662a4d80087f4494`。
原始记录保留 `source_index`、`document_index`、JSON pointer、原时间和摘要；本页只展示逻辑 ID 与必要读数。
地址、账号、物理身份值、秘密、完整 argv/env 和日志正文均不进入本页。

## 计数守恒与范围差集

以下均为 I1 `coverage_conservation`／`reconciliation` 的读数，不是运行容量。

| 来源对象 | 原来源条数 | 引用 projection 条数 | 解释 |
|---|---:|---:|---|
| fleet | 28 | 28 | 独立受管／候选机器目录 |
| assets | 28 | 28 | 家庭、云端和单位实验资产引用 |
| anchors | 16 | 16 | 既有身份锚点，全部 asset 引用可解析 |
| Ops nodes | 5 | 5 | host、VM、infra 等观测对象 |
| Ops bots_fleet | 8 | 8 | 执行池登记，当前执行资格另核 |
| services | 382 | 382 | 两份 YAML 文档中读取的 382 条服务登记 |

逻辑 asset↔fleet 关联 26 对，歧义 0；所有上述类别原 ID 重复数均为 0。
相同的 28 条不代表相同对象范围：fleet 独有 `muse`、`lab-gw-01`；assets 独有 `nas`、`gcp`。
全量保留由 I1 逐记录引用证明；本页不另维护命令、端点和生产角色字段副本。

## 机器关联：声明、身份与采样分别记录

本表来自 I1 `fleet_records`／`associations`／`anchor_records`／`ops_records`。
`—` 表示该来源没有对应引用，不能推成对象不存在；role 是 fleet 原声明，不是功能验收。
每个 fleet ID 可在 I1 原记录和 I2 同名 `host_id` 唯一定位；未把同名关联直接升为物理同一。

| fleet ID | asset ID | 既有 anchor ID | fleet 域／role | Ops 引用 |
|---|---|---|---|---|
| `control-01` | `mini` | `control-01` | home / hub | — |
| `studio-01` | `studio` | `studio-01` | home / infer | — |
| `infer-01` | `mbp` | `infer-01` | mobile / workstation | — |
| `embp2014` | `embp2014` | `—` | home / workstation | — |
| `y7000p` | `y7000p` | `—` | home / compute | — |
| `muse` | `—` | `—` | cloud / bot | — |
| `bot-01` | `intel-mini-01` | `bot-01` | lab / worker | bots_fleet:bot/idle |
| `lab-gw-01` | `—` | `—` | lab / lab-gw | — |
| `bot-02` | `intel-mini-02` | `bot-02` | lab / worker | bots_fleet:bot/idle |
| `bot-03` | `intel-mini-03` | `bot-03` | lab / worker | bots_fleet:bot/idle |
| `bot-04` | `intel-mini-04` | `bot-04` | lab / worker | bots_fleet:bot/idle |
| `bot-05` | `intel-mini-05` | `bot-05` | lab / backup | nodes:infra/pbs |
| `exec-host-01` | `um870` | `exec-host-01` | lab / hypervisor | nodes:host/pending |
| `vm-code-01` | `um870-vm101` | `vm-code-01` | lab / worker | nodes:vm/pending |
| `vm-browser-01` | `um870-vm102` | `vm-browser-01` | lab / worker | nodes:vm/pending |
| `tencent-sv` | `tencent-sv` | `—` | cloud / vps | — |
| `hk-vm` | `hk-vm` | `—` | cloud / vps | — |
| `tencent-sh` | `tencent-sh` | `—` | cloud / vps | — |
| `bj-aly` | `bj-aly` | `—` | cloud / vps | — |
| `aly` | `aly` | `—` | cloud / vps | — |
| `bd-bj` | `bd-bj` | `—` | cloud / vps | — |
| `bwg2` | `bwg2` | `—` | cloud / vps | — |
| `bwg3` | `bwg3` | `—` | cloud / vps | — |
| `unit-studio-01` | `unit-studio` | `unit-studio-01` | lab / inference | nodes:host/infer |
| `compute-i9-01` | `i9-14900` | `i9-14900` | lab / compute | bots_fleet:bot/idle |
| `bot-06` | `intel-mini-06` | `bot-06` | lab / backup | bots_fleet:bot/idle |
| `bot-07` | `intel-mini-07` | `bot-07` | lab / backup | bots_fleet:bot/idle |
| `bot-08` | `intel-mini-08` | `bot-08` | lab / backup | bots_fleet:bot/idle |

### 全部 28 项元信息采样结果

I2 `rows` 的数组索引见首列；本地请求窗口为 2026-11-05 的 UTC 时分秒，保留至毫秒。
22 个目标实际执行一次：21 次 SSH、1 次本机 MBP；未重试。6 项在动作前按平台、声明或路径边界停止。
`METADATA_READ` 共 19 项，其中远端 18、本机 1；另有 TIMEOUT 3、平台不支持 1、声明排除 2、路径不足 2、技术边界 1。
成功的 19 项中，14 项与既有身份摘要 MATCH，5 个云节点 UNANCHORED，MISMATCH 为 0。
UNANCHORED 仅指缺少既有匹配基准；云节点应核供应商 instance identity，不自动把 machine-id 升为权威。

| I2 行 | fleet ID | 采样结果 | 身份状态 | 本地请求窗口（UTC） | 结果限制 |
|---:|---|---|---|---|---|
| 0 | `control-01` | METADATA_READ | MATCH | 07:04:52.589–07:04:52.971 | 元信息读到；功能未验 |
| 1 | `studio-01` | METADATA_READ | MATCH | 07:04:52.589–07:04:53.097 | 元信息读到；功能未验 |
| 2 | `infer-01` | METADATA_READ | MATCH | 07:04:52.589–07:04:52.724 | 本机元信息；功能未验 |
| 3 | `embp2014` | TIMEOUT | UNANCHORED | 07:04:52.725–07:04:57.733 | 一次连接超时；不能判关机 |
| 4 | `bot-01` | METADATA_READ | MATCH | 07:04:52.972–07:04:53.588 | 元信息读到；功能未验 |
| 5 | `bot-02` | METADATA_READ | MATCH | 07:04:53.098–07:04:53.742 | 元信息读到；功能未验 |
| 6 | `bot-03` | METADATA_READ | MATCH | 07:04:53.588–07:04:54.319 | 元信息读到；功能未验 |
| 7 | `bot-04` | METADATA_READ | MATCH | 07:04:53.742–07:04:54.362 | 元信息读到；功能未验 |
| 8 | `bot-05` | METADATA_READ | MATCH | 07:04:54.320–07:04:55.004 | 元信息读到；功能未验 |
| 9 | `exec-host-01` | METADATA_READ | MATCH | 07:04:54.363–07:04:54.686 | 元信息读到；功能未验 |
| 10 | `tencent-sv` | METADATA_READ | UNANCHORED | 07:04:54.686–07:04:59.476 | 元信息读到；功能未验 |
| 11 | `hk-vm` | TIMEOUT | UNANCHORED | 07:04:55.005–07:05:06.006 | 一次连接超时；不能判关机 |
| 12 | `tencent-sh` | METADATA_READ | UNANCHORED | 07:04:57.733–07:04:58.548 | 元信息读到；功能未验 |
| 13 | `bj-aly` | METADATA_READ | UNANCHORED | 07:04:58.549–07:04:59.169 | 元信息读到；功能未验 |
| 14 | `aly` | TIMEOUT | UNANCHORED | 07:04:59.169–07:05:10.169 | 一次连接超时；不能判关机 |
| 15 | `bd-bj` | METADATA_READ | UNANCHORED | 07:04:59.476–07:04:59.800 | 元信息读到；功能未验 |
| 16 | `bwg3` | METADATA_READ | UNANCHORED | 07:04:59.800–07:05:07.560 | 元信息读到；功能未验 |
| 17 | `unit-studio-01` | METADATA_READ | MATCH | 07:05:06.006–07:05:06.720 | 元信息读到；功能未验 |
| 18 | `compute-i9-01` | METADATA_READ | MATCH | 07:05:06.720–07:05:07.237 | 元信息读到；功能未验 |
| 19 | `bot-06` | METADATA_READ | MATCH | 07:05:07.237–07:05:07.776 | 元信息读到；功能未验 |
| 20 | `bot-07` | METADATA_READ | MATCH | 07:05:07.560–07:05:08.291 | 元信息读到；功能未验 |
| 21 | `bot-08` | METADATA_READ | MATCH | 07:05:07.776–07:05:08.409 | 元信息读到；功能未验 |
| 22 | `y7000p` | UNSUPPORTED_METADATA_PLATFORM | UNPROVEN | 未执行 | Windows 无已审元信息 payload |
| 23 | `muse` | EXCLUDED_DECLARATION | UNPROVEN | 未执行 | 声明为未登记／提议；未连接 |
| 24 | `lab-gw-01` | EXCLUDED_DECLARATION | UNPROVEN | 未执行 | 声明为未登记／提议；未连接 |
| 25 | `vm-code-01` | ROUTE_UNAVAILABLE | UNPROVEN | 未执行 | 没有显式已审 alias；未猜地址 |
| 26 | `vm-browser-01` | ROUTE_UNAVAILABLE | UNPROVEN | 未执行 | 没有显式已审 alias；未猜地址 |
| 27 | `bwg2` | TECHNICAL_BLOCKER | UNPROVEN | 未执行 | proxy 路线技术边界未证；未连接 |

I2 另保留远端 `sample_started_at`／`sample_finished_at`；远端时钟同步未验证，不能与本机时刻直接混算延迟。
描述目标的 `assessed_at` 不是测量时刻；没有实际请求窗口的对象不得补写“已观测”。
身份 MATCH 确认本次对象与既有锚点一致，不授予处置权，也不证明源代码、服务或部署正确。

### 非 fleet 对象与额外线索

| 原对象 | 来源定位 | 当前可确认 | 后续补证 |
|---|---|---|---|
| `nas` | I1 assets；assets-only | 有资产声明，无 fleet 关联和身份锚点 | 原 owner 核登记范围与设备身份；本轮未连接 |
| `gcp` | I1 assets；assets-only | 有云资产声明，无 fleet 关联和身份锚点 | 原 owner 核供应商对象及生命周期；本轮未连接 |
| `ha-01` | I1 anchors `not_anchored` | 只有未锚定线索，不在本次 asset/fleet 集合 | 去 home-agent 原系统核 HA 实例；不新建资产或推测地址 |

12 项资产没有身份锚点：`aly`、`bd-bj`、`bj-aly`、`bwg2`、`bwg3`、`embp2014`、`gcp`、`hk-vm`、`nas`、`tencent-sh`、`tencent-sv`、`y7000p`。
未采到的对象保留原声明和未知；不猜新路由，不修改 SSH，不启 VM，不安装 worker。

## 四层状态与选定服务实例

| 层 | 本轮证据 | 能确认 | 仍不能确认 |
|---|---|---|---|
| 登记 | I1 原 ID、role、type、enabled | 原系统曾登记的对象及关系 | 当前安装、运行、容量和准入 |
| 安装／对象 | I2 固定 plist/unit；I3 本机 plist | 已读到的该文件／该 unit 名和身份摘要 | 全机软件枚举、完整版本、启动来源闭合 |
| 运行元信息 | I2/I3 launchctl、systemd | 当前上下文注册、PID、ActiveState、旧退出码 | 健康、鉴权、可派工、推理成功 |
| 功能／验收 | 本次无功能采证 | 保留 UNPROVEN | 完整任务回执、正式派工、故障恢复与人类接受 |

以下使用 I2 每行 facts 与 I3/I4；它们是具体对象的实例线索，不是完整服务目录。

| 对象／实例 | 证据与观察 | 主要中心 | 限制 |
|---|---|---|---|
| MBP 16 个选定服务 | I3：16 plist、16 注册、8 当时有 PID；逐项表见[观测链](OBSERVATION_LINEAGE.md) | C04/C05/C08，关联 C02/C06/C13 | 进程元信息与功能验收分列；不复制整张表 |
| `control-01` | I2 行 0：4 个候选 plist；当前 bootstrap 返回 0 个匹配 job | C05/C08，关联 C02/C06 | 非交互 SSH 的 bootstrap 不是 GUI 域；不能判 GUI 服务未加载 |
| `studio-01` | I2 行 1：1 个候选 plist、4 个匹配 job，均无 PID | C05/C08 | 周期 job 无 PID不等于失败；候选集合不是全部服务 |
| `unit-studio-01` | I2 行 17：候选 plist 与当前上下文匹配 job 均为 0 | C05，关联 C02 | 不等于机器无推理服务、无 GUI 注册或不可用 |
| `compute-i9-01` 的 `lb-worker.service` | I2 行 18：loaded、active/running、有 MainPID | C05，关联 C06 | 只证明该 unit 元信息；未核健康、协议、准入、派工和回执 |
| `exec-host-01` 的 `pveproxy.service` | I2 行 9：loaded、active/running | C05 | 未验管理 API、VM 状态或备份恢复 |
| 5 个已读云节点的 `fail2ban.service` | I2 行 10/12/13/15/16：active/running | C03，关联 C05/C08 | 不证明 jail 正确、目标 SSH 可用或防护有效 |
| `bot-01…08` 的两个候选 worker unit 名 | I2 对应行：`lb-worker.service`、`localbrain-worker.service` 均 not-found | C05，关联 C06 | 只针对这两个名字；不能说机器不存在 worker 能力 |
| `bot-05` 的 PBS 线索 | I1 Ops 声明 infra/pbs；I2 固定候选 PBS 名未找到 | C05，关联 C01 | 名称覆盖不足；未枚举真实 PBS units，不能裁定 PBS 停机或卸载 |

Linux 采样仅查询 10 个固定候选 unit 名；`LoadState=not-found` 只否定该名字，不否定全部功能。
Darwin 采样是当前调用的 bootstrap 上下文；未读取所有用户与 GUI 域。
所有 PID、active 和旧 last_exit 均不能替代健康探测或完整场景验收；本轮没有部署、重启或修复。

## 382 条服务登记的归类

I1 以多文档 YAML 读取原表，服务位于第 2 份文档；382 个原 ID 不重复，source_index 全覆盖。
原记录允许字段未显式声明主机，不能把路径、label 或本次宿主推成所有服务的部署位置。

| 登记类型 | 条数 | 解释 |
|---|---:|---|
| manual | 265 | 可人工调用的能力记录；enabled=false 不表示能力停用 |
| launchd | 77 | 调度／守护登记，不等于当前注册或有 PID |
| cron | 31 | 计划登记，不等于本机 crontab 或近期执行成功 |
| docker | 7 | 容器声明，不等于镜像和容器正在运行 |
| gha | 2 | GitHub Actions 声明，不等于本轮有成功 run |
| 合计 | 382 | enabled=true 56、false 324、缺失 2；不是运行服务数量 |

候选中心按原 ID、项目路径与职责线索给出，理由、信心和原记录索引保留在 I1。
358 条有主要候选中心，24 条 UNMAPPED；没有映射至 C01/C12 不证明两个中心没有服务。

| 候选中心 | 条数 | 候选中心 | 条数 |
|---|---:|---|---:|
| C02 | 24 | C03 | 1 |
| C04 | 10 | C05 | 4 |
| C06 | 93 | C07 | 19 |
| C08 | 30 | C09 | 52 |
| C10 | 24 | C11 | 4 |
| C13 | 24 | C14 | 66 |
| C15 | 7 | UNMAPPED | 24 |

24 个未映射原 ID 全列如下；先由原 owner 补职责，不按名字强行塞入中心。

- `cron.debt_refresh`；`cron.uhs_sync`；`mcp.kronos`。
- `mail.daemon`；`bos.kronos.mcp`；`bos.system.governance`。
- `bos.persona.health`；`bos.kronos.ingest`；`bos.kronos.query`。
- `bos.kronos.schedule`；`bos.compute.generate`；`bos.bus.data`。
- `bos.memory.kronos.scan`；`bos.persona.sot_bridge_persona.recall_entity`；`bos.persona.family_hub.health`。
- `bos.persona.health_profile.summary`；`bos.persona.health_profile.alert`；`bos.capability.datafoundry.analyze`。
- `bos.governance.shadow.challenge`；`bos.governance.scheduler_compile.check`；`cron.bin_scripts`。
- `cron.state_sync`；`cli.kronos`；`mcp.omo_web`。

## 角色与指针缺口

I1 `role_text_anchor_mentions` 有 9 处文字 `anchor_id` 不能按精确 token 直达；结构字段 asset_id 引用仍成立。

| asset ID | role 文字中的 anchor_id | 既有结构关联 anchor ID |
|---|---|---|
| `intel-mini-01` | `intel-mini-01` | `bot-01` |
| `intel-mini-02` | `intel-mini-02` | `bot-02` |
| `intel-mini-03` | `intel-mini-03` | `bot-03` |
| `intel-mini-04` | `intel-mini-04` | `bot-04` |
| `intel-mini-05` | `intel-mini-05` | `bot-05` |
| `intel-mini-06` | `intel-mini-06` | `bot-06` |
| `intel-mini-07` | `intel-mini-07` | `bot-07` |
| `intel-mini-08` | `intel-mini-08` | `bot-08` |
| `i9-14900` | `compute-i9-01` | `i9-14900` |

这是文字指针的可解析性缺口，不是新增 9 个身份缺口，更不能据此裁定物理对象错配。

| 对象 | 资产用途／软件声明 | 池登记／资格 | 保护口径 |
|---|---|---|---|
| `bot-06` | 试点执行位；含 lb-worker 历史试点记录；当前版本未验 | Ops bot/idle；当前可派工 UNPROVEN | fleet backup/T0；Ops bot 绝对保护 dry_run |
| `bot-07` | 冷备／休眠候选；声明未装 lb-worker；当前安装态未验 | Ops bot/idle；当前可派工 UNPROVEN | 同上；实际保护效果 UNPROVEN |
| `bot-08` | 冷备／休眠候选；声明未装 lb-worker；当前安装态未验 | Ops bot/idle；当前可派工 UNPROVEN | 同上；实际保护效果 UNPROVEN |

`backup` 可以表示备用用途或保护策略，不能直接解释为数据备份系统、PBS 身份或清单错误。
用途、安装、执行资格与保护等级由原负责系统分别补证；本页不自动统一 role 文本或迁移节点。

## 本阶段结论与未验范围

当前建立了计数守恒、全量原 ID 引用、28 对象结果和实例线索；机器观察与服务声明已经能够分开复核。
真正优先的整合缺口是逐对象新鲜度、投影内容／复制／租约时钟、代码根与状态根、身份和角色引用。
具体任务、owner、依赖与验收条件见[首批整合任务](FIRST_INTEGRATION_BATCH.md)，当前均是未来工作。

本阶段未验证：服务全量安装、真实健康、默认推理、鉴权边界、当前派工容量、正式工作回执、恢复、HA 控制和用户采纳。
未修改任何生产 inventory、registry、锚点、部署、权限或状态 writer；未创建 schema、API、dashboard 或 dispatcher。
超时、平台限制、技术边界和来源缺失分别保留；本页没有将它们折成关机、停用或服务不存在。
独立审阅与最终交付验证由主线程记录真实收据，本页不预填 PASS。
