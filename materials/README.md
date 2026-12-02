# 资料归档与使用

2026-11-07 新增家庭与单位执行包 v3（2026-11-06）；包原件及展开材料仅本地保留，38项文件摘要全部匹配；后续隔离副本的纯离线validator与42项夹具测试通过，未运行collector/Ansible/实机操作。该包补充具体部署与三线任务，保留原全景架构；用户随后确认双Studio已在单位、新主机未到、家庭Mini/HA暂不迁移。来源元数据见 `home-office-v3-source.json`；原六源清单继续冻结以保持已有准入草案摘要。当前整合与冲突裁决见[规划迭代](../docs/architecture/infrastructure-landscape/HOME_OFFICE_V3_INTEGRATION.md)，29项来源对照见[任务映射](../docs/architecture/infrastructure-landscape/HOME_OFFICE_V3_TASK_CROSSWALK.md)。

## 原件与派生物

`source-manifest.json` 记录原文件名、大小和 SHA-256。`originals/`、`extracted/`、`derived/` 均仅本地保留并被 Git 忽略，GitHub 只保存索引、审议和实施文件。三个 ZIP 分别解到 `extracted/v3.2.1/`、`extracted/v3.3/` 与 `extracted/v3.4/`，不相互覆盖。

| 来源 | 用途 | 本轮核验 |
|---|---|---|
| v3.2.1 人本价值与场景实证 ZIP | 完整战略、合同、31 WP、77 验收、场景与人本审议 | 149 个文件；147 个 manifest 记录哈希匹配 |
| v3.3 全景数字大脑与多 Agent ZIP | 61 项任务索引、舰队角色、编排与修复参考代码 | 285 个文件；283 个 manifest 记录哈希匹配 |
| v3.4 Goal 模式与 Harness ZIP | Goal Harness、31 任务包、C3 合同设计 | 297 个文件（含 `__pycache__`）；SHA 校验静态文件一致 |
| 人本价值反向审议 DOCX | 阅读补充，来源/排版与 Markdown 对照 | 已提取正文；不作为新执行合同 |
| 全量整合阅读 PDF | 跨章节通读 | 119 页，已提取文本 |
| 人本价值反向审议 PDF | 人本 F01–F10 审议 | 15 页，已提取文本 |

PDF/DOCX 的提取用于语义对照，不等于逐页版式审校；本轮不修改原件。

## 权威与冲突处理

1. 当前用户明确授权、既有仓库治理和已批准的原生合同优先。
2. v3.2.1 保留详细背景、工作包和候选验收；v3.3 提供任务依赖索引。v3.3 不能因版本较新就替代 v3.2.1 缺省掉的合同正文。
3. v3.3 将参考实现称作“已修复”、把演示输出写入完成账本，均不能作为现场结果。该包原有 `.omo-runtime` 共 61 条记录（13 `VERIFIED_PASS`、48 `DRY_RUN_READY`）全部只作历史样例。
4. 人本专册明确 HEAT 是候选研究；v3.3 称“硬测试”并给出 `<60%` 自动退役阈值，缺少人工批准和可比样本。本轮保留为提议，不自动激活、退役或扩大权限。
5. 不把 153 条机会自动转正式 Scene，不把生命周期 `ACTIVE` 当生产准入，不把任务图的硬件假设当实测资产。

## 建议精读锚点

- v3.2.1：`03-ARCHITECTURE/目标架构与组件契约.md`、`07-DELIVERY/分阶段实施路线图.md`、`16-HUMAN-VALUE-REVIEW/00-反向审议总论与优先级.md`。
- v3.2.1：`07-DELIVERY/workpacks.yaml`、`acceptance-tests.yaml`、`14-SCENARIO-DELIVERY/`，保留原编号。
- v3.3：`17-PANORAMA-TASK-MAP/master-task-map.json` 仅作为本仓候选计划导入源；原 `18-*`、`19-*` 代码保留为审计对象。
