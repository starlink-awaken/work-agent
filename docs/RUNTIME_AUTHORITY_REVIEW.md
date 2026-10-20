# 运行权威与安装来源对账

观测窗口：2026-10-19 22:37–22:42 CST。范围仅mini、MBP、Studio、已知`local-ops/Workspace/dotfiles`相关源码与启动路径。没有修改目标、安装服务、调用旧采集器、读取环境值/令牌、打开任务数据库、运行测试、联网探活业务端点或连接单位网/HA。

本报告区分 **source（开发来源）、code（启动用代码）、install（安装副本）、state（运行态）、launch_source（启动配置）、writer（实际写入主体）、owner（维护权威）**。源码HEAD、安装目录存在、进程有PID与业务验收是不同证据。

## 1. 结论及暂缓项

1. 历史`fleet.yaml/fleet-watch/metrics`已经找到，位于`~/dotfiles/sharedconf/ClashConfig`；MBP才是当前已验证的周期采集主机。新`work-agent`采集器保持手动，**暂不安装新的每日全舰队LaunchAgent**，先按本报告对账旧台账与调度。
2. mini/MBP的fleet配置不一致：mini 13项含gcp，MBP 12项不含gcp；两者均把aly标为maintenance。旧fleet中的aly=down是维护语义，不能覆盖本轮SSH成功事实；本轮gcp连接超时也不能从MBP旧fleet名单中推断。
3. mini的`~/.local/bin/fleet-watch.sh`仍指向iCloud旧副本，内容与dotfiles版本不同；MBP指向dotfiles。尚无mini的fleet-watch/metrics当前周期执行或缓存证据。
4. AetherForge mini与MBP的**运行release SHA不同**，MBP开发源码与运行release也不同；不自动同步、deploy或restart。omlxc是非editable安装，源码HEAD不能冒充运行安装pin。
5. 正式OMO开发/安装/运行状态也未完全分离：MBP有独立安装根，但resident与agent-tick仍从Workspace启动，mini也存在Workspace ledger。谁拥有跨主机写权、哪些状态是投影/副本，仍为阻断项；不从本仓创建第二Writer。

## 2. 版本与根目录证据

以下是现场HEAD，不含远端fetch。dirty为`git status --porcelain --untracked-files=no`行数，仅说明tracked变更/子模块差异，不能据此判断变更由谁产生或是否合法。

| 主机 / 位置 | HEAD | tracked dirty行数 | 含义 |
|---|---|---:|---|
| mini `~/local-ops` | `463bddc0b53670d21cce93e43b273ebc8e9c80cd` | 0 | 运维源码，不等于全部安装脚本来源 |
| MBP `~/local-ops` | `b82878aeaadf7a3a3c2330a573e26f21d722c2b5` | 24 | 不与mini假定同版本 |
| mini `~/dotfiles` | `124b84a483d34da1cf84dfa4c9a393a247bca3fa` | 2803 | ClashConfig位于该Git根下；大量差异需单独治理，禁止reset/clean |
| MBP `~/dotfiles` | `f1e22939987ce92de585748f8b0349e1497fb455` | 1 | 旧fleet实际周期运行来源 |
| mini `~/Workspace` | `4602ddb91bc80b1d1881f25aeb9bcb60ea00b814` | 20 | 现有治理/观测源码，不能当纯静态副本 |
| MBP `~/Workspace` | `fdb106c9f0aeeaed419fcaf6d4378c062420014f` | 21 | 部分运行服务仍直接引用 |
| mini/MBP `~/Workspace/projects/omo` | `4810186e87b9234d4af721ea7679d7ff3ac0803c` | 各19 | editable OMO代码；HEAD不能涵盖全部当前工作树代码 |
| mini `~/Workspace/projects/aetherforge` | `7c1f00af182eb7ad9f46736c7dc9369f999624c0` | 0 | 开发源码 |
| MBP `~/Workspace/projects/aetherforge` | `e1b1693a1963b76b8f9b24829269a21e3ab37df3` | 5 | 开发源码，与运行release不同 |
| mini/MBP `~/Workspace/projects/omlxc` | `af4a4af823a51853a720f7353565b981711b1b86` | 各0 | 源码，不直接证明已装工具内容 |
| mini `~/.local/share/aetherforge-release` | `7c1f00af182eb7ad9f46736c7dc9369f999624c0` | 0 | gateway实际cwd |
| MBP `~/.local/share/aetherforge-release` | `7f8cac4f064a0b58b31b98ce752ca028d4552253` | 0 | gateway实际cwd |
| MBP `~/.local/opt/omostation` | `1b5f02cb35ef6bc27363bbaa9458b90c710f4157` | 0 | 安装根存在；不等于resident已经切换到此 |
| mini/MBP `~/.local/opt/omostation-publisher` | `46ae72a4b6d81e1567590febd25c0d9b4607bb33` | 各0 | 独立publisher安装根，不扩大为Broker权威 |
| mini/Studio `~/Project/work-agent` | `ededb1300e66113d8d06c2fa126517c8f07f7d88` | mini10 / Studio0 | Studio源仓与mini工作区；服务具体pin见后表 |
| MBP `~/Project/work-agent` | `561cac945e1aa7b4dcd2c0d72cb6686653881452` | 0 | 不当作本轮Studio运行版本 |

## 3. 旧fleet：运行权威已找回

### 来源、安装与writer

| 面 | mini | MBP |
|---|---|---|
| 声明式资产source | `~/.config/clash/repo/fleet.yaml` → `~/dotfiles/sharedconf/ClashConfig/fleet.yaml`，13项 | 同逻辑路径，12项；不含gcp |
| fleet配置SHA256 | `181d9e2f0f00664a6a4845fb2b34285ebd8dc72b9a42b8c39b1cc0bd220be165` | `7e4f2c75075f81af143602d79b694160f70e12c638bbc28e82ac07e1f132f85c` |
| watch安装入口 | `~/.local/bin/fleet-watch.sh` → `~/Library/Mobile Documents/com~apple~CloudDocs/SharedConf/ClashConfig/scripts/fleet-watch.sh` | `~/.local/bin/fleet-watch.sh` → `~/dotfiles/sharedconf/ClashConfig/scripts/fleet-watch.sh` |
| watch实际脚本SHA256 | `fc09a3fc53b0342909b07121b7d1f5178e8247eb4f92bb9a581c11adff59fcd8` | `5b88378c3a087f28f7850a97e37c366d135d321befbc39c7c763663384deb4ea` |
| metrics安装入口 | 同名`.sh`入口指iCloud SharedConf | 同名`.sh`入口指dotfiles |
| metrics脚本SHA256 | `2a376f2c20632fd2a7a113bec9777f2ada21d9de03616071fbc96454f96c9bc7` | 同hash |
| 周期launch_source | 相关crontab仅见clash-health半小时链；未见watch/metrics项目 | crontab：`41 * * * *` watch；`33 * * * *` metrics |
| state/cache | 本轮已查`~/.local/log/fleet-states`、`fleet-metrics`不存在 | `~/.local/log/fleet-states` mtime13:41:30Z，124B；`fleet-metrics` mtime14:33:16Z，198B |
| writer | 本轮UNKNOWN；文件安装存在不证明正在周期写 | watch写`fleet-states`；metrics写`fleet-metrics`；均追加`clash-health.log` |
| consumer | 已装相关菜单源码，当前缓存缺失 | `ClashConfig/swiftbar/proxy-fleet.30s.sh`读取上述缓存 |
| owner | `dotfiles/ClashConfig`维护权威；具体责任人UNKNOWN | 同左，MBP为本轮可证明的调度执行点 |

MBP当前缓存名单中aly=down（fleet maintenance=true），embp2014=down（optional=true），其他已登记项up；这只是该次旧采集语义，不对未采集目标补当前结论。mini fleet-watch安装脚本与dotfiles脚本不同，不能拿mini源码当已装代码；MBP已装/源码watch与metrics hash一致。`fleet-watch`无扩展名入口不存在是早期检查路径错误，正确入口带`.sh`。

**旧脚本边界差异**：watch源码会`StrictHostKeyChecking=accept-new`，SSH后做nc服务端口探测，状态变化调用本地通知与`clash-notify.sh`，并使用固定`/tmp/_fw_calls.sh`；metrics没有显式统一总超时或strict-hostkey，读取百分比后覆盖固定缓存。此次仅审阅，未执行；这些行为不符合本轮新collector的有限动作授权，不能为求回执直接复跑。

**新旧收敛建议**：旧fleet继续作为既有网络运维的声明/缓存来源，新23项注册表作为跨域资源索引与授权补充；不得在未对账前把两份表都称全舰队唯一SSOT。先在dotfiles治理流程核对gcp、aly维护窗口、Studio缺项、mini alias映射及实际cron主机，再决定由旧周期机制读取新只读事实还是迁移采集实现。迁移前并行比较回执，确认旧告警与菜单消费者兼容后才能另批切换；本轮不停旧job、不接新job、不写回旧缓存。

## 4. 模型fleet与资源fleet分别负责什么

`~/.config/menubar/parts/model-fleet-collect.sh`实际来自`~/dotfiles/menubar/parts/model-fleet-collect.sh`；mini/MBP脚本hash均为`c8c79c977da8248ddf6393d9f340fc6484a5fc71dff2d9bb01be586fcb4597bc`。

- source/owner：dotfiles菜单观测代码；物理引擎节点清单从`~/.config/omlxc/config.toml`的engine_policy读取，不在本仓重建。
- launch_source：`local-ops/config/omlxc-bar/omlxc.30s.sh`在缓存陈旧超过90秒时后台调用collector，collector探引擎/网关目录并读门面stats。它会读取凭据入口；本轮未调用或输出凭据。
- state/writer：collector单文件写`~/.local/log/model-fleet.json`（临时文件替换）；MBP mtime14:38:37Z，2426B。mini相同已查缓存与omlxc config均不存在，不能直接认定mini该链可运行。
- 与新采集器关系：模型目录/后端健康/门面统计归该链；本轮新脚本只读系统规格与空间，不接管模型路由或写该缓存。未来即使整合展示，也保留来源和不同过期时间，不把资源SSH成功当模型可用。

## 5. AetherForge网关

| 面 | mini | MBP |
|---|---|---|
| launch_source | `~/Library/LaunchAgents/com.aetherforge.gateway.plist` | 同label |
| code/install | `~/.local/bin/aetherforge-gw-guard`；实际进程cwd=`~/.local/share/aetherforge-release` | 同逻辑路径，但release SHA不同，见版本表 |
| executable | `~/Workspace/projects/aetherforge/.venv/bin/python` | 同逻辑路径 |
| observed PID / last exit | 1412 / 0 | 43114 / 0 |
| guard SHA256 | `b0aeee9da89f642f2cc20a42faf666515dc6af6107df86d3f7a38ac5fecd0228` | `001ca043635df9023bb5d775bc4cbe2d9772fb4afee560adea3ae49d18974c1a` |
| state | 日志路径`~/Library/Logs/aetherforge-gateway.log`；MetricsCollector源码默认`~/.aetherforge/metrics.jsonl`，本轮未验其存在/生效 | 同左；实际运行环境覆盖未读取，因此不声称全部state路径已解析 |
| writer/owner | 网关进程负责自己的服务日志/metrics；source owner为AetherForge项目governance-team，部署入口见local-ops `bin/aetherforge-gw-deploy` | 同左 |

source guard明确通过release源码目录构造PYTHONPATH，避免venv旧安装包遮蔽；实际cwd和解释器已从`ps -o comm`/`lsof -d cwd`核对。未读取进程环境或完整参数，因此仍不能证明所有导入模块与配置覆盖完全一致。版本差异需在AetherForge工作树/claim流程中复核预期release和兼容性，不为了表面一致直接部署。

## 6. omlxc控制面

MBP：

- source：`~/Workspace/projects/omlxc`，HEAD见版本表，owner=`projects/omlxc/AGENTS.md`及governance-team；后续修复需进入该仓治理，不全局覆盖工具。
- install：`~/.local/bin/omlxcd` → `~/.local/share/uv/tools/omlxc/bin/omlxcd`；`omlxc-3.4.0.dist-info/direct_url.json`记录本地源码来源，但`editable=false`。安装构建时的精确源码SHA **UNKNOWN**，不能用当前af4a4af8替代。
- launch_source：`~/Library/LaunchAgents/com.omlxc.daemon.plist`；可执行入口上述omlxcd，配置路径`~/.config/omlxc/config.toml`。PID76261，last exit=-15，当前仍有PID；负退出码是历史最后退出信息，不等于当前已挂。
- executable：现场进程为Homebrew Python3.13.16，cwd=`/`。
- state：仅提取配置白名单`daemon.socket_path=~/.config/omlxc/omlxcd.sock`、`storage.database_path=~/.config/omlxc/state.db`；两者存在，mtime分别10:11:29Z、10:10:30Z。未打开数据库/读连接字符串。
- writer：预期由omlxcd负责自身state；本轮未核文件句柄/事务，因此排他writer状态 **UNKNOWN**。`com.omlxc.watchdog`另从`Workspace/projects/omlxc/scripts/pipeline-watchdog.sh`启动，不与本仓新增守护竞争。

mini/Studio：本轮已查上述配置/入口/state目录不存在，也未见对应daemon label；不推导机器上所有路径均无omlxc，只确认这些已声明位置未安装。Studio仍是本地oMLX shadow后端，不因本轮事实采集被标为已纳管。

## 7. OMO/Broker及状态根

- source：mini/MBP `Workspace/projects/omo`相同HEAD但均有19行tracked差异；`omo-1.0.0.dist-info/direct_url.json`均指该源码且editable=true。运行内容会受工作树变化影响，不能当固定release。
- launch_source：MBP `com.omostation.resident-agent`从`Workspace/projects/omo/.venv/bin/python -m omo.resident.service_runner`启动，PID69648/exit0，cwd=`~/Workspace`；另`resident-daemon`声明`-m omo.cli`，当时无PID、last exit=-9。mini/MBP `agent-tick-daemon`从`Workspace/bin/ssot/agent-tick-daemon.py`启动，PID1402/29755，均exit0。仅记录，不自动修复旧daemon。
- code/install：MBP独立安装根`~/.local/opt/omostation`存在，mini该根不存在；当前上述resident/agent-tick仍引用Workspace。`bin/lib/repo_root.py`和`omo/omo_paths.py`区分code/state/install roots，源码注释也要求安装落位与运行切换分开验收。
- state：两机均存在`Workspace/runtime/omo/event-ledger.sqlite3`。mini mtime12:43:04Z，MBP14:37:44Z；`Workspace/.omo/state/system.yaml` mini mtime10-08 12:25:54Z、MBP10-19 14:27:44Z。mtime只能证明文件状态，不证明哪份为主写者/同步新鲜度。
- writer契约：`projects/omo/src/omo/event_ledger/broker.py`定义LedgerBroker权威写面，`surface.py`所有持久化委托Broker，路径经`omo_paths.event_ledger_path()`解析。源码的RLock是**进程内按DB路径共享**，不能扩展声称跨主机排他writer已经成立。
- 现场writer身份、state_root覆盖、跨机主从/投影及锁归属 **UNKNOWN**；本轮不读环境值、不开DB、不跑可能触发Broker初始化或更新的CLI来填空。owner遵循OMO治理内核与Workspace worktree/claim流程。本仓候选计划和观测文件不能写回正式ledger。

## 8. Studio与配置异机副本

| 服务 | code / install pin | state / writer | launch / 现场状态 |
|---|---|---|---|
| Studio health | `~/.local/share/work-agent/releases/ededb1300e66/ops/studio/health.py`；SHA256 `2297ef39d0a3ad769ffc5a345a4e512810417440a6f0154342d081a2f05d2456` | `~/Library/Application Support/WorkAgent/health-latest.json`，mtime14:32:11Z；health脚本写本地回执 | `com.local.work-agent.studio-health`；定时label已登记、无PID/exit0 |
| Studio snapshot | 同pin的`ops/studio/snapshot.py`；SHA256 `895000b4dcc17a1806b5b0c5cc1c3f0603855b4b9fd8125da5a5c6b21a363042` | 同state根下`config-snapshots`，mtime14:32:10Z；snapshot脚本追加 | `com.local.work-agent.studio-snapshot`；无PID/exit0 |
| Studio oMLX | `~/Applications/oMLX.app/Contents/MacOS/omlx-cli`；声明版本0.6.4，精确二进制build pin本轮UNKNOWN | 原生配置在`~/.omlx`；模型目录/权重另归存储方案，未读取认证配置 | `com.local.work-agent.studio-omlx`；PID19662/exit0（前一轮22:29观测） |
| Studio proxy | `/usr/bin/ssh`，本轮不展示参数中的私钥路径或目标端点 | 日志`~/Library/Logs/WorkAgent/`；SSH进程写连接日志 | `com.local.work-agent.studio-proxy`；PID12211/last exit-15（前一轮22:29观测） |
| mini pull backup | `~/.local/share/work-agent/releases/be0d7cac5278/ops/studio/pull-backups.sh`；SHA256 `32302e132b8079609155e49d3a0e21421eb2fccdfb1b9e9eeb0b998fe675e6bc` | mini WorkAgent backups根；拉取脚本写异机配置副本，不是运行态同步Writer | `com.local.work-agent.studio-pull-backup`，已登记无PID/exit0 |

source owner为本仓`ops/studio`与`config/studio.json`；后端生产准入仍归omlxc/AetherForge。health/snapshot与pull-backup不同pin是现场事实，不能仅因不同判为错误，也不能拿最新工作树覆盖。更新需检查各脚本兼容、manifest、固定pin及隔离恢复回执。

Studio一次辅助探测尝试`/opt/homebrew/bin/python3`返回不存在；随后用其现有`python3`完成只读元数据读取。未安装解释器或更改PATH。这说明Homebrew目录/命令存在与Python工具安装是不同事实。

## 9. 下一步顺序与只读停止边界

1. **先治理资产声明**：进入dotfiles隔离工作树，确认MBP cron为当前运行点、mini iCloud副本的历史用途和gcp/aly名单差异；选择全局资产SSOT与每域授权扩展关系。未确认前不安装新fleet日任务。
2. **再对账代码版本**：AetherForge source/release/guard三方hash；omlxc安装构建pin；OMO editable工作树与runtime安装根。记录owner/预期版本后，通过各仓原生流程改动，不在work-agent写新的dispatcher/控制面。
3. **再确认writer**：由OMO负责人用正式只读治理接口核state_root与ledger authority、各writer角色和投影边界；本报告保留UNKNOWN，不把mtime当归属证据。
4. **再整合观测**：将新只读系统回执与已有fleet/model-fleet缓存按明确来源供同一展示层消费；分开过期和状态语义，禁止新脚本覆盖旧state、发送重复告警或自动修复。
5. **最后才计划切换/安装**：维护者批准具体目标、pin、调度、回滚与验收后，另行接线。当前无该切换；所有仓库与目标机保持原运行方式。

验证仅为文件元数据、指定git状态/HEAD、选择性plist路径与label/PID/exit、指定cron调度及过滤后的缓存状态。未输出launchctl环境或完整ProgramArguments、未读个人身份/MEMORY、未跑tests/build。后续真实变更须另在目标仓完成对应验收。
