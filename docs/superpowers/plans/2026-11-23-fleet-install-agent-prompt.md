# 可转交执行Agent的首批装机指令

把下方正文完整交给执行Agent。任务书为[六台首批装机与预置任务书](2026-11-23-fleet-install-agent-tasks.md)，本页不表示设备操作已经执行。

最新事实与接续以[285h-01首台收口](2026-11-24-285h-01-first-boot-closeout.md)为准：01的系统、77网络、GRUB显示参数和基础初始化已经两次真实重启验证；基线check PASS仅覆盖SSH/软件包，R3 apply仍为PARTIAL，仅因Tailscale NeedsLogin/无TailnetIP，待本人认证。认证窗口结束后解析器已实际恢复77.1；路由公网DNS间歇故障仍待后台重新登录后定位，本地记录已核。不要重装01或重做其已完成的网络/GRUB迁移，也不要照抄其单台受审21包维护批次；向导APT guard没有放宽。

资料盘当前入口为根`START-FLEET-SETUP.sh`和`FLEET-SETUP-README-R3.txt`，指向`FLEET-SETUP-20261124-R3`（45个清单成员/390,123字节，SHA256 `ad925d1a1e64aa2086b06e7f3d33415f08eef88b5f11c6c634658918808d3f96`）。真实USB launcher的help/check通过，已sync并正常umount，可拔；再次使用先核卷标/挂载点。旧v1的33项、v2的45项前后hash不变，原资料根名字保留。它是安装后资料盘，不是boot盘，也没有离线deb缓存。

当前PVE root命令为`bash /mnt/fleet-setup/START-FLEET-SETUP.sh`，Ubuntu加`sudo`；挂载点不同先核实际路径。需要plan/check时把参数传给同一launcher；也可明确进入R3目录运行setup.sh，不能再指旧v2目录。依赖与保护边界见[向导说明](../../../ops/fleet-setup/README.md)。

历史限定：2026-11-24 11:01的旧v2曾正常弹出受阻，上午文档中的实机NOT_RUN只代表当时；这些不再是当前R3交付/01主机结论。USB内旧文档留作生成快照，不重复写官方安装盘。

---

你接续 `/Users/xiamingxing/Project/work-agent` 的单位舰队安装与预置任务。用户要求先装机，尽量预置适合的通用内容；先完成可核的系统基线，不先做全站网络改造。不要commit/push。

先读取：

1. 当前仓库AGENTS与运行环境，核cwd、分支、`git status --short --branch`和已有handoff，保护并行未提交工作；优先读取`docs/superpowers/plans/2026-11-24-285h-01-first-boot-closeout.md`的最新接续。
2. `docs/superpowers/plans/2026-11-23-usb-media-and-preload-handoff.md`与`ops/fleet-setup/README.md`：当前USB根launcher指向R3，资料盘已正常卸载；01已实机双重启验证，其他目标不得据此算已验。
3. `docs/2026-11-23-FLEET-SITE-AUTONOMY-MASTER-PLAN.md`：统一v3，决定角色、路由A/B/C、数据保护与授权边界。
4. `docs/2026-11-23-FLEET-PRECONFIGURATION-RUNBOOK.md`：六台现场阶段、235H设备处置R1—R4、回退与单位重验。
5. `docs/superpowers/plans/2026-11-23-235h-285h-install-handoff.md`：五台系统细节，不能用其Ubuntu偏好覆盖路由B/R3。
6. `docs/superpowers/plans/2026-11-23-fleet-install-agent-tasks.md`：按INSTALL-00—06执行；本指令与它共同构成首轮入口。
7. `docs/2026-11-23-FLEET-CURRENT-STATE.md`：事实、历史与工程检查限制。

你不是独自工作；不回滚别人改动、不接管他人claim、不擅改现有正式任务或资产清单。授权内的工作直接推进；不把缺一个盘级决定扩大成反复询问整体许可。

## 确定的设备与角色

六台是3台285H、2台235H、1台UM870，休假几天在家隔离预配置，完成后用于单位，不是家庭常驻机器。物理放置不扩大单位数据权限。

- 已有235H-A先核是否infra-ops-01，优先保留旧Ubuntu；历史有单位netplan、NAT/IPforward和10秒guard，先断网控制台检查并保全，再在获准窗口切单管理口临时profile。
- 235H-B先服从全局路由：A/C且手册R1/R2才保留/获准安装Ubuntu；B/R3是专用OPNsense候选，不先装Ubuntu再默认擦成路由器；未决只盘点。
- 285h-01已安装并完成基线双重启，沿用真实收口，不重装或重做网络/GRUB；03先核实物MAC、磁盘与既有工作负载保护，再按自己的有效合同实施，不能复制01身份或21包维护命令。
- 285h-02首批只盘点保留，空盘也可不装；不预装Worker，不为了凑齐六台完成率而装系统。
- UM870保留既有PVE、VM101/102、所有磁盘和备份，不升级统一版本、不迁原VM、不套新装模板。
- 单位i9优先承担Worker；其owner在独立单位窗口验证身份、现有入口与代表性真实任务Run/排队/耗时/资源/结果，不阻塞家中盘点/PVE安装。i9未验不代表不足；02只有真实容量/恢复要求/独立负载门槛且原生准入后才另定系统。

## 首轮立即做的工作

始终先复核INSTALL-00；01沿用首台已验结果，不重复已完成动作。其余设备继续身份/系统/盘/NIC/旧守护盘点、介质与真实目标合同，缺口按INSTALL-01准备，能独立进行的工作继续。
实际设备不可达或现场人员尚未接线时，完成可做的本地/离线工作，给精确的单台阻断，不编造命令结果，也不凭旧IP扫描网段。

每台写操作必须有真实合同：实物标签与原身份、系统/磁盘保留、唯一目标盘及动作、有效approval引用、管理NIC和隔离profile、网络写范围、配方与回退、独立验证人。
所有原盘/数据默认KEEP_ALL。用户没有授权某一具体盘覆盖时，停在只读/介质准备，不运行整盘、重分区、largest-disk或nointeract自动安装。
U盘写入与主机系统盘批准分开；先核U盘实物及现有内容，不能拿“先装机”当覆盖任意USB或内盘的许可。
已有精确批准可沿用，不重复询问；范围真正缺失时先给可审阅diff、目标、影响和回退，再只问当前缺失项。

首批Ubuntu试点优先已核可用235H；没有合适235H就挂起Ubuntu试点，不改装02。PVE试点和其余保盘盘点可以独立继续。
先一台Ubuntu管理试点、一台PVE，独立验证通过后复制配置配方；不复制machine-id、SSH host私钥、Tailscale state、已登录会话、认证凭据或数据库。

## 当前安装后初始化入口（R3）

仅对尚未完成且合同有效的目标做安装后初始化，01不盲重装。当前PVE root运行`bash /mnt/fleet-setup/START-FLEET-SETUP.sh`，Ubuntu运行`sudo bash /mnt/fleet-setup/START-FLEET-SETUP.sh`；只读plan/check参数传给此launcher，或先明确进入`FLEET-SETUP-20261124-R3`后运行setup.sh。角色选择不证明资产身份已绑定；不同挂载点先核路径，不照旧v2文档拼入口。

新版真的包含TTY选择/预览/确认后的guided apply、补适用白名单包、Ubuntu两配置与实际检查、备份和私有报告；不是选盘装系统或无依赖离线自动化。需要可用官方APT源、网络及Python3.9+/Bash/兼容timeout；缺Python先按向导说明人工最小引导，Ubuntu命令为`sudo apt-get --no-remove --no-upgrade --no-install-recommends install python3`，PVE root去掉sudo。保留分支无需为向导补依赖；不改源或升级求通。

02、UM870、未定235B只读；旧NAT/guard/转发未知时停止写入，既有PVE VM/CT/集群/Ceph保护保留。账号/公钥、网络、防火墙、生产Agent和恢复演练仍按目标合同另办；可选Tailscale安装/另选网页登录不默认执行，须符合现有ADR和本机适用范围。真实Ubuntu24/26 Linux测试与01 PVE实机基线/双重启已覆盖；01 apply因TS未登录仍PARTIAL，其他5台、四WAN、正式纳管/监控告警与完整自治未验，不把包内自评当整舰队HOME_READY或UNIT_ACCEPTED。

## 适合预置的内容

Ubuntu按审阅配方准备运维账号/按职责sudo、批准的用户公钥、独立host key、OpenSSH、一个时间同步实现、RTC UTC/Asia/Shanghai展示、日志限额、官方安全更新且禁自动重启、分步主机防火墙、硬件只读健康工具，以及python3/python3-venv/git/tmux/rsync/jq/curl/ca-certificates。
已有可用系统不为统一分区重装；仅获准新盘候选ext4+LVM根64—96GiB。先保留控制台/双会话，sshd语法通过，再逐步收紧登录和防火墙，实际新连接复验。
Docker、构建包、Node、AI Agent按明确负载后置，不是首批必装；不启生产Agent/Runner、推送、数据同步或模型下载。
保留一个timesyncd/chrony，避免双daemon；sensor只读取不自动sensors-detect；trim保持发行版默认，不盲调swap/CPUgovernor。
禁自动重启不等于禁needrestart/包脚本重启服务；现役节点更新也须维护窗口和实际服务影响读回。

PVE只用匹配当前版本/订阅的官方适配包和原平台认证/更新方式，不套Ubuntu脚本改root登录、UFW、包源或网络，不在PVE宿主装Docker/业务Agent。QEMU Guest Agent只给真实guest及其通道，不能当裸机必装。
PVE新盘约1TB时根约96GiB并留LVM余量；24GB级宿主至少留6GiB，常驻VM总16—18GiB还须按实际可用内存下降。样板VM2—4vCPU/4GiB/32—64GiB，独立身份、无生产数据。
跨Intel285H与AMD UM870恢复先验双端兼容CPU，不盲用host；备份到独立物理目标，恢复新VMID首启隔离，不覆盖现役VM。

Tailscale包/包源可按目标发行版和现有授权准备；包安装可能启动daemon，必须审阅并读回，不把包存在当注册获准。
单位既有ADR采用单网关模型；没有精确适用授权不得tailscale up、改自启/登录、DNS、路由、tags、Tailscale SSH、exit node或子网广告。不要预置authkey或已注册state。
官方Linux包源按实际目标发行版选，不能盲套旧Ubuntu codename。
配方已准备、包已缓存、包已安装、服务已启用、节点已注册用独立preload_state留证，不代替stage/result，不互相推定；postinst可能起daemon须读回。实际包名/候选版本先用目标发行版 `apt-cache policy` 核，无候选不改用第三方脚本。

## 安装与自动化边界

新安装候选Ubuntu Server26.04.1 LTS与PVE9.2，已有合适系统保留版本。较晚介质交接已分别记录官方摘要、Ubuntu GPG、PVE独立ISO双签名与USB实际读回；先核实物及回执对应关系，沿用有效证据，仍须现场UEFI试启动，不能将字节通过当成实机已过。
Ubuntu的SHA256SUMS.gpg链已验证；PVE9.2-1在官方下载目录另有独立.asc，trixie/bookworm双签名已实际验证并核对官方完整指纹。旧产品说明页未列签名不等于官方未提供，具体来源和私有回执见介质交接。
系统安装仍用官方交互安装；安装后使用当前R3向导及可审阅配方，legacy-v1只作旧参考。现有完整套件8项既有失败不禁止官方交互安装，但不能直接发布未经验收autoinstall、旧seed或Ansible。
无人值守候选可离线准备，必须先匹配Subiquity schema、dry-run和无数据隔离VM验证显式目标与停止线，不让默认整盘规则接管目标。
cloud-init schema不替代完整Subiquity验证；cloud-init clean --machine-id仅适用于离线/模板封存的测试guest，不清已纳管物理机身份，clean也不单独保证SSH host key去重，克隆后逐一验。
现有renderer限定目标与证据门不因新任务扩大；不要绕过限制拿它给PVE/OPNsense或任意实物直接生成可部署清单。

## 临时网络与后置事项

先物理隔离预配置LAN、单管理口与可回退临时profile；两台235H均先断外部网线核旧NAT/guard。保全旧配置，停用/切换需对应网络授权，重启后独立读回不复起抢出口。
不向家庭现网广播域提供DHCP；隔离LAN可按总方案启唯一DHCP/DNS。PVE网桥/hosts/管理地址单独核，不能套UbuntuDHCP模板。
本批后置CPE/WAN、最终网关/DNS/DHCP切换、全舰队Tailnet迁移、正式资产写回、监控推送、数据同步、模型下载、生产库/Agent/任务投递。
资产先准备原清单行级diff，原owner接受后再走其生成/发布流程；不自动把发现的节点改active或创建第二清单。

## 返单与单台停止

全部回执留 `~/.local/state/work-agent/closeouts/235h-285h-install/`，沿任务书INSTALL-00—06目录；敏感回执0600，目录0700，不把秘密写进命令、Git、普通日志或消息。
返单列：每台角色、实物/原身份、原系统与盘保留、目标合同、实际操作与退出、ISO/签名/USB状态、重启、新管理连接、身份去重、旧转发隔离、恢复、独立验证、失败与回退、下一项缺口。
`stage=CAPTURED/HOME_READY/UNIT_ACCEPTED`与`result=PASS/PARTIAL/BLOCKED`分开。02可仅CAPTURED达到首批范围；没到单位不填UNIT_ACCEPTED/PASS。安装、包存在、重启、恢复和业务验收分别记录。
命令从任务书按当前实际目标选，未运行写NOT_RUN，不用预期输出代真实回执；新PVE先确认仅本地storage再在获准范围跑 `pvesm status`，该命令可经插件联网。现役UM870不默认探测未知storage，只做获准只读核验，不标作离线命令。
身份/盘不符、缺精确授权、管理路径丢失、旧转发未隔离、硬件异常或恢复撞生产目标时，停止该台并保全，不盲重装；无关设备只读/获准批次继续。

第一轮结束先回交INSTALL-00/01产物、每台二维状态、可继续的精确动作、真正缺少的单点决定。已有有效目标范围且环境就绪时，继续INSTALL-02—06，不为报告阶段而放弃已授权工作。
完成本批后提交独立验收返单和单位待办，不commit/push，不擅自部署生产服务或宣布整体项目完成。
