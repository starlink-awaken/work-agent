# 恢复与回滚手册

**更新：** 2026-10-17

## 备份现状 [已验证]

| 对象 | 位置 | 方式 |
|---|---|---|
| VM 101 基线 | `backup-staging:dump/vzdump-qemu-101-2026_10_17-15_29_40.vma.zst`（362M） | vzdump stop 模式 |
| cloud 镜像 | PVE `/var/lib/vz/template/debian-13-generic-amd64.qcow2` | 可随时重建任意 VM |

注：backup-staging 与 PVE 系统同盘（Kingston），仅防误删，不防整盘故障；异机备份待 Phase 3+。

## 恢复演练记录 [已验证 2026-10-17]

1. `qmrestore .../vzdump-qemu-101-...vma.zst 199 --storage vm-fast` ✅
2. 改名/IP/密钥 → 启动 → SSH 登录验证 ✅（RESTORE_TEST_OK）
3. `qm destroy 199 --purge` 清理 ✅

预计真实 RTO：约 3 分钟（restore 30s + boot 20s + 验证）。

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

## 变更前三步（强制）

1. `vzdump` 快照当前 VM（stop 模式）
2. 记录 `qm config <vmid>` 输出到本目录
3. 确认回滚命令已写在变更申请里
