# 原生巡检固定版本安装与切换计划（N4）

2026-10-20。前置：N2动作门禁、N3缓存读者已离线验收并独立审查通过；本计划不证明已部署或切换。

## 当前证据与方案

MBP为原生源码权威，六个旧目标摘要与原cron摘要未变；watch每小时41分、metrics每小时33分，当前均调用旧入口。旧writer不使用新锁，不能靠N2锁消除跨版本并发。

live名单尚无v2 schema和逐动作授权。N2不能直接使用它执行。活跃源码/N3基线的dashboard取脚本邻接策略，inventory与SwiftBar引用旧repo策略；N4-A据此统一绑定，实际修正和非活跃安装见文末记录。两端SwiftBar实际插件目录只有sync/hub，尚未证明proxy-fleet由GUI加载；不能把源码存在当安装证据。

比较三种方式：直接修改共享dotfiles会同时影响现有调用者；修改全局clash repo链接还会牵动非fleet配置；采用独立固定版本目录能限定安装范围并保留旧入口。选择第三种，先完成非活跃安装，不修改全局repo或共享dirty树。

安装形状为`~/.local/share/native-fleet/releases/<release-id>/ClashConfig/`。完整代码九文件、私有策略、固定Python及PyYAML依赖分别记录摘要；release-id由完整安装清单和策略、依赖摘要形成。代码与策略不依赖当前工作目录或环境变量兜底。生产入口切换另有回执。

## 实施顺序与验收

| 批次 | 改动与产物 | 验收及独立审查 | 不满足时 |
|---|---|---|---|
| N4-A | 从净化N3派生inventory/SwiftBar，fleet策略、维护和登记数据统一绑定脚本realpath邻接fleet.yaml | 两源SHA、限定diff、symlink/cwd/环境纯路径合成检查；cache-only早分流及退出码不变 | 不合入候选，不改live |
| N4-B | 完整九文件固定归档、私有v2策略与独立Python依赖；建立非活跃版本目录 | 源/目标逐文件SHA、权限、解释器与依赖版本；只执行显式cache-only，缺sidecar如实UNKNOWN | 保留失败材料；不激活入口 |
| N4-C | 明确通知/端口迁移及所有实际调用者，准备私有备份、唯一writer切换和原cron变更候选 | 精确目标/动作/消息范围；旧/新并发窗口、两个调度点及缓存发布配对；具体回退材料 | 保留原周期，不静默丢失功能 |
| N4-D | 按固定安装pin先切一个调度点，再验另一个；记录真实运行与恢复 | 真实时间、实际启动路径、策略/helper/缓存摘要；消费者独立验证；故障、非零与UNKNOWN可见 | 停止后续切换，保留证据和当前数据 |

每批由独立实施者和审查者核对。已通过的N2/N3矩阵不重复；新增绑定、安装和切换仅验证本次变化及必要故障路径。CI的语法/摘要检查不代替现场运行。

## 策略与资源约束

- 新策略采用`native-fleet.policy/v2`，只使用已审helper支持的字段；不自行加入groups等未知字段。
- mac-mini→mini仅作精确join；aly维护、embp2014可选属性保留。gcp/Studio只登记，allowed_actions为空；未准入资产不因旧脚本曾探测就获得新授权。
- 自动命令执行不随配置筹备开放；不为所有节点填入command。实际读系统事实与控制/业务操作分开授权。
- 私有端点和身份路径只留本机受限文件，不复制密钥或凭据，不入Git。SSH复杂路由单独审阅，不能通过丢弃代理字段强行直连。
- 每目标15秒含清理，串行整批可更长；编译与模型评测继续分窗口。本阶段无模型、端口探测或新周期。

## 回退和完成边界

切换前保存原cron、入口链接、旧代码及缓存配对的私有快照，目录700、文件600并核SHA。原consumer含敏感回退，仅留受限原件，不导出秘密diff；回退不得重新启用硬编码凭据逻辑。恢复只针对具体入口和条目，不做全仓reset，不覆盖其他新编辑或删除恢复原件。

非活跃版本存在、cache-only通过、一次SSH成功或CI绿色，都不表示周期链已切换。N4完成必须有实际启动pin、唯一writer、策略与reader一致、通知/端口覆盖决定、真实调度和恢复证据。mini旧iCloud入口单列后续迁移，不随MBP隐式同步；正式OMO任务和生产Writer仍由原生权威管理。

## N4-A/B实际交付记录

2026-10-20 01:17 CST，MBP独立目录已完成非活跃安装，状态`STAGED_INACTIVE / activation_enabled=false`。代码来源提交`e46d01d30e654baabc24e94e622ba030de2cf136`；完整九文件manifest SHA为`6a60e064bfabe5fcf0ca834f54cefc5ac5ffbd830346687df0472dea8c5e4868`，候选见[代码包](../ops/native-fleet/n4/README.md)。release-id为`a527609b52193e3d960a1587925a2c3bb4dab3eef64d7766603e75a45eb1df86`，策略SHA为`e39105ddc3847c8c4ae6c46e1ab752b84b6ccc0e3eb1bb6fdcc183930216a71a`；私有策略正文不入Git。

独立venv使用已核Python3.15.0及PyYAML6.0.3的17份纯Python文件，没有下载或编译；解释器仍依赖固定Homebrew Cellar路径，不能称全自包含。watch/metrics计划各14项（9项等待显式意图、5项跳过），cmd全部14项跳过，均退出0，未连接或写运行状态。三个cache-only入口实际退出2/UNKNOWN：原legacy缓存没有两个reasons sidecar，没有伪造成功或刷新时间。

root另行只读复核了九代码SHA/模式、14项策略矩阵、17份依赖SHA、release-id规范输入、原cron和五个入口链接、live策略摘要，均符合回执。私有安全摘要追加在`reports/local/native-fleet-stage/`，完整操作回执仅本地保留。

N2原wrapper仍选择全局Python，本次计划命令由新venv绝对Python直接执行；普通N3入口没有运行。后续C/D仍需固定真实启动方式、通知/端口迁移、并发窗口、真实调度与恢复验收；现有周期和live入口未切换，mini旧链未改。

## N4-C1固定启动器与非活跃安装

新增[固定启动器](../ops/native-fleet/launch/README.md)，源码SHA为`55f4df32d7c6de1526669c1ce6c217dc9db8642453cf725796e2fa2dee671cba`。八个固定模式仅提供三个plan、三个cache读者和两个受准备标记限制的collect入口；没有任意参数透传或command执行。当前两个准备标记必须为false，collect在child前拒绝。

启动器核验既有release、九代码、私有策略、固定Cellar解释器、venv配置及17份PyYAML摘要；runtime四处目录只接受已在MBP只读确认的固定名称集合。额外启动配置、符号链接绕行与实际解释器解析不一致均拒绝。Cellar标准库、动态库和系统加载器仍为外部依赖，逐项稳定检查不等于抵御同UID持续并发改写的原子封印。

离线候选经过实施、两轮定点修正及独立复审，Spec/Quality均APPROVED。最终修正的56项定点合成中，52负例零child、4正常正例通过；此前94项接口/绑定检查与208项首次修正检查分别保留原源码版本证据，未将它们当作最终源码全量重跑。Ruff、Python3.9 AST及仓库检查通过。合成宿主/运行时/child替换均已披露，不能替代真实MBP验证。

2026-10-20 02:28 CST，MBP已安装新的独立非活跃版本，状态`INSTALLED_INACTIVE_ACCEPTED`，两个准备标记均false，SSH配置字段均null。新release-id为`b3200edc3b50bdd2452cf2f0ce83e78f30e4e28439a59ede64ccdab207bd06dc`，source HEAD为`f715701192ef292bd88a8d382ea308fc7e7b310d`；代码manifest仍为同一6a60版本。新venv的三个Python链接直接绑定固定Cellar，cfg home同样固定，17份纯Python依赖从已核旧runtime复制；未下载、编译或安装pip。原A/B版本a527及其runtime保留。

两次此前预检分别因旧venv使用opt中间链接、Cellar父目录组可写而拒绝，均未创建版本目录。随后只将MBP `/opt/homebrew/Cellar` 自775收紧为755，保留owner501写权限，没有递归改权限或修改软件文件；原权限与回退记录存MBP受限目录。此项属于机器权限基线；后续若重新引入组/他人写，或路径、所有者等不再满足校验，启动器会拒绝。

安装目录内README是source f715的冻结快照，SHA为`9f232d3af72f4d6db2c683ddf3dbeb4070f87da2f8aad71e746ceb345aba4b6b`；本仓公共README随后仅更新状态入口。启动器源码SHA仍为55f4，未改写已安装快照或用最新导读摘要替代原验收记录。

新私有单参数入口实际执行3plan均退出0：watch/metrics各14项、9待动作5跳过，cmd14跳过；3cache均退出2/UNKNOWN，原reasons sidecar缺失保持原样。两collect模式实际INACTIVE/2，三个wrapper参数负例ARGUMENTS/2；没有执行真实collect，且未做OS进程跟踪。动态执行回执与静态安装manifest分别存储，没有用新结果覆盖准备凭据。

安装过程九类旧基线前后摘要全部相等，包括cron、五链接、live策略、六旧脚本及三个缺失helper的状态、四cache、原release/runtime、current与解释器。root另行SSH核验38个launcher文件（含最终receipt）、九代码、17依赖、新cfg及直接链接，并对照实际日志计数、原cron/入口/策略/source。最终receipt SHA为`7d06fbf4464c367c8328f923b9ee1f4cb597250cd12919093e0e336efad5685d`，独立读回通过；白名单回执追加在`reports/local/native-fleet-launch/`。

当前固定入口只存在于MBP私有版本目录，未切换全局bin、cron或SwiftBar。N4-C/D的通知、端口、唯一writer、真实周期与恢复仍待完成；mini旧链未改，cache UNKNOWN不代表健康通过。

## N4-C2接续实施

2026-10-20 MBP现场核对补充见[Studio/SwiftBar状态记录](2026-10-20-STUDIO-SWIFTBAR-STATUS.md)：SwiftBar未加载舰队插件，legacy缓存存在但C2 reasons sidecar缺失。此次只刷新Studio健康回执和资产观测，不改变MBP旧周期、缓存writer或插件目录；Task2B路径合同未完成前不安装或切换。

[C2实施计划](../.omo/plans/2026-10-20-native-fleet-c2.md)将后续分为完整离线watch与只读展示、固定启动与非活跃安装、真实周期切换三个任务。新版本保留同一watch、同锁、同legacy/reasons发布；独立端口授权不从services描述或watch许可自动推导。通知先计算变化，发送保持disabled；接收人未定时migration_ready仍false。

已只读核对C1私有policy SHA及services结构：14节点，12行有services列表，15个描述中14项符合TCP端口前缀，bj-aly一项仍需审阅；gcp/studio无services字段。上述是迁移线索，不是端口授权或真实探测证据。旧N4/C1、cron和现场入口保持原样；C2源码和运行状态分别以其后续审查与实际回执为准。

[C2完整离线候选](../ops/native-fleet/n4-c2/README.md)已实现并通过独立复审，源码manifest固定为`2204efa97854bbdfa3bf0b0ddd55e5d7a39e3a296e7be9899490afec2f195bbc`。四项Important已关闭：optional独立授权、合法库存null alias、共享绝对deadline和已知失败recovery阻断。35项合成测试通过，新增8项另以本机实际Python3.9.6通过；三种reader、同锁单次publish、回滚及零连接负例有离线证据。源码检查单独固定C2摘要，旧N1–N4和C1不变。

C2测试未运行真实舰队SSH采集、TCP探测、通知发送或现场恢复；前置管理SSH只读取了已固定policy的安全结构。固定启动器源码的后续状态见下述Task2A；C2非活跃安装与Task3实际周期尚未验收，不能用离线通过替代C1现场版本或实际周期验收。

源码提交`ce7a5b395b88884fc3331b0c293dbc11fe79eff9`已推送Draft PR1，精确push run 39310640076与PR run 39310649895均success；Studio源码副本已同步同提交并通过project_check。净化分发回执追加在`reports/local/native-fleet-c2/`，保留代码pin、独立审查与合成测试范围，不刷新舰队观测时间。现有被动摘要尚未消费该schema。

[固定启动与非活跃安装子计划](../.omo/plans/2026-10-20-native-fleet-c2-launch.md)将Task2分为A源码/离线门禁与B一次实际安装/独立读回。v2绑定九代码、P/C、launcher、cfg、解释器和17依赖；输入、静态准备manifest与动态验收分离，摘要不循环。[Task2A源码](../ops/native-fleet/n4-c2/launch/README.md)已完成并通过独立Spec/Quality审查，无遗留问题；Task2B现场预检与一次安装单独验收，本源码分发不证明现场通过。C1与Task1冻结；两个false、端口禁用、通知disabled及旧周期保持。

新launcher源码SHA为`ede669e3faebc74796429ce1e5bc45de46af2736e8ecca8f0b44add75dfeb309`。实际Python3.9.6与3.15.0各18测试方法、145次fixture main和11次help/坏argv main通过；每版本6次受控真实helper子进程与27次同进程接线均仅合成数据。fake host/Cellar/17文件/YAML及bootstrap已披露，不证明现场Y/PyYAML。root在mini实际CLI另核help/0与错误宿主HOST_UID/2；不是MBP身份或OS进程跟踪验收。原37文件字节/权限保持，新checker只做AST/常量/仓内文件检查，不执行launcher。

源码提交`792f4f9d43ce4a8990b5ddc45127bb3a35abc826`已push，精确push run 39318090077与PR run 39318100186均success。Studio受身份/原HEAD/clean门禁保护，仅FF源码并执行仓库检查，额外核对新launcher原字节SHA；runtime_changed=false、c2_installed=false。源码、静态准备、真实调度分开记录；新source-stage回执不在既有ops_digest消费范围内。

### Task2B现场准入状态（2026-10-20）

一次私有安装包已完成独立审查。最终成功回执先验证候选再原子发布，额外文件完整入账，三种cache格式校验状态与exit关联；三项Important均关闭。实际Python3.9.6与3.15各49项新installer合成测试通过，包含真实Darwin发布原语；这些结果不表示MBP新版本已安装。

四批现场尝试均在首写前拒绝，未创建新版本。只读核对中原文件与cron保持一致，新目标路径不存在；home/日志父目录stamp持续变化，40秒观察捕获日志目录5次变化。一次FILE_CHANGED尚未复现具体路径。失败批次与原版本保留，没有关闭检查或停止旧任务。接续工作是同时复核installer及固定launcher在活跃目录下的读取合同，见[具体计划](../.omo/plans/2026-10-20-native-fleet-c2-launch.md)。现场八模式、独立读回、激活与真实周期仍未验收。

上述新目标不存在的最近只读观察时间为`2026-10-19T21:14:36.186247Z`；快照摘要及四批拒绝的范围见具体计划。这是历史观察时间，不由本页修改时间延长。
