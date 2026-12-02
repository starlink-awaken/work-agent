# 全舰队统一访问命名与分层迁移方案

**11月25日客户端执行更新**：hub的本机SSH适配、持久iTerm生成器/profile与SwiftBar入口已实际发布并复验；Studio仅显示子集已发布，SSH/iTerm兼容及系统同步授权分别处理。最新实际回执与边界取[11月25日配置交接](2026-11-25-router-and-fleet-tuning-handoff.md)，下方v5保留原阶段状态。

日期：2026-11-24｜版本：v5 首台准入及中枢原生链｜状态：`FIRST_PVE_ADMITTED_HUB_NATIVE_CHAIN_VERIFIED_OTHER_CLIENTS_PENDING`

用户已明确要求全面更新现有命名。本方案推荐统一日常访问名称为 **`<site>-<kind>-<NN>`**，先落新增SSH访问别名与人可读目录，再分批迁DNS/Tailscale，最后单独评估可迁的OS主机名。原canonical资产ID作为稳定兼容键保留，不能以“保留旧名”代替此次统一访问入口的建设，也不以命名更新批量改PVE节点/集群/证书。

本文给出完整旧→新映射和执行次序；本次作者仅更新文档；现场执行由主代理记录。正式inventory、DNS、Tailnet policy不由本文作者修改。消费者审计已完成；新增别名/展示字段/生成投影代码已独立复核CLEAR并部署本机SSH/iTerm/HawkUI/SwiftBar入口；Tailscale后台10台名称已真实更新。较晚hub已guarded发布并经原生采集与MBP自动同步验收；其他Mac客户端仍待各自发布，不能写成全舰队发布。本表不是第二个资产数据库或运行态完成账。

## 1. 推荐的统一规则

- **格式：** 全小写、短横线分段、两位序号，如`unit-hv-01`、`home-mac-01`、`cloud-vps-01`。序号在同site/kind内唯一，退役后保留历史，不随任务优先级或当日在线数量重排。
- **site：** `unit`单位实验站、`home`家庭站、`mobile`移动设备、`cloud`云端。原清单zone=`lab`映射为访问分类`unit`，不擅自改变原schema枚举；临时带回家装机仍属unit。
- **kind：** `hv`虚拟化宿主、`ops`维护节点、`mac`Mac、`pc`其他个人工作站、`phone`移动电话终端、`node`通用节点、`bot`既有bot编组、`vm`已知VM、`nas`存储、`vps`云主机；网络设备使用`router/switch/ap/cpe/mifi`。不再加一套cpu类，CPU用途用标签。
- **身份与访问分开：** `285h-01`仍是原canonical ID；`unit-hv-01`是新的统一访问名。位置/类别调整时，访问名可以受控迁移，canonical ID与历史凭据/回执不因此变更。
- **标签描述细节：** 型号、OS/版本、内存、用途、provider/region、维护状态归元数据，不不断加入名字。Tailscale权限tag不是普通分类标签，需独立policy治理。
- **实际与计划分开：** 34项目标覆盖已发布入口及受状态门控的计划名；20时TS后台10台更名、28个eligible本机新SSH名与相关消费者见§3.1/3.2历史；21时首台准入、iTerm30及中枢原生链见§3.3。其余候选不证明已发布/已建DNS或已改TS名；`proposed/optional/unregistered`不因取了新名而变active。

## 2. 方案比较与明确选择

| 方案 | 结果 | 取舍 |
|---|---|---|
| **有序统一外部访问名＋保留内部ID** | 人只需记新体系，原自动化和证据有兼容键；逐层迁移有回退 | **推荐并作为此次执行目标**，先可审阅地新增aliases/目录，不停在只讲旧名 |
| 内部ID、SSH、DNS、TS、OS一次性全改 | 表面统一，但PVE/证书/监控/任务消费者同时承担断链风险 | 不作为本次默认，OS/PVE改名单列窗口 |
| 只保留原名、补一份对照表 | 改动少，但仍继续使用硬件名、旧站点名和重复别名 | 不足以满足此次全面更新，只作为迁移前兼容基线 |

原[fleet清单](../../../../fleet-ops/inventory/hosts.toml)继续唯一；新增访问名由清单与生成器承载。已完成的消费者审计确认旧id贯穿state/alert/endpoint外键，应保持不变；执行lane已开发`access_name/display_name`及相应投影并独立复核CLEAR，代码及本机入口已部署；9个已匹配host的TS事实纳入本轮清单收敛，旧id不改。`ssh_alias`先保留运行契约，不另造名称注册数据库。

## 3. 当前实测、范围与兼容锚点

本轮tomllib筛选读取原SSOT的id/aliases/ssh_alias/role/zone/LAN/status及原Tailnet声明，并对照[物理锚点](../../../config/machine-anchors.json)。当前快照host表34项，以下§4完整覆盖这34项；这是本轮读数，不是长期固定总数。未知实物和网络设备另列§5，不混入已纳管host数。

- **285h-01已授权且完成统一TS名试点：** 主代理执行`tailscale set --hostname=unit-hv-01`返回0；MBP随后实测peer DNS名`unit-hv-01.tail0483a1.ts.net.`、IP仍`100.101.117.120`、Online=true，原认证已Running，OS仍`285h-01`。`2026-11-24T20:16:01+08`更名后读回：新完整FQDN及TS IP的22/8006各TCP OPEN，新短名三次`tailscale ping`经`192.168.77.33:41641`均1ms直连；ED25519指纹保持。CorpDNS/RouteAll/RunSSH仍false、resolver仍`.77.1`、四服务active；该20:16阶段尚无SSH免密认证证据，较晚实际严格认证见§3.3。这是20:16首台试点结果；20:32较晚后台10台更新见§3.1，业务/权限矩阵仍另验。
- **MBP实际：** 20:32后台/peer较晚读回新TS名`mobile-mac-01`、新FQDN`mobile-mac-01.tail0483a1.ts.net`且22OPEN；较早Self.HostName=`mbp`/旧DNS为历史。真实后缀`tail0483a1.ts.net`、MagicDNS已启用，OS未在本轮更名；原`mbp-master`声明由清单owner收敛。
- **首台PVE OS/FQDN保持：** 已安装的`285h-01`/`285h-01.unit.internal`、持久`.77.33`及两次重启通过。本次统一访问名是`unit-hv-01`，不直接改OS名、PVE节点、hosts/证书。
- **当前DNS边界：** 本地仅两条静态记录已验，完整`unit.internal`/服务区未上线，路由公网DNS间歇故障仍单列。新增统一本地名要按DNS能力/owner另实施。
- **原aliases处理：** 正确的旧canonical/SSH/aliases保留兼容；曾误指同机的`studio-02`、`unit-studio-02`等错名不复活，不把它们当真正第二台Studio。

下面的“原状态”来自SSOT，不代替今日联网/角色验收；“当前入口”是登记或已实测的旧入口。云主机provider/region仅作标签，表内不写凭据、认证URL、个人邮箱或不必要公网地址。

### 3.1 Tailscale后台实际更新：10台，不等于34台均已在线

`2026-11-24T20:32:37+08`主代理通过Chrome完成并全刷新后台；MBP私有双证据回执为`~/.local/state/work-agent/closeouts/20261124-fleet-naming/tailscale-admin-final-readback.json`。10台全部使用统一新名，前后IP集合一致；其中9台对应原host、1台为既有iPhone。未改到期策略、ACL/routes或OS名，不能把后台名称保存当作SSH登录或离线机器可达。

| 原canonical / 终端 | 后台已确认新TS名 | 此次连接证据与限制 |
|---|---|---|
| control-01 | `home-mac-01` | 新完整FQDN的22 TCP OPEN |
| studio-01 | `unit-mac-01` | 新完整FQDN的22 TCP OPEN |
| infer-01 / MBP | `mobile-mac-01` | 新完整FQDN的22 TCP OPEN |
| 285h-01 | `unit-hv-01` | 新完整FQDN的22/8006 TCP OPEN；首台1ms LAN直连另有20:16回执 |
| compute-i9-01 | `unit-node-04` | 离线，仅后台新名确认，未验可达 |
| embp2014 | `home-mac-02` | 离线，仅后台新名确认，未验可达 |
| bot-01 | `unit-bot-01` | 离线，仅后台新名确认，未验可达 |
| unit-studio-01 | `unit-mac-02` | 离线，仅后台新名确认，未验可达 |
| y7000p | `home-pc-01` | 后台提示Expired Nov 21；需本机重新认证，未擅改到期设置，不能按peer在线标志当作管理可达 |
| 既有iPhone，无服务器canonical | `mobile-phone-01` | 移动终端分类，离线仅名称确认；不加入服务器inventory，不增加§4的34项 |

`muse`本轮控制台未出现，保留待核；未观察到的其余资产不冒称已注册/已改TS名。9个匹配host的新TS名与§4统一访问名一致，SSH别名/目录/Ansible/iTerm部署和DNS服务发现仍另验。

### 3.2 20时v4本机部署历史：保留身份与旧连接契约

本节保留20时的原始分母和未验边界；首台与hub的较晚状态取§3.3，不继续将本节“proposed/未发布”当作当前事实。

主代理已guarded copy 20份fleet-ops文件及5份dotfiles文件到原main，逐文件与review SHA一致；SSH配置追加10条Host行并原子部署。main代码身份为`DIRTY`，已有逐文件SHA冻结及回退备份，未commit/push，不用某个HEAD冒充完整部署身份。

| 面 | 已实际验证 | 仍未证明 |
|---|---|---|
| SSH兼容 | 69个旧别名全字段不变；28/28唯一eligible新名与原入口全字段一致，含两台VM、IdentityFile顺序及系统defaults | 不把34个规划名当作34个已生成入口；proposed PVE仍被过滤 |
| 新名真实SSH | home-mac-01 / unit-mac-01 / mobile-mac-01均StrictHostKeyChecking＋BatchMode执行hostname成功，分别返回原OS mini-home-01 / studio-01 / mbp | 不是只测TCP；未取得unit-hv-01的SSH免密认证证据 |
| iTerm实际文件 | Library内ssh-fleet.json由28到29 profiles，原27节点＋Base的GUID全部保留；生成/check/实际文件摘要一致 | 未直接观察App GUI重载，不声称菜单已刷新 |
| HawkUI | 已kickstart；初次等待超时后HTTP200恢复，实际/api/overview的29/29旧state节点显示统一名称；exec.enabled仍false | 没有启用派工或修改旧state数据 |
| SwiftBar | 符号链指向main，实际插件stdout 29个名称齐全，原state29数据未改 | App菜单重载未直观验证 |
| 本地验证 | 150项Python＋30项Bun＋3项Python消费者＋1项Node实际行为检查PASS，生成check PASS | 只覆盖本批相关检查，非全仓/全舰队全绿 |

MBP私有证据目录`~/.local/state/work-agent/closeouts/20261124-fleet-naming/`中留有`local-source-and-ssh-deployment.json`、`local-ssh-installed-acceptance.json`、`iterm-profile-local-deployment.json`、`local-hawkui-swiftbar-acceptance.json`、`online-new-alias-ssh-acceptance.json`。其他Mac/远端客户端未同步；Tailscale后台10名、host34映射、本机28个eligible SSH名、state29展示与iTerm29 profiles属于不同分母，不合并成一个“全队完成”。

### 3.3 21时v5：首台管理准入与中枢原生链

首台unit-hv-01在MBP LAN/TS与hub均通过严格公钥SSH；OS仍285h-01，77.33/TS100.101.117.120、服务端指纹及实例身份保持。21:13:46真实重启后再次核对网络、nomodeset与authorized_keys；PVE符号链接保留，仅加入两把既有管理员公钥，无私钥复制。21:38新增单个keyonly drop-in关闭SSH密码与键盘交互认证，sshd-t、两地fresh SSH、四服务及HTTPS复验通过；平台PAM密码未改。

- **准入与入口：** 首台active/tailnet/root/key入口已生成，role_deployed=false、无生产负载；MBP iTerm29→30 profiles，旧GUID全部保留。新旧两个SSH别名已真实验证，不重编号canonical。
- **hub兼容发布：** 原main guarded发布22文件，MBP合入12兼容文件；34稳定ID、43端点、6卷及家庭mini实际LAN31.184保留，库存SHA`5cce6806024f8e7a58564b72aabb69c78266d5619ba1039f6517ab9bc2048737`。hub gencheck、166项fleet测试通过；源仍DIRTY/逐文件SHA受审，未commit/push。
- **原生链：** hub既有300秒周期落盘30条host记录，ts1795528279.491282、collector control-01；MBP既有自动同步及HawkUI收到同批、stale=false、首台up/pwauth0/fails0、breaches全null。温度/互联网null仍未验，30条记录不等于30台全部健康；exec_enabled=false。
- **告警：** 新实测MagicDNS MATCH且旧finding消失后，仅本地resolve过时“unit-hv-01未登记”项，原生同步后旧行消失，其他告警保持；无外发或silence，不计发送验警。
- **第二台：** unit-hv-03安装失败、确切错误待取；32GB介质此前校验通过，仍须按本次错误诊断。77.35未在线、MAC未读回，proposed保持；其余客户端和GUI重载另验。

私有真实回执位于MBP的`~/.local/state/work-agent/closeouts/20261124-pve-ssh-admission/`，阶段细节取[首台closeout](2026-11-24-285h-01-first-boot-closeout.md)与[第二台诊断交接](2026-11-24-second-285h-install-live-handoff.md)。

## 4. 原SSOT全34项：旧ID→统一访问名

### 4.1 单位主要节点与现有VM（11项）

| 原canonical ID | 目标统一访问名 | 原状态/旧访问入口 | 当前事实或迁移限制 |
|---|---|---|---|
| `285h-01` | `unit-hv-01` | active；新旧SSH入口、TS实际`unit-hv-01` | 21时严格SSH/重启/仅公钥认证及hub原生链已验；OS/FQDN保持，role_deployed=false、无生产负载，详情§3.3 |
| `exec-host-01` | `unit-hv-02` | active；SSH `um870` | UM870/PVE、VM/磁盘保留；历史`.10`，不改PVE节点名/集群关系 |
| `285h-03` | `unit-hv-03` | proposed；SSH `285h-03` | 本轮第二台新机现场指派；Installation failed、确切错误待取；`.35`未在线/MAC未读回，proposed保持 |
| `infra-ops-01` | `unit-ops-01` | active；SSH `infra-ops-01`，aliases `235h/infra-ops` | 235H旧NAT/guard所在实物先核；`.31`历史，命名不授予新网关职责 |
| `285h-02` | `unit-node-01` | proposed；SSH `285h-02` | 机动保留，不按旧compute登记自动装Worker；`.34`仍计划 |
| `compute-i9-01` | `unit-node-04` | active；SSH `compute-i9`，TS实际`unit-node-04`（离线仅后台确认） | 统一用node类，purpose=cpu-compute；i9优先任务验收，不映射到285h-02，历史`.109` |
| `lab-gw-01` | `unit-node-05` | proposed；未部署网关候选 | 仅覆盖旧候选的访问规划，不恢复/激活旧LXC路线，不取代物理飞鱼星；`.30`继续保留 |
| `studio-01` | `unit-mac-01` | active；SSH `studio-ts`，TS实际`unit-mac-01` | 历史`.103`/旧`.104`，实际位置单位；旧TS与OS不一致先兼容，不按home字样移回家庭域 |
| `unit-studio-01` | `unit-mac-02` | active；SSH `unit-studio`，TS实际`unit-mac-02`（离线仅后台确认） | 真正第二台Studio，历史`.112`；与studio-01分别核实物/端点 |
| `vm-code-01` | `unit-vm-01` | active；原VM名`vm-code-01` | UM870已有VM101，保留原来宾/系统身份，历史`.11` |
| `vm-browser-01` | `unit-vm-02` | active；原VM名`vm-browser-01` | UM870已有VM102，保留原来宾/系统身份，历史`.12` |

node序号01为285h-02、02/03为未绑235H-B/x99候选、04为i9、05为旧lab-gw候选；序号是稳定规划，不代表部署顺序、等级或已启用数量。若候选实物核为已有资产，合并访问规划而非新增一台并重复占号。

### 4.2 原8台bot（8项）

| 原canonical ID | 目标统一访问名 | 原状态/旧访问入口 | 角色/身份边界 |
|---|---|---|---|
| `bot-01` | `unit-bot-01` | active；SSH `bot-01`；TS实际`unit-bot-01`（离线仅后台确认） | 历史`.21`，旧跳板/网关职责另核，不随取名退役 |
| `bot-02` | `unit-bot-02` | active；SSH `bot-02` | 历史`.22`，独立实例/SSH身份保留 |
| `bot-03` | `unit-bot-03` | active；SSH `bot-03` | 历史`.23`，实际worker能力另验 |
| `bot-04` | `unit-bot-04` | active；SSH `bot-04` | 历史`.24`，实际worker能力另验 |
| `bot-05` | `unit-bot-05` | active；SSH `bot-05`，hosts role=worker | 本仓历史按infra/PBS且无worker处理；角色声明冲突、本轮未连单位复验，暂不计可派工、不套worker初始化；ID保持 |
| `bot-06` | `unit-bot-06` | active；SSH `bot-06`，hosts role=backup | 历史`.26`，本仓执行池亦有登记，现场核职责，bot类名称不等于worker许可 |
| `bot-07` | `unit-bot-07` | active；SSH `bot-07`，hosts role=backup | 历史`.27`，同样先核角色差异，不以改名掩盖 |
| `bot-08` | `unit-bot-08` | active；SSH `bot-08`，hosts role=backup | 历史`.28`，同样先核角色与实物 |

### 4.3 家庭与移动设备（5项）

| 原canonical ID | 目标统一访问名 | 原状态/旧访问入口 | 事实与限制 |
|---|---|---|---|
| `control-01` | `home-mac-01` | active；SSH `mini-ts`，TS实际`home-mac-01` | 当前清单家庭hub，实际LAN`.31.184`，旧`.31.237`保留为历史；不能拿来顶替未绑单位M4Pro |
| `nas` | `home-nas-01` | active；家庭NAS，历史`.31.180` | 与单位NAS`.77.102`不同资产，不合并 |
| `embp2014` | `home-mac-02` | optional；SSH `embp2014-ts`，TS实际`home-mac-02`（离线仅后台确认） | 按原zone归home；optional不为统一命名强制上线 |
| `y7000p` | `home-pc-01` | optional；TS实际`home-pc-01`（Expired Nov 21） | 按原zone归home，OS/硬件作标签，不误并单位CPU节点 |
| `infer-01` | `mobile-mac-01` | active；SSH `mbp-ts`，TS实际`mobile-mac-01` | MBP当前有线`.77.2`，原primary`.77.100`为历史WiFi，接口分开；旧mbp-master声明由owner收敛，后台新名已核 |

### 4.4 全部云端条目（10项：9个VPS＋1个未纳管候选）

| 原canonical ID | 目标统一访问名 | 原状态/旧SSH入口 | 限制 |
|---|---|---|---|
| `tencent-sv` | `cloud-vps-01` | active；`tencent-sv` | provider/region归标签，保留原连接与认证方式，不改公网暴露 |
| `hk-vm` | `cloud-vps-02` | active；`hk-vm` | 保留原连接与权限，不按旧地区名重新编号 |
| `tencent-sh` | `cloud-vps-03` | active；`tencent-sh` | 同上 |
| `bj-aly` | `cloud-vps-04` | active；`bj-aly` | 同上 |
| `aly` | `cloud-vps-05` | optional；`aly` | optional保留，不为凑在线台数激活 |
| `bd-bj` | `cloud-vps-06` | active；`bd-bj` | 保留原连接与权限 |
| `bwg2` | `cloud-vps-07` | active；`bwg2` | 保留原连接与权限 |
| `bwg3` | `cloud-vps-08` | active；`bwg3` | 保留原连接与权限 |
| `tencent-light-01` | `cloud-vps-09` | active；`tencent-light-01`/alias `tencent-light` | 保留旧别名；不因新编号改云资源名或账单归属 |
| `muse` | `cloud-node-01` | unregistered；TS声明`muse` | 按原cloud区给中性候选；不猜实物/OS/用途，不归入已验VPS或自动纳管 |

## 5. 未绑定实物与跨表缺口：单列计划，不加入34项事实数

| 用户设备/锚点 | 目标统一访问名 | 当前状态 | 准入前条件 |
|---|---|---|---|
| 第二235H，235H-B | `unit-node-02` | planned/unbound，角色未决 | 找出旧infra-ops-01对应实物，核另台OS/盘/双口/guard后裁维护或专用路由；不同时算两角色 |
| 单位M4 Pro mini | `unit-mac-03` | planned/unbound | 核实际UUID/资产/旧M4锚点冲突；不从机型套家庭control-01 |
| x99 | `unit-node-03` | planned/unbound | 查已有资产/OS/hostname/物理身份后准入，不从型号猜ID/IP |
| 新bot之一 | `unit-bot-09` | 候选内部ID bot-09，未绑定 | 先物理标签/序列或系统实例/MAC映射，不默认已为第九台worker |
| 新bot之二 | `unit-bot-10` | 候选内部ID bot-10，未绑定 | 同上，不按编号占`.30`；新机先动态取址再独立保留 |
| 单位NAS锚点ugnas-unit | `unit-nas-01` | 原hosts缺条目；锚点OS为DH4300PLUS-F517 | 跨表缺口由原owner收敛，历史`.77.102`另验；不拿家庭nas顶替，不改厂家hostname/共享身份 |
| 飞鱼星 | `unit-router-01` | 新访问名计划，当前页面名MD5E为自定义名 | 当前已验router.unit.internal→`.77.1`保留，型号另核，不复用lab-gw-01身份 |
| 24口2.5G交换机 | `unit-switch-01` | planned/unbound | 核型号、管理地址/MAC、口速/VLAN；purpose=core-compute |
| 16口1G交换机 | `unit-switch-02` | planned/unbound | 核同类信息，purpose=app-access；不因两台交换机就称已隔离 |
| 腾达无线设备 | `unit-ap-01` | planned/unbound | 核WiFi客户端桥接/WISP/有线输出能力，purpose=wifi-uplink；不把WAN口号写名 |
| CPE | `unit-cpe-01` | planned/unbound | 管理地址在隔离WAN上游，旧`.77.1`需迁上游；不假设可装TS |
| 随身WiFi | `unit-mifi-01` | planned/unbound | 核实际以太网输出、型号/供电与上游；运营商不写入访问名 |

所有待定IP仍需查重/保留，不给候选虚构地址。`.30`为lab-gw拟占位、`.31`为infra-ops、`.33–35`已有285H规划，不能给bot10或其他未绑设备挪用。网络设备通常保留受限LAN管理，是否可装Tailscale另核，不因统一命名通告整网。

## 6. 五层名称各自怎样迁

| 层 | 当前/计划例子 | 本次行为与兼容策略 |
|---|---|---|
| canonical资产ID | 285h-01、exec-host-01、infer-01等 | 保留。回执、原Task/Claim、系统实例与物理身份仍可追溯；不批量重编号 |
| 统一SSH/人可读入口 | `mobile-mac-01`及已准入`unit-hv-01` | 20时兼容基线见§3.2；21时首台root/key新旧入口已真实认证，iTerm30，hub已受控发布并接入原生观测链；其他客户端逐批验收 |
| LAN DNS机器入口 | 新`unit-hv-01.unit.internal`→`.77.33` | 原285h-01.unit.internal保留；路由现UI有名称/IP静态表，不默认支持任意CNAME。按owner核能力新增A/映射并测TTL/本地解析，服务区不因此自动上线 |
| Tailscale机器名 | 首台现为`unit-hv-01.tail0483a1.ts.net`，旧名`285h-01.tail0483a1.ts.net`为历史 | **本轮后台10台统一更名已读回，9个host＋1个移动终端；OS未改。** 在线端口与离线仅名称确认分别见§3.1；未出现的资产继续逐台核身份/消费者再迁，不据后台保存宣称可达。MagicDNS不会自动保留旧名作alias，旧FQDN可能失效；不能承诺两个TS机器名长期并存 |
| OS hostname/PVE节点 | 首台285h-01/285h-01.unit.internal | PVE现名、cluster/hosts/证书本次不改。普通OS需另核服务依赖后分批迁，新装未绑设备可选统一OS短名；PVE新装按安装计划与节点owner裁定，不靠别名任务自动决定 |

home的LAN DNS需另验本地区域，可候选home.arpa；cloud没有已核受控公共域时先只建SSH/目录访问名，不编造公网FQDN。mobile在本站可有受限本地映射，跨站使用实际Tailnet入口。除§3.1已核10台新TS名外，其余新TS名采用同一已核后缀仅是迁移候选，不表示所有云/家设备都在此Tailnet。

**连接顺序不等于身份优先级：** 同LAN大数据可用明确LAN路径，跨站用已核TS路径；不做“谁先响应就信谁”的自动切换，不替换SSH指纹。站外解析到77地址不自动获得路由。

## 7. 服务名、VMID、标签与自动准入

- 机器访问名描述设备，服务名描述业务：可候选`app.svc.unit.internal`、`models.svc.unit.internal`、`backup.svc.unit.internal`、`files.svc.unit.internal`，由原服务owner核实际后端/端口/认证/健康后建立；不能默认都指首台PVE或自动开放NAS共享。
- 现有VM01/02的新访问名不改变VM101/102。新VM/CT命名可沿`<site>-vm-NN`或在明确容器形态后用`<site>-ct-NN`；数字VMID、来宾名和系统实例独立，回执至少记宿主canonical ID＋VMID＋来宾名。异机恢复用新VMID并核身份，不覆盖原实例。
- site/kind是外部访问分类；purpose、OS/version、硬件、provider/region、维护状态归既有清单/视图元数据。临时物理移动不改分类；永久调站点时审消费者并迁访问名，canonical ID仍保留。未经schema审计不直接添加自定义字段。
- Tailscale tag是权限对象，不能把普通标签自动变成授权。未来短期单次auth key/受控tag路线只作提案：原凭据机制按台/批下发并核有效期、撤销，长期key不嵌入U盘/镜像/代码/日志，已登录state不克隆；本次不改ACL/grants/tagOwner。
- 一键bootstrap先产candidate（物理/实例摘要、OS名/MAC、端点、健康），不含秘密；原owner核身份后写原SSOT，再生成访问入口/DNS/监控差异并apply/功能验收，不自建名称数据库或派工中枢。正式任务仍走OMO/Workflow Mesh原生准入。

## 8. 无浏览器授权：当前已成功，后续机器复用同一流程

1. 在目标服务器CLI发起当次登录，用户在MBP/手机同一现有账号认证，机器不需浏览器。认证URL/nonce、个人邮箱和二维码不写可提交文档。
2. 本次285h-01已成功授权，随后TS更名为unit-hv-01并读回同一IP/在线；新名直连与管理端口已有更名后证据；不重复生成新身份或为好看删节点重登。未来设备需独立登录/实例身份，不能复制01的state。
3. 服务端核Running与实际节点名/IP/FQDN，MBP核tailscale ping的稳定路径、SSH指纹与获准访问；初始DERP协商与持续direct/relay分开。首台已见约1ms LAN direct，但不据此承诺所有站点永远直连。
4. 命名迁移不是权限迁移：不同时接管DNS/接受子网路由/启TS SSH或exit node；改机名之前单独查消费者，旧MagicDNS FQDN不会自动成为新名的兼容别名。

## 9. 具体迁移批次与回退

| 批次 | 实施内容 | 通过判据 | 回退/未完成边界 |
|---|---|---|---|
| A0 名称与消费者审计 | **已完成只读审计**：原34 host、aliases/ssh_alias、生成器、SSH/iTerm/Ansible/采集/看板与漂移检查已定位 | 旧id外键保留；新名唯一；已识别显示、连接及TS事实的消费者差异 | 审计不等于代码已实现或消费者已部署，具体路径见下文 |
| A1 新增统一访问入口 | **20时基线及21时增量已验**：首台准入后新增root/key入口与iTerm项，hub发布并接入原生链；其余proposed继续过滤，其他客户端待发布 | 新旧SSH展开HostName/User/Port/Key/ProxyJump一致，host key与实物同机；可读目录来自原SSOT | 撤本批新alias/生成差异，旧入口继续保留，不改canonical ID |
| A2 DNS新增兼容名 | 单位先新访问名A/受支持映射，保持两条旧静态记录；home/cloud独立处理 | 从正确站点解析、TTL、实际服务/认证可用，不把解析当授权 | 只撤新增记录，不覆盖完整区域或旧记录 |
| A3 消费者迁统一入口 | **本机及hub已受控发布并留功能证据**；其他Mac客户端与服务端点按owner逐批发布 | 源码/生成物/实际各端读回，旧正确别名仍通，错名不复活 | 各批恢复旧可信入口，不手写第二份名单 |
| A4 TS命名迁移 | **后台10台已实际更新**：9个host新TS名与access规划一致＋mobile-phone-01终端；在线4台有5项TCP OPEN，离线只确认名字，Windows过期待本机认证 | 新机器名、真实TS FQDN、节点身份/IP/允许与拒绝路径、HTTPS依赖逐项核 | 旧TS名可能失效，须有LAN/IP救援；必要时原名回退并等缓存收敛，不能假定自动alias |
| A5 OS可迁名评估 | 普通OS逐台审服务依赖；PVE/cluster/hosts/证书保持例外单独计划 | 名称、重启、监管、认证、备份与服务通过 | 不因新SSH别名已绿就改PVE节点/集群或证书 |
| A6 收口 | 原owner同步事实/生成物与名称生命周期，候选实物补核 | 真实已部署/计划/未绑定分开，操作与回退留时间回执 | 不批量active、不把角色冲突机计派工，不自造第二资产总账 |

A1是本次可先落地的核心，不要求等待全队OS/TS改名才让用户使用新体系。对proposed或unregistered项目，只保留可审阅计划和生成器正常过滤行为，不能为让所有新名出现而绕过原状态门控。

### 9.1 已完成消费者审计：实际改动入口与依赖

| 面 | 真实入口 | 本批改动与验收要求 |
|---|---|---|
| SSH/节点投影/Ansible | fleet-ops `tools/inventory_gen.py`：52行renderSSH、79行nodesJSON白名单、94行Ansible | 开发`access_name/display_name`及投影；保留canonical、旧`ssh_alias`及正确aliases。新alias必须渲染为可解析的真实端点，不能只写`HostName=旧SSH别名`并假设SSH会再次匹配该旧Host块 |
| 采集与状态 | fleet-ops `tools/collect.py`：227行采集入口、322行状态；`swiftbar/fleet.1m.py`：277行旧id展示 | 采集state/alert/endpoint外键继续用旧id；人可读展示才使用新display/access名。不能改名后生成第二个节点或清空旧告警历史 |
| TS漂移检查 | fleet-ops `tools/drift_check.py`：48/73行 | 原先仅凭IP交集会掩盖TS名称漂移；开发独立字段核验，以实际Self/peer名字与FQDN对照声明。IP相同不能充当名称一致PASS |
| iTerm配置 | dotfiles `bin/iterm2-fleet-profiles.ts`：29行硬编码NAMES、61行GUID派生、192行旧fleet.yaml入口；`bin/bootstrap.sh`：104行生成/部署 | 开发消费fleet-ops新`generated/iterm2-fleet.json`投影，旧profile GUID保留，名称可改；不能因新名字再生重复profile或复制第二份host名单 |
| 服务端点 | 既有endpoint/API URL/bind配置 | 审计仍见literal IP；SSH/display统一不等于服务发现完成。服务owner另迁引用、测认证与健康，不自动重写所有API地址或监听绑定 |

实际开发目录分别为`/Users/xiamingxing/Project/fleet-ops-worktrees/naming-20261124`与`/Users/xiamingxing/dotfiles-ops-worktrees/fleet-naming-20261124`；开发目录保留；较晚已向原main guarded copy并完成本机安装，逐文件SHA/回退证据见§3.2，未commit/push。源路径/行号是本轮审计定位，后续行号以实际diff为准。

### 9.2 下一agent具体任务：按依赖接续

1. **第二台先诊断安装失败。** 先取Installation failed最后错误原文/日志，核阶段与目标盘；现用32GB PVE盘此前通过校验，不能直接判USB坏或盲重装。MAC/77.35未读回，proposed保持；仅本台核定NVMe的清空许可有效。
2. **维护已实证原生链。** 首台准入、hub原生300秒采集→MBP自动同步→面板同批30记录已验，保留role_deployed=false。增量修改后复验受影响面，不把30记录当全30台健康；温度/互联网null另测。
3. **其余设备与客户端分批推进。** 02盘点保留、UM870保护既有PVE/VM/盘，235H先核旧NAT/guard；其他Mac客户端保留各自旧SSH/Key/Jump及profile GUID后发布，hub已完成的批次不重复覆盖；不复制私钥。
4. **补站点缺口。** WAN2已转LAN4/WAN2供第二台，WAN4为LAN2供首台；登录恢复后先导出新完整路由备份，再定位公网DNS间歇故障。Windows本机重新认证、muse身份、离线节点、GUI重载、恢复及告警发送分别验收。
5. **逐机收口。** 新机完成独立身份/严格SSH/重启及原owner准入后才发布生成入口；原state/alert/endpoint保持canonical，不新增第二名单或dispatcher，不自动启生产负载。

执行人保留脏树与他人改动，不commit/push，除非用户另有明确要求。

## 10. 状态、权威与独立复核

本文列出的34个旧ID应与本轮SSOT快照一一对应、目标访问名全局无重复；未绑定设备单列，不能算进实际host清单。部署后的机器事实仍只回原SSOT，本文是方案与迁移映射快照，不成为另一运行数据库。

来源：[fleet inventory](../../../../fleet-ops/inventory/hosts.toml)、[物理锚点](../../../config/machine-anchors.json)、[域内ops角色](../../../scripts/ops_engine/config/ops_config.json)、[站点总方案](../../2026-11-23-FLEET-SITE-AUTONOMY-MASTER-PLAN.md)、[四WAN设计](../specs/2026-11-24-volans-four-wan-fleet-design.md)、[首台装机closeout](2026-11-24-285h-01-first-boot-closeout.md)。首台TS授权与更名事实取本页§3及更新后的closeout；保留的NeedsLogin回执仍描述其当时状态，其他主机基线结果不变。

Tailscale机制依据：[MagicDNS](https://tailscale.com/docs/features/magicdns)、[连接类型](https://tailscale.com/docs/reference/connection-types)、[auth keys](https://tailscale.com/docs/features/access-control/auth-keys)。官方机制不替代本队列的现场权限/连通/更名回执。

**34资产统一映射保持；TS后台10台已更名，首台active、iTerm30、hub发布及原生采集→MBP同步→面板30记录链已实证。其他Mac客户端、第二台失败诊断与全舰队业务仍分别接续。** 独立审阅由主代理安排；SSH别名/目录/Ansible/iTerm部署、DNS与未观察到资产的TS/OS逐层实施仍分别留功能回执。
