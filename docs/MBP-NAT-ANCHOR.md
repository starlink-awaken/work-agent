# MBP 临时 NAT 锚点：静默失效的成因、诊断与处置

**状态：** 🔵 候选方案（**未执行任何系统改动**；改 NAT / 恢复跨域通路属红线，须用户当次授权）
**建档：** 2026-10-22
**关联：** `docs/WISP-CUTOVER.md` §2.2（第二层阻断）、`tasks/USER-ACTIONS.md` #2/#3/#15、`tasks/PROGRESS.md`「2026-10-22 15:20 · 第二层出网阻断」

---

## 1. 成因

MBP 给实验网做临时出网用的 pf 规则写在 `/etc/pf.anchors/mbp-nat`，全文一行：

```
nat on en10 from 192.168.77.0/24 to any -> (en10)
```

规则**硬绑在接口名 `en10` 上**。macOS 会给 USB/雷电网卡重新编号（拔插、总线枚举顺序变化都会改名字），一旦对不上：

- pf **不报错**；
- 规则**仍在** `pfctl -s nat` 里；
- 流量**不再被 NAT** → 实验网集体断外网，且**没有任何日志提示**。

**实测证据（2026-10-22）：**

| 时刻 | `en10` | VM102 出网 | 说明 |
|---|---|---|---|
| 08:00 每日闭环 | 存在 | HTTP 200（`102-browser-check` succeeded） | NAT 正常 |
| 15:13 起 | **不存在** | HTTP 000 | NAT 静默失效 |

**接口角色（2026-10-22 16:00 实测，`scripts/mbp-nat-anchor.sh` 可复现）：**

| 接口 | 硬件端口（跨重编号稳定） | 地址 | 角色 |
|---|---|---|---|
| `en8` | USB 10/100 LAN | `192.168.77.2` | **实验网口**（接腾达交换机） |
| `en11` | USB 10/100/1G/2.5G LAN | `192.168.17.248` | **单位办公网口**，且是当前**默认路由出口**（网关 `192.168.17.254`） |
| `en0` | Wi-Fi | `192.168.44.114` | 次级默认路由（`192.168.40.254`） |

> **原 `en10` 就是现在 `en11` 那块卡**（硬件端口 `USB 10/100/1G/2.5G LAN`）——脚本实测反查确认。
> 所以 `en10/en11` 这一对是**单位办公网侧**，`en8` 才是实验网侧。
> 结论：**这条 NAT 规则把实验网经单位办公网出网** —— 正是交接包红线里「个人实验网 ↔ 单位业务网跨域转发」那条。

> **为什么接口名会漂移：** macOS 按总线枚举顺序给 USB/雷电网卡编号，插拔或换 USB 口都会改名字
> （后台日志实测：`en10` 最后出现于 2026-10-22 15:21，同一块卡随后以 `en11` 出现且「has no specific unit」）。
> **硬件端口名是稳定标识**，`networksetup -listallhardwareports` 可查 —— 定位「同一块物理网卡」要用它，不要用接口名。

---

## 2. 两条路径

| | 路径一：临时续命 | 路径二：独立出口（正解） |
|---|---|---|
| 动作 | 只把规则里的接口名换成当前实际名 | VM 网关直接指向独立出口网关，MBP 侧 NAT 整层撤除 |
| 改动面 | 1 个 anchor 文件 + 1 次 pfctl 加载 | 改 2 台 VM 网关 + 撤 MBP 转发 + 撤 pf |
| **红线** | ⚠️ **是**——修好它等于恢复一条经单位办公网的跨域出网通路，须单独批准 | 否（正是消除跨域通路） |
| 复发 | **会**（下次拔插网卡再漂一次） | 不会（不依赖接口名） |
| 何时用 | 独立出口到货前、且确实需要实验网临时出网的窗口期 | 随身 WiFi 到货后（见 `docs/WISP-CUTOVER.md`） |

**在随身 WiFi 到货前，本仓不主动执行路径一。** 理由：那等于主动恢复一条当前已因漂移而关闭的跨域通路，而关闭状态恰好让红线不被触碰。

---

## 3. 路径一变更单（**待授权，当前未执行**）

### 目标
把 `/etc/pf.anchors/mbp-nat` 中绑定的接口名，从已失效的 `en10` 换成当前实际承载该角色的接口名，**规则结构一字不改**。

### 执行路径
只读诊断 → 人工确认接口名 → 备份 anchor → 改写 anchor → 重载 pf → 验证。

### 影响
- ✅ 恢复实验网（77.0/24）经 MBP 默认出口的出网能力。
- ⚠️ **恢复跨域通路**：单位办公网将再次成为实验网的出网路径。此状态在 WiFi 切换后必须撤除。
- ⚠️ 若 MBP 之后拔掉单位网卡，本规则会**再次静默失效**（这是路径一的固有代价）。

### 命令

**Step 1 · 只读诊断（先跑这个，零风险）**

```bash
bash scripts/mbp-nat-anchor.sh
```

输出会直接给出：规则里引用的接口是否还存在、当前默认路由出口是哪个接口、实验网口是哪个、候选规则文本与建议命令。

**Step 2 · 人工确认接口名**（以 Step 1 的输出为准，不要照抄本文）

```bash
# 确认候选接口确实扮演原 en10 的角色 —— 看硬件端口，不要看接口名
networksetup -listallhardwareports | grep -B1 -A1 "<候选接口>"
# 期望 Hardware Port = USB 10/100/1G/2.5G LAN（原 en10 那块卡）
route -n get default | grep -E 'interface|gateway'   # 确认它是不是当前默认出口
```

**Step 3 · 备份 + 改写 + 重载**

```bash
sudo cp /etc/pf.anchors/mbp-nat /etc/pf.anchors/mbp-nat.bak.$(date +%Y%m%d%H%M%S)
# 把 <出口接口> 换成 Step 2 确认的接口名；规则结构保持原样
sudo sh -c 'printf "nat on <出口接口> from 192.168.77.0/24 to any -> (<出口接口>)\n" > /etc/pf.anchors/mbp-nat'
sudo pfctl -a mbp-nat -f /etc/pf.anchors/mbp-nat
```

### 回滚

```bash
sudo cp /etc/pf.anchors/mbp-nat.bak.<时间戳> /etc/pf.anchors/mbp-nat
sudo pfctl -a mbp-nat -f /etc/pf.anchors/mbp-nat
sudo pfctl -F nat -d          # 需要完全回到「无 NAT」状态时
sudo sysctl -w net.inet.ip.forwarding=0
```

### 验证

```bash
# 1) 本机可读的 NAT 前置条件
bash scripts/mbp-nat-anchor.sh        # exit 0 仅表示接口、默认路由与转发前置一致

# 2) pf 实际加载了规则
sudo pfctl -s nat | grep -v '^#'

# 3) VM 侧真实出网（最终判据，不能只看规则在不在）
ssh um870 'curl -s -o /dev/null -w "%{http_code}\n" --max-time 15 https://deb.debian.org/'   # 期望 200
ssh -p 22 root@192.168.77.12 'curl -s -o /dev/null -w "%{http_code}\n" --max-time 15 https://deb.debian.org/'  # 期望 200

# 4) 回归：巡检与当日闭环
bash scripts/um870_monitor.sh        # 期望 exit 0
```

> ⚠️ **注意 VM101 的第一层阻断仍在**：`/etc/pve/firewall/101.fw` 的 `policy_out: DROP` 与本项**互相独立**。
> 只修 MBP NAT，VM101 仍然出不了网。完整解除需同时处理 `docs/WISP-CUTOVER.md` §2.1。
> **不要**把「VM102 通了」当成整体修好。

---

## 4. 路径二（正解）时的清理顺序

按 `docs/WISP-CUTOVER.md` §3 执行：改 VM 网关 → 验证 → **再**撤 MBP 转发与 pf。
顺序反了会让实验网在切换过程中彻底断外网（窗口期内既没新出口、也没旧 NAT）。

---

## 5. 巡检常态化

无论走哪条路径，都建议把下面的检查纳入日常巡检，**目的只有一个：不让「静默失效」再次无声发生**。

```bash
bash scripts/mbp-nat-anchor.sh    # 退出码 1 = 前置条件不满足或不可判
```

`mbp-nat-anchor.sh` 只读检查 NAT 规则接口、实验网接口、当前默认路由和 IP forwarding；exit 0 不证明 PF 已加载或 VM 实际转发。需另行核对 PF 实际规则，再由获准目标上的 VM 功能测试确认出网。`wisp-preflight.sh` 第 5 项覆盖规则存在性读取；它会主动进行网络探测，未知 SSH 主机密钥不会自动接受。
