# UM870 首轮盘点报告 (P0 Read-Only Audit)

**日期：** 2026-10-16 00:10 CST
**执行者：** Infrastructure Agent (MBP 本机)
**目标：** exec-host-01 (Proxmox VE 9.2)
**连接方式：** SSH root@192.168.77.10 (密码认证)

---

## 一、已验证事实

### 1. 系统信息

| 项目 | 状态 | 值 |
|---|---|---|
| PVE 版本 | [已验证] | pve-manager/9.2.2/b9984c6d90a4bd80 |
| 内核 | [已验证] | 7.0.2-6-pve (x86_64) |
| CPU | [已验证] | AMD Ryzen 7 8745H (8C16T) |
| 内存 | [已验证] | 29GiB (30573784 KiB)，可用 27GiB |
| 主机名 | [已验证] | exec-host-01 |
| 运行时间 | [已验证] | 38 分钟，负载 0.06 |
| 磁盘根分区 | [已验证] | 94G 总，4.0G 已用 (5%) |

### 2. 存储状态

| 存储 ID | 类型 | 状态 | 总容量 | 已用 | 可用 | 使用率 | 物理盘 |
|---|---|---|---|---|---|---|---|
| `local` | dir | active | 98.5GiB | 4.0GiB | 89.3GiB | 4.22% | Kingston 1TB |
| `local-lvm` | lvmthin | active | 256GiB | 0 | 256GiB | 0.00% | Kingston 1TB |
| `backup-staging` | dir (ext4) | active | 392GiB | 2MiB | 372GiB | 0.00% | Kingston 1TB |
| `vm-fast` | lvmthin | active | 1.83TiB | 0 | 1.83TiB | 0.00% | Lexar 2TB |

**磁盘布局：**

- `/dev/nvme0n1` (Kingston 953.9G):
  - `nvme0n1p1`: 1007K (BIOS boot)
  - `nvme0n1p2`: 1G (vfat, `/boot/efi`)
  - `nvme0n1p3`: 952G (LVM2_member)
    - `pve-swap`: 8G
    - `pve-root`: 96G (ext4, `/`)
    - `pve-data`: 256G (thin pool, `local-lvm`, Data% 0.00, Meta% 1.67)
    - `pve-backup-staging`: 400G (ext4, `/mnt/pve/backup-staging`)

- `/dev/nvme1n1` (Lexar 1.9T):
  - `vm-fast-vm-fast`: 1.8T (thin pool, `vm-fast`, Data% 0.00, Meta% 0.15)

**状态：** 与交接文档完全一致。所有四项存储 active，无异常。

### 3. 虚拟机/容器

| 检查项 | 结果 |
|---|---|
| `qm list` (虚拟机) | **空** — 无现有 VM |
| `pct list` (容器) | **空** — 无现有 CT |

**结论：** 存储 Data%=0 与无 VM 一致。VMID 101, 102 可用。

### 4. 网络

| 项目 | 状态 | 值 |
|---|---|---|
| 管理 IP | [已验证] | 192.168.77.10/24 (vmbr0) |
| MAC | [已验证] | fe80::3a05:25ff:fe39:48ea |
| 默认路由 | [已验证] | `default via 192.168.77.1 dev vmbr0` |
| 网关在线 | [待核实] | 计划网关，尚未确认实际在线 |
| 连通性 | [已验证] | MBP → PVE ping 3 包 0% 丢包 (RTT 0.88ms) |
| nic0 | [已验证] | UP |

### 5. SSH 安全状态

| 项目 | 状态 | 值 |
|---|---|---|
| PermitRootLogin | [已验证] | yes |
| authorized_keys | [已验证] | 3 个密钥 (含 `xiamingxing725@gmail.com`) |
| 密钥位置 | [已验证] | `/root/.ssh/authorized_keys` → `/etc/pve/priv/authorized_keys` |
| 现有密钥 | [已验证] | 1x RSA + 1x ed25519 (xiamingxing725) + 1 未知 |
| API Token | [已验证] | 无现有 token 文件 |

### 6. 系统资源

| 项目 | 状态 |
|---|---|
| 根目录使用 | 5% (4.0GiB / 94G) — 健康 |
| 内存使用 | 2.0GiB / 29GiB (7%) — 健康 |
| Swap | 8.0GiB 全部可用 |
| 前台进程 | pve-firewall, pvestatd, pmxcfs, rrdcached, pvefw-logger, pve-ha-lrm |

---

## 二、关键发现

| 编号 | 发现 | 严重度 | 说明 |
|---|---|---|---|
| F1 | **无 ISO 文件** | 高 | `/var/lib/pve-local/iso/` 为空，创建 VM 前需下载 Debian 13 ISO |
| F2 | 已有 3 个 SSH 密钥 | 低 | 包含 `xiamingxing725@gmail.com` (你的密钥)，说明之前已配置过密钥认证 |
| F3 | `PermitRootLogin yes` | 中 | 安全加固需改为 `prohibit-password` 或限制 |
| F4 | 无 PVE API Token | 低 | 需创建受限 API Token 用于自动化管理 |
| F5 | 无 VM/CT | 信息 | 符合预期，可开始创建 |
| F6 | 网关 192.168.77.1 未确认在线 | 低 | PVE 无外网出口，符合隔离预期 |

---

## 三、待核实事项

1. **ISO 列表** — 需确认 `/var/lib/pve-local/iso/` 中是否有 Debian 13 amd64 DVD-1 → **已确认：无**
2. **SSH 当前配置** — 需查看 `sshd_config` 和 `authorized_keys` → **已确认：3 个密钥**
3. **系统运行时间** — 需 `uptime` 确认 → **已确认：38 分钟**
4. **单位网络许可** — 个人实验网与单位办公网隔离是否获正式批准 → **待确认**

---

## 四、第二阶段计划

### 目标：建立安全 SSH 运维方式

**计划操作：**

1. 在 MBP 生成专用 SSH 密钥对（ed25519，文件名 `~/.ssh/id_ed25519_um870`）
2. 将公钥添加到 PVE 的 `/etc/pve/priv/authorized_keys`
3. 验证密钥认证登录成功
4. 配置 `~/.ssh/config` 别名 `um870`
5. 创建受限的 PVE API Token（仅 VM 管理权限）
6. 验证新连接方式后，考虑收紧 `PermitRootLogin`（需用户批准）

**风险等级：** R2（变更类）
**回滚：** 保留密码登录和现有密钥，不修改 `sshd_config` 直到新方式验证通过

**等待你确认后执行。**

---

## 五、下一步

1. 确认是否执行第二阶段（SSH 密钥认证建立）
2. 确认是否开始 ISO 下载与 `vm-code-01` 部署准备


---

## 六、2026-10-17 追加盘点（第二轮）

| 项目 | 状态 | 值 |
|---|---|---|
| VM 101 vm-code-01 | [已验证] | Debian 13.7 / 6C12G / 64G thin / 192.168.77.11 / SSH 密钥可登录 |
| VM 102 vm-browser-01 | [已验证] | Debian 13.7 / 4C8G / 48G thin / 192.168.77.12 / SSH 密钥可登录 |
| VM 101 备份 | [已验证] | backup-staging vzdump stop 模式 362M zstd |
| 还原演练 | [已验证] | VMID 199 还原→启动→SSH→销毁，通过 |
| ISO 镜像 | [已验证] | netinst 784M（SHA256 一致）+ cloud image 416M（SHA512 一致）已入 local 模板目录 |
| VM 出口 | [待核实] | 网关 77.1 不存在，VM/PVE 均无互联网；NTP 未同步 |
| VM 内置工具 | [已验证] | python3 3.13.5 已含；git/Node 需出口后安装 |
