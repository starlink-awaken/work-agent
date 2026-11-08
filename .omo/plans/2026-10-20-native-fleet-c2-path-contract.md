# C2方案C：文件路径访问与保护视图修订

> **收口判定（最后核对日期 2026-11-08）：【待用户裁决】** —— 本文件自述 `NOT_DEPLOYABLE`：launcher 源码已独立复核，但 installer/readback 的新版保护合同「继续实施」、C4 的「一次非活跃安装＋独立读回」未做 ⇒ 既不是【完成】也不是【放弃】（用户已明确选择继续方案C）；⚠ 缺什么证据才能收口：installer/readback 新版实现 ＋ fresh 独立 Spec/Quality 审阅通过记录 ＋ 目标 MBP 一次非活跃安装的成功回执与 root 独立读回 ⇒ 补齐前需用户裁决是继续执行本路径还是终止。

状态：LAUNCHER_SOURCE_REVIEWED / INSTALL_DATA_IMPLEMENTATION / NOT_DEPLOYABLE。用户已要求继续方案C；本计划承接[Task2B](2026-10-20-native-fleet-c2-launch.md)，不另建正式任务队列。

## 事实与当前缺口

原固定启动器源码792f4f9及其安装材料保持历史范围。初始候选64a913d只改launcher的祖先stamp比较及快照格式；其push CI 39343169861成功仅证明当时仓库检查通过。后续修订的launcher原字节SHA为`605c3bf0d68ed12388d735a98bc641fab1abcbacaa1e1f24897d6cb5a5b55a4a`，常规源码独立复核通过；installer/readback尚未修订，不能据此安装。

两个短时观察均拒绝，无法支持“长期窗口不存在”或“方案B必须停止大量服务”的结论。255秒是部分子命令超时额度之和，完整耗时未测。当前推进C是用户选择，不以排除其他方案的未证实断言为前提。

初始候选的四处缺口及当前处置：

1. 原绝对路径访问没有FD锚定；新launcher已逐层保留目录FD，以相对basename执行实际访问并前后核映射。installer/readback仍需独立实施。
2. 原共享集合过宽；新launcher仅在host_home成功后启用精确home/log，根、`/Users`、`.local`保持严格。
3. 原枚举返回None；新launcher始终返回集合，runtime精确集合检查保留。
4. 四cache由`build_command → fleet_view → fleet_cache`读取，launcher不直接pin其内容。helper配对摘要与recovery逻辑未改；它们及子进程绝对路径交接仍需在后续完整流程验收中核对，不能由源码pin代替现场结果。

早期竞态复现环节被自动安全审查拦截，提示可能涉及网络安全风险，未产出通过结论。后续的静态审阅与普通确定性文件API验收已由独立审阅者复跑；该范围内Spec/Quality通过，不代表完成被拦截复现或证明同UID隔离。

实施者与独立审阅者均在Python3.9.6/3.15.0各运行27组合成检查；补充的2条用例真正读取LOG子文件，并与取消共享例外的严格控制例对照通过。初次兄弟目录用例的覆盖缺口作为Minor留档后关闭，原报告未改写。测试真实导入当前源码，host/UID、Cellar、CODE_PIN/YAML_PIN及安装路径为合成替代，零真实helper child。Ruff、AST3.9、仓库检查及37份其他native文件冻结比对通过。回执留在ignored的`work-agent-c2-fd-20261020/reports/local/`工作区，后续source提交及现场证据分别绑定。

源码提交`6b23da618f3e1d24c63a1469b705589136333f26`已推送现有Draft PR，push CI `39408542890`成功。Studio经身份/原HEAD/clean检查后仅快进源码、执行仓库检查并核launcher原字节摘要相同。root在mini实际CLI另核help/0与坏参数ARGUMENTS/2。`2026-10-20T10:33:06Z`记录的源码分发回执为ignored的`reports/local/c2-path-source-20261020/20261020T103306Z.json`，SHA为`072530ed947130e542667cc24e52bc63b03fc601bbdf09211f8021445e93d718`；这不是现场运行或安装回执，既有被动摘要不消费此schema。

## 修改合同与实施顺序

### C1 明确保护对象

- [x] launcher共享祖先例外限定为host_home成功后的精确home/log；其余祖先默认严格，禁止可配置的任意例外路径。installer/readback的同一约束在C3接续。
- [ ] 共享祖先保留dev/ino/type/uid/gid/mode及安全权限核对；仅其无关子项变化可在声明范围内被容忍。原始完整元数据与比较投影分别保存，回执明确不再声称全部祖先stamp未变。
- [ ] 原99个命名旧对象、C1子树、cron、五links/current、Cellar/seed和全部冻结来源仍保留明确保护；四cache内容/stamp及recovery名字不能作为无关活动忽略。三新目标直接父目录只容许各新增自身一个孩子。
- [ ] 核对观察工具已在MBP的native-fleet目录新增目录的影响；新旧基线分别绑定时间与范围，不覆盖原快照或自动吸收未审变化。

### C2 实现新launcher路径访问

- [x] 从可信根逐组件打开目录，保留O_DIRECTORY/O_NOFOLLOW的FD和完整身份信息；访问basename时使用dir_fd，不在实际读取时退回绝对路径解析。
- [x] 读取采用O_NOFOLLOW/O_NONBLOCK、类型/权限/大小检查、完整fstat前后比较及原字节SHA；目录枚举返回集合，runtime精确孩子、17份依赖及三个直接Cellar链接继续验证。
- [x] 读前/后核对命名路径到锚点的映射，错误或不可验证时拒绝；逐一尝试关闭保留FD并传播关闭错误。源码与README明确FD并非同UID写入隔离或跨文件事务；child绝对路径交接的剩余限制在后续完整流程验收继续审议。
- [x] 真正导入并运行候选模块的合成验收覆盖正常共享目录活动、严格目录变化、文件摘要/权限变化、链接和非普通文件拒绝、runtime集合、八模式参数及inactive零child。所有fixture只用合成数据，两个版本与独立复跑结果见前述范围。

### C3 同步installer与独立readback

- [ ] 修改request/baseline/receipt的保护视图版本与解释，使原始观察、共享祖先投影、严格目录及命名对象集合可以独立核对；精确字段和schema版本在实现前冻结。
- [ ] installer所有新建和发布操作使用对应目录锚点，保持排他创建、完整artifacts、原子不覆盖发布和COMMIT_OUTCOME_UNKNOWN协议；失败保留新材料，不清理或复用路径。
- [ ] 独立readback用独立实现核同一版本保护视图、新树完整集合/权限/pins、模式日志与19字段回执的继承或显式升级。原installer的49项发布/失败测试与新增读取约束一起验收。

#### C3设计复审与当前实施范围

一次独立静态审查发现四项Important：必需审计材料缺传输通道、旧来源与差异集合不闭合、安装准入拒绝规则与reader当前漂移分类冲突、attempt及reader输入未定义。修订在设计层补齐四项及三项Minor，定点复审允许受限T1a实施；真实来源与平台、运行行为尚未验收，生产安装合同未冻结。

当前采用的候选接口如下。表中省略`work-agent.native-fleet-c2-`前缀，数量仅帮助审查；实际准入仍逐字段、集合和摘要关系核对。

| 接口 | 版本 / exact字段数 | 语义边界 |
|---|---|---|
| install-request / install-bundle | v3 / 12；v3 / 8 | bundle新增materials exact4，承载retained inventory、legacy extract、approval及能力证据原字节；canonical与原字节摘要分别核对 |
| protection-scope / preflight / observation / protected-view | v1 / 10；v3 / 9；v1 / 7；v2 / 7 | raw完整八字段/names保留；精确H/S共享、其他严格、三父目录单孩子增量；首写前父目录仍核完整stamp |
| baseline-reconciliation / retained-inventory / legacy-extract / reconciliation-approval | v2 / 10；v2 / 7；v1 / 7；v1 / 6 | 本机adapter与root负责逐原件提取和批准，remote/reader独立核冻结派生物，不声称读过未传输原件 |
| fd-capabilities / capability-evidence | v2 / 9；v1 / 6 | 必需能力全部true，双Python覆盖三个父目录的唯一文件系统集合；Mini合成证据不替代MBP |
| stage | v3 / 20 | 显式升级旧19字段动态回执，新增protection；launcher18/static15/inputs12保持原接口 |
| attempt / transport-summary / install-envelope | v1 / 14；v1 / 8；v1 / 3 | 传输前排他保存一次性marker，明确失败与UNKNOWN；程序body摘要不含已审driver注入的数据前缀 |
| readback-config / readback-input / current-observation / readback-result | v3 / 12；v1 / 7；v1 / 8；v3 / 12 | 独立Git来源与一次attempt绑定；当前Fact union可记录确定漂移，不放宽安装准入；读取不确定保持UNKNOWN |

首批T1a-1已在独立worktree开始实现严格JSON、scope、安装raw observation、保护投影和首写前/写后比较；当前未有实现验收结果。后续继续材料与跨pin校验、T1b逐原件adapter对账、T1c交接、T2安装器、T3独立reader及T4完整验收。空新增/零差异的静态样例不覆盖非空子树、absent派生、NOT_CAPTURED或实际reader状态行为；这些项目需在各自实现中验证。旧49项、launcher27组及Mini API结果不重复计为本批通过。

T1a-1首轮候选源码SHA为`7f38b0b0a4feec0c1fe07354e2fc828c928fca075935da8d30ac9d110b9aad52`，双Python各19项测试通过；独立审查仍发现1I/2M：根路径整树声明未核全部后代、targets上下文缺字节上限、子树覆盖目标父目录时拒绝合法AFTER。原候选未获验收，三项在全新私有候选中修复，原代码/测试/失败输出保留。独审报告SHA为`4700680932c50d21be8b0dc25cf755bad9e3b8e7fa7510daeaefa0623ab596cf`；测试全绿没有覆盖这三项，不能据此跳过修复复审。

absent的两个域保持分明：安装raw与protected-view的Object仍为`{exists:false}`；T1b对账事实原子才按`exists=false`派生`OBJECT.type=absent`，不向原始Object增造字段。该作用域解释经独立审阅者核对原条款，尚不代表T1b派生已实现。

固定设计输入为ignored的`c2-c3-contract-design-20261020/REPORT.md`与`c2-c3-contract-v2-20261020/REPORT.md`，原字节SHA分别为`45ba6ade41b11983852cfa3a62cad4d01509709bfc944b139c45fd26c9fc9606`、`ae8aa1b1c8008cd9a3c6d398106af8c402d81db7e8a1e023f53919e07e39d076`；前缀为`.superpowers/sdd/`。独立复审`c2-c3-contract-review-20261020/REVIEW-V2.md`的SHA为`6bda5a7ddfed34c16f9263873c59d713504b405c35fa4c96d3964c4d6b742e30`。这些是本批设计来源，未改变任何真实基线、安装目录或正式任务状态。

### C4 冻结与一次非活跃交付

- [ ] fresh独立Spec/Quality审阅通过后，root核对真实行为测试、相关lint/AST/仓库检查；旧代码测试不替代新路径实现的验证。
- [ ] 按新源码commit/launcher SHA/保护合同生成新inputs与release ID，R/V/D使用新名字；九文件manifest、P/C权限上限及两个false不因路径修订变动。旧批次和原件保持独立。
- [ ] root在目标MBP按新合同完成新鲜身份/权限/基线核对后，执行一次非活跃安装及独立读回；失败停止并留证据，不自动刷新或重试。

真实采集周期、通知/端口和入口切换仍沿母计划Task3逐项验收。本方案完成路径修订不等于业务价值、整机恢复或全部舰队已就绪。

## 接续与验收记录

每步使用现有会话owner/verifier和ignored私有回执，绑定源码SHA、实际检查、scope、未知与下一步；本文件为Task2B实施分解，不建立第二完成账本。实现者完成后由独立审阅与root依据实际证据决定下一步。
