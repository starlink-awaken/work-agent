---
schema_version: specification/v1
spec_version: 0.2.0
title: Studio 原生容量与受控推理接线草稿 V2
bet_id: null
status: draft
lifecycle: proposal
owner: governance-team
last-reviewed: 2026-10-21
---

# Studio 原生容量与受控推理接线 Spec 草稿 V2

**仅供 root 审阅及真实用户接受。** 本文不是 accepted Spec、BET、工作包绑定、部署或推理许可；不写接受记录、ledger 或 authority。原 Goal02 是需求输入，不能由其任务接受推导本源码 Spec 已获接受。本轮只读源与既有证据、只新写本V2文件；未运行GET、产品import、HTTP、模型、测试、CLI、Native或配置读取。V1及其REQUEST_CHANGES审查均保持原字节；此修订尚未获设计PASS或真实用户接受。

路径：W=`/Users/xiamingxing/Project/.worktrees/work-agent-v34-20261020`；O=`/Users/xiamingxing/Workspace/projects/omlxc`；A=`/Users/xiamingxing/Workspace/projects/aetherforge`；G 为文末固定的原 Goal02 文件。

## 修订依据与不变范围

V1独审 `wave16/studio-native-spec-independent/REVIEW.md` 给出F1/P2（执行ID、RUNNING与取消清理ACK缺口）及F2/P2（各ABI时间/计数缺口）。新公开研究 `wave16/omlx-064-engine-proof-public/REPORT.md` 已定位v0.6.4真实scheduler来源；本V2据此选择**在现有backend/server/engine链增加最小无内容观测接线**，不再暗示只改O/A必足够。公共源不等于目标安装字节；所有hook均是必要方案，当前未实现。

原四ABI×1/2/4×14B/32B共24个cell、shadow20、断云local_only、Memory Pressure/swap、部署回退及正式准入全部保留。新版本回执/manifest在root审完本稿后再封存；现在只交单文件供审。

## 1. 目标、范围与设计选择

在既有 AF → OmlxcClient → production omlxcd → Studio oMLX 路径补齐两模型、同模型两路的受管容量、资源准入与真实执行落位证明。仅限 `ai-infer-01` 及未来经正式绑定的一个 Studio backend、两个物理模型/placement；不复制 placement 凑两路，不另起网关、临时 daemon、资源准入库或客户端授权快照。

选择在现有 schema/composition/CapacityCoordinator 增加指定 ID 覆盖，并在既有 AF 服务端增加默认关闭的窄试运行入口；在同一既有oMLX backend的server/batched/engine_core/scheduler补充必要证明接线和明确队列上限。仅调 uniform 构造参数会改变其它节点默认；客户端 Semaphore 与 WP301 临时路由均不能证明受管全局容量，故不采用。复用已有 MemoryAdmissionPolicy，不重新实现另一套资源策略。

本 Spec 是 Goal02 轨道 A 的最小源码接线及完整 Studio 验收出口。原 Goal02 的 Studio 硬件/磁盘基线、另外三台（bot-01、bot-02、UM870）及全 fleet/P0、单位隔离、PVE/两 guest 网络和工具验收各保留独立出口；本 Spec 通过也不宣布这些工作或整个 Goal02 完成。原 WP301/HW-P0/WP008 依赖不得自行删除。

## 2. 输入事实与当前 missing

| 项目 | 已有证据及边界 | 尚缺的实施前输入/出口 |
|---|---|---|
| 运行 AF | wave15 `af-compute-user-context/receipt.json` 在 2026-10-21T01:56:38Z 观察既有 AF `legacy / omlxc unavailable` | 历史观测不续 TTL；需实际部署源/进程、有效模式和正常 UDS 的 fresh 绑定 |
| 模型文件 | wave5 `studio-models-final-integrity/ACTUAL-RESULT.md`：14B/32B 共26件完整性历史通过 | 不等于当前加载/推理；部署前限定漂移核对、两物理模型ID与placement绑定 |
| 服务与资源 | wave16 `studio-managed-readonly-actual-v2` 在02:52:01Z实测job两次PID12527、64GiB、swap0、free1,059,586,048bytes；lsof两项rc0却投影失败；整体UNKNOWN | 历史300s TTL不续；free不是available，不能据此准入。监听归属/peer/允许面、独占窗口、fresh目标预算与loaded仍缺；不猜lsof失败原因 |
| 原生准入 | wave15 `studio-native-benchmark-readonly-gap/REPORT.md` 记录 HW-P0/WP008/正式绑定缺口 | 真实接受本 Spec；官方 claim/admission、精确源码写面、Harness与IV、部署决定；或正式受理窄试验范围，原工作包继续未完成 |
| 端点认证 | composition 未向 OmlxAppAdapter 传 backend credential_ref，属于条件缺口 | 若端点需认证，复用既有安全引用的正式路径；不读/打印token、不为接入裸开后端 |

## 3. 原生合同与最小源写面

| 精确源位置 | 当前事实 | 本 Spec 要求 |
|---|---|---|
| O `src/omlxc/config/schema.py:142,165,238,275,310`；`config/loading.py:28`；`config/io.py:73` | 已有node/backend/model/placement及schema验证、私有配置原子写 | 新受管容量项必须绑定 node_id、backend_id、两个 placement_ids，验证引用一致、唯一且正整数≤2；省略时保持原默认。仅匹配这组ID生效，未知ID/跨node引用/重复覆盖拒绝。底座等待队列本稿选6，必须经现有backend真实配置链落到SchedulerConfig/add_request，不把outer queue当底座queue。最终字面配置/安装产物须随实施包审阅，当前不生成配置 |
| O `dataplane/capacity.py:14–70`；`daemon/composition.py:1413–1423` | uniform global8/node4/backend4、placement默认1；placement先获取导致同模型串行 | 在现有coordinator内解析ID覆盖；指定Studio node、backend、任一目标placement各≤2，两个placement合计也≤2。保其它ID和global默认；不能仅改planner宣称槽数。本地borrower按原路径退出，但后端资源承诺仅在terminal+cleanup成功ACK后解除；未知进入试验封闭状态，不以borrower释放重开准入。Studio试验不新增外层等待队列，容量不足立即明确拒绝；其它ID默认等待行为不改 |
| O `autonomy/runtime.py:18–74`；`daemon/composition.py:531–545,1258–1298,1370` | MemoryAdmissionPolicy已有60秒TTL/8GiB安全余量；catalog现只比声明容量；默认memory_probe采controller本机并含inactive估算 | 复用policy，在现有coordinator原子保留在途预算并绑定Studio目标采样；真正dispatch及on-demand/resident load路径都检查，不仅reconcile。loaded快路径不得绕过；总64GB、声明size、controller内存都不是远端余量 |
| O `daemon/composition.py:374–513,1614`；`adapters/tailscale.py:324,398`；`adapters/omlx_app.py:254,369` | production探测负责fresh/authorized/available/loaded，初始为false；adapter发现会用三条状态接口 | 保留真实授权/探测链，禁止手工authorized/memory_admitted=true。按已审0.6.4状态合同收敛必要读面；未闭合的`/api/status`不能借普通state probe暗中调用 |
| A `packages/gateway/src/llm_gateway/gateway.py:506,1162–1250`；`openai_proxy.py:735,1597`；`omlxc_client.py:127,330` | active/local才实发omlxc；shadow只规划后legacy执行；hybrid可fallback | 同一AF认证入口内server-side默认关闭试运行，仅放行已接受scope的两模型/Studio placement、请求数和时间预算；到期关闭。客户端不能自声明active/绕scope，AF生产默认保持部署前实际模式；未命中试验的正常请求行为不改 |
| O `dataplane/telemetry.py:38–54,73`；`dataplane/orchestrator.py:695–751`；A `openai_proxy.py:845–893` | 现存route audit是选路记录，SSE未传真实placement/backend；终态metric与route plan不能单独证明物理执行 | 复用storage/telemetry承载下文backend producer事件及服务端ID映射，adapter进入/首token网络重叠均不算真实RUNNING；真实终态/cleanup ACK缺失则UNKNOWN且关闭本试验新dispatch。事前plan、alias、HTTP200或客户端字段均不算证明 |

### 3.1 资源：目标采样、dispatch/load原子预算

- 复用O `autonomy/runtime.py:18–74` 的MemoryAdmissionPolicy，TTL≤60秒、安全余量8GiB；**不使用controller mini的free或默认`_sample_memory_snapshot`公式推算Studio**。来源须绑定目标实例/Studio身份、采样口径/bytes及UTC；跨机时钟不得直接相减monotonic。由受管采集到接收/dispatch的可证明年龄上界不明、未来时间、身份漂移、缺压力/swap或独占窗口证据均拒绝。
- 若只有`free_bytes`，显式标`measurement_kind=free_bytes_lower_bound`、bytes/2^30转换GiB，不能叫OS available，不能free+inactive。policy内部现有available_gb字段若复用此下界，事件/结果必须同时保留来源语义；下界不足保守拒绝，不降低8GiB。目标实际旧free约0.987GiB不支持准入，不以总64GiB补足。
- 在现有CapacityCoordinator/placement coordinator内，以Studio node/backend为互斥范围，一次原子事务完成：校验样本身份/年龄/版本 → 校验预算 → 保留本次增量承诺；两并发不能各自读同一余额后独立通过。保守条件为`MemoryAdmissionPolicy.admit(sample, required_gb=所有尚未解除的增量承诺+本次增量)`，同时`已证明resident归属预算+load/decode/cleanup待回收承诺总额≤48GiB`。已采到但无法证明反映了哪些在途分配时继续扣全部未解除承诺，即使重复扣除导致拒绝，也不能乐观回补。
- 模型加载预算与decode上下文/KV/并发开销须有真实来源；已证明同实例/样本时已驻留的基座不作为“新load”重复申请，但仍计入48GiB总guard。驻留归属或预算未知则阻断；不从权重文件大小直接估双路峰值。
- O `orchestrator.py:279,470`实际dispatch之前必须在已得capacity后校验/保留预算；`:587–595` loaded快路径也不能绕过。on-demand、显式load及resident reconcile均通过同一原子预算入口，load完成后转换承诺并核实际fresh状态；排队等候超过TTL须重新检查，不能靠reconcile刷新一次放行全部未来请求。
- 承诺只有后端terminal+cleanup成功ACK或**已证明从未入队/执行的拒绝**才能释放。dispatch异常、HTTP断连、abort pending、本地borrower退出不解除不明承诺；标UNKNOWN、封闭该试验的新dispatch，不对foreign服务全局stop。样本变化后如何对应已分配预算、48GiB归属及压力/swap数值停止条件须在实施包明确，未明不试跑。

### 3.2 服务端ID、attempt/epoch与真实后端生命周期（F1）

同一正常AF认证入口内，AF服务端生成`request_id`，每次模型调用生成`model_call_id`；tool roundtrip把每一轮分别绑定同一父请求和`tool_round_index`。daemon服务端生成唯一`attempt_id`，backend已认证handler再生成唯一`backend_request_id`并显式传入engine.add_request/generate，同时映射独立`completion_response_id`。已有x-request-id和客户端body只可作无授权关联输入，不能指定active、engine ID或冒充受管scope；碰撞/重用拒绝。

证明键为`trial_scope_id + deployed_source/config + backend_instance_id + model/placement/node/backend + request_id + model_call_id + tool_round_index + attempt_id + backend_request_id + generation_epoch`。实例重启更换instance ID，事件用同一实例递增seq和单调clock domain，不跨实例合并。当前试验**禁止自动retry/recovery成功拼接**：scheduler reprerefill/reschedule须先增加epoch并发RESET/UNKNOWN，立即停止该cell、封闭新试验准入；原attempt保留，不能把重置后的计数/区间接成原成功。

| 事件/ACK | 必须来自的真实执行边界 | 不可替代的证据 |
|---|---|---|
| QUEUED | scheduler.add_request成功写requests+waiting后（`:8328–8329`） | HTTP接收/preflight/队列准入失败不是成功入队 |
| PREFILLING / RUNNING | 实际prefill开始与BatchGenerator insert成功/UID映射/置RUNNING后：`_begin_prefill:5043`、`_do_external_prefill:3401`、`_insert_prefilled_request:5357–5440`、nonchunked`:10660–10718` | borrower/连接/adapter进入/聚合collector计数不证明RUNNING |
| PRODUCED / FINISHED | 实际next_generated及对应request响应处理（`:11958–11980,10738,10869–10883`）；terminal设定（`:10906–10915`）分别记录 | 首token前端收到与HTTP200不证明真实生产边界 |
| ABORT_PENDING | engine_core`:654–693`和scheduler`:9075–9091`接受取消、放pending集合 | `await abort_request()`、True、early finished/event只算pending，不算取消完成 |
| ABORT_APPLIED | scheduler step执行`_process_pending_aborts/_do_abort_request`，真实清waiting/prefilling/running并处理同步/移除（`:9093–9343,11897`）后，按同一键记录成功或失败 | request不见/collector已删/stream aclose不能推applied |
| CLEANUP_SUCCEEDED / FAILED | 同执行线程真实sync/remove/cache异步store收尾成功；正常完成`:11039,11367`及`_drain_pending_async_removes:2475–2526`逐操作结果，不得吞错后假ACK | 现`:2507–2526`可记录remove异常后继续删映射；映射消失、finished=True、本地slot释放都不是cleanup成功 |

真实两路要求同一物理placement上两个不同backend_request_id、同实例/epoch的RUNNING生命周期确实交叠，且两者均有实际producer token事件；不是要求GPU同一瞬间两kernel。全过程目标backend全部engine合计有效占用≤2，waiting/prefilling与RUNNING分列；foreign流量必须明确归属或排除，不能只观察选定两请求而漏掉第三条。ACK带seq/epoch、applied结果与清理成功类别，缺序号/缺terminal/cleanup失败或超时均UNKNOWN；关闭新试验准入，不以本地borrower退出宣称容量可复用。

取消验收以实际请求进入RUNNING/已产token后发取消为正控；必须得到同一attempt的ABORT_APPLIED、terminal及CLEANUP_SUCCEEDED，并证明该ID不再waiting/prefilling/running、资源承诺解除，后续正常新请求可复用容量。若与自然完成竞态，仅凭原不可变成功terminal+cleanup证明`COMPLETED_BEFORE_ABORT`，不能当本次abort生效正控；未知不覆盖旧receipt、不全局abort、不重试掩盖。

### 3.3 后端队列6与旁路合同

固定公开v0.6.4的scheduler`:8291`为`max(max_num_seqs*4,32)`；max_num_seqs=2仍至少32，**不是6–8**。V2选择在已有SchedulerConfig及正式配置→engine构建→add_request链增加明确的Studio等待上限6，省略保其它实例默认；目标实际max_num_seqs/实例类型/开关仍须部署读回，不能引用源码默认256当现场值。

后台只有一个受控等待预算：按backend_request_id去重，含已接受尚未RUNNING的waiting、prefilling与延迟准入（同一ID只算一次），不把分层limiters人数相加；已占用但尚未cleanup的请求仍占active/reservation，不偷算为free。目标backend跨两模型engine合计active≤2、等待≤6，单engine各≤2；第7等待请求在成功入队前明确拒绝，排队过期撤出后有terminal/cleanup或未执行证明。需在实际executor临界区原子检查/入队，不能先读count再并发append。

本Studio试验的O CapacityCoordinator采用**容量不足即NO_CAPACITY的明确拒绝路径，不另留外层隐藏等待队列**，保其它IDs既有等待默认。这样四客户端可两执行、另两明确拒绝，仍符合原目标；底座6是必须实际配置和审计的上限，不谎称此次4客户端填满了6。后端所有正常generation入口、直接HTTP/UI/备用协议/其它engine均必须受同一backend active/queue限制，不能用客户端传来的“受管”字段绕过；未证明的直连/foreign入口存在则关闭试验，不靠outer queue=6声称无旁路。试验后恢复本次已批准的backend配置，其他节点/AF默认不改。

### 3.4 分开计量后端生产与前端交付（F2）

所有backend producer事件新增同一实例`perf_counter`时钟域的标记（精度/单位显式，建议整数ns）：`generation_start`在该attempt首次实际prefill/model生产操作之前，`first_generated`/`last_generated`在scheduler实际增加输出token的边界，`generation_end`在真实生成terminal；`RUNNING_enter/exit`另记生命周期。已有arrival/generation_started_at是monotonic，不能直接与现perf_counter字段或跨机前端时钟相减。缓存直达/不同prefill路径仍需相同一次性起点；无法定位时本项null/UNKNOWN，不把RUNNING之后的时刻冒称含prefill TTFT。

| ABI/度量 | 选定来源与公式 | 缺失/比较边界 |
|---|---|---|
| backend生成TTFT（所有模型调用） | scheduler首次真实生产操作前`generation_start`到`first_generated`，同实例/attempt/epoch/clock域 | chat非流式也必须由backend hook给出，不以整包响应/collector聚合首次值推算；无真实start或first即null/UNKNOWN |
| backend decode tok/s | producer累计实际模型输出计数`C_first/C_last`及对应首末生产标记；`(C_last-C_first)/(t_last-t_first)`，若首步1token即常见N−1 | 仅正时间窗且计数增加、无epoch重置；首步可能一组token故不用假N−1。统计包含记录到的reasoning/tool模型token，明确排除prompt/cache与未计入的EOS/stop；不以visible字符或SSE帧数替代。少于两个不同生产时刻/计数不明为null |
| 前端stream TTFT/交付吞吐 | 测量客户端同一clock域`request_send→first_nonempty_visible_content_receive`、实际交付时序 | 单列`frontend_delivery_TTFT`及delivery throughput；网络缓冲不影响backend生产标记，不能将网络窗改名decode |
| 前端chat非流式 | 客户端send→完整JSON可见内容到达记`frontend_full_response_latency` | 不命名为首tokenTTFT；backend TTFT仍需对应producer proof。未取得不能将该cell称完整指标验收 |
| tool_roundtrip | 每轮model_call各记backend生成指标和对应response；工具开始/结束及回传间隔另记，同父request绑定round index | 工具执行时间不算decode；只有tool_call无可见content时前端visible TTFT可为null并说明不适用，backend指标不能省；完整roundtrip总延迟另记 |
| cancel | 发起取消至applied/terminal/cleanup ACK的同端接收延迟，以及backend同clock事件间隔分别记 | 不跨机相减；不混成功请求P95，单列cancel-to-cleanup ACK P95及n，ACK未知不标成功 |

producer累计计数、首末标记须在scheduler处理线程直接保存并透传，不能依赖stream_interval过滤或未核output_collector聚合；先收集真实producer事件，再在现有请求输出/telemetry通道投影。`server_metrics.py`只有全局/模型汇总、没有request_id，不能重建逐请求TTFT/P95。非stream、stream、tool每次调用和cancel都覆盖同一映射，只有部分ABI有proof则完整矩阵未完成。

### 3.5 必要既有backend hook与尚未闭合源

B=`W/reports/local/v34-wave16/omlx-064-engine-proof-public`，P=`W/reports/local/v34-wave16/omlx-064-public-contract`；均为已冻官方源阅读副本，**不是可直接修改的权威部署源码**。后续claim必须在被批准的官方backend源码工作区/精确版本绑定这些路径，不能编辑研究raw当实现。

| 路径/精确定位 | 必要最小接线 |
|---|---|
| P `server.py:3893–3976,4764–4798,5070–5091`；O `adapters/omlx_app.py:597–635,771–785`；A `omlxc_client.py:330–430`/`openai_proxy.py:799–893` | 认证后服务端ID→attempt/model call/tool round→engine/response ID映射、计量与ACK投影；保持既有AF入口和生产默认，不建额外proof服务 |
| B `batched.py:895–915,976–1040`；`engine_core.py:531–613,654–693,874–886,1000–1027`；`request.py:284–313` | 把服务端生成ID传到真实engine；不要将early collector/event当terminal ACK；沿正常输出类型透传安全producer字段 |
| B `scheduler.py:3401,5043,5357–5440,8291–8329,9093–9343,10738–10915,11039,11367,11567–11688,11897–11980,2475–2526` | 原子等待/active上限、真实prefill/RUNNING/producer/epoch、取消应用及remove/sync成功ACK；异常不能吞掉后发成功 |
| O `dataplane/orchestrator.py:279,470,587–595,763`；`capacity.py`；`daemon/composition.py:531,1370–1423` | load/resident/loaded dispatch均原子资源预算、下游ACK未知保承诺和阻断；本地finally/aclose不当作底座完成 |

当前未取且本轮**不新GET**：`output_collector.py`、`engine/base.py`、`api/openai_models.py`正文（真实blob见新研究SOURCES/REPORT）；若选用这些已有类型/aggregate路径，正式实现前须有限核正文。SchedulerConfig正式构建链、实际MLX remove/sync成功语义、目标选用文本batched engine/特性开关、安装.app/source等价与runtime实例、资源预算来源/旁路仍未闭合。未知路径不默认纳入目标；这里给出必要hook和阻断条件，不宣称所有源码前置已齐或F1/F2已由实现消除。

## 4. 0.6.4状态源使用边界

wave16 `omlx-064-public-contract/REPORT.md` 绑定官方tag v0.6.4 commit `1d7826185c5b5b69b38b27cbe57d7597b7551fd7`：

- `server.py:2985–3032` 的 `/v1/models/status` 是优先的条件性状态读；pool的loaded仅表示 `entry.engine is not None`，不证明AF ready、正在解码或受管placement。
- `server.py:2892–2982` 的 `/v1/models` 实际ModelInfo没有loaded字段。必须精确过滤两个物理模型，处理profile/source_model_id；virtual MarkItDown及alias复制不得重复计数。
- engine_pool/model_settings已核getter不调用load/generate/cloud refresh，但enforcer/cluster外部实现边界未全闭合，不能声明任意进程绝对零副作用。`/api/status` 的custom_kernels/metrics/ANE仍未闭合，本草稿不以它作为自动准入读数；最小适配应不依赖它，或另行明确补证后再审。
- 公共tag与ops版本锁不是部署.app字节等价证明；未来实际响应必须满足被选定的闭合合同，合法认证与部署来源仍需独立确认。当前不发HTTP。

## 5. 分阶段实施、部署与回退出口

| 阶段 | 具体交付/验收 | 放行条件与回退 |
|---|---|---|
| S0：接受与准入 | root全文审、真实用户接受Spec；官方Broker绑定工作包与精确O/A及上述必要backend源码路径，在隔离worktree实施 | Workspace main只读，不手工同步/复制Spec/覆盖authority。现有authority镜像接纳问题由owner按官方事务处理；合法绑定未就绪就停，无另建broker或root override |
| S1：有限源码 | schema→ID容量/底座queue6→原子资源policy→同AF试运行→backend生命周期/ACK/producer proof；先失败用例再最小patch，caller/callee目标测试及现有characterization/strict lint | 新有限反例覆盖非Studio默认不变、跨ID拒绝、stale/unknown拒绝、两路scheduler RUNNING与producer交叠/第三拒绝、queue6第7等待拒绝/旁路、abort仅pending不放行/清理失败仍阻断、epoch重置/计量时钟和非stream透传、无客户端越权/云fallback、proof计划与执行区分；完整diff/实际raw由IV及真实Harness审。当前不执行测试或旧套 |
| S2：受管部署 | 先冻结源码/依赖/配置安全diff/入口/UDS、plist/DB/log写面与opaque旧件snapshot；正常omlxcd发布和服务管理，AF使用同一受管UDS | 不全局安装、不改/opt/homebrew/bin/omlxc；schema check、精确label/socket冲突门禁；正常daemon启动有DB/log/probe/reconcile写，不能称只读。部署后fresh source/config/PID/identity读回；reload不重建运行图时用正常受管restart。失败关闭试运行，恢复原发布/config/service状态；不reset DB或停foreign实例 |
| S3：只验接线与shadow | 真实probe产生两目标fresh/authorized/available/loaded；目标资源/授权/状态到期拒绝；backend实例/ID/ACK/producer及队列字面合同可验证；20个固定公共请求shadow观察 | 20条request_id/route-plan/模式/实际legacy执行分别保存，不宣称omlxc实发；其它模型/生产默认不变。任何缺失停，准入保持关闭 |
| S4：窄实发与完整矩阵 | 另定root执行单/预算后在既有AF入口依序14B、32B；先warm1/single1/pair2验证可行，再扩四ABI×1/2/4完整验收 | F1/F2必要hook/字面配置/身份/旁路或原子budget任一缺失阻断S4。14B与32B分阶段，不同时各2。试验超时、pressure/swap异常、落位/容量/取消不符即关试运行并停；取消/断云的实际变更范围须在当次执行单明确，不借本文直接停网 |
| S5：收尾/接受 | 关闭窄入口；fresh核AF默认/服务/配置与试验前一致，保存真实测量/部署回退回执 | 默认原路径无需全局active翻转。新部署原来不存在时按已审清单停止/卸载本次服务并保留证据；模型卸载仅限本次新加载且确认无foreign使用，禁止盲停。完整IV/Harness及用户接受之后才记录相应验收；局部成功不回填原工作包完成 |

正式实施包须在现场前固定回退argv、原配置opaque比较、发布pin、超时与人工恢复入口；本文没有捏造当前未取得的安装路径、peer、密钥引用或模型预算。WP301前置若仍不齐，仅可正式接受独立窄试验scope，不能用测试绿替代准入。

## 6. 原 Goal02 完整验收矩阵（不得降格）

| 验收面 | 固定范围与真实判据 |
|---|---|
| 四 ABI | 两模型均从正常AF入口测试 `chat`、`streaming`、`tool_roundtrip`、`cancel`；tool用固定公共无外部副作用工具，必须收到真实tool_call并回传tool结果/最终回答。cancel要实际RUNNING/已产token时取消，关联ABORT_APPLIED+terminal+CLEANUP_SUCCEEDED和容量再用；客户端断流/early finished/borrower释放不算成功 |
| 1/2/4 客户端 | 每模型×每ABI均测1、2、4；2路需同一物理placement两个不同序列的真实RUNNING生命周期交叠且各有producer事件（非GPU双kernel同时）。4只允许最多2解码、余者有界排队或明确拒绝，不能由客户端Sem2隐藏服务超额；记录队长/拒绝/到期与峰值，队列配置6–8单独核字面与溢出反例 |
| 14B/32B | 每个模型分别证明双路，不将14B单路与32B单路合算双路，不要求两模型同时驻留；模型ID、物理文件revision与真实placement对应 |
| 指标 | 严格依§3.4分开backend生成TTFT/decode计数窗口与frontend交付/完整响应延迟；每ABI/工具轮记录同一attempt proof和success/error/cancel。计数/时间窗或非stream后端first缺失为null/UNKNOWN，不能只以usage/HTTP耗时补算；cancel另列至cleanup成功ACK延迟/P95，不混成功P95 |
| P95样本边界 | 按模型×ABI×客户端级别独立统计，预先固定公共prompt/token/timeout/批次；warmup独列。草稿建议每个可完成请求cell至少20个完整有效样本，以nearest-rank ceil(.95*n)报告**描述性样本P95**，同时列n/失败/排队/拒绝；n<20为null/INSUFFICIENT，不能把warm1/single1/pair2当P95。n=20仍非稳定尾部/SLA证据；正式性能阈值、需要的更大样本预算与是否可比较须在接受/执行单中确定，未定不作性能达标结论 |
| 内存/压力/swap | 每阶段前/中/后真实Studio total/free或已证available口径、Memory Pressure、swap used/delta、load与独占窗口；记录样本UTC/单位/TTL。缺项/null不能作资源通过；压力升高/持续swap增长等停止阈值须在执行单先定，不临时凭感觉放宽 |
| shadow20 | 20条路由观察单独报告命中/候选/拒绝、真实执行路径及默认保持；计划不等于执行，不借shadow成功证明两路 |
| 断云local_only | 固定公共请求/无私密payload，明确local_only到原生routing_mode=local映射；授权后在可恢复的断云/关闭云开关条件下，四ABI及排队/失败分支均无静默云回退，逐请求有真实本地proof或明确错误；必须实际观测云provider调用/egress为零，不能只读配置label。恢复云原状态并验证；hybrid结果不计入 |

现 `W/ops/studio/benchmark-native-route.py:343–393,432` 会自建授权snapshot、私有route.sock与ModelGateway(active)，仅warm1/single1/pair2；其WP301候选明确不覆盖四ABI、P95及真实cancel。因此不能作为本Spec全验收，也不将合成benchmark_model固定指标当现场结果。

## 7. 证据、关闭标准与本轮边界

每阶段沿既有reports七字段合同生成实际回执：输入/源码/部署pins、真实argv/UTC/exit、闭合native结果与缺失项、指标样本和scope、回退/默认状态、IV/Harness引用、相应验收决定；字段名以既有权威模板为准。只保存允许的模型/节点/placement/request IDs、计数/资源与错误分类，不保存认证头、secret、私密配置全文/未知路径或其hash。UNKNOWN/失败原件保留，不重试掩盖，不刷新历史TTL。

关闭条件为：合法接受与claim、完整源码双端接线、正式部署与回退读回、每请求真实proof、完整矩阵及受控故障负例、独审/Harness/用户接受全部就绪。任一缺失只报告相应阶段完成，整个Spec/Goal保持未完成。本轮仅草稿；未做运行检查，未宣称源码修复、服务接线、并发或安全策略已生效。

## 8. 固定来源与V2输入 SHA-256

下列V1原来源pins按冻结V1继承，不表示V2重读/重核所有源或刷新运行TTL；新增V2直接读取的审查/研究/public片段pins在其后。源码SHA不是部署证明；符号为主、行号为本次定位。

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

### V2新增直接输入pins

- `W/docs/V34_STUDIO_NATIVE_SPEC_DRAFT.md`：`744264e49226c26aecf2593bc83851084d99353232a9ff9ec634283f3c37209b`
- `W/reports/local/v34-wave16/studio-native-spec-independent/REVIEW.md`：`1e67e1408238f3cdff1a6f42b01b3ddc25f230f7772f792310d9756681d75df3`
- `W/reports/local/v34-wave16/studio-native-spec-independent/manifest.json`：`48f06de0652c4e24abb9f021429e3298fbd85d9b0f45d211290f85e4d2e17fca`
- `W/reports/local/v34-wave16/omlx-064-engine-proof-public/REPORT.md`：`c33c80308d63680c37335dc4abc3fccaac13365a4cb7f58bd6da39250d416ac2`
- `W/reports/local/v34-wave16/omlx-064-engine-proof-public/SOURCES.json`：`4e2d7bdc5d6f873e16e178ae90bbf80393f32f6bb7c98982b9e30bfdc80b487b`
- `W/reports/local/v34-wave16/omlx-064-engine-proof-public/manifest.json`：`a878d5f884f97b084160f0d54bbbd36ba10b498bcad124496eed1caa9f1bd514`
- `W/reports/local/v34-wave16/omlx-064-engine-proof-public/scheduler.py`：`a369b6075149e7609b8528062a31d841d86f52796fba5f7adac59230d75e5ef1`
- `W/reports/local/v34-wave16/omlx-064-engine-proof-public/request.py`：`87d49b7f0d2df8b8379eca762b6b59d0480cc6c7a41c297388cfca8684f5a265`
- `W/reports/local/v34-wave16/studio-managed-readonly-actual-v2/manifest.json`：`260e15085356462898e5cdb72a691dceaebd91ea7806962a4d22b0f98cbb3922`
