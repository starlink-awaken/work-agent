# B6 执行提示

先读 `AGENTS.md`、`.omo/plans/2026-10-19-landing-plan.md` 的 B6 章节与 `docs/2026-10-19-GAP-ANALYSIS.md`。本文件是候选派工说明，不授予生产权限。

## 候选输入

- `WP-601`：滚动28天真实业务价值归因(COV-H/U)、净注意力账与TCO总复盘。前置：WP-203, WP-304, WP-501, SC-WP-011, SC-WP-012；原验收锚点：V07, V08, R07, R08。
- `SC-WP-013`：试运行场景CONTINUE/REDESIGN/DOWNSHIFT/PAUSE/RETIRE五态裁决。前置：SC-WP-008, WP-601；原验收锚点：SCAT-OPS-01, SCAT-OPS-06, HEAT-ATTENTION-04。
- `WP-602`：冗余Gateway/僵尸Agent/未用MCP/过时Dashboard退役清理提案。前置：WP-601, SC-WP-013；原验收锚点：R09, R10。
- `HW-P7`：异构算力池真实负载水位、电耗噪音与并发配额终审定型。前置：HW-P6, WP-304；原验收锚点：HW-A28, HW-A29, HEAT-ECON-01。
- `WP-603`：全链权限/故障恢复/状态真相/人本体验独立总审议。前置：WP-503, WP-602, FIX-06, FIX-07, FIX-08, HW-P7；原验收锚点：GATE-A, GATE-B, GATE-C, GATE-D, GATE-E。
- `SC-WP-014`：第二业务领域复用同一控制链验证与场景组合正式准入审计。前置：SC-WP-013, WP-603；原验收锚点：SCAT-CAT-08, SCAT-RUN-08, SCAT-OPS-07。
- `WP-604`：Principal签署正式基线接受回执、锁定Root Pin与可撤回归档。前置：WP-603, SC-WP-014；原验收锚点：GATE-FINAL。

## 执行合同

1. 先查重、核对真实部署状态；已存在硬件/服务先核验复用，不按标题重装。
2. 进入实际 owner 仓；遵守其 worktree、workflow、claim、paths及授权协议。
3. 冻结输入SHA、允许路径、预算和超时；缺前置保持hold。
4. 输出真实产物、正/负向检查和回退回执；缺 oracle 标 NOT_RUN，dry-run不写正式完成。
5. 正式任务状态仅由原生Broker迁移；本仓记录链接，人工裁决只接受真实人工输入。

## 交付记录格式

```json
{"candidate_ref":"WP-601","native_run_ref":null,"input_sha":null,"artifact_ref":null,"checks":[],"rollback_ref":null,"human_verdict":null,"status":"NOT_RUN"}
```

验证运行 `python3 scripts/project_check.py`；实现相关的原生验收按总计划的本wave门禁执行。没有真实执行回执不得填verified。
