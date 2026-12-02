# 全舰队网络体系 V6.3 优化规划与实施方案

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

### W3：Tailnet Tag 体系、零 KeyExpiry 与最小权限 ACL（12 月中旬）

1. **W3-1：制定 Tailscale Tag 角色表（机器打 Tag 后自动取消 180 天 KeyExpiry）**：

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
4. **W3-4：立即给非 Tag 常驻设备（及过渡期节点）在 Tailscale 后台关闭 KeyExpiry**，配合已上线的 `drift_check.py` `key-expiry` 30/7 天哨兵，彻底消除 `2027-05` 19 机雪崩风险。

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
