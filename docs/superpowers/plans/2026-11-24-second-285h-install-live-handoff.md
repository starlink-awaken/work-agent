# 第二台285H：unit-hv-03现场安装交接

日期：2026-11-24，更新：2026-11-25｜状态：`BASELINE_R4_TS_REBOOT_VERIFIED_SETUP_USB_READ_ERROR_HOLD`

## 安装后最新接续（2026-11-25）

| 面 | 最终初始化与正常重启后的验收 |
|---|---|
| 重启与管理身份 | 新boot `bad67fde-f783-46d2-ae50-5e8585e0c97d`；LAN77.35与TS100.115.136.50均fresh严格public-key SSH，同machine-id摘要与管理MAC匹配，新增MBP公钥跨重启持久性已验。nomodeset live参数保持；此前用户已确认自动显示，本次物理显示无新确认，GPU另验 |
| R4与受控包变更 | 用户后续明确授权14项util-linux族受控维护，已实际验收；累计9新增/仅授权14项已有包变化/0移除，含nvme-cli2.13-2和Tailscale1.104.7。PVE9.2.2/kernel7.0.2-6-pve保持。完整向导实际报告`/var/lib/work-agent/fleet-setup/run-1ghqc2q8/report.json` PASS，configs=[]；重启后R4 check PASS、缺包空 |
| Tailscale | 同node ID `nyP24NMddB11CNTRL`、IP `100.115.136.50`重启自动Running，DNS `unit-hv-03.tail0483a1.ts.net`；MagicDNS、Tailnet HTTPS200及同LAN direct约1ms通过。CorpDNS/RouteAll/RunSSH=false，无advertise routes/exitnode；AutoUpdate Apply=true为保留Tailnet默认，不称已关闭TS自动更新 |
| 主机与出口边界 | pveproxy/pvedaemon/pve-cluster/ssh/tailscaled五服务、存储active，dpkg audit空，七项保护文件SHA及NTP保持；内置NVMe critical/media/log errors=0，unsafe9是历史累计。APT成功依赖已验的临时代理传输，文件/apt配置/17890监听已清理，不证明直连或路由已修复 |
| FLEET-SETUP异常HOLD | SanDisk 3.2Gen1、30,784,094,208字节、vfat UUID587D-9FD0，本次为sda/sda1且未挂载写入、sysfs写统计0；启动sda sector2592/2760报Medium Error/Unrecovered read error，sda1另报Buffer I/O error。不是内置NVMe，不能写内核零错；不格式化/repair/压测，不直接认定永久报废，先保数据进入只读备份/救援与换盘评估。用户可拔下保留，本摘要不宣称已拔 |
| 未扩大验收 | R4来自内部已校包，不依赖异常USB，主机初始化验收不包含介质健康。正式库存仍proposed、role_deployed=false；hub监控/生产角色、跨网迁移、硬件burn-in/GPU及备份恢复另验。6400两错、5600用户四轮Errors0后Pass5但第五轮Errors未独立重报保持 |

最终证据：[受控14项实际维护](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/controlled-update-01-actual-acceptance.json)、[R4实际PASS及代理清理](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/r4-final-pass-and-second-proxy-config-cleanup.json)、[TS实际偏好](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/tailscale-actual-running-prefs.json)、[重启后LAN验收](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/initialization-post-reboot-lan-acceptance.json)、[重启后TS与最终差集](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/initialization-post-reboot-tailnet-and-final-acceptance.json)、[资料盘I/O上下文](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/setup-usb-post-reboot-io-context-readonly.json)。

当前接续：隔离资料盘读异常并优先保数据，不用修盘或覆盖包来掩盖错误；主机保留空载，下一阶段由原owner分别完成正式清单/原生采集准入和跨网络迁移验证。不要继续按旧“缺nvme-cli/未登录TS/公钥未跨重启”的段落重复实施。

[备份覆盖边界](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/setup-usb-backup-coverage-boundary.json)：历史搬运曾保留SanDisk资料盘31个根条目，但所谓完整旧预置备份对应另一支ProductCode盘，不能证明当前SanDisk原文件完整有备份；先只读备份/救援及覆盖核验，再决定换盘/重建，不把可能唯一的原资料当可再生R4清空。

### 三工具验收后、14项升级与Tailscale授权前（历史保留）

下表及随后“待用户选择/未guided apply”等为当时停止线，后续已按明确授权实施，当前以上方最终回执为准。

| 面 | 三工具实际安装后的最新结果 |
|---|---|
| 严格APT与传输 | 首轮及v2均failed/exit100；v3借MBP既有代理，经strictSSH loopback仅对目标域临时传输，严格签名刷新native success/exit0。不能写成主机直连或路由故障已修复 |
| 实际安装 | 固定版本原生APT安装`jq=1.7.1-6+deb13u4`、`tmux=3.5a-3`、`lm-sensors=1:3.6.2-2`，必要依赖`libjq1=1.7.1-6+deb13u4`、`libonig5=6.9.9-1+b1`；前后全包差精确5新增/0已有版本变化/0移除。此为最小原生安装，不是R4 guided apply |
| 主机与温度 | dpkg audit空，四PVE服务及存储active；PVE9.2.2/kernel7.0.2-6-pve不变、无新重启。sensors实读CPU44°C、NVMe40.85°C，仅本时点读数，不代表burn-in或监控告警链通过 |
| 幂等与清理 | 三工具fresh模拟0新增/0升级/0移除；本次临时APT配置按inode/SHA精确核对后删除，apt-config无该代理残留。本次owned SSH隧道已关闭，loopback17890无监听，不保留临时代理作为永久出口 |
| nvme-cli与R4 | 四工具模拟显示`nvme-cli→uuid-runtime`候选的同版依赖引出14项util-linux族升级，未执行。R4实际check PARTIAL，仅缺nvme-cli；整向导未guided apply。已向用户询问14项升级授权，尚未收到选择；在答复前不升级、不安装nvme-cli、不重跑全向导绕保护 |
| 继续保留 | nomodeset真实重启/live与用户显示确认通过；fresh MBP公钥SSH通过，但追加后跨重启持久性未验。资料USB仍插第二台、未挂载/改写；Tailscale未装，正式库存proposed/role_deployed=false。6400两错、5600用户四轮Errors0后Pass5且第五轮Errors未独立重报的精度不变 |

最新证据：[三工具安装、全包差与R4检查](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/three-tools-native-readback-and-r4-check.json)、[清理与fresh幂等验收](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/three-tools-final-cleanup-idempotence-acceptance.json)、[临时配置精确清理](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/temporary-apt-proxy-exact-config-cleanup.json)、[APT v3与四工具模拟](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/apt-v3-actual-acceptance-and-simulation.json)、[依赖升级原因](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/apt-dependency-upgrade-investigation.json)。

当前接续：保留已完成三工具与管理链，等待用户对14项升级的选择；若允许也须单独限定版本/集合、fresh模拟及原owner准入，不能将本摘要当预批。主机直连联网、SSH新增公钥跨重启、硬件稳定性、Tailscale及正式业务分别待验。

### 显示与SSH验收后、三工具安装前（历史保留）

下表及其“先APT再运行四工具向导”是当时计划，由上方实际结果和升级停止线覆盖，不直接照旧补装nvme-cli。

| 面 | 最新已验与剩余边界 |
|---|---|
| 显示与启动 | nomodeset已实际单次apply并正常重启，live参数已核；用户确认“已自动显示登录界面或管理网址”，无新照片。基础显示本次恢复，GPU加速/直通与整机稳定性另验 |
| MBP公钥SSH | 仅追加MBP既有公钥，原前缀、authorized_keys符号链接、root:33/600及.ssh/700保持；fresh严格public-key-only SSH通过，hostname/machine-id/MAC匹配。未改sshd或关闭密码，未添加hub key；追加后的跨重启持久性未验 |
| R4与资料盘 | R4已传入`/root/work-agent-fleet-setup-r4-20261125/FLEET-SETUP-20261125-R4`并完整读回；只读plan READY，缺jq/tmux/nvme-cli/lm-sensors，尚未apply。FLEET-SETUP为SanDisk 3.2Gen1、30,784,094,208字节、vfat UUID `587D-9FD0`，已插第二台但未挂载或改写；不与待复用64GB盘混淆 |
| APT准入 | 原生GUI已禁用PVE/Ceph两项企业源、加官方no-subscription源，Debian源/keyring保持；严格首轮刷新连接超时exit100、包未改。v2仍由主执行者排查验收，此摘要不判APT已通，不绕严格更新或签名检查 |
| 保留边界 | Tailscale未装，正式库存仍proposed、role_deployed=false。6400两错保留；5600用户报告四轮Errors=0后Pass5，第五轮Errors未独立重报。首台、Studio v4暂停、TOOLS-64及告警pending不因本次结果改变 |

证据：[重启后live验收](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/post-reboot-readonly-acceptance.json)、[用户显示确认](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/physical-display-user-acceptance.json)、[SSH实际追加](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/ssh-actual-native-acceptance.json)、[fresh MBP公钥认证](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/fresh-mbp-ssh-public-key-authentication.json)、[R4实机plan](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/r4-actual-host-readonly-plan.json)、[资料盘只读枚举](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/setup-usb-new-insertion-readonly.json)。

下一步由主执行者完成严格APT验收后，在原生root TTY运行R4向导，时区与Tailscale均选N；确认预览仍仅缺四包、configs=[]且身份不变才输入APPLY。源/签名/模拟失败立即停，不升级移除，不把plan READY当安装成功；按[硬件接续](2026-11-25-hardware-qualification-and-install-resume.md)留存主机报告并分别验收。

### 首次网页只读基线（历史保留）

以下“nomodeset尚未apply/SSH未认证”等为本次变更前原文，当前由上表覆盖，其他硬件与保护边界保留。

用户报告安装成功、拔安装盘后屏幕无信号；MBP en7已ping通`192.168.77.35`，22/8006可达，Chrome以`root@pam`实际登录。以下由已认证网页root shell只读核得；屏幕显示问题仍未最终验收。

| 面 | 本次读回与边界 |
|---|---|
| 身份与网络 | hostname `unit-hv-03`、FQDN `unit-hv-03.unit.internal`；nic1/vmbr0 MAC `c8:ff:bf:0d:3a:db`，`192.168.77.35/24`，默认网关/DNS均`.77.1`；machine-id摘要已入私有回执，SSH跨通道复核仍待做 |
| OS与空载基线 | PVE9.2.2、kernel `7.0.2-6-pve`；唯一`ShiJi 1TB M.2-NVMe`，1,024,209,543,168字节，ext4 root96GiB、swap8GiB；local/local-lvm active，无VM/CT/corosync，pveproxy/pvedaemon/pve-cluster/ssh均active，dpkg audit为空 |
| NVMe与内核 | SMART PASSED，Critical Warning=0、Media and Data Integrity Errors=0、Error Information Log Entries=0，42°C；Unsafe Shutdowns=9是历史累计，不能归为本次坏盘证据。本次kernel_errors仅读到iwlwifi缺固件，不宣称全日志零错 |
| 内存证据 | 6400时Memtest两错历史保留；用户原话“已经pass 4，error 0，还在继续”后又说“已经pass5了”，第五轮Errors未独立重报、无新照片。dmidecode固件报告LPDDR5合计24GB、Configured Memory Speed5600MT/s、Speed6400MT/s；不是物理拆机证明或整机稳定性验收 |
| 显示与启动 | 本次`/proc/cmdline`与GRUB正常启动项仅有quiet，无nomodeset；`/etc/default/grub`原SHA256为`c66d2a33a22dcce1d39759640f9d0832b40bf505c0970babf926db852ea0bb0d`。最小nomodeset变更正在准备，包含备份/回退，尚未apply、重启或显示验收。此为基础显示兼容启动配置，未来核显加速/直通需单独驱动验证，GPU算力未验。stock ext4/GRUB路径下boot-tool提示缺boot-uuids，不据此判引导损坏 |
| 管理准入 | 可信网页shell公钥指纹与网络scan匹配，私有known_hosts已准备；未改本台authorized_keys、未SSH认证，Tailscale未装。正式库存仍proposed，`role_deployed=false`，原owner逐项验收后决定准入 |

证据在MBP私有目录`~/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/`：[只读基线](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/read-only-baseline.json)、[GRUB依赖](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/read-only-grub-dependencies.json)、[内存固件读数](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/read-only-memory-configured-speed.json)、[SSH公钥身份准备](/Users/xiamingxing/.local/state/work-agent/closeouts/20261125-fleet-tuning/second-pve-first-boot/ssh-public-identity-preparation.json)。

下一步按新回执确认nomodeset准备进度，完成备份/变更、真实重启后网络/启动参数/网页与屏幕验收，再分别完成严格SSH、Tailscale及§4准入；不重复装机。其他工作状态取[硬件准入与接续](2026-11-25-hardware-qualification-and-install-resume.md)。

## 安装成功前的历史证据与安装配方

下列失败、暂停、未在线及装前待核文字描述各自阶段，当前状态由页首覆盖；6400失败及介质异常仍保留供诊断。旧“可复制给下一agent”段也是安装前历史，当前接续从页首及§4进入。

**11月25日5600复测最新覆盖（仅用户文字）：** 用户先报告4个完整Pass、Errors=0，随后报告轮数到5；第五轮Errors未单独再次确认，无新照片。6400两错和安装失败历史保留，未定位具体部件，也未证明整机或6400设置健康。现在只进入只读SSD/介质检查，SMART与实际目标盘仍未核，暂不清空/重装；细节取[硬件准入与接续](2026-11-25-hardware-qualification-and-install-resume.md)。下列复测前失败/暂停记录按历史保留，以本条为当前次序。

**11月25日最新接续：两盘已区分，32GB安装仍失败。** 31.5GB `ProductCode`三个挂载文件SHA匹配原ISO，62.9GB `USB DISK 2.0`的installer摘要不匹配；随后全拔、单插32GB确认并正常弹出，再单插64GB完成身份预检。用户使用32GB仍失败，最新照片已确认`libtry-tiny-perl_0.32-1_all.deb`通用失败提示；相邻`Unpacking libtpms0:amd64 (0.9.7+pve2)`只是进度，尚无底层dpkg错误。最新dmesg末段已见连续9个bash进程general protection fault，确认安装环境进程崩溃，下一步转执行环境/内存稳定性诊断，根因仍未定。64GB清空改exFAT `TOOLS-64`并做全容量写入、拔插后读回测试已获本人批准，但因新失败暂停，尚未格式化或测试。挂载文件匹配不保证每次安装成功，也不能据此确定内存、NVMe或USB损坏。较早python3-yaml/SquashFS错误及介质混淆保留为历史，最新证据与接续取[11月25日接续](2026-11-25-router-and-fleet-tuning-handoff.md#第二台安装故障当前最小接续)。

**11月24日现场指派记录：** 用户同步安装第二台285H，并明确确认：“未编号的新机，确认可以清空装PVE”。本次将这台实物对应到原内部编号`285h-03`，统一名称为`unit-hv-03`，作为第二台独立PVE宿主。该对应是本轮现场指派，用户随后报告安装器`Installation failed`，当时称使用此前校验通过的32GB PVE盘；当时确切最后报错、物理MAC、磁盘型号和成功启动结果尚未读回。第二台目前仍未安装完成、无在线身份，正式清单保持proposed，待逐机身份及功能验收后由原owner准入。

**清空范围只覆盖这台新机中现场核定的内置系统NVMe。** 在安装器中核对型号、容量和选中目标；其他磁盘保留。285h-02、UM870和两台235H的既有保护范围不随本次确认改变。首台unit-hv-01已完成严格SSH、重启与管理准入，详情取首台closeout；这些结果不复制为本台验收。

全局命名与状态取[命名方案](2026-11-24-fleet-naming-and-access-plan.md)，首台已知安装问题取[首台closeout](2026-11-24-285h-01-first-boot-closeout.md)，六台保留范围取[预配置手册](../../2026-11-23-FLEET-PRECONFIGURATION-RUNBOOK.md)。本页是这台机器的安装参数与交接步骤，不另建资产台账。

## 0. 当前安装环境崩溃诊断（11月25日）

- 已知：两盘已经分别核对；32GB三个挂载文件SHA匹配原ISO，64GB installer摘要不匹配。较早包解压/SquashFS错误及单个deb随后DEB_OK的证据仍保留。WAN2已设“不使用”成为LAN4/WAN2，第二台接线已由用户确认。
- 当前已核：最新照片确认`libtry-tiny-perl_0.32-1_all.deb`通用失败提示，前一行是`Unpacking libtpms0:amd64 (0.9.7+pve2)`进度；不能据此认定libtpms0失败。dmesg末段已收到，约260.79–260.81秒连续9个bash进程general protection fault，确认安装环境进程崩溃；该末段未见SquashFS/NVMe错误不等于全日志没有。下一步转执行环境/内存稳定性诊断，不据此确定内存损坏。77.35、MAC与实际目标盘信息未读回；proposed保持。
- 64GB已获准清空改exFAT `TOOLS-64`并做全容量写入、拔插读回测试；该工作因新失败暂停，尚未执行。此许可不扩展到32GB安装盘、2TB SSD或其他磁盘，设备号仍须逐次核实。
- 依据[最新证据](2026-11-25-router-and-fleet-tuning-handoff.md#第二台安装故障当前最小接续)做最小诊断，不因32GB已核文件匹配就否定本次失败，也不预判内存、NVMe或USB坏；不重复索取较早已留存的错误来替代这次日志。
- 内存测试现已失败：最新照片确认Memtest86+ v8.10用时`0:29:08`、状态`Failed! / Errors=2`，完成Pass计数仍为1、当前轮56%，Test #8 `Random number sequence`，两条错误地址均约14.9GB。此前`0:13:52`时首个完整Pass零错、下一轮5%的照片保留为历史；4轮零错验收未完成，现不再继续等待该结果。已指导停止测试、先关机并暂停安装，下一步记录BIOS内存频率与相关配置后再决定处理；错误部件仍待隔离，不能直接定位某根DIMM，也不能认定此前bash崩溃已完全解释。
- BIOS只读基线：Main页显示`ULTRA-12_ARL`、构建时间`2026-08-28 15:26:21`、内存24576MB、Memory Frequency 6400MHz；尚未更改设置。XMP状态、内存是否可拆与具体部件仍待核，不据主界面推断超频、工程样品或拆机条件。
- 下文安装参数为已给出的本台配方；成功安装后的步骤尚未执行，不以此页自动再次格式化或盲目重装。

## 1. 官方安装器填写表

使用已制作并校验的官方PVE安装U盘启动。安装目标与网络参数在最终摘要页再核一次，然后执行安装。

| 项目 | 本次设置 |
|---|---|
| Target Harddisk | 现场已核定可清空的内置NVMe；具体型号、容量尚未读回 |
| Country | `China` |
| Time zone | `Asia/Shanghai` |
| Keyboard | `U.S. English` |
| Password | 在本机设置这台root密码，凭据不进入交接文档 |
| Email | 操作者常用邮箱 |
| Management Interface | 当前实际联网、显示绿色的物理口；以本机MAC识别，不复制首台nic1编号 |
| Hostname（FQDN） | **`unit-hv-03.unit.internal`** |
| IP Address | **`192.168.77.35`**，当前为规划值 |
| CIDR | **`24`** |
| Gateway | **`192.168.77.1`** |
| DNS Server | **`192.168.77.1`** |
| Pin network interface names | 保持勾选 |

本轮已由路由owner把WAN2设为“不使用”，成为物理LAN4/WAN2并与LAN77同网，用户已接第二台；MBP在LAN1、首台在WAN4转出的LAN2，WAN1/3保持。第二台MAC/在线IP仍未取得，绿色链路与端口保存不能替代主机管理连通验收。

本轮主代理探测`.77.35`时，TCP22/8006未见可用响应，ARP无条目；这些读数不能证明地址无人占用。该地址与原285h-03规划一致；安装后用实际MAC复核地址冲突，再由路由owner做地址保留。飞鱼星DHCP池`200–239`来自较早已核配置；当前后台登录已过期，绑定前须恢复登录并重新读回配置。

### Harddisk → Options（约1TB系统盘）

| 选项 | 设置 |
|---|---|
| Filesystem | **`ext4`** |
| hdsize | 保留安装器识别的整盘容量 |
| swapsize | **`8`** |
| maxroot | **`96`** |
| minfree | **`16`** |
| maxvz | 留空，保持自动分配 |

容量单位以安装器界面为准，通常为GiB。这组值只用于本次约1TB系统盘：宿主根卷约96GiB，其余主要分配给LVM-thin虚拟机存储并保留LVM空余空间。现场容量不同则重新核算。参数含义参照[Proxmox官方安装说明](https://github.com/proxmox/pve-docs/blob/master/pve-installation.adoc)。

## 2. 安装成功后的首次进入（当前尚未到达）

1. 安装完成后拔掉PVE安装U盘，再从内置盘重启。MBP访问 **https://192.168.77.35:8006**，使用本台root账号及`Linux PAM`认证。此地址尚未获得本台管理界面的实际读回。
2. 若屏幕显示“无信号”，先保留当前系统。首台曾通过`nomodeset`解决显示启动问题；先辨别本台是仅显示异常还是系统未启动，再按首台closeout处理。本台尚无修改GRUB或参数持久化的证据。
3. 用本地控制台与管理网页核对同一实物的hostname、管理NIC/MAC、地址、路由、磁盘布局、PVE版本及现有VM/CT/集群状态。出现未知数据或负载时保留现场，回到逐机核定。

## 3. 安装后运行FLEET-SETUP

FLEET-SETUP是安装后资料盘。已验证的当前包为`FLEET-SETUP-20261124-R3`，盘根入口指向R3；系统安装继续使用官方PVE安装盘。

插入资料盘后，在**这台PVE的root控制台**先核卷标与挂载情况；未挂载时执行：

```sh
lsblk -o NAME,TYPE,SIZE,FSTYPE,LABEL,MOUNTPOINTS
mkdir -p /mnt/fleet-setup
mount -o ro LABEL=FLEET-SETUP /mnt/fleet-setup
bash /mnt/fleet-setup/START-FLEET-SETUP.sh
```

若已自动挂载，使用实际挂载根目录里的`START-FLEET-SETUP.sh`，保持现有挂载。向导选择 **`285h-03`**：这是旧内部角色编号，对应本次新装hostname`unit-hv-03`；向导按本机OS分支及操作者所选角色判断，不要求hostname字面等于角色名。

先读预览，再在本机确认适用的基线、时区与Tailscale步骤。R3依赖可用官方软件源和网络，未包含离线deb缓存；遇到APT已有包升级、移除或关键平台包变更，按原guard停止并单独审阅，首台的21包维护集合不适用于本台。完整行为与报告路径取[初始化向导](../../../ops/fleet-setup/README.md)。

本台独立建立machine-id、SSH服务端密钥和Tailscale实例。使用本台当次认证链接，在MBP上完成现有舰队账号授权，再读回`Running`、独立Tailnet IP和目标机器名`unit-hv-03`。首台的身份文件、私钥、Tailscale state及认证报告保留在首台。

## 4. 下一agent验收与准入

| 顺序 | 实际验收条件 |
|---|---|
| 实物与系统 | 记录本台管理MAC、核定系统盘型号/容量、实际FQDN、PVE版本；确认没有误选其他磁盘 |
| 独立身份 | 本地控制台与后续SSH读回的machine-id摘要一致，且与首台实例不同；摘要算法两边统一使用去除首尾空白后的文件字节 |
| 地址与名称 | `.77.35/24`、默认网关/DNS`.77.1`及实际管理口一致；核地址冲突与路由保留，独立确认新Tailnet IP及MagicDNS名 |
| 服务与存储 | PVE管理界面可认证登录，相关服务正常；读回实际磁盘/LVM存储、VM/CT/集群状态；软件包审计无未知错误 |
| SSH | 先在可信本地控制台取得本台服务端指纹，受控加入操作者公钥；指定正确账户/密钥，使用StrictHostKeyChecking、BatchMode并禁复用，实际执行身份读取。分别记录MBP与中枢通道，不将TCP OPEN写成认证成功 |
| 重启 | 完成一次真实重启，重新读回地址/路由/DNS、启动参数、管理登录、SSH及Tailscale；保留独立回执 |
| 正式准入 | 原owner核对以上实物、身份与功能证据后，再决定正式状态与生成入口；命名或向导PASS不能自动把proposed变为active |

machine-id摘要在本台控制台与SSH上采用同一命令，结果仅进入私有现场回执：

```sh
python3 - <<'PY'
import hashlib
from pathlib import Path
print(hashlib.sha256(Path('/etc/machine-id').read_bytes().strip()).hexdigest())
PY
```

可复制给下一agent：

```text
在work-agent接续第二台新285H，先读AGENTS.md、2026-11-25-router-and-fleet-tuning-handoff.md及本页，核宿主、分支和脏树，保留他人改动。
用户只确认本台未编号新机可清空装PVE；现场指派旧内部ID=285h-03，新OS FQDN=unit-hv-03.unit.internal。
IP77.35/24与GW/DNS77.1是本次安装填写值，不代替实际MAC、磁盘、启动和地址冲突验收。
两盘已区分：31.5GB ProductCode三个挂载文件SHA匹配ISO，62.9GB USB DISK2.0的installer不匹配；单插32GB已确认并正常弹出，64GB已完成单插预检。用户使用32GB仍失败，照片确认libtry-tiny-perl_0.32-1_all.deb通用失败提示；附近libtpms0的unpacking仅为进度。dmesg末段已见连续9个bash进程general protection fault，确认环境进程崩溃；该tail未见SquashFS/NVMe错误不等于全日志没有。保留失败证据，当前下一步取下一行5600用户报告；不盲重装或认定内存坏。
6400时Memtest照片0:29:08、Failed/Errors=2是历史。最新5600用户先报告“已经pass 4，error 0，还在继续”，随后“已经pass5了”：至少四个完整Pass零错已报告，第五轮Errors未重新单独确认，无新照片。现在只读核SSD/介质，SMART与目标盘未核前不清空、不直接重装；不认定某DIMM坏或整机已通过，不恢复6400。
64GB已获准清空改exFAT TOOLS-64并做全容量写入、拔插读回测试，但因新失败暂停，尚未格式化或测试；不扩展到32GB、2TB SSD或其他盘，不沿用旧disk编号。
WAN2不使用→LAN4/WAN2已接第二台，但77.35未在线/MAC未读回，正式状态仍proposed；285h-02、UM870与235H保护范围保持。
约1TB盘采用ext4、hdsize自动、swap8/maxroot96/minfree16/maxvz留空；核实际盘再安装。
装完拔PVE安装盘，管理网址https://192.168.77.35:8006；FLEET-SETUP是安装后资料盘。
资料盘使用根START-FLEET-SETUP.sh，当前R3，向导选旧role285h-03；先预览再在本机确认。
逐项完成本页§4的独立身份、可信SSH认证、PVE登录、存储/服务、网络与重启验收，再由原owner准入。
现有PVE源码/服务状态与首台处理经验均不等于本台已完成，不复制首台machine-id、SSH私钥或TSstate。
只在已核本台范围操作，不commit/push，不扩展其他机器擦盘、不自动加入生产任务或集群。
```
