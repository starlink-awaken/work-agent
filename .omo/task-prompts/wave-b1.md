# B1 执行提示

先读 `AGENTS.md`、`.omo/plans/2026-10-19-landing-plan.md` 的 B1 章节与 `docs/2026-10-19-GAP-ANALYSIS.md`。本文件是候选派工说明，不授予生产权限。

## 候选输入

- `FIX-01`：落地唯一Canonical Scene Parser消除三脚本YAML解析分裂。前置：SC-WP-002, WP-008；原验收锚点：HEAT-PARSE-01, HEAT-PARSE-02, HEAT-PARSE-03, HEAT-PARSE-04, SCAT-CAT-08。
- `WP-101`：修复授权Fence冲突(#4225)与升级HMAC/Ed25519能力签名。前置：WP-004, WP-008；原验收锚点：S01, S02, S03, S04, S11, S12。
- `WP-102`：落地跨主机唯一Writer Broker协议与Lease Epoch屏障。前置：WP-003, WP-101；原验收锚点：S05, S06, S09, S10。
- `WP-103`：固定Dev/Prod Code/State/Install三根物理隔离与launchd对齐。前置：WP-002, WP-008；原验收锚点：A03, O01, O02。
- `WP-104`：建立业务源新鲜度(observed_at/TTL)与STALE/UNPROVABLE投影。前置：WP-006, FIX-01；原验收锚点：V01, V02, V03, V04, SCAT-RUN-04。
- `SC-WP-006`：Scene级数据域与六级敏感度PEP映射拦截与跨域/历史冻结负例回归。前置：SC-WP-002, WP-101；原验收锚点：SCAT-SEC-01, SCAT-SEC-02, SCAT-SEC-03, SCAT-SEC-04, HEAT-LIFE-02。
- `FIX-02`：隔离或停用过期Langfuse v2镜像并切换轻量OTEL/Prometheus。前置：WP-005, WP-008；原验收锚点：O09, O10。
- `HW-P1`：首台Intel mini (bot-01) 安装Debian 13无头基线与独立身份。前置：HW-P0, WP-008；原验收锚点：HW-A04, HW-A05, HW-A06。
- `HW-P2`：bot-01接入control-01跑通首个无副作用文本任务与超时取消。前置：HW-P1, WP-102；原验收锚点：HW-A11, HW-A13, HW-A17。

## 执行合同

1. 先查重、核对真实部署状态；已存在硬件/服务先核验复用，不按标题重装。
2. 进入实际 owner 仓；遵守其 worktree、workflow、claim、paths及授权协议。
3. 冻结输入SHA、允许路径、预算和超时；缺前置保持hold。
4. 输出真实产物、正/负向检查和回退回执；缺 oracle 标 NOT_RUN，dry-run不写正式完成。
5. 正式任务状态仅由原生Broker迁移；本仓记录链接，人工裁决只接受真实人工输入。

## 交付记录格式

```json
{"candidate_ref":"FIX-01","native_run_ref":null,"input_sha":null,"artifact_ref":null,"checks":[],"rollback_ref":null,"human_verdict":null,"status":"NOT_RUN"}
```

验证运行 `python3 scripts/project_check.py`；实现相关的原生验收按总计划的本wave门禁执行。没有真实执行回执不得填verified。
