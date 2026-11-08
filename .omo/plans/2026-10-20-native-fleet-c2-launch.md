# C2 Task2：固定启动器源码与非活跃安装

> **收口判定（最后核对日期 2026-11-08）：【并入当前主线】** —— 本计划未完成项（新鲜身份／保护对象核对、一次非活跃安装、独立读回）已按用户「继续方案C」的选择并入 `2026-10-20-native-fleet-c2-path-contract.md`（本文件末节自述「用户已选择继续方案C路径合同」）；四批现场尝试首写前拒绝的记录保持历史不改写；⚠ 本计划【不可】标【完成】（新版本未安装，见 `docs/NATIVE_FLEET_RELEASE_PLAN.md` 的 Task2B 现场准入状态），也【未】被放弃。

归属既有C2计划Task2、I3。使用subagent-driven-development：fresh实施、独立Spec/Quality审查、Important同批fresh修复后定点复审。基线f780f945f89a007b564c41fec3b450828c111196。

## 全局约束

- 不修改N1–N4、C1固定启动器、C2 Task1九代码/manifest或现场旧链；不新增Writer、Broker、网关、状态库或调度器。
- 实施在独立worktree。Task2A仅新增ops/native-fleet/n4-c2/launch/native_fleet_launch.py与README.md，并增量修改scripts/project_check.py；root负责计划与导航。新文件不进入已冻结Task1 manifest，避免循环摘要。
- Task2A只用合成输入、fake host/child；不SSH、联网、安装依赖、编译、读取原policy/SDK/账户/consumer、发送通知或真实refresh。私有测试和结果放ignored目录，不新增tracked tests。
- Task2B必须在Task2A通过审查后，先在MBP做新鲜只读身份/权限/形状核对，再冻结一次安装payload。只创建新路径，不覆盖、清理或修复旧版本/原件；现场漂移先停本次安装。
- activation_enabled=false、migration_ready=false；C2政策固定ports_enabled=false、空port_grants、notifications={mode:disabled,decision:PENDING_RECIPIENT}。不从services推导授权，不因未答通知问题而默认发送或切周期。
- 代码、一次安装、真实调度分别验收；离线门禁不冒充OS进程跟踪，非活跃安装不证明当前采集/端口/通知/业务成功。

## 固定接口与摘要依赖

沿用C1固定八模式：plan-watch/plan-metrics/plan-cmd、cache-dashboard/cache-inventory/cache-swiftbar、collect-watch/collect-metrics。launcher只接--manifest绝对规范路径与一个模式，无任意argv/环境绕过/发送模式。无参或单独--help在host/显式输入读取前返回0；坏argv/相对或非规范manifest路径返回2且零读/零child。

host保留真实UID/eUID501与Mac17,6检查，collect双flag门禁在读取SSH/policy/cache、runtime/helper导入和任何child前拒绝。生产不暴露fake-host选项。C1安全读取、目录/权限/owner/稳定快照、固定Cellar、逐跳链接、._pth拒绝与纯17文件PyYAML边界原样继承，不因新schema放松。

CODE_PIN绑定C2 manifest原字节SHA2204efa97854bbdfa3bf0b0ddd55e5d7a39e3a296e7be9899490afec2f195bbc；YAML_PIN保持a2f3be34b7316c6a745702af9371e0642ee97f67dcedea66b9bcf2d0406db221。完整九文件的集合、每项字段/摘要/执行位、manifest schema/stage/父pin/审核/两个false均须严格检查，不只相信旧status字符串。

令B为目标home/.local/share/native-fleet，I为release-id，R=B/releases/I，V为B/runtimes下本次新名字，D=B/launchers/n4-c2-I。P=R/ClashConfig/fleet.yaml、C=R/ClashConfig/fleet-c2.json，S=home/.local/log。实际launcher、code-manifest.json与launch.json必须固定同处D；C由R推导，不透传任意路径。静态receipt的computer_name固定mbp；launcher实际host边界沿用UID/model，真实ComputerName由安装前独立preflight核对。

launch schema=work-agent.native-fleet-launch/v2，exact十八字段为C1十七字段加c2_policy_sha256。保留launcher/release/install/runtime/interpreter/cfg/P/17依赖pins与SSH null/固定path+sha类型；strict JSON拒重复键、非有限数、未知key、bool代int。完整字段与八argv公开写入新README，不能只引用私有报告。

inputs schema=work-agent.native-fleet-install-inputs/v2、stage=N4-C2，exact字段：schema、stage、source_head、code_manifest_sha256、code_sha256、policy_sha256、c2_policy_sha256、launcher_sha256、interpreter_sha256、pyvenv_cfg_sha256、pyyaml_files、runtime_content_sha256。source_head为实际新launcher源commit。code_sha256为冻结九项映射；runtime_content_sha256聚合解释器/cfg/17依赖。canonical沿用json.dumps(sort_keys=True)默认分隔与ensure_ascii；I=SHA256(canonical(inputs))。

inputs不含I/R/D、时间、静态receipt/launch.json/动态receipt hash，避免自引用。静态installation-manifest schema=work-agent.native-fleet-installation/v2、stage=N4-C2、status=STAGED_INACTIVE、两个false、uid/model/computer_name/created_at/source_head/release_id/release/runtime/inputs/preparation_boundary，exact字段与类型；preparation_boundary=STATIC_PREPARATION_ONLY_MODES_NOT_YET_RUN。launch引用静态receipt hash，静态receipt不引用launch。v1或补schema旧receipt、任一pins/cfg/聚合/host/path不一致均拒绝。

launch与静态receipt两flag必须一致且本profile均false。collect true/true仅用于离线验证后续不能绕过静态准备合同，不能使本次STAGED_INACTIVE版本真实采集；未来激活需独立评审的合同。C的exact disabled profile仍须校验fleet_sha256=P的实际pin；P保留14ID/alias及watch/metrics/command原许可上限。

watch的plan/collect builder才加--c2-policy C，metrics/cmd不得添加。三cache builder都必须追加冻结fleet_native helper SHA与C2 policy SHA；inventory仅另加--inventory-yaml P。固定native参数/timeout15/ssh binary/state/cache路径及C1无shell、stdin=DEVNULL、真实返回码保留。plan placeholder仅确认不存在，禁止读SSH数据；cache UNKNOWN/2或NOT_MIGRATED不能改绿/写基线。

## Task2A：源码与离线门禁

- [x] 私有red证明缺少C2固定入口，再实现新launcher、公开README和checker；不改C1，源码不import helper做验证或执行业务逻辑。
- [x] 合成main全链覆盖零读help/坏argv、双flag四组合零child、精确八argv、真实rc/信号、所有v2/hash/集合/类型/host/path交叉约束和disabled profile。
- [x] 继承新launcher的runtime/._pth/逐跳symlink/owner/mode/大小/读取漂移负例；验证错旧receipt、旧九文件/旧helper、缺C2 pin/cfg/runtime聚合、政策越权/端口非空、通知非disabled均在child前拒绝。
- [x] 新入口与合成九文件/策略/runtime组合实际跑3plan与3cache（child受控），缺/旧/错pin/future/stale/recovery均失败关闭；不产生真实SSH/socket/发送或四cache写入。相同canonical输入同I，敏感输入变化导致I变化，无循环依赖。
- [x] 实际Python3.9.6与3.15运行相关私有用例；AST3.9、Ruff新增内容、project_check、diff和原冻结文件字节/执行位检查。不重跑已完成Task1/ops-evidence矩阵。
- [x] fresh独立Spec/Quality审查，Important用fresh fixer同批修复并定点复审；root再集成/源提交/精确CI，保持Draft。本批无遗留问题；源码792f4f9已通过push39318090077/PR39318100186，Studio仅同步源码。

## Task2B：一次非活跃安装与独立读回

- [x] 先MBP新鲜只读preflight：UID/eUID/model/ComputerName/home、固定Cellar及父权限、旧runtime/17依赖摘要与cfg、原cron/五links/current/C1/cache/source/live policy摘要基线、新目标不存在。只输出净化形状，不读原consumer正文，不为通过而现场升级/改权限。每次观察均保留时间；通过预检不表示后续仍静止。
- [x] 根据已审新源码commit与preflight冻结私有payload、runtime新名字、禁用C与所有pins；脚本只新建R/V/D，失败留材料且不伪造ACCEPTED，不覆盖/删除。双版本各49项新installer测试、三项Important修复与独立复审通过。
- [ ] 自然窗口的多周期观察与完整预算尚未取得，保留未完成；用户已选择推进[方案C路径合同](2026-10-20-native-fleet-c2-path-contract.md)，后续按该子计划修订保护视图并验证，不通过放宽观察器参数获得安装准入。
- [ ] 新合同通过审阅后，用固定目标/源码/数据pins完成新鲜身份与保护对象核对，保留原始观察和比较投影；不得静默刷新受保护对象基线或复用旧失败批次。
- [ ] fresh独立审查实现、数据绑定和停止状态，root再按实际证据决定一次非活跃交付；四次首写前拒绝保持历史记录，不清理批次或暂停旧任务抢窗口。
- [ ] 仅实际运行3plan/3cache及2collect拒绝和wrapper负例；dynamic receipt与静态receipt分离，逐文件pins/权限、stdout/stderr hash及真实exit、原基线前后相同。未知cache如实记UNKNOWN；OS未跟踪则明确NO_OS_PROCESS_TRACKING。
- [ ] root独立读回新版本及旧基线，追加净化交付回执、文档与源码分发；Task3通知/端口逐目标授权、唯一writer/真实周期/恢复继续未完成，不能据本批关闭总N4或阶段Issue。

### 2026-10-20 现场尝试记录

四批均保留各自输入与失败回执：三批为BASELINE_DIRECTORY_DRIFT，一批为FILE_CHANGED，未进入新目录创建。只读对账确认原102项文件/链接/缺失项与cron相同，新目标不存在；差异集中于home和日志父目录stamp。40秒只读观察捕获日志父目录5次名字或metadata变化；两次连续SSH连接本身未改变这两个目录。FILE_CHANGED的具体路径未复现，不推断为某个已定位文件故障。

最近一次上述只读观察为`2026-10-19T21:14:36.186247Z`，快照SHA-256为`738f1375c962606f7ee92036094fd92199e6389024d0e66826865320072738ad`。它证明当时的新目标不存在与对账范围，不保证随后目录保持静止；第四批仍被门禁拒绝。

后续复核同时覆盖installer和已冻结launcher的父目录读取合同，发现仅放宽installer不足以保证八模式稳定运行。

### 2026-10-20 自然窗口真实观察（两次尝试）

第一次观察（已审修订版工具）：SCHEDULE_LATENESS拒绝，完成39个样本，首末样本跨度约38.24秒；log目录4次事件。调度迟到累积超过250ms；这些输出不证明每次采样消耗约8ms CPU，也未测出具体开销来源。

第二次观察（v3候选，运行前未完成独立复审）：PATH_MAPPING_DRIFT拒绝，完成18个样本，首末跨度约17.12秒；已完成样本中的log目录3次事件。错误未包含具体失败路径，不能据此将采样内漂移定位到log。后续shell采样30次得到4条不同记录，其中首条为初始状态，因此只有3次观测间变化；这些都是采样观察，不能证明间隙中无活动。

**更正先前结论**：上述短时观察未完成两小时多周期采样，不能证明自然窗口不存在或方案A不可行。八模式各30秒与三个wrapper各5秒的255秒是子命令超时额度之和，不是安装最低耗时或完整流程硬上界。近期文件mtime和文件名不能独立证明具体writer归属、写入周期或暂停影响；相关进程归属仍未定位。

此次真实观察前在MBP的native-fleet目录新增了window-obs-20261020目录、工具与输出文件；它是观察工具落盘，不能再声称这阶段远端零写入。旧安装前快照不会自动覆盖此变化。原始两次输出、v3候选和失败结果均保留；后续必须在明确保护范围下重新审议基线。

用户已选择继续[方案C](2026-10-20-native-fleet-c2-path-contract.md)。初始64a913d之后，launcher的FD读取修订已以6b23da6提交、常规独立复核与push CI通过；真实导入候选的合成验收已补，目录枚举返回集合，其他native文件保持冻结。完整launcher/installer/readback的保护合同仍待C3同步，再生成新inputs/I/路径。原先复制函数的演示和未exec_module的模块构造不构成launcher行为测试；新验收的具体范围及同UID/child交接限制以方案C子计划为准。cache helper及recovery保护的现场行为继续在后续完整流程审查。

完整包与源码审查通过不等于现场可用；新版本未安装，八模式现场结果和独立读回仍未取得。设计依据见ignored私有报告`.superpowers/sdd/c2-launch-task2b-live-directory-design.md`（DESIGN_ONLY，不是安装批准）。
