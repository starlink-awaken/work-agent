# 飞鱼星与现有舰队：11月25日配置、核验与接续

日期：2026-11-25。当前批次覆盖路由器、34项既有主机清单及第二台285H安装故障。事实源仍为fleet-ops原清单和中枢原生观测；本页是操作交接，不另建资产或任务数据库。

## 第二台最终基线：R4、TS、重启已验，资料USB读异常HOLD

第二台后续已获明确14项维护授权并实际完成，累计9新增/仅14项授权已有包变化/0移除，PVE9.2.2及kernel7.0.2-6-pve不变。R4完整向导`run-1ghqc2q8/report.json` PASS，正常重启后check PASS；LAN77.35和TS100.115.136.50 fresh严格公钥SSH同身份，新增公钥跨重启持久性已验。TS同node ID自动Running，MagicDNS/Tailnet HTTPS200及同LAN direct约1ms通过；CorpDNS/RouteAll/RunSSH=false、无advertise/exitnode，AutoUpdate Apply=true保留Tailnet默认。五服务/存储、七项保护文件SHA及NTP保持；nomodeset live保持，物理显示仅此前用户YES、本次无新确认。临时代理文件/apt配置/17890监听已清理；APT成功仅证明借MBP临时传输可用，不证明直连或飞鱼星路由故障已修复。

本次启动内核有FLEET-SETUP资料USB读错误，不能写内核零错：SanDisk 3.2Gen1、30,784,094,208字节、vfat UUID587D-9FD0，当次sda sector2592/2760报Medium Error/Unrecovered read error，sda1报Buffer I/O error；未挂载/写入、sysfs写统计0。内置ShiJi NVMe critical/media/log errors为0、unsafe9是历史累计。资料USB单独进入只读备份/救援与换盘评估HOLD，可拔下保留数据，不格式化/repair/压测、不预判永久报废；R4来自主机内部已校包，不依赖USB，主机验收不包括介质健康。正式库存proposed、role_deployed=false及hub监控/跨网迁移/burn-in/GPU待验保持，RAM证据精度与首台、Studio v4暂停、TOOLS-64未格式化、告警pending不变。证据及下一步取[第二台最终页首](2026-11-24-second-285h-install-live-handoff.md)。

## 三工具验收后、14项升级与Tailscale授权前（历史保留）

以下“14升级待选择/TS未装/R4 PARTIAL/SSH未跨重启”为原阶段，后续已按明确授权实施；当前由上方最终回执覆盖。

第二台已原生固定版本安装jq/tmux/lm-sensors及libjq1/libonig5，全包差精确5新增/0已有版本变化/0移除；dpkg audit空、四服务及存储active，PVE9.2.2/kernel不变、无新重启。sensors实读CPU44°C/NVMe40.85°C只是时点温度。严格签名APT首轮/v2均failed100，v3借MBP既有代理经strictSSH loopback单域临时传输成功native0，不证明主机直连或飞鱼星路由已修复；临时文件按inode/SHA删除、apt配置无代理残留，owned隧道关闭且17890监听消失。三工具fresh模拟0新增/0升级/0移除。

四工具模拟因nvme-cli→uuid-runtime同版依赖引出14项util-linux族升级，未执行；R4实际check PARTIAL，仅缺nvme-cli，未guided apply。升级授权已询问用户但尚无选择，不预批或重跑全向导绕保护。资料USB仍在第二台未挂载/改写；Tailscale未装、正式proposed/role_deployed=false保持。nomodeset重启及用户显示确认、fresh MBP公钥SSH通过但追加后跨重启未验，以及6400两错/5600用户四轮Errors0后Pass5但第五轮Errors未重报的边界保持。接续及证据取[第二台页首](2026-11-24-second-285h-install-live-handoff.md)；首台、Studio v4暂停、TOOLS-64未格式化及告警pending不变。

## 显示与SSH验收后、三工具安装前（历史保留）

以下“R4缺四包/严格APT待验”为此前截面，由上方实际结果覆盖，其他工作原历史保留。

`unit-hv-03/.77.35`已实际单次nomodeset变更、正常重启并核live参数，用户确认已自动显示登录界面或管理网址，无新照片。仅追加MBP既有公钥，原授权文件前缀/符号链接/权限保持，fresh严格公钥SSH身份通过；未改sshd、未关闭密码、未加hub key，追加后跨重启持久性未验。R4已真实传主机且完整读回、只读plan READY，缺jq/tmux/nvme-cli/lm-sensors，未apply。FLEET-SETUP资料盘已插第二台：SanDisk 3.2Gen1、30,784,094,208字节、vfat UUID `587D-9FD0`，未挂载/改写。原生GUI已禁两项企业源、加官方no-subscription源，Debian/keyring不改；严格APT首轮连接超时exit100、包未改，v2由主执行者排查验收，本摘要不判已通。Tailscale未装、库存proposed及role_deployed=false保持；6400两错与5600用户四轮Errors0后Pass5的证据精度保持，第五轮Errors未独立重报。下一步先严格APT，再原生TTY有限初始化及独立验收，取[第二台页首](2026-11-24-second-285h-install-live-handoff.md)和[硬件接续](2026-11-25-hardware-qualification-and-install-resume.md)；首台、Studio v4暂停、TOOLS-64未格式化及告警pending不变。

## 首次网页基线与原审计快照（历史保留）

以下“nomodeset尚未apply/SSH未认证”等为本次变更前阶段，由上方最新覆盖；原表及正文保留测量时刻，不把第二台显示/SSH进展扩成其他工作通过。

**11月25日安装后最新覆盖：** 第二台已从内置盘启动，MBP en7可达`.77.35`及22/8006，Chrome `root@pam`认证及网页root shell已实核`unit-hv-03.unit.internal`、MAC`c8:ff:bf:0d:3a:db`、PVE9.2.2和唯一ShiJi 1TB NVMe；存储/四服务active、dpkg audit空、无VM/CT/corosync。SMART PASSED、critical/media/log错误计数0，42°C；Unsafe Shutdowns9是历史累计。固件报告LPDDR5合计24GB、Configured5600MT/s、Speed6400MT/s；6400两错历史保留，用户四轮Errors0后说Pass5，第五轮Errors未重报、无新照片。拔安装盘后无信号仍未验修复：启动与GRUB仅quiet，nomodeset变更正在准备，尚未apply/重启/显示验收。SSH仅公钥身份匹配及私有known_hosts准备，未改authorized_keys或认证；Tailscale未装，正式库存仍proposed、`role_deployed=false`。当前顺序与证据取[第二台交接页首](2026-11-24-second-285h-install-live-handoff.md)及[硬件准入与接续](2026-11-25-hardware-qualification-and-install-resume.md)。下方失败、暂停及未在线文字保留各自历史阶段，其他工作状态取后者当前表。

## 当前范围

| 面 | 本次结果与边界 |
|---|---|
| 路由恢复材料 | 修改前、修改后完整配置均已导出，权限600；恢复演练另验 |
| 本地名称 | 新增`unit-hv-01.unit.internal → 192.168.77.33`；原`router.unit.internal`和`285h-01.unit.internal`保留；三名UDP/TCP及首台管理通路均复核 |
| WAN3 DNS | 原继承`192.168.31.1`；路由自身选择WAN3的Nslookup超时，而WAN1成功。仅WAN3启用自定义主DNS`223.5.5.5`、备用空；其他WAN角色、IP/网关、均衡和MTU保持 |
| 修改后解析 | 路由选择WAN3对两个域名均返回A/AAAA；MBP新增14次串行复验均收到响应。本地名和正向解析通过；唯一不存在子域的UDP空NOERROR与TCP NXDOMAIN仍有差异，UDP无TC标志，负向语义及长期稳定性继续待验 |
| 管理链 | MBP仍`en7=192.168.77.2`、默认网关`.77.1`；首台HTTPS、严格公钥SSH、实例身份及四服务复核通过；PVE DNS仍`.77.1` |
| 主机覆盖 | 清单34项；本次初测中枢30条观测为13可达、16不可达、1跳过，4项未进入该周期；该13台均已严格SSH只读核验。计数随原生周期变化，实时看原state，不将不可达写成关机或故障 |
| Mac客户端 | MBP现有入口保持；hub SSH别名、持久iTerm生成器、30条实际profile及SwiftBar入口已guarded部署；8个云新名和MBP新名真实认证通过。Studio仅显示源码/投影及入口已部署，原SSH/iTerm保留；原生同步18天旧缓存另待一次管理员授权。第二台Studio当前不可达 |
| 第二台PVE | 已安装并通过77.35网页认证、身份/存储/服务只读基线；拔盘后无信号，nomodeset尚未apply、重启/显示未验；SSH认证/Tailscale/原owner准入待做，proposed及role_deployed=false保持。旧介质失败与6400两错保留，64GB复用仍未执行 |

## 路由当前接线与保留项

- MBP使用LAN1；首台使用WAN4转出的LAN2；第二台使用WAN2转出的物理LAN4/WAN2。LAN2、LAN4、T1与LAN1同网，网关`192.168.77.1/24`，DHCP池`.200–239`。
- WAN1、WAN3保留当前动态线路；WAN2、WAN4暂作LAN。单位四WAN尚未接齐，到单位先将宿主迁到已核LAN交换机、验证管理，再逐口恢复WAN角色。
- 已核UPnP、定时重启、智能流控关闭；端口映射和自定义地址转换规则为空。自定义转换规则为空不表示WAN NAT关闭。流控表内默认带宽数字不作为线路实测带宽。
- WAN MTU1500及自动协商保留；负载权重、测速模式和防御阈值待单位线路、型号能力及实际负载验证。系统时间服务器已读为`ntp1.aliyun.com`，不据页面时钟当作NTP同步状态证明。

**WAN3表单有默认值陷阱。** 实际存储已读回`WAN_DHCP_DNS1=223.5.5.5`、`WAN_DHCP_DNS2=""`；页面脚本会把空备用字段显示成`180.76.76.76`。以后再次保存该表单时，须先清空这个回填值并重新核真实存储。不要把当前页面默认值当作已配置的备用DNS。

本次没有把公共DNS作为客户端备用项；客户端继续使用本站`.77.1`，保留内网名称解析。WAN3试验回退仅关闭其自定义DNS、读回继承`.31.1`并复验原管理链，不整体恢复旧路由备份覆盖后续改动。

## 已有机器的处理次序

1. 保留已正常的身份、SSH、时间及运行负载配置。本次只读核验的Linux样本为`pwauth=0`，首台沿用昨晚key-only且身份一致；今早没有批量修改sshd。Mac有效sshd/NTP策略部分因权限不足仍不可判。
2. hub本机SSH别名、iTerm生成器与实际profile、SwiftBar入口的受控小批已落地并实跑：生成器check=0、旧GUID保留、SwiftBar30条新名齐全。94个旧token中93个参数保持，既有新名mobile-mac-01仅四个压缩/复用字段对齐原MBP入口，主机/账户/密钥/跳板不变；9个适用新名认证通过，Windows旧有可选入口不当作可用SSH验收。Studio仅发布显示子集，实际插件27条旧缓存显示新名；SSH/iTerm整包会改变22个旧入口，保留原配置待本机兼容处理。App GUI重载尚未直观观察。
3. MBP模型卷使用率90%，后续按模型保留及容量需求处理，不据此自动删除模型或唯一备份。
4. `tencent-sh`的mcelog不支持其AMD CPU；两台kdump未保留/加载崩溃内存；`bj-aly`网卡最大1队列。核心服务仍在运行，不能通过清除失败标记、禁用服务或强开队列冒充修复；按角色与维护窗口处理。
5. 不可达项、Windows认证过期、第二台Studio及未绑定设备，待恢复真实接入再执行相同核验。当前只读审计未取得最新备份成功回执，备份与恢复继续单独验收。

## Studio监控同步：已审的一次系统授权

Studio既有`system/com.fleetops.sync`已加载、间隔60秒，但已安装plist缺少`--sync`。原脚本无参数只返回`PLAN_ONLY`，其27条状态缓存约18天未更新；源码模板已有正确参数，实际已安装文件发生漂移。用户态显示部署不代表此监控链已恢复。

独立审阅通过的修复仅对同一系统plist追加`--sync`，保留原UserName、其他字段和源模板；先备份、哈希/物理身份守卫，失败仅恢复本批原plist并重载同一任务。没有新增任务或第二writer。当前SSH用户没有无密码sudo，需本人在MBP终端运行：

```sh
ssh -t -o StrictHostKeyChecking=yes -o ControlPath=none unit-mac-01 'sh ~/.local/state/work-agent/closeouts/20261125-fleet-tuning/mac-consumers-preview/sync-fix/authorize-sync.command --apply'
```

只在该终端的sudo提示输入Studio管理员密码，不发送到聊天。包装层固定校验helper/manifest；默认无参数只读PLAN。执行后需观察原system任务真实周期、日志与退出状态，确认Studio的state与hub同SHA/epoch并收到30条新批次；此前不能声称同步修复。系统job未显式设置HOME，若原生运行出现具体环境错误，按实际日志另审，不以SSH手动运行代替验收。

## 第二台安装故障：当前最小接续

**本节为安装成功前的历史诊断。** 当前第二台已在线并取得网页基线，显示/SSH/重启与准入按页首接续；以下失败及暂停文字不覆盖该新结果。

**较早失败证据（保留）：** 用户照片确认`python3-yaml_6.0.2-1+b2_amd64.deb`解压时报`compressed data is corrupt`；该包随后SHA与原ISO相同，手工解压`DEB_OK`。内核另报`SQUASHFS zstd decompression failed`及`Failed to read block 0x1bc6ce21`，随后安装环境`pve-installer.squashfs`摘要与原ISO不一致。这些证据显示当次读取内容异常，尚不能单凭此区分U盘、USB通路或内存，也不证明目标NVMe损坏。

| 介质 | 可区分的实物信息 |
|---|---|
| 32GB安装盘 | `ProductCode`，31,457,280,000字节；本轮挂载读取的`pve-installer.squashfs`、`pve-base.squashfs`与python3-yaml包三个文件SHA均匹配原ISO；不等于全盘读回或硬件稳定性测试 |
| 64GB旧安装盘 | `USB DISK 2.0`，62,914,560,000字节；本轮挂载读取的`pve-installer.squashfs`摘要不匹配原ISO，不继续作本次安装来源 |

两盘全拔后，已通过单插确认ProductCode 32GB并正常弹出；随后单插USB DISK 2.0 64GB完成身份预检。建议使用物理贴签区分，不沿用回执中的disk编号作为下一次操作目标。

**最新32GB失败：** 用户报告使用32GB仍安装失败。较早手抄的拼写/版本不作为已核事实；最新照片已确认`libtry-tiny-perl_0.32-1_all.deb`通用失败提示，前一行`Unpacking libtpms0:amd64 (0.9.7+pve2)`只是进度，不能据相邻行认定libtpms0失败。随后取得的dmesg末段在约260.79–260.81秒连续报告9个bash进程general protection fault，确认安装环境进程崩溃；这段tail未见SquashFS或NVMe错误，不等于全日志没有。下一步保留现场，转执行环境/内存稳定性诊断，仍不能据此认定内存坏或确定其他硬件根因。32GB三个文件已核匹配不排除本次读取异常或保证安装成功；第二台仍未完成、无在线身份，不盲目重装。

**内存测试已失败，安装暂停：** 最新Memtest86+照片为用时`0:29:08`、`Failed! / Errors=2`，完成Pass计数1、当前轮56%、Test #8；此前首轮零错保留为历史，4轮零错验收未完成。已指导停止测试、先关机，下一步只记录BIOS内存设置后再决定处理；具体故障部件尚待隔离，不能据此定位某根DIMM或认定此前bash崩溃已完全解释，不先重置BIOS/XMP。详细读数与接续取[第二台交接](2026-11-24-second-285h-install-live-handoff.md)；工具参考[Proxmox官方安装说明](https://github.com/proxmox/pve-docs/blob/master/pve-installation.adoc)。

**64GB复用授权与未执行边界：** 本人已明确批准仅清空这支64GB盘，改为exFAT `TOOLS-64`并做全容量写入、拔插后读回测试；因最新32GB失败暂停，尚未格式化、写入或测试。预检回执里的`erase_authorized=false`是授权前历史，不能当作尚未获准，也不能把后来授权写成已执行。32GB安装盘、2TB SSD及其他磁盘不在该清空范围内。

此前源文件核验记录的原ISO全量摘要为`4e88fe416df9b527624a175f24c9aa07c714d3332afb1ee3dbf3879573ef2c6c`。原ISO内`pve-installer.squashfs`为644,259,840字节，SHA256为`e102707bc7902429f1c774547d017b1fd7dd862897b9a364b38da7cb99b18913`。单台安装许可、角色`285h-03`、FQDN`unit-hv-03.unit.internal`与计划IP`.77.35`继续取[第二台交接](2026-11-24-second-285h-install-live-handoff.md)。

## 证据与交接入口

MBP私有证据根为`~/.local/state/work-agent/closeouts/20261125-fleet-tuning/`；机器与完整配置不进入仓库。

- 路由修改前：`router-before-tuning.bin`，20,999字节，SHA256`8547aef2b8c19e715b9c2e83287f01ffaa6a8b3598300ea4321108e13161407b`。
- 路由修改后：`router-after-dns-tuning.bin`，21,065字节，SHA256`5dbf84b4dc23b7156ae6af2814efd2771fac367ce1c3bbfcd7caa76dcc76f2fb`。
- WAN3字段/真实存储与页面回填：`wan3-before-custom-dns.json`、`wan3-after-custom-dns.json`、`wan3-stored-dns-and-ui-fallback.json`；选择WAN的诊断回执、稳定页面快照分别在本目录与`router-ui-settled/`。
- 机器结论用`fleet-machines/fleet-audit-report-v2.*`；v1的hub socket误判已由真实默认wrapper验证撤回，不能照旧建议再造入口。Mac客户端预览用`mac-consumers/consumer-coverage-report-v2.*`；实际部署取`mac-consumers/{mini,studio-ts}-apply-deployment.json`和`*-runtime-after.json`，各机完整配置和回退备份仍留本机。初次验证误将Windows可选入口视为应在线的失败记录保留，随后按9个适用新名与1个不可用旧入口分别验收，没有改配置求绿。
- Studio系统同步待授权材料在`mac-consumers/deploy-helpers/studio-sync/`；包装层SHA256`5344729ba99cb3cd87b868db6d6f98ce9031e324b89e033a294aff24eb05af28`。候选与默认PLAN不代表实际已激活。
- 安装源文件核验、较早五张照片与当时身份冲突分别在`pve-package-source/`与`current-pve-media-identity.json`。本轮两盘挂载文件核验取`pve-package-source/current-disk5-mounted-payload-verification.json`及`current-disk4-mounted-payload-verification.json`；32GB单插弹出与64GB授权前预检取同目录`single-insert-32gb-ejection.json`、`reuse-64gb-preflight-identity.json`。文件名中的设备号仅描述当次，不是后续执行目标。最新32GB失败照片为同目录`user-screenshots/32gb-retry-package-failure.png`，确认包名及根因未定状态记录在`second-32gb-failure-reported.json`；新dmesg照片为同目录`user-screenshots/32gb-retry-bash-general-protection-faults.png`，确认进程崩溃但不确定内存或其他硬件根因。
- 独立网络复验在`~/.local/state/work-agent/closeouts/20261125-router-independent-review/`；单变量当前改善不替代负向DNS、稳态、四WAN切换、恢复或告警发送验收。

下一agent先核宿主、分支与脏树，读本页及[首台收口](2026-11-24-285h-01-first-boot-closeout.md)、[路由交接](2026-11-24-volans-router-configuration-handoff.md)。保留既有数据与其他agent改动；不因候选文件或名称生成成功自动准入新机器。本轮未commit/push。
