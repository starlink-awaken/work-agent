# B0 执行提示

先读 `AGENTS.md`、`.omo/plans/2026-10-19-landing-plan.md` 的 B0 章节与 `docs/2026-10-19-GAP-ANALYSIS.md`。本文件是候选派工说明，不授予生产权限。

## 候选输入

- `WP-001`：核实v2.1/三年Plan/新方案权威与批准状态。前置：无；原验收锚点：A01, A02。
- `WP-002`：核实生产代码根/状态根/安装根/服务版本。前置：无；原验收锚点：A03, O01。
- `WP-003`：Workflow Mesh/Run/Claim/Lease 与双克隆权威核查。前置：无；原验收锚点：A04, A05, S09。
- `WP-004`：PEP/身份/敏感数据与Issue #4225授权冲突核查。前置：无；原验收锚点：A06, S01, S11。
- `WP-005`：模型网关三轨/物理模型与Provider真相及Langfuse盘点。前置：无；原验收锚点：M01, O09, O10。
- `WP-006`：Cockpit、North Star、Resident、真实价值与来源链审计。前置：无；原验收锚点：V01, V02, V07。
- `WP-007`：双工作台、Codex历史任务与配置同步边界核查。前置：无；原验收锚点：G01, R01。
- `HW-P0`：六台新购设备(UM870+5×Intel mini+Studio)P0只读验机与贴标。前置：无；原验收锚点：HW-A01, HW-A02, HW-A03。
- `SC-WP-001`：历史愿景与正式Objective/KR只读对照。前置：WP-001；原验收锚点：SCAT-CAT-01, SCAT-CAT-02, SCAT-CAT-03, SCAT-CAT-04。
- `SC-WP-002`：现有Scene/Journey全量查重、冻结核验与F01解析取证。前置：SC-WP-001；原验收锚点：SCAT-CAT-05, SCAT-CAT-06, SCAT-CAT-07, SCAT-CAT-08, HEAT-PARSE-01。
- `SC-WP-003`：153条场景痛点10+3人工校准与14日轻量日志启动。前置：SC-WP-001, SC-WP-002；原验收锚点：SCAT-USR-01, SCAT-USR-03, SCAT-USR-06, HEAT-DEMAND-01。
- `SC-WP-004`：37项语义能力与Native责任及MCP供应链映射。前置：SC-WP-002；原验收锚点：SCAT-CAP-01, SCAT-CAP-02, HEAT-SUPPLY-01。
- `WP-008`：合并全源证据与生成Principal决策队列。前置：WP-001, WP-002, WP-003, WP-004, WP-005, WP-006, WP-007, SC-WP-003, SC-WP-004, HW-P0；原验收锚点：A01, A02, A03, A04, A05, A06, R09。

## 执行合同

1. 先查重、核对真实部署状态；已存在硬件/服务先核验复用，不按标题重装。
2. 进入实际 owner 仓；遵守其 worktree、workflow、claim、paths及授权协议。
3. 冻结输入SHA、允许路径、预算和超时；缺前置保持hold。
4. 输出真实产物、正/负向检查和回退回执；缺 oracle 标 NOT_RUN，dry-run不写正式完成。
5. 正式任务状态仅由原生Broker迁移；本仓记录链接，人工裁决只接受真实人工输入。

## 交付记录格式

```json
{"candidate_ref":"WP-001","native_run_ref":null,"input_sha":null,"artifact_ref":null,"checks":[],"rollback_ref":null,"human_verdict":null,"status":"NOT_RUN"}
```

验证运行 `python3 scripts/project_check.py`；实现相关的原生验收按总计划的本wave门禁执行。没有真实执行回执不得填verified。
