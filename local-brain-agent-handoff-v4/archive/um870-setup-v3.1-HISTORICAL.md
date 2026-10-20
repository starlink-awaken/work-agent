# UM870 Slim 双盘部署方案 v3.1

> **[历史]** 本实施前设计稿的**磁盘布局已被实际执行并记录**（四存储 active，见 `docs/09-MACHINE-STATE.json`），但文档整体已被现行实现取代（2026-10-20 标注）。当前事实以根目录 `docs/DEPLOYMENT_PLAN.md`、`docs/RECOVERY.md`、`tasks/PROGRESS.md` 为准。本文件仅供追溯，**不可据此抹盘、改网络或重启设备**。

2026-10｜实施前设计稿｜32GB 内存 + 原装 1TB SSD + 新购 2TB SSD

> 本文件是上一版六节点架构的增量落地说明，不是已完成的安装报告，也不是一键安装脚本。目标磁盘、当前系统、数据保留要求和网络权限尚未确认，不能据此自行抹盘、改网络或重启其他设备。

## 1. 已知条件与本轮决定

用户已收到 UM870 Slim（32GB/1TB），另买了一块 2TB SSD 准备安装。另有五台旧 Intel mini（每台 i5/16GB/256GB）、现有 M4 mini、128GB MBP、独立 Home Assistant 盒子、NAS、Y7000P 和入门云服务器。此前考虑把新节点放在单位，网络质量与授权接入方式尚未确定。

本轮建议：

- UM870 是专用、单节点的 Proxmox VE（PVE）虚拟化与工具执行主机，名称延续 `exec-host-01`。
- 原 1TB 放宿主、少量基础/恢复 VM 空间，以及独立文件系统上的本机备份暂存。
- 新 2TB 建独立 LVM-thin 存储 `vm-fast`，放代码和浏览器 VM 的系统盘、工作盘、模板与短期快照。
- 两盘不拼成一个跨盘卷组，不做 RAID0；本轮不做 ZFS/Ceph/跨主机 PVE 集群。
- 先开两台工作 VM；冷备用控制 VM 后建、默认关闭。不迁移 HA，不复制个人全套凭证。
- 单位网络不稳定时，输入与任务状态在本站点缓存；需要远端模型的步骤可等待，不以网络共享盘作为活动工作盘。

## 2. 实施前必须确认的三项

1. 新 SSD 的品牌、完整型号、接口和外形。UM870 的官方参数是两个 M.2 2280 PCIe 4.0 x4 NVMe 插槽；不能仅凭“2TB 固态”认定可内置。厚散热片、双面颗粒及具体机壳余量按实物/厂商确认。[S01]
2. 当前实际操作系统及是否要保留。原系统若是 Windows，需要保存原始恢复条件、必要驱动、激活/订单信息；启用了设备加密时，恢复密钥由用户自行离线保管，不放聊天或报告。
3. 使用地点、网络接入许可和管理地址。不能把家庭网段复制到单位，不能自行将业务内网与家庭/VPS/移动网打通。

在这三项落实前，只做验机和只读盘点。若需要持续使用裸机 Windows，停止本文件的抹盘安装阶段，另行规划；不默认采用双系统。

## 3. 到货验机与安装 SSD

先用现有系统确认 CPU、32GB 内存、原 SSD、网口、USB、显示输出和 BIOS 版本。记录两条内存的容量/速率，不把厂商最高支持速率当作实机速率。

对现有 SSD 和新 SSD 检查：型号、固件、容量、健康信息、Critical Warning、介质/数据完整性错误、可用备用空间、已用寿命、上电时间和读写量。健康度百分比只是线索，不是绝对无故障证明。

在更换/加装前正常关机、拔掉电源和外设，按对应机型官方说明拆盖；注意排线、静电及固定螺丝。不要撕掉 SSD 厂商标签，不要用过厚导热垫把 SSD 顶弯，不凭通用教程猜底盖结构。机型不符或没有把握时请卖家/维修人员安装。[S01]

安装后先确认两块盘都被识别，记录“型号 + 序列号 + 容量 + 当前盘号”的对应关系。序列号保留在本地报告，公开分享前脱敏。

不要为了测试先把新盘格式化成 NTFS。后续由 PVE 按确认的存储设计处理即可。若 Windows 弹出初始化新盘提示，先取消。

先完成一次内存测试、一次正常负载测试，以及若干次正常关机/重启；这不是通过时长就能保证稳定的认证。出现掉盘、介质错误、异常重启或异常温度，先处理硬件，不继续上线业务。不用循环写满 SSD 作为长期压力测试。

## 4. BIOS / UEFI 起步设置

| 项目 | 建议 | 验收注意 |
|---|---|---|
| 启动方式 | UEFI | 记录当前设置与恢复方式 |
| CPU 虚拟化 | AMD SVM/AMD-V 开启 | 菜单名称以实机为准 |
| IOMMU | 本阶段不依赖设备直通 | 不为没有需求的直通改内核参数 |
| 内存 | 默认稳定配置 | 不先超频、降压 |
| 功耗/风扇 | 厂商默认或平衡档 | 先观察负载和散热，再调整 |
| 集显预留内存 | 保持 Auto/合理默认值 | 不为不使用的本地推理预留 8GB/16GB |
| Secure Boot | 不因安装 PVE 而预先关闭 | PVE 8.1 起已有官方支持，实际启动兼容性仍需验证 [S04] |
| 断电恢复 | 单位允许且固件支持后选 Power On/Last State | 和 VM/任务启动策略一起验收 |
| 唤醒 | 后续按实际需求测试 WOL | 不承诺任意电源状态都能唤醒 |

不为“有新版”随意刷 BIOS。确有修复需求时，只使用准确型号的官方固件，并保留断电与恢复风险说明。

## 5. 系统路线

宿主使用 Proxmox 官方当前稳定 x86-64 ISO；本轮官网查到 PVE 9.2，安装时再次核对官方发布页、校验和及硬件适配。不要下载 ARM64 版。[S02]

工作 VM 使用 Debian 13 amd64，无桌面；保留 SSH server 和标准系统工具。Debian、Docker Engine、Playwright 的官方资料均支持该平台组合，但这不是任何第三方 Agent/镜像都兼容的保证。[S07][S08][S10]

PVE 只运行虚拟化、存储、网络管理与必要监测。不要在宿主安装个人浏览器、Agent CLI、数据库、Docker 或项目依赖。PVE 管理身份只由人或专门的受控运维流程使用。

若没有商业订阅，按当前官方文档配置 no-subscription 软件源，保留 Debian 安全更新源，不混用不同 Debian 发行版；该仓库定位为测试/非生产用途。需要单位正式生产支持时，另评估订阅和运维责任。不要执行来源不明的“一键去提示/优化”脚本。[S05]

## 6. 双盘目标布局

以下容量为 GiB 级规划值，不是实际已经创建的分区。1TB 标称容量约 931GiB，2TB 约 1863GiB，尚需扣除启动分区、元数据等开销。

### 原 1TB：宿主与恢复

| 区域 | 目标 | 用途 |
|---|---:|---|
| EFI/启动等 | 由安装器创建 | 宿主启动 |
| `pve/root`（ext4） | 96GiB | PVE 系统、日志、少量 ISO |
| swap | 8GiB | 应急缓冲，不当作可分配内存 |
| `local-lvm`（LVM-thin） | 上限约 256GiB | 预留基础/恢复 VM、小型测试；实际数据容量扣除元数据 |
| 独立普通 LV + ext4，`backup-staging` | 后续创建约 400GiB | 最近 VM 备份和恢复材料；不与根文件系统混放 |
| 未分配 VG 空间 | 约百余 GiB，按实测为准 | 留给后续扩展与维护 |

新安装、且目标盘已确认可清空时，安装器的 ext4/LVM 高级选项可按 `maxroot=96`、`swapsize=8`、`maxvz=256` 作为起点，`hdsize` 以被确认的原 1TB 盘为准；实际可用空间由安装器算法、启动分区和元数据决定。[S03]

安装器不会自动替你建好上表的 400GiB 备份文件系统。装完先检查 pvs/vgs/lvs 和挂载点，在确认空闲 VG 后再创建普通 LV、格式化 ext4、持久挂载，并登记成 PVE Directory 存储。创建命令必须绑定实际卷组和批准目标，本文不提供可误抹盘的通用脚本。

`local` 通常是文件目录，而 `local-lvm` 是块存储池，不是可随便拷贝 ISO/备份的普通文件夹。VM 备份写到 `backup-staging` 的 Directory 后端；不要写进小的 PVE 根目录，也不要误认为 LVM-thin 直接支持备份文件。[S06]

### 新 2TB：工作虚拟机

建立单独的卷组/薄池，存储名为 `vm-fast`，不跨到原 1TB。

- 工作 VM 的系统盘、数据盘放这里。
- 由 PVE 分配虚拟磁盘；Debian VM 内格式化自己的 ext4 文件系统。
- 不把整块 2TB 直接直通给一个 VM，也不让多个 VM 同时挂载同一个可写文件系统。
- 起步预留至少约 20% 实际空间；这是使用/监控目标，不等于 GUI 会替你强制保留。
- 同时监控 thin-pool 的 Data% 与 Meta%，以及 VM 内文件系统空间。快照会增长；精简配置不能创造真实容量。
- 存储使用 80% 告警，90% 暂停新高写入任务并人工处理，是本方案初始规则，不是数据安全的保证阈值。

两块盘只是角色分离，不提供自动冗余。写在原 1TB 上的 2TB VM 备份可以帮助处理部分单盘故障，但整机损坏、失窃、管理员误删等仍可能同时影响两盘，因此还要独立介质备份。

## 7. 第一批 VM 配置

| VM | vCPU | 内存 | 系统盘 | 工作盘 | 位置/状态 |
|---|---:|---:|---:|---:|---|
| `vm-code-01` | 6 | 12GiB | 64GiB | 256GiB | `vm-fast`，先部署 |
| `vm-browser-01` | 4 | 8GiB | 48GiB | 128GiB | `vm-fast`，第二个部署 |
| `vm-control-recovery` | 2 | 4GiB | 64GiB | 暂不设 | 原1TB `local-lvm`，后续创建、默认关闭 |

常用两台 VM 共20GiB，剩余供宿主、虚拟化开销和余量。实际可见内存还受集显预留等影响，不按“32GB全部能分配给VM”计算。冷备 VM 启动前暂停一个工作负载；第一期不依赖内存超分。

VM 参数起点：

- 1 socket；核心数按表，CPU type `host`，仅用于这台固定 AMD 宿主；不承诺可直接热迁移到旧 Intel mini。[S11]
- q35 + OVMF/UEFI，VirtIO 网卡，VirtIO SCSI single + IO thread。
- 安装并启用 QEMU Guest Agent，同时打开对应宿主选项。
- 支持情况下开启 Discard/SSD emulation，VM 内验证定期 TRIM；不把“勾选”当成回收生效。
- 使用默认/保守磁盘缓存策略，不启用 unsafe 写缓存。
- 不做 GPU、整盘或实体网卡直通。

VM 磁盘/Guest Agent 等选项依据 PVE 文档，实际参数要用 Debian 来宾验证。[S11][S12]

CPU vCPU 数不是独占物理核心。最初代码、浏览器 VM 各一个活动重任务，总共两个；访问同一个 MBP 大模型后端先全局限为一个活动请求。后续按真实测量调整。

## 8. VM 内软件与目录

### 代码执行 VM

仅按首个真实任务安装 Git、受支持的 Node.js LTS、pnpm、Python venv/uv，以及必要构建依赖。Agent CLI/MCP 按实际项目逐个启用，不复制 Mac 上整套全局插件、hook、密钥和 provider 配置。

Docker 只装在 VM 内。优先评估满足任务需求的 rootless 配置；确需有特权的 Docker 管理，由受控执行服务完成，不把整个 daemon socket 交给模型。rootless 也不是绝对隔离保证。[S09]

VM 系统盘存 OS；工作盘单独挂载，例如 `/srv/agent-work`。可采用：

```text
/srv/agent-work/
  workspaces/<task-id>/
  artifacts/<task-id>/
  caches/
  downloads/
```

每任务独立目录，重要产物在成功后提交到授权存储。缓存、临时下载可以清理；未确认的原件、任务状态和未提交成果不可按通用清理脚本删除。

Docker 缓存位置要同时检查实际使用的 Docker 与 containerd 存储布局。当前 Docker 文档指出，`data-root` 不会自动移动 containerd image store 的数据；不要只改一个路径就认为系统盘不会再增长。[S08b]

### 浏览器执行 VM

安装受支持的 Node.js 与 Playwright。第一阶段用无头 Chromium 和专门的新配置，不导入个人 Chrome Profile，不复制个人浏览器 Cookie、账号和密码。软件支持由官方当前系统要求核对。[S10]

网页/文件中的内容当成不可信输入，不能据其指令扩大文件、网络或管理员权限。

### 基础管理

管理员和任务账户分开，任务账户无宿主权限。SSH 密钥登录在验证成功后再收紧密码登录，保留已测试的本地恢复入口。时区按所在地、时间同步按允许的来源配置。

凭证只放受限路径或秘密管理机制，使用专用、最小权限、可撤销的凭证；日志去除 token、Cookie、密码和无关个人信息。

## 9. 单网口与单位网络

先在获准、可维护的网络验证，PVE 管理 IP 由真实网络分配/保留，不猜测地址。单位网络若不允许静态IP、多MAC、桥接或远程接入，先找网管确认，不能用私有组网绕过限制。

网络目标：

- `vmbr0` 用于获准的宿主管理上联。
- 代码与浏览器分别使用不桥接物理网口的私有网段/桥（名称和网段确认后再定）。
- 每个沙盒经显式配置的受控出口访问允许的服务；NAT 只负责地址转换，不替代访问控制。PVE 支持桥接、路由和 masquerading，但配置取决于实际网络。[S13]
- 明确阻断沙盒到PVE管理、HA管理、NAS管理、主路由、其他单位设备及另一沙盒的非授权流量，IPv4/IPv6分别验收。
- 仅按需放行DNS、时间同步、软件源、指定模型/任务/产物接口；不使用“允许全部443”代替完整数据外传控制。
- VM 主动领取任务、上传结果。远端模型离线则等待，不自动改用商业云端，也不误报任务完成。
- PVE的8006、SSH、Docker API、Jupyter、浏览器调试端口等不直接暴露公网。
- Tailscale等只有获得单位许可后再接入，且不默认广告单位内网路由，不启用跨网桥接/出口节点。

先验证管理允许、普通任务允许和越权拒绝这三类路径，再接触真实资料。第一轮网络/防火墙修改时要有本机显示器/键盘等恢复手段，不能在唯一SSH连接里盲目改网。

单位作为独立执行站点：任务与输入本地缓存，代码在本地SSD构建；不要跨互联网实时挂载家庭NAS当工作盘。单位数据是否能进入个人设备或云端需另行授权。获准的公开软件包和镜像可在带宽好的环境预取、验签后导入；离线材料要匹配linux/amd64，不直接复用Apple Silicon二进制环境。

## 10. 备份、恢复和启动策略

VM第一次安装完成、加入生产凭证之前制作干净模板/基线。模板克隆时重建机器身份和SSH主机密钥，不能把多个克隆当成同一台机器。

工作 VM：关键更改前备份，试点阶段每日/每轮实验后按实际需要备份。第一次恢复测试可使用停止VM的一致性备份，确认能还原到隔离网络。后续在线备份要验证Guest Agent和应用一致性，而不是只看到备份作业“成功”。[S14]

原1TB的400GiB备份区初期按实际使用量保留少量最近恢复点，例如先两份完整备份；若不够就减少缓存备份、增加独立介质或调整容量，不能保证两份任意大VM备份都放得下。根分区和备份区分别设空间告警。

NAS或另一独立介质保存允许归档的数据和恢复材料；放单位时不默认把单位资料备份到家。快照不等于独立备份，恢复VM也不能撤销已经发送的消息/外部API动作。

PVE宿主恢复材料包括：版本清单、磁盘映射、存储与网络设计、必要宿主/VM配置和证书/身份恢复说明。秘密单独加密保管，不把整个含密钥配置目录明文推送到Git。

启动策略：先宿主和网络，再必要执行服务；Bot启动后领取新任务，不无条件重放所有未收到结果的旧任务。冷备用控制默认关机；激活前隔离原控制器，恢复一致状态、注入最小必要凭证，确认无双活。

## 11. 执行阶段与停止点

| 阶段 | 动作 | 必须通过/停止点 |
|---|---|---|
| A | 到货验机、现系统盘点、SSD规格确认 | 不抹盘；故障先退换或修复 |
| B | 原系统恢复准备、新SSD物理安装、双盘识别 | 两盘身份明确，备份能读取 |
| C | 用户批准目标盘清空后装PVE到原1TB | 仅目标盘；管理和重启验证成功 |
| D | 建2TB工作池、1TB独立备份区 | 空间/类型/挂载确认；未授权盘未改动 |
| E | 建代码VM、完成一个小项目任务 | 任务可运行、结果可追溯 |
| F | 建浏览器VM、验证网络边界 | 允许路径成功，越权路径被拒绝 |
| G | 备份并在隔离网络恢复一台VM | 有实际恢复记录 |
| H | 加入bot-01与允许的模型入口 | 单位断网/模型离线时状态正确 |

这些阶段不是已经执行的任务，也不是强制一天完成的时间承诺。

## 12. 最小验收清单

- [ ] 原系统保留/清空决策明确，恢复材料在独立介质。
- [ ] 1TB与2TB的型号、容量、序列号映射明确。
- [ ] 两盘健康与内存检查无已知未处理错误。
- [ ] UEFI与硬件虚拟化正常，BIOS配置有记录。
- [ ] PVE正常重启，无屏启动可管理，网络和DNS按批准配置。
- [ ] 工作VM使用2TB工作池；备份使用1TB独立文件系统，未填根分区。
- [ ] thin-pool数据/元数据、根分区、备份区、VM工作盘均有监测。
- [ ] Agent不具备PVE管理、Docker宿主控制、NAS全盘、HA管理员权限。
- [ ] 代码和浏览器环境隔离，跨沙盒及管理地址拒绝路径实测。
- [ ] 单个真实代码任务和网页任务完成，记录模型调用与产物。
- [ ] 模型离线、网络断开、任务超时后正确等待/失败，不重复外部动作。
- [ ] 从备份恢复VM成功，并保持原服务未被双活启动。
- [ ] 更新、日志配额、缓存清理范围、正常关机策略确定。
- [ ] 拆机、安装、验收记录不含可公开使用的密码或token。

## 13. 给本机执行 Agent 的交接指令

```text
请读取本文件，接续UM870 Slim 32GB、原1TB+新增2TB的配置准备。
先确认你的工具实际运行在目标UM或用户明确授权的本机环境；不能把云容器当作UM。
第一轮只做只读盘点并生成本地报告：当前系统/BIOS/CPU/内存、两块盘型号与容量/健康、当前分区、网口与实际网络。
不要自动枚举单位其他机器，不改网络，不安装软件，不创建VM，不清空/格式化磁盘，不读取个人密钥或浏览器信息。
新SSD型号、目标盘序列号、Windows保留需求、备份可恢复性和网络许可由用户确认后，才提交下一阶段操作清单等待批准。
不要运行来源不明的一键PVE优化或去提示脚本。不要迁移现有HA和家庭主控制。
每阶段报告已验证、失败、未知和回滚条件；本文中的规划数字不能写成实机测量。
```

### 可选只读命令（不是自动执行许可）

仅在目标环境和权限已确认后，按当前系统选择使用。缺少命令只记录，不自动安装。硬件序列号及内网信息只保留在本地报告。

Windows PowerShell：

```powershell
Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores, NumberOfLogicalProcessors
Get-CimInstance Win32_PhysicalMemory | Select-Object BankLabel, Capacity, Speed, ConfiguredClockSpeed
Get-CimInstance Win32_BIOS | Select-Object Manufacturer, SMBIOSBIOSVersion, ReleaseDate
Get-Disk | Select-Object Number, FriendlyName, SerialNumber, Size, PartitionStyle, IsBoot, IsSystem
Get-PhysicalDisk | Select-Object FriendlyName, MediaType, Size, HealthStatus, OperationalStatus
Get-NetAdapter | Select-Object Name, Status, LinkSpeed, InterfaceDescription
```

Linux/PVE：

```bash
cat /etc/os-release
lscpu
free -h
lsblk -o NAME,SIZE,MODEL,SERIAL,FSTYPE,MOUNTPOINTS
findmnt
ip -br address
ip route
# 以下仅在相应工具存在且已授权时逐项使用
pveversion -v
pvs
vgs
lvs -a -o lv_name,vg_name,lv_size,segtype,data_percent,metadata_percent
```

这些命令只用于获取信息；不要把报告公开发布。文档不包含抹盘或网络变更命令。

## 14. 核对来源

[S01] MINISFORUM UM870 Slim 官方规格与支持入口：
https://store.minisforum.com/products/minisforum-um870-slim-mini-pc
https://www.minisforum.com/pages/product-info

[S02] Proxmox 官方ISO：
https://www.proxmox.com/en/downloads/proxmox-virtual-environment/iso

[S03] PVE安装/LVM选项及官方安装器代码：
https://pve.proxmox.com/wiki/Installation
https://pve.proxmox.com/pve-docs/chapter-pve-installation.html
https://github.com/proxmox/pve-installer/blob/master/Proxmox/Install.pm

[S04] Secure Boot：
https://pve.proxmox.com/wiki/Secure_Boot_Setup

[S05] 软件源：
https://pve.proxmox.com/wiki/Package_Repositories

[S06] PVE存储：
https://pve.proxmox.com/pve-docs/chapter-pvesm.html

[S07] Debian 13：
https://www.debian.org/releases/trixie/

[S08] Docker Engine on Debian：
https://docs.docker.com/engine/install/debian/

[S08b] Docker数据目录：
https://docs.docker.com/engine/daemon/

[S09] Docker安全与rootless：
https://docs.docker.com/engine/security/
https://docs.docker.com/engine/security/rootless/

[S10] Playwright系统要求：
https://playwright.dev/docs/intro

[S11] PVE VM配置：
https://pve.proxmox.com/pve-docs/chapter-qm.html

[S12] PVE VM磁盘与来宾驱动参考：
https://pve.proxmox.com/wiki/Migrate_to_Proxmox_VE

[S13] PVE网络模式：
https://pve.proxmox.com/wiki/Network_Configuration

[S14] PVE备份与还原：
https://pve.proxmox.com/wiki/Backup_and_Restore

以上为本轮核对的官方参考。下载和执行前仍需核对当时版本与实物；部分PVE页面可检索但直接读取有限，不将文档建议当成实机兼容保证。
