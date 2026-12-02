# UM870 / VM SSH 访问说明

**历史配置记录：** 2026-10-17 ｜ 当时密钥认证已验证可用

> **当前状态校正（2026-11-07）：** 本机仍有 `um870` SSH 配置段和 `~/.ssh/id_ed25519_um870` 私钥文件（权限 `0600`），但本次 `ssh um870` 在建立连接前因 UID 501 没有 passwd 用户项而退出（255）。本次没有到达远端认证阶段，不能据此确认当前密钥认证、PVE/VM 登录或防火墙状态。表中入口、指纹和历史状态仅供定位；重新使用前先在身份映射正常的 MBP 会话核实，再按授权范围连接。本文不是当前远端访问授权。

## 连接入口

| 目标 | 命令 | 认证 |
|---|---|---|
| PVE 宿主 exec-host-01 | `ssh um870`（别名）或 `ssh -i ~/.ssh/id_ed25519_um870 root@192.168.77.10` | ed25519 密钥 |
| vm-code-01 | `ssh -i ~/.ssh/id_ed25519_um870 root@192.168.77.11` | 同一密钥（cloud-init 注入） |
| vm-browser-01 | `ssh -i ~/.ssh/id_ed25519_um870 root@192.168.77.12` | 同一密钥 |

PVE Web UI：`https://192.168.77.10:8006`（root，走密码/既有凭证，未变更）

## 密钥

- 私钥：`~/.ssh/id_ed25519_um870`（仅存 MBP，勿提交仓库）
- 公钥指纹：`SHA256:xJJvohciNgadBRqo1akA0zewqPnH5h+6yUGg0Lu2UI0`
- 公钥部署位置：
  - PVE：`/etc/pve/priv/authorized_keys`（root@.ssh 为其符号链接）
  - VM 101/102：cloud-init `sshkeys`（`/root/.ssh/authorized_keys`）

## SSH config（已写入 ~/.ssh/config）

```
Host um870
    HostName 192.168.77.10
    User root
    IdentityFile ~/.ssh/id_ed25519_um870
    StrictHostKeyChecking accept-new
```

## 历史状态更新 [2026-10-19]

- PVE `PermitRootLogin` **已收紧为 `prohibit-password`** [已验证]：密码 SSH 被拒（PASSWORD_DENIED_CONFIRMED），密钥登录正常（KEY_STILL_OK）
- 配置备份：PVE `/etc/ssh/sshd_config.bak-20261019`
- 密码通道已关闭；紧急恢复 = PVE 本地控制台
- PVE 防火墙已启用：`policy_in: DROP`，仅放行 192.168.77.0/24 → 22/8006/3128/icmp；新连接验证 SSH+WebUI(200) 通过；应急 `pve-firewall stop`
- PVE 9.2 单节点：`pvesh create /access/tokens` 不可用；API Token 走 Web UI「Datacenter → Permissions → API Tokens」手动创建
## 应急通道

密钥失效时：PVE 本地控制台（UM870 接显示器/键盘）登录 root 修复 `authorized_keys`。
