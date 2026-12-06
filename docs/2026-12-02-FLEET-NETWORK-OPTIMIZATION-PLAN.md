# 全舰队网络体系 V6.3 优化规划与实施方案

### 2026-12-06 12:31 CST 云端出口与 SSH 恢复面现读

从 MBP 通过严格配置的 SSH aliases 只读核验 7 台云 VPS：当前可达的七台均只有单一 UP `eth0` 和单一默认 IPv4 路由，Tailscale 六台 inactive、一台仅 daemon active 且 Tailnet online 未证实；`tencent-light-01` 无可解析 alias，状态未知。云节点应以跨厂商/跨区域服务副本、云控制台/快照恢复和独立告警构成站点容错，不能把单网卡/单网关或 Tailnet 管理通道称为物理出口冗余。

同批 SSH aliases 均以 root 登录。五台成功读取 `sshd -T` 的节点都允许公钥 root 登录；两台 Tencent Rocky Linux 仍 `PasswordAuthentication yes`，三台其他云机 `no`；香港节点超时、`aly` 有效配置未读到。当前 root 是运维恢复入口，尚未验过云控制台、具名管理员、服务 key 消费者，因此不直接禁用 root 或密码认证。实施顺序：核实云控制台与快照恢复 → 建立具名管理员并验证二路恢复 → 分开部署服务身份 → 逐台收敛 root/password → 正反向 SSH 和业务验收。

### 2026-12-06 09:26 CST M4 全舰队以太网速率复测

从权威运维节点 `unit-mac-03` 运行现役只读 `tools/verify_25g_cutover.py`。脚本尝试 12 个核心节点，未写接口、路由或交换机配置：

| 节点 | 本次读数 | 解释与下一步 |
|---|---|---|
| A `unit-ops-01`、B `unit-net-01` | 主口 1000Mb/s；备用口 DOWN | 仍是单条千兆物理链路；核对交换机端口协商与线材，再接备用口做受控 L2 演练 |
| `285h-01`、`285h-03` | 主口 1000Mb/s；备用口 DOWN | 单链路千兆；二口接入后再做 active-backup |
| `285h-02` (`unit-hv-04`) | 主口仅 100Mb/s；备用口 DOWN | 百兆退化仍在；优先现场换口/线并复测，先不要假设它可承接高吞吐负载 |
| `unit-hv-02` (UM870)、M4 | 分别 1000Mb/s | 当前链路协商为千兆 |
| Studio 01/02、单位 NAS | 各 2500Mb/s | 达到脚本登记目标；尚无 iperf 或代表性文件吞吐验收 |
| i9 `unit-node-04` | SSH HostKey 校验失败，未采集 | 状态是不可验证；先从权威身份记录核实合法固定主机密钥，不得关闭严格校验绕过 |

脚本汇总为 `5/12` 达到各自目标。协商速率只证明单接口链路协商，不等于有效吞吐、物理双链路、备用路由接管或 WAN 独立性。现场优先项是恢复 285h-02 的千兆以上协商，再为 A/B 与 285H 接通经确认的备用口；需保留现场/Tailnet 回退路径。本次只读，没有补写 Fleet Ops 维护回执。

### 2026-12-06 09:29 CST i9 别名路径复核

2.5G 脚本以 `root@192.168.77.215` 直连时，M4 的 SSH KnownHosts 身份与 `unit-node-04` 别名不一致，因此被严格拒绝。随后改用 M4 已登记别名 `unit-node-04`（Tailnet `100.99.19.109`，当前 SSH 配置解析出的 LAN 地址为 `.215`）并验证远端 `/etc/machine-id` 与锚点 `15d58730b9484993ab3e2df17dc53ce2` 一致。只读读取结果：`enp3s0` 1000Mb/s、Full Duplex、autoneg on、link detected yes；接口当前累计 errors/drops 为 0；`wlo1` 未连接；默认路由为 `.215 → 192.168.77.1`。因此 i9 是在线的一条千兆有线链路，未达到其 2.5GbE 目标，也没有无线备用出口证据。原脚本失败应归因为别名/HostKey 目标身份不匹配，而不是机器离线；不降低严格校验。

> **定位**：承接 `fleet-ops` V6.2（All-Tailscale 管理面统一 + 四码合一）与 [2026-12-02 舰队网络兜底与各中枢投产验收](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md)，面向「去单点、零雪崩、控数分流、精简云端、安全收敛」形成可分批落地、每步可验收可回滚的实施总图。
> **实测基线时刻**：`2026-12-02 20:22 CST`（宿主 `mbp`，配合家庭 M6 `control-01` 与云端 8 台在线 VPS 只读探测）
> **治理边界**：本文是规划与实施方案，不替代 `fleet-ops/inventory/hosts.toml` 权威清单，也不代替正式任务台账；所有写操作按批获批、先留前像、验收后撤回退。

---

## 一、现网实测基线与核心风险清单（2026-12-02 实证）

### 1.1 单位物理链路与速率实测（抓出 `unit-hv-04` 百兆退化）

| 节点 | 角色 | 实测网口与协商速率 | 现状判断 |
|---|---|---|---|
| `unit-nas-01` | 单位绿联 NAS | `eth0(up=1, 2500Mb)` | ✅ 已跑满 **2.5 GbE** |
| `unit-ops-01` (A) | 运维中枢 235H | `enp171s0(up=1, 1000Mb)`，`enp170s0(up=0)` | ⚠ 硬件支持 2.5GbE，当前仅 **1 GbE** 且无二口冗余 |
| `unit-net-01` (B) | 网络中枢 235H | `enp171s0(up=1, 1000Mb)`，`enp170s0(up=0)` | ⚠ 硬件支持 2.5GbE，当前仅 **1 GbE** 且无二口冗余 |
| `unit-hv-01` (`285h-01`) | PVE 宿主 | `nic1(up=1, 1000Mb)`，`nic0(up=?)` | ⚠ 当前 **1 GbE** 且单线 |
| `unit-hv-02` (`exec-host-01`) | 数据/PVE 中枢 UM870 | `nic0(up=1, 1000Mb)` | 单网口 **1 GbE** |
| `unit-hv-03` (`285h-03`) | PVE 宿主 | `nic1(up=1, 1000Mb)`，`nic0(up=?)` | ⚠ 当前 **1 GbE** 且单线 |
| **`unit-hv-04` (`285h-02`)** | **PVE 宿主** | **`nic1(up=1, 100Mb)`** | ❌ **严重退化为百兆（100 Mb/s）**，疑网线线芯接触不良或错插百兆口 |
| `unit-node-04` (i9) | 算力节点 | `enp3s0(up=1, 1000Mb)` | 千兆在线；另开启了 IPv4 转发并宣告 `192.168.77.0/24` 待核 |

### 1.2 自建 DERP 与云端 8 台在线 VPS 实测图谱

**自定义 DERP 现状（全网 25 个在线 Tailnet Peer 分布：`sh-light` 13 个 / `bjc` 12 个 / `shanghai` 0 个）：**

| Region | 代号 | 域名 → 实测 IP | 宿主机 | 端口（DERP / STUN） | 核心问题 |
|---:|---|---|---|---|---|
| 900 | `shanghai` | `derp.fshwjw.top` → `43.142.115.242` | `tencent-sh` (Rocky 9.4) | `8443` / **无 STUN** | **未配置 STUN 3478**，全网 0 台节点选它 |
| 901 | `bjc` | `derp-bj.fshwjw.top` → `39.105.203.11` | `bj-aly` (Rocky 9.4) | `8443` / `3478` | 扛 12 节点，但外部访问受阿里云 **SNI RST** 干扰 |
| 903 | `sh-light` | `derp-light.fshwjw.top` → `82.156.154.76` | **`tencent-light-01` (CentOS 7 EOL)** | `8443` / `3478` | **扛全网一半节点（13 台）却计划 12 月撤收**，若直接撤收将引发大面积回退海外公共 DERP |
| *(预备)* | *(北京接棒)* | `derp-bj2.fshwjw.top` | **`bd-bj` (Rocky 9.4)** | `8443` / `3478` | `derper.service` 已就绪运行，待切入 DERP Map 接棒 `bj-aly` |

**8 台在线 VPS 实跑服务与精简定位：**

| VPS | OS / 配置 | 实跑核心服务与端口 | SSH 安全现状 | 瘦身规划去向 |
|---|---|---|---|---|
| **`tencent-sv`** | Rocky 9.4 / 4G / 59G | `xray-reality` (:8443)、外部看门狗主宿主、`fail2ban` | 仅公钥 ✅ | **核心保留**（海外主力 + 看门狗） |
| **`hk-vm`** | Debian 12 / 1G / 20G | `xray` (:8444)、`tailscaled`、`fail2ban` | 仅公钥 ✅ | **核心保留**（香港低延迟） |
| **`bd-bj`** | Rocky 9.4 / 2G / 40G | `derper` (`derp-bj2`:8443/3478)、外部看门狗、`fail2ban` | 仅公钥 + fail2ban ✅ | **核心保留**（接棒北京 DERP 主力 + 看门狗） |
| **`tencent-sh`** | Rocky 9.4 / 2G / 50G | `derper` (Region 900:8443)、`fail2ban` | ❌ **`sshd -T` 实测口令/键盘交互认证仍开启** | **核心保留**（补 STUN 3478 接棒上海 DERP + 立即关口令 SSH） |
| **`bwg3`** | AlmaLinux 9.8 / 1G / 19G | `xray` (:443/:8080)、`fail2ban` | 仅公钥 ✅ | **按需保留**（海外备用代理） |
| **`bj-aly`** | Rocky 9.4 / 2G / 40G | `derper` (Region 901)、`fail2ban` | 仅公钥 ✅ | **建议迁移后退役**（受阿里云 SNI RST，迁往 `bd-bj` 后释放） |
| **`tencent-light-01`** | **CentOS 7 EOL** / 2G / 50G | `derper` (Region 903)、`nginx`(:80)→`node`(:3000)、外部看门狗 | 仅公钥 ✅ | **按计划 12 月撤收**（须先让 `tencent-sh` 补 STUN 接流量 + 确认 `:3000` node 归属） |
| **`aly`** | **CentOS 8 EOL** / 2G / 40G | `xray-reality`、`xray` (:443/:8444) | ⚠ 仅公钥但 `fail2ban` 未启、`PermitRootLogin yes` | **按量备选 / 评估下线**（若继续保留须启 `fail2ban` + 改 `prohibit-password`） |
| `bwg2` / `gcp` | — | 已欠费（`optional` 留档） / 已下线退役 | — | 已止噪，不再消耗运维精力 |

### 1.3 Tailnet KeyExpiry 雪崩预警（28 台全员 0 Tag）

实测 `tailscale status --json` 显示全部 28 台设备均未打 Tag（`tags=[]`），全部遵循 180 天默认密钥过期：
- **最早到期**：`mobile-mac-01` (MBP) `2027-02-18`（剩 77 天）→ `home-mac-01` (M6) `2027-04-07`（126 天）→ `unit-mac-01` `2027-04-17`（135 天）。
- **集体雪崩窗（`2027-05-23` ~ `2027-05-31`）**：**19 台核心单位主机**（`unit-hv-01..04`、`unit-ops-01`、`unit-net-01`、`unit-bot-01..08`、`unit-vm-01..02`、`unit-mac-03/04`、`unit-nas-01`）将在 **8 天内集体过期断网**！
- **已先行落地的防线（本轮已上线）**：`fleet-ops/tools/drift_check.py` 已内置 `key-expiry` 预警哨兵（≤30 天 `warn`、≤7 天 `crit`，已打 Tag 节点自动免检），已推送并同步至家庭中枢 M6。

### 1.4 安全暴露面实测清单

1. **Tailnet 全通配 Grant**：27 个在线 peer 互访无隔离，Bot/移动端可直接访问 T0 中枢、PVE `:8006`、Studio 与 M6。
2. **`tencent-sh` 普通用户口令 SSH 开启**：存在 `lighthouse` 登录账号且 `sshd -T` 实测 `passwordauthentication yes / kbdinteractiveauthentication yes`（主配置虽写 `no`，但受 `sshd_config.d/` 与 PAM 交互影响），日均遭 600+ 次暴破。
3. **MBP `:3425`（magpie）全接口监听**：实测 `tcp46 *.3425 LISTEN`（含 IPv6 公网暴露面）。
4. **A 节点免密 `sudo` 与 Studio 历史遗留**：A 节点 `ops` 免密 `sudo` 收口工具已就位待控制台执行；`studio-01` 存在死代理环境变量、`unit-studio-01` 存在 `644` 配置文件权限与 `code-server` A-D30。

---

## 二、目标架构（V6.3 四大原则）

1. **控制面与数据面严格分层**：
   - **控制面（Tailnet）**：身份认证、跨站 SSH、低带宽监控/摘要、CoreDNS 分域解析，通过 **Tag + 最小权限 Grants** 实现域间隔离与永不过期；
   - **数据面（单位 2.5G LAN）**：PVE 镜像迁移、UM870→NAS/PBS 备份、双 Studio 模型分发一律走 **24 口 2.5G 核心交换机 + 飞鱼星固定保留 + `*.unit.internal` LAN DNS**。
2. **核心路径零单点**：
   - **出口**：飞鱼星双 WAN 异网主备 + 关键双口主机（235H A/B、3×285H）L2 `active-backup`；
   - **DERP**：国内双活自建（`bd-bj` + `tencent-sh`，均配 `:8443` + STUN `3478`），彻底摆脱阿里云 SNI RST 与 CentOS 7 EOL；
   - **DNS**：A + B + 家庭 M6 三副本 CoreDNS（跨站容灾）；
   - **运维观测**：家庭 M6 主控 + 单位 A 影子转正具备断家网自治能力。
3. **零漂移自动化**：
   - 自动 `key-expiry` 预警（已上线）+ 常驻节点 Tag 化彻底消除 180 天过期；
   - ACME DNS-01 自动续期受信 TLS 证书，替代私有 `pilot-public.pem` 与旧名 `unit-node-02` 残影。
4. **云端最小化**：从 8+1 台 VPS 精简至 **4–5 台**（国内双活 DERP/看门狗 `bd-bj` + `tencent-sh`；海外 `tencent-sv` + `hk-vm` + 按需 `bwg3`），下线 `bj-aly`、`tencent-light-01`、`aly`（EOL）、`bwg2`。

---

## 三、分阶段实施方案（W1 – W6）

### W1：紧急止血与物理排查（第 1 周，2026-12-03 起）

| 序号 | 动作 | 执行方 | 验收标准 | 回退方式 |
|---|---|---|---|---|
| W1-1 | **排查 `unit-hv-04` (`285h-02`) 百兆退化**：检查 `nic1` 网线与交换机端口，更换六类线或改插 2.5G/千兆口 | 人工（现场） | `cat /sys/class/net/nic1/speed` ≥ `1000`（目标 `2500`） | 恢复原线缆 |
| W1-2 | **飞鱼星后台集中收口**：① B 绑定 MAC `c8:ff:bf:0d:2f:6f` → `.77.237`；② 裁定 `unit-studio-01`（MAC `bc:89:c1:d8:b6:83`）静态保留或纯走 Tailnet；③ 补登 `unit-ops-01.unit.internal` / `unit-net-01.unit.internal` LAN DNS | 人工（路由后台）+ Agent 复验 | `dig @192.168.77.1` UDP/TCP 返回正确 A 记录；续租 IP 不变 | 导入 `20261202-office-access/router.before.txt` |
| W1-3 | **加固 `tencent-sh` SSH 口令认证**：先验证 `root` 公钥独立会话，在 `/etc/ssh/sshd_config.d/00-work-agent-keyonly.conf` 写入 `PasswordAuthentication no`、`KbdInteractiveAuthentication no`、`PermitRootLogin prohibit-password`，`sshd -t` 后 reload；顺手给 `aly` 启用 `fail2ban`（若暂不退役） | 人工批准后 Agent 执行 | `sshd -T` 显示 `passwordauthentication no` 且 `kbdinteractiveauthentication no`；新会话公钥通、口令拒 | 保留已建立会话，删 `00-work-agent-keyonly.conf` 并 reload |
| W1-4 | **收窄 MBP `:3425`（magpie）监听**：在 Magpie 设置中将监听地址由 `*` 改为 `127.0.0.1`（或启用 pf 挡板阻断公网 v6 入站） | 人工（App 设置） | `sh -c 'netstat -an -p tcp \| grep \.3425'` 仅 `127.0.0.1.3425` | 还原 App 监听设置 |
| W1-5 | **A 节点免密 `sudo` 物理控制台收口**：在 A 文本控制台执行 `sudo -k -- /usr/local/sbin/work-agent-a-sudo-console apply` → MBP 验通 → `confirm` | 人工（物理控制台） | `sudo -n true` 返回非零；密码提权、SSH、自然采样均 PASS | 15 分钟未 confirm 自动回退 |

---

### W2：自建 DERP 稳态切换与云端 VPS 瘦身（12 月上旬，须在 `tencent-light-01` 撤收前完成）

**严格先后顺序（绝不先撤 `tencent-light-01`）：**

1. **W2-1：升级 `tencent-sh`（Region 900）补齐 STUN `3478`**：
   - 在 `tencent-sh` 核对 `derper.service` 启动参数补 `-stun-port 3478`、防火墙放行 UDP `3478`，在 Tailscale ACL `derpMap` 的 Region 900 补 `"STUNPort": 3478`。
   - 验收：`tailscale netcheck` 显示 Region 900（Shanghai）正常测出低延迟且 STUN 可达。
2. **W2-2：北京 DERP 由 `bj-aly` 切换至 `bd-bj`（已装好 `derp-bj2.fshwjw.top`）**：
   - 按 `~/Project/fleet-ops/docs/RUNBOOK-derp-bj-migrate-to-bd-bj.md` 将 Region 901 切指向 `bd-bj`（或新增 Region 902 并验证后移除 901），核实外部 TLS 探测无 SNI RST。
   - 验收：MBP、M6、单位 A/B `tailscale netcheck` 均探测到新北京 DERP 正常，全网 0 节点回退公共 DERP。
3. **W2-3：确认 `tencent-light-01` 的 `127.0.0.1:3000` node 应用归属并安全撤收**：
   - 确认 `:3000` node 服务无生产依赖且外部看门狗已由 `tencent-sv` + `bd-bj` 双活承接后，从 `derpMap` 移除 Region 903（`sh-light`），观察 48 小时确认全网 25+ 节点平滑迁移到 Region 900（`tencent-sh`）与 `bd-bj`。
   - 验收后释放 `tencent-light-01`（CentOS 7 EOL）、`bj-aly`、`bwg2`（若不续费），并评估下线 `aly`（CentOS 8 EOL），最终云端从 8+1 台精简至 **4–5 台**。

---

### W3：Tailnet Tag 体系、KeyExpiry 分层与最小权限 ACL（12 月中旬）

1. **W3-1：制定 Tailscale Tag 角色表（Tag 只表达设备角色；KeyExpiry 独立按所有者/用途决策）**：

| Tag | 适用节点 | 允许入站最小面 | 允许出站最小面 |
|---|---|---|---|
| `tag:hub` | `home-mac-01` (M6) | 管理员 SSH | 全部被采节点 SSH/探针端口、双 CoreDNS 53、B HTTPS 9443 |
| `tag:ops` | `unit-ops-01` (A) | 管理员/M6 SSH、B 访问摘要口 | 受控观测目标（UM870/VM/B）、CoreDNS 53 |
| `tag:net` | `unit-net-01` (B) | 管理员/M6 SSH、授权端 9443 & DNS 53 | A 摘要源站 |
| `tag:hv` | `unit-hv-01..04` | 管理员/M6/A SSH、管理员 `:8006` | 同站备份目标（PBS/NAS） |
| `tag:inference` | `unit-mac-01..04`、`home-pc-01` | 管理员/M6 SSH、已登记调用方 `:8000/:8001/:8002` | 模型/业务所需白名单 |
| `tag:worker` | `unit-bot-01..08`、`unit-vm-01..02`、`unit-node-04` | 管理员/M6 SSH、派工端 `:8080`（PBS `:8007` 仅放行 PVE） | **禁止横向访问管理面与 PVE `:8006`** |
| `tag:storage` | `unit-nas-01` | 管理员/M6 SSH、授权备份源 | 无管理面出站 |
| *(人员身份)* | `mobile-mac-01` (MBP)、`mobile-phone-01`、`home-mac-02`、`mbp-5-rex` | 最小自用 | MBP 按 `autogroup:admin` 放行管理面；`mbp-5-rex` 仅放行必需应用端口 |

2. **W3-2：清理 `i9` 子网路由宣告**：核实 `unit-node-04` 宣告 `192.168.77.0/24` 是否有现役消费者；无需求则在 i9 上 `tailscale set --advertise-routes=` 撤销宣告，减少隐式转发路径。
3. **W3-3：分批切换最小权限 ACL**：
   - 先导出当前策略 HuJSON + ETag 留前像，在单台可回退节点试点 Tag 切换；
   - 用 `20261201-services-policy-pilot.evlzE05e` 的 `/acl/validate` 框架补齐全部 28 台设备允许/拒绝矩阵（必须验证 Bot 访问 `:9443`/`:8006`/A SSH 全部 `Drop`）；
   - 带 `If-Match: <ETag>` 分批上线，保留 MBP 有线直连 LAN 救援路径；如遇异常按前像一键回滚。
4. **W3-4：按身份逐台处理 KeyExpiry**，配合 `drift_check.py` `key-expiry` 30/7 天哨兵。只对已确认是专用、长期在线的服务/机器身份评估关闭 KeyExpiry；人员日常终端保留到期与重新认证保护。Tag 只标记机器角色，不等同于设备所有者或凭据类型，不得按“有没有 Tag”批量关闭。当前 MBP、受限工作站和手机旧身份仍有到期时间；先核身份、所有者、恢复路径与提醒，再处理。

---

### W4：2.5 GbE 站内数据面与出口/二层冗余（12 月中下旬）

1. **W4-1：2.5 GbE 核心交换机接入与速率验满**：将 A、B、3×285H、双 Studio、单位 NAS 统一接入 24 口 2.5G 核心交换机，实测 `ethtool` / `/sys/class/net/*/speed` 达 `2500Mb/s` 及双向 iperf3/SSH 吞吐 ≥ 2.0 Gb/s。
2. **W4-2：双网口 L2 `active-backup` 冗余**：为双 2.5G 口的 235H A/B 与 3×285H 接通第二网口并逐台配置/演练拔线切换（按永久 MAC 匹配，保证跨 PCI 枚举不变）。
3. **W4-3：飞鱼星双 WAN 异网主备 + i9 独立热点兜底**：
   - 按 [四路上联设计](superpowers/specs/2026-11-24-volans-four-wan-fleet-design.md) 接入第二条独立运营商上联（CPE/随身 Wi-Fi/独立线路），实测断 WAN1 后公网 DNS、Tailnet 重连与回切时间；
   - 按 [2026-12-02 投产文档](2026-12-02-FLEET-RESILIENCE-AND-HUB-COMMISSIONING.md) 为 i9 接入用户管理的独立备用热点并演练拔线切换与回切。

---

### W5：自动续期证书、旧名清理与跨站第 3 套 CoreDNS（中后期）

1. **W5-1：ACME DNS-01 自动受信证书**：利用现有域名 `fshwjw.top`（或内网子域如 `ops.unit.fshwjw.top`）走 DNS-01 签发 Let's Encrypt 受信证书（无需开放 80/443 公网入站），部署到 B 的 Nginx 与后续 `svc:unit-ops`，彻底告别手动 `pilot-public.pem` 与 `unit-node-02` 旧名残影。
2. **W5-2：家庭 M6 部署第 3 套只读 CoreDNS 副本**：将 `remote.svc.unit.internal` 权威区文件只读同步到家庭 M6，并加入 Tailscale Split DNS 解析器列表，消除单位整站断电/断网时的 DNS 单站故障域。
3. **W5-3：B 节点 HTTPS 冗余**：在 ACL 收紧完成后，试点 `svc:unit-ops` 双宿主（B + A 只读副本），实现真正不依赖客户端回退的入口高可用。

---

### W6：单位 A 节点站内观测自治演练（稳态收口）

- 待 A（`unit-ops-01`）完成连续无缺槽自然观测窗口后，在维护窗内模拟断开家庭 M6 跨站链路，实测验证：
  1. A 独立完成单位站内全量节点采集与站内 `ops.svc.unit.internal` 展示；
  2. 单位本地/外部告警通道（Bark / 独立看门狗）在 M6 不可达时仍可准确上报告警；
  3. 恢复跨站链路后，事件去重与检查点无缝续接，零重复通知。

---

## 四、已自动落地能力 vs 人工介入边界

- **本轮已由 Agent 直接落地并验收**：
  1. 全网 8 台 VPS 服务图谱、3 座 DERP 映射、28 台 Tailnet KeyExpiry 倒排表、单位 8 台主机实测网卡速率（检出 `unit-hv-04` 百兆退化）与 `tencent-sh` SSH 隐患精准定位；
  2. 在 `fleet-ops/tools/drift_check.py` 落地 `key-expiry` 30 天 / 7 天自动预警哨兵并同步家庭 M6，彻底防重演 `y7000p` 密钥过期失联；
  3. 将全部需要人工操作/批准的事项按 W1–W5 顺序登记进 [tasks/USER-ACTIONS.md](../tasks/USER-ACTIONS.md)。
- **需人工介入/授权的边界**：物理拔插网线与交换机换口（`unit-hv-04` 百兆与 2.5G 接入）、飞鱼星/Tailscale/KiwiVM 控制台操作、修改生产 VPS `sshd_config` 与 Tailnet ACL/DERP Map 写入、A 节点物理控制台 `sudo` 收口。


## 2026-12-05 16:06 CST 现读校准（覆盖旧规划基线，不代表收敛完成）

MBP 的当前 Tailscale peer 视图为 25 个 peers，其中 23 个带设备 Tag；这覆盖了 §1.3「28 台全员 0 Tag」作为当前基线的说法，但不覆盖设备 KeyExpiry 是否关闭，也不代表人员 `groups` 已定义或 ACL 已最小化。MBP self 当前无 Tag，两个无 Tag peer 是离线旧身份 `localhost` 与“夏明星的MacBook Pro (2)”。设备 Tag 应先核对 owner、设备身份与 ACL 影响后再处理，不能因 `tagged=23` 宣称 KeyExpiry 雪崩风险已经解除。04 的 `tag:inference` 仍存在，但设备 offline；Tag 不提供可达性。M4 正式维护快照 fresh，04 `NO_ACCESS`，其旧 PASS 回执不得当作当前管理通道健康。

## 2026-12-05 16:08 CST A/B/i9 链路和 DNS 实测补充

MBP 严格 SSH 读数确认 A `unit-ops-01` 与 B `unit-net-01` 都由 `enp171s0` 承担当前 1 GbE 主链路，默认网关同为 `192.168.77.1`；两台备用 `enp170s0` 均无载波，所以目前没有网线级备用链路。i9 `unit-node-04` 的 `enp3s0` 有 DHCP，`wlo1` DOWN，尚未形成有线故障后的 Wi-Fi 回程。A/B 的 DNS 端点都把 `ops.remote.svc.unit.internal` 解析到 B 的 Tailnet IP，说明双 DNS 副本不等于 DNS 故障转移。B 的 `/healthz` 可返回 200，但其当前自签证书被 MBP curl 判为不受信；A 的备用 HTTPS 只绑定 LAN `192.168.77.31:9443`。因此需分别完成受信证书、健康感知/客户端切换和 A Tailnet 可达入口设计，并保留现有 M6/SSH 回退；未证明前不写作 HA。此读数不授权改生产网卡、DNS、Nginx 或 ACL。

下一步可在不动生产 ACL 的情况下，从新鲜官方 API 策略版本构造完整的 allow/deny 回归矩阵；确认人员、MFA、设备归属和 break-glass 后，再决定变更策略。对于在线无 Tag 设备和离线旧身份，先查 KeyExpiry 与设备归属的权威字段，再分批处理。

### 2026-12-06 10:22 CST 2.5GbE 与备用链路只读复测

从权威 M4 `unit-mac-03` 运行 Fleet Ops 现役只读 `tools/verify_25g_cutover.py`，并检查源码确认它只通过 SSH 读取接口状态/速率，无写入动作。12 个候选目标仅 5 个达到各自登记目标：两台单位 Mac `unit-mac-01/02` 与 NAS 是 2.5GbE，`unit-mac-03` 达其登记的 1GbE，`unit-mac-04` 实测 2.5GbE。A `unit-ops-01`、B `unit-net-01`、285h-01、285h-03、UM870 与 i9 都只有 1GbE；285h-02 `nic1` 仅 100Mb/s。A/B 备用 `enp170s0` 和 285h-01/02/03 的 `nic0` 均为 down，A/B/i9 的 Wi-Fi 均 down；UM870 只有一个实体 NIC。i9 的 2.5G 脚本分支因对 `root@192.168.77.215` 主机密钥验证失败而报 ERR，不得当成设备掉线；随后改用 Fleet Ops 权威别名 `compute-i9`，显式 `StrictHostKeyChecking=yes` 从 M4 只读验证成功，身份为 `unit-node-04`，`enp3s0` 1000Mb/s Full Duplex，`wlo1` DOWN。脚本硬编码 IP/root 并未显式固定 HostKey 选项，导致身份校验按 IP 失败，而 canonical alias 有效；owner 应将工具改为清单生成别名/用户，并显式严格 host-key 校验后再跑正式验收。本轮未改网卡、无线、线缆或远端配置，也未做切换演练。

下一步按影响排序：先现场恢复 285h-02 100Mb/s 物理链路，再将 A/B 与 285h 的第二口接上独立交换机端口，随后把 A/B/i9 Wi-Fi 关联到经批准的备用 AP；逐台确认 2.5GbE 协商、`active-backup`/默认路由接管、Tailnet 恢复和回切，保持一个现场/Thunderbolt救援通路。链路速率达标不能替代断链演练；单独配置 Wi-Fi 也不能证明它走独立上游。

### 2026-12-06 10:02 CST 中枢网络健康与物理链路复测

在运维中枢 `unit-mac-03` 上直接运行现役只读 `tools/service_health.py`（输出到 stdout，不落盘）：三个登记端点全部 `PASS`。A `infra-ops-01-coredns` 与 B `infra-net-01-coredns` 的地址、权威 UDP/TCP DNS 查询均通过；B `infra-net-01-ops-https` 的地址解析、证书指纹/有效期、HTTPS 健康与 readiness 均通过。该结果验证的是当前中枢服务面，不包含断电/断网期间的接管或恢复演练，也不证明 `ops.remote.svc.unit.internal` 在备用服务端可用。

同一时段通过已固定主机密钥的 SSH 只读核对 A/B、PVE 与 i9 物理接口：A/B 默认出口均为主口 `enp171s0 → 192.168.77.1`；A/B 第二口 `enp170s0` 都是 `NO-CARRIER`，Wi-Fi `wlo1` 都是 `DOWN`。285h-01/03/04 的 `nic0` 为 DOWN，管理桥仍由 `nic1` 承担；i9 的 `enp3s0` 有地址/载波，`wlo1` 为 DOWN。`exec-host-01` 本轮为单个实体 NIC `nic0`，`vmbr1` 是内部桥，不作为第二物理上联。04 Studio 当前查询显示 Wi-Fi 未关联；此前某维护窗做过的单次切换证据不能代替当前可用路径。

因此现在可确认“DNS 双端点服务正常、B HTTPS 就绪、Tailnet 管理路径在线”，不能确认跨上游或双网卡接管。下一步需现场接通独立的第二交换机/线路或可信独立 AP/CPE，再一台一台实测拔主链路、DNS/Tailnet 重新建立、回切与告警；在这之前不得将 Wi-Fi/DNS 解析器数量记为网络容错已经完成。M4 同时刷新维护账为 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`、inventory `OK`、snapshot `FRESH`，全舰队维护验收仍未完成。

### 2026-12-06 10:10 CST Tailnet 设备身份与 KeyExpiry 现读

MBP `tailscale status --json` 当前识别本机 `mobile-mac-01` 在线、无设备 Tag，KeyExpiry 为 `2027-02-18T04:47:09Z`；25 个 peer 中 23 个在线、23 个有 Tag。仍有到期时间的 peer 为在线 `mbp-5-rex`（`tag:client-limited`，`2027-05-31T04:00:10Z`）与离线 `mobile-phone-01`（旧主机名 `localhost`，无 Tag，`2027-05-03T10:51:37Z`）。没有在设备上关闭到期、改 Tag 或删除离线设备。结合 07:24 管理台读数（单一 Owner、无用户组、10 个设备 Tag、25 grants），不能按 Tag 有无直接决定 KeyExpiry：当前启用到期的主要是人的移动端/工作站身份；`localhost` 先核实手机实际归属。新策略仅对经过身份、恢复方式、提醒链复核的专用机器身份逐台决定；用户组只能在新增 Tailnet 人员后按真实用户 ID 建立，不给机器虚构人员身份。该本地状态只覆盖 MBP 当前 peer view，不代替 Tailnet 管理 API 的全设备/策略快照。

## 2026-12-05 16:20 CST Tailnet 账号/服务管理面只读校准

通过 A 上的受限只读观察器从 Tailscale 官方 API 获取新鲜现役数据：28 台授权设备、25 台有 Tag、25 条 grant、10 个 `tagOwners`、`groups=[]`、Services 列表 0 项；`/tailnet/-/users` 因观察 OAuth scope 不含 `users:read` 返回 404。当前 ACL ETag 与策略 SHA 前后均为 `baac6e2a…8283b037`，未发生写入。12 月 4 日候选与现役策略/设备角色输入已漂移，必须废弃旧候选并从新快照重建，不可直接套用。

设备 Key Expiry 未关闭的三项是 `mbp`（无 Tag，活跃）、`mbp-5-rex`（`tag:client-limited`，活跃）、`localhost`（无 Tag，lastSeen 2026-11-04）。其余 25 台已打 Tag 设备 Key Expiry 均关闭。此为设备治理待核项，不代表应一律关闭：需先确认 `mbp`/`mbp-5-rex` 所有者与恢复方式，并确认 `localhost` 是否为可退役旧身份。未来人员组须以官方用户 roster 与身份 ID 建立映射，不以设备主机名或资产 `node_types` 代替用户身份。Services=0 说明 Tailnet Services 尚未发布，当前 MagicDNS + split DNS 与 Nginx 入口仍需作为既有服务发现路径维护；Services/VIP 是独立迁移项目，不能只因控制台有该功能就启用。

下一步（不写现役 ACL）：根据当前官方策略生成逐源/目标/端口 allow/deny 矩阵并调用 `/validate`；纳入 SSH、PVE `:8006`、DNS UDP/TCP 53、B HTTPS 9443、worker 8080、PBS 8007、推理端口和管理拒绝用例。取得用户组/设备归属后，再提交精确最小变更并用 If-Match ETag 保护；同步预留 break-glass 双路径和回滚策略。人员 roster scope、旧身份退役、两个 MBP 身份 Key Expiry 决策、候选 ACL 的实际写入均未完成。

### 2026-12-06 10:28 CST 网络探针语义与中枢健康复验

从 `unit-mac-03` 重新运行现役 Fleet Ops 只读探针：维护总账 `PASS=0 / PENDING=23 / BLOCKED=14 / INVALID=0`，inventory/snapshot 均 OK/FRESH；`service_health.py` 的 A/B CoreDNS UDP/TCP 与 B HTTPS/TLS/readiness 三个端点全部 PASS。再次运行 `verify_25g_cutover.py --json`，结果与 10:22 基线一致：A/B 与 285h-01/03 都是 1GbE、285h-02 是 100MbE、UM870/i9 是 1GbE；只有两台 2.5GbE Studio 和 NAS、以及符合本机登记 1GbE 目标的 M4 达标。i9 仍因脚本使用 `root@192.168.77.215` 而 HostKey 校验失败；应视为探针路径错误，不是离线。

检查 M4 上的探针源码发现 JSON 字段 `ok` 只表示 SSH 命令执行成功（`returncode == 0`），不代表速率达到 `expect`；只有文本输出分支按 `max_speed >= expect` 计算达标数与状态。JSON 消费者不得将 `ok=true` 当作链路达标。该探针还硬编码多个 IP/用户名，且没有显式 `StrictHostKeyChecking=yes`，需由 Fleet Ops owner 整合工作树后修正字段语义与 canonical SSH target。运行 `--json` 不改生产配置；本轮没有改 Fleet Ops 工作树或网络设备。

## 2026-12-05 16:28 CST 在线路径复测

MBP 严格 SSH 实测 A/B 均在线；A 的 DNS、LAN 备用 HTTPS、摘要服务和 Tailnet observer timer 均在运行。Tailnet observer 的 oneshot 上次正常退出；不要把 `systemctl is-active` 显示的 inactive 单独判作失败。A 通用 `nginx.service` 被 mask，但专用 `work-agent-lan-standby-https.service` 独立托管 Nginx，监听仅 `192.168.77.31:9443`；不能启用通用 Nginx，也尚未形成远端 Tailnet failover。B DNS/Nginx/Tailscale active、`:9443` 监听 `0.0.0.0`，但 MBP TLS 验证结果仍为自签证书 verify 18。A/B 备用物理口与 Wi-Fi 均 DOWN，路由都经 `192.168.77.1`；M6 Tailscale Online。04 仍 SSH 超时。以上是 16:28 CST 现读，不改变前述网络优化工作顺序，也未写 ACL、DNS、Nginx 或网络接口配置。

## 2026-12-05 16:32 CST Tailnet 观察器新快照

A 的受限 Tailnet 观察器 16:30:06 CST 成功，快照有效到 17:00:06 CST：28 台授权设备、25 台在线、25 条 grants、Services 0、Apps 连接器定义 0、split-DNS 路由 1。观察器将 policy/devices/services/split-DNS 均判为 unchanged，本轮未写策略。人员 roster 仍因无 `users:read` 权限不可读；所以人员组配置与验证仍待管理端导出 roster 或授权受限只读读取。继续先做角色与 allow/deny 矩阵，之后以现役 ETag 校验并变更；不能把功能清单中的 Apps/Services 能力视为已启用。
