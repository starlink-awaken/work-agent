# AGENTS.md §5 锚点演变史索引

> 由 W-E3（2026-12-10）建立：AGENTS.md 回归纯契约本体，锚点存在性的机检对象从
> AGENTS.md §5 引用迁到本索引。每条目对应 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md`
> 的一个演变史锚定义；契约表行的注册内容仍在 AGENTS.md（活契约不迁）。
> 立项书：`.omo/plans/2026-12-09-agents-anchor-decoupling-plan.md`。
>
> **常态纪律（W-E6 · 2026-12-10 立)**：治理波次的**增量注记（新锚条目 / 计数演变史 /
> 「新增 N 项」说明）一律写本索引**，不再内联进 AGENTS.md。AGENTS.md 只收契约本体
> （工具注册行、边界声明、声明面 `**NN 项**`——后者受 DeclaredTestCounts 对账合同保护，
> 必须保留且保持准确）。

## §5.122 实际在跑的那棵树在仓外 —— 而仓里的判据一眼都不看它

- 定义：`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` `### 5.122`（2026-10-27）
- 注册工具：`scripts/deploy_tree_audit.py`（只读审计，非探针）
- 合同测试：`tests/test_deploy_tree_audit.py`（本锚存在性断言自 W-E3 起读本索引）

## §5.123 「被判过的那份发布」和「实际发布出去的那棵树」之间 —— 没有任何一道接缝

- 定义：`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` `### 5.123`（2026-10-27）
- 注册工具：`scripts/release_manifest_audit.py`（只读审计，非探针）
- 合同测试：`tests/test_release_manifest_audit.py`（本锚存在性断言自 W-E3 起读本索引）

## §5.124 「仓里修好的那份」，从来没到节点上 —— 而债表只记了仓内那一份

- 定义：`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` `### 5.124`（2026-10-27）
- 注册工具：`scripts/fleet_worker_drift_audit.py`（只读审计，非探针）
- 合同测试：`tests/test_fleet_worker_drift_audit.py`（本锚存在性断言自 W-E3 起读本索引）

## §5.125 照现在这份清单发布，发布出来的那份跑起来就是坏的 —— 而「发布」从来没有被端到端验证过

- 定义：`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` `### 5.125`（2026-10-27）
- 注册工具：`scripts/release_closure_audit.py`（只读审计，非探针）
- 合同测试：`tests/test_release_closure_audit.py`（本锚存在性断言自 W-E3 起读本索引）

## §5.126 清单对得上 ≠ 清单够 —— 两份清单一致地缺同一个依赖，而差集查不出来

- 定义：`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` `### 5.126`（2026-10-27）
- 注册工具：`scripts/release_unit_audit.py`（只读审计，非探针）
- 合同测试：`tests/test_release_unit_audit.py`（本锚存在性断言自 W-E3 起读本索引）

## §5.127 备份存的是【仓内工作树】，而发布链发的是【发布物】—— 两棵不同的树，备份救不回发布物

- 定义：`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` `### 5.127`（2026-10-27）
- 注册工具：`scripts/backup_release_audit.py`（只读审计，非探针）
- 合同测试：`tests/test_backup_release_audit.py`（本锚存在性断言自 W-E3 起读本索引）

## §5.128 「备份成功」不是一个数，是一个【每台机不同的集合】—— 而回执把它报成了一个布尔量

- 定义：`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` `### 5.128`（2026-10-28）
- 注册工具：`scripts/backup_scope_audit.py`（只读审计，非探针）
- 合同测试：`tests/test_backup_scope_audit.py`（本锚存在性断言自 W-E3 起读本索引）

## §5.129 「恢复演练」有三个记账方 —— 而每天刷新的那一份，值是写死的

- 定义：`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` `### 5.129`（2026-10-28）
- 注册工具：`scripts/restore_drill_audit.py`（只读审计，非探针）
- 合同测试：`tests/test_restore_drill_audit.py`（本锚存在性断言自 W-E3 起读本索引）

## §5.130 「模型常驻」有三个记账方 —— 而没有一个在判它

- 定义：`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` `### 5.130`（2026-10-28）
- 注册工具：`scripts/model_residency_audit.py`（只读审计，非探针）
- 合同测试：`tests/test_model_residency_audit.py`（本锚存在性断言自 W-E3 起读本索引）
