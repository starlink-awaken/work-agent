# C2方案C：文件路径访问与保护视图修订

状态：LAUNCHER_SOURCE_REVIEWED / INSTALL_CONTRACT_PENDING / NOT_DEPLOYABLE。用户已要求继续方案C；本计划承接[Task2B](2026-10-20-native-fleet-c2-launch.md)，不另建正式任务队列。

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

### C4 冻结与一次非活跃交付

- [ ] fresh独立Spec/Quality审阅通过后，root核对真实行为测试、相关lint/AST/仓库检查；旧代码测试不替代新路径实现的验证。
- [ ] 按新源码commit/launcher SHA/保护合同生成新inputs与release ID，R/V/D使用新名字；九文件manifest、P/C权限上限及两个false不因路径修订变动。旧批次和原件保持独立。
- [ ] root在目标MBP按新合同完成新鲜身份/权限/基线核对后，执行一次非活跃安装及独立读回；失败停止并留证据，不自动刷新或重试。

真实采集周期、通知/端口和入口切换仍沿母计划Task3逐项验收。本方案完成路径修订不等于业务价值、整机恢复或全部舰队已就绪。

## 接续与验收记录

每步使用现有会话owner/verifier和ignored私有回执，绑定源码SHA、实际检查、scope、未知与下一步；本文件为Task2B实施分解，不建立第二完成账本。实现者完成后由独立审阅与root依据实际证据决定下一步。
