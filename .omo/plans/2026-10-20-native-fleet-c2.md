# N4-C2 端口与通知迁移实施计划

> **收口判定（最后核对日期 2026-11-08）：【并入当前主线】** —— Task1 已冻结完成；Task2 的剩余项（非活跃安装＋独立读回）经本计划的 launch 子计划并入方案C 子计划；Task3（端口逐目标授权／通知接收人答复／真实周期切换）至今【无任何现场证据】，其权威状态以 `docs/NATIVE_FLEET_RELEASE_PLAN.md`（N4-C2 接续实施）与 `docs/ITERATION_PLAN.md`（I3＝实施中）为准；⚠ 本计划【不可】标【完成】（本文件自述「Task 2/3 未完成时不能将总 N4 标完成」），也【未】被放弃（用户已明确选择继续推进方案C）。

> 使用 subagent-driven-development 逐项实施和独立审查。归属既有 N4-C、I3、B0.2/3，不新增正式任务或生产队列。

**目标**：把旧 watch 端口详情和状态变化计算迁入唯一采集链，再以独立固定版本准备真实切换，保留用户决定的通知范围。

**架构**：派生新的完整九文件 C2 版本；同一 watch、同一 collection_lock、同一 legacy/reasons 配对发布。端口详情不改变 SSH 事实；通知当前只计算，发送关闭。

**技术**：Python 3.9+、现有 PyYAML、标准库非阻塞 TCP socket，无新依赖或编译。

## 全局约束

- 基线 `b3b6df05265ffeb2989d4e530376110c114429b3`；旧 N1/N2/N3/N4 及 C1 归档、源码、现场安装冻结。仅改新 C2 路径及本计划指明的导航和检查。
- 不改生产周期、SSH 配置、凭据、全局入口、HA、单位网；不连接真实目标，不发送通知，不做真实端口探测。
- 实际 services 已只读核验：14 节点，12 行 list[str]；15 描述中 14 项符合 TCP 前缀，bj-aly 一项未解析，无匹配 UDP；gcp/studio 无 services。不得提交真实 IP、描述、密钥、接收人。
- services 只是迁移线索；严格解析 `port[/tcp|udp]:描述`，无效内容保留 UNRESOLVED_SERVICE，不能从任意数字猜端口，不能自动生成授权。
- fleet policy/v2 原 watch/metrics/command 权限上限不变；port_probe 是独立动作许可。
- 不增加第二 writer、基线文件、调度器或状态库。watch facts 仍为 `{}`，legacy 列格式不变；metrics 不计算 watch 事件。
- 通知接收人问题未答；本地和 Telegram 均不发送，不实现可调用 sender，不写 SENT、不追补历史；migration_ready 保持 false。
- 独立 worktree；只用合成数据、fake SSH/connector 和轻量检查。测试脚本与回执放 ignored 私有目录，不增加 tracked tests、真实配置或运行日志。
- 独立审查通过前不标 APPROVED、不安装；root 审查并运行相关检查后才集成和提交。

## 精确执行合同

### 私有 C2 policy/v1

顶层 exact keys：schema、fleet_sha256、ports_enabled、port_grants、notifications。
schema=`native-fleet.c2-policy/v1`；fleet_sha256 绑定当前 fleet 原字节；ports_enabled 为严格 bool；port_grants 至多 64 条；notifications 精确为 `{mode: disabled, decision: PENDING_RECIPIENT}`。

每 grant exact keys：grant_id、machine_id、action、protocol、address、port、route、vantage、timeout_seconds、service_ref。

- action=port_probe、protocol=tcp、route=DIRECT、vantage=MBP_UID501_Mac17,6。
- address 仅 IP literal，且等于对应 fleet.ip 的规范 IP；不从 SSH hostname 自动兜底。
- port 为严格 int 1..65535，拒绝 bool；timeout_seconds 为有限正数且不超过 2 秒。
- 每机器至多 8 grants；拒绝重复 grant_id、目标端口以及跨节点相同 address+port。
- service_ref 精确为 `{index: 非负int或null, source_policy_sha256: 当前fleetSHA}`；非 null 必须指向对应 services 的相同 TCP 端口。null 表示明确独立动作，不伪造来源。
- 未知 keys、重复 JSON 键、非有限数、控制字符及越界全部失败关闭，即使 ports_enabled=false 也校验。
- 缺少 --c2-policy 时原 SSH 能力保留；C2 覆盖明确 NOT_CONFIGURED，端口零 socket、通知关闭，不能假称已迁移。

### 端口执行

- 复用 `fleet_native.py watch --plan/--collect`，增加 `--c2-policy`。默认 plan 不读状态、不锁或写文件，不运行 SSH/connector。metrics/cmd 与 c2-policy 冲突须明确拒绝。
- 仅 ports_enabled=true、独立 grant 合法、当前 watch 成功、非 maintenance/inventory、watch 有许可、route 明确且无 route_requires_review、真实宿主 UID/eUID501 和 Mac17,6 全部满足时才连接。测试可注入宿主检查，生产不开放绕过参数或环境变量。
- optional 只抑制通知；若非 inventory/maintenance 且有独立端口 grant，仍按其授权探测。不能把 optional 本身变成额外端口禁令。
- 每节点从 SSH 开始共用不超过 15 秒 monotonic 总预算，connect 至多 min(2秒,剩余预算)，关闭 socket；无重试、DNS、应用数据、nc/shell 或隧道。预算耗尽零尝试 BUDGET_EXHAUSTED。
- ports 状态只允许 OPEN/CLOSED/TIMEOUT/UNKNOWN/SKIPPED；独立 reason、attempts、observed_at、duration。公开输出不回显 IP 或服务描述，业务健康固定 NOT_ASSESSED。
- SSH status 和 legacy 投影不受端口结果影响。collect 退出：0 无 SSH/端口执行失败；1 有 SSH 失败、实际端口 CLOSED/TIMEOUT/网络 UNKNOWN 或预算未完成；2 输入、发布或内部错误。禁用及正常许可跳过不算执行失败。

### 通知纯计算与前态

- 新 `read_watch_snapshot(states, reasons, expected_policy_sha256, expected_helper_sha256, expected_c2_policy_sha256, now_epoch)` 复用同一严格配对解析，校验实际 helper pin、attempts 严格 0/1、扩展结构与时间；不依赖 metrics 文件存在。
- attempts=1 且 OK 为 UP；attempts=1 且 SSH_FAILED/TIMEOUT 为 DOWN，含义仅为 SSH 观测。HOSTKEY/UNAUTHORIZED/OUTPUT_INVALID/UNKNOWN/SKIP 不作 DOWN。
- first-seen、损坏、错配、stale、future、版本变更重新 baseline，changes 为空并说明原因。maintenance/inventory/optional 清除该节点 baseline、抑制 changes，退出后首见重建。
- last definitive 随 extensions.notifications.baselines 保存 state、observed_at、observation_id 及 fleet/helper/c2 三个 pin；UNKNOWN 跨轮 carry 但不刷新 observed_at，TTL=7200 秒。UP→UNKNOWN→DOWN 仍一候选，超 TTL 重 baseline、不补历史。
- UP→DOWN→DOWN→UP 两候选；同前后输入计算的事件 ID 一致；相同状态无重复。同 run 重放不得产生新事件。事件 ID 使用规范 JSON+SHA，绑定节点、前后 observation_id、transition。
- 当前 run_id 在观测前生成。同锁内前态读取→一次 observe→端口→纯差分→一次 publish；extensions schema=`native-fleet.c2-observation/v1`，包含 c2_policy_sha256、ports、notifications，不增加第二状态文件。
- 配对摘要不等于跨文件事务；legacy 字节相同不能证明某次 rename 完成。部分发布或回滚失败保留既有 UNKNOWN/恢复材料，不承诺通知 exactly-once。

## Task 1：完整 C2 离线 watch 与只读展示

**文件**：新 `ops/native-fleet/n4-c2/files/` 完整九文件、candidate-manifest.json、README.md；`scripts/project_check.py` 新版本检查分支；本计划。旧归档和 C1 不变。

**接口**：新 fleet_native.py 内 load_c2_policy、describe_services、plan_ports、probe_ports、compute_notification_changes 接 main。新 fleet_cache.py 公开 read_watch_snapshot，并向 read_bundle 提供独立验证的 C2 覆盖。新 fleet_view.py 增加 `--expected-c2-policy-sha256` 和 `--expected-helper-sha256`，在三格式展示 SSH、端口、通知 disabled；缺扩展 NOT_MIGRATED，损坏 UNKNOWN/exit2。

原六个 shell 文件保持 N4 SHA；不增加无调用者模块。新 manifest schema=`work-agent.native-fleet-release-candidate/v2`，stage=N4-C2，parent manifest SHA=`6a60e064bfabe5fcf0ca834f54cefc5ac5ffbd830346687df0472dea8c5e4868`，source_base_sha 为本计划基线，deployment_enabled=false、私有策略不包含；待审用 PENDING，独审后 root 冻结最终字节和 pins。

- [x] 记录九文件来源，先在私有 fixture 复现缺 C2 接口。
- [x] 实施严格政策、服务线索 plan、一次 SSH 后 TCP 适配及共享 deadline。
- [x] 复用配对 reader，实施通知 baseline，并接同一次 publish。
- [x] 三种只读展示 C2 覆盖；缺失、损坏、future、stale 不冒充成功。
- [x] main 链负例：disabled/no grant、UDP/未解析服务、SSH 失败、维护/inventory、无 grant 的 optional、route unknown/bwg2、非 MBP 宿主均零 socket；授权 fixture（含有独立 grant 的 optional）精确一次 fake connect；多端口共享预算；非法 schema/bool port/NaN/重复键/IP 不符/跨节点冲突均拒绝。
- [x] 通知 first-seen、UP-DOWN-DOWN-UP、重放、UNKNOWN 桥接、TTL、抑制进出、pin 变化；sender 调用全为 0。
- [x] 同锁并发 watch/metrics busy；一次 SSH、一次 publish；部分发布、回滚、配对错误；metrics 缺失不阻断 watch 前态；端口 CLOSED 时 legacy 仍 UP、CLI1；三格式 escape/UNKNOWN。
- [x] AST3.9、bash -n 六 shell、Ruff 新增修改内容、project_check、git diff --check；原冻结摘要不变。记录命令、结果和未跑项。
- [x] fresh 独立审查 spec+quality；4项Important由fresh fixer修复，独立复审全部关闭。
- [x] 源码提交ce7a5b3已推送现有Draft PR；push 39310640076与PR 39310649895均success，Studio源码副本同提交且project_check通过。分发回执保存在reports/local/native-fleet-c2；这是源码同步，不是C2现场安装。

Task 1 是可直接 CLI 运行的离线候选，不是现场 C2 部署、通知送达或调度切换。

## Task 2：固定启动与非活跃安装

- [x] Task 1 审查后再派；新 C2 launcher 继承 C1 runtime/host 稳定性检查，仍固定八模式，不开放任意参数或发送模式。
- [x] 新 launch schema/v2、C2 policy pin、新安装 inputs/receipt；动作政策固定相邻路径，两个准备标志 false；九代码、策略、launcher、runtime 摘要受约束。
- [x] 按[Task2A/B子计划](2026-10-20-native-fleet-c2-launch.md)完成一次私有安装包及数据绑定审查。实际Python3.9.6/3.15各49项合成测试通过；现场尝试被首写前门禁拒绝，新版本尚未安装。
- [ ] 复核活跃父目录下的安装与固定启动合同；根据真实目录变更证据确定可执行流程，再独立审查。保留现有全部保护检查，不反复生成批次抢时间窗。
- [ ] 安装新版本且仅运行 3plan/3cache、collect 拒绝；root 独立读回。旧版本、cron、link、cache 保持不变。

## Task 3：精确授权与真实周期

- [ ] 逐 target/address/port/vantage/route 核定；bj-aly 不从描述猜端口，bwg2 路线未审不探测。
- [ ] 等已有通知问题答复，记录真实发送或暂缓范围；未答 migration_ready=false，不切 watch。
- [ ] 私有备份两 cron 点（33 metrics/41 watch）、五 links、代码/policy、四 cache 配对；核对在途旧 writer。旧链不遵守新锁，须排除重叠，不能仅凭新锁声称唯一 writer。
- [ ] 按固定 pin 逐点切换，记录实际调度 run/exit、SSH/ports/通知覆盖及三 reader 独验；失败停止后续切换，恢复可信配对并保留新回执，不覆盖原数据。

## 验收和继续机制

每任务具备 source/config/start path 与离线或真实运行证据、owner 和独立 reviewer；GitHub 绿色仅表示源码检查。Task 2/3 未完成时不能将总 N4 标完成。61 候选与正式 OMO 状态不变，沿 ITERATION_PLAN 的 I3 维护，不另建任务权威。
