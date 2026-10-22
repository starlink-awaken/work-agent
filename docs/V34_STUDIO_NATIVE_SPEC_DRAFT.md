---
schema_version: specification/v1
spec_version: 0.1.0
title: Studio 原生容量与受控推理接线草稿
bet_id: null
status: draft
lifecycle: proposal
owner: governance-team
last-reviewed: 2026-10-21
---

# Studio 原生容量与受控推理接线 Spec 草稿

**仅供 root 审阅及真实用户接受。** 本文不是 accepted Spec、BET、工作包绑定、部署或推理许可；不写接受记录、ledger 或 authority。原 Goal02 是需求输入，不能由其任务接受推导本源码 Spec 已获接受。本轮只读源与既有证据、只新写本文件；未运行 HTTP、模型、测试、CLI、Native 或配置读取。

路径：W=`/Users/xiamingxing/Project/.worktrees/work-agent-v34-20261020`；O=`/Users/xiamingxing/Workspace/projects/omlxc`；A=`/Users/xiamingxing/Workspace/projects/aetherforge`；G 为文末固定的原 Goal02 文件。

## 1. 目标、范围与设计选择

在既有 AF → OmlxcClient → production omlxcd → Studio oMLX 路径补齐两模型、同模型两路的受管容量、资源准入与真实执行落位证明。仅限 `ai-infer-01` 及未来经正式绑定的一个 Studio backend、两个物理模型/placement；不复制 placement 凑两路，不另起网关、临时 daemon、资源准入库或客户端授权快照。

选择在现有 schema/composition/CapacityCoordinator 增加指定 ID 覆盖，并在既有 AF 服务端增加默认关闭的窄试运行入口。仅调 uniform 构造参数会改变其它节点默认；客户端 Semaphore 与 WP301 临时路由均不能证明受管全局容量，故不采用。复用已有 MemoryAdmissionPolicy，不重新实现另一套资源策略。

本 Spec 是 Goal02 轨道 A 的最小源码接线及完整 Studio 验收出口。原 Goal02 的 Studio 硬件/磁盘基线、另外三台（bot-01、bot-02、UM870）及全 fleet/P0、单位隔离、PVE/两 guest 网络和工具验收各保留独立出口；本 Spec 通过也不宣布这些工作或整个 Goal02 完成。原 WP301/HW-P0/WP008 依赖不得自行删除。

## 2. 输入事实与当前 missing

| 项目 | 已有证据及边界 | 尚缺的实施前输入/出口 |
|---|---|---|
| 运行 AF | wave15 `af-compute-user-context/receipt.json` 在 2026-10-21T01:56:38Z 观察既有 AF `legacy / omlxc unavailable` | 历史观测不续 TTL；需实际部署源/进程、有效模式和正常 UDS 的 fresh 绑定 |
| 模型文件 | wave5 `studio-models-final-integrity/ACTUAL-RESULT.md`：14B/32B 共26件完整性历史通过 | 不等于当前加载/推理；部署前限定漂移核对、两物理模型ID与placement绑定 |
| 服务与资源 | wave16 `studio-managed-readonly-candidate/PLAN.md` 设计只读job/listener、free/swap等，不能当实际采集结果 | 真实 Studio 身份/监听/peer/允许面、操作者独占评测窗口、目标资源样本及已加载状态；listener/IP不能代替peer授权 |
| 原生准入 | wave15 `studio-native-benchmark-readonly-gap/REPORT.md` 记录 HW-P0/WP008/正式绑定缺口 | 真实接受本 Spec；官方 claim/admission、精确源码写面、Harness与IV、部署决定；或正式受理窄试验范围，原工作包继续未完成 |
| 端点认证 | composition 未向 OmlxAppAdapter 传 backend credential_ref，属于条件缺口 | 若端点需认证，复用既有安全引用的正式路径；不读/打印token、不为接入裸开后端 |

## 3. 原生合同与最小源写面

| 精确源位置 | 当前事实 | 本 Spec 要求 |
|---|---|---|
| O `src/omlxc/config/schema.py:142,165,238,275,310`；`config/loading.py:28`；`config/io.py:73` | 已有node/backend/model/placement及schema验证、私有配置原子写 | 新受管容量项必须绑定 node_id、backend_id、两个 placement_ids，验证引用一致、唯一且正整数≤2；省略时保持原默认。仅匹配这组ID生效，未知ID/跨node引用/重复覆盖拒绝。队列上限在原目标6–8内固定（本草稿建议6），有界等待/到期拒绝；最终字面配置须随实施包审阅，当前不生成配置 |
| O `dataplane/capacity.py:14–70`；`daemon/composition.py:1413–1423` | uniform global8/node4/backend4、placement默认1；placement先获取导致同模型串行 | 在现有coordinator内解析ID覆盖；指定Studio node、backend、任一目标placement各≤2，两个placement合计也≤2。保其它ID和global默认；不能仅改planner宣称槽数。所有完成/失败/取消路径释放实际borrower，排队过期不进入解码 |
| O `autonomy/runtime.py:18–74`；`daemon/composition.py:531–545,1258–1298,1370` | MemoryAdmissionPolicy已有60秒TTL/8GiB安全余量；catalog现只比声明容量；默认memory_probe采controller本机并含inactive估算 | 复用policy，并把Studio身份绑定的真实资源样本用于目标请求/必要load准入。总64GB、声明size、controller内存都不能当远端余量；不沿用free+inactive公式 |
| O `daemon/composition.py:374–513,1614`；`adapters/tailscale.py:324,398`；`adapters/omlx_app.py:254,369` | production探测负责fresh/authorized/available/loaded，初始为false；adapter发现会用三条状态接口 | 保留真实授权/探测链，禁止手工authorized/memory_admitted=true。按已审0.6.4状态合同收敛必要读面；未闭合的`/api/status`不能借普通state probe暗中调用 |
| A `packages/gateway/src/llm_gateway/gateway.py:506,1162–1250`；`openai_proxy.py:735,1597`；`omlxc_client.py:127,330` | active/local才实发omlxc；shadow只规划后legacy执行；hybrid可fallback | 同一AF认证入口内server-side默认关闭试运行，仅放行已接受scope的两模型/Studio placement、请求数和时间预算；到期关闭。客户端不能自声明active/绕scope，AF生产默认保持部署前实际模式；未命中试验的正常请求行为不改 |
| O `dataplane/telemetry.py:38–54,73`；`dataplane/orchestrator.py:695–751`；A `openai_proxy.py:845–893` | 现存route audit是选路记录，SSE未传真实placement/backend；终态metric与route plan不能单独证明物理执行 | 优先复用现有storage/telemetry，以request_id关联真实adapter执行开始/终态、backend/node/placement与部署/config版本。缺字段时在同入口补最小无内容proof投影；事前plan、alias、HTTP200或客户端自填字段均不算执行证明 |

### 资源采样口径与失效处理

- 目标样本必须含Studio身份、采集UTC及单调时钟年龄；跨机不能直接相减两机monotonic。由受管采集到接收的可证明年龄上界≤60秒，未知/未来时间/迟到/身份漂移均拒绝；进入每个测量批前重新核准，队列等待超TTL须重新准入。
- 优先取得口径可解释的实际可用资源；若只取得 `free_bytes`，允许以它作为**保守下界**进行策略判定，必须保留 `measurement_kind=free_bytes_lower_bound` 语义，按bytes/2^30转换GiB，并明确不是OS available。不得free+inactive或总内存硬凑available。policy内部字段名不改变其来源语义；若下界不足则拒绝，不自动降低余量。
- 复用8GiB安全余量及≤60秒TTL；模型/上下文/并发预算必须有真实来源，已加载resident与新增decode开销避免重复计算或漏算。保原48GiB后端guard，不能仅凭权重文件大小估算双路峰值。缺预算或swap/pressure/独占窗口证据则不发推理；评测期间不编译/并行重活。
- 不安全、过期、缺失或未知状态保持拒绝/UNKNOWN；不能更新snapshot为“已授权”以通过测试。配置limit不是实测峰值，须由服务侧生命周期/排队/取消证据验证。

### 逐请求真实落位证明

每个试验请求以同一request_id闭合 AF接受 → 实际OmlxcClient下游请求 → 正常daemon选定且真正执行的backend/node/placement → 首token/终态/取消。证据须区分planned与executed、排队/拒绝/失败/完成，记录同时解码计数及槽释放。仅计划成功但无真实执行proof的结果为UNKNOWN；proof丢失不能改变生产路由，但验收必须失败/停止。内容、认证头、私密路径不进入proof。shadow必须注明实际仍为legacy，不能标Studio实发。

## 4. 0.6.4状态源使用边界

wave16 `omlx-064-public-contract/REPORT.md` 绑定官方tag v0.6.4 commit `1d7826185c5b5b69b38b27cbe57d7597b7551fd7`：

- `server.py:2985–3032` 的 `/v1/models/status` 是优先的条件性状态读；pool的loaded仅表示 `entry.engine is not None`，不证明AF ready、正在解码或受管placement。
- `server.py:2892–2982` 的 `/v1/models` 实际ModelInfo没有loaded字段。必须精确过滤两个物理模型，处理profile/source_model_id；virtual MarkItDown及alias复制不得重复计数。
- engine_pool/model_settings已核getter不调用load/generate/cloud refresh，但enforcer/cluster外部实现边界未全闭合，不能声明任意进程绝对零副作用。`/api/status` 的custom_kernels/metrics/ANE仍未闭合，本草稿不以它作为自动准入读数；最小适配应不依赖它，或另行明确补证后再审。
- 公共tag与ops版本锁不是部署.app字节等价证明；未来实际响应必须满足被选定的闭合合同，合法认证与部署来源仍需独立确认。当前不发HTTP。

## 5. 分阶段实施、部署与回退出口

| 阶段 | 具体交付/验收 | 放行条件与回退 |
|---|---|---|
| S0：接受与准入 | root全文审、真实用户接受Spec；官方Broker绑定工作包与精确O/A源码路径，在隔离worktree实施 | Workspace main只读，不手工同步/复制Spec/覆盖authority。现有authority镜像接纳问题由owner按官方事务处理；合法绑定未就绪就停，无另建broker或root override |
| S1：有限源码 | schema→ID容量→资源policy→同AF试运行→真实执行proof；先失败用例再最小patch，caller/callee目标测试及现有characterization/strict lint | 新有限反例覆盖非Studio默认不变、跨ID拒绝、stale/unknown拒绝、两路真实并发/第三等待、cancel/异常释放、无客户端越权/云fallback、proof计划与执行区分；完整diff/实际raw由IV及真实Harness审。当前不执行测试或旧套 |
| S2：受管部署 | 先冻结源码/依赖/配置安全diff/入口/UDS、plist/DB/log写面与opaque旧件snapshot；正常omlxcd发布和服务管理，AF使用同一受管UDS | 不全局安装、不改/opt/homebrew/bin/omlxc；schema check、精确label/socket冲突门禁；正常daemon启动有DB/log/probe/reconcile写，不能称只读。部署后fresh source/config/PID/identity读回；reload不重建运行图时用正常受管restart。失败关闭试运行，恢复原发布/config/service状态；不reset DB或停foreign实例 |
| S3：只验接线与shadow | 真实probe产生两目标fresh/authorized/available/loaded；资源/授权/状态到期拒绝；20个固定公共请求shadow观察 | 20条request_id/route-plan/模式/实际legacy执行分别保存，不宣称omlxc实发；其它模型/生产默认不变。任何缺失停，准入保持关闭 |
| S4：窄实发与完整矩阵 | 另定root执行单/预算后在既有AF入口依序14B、32B；先warm1/single1/pair2验证可行，再扩四ABI×1/2/4完整验收 | 14B与32B分阶段，不同时各2。试验超时、pressure/swap异常、落位/容量/取消不符即关试运行并停；取消/断云的实际变更范围须在当次执行单明确，不借本文直接停网 |
| S5：收尾/接受 | 关闭窄入口；fresh核AF默认/服务/配置与试验前一致，保存真实测量/部署回退回执 | 默认原路径无需全局active翻转。新部署原来不存在时按已审清单停止/卸载本次服务并保留证据；模型卸载仅限本次新加载且确认无foreign使用，禁止盲停。完整IV/Harness及用户接受之后才记录相应验收；局部成功不回填原工作包完成 |

正式实施包须在现场前固定回退argv、原配置opaque比较、发布pin、超时与人工恢复入口；本文没有捏造当前未取得的安装路径、peer、密钥引用或模型预算。WP301前置若仍不齐，仅可正式接受独立窄试验scope，不能用测试绿替代准入。

## 6. 原 Goal02 完整验收矩阵（不得降格）

| 验收面 | 固定范围与真实判据 |
|---|---|
| 四 ABI | 两模型均从正常AF入口测试 `chat`、`streaming`、`tool_roundtrip`、`cancel`；tool用固定公共无外部副作用工具，必须收到真实tool_call并回传tool结果/最终回答。cancel要实际进行中取消，服务端终态、下游停止与slot释放可关联，客户端断流本身不算成功 |
| 1/2/4 客户端 | 每模型×每ABI均测1、2、4；2路需证明同一目标placement真实重叠解码。4只允许最多2解码、余者有界排队或明确拒绝，不能由客户端Sem2隐藏服务超额；记录队长/拒绝/到期与峰值，队列配置6–8单独核字面与溢出反例 |
| 14B/32B | 每个模型分别证明双路，不将14B单路与32B单路合算双路，不要求两模型同时驻留；模型ID、物理文件revision与真实placement对应 |
| 指标 | 每请求记录首个非空可见token TTFT、decode token数/秒、总延迟及success/error/cancel；usage缺失时tok/s=null，不用SSE事件数替代token。tool无可见content前的工具时序另记，cancel记录发起→服务终止/槽释放，不混入成功请求P95 |
| P95样本边界 | 按模型×ABI×客户端级别独立统计，预先固定公共prompt/token/timeout/批次；warmup独列。草稿建议每个可完成请求cell至少20个完整有效样本，以nearest-rank ceil(.95*n)报告**描述性样本P95**，同时列n/失败/排队/拒绝；n<20为null/INSUFFICIENT，不能把warm1/single1/pair2当P95。n=20仍非稳定尾部/SLA证据；正式性能阈值、需要的更大样本预算与是否可比较须在接受/执行单中确定，未定不作性能达标结论 |
| 内存/压力/swap | 每阶段前/中/后真实Studio total/free或已证available口径、Memory Pressure、swap used/delta、load与独占窗口；记录样本UTC/单位/TTL。缺项/null不能作资源通过；压力升高/持续swap增长等停止阈值须在执行单先定，不临时凭感觉放宽 |
| shadow20 | 20条路由观察单独报告命中/候选/拒绝、真实执行路径及默认保持；计划不等于执行，不借shadow成功证明两路 |
| 断云local_only | 固定公共请求/无私密payload，明确local_only到原生routing_mode=local映射；授权后在可恢复的断云/关闭云开关条件下，四ABI及排队/失败分支均无静默云回退，逐请求有真实本地proof或明确错误；必须实际观测云provider调用/egress为零，不能只读配置label。恢复云原状态并验证；hybrid结果不计入 |

现 `W/ops/studio/benchmark-native-route.py:343–393,432` 会自建授权snapshot、私有route.sock与ModelGateway(active)，仅warm1/single1/pair2；其WP301候选明确不覆盖四ABI、P95及真实cancel。因此不能作为本Spec全验收，也不将合成benchmark_model固定指标当现场结果。

## 7. 证据、关闭标准与本轮边界

每阶段沿既有reports七字段合同生成实际回执：输入/源码/部署pins、真实argv/UTC/exit、闭合native结果与缺失项、指标样本和scope、回退/默认状态、IV/Harness引用、相应验收决定；字段名以既有权威模板为准。只保存允许的模型/节点/placement/request IDs、计数/资源与错误分类，不保存认证头、secret、私密配置全文/未知路径或其hash。UNKNOWN/失败原件保留，不重试掩盖，不刷新历史TTL。

关闭条件为：合法接受与claim、完整源码双端接线、正式部署与回退读回、每请求真实proof、完整矩阵及受控故障负例、独审/Harness/用户接受全部就绪。任一缺失只报告相应阶段完成，整个Spec/Goal保持未完成。本轮仅草稿；未做运行检查，未宣称源码修复、服务接线、并发或安全策略已生效。

## 8. 本轮读取的输入与源码 SHA-256

以下固定工作树文件字节，不把源码SHA当部署证明；行号是此次阅读定位，以符号/路径为主。

- `G` = `/Users/xiamingxing/Project/work-agent/materials/extracted/v3.4/OMOStation-v3.4-GoalHarness-20261020/21-GOAL-PROMPTS/01-GOAL-02-MacStudio与单位双Mini及UM870联调指令.md`：`0d5c241078c0b35d68302c36a62be4cc1aaa3856c272bdcfbdf19a1c6f7f7e3b`
- `W/reports/local/v34-wave15/studio-managed-omlxc-recovery/PLAN.md`：`1286331fdc20d5f7b3d573fa20aed803b5a79e4a094d8bd6c3d1bd3e771938a3`
- `W/reports/local/v34-wave15/studio-native-benchmark-readonly-gap/REPORT.md`：`f9d1effbb0f5b26a8adf8335a2b728faaad4af09ec47e652e0a62fd1a5b80c6a`
- `W/reports/local/v34-wave16/studio-managed-readonly-candidate/PLAN.md`：`5d2be2eb42d09044fd5ecd325f056959884390ad35febfa5c6fe5a3b645c3b17`
- `W/reports/local/v34-wave16/omlx-064-public-contract/REPORT.md`：`cb360f788952271587b6c10449650267641940a0672037aa7ee0101b072c1ca3`
- `O/src/omlxc/config/schema.py`：`616249635f2ad1f3fbe44d7c014c56d01b064efb335f5cad7fd16510608ea6fc`
- `O/src/omlxc/dataplane/capacity.py`：`020b9813c49eb521ab0b9a5a3632dc5c59769b1bb32b9329ef5aee993378ce90`
- `O/src/omlxc/autonomy/runtime.py`：`5b60c71f4b0e51295fe422fdbde6d832e6ff0a97a1b68dcd327efcf78ad3626e`
- `O/src/omlxc/daemon/composition.py`：`00a8b536ffe2d9cfdac631bdebdf01eaca9bfe58624b11eef100128571f459f9`
- `O/src/omlxc/dataplane/telemetry.py`：`5bd506597ef6e5cb31cd4aa6174c496e51dcd1f869a1f9757a71b64001dbb66b`
- `O/src/omlxc/dataplane/orchestrator.py`：`35e076a4a78021b7cdf55ea8c87d754dff3c7b0d39db589ad5c59c642b6cd5ff`
- `A/packages/gateway/src/llm_gateway/gateway.py`：`42817785d49e5619f984e7f884e43950c20643f3d2c960f41c177185b039e4d7`
- `A/packages/gateway/src/llm_gateway/openai_proxy.py`：`1c2f6b137323c1cd43815881bdc43e2cb1a469a3d6734f23ff2d4d0662350db1`
- `A/packages/gateway/src/llm_gateway/omlxc_client.py`：`27acf4da1c8b366a44ac1d63ef98000f14f930c436e0866fbec28c161176dbc8`
