# 恢复与回滚手册

**更新：** 2026-12-06（网络与追加备份复核）

## 备份现状 [已验证]

| 对象 | 位置 | 方式 |
|---|---|---|
| VM 101/102 基线 ×3 | `backup-staging:dump/`（101 初始版 / 101 工具版 / 102 基线） | vzdump stop 模式，zstd |
| 每日自动备份 | PVE 备份作业，每日 21:00，keep-last=3 | API `enabled=1` |
| 异机副本 | MBP `~/Backups/um870-dump`（rsync 追加副本，每日 09:00） | `SYNC_OK newest=...`；源端轮转不删除本地历史副本 |
| 宿主配置快照 | PVE `backup-staging/host-config/pve-etc-<date>.tar.gz` → 异机同步回 MBP `~/Backups/um870-host-config` | tar czf + rsync |
| cloud 镜像 | PVE `/var/lib/vz/template/debian-13-generic-amd64.qcow2` | 可随时重建任意 VM |

**恢复演练记录 [已验证 2026-10-17]：**
1. `qmrestore .../vzdump-qemu-101-2026_10_17-15_29_40.vma.zst 199 --storage vm-fast` ✅
2. 改名/IP/密钥 → 启动 → SSH 登录验证 ✅（RESTORE_TEST_OK）
3. `qm destroy 199 --purge` 清理 ✅

预计真实 RTO：约 3 分钟（restore 30s + boot 20s + 验证）。

> **巡检提醒机制：** `scripts/um870_monitor.sh` 检查「距上次还原演练 > 90 天」并告警 `restore-drill-overdue`。
> 标记文件 `~/.localbrain-last-restore` 存 ISO 日期；**每次演练通过后执行 `date +%F > ~/.localbrain-last-restore`** 更新。
> （2026-10-20 修复：原实现用 macOS 不支持的 `touch -d`，导致该提醒永久空转。）

## 备份链现状 [已验证]

```
PVE 备份作业 21:00 (keep-last=3)
  → PVE backup-staging/dump（与系统同盘 Kingston，仅防误删）
  → rsync 追加副本 09:00 → MBP ~/Backups/um870-dump   ← 当前唯一异机副本
  → 巡检 09:30 检查 48h 新鲜度，不足则告警
```

**已知缺口（[待核实]/[设计]）：**
- `backup-staging` 与 PVE 系统同盘（Kingston），**不防整盘故障**；当前异机副本仅 MBP 一份，同站点，非真正 3-2-1
- 第三副本去向待定：NAS vs VPS（`tasks/USER-ACTIONS.md` #7 / #10）
- 远期方案：第五台 mini 改作 Proxmox Backup Server（`docs/ROADMAP.md` P4 联动决策）
- 当前追加同步使用 `--ignore-existing`：避免覆盖历史归档，但不会修复同名损坏文件；新鲜度告警只证明近期有文件，不证明内容正确或能还原。参照 `tasks/USER-ACTIONS.md` 的哈希审计与恢复演练待办。
- 网络管理的 LAN/Tailscale 路径若共用站点网关或 WAN，不构成独立物理冗余；DNS 双解析器也不构成业务后端自动切换。按 `docs/FLEET-INCIDENT-QUICK-RUNBOOK.md` 的故障域顺序处理并记录真实断链/恢复演练。

## 常见故障回滚

### VM 变更失误
```sh
# 回到基线（先停机）
ssh um870 'qm stop 101 && qmrestore /mnt/pve/backup-staging/dump/vzdump-qemu-101-2026_10_17-15_29_40.vma.zst 101 --storage vm-fast && qm start 101'
```

### PVE 存储配置失误
`/etc/pve/storage.cfg` 当前内容已记录于 `reports/UM870_AUDIT.md`；误改后按该文件逐行还原（pmxcfs 实时生效，无需重启）。

### SSH 密钥锁死
PVE 本地控制台登录 → 编辑 `/etc/pve/priv/authorized_keys` 恢复公钥行。
VM 锁死：`qm terminal <vmid>`（串口控制台）或先 `qm set <vmid> --vga std` 走 noVNC。

### PVE 管理网中断
本地控制台：`ip -br addr` 检查 vmbr0 → `ifreload -a`；`/etc/network/interfaces` 手工恢复 192.168.77.10/24。

### 宿主重启后 VM 掉线
已根治：101/102 均设 `--onboot 1 --startup order=up`（VM101→VM102 错开 10/20s）。若再次发生，先查 `qm list` 的 `onboot` 字段。

## 变更前三步（强制）

1. `vzdump` 快照当前 VM（stop 模式）
2. 记录 `qm config <vmid>` 输出到本目录
3. 确认回滚命令已写在变更申请里

## 灾备锚点（2026-10-19）

- **运维知识库**：GitHub 私仓 `starlink-awaken/work-agent`（origin），MBP 本地为主工作副本
- **SSH 私钥灾备**：`um870:/root/recovery-key/id_ed25519_um870.bak`（600）
  - 场景：MBP 丢失/重装 → 任意机器从 PVE 拷回私钥即可恢复管理（PVE 本地控制台可进）
  - ⚠️ 当前私钥**无 passphrase**（自动化需要）。加强方案：`ssh-keygen -p -f ~/.ssh/id_ed25519_um870` 设口令 + macOS 钥匙串记住（`UseKeychain yes`），自动化不受影响——需你执行一次
- **每日结果数据**：`~/Results/localbrain/`（未异地，数据量小暂可接受）
- **bot 节点恢复口令**：`.secrets/bot-passwords.txt`（600，**不入 git**）
