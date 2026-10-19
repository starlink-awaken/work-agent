# 三年主线与候选包权威核对

日期：2026-10-19。只读MBP的技术治理文档和指定来源，未执行workflow/bootstrap/Claim/OMO命令、打开数据库或刷新投影，未读取LifeOS身份、USER、MEMORY、环境或凭据。

## 当前能够确定的文档主线

MBP `~/Workspace` HEAD为`fdb106c9f0aeeaed419fcaf6d4378c062420014f`。下表五份工作树文件均与该HEAD字节一致；这不代表整个Workspace干净或当前运行版本相同。

| 来源（相对MBP Workspace） | 实际声明与定位 | SHA-256 |
|---|---|---|
| `docs/STRATEGY-3YEAR-PLAN-2026H2-2029.md` | :3 active；:10 adopted=2026-08-15；:15指向ADR-0410 | d95932b1753708a07b9b6e2113618f235ba58ff3b7e535ad6eda73ba691a4be1 |
| `.omo/_knowledge/decisions/0410-strategy-mainline-plan-supersedes-panorama.md` | :3 ACCEPTED；:23记录2026-08-15 grill Q1=A/Q2=A采纳Plan；:27–33指定Plan主线与替代关系 | d33d91bbf7a882a18f1789b20030e9e07ca25cb5df5b2d913e81a044b0d130d6 |
| `docs/STRATEGY-3YEAR-PANORAMA.md` | :3 superseded；:12 v2.3；:14–15指向新Plan和ADR-0410 | 7e541c86bbebaa9eb7b0a3b4eb551dbd5705dea069b4b2a3371f767c783dcf54 |
| `.omo/_knowledge/decisions/0210-three-year-strategy-execution-convergence.md` | :3 ACCEPTED；:83仍有旧Panorama引用，须按0410解释历史关系 | f2cc105c7397590d52c3440485d3f0e2422ee89fd49edc2c4d503f5e6b349dec |
| `.omo/_knowledge/decisions/0365-architecture-strategy-closeout.md` | :3 ACCEPTED；标题声明scenario-first / Workflow Mesh sole execution spine；:50战略closeout引用 | ef7df97af3bd2de22f8909fcd58178bba5dbb1874a78c4df41b48b63dae78b9b |

因此，**当前仓库文档声明的三年主线是Plan，Panorama v2.3是已被替代的来源，其产品投影保留**。当前工作沿此既有文档关系理解和准备，不把10月资料包的版本号当作自动改写已接受ADR的授权。ADR-0410还明确不授权gbrain+kairon合并，也没有新写多机物理ADR；本轮不能借“规划全面落地”直接合并执行域或切换主写者。

## 已发现的声明不一致

ADR-0410的WHAT要求Plan为`lifecycle: contract`并有`supersedes`列表；当前Plan文件实际是`lifecycle: entry`，`supersedes:`为空。Panorama的`superseded-by`和Plan的decision指针已有正向关系，但Plan头部没有完整反映ADR目标。

这是一项具体的元数据一致性差距，不是新增战略选择。后续在Workspace正式治理与Claim下核对document contract/生成流程再修正；本轮不直接改该仓文档，不凭这个差距否认已有active/ACCEPTED声明，也不宣称既有全部BET已对齐。ADR-0410本身将BET/Wave/Gate对齐列为另项candidate。

## 批准来源与尚未找到的证明

以下三类事实分开记录：

1. **已验证的仓库声明**：active、adopted日期、ACCEPTED、superseded及grill决议文字均已读取，五份文件完整摘要和HEAD内容一致。
2. **独立人类批准回执未核到**：所读核心文档没有明确`approved_by/accepted_by/approval_ref/receipt_ref`字段；ADR的grill文字没有在本轮核到对应原始批准回执。不能将“未核到独立回执”写成“从未批准”，也不能自造Principal签署或把包内演示账本当批准来源。
3. **当前资料包未获自动提升**：v3.2.1/v3.3是新候选来源，当前包SHA与正式任务批准源SHA是不同概念。首批草案仍`approved=false`、`source_ref=null`，不借已有Plan adopted声明给整包或真实Claim实验放行。

补充检索只覆盖tracked技术文档与精确词。四个`docs/operations/human-attestations/*-accept.yaml`候选文件名未指向strategy/Plan/Panorama/ADR-0410，未发现显式target_ref标量，未选为本关系的批准来源；没有复制人类消息或身份内容。`docs/decisions/accepted/BET-Y1Q4-T10-128.md`实际标题是Agent分支命名空间隔离，属于另一任务；不能因目录叫accepted就用于本轮战略批准。

候选WP-001原题提及v2.1；本次精确检索未定位明确v2.1战略原件，所见Panorama头部实际是v2.3。保留原候选ID/标题及此差异，不推断全机不存在v2.1，也不拿无关Phase文档冒充它。

## 对后续三项准入草案的影响

- WP-001已有具体主线证据和一个metadata差距，后续只需核准原始接受来源/适用范围及候选验收跨包绑定，避免重新从“两个方案并列”开始设计。
- WP-002仍需分别核source/code/install/state/launch和dirty变更归属；文档主线明确不等于运行进程已从固定安装加载。
- WP-003仍需确定每个写面的实际主机、claims生效域与跨机隔离；ADR-0410未授予多机物理改道。现有mini/MBP状态不得因本报告被覆盖。

首批仅三项[不可投递草案](NATIVE_TASK_ADMISSION.md)，七个短ID的跨包绑定仍UNRESOLVED；其余58候选未映射。计划执行使用已有OMO工作流，不新建队列、Broker或生产Writer。本报告提供来源证据，不充当正式完成、独立oracle或新的批准回执。
