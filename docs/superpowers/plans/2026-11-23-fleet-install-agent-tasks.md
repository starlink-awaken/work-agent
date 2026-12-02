# 六台单位主机首批装机与预置任务书

始于2026-11-23，更新至2026-11-24。状态：R3已交付且资料盘正常卸载，01基线双重启已验；其余5台不据此算已完成。

最新事实与接续以[285h-01首台收口](2026-11-24-285h-01-first-boot-closeout.md)为准：01的系统、77网络、GRUB显示参数和基础初始化已经两次真实重启验证；基线check PASS仅覆盖SSH/软件包，R3 apply仍为PARTIAL，仅因Tailscale NeedsLogin/无TailnetIP，待本人认证。认证窗口结束后解析器已实际恢复77.1；路由公网DNS间歇故障仍待后台重新登录后定位，本地记录已核。不要重装01或重做其已完成的网络/GRUB迁移，也不要照抄其单台受审21包维护批次；向导APT guard没有放宽。

资料盘当前入口为根`START-FLEET-SETUP.sh`和`FLEET-SETUP-README-R3.txt`，指向`FLEET-SETUP-20261124-R3`（45个清单成员/390,123字节，SHA256 `ad925d1a1e64aa2086b06e7f3d33415f08eef88b5f11c6c634658918808d3f96`）。真实USB launcher的help/check通过，已sync并正常umount，可拔；再次使用先核卷标/挂载点。旧v1的33项、v2的45项前后hash不变，原资料根名字保留。它是安装后资料盘，不是boot盘，也没有离线deb缓存。

当前PVE root命令为`bash /mnt/fleet-setup/START-FLEET-SETUP.sh`，Ubuntu加`sudo`；挂载点不同先核实际路径。需要plan/check时把参数传给同一launcher；也可明确进入R3目录运行setup.sh，不能再指旧v2目录。依赖与保护边界见[向导说明](../../../ops/fleet-setup/README.md)。

2026-11-24 11:01旧v2受loginwindow阻止弹出为历史；67项测试及当时实机NOT_RUN不代替较晚R3/首台收口。其余5台、四WAN、正式纳管/监控告警/完整自治仍未验，勿另建第二份现场事实源。

> 给执行Agent：按INSTALL-00—06逐项推进，采用`executing-plans`或适用的逐任务执行流程；系统运维以现场读回与独立验收为门，不套用应用TDD或自动commit。禁止commit/push。

**目标**：先完成获准主机的系统安装与可复用基线预置，再做站点网络改造；六台在家临时配置，完成后用于单位。
**架构**：先隔离预配置网、单管理口、逐台目标合同；保留现有系统与数据，先一台Ubuntu管理试点和一台PVE，经独立验收后复制配置配方。
**技术栈**：现有Ubuntu/PVE、官方交互安装器、原生systemd/SSH、发行版包源、隔离样板VM；原fleet-ops/OMO继续维护各自权威。

## R3安装后初始化的当前执行方式

本任务书继续覆盖系统安装与后续现场验收；向导只处理安装后基线。对尚未完成的目标，官方交互安装完成、单台合同有效且旧网络/数据已保护后，PVE root运行`bash /mnt/fleet-setup/START-FLEET-SETUP.sh`，Ubuntu在该命令前加sudo；或明确进入R3目录运行setup.sh。01已有OS/网络/GRUB不按模板重做。支持只读`--plan`/`--check`及TTY确认后的guided apply，角色选择不是权威资产绑定。

新包需网络、匹配发行版的可用官方APT源、Python3.9+/Bash/兼容timeout等；没有离线deb缓存。缺Python按向导说明人工最小引导；Ubuntu使用`sudo apt-get --no-remove --no-upgrade --no-install-recommends install python3`，PVE root省sudo，保留角色不为向导安装依赖。源不可用或现有NAT/guard、PVE VM/CT/集群/Ceph保护触发即停，不改源/重装求绿。

范围仅补适用白名单、Ubuntu日志/禁自动重启配置及真实检查、私有报告/备份；不选盘装系统，不自动配置账号/密钥/防火墙/生产Agent，Tailscale安装及网页登录另选且需符合当前准入。v1“仅人工、未提供apply”为旧快照，不再描述新版能力。

历史工程证据：v2上午main定向67项合同PASS、双解释器复核CLEAR，Ubuntu24/26容器测试通过；当时PVE实机/六台未做。较晚R3修复和01实际结果取首台收口；Tailscale本人登录及其余目标仍未验，不把定向测试说成全仓全绿。

## 1. 当前入口与执行范围

本页是首批装机执行入口，须结合[可复制指令](2026-11-23-fleet-install-agent-prompt.md)交给执行Agent。
[统一总方案v3](../../2026-11-23-FLEET-SITE-AUTONOMY-MASTER-PLAN.md)决定角色/路由/权限；[六台手册](../../2026-11-23-FLEET-PRECONFIGURATION-RUNBOOK.md)决定现场阶段；[五台子计划](2026-11-23-235h-285h-install-handoff.md)细化系统参数。
有冲突时以统一总方案的角色与保护边界为准；本任务书不授予原生生产Task、盘级覆盖或网络发布权限。

| 对象 | 首批处置 | 后续条件 |
|---|---|---|
| 235H-A，核原infra-ops-01 | 优先保留旧Ubuntu；离线控制台先核旧netplan/NAT/guard，保全后才应用获准单口临时profile | 一台历史不代表两台均已安装；角色/物理绑定以现场为准 |
| 235H-B | 先定总方案路由A/B/C；A/C对应手册R1/R2时可保留或获准安装Ubuntu；B/R3为专用OPNsense | OPNsense不先装Ubuntu；NIC/驱动、盘与网络范围未齐则只盘点 |
| 285h-01 | 已完成PVE系统、77网络、GRUB与基础初始化双重启验证，沿用首台收口 | TS仍NeedsLogin；不重装、不复制本台21包批次到其他主机 |
| 285h-03候选 | 01独立通过后再应用PVE配方，承担staging/隔离恢复候选 | 缺独立恢复目标时恢复记BLOCKED，不造PBS通过 |
| 285h-02候选 | 首批仅盘点、保留原系统与全部磁盘，空盘也可保持未安装 | i9真实容量/恢复目标/独立负载门槛成立且原生准入后才定系统，不预装Worker |
| UM870 | 保留既有PVE、VM101/102、磁盘与备份；只读对账 | 不套新装配方、不升级凑版本、不迁移原VM或清理唯一副本 |
| 单位i9 | 原owner在单位窗口验证现有入口与一次代表性真实任务，优先承担Worker负载 | 与家中盘点/PVE安装并行独立；i9不可达不阻塞家中批次，也不授权改装02 |

安装版本候选为Ubuntu Server26.04.1 LTS与PVE9.2；现有合适版本保留，不强制升级。
“先装机”不表示六台都要安装：02可仅CAPTURED，UM870只做既有系统保留，235H-B角色未决可单台挂起。
默认全部磁盘/分区/数据保留；用户未作过盘级覆盖授权时，不执行擦盘、重分区或自动整盘安装。
网络改造后置：不在本批切换CPE、默认网关、DHCP/DNS权威、旧跳板或整段子网路由。

## 2. 责任、产物与统一目标合同

执行人先核cwd、分支、`git status --short --branch`及现有handoff，保留并行修改，不接管他人claim。
现场人员负责实物、接线、控制台和目标盘识别；系统Agent负责已批准单台配方；独立验证人负责新会话/重启/角色读回。
单位i9由其原计算节点owner负责；网络/路由/资产写入继续由原owner在后续窗口办理。
执行者与独立验证人不能以同一份自评相互代签，不能把安装器exit0当作现场独立验收。

本批私有产物沿用 `~/.local/state/work-agent/closeouts/235h-285h-install/`，权限0700目录、0600敏感回执；不得写Git或把凭据纳入普通日志。
任务产物路径均相对该目录，安装配方只存非敏感配置。日志保存原始结果，公开返单用摘要/引用。

INSTALL-00必须为每台生成真实目标合同，字段不可用占位IP、磁盘号或预登记机型值填充：

| 必填字段 | 要求 |
|---|---|
| `physical_label` / `asset_id_candidate` / `binding_state` | 现场标签与原登记关系；未绑定明确UNBOUND，不编新正式身份 |
| `observed_at` / `observer` / `console_path` | 本次时间、执行人、可实际使用的控制台/救援入口 |
| `hardware_ref` / `system_before` | 实物身份私有证据引用、CPU/内存/NIC及真实已装系统 |
| `disks` / `preservation` | 每盘完整身份在私有记录中、简报后缀、容量/分区；默认KEEP_ALL |
| `write_target` / `write_scope` / `approval_ref` | 若将写入，唯一目标盘、准确动作及既有批准；未批准为null并保持只读 |
| `management_nic` / `network_profile` / `network_write_scope` | 现场识别网口和隔离段、临时DHCP/获批PVE地址方案；无网关/DNS迁移暗含权限 |
| `old_network_backup_ref` / `rollback_ref` | 235H旧NAT/guard、其他旧配置与可从控制台执行的回退引用 |
| `iso_ref` / `iso_hash` / `signature_state` / `usb_target_approval` | 分别记录文件摘要、签名验证、U盘目标及覆盖批准，不互相代替 |
| `role` / `recipe_ref` / `verifier` | 本批已决角色、审阅配方、独立验证责任；路由B的235H不填Ubuntu配方 |

未取得精确范围时，先完成只读/离线工作、输出reviewable diff与影响，再只问缺失的盘级或网络决策；不重复询问用户整体装机许可。
批准只绑定当前实物与动作，换盘、换系统、接入另一网络或扩大目标需重新核范围。

## 3. 回执的阶段与结果

每台同一份回执记录 `stage` 与 `result` 两列，历史事件追加，不另造生产任务状态。

| `stage` | 内容 | `result`与进入下一阶段的条件 |
|---|---|---|
| CAPTURED | 身份、磁盘、旧系统、目标与保留范围 | PASS/PARTIAL/BLOCKED分别记录；盘/授权冲突为BLOCKED，不写盘；02首批可停在本阶段达范围 |
| HOME_READY | 已批准角色在家隔离预配置 | 管理、重启、隔离、角色及所需恢复经独立读回才PASS；未做恢复则PARTIAL或BLOCKED |
| UNIT_ACCEPTED | 单位真实接线与服务/自治/恢复 | 单位owner与独立验证接受后才PASS；本批在家不能预填此状态 |

共用字段：`task_id`、`batch`、`physical_label`、候选/最终资产引用、`observed_at`、`stage`、`result`、`approval_ref`、系统起止、目标盘后缀/保留、profile、SSH指纹、配方摘要、实际命令与退出、重启/角色/恢复证据、回退、未知项、独立验证人、原日志位置。
VM与模板另记来源/目标宿主、VMID、CPU类型、备份物理目标和隔离方式；真实i9任务另附原生Task/Run等共同键。

## 4. INSTALL-00 盘点、介质与目标合同

**责任**：现场人员+盘点Agent；**输入**：六台实物、三份现行方案、原fleet清单、控制台与已授权只读范围。
**产物**：`INSTALL-00/host-contracts.json`、`INSTALL-00/media-verification.json`、`INSTALL-00/physical-and-network-summary.md`。

- [ ] 两台235H及发现旧系统的设备先断开外部网线，从本地控制台核状态；识别旧infra-ops-01，不按机箱位置猜。
- [ ] 六台逐盘记录保留要求，标识管理NIC与额外上联，控制台/回退可用后再选单口隔离管理路径。
- [ ] 按较晚介质交接核实物与有效回执，分别记录Ubuntu GPG链、PVE独立ISO双签名、USB读回和现场启动；已有签名/读回证据可沿用，实机启动另验。
- [ ] 已验安装盘不重复写入；只有介质更换或证据失效确需重制时，才重新核具体USB身份及覆盖范围。识别主机系统盘后另核具体安装范围，不混成一次“装机许可”。
- [ ] 在真实合同中选Ubuntu试点、01 PVE试点；没有可用235H则Ubuntu试点BLOCKED，不替换为02；其余只读工作可继续。

按各产品官方实际验证流程记录适用性：Ubuntu的SHA256SUMS.gpg链与ISO摘要已验证；PVE9.2-1官方下载目录提供独立.asc，trixie/bookworm双签名已实际验证且完整指纹与官方一致。旧产品页未列签名不等于官方未提供，来源与回执见较晚介质交接。签名、USB读回与实机启动仍分别留证。

以下命令只提供给已核本地控制台，不含猜测IP或磁盘路径；本任务书没有执行。

```sh
# 当前已贴标Linux/PVE：只读本机系统/磁盘/网络，不发起远端管理。
hostnamectl --static
cat /etc/os-release
uname -r
lscpu
free -h
lsblk -o NAME,TYPE,SIZE,FSTYPE,MOUNTPOINTS,RO
findmnt --real
ip -brief link
ip -brief address
ip -4 route show default
ip -6 route show default
sha256sum /etc/machine-id
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
# 235H控制台：只读旧转发/守护；需要受限权限时走原sudo通道。
sysctl net.ipv4.ip_forward
sysctl net.ipv6.conf.all.forwarding
systemctl list-timers --all --no-pager
systemctl show lab-egress-guard.service -p ActiveState -p SubState -p FragmentPath
sudo nft list ruleset
# MBP：只枚举USB实物；不写盘。
diskutil list external physical
```

旧规则/网段正文只在控制台或私有目录审阅，不公开粘贴；命令缺失或读取失败如实记录，不因此安装软件或折为“没有配置”。
PVE存储状态插件可能联网，本阶段不自动跑pvesm status；SMART读数不能替代数据备份或恢复。
**独立成功条件**：六台可区分、磁盘/旧系统有证据；每个写目标唯一且范围有效；未授权项保留null并停在只读。
**单台阻断/回退**：身份冲突、目标不唯一、旧转发未隔离或保留范围缺失，结束该台窗口、保全现场；不阻塞无关设备盘点。

## 5. INSTALL-01 离线基线配方与包来源

**责任**：系统Agent；**输入**：INSTALL-00真实合同、主方案角色、官方安装/包源资料。
**产物**：`INSTALL-01/baseline-recipes.md`、`INSTALL-01/package-source-manifest.json`、`INSTALL-01/automation-review.md`；只准备材料，不下发目标。

- [ ] 按Ubuntu/PVE/guest分别列配方、准确适用系统、包/版本来源、会启动的服务、拟变更文件和撤回方式；共享配置配方，不共享活身份。
- [ ] Ubuntu只核匹配当前发行版的官方源；PVE核与已装版本及实际订阅匹配的官方源，不套Ubuntu发行版或盲删enterprise源。
- [ ] 准备下节预置矩阵和可审阅diff，不放密码、私钥、authkey、Tailscale state、数据库、生产日志或模型权重。
- [ ] 首批默认官方交互安装+审阅基线。可先离线整理无人值守候选，但不能直接发布旧seed、旧Ansible或未验autoinstall。
- [ ] 无人值守另须匹配安装器版本的Subiquity schema/校验、dry-run与无数据隔离VM验证，验证显式磁盘选择和交互停止线；cloud-init schema不能代替整个Subiquity配置验证。
- [ ] 不使用largest-disk、全盘默认选择或nointeract来回避目标批准；旧地址/NTP/guard及固定身份不进入新配方。

配方/缓存/安装/启用/注册在独立 `preload_state` 字段分别记 `PREPARED`、`CACHED`、`INSTALLED`、`ENABLED`、`REGISTERED` 的实际证据，不代替回执stage/result，也不凭上一项推定下一项。下载缓存只证明取得文件，包的postinst可能启动daemon，实际安装后须读回；未执行字段不填成功。
包名与候选版本按目标发行版现有APT索引读取；无候选先核源/版本/适配，不改用未审第三方脚本。刷新APT索引、下载及安装是各自联网/写入动作，计入目标合同。
旧 `ops/home-office/render_inventory.py` 仅覆盖其显式目标和身份/时效门；本任务不扩大它为六台PVE/OPNsense/任意裸机的部署器，输出清单也不等于写入授权。

```sh
# 目标：已有APT的已核Ubuntu维护节点；只读取本地索引中的包候选，不刷新、不下载、不安装。
apt-cache policy openssh-server sudo python3 python3-venv git tmux rsync jq curl ca-certificates
```

**只读核验**：执行主机上用 `python3 --version`、`git status --short --branch` 核当前工具与源码现场；`cloud-init schema --help`仅在已有该命令的隔离测试环境查可用接口，缺失不自动安装。
**独立成功条件**：审阅人能逐项指出来源、写入位置、适用角色、服务副作用及回退；无秘密/活身份/自动整盘默认。
**单台阻断/回退**：目标系统或包源不符则停用该配方，回到官方交互方式；离线候选留为NOT_DEPLOYED。
本仓完整检查的既有8项失败不禁止已核官方交互安装，但不将未通过全套与现场验收的候选自动化直接用于生产。

## 6. 首批可预置矩阵

本表是INSTALL-01的配方要求，实际安装写入仍须INSTALL-00的目标合同有效。

| 内容 | Ubuntu维护节点 | PVE宿主/guest | 预置与启用边界 |
|---|---|---|---|
| 账户、sudo、SSH | 职责所需日常运维账号、sudo、openssh-server；使用批准的用户公钥 | PVE保留其平台认证/管理方式；Ubuntu guest按Ubuntu基线 | 每台独立host key与machine-id；不把用户私钥塞镜像。先双会话/控制台，sshd语法通过再分步收紧密码登录 |
| 时间 | 保留一个有效timesyncd或chrony；RTC UTC，展示Asia/Shanghai | PVE按平台现有实现，guest使用获准时间源 | 不并装两个时间daemon；不能强依赖尚未启动的UM870 VM，不盲改双系统RTC |
| 日志限额 | journald磁盘/运行内存预算和保留期写入配方，按实测剩余容量选 | PVE保留平台日志体系；仅按平台方式配置限额 | 先看当前用量，保全有价值日志；不靠删除事故日志获得空间 |
| 官方更新 | 官方安全源与unattended安全更新策略可预置，明确禁自动重启 | PVE维护窗人工更新，不套Ubuntu unattended策略 | 既有更新策略先核，安装或更新可能启动服务/需重启，先记录窗口与结果 |
| 主机防火墙 | 分步允许获准管理来源后再收紧，其余按角色 | PVE用平台防火墙与管理依赖；不把Ubuntu UFW脚本套宿主 | 先保留控制台与第二会话，读回新连接；不预写未知IP、不清空旧规则求通 |
| 基础CLI | python3、python3-venv、git、tmux、rsync、jq、curl、ca-certificates | PVE仅平台适配且确有需要的官方包；应用工具优先guest | apt模拟/来源审阅后安装，不自动升级Python系统解释器，不全局pip覆盖系统包 |
| 硬件健康 | 按硬件适用准备smartmontools、nvme-cli、lm-sensors、pciutils/usbutils | PVE核平台包兼容，guest仅需guest层工具 | 只读传感器；不自动sensors-detect、不跑重负载SMART长测；缺读数记UNKNOWN |
| SSD/性能 | 保留发行版默认trim与资源策略 | PVE按平台默认与实测预算 | 不盲调swap、CPU governor、超频或刷BIOS |
| Tailscale | 可审阅匹配发行版的官方包源/包并按范围安装 | PVE仅走其适配方式，guest是否独立节点另定 | 包安装可能启daemon，必须读回；自启/登录/DNS/路由/tag变更按当前ADR与精确授权，不默认逐机入网 |
| QEMU Guest Agent | 仅真实KVM/QEMU guest有通道且获准时安装/启用 | 仅guest；宿主管理设置与guest服务分别核 | 不是裸机/PVE宿主必装包，不以安装成功代替guest通道通过 |
| Docker/构建工具/Node/AI Agent | 有明确后续负载时另选版本/来源 | Docker和应用运行在获准独立guest，不放PVE宿主 | 首批不必装；不自动启Agent、Runner、推送、数据同步或模型下载 |

禁自动重启不表示服务不会由needrestart或包维护脚本重启；现役235H等更新也须维护窗口，预先审阅依赖/服务影响，执行后读回SSH、守护与角色服务，不能只看APT退出0。
Tailscale当前单位ADR仍是单网关模型：包可准备不等于获准 `tailscale up`、启Tailscale SSH、改accept-dns、广告/接受路由或改tag。
读取官方包源针对目标发行版，不套旧Ubuntu codename；安装脚本/包脚本可能联网写入并起daemon，须审阅副作用并计入合同。

## 7. INSTALL-02 Ubuntu管理试点与基线

**责任**：系统Agent+现场人员；**输入**：有效单台合同、INSTALL-01审阅配方；优先可用235H，不能占用R3专用路由目标。
**产物**：`INSTALL-02/ubuntu-pilot-receipt.json`、`INSTALL-02/configuration-diff.md`、`INSTALL-02/independent-readback.md`。

- [ ] 控制台保全旧network/guard配置及回退；按获准窗口隔离旧转发/单位作业，单管理口接物理隔离预配置LAN，重启后仍不抢家庭出口。
- [ ] 可用旧Ubuntu优先复用；确需新装且盘级范围有效时使用官方交互最小安装。仅新盘候选ext4+LVM、根64–96GiB，已有系统不为统一布局重装。
- [ ] 手工完成账号/公钥和双会话等前提后，按合同运行当前R3向导，先plan、TTY预览确认、再check读回；时间同步、防火墙/SSH收紧与其余配方单独实施，不能把矩阵全部算向导已自动覆盖。
- [ ] Tailscale包若获准安装，分别返包状态、daemon状态和是否注册；未准入不登录、不接受DNS/路由，不能“装完顺手入网”。
- [ ] 有效重启窗口内做一次受控重启，新会话复验管理与旧guard未复起；独立通过后才给其他适用235H复用同配方。

```sh
# 目标：已核Ubuntu控制台；读取基线/语法，不变更配置。
cat /etc/os-release
systemctl is-active ssh
sudo sshd -t
systemctl --failed --no-pager
timedatectl status
journalctl --disk-usage
lsblk -f
ip -4 route show default
ip -6 route show default
systemctl is-active tailscaled
```

主动SSH/服务请求、重启、apt下载与更新不属于上述只读命令；仅对合同记录的实际目标执行并留原结果，不填固定成功文案。
**独立成功条件**：当前实物/系统/指纹绑定，获准新会话可登录，时间与日志策略读回，重启后角色恢复且无旧转发；未授权来源拒绝有实际证据。
**单台阻断/回退**：SSH语法、指纹、默认路由或guard异常即停，控制台恢复已保全profile；不全局关防火墙、不盲删known_hosts。

## 8. INSTALL-03 独立PVE试点与第二宿主

**当前限定**：01已完成的OS/网络/GRUB与基线不重做；以下新装步骤只适用于03等尚未完成、MAC/磁盘/保护条件与盘级合同均核清的目标。INSTALL-00始终先复核，02和UM870仍保留。

**责任**：虚拟化系统Agent+现场人员；**输入**：已绑定01的盘级/网络合同、官方PVE介质、控制台与审阅配方。
**产物**：`INSTALL-03/pve-host-receipts.json`、`INSTALL-03/storage-and-memory-budget.md`、`INSTALL-03/independent-readback.md`。

- [ ] 仅连接已核目标盘与单管理NIC，确认无数据盘被选中；交互安装器中再核主机名、网桥/物理口、隔离管理地址/掩码/网关/DNS与合同一致。
- [ ] 新盘按ext4+LVM-thin候选；约1TB时根约96GiB，其余留VM池与LVM余量，实际GiB容量读回后决定。
- [ ] 24GB级首轮宿主/余量至少6GiB、常驻VM合计16–18GiB并按实测降低，两限额同时成立；薄置备不算物理容量或恢复证明。
- [ ] 保留PVE平台管理/认证/更新方式；不用Ubuntu脚本改root登录、UFW、网络栈或包源，不在宿主安装Docker/业务Agent。
- [ ] 从获准客户端核PVE证书、认证登录、受信SSH和控制台救援；受控重启后新会话再读回。独立通过01后，才对03应用相同配置配方、独立身份与地址。

```sh
# 目标：已绑定PVE控制台；版本/VM/本地存储读取。
pveversion -v
qm list
pct list
ip -brief address
ip route show
lsblk -f
findmnt --real
```

新PVE宿主先确认storage仅指向已核本地目标，再按获准范围使用 `pvesm status`；它可经插件探测NFS/CIFS/PBS等远端，不能标作纯离线读。现役UM870不默认执行未知storage探测，仅做已获准的只读范围。
**独立成功条件**：物理盘/布局、平台版本/包源、网桥/地址、认证管理与重启证据齐；无第二writer、无生产迁移或未经批准集群。
**单台阻断/回退**：盘/网桥不符即停止，保留旧盘与配置；网络改坏用本地控制台恢复匹配profile/hosts/桥，不靠开放所有接口救急。

## 9. INSTALL-04 干净guest配方与跨CPU恢复

**责任**：虚拟化Agent；**输入**：已通过01、获批样板VMID/存储/隔离网络、独立备份目标与恢复范围。
**产物**：`INSTALL-04/guest-recipe.md`、`INSTALL-04/template-identity-review.json`、`INSTALL-04/restore-receipt.json`。

- [ ] 先建无生产数据的Ubuntu样板guest，候选2–4vCPU/4GiB/32–64GiB按宿主实际下调，保留主机余量。
- [ ] 在guest应用适用的Ubuntu配方；QGA仅在真实guest通道证明后按授权安装并读回宿主/guest双方状态。
- [ ] 模板仅封存通用包/配置，不封存绑定后的machine-id、host私钥、Tailscale state、认证凭据或数据库。
- [ ] 若需cloud-init清理，只在离线/专用样板guest封存窗口审阅；`cloud-init clean --machine-id`不是物理已纳管机清理指令，且不能单独证明SSH host key去重。
- [ ] 克隆的两个隔离guest必须逐一验证machine-id摘要、SSH公钥指纹、hostname、网络身份不重复；不能仅看模板清理命令exit0。
- [ ] 为01→03和可能Intel285H→AMD UM870恢复选择双端实测兼容CPU，不盲设host；跨架构测试只在UM870明确获准且余量足够的隔离目标进行。
- [ ] 备份到不同宿主或独立物理存储，恢复使用新VMID、首启断网或隔离网，对比样板文件摘要、登录/服务及实际恢复耗时，保留现有备份。

**只读核验**：guest复用INSTALL-00身份/块设备及INSTALL-02语法检查；PVE使用 `qm list`、`pveversion -v` 和获准只读配置界面核VM/CPU/guest-agent设置。
**独立成功条件**：样板启停/管理通过、克隆身份独立；有真实备份物理目标和隔离恢复回执后，才对恢复子项判PASS。
**单台阻断/回退**：缺独立存储、VMID冲突、CPU不兼容或身份重复即停；03可保留staging结果并把恢复记BLOCKED，不覆盖现役VM或编造PBS能力。

## 10. INSTALL-05 分别收口235H-B、UM870与02

**责任**：系统Agent+原资产/虚拟化owner；**输入**：六台CAPTURED卡、路由决定、已有系统证据。
**产物**：`INSTALL-05/preserved-and-branched-hosts.json`、`INSTALL-05/i9-and-02-trigger-review.md`。

- [ ] 235H-B：路由A/C且R1/R2时仅应用已独立通过的Ubuntu配方；路由B/R3仅做专用OPNsense兼容/介质/盘和接口合同准备，不先安装Ubuntu；未决维持CAPTURED/PARTIAL或BLOCKED。
- [ ] UM870：核原PVE/VM/存储/启动与vzdump历史，保留系统和全部盘；同盘子目录不算独立备份，不修改原storage定义或迁VM。
- [ ] 285h-02：只返身份、盘/系统保留和后续启用门槛，空盘也可不装；本批CAPTURED/PASS可达到该台范围，不伪造HOME_READY。
- [ ] i9：单位owner按原生准入返代表性任务Run、节点/排队/耗时/峰值资源/结果；满足业务时限和恢复目标时02继续保留。
- [ ] 02未来启用仅在i9真实容量不足、独立恢复目标需要备用或明确独立负载之一有证据且获准后；不能因i9窗口缺失推定不足。

**只读核验**：UM870用 `pveversion`、`qm list`、`pct list`、`lsblk`、`findmnt`及原私有回执对账；235H/02复用INSTALL-00控制台读数；i9只由单位获准通道取真实任务证据。
**独立成功条件**：三个不同处置有各自结果，未把保留当安装失败，未把计划当新数据/任务权限；i9工作不阻塞家中01/03。
**单台阻断/回退**：角色不明或旧配置不安全时该台保持隔离/原盘；其余已获准批次继续，无需批量重装“统一”。

## 11. INSTALL-06 独立验收、返单与单位待办

- [ ] 逐机使用 fleet-ops 原资产 ID 完成[网络加固与性能验收](../../../../fleet-ops/docs/RUNBOOK-machine-maintenance.md)。把安装、管理策略、性能、业务、监控、补丁及恢复读数分别留证；涉及单位接线、救援入口或实际业务的项，在现场实测前保留待验或阻断。

**责任**：独立验证人+交接Agent；**输入**：INSTALL-00—05真实产物、原授权与未解决项。
**产物**：`INSTALL-06/acceptance-by-host.json`、`INSTALL-06/operator-handoff.md`、`INSTALL-06/unit-followups.md`。

- [ ] 逐台从新连接/控制台核身份、盘保留、版本、角色、重启与回退；独立读回而不是复制执行者的成功文字。
- [ ] Ubuntu试点/PVE试点先独立判定，再允许将配方用于下一台；配置配方可复用，活machine-id/私钥/Tailscale state不可复制。
- [ ] 记录Linux无图形登录自启、PVE VM依赖；Mac/FileVault解锁前与睡眠后的边界独立记录，不能用MBP在场保活冒充无人值守。
- [ ] 按CAPTURED/HOME_READY/UNIT_ACCEPTED与PASS/PARTIAL/BLOCKED两维返单；未到单位不填UNIT_ACCEPTED/PASS。
- [ ] 运输前正常停机、标明机箱/盘/网口，保留控制台、原profile和恢复材料；不在运输前自动发布新配置到全舰队。
- [ ] 单位待办列明实际接线、地址查重/名称、旧通道保留、服务鉴权、独立恢复和MBP离开验证，由原owner安排窗口。

**只读核验**：按每台对应系统的上述命令复验，并检查私有证据文件的实际时间、摘要、权限和引用一致；不跑未授权全网扫描。
**独立成功条件**：每台有可追溯证据与明确结果/缺口；没有将系统安装、包存在、服务自启、真实恢复和业务交付合成一个PASS。
**单台阻断/回退**：独立结论不通过时保留原阶段与失败原因，回退该台获批变更或维持隔离；不删旧备份、清标识或重写基线求绿。

## 12. 本批后置项目

下列可准备非敏感候选diff/材料，不在首批装机时顺手启用：生产Agent/Runner运行、监控告警推送、数据同步、模型下载、生产数据库、CPE/WAN与DHCP/DNS切换、子网广告、逐机Tailnet策略扩大、资产事实源写回和正式派工。
资产变更先形成原fleet-ops行级diff供owner复核，未批准不运行生成器write；独立验收前不覆盖原身份或把候选asset改active。
安装失败不授权绕过SSH信任、禁FileVault、开放全网、克隆已登录镜像或把单位数据导入家庭检索层。

## 13. 官方技术依据

- [Subiquity autoinstall reference](https://canonical-subiquity.readthedocs-hosted.com/en/latest/reference/autoinstall-reference.html)：packages/ssh/interactive-sections等能力与磁盘配置须按安装器版本审阅。
- [cloud-init CLI](https://docs.cloud-init.io/en/latest/reference/cli.html)：clean及machine-id清理仅用于经批准样板封存，不替代克隆身份验收。
- [Tailscale Linux安装](https://tailscale.com/docs/install/linux)：按实际发行版选官方包源，包安装与控制面注册分开。
- [Ubuntu ISO验证](https://ubuntu.com/tutorials/how-to-verify-ubuntu)、[Ubuntu发布目录](https://releases.ubuntu.com/26.04/)、[PVE ISO](https://download.proxmox.com/iso/)：文件摘要、签名链、U盘和实机启动分别留证。
- [PVE9.2-1发布页](https://www.proxmox.com/en/downloads/proxmox-virtual-environment/iso/proxmox-ve-9-2-iso-installer)：按其SHA256与实际提供的验证材料核验，不套Ubuntu GPG流程。
- [Ubuntu自动更新](https://ubuntu.com/server/docs/how-to/software/automatic-updates/)：安全更新、重启策略和服务影响分别核实。
- [PVE管理指南](https://pve.proxmox.com/pve-docs/pve-admin-guide.pdf)：平台认证、包源、网络、存储与VM管理沿用其适配方式。

首轮执行先做INSTALL-00及INSTALL-01离线准备。已在合同中明确且仍有效的目标写范围可继续，不重复索要整体许可；真正缺失的盘/网络决策先给具体diff和回退，再单点确认。
