# 硬件准入与装机接续（2026-11-25）

本页把现场证据转换为下一步顺序，不新建资产台账或任务派发器。资产身份仍取原fleet-ops清单，正式任务仍由原Broker管理。安装配方取[第二台安装交接](2026-11-24-second-285h-install-live-handoff.md)，首台已验范围取[首台收口](2026-11-24-285h-01-first-boot-closeout.md)，网络与其他机器接续取[配置交接](2026-11-25-router-and-fleet-tuning-handoff.md)。旧页的“继续6400测试”等阶段文字，以本页以下新证据为准。

## 最新：主机基线已验，资料盘读异常HOLD

第二台`unit-hv-03`已在后续明确授权内完成14项util-linux族受控维护、nvme-cli/Tailscale与R4完整初始化；累计9新增/仅该14项已有包变化/0移除，PVE9.2.2/kernel7.0.2-6-pve不变。最终`run-1ghqc2q8/report.json` PASS，正常重启后R4 check仍PASS。新boot下LAN77.35与TS100.115.136.50均fresh严格公钥SSH同身份，公钥持久性已验；TS同node ID自动Running，MagicDNS/Tailnet HTTPS200/direct LAN约1ms通过。五服务/存储、七项保护文件SHA、NTP保持；nomodeset live保持，本次物理显示无新确认，只沿用此前用户YES。TS的DNS/路由接受/SSH开关为false，无advertise/exitnode，AutoUpdate Apply=true保留Tailnet默认。

严格APT借MBP临时代理传输已通过，临时文件/apt配置/17890监听均清理，不称直连或路由恢复。新内核日志有资料USB读错误，不能说零错：SanDisk/FLEET-SETUP、30,784,094,208字节、vfat UUID587D-9FD0，本次sda sector2592/2760出现Medium Error/Unrecovered read error，sda1 Buffer I/O error；未挂载/写入，本次sysfs写统计0。内置ShiJi NVMe critical/media/log errors仍0，unsafe9为历史累计，不把USB错误归给系统盘。

1. 资料盘进入只读备份/救援与换盘评估HOLD；可拔下保留数据，不宣称已拔或永久报废，不格式化/repair/压测。本次R4来自内部已校包，主机基线通过不包含介质健康。
2. 保持正式库存proposed、role_deployed=false；由原owner下一阶段完成hub原生监控/生产角色准入、跨网迁移、备份恢复。硬件burn-in及GPU仍待验，不把正常启动与温度样本当稳定性证明。
3. 保留6400两错、5600用户四轮Errors0后Pass5但第五轮Errors未重报的证据精度，不恢复6400宣称健康。详细最终回执取[第二台页首](2026-11-24-second-285h-install-live-handoff.md)；首台、Studio v4暂停、TOOLS-64未格式化及告警pending不变。

## 三工具验收后、14项升级与Tailscale授权前（历史保留）

以下“14待答/nvme-cli与TS未装/R4 PARTIAL”为旧阶段，当前由上方最终回执覆盖；保留原停止线与后续授权的时间边界。

第二台原生固定版本安装jq/tmux/lm-sensors及libjq1/libonig5，已核全包差精确5新增/0已有版本变化/0移除；dpkg audit空、四服务及存储active，PVE9.2.2/kernel不变、无新重启。sensors实读CPU44°C、NVMe40.85°C，是当前采样而非burn-in或监控告警验收。三工具fresh模拟为0新增/0升级/0移除。

严格签名APT首轮/v2均failed100，v3借MBP既有代理经strictSSH loopback单域临时传输native success0；不宣称直连或路由已修复。临时APT文件按inode/SHA核对删除、配置无残留；owned隧道已关、17890无监听。四工具模拟因nvme-cli→uuid-runtime候选的同版依赖出现14项util-linux族升级，未执行；R4实际check仍PARTIAL，仅缺nvme-cli，整向导未guided apply。用户升级选择尚未收到，不预批、不直接重跑全向导。

下一步保留已完成三工具与管理链，等待14项升级选择，再依实际授权做限定集合的fresh模拟与验收。资料USB仍插第二台且未挂载/写入；Tailscale未装，正式proposed/role_deployed=false保持。nomodeset重启及用户显示确认、fresh MBP公钥SSH通过但追加后跨重启未验；6400两错、5600用户四轮Errors0后Pass5但第五轮Errors未重报的硬件边界不变。版本、证据与继续停止线取[第二台页首](2026-11-24-second-285h-install-live-handoff.md)。首台、Studio v4暂停、TOOLS-64未格式化及告警pending不变。

## 显示与SSH验收后、三工具安装前的接续（历史保留）

以下“仍缺四包/先验APT再guided apply”为此前计划，已由上方三工具实际验收与nvme-cli升级停止线覆盖；历史正文保留。

第二台`unit-hv-03/.77.35`已实际应用nomodeset并单次正常重启，live启动参数通过；用户确认已自动显示登录界面或管理网址，无新照片。MBP既有公钥已精确追加，原授权文件前缀/符号链接/权限保持，fresh严格公钥SSH身份核验通过；追加后的跨重启持久性未验，GPU及整机稳定性另验。

R4已真实传主机并完整读回，只读plan READY，但仍缺jq/tmux/nvme-cli/lm-sensors，尚未apply；FLEET-SETUP资料盘已插第二台，SanDisk 3.2Gen1、30,784,094,208字节、vfat UUID `587D-9FD0`，未挂载或改写。原生GUI已禁两项企业源并加官方no-subscription源，Debian/keyring不改；严格APT首轮连接超时exit100且包未改，v2由主执行者排查验收，不判已通。Tailscale未装，正式库存proposed、role_deployed=false保持。

1. 先确认严格签名APT刷新真实成功且无遗留进程/锁冲突；失败即停，不绕更新或签名校验。随后原生root TTY运行已传R4 `setup.sh --role 285h-03`，时区N、Tailscale N，核身份/空载保护、configs=[]及仅缺四包后再输入APPLY；必要新依赖逐名审，不升级/移除。
2. 使用本次终端给出的精确`/var/lib/work-agent/fleet-setup/run-*/report.json`验收，不凭plan或提交回执判成功；再只读`--check --role 285h-03 --json`，核四包版本、dpkg audit、前后包表、四服务及源/SSH/网络保持。只读sensors实际数值另验，不执行sensors-detect/modprobe/风扇动作；无温度数值不能冒充监控通过。
3. 保留6400两错；5600用户原报四轮Errors=0后Pass5，第五轮Errors未独立重报，固件Configured5600读数不代替稳定性验收。继续保持空载，SSH跨重启持久性、硬件负载/备份恢复、Tailscale及原owner正式准入分别接续。证据统一取[第二台最新页首](2026-11-24-second-285h-install-live-handoff.md)。首台、Studio v4暂停、TOOLS-64未格式化和告警pending状态保持。

## 首次网页基线阶段的现场与结论（历史保留）

以下现场与“nomodeset正在准备/SSH未添加”是本次变更前原文，当前由上方最新接续覆盖；保留原硬件证据与其他工作边界。

第二台现场旧内部ID `285h-03`已对应实际OS `unit-hv-03.unit.internal`。用户报告安装成功、拔安装盘后无信号；MBP en7已通`192.168.77.35`及22/8006，Chrome以`root@pam`实际登录，网页root shell已核MAC、磁盘、系统与服务。正式库存仍proposed、`role_deployed=false`，不以安装成功自动准入。单机清空授权只覆盖这台实物的内置系统NVMe，不扩展其他盘或其他285H。

- **6400基线已失败：** Maximum Memory Frequency原为Auto，BIOS实际显示6400MHz。Memtest86+ v8.10曾在`0:13:52`完成首个Pass零错；随后`0:29:08`为`Failed! / Errors=2`，完成Pass计数1、当前轮56%、Test #8 Random number sequence，两地址均约14.9GB。首轮零错不能抵消后续错误。
- **5600用户报告与固件读数：** 用户先回复“已经pass 4，error 0，还在继续”，随后回复“已经pass5了”。已报告至少4个完整Pass、当时Errors=0；随后轮数到5，但第五轮Errors未独立重报，也无新照片。新OS的dmidecode固件报告LPDDR5合计24GB、Configured Memory Speed5600MT/s、Speed6400MT/s；不是物理拆机证明，不等于整机健康或6400恢复稳定。
- BIOS基线为`ULTRA-12_ARL`、24GB（24576MB），厂商/产品名N/A；未确认准确产品型号、内存拓扑或是否可拆。`Genuine Intel(R) 0000`显示不足以认定工程样品。包解压异常、SquashFS错误与bash GPF可能与稳定性问题相关，但还不能定位某根DIMM或说明所有安装错误已完全解释。

## 首次网页基线阶段的安装后接续（历史保留）

1. **保留已在线系统。** 以[第二台最新基线](2026-11-24-second-285h-install-live-handoff.md)为准：PVE9.2.2/kernel7.0.2-6-pve，nic1/vmbr0 MAC `c8:ff:bf:0d:3a:db`、`.77.35/24`、网关/DNS`.77.1`；唯一ShiJi 1TB NVMe为1,024,209,543,168字节，ext4 root96GiB/swap8GiB，存储和四服务active、dpkg audit空，无VM/CT/corosync。无需重复装机。
2. **先收口显示与重启。** 当前启动与GRUB仅quiet，无nomodeset；最小带备份/回退变更正在准备，尚未apply、重启或屏幕验收。按后续真实回执接续，不把网络已通写成显示已修复；stock ext4/GRUB的boot-tool缺boot-uuids提示不判损坏。nomodeset用于基础显示兼容，核显加速/直通另验，GPU算力未验。
3. **分别完成管理准入。** SSH仅可信公钥指纹与scan匹配、私有known_hosts准备，未添加authorized_keys或认证；Tailscale未装。严格SSH身份、真实重启后网络/参数/网页/显示及Tailscale仍待验，再由原owner决定正式准入，保持空载。
4. **保留硬件边界。** SMART PASSED，critical/media/log错误计数0、42°C；Unsafe Shutdowns9是历史累计，不能归为本次坏盘证据。本次kernel_errors仅读到iwlwifi缺固件，不称全日志零错。6400失败仍保留，CPU/内存负载、备份恢复与业务另验；不复制首台验收。

## 安装成功前的推进顺序（历史保留）

以下为当时装前次序，已由上方安装后接续覆盖；不再按其“SMART/目标盘未核”重走安装。

1. **接续先核身份与现场。** 核当前宿主、分支和脏树，保留他人改动；沿用上述两条已收到的用户报告，不重复索取已答轮数。不把首台状态、旧照片或计划IP当作第二台验收。
2. **记录5600报告，转入只读检查。** 用户文字层已达到本项目至少4个完整Pass零错的初筛目标，随后报告轮数到5；第五轮Errors未重报。照片可后补，当前不以无新照片为由抹去用户报告；4轮是项目建议，不保证排除全部间歇故障。
   - 出现任何新错误、卡死或自重启：保存证据、停止装机，关机并联系厂商；先取得机身贴纸/订单对应的准确型号与支持渠道。内存可拆性未知，不能让用户盲拆、刷不明BIOS或全局恢复默认，也不连续换电压、时序、VMD、CPU设置碰运气。
   - 已报告至少4个完整Pass零错：保留“5600下用户报告初筛通过”的精度，进入第3步；仍保留6400失败历史，不恢复6400宣称健康，不直接清空磁盘、准入生产或分配角色。
   - 后续报告若与轮数/Errors矛盾、实际仍为6400或出现新异常：保留“待复核”，停止相应后续动作；不重装或叠加其他调参。
3. **装前核介质与目标盘。** 仅在已识别的这台新机上只读核盘型号、容量、序列号、SMART/NVMe错误日志和内核存储错误，确认安装目标及其他盘保护范围。使用31.5GB `ProductCode`安装盘；既有三个文件SHA匹配原ISO只证明当时读取，不能保证每次USB通路稳定。若再出现压缩校验错误、GPF、I/O错误或异常重启，保留当次日志并停下诊断，不连续盲重装。 官方[Debug入口](https://github.com/proxmox/pve-docs/blob/master/pve-installation.adoc)为 `Advanced Options → Install Proxmox VE (Terminal UI, Debug Mode)`；先停在调试shell只执行 `lsblk -d -o NAME,TYPE,SIZE,MODEL,TRAN` 确认SSD，后续再查SMART。当前SMART/目标盘未核，不猜盘号、不安装检查包、不格式化，也不直接继续安装。
4. **按原配方安装并验空载基线。** 清空前再次确认目标就是本台获准的内置NVMe，再按第二台交接填写。成功后核独立machine-id/SSH身份、主机名、IP/网关/DNS、存储、dpkg、四服务、管理访问和真实重启；FLEET-SETUP为安装后资料盘，不能当启动盘。安装器通过不等于硬件通过。
5. **分开验CPU、磁盘、OS与业务。** 新OS下继续核GPF/MCE等错误、NVMe健康和正常重启；专门CPU/内存负载检查要在不冲突的测试或维护窗口，先明确工具、时长和温度停止线再执行。边界尚未定义或尚无结果时保持空载、`role_deployed=false`；通过硬件与OS检查后才由原owner准入业务角色，备份/恢复和业务功能另验。

## 六台机器统一适用的边界

这批为3台285H、2台235H、1台UM870，带回家配置后回单位使用。先按[六台预配置手册](../../2026-11-23-FLEET-PRECONFIGURATION-RUNBOOK.md)逐台只读盘点、保盘，绑定实物编号、现有系统/数据、磁盘身份和允许动作；现有第二台单机擦盘许可不能复制给另外五台。

新机装前加入内存稳定性初筛、介质检查与目标盘确认；任何错误都先停，不能用“同型号另一台装成”代替本台结果。首台`unit-hv-01`虽已装成并通过管理与原生观测验收，仍只有空载基线，未完成同批硬件burn-in；保留`role_deployed=false`，在后续维护窗安排同口径硬件验证，不为补测中断现有管理链。

## 可并行工作的真实状态

| 工作 | 已有证据与下一步 |
|---|---|
| 首台温度 | sysfs已有温度；PVE基线源码已集成lm-sensors，主树77项定向测试通过，见[源码集成回执](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/fleet-setup-temperature-preload/source-integration-acceptance.json)。[R4实际内部构建](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/fleet-setup-temperature-preload/r4-package-acceptance.json)已验45成员/391104字节、完整读回、四种隔离计划及Mac入口help；尚未上盘，旧R3及默认入口保持，首台lm-sensors仍未安装。实际温度/原生采集另验，现有通知规则适用范围仍待用户明确，不能把源码与构建通过称为真机已预置 |
| collector出口字段 | 参数覆盖的小修复独立21项通过，首台只读stdin探针已验证；生产尚未发布，待用户明确现有notify规则适用范围。不得用正式`collect --only`充当只读测试、另起writer或手工notify |
| Studio同步 | 原60秒任务已真实验收：30条记录、与中枢同一SHA。此结果为该次样本；后续继续核新鲜度。SSH持久适配v4独立审查为[ISSUES、暂停发布](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/mac-consumers/client-persistence/v4/independent-review-v4/REVIEW.md)（4个阻塞项、1个warning），线上尚未生效；候选测试与私有快照不能替代真实持久发布验收 |
| 首台检测工具 | F3 `9.0-1`、exfatprogs `1.2.9-1+deb13u1`、libparted2t64 `3.6-5+deb13u1`已真实安装并独立核验；3新增、0升删，身份/四服务/dpkg检查通过。工具ready不代表介质已测试 |
| 64GB旧盘 | `USB DISK 2.0`、62,914,560,000字节，已从MBP正常弹出；请求用户物理转插首台已发，尚无回复，未格式化或测试。只该盘获准清空改exFAT `TOOLS-64`，32GB安装盘、资料盘、2TB SSD及其他盘均不在范围 |

64GB接到首台后，由原owner按新枚举的型号、容量、USB路径及唯一实物确认目标；不能沿用Mac disk号或猜Linux设备号。其后仅对获准盘创建可用全容量文件系统、执行F3全可用空间写入，再正常卸载、物理拔插、重新绑定身份并完整读回。验收必须核文件/字节覆盖与Data OK、LOST、损坏/覆盖数及I/O日志，不能仅看退出0；中断或覆盖不足为未完成，错误则停用。只有通过后才作为可替代的临时工具资料盘使用，明确非启动盘、不放唯一备份；不能据一次通过宣称长期硬件可靠。

## 证据定位与停止条件

MBP私有证据根为`~/.local/state/work-agent/closeouts/20261125-fleet-tuning/`，仅本地保存，不把原始日志、ISO或凭据写入仓库：

- 第二台安装后的[网页只读基线](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/read-only-baseline.json)、[GRUB依赖](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/read-only-grub-dependencies.json)、[内存配置速度](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/read-only-memory-configured-speed.json)、[SSH公钥准备](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/ssh-public-identity-preparation.json)
- [第二台失败、BIOS基线与5600用户确认](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/pve-package-source/second-32gb-failure-reported.json)
- [两支安装盘挂载内容独立复核](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/pve-package-source/independent-mounted-payload-review.json)
- [首台工具安装独立验收](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/first-pve-followup/independent-f3-exfatprogs-installed-acceptance-review.json)
- [温度计划与原生collector通知门禁独立审查](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/first-pve-followup/independent-first-pve-release-admission-review.json)
- [collector候选独立21项与只读canary复核](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/first-pve-followup/independent-collector-preserve-probe-arguments-review.json)
- [Studio原生60秒同步实际验收](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/mac-consumers/studio-native-periodic-acceptance.json)

身份不匹配、盘身份不唯一、授权范围不符、任何新内存/存储/进程崩溃错误，或通知规则范围尚未明确时，停止相应变更并保留证据；彼此独立的只读核验可继续。新结果补回原owner的私有回执与现行交接，再独立复核；本页不创建第二套资产状态或dispatcher。本次不commit/push。
