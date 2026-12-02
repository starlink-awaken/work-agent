# 织星落地筹备入口

## 当前运维接续（2026-12-02）

2026-12-02 单位现场网络兜底、账号与三中枢投产实测详见[舰队网络兜底、账号与各中枢投产验收](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)及[两台 235H 单位接线与交接](superpowers/plans/2026-11-27-235h-office-cutover-handoff.md)；全网优化总方案（含 8 台 VPS 实跑图谱、DERP 迁移、28 节点 KeyExpiry 倒排与 W1–W6 实施路线）见[全舰队网络体系 V6.3 优化规划与实施方案](2026-12-02-FLEET-NETWORK-OPTIMIZATION-PLAN.md)。当日核心实证：A（`unit-ops-01`）固定网口 `.77.31` 验收通过并完成主备口永久 MAC 绑定与 Netplan 有线导出，M6 正式归档扩充至 A 145 项 / B 24 项；B（`unit-net-01`）完成 Nginx 恢复策略、闲置 LXD 禁用及反向 DNS 停机演练（A 实际接管）；i9（`unit-node-04`）装回 2TB 后经 MAC 匹配 Netplan 恢复有线 DHCP `.77.215` 与 Tailnet worker 健康，离线恢复包已同步 MBP 与 M6；MBP 的 `fleet-ops-summary` 与 HawkUI 服务健康区已上线 B HTTPS → A SSH → M6 SSH 顺序回退；UM870 CT 110 已启用每日 00:45 独立 PBS 快照并完成原生非特权容器还原验收。待决与后续窗口：单位 Studio LAN 地址口径裁定、飞鱼星 LAN DNS 补登与多 WAN 切换、A 免密 `sudo` 物理控制台收口、i9 独立热点备用链路及 Tailnet ACL 从通配收紧。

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

## 项目归属

| 位置 | 职责 | 本轮边界 |
|---|---|---|
| `work-agent` | 舰队运维、配置、筹备、来源索引 | 本轮编辑与 GitHub 管理对象 |
| 既有 `Workspace/projects/omo` | 正式 Mesh/Broker、任务状态 | 先做版本与 owner 对账；后续在该仓治理流程中修复 |
| `Workspace/projects/omlxc` / `aetherforge` | 物理推理管理 / 逻辑模型网关 | Studio 作为受管推理节点接入，不新增业务网关 |
| `Project/home-agent` | Home Assistant 与家居集成 | 独立运行；本轮不改设备与自动化 |

任何“用户已采纳”“服务已切换”“备份可恢复”都需要对应实物或运行证据。旧 ROADMAP/PROGRESS 中的历史百分比仅用于定位待核项。
