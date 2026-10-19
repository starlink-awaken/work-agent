---
type: ephemeral
owner: work-agent
status: proposed
last-reviewed: 2026-10-19
---

# OMO正式运行权威与派工交接

日期：2026-10-19。范围：mini/MBP已知OMO启动元数据、相关源码、指定文件元数据及投影；主树只读。未执行OMO/claims/worker CLI，未打开数据库或日志、读取环境/凭据值、发消息、改变daemon、运行测试/模型负载。本文的下一步均为待实施计划。

## 1. 结论

**目前可以继续准备正式Task材料，但还不能把61条候选导入或派发。** 已确认mini存在读写打开正式event ledger的resident orchestrator；两机都存在claims authority store，且使用相同HEAD但含未提交变更的OMO源码。当前缺失跨机owner/主写域、实际state覆盖及claims生效模式的权威确认。`status`字样不保证只读，不能为查状态额外构造Broker或TaskQueue。

根目录协议、ingress YAML、EventLedger及claims authority是不同写面，不应以一个“单Writer”标签混同。work-agent保留来源映射/候选清单，正式Task状态只由既有原生流程推进，不新建writer/队列/dispatcher。

## 2. 本轮已证与UNKNOWN

| 对象 | 本轮证据 | 能支持的结论与限制 |
| --- | --- | --- |
| 两机OMO源码 | 两机`projects/omo` HEAD均`4810186e87b9234d4af721ea7679d7ff3ac0803c`，tracked dirty各19项 | HEAD不能表示实际完整运行代码；dirty包含resident/cli、dispatch、task_queue、worker、lifeos_sync等模块及4项状态文件/3项测试，不读其状态内容、不重置 |
| mini event ledger | 指定路径`~/Workspace/runtime/omo/event-ledger.sqlite3`；lsof：PID1435，FD3，access=u | 当时被读写方式打开；不是仅有历史mtime。不能仅据FD断言该进程当前每刻都在写或是唯一writer |
| mini打开者 | launchctl行`1435 0 com.l4.resident.orchestrator`；plist指`Workspace/bin/ssot/resident-orchestrator-daemon.py`；进程Python3.15，cwd=/ | 可定位服务及代码入口；源码`_connect_with_retry()`调用LedgerBroker.connect解释读写打开来源。未打印完整参数/env |
| MBP ledger及resident queue | 两文件存在；本次瞬间无打开FD | 不能推断无人写，可能短连接。mini同名resident queue路径不存在，不扩张为全机不存在 |
| 两机claims store | `~/agents/_shared/runtime/omo-claims-authority-r0/store.sqlite3`存在，本次无打开FD | 与event ledger不是同库；不能从存在推断已shadow-active/已升级/已获得指令权 |
| MBP resident启动来源 | plist `com.omostation.resident-agent`指Workspace内venv及`-m omo.resident.service_runner`，cwd Workspace | 与既有运行权威评审一致，仍直接依赖开发来源；plist环境仅看键名，不读值 |
| agent-tick | 两机plist指Workspace/bin/ssot/agent-tick-daemon.py | 与已有运行评审一致；本轮不tick、不调run_once |
| mini brief | 现有JSON schema=`panorama-agent-brief/v1`，generated_at=2026-09-21T12:26:20Z | 已过期，不能用内含v1/unactivated声明证明10-19状态 |
| MBP brief | 同路径schema相同，generated_at=2026-10-19T14:51:07Z | 比mini新；仍是派生聚合，不是跨机writer授权或当前claims store验收 |
| MBP旧43910口 | listener PID29792，launchctl为`com.omostation.sunset-redirector`，非旧panorama-dashboard | `/agent-brief.json`不能直接按旧说明当brief；源码对所有*.json返回扁平telemetry |
| install根 | `docs/RUNTIME_AUTHORITY_REVIEW.md`已有MBP独立安装根、mini未有的证据 | 本轮未重新验证安装HEAD；该旧记录未证明resident已改从固定安装运行 |

仍为UNKNOWN：主运行权威究竟定位mini还是MBP；各机器是否独立业务域或副本；进程继承state_root/ledger覆盖值；claims实际生效模式与跨克隆锁规则；历史dirty变更的owner与批准版本；正式registry与候选任务是否有语义重复；发布安装的模块实际来源与安装pin。

## 3. 权威解析与写面

| 面 | 代码/治理证据 | 实施含义 |
| --- | --- | --- |
| Workspace code root | `bin/lib/repo_root.py::code_root()`由当前checkout定位 | 治理真源跟随检出；不能把另一个checkout当当前证据 |
| canonical root | 同文件`canonical_root()`优先OMOSTATION_ROOT，后备HOME/Workspace并验证marker | 是规范检出，不等同state/install |
| state root | 同文件及`omo/omo_paths.py::state_root()`：OMOSTATION_STATE_ROOT优先，默认code root | 当前未读取值，不能按默认假定实际进程落点 |
| event ledger | `event_ledger_path()`：OMO_EVENT_LEDGER_DB > state_root/runtime/omo/event-ledger.sqlite3 | root覆盖与单主策略须独立核实；install定位本身不移动状态 |
| install root | `repo_root.py::install_root()`：显式安装根或HOME/.local/opt/omostation，有marker才成立 | 独立clone存在不证明launch已切过去；非第三个可写状态根 |
| OMO ingress | `omo_ingress_task_lifecycle::create_planned_task()`在fcntl锁下写planned Task、ingress artifact、registry、audit/trail/mutation | 真正原生登记入口；不是纯schema解析，也不是event ledger.append的同义词 |
| ingress落点细节 | `omo_paths::find_omo_dir()`优先包内OMO_ROOT；`omo_ingress_paths::_delivery_root/_mutation_log_path`从传入omo_dir.parent拼runtime | **代码审阅发现这些入口未直接跟随state_root()。** 不可假设设置一个state env就隔离全部Task写入；正式改道前需分面做正向落点验收。本轮不执行证实运行结果 |
| EventLedger | `event_ledger/broker.py::LedgerBroker.connect()`建目录、打开普通sqlite、选择journal、apply_schema | RLock按DB路径共享于进程内，不证明跨进程/跨机排他writer；应保留现有broker，不新增管理脚本直连 |
| claims authority | `workflow/claims_authority.py::resolve_authority_paths()`由OS UID账户家目录取HOME/agents/_shared/runtime/omo-claims-authority-r0 | 不随调用者worktree/state env随意变化；store/high-water/witness共同构成该权威，不等同Task queue |
| workflow共享锁 | Workspace/AGENTS中delivery_anchor契约指canonical共享面；`lifecycle::claim_run()`校验WorkPacket、affected receipt、active run、路径冲突 | 隔离worktree仍共享协调锁，不得通过prune/force绕过别人活锁 |

## 4. 可用只读入口与命令副作用

### 已确认的读取路径

- **首选直接读取现有文件**：`runtime/dashboard/agent-brief.json`及`data.json`。本轮只解析已有brief，未运行collector。使用generated_at，按字段来源追溯，不因available=true当全系统健康。
- **原生Task列表函数**：`omo_task.py::cmd_task_list()`只exists/glob/read_text planned/active/done YAML，最多展示每组20项。可用于后续受控读取，但它不是任务详情、也不提供完整61项去重证明；本轮未执行CLI以避开未全面审定的导入链。
- **受控进程状态函数**：`omo_ingress_task_execution::get_controlled_process_status()`只读指定Task元数据并kill(pid,0)判活，不代表Task成功，也不触发任务。本轮未调用。
- **MBP既有HTTP**：`sunset_redirector.py::do_GET()`的`GET http://127.0.0.1:43910/health`仅读data.json、算freshness、写HTTP响应，不开Broker，不需token；`/api/*`同样回现有telemetry。已向root说明由root决定调用，本轮未HTTP访问。`*.json`返回的是telemetry而非对应同名文件；根页面302，不跟随跳转扩大范围。

### 不能按只读调用的入口

| 命令/入口 | 已见副作用或未闭合路径 |
| --- | --- |
| `agent-workflow.py claims-authority status` | authority_status→_connect_existing普通RW sqlite，可能reconcile_activation_witness；不能在“不开DB”限制下使用 |
| `omo ledger status/read/verify` | EventLedgerSurface lazy broker→LedgerBroker.connect，可初始化schema/journal；操作名只读不代表连接无写 |
| `resident task-queue status/list/stats`一类 | TaskQueue.__init__ mkdir并_init_schema，default_db_path为resident-task-queue.sqlite3；不借查询创建/升级第二库 |
| `panorama-collect.py`、`panorama-serve.py --once` | 运行采集并写投影；旧serve默认首次ensure_fresh及后台refresh，不可为读brief启动它 |
| `agent-tick-daemon.py --once` | run_once调run_agent_tick并写heartbeat/coordination，不是探活 |
| workflow bootstrap/start/claim/heartbeat/closeout | 不笼统认作只读；start建run/身份/mesh投影，claim续心跳/写锁/权威receipt，closeout可运行检查并写回执 |
| `omo task create/done/*evidence*`、worker promote/apply | 写Task/registry/审计或状态迁移；禁止在本轮试跑、dry-run猜测或批量导入 |
| claims observe/activate/graduation、queue submit/resident execute | 改权威/队列或实际派工，必须明确operation-specific前提，普通运维授权不能替代 |

## 5. 61候选到正式原生Task的映射

本轮静态候选数61：CORE_WP31、HW_FLEET8、SCENE_WP14、HARNESS_FIX8；数据来自work-agent `.omo/task-pool.json`。它们不是正式Task，也不导入旧包演示PASS。先只推进WP-001/002/003的权威补齐，其他候选保持计划。

建议新增**候选映射文档/JSON草案**（留work-agent），经owner审定后让已有原生ingress逐项登记；不另实现持久队列。字段如下：

| 候选字段 | 正式契约/映射规则 |
| --- | --- |
| id | `candidate_id`保留WP/HW/SCENE原号；正式TASK-ID由既有原生入口给出，登记后填回runtime_task_ref，不预造完成状态 |
| 来源/版本 | source_package_sha、source_path、source_ref；稳定source_ref可采用`work-agent:<批准源SHA>:candidate:<ID>`，同一来源不得被重建成第二Task |
| title、wave/milestone | title/description、metadata与父BET/WorkPacket来源；不是把61项都变61个新BET |
| depends_on | 登记前先解析为正式Task引用；找不到的保持阻塞，禁止把原候选ID冒充TASK-ID |
| owner_role/verifier_role | 执行/审阅要求；planned阶段assigned_to、dispatch_id、run_ref、review_ref必须空，不预填“已领用” |
| op_level/target_node | 核准risk_level、allowed_operation_level、目标资产/网络授权域；家庭/单位不能共用授权；L2/L3需要实际批准记录 |
| tests | 作为验收要求的引用，补source_docs、deliverables、evidence_required、test_plan；不把历史样例结果当证据 |
| status | 正式planned只用candidate/pending，工作包“planned”不直接等价运行态；登记不等于active或succeeded |
| evidence_ref | 实际来源链或交付回执，明确历史/当前；完成需正式review与终态路径 |

`omo_task.py::cmd_task_create()`已提供source-doc/test-plan/deliverable/evidence-required/risk/operation/context-uri/source-ref参数，内部生成随机TASK-ID并调用create_planned_task。**不能盲目重试create**：每次随机ID不同，已有stable source_ref会被registry拒绝映射到第二ID。必须由既有registry正式查询/受控读取先找回原映射；不要绕过冲突换source_ref。

`create_planned_task`在同ID同payload时可幂等，但CLI随机ID不自动提供此语义。批量映射若需要增强，应在OMO隔离worktree按其workflow/claim开发，先提出差异，不在work-agent写直连库/直写YAML导入器。

## 6. 正式登记/执行的严格步骤

| 阶段 | 前置/触发 | 取消/回退 | 验收 |
| --- | --- | --- | --- |
| A 权威补齐 | owner明确mini/MBP每个写面职责、claims生效模式、主机/状态域、批准源版本；授权读取必要的非秘密诊断 | 无法确定就保持候选，不启动第二broker或刷新投影掩盖unknown | 一份逐域authority manifest：source/code/install/state/owner/writer/投影及证据时间 |
| B 映射草案 | 61项语义去重，与已有BET/Task/WorkPacket对照；先WP-001/002/003，稳定source_ref | 草案可撤回，正式库零写 | 每条已有Task/新Task/待澄清的理由；依赖引用无悬空；不设置伪批准 |
| C 原生登记 | 明确唯一执行主机与已有入口；先读该仓治理→bootstrap→start --profile/--bet→affected-graph receipt→claim，均须理解写面后在对应窗口执行 | 不删库/回放演示账本；失败保留TaskID与receipt，查证后再试 | create有真实TaskID、ingress artifact与registry mapping，同source不重复 |
| D 原生提升 | owner批准任务契约与风险，正式worker/promote流程评估；L2/L3有task-specific approval；严格依赖通过 | 拒绝/过期保持待办；不能自填approved=true | active字段assigned_to/dispatch_id/run_ref等符合schema，来源可追溯 |
| E 原生执行 | run绑定BET/WorkPacket、claim scope，模型仅AetherForge；执行器/网络/预算/TTL已验 | 超时/副作用未知不重放；用已有停止/取消接口；不通过终止daemon代替取消 | 一次真实成功、拒绝越权、取消、超时/未知；明确产物与终态 |
| F 审阅收尾 | 独立审阅、evidence路径与完成条件齐；closeout可能运行检查，维护窗口明确 | blocked/failed如实记录；锁只释放自己的，不prune活锁 | 正式done/review与回执链一致，work-agent只引用结果，不写正式ledger |

`lifecycle::claim_run()`当前明确要求affected-hash/affected-receipt；缺少就拒绝。它先heartbeat，再按run锁/authority mutation锁处理，不应把“试一次claim看报错”当读操作。WorkPacket内容先定稿再start/claim，之后改变scope/verify会产生source drift。不要用force或prune绕过其他run。

取消要分对象：workflow close是关闭run/锁；resident queue cancel改变排队任务；controlled-process stop可能向进程发信号；三者不能互相替代。正式选择前核对目标Task/Run/PID身份与当前租约，避免取消错机器/错任务。done回退也不是恢复旧DB覆盖当前事实，应走原生纠正/补偿记录。

## 7. dirty源码运行的固定安装落位计划（未实施）

1. 确定owner认可的目标ref。先逐项归属19个dirty变更，确认哪些为运行修复、哪些为派生状态；不得reset/clean或把当前HEAD当已含dirty修复。未提交代码需要原owner按治理交付批准ref，不能悄悄丢弃。
2. 在对应Workspace受管worktree/claim提出安装计划：固定root/submodule SHA、依赖锁、Python/SQLite gate、非editable环境、模块来源manifest；状态目录和秘密不打包。已有MBP安装clone先对账，mini是否新增另批。
3. 安装代码先落位但不启动；与现有code路径、import闭包、权限和当前state路径对照。`install_root()`只定位，不代表切换完成；尤其验证Task ingress、ledger、resident queue、delivery_anchor、投影各自正向落点。
4. 为单一权威维护窗口制定：暂停新领取→等待/核查进行中与结果未知任务→原生一致性备份和还原验证→确保旧writer停止/隔离→逐个修改批准的launch来源→启动唯一替代→真实读写/去重/取消/权限拒绝验收。不能同时启动新旧服务指向同一状态。
5. 回滚需保留旧代码pin/plist、schema兼容说明、一致性备份与未完成任务清单；先停新writer，确认无双写再恢复旧代码；若已写新schema或有新业务事实，不能裸拷旧DB覆盖，须按原生恢复/对账方案。
6. 另行批准后才切resident与agent-tick，最后验证进程可执行/cwd/实际import与配置摘要、实际state FD、单writer与业务回执。仅新目录存在、launchctl有PID或HTTP200均不合格。

## 8. 下一批可落地工作包

- **WP-002补证**：将本轮PID1435/FD3读写事实、源码dirty范围、原生根解析及ingress路径差异纳入主运行权威评审；仍不读env值或数据库。
- **WP-003补证**：owner提供当前生效claims状态的已批准诊断/权威receipt，定义两机写入域；不是为查它运行有副作用status。明确claims store与event ledger/Task ingress三面边界。
- **WP-001/003材料**：产出61项正式映射草案与首批3项具体Task输入；所有runtime_task_ref先空，待原生登记真实返回再填。
- **固定安装提案**：以本节形成具体文件差异/备份/回退/窗口清单，不自动改daemon。若修复ingress state_root分叉，必须在OMO原仓独立工作树中完成源码与治理登记及验证，不由work-agent代建第二入口。

本文仅新增于隔离work-agent worktree。未编辑Workspace或work-agent主树；未claim任务、未导入61项、未commit/push。检查仅静态源码/元数据/JSON既有投影，未跑测试、lint、构建或业务读写验证。
