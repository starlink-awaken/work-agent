# 舰队持续只读观测

本机制由 `config/assets.json` 注册资产，`scripts/fleet_observe.py` 生成私有事实回执；不接管正式 OMO Broker/Ledger、生产 Writer、AetherForge 路由或 omlxc 落位。盘点与差距见 [FLEET_INVENTORY_REVIEW.md](FLEET_INVENTORY_REVIEW.md)。

2026-10-20定点修复与独立复审通过：本脚本补齐全局/通配/否定Host、等号格式和代理标记粘性，Match/Include/未知语法或坏输入保守阻断；observe与main共同检查。配置读取限1MiB、拒绝symlink/FIFO/读取变化；身份路径仅接受字面绝对路径或固定当前UID home解析的`~/`，拒绝`~user`、环境变量和SSH token。代码通过合成验收与独立复审，随后完成一次显式连接数据文件的真实只读盘点（见文末）；N2原生候选与本脚本分别审阅，互不代替。

## 注册表与边界

共23项：3台现役Mac、y7000p、embp2014、UM870、5台待确认Intel mini、NAS、9个云别名、2台UM870 VM。`kind=physical/vm/cloud` 与 `domain=home/work_lab/cloud`分别说明资源类型和网络/治理域；VM不另算物理硬件。候选Intel机器的编号只表示待核验槽位，不代表已经识别到五个具体设备。

### 2026-10-20 用户现场进度补充

用户报告几台Mac mini已经处理，仍有1台待上架、2台待安装系统。此为现场进度报告，尚未逐台对应注册表ID；待上架与待安装是否涉及同一台也未明确，不能相加为三台独立设备，或据此认定五台Intel候选均已就绪。

| 待办 | 用户报告数量 | 接续条件 |
|---|---|---|
| 上架 | 1台 | 确认机身标签、供电/散热、网络位置及可用管理入口，再绑定既有asset_id |
| 安装系统 | 2台 | 逐台确认机型、目标系统、安装盘和原数据保留范围，备份可恢复后才安排安装 |
| 已处理机器接入 | 数量及ID未绑定 | 记录实际系统/容量/SSH身份和资源窗口，再做健康与恢复核验后分配工作 |

接续顺序为设备身份→物理或系统准备→首次启动与管理入口→资源/备份验收→任务准入。已处理状态不自动证明SSH可达、备份恢复或算力可调度；身份绑定前不修改collector白名单或注册表观测时间。

`authority_path` 指向既有配置或资料，`observed_specs/observed_at/reachability` 记录对应时间的事实。`control/billing/backup=UNKNOWN` 表示没有完成控制面身份、账单与恢复验收；SSH可达不能替代这些验收。旧资料时间只精确到日期时不补造时分秒。`allowed_actions` 仅允许本轮明确授权的 `read_system_facts`，其他资产保持空列表。

采集代码有独立白名单：mini只在Darwin且本机短主机名为`Mac-mini`时本地读取，MBP/Studio与9个已登记云别名经SSH读取。即使修改注册表，也不能扩大采集权限。单位实验网、y7000p、embp2014、Intel候选、NAS不连接，记录`SKIPPED/NOT_AUTHORIZED`。

公共注册表只保存别名、来源、规格和角色，不含公网IP、登录账户、令牌或密钥。云账单未核对前，不自动采购、续费、释放、创建快照、扩容或启用付费回退。

## 手动运行

从本仓根目录执行，Python标准库，兼容3.9及以上；不需要安装依赖。

```bash
python3 scripts/fleet_observe.py --check-registry
python3 scripts/fleet_observe.py
python3 scripts/fleet_observe.py --collect
# 全局SSH配置含Include等复杂语义时，另用已逐项核对的私有数据文件
python3 scripts/fleet_observe.py --collect --ssh-config /已核对的私有/ssh-data.conf
```

前两条仅静态检查，不读取ignored现场证据，不解析SSH配置、不发起连接；第三条才读取本机SSH别名元数据并连接已授权目标。按显式`HostName+Port`去重，只提取HostName/User/Port/IdentityFile/IdentityAgent数据；SSH使用`-F /dev/null`，不加载可执行Match/ProxyCommand/LocalCommand配置。简单通配/否定规则按数据匹配；Include/Match、未知配置、读取不稳定或需要代理跳板的别名记录技术阻断并待独立路由审阅，不静默直连。`--ssh-config`仅选择相同解析器的数据输入，不会交给OpenSSH执行；未指定时仍读取原`~/.ssh/config`。两个静态入口即使给出此参数也不读取文件。数据文件须由操作者独立核对当前端点与适用规则，不能未经审阅展开Include或移除代理标记来绕过门禁。默认私有回执目录为 `reports/local/fleet/`。

可把手动验证回执分开落盘：

```bash
python3 scripts/fleet_observe.py --collect --output-root reports/local/fleet-manual
```

输出目录新建时700，JSON新建时600；已存在目录若开放组/其他人权限则拒绝写入。文件名为UTC时间戳加UUID，通过排他创建追加，绝不覆盖旧回执。不创建可能覆盖历史的`latest.json`。`reports/local/`已由仓库忽略，不上传其中回执或主机映射。

每次固定最多2个并发，每个去重端点至多一次SSH，无重试；连接超时6秒、总命令超时15秒。启用`BatchMode=yes`、`StrictHostKeyChecking=yes`、`ConnectionAttempts=1`、零密码提示，关闭本地命令、SSH agent/X11/端口转发、连接复用及主机密钥自动更新。不忽略主机密钥错误，不自动修复认证，不调用登录指令循环。

命令只读取CPU名称与逻辑数量、系统内存总量、OS、根盘容量/可用空间、uptime；不读取环境、密钥、业务配置/日志、模型权重，不扫描网络、不调用模型或云API、不运行GPU/CPU评测。

## 回执与状态

每个资产回执都有 `asset_id/host_alias/observed_at/expires_at/scope/source_sha/script_sha256/registry_sha256/status/facts`。TTL为24小时；它表示事实应刷新时间，不是服务保活承诺。`source_sha`只表示当前HEAD，脚本和注册表散列用于区分未提交的实际执行内容。主机名/原始stdout/stderr不保存；文本事实去控制字符、IPv4并截断，终端只打印状态计数和私有回执路径。

| 状态 | 含义与人工动作 |
|---|---|
| OK | 本次系统事实完整；业务健康、费用和备份仍待各自验收 |
| SKIPPED | 未授权、不是mini执行主机、缺显式SSH登记或重复端点；不自动登录 |
| TIMEOUT | 连接或15秒总命令超时；核对已登记目标与网络，不反复探测 |
| UNAUTHORIZED | 认证失败；人工核对授权和凭据，不读取/复制密钥或提示反复login |
| HOSTKEY | 主机密钥验证阻断；经独立可信渠道核实指纹后另行处理，不自动接受或删known_hosts |
| UNKNOWN | 命令启动失败、其他SSH错误或字段不完整；回执仅保留安全原因码，不泄露完整stderr |

未建立连接的路由/配置技术阻断仍保留`SKIPPED`，另有`technical_blocker=true/attempts=0`；不改成可能被消费者误读为连接尝试的UNKNOWN。正常未授权/去重跳过维持原语义。

退出码：0表示已授权资产全部采集成功（预期政策跳过不算失败）；1表示至少一项TIMEOUT/UNAUTHORIZED/HOSTKEY/UNKNOWN或上述技术阻断；2表示注册表或私有输出失败。不能把静态`REGISTRY_OK`当作现场采集成功。

## 建议频率及暂停/恢复

建议先每日一次本采集器；Studio已有15分钟健康观测继续独立运行。每周复核注册表差异、云费用与续费；每月执行另行授权的抽样恢复。新增节点/迁盘/升级后以明确授权补一次事实采集；编译与性能评测仍分窗口。

独立审查后未安装新定时任务：已找回MBP原有fleet-watch/fleet-metrics的小时级cron，mini还存在iCloud旧脚本副本。先按[RUNTIME_AUTHORITY_REVIEW.md](RUNTIME_AUTHORITY_REVIEW.md)收敛既有权威与名单/维护语义，再决定把本采集器作为其受限数据来源或替换；不要重复部署周期采集。建议未来任务单独使用标签`com.local.work-agent.fleet-observe`，失败写本机状态，不自动发消息或修复服务。

当前本脚本无后台守护或自启，暂停即不手动运行；既有MBP的cron属于原有运维链，本轮未修改。未来若已另行部署该标签，可先在正确主机运行下式暂停并保留plist与回执：

```bash
launchctl bootout "gui/$(id -u)/com.local.work-agent.fleet-observe"
```

恢复前复核授权白名单与注册表，先手动采集确认退出码和回执，再按部署时的固定plist路径bootstrap；不要猜路径或重新安装既有Studio健康任务。本轮并未执行上述命令。

## 后续工作包

1. 定位既有云`fleet.yaml`运行权威与最近成功回执，按alias映射provider账户/项目/实例ID；敏感对应关系留本机私有文件。
2. gcp超时先核控制台/网络和授权；aly的CentOS Linux8优先做生命周期评审，不直接升级或重启。
3. 为mini/Studio确定独立备份目标，确认manifest、离线口令与隔离恢复；同一物理盘不同APFS卷不算独立副本。恢复未验收前不加prune。
4. 已登记GPU、五台Intel、NAS与UM870/VM按域分别取得具体盘点授权，再通过审阅代码扩大白名单；不依靠数据文件暗自扩权。
5. 正式准入/调度仍在既有Broker、omlxc、AetherForge仓内完成；本机制只能提供来源可核的观测事实。

## 本轮实施验证回执

2026-10-19 22:33 CST，在隔离worktree执行 `--check-registry`、`ruff check scripts/fleet_observe.py`、`python3 -m py_compile scripts/fleet_observe.py`，均通过；未添加或运行tests。仅执行一次真实 `--collect --output-root reports/local/fleet-implementation-check`，结果 `OK=11 / SKIPPED=11 / TIMEOUT=1`，退出码1准确保留gcp的连接超时，未重试。

私有回执：`reports/local/fleet-implementation-check/20261019T143330.014967Z-73f2dec134e848e78688dae7cc37b194.json`。已核对23项都有来源SHA、脚本/注册表散列、scope、时间及过期时间，输出目录700、文件600且被Git忽略。11项跳过资产与授权外清单一致；成功只表示系统事实采集完整，不扩展成业务、计费或恢复验收。未安装LaunchAgent、变更目标或提交/push。

### root集成后的复核

2026-10-19 22:41 CST：集成后追加隔离SSH配置与agent/X11禁用、公开reports白名单和Python3.9兼容检查。实际运行一次结果`OK=10 / SKIPPED=12 / TIMEOUT=1`，退出码1；gcp保留TIMEOUT，bwg2因原配置需要代理路由而SKIPPED/SSH_ROUTE_REQUIRES_REVIEW，不能把跳过解读成离线。其余11个未知/未准入资产维持跳过。原先11成功记录是未采用受控SSH参数前的历史事实，两个观测scope不同，不覆盖旧回执。新回执位于主树ignored `reports/local/fleet/20261019T144120.569194Z-771746404cfa4a6791e46451a50a26dc.json`。

### 2026-10-20路由修复验收

路由修复阶段脚本SHA256为`970204f4a57afbc3b986c970d022f121cba23cbf379ca900838239e7ac52475f`。临时fake矩阵验证24类路由/身份阻断、合法直连/否定模式/非路由配置、等号语法、配置大小/UTF8/symlink/FIFO/变化读取、双入口门禁、零连接技术阻断非零退出与11项未准入跳过。追加固定UID home的`~/`身份文件与agent路径成功，篡改HOME不改变身份根；`~otheruser`、环境/SSH token和控制字符仍拒绝。Ruff、Python3.9 AST、静态registry、diff检查通过，独立复审已解除两项问题。该阶段的合成验收没有读取真实SSH配置/密钥、调用真实collector或更新历史回执；后续显式数据路径及真实采集另见下节。

### 显式连接数据文件与真实复核

2026-10-20 00:44 CST，严格解析器在原全局配置发现Include，回执为1 OK/22 SKIPPED（11技术阻断、11未准入）；这些远端没有连接尝试。操作者随后只读核对唯一Include的固定字节：一个Host块不匹配任何已授权别名、没有嵌套Include或Match。没有执行其内容，也没有修改全局SSH配置。

另建本机700目录/600只读连接数据及私有审阅manifest，固定源配置/Include/数据SHA；只提取字面端点与身份路径，不读取密钥内容。全局非路由展示/活跃选项不进入固定SSH argv，bwg2的代理需求仍保留为技术阻断。新增`--ssh-config`经独立复审，仅三处参数接线，不扩名单或降低hostkey规则。

2026-10-20 00:54 CST，使用显式数据文件执行一次：`OK=10 / SKIPPED=12 / TIMEOUT=1`，退出1；10项成功含三台Mac及7个云别名，gcp超时未重试，bwg2零尝试，11项未准入继续跳过。回执为`reports/local/fleet/20261019T165414.993556Z-f3ed694f9bf84c6c802912e9289bd426.json`，source_sha为`98b272c79eac662da64b0fb4538bce7c8ef57757`，实际脚本SHA为`80175ab7dd5d52eabbca4a42b29c94d3f1fb5c35a046f3cc88999f481f37871c`（当时参数接线未提交，故与HEAD区别记录）。目录700/文件600、逐项范围/时间/脚本与注册表散列已核实。私有数据路径和端点不入Git。

这只验证该次系统事实采集，未变更远端服务、安装新周期、恢复全机或证明账单覆盖；原固定源若变化，数据文件需重新核对，不能自动跟随。
