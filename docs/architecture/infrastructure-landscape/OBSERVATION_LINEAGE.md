# 观测链与本机运行元信息对账

返回[全景入口](README.md)｜职责见[中心目录](CENTERS.md)｜事实写方见[权威矩阵](AUTHORITY.md)。

本页把已有采证整理成三条可逐环复核的观测链，主要归口 C05、C08，关联 C02、C04、C06、C07、C13。
它描述 MBP 上一次采样的实物与声明关系；没有部署统一观测平台，也没有新增看板、端点或生产者。
**本页 L1/L2 确认的是文件、摘要、调度注册及进程元信息；L1 链路采证未验证远端生产执行、当前页面服务或业务功能。**
节点元信息另见[实例清单](INSTANCE_INVENTORY.md)；后续 SSH 元信息读取不等于 fleet 生产执行链已验收，也不回填本页较早的采样事实。

## 证据、读取时刻与口径

私有证据运行号为 `20261105T064812Z`；公开页只引用该运行号、证据文件名与源文件摘要。
私有目录及原始状态不纳入仓库；复核者须具有原采证目录的本地读取权限。
下文所有年龄是采样时计算值，不是阅读本页时的实时年龄。

| 引用 | 文件与读取时刻（UTC） | 用途与限制 |
|---|---|---|
| L0 | `manifest.json`，采证开始 `2026-11-05T06:48:50.750657+00:00` | 原始来源摘要、仓库 HEAD；这些 HEAD 未在链路采样时重查 |
| L1 | `lineage.json`，`2026-11-05T06:56:42.342586+00:00` | 三链源码、产物、时间与摘要；下文未另标的文件读数均来自此时刻 |
| L2 | `local_services.json`，`2026-11-05T06:51:49.031912+00:00` | 16 个选定服务的 plist 与过滤后的 launchctl 元信息 |
| L3 | `lineage_report.md`，报告引用 L1 读取时刻 | 便于阅读的摘要；数值裁决以 L1、L2 的 JSON 为准 |

L1 区分 `STATIC_SOURCE`、`LOCAL_SCHEDULER`、`LOCAL_ARTIFACT`；本页 L1/L2 没有 `FUNCTIONAL_ACCEPTANCE`。
源码说明代码如何工作；已有文件说明当时可读到什么；注册和 PID 说明当时的进程元信息。
服务没有停止，文件可能在逐项读取期间继续推进；这份证据不是所有来源的原子快照。
公开摘要未复制地址、硬件身份、账号、密钥、完整参数、环境值、日志正文或私人业务内容。

## 三链全景

```mermaid
flowchart LR
    F[舰队采集器声明] --> FS[本机 sync 调度] --> FA[本机 state 快照] --> FC[HawkUI 读取合同]
    P[publisher fullrefresh] --> PS[本机调度配置] --> PA[revision 与 manifest]
    PA --> PR[republisher 续租] --> PC[dashboard revision 读取]
    PA --> PM[materialize 复制] --> PB[prod brief]
    R[服务 registry] --> RS[安装 plist] --> RP[launchctl 元信息] --> RA[已有自报产物] --> RC[领域消费者]
```

连线表达已核代码关系或配置关系，不表示 L1 链路采证实际执行了每一个箭头。
三链分别保留原写方；关联展示不更改正式工作、模型请求或设备状态的权威归属。

## 链一：舰队观测从何而来

L1 的链 ID 为 `fleet_observation`。来源位于 fleet-ops 外仓；下表源码名均为仅本地参考。

| 环节 | 已核证据 | 尚未证明或缺口 | 后续候选处置 |
|---|---|---|---|
| 生产者 | 快照 `collector` 声明 `control-01`；`tools/collect.py` 已记录摘要 | L1 未验证远端生产执行，也未核实生产端代码和调度；节点元信息读取不补足该链路 | 在原运维流程补采生产端版本与运行回执 |
| 调度配置 | 本机 `com.fleetops.sync` 注册；间隔 60s；配置显式带 `--sync` | 注册与旧退出码不证明最近一次复制成功 | 关联一次既有传输回执与对应产物摘要 |
| 原产物 | 本机副本自报顶层 `ts`、26 条记录及 collector | L1 未读取远端原始 state 文件；本机副本不能替远端出具执行证明 | 将生产端摘要与本机副本对账 |
| 复制 | `tools/sync_state.sh` 无参数仅规划，`--sync` 才复制；保留源 mtime | 配置别名未展开，不能仅凭其值断言与 collector 同机 | 在原配置权威处确认别名到生产者的对应关系 |
| 消费者 | `hawkui/server.py` 读取该 state；既有 `STALE_AFTER=15*60` | L1 未导入服务、未访问 UI；页面功能未验 | 按既有接口合同另做获准功能验收 |

### 聚合产物的时间能说明什么

| 项目 | L1 实测 | 可以作出的判断 |
|---|---|---|
| 顶层 `ts` | `2026-11-05T06:11:40.901836+00:00` | 该聚合快照的自报时间 |
| 顶层时间年龄 | `2701.441s` | 超过消费者既有 `900s` 阈值，聚合产物已过该合同的时效界线 |
| 快照记录 | 26；自报 `up=24 / down=1 / skipped=1` | 只是文件内状态分布，不能推出当前在线情况 |
| 逐 host `observed_at` | 0/26；另一逐 host timestamp 字段也是 0/26 | 无法对每条记录计算观测年龄 |
| 局部采集 | `collect.py --only` 将未采到的旧记录并回新快照 | 顶层 `ts` 更新也不证明每台主机刚被观测 |

因此，本页判断的是聚合文件时效；不据此宣布某台主机在线、离线或故障。
清单中的 `role` 来自 inventory，观测 `state` 来自采集，活跃派工负载须有另外的执行证据。
已有 `logrotate.json` 心跳仅属于日志轮转；其独立阈值不能替代舰队采集或复制成功证据。

## 链二：投影发布、续租与物化副本

L1 的链 ID 为 `publisher_projection`。必须先分清代码根、发布驱动与状态根，才能解释文件年龄。
下表是采证中的逻辑位置名；外仓位置仅本地参考，不作为本仓可点击文件链接。

| 位置 | 本次观察到的责任 | L0 的 HEAD 摘要前缀 |
|---|---|---|
| Workspace 源码检出根 | 可编辑源码与旧 runtime 副本所在位置 | `0b67fac45451` |
| omostation 安装 code 根 | republisher、materialize、Agora 及 resident 的安装入口 | `3b85250d1759` |
| omostation-publisher code 根 | fullrefresh 调度指向的独立 publisher 安装入口 | `2c80be0b946b` |
| production state 根 | 调度配置指定的 prod 状态；materialized brief 写入此处 | 非 Git HEAD；不与安装 code 根合并 |
| dashboard 发布 code／revision 根 | `current` 指向受管发布；reader 读取绑定的 revision | code 发布引用前缀 `2521b3b0868c`，非 Workspace HEAD |

三个 code 根 HEAD 不同；若干文件摘要相同也不能证明某次执行来自哪个完整工作树。
反之，安装副本与源码不同只说明这些文件的字节不同，尚未证明当期故障原因。

| 环节 | 已核证据 | 尚未证明或缺口 | 后续候选处置 |
|---|---|---|---|
| 生产者 | fullrefresh plist 指向 publisher code 根；状态根为 prod | 未执行 fullrefresh；源码摘要不是生产执行回执 | 在原发布流程关联输入版本、执行实例与产物 |
| 调度配置 | fullrefresh 180s、republisher 300s、materialize 1800s，均注册 | 本次运行是否成功不能由调度频率替代 | 对齐原生 job 回执，不另设生产者 |
| 原产物 | pointer 绑定 manifest；manifest 绑定 data、brief、page；摘要均匹配 | 字节绑定未证明 HTTP 路由实际提供这一 revision | 经原入口补做实际读取与返回版本核对 |
| 续租 | republisher 源码继承产物字节与 provenance，推进 manifest 时间和租约 | 租约更新不是内容重新采集 | 展示时并列租约时间与内容生成时间 |
| 复制 | materialize 源码检查 pointer/manifest/artifact 摘要，保留内容时间，追加复制出处 | prod brief 来自更早 revision，不能说与采样 pointer 是同一次复制 | 保留各自 revision 与复制时刻，核对原有写方回执 |
| 消费者 | 已部署 reader 采用 pointer 与摘要绑定的 revision；租约上限 900s | HTTP/UI 未测；新 loose 文件不证明已进入受管读面 | 先验证实际读面，再讨论新鲜度策略 |

### 租约、内容与复制是三个时钟

| 对象 | 采样时刻的来源时间（UTC） | L1 年龄／摘要前缀 | 证据含义 |
|---|---|---|---|
| 当前 pointer | mtime `2026-11-05T06:55:50.921763+00:00` | `51.421s`；`b1fde5e63e4e` | 读取产物期间 pointer 未变 |
| 当前 manifest | `generated_at=2026-11-05T06:55:50Z` | `52.343s`；`1f193c5d02b5` | 与 pointer 中摘要相符 |
| manifest 租约 | `fresh_until=2026-11-05T07:05:50Z` | 采样时尚余 `547.657s` | 按既有 reader 的 900s 租约上限理解，不给内容另设 TTL |
| prod 关联 revision data | `generated_at=2026-11-04T11:32:43Z` | `69839.343s`；`68bbdf98885d` | 内容时间早于 manifest 时间 |
| 同 revision brief | `generated_at=2026-11-04T11:32:43Z` | `69839.343s`；`bf9ce2f1ae6e` | 与 manifest 摘要相符，仍是较早内容 |
| prod materialized brief | 内容同上；`copied_at=2026-11-05T06:48:19.092736Z` | 内容 `69839.343s`；复制 `503.250s`；`a04d5258aca5` | 复制较新，内容未因此变新 |
| loose `current.json` | `generated_at=2026-11-05T06:54:51.119885+00:00` | `111.223s`；`50a5c63549b0` | 未绑定的采集器输出，不代表实际受管服务内容 |
| Workspace 旧 data | `generated_at=2026-10-28T08:13:22.063524+00:00` | `686600.279s`；`9615a68bd821` | 旧检出根副本，不能代替 prod 读数 |
| Workspace 旧 brief | 内容 `2026-10-28T10:38:34Z`；复制 `2026-10-29T01:02:49.684106Z` | 内容 `677888.343s`；复制 `626032.658s`；`df5b5a51a282` | 与 prod materialized brief 分开记账 |

当前 pointer 的 revision 前缀为 `a50fd581db6e`；prod brief 的 provenance revision 前缀为 `c52f00459872`。
两者内容生成标识在 L1 相同，但 revision 不同；本页不把它们折成一次发布或一次复制。
L1 未单独采到 prod 状态根内另一份独立 `data.json`；上表 data 专指已绑定的 revision 文件。
projection 内容仅报告年龄；没有既有内容 TTL 的证据，就不另发明阈值判其成功或失败。
历史 ownership receipt 只证明当时的静态归属，不能替代当前功能验收。

## 链三：服务声明到本机实物

L1 的链 ID 为 `runtime_service`；L2 的选定范围不是本机所有服务，也不是全舰服务数。

| 环节 | 已核证据 | 尚未证明或缺口 | 后续候选处置 |
|---|---|---|---|
| 声明生产者 | Workspace `services.yaml` 中选定声明及入口责任可读 | registry 声明不证明已安装，notes 也可能落后于机器 | 把声明与安装来源并排，回原 registry 修订冲突 |
| 调度配置 | 16 个选定 plist 均存在且注册，摘要在 L2 | 未重载、未重启；没有证明每条配置当前功能正确 | 按原 owner 补足实例级运行与配置回执 |
| 原产物 | 已有 Ops Engine 概要、resident 自报 state、Agora catalog 可读 | 自报内容与缓存不是独立功能验证 | 逐类选择原生功能证据，避免统一成一个健康布尔值 |
| 复制／派生 | projection 的 materialize 有上一节证据；本链其他复制关系未证 | 不能假设 registry、plist、自报文件自动同步 | 只关联有出处的派生物，未知复制保留未知 |
| 消费者 | 运维、模型、Agent 与 Cockpit 等职责按既有权威矩阵归属 | 本页 L1/L2 未验证推理、鉴权、派工、恢复或用户页面 | 在对应原系统逐项验收，不由本页推进正式工作状态 |

### 16 个选定服务的五层证据

安装、注册、PID、旧 exit、plist 摘要来自 L2 的 `2026-11-05T06:51:49.031912+00:00`；安装指 plist 存在。
末列已有产物与源码线索来自 L1 的 `2026-11-05T06:56:42.342586+00:00`，二者不是同一时刻快照；较晚产物不回填早期服务状态。
“旧 exit”是 launchctl 的上次退出元信息；“未验”对应 JSON 的功能健康 `UNPROVEN`。
plist 摘要只列 SHA-256 前 12 位，完整值及安装入口由 L2 保管，不在公开页复制完整命令。

| 服务 label | 安装（L2） | 注册（L2） | PID present（L2） | 旧 exit（L2） | plist 摘要前缀（L2） | 功能边界／产物与源码线索（L1） |
|---|---|---|---|---|---|---|
| `com.fleetops.sync` | 是 | 是 | 否 | 0 | `e9fdaaa7aa60` | 未验 |
| `com.fleetops.sqlite-backup` | 是 | 是 | 否 | 0 | `4f84b2e0b7aa` | 未验 |
| `com.localbrain.ops-engine` | 是 | 是 | 是 | 0 | `3f92fb4459fd` | 自报概要；功能未验 |
| `com.localbrain.monitor` | 是 | 是 | 否 | 0 | `6bfc4ff831c4` | 未验 |
| `com.localbrain.backup-sync` | 是 | 是 | 否 | 0 | `88ab0c89f51e` | 未验 |
| `com.omostation.zhixing-projection-fullrefresh` | 是 | 是 | 否 | 1 | `357fa625f7ef` | 产物绑定；执行未验 |
| `com.omostation.zhixing-projection-republisher` | 是 | 是 | 否 | 0 | `5287ef833038` | 续租源码；执行未验 |
| `com.omostation.agent-brief-materialize` | 是 | 是 | 否 | 0 | `ea7e3d7195d9` | 已有复制出处；功能未验 |
| `com.omostation.zhixing-dashboard` | 是 | 是 | 否 | 1 | `39c558efcc4d` | reader 源码；HTTP/UI 未验 |
| `com.omostation.resident-agent` | 是 | 是 | 是 | 0 | `073b0aa73f33` | 未验 |
| `com.omostation.resident-daemon` | 是 | 是 | 是 | 0 | `2838c762c3c0` | 已有自报 state；功能未验 |
| `com.agora.daemon` | 是 | 是 | 是 | 0 | `01e4d3fc113e` | 已有 catalog；功能未验 |
| `com.aetherforge.gateway` | 是 | 是 | 是 | 0 | `305028165900` | 推理／鉴权未验 |
| `com.omlxc.daemon` | 是 | 是 | 是 | -15 | `a5f15d9a3fe7` | 模型运行未验 |
| `com.local.decision-svc` | 是 | 是 | 是 | 0 | `f91dcfb24c92` | 未验 |
| `com.local.unit-studio-tunnel` | 是 | 是 | 是 | 0 | `382a76bb80e3` | 通路功能未验 |

JSON 合计为选定 16、plist 16、注册 16、PID present 8；先前手工将 PID 计为 9 的说法已纠正。
周期或日历 job 无 PID 不判故障；PID present 不判健康；omlxc 的旧 `-15` 不直接判当前失败。
fullrefresh 与 dashboard 当时无 PID、旧 exit 为 1，值得后续在原服务上下文诊断，但本页没有推断根因或重启。
registry notes 对 materialize 写有 mini-only，实际本机 MBP 已安装并注册且指向 prod；两份证据并排保留。

### 已有概要的证据边界

Ops Engine 概要文件摘要前缀 `691cfca55555`，自报检查 13、在线 12；内部时间 `2026-11-05T14:52:01` 无时区。
因此其内部时间年龄保持不可判，不用文件 mtime 猜时区，也不把该计数当作当前舰队在线数。
resident state 摘要前缀 `2dd7d2ba24ac`；自报 heartbeat 为 `2026-11-05T06:55:53.162781+00:00`，年龄 `49.180s`。
这证明已有自报状态可读，尚未独立核对进程身份或正式任务验收。
Agora 两份 catalog 摘要前缀为 `1b32b5e0e2af`、`06470fc7f5bb`；未核得健康时间合同，目录项数不当健康数。

## 源码摘要与复核入口

以下为 L1 同次读取的源文件 SHA-256 前 12 位；完整摘要与源码行号在 `lineage.json`。
外仓文件名均仅本地参考；本仓入口使用可解析相对链接，不把私有证据伪装成仓内链接。

| 源文件或同名文件组 | 摘要前缀 | 与链路的关系 |
|---|---|---|
| fleet-ops `inventory/hosts.toml` | `87129b483410` | 角色声明来源 |
| fleet-ops `tools/collect.py` | `a68d21b4c712` | role 复制、局部采集并回旧记录 |
| fleet-ops `tools/sync_state.sh` | `16b92861c505` | 显式复制与源 mtime 保留 |
| fleet-ops `hawkui/server.py` | `e6d6f3b45434` | 聚合快照 900s 合同 |
| 三 code 根的 `projection-full-refresh.py` | 均为 `19979df23885` | 发布驱动文件相同，不证明整个根相同 |
| 三 code 根的 `projection-republisher.py` | 均为 `ff79a2a12e2b` | 租约续期语义 |
| 三 code 根的 `materialize-agent-brief.py` | 均为 `c8806ac0ca58` | 摘要检查与复制出处 |
| Workspace／publisher 的 `panorama-collect.py` | `e7f6a4b654dd` | 与安装 code 根副本分开 |
| 安装 code 根的 `panorama-collect.py` | `6ca78c8f732f` | 字节差异已证，执行差异未证 |
| 三 code 根的 `bin/lib/repo_root.py` | 均为 `3b7707aabe3c` | 根解析实现 |
| dashboard 部署 `runtime_paths.py`／`live_server.py` | `2cde489c2c26`／`7c9ba855b323` | 受管读取合同与应用入口 |
| Workspace `services.yaml` | `a361bd09c3eb` | 声明来源，独立于本机安装 |
| 安装 code 根 `lib/agora-daemon.sh` | `e6347f748f43` | Agora 启动入口 |
| [Ops Engine 源码](../../../scripts/ops_engine/main.py) | `283f0c8e7134` | 本仓采证所见生产源码摘要 |

后续处置都是原系统中的候选工作，需带目标、范围和独立验收证据；本页没有授予部署或变更权限。
更多归属与实施边界见[权威矩阵](AUTHORITY.md)、[证据与场景](EVIDENCE_AND_SCENARIOS.md)及[项目入口](../../START_HERE.md)。
