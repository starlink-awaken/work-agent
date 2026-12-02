# 家庭与单位实施基线 v3：原架构下的目标与任务迭代

日期：2026-11-07。性质：已审阅来源的整合规划；不是部署回执或第二正式台账。

## 依据与优先关系

用户明确“原有的架构思路不变”。继续沿用三部署域 D-H/D-L/D-C、域内网络区、七类资源池、四组十五中心、主体/数据/动作授权和 dev/test/stage/prod 环境轴；中心、资源池和部署实例多对多。C06/OMO 保留唯一正式工作状态与调度，C02 复用 AetherForge/omlxc，C08 只投影原始证据。

新增输入为 `home-office-platform-final-agent-kit.zip`，包自报 `3.0-final / 2026-11-06`，1,041,337 字节，SHA-256 `3a6c36b3bdba4b1df06dbdbd652b954c68fefa3f8156720df1245564b03f2102`。本次读取压缩条目和 Markdown/JSON；`SHA256SUMS` 38 项全部匹配。归档完整性校验由标准库完成；随后在隔离副本中仅运行纯离线validator与42项夹具测试，结果见下文工具采用门；未运行collector、Ansible或执行提示词。PDF/DOCX/PNG 已保留原件，本轮未作逐页/像素版式核对；技术整合依据包内 Markdown 与 JSON。

本地原件在 `materials/originals/`，完整展开资料在 `materials/extracted/home-office-platform-v3-20261106/`（均 Git 忽略）；本包来源索引见 `materials/home-office-v3-source.json`；原六源 `materials/source-manifest.json` 继续作为既有原生任务草案的冻结输入，不追写本包。下文 `包 docs/...` 均相对该展开目录。

优先顺序：本轮用户补充事实/约束 → 保留原架构与既有治理 → 新包的目标/实施建议 → 历史设计。历史运行证据保留原时刻；新计划不能使旧测量变成当前状态。包内 AGENTS、执行指令、任务状态不接管本仓治理。

## 本轮用户补充：覆盖包内未执行假设

| 对象 | 用户最新说明 | 对任务的影响 | 还需现场证明 |
|---|---|---|---|
| 双 Studio | 已全部搬到单位 | S02 的搬迁动作不再列作未来必做；保留搬迁后核验，不能重演物理搬迁 | 两台物理身份与原登记映射、当前启动/端点/依赖/备份；用户确认位置不等于服务验收 |
| 新主机 | 新的几台尚未到 | 两台 13500HX 与 235H 按待到货计划准备；安装、实机容量和地址登记等待到货 | 订单到货范围、CPU/内存/磁盘身份与已有数据；不自动把新主机加入现网 |
| 家庭 Mac mini / HA | 暂时先不迁移 | 冻结迁移执行，保留现有位置/宿主；H03 不自动选迁移分支，H04/H05 的迁移部分延期 | 不推断旧盒子已修好；可按独立授权盘点、采证、备份和评估保留修复 |

这些是当前用户报告/约束，不是本轮实机盘点结果。后续需原清单 owner 将已验证的实机事实回写原权威；本文件不直接重写资产地址、hostname、磁盘或生产服务角色。

## S00 迁后身份对账：本机静态结果（2026-11-07）

本轮对照当前本仓资产/锚点/Ops清单与fleet原清单；仅比较声明与已存历史身份，不连接目标。文件摘要与脱敏记录在 `.omo/evidence/home-office-v3-studio-source-reconcile.json`（0600），公开摘要不复制序列号、UUID、IP或凭据。

| 原资产 | 原锚点 / fleet ID | 单位Ops引用 | 本地来源一致性 | 现场边界 |
|---|---|---|---|---|
| `studio` | `studio-01` | `asset_ref=studio`，hostname仍为`studio-01` | assets/anchors均为work_lab；锚点身份值与Ops记录相等，原观测日期2026-11-06 | fleet保留`studio-home-01` Tailnet名；不能据名称判断位置，也不自动改名 |
| `unit-studio` | `unit-studio-01` | `asset_ref=unit-studio` | assets/anchors均为work_lab；锚点身份值与Ops记录相等，原观测日期2026-11-02 | 原角色文本、OS/端点/服务需迁后实测，静态相等不证明当前服务运行 |

两个单位Studio的SSH本地配置预检均退出255（`No user exists for uid 501`），未发起远端连接。当前进程用户名仍只解析为`501`；先恢复正常本地用户上下文，再从单位域原生授权通道采证。资产表两项均为`allowed_actions=[]`、`skip_pending_authorization`，不能绕过家庭/云collector白名单去取单位设备数据；单位Ops的既有授权与动作范围另核。

包内`studio-a/studio-b`是待分配的服务角色，本轮不把它们直接绑定为某一物理资产。后续S00应沿原owner分别核当前UUID、硬件、磁盘/权重、启动/解锁、服务入口/鉴权和备份；S03才按已测能力分配交互/批处理。旧注记中的“模型盘未随行/AI服务未起”只描述原测量，不作为当前故障结论。S00仍为局部静态补证，独立备份与现场身份/服务验收未完成。

### S00 现场补测（2026-11-07）

本节追加后续成功的只读核验；不覆盖上面的首次连接失败记录。通过既有 SSH 通道核对 `studio`（192.168.77.103）：外置物理盘 `/dev/disk4` 为 4.1 TB，含两个约 2 TB APFS 容器，卷名包括 `MOVESPEED`、`SHAREDMODEL`、`SHAREDWORK`，确认用户所述 4 TB SSD 已随家庭 Studio 搬入。TCP `*:8000` 有 listener；从 `192.168.77.112` 可达，`GET /api/status` 返回 `API key required`。`3425`、`5000`、`8001` 未监听。API key 未读取或传递。

以上读数只描述2026-11-07当时的盘与端口状态，不证明权重内容完整、模型已加载、推理成功、启动项可自愈或独立备份可恢复。当时`:8000`绑定`*`并可从同网段另一台Studio访问；认证要求已观察到，但速率限制、其他接口授权和跨网段暴露范围未审计。S00仍未完成，S03的接入与模型分工不得据此升格。

2026-11-09（Studio操作回执＋MBP只读复核）：用户在Studio将系统LaunchDaemon `/Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist` 的 `ProgramArguments:5` 从 `0.0.0.0` 改为 Tailnet 地址 `100.74.244.58`，先备份为 `.plist.pre-tailnet-20261109T135332`；`plutil -lint` 返回OK，并执行 `launchctl bootout system/com.local.work-agent.studio-omlx` 后 `bootstrap system`。重载后最初一次 `lsof` 同时看到 `100.74.244.58:8000` 与 `*:8000` 两个listener；随后从MBP经SSH复核只看到 PID 14116 监听 `100.74.244.58:8000`。MBP 对该地址的 `GET /api/status` 返回 HTTP 401；这证明端点可达并返回认证拒绝，不证明认证成功或推理可用。API key 未读取或传递。重启自愈、MBP以外网络的可达性、其他接口的授权与完整暴露面尚未验收；不据此判定S00/S03完成。

另据用户提供并对 i9（192.168.77.109）只读核验：1 TB 机械盘 `/dev/sda1`（ext4、label `scratch-1t`）挂载于 `/mnt/scratch`，fstab 按 UUID 配置 `nofail,noatime`。该盘登记为 i9 本地 scratch，不与 Studio 权重盘或备份副本混为一类；实际用途、保留策略和故障恢复尚未验收。


## 目标放置与原架构挂接

| 资源/实例 | 目标与容量起点 | 域/池/中心 | 不得推导的结论 |
|---|---|---|---|
| app-hv-01 / app-hv-02 | 两台 13500HX 生产应用宿主；各32GB/1TB为计划假设，CPU正式型号仍实机核对 | D-L 的单位个人实验范围；CPU/VM池；C05维护、C07交付、C01数据、C08观测 | 不是单位业务数据准入；不因两台主机就构成PVE集群、自动HA或无损接替 |
| prod-core / prod-services | 6vCPU/12GiB/64+192GiB；4vCPU/8GiB/64+192GiB；Docker/Compose在Ubuntu来宾 | C07多环境；C04隔离凭据；C01持久数据 | VM ID、地址、存储ID仍无真实绑定；两VM合计20GiB/512GiB虚拟盘不是物理可恢复容量证明 |
| UM870 / staging-01 | 保留既有PVE、VM、网络和磁盘；新建或复用预发从4vCPU/6GiB/64+128GiB起步 | D-L；执行/预发/有限恢复池；C05/C07/C01 | 容量不足可延后；不能重装既有宿主，不能承诺完整接管两台生产 |
| ops-01 / 235H | 12GB LPDDR5/512GB为包内用户报告；轻量监测、服务目录和部署管理 | C05/C07/C08；C04凭据引用 | 不建立第二dispatcher/服务库；生产、模型请求和备份不强制经过它；离线不拖垮业务 |
| 两台 Studio | 用户已确认同在单位；目标稳定交互与批处理/评估两个独立API节点，具体分工待验 | D-L；Apple推理池；C02主责、C05维护、C03/C04连接准入 | 不合并内存；不声称两地容灾、自动切换、匿名端点可生产接入或已满足adapter合同 |
| 旧Intel Mini Bot | 包内八worker是容量目标，先1–2台已验证worker | D-L；执行池；C06/OMO准入，C05维护 | 包内编号不映射实物；现有bot-05历史为PBS/infra，必须保持身份与保护等级，禁止改成可牺牲worker |
| i9 / MBP | i9构建重任务，MBP开发管理；型号按原锚点 | C02/C05/C07；原项目与原生任务控制 | MBP不成为生产常驻依赖；不从包内型号覆盖现有物理身份 |
| 家庭Mini / HA / 小米 / NAS | 原位保留；HA迁移暂停；原生控制、本地规则和家庭资料继续原权威 | D-H；C12/C01，C03/C04约束，C08获准展示 | 不默认HAOS VM、盒子刷机、设备重置、家庭网段调整或家庭资料迁单位 |
| 云端与CUDA/知识/研究/创作资源 | 保留原全景规划与已核来源 | D-C及原资源池；C09–C11/C13–C15继续原职责 | 新包未覆盖的中心不删除、不判已完成 |

包中的 office/home/cloud/lab 是部署与环境的混合词表；本轮映射到既有三部署域及运行环境轴，不新增第四部署域。“实验”若指独立物理地点，按实际地点、owner和数据许可挂到D-H、D-L或D-C实例及环境，不能仅凭词名归入单位域或合并家庭/单位授权。

## 替换的目标与保留的证据

1. 算力专项原“家庭Studio作为长期模型归档主库、两地Studio拓扑”的未来放置被本次目标替代。历史位置、性能和同步回执保留原时刻；新权重主库、缓存、独立备份由C01/C02按实际存储和域许可选定，家庭NAS不成为单位在线数据库跨网盘。
2. 旧候选 `HW-P3` 的“安装UM870”不再作为执行动作：保留系统与已存在功能VM，按T01/T06做保护性容量核验。`HW-P5` 的bot-05冷备角色与现有PBS身份需原owner逐项裁决，不能滚动刷写。
3. FIB-01至05继续保留原来源和验收缺口。新包T/S/H不是其替代编号；T09/T10提供S-B/FIB-05候选业务切片，T08/T12为C01恢复证据，T07/S03/H06可提供C08来源；必须有来源ID关联才复用。
4. 当前C03诊断、C08读数语义代码修复保留；它们不是T02网络已通、T07已部署或新平台已验收。包内Linux collector不能用于macOS/HAOS/NAS/网络设备。
5. 包内PVE 9.2、Ubuntu 26.04及监测/保留阈值是来源计划值。实施前依目标兼容矩阵与官方支持重新确定，不在本轮升级运行系统、不覆盖既有TTL/租约/告警语义。

## 三线实施顺序与当前可做事项

任务逐项输入、输出、验收、依赖及原责任面见 [29项任务对照](HOME_OFFICE_V3_TASK_CROSSWALK.md)。全局顺序仍读 [SEQUENCING](SEQUENCING.md)。

- **准备入口**：T00接续已完成资料归档、权威识别与差异分析这一部分；授权连接、owner与正式工作项绑定仍需核定。不能把整个T00升为validated。
- **单位T线**：T01/T02可先整理原身份/服务/数据/备份范围，未到货字段保留未知。T03/T04/T07的目标机配置等待到货验机；T06在UM870现有余量和授权成立后可独立推进。T08验证异机备份及基础隔离恢复；T09由原产品owner选一个已有项目，在原生准入后构建预发；T10在候选业务全数据恢复通过后才开放正式写入。T11小批Bot；T12故障演练；T13交接。
- **Studio S线**：S00做搬迁后的身份/数据/依赖核对与独立备份；S01补家到当前单位端点的实际试用证据，不伪造“搬迁前已通过”。S02仅核迁后接线、管理、服务与家庭必要依赖处理的缺口，物理移动采纳用户已完成说明。S03沿C02现有路由与adapter合同接入两个独立端点；S04测并发、首请求、重启解锁、链路/站点故障；S05交接。证据可并行采集，接入/配置按原项目准入串行。
- **家庭H线**：H00/H01/H02保留原位盘点、故障分层和备份；H03可记录继续原位及未决原因，但不能伪称已完成修复分支验收。H04/H05仅在已有明确修复授权时执行原位修复/复验；迁移分支整体延期。H06/H07的非迁移功能、恢复、稳定观察按目标许可独立安排，未取得证据保持未验收。
- **总体F线**：F00引用T13、S05、H07逐线结果。延期/等待硬件如实保留，不能用其中一条完成宣布全系统落地。

### 实施前的具体输入与责任边界

| 输入 | 原责任面 | 缺失时影响 |
|---|---|---|
| 新主机到货、目标盘身份、已有数据和安装窗口 | 现场执行者 + C05 | 只暂停对应主机安装，不暂停资料整理/Studio迁后核验 |
| 现有资产/锚点/fleet/Ops逐项身份对照 | 各清单owner | 不登记新关联、不按逻辑编号下发；尤其保护PBS/infra |
| 应用源码owner、正式工作项、业务范围与环境批准 | C13/C06原生流程 + C07 | 不构建生产发布，不接管他人run；继续离线准备 |
| 网络区/端口/访问主体/数据分类与受控连接 | C03/C04原权威 | 不猜IP、开放端口或将单位授权扩到家庭 |
| 独立备份目标、RPO/RTO与恢复责任人 | C01业务/数据owner | 不开放正式写入；可并行配置无业务数据的候选环境 |
| 家庭修复/设备动作及测试窗口 | home-agent/家庭管理者 | 不执行迁移或设备动作；独立阅读与候选计划可继续 |

## 服务、数据与恢复合同增量

服务目录复用原注册表，逐服务引用owner、原ID、环境、物理实例、入口、依赖、数据/状态根、固定artifact digest、启动链、资源、备份和RPO/RTO。ops-01可发现/展示，不能把源状态复制成第二写者。

长任务沿原C06入口，区分受理、排队、执行、成功/失败/取消与租约；客户端离线不抹去已受理任务；重试必须幂等并绑定任务/attempt，凭据按服务动作限定。批量Bot只能在首个真实任务和异常重试无重复副作用后扩围。

数据库一致性备份、VM配置与磁盘、附件及外部挂载分别列入保护范围；RPO目标、作业周期、实测损失窗口与RTO分开。T10首次业务写入前，候选应用及必要数据库/文件须先在隔离目标恢复并通过功能核验。T12上线后综合演练不替代此前首次恢复门。

数据盘或远端存储未挂载时，相应应用/备份应停止，避免写入系统盘同名空目录；恢复组合须覆盖数据库、附件引用和外部挂载。Intel到AMD UM870恢复另测CPU模型/指令集兼容，不默认在线迁移。

恢复副本隔离真实调度、worker领取、本地设备、小米云控制及通知；不只断LAN而保留云凭据。正式接替先证明旧writer停止/隔离，再启用新writer；旧主恢复不自动回切。UM870按实际容量验证有限恢复，不承诺全量接管。两台Studio同单位共享供电/网络故障域。

## 里程碑与验收矩阵

| 里程碑 | 对应任务与中心 | 本轮状态/可接受证据 |
|---|---|---|
| M0现状可见 | T00–02、S00、H00–01；C03–05/C08 | 仅资料整合已完成；位置/到货状态为用户报告，其余逐目标采证 |
| M1数据可恢复 | T08、H02/H06、S00；C01/C04 | 备份能独立取得、密钥只引用、隔离恢复含实际数据与耗时；当前未新增恢复证据 |
| M2平台可管理 | T03–07、S03、H04保留分支；C05/C07/C12 | 身份、版本、配置、启动/网络、管理路径和余量；新主机待到货 |
| M3首次可用 | T09–11、S01/S03、H05–06；C02/C06/C07/C12 | 一条真实业务、正反权限、单writer、Bot幂等、家庭必要控制；历史smoke不代替完整链 |
| M4稳定交接 | T12–13、S04–05、H07、F00；C08/C15 | 逐线业务责任人接受、故障和恢复、限制与延期；未满足保持PARTIAL |

故障用例沿原系统留证：DR-01 ops离线、DR-02 Bot租约/重试、DR-03另一生产主机隔离恢复、DR-04 UM870有限恢复、DR-05备份目标失败、DR-06 NAS失败、DR-07重启/供电、DR-08存储告警。执行前确定窗口、目标和回退；不将测试建议当设备动作授权。

Studio还需模型/版本/上下文/并发/排队/鉴权、FileVault解锁→网络→后台服务→首请求、夜间/周末链路与家庭必要离线功能。HA保留修复也需独立恢复与原失联周期观察；周期不明报告实际观察时长，不以短测结项。小爱/控制屏型号与集成能力未核，不承诺任意HA界面或全设备离线控制。

## 文件与任务整合方式

- 本文承接本次目标变化；任务对照保留来源29个ID并加来源限定 `HOP3/Txx`、`HOP3/Sxx`、`HOP3/Hxx`、`HOP3/F00`，避免与BET/FIB/旧WP重号。
- 原 `.omo/task-pool.json` / `TASK_POOL.md` 的61项离线候选保留来源与历史状态；本次不将包任务导成第二活跃账，不覆盖正式Broker。后续每项实际工作映射原仓正式工作ID，工作状态只由原生owner推进。
- 归档材料、两张整合文档、全景/部署/算力专项与START_HERE入口共同更新；现场资产表和运行注册不按计划改写。旧文档矛盾由本次修订说明限定目标有效性，历史测量不篡改。
- 技术复审与仓内文档/来源/DAG检查通过后，本轮可声明“规划整合已交付”；实机部署、业务结果和F00总体交接继续按以上证据验收。

## T00/T01 执行工具采用门：离线验证结果

在已静态审阅的临时副本执行 `python3 -B scripts/validate_package.py --json` 返回exit0、`valid=true`，并明确 `scope=local_package_structure_and_planning_consistency_only`、`runtime_validation_performed=false`、`real_host_readiness=not_evaluated`；`python3 -B -m unittest discover -s tests` 实跑42项全部通过。测试只加载validator/renderer，临时目录夹具写入，不运行collector/Ansible，不连接设备。源归档与本地展开副本保持原字节。

| 工具 | 当前结论 | 正式采用前的必要工作 |
|---|---|---|
| validate_package.py | 离线结构/规划一致性通过 | 原包计划仍含搬迁前顺序与HA候选分支；validator的绿不能验证本轮用户覆盖或实机状态，用户覆盖以本文为准 |
| render_ansible_inventory.py | 仅离线候选生成；42测试不证明安全部署 | 收紧node_kind=ops仅允许ops-01；将身份/hostkey布尔确认与当前目标、实际指纹/证据时效绑定，不能把布尔值当授权；输出保持临时文件（不允许任意覆盖路径/父目录软链）；SSH信任由原执行器实际校验，禁止用关闭host-key检查替代；原清单owner确认后才供执行器消费 |
| collect_host.py | 未执行、未纳入正式探针 | 按本仓`_bounded_read.py`替换`subprocess.run(timeout=...)`形状并约束可能阻塞的文件读；保留Linux角色/来宾虚拟化证据，不用于macOS/HAOS/NAS/网络设备；`--include-pve`中的`pvesm status`还可能经存储插件探测远端，不能称纯本机离线读 |
| ubuntu-baseline.yml | 未执行 | become/apt/目录写入与Guest Agent启动均是目标机变更，需真实身份/地址/主机密钥、提权通道及窗口；check mode不替代安装与功能验收 |

后续修订进入本仓现有L1工具责任面并经独立代码审查；原包不就地修改或部署。优先只为T01核实Linux主机与T05/T06/07的已核目标生成器做最小适配，避免引入第二套资产/任务主库。相关回执只证明包与工具候选，不能使29项任务变为configured/validated。

## HOP3/T01 本仓Linux采集候选实现（2026-11-07）

已完成本仓适配候选 `ops/home-office/collect_host.py`，使用方法与完整依赖见[工具说明](../../../ops/home-office/README.md)。原包文件保持原字节；上表对原collector的缺口仍适用于归档版，本仓候选不再使用其POSIX等待形状或无界文件读取。

候选复用 `scripts/_bounded_read.py`；该共享层新增可选 `max_output_bytes` 流式合并stdout/stderr上限，不改变旧调用默认路径。超限明确失败并标记，超时/缺失/不可读不折成功空值；固定Linux命令，无任意命令入口。CPU特性读不到为null，机器ID仅给摘要及未验证状态；网络/PVE读取默认关闭。报告保留包renderer要求的v1字段，但不补足renderer的身份/时效/SSH信任缺口。

独立代码复审 `[CLEAR / APPROVE]`，并额外验证子孙进程组清理。独立worktree审阅后四文件逐字节回填；主树44项定向合同通过（12项新collector/限量合同、19项子进程合同、10项旧读取/模块卫生、3项变异锚点），项目检查61项与diff检查通过。未运行collector真实盘点、SSH、PVE或配置命令，未部署/提交；新主机到货与身份/窗口确定后才可由原owner下发完整依赖并采证。T01仍未现场验收；renderer与playbook采用门继续保留。

## HOP3/T05–T07 离线部署清单候选实现（2026-11-07）

本仓新增 `ops/home-office/render_inventory.py`，输入/命令/采用边界见[工具说明](../../../ops/home-office/README.md)。归档版renderer保持原字节，其布尔身份确认及宽目标集合不直接采用；本仓版本只输出候选JSON到stdout，不写清单文件、不联网/SSH或运行Ansible，不创建活跃设备/任务库。

目标严格为prod-core、prod-services、staging-01三个Ubuntu来宾及ops-01；Ubuntu版本候选沿来源限定24.04/26.04，不代表运行版本已经核实。每个选中目标需要原锚点、报告原字节摘要、机器ID摘要、OS/hostname/role与guest虚拟化证据、带时区时间、明确的证据最大年龄，以及原known_hosts的exact/hashed记录和指纹；报告、锚点表和信任文件按本次原字节摘要绑定。摘要不符、未来/过期/无时区、PVE、目标不在计划内、重复地址/锚点/克隆machine-id等均拒绝整批，无部分清单。布尔verified字段不代替这些证据。

信任文件路径保守限定安全ASCII绝对路径；匹配revoked/CA/无法证明的通配信任及同目标多key冲突拒绝。候选SSH参数关闭用户SSH配置与额外系统信任，严格校验指定known_hosts并禁主机密钥更新；凭据/代理由原执行器受控提供，不能覆盖信任限制。文件、目标和执行环境之后仍可能变化，故生成成功不证明实时身份认证或获准部署；原包playbook还未做machine-id执行前比对，不能直接以此PASS运行。

独立复审 `[CLEAR / APPROVE]`，46项renderer及既有合同通过；按字节回填主树且保留原README前文后，采集器/renderer/有界读取的68项整合合同全部通过，project_check61项和diff检查通过。新主机未到及身份未登记时仍无真实可部署输入；未运行实机采集、SSH、Ansible或部署。下步沿原C05/C07准入适配执行前来源/主机身份复查与Ubuntu基线，保持到货前离线准备。

## HOP3/T05–T07 执行前复核与Ubuntu最小基线候选（2026-11-07）

本轮接续实现 `verify_baseline_candidate.py`、`target_preflight.py` 与 `ubuntu-baseline.yml`，参数及完整依赖见[工具说明](../../../ops/home-office/README.md)。它们只服务原定三个Ubuntu来宾及ops-01，不扩展为PVE安装器、Studio管理器或家庭迁移工具；新主机到货、原身份登记、受控执行环境及对应现场授权仍是前提。

执行分三步：控制端重读原报告/anchors/known_hosts并重算完整候选，核对本次连接；不提权读取目标当前machine-id摘要、hostname、Ubuntu版本、虚拟化、PVE排除及目录/guest通道；再重查来源并比对现场读数。任何一步失败都不进入配置块。Play不预采集facts、不全局become；`--check`明确执行上述只读身份门并跳过整个配置块，仍需要现场连接授权，不能证明安装成功。

正常配置块仅安装ca-certificates/curl/python3，固定`/srv/apps`缺失时建立root:root0750，已有目录保留内容与owner/mode，文件/软链及不可读状态拒绝。Guest须同时证明KVM/QEMU与QGA字符设备/sysfs名称才安装并启动guest-agent；ops裸机不处理QGA。收尾读取版本并断言目录安全及元数据守恒、guest服务active；不处理磁盘、网络、SSH、防火墙或重启。

独立审阅发现了真实生产者/消费者缺口：原collector把systemd-detect-virt的裸机none/rc1折成失败空值，而基线需要可核的裸机证据。仅该固定命令成功完成、退出1、输出none、stderr为空且无超限/超时的组合可保留为`status=nonzero`与完整读数；其他非零仍为错误。回归应从collector真实函数的注入执行结果进入验证器，不能只手写一个生产者不可能输出的绿夹具。

独立Agent复审 `[CLEAR / APPROVE]`，报告 `.omo/evidence/hop3-baseline-code-review.md`；七文件逐字节回填且原README前文保留，renderer与共享helper未改。主树98项定向合同全部通过（26.631秒），project_check61项通过，计划覆盖drifted=false/引用缺失0。隔离Ansible Core2.22.0空inventory语法检查通过；临时投影仅保留首个localhost门和断言，正常输入ok2/changed0，注入关闭host-key检查的SSH参数在首门exit2拒绝（预期反例），两者均无remote任务。最终回执 `.omo/evidence/hop3-baseline-integration.json`。

阶段复盘：未知kernel形状被接受、裸机返回码语义、虚构绿夹具、夹具时钟和目标诊断丢弃均在审阅/测试中发现并修复；不靠放宽时效或忽略失败来变绿。隔离Ansible版本仅用于本地验证，不是生产选型。未运行目标collector、真实SSH/Ansible、安装或部署，未提交/推送；不将离线结果写成T05/T06/T07已配置或验收，也不改变三域、七池、十五中心及原生writer归属。

## HOP3/S00 续核：fleet位置、既有配置包与原Ops接入缺口（2026-11-07）

本轮独立只读审计报告已复核：`.omo/evidence/hop3-studio-native-access-audit-20261107.json`、`hop3-studio-existing-backup-audit-20261107.json`；阶段回执为`.omo/evidence/hop3-studio-stage-20261107.json`。不重写此前S00来源回执或历史测量。

- **位置登记已对齐**：fleet-ops原事实源中studio-01此前为home；现已在独立worktree修正为lab，并追加用户2026-11-07位置确认，经独立复核回填该仓原清单及生成nodes.json。其余28台逐值不变，目标IP/alias/key/role/status不变，SSH/Ansible生成物字节不变；原生成器check与16项inventory合同通过。unit-studio-01原本lab，保持。历史Tailnet名studio-home-01不改名，不代表家庭位置，也不代表服务通过。
- **访问仍不可判**：当前MBP执行环境两次严格host-key本地ssh-G均exit255，原因No user exists for uid501，未发起远端连接。不能以它宣判两机离线；不修改系统用户、不换传输绕过collector范围或主机密钥验证。
- **历史配置材料可读**：当前宿主存在3份2026-10-27配置archive与回执，摘要均匹配，普通成员全部可读，包内容集合相同。它们缺Studio物理来源证明；本机原异机拉取目录/last-sync/恢复回执缺失，仅说明此宿主缺对应证据。bootstrap原有软链契约能解释snapshot与pull不同文本路径，不能据本机缺链判远端路径坏。配置包不覆盖权重、完整认证、业务数据或整机恢复；S00当前双Studio独立恢复仍UNPROVABLE。
- **原Ops接入存在真实代码缺口**：当前main/health/resource未消费节点各自ssh_user/key_path，固定root与共享key，远端仅读Linux/proc。原DB没有两Studio本次身份/资源历史，旧is_online=0和静态upsert刷新出的heartbeat不是当前可达性证据。本轮修复沿这条既有健康/资源链，不另建新探针、设备主库或派工器。
- **发布边界明确**：本机Ops LaunchAgent声明启动主树main，node_health.sh又逐周期从主树读取。常驻服务当前是否加载尚未核实；即使不重启，覆盖该脚本也可能改变已调度行为。因此本次代码只留隔离工作树待验证/发布，不把主树回填称作离线操作；不自动运行cycle、通知或热保护。家庭Mini/HA保持原位，新主机安装继续等待到货。

### 原Ops修复候选的最终验证与发布前置

候选已在managed worktree `/Users/xiamingxing/.codex/worktrees/57eb/work-agent` 实现：main/health/resource消费原节点SSH配置，共用固定Linux/Darwin只读协议；Darwin实际页大小参与内存口径，CPU仍为load average，内存占比不冒充系统memory pressure；错误/缺项保持null。未知贯穿主循环、SQLite NULL、dashboard及SwiftBar问号，不触发虚假的offline/recovered翻转；静态upsert不再刷新活体heartbeat。wrapper固定系统Python，两个观测模块均通过全新隔离解释器的绝对路径加载/调用核验；温控动作和阈值不变。

系统Python3.9.6下152项定向整合合同全部通过（10.756秒：Ops73、热保护12、有界调用19、模块卫生3、目录归属45），shell语法和diff检查通过。Linux/Darwin正负分支由临时工具替身实际执行共享命令，包含16KiB页、缺字段、非零伪stdout、ICMP超时但SSH成功、UID错误、三态与旧已知翻转；测试中的cycle/poweroff日志来自临时state与替身，不是真实动作。独立Agent代码复核CLEAR，报告`.omo/evidence/hop3-studio-ops-review-20261107.md`。

本地候选源码overlay为`.omo/evidence/hop3-studio-ops-candidate-20261107.tar.gz`，manifest列明10文件摘要、目标原字节前置及共享helper摘要；仅在内存重读成员核验10/10一致，未解包或应用。它不是独立生产release、不授予部署权。主树原Ops源码基线摘要保持不变；fleet位置修正与Ops源码发布分开记账。发布仍由原运维入口在受控窗口处理常驻进程、源码与启动链，取得新周期的当前身份/读数与故障反例回执后才可宣布生效；当前UID上下文及双Studio现场验收未解决。

## HOP3/S00 与 C02：本地工具修复和历史包复核（2026-11-07）

本轮落实可独立进行的两项源码修复：原 Studio 追加备份链增加 `--verify-only`，限定正规文件、流式摘要与有界读取，拒绝链接/FIFO/路径逃逸/残缺包；同步仍走原白名单与追加复制，使用严格 SSH 主机密钥检查和原子回执。空环境目录回退默认，显式空目录拒绝。健康读者将新鲜回执标为自报未验证，缺失恢复结果为 UNKNOWN，不再因时间新就宣称异机备份已验证，也不在同步时裁决全局恢复状态。完整源码依赖与用法见[Studio 工具说明](../../../ops/studio/README.md)。

算力探针同时核对原域范围、采集策略及 `read_system_facts` 动作；直接调用也复核，SSH alias 收紧并强制严格主机密钥检查，失败不由 stdout 升格为成功。原资产许可与数量未修改，不扩展到单位设备或家庭动作。

两项经隔离实现与独立源码复审 CLEAR/APPROVE 后，9 个文件按审阅摘要回填主树。主树 147 项备份/恢复审计/Studio/有界进程/模块合同及 99 项算力合同全部通过；最终算力测试的 SSH 阻断器命中 0，原有自检测试已用 transport 替身，未删测试。早期测试曾存在未替身 SSH 路径及默认 home 读取，已披露并修正，不将后续隔离结果追溯成“全程无真实调用”。

实际以新入口只读校验本机已有三份历史配置包，均为 LOCAL_ARCHIVE_DIGESTS_VERIFIED；前后文件集合、内容摘要、mode、mtime 与目录 mode/mtime 一致。该结果不证明当前 Studio 来源、独立物理故障域、覆盖完整性或恢复成功。本轮未运行真实同步、完整 health、远端部署或服务切换；已审 Ops 候选仍未发布。S00 现场验收、新主机到货和家庭 Mini/HA 原位约束继续保留。

阶段证据：`.omo/evidence/hop3-local-tools-integration-20261107.json`、`hop3-local-tools-code-review-20261107.md` 及其测试/只读读回文件。后续由原 owner 在有效执行入口和窗口下发布完整工具依赖，再验证真实同步与独立恢复；本轮源码完成不将 29 项任务或原 61 候选升为已验收。

附加检查：项目筹备检查61项及diff检查通过；规划覆盖读数另报 `drifted=true`（6个探针未登记、41个面未匹配sweep，引用缺失0）。该读数保留原JSON，不据退出码0声称全仓全绿；本轮未修改相关登记表或sweep，待其原owner核对。
