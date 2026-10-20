# 网络隔离方案（设计 + 已实施部分）

**更新：** 2026-10-20

## 当前网络事实 [已验证]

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
> 例外（已单独批准，2026-10-19 17:15）：现网临时开着 MBP `pf nat on en10` + `net.inet.ip.forwarding=1`，仅用于给 VM 提供出网；**重启即失效**，属临时授权，长期方案为 360 P1 WISP 独立出口（`docs/WISP-CUTOVER.md`）。

## 目标架构（Phase 5，[计划]，实施需批准）

```
vmbr0 (管理网) ── 管理流量/可信基础镜像分发
vmbr1 (沙盒网, 无物理口) ── vm-code-01 / vm-browser-01 未来迁移至此
    └─ 出口仅经「审查代理 VM/容器」白名单放行（NAT ≠ 隔离）
```

> **进度：** `vmbr1 10.77.0.1/24` 已预建（`bridge-ports none`、ip_forward=1、MASQUERADE 规则已配置但无流量经过），**但两台 VM 仍在 vmbr0，尚未迁移**。
> **迁移步骤已编写：** `docs/VMBR1-MIGRATION-RUNBOOK.md`（含 3 个阻断项、12 项影响面、分阶段回滚、12 条验收）。
> ⚠️ 其中最关键的一条：MBP 当前**没有**到 10.77.0.0/24 的路由，`route -n get 10.77.0.11` 指向 **192.168.17.254（单位办公网网关）** —— 迁移前必须先加静态路由，否则实验室网段流量会被丢向办公网（触碰跨域路由红线）。

## 防火墙规则（PVE Firewall）[已验证]

**集群层 `cluster.fw`：** `OPTIONS enable` + `policy_in: DROP` + 白名单 `IN ACCEPT`（77.0/24 → 22 / 8006 / 3128 / icmp）。
**管理面封禁：** ipset `sandboxvms` 对 VM → PVE 22/8006/3128 一律 DROP。验证 `VM→8006 = 000`（封禁），`MBP→8006 = 200`（正常）。
**VM 级：** 101/102 各自 `.fw` 放行 22 / icmp（102 另放行 8080），并 `qm set net0 firewall=1`。

### 沙盒网段设计门槛（[设计]，迁移后生效）
- `vmbr0` 不得作未知代码默认网；隔离私有 vSwitch/bridge 不接物理口；**NAT ≠ 内网隔离**
- 拒绝访问 PVE 管理 / NAS / HA / 单位业务段 / 其他 worker / 云元数据地址
- 隔离与连通性验收前，只允许可信 Debian 安装与只读验证，**不运行不可信代码**

## 已实施的最低安全措施 [已验证]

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
| **MBP 临时 NAT** ⚠️ **已开启待撤除** | 实验网获得出网能力 | `sudo sysctl -w net.inet.ip.forwarding=0; sudo pfctl -F nat -d`（WISP 切换后执行） |

## 仍待批准

| 变更 | 影响 | 回滚 |
|---|---|---|
| vmbr1 迁移（含 VM 网卡与地址改段） | 管理网短暂抖动；需重验防火墙与 NTP | 网卡改回 vmbr0 + 还原 ipconfig |
| 撤除 MBP NAT 并切 360 P1 独立出口 | 短暂断网 | 见 `docs/WISP-CUTOVER.md` §5 |
