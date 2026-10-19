# 实机状态快照（证据优先）

**记录时间：2026-10-16，根据用户 PVE Shell 原始输出。** 本快照不自动更新；后续 Agent 必须再次只读验证。

## 1. 已核实：UM870 Slim / exec-host-01

| 对象 | 用户终端输出 | 类型 |
|---|---|---|
| 宿主 | `exec-host-01`，Proxmox VE 9.2.0，管理组件 9.2.2 | 已验证 |
| 内核 | `7.0.2-6-pve`，x86_64 | 已验证 |
| CPU | AMD Ryzen 7 8745H，8 核/16 线程 | 已验证 |
| 内存 | Linux 可见约 29GiB；当时可用约 27GiB；swap 8GiB | 已验证 |
| 系统盘 | Kingston `OM8TAP41024K1-A00`，`/dev/nvme0n1`，约 953.9G | 已验证 |
| 数据盘 | Lexar `SSD THOR PRO 2TB`，`/dev/nvme1n1`，约 1.9T | 已验证 |
| 网卡 | PVE 管理 `vmbr0: 192.168.77.10/24`，实体 `nic0` UP | 已验证 |
| 默认路由 | `default via 192.168.77.1 dev vmbr0` | 已验证（不代表网关实际在线） |
| 本地交换机 | MBP ↔ UM870 已通过交换机通信；Windows 期间 Ping 已通 | 用户操作验证 |
| Wi-Fi | MediaTek MT7902 PCIe `[14c3:7902]`，`iw dev` 无接口、驱动未绑定 | 已验证 |
| 无线内核支持 | `mt7921e` 模块存在，但设备未匹配绑定；当前没有 MT7902 固件文件 | 已验证 |
| 备用互联网 | 随身 Wi-Fi：标称 1.5TB/月，无以太网口 | 用户陈述 |

## 2. 已核实：Kingston 1TB 上的 LVM

| 卷／存储 | 实际状态 | 类型 |
|---|---|---|
| `pve/root` | 96GiB，ext4，挂载 `/` | 已验证 |
| `pve/swap` | 8GiB | 已验证 |
| `pve/data` | 256GiB，LVM-thin，PVE 名称 `local-lvm`，Data% 0.00 | 已验证 |
| `pve/backup-staging` | 400GiB，ext4，挂载 `/mnt/pve/backup-staging` | 已验证 |
| PVE `backup-staging` | Directory，`active`，`content backup`，可见容量约 393GiB | 已验证 |
| `pve` VFree | 约 190GiB 未分配 | 已验证 |
| PVE `local` | Directory，约 94GiB，主要 ISO／模板等 | 已验证 |

`/etc/fstab` 新增备份挂载项，实际 UUID 曾检查一致；`findmnt --verify --verbose` 回报 `Success, no errors or warnings detected`，`mount -a` 没报错。

> 注意：聊天输出中的 UUID 曾与过去对话里的 EFI UUID 混淆过，实际安装后 `/boot/efi` UUID 为 `7C69-2438`；备份卷 UUID 在机器上有记录。新 Agent 使用 `blkid` **现场核查**，不靠旧对话里的 UUID 做写入操作。

## 3. 已核实：Lexar 2TB 上的 LVM-thin

| 项目 | 实际状态 |
|---|---|
| PV | `/dev/nvme1n1` |
| VG | `vm-fast`，约 1.86TiB |
| thinpool LV | `vm-fast/vm-fast`，约 1.83TiB |
| PVE storage ID | `vm-fast`，`lvmthin`，`active` |
| Data%/Meta% | 0.00% / 0.15%（最后一次输出） |
| 空闲 VG | 约 376MiB（其余已进入池和元数据） |

不要因为 VG 只剩 376MiB 就误认为数据盘空间不足：VM 用的是已经分配给 thin pool 的约 1.83TiB，需看 `pvesm status`、thin Data%/Meta%。

## 4. 尚未证实，禁止写为已完成

- **未证实 Debian ISO 已下载/上传**、未证实 `vm-code-01`、`vm-browser-01` 或任何 VM 已创建；最后存储 Data% 0.00，不能仅凭此断言绝对无 VM，仍需 `qm list`／`pct list`。
- `192.168.77.1` 仅是计划网关，旧 360 P1 路由器据用户当时说法要下周才能拿到；**未证实 WISP 实际配置与稳定性**。
- UM870 内置 MT7902 在当前内核不可用，不得假定它已通过随身 Wi-Fi 联网。
- PVE 是否已完成重启后自动挂载演练、备份还原验证：待核实。
- PVE HTTPS 管理可用曾由用户在本地访问并操作，但不能推断任何新 Agent 已取得局域网访问能力或 PVE 凭证。
- PVE VM 网络隔离、防火墙、权限、ISO 验证：均未证实完成。
- 五台 Intel mini 的年份/型号、系统安装、SSH 与工作状态：未核验。
- 家庭 M4 mini 主调度服务是否真实上线：未知；架构角色只是计划。
- 单位对个人实验网、MBP 双网和移动网络出口的许可状态：未知；不得擅自推定获批。

## 5. 如何只读复核

在拥有许可的 PVE shell：

```sh
pveversion
pvesm status
qm list
pct list
lsblk -o NAME,SIZE,MODEL,FSTYPE,MOUNTPOINTS
pvs; vgs; lvs -a -o vg_name,lv_name,lv_size,segtype,data_percent,metadata_percent
findmnt /mnt/pve/backup-staging
ip -br addr; ip route
```

严禁用 `wipefs`、`mkfs`、`lvcreate`、`lvremove` 或磁盘 GUI 清除来完成只读复核。

---

# 6. 2026-10-19 现状追加（ Infrastructure Agent 实测，证据在 work-agent 仓库）

## 执行面（单位实验网）
- VM 101 `vm-code-01`：Debian 13.7 / 6C12G / 64G thin / 192.168.77.11 / worker.service v0.2.1（lb-task/0.1，白名单+token+prlimit沙盒+jsonl账本）/ python3.13+Node22+git+guest-agent / NTP客户端
- VM 102 `vm-browser-01`：Debian 13.7 / 4C8G / 48G thin / 192.168.77.12 / worker(node白名单, Playwright+Chromium 可用) / guest-agent
- 安全：PVE root SSH 仅密钥(prohibit-password已验证)；cluster.fw(DROP,白名单77.0/24,VM管理面封禁)；VM级firewall=1各自放行22/icmp(/8080)；API Token agent@pve!localbrain(privsep,PVEVMAdmin+PVEDatastoreUser)；2FA(TOTP)配置入口已交用户
- 网络：出口暂为 MBP NAT(临时,pf en10)；vmbr1 10.77.0.1/24 预建+MASQUERADE 未启用；VM→PVE管理面已封禁(验证000)
- 运维：备份任务每日21:00(keep-last=3)+rsync异机(每日09:00)+宿主配置快照；巡检每日09:30(存储/VM/备份新鲜度/双worker/演练90天)；VM自动安全补丁；时区CST；宿主NTP→77.11(chrony链)

## 推理面（MBP）
- 已有栈[用户自建]：omlx-server :8000(OpenAI兼容,含whisper/bge-reranker/Qwen3.5等)、ollama :11434(embeddinggemma-2/muse-glimmer-30b/gemma4-31b-mlx)、LM Studio 0.4.26、:4000疑似网关 —— 不重复建设

## 协议与调度
- lb-task/0.1 落地(见 work-agent/docs/TASK-PROTOCOL.md)；MBP launchd 08:00 每日真实任务(fx+weather已验证成功,结果归档~/Results/localbrain/)

## 未证实/待办
- 2FA未完成用户扫码；push-url未配置；360 P1未到货(宿主无法打补丁、NTP借道)；五台mini未接入；家庭/VPS未登记；vmbr1未迁移(跑不可信代码前必须)
