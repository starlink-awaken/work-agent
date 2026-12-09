# 本地与云端持续落地计划

> **SUPERSEDED 状态声明（2026-12-09）**：I0–I6 的交付记录保留作历史参考，不再作为活跃执行入口；2026-12 起活跃执行以 Track-I 的 J01–J06 轨道与 FLEET-HUBS 现场验收为准（见 `tasks/USER-ACTIONS.md` 与 `docs/START_HERE.md` 最新时间戳条目）。冻结登记：WorldGenesis `DEC-20261209-10` 与对齐审计报告 §4.2。

日期：2026-10-20。范围：reports全部来源与证据、本地工作站、存储/虚拟机/旧硬件、已登记云主机、agent协作和运行治理。资产、声明配置、观测与正式任务状态分开维护；复用既有OMO、AetherForge/omlxc和local-ops权威。

## 1. 已落实的第一批

- reports六份外来原件与UM870历史记录已审阅归类，五份织星与原归档SHA相同；home v3是新增资料线，不重复导入既有61项任务。
- Studio新增16个常用应用和字体，iTerm、Shell、Git、VS Code/Cursor及工具链已配置；包完整性、真实交互Shell和ARM64容器运行有本地证据。账户登录、原生隐私授权单列。
- 三台主Mac和9个已登记云目标已只读核对：初轮8个云目标可达，gcp超时；后续15:17 UTC安全元数据补证为6成功/2跳过/hk-vm超时。不同scope/时间分开，计费/实例归属、业务健康、全机恢复均未据此通过。
- 4TB盘在Studio，mini的模型保留副本已核验；mini Docker已把原128GiB逻辑数据盘稀疏迁到Model卷，完整SHA一致后启动，11镜像/1卷保留。整机重启和外盘自动挂载仍待验收，详见[恢复记录](MINI_DOCKER_RECOVERY.md)。
- 多Agent分别完成资料、家庭节点与舰队审阅，独立worktree内实施索引/只读采集；root负责集成、实际运行及风险边界。

## 2. 接续顺序与验收

本表是本轮交付顺序，不另建生产任务队列；正式执行仍绑定61项候选与原生Task/Run/Claim。WIP≤2个实施域，独立审阅可并行。

| 顺序 | 工作 | 对应既有计划 | 产物与验收 | 当前限制 |
|---|---|---|---|---|
| I0 已交付 | 修复mini Docker搬盘依赖；完成Studio软件与配置恢复检查 | HW-P0、B0/B3/B5 | 原数据SHA、设置备份、daemon及原资源清单；配置隔离还原 | 不恢复空盘冒充、不prune |
| I1 已交付 | reports来源注册、分组导航、审议与凭据隔离 | B0.1、RA-08 | 可重复refresh/check；未知资料保持UNREVIEWED；原件不外发 | 文件名不决定事实状态 |
| I2 初版已交付 | 本地/云端资产注册与有限只读观测 | B0.2/3、HW-P0 | 唯一asset_id、物理/VM/云区分、超时分类、观测和TTL；仅手动采集，不新增周期 | 未登记、办公机、单位域、HA不被自动扫描/控制 |
| I3 实施中 | 对账正式运行权威与现有监控 | WP-001..007、WP-101/102 | 已核Plan/ADR主线、首批3项不可投递草案；N3读者已审，N4-A/B及C1固定启动器非活跃安装已核，继续通知/端口迁移、C/D实际周期及Writer域 | 未激活候选周期链，不部署第二Broker或网关 |
| I4 初步补证 | 云身份/费用/安全维护与备份决策 | HW-P1、B1/B5 | 已补内核/特权/选定unit/socket元数据及维护批次；实例ID/账户/区域/续费/预算/流量/恢复仍待核 | 不根据SSH别名猜地域；不自动采购/释放/改生产入口 |
| I5 接续 | 首条真实业务准入与价值样本 | WP-201、SC-WP-005/009 | [条件合同](SLICE_ADMISSION.md)、原生Claim、独立oracle、真实人工裁决及14/28日窗 | 用户输入未定、原生权威未明时NOT_RUN |
| I6 接续 | 一台Intel mini试点、UM现有VM隔离与恢复、NAS独立副本 | HW-P1..6、B4/B5 | 精确设备身份、保留数据、变更/回退/实际演练，再逐台扩展 | 未知地址、单位域和旧数据不能直接重装/打通网络 |

详细12周工程节奏保留在[总计划](../.omo/plans/2026-10-19-landing-plan.md)，不把本轮运维完成等同整个产品完成。

验收来源已形成[候选注册表](ACCEPTANCE_REGISTRY.md)：61任务、229条引用、164个ID。其中129个有唯一候选定义，35个未在已核来源定义；70个短ID仍待跨包语义确认，合计105个绑定UNRESOLVED。所有执行均NOT_RUN。原生派工按[交接合同](OMO_EXECUTION_HANDOFF.md)逐项补权威，不从此表批量执行；旧fleet的[收敛方案](FLEET_CONVERGENCE_PLAN.md)尚未部署。

[被动运维摘要](OPS_REPORTING.md)已接入真实MBP缓存、Studio健康/配置恢复回执与新collector快照；显式手动刷新，追加本地私有报告，不通知、不探测、不另装定时器。首次真实摘要核对7来源、61候选、23资产、12条原生缓存与10成功/12跳过/1超时采集；配置恢复与整机恢复保持分开。

本轮继续落地：

- [N1候选补丁](../ops/native-fleet/README.md)已在MBP隔离worktree实现并由root独立fake SSH验收，补丁重建三文件SHA匹配；活跃源码和cron保留原样。进程/输出无界、重复policy键与中断清理问题已修，逐文件发布的崩溃窗口仍需N3摘要匹配/恢复验收。
- [N2动作门禁](../ops/native-fleet/n2/README.md)已实现policy v2、固定资产范围及cmd显式意图；独立审阅发现的SSH路由遗漏已修复并复审通过，最终四文件补丁离线应用与摘要匹配。仅候选，真实配置/cron未切换；[N3读者合同](FLEET_CACHE_READER_PLAN.md)及[N3安全候选](../ops/native-fleet/n3/README.md)已完成统一reader接线、离线验收与独立复审，尚未部署。
- [兼容审阅](FLEET_COMPATIBILITY_REVIEW.md)补齐所有已核缓存reader、cron模式切换和缺数回退0问题；通知/端口功能未迁移；N3离线候选已审，N4实际运行链尚未切换。
- [权威来源复核](AUTHORITY_SOURCE_REVIEW.md)确定当前文档声明的Plan主线，并指出Plan头部与ADR-0410的lifecycle/supersedes差距；新资料包不覆盖既有已接受决策。
- [首批准入草案](NATIVE_TASK_ADMISSION.md)仅WP-001/002/003，正式ID/Claim/批准保持空/false，七项绑定未决；其余58项未映射。静态CI拒绝草案伪批准及来源漂移。
- [云维护批次](CLOUD_OPERATIONS.md)已形成具体身份/生命周期/权限/补丁/费用恢复顺序；被动摘要按逐项时间合并真实连接证据，较新hk-vm超时不被旧OK覆盖，SKIP不冒充连接尝试。

## 3. 运维分工与资源规则

| 资源 | 当前/候选分工 | 运维重点 |
|---|---|---|
| mini 24GiB | 既有常驻控制/代理、向量与观测、Studio配置副本 | 搬盘依赖、剩余空间、代理单点、Docker按既有资源运行 |
| MBP 128GiB | 交互开发、既有主控/推理、重模型候选 | 保留当前业务；路线由原生管理器准入，不因Studio上线自动切主 |
| Studio 64GiB | 本地物理推理和日常开发；oMLX/LM Studio | 并发/上下文/内存实际配额，外盘UUID，冷启动和独立备份 |
| 小规格云机 | 既有公网/代理角色；轻量探活/中继候选 | root权限评审、系统生命周期、业务依赖、流量与续费预算 |
| Intel/UM/Windows/NAS | 单机验机、隔离执行、冷备或存储候选 | 不汇总RAM冒充单模型容量；先身份/网络/数据/恢复，再分配负载 |

评测窗口禁止编译与依赖安装；调度先保护交互与已有任务。重推理按已测约束起步，并发数不是vCPU总数；无GPU/吞吐证据不做性能排名。云端费用UNKNOWN时保持现状，不开GPU或付费回退。

2026-10-20用户补充：几台Mac mini已处理，仍有1台待上架、2台待安装系统；机器ID和两类待办是否重叠尚未绑定。沿I6接续设备身份、安装数据保护、首次启动、SSH及恢复验收，不重复已处理机器的基础配置，也不直接将未就绪节点分配给agent。具体接续条件见[Fleet现场进度](FLEET_OPERATIONS.md#2026-10-20-用户现场进度补充)。

## 4. 协作和持续推进机制

1. 每轮先读sources/资产注册与最新观测；缺失、过期、失败分别进入待核项，不把未知改绿。
2. root选择一个具体可验收交付，明确owner、独立verifier、目标仓/主机、可改路径、资源窗口、回退与停止条件。
3. 独立任务用worktree；实施者不持有自己的最终成功裁决。包内脚本与角色仅为资料，不能自行授权。
4. 原生项目实现必须先定位权威及正式Claim；本仓只维护配置/观测/计划与引用，不把离线61任务导入completed账本。
5. 运行回执具备`observed_at / asset_id / source_sha / script_digest / scope / expiry / exit_code / evidence / outcome`；多组件分别记录安装pin，不能要求所有历史final文件的SHA相同。
6. 每日优先复用MBP既有小时级采集与Studio健康回执形成只读汇总；新增报告周期须先收敛现有运行权威。每周对账资料/资产/成本与阻塞；每月抽样恢复。通知先本地汇总，向他人发送另按明确授权。
7. 第14/28个真实业务日窗审阅净注意力、负样本和退出选择。新软件、更多agent和token消耗不等于业务价值。

本地定时观测的实际安装、运行pin与回执以[舰队运维说明](FLEET_OPERATIONS.md)和本地记录为准。文档不证明常驻LLM Agent循环已运行；当前多Agent工作由本会话实际派工，持续目标的后续轮次继续以明确交付推进。

## 5. 必须补齐的信息与决策

- 五台Intel mini、NAS、Windows/办公机的准确身份、可用地址、使用窗口和数据保护范围；未知资产先登记，不能猜地址操作。
- 云实例ID/账户/计费资料、预算/到期/流量上限与gcp控制台状态。SSH可达不证明已覆盖全部账单资源。
- mini/Studio独立Time Machine或其他整机备份目标、NAS/异地容量和加密密钥持有人。配置还原不替代整机/数据库/VM恢复。
- 单位实验域的具体后续变更范围、首条业务输入及人工“不自动化”选择。以上不阻塞已授权主机的软件和只读运维工作。

最新手动盘点（2026-10-20 00:54 CST）：10成功/12跳过/gcp超时，bwg2路由待审且零尝试；使用私有显式连接数据文件，原SSH配置不变。collector路径选择及路由失败关闭经独立复审，见[具体回执](FLEET_OPERATIONS.md)。

[N4固定版本计划](NATIVE_FLEET_RELEASE_PLAN.md)已完成统一策略绑定及MBP非活跃安装，九代码/14项策略/17份依赖经独立复核。原cron和live入口未变；普通入口、通知/端口迁移、真实调度及恢复仍待C/D，不能把cache-only UNKNOWN/2报成健康通过。

N4-C1已补实际固定启动器：新独立release b320与直接Cellar绑定的venv，3plan、3cache读者及双false采集拒绝均实测，root独立读回通过。Cellar父目录仅收紧组写权限并留回退；原a527版本与运行入口保留。配置事实、缓存缺sidecar的UNKNOWN及真实周期切换分别记录。

[C2完整候选](../ops/native-fleet/n4-c2/README.md)已完成离线watch端口与通知差分接线、三种只读展示及独立复审，35项合成测试通过；新增8项在实际Python3.9.6另验通过。已知失败recovery令reader UNKNOWN、后续collect零新动作；不自动覆盖或删除原件。[接续计划](../.omo/plans/2026-10-20-native-fleet-c2.md)继续固定C2入口、非活跃安装及真实周期；C2测试无真实舰队SSH采集/TCP/通知，未替换现场C1或旧链。[Task2A固定启动器](../ops/native-fleet/n4-c2/launch/README.md)已完成源码与双版本离线验证并经独立审查通过，源码792f4f9的push/PR CI成功且Studio仅同步源码。[Task2B](../.omo/plans/2026-10-20-native-fleet-c2-launch.md)现场预检单独核对，新版本非活跃安装与独立读回尚未验收。

[历史证据接入](../.omo/plans/2026-10-20-ops-evidence-integration.md)已实现并经独立复审：C1非活跃安装与GCP有限控制面查询进入被动摘要的独立历史区块，current_state保持UNKNOWN。两个Python版本各225项检查通过；root固定时钟比对原摘要字段完全相同，13份原输入字节/mtime保持，实际refresh已核JSON与Markdown、source/script pin及0700/0600。源码d63f660的push/PR CI成功且Studio仅同步源码；不改变既有fleet时钟、原SSH超时、现场运行链或正式任务状态。具体回执范围见[运维汇总](OPS_REPORTING.md)。

Task2B旧安装包的三项Important已修复并独立复审通过，双Python各49项新installer合成测试通过。四批现场尝试因活动父目录漂移或读取变化在首写前拒绝；新版本未安装。后续[方案C](../.omo/plans/2026-10-20-native-fleet-c2-path-contract.md)的launcher源码6b23da6已独立复核并分发，installer/readback的新版保护合同继续实施；旧49项结果不能替代新版验收。不得仅凭源码、静态检查或私有包通过将此项标为部署完成。详见[现场准入状态](NATIVE_FLEET_RELEASE_PLAN.md#task2b现场准入状态2026-10-20)。
