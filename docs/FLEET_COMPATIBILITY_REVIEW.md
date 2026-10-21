# 原生fleet调用者与legacy兼容审阅


接续状态（2026-10-20）：本页保留原始活跃链审阅事实；[N3离线候选](../ops/native-fleet/n3/README.md)已完成三读者缺数/TTL/配对修正及独立复审，尚未部署。10月20日现场还确认SwiftBar进程在运行，但舰队插件未加载，两个C2 reasons sidecar缺失，详见[Studio/SwiftBar现场核验](2026-10-20-STUDIO-SWIFTBAR-STATUS.md)。下面源码行号针对原基线，不代表候选行号；活跃链切换仍属N4。
日期：2026-10-19。范围：MBP `~/dotfiles` 基线 `f1e22939987ce92de585748f8b0349e1497fb455` 与其隔离目录 `~/dotfiles-ops-worktrees/fleet-hardening-20261019`，以及mini既有安装入口元数据。仅只读脚本结构、指定调用引用、用户cron相关行的安全元数据和文件摘要；未运行原生CLI、采集、通知、端口探测或控制API；未读取fleet端点配置、实际凭据、订阅或账户值。

来源计划为主树 `docs/FLEET_CONVERGENCE_PLAN.md`，其N0→N4顺序仍成立。本文不是部署回执，不修改原报告或任何调用入口。

## 1. 调用者清单与切换要求

| 入口/调用者 | 已核事实 | 默认noargs改plan的影响 | 后续兼容要求 |
|---|---|---|---|
| MBP用户cron，相关行54：每小时41分 | 直接调用fleet-watch，无显式模式 | 继续按原命令运行将只产生plan，不刷新states | N4在同一次受控切换中绑定固定安装pin/helper，并显式传`--collect`；先核最终实现参数，本文未执行help |
| MBP用户cron，相关行58：每小时33分 | 直接调用fleet-metrics，无显式模式 | 将只产生plan，不刷新metrics | 同上显式`--collect`；不能先改脚本默认模式再忘记cron，旧缓存不得继续当当前 |
| MBP `~/.local/bin/fleet-watch.sh`、`fleet-metrics.sh`、`fleet-cmd.sh` | 三者均是指向`~/dotfiles/sharedconf/ClashConfig/scripts/`同名脚本的symlink | 活跃主树编辑可能立即影响既有入口 | 本轮只写隔离worktree，不部署到活跃source；切换时明确source/install/helper整体版本 |
| mini `~/.local/bin/`同名三入口 | 均指向iCloud `~/Library/Mobile Documents/com~apple~CloudDocs/SharedConf/ClashConfig/scripts/` | 与MBP源码不是同一安装路径；watch摘要不同 | 不随MBP切换隐式同步；mini另立迁移目标、差异与恢复范围 |
| mini当前用户crontab | 未发现fleet-watch/metrics/cmd引用 | 不能据此认定mini没有其他启动项/人工入口 | launchd、SwiftBar或交互调用仍属未核项；不扩搜整机身份或配置 |
| fleet-cmd调用者 | 在MBP tracked `sharedconf/`、`menubar/`引用检索及当前cron未发现其他执行调用者 | 现有交互命令可能依赖旧`-g`/`-l`/位置命令参数 | 保留兼容解析/明确拒绝旧危险用法；未知交互历史不能写“无消费者”；本轮不读shell history |

MBP相关cron完整内容未复制。其读取快照SHA256为 `cbf14ddc2fdd972ad6f6bbdece4be118bcbd31b8c55df278f90671d8d8e55bcb`；mini用户cron读取快照SHA256为 `1f3c45f4c343d9a99f6bce60afb14cd7150f7fcf37b523bf71624fe02e07697e`。行号仅定位本次快照，不是永久配置ID。

**参数纠正**：本轮N1实施者确认动作名为`--collect`，不是`--execute`。当前审阅的基线没有这一新参数；真正支持的参数以最终候选实现/离线帮助检查为准。root未授权本审阅者执行候选脚本或改cron。

## 2. 完整reader清单与字段语义

| reader，路径相对 `~/dotfiles/sharedconf/ClashConfig/` | 引用位置 | 兼容判断 |
|---|---|---|
| `swiftbar/proxy-fleet.30s.sh` | states:110；metrics:112–114；maintenance/optional:144–156、250–257 | 活跃候选主reader；维护/可选语义已有分流，但没有文件mtime新鲜度判断；不能只保持列数就宣称兼容完成 |
| `scripts/clash-dashboard.sh` | states:24–28 | 直接读up/down缓存；源码无maintenance/optional/mtime处理，不能把其原始up/total显示当有效业务分母 |
| `scripts/clash-inventory.sh` | :96读states；:94仅显示watch引用 | 不是新watch执行调用；但同样是缓存reader，无maintenance/optional/mtime处理，须纳入N3 |
| `menubar/.bak-20261009/proxy-fleet.30s.sh`（相对Git根） | 仅检索到历史引用路径 | 未认定活跃；未读取全文、未复用其旧凭据或控制API逻辑。不能因存在就部署 |
| `scripts/fleet-metrics.sh` | :7、23–25读取states | 它既是writer也是states消费者；旧down会阻止metrics采集，缺失/陈旧up可能绕过维护政策。N1必须直接读policy，不能只依赖此cache |

legacy两份缓存维持原状：

- `fleet-states`：`id|up/down`。
- `fleet-metrics`：`id|ok|cpu|mem|disk` 或 `id|down/unreach|-|-|-`。
- CPU字段是load/逻辑核比例，可超过100，不等于精确CPU利用率。
- `maintenance`优先于旧up/down；`optional`离线应为休眠/可选离线，不计硬故障；`node_prefix`关联的是代理节点集合，不能等同机器授权。
- `mac-mini ↔ mini`显式join，不能改legacy ID造成缓存错配。

### 新P1：reader把缺失数值转成0

主consumer `swiftbar/proxy-fleet.30s.sh:266、277` 对非数字cpu/mem使用0回退；`:424`对disk解析失败使用0回退。这会把writer的`?`/非数值转换为看似低负载或低磁盘使用，违反方案“UNKNOWN不是0”。N3必须在主consumer修正后，才能声称完整切换兼容。

修正合同：缺字段、`?`、`-`、NaN/非有限、非数值、缺/过期cache均显示UNKNOWN或无样本；不进入绿色阈值/业务健康分母。cpu合法数值>100应保留为load-per-cpu语义；mem/disk需范围校验。dashboard和inventory也必须呈现缺失/过期，不只修主SwiftBar。

本报告仅记录字段名与安全语义，不复制consumer全文、凭据原行或控制API配置。

## 3. 通知与端口功能的落位

基线watch有两类超出本轮受限SSH事实采集的动作：

- `fleet-watch.sh:14–16、78、81`：状态变化触发本地通知及既有通知脚本；首见仅建立基线，optional抑制变化告警。
- `fleet-watch.sh:31、55–66`：从services提取端口，SSH成功后进行TCP端口探测；结果仅丰富detail，不覆盖SSH up/down；UDP跳过。

N1实施者已明确：新`--collect`只SSH，不调用通知/nc；这两类旧能力本轮**未迁移**，不能为“保留旧功能”默认塞回新collector。

N4需人工选定功能去向：

1. 先保留未改的旧活跃入口，但不同时启两个writer；新候选只做离线验收。
2. 切换前列明通知/端口功能迁移或暂缓决定。若保留，使用独立明确动作门、精确目标/端口/消息对象和授权，不通过默认collect恢复。
3. 通知保留baseline、变化去重、maintenance不通知、optional不告警语义；不发送给他人是当前硬边界。端口结果仍不替代业务健康，且必须有独立总超时/错误分类。
4. 未迁移时文档及运行回执明确标记“通知/端口未覆盖”；不能将只SSH的新链报作旧运维功能全部等价。

## 4. N2加入inventory_only之前的执行入口门

必须同时满足以下条件，才考虑加入gcp/Studio元数据。不能只改YAML字段或某一个脚本。

| 执行面 | 必需门禁 | 禁止的捷径 |
|---|---|---|
| watch解析/任务选择→SSH→旧端口/通知分支 | inventory_only和maintenance在建立远端动作前拒绝；plan零连接/零通知/零写legacy缓存 | 先调用SSH/nc再根据结果显示SKIP；新字段被旧脚本忽略 |
| metrics独立运行入口→远端probe | 直接读policy并禁止inventory_only/maintenance；不得依赖watch先产生down缓存 | metrics在33分、watch在41分，不能假设同小时watch刚刷新；cache=up/缺失/过期仍不得绕过policy |
| fleet-cmd列表/分组→任意远端命令 | 默认只列计划；显式动作/目标；inventory_only/maintenance不得被`-g`子串命中扩大 | 原id+region+role字符串分组不是权限，不能以选中就获执行权 |
| 公共helper与安装wrapper | 三入口共同加载受审helper；固定source/install SHA与路径，缺helper或policy错误失败关闭 | 只部署wrapper忘记helper；回退到旧解析器继续执行 |
| MBP cron与mini iCloud旧版本 | 新字段加入之前必须核实所有会读取同一名单的活跃版本均识别门禁；旧iCloud链独立处理 | 把含inventory_only的新配置同步给仍忽略字段的旧入口 |

baseline `fleet-cmd.sh:19–20`将REPO_DIR/FILTER直接插值到Python源码；N2实现cmd门禁时须以argv/环境传入数据，不保留可被引号打断的本地代码执行面。该点已通知实施者，N1只改watch/metrics/helper；本文未编写或执行利用输入。

N2准入仍需要：明确allowed_actions的逐动作语义、unknown字段失败关闭、registry/源版本和主机身份、三入口负例零连接、旧legacy数据格式、排他writer锁、15秒总限和非零错误可见。consumer中的代理控制API及后台地理刷新是独立动作，不因机器被登记为inventory_only就获得新权限；其调用依赖与凭据轮换按已发表方案另行治理。

## 5. 基线摘要与未核项

| 对象 | SHA256 |
|---|---|
| MBP baseline `scripts/fleet-watch.sh` | `5b88378c3a087f28f7850a97e37c366d135d321befbc39c7c763663384deb4ea` |
| MBP baseline `scripts/fleet-metrics.sh` | `2a376f2c20632fd2a7a113bec9777f2ada21d9de03616071fbc96454f96c9bc7` |
| MBP baseline `scripts/fleet-cmd.sh` | `de271ed52679326f3462e7ec3b467f58c83e4a0bfb1b16b15d4ce64c9cd71f4f` |
| MBP主consumer | `ad991709170f6861d77b8fc8340cf93183c69c700e82a9aac216ced91fdae395` |
| MBP `scripts/clash-dashboard.sh` | `ba58ec1511f2e12a8b5c9e8f68738d36da2217199aad3dc0d7879d56a068b875` |
| MBP `scripts/clash-inventory.sh` | `afcd8f1e50ddbd19d8c0e273417bc8790c4e78e3ba9c49d5a1ffcb161d3b40d3` |
| mini已装iCloud watch | `fc09a3fc53b0342909b07121b7d1f5178e8247eb4f92bb9a581c11adff59fcd8` |

mini已装metrics/cmd摘要与上述MBP基线相同，不证明路径、名单或活跃调用权威相同。隔离worktree正在由N1实施者更新，以上是审阅开始时原始基线摘要，不得当最终候选摘要或部署pin。

检索范围：MBP Git tracked `sharedconf/`与`menubar/`中的四种入口/缓存名引用；指定scripts/swiftbar中的调用元数据；当前用户cron相关引用；两端指定symlink元数据。未核交互history、全部launchd、外部cron、其他用户、全盘脚本或控制服务凭据依赖。未发现静态fleet-cmd调用者只适用于此范围。

本轮无代码/配置改动、测试文件、采集/通知/API调用、commit或push。后续root应使用最终候选源码做独立离线验收，再按N4办理精确目标的运行切换。
