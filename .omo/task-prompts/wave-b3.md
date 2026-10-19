# B3 执行提示

先读 `AGENTS.md`、`.omo/plans/2026-10-19-landing-plan.md` 的 B3 章节与 `docs/2026-10-19-GAP-ANALYSIS.md`。本文件是候选派工说明，不授予生产权限。

## 候选输入

- `WP-301`：Mac Studio M5 Max (64G/1T) 硬件验收与14B-32B本地隔离基准。前置：HW-P0, WP-008；原验收锚点：M01, M02, M03, M04, M09。
- `WP-302`：AetherForge逻辑别名、omlxc物理落位与Magpie额度Shadow收敛。前置：WP-005, WP-301；原验收锚点：M05, M06, HW-A12。
- `WP-303`：Studio主力推理分流(2路并发)与断网零静默云回退Canary试运行。前置：WP-301, WP-302, WP-101；原验收锚点：M07, M08, M10, HW-A21。
- `WP-304`：本地/云端/人工三路径吞吐、能耗与单位有效成果成本(TCO)独立评估。前置：WP-303, WP-203；原验收锚点：M09, M10, HEAT-ECON-01, HEAT-ECON-02, HEAT-ECON-03。
- `FIX-03`：实施70%产品价值轨/30%研究探索轨配额硬门禁与两周熔断器。前置：WP-304；原验收锚点：HEAT-ECON-02, HEAT-ECON-03, R09。

## 执行合同

1. 先查重、核对真实部署状态；已存在硬件/服务先核验复用，不按标题重装。
2. 进入实际 owner 仓；遵守其 worktree、workflow、claim、paths及授权协议。
3. 冻结输入SHA、允许路径、预算和超时；缺前置保持hold。
4. 输出真实产物、正/负向检查和回退回执；缺 oracle 标 NOT_RUN，dry-run不写正式完成。
5. 正式任务状态仅由原生Broker迁移；本仓记录链接，人工裁决只接受真实人工输入。

## 交付记录格式

```json
{"candidate_ref":"WP-301","native_run_ref":null,"input_sha":null,"artifact_ref":null,"checks":[],"rollback_ref":null,"human_verdict":null,"status":"NOT_RUN"}
```

验证运行 `python3 scripts/project_check.py`；实现相关的原生验收按总计划的本wave门禁执行。没有真实执行回执不得填verified。
