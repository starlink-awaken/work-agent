# 第三台285H：独立PVE装机与接续（2026-11-25）

**现场已安装并验证重启。** 本机为 `unit-hv-04.unit.internal`、`192.168.77.34`，Tailscale `100.110.196.119`。当前进度取[单 WAN 与三台 PVE 实施回执](2026-11-25-single-wan-three-pve-live.md)。下方为装机前计划。

**本次新决定：第三台也装PVE。** 用户已确认这台为全新机、可清空；已有i9继续承担裸机CPU任务。第三台定位为弹性worker虚拟机与实验隔离宿主，先独立运行；首台承载应用、第二台用于staging/recovery的方向保留，UM870不动。这里不建立集群、Ceph或自动HA，三台新PVE不等于已经具备高可用。

本页更新[原五台装机交接](2026-11-23-235h-285h-install-handoff.md)中第三台暂缓/裸机候选的安排，其他保全边界不变；硬件准入取[硬件接续页](2026-11-25-hardware-qualification-and-install-resume.md)，已有结果取[第二台收口](2026-11-24-second-285h-install-live-handoff.md)。**本页是计划，尚未执行第三台安装或初始化。**

## 身份、命名与现场顺序

| 项目 | 本次安排与边界 |
|---|---|
| 不变的资产身份 | `285h-02`，先贴实体标签，逐台识别 |
| 拟用OS/SSH/Tailscale短名 | `unit-hv-04`；FQDN `unit-hv-04.unit.internal` |
| 命名衔接 | 现清单hv-01=首台285H、hv-02=原UM870、hv-03=第二台285H；04未占用。旧`unit-node-01`仍是285h-02的proposed安排，须由原fleet-ops清单owner受控迁移，本页不修改正式库存或生成物 |
| 拟用LAN | `192.168.77.34/24`；网关/DNS `192.168.77.1`。这是候选，未证明无冲突、已保留或已入网 |
| 待采身份 | 实机序列号、BIOS、CPU、内存、SSD型号/容量/序列号、管理MAC及安装后machine-id/SSH host key；不得套用第二台读数 |

1. **验机与留证。** 拍下实体标签、BIOS及硬盘信息；在这台实机跑Memtest，至少4个完整pass且Errors=0后再安装。上一台6400报错、5600四轮零错是上一台证据；不据此批量降频，不刷未知BIOS或修改电压/时序。出现错误先保留截图、停止安装并单独诊断。
2. **确认安装介质和目标盘。** 使用此前已核的ProductCode、31,457,280,000字节（约32GB）PVE安装盘及已核PVE9.2官方ISO，再按现场设备身份确认；设备号会漂。FLEET-SETUP故障SanDisk与未验TOOLS-64不作安装介质。擦除授权只覆盖这台新机经实物核对的系统盘，其他磁盘先移除或明确排除。
3. **解决LAN接线，再填网络。** 当前LAN1供MBP，WAN4已复用LAN2供首台，WAN2已复用LAN4供第二台，WAN1/WAN3为活跃上联；此前现场无交换机。第三台接线须现场单独落实到已确认LAN，不插任意WAN、不拔活跃上联、不自行改端口。核对有线管理MAC、同网段路径及`.34`占用情况（含路由器租约/绑定与ARP；无ping回应不等于空闲），条件不满足先停在网络页。

## 安装界面填写表

安装步骤与字段含义参照[Proxmox官方安装说明](https://github.com/proxmox/pve-docs/blob/master/pve-installation.adoc)。以下容量配方沿用前两台方案，**仅适用于现场确认的约1TB单系统NVMe**；实际容量不同须重算。

| 页面/字段 | 填写或选择 |
|---|---|
| 启动方式 | UEFI启动已核PVE安装盘；正常图形安装，图形不兼容可用Terminal UI |
| Target Harddisk | 以这台实机型号、容量及序列号核对；不照抄上一台`/dev/nvme0n1`或ShiJi型号 |
| Options → Filesystem | `ext4`，使用LVM-thin；不在本次引入ZFS/Ceph |
| hdsize / swapsize | hdsize保留检测到的整盘容量；swapsize `8` |
| maxroot / minfree / maxvz | `96` / `16` / 留空自动；按安装器标示单位填写，maxvz不要填0 |
| 地区/时间/键盘 | China、Asia/Shanghai；键盘按现场实际，常用English (US) |
| root / Email | root密码只在安装器输入；Email填本人可接收通知的真实地址，不写入聊天或回执 |
| Management Interface | 已接LAN且有链路的有线口，按实际MAC识别，不猜nic0/nic1 |
| Hostname (FQDN) | `unit-hv-04.unit.internal`（先完成命名冲突核验） |
| IP / CIDR | `192.168.77.34` / `24`（先通过上述地址检查） |
| Gateway / DNS | 均为 `192.168.77.1` |
| Pin network interface names | 保持勾选；不额外配置bond/VLAN |
| 最终Summary | 再核目标物理盘、hostname、MAC/IP后才点Install；完成后拔安装盘，从内置盘启动 |

失败时保留现场，用Ctrl+Alt+F2读取具体错误；包解压损坏、SQUASHFS/USB I/O、general protection fault等不能靠反复重装绕过。黑屏/无信号先从MBP检查LAN管理页是否仍可达；只有复现显示兼容问题，才沿已审流程备份、最小修改`nomodeset`并验证重启，不据此认定GPU加速或直通可用。

## 安装后初始化与接续Agent指令

**当前预置尚不支持本机PVE一键apply。** [现有setup_core](../../../ops/fleet-setup/setup_core.py)仍将`285h-02`映射为`audit`，这是旧安排的保护闸。不得冒选`285h-03`、复制前两台machine-id/SSH host key/Tailscale state，或把R4当作hv-04已适配。已核R4源在内部可恢复，本次不依赖正在HOLD的资料U盘；具体工具用法见[预置说明](../../../ops/fleet-setup/README.md)。

将下面指令交给接续Agent，逐阶段返单：

```text
目标仅第三台实物285h-02，拟用unit-hv-04。先读本页、硬件接续页、第二台收口及命名方案，核对当前宿主/分支/dirty状态，保留并发改动；不改其他机器、路由器端口或故障USB，不commit/push。
A. 只读核物理身份、Memtest结果、管理LAN/MAC和77.34冲突；确认目标系统盘与清空授权严格匹配后，指导现场按表安装。保存实机读数，不复用第二台序列号或machine-id。
B. 安装后以MBP访问https://192.168.77.34:8006（root/PAM，口令仅网页输入）；采集OS/PVE/kernel、磁盘、machine-id、管理MAC和SSH host fingerprint。核磁盘/存储、dpkg审计、pveproxy/pvedaemon/pve-cluster/ssh及时间同步；先留原配置备份，建立已核管理员公钥的严格SSH访问，不复制私钥。
C. 为真实第三台身份单独设计285h-02→unit-hv-04的PVE适配（候选R5），保留R4旧audit保护；先审实现/测试、包manifest和实际机器plan，再受控apply。此页没有完成该工具改造。按本机apt求解计划处理依赖，上一台14项升级许可不自动扩展到本机，不full-upgrade或绕过签名。
D. 本机独立生成Tailscale身份，由MBP浏览器完成无头授权；核唯一hostname/node ID与SSH身份。初期不接管DNS、不接受子网路由、不启TS SSH、不发布路由/exitnode；核真实direct/relay路径。不得克隆state。
E. 正常重启一次后，fresh严格SSH核LAN与Tailscale同一身份、boot ID变化、配置/公钥/服务与存储持久。角色未部署前保持role_deployed=false。由fleet-ops原owner再迁移proposed命名及纳管；VM业务、备份恢复、GPU、burn-in与跨网搬迁分别验收，不用基线PASS代替。
```

命名依据与迁移边界见[统一命名方案](2026-11-24-fleet-naming-and-access-plan.md)。逐阶段回执至少包含目标身份、实际动作/包变更、备份位置、检查结果和未验项；不得回显口令、令牌、私钥或Tailscale授权URL。

**停止条件：** 实物/盘身份不明、出现需保留数据、Memtest任何错误、没有已核LAN或地址冲突、介质/系统I/O及解压异常、包变更超出当次授权、R5未审或仍落入audit、SSH/TS身份冲突，以及重启后不可达。保留现场与真实状态，不把其中任何一项记成安装/初始化已验收。
