# vmbr1 沙盒网迁移 Runbook

**状态：** ⏸ **待批准执行**（本文只是步骤设计，尚未执行任何变更）
**基线实况：** 2026-10-20 20:40 取自 `exec-host-01` 只读盘点 + MBP 实测
**依据：** `docs/NETWORK_SECURITY.md` 目标架构 ｜ `docs/ROADMAP.md` 单位实验网下一 milestone
**风险等级：** R3（改管理网桥 / 改访问控制）—— 按 `docs/06-SECURITY-APPROVAL.md` 属**必须逐项批准**

---

## 0. 为什么要做

`vmbr0` 是管理网兼业务网，两台执行 VM（跑 python / Playwright 的 worker）直接挂在上面，**不可信代码可以直达 PVE 管理面**。此前靠「ipset 封禁 + VM 级 .fw」事后补救，`docs/03-NETWORK-TOPOLOGY.md` 的设计门槛要求「未知代码不得默认网在 vmbr0」。`vmbr1 10.77.0.0/24` 已预建但**无任何 VM 在其上** —— 这是当前安全模型最大的缺口。

---

## 1. 当前实况（迁移前的事实基线）

### 1.1 PVE 网络

```
/etc/network/interfaces
  vmbr0  192.168.77.10/24  gateway 192.168.77.1  bridge-ports nic0
  vmbr1  10.77.0.1/24      bridge-ports none       ← 无物理口
         post-up echo 1 > /proc/sys/net/ipv4/ip_forward
         post-up iptables -t nat -A POSTROUTING -s 10.77.0.0/24 -o vmbr0 -j MASQUERADE
```

- `ip_forward = 1`（已生效）
- MASQUERADE 规则**已配置**（此前文档写的「未启用/就绪」措辞不准确，实为「已配置但无流量经过」）
- 路由：`default via 192.168.77.1 dev vmbr0`；`10.77.0.0/24 dev vmbr1`

### 1.2 VM 现状

| VM | net0 | ipconfig0 | firewall |
|---|---|---|---|
| 101 vm-code-01 | `virtio=BC:24:11:F7:0A:05,bridge=vmbr0,firewall=1` | `ip=192.168.77.11/24,gw=192.168.77.2` | 101.fw |
| 102 vm-browser-01 | `virtio=BC:24:11:F0:3C:4E,bridge=vmbr0,firewall=1` | `ip=192.168.77.12/24,gw=192.168.77.2` | 102.fw |

### 1.3 防火墙（`/etc/pve/fireware/` 实际内容）

```ini
# cluster.fw
[OPTIONS] enable:1  policy_in: DROP  policy_out: ACCEPT
[IPSET sandboxvms]
192.168.77.11
192.168.77.12
[RULES]
IN DROP -source +sandboxvms -p tcp -dport 22
IN DROP -source +sandboxvms -p tcp -dport 8006
IN DROP -source +sandboxvms -p tcp -dport 3128
IN ACCEPT -source 192.168.77.0/24 -p tcp -dport 22
IN ACCEPT -source 192.168.77.0/24 -p tcp -dport 8006
IN ACCEPT -source 192.168.77.0/24 -p tcp -dport 3128
IN ACCEPT -source 192.168.77.0/24 -p icmp

# 101.fw / 102.fw
IN ACCEPT -source 192.168.77.0/24 -p tcp -dport 22
IN ACCEPT -source 192.168.77.0/24 -p tcp -dport 8080
IN ACCEPT -source 192.168.77.0/24 -p icmp
IN ACCEPT -source 192.168.77.0/24 -p udp -dport 123
```

PVE 侧 ipset 实体名是 `PVEFW-0-sandboxvms-v4`（PVE 内部命名，查 `sandboxvms` 会报不存在，别被误导）。

### 1.4 已验证的封禁现状

| 方向 | 实测 | 结论 |
|---|---|---|
| VM 101 → PVE:8006 | `000` | ✅ 封禁生效 |
| VM 102 → PVE:8006 | `000` | ✅ 封禁生效 |
| MBP → PVE:8006 | `200` | ✅ 正常 |

---

## 2. ⚠️ 三个阻断项（不先解决，迁移必然出事）

### 阻断项 A：ipset 里的 IP 是写死的 —— 迁移后沙盒 VM 会重新摸到 PVE 管理面

`cluster.fw` 的 `[IPSET sandboxvms]` 写死 `192.168.77.11 / .12`。VM 迁到 vmbr1 后 IP 变成 `10.77.0.x`，**ipset 不再匹配 → 三条 `IN DROP -source +sandboxvms` 全部失效** → 沙盒 VM 可以直连 PVE 的 22/8006/3128。

> **这是本迁移最大的安全风险。** 必须**在**改 VM 网卡**之前**把 ipset 条目换成新 IP。

### 阻断项 B：VM 级 .fw 只放行 `192.168.77.0/24` —— 迁移后 SSH 会被自己的防火墙挡掉

101.fw / 102.fw 的放行源是 `192.168.77.0/24`。VM 迁到 `10.77.0.x` 后，源地址不再落在该网段 → **从 MBP 的 SSH 和 worker :8080 全部被 DROP**（`policy_in: DROP`）。
必须同步在两个 .fw 里补 `10.77.0.0/24` 的放行。

### 阻断项 C：MBP 没有到 vmbr1 的路由 —— 流量会走**单位办公网网关**

实测：`route -n get 10.77.0.11` → `gateway: 192.168.17.254`（**办公网**，不是 PVE）。

后果有两层：
1. **功能上**：`daily_jobs.sh` / `um870_monitor.sh` 从 MBP 访问 worker :8080 会失败；
2. **合规上**：实验室网段的流量被丢向单位办公网网关 —— 触碰 `docs/NETWORK_SECURITY.md` 与交接包红线「个人实验网与单位业务网禁止未获许可的跨网路由」。

必须先在 MBP 加静态路由指向 PVE（`192.168.77.10`），并**在 PVE 上补对向 SNAT**：
```
iptables -t nat -A POSTROUTING -s 192.168.77.0/24 -o vmbr1 -j MASQUERADE
```
现有的 `MASQUERADE` 只覆盖 `-s 10.77.0.0/24 -o vmbr0`（沙盒出向），**MBP→沙盒的回程没有被 SNAT**，VM 会把响应直接发给 `192.168.77.2` 而被丢弃。

---

## 3. 影响面清单（迁移会断/会变的每一处）

| # | 受影响项 | 现状 | 迁移后必须改成 | 类型 |
|---|---|---|---|---|
| 1 | `cluster.fw` ipset | 77.11 / 77.12 | 10.77.0.11 / 10.77.0.12 | **安全阻断** |
| 2 | `101.fw` / `102.fw` 放行源 | 192.168.77.0/24 | + `10.77.0.0/24` | **功能阻断** |
| 3 | MBP 路由表 | 无 10.77.0.0/24 | `route add -net 10.77.0.0/24 192.168.77.10` | **功能+合规阻断** |
| 4 | PVE nat POSTROUTING | 仅 `-s 10.77.0.0/24 -o vmbr0` | + `-s 192.168.77.0/24 -o vmbr1` | **功能阻断** |
| 5 | `scripts/daily_jobs.sh:23-24` | `W101/W102 = 192.168.77.1x:8080` | `10.77.0.11 / 10.77.0.12` | **功能阻断** |
| 6 | `scripts/um870_monitor.sh` WORKERS | 同上 | 同上 | **功能阻断** |
| 7 | **PVE 宿主 NTP** | `server 192.168.77.11 iburst prefer` | VM101 离开 LAN → **PVE 可能失 NTP**（`2.debian.pool.ntp.org` 需外网，而 PVE 的 default via 77.1 从未确认在线） | **时钟阻断** |
| 8 | bot 侧 NTP | `server 192.168.77.11` + aliyun pool | 仍有 aliyun 兜底，但建议一并改 | 中 |
| 9 | `scripts/bot-init.sh:38-39` | 写入 `192.168.77.11` | 改 `10.77.0.11` 或改指 PVE | 中 |
| 10 | `docs/WISP-CUTOVER.md:38-39` | 切换时设 `ipconfig0` 为 77.11/12 + gw 77.1 | **与本迁移冲突**，两套计划的 IP 规划必须先对齐 | **计划冲突** |
| 11 | `docs/SSH_ACCESS.md` / `README.md` / `AGENTS.md` / `DEPLOYMENT_PLAN.md` / `NETWORK_SECURITY.md` | 77.11/12 | 新 IP | 文档 |
| 12 | `09-MACHINE-STATE.json` / `01-VERIFIED-STATE.md` | 77.11/12 | 新 IP | 文档 |

### IP 分配建议

| VM | 现 | 建议新 | 理由 |
|---|---|---|---|
| 101 vm-code-01 | 192.168.77.11 | **10.77.0.11** | 保留尾号，便于识别 |
| 102 vm-browser-01 | 192.168.77.12 | **10.77.0.12** | 同上 |
| 预留 | — | 10.77.0.13–.20 | 后续 VM |
| 网关 | — | **10.77.0.1**（vmbr1 本机） | 由 PVE 做 MASQUERADE 出网 |

> ⚠️ **NTP 角色必须另找宿主**（影响项 7）。两个选项：
> - **推荐**：把 LAN 的 NTP 角色交给 **PVE 宿主本身**（PVE 跑 chrony 服务端，bot 与 VM 都指 `192.168.77.10`）—— 不依赖任何 VM，VM 再怎么迁移都不影响。
> - 备选：留在 VM101，但 VM101 迁走后 LAN 侧（bot）无法直连它，除非 PVE 做 NTP 中继，徒增复杂度。

---

## 4. 执行步骤（分 4 阶段，每阶段可独立回滚）

> 每一步之前先 `vzdump` 快照双 VM；每一步之后立即验证，不要攒到最后。
> **全程在已授权环境执行；`/etc/network/interfaces`、`/etc/pve/firewall/*` 变更属 R3，需用户对具体动作批准。**

### 阶段 0：备份与基线固化

```sh
# 双 VM 快照
ssh um870 'vzdump 101 102 --storage backup-staging --mode snapshot --compress zstd --notes "pre-vmbr1"'
# 导出当前配置（回滚依据）
ssh um870 'cat /etc/network/interfaces'                      > /tmp/vmbr1-runbook/interfaces.bak
ssh um870 'cat /etc/pve/firewall/cluster.fw'                  > /tmp/vmbr1-runbook/cluster.fw.bak
ssh um870 'cat /etc/pve/firewall/101.fw /etc/pve/firewall/102.fw' > /tmp/vmbr1-runbook/vm-fw.bak
ssh um870 'iptables -t nat -S POSTROUTING'                    > /tmp/vmbr1-runbook/nat.bak
ssh um870 'ip a; ip r'                                        > /tmp/vmbr1-runbook/net.bak
```

**验收：** 快照文件存在于 backup-staging；4 份配置备份落地。
**回滚：** 无需回滚（只读 + 快照）。

### 阶段 1：先修前置依赖（不动 VM）

```sh
# 1a. MBP 静态路由（先加，迁移后立即可用）
sudo route -n add -net 10.77.0.0/24 192.168.77.10
# 持久化（macOS，/etc/rc.local 或 networksetup 均可，需你确认落地方式）

# 1b. PVE 回程 SNAT
ssh um870 'iptables -t nat -A POSTROUTING -s 192.168.77.0/24 -o vmbr1 -j MASQUERADE'

# 1c. NTP 角色迁移到 PVE 宿主（见 §3 影响项 7）
ssh um870 'apt-get install -y chrony && sed -i "s/^pool/#pool/" /etc/chrony/chrony.conf && ...'
# 监听实验网段，向 LAN 提供 123/udp
```

**验收：**
- `route -n get 10.77.0.1` → `gateway: 192.168.77.10`（**不再指向 192.168.17.254**）
- `ssh um870 'chronyc sources'` → 有可用源
- `ping -c3 10.77.0.1` 通

**回滚：** `sudo route -n delete -net 10.77.0.0/24 192.168.77.10`；`iptables -t nat -D POSTROUTING -s 192.168.77.0/24 -o vmbr1 -j MASQUERADE`。

### 阶段 2：改防火墙（先于改网卡，顺序不能反）

```sh
# 2a. cluster.fw 的 ipset 换成新 IP（VM 还在旧 IP 阶段，此时两条规则短暂失效）
#     ⚠ 因此 2a 与阶段 3 的 VM 改网卡必须在同一变更窗口内完成，中间不留空窗
ssh um870 'cat > /etc/pve/firewall/cluster.fw' <<'EOF'
[OPTIONS]
enable: 1
policy_in: DROP
policy_out: ACCEPT

[IPSET sandboxvms]
10.77.0.11
10.77.0.12

[RULES]
IN DROP -source +sandboxvms -p tcp -dport 22
IN DROP -source +sandboxvms -p tcp -dport 8006
IN DROP -source +sandboxvms -p tcp -dport 3128
IN ACCEPT -source 192.168.77.0/24 -p tcp -dport 22
IN ACCEPT -source 192.168.77.0/24 -p tcp -dport 8006
IN ACCEPT -source 192.168.77.0/24 -p tcp -dport 3128
IN ACCEPT -source 192.168.77.0/24 -p icmp
EOF
ssh um870 'pve-firewall reload'

# 2b. 两个 VM 的 .fw 补 10.77.0.0/24 放行
#     101.fw: + IN ACCEPT -source 10.77.0.0/24 -p tcp -dport 22
#             + IN ACCEPT -source 10.77.0.0/24 -p tcp -dport 8080
#     102.fw: 同上
ssh um870 'pve-firewall reload'
```

**验收：** `ssh um870 'ipset list PVEFW-0-sandboxvms-v4 | head'` 含 `10.77.0.11/12`；`cat /etc/pve/firewall/101.fw` 含 `10.77.0.0/24`。
**回滚：** `cp /tmp/vmbr1-runbook/cluster.fw.bak /etc/pve/firewall/cluster.fw && pve-firewall reload`（VM 仍在旧网段，ipset 需还原成 77.11/12）。

### 阶段 3：迁移 VM 到 vmbr1（同一变更窗口内完成）

```sh
# 3a. 改网桥与地址
ssh um870 'qm set 101 --net0 virtio=BC:24:11:F7:0A:05,bridge=vmbr1,firewall=1 --ipconfig0 ip=10.77.0.11/24,gw=10.77.0.1,nameserver=223.5.5.5,119.29.29.29'
ssh um870 'qm set 102 --net0 virtio=BC:24:11:F0:3C:4E,bridge=vmbr1,firewall=1 --ipconfig0 ip=10.77.0.12/24,gw=10.77.0.1,nameserver=223.5.5.5,119.29.29.29'

# 3b. 重启生效（先 101，验通再 102）
ssh um870 'qm reboot 101'
# 验证后
ssh um870 'qm reboot 102'
```

> **分机迁移**：101 验通（含 worker 协议闭环）再动 102。不要两台一起切。

**验收（101）：**
```sh
ping -c3 10.77.0.11                      # 通
ssh -i ~/.ssh/id_ed25519_um870 root@10.77.0.11 'hostname'   # 通
curl -s http://10.77.0.11:8080/health     # {"ok":true}
# 关键：确认沙盒隔离生效
ssh -i ~/.ssh/id_ed25519_um870 root@10.77.0.11 'curl -s -o /dev/null -w "%{http_code}\n" -k --max-time 5 https://192.168.77.10:8006/'   # 期望 000
# 确认出网
ssh -i ~/.ssh/id_ed25519_um870 root@10.77.0.11 'curl -s -o /dev/null -w "%{http_code}\n" --max-time 8 https://deb.debian.org/'   # 期望 200
# 确认 NTP
ssh -i ~/.ssh/id_ed25519_um870 root@10.77.0.11 'timedatectl show -p NTPSynchronized --value'   # 期望 yes
```

**回滚（单台）：**
```sh
ssh um870 'qm set 101 --net0 virtio=BC:24:11:F7:0A:05,bridge=vmbr0,firewall=1 --ipconfig0 ip=192.168.77.11/24,gw=192.168.77.2 && qm reboot 101'
# 同时还原 cluster.fw 的 ipset 条目为 192.168.77.11/12
```

### 阶段 4：收口仓库内引用

```sh
# scripts/daily_jobs.sh：W101 / W102
# scripts/um870_monitor.sh：WORKERS
# scripts/bot-init.sh：chrony 源
# 文档：README.md / AGENTS.md / docs/SSH_ACCESS.md / docs/DEPLOYMENT_PLAN.md / docs/NETWORK_SECURITY.md
#       交接包 09-MACHINE-STATE.json / 01-VERIFIED-STATE.md / 07-CHANGE-LOG.md
# 改完重生成 local-brain-agent-handoff-v4/SHA256SUMS.txt
```

**验收：** `scripts/daily_jobs.sh` 实跑三任务全绿（`DONE fx:succeeded ...`）；`scripts/um870_monitor.sh` 退出码 0。

---

## 5. 总验收清单

| # | 项 | 期望 | 方法 |
|---|---|---|---|
| 1 | 两 VM 在 vmbr1 | `qm config` 显示 `bridge=vmbr1` | ssh PVE |
| 2 | 新地址可达 | 10.77.0.11 / .12 | ping + ssh |
| 3 | worker 健康 | `{"ok":true}` ×2 | curl /health |
| 4 | 每日闭环 | 末行 `DONE ... succeeded` | `scripts/daily_jobs.sh` |
| 5 | 巡检 | 退出码 0 | `scripts/um870_monitor.sh` |
| 6 | **沙盒隔离** | VM→PVE:8006 = **000** | 阶段 3 验收命令 |
| 7 | **管理面可达** | MBP→PVE:8006 = 200 | curl |
| 8 | 出网 | VM→deb.debian.org = 200 | curl |
| 9 | NTP | 宿主与双 VM 均 `NTPSynchronized=yes` | timedatectl |
| 10 | 备份 | 21:00 作业仍覆盖双 VM | `pvesh get /cluster/backup --output-format json` |
| 11 | 时钟 | PVE `chronyc tracking` 正常 | ssh PVE |
| 12 | 隔离验收 | 完整走一遍 §5 表并留证 | 登记进 `tasks/PROGRESS.md` |

---

## 6. 回滚总预案

| 故障点 | 回滚动作 | 预计耗时 |
|---|---|---|
| 阶段 1 失败 | 删路由 + 删 SNAT 规则 | < 1 min |
| 阶段 2 失败 | 还原 cluster.fw / 101.fw / 102.fw 备份 + reload | < 2 min |
| 阶段 3 单台失败 | 改回 `bridge=vmbr0` + 旧 ipconfig0 + 重启 + 还原 ipset 条目 | < 5 min |
| 阶段 3 全部失败 | 两台都改回 vmbr0 + 还原全部防火墙文件 | < 10 min |
| 隔离失效（VM 摸到 PVE） | **立即** 改回 vmbr0 + 还原 ipset（安全优先于可用性） | < 5 min |
| 兜底 | 从 `pre-vmbr1` 快照 `qmrestore` | ~5 min/台 |

**回滚不需要重装系统**：所有变更都是网络配置，`qm set` 即可逆转；最坏情况才用快照。

---

## 7. 已知风险

| 风险 | 影响 | 缓解 |
|---|---|---|
| **ipset 与改网卡之间的空窗** | 沙盒 VM 短暂可触 PVE 管理面 | 2a 与阶段 3 必须同一变更窗口完成；先断 VM 网络再改 ipset |
| MBP 路由未持久化 | 重启后 worker 不可达，表现为「每日任务静默失败」 | 落地到持久化配置，且巡检能发现 |
| PVE 失 NTP | 宿主时钟漂移 → 备份任务签名/证书/日志时间全乱 | 阶段 1c 先把 NTP 角色移到 PVE 自身 |
| 与 WISP 切换计划冲突 | 两套计划都改 `ipconfig0`，互相覆盖 | **先对齐**：建议 WISP 切换直接以 vmbr1 后的地址为基准，合并成一次变更 |
| 双 VM 同时不可用 | 每日真实负载停摆 | 严格分机迁移，101 验通再动 102 |
| PVEFW-FORWARD 链未放行 MBP↔vmbr1 | 阶段 3 后 worker 仍不通 | 阶段 3 验收第 3 项即覆盖；必要时在 cluster.fw 补 FORWARD 规则 |

---

## 8. 与既有计划的合并建议

`docs/WISP-CUTOVER.md` 第 3 步会让 VM 的 `ipconfig0` 变为 `192.168.77.11/12, gw=192.168.77.1`（WISP 网关）。而本 runbook 要把 VM 挪到 `10.77.0.11/12`。

**两者会互相覆盖 `ipconfig0`。** 建议**合并为一次变更**：
1. 先做 WISP 切换（VM 仍在 vmbr0，只是网关换成 77.1）
2. 再做 vmbr1 迁移（网关换成 10.77.0.1）
3. 或反过来（先迁 vmbr1，再在 vmbr1 内改网关）—— **推荐后者**，因为 vmbr1 的 MASQUERADE 出口天然指向 vmbr0，vmbr0 的出向再经 WISP，链路更清晰。

需要你定：是否合并，以及先做哪一步。
