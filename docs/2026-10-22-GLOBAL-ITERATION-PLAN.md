# 个人数字大脑 · 全景迭代与优化方案（v2）

**日期：** 2026-10-22 ｜ **起草：** 基础设施 Agent（mini 本机）｜ **状态：** 提案（**未写入任何台账 done，未派生 bet**）
**适用范围：** `work-agent`（AI 基建）· `local-ops`（本机运行时）· `home-agent`（家庭域）· `omostation`（大脑）· `~/Documents`（知识）
**上游依据：** `~/Workspace/docs/plans/2026-08-25-y1-value-loop-phase.md`（织星中段蓝图）、`~/Workspace/.omo/_knowledge/decisions/`（429 条决策）、本仓 `docs/ROADMAP.md`（七域 SSOT）/ `docs/DOC-LAYERS.md` / `.omo/plans/2026-10-19-landing-plan.md`

> **本文件自己的防复发条款**（抄自蓝图 §10）：
> 「拍板前不把本文写入台账 done，不派生 12 条新 bet。若开 bet，只开能对上日历验收问题的项，**总数仍宜 ≤ 5**。」
> 本文遵守此条款：**它是一份提案与诊断，不是一份新的治理资产**。下文 §6 只给 5 个候选 bet，且需你当次授权后才开。

> **v2 变更说明**：v1 基于「大脑 + 四仓边界」两份勘查。v2 并入**记忆/知识层**与**算力/硬件舰队**两份独立勘查（共 4 份只读勘查），并对关键断言逐条复核。v2 新增：**S8–S10 三个症状**、**第 6 条不变量（待你点头）**、**三个新 SSOT 收口**、**W0-6/W0-7/W0-8 三项止血动作**、**记忆侧与算力侧读数**。v1 的判断无一被推翻，但**记忆层与算力层的结论改变了两处排序**：W1 的执行面从「建设」降级为「接线」，W0 增加一项有即时风险的动作。

---

## 0. 一句话

**你已经造出了一套罕见的、架构正确、治理完备的「数字大脑」；它现在的问题不是缺能力，而是**没有任何一个部件在**默认配置**下**真的为你在跑**。大脑侧 11 个门禁 8 个红、0 个 agent cell、0 个持久角色；记忆侧 25 万原始件加工成 438 篇（**加工率 0.2%**）、统一召回入口是**四个并列 MCP**；算力侧 20 核/80 GiB 的 bot 池 load 0.00、43 个模型的目录 RSS 94MB、mini 的 24 GiB 内存只剩 135 MiB 空闲（已 swap 4.6 GB）。

**本方案的主张只有一条：先打通一条真实闭环（环 I），再谈扩能力。** 其余九个角度（模型 / agent / 记忆 / 算力 / 集群 / 任务 / 规划 / 目标 / 愿景）都是为这一条服务的子系统，不单独优化。

---

### 0.1 一页底片：九个角度，同一批实测读数（**2026-10-23 二次刷新，§5.29**）

> 这一页是给「还没完全想清楚」的你准备的：**九个角度各一句读数**，然后**收敛成三件事**。
> 数字全部来自**12 个只读探针**（§5.1–§5.29 逐项留痕；§4 九角度由 12 个探针覆盖 ——
> `curation_candidates` 同时服务 §4.6 与 §4.7、`agent_cell_probe` 同时服务 §4.2 与 §4.7），
> **同一台机器（mini）同一批跑出**，**可复跑**（每个角度的命令见 §5 对应小节；
> **全量重算 ≈ 24.2 秒**，加 fleet 形态（SSH 到 MBP 实测）**≈ 27 秒**）。
>
> ⚠ **这一页会腐，而且腐得最慢** —— §5.x 每一波都留痕，**只有这一页**是给人整页读的。
> **2026-10-23 实测它落后了 8 处探针数声明 ＋ 6 行追不到出处**（§5.29）⇒
> 现在有机器检查它（`plan_coverage_probe` 的「§0.1 一页底片」段）。

| 角度 | 一句话读数（实测） | 判定 |
|---|---|---|
| **§4.1 模型** | **§5.15 / §5.19** —— 双网关**共用一把 key**（`SHARED`，安全项）· 路由表 **28 模型 / 33 落点 / 6 后端端点**，实测 **6/6 全部 READ ⇒ 端点层可连率 100%** · **落点层 19/33 = 57.6%**（**9 装了没加载 ＋ 1 名字近似 ＋ 4 压根没有**）· 反向缺口 **160 条有货没落点** · 端点实况 **97 个模型名 / 80 个跨机同名 / 5 个模型多落点** | 「端点活着」≠「**它供得上路由表要的模型**」；唯一 100% 健康的是 **omlx_app（8/8）** |
| **§4.2 Agent** | **§5.22** —— `agent_cells` / `persistent_roles` = **`UNREADABLE`（不是 0）** · `semantic_lifecycle` = `EMPTY` · **「真在跑的 agent cell」= 0**（写方 `cell_states.json` **存在且为空对象** ⇒ **真 0**，不是未知）· 读方那 1 个 cell ＋ 2 条 role **全是冒烟产物**（`agent-cell-smoke-*`，receipt `value_claim: NOT_PROVEN`）· 写方 `memory-network/` 是**单元测试写进生产状态目录的** | 读数产物**过期**（机制活着，读数死了）＋ **看着有东西、实际是 0**（§5.22） |
| **§4.3 记忆** | **§5.20 / §5.24** —— 台账 70 条路径 · 本机**存在 38（57.6%）** · 声明 **44.2 GB** / 实测 **5.7 GB（12.8%）** · 单位域 **20.5 GB / 19,679 文件**落在个人检索层覆盖内 · **默认 env 下的真实召回执行 = 0 次**（观测文件不存在 ⇒ **实测 0，不是未知**）· **开关没人设 / 排程没有 / 包不在默认解释器上** · ⚠ **索引链是「同一个病」的第四例**：**mini 上是空壳**（`~/.kos` 73 KB、**连 `documents` 表都没有 ⇒ 0 篇**、37 个实体全是 `bos://` 注册），**MBP 上却是 29,682 篇** —— **同一路径两个世界**；**两处索引并存互不一致**（29,682 vs 13,588 篇、差 8 天）⇒ **「哪份是权威」从没定过**；**三处索引声明里两个不存在**；`kos-index.yaml` 自称 `schedule: manual` ＋ `bridge.status: provisioned`（**Agora 尚未实现聚合**） | 台账**跨机失真**（采样机＝MBP）＋ **单位域边界未闭** ＋ **记忆侧默认可执行性实测为 0** ＋ **两端交集也是 0**（源在、中间件不在、内容空、执行 0） |
| **§4.4 算力** | **§5.16** —— 能力表**不是三处是五处** · 声明 23 台 · **16 台只在一处出现** · 授权面 **12 可测 / 11 不测** · 声明矛盾 **0 处** | 「能用」≠「已授权」；**差集才是真缺口** |
| **§4.5 集群 bot** | **§5.14 / §5.28** —— 5 台声明 · **4 台在听 / 1 台拒绝** · **工单总数实测真的是 0**（`rejected:0` ⇒ **从未被 POST 过**，不是「发了被拒」）· 派工目标里 **0 个 bot** · 声明↔实物 **DRIFT 1 / UNDECIDED 1** · ⚠ **派工端其实早就在跑**（`scripts/daily_jobs.sh` ＋ MBP 的 launchd）—— **缺的不是派工端，是目标与 bot 的身份** · **全工作区零个 `lb-task` 客户端**（扫 **9,999** 个代码文件；找到的 `dispatcher.py` 讲的是 **compute_mesh，与 `lb-task` 不是同一个协议**）· **身份 `PAIRED`，但舰队 5 台 ⇒ worker token 缺口 3**（且那 2 个是 VM 的、**bot 一台都没有**）· 协议层**拒收** `unit-restricted`/`home-private` ⇒ **bot 池实际只能接 `public`** | 算力买了，**派工端不缺、接线缺**；⚠ **接 bot 进目标清单有 5 个真实前置**（token 配对 / bot-05 登录 ＋ 散热 / `data_class` 边界 / **目标是写死常量** / 派工端必须在 MBP） |
| **§4.6 任务** | **§5.11 / §5.23** —— 可见卡 **408** / 唯一 id **392**（**7 个 id 重复**）· 最新 mtime **35 天前** · SSOT **只有 2 行** ⇒ **孤儿 392** · **两侧都无调度** · ⚠ **周回顾选的 10 张卡，裁决写方一张也看不到**（读 md 视图 vs 写 SQLite SSOT，**交集 = 0**）⇒ **裁决这一步现在必然失败** | 燃料**本身是坏的**；且**读的卡与写的卡不是同一批**（§5.23） |
| **§4.7 规划** | **§5.7 / §5.26** —— 选取规则：14 天候选 **108** 条，**文档燃料 0**（全是管道自己的产物）· 单位域 505 / 家庭域 13 **已被正确排除** · ⚠ **规划层本身是坏的**：**日历 = 蓝图里一张 markdown 表**（蓝图自标 `DESYNCED`）· 三个读数**只有一个是活的**（`ONE_LIVE_TWO_STATIC`：台账 544/534 vs 快照 441/438，**互相矛盾**）· **日历还没到的 Y1Q2–Y1Q4 共 355 条已被记成 done**（时间作弊）· **台账机读出口 `list --json` 必崩**（364 条 `done_at` 是 date）· **入口页停更 31 天**，根因两层：**写的是别的文件** ＋ **cron 解释器 3.9.6 < 需要 3.11** | 规则会让**主环自转**；⚠ **日历表自带「唯一验收问题」列，而三个读数没有一个在回答它** |
| **§4.8 目标 / 愿景** | **§5.17 / §5.18 / §5.21 / §5.25** —— 北极星 **6 处声明一致（0 漂移）** · 环 I **NOT_ESTABLISHED**（产出 8 → 本人裁决 **0** → 据裁决改进 **0**）· 候选仪表 **4 个，只有 1 个读的是真实 schema**（设计文档点名的那个恰好坏的）· **权威口径「合格个人 episode」= 0 / 门槛 30**（Decision 3 · **Evidence 0** · Outcome 2）· **那 2 条 `Outcome.Human.v1` 一条都不是人做的**（**通过判据 0 条**）· ⚠ **「合格」的真正判据是规范链 12 段 —— 台账里一段都没有**（`CANONICAL_CHAIN_EMPTY`）⇒ **§5.18 那个「决策 3 条」按规范链算是 0 条** · 快照链 **47 天没动、无调度** · value 轴 **363 未证 / 29 已证（7.4%）** | **判据在，读数链路断**；⚠ **数一下 `event_type` 会得到「本人裁决 2 次」这个错误结论**；⚠ **「合格」有两个都对的口径**（legacy 3 条 vs 规范链 0 条）—— **差别不在数，在定义** |
| **§4.9 治理** | **§5.13 / §5.27** —— 九角度 **9/9** 都有探针 · **12 个探针全部登记**且**全部自带合同测试** · 声明项数 / 退出码 / 引用 **0 处不符** · ⚠ **但环 II 的闭合标志「通道数下降」今天算不出来**：声明的 `38 launchd + 812 bin + 9 调度器` 里 **launchd 可复现（38）**，**bin 与调度器在任何口径下都对不上**（全部文件 **2003** · py/sh **924** · 带可执行位 **610**；crontab **35** · launchd 带调度 **25**）⇒ 判定 **`NOT_REPRODUCIBLE`** · 且 **60 条排程条目里 6 条静态不可达**（cron 裸 `python3` = **3.9.6** < 需要 **3.11**）| ⚠ **治理侧不是「已闭合」，是「悬着」** —— 判据不可机检 ⇒ **环 II 既不会被判达成、也不会被判未达成**；⚠ **「通道数」数的是条目不是活通道** —— 可被「选口径」满足 |

#### 九个角度收敛成**三件事**（不是九件）

九个角度**不是九件事**。摆在一起只有**三个断点**，而它们**串在同一条链上**：

1. **没有一次「真实裁决」。** §4.6 燃料坏（392 张孤儿 ＋ 两侧无调度）→ §4.7 采到的全是自己的产物
   （文档燃料 0）→ §4.8 即便产出，**本人裁决 0 条**、据裁决改进 0 条 ⇒ **合格记录 0**。
   三段的共同点是：**不是「没有能力」，是「没人 / 没有调度让它非 0」**。
2. **算力买了，但接线缺。**（**2026-10-23 订正**：原写「**没有派工端**」—— §5.28 查清
   **派工端早就在跑**，缺的是**目标与 bot 的身份**。）
   §4.5 bot 池 4 台在听却**工单 0**、派工目标 **0 个 bot**、**worker token 缺口 3**、
   **全工作区零个 `lb-task` 客户端**；§4.1 双网关**共用一把 key**；
   §4.4 能力表 5 处声明、**16 台只在一处出现**。
   ⇒ 这批资源**现在是纯成本**（bot 20 核 / 80 GiB load 0.00–0.16 ＋ 8 台云近零负载）。
3. **读数链路本身在腐，而且不止读数。** §4.2 agent cell 读数**过期到读不到**；
   §4.3 记忆台账**跨机失真**；§4.8 闭合标志的仪表**与台账 schema 对不上**；
   §4.6 卡片审计**找不到库**；§4.7 **日历是一张 markdown 表、入口页写错了文件**；
   §4.9 **环 II 的闭合标志口径根本不可复现** ⇒ 判据算不出来，**环 II 悬着**。
   ⇒ 治理侧 9/9 有探针 ≠ 治理侧闭合：**被治理的那些读数与判据本身是坏的** ——
   这是同一个病的第 N 次复发。

#### 于是：只做这三件（对应 §6 的 bet，而不是 9 个角度各修一点）

| # | 动作 | 解开哪些角度 | 对应 bet / 需你点头 |
|---|---|---|---|
| **①** | **接通一次真实裁决链**：回灌卡片 SSOT → 补发布/创建两侧调度 → 一周一次真实裁决 → 回执落库 | §4.6 §4.7 §4.8 | **B4** ＋ #18 / #19 / #20 |
| **②** | **给 bot 池接一个派工目标**：现役派工端**已在跑** ⇒ 只需**补目标与身份**（造 token ＋ 配对）；先接 1 台、只跑只读任务（**物理处置先行**） | §4.5 §4.4 §4.1 | **B5** ＋ #22 ＋ #32 |
| **③** | **修读数链与判据，不是加读数**：仪表对齐 `event_log` schema ＋ 补周采纳快照调度 ＋ 台账标采样主机 ＋ agent cell 读数恢复新鲜 ＋ **规划层的日历/入口修成活的** ＋ **「通道数」口径定死** | §4.2 §4.3 §4.7 §4.8 §4.9 | **B1 + B3** ＋ #24 ＋ #30 ＋ #31 ＋ W0-5 窗口 |

> **B2（通道收敛）不在这三件里** —— 它是**清单**，不是**解锁**：
> 通道数下降是环 II 的**结果**，不是环 I 的**前提**。见 §6 的排序订正。

> **教训（第二十例）**：**判据问的是 A，给的数字却是 B。**
> §4.9 的「默认可执行率」判据问「**路由表**里声明的端点，实际端口可连的比例」，
> 括号里给的却是「omlx 声明 33 条，活 1 条」—— 那个 33 是 **mini oMLX 的 per-model 端口**
> （8081–8194 段），**不是路由表的端点数**。
> **两个数都是真的，但它们不是同一个量**（实测：路由表 **6 个后端端点、6/6 全部 READ ⇒ 100% 可连**）。
> ⇒ 这条错误**藏在方案自己的度量定义里**，靠探针互相咬合才暴露出来。
>
> ⚠ **2026-10-23 再订正（§5.19）**：「6/6 全部 READ ⇒ 100% 可连」这句话**只对端点层成立** ——
> 逐条核对 33 条落点后，**落点层只有 19/33 = 57.6%** 现在真能服务。
> **同一个教训的第二个实例**：不只要说清「量的口径」和「数的来源」，还要说清「**判的是哪一层**」。
>
> **推广规则的第十五版**：**写判据时，把「量的口径」和「数的来源」写在同一句话里。**
> 判据里的名词，必须能在数字的来源里找到**同名同物的对象**；
> 找不到 ⇒ 那就是两个量，**再准的数也是答错题**。
> —— 反向用法同样成立：**核对任何一条读数，先确认「这个数是哪个量的数」**，
> 再看它大不大（§4.9 的「1/33」听起来像 3%，实测端点层是 100%）。

---

## 1. 诊断：同一个病，十个症状

> 你的系统里没有十个独立问题。**十个症状同源**：*声明（declaration）与执行（execution）之间的缝隙，从未被当作验收对象*。
> 你的大脑已经给它起过名字 —— ADR-0464「声明已达但执行未达：三类治理盲区」。

| # | 症状 | 证据（`[已验证]`，来源见 §11） | 所属 |
|---|---|---|---|
| **S1** | 大脑门禁 11 个 8 个红；`agent_cells` **0** 个；`persistent_roles` **0** 个且 `integrity_ok=false`；`semantic_lifecycle` = **EMPTY**，`latest_run_id=null` | `~/Workspace/runtime/dashboard/agent-brief.json` → `health` | 大脑 |
| **S2** | bet 台账 438/441 done（另一口径 534/544 done），而目标覆盖里 **`BUSINESS_VALUE = NOT_PROVEN`**；`ORCA_R0`/`MULTICA_AS0`/`RUFLO_RF0` = `NOT_ADMITTED` | `bin/plan/bet-ledger.py status` ＋ agent-brief `objective_coverage` | 大脑 |
| **S3** | Memory OS 在注册表里 `phase10` 全 done、6 条 `bos://memory/mos/*` 路由齐全、ADR-0372 ACCEPTED，但**生产后端默认关闭**（`MOS_LIVE_KOS=1`/`MOS_LIVE_GBRAIN=1` 是 opt-in，默认 unset）→ 默认 recall 返回 fixture/stub，且当时**调用方无法分辨** | `packages/mos/src/mos/adapters/live_backends.py:5-6`、`observations.py:148` | 大脑 |
| **S4** | ADR-0463 记录的三例同形缺口：**契约/校验已在代码里定义并被测试覆盖，但生产路径从不提供该值** | `.omo/_knowledge/decisions/0463-contract-without-production-producer.md` | 大脑 |
| **S5** | fleet 侧 5/5 bot 全在线却**无派发方**；work-agent 61 个候选任务**全 planned** | `docs/ROADMAP.md:12` ＋ `.omo/task-pool.json` ＋ `tasks/PROGRESS.md` | 舰队 |
| **S6** | 模型接入**三路并行、无 SSOT**：声明层 `bos://compute/aetherforge/infer`、实现层 `resident/inference_gateway.py`（LM Studio:1234 / Ollama:11434）、路由层 `model_router.py` 自述「卡 aetherforge 未实现」只有 Stub。**v2 补充的更硬证据**：mini 与 MBP 各跑一个 aetherforge 网关（`:4000`）且**共用同一把 API key**，但 `OMLX_MODE` 一个 `legacy` 一个 `shadow` ⇒ **同一个 model id 在两台实例上落到不同物理机** | `capability-providers.yaml:28-33`、`src/omo/model_router.py:3`、`packages/gateway/src/llm_gateway/route_scheduler.py`、本轮双机实测 | 大脑×舰队 |
| **S7** | work-agent 自己的 `AGENTS.md` **运行契约全是幽灵**：4 个 `com.localbrain.*` LaunchAgent、`/tmp/localbrain-*.log`、`um870` SSH 别名、`~/Results/localbrain/` —— **一个都不存在**；`config/assets.json` 与同仓 `ROADMAP.md` 对 bot 池与 NAS 的记载**互相矛盾**（前者 UNKNOWN，后者实测在线）；`.secrets/bot-passwords.txt` 实为「名称 空格 密码」，而 `AGENTS.md` 声明格式是「名称=值」 | `AGENTS.md:41,45-49,90` ＋ `config/assets.json` ＋ 本轮实测 | 舰队 |
| **S8** | **记忆台账跨机失真**：`docs/MEMORY-INVENTORY.md`（2026-10-21）称有 14 套记忆层、`agent-sessions` 38.1 GB、`~/.local/state` 9.64 GB —— 这些**本机一个都不存在**（本机 `~/.funes`/`~/.gbrain`/`orca`/`kilo.db`/`mimocode.db` 全无，`~/.local/state` 仅 272 K）；这些数字**在 MBP 上**（本轮两个独立勘查交叉印证：记忆层勘查与算力勘查各自测出「9.6 GB 实际在 MBP、mini 只有 272 K」）。台账**未标注采样主机** | `docs/MEMORY-INVENTORY.md:30,51,143-145` ＋ 本机 `ls`/`du` ＋ MBP 侧 `du` | 记忆 |
| **S9** | **知识摄入层没有 data_class**：分级规则只落在 worker 任务协议层（`TASK-PROTOCOL.md` §4 拒收 `unit-restricted`/`home-private`），而**记忆 RBAC 只有 role×action、没有域维度**（`memory-rbac.yaml` 对 `data_class`/`unit-restricted` 零命中）；同时 `KOS_L4_ROOT` 默认就是 `~/Documents`、cockpit 的 `L4_DOCUMENTS_ROOT=/Users/xiamingxing/Documents` ⇒ **`@工作文档/卫健委` 16 GB 单位资料正躺在个人检索层的覆盖范围内**；且有一条通向 HF 私有数据集的出境链路（`funes` → `xiamingxing/funes-memory`），其闸门 `funes-secret-check` **只查密钥形态、对 `data_class` 零命中** | `packages/kos/src/kos/_default_workspace_config.py:26`、`~/.claude.json:1226`、`.omo/_truth/registry/memory-rbac.yaml`、`local-ops/bin/funes-push.sh:8,20-22` | 记忆×边界 |
| **S10** | **算力侧的同病**：mini 的 24 GiB 里已用 23 G、空闲 **135 MiB**、swap **4.6 G/6 G**、swapouts 795869 —— 撑爆它的是**与 MBP 完全重复的两个 splash 模型**；而 mini 的 oMLX 声明 33 条端口，8081–8194 实际只有 `:8090` 在听、18 个 `run/*.pid` 全是残留（其中 `mistral-medium-128b.pid`=71719，该 PID 现属 `codex app-server-daemon`）；Studio 的 oMLX 有 **43 个模型目录但 RSS 仅 94 MB**（一个都没驻留）。**「有模型」≠「模型在跑」**，而且按 pid 文件判活会误判 | 本轮双机实测（`vm.swapusage`、`/v1/models`、`lsof`、`ps`） | 算力 |

### 1.1 为什么这十条是同一个病

它们都是**同一句话的变体**：

> **「一个能力在文档/注册表/台账里被声明为可用，但没有任何机制保证它在默认形态下真的执行过一次。」**

S3 是它最纯粹的形态（后端默认关着），S6 是它最贵的形态（路由声明与实现分家，且**同一个模型名在两台网关下指向不同机器**），S7 是它最便宜也最危险的形态（**Agent 照着 AGENTS.md 做必然失败，还会以为已经做过**），S8 是它最阴险的形态（**台账自己跨了机器，却没写明**），S9 是它唯一带**安全后果**的形态（边界只在协议层，记忆层没有，于是单位资料正在被个人检索层摄入）。

### 1.2 你自己已经写好了这件事

| 你的判断 | 出处 | 我们的确认 |
|---|---|---|
| 「编排拓扑 FRAGMENTED，N 套调度器并行，缺唯一 dispatcher」 | 蓝图 §0 | ✅ mini 单机 **38 个 LaunchAgent** ＋ Workspace `bin/` **812 个可执行脚本** ＋ 9 个调度器脚本 ＋ crontab 30+ 条 |
| 「信息形状 WRONG：中段过厚，感知/结果两端空」 | 蓝图 §0 | ✅ 中段（治理资产）极厚：429 条决策、425 份 spec、11 个门禁；两端（信号源、署名产出）空。v2 追加实测：`~/Documents` 60 G / 305,534 文件是**唯一真实信号源**，但加工率 0.2% |
| 「产品形态 UNBUILT IN USE：日常仍是 670 个 bin」 | 蓝图 §0 | ✅ 全部 agent cell = 0，semantic lifecycle = EMPTY |
| 「成熟度分数 NOT THE GOAL：T10 宣称 9.0 为声明领先」 | 蓝图 §0 | ✅ 现场 gate 3/11 通过，value 轴 NOT_PROVEN |
| 「控制动作是**减少通道**（入口、调度器、评分器），让剩下的通道被环 I 充满」 | 蓝图 §6 | ✅ 本方案 §3–§5 全部按这条写 |
| 「M1 职责即产品」 | 蓝图 | ✅ 与 S1 完全一致：0 个 agent cell ＝ 0 个产品 |

**所以：不要新建架构。** 你的分层（eCOS v6 的 5+4+1+1）、你的治理（GaC 门禁、SSOT watcher、三轴证据矩阵）、你的账本（3 年 bet × 三轴证据）**都是对的**，蓝图对愿景/代码分层的判定是 `VALID` / `SOUND`。**唯一要改的是：让它们跑起来，并且只让一条通道跑。**

> **v2 的一个重要降本结论**：你担心的两件最贵的事，其实**比想象的便宜**——
> ① **bot 池不用建**：`lb-task/0.1` 扩展（含 `data_class` 硬拒）**已经部署在 5 台 bot 上**，监听 `:8080`；VM101/102 也都在跑标准 `lb-task/0.1`，`/health` 200。**缺的只是一个派工端。**
> ② **统一召回不用建网关**：`MOS` 的 `routing.py` 已有 8 intent → backend 映射、RRF(k=60, limit=20)、2500 ms 预算。**缺的是接线与 data_class，不是新组件。**
> 这两条把 W1 的执行面与记忆面从「建设」降级为「接线」，是本方案能压进三个波次的前提。

---

## 2. 四项拍板（你的选择，本方案据此展开）

> ⚠️ **透明说明**：以下四项是蓝图 §10 原文列出的「需要主人拍板的四件事」，2026-08-25 写下至今未答。本轮以**问卷超时自动采纳**的方式全部取推荐项（每项第一选项为推荐且安全）。**它们是本方案的工作假设，不是你亲口确认过的结论**，任何一条翻案都会改动 §5–§7 的排序。

| # | 问题 | 本方案采用 | 若翻案会改动什么 |
|---|---|---|---|
| **A1** | 是否接受日历重同步（承认现在在 Plan 的 Y1Q1，不是台账的 Y1Q3） | **接受**：以 Plan 日历为真实进度；台账完成度降级为「工程产出量」 | 全部波次的时间轴；§4.7 规划角度 |
| **A2** | 是否接受 1 dispatcher + N backends | **接受**：OMO Broker 唯一入口；AGE-v2 / resident / BCOS / SEMA / 各 cron / 各 launchd / **aetherforge 双实例 / magpie 三实例** 冻结为后端、投影或仪表 | §3.1 目标架构；§5 W0 的通道收敛清单 |
| **A3** | 主环选哪张卡 | **知识策展 / 周回顾**（吃 `~/Documents`；已有 `document-review` 契约与 scene-card lifecycle gate，样本累积路径最短）。**v2 复核后仍选它，但主环必须先补一段「最小蒸馏通道」**，理由见 §4.3 ⚠ **§5.7 实测后此选项已变**：纳入集 14 天候选**自指 100%、文档燃料 0**，而**记录燃料（`@驾驶舱/CARDS/`）60 天有 461 条** → 真正的选择变成「**以卡片记录为主环**」还是「**先建资料入口再做策展**」，见 §5.7 | §6 第一条闭环的具体内容；§7 记忆层的建设顺序 |
| **A4** | 是否愿意每周打开一次 inbox 做真实裁决 | **愿意**：定为长周期唯一人因锚点 | §5 W1 的验收形态（人因样本是 30 样本门槛的唯一来源） |

---

## 3. 目标架构：一个大脑、一个入口、一份事实、三层记忆

```
┌────────────────────────────────────────────────────────────────────────────┐
│  主人：意图 · 裁决 · 每周一次真实签字（唯一人因）                             │
└───────────────┬────────────────────────────────────────────────────────────┘
                │ ① 感知端（信号源已存在：~/Documents 60G，但加工率 0.2%）
                ▼
┌────────────────────────────────────────────────────────────────────────────┐
│  唯一入口：OMO Broker（唯一 dispatcher）                                      │
│  · 只此一个入口；其余全部降级为 backend / projection / instrument           │
│  · 受理 → 立项 → 占位 → 执行 → 校验 → 采纳 → 落账（一条链，不七条）          │
│  · 派工端必须落在「能到达单位网」的那台机器 = MBP（mini 无 192.168.77.0/24 路径）│
└───┬──────────────┬──────────────┬──────────────┬─────────────┬───────────┘
    │              │              │              │             │
    ▼              ▼              ▼              ▼             ▼
┌────────┐  ┌──────────┐  ┌──────────┐  ┌───────────┐  ┌──────────────┐
│ 模型面 │  │ 记忆面    │  │ 算力面    │  │ 执行面     │  │ 结果面        │
│ 单一网关│  │ 单一路由  │  │ 单一节点表 │  │ worker 协议 │  │ 署名产出      │
│单一 key│  │ 存储/加工 │  │ 能力声明  │  │ lb-task    │  │ + 裁决        │
│ (已就绪)│  │ /编排+分级│  │ + 占用    │  │ 0.1 (已部署)│  │ + 价值证据    │
└────────┘  └──────────┘  └──────────┘  └───────────┘  └──────────────┘
```

### 3.1 不变量（既有五条不破坏 + 一条待你点头）

1. **登记 ≠ 采集授权** —— `config/assets.json`（home+cloud）与 `scripts/ops_engine/config/ops_config.json`（work_lab）**不合并**（`docs/DOC-LAYERS.md` §4.4 已裁）。
2. **单位域事实不自动进家庭域管道** —— 两域裁决路径各归各的 L1 台账，不做自动同步。
3. **只读报告器不获得写能力** —— 密钥扫描/清单类工具保持只读、可进 CI；`secretctl`/Keychain 写路径与它分开。
4. **家庭域授权独立于单位实验网** —— `home-agent` 不并入 work-agent/local-ops。
5. **`config/ports.json` 不并入 omostation `port-registry.yaml`** —— 该裁决已由 `DOC-LAYERS.md` §4.3 做出且正确。

> **建议新增第 6 条（需你点头才生效）**：
> **「知识摄入与索引必须带 data_class；单位域资料默认不进个人检索层与个人记忆体。」**
> 说明：这**不是推翻**第 ② 条，而是把第 ② 条从「资产/采集管道层」延伸到「知识摄入层」。理由是 S9 的实测：单位资料 16 GB 已经躺在 `~/Documents` 内，而 KOS 默认根就是 `~/Documents`、cockpit 的 `L4_DOCUMENTS_ROOT` 也指向它，记忆 RBAC 又没有域维度 —— 边界在记忆层**没有落点**。若你不同意第 6 条，则 S9 必须在 §8 负向清单里被显式接受为「已知且接受的风险」。

### 3.2 六个 SSOT 收口（不是「统一成一张表」，是「每份事实只留一个可写点」）

| 事实 | 现状（副本数 / 分裂面） | 收口后 | 动作 |
|---|---|---|---|
| 资产与可达性 | `assets.json`（23 条，8 条 specs 空、7 条 `observed_at` 为 null、**全表超过 24 h TTL**）＋ `ROADMAP.md`（实测）＋ `ops_config.json`（采集清单）＋ home-agent `reports/`；**5 台 bot 已登记在 `ops_config.json` 的 `bots_fleet`（单位域只读采集清单）** —— 不是缺失；而 `assets.json` 的 `intel-mini-01..05` 是**家庭域待接入候选**，与 bot 池是否同一批设备**未确认** | **注册表 = 声明态**（`assets.json` 补 `observed_at`/specs）；**ROADMAP 只写完成度 + 引用注册表**（不再重复登记规格）；采集清单保持独立 | 补观测值 + 修引用方向（`assets.json` 曾把权威指回 ROADMAP，形成循环引用） |
| 端口 | `ports.json`（12）＋ `port-registry.yaml`（omostation 域内）＋ `services.yaml`（local-ops） | **不合并**；但 work-agent 的 `ports.json` 须补**重叠项消歧列**（8088/8000/9290/9222/4000 三处重叠） | 消歧表落地即可 |
| 密钥 | `registry.yaml`（唯一权威）＋ 固化进 Markdown 的轮换清单（会静默过期）＋ dotfiles 明文 ＋ **`.secrets/bot-passwords.txt` 明文 5 台 bot 密码** ＋ **`AETHERFORGE_API_KEY` 双机共用且明文在 `magpie/providers.json`** ＋ **PVE API Token 已 401 失效** | **登记表唯一可写**；轮换清单**每次动态重算**（已有 `scripts/secret_rotation_checklist.py`），Markdown 只作快照并标注生成时间 | 快照加 `generated_at` ＋ 指纹校验；dotfiles/双机共用 key/PVE token 并入统一轮换清单 |
| **模型网关与端点**（v2 新增） | aetherforge **×2**（mini + MBP，**同一把 key**，`OMLX_MODE` 分别 `legacy`/`shadow`）＋ magpie **×3**（mini/MBP/Studio `:3425`，且 mini 的 `studio-m5max` 指向 Studio 的 `:3425` ⇒ 嵌套两层）＋ oMLX **×3**（mini 全死）＋ LM Studio **×4** | **一个网关宿主 + 一把一机一 key**；magpie 单层（去掉 mini→Studio 嵌套）；oMLX 只保留活着的那套 | 定唯一网关宿主；**换 key**；解嵌套；清僵尸 pid |
| **记忆召回入口**（v2 新增） | 四个记忆 MCP 并列（`~/.claude.json` 同时注册 `kos`/`gbrain`/`cockpit`/`funes`）；`funes` 与 `~/Workspace/projects` **零代码集成**；`memory-recall` skill frontmatter 自相矛盾（`status: active` + `lifecycle: history` + `type: ssot`）且**未注册进 `~/.claude.json`** | **单一路由入口**（复用 MOS `routing.py` 已有 8 intent + RRF，**不新建网关**）；`funes` 与 gbrain 收编到 `bos://memory/mos/*` 命名空间后 | 接线 + 改判据（把「按 pid/pid 文件判活」换成「按端口探活」） |
| **域清单**（v2 新增） | 四份并存：`@公共/_control/L4-DOMAIN-REGISTRY.yaml`（12 域，自述另有 3 份）＋ `@驾驶舱/_control/CLAUDE-REGISTRY.md`（25 项）＋ `~/.config/l4-kernel/domains.toml`（31 项）＋ `@公共/_control/l4-kernel.md`（8 项，已归档） | **L4-DOMAIN-REGISTRY.yaml 唯一**，其余改投影 | 三份投影表改为从它生成 |

---

## 4. 九个角度的落位（都挂在同一条闭环上）

### 4.1 模型：把三路收敛成一路，再把双网关收敛成单网关

- **对应读数**：`scripts/model_gateway_probe.py`（**§4.1 的第一个读数**，见 §5.15）—— 双网关清单 ＋ **key 指纹对账** ＋ 路由表（模型/落点/后端/多落点模型）＋ 各推理端点的模型清单。⚠ 本节下文的「路由表 200 条」已被 §5.15 实测订正。

- **声明层**：`bos://compute/aetherforge/infer`（gateway=aetherforge/runtime=omlxc）；**实现层**：`resident/inference_gateway.py`（LM Studio:1234 / Ollama:11434）；**路由层**：`model_router.py` 自述「卡 aetherforge 未实现」只有 Stub。
- **v2 实测的双实例问题（比 v1 的「三路」更具体也更贵）**：
  - mini 与 MBP 各跑一个 aetherforge 网关（均监听 `:4000`），**共用同一把 `AETHERFORGE_API_KEY`**，但 `OMLX_MODE` 一个 `legacy` 一个 `shadow`。
  - 后果：**同一个 model id 在两个实例上落到不同物理机** —— mini 的 `localhost:1234` 是 mini，MBP 的 `localhost:1234` 是 MBP。路由表 200 条里 `ENG-LMSTUDIO-MACBOOKPRO` 独占 79 条、`ENG-LMSTUDIO-Y7000P` 79 条、`ENG-LMSTUDIO-MACMINI` 仅 1 条（`gpt-4o`）—— **同一个对外模型名背后是三台不同的机器**。这是当前最大的隐性故障面。
  - magpie **三个实例**（mini/MBP/Studio `:3425`），且 mini 的 `providers.json` 里 `studio-m5max → http://100.74.244.58:3425/v1` ⇒ **mini → Studio 嵌套两层网关**。
  - oMLX **三处**：mini 声明 33 条端口，8081–8194 实际只有 `:8090` 在听，18 个 `run/*.pid` 全是残留（`mistral-medium-128b.pid`=71719 该 PID 已属 `codex app-server-daemon` ⇒ **按 pid 文件判活会误判成"在跑"**）；Studio 有 43 个模型目录但 `omlx-server` RSS 仅 94 MB；MBP 的 oMLX app 12 模型但 per-model 端口全 closed。
  - 网关的 **A 分支**（解析别名 → 落 `model_ports` 则先试本机 omlx：端口通则直连，不通则 `omlxc load`，再失败退 LM Studio，再退 Ollama）在 mini 上**实质失效**：每次请求先空跑一轮本地连接，才落到兜底。**这就是「模型在磁盘不在内存」的机理，也是延迟来源。**
- **收口动作（按顺序）**：
  1. **定唯一网关宿主**。建议 **MBP** 唯一（理由：128 GiB 内存；**唯一能到达 `192.168.77.0/24` 的机器**——mini 对该网段 ping/22 全失败；派工端本来也必须在 MBP），mini 降为 client。*若你更看重 mini 作为 Broker 宿主，也可反向，但无论如何 **`AETHERFORGE_API_KEY` 必须分机换掉**，这是安全项不是风格项。*
  2. **换 key**：双机共用 → 两把独立 key；minimax/MBP 两份明文清掉。
  3. **解 magpie 嵌套**：去掉 mini → Studio 的 `studio-m5max` 这一跳，或明确「magpie 单层归属 + Studio 直连 oMLX」。
  4. **`model_router.py` Stub → 真路由**（复用已有 `route_scheduler.py` 三层 Provider→Model→Node）。
  5. **清 omlx 僵尸态**：退役 mini 的死端口集，判活逻辑改为**按端口探活**而非按 pid 文件。
  6. **模型驻留择一**：同一对 splash（`qwen3.6-35b-a3b-splash` / `swift-1.5-qwen3.8-27b-splash`）在 mini 与 MBP 同时常驻，Studio 另有 splash 后端占约 20 GB —— **同一权重三份**。按「同模型双份 → 择一」处理，与 W0-7 合并。
- **不做**：不新建模型网关（`AGENTS.md` 工程边界明令）；不新增第二套路由抽象；不在评测窗口内编译/装依赖。

### 4.2 Agent：把 19 个 profile 收成 ≥1 个真在跑的 cell

- **对应读数**：`scripts/agent_cell_probe.py`（见 §5.4 / §5.8 / **§5.22**）—— 读数链路「读不到 vs 真的是 0」、产物新鲜度、**状态目录分叉**、**「真在跑的 cell」权威口径**（`--mode liveness`：写方 ＋ 剔冒烟）。

- **现状**：19 个治理 profile ＋ 25 个工作流 ＋ 5 个 resident 角色 ＋ 3 个 role（pending→admitted⇄suspended→revoked 状态机已实现），但 `agent_cells.total=0`、`persistent_roles.total=0`。
  ⚠ **2026-10-23 订正（§5.22）**：这两个 0 **过去写的是「读不到」，现在有了硬读数 ——
  写方 `cell_states.json` 存在且为空对象 ⇒ **真 0**；而采集器读到的那个 1 与那 2 条 role
  **全是冒烟产物** ⇒ **本节的四条验收线当前一条都不成立**；
  且**生产上没有活的写方路径**（在跑的 `resident-orchestrator-daemon.py` 里零个 CellPool 引用）。
- **收口动作**：**先有 1 个**，不是 19 个。选一个真实、每周发生、结果可验证的活（= A3 的知识策展/周回顾）作为第 0 号 cell 的职责，把它跑成 `admitted` 且有新鲜回执。
  ⚠ **前置补三条（§5.22）**：**① 状态目录收敛**（运行时写 `projects/omo/.omo/…`，采集器读 `~/Workspace/.omo/…`）
  **② 冒烟脚本不许写进采集器读的目录**（否则冒烟产物直接污染读数）
  **③ 单元测试不许写生产状态目录**（`MemoryNetwork()` / `CellStateManager()` 的默认路径必须改成显式注入）。
- **判据**：`persistent_roles.total ≥ 1` 且 `agent_cells.active ≥ 1`，且 `semantic_lifecycle.verdict != EMPTY`、`latest_run_id != null`。**这四条就是 W1 的验收线。**
  ⚠ **判据必须加一句口径**：这四条数的是**采集器读的那个目录**，而**它当前装的是冒烟产物** ——
  所以「数出来的 1」**不等于「有一个 cell 在跑」**。**判据要改成数写方、并剔掉冒烟**（§5.22 已实现）。
- **v2 提醒**：`agent-sessions` 暴露面的 19 个 agent 目录是这条链的**产物落点**，不是「可检索记忆」。本机 17 根合计 ≈5.0 GB（`.codex` 3.1 G / `.gemini` 550 M / `.zcode` 391 M …），**与台账写的 38.1 GB / 241,570 文件不符**（那是 MBP，见 S8）。S3 修好之后，这条面的读数仍会失真 —— 必须同时区分「会话痕迹」与「长期记忆」。

### 4.3 记忆：三层（不是八面），而且加工链必须先修

- **对应读数**：`scripts/memory_layer_probe.py`（摄入边界，见 §5.0 W0-6；**召回链两端交集，见 §5.24**）＋ `scripts/kems_pipeline_probe.py`（蒸馏链的实例数/快照年龄/证据量，见 §5.6）。

**v2 复核后的核心结论：这一层的病不是「系统太多」，而是「链路断了」——架构完备 ≠ 落库。**

| 层 | 归谁 | 内容 | 现状问题 |
|---|---|---|---|
| **L0 事实 SSOT** | `@*/_entities/facts/*.yaml`（8 类）＋ `@公共/_control/L4-DOMAIN-REGISTRY.yaml`（12 域）＋ `@个人/_knowledge/00-self/` | 精炼事实与本体 | 事实 SSOT 的落点本身在漂移（`05-rule.yaml` 记载 2026-10-21 才把根级 `_entities/` 迁入 `@个人`） |
| **L1 语料层（只读）** | `@*/_storage` | 原始件 | **223,152 + 31,514 件原件**；`@工作文档/卫健委` **16 GB** 单位资料在此层 |
| **L2 加工层** | `kems-v3`（`kems-intake.py` / `kems-frontmatter.py` / `kems-fusion.py` / `kems-aggregate.py` …）＋ `kems-v2/refresh-indexes.py` | 摄入、蒸馏、融合、索引 | ⚠️ **代码齐全，产出近零**：`@学习进化` 223,152 → **438** 篇 md（**0.20%**）、`@个人` 31,514 → **15** 篇（**0.05%**）；**221,311 个 .docx 从未被提炼过**，全部躺在 `_storage` |
| **L3 检索层** | **MOS**（ADR-0372）＋ KOS ＋ gbrain ＋ funes | 实体、关系、语义检索 | ⚠️ MOS 是**唯一有完整契约**的一套（write/recall/forget/consolidate ＋ 8 intent 路由 ＋ RRF k=60 limit=20 ＋ 2500 ms 预算 ＋ dual_track ＋ RBAC ＋ `data_mode` 诚实性护栏），但**后端大半是 fixture**，`MOS_LIVE_*` 默认关；本机 KOS 索引 `kos_entities=37 / kos_relations=0 / kos_entity_docs=0` —— ⚠ **2026-10-23 订正（§5.24）**：那 37 个实体的 `label` **100% 以 `bos://` 开头**（`zone=bos_registry`/`source=omo-bos`）⇒ **它们是「能力入口」的注册项，不是知识**；**判据要落在文档层**（`documents` 表）—— **mini 上该表根本不存在 ⇒ 0 篇**，而 **MBP 上是 29,682 篇**（**同一路径两个世界**）。且**索引有三处声明**（kos MCP 的 `KOS_HOME`：**mini 无、MBP 有且 382 MB** · 包默认 `~/.kos` · `kos-index.yaml` 的 `~/Documents/.kos-index.db`：**两台都无**）⇒ **两处索引在 MBP 上并存且互不一致（29,682 vs 13,588 篇，差 8 天）⇒ 「哪份是权威」从没定过**；该声明自己写着 `schedule: manual`（**0 条调度**）＋ `bridge.status: provisioned`（**Agora 尚未实现双索引聚合**） |
| **L4 统一召回入口** | 应为 MOS 的 `bos://memory/mos/recall` | 唯一召回面 | 🔴 **当前是四个并列 MCP**：`~/.claude.json` 同时注册 `kos`/`gbrain`/`cockpit`/`funes`；`funes` 与 `~/Workspace/projects` **零代码集成**（grep 零命中）⇒ **没有统一召回、没有统一去重、没有统一溯源**。⚠ **再订正（§5.24）**：**4 个入口的命令路径都在，但没有一个背后有可召回的内容** —— 这是 §0.1 那个「收到 1」的准确含义：**入口数达标，燃料是 0** |

**旁路（不参与记忆分层，不要混进知识面）**：
- **纯运行痕迹**：`~/.minimax/v2/sqlite/runtime-state.sqlite`（sessions 5 / message_rows 384 / preferences 3 / **agents 0** / queues 0）、`~/.minimax/background-tasks/`（196）、`~/.local/state`（mini 仅 272 K）、`~/.minimax/v2/sessions/2026` —— 无 recall 接口、生命周期短。
- **不是记忆**：`~/.config/magpie`（网关 / 密钥真源 / 备份 / 417 skill）、`~/Documents/Codex`（代码检出物，22,515 文件）。

**收口动作**：

1. **默认路径必须真跑**（S3）—— 置 `MOS_LIVE_KOS=1` / `MOS_LIVE_GBRAIN=1`，让默认 recall 返回真实数据，并保留 `data_mode` 让调用方能分辨 live/fixture。**这是 ADR-0464 盲区一的判据，也是 30 样本的前提。**
2. **接线而不是新建**：把四个记忆 MCP 收到 `bos://memory/mos/*` 命名空间**后面**，复用已有 `routing.py` 的 8 intent 映射与 RRF 融合。**明确不新建统一记忆网关**（§8）。
3. **加工链先窄后宽**（A3 的前置）：**绝不全量跑 22 万 docx**。W1 只对「本周新增且类型受限」的 N 个文件跑 `kems-intake.py`（补 `title/date/status/owner` frontmatter）→ `kems-real-distill.py` → 落 `_knowledge/`。
4. **数据分级下沉**（对应 §3.1 第 6 条）：给 MOS envelope 与 KOS 索引项加 `data_class` 字段，复用 `TASK-PROTOCOL.md` §4 的四级（`public`/`internal`/`unit-restricted`/`home-private`），单位域条目默认拒答。**同时给 funes 的出境闸补 `data_class` 检查**（现只查密钥形态）。
5. **`memory_bridge.py` 的硬编码心智必须改**：`projects/omo/src/omo/digital_brain/memory_bridge.py:25` 硬编码「北邮CS硕士, 前大厂前端, 现卫健委信息化主管」，`:64-65` 硬编码 `timestamp: 2026-08-08` 与 `status: synchronized` ⇒ **「用户心智」目前是常量**，整个记忆层的地基是假的。
6. **质量度量从 15 条扩到真实查询集**：`packages/mos/src/mos/eval_harness.py` 的 `EVAL_CASES` **实测 15 条**（三类：intent / preference_roundtrip / forget），docstring 自述「Not a production accuracy claim」；`cockpit/docs/command-audit/memory.recall.yaml` 10 个维度 `score: null`。**没有召回率、没有引用出处指标、没有真实查询集** ⇒ 记忆层的「效果」从未被度量过。
7. **偏好 SSOT 归口**：本机实测 5 份副本（`.codex/memories/memory_summary.md`、`.qwen/global-memory.md`、`.openclaw/workspace/MEMORY.md`、`.workbuddy/memory/<uuid>_memory.md`、`.claude/LIFEOS/MEMORY/` 360 MB）；`cockpit` 的 `~/.workspace/data.db` 表 `brain_preferences` **0 行**。MOS 已把 `preference_self` 路由到 `gbrain_facts` —— **收口有现成落点，不需要新裁决。**

### 4.4 算力：把「谁有什么能力」收成一张表，把「能不能用」留成授权

- **对应读数**：`scripts/compute_capability_probe.py`（**§4.4 的第一个读数**，见 §5.16）—— **五处**声明处对账 ＋ 声明健康 ＋ 「能不能用」（**只测已授权的**）。⚠ 本节第 8 条判断已被 §5.16 实测**部分订正**。

**v2 实测总账**（本地可调度容量 ≈ 224 GiB RAM / 66 核 + 8 GB VRAM，其余全空）：

| 资产 | 规格 | 现在在跑什么 | 利用率 | 判定 |
|---|---|---|---|---|
| mini（本机） | M4 Pro · 12C · **24 GiB** | 2 splash + 1 embed + 4 网关进程 | 🔴 **23 G 已用 / 空闲 135 MiB / swap 4.6 G / swapouts 795,869** | 过载 |
| MBP | M5 Max · 18C · 128 GiB | 2 splash + oMLX(12) + ollama(0) + 网关×2 + OMO Broker | 🟡 load 11.97（fleet 最忙） | 中 |
| Studio | M5 Max · 18C · 64 GiB | 1 splash 后端(≈20 GB) + oMLX(43 目录/**RSS 94 MB**) + magpie | 🟡 load 0.87，**63 G/64 G 已用** | 低 CPU / 高内存 |
| Y7000P | RTX 4070 Laptop **8 GB** | LM Studio（显存 1.4/8.2 GB），ollama 未运行 | 🟡 轻 | 全网唯一独显，几乎闲置 |
| **bot × 5** | 合计 **20 核 / 80 GiB** | 仅 systemd + `lb-worker` | 🔴 **load 0.00–0.16，100% 空闲** | 纯闲置 |
| **VM101/102** | 10 核 / 20 GiB | `uvicorn` worker 待命（mem 400/365 MB） | 🔴 ≈0 | 纯待命 |
| **云 8/9 台** | 累计约 15 GiB 内存 | 无业务进程 | 🔴 load ≤ 0.10 | 纯闲置（gcp 仍 CONNECT_TIMEOUT） |
| NAS | — | 不可读（HTTP 451） | ⚪ 未知 | 容量/备份现状**无法确认** |

**八条关键判断**：

1. **真正承载推理的只有 3 台 Mac + 1 台 Y7000P。** 80% 的算力是死的：bot 池 80 GiB/20 核 ＋ VM 20 GiB/10 核 ＋ 8 台云主机全空转。
2. **GPU 算力几乎为零**：全网唯一独显 8 GB 4070，显存只用了 1.4 GB，其余全靠 Apple 统一内存。
3. **瓶颈不是算力，是内存与调度**：mini 24 GiB 同时常驻 2 个 splash → swap 4.6 G、空闲 135 MiB；而 Studio 63 G/64 G 已用，CPU load 却只有 0.87。**「内存紧张」和「CPU 闲置」是同一个错配的两面。**
4. **模型在磁盘上，不在内存里**：Ollama 4 模型 43 GB **0 加载**；Studio oMLX 43 模型目录 RSS 94 MB；mini oMLX 33 条声明端口只活 1 个。**「有模型」≠「模型在跑」。**
5. **路由层重复到会串机**：aetherforge ×2（同 key）＋ magpie ×3（嵌套两层）＋ oMLX ×3 ＋ LM Studio ×4 —— **同一 model id 在不同网关实例落到不同物理机**（详见 §4.1）。
6. **执行池有协议无派工器**：见 §4.5。
7. **存储是全局最脆弱环节**：mini 内置盘 81%（**且 26 GB `magpie-webdav` 备份落在内置盘上**）、MBP 内置 86%；**Lex 冷备与源同在 mini 一台机（不算冷备）**；14 TB 盘已到但 `sda2` 是 12.7 T **NTFS（已被占用，不能初始化）**且未挂载、不在 fstab，**第二张 14 TB 未到货**（无 `/dev/sdb`）；PBS `bot-05-pbs` 有存储配置但 `/etc/pve/jobs.cfg` **没有任何作业指向它**；**模型库（SHAREDMODEL 849 G）、备份、NAS、work-agent 现场证据全部在局域网，无任何异地副本**。
8. **注册表与实物脱节**：`assets.json` 23 条里 **5 台 bot 完全不在表内**；8 条 `observed_specs` 为空、7 条 `observed_at` 为 null；**全部 23 条的 `control`/`billing`/`backup` 都是 `UNKNOWN`**（归属、费用、备份三项零登记）；`observation_ttl_hours: 24` 下**全表观测已过期**。

**收口动作**：

1. **能力表单一化**（声明态），但**采集授权保持分离**（不变量 ①）：omostation `compute/nodes.yaml` + `dynamic_nodes.json`、work-agent `assets.json`、local-ops `services.yaml` 合成为「节点提供什么能力」一张表；「是否授权采集」仍按 `ops_config.json` 独立。
2. **mini 内存止血**（= W0-7，**需你点头**）：卸载与 MBP 重复的 2 个 splash，可释放约 20 GB。它同时是 Broker 宿主，内存耗尽会直接拖垮 W1 的编排面。
3. **同模型双份 → 择一**：同一对 splash 三处驻留，按负载归属择一（MBP 128 G 或 Studio 64 G 二选一）。
4. **嵌入层 4 套 → 1 套**：mini ollama（`qwen3-embedding:8b-q8` + `bge-m3`）、mini `omlx-embed`（`bge-small-zh-v1.5`）、LM Studio 侧（`nomic-embed-v1.5`/`embeddinggemma-2`/`bge-reranker-v2-m3`）、Studio oMLX（`Qwen3-Embedding-8B` 两个量化）。
5. **冷备与异地**：Lex 与源同机不算冷备；模型库与备份**至少一项**要出局域网（14 TB 落位是前提，但 NTFS 处置需你决策）。
6. **注册表补全**：补 5 台 bot、NAS 实读、y7000p（实测 SSH 正常但表中 `reachability: UNKNOWN` 且 `allowed_actions: []`）、刷新 TTL、把 `control/billing/backup` 归口。
7. **每日闭环要绿**：`daily-jobs` exit 1、`FAILED_TASKS=2`（fx / weather failed）、monitor exit 1 —— 这是**你日常闭环当前是红的**的直接证据，W0-8 处理。

### 4.5 集群（bot 池）：**协议已部署，派工端也在跑 —— 缺的是 bot 的目标与身份**（v2 最重要的降本结论 · **2026-10-23 订正**）

- **对应读数**：`scripts/bot_dispatch_probe.py`（**§4.5 的第一个读数**，见 §5.14；
  **第二个读数**，见 **§5.28**）—— 派工目标里**有没有 bot**、bot 的 `GET /metrics` 工单数、
  逐机 `worker_id` 身份、声明 vs 实测；**§5.28 再加两段**：**协议客户端在不在**
  （扫代码找 `lb-task` 客户端）＋ **身份（token）覆盖**（`.secrets/` 里有没有）。

- ⚠ **【§5.28 订正】本节标题原为「协议已部署，缺的只是派工端」—— 已不准确**：
  **派工端早就在跑**（`scripts/daily_jobs.sh`，MBP 上的 launchd
  `com.localbrain.daily-jobs.plist`，已入 `origin/main` commit `7c25b54`）。
  它缺的只是 **① 目标**（写死指向两台 PVE VM，**bot 0 个**）**与 ② bot 的身份**
  （`.secrets/` 只有 2 个 worker token，**是 VM 的、不是 bot 的**；舰队 5 台 ⇒ **缺口 3**）。
  ⚠ 同时订正收口动作：**不是「让 OMO Broker 去派工」**（那会撞「不新建 dispatcher」边界），
  **是「给现役派工端补目标与身份」** —— 这是一个**配置问题**，不是架构问题。

- **在被端已就绪** `[已验证]`：5 台 bot（`192.168.77.21–25`）**全部**跑 `/opt/lb-worker/app.py`，监听 `0.0.0.0:8080`，实现标注 "Extended lb-task/0.1 Implementation"：`POST /jobs` + `GET /jobs/<id>` + **`data_class` 硬拒（`unit-restricted`/`home-private`）**。VM101/102 跑标准 `/opt/worker/app.py`（`PROTOCOL = "lb-task/0.1"`，`LEDGER=/tmp/jobs.jsonl`，同样有 `data_class` 白名单拒收），两侧 `/health` 均 **200 `{"ok":true}`**。
- **但从未接过工**：`/opt/lb-worker/` 下**只有 `app.py` 一个文件，无 `jobs.jsonl`、无 ledger** ⇒ 零历史任务记录。`scripts/daily_jobs.sh` 的目标只有 `W101=http://192.168.77.11:8080` 与 `W102=http://192.168.77.12:8080` —— **bot 从未被派过工**。
  ⚠ **【§5.28 补充】** 实测 bot 的 `/metrics` 是 `rejected: 0` ⇒ **从未被 POST 过**
  （不是「发了被拒」）；且 `/metrics` **顶层多一个 `worker_id` 字段**（协议文档漂移）。
- **OMO Broker 在 MBP**：`omo.resident.service_runner --daemon`（PID 69648）管任务状态，**不是算力派工器**。`packages/mesh/.../worker/dispatcher.py` 代码存在，但 mini/Studio 上**无 mesh daemon 进程**。
  ⚠ **【§5.28 补充】** 实测扫 `~/Workspace` 下 **9,999 个代码文件**，
  **讲 `lb-task` 的客户端一个都没有** ⇒ **「找到了派工器代码」≠「派工端可用」**
  （那个 `dispatcher.py` 讲的是 **compute_mesh**，与 `lb-task` **不是同一个协议**）。
- **收口动作**：**不新建 dispatcher**（`AGENTS.md` 明令）。
  ⚠ **【§5.28 订正】原写「派工由 OMO Broker 发起，经 `lb-task/0.1` 下发」——
  与现役实现不符**（现役派工端是 `daily_jobs.sh`，**它用的就是 `lb-task/0.1`**，
  只是它不经过 Broker）。**正确形态：派工端保持 `daily_jobs.sh`（或抽成配置），
  由 OMO Broker **投递任务**给它**，而不是由 Broker 直接发 `lb-task`。**
  - ⚠ **接 bot 进目标清单有 5 个真实前置**（见 §5.28 ⑥）：造 bot token ＋ 配对、
    bot-05 登录通道 ＋ bot-02/03/04 物理散热、`data_class` 边界、
    **目标是写死常量（加 bot 是改代码不是改配置）**、派工端必须落在 MBP。
  - ⚠ **派工端必须落在 MBP**：mini 直连 `192.168.77.0/24` **全失败**（ping 与 22 均不通），MBP 经 `en8` 全通。**这是结构性约束**，直接决定 Broker 与派工端的部署位置。
  - W1 里的用法：知识策展链的**重活**（解析/批处理/只读抽样）放 bot 池，**推理**放 Studio/Y7000P，**编排**在 mini 的 Broker，**派工**在 MBP。
    ⚠ **【§5.28 补充】**「重活放 bot 池」**只在资料是 `public` 时成立** ——
    协议层**拒收** `unit-restricted` / `home-private`（守第 2 条不变量）。
- **附带风险**：bot-02/03/04 **空载仍 73–75 °C**（2026-10-22「散热维护已结束」但热问题未解）。派工前需先做物理处置决策（**需你批准**，本方案不擅自动）。

### 4.6 任务：两本账合流

- **对应读数**：`scripts/card_records_probe.py`（卡片燃料/产出链/回执链/**裁决链燃料对账**，见 §5.9–§5.12 / **§5.23**）＋ `scripts/curation_candidates_probe.py`（选取规则，见 §5.5 / §5.7）。

- **现状**：大脑 3 年 bet 台账（438/441 done）＋ work-agent 61 候选（全 planned）＋ `local-ops` 30 份 maintenance 记录 —— **三本账记同一件事的三面**。
  ⚠ **2026-10-23 订正（§5.23）**：卡片这块**不是三本账，是两份卡表** ——
  **周回顾批次与 `cockpit cards` 读 md 视图（408 张），
  而唯一能改卡片状态的 `omo_cards update` 读 SQLite SSOT（2 行）**；
  两份表**交集 = 0** ⇒ **裁决这一步现在必然失败**（`Card not found` ⇒ 返回 1）。
- **收口动作**：以 **bet ledger 为唯一「在做什么」**；work-agent 61 候选按蓝图规则**只映射不新建**（`.omo/task-pool.json` 已是映射表）；`local-ops` maintenance 降为**证据附件**（不再是任务源）。
  ⚠ **卡片这块的合流要点补一条（§5.23）**：**不是把三个账本合成一个，是让「读的那份」和「写的那份」是同一批卡** ——
  否则裁决链、回执、署名全都齐了也跑不起来。
- **反复发条款**：本方案只开 **≤5 个** bet（见 §6），且每个都必须对上「日历验收问题」。

### 4.7 规划：一套日历 + 三个读数

- **对应读数**：`scripts/planning_probe.py`（**§4.7 的第一个读数**，见 **§5.26**）—— 日历层 ＋ 三个读数的成色 ＋ 入口层停更的根因；另加 `scripts/curation_candidates_probe.py`（W1 ① 选取规则的实测，见 §5.5 / §5.7）＋ `scripts/agent_cell_probe.py`（W1 验收线，见 §5.4）。

- **现状**：三套坐标系（台账窗口 Y1Q1–Y3H2 ＝ 工程节奏；Plan 日历 ＝ 战略节奏；ROADMAP 七域完成度 ＝ 基建成熟度）。蓝图 §1 的原则是「只允许嵌套，不允许再长一套」。
- **收口动作**：
  - **日历层**（唯一时间轴）：Plan 日历；台账窗口按 A1 重同步。
  - **读数层**（三个，不同义、不混用）：① 台账 = 工程产出量；② 目标覆盖 = 能力达成度（`BUSINESS_VALUE` 一栏才是价值）；③ 七域完成度 = 基建成熟度。
  - **入口层**（人看的唯一一页）：Panorama Agent Brief —— **但它已停更一个月（`generated_at: 2026-09-21`）**，且其 `work_state`（441/438）与实时 `bet-ledger`（544/534）**互相矛盾**。这是 §5 W0 的必修项。
- **v2 追加**：日常闭环的读数现在是**红的**（`FAILED_TASKS=2`）—— 规划层第一个要修的是「今天跑的东西有没有成功」，而不是「这个月完成了几项」。
- ⚠ **2026-10-23 订正（§5.26 实测）**：
  - **日历层**：「Plan 日历」**不是可执行的日程源**，是蓝图里一张 **markdown 表**；蓝图自标战略时间 **`DESYNCED`**。**A1 的「台账窗口按日历重同步」没做** —— 台账把日历还没到的 **Y1Q2/Y1Q3/Y1Q4（355 条）**记成 done。
  - **读数层**：「不同义」成立，但**「都是读数」不成立** —— ① 台账是**活的 yaml**，② 目标覆盖是 **① 的快照**（同一个 SSOT，停更 31 天，口径 441/438 与实时 544/534 矛盾），③ 七域完成度是**手写的 markdown 百分比**。⇒ **三个读数里只有一个是活的**（`ONE_LIVE_TWO_STATIC`）。
  - ⚠ **日历表自带「唯一验收问题」列**（Y1Q1「过去一周真实工作信号 > 0」…）—— **三个读数没有一个在回答它们** ⇒ 规划层缺的不是「再收一个数」，是「让读数回答日历问的那个问题」。
  - **入口层**：停更的根因是**两层** —— 唯一在跑的那条 cron **写的是 `panorama_cache.json` 而不是 `agent-brief.json`**，而且**每 5 分钟崩一次**（cron 的裸 `python3` = **3.9.6**，脚本需要 **3.11**）。⇒ 不是「忘了跑」，是「跑的是另一个东西，而且跑不起来」。
  - ⚠ **台账没有可用的机读出口**：`list --json` 缺 `default=` 而 **364 条** `done_at` 是 date ⇒ 必崩；`status` 又没有 `--json`。

### 4.8 目标与愿景：一个北极星 + 一条闭合标志

- **对应读数**：`scripts/goal_vision_probe.py`（§4 八角度最后一个缺口的读数，见 §5.17）：北极星**声明处对账**（6 处 · 三元组 `2027-12-31` / `12 周` / `3 条` · **0 漂移**）＋ 环 I 闭合标志判定（**产出 ∩ 本人裁决 ∩ 据裁决改进**）＋ 闭合标志**仪表**与事件台账的 **schema 对账** ＋ bet 台账三轴分布 ＋ 目标 bet 的**登记处对账**。

- **北极星**：沿用蓝图 §0「愿景 VALID，北极星与 2027-12-31 证伪条件不改」—— 本方案**不改**愿景，只改进度读数。
- **环 I（价值环）闭合标志**（蓝图 §6）：「修订率开始有基线（S1），并在 Y2 下降」。
- **落地翻译**：本方案的第一条闭环 = 每周对 `~/Documents` 的一批内容做**有署名的策展产出** → 你做**一次真实裁决** → 下一周的产出据裁决改进 → 记录**修订率基线**。30 条合格记录后，bet 的 `value` 轴才可能从 `NOT_PROVEN` 移动（`BET-Y1Q4-T7-01` 的 `gatekeeping.threshold_samples: 30`）。

### 4.9 治理：把「增加规则」换成「减少通道」

- **对应读数**：`scripts/plan_coverage_probe.py`（**方案自身**的声明/执行对账与 §4 角度覆盖缺口，见 §5.13；**§0.1「一页底片」一致性**，见 **§5.29**）＋ `scripts/channel_probe.py`（**环 II 闭合标志「通道数下降」的可复现性 ＋ 活通道普查**，见 **§5.27**）＋ 上面六个探针。

- **不做**：不再加门禁、不再派生 ADR（429 条已经够用）、不再加台账。
- **做**：把 §3.2 的六处收口 + 下面 §5 W0 的通道清理做完，让通道数下降。
- **判据**（蓝图 §6 环 II）：**bin 数与调度入口数下降**，而不是 scorecard 上升。
- ⚠ **2026-10-23 订正（§5.27 实测）**：**这个判据今天算不出来。**
  - **口径不可复现**：声明的 `38 launchd + 812 bin + 9 调度器` 里，**launchd 可复现（38）**，
    但 **bin 在任何口径下都对不上**（全部文件 2003 · py/sh 924 · py 857 · 带可执行位 610），
    **调度器也对不上**（crontab 35 · launchd 带调度 25 · 合计 60）⇒ 判定 **`NOT_REPRODUCIBLE`**。
  - ⚠ **「通道数」数的是条目，不是活着的通道**：**60 条排程条目里 6 条静态不可达** ——
    cron 的裸 `python3` = **3.9.6** 而脚本要 **3.11** ⇒ **每条一次都没成功过**。
  - ✅ **launchd 侧是干净的**（11 个 `.py` 作业**全部绝对路径**）⇒ **是 cron 的问题**。
  - ⚠ **病源在 `bin/scheduler-compile.py:66`**（它生成 launchd 时写死 `/usr/bin/python3`）⇒
    **只改 crontab 不够，下次 `--generate` 会把病写回去。**
- **v2 追加的「默认可执行率」定义**（B3 的判据，须能机读）：
  - 模型侧：**必须分两层报** ——
    **端点层**＝路由表里声明的端点，实际端口可连的比例；
    **落点层**＝路由表声明的落点里，其模型**此刻真在它自己声明的端点上**的比例。
    （**2026-10-23 订正** —— 原写的「omlx 声明 33 条，活 1 条」**判据与数字口径不一致**：
    那个 33 是 **mini oMLX 的 per-model 端口**（8081–8194，只有 `:8090` 在听），
    而判据问的是 **omlxcd 路由表的端点** —— 实测**路由表声明 6 个后端端点、6/6 全部 READ
    ⇒ 端点层可连率 100%**；路由表另有 **28 模型 / 33 落点**，端点实况 **97 个模型名 /
    80 个跨机同名 / 5 个模型多落点**。）
    ⇒ **2026-10-23 再订正（§5.19）**：「端点可达 100%」**掩盖**了落点层的真实数字 ——
    **端点层 6/6 = 100%**，但**落点层 19/33 = 57.6%**（**9 条装了没加载 ＋ 1 条名字近似
    ＋ 4 条模型压根没有**），**库存层 28/33 = 84.9%**。
    ⇒ **判据必须写清「判的是哪一层」**（推广规则第十五版再加一层）。
    —— 见 §5.15 与 §0.1 的 §4.1 行）。
  - 记忆侧：**默认 recall 返回 live 而非 fixture 的比例**（今天：`MOS_LIVE_*` 默认关 ⇒ ≈0）。
  - 声明了 `observed_at` 但已过 TTL 的资产比例（今天：`assets.json` 23 条**全过期**）。

---

## 5. 三个波次

### 5.0 执行进度（2026-10-22 起）

> 本方案仍是**提案**：§2 四项拍板是工作假设、§3.1 第 6 条待点头、§6 的 bet 尚未开。
> 下表只登记**已经落地**的波次项，不改提案框架。

| 波次项 | 状态 | 证据 |
|---|---|---|
| **W0-1** `AGENTS.md` 幽灵运行契约 | **已完成** | 新增「本文描述的是哪台机器」双机对照表 ＋ `## 运行契约登记` 表（18 条，逐条带主机归属）＋ `scripts/mini_inventory.sh` 扩展（输出 LaunchAgent / cron / 契约标记 / SSH 可达性）＋ `tests/test_agents_md_contracts.py`（10 项合同测试，**已接 CI**，5 个变异全部被抓） |
| **W0-2** 资产注册表对账 + 引用方向修正 | **已完成**（按 §5.1 订正后执行） | `config/assets.json`：`y7000p` / `nas` 补实测规格与 `reachability`、`intel-mini-01..05` 去掉循环引用；`docs/ROADMAP.md` 的 NAS 与 Bot 池两行改为引用注册表；`python3 scripts/fleet_observe.py` → `REGISTRY_OK: 23 assets` |
| **W0-6** 记忆台账跨机标注 ＋ 知识摄入边界只读探针 | **已完成** | `scripts/memory_layer_probe.py`（只读，两个模式）＋ `tests/test_memory_layer_probe.py`（35 项合同测试，**已接 CI**）＋ `docs/MEMORY-INVENTORY.md` §9 订正采样主机 |
| **W0-3** 恢复 local-ops 门禁有效性 | **已完成**（按 §5.2 订正后执行） | local-ops PR #7 → `8450f5c`：`KNOWN_RED` **保持为空**；门禁解释器装 `pytest` 9.1.1 + `cryptography` 50.0.2；内核改三条执行路径并**堵死「收集 0 个用例判绿」的假绿**；合同测试 7 → 18 项、变异 7/7 全被抓住；**全量门禁 26 模块全绿 · 0 new_red · 0 known_red · 0 flaky**（框架分布 pytest 4 · script 1 · unittest 21） |
| **W0-8** 每日闭环 fx / weather 回绿 | **部分完成**（零批准那一半已做） | 真实根因是 **VM101 出向被 PVE 防火墙全封**（`/etc/pve/firewall/101.fw` 的 `policy_out: DROP`，无 OUT 规则），与 `tasks/USER-ACTIONS.md` **#14 同源**，且你已明确暂缓 → 回绿需 **WISP 切换 ＋ 定稿 `101.fw`**（危险动作，需你当次批准）。本轮零批准部分已完成：修 `weather.py` 的**超时预算缺陷**（回退链最坏 94s 而 payload timeout 只有 60s —— **出网恢复后依然会失败**）＋ 三层预算改为显式声明并机器校验（`tests/test_daily_jobs_budget.py`，6 项，变异 5/5 抓住，已接 CI） |
| W0-4 | **已完成**（按 W0 波次表里的三层错位订正后执行） | local-ops PR #8：`README.md` 增「运行态事实表」—— 12 个声明 / 1 个装了 / 8 个仓内无声明 / 5 条 crontab 调度 ＋ 三处「声明与执行不符」；**刻意不写快照**，附三条可复现的自查命令 |
| **W1 验收线前提校正** | **已完成**（只读，未动 omostation 域） | 新增 `scripts/agent_cell_probe.py`（只读，20 项合同测试，**变异 8/8 抓住**，已接 CI）＋ 方案 §5.4 订正：**W1 验收线前 3 条读数的「现在 = 0」实为「读不到」** —— 读数产物过期 746 小时 ＋ 采集器 fail-closed（HEAD 落后 114 commit 且工作区脏）＋ **verifier 从未在真实目录跑过**（其默认输出路径与采集器的读取路径其实一致，路径不是问题）；而机制本身实测能在临时目录跑通全生命周期、写方侧已有 2 个 cell_id。**W1 第一步因此改为「先接通读数链路」**：第 1 步（真实目录跑一次 verifier，创建持久状态）**需你点头**，第 2 步（Workspace 回到干净 main）**需你给窗口**（＝W0-5） |
| **W1 ① 选取规则实测化** | **已完成**（只读） | 新增 `scripts/curation_candidates_probe.py`（只读，20 项合同测试，**变异 7/7 抓住**，已接 CI）＋ 方案 §5.5 订正：**「本周新增」实测选出 0 条**（本周的变更全落在单位域）→ 主环第一周会空转；单位域 14 天有 **505** 条候选，若不按 `data_class` 过滤，主环第一周**只会吃到单位资料**。选取规则已写成可执行的数字：**近 14 天 ＋ {docx,pdf,md} ＋ {public,internal} ＋ 取前 15 条**，第一周先只用 5 个非 `vault` 域（16 条）走通链路 |
| **W1 ② 蒸馏链实测化** | **已完成**（只读） | 新增 `scripts/kems_pipeline_probe.py`（只读，40 项合同测试，**变异 12/12 抓住**，已接 CI）＋ 方案 §5.6 订正四处：**「这一步是空的」是错的** —— 蒸馏跑通过，12 域 **133 条实例** ＋ **88 份 evidence**，但**链无调度**（crontab 35 条里 0 条跑它，停在 `asof 2026-10-09`）且**产物从不回流**到 `域/_knowledge/`；**上一轮口述的 266 条是错的（正好 2 倍）**，实测 **133**（纳入集 **55**）；**`_knowledge/<50-concepts\|30-execution\|10-systems>/` 不是幻觉**（在 `@学习进化` 下真实存在 **416 个文件**），但 kems 只读不写它 —— 上轮「从未存在过」的说法已订正 |
| **W1 ① 选取规则二次订正（来源层）** | **已完成**（只读） | `scripts/curation_candidates_probe.py` 新增**来源分层**（依据域内权威模型 `~/Documents/@公共/_control/DOMAIN-META-MODEL.md` §3）＋ `--exclude-layers` / `--fail-on-self-reference`（退出码 3）/ `--fail-on-no-fuel`（退出码 4）；合同测试 20 → **39 项**，**变异 14/14 抓住**，已接 CI。方案 §5.7 订正：**§5.5 的规则数字全对，但选出来的东西不对** —— 纳入集 14 天 108 条候选**自指 100%、文档燃料 0**（`_knowledge` 82 ＋ `_control` 17 ＋ 交付物 4 ＋ 机器输出 4 ＋ `_entities` 1）→ **主环会自转**；纳入集 inbox 层只有 **6 个 manifest/CLAUDE.md**、**资料入口是空的**；60 天窗口**文档燃料 4 条**、**记录燃料 461 条**（全在 `@驾驶舱/CARDS/`）→ **A3 的选项因此改变**（卡片记录 vs 先建资料入口） |
| **W1 第一步第 1 步（真实目录跑 verifier）** | **已完成**（本轮执行，零污染） | `~/Workspace/bin/ssot/agent-cell-pool-live-smoke.py` → `ok: true`、`cell_id: cell-0ae88a78b6bc`、`total_cells: 1`、`external_side_effects: none`；`agent-cell-semantic-smoke.py` → `ok: true`、`run_id: semantic-smoke-20261022T155435Z-af2c15ab54`；写入 `~/Workspace/.omo/state/agent-cell/`（已 gitignore），**`~/Workspace` 的 `git status` 前后完全一致**（39 条 dirty、md5 相同）→ 读方产物首次真实存在（cell 1 / roles 2 行 / receipt 1 行）。方案 §5.8 留痕：**但牵出第三个前置** —— omo 运行时 `ROOT=parents[3]`（`projects/omo/`）与 verifier/采集器 `ROOT=parents[2]`（workspace 根）**不是同一个目录**，运行时的真实 cell 永远到不了读数；探针新增**从源码推导**写方目录 ＋ `--fail-on-path-divergence`（退出码 5），合同测试 20 → **30 项**、**变异 9/9 抓住**、已接 CI |
| **卡片产出链三处断点定位** | **已完成**（只读） | 查清 A3 燃料不更新的**原因**：① **创建侧无调度**（`mof-enforce.py:253` 是唯一还在写库的，无 cron/launchd）② **发布侧无调度**（`cards generate`/`cards daemon` 也无）③ **发布侧不清陈旧**（`cmd_generate` 只写不删 → 408 个孤儿 md 永远留盘）；外加**卡片审计从未审计过任何东西**（`omo_audit_cards.py:22-26` 的 3 个候选路径**都不存在**，真库由 `omo_cards.py:23` 的 `parents[4]` 推导）—— 但它**诚实地**报 `no card db found` 而非伪装成「0 张卡」。探针新增 `--fail-on-no-scheduler`（退出码 4）＋ SSOT 路径一致性检查 ＋ `--crontab-file`/`--agents-dir` 注入开关；合同测试 25 → **36 项**、**变异 23/23 抓住**、已接 CI。方案 §5.10 留痕：恢复「活燃料」需四件事（回灌 SSOT／补发布侧调度／补创建侧调度／修不清陈旧），**全部需你点头** |
| **W0-5** Panorama 读数修复 | **阻塞** | 需与另一条会话协调 `~/Workspace`（**本轮复核：39 条 dirty、仍落后 114 commit**，两个采集器仍在改） |
| **方案自审（把规律用在方案自身）** | **已完成**（只读） | 新增 `scripts/plan_coverage_probe.py`（只读文档与源码文本，**不执行被检查的脚本、不跑测试**）：引用存在性 ＋ 登记完整性 ＋ 测试项数对账 ＋ 退出码对账 ＋ §4 角度覆盖度；新门禁 `--fail-on-plan-drift`（退出码 2）。`AGENTS.md` 的 5 个探针条目各加一行**结构化登记**（可机检：项数 ＋ 退出码清单），第 6 个（方案自审自己）也登记。合同测试 **22 项**、**变异 11/11 抓住**、已接 CI。方案 §5.13 留痕：**§4 九个角度一个探针都没引用**（读者从入口拿不到任何读数）→ 已给九角度各加「对应读数」行，覆盖 **0/9 → 5/9**；剩下的 **4 个是真缺口**：**§4.1 模型**（共用 key 是安全项）、**§4.4 算力**、**§4.5 集群 bot**（派工端缺位 ＝ 算力白买）、**§4.8 目标与愿景**。教训（第十五例）＋ 推广规则第十版：**「登记处」必须与实物对账；且归属必须可靠**（散文里靠「最近提及」猜归属一定串味 —— 策展条目复用记忆层探针，把退出码记错了） |
| **A3 主环转向 + 卡片燃料探针** | **已完成**（只读；拍板为超时自动采纳的工作假设） | **A3 = 以卡片记录为主环（周回顾）**；**单位域维持严格边界**（知识摄入带 `data_class`，单位域默认不进主环）—— 问卷超时自动采纳推荐项，按 §2 的规矩记为**工作假设**。新增 `scripts/card_records_probe.py`（只读，25 项合同测试，**变异 13/13 抓住**，已接 CI）＋ 方案 §5.9：**选完当场发现燃料本身坏了** —— 可见卡片 **408** 张（唯一 id **392**、7 个 id 重复）但最新 mtime 停在 **2026-09-17**（产出侧停 35 天），而卡片头自报的 SSOT `~/Workspace/data/cards/cards.db` **只有 2 行** → **392 张孤儿记录**；修复杠杆是 `omo_cards_migrate.py` 的 `cmd_migrate`（**写 SSOT，需你点头**）。W1 第一步因此多出**第 4 个前置** |
| **W0-7** mini 内存止血 ＋ omlx 僵尸 pid | **阻塞** | 运行时变更，**需用户当次授权**（实测空闲 135 MiB / swap 4.6 G） |
| **周回顾首批口径实测化** | **已完成**（只读） | `scripts/card_records_probe.py` 加**周回顾批次**（三道滤网 ＋ 两级去重 ＋ 新门禁 `--fail-on-empty-review` 退出码 5）；合同测试 36 → **84 项**、**变异 20/20 抓住**（含 3 个边界变异，前版逃逸后补测）。方案 §5.11 留痕：**「15 张卡 = 10 件事」这句话是错的** —— 默认口径下 15 张 → 类型范围内 10 张 → **合并后 6 件事**；全类型口径是 **15 → 10**，含 habits 是 **12 → 7**。另查出**卡片类型有两个互不认账的字段**（目录复数 vs frontmatter 单数，`_manual/` 是来源标记不是类型）—— 只按其中一个过滤会**丢卡或得到假 0** |
| **周回顾「可机读回执」实测化** | **已完成**（只读） | 探针加 **`receipt_chain` 段**（写/存/读/辨四处）＋ 新门禁 `--fail-on-broken-receipt`（退出码 6）；合同测试 84 → **101 项**、**变异 32/32 抓住**（新增 12 个回执链变异点，其中 2 个第一版逃逸：断言写松了 `assertFalse(None)` ＋ 一条等价变异）。方案 §5.12 留痕：**`card_history` 0 行不是因为「还没裁决」，而是因为 6 个生产写方里 4 个绕过回执**（`mof-enforce` / `mof-audit` / `audit_unified` / `opc-product-pipeline` 全是裸 `INSERT INTO cards`）—— **卡库里最吵的那批债卡，恰恰是最没回执的一批**；读方 5 处里 1 处是**死读方**（审计工具找不到库）；`changed_by` **从未被写入**。教训（第十四例）＋ 推广规则第九版：**查「计数为 0」之前，先查「谁负责让它非 0」** |
| **§4.8 目标与愿景探针（补齐 §4 九角度的最后一个缺口）** | **已完成**（只读） | 新增 `scripts/goal_vision_probe.py`（只读，**不写文件、不执行被扫的脚本**）：北极星**声明处对账**（6 处 · 三元组一致 ⇒ **0 漂移**）＋ 环 I 闭合标志判定（**产出 ∩ 本人裁决 ∩ 据裁决改进**）＋ 闭合标志**仪表**与事件台账的 **schema 对账** ＋ bet 台账三轴 ＋ 目标 bet 的**登记处对账**；新门禁 `--fail-on-vision-drift`（退出码 2）／`--fail-on-ledger-drift`（3）／`--fail-on-meter-drift`（4）／`--fail-on-claim-drift`（5）。合同测试 **78 项**、**变异 22/22 全部被抓住**、已接 CI。方案 §5.17 留痕：**闭合标志的判据早就有了，仪表却永远测不出来** —— 仪表找 `signal_event`/`outcome_event`/`events` 三张表，事件台账**只有一张 `event_log`** ⇒ 恒为 `unmeasured`，「连续 12 周」的计数器**从来没启动过**；环 I 三段链实测：署名产出 **8** → 本人裁决 **0** → 据裁决改进 **0** ⇒ **合格记录 0**；目标 bet 的 `verify` 命令指向**不存在的场景卡路径** ⇒ 那条「测试计划」永远返回 0。教训（第十九例）＋ 推广规则第十四版：**「有仪表」不等于「有读数」**。§4 角度覆盖 **8/9 → 9/9** |
| **九角度底片合成（把 17 段实测收敛成一页）** | **已完成**（只读，零新增探针） | 方案新增 **§0.1「一页底片」**：九个角度**同一批实测读数**（10 个探针、同一台 mini、重算 ≈ 23 秒／加 fleet ≈ 28 秒）＋ **九角度收敛成三件事**（① 没有一次真实裁决 ② 算力买了但没有派工端 ③ 读数链路本身在腐）＋ 映射到 §6 的 bet（**B2 降为最后**）。同步刷新三处**已被读数判死的旧账**：§7 度量表「现在」列（**6 格写着「未测/未知/0」→ 全部换成实测数字**，并新增「北极星声明一致性」「价值轴达成率」两行）＋ §9「需要你现在就做的四件事」（改成 §0.1 的三件事 ＋ 具体 USER-ACTIONS 编号）＋ §4.9 的「默认可执行率」定义（**判据问路由表端点、数字给的是 per-model 端口 ⇒ 口径错**）。教训（第二十例）＋ 推广规则第十五版：**写判据时把「量的口径」和「数的来源」写在同一句话里**。**未新增任何文档 / ADR / 台账 / bet** |
| **§4.8 第二层读数（仪表普查 ＋ 权威采纳口径）** | **已完成**（只读） | 方案新增 **§5.18**：**候选仪表 4 个，只有 `north_star_meter_v2.py` 读的是真实 schema** —— 而**设计文档点名的 `weekly-value-report.py` 恰好是坏的**（它要的 3 张表与 2 个事件类型**全工作区从无写入方**）；v2 用 `uv run --project projects/omo` **跑通**（`integrity.ok: true`、`tip_hash` 与探针逐字一致、**未写任何文件**）；权威口径「**合格个人 episode**」＝ Decision ＋ **Evidence** ＋ Outcome 三环齐备 ⇒ 实测 **0 / 门槛 30**（Evidence **0** 条）。**§5.17 给 #24 的建议被推翻**：不用改台账，**换用 v2 当权威仪表**即可（成本 ≈ 0），但**新增两步**：让一次真实裁决产出三环齐备的 episode ＋ 定义并生产「信号面」。探针升级：新增 `meter_census`（三态）＋ `episodes` 两段，合同测试 78 → **91 项**、变异 22 → **28/28 全被抓住**（6 个新变异点，其中 1 个因「夹具常量恰等于默认值」**等价逃逸** → 改夹具后抓住）。教训（第二十一例）＋ **第十二版加一层**：不只分清「声明的表」与「实际的表」，还要分清「**有几处声明**」—— **只查第一处会漏掉唯一能用的那一处**；**名字是声明，不是事实** |
| **§4.3 第四层读数（记忆链「两端交集」对账）** | **已完成**（只读） | 探针新增 **`--mode fuel`**（**只报告、不加退出码**），读数**带 `measured_from`**。方案新增 **§5.24**：**判据先写错了，跨机一核就露馅** —— 第一版拿 `kos_entity_docs`（实体↔文档交叉表）当「有文档来源的实体」的判据，在 mini 上读到 0；**MBP 上同一张表也是 0，但那台机器的 `documents` 表有 29,682 篇** ⇒ **`kos_entity_docs` 是一张从未被写过的交叉表（三处索引全是 0）**，拿它当判据**只会把「有索引」误报成「没索引」**；**正确判据在文档层**。修正后读数：**mini 上 `~/.kos` 是 73 KB 空壳（连 `documents` 表都没有 ⇒ 0 篇；37 个实体全是 `bos://` 注册）**，**MBP 上同一路径 382 MB / 29,682 篇** —— **同一路径两个世界**；**两处索引并存互不一致**（29,682 vs 13,588 篇、差 8 天）⇒ **「哪份是权威」从没定过**；**三处索引声明里两个不存在**（`~/Documents/.kos-index.db` **两台都无** ⇒ L4 的 8 个索引源没进任何索引）；`kos-index.yaml` 自称 **`schedule: manual`**（0 条调度）＋ **`bridge.status: provisioned`**（**Agora 尚未实现双索引聚合**）⇒ **即便在索引最好的 MBP 上，实体↔文档交叉表仍是 0（实体 62 个 vs 文档 2.9 万篇）、L4 知识没进索引、没有调度、没有聚合**。合同测试 62 → **78 项**、变异 25 → **48/48 全被抓住**（新增 23 个变异点，**其中 1 个就是本轮真实犯过的那个错**）。教训（第二十八例）＋ **推广规则第二十版**：**判据要问「这一层的数是从哪张表来的，那张表在真机上真的被写吗」—— 别用一张「在真机上恒为 0」的表当判据**；**跨机对照是判据的照妖镜** |
| **§4.6 第四层读数（裁决链燃料对账）** | **已完成**（只读） | 探针新增 **`adjudication_fuel` 段**（周回顾选的卡 vs 裁决写方看得见的卡），**只报告、不加退出码**。方案新增 **§5.23**：**周回顾批次与 `cockpit cards` 读 md 视图（408 张），而唯一能改卡片状态的 `omo_cards update` 读 SQLite SSOT（2 行，且这 2 行是同标题的自动层违规卡）⇒ 两份表交集 = 0 ⇒ 裁决这一步现在必然失败**（`cmd_update` 查不到 id 就 `Card not found` 返回 1）⇒ **§5.12 的「回执链断在写」要再精确一层：回执机制是好的，只是它写的那张表里没有周回顾要裁决的卡**。四态严格分开（`UNRESOLVABLE` / `NO_FUEL` / `UNREACHABLE` / `REACHABLE`），写方库路径**从源码推导**（不写死）、写方对不在库里的卡的行为**从源码文本判定**（`REJECT_UNKNOWN`，不执行它）。合同测试 101 → **118 项**、变异 32 → **57/57 全被抓住**（新增 25 个变异点）。教训（第二十六例）＋ **推广规则第十九版**：**给一条链做体检时，除了「每一段通不通」，还要问「段与段之间传的是不是同一个东西」—— 两端对象集合取交集，交集为 0 ⇒ 链是断的，哪怕每段都报绿**（⚠ **卡片链与 agent cell 链是同一个断法**） |
| **§4.2 第二层读数（「真在跑的 agent cell」权威口径）** | **已完成**（只读） | 探针新增 `--mode liveness`（**只报告、不加退出码**）：判据只看**写方**（`cell_state.py` 的 `ROOT=parents[3]` **源码推导**，不写死）＋**剔掉冒烟**（`context.*.schema` 里的 `smoke` 字样）＋ **空对象 vs 不存在严格分开**。方案新增 **§5.22**：**真在跑的 agent cell = 0**（写方 `cell_states.json` 存在且为空对象 ⇒ **真 0，不是未知**）；**读方那 1 个 cell 与 2 条 role 全是冒烟产物**（`agent-cell-smoke-*` ＋ receipt `value_claim: NOT_PROVEN`）⇒ **W1 验收线的 `agent_cells.active ≥ 1` 与 `persistent_roles.total ≥ 1` 都不成立**；**写方 `memory-network/` 是单元测试写进生产状态目录的**（`test_age_v2_memory_network.py` 的 `cell-001` 逐字命中，四个字符串全工作区只出现在测试与该目录两处）⇒ **生产上没有活的 agent cell 写方路径**（在跑的 `resident-orchestrator-daemon.py` 里零个 CellPool 引用）。合同测试 30 → **56 项**、变异 9 → **36/36 全被抓住**。教训（第二十五例）＋ **推广规则第十八版**：**判「现在有几个」之前先问三件事 —— ① 读的是不是写方那一份 ② 那份东西里有没有冒烟/测试产物 ③ 空对象与读不到分不分得开** |

**W0-6 的两个产出（只读，零批准）**：
① 台账采样主机已订正 —— 用**同一个探针在两台机器上跑出决定性对照**：同一份台账，
**MBP 命中率 94%（62/66 可解析路径存在）**，**mini 只有 58%（38/66）**，按体量算 mini 实测 5.3 GiB
仅声明 41.1 GiB 的 **12.8%**。**采样机是 MBP，这已是验证结论，不是推断。**
② 摄入边界已量化 —— `KOS_L4_ROOT` 与 cockpit `L4_DOCUMENTS_ROOT` 双双覆盖 `~/Documents`，
其中**单位域 `work-docs` 19.1 GiB / 19,679 文件**与**家庭域 `family` 8.3 GiB / 3,536 文件**
落在个人检索层覆盖范围内（嵌套子域已去重，不重复计数）。

**W0-3 的三个产出（本地环境 ＋ 单仓内闭环）**：
① **门禁重新有效，而且比「全绿」更强** —— 旧实现的假绿漏洞（unittest 收 0 个用例 → 判绿）
已堵死；快照新增 `styles` 字段，由 `run_module` 上报**实际**执行器，不靠静态猜。
② **环境缺口的根因被修，而不是被登记** —— 补 `pytest` / `cryptography` 后，
`test_magpie_recovery`（127 项）与 `test_magpie_backup_prune`（30 项）直接转绿；
顺带确认 `cryptography` 缺失时 `lib/magpie_recovery.py` 的加密恢复路径**在生产上也是坏的**，
不只是测试挂。
③ **白名单保持为空** —— `KNOWN_RED` 仍是 `{}`。门禁现在是「26 个模块**全部真跑且全绿**」，
不是「7 个已知挂起 ＋ 19 个绿」。

### 5.1 W0-2 的订正（2026-10-22 执行时发现方案本身写错三处）

执行 W0-2 时读了 `scripts/fleet_observe.py` 的 `registry_errors()`，发现**本文 v2 的 W0-2 原始写法有三处会直接违反既有约束**。已订正后执行，此处留痕：

| # | v2 原始写法 | 为什么不行 | 订正后 |
|---|---|---|---|
| 1 | 「补 **5 台 bot**（当前完全不在表内）」 | **bot 池已登记**在 `scripts/ops_engine/config/ops_config.json` 的 `bots_fleet`（单位域只读采集清单，已获单位域授权）；且 `registry_errors` 把资产 ID **硬编码为 23 个**，加 bot 会让校验直接报错；把它们塞进家庭域注册表还会违反 `DOC-LAYERS.md` §4.4「两域两张表不得合并」 | 不加 bot；改为让 `assets.json` 的 `intel-mini-01..05` 说清「与 bot 池是否同一批未确认」，并指向 `ops_config.json` |
| 2 | 「把 `control`/`billing`/`backup` 三项从全 `UNKNOWN` 归口」 | `registry_errors` **强制**这三项必须为 `UNKNOWN`，直到单独核验 | 不动这三项（归口属另一次显式核验，不在本波次） |
| 3 | 「补 NAS 实测值」 | 注册表**禁止出现 IPv4**（`registry_errors` 对整份 JSON 做正则扫描） | 填不含 IP 的规格（型号 / 服务端口 / 无 SSH / 容量不可读） |

> **教训**：方案文档本身也会说谎。写下「该怎么做」之后，必须去读那段代码的**校验规则**，否则写出来的指令可能一执行就违反仓库既有裁决。**这正是「声明与执行的缝隙」在文档层的同一形状。**

### 5.2 W0-3 的订正（2026-10-22 执行时发现方案本身写错四处）

执行 W0-3 时逐条复跑了 local-ops 门禁报出的 7 个 `new_red`，发现**本文 v2 的 W0-3 原始写法会把环境缺口固化成「已知的坏」**，而且漏掉了一个**比红更隐蔽**的问题。已订正后执行，此处留痕：

| # | v2 原始写法 | 为什么不行 | 订正后 |
|---|---|---|---|
| 1 | 「7 个 `new_red` **全部登记进 `KNOWN_RED`** 并写原因」 | 7 个里**没有一个是代码坏了**：4 个缺 `pytest`（且都是 pytest 风格）、2 个缺 `cryptography`、1 个（`test_magpie_menu`）是**过期快照读数**（单独跑 62 项全绿）。把环境缺口登记成白名单 = 从此没人再看；**白名单会比它要防的病更坏** | `KNOWN_RED` **保持为空**；先补环境（`pytest` 9.1.1 + `cryptography` 50.0.2 装到门禁解释器的用户 site-packages），补完 6 个直接转绿 |
| 2 | 完成判据 `known_red ≥ 7` 且新红为 0 | 这条判据**要求**把 7 个登记进白名单，等于把错误做法写成验收标准 | `known_red == 0` 且 `new_red == 0`，且**每个模块都被真正执行过**（不是「收集 0 个用例也算绿」） |
| 3 | 「门禁红从『17 failures + 51 errors』变为 0」 | 数字错：那 17 failures + 51 errors 是 **`test_magpie_recovery` 单个模块**的数字（127 项），不是整道门禁的数字（门禁整体是 7 个文件红）；且根因就是缺 `cryptography` | 补依赖后 `test_magpie_recovery`（127 项）与 `test_magpie_backup_prune`（30 项）**直接转绿**，全量门禁 **26/26 绿** |
| 4 | （v2 原文未提） | **漏了假绿**：旧 `run_module` 在 unittest 收集到 0 个用例时回退「直接执行脚本」。对自带 `main` 的脚本式测试是对的，但 **pytest 风格的模块直接跑不执行任何用例，退出码 0 → 门禁判绿**。补上 pytest 之后这 4 个模块会「显示全绿而一个断言都没跑」—— **红是显性的，假绿是隐性的，后者更糟** | 门禁内核改为三条路径（unittest / pytest 风格 / 脚本式），**收集到 0 个用例一律判红**；缺 pytest 报成环境缺口并判红；`run_module` 额外上报**实际**执行器，快照 `styles` 字段记事实 |

**顺带修掉的一个「声明≠执行」实例**：第一版实现里快照的 `styles` 用源码静态判定，把 `tests/test_test_all.py` 误判成 pytest 风格（因为它内嵌了含 `import pytest` 的源码字符串），而它实际走的是 unittest —— 静态启发式把「猜的」写成了「记的」。改为由 `run_module` 上报实际执行器后，实测分布为 **pytest 4 · script 1 · unittest 21**（26 = 4+1+21）。

> **教训（接 §5.1 的同一条）**：原文写的是「让门禁重新有效」，但门禁当时最严重的问题**不是红，而是假绿**。只照原文做（登记白名单）不仅修不好，还会把「已知挂起 7 个」变成新的常态。**照着方案动手之前，先去看真实读数。**

**执行 W0-3 时顺带确认的三条双机事实（影响后续所有 W0 项）**：

1. **本轮执行机是 Mac mini，不是 MBP** —— `hostname=Mac-mini`、tailnet `100.64.110.118`；MBP（`macbook-pro-brew` / `100.68.80.44`）是**远端对等机**。此前多轮「双机同步」记录里的「mini 已同步」，指的就是本机自己。
2. **MBP 的 `local-ops` 仓与 mini 不是同一个状态** —— MBP 上 HEAD 是本地 commit `b82878a`（**不在 `origin/main` 的线性历史上**），且有 **54 个未提交改动**（含 `lib/magpie_recovery.py` / `README.md` / `bin/magpie-recovery` —— 与本轮 W0-3 的改动**正面重叠**）。**本轮未触碰**：对它做 pull 会同时撞上历史分叉与文件冲突。mini 侧同仓只有 2 条未提交改动（`.gitignore`、`bin/magpie-quota-patrol.py`），已按纪律用独立 worktree 避开。
3. **门禁只跑在 mini 上** —— mini 的 crontab 有 `test-all`（07:23，用 `/opt/homebrew/bin/python3`），MBP 的 crontab **无** local-ops 条目；MBP 上还留着一份 2026-10-16 的旧门禁快照（24 模块 / 5 new_red），属**过期读数**，无人刷新。

### 5.3 W0-8 的订正（2026-10-22 执行时发现方案把「设计中的封锁」当成了「待修的缺陷」）

执行 W0-8 时先去了 MBP，读每日闭环的**真实产物**，而不是只信方案里的描述。四个来源对上了：

| 证据 | 内容 |
|---|---|
| MBP `~/Results/localbrain/2026-10-22/fx.json` | `{"status":"failed","exit_code":null,"stdout":"","stderr":"timeout"}` —— worker **接单了，但执行超时** |
| MBP `~/Results/localbrain/2026-10-22/102-browser-check.json` | `{"status":"succeeded","stdout":"{…\"quote_count\":10,\"first_author\":\"Albert Einstein\"…}"}` —— **真实数据，不是假绿** |
| MBP 自身 `curl` 三个数据源 | 全部 `http=200`（1.5–3.7s）—— **源没挂** |
| `docs/PROJECT-SUMMARY.md` §2 | VM101（`vm-code-01`）的**出向**被 `/etc/pve/firewall/101.fw` 的 `policy_out: DROP` 封死（`[RULES]` 无 OUT 规则）`[已验证]` |

于是结论与 v2 原文**完全不同**：

| # | v2 原始写法 | 为什么不行 | 订正后 |
|---|---|---|---|
| 1 | 归属 `local-ops` | fx / weather 的调度脚本是 **work-agent** 的 `scripts/daily_jobs.sh`，与 local-ops 无关 | 改为 work-agent |
| 2 | §5.0 表里标「零批准、可自主推进」 | 修出网要改 **PVE 防火墙**（危险动作，需你逐项批准），且你已在 `tasks/USER-ACTIONS.md` **#14 明确暂缓**，并接受「每日闭环持续 3/3 失败、巡检持续 exit 1」的代价 | 降级为「**只有一半**可自主推进」：只做超时预算 |
| 3 | 「修 fx / weather 两个失败任务，让 `FAILED_TASKS` 从 2 → 0」 | 它们**没有坏**：101 无出网是**设计中的封锁**，不是缺陷。任务该失败就失败 | 明确「回绿待 WISP 切换 ＋ 定稿 `101.fw`」；本轮只修另一个**真实缺陷** |

**本轮修的真实缺陷（与出网无关 —— 出网恢复后它依然存在）**：`weather.py` 的回退链最坏 `25 + sleep(2) + 25 + sleep(2) + 40 = 94s`，而 `daily_jobs.sh` 给 python 任务的 payload timeout 是 `60s` —— **即便 VM101 出网恢复，weather 仍会被 worker 在 60s 杀掉**，对外表现 `status=failed / stderr=timeout`，与「真的失败」**无法区分**。三层预算原本端到端不自洽：

```
任务内最坏 94s   >   payload timeout 60s   <   curl --max-time 120s
```

修法不是「把数字调大」，而是**把预算变成显式声明并机器校验**：任务文件声明 `budget-seconds`，新增 `tests/test_daily_jobs_budget.py` 校验「源码超时总和 ≤ 声明 ≤ payload timeout < curl `--max-time`」，**漏声明即失败**。落地值：payload timeout `60 → 120`、curl `--max-time` `120 → 180`、声明 fx `45` / weather `100` / browser-check `60`。6 项合同测试，**变异 5/5 全被抓住**，已接 CI。

> **教训**：方案把一个**设计中的封锁**（PVE 防火墙封出网，等硬件到货一并处理）写成了「待修的缺陷」，又把一件**用户已明确暂缓**的事写成了「零批准可自主推进」。**动手前先读产物** —— worker 返回的 JSON、日志、快照；不要只读方案的描述，描述会骗人，产物不会。

### 5.4 W1 验收线的前提订正（2026-10-22：「现在 = 0」其实是「读不到」）

W0 波次做完后开始核 W1 的前提，发现**方案 v2 的 W1 验收线里，前 3 条读数的「现在」值取自一份一个月前的过期产物**。

实测（`scripts/agent_cell_probe.py`，只读，不写任何文件）：

| 项 | 方案 v2 记的 | 2026-10-22 实测 |
|---|---|---|
| 读数产物 `generated_at` | —— | `2026-09-21T12:26:20Z`，**746 小时前** |
| `persistent_roles` | `total = 0` | `available:false` / `verdict:UNAVAILABLE` —— **读不到** |
| `agent_cells` | `active = 0` | `available:false` / `total:0` —— **读不到** |
| `semantic_lifecycle` | `EMPTY` / `null` | 同一份过期产物里的值 |

三件事叠在一起造成这个读数：

1. **读数产物停更一个月** —— `panorama-collect.py` 要求 `HEAD == refs/remotes/origin/main`
   **且**工作区干净，否则抛 `projection_code_root_not_current_main`。当前 `~/Workspace`
   的 HEAD 落后 `origin/main` **114 个 commit**、另有 43 条未提交改动 → 采集器
   **故意不产出无法归因的数据**。**这是对的 fail-closed 设计，不是 bug。**
2. **verifier 从未在真实状态目录跑过** —— 采集器的读数源就是 **verifier 的产物**：
   `~/Workspace/.omo/state/agent-cell/cell_states.json`（`panorama-collect.py:2390`）
   与 `~/Workspace/.omo/state/agent-cell/semantic/roles.jsonl`（`panorama-collect.py:2280`）。
   两个 verifier 的**默认输出路径与采集器的读取路径完全一致**（`bin/ssot/agent-cell-*.py`
   的 `DEFAULT_STATE_FILE` / `STATE_DIR`），所以路径**不是**问题 ——
   **问题是从来没人跑过它们**，产物因此不存在。
   （`omo.resident.cell_state` 写的是 `projects/omo/.omo/state/agent-cell/`，那是 OMO
   运行时自己的状态，与采集器的读数源不是同一套东西，**不构成路径冲突**。）
3. **机制本身是好的** —— 两个 verifier 都在 `bin/ssot/` 下（不在采集器找的 `bin/panorama/`），
   在**临时目录**里实测能跑通完整生命周期：
   `RoleRegistry → CapsuleStore → Workflow Mesh → Resident TaskQueue`，
   产出 `roles.jsonl` / `capsules.jsonl` / receipt / `task-queue.sqlite3`，
   `external_side_effects: none`。写方侧 `memory-network/published.jsonl` 已有
   **8 条真实记录、2 个 cell_id**（`cell-001` / `cell-002`，2026-10-18）。

**订正**：W1 验收线加一条**前置** —— 读数必须带 `generated_at` 且在有效期内；
**「读不到」不得当成 0**。两者都由 `scripts/agent_cell_probe.py` 机器判定
（`--fail-on-stale` 退出码 2 / `--fail-on-unreadable` 退出码 3，17 项合同测试，
变异 6/6 抓住）。

**W1 的第一步因此改了**：不是「让 0 变成 ≥1」，而是**先把读数链路接通** ——

| 步 | 动作 | 边界 |
|---|---|---|
| 1 | 在真实状态目录跑一次两个 verifier（**默认路径，无需参数**）：`python3 bin/ssot/agent-cell-pool-live-smoke.py --json` 与 `python3 bin/ssot/agent-cell-semantic-smoke.py --json` | 该目录**已被 `.gitignore:129` 忽略**，不污染仓库；verifier 自报 `external_side_effects: none`。✅ **2026-10-22 已执行**（详见 §5.8）：两个都 `ok: true`，`~/Workspace` 的 `git status` 前后完全一致 |
| 2 | 探针**直接读该目录的真实产物** → `persistent_roles.total` / `agent_cells.total` 立刻有真值 | 只读；**不必等第 3 步**。✅ 已做：cell 1 个 · roles 2 行 · receipt 1 行 |
| 3 | 让 `~/Workspace` 回到 `HEAD == origin/main` 且工作区干净 → 采集器才肯刷新 `agent-brief.json` | 撞另一条会话的 dirty（**本轮复核：39 条、仍落后 114 commit**），**需你给窗口**（＝W0-5） |
| 4 | 重跑 `panorama-collect.py`，让下游面板读的那份 `agent-brief.json` 也变真 | 只写 gitignored 的 `runtime/dashboard/` |
| **5（新增）** | **状态目录收敛**：让 omo 运行时与采集器指向**同一个** agent-cell 状态目录 | ⚠ **不做这步，第 4 步读到的 cell 也只是 smoke 跑出来的** —— 运行时的真实 cell 永远到不了读数（§5.8）。改动落在 **omostation 仓**，且要与那条会话协调 |

> **教训（第四例，同一个病）**：W0-3 把「缺依赖」读成「测试坏了」；W0-8 把「设计中的封锁」读成「任务坏了」；W1 把「**读不到**」读成「**系统里没有**」。**病根是同一件事 —— 拿一个没有新鲜度标记的读数当现状。** 所以 W0-6 那个探针的思路要推广到所有当验收基线的读数上：**带 `generated_at` ＋ 区分「读不到」与「真的是 0」**。

**第 5 条读数（bot 池工单）另有一处「无法观测」**：核实它时发现，`lb-task` worker
**只有 `POST /jobs`，没有读端点**；而登录 bot 也不通 —— root 密码认证已被
`PermitRootLogin prohibit-password` 禁用，MBP 的公钥**未注入** bot 的 `authorized_keys`
（密钥与密码两种方式都实测被拒）。所以「bot 池有真实工单与回执」这条验收线
**目前既不能判定、也不能推进** —— 它缺的不是工单，是**一个读得到工单的通道**。

同时量到一条**新的、行动相关**的事实：bot-05 的机器**活着**（ICMP 0% 丢包、TCP:22 通），
但 **`lb-task` worker 的 `:8080` 没有监听**；bot-01~04 的 `/health` 全部 `200`
（`uptime_seconds ≈ 31350` → 这 4 台的 worker 是今天约 14:15 起的）。
**派工到 bot-05 会失败。** 细节与修复入口见 `tasks/USER-ACTIONS.md` #16。

### 5.5 W1 ① 选取规则的订正（2026-10-22：「本周新增」这条规则选出 0 条）

W1 第 ① 步写的是「`~/Documents` 中本周新增/变更的 **N** 个文件（**一个明确的选取规则，
先窄后宽**）」。**「明确的规则」和「N」当时都没有数字** —— 于是那行字不可执行，
而方案自己在同一段里担心「绝不全量跑 22 万 docx」。

实测（`scripts/curation_candidates_probe.py`，只读，一次遍历量三个窗口）：

| 口径 | 近 7 天 | 近 14 天 | 近 30 天 |
|---|---|---|---|
| **纳入集**（`public` + `internal`，已排除单位域与家庭域） | **0** | **108** | **455** |
| 被排除的单位域（`unit-restricted`） | **18** | 505 | 569 |
| 被排除的家庭域（`home-private`） | 0 | 13 | 16 |

按域（纳入集 = 内部域；单位域/家庭域已排除）：

| 域 | data_class | 总文件 | 14 天 | 30 天 |
|---|---|---|---|---|
| `vault` | internal | 224,878 | **92** | **429** |
| `shared` | internal | 182 | 6 | 14 |
| `personal` | internal | 27,474 | 4 | 5 |
| `cockpit` | internal | 866 | 2 | 3 |
| `creative` | internal | 719 | 2 | 2 |
| `opc` | internal | 81 | 2 | 2 |

**两个决定性事实**：

1. **「本周新增」在当前数据上选出 0 条** —— 主环**第一周就会空转**。
2. **本周的知识变更全部落在单位域**（18 条），纳入集是 0。也就是说：若策展管道
   **不按 `data_class` 过滤**（正是 §3.1 第 6 条待点头那条要解决的），它第一周
   **只会吃到单位资料** —— 既违反不变量 ②「单位域事实不自动进家庭域管道」，
   也说明 §3.1 第 6 条不是「加个字段」，而是**主环能否启动的前置**。

**订正后的选取规则（建议，待你点头）**：

> ⚠ **本节规则已被 §5.7 二次订正**：规则里的数字都是对的，但**选出来的东西不对**
> （14 天 108 条候选里 **自指 100%、文档燃料 0** —— 会把管道自己的输出喂回管道）。
> **必须再加一条「来源层过滤」才可用。** 下面这段保留作为订正链的一环。

- **不用「本周新增」**（= 0，空转）。改用 **mtime 窗口 ＋ 条数上限**双约束：
  取**近 14 天**内、类型 ∈ {`docx`, `pdf`, `md`}、且 **data_class ∈ {`public`, `internal`}**
  的文件，按 mtime 倒序取前 **N = 15** 条（对应 ⑥「你每周一次裁决」的人工量）。
  14 天窗口有 **108** 条候选 —— 够挑，不会淹没。
- **先窄后宽**：`vault` 占 30 天候选的 **94%**（429/455），只看数量会几乎全是 `vault`。
  建议**第一周只用 `shared` + `personal` + `creative` + `opc` + `cockpit`**
  （近 14 天共 **16** 条），先把「策展 → 蒸馏 → 裁决 → 回流」这条链走通，再放开 `vault`。
- 落 inbox 时**必须带来源路径与 mtime**（方案原文已有），探针的 `--max-per-domain`
  就是这个形态的直接产物。

**探针回答不了的**（别把它当结论）：14 天窗口里 `vault` 那 92 条**具体是什么、值不值得策展**
—— 那要人看。探针给的是**可数的候选集**，不是**值得策展的清单**。

> **教训（第五例，同一个病的另一面）**：这一轮又踩到同一个坑 —— 方案写「一个明确的选取规则」，
> 却没给数字，于是那行字**不可执行**，执行时会退化成方案自己担心的「全量跑 22 万 docx」。
> **凡是规则里带数量的地方，都必须能被一个只读探针数出来**，否则它就是装饰。
> （W0-6 的探针思路，第三次推广：台账 → 门禁 → 选取规则。）

### 5.6 W1 ② 的订正（2026-10-22：「蒸馏这一步是空的」这句话本身是错的）

原方案写的是：

```
② 蒸馏（v2 新增：这一步现在是空的，必须先跑通）
   kems-intake.py（补 frontmatter）→ kems-real-distill.py / kems-fusion.py
   → _knowledge/<50-concepts|30-execution|10-systems>/*.md
```

实测（`scripts/kems_pipeline_probe.py`，只读）后，**这句话四处都不对**。逐条订正：

**订正一：「是空的」是错的 —— 它跑通过，只是从来没有被调度。**

- 机器侧产物确实在：12 个域都有 `~/.kems-pilot/domains/<域>/instances.yaml`，
  合计 **133 条实例**（探针与独立 `grep` 双向核对，逐域一致）；`~/.kems-pilot/evidence/` **88 份**。
- 管道状态快照 `domains-pipeline-status.json` `asof: 2026-10-09` → 停更 **13 天**。
- **根因不是「跑坏了」，是「从来没有调度」**：本机 `crontab` **35 条**里**没有一条**跑蒸馏链；
  唯一带 kems 的是 `04:30` 的 `mof-kems-bridge.py --freshness` —— 那是**新鲜度检查**，不是蒸馏。
  停更那天，就是有人手工跑的最后一次。

**订正二：上一轮口述的实例数是错的（正好差 2 倍）。**

- 上一轮我口述「work-docs≈64、work-weijian≈34…合计约 266 条、纳入集约 110 条」。
- 实测：**合计 133 条**（internal **55** · unit-restricted **68** · home-private **10**），
  **纳入集 55 条**。逐域实测：
  `work-docs 32 / work-weijian 17 / creative 16 / cockpit 12 / vault 10 / family 10 /
  work-guozhuan 9 / opc 7 / shared 6 / work-liyongke 6 / personal 4 / work-contracts 4`。
- 差**恰好 2 倍** —— 每条被数了两遍。**这是同一个病的第七例**：拿没有新鲜度标记、
  也没复算过的读数当事实。数字不进台账，除非本机复算过。

**订正三：`_knowledge/<50-concepts|30-execution|10-systems>/` 不是幻觉 —— 它存在；但 kems 根本不写那里。**

- 这三个目录**确实存在**：`~/Documents/@学习进化/_knowledge/` 下 —— `50-concepts` **81 个文件**
  （最新 2026-10-09）、`10-systems` **327 个文件**（2026-09-17）、`30-execution` **8 个文件**
  （2026-09-17），合计 **416 个文件**。
- 上一轮我写「这三个目录从未存在过」是**错的** —— 只看了 `~/Workspace/.omo/_knowledge/`
  与 `~/Documents/_knowledge/`，没扫各域。**这是第八例**，而且是**写进方案里的那一次**。
- 但方案指向的**确实是错的那一个副本**。kems 蒸馏链**从不写** `_knowledge/`：
  - `kems-domain-matrix.py:32` → `OUT_DIR = ~/.kems-pilot/domains`
  - `kems-follow.py:163` → **显式排除** `_knowledge` 不扫
  - `kems-fusion.py:208,225` → **只读** `_knowledge/...md` 当输入源
- 真实结构是**两条平行线**，中间没有自动连接：

  ```
  原始资料 →（人工归档）→ 域/_knowledge/  ┬→（人工阅读引用）→ 知识库
                                        └→ kems 蒸馏 → ~/.kems-pilot/（机器实例注册表）
  域/_control/（控制面）─────────────────┘
  ```

- **W1 ② 的真实缺口因此不是「把蒸馏跑起来」，而是两件不同的事**：
  1. **蒸馏链没有调度** —— 手工跑，跑完就停（补一条 cron / launchd）。
  2. **机器产物不回流** —— `~/.kems-pilot/` 里那 133 条实例，**永远不会**变成
     `~/Documents/<域>/_knowledge/` 里的知识条目。回流要显式定义：谁写、写到哪、怎么裁决。

**订正四：「① 与 ② 之间少了一步」—— 那一步现在有名字了，而且它只发生过 2 次。**

- 蒸馏输入 **99% 是域内控制面**，不是策展选出的原始 docx：
  `_control/TIMELINE.md`（9 个域）· `_control/key-milestones.yaml`（7）·
  `_control/STATUS.md`（3）· `_control/项目口径.yaml`（2）。
- **唯一的例外有 2 条，都在 `work-guozhuan`**，它们的 `source:` 指向 `_knowledge/` 里的**原始文件**
  （`2026-07-21-桌面归档.md`、`42-两重项目/工期计划表1.docx`）。
- 也就是说：**「人工把原始资料归档进域的 `_knowledge/`」就是那一环** —— 它真实存在，
  但**只发生过 2 次**，靠人工记忆触发，没有任何机制提醒，也没有候选清单可依。

**订正后的 ②**：

```
② 蒸馏（**订正：不是「空的」，是「跑过但没调度、且产物不回流」** —— 详见 §5.6）
   人工归档：策展选中的原始件 → 域/_knowledge/<NN-主题>/    ← 唯一需要人动手的一步
     ⚠ 按域的既有命名惯例（NN-<主题>），不是新造一套
   kems-intake.py（补 frontmatter）→ kems-real-distill.py / kems-fusion.py
     → ~/.kems-pilot/domains/<域>/instances.yaml ＋ evidence/*.json   ← 机器侧产物
   ⚠ **产物从不自动回流到 _knowledge/** —— 回流要显式定义（谁写、写到哪、如何裁决）
   ⚠ **链无调度** —— crontab 35 条里 0 条跑它；跑过但停在 2026-10-09
   ⚠ 每一步都必须带来源路径 + 指纹，否则后面无法裁决
```

> **教训（第七、八例）**：这一轮我把「**跑过但停更**」读成「**没跑过**」，
> 又把「**目录存在**」读成「**目录是幻觉**」，还把一个**口述的数**当成了事实。
> 三处都源于同一个动作：**没有当场复算**。
> **推广规则的第三版（第四个探针）**：凡是「跑过没有 / 有多少 / 在哪里」的判断，
> 都必须由一个**只读探针当场数**，不能引用上一轮的口述 —— 口述的数字会**精确地**翻倍或凭空消失。
>
> （探针三连 → 四连：台账 → 门禁 → 选取规则 → 蒸馏链。
> 四个探针都配了合同测试 ＋ 变异验证 ＋ 接 CI。）

### 5.7 W1 ① 的第二次订正（2026-10-22：规则本身会让主环自转）

§5.5 已把「本周新增」换成可执行的数字规则：

> 近 14 天 ＋ {`docx`,`pdf`,`md`} ＋ `data_class ∈ {public,internal}`
> ＋ 按 mtime 倒序取前 **15** 条；第一周先只用 `shared`/`personal`/`creative`/`opc`/`cockpit`（14 天共 **16** 条）。

**把这条规则真跑一遍，它选出的 16 条是：**

| 域 | 选中的文件 | 实际是什么 |
|---|---|---|
| `shared` | 4 条 `@公共/_storage/05-交付区/06-KEMS知识工程/*.md` | **kems 管道自己的交付物** |
| `shared` | `_control/TIMELINE.md` | 管道自己的记账 |
| `personal` | `_knowledge/索引目录/全局文件索引.md`（4.3 MB）＋ `知识面目录摘要.md` | 机器生成的索引 |
| `personal` | `_control/TIMELINE.md` ＋ `_control/STATUS.md` | 管道自己的记账 |
| `creative` / `opc` / `cockpit` | 各 2 条，**全是** `_control/TIMELINE.md` ＋ `_control/STATUS.md` | 管道自己的记账 |

**16 条里 12 条是 `_control/` 记账，4 条是 kems 自己的交付物 —— 没有一条是人类原始资料。**

把纳入集 14 天的**全部 108 条**候选，按域内**权威分层模型**
（`~/Documents/@公共/_control/DOMAIN-META-MODEL.md` §3：控制面 `_control/` ／
事实面 `_entities/` ／ 知识面 `_knowledge/` ／ 资料面 `_storage/`（`inbox/` = 新到待处理）
／ 归档 `_archive/` ／ 瞬时 `_generated/`）归类：

| 来源层 | 条数 | 是什么 |
|---|---|---|
| `_knowledge/` 知识面 | 82 | 已加工产物（含 87 MB 的 `全局文件索引.md`） |
| `_control/` 控制面 | 17 | 状态机与队列 —— 管道自己的记账 |
| `_storage/05-交付区/` 交付物 | 4 | 管道自己的交付物 |
| `_generated/` `_outputs/` `_external/` `_gates/` | 4 | 机器输出 |
| `_entities/` 事实面 | 1 | 派生断言 |
| **文档燃料**（`inbox/` ＋ 资料面） | **0** | — |
| **记录燃料**（域根工作记录） | **0** | — |

**自指率 100%，文档燃料 0。** 换句话说：**按 §5.5 的规则跑，主环第一周会把管道自己的输出喂回管道**
—— 正是蓝图 §6 警告的「环 III 治理自指」。

**那「新到待处理」到底在哪？** §3.4 明写 `_storage/` 的 `inbox/` 是「新到待处理」。实测纳入集 6 个域：

| 域 | inbox 位置 | 文件 | 内容 |
|---|---|---|---|
| `@公共` | `_storage/inbox/` | 1 | `inbox-manifest.md`（**manifest 本身**） |
| `@个人` | `_storage/inbox/` | 1 | `inbox-manifest.md` |
| `@学习进化` | `_storage/inbox/` ＋ `_inbox/` | 1 ＋ 2 | `inbox-manifest.md` ＋ `CLAUDE.md` |
| `@创意创作` / `@驾驶舱` | `_storage/inbox/` | 各 1 | `inbox-manifest.md` |
| 全部 | `_storage/01-Inbox/` | **0** | — |

**6 个文件，全是 manifest 与 `CLAUDE.md` 本身，没有一条真实资料 —— 纳入集的资料入口是空的。**

**那 60 天窗口呢？** 自指率降到 58%，但：
- **文档燃料仍只有 4 条**
- **记录燃料 461 条** —— 其中 **`cockpit` 423 条**（`CARDS/` 410 条：债务 351 / 任务 30 /
  交付 12 / ideas 6 / _manual 5 / researchs 3 / habits 1，另 13 条为域根文件），
  其余 **38 条**来自 `opc` 17 · `personal` 6 · `vault` 6 · `shared` 5 · `creative` 4

**纳入集里唯一活着的东西是卡片记录，不是文档。**

**订正后的 W1 ①**：

```
① 感知端（**二次订正，见 §5.7**）：规则必须加一条**来源层过滤**，否则主环自转
   ✗ 只按「mtime 窗口 + 类型 + data_class」→ 实测 14 天 108 条，**自指 100%**、文档燃料 0
   ✓ 候选来源层 ∈ {inbox, material}（域内权威分层模型 §3）→ 实测 14 天 **0** 条
   ✓ 候选来源层 ∈ {working}（工作记录，cockpit CARDS）→ 实测 60 天 **461** 条
   → **结论：纳入集里的「知识策展」目前没有燃料；有燃料的是「周回顾」（卡片记录）。**
```

**因此 §2 的 A3「主环选知识策展还是工程 dogfood」这个待拍板项，选项变了** ——
不再是「策展 vs dogfood」，而是「**以卡片记录为主环（周回顾）**」还是
「**先建立资料入口（让新资料真的落进 inbox），再做策展**」。两条路的实测依据都在上面。

> **教训（第九例）**：§5.5 那一轮的教训是「规则里没数字」；这一轮的教训是
> **「规则里全是数字，但数字没指向对的东西」** —— 14 天 / 15 条 / 5 个域，
> 每个数都精确，而选出来的是**管道自己的回声**。
> **推广规则的第四版**：规则不只要能被探针**数出来**，还要能被探针**验明身份**
> —— 候选必须带**来源层**，且「自指率」与「燃料量」必须进验收线。
> 为此探针新增：`--exclude-layers`、`--fail-on-self-reference`（退出码 3）、
> `--fail-on-no-fuel`（退出码 4）。
> （探针四连 → 五连：台账 → 门禁 → 选取规则 → 蒸馏链 → **来源层**。）

### 5.8 W1 第一步第 1 步已完成，并牵出第三个前置（2026-10-22）

§5.4 把 W1 第一步拆成两步：**第 1 步**在真实状态目录跑一次 verifier（创建持久状态），
**第 2 步**让 `~/Workspace` 回到干净 main（＝W0-5）。**第 1 步本轮已完成**（用户已授权）：

| 动作 | 结果 |
|---|---|
| `python3 bin/ssot/agent-cell-pool-live-smoke.py --json` | `ok: true` · `cell_id: cell-0ae88a78b6bc` · `total_cells: 1` · `external_side_effects: none` · `value_claim: NOT_PROVEN` |
| `python3 bin/ssot/agent-cell-semantic-smoke.py --json` | `ok: true` · `run_id: semantic-smoke-20261022T155435Z-af2c15ab54` · `task_id: 68c3d169…` · `receipt_digest: sha256:e299671d…` |
| 写入位置 | `~/Workspace/.omo/state/agent-cell/`（`.gitignore:129` 已忽略） |
| **污染核验** | `~/Workspace` 的 `git status` 前后**完全一致**（39 条 dirty，md5 相同）→ 零污染 |
| 读方产物 | **真的存在了**：cell 1 个 · `roles.jsonl` 2 行 · receipt 1 行 |
| 聚合读数 | `agent-brief.json` **仍过期 747 小时** —— 采集器 fail-closed（HEAD≠origin/main ＋ 工作区脏），**W0-5 未解** |

**但这一步牵出了第三个前置（第 10 例）——「状态目录分叉」。**

- omo 运行时 `projects/omo/src/omo/resident/cell_state.py`：
  `ROOT = Path(__file__).resolve().parents[3]` → **`~/Workspace/projects/omo/`**
- verifier 与采集器 `~/Workspace/bin/ssot/agent-cell-*.py`：
  `ROOT = Path(__file__).resolve().parents[2]` → **`~/Workspace/`**
- 于是：**运行时写 `projects/omo/.omo/state/agent-cell/`，采集器读 `~/Workspace/.omo/state/agent-cell/`
  —— 两个不同的目录。**
- 后果：**即使 W0-5 解开、采集器能刷新读数，读到的 cell 也只可能是 verifier（smoke）跑出来的**；
  运行时的真实 cell（`published.jsonl` 里的 `cell-001` / `cell-002`）**永远到不了读数**。
- 而且运行时侧的 `cell_states.json` **本身就是 `{}`**（空）—— 运行时的 cell 信息只落在
  `memory-network/published.jsonl` 这条**另一条机制**上。

**探针已能自己发现这件事**（不靠人记得）：

- `derive_runtime_state_dir()` —— **从源码推导**运行时写方目录
  （`Path(__file__).resolve().parents[N]` 的语义：parents[0] 是文件所在目录，
  从文件路径上跳 **N+1** 级；且 `resolve()` **解析符号链接**，不能拿 `abspath` 顶替）
- 新增 `--fail-on-path-divergence`（退出码 **5**）；输出里直接喊出「⚠ 状态目录分叉」
- 合同测试 20 → **30 项**，**变异 9/9 抓住**，已接 CI

**W1 第一步的完整状态**：

| 步骤 | 状态 | 阻塞点 |
|---|---|---|
| 第 1 步 真实目录跑 verifier | **已完成** | 无（零污染） |
| 第 2 步 Workspace 回到干净 main | **阻塞**（＝W0-5） | 落后 114 commit ＋ 39 条 dirty（另一条会话） |
| **第 3 步（新增）状态目录收敛** | **未做** | 需改 **omostation 仓**（不是本仓），且要与那条会话协调 |

> **教训（第十例）**：**读数链路接通 ≠ 读数正确。**
> §5.4 那轮查的是「verifier 的默认输出路径与采集器的读取路径一致」—— 这**是必要条件，不是充分条件**：
> 真正要一致的是**运行时**与采集器，而运行时在 `projects/omo/` 里（另一个 ROOT）。
> **推广规则的第五版**：接线检查必须覆盖**每一个生产者**，
> 而且路径要**从源码推导**，不能写死在检查工具里 —— 写死的那份本身就是第 9 例（声明与执行脱节）的产物。

### 5.9 A3 拍板落地 ＋ 选完就发现燃料本身出了问题（2026-10-23）

**拍板结果**（2026-10-23 00:07 问卷**超时自动采纳推荐项** —— 按既有规矩记为**工作假设**，
不是亲口确认；与 §2 的 A1–A4 同级，任一条翻案都要改 §5 W1 的排序）：

- **A3 主环 = 以卡片记录为主环（周回顾）** —— 读 `@驾驶舱/CARDS/` 的债务 / 任务 / 交付，
  做每周一次的真实裁决。
- **单位域边界 = 维持严格边界** —— 知识摄入必须带 `data_class`，单位域**默认不进主环**
  （不变量 ② 原意）。**§3.1 第 6 条不变量据此视为已点头**（仍标注为工作假设）。

**但选完当场就发现：主环的燃料本身出了问题。**

新增 `scripts/card_records_probe.py`（只读）实测：

| 读数 | 值 |
|---|---|
| 可见卡片（`@驾驶舱/CARDS/**.md`，排除 README） | **408 张** |
| —— **唯一 id** | **392**（**7 个 id 重复** → 身份不唯一；对比必须按 id 而非张数） |
| —— debts / tasks / deliverys | 351 / 30 / 12 |
| —— ideas / researchs / habits / _manual | 6 / 3 / 1 / 5 |
| status 分布 | identified **303** · closed 47 · 无 status 31 · planned 11 · active 10 · in_progress 5 · published 1 |
| **未关闭** | **361 张**（其中 **303** 张只是「已识别」，还没开工） |
| 最新 mtime | **2026-09-17**（35 天前）→ **产出侧已停** |
| SSOT 库 `~/Workspace/data/cards/cards.db` | **2 行**（2026-10-11 / 10-12 的两条 `DEBT-ENFORCE-*` 违规卡），`card_history` **0** |
| ⇒ **孤儿记录（按 id 比对）** | **392 张**（可见卡不在 SSOT 里）＋ **2 张**反向缺失（SSOT 里有、文件里没有） |

**根因线索**：每张卡片头部自报「此文件由 `cards generate` 从 SQLite 自动生成……
**SSOT 在 `data/cards/cards.db`**」—— 而那个库里**已经���有它们**。
即：**SSOT 被换成了一个只含执行器违规卡的新库**，文件系统上的 408 张是一份
**2026-09-17 的孤儿快照**。（`~/Workspace/data/_index/gc-policy.json` 只覆盖 `data/tmp`，
**不覆盖卡片** → 不是 GC 干的。）

**修复杠杆（已备好，未执行）**：`projects/omo/src/omo/omo_cards_migrate.py` 的 `cmd_migrate`
——「Import v1 CARDS/*.md files into SQLite」。**那是写 SSOT，需你点头**
（且要先确认与现有 2 行的冲突处理）。

**W1 第一步现在有四个前置**：

| 步 | 动作 | 状态 |
|---|---|---|
| 1 | 真实目录跑 verifier | ✅ **已完成**（零污染） |
| 2 | Workspace 回到干净 main（＝W0-5） | ⛔ 阻塞（落后 114 commit / 39 dirty） |
| 3 | 状态目录收敛（运行时 vs 采集器） | ⬜ 未做（落在 omostation 仓） |
| **4（新增）** | **卡片 SSOT 回灌** ＋ **恢复卡片产出侧** | ⬜ 未做（需你点头） |

**W1 主环的起步形状因此明确**：第一周不跑「策展文档」，跑「**周回顾**」——
从 361 张未关闭卡里挑出**本周真正在动的那几张**
（`active` 10 ＋ `in_progress` 5 ＝ **15 张**，正好落在方案里「每周一次裁决」的人因量级内），
做一次真实裁决。**但前提是这 15 张卡的 SSOT 是通的** ——
否则裁决结果无处落库，周回顾就只是一次没有回执的阅读。

> **教训（第十一例）**：**选了燃料，验燃料。**
> 上一轮的教训是「规则里的数字没指向对的东西」；这一轮是
> 「**选对了方向，却没验那个方向上的东西是不是还活着**」——
> 461 条记录燃料里，**406 条已经不在 SSOT 里了**。
> **推广规则的第六版**：凡是选作主环燃料的数据面，都要有一条
> **「燃料新鲜度 ＋ 燃料与 SSOT 一致」**的机器读数；
> 两者任一不过关，**主环就不算启动**。
> （探针六连：台账 → 门禁 → 选取规则 → 蒸馏链 → 来源层 → **卡片燃料**。）

### 5.10 卡片产出链的三处断点（2026-10-23：查清了 A3 的燃料为什么不更新）

§5.9 记的是燃料**坏了的现象**（408 张孤儿、产出停在 2026-09-17）。这一轮把**原因**查清了 ——
产出链上有**三处断点**，任何一处断了，燃料都不会更新：

| 断点 | 实测 | 证据 |
|---|---|---|
| ① **创建侧无调度** | crontab 与 launchd 里 **0 条**卡片相关条目。唯一还在写库的 `projects/ecos/src/ecos/ssot/tools/mof-enforce.py:253`（分层违规检查 → 造 `DEBT-ENFORCE-*` 卡）**既无 cron 也无 launchd** → 只在有人手动/agent 跑时才写（最近 2026-10-11 / 10-12） | `crontab -l`、`~/Library/LaunchAgents/` |
| ② **发布侧无调度** | `cards generate` / `cards daemon` 同样 **0 条**调度 → md 视图停在 2026-09-17 | 同上 |
| ③ **发布侧不清陈旧** | `cmd_generate` **只写不删**，且只生成 `status NOT IN (done,resolved,discarded,archived,superseded,cancelled)` 的卡 → SSOT 空了以后，**408 个孤儿 md 会永远留在盘上**，而每个都自称「SSOT 在 `data/cards/cards.db`」 | `omo_cards.py:505-572` |

**外加一条：卡片审计从来没审计过任何东西。**

`omo_audit_cards.py:22-26` 的 `DEFAULT_DB_PATHS` 列了三个候选路径：
`~/Documents/@驾驶舱/data/cards/cards.db` · `~/Documents/驾驶舱/data/cards/cards.db` ·
`~/.cards/cards.db` —— **三个都不存在**；真正的库在 `~/Workspace/data/cards/cards.db`
（由 `omo_cards.py:23` 的 `parents[4]` 推导）。于是 `find_card_db()` 必然返回 None。

**这一处是好的**：审计工具**诚实地**报了 `error: "no card db found"` ＋ `stale: 1`，
**没有**把「读不到」说成「0 张卡」。但后果是**卡片子系统从未被真正审计过** ——
每次都只能报「找不到库」，而**没人读那条错误**。

**探针已能自己发现这三条**（`scripts/card_records_probe.py`）：

- `--fail-on-no-scheduler`（退出码 **4**）：产出链两侧都没有 cron/launchd 条目 → 判红
- **SSOT 路径一致性**：从源码推导 `omo_cards.py` 声明的路径，与 `omo_audit_cards.py`
  的候选路径表比对 → `audit_can_find_ssot = False` 时判红
- 新增 `--crontab-file` / `--agents-dir` 注入开关（便于复核备份与做门禁测试）
- 合同测试 25 → **36 项**，**变异 23/23 全部抓住**

**因此卡片系统要恢复成「活的燃料」，需要四件事（按顺序）**：

| # | 动作 | 风险 | 授权 |
|---|---|---|---|
| 1 | **回灌 SSOT** —— `omo_cards_migrate.py` 的 `cmd_migrate` 把 392 张孤儿导回库 | 写 SSOT | **需你点头** |
| 2 | **补发布侧调度** —— 一条 cron 让 `cards generate` 定期跑 | 写 md 视图 | **需你点头** |
| 3 | **补创建侧调度** —— 让 `mof-enforce` 之类的检查定期造卡 | 写库 | **需你点头** |
| 4 | **修 `cmd_generate` 不删陈旧文件**的缺陷（否则孤儿会再攒一轮） | 改 omostation 仓 | 落在 omostation 仓（另有 dirty） |

> **教训（第十二例）**：**诚实报错 ≠ 检查有效。**
> `omo_audit_cards.py` 找不到库时**没有**把「读不到」说成「0 张卡」—— 这点是对的；
> 但它让「卡片审计」这个能力**长期处于「找不到库」状态而无人察觉**，
> 因为**没人读那条错误**。
> **推广规则的第七版**：**「报错」也要有读数。**
> 一个子系统的健康检查若长期只报同一条错，它的结论是
> 「**这个检查从来没跑成过**」，而不是「**检查通过了**」。
> —— 这正是第 4 条不变量「只读报告器不获得写能力」的对面：
> **只读报告器还得保证「有得可报」。**

### 5.11 周回顾首批：把「本周在动」变成可裁决的读数（2026-10-23）

§5.10 查清了**燃料为什么不更新**。这一轮解决的是**另一个问题**：
**就算燃料是新的，周回顾该怎么算「这一周有几件事」** ——
因为「主环 = 周回顾」要裁决的是**事项**，不是**卡片**。

先说结论（**全部实测，探针 `scripts/card_records_probe.py` 的 `--review-batch` 段**）：

| 口径（`--review-types`） | 状态集合内 | 类型范围内 | 确定同项归并 | 疑似同项 | **合并后** |
|---|---|---|---|---|---|
| `debts,tasks,deliverys`（默认） | 15 张 | **10 张** | 10 件事 | 5 对 / 3 组 | **6 件事** |
| `+habits` | 15 张 | 12 张 | 12 件事 | 6 对 / 4 组 | **7 件事** |
| `all`（对照口径） | 15 张 | 15 张 | 15 件事 | 6 对 / 4 组 | **10 件事** |

> **「15 张卡 = 10 件事」这句话是错的。** 15 是**状态集合内**的卡片数；
> 10 是**合并疑似同项之后**的事数 —— 而 10 这个数字只在**默认口径**下成立。
> 换成全类型就是 **15 张卡 → 10 件事**；换成含 habits 是 **12 张卡 → 7 件事**。
> **一个没写口径的数字，不能当验收基线。**

**这一轮实测出的四件事（都属于「声明与执行之间的缝隙」）**：

| # | 发现 | 证据 | 后果 |
|---|---|---|---|
| ① | **卡片类型有两个互不认账的字段**：目录名是**复数**（`tasks`/`debts`/`ideas`），frontmatter 的 `type` 是**单数**（`task`/`debt`/`idea`）；且 `_manual/` 是**来源标记**（手工留档）**不是类型** —— 实测 `_manual/` 里住着 4 张 `type: task` 的卡 | 全库交叉表：`debts×debt=320`、`debts×(空)=31`、`_manual×task=4`、`_manual×habit=1` | **只按目录过滤会丢 4 张卡；只按 frontmatter 过滤会得到假 0**（实测 `type ∈ {debts,tasks,deliverys}` → **0 张**） |
| ② | **31 张卡既没有 `type` 字段也没有 `status`** —— 它们**全部**是 `DEBT-ENFORCE-*` 自动违规债（318 张里 287 张 `identified` ＋ 31 张无 status） | `scan_cards` 的 `records_missing_type` / `status_counts['(无 status)']` | 卡片生成器的**早期批次**与执行器违规债混在同一目录 —— **卡片目录不是干净的分类空间** |
| ③ | **同一件事有多张卡**（两套 id 方案并存：`TASK-2026-07-21-001` 与 `CARD-2026-07-21-001`），实测首批 15 张里 **5 对疑似同项** | 三组：家庭紧急联系人协议 ×3、双架构 P53 ×2、EX05 ×2（+ habits 时再加 SIGNALS ×2） | **张数 ≠ 事项数** —— 直接按卡数裁决会把一件事数两遍 |
| ④ | **疑似同项的判定站在阈值边上**：家庭组三对 coverage = **0.54 / 0.82 / 0.64**，阈值 0.5 —— 最低那一对**只高出 0.04** | `group_work_items()` 的 coverage 实测 | 阈值稍微一动，这 3 张卡就会散成 3 件事 —— **阈值必须可调、可复算** |

**因此卡片探针加了三件事（都是只读）**：

1. **三道滤网，每道剔除量单独可数**：`status ∈ {active, in_progress}` → **15 张**；
   类型范围外剔除 `habits=2 / ideas=2 / researchs=1` → **10 张**；
   剔除 `DEBT-ENFORCE-*` → 本批 **0 张**（自动债全在 `identified`，**没进首批** ——
   这条滤网**在本批上不起作用**，不能拿它当「防住了 318 张」的证据）。
2. **两级去重，都只报告不合并**：
   ① **确定同项** = 归一化标题**完全相同**（本批 0 例）；
   ② **疑似同项** = 公共子串 ≥ 6 字 **且** 占较短标题 ≥ 50% **且** 非纯数字
   （日期 `20260605` 不算同项证据）—— **只报告，交人裁决**。
3. **新门禁 `--fail-on-empty-review`（退出码 5）**：周回顾首批**读不到**（目录不存在）
   与**真的是 0 件事**分开报错，**两者都判红**。

> **必须说清的规则边界（去重是「词面」信号，不是语义判断）**：
> 本批里 **「DEBT-009 双架构统一并入 Workspace P53」** 与
> **「双架构模型统一路线图：5+3+1 与 L0-L4+X1-X3 认知负担」**
> 讲的多半是**同一件事**，但两者归一化后的公共子串只有 **「双架构」3 字** ——
> 低于 6 字阈值 ⇒ **探针不会把它们列为疑似同项**。
> **这不是探针的缺陷，是规则的边界**：它只能把**词面重复**摆出来，
> 「同源不同措辞」只有人能判断。**降低阈值也不是出路** ——
> 阈值降到 3 字，「双架构」会把一批毫不相干的卡染成疑似同项。
> **所以「疑似同项」**只能当**线索**，**不能当结论** ——
> 裁决「是不是同一件事」这一步**必须留给人**，这也是探针**只报告不合并**的原因。

**首批 10 件事的实际清单（默认口径，供你直接裁决）**：

| # | 事项 | 优先级 | 域 | 卡 |
|---|---|---|---|---|
| 1 | X3 价值归因：Vault + 域系统成本归因缺失 | P1 | meta | `DEBT-2026-06-06-005` |
| 2 | 战役3: Forge 集市与热加载机制 (Capabilities) | P1 | infra | `TASK-2026-06-06-011` |
| 3 | **家庭紧急联系人协议**（收口 / 草案重写 / 车辆救援流程缺失） | P2 | family | `CARD-2026-07-21-001` · `DEBT-2026-06-05-004` · `TASK-2026-07-21-001` |
| 4 | **EX05 新文件路由 L1→L2 升级** | P2 | meta | `CARD-2026-07-21-003` · `TASK-2026-07-21-003` |
| 5 | **双架构统一并入 Workspace P53** | P3 | meta | `CARD-2026-07-21-002` · `TASK-2026-07-21-002` |
| 6 | 双架构模型统一路线图：5+3+1 与 L0-L4+X1-X3 认知负担 | P3 | meta | `DEBT-2026-06-06-009` |

> 表里 6 行里有 **3 行是合并后的**（家庭协议 3 张卡、EX05 2 张、P53 2 张）；
> 第 5、6 行**很可能是同一件事但探针判不出**（见上面的规则边界）——
> **这一条留给你裁**。

**实现过程中被合同测试当场抓住的 4 个缺陷**（都是我自己写错的）：

| 缺陷 | 怎么抓到的 |
|---|---|
| `collect()` 没把 `dedup_min_coverage` 传到底层 → **CLI 上的旋钮是假的** | 变异 M1 |
| 合并后件数按**卡数**减而不是**标题条目**减 → 一件事有多张卡时算错 | 变异 M2 |
| 类型范围按**原始目录**过滤而不是**判定后的类型** → `_manual` 的 4 张手工卡被丢 | 变异 M3 / M16 |
| 覆盖率与子串长度的边界写成**严格大于** → 恰好卡在阈值上的一批卡被判成两件事 | 变异 M6 / M7（前两轮**逃逸**，补了「恰好 0.5」「恰好 6 字」的边界测试才抓住） |

合同测试 **36 → 84 项**，变异 **20/20 全部被抓住**（含 3 个边界变异 —— 前一版逃逸，
补测后抓住）。全量 17 个测试文件 **439 项全绿**，`project_check.py` 通过。

> **教训（第十三例）**：**口径必须写在规则里，不能藏在字段里。**
> 「周回顾看哪几类」这条规则，藏在 `REVIEW_TYPES` 这个常量里，
> 而**卡片自己的类型字段有两个互不认账的版本** ——
> 于是「同一批卡」能算出 6 件事 / 7 件事 / 10 件事三个数，
> 而**每一个都「有代码支持」**。
> **推广规则的第八版**：
> **凡是规则里带数量的地方，都必须能指出「这个数量从哪个字段、经过哪几道滤网、按什么顺序算出来」；
> 同一个问题允许有多个口径，但每个口径都要有自己的名字和数字，且都要报出来。**
> —— 这也是为什么探针现在**同时报主口径和对照口径**：
> 只报一个口径，就会让人以为「事情就这么几件」。

**周回顾的口径待你定（三选一，探针已把三个数字都备好）**：

| 选项 | 数字 | 代价 |
|---|---|---|
| **A（默认）** `debts+tasks+deliverys` | 10 张 → **6 件事** | 「SIGNALS 人类信号每周写入」这种**周仪式**被排除在外 |
| **B** 加上 `habits` | 12 张 → **7 件事** | 多 1 件周仪式；代价最小 |
| **C** 全类型 | 15 张 → **10 件事** | 混进「域依赖图可视化」「域冻结机制」这类**还没立项的念头** |

**我的建议是 B** —— A 排除 `habits` 的理由（「不算本周的活」）对**债务/任务/交付**成立，
但对**周仪式**不成立：周回顾恰恰是**每周仪式**该被检视的地方。
但这是**你的裁决**，我不替你定；探针默认值先保持 A（与既有声明一致），
你点头后我改默认值并把 §5.11 的表格按你的选择收敛。

### 5.12 W1 的第三段验收线：一条可机读回执 —— 回执链断在「写」（2026-10-23）

§5.11 回答了「本周有**几件事**」。这一轮接着查 W1 验收线的**第三段**：
**裁决之后，那条裁决能不能被机器读回**（「一条可机读回执」）。

**回执的载体是现成的** —— 卡片 SSOT 的 `card_history` 表：

```sql
CREATE TABLE card_history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    card_id     TEXT NOT NULL REFERENCES cards(id),
    old_status  TEXT,
    new_status  TEXT NOT NULL,
    changed_at  TEXT NOT NULL,
    changed_by  TEXT DEFAULT 'cli',
    note        TEXT DEFAULT ''
)
```

**但这条链要四处同时通才算通** —— 而实测**四处全断**：

| 处 | 实测 `[已验证]` | 断在哪 |
|---|---|---|
| **写**（改状态要不要记回执） | **6 个生产写方，4 个绕过** | 只有 `omo_cards.py`（`cmd_create`）与 `omo_cards_migrate.py`（`cmd_migrate`）走 `_record_history`；**`mof-enforce.py:266`、`mof-audit.py:173`、`audit_unified.py:239`、`opc-product-pipeline.py:40` 全是裸 `INSERT INTO cards`** |
| **存**（表里有没有行） | `card_history` **0 行** | SSOT 里那 2 张卡是 `mof-enforce` 写的 —— 它**从不记回执** |
| **读**（有没有生产代码读） | 5 处读方，**1 处是死读方** | `omo_audit_cards.py:88` 读 history —— 但**审计工具找不到库**（§5.10 已实测）→ 它的回执读数**恒为「读不到」**；`mof-trail.py:45,47` 读回执但**无调度** |
| **辨**（能不能分清人裁决与自动） | **`changed_by` 从未被写入** | `_record_history` 的 INSERT 只写 5 列（`card_id, old_status, new_status, changed_at, note`）→ `changed_by` **永远取默认 `'cli'`** |

**最要紧的一句**：`card_history` 0 行**不等于「还没裁决过」**，
**而是「写方绕过了它」**。两者在读数上长得一模一样。
而绕过的 4 个写方里有 **3 个正是自动造债的审计/执行器**
（`mof-enforce` / `mof-audit` / `audit_unified`）——
**它们的产物就是那 318 张 `DEBT-ENFORCE-*` 债卡**。
也就是说：**这张卡库里最吵的那批东西，恰恰是最没有回执的一批**。

**探针新增 `receipt_chain` 段**（`scripts/card_records_probe.py`，只读源码文本，不执行任何被扫的脚本）：

- **写**：谁往 `cards` 写、其中几个绕过回执（逐个列文件与行号）
- **存**：回执表行数与列名
- **读**：读方清单 ＋ **死读方**（指向「找不到库的审计工具」的读方）
- **辨**：`changed_by` 有没有被真正写入
- **新门禁 `--fail-on-broken-receipt`（退出码 6）**：有写方绕过回执 → 判红
- ⚠ **只扫生产代码**（跳过 `tests/` 与 `test_*.py`）—— 测试里的 INSERT 不算写方
- ⚠ **扫不到源码时不得说「`changed_by` 没写」** —— `changed_by_written` 保持 `None`（读不到），
  与「扫过了确实没写」（`False`）分开

合同测试 **84 → 101 项**，变异 **32/32 全部被抓住**（新增 12 个回执链变异点，
其中 2 个第一版**逃逸**：一个是我把断言写松了（`assertFalse(None)` 也会通过 ——
「读不到」与「真的没有」就分不开了），一个是**等价变异**
（Python 的 import 语法不可能出现「名字紧跟左括号」，所以那条 guard 其实是死代码 ——
已改成判注释行，并把「注释掉的调用」也变成有效变异点）。
全量 **455 项全绿**，`project_check.py` 通过。

> **教训（第十四例）**：**「计数为 0」有两种截然不同的成因，必须分开查。**
> `card_history` 是 0 行 —— 可能因为**还没裁决过**（正常），
> 也可能因为**写方绕过了它**（链路断）。
> **光看这张表，永远分不出来**；必须同时查「**谁负责让它非 0**」。
> **推广规则的第九版**：
> **检查一个「计数为 0」的读数时，必须同时检查「谁负责让它非 0」** ——
> 也就是：**查 0 之前先查写方**。查不到写方时，结论只能是「**读不到**」，
> **不能**是「**真的是 0**」。
> —— 这条规则把 §5.6 的「跑过但停更 ≠ 从来没有」再推进一步：
> **「空」也要问「谁该往里写」。**

> **因此 W1 第一步的前置从 4 个变成 5 个**：
> ① verifier 读数链路（§5.8，已通）② Workspace 回到干净 main（W0-5，阻塞）
> ③ 产出链两侧调度（§5.10，待点头）④ **SSOT 回灌**（§5.9/§5.10，待点头）
> ⑤ **回执链**（本节，待点头）——
> **没有第 5 项，第一次周回顾就算做出裁决，也留不下可机读回执**，
> W1 的第三段验收线**永远过不去**。

**待你决定的两件事**（已登记为 `tasks/USER-ACTIONS.md` **#20**）：

| # | 动作 | 风险 | 归属 |
|---|---|---|---|
| 1 | **让 4 个绕过回执的写方改走 `_record_history`** | 改 omostation 仓（3 个文件） | 该仓当前 39 条 dirty、落后 114 commit → **需与另一条会话协调** |
| 2 | **`changed_by` 要不要真的署名**（表已有列，`_record_history` 没写） | 改 `omo_cards.py` 的 INSERT ＋ 加一个 `--changed-by` 参数 | 同上；若要署名，还要定义「周回顾裁决人」写成什么 |

### 5.13 把规律用在方案自身：方案自审探针 ＋ §4 的覆盖缺口（2026-10-23）

这一轮反复出现的病是「**声明与执行之间的缝隙从未被当作验收对象**」。
到目前为止，这个规律都用在**别的系统**上：卡片、kems、策展、agent cell、记忆层、
卡片回执链 —— **唯独没用在这份方案自己身上**。

而方案里写满了会腐的东西：

- 「合同测试 36 → **84 项**」—— 数字会变，写进文档就开始腐
- 「退出码 4 / 5 / 6」—— 探针源码改了，文档还写着旧码
- 「`scripts/xxx.py`」—— 引用的文件可能根本不存在
- §4 的九个角度 —— **正文里一个探针都没引用**，读数全写在后面的订正小节里

**新增 `scripts/plan_coverage_probe.py`**（只读文档与源码文本，**不执行任何被检查的脚本、不跑测试**），
做五件事：

| # | 查什么 | 判据 |
|---|---|---|
| ① | **引用存在性** | `AGENTS.md`（本仓运行契约登记表）里的每个 `scripts/*.py` / `tests/*.py` 实际存在吗 |
| ② | **登记完整性** | 本仓每个 `scripts/*_probe.py` 在 `AGENTS.md` 里**有没有登记**（没登记 ＝ 存在但没人知道怎么用的**幽灵能力**） |
| ③ | **数字对账** | 登记条目声明的「N 项合同测试」与测试文件的实际项数一致吗；**说多了**（`overstated`）单独标出 —— 那说明有人删了测试或探针退化 |
| ④ | **退出码对账** | 声明的「退出码 N」在探针源码里真的存在吗 |
| ⑤ | **角度覆盖度** | §4 的九个角度各自有没有配只读探针 —— **没有的列出来** |

**归属规则是这一轮最难的一处**，值得记下来：
我最初按「**同小节内最近一次提到的探针**」归属，结果**串味了** ——
策展探针的条目里**复用**了 `scripts/memory_layer_probe.py`（域与 data_class 判定复用它），
于是策展的退出码 3/4 被记到了记忆层头上（记忆层只有退出码 2）。
**散文里的归属不可靠，靠猜一定会错。** 改成**顶层 bullet 块**归属
（块内**第一个** `scripts/X_probe.py`）之后，归属 100% 可靠：
退出码声明 32 条**全部对上**。

**实测结果（全部 `[已验证]`）**：

| 项 | 读数 |
|---|---|
| 引用核对 | 9 处 → **0 处指向不存在的文件** |
| 登记完整性 | **0 个探针没登记** |
| 测试项数声明 | 6 条 → **0 条对不上**（0 条说多了） |
| 退出码声明 | 32 条 → **0 条在源码里找不到** |
| **§4 角度覆盖** | 9 个角度 → **9 个都没有引用任何探针** |

**最后一条就是真发现**：**§4 是读者的入口，正文里一个探针都没引用** ——
按 §4 的「收口动作」去执行，**一个可复跑的读数都拿不到**；
读数全躲在 §5.x 的订正小节里，而 §5.x 是「看完才知道有」的东西。

**修法**：给 §4 的九个角度各加一行「**对应读数**」，
把「这个角度的机器可判读数在哪」直接写在角度里。
修完之后覆盖从 **0/9 变成 5/9**，剩下的 **4 个是真缺口**：

| 角度 | 状态 | 为什么它缺 |
|---|---|---|
| **§4.1 模型** | **缺口** | 双网关共用 `AETHERFORGE_API_KEY`、路由表 200 条的分布 —— 全是**一次性人工盘点，不可复跑**；而共用 key 是**安全项** |
| **§4.4 算力** | **缺口** | 「谁有什么能力」只有 `config/assets.json` 注册表 ＋ 一次性盘点，**没有**「能不能用」的读数 |
| **§4.5 集群（bot 池）** | **缺口** | 「协议已部署、缺的只是派工端」是 v2 最重要的降本结论，但**至今没有任何探针**能回答「派工端到底能不能把工单送出去」 |
| **§4.8 目标与愿景** | **缺口** | 「北极星 ＋ 一条闭合标志」**只有文字**，没有任何读数能回答「这条闭合标志今天成立吗」 |

**我的补齐顺序建议（供你定）**：
**§4.5 → §4.1 → §4.4 → §4.8**。
理由：前两个各��**具体后果**（bot 派工端缺位 ＝ 算力白买；双网关共用 key ＝ 安全暴露面），
且都有现成的可测对象；§4.4 是既有资产注册表的一次性收口（与 W0-2 同构）；
§4.8 最抽象，它**依赖前面的读数** —— 没有机器读数，「闭合标志」没法定义。

合同测试 **22 项**，变异 **11/11 全部被抓住**（其中 **1 个第一版逃逸** ——
我写的 `matches` 字段**根本没参与漂移判定**，是个摆设；变异把它改成恒真后测试没反应，
才暴露出来。已改成由 `matches` 驱动判定）。
全量 **478 项全绿**，`project_check.py` 通过，已接 CI。

> **教训（第十五例）**：**文档里的数字会腐，而「腐」是可以机检的。**
> 前面十四例都是「系统说谎」；这一例是「**方案说谎**」——
> 而且它一直说谎，只是没人对着方案核过。
> **推广规则的第十版**：
> **「登记处」必须与实物对账 —— 声明写在哪儿，就对着哪儿核。**
> 并且**对账的归属必须可靠**：散文里靠「最近提及」猜归属一定会串味
> （策展条目复用记忆层探针 → 退出码记到别人头上）；
> **可靠的做法是让声明有结构化的归属单位**（这里是顶层 bullet 块）。
> —— 这条与 §5.12 的第九版合起来是同一件事的两面：
> **查「计数为 0」之前先查写方；查「声明」之前先确认归属。**

### 5.14 §4.5 的第一个读数：派工端能不能把工单送出去（2026-10-23）

§5.13 自审出的 **4 个真缺口**，补齐顺序是 **§4.5 → §4.1 → §4.4 → §4.8**。
本节把第一个补上：**`scripts/bot_dispatch_probe.py`**（§4.5 集群/bot 池角度
此前**一个读数都没有**）。

#### 为什么必须新写，而不是翻旧结论

§4.5 原来的结论是「**协议已部署，缺的只是派工端**」——
这是 v2 最重要的降本结论（5 台 bot 买回来却**零工单** ＝ 算力白买）。
但这条结论**不可复跑**：

* 它靠**一次性人工盘点**得出，不是读数；
* 最关键的那条（bot 侧 `/opt/lb-worker/` 下有没有工单历史）**需要 SSH 进 bot**，
  而 bot 的登录通道**现在是断的**（实测 `Permission denied (publickey,password)`）
  ⇒ **那条结论今天已经读不到了**；
* 「读不到」被当成「真的是 0」，正是本轮反复出现的那个病。

**换一条不需要 SSH 进 bot 的路**：bot 的 worker 暴露**只读**的 `GET /metrics`，
直接返回 `total / succeeded / failed / rejected / by_cmd`
⇒ **「派工端有没有送出过工单」从此是一条可复跑的读数**。

#### 实测读数（2026-10-23，从派工端宿主 MBP 发起）

| 读数 | 值 | 说明 |
|---|---|---|
| 权威清单声明 | **5 台** | `scripts/ops_engine/config/ops_config.json` 的 `bots_fleet` |
| worker 在监听 | **4 台** | bot-01…04，`GET /health` 200 `{"ok":true,"worker_id":"bot-0X","protocol":"lb-task/0.1"}` |
| 端口拒连 | **1 台** | **bot-05** —— `ConnectionRefused` ＝ **主机在、端口无服务**，**≠ 不可达、≠ 没装** |
| 身份核对 | **4/4 相符** | `worker_id` 与注册表 `hostname` 逐台对上；协议全为 `lb-task/0.1` |
| **派工工单总数** | **0** | 4 台读到 `/metrics`，**值真的是 0**；bot-05 读不到，**不计入** |
| 派工目标 | **2 个**（`W101`/`W102` → `.11`/`.12`） | **其中 bot 0 个** ⇒ bot 池**从未被派过工**（不是「派了但失败」） |
| 派工器代码 | **2 处** | `~/Workspace/projects/aetherforge/packages/mesh/src/compute_mesh/worker/dispatcher.py`（＋ agora 副本）—— §4.5 写的 `packages/mesh/...` 是**近似路径**，探针**从源码推导**、不写死 |
| 判定 | **有异常** | 1 台端口拒连 ＋ 1 处声明/实测矛盾 ＋ 派工目标里没有 bot |

#### 顺带牵出两件**方案没写**的事

1. **bot 池有**第二份注册表**。`config/assets.json` 里 `intel-mini-01…05`
   的 `authority_path` **就是** `ops_config.json` —— 但**逐机没有任何字段把它们连起来**
   （`observed_specs` 全空、连 IP 都没有），连「是否同一批设备」都写进 `role` 里说「尚未确认」。
   ⇒ 连线强度是**池级（`POOL_LEVEL_ONLY`）**，不是逐机。
   这不是矛盾、而是**已登记的缺口** ⇒ 探针把它放进 `registry_gaps`（**不判红**），
   与「真矛盾」（`registry_drift`，**判红**）分开。
2. **bot-04 的声明与实测矛盾**：权威清单 CSV 的 `evidence` 列写「**已购; 未盘点**」，
   实测它**在跑**（`worker_id=bot-04`）⇒ 声明**已经过期**。
   而 bot-05 声明「未盘点」＋ 实测「端口关」⇒ **分不清「没装」还是「装了没起」**
   ⇒ 探针把逐机对账分成**三态**：`CONSISTENT` / `DRIFT` / `UNDECIDED`，
   **不把「无法定性」硬判成一致或矛盾**。

#### 探针本身守住的两条

* **判定不许假绿**：离线模式判 `OFFLINE_ONLY`、全 timeout 判 `NETWORK_UNREACHABLE`
  （**宿主选错** —— mini 到 `192.168.77.0/24` 不通是**结构性约束**，不是 bot 坏了），
  **只有真读到且无漂移才判 `OK`**。
* **CI 只跑 `--mode offline`**：GitHub runner 上没有 bot 网段，
  拿「全部 timeout」判「bot 掉了」是**假红**。舰队读数**必须在派工端宿主上跑**。

合同测试 **71 项**，变异 **22/22 全部被抓住**。
全量 **551 项全绿**（478 → 551），`project_check.py` 通过，已接 CI。
（方案自审探针的合同测试 **22 → 24 项**、变异 **11 → 12/12 全部被抓住**：
新增「**每个探针都必须自带合同测试**」这条机检 ——
没有测试的探针是**静默的洞**：它照样能跑、照样出读数，但没人守着它的行为。）

> **教训（第十六例）**：**「读不到」还有空间维度 —— 读数必须带着它的测量位置。**
> 同一个探针，在 mini 上跑出「5 台全不可达」，在 MBP 上跑出「4 台在跑、1 台拒连」。
> 两者**都是真的**，但合成一个「bot 池健康度」就会让人去追**不存在的故障**。
>
> **推广规则的第十一版**：
> **「不可达」先问「从哪测的」—— 换位置就是换读数，位置本身是读数的一部分。**
> 顺带第十一版之二：**「登记处」可能不止一处**；
> 两份登记处**互相引用**不等于**逐机连上了**（`assets.json` → `ops_config.json`
> 是**池级**引用）。查「登记处」时要先查清**有几处**。

### 5.15 §4.1 的第一个读数：共用 key 确认 ＋「路由表 200 条」被订正（2026-10-23）

§5.13 自审出的 **4 个真缺口**，补齐顺序 **§4.5 → §4.1 → §4.4 → §4.8**。
本节把第二个补上：**`scripts/model_gateway_probe.py`**（§4.1 模型角度此前
**一个读数都没有**）。

#### 为什么必须新写

§4.1 的两句实测都**不可复跑**：

* 「mini 与 MBP **共用同一把** `AETHERFORGE_API_KEY`」—— 一次性人工盘点
* 「路由表 200 条，`ENG-LMSTUDIO-MACBOOKPRO` 79 / `Y7000P` 79 / `MACMINI` 1」—— 同上

而第一句是**安全项**：共用一把 key 意味着**任何一台机器泄露就等于两台都泄露**，
且无法从服务端区分调用来源。

#### 判据怎么取（这一步本身就踩了坑）

key **不在配置文件里** —— 网关由 `~/.local/bin/aetherforge-gw-guard` 启动，
它从 **macOS Keychain** 取（`security find-generic-password -s aetherforge-gateway`）。
于是：

| 读法 | mini | MBP | 结论 |
|---|---|---|---|
| Keychain 直读 | 读到（指纹 `342c14172eaa08ef`） | **返回空**（条目存在，但 keychain 锁着） | 会误判「MBP 没有 key」 |
| **运行进程 env** | 同上 | 同上（`342c14172eaa08ef`） | ✅ **两台逐字相同 ⇒ 共用** |

⇒ 探针**只认运行进程 env 的指纹**，且**只输出 sha256 前 16 位 ＋ 长度**，
**绝不输出明文**。Keychain 那条**单列**（`UNREADABLE` 就是 `UNREADABLE`，
不折算成「没有」）。

#### 实测读数（2026-10-23）

| 读数 | 值 |
|---|---|
| 网关进程 | 双机各 **1** 个，均监听 `:4000` ＋ `:9290`，`--bind tailnet` |
| 启动方式 | 双机**同一个** `~/.local/bin/aetherforge-gw-guard`；launchd label `com.aetherforge.gateway` |
| `AETHERFORGE_OMLXC_MODE` | mini = `legacy`，MBP = `shadow`（plist 声明与进程 env **一致**） |
| guard 里是否硬写 key | **否**（走 Keychain） |
| **key 判定** | **SHARED** —— 两台指纹**逐字相同**（`342c14172eaa08ef`） |
| 路由表（omlxcd `config.toml`，在 MBP） | **模型 28 · 落点 33 · 后端 6** |
| 多落点模型 | **5 个**（`embedding` / `embed-bge-m3` / `gemma-4-e2b-it-mlx-8bit` / `minicpm-v-4.6` / `qwen/qwen3-vl-4b`） |
| 推理端点实况 | MBP`:1234`=2、MBP`:8000`=12、MBP`:11434`=3、mini`:1234`=79、mini`:11434`=4、Y7000P`:1234`=79 |
| **端点上的不同模型名** | **97** 个，其中 **80 个跨机器同名** |

#### 三处订正

1. **「路由表 200 条」不准**。omlxcd 的路由表实测是 **28 模型 / 33 落点 / 6 后端**，
   **不是 200 条**；而**端点实况是 97 个模型名** ⇒ **路由表只管它声明的那 33 条，
   端点实际暴露的名字比它多 3 倍**。
2. **「同一个对外模型名背后是三台机器」比原描述更严重**：不是 79/79/1 那种分布，
   而是**几乎所有模型名（97 里的 80 个）都在多台机器上同时存在**
   ⇒ **落点不由路由表决定**（LM Link 池三机互联、各端点都能看到全部模型）。
   路由表管不了的那部分，就是「同一模型名落在不同机器」的那部分。
3. **§4.1 的第 2 条收口动作（换 key）依然成立且更急**：共用已**机检确认**，
   而「同一模型名落点不确定」**同时**是正确性问题与安全问题。

#### 顺带复现了 §5.14 的第十六例

初测时我从 mini 测 `http://127.0.0.1:1234/v1/models` 得到 79 个模型，
**当成是 MBP 的**；在 MBP 上实测是 **2** 个 ——
**同一个 URL，测的位置不同，读数就不同**。
探针现在**按端点归位**：`127.0.0.1` 的端点**在它所属的宿主上测**，
tailnet 地址的在本机测，每条读数都带 `measured_from`。

> **教训（第十七例）**：**「表」有两层 —— 声明的表 与 实际的表。**
> 本例里「路由表」有两张：omlxcd `config.toml`（**声明的**）
> 与各端点 `/v1/models`（**实际的**）。
> 只读声明的那张，会以为「落点由路由表决定」；
> 只读实际的那张，会以为「路由表说了算」。
> **两张都读，差集才是真缺口**（本例：97 − 33 ＝ **64 个模型名在路由表之外**）。
>
> **推广规则的第十二版**：
> **读「表」要分清是「声明的表」还是「实际的表」；两张都读，差集才是真缺口。**
> —— 这条同时是 §4.4 算力那三个声明处
> （`compute_engine` 22 个引擎 / `compute_node` 4 个节点 / omlxc 的 6 个后端）
> 的读法：**声明处不止一处，且它们互相对账。**

合同测试 **66 项**，变异 **19/19 全部被抓住**。
全量 **617 项全绿**（551 → 617），`project_check.py` 通过，已接 CI。

### 5.16 §4.4 的第一个读数：能力表不是三处，是五处；「能不能用」也得按授权测（2026-10-23）

§5.13 自审出的 **4 个真缺口**，补齐顺序 §4.5 → §4.1 → **§4.4** → §4.8。
本节把第三个补上：**`scripts/compute_capability_probe.py`**。

#### 为什么必须新写

§4.4 的缺口原话：「『谁有什么能力』目前靠 `config/assets.json` 注册表 ＋
一次性盘点，**没有**可复跑的『能不能用』的读数」。
而 §4.4 收口动作第 1 条要「**能力表单一化**」——
**合一的前提是先知道每处声明说的是不是同一台机器**。

#### 声明处不是三处，是**五处**

| 声明处 | 机器标识 | 实测条数 |
|---|---|---|
| work-agent `config/assets.json` | `asset_id` | **23** |
| omostation `~/.omo/_truth/registry/compute/nodes.yaml` | `id` | **4** |
| omostation 同目录 `engines.yaml` | `node_ref` | **4** |
| local-ops `~/local-ops/config/aictl/services.yaml` | `nodes` 的键 | **3** |
| omlxc `~/.config/omlxc/config.toml` | `backends[].node_id` | **6**（在 MBP） |
| `scripts/ops_engine/config/ops_config.json` | `bots_fleet[].hostname` | **5** |

#### 三处订正

1. **§4.4 第 8 条「5 台 bot 完全不在表内」已过期** —— 它们**现在在** `assets.json` 里，
   但叫 `intel-mini-0N`，而 bot 池叫 `bot-0N` ⇒ **补是补了，却补成了「同名不同名」**，
   逐机仍**没有连线字段**（§5.14 实测的「池级连线」）。
   探针的**同族规则**把这两套叫法归成一族 ⇒ **「一台机器两个名字」第一次变成机检读数**。
2. **「能力表」是五处不是三处** —— 方案里写的三处（omostation / work-agent / local-ops）
   漏了 **omlxcd 的后端表**与 **ops_config 的授权 bot 池**。
   而 §4.4 收口动作 1 引用的 `dynamic_nodes.json` **全工作区已不存在**。
3. **「可达却没给动作」是一个真陷阱** —— `y7000p`（`SSH_VERIFIED`）与 `nas`
   （`HTTP_VERIFIED`）的 `allowed_actions` 都是空：
   **读起来像「能用」，实际采集仍被挡住**。

#### 「能不能用」实测（只测已授权的）

授权面：**12 项可测**（`mini`/`mbp`/`studio` ＋ 9 台云）、**11 项不测**
（`y7000p`/`embp2014`/`nas`/`intel-mini-0N`/`um870`/`um870-vm10x`）。
实测：`mbp`/`studio`/8 台云 **REACHABLE**，`gcp` **TIMEOUT**
（与注册表的 `reachability: CONNECT_TIMEOUT` **一致**），`mini` 为本机。
**未授权的 11 项一个都没碰** —— 探针还**自查**，碰了即退出码 3。

#### 差集（第十二版）

`work-agent_assets` 声明 **23** 台，另外几处只认 **3–5** 台 ⇒
**16 台只在一处出现**（8 台云 ＋ `mini`/`studio`/`nas`/`embp2014`/`um870`/2 台 VM）。

> **教训（第十八例）**：**要合表，先要能对账 —— 而对账需要一个客观锚点。**
> 跨库归一现在**没有锚点**：`assets.json` **不含 IP/host**，
> omostation 与 local-ops 又各有自己的叫法 ⇒ 归一只能靠**名字**，
> 而同一台机器有 **5 套名字**（`mini`/`macmini`/`NODE-MACMINI`/
> `macmini-m4pro-24g`/`intel-mini-01`）。
> **没有锚点就合表，只会把「不一致」合并成「更隐蔽的不一致」。**
>
> **推广规则的第十三版**：
> **跨表对账前先问「锚点是什么」**（IP / machine-id / 序列号）；
> **没有锚点 ⇒ 先补锚点或映射表，再谈合一。**
> —— 这条同时是 §4.4 收口动作 1 与 6 的**前置**：
> **补锚点 ＋ 建机器映射表**，比「把三张表合并」更该先做。

合同测试 **39 项**，变异 **16/16 全部被抓住**。
全量 **656 项全绿**，`project_check.py` 通过，已接 CI。

### 5.17 §4.8 的第一个读数：判据早就有了，仪表却永远测不出来（2026-10-23）

§5.13 自审出的 **4 个真缺口**，补齐顺序 §4.5 → §4.1 → §4.4 → **§4.8**。
本节把最后一个补上：**`scripts/goal_vision_probe.py`**。

#### 为什么不用重新发明判据

§4.8 的闭合标志（蓝图 §6 环 I）是「修订率开始有基线（S1），并在 Y2 下降」。
这句话的**判据早就被写下来了** —— `BET-Y1Q4-T4-03`（2026-09-05）已经把
VISION-2029 的证伪条件做成了仪表：

```
weekly_adoption_rate = accepted_by_principal / signals_count
status = green（accepted≥3 且连续周数≥12） / amber / red / unmeasured
```

**三个文件一个都不缺**：仪表 `bin/bc-os/weekly-value-report.py`、
记录器 `bin/gac/value-tracker.py`、快照链 `docs/reports/weekly-value-snapshots.jsonl`。
探针**不造新指标**，只回答两个问题：**它今天测得出来吗？它测到了吗？**

#### 北极星：不是一处声明，是 6 处 —— 而且完全一致

证伪条件被**重写了 6 遍**（蓝图 / 3 年规划 / 战略索引 / 收敛总纲 / 仪表设计 / 基线报告）。
探针把每处都抽成三元组（**日期 · 连续周数 · 每周条数**）后互相比对：

| 声明处 | 抽出的三元组 |
|---|---|
| `docs/plans/2026-08-25-y1-value-loop-phase.md`（**参考面**） | `2027-12-31` · `12 周` · `3 条` |
| `docs/STRATEGY-3YEAR-PLAN-2026H2-2029.md` | 同上 |
| `docs/STRATEGY-INDEX.md` | 同上 |
| `docs/STRATEGY-CONVERGENCE-MASTER-2026-08.md` | 同上 |
| `docs/superpowers/specs/2026-09-05-weekly-adoption-meter-design.md` | 同上 |
| `docs/reports/2026-09-05-weekly-adoption-falsification-baseline.md` | 同上 |

⇒ **北极星漂移 0 处**。这是本轮唯一一处「声明与执行之间没有缝隙」的地方 ——
**愿景本身没问题，问题在它的读数链路。**

⚠ 抽取必须是**同句三元组**，不能按行取数：按行取会把同一行里**别的日期**
（"2026-06-12 发布的文档里写着：若到 2027-12-31…"）和**别的周数**
（"每 4 周复盘一次"）配进来 —— 探针第一版就这么假阳性了 5 处。

#### 仪表与事件台账的 schema 对不上 ⇒ 闭合标志**永远测不出来**

探针**从仪表源码推导**它要什么（不写死），再与事件台账实际有的对账：

| | 仪表要的 | 事件台账实际有的 |
|---|---|---|
| 表 | `signal_event` / `outcome_event` / `events` | **`event_log`** / `event_outbox` / `integrity_anchor` / `projection_checkpoint` / `schema_migration` / `sqlite_sequence` |
| 事件类型 | `signal.ingested` / `outcome.resolved` | `Sovereignty.RoleAssigned.v1` / `Sovereignty.RoleRevoked.v1` / `Episode.Decision.v1` / **`Outcome.Human.v1`** / `GovernanceEvent.v1` / `Mandate.Granted.v1` |

⇒ **零交集**。仪表实测输出 `blockers: ["ledger-no-signal-table", "ledger-no-outcome-table"]`
⇒ 状态恒为 `unmeasured` ⇒ **「连续 12 周每周 ≥3 条」的计数器从来没启动过**。

而快照链停在 `2026-W36`（2 条，`observed_at` 2026-09-05），**47 天没动**，
且**没有任何调度**在跑它 —— 就算 schema 对上了，周数也不会自己往前走。

#### 环 I 三段链的实测：合格记录 **0**

§4.8 的「合格记录」＝ 策展产出 ∩ 真实裁决 ∩ 据裁决改进。逐段实测：

| 环节 | 机器判据 | 实测 |
|---|---|---|
| 署名产出 | `scene-outcomes.jsonl` 条数 | **8** |
| 真实裁决 | actor 是**人**（不是 `*-auto-*`） | **0** —— 8 条**全部** actor = `journey-auto-complete` |
| 据裁决改进 | `revision_diff` 非空 | **0** —— 8 条**全部**为空 |
| **合格记录** | 三段交集 | **0** |

那 8 条还集中在 **2026-09-23 的 6 秒窗口内**（13:02:14 → 13:02:20）——
**它们不是 8 次裁决，是 1 次批量写入。**

⚠ 真值其实**存在**，只是没人读：事件台账里 `Outcome.Human.v1` 有 **2** 条
（`space=personal`，其中 1 条 `saved 120s > review 45s` 合格），
按周分布 `2026-W34: 1` / `2026-W41: 1` ⇒ **每周 ≥3 条的周数 = 0**，
连续达标 **0 / 12 周**。⇒ **证伪条件今天既没被证伪，也没被证实 —— 它悬着。**

#### bet 台账层：只有价值轴红

544 个 bet 的三轴分布：`engineering` VERIFIED **383**、`operational` PROVEN **383**、
`value` **NOT_PROVEN 363 / ACCEPTED 29** ⇒ **价值达成率 7.4%**。
**工程与运行两条轴几乎全绿，只有价值轴红** —— 这就是「工程完成 ≠ 价值达成」的量化。
另有 **152** 个 bet 连 `completion_evidence` 都没有（**缺口，不判红**）。

唯一带 `gatekeeping.threshold_samples` 的 bet 是 `BET-Y1Q4-T7-01`
（公文场景 format_check 升 L2）：`current_samples: 0` vs `threshold_samples: 30`，
`value` 轴 `NOT_PROVEN` 且 `evidence: {}`。而**实测 document-review 专属样本 = 1**
⇒ **台账声明 ≠ 实测，漂 1 条**（按台账自己的口径，「专属样本」就是 1）。

#### 目标 bet 的登记处 ≠ 实物：10 个引用路径缺 2 个

| 引用类型 | 个数 | 缺 |
|---|---|---|
| `verify[].cmd` 里的路径 | 1 | **1** —— `docs/scene-cards/v2/document-review.yaml`（真身无 `v2/` 层）⇒ **那条「测试计划」永远返回 0** |
| `done_note` 声称的交付物 | 1 | **1** —— `docs/operations/document-review-outcome-tracking.md`（已被搬进 `.omo/_archive/operations-2026H1/`） |
| `completion_evidence` 的 `receipt://` 回执 | 7 | **0** —— 回执（retro）都还在 |
| `write_surfaces`（glob） | 1 | **0** |

⇒ **回执在、交付物不在、验证命令指着一个不存在的文件** ——
这个 bet 的 `status: done` 与它的 `done_when`（「场景 lifecycle=assisted」❌）
**互相矛盾**，而它的 guard（`circuit_breaker`）**恰好在起作用**（维持 shadow）。

> **教训（第十九例）**：**判据存在 ≠ 判据能跑。**
> 指标设计、仪表脚本、快照链、回执文件**一个都不缺**，
> 但仪表读的表名与事件台账的真实 schema **对不上** ⇒ 仪表恒为 `unmeasured` ⇒
> 「连续 12 周」的计数器**从来没启动过**，而这一切在台账上显示为「周计数尚未开始」。
>
> **推广规则的第十四版**：**「有仪表」不等于「有读数」** ——
> 指标设计完成 ≠ 指标跑得起来。
> 验收一个指标要问**两句话**：**① 它今天测得出来吗**（读的数据源还在不在、schema 对不对得上）；
> **② 它测到了吗**（读数是多少）。
> 第一句不成立时，第二句永远没有意义 ——
> 而「**测不出来**」在报告上长得**和「还没开始」一模一样**。

合同测试 **78 项**，变异 **22/22 全部被抓住**（其中 5 个第一版逃逸：
跨度、阈值、门槛差、达成率分母、一条等价变异 → 补测后抓住）。
§4 角度覆盖 **8/9 → 9/9**。

### 5.18 §4.8 的第二层读数：仪表不止一个，而「唯一能跑的那个」没被点名（2026-10-23）

§5.17 报的是「仪表与台账 schema 对不上 ⇒ 闭合标志永远测不出来」。
本轮顺着这条线**再往里挖一层**，得到四个更硬的事实 —— 其中一个**推翻了 §5.17 给 #24 的建议解法**。

#### ① 候选仪表有 **4 个**，设计文档点名的那个恰好是坏的

| 仪表 | 读什么 | 判定 |
|---|---|---|
| `bin/bc-os/weekly-value-report.py`（**设计文档与 bet `BET-Y1Q4-T4-03` 点名的**） | `signal_event` / `outcome_event` / `events` ＋ `signal.ingested` / `outcome.resolved` | **`SCHEMA_DRIFT`** —— 这三张表与这两个事件类型**全工作区从来没有被写过** |
| `bin/bc-os/north_star_meter_v2.py` | **`Outcome.Human.v1`**（走 `LedgerBroker` ＋ `PersonalEpisodeService`，还校验链哈希） | **`READS_LEDGER_OK`** —— **唯一能跑的** |
| `bin/bc-os/north_star_meter_v3.py` | 同 weekly-value-report，另 JOIN `journey_instance` | `SCHEMA_DRIFT` |
| `bin/bc-os/north_star_meter_v4.py` | 读的是 **bet 台账**（shell 调 `bet-ledger.py status`） | `NO_LEDGER` —— 不是闭合标志的仪表 |

⇒ **「信号事件」从来没有人生产过**：全工作区 grep `signal.ingested` / `outcome.resolved`，
**命中的全是读者**（那两个仪表），**没有一个写入方**。

#### ② v2 能跑，但要用对命令 —— 缺依赖时它诚实地 fail-closed

- `python3 bin/bc-os/north_star_meter_v2.py --json` ⇒ `reason: observer_unavailable`
  （= `ModuleNotFoundError: pydantic`）⇒ **看起来像「没数据」，实际是「环境缺依赖」**；
- 用文档写的正确姿势跑（`uv run --project projects/omo`）⇒ `status: not_ready`
  （不再是 unprovable）、`source.integrity.ok: true`、`event_count: 20`、
  `tip_hash` 与探针读到的最后一条事件哈希**逐字一致** ⇒ **它读的是真台账、链是完整的**。
- 实测**未写入任何文件**（事件台账的 md5 前后一致）—— 它 `--record` 已退役，是纯投影。

#### ③ 权威口径下「合格采纳」是 **0**，不是 2

v2 的判据（从 `projects/omo/src/omo/personal_episode.py` **推导**，不硬编码）：
一个 episode 要**同时**有 `Episode.Decision.v1` ＋ **Evidence** ＋ `Outcome.Human.v1`
才算合格，门槛 **`QUALIFYING_EPISODE_TARGET = 30`**。

事件台账实测：**Decision 3 · Evidence 0 · Outcome 2 · Mandate 1**
⇒ **没有任何一个 episode 能凑齐三环** ⇒ **合格 episode = 0**（3 个 episode 全部缺 `evidence`）。

⇒ **§5.17 的一处口径要订正**：探针原报的「本人采纳 **2** 条、合格 **1** 条」量的是
**裁决事件条数**，**不是**「合格采纳」—— 这是**两个不同的量**。
（推广规则第十五版，**第二个实例，而且这一次是探针自己犯的**。）

#### ④ 于是 #24 的解法整个变了

| §5.17 给的建议 | 实测后的判断 |
|---|---|
| 修仪表让它读 `event_log`（或给台账补两张表） | **不用改台账** —— `north_star_meter_v2.py` 读的就是真实 schema，**换用它当权威仪表**即可（成本 ≈ 0） |
| 补周采纳快照调度 | **不变**，且**更急** —— 现在有能用的仪表了，缺的只是让它每周跑并落 `weekly-value-snapshots.jsonl` |
| —— | **新增第 ③ 步**：让一次真实裁决产生一条**三环齐备**的个人 episode（Decision 有了、Outcome 有了，**Evidence 一条都没有**） |
| —— | **新增第 ④ 步**：定义并生产**信号面**（`signal.ingested` 从来没有写入方 ⇒ `signals_count` 永远是 0 ⇒ 状态仍会 `not_ready`） |

⚠ **门禁口径还有一个未解的分歧**（**别混着用**）：蓝图 §0 的证伪线是
「连续 **12** 周每周 ≥3 条」，而 v2 的门槛是「**30** 个合格 episode ＋ 连续 **4** 周每周 ≥3」
—— **两个门槛不是同一个**（v2 更松）。**用哪个当验收线需要你拍板**（并入 #24）。

> **教训（第二十一例）**：**探针只查第一个，就会漏掉唯一能用的那个。**
> 「**有几处声明**」和「**哪一处是对的**」是**两个问题** —— 前者决定覆盖面，后者决定结论。
> 而且**名字是声明，不是事实**：被设计文档点名的那个，恰恰是坏的那个。
>
> **推广规则的第十二版要再加一层**：不只分清「声明的表」与「实际的表」，
> 还要分清「**有几处声明**」——
> **只查第一处 ⇒ 会漏掉唯一能用的那一处**；先普查、再逐处判定，
> **更不能把「被点名的那一处」当成唯一候选**。

探针已相应升级：新增 **`meter_census`（仪表普查，三态）** 与 **`episodes`（权威采纳口径）**
两段（§5.17 探针 78 → **91 项**合同测试，变异 22 → **28/28 全被抓住**，
其中 6 个新变异点、1 个因「夹具常量恰好等于默认值」而**等价逃逸**→ 改夹具后抓住）。

### 5.19 §4.1 的第二层读数：「端点活着」≠「它供得上路由表要的模型」（2026-10-23）

§5.15 报的是「路由表 28 模型 / 33 落点 / 6 后端端点，**6/6 全部 READ**」，
并诚实标注了一句：**「声明的落点真在它声明的端点上」这一层还没逐条核对 ⇒ 不可判**。
本轮把这一层**做出来**了 —— 结果是 §7 里「默认可执行率」模型侧**第一次变成可判**，
而且**数字比预想的难看得多**。

#### ① 逐条核对的结果：33 条落点里**当前能服务的只有 19 条**

| 判定 | 条数 | 含义 |
|---|---|---|
| **`EXACT`** | **19** | 端点确实以 `backend_model_id` 提供该模型 —— **真能服务** |
| `ALIAS` | 0 | 有这个模型，但名字对不上（路由层名 ≠ 后端面名） |
| **`NOT_LOADED`** | **9** | **库存里有、当前没加载** ⇒ JIT 按需加载**能救**（**缺口，不判红**） |
| `NOT_LOADED_MAYBE` | 1 | 名字近似（量化/发布者前缀不同）⇒ 可能已下载，需人工确认（**缺口，不判红**） |
| **`HARD_MISSING`** | **4** | **端点与库存里都没有** ⇒ 模型**压根不存在**（**矛盾，判红**） |
| 不可判 | 0 | 端点未测 / 读不到 |

⇒ **当前可服务率 19/33 = 57.6%**；算上「装了没加载」是 **28/33 = 84.9%**。

按端点拆开看，**问题全集中在两个后端**：

| 端点 | 声明 | 可服务 | 没加载 | **压根没有** | 端点实况 |
|---|---|---|---|---|---|
| `127.0.0.1:8000`（MBP omlx_app） | 8 | **8** | 0 | 0 | 端点 12 个模型 |
| `127.0.0.1:1234`（MBP LM Studio） | 12 | 2 | **10** | 0 | 端点只列 **2** 个（已加载），**库存 96** |
| `100.64.110.118:11434`（mini Ollama） | 5 | 3 | 0 | **2** | 端点 4 个模型 |
| `100.64.43.36:1234`（y7000p LM Studio） | 3 | **3** | 0 | 0 | 端点 79 个 |
| `100.64.110.118:1234`（mini LM Studio） | 3 | **3** | 0 | 0 | 端点 79 个 |
| `127.0.0.1:11434`（MBP Ollama） | 2 | 0 | 0 | **2** | 端点 3 个模型 |

**4 条「压根没有」是什么**（全部是 Ollama 后端 —— Ollama 没有 JIT 按需加载，
不在 `ollama pull` 过的模型就是**没有**）：
`qwen3.5:9b-32k`（mini Ollama，被 **2 条**落点同时引用）·
`glm-4.7-flash:q4_k_m`（MBP Ollama）· `qllama/bge-reranker-v2-m3:q4_k_m`（MBP Ollama）。

**反过来说**：**唯一一条 100% 健康的路是 omlx_app**（8/8）；
LM Studio 那 12 条不是「坏了」，是**装了没加载**（库存 96 个，只加载 2 个）；
Ollama 那 4 条**才是真缺陷**。

#### ② 这一层为什么以前会骗人：三个陷阱

1. **「端点 READ」只证明端点活着** —— 不证明**它供得上**路由表要的那些模型。
   §5.15 的「6/6 全 READ」曾被当成模型侧 100% 可用的证据，**那是端点层，不是落点层**。
2. **两个名字空间**：路由表里 `model_id`（路由层）与 `backend_model_id`（**后端认的名字**）
   是**两回事**。拿 `model_id` 去比端点清单，会得到一个**假的「全都不存在」**。
   实测证明这个坑是真的：`google/gemma-4-e2b`、`zai-org/glm-4.6v-flash`、
   `qwen/qwen3-coder-next` 三个名字**都带发布者前缀**，去掉前缀才对得上。
3. **「端点没有」≠「没装」**：`/v1/models` 在 LM Studio 上**只列已加载的模型**。
   若只看它，会把 **10 条「装了没加载」误判成 10 条硬缺陷** ⇒ **假红**。
   所以必须再读一份**库存清单**（`/api/v1/models` 列**已下载**的），两者之差
   就是「装了没加载」。**没有库存接口的后端（Ollama）⇒ served 清单就是全部**。

⚠ **库存相似度必须设门槛**：`embedding` 是 `embeddinggemma-2:latest` 的**子串**
—— 不设门槛就会把一个**真没有**的模型误判成「已下载未加载」
（本轮门槛 **0.6**，并由合同测试锁住）。

#### ③ 反向缺口：有货，但没有落点

端点上**实测有货**、但路由表**没有落点**的有 **160 条（85 个不同模型名）**
—— 例如 `asr-whisper` / `tts-kokoro` / `tts-qwen3` 在 omlx_app 上有货但没被路由；
两个 LM Studio 各有 **79 个**模型在服务，却只有 3 个被路由表引用。

⚠ **这不等于坏**：LM Link 池可能自行分流（§5.15 实测「落点**不由路由表决定**」）。
但**路由表视角下这些模型不可达** —— 这是**两套真相**，谁当家还没定。

#### ④ 于是 §7「默认可执行率」模型侧**从「不可判」变成可判**

| 层级 | 判据 | 实测 |
|---|---|---|
| **端点层** | 路由表声明的后端端点可连率 | **6/6 = 100%**（§5.15） |
| **落点层** | 声明的落点里，其模型真在**它自己声明的端点**上的比例 | **19/33 = 57.6%**（本轮） |
| **库存层** | 库存里有、按需加载能救回来的 | **28/33 = 84.9%**（本轮） |

⇒ **「默认可执行率」必须分两层报**，否则 **100% 会掩盖 57.6%**。
**B3 的试点（判据须可机读、可回放）现在有了可机读的数字**。

#### ⑤ 探针与门禁

- 探针新增 **`placement_verification` 段**（逐条落点核对）＋ **反向缺口统计**；
  路由表采集脚本新增输出 **`placements_detail`**（每条落点的 `backend_model_id`／
  `base_url`／`backend_known`）与 **`model_ids`**；端点采集脚本新增读**库存清单**。
- 合同测试 **66 → 98 项**；变异 **19 → 40 个，40/40 全被抓住**（新增 21 个落点相关变异点）。
- **未新增任何门禁 / 退出码**（遵守 §4.9「不再加门禁」）——
  落点漂移**只报告、不拦**；要不要把它升级成门禁，登记为 **#25** 待你拍板。

> **教训（第二十二例）**：**「可连」与「可供得上」是两件事，混在一起报就是假绿。**
> 「6/6 端点全 READ」听起来像模型侧 100% 可用，
> 实际只有 **57.6%** 的落点**此刻**真的能服务那个模型。
>
> **推广规则的第十五版再加一层**：**写判据时，除了「量的口径」和「数的来源」，
> 还要写清「**判的是哪一层**」** —— 端点层 100% 与落点层 57.6% **同时成立**，
> 差别只在**判的是哪一层**。
> 而「**哪一层**」又取决于**对照的键**：路由层名字对端点层名字 ⇒ 拿错键必然假红。

| **§4.1 第二层读数（落点存在性核对）** | **已完成**（只读） | 方案新增 **§5.19**：把 §5.15 标注为「**这一层还没逐条核对 ⇒ 不可判**」的缺口**做出来** —— 33 条落点里**当前能服务的只有 19 条（57.6%）**：**9 条装了没加载**（LM Studio 库存 96 个、只加载 2 个 ⇒ JIT 能救，**缺口不判红**）＋ **1 条名字近似** ＋ **4 条模型压根没有**（Ollama 后端：`qwen3.5:9b-32k` 被 2 条落点同时引用、`glm-4.7-flash:q4_k_m`、`qllama/bge-reranker-v2-m3:q4_k_m` ⇒ **矛盾**）。**唯一 100% 健康的是 omlx_app（8/8）**。反向缺口：**160 条端点上有货但路由表没落点**（85 个不同模型名）。探针新增 `placement_verification` 段；合同测试 66 → **98 项**、变异 19 → **40/40 全被抓住**。**未新增门禁 / 退出码**（§4.9）⇒ §7「默认可执行率」模型侧**从「不可判」变成可判**：端点层 100% ＋ **落点层 57.6%**。教训（第二十二例）＋ **第十五版再加一层**：**还要写清「判的是哪一层」** |
| **§4.3 第三个读数（记忆侧 recall live 可测性）** | **已完成**（只读） | 方案新增 **§5.20**：§7 里那句「记忆侧 recall live 仍 `unmeasured`」**是没有信息量的** —— 判据、门禁、观测面**三样早就齐了**（omostation 的 `bin/gac/check-memory-os-surfaces.py` 的 `check_default_execution_seam()`，**已进 CI surfaces 注册表**，读 `<state-root>/runtime/mos/observations.jsonl`）。实测：观测文件**不存在** ⇒ **默认 env 下的真实召回执行 = 0 次**（**不是「读不到」** —— 这个 seam 只在真实执行被证明时才写）。**「谁负责让它非 0」三问答完**：① `MOS_LIVE_*` **没人设**（launchd 0 / crontab 0 / 当前 env 全关）② **没有任何排程**在跑 MOS ③ `mos` 只装在 `projects/kairon/.venv`，**默认解释器 import 不到** ⇒ `minerva` 的 `except Exception` **静默降级**。探针新增 `--mode recall` 段；合同测试 35 → **62 项**；**这个探针此前没有变异验证，本轮一并补上**（25 个，**25/25 全被抓住**）。**未新增门禁 / 退出码**。教训（第二十三例）＋ **推广规则第十六版**：**读数写「不可判」之前先问「判据存在吗」** |
| **§4.8 第三层读数（裁决「是不是人做的」）** | **已完成**（只读） | 方案新增 **§5.21**：§5.18 问「一次真实裁决缺 Evidence 那一环」的**产出方在哪儿** —— 答案：就在 **`cockpit workflow mesh personal …`** 六个 CLI 子命令里（`confirm`→`draft`→`feedback`），**机制齐了，一次都没被走通**（`record_evidence()` 调用次数 **0**）。顺带发现**更严重的事**：台账里那 2 条 `Outcome.Human.v1` **一条都不是人做的** —— 一条 Decision 自己写着「**测试**」、两条 Decision→Outcome 间隔都 **< 1.6 毫秒**（其中一条还填着**编的** `review_duration_seconds: 45.0`）、另一条来自**自动桥** `scene-outcome-bridge` 且 `verdict` **硬编码** `accept`。⇒ **「本人裁决 = 0」要再精确一层**：不是「三环不齐所以不算」，而是**那两条本身就名不副实** ⇒ **数一下 `event_type` 就会得到「本人裁决 2 次」这个错误结论**。探针新增 `adjudication` 段（四条可机检判据：复核时长 / 无自动桥标记 / 间隔 ≥ 人类反应下限 / Decision 非测试）；实测 **2 条裁决事件、通过判据 0 条**；合同测试 91 → **105 项**、变异 28 → **39/39 全被抓住**。**未新增门禁 / 退出码**。教训（第二十四例）＋ **推广规则第十七版**：**连「事件类型名」也只是声明** |

### 5.20 §4.3 的第三个读数：记忆侧 recall live —— 从「unmeasured」到**实测 0 次**（2026-10-23）

§7 的度量表里，模型侧经 §5.19 已经**可判**，而记忆侧那一格一直写着
**「recall live 仍 `unmeasured`（`MOS_LIVE_*` 默认关）」** ——
**这句话本身就没有信息量**：它既没说「读不到」，也没说「是 0」。
本轮把它变成一个**可判、可机读、可回放**的读数。

#### ① 判据**早就存在**，而且不是本轮发明的

omostation 仓里已经有一条**只追加观测文件**：
`<state-root>/runtime/mos/observations.jsonl`
（由 `mos.observations.record_real_execution` 写入，
**只在 `data_mode ∈ {live, mixed}`（真实、非 fixture）执行被证明时才写**，
`fixture` 一次都不写；还带 `default_env` 布尔标记）。

⇒ 判据（**量的口径与数的来源写在同一句话里**）：
**分子**＝观测文件里 `data_mode ∈ {live, mixed}` **且** `default_env is True` 的条数
—— 也就是「**默认 env 下被证明跑过真实召回**」的次数。

而且它**已经有门禁**：`bin/gac/check-memory-os-surfaces.py` 的
`check_default_execution_seam()`（**已进 `.omo/_truth/registry/ci-surfaces.yaml`**，
gac-gate CI blocking）—— 它实测的当前输出是：

> `WARN ADR-0464 execution seam: no real (non-fixture) MOS execution has been observed
> (/Users/xiamingxing/Workspace/runtime/mos/observations.jsonl); registry 'status: phase10'
> is a declaration, not liveness. ADVISORY — promote to ERROR once a baseline record exists.`

⚠ **门禁自己的注释里写明了升级路径的前置条件**：
「**once a baseline record is observed in production and committed as evidence
for the owning BET**」⇒ **升为 ERROR 现在还不能做**（前提没满足），
但**判据、门禁、登记**三样**都齐了** —— 这不是「有指标无判据」。

#### ② 实测：默认 env 下的真实召回执行 = **0 次**（不是「不知道」）

观测文件**根本不存在**（`~/Workspace/runtime/mos/` 目录在，只有 `store.json`）。
⇒ **不是「读不到」，是「一次都没发生过」** ——
因为这个 seam **只在真实执行被证明时才写**，它不存在**本身就是答案**。

#### ③ 「谁负责让它非 0」——推广规则第九版，三问全部答完

| 问 | 实测答案 |
|---|---|
| ① **谁设 `MOS_LIVE_*`？** | **没有人** —— launchd plist **0 处**、crontab **0 处**、当前 env **全关** |
| ② **谁在排程里跑 MOS？** | **没有任何排程** —— crontab 35 条里 **0 条**碰 MOS |
| ③ **默认 env 下包在不在？** | **不在** —— `mos` 只装在 `projects/kairon/.venv`，**默认 `python3` import 不到**（`ModuleNotFoundError: No module named 'mos'`） |

⇒ 连带一条**静默失败链**：omostation 的 `minerva` CLI 里
`from mos.service import MemoryOS` 被包在 `except Exception` 里 ——
用**默认解释器**跑时它抛 ImportError，**被就地吞掉、只打印一行「mos 跳过」**。
⇒ **失败不会变成错误，只会被降级。**

#### ④ 于是 B3 的记忆侧试点判据**可机读了**，但**分子恒为 0**

探针新增 **`--mode recall`** 段（`scripts/memory_layer_probe.py`）：
观测读数（记录数 / 真实执行数 / 默认 env 数 / **最新一条距今天数**）＋
**判据存在性**（门禁源码在不在、读不读 seam、分不分 `default_env`、
**有没有进 CI surfaces 注册表**）＋ **谁负责让它非 0**（开关设定者 / 排程调用方 /
默认 env 开关状态）。

判定态六分：`NEVER_EXECUTED` / `LIVE_ONLY_UNDER_OVERRIDE` / `NO_REAL_EXECUTION` /
`PROVEN_FRESH` / `PROVEN_STALE` / `UNDECIDED`。

⚠ **诚实的边界**：这一段证明的是「**有没有被证明过**」，
**不是**「每次调用都是 live」的**比例** —— 观测文件按 `MOS_SEAM_MIN_INTERVAL`
（默认 300 秒）限流，**per-call 比例它给不出来**。§7 那一格要写的是
「**默认可执行率（记忆侧）= 0%**（以「被证明过」为口径）」，
**不是**「比例未知」。

#### ⑤ 探针与门禁

- 探针新增 `--mode recall` 段 ＋ `--omostation-dir` / `--seam` / `--freshness-days`；
  **未新增任何退出码**（遵守 §4.9「不再加门禁」）。
- 合同测试 **35 → 62 项**；**这个探针此前只有合同测试、没有变异验证** ——
  本轮**一并补上**：变异 **25 个，25/25 全被抓住**（其中 7 个覆盖旧有的
  ingest / inventory 两段，18 个覆盖新增的 recall 段）。

> **教训（第二十三例）**：**「unmeasured」是一个没有信息量的词。**
> §7 里「记忆侧 recall live 仍 `unmeasured`」这句话，
> 在判据、门禁、观测文件**三样都齐**的情况下，
> 实际上说的是「**默认 env 下的真实召回执行 = 0 次**」——
> **一个已经被判过的 0，被写成了一个未知**。
>
> **推广规则的第十六版**：**读数写「不可判」之前，先问「判据存在吗」。**
> 判据在、门禁在、观测面在 ⇒ 「不可判」多半不是「不可判」，
> 而是**「判了但没人把 0 写出来」** —— **那是台账问题，不是方法问题**。
> 而**「0」的归因**（谁负责让它非 0）比 0 本身更有用：
> 本轮一次就答出了**开关没人设、排程没有、包不在默认解释器上**三条。

### 5.21 §4.8 的第三层读数：「`Outcome.Human.v1`」一条都不是人做的（2026-10-23）

§5.18 报的是「一次真实裁决**缺 Evidence 那一环**」，并把「让一次真实裁决产出三环齐备的
episode」列为 #24 的第 2 件事。本轮去找「**那一环的产出方到底在哪儿**」，
答案很清楚 —— **而且顺带发现了一件更严重的事**。

#### ① 产出方找到了：机制**早就齐了**，一次都没被走通

| 环 | 产出方（omostation 源码） | 实际调用次数 |
|---|---|---|
| Decision | `omo-personal-episode`（`personal_episode.py`） | **3**（其中 1 条是测试） |
| **Evidence** | **`personal_episode.py:751` 的 `record_evidence()`**；唯一的生产调用方是 **`cockpit/src/cockpit/web/api_workflow_mesh_operations.py:1140`**（`POST /api/workflow-mesh/personal-episode/execute`） | **0** |
| Outcome | `omo-personal-episode`；其中 1 条来自**自动桥** `scene-outcome-bridge` | **2**（**都不是人**，见下） |

而 `record_evidence()` 的内部机制是**两段式**：
先写 `Evidence.LocalDraft.v1`；**再**要求该 episode 同时有
`Mandate.Granted` 规范事件 **且** `Action.Succeeded` 权威事件，
才写 `EvidenceRecorded.v1` —— 否则**提前 return**。
⇒ 台账里**连 `Evidence.LocalDraft` 都是 0** ⇒ **`record_evidence()` 一次都没被调用过**。

`cockpit` 这一侧对应**六个 CLI 子命令**（`cockpit workflow mesh personal …`）：
`setup` / `ingest` / **`confirm`**（授权）→ **`draft`**（产出证据）→
**`feedback --verdict accept`**（裁决）→ `status`。

⇒ **§5.18 给 #24 的第 2 件事，答案不是「造机制」，而是「**走一次那三个子命令**」** ——
机制、端点、CLI 全都实现了，**只是从来没有被人走过一次**。

#### ② 但更严重的事：台账里那 2 条 `Outcome.Human.v1`，**一条都不是人做的**

| seq | episode | Decision → Outcome 间隔 | 载荷 | 判定 |
|---|---|---|---|---|
| 16 | `episode_d3f0b2f6…` | **1.62 毫秒** | `verdict: accept`、`review_duration_seconds: **45.0**`；而它的 Decision 的 `why_now` 明写「**测试**北极星 v2 因果事件流 (替代 consumer=human 自报)」 | **不是人做的**（测试 ＋ 间隔 ＋ **编的复核时长**） |
| 20 | `episode-9cfa3ec3…` | **1.15 毫秒** | `source: scene-outcome-bridge`、`verdict: **硬编码** accept`、`review_duration_seconds: **null**` | **不是人做的**（自动桥 ＋ 无复核时长） |

⚠ **「复核时长 45 秒」和「间隔 1.62 毫秒」放在一起是自相矛盾的** ——
人不可能在 1.62 毫秒里花掉 45 秒复核。**那 45.0 是填进去的。**

⇒ **「本人裁决 = 0」这个结论要再精确一层**：
之前说「三环不齐所以不算合格」；**现在说：那 2 条事件本身就名不副实** ——
事件类型叫 `Outcome.Human.v1`，**但里面没有一条是人做的**。

⇒ **这暴露了一个命名层面的风险**：任何人只要在台账里数一下
`event_type = 'Outcome.Human.v1'`，都会得到「**本人裁决 2 次**」这个**错误结论**，
并据此认为环 I 已经启动。**这比「0 次」更危险 —— 它看起来像进展。**

#### ③ 于是探针给「本人裁决」补上了一个**可机检的判据**

探针新增 **`adjudication` 段**：逐条裁决事件判「**是不是人做的**」，
**四条全部可机检**（都能从台账行本身读出来）：

| # | 判据 | 为什么 |
|---|---|---|
| ① | 载荷有 `review_duration_seconds` | 记录过一次**真实**复核时长 |
| ② | 载荷**没有**自动桥标记（`source`） | 自动桥会**硬编码** `verdict` |
| ③ | Decision → Outcome 间隔 ≥ **人类反应下限**（默认 1 秒） | 人做不到秒回（**辅证**，阈值可调，单独用会误判「秒回」的真人） |
| ④ | Decision 的 `why_now` / `request_id` **不是测试**标记 | 测试不是业务裁决 |

**实测：裁决事件 2 条 · 通过判据 0 条 · 机器写的 2 条**（理由分布：
`decision_outcome_gap_too_short`×2 · `machine_source`×1 ·
`no_review_duration`×1 · `decision_marked_as_test`×1）。

⚠ **这一段不是「采纳数」** —— 采纳数仍是**合格个人 episode**（三环齐备，= 0）。
它是**采纳数的过滤网**：先把「名字写着 Human、实际机器写的」剔掉，再谈三环齐不齐。
⚠ **读不到台账 ⇒ 连分母都报「未知」，不是 0**。

#### ④ 探针与门禁

- 探针新增 `adjudication` 段 ＋ 台账查询多取 `sequence` / `payload_json`；
  **未新增任何门禁 / 退出码**（遵守 §4.9「不再加门禁」）。
- 合同测试 **91 → 105 项**；变异 **28 → 39 个，39/39 全被抓住**
  （新增 11 个变异点；其中 2 个第一版逃逸：
  「载荷没读出来」与「读不到台账报 0」—— 都要靠**集成路径**才抓得住）。

> **教训（第二十四例）**：**事件类型名、字段名、表名里写着 `Human` / `user` / `real` 的，
> 不等于它是人做的。**
> `Outcome.Human.v1` 是一条**声明**（「这是一次人的裁决」），
> 而**事实**是「谁在什么时刻写的」——
> 实测两条都写在 **1.2–1.6 毫秒**内，其中一条的 Decision 自己写着「**测试**」，
> 另一条来自**自动桥**且 verdict **硬编码** `accept`。
>
> ⇒ 更危险的不是「0 次」，是「**看起来像进展的 0 次**」：
> 只要数一下 `event_type`，就会得到一个**错的方向**的乐观结论。
>
> **推广规则的第十七版**：**名字是声明，不是事实 —— 这条规则要再往里推一层：
> 连「事件类型名」也只是声明。**
> 要验「是不是人做的」，得用**能独立佐证的旁证**：
> **谁写的**（producer / source）· **什么时候写的**（间隔）·
> **写的时候有没有代价**（复核时长 / 反馈 id）· **它是不是测试**。
> **一条旁证都没有 ⇒ 默认按「不是人做的」算**，而不是按名字信它。

### 5.22 §4.2 的第二个读数：「真在跑的 agent cell」= 0，而读数里那个 1 是**冒烟产的**（2026-10-23）

§0.1 的 §4.2 一行写的是「`agent_cells` / `persistent_roles` = `UNREADABLE`（**不是 0**）」——
这一轮去找**「真在跑的 agent cell」到底有几个**，答案比「读不到」更硬：**是 0**。
但过程里挖出**两件比 0 更麻烦的事**：**读数里那个 1 是冒烟测试产的**，
以及**写方目录里躺着单元测试写进去的数据**。

#### ① 先把「谁写、谁读」对齐：三处路径

| 角色 | 路径 | 来源 |
|---|---|---|
| **写方**（运行时真正写的） | `projects/omo/.omo/state/agent-cell/` | 由 `projects/omo/src/omo/resident/cell_state.py:12` 的 `ROOT = Path(__file__).resolve().parents[3]` **推导**（不是写死） |
| **读方**（采集器读的） | `~/Workspace/.omo/state/agent-cell/` | `bin/panorama/panorama-collect.py:2390` |
| **冒烟写方** | **就是读方那个目录** | `bin/ssot/agent-cell-pool-live-smoke.py:22`：`DEFAULT_STATE_FILE = ROOT / ".omo/state/agent-cell/cell_states.json"` |

⇒ **状态目录分叉**（§5.8 已记过）：运行时写 `projects/omo/…`，采集器读 workspace 根 ⇒
**运行时的真实 cell 永远到不了读数**；而**读方里的东西只可能来自冒烟脚本**。

#### ② 读数里那个 1，是**冒烟测试产的**

读方 `cell_states.json` 2535 字节，1 个 cell `cell-0ae88a78b6bc`：

- `context.intent.schema = "agent-cell-smoke-intent/v1"`（`plan` / `result` 同样带 `smoke`）；
- 同目录 `live-smoke-receipts.jsonl`：`smoke_id: smoke-20261022T155431Z-…`、**`value_claim: "NOT_PROVEN"`**；
- 文件 mtime `2026-10-22 23:54`，与 receipt 的 `finished_at: 2026-10-22T15:54:31Z` **逐秒吻合**。

读方 `semantic/roles.jsonl` 的 **2 条**（就是 `persistent_roles` 验收线的来源）：
`role:agent-cell-semantic-planner` / `role:agent-cell-semantic-executor` ——
这两个 role_id 是 `bin/ssot/agent-cell-semantic-smoke.py:27-28` 的**硬编码常量**。

⇒ **W1 验收线的两条：`agent_cells.active ≥ 1` 与 `persistent_roles.total ≥ 1`，在当前状态下都不成立。**

#### ③ 写方是**空对象** ⇒ 这是「真 0」，不是「读不到」

写方 `cell_states.json` **存在**、2 字节、内容 `{}` ⇒ **运行时确实没写过任何 cell**。
（**文件不存在**才是「读不到」；两者必须严格分开 —— 这正是本轮新增的判据。）

再往下一层问「**为什么是 0**」：

| 检查 | 结果 |
|---|---|
| 生产写方路径存在吗？ | **存在** —— `cell_pool.py:398` → `self.state_manager.save_state(snapshot)`（`enable_persistence` 默认 True） |
| 有在跑的生产进程持有 CellPool 吗？ | **没有** —— 本机唯一在跑的 `bin/ssot/resident-orchestrator-daemon.py`（pid 1435，自 10-18 起）里**零个** `CellPool` / `cell_handler` / `cell_state` 引用 |
| 写方旁证（`memory-network/published.jsonl`）里的 `cell-001` / `cell-002` 是什么？ | **单元测试的夹具** —— 见下 |

⚠ **第三行是本轮最扎眼的一条：单元测试把数据写进了生产状态目录。**
`cell_memory_network.py:19-22` 的 `ROOT = parents[3]` ⇒ 默认目录**就是写方那个目录**；
而 `projects/omo/tests/test_age_v2_memory_network.py` 里的 `MemoryNetwork()` **不带任何路径参数** ⇒
测试的 `cell-001` / `cell-002` 就落在 `projects/omo/.omo/state/agent-cell/memory-network/`。
**逐字比对**：`published.jsonl` 的 8 条记录（= 2 次运行 × 4 条）内容是
`"Architecture decision: use microservices"` / `"Use Python for backend"` /
`"Database optimization completed"` / `"Use React for frontend"` ——
**这四个字符串在整个工作区里只出现在两个地方**：那个测试文件，和这个生产状态目录。

⇒ **写方 `memory-network/` 是 100% 测试污染**；
⇒ **`cell_states.json` 的空对象也是测试留下的**（mtime `10-19 06:48`），**不是「跑过但没留下」的证据** ——
**真 0 是真的，但成因是「生产上没有活的 agent cell 写方路径」，不是「跑过又清零」。**
⇒ 更推一步：**写方目录里的任何内容都不能默认当成生产事实**，得逐条问「这是谁写的」。

#### ④ 探针给「真在跑的 cell」定了权威口径

新增 `--mode liveness`（**只报告、不加退出码**）：

| 判据 | 实现 |
|---|---|
| 判据只看**写方** | 写方路径由**源码推导**（`derive_runtime_state_dir`），不写死；**推导不出来 ⇒ 不可判**，不退回硬编码路径 |
| **剔掉冒烟** | cell **自证**：先看 `context.intent/plan/result.schema` 里的 `smoke` 字样（最可靠），再看 `cell_id` / `episode_id`；**不看 `handoff_log`**（嵌套上下文不足以定性） |
| **空对象 vs 不存在** | `ABSENT`（不存在）⇒ `UNRESOLVABLE`（**不可判**）· `READ` 且 0 个 ⇒ `RUNTIME_ZERO`（**真 0**）· `READ` 且有非冒烟 ⇒ `RUNTIME_ACTIVE` |
| 读方只作对照 | 读方的 cell / role 单独报（`reader_cells_non_smoke` / `reader_smoke_roles`），**绝不参与判定** |
| 旁证对账 | 写方 `memory-network/published.jsonl` 的 cell_id 与主账对不上 ⇒ `published_cells_not_in_states` |

**实测（mini，同一台，可复跑）**：

```
判定 RUNTIME_ZERO（真 0）
  写方 cell_states: …/projects/omo/.omo/state/agent-cell/cell_states.json  状态=READ  共 0 个 → 剔冒烟后 0 个
  读方 cell_states: …/.omo/state/agent-cell/cell_states.json              状态=READ  共 1 个 → 剔冒烟后 0 个（冒烟 1 个）
  读方 persistent roles: 共 2 条（冒烟角色 2 条）
  写方旁证 cell_id: ['cell-001', 'cell-002']  ⚠ 这些 cell 主账里一个都没有
```

#### ⑤ 探针与门禁

- 探针新增 `--mode liveness` ＋ `liveness` 段；**未新增任何门禁 / 退出码**（遵守 §4.9「不再加门禁」）；
- 合同测试 **30 → 56 项**；变异 **9 → 36 个，36/36 全被抓住**
  （新增 27 个变异点；按「等价变异＝无效变异」的纪律**逐个配了区分性夹具** ——
  例如「冒烟只看 cell_id」必须有「cell_id 不含 smoke、schema 含 smoke」的夹具才抓得住）；
- ⚠ **一个诚实标注**：冒烟**角色**判定用的是**命名启发式**（role_id 命中冒烟脚本硬编码的角色名），
  **不是铁证** ⇒ 因此探针把角色 id **原样输出**，让人能自己判。

> **教训（第二十五例）**：**冒烟产物会住在生产状态目录里，而且长得很像真产物。**
> 读方那个 `cell-0ae88a78b6bc` 有完整的 cell 结构、完整的 handoff 链、完整的 receipt digest ——
> **看起来就是「有一个 cell 在跑」**。它唯一的破绽是**它自己身上的 schema 名**。
>
> ⇒ 更狠的一句：**单元测试写进了生产状态目录** ——
> `projects/omo/tests/test_age_v2_memory_network.py` 的 `cell-001` 逐字出现在
> `projects/omo/.omo/state/agent-cell/memory-network/published.jsonl` 里。
> 这意味着**写方目录里的任何内容都不能默认当成生产事实**。
>
> **推广规则的第十八版**：**判「现在有几个」之前，先问三件事：**
> **① 读的是不是写方的那一份**（不是 ⇒ 读到的是别的东西）；
> **② 那份东西里有没有冒烟 / 测试产物**（有 ⇒ 要剔掉，并说清剔了几条）；
> **③ 空对象与读不到分不分得开**（分不开 ⇒ 报「不可判」，**不要报 0**）。
>
> **这条对 §7「默认可执行率」是通用规则** —— 落点层 57.6%、记忆侧实测 0 次、agent cell 真 0，
> 三条都是同一把尺子量出来的：**先确认读的是谁写的，再谈数。**

### 5.23 §4.6 的第四层读数：周回顾选的卡，裁决写方**一张也看不到**（2026-10-23）

§5.9 查清「卡片产出链三处断点」，§5.11 量出周回顾首批的口径，§5.12 查清「回执链断在写」。
这三段**各自都对**，摆在一起却漏掉一件更要紧的事：**它们读的不是同一份卡。**

#### ① 两份卡表，两个权威

| 角色 | 读哪一份 | 实测 |
|---|---|---|
| **周回顾批次**（主环的燃料） | **md 视图** `~/Documents/@驾驶舱/CARDS/` | **408 张**（唯一 id 392） |
| **人看的**（`cockpit cards list/search/get`） | 同一份 md 视图（`cockpit/commands/cards.py:35`：`CARDS_ROOT = _get_cockpit_dir() / "CARDS"`） | **408 张** |
| **唯一能改卡片状态的**（`omo_cards update`） | **SQLite SSOT** `~/Workspace/data/cards/cards.db`（`omo_cards.py:23`：`DB_PATH = parents[4] / "data/cards/cards.db"`） | **2 行** |

而那 2 行是**自动生成的层违规卡**，**标题都一模一样**：
`DEBT-ENFORCE-2026-10-11-mbp-magpie-woolly-ba` /
`DEBT-ENFORCE-2026-10-12-mbp-magpie-woolly-ba`
= 「层违规: mbp-magpie-woolly-balloon.md 在 L1 → 应下沉到 L1」。

⚠ 而 `cockpit cards` 的子命令只有 `list` / `get` / `search` / `serve` ——
**没有任何「裁决/改状态」的入口**；写入口只有 `omo_cards update` 一个。

#### ② 于是裁决这一步现在**必然失败**

`cmd_update` 的第一件事就是查库（`omo_cards.py:325-330`）：

```python
row = conn.execute("SELECT * FROM cards WHERE id = ?", (args.id,)).fetchone()
if not row:
    print(f"❌ Card not found: {args.id}")
    return 1
```

⇒ **周回顾选出的 10 张卡，裁决写方一张也看不到**（覆盖率 **0%**）。
⇒ **裁决链、回执机制、裁决人 —— 就算全都齐了，这一步也会返回 `Card not found`。**

⇒ 这把 §5.12 的结论再精确了一层：**「回执链断在『写』」不是回执机制坏了** ——
`omo_cards.py:357` **确实**写 `card_history`；**机制好着呢，
只是它写的那张表里，没有周回顾要裁决的卡。**

#### ③ 探针给这次对账加了 `adjudication_fuel` 段

四态，**每一种都不能互相顶替**：

| 判定 | 含义 |
|---|---|
| `UNRESOLVABLE` | 写方源码 / SSOT / 批次读不到 ⇒ **不可判**（≠ 不可达） |
| `NO_FUEL` | 周回顾批次 **0 张卡**（**已知的 0**，不是未知） |
| `UNREACHABLE` | 有卡，但写方**一张也看不到** |
| `REACHABLE` | 写方能看到（可能只是一部分 ⇒ **同时报覆盖率**） |

写方库路径**从源码推导**（`derive_write_side()`：读 `omo_cards.py` 的
`DB_PATH = Path(__file__).resolve().parents[N] / …`），**不写死**；
推导不出来 ⇒ **不可判**。写方对「不在库里的卡」的行为也是**从源码文本判定**
（`REJECT_UNKNOWN`），**不执行它**。

**实测（mini，可复跑）**：

```
裁决链燃料对账（周回顾选的卡，裁决写方看得见几张）:
  周回顾批次 10 张卡（md 视图）  vs  写方库里 2 张（SQLite SSOT）
  写方库路径（源码推导）: /Users/xiamingxing/Workspace/data/cards/cards.db
  写方对不在库里的卡: REJECT_UNKNOWN
  ⇒ 判定 UNREACHABLE  —— 可见 0 / 不可见 10（覆盖率 0.0）
```

#### ④ 探针与门禁

- 探针新增 `adjudication_fuel` 段（**只报告、不加退出码** —— 遵守 §4.9「不再加门禁」）；
- 合同测试 **101 → 118 项**；变异 **32 → 57 个，57/57 全被抓住**（新增 25 个变异点）。

> **教训（第二十六例）**：**一条链上每一段各自都对，不代表它们接得上。**
> §5.9 查产出链、§5.11 量周回顾口径、§5.12 查回执链 —— **三段的结论都成立**，
> 但没人问过一句「**周回顾选出来的那批卡，和裁决时能被改的卡，是不是同一批**」。
> 答案：**交集 = 0**。
>
> ⇒ 这才是 §4.6「两本账合流」真正要合的东西：**不是三个账本，是「同一批卡」**。
> 一个主环如果**读 A 表、用 B 表写**，它永远跑不起来 ——
> 而且**每一段单独看都健康**。
>
> **推广规则的第十九版**：**给一条链做体检时，除了「每一段通不通」，还要问「段与段之间传的是不是同一个东西」。**
> 判据：**两端的对象集合取交集**；交集为 0 ⇒ 链是**断的**，哪怕每段都报绿。
>
> ⚠ **这条对 agent cell 是同一个病的另一个马甲**（§5.22）：
> 运行时写 `projects/omo/.omo/…`、采集器读 `~/Workspace/.omo/…` ——
> **两边交集也是 0**，所以「读数看着有东西、实际是 0」。
> **卡片链与 agent cell 链是同一个断法** —— 这也说明
> **推广规则第十九版不是个案，是通用体检项**。

### 5.24 §4.3 的第四层读数：记忆链的「两端交集」—— mini 上 0 篇，MBP 上 29,682 篇，**但两份索引互不一致**（2026-10-23）

§5.20 量出「默认可执行性实测 0 次」（**执行**的 0）。
这一轮换一头查：**就算执行了，能召回出什么？**

⚠ **而且这一轮的判据先写错了，跨机一核就露馅** —— **过程本身是这一波最大的收获**。

#### ① 判据写在错误的层上（先记这个，因为它差点成为结论）

第一版判据：**「有文档来源的实体数」**，取自 `kos_entity_docs`（实体↔文档交叉表）。
在 mini 上读到 **0 行** ⇒ 我写下了「索引里 0 个文档实体」。

**跨机一核，露馅了**：MBP 上那个索引的 `kos_entity_docs` **也是 0 行**，
但 **`documents` 表有 29,682 篇** —— **文档确实索引了**。

⇒ **`kos_entity_docs` 是一张从未被写过的交叉表**（mini 的 1 份 ＋ MBP 的 2 份，
**三处全是 0**）⇒ 拿它当判据，**只会把「有索引」误报成「没索引」**。
⇒ **正确判据在文档层**：`documents` 表（＋ 它的 FTS 影子表 `documents_fts`）。

#### ② 修正后的读数：**同一路径，两台机器两个世界**

| 索引路径 | 角色 | mini | MBP |
|---|---|---|---|
| `~/Workspace/data/kos/kos-index.sqlite` | **kos MCP 实际读的**（`~/.claude.json` 的 `KOS_HOME`） | **目录不存在** | **382 MB · `documents` 29,682 篇** · mtime 10-21 20:32 |
| `~/.kos/kos-index.sqlite` | 包默认 | **73 KB · `documents` 表都没有**（**0 篇**）· 37 个实体**全是 `bos://` 注册** · mtime 08-19 | 213 MB · `documents` **13,588 篇** · mtime 10-13 |
| `~/Documents/.kos-index.db` | **L4 专用**（`kos-index.yaml` 的 `db_path`） | **不存在** | **不存在** |

⇒ **两处索引在 MBP 上并存、互不一致**：MCP 读的那份比包默认那份**多一倍**
（29,682 vs 13,588 篇），**mtime 差 8 天**（10-21 vs 10-13）
⇒ **它们不是同一份，也不是同步的两份** ——
**「哪一份是权威」从来没被定过**。
⇒ **三处索引声明里，两个不存在**（mini 上是三个里两个）。

#### ③ 而 mini 上那一份，是**空壳**

mini 的 `~/.kos/kos-index.sqlite` **73 KB / 3 张表**：
`kos_entities`(37) ＋ `kos_relations`(0) ＋ `kos_entity_docs`(0) ——
**连 `documents` 表都没有** ⇒ **文档索引从未在这台机器上建过**。
那 37 个实体的 `label` **100% 以 `bos://` 开头**（`zone=bos_registry`/`source=omo-bos`），
`created_at` **全部落在 2026-08-19T07:17:59 的 156 毫秒内**
⇒ **一次性注册快照，不是逐条摄入**。

⇒ **在这台机器上，召回链的「输出端」是空的**（源在 5.3 GiB，输出 **0 篇**）。

#### ④ 但即便在 MBP（索引最好的那台）上，链也还是断的

| 层 | 实测 | 判定 |
|---|---|---|
| **源** | `kos-index.yaml` 声明 **8 个索引源**（`@学习进化/_knowledge`、`_control`、`_storage`、`@驾驶舱`、`@工作文档`、`@家庭生活`、`@公共`、`@个人`）**全部指向 `~/Documents`**；KOS 与 cockpit **双根覆盖** | **源在** |
| **L4 专用索引** | `~/Documents/.kos-index.db` **两台都不存在** | ⚠ **L4 的知识（`@驾驶舱`/`@工作文档`/…）没进任何索引** |
| **索引调度** | `kos-index.yaml`：`strategy.schedule: manual`（「手动触发：`kos index --config kos-index.yaml`」）⇒ **0 条 cron / launchd** | **没人跑**（MBP 那份索引停在 10-21，已 2 天） |
| **聚合通道** | `bridge.status: provisioned`（「**Agora 尚未实现双索引聚合**」）· `target_mcp_tool: kos_search` | **出口没建** |
| **实体↔文档** | `kos_entity_docs` **三处索引全是 0 行** | ⚠ **实体层与文档层没有连起来** |
| **实体层** | MBP：62 个实体 ＝ **37 个 `bos://` 注册** ＋ **25 个 `mof-ssot`**（`source` 是真实文件路径，如 `~/Documents/@公共/_entities/组织/房山区卫健委.md`） | 实体层**很薄**（2.9 万篇文档只有 62 个实体） |
| **执行** | 默认 env 下真实召回执行 **0 次**（§5.20） | **没人调** |

⇒ **记忆链的问题不是「没有索引」，是「索引有好几份、互不一致、
哪一份是权威从没定过、而且没有调度、聚合通道也没实现」。**

#### ⑤ 探针与门禁

- 探针新增 `--mode fuel`（**只报告、不加退出码** —— 遵守 §4.9「不再加门禁」）；
  读数**带 `measured_from`**（推广规则第十一版：**同一路径在两台机器上是两个世界**）；
- 合同测试 **62 → 78 项**；变异 **25 → 48 个，48/48 全被抓住**（新增 23 个变异点；
  其中 **1 个变异点就是本轮真实犯过的那个错** —— 拿 `kos_entity_docs` 当文档判据）；
- ⚠ **诚实标注**：**本机（mini）读数不能代表 MBP**；跨机结论由**分别只读核对**得出。

> **教训（第二十八例）**：**判据写在错误的层上，跨机一核就露馅。**
>
> 我第一版拿 `kos_entity_docs`（实体↔文档交叉表）当「有文档来源的实体」的判据，
> 在 mini 上读到 0，写下了「0 个文档实体」——
> **而 MBP 上同一张表也是 0，但那台机器的 `documents` 表里有 29,682 篇。**
>
> ⇒ **推广规则的第二十版**：**判据要问「这一层的数是从哪张表来的，那张表在真机上真的被写吗」。**
> **别用一张「在真机上恒为 0」的表当判据** ——
> 它给不出 0，它只给出一个**从未被用过的字段**。
>
> ⇒ 而 §5.1 早就发现「**台账描述的不是本机**」⇒ 现在是「**索引描述的不是本机**」：
> **读数必须带 `measured_from`**，而且
> **跨机对照是判据的照妖镜** —— 单机跑出来「像样」的结论，一到另一台就变了。
>
> ⚠ 这条与推广规则第十九版合起来才完整：
> **第十九版**说「两端对象集合取交集」；
> **第二十版**说「**先确认这一层的数据从哪张表来，那张表在真机上被写了吗**」。
> **两条都做到，链才算体检过。**

### 5.25 §4.8 的第四层读数：「合格 episode」的真正判据是**规范链 12 段** —— 而台账里**一段都没有**（2026-10-23）

§5.18 报「合格个人 episode **0 / 门槛 30**（决策 3 · 证据 0 · 结果 2）」，
§5.21 判定「那 2 条 `Outcome.Human.v1` **一条都不是人做的**」。

这一轮问一个更根本的问题：**「合格」到底该怎么算？**
—— 因为 §5.18 那个「决策 3 条」，**按规范链算是 0 条**。

#### ① 判据在源码里，而且它自己写着「旧形态不能算数」

`projects/omo/src/omo/personal_episode_helpers.py` 的 `_canonical_chain_observation()`
里写着**合格个人 episode 的真正判据**：

- **规范链 12 段**，**顺序敏感**：`leg_types` 列表；
- 从 **`EpisodeClosed.v1`** 沿 **`causation_id` 倒着走**校验每一段；
- 另查 `chain_order_invalid` / `cross_principal_chain` / `cross_episode_chain` /
  `producer_mismatch` / `role_responsibility_identity_mismatch` /
  `mandate_authority_invalid` / `action_authority_invalid` /
  `mandate_after_action` / `mandate_revoked_before_action` /
  `principal_authority_unbound` / `revision_receipt_invalid` / `closure_schema_invalid`
  ＋ **5 个绑定 id 逐字校验**。

而 `omo_adjudication.py:73` 自己写着：

> 「legacy projection cannot qualify; canonical Event Ledger EpisodeClosed required」

⇒ **`Episode.Decision.v1` / `Outcome.Human.v1` / `Evidence.LocalDraft.v1`
是旧形态（legacy projection），按 omostation 自己的判据就不能让 episode 合格。**

#### ② 实测：12 段一段都没有

台账 `~/Workspace/runtime/omo/event-ledger.sqlite3` 共 **20 行**事件，形态全貌：

| 形态 | 条数 | 事件类型 |
|---|---|---|
| **规范链 12 段** | **0** | `SignalObserved.v1` / `RoleContextAssigned.v1` / `ResponsibilityLinked.v1` / `DecisionProposed.v1` / `HumanAdjudication.v1` / `MandateGranted.v1` / `ActionSucceeded.v1` / `EvidenceRecorded.v1` / `OutcomeObserved.v1` / `AdjudicationRecorded.v1` / `MemoryCandidateProposed.v1` / `EpisodeClosed.v1` —— **一条都没有** |
| legacy 形态 | 6 | `Episode.Decision.v1`×3 · `Mandate.Granted.v1`×1 · `Outcome.Human.v1`×2 |
| 治理事件 | 14 | `GovernanceEvent.v1`×1 · `Sovereignty.RoleAssigned.v1`×7 · `Sovereignty.RoleRevoked.v1`×6 |

⇒ **3 个 episode 各缺 12 段**；探针新段判定 **`CANONICAL_CHAIN_EMPTY`**、
合格 **0 / 3**。
⇒ **§5.18 报的那个「决策 3 条」，按规范链口径是 0 条** ——
**同一个台账，两个口径，差的不是一个数，是「这件事算不算数」的定义。**

#### ③ 12 段每一段都有生产写方 —— **我差点写成「第 1 段没人写」**

| # | 事件类型 | 生产写方（已逐个核对） |
|---|---|---|
| 1 | `SignalObserved.v1` | `personal_episode.py:516` `ingest_local_signal()` —— **位置参数** `self._broker.append(EVT_SIGNAL_OBSERVED, …)` |
| 2 | `RoleContextAssigned.v1` | `personal_episode.py:1045` `_ensure_context_and_decision_chain()` |
| 3 | `ResponsibilityLinked.v1` | `:1059` 同上（`causation_id` = 第 2 段的 `event_id`） |
| 4 | `DecisionProposed.v1` | `:1072` 同上（`causation_id` = 第 3 段的 `event_id`） |
| 5 | `HumanAdjudication.v1` | `:622` `confirm()`（`causation_id` = 第 4 段的 `event_id`） |
| 6 | `MandateGranted.v1` | `:1107` `_ensure_canonical_mandate()` |
| 7 | `ActionSucceeded.v1` | `:799` `record_evidence()` |
| 8 | `EvidenceRecorded.v1` | `:812` 同上 |
| 9 | `OutcomeObserved.v1` | `:958` `record_outcome()` |
| 10 | `AdjudicationRecorded.v1` | `:969` 同上 |
| 11 | `MemoryCandidateProposed.v1` | `:984` 同上 |
| 12 | `EpisodeClosed.v1` | `:999` 同上 |

⚠ **过程记录（这是本波最大的收获）**：
我第一版找写方用的是 `grep 'event_type=EVT_…'`
⇒ **第 1 段没匹配上** ⇒ 我一度准备把「**规范链第 1 段没有生产写方**」写进方案。

**这是错的** —— `ingest_local_signal()` 调的是
`self._broker.append(EVT_SIGNAL_OBSERVED, …)`，**事件类型是第 1 个位置参数**，
不带 `event_type=` 关键字 ⇒ **写方一直都在，是我的判据比事实窄。**

> **教训（第三十例）**：**判据本身也会骗人。**
>
> ⇒ **推广规则的第二十一版**：**「找写方」这件事也要有判据 ——
> 一个只认某一种调用形态的 grep，会给出「这个事件没人写」的假结论。**
> **判据比事实窄，报出来的 0 就是假的 0。**
>
> ⚠ 这和第二十版是同一族的病：**第二十版是「判据写在了错误的层上」，
> 第二十一版是「判据的覆盖面比事实窄」** ——
> **两个都是「先量判据，再量事实」。**
>
> ✅ 正确姿势（本波用的）：
> **把常量名的**所有**出现位置都列出来，再逐处看上下文是「写点」还是「读点/导出表」**
> —— `personal_episode.py:1388-1400` 那 13 行是 `__all__` 导出表，**不是写点**，
> 一看上下文就能排除。

#### ④ 五步就能走完规范链 —— **金标准测试已经证明了**

`projects/cockpit/src/cockpit/tests/test_api_personal_episode.py`
的 `test_personal_setup_ingest_system_draft_feedback_e2e`（**golden flow**）断言：

- 过滤出 12 个规范链事件后，**`[row["event_type"] for row in chain_rows] == canonical_types`**
  —— **顺序逐字相等**；
- **`current["causation_id"] == previous["event_id"]`** —— **逐段串联**；
- `broker.verify_chain()["ok"] is True`。

对应到五个动作（CLI 与 HTTP 端点**一一对应**）：

| 步 | CLI | HTTP 端点 | 产出哪几段 |
|---|---|---|---|
| 1 | `cockpit workflow mesh personal setup` | `/api/workflow-mesh/personal-episode/setup` | （角色/责任登记，非规范链段） |
| 2 | `… personal ingest` | `/api/workflow-mesh/personal-signal/ingest` | **第 1 段** `SignalObserved` ＋ **第 2/3/4 段** |
| 3 | `… personal confirm` | `/api/workflow-mesh/personal-episode/confirm` | **第 5 段** `HumanAdjudication` ＋ **第 6 段** `MandateGranted` |
| 4 | `… personal draft` | `/api/workflow-mesh/personal-episode/execute` | **第 7 段** `ActionSucceeded` ＋ **第 8 段** `EvidenceRecorded` |
| 5 | `… personal feedback --verdict accept` | `/api/workflow-mesh/personal-episode/feedback` | **第 9–12 段**（Outcome → Adjudication → MemoryCandidate → Closed） |

⇒ **机制是齐的**（§5.21 已经确认过一半），这一波把剩下那一半也确认了：
**12 段不是设计文档上的愿望，是有一条被测试逐字断言过的路径能产出它。**

#### ⑤ 三条硬约束（**订正 #27 的做法**）

> #27 第 1 条原来写的是「走一次 `confirm → draft → feedback`」。
> **那是三步，不是五步 —— 按三步走，第 4 段 `DecisionProposed.v1` 不存在，
> `confirm()` 里的 `decision_row` 为 `None` ⇒ `human_row` 也为 `None` ⇒
> **第 5 段 `HumanAdjudication.v1` 根本不写** ⇒ 链从第 5 段就断了。**

| # | 硬约束 | 为什么（源码依据） |
|---|---|---|
| **①** | **不能复用旧 episode，必须新建** | `_ensure_canonical_mandate()`（`:1082`）要求 **`authority_row.sequence > human_row.sequence`** 才补第 6 段。旧 episode `episode_d3f0b2f6…` 的 `Mandate.Granted.v1` 在 **seq 15** —— **任何将来发生的裁决都在 seq 21 之后** ⇒ `15 <= 21` ⇒ **早退 ⇒ 第 6 段永远补不上** ⇒ **那个 episode 永久不合格** |
| **②** | **不能只走 3 步，必须 `setup → ingest → confirm → draft → feedback` 五步** | 第 2 步产出第 4 段；第 3 步的 `confirm()` 靠它才写第 5 段；第 6 段靠 `manager.grant()` 在**裁决之后**才发的那张授权（`confirm()` 的 `:676`） |
| **③** | **走完还要核对规范链读数，不能只看「裁决段从 0 变 1」** | 合格的口径是**规范链 12 段齐备且顺序/因果/绑定全部正确**；`adjudication` 段只回答「是不是人做的」，**不回答「链齐不齐」** |

⇒ **验收读数**：`scripts/goal_vision_probe.py` 的 `canonical_chain` 段应从
`CANONICAL_CHAIN_EMPTY` 变成 **`HAS_QUALIFYING_EPISODE`**，
且该 episode 的 **12 段逐段计数全部非 0**。
（⚠ 探针的 `canonical_chain` 段**目前只按「12 段是否齐备」判**，
**顺序与因果的细校验在 omostation 源码里**，探针只读 SQLite 验不了 ⇒
**「顺序对不对」要靠 `verify_chain()` 或直接读台账 `causation_id` 核对。**）

#### ⑥ 探针与门禁

- 探针新增 `derive_canonical_chain()`（**从源码推导 12 段，一个事件名都不硬编码**）
  ＋ `audit_canonical_chain()`（四态：`UNRESOLVABLE` / `CANONICAL_CHAIN_EMPTY` /
  `NO_QUALIFYING_EPISODE` / `HAS_QUALIFYING_EPISODE`；**legacy 计数单列**；逐段 gap）；
- ⚠ **读不到 ≠ 空**：台账读不到 ⇒ `UNRESOLVABLE`（**不许**报成 `CANONICAL_CHAIN_EMPTY`）；
  判据源码读不到 ⇒ 同样 `UNRESOLVABLE`（**不许**回退默认腿名 —— 这正是 §5.24 同款错误）；
- **只报告、不加退出码**（遵守 §4.9「不再加门禁」）；
- 合同测试 **105 → 116 项**；变异 **39 → 57 个，57/57 全被抓住**
  （本波新增 **18 个**变异点，其中 **M01 就是本轮真实犯过的那个错** ——
  「判据读不到就回退默认腿名」）；
- ⚠ **诚实标注**：本段**只验「12 段齐备」**，**不验顺序与因果**（探针只读 SQLite）；
  顺序/因果的权威判据在 `_canonical_chain_observation()`，**要跑 omo 环境才验得了**。

> **教训（第三十例 ＋ 规则第二十一版）**：
> **同一个台账，可以有两个都对的口径 ——「决策 3 条」（legacy）和「决策 0 条」（规范链）。**
> 差别不在数，在**「这件事算不算数」的定义**。
> ⇒ 而**定义在源码里，且源码自己写了「旧形态不能算数」** ——
> **我们此前一直用着自己那套没跟源码对过账的口径报数。**
>
> ⇒ **推广规则的第二十一版**：
> **判据先于事实被审查 —— 「这个事件谁写」这种问题，
> 要用「列出常量名的所有出现位置，再逐处看上下文」的办法查，
> 不要用单一形态的 grep。**
> **一个只认一种写法的判据，给出的是假 0 —— 而假 0 比没有读数更危险。**

### 5.26 §4.7 的第一个读数：「一套日历 + 三个读数 + 一个入口」—— **三个读数里只有一个是活的，而日历是一张 markdown 表**（2026-10-23）

§4.9 之前，**§4.7 是九个角度里唯一没有自有探针的一个** ——
它引用的两个探针（`curation_candidates_probe` / `agent_cell_probe`）
都是从 §4.6 和 §4.2 **借来的**。
⇒ 这一轮给规划层补上自己的只读探针 `scripts/planning_probe.py`，
把 §4.7 声明的**四样东西**逐条对账：
**日历层 ＋ 三个读数 ＋ 入口层**。

#### ① 日历层：「Plan 日历」不是日历，是蓝图里一张 markdown 表

| 声明（§4.7） | 实测 | 判定 |
|---|---|---|
| 日历层 = **Plan 日历**（唯一时间轴） | 它的实体是 `~/Workspace/docs/plans/2026-08-25-y1-value-loop-phase.md` 里的一张表（表头 `\| Plan 季度 \| 日历 \| 唯一验收问题 \| Ledger 在 2026-08 的状态 \|`）⇒ **`MARKDOWN_TABLE_IN_BLUEPRINT`** | ⚠ **不是任何可执行的日程源** |
| —— | 蓝图自己把战略时间标成 **`DESYNCED`** | ⚠ **声明者自己说失同步** |
| **A1**：台账窗口按 Plan 日历重同步 | 判定 **`NOT_RESYNCED`** | ❌ **没做** |

**A1 没做的证据（今天 2026-10-23）**：

| Plan 季度 | 日历窗口 | 今天是否已到 | 台账窗口完成度 |
|---|---|---|---|
| Y1Q1 | 2026-08→10 | ✅ **今天就在这里** | **23/23 = 100%** |
| Y1Q2 | 2026-11→2027-01 | ❌ 还没到 | **38/38 = 100%** |
| Y1Q3 | 2027-02→04 | ❌ 还没到 | **170/170 = 100%** |
| Y1Q4 | 2027-05→07 | ❌ 还没到 | **147/147 = 100%** |

⇒ **台账把日历还没到的三个季度（355 条 bet）记成了 done。**
蓝图 §2.2 的标题就是「**时间作弊：Ledger 季度 ≠ Plan 季度**」，
§1 的长周期第一原则是「**执行跟日历走，不跟台账的 done 标签走**」
⇒ **这正是它要治的病，而 A1「接受」了以日历为准，却没让台账动。**

⚠ **另外 6 个台账窗口（Y2Q1/Y2Q2/Y2Q3/Y2Q4/Y3H1/Y3H2）在日历表里根本没有对应行**
⇒ 台账有 **10** 个窗口，日历只定义了 **5** 个季度行（Y1Q1–Q4 ＋ Y2 ＋ 愿景证伪）。

#### ② 读数层：**「不同义、不混用」是对的，但「都是读数」是错的**

判定 **`ONE_LIVE_TWO_STATIC`** —— 三个读数**只有一个是活的**：

| §4.7 声明的读数 | 真实来源 | 成色 | 活的吗 |
|---|---|---|---|
| ① 台账 = **工程产出量** | `docs/plans/3y-bet-ledger.yaml`（**SSOT**，由 `bet-ledger.py:4` 声明） | **活的 yaml**（544 条 / done 534） | ✅ **活** |
| ② 目标覆盖 = **能力达成度** | `agent-brief.json` → `objective_coverage`，其 `source` 写着 **`repo://docs/plans/3y-bet-ledger.yaml + panorama gates`** | **① 的一份快照**（同一个文件，另一个时刻） | ❌ **停更 31 天**（快照口径 **441/438**） |
| ③ 七域完成度 = **基建成熟度** | 本仓 `docs/ROADMAP.md` | **手写 markdown 里的字面百分比**（80% / 70% / ~70% / 85% / 10% / 25% / 40%），**无生成器** | ❌ **手写** |

⇒ **两处矛盾（探针自动报出）**：
① 快照口径 **438/441** vs 实时台账 **534/544**；
② **「目标覆盖」的声明来源就是台账的 SSOT** ⇒ 它**不是独立读数**，
是同一份数据的另一个时刻。

> **所以「三个读数，不同义、不混用」这句话：一半对、一半错。**
> **「不同义」成立**（它们确实量不同的东西）；
> **「都是读数」不成立** —— 一个是快照、一个是手写，
> **把快照和手写混进「读数」这个词里，就等于把它们当成会自己往前走的数。**

#### ③ 而且日历表自带「唯一验收问题」列 —— **三个读数没有一个在回答它**

日历表第三列不是装饰，它就是**日历真正在管的东西**：

| Plan 季度 | 唯一验收问题 | 有没有一个读数在答它 |
|---|---|---|
| Y1Q1 | 过去一周真实工作信号 > 0 | ❌ 没有（§5.21：真实裁决 **0 条**） |
| Y1Q2 | 这个月接受了几条建议、改了什么 | ❌ 没有（修订率 **0/8**，基线不存在） |
| Y1Q3 | 知识层归并；MOS 唯一读写 | ❌ 没有（§5.20：默认 env 下召回实测 **0 次**） |
| Y1Q4 | 六项冗余清零 + 保护量 | ❌ 没有（通道数 38 launchd + 812 bin） |
| 愿景证伪 | 连续 12 周每周 ≥ 3 条采纳 | ❌ 没有（连续达标 **0/12 周**） |

⇒ **§4.7 把「日历」和「读数」当成两个正交的东西，但日历表自带验收问题 ——
验收问题就是读数。而三个「读数」量的是别的（工程量 / 快照 / 手写百分比）。**
⇒ **规划层真正缺的不是「再收一个数」，是「让读数回答日历问的那个问题」。**

#### ④ 入口层：停更一个月的**根因是两层**（不是「忘了跑」）

§4.7 原来只写了「Panorama Agent Brief 已停更一个月（`generated_at: 2026-09-21`）」。
这一轮把根因查到底，判定 **`SCHEDULED_BUT_WRONG_ARTIFACT`**：

**第一层 —— 唯一在跑的那条链，写的是别的文件。**
crontab 里**有**一条 `*/5 * * * *` 的 panorama 调度，它**确实 import 了产出方**
`~/Workspace/bin/panorama/panorama-collect.py`（经由
`~/.local/share/zhixing-dashboard/panorama_cache.py`）——
**但它自己写的是 `panorama_cache.json`，不是目标产物 `agent-brief.json`。**
⇒ **就算它不崩，产出的也不是「人看的唯一一页」。**

**第二层 —— 而且它每 5 分钟崩一次。**
cron 的**裸 `python3` 解析到 `/usr/bin/python3` = Python 3.9.6**
（cron 的 PATH 只有 `/usr/bin:/bin`，而 `panorama-collect.py:31` 要
`from datetime import UTC` ⇒ **需要 Python 3.11+**）：

```
ImportError: cannot import name 'UTC' from 'datetime'
  (/Applications/Xcode.app/.../Python3.framework/Versions/3.9/lib/python3.9/datetime.py)
```

⇒ `/tmp/panorama_cron.log` 已经 **1,064,550 字节**，从 2026-09-15 起**每 5 分钟一条**。

⚠ **这条 cron 不是个案**：整个 crontab 里
**15 条用裸 `python3`（⇒ 全是 3.9.6）· 6 条用绝对路径 homebrew（3.15.0）· 1 条用 `/usr/bin/python3`**。

> **⚠ 这里我差点又犯一次「判据比事实窄」的错**（第三十一例）：
> 我先想用「cron 日志的 mtime」判哪些 cron 死了 ——
> **两种情况都会给出假结论**：
> ① **脚本静默成功且无输出时，`>>` 重定向不会更新 mtime**（打开 O_APPEND 但不写）；
> ② **`&&` 链尾重定向时，前面失败就根本不会创建那个日志文件**
> （`scene-history.log` 与 `capability-registry-sync.log` 就是这样「不存在」的）。
> ⇒ **「日志不存在」与「日志很旧」都不等于 cron 没跑。**
> ⇒ **探针因此判的是「有没有调度在产出目标产物」＋「解释器版本够不够」**，
> 日志只作**旁证**。

#### ⑤ 顺带发现：台账的**机读出口是坏的**

`bin/plan/bet-ledger.py` 的 `list --json` 走
`print(json.dumps(rows, ensure_ascii=False, indent=2))` —— **没有 `default=`**；
而台账里 **364 条** bet 的 `done_at` 是 YAML 的 `date`/`datetime` 对象
（332 `date` ＋ 32 `datetime`；145 条是加了引号的字符串，35 条为空）
⇒ **全量与 `--status done` 两个最常用的口径必崩**
（实测 `TypeError: Object of type date is not JSON serializable`）；
`--status pending` / `--status in_progress` 侥幸不崩（它们的 `done_at` 为空）。

⚠ 而 `status` 子命令**没有 `--json`** ⇒ **台账没有一个可用的机读出口**
⇒ **任何想程序化引用「工程产出量」的工具都只能去解析 yaml 或读文本。**

#### ⑥ 探针与门禁

- 新增 `scripts/planning_probe.py`（**只读**：不写文件、不改配置、**不执行被检查的脚本**，只跑 `python -V`）：
  - `--mode calendar` / `--mode readings` / `--mode entry` / `--mode all`；
  - **所有外部路径可注入**（`--workspace` / `--blueprint` / `--roadmap` / `--tool` /
    `--producer` / `--crontab-file` / `--launchd-dir` / `--cron-path`）⇒ **CI 可 hermetic 跑**；
  - **无 PyYAML 依赖**（台账用极简行解析器 —— 沿用 `memory_layer_probe` 的纪律：
    依赖只装在 user site-packages 的库，闸门在 CI 上永远不可能阻断）；
  - 判据全部**从源码推导**（台账 SSOT 路径取自 `LEDGER_RELATIVE_PATH`；
    产物路径取自 `OUT_DIR` / `AGENT_BRIEF_JSON`；日历表**先定位表头再读行**）。
- 合同测试 **57 项**；变异 **24 个，24/24 全被抓住**
  （其中 **M01/M18/M21/M23/M24 就是这一波真实犯过的错**：
  「读不到判据就回退默认」「解释器按交互 shell 解析」「`cd` 基准目录不生效」
  「实际写出的产物取整条链」「链里没有 producer 也算有调度」）；
- ⚠ **只报告、不加退出码**（遵守 §4.9「不再加门禁」）。

> **教训（第三十一例 ＋ 规则第二十二版）**：
> **「进程还在跑」不等于「它在做有用的事」，「日志不见了」也不等于「它没跑」。**
> ⇒ **推广规则的第二十二版**：**判「一个调度活着没有」，要判两件事 ——
> ① 它**产出的是不是你要的那个产物**（不是「它 import 了谁」）；
> ② 它用的**解释器版本够不够**（不是「它跑没跑」）。**
>
> **而这一条与第二十一版是同一族**：
> **第二十一版是「判据比事实窄」⇒ 报出假的 0**；
> **第二十二版是「判据问错了对象」⇒ 报出假的活。**
> **两个都是「先量判据，再量事实」。**

### 5.27 §4.9 的第一个读数：环 II 闭合标志「bin 与调度入口数下降」—— **三个分项没有一个能复现，而「通道数」数的是条目不是活通道**（2026-10-23）

蓝图 §6 环 II 的闭合标志原文只有一句：

> 「**bin 与调度入口数下降，而不是 scorecard 上升。**」

而六项冗余里就有一项叫「**N 套调度入口**」⇒ 这句话是 §4.9 整个角度的**唯一判据**。
这一轮给它配了只读探针 `scripts/channel_probe.py`，问两个问题：
**① 这个数今天数得出来吗？② 数出来的「通道」，是活的吗？**

#### ① 口径不可复现 ⇒ **这个闭合标志无法被客观验证**

§7 声明：`38 launchd + 812 bin + 9 调度器 + 2 网关 + 3 magpie + 4 记忆 MCP`（标「上轮实测」）。
今天的实测（每个分项按**多种口径**都数一遍）：

| 分项 | 声明 | 实测（各种口径） | 可复现？ |
|---|---|---|---|
| **launchd** | 38 | 用户级 `~/Library/LaunchAgents` **38** ✅ · `/Library/LaunchAgents` **2** · `/Library/LaunchDaemons` **12** | ✅ **可复现**（但**系统级 14 个没被计入**） |
| **bin** | **812** | 全部文件 **2003** · py/sh **924** · py **857** · sh **67** · 带可执行位 **610**（其中 py/sh **569**） | ❌ **没有任何口径是 812** |
| **调度器** | **9** | crontab 条目 **35** · launchd 带调度 **25** · 两者合计 **60** · launchd 全部 **52** | ❌ **没有任何口径是 9** |

⇒ 判定 **`NOT_REPRODUCIBLE`**：**「通道数下降」这个判据，在今天的机器上算不出来。**
⇒ 而蓝图环 II 的闭合标志是「**数**下降」—— **数不出来，就既不会被判定达成，
也不会被判定未达成 ⇒ 它悬着。**

#### ② 「通道数」数的是**条目**，不是**活着的通道**

60 条排程条目（35 crontab ＋ 25 个带调度的 launchd）逐条静态判定
（**不执行它们** —— 只看脚本在不在、解释器解析到哪个、版本够不够）：

| 判定 | 条数 |
|---|---|
| 静态可达 | **54** |
| **静态不可达** | **6** |
| ├ `INTERPRETER_TOO_OLD` | **6** |
| 不是 python 作业（make/uv 等） | 33 |
| 自带解释器（`uv run`） | 1 |

**那 6 条为什么死**：cron 的**裸 `python3` 解析到 `/usr/bin/python3` = Python 3.9.6**
（cron 的 PATH 只有 `/usr/bin:/bin`），而脚本要 **Python 3.11**：

| 脚本 | 频率 | 实证 |
|---|---|---|
| `bin/ssot/scene-signal-poller.py` | **工作日 9–18 点每 15 分钟** | `ImportError: cannot import name 'UTC'` |
| `bin/ops/cli.py` | 每天 06:20 | 同上 |
| `bin/gac/debt-review-scheduler.py` | 每天 07:13 | 同上 |
| `bin/ssot/scene-v3-registry.py` | 每天 06:15 | 同上 |
| `bin/ssot/calibration-engine.py` | 每周一 06:00 | 同上 |
| `projects/ecos/src/ecos/ssot/tools/mof-kems-bridge.py` | 每天 04:30 | 同上 |

⇒ **它们在 crontab 里「存在」，在「通道数」里算一个，但一次都没成功过。**

#### ③ 而**病源在排程入口的编译器里**（不是「有人忘了改」）

| 观察 | 证据 |
|---|---|
| **launchd 侧是干净的** | 11 个指向 `.py` 的 LaunchAgent **全部用绝对路径**（3.11–3.15）⇒ **0 硬失败** ⇒ **不是 launchd 的问题，是 cron 的问题** |
| **6 条硬失败全在「生成块」里** | crontab 头部写着 `# Generated by scheduler-compile.py — DO NOT EDIT MANUALLY` |
| **生成器自己写死了老解释器** | `bin/scheduler-compile.py:66`：`"ProgramArguments": ["/usr/bin/python3", j["command"]]` ⇒ **用它新生成的 launchd 作业，会立刻继承 3.9.6 这个病** |
| **生成器产物与已安装的已漂移** | `crontab.new`（生成器产物）里还有 **42 处 `python3`**；而**已安装**的 launchd plist 全是绝对路径 ⇒ **有人手改过，生成器没同步** |
| **「登记↔安装一致性」校验没抓到它** | `scheduler-compile.py --check` 存在，但**没有任何调度在跑它** |

⇒ **换句话说：只把 crontab 改成绝对路径是不够的** ——
**下次谁跑一次 `--generate`，这些绝对路径就会被重新写回 `/usr/bin/python3`。**

#### ④ 判据可被口径操纵 ⇒ **环 II 可以被「选口径」满足**

同一个「调度入口数」：
- 按**条目数**算 = **60**
- 按**静态可达条目数**算 = **54**
- 按**声明的「调度器」**算 = **9**

⇒ 而 §7 的判据**没写用哪个口径** ⇒ **环 II 可以在通道一条没少的情况下被判达成。**
⇒ 这正是蓝图 §6 环 III 警告的形态：**治理分数代替价值**。

⚠ **但「保护量」条款给出了正确的出路**：蓝图要求「**bin 数下降**」的同时
要求「**不靠删除历史充数**」⇒ **真正可做的不是删 bin，是合并入口**
（六项冗余里那一项本来就是「**N 套调度入口**」）。

#### ⑤ 探针与门禁

- 新增 `scripts/channel_probe.py`（**只读**：不写文件、不改配置、**不执行被检查的脚本**——
  唯一会碰被检查文件的是 `compile()`，它**只编译不执行**，**不触发模块级代码**）：
  - `--mode inventory` / `--mode reachability` / `--mode criterion` / `--mode all`；
  - **所有外部路径可注入**（`--workspace` / `--plan` / `--bin-root` / `--launchd-dir` /
    `--crontab-file`）⇒ **CI 可 hermetic 跑**；
  - **无 PyYAML 依赖**；
  - 静态判据用 **AST**（不用正则），能分清「**被 `try/except ImportError` 兜住**」。
- 合同测试 **38 项**；变异 **16 个，16/16 全被抓住**
  （**M01/M02/M05/M06 就是这一波真实犯过的错**：
  「声明值抓错行」「把已兜底误判成硬失败」「拿系统 python 判自带解释器的作业」
  「认不出无扩展名的脚本」）；
- ⚠ **只报告、不加退出码**（遵守 §4.9「不再加门禁」）。

> **教训（第三十二例 ＋ 推广规则第二十三版）**：
> 我第一版静态判据是「文件里出现 `from datetime import UTC` ⇒ 需要 3.11」
> ⇒ 报出 **8 条**硬失败。**实际有 3 条带 `try/except ImportError` 兜底**
> （脚本注释里明写着「cron 下 python3 可能是 3.9」）
> ⇒ **判据把「已经修好的」重新算成了「坏的」。**
>
> ⇒ **推广规则的第二十三版**：**静态判据要问「这个新特性有没有被兜住」——
> 只看「有没有用到」，会把「兼容写法」误判成「硬失败」。**
>
> ⚠ **而这个错的方向是「多报」不是「少报」** —— 听起来安全，
> **但它会让人去修已经修好的东西**，所以同样是错的。

> **教训（第三十三例 ＋ 推广规则第二十四版）**：
> 探针抓声明值时按「**含『通道数』的行**」找 ⇒ **抓到了第一处**（§5.26 的验收问题表里
> 也写着「通道数 38 launchd + 812 bin」）⇒ **漏掉了「9 调度器」这个分项**。
> ⇒ **推广规则的第二十四版**：**判据要锚定「声明处」而不是「提到它的地方」——
> 「第一处匹配」在多份文档里永远是最危险的锚点。**

> **教训（第三十四例）**：**判据之间的短路会把一整类失败漏掉。**
> 探针里 `datetime.UTC` 判据提前 `return` 了 ⇒ **语法层检查（`match` 语句这类
> 「3.10+ 才有的语法」）根本没机会跑** ⇒ **一整类失败被漏掉，而测试是绿的。**
> ⇒ **各条判据必须「都跑一遍」，不能互为前置条件。**
> （这个 bug 是被**变异测试**逼出来的：M09「compile 失败不判」一开始漏网。）
>
> ⇒ **推广规则的第二十五版**：**各条判据必须「都跑一遍」，不能互为前置条件 ——
> 短路会漏掉一整类失败，而测试是绿的。**

### 5.28 §4.5 的第二个读数：派工端**存在**，但**全工作区零个 `lb-task` 客户端**、**身份只配了 2/5** —— 而 §4.5 写的是「派工由 OMO Broker 发起」（2026-10-23）

§5.14 给 §4.5 配了第一个读数（`bot_dispatch_probe.py`），它问的是
「**bot 有没有接过工**」。这一波再往**上游**问一层：**派工端本身是什么、它还在不在**。

#### 为什么必须再往上游问一层

§4.5 的原文是：

> **收口动作**：**不新建 dispatcher**（`AGENTS.md` 明令）。**派工由 OMO Broker 发起，
> 经 `lb-task/0.1` 下发。**

这句话有**两个断言**：① 派工**由 OMO Broker 发起**；② 经 `lb-task/0.1` **下发**。
§5.14 的读数**一条都没碰** —— 它只证明了「bot 侧收不到工单」，
而「工单是谁发的、发的协议是什么」**至今没有任何读数**。
**一个「收不到」可以由十种原因造成，而收口动作取决于原因是哪一种。**

#### ① 派工端**存在** —— 是个 shell 脚本，不是 dispatcher

**实测**：`scripts/daily_jobs.sh`（work-agent 仓，**已入 `origin/main`**，commit `7c25b54`）
**就是现役派工端**，跑在 MBP 的 launchd `com.localbrain.daily-jobs.plist` 上。

| 环节 | 实测事实 |
|---|---|
| 提交 | `curl -s --max-time 180 -X POST "$1/jobs" -H "Content-Type: application/json" -H "X-Token: $2" -d "$4"` |
| 负载 | `{"cmd": "python3", "args": [...], "timeout": 120, "data_class": "public"}` |
| 目标 | **写死常量**：`W101="http://192.168.77.11:8080"` / `W102="http://192.168.77.12:8080"`（**两台 PVE VM，不含 bot**） |
| 凭据 | `cut -d= -f2 "$BASE/.secrets/worker-token-101"` / `worker-token-102` |
| 判定 | v0 同步执行，**只有 `status=="succeeded"` 才算通过**；其余（failed/rejected/outcome_unknown/curl-fail/parse-err）**全部计入失败** |
| 落地 | 结果写 `~/Results/localbrain/$DATE/<name>.json`；摘要进 `/tmp/localbrain-daily.log` |
| 失败 | `FAILED_TASKS=$FAIL` ⇒ **exit 1**（失败**不再静默**） |

⇒ **§4.5「缺的只是派工端」这句话，在今天已经不准确**：派工端**早就在跑**了。
它缺的只是**目标**（只指向两台 VM）与**bot 的身份**。

#### ② 但**全工作区没有一个 `lb-task` 客户端**

探针扫 `~/Workspace` 下 `projects/ packages/ bin/ scripts/` 的
`.py/.sh/.js/.ts`（跳过 venv/node_modules/site-packages 等）：

| 读数 | 值 |
|---|---|
| 扫过的代码文件 | **9,999** |
| **讲 `lb-task` 的** | **0** |
| 讲 `compute_mesh` 的 dispatcher | **2 处**（`projects/aetherforge/packages/mesh/src/compute_mesh/worker/dispatcher.py` ＋ agora 副本）**且无 daemon 在跑** |

⇒ **§4.5 的「派工由 OMO Broker 发起，经 `lb-task/0.1` 下发」与现役实现不符**：
现役派工端**不是** OMO Broker，是 `daily_jobs.sh`；
它**用的是** `lb-task/0.1`（端点与 payload 都对），但**它没有任何 Python/JS 客户端实现**
—— 因为它本来就不需要：它就是 `curl`。

⇒ ⚠ **这里有个必须说清的边界**：§4.5 说「不新建 dispatcher」，而**照 §4.5 原文改
（让 Broker 去发）恰好会撞这条边界** ⇒ **正确的收口不是「让 Broker 接管派工」，
是「给 `daily_jobs.sh` 补目标与身份」** —— 派工端**已经存在**，
它是一个**配置问题**，不是**架构问题**。

#### ③ 身份：派工端要的都配齐了，但**舰队 5 台、worker token 只有 2 个 ⇒ 缺口 3**

| 读数 | 值 | 说明 |
|---|---|---|
| `.secrets/` 里的 worker token | **2**（`worker-token-101` / `worker-token-102`） | ⚠ **只数文件名与存在性，绝不读内容** |
| 派工端要的 | **2** | **从 `daily_jobs.sh` 源码推导**（不写死） |
| 判定 | **`PAIRED`** | 派工端要的 2 个都在 ⇒ **不是缺 token 导致的失败** |
| **舰队规模** | **5** | `scripts/ops_engine/config/ops_config.json` 的 `bots_fleet` |
| **缺口** | **3** | 舰队 5 台，worker token 只有 2 个 |

⚠ **但这 2 个 token 是 VM101/VM102 的，不是 bot 的** ⇒
**bot 一台的 token 都没有**。**「身份配齐」与「bot 有身份」是两回事。**

#### ④ 协议文档漂移：bot 的 `/metrics` 比文档多一个字段

实测 bot-01 的 `/metrics` 返回：

```json
{"worker_id": "bot-01", "metrics": {"total": 0, "succeeded": 0, "failed": 0, "rejected": 0, "by_cmd": {}}}
```

而 `docs/TASK-PROTOCOL.md` 写的是 `{total, succeeded, failed, rejected, by_cmd}` ——
**顶层多了一个 `worker_id`**。⚠ 这是**协议文档落后于实现**（不是实现坏了）：
探针按「文档里没有的字段也算读数」处理（`metrics` 子对象取 `total`，
顶层 `worker_id` 另取）。

⚠ 另外：`rejected: 0` 是个**有用的信号** —— 它说明 bot **从未被 POST 过**
（被拒会进 `rejected`）⇒ 佐证 §5.14 的「派工目标里一个 bot 都没有」。

#### ⑤ `data_class` 边界：bot 池实际**只能接 public**

`docs/TASK-PROTOCOL.md` 的协议层拒收表：

| `data_class` | 协议层行为 |
|---|---|
| `public` | 放行 |
| `internal` | 放行 —— **仅限单位实验网内的可信调用方** |
| `unit-restricted` | **协议层拒收**（worker 拒绝执行，防止单位资料进入个人执行域） |
| `home-private` | v0 同上拒收 |

现役 `daily_jobs.sh` 的 payload **一律 `data_class: "public"`**。

⇒ ⚠ **§4.5 写的「知识策展链的重活放 bot 池」只在「资料是 public」时成立**：
一旦重活要吃单位域或家庭域资料，**协议层直接拒收** —— 这**不是配错了，是设计如此**
（它守的是第 2 条不变量「单位域事实不自动进家庭域管道」）。

#### ⑥ 接 bot 进派工目标清单的**真实前置有 5 个**（不是 1 个）

§5.14 说「bot 池从未接入派工目标」，看起来只要把目标改成 bot 就行。**实测不是**：

| # | 前置 | 为什么是硬前置 |
|---|---|---|
| **1** | **造 5 个 bot token** ＋ 与 bot 上 `/opt/lb-worker/app.py` **配对** | `.secrets/` 现在只有 2 个 worker token，且是 VM 的；配对要 **SSH 进 bot** —— 而**通道断**（`Permission denied (publickey,password)`，#22） |
| **2** | **bot-05 登录通道** ＋ **bot-02/03/04 物理散热** | bot-05 worker `:8080` **端口拒连**（`REFUSED` ＝ 主机在、端口无服务）；bot-02/03/04 **空载仍 73–75 °C** ⇒ **派工前必须先做物理处置**（需你批准） |
| **3** | **`data_class` 边界** | 协议层**拒收** `unit-restricted` / `home-private` ⇒ bot 池实际只能接 `public`（及合规 `internal`） |
| **4** | **目标/token 是写死常量** | 加 bot 是**改代码**（`W101=`/`W102=` ＋ `T101=`/`T102=`），**不是改配置** ⇒ 每次加机器都要动 `daily_jobs.sh` |
| **5** | **派工端必须落在 MBP** | mini 到 `192.168.77.0/24` **全失败**（结构性约束，不是故障） |

⇒ **§5.14 的 W1 验收线「至少 1 条 `lb-task/0.1` 作业从 MBP 派到 bot 并回执」，
它的真实成本是上面这 5 件事，不是「加一个目标」。**

#### ⑦ 探针与门禁

- **扩展** `scripts/bot_dispatch_probe.py`（**不是新建** —— §5.14 已建；
  本波是**第二层**，两段都是「只报告」）：
  - `find_protocol_client(workspace, protocol='lb-task')` —— 扫**代码**找协议客户端
    （**排除 `.md`** ⇒ **协议文档存在 ≠ 客户端实现存在**）；
    ⚠ **判据从源码推导**：协议名是参数、目录清单是固定的四类代码目录、
    **一个文件名都不写死**；
    ⚠ **「没扫到」必须报 `UNKNOWN`（不可判），不能报 `NO_CLIENT`**
    —— 否则 CI 上（没有 `~/Workspace`）会报出**假 0**。
  - `audit_token_coverage(root, fleet_size, secrets_rel='.secrets')` ——
    **只数文件名与存在性，绝不读 token 内容**；只算 `worker-token-*`
    （`pve-token` 是别的凭据，混进来会把缺口算错）；
    「要哪些 token」**从 `daily_jobs.sh` 源码推导**；
    ⚠ **三态**：`PAIRED` / `MISSING` / `UNKNOWN`（`UNKNOWN` 覆盖
    「`.secrets/` 读不到」**与**「派工端脚本读不到」）＋
    `NO_TOKEN_REQUIRED`（脚本里一个 token 都不提 ⇒ **形态已变**，不是「都齐」）。
- 合同测试 **71 → 94 项**；变异 **22 → 41 个，41/41 全被抓住**
  （新增 19 个变异点；**其中 M25 第一版漏网** —— 两个分支 verdict 相同、
  只有 `detail` 文案有别 ⇒ 补了「必须说清**为什么**不可判」的消息断言才抓住）。
- ⚠ **只报告、不加退出码**（遵守 §4.9「不再加门禁」）。

> **教训（第三十五例 ＋ 推广规则第二十六版）**：
> 探针第一版报的是「**派工器代码：找到了**」（`dispatcher.py` 确实在）。
> 但那个 `dispatcher.py` 讲的是 **compute_mesh provider**，**且无 daemon 在跑** ——
> 而 bot 池讲的是 **`lb-task/0.1`**。
> ⇒ **「找到了派工器代码」被当成了「派工端可用」** —— **两者根本不是同一个协议。**
>
> ⇒ **推广规则的第二十六版**：**「找到了 X 的代码」不等于「X 能用」——
> 两者得是同一个协议、同一个角色、同一条链。**
> ⚠ 这与推广规则第十九版（「两端对象集合取交集」）是**同一族**：
> **先问「是不是同一个东西」，再问「通不通」。**

> **教训（第三十六例 ＋ 推广规则第二十七版）**：
> 判据「扫了 N 个代码文件，零个讲 `lb-task`」在**真机**上是对的，
> 但**搬到 CI 上就是假 0** —— CI runner 没有 `~/Workspace`，
> 扫到 **0 个文件**，而「0 个文件里有 0 个命中」与「没扫到」**长得一模一样**。
> ⇒ **必须把「一个都没扫到」拆成两种**：
> ① 扫过了，确实没有（**真 0**）② **根本没扫到东西**（**不可判**）。
> ⚠ 这与推广规则第十六版（「写『不可判』之前先问判据存在吗」）同族，
> 但方向相反：**这次是「判据跑不动」**。
>
> ⇒ **推广规则的第二十七版**：**「一个都没找到」有两种完全不同的含义 ——
> 「找了，没有」与「没找」必须分开报；把后者报成前者，就是一个**假 0**。**
> （⚠ 同一个坑在 §5.28 的身份段又出现了一次：`.secrets/` 读不到时，
> 如果直接判 `PAIRED`，就是**假绿** —— 「读不到」被算成了「配齐了」。）

### 5.29 §0.1「一页底片」落后三波 —— 而它是**唯一会被人整页读**的那一页（2026-10-23）

前面八波（§5.21–§5.28）都在给**九个角度**加读数。每一波都留了痕（§5.x 小节），
但**没有人回头看那一页** —— 也就是 §0.1「一页底片」。

**那一页是什么**：§0.1 是这份方案**唯一会被人整页读**的内容 ——
九个角度各一句读数 ＋ 收敛成三件事 ＋ 三件事对应哪个 bet。
你自己读方案时，**读的就是它**。

#### ① 实测：它落后了三波，而且**没有发出任何信号**

| 腐化形态 | 实测 |
|---|---|
| **探针数声明过期** | **8 处**：§0.1 ×3（写「十个」「10 个」「九个」）· §7 ×2（「九个只读探针」「十个探针全量」）· §10 ×2 —— **实物是 12 个** |
| **§7 那两处腐得更早** | §7 写「**九个**只读探针」——**那是在还有 10 个探针的时候写的** ⇒ §0.1 至少落后 **2 波**、§7 落后 **3 波** |
| **重算成本过期** | 写「≈ 23 秒/轮」；**12 个探针实测 24.2 秒**（fleet 形态 ≈ 27 秒） |
| **每行追不到自己的出处** | **6 行**（§4.1 / §4.4 / §4.5 / §4.7 / §4.8 / §4.9）—— **一句话读数没有指向它的来源** |
| ⚠ **三处判定已被后续波次推翻** | ① §4.5 判定「**算力买了，派工端缺位**」—— §5.28 查清**派工端早就在跑**，缺的是**目标与身份** ② §4.7 整行停在「选取规则」—— §5.26 查出**规划层本身是坏的**（日历是 markdown 表 / 三个读数只有一个活的 / 入口页跑错了文件） ③ §4.9 判定「**治理侧已闭合**」—— §5.27 查出**环 II 的闭合标志口径不可复现 ⇒ 环 II 悬着** |

⇒ **最严重的一条不是数字过期，是判定过期**：
「治理侧已闭合」这句话**是错的**，而它出现在**你最会看的那一页**上。

#### ② 刷新了什么

- **抬头**：12 个探针、§5.1–§5.29 留痕、**全量重算 ≈ 24.2 秒**（12 个探针实测）、
  fleet 形态 ≈ 27 秒；并**明写「这一页会腐，且腐得最慢」**＋ 现在有机器检查它。
- **九行读数**：每行**补上自己的 §5.x 出处**，并把三波的新读数并进去
  （§4.5 并入 §5.28 的五个前置；§4.7 并入 §5.26 的规划层实测；
  §4.8 并入 §5.25 的**规范链 12 段**（⇒ §5.18 那个「决策 3 条」按规范链是 **0 条**）；
  §4.9 并入 §5.27 的 **`NOT_REPRODUCIBLE`**）。
- **「三件事」**：第 ② 条从「**没有派工端**」订正为「**接线缺**」；
  第 ③ 条从「读数链路在腐」扩成「**读数与判据都在腐**」（并入 §4.7 规划层 ＋ §4.9 通道数）。
- **三件事表**：② 改成「现役派工端**已在跑** ⇒ 只需**补目标与身份**」；
  ③ 加上「**规划层的日历/入口修成活的**」与「**『通道数』口径定死**」。
- **§7 / §10**：探针数声明与重算成本按实测订正。

#### ③ 机制：让「总览页」也变成**可机检**的东西

`plan_coverage_probe`（方案自审探针）新增 **「§0.1 一页底片」段**，三条判据：

| 判据 | 抓什么 | 为什么会腐 |
|---|---|---|
| **① 探针数声明 == 实物** | §0.1 / §7 / §10 里写「N 个探针」的地方，N 必须等于仓里 `scripts/*_probe.py` 的实际个数 | 每加一个探针，那几处数字就少一个 |
| **② 九角度齐备** | 底片里少任何一行都要报 | 改表时手滑删一行 |
| **③ 每行追得到**属于它自己**的 §5.x** | §4.5 的行引用 §5.27（那是 §4.9 的读数）⇒ **角度串味** | 一句话读数没有出处 ⇒ 后人无从核对 |

⚠ **两条设计决定，都是「别把好检查做成噪音」**：

1. **§5.x 是过程记录，**不算漂移**。
   只扫「当前口径区」＝ §0.1 / §7 / §10。
   ⚠ 否则 §5.9 当年写「10 个探针」就会被当成错 —— **历史会被追着改**，
   而那恰恰是**最不该发生的事**（§5.x 的价值就在于它记的是当时的事实）。
2. **归属锚定**标题**，不是正文里的提及** —— 推广规则第二十四版：
   「第一处匹配」在多份文档里永远是最危险的锚点。
   §5.x 的标题里写明了它服务哪个 §4.y；正文里提到的别的角度**不算归属**。

- 合同测试 **24 → 41 项**；变异 **12 → 27 个，27/27 全被抓住**
  （新增 15 个变异点，**每一个都对应本波真实犯过的错**：
  中文数字「十二」被当成 22 · 归属不看标题 · 串味判定放宽 ·
  **把 §5.x 扫进「当前口径区」** · 底片漂移不进门禁）。
- ⚠ **这是扩展方案自审探针，不是给系统加门禁** ——
  §4.9「不再加门禁」约束的是**被治理的那些系统**（落点/裁决/记忆/通道数），
  而这里治理的是**方案文档自己**（§5.13 已开过这个先例）。

> **教训（第三十七例 ＋ 推广规则第二十八版）**：
> **总览页与明细页会以完全不同的速度腐。**
> §5.21–§5.28 八波，每一波都留了痕；**§0.1 停在第 10 波**。
> 明细页**每波都被打开**（写完就查），总览页**没人回头看** ⇒
> 它落后了三波，**而全程没有发出任何信号** ——
> 因为**没有任何机制会去核对它**。
> ⇒ **推广规则的第二十八版**：
> **凡是人「整页读」的那一页，就必须有一条机器检查让它追得到明细** ——
> 否则它腐烂的速度由「多久有人想起来看一眼」决定，而那通常是**很久**。

### W0 · 止血（1 周 · 除 W0-7 外零风险零批准 · 单仓内可闭环）

> 目标：**让文档不再说谎、让门禁重新有效、让通道数开始下降、让这台机器不再濒临换页**。除 W0-7 外全部 Agent 可自主完成。

| # | 动作 | 归属 | 完成判据 |
|---|---|---|---|
| **W0-1** | 修 `work-agent/AGENTS.md` 的**幽灵运行契约**：4 个 `com.localbrain.*`、`/tmp/localbrain-*.log`、`um870` 别名、`~/Results/localbrain/` 整段标注为「历史环境（MBP 原址），本机未安装」，并新增「本机实际运行态」小节（9 个 `com.local.*` 归属表 + 5 条 cron + 38 个 launchd 的真实清单）；**同时修 `.secrets/bot-passwords.txt` 的格式声明**（实为「名称 空格 密码」，`AGENTS.md` 声明「名称=值」）。**v2.1 实际执行时改为更耐腐的形式**：不再在正文写快照，而是落一份 `## 运行契约登记` 表（路径 → 主机归属 → 本机是否存在），正文每个路径 token 都必须登记，并由 `tests/test_agents_md_contracts.py` 校验 | work-agent | 任何人照 AGENTS.md 操作不再指向不存在的路径；格式声明与实物一致；**新增路径没进契约表 → CI 失败** |
| **W0-2** | **资产注册表对账 + 引用方向修正**（**v2.1 订正后执行**，见 §5.1）：① `y7000p` 补实测规格（GPU / 显存 8188 MiB）与 `reachability=SSH_VERIFIED`；② `nas` 补实测规格（小米 NAS `minasc74188`、服务 80/443/5000/445、**无 SSH**）与 `reachability=HTTP_VERIFIED`，`authority_path` 从循环引用改为 `reports/HOME-INVENTORY-20261020.md`；③ `intel-mini-01..05` 的 `role` 明确「逐机身份未确认、与单位实验网 bot 池是否同一批未确认」，`authority_path` 改指 `scripts/ops_engine/config/ops_config.json`；④ `ROADMAP.md` 的 **NAS 与 Bot 池**两行改为**引用注册表**、不再重复登记规格 | work-agent | `python3 scripts/fleet_observe.py` 输出 `REGISTRY_OK: 23 assets`；`assets.json` 与 `ROADMAP.md` 对同一资产零矛盾；无循环引用 |
| **W0-3** | **恢复 local-ops 门禁有效性**（**v2.2 订正后执行**，见 §5.2）：① `KNOWN_RED` **保持为空** —— 7 个 `new_red` 里 6 个是环境缺口（缺 `pytest` / 缺 `cryptography`）、1 个是过期快照读数，先补环境而不是登记白名单；② 门禁解释器（cron 写死的 `/opt/homebrew/bin/python3`）装 `pytest` 9.1.1 + `cryptography` 50.0.2（用户 site-packages，不动系统区）；③ **修门禁内核的假绿漏洞** —— 三条执行路径（unittest / pytest 风格 / 脚本式），**收集到 0 个用例一律判红**，`run_module` 上报**实际**执行器，快照 `styles` 记事实；④ README 记「门禁前置依赖」与装法 | local-ops | `known_red == 0` 且 `new_red == 0`；26 模块全绿且**每个模块真被执行过**（不是「收集 0 个用例也算绿」）；合同测试 7 → 18 项，变异 7/7 全被抓住 |
| **W0-4** | **消解 local-ops 调度双轨**（**v2.2 订正后执行**）：在 `local-ops/README.md` 增「运行态事实表」。**实测比原文多两层** —— 原文只说「launchd 12 个 vs crontab 5 条 双列」，实际是**三层错位**：① 本仓 `launchd/` 声明 12 个 plist，本机**只装上 1 个**（11 个未安装）—— 真正在跑的 `magpie-webdav` 来自 `launchd/mini/`，而 `install.sh` 只软链**顶层** 12 个、**不含 `launchd/mini/`**；② 另有 **8 个**已加载的 local 相关 LaunchAgent **本仓完全没有声明**（来自 dotfiles 仓等外部来源）；③ 每天在跑的 5 条 local-ops 调度**全在 crontab**，由 omostation 的 `~/Workspace/bin/scheduler-compile.py` 生成，**不由本仓生成**。另记三处「声明与执行不符」：install.sh 的软链范围与实际在跑那份不重合；crontab 头部声明「整份由 `scheduler-compile.py` 生成」、尾部却有**手写 Clash 段落**（会不会被下次生成覆盖 —— 未验证）；`magpie-quota-patrol` 那条 cron 指向 `bin/magpie-quota-patrol.py`，而该文件在本机**未跟踪未入库** —— **crontab 声明了一个仓里没有的脚本**，换机 clone 即失败。**刻意不写快照**（同 W0-1 的 AGENTS.md 修法：快照必腐），改为附三条自查命令供当场刷新 | local-ops | 任何人能一眼看出「哪条调度真的在跑、谁生成的」，且**不必信本文** —— 三条自查命令可复现，输出已逐行核对：11 个未装、8 个仓内无声明、5 条 crontab 调度 |
| **W0-5** | **Panorama 读数修复**：刷新 `runtime/dashboard/agent-brief.json`（停更一个月）并解决它与实时 `bet-ledger` 的 441/438 vs 544/534 矛盾；把「日历真实进度」列为独立读数（承 A1） | omostation（**需与另一条会话协调，只读复核先行**） | Agent Brief 新鲜度 < 24h；两处读数口径一致且互相注明 |
| **W0-6** | **记忆台账跨机标注 + 知识摄入边界只读探针**（v2 新增）：① `docs/MEMORY-INVENTORY.md` 增加「采样主机 / 采样时间」抬头，把 MBP 的数字**显式标注为「非本机」**，本机数字单列；② 在 work-agent 增加一个**纯只读**探针脚本，列出 `KOS_L4_ROOT` / `L4_DOCUMENTS_ROOT` 覆盖了哪些 `@域`、其中哪些是单位域（`@工作文档`）与家庭域（`@家庭生活`），并输出「当前会被个人检索层摄入的单位域体量」 | work-agent | 台账不再跨机失真；探针输出可复现，**不写任何记忆面**（守不变量 ③） |
| **W0-7** | **mini 内存止血 + omlx 僵尸态清理**（v2 新增 · **需你点头**）：① 卸载与 MBP 重复的 2 个 splash 模型（释放约 20 GB）；② 退役 mini 的 18 个残留 `run/*.pid` 与其死端口集；③ 把判活逻辑从「读 pid 文件」改为「探端口」 | 本机运行时（**运行时变更，需你当次批准**） | mini 空闲内存 > 2 GiB 且 swap 使用归零；路由表声明的端点可连率 > 0 |
| **W0-8** | **每日闭环回绿**（**v2.2 订正后执行**，见 §5.3）：**真实根因不是任务坏了 —— 是 VM101 的出向被 PVE 防火墙全封**（`/etc/pve/firewall/101.fw` 为 `policy_in: DROP` ＋ `policy_out: DROP`，`[RULES]` 无任何 OUT 规则，`docs/PROJECT_SUMMARY.md` §2 已标注 `[已验证]`）。这与 `tasks/USER-ACTIONS.md` **#14 是同一件事**，且你已于 2026-10-21 明确指示**暂缓**（等随身 WiFi 到货后与出口切换一并处理），并明确接受代价「每日闭环持续 3/3 失败、巡检持续 exit 1」。**故 W0-8 不是「零批准可自主推进」项** —— 修出网要改 PVE 防火墙（危险动作，需你逐项批准），且已被你暂缓。本轮只做**不需要授权的那一半**：① 修 `weather.py` 的**超时预算缺陷** —— 回退链最坏 `25+2+25+2+40 = 94s`，而 payload timeout 只有 `60s`，**即便出网恢复也会被 worker 在 60s 杀掉**，且对外表现是 `status=failed / stderr=timeout`，与「真的失败」无法区分；② 把三层超时预算（任务内 → worker payload → curl `--max-time`）变成**显式声明 ＋ 机器校验**（`tests/test_daily_jobs_budget.py`，6 项，变异 5/5 抓住，已接 CI）；③ 订正本项的归属（原写 local-ops，实为 work-agent）与授权等级 | **work-agent**（不是 local-ops） | ① 端到端自洽且被合同测试锁住：`payload timeout 120 ≥ weather 声明 100 ≥ 源码超时总和 69`，`curl --max-time 180 > 120`；② **fx / weather 回绿仍待 WISP 切换 ＋ 定稿 `101.fw`**（需你当次批准 ＋ 明天硬件到货）；③ 在此之前，`FAILED_TASKS=2` 是**已知且已接受**的状态，不是待修的缺陷 |

> **W0 之外我明确不做**：不改任何节点配置、不动 PVE 防火墙、不重跑 install.sh（会改 `~/.local/bin` 入口，**需你批准**）、不充值/不切换外部账户（**需你批准**）、不动 omostation 的 43 条 dirty、**不处置 14 TB 盘的 NTFS（会毁数据）**、**不擅自做 bot 物理散热处置**。

### W1 · 闭环（2–4 周 · 第一条真实业务 · 关键路径）

> 目标：**产出一份带署名的真实产出 + 一次真实裁决 + 一条可机读回执**。

**主环 = 知识策展 / 周回顾**（A3）。端到端（v2 依据实测修订）：

```
① 感知端（**二次订正，见 §5.7；数字由
   `scripts/curation_candidates_probe.py` 实测得出，不再是形容词**）：
   近 **14 天**内 ＋ 类型 ∈ {`docx`,`pdf`,`md`} ＋ **data_class ∈ {`public`,`internal`}**
   → 按 mtime 倒序取前 **N = 15** 条
   ⚠ **「本周新增」实测 = 0 条**（本周的变更全落在单位域）—— 用它主环第一周就空转
   ⚠ **单位域（`work-*`）一律排除** —— 实测 14 天 505 条、7 天 18 条；
     不排除的话第一周**只会吃到单位资料**
   ⚠⚠ **【§5.7 二次订正】必须加「来源层过滤」** —— 只按上面三条选，实测 14 天
     **108 条候选里自指 100%、文档燃料 0**（`_knowledge` 82 ＋ `_control` 17 ＋
     交付物 4 ＋ 机器输出 4 ＋ `_entities` 1）→ **主环会自转**。
     权威分层模型见 `~/Documents/@公共/_control/DOMAIN-META-MODEL.md` §3：
       · 文档燃料 `{inbox, material}` → 实测 14 天 **0** 条（纳入集资料入口是空的）
       · 记录燃料 `{working}`（`@驾驶舱/CARDS/`）→ 实测 60 天 **461** 条
   ⚠ **第一周先窄**：只用 `shared`/`personal`/`creative`/`opc`/`cockpit`
     （14 天共 **16** 条）走通「策展→蒸馏→裁决→回流」，再放开 `vault`
     （它占 30 天候选的 94%）
   → 落 inbox（cockpit），带来源路径与 mtime
② 蒸馏（**订正：不是「空的」，是「跑过但没调度、且产物不回流」** —— 详见 §5.6）
   人工归档：策展选中的原始件 → 域/_knowledge/<NN-主题>/    ← 唯一需要人动手的一步
     kems-intake.py（补 frontmatter: title/date/status/owner)
     → kems-real-distill.py / kems-fusion.py
     → ~/.kems-pilot/domains/<域>/instances.yaml ＋ evidence/*.json
   ⚠ **产物从不自动回流到 _knowledge/** —— 回流要显式定义（谁写、写到哪、如何裁决）
   ⚠ **链无调度** —— crontab 35 条里 0 条跑它；跑过但停在 2026-10-09（快照 asof）
   ⚠ 每一步都必须带来源路径 + 指纹，否则后面无法裁决
③ 脊柱（单一 dispatcher）
   inbox → OMO Broker 受理 → 立项(bet) → 占位(claim) → 派工
④ 执行（把闲置算力第一次用上 —— 协议已就绪，只差接线）
   派工端 → MBP（唯一可达 192.168.77.0/24 的机器）
     → lb-task/0.1 → VM101/102 → bot 池（5 台 load 0.00 的机器第一次有活干）
   重活（解析/批处理/只读抽样）→ bot 池
   推理（策展/摘要/判重）→ Studio oMLX / Y7000P（经 aetherforge 唯一入口）
   编排与状态 → mini 的 Broker
⑤ 校验（oracle）
   独立 verifier：产出必须带「源文件路径 + 抽取依据 + 指纹」，可回溯到 ~/Documents 的具体行/段
⑥ 采纳（人因，A4）
   你每周一次：打开 inbox → 裁决（采纳/改/弃）→ 签字 → 写入 decision_outcome
⑦ 回流（闭环标志）
   下一周的策展据上周裁决改进；记录修订率基线
   → 30 条合格记录后，bet 的 value 轴从 NOT_PROVEN 移动，lifecycle 有望 shadow → assisted
```

**W1 的验收线**（五条读数，全部可机读；**「现在」列已按 §5.4 订正**）：

> **前置（v2.2 新增，W1 不可判定则整表不可判定）**：任何要当验收基线的读数，
> 必须带 `generated_at` 且在有效期内 —— 过期读数一律不得当现状；
> **「读不到」一律不得当成 0**。
> 机器校验：`scripts/agent_cell_probe.py --fail-on-stale`（过期 → 退出码 2）、
> `--fail-on-unreadable`（读不到 → 退出码 3）。

| 读数 | 方案 v2 记的「现在」 | 2026-10-22 实测 | W1 结束 |
|---|---|---|---|
| `persistent_roles.total` | 0 | **读不到** —— `available:false` / `verdict:UNAVAILABLE`，读数产物已过期 746 小时 | **≥ 1** |
| `agent_cells.active` | 0 | **读不到** —— 同上；但**写方侧已见 2 个 cell_id**（`cell-001` / `cell-002`，2026-10-18），机制是活的 | **≥ 1** |
| `semantic_lifecycle.verdict` / `latest_run_id` | `EMPTY` / `null` | 同一份**过期**产物里的值；机制已实测可在临时目录产出 receipt | **非 EMPTY / 非 null** |
| 合格真实使用记录数 | 0 | **未核实** | **≥ 1**（30 是 assisted 的门槛，不是 W1 的门槛） |
| **bot 池有真实工单与回执**（v2 新增） | `/opt/lb-worker/` 只有 `app.py`，**零工单记录** | **当前无法观测** —— `lb-task` worker 只有 `POST /jobs`（**无读端点**），且 MBP 无 bot 登录凭据（root 密码认证被 `PermitRootLogin prohibit-password` 禁用、公钥未注入）。另：**bot-05 的 worker `:8080` 未监听**（机器本身 ICMP/SSH 全通），派工到它会失败 | 至少 1 条 `lb-task/0.1` 作业从 MBP 派到 bot 并回执 |

> **W1 的第一步因此改了**：不是「让 0 变成 ≥1」，而是**先把读数链路接通**
> （真实状态目录跑一次 canary → 让采集器能刷新 → 读数变真）。在此之前，
> 上表第 1–3 行**不可判定**。详见 §5.4。

### W2 · 放大（1–3 月 · 算力与记忆的规模化）

> 目标：**把一条闭环扩成常态**，并让 30 样本门槛达成。

| 方向 | 动作 | 判据 |
|---|---|---|
| 算力 | 能力表单一化；同模型双份择一；嵌入层 4 套 → 1 套；**冷备与异地**（Lex 与源同机不算冷备，模型库/备份/NAS 目前零异地副本）；LB Studio(:1234) 无鉴权暴露按已登记项收紧 | 算力表单一；每次推理有可回溯的节点与模型；异地副本覆盖模型库或备份之一 |
| 记忆 | **MOS 生产后端真开**（`MOS_LIVE_KOS=1`/`MOS_LIVE_GBRAIN=1`）；**四个 MCP 接到统一召回**（复用 `routing.py`，不新建网关）；**加工率从 0.2% 走到「每周 N 篇」**；`data_class` 下沉到 envelope 与索引项；funes 出境闸补 `data_class`；`memory_bridge` 硬编码心智改真实读取；记忆 SSOT 从两仓收一处 | 默认 recall 返回真实数据且 `data_mode` 可辨；记忆写入路径单一；单位域条目被拒答有日志 |
| 记忆质量 | 把 15 条 fixture 扩成真实查询集，加**召回率**与**引用出处校验**（`knowledge-ref` 已有 ADR-0315 契约可挂）；`memory.recall.yaml` 10 维从 `null` 填成实数 | 有可复现的召回率基线与出处校验 |
| 集群 | bot 池从「协议就绪」升级为「有工单流与完成回执」；按能力标签调度（探测/采集/预处理/冷备 —— ROADMAP 早有此设想，无派发方而已） | bot 池有真实工单流与完成回执 |
| 价值 | 积累 30 样本，建立修订率基线 | value 轴首次出现 `PROVEN` |
| 治理 | 按环 II 继续压通道数 | 调度入口数与 bin 数**下降**，scorecard 无关 |

---

## 6. 只开 5 个 bet（蓝图的防复发条款）

> 「只开能对上日历验收问题的项，总数仍宜 ≤ 5。」以下 5 个直接对应 A1–A4 与 §5。

| # | bet 草案 | 对应验收问题 | owner | 门槛 |
|---|---|---|---|---|
| **B1** | 口径归一：日历 / 台账 / 目标覆盖三读数分离并在 Agent Brief 显式并列 | A1 + S2 | 大脑侧 | 只读复核即可起草；**需你授权后由 omostation 流程开 bet** |
| **B2** | 通道收敛：把 38 个 LaunchAgent + 5 条 cron + 9 个调度脚本 **+ aetherforge 双实例 + magpie 三实例 + 四个记忆 MCP** 映射到「后端/投影/仪表」三类，产出冻结清单 | A2 + S1 + S6 | 大脑侧 | 只需盘点与清单，**不动运行时** |
| **B3** | 默认可执行性门：为「声明可用」的能力加一条判据 —— 默认 env 下有新鲜真实调用记录（ADR-0464 盲区一的产品化），先在**模型侧（端点可连率）与记忆侧（recall live 率）各 1 个能力**上试点 | S3 + S4 + S10 | 大脑侧 | 判据须可机读、可回放。**2026-10-23 进展**：**两侧试点都跑出可机读数字了** —— 模型侧：端点层 **6/6 = 100%**、**落点层 19/33 = 57.6%**、库存层 **28/33 = 84.9%**（**判据必须写清「判的是哪一层」**，§5.19）；记忆侧：**默认 env 下被证明的真实召回 = 0 次**（**实测 0**，不是未知；§5.20）。⚠ **两侧口径都是「以「被证明过」为准」，per-call 比例当前给不出来** |
| **B4** | 第 0 号 agent cell：知识策展/周回顾，跑出第一份署名产出与第一份回执 | A3 + S1 | 大脑侧 | **2026-10-23 订正**：原写「依赖 B1/**B2** 的读数先能信」—— 但 B2 是**清单**不是**前置**（通道数是环 II 的**结果**，不是环 I 的**前提**）⇒ 门槛改为「**依赖 B1**（口径归一 ＋ 读数能信）＋ **#18/#19/#20** 三件事点头」 |
| **B5** | 舰队侧接线：把 bot 池与两台 VM 接入 `lb-task/0.1` 派工端（**不新建 dispatcher**）。**v2 更新：协议与 data_class 守卫已在被端部署完毕，本 bet 只是接线 + 派工端落在 MBP** | A2 + S5 | work-agent 侧 | 协议已就绪；需在 W1 的第④步打通。**2026-10-23 补**：实测 4 台在听但**工单总数真的是 0**、派工目标里 **0 个 bot** ⇒ 本 bet 的**完成判据从「派工端能收」改为「bot 池至少 1 台真的领到并回执 1 单」**；⚠ **物理处置先行**（bot-02/03/04 空载 73–75 °C） |

**2026-10-23 的排序订正（依据 §0.1 九角度底片）**：**B2（通道收敛）排最后**。
理由：它是**盘点与冻结清单**，产出是一张表，**不解锁任何读数**；
而 B1/B3/B4/B5 每推进一项，都能让某个角度从「读不到」变成「读得到」。
⇒ **开 bet 顺序：B1 → B4 → B5 → B3 → B2**（总数仍 ≤ 5，遵守蓝图 §10 防复发条款）。
⚠ **这四件事里只有一件需要你点头**（#18/#19/#20/#21/#22/#23/#24 的具体内容），
**开 bet 本身另需你当次授权**。

**明确不派生**：61 个候选任务不新建 bet（只映射）；429 条决策不新增；`materials/` 五份资料不导成正式任务；云端 VPS 清单不单开（并入 W0-2 的资产登记）；**记忆层的加工/接线不单开 bet**（并入 B3/B4，避免治理资产膨胀）。

---

## 7. 度量：怎么确认这次和以往不同（反「环 III 治理自指」）

蓝图 §6 的环 III 警告：**治理状态 → 治理规则 → 治理分数 → 更多治理资产 → 当作价值**。所以度量必须**只盯外部事实**，不盯我们自己的分数。

> **2026-10-23 刷新**：「现在」列已按**12 个只读探针同一批实测**刷新（§0.1 底片，**2026-10-23 二次刷新**）；
> 未在本轮复测的项标「上轮实测」。**这一列此前有 6 格写着「未测 / 未知 / 0」——
> 那不是「还没找测量方法」，而是「方法已存在、读数没人取」**（推广规则第十四版）。

| 指标 | 方向 | 现在（2026-10-23 实测） | 来源 | 说明 |
|---|---|---|---|---|
| **通道数** | ↓ | ⚠ **口径不可复现（`NOT_REPRODUCIBLE`）** —— 声明的 `38 launchd + 812 bin + 9 调度器` 里 **launchd 可复现（38）**，但 **bin 在任何口径下都对不上**（全部文件 **2003** · py/sh **924** · py **857** · 带可执行位 **610**）· **调度器也对不上**（crontab **35** · launchd 带调度 **25** · 合计 **60**）；且 **60 条排程条目里 6 条静态不可达**（cron 裸 python3 = **3.9.6** < 需要 **3.11** ⇒ **一次都没成功过**） | `channel_probe`（**§5.27**） | 环 II 的闭合标志；⚠ **判据不可机检 ⇒ 环 II 悬着**；⚠ **「通道数」数的是条目不是活通道** —— 可被「选口径」满足（第二十四版） |
| **默认可执行率** | ↑ | **模型侧端点层 6/6 = 100%**（路由表 6 个后端端点全部 READ）；**落点层 19/33 = 57.6%**（声明的落点里其模型真在**它自己声明的端点**上的比例；**9 条装了没加载 ＋ 1 条名字近似 ＋ 4 条压根没有**）· **库存层 28/33 = 84.9%**（算上 JIT 能救回来的）· **记忆侧 = 0%**（默认 env 下被证明的真实召回执行 **0 次**；观测文件不存在 ⇒ **实测 0，不是「unmeasured」**） | `model_gateway_probe`（§5.15 ＋ §5.19）＋ `memory_layer_probe --mode recall`（§5.20） | 声明可用的能力里，默认 env 下真跑过的比例 —— **必须分层报，否则端点层 100% 会掩盖落点层 57.6%**；**两侧口径都注明是「以「被证明过」为准」**，**per-call 比例当前给不出来** |
| **真在跑的 agent cell** | ↑ | **0（真 0，不是未知）** —— 写方 `cell_states.json` **存在且为空对象**（≠ 文件不存在）；⚠ 采集器读到的那个 1 与那 2 条 role **全是冒烟产物**（`agent-cell-smoke-*`、receipt `value_claim: NOT_PROVEN`）⇒ **`agent_cells.active ≥ 1` 与 `persistent_roles.total ≥ 1` 都不成立**；写方 `memory-network/` 是**单元测试写进生产状态目录的**；**生产上没有活的写方路径** | `agent_cell_probe --mode liveness`（§5.4 ＋ **§5.22**） | 「M1 职责即产品」；⚠ **读数过期**（采集器 fail-closed）＋ **看着有东西、实际是 0**（第十八版）—— 判据要数**写方**并**剔冒烟** |
| **周回顾裁决可达率**（v2.5 新增） | ↑ | **0%** —— 周回顾首批 **10 张卡**（md 视图）· 裁决写方（`omo_cards update`）库里 **2 张**（同标题的自动层违规卡）· **交集 = 0** ⇒ 写方对不在库里的卡是 `REJECT_UNKNOWN`（`Card not found` ⇒ 返回 1）⇒ **裁决这一步现在必然失败** | `card_records_probe` 的 `adjudication_fuel` 段（**§5.23**） | ⚠ **这不是「还没裁决」，是「裁决通道本身断了」** —— 裁决链、回执、署名全都齐了也跑不起来（第十九版：**两端对象集合取交集，交集为 0 ⇒ 链是断的**） |
| **署名产出数 / 真实裁决数** | ↑ | **8 / 0** —— 8 条全是 `journey-auto-complete` 自动 actor，且集中在 **6 秒**内批量写入；`revision_diff` **全空**。⚠ **台账里那 2 条 `Outcome.Human.v1` 也不是人做的**（1 条 Decision 标着「**测试**」、两条间隔都 **< 1.6 毫秒**、其中一条填着**编的**复核时长、另一条来自**自动桥**硬编码 `accept`）⇒ **真实裁决通过判据 0 条** | `goal_vision_probe`（§5.17 ＋ §5.21） | 产出必须带来源与指纹 —— **有署名产出，没有一次人裁决**；⚠ **事件类型名写着 `Human` 也会骗人**（第十七版） |
| **合格价值样本** | ↑ | **0（权威口径）** —— 合格个人 episode **0 / 门槛 30**（Decision 3 · **Evidence 0** · Outcome 2 ⇒ 三环凑不齐）；*宽松口径*（只数裁决事件）= 2 条、其中 1 条净收益为正 | `goal_vision_probe`（§5.18） | 目标 30，**不得回填**；⚠ **两个口径量的不是同一个东西**（第十五版） |
| **规范链齐备 episode 数**（v2.6 新增） | ↑ | **0 / 3** —— **规范链 12 段一段都没有**（判定 `CANONICAL_CHAIN_EMPTY`）；台账 20 行里只有 **legacy 形态**（`Episode.Decision.v1`×3 · `Mandate.Granted.v1`×1 · `Outcome.Human.v1`×2）＋ 治理事件 14 行；⇒ **§5.18 那个「决策 3 条」按规范链算是 0 条** | `goal_vision_probe` 的 `canonical_chain` 段（**§5.25**） | ⚠ **「合格」有两个都对的口径**（legacy 3 条 vs 规范链 0 条）—— 差别不在数，在**「这件事算不算数」的定义**，而**定义在源码里**（`omo_adjudication.py:73`：「legacy projection cannot qualify」）；**判据从源码推导，一个事件名都不硬编码**；⚠ 探针只验「齐备」，**顺序/因果的细校验要跑 omo 环境** |
| **修订率** | 先有基线，后 ↓ | **0 / 8 = 0%**，且**分母侧全是自动 actor** ⇒ **基线尚不存在** | `goal_vision_probe` | 环 I 的闭合标志 |
| **知识加工率** | ↑ | `@学习进化` 0.20%（223,152 → 438）、`@个人` 0.05%；**机器侧已产 12 域 / 133 实例 / 88 份 evidence，但管道停在 `asof 2026-10-09` 且无调度** | `kems_pipeline_probe`（§5.6） | 衡量「资料 → 知识」闸门是否真的开着 |
| **统一召回入口数** | ↓ | 4（kos / gbrain / cockpit / funes）**—— 但「入口在」≠「入口背后有东西」** | 上轮实测 | 收到 1；funes 与 Workspace 零集成。⚠ **2026-10-23 订正（§5.24）**：4 个入口的命令路径**都在**，但**它们背后的索引彼此不一致**：kos MCP 读的那份在 **MBP 上 29,682 篇**、在 **mini 上连目录都没有**；包默认那份**MBP 13,588 篇 / mini 0 篇**；**L4 专用那份 `~/Documents/.kos-index.db` 两台都不存在** ⇒ **L4 的 8 个索引源（`@驾驶舱`/`@工作文档`/…）没进任何索引**。且 `schedule: manual` ⇒ **0 条调度**；`bridge.status: provisioned` ⇒ **Agora 尚未实现双索引聚合** ⇒ **「哪份是权威」没定过，先别收成 1 个** |
| **记忆链两端交集**（v2.5 新增） | ↑ | **mini 0 篇 / MBP 29,682 篇** —— 摄入根覆盖 **5.3 GiB**（台账 70 条 / 本机存在 38 条）；⚠ **同一路径两台两个世界**，且**两处索引并存互不一致**（29,682 vs 13,588 篇，差 8 天）⇒ **「哪份是权威」没定过**；**L4 专用索引两台都不存在** ⇒ L4 知识没进任何索引；**无调度**（`schedule: manual`）· **无聚合**（`provisioned`）· **实体↔文档交叉表三处全 0** · 召回执行 **0 次**（§5.20） | `memory_layer_probe --mode fuel`（**§5.24**，读数带 `measured_from`） | ⚠ **不是「召回不好用」，是「没有一份索引是权威的」** —— 第二十版：**先确认这一层的数据从哪张表来，那张表在真机上被写了吗**（`kos_entity_docs` 恒为 0，用它当判据会把「有索引」误报成「没索引」） |
| **规划层：日历 / 三个读数 / 入口**（v2.7 新增） | — | **日历 = 蓝图里一张 markdown 表**（蓝图自标 `DESYNCED`）· 今天在 **Y1Q1** · A1 重同步 **NOT_RESYNCED**（台账把日历还没到的 **Y1Q2/Y1Q3/Y1Q4 = 355 条**记成 done）· **三个读数只有一个是活的**（`ONE_LIVE_TWO_STATIC`：活 1 / 静态 2）· 台账 **544/534** vs 快照 **441/438**（矛盾）· **台账机读出口 `list --json` 必崩**（364 条 `done_at` 是 date）· 入口页停更 **31 天**，根因两层：**写的是别的文件** ＋ **cron 解释器 3.9.6 < 需要 3.11** | `planning_probe`（**§5.26**） | ⚠ **日历表自带「唯一验收问题」列，而三个读数没有一个在回答它** —— 规划层缺的不是「再收一个数」，是「让读数回答日历问的那个问题」；⚠ **日历还没到的窗口被记成 done**（蓝图 §2.2「时间作弊」）；⚠ **日志 mtime / 日志在不在都不是「cron 死没死」的判据**（第二十二版） |
| **单位域条目进个人索引数** | ↓ | **20.5 GB / 19,679 文件**（`@工作文档` 及其嵌套子域，去重后） | `memory_layer_probe`（§5.1） | 目标 0（对应第 6 条不变量） || **bot 池工单数 / 回执率** | ↑ | **0（实测真的是 0**，4 台在听）＋ 派工目标里 **0 个 bot** ＋ 接线 `POOL_LEVEL_ONLY` | `bot_dispatch_probe`（§5.14） | 协议已部署，看的是有没有真活 || **派工链：协议客户端 / 身份覆盖**（v2.8 新增） | — | **协议客户端 = 0**（扫 9,999 个代码文件，**零个**讲 `lb-task`）＋ **`dispatcher.py` 讲的是 compute_mesh，不是同一个协议** ｜ **身份 = `PAIRED`**（派工端要的 2 个 worker token 都在）**但舰队 5 台 ⇒ 缺口 3**（且那 2 个是 VM 的、**bot 一个都没有**） ｜ 派工端**存在**（`daily_jobs.sh`，MBP launchd）**但目标是写死常量 ⇒ bot 0 个** ｜ `data_class` 协议层拒收 `unit-restricted`/`home-private` | `bot_dispatch_probe`（**§5.28**） | ⚠ **§4.5「缺的只是派工端」已订正** —— 派工端早就在跑，缺的是**目标与 bot 的身份**；⚠ **接 bot 有 5 个真实前置**（token 配对 / bot-05 登录 ＋ 散热 / `data_class` 边界 / 目标写死 / 派工端必须在 MBP）；⚠ **「找到了派工器代码」≠「派工端可用」**（第二十六版） |
| **每日闭环红任务数** | ↓ | 2（fx / weather failed） | 上轮实测 | 日常闭环当前是红的（根因＝PVE 防火墙，#14） |
| **重算成本** | ↓ | **12 个探针全量 ≈ 24.2 秒/轮**（memory_layer 10.4 ＋ curation_candidates 8.4 ＋ goal_vision 1.9 ＋ bot_dispatch 1.1 ＋ card_records 1.1 ＋ channel 0.7 ＋ 其余 < 0.3）；**加 fleet 形态**（SSH 到 MBP 实测）**≈ 27 秒** | 本轮计时 | 每个读数每周重算需多少分钟/多少 token —— **不是「未知」了** |
| **总览页与明细的同步度**（v2.9 新增） | — | **0 处落后** —— §0.1 九角度齐备 · **每行追得到自己的 §5.x** · 探针数 **12** 对得上 （**本波之前：8 处探针数声明过期 ＋ 6 行追不到出处 ＋ 3 处判定已被推翻**） | `plan_coverage_probe` 的「§0.1 一页底片」段（**§5.29**） | ⚠ **总览页与明细页会以不同速度腐** —— 明细每波留痕、总览没人回头看 ⇒ 落后三波而**全程无信号**；⚠ **§5.x 是过程记录，不算漂移**（否则历史会被追着改） |
| **闲置算力** | ↓ | bot **20 核 / 80 GiB，load 0.00–0.16，工单 0** ＋ VM 20 GiB ＋ 云 8 台近零负载（`gcp` 仍 `CONNECT_TIMEOUT`） | `bot_dispatch_probe` ＋ `compute_capability_probe` | 有工单流才算在用 |
| **决策通道数** | ↓ | 38 + 5 + 9 + 4 CLI agent + 2 网关 + 3 magpie | 上轮实测 | A2 的收敛清单 |
| **北极星声明一致性**（v2.4 新增） | — | **6 处声明处一致，0 漂移**（`2027-12-31` / `12 周` / `3 条`） | `goal_vision_probe`（§5.17） | **愿景本身没问题**；问题全在读数链路 |
| **价值轴达成率**（v2.4 新增） | ↑ | **7.4%**（`NOT_PROVEN` 363 / `ACCEPTED` 29，共 392 个有 value 轴的 bet）；工程轴 **383 VERIFIED**、运行轴 **383 PROVEN** | `goal_vision_probe` | **只有价值轴红** —— 工程完成 ≠ 价值达成 |
| **闭合标志仪表可用数**（v2.4 新增） | ↑ | **候选 4 个 → 能读真实 schema 的 1 个**（`north_star_meter_v2.py`）；设计文档点名的 `weekly-value-report.py` **schema 对不上** | `goal_vision_probe`（§5.18） | **名字是声明，不是事实**；信号事件**从无写入方** |

> **负向指标（同样要看）**：新写的文档数、新增的 ADR 数、新增的台账数、新增的 bet 数 —— 这四项本方案的目标是**零**。如果它们在长，说明环 III 在赢。
> **v2 追加一条负向指标**：**新增的「治理表格」数**。本方案新增了 W0-6 的探针输出，但它**只能打印、不得落成新的台账文件**。

---

## 8. 不做什么（明确的负向清单）

| 不做 | 理由 |
|---|---|
| 不新建 dispatcher / 生产任务库 / 模型网关 | `work-agent/AGENTS.md` 工程边界明令；A2 已定为「OMO Broker 唯一入口」 |
| **不新建统一记忆网关** | `MOS` 的 `routing.py` 已有 8 intent→backend 映射、RRF(k=60, limit=20)、2500 ms 预算；缺的是**接线与 data_class**，不是新组件 |
| **不全量加工 22 万 docx** | 加工链要先窄后宽；全量蒸馏既无算力也无裁决能力承接 |
| **不把单位域资料喂进个人检索层**（除非你否掉第 6 条不变量） | S9：`KOS_L4_ROOT` 默认 `~/Documents` + `L4_DOCUMENTS_ROOT` 覆盖 16 GB 单位资料 |
| 不合并 `assets.json` 与 `ops_config.json` | `DOC-LAYERS.md` §4.4 已裁（登记 ≠ 采集授权） |
| 不把 `ports.json` 并入 omostation `port-registry.yaml` | `DOC-LAYERS.md` §4.3 已裁且正确 |
| 不把 `home-agent` 并入 work-agent / local-ops | 家庭域授权独立于单位实验网 |
| 不把只读报告器与 Keychain 写路径合并 | 会让只读工具继承写能力 |
| 不新增决策文档 / ADR / bet（>5） | 蓝图 §10 防复发条款 |
| 不改 `~/Workspace` 的 43 条 dirty、不动 omo 的 22 处 Phase 12 WIP | 另一条会话在途；**先抢救不先动** |
| 不动 PVE 防火墙 / MBP NAT / WISP 切换 | 随身 WiFi 明天处理；且属红线 |
| **不处置 14 TB 盘的 NTFS（`sda2` 12.7 T）** | 会毁数据；且第二张盘未到货，处置方案需你决策 |
| **不擅自做 bot 物理散热处置**（空载 73–75 °C） | 物理动作，需你批准 |
| 不充值、不改外部账户路由 | 需你批准 |
| 不重跑 `local-ops/install.sh`（会改 `~/.local/bin` 入口） | 需你批准 |
| 不动 `~/dotfiles` 的 2818 条未提交改动 | 第五仓，不在本次范围 |
| **不在本轮改 mini/MBP 的模型驻留与网关进程**（除 W0-7 得你点头） | 运行时变更，需当次授权 |

---

## 9. 需要你现在就做的四件事

> **2026-10-23 刷新**（依据 §0.1 的九角度底片；§5.19 / §5.22 / §5.23 / §5.24 各再补一条）。
> 逐条细节见 `tasks/USER-ACTIONS.md`（**#14 / #18 / #19 / #20 / #21 / #22 / #23 / #24 / #25 / #26 / #27 / #28 / #29 / #30 / #31 / 9b**）。

1. **点头「只做这三件」**（§0.1）—— 这是**最高杠杆**的一次点头，因为它决定 W1 的内容与形态：
   - **① 接通一次真实裁决链**（回灌卡片 SSOT → 补两侧调度 → 一周一次真实裁决 → 回执）
     → **B4** ＋ **#18 / #19 / #20**（#19 是**口径裁决**，建议取 B：12 张 → 7 件事）；
     ⚠ **§5.23 再订正这条的落点**：**回灌 SSOT（#18）不只是「让燃料变新」，是「让裁决通道通」** ——
     实测**周回顾选的 10 张卡，裁决写方一张也看不到**（读 md 视图 / 写 SQLite SSOT，**交集 = 0**），
     而 `cmd_update` 查不到 id 就 `Card not found` 返回 1 ⇒ **裁决这一步现在必然失败**。
     ⇒ **不回灌 SSOT，「走一次真实裁决」这件事连第一步都迈不出去**（哪怕裁决人、回执、署名全都齐了）。
   - **② 给 bot 池接一个派工目标**（先接 1 台、只跑只读任务）
     → **B5** ＋ **#22**（⚠ **物理处置先行** —— bot-02/03/04 空载仍 73–75 °C）；
   - **③ 修读数链，不是加读数**（仪表对齐 `event_log` ＋ 补快照调度 ＋ 台账标采样主机 ＋ agent cell 读数恢复新鲜）
     → **B1 + B3** ＋ **#24** ＋ **W0-5 窗口**。
     ⚠ **§5.22 再订正 agent cell 这一格**：问题**不是「读数过期」那么轻** ——
     实测**真在跑的 agent cell = 0**（写方空对象），采集器读到的那个 1 **是冒烟产物**，
     **写方 `memory-network/` 是单元测试写进生产状态目录的**，
     且**生产上没有活的写方路径**（在跑的 daemon 里零个 CellPool 引用）。
     ⇒ 这一格要修的是**三件事**：**状态目录收敛** ＋ **冒烟不许写读数目录** ＋ **测试不许写生产目录**
     （→ **#28**，落 omostation 仓，**需窗口**）。
     ⚠ **§5.24 再补一条（记忆侧同一个病）**：**记忆链四层都断** ——
     源在（5.3 GiB）→ **索引文件不在**（kos MCP 的 `KOS_HOME` 目录不存在、
     `~/Documents/.kos-index.db` 不存在）→ **调度 `manual`（0 条）** →
     **聚合 `provisioned`（Agora 尚未实现）** → **索引里 0 个文档实体** → **召回执行 0 次**。
     ⇒ **「4 个召回入口」达标，但「燃料」是 0** ⇒ **先修链，再谈统一入口**（→ **#29**）。
   - 另有两项**安全/口径**件可同批点头：**#21**（双网关分机换 key ＋ 定唯一宿主）与
     **#23**（机器锚点/映射表 ＋ `y7000p`/`nas` 采集授权）。
   - ⚠ **§5.19 新增一条模型侧的硬缺陷**，同批点头即可：**#25** ——
     **33 条落点里只有 19 条现在真能服务**（**4 条模型压根没有**：Ollama 后端的
     `qwen3.5:9b-32k` / `glm-4.7-flash:q4_k_m` / `qllama/bge-reranker-v2-m3:q4_k_m`）。
     **它属于「③ 修读数链」的同一类**：路由表声明得比实物多。
2. **点头 W0-7**（mini 内存止血 + omlx 僵尸 pid）—— 这是本方案里**唯一有即时崩风险**的动作：mini 空闲内存 135 MiB、已 swap 4.6 GB、swapouts 795,869，而它正是 W1 的 Broker 宿主。不做这一项，W1 会在第一周就撞上换页。
3. **给 W0-5 一个窗口**：我需要与另一条会话协调 `~/Workspace` 的读数修复（**只读复核先行，不碰 dirty**）。
   —— 它同时是「③ 修读数链」里**agent cell 读数恢复新鲜**的前置。
4. **明天随身 WiFi 到货后的第一动作**（与本方案并行，不冲突）：`bash scripts/wisp-preflight.sh`（**只读**，一次列清全部前置与阻断项）→ 再决定切换窗口。顺序不可颠倒：**WISP 切换 → 定稿 101.fw → 最后撤 MBP NAT**。

> **A1–A4 的现状**：A1/A2 仍是工作假设（超时自动采纳）；**A3 已按「超时自动采纳」落定为「卡片记录 / 周回顾」**；
> **A4（你每周打开 inbox 一次）** 仍是**唯一没有任何读数能替代的承诺** ——
> 环 I 的分子（本人裁决）**只能由你产生**，§4.8 实测「本人裁决 **0** 条」就是它尚未发生的证据。

---

## 10. 本方案的证据与未验证项

**已验证（本轮实测 · 四份独立勘查 + 关键断言逐条复核）**：
大脑侧 —— 11 门禁 8 红、`agent_cells`/`persistent_roles` = 0、`semantic_lifecycle` EMPTY、`latest_run_id` null、bet 台账 438/441 与 544/534 两口径、Agent Brief 停更于 2026-09-21、MOS 生产后端为 opt-in（`live_backends.py:5-6`）、`model_router.py` 为 Stub、omo 22 处 Phase 12 WIP、Workspace 43 dirty 且本地落后 origin/main 114 提交、accepted Parser Spec 存在于 origin/main。
舰队侧 —— mini 38 LaunchAgent + 812 bin 脚本 + 9 调度器、crontab 30+ 条、local-ops 12 plist 中 11 个未装 + 备份脚本副本漂移 + `test-all` 7 new_red、work-agent `AGENTS.md` 四处幽灵契约 ＋ `.secrets/bot-passwords.txt` 格式声明不符、bot 池与 NAS 的自相矛盾登记、密钥暴露面 Zhipu GLM 3 把 + GitHub token 1 把共 145 处 Tier1。
记忆侧 —— `~/Documents` 60 G / 305,534 文件 / 16,405 目录；`@学习进化` 223,152→438（0.20%）、`@个人` 31,514→15（0.05%）；**221,311 个 .docx 全在 `_storage`**；`@工作文档/卫健委` **16 GB** 在 Documents 内；KOS 索引 `kos_entities=37 / relations=0 / entity_docs=0`；`KOS_L4_ROOT` 默认 `~/Documents`（`_default_workspace_config.py:26`）、cockpit `L4_DOCUMENTS_ROOT=/Users/xiamingxing/Documents`（`~/.claude.json:1226`）；`memory-rbac.yaml` 对 `data_class` **零命中**；四个记忆 MCP 并列、funes 与 Workspace 零集成；`funes-push.sh` 目标 `xiamingxing/funes-memory`、其闸 `funes-secret-check` 对 `data_class` **零命中**；`EVAL_CASES` **实测 15 条**；`memory-recall` skill frontmatter `status: active` + `lifecycle: history` + `type: ssot` 三者矛盾且未注册；偏好副本本机 5 份、`brain_preferences` 0 行；`memory_bridge.py:25,64-65` 硬编码心智。
算力侧 —— mini 23 G 已用 / 空闲 **135 MiB** / swap **4.6 G**、swapouts 795,869；mini oMLX 声明 33 条、8081–8194 仅 `:8090` 在听、18 个残留 pid（`mistral-medium-128b.pid`=71719 已属 `codex app-server-daemon`）；Studio oMLX 43 模型目录 **RSS 94 MB**、63 G/64 G 已用、load 0.87；MBP load 11.97；bot ×5 合计 20 核/80 GiB **load 0.00–0.16**、bot-02/03/04 空载 73–75 °C；VM101/102 `/health` 200、mem 400/365 MB；云 8/9 可达且近零负载、gcp 仍 CONNECT_TIMEOUT；**aetherforge 双实例共用同一 `AETHERFORGE_API_KEY` 且 `OMLX_MODE` 不同、magpie 三实例且 mini→Studio 嵌套**；bot 端 `lb-task/0.1` 扩展与 `data_class` 守卫**已部署但零工单**（`/opt/lb-worker/` 只有 `app.py`）；**mini 直连 `192.168.77.0/24` 全失败、MBP 经 en8 全通**；mini 磁盘 81%（含 26 GB webdav 备份在内置盘）、MBP 86%、Lex 冷备与源同机；14 TB `sda2` 为 12.7 T NTFS 未挂载不在 fstab、第二张未到货；PBS `bot-05-pbs` 有存储无作业；`~/.local/state` **在 MBP 实测 8.5 G、mini 仅 272 K**；`assets.json` 23 条中 5 台 bot 不在表内、8 条 specs 空、**全表 control/billing/backup = UNKNOWN**、TTL 全表过期；PVE API Token 已 401 失效；`daily-jobs` FAILED_TASKS=2、`monitor` exit 1。

**待核**（本方案不依赖，但会影响数字）：omo 22 处 WIP 是否通过测试；`~/Workspace` 43 条 dirty 的逐条归属；`com.local.work-agent.studio-pull-backup` 指向的 release `be0d7cac5278` 是否为最新；`docs/ROADMAP.md:10` 记的 Studio release `ededb1300e66` 与实装的关系；`home-agent/plan/` 声称的 13 项离线自检未执行；云端 9+ 台 VPS 的身份与计费归属；**MBP 侧 funes 8.8 GB / orca 1.46 GB / gbrain pglite / kilo 20 GB / mimocode 1.2 GB 的现状（台账数字来自那里，本轮未在 MBP 逐项复测）**；NAS 容量与备份现状（HTTP 451 不可读）；`@学习进化/_storage` 22 万文件未抽样内容；`aetherforge` 路由表 200 条与 `capability-providers.yaml` 的逐条对应关系；LM-Link mesh 的 79 模型在三机间的真实归属。

**W0-6 落地后的新增读数**（2026-10-22，探针实测）：台账声明 70 条路径（去重后 66 条可解析）——
**MBP 存在 62 条（命中率 94%）**，**mini 存在 38 条（命中率 58%）**；声明体量合计 41.1 GiB，
**mini 实测仅 5.3 GiB（12.8%）**，MBP 实测 69.4 GiB ⇒ 「本台账描述的不是本机」判定成立，
**且采样机已验证为 MBP**。摄入侧：`KOS_L4_ROOT` 与 cockpit `L4_DOCUMENTS_ROOT` 双双覆盖 `~/Documents`，
其中单位域 **19.1 GiB / 19,679 文件**、家庭域 **8.3 GiB / 3,536 文件**落在个人检索层覆盖范围内（嵌套子域已去重）。

**W1 ② 落地后的新增读数**（2026-10-22，探针实测）：kems 机器侧产物**在** ——
12 域合计 **133 条实例**（internal 55 · unit-restricted 68 · home-private 10）、
**88 份 evidence**、管道快照 `asof 2026-10-09`（停更 13 天）；12 域控制面全部停在
**2026-10-08~10-10**；**gate 告警 11 个域**（判据是 `overdue or violations`，
即**真实逾期**，不是管道坏）；蒸馏输入 **99% 是控制面**（`_control/TIMELINE.md` 9 域 ·
`key-milestones.yaml` 7 域 · `STATUS.md` 3 域 · `项目口径.yaml` 2 域），
**只有 2 条实例的 `source:` 指向 `_knowledge/` 里的原始件**（均在 `work-guozhuan`）。
**蒸馏链无调度**（`crontab` 35 条里 0 条跑它）。`_knowledge` 只读不写。

**§0.1 底片落地后的新增读数**（2026-10-23，**12 个探针同一批、同一台 mini 实测**；**底片本身已二次刷新，见 §5.29**）：
北极星 **6 处声明处一致、0 漂移**（`2027-12-31` / `12 周` / `3 条`）；
环 I 三段链 **署名产出 8 → 本人裁决 0 → 据裁决改进 0 ⇒ 合格记录 0**
（8 条全是 `journey-auto-complete` 自动 actor、集中在 **6 秒**内、`revision_diff` 全空）；
事件台账 `Outcome.Human.v1` **2 条**（合格 **1** 条，`saved 120s > review 45s`），
按周 `2026-W34: 1` / `2026-W41: 1` ⇒ **每周 ≥3 的周数 0、连续达标 0/12**；
bet 台账 544 个 —— `value` 轴 **NOT_PROVEN 363 / ACCEPTED 29（7.4%）**、
`engineering` **VERIFIED 383**、`operational` **PROVEN 383**、**152 个无 completion_evidence**；
记忆层登记 **70** 条路径 / 本机存在 **38（57.6%）** / 声明 **44.2 GB** vs 实测 **5.7 GB（12.8%）**；
单位域暴露 **20.5 GB / 19,679 文件**、家庭域 **8.9 GB / 3,536 文件**；
卡片可见 **408** / 唯一 id **392**（7 个重复）/ SSOT **2 行** / 孤儿 **392** / 最新 mtime **35 天前** / **两侧无调度**；
策展 14 天候选 **108** 条、**文档燃料 0**；kems **12 域 / 133 实例 / 88 份 evidence**、停在 `asof 2026-10-09`；
bot **5 声明 / 4 在听 / 1 拒绝 / 工单 0 / 派工目标 0 个 bot / DRIFT 1 / UNDECIDED 1**；
能力表 **5 处**、声明 23 台、**16 台只在一处出现**、授权面 **12 可测 / 11 不测**、矛盾 **0**、缺口 **8**；
模型侧 **路由表 28 模型 / 33 落点 / 6 后端端点，6/6 全部 READ**、端点实况 **97 个模型名 / 80 跨机同名 / 5 个多落点**、**key 共用 `SHARED`**；
（⚠ 端点层 100% **不等于**落点层 100% —— 落点层的数字见本节末尾的「§4.1 的第二层读数」）
**12 个探针全量重算 ≈ 24.2 秒**（加 fleet 形态 ≈ 27 秒）。
**§4.8 的第二层读数**（2026-10-23，顺着 §5.17 的线再挖一层）：
**候选仪表 4 个**（`weekly-value-report.py` / `north_star_meter_v2.py` / `_v3.py` / `_v4.py`），
**只有 `north_star_meter_v2.py` 读的是真实 schema** —— 而**设计文档点名的那个恰好是坏的**
（它要的 `signal_event`/`outcome_event`/`events` 三张表与 `signal.ingested`/`outcome.resolved`
两个事件类型**全工作区从无写入方**）；v2 用 `uv run --project projects/omo` **跑通**
（`integrity.ok: true`、`tip_hash` 与探针逐字一致、**未写任何文件**）；
权威口径「**合格个人 episode**」（Decision ＋ **Evidence** ＋ Outcome 三环齐备，门槛 30）
实测 **0**（**Decision 3 · Evidence 0 · Outcome 2**）。
**§4.1 的第二层读数**（2026-10-23，顺着 §5.15 的线再挖一层）：
**33 条落点逐条核对** —— **当前能服务 19（57.6%）**、
**9 条装了没加载**（LM Studio 库存 96 个、只加载 2 个 ⇒ JIT 能救，**不判红**）、
**1 条名字近似**、**4 条模型压根没有**（Ollama：`qwen3.5:9b-32k` 被 2 条落点引用
＋ `glm-4.7-flash:q4_k_m` ＋ `qllama/bge-reranker-v2-m3:q4_k_m`）；
**唯一 100% 健康的是 omlx_app（8/8）**；反向缺口 **160 条有货没落点**（85 个不同模型名）。
⇒ **§7「默认可执行率」模型侧从「不可判」变成可判**：端点层 100% ＋ **落点层 57.6%**
＋ 库存层 84.9%。
**§4.3 的第三个读数**（2026-10-23，顺着 §7 里那句「unmeasured」挖下去）：
**记忆侧「默认可执行率」＝ 0%**（默认 env 下被证明的真实召回执行 **0 次**）
—— 判据、门禁、观测面**早就齐了**（omostation 的 `check-memory-os-surfaces.py`
的 `check_default_execution_seam()`，**已进 CI surfaces 注册表**），
观测文件**不存在** ⇒ **实测 0，不是「不知道」**；
**「谁负责让它非 0」三问答完**：`MOS_LIVE_*` **没人设** · **没有任何排程**跑 MOS ·
`mos` 只装在 `projects/kairon/.venv`、**默认解释器 import 不到**
（⇒ `minerva` 的 `except Exception` **静默降级**）。
**§4.8 的第三层读数**（2026-10-23，顺着 §5.18 的「Evidence 那一环」往下找）：
**产出方找到了** —— `record_evidence()` 的唯一生产调用方是
`cockpit/web/api_workflow_mesh_operations.py:1140`，背后是
**`cockpit workflow mesh personal …` 六个 CLI 子命令**（`confirm`→`draft`→`feedback`），
**机制齐了、一次都没被走通**（调用次数 **0**）；
而台账里那 2 条 `Outcome.Human.v1` **一条都不是人做的**
（**通过「是人做的」四条判据 0 条**）⇒ **「本人裁决 = 0」比原先说的更精确**。
**§4.5 的第二层读数**（2026-10-23，顺着 §5.14 的「bot 有没有接过工」往**上游**问一层）：
**现役派工端存在** —— `scripts/daily_jobs.sh`（已入 `origin/main` commit `7c25b54`），
跑在 MBP 的 launchd `com.localbrain.daily-jobs.plist` 上，
`curl -X POST "$1/jobs" -H "X-Token: $2"`、payload `data_class:"public"`、
v0 同步、**只有 `succeeded` 才算通过**、`FAILED_TASKS=$FAIL` ⇒ exit 1；
**但目标是写死常量** `W101=.11` / `W102=.12`（**两台 PVE VM，bot 0 个**）；
**全工作区零个 `lb-task` 客户端**（扫 **9,999** 个代码文件、零命中）——
找到的 `dispatcher.py` 讲的是 **compute_mesh**、**无 daemon 在跑**，
**与 `lb-task` 不是同一个协议**；
**身份：派工端要的 2 个 worker token 都在（`PAIRED`）**，但**舰队 5 台 ⇒ 缺口 3**，
且**那 2 个是 VM 的、bot 一台都没有**；
**`data_class` 协议层拒收 `unit-restricted` / `home-private`** ⇒ bot 池实际只能接 `public`。

**本方案本身是提案**：§2 四项是超时自动采纳的工作假设；§3.1 第 6 条不变量**待你点头**；§6 的 5 个 bet **尚未开**；§5 的波次**尚未排期**；W0-7 **尚未执行**。

---

## 11. 证据索引

| 结论 | 出处 |
|---|---|
| 门禁 8 红 / 0 cell / EMPTY lifecycle / 3-11 通过 | `~/Workspace/runtime/dashboard/agent-brief.json` → `health` |
| 目标覆盖 10 项、`BUSINESS_VALUE=NOT_PROVEN` | 同上 → `objective_coverage` |
| bet 台账实时口径 544/534 | `bin/plan/bet-ledger.py status` |
| bet 台账陈旧口径 441/438 | `agent-brief.json` → `work_state`（生成于 2026-09-21） |
| **环 II 闭合标志口径不可复现** | 方案 §7「通道数」行 vs `channel_probe` 实测（bin 2003/924/857/610 · 调度器 35/25/60） |
| **6 条 cron 解释器过旧** | `crontab -l` 裸 `python3` → `/usr/bin/python3` 3.9.6；`from datetime import UTC` 需 3.11；`/tmp/` 日志与实测 ImportError |
| **排程编译器的病源** | `bin/scheduler-compile.py:66`（`/usr/bin/python3`）＋ `crontab.new` 42 处 `python3` |
| **日历表与唯一验收问题** | `~/Workspace/docs/plans/2026-08-25-y1-value-loop-phase.md` §2.2（`Plan 季度 \| 日历 \| 唯一验收问题 \| …`）＋ `DESYNCED` |
| **台账 SSOT 与机读出口** | `bin/plan/bet-ledger.py:4`（`SSOT: docs/plans/3y-bet-ledger.yaml`）／`:1142`（`json.dumps(rows)` 无 `default=`） |
| **入口页调度与解释器** | crontab `*/5` 那条 → `~/.local/share/zhixing-dashboard/panorama_cache.py`；`bin/panorama/panorama-collect.py:31`（`from datetime import UTC`）／`/tmp/panorama_cron.log` |
| 蓝图三环与「减少通道」 | `~/Workspace/docs/plans/2026-08-25-y1-value-loop-phase.md` §0/§6/§10 |
| 需主人拍板四件事 | 同上 §10 |
| MOS 生产后端为 opt-in | `packages/mos/src/mos/adapters/live_backends.py:5-6`、`observations.py:148` |
| 契约有、生产方无（三例） | `.omo/_knowledge/decisions/0463-contract-without-production-producer.md` |
| 模型三路、路由为 Stub | `capability-providers.yaml:28-33`、`src/omo/model_router.py:3`、`src/omo/resident/inference_gateway.py` |
| aetherforge 双实例同 key / magpie 三实例嵌套 / 路由表 200 条 | `packages/gateway/src/llm_gateway/route_scheduler.py` ＋ 本轮双机实测 |
| 记忆 8 面 / 跨两仓 / 硬编码心智 | `projects/omo/src/omo/digital_brain/memory_bridge.py:25,64-65` |
| KOS 索引近空 | `sqlite3 ~/.kos/kos-index.sqlite` → `kos_entities/kos_relations/kos_entity_docs` |
| Documents 根即 KOS 摄入根 | `packages/kos/src/kos/_default_workspace_config.py:26`、`~/.claude.json:1226` |
| 记忆 RBAC 无域维度 | `.omo/_truth/registry/memory-rbac.yaml`（`data_class` 零命中） |
| 四记忆 MCP 并列 / funes 零集成 | `~/.claude.json` → `mcpServers`；`grep -rn funes ~/Workspace/projects` |
| funes 出境链路与闸门范围 | `local-ops/bin/funes-push.sh:8,20-22`、`local-ops/bin/funes-secret-check` |
| 记忆质量仅 15 条 fixture | `packages/mos/src/mos/eval_harness.py` → `EVAL_CASES`（AST 计数 = 15） |
| 记忆台账跨机失真 | `docs/MEMORY-INVENTORY.md:30,51,143-145` ＋ 本机 `ls`/`du` ＋ MBP 侧 `du` |
| 加工率 0.20% / 0.05% | `find ~/Documents/@*/_storage -type f` vs `_knowledge/*.md` |
| 单位资料 16 GB 在检索覆盖范围 | `du -sh ~/Documents/@工作文档/卫健委` |
| bot 端协议已部署但零工单 | bot `/opt/lb-worker/`（仅 `app.py`）、`scripts/daily_jobs.sh` 目标仅 W101/W102 |
| VM worker 标准 lb-task/0.1 | VM `/opt/worker/app.py`、`/health` 200 |
| mini 无单位网路径 | mini → `192.168.77.0/24` ping/22 全失败；MBP 经 `en8` 全通 |
| mini 内存过载与 swap | `vm.swapusage`、`vm_stat`、本轮实测 |
| omlx 僵尸态与 PID 复用 | `~/omlx/conf/models.json`、`lsof -iTCP -sTCP:LISTEN`、`~/omlx/run/*.pid` |
| Studio oMLX 43 模型 0 驻留 | Studio `ps` 实测 `omlx-server` RSS 94 MB |
| 资产注册表缺口 | `config/assets.json` 23 条（本轮逐条核对）＋ `docs/ROADMAP.md` |
| 存储与异地副本 | `docs/STORAGE_LAYOUT.md`、UM870 `lsblk`/`qm list`/`pvesm status`、`/etc/pve/jobs.cfg` |
| 每日闭环红 | `/tmp/localbrain-daily-cron.log`、`/tmp/localbrain-monitor.log` |
| 环 III 警告 | 蓝图 §6 |
| 七域完成度 | 本仓 `docs/ROADMAP.md` |
| 资料分层与两域 SSOT 裁决 | 本仓 `docs/DOC-LAYERS.md` §1/§4 |
| kems 实例 133 条 / 纳入集 55 | `~/.kems-pilot/domains/*/instances.yaml` ＋ 独立 `grep` 交叉核对（本轮实测） |
| kems 证据 88 份 / 快照 asof 2026-10-09 | `~/.kems-pilot/evidence/`、`~/.kems-pilot/domains/domains-pipeline-status.json` |
| 蒸馏链**无调度** | 本机 `crontab -l`（35 条，0 条跑 kems 蒸馏）；唯一 kems 条目是 `04:30 mof-kems-bridge.py --freshness`（新鲜度检查） |
| kems 只读 `_knowledge`、不写 | `projects/runtime/scripts/kems-v3/kems-follow.py:163`（排除）、`kems-fusion.py:208,225`（只读）、`kems-domain-matrix.py:32`（输出到 `~/.kems-pilot`） |
| `_knowledge/<50-concepts\|30-execution\|10-systems>/` 真实存在（416 文件） | `~/Documents/@学习进化/_knowledge/`（81 ＋ 327 ＋ 8） |
| 域内来源分层模型（权威） | `~/Documents/@公共/_control/DOMAIN-META-MODEL.md` §3（控制面/事实面/知识面/资料面/归档/瞬时） |
| 纳入集 14 天候选自指 100%、文档燃料 0 | `scripts/curation_candidates_probe.py` 来源分层读数（本轮实测） |
| 纳入集 inbox 层只有 6 个 manifest/CLAUDE.md | `~/Documents/@*/_storage/inbox/`、`@*/_storage/01-Inbox/`、`@学习进化/_inbox/`（本轮逐目录实测） |
| 卡片产出链**三处断点** | `crontab -l` 与 `~/Library/LaunchAgents/`（0 条卡片条目）、`omo_cards.py:505-572`（只写不删）、`projects/ecos/src/ecos/ssot/tools/mof-enforce.py:253` |
| 卡片审计的候选路径**全不存在** | `omo_audit_cards.py:22-26` vs `omo_cards.py:23`（真库 `parents[4]` 推导） |
| 记录燃料 461 条全在 `@驾驶舱/CARDS/` | 同上探针 60 天窗口 `working` 层（本轮实测） |
| verifier 在真实目录跑通（ok=true，零污染） | `~/Workspace/bin/ssot/agent-cell-{pool-live,semantic}-smoke.py --json`（本轮实测） |
| **agent-cell 状态目录分叉** | `projects/omo/src/omo/resident/cell_state.py`（`ROOT=parents[3]`）vs `~/Workspace/bin/ssot/agent-cell-*.py`（`ROOT=parents[2]`）；采集器读 `~/Workspace/.omo/state/agent-cell/`（`panorama-collect.py:2280,2390`） |
| **真在跑的 agent cell = 0（真 0，不是未知）** | 写方 `projects/omo/.omo/state/agent-cell/cell_states.json` **存在且为 `{}`**（2 字节）；`scripts/agent_cell_probe.py --mode liveness` ⇒ `verdict=RUNTIME_ZERO`（§5.22） |
| **mini 的 KOS 索引是空壳** | `~/.kos/kos-index.sqlite`（**73 KB**）：`kos_entities=37`（`label` **100% 以 `bos://` 开头**、`zone=bos_registry`、`source=omo-bos`、`created_at` 全落在 2026-08-19T07:17:59 的 **156 毫秒**内）· `kos_entity_docs=0` · `kos_relations=0` · **连 `documents` 表都没有** ⇒ **已索引文档 0 篇**（§5.24） |
| **KOS 索引三处声明 × 两台机器** | `KOS_MCP` = `~/Workspace/data/kos/kos-index.sqlite`（`~/.claude.json` → `mcpServers.kos.env.KOS_HOME`）：**mini 目录不存在** · **MBP 382 MB / `documents` 29,682 篇**（mtime 10-21）· `KOS_DEFAULT` = `~/.kos/kos-index.sqlite`：**mini 73 KB / 0 篇** · **MBP 213 MB / 13,588 篇**（mtime 10-13）· `L4_DECLARED` = `~/Documents/.kos-index.db`：**两台都不存在**（`~/Documents/@驾驶舱/_control/kos-index.yaml` 的 `index.db_path`） |
| **索引调度与聚合都没实现** | `~/Documents/@驾驶舱/_control/kos-index.yaml`：`strategy.schedule: manual`（「手动触发：`kos index --config kos-index.yaml`」）· `bridge.status: provisioned`（「**Agora 尚未实现双索引聚合**」）· `bridge.target_mcp_tool: kos_search`；**MBP 的 MCP 那份索引 mtime 10-21 ⇒ 已 2 天没更新** |
| **`kos_entity_docs` 是从未被写过的交叉表** | **三处索引全是 0 行**（mini 的 1 份 ＋ MBP 的 2 份）⇒ **拿它当「文档有没有进索引」的判据会误报**；正确判据是 `documents` 表（§5.24 教训第二十八例） |
| 读方那个 1 是**冒烟产物** | `~/Workspace/.omo/state/agent-cell/cell_states.json`（`context.intent.schema = "agent-cell-smoke-intent/v1"`）＋ `live-smoke-receipts.jsonl`（`value_claim: "NOT_PROVEN"`、`smoke_id: smoke-20261022T155431Z-…`）；写方是 `bin/ssot/agent-cell-pool-live-smoke.py:22` 的 `DEFAULT_STATE_FILE` |
| 读方那 2 条 role 也是**冒烟角色** | `~/Workspace/.omo/state/agent-cell/semantic/roles.jsonl` 的 `role:agent-cell-semantic-{planner,executor}` ＝ `bin/ssot/agent-cell-semantic-smoke.py:27-28` 的**硬编码常量** |
| **单元测试写进了生产状态目录** | `projects/omo/tests/test_age_v2_memory_network.py` 的 `MemoryNetwork()`（无路径参数）⇒ 默认目录 `ROOT=parents[3]`（`cell_memory_network.py:19-22`）＝ 写方目录；`published.jsonl` 的 8 条内容（`"Architecture decision: use microservices"` / `"Use Python for backend"` / `"Database optimization completed"` / `"Use React for frontend"`）**全工作区只出现在该测试与该目录两处** |
| 生产上**没有活的写方路径** | 写方路径存在（`cell_pool.py:398` → `state_manager.save_state`，`enable_persistence` 默认 True）；但在跑的 `~/Workspace/bin/ssot/resident-orchestrator-daemon.py`（pid 1435）里 **零个** `CellPool` / `cell_handler` / `cell_state` 引用（§5.22） |
| 卡片类型**两个字段互不认账**（目录复数 vs frontmatter 单数；`_manual/` 是来源标记） | 全库交叉表：`debts×debt=320`、`debts×(空)=31`、`_manual×task=4`、`_manual×habit=1`（本轮实测） |
| 31 张卡既无 `type` 也无 `status` —— **全部**是 `DEBT-ENFORCE-*` | `scan_cards` 的 `records_missing_type=31` ＋ `status_counts['(无 status)']=31` ＋ 318 张 `DEBT-ENFORCE-*` 的 status 分布（`identified` 287 ＋ 无 status 31） |
| 周回顾首批三个口径 | `scripts/card_records_probe.py --review-types {debts,tasks,deliverys | +habits | all}`（本轮实测：10/12/15 张 → 6/7/10 件事） |
| 卡片回执链**断在「写」**：6 个生产写方里 4 个绕过回执 | `mof-enforce.py:266`、`mof-audit.py:173`、`audit_unified.py:239`、`opc-product-pipeline.py:40` 全是裸 `INSERT INTO cards`（**无 `_record_history`**）；只有 `omo_cards.py:202`（`cmd_create`）与 `omo_cards_migrate.py:76`（`cmd_migrate`）记回执 |
| `card_history` **0 行** ＋ 回执表有 `changed_by` 列但**从未被写入** | `~/Workspace/data/cards/cards.db`（只读 `mode=ro&immutable=1`）；`_record_history` 的 INSERT 只写 5 列，不含 `changed_by` |
| 回执读方 5 处，**1 处是死读方** | `omo_audit_cards.py:88`（审计候选路径里没有真 SSOT → 恒为「读不到」）；`mof-trail.py:45,47` 无调度；`omo_cards.py:311`（人工交互）、`omo_cards.py:664`（导出到 `@驾驶舱/生成/`，无调度） |
| **周回顾选的卡，裁决写方一张也看不到（交集 = 0）** | 读方 `~/Documents/@驾驶舱/CARDS/`（md 视图，**408 张**，`cockpit/commands/cards.py:35`）vs 写方 `~/Workspace/data/cards/cards.db`（SQLite SSOT，**2 行**，`omo_cards.py:23` 的 `DB_PATH = parents[4] / …`）⇒ `scripts/card_records_probe.py` 的 `adjudication_fuel` 段判 **`UNREACHABLE`**（可见 0 / 不可见 10，覆盖率 0.0） |
| 写方对不在库里的卡是 **REJECT_UNKNOWN** | `omo_cards.py:325-330` 的 `cmd_update`：`SELECT * FROM cards WHERE id = ?` 查不到就 `print("❌ Card not found: …")` ⇒ `return 1`（**从源码文本判定，不执行它**） |
| SSOT 那 2 行是**同标题的自动层违规卡** | `DEBT-ENFORCE-2026-10-11-mbp-magpie-woolly-ba` / `DEBT-ENFORCE-2026-10-12-mbp-magpie-woolly-ba`＝「层违规: mbp-magpie-woolly-balloon.md 在 L1 → 应下沉到 L1」（只读 `mode=ro&immutable=1`） |
| 方案自审：引用 9 处 / 登记 6 个 / 项数 6 条 / 退出码 32 条 **全部对上** | `scripts/plan_coverage_probe.py`（本轮实测）；`AGENTS.md` 五个探针条目的**结构化登记**行 |
| **§4 九角度原本一个探针都没引用** → 修后 **5/9** | `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` §4.1–§4.9 的「**对应读数**」行（四个缺口：§4.1 模型 / §4.4 算力 / §4.5 集群 bot / §4.8 目标与愿景） |
| B0–B6 阶段与工程边界 | 本仓 `.omo/plans/2026-10-19-landing-plan.md`、根 `AGENTS.md` |
| 运行契约幽灵 | 本仓 `AGENTS.md:41,45-49,90` ＋ 本轮实测 |
| 调度/门禁/备份漂移 | `local-ops/README.md`、`~/.local/log/test-all.log`、`~/.local/share/local-ops/test-all/latest.json` |
| 密钥暴露面 | 本仓 `scripts/secret_rotation_checklist.py` ＋ `~/local-ops/config/secrets/registry.yaml` |
| Studio/本地模型运行态 | 本轮实机核实（venv 3.12.15、oMLX :8000、LM Studio :1234、ollama :11434、网关 :4000、magpie :3425） |
| **现役派工端存在**（§5.28） | `scripts/daily_jobs.sh`（**已入 `origin/main`**，commit `7c25b54`）＋ MBP 的 launchd `com.localbrain.daily-jobs.plist`；`curl -X POST "$1/jobs" -H "X-Token: $2"`、payload `data_class:"public"`、v0 同步、**只有 `succeeded` 才算通过**、`FAILED_TASKS=$FAIL` ⇒ exit 1 |
| **全工作区零个 `lb-task` 客户端**（§5.28） | 扫 `~/Workspace` 下 `projects/ packages/ bin/ scripts/` 的 `.py/.sh/.js/.ts` ⇒ **9,999 个代码文件、零个命中**；`find_protocol_client` 段（**`.md` 不算客户端** ⇒ 协议文档存在 ≠ 实现存在） |
| **找到的 `dispatcher.py` 不是同一个协议**（§5.28） | `~/Workspace/projects/aetherforge/packages/mesh/src/compute_mesh/worker/dispatcher.py` ＋ agora 副本 ⇒ 讲 **compute_mesh provider**、**无 daemon 在跑**；bot 池讲 `lb-task/0.1` |
| **身份覆盖：派工端要的配齐了，bot 一台都没有**（§5.28） | `.secrets/` 只数**文件名与存在性**：`worker-token-101` / `worker-token-102`（**是 VM 的**）；派工端要的**正是这 2 个** ⇒ `PAIRED`；**舰队 5 台 ⇒ 缺口 3**（`scripts/ops_engine/config/ops_config.json` 的 `bots_fleet`） |
| **bot 的 `/metrics` 比协议文档多一个字段**（§5.28） | 实测 `{"worker_id":"bot-01","metrics":{…,"rejected":0,"by_cmd":{}}}` vs `docs/TASK-PROTOCOL.md` 的 `{total,succeeded,failed,rejected,by_cmd}`；⚠ `rejected:0` ⇒ **从未被 POST 过**（不是「发了被拒」） |
| **§0.1 一页底片落后三波**（§5.29） | §0.1 抬头「**十个**只读探针」＋ §4.9 行「10 个探针」＋ §7「**九个**只读探针」「十个探针全量 ≈ 23 秒」＋ §10「10 个探针」「十个探针全量重算 ≈ 23 秒」＝ **8 处过期声明**（实物 **12**）；**6 行角度行追不到自己的 §5.x**；**3 处判定已被推翻**（§4.5 派工端缺位→接线缺 · §4.7 停在选取规则→规划层本身坏 · §4.9 治理侧已闭合→环 II 悬着） | `plan_coverage_probe` 的「§0.1 一页底片」段（`audit_sheet`）＋ 方案 §0.1 原文 |
| **12 个探针的真实重算成本**（§5.29） | `memory_layer 10.4 ＋ curation_candidates 8.4 ＋ goal_vision 1.9 ＋ bot_dispatch 1.1 ＋ card_records 1.1 ＋ channel 0.7 ＋ 其余 < 0.3` ＝ **全量 24.2 秒**；`bot_dispatch_probe --mode fleet --ssh mbp` 另计 **3.8 秒**（离线 1.1 秒）⇒ fleet 形态 ≈ 27 秒（本轮实测） |
| **§5.x → §4.y 的归属表**（§5.29 判据用） | 由各 §5.x **小节标题**里的 `§4.y` 解析（如 `### 5.28 §4.5 的第二个读数…` ⇒ 归 §4.5）；§5.1–§5.13 的标题里**没有** §4.y ⇒ **不归属任何单一角度**，被引用时**不算角度串味** |
| **`data_class` 协议层拒收表**（§5.28） | `docs/TASK-PROTOCOL.md`：`public` 放行 · `internal` 放行（仅单位实验网内可信调用方）· **`unit-restricted` / `home-private` 协议层拒收** |
