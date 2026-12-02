# 安装U盘、预置包与现场交接

始于2026-11-23，较晚状态接续2026-11-24首台双重启与R3交付。本页保留介质历史；主机现场结果与后续次序以首台收口为准。

总体分工取[统一总方案v3](../../2026-11-23-FLEET-SITE-AUTONOMY-MASTER-PLAN.md)，执行人按[INSTALL-00—06任务书](2026-11-23-fleet-install-agent-tasks.md)和[启动指令](2026-11-23-fleet-install-agent-prompt.md)接续。本文是较晚的介质证据入口，更新此前规划文档中“签名/USB未做”的时点限制，不覆盖原始历史回执。

## 当前R3与首台基线接续

最新事实与接续以[285h-01首台收口](2026-11-24-285h-01-first-boot-closeout.md)为准：01的系统、77网络、GRUB显示参数和基础初始化已经两次真实重启验证；基线check PASS仅覆盖SSH/软件包，R3 apply仍为PARTIAL，仅因Tailscale NeedsLogin/无TailnetIP，待本人认证。认证窗口结束后解析器已实际恢复77.1；路由公网DNS间歇故障仍待后台重新登录后定位，本地记录已核。不要重装01或重做其已完成的网络/GRUB迁移，也不要照抄其单台受审21包维护批次；向导APT guard没有放宽。

资料盘当前入口为根`START-FLEET-SETUP.sh`和`FLEET-SETUP-README-R3.txt`，指向`FLEET-SETUP-20261124-R3`（45个清单成员/390,123字节，SHA256 `ad925d1a1e64aa2086b06e7f3d33415f08eef88b5f11c6c634658918808d3f96`）。真实USB launcher的help/check通过，已sync并正常umount，可拔；再次使用先核卷标/挂载点。旧v1的33项、v2的45项前后hash不变，原资料根名字保留。它是安装后资料盘，不是boot盘，也没有离线deb缓存。

当前PVE root命令为`bash /mnt/fleet-setup/START-FLEET-SETUP.sh`，Ubuntu加`sudo`；挂载点不同先核实际路径。需要plan/check时把参数传给同一launcher；也可明确进入R3目录运行setup.sh，不能再指旧v2目录。依赖与保护边界见[向导说明](../../../ops/fleet-setup/README.md)。

其余5台、四WAN、正式纳管/监控告警、完整站点自治仍未验。后续先复核INSTALL-00；03先核实物MAC与磁盘/既有工作负载保护，02和UM870保留，235H先核角色及旧NAT/guard。详细网络、两次重启、Tailscale偏好和待办不在本页复制第二份，统一回首台收口读取。

## v2交付历史（2026-11-24 11:01时点，已由上方R3更新）

**11:01:59 CST历史状态：V2_READY_USB_VERIFIED_EJECT_BLOCKED。** 安装后初始化向导v2已实现并写入FLEET-SETUP的新目录`FLEET-SETUP-20261124`，45个清单文件/390,083字节逐一读回通过；旧`FLEET-SETUP-20261123`的33文件前后SHA一致，官方Ubuntu/PVE安装盘未改。正常弹出两次exit1，11:01:59 CST详细回执显示loginwindow阻止卸载；未force、未结束系统/用户进程，该时点资料盘仍挂载，当时提示关闭相关窗口后正常弹出；当前R3已正常umount，不能继续把这段历史当作仍被阻止。

当时v2使用说明取[ops/fleet-setup/README](../../../ops/fleet-setup/README.md)。系统完成官方交互安装且现场范围有效后，进入新目录：Ubuntu运行`sudo bash setup.sh`；PVE root运行`bash setup.sh`。向导提供guided apply、只读plan/check和私有报告；需要联网与Python3.9+/Bash/兼容timeout等，缺Python先按说明人工最小引导。它不选盘、不装系统，不自动配置账号/密钥/防火墙或生产服务；02、UM870、未定235B只读，旧NAT/guard与PVE既有VM/集群保护不变。Tailscale为另选步骤，真实登录未验。

main定向67项合同通过（94.891秒），61+6项独立双解释器复核CLEAR；真实Ubuntu24基线、SSH首次socket激活及幂等已覆盖，Ubuntu26最终包实际首装/check/repeat均PASS，专用QA容器和VM已停止。以上是v2上午工程证据，不是全仓全绿；“PVE实机、x86启动和六台安装未做”是该时点结论，较晚01实机基线/重启已由首台收口更新。Tailscale真实登录与其余目标验收仍未完成。

v2 manifest SHA256=`e1ad977518f9f494d11bc3b9f47cb0daca5af0fad2e263dd8848501d61921c26`。私有证据目录为`~/.local/state/work-agent/closeouts/20261124-fleet-setup-wizard/`：`usb-v2-publish.json`记录新45文件读回及旧33文件保留；独立复核通过。`usb-v2-eject-failed-details.json`记录两次正常弹出exit1、ejected=false/force=false，明确为loginwindow拒绝卸载，当时不是等待执行或已弹出。未建立原个人资料全内容SHA基线，只证明原根目录名称和本批旧包保留。

本次冻结v2包及其legacy-v1不再修改，USB内文档为生成快照；较晚状态、执行范围和结果以本仓当前向导/任务书/交接页及MBP私有回执为准。官方ISO与已验安装盘沿用，不为同步文档再写盘。这是当时接续顺序；当前01已验部分不重做，其余设备先复核逐台目标合同。

## 以下为v1介质准备历史（不代表本次v2弹出成功）

**v1阶段历史状态：PVE替代32GB已制作并完成字节校验，VERIFIED_EJECTED（2026-11-24 07:29:02 CST）。** v3实际运行07:26:24—07:29:02 CST，`pve-replacement-v3.json`为complete=true，终态VERIFIED_EJECTED、阶段DA_GUARD_RELEASED_AFTER_EJECT。两写各1,706,178,560字节且fsync/closed=true；两读等长，两个SHA均与官方ISO一致，写/读累计各3,412,357,120字节。目标DA拒挂实测通过（写前denied=1），已安全弹出，弹出后释放guard，worker已退出。Ubuntu64GB已校验并弹出；原PVE64GB不稳已停用。旧v1/v2失败完整保留，原FAT与旧预置已被覆盖；MBP66文件备份沿用。资料盘已于2026-11-24 07:31:04 CST由ESD-USB改名FLEET-SETUP，同一卷身份、改名前后源包和USB原33文件SHA通过，原根目录名称保留；未建立旧资料全内容SHA基线。最终包已同步USB并逐文件回读通过：FINAL_USB_READBACK_PASS，33个清单文件/301,786字节，实际USB上的bundle-only退出0、ok=true/checked=33/errors=[]；资料盘已于07:35:59 CST安全弹出（非force）。实际x86启动与六台安装均NOT_RUN。

## 1. 本批设备与保留范围

用户已明确授权检查四支新接入U盘，并按需要直接制作安装介质与预置。本机盘点结果：

| 介质 | 实测容量/原情况 | 本批用途 |
|---|---|---|
| ProductCode，标称64GB | 62,914,560,000字节，原exFAT，仅系统目录 | Ubuntu Server 26.04.1 amd64官方启动盘目标 |
| USB DISK 2.0，标称64GB | 62,914,560,000字节，原exFAT，仅系统目录 | 首轮PVE回读不一致；两遍只读摘要不同，盘或连接通路待排查，已安全弹出，停止用作安装介质 |
| ProductCode，标称32GB | 31,457,280,000字节，原FAT/预置已被替代PVE v2两写覆盖 | v3已VERIFIED_EJECTED：两写、两读各累计3,412,357,120字节，两个回读SHA均匹配官方ISO，已弹出；旧v2失败仍保留，旧预置由MBP备份及资料盘迁移保全 |
| SanDisk 3.2Gen1，标称32GB | 约30.8GB，已有工作资料 | 已实改名FLEET-SETUP，改名前后原33文件SHA匹配、原根目录名称保留；最终新包33文件回读与USB实际bundle-only均通过；已于07:35:59 CST安全弹出（非force），不覆盖原资料路径、不格式化 |

另有Lexar NM1090 PRO 2TB外置SSD，不属于这四支U盘，严格排除。设备号只代表本次观测；重插后不可沿用旧disk编号。两支启动盘的写入工具绑定了本次IOMedia实例、原分区UUID、物理属性、容量和来源摘要，重插/失配必须重新盘点，不修改常量强行继续。

## 2. 当前介质与签名状态

- Ubuntu本地ISO与官方SHA-256一致，另已真实验证`SHA256SUMS.gpg`，完整签名指纹`843938DF228D22F7B3742BC0D94AA3F0EFE21092`与[Ubuntu官方教程](https://ubuntu.com/tutorials/how-to-verify-ubuntu)一致。GPG的未设置个人owner-trust提示不等于签名无效；本次以官方完整指纹核对。
- PVE本地ISO与[官方9.2-1下载页](https://www.proxmox.com/en/downloads/proxmox-virtual-environment/iso/proxmox-ve-9-2-iso-installer)公布SHA-256一致。较晚在[官方下载目录](https://download.proxmox.com/iso/)查到独立`.asc`及发布key说明；现已对本地ISO实际核完trixie和bookworm两份签名，完整指纹与官方一致，gpgv退出0。最初“产品说明页未列签名”不能解读为官方不提供签名，较晚证据另存`proxmox-signature-verification.json`。
- FLEETSETUP首版预置包27个文件逐一从USB读回SHA-256匹配；USB上的`verify-readonly.py --bundle-only`实际返回`ok=true`、`checked=27`、错误0。追加本交接页后的最终整包按最新SHA256SUMS与私有拷贝回执重新核验，不用首版数量冒充最终数量。
- 两支启动盘先通过无写入PLAN_OK，随后19:24本地认证生效。Ubuntu/disk5于19:34完成2,927,861,760字节写入与等长回读，SHA一致，已安全弹出。PVE/disk8于19:36完成1,706,178,560字节写入与等长回读，但SHA不一致，原v2回执记FAILED，不能算可用。
- PVE失败后实证macOS曾将disk8s3以可写HFS挂载到`/Volumes/PVE`。正确的只读两遍扇区诊断已完成：源ISO两遍摘要相同，目标盘两遍SHA分别为`a85298498ad402464f1a23713121743dc7959a82df3651af4c7b577c9313bfc9`和`064d2bea1a129551624ef32a81208a7106bd31246ee33e277e047b137b95f2cd`，差异24扇区/112字节与21扇区/109字节，读数不稳定。除固定HFS元数据变化外还有不同位置的零星差异，不能按“只有卷头”打补丁，也不直接断言NAND损坏；该盘或连接通路暂不可信，已弹出。
- 用户明确选用32GB原预置盘制作替代PVE，预置包移入资料盘新目录并保留原文件。原28数据文件、SHA清单及37个合法AppleDouble元数据共66文件已在MBP完整逐字节备份；新版33个预置数据文件已在资料盘新目录逐个回读SHA通过，未覆盖原资料路径。
- 替代writer先获独立CLEAR、12项纯fixture及本机PLAN_OK，较早曾等待本机认证。随后认证成功，21:02:32—21:02:45 CST实际执行产生`pve-replacement-v1.json`：`complete=false / state=FAILED / error_stage=RAW_OPEN_WRITE_1`，`total_written_confirmed=0`、`total_read_confirmed=0`，worker已退出。原错误仅`/usr/sbin/diskutil failed:`，缺失的stdout/错误详情不能补成根因。该次没有写后两遍SHA或成功弹出回执，不重跑`Create-PVE-32GB.command`。
- v1失败后原FAT仍可识别是21:02时点的历史；该次没有重新做原预置文件全SHA。后续v2已实际覆盖原FAT与预置文件，不能把旧现况继续挂在当前状态；MBP66文件备份与资料盘33文件迁移读回证据不受此状态更新影响。
- balenaEtcher已安装但CUA native pipe启动失败，未由界面发起写盘。用户选择继续CLI后，replacement v2代码/入口独立审阅CLEAR，21:21:28—21:21:29 CST原生PLAN通过。随后实际执行仍失败：`pve-replacement-v2.json`记21:35:56—21:38:04 CST、`WRITE_PASS_CLOSED_2`，错误`disk9s3: list GUID/type/size/mount differs from source GPT`；两写各1,706,178,560且fsync/closed为true，总写3,412,357,120；两读均0且SHA=null，ejected=false、worker已退出。两写不能算介质成功。
- root失败后原生只读元信息记录在`replacement-v2-postfailure-metadata.json`，确认disk9s3在`/Volumes/PVE`以可写HFS挂载。随后核对固定IOMedia实例`4295099866`后执行卸载返回0，卸载后完整sourceGPT布局guard实际通过；这些是布局/挂载证据，没有补出完整数据SHA，也没有新增raw写入。
- 以下为2026-11-23 21:48:11 CST的历史接续，已由次日成功回执更新：`V3_REVIEWED_PLAN_OK_NATIVE_AUTH_PENDING`：代码、wrapper和21项fixture独立CLEAR；实际root普通PLAN于21:48:09—21:48:11 CST返回PLAN_OK，写读0、未注册DA、未创建执行回执。新`Create-PVE-32GB-v3.command`已启动，OS原生认证待用户输入；不重跑v1/v2。冻结payload/proof维持，资料盘改名仍待。
- v3运行时先验证DA回调只拒绝固定目标IOMedia4295099866的挂载，其他盘返回NULL；必须实证NotPermitted且denied>=1后才允许raw操作。两写、两遍完整回读SHA与弹出完成后才释放回调，硬30分钟deadline保留；这是此前待执行时的设计边界；较晚实际回执现已确认目标拒挂实测通过、写前denied=1、两写两读匹配与弹出后释放。实际字节验收以可读回执为据，不能只凭用户done、认证、PLAN或CLEAR。
- 2026-11-24较晚真实成功：v3于07:26:24—07:29:02 CST完成，complete=true、VERIFIED_EJECTED、DA_GUARD_RELEASED_AFTER_EJECT。两写各1,706,178,560字节/fsync/closed=true，两读各同长度且closed=true；两个SHA均为`4e88fe416df9b527624a175f24c9aa07c714d3332afb1ee3dbf3879573ef2c6c`。guard功能实测=true、写前denied=1、ejected=true、弹出后释放=true、worker退出=true；该证据通过介质字节验收，不包含实机启动。

本批尚未进行任何235H/285H的x86实机USB启动、系统安装或目标配置应用。文件摘要、USB读回和实际启动分别验收。

## 3. v1包内实际交付（旧人工配方快照）

预置材料迁移到资料U盘的新目录`FLEET-SETUP-20261123`（目录日期是批次ID，保持不变）；资料盘已实由ESD-USB改名FLEET-SETUP，挂载点为`/Volumes/FLEET-SETUP`。拔插后挂载路径可能变化，应按卷标和私有回执重新确认。用户已确认两支安装盘保留官方卷标，预置盘使用FLEET-SETUP；不以Finder别名或EFI小分区名字冒充主卷重命名。

| 文件/目录 | 实际内容与状态 |
|---|---|
| README.md、configmap.md | 使用顺序、目标文件映射、状态和限制 |
| packages/ubuntu-ops.txt | 通用CLI及只读硬件工具候选；包清单已准备，没有下载deb |
| packages/ubuntu-guest.txt | 仅适用guest的QGA/cloud-init候选，不用于物理宿主 |
| configs/journald-work-agent.conf | 512M磁盘、64M运行内存、14day候选预算，按目标实测调整 |
| configs/apt-no-auto-reboot.conf | 禁unattended自动重启；不承诺包维护脚本或needrestart不重启服务 |
| manual-ubuntu-recipe.md | 官方源/候选/模拟、备份、安装、配置及回退的具体人工操作 |
| pve-recipe.md | 独立PVE配方，不套Ubuntu脚本，不把业务Agent/Docker装在宿主 |
| autoinstall-defaults.yaml | 只供审阅，未作NoCloud/user-data，未加自动启动参数，未通过Subiquity schema/目标VM验收 |
| verify-readonly.py、tests/、VALIDATION.md | 只读核验及9项已通过fixture测试，不是自动apply工具 |
| candidate-public-keys/ | 仅MBP候选用户公钥和指纹；无私钥、未自动授权 |
| verification/ | 官方Ubuntu校验材料与PVE两发布key、独立ISO签名、本轮实际签名回执 |
| docs/ | 7份规划/执行文档快照、来源摘要、未打包历史/外仓引用边界页 |
| SHA256SUMS | 本次包内字节清单，不是第三方数字签名 |

这些材料状态为PREPARED；没有把目标机的软件记为INSTALLED、服务记为ENABLED或节点记为REGISTERED。没有生产Agent、Runner、模型、数据库、Tailscale authkey/state、用户私钥或活machine-id。

## 4. v1原接续顺序（历史流程；当前安装后初始化取上方R3根launcher入口）

1. 先读本页最新状态，再读启动指令与INSTALL任务书。已完成的介质工作沿用有效回执，不重复格式化USB。
2. 完成六台实物/盘/旧系统映射：已有235H与UM870优先保留，02首批仅盘点；第二235H先裁路由角色。安装介质授权不扩展到任何主机内置盘。
3. 启动盘实际制作及读回完成后，逐台用UEFI试启动；先确认安装器未带自动选盘/清盘参数，再按单台有效目标合同安装。已有可用系统不为统一重装。
4. 官方交互安装后，从FLEET-SETUP读取对应配方，先校验包清单，再在目标官方源核实际包候选及APT模拟；按窗口应用具体文件，保留原文件及控制台回退。
5. Ubuntu与PVE分流；每机生成独立身份。SSH收紧、账号/公钥、防火墙、网络profile与Tailnet登录按逐机范围实施，不因USB带公钥就自动授权。
6. 首台Ubuntu/PVE独立读回通过后再复用配方；03恢复演练另验，回单位后另取UNIT_ACCEPTED证据。

只读核验器的字节读取上限不是墙钟超时；遇USB/文件I/O故障，执行方须用独立有界进程约束，不能把它说成硬有界I/O或身份授权工具。

## 5. 本机私有回执与失败后的接续

私有目录：`~/.local/state/work-agent/closeouts/20261123-usb-preparation/`，保存本次物理/卷身份、Ubuntu签名、预置USB拷贝、已审写盘工具和日志；敏感运行材料不进仓库。

原`Create-Install-USBs.command`批次已结束；替代v1的`Create-PVE-32GB.command`与v2的`Create-PVE-32GB-v2.command`均已实际执行并失败。保留全部失败与原测试回执，不重跑、不删除求绿；v1/v2都已经有执行回执，不能再记等待认证或NOT_CREATED。

原初始工具v2、replacement v1/v2的测试、CLEAR与PLAN_OK均只证明各自范围，不能抵消真实FAILED。v3已在2026-11-24实际执行成功，两写两读及弹出通过；其成功不改写旧失败回执。旧入口tee会截断原日志，不得重跑；已验介质也不为重新求绿重复写盘。

v3执行回执为`pve-replacement-v3.json`，SHA256=`93808ae09b909d96f5facf36766a0632b4a8abf24f902d6a80b717ef85a49a60`。实际x86启动=NOT_RUN、目标系统安装=NOT_RUN。
v3 helper SHA256为`2bc2c760b6dd79e54dfb338ff15d52d92da757b8f20d3da71ab58a0ef73da1ce`；实际PLAN证据为私有目录内`pve-replacement-v3-root-plan.log`（21:48:09—21:48:11 CST）。PLAN的零写/零读不能清除v2实际已覆盖原FAT的事实。

资料盘改名证据为`preload-final-rename.json`：complete=true，2026-11-24 07:31:04 CST，同一卷身份，改名前后源包/USB原33文件SHA通过，原根目录名称均保留；仅改卷标，不写原用户文件路径。未建立旧资料全内容SHA基线，不能据此宣称旧约6.8GB资料已逐字节重验。旧33文件包已另作MBP归档；最终包同步及回读已完成，见下列较晚回执。

PVE介质已安全弹出，下一步直接在目标x86机器做UEFI试启动，不需在Mac重新挂载；重新插回Mac可能再次被自动以可写HFS挂载并改变元数据，届时不能直接沿用本次字节摘要。

管理员密码只在本机原生窗口使用，不进入聊天或日志。目标系统安装和配置应用继续交现场Agent执行。


## 6. v1 USB交付回执（2026-11-24早期）

`preload-final-sync.json`于07:34:45 CST记complete=true：最终manifest SHA256=`24b4f50bbaf840436b285c00e19e8f97ff305837c9686e4d28d637afa2fb725e`，33个清单文件301,786字节，实际变更4个包文件；只写所属包目录，原根目录名称保留。`preload-final-bundle-verification.json`记录直接运行USB上的`/Volumes/FLEET-SETUP/FLEET-SETUP-20261123/verify-readonly.py --bundle-only`，退出0、ok=true、checked=33、errors=[]；独立只读复核也已通过。含SHA256SUMS共34文件305,159字节。

最终同步回执SHA256=`105365cebe6877506645b226e9c5f979226f7d293dd163264ccd16f9d3434332`；USB bundle回执SHA256=`ccaa6746231bd984b5c5009ea6fb6f63c2d0261f84a63b414228f4d8f0fa3061`。原资料只有根目录名称基线，未宣称全部内容SHA验收。此前资料盘安全弹出PENDING已由07:35:59 CST真实回执更新：`preload-final-eject.json` ejected=true、force=false，原生输出Disk /dev/disk4 ejected；弹出前重新核对同卷UUID、卷标与整盘归属。该回执SHA256=`4362f3eaf537e239c953de897086bd706499cde34c474148c4200d84b1713435`。

可携包与其SHA256SUMS现已冻结；包内docs是复制前生成时点快照，可能仍写最终同步待执行。最终交付回执独立保存在MBP私有目录，根仓本页较晚状态优先；不为消除快照时差再次改包造成校验递归。实际x86启动、目标系统安装/配置应用仍NOT_RUN。

最终当前执行指令以仓库最新prompt、taskbook及本介质交接页为准；USB内docs仅为生成时点快照，沿用已验成品，不为同步文档再次写盘。
