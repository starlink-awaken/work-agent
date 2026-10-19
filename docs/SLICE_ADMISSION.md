# 首条真实业务的条件准入合同

状态：候选合同，`NOT_RUN`。本文件修订B2的前置条件，不替代原生Broker/PEP的实现、审批或实际检查。完整供应链扩展仍归FIX-04，记忆生命周期扩展仍归FIX-06；先实现首条任务实际依赖的最小安全子集。

## 每个slice必须先填写

`native_task_ref, actor, source, as_of, review_condition, uses_tools, uses_persistent_memory, data_domains, sensitivity_labels, allowed_effects, input_digest, tool_manifest_ref, oracle_ref, budget, human_verdict`。

| 条件 | 执行前必须具备 | 反例与停止条件 |
|---|---|---|
| 使用工具/Skills/MCP | 来源、版本/摘要、依赖、权限、入口、更新策略固定；实际锁定权限和来源 | 清单变更/扩权/依赖漂移被拒绝；无锁定不调用。不等待B4再补这部分 |
| 写持久记忆 | 原生存储与备份恢复的撤回/tombstone条件已验证 | 主体撤回后检索和恢复均不能复活；不具备则明确关闭持久写入，并以零写证据验收 |
| 不使用上述能力 | 合同明确false，运行限制实际生效 | 配置false不足以证明零调用/零写；留下实际效果记录 |
| 数据与主体 | domain、主体、目的、敏感标签分别登记；复用原生PEP | 未分类、跨域、过期同意、家人撤回、岗位/授权变化均阻断；保留历史冻结 |
| 运行权威 | 正式代码/安装pin/状态根/唯一Writer/Claim及明确目标仓 | checkout存在或本地候选号不足以派工；权威冲突先停新领取 |
| 预算与出口 | 时限、重试、费用上限、网络/发布边界明确 | 不自动付费回退或扩大网络；副作用不明先对账 |

公开研究可采用无持久记忆、来源与工具固定的最小范围；这不要求整个平台完成，却仍需实际准入与用户指定输入。

## 数据域和敏感度分开建模

v3.3六类标签为`S_public / S_work_internal / S_personal_private / S_family / S_child_minor / S_financial_legal_health`。它们含用途和主体维度，并非可相互替换的单一等级数轴。

| 来源表达 | 映射原则 | 尚需核准 |
|---|---|---|
| home v3 public | 仅在来源与许可成立时可候选S_public | 公开不自动允许再发布或跨域 |
| home v3 personal | 至少保留个人主体和用途；可能同时有family/child/health标签 | 不能一对一压成某一级 |
| home v3 restricted | 拆解实际单位、家庭、未成年人、健康等限制标签 | 未完成拆解默认拒绝 |
| 原SC-WP-006“五类数据域” | 保留domain与标签多对多关系，原ID不变 | 由原生PEP维护者核准矩阵，当前未改变生产策略 |

## 七类覆盖指标先定合同，再做Cockpit视图

来源：v3.2.1 `13-VISION-SCENARIOS/覆盖度指标合同.yaml` 与`02-场景覆盖度与Cockpit仪表板合同.md`。保留COV-D/V/O/S/R/H/U原ID；SC-WP-008的B5界面计划不取消，B2先建立只读离线口径。

每项明确`cohort / window / eligible_denominator / business_numerator / journey_id / run_id / authoritative_source / dedup_key / expires_at`，分母与分子必须来自对应原生事实，不能拿候选池数量当业务覆盖。

最小边界：分母0→`NOT_DEFINED`；权威不可读→`UNPROVABLE`；同一run多投影去重；拒绝/未回复不计accepted；AUTO/INFRA不计业务分子；过期投影无效；未实际运行保持`NOT_STARTED`。这些是待实现的oracle条件，没有本文件即已通过的声明。

## 两套时钟

工程里程碑沿用12周B0–B6；真实价值观察从首条真实业务run的时间起计。第14日人工复核负样本、净注意力、是否冻结扩容；第28日决定继续、缩减或退役，不等到日历上的B6才复盘。无真实run不计为0采纳率。`MANUAL_PREFERRED`和退出是有效选择，未经人工事实不填`human_verdict`。
