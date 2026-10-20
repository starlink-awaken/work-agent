# B4 执行提示

先读 `AGENTS.md`、`.omo/plans/2026-10-19-landing-plan.md` 的 B4 章节与 `docs/2026-10-19-GAP-ANALYSIS.md`。本文件是候选派工说明，不授予生产权限。

## 候选输入

- `HW-P3`：UM870安装Proxmox VE及创建code/browser隔离VM与私网防火墙。前置：HW-P0, WP-102；原验收锚点：HW-A07, HW-A08, HW-A14, HW-A15, HW-A19。
- `HW-P4`：向UM870沙盒VM派发可信代码与网页抓取任务并验收SSRF/重定向阻断。前置：HW-P3；原验收锚点：HW-A09, HW-A10, HW-A16。
- `HW-P5`：按serial=1滚动部署bot-02(资料)/bot-03(采集)/bot-04(测试)/bot-05(冷备)。前置：HW-P2, HW-P4；原验收锚点：HW-A06, HW-A18, HW-A20, HW-A30。
- `WP-401`：Codex/Claude/Multica标准TaskEnvelope适配与R3高危权限物理隔离。前置：WP-101, WP-102；原验收锚点：G01, G02, G03, G04。
- `WP-402`：多Worker独立Clone/WIP队列/Lease超时回收防踩踏机制。前置：WP-401, HW-P4；原验收锚点：G05, G06, S09, S10。
- `WP-403`：受限主动发现(Resident/bot-01)+提案去重+注意力预算(≤5条/日)节流。前置：WP-401, SC-WP-007；原验收锚点：G07, G08, G09, G10, HEAT-ATTENTION-03。
- `FIX-04`：落地MCP/Skills供应链六要素Manifest Diff锁死与热更新阻断器。前置：SC-WP-004, WP-401；原验收锚点：SCAT-SEC-07, SCAT-SEC-08, HEAT-SUPPLY-01, HEAT-SUPPLY-02, HEAT-SUPPLY-03。
- `FIX-05`：落地五维独立验证盲审管道(屏蔽Implementer自评+反事实探针注入)。前置：WP-402, SC-WP-010；原验收锚点：HEAT-INDEP-01, HEAT-INDEP-02, HEAT-INDEP-03。
- `WP-404`：多Agent五维独立验证Oracle与MCP供应链投毒/扩权对抗回归。前置：FIX-04, FIX-05, WP-403；原验收锚点：HEAT-SUPPLY-01, HEAT-SUPPLY-03, HEAT-INDEP-02。
- `SC-WP-011`：家庭纪实校订(OPP-WRIT-001)/亲子共读(OPP-FAM-001)手工优选对照实验。前置：SC-WP-005, SC-WP-006, WP-203；原验收锚点：SCAT-USR-02, SCAT-USR-04, HEAT-AGENCY-01, HEAT-AGENCY-02。
- `SC-WP-012`：个人日报提醒(OPP-LIFE-001)的干扰计时、Quiet Hours与一键暂停实验。前置：WP-403, SC-WP-007；原验收锚点：SCAT-OPS-01, SCAT-OPS-02, HEAT-ATTENTION-03。

## 执行合同

1. 先查重、核对真实部署状态；已存在硬件/服务先核验复用，不按标题重装。
2. 进入实际 owner 仓；遵守其 worktree、workflow、claim、paths及授权协议。
3. 冻结输入SHA、允许路径、预算和超时；缺前置保持hold。
4. 输出真实产物、正/负向检查和回退回执；缺 oracle 标 NOT_RUN，dry-run不写正式完成。
5. 正式任务状态仅由原生Broker迁移；本仓记录链接，人工裁决只接受真实人工输入。

## 交付记录格式

```json
{"candidate_ref":"HW-P3","native_run_ref":null,"input_sha":null,"artifact_ref":null,"checks":[],"rollback_ref":null,"human_verdict":null,"status":"NOT_RUN"}
```

验证运行 `python3 scripts/project_check.py`；实现相关的原生验收按总计划的本wave门禁执行。没有真实执行回执不得填verified。
