# 被动运维汇总

`scripts/ops_digest.py`落实[持续落地计划](ITERATION_PLAN.md)第4节：只汇总已经落盘的本地JSON，不SSH、不API、不启动采集器、不修复、不发送通知，不导入或执行输入脚本/pickle。只运行固定的本地`git rev-parse HEAD`记录源仓HEAD；无网络或hooks执行。

```sh
python3 scripts/ops_digest.py
python3 scripts/ops_digest.py --repo-root /实际/work-agent --refresh
```

默认无参数（或仅指定repo-root）显示帮助并返回0，不读取输入、不创建目录。`--refresh`才生成新摘要。跨worktree运行时显式指定主树`--repo-root`，默认值为脚本所在仓库。源仓HEAD与当前汇总脚本SHA-256分别记录，不把dirty检出伪称固定release。

## 证据去向导航

此表说明登记与语义汇总的边界，不写回任务状态。具体阶段与结果以链接文档为准；catalog检查通过不等于所有私有证据已被摘要消费或业务验收通过。

| 证据家族 | 当前承接方式与scope | 权威说明及下一步 |
|---|---|---|
| 七项公开资料来源 | source-catalog登记身份/摘要/审阅范围；digest只统计已声明范围 | [资料入口](../reports/README.md)、[验收来源](ACCEPTANCE_REGISTRY.md)；真实执行结果仍须单独绑定 |
| 手动fleet盘点、MBP既有缓存 | digest固定schema及TTL；采集、缓存可用与业务健康分开 | [舰队运维](FLEET_OPERATIONS.md)；不为更新报告自行重采集 |
| Studio服务与配置恢复 | digest只消费固定health/backup输入；服务可达、配置恢复、整机恢复分开 | [工作站配置](STUDIO_WORKSTATION.md)；全机与冷启动验收仍需对应证据 |
| C1非活跃安装 | digest独立历史区块，current_state保持UNKNOWN | [版本计划](NATIVE_FLEET_RELEASE_PLAN.md)；不据历史验收声明当前周期已切换 |
| GCP有限控制面查询 | digest独立历史区块，只保留单项目精确目标查询范围 | [云维护](CLOUD_OPERATIONS.md)；身份、费用、备份及原SSH证据另行核对 |
| C2 Task1候选分发、Task2A与方案C源码 | catalog元数据与阶段文档；既有digest不消费这些分发schema，含c2-path-source/v1 | [当前Task2计划](../.omo/plans/2026-10-20-native-fleet-c2-launch.md)、[方案C](../.omo/plans/2026-10-20-native-fleet-c2-path-contract.md)承接；源码与现场安装分别验收 |
| C2 Task2B首写拒绝 | 由当前Task2计划承接净化结果与观察时间；既有digest不消费 | [现场准入](NATIVE_FLEET_RELEASE_PLAN.md#task2b现场准入状态2026-10-20)；并发流程复核后才决定新批次 |
| mini Docker迁盘恢复 | 恢复文档承接私有原盘/daemon/清单证据；不是Studio服务行或digest的新结论 | [恢复记录](MINI_DOCKER_RECOVERY.md)；冷启动自动挂载仍未验收 |
| 真实业务价值 | 验收来源与准入合同；实际slice/价值事件未开始，不能由运行文档数量代替 | [准入条件](SLICE_ADMISSION.md)、[持续计划](ITERATION_PLAN.md)；业务方向未答仍pending |
| 其他或未分类私有记录 | local仅登记元数据；语义scope与consumer未核清时保留UNKNOWN/PENDING | 依[资料入口](../reports/README.md)交给对应阶段审议，不自动扩充parser或生成第二完成账本 |

新增证据家族须明确其固定consumer、阶段文档承接位置或尚未审议的理由。显式更新catalog只刷新元数据快照，不重置事件时间，也不证明语义审阅完成。

## 输入合同

只读下表固定位置。每文件上限2MiB，最多1000条一般记录；native/Studio最多100条。拒绝非普通文件、符号链接及其父路径、重复JSON键、NaN/Infinity、读取中变更、错误对象/数组形状、非白名单schema/资产/状态。额外字段忽略且不进入输出；不展开原始JSON、facts、命令、env、URL、凭据、错误原文、资产地址或个人文件路径。未知字段值不会自动变成可执行建议。

| 位置 | 最小schema/形状 | 时间与TTL |
|---|---|---|
| `reports/source-catalog.json` | schema=`reports-source-catalog/v1`，sources数组，relative_path字符串、review_status为REVIEWED/UNREVIEWED | observed_at；资料无运行TTL |
| `.omo/task-pool.json` | schema_version=`work-agent.plan/v1`，tasks数组，ID格式及planned/hold/in_progress/verified状态白名单；verified必须有runtime_task_ref和evidence_ref，但仍不是业务成功 | imported_at；仅资料/候选 |
| `.omo/acceptance-registry.json` | schema_version或schema=`work-agent.acceptance-registry/v1`，entries对象数组 | generated_at；缺失为UNKNOWN；有文件仅统计UNRESOLVED/NOT_RUN，不构成授权 |
| `config/assets.json` | schema_version=`work-agent.assets/v1`，assets数组，唯一且规范的asset_id（声明范围，不授予采集权限） | updated_at；登记信息非实时运行事实 |
| `reports/local/fleet/*.json` | schema_version=`work-agent.fleet-observations/v1`，observations数组，唯一白名单asset_id；collector状态完整支持OK/SKIPPED/TIMEOUT/UNKNOWN/HOSTKEY/UNAUTHORIZED；按generated_at选最新有效文件 | generated_at与每条observed_at，24h |
| `reports/local/ops-inputs/native-fleet.json` | scope=`passive-cache-only`，observed_at、source_sha、fleet_sha256，两个cache对象，assets数组 | 观测2h；两个cache各2h |
| `reports/local/ops-inputs/studio-health.json` | schema=`work-agent.ops-studio-health/v1`，observed_at、services对象数组 | 45min |
| `reports/local/ops-inputs/second-host-backup.json` | schema=`work-agent.ops-second-host-backup/v1`，scope=`configuration`，observed_at、status | 48h |

时间必须为带时区ISO8601完整时间。状态为CURRENT、STALE、FUTURE、MISSING、INVALID；缺少完整时间为UNKNOWN。日期`2026-10-19`不被假定为午夜事件；不以输入文件mtime猜采集/备份时间。native两缓存的mtime是上游明确提供的缓存生成元数据，仅用于缓存时效，不冒充设备事件时间；上游age_seconds不作为真实时钟，摘要按当前UTC重算。任意未来时间标FUTURE，不采信可用状态。

fleet目录最多1000个JSON；坏/无时间文件不覆盖较早有效快照；统计accepted_count/rejected_count并显式degraded。任何拒绝候选存在时整体状态INVALID，旧有效快照保留为历史但reachability不判当前可达；若无有效快照则MISSING/INVALID。输出来源仅保留标准时间戳UUID文件名，任意其它名称用固定标识代替，不因文件名泄露秘密。`source_head`记录指定源仓，`script_sha256`记录实际执行脚本；二者可以属于不同worktree。

### native-fleet白名单

```json
{
  "scope": "passive-cache-only",
  "observed_at": "2026-10-19T15:00:00+00:00",
  "source_sha": "40或64位小写十六进制",
  "fleet_sha256": "64位小写十六进制",
  "fleet_states_file": {"exists": true, "mtime": "2026-10-19T15:00:00+00:00", "age_seconds": 0},
  "fleet_metrics_file": {"exists": true, "mtime": "2026-10-19T15:00:00+00:00", "age_seconds": 0},
  "assets": [{"asset_id": "aly", "alias": "aly", "maintenance": true, "optional": false,
    "cached_status": "down", "effective_status": "MAINTENANCE",
    "metrics": {"status": "ok", "load_per_cpu_percent": 250, "memory_percent": 20, "root_disk_percent": 30}}]
}
```

实际合同与既有只读cache投影片段一致；不运行该片段。asset_id/alias仅接受已登记23资产及旧`mac-mini`命名。effective_status由摘要按当前缓存和maintenance/optional重新计算，不相信上游自报值。维护策略优先，缓存过期仍显示MAINTENANCE，并独立列snapshot/cache时效；可选节点当前缓存非up（含unknown）显示OPTIONAL_OFFLINE；非当前快照/缓存为UNKNOWN_NONCURRENT。原生down只表示缓存语义，不转成确定故障或自动修复。

指标只接受有限非负数（整数上限10^12防止畸形大数），memory/root_disk最大100；load_per_cpu_percent没有100上限，因为它是单位CPU负载，**不是真实CPU利用率**。过期/缺失metrics或metrics.status不是ok时不展示指标。额外metric字段不输出。

### Studio与配置副本wrapper

```json
{"schema":"work-agent.ops-studio-health/v1","observed_at":"2026-10-19T15:00:00+00:00",
 "services":[{"name":"omlx","status":"REACHABLE"}]}
```

服务名白名单：omlx、proxy、health、snapshot、docker、colima、lmstudio。OK/REACHABLE/RUNNING/REACHABLE_NOT_FUNCTIONALLY_VERIFIED仅映射为**REACHABLE_NOT_FUNCTIONALLY_VERIFIED**，不证明模型推理、容器或业务功能。其它、过期或缺时间均UNKNOWN。

```json
{"schema":"work-agent.ops-second-host-backup/v1","scope":"configuration",
 "observed_at":"2026-10-19T15:00:00+00:00","status":"CONFIGURATION_RESTORE_VERIFIED",
 "source_host":"studio","target_host":"mini"}
```

备份status白名单：VERIFIED、PASS、CONFIGURATION_RESTORE_VERIFIED；只有事件时间有效且未过48h才采信，范围始终configuration。host/source_host/target_host限已登记ID。不接受whole-machine等扩大scope；全机恢复保持UNKNOWN。wrapper由root从实际已有回执提取事件时间和白名单状态，不能复制文件mtime作为恢复成功时间。

## 登记与观测覆盖摘要

`collector_coverage` 是现有被动摘要的附加字段：从已通过读取约束的 `config/assets.json` 和当前选中的 fleet 快照对账登记数、快照记录数、交集及两个差集；登记对象不等于必须探测的目标。仅当快照整体 CURRENT、单个 SSH 观测当前且状态 OK、较新连接证据未推翻该观测时统计当前有效观测数。缺失、过期、无效快照和无有效登记基线的对应统计为 UNKNOWN（JSON null）；不以空数组或缺文件冒充当前零数。计划文件未取得时 planned/candidate_status_counts 为 null。资产声明 ID 只检查唯一性和规范格式，不受旧采集白名单裁剪；新增登记不授予观察权限，fleet、native、cloud 仍保留原有各自固定白名单；声明只有日期时保留数量但时效 UNKNOWN。保持原有来源权限与业务健康 UNKNOWN，不增加任何采集、SSH、通知或派发动作。

## 输出、安全和含义

输出固定在指定仓库`reports/local/ops-digests/<UTC时间戳>-<UUID>.json`及同名`.md`，属于已有ignored本地报告树。无覆盖模式、latest软链接、历史清理或通知。目录0700、文件0600，以O_EXCL/O_NOFOLLOW排他创建；输出及父路径拒symlink，输出目录不是0700或父目录被其它用户写入则返回2，不自动收紧已有目录权限。输入缺失/坏数据单列UNKNOWN/INVALID，不使整份报告伪通过。

JSON和Markdown都只展示白名单派生字段。7来源是资料数量，61 planned是候选数量，23资产是登记数量，均不能证明业务价值；资产backup/billing/control仍UNKNOWN。安全collector分别显示OK/SKIP/TIMEOUT等有限状态与原因；SKIP不是离线，SSH可达不是业务健康。下一步按实际机器和原因建议核对gcp/超时、待审路由、mini/Studio整机备份未知及验收UNRESOLVED，不执行建议。

不安装定时任务，不新增Writer、Broker、队列或模型网关。每日/周/月是否增加运行周期继续遵循既有运维权威；本脚本只能被动消费由root准备的快照。跨主机同步、通知与任何修复另按明确授权。

## 本轮合成验收

只在本地TemporaryDirectory中造受控JSON并调用CLI，未连设备，未添加tests文件。覆盖：默认帮助零写；refresh排他历史；0700/0600；资料/候选计数；maintenance/optional；2h过期转UNKNOWN_NONCURRENT，维护策略仍独立MAINTENANCE；load250不截断；SKIP不离线；缺验收UNKNOWN；配置scope；秘密额外字段不出JSON/Markdown；非私有输出拒绝。另覆盖未来时间、符号链接、超限及畸形JSON输入，结果见实施交付回执。

最终核对：`ruff check scripts/ops_digest.py`通过；Python3.9 AST解析通过。最终合成追加覆盖6种真实collector状态、拒绝新输入后degraded且旧OK不判当前可达、verified缺证据拒绝、真实验收schema及计数。只读`build(main)`实际核对7来源/61候选/23资产、164验收/105绑定UNRESOLVED/164执行NOT_RUN、12个原生cache资产、collector 10 OK/12 SKIP/1 TIMEOUT；Studio仍为REACHABLE_NOT_FUNCTIONALLY_VERIFIED，副本scope仅configuration。未对main执行refresh。

## 可选cloud-posture快照与连接证据合并

可选输入`reports/local/cloud-posture/*.json`，schema=`work-agent.cloud-posture/v1`，顶层observed_at、observations对象数组（最多9项且资产不重复），每项asset_id、observed_at、status、scope、facts。scope固定为`guest OS, listening sockets and selected unit states only`。仅接受9个已登记云别名：tencent-sh、tencent-sv、gcp、aly、bj-aly、bd-bj、bwg2、bwg3、hk-vm。没有输入时显示MISSING，不启动采集。

目录最多1000个JSON，每文件2MiB，沿用同样的symlink/非普通文件/重复键/未知schema等拒绝规则；顶层和逐项observed_at分别按24h计算CURRENT/STALE/FUTURE/UNKNOWN，缺时间不以mtime填补。较早有效快照可以保留历史，但存在被拒绝文件时显式rejected_count/degraded，不能按旧OK判当前可用。

输出`cloud_posture`保留其独立scope、每项时间与状态，以及经过白名单的kernel、effective_root布尔、7种指定unit状态和监听记录**数量**。不输出监听地址/端口、原始listeners、system、账户、实例标识、reboot路径、配置、日志、凭据或原始错误。unit只接受sshd、ssh、tailscaled、firewalld、ufw、nftables、docker与有限状态；内核字符串须通过版本字符/长度校验。不因firewalld/ufw/nftables inactive就推断没有过滤，更不据版本字符串作CVE裁决。费用、身份、备份继续UNKNOWN。

`latest_connection_evidence`固定列9个云资产，从所有有效basic-fleet/cloud-posture快照的**逐项observed_at**选择最新真实尝试，保留来源和各自scope/时间。只有OK/TIMEOUT/HOSTKEY/UNAUTHORIZED/UNKNOWN加入尝试集合；SKIP/SKIPPED是政策元数据，不创建更新的连接尝试，不能覆盖早先真实超时或假装重新探测成功。从未有带时间尝试的资产仍UNKNOWN；无法排序的缺时间尝试也阻止判当前可用。相同时间冲突时保守优先失败状态。

例如较早basic-fleet对hk-vm为OK，而较新cloud-posture为TIMEOUT，则latest连接状态必须TIMEOUT，basic原状态作为历史保留，其reachability降为UNKNOWN。gcp本轮posture的RECENT_TIMEOUT_NO_RETRY不会覆盖此前真实TIMEOUT；bwg2只有待审路由SKIP时仍UNKNOWN。任何选中证据过期/未来、快照过期/未来、缺时间或相关输入degraded时不能判当前可用。这里的当前OK仍只表示该次SSH观测，不是业务健康。

本扩展以main已集成的脚本/文档为基线，只修改本两文件；不写main、不采集或SSH。验证采用本地受控内存与TemporaryDirectory CLI；真实main仅调用build读取现有JSON到内存，由root负责正式refresh及独立验收。

本轮扩展验证：Ruff与Python3.9 AST通过；临时CLI覆盖新TIMEOUT覆盖旧OK、较新SKIP不抹掉真实尝试、未尝试UNKNOWN、未来/过期/degraded不判可用、2MiB/1000文件/软链/未知云别名拒绝、秘密/IP/端口不出报告、默认help零写及两次refresh历史0700/0600。main只读内存核对6 OK/1 TIMEOUT/2 SKIP，hk-vm最新TIMEOUT、gcp保留此前TIMEOUT、bwg2 UNKNOWN，原7/61/23/164/105与native12保持。未在main执行refresh。

## 非活跃安装与有限控制面历史证据

新增两个独立历史区块：`native_launch_stage`读取`reports/local/native-fleet-launch/*.json`，`cloud_control`读取`reports/local/cloud-control/*.json`。二者只消费已净化的本地回执；不读取原账户/SDK输出、不跟随回执内路径、不重新安装、查询或采集。C2离线stage/distribution仍独立存储，不在本摘要输入内。

每个区块包含固定白名单`evidence`（无有效候选时为null）、独立`input`元数据、`ingestion`统计及恒为`UNKNOWN`的`current_state`；两条input也进入总inputs表。历史证据没有运行TTL，`ttl_seconds=null`，事件年龄按当前UTC重算。正常选中状态为`HISTORICAL_EVIDENCE`，无候选为`MISSING`；任一拒绝或目录扫描失败则整体`INVALID`、`degraded=true`，仍可保留旧有效事件，并以`selected_snapshot_state=HISTORICAL_EVIDENCE`标明。这里不会通过无TTL的freshness产生CURRENT。旧摘要缺少新区块时，Markdown显示MISSING。

### C1非活跃安装投影

schema精确为`work-agent.native-fleet-launch-stage/v1`；asset仅`mbp`，status仅`INSTALLED_INACTIVE_ACCEPTED`，`activation_enabled`和`migration_ready`必须严格false。scope由摘要派生为`inactive-installation-and-launch-gate-evidence-only`，不是声称上游提供scope。三个时钟必须完整带时区并满足`observed_at <= independent_readback.observed_at <= recorded_at <= now`，各自规范为UTC；只按安装事件observed_at选新旧，不以记录时间或mtime刷新安装时间。

投影保留事件身份：40位小写hex `source_head`、64位`release_id`、`new_pins`六个指定SHA-256（code_manifest、installation_manifest、interpreter、policy、pyvenv_cfg、pyyaml_files）及独立receipt SHA-256。独立读回release_id必须等于顶层release_id。散列仅为该历史声明的标识，不构成本轮远端完整性复核。

- `plans`必须各有一个plan-watch/plan-metrics/plan-cmd，exit为严格整数0、accepted为true、plan_mode为`PLAN_NO_CONNECTIONS_NO_WRITES`；total/action/skip严格整数0..1000，且total=action+skip。
- `cache`必须各有一个cache-dashboard/cache-inventory/cache-swiftbar，exit为严格整数2、accepted为true；reasons只接受UNKNOWN/MISSING/NO_OBSERVATION的不重复有限列表。accepted只表示符合预期UNKNOWN结果，不表示缓存健康。
- `collect_gate_rejections`必须各有一个collect-watch/collect-metrics，exit2、accepted=true、rejection_code=INACTIVE；`wrapper_negative`必须包含invalid-mode/extra-argument/no-argument三项不重复case，exit2、accepted=true、rejection_code=ARGUMENTS。collect门禁拒绝不算执行采集。
- `baseline_unchanged`九个已知布尔（cache、cron、current、five_links、interpreter、live_policy、old_source、release、runtime）须严格true。安装文件读回数须严格整数37；独立读回artifact_files_checked=38、code_files_checked=9、pyyaml_files_checked=17，分别展示，不合并阶段。
- 独立读回status须为`INDEPENDENT_READBACK_PASSED`，activation_enabled/migration_ready/os_process_tracking严格false；旧cron/五链接/live_policy/source一致、plan计数、cache UNKNOWN日志及collect INACTIVE日志四项验证flag严格true。这些仍只是历史回执声明。
- `prior_preflights`最多两项，status仅FAILED、code仅RUNTIME_INVALID/FILE_PERMISSIONS且不重复、installed严格false。`limitations`仅接受NO_OS_PROCESS_TRACKING/CACHE_UNKNOWN_MISSING_SIDECARS/CELLAR_STDLIB_DYLIB_EXTERNAL/NO_CRON_OR_LIVE_SWITCH有限不重复列表。预检失败、cache UNKNOWN、collect拒绝及限制在历史表中分别显示。

uid/model、所有路径、stdout/stderr及其散列/字节数、Cellar权限路径、任意自由错误文本均不投影；不跟随installation/runtime/release引用。不能由非活跃安装推出当前运行、激活、周期切换或完整恢复。

### GCP有限控制面投影

schema精确为`work-agent.cloud-control-observation/v1`；asset_id仅gcp；scope必须精确为`single currently configured GCP project, exact registered gcp target IPv4 filter, limit 20`。摘要只输出固定`scope_code=SINGLE_CONFIGURED_PROJECT_EXACT_TARGET_FILTER_LIMIT20`及固定中文范围说明。source_head严格40位小写hex，observed_at完整带时区且不晚于now；没有recorded_at时不补默认值。

match_count为严格整数0..20，instance_query_exit严格整数0，cloud_state_modified严格false；specification_query/billing_query必须NOT_RUN，identity/billing/backup必须UNKNOWN，prior_ssh_evidence必须`not refreshed or superseded`。零匹配派生`NO_MATCH_IN_QUERIED_SCOPE`，正数仅派生`MATCHES_IN_QUERIED_SCOPE`；instance/power/identity/billing/backup始终UNKNOWN。零匹配不证明不存在、停机、删除、欠费或身份，正数也不完成实例身份核对。cloud_state_modified=false仅表示回执声明，不证明SDK未刷新令牌。

不读取或输出remote_private_receipt，不输出账户、项目、实际IP、实例ID、命令/SDK/路径。新增历史时钟与拒绝降级均不进入`connection_evidence`、`latest_connection_evidence`、`safe_collector`或`native_cache`；GCP原SSH TIMEOUT、来源与时间照旧保留。旧fleet/posture/cache时钟、健康/费用/控制许可及正式任务状态不会由这两类历史证据提升。

### 历史候选选择与离线检查

每个固定目录最多1000个JSON，每文件2MiB；复用checked_path/read_json的父/文件symlink、非普通文件/FIFO、读取变化、重复键、NaN/Infinity拒绝。目录为普通文件、扫描错误、超1000候选分别记`scan_failed=true`及整体INVALID；不将未完成扫描伪称成功。新增已知字段必须严格类型、枚举、计数和时间，拒绝bool/float冒充整数、无时区/未来/倒置时钟；未知字段值忽略且不输出。异常原文、任意文件名、未知字段名不进入报告。

## 历史证据接入的实际验收

源码提交`d63f6601ff16e38b48f1ab243e086a3439423019`，脚本SHA-256为`3e7095256ab1de370a3dddecd758059b0ea002ea01cb0d298b0a2c19ec79cf8a`。独立审查发现的UTC边界溢出及root补查的非法偏移分钟已局部修复，复审通过；系统Python3.9.6与Python3.15.0各225项私有合成检查通过，Ruff、AST3.9、project_check及diff检查通过。未新增tracked tests、依赖或运行周期。

root先按同一固定时钟对比集成前后build：移除新增两区块及其metadata后，原摘要逐字段相同；13份既有输入的SHA、大小和mtime保持。随后实际运行一次主树`--refresh`，生成私有`reports/local/ops-digests/20261019T195322.318765Z-d4ca06db4a74449d933a8491847aea16.json`及同名Markdown。source_head与上述提交一致，script_sha与执行字节一致；目录0700、两文件0600，两类各接受一份历史回执、零拒绝，current_state均UNKNOWN。

实际新增metadata总数13；旧11条来源/事件时间/TTL不变。C1三plan、三UNKNOWN缓存、双collect拒绝、三wrapper拒绝分别可见，安装37与独立读回38分开；GCP零匹配仅保留有限scope结论，原SSH TIMEOUT/来源/事件时间未变。

源码push CI `39314878699`与PR CI `39314886927`均success。Studio已仅FF至同源码提交，仓库检查通过；没有现场采集、安装C2、cron切换、通知、云查询或业务健康验收。后续源码分发记录不刷新这些历史事件时间。

各kind只接受上述固定资产/scope，独立按规范UTC observed_at选最新。数组按模式及集合语义规范排序后比较白名单投影；同事件时间的相同投影折叠，同时间冲突则整组拒绝并回退较早有效组，不能用文件名/枚举顺序/recorded_at打破冲突。accepted_count统计无冲突有效组的原文件数（含重复），duplicate_count统计这些组折叠数，rejected_count含坏文件及冲突组全部原文件，conflicting_event_count统计冲突时间组。source固定为相应目录`/[latest-valid-json]`。

本批验收使用ignored私有合成fixture，真实build/render/main与CLI均覆盖；合成资料维持7来源/61候选/23资产和原GCP TIMEOUT/缓存时钟，验证两scope不污染旧结果。验证默认help零读写、refresh排他追加与0700/0600、旧report渲染、规范重复/冲突回退、坏候选/文件系统拒绝、秘密标记不出JSON/Markdown、严格合同类型。实际Python3.9与当前解释器结果及精确源码SHA见私有实施回执；此文档不把合成检查冒称真实远端重新核验。主树实际被动refresh和独立复审已完成，真实输出与范围见本节前述回执。
