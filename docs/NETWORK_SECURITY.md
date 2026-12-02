# 网络隔离方案（设计 + 已实施部分）

**原始方案更新时间：** 2026-10-20 · **状态说明更新：** 2026-11-07

> **状态校正（2026-11-07）：以下拓扑、NAT 和防火墙段落是历史设计与当时实测，不是当前运行读数。** `tasks/PROGRESS.md` 记载 2026-10-23 CPE 切换时 VM 默认路由及出网 HTTP 200；后续又记录 CPE 下行故障、MBP 转发关闭及 NAT 已失效。本次 MBP 本机只读读到 IPv4 转发为 0、默认路由接口 `en11`、到 UM870 的本机路由接口 `en10`；PF 状态因权限不可读，SSH 因本机 UID 映射错误未能建立单位侧会话。故单位侧当前网关、转发、防火墙和出口均未核，本文中的 `[已验证]` 仅指其历史测量时点。**不要按本文历史命令或清单重复切换、改防火墙或启用 NAT。**

## 历史网络事实（2026-10-20 测量）

```
[腾达 TEG2208D 交换机]
 ├─ MBP 实验网口 192.168.77.2/24（有互联网，经另一网卡走办公网/代理）
 ├─ PVE vmbr0     192.168.77.10/24（宿主本身无网关；VM 经 MBP 临时 NAT 出网）
 ├─ vm-code-01    192.168.77.11/24（gw=77.2）
 ├─ vm-browser-01 192.168.77.12/24（gw=77.2）
 ├─ bot-01/02/03  192.168.77.21 / .22 / .23
 └─ (计划网关 192.168.77.1 —— 尚不存在，待 360 P1 WISP 到货)
```

安全要点：MBP 的互联网来自办公网侧。**在单位未明确批准前，不得把 MBP 做成实验网→办公网的 NAT 网关**（等价建立跨域通路，属交接文档红线）。
> 历史例外（单独批准于 2026-10-19 17:15）：当时临时开启 MBP `pf nat on en10` + `net.inet.ip.forwarding=1`，仅用于给 VM 提供出网；**重启即失效**，长期方案拟为独立出口（`docs/WISP-CUTOVER.md`）。施工总账记录 2026-10-23 转用 CPE，后续记录 MBP 转发关闭；当前规则状态未核。

## 目标架构（Phase 5，[计划]，实施需批准）

```
vmbr0 (管理网) ── 管理流量/可信基础镜像分发
vmbr1 (沙盒网, 无物理口) ── vm-code-01 / vm-browser-01 未来迁移至此
    └─ 出口仅经「审查代理 VM/容器」白名单放行（NAT ≠ 隔离）
```

> **历史进度（截至 2026-10-20 记录）：** `vmbr1 10.77.0.1/24` 已预建（`bridge-ports none`、ip_forward=1、MASQUERADE 规则已配置但无流量经过），当时两台 VM 仍在 vmbr0。当前状态未核。
> **迁移步骤已编写：** `docs/VMBR1-MIGRATION-RUNBOOK.md`（含 3 个阻断项、12 项影响面、分阶段回滚、12 条验收）。
> ⚠️ 原迁移方案的历史阻断项：当时 MBP 没有到 10.77.0.0/24 的路由，`route -n get 10.77.0.11` 指向 **192.168.17.254（单位办公网网关）**。该读数不是当前路由；任何迁移前必须重新核对路径，避免实验室网段流量进入办公网（触碰跨域路由红线）。

## PVE 防火墙规则（历史验证记录；当前规则未核）

**集群层 `cluster.fw`：** `OPTIONS enable` + `policy_in: DROP` + 白名单 `IN ACCEPT`（77.0/24 → 22 / 8006 / 3128 / icmp）。
**管理面封禁：** ipset `sandboxvms` 对 VM → PVE 22/8006/3128 一律 DROP。验证 `VM→8006 = 000`（封禁），`MBP→8006 = 200`（正常）。
**VM 级：** 101/102 各自 `.fw` 放行 22 / icmp（102 另放行 8080），并 `qm set net0 firewall=1`。

### 沙盒网段设计门槛（[设计]，迁移后生效）
- `vmbr0` 不得作未知代码默认网；隔离私有 vSwitch/bridge 不接物理口；**NAT ≠ 内网隔离**
- 拒绝访问 PVE 管理 / NAS / HA / 单位业务段 / 其他 worker / 云元数据地址
- 隔离与连通性验收前，只允许可信 Debian 安装与只读验证，**不运行不可信代码**

## 最低安全措施（历史实施记录；当前实例未核）

- 全部 SSH 仅密钥认证（VM 由 cloud-init 强制；PVE `PermitRootLogin prohibit-password`，密码 SSH 已验证被拒）
- PVE 防火墙启用（`policy_in: DROP`）+ VM 级 `firewall=1` 各自放行
- VM 使用独立 MAC/IP 规划（77.11/77.12），未桥接任何业务网
- 还原测试 VM（199）验证后立即销毁
- API Token 权限最小化：privsep，用户 `agent@pve`（无密码），角色 PVEVMAdmin
- bot-01/02/03 仅密钥 SSH（prohibit-password），NTP 同步

## 已批准并已实施（历史清单，勿再重复执行）

| 变更 | 影响 | 回滚 |
|---|---|---|
| ~~新建 vmbr1~~ ✅ 已建 | PVE `/etc/network/interfaces` + reload | 删除 vmbr1 配置段 reload |
| ~~VM 网卡迁移至 vmbr1~~ ⏳ **未执行** | VM 需改 ipconfig/静态地址 | 网卡改回 vmbr0 |
| ~~PVE 防火墙启用~~ ✅ 已启用 | 曾可能误封管理口 | `pve-firewall stop` |
| ~~PermitRootLogin prohibit-password~~ ✅ 已收紧 | sshd reload；密钥失效即锁死，须先验证本地控制台可用 | 改回 yes + reload（备份 `sshd_config.bak-20261019`） |
| ~~VM 管理面封禁（ipset + .fw）~~ ✅ 已实施 | VM→PVE 22/8006/3128 不可达 | `qm set net0 firewall=0` / 移除 ipset 条目 |
| **MBP 临时 NAT** | 2026-10-19 曾经开启；施工总账记载 2026-10-23 后转用 CPE、MBP 转发关闭且 NAT 已失效；当前 PF 规则不可读，状态未核。不得照抄右栏命令 | 历史回滚示例，**不是当前建议或授权**：`sudo sysctl -w net.inet.ip.forwarding=0; sudo pfctl -F nat -d` |

## 仍待批准

| 变更 | 影响 | 回滚 |
|---|---|---|
| vmbr1 迁移（含 VM 网卡与地址改段） | 管理网短暂抖动；需重验防火墙与 NTP | 网卡改回 vmbr0 + 还原 ipconfig |
| 撤除 MBP NAT 并切 360 P1 独立出口 | 短暂断网 | 见 `docs/WISP-CUTOVER.md` §5 |
