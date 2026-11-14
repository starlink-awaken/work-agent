# 织星落地筹备入口

本轮目标：从 mbp 复制 `work-agent` 到 mini，整合五份织星资料、建立可维护的 GitHub 交付路径、识别缺口，形成可执行计划，并准备新 Mac Studio。

本轮实物和运行结果见[交付回执](2026-10-19-DELIVERY.md)。

最近的 Studio 与 SwiftBar 现场状态见[2026-10-20核验](2026-10-20-STUDIO-SWIFTBAR-STATUS.md)、[Studio 模型与恢复迭代](2026-10-20-STUDIO-MODEL-ITERATION.md)、[三机互联与配置差距审计](2026-10-20-FLEET-CONNECTIVITY-AUDIT.md)和[SwiftBar 数据链交接](SWIFTBAR_C2_HANDOFF.md)；历史交付回执仍保留原观测时间，不由新状态覆盖。

外置卷角色收敛见[盘点与收敛方案](2026-11-10-FLEET-VOLUME-ROLE-INVENTORY.md)与[第 1 步实施账](2026-11-12-VOLUME-ROLE-CONVERGENCE-STEP1.md)—— ⚠ mini 的 2 TB 权重卷 2026-11-12 起离线（⚠ 2026-11-11 换机未跟随）；⚠ **2026-11-14 用户已裁决：盘已挪离 mini、后续直接挂给 Studio**（⚠ 116 G 唯一副本风险在挂上并校验前不解除 · ⚠ 挂上后按 UUID 认身份并迁台账条目）。第 1 步「按角色解析」已于 2026-11-14 全部收口（⚠ 见实施账 §9）。

后续范围已扩展到reports全部材料、本地与云端机器、配置、硬件及算力持续运维。从[持续落地计划](ITERATION_PLAN.md)、[报告目录](../reports/README.md)、[资产与观测机制](FLEET_OPERATIONS.md)继续；Studio日常使用见[工作站说明](STUDIO_WORKSTATION.md)。

## 基建分类与多中心服务全景

[基建分类体系与多中心服务全景](architecture/infrastructure-landscape/README.md)将现有能力整理为三类部署域、七类资源池和四组十五个中心，包含服务目录、权威矩阵、证据缺口与场景验收。跨平面先读哪一面、谁可以写，见[顺序契约](architecture/infrastructure-landscape/SEQUENCING.md)。本目录属于分类规划，不变更既有项目、正式工作状态、分域授权或部署权威；候选位置与历史记录不代表现网已建成或已验收。

## 阅读顺序

1. [资料版本与权威](../materials/README.md)：先明确什么是设计、样例和真实部署。
2. [现状与差距](2026-10-19-GAP-ANALYSIS.md)：含可复现的参考代码问题及需要现场核实的项目。
3. [全面实施计划](../.omo/plans/2026-10-19-landing-plan.md)：B0–B6 顺序、交付物、验收、回退与停止条件。
4. [Studio 配置说明](../ops/studio/README.md)：已部署软件、运行方式与恢复边界。
5. [GitHub 维护约定](GITHUB_MAINTENANCE.md)：候选工作包、Issue、PR、CI 和部署回执的关系。
6. [任务总表](../.omo/TASK_POOL.md) 与 [状态](../.omo/STATE.md)。
7. [存储分配建议](STORAGE_LAYOUT.md)：mini的三块物理盘、应用依赖与Studio迁移顺序。
8. [验收来源](ACCEPTANCE_REGISTRY.md)、[原生派工交接](OMO_EXECUTION_HANDOFF.md)与[旧fleet收敛](FLEET_CONVERGENCE_PLAN.md)：后续正式执行的缺口与落位顺序。
9. [被动运维摘要](OPS_REPORTING.md)：汇总已有回执，区分过期、维护、休眠与采集失败。
10. [主线来源复核](AUTHORITY_SOURCE_REVIEW.md)、[首批准入草案](NATIVE_TASK_ADMISSION.md)及[云维护批次](CLOUD_OPERATIONS.md)：当前Plan/ADR证据、三项具体输入和云端待核身份/费用。
11. [N2动作门禁候选](../ops/native-fleet/n2/README.md)、[N3离线候选](../ops/native-fleet/n3/README.md)及[读者合同](FLEET_CACHE_READER_PLAN.md)：离线实施、实际切换和活跃入口分开记录；历史N1不能单独用于部署。

12. [N4完整版本候选](../ops/native-fleet/n4/README.md)、[固定启动器与验收边界](../ops/native-fleet/launch/README.md)及[安装切换计划](NATIVE_FLEET_RELEASE_PLAN.md)：非活跃准备、启动依赖和真实周期切换分别验收。

13. [C2 Task1冻结快照](../ops/native-fleet/n4-c2/README.md)、[Task2A固定启动器](../ops/native-fleet/n4-c2/launch/README.md)、[端口和通知实施计划](../.omo/plans/2026-10-20-native-fleet-c2.md)及[固定启动与非活跃安装子计划](../.omo/plans/2026-10-20-native-fleet-c2-launch.md)：已审源码、固定安装与实际调度分别验收。Task1快照中的“Task2/3未实施”描述其归档阶段，当前状态以子计划为准；当前不发送通知、不切换旧周期。

14. [独立出口切换预案](WISP-CUTOVER.md)与[Ops Engine 运维说明](../scripts/ops_engine/README.md)：单位实验网出网路径的收口方案。
    **随身 WiFi 到货后先跑 `bash scripts/wisp-preflight.sh`（只读，一次列清全部前置与阻断项），切换后跑 `bash scripts/wisp-verify.sh` 确认出口真的收口。**
    §2.1 说明 `101.fw` 的 `policy_out: DROP` 是切换的硬前置：出向被封时换网关也没用。

15. [记忆组件普查台账](MEMORY-INVENTORY.md)、[记忆层只读探针](../scripts/memory_layer_probe.py)与[密钥暴露面扫描器](../scripts/memory_secret_scan.py)：
    记忆层的结构基线、摄入边界读数，以及两档密钥闸（Tier1 已登记指纹阻断 / Tier2 未登记形态报告）。
    **⚠️ 台账的体量数字不是 mini 的** —— 采样机未标注导致的引用错误已于 2026-10-22 在台账 §9 订正；
    用 `python3 scripts/memory_layer_probe.py --mode inventory` 复核本机实况，`--mode ingest` 看单位域/家庭域
    是否落在个人检索层覆盖范围内。
    **§8 记录 2026-10-22 的复核结论与四个「静默零」：全机 Tier1 约 1,933 处
    （活体 agent 会话与配置面 1,060 处 + 脱敏前副本 873 处）。**
    处置记录见 [施工总账](../tasks/PROGRESS.md)「记忆体系密钥暴露面」段。

## 项目归属

| 位置 | 职责 | 本轮边界 |
|---|---|---|
| `work-agent` | 舰队运维、配置、筹备、来源索引 | 本轮编辑与 GitHub 管理对象 |
| 既有 `Workspace/projects/omo` | 正式 Mesh/Broker、任务状态 | 先做版本与 owner 对账；后续在该仓治理流程中修复 |
| `Workspace/projects/omlxc` / `aetherforge` | 物理推理管理 / 逻辑模型网关 | Studio 作为受管推理节点接入，不新增业务网关 |
| `Project/home-agent` | Home Assistant 与家居集成 | 独立运行；本轮不改设备与自动化 |

任何“用户已采纳”“服务已切换”“备份可恢复”都需要对应实物或运行证据。旧 ROADMAP/PROGRESS 中的历史百分比仅用于定位待核项。
