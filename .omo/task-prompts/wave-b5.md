# B5 执行提示

先读 `AGENTS.md`、`.omo/plans/2026-10-19-landing-plan.md` 的 B5 章节与 `docs/2026-10-19-GAP-ANALYSIS.md`。本文件是候选派工说明，不授予生产权限。

## 候选输入

- `WP-501`：全节点健康四分面(Node/Service/Data/Outcome)纳管与M4 mini韧性验证。前置：WP-104, HW-P5；原验收锚点：O01, O02, O03, O04, O05, O11, O12。
- `WP-502`：家庭M4 mini与单位128G MBP双工作台配置同步与跨端长任务续接。前置：WP-007, WP-102, WP-402；原验收锚点：O06, R01, R02。
- `WP-503`：小米NAS 8TB (15m DB快照)与P10 6TB脱机冷备一致性恢复演练。前置：WP-103, WP-501；原验收锚点：O07, O08, R03, R04, R05, R06, HW-A24。
- `WP-504`：MOS/GBrain 8态记忆生命周期、来源时效与多主体权限边界治理。前置：WP-104, SC-WP-006；原验收锚点：S07, S08, HEAT-MEMORY-01, HEAT-LIFE-01。
- `SC-WP-008`：Cockpit六维场景覆盖率(COV-D/V/O/S/R/H/U)只读钻取视图集成。前置：SC-WP-004, SC-WP-007, FIX-01；原验收锚点：SCAT-CAP-01, SCAT-RUN-04, SCAT-RUN-08。
- `FIX-06`：落地记忆秒级逻辑撤回、派生索引清理与Tombstone备份防复活机制。前置：WP-503, WP-504；原验收锚点：HEAT-MEMORY-02, HEAT-MEMORY-03, SCAT-SEC-02, SCAT-SEC-07。
- `FIX-07`：合成日志1k/10k/100k事件回放压测、增量Checkpoint与半行损坏隔离。前置：WP-102, WP-503；原验收锚点：S13, S14。
- `FIX-08`：落地三级Kill Switch、开放格式无密导出与可信受托人离线接管手册。前置：WP-502, WP-503；原验收锚点：HEAT-EXIT-01, HEAT-EXIT-02, SCAT-OPS-07。
- `HW-P6`：UM870冷备控制VM(vm-control-recovery)单主接管演练与HA独立性验证。前置：HW-P5, WP-503；原验收锚点：HW-A22, HW-A25, HW-A26, HW-A27。

## 执行合同

1. 先查重、核对真实部署状态；已存在硬件/服务先核验复用，不按标题重装。
2. 进入实际 owner 仓；遵守其 worktree、workflow、claim、paths及授权协议。
3. 冻结输入SHA、允许路径、预算和超时；缺前置保持hold。
4. 输出真实产物、正/负向检查和回退回执；缺 oracle 标 NOT_RUN，dry-run不写正式完成。
5. 正式任务状态仅由原生Broker迁移；本仓记录链接，人工裁决只接受真实人工输入。

## 交付记录格式

```json
{"candidate_ref":"WP-501","native_run_ref":null,"input_sha":null,"artifact_ref":null,"checks":[],"rollback_ref":null,"human_verdict":null,"status":"NOT_RUN"}
```

验证运行 `python3 scripts/project_check.py`；实现相关的原生验收按总计划的本wave门禁执行。没有真实执行回执不得填verified。
