# 三台 285H Ready-to-Install 方案（2026-11-09 · OMOStation V6.1）

> 硬件: Intel Core Ultra 9 285H (16C/16T: 6P+8E+2LPE, 无 SMT —— WebSearch 已核) / 24GB DDR5 / 1TB NVMe ×3
> PVE 版本口径注: 元包 proxmox-ve=9.2.0 / manager=9.2.2(um870 实测), ISO 9.2-1 装完 apt 升级即对齐 —— 台账 9.2.2 无错, 早上所见 9.2.0 是元包口径。
> 台账: fleet-ops `hosts.toml` 已预登记 `285h-01/02/03`（proposed, lan .33/.34/.35 占位）
> 介质: PVE = `~/Downloads/proxmox-ve_9.2-1.iso`（清华镜像）; Ubuntu = `ubuntu-26.04.1-live-server-amd64.iso`（与 infra-ops-01 共用）
> 权威约束: 本方案只读审计+离线设计; 清洁安装须用户确认"设备数据可清除+网络+身份"; 不建第二套调度/目录/资产真相。

## 0 · 到货验机（三台同款, 逐台跑, ★多 SKU 混图风险与 235H 同理）

```bash
lscpu | grep -E 'Model name|CPU\(s\)|Core|Thread'   # 应见 Ultra 9 285H, 16C/16T
sudo dmidecode -t baseboard -t memory                # 24GB 几条? 槽位? 可否升 64G
lsblk -o NAME,SIZE,MODEL                             # 1TB NVMe 型号
ip -br address                                       # 网口数/速率
```
**实机 ≠ 285H → 停, 改台账再继续**（同 235H 验机纪律）。

## 1 · BIOS（三台同）

来电恢复=Last State / 禁睡眠 / UEFI+Secure Boot 开 / 记录 BIOS 版本。

## 2 · 网络与身份规划（接实验网 77 段, 沿用既有生态）

| 机 | lan_ip(占位) | hostname | 系统 | 角色 |
|---|---|---|---|---|
| 285h-01 | .33 | 285h-01 | **PVE 9.2** | 生产应用宿主 |
| 285h-02 | .34 | 285h-02 | **Ubuntu 26.04.1** | 数据处理+AI Worker |
| 285h-03 | .35 | 285h-03 | **PVE 9.2** | Staging/隔离/恢复演练 + **PBS 重建首选** |

- DHCP 起步, 稳定后路由器保留（同 235H 原则, 不双重静态）
- PVE 管理面仅 8006 on LAN; **不开公网/跨段转发**; SSH 密钥制
- **um870(exec-host-01) 是现役 PVE 9.2 同版**——01/03 装完即并入同一管理习惯（pvecm 单机不组集群, 三宿主各自独立, 避免仲裁盘依赖）

## 3 · 分区与资源预算

### 285h-01 / 285h-03（PVE, 单盘 ext4+LVM-thin——照 um870 惯例）
| 卷 | 大小 | 用途 |
|---|---|---|
| 系统安装器默认 (ext4+LVM) | ~100GB | PVE root |
| LVM-thin 剩余 | ~870GB | VM 磁盘池 |

资源预算（285h-01 生产）: VM 总内存 ≤20GB（留 4G 宿主）; 单 VM 常驻 4-8G 起步, CPU 用核绑定避免 E/P 核错配抖动。
285h-03（staging）: 同布局, thin 池随演练重建; **预留 200GB thin 给 PBS 数据区候选**。

### 285h-02（Ubuntu Worker）
EFI 1G / `/` 150G / `/srv` 300G（数据/模型暂存）/ VG 余 ~500G 留扩展。
24GB 内存预算: 系统 3G / AI 任务 ≤16G / 余量缓存。AI Worker 先裸机跑（systemd 服务）, **容器化第二阶段再说**。

## 4 · 配置候选（离线, 不冒充已部署）

### 4.0 预装机制（承 bot 池 seed 模式, 2026-11-09 用户定版）

机制母本: DEBIAN13 装机 U 盘(ISO 展开 + 根目录 seed 农场, 一台一 seed) + `work-agent/preseed/*.seed`。
late_command 七要素照搬: networkd 静态网络(通配网卡)/hostname+hosts/resolv/root 双公钥(id_ed25519_um870 + 主力)/PermitRootLogin prohibit-password/chrony server iburst/清 ifupdown 残留。

- **285h-02(Ubuntu)**: 等价物 = autoinstall U 盘(live-server ISO + 第二分区 CIDATA 卷放 user-data/meta-data), late-commands 移植上述七要素(★网关 .1=随身WiFi——2026-11-09 审核实测 bot-01/02 均走 .1 且 egress 通; 勿照搬 bot.seed 的 .2, 那是 MBP 当 NAT 时代的尸体、DNS 223/119、chrony 指 .11=vm-code-01 实测 NTP 在跑, 依赖链: 新机→vm-code-01(VM)→um870)
- **285h-01/03(PVE)**: 安装器交互(单机 5 分钟) + **first-boot 脚本**等价落地: apt 源改清华 proxmox/关 subscription 弹窗/root 双公钥+prohibit-password/chrony iburst
- 工具包基线(三机统一): openssh-server ca-certificates git curl jq htop tmux smartmontools lm-sensors ufw python3-venv nvme-cli(照 bot.seed pkgsel + 运维基线扩展)

### PVE 安装应答要点（01/03, 安装器交互或 answer 文件后补）
- 时区 Asia/Shanghai; root 密钥登录优先; 管理口 mgmt=.33/.35
- 装后: `apt 源改清华 proxmox`; 关 subscription 弹窗提示; `pveproxy` 仅听 LAN; VM 模板参数基线: `machine: q35 + cpu: host + bios: ovmf + vcpus ≤8 + numa off`（285H 混合核, cpu:host 透传最稳）

### 285h-02 cloud-init user-data 候选（片段, 装机时手工落地等价物）
```yaml
#cloud-config
hostname: 285h-02
users: [{name: ops, sudo: ALL=(ALL) NOPASSWD:ALL, ssh_authorized_keys: [<MBP公钥>]}]
ssh_pwauth: false
packages: [git, curl, jq, htop, tmux, smartmontools, lm-sensors, ufw, python3-venv, nvme-cli]
timezone: Asia/Shanghai
```
（单机装机交互 15 分钟亦可, cloud-init 留作未来批量模板基线——与 235H 同判: 不为单机调全自动。）

## 5 · fleet-ops 纳管（照 235H 第四节, 三机同路）

hosts 转正 → tailscale 入网（不做子网路由）→ `inventory_gen --write` → Linux 基线 `--check --diff` → 采集探针零部署接入 → 观测只读, 不开第二告警链（单写者=mini）。PVE 宿主加探针项: `pveversion` 漂移、`pvesh get /cluster/resources` 只读轮询（第二阶段）。

## 6 · 备份重估（GOAL#6 核对结论——比预期严重）

**bot-05 PBS = 空壳**（2026-11-08 audit: job/namespace/备份组全空, vzdump 第二目标同盘假冗余; 2026-11-09 本轮 ssh 复测 inactive+无管理端, 双证）。三台新机的备份**不能指望它**。

**提案**: 285h-03 首职 = 重建 PBS 服务端（PVE 容器或 VM, 数据区独立 thin 卷 200G）; 恢复演练制度化——"备份没做过恢复演练=没有备份"。与 V6.0 五层存储统一设计（W1+）衔接, 本提案作为其先行切片。**待用户批准后实施**。

## 7 · 任务矩阵（独立实施者/验证者/证据/回滚——纸面分工, 不建第二调度）

| 任务 | 实施 | 独立验证 | 证据 | 回滚 |
|---|---|---|---|---|
| 01 PVE 安装 | 用户+装机清单 | fleet 会话 lscpu/pveversion/8006 探活 | 台账转正+探针首采 | 重装（无历史数据, 清洁安装可重入） |
| 02 Ubuntu 安装 | 同上 | 同上+cloud-init 差异核对 | 同上 | 同上 |
| 03 PVE+PBS | 同上+PBS 部署准入 | **PBS 恢复演练一次成功**（从备份恢复一台 VM） | 演练记录+截图+vmid | PBS 容器删除, 数据卷回收 |
| fleet 纳管×3 | fleet 会话 | schedule_check/drift_check 零漂移 | 122 测试绿+collect 首采 | hosts 回 proposed |

## 8 · 红线（承 COMPUTE-FABRIC 与 235H 清单）

不动 um870 现役 VM/bot-01 网关/实验网默认路由; 不组 PVE 集群（三单机）; 不装第二套监控告警; 285H-02 不跑生产 DB; 清洁安装前逐台口头确认数据可清除。

---
*2026-11-09 前期落地: PVE 9.2-1 ISO（下载中/完成见通知）+ Ubuntu 26.04.1 ISO（235H 共用）+ 台账预登记×3 + 本方案。装机由用户执行, 每台上电后喊 fleet 会话走转正流程。*
