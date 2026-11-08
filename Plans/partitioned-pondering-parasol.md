# 舰队深度审计 + 过渡期运维路线图（V6.0 W0 先导）

## Context

两天治理战役（ssh/iTerm2/Daemon 化/心跳链治本）收官后，四台主力（MBP/mini/双 Studio）的无人值守体系已齐装（22 个 LaunchDaemon）。用户此时提出**深度调研 + 未来运维必要工作 + 底层梳理**，并给出已制定的《本地智慧大脑总体架构重构方案 V6.0》（三台 285H、235H 独立观测节点、UM870 转 PostgreSQL 数据中枢、双 Studio 按 A/B 分工、W0-W5 阶段论）。

经 grilling 三轮共识，本 plan 定位：**审计 + 路线图合体** —— 卷一为现状深度审计（V6.0 W0 审计的先导基线），卷二为现状舰队 → V6.0 建设期的**桥梁运维路线图**（防止建设期失火 + 观测先行为 W1 的 235H 铺路）。

## 共识决策记录（grilling 三轮）

| # | 决策点 | 结论 |
|---|---|---|
| 1 | 运维愿景 | "八可"：可控/可观测/可进化/可自愈/可迭代/可管理/可动态/可扩展 |
| 2 | 备份 | **押后**（V6.0 W1+ 五层存储统一设计），本次只记录现状不立项 |
| 3 | 安全暴露面 | 批量收口，**排期分批**执行（LAN 绑定改动会短重启服务） |
| 4 | 知识沉淀 | fleet-ops docs 集中（扩充 RECOVERY-PLAYBOOK + 新建运维文档） |
| 5 | 大架构 | V6.0 蓝图为纲（用户已有完整方案） |
| 6 | 本 plan | 审计+路线图合体；V6.0 文本归档进 fleet-ops docs 作上游基准 |
| 7 | 八可首批 | **观测先行**：日报 + ntfy 推送分级（watchdog 骨架已在位） |

## V6.0 锚点摘要（路线图的上游约束）

- 硬件换血：M4 Pro 迁单位做控制面主节点、三台 285H（生产/数据/预发恢复）、**235H 独立观测节点（Fleet-Ops 未来宿主）**、UM870 → 结构化数据主节点（PG/pgvector ×3 VM）、i9 保留编译（Intel 13/14 代需 BIOS/微码检查）、8 台老 mini = Bot 池、家庭 M6 轻自治
- 双 Studio 按**实测内存**定 A/B：A=记忆知识计算（MOS/GBrain/Embedding），B=主力推理（AetherForge/omlxc）——不按现有命名
- W0 = 只读审计（资产/权威基线冻结，输出 VERIFIED/UNKNOWN/CONFLICT）；W1-W5 分波建设
- P0 风险：M4 Pro 控制面单点（须可恢复）、双 Studio 防封闭孤岛、UM870 防新单点（WAL/异机副本）
- **桥梁原则：过渡期运维不得加深任何机器的"不可迁移职责"**（中枢=逻辑能力≠物理机）

## 卷一：现状深度审计（V6.0 W0 先导基线）

> 数据来源：三日治理全程实测记录 + 三个只读侦查 agent（状态巡检/备份全景/安全到期）。
> 状态：**[待填 — agent 数据回来后补全]**

### 1.1 四台主力治理档案（已有实测结论）
- MBP（infer-01）：3 Daemon / 心跳链治本（锁退役）/ 遗留 v6-3425 pf、swap 95% 陈年
- mini（control-01）：5 Daemon / system 域 interval 复活 / 遗留 gui 域 launchd 怪病根因、ntfy 手机端
- studio-01（.103）：9 Daemon（含 magpie-gw 转正）/ 遗留 en0 v4 接口故障（现场重启修）
- unit-studio-01（.112）：5 Daemon / oMLX 冷加载验证中
- 详见 work-agent/docs/2026-11-08-FLEET-REFRESH-RETROSPECTIVE.md（事实层）

### 1.2 状态巡检表（fleet-status 已交卷，2026-11-08 21:1x 实测）

| 机器 | 磁盘 | swap | 内存 free | 系统 | uptime/load | brew 落后 |
|---|---|---|---|---|---|---|
| MBP | Data 54%；Model **67%**（全舰队最高单卷） | 0 | 56%（128G） | 27.2 | 1d / 3.18 | 15 |
| mini (T0) | Data **62%** | **1.74G/3.07G（56%）** | 69%（24G） | **27.0（最老）** | 3d8h / 1.98 | 4 |
| studio-home | Data 16%；SHAREDMODEL 45% | 0 | 95%（64G） | 27.0.1 | 1d14h / 1.46 | **44** |
| unit-studio | Data 11%；**Model 盘 3%（27G/931G）** | 0 | 67%（64G） | 27.2 | 3d10h / 1.59 | **39** |

**异常与对账**：
1. 🟡 **mini swap 持续积累**：重启后 3 天积 1.7G——推翻"陈年堆积"旧解释，T0 中枢 24G 扛三 writer 角色属**结构性内存偏紧**（中期收敛服务或认命；V6.0 W1 中枢迁移时一并解）
2. 🟡 **unit-studio Model 盘 3% vs '推理主力'登记**——**角色错位**（模型或在系统盘或未落盘），标注 CONFLICT 供 V6.0 双 Studio A/B 重定位审计
3. 🔵 brew 落后面：studio-home 44 / unit-studio 39（第三批基线统一时处理）
4. 🔵 macOS 三版本碎片（27.0/27.0.1/27.2），T0 mini 反而最老
5. 📋 巡检口径坑（后续自动化必带）：远端 brew 需 `HOMEBREW_NO_AUTO_UPDATE=1`（unit-studio 不带会卡 5min+）；MBP 的 df 是 duf 别名须 `/bin/df`

### 1.3 备份覆盖矩阵 + 单点数据清单（backup-audit 已交卷，2026-11-08 实测）

**核心结论：最脆的不是"没有备份"，而是三大已有备份层正在静默失败。**

| 资产 | 真实备份现状 | 新鲜度 |
|---|---|---|
| git 面（fleet-ops/omostation/work-agent/dotfiles） | GitHub 私库 | ✅ 最新鲜，唯一真异地层 |
| mini omostation 数据面（event-ledger/cards.db/kos-index，非 git） | 唯一异机副本 = MBP cold-backup | ⚠️ **30 天前**（10-10），drill 脚本无常态调度 |
| studio work-agent 配置 | mini 03:30 归档 ×27 + SHA256 | ✅ 11-08 新鲜；`restore_drill: NOT_RUN` |
| **conf 快照（dotfiles/clash/ssh/凭据）** | 双机互备 + NAS 第三层 | 🔴 **MBP 停 11-03、mini 停 10-30（调度入口消失=launchd 静默死同款）；NAS 11-07 三路 401 从未成功** |
| MBP fleet-ops sqlite | 每半小时快照 | ✅ 但源库+快照同机共存 |
| magpie | 活库 MBP 镜像 | ⚠️ 140 份历史快照仅存 mini |
| um870 VM 101/102 | vzdump 双 job | ⚠️ **backup-hdd 实为同块 LVM 子目录=假冗余**；真异机仅 MBP 镜像（RPO 24h） |
| **bot-05（role=backup）** | Docker PBS | 🔴 **空壳：job/namespace/备份组全空** |
| Time Machine | 仅 MBP（本地盘同机灾难同灭） | mini/双 studio 全未配置 |
| studio 模型盘 850G | 无备份 | 可重下，非硬单点 |

**单点清单（丢即没）**：mini omostation 数据面 / MBP sqlite 源+快照同机 / conf 链可用副本=11-03 / magpie 历史仅 mini / um870 同盘假冗余 / bot-05 名不副实。

**恢复演练**：VMID 199 PBS 还原（10-21 一次性）✓、mini Docker 迁移 ✓；work-agent 归档 NOT_RUN；"90 天提醒永久空转"=制度假绿。

**与决策 #2 的张力**：用户裁定"新建备份押后等 V6.0 五层存储"；但**已有层静默失败属"修旧止血"而非"建新"**（conf 快照含 ssh/凭据，是灾备最后钥匙，停更 5 天）——处置归属见 Round 4 决策。

### 1.4 暴露面分级 + 到期日历 + 凭据单点（security-expiry 已交卷，13 台实测）

**暴露面分级**：
- 🔴 **aly**：fail2ban 未装（单日暴破 1085 的待办未完成）+ 443/8444 全开——公网代理机最脆一环
- 🔴 **CF dns_cf API token 四处散布**（bj-aly / tencent-sh / aly / tencent-light 各一份 acme 凭据）——**任一 VPS 失守可改 fshwjw.top 全部 DNS**（derp 三节点域名 + vmess 域名全在手上）
- 🟡 MBP/mini magpie `*:3425` v6 双确认（MBP pf 挡板在档未上；mini 同款待评估）
- 🟡 lab 三台 fail2ban 全空（纯公钥认证，风险可接受，第二批顺手）
- ✅ 12 月三证书（derp/derp-bj/derp-light）acme.sh 自动续**全部核实有效**
- 📋 fleet.yaml 的 tencent-sv 服务记录过时（实测仅 8443 reality，443/vmess 已无）——真源数据修正项

**到期日历**（OPERATIONS-CALENDAR.md 素材）：
| 时间 | 事项 |
|---|---|
| 每月 23 日 | bwg2 KiwiVM 重置（known_hosts 重种 + config 同步，drift_check 提示） |
| 2026-12 | **tencent-light-01 到期撤收**（清单已备：vantages/watchdog/ACL 903/DNS/acme cron）+ **建议补两条**：CF dns_cf key 回收、看门狗降级单点预案（撤后外部看门狗仅剩 tencent-sv） |
| UNKNOWN | fshwjw.top 域名注册到期、tencent-sv/sh 实例到期、github token 存放位置、bwg3 reset_day——W0 审计补全 |

**凭据单点**：CF token ×4（上述）、ntfy push-url（tencent-sv 本地）、KiwiVM 凭据、github token（位置 UNKNOWN）。

### 1.5 服务权威映射（Task/Writer/数据所有权，W0 精神简版）
- mini = magpie-library / magpie-providers / fleet-ops-state 三 writer（hosts.toml 登记）+ T0 中枢——**V6.0 判决"中枢=逻辑能力≠物理机"的首要解耦对象**
- MBP = sqlite-scheduled 备份 writer；studio-home = work-agent 托管 + oMLX/magpie-gw 服务面；unit-studio = code-server/oMLX 服务面
- CONFLICT 项：unit-studio Model 盘 3% vs 推理主力登记（1.2 异常#2）；tencent-sv 服务记录 vs 实测（1.4）
- UNKNOWN 项：四项到期/凭据位置（1.4）

### 1.5 服务权威映射（Task/Writer/数据所有权）— [待填: 结合 hosts.toml writer_of + agent 数据]

## 卷二：过渡期运维路线图

### 原则
1. 桥梁定位：一切工作服务于"现状稳定 + 为 V6.0 准备"，不新建与 W1-W5 冲突的机制
2. 观测先行：先看见，再自愈，再自动化（八可的生长次序）
3. 知识进 fleet-ops docs，单一真源

### 第一批（观测先行 + 修旧止血 — 建议立即）
1. **V6.0 归档**：方案文本落 fleet-ops/docs/ARCHITECTURE-V6.md（上游基准，路线图引用）
2. **到期日历**：fleet-ops/docs/OPERATIONS-CALENDAR.md —— tencent-light-01 12月撤收、bwg2 每月23日、LE 证书 ×3、域名——从 security-expiry agent 数据生成；接入 daily-report 每日 ntfy 摘要（到期 <14天 高亮）
3. **日报升级**：daily-report 增加分节（水位/活跃告警/到期/心跳全景）→ ntfy 每早推送（渠道已验证 HTTP 200）
4. **修旧止血 ×3**（Round 4 决策：已有防线装死，修不建）：
   - conf 互备复活：找到 conf-backup.sh 消失的调度入口 → 重挂 + **直接 Daemon 化**（同款 launchd 静默病，不进 gui 域）
   - NAS rclone 401：凭据修复（绿联 NAS 端重发 token / 更新 ~/.local/etc 凭据），修后手动跑一次验证三路
   - bot-05 PBS：二选一——补 job 配置（把 um870 的 vzdump 第二目标真指过去）或**诚实降级**（hosts.toml role 从 backup 改 worker + notes 记空壳事实，等 V6.0 五层存储重新设计）
5. **ntfy 手机端确认收尾**（用户确认订阅 topic）

### 第二批（安全分批收口 — 排期）
1. **aly fail2ban + 暴破面**（audit 实锤的公网最脆一环，优先级提至第二批之首）
2. **CF dns_cf token 收敛**：四份散布凭据 → 单一受限 token（只授权 _acme-challenge.* 的 DNS-01）或集中到最少机器持有；配合 tencent-light-01 撤收时回收其 key
3. LAN 绑定收口：unit-studio code-server 3000 → 127.0.0.1（经 TS 访问）、oMLX 8000 保留 LAN（推理本意）或按需收
4. MBP magpie 3425 v6 暴露 → pf 挡板（命令已在档，用户执行）或 magpie 应用内改 localhost；mini 3425 同款评估
5. lab fail2ban 补齐（bot-01..08/um870/compute-i9 按需，root 通道已验证）
6. mini gui 域 launchd 怪病：下次维护窗口重启 mini 验证开机自愈（顺便验证 Daemon 全家开机即满血）
7. 真源修正：fleet.yaml 的 tencent-sv 服务记录对齐实测（8443 reality only）

### 第三批（可管理基线 — 轻量）
1. 四台 brew bundle 均质化（macos/Brewfile.common 已有，补 studio 两台）
2. en0 v4 修复（studio-01 现场重启时顺带）
3. fleet-ops gui 域残留 agent 清理（mini/MBP 已清，确认无回归）

### 挂起（等 V6.0）
- 备份体系（五层存储 W1+）、数据迁移、UM870 PG 改造、235H 观测迁移、双 Studio A/B 重定位
- 过渡期新增运维机制一律标注"迁移时丢弃"或"可迁移到 235H"

## Verification

1. 卷一审计表全部条目带 VERIFIED/UNKNOWN/CONFLICT 标注（W0 精神），数据来自实测命令输出
2. 第一批落地后：daily-report 次日早报实际到达 ntfy（用户手机确认）
3. 到期日历与 hosts.toml/fleet.yaml 的到期字段交叉核对无遗漏
4. 第二批每项收口后：对应端口/绑定 lsof 复验 + 服务功能回归（code-server 可访问/推理可调用）
5. 路线图所有条目标注与 V6.0 W 波次的对应关系（不冲突证明）
