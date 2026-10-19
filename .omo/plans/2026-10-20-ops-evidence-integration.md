# 被动摘要安装与云控制面证据接入

> 使用 subagent-driven-development，在独立worktree实施、fresh独立审查、有Important则fresh fixer修复。归属I3持续观测机制，不新增正式任务或运行调度。

**目标**：让已有C1非活跃安装及GCP有限查询证据在日常摘要中可见，同时保留其事件范围、原始时钟和当前状态未知边界。

**架构**：扩展既有 `scripts/ops_digest.py`，仅消费本地净化JSON；新增 `native_launch_stage` 和 `cloud_control` 两个历史证据区块。CLI与现有摘要schema兼容增量，不新建daemon、数据库、回执生成器或第二采集器。

## 全局约束

- 基线99b8e476640d2bc9fee3b9dca65e8ea934a80d1b；实现仅改scripts/ops_digest.py、docs/OPS_REPORTING.md。本计划由root准备；其他导航由root集成后更新。
- 不改现有fleet/posture/native_cache/连接证据的选择规则和时钟，不改61候选、验收注册表、旧N1–N4/C1/C2源码或现场配置。
- 不SSH、联网、采集、读凭据/原控制台/SDK输出、发送通知、安装依赖或编译。只读两目录已净化durable JSON；不跟随回执引用的任何路径。
- 默认help零输入读取/零写；--refresh才追加0700目录、0600报告，原件保持原字节。测试在ignored私有目录，不增加tracked tests。
- 非活跃安装不证明当前运行/周期切换；控制面零匹配不证明不存在、停机、删除、欠费或身份。不得提升健康、费用、控制许可、完整恢复或正式任务状态。

## 数据和新增内部接口

新增 `project_native_launch(obj, now)`、`project_cloud_control(obj, now)`，验证类型/枚举/时间并重建固定白名单投影；不把raw对象或任意字符串转交renderer。

新增 `historical_events(root, kind, now)`，kind仅允许native_launch_stage/cloud_control，分别固定扫描 `reports/local/native-fleet-launch/*.json`、`reports/local/cloud-control/*.json`，返回selected投影、metadata、ingestion。复用现有checked_path/read_json及严格JSON解析，不减弱现有安全检查。

build附加两个同名区块：evidence为安全投影或null、input为独立metadata、ingestion为候选统计、current_state恒UNKNOWN。两个metadata也追加inputs列表。render增两节中文历史表；旧report未有新区块时显示MISSING，不能KeyError。现有字段和scope不变；不调用或扩展connection_evidence。

### C1投影

- schema精确work-agent.native-fleet-launch-stage/v1；asset=mbp、status=INSTALLED_INACTIVE_ACCEPTED、activation_enabled/migration_ready均严格false。派生scope为inactive-installation-and-launch-gate-evidence-only，非上游scope字段。
- source_head严格40位小写hex；release_id、new_pins六个已命名SHA及独立receipt SHA严格64位。保留这些固定字段作为事件身份，不能将散列当本轮远程复核。
- plans必须3个不重复模式plan-watch/plan-metrics/plan-cmd；exit严格int0，accepted严格true，plan_mode精确PLAN_NO_CONNECTIONS_NO_WRITES；total/action/skip严格int0..1000且total=action+skip。
- cache必须3个不重复cache模式，exit严格int2、accepted严格true；reasons为UNKNOWN/MISSING/NO_OBSERVATION有限唯一列表。accepted只表示符合预期的UNKNOWN结果，不能显示缓存健康。
- collect_gate_rejections必须2个不重复collect模式，exit2/accepted=true/INACTIVE；wrapper_negative必须3个不重复case invalid-mode/extra-argument/no-argument，exit2/accepted=true/ARGUMENTS。collect拒绝不算执行collect。
- baseline_unchanged仅九个已知bool，须与ACCEPTED历史合同一致；independent_readback status精确INDEPENDENT_READBACK_PASSED、双false、os_process_tracking=false，固定计数严格整数、验证flags严格bool且一致。37个安装文件与38个独立artifact分别记录，不能合并阶段。
- prior_preflights至多2条，允许FAILED与RUNTIME_INVALID/FILE_PERMISSIONS、installed=false；limitations仅NO_OS_PROCESS_TRACKING/CACHE_UNKNOWN_MISSING_SIDECARS/CELLAR_STDLIB_DYLIB_EXTERNAL/NO_CRON_OR_LIVE_SWITCH，不接受自由错误原文。
- observed_at、independent_readback.observed_at、recorded_at都必须带时区完整时间，满足事件<=读回<=记录<=now；分别保留并以事件时间排序。禁止以记录时间或mtime刷新安装时间。
- 排除uid/model、所有路径、stdout/stderr及其hash/bytes、Cellar权限路径和自由文本；不跟随installation/runtime/release引用。额外字段不输出。

### GCP投影

- schema精确work-agent.cloud-control-observation/v1、asset_id=gcp；scope精确single currently configured GCP project, exact registered gcp target IPv4 filter, limit 20，输出固定scope_code=SINGLE_CONFIGURED_PROJECT_EXACT_TARGET_FILTER_LIMIT20。
- source_head严格40位hex；observed_at完整带时区且<=now。无recorded_at不补默认值。
- match_count严格int0..20，instance_query_exit严格int0，cloud_state_modified严格false；specification_query/billing_query=NOT_RUN、identity/billing/backup=UNKNOWN、prior_ssh_evidence=not refreshed or superseded。
- count0派生NO_MATCH_IN_QUERIED_SCOPE；正数只派生MATCHES_IN_QUERIED_SCOPE。两者当前实例、电源、身份、费用和备份仍UNKNOWN；保留既有GCP SSH TIMEOUT及其时间。
- 不输出/读取remote_private_receipt，不输出账户、项目、真实IP、实例ID、原命令/SDK/路径。false只表示回执声明，不能扩为SDK未刷新token。

## 选择、时效和拒绝规则

- 每固定目录最多1000个JSON，每文件2MiB；拒绝父/文件symlink、非普通文件/FIFO、读取中变化、坏JSON、重复键、NaN/Infinity、非法类型/枚举/计数/时间/未来时间。禁止异常原文、文件名、未知字段名进入报告。
- 每kind/资产/固定scope独立，以规范UTC observed_at选最新。不用目录枚举、文件名或recorded_at决定事件新旧。
- 同时刻相同白名单投影折叠；同时间投影冲突则整个时间组拒绝，退到较早有效事件并degraded。数组/字典顺序不能制造冲突，规范化模式与set语义列表后比较。
- accepted_count统计属于无冲突有效组的原文件数（含重复文件），duplicate_count统计这些组折叠数；rejected_count含坏文件和冲突组全部原文件，conflicting_event_count统计冲突时间组。扫描/目录错误另有degraded，不伪装成功扫描。
- 无候选MISSING；任一拒绝/目录错误整体INVALID，已选旧证据仅作为历史保留；正常有事件HISTORICAL_EVIDENCE。metadata保留actual_time/age_seconds、ttl_seconds=null、selected_snapshot_state；current_state始终UNKNOWN，不调用freshness(None TTL)取得CURRENT。
- 输出source固定为对应目录/[latest-valid-json]，不泄漏任意文件名。新区块的degraded不污染既有连接scope；不能将历史事件放进latest_connection_evidence、safe_collector或native_cache。
- 未知字段值忽略，已纳入白名单字段非法则拒绝。计数严格int拒bool/float，bool严格类型。投影和Markdown由固定枚举/计数/摘要/规范时间重建，不拼接输入生成命令或建议。

## Task 1：实现与离线验收

- [ ] 私有fixture先复现两个新输入未消费；在既有build/render/main链实现两个投影与有界候选选择，无独立引擎或孤立函数。
- [ ] 缺目录、默认help零读写、refresh追加与0700/0600，旧report render兼容；现有7来源/61候选/23资产与连接投影语义不回归。
- [ ] 真实形状的合成C1：三plan、三cache UNKNOWN、双collect拒绝、wrapper负例、早期失败和限制分别可见；绝不成为active/健康/周期完成。
- [ ] 合成GCP有限scope零匹配与正数匹配，身份/电源/费用/备份UNKNOWN；原TIMEOUT时间/状态/来源不变。新区块较新时钟不能更新旧fleet/cache时钟。
- [ ] 乱序、重复、同时间冲突、较新坏+较早好、日期无时区/未来/倒置三时钟；选择确定、降级可见。目录普通文件/父和文件symlink/FIFO/读取变化/2MiB/1001文件；均拒绝且不打印原文。
- [ ] 在额外值与已知字段放秘密标记、URL/IP/路径、换行、Markdown/HTML/shell字符串；JSON/Markdown无这些原文，不执行输入，不输出任意建议。重复mode、bool/float计数、总数不符、双false矛盾都拒绝。
- [ ] 实际Python3.9与当前解释器的相关合成用例、AST3.9、Ruff、project_check、diff检查；只跑本改动和必要集成，不重跑N1–C2旧矩阵，不加tracked tests。
- [ ] fresh独立Spec/Quality审查；Important由fresh fixer同批修复并定点复审。root批准后集成到主树，用已有两份净化回执做一次实际被动refresh及独立JSON/Markdown核对。

## Task 2：分发与后续

- [ ] root核原回执/旧观测字节与时间保持、输出权限、source_head/script_sha及新两节覆盖；记录源代码SHA和实际摘要，不宣称重新安装/查询。
- [ ] 常规提交/push现有Draft PR、精确CI和Studio源码同步/读回；不改现场collector/cron/服务。
- [ ] 更新OPS_REPORTING与ITERATION_PLAN的已消费范围，C2离线stage/distribution仍独立存储。C2固定启动Task2由其原计划继续，不因本摘要接入而批准激活。
