# PVE 从当前状态继续：只读检查 → 审批 → VM 创建

## 先做 P0，只读

在获准接入的 PVE 本机 Shell（不是 Mac 终端直接运行这些 Linux 命令）：

```bash
pveversion
pvesm status
qm list
pct list
lsblk -o NAME,SIZE,MODEL,FSTYPE,MOUNTPOINTS
findmnt /mnt/pve/backup-staging
pvs
vgs
lvs -a -o vg_name,lv_name,lv_size,segtype,data_percent,metadata_percent
ip -br addr
ip route
cat /etc/pve/storage.cfg
```

预期：`local`、`local-lvm`、`backup-staging`、`vm-fast` 都 active。`pve/data` 256GiB、`backup-staging` 400GiB、`vm-fast` 约 1.83TiB；详细数值见 `docs/01-VERIFIED-STATE.md`，以当前输出优先。

验证 `backup-staging` 的 `is_mountpoint` 实际启用：查看 `storage.cfg`；异常先报告，不立刻修改。`qm list` 若存在用户未提过的 VM，视为现场事实，不能擅自覆盖或删除。

## ISO 准备：离线优先

若外部出口尚未完成，可从获准的 MBP 下载**官方 Debian 13 amd64 DVD-1**，验证 SHA256，再通过 PVE `local → ISO Images → Upload` 上传。需先报告文件大小和传输路径，避免从单位业务网络私自下载再跨网复制（此类传输须经许可）。Linux netinst 可能依赖网络仓库，因此优先 DVD-1 供离线安装。

## VM 设计建议（仅待审批草案）

| 参数 | `vm-code-01` | `vm-browser-01` |
|---|---|---|
| VMID | 101（若空闲） | 102（若空闲） |
| vCPU | 6 | 4 |
| RAM | 12GiB | 8GiB |
| OS | Debian 13 amd64 无桌面 | Debian 13 amd64 无桌面 |
| 系统盘 | 64GiB | 48GiB |
| 额外工作盘 | 视真实任务再申请 | 视真实任务再申请 |
| 存储 | `vm-fast` | `vm-fast` |
| 工具 | Git / Node.js / Python / 按需 Docker | Playwright / 专用无头浏览器 |
| 身份 | 单独受限账户 | 单独受限账户、独立账号/下载缓存 |

BIOS、机型、VirtIO SCSI、QEMU Guest Agent、Discard 等按实机 GUI 和 Debian 验收。不要为了追求性能自动启用 GPU 直通。

## VM 网络优先级

**目标架构：** 管理网 `vmbr0` 和沙盒私有网分开；允许访问的任务队列/模型网关/产物代理通过受控出口白名单提供。

**离线安装临时例外：** 若只有 `vmbr0` 可用，只有经批准的、尚未接入不可信输入的 Debian 基础安装 VM 可暂时使用；随后先隔离并验证拒绝规则，再运行 Agent 代码和访问网页。不能因为 VM 能上网就认定沙盒网络安全。

## 变更之前先报审批

写明目标 VMID、存储、ISO、网络、VM 磁盘容量、启动与恢复条件、访问凭证存放方式。用户逐项批准后再创建。不能从文档复制“建议参数”直接执行创建。

## 创建之后的验收

1. `qm list` 可见所建 VM；系统启动与重启可用。
2. Debian 版本/架构正确，磁盘是其专有虚拟磁盘而非裸 SSD。
3. Guest Agent、SSH、时间、日志、磁盘 Trim 实测。
4. 没有宿主 root 密钥、整个 NAS 挂载、其他业务网络访问路径。
5. 运行一个无副作用任务，返回结构化结果与执行时间。
6. 备份并在隔离环境实际恢复，记录成功/失败。
