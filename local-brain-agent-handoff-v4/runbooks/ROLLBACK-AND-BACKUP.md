# 回滚与备份最小要求

## 宿主

PVE 已完成系统安装，Kingston 上：`pve/root` 96GiB、`pve/data` 256GiB、`pve/backup-staging` 400GiB；Lexar 上 `vm-fast` thin-pool 1.83TiB。**不要反向执行已完成的安装命令**。所有存储变更要在全新现状审计后进行。

## VM

VM 配置/磁盘备份到 `backup-staging` 只是一份本地副本：它与 PVE 根卷位于同一物理 Kingston SSD；如果 Kingston 失效，备份卷同样可能失效。真正重要的 VM 备份需要物理独立、经批准的存储目标；备份恢复计划包括环境变量/密钥如何独立恢复，而不是把秘密混入公共归档。

## 创建/软件变更

- 先验证最近可恢复点，记录当前 VM 配置和版本。
- 新 VM 可先生成模板或单独版本，再应用业务环境。
- 包更新、网络与权限变更需有恢复管理通道，避免仅远程 SSH 被断开。
- 出现磁盘、网络、权限等异常，停止连锁执行并报告；不要自行运行 `rm -rf` 清理或卸载系统软件包。

## 灾难恢复演练

每阶段至少做一个真实的“创建测试 VM → 备份 → 还原为不同 VMID/名称 → 启动验证 → 删除测试对象（需另授权）”闭环。不要在生产 VM 上验证还原。

## PVE 备份存储检查

```bash
pvesm status
findmnt /mnt/pve/backup-staging
cat /etc/pve/storage.cfg
```

`backup-staging` 需要 `is_mountpoint` 启用，避免实际备份卷掉线时写到宿主根目录。如果检查发现缺失，先提出具体修复变更申请，不自行改。
