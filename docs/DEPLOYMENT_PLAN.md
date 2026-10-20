# 部署计划与当前执行状态

**更新：** 2026-10-20 ｜ [已验证]=实际输出证明，[计划]=待执行/待批准

## 已部署（[已验证]）

### PVE 宿主 exec-host-01
- Proxmox VE 9.2.2，内核 7.0.2-6-pve，四存储 active（local / local-lvm / backup-staging / vm-fast）
- PVE 防火墙已启用（`policy_in: DROP`，白名单 77.0/24 → 22/8006/3128/icmp）；`PermitRootLogin prohibit-password`
- API Token `agent@pve!localbrain`（privsep，PVEVMAdmin），secret 在 `.secrets/pve-token`(600)
- `vmbr1 10.77.0.1/24` 沙盒网已预建（**VM 尚未迁移**）

### VM 101 vm-code-01
| 参数 | 值 | 依据 |
|---|---|---|
| 系统 | Debian 13.7 amd64（官方 cloud image，SHA512 校验一致） | SSH 输出 |
| 资源 | 6 vCPU (host) / 12GiB / 64GiB thin @ vm-fast | `qm config` |
| 网络 | virtio @ vmbr0，静态 192.168.77.11/24 | SSH 输出 |
| 注入 | cloud-init：root + ed25519 公钥 | 密钥登录成功 |
| 内核 | 6.12.111+deb13-amd64 | `uname -a` |
| 工具 | git 2.47.3 / Node v22.20.0 + npm 10.9.3 / qemu-guest-agent / python3.13 | AGENT101_OK |
| worker | `worker.service` v0.2.1（lb-task/0.1：命令白名单 + token + prlimit 沙盒 + jsonl 账本） | 协议闭环 |
| 备份 | `vzdump` stop 模式 → backup-staging（362M zstd） | 备份文件存在 |
| 还原演练 | VMID 199 还原→改 IP→启动→SSH 验证通过→已销毁 | RESTORE_TEST_OK |

### VM 102 vm-browser-01
- Debian 13.7，4 vCPU / 8GiB / 48GiB thin @ vm-fast，静态 192.168.77.12/24，SSH 密钥可登录 [已验证]
- 浏览器工具（Playwright + Chromium，browser 专用用户 + cgroup MemoryMax=6G）：**已安装并跑通真实采集**（quotes.toscrape.com 结构化抓取 10 条/1s，JSON 落盘）[已验证]
- browser-worker：node 白名单 + WORKER_HOME/NODE_PATH，经协议执行成功 [已验证]

### Bot 池（3/5 已上线）
| 节点 | 型号 | 规格 | 地址 |
|---|---|---|---|
| bot-01 | 2011 Mac mini i5-2415M | 4C / 15GiB / 207G | 192.168.77.21 |
| bot-02 | 2011 Mac mini i5-2520M | 4C / 16GB / 207G | 192.168.77.22 |
| bot-03 | 2011 Mac mini i5-2520M | 4C / 16GB / 312G | 192.168.77.23 |

均为 Debian 13 + 仅密钥 SSH（prohibit-password）+ NTP 同步。bot-04(77.24) / bot-05(77.25) 待装。

### 镜像资产
- `/var/lib/vz/template/iso/debian-13.2.0-amd64-netinst.iso`（784M，SHA256 与官方一致）
- `/var/lib/vz/template/debian-13-generic-amd64.qcow2`（416M，SHA512 与官方一致）

### 运维基座
- PVE 备份作业：每日 21:00，keep-last=3，双 VM
- 异机备份：rsync → MBP `~/Backups/um870-dump`，LaunchAgent 每日 09:00（真闭环已验证）
- 巡检：`scripts/um870_monitor.sh`，LaunchAgent 每日 09:30（存储水位/VM 存活/备份新鲜度/双 worker/bot 存活/演练 90 天）
- 每日真实闭环：`scripts/daily_jobs.sh`，LaunchAgent 每日 08:00（101 python + 102 node 双机调度）

## 待执行（按序）

1. **互联网出口收口**（需你决策 + 360 P1 到货）：按 `docs/WISP-CUTOVER.md` 切 WISP 独立出口，并撤除 MBP 临时 NAT（现为 `pf nat on en10` + `forwarding=1`，**重启即失效**，属临时授权）
2. **vmbr1 迁移 runbook**（阻塞项）：沙盒网已预建但 VM 未迁移；**跑第一个不可信负载前必须完成**并验收隔离
3. **PVE 2FA（TOTP）**：入口已交用户，见 `tasks/USER-ACTIONS.md` #4
4. **bot-04 / bot-05 装机**（77.24 / 77.25）：U 盘 v2.1 Autoinstall，步骤见 `tasks/BOT-04-05-INSTALL-STEPS.md`
5. **第三副本去向**：NAS vs VPS，待实物盘点后决策（`tasks/USER-ACTIONS.md` #7 / #10）

## 回滚锚点

- VM 101 基线备份：`backup-staging:dump/vzdump-qemu-101-2026_10_17-15_29_40.vma.zst`
- 现有三份基线（101 初始版 / 101 工具版 / 102 基线）+ 每日 21:00 自动备份 keep-last=3
- 宿主配置快照：PVE `backup-staging/host-config/pve-etc-<date>.tar.gz`（异机同步回 MBP）
- 任何变更前先快照/备份；高危操作另列回滚命令
