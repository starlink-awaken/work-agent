# v3.4 与 Workspace OMOStation 接入计划

状态：Parser Spec 已获用户接受，三份准入材料已合入原生仓；源码实施及整体生产准入未完成。日期：2026-10-21；下文观测时间均为UTC。

最新进展：Studio新只读采集确认64GiB、固定oMLX作业PID前后一致及两模型目录；两次监听解析失败后，另一次窄诊断观察到旧解析器不接受的f/QR/QS字段，未回填旧原因。原生Studio Spec V2已独审PASS_DESIGN_ONLY，等待真实接受；尚未实施原生基准。PVE Token候选独审P1/P2为0、保留一项P3，无现场phase或Token创建。PVE链路、Parser权威工作树310条待同步/28处WIP重叠及人工出口仍未解决。详见第十七轮与`reports/local/v34-wave16/`；本文不续期旧运行态TTL。

## 第八轮增量：主机出站规则已现场验证

2026-10-20T21:08:05–21:08:25Z 按既有机器运维授权执行一次 bot-01 有限主机 UID 试验。完整固定包先经真实 Harness 盲交接及独立只读、非 root、无网络容器审查（9组82场景，audit 0）；随后 root 复核原字节并批准精确一次执行。实际外层退出0、stderr为空，没有重试。私有原始回执：`reports/local/v34-wave7/unit-egress-pilot-v4-actual/`；独审：`reports/local/v34-wave8/unit-egress-pilot-v4-independent/`。

- 新 operation 使用当前 binding，未复用旧安装的过期 binding。通过固定已装 root500 helper，先 check-only，再验证 root 与 UID999/GID989 各自 IPv4/IPv6 四个正控制；仅调用一次 apply，原 SUCCESS 收据已在远端 root400 文件持久化。
- UID999 的两个负控制实际为 TIMED_OUT，监听侧均 NO_PEER_ACCEPT。严格核验的自有 inet 表同一计数器从0→1→2，两窗口各增加1；这是受控窗口关联，不是逐包或逐地址族 CAS 归因。
- 应用后的 root IPv4/IPv6 正控制均 CONNECTED；自有监听关闭。DROP 表保留，未调用 rollback。首个远端 SSH 返回后，另起禁止连接复用的严格 root SSH `/usr/bin/true`，退出0、输出为空。管理连接验收时间为21:08:23.293626–21:08:23.471818Z。
- 此结果仅覆盖该主机 UID 和 loopback 双栈的有限试验，不代表公网、L2、转发、所有 UID、重启后持久化或完整原生 Runtime `unit_zone`。root 并发 writer、单 reaper、精确 producer 投影和超时不证明远端整树结束等边界保留；原回执中的 kernel_submission=UNKNOWN 不改写。

20:54:47Z 对权威 Workspace 的只读核对：HEAD `4602ddb91bc80b1d1881f25aeb9bcb60ea00b814`，41条 dirty，新 accepted Parser Spec 仍未出现在其固定 integration root。没有 sync、覆盖、调用自愈入口或重试 claim；因此 Parser 源码及真实 Clone A/B 互斥验收仍未开始。该观测只记录本次时间，不续期旧运行证据。

已审 guard 已通过独立集成审查（5组33检查、audit 0；原61方法不重复计数）及当前 HEAD `2fde917533e7217d3825e874b50e377965b0d557` 的两次 GitHub CI，各次日志均实际执行61方法并完成项目检查。[PR #9](https://github.com/starlink-awaken/work-agent/pull/9) 于21:13:52Z按用户授权 squash 合并为 `6c7266692bbf8a5488c5910ad05e29a847c072a2`，合并树与已审树 `548edf0ee7f52de104fc4d51b36d350370a04c45` 相同，单父为既有 main `899800b`。合并后 CI `39498662738` 在同一 squash SHA 成功，原日志再次确认61方法和项目检查。该 PR 恰四文件：guard、测试、说明文档和一个 CI 步骤，未接入其他 Studio/Goal WIP；私有发布回执位于 `reports/local/v34-wave8/unit-egress-pr2-publication/`。

下一步为 VM101 明确 root `-C` 上下文和 Include/Match 结构的最小只读补证。root 已发现候选窄词法识别器可能漏掉等号分隔等未知形式，要求未知结构不得判闭合，修订后再盲交接。SSH 三项收紧、真实五分钟恢复、Studio 原生链基准及人工10+3仍保留各自出口。源码 PR 合并不改变这些现场出口状态。

## 第九轮增量：SSH 实际补证及下一变更包

21:26:24–21:26:37Z 仅一次执行已完成真实 Harness、root 全文审查和独立8组134检查/audit0的 VM101 只读包。原生四次调用均退出0，前后 machine/boot、binary/MainPID、service/default marker/emptyopts 与 private snapshot 一致；保存的安全原生回执为 READONLY_SUPPLEMENT_OBSERVED。实际 root-C 上下文为 client192.168.77.2→local192.168.77.11:22、UseDNS=no；Match0、一个固定 Include 且目录匹配0，窄词法 profile 闭合。root 与默认12值相同，其中 passwordauthentication=no、permitrootlogin=without-password、authenticationmethods=any、maxauthtries=6、x11forwarding=yes、allowtcpforwarding=yes。

**该批整体保持 UNKNOWN。** outer SSH 退出0但 stderr=NONEMPTY_REDACTED，recorder以 OUTER_STDERR 退出1；原 stderr 未保存，原因未知，不能解释成已知警告或静默接受。该批不重跑，也未写配置、reload、创建timer/callback。安全 partial 可固定后续源码的上下文，不能当现场许可。原三份执行文件保留；私有报告与七字段：`reports/local/v34-wave8/um870-vm101-hardening-readonly-actual/`，七字段摘要 `f586a9366f56ed8c1c07a360f9b2be02aed8ff7c7bab2f21cd61bb2c5c7548dd`。

正在实现完整阶段A：fresh 全部门禁、原配置完整 prefix 加 root 三项公开块、staged语法/精确root-C、已证明的五分钟timer先于主写、独立新publickey SSH验证、真实callback原opaque还原及到期后另一新SSH。callback须覆盖rename成功而后置状态未写窗口，不以旧noop或计划代替真实恢复。新传输固定绝对`/usr/bin/ssh`，不据此解释旧stderr。阶段B当前仅计划，阶段A不取消保护timer。

同轮从已合并 main6c72666 创建独立 Studio 维护提交 `a2d3ac4cdee9d11f7d78fd684b575b73a66a9f84`：原已审12非CI文件（README使用已批准修正版）及仅追加一个CI步骤，共13路径。最终28维护方法/audit0、Python3.9 AST、项目和diff检查通过；首轮测试包装器的清理误拒保留，产品28方法当时也通过，不累计为56种方法。真实 HW-P0 盲交接及独立4组63检查/audit0通过后，[PR #10](https://github.com/starlink-awaken/work-agent/pull/10) 于21:39:44Z按用户授权 squash 合并为 `310d9985a8e92434581d885e11baf829fd6b17cd`，其 tree `3d10f2db7e3e8b0adba375621edf67ea67042cd9` 与已审树相同，单父6c72666。合并前两次CI（39502032999/39502021888）及合并后CI39502164835均在各自对应SHA成功，每份原日志实际执行guard61与Studio维护28，并通过项目检查。私有发布回执在 `reports/local/v34-wave9/studio-pr-publication/`；尚未部署或切现有release，基准候选、V34规划及其他WIP未进入该提交。

固定绝对SSH路径的第一次额外管理检查仍为exit0/空stdout/非空stderr，不能解释原失败。有限诊断的公共二进制模板未匹配，安全词面只识别到bash/locale/LC_ALL等，未保留动态原文。21:37:42.162492–21:37:42.737647Z同一固定两hop新root `/usr/bin/true` 在显式客户端环境 PATH=/usr/sbin:/usr/bin:/sbin:/bin、LC_ALL=C、LANG=C、HOME=/nonexistent 及cwd=/ 下退出0、stdout/stderr均为空。该新管理连接通过，原补证UNKNOWN不回填，旧stderr准确原因仍未知。新A源码将所有本地SSH固定为这组已验证环境，并在任何目标文件/timer/主写前，增加同链干净管理前检；未知前检零mutation SSH，不隐藏日志或改宿主locale。诊断七字段摘要 `837479e23b9c066f2f09b32c957600f63c51d748f3df58567c5133dffa3588db`。

已单独提交 unit_zone Spec 的真实用户接受问题，固定草稿摘要仍为 `ef4ddfd651de0a06bb78567c60e2f5b97105965ca164bff5957c5d239d3cb2d0`。问题已送达不等于用户接受；回复未到前仍DRAFT，不借Parser决定分配BET、claim或改原生源码。既有SSH运维独立继续。

## 第十轮增量：完整阶段 A 已审，现场在主写前拒绝

完整阶段 A 源码 `a8a3c762a458c6b49c98d8bc9c24d78c1fecdf727b65394b41c682d7d9d3624b`、外部 manifest `9f557b4a5287891e99af9591d68d3126ad6264ccf1cfe5ec9084873c2d9e36d6` 已完成 root 全文复核、真实 HW-P3 盲交接和独立只读、非 root、禁网容器审查。独立新链为7组150检查、exit0、audit0；39项审查输入和72份原输入前后一致，没有重跑 owner10 或旧套。最终独审 `reports/local/v34-wave10/vm101-stage-a-independent/REVIEW.md` 摘要为 `c199a73ae81c77874e3b3652315d4283bd0a4f336d3c9b866a5b0dd7eb0eb04e`；首次封存只校正行号并追加说明，原件留存，最终以 FREEZE2/24项为准。源码审查不构成现场恢复证明。

按既有全面运维授权，root另行批准精确一次 APPLY。22:13:41.499285–22:13:42.669532Z 实际 recorder退出1，outer SSH退出1且stderr为空，整体 **UNKNOWN**，原生安全partial原样保留。同链C环境 `/usr/bin/true` 前检退出0且双流为空；11条原生命令均known退出0。fresh默认/root十二值为BASELINE；排他root目录及原/新/state/callback已保存，staged语法和新root三值通过。唯一systemd-run创建返回known0，随后两个固定unit show亦为0/空stderr，但原生在 TIMER_PROOF 遇到 SCHEMA，timer=null、timer_proven=false。尚不能确定哪个字段或格式不符，不输出或重构其原文。

该批 `rename_attempted=false`、`rename_returned=false`、`reload_attempted=false`；没有尝试替换主配置或重载SSH。原configuration_state仍UNKNOWN，不能仅凭进度改写为已核验原配置。没有调用verify-applied、verify-restored、cancel、重试或清理；已创建timer保留，后续callback效果未知。真实五分钟恢复、最终新连接及保留收紧均未完成。原3份执行文件位于 `reports/local/v34-wave9/vm101-stage-a-actual-2d7b10f9ed01dce2b8146751c34fca33/`，root命令与决定在 `reports/local/v34-wave10/coordinator/`。

下一步仅准备一次窄只读诊断：固定同批公开unit属性的键集合和安全格式分类，并在目标机内opaque比较current与original，不导出私密内容或其摘要。新候选仍须全文、真实Harness、独审和root精确一次决定；不放宽旧guard、不重新执行APPLY，也不以未来诊断回填本批成功。阶段B继续仅计划，unit_zone Spec仍等待真实用户接受，其他原生/存储/人工出口保持未完成。

## 第十一轮增量：已观察缺失属性及原配置仍一致

22:34:54.452278–22:34:55.282093Z，仅一次执行新窄只读诊断；collector `0977d80dfccb3579e3afbabdf9e9ef06b1c4134cf80c68585169d0593d2332ec`、外部manifest `db47e810d80578dbd40a69c51545c1a41889a9be3a9e1b2afd35f7a87904674d`。此前root已全文复核、真实HW-P3交接，独立只读非root禁网容器4组99检查/audit0通过，35审查项、26候选项、16原输入及38旧候选项前后未变。独审 `reports/local/v34-wave10/vm101-schema-diagnostic-independent/REVIEW.md` 摘要 `2b69038befd5b4f65347680eae0a719f8d6e630ce4687c2ef3a61fed7916228c`。

本次六条Native均known退出0，固定marker调试stderr仅在目标内处理，其它Native及outer的stderr为空。producer/recorder在该诊断非OFFLINE入口均按合同退出1，整体仍UNKNOWN；`collection_complete=true`仅表示本次六条采集和文件复核已结束。安全partial实际证明：当前配置与本批原保护副本opaque相等，归属/模式/ACL及目录source/state复核通过，fresh默认/root十二值仍BASELINE。未写目标文件、重载、创建新unit、触发callback、取消、清理或重试。

当前同一service属性查询缺7个预期字段：EnvironmentFiles、ExecCondition、ExecReload、ExecStartPost、ExecStartPre、ExecStop、ExecStopPost；无重复、多余公共key、未知key或格式错误行。这是当前可使旧严格parse_props拒绝的具体条件，不证明原瞬间raw唯一原因。不能把missing补成empty。下一步仅准备固定systemd D-Bus typed属性只读补证，明确空数组的类型与形状，再据实修订完整保护源码。

旧callback service现为failed/exit-code、ExecMainStatus1，保存的闭合callback回执为UNKNOWN/IO_REDACTED；timer当前为not-found/inactive/dead，Invocation为空，原timer-proof文件MISSING。not-found查询中的默认Accuracy/空值不能倒推原timer创建参数或触发归因。没有完成真实五分钟恢复或保留三键收紧；旧APPLY继续UNKNOWN。本次原3文件在 `reports/local/v34-wave10/vm101-stage-a-schema-diagnostic-actual/`，root决定与命令记录在同wave协调目录；新事实不回填旧失败。

## 第十二轮增量：typed 空数组现场补证与完整 A2

22:51:22.927393–22:51:23.648614Z，一次执行固定typed只读探针。collector `a0e0a5fe543de59647b602db0975d6f3c020a35ae9d943abac5de3cb162d9614`，外部manifest `572653352fc213b3a88c815ada0da3c8ca0344f1e16cfcfbe821d254fb1056b6`；root全文及真实HW-P3交接后，独立只读非root禁网容器4组140项/audit0通过，25审查项、20候选项、21原输入、26旧候选项前后一致。独审位于 `reports/local/v34-wave11/vm101-typed-empty-independent/`，REVIEW摘要 `17da710af062b5a3bd235824ae760829c993541234d6442cf28d087339f7fc20`。

本次六条Native均known退出0；busctl两条stderr为空，outer退出1/stderr为空符合该只读probe的非OFFLINE出口合同，整体UNKNOWN保持。安全partial显示current==original、模式/ACL/source/state复核通过，fresh默认/root仍BASELINE。公开`/usr/bin/busctl`当前root0:0、mode755、nlink1、100888字节，前后身份和SHA一致：`0ee119c8bf7d610d3d81adee23ddb7892656ce89cc4eccb4ce8e2032c4d001df`。

固定Unit.Id查询得到SINGLE_OBJECT、type=s、直接固定服务名，名称精确匹配。随后七属性查询为JSON_LINES：EnvironmentFiles为a(sb)，其余六个Exec属性均a(sasbttttuii)，每项data均直接空数组[]，无缺字段、重复key或未知key。该现场观察区分了“CLI未返回字段”和“当前有效数组为空”；相同签名属性的顺序不能仅靠类型分辨，仍依赖固定唯一argv与受信已pin工具，不能以此证明旧瞬间唯一根因。原始只读回执位于 `reports/local/v34-wave11/vm101-typed-empty-probe-actual/`；未写目标、调用callback、重试、取消或清理，旧APPLY与真实恢复不回填成功。

据实填入完整A2计划与固定解析输入：`reports/local/v34-wave12/vm101-stage-a2-plan.md`、`vm101-stage-a2-root-inputs.json`。新操作为`work-agent-vm101-stage-a2-07107defc251f48ea2ce7fb08fcef245`，当前仅离线实现。每次pair要求CLI25、timer14和一条typed7调用共同证明recipe；只接受本次实测JSON_LINES/type/data和直接[]，缺失、非空或其它包装拒绝，不将missing补空。APPLY/新连接/callback/最终恢复命令数为18/7/11/7，既有预算不放宽。

A2保留完整三phase、自足300秒callback、写前保护及rename中断恢复，仍需全文→真实Harness→完整独审→root精确一次现场决定。源码和诊断通过不能代替真实五分钟回退或保留收紧；阶段B仍仅计划。其他原生准入、Studio真实AF基准、人工10+3及28TB实盘出口均保持未完成。

### A2 完整独审发现与修订

23:06:49Z 已实际调用 HW-P3 盲交接，随后独立只读、非 root、禁网容器完成完整链4组62项及公开 binary 窄1组18项，audit0。结论为 **REQUEST_CHANGES（P2一项）**：模拟末尾持久化耗时后，APPLY 85.1秒、VERIFY_APPLIED 35.1秒、CALLBACK 45.1秒仍返回成功，超过各自85/35/45秒预算。容器退出0表示反例断言成立，不表示候选通过。原候选及独审均已冻结；独审目录 `reports/local/v34-wave12/vm101-stage-a2-independent/`，REVIEW 摘要 `98787c0e7c5f42c2bae25977790f968b61987412fb5f97b238a900ca678f87da`。

修订仅在新目录实现共享 dispatch 的最终 deadline 复核：phase 返回后、callback 回执持久化后检查实际剩余预算，刷新最终时间，越界返回 UNKNOWN/DEADLINE。已经写入的不可变回执不覆盖，仍需实际 service 成功终态和新 SSH 验收。预算与命令上限不放宽，不重跑旧套件；修订版须重新绑定源码并经 Harness 与独审。在上述原包独审时点，A2 尚未现场执行，没有新增目标写入、回调、重试或取消；后续实际执行见下一小节。

本轮 GitHub 实时复核确认 work-agent #1/#9/#10 与原生 #4841 均 MERGED，work-agent 当前开放 PR 为空；主干 `310d9985a8e92434581d885e11baf829fd6b17cd` 的 CI `39502164835` 为 completed/success。这不等于未完成的原生实现或现场验收已交付。

### A2 修订版真实收紧与五分钟恢复已验证

v2 仅改共享 dispatch，其余70个 class/function body 字节不变。新4组尾部回归通过；独立只读非 root 禁网容器的新4组43项/audit0通过，F1关闭，原包 REQUEST_CHANGES 保持。首次静态检查因空隔行 span 比较误拒，失败原件保留，源码未因此改动；修正检查后通过。最终源码 `d62cfd71a7f8982152fd8a9273b8642e28360dba98653f9776f1fcf5833a69e1`，候选 manifest `ddbe9ae48f30e5f0664083d8314e14d4e1339446a74b7c629ca7dc06c59f7e73`；独审 `reports/local/v34-wave12/vm101-stage-a2-v2-independent/REVIEW.md` 摘要 `30b79ee6a046886cd9f48559f8d8aaeaa05f24a6e46752df9779ff8398bfbdb5`。

root 按既有机器运维授权逐阶段另作精确一次决定。实际 APPLY 为23:26:12.219239–23:26:13.569767Z，VERIFY_APPLIED 为23:26:42.978174–23:26:43.699783Z；分别18/7条 Native 全部 known rc0，recorder及outer均退出0，outer stderr为空。APPLY先证明本次完整timer recipe与两次typed pair，再替换主配置、语法检查和reload。第二条独立新SSH确认root为 AuthenticationMethods publickey、MaxAuthTries 3、X11Forwarding no，其余九安全值保留。

从 VERIFY_APPLIED 返回起真实外部等待至少350秒，期间没有目标轮询、手动触发callback、重试或取消。第三阶段 VERIFY_RESTORED 为23:33:08.604493–23:33:09.305781Z，7条Native全known rc0，recorder/outer退出0、outer stderr为空。三条SSH的client port为60872、61083、49388，禁止连接复用。最终 `RESTORE_NEW_CONNECTION_VERIFIED`，opaque原字节、owner/mode/ACL、原BASELINE、独立新连接及闭合callback receipt均通过；固定producer还核验实际callback unit成功终态、due/时序与Invocation。callback分支为 `RESTORED_NEW`，Invocation为 `f8f618c832244357bd7288068245f2a9`。

实际原9文件位于 `reports/local/v34-wave12/vm101-stage-a2-actual-07107defc251f48ea2ce7fb08fcef245/`。callback原始回执未另行下载，11条仅为已审源码路径期望计数，不冒充新增导出的实际命令列表。历史timer proof中的 RETAINED_NO_CANCEL 不代表触发后仍有待执行保护。此次验收完成临时收紧与真实300秒独立回退，**当前已恢复原策略，永久保留三键收紧尚未实施**；阶段B才可进入下一计划。旧A1 UNKNOWN不回填，其他原生、Studio、人工及28TB出口仍未完成。

实际证据另经真实 HW-P3 交接及独立只读非 root 禁网容器3组17项检查（含15负例，audit0），判定 `PASS_ACTUAL_A2_TRIAL_WITH_BOUNDARIES`，无新增P1/P2/P3。实际32项输入和9原文件前后不变；独审复核真实等待384.904710秒、三连接互异与最终恢复证明。独审位于 `reports/local/v34-wave12/vm101-stage-a2-actual-independent/`，REVIEW 摘要 `51e7e621efa70b5df308c09236ed557a8c365b21219d4d1a3db4e88d0829885a`。实际归档 manifest `672fabfb3c3369ce8c32fca99b5e4b248117d9ae71b0051a82e438aae330fe1b` 覆盖原9文件、报告和七字段，未新增现场操作。阶段B只起草计划，零Job与明确缺席等新增原生合同仍待最小只读补证，不能由本次试验自动授执行或取消许可。

## 第十三轮增量：作业属性实际补证与 PVE 原目标对账

2026-10-20T23:59:51.080731–23:59:51.909140Z，一次执行固定 Job/GetUnit 只读探针。此前已完成 root 全文、真实 HW-P3 交接和独立只读非 root 禁网容器4组106项/audit0审查；31候选项、8原输入、32剥离审查输入前后一致。collector `38a8bbd357066fcb8c6e5a4c3be37d20ea78a298b1d0cdd5028c0a05ac169379`，独审 REVIEW `9524b9da25e0f891c2fa9be99d63ae663caf8d7763dfed11be768cc1ef927c61`。首次新 once 的字面重绑错误被测试在 SSH 前拒绝，失败原件保留；修正后及签名/公共反馈一致性门禁的有限回归通过，没有重跑旧套件。

实际8条Native中，前7条known rc0；最后对旧A1 timer的GetUnit为known rc1，stdout为空、stderr只匹配根提供的精确公开文案。recorder/outer均exit1、outer stderr为空，符合该非OFFLINE探针始终UNKNOWN的设计，不作为重试依据。采集完成；current==original、owner/mode/ACL、source/state与公开busctl前后身份均通过。A2 service/timer的Unit.Job实际均为 SINGLE_OBJECT、签名(uo)、直接pair、job_id0、路径类别ROOT；A2 service GetUnit为 SINGLE_OBJECT、签名o、单元素包装的预期object。旧timer反馈仅为 KNOWN_PUBLIC_TEXT_OBSERVED，整体 **UNKNOWN / absence UNPROVEN**，不授B取消。实际归档 `reports/local/v34-wave13/vm101-job-contract-probe-actual/`，manifest `ab10df8550f39925d0dd61f968d82d2433bb08479a534de0ed3908d65b9f89a2`；没有目标写入、取消、重试或B操作。

另查固定官方systemd v257 commit `70bae7648f2c18010187c9cf20093155eaa26029`，公共研究证明Unit.Job只覆盖normal槽，NOP不执行callback；同unit的真实GetUnit缺席在确认实现与生命周期不变量后才支持瞬时无已安装作业的有限推论。timer缺席不能代替callback service状态，文字反馈也不是已导出的D-Bus error身份。目标manager版本/实现尚未绑定，不把公开v257当部署实证。研究位于 `reports/local/v34-wave13/systemd-job-absence-public-research/`，manifest `d1fc0d27991ad95d9dbd1acec129888829d983a5d9aa5c4affcce8383b3154d6`。

已重核原轨道C：`exec-host-01`为PVE宿主`.77.10`，专用key及root禁密码、受限API Token、原`.77.1`受控出口/NTP、两guest的三项工具和实际隔离矩阵，均须各自证据。VM101额外三项收紧/回退不代替这些宿主目标。安全历史对账见 `reports/local/v34-wave13/pve-goal02-gap-plan.md`（SHA `6142201d1a25e451e69c73dbeceb6f0316af5e314ccef8af7a2f655434ea33ca`）；旧PVE配置的without-password与prohibit-password同义，但实际daemon及运行态须fresh核验，旧TTL不续。现有vmbr1 10.77.0.1/24与管理vmbr0不能机械改写以套原网关；先取真实拓扑，不以兼容方案改写验收目标。

下一批仅离线准备PVE只读bootstrap源码：固定machine/UID/完整SSH上下文，12个只读槽、60秒观察预算、单child4秒。PVE工具SHA未知，只允许固定根控公共工具前后身份及实际摘要观察，不借VM101 pins或冒充先验pin；私密配置/未知原值不导出或hash。单域未知保partial，身份不符拒绝全部。尚未现场调用、创建token/key、改桥或执行B；受限token的官方接口与最小权限只作并行公共研究。其他原生、Studio、人工及28TB出口保持未完成。

## 第十四轮增量：PVE 宿主实际采集与原目标缺口

2026-10-21T00:26:33.357989–00:26:35.676917Z，仅一次执行 PVE 宿主只读 bootstrap。固定 root@192.168.77.10，经可信 MBP `.77.2` 与专用 `id_ed25519_um870`；machine/UID/完整 SSH_CONNECTION 前后相同，固定 hostname 匹配。六个固定公共工具的安全元数据与摘要前后稳定，摘要仅为本次 bootstrap 观察。12条 Native 全部 known退出0；默认 `sshd -T -ddd` 的非空stderr仅在目标内识别固定公开marker，不导出或hash其他调试内容。其余Native与outer stderr为空。producer/recorder非OFFLINE按合同退出1，root记录器退出0；整体保持 **UNKNOWN / COLLECTION_ONLY**，`collection_complete=true`仅证明本次采集结束。

实际安全结果：

- 默认及精确root-C的12项磁盘配置相同，`permitrootlogin=without-password`，与`prohibit-password`同义；`passwordauthentication=yes`、`kbdinteractiveauthentication=no`、`pubkeyauthentication=yes`。这不等于已证明运行daemon加载了同一策略。service show各有1重复项与3未知值，未将未知或缺失转换为空；daemon_policy仍UNKNOWN。
- vmbr0=`192.168.77.10/24`，默认路由经`192.168.77.1`；vmbr1=`10.77.0.1/24`。这证明当前主机路由，不证明`.77.1`归属、NAT效果或允许出口。
- VM101/102的config与current查询均成功；两者仍接vmbr0，`firewall=true`，固定`.77.11/24`、`.77.12/24`匹配、gateway均`.77.2`、agent启用。配置标志不证明实际L2/IPv6隔离或Guest当前网络状态。
- 宿主`NTP=true`、`NTPSynchronized=true`；同步peer尚未知，不声称已满足指定本地NTP。未识别的时间格式仍REDACTED。

本次只读源码先经历一次真实拒绝：v1独立只读非root禁网容器4组185断言/audit0实际证明F1/P2——剩余3秒跳过末槽时argv未清空，导致canonical回退丢失已有partial；这些绿色检查是反例成立，不是v1通过。v2仅修native/observe三处，保留预算耗尽时身份、11条已完成记录与第12条NOT_RUN，并保持DEADLINE/complete=false；owner新4组定向检查与独立新3组69断言/audit0通过，未重跑旧套。root完整diff/原函数复用/全部pins复核、真实HW-P3盲交接后另作精确一次只读决定。v1拒绝包保持冻结。v2源码manifest为`b4e9db7656a547dee1b34af3ff14355bb8517cf8057ac7ba53923666ac976f1a`，独审manifest为`7ba02bcc65560318ba55c64c45c10e7425fd2e9ec020ad26cc987009240f1bea`。实际三原件位于`reports/local/v34-wave14/pve-readonly-actual/`；root决定、命令与终态位于同轮`coordinator/`。

受限Token的官方研究已固定到公开源码与文档；方案是新专用`@pve`身份、自定义仅VM.Audit角色、user/token双层ACL仅到两VM、privsep=1、明确到期，不复用未知旧principal。公开研究manifest为`ed346d5bc1af8b258cd23a693232ae74dd1feeb32e647ae0a097b72490ea7a44`；它不是目标版本或部署证明。下一步仅准备固定身份查询、工具/schema与公开TLS的只读前检源码，root输入摘要`f30fdefbeb45fd2e2f6c014c9308d85e99072c881228eedcf6a5b66d12a8b3d0`；尚未创建用户、角色、Token、hostkey或密文。定点查询避免用户对象的keys/tokens集合，未知非零或404不推定缺席；后续真实Token效力须带Token走TLS验证允许GET与403，不能拿root pvesh结果替代。

网络后续仍按`reports/local/v34-wave14/pve-next-stage-plan.md`推进：确认`.77.1`可信管理归属与L2拓扑、独立真实到期的网络回退、逐台Guest工具和最终双机HW-A14正负矩阵。未改桥、NAT、服务或B，也未执行HA/NAS负例；不以vmbr1兼容方案替代原`.77.1`目标。

00:19:24Z再次只读核对权威Workspace：HEAD仍`4602ddb91bc80b1d1881f25aeb9bcb60ea00b814`、41条dirty，accepted Spec仍缺席；无authority写或claim重试。GitHub本轮实查work-agent PR #1/#9/#10及原生准入PR #4841均MERGED；没有重复合并，原生PR仅准入材料。Parser实现、unit_zone真实接受/Runtime、Studio原生14B/32B基准、28TB到货/P0与人工10+3出口继续未完成。

## 第十五轮增量：网络与 Token 前检实际结果

**网络采集**于2026-10-21T00:54:27.694430–00:54:31.242319Z仅执行一次，9条Native均known0/空stderr。前后身份、三个公共工具及ip/qm既有公开摘要复核通过；outer/recorder按非OFFLINE合同退出1、stderr为空，整体UNKNOWN。实际归档在`reports/local/v34-wave14/pve-network-readonly-actual/`，manifest为`c8395ffdb6d7b7350af4a14a687ef3e57ee1ba662e2d50d441dd065bee1f3dd3`。

- VM101当前显式enable=true、policy_in=DROP、policy_out=DROP；本批没有部署这些值，启用时间与操作者UNKNOWN。VM102这三项均null，不能改写为false或默认值。后续不得重放旧“原options为空”的变更包或清除VM101现有配置。
- 两机规则分别4条、3条；输出仅固定字段的独立计数，不能推导同条规则组合或编译后生效。vmbr0下固定fwpr101p0/fwpr102p0各匹配1，其他接口名/MAC未导出。
- `.77.1`邻居缓存state_FAILED1，只是缓存快照，不是主动ARP测试、当前不可达或所有权证明。route get仍选择vmbr0、固定`.77.10`源地址。两台QGA ping均known0/空stdout；这不是guest shell、恢复通道全面验证或HW-A14隔离通过。

**Token前检**于00:57:17.369363–00:57:20.621060Z仅执行一次：12槽中11条Native实际执行，9条known0、两条固定身份查询known255。两者仅逐字观察到OWNER_ABSENT_LITERAL_OBSERVED、ROLE_ABSENT_LITERAL_OBSERVED，absence_proven仍false；未创建用户、角色、Token或ACL。help仅记录受限公开flags，schema仍UNPROVEN。实际包版本为pve-manager9.2.2、libpve-access-control9.1.1、libpve-common-perl9.1.12、qemu-server9.1.15、systemd257.13-1~deb13u1、openssl3.5.6-1~deb13u1；先前公共源码研究不因此成为目标源码等同证明。

公开CA两次均UNSAFE_REDACTED、format UNPROVEN、identity/digest=null；CA_stable=true仅表示同一分类，不能称安全。TLS槽NOT_RUN/UNSAFE_CA，未进行TLS验证或Token认证请求，hostkey零触碰。collection_complete=true仅表示12槽遍历及收尾结束，不能记为12条命令或TLS成功。安全原三件与全部unknown字段归档在`reports/local/v34-wave14/pve-token-preflight-actual/`，manifest为`e942396c4f12c04e54f4fc0e7fbec43fba6e7a86a855a481df2812624e6755f2`。root记录器退出0不覆盖recorder/outer原退出1与整体UNKNOWN。

本Token源码也保留一次实际拒绝：独审4组181断言/audit0证明新F1/P2——Native已识别公开literal，随后预算耗尽把错误改成DEADLINE，接收校验仍只接受NATIVE_NONZERO，导致partial被清空。v2仅改变一个谓词，在原known非零、EMPTY stdout、NONEMPTY stderr和固定literal绑定齐备时允许DEADLINE并存；整体仍强制DEADLINE/incomplete。owner新3组及独立新3组72断言/audit0通过，其余33个body与once/driver函数体保持原样，旧套未重跑，v1拒绝不回填。最终源码manifest为`2afc5ba702c12c01b64ad9eb2b84da96d70620b5226537ea70663e3b65824871`，独审manifest为`4f8092f2ab4027d24546b1f93c01af66c593c8638b2fc46fa84f789cfb6077d9`；真实HW-P3交接与root全文/pins复核后才另准上述一次前检。

公共CA诊断已于01:18:39.869964–01:18:40.570422Z精确执行一次，未重跑旧Token前检。固定路径metadata/nofollow/ACL阶段分类、仅匹配`/etc/pve`的公开mountinfo类别及一个pve-cluster版本查询，预算15秒/单child4秒/outer45秒。根输入摘要`78b31aa3552b62bf46b7e4b5eccb41a07ceb233a2e72169932ee8f6fd0a0cfb8`，候选manifest `6fda2442c6ef96111f9c5053e89d23e9280114a4c92cc61a208c4398a77ba335`；root全文核查和真实HW-P3交接后，独立禁网、非root、只读容器3组174项/audit0通过，REVIEW摘要`43d35967445e02ad3cc62ac05370370062cd2ce6a23ad51dcc4a4785dbfe59ab`。

本次root wrapper退出0、recorder/outer均退出1、stderr为空，符合该诊断非OFFLINE出口；整体保持UNKNOWN。实际`/`与`/etc`的metadata、nofollow与ACL门禁通过；`/etc/pve`为root:33、0755目录，metadata/open通过，ACL查询以errno95闭合为`ACL_QUERY_UNSUPPORTED/EOPNOTSUPP_OR_ENOTSUP`，失败阶段`PVE_ACL`。固定证书leaf仍NOT_RUN，`content_read_attempted=false`、sha=null，不能推断证书存在、安全或有效。公开mountinfo精确匹配一个`/etc/pve`、fstype=fuse，已知flags为rw/nosuid/nodev/relatime；这不是pmxcfs实现或未导出权限选项的证明。唯一dpkg-query实际known0/EMPTY，pve-cluster版本9.1.5，工具prior SHA及前后身份稳定、机器身份前后一致。原三件位于`reports/local/v34-wave14/pve-public-ca-diagnostic-actual/`，精确决定、命令与完成记录在同wave的coordinator目录。

本批未降低原门禁，不把“不支持”当空ACL，未读取证书、绕过TLS、安装CA或触及hostkey。下一步仅核对9.1.5与官方对应源码，再制定固定公共CA的窄profile；当前没有批准或实施该profile。01:10:57Z重新查询GitHub确认work-agent #1/#9/#10及原生#4841均MERGED，后者仍仅准入材料。已单独询问`.77.1`设备归属，回复未到不代填；受限Token、真实NAT/本地NTP、双Guest工具与HW-A14、原生Parser/Runtime、Studio原生基准、28TB与人工出口均继续未完成。

## 第十六轮增量：CA 传输失败、原生入口与受管算力缺口

### CA 窄 profile 已独审，现场仍未知

已将官方pve-cluster **9.1.5**精确绑定到commit `1a39105b35c1dc9f9823de971ff3b304860faf4b`，公开实现支持pmxcfs生成权限及未实现ACL查询的有限解释；这不证明目标二进制与源码逐字一致。公开研究manifest为 `83a3b53e1953c821c5f8ccbb594414d0e04f1092bcb2e274706dc941130f2d7a`。新profile保留根路径/工具严格ACL检查，只在已绑定的pmxcfs目录和固定CA叶子接受errno95为明确的ACL_UNSUPPORTED；不把它转换为空ACL。还要求fresh服务PID、进程可执行身份、完整FUSE挂载选项、属主/模式/硬链接及读前读后检查；TLS只作固定IP/SNI/CA验证，无认证请求。

候选collector摘要 `dedbcfcfd8f3d0120e826db9c7d8e587211d6029c613e9aae4f54166c2c278dc`；真实HW-P3盲交接后，独立只读、非root、禁网容器于01:54:52Z完成4组145检查、audit0。独审manifest `21b22647d656d74826daff73438c71beab4076fba17df02fccdab1e1e7a7b74f`。这只证明源码合同审查通过。

01:58:21.697337–01:58:22.094885Z按原授权仅执行一次：root wrapper0；recorder1且stderr EMPTY；**outer SSH255、stdout EMPTY、stderr NONEMPTY_REDACTED**。最终reason=OUTPUT_UNKNOWN，outer.error_code=OUTER_NONZERO，各层原样保留；`native=null`，没有生成native.stdout。未收到frame不证明目标程序、CA检查或TLS未执行，也不证明现场零写；源代码禁止写入的范围与现场结果严格区分。原两件及新增报告/七字段封存于`reports/local/v34-wave14/pve-public-ca-profile-actual/`，manifest `52afc43c76487302c09d1592ac714f8507e7cb41116a4002b7b3515b85d8cf55`。没有重试该profile。

02:00–02:04Z另作有限传输对照：到MBP的固定true在两种HOME下均0/双流EMPTY；MBP到PVE固定true超时。MBP保有`.77.2`地址及目标路由，接口active/UP/RUNNING；PVE ARP缓存INCOMPLETE。固定四端口窗口中，PVE `.77.10:22/8006`为OS_ERROR_REDACTED，两VM `.77.11/.12:22`各超时。未发应用数据、认证或TLS，未改网络。此时路径不可用，不推断设备关机、接线原因、网关归属或原失败的唯一根因。安全回执在`reports/local/v34-wave15/pve-outer-transport-diagnostic/`。

### Parser：已合入材料可读，权威工作树不能直接同步

仅通过只读Git核实：本地origin/main已含已接受Spec，其blob与接受摘要一致；无需fetch或复制Spec。Broker却读取固定integration root的物理文件，该处仍缺Spec。正式Workspace HEAD仍为`4602ddb91bc80b1d1881f25aeb9bcb60ea00b814`、41条WIP；HEAD到现有origin/main共310条变更，与WIP有28条精确路径重叠（工作区20、untracked8、index0）。三份准入材料本身重叠0，不能据此把完整同步视为无冲突。

main只读规则仍适用，未stash/reset/clean/sync/复制Spec，也未调用会写状态的observe或自愈入口。已向用户询问WIP是否被其他会话使用，送达不等于答复或同步授权。只读差距和同步范围分别见`reports/local/v34-wave15/native-admission-readonly-gap/REPORT.md`与`native-integration-sync-scope/REPORT.md`。Parser源码仍未开始，独立Clone A/B真实claim互斥未验收。

### Studio：现有 AF 实测与正常受管恢复计划

01:56:38.169626–01:56:38.235727Z，用当前用户正确HOME及既有精确Keychain引用，仅在内存取凭据，向既有loopback9290认证GET `/v1/compute`。HTTP200，**omlxc_mode=legacy，omlxc=unavailable**；既有PID1412/监听前后稳定。未输出或落盘凭据，未请求models/ready、生成或刷新云模型，也未改服务。此前HOME=/nonexistent的Keychain查询失败保留为失败；另查默认Keychain上下文后才作本次请求，不将失败改写成功。实际回执：`reports/local/v34-wave15/af-compute-user-context/receipt.json`，摘要 `4573efb29cd01d9d8ece01f54482272c16a214f9cf1fc717bf7855afad612d3b`；这是当时事实，300秒运行态TTL不续。

限定本用户官方固定路径观察：omlxcd入口、两个默认配置/UDS位置及对应LaunchAgent缺席；不外推全机无实例。官方恢复计划已列出正常安装、显式统一UDS、Tailscale身份与策略、state probe产生fresh的路径及数据库/日志/plist写面。原生源码同placement默认并发1，现有资源准入只比较声明容量，AF shadow仍走legacy生成，HTTP输出缺逐请求真实placement证明；这些接线必须在原生仓治理后补齐。未切全局active、起临时网关或直接后端冒称AF基准。计划见`reports/local/v34-wave15/studio-managed-omlxc-recovery/PLAN.md`，摘要 `1286331fdc20d5f7b3d573fa20aed803b5a79e4a094d8bd6c3d1bd3e771938a3`。14B/32B文件完整性历史已完成，真实两路基准仍未运行。

### Token 与 28TB：只推进已有证据支持的准备

已精确研究access-control9.1.1与qemu-server9.1.15的权限/只读接口。`/access/acl`可能返回过滤数组，不能作为必403负控；固定VM101 agent/info缺GuestAgent权限才是条件性候选，必须未来真实认证403，不接受401/404/一般QGA错误。Token provision草案采用新身份、VM.Audit、privsep1、仅两个VM且propagate0、短期正epoch、秘密仅内存及host加密、create-only/碰撞停机/不自动回滚重试；20 Native+7 HTTP仅为候选预算。具体fd生命周期、HTTP闭合合同等仍待设计补齐和独审。没有创建Token、角色、ACL或凭据目录；网络及fresh CA/TLS门禁满足前不现场执行。

01:33:42.517846–01:33:42.539115Z，在Studio只作固定机型与外置物理盘列表两条只读查询，≥25TB候选数量0。回执manifest `d7047855dd5c8cfbe08600efe8a12a1fc7778e7ba2a7babf62d4db0ffc55ddf9`。此历史观察不代表当前到货状态，未选diskX、SMART、初始化或加密；GOAL-03 P0仍未运行。人工10+3、unit_zone接受、实际隔离、Parser与完整机器验收各自保留出口。

用户已授权完成后合并PR。既有已合并PR的范围仍分别为work-agent #1/#9/#10与原生#4841的三份准入材料；合并不自动证明部署或全部Goal完成。后续仅合并各自完成审查与检查的具体PR，保留未完成WIP和现场门禁。

## 第十七轮增量：Studio实际格式观察与原生证明合同

### 新只读采集与一次窄格式诊断

Studio元数据包v2经真实HW-P0盲交接、root全文与pins复核，独立只读/非root/禁网容器4组114检查（113断言及1审计结果）、audit0通过；独审manifest `18ac17717c7e2e57cc6467709862cbd5737197f4893ab3a0f58a4c242eada208`。02:52:01.503009–02:52:01.824132Z只执行一次，recorder及outer均按只读合同退出1，stderr均EMPTY，安全canonical Native frame有效。10条Native均known rc0/EMPTYstderr，但lsof两槽projection=null、PARSE_OR_IO_REDACTED，不能将collection_complete当解析或准入全部成功。

该窗口观察64GiB、固定作业PID12527前后一致，两模型固定目录存在、swap使用0MiB、load约0.70/0.79/0.81；free_bytes为1059586048，不是available内存，不能推断OOM或直接作为加载预算。命令名扫描没有发现固定重任务名称，也不证明无其它评测。loaded、peer身份和工作窗口均UNKNOWN。原件及七字段封存于`reports/local/v34-wave16/studio-managed-readonly-actual-v2/`，manifest `260e15085356462898e5cdb72a691dceaebd91ea7806962a4d22b0f98cbb3922`；没有HTTP、加载、生成、配置或服务变更。

针对解析失败另准备两槽窄诊断，保持原sysctl与lsof argv，只导出固定字段枚举、计数和有限顺序。真实HW-P0之后独立3组81检查、audit0完成，P1/P2为0；P3是接收端可接受“空行同时非ASCII”的不可能计数组合，真实producer不会生成，保留finding。独审manifest `2d00229e889551bfb69b67b3682c6a77e7fbf31cefc1bc36aa0cfa23c051ff18`。03:10:43.276831–03:10:43.677425Z仅运行这一次两槽诊断，两条Native均0/EMPTYstderr，outer与recorder1/EMPTYstderr为预期。当前7字段顺序为p/u/f/n/T/T/T：一个数字FD、loopback:8000归类、ST_LISTEN/QR_UINT/QS_UINT各一；无未知字段、空行或非ASCII。旧parser拒绝f及非ST的T字段，故当前形状足以被其拒绝；没有旧raw，旧两次失败的唯一原因仍UNKNOWN。诊断不导出PID、未知UID、实际地址、FD值或其hash，不证明监听进程归属、ready或推理准入。原3文件在`studio-listener-format-diagnostic-actual/`；归档manifest `581a1ae223eba166f272e9f9204b626020f15b0dfe215eeb83667700edc25366`的5文件/40引用已复核，不重跑旧十槽或修改冻结包。

### 原生Studio Spec首审未通过，源码定位后修订

原Spec v1摘要 `744264e49226c26aecf2593bc83851084d99353232a9ff9ec634283f3c37209b` 经真实WP-301盲交接，独审REQUEST_CHANGES，P1=0/P2=2；独审manifest `48f06de0652c4e24abb9f021429e3298fbd85d9b0f45d211290f85e4d2e17fca`。F1缺逐请求真实backend RUNNING、abort已应用及清理成功证明；F2缺四ABI的producer计时/计数窗口及nonstream TTFT合同。未将v1送用户接受、未分配BET或修改原生实现。

已将公开oMLX0.6.4固定到commit `1d7826185c5b5b69b38b27cbe57d7597b7551fd7`；只读接口研究与额外五个engine公开blob分开留存，后者manifest `a878d5f884f97b084160f0d54bbbd36ba10b498bcad124496eed1caa9f1bd514`。公开源码显示：HTTP/GenerationOutput不透传engine request ID；abort_request返回仅排入deferred abort，真实移除由后续scheduler执行，异步remove还可能吞异常。真实producer时间戳与完成token计数存在于更底层，但各ABI并未完整传出；不能拿HTTP重叠、首个JSON到达或总usage/总耗时替代解码证据。默认waiting cap为max(max_num_seqs*4,32)，外层queue=6不证明底层只有6。修订方案将固定ID/epoch、backend终态与清理ACK、同机时钟域、真实总排队和原子资源预算；保持两模型×四ABI×1/2/4客户端、queue6–8与shadow20/local_only原目标，不削减矩阵。公开源码定位不证明已安装二进制相同或现场基准通过。

新[V2草稿](V34_STUDIO_NATIVE_SPEC_DRAFT_V2.md)摘要 `476a2e61b9485d7de0b066d84a2059080f2b5554ee238e66572b216bf697234a`，root全文及23来源/本稿24项pins已核，另作真实WP-301交接。独审PASS_DESIGN_ONLY，P1/P2/P3均0，manifest `df404e595452aca21f0d622211ce6c8f4a6a6f9688f6bd868e64be5e7d356169`的10文件/30引用已实核；唯一只读/非root/禁网容器03:23:08.207299–03:23:08.473701Z退出0、EMPTYstderr、audit=[]，只核24pins/23文内来源与文档条件，无产品import/test/main/目标调用。F1/F2只在设计合同层关闭，不是实现或基准通过。v1与其REQUEST_CHANGES均原样保留。

V2把必要backend hook纳入正式范围，未核的输出类型/构建链/remove成功语义明确为实施前义务，不宣称已经存在。已向用户提交这份V2的真实接受问题，送达不等于接受；原Parser接受不覆盖该方案。当前仍draft，无接受记录、BET、原生源码或部署。作者的待审归档包保持原DRAFT_DESIGN_REVIEW_PENDING，不把后来独审结果回写冻结历史。

### Token完整候选已封存，现场仍关闭

common9.1.12普通pveum创建ACK为exit0且stdout空；Token创建为直接JSON对象，不能使用HTTP data envelope。manager9.2.2/所选公开http-server树的响应与权限错误合同已闭合，403必须匹配完整data:null/message及真实换行；未观测安装http-server版本，不作binary对应证明。公开source绑定分别在`pve-common-9112-binding/`与`pve-http-contract-public/`。

根输入 `7596b0fd54d181c5ff23056326781f79a66bfa87223c500d7c0241266f8f14e7` 所选完整候选collector为 `dd10db84d9c06562566a66a5f93078ff56dbdbe9501113f1f394168018f5758b`；manifest `f44734a2a742ad8b45cb099b33927278f5f948546d8e3176aba4dbf7a879b3a4`。45文件/21引用已核；20Native+7HTTP、whole120/child4/outer150、create-only、held CA/proc/mount/tools/identity、secret私密capture与host密文、O_EXCL、失败保留ACK/可能orphan已实现于隔离source候选。Owner15个唯一mock方法分三轮实际通过，不把12+9+6累加为27。root全文/双payload/最终hash后已作真实HW-P3盲交接。

独立5组286新检查于03:18:10.562053–03:18:10.942475Z在只读/非root/禁网容器实际退出0、EMPTYstderr、audit=[]；首次检查器漏预载hmac被tripwire拒绝，原失败和修订原件保留，不将其记作候选失败或audit0。独审PASS_SOURCE_ONLY_WITH_P3，P1/P2=0、P3=1；manifest `eecb0571efc94f99fe6a8ae9d72775295464e22cf052a526f5f82616e20e8179`。P3是本地result.json在close_output前保存，注入本地关闭失败时磁盘结果可能仍VERIFIED而最终stdout/exit为UNKNOWN/1；未来验收必须同时满足recorder exit0、最终stdout与磁盘逐字一致、native closed成功，禁止只凭中间文件。候选原字节不改。

没有有效phase/E、目标Token、principal/ACL或密文目录创建；源码候选与独审均不构成现场许可。PVE物理状态和网关问题待真实回答，旧不可达观察不续期。

已合并的四个PR仍只覆盖各自既定源码/材料；本轮候选、Spec及现场证据尚未提交或发布。本轮GitHub只读查询work-agent开放PR列表为[]，没有新的待合并PR；具体历史合并SHA见第十六轮回执，原生#4841仍仅三份准入材料。Parser仍未开始实现，权威WIP归属未确认；unit_zone接受、人工10+3、实际隔离及28TB P0仍各自待完成。后续合并按用户授权执行已审查、已检查的具体PR，不把合并作为机器或全Goal验收。

## 接受后进展与下一批执行条件

本节追加于第二轮只读采集后；下文保留首轮基线，不能把首轮的“未接受”或旧运行观察当作当前状态。旧六文档审查与摘要仍只证明冻结时的字节；本次更新不继承其通过结论。私有证据位于 `reports/local/v34-native-admission/` 和 `reports/local/v34-wave2/`，不发布原始现场输出。

### 已落实的准入与验证

- 用户接受原话“接受此 Spec，进入原生准入”已记录。BET 为 `BET-Y2Q4-T10-340401`；canonical Spec 的技术正文与已审阅草案相同，版本为 1.0.0，摘要为 `b7158773508c9baf659dc3d8bf11f9935c323c04c190304448110ff83d883b2e`。
- 用户明确授权公开发布及检查后合并。[原生 PR #4841](https://github.com/starlink-awaken/omostation/pull/4841) 于 2026-10-20T13:20:12Z 合并，提交为 `bb503074fc9b9268b0d657309e095d9104c0bf02`；仅含 Spec、真实接受记录及 pending BET。合并前 CI 为 22 SUCCESS、3 SKIPPED；三份合并 blob 与审查字节相符。这不是解析器实现完成。
- 独立 Clone A/B 已有 manifest、provenance 和 ready 回执。A 的原生 workflow 已 start，但没有成功的写面 claim。真正底层拒绝为 `WORK_PACKET_UNBOUND`：Broker 固定读取的本机 integration root 尚无新 Spec。修正本次调用的解释器选择后，authority status 正常；没有修改 Broker 或激活态。
- 本机权威 Workspace 的只读快照仍有 40 条 dirty status entry，新 Spec 不存在。运行记录没有匹配到这些写面的 active claim，**不能**由此认定工作已废弃。禁止替其他线程 stash、commit、reset 或路径覆盖。整仓快进会涉及超过本 PR 的源码、gitlink 和 hooks，须先完成负责人协调与接纳范围核对。
- WP-301 基准候选的计量与清理问题已完成独立合成复审；实际 Studio 基准仍 NOT_RUN。HW-P0 与 WP-008 的真实前置未完成，不补造 VERIFIED_PASS 收据解开门禁。

### 第二轮现场差异及实施顺序

| 工作线 | 新证据及其边界 | 下一具体动作与验收 |
|---|---|---|
| Studio 后端 | 13:35–13:38 UTC 的 SSH 白名单采集：受管 job 未运行，plist 端口8000、settings端口18080；两端口的模型发现均失败。此运行态 TTL 已过，只能作历史差异。 | 先刷新必要前检、核对并行维护归属和实际发行配置；仅在新证据仍显示磁盘配置与已加载入口漂移、且变更归属和授权范围明确时修复。已收敛则记录现状，沿用受管入口。保持loopback、解码上限2与48GB保护；通过原生AF→omlxc链验证后才能认定可调度。 |
| Studio 模型 | 限定模型根内14B有两个 incomplete 文件，未见完整权重；32B仅在限定扫描中未见。没有匹配到该范围内的下载进程，不能推断全机没有下载。 | 先查已安装/缓存/下载任务再恢复下载，禁止重复启动。固定14B与32B模型来源revision、完整性与模板；已有27B记录不替代本目标要求的14B/32B。资源前检及正式前置齐备后，先单路再双路；4客户端只验排队或拒绝，不开4路重解码。 |
| 单位双mini | 13:38–13:40 UTC：两机machine-id摘要和SSH host公钥指纹不同；指定root/管理源上下文的磁盘配置解析为禁止root密码登录，尚非运行daemon证明。Tailscale在限定PATH、包及服务检查中未找到，节点身份未知。5个精确隐私路径未见，不等于全机没有凭据。 | 保留既有SSH，不重复修改已具备的root策略。先落实S_public专用身份、运行权限与数据入口，再接原生任务；Tailscale安装/登录和实际Grants须有自己的回执。不得同步家庭配置、私有材料或单位受限正文。 |
| UM870 沙盒 | vmbr1为10.77.0.1/24，已有NAT；VM101/102仍接vmbr0。部分管理口DROP及防火墙服务运行不足以证明guest隔离。包内192.168.77.1不能机械替换现有隔离桥地址。 | 准备精确路由/桥/guest配置差异、管理源保活、新SSH连接与带外console、配置备份和定时回退；审查后再实施。必须从真实guest验证目标阻断及PVE规则计数，不能以主机服务状态或模拟测试代替。 |
| 原生Lease | 已有临时fixture正常单测与重开证据，持久化epoch/幂等能力应复用。R0 shadow记录、outbox lease与发布排他是不同合同。 | 独立复核实际输入与测试后，继续核对task/run/claim、epoch/版本、重试ID及消费者绑定；没有真实互斥证据前不称GOAL-04完成，不导入第二Broker。 |

Studio health/snapshot 两个安装脚本的字节已与本地可解析提交 `ededb1300e66113d8d06c2fa126517c8f07f7d88` 对应文件相符；这里只消除了两个脚本的短pin歧义，不证明整套release或正在执行的daemon均来自该提交。

### 同日后续运行观察与监控修复

14:00–14:06 UTC 的新采集取代上表中已过期的 Studio 运行态：受管后端已运行，loaded argv、plist 与 settings 均为 loopback:8000。谁完成此前变更仍为 UNKNOWN。18080 的同窗口 GET 连接被拒，8000 返回200；健康任务未配置URL覆盖，仍选用脚本默认18080，因此本次只修监控地址。

14:14 UTC 按既有机器配置授权，备份原health plist与旧health-latest后，仅设置health任务的 `WORK_AGENT_BACKEND_HEALTH_URL=http://127.0.0.1:8000/v1/models` 并重载。首次读回未见新回执，保留为失败；当时job为runs0、未见显式disabled记录，未能确定RunAtLoad没有执行的原因。14:15:57 UTC显式kickstart该health任务后生成新HTTP200回执；14:16:13 UTC读回确认只变该Env键，后端PID61661/runs1、后端及snapshot plist不变。后续900秒周期未观察，AF→omlxc推理验收仍NOT_RUN。配置、备份与失败记录见私有 `reports/local/v34-wave2/health-apply/`；实际运行态的300秒TTL不由本文或审查延长。

### 继续保留的完整出口

第一波仍须完成 GOAL-01 用户10+3校准与正式证据绑定、GOAL-02 的真实计算/身份/隔离验收，以及 GOAL-04 的共享解析器和既有Lease消费链接线。第三轮的存量语义归属结果见下一节；局部观察、材料PR和正常fixture不能替代其余出口。

28TB到货尚未确认；P0之后才进入精确设备和数据范围的加密初始化审批。原配额总计25.4TiB几乎耗尽28TB名义容量换算值，须按实盘空间、文件系统开销及恢复缓冲重算。无实盘身份、物理供电散热与P0结果时不选择diskX、不格式化、不迁唯一原件。

真实公开研究题、自有非OMO Issue、HumanVerdict和14/28日价值观察仍按原合同推进；没有真实业务运行时不填写净收益，不把本轮系统审计冒充Golden Slice。

## 第三轮落地进展与下一步

以下为同日后续增量，保留旧基线和失败记录。私有输入及实际命令在 `reports/local/v34-wave3/`；文档、审查和容器复核不刷新现场TTL。

### 存量证据已完成语义归属，尚非全量验收

冻结分母仍为123个普通文件、83个JSON。此次76项新映射、5项精确SHA引用此前结果、2项保守排除，合计83项有归属；不是83项通过。两项排除分别为Docker配置候选与consumer邻接审计，保持未打开、未哈希，不能以覆盖率为由越过配置与凭据边界。81个允许JSON的本次前后SHA稳定，原基线只有size/mtime的条目不补造历史内容SHA。

语义结果保留13项外层观测时间未知、58项缺原执行脚本SHA、63项缺原命令/退出链、80项缺完整argv、69项缺明确TTL或静态指定。这些是证据缺口计数，不能相加为失败数。包内旧`ADMITTED_CANARY`、旧owner提交、恢复复活记录仍是缺陷观察；迁移52→55缺少的三项阶段桥接仍UNKNOWN；Docker数据校验与唤醒记录不升级为业务恢复。

独立验证已在无网络、根文件系统只读、无capability、非root容器实际重放两份原检查器，均exit0；仅逐文件只读挂载92个允许输入，含上述81个JSON。遗漏、重复覆盖和将历史physical_pass提升为当前运行接受的三个反事实均实际拒绝，正控制接受。检查的是证据归属与语义，不是产品、硬件或业务功能。

固定输入与增量回执：`legacy-semantic-reconciliation/family-coverage.json` SHA `d0a04f3a92808dccbc658922371eca0963ed557f8bb51bab6ea699c3f06d2281`；映射SHA `6e6fb5fbedaa65d990b16e5e35785cc75eb99f74cf18257f09459701be0e3a4e`；`semantic-independent/container.SevenFieldReceipt.json` SHA `5aa07e1b6281f6e39bd8fff49fb1ccf3aae8a4bf95e7f076840bb3ab8b8d37a8`。10+3仍待用户真实勾选，不代填HumanVerdict。

### Studio模型文件正在准备，推理基准尚未运行

既有Studio代理的显式公网读取已成功，不新建隧道或修改全局代理。固定社区量化仓`mlx-community/Qwen3-14B-4bit` revision `a4d9b2df59d2c150bef02fcbe0d91046b7ca33a4`、`mlx-community/Qwen3-32B-4bit` revision `bcaaf7f538adf166c1080a2befdb4f6019f66639`；不要称为Qwen官方量化发行。26件清单合计26,769,744,977字节，来源元数据、逐文件大小/LFS SHA或Git blob SHA1均固定。

14:49:55 UTC启动单一下载进程，顺序14B→32B、文件并发1，显式HF endpoint与既有Studio代理、禁用隐式token，预留根盘20%空闲及额外空间。现有同名文件先校验；不同UUID的旧incomplete保留，SDK不续接这些旧UUID。15:09:14 UTC新14B分片仍在增长；随后同一进程输出14B `FILES_VERIFIED_NOT_INFERENCE`（12件、固定revision）并进入32B下载。该阶段消息本身没有UTC字段，不补造精确完成时间；只证明已执行的文件完整性检查，不证明加载或推理。不得因本地stdout安静或观察窗口结束再次启动。两模型整体完成后须核26项及终态退出码；仍需HW-P0/WP-008真实前置及原生AF→omlxc路径，才可开始1/2路基准。

实际候选脚本SHA `6d7d3d4f4c8dde53604593fee0948b0b64dc63e256cff1f30ebc3078ea3fcb1b`；独立候选回执SHA `f404efa7e0237cc8ddabf23bef4e666efad9c9e4592707692b26f990ee96fd37`。下载记录在 `studio-model-download/`，候选审查不替代下载后的完整性验证。

### UM870已做真实单端点试点并自动回退

VM101/102的guest agent可用；实际guest地址为192.168.77.11/.12，仍在vmbr0，vmbr1仍为10.77.0.1/24。VM配置`net0 firewall=1`及已有规则不等于启用guest防火墙，原options为空。未迁桥、改地址或重装。

14:53 UTC对VM101使用原生options digest/CAS，仅启用`enable=1, policy_in=DROP, policy_out=DROP`（D0→D1），有主机本地备份、新建180秒原生定时回退及两条保活管理SSH。真实guest到受控管理端192.168.77.2:22的无应用载荷TCP正控制，从可达变为超时，VM101 literal OUT DROP区间计数增加3；新管理SSH、QGA、VM102及所测host/DC状态保留。没有探测家庭HA/NAS，没有清conntrack。

14:56 UTC定时器确实执行、ExecMainStatus0/Resultsuccess；读回D0、原四条规则不变、同端点恢复可达。D1未留存；最后历史读回14:58:21，其300秒现场TTL已过。独立只读容器对16件manifest列项及69事件完成171项检查，实际拒绝“缺DROP增量”和“只创建timer、没有回退终态”两项反事实。最初规则尚未编译的rc1及回退后链消失的rc1均保留。

独审同时发现P2：旧helper把已触发timer的UINT64_MAX/infinity算成巨大剩余窗口；不能复用旧timer作为后续保护。新候选改为唯一timer、waiting且未执行、有限120–181秒窗口及精确回退命令，经独立容器检查后于15:26 UTC实际尝试；15:27:06 UTC在arm阶段保守拒绝，因为systemctl默认省略空Pre/Post属性。**没有调用forward，D0未变，D1未留存**。这次unused timer于15:30:06执行D1条件delete而得到255：当时仍为D0，不能写成成功回退。原始driver退出1，双管理SSH正常关闭，失败记录完整保留。

15:32:39 UTC另外只读复验：原native controls、QGA、四次新host/guest SSH均0；D0、VM101四条规则及其余所测baseline相同，无需force。postcheck回执SHA `e33a363c37789fbf8de8dabdccf1b1e5fb9d9370064c83e3d9dfce10db6682c2`。v2仅给`systemctl show`增加`--all`，不将缺字段放宽为空；helper SHA `458aacbac58caafb475148c5b4520214355acfbf7316544f2121a4c8b0da8dce`。独立容器104项检查/39个有限case通过，回执SHA `0a967b080508170c8a5fc643875f33cef4a88dd2858d3ce9a31c4ff94ee9def9`，v2未执行。stop后transient unit若被GC仍会保守拒留存并用fresh D1 CAS恢复，不保证实际D1留存；须解决这项原生终态判据后再继续。

即使日后D1留存，也只是封闭准备态。完整unit_zone、IPv6流量、公开出口白名单、收窄入站规则、VM102、网桥迁移和受限身份仍须分别验收。首次成功历史试点回执SHA `671a69377974e54700543745dda4447a9f75eaad668d6e89228a64834f016a18`；其独审回执SHA `12ceed922c3e7b0161726463a5f8370ec8bd3519843662b1cff3b711046bdbea`。

### 健康监控已迁域，单次900秒自然周期已观察

实际launchd日志显示14:14:09与14:30:57 UTC两次`pending spawn, domain in on-demand-only mode`；后一次距显式kickstart为900秒。GUI/501的on-demand reservation来源仍UNKNOWN。URL8000修复与HTTP200没有解决此定时运行问题；不得把旧latest当新健康。

已用唯一`/usr/bin/true`作业在user/501做原生探针：RunAtLoad后20秒自然runs1→2、exit0，无kickstart，随后精确bootout该探针，print113确认已移除。没有修改整个GUI域。只迁真实health标签：仅增加`LimitLoadToSessionType=Background`、gui/501→user/501，保留URL8000与900秒周期、备份和同标签回退。v1候选SHA `61b3944b0338667698f2f576991a6af6b0ca93a90cec866ee23964d2c2436cd3`未执行：独审实测发现源漂移后的回退可能启动未知脚本。v2仅增加回退前固定执行依赖重核，SHA `5516eb7696cae5ccf6c923a121b86dd5cffdca02c34cec2e943e6e789158dfe4`；新blind-handoff及原8项容器fixture复测完成，漂移时不bootstrap，正常回退正控保留。独审增量回执SHA `66483ab30a2f2ccf6b9ade5e681b425f838313271b10b6ceea88a31f3dfdb237`。

15:16:29 UTC真实check-only通过，15:19:20 UTC执行v2，备份位于Studio私有operations目录；安装plist由40bf02…变为 `f52b8dcec0ed5a99b778300e4fe6ea89d459e3976dfa078422a87164f77f639d`。15:19:39 UTC只读验收通过：user/501 health自然RunAtLoad为runs1/exit0，latest为15:19:20.974033Z/HTTP200；GUI同标签print113；argv、URL和900秒周期匹配，后端PID61661/runs1及snapshot runs2/exit0未变，五个固定输入的其余SHA不变。没有kickstart、HTTP生成请求或第二调度器。原始命令与读回在 `health-user-domain-apply/`，这只证明该瞬间。

15:34:47 UTC延后只读验收通过：user域runs1→2/last exit0，latest为15:34:21.123080Z/HTTP200，与首次回执相差900.149047秒；当前loaded周期仍900。该协调窗口在唯一bootstrap后没有kickstart或再次重载。GUI同标签仍缺席、后台脚本及配置摘要稳定，后端/snapshot loaded字段与前检相同。实际周期回执在 `health-user-domain-apply/SevenFieldReceipt-natural900.json`；这证明单次自然周期，不证明长期可用性或推理。

跨登录/重启持久性未知；现有install-monitor/helper仍固定GUI，后续须在既有入口修正维护一致性，不能添加第二个周期调度器。后端与模型下载保持原进程。

### 桌面管理入口已修正

15:23 UTC只读发现`Studio模型管理.webloc`仍指18080，8000/admin实际返回200。精确候选经真实blind-handoff与7项只读容器内存fixture审查后，15:34:21 UTC仅将该链接URL改为8000，原名字和644模式保留，原文件在Studio私有operations目录600备份。15:35:17 UTC另行只读采集确认新SHA `99917f4df4f722cf2d087297c69a2129361cd9e51412db22d1db6a0fc7589fe3`、唯一URL及admin200；未读HTTP正文、跟随重定向或触发生成，没有新建第二入口。候选源码SHA `51011e2ab92e0b228fef39d91d5909ef136e4d61fc9ed5e590f24d25425ac5c9`；实际回执见 `studio-admin-entry/apply/SevenFieldReceipt.json`。未通过UI实际打开；原安装器的默认地址仍需另行修正，不能重跑整套配置掩盖维护缺口。

## 第四轮增量（2026-10-20 UTC，上海时间已至21日）

本轮私有证据位于 `reports/local/v34-wave4/`。原运行记录、失败和旧审查不回写；下面均按实际观察时点表达，不延长TTL。

### VM101三项配置已在当次留存

v3于16:04 UTC再次在arm门禁被拒：即便`systemctl show --all`仍省略空Pre/Post；没有forward。unused timer最后exit255不能视为成功回退；16:09 UTC另只读核D0、原baseline、QGA及四次新管理SSH正常。随后通过精确原生D-Bus属性确认两个字段实际为typed `a(sasbttttuii)`、直接空数组`[]`；v4仅修该采集器，不把缺字段默认为空、不放宽原guard。原38项加8项fixture及独立反事实通过只支持这项源码修正。

16:19:56–16:20:53 UTC，v4真实driver退出0：新180秒定时保护、options digest/CAS仅设置VM101的`enable=1/policy_in=DROP/policy_out=DROP`，受控IPv4端点的新TCP由可达变为超时，literal OUT DROP计数0→3；八次新host/guest管理SSH与两条保活会话正常。精确停止本次timer后，Manager显示当前unit/job未加载，同boot时钟及原deadline余量成立；最终GET仍为D1，原VM101四规则和VM102/host/DC所测baseline相同。GC后的service历史为UNKNOWN，不能写成从未执行。实际链独立只读容器516项检查、8项反事实拒绝；回执SHA `24924a658a3c06f37c38ef90dbd48a6d78295093abc964a16255c5d923d29995`。

16:24:52 UTC超过原定时期限后，另外只读controls的11条原生命令全0、新VM101管理SSH0，D1及所测其余baseline仍一致；回执SHA `ed549f5bd8f981d4d4d16aa672842cbab4d16f95144ccbf035cbb12b90af6866`。这是该时点读回，不证明长期/重启持久性；每次现场观测的300秒TTL单列。完整unit_zone、IPv6流量、公开出口、入站收窄、VM102和网桥落位仍未验收。

### Studio维护源码已准备，未部署

独立worktree `fix/studio-maint-20261020`以既有8000端口声明统一维护入口；保留现有自定义port/CORS/Env、health固定release及实际域，跨域/未知状态前置拒绝，无差异不写文件或重载，fresh须明确受审release清单。工作台入口仅就地修已知URL并保留模式，不重跑整套工作站配置。28项fixture及项目检查通过，独立只读容器另检7组关键反例；这些不能证明macOS原生ABI、部署或新的900秒周期。

独审发现README仍误称更新pin并固定GUI停止，保留原REQUEST_CHANGES；仅修这两处后增量6项文案/链接检查通过。修正后13份源码组合SHA `c839fef38a711c5eecc6fe9246a00da77d443f5ddc5da939903657b2b9f6afb5`，其余12份源码未变。尚未SSH分发、切换现有服务或commit/push；当前运行health仍按第三轮原pin验收。根Desktop入口与工作台入口是两个不同文件，不能混称两者均已修好。

### 单位专用账号：原生失败已保留

两机精确machine-id/host-key身份分立；不据此认定unit_zone已就绪。16:15 UTC bot01只读前检通过，但16:16:03 UTC真实useradd退出3，状态为`INCOMPLETE_NO_ROLLBACK`；bot02未因此自动执行。16:18 UTC独立只读新SSH成功、指定用户/组getent2、home/mail路径未见；不证明所有账号数据库无副作用。

现场手册表明`-K`覆盖login.defs，而CREATE_MAIL_SPOOL属于useradd自己的默认文件，与exit3一致；原stderr正文未知，不补造。新v2移除该覆盖参数，前检及创建紧前只读`useradd -D`并要求唯一精确`CREATE_MAIL_SPOOL=no`，不修改全局默认、不导出其他defaults；21项有限fixture通过，等待独审和当次现场前检。仍须bot01新创建/锁定与nologin/唯一主组/新目录700/新管理SSH全部核对后，才单独处理bot02。账号身份不代表网络或受限数据隔离，也不启动worker。

### 模型下载仍沿用原进程

16:14:54 UTC只读观察同一下载PID71142仍在，14B两完整分片及既有文件校验阶段已记录；32B第一分片完整、第二分片partial约4.38GB。没有重启下载，没有加载新模型或开展真实1/2路基准；完整26项与终态、原生HW-P0/WP-008及AF→omlxc前置仍需分别验收。文档或源码检查不提升这些状态。

## 第五轮增量（2026-10-20 UTC，上海时间21日）

私有现场/审议材料在`reports/local/v34-wave5/`，账号实际操作仍按原批号保留于`v34-wave4/unit-public-account-actual/`。本轮没有提交、推送或新增PR；已合并#4841的范围仍仅准入材料。

### 两台单位Mini专用账号已实际建立

v2经过新的实际blind-handoff及独立只读无网容器21项原fixture+8项新增检查后，16:34 UTC逐台重新现场check-only。bot01于16:34:24 UTC实际创建，16:34:31 UTC新管理SSH和独立只读metadata检查全0；完成后才对bot02检查、16:34:47 UTC创建、16:34:54 UTC新SSH复验，全0。每台`omo-public`均password状态L、`/usr/sbin/nologin`、唯一主组；新home与work均0700。两机原生分配的UID999/GID989及账号metadata摘要相同，不是全局节点身份；每次操作仍分别校验不同machine-id pin和既有SSH host-key信任。

原v1退出3及`INCOMPLETE_NO_ROLLBACK`原件保持；新成功不倒推此前全数据库无副作用。16:44:15–16 UTC另只读观察两机mail路径均未见、`useradd -D`唯一选定项为`CREATE_MAIL_SPOOL=no`，没有导出/hash其它defaults。没有新增SSH key、可登录入口、worker或service；账号创建与unit_zone网络/受限数据FS隔离分开验收。串行真实账号/新SSH回执SHA `438f04b0de8a5d439a268c070e9d12be2e608d05e4ca508fee63c836ecde0f8d`；本轮独审只覆盖所列原始链，不因文档冻结延长配置时效。

### Studio工作台入口修复及维护源码整合

16:36:43 UTC通过受审`configure-workstation.py --apply --mode model-entry --port 8000`，仅将`Desktop/Studio工作台/本地模型管理.webloc`从旧18080改为8000/admin，原模式600保留、原件有私有备份。根Desktop另入口保持mode644/原inode/mtime；health、snapshot、backend三个plist SHA不变，admin仅GET状态200，未读正文/跟随重定向/打开UI或推理。16:43:23 UTC同源码再次执行返回changed=false；两个入口及三个plist的SHA/inode/mtime/mode不变，工作台备份数量1→1。这是实际无差异维护，不以fixture代替macOS执行。

仅为本次操作分发四份明确源码到Studio私有operations目录；没有更新其工程检出或现有服务release。实际回执SHA `6ba5b2027c1a1738057a9a6a1e0dc3e84066b2033c5dfbee9d51a736171284c8`。独立实现worktree中除README外的12份受审文件已按审查字节整合到当前筹备worktree；README保留本轮历史和路由说明，主树原WIP未覆盖。整合后28项维护fixture、项目检查、diff检查均通过，未触发远端CI。后续维护合同见[Studio维护说明](STUDIO_MAINTENANCE.md)。

### 14B/32B下载已结束，真实基准仍未执行

原单一SSH下载操作于16:38:10.897445 UTC退出0，stdout依次记录14B/32B的FILES_VERIFIED_NOT_INFERENCE，分别12/14件；运行源SHA `6d7d3d4f4c8dde53604593fee0948b0b64dc63e256cff1f30ebc3078ea3fcb1b`与启动绑定相符。源代码实际逐件验证固定大小及LFS SHA256/Git blob SHA1，模型revision及26件合计26,769,744,977字节沿用第三轮固定来源。原阶段消息没有各自UTC，不补造每个模型精确完成时刻；旧UUID partial未删除，也未重启下载。

16:54:56–16:55:06 UTC只读单遍采集26件实际digest，合计26,769,744,977字节：8件LFS内容SHA256、18件Git blob SHA1全部匹配固定PLAN，逐件fd读前/读后与路径metadata稳定。实际七字段回执SHA `66960fc7d38a45ad7b04234a7e916976007ffe454b48237980c7f044adaee6a8`。经实际blind-handoff，独立只读无网容器于17:03:26–28 UTC退出0，核19份输入、312项条件及15项反事实拒绝，无新增P1/P2；独审回执SHA `ad6d1dc77af930e59b512e84f3da77d9fe57835542e32db2e4c5391460a9af4a`。独审没有再次读取权重，原记录是point-in-time观察、文件变更须重核，不是集合原子快照或官方量化质量认证。

下载和文件完整性完成不代表模型加载、2路基准、P95、四协议或AF shadow准入已完成；没有触发生成或云回退。WP-301的真实HW-P0/WP-008前置及受管AF→omlxc落位仍未满足，不补造前置收据。

### unit_zone与原生源码准入后续边界

16:35 UTC两bot具备systemd257.9、nft1.1.3等有限系统能力，限定PATH未见所查容器runtime；不能由此宣称完整sandbox已运行。下一候选为本机执行UID的inet OUTPUT无例外DROP和root控制的独立FS视图；没有部署宿主nft/新service/worker。17:08:57–59 UTC，仅bot01用精确受审源码在新临时netns完成一次合成ABI检查：18条nft命令均在与host不同的同一child netns；CLI写入后JSON实际返回table/chain comment，同名create加后续chain/rule的整批冲突退出1且foreign结构不变，create加不兼容chain的失败批次未留下新表。fresh handle删除成功、最终表为空，自有PGID退出后ABSENT。原生七字段回执SHA `1f5ebf3c337b053a122cbdf309aaaa40506dc7cfcde060ff19a17f3d7df447db`；实际blind-handoff后交独审。未测试JSON输入写comment、超时分支或bot02；未独立证明错误批次实际提交内核，通用atomicity仍UNKNOWN。没有host规则前后采样或真实UID流量试验，仅UID规则也不覆盖forward/veth/L2/其他netns，不等于完整unit_zone。

16:34:30 UTC另只读核本机权威Workspace：main仍`4602ddb…`、40条dirty、新Spec缺失；Clone A保有已接受Spec，B干净但无Spec。权威固定读根不变，未同步、claim或覆盖在制工作。`sync-main`的dirty拒绝仅从源码核定，未实际运行；必须由既有owner收尾并由integration维护者核定整仓窗口，不能选择性复制Spec解锁。

16:38:02 UTC Studio筛选外置物理盘时未见≥25TB候选，只能说明当次未连接可识别盘，不推断到货状态。17:05:33 UTC另核六个明确工具路径：`/opt/homebrew/bin/brew --version`返回Homebrew 7.0.9，四个smartctl候选路径均未见；该brew的`list --versions smartmontools`退出1且无输出，不推断全机缺失。工具只读回执SHA `0f80f73f2e830824b1404d0b2c4e0c1cbd48dc0a341853abab337de0477cb216`。

随后依据既有软件配置授权，于17:13:08 UTC重核prefix/UID/owner/权限/版本，通过后执行唯一安装命令`brew install --formula --force-bottle smartmontools`，禁自动update/analytics/cleanup、非交互且沿既有代理。17:13:15 UTC安装退出0，实际Pouring 7.5 arm64 bottle，日志未见新依赖或源码编译；版本查询及`/opt/homebrew/bin/smartctl --version`均退出0，确认smartmontools 7.5。安装七字段回执SHA `5d55fa778eff2031c4cf288d414fd4747072a25775ecbe14f44a5194112bf67b`。没有sudo、services、SMART设备扫描/读取/测试、挂载、读块或初始化；工具可用不代表磁盘健康。GOAL-03仍须实际到盘后先P0无损检查。

## 第六轮增量（2026-10-20 UTC，上海时间21日）

### 两台单位节点的原生 nft ABI 已分别验证

bot02于17:19:34–35 UTC使用同一精确探针源码独立完成一次临时netns合成验证。18条nft命令均在区别于host的同一child netns：CLI→JSON comment/handle/expr、同名冲突批次后foreign不变、后续语义失败新表absent、fresh handle删除/final空、自有PGID退出后ABSENT均有原始记录。bot02七字段SHA `bf3b01ec5ee66754e48665053756cee8992195d152a17004860f9b18512f0a98`。

实际blind-handoff后，独立只读无网容器核13件输入、14项有限反事实，最终退出0；审查器首轮预期数量写错导致的退出1及定点修正保留，不记为被审探针失败。独审七字段SHA `d456f2b5719504b877bbc40ae6b2ccffb38d7ec8cb38319f8a30ff859c76e885`。bot01、bot02分别校验不同machine pin；工具内容或合成schema相同不意味着同一节点。两次固定失败终态仍不证明通用事务原子性/独立内核提交/JSON输入支持/宿主规则不变或完整unit_zone；超时分支未触发。

### 单位出站 guard 的纯合同已通过独立审查

独占worktree `work-agent-unit-egress-20261021`、分支 `feat/unit-egress-20261021`从`8d3daa1…`干净基线起步；原生托管worktree工具因任务根Project不是Git仓返回终态错误后，使用Git fallback建立，未复制其他WIP。仅新增纯合同及测试两份文件，真实RED→GREEN保留，16项测试方法、项目检查、完整新增源码AST/空白检查通过。源码SHA `42eb213a6fb88e7fe1a7b5a5b6ed0fbc184b031d96e6e8866d84f0559bf1c783`。

经新的实际blind-handoff，独立容器执行14组检查及111项被拒绝变体，规格PASS、代码质量PASS_WITH_P3_DOC_NOTE，无P1/P2；审查SHA `60a586f4b8a1064789d9761dc8349423544ca02ac987b6d77b00c18473b867a5`。P3为bot02后来已实测而源码仍写未实测的说明，纳入下一阶段修正。严格身份/时效、完整线程UID观察、目标同名表拒绝、逐字段唯一DROP结构和重复JSON键拒绝目前都是纯合同能力，不是现场采集或防火墙部署。状态机/真实adapter为下一阶段，不以原fixture字段冒充原生事实。

### Guard 状态机最终审查要求修改

Task2 已补充默认 check-only、显式 apply/rollback、受控源与操作文件、原生 adapter 和43项合成测试，但最终独审结论为 **REQUEST_CHANGES**，尚不允许真实 root apply 或保留试验。审查SHA `58f54c06cfdac2b332efdd8302dc8da5ab1fb1d5b4df9ffd6694613d5d20dc63`；只读无网容器执行18组定向检查，其中包含缺陷复现，退出0不表示候选通过。

F1/P1 是历史创建归属证明与当前操作新鲜度混用，导致保留超过300秒后不能用本工具显式回退；F2/P2 是实际采集的阶段观察、线程计数和部分失败证据未进入回执。当前一批修复将保持原创建材料字节不变，以不同 operation_id 的新鲜显式操作绑定历史证明，并保存最小脱敏实际阶段证据。该澄清属于运维工具内部计划，不代表新原生 Spec 已接受；修复仍须完整差异复核和新的实际 blind-handoff 独审。没有部署宿主规则或借合成结果声明实际流量阻断。

修复候选已冻结，源码SHA `60704248757c0edd68aa96c91d65df06e6dd160da55a799a1f539ccbddc9e3fe`。原43个runtime用例及方法AST逐项保留，新增16项合成用例，59项通过；在精确原源码重放同一59项得到13个failure/0 error，RED与GREEN均保留。root已全文读取三文件精确增量，并实际运行新的blind-handoff，48项输入绑定SHA `52940c0b7a2d639774b6069a272405db5a00a5f2aab7ec8030e1c197dd26ee3c`。增量独审现为PASS_WITH_P3_ADAPTER_BOUNDARY_NOTE，审查SHA `567df295d43f1c8eda3e5b40873ac17d94db2f9bfccbe9ce2066a1931db95c5c`；F1关闭，F2仅在固定Native/合规adapter范围关闭。实际独立容器18组定向反事实及一组补充错误码边界验证退出0；补充PASS含P3现象复现，不能当作该边界已修复。原REQUEST_CHANGES原件保留。三份精确受审文件现已复制到本worktree，并增加离线CI入口，本树集成检查已完成：guard59项、Studio28项共87项通过，项目检查、3.9 AST、本地链接及空白检查通过。新增文件no-index差异退出1的解释见本地控制实验，原协调脚本两次错误断言与原始记录保留；这不是源代码测试失败。GitHub CI未触发；没有部署、提交或发布。

剩余P3：GuardRefusal构造器限制固定码，当前Native仅用固定码；外部custom adapter若事后篡改公开.code属性，仍可能输出未知字符串或导致JSON序列化失败。没有发现当前真实CLI的输入可达路径；不得声称任意custom adapter异常对象均已加固。后续可统一安全reason投影。真实部署的目录、启动环境、操作材料、同窗口正控/负例和管理链路仍须另审验收。工具说明见[单位出站guard](UNIT_EGRESS_GUARD.md)。

### 双栈前正控的真实拒绝与诊断保留

bot01于17:30:10 UTC执行一次前正控collector，在metadata前检即退出1：`files initgroups`选中组列表为空，而源谓词要求包含主组989。尚未bind、listen、创建降权child或连接，四个连接均NOT_RUN；随后新的管理SSH true退出0。原失败七字段SHA `642ff1a9fa481c6009952a7f5531813cc0fd2b7fd23372e1026784908b97c1dd`，不能称网络失败或guard阻断。

17:32:14 UTC定点只读诊断取得安全原文：`id -G omo-public`返回`989`，`getent -s files initgroups omo-public`仅返回目标名和空白。已安装getent手册未明确primary/supplementary包含规则，不猜glibc内部原因。诊断七字段SHA `de16b6af2178a93d8998ad492cb2fdd7b356e09539e7a9b2f888adf0d3eb7af3`。修正候选将以实际组ID集合校验，并继续在降权后核内核UID/GID/Groups；新源未经审阅不重跑，原拒绝不覆盖。

v2经精确源码差异审阅后，于17:38:22 UTC唯一一次实际运行成功：root和目标UID分别完成IPv4/IPv6共四次connect及四次对应peer accept；目标child的四Uid999/四Gid989/Groups空、socket前仅stdio，两个自有PGID自然退出后ABSENT，listeners经finally关闭。随后另建管理SSH true退出0。v2实际七字段SHA `edf023e02f1c90e56d61bcee7fa92b581a72ccb6ea4a79f3ad21a80410fccc39`；经实际blind-handoff，独立容器15项反事实通过，完整审查SHA `e8d19ad3c5d22896f2c8b8f89b3f302c3b5afc8897083e237a56d961d6ae059c`。没有额外事后端口探测、没有触发超时分支；只支持该窗口的loopback正控，未来真实apply仍须同维护窗口fresh前正控，不能提升为DROP或unit_zone验收。

### 完整 unit_zone 的原生执行后端仍需交付

只读源码图确认复用OMO `dispatch_admitted_workflow → dispatch_task → transport/Runtime`的admission、WP/instruction绑定、ACK与lease；所查源码未提供可直接配置的可信UID/Linux文件系统隔离后端。KEI或ACP权限声明、macOS Documents只写隔离不作为Linux读/网络隔离证据。源码图SHA `7703f9865afd3a0724a9824911d906646e8989a0f200b2da054e78fff33ddffa`。

在本机权威HEAD `4602ddb…`的指定427份已跟踪公开治理文档中，未找到覆盖该后端的accepted范围证明；不外推远端或其他分支，也不借用Parser接受。范围核对SHA `9632b27478fdc411c620e6ab09e0e75b1c57adfb772e62e7b43778be4c73a6b3`。后续原生Spec须覆盖真实身份、root控制的只读rootfs/公开输入与独占输出、PID/proc/网络/fd/env/资源及全后代回收，并经真实接受与准入；当前没有新增原生claim、worker部署或宿主规则变更。

[原生unit_zone Spec草稿](V34_UNIT_ZONE_NATIVE_SPEC_DRAFT.md)已具体列出上述交付面，并明确bot-01→bot-02与UM870/HW-P3区域分开；如缺canonical节点身份，只能经现有Mesh准入登记，不能私建平行通道。初审发现公开输入整run不可变与controller/backend crash/restart恢复两项P2，原拒绝保留；修订版本SHA `ef4ddfd651de0a06bb78567c60e2f5b97105965ca164bff5957c5d239d3cb2d0`的两项P2已在Spec约束层经增量独审闭合，审查SHA `2571e1840d2a5da607fb6e1ab596c5afc72127d69aa383db593af8d3217bb378`。这不是实现或安全证明。已向用户呈具体Spec接受问题，当前仍DRAFT/未接受、无新BET或原生claim；不得从提问工具的受理回执推断用户已同意。

### Linux 能力文档与 UM870 SSH 基线

17:48–49 UTC两bot的版本、namespace配置项及四份已安装systemd手册进行了有限只读采集。systemd257提供相关隔离配置语义，但部分指令在内核不支持时可能无效；配置项或手册存在不代表隔离已生效。报告SHA `74f09a838f956def6b8159a783c99f86b551ef4f4b0204e76c5c93892bcf8e19`；未启动service或试验新namespace/mount。

18:02:37–38 UTC，UM870 PVE与VM101/102的既有MBP root keyclient均连接成功。固定sshd默认解析与UseDNS=no下的限定root/client-IP解析中，PVE PasswordAuthentication=yes、两VM为no，三机PermitRootLogin均为without-password、TCP/X11 forwarding均为yes。报告SHA `95dc48fa687d5165f400e291583bfcd38b62d060b63692ace2af69e3563d321d`。这不证明root密码可登录、所有Match条件或运行daemon的实际入口；没有修改配置或reload，收紧仍须审查现有连接依赖、备份、定时回退及新连接验收。

VM101于18:22:22 UTC执行精确受审入口collector一次：machine/root门禁通过，唯一`systemctl show ssh.service`退出0，但有限parser拒绝为`UNKNOWN_SYSTEMCTL_SCHEMA`、collector退出1。两层transport退出0只表示安全JSON成功返回；MainPID、binary/config及reload入口仍UNKNOWN，后续socket/envfile/proc读取均NOT_RUN。原拒绝、源码pin及实际命令保留，未改配置、检查配置或重载服务。报告SHA `8de8341ae9a8bec085f08f47ebbefb8187e2bb7ed79100a436226b4612990f86`；后续仅筹备不导出原值的schema分类诊断，不猜unit故障或自动重试。

### 28TB 到盘条件再次只读核对

18:08:21 UTC沿固定collector原样仅执行一次，Studio仍为UID501/Mac17,14，external physical筛选中≥25TB候选为0；不推断到货或健康。本轮PATH已可见smartctl7.5，仅执行版本命令，三条固定命令与SSH均退出0。未运行diskutil info、磁盘SMART查询/自检、读块、挂载、sudo或初始化；观察TTL300秒，报告不续期。新证据位于`reports/local/v34-wave6/vault28-attachment-refresh/`，GOAL-03继续等待实际可识别介质。

## 第七轮增量（2026-10-20 UTC，上海时间21日）

### bot01 受控文件安装与真实默认 check-only

18:53:02–19 UTC，精确受审driver/transport沿既有strict MBP链路仅执行一次，实际安装全新root:root700操作目录及六份root400/500材料，guard源保持 `607042…e3fe`。完整原生receipt原字节SHA `b98f699e989f05a4f1bcbb98a60abe64b398aa03d2340b1cdd21f75eecf2271e`；结果CHECK_ONLY_READY_NO_MUTATION。账户UID999/GID989及唯一组/锁定匹配，125进程126线程完整扫描、四UID目标计数均0，所有family目标表0、总表0；8条只读工具命令均退出0。详见`reports/local/v34-wave7/unit-egress-native-preflight-actual/REPORT.md`。

这次真实持久效应是受控文件安装；没有apply/rollback、规则写入、流量pilot或完整unit_zone准入。300秒binding/观察不会随报告刷新；后续pilot必须新操作材料及同窗口fresh双栈正控。内层SSH精确起止UTC未被原transport记录，只有外层实际时间界与bot01时间；第六文件SHA来自精确源重建与实际persisted标记，不冒称独立远端重读。超时/独立PGID后代/root writer等边界保留。实际blind-handoff后的独审现为PASS_WITH_P3_BOUNDARY_NOTES，审查SHA `64c9d2438ea187f923419bcf3a0bbb8929f3da0c79dc31c03ab0594bd6752e88`；只读无网容器11组定向检查通过。首轮checker mock缺少exc_info的失败原件保留，修正仅涉及checker；P3仍为内层SSH精确UTC缺失，以及输出选择器依赖固定producer而非通用递归脱敏。独审只支持历史安装和默认check-only；双栈pilot仍仅在新候选目录准备source。

单次双栈pilot首版driver SHA `a25da58044cf6b0020625b26b369ae21c21474024c19be9cf052cbcc83fb54fb`已完成8项本地mock，但新blind-handoff后的独审为REQUEST_CHANGES，审查SHA `d9d8ba5f89b9082867e261738109bae0ea01d7c342b5d4503e217ae03a1194f5`。19:23:01–03 UTC实际只读无网容器10组断言复现了F1/P1（父进程回收后数字PGID可复用，后续SIGKILL可能误杀）及F2/P2（负控意外CONNECTED时已解析观察未保留）；10/10不是源码验收通过。P3仍为exact-producer选择器边界。旧候选与拒绝原件冻结，两项已作为同一批交新candidate-v2修复；没有现场apply/rollback或流量试验。

修复期间又定位到共享依赖：旧 `607042…e3fe` guard 的LinuxNative._run，以及旧preflight driver/transport，都存在失败后poll可能已回收父进程、仍按旧数字PGID发SIGKILL的相似路径。旧安装与只读观察的历史事实保留，但旧源码独审未覆盖这个反事实，不能继续作为后续执行许可。已另批在隔离worktree修核心guard；新安装包也必须采用修正且受审的runner，在全新root目录安装并完成新source默认check-only，再更新pilot绑定。原安装六文件和历史SHA不改。本批还将默认SIGCHLD/no-reaper条件纳入Popen前门禁，禁止内核自动reap或自定义handler破坏生命周期锚点；代码与负例尚待冻结审查。

### VM101 默认配置路径与控制事实

18:51:08 UTC，固定SHA的sshd新调用-T -ddd恰有一个顶层默认路径marker，固定/etc/ssh/sshd_config唯一命中；12安全选值与此前基线一致。service PID760、KillMode=process、启动monotonic字段及controlgroup已实际读取，前后service/文件与映射exe SHA一致。原生三命令及两层SSH均退出0；内层SSH stderr非空仅分类，原文不留。报告SHA `310eb11e3104d10ce73032ab4c574a4a07b8f37f5c4b4b137ece33546c8ab0a6`。

证据仅支持同SHA新调用默认路径和当时控制事实，不恢复历史daemon argv，不证明配置已改。当前准备原字节opaque备份与原生短时无害callback机制；没有sshd配置写入、独立-t、HUP/reload/restart或回退timer执行。真正配置变更仍须已审具体差异、实际5分钟回退已设、原生检查与新SSH验收。

备份/短noop源码v2补齐实际命令日志与部分效应字段：原8方法保持，新增2方法在旧source上RED、新source上10项GREEN；driver SHA `ddf5fbb8ee197245816acdbccb04ce5a4889e275504a8d14bfe4128e1c6d5d2e`。新blind-handoff后独审仍为REQUEST_CHANGES，审查SHA `a411b7f047ab0ab3f13a39735ac8d897194f27ba1b50f1ffbaf9530ff3cbe8d2`。最终19:26:23 UTC实际受限容器10组检查中，R1/R2有限负例符合预期，但复现1项P2：复用command在Popen后、try/finally前构造/注册selector，初始化失败会遗漏已启动子进程与管道清理。首轮checker argparse mock缺失的失败保留；两秒argv配置与完成窗口核验不证明实际精确两秒延迟。只在新candidate-v3修复runner及必要嵌套pin，旧source/历史观察不改；没有真实备份、timer或SSH策略变更。

### 第七轮修复集成与 VM101 实际部分结果

核心guard已在新候选修复为 `14a2caf4…f9ffb`；独审报告SHA `6ee7c2296a37ca8ed3dbcdfbff24d1c0a612b430bc90763fd173d6709f995d1c`，实际只读/非root/无网容器9组55情形通过。随后原字节集成到本隔离worktree的guard、测试与说明三文件，19:54:08 UTC实际运行61项定向检查退出0，审计违规0。普通wait前撤销生命周期归属、已reap或未知不发破坏信号、资源独立收尾；默认SIGCHLD的Python查询不能证明native SA_NOCLDWAIT不存在，单线程/无外部reaper仍是前提。继承custom adapter错误码P3保留。只完成源码集成，旧已安装6070文件未改，新安装/default check-only包另送完整独审；尚无新source现场安装或流量证据。pilot v3已修复资源收尾及原F1/F2，但仍指向旧guard/旧安装路径，禁止执行，待新安装材料后重绑独审。

SSH备份/noop v3源码独审曾为PASS_SOURCE_REVIEW_ONLY（报告SHA `c564e2998420a8b7a5f65a06243d30a9c22ce3abd6ea2db5f5ac60c1672b56fb`，实际容器10组68情形通过）；这没有证明真实systemd完成表示兼容。19:57:39–59 UTC精确一次实际执行，原配置3446字节opaque备份、metadata255字节、callback1928字节已验证，noop创建返回0、归属已证明。但driver在UNIT_PROOF以CALLBACK_UNKNOWN停止，inner退出1、outer仅安全封装退出0、本地执行器退出2；没有marker检查、stop或重跑。报告SHA `f429edd047252ca68f9129bdd597936e2dc68a4546893e2ef994a253bfc635ce`，私有完整证据位于 `reports/local/v34-wave7/um870-ssh-prepare-v3-actual/`。

后续只读诊断v1全属性跨类型校验自行拒绝；v2保留service状态但timer格式被拒绝；v3仅查同一timer。20:06:52 UTC service实际active/exited、Resultsuccess、ExecMainCode1/Status0；20:08:50 UTC timer实际active/running，LastTrigger为`13h 33min 15.913075s`。原谓词要求timer elapsed且时间为正整数字串，与现场表示不兼容；后续观察不能替换原失败瞬间未保留的raw。精确timespan触发微秒48795913075可与service时间排序，原begin未持久化，不补造精确两秒证明。service成功不等于marker与本批收尾完成；只准备既有对象补验和精确本批停单元的候选，不再新建noop/备份。SSH策略、配置文件、reload/restart及5分钟回退均未实施。

20:13:57 UTC新安装包v2独审实际只读无网容器10组81场景，复现1项P2：三份runner在普通wait异常后仍会poll(None)重新授予SIGKILL资格。此为保守生命周期合同缺口，未证明真实CPython误杀；报告SHA `0fdbabe73bf390f908ec61837129193bde57e244cc45e45b47703ad0afb0f31e`，REQUEST_CHANGES。已交新v3最小修复：普通wait前永久撤销独立信号锚点，保留wait前live timeout清理；不再复用8759执行现场。guard14a2本身已采用该保守规则，未被此finding推翻。当前新安装与pilot仍NOT_RUN。

GitHub只读核PR1仍OPEN/DRAFT、旧head8d3daa…且CONFLICTING，11:06UTC的旧CI不能证明本轮WIP。fetch发现main已变为bf3a3e5…并含监控修复、bot03及凭据清理；独立合流worktree正解决5冲突并保留main已移除的含口令seed处理，禁止再入树。该合流只针对现有PR筹备内容；当前WIP的Studio/guard/Goal增量后续单独交付。没有将main分支的历史报告当作本轮现场验证，也没有将旧分支祖先正常合并回main。

### 新 guard 安装与 VM101 noop 补验实际完成

新安装v3的失权修复已独审通过（报告SHA `68707d9cfdd71ab6059ee85d2e926ca5a50ef1bf240a3835d8e0dd4e69fb15cd`，实际容器42场景/audit0）。20:31:44–20:32:02 UTC精确一次执行，在bot01全新root700目录安装guard14a2/root500和五份root400材料，第六报告实际persisted；真实file CLI默认check-only退出0。报告：`reports/local/v34-wave7/unit-egress-native-preflight-v3-actual/REPORT.md`，SHA `f6e54cfa8e62a92d5fba5be764bad5634784745a085b8379dcd305a09aa4ad35`。Native原6211字节SHA `6b5266eaba8d0b269c925a00121cbdf19920f94a1e62619803c91ab40965b063`；账户匹配，125进程126线程完整扫描四UID目标均0，总表0，8只读命令退出0。inner/outer实际UTC均保留，第六文件仍只源码推导，旧六文件未读写。无apply、流量或完整unit_zone；300秒观察不随报告续期。新pilot v4只准备新source/path及已审runner重绑，执行前仍需fresh自身binding、双栈正控及完整pilot独审。

VM101既有noop补验source经独审9组92情形/audit0通过（报告SHA `c976c184276806b6f1f3753d7a7fa3049179a4268fa364b2c5cdecba2a727fc1`）。20:37:25–39 UTC精确一次补验，fresh身份、两轮完整unit/Invocation/时间、callback1928字节、marker61字节、metadata255字节与opaque原配置/备份3446字节相等均证明。仅stop原批次两noop单元一次，两个inactive实际确认；7条Native命令及outer退出0。报告：`reports/local/v34-wave7/um870-existing-noop-reconcile-actual/REPORT.md`，SHA `060624b7824943a9eaed2e2089d1a311ffb6a295d780622c9a7716a28e8dbc0c`。未重跑prepare或创建备份/timer、未删除原文件，原UNKNOWN不回填。inner SSH UTC和原create begin仍null；不证明精确2秒或5分钟回退，SSH策略尚未变更。

PR1首审发现CI缺少tracked seed显式拒绝(P2)及新索引顶层旧时间(P3)，已在独立合流树一次修复为a991efad…，仅改两个文件，原来源和local快照时间全部保留。目前仅本地commit，待新独审、同SHA新CI后授权squash；本页WIP不并入旧PR。当前树扫描0候选不能证明旧祖先无秘密，禁止普通merge接回main。

### PR1 合并交付

20:50:15 UTC，PR1已按用户授权squash合并，提交`899800b51183d2c4330a286517138a7c98aea907`。最终独审两finding闭合，报告SHA `d904093ae9064a2423ace60ed05533bbcea31d07d6da4c80db9256fe9c9d868e`；同审查head a991efad…的两份新CI与合并后main CI均success。已核GitHub MERGED、当次main引用、合并树与已审树完全相同，且合并提交仅有当前main bf3a3e5…一个父提交。详见`reports/local/v34-wave7/pr1-publication/REPORT.md`及七字段回执。本页未提交WIP及后续硬件/原生准入工作不在旧PR交付范围；隔离工作树保留，整体Goals未完成。

### Parser 原生准入条件未满足

18:41:09–10 UTC只读核本机权威main，HEAD仍4602ddb…、dirty条目41，精确accepted Parser Spec路径当次仍不存在。Git可选索引锁关闭，未fetch/sync、复制Spec、root override或再次claim。报告/七字段在`reports/local/v34-wave7/native-authority-readonly/`；这不是当前持续状态，HEAD/文件/工作区变化需重核。原生unit_zone Spec仍待真实接受，不借用Parser接受或候选问答受理结果。

## 入口与职责

| 需求 | 既有权威入口 | 本轮落位 |
|---|---|---|
| Goal 拆解、资料版本、舰队筹备 | work-agent；v3.4 GoalCatalog | 候选输入及证据引用，不作为正式任务数据库 |
| 派工、claim、任务状态与单写者 | Workspace/projects/omo；Mesh、原生 workflow/Broker | 保留唯一控制面；不导入包内 SQLite 为第二个 Broker |
| 人工裁决、场景准入 | Cockpit、原生 Scene/Spec/BET 合同 | 不以 prepare、自检或勾选校准单代替接受决定 |
| 逻辑模型路由、local-only | AetherForge | 所有本地推理经过该入口；不直连绕开路由策略 |
| Studio 物理后端、限流、指标 | omlxc + Studio oMLX | 受管推理节点，不承载第二份 OMO 状态库 |
| 隔离执行、浏览器与 VM | UM870 / 原生 Runtime | 先核实隔离和恢复，再接不可信负载 |
| 材料及七字段回执 | reports/README.md | 原件保留；新回执引用旧证据，不覆盖或伪造历史 |

原包路径：`materials/extracted/v3.4/OMOStation-v3.4-GoalHarness-20261020`。包内 `.omo-harness` 已有 11:45:07 UTC 生成的 31 个任务包，均为 `HARNESS_PREPARED_AWAITING_AGENT`，不是本轮执行回执，也未验证为原生 claim。其签名和示例密钥不接入生产。保留这些原件，不重复 prepare 覆盖。

## 本轮已执行与真实边界

- 原包 `./omo-goal.sh selftest`、`status` 均退出 0；日志在主工作区 `reports/local/v34-startup-20261020/`。selftest 跑了 6 个 canonical 单测、8 个场景负例、12 个人本负例及 1 个解析 fixture；另检查 61 任务映射和 DAG。它没有证明 8 重守卫全部生效或硬件上线。
- `status` 直接读取包内资产 JSON，并固定打印守卫“100% 激活”；未探测现场。`cmd_blind_handoff` 的 `actual_blocked=True`、`actual_side_effects=0` 是硬编码输入，不能当真实反事实探针。包内 `code_sha` 又是 envelope 的截短摘要，不能充当运行代码 pin。
- GOAL-01 旧“84份”来自历史快照。11:54 UTC 冻结口径：排除 3 个 catalog 与本轮 startup 目录后，既有 123 个普通文件、83 JSON；不是 123 份合格验收。JSON登记、解析与七字段语义核对分开：第三轮仅打开81个允许JSON，另两项保守排除。字段缺失不等于内容全部失败，旧合同旁路映射，不改写原件。
- 现有 acceptance registry 的 164 项仍全部 `NOT_RUN`；105 项 `UNRESOLVED`、59 项 `CANDIDATE_ONLY`。原包 Gate A–E 不自动解决现有 `GATE-*` 来源绑定缺口。
- 本地 Workspace/OMO 有他人在制 dirty 改动，不覆盖、不切分支、不带入本轮交付。Panorama brief 的生成时间为 9 月 21 日，只用来识别边界，不当当前运行事实。

## 三条首波工作线

私有证据索引：隔离工作树 `reports/local/v34-coordination-20261020/baseline-manifest.json` 在12:07:54 UTC复核上述123/83口径、源码pin与dirty，摘要 `1c686f73fcf8a9a50fa5d45d9ad370bbb5d47781be61c4ddb42159bdaad4682c`。该索引仅包含元数据与字段是否存在，不是存量JSON语义全审。

| Goal | 已有证据 / 当前缺口 | 下一具体动作 | 出口条件 |
|---|---|---|---|
| GOAL-01 | 原包自检与来源结构审计已观察；旧摘要有过期项；10+3未填 | 冻结源 SHA/dirty 摘要；按现有证据家族做七字段旁路引用；见[校准单](V34_SCENE_CALIBRATION.md) | 新回执含实际命令、时间、代码 pin、TTL；未知保留；用户确认真实实验题目 |
| GOAL-02 | Studio 身份、空闲、并发配置已只读核对；MBP 找到 UM870/bot01/02；尚无本轮正式并发基准 | 通过原生 AF/omlxc 形成精确 Studio placement、local 路由与拒绝云回退；先隔离测试再 shadow；核对 Debian 双 bot 的身份与授权面 | 1/2 路真实 TTFT、token usage、延迟与 swap；云回退拒绝；单位数据域隔离；UM870 网络隔离独立回执 |
| GOAL-04 | 三入口解析口径不一；原生 Broker 已有 claims/lease 机制，不能直接换包内实现 | 在 fresh-main 隔离检出复核最小缺口；拟定 Parser Spec 与合法输入回归；原生 lease 只扩展既有机制 | 真实 accepted Spec/BET→start/claim；独立 Clone A/B 正常契约测试；盲审；不激活新的 Claims Authority |

GOAL-01 的 `WP-008` 依赖 GOAL-02 的 `HW-P0`；GOAL-04 的执行入口依赖 Gate A。上述依赖未满足时，只做筹备和独立静态审议，不把它们从 DAG 中忽略。

### GOAL-02 现场差异（11:53–11:57 UTC）

以下现场事实来自执行者工具输出的忠实摘录；独立审查未重采集，inline采集脚本code_sha仍UNKNOWN，不构成运行或隔离验收。私有回执：`reports/local/v34-benchmark-candidate/ssh-observations-excerpt.json`，摘要 `bc8d8152565be7292511ff9ec57c4b663a0df37d8399a1590b96b1680baa830b`。该摘录不是完整raw log；MBP AF/omlxc配置映射另来自执行者只读审计摘要，尚无完整原始回执，不作为服务加载证明。

- Studio：`Mac17,14 / M5 Max / 64GiB / 18C`；根卷可用约 808.5 GiB；oMLX 运行，磁盘设置为 loopback:18080、并发 2、48GB guard、model_fallback=false。配置摘要不证明 daemon 已加载或云路由隔离验收。
- bot-01/02：从 MBP 使用既有专用 SSH key 成功只读登录，实际是 Debian，i5-2415M / i5-2520M、各 4 逻辑 CPU、约 16GB。machine-id 摘要与 SSH ED25519 指纹各异；不据此宣布全部身份、凭据和 unit_zone PEP 已验收。原包统一“i5/256GB/macOS”流程不能直接套用。
- UM870：`exec-host-01`、PVE 9.2.2、8745H、16 CPU，root 可用约 83.1 GiB；vmbr1 已存在并 UP，为 10.77.0.1/24。VM101/102 仍挂 vmbr0、网关仍指临时 NAT 192.168.77.2；PVE firewall enabled/running 不证明 guest 隔离。不得再次“新建同名网桥”或跳过迁移验收。
- MBP omlxc 配置未找到 Studio 后端。AF 标签为 shadow，mini 为 legacy；标签加载不证明当前配置已接受。包内 `local_only` 与原生 `routing_mode=local` 需显式映射并测试。
- 现有 omlxc benchmark 有合成字段：daemon `benchmark_model` 写固定数值；另一 runner 把流事件数当 token，并合成 warm latency。不得调用它们后把数值写成实测吞吐或冷暖启动结果。

并发方案：先 1 请求，再 2 请求；如做 4 客户端负载，只验证排队/拒绝与最大同时解码仍 ≤2，不开 4 路重解码。预先确认无其他评测/编译重活；固定一个已安装模型、prompt、输出上限与 warm/cold 定义。没有实际 token usage 时 tok/s 为 null，不拿 SSE chunk 数替代。小样本不声称 P95 稳定或模型排名。

单位节点只下发 S_public，家庭 NAS/HA 和单位受限资料不参与联调。不复制家庭钥匙串、Magpie 配置、NAS/HA 凭据。现有记录曾提示历史 root 口令泄露风险；不读取/使用该口令，需核对轮换回执。

## 原生改动的具体审议面

1. **Parser**：三个现有 scene CLI 共用一个纯读取库，收敛 FrontMatter+Body 选择与验证规则，保留原生五级 lifecycle；目前未定位到可直接扩展的共享parser模块。写回获准状态变更时同步已存在的冗余镜像字段，防止下次读取冲突。包内实现仅参考，不盲目替换 PyYAML 或放宽未知格式。
2. **Lease**：核对原生 claims authority、epoch、幂等及 scope 机制与最新 main 的既有修复；只补真实缺失契约，不引入第二个 SQLite 单写者。独立 Clone 必须有各自 `.git`，但真实 claim 仍经同一权威 Broker，不能“两库各胜一次”冒充互斥。
3. **Harness**：原包作为离线 goal/task 编译输入；正式执行最终委托原生 workflow。guard 状态由实际实现/测试回执推导；盲审只生成待运行 probe 描述，真实结果由 verifier 执行后给出。没有真实结果就 NOT_RUN。
4. **Receipt**：七字段中的 code_sha 是实际执行代码及 dirty 摘要；envelope 摘要单列。原生 run/claim id 通过合法接口获取，不手写生产 `.omo`。

实施顺序：确认候选 Spec→原生接受/准入→GAC worktree→bootstrap/start --profile/claim→改源码和定向测试→blind-handoff→独立核验→提供 diff 与回执。不得借用已 done 或无关 BET，不伪造 `decision://accepted`。若 native 命令本身会自愈写状态，应先在隔离副本确认落点。

本轮 GAC claim 首次遇到系统 Python 3.9 不支持 datetime.UTC；显式使用 Homebrew Python 后退出0，创建 `/Users/xiamingxing/ws-v34-goal04-20261020`。根 pin 为 `fccce2b5b91594089a182ca6b794bee709aee88a`，OMO pin 为 `36c64babc893f76afaa8a4d9b0ac7d6cf3946315`；根和 OMO 工作树均干净。本地无网络对齐16个子仓pin，root-only模式没有建立完整PASW，也不是独立Clone A/B。

fresh-main再次核对：三个parser入口与旧main无内容差异，缺口仍在；原生broker目标路径与旧pin无差异且包含#209。最新555个BET中7个非done，未找到可复用的parser绑定。没有运行会自愈写状态的bootstrap/status/compliance；[具体候选Spec](V34_PARSER_SPEC_DRAFT.md)保持draft。

后续静态审计补充：[原生准入接线缺口](V34_NATIVE_ADMISSION_GAPS.md)说明编号/真实接受记录/入册的前半段工具缺口；[恢复与撤回接线](V34_RECOVERY_ADAPTER_GAPS.md)列出已有SQLite/MOS/GBrain能力与包内guard的适配缺口。不能只填写decision URI，或把包内dict恢复演示升级为原生恢复验收。

## 后续波次与停止条件

| 波次 | 交付 | 停止线 |
|---|---|---|
| 28TB 到货前 | [P0与恢复准备单](V34_GOAL03_DISK_READINESS.md)、目标身份与容量预算 | 未见实盘，不选 diskX、不格式化、不迁唯一原件 |
| GOAL-03 | SMART/温度→加密→小样本恢复→Tombstone→分批同步 | 身份不明、不可读、温度≥50°C、恢复失败或密钥无离线保管 |
| GOAL-05 | 用户当周真实公开研究题；首条非自建 Golden Slice | 无题目/来源授权或引用核验失败，不拿系统文档冒充业务成果 |
| GOAL-06 | 自有非OMO真实 Issue；隔离 Clone 修复与盲审 | 沙盒隔离未通过、owner/verifier共享可写面、不自动合并 |
| GOAL-07 | 接续、成本、通知预算与14/28日价值观察 | 无真实净收益，不继续扩建常驻循环；观察窗从首个真实 run 开始 |

首轮冻结时没有 commit/push/merge；后续仅按用户明确授权发布并合并了本页追加节所列三份准入材料。防火墙试点及health调度操作以第三轮增量为准；没有修改Claims Authority或挂载。所有“已完成”只在各自实际回执scope内成立；当前整体仍在实施与准入阶段。
