# N4-C2 离线 watch 候选

归属既有 N4-C / I3 / B0.2/3。基线 `b3b6df05265ffeb2989d4e530376110c114429b3`，完整九文件均从冻结 N4 派生；六个 shell 原字节和执行位不变。来源及结果 SHA 见 `candidate-manifest.json`。当前独立审查 APPROVED（仅 Task1 离线候选），deployment_enabled=false，migration_ready=false；未安装、未激活，Task2/3 未实施。

## 离线接口

`files/scripts/fleet_native.py watch --plan --fleet <合成fleet.yaml> --c2-policy <合成c2.json>` 默认仅生成计划，不读状态、加锁、SSH、连接或写文件。缺少 C2 政策时保留原 SSH 接口，端口覆盖明确 NOT_CONFIGURED。metrics/cmd 拒绝 --c2-policy。

合成采集调用同一入口 `watch --collect --fleet <fixture> --c2-policy <fixture> --state-root <临时目录> --ssh-config <纯数据fixture> --known-hosts <fixture> --ssh-binary <fake SSH>`。测试在进程内替换 `host_vantage_allowed`、`tcp_connect`，不开放生产 connector 参数、环境变量或任意模块路径。真实生产 collect 需要另行精确授权；本任务仅运行 fake。

私有 `native-fleet.c2-policy/v1` exact 顶层为 schema/fleet_sha256/ports_enabled/port_grants/notifications，最多64 grants、每节点8个。grant 独立绑定 machine/IP literal/TCP port/DIRECT/MBP_UID501_Mac17,6/不超过2秒 timeout/service_ref；未知键、重复 JSON 键、非有限数、bool port、冲突目标、无效来源失败关闭。即使 disabled 也完整校验。services 仅解析 `port[/tcp|udp]:描述`，只公开索引、协议、端口和分类；UDP/未解析项不生成授权。策略和真实配置不打包。

同一 collection_lock 内先用严格配对 reader 读取 watch 前态，生成 run_id 后只 observe 一次，每节点从 SSH 开始共享不超过15秒 deadline，再计算纯通知差分并 publish 一次。每个授权端口最多一次数字 IP TCP 握手，无 DNS、应用数据、重试、nc/shell 或隧道；维护、inventory、未审路线、SSH 未成功、宿主不匹配均零端口尝试。optional 仅抑制通知，有独立端口 grant 时仍按授权探测，无 grant 零连接。TCP adapter 接收与 SSH 共用的绝对 monotonic 截止时间（端口授权至多再缩短到2秒），建立 socket、selector、等待及关闭均计入；等待前重算剩余，预留至多200ms清理余量。清理及 OS 调度不承诺硬实时，超预算的实际尝试记录 TIMEOUT/attempts=1；建立资源前后耗尽且尚未 connect_ex 为 SKIPPED/BUDGET_EXHAUSTED/attempts=0。端口结果不改变 SSH status、watch facts={} 或 legacy 列格式。

退出码：0 无 SSH/端口执行失败（含正常许可跳过）；1 SSH 失败或实际 CLOSED/TIMEOUT/网络 UNKNOWN、预算未完成；2 输入、发布或内部错误。端口和通知放同一 reasons.extensions，schema=native-fleet.c2-observation/v1；无第二状态库、writer、基线文件或调度器。配对摘要仅校验内容，发布仍是逐文件 rename，部分发布/回滚失败遵循既有 UNKNOWN 和 recovery 材料，不承诺跨文件事务或 exactly-once。未解决的 `fleet-states.recovery-<32位hex>.json` 或 `fleet-metrics.recovery-<32位hex>.json` 是明确恢复阻断：配对 reader 对相应来源失败关闭，C2 UNKNOWN；watch/metrics collect 在同锁内、任何 SSH/端口之前拒绝，publish 也自保护。扫描只核精确名字（含软链/坏类型），不读取或跟随 recovery，目录扫描有1024项上限且异常失败关闭。未解决 recovery 原件不会自动清除、恢复或覆盖。旧 reasons 缺失时同名 recovery 文件保存 `native-fleet.recovery/v1` 的 `previous_reason_absent=true` 标记，它只表示恢复阻断，绝不能 rename 成 reasons 或用作 baseline。恢复必须另行明确授权，先辨别 recovery 是旧 reasons 还是缺失标记，再人工核对实际可用旧 reasons 与 legacy 的来源、pin 和配对；缺失标记需另行确定可信恢复来源，保全失败轮及 recovery 原件，再把经验证配对置于无未解决 recovery 的活跃根；恢复操作不属于本候选。不可观测 crash 窗口仍不能由字节相同证明提交成功。

## 只读展示

直接运行新 `files/scripts/fleet_view.py --format <swiftbar|dashboard|inventory>`，显式传入四个 cache 路径及 `--expected-policy-sha256`、`--expected-helper-sha256`、`--expected-c2-policy-sha256`。helper pin 是本版本 fleet_native.py 的实际摘要；无 C2 政策时省略 C2 pin。三格式分别显示 SSH、端口覆盖/结果、通知 disabled/DISABLED_NOT_SENT 和业务健康 NOT_ASSESSED。缺扩展 NOT_MIGRATED；损坏、错 pin、future/stale 扩展 UNKNOWN/exit2。读取不采集、不连接、不写状态。

`read_watch_snapshot` 复用同一配对解析器，独立于 metrics 文件；验证实际 helper/fleet/C2 pins、严格0/1 attempts、C2结构和时间；仅 gcp/studio 无动作 inventory 的 SKIPPED/attempts=0/facts={} 记录允许 alias=null（维护库存记录亦可），active alias 仍必须为字符串。通知只将 attempts=1 的 OK 视为 UP，SSH_FAILED/TIMEOUT 视为 DOWN（仅 SSH 观测）。首见/损坏/错配/过期/版本变化重建 baseline；UNKNOWN 保留 last definitive 且不刷新时间，TTL7200秒；维护/inventory/optional 清除 baseline，退出后首见重建。事件 ID 由规范 JSON+SHA 绑定节点、前后 observation_id 和 transition，同状态和同 run 重放无新事件。没有可调用 sender、SENT 标记或历史追补。

## 验证与范围

合成测试脚本/结果和完整需求映射在 ignored 私有目录 `work-agent/.superpowers/sdd/n4-c2-task1-fixtures/` 及同级 `n4-c2-task1-report.md`。仓库不增加 tracked tests 或真实运行日志。源码检查运行 `python3 scripts/project_check.py`，同时检查 AST3.9、Ruff、新候选六 shell 的 bash -n 和 diff 空白。旧 N1–N4、C1、dotfiles、候选61项及业务服务冻结。新 launcher、安装器、真实目标/通知授权和周期切换留 Task2/3。

独立复审已关闭4项Important：optional独立授权、库存null alias、绝对deadline和失败recovery前态。修复者在Python3.15运行35项合成测试通过，root另以实际Python3.9.6运行新增8项通过；AST3.9/Ruff/六shell/项目检查通过。测试使用fake SSH、fake connector及mock socket，不证明真实网络或现场恢复。Task2/3仍未执行。
