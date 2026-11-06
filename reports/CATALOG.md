# reports 资料导航

本页由 `scripts/reports_catalog.py --refresh` 生成。原件仅本地保存，索引不授予执行权限。

## 设计、阅读材料与历史盘点

| 文件 | 类型 | 审阅状态 | 适用范围 |
|---|---|---|---|
| `FLEET-DEEP-CHECK-20261025.md` | document | REVIEWED | 2026-10-25 CST全舰队只读深度检查快照（仓库/本机/探针/对机）；仅只读取证，未授予任何变更 |
| `HOME-INVENTORY-20261020.md` | document | REVIEWED | 2026-10-20 21:20 CST家庭侧点时盘点；仅审阅历史文档来源和范围，当前在线/隔离/业务状态UNKNOWN，未重新连接现场 |
| `OMLXC-DEAD-REFS-20261024.md` | document | REVIEWED | 2026-10-24 CST只读证据：mini omlxc config.toml 三处死引用与 MBP state.db 请求账失血点（1090 次 no_candidate）；仅离线探针与 SSH 只读取数，未动任何配置，当前生产状态UNKNOWN |
| `PROJECT-STATUS-20261021-1600.md` | document | REVIEWED | 2026-10-21 16:20 CST项目现状核验、Ops Engine v0.2修复验收与2026-10-22第二层出网阻断发现；仅覆盖仓库离线检查、单位实验网只读探活与引擎运行态读数，当前业务与生产状态UNKNOWN，未授予现场变更或生产验收权限 |
| `REPO-SURVEY-20261020-1921.md` | document | REVIEWED | 2026-10-20 19:21 CST仓库点时审计及19:56处置补记；仅历史缺陷与整改来源，当前运行状态UNKNOWN，不授予历史改写或现场操作权限 |
| `UM870_AUDIT.md` | document | REVIEWED | UM870历史盘点报告；当前设备状态未重新现场验证 |
| `evidence/mutation-harness-s588-s06.log` | runtime_log | UNREVIEWED | 未知新增来源，仅建立索引；未审阅、未授权、未证明可信 |
| `evidence/pr55-full-tests.log` | runtime_log | UNREVIEWED | 未知新增来源，仅建立索引；未审阅、未授权、未证明可信 |
| `evidence/pr55-plan-probe.log` | runtime_log | UNREVIEWED | 未知新增来源，仅建立索引；未审阅、未授权、未证明可信 |
| `evidence/section-598/README.md` | document | UNREVIEWED | 未知新增来源，仅建立索引；未审阅、未授权、未证明可信 |
| `evidence/section-598/compute_capability_after_fix.tsv` | unknown | UNREVIEWED | 未知新增来源，仅建立索引；未审阅、未授权、未证明可信 |
| `evidence/section-598/opt-in-results.tsv` | unknown | UNREVIEWED | 未知新增来源，仅建立索引；未审阅、未授权、未证明可信 |
| `home-agent-plan-v3.zip` | archive | REVIEWED | 家庭节点v3规划包索引与摘要审议；不是部署授权 |
| `织星OMOStation_v3.2.1_人本价值与场景实证强化全量包_副本.zip` | archive | REVIEWED | 织星v3.2.1候选设计包；内容审议非生产验收 |
| `织星OMOStation_v3.3_全景数字大脑与多Agent一键协同全量包.zip` | archive | REVIEWED | 织星v3.3候选设计和参考实现；未授执行权威 |
| `织星v3.2.1_人本价值反向审议专册.docx` | reading_docx | REVIEWED | 人本专册正文审议；未逐页版式验收 |
| `织星v3.2.1_人本价值反向审议专册.pdf` | reading_pdf | REVIEWED | 人本PDF沿既有文本副本语义审议；未逐页视觉验收 |
| `织星v3.2.1_全量整合阅读总册.pdf` | reading_pdf | REVIEWED | 全量PDF沿既有文本副本语义审议；未逐页视觉验收 |

## 本地运行证据

快照时间：`2026-11-06T13:46:26.457232+00:00`；原始证据 **138** 份。
数量属于此快照；后续新增证据不会自动继承已审阅或通过状态。文件级私有清单位于 ignored 的 `reports/local/catalog-*.json`。
此页不披露原始证据名称、内容或主机配置。当前验收范围为配置/功能，生产准入和业务采纳须独立证据。

## 审议与维护

- 入口与字段合同见 [README.md](README.md)。
- 版本冲突与原件权威见 [materials/README.md](../materials/README.md)。
- 本轮审计见 [REPORTS_AUDIT_REVIEW.md](../docs/REPORTS_AUDIT_REVIEW.md)。
- `REVIEWED` 只绑定已审阅的SHA与scope；新增/改写内容必须为 `UNREVIEWED`。
- `final`、`pass`、`verify` 文件名不能证明当前事实；未提供时间、版本、范围或oracle时保留未知。
