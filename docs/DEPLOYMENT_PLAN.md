# 部署计划与当前执行状态

**更新：** 2026-10-17 ｜ [已验证]=实际输出证明，[计划]=待执行/待批准

## 已部署（[已验证]）

### PVE 宿主 exec-host-01
- Proxmox VE 9.2.2，内核 7.0.2-6-pve，四存储 active（local / local-lvm / backup-staging / vm-fast）

### VM 101 vm-code-01
| 参数 | 值 | 依据 |
|---|---|---|
| 系统 | Debian 13.7 amd64（官方 cloud image，SHA512 校验一致） | SSH 输出 |
| 资源 | 6 vCPU (host) / 12GiB / 64GiB thin @ vm-fast | `qm config` |
| 网络 | virtio @ vmbr0，静态 192.168.77.11/24 | SSH 输出 |
| 注入 | cloud-init：root + ed25519 公钥 | 密钥登录成功 |
| 内核 | 6.12.111+deb13-amd64 | `uname -a` |
| 备份 | `vzdump` stop 模式 → backup-staging（362M zstd） | 备份文件存在 |
| 还原演练 | VMID 199 还原→改 IP→启动→SSH 验证通过→已销毁 | RESTORE_TEST_OK |

### VM 102 vm-browser-01
- Debian 13.7，4 vCPU / 8GiB / 48GiB thin @ vm-fast，静态 192.168.77.12/24，SSH 密钥可登录 [已验证]
- 浏览器工具（Playwright 等）：待互联网出口后安装

### 镜像资产
- `/var/lib/vz/template/iso/debian-13.2.0-amd64-netinst.iso`（784M，SHA256 与官方一致）
- `/var/lib/vz/template/debian-13-generic-amd64.qcow2`（416M，SHA512 与官方一致）

## 待执行（按序）

1. **互联网出口**（阻塞项，需你决策）：MBP NAT 共享 / 等 360 P1 WISP / 其他
2. VM 101 装基础工具：git、Node.js（22.x via nodesource 或 nvm）、qemu-guest-agent、build-essential；python3.13 已内置
3. 最小闭环测试任务（无副作用脚本 → 结构化结果）
4. VM 102 装 Playwright + 无头 Chromium（独立缓存目录）
5. Phase 5 网络隔离：vmbr1 私有沙盒桥 + PVE 防火墙规则（需批准）
6. Phase 5 收紧：PVE `PermitRootLogin prohibit-password`

## 回滚锚点

- VM 101 基线备份：`backup-staging:dump/vzdump-qemu-101-2026_10_17-15_29_40.vma.zst`
- 任何变更前先快照/备份；高危操作另列回滚命令
