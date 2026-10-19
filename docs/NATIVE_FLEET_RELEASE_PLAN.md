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
