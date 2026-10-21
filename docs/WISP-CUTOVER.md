# 独立出口切换预案

**状态：** ⏸ 待执行（设备型号待确认，见 §0）
**修订：** 2026-10-20 —— 原方案基于「360 P1 路由器」；用户 2026-10-20 20:43 告知**可能改用「带网口的随身 WiFi + 交换机」**，本文按该方向重写，并保留 360 P1 作为备选。
**目的：** 用一个**不经过单位办公网**的独立出口，替换 MBP 当前的临时 NAT，从而消除「实验网→办公网」的跨域通路（交接包红线之一）。

---

## 0. 执行前必须先确认（1 个问题决定整个方案走向）

**随身 WiFi 的 LAN 段能否改成 `192.168.77.1/24`？**

> 台账（`04-ASSET-INVENTORY.csv:18`）记的是「**无 RJ45 LAN**」，但你说的是「带网口的」。**两者矛盾，必须以实物为准。**

| 情形 | 后果 | 可行性 |
|---|---|---|
| **A. LAN 段可改**（推荐） | 随身 WiFi 直接当实验网网关 `192.168.77.1` → **完全替代原 360 P1 的角色**，MBP 临时 NAT 可干净撤除 | ✅ 最佳 |
| **B. LAN 段不可改**（如固定 192.168.43.x） | 与实验网 `192.168.77.0/24` **同交换机二层冲突**（两个子网抢一个广播域） | ❌ 不可行，除非：把随身 WiFi 单独接一个网口做隔离，或把整个实验网重新编址（工程量大，不推荐） |
| **C. 随身 WiFi 无网口** | 台账的说法 | ❌ 无法有线接入，退回 360 P1 方案 |

**A 情形下还需确认：**
- 随身 WiFi 的网口是 **LAN** 还是 **WAN**（多数随身 WiFi 只有一个 LAN 口，有的兼做 WAN）
- DHCP 池范围是否可调、能否关掉 DHCP（关掉后自己配静态 `192.168.77.1`）
- 上行段（运营商分配）是否与 `192.168.77.0/24` 冲突（常见 192.168.43.x / 172.20.10.x / 10.x）
- 套餐流量与限速、**断线重连行为**、长时间挂机的稳定性

---

## 1. 目标拓扑

```
[随身 WiFi] ~~~无线~~~> 运营商
     │ RJ45 LAN = 192.168.77.1/24        ← 新出口（替代 MBP NAT）
     ▼
[腾达 TEG2208D 交换机]
 ├─ 口1  随身 WiFi
 ├─ 口2  UM870 (192.168.77.10)
 ├─ 口3  MBP 实验网口 (192.168.77.2)     ← 保留，但不再做 NAT
 ├─ 口4-8  bot-01..05 (77.21-25)
 └─ 77.11 / 77.12  两台执行 VM
```

**关键收益：** 实验网出网路径变成「随身 WiFi → 运营商」，**完全绕开单位办公网**。MBP 上的 `pf nat` + `ip_forward=1` 随之撤除，交接包红线里「个人实验网与单位业务网禁止未获许可的跨网路由/转发」这条**从此不再被触碰**。

---

## 2. 前置条件

- [ ] §0 的 A 情形确认通过
- [ ] **PVE 出向策略已定稿**（见 §2.1，**硬前置**）
- [ ] 两台 VM 当前 `gw=192.168.77.2`（MBP NAT）→ 需改为 `gw=192.168.77.1`
- [ ] MBP 临时 NAT 的撤销命令已就绪（见 §4）
- [ ] `docs/VMBR1-MIGRATION-RUNBOOK.md` 已读过 —— **两者都改 `ipconfig0`，会互相覆盖**

### 2.1 PVE 出向策略：为什么它是硬前置（2026-10-21 补）

**原方案遗漏了这一项，会导致 §3 步骤 3 的验证必然失败。**

`/etc/pve/firewall/101.fw` 当前为：

```
[OPTIONS]
policy_in: DROP
policy_out: DROP      ← 出向默认全封
[RULES]
IN ACCEPT ... （4 条 IN，无一条 OUT）
```

出向被封时，**VM 无论把网关指向 `192.168.77.2`（MBP NAT）还是 `192.168.77.1`（随身 WiFi）都出不了网** ——
封的是 VM 自身的出向流量，与下一跳是谁无关。现状证据（2026-10-21 16:20 实测）：

- VM101 `curl https://deb.debian.org/` → HTTP 000（超时）
- 每日闭环 3/3 失败，`um870_monitor.sh` exit 1
- `101.fw` mtime = `2026-10-21 00:20:17`（该次改动引入），`102.fw` 与 `cluster.fw` 未受影响

**因此：出向策略必须与出口切换一起定稿，不能在切换之后再补。**
另注：2026-10-21 已决定**暂缓**修复，等随身 WiFi 到货后与本节合并处理 ——
因为出口网关一变，允许列表的目标准确值就变了（指向 `192.168.77.1` 还是保留 `.2`），
先改后改都会改两遍。

**两个方案（改 PVE 防火墙属红线，须逐项批准）：**

| 方案 | 动作 | 适用 | 代价 |
|---|---|---|---|
| **A. 恢复默认** | `[OPTIONS]` 去掉 `policy_out: DROP` | 该行为**误配**（00:20 那次交互式会话误操作） | 出向不再受限，暴露面回到 10-20 之前 |
| **B. 保留加固 + 补白名单** | 保留 `policy_out: DROP`，在 `[RULES]` 显式加 `OUT ACCEPT` | 该行为**有意加固** | 需逐条确定必要出向目标；白名单不全时任务仍会超时 |

**新拓扑下的候选 OUT 规则（B 方案参考，需按实际任务出向目标核定）：**

```
# 出口网关与 DNS（新拓扑）
OUT ACCEPT -destination 192.168.77.1 -p tcp -dport 80
OUT ACCEPT -destination 192.168.77.1 -p tcp -dport 443
OUT ACCEPT -destination 192.168.77.1 -p udp -dport 53
OUT ACCEPT -destination 192.168.77.1 -p tcp -dport 53
# 保留 MBP NAT 路径（仅当 VM 尚未切网关时）
OUT ACCEPT -destination 192.168.77.2 -p tcp -dport 80
OUT ACCEPT -destination 192.168.77.2 -p tcp -dport 443
OUT ACCEPT -destination 192.168.77.2 -p udp -dport 53
OUT ACCEPT -destination 192.168.77.2 -p tcp -dport 53
```

> ⚠️ 若 §3 步骤 3 已把 VM 网关改成 `192.168.77.1`，则**不应**再放行 `.2`；
> 若 VM 仍走 MBP NAT，则**必须**放行 `.2`。
> 两者只能留其一，否则等于没封。

**执行前后都用脚本核验（只读）：**

```bash
bash scripts/wisp-preflight.sh    # 切换前：列全部前置项与阻断项
bash scripts/wisp-verify.sh       # 切换后：确认出口真的收口
```

`wisp-preflight.sh` 已把 §2 的各项做成 PASS/WARN/FAIL 三态检查，
含网关就位、网段冲突、双 VM 网关与出网、PVE 出向策略、MBP NAT 现状、备份与快照可用性。
`wisp-verify.sh` 覆盖切换后的收口验证：双 VM 出网与网关、101/102 出向策略、
MBP 转发已关与 pf 规则已撤、默认出口是否还经 `en10`（办公网）、巡检与当日闭环是否全绿。

---

## 3. 执行步骤

### 步骤 0：只读核验（不改任何配置）

```sh
# 确认随身 WiFi 的网段与网口
# - 接上后，在 MBP 上看链路
arp -a | grep -i <随身WiFi的IP>
# - 登录随身 WiFi 管理页（常见 192.168.43.1 / 192.168.0.1），只读取：
#   LAN 网段 / DHCP 范围 / 网口角色 / 固件版本 / 流量统计
```

**验收：** 确认属 §0 的 A 情形；记录原网段与 DHCP 范围。

### 步骤 1：配置随身 WiFi（离线操作，先不接交换机）

| 项 | 值 | 原因 |
|---|---|---|
| LAN IP | `192.168.77.1/24` | 兑现规划网关，替代 360 P1 |
| DHCP 池 | `.100–.199` | 不覆盖静态段 `.2–.12`、`.21–.25`、`.254` |
| DNS 下发 | `223.5.5.5, 119.29.29.29` | 独立解析 |
| 上行 | 随身 WiFi 自己的 WiFi → 运营商 | 上游段必须 ≠ `192.168.77.0/24` |

### 步骤 2：接入与验证（接腾达口1）

```sh
# 在 MBP (77.2) 上验证，不改本机任何配置：
ping -c3 192.168.77.1                # 网关活
ping -c3 223.5.5.5                   # 经新出口出网
dig +short @192.168.77.1 debian.org  # 路由器 DNS 转发正常
# 记录上行实测
curl -o /dev/null -sw '%{speed_download}\n' https://deb.debian.org/ -m 30
```

> **不重叠校验失败 → 停：** 若随身 WiFi 的上游段与 `192.168.77.0/24` 冲突，改随身 WiFi LAN 段；**不要**改实验网段（牵动全部 bot 与 VM）。

### 步骤 3：切 VM 网关（先快照）

```sh
ssh um870 'vzdump 101 102 --storage backup-staging --mode snapshot --compress zstd --notes "pre-wisp-cutover"'
ssh um870 'qm set 101 --ipconfig0 ip=192.168.77.11/24,gw=192.168.77.1 --nameserver "192.168.77.1,223.5.5.5"'
ssh um870 'qm set 102 --ipconfig0 ip=192.168.77.12/24,gw=192.168.77.1 --nameserver "192.168.77.1,223.5.5.5"'
ssh um870 'qm reboot 101 && qm reboot 102'
# 验证（每台）：
curl -s -o /dev/null -w '%{http_code}\n' https://deb.debian.org/   # 期望 200
timedatectl show -p NTPSynchronized --value                        # 期望 yes
```

> ⚠️ **与 vmbr1 迁移的冲突：** 上面这步把 VM 留在 vmbr0（`192.168.77.x`）但改网关；
> 而 `docs/VMBR1-MIGRATION-RUNBOOK.md` 是把 VM 整体挪到 `10.77.0.x`。
> **建议合并成一次变更，顺序：先迁 vmbr1 → 再在 vmbr1 内改网关。**（vmbr1 的 MASQUERADE 出口天然指向 vmbr0，vmbr0 的出向再经随身 WiFi，链路更清晰。）

### 步骤 4：撤除 MBP 临时 NAT（出口收口）

```sh
sudo sysctl -w net.inet.ip.forwarding=0
sudo pfctl -F nat -d
sudo rm /etc/pf.anchors/mbp-nat
# 验证：VM 仍可上网（现在走 77.1），MBP 自身不受影响
```

**验收：** `sysctl net.inet.ip.forwarding` = 0；`pfctl -s nat` 无规则；VM/双 worker 仍全绿。

### 步骤 5：更新仓库

- `docs/DEPLOYMENT_PLAN.md` / `docs/NETWORK_SECURITY.md` / `docs/SSH_ACCESS.md` 的网关字段
- `tasks/PROGRESS.md` 登记证据 + 同步 `local-brain-agent-handoff-v4/docs/07-CHANGE-LOG.md`
- 交接包 `09-MACHINE-STATE.json` 的 `network` 段

---

## 4. 回滚

任何一步验证失败 → 把 VM 网关改回 `192.168.77.2` + 重启，并恢复 MBP NAT：

```sh
sudo sysctl -w net.inet.ip.forwarding=1
sudo pfctl -a mbp-nat -f /etc/pf.anchors/mbp-nat   # 规则文件
```

---

## 5. 风险

| 风险 | 影响 | 缓解 |
|---|---|---|
| **随身 WiFi 作为唯一出口** | 断线/限速/运营商维护 → 整个实验网无外网（VM 跑任务、apt、浏览器采集全断） | 保留 360 P1（若已到手）作热备；或接受「实验网可断外网」——**实验网本来就不该长期依赖外网** |
| 流量套餐限制 | 1.5TB/月 标称，浏览器采集类负载会占 | 监控随身 WiFi 的流量统计；大文件下载走备用路径 |
| 长时间挂机稳定性 | 随身 WiFi 可能休眠/过热/掉线 | 选支持常供电的型号；定期重启策略（或用智能插座） |
| 上行段与实验网段冲突 | 同二层两个子网 → 通信异常 | 步骤 0 只读核验时先确认 |
| 与 vmbr1 迁移冲突 | 两者都改 `ipconfig0`，互相覆盖 | 合并成一次变更（§3 步骤 3 注） |
| MBP 仍在实验网内 | MBP 自身仍连办公网（MBP 双网口的合规性未获单位确认，`08-DECISIONS-AND-RISKS.md` K01 仍 open） | 撤 NAT 后 MBP 只是个普通终端；但**双网口本身**的单位许可仍需确认 —— 这条不因撤 NAT 而消失 |

> ⚠️ 最后一行值得单独强调：**撤掉 NAT 解决的是「跨网转发」，不解决「MBP 双网口是否合规」**。后者是单位管理方的政策问题，K01 至今 open。
