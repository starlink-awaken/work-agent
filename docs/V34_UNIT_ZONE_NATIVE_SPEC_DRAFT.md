# 原生 unit_zone Linux 执行隔离 Spec 草稿

**状态：DRAFT / 未接受 / 未分配 BET / 未 native start 或 claim。** 本文只供具体审阅，未授权原生源码编辑或部署。既有全面机器配置授权覆盖 work-agent guard，不代替本 Spec 的真实接受；Goal04 Parser 接受仅限 Parser 范围。

**拟 canonical 路径：** `docs/superpowers/specs/2026-10-21-unit-zone-linux-execution-isolation.md`（原生 Workspace；接受与准入前不写入）。未来需将确切接受版本的内容摘要、真实用户决定引用及原生 instruction binding 串联；本文不填 accepted、human verdict、决定时间或虚构 decision URI。

## 1. 目标与架构边界

交付可实际运行、拒绝越界、可回收的 Linux unit_zone 执行后端：单位节点只处理已批准公开输入和本次独占输出；文件系统、身份、进程、网络与资源约束由实际内核执行，并有真实正反 canary 证据。不能以声明、mock、标签或纯 guard 返回值代替部署验收。

复用 **`dispatch_admitted_workflow → dispatch_task → 既有 transport / Runtime backend`**，保持同一 Mesh、原生 WP/instruction 绑定、admission、ACK、lease、超时和事件证据。禁止绕过原生准入私建 worker、dispatcher、Broker、平行运行时或生产状态库。目标 bot 节点当前是否已有 canonical worker 登记、是否已准入/适配仍为 UNKNOWN；若缺少身份，允许在本 Spec 真实接受后，经现有 Mesh/admission/registry 流程正常登记与接受绑定一致的 bot 节点身份，并完成真实执行接入，不因登记未知而停在标签或纯 helper。不得编造当前已登记/已准入。

初始 workload **网络完全禁用**，只运行公开合成 canary 和经接受的公开任务。不得 staging、读取、同步或回传受限单位资料、个人凭据、家庭 NAS、HA 或其他业务内容。目标为单位 bot-01 先行，再接入 bot-02；两台各自固定独立机器/操作系统身份、源码与安装 pin，并分别满足同一验收，不能继承另一台机器的结论。master-task-map 中 HW-P1 为 bot-01 Debian 身份，HW-P2 为 bot-01 接 control 的文本/timeout 链路；HW-P3 的 UM870 PVE/VM/防火墙属于另一区域。UM870 VM101/VM102 的证据不得用作单位 bot 节点身份或隔离证据；后续将本后端复用于 VM 必须另行限定范围和接受绑定，本 Spec 不扩展该区域。文件系统后端成功也不自动完成单位节点身份治理或 public egress；完整 unit_zone 声明须汇合本合同与各层有效证据。

## 2. 原生落位与最小改动面

源码依据为冻结 `unit-zone-native-integration-readonly/SOURCE-MAP.md`，当前工作树固定点 Runtime `58d9d2d…`、OMO `4810186e…`、AetherForge `7c1f00af…`；实施前必须刷新精确 SHA，不假定这些是远端最新版本。

| 既有入口 | 拟接入责任 |
|---|---|
| OMO `src/omo/workflow_dispatch.py:862` `dispatch_admitted_workflow` | 继续先准入和绑定，再派发；unit_zone profile作为显式能力/执行合同，不允许绕过原生 request identity。 |
| OMO `src/omo/omo_worker_core.py:77/:177/:382` admission/policy/argv | 校验所选既有worker、能力和不可变instruction；解析固定backend入口。不能把envelope自报UID、isolated=true、标签或HOME当宿主证明。 |
| OMO `src/omo/omo_worker_dispatch.py:115/:351/:493/:792` | 封套携带声明的profile引用；真实spawn前验证已解析执行计划，接入可信启动/ready证明；保持ACK/lease/清理，不从旁启动裸进程。 |
| OMO `src/omo/omo_acp_transport.py:328` 与 core `:263` | 同profile若可经ACP启动，须经过同backend；ACP权限请求代理不能单独实现读隔离。未接线transport对该profile拒绝，不静默回退。 |
| Runtime `src/runtime/documents_plane/commands.py:48/:58/:195` | 复用固定argv、私有工作目录、nofollow、失败闭合和回收的设计；现有macOS只写sandbox及Documents业务job不是Linux后端，不扩大其业务权限。 |

拟在**同一 Runtime 项目**新增 `src/runtime/execution_isolation/unit_zone_contract.py`（严格声明/解析结果合同）、`linux_backend.py`（受管Linux setup、可信proof、执行与清理），及对应 `tests/test_unit_zone_contract.py`、`tests/test_unit_zone_linux_backend.py`。文件名、公开API在accepted后的实施计划固定；本草稿不创建它们。不改AetherForge模型路由，不把MeshWorker slot metadata变成OS隔离证据。原生worker registry/能力/治理写面声明如需改变（包括尚无canonical登记时正常登记bot节点身份），须经现有准入流程，同runtime与lint/CI一起交付；不直接手写运行账本，不创建平行worker通道。

## 3. 声明、可信解析与状态合同

封套只传**不可信请求**，扩展字段命名空间拟为 `execution_isolation`；v1严格schema，未知字段/类型/版本拒绝：

| 请求字段 | 可信解析要求 |
|---|---|
| `schema_version`, `profile_ref`, `profile_digest` | 精确版本与已接受、已安装profile；初版仅 `unit_zone_linux_v1`，不得匹配默认/宽松profile。 |
| `rootfs_ref`, `rootfs_digest`, `workload_ref`, `workload_digest` | 只引用控制面已批准的固定对象；非任意路径、URL、shell或可执行命令。实际源码、制品内容、安装位置与摘要独立核对。 |
| `public_input_refs`, `output_reservation_ref` | 输入逐件有公开属性，且由可信控制面为整个run建立独占不可变快照；完整内容摘要绑定实际挂载对象，至REAPED前无非TCB可写alias/重定向。输出由同一控制面独占预留、空/专属、无软链逃逸与并行任务复用。任务不能自行扩大mount；快照不变量未知即停止准入。 |
| `resource_policy_ref`, `timeout_policy_ref` | 解析到已接受的非空CPU/内存/PID/输出容量/时间上限，非任务任意数值或无限值。 |

原生已存在的 run/WP hash/instruction binding 继续为唯一任务绑定。解析产生不可变 `LaunchPlan`（拟名），固定argv、source/profile/rootfs/input digests、mount/fd/env/resource计划与目标机能力证据引用；只允许可信backend生成，不能从请求“反序列化即信任”。可信宿主观测UID/EUID、boot标识摘要、namespace/mount/cgroup身份和实际限制；证据必须绑定这次进程与run，禁止复用历史proof或让任务stdout伪造ready。

状态顺序：`VALIDATED → SETUP → TRUSTED_READY → RUNNING → REAPED`。受控bootstrap完成内核设置后产生独立可信ready握手；控制端验证后才释放公开workload。没有ready不能先执行任务后补证。失败记录原生失败/不可用结果，清理本次对象；本次失败不转成功ACK或正常完成receipt。拒绝码/错误类别须区分合同不匹配、平台能力不足、setup失败、超时、清理失败，沿原生结果模型，不凭shell某个退出码判定隔离成功。

**异常恢复门禁。** controller/backend崩溃或重启进入恢复检查，复用既有run/WP/instruction绑定、lease与事件流记录setup意图、可核验的本run对象归属及进展；副作用不能留下无可恢复归属的窗口。重启须先认领并核对SETUP半成品，以及ready后/运行中中断的全部后代、cgroup、namespace/mount和输入快照；使用新鲜可信宿主观察，不能仅凭过期PID、旧ready或文件名认领。确认回收并完成原run唯一、幂等终态后，才释放该profile的新派发；不得把崩溃中断默认为成功。归属不明、恢复证明缺失或有残留时停止该profile新准入，不碰foreign任务、不全局清理、不造第二台账；旧ready不得复用。恢复所需精确原生工具、持久记录格式及可恢复创建/清理机制在accepted后的目标机能力核实和实施计划中固定；这是强制交付合同，不能以当前未知为由省略或用独立状态库替代。

## 4. 强制执行约束

1. **rootfs来源与不可变性。** 必须有公开可审查来源、构建源码pin、制品及完整内容摘要；镜像路径的每级宿主祖先由root控制，不允许非root或组/全局可写、软链/可变重定向。安装来源与工具版本尚 UNKNOWN。校验后只读挂载并固定所打开的对象，阻止检查后替换；rootfs自身无秘密、无宿主依赖注入。只读不等于内容来源可信，两项都须证明。
2. **最小文件系统。** 独立mount边界；rootfs RO；仅批准公开输入的本run独占不可变快照 RO与本次独占输出 RW。控制面在放行前完成公开输入全内容摘要与实际mount对象绑定，并确保从SETUP到REAPED无非TCB可写alias、原位writer、替换/重定向入口；仅路径/inode固定、只读bind或事后复hash不满足运行期不可变。该保证无法建立或维持时不得释放workload；运行期发现漂移立即按原生失败/回收处理。具体snapshot/freeze机制须以目标机实际能力证明，不预设当前已有。无host home、`/run`、管理/代理/socket、凭据、宿主proc/sys、块设备、物理磁盘或宿主`/dev`映射；不继承其他mount、cwd、目录fd。独立有上限tmp与私有dev；若运行库必须使用伪设备，只能是审核过的最小非物理设备allowlist，不能透传设备口。测试对象为合成哨兵，不读取真实秘密来“证明拒绝”。
3. **身份与权限。** 执行前核真实宿主UID/EUID与已批准固定身份映射，任务身份必须非root；拒绝缺失、不符或不可证的user-namespace映射。清空补充组与不必要capabilities，禁止提升权限/setuid入口和提权服务；设置顺序与可信bootstrap不得向workload暴露宿主权限。允许UID值及每机安装方式 UNKNOWN，验收前固定，不能从envelope取值或临时放宽。
4. **PID/proc与网络。** 独立PID namespace、正确私有proc视图与孤儿回收须有内核/工具实际能力和**目标机已安装man/API**证明；仅ProtectProc、进程组或隐藏路径不等价。网络初始为独立无外联namespace/接口或等效已证明内核禁网机制；是否采用PrivateNetwork及具体属性须在目标机核实，不凭通用文档编造可用性。hostnetns下UID OUTPUT guard仅约束其实际覆盖的宿主网络路径，不能证明privateNS禁网；独立netns必须另证。任一强制能力未知/不可用均fail closed，不能退回host PID/netns。
5. **环境与fd。** 从空env构建精确allowlist；仅固定运行必需PATH/locale与本次私有HOME/TMP/XDG等，拒绝代理、继承token、SSH agent、loader/Python注入和任意任务扩展。除受管stdin/stdout/stderr外关闭所有fd；可信setup/ready的内部fd须在workload exec前关闭。stdio由控制端创建，输出不能获得控制端路径/权限。
6. **资源与回收。** 对本次执行设置经接受的CPU、内存、PID、输出/磁盘或tmp容量、wall-clock限制；数值与每机能力在部署前固定，当前 UNKNOWN。timeout/cancel/lease失效时回收本次进程组及cgroup/namespace全部后代，处理setsid/double-fork，等待确认后卸载/清理；单独kill PGID不够。未知残留视作失败并停止新派发，不能全局kill、清conntrack或覆盖别人状态。此责任同样覆盖controller/backend crash/restart；恢复完成前不能以新run替换遗留run或复用其ready/输出/快照。

威胁边界：可信宿主root、内核与原生控制面属于TCB；本合同不声称抵御被攻陷的宿主root或未知内核漏洞。只信已证明的内核执行结果，不将配置属性存在当效果。

## 5. 实施前置、真实验收与退出标准

**前置阻塞明确保留：** 当前rootfs来源/内容pin/每机安装与权限链、Linux内核/systemd/namespace可用性、已安装man语义、可信非root身份、资源数值、既有worker/transport接入能力均UNKNOWN。接受设计后先做受限能力核验并冻结部署计划；任一不满足停止，不猜版本、属性组合或sudo参数。不可借当前authority dirty障碍绕过原生治理；Spec/decision/绑定的合法发布采纳、native隔离worktree与start/claim须先完成。

| 必须实际执行的验收 | 正控制与真实负例 |
|---|---|
| 端到端原生链 | 真实accepted WP经既有Mesh/transport进入backend；公开固定任务读RO输入、写本次输出成功，原生ACK/lease/事件对应同run。直接裸launch、错WP/profile/digest、伪UID/isolated标签必须拒绝且任务未启动。 |
| 来源/路径/身份 | 正确rootfs和UID可执行；错误摘要、可写祖先、替换/软链/并发输出占用、错误真实UID、权限或fd泄漏均拒绝；不能只mock stat结果。 |
| 输入运行期快照 | 批准公开字节的正控制在任务实际mount内读取并对应批准的完整摘要；真实负例覆盖宿主非TCB原位改写、可写alias及替换/重定向竞争，须无法改变本run从SETUP至REAPED所读快照。若无法证明不可变，准入/释放必须拒绝；不以stat mock、单次预检或事后标记PASS代替。 |
| 文件与进程隔离 | 允许公开输入/输出正控制成功；写RO输入、访问宿主合成哨兵、宿主socket/目录fd/设备、列宿主进程均实际失败；证明PID/proc/mount边界与任务非root，哨兵无真实业务内容。 |
| 禁网 | 同一受控非HA/NAS端点在授权管理上下文可达；任务内新连接真实失败且可信namespace/内核证据吻合。无端点正控制、只超时、仅host UID规则计数不能判定privateNS禁网。无泛网扫描/秘密请求。 |
| 超时/资源/恢复 | 合成受限负载触发限额或timeout，含脱离PGID后代仍被本次cgroup回收，确认无残留/挂载泄漏；管理通道与非目标bot节点/任务保持。测试限额必须不污染模型评测窗口。 |
| crash/restart恢复 | 在公开合成SETUP半成品与TRUSTED_READY后分别实际中断controller/backend并重启；核对原run归属、全部后代/cgroup/mount/快照回收、恢复确认前新派发拒绝、旧ready拒用及原run唯一幂等终态。存在foreign控制任务时保持其与管理通道正常；不明归属注入须停profile而非误清foreign。不能仅模拟异常返回或另起run掩盖遗留。 |
| 兼容与回退 | 未请求unit_zone的旧profile保持原有行为/结果；旧profile不得被标成unit_zone。请求新profile时缺backend/能力不能降级。禁用该profile后拒新任务、回收本次任务并恢复仅本次安装/配置；不撤销其他人的firewall、桥或运行状态。 |

完成要求：源码合同/renderer针对性测试、每项真实canary原始命令/UTC/源码与制品SHA/退出、可信宿主proof、清理与独立复核全部满足；真实失败先保留，不改成模拟PASS；输入整run不可变与controller/backend crash/restart恢复两项都必须通过，不能只完成正常路径。每机/每profile产物写入现有原生证据流。只有满足这些条件才可称**该目标机初始禁网公开工作负载的原生执行隔离已验收**；完整单位unit_zone须分别核对bot-01/bot-02及所需层次与时效，不能以单机canary或UM870 VM证据替代；不在此声明HW-P3完成。

## 6. 追溯与本草稿界限

源码图：`reports/local/v34-wave6/unit-zone-native-integration-readonly/`；范围核对：`reports/local/v34-wave6/unit-zone-accepted-scope-readonly/`。后者仅在本机HEAD `4602ddb…` 的427件已跟踪公开文档中未找到覆盖accepted证据，未证明远端/其他分支全局不存在。两份材料均不是接受决定。本次未SSH、运行native/测试/网络、分配BET、commit/push或修改原生树；只保存待审设计。
