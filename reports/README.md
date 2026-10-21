# reports 资料与证据入口

本目录保留设计原件、阅读副本、历史盘点和本地运行证据。原件不移动、不删除、不执行；索引只记录材料身份和审议范围，不授予操作、部署或发布权限。

## 分组导航

- [资料清单](CATALOG.md)：五份织星资料、新增家庭节点v3包及历史报告。
- [家庭侧点时盘点](HOME-INVENTORY-20261020.md)（2026-10-20 21:20 CST）与[仓库点时审计](REPO-SURVEY-20261020-1921.md)（2026-10-20 19:21 CST，含19:56补记）：保留主线历史证据；当前在线、运行及业务验收为 UNKNOWN，本次合流未重新连接现场。
- [项目现状核验](PROJECT-STATUS-20261021-1600.md)（2026-10-21 16:00 CST，HEAD `04e0567`；16:20 追加 v0.2 修复与验收）：仓库离线检查、单位实验网只读探活与 Ops Engine 运行态走查；含 VM101 出网被封根因复核、引擎 14 项缺陷清单、`docs/PROJECT_SUMMARY.md` 逐条核对，以及 v0.2 修复前后对照与 TCC 本地网络权限根因。
- [机器可读来源索引](source-catalog.json)：相对路径、类型、大小、SHA、与materials同摘要关系、审阅状态和scope。
- [版本与权威](../materials/README.md)：v3.2.1合同与v3.3候选代码关系。
- [审计报告](../docs/REPORTS_AUDIT_REVIEW.md)：覆盖、冲突、缺失验收和后续建议。
- [持续计划](../docs/ITERATION_PLAN.md)与[当前权威来源](../docs/AUTHORITY_SOURCE_REVIEW.md)：既有Plan/ADR关系和每批实际进展。
- [验收来源](../docs/ACCEPTANCE_REGISTRY.md)与[首批任务草案](../docs/NATIVE_TASK_ADMISSION.md)：来源/绑定/批准分开，未决项保留。
- [运维摘要](../docs/OPS_REPORTING.md)、[云维护](../docs/CLOUD_OPERATIONS.md)与[巡检候选补丁](../ops/native-fleet/README.md)：实际回执、离线候选及后续切换门槛。
- `local/`：ignored运行证据及`catalog-*.json`完整文件元数据快照；原始内容不进入公开索引。

[证据去向导航](../docs/OPS_REPORTING.md#证据去向导航)说明各家族由摘要还是阶段文档承接。catalog登记覆盖、语义消费覆盖与真实验收是三件事；未知家族保持未审议，不能因文件数量或检查通过提升状态。

## 可重复维护

在仓库根运行（Python 3.9+标准库，无联网依赖）：

```sh
python3 scripts/reports_catalog.py --refresh
python3 scripts/reports_catalog.py --check
```

从隔离worktree检查主树资料时使用：

```sh
python3 scripts/reports_catalog.py --reports-root /Users/xiamingxing/Project/work-agent/reports --materials-manifest /Users/xiamingxing/Project/work-agent/materials/source-manifest.json --refresh
python3 scripts/reports_catalog.py --reports-root /Users/xiamingxing/Project/work-agent/reports --materials-manifest /Users/xiamingxing/Project/work-agent/materials/source-manifest.json --check
```

输出始终位于脚本所属仓库，`--reports-root`只读。`--check`零写入；`--refresh`显式更新公开索引/导航并新建ignored私有快照，不改原件。私有目录强制权限700，新建私有清单使用排他创建且权限600。local只记录名称、大小、修改时间和分类，不读取或解析原始内容；计数排除工具自身生成的`catalog-*.json`，避免递归膨胀。

公开索引中的local数量和分类以其`observed_at`为快照。新增运行回执不使`--check`失败，须显式refresh更新快照；公开来源新增/大小或SHA变化、导航不一致会失败。已知摘要的`REVIEWED`仅表示列明scope的审阅；未知新增材料为`UNREVIEWED`，不能自动可信或授权。修改时间只证明文件元数据，不等于事件发生时间。凭据候选（如`.env*`、`.key`、`.pem`、`id_*`、秘密目录）仅按名称保守识别，不读取或哈希内容、不在公开索引列出详细名称；仅进入私有元数据及公开聚合计数。此规则不构成内容秘密扫描或“所有文件均无秘密”的保证；普通未知文档仍为`UNREVIEWED`。

## 事实与验收字段合同

| 字段 | 必须表达的事实 |
|---|---|
| source | 原始来源、主体与采集方式；原件/候选/历史回执分别说明 |
| observed_at | 实际观测UTC时间；缺失为null+UNKNOWN；不以文件mtime代替 |
| code_sha | 实际运行代码/安装pin；无运行证据时为null，不能只填当前checkout |
| scope | 目标主机/组件、配置或功能检查及明确边界 |
| evidence | 输入摘要、实际命令/退出码/oracle和产物引用；保护私密原文 |
| expiry | TTL或下次核验条件；无约定为null+UNKNOWN，不能永久绿灯 |
| outcome | NOT_RUN/UNKNOWN/FAILED/VERIFIED等及负例；人工采纳单独记录 |

当前本轮scope为**配置/功能**，不等于生产准入、真实业务采纳、全机恢复或持续价值。`final`、`pass`、`verify`文件名不得继承为当前事实。证据按时间、主机、安装SHA、scope及supersedes关系对账；冲突不静默覆盖。负结果、拒绝、未回复和未知必须保留；HTTP200、文件存在、复制完成或静态测试不能独立证明业务成功。

维护循环：新增资料→摘要去重→标未审阅→来源/冲突审议→绑定既有候选任务及验收→隔离实施→独立oracle→人工价值复盘。文档循环不证明常驻Agent或调度已经启动。

每轮交接须把成功、拒绝和失败的最小脱敏事实写回现有权威子计划，保留事件观察时间、输入/代码摘要、scope、未知及下一步；总导航只链接该阶段。文档更新时间和源码分发时间不延长历史观察的有效期，不为交接自动重采集。

## 跨主机副本

原件当前集中在mini；Studio等仅克隆Git的机器没有这些ignored原件。完整refresh/check应在有原件的主机或指定完整reports-root执行；其他主机/CI使用`python3 scripts/project_check.py`核对脱敏索引结构。refresh发现既有来源缺失时拒绝写入，防止无原件副本把七项索引静默缩成一项；资料归档/改名须先审议并更新来源关系。
