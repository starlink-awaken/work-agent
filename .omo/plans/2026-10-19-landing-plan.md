# 织星全面落地实施计划

> **SUPERSEDED 状态声明（2026-12-09）**：本计划的波次结构（B0–B6）与 61 项候选保留作历史参考，不再作为活跃执行入口；2026-12 起活跃执行以 Track-I 的 J01–J06 轨道与 FLEET-HUBS 现场验收为准（见 `tasks/USER-ACTIONS.md` 与 `docs/START_HERE.md` 最新时间戳条目）。冻结登记：WorldGenesis `DEC-20261209-10` 与对齐审计报告 §4.2。

> **2026-11-07 续版入口**：原架构与61项候选来源保留；具体家庭/单位硬件放置和实施顺序按[家庭单位v3整合](../../docs/architecture/infrastructure-landscape/HOME_OFFICE_V3_INTEGRATION.md)与[29项对照](../../docs/architecture/infrastructure-landscape/HOME_OFFICE_V3_TASK_CROSSWALK.md)迭代。用户确认双Studio已在单位、新主机未到、家庭Mini/HA暂不迁移；旧HW-P3安装UM870等动作不能照旧重演。

> 版本：2026-10-19，筹备基线。执行者逐项使用目标仓既有治理流程；本文件不代发生产 Task/Run/Claim。Studio 基础配置已获本轮用户明确授权，其余生产切换按实际范围办理。

**目标**：将现有多项目和异构硬件收敛为一条可信、可恢复、能减少用户负担的工作链，先实现真实业务成果，再扩展模型、Worker 和场景。

**架构**：复用既有 Cockpit、人机审批、OMO Mesh、Runtime、AetherForge 和 omlxc。`work-agent` 管舰队配置和计划。代码、固定安装版本、运行状态分根；唯一 Writer 通过认证 Broker 提供状态迁移。Studio 是受管物理推理节点，不是第二控制面。

**技术边界**：macOS Apple Silicon + uv/Python；既有 Workspace Python/TypeScript 工程；UM870/PVE 下的 Linux VM；Intel 逐机验机后试点。沿用当前项目协议，不用独立参考脚本替换正式实现。

## 一、实施约束与明确不确定性

- 保留 31 WP、14 SC-WP、8 HW-P、8 FIX 共 61 个候选编号；[任务总表](../TASK_POOL.md) 是全量映射。原包完成账本不导入。
- `EXISTS` 仅用于本轮验证存在的能力；`EXTEND` 为既有能力扩展；`BUILD` 为需要实现的缺口；`CONCEPT` 只进入研究。文档声明和历史进度不等于部署。
- mini/mbp 的 Workspace 均已发现；mini 的 `install_root=null`、`state_root_declared=false`，实际启动与状态隔离仍需 B0 对账。当前主树已有其他修改，后续变更走独立 worktree。
- 业务数据默认仅公开合成材料。单位、家庭、未成年人、健康/财务数据各有独立同意与目的边界；未建立许可前不跨域。
- 不同步活跃数据库、`.omo-runtime`、模型凭据与整套用户目录；不把 `git pull` 当部署。
- 任何未知副作用进入 `outcome_unknown`，先对账再重试。清理、生产发布、原设备重装等不可逆动作在执行前确认精确目标。
- 评测窗口内停止编译、依赖安装和其他 CPU 重活，保持模型基准可比较。

## 二、目标链与当前组件

```mermaid
flowchart LR
  H[用户目标与人工决定] --> C[Cockpit]
  C --> M[既有 OMO 唯一 Broker]
  M --> R[Runtime 与隔离 Worker]
  R --> A[AetherForge 逻辑能力]
  A --> L[omlxc 物理管理]
  L --> S[Studio 推理面]
  R --> E[Evidence 与独立 Oracle]
  E --> H
  O[work-agent 运维与计划] -.配置与回执.-> S
  O -.验机与监控.-> R
```

| 部分 | 当前状态 | 落地责任 |
|---|---|---|
| work-agent Git/运维脚本 | EXISTS；旧脚本执行范围限定单位实验网 | 保留工程历史、补可重复核验和来源索引 |
| OMO/Runtime/Cockpit | EXISTS（源码）；运行权威 UNKNOWN | 先查启动源和 Writer，再扩展原项目 |
| AetherForge/omlxc | EXISTS（源码与 MBP 模型目录）；Studio 未接入 | 保持唯一逻辑网关，Studio shadow 注册 |
| Studio 硬件/SSH | EXISTS | 基础配置→依赖→物理后端→shadow→canary |
| 唯一解析器/持久 Broker/记忆撤回 | EXTEND/BUILD | 在原生项目补缺；参考包不直接上线 |
| 多 Agent 真盲审 | EXTEND | worktree + 原生 Claim + 独立 oracle |
| 153 场景机会与价值阈值 | CONCEPT/候选 | 人工 10+3 校准，先两条 Golden Slice |

## 三、阶段、资源与关键路径

```text
B0 事实与筹备（D1–D10，约2周）
 └─ G0：Writer/版本/数据边界已对账，用户选定首条业务
    └─ B1 状态真相与安全（第3–4周）
       ├─ B2 真实业务最小闭环（第4–6周）
       ├─ B3 Studio/模型接入（基础配置提前；生产接入第4–6周）
       └─ B4 多 Worker/Agent（第6–8周）
          └─ B5 恢复与知识生命周期（第8–10周）
             └─ B6 28日价值复盘与取舍（第10–12周）
```

周期以一名主执行者、每周约 4 个工程日估算；存在约 20% 集成/返工缓冲。无实际吞吐前不承诺固定完成日。工程 WIP=2、研究专题最多2个；扩 bot 串行逐台，重推理暂定并发≤2，最终由实测确定。每周一份汇总，故障告警去重；不设高频主动打扰 cron。

全量候选依赖以 `.omo/task-pool.json` 为准；`scripts/project_check.py` 检查重复 ID、缺依赖、DAG 和演示状态污染。GitHub 阶段 Issue 管交付，正式执行状态仍由 OMO 管理。

## 四、B0：冻结事实与筹备

**候选映射**：本 wave 的 13 项见任务总表。**门禁**：关键 owner、版本和路径已确证；未确证项有阻断处理；无候选包越权写入。

| 任务 | 工期/文件 | 操作与交付 | 验收/停止条件 |
|---|---|---|---|
| B0.1 项目与资料溯源 | D1；`materials/source-manifest.json`、`reports/local/` | 完整复制目录、核验源 SHA 与 Git 历史；五原件分版归档、ZIP manifest 核验；隔离复现包内假 PASS | 文件哈希匹配；原件未改；raw 与 secret 不入 Git；不执行原包生产 dispatch |
| B0.2 运行权威盘点 | D2–D3；`reports/local/runtime-authority.json` | 从 mini/mbp 启动项、进程映射、code/state/install root、Ledger writer、网关依赖形成对账表 | 每个服务有 host/source SHA/install path/state root/observed_at；缺一标 UNKNOWN；发现双 writer 停止切换 |
| B0.3 舰队与 Studio 准备 | D4–D6；`config/studio.json`、`ops/studio/*` | Studio 完成系统基线、工具链、目录隔离和配置回执；UM870/bot 历史与实机登记差异 | 系统认证与安装回执、SSH 新连接正常、FileVault等安全状态、依赖锁；未逐机核实不得重装 |
| B0.4 需求与执行合同 | D7–D10；`docs/value-experiment.md`、`reports/local/decision-queue.json` | 人工从候选选10项和3项不做；定首个公开资料研究及第二个自有非OMO仓 Issue；记录人工基线、许可和停止条件 | 用户真实确认优先级和“不自动化”项；无回答保持候选；原生任务创建前先查重 |

只读核验起点（在对应主机、目标仓执行，结果存本地证据）：

```bash
python3 scripts/project_check.py
python3 bin/lib/repo_root.py --json  # 仅在既有 Workspace 内
git rev-parse HEAD
git status --short
```

`runtime-authority.json` 每服务字段固定为 `service_id, host_ref, code_sha, install_root, state_root, launch_source, writer_identity, observed_at, evidence_ref, status`；无法观测用 null + UNKNOWN。回退：本 wave 不改生产状态；删除/覆盖原件不属于本 wave。

## 五、B1：可信状态与安全

**候选映射**：WP-101..104、FIX-01/02、SC-WP-006、HW-P1/2。**依赖**：G0。**门禁**：旧租约/伪造许可/未运行验证均无法产生正式成功。

| 任务 | 工期/目标文件面 | 操作与交付 | 验收/停止条件 |
|---|---|---|---|
| B1.1 解析与准入统一 | 2日；原 Workspace `docs/scene-cards/` 消费者与原 schema | 找齐 review/lifecycle/lineage 三消费者，共用 canonical parser；保留原五态生命周期，机会标签单独存储 | 嵌套、多文档、重复键、'false'、未知字段、历史冻结 fixture 结果一致；不兼容时失败关闭 |
| B1.2 原生 Broker 持久仲裁 | 3日；`projects/omo/` 的既有 store/broker | 将 epoch、active_owner、idempotency、迁移事件在同一持久事务提交；在效果接收端执行 fencing | 双进程/双 clone唯一领取；重启旧 epoch、旧 owner、重复效果被拒；断网不创建第二 writer |
| B1.3 身份/许可/证据 | 2日；既有审批/PEP/receipt schema | 绑定 issuer+subject+scope+target+expiry+nonce，校验源审批；区分 planned/transport/executed/verified/human-accepted | 任意字符串 gate、篡改目标、过期 token、缺 oracle 都零真实效果；dry-run 零正式账本写 |
| B1.4 三根与旧能力复用 | 2日；现有 install/launchd 配置与 `reports/local/` | 固定代码 pin，生产从 install root 启动，state root单写；对既有 UM870/bot 只补缺，不照任务标题重装 | 启动进程映射到安装 SHA；切分前后状态一致；启动失败可用原 pin+原快照回退 |

事务不变量（在原 store 实现，不在本仓新建数据库）：

```text
BEGIN IMMEDIATE
assert issuer_valid && scope_valid && now < expires_at
assert lease.epoch == row.epoch && lease.owner == row.owner
assert transition_allowed(row.state, requested_state)
if effect_key already committed: return previous_receipt
append event; update projection; store effect_receipt
COMMIT
```

验收测试随原项目模块放入其 `tests/`，输出保存 `reports/local/b1/`；合成敏感数据与假外部效果用于负例。回退：停止新增领取，读旧账本，恢复原安装 pin；迁移事务有备份与 schema版本，不能直接清空数据库。

## 六、B2：真实业务 Golden Slice

**候选映射**：WP-201..203、SC-WP-005/007/009/010。**依赖**：B1 核心门禁。**门禁**：真实成果+独立验证+人工接受或拒绝+时间账，不能只有系统自建任务。

2026-10-19补充：先按[首条业务条件合同](../../docs/SLICE_ADMISSION.md)登记工具、持久记忆、数据与原生权威。使用工具/记忆时，对应最小供应链锁定与撤回防复活验证必须在首条run之前，不能等完整FIX-04/B4或FIX-06/B5；不使用时验证零调用/零写。COV-D/V/O/S/R/H/U七类指标在B2先定分母、去重和unknown负例，B5再做视图。真实14/28日观察从首条业务run起算，独立于工程周数。全文补充执行顺序见[持续落地计划](../../docs/ITERATION_PLAN.md)。

| 任务 | 工期/文件面 | 操作与交付 | 验收/停止条件 |
|---|---|---|---|
| B2.1 场景合同 | 1日；`docs/value-experiment.md` 与原生 Scene对象 | 公开资料研究为首条候选；明确输入URL白名单、引用、长度、时限、数据域、费用预算 | 用户确认具体输入与用途；没有真实任务保持 NOT_RUN |
| B2.2 单链执行 | 2日；既有 Signal/Mesh/Runtime adapter | 原生 proposal→admission→worker→artifact/effect→oracle；每步同trace/task/input SHA | 成果可追到输入与运行证据；超时显示 unknown，不自动重做副作用 |
| B2.3 成对价值样本 | 2日+14日观察；`reports/local/value/` | 人工/Agent交替完成相似任务，记录提示、监看、审阅、返工、打扰、维护与成本 | 不以token/s替代收益；小样本只报中位数/范围/证据不足；至少一个失败或拒绝样本 |
| B2.4 自有代码 Issue 复用 | 2日；用户选定非OMO仓的独立 worktree | 同一控制链生成可审查补丁、测试与草稿PR，遵守该仓治理 | 新增消费者证据；不自行合并或发布；确定性测试能识别故意坏补丁 |

成果记录字段：`scene_ref, native_run_ref, source_digest, artifact_ref, oracle_evidence, human_verdict, manual_baseline_minutes, prompt_minutes, monitoring_minutes, review_fix_minutes, maintenance_minutes, spend, observed_at`。`human_verdict` 只能由人工事实填写，默认 null。回退：停场景触发，保留手动入口与产物，不删历史证据。

## 七、B3：Studio 推理面接入

**候选映射**：WP-301..304、FIX-03。Studio 基础安装已经本轮授权；正式网关切换仍以回执和准入为前置。

| 任务 | 工期/文件面 | 操作与交付 | 验收/停止条件 |
|---|---|---|---|
| B3.1 物理后端基线 | 1–2日；`ops/studio/`、`config/studio.json` | Python/Node工具链与模型依赖锁；选择一款小模型烟测，再单个14B/32B候选测容量；只绑定loopback | 版本、wheel/模型来源和SHA可追；内存峰值/TTFT/吞吐/错误实测；磁盘余量保留≥20% |
| B3.2 原管理面 shadow 接入 | 2日；既有 `projects/omlxc` 节点配置与 AetherForge catalogue | 通过原生API登记 `ai-infer-01`，保留旧默认路由；远程物理通道为认证或受限SSH隧道 | 审查节点能力、域、上下文和并发；业务客户端仍只见原AetherForge；不暴露无认证LAN后端 |
| B3.3 canary 与故障 | 2日；原网关策略与 `reports/local/model-baseline/` | 公开合成样本从 shadow到小流量；测试取消、负载上限、断线、重启、不可用 | 私密类零静默云回退；故障显式失败或已批准本地备用；重推理并发≤2且受容量拒绝 |
| B3.4 TCO 与使用选择 | 1日+持续观察；`docs/value-experiment.md` | 比较Studio/MBP/云/人工的单位有效成果成本；70/30产品研究比仅为提议 | 用户认可成本和质量；未采纳前不自动扩大研究循环或下载模型群 |

每模型基线固定输入摘要、上下文长度、采样参数、并发1/2、冷/热启动、软件pin、温度/功耗采集方法。仅TCP通或模型列表不算功能通过。评测时停依赖安装与编译。回退：原生网关将节点标为disabled，旧路由保持可用；Studio loopback后端停止，模型不删除。

## 八、B4：多 Agent 与异构执行池

**候选映射**：本 wave 11项。**依赖**：B1+首个Golden Slice，bot扩容需前一台验收。**门禁**：两实现者不互踩、审查独立、取消与故障可恢复。

| 任务 | 工期/文件面 | 操作与交付 | 验收/停止条件 |
|---|---|---|---|
| B4.1 Worker准入 | 2日；现有 worker协议与 `scripts/` 运维 | 先核验已有UM870双VM、防火墙与沙盒；bot-01单台试点，bot-02..05 serial=1 | 公开文本/浏览器任务、资源限制、SSRF/重定向拒绝；未授权不重装已存在设备 |
| B4.2 原生任务适配 | 2日；OMO/Runtime现有CLI adapter | 将Codex/Claude/Multica接入同一TaskEnvelope；每任务worktree、paths、timeout、预算 | 依赖未满足即hold；无owner claim不能写；断线后原任务可查询 |
| B4.3 确定性独立验证 | 2日；原项目oracle测试面 | 实现与验证分身份、输入冻结、结果盲评；注入反事实坏补丁/错引用 | 能拒绝共同错误，缺验证者不能verified；owner自评不转为human verdict |
| B4.4 供应链与注意力 | 2日；原skills/MCP manifest与通知策略 | 版本/来源/hash/schema/网络/权限六要素变更审查；提议去重、静默时段、一键暂停 | 描述投毒/权限扩大无真实效果；“≤5条/日”仅候选上限，未同意前不启主动通知 |

回退：撤销节点新任务许可、停止触发、保留运行结果并做效果对账；不回滚到未知代码桥接管理网。扩容因真实队列饱和触发，空闲节点不人为制造任务。

## 九、B5：恢复、知识与连续性

**候选映射**：本 wave 9项。**依赖**：B2/B3/B4。**门禁**：控制机不可用时可恢复，撤回记忆在所有恢复副本中不复活。

| 任务 | 工期/文件面 | 操作与交付 | 验收/停止条件 |
|---|---|---|---|
| B5.1 四类观测与告警 | 2日；原observability adapters、`ops/studio/` | Node/Service/Data/Outcome分别观测，记录observed_at/TTL、备份年龄和磁盘水位 | stale与missing不显示健康；告警去重；没有HTTP200→业务成功跳跃 |
| B5.2 三副本与真实恢复 | 2–3日；`docs/RECOVERY.md`扩展、备份配置 | 先盘点NAS/P10容量与权限；应用一致性快照→独立副本→脱机副本；将--delete镜像与独立保留区分开 | 合成恢复到隔离目标，有计时、校验、RPO/RTO；未经演练不启清理 |
| B5.3 记忆撤回与回放 | 3日；既有MOS/GBrain存储和索引 | lineage+主体许可+TTL；持久tombstone独立于旧内容快照；恢复先合并撤回日志再开放检索 | 进程重启、旧NAS快照、向量/FTS缓存重建均不复活；不同主体隔离 |
| B5.4 接管与导出 | 2日；双工作台/停止开关/离线runbook | 代码配置可Git同步；运行态不双向同步；三级停用、开放格式导出、可信人接管 | mini故障时无双writer；Studio断电业务显示unknown；导出不带密钥 |

恢复顺序：身份与许可→当前撤回日志→schema与状态快照→事件重放→独立验证→只读开放→人工决定恢复写入。目标RPO 24h（初期配置）/15min（稳定核心状态）、RTO 4h均为待实测目标，不是当前承诺。回退：关闭恢复目标写入口，原服务与原副本仍保留。

## 十、B6：28日价值审议与取舍

**候选映射**：本 wave 7项。**依赖**：恢复验收+28日真实业务窗口。**门禁**：人工决定继续/重设/降级/暂停/退役，最后锁定安装pin。

| 任务 | 工期/文件面 | 操作与交付 | 验收/停止条件 |
|---|---|---|---|
| B6.1 价值与全成本 | 1–2日；`reports/local/value-review/` | 汇总真实采纳、失败、人工时间、费用、电耗、维护和家庭主体反馈 | 样本数/偏差/置信不足可见；无反馈不可推断满意 |
| B6.2 取舍与研究限额 | 1日；原Scene决策对象 | 为每场景提出CONTINUE/REDESIGN/DOWNSHIFT/PAUSE/RETIRE，允许人工优选 | 人工签认，60%等阈值不自动生效；两轮无采纳停止扩建 |
| B6.3 最终独立审议 | 2日；原生验收面与 `reports/local/final-audit/` | 重放权限负例、故障恢复、旧租约、供应链、撤回、取消及第二领域复用 | 每项有输入版本、真实输出、证据引用；缺项标NOT_RUN并阻断对应准入 |
| B6.4 正式接受与退役 | 1日；原ADR/发布记录、`docs/RECOVERY.md` | 用户接受后固定root/submodule/install pin；列冗余gateway/agent退役提案 | 每项停用/删除另含影响、回退和明确批准；未签认保持候选 |

回退：按场景降为手动辅助/只读，撤新许可、停主动任务；保留原始证据与可恢复配置。

## 十一、每次交付的完整证据

每项交付包含 `input SHA + scope + native task/run ref + allowed paths + output artifact + check command/exit/output + negative checks + observed_at + rollback + human decision(if required)`。PR用于审查代码，部署回执证明生效，业务回执证明价值，三者互不替代。

本计划的验收：61候选编号/依赖完整；每wave有前置、文件面、时间、真实验收和回退；第一条业务链与Studio接入路径明确；未知不报完成。运行：`python3 scripts/project_check.py`。
