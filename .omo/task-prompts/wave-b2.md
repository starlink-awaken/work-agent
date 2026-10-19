# B2 执行提示

先读 `AGENTS.md`、`.omo/plans/2026-10-19-landing-plan.md` 的 B2 章节与 `docs/2026-10-19-GAP-ANALYSIS.md`。本文件是候选派工说明，不授予生产权限。

## 候选输入

- `WP-201`：定义并由Principal签署首个非自建价值Golden Slice合同。前置：WP-008, SC-WP-003；原验收锚点：V05, V07, SCAT-USR-01。
- `SC-WP-005`：完成选中Golden Slice的正式Scene Card转换前置检查。前置：SC-WP-003, SC-WP-004, FIX-01；原验收锚点：SCAT-CAT-01, SCAT-CAT-08, SCAT-USR-01。
- `WP-202`：打通Signal→Mesh→Worker→Evidence端到端可回放执行链。前置：WP-102, WP-201, SC-WP-005；原验收锚点：V05, V06, SCAT-RUN-01, SCAT-RUN-02, SCAT-RUN-03。
- `SC-WP-007`：建立Outcome/HumanVerdict与净注意力账本只读投影适配。前置：SC-WP-005, WP-104；原验收锚点：SCAT-RUN-04, SCAT-RUN-05, SCAT-RUN-06, HEAT-ATTENTION-01。
- `SC-WP-009`：GS-RESEARCH (OPP-RES-001) 公开资料深度研究简报实证试点。前置：WP-202, SC-WP-006, SC-WP-007；原验收锚点：SCAT-RUN-01, SCAT-USR-01, HEAT-ATTENTION-01, HEAT-ATTENTION-02。
- `SC-WP-010`：GS-CODE (OPP-ENG-001) 自有非OMO项目Issue隔离修复试点。前置：WP-202, SC-WP-006, SC-WP-007；原验收锚点：SCAT-RUN-02, SCAT-SEC-01, HEAT-INDEP-01, HEAT-INDEP-02。
- `WP-203`：独立核验Golden Slice并采集Principal HumanVerdict与时间账。前置：SC-WP-009, SC-WP-010；原验收锚点：V07, V08, HEAT-ATTENTION-01, HEAT-ATTENTION-02, HEAT-ATTENTION-04。

## 执行合同

1. 先查重、核对真实部署状态；已存在硬件/服务先核验复用，不按标题重装。
2. 进入实际 owner 仓；遵守其 worktree、workflow、claim、paths及授权协议。
3. 冻结输入SHA、允许路径、预算和超时；缺前置保持hold。
4. 输出真实产物、正/负向检查和回退回执；缺 oracle 标 NOT_RUN，dry-run不写正式完成。
5. 正式任务状态仅由原生Broker迁移；本仓记录链接，人工裁决只接受真实人工输入。

## 交付记录格式

```json
{"candidate_ref":"WP-201","native_run_ref":null,"input_sha":null,"artifact_ref":null,"checks":[],"rollback_ref":null,"human_verdict":null,"status":"NOT_RUN"}
```

验证运行 `python3 scripts/project_check.py`；实现相关的原生验收按总计划的本wave门禁执行。没有真实执行回执不得填verified。
