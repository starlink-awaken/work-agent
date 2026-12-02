# 第四阶段：原生恢复、投影发布与阶段复盘

返回[全景入口](README.md)｜前阶段历史见[第三阶段实施状态](IMPLEMENTATION_STATUS.md)。

记录日期：2026-11-05；采证宿主 MBP；私有证据运行号 `20261105-phase4`。本阶段整体 **PARTIAL**。下列结果只对记录时刻和所选实例成立，不代替正式任务状态或人类最终接受。

## 已落地的投影链

Dashboard 原发布树被原地修改：清单预期 244 个文件，实际 245 个；模板摘要改变并增加了备份文件，身份校验报 `release_tree_hash_mismatch`。原生服务持续启动失败。完整前驱通过校验，但直接恢复会暂时失去两项合法采集修复。

本轮先经原生 restore 恢复完整前驱，再从真实历史 Git 提交重建保留两项采集修复的发布，最后只发布已审阅的 FIB-02 两项资产。每步使用原生发布器，分别核完整树、非选中文件继承、所选摘要和稳定运行实例。旧损坏发布树保留用于审计，没有重算其清单掩盖修改。

最终代码为 `17afa5408a01b164af14be4c559f615766715025`，publication ID 为 `0c898071716f40368528150bcb2e4b02`。独立验收取得同 PID 超过 15 秒、实际解释器与工作目录一致的证据；既有 producer 随后自然生成绑定最终代码的新 revision。manifest 与三份 artifact 摘要通过，内容为 `BOUND_FRESH`、租约为 `VALID`，实际 HTTP、SSE 和访问边界检查通过。HTTP 页面有原生脚本注入，不能要求响应逐字等于磁盘页面。

这些结论来自 `projection/operation-approved.json`、逐阶段 `stage*-native.json`、稳定性回执及 `projection/projection-runtime-acceptance.json`，并非仅依据 HTTP 200。最近健康回退点是保留两项采集修复的 repair 发布；未来回退仍须先核当前 previous 与完整性，不得反复盲调 restore。

## Fleet 恢复与当前边界

只读证据确认原同步链仍在运行，但源端当前可用会话域没有采集任务，生产快照仍旧。历史停机原因没有证明。手工生产 canary 因缺并发保护被撤回，未写生产状态或 history。

经过独立审阅，首次尝试用原 plist 注册同 uid 的原生任务。系统返回错误 5，回查确认没有注册服务、没有采集 writer。随后根据本机官方会话文档，独立审查并执行一次同一原 plist 的 Background 加载；命令返回 0，但完整回读仍无注册服务，裁决仍为 `UNKNOWN`，不能当作恢复成功。两次尝试各自留存回执，未继续换命令试探，未手工覆盖生产状态。持续生产采集、同步和实际读面仍待验收。

最终独立回查确认当前可核域与进程上下文没有该任务或采集进程，生产 state/history 的摘要、大小和修改时间均与尝试前一致，没有新自然样本。该线为 **BLOCKED**，具体系统拒绝原因仍 `UNPROVEN`；可用 GUI 用户会话是后续待核条件，不能承诺登录即可修好。依据为 `fleet/native-load-final-reconcile-independent.json` 与会话回查回执。

## FIB-03 并行补证

四个选定实例（fullrefresh、republisher、materialize、dashboard）分别核对声明、实际注册、入口摘要、源码引用和状态根，结果见 `fib03-lineage.json`。四实例均有实际注册；三份脚本入口与各自 Git HEAD blob 一致，不能因此推定完整依赖树来源一致。fullrefresh 已有自然 `publish_ok`，dashboard 有上述实际验收；materialize 保留了内容时间，但观测到的 prod 副本仍为旧 revision。

声明中的旧 dashboard 入口／日志、materialize 的 mini-only 描述已点名；本轮未改 registry 或启动项。republisher 历史输入输出完整继承及进程完整依赖树来源仍为 `UNPROVABLE`，没有为了统一名称而合并源码、安装或状态根。

### 2026-11-06 只读续核（17:29 CST）

MBP 于 17:29 CST 复核原生注册、进程、源码入口摘要、刷新日志及投影副本；私有增量回执 `fib03-refresh-20261106.json` 的 `measured_at` 为 `2026-11-06T09:29:40Z`，文件权限为 `0600`。采证只读取现有状态和日志，没有启动目标脚本、发模型请求或运行 SSH，也没有更改服务、registry、生产状态或启动项。

| 面 | 新读数 | 判定与边界 |
|---|---|---|
| 注册与来源 | 五个现有 label 均有 plist、registry 项及对应本机注册读数。四个原实例的入口 SHA 与前次记录逐一相等；新增核到的 dashboard-refresh plist 指向当前 release 的 `orchestrator.py`，入口 SHA 已留在私有回执 | 只证明采样时的配置／入口和前次摘要相等，不证明完整依赖树或历史进程加载字节；后续 lineage 对照须纳入 dashboard-refresh |
| fullrefresh 自然周期 | 父进程与 `panorama-collect.py` 子进程仍在运行；日志最后进度为 17:15:30 CST 的 `checkout_synced`。17:29 复查时没有后续完成或失败事件；`launchctl list` 同时记录原始 status `-15`，其含义本次未裁决 | `IN_PROGRESS / UNJUDGEABLE`；进程仍在，日志间隔和原始 status 均不足以判死锁或最终失败。保持观察，不中断、不重启、不另起采集 |
| republisher 与 materialize | republisher 实际 plist 日志显示 17:20 CST `renewed`，`data_observed_at_preserved=true`；17:18 CST 的 materialize 将 brief 复制到 prod，`copied_at` 前进，但 brief 内 `generated_at` 仍为 2026-11-05 14:59:43 UTC | 再次实证复制时钟新于内容生成时间；republisher 续租不代表源内容刷新 |
| dashboard refresh | stdout 日志文件 mtime 为 17:22 CST，尾部记录 `status=ok`、`state=DEGRADED`、`sources=20`；同分钟 stderr 有 `documents: expected dict, got list` schema warning。stdout 行本身无时间戳 | 调度与采集函数返回不等于健康或页面接受；warning 待原 owner 判断，本轮不改数据形状，也不把两条日志强绑定为单次执行 |
| 接受范围 | brief 实际文件 SHA 与时间已读；未执行浏览器流程 | 页面渲染、访问边界和人类接受仍未验证；HTTP／文件存在不能补足该证据 |

17:37 CST 对同一 fullrefresh 父／子进程再次复查：两者仍存活，累计约 31 分钟／21 分钟；进程显示睡眠态、CPU 读数为 0%，日志 mtime 仍停在 17:15:30，未见终态事件。其原因不可判；没有中断或重启。下一次仍应等待同一实例自然退出并读取终态回执，再判断是否产生绑定的新 revision。

17:39 CST 再查同一 PID：父／子仍存活，累计约 33:48／23:51，状态仍为 `S`、CPU 读数仍为 0%；`launchctl list` 原始状态仍为 `-15`，日志 mtime 与最后事件仍停在 17:15:30 的 `checkout_synced`。这次只确认等待期间没有新进展；不据此判断挂死，也不作中断或重启。仍需等该实例自然终止并取得后续回执。

### 2026-11-06 只读续核（18:15 CST）

先前 PID `10418` 已不存在；launchd 当前登记 PID `86386`，`launchctl print` 为 `state=running`，同一标签的原始 status 仍显示 `-15`。日志已从早前的 `checkout_synced` 向后推进：18:05 CST fetch 返回 0、checkout 对齐到新目标、`reset --hard` 与 `clean -fdx` 返回 0，18:08:57 CST `submodule sync` 返回 0；截至该日志时间，没有 `submodule update` 完成或本轮最终发布事件。18:15 CST 进程仍在、睡眠态、CPU 0%，日志未再前进。

后续同一 PID 的日志于 18:15:23 CST 记录 `submodule update` 返回 0（约 386 秒），18:15:26 CST 记录 checkout 同步完成，并启动 `panorama-collect.py` 子进程。18:18 CST 父进程与该子进程仍存活，睡眠态、CPU 读数均为 0%；日志尾部仍是 `checkout_synced`，没有终态 `publish_ok`。当前周期已进入采集阶段，但尚无终态回执，仍为 `IN_PROGRESS / UNJUDGEABLE`。`-15` 与日志停顿均不单独证明失败或挂死。没有停止、重启或并发启动该任务，继续等待 launchd 管理的当前实例并检查后续日志与投影 revision。

### 2026-11-06 只读续核（18:29 CST）

再次核对同一 fullrefresh 父进程 PID `86386` 与 `panorama-collect.py` 子进程 PID `99372`：18:29:24 CST 二者仍存活，累计 23:43／13:58，状态为睡眠态、CPU 读数为 0%；日志仍停在 18:15:26 CST 的 `checkout_synced`，没有自然终态。故该实例继续记为 `IN_PROGRESS / UNJUDGEABLE`，未停止、重启或并发启动。

同一时刻检查 Dashboard revision pointer `93ab365046cc7e935ae1e1760c3f50c5987dc948494906d1120bca2a31411c3d`：pointer 的 manifest SHA-256、manifest 内 revision ID，以及 `index.html`、`data.json`、`agent-brief.json` 三份产物 SHA-256 均匹配。manifest 记录生成于 18:20:29 CST，租约截止 18:30:29 CST；当时 current release symlink 指向代码 OID `17afa5408a01b164af14be4c559f615766715025`。这是独立于 fullrefresh 的 Dashboard revision 读数，只证明 18:29:24 CST 检查时 pointer、manifest 与三份产物摘要一致；不证明浏览器渲染、访问边界或人类接受，也不把该 revision 归因于仍运行中的 fullrefresh。私有现场回执为 `phase4-live-recheck-20261106.json`（运行号 `20261105-phase4`，权限 `0600`）。

18:31 CST 复核发现 Dashboard 已自然切换到新 revision `977bf29e68957c38c1099ccca91e716ba4e7f3c7fd0e6ad613b7f759bccde31c`，生成于 18:30:30、租约至 18:40:30；pointer、manifest 与三份产物摘要均匹配，release 仍使用代码 OID `17afa5408a01b164af14be4c559f615766715025`。fullrefresh 父子进程在 18:31:36 仍分别存活 25:55／16:10，日志终态仍未出现。新 revision 与 fullrefresh 仍不能建立因果关系；私有回执 `phase4-live-recheck-20261106-1831.json`（`0600`）记录了并排采样。该 revision 的租约仅覆盖至记录的截止时刻，后续读面必须重新核对当前 revision。

### 2026-11-06 只读续核（18:40 CST）

18:40:56 CST 同时读取原 fullrefresh 进程与当前 Dashboard pointer。fullrefresh 父 PID `86386` 和采集子 PID `99372` 仍存活，累计 35:15／25:30；日志最后一行为 18:15:26 CST `checkout_synced`，没有终态 publish 事件。驱动的一小时 `PUBLISHER_TIMEOUT_SEC` 传给采集子进程的 `subprocess.run(timeout=...)`；按日志中 18:15:26 CST checkout 同步完毕并随即启动 collector，超时点约为 19:15:26 CST。18:40:56 检查时该子进程运行约 25:30，未到超时；仅凭无日志推进和睡眠态仍不能判定其卡死或失败。本轮不停止、不重启、不另起任务。

Dashboard 已更新为 revision `aa97a0da48956a348e856750c2997a91d9d1f2b4828c8f67c8b384dc672bb0cf`，manifest 生成于 18:40:30 CST、租约到 18:50:30 CST；pointer／manifest 与三份产物摘要在 18:40:56 CST 全部匹配，release 仍绑定代码 OID `17afa5408a01b164af14be4c559f615766715025`。这与 fullrefresh 当前运行状态分开记录，不能据此推断由它生成。私有回执 `phase4-live-recheck-20261106-1840.json`（`0600`）保存点时读数。

### 2026-11-06 只读续核（19:09 CST）

19:06 CST 复查时，18:05 周期的 fullrefresh 父 PID `86386` 与采集子 PID `99372` 均已不存在。日志在该周期最后的 `checkout_synced`（18:15:30 CST）之后没有记录采集终态；19:05:49 CST 出现下一轮的 `ledger_root_resolved`，随后开始新一轮。launchd 对应标签登记新 PID `31398`，`launchctl list` 的 `-15` 仍无法单独归因于已结束的旧周期。因此旧周期终止原因保持 `UNJUDGEABLE`；不能据此宣称采集超时或发布失败。

新周期于 19:05:52 CST 对齐到目标 OID `4c662cdbb5335e5430fb2443de97c1ac0d53578f`，`fetch`、`reset --hard`、`clean -fdx` 均返回 0；`submodule sync` 于 19:09:04 CST 返回 0。19:09 CST 复查时 PID `31398` 仍运行，日志尚无 `submodule update` 完成、采集启动或终态发布事件，故当前只记为 `IN_PROGRESS / UNJUDGEABLE`。此前在其他 PID 上的孤立 `panorama-collect.py` 进程没有被绑定到本轮，不能作为本轮采集证据。没有停止、重启或另起任务。

本次 `cua.getState()` 仍返回 `The browser access host is unavailable`，且浏览器清单为空；页面渲染验收继续阻断。阶段继续保留 API／文件读数与浏览器可见性、人类接受之间的证据边界。

19:15 CST 对新周期再读一次：PID `31398` 仍在运行，日志最新事件仍是 19:09:04 CST 的 `submodule sync` 成功；没有 `submodule update` 结果、collector 启动或发布终态。该等待间隔只构成无新回执的读数，不足以判定卡死、失败或超时；继续观察原生实例，不作人工干预。

### 2026-11-06 只读续核（19:16 CST）

同一 fullrefresh 父 PID `31398` 于 19:15:31 CST 记录 `submodule update` 返回 0，19:15:34 CST 记录 checkout 同步到 OID `4c662cdbb5335e5430fb2443de97c1ac0d53578f`；PID `37245` 是该父进程启动的 `panorama-collect.py` 子进程，启动于 19:15:34 CST。至 19:16:08 CST 两者均存活，当前周期可确认已进入采集阶段，尚无采集完成或发布终态。

19:16 CST 另行读取 Dashboard pointer：revision `5d6cdf5e29e3c16d0dc29fa37fc812f0e89aa24cafb4f1acfb71e526485451fb` 的 manifest 摘要与 revision ID 均匹配，`index.html`、`data.json`、`agent-brief.json` 三份 artifact 摘要均匹配；manifest 的 `generated_at` 为 19:10:30 CST、`fresh_until` 为 19:20:30 CST，producer `root_oid` 为 `3a1c0770290a5d2a1ddbd896fb3f9de358ecbc90`。该 revision 早于本轮 collector 启动，故不归因于本轮 fullrefresh；只证明本次读取时指针和产物摘要一致，不证明浏览器渲染或人类接受。

19:26 CST 复核当前 Dashboard revision `fbd4ba2601ed1085a492abe6af51ba4f355abc470fdf1d1a0ea25a665733d0ce`：pointer、manifest 身份和三份 artifact 摘要均匹配；manifest `generated_at=19:20:30 CST`、`fresh_until=19:30:30 CST`。与 19:10:30 的 revision 相比，page、data、brief 三份 artifact SHA 与 `source_hashes` 全部相同，producer `root_oid` 也仍为 `3a1c0770290a5d2a1ddbd896fb3f9de358ecbc90`。这支持“revision/租约更新但内容与来源摘要未变”的读数；当前 fullrefresh 尚无终态，不能据此判断它最终能否刷新内容。

19:30 CST 再核 fullrefresh：父 PID `31398` 与 collector 子 PID `37245` 仍存活，采集子进程已运行约 15 分钟；driver 源码注释中的典型时长为 5–14 分钟，显式 `PUBLISHER_TIMEOUT_SEC` 为 3600 秒。日志仍停在 19:15:34 CST `checkout_synced`。当前可说“超过典型时长、尚未达到配置超时、无终态回执”；不能据此判定失败或卡死，也未干预该进程。

### 2026-11-06 只读续核（20:09 CST）

此前记录的 fullrefresh 父 PID `31398` 与 collector 子 PID `37245` 已不在进程表；该旧周期的最后可见日志事件是 19:15:34 CST 的 `checkout_synced`，没有旧周期采集终态或发布回执。两者在下次观察前结束，但结束时刻与原因无法从现有证据确定，故不归因为超时、成功或失败，也没有清理或重启进程。另一个长期运行的 `panorama-collect.py` PID `63686` 与该周期分开记录，不据其存活推断 fullrefresh 完成。

新一轮原生 launchd 周期于 20:05:57 CST 启动：父 PID `63786`，collector 子 PID `63907`。日志依次显示 ledger/task root 解析、remote hygiene 通过、fetch 返回 0、checkout alignment 为 `route=unchanged`（目标 OID `4c662cdbb5335e5430fb2443de97c1ac0d53578f`，`exact_clean_pins`），并于 20:06:01 CST 记录 `checkout_synced`。20:09:20 CST 两进程仍在运行；当前周期尚无 collector 终态或 publish 回执。以上只确认启动和同步阶段，不证明采集、发布或内容刷新完成。未干预运行中的周期。

20:17:35 CST 续核时，父子进程仍分别为 `63786` / `63907`，已运行约 11 分 38 秒 / 11 分 34 秒；日志仍无 20:06:01 CST 之后的新事件。该时长仍在 driver 注释所述 5–14 分钟典型区间内，且远低于 3600 秒配置超时；当前只能记为“采集阶段仍无新日志和终态”，不据此推断卡死、失败或成功。未干预。

20:20:08 CST 再核时，父子进程仍分别为 `63786` / `63907`，已运行约 14 分 11 秒 / 14 分 07 秒；日志仍止于 20:06:01 CST `checkout_synced`，没有 collector 终态或 publish 回执。运行时间刚超过源码注释的 14 分钟典型窗口上沿，仍远低于 3600 秒配置超时。记录为“超过典型窗口、未到配置超时、无新日志与终态”；不据此判为挂死、成功或失败，也未干预。

20:22:18 CST 续核，父子进程仍存活，分别运行约 16 分 21 秒 / 16 分 17 秒；日志尾部仍是 20:06:01 CST `checkout_synced`。周期已超过典型时长区间，尚未到配置超时；无新事件、collector 终态或发布回执。状态仍为结果不可判，未中止或重启。

20:34:07 CST 再核父子 PID `63786` / `63907`，分别运行 28 分 10 秒 / 28 分 06 秒；日志仍止于 20:06:01 CST `checkout_synced`。周期已明显超过 5–14 分钟典型区间，但未达到 3600 秒配置超时；没有终态或发布回执。仍只记 `IN_PROGRESS / UNJUDGEABLE`，未中止或重启。

20:40:51 CST 同一父子 PID 仍存活，分别运行 34 分 54 秒 / 34 分 50 秒；日志尾部仍为 20:06:01 CST `checkout_synced`，无新阶段或终态。本轮没有触及 3600 秒配置超时，未作干预。

## 算力专项：Tailnet 绑定修复与功能 smoke（2026-11-06 17:48 CST）

本节历史私有回执仍使用 `fib01-*` 文件名；它们记录的是 Splash Tailnet 绑定与推理 smoke，不属于首批整合中的 Fleet FIB-01（逐对象观测新鲜度），不能用于该项验收。

MBP 通过既有 SSH alias `unit-studio` 读取回目标 `unit-studio-01`。Splash 进程当时在 `*:8001` 监听；MBP 对单位 LAN 地址的 TCP 连接成功，证实 LAN 路径可达。读取 `com.user.splash-server` LaunchAgent 指向的启动封装后，确认它传入 `--host 0.0.0.0`，尽管脚本本身已读取 Tailnet IPv4。这与算力计划的 Tailnet-only 安全边界冲突。

据此前已授权的 Tailnet-only 绑定范围，将启动参数改为使用该脚本已读取的 `$TAILSCALE_IP`，保留原 `0755` 文件副本，并用原 LaunchAgent kickstart 一次。当前 PID `54165` 的 socket 绑定到 Tailnet IPv4；MBP 实测单位 LAN `:8001` TCP 探测未建立、Tailnet `:8001` TCP 可达。Tailnet `/v1/models` 返回 HTTP 200。对模型 `incoai/Qwen3.8-27B-Splash` 做了两次未带 `Authorization` 头的短请求：第一次预算 8 tokens，HTTP 200 但以 `finish_reason=length` 结束且没有文本；第二次预算 128 tokens，HTTP 200、`finish_reason=stop`、返回 `OK`，耗时约 480 ms。由此确认该 Tailnet 来源的测试请求不要求 API key；其他来源策略未核实。私有回执 `fib01-tailnet-remediation-20261106.json` 与 `fib01-inference-smoke-20261106.json` 均为 `0600`；原脚本回退副本仍保留在节点。

本次证明 Tailnet-only 绑定和一条短推理请求可用；不证明历史吞吐、持续稳定性或模型文件复制来源。应用没有对本次 Tailnet 请求强制 API key；其他来源授权策略和应用级防火墙策略仍未核实。未改 API 凭据、模型工件、网关路由或客户端配置。

## FIB-04 身份与角色引用补证（2026-11-06）

MBP 只读取回 `unit-studio-01` 的 hostname、Tailnet 地址与 IOPlatformUUID，以及 `compute-i9-01` 的 hostname 与 machine-id。两台返回的稳定身份均与 `config/machine-anchors.json` 相符。私有回执 `fib04-identity-20261106.json` 记录完整身份值、四份源文件摘要、结构化对照及单独核实的 `0600` 文件权限。

| 对象／面 | 当前对照 | 判定与边界 |
|---|---|---|
| unit Studio 身份与端点 | 硬件 UUID 匹配 machine anchor；当前 Tailnet 地址匹配 fleet-ops inventory，但不匹配 work-agent machine anchor 中登记的地址 | 身份 `MATCH`；端点 `DRIFT`。公开复盘不复制端点值；不以当前路由读数自动改 anchor |
| unit Studio 角色与授权 | `assets.json` 的角色说明称推理栈未部署，且 `allowed_actions=[]`、`skip_pending_authorization`；`ops_config.nodes` 标为 `role=infer,type=host`，fleet-ops 标为 `role=inference` | 角色字段表达不一致，操作授权仍未授予；运维角色不证明推理服务已部署或可接收任务 |
| Compute-i9 身份与角色 | 现场 machine-id 匹配 anchor；资产行仍为 `allowed_actions=[]`、`skip_pending_authorization`；`ops_config.bots_fleet` 为 `role=idle,type=bot`，fleet-ops 为 `role=compute` | 身份 `MATCH`；角色语义需原 owner 对齐。登记在 bot 池不证明当前有任务派发、工程隔离或产物回传验收 |

本次没有改变资产、anchor、fleet inventory、Ops 配置或权限，也没有向 i9 派发构建／测试任务。后续先由原 owner 决定端点记录和两个节点的角色／授权字段，再按各自原系统验收服务与执行资格；未决期间继续保留身份读数与能力验收的边界。

## FIB-03 源码／安装／状态根只读续核（2026-11-06 20:27 CST）

MBP 对 fullrefresh、republisher、agent-brief materialize 与 Dashboard 的 LaunchAgent、安装入口和代码根做只读引用核对。完整摘要与进程读数保存在仓外权限 `0600` 的 `fib03-source-install-state-20261106T1227Z.json`（`measured_at=2026-11-06T12:27:13Z`）；Dashboard release identity 补证见同目录 `fib03-dashboard-release-seam-20261106T1228Z.json`（`12:28:23Z`）与 `fib03-dashboard-release-contract-20261106T1233Z.json`（`12:33:18Z`）。没有改变 plist、安装文件、状态根、release symlink 或运行服务。

| 实例 | 源码与安装面 | 注册／运行与状态面 | 结论边界 |
|---|---|---|---|
| fullrefresh | Workspace 源脚本与 publisher 安装脚本 SHA-256 相同（`19979df23885`）；Workspace 根 HEAD `0b67fac4`、有 27 个脏路径；publisher 根 HEAD `4c662cdb`、干净 | LaunchAgent 声明生产 OMOSTATION state root；采样时父／collector PID `63786`／`63907` 在跑 | 入口文件字节一致；不同根和脏 Workspace 仍不证明完整树相同，也不证明运行中的已加载字节；该周期的采集／发布结果另见上面的运行记录 |
| republisher | Workspace 源脚本与安装脚本 SHA-256 相同（`ff79a2a12e2b`）；安装主根 HEAD `3b85250d`、有 14 个脏路径 | plist 指向生产 OMOSTATION state root；采样时无运行 PID | 入口文件一致；代码根整体、发布身份与上次执行回执未绑定 |
| agent-brief materialize | Workspace 源脚本与安装脚本 SHA-256 相同（`c8806ac0ca58`）；安装主根与 republisher 共用上述 dirty install tree | plist 指向生产 OMOSTATION state root；采样时无运行 PID | 入口文件一致不证明其余安装代码或当前产物由它生成 |
| Dashboard | current symlink 指向 release `17afa5408a01…`；现有 `managed_release_identity` helper 验过当前与 base release 的 manifest/tree；source commit 在 Workspace 对象库中可读，manifest 选中的 `live_server.py` 与 `template.html` 字节均与该 commit 的源资产相同 | 服务 PID `78127` 的 cwd 解析到该 current release；refresh job 已登记、采样时无运行 PID；状态根为 Dashboard 自身根 | release 身份链由 manifest、源资产字节和运行 cwd 支持。`git -C <release>` 找到的是上层 dashboard checkout（HEAD `c2a8471b4a22…`、2 个脏路径），release 目录没有独立 Git 元数据；故这个 HEAD 不代表发布身份。发布树有 244 个文件；全树 manifest 校验通过 |

Workspace 源根、安装主根与 publisher 根之间的 HEAD／脏状态不同。三个 Panorama 单文件摘要吻合不能外推为全树相同；Dashboard 的 manifest/tree 和运行 cwd 则按现有合同得到验证，原先把外层 Git HEAD 当成 release HEAD 的疑点已澄清。FIB-03 仍为 `PARTIAL`：fullrefresh 尚无本周期终态／发布回执，republisher 与 materialize 采样时没有运行 PID，相关自然生产结果尚未对齐。下一步继续对账这些实例的既有生产回执与 source root 归属；不得在 dirty install tree 或受管 release 上原地修补。

### FIB-02 projection 三时钟续核（2026-11-06 20:37 CST）

MBP 只读核对 current pointer、manifest、Agent Brief artifact、republisher 回执和既有物化副本；权限 `0600` 的摘要回执为仓外 `fib02-projection-live-readings-20261106T1236Z.json` 与 `fib02-projection-revision-compare-20261106T1237Z.json`。current revision `3c9da4a38112…` 的 pointer→manifest 摘要及 Agent Brief artifact SHA 均匹配；manifest `generated_at=12:30:32Z`、`fresh_until=12:40:32Z`。republisher 记录在 12:30:32Z `renewed` 并标出 `data_observed_at_preserved=true`，随后仍新鲜时跳过续期。

同一当前 artifact 内 `generated_at=2026-11-05T14:59:43Z`，较本次采样旧约 21 小时 37 分；manifest 的 `data_observed_at` 为空。物化目标副本记录 `copied_at=2026-11-06T12:18:23Z`，来源 revision `038705987556…`，不等于 current revision；两版 Agent Brief 原始 artifact SHA 相同，因此本次证明的是复制 provenance 指向较早 revision，而不是 Brief 内容两版不同。三者分别是内容时间、物化复制时间和受管租约；续租不能证明内容重新生成。浏览器渲染与人工接受未验证。

20:40:37 CST 通过安装版 `projection-republisher.py --status` 只读得到新 revision `000ebf533226…`：`generated_at=12:40:32Z`、`fresh_until=12:50:32Z`，状态 `fresh`。同刻按 LaunchAgent 声明的目标 state root 与 materializer 默认 source root 运行安装版 materializer `--check`，返回 0 并读取该新 revision，仍显示 Brief 数据时间 `2026-11-05T14:59:43Z`。20:41:06 CST 对真实目标副本只读回看，它仍指向 `038705987556…`、`copied_at=12:18:23Z`；未运行写入模式。只读回执分别是仓外 `fib02-native-readonly-checks-20261106T1240Z.json` 和 `fib02-materialized-copy-live-20261106T1241Z.json`，权限 `0600`。这一轮自然续租再次只推进租约；check 成功不代表目标副本已更新。

### FIB-02/03 原生物化与 fullrefresh 续核（2026-11-06 20:52 CST）

20:48:23 CST，既有 `com.omostation.agent-brief-materialize` LaunchAgent 的自然 1800 秒周期写出目标副本，日志记录来源 revision `000ebf533226…`、`copied_at=12:48:23.426893Z`；本轮没有调用写入模式。对目标文件调用安装版 materializer 的同一 `load_source` / `build_payload` 逻辑，并将只会变化的 `copied_at` 固定为目标记录值后，目标内容与当时来源 revision 完全相符。该比对证明这份副本符合物化器产物合同，不替代浏览器或下游消费验收。

随后投影自然续到 revision `12656bfde37d…`（`generated_at=12:50:32Z`，截至 20:52 仍为 `fresh`）；所以目标副本此刻落后一版，但在物化发生时复制的是当时有效的 revision。其 `data_generated_at` 仍为 `2026-11-05T14:59:43Z`，较 20:52:26 CST 采样早约 21 小时 53 分；`data_observed_at` 为空，实际观测时刻不可判。续租与物化没有改变这项生成时间。环境变量向下游子进程的影响以及独立 Dashboard 读面仍未证明，复制时钟总项继续 `HOLD / UNCONFIGURED`。私有只读回执 `fib02-fib03-natural-recheck-20261106T1251Z.json`（`0600`）记录了文件、来源 revision、合同对比与当前状态。

20:52:26 CST 再查 fullrefresh 父 PID `63786` 与其 collector 子 PID `63907`，累计运行 46:29／46:25，二者仍存活；日志 mtime 仍停在 20:06:01 CST `checkout_synced`，没有 collector 终态或 `publish_ok`。距源码配置的一小时 collector timeout 约还有 14 分钟。当前仍只可记为“超过典型时长、未到配置 timeout、缺终态回执”；没有停止、重启或并发启动。另一个长期 `panorama-collect.py` PID `63686` 继续与本周期分开，不作为本周期完成证据。

20:53 CST 按只读页面验收再次调用 `cua.getState()`，工具返回 `The browser access host is unavailable`，浏览器与原生应用列表均为空。此为自动化宿主不可用，未获得页面渲染证据；不将其解释为 Dashboard 服务故障，也不以 API 或产物摘要替代浏览器验收。

20:57:43 CST 对同一 collector 做 1 秒只读栈采样，800 个采样栈均停在系统 `open()` 调用。原始 sample 报告已保存于仓外 `fib03-fullrefresh-sample-20261106T125743Z.txt`（权限 `0600`）。该采样没有给出正在打开的路径，不能归因到某一文件或存储，也不足以单独判为挂死。

20:59 CST 使用隔离、仅允许 `localhost` 与 `127.0.0.1` 的 `agent-browser` 只读打开本机 Dashboard。页面标题“织星 · 体系全景”、主标题及主要导航均正常渲染；截图已保存在仓外权限 `0600` 的 `dashboard-render-20261106T1258Z.png`，结构化摘要为 `fib02-dashboard-browser-render-20261106T1259Z.json`。页面同时明确显示来源快照过期、`NO_DATA` 与顶部关键问题提示；因此浏览器渲染已验证，但来源新鲜度、功能交互和人类接受仍未验证。此前 CUA 宿主不可用的结论仍成立，备用浏览器路径完成了实际页面渲染检查。

21:03:03 CST 再查 fullrefresh 父 PID `63786` 与 collector 子 PID `63907`，累计 57:06／57:02，仍处于睡眠态；日志仍停在 20:06:01 CST 的 `checkout_synced`，没有终态。相邻只读检查中 `lsof -nP -a -p 63907 -i` 与 `pgrep -P 63907` 均无输出；私有进程回执 `fib03-fullrefresh-process-recheck-20261106T1303Z.json`（`0600`）保存了退出码和读数。距 collector 的 3600 秒配置 timeout 约 2 分 58 秒；没有干预、重启或另起任务。

21:06:16 CST，父 PID `63786`、collector PID `63907` 以及此前独立观察的 `panorama-collect.py` PID `63686` 均已不在进程表；launchd list 也没有该 label。fullrefresh 日志仍停在 20:06:01 CST，未记录 collector 终态或 `publish_ok`。plist 文件仍存在，当前 mtime 为 2026-10-28 16:18:36 CST；`launchctl print` 返回 `Reentrancy avoided`，统一日志查询因 logd 连接失败不可用，无法查明退出原因、退出码或信号来源。此时投影状态为 fresh revision `7f86df5f1a5a…`，它与这次 fullrefresh 的因果关系没有建立。裁决为 `ENDED_UNJUDGEABLE`，未重启、清理锁或另起任务；私有回执 `fib03-fullrefresh-terminal-reconcile-20261106T130616Z.json`（`0600`）记录了终态核对和不可用证据源。

21:15 CST 的只读复查显示，republisher 当前 revision `7f86df5f1a5a…` 的租约已于 21:10:32 到期，状态为 `stale`（采样时已过期约 4 分 46 秒）；republisher 日志最后一条仍是 21:00:32 的 `renewed`。Agent Brief 目标副本仍由 20:48:23 的自然物化产生，`provenance.revision_id=000ebf533226…`、`provenance.copied_at=12:48:23Z`，`generated_at=2026-11-05T14:59:43Z`。因此自然复制链此前确实成功，但目前没有新续租或新副本；数据本身也仍旧。各 LaunchAgent plist 仍在磁盘，`launchctl print` 对三个 label 均返回 `Reentrancy avoided`，`pgrep` 也因 sysmond 不可用而无法读取进程表，不能据此断言服务已卸载或推定停更原因。未运行任何写入模式、未重启服务；权限 `0600` 的私有回执为 `fib02-republisher-stale-20261106T131518Z.json`。

21:18:44 CST 越过上次物化后约 30 分钟的预期自然周期，再查目标文件与日志时，仍只有 20:48:23 的物化记录；21:18:58 CST 的只读回执确认副本 mtime 与 `copied_at` 未变、投影仍为 `stale`，`ps` 当前未列出三个相关入口进程。该读数证明本次观察窗口内没有新续租或物化，不证明 LaunchAgent 已卸载或停更原因。未调用写入入口；回执 `fib02-natural-cycle-recheck-20261106T131858Z.json` 权限 `0600`。

21:24 CST 通过 Workspace 的只读 `agent-workflow observe --json` 与 `show-run` 复核正式执行面：仍为 `ok=false / escalate`，405 条运行、7 个过期路径锁；`BET-Y2Q4-T10-282` 与 `BET-Y2Q4-T10-285` 两条 11 月 4 日运行记录仍标 `active`，各自缺失 `project.lock.yaml` 和 `root-gate.lock.yaml`。观察器把它们标为 stale run，但状态记录仍 active，不能由此推定原 owner 已结束。权限 `0600` 的回执 `omo-broker-recheck-20261106T132404Z.json` 保存状态和逐条读回。本轮未运行 `prune-locks`、未关闭或接管运行、未写 Ledger；正式 OMO 变更仍受 Broker 全局观察器阻断。

### 2026-11-06 只读续核（22:40 CST）

MBP 本地核对当前 Dashboard release symlink 指向 `17afa5408a01…`；只读调用该 release 自带的 `managed_release_identity` 返回 PASS，code OID、tree、bundle 和 manifest 身份均有效。LaunchAgent plist 仍声明从 `current/live_server.py` 启动、`RunAtLoad=true`、`KeepAlive=true`，端口为 `43191`。但本机 `127.0.0.1:43191` TCP 连接被拒绝，HTTP `/health` 无响应；只能判定测量时本地服务端点不可达。

以 `launchctl print` 读取该服务及一次不带 `-k` 的原生 `launchctl kickstart` 均返回 `141: Reentrancy avoided`。`pgrep` 因 `sysmond service not found` 无法读取进程表，统一日志查询因无法连接 `logd` 失败；启动日志最后修改于 2026-11-05 17:33 CST，早于本次测量；该历史日志不能据以归因当前有效 release `17afa540…` 的服务不可达原因。因此当前 launchd 注册／进程状态及本次服务不可达原因均为 `UNJUDGEABLE`。没有强制终止、手工启动、改 plist 或修改 release。

同一时刻 `current-revision.json` 指向 revision `7f86df5f…`，其 manifest 摘要相符，三份 artifact 摘要均相符；manifest `generated_at=21:00:32 CST`、`fresh_until=21:10:32 CST`，截至 22:40 已过期。Agent Brief 目标副本仍指向较早的 `000ebf533226…`，`copied_at=20:48:23 CST`，其中 `data_generated_at=2026-11-05 22:59:43 CST`。对应 fullrefresh、republisher、materialize 日志最后修改时间分别为 20:06、21:00、20:48 CST；这些文件时间只说明观测窗口内未见新日志，不单独证明调度器状态或停更原因。仓外只读回执 `dashboard/20261106T144003Z-eb903f23f5e9.json` 权限 `0600`，记录逐项摘要与命令结果。

本次非强制 kickstart 未能恢复服务，下一步需在 launchd 可正常响应的授权会话中重新核实服务注册状态及启动原因，再决定是否通过原生 plist 恢复；在此之前不改用手工 server 进程。Dashboard 页面此前的渲染证据仍有效于当时，但不能代表当前服务可用。正式 OMO Broker 状态本轮未重查，21:24 的 `escalate` 仅保留为最近一次观察，不表述为当前读数。

### 2026-11-06 23:38 CST 只读续核：Dashboard 健康端点

本机对 `http://127.0.0.1:43191/health` 发起只读 GET，连接立即被拒绝（curl exit 7，HTTP 状态 000）。`pgrep` 返回 `sysmon request failed; Cannot get process list`，因此进程表不可读。`launchctl list` 仅按若干 OMO 作业名筛选且没有匹配行；它没有直接查询 Dashboard label，也不足以证明服务未注册。故本次只确认 Dashboard 本地健康端点不可达，注册状态、进程状态和原因仍不可判。没有重启服务、改 plist、手工启动或修改 release。私有回执 `dashboard/20261106T1534Z-dashboard-health-recheck.json`（权限 `0600`）。

此前 22:40 的受管 release 身份 PASS 与本次健康端点拒绝可以同时成立：发布树身份正确不代表服务当前可达。下一步应在 `launchctl`/`sysmond` 可正常读取的登录会话中，沿原生 LaunchAgent 查询服务注册与最近启动结果；拿到原因前不改启动路径。

23:39 CST 另按 plist 中的准确 label `com.omostation.zhixing-dashboard` 执行只读 `launchctl print gui/501/com.omostation.zhixing-dashboard`，返回 `141: Reentrancy avoided`。这确认本轮连直接查询也受 launchd 查询环境阻断；不能据此判服务已加载或已卸载。回执 `dashboard/20261106T1539Z-launchd-label-readonly.json`（权限 `0600`）。

## 尚未完成

| 项目 | 当前证据与后续条件 |
|---|---|
| 浏览器 | CUA 宿主不可用；20:59 经隔离 agent-browser 实测本机 Dashboard 页面渲染。页面显示来源快照过期、`NO_DATA` 与关键问题提示；23:38 本地健康端点连接仍被拒绝，23:39 准确 launchd label 查询返回 `Reentrancy avoided`。当前页面服务、launchd/进程状态、来源新鲜度、功能交互和人类接受未验证 |
| 复制时钟 | 22:40 本地 revision `7f86df5f…` 的租约已过期，Agent Brief 副本仍指向较早 revision，内容时间停在 2026-11-05；23:38 HTTP 读面仍不可达，launchd/进程状态与停更原因不可判，环境变量传递及 Dashboard 消费读面未证明，继续 HOLD |
| 大小合同 | Reader 64 MiB 与 HTTP/测试 32 MiB 的两项既有失败未修；32 MiB 收敛提案已准备，当前样本均在界内，但新增源码范围尚未准入 |
| 正式交付 | 本阶段无新增 commit、push 或 merge；没有把 BET 记为 complete，也没有接管他人 claim。OMO Observer 最近读数是 21:24 `escalate`；两条 stale `active` run 缺全局锁，22:40 本轮未重查、未清理或关闭 |

## 阶段复盘与下一批顺序

1. 不可变发布树不得原地修补。修复从真实 Git 来源经原生发布向前推进，每阶段保留可验证健康回退点。
2. 源码、夹具、注册、稳定进程、自然生产、摘要绑定、API、浏览器和人类接受分别记录。任何一层通过都不自动补齐其他层。
3. 恢复原生唯一 writer，再观察自然周期；同步健康与聚合文件时间均不能证明逐对象观测新鲜。
4. 先完成 Fleet 的持续生产证据、浏览器和复制时钟缺口；大小合同走合法新范围后实施。FIB-03 只读补证可并行，生产清单和状态根继续由原系统维护。

完整私有复盘见该运行号下 `PHASE4_RETROSPECTIVE.md`；公开文档仅保留必要版本与证据索引，不复制秘密、完整环境或现场日志。

### Splash 受管 adapter 契约续核（2026-11-06 23:54 CST）

只读检查当前 OMLXC 源码后，前述“使用现有受支持 adapter/protocol”仍是待验证条件：LM Studio adapter 的 chat 走 `/v1/chat/completions`，但模型发现还依赖其专有 `/api/v1/models`；其 composition 分支没有向它传入 `credential_ref`。oMLX adapter 支持 Keychain Bearer，但发现阶段要求 `/api/status` 的 oMLX 版本合同，并读取 `/v1/models/status`。已测 Splash 只证明 `/health`、`/v1/models` 和先前 Tailnet 短推理可用，未证明满足任一完整原生管理面。故当前不能把 Splash 伪装成 LM Studio 或 oMLX 后端；后续应在 OMLXC 原生准入恢复后，由 owner 选定通用 OpenAI-compatible 或 Splash 专用 adapter，并通过合同测试验证 Keychain 注入、模型目录、chat/stream、错误语义及无未支持端点调用，再配置独立 backend/placement。

依据是 OMLXC detached dirty checkout 的只读源码；相关 checkout 有既存未提交改动，本轮没有修改、切换或清理它。Workspace Broker gate 仍是前置阻断，本轮没有创建 claim/start、接管运行或改发布状态。源码级契约分析不等于 live Splash endpoint 的完整兼容性实测；匿名推理风险仍以本文件前述现场证据为准。

## 2026-11-07 00:22 CST 只读续核：身份上下文、Dashboard 与原生门禁

本次在 MBP 仓库宿主重新读取身份及两个独立状态面。当前进程 UID 为 501，但 `id -un` 返回字面值 `501`，按 UID 与名称查询 `dscacheutil` 均无结果；`dscl . -read /Users/xiamingxing` 返回 `eServerError`，`launchctl print gui/501` 返回 `141: Reentrancy avoided`。不能把该环境当作正常登录用户会话，也不能据此执行 LaunchAgent 控制操作。Dashboard `127.0.0.1:43191/health` 的 curl 退出 7，TCP 探测为 connection refused；因此只确认本次端点不可达，服务注册、进程状态和原因仍不可判。

Workspace `agent-workflow status --json` 在本次复核仍返回 `ok=false`、exit 1；两条 2026-11-04 的 run 仍标记 `active`，观察器摘要为 7 个 stale locks、0 个 live locks。当前回执没有重新核实这两条记录的 owner 或意图；没有清锁、关闭、接管或重试。结构化回执见 `.omo/evidence/phase4-live-recheck-20261107T0022Z.json`（权限 `0600`）。

本次续核没有改变上一节的 adapter、部署或发布裁决。可以继续做的工作限于本仓只读复核、计划与证据整理；需要原生 OMO claim/start 的跨仓实现仍须等待 Broker gate 恢复，需要 Dashboard/LaunchAgent 控制的现场核验仍须等待正常登录用户上下文。恢复条件满足后，先重读两条 run 的 owner/lock 状态与目标服务当前状态，再从原生入口继续；不得把历史 `active` 直接当作可接管许可。

### 2026-11-07 00:44 CST 只读续核：MBP 清单与原生 Broker

MBP `mini_inventory.sh` 读到 LaunchAgents 目录顶层 97 个 plist、其中 `com.local.*` 26 个。`runtime_snapshot_audit.py --json --no-ssh` 记录 MBP 快照的旧值为 96/25，判定总量、`com.local.*` 数量和名称集合为 `DRIFT`；3 个 fleet-ops plist 数量为 `INTACT`。crontab 各字段因当前 UID 501 未映射到 passwd 用户而为 `UNJUDGEABLE`，不能用本轮部分读数刷新统一测量时间的整机快照。`ssh -G` 同样因 `No user exists for uid 501` 在本地解析阶段失败，没有对远端别名发起连接；`systemsetup -getremotelogin` 要求管理员权限。故本轮不判断 Remote Login、远端连通性或 LaunchAgent 实际加载状态。

Workspace 原生 `agent-workflow status --json` 仍为 `ok=false`、exit 1；紧接只读 `observe --json` 得 `decision=escalate`、7 个 expired locks，并将 `20261104T092627Z-project-code-change-356e143c` 与 `20261104T115230Z-project-code-change-d825f60f` 两条 active run 都报告为缺少 project/root-gate 锁。未清理锁、关闭或接管 run、创建 claim/start 或修改 Workspace。跨仓实施仍不可进入；待 owner/Broker 对两条 run 作正式处置并令原生观察器通过后，再重新读状态和 claim 前置。

本次状态读数来自 `scripts/mini_inventory.sh`、`scripts/runtime_snapshot_audit.py --json --no-ssh` 及 Workspace 原生 status/observe；脱敏结构化回执 `.omo/evidence/mbp-runtime-recheck-20261106T164348Z.json`（权限 `0600`）保存精确时刻与读数。详细判定见[施工总账](../../../tasks/PROGRESS.md)的 2026-11-07 00:44 CST 记录。读取失败与清单漂移均保留，不以零或健康替代。

### 2026-11-07 00:53 CST 原生 run 责任复核

对两条仍 active 的 run 只读执行 `show-run --json`。T10-282 run 的 actor 是 `xiamingxing`，目标是 spine `repo_root` seam 与验收尺；T10-285 run 的 actor 是 `claude-lead`，目标是 Agora health/端口接线，工作包带 `human_gate=true`、R2 和人工 PR 审批条件。它们的 `updated_at` 仍停留在 2026-11-04。当前 Workspace `HEAD...origin/main` 为 `0/40`，路径限定 `git status` 仅报告 `projects/agora` 子模块有改动；observe 仍报告 7 个 expired locks、两条 run 缺全局锁。状态不证明 owner 意图或任务已完成，本轮没有读取/修改 Agora 子模块内容、接手 run、清锁或关单。责任、来源和后续条件详见[施工总账](../../../tasks/PROGRESS.md)对应时间记录。

### 2026-11-07 00:58 CST FIB-02/FIB-03 只读续核

本机 `/health` GET 连接拒绝（curl exit 7 / HTTP 000）；准确 Dashboard LaunchAgent 查询仍返回 `141: Reentrancy avoided`，进程列表因 `sysmond` 不可用而无法读取。只证明该次测量时端点不可达，服务是否注册、进程是否运行及其原因仍不可判。

只读取四个现有 plist 指向的日志文件元信息，观测到 fullrefresh、republisher、materialize 的最后 mtime 分别为 `2026-11-06T12:06:01Z`、`13:00:32Z`、`12:48:23Z`；Dashboard 日志为 `2026-11-05T09:33:11Z`。prod brief 的白名单字段显示 revision `000ebf533226`、复制时间 `2026-11-06T12:48:23.426893Z`、内容生成时间 `2026-11-05T14:59:43Z`、`data_observed_at=null`。故本次观测窗口没有新的已见日志或 brief 物化证据，不能由文件 mtime 推断 writer 停止或原因。未运行 producer、未发推理请求、未写生产状态、未重启服务。

脱敏结构化回执 `.omo/evidence/fib02-fib03-live-recheck-20261106T165816Z.json` 权限 `0600`，记录该会话的有限读数与时间精度。详细判定见[施工总账](../../../tasks/PROGRESS.md)的 2026-11-07 00:58 CST 记录；没有复制原始 stdout/stderr 内容。

### 2026-11-07 01:07 CST C09 知识与记忆链只读续核

MBP 上 `memory_layer_probe.py --mode all --json` 于 `2026-11-06T17:04:42Z` 只读完成。inventory 列出 61 个已读条目、4 个缺失、5 个不可解析条目（可判定分母 65；不可解析项不折成缺失）；fuel 报 3 处索引声明、1 处可读、1 处未解析，整体为 `HAS_INDEXED_DOCUMENTS`，但文档数没有取得可用数值。ingest 为 `UNREADABLE`，敏感域覆盖和暴露量因此不可判。recall 为 `LIVE_ONLY_UNDER_OVERRIDE`，仅说明有覆盖环境下的真实召回证据，不能当作默认环境可用。

随后单独复核 entries 模式：4 个后端均为 `READ` / `HAS_FUEL`，合计 4/4 有内容；MCP 注册计数为 0/4，结果 `PARTIAL`。这意味着本机存在可读资料，不等于它们已接入统一召回入口。当前索引观测不提供默认调用链、`data_class` 权限过滤或遗忘行为的通过证据。

脱敏回执 `.omo/evidence/c09-memory-chain-readonly-20261106T170612Z.json` 权限 `0600`。未输出或复制资料正文、路径、记忆条目内容；没有写记忆、变更索引/配置或调用模型服务。下一步先在具备正常本机身份映射的会话中复核 ingest 的不可读原因，再沿原项目现有 MOS 入口核对默认环境注册与权限过滤；原生 OMO/Broker 准入恢复前，不跨仓接线或更改服务。

01:10 CST 对 ingest 做了单模式复核：注册表读取仍未成功，域清单无可判读数，`unit_exposed=null`。探针没有给出底层读取状态码，因此不能归因为“文件缺失”或“权限拒绝”；`UNREADABLE` 与零域严格分开。复核结果并入同一脱敏回执。

### 2026-11-07 01:14 CST C04 身份与凭据清单结构只读盘点

对本仓 `config/assets.json`、`config/machine-anchors.json` 与 fleet-ops 的 `inventory/hosts.toml` 只读解析字段名、条目数和更新标记，不读取或输出端点、账号、SSH 字段值或秘密。assets 记录 29 个资源条目及 `role`/`allowed_actions`；machine anchors 记录 17 个物理身份锚点；fleet-ops 文件包含 29 个主机对象，含 SSH 主体/密钥字段名。前两份没有显式 principal/credential/secret/certificate 引用字段；fleet 清单没有 owner/principal/授权/凭据引用字段。

这只能证明三份资源清单不构成完整身份、凭据签发与撤销账；不能据此推定 Vault、Keychain、云 IAM 或其他原权威系统不存在。C04 的下一步是逐项沿现有服务解析身份源、秘密保管引用、准入实施点和撤销路径，并由原 owner 裁决；不新建秘密库或审批系统。私有结构回执 `.omo/evidence/c04-identity-inventory-shape-20261106T171426Z.json` 权限 `0600`。

### 2026-11-07 01:17 CST 原生准入与本机执行上下文复核

本机仍为 MBP、UID 501，但 `id -un` 输出 `501`；Dashboard `127.0.0.1:43191/health` 返回 curl exit 7 / HTTP 000，准确 LaunchAgent 查询返回 `141: Reentrancy avoided`。因此用户会话和服务现场仍不能用来做 LaunchAgent 控制或功能验收。

Workspace 原生 `agent-workflow` 以仓库登记的 Python 3.13 读取：`status` exit 1、`ok=false`、7 个 stale/expired locks、0 个 live locks；`observe` 为 `escalate`，指出 7 个 expired path locks。两条 2026-11-04 run 仍列为 `active`。system `python3` 3.9 因缺 `datetime.UTC` 无法加载该 CLI，改用 3.13 后才取得上述读数。Workspace `main` 相对本地 `origin/main` 为 behind 40 / ahead 0；本轮未 fetch、未读写 Agora 子模块、未接管或清理任何锁/run。

脱敏状态回执 `.omo/evidence/phase4-prerequisite-recheck-20261106T171714Z.json` 权限 `0600`。原生 claim/start 和跨仓实现仍不具备当前前置；本仓继续限于独立只读证据、分类规划及审阅。

### 2026-11-07 01:26 CST U09 中心分类与现有模型一致性修订

对照当前 Workspace 检出（`main` @ `0b67fac45451`，落后本地 `origin/main` 40）中的 OS operating pattern、道法术器和生成项目层索引，以及本仓 CENTERS/AUTHORITY/SEQUENCING。引用文件均未在 Workspace 工作树中修改，ARCHITECTURE 与注册表摘要与 S07/S08 的既有记录一致；结论仅限这个落后 40 个提交的检出。

审计确认槽位挂接表此前只显式覆盖 12/15 中心，遗漏 C01/C10/C11，并将 C08/C15 合并映射 J/O。已在本仓 SEQUENCING 补齐跨层能力说明：C01/C10/C11 不独占 SFOP 槽，具体组件仍依原枚举登记；C08 仅投影/关联观测，C15 对应结果面。仍由原系统保有事实写入、正式工作和人类决策权。

现有模型规定单一 S 槽由 COMP-WS-omo 占据，中心目录未注册新项目、BOS URI、本体类型或 dispatcher；本次未发现与单 dispatcher/既有本体规则冲突。尚未形成十五中心与七域的一对一矩阵，因两者是不同分类坐标，不推定已完成逐格覆盖；后续只在需要时做引用式映射，不新增域台账。Architecture agent 的只读基线分析、修订后 reviewer 首轮 `ITERATE` 及补链后的最终 `CLEAR` 均记录在 `.omo/evidence/u09-model-alignment-review.json`（权限 `0600`）。首轮只指出缺少审计产物引用，映射内容已通过；补入引用后复审 `CLEAR`。Workspace 和生成文件均未修改。

01:32 CST 重新读取原生 Workflow status/observe，仍为 `ok=false`、2 条 active run、7 个 stale/expired locks、0 个 live lock，裁决 `escalate`；未清锁、关闭/接管 run 或启动 claim。脱敏回执 `.omo/evidence/omo-native-readonly-status-20261106T173245Z.json` 权限 `0600`。

### 2026-11-07 03:34 CST · Workspace 原生准入只读刷新

在 Workspace 主工作区按其 AGENTS 只运行 `agent-workflow status --json` 与 `observe --json`。采样时该检出仍在 `main`、落后本地 `origin/main` 40 个提交，工作树有 28 项变更；status exit 1、`ok=false`，2 条 active run、7 个 stale 锁、0 个 live 锁；observe exit 1、`ok=false`、裁决 `escalate`、9 项 findings。只保存脱敏计数，不记录活动 run 或锁的标识/路径。

该快照说明当前没有通过原生准入启动新跨仓交付的证据；不等于这些活动 run 已结束，也不授权清理锁或修改主工作区。本轮未 fetch、未读取或改写活动 run 内容、未启动 claim/start、未清锁/接管，也未执行目标仓变更。脱敏回执 `.omo/evidence/omo-native-prerequisite-refresh-20261106T193416Z.json`（`0600`）。该状态仅代表本次观测时点，之后须重新读取。

脱敏汇总和本节由独立 reviewer 做内部一致性复核 `[CLEAR]`；复核范围为文档、回执字段、时点换算和未越权表述，不代替原命令输出。原始命令结果仍以本轮 MBP 只读调用为一手证据。

03:43 CST 再次执行同一只读 `status --json` / `observe --json`，结果未变：2 条 active run、7 个 stale 锁、0 个 live 锁；observe `escalate`、9 项 findings。回执 `.omo/evidence/omo-native-prerequisite-refresh-20261106T194321Z.json`（`0600`）。仍未 fetch、claim/start、清锁、接管或修改 Workspace。

### 2026-11-07 C08 聚合器本机范围修订

后续代码审阅确认 `daily_readings.py --only runtime_snapshot_audit` 会透传 registry 参数。已将该条目登记为 `--json --no-ssh`，并在合同测试中锁定；所以本节采样时“registry 仅传 `--json`”是当时状态，不再代表当前代码。`AGENTS.md` 的静态与执行测试数已同步为 43。代码与测试审阅为 CLEAR/APPROVE，`tests.test_daily_readings` 和声明计数合同通过。

这只收口了本机聚合时的 SSH 行为，没有创建或启用调度。97 个 plist 与 crontab 的历史采样不证明此刻的机器调度状态；调度仍为 `UNJUDGEABLE`。完整聚合器未运行，避免写入读数包。

### 2026-11-07 01:21 CST C08 本机观测包来源续核

在 MBP 直接运行 `runtime_snapshot_audit.py --json --no-ssh`。当前 provenance 为 `2026-11-06T17:21:24Z`；脚本对账的本机快照自身测量时间为 `2026-11-06T11:44:25Z`，相差约 5 小时 37 分。9 项行级对账中，LaunchAgent 3 项 `DRIFT`、1 项 `INTACT`，crontab 5 项 `UNJUDGEABLE`，总裁决 `DRIFT`。本机用户名仍未解析，所以 cron 未判定；没有 SSH 读数。

路径选择也需要记录：`daily_readings.py` 登记的 runtime snapshot 参数仅含 `--json`，而该审计默认启用 SSH；因此本轮为保持本机范围直接传 `--no-ssh`，没有运行聚合器。只读盘点 97 个本机 plist 未发现 `daily_readings.py` 引用；观测 sweep wrapper 存在但不调用该聚合器；`crontab -l` 返回 exit 1。故聚合器的机器级调度状态仍 `UNJUDGEABLE`，不判已调度或未调度。C08 目前能给出单机带时间和状态语义的局部读数，但三链之间的时钟可比性、统一关联键、告警责任和保留策略仍未验证。脱敏回执 `.omo/evidence/c08-runtime-observation-check-20261106T172124Z.json` 权限 `0600`；没有输出 host 清单、路径或 SSH alias。

#### C04 既有秘密登记册字段覆盖补证（2026-11-07 01:47 CST）

只读检查 `~/local-ops/config/secrets/registry.yaml` 的键结构，不读字段值或执行扫描器。该文件存在、权限 `0600`，共 33 条；`id/provider/ref/source` 各 33 条，`fingerprints` 31 条，`rotate_url` 27 条，`last_rotated` 22 条，`consumers` 8 条，`allowed_locations` 25 条，`present` 6 条，`exposed` 10 条。字段覆盖只反映登记结构，不证明登记值当前有效、授权生效或实际已轮换/撤销。`local-ops/README.md`（HEAD `052239b`）将 `secretctl` 与 `config/secrets/` 声明为本地密钥管理面，包含登记、Keychain 读写、模板与轮换引导；本轮未核 registry 治理 owner、所有写者或主体授权关系，故登记册仍是候选来源，不能定为 C04 权威 SSOT。与资产、人员/Agent 主体、准入点及撤销证据的关联仍未闭合。脱敏回执 `.omo/evidence/c04-secrets-registry-shape-20261106T174751Z.json` 权限 `0600`。

### 2026-11-07 03:56 CST C08 首个端到端证明切片退出门

覆盖审阅确认当前最大落差是“中心/合同已分类”与“一次真实服务交付可追溯”之间仍没有被验收的纵向切片。已把 S-B“开发并交付应用”设为 FIB-05 唯一首个证明场景：只选原 owner 已授权的现有服务实例和普通非敏感工作项，逐段引用授权、源码 commit、原生作业 ID、制品摘要、目标环境、安装/启动实例、观测回执和责任主体接受记录；不新建服务、dispatcher、身份、跨域通路或业务 schema。

关联只认来源签发的共同 ID 或显式父子引用。时间相邻、mtime、hostname 或 revision 前缀不能补造因果；无共同键保留 `UNLINKED`。C08 只读呈现，并在授权或数据分类不足时拒绝展示/标不可判。一个切片取得真实回执、浏览器/API 对照与业务责任主体接受后，FIB-05 才进入待独立验证；随后由独立 verifier 检查来源链和边界，原生 owner/任务台账决定正式状态。这一单切片不代表其它域或权限视角已打通。

本轮只修订本仓 FIB-05 验收条件和 S-B 交叉引用，未执行真实作业、跨仓修改、发布或生产读写。Workspace 原生准入最近快照仍为 03:43 CST `escalate`（2 active、7 stale locks、0 live locks）；它不证明活动 run 终止，也不允许接管或清理。后续实际切片仍须在原生准入恢复并由 owner 选定实例后进行。

### 2026-11-07 04:19 CST C08 MBP 运行快照再次只读对账

在已确认的 MBP 宿主上，先运行只读 `mini_inventory.sh`，再运行 `runtime_snapshot_audit.py --json --no-ssh`。时间分别记录为 inventory 启动 `2026-11-06T20:19:22Z` 与 audit provenance `2026-11-06T20:19:22Z`；机器用户名解析仍返回数字 UID `501`。顶层 LaunchAgent plist 97 个、`com.local.*` 26 个；31 个 SSH 别名全部在本机配置预检阶段失败，按脚本分支没有发起远端命令。磁盘、Remote Login 与 crontab 仍不可判。

快照审计对账 9 行：LaunchAgent 总数、`com.local.*` 数量与名称 3 行 `DRIFT`，`com.fleetops.*` 1 行 `INTACT`；crontab 5 行 `UNJUDGEABLE`；总裁决 `DRIFT`。本机快照的自报测量时间仍为 `2026-11-06T11:44:25Z`，本次审计时间在 provenance，不能把两者混成一次测量。脱敏回执 `.omo/evidence/c08-mbp-runtime-reread-20261106T201922Z.json`，权限 `0600`。

该读数与之前 MBP 采样一致，证明旧快照对当前可读 LaunchAgent 文件清单仍有漂移；并未取得足以刷新全字段同一时刻快照的 cron、磁盘、Remote Login 或跨机数据。未刷新 `config/runtime-snapshot.json`，未运行写入读数包的聚合器，未改启动项/系统配置，没有远端访问或服务控制。C08 的调度持续性、跨来源共同关联键与 Node→Service→Data→Outcome 真实链仍未验收。

### 2026-11-07 05:49 CST C03 / WISP 诊断语义复盘

本仓只读修改和独立复审发现并修正了 C03 的两类本地判据问题：MBP NAT 诊断此前会把接口存在误报为 NAT 可用；WISP preflight 曾把 ICMP 无响应推成离线，并把任意防火墙 `OUT` 规则和近期备份文件提升为放行/回滚证明。当前脚本分别检查活动 NAT 规则与接口/转发前置；WISP 中未知读取状态阻断，`policy_out=DROP` 不因规则存在而 PASS，备份候选及快照存储返回读数不宣称完整或可恢复。exit 0 只代表本轮阻断检查未报 FAIL，不构成切换授权。

独立架构复审对上述假绿逐项 `[CLEAR]`。`bash -n`、`git diff --check`、`scripts/project_check.py`（61 项）及 `plan_coverage_probe.py --json` 通过（`drifted=false`、缺失引用 0、action/actions/metrics 均 `CONSISTENT`、指标锚点连接 26、过度声明 0）。本轮未运行 WISP preflight、ping、SSH、远端命令或任何网络变更。结果只收敛本机诊断与文档口径；单位网远端路由/防火墙/出口和 VM 实际数据面仍未核，真实出口切换仍须单独授权。

复盘结论：C03 文档与静态诊断语义已修复，但现场端到端验收为 `UNPROVEN`，不将此阶段记作网络切换完成。待恢复正常 MBP 用户身份映射并确认设备/目标网络及既有 SSH 指纹后，先由责任人批准一次主动只读 preflight；配置步骤仍需独立授权，再按原 WISP 方案逐段验收。

### 2026-11-07 05:55 CST C08 本机盘点错误语义与 SSH 信任边界

独立审阅 `mini_inventory.sh` 和 `runtime_snapshot_audit.py` 的既有改动时，发现 LaunchAgent 文件清单枚举失败可能被当作空清单；此外只读盘点 SSH 未显式禁止更新本机 host-key 数据，非零结果也过度归因于连接/认证。现已分别修正：枚举失败/目录缺失保留 `UNJUDGEABLE`，Python 端 `os.scandir` 失败返回 `None`；SSH 固定 `StrictHostKeyChecking=yes` 与 `UpdateHostkeys=no`，失败原因不判定。

hermetic 合同测试注入了 `find` 失败和 `os.scandir` 权限错误；90 项定向测试通过、1 项既有条件跳过，`project_check.py` 61 项通过。独立代码复审为 `[CLEAR / APPROVE]`，重复导入已清理。没有运行真实盘点、SSH/网络或 LaunchAgent 控制，因此不刷新运行快照，也不把这次代码验证算成本机全量盘点或远端可达性证明。

### 2026-11-07 家庭单位v3实施输入迭代

用户要求原架构思路不变，以新增家庭单位执行包3.0迭代目标和任务；随后明确双Studio已迁单位、新主机未到、家庭Mini/HA暂不迁移。当前续版入口为[整合规划](HOME_OFFICE_V3_INTEGRATION.md)与[29新任务/61旧候选对照](HOME_OFFICE_V3_TASK_CROSSWALK.md)。原FIB证据、运行状态与原生Broker准入保持各自权威；本次规划交付不改变其验收状态。

来源摘要与38项文件校验通过，29任务输入/产出/验收及无环依赖完整，原61候选覆盖无缺项，独立审阅CLEAR。Studio的搬迁说明为用户报告，后续只补迁后核验；新主机安装等待到货，家庭迁移执行延期。未连接现场、执行包工具、修改设备配置或部署。
