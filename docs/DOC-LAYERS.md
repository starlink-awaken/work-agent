# 资料分层与权威性（DOC-LAYERS）

**建立：** 2026-10-20 ｜ **触发：** 全项目通读审计发现仓库内同时存在「2026-10-16 死设计」与「2026-10-20 活事实」，但没有任何文档声明过边界，读者无从判断该信哪个。
**证据：** `reports/REPO-SURVEY-20261020-1921.md`

---

## 1. 三层资料模型

仓库的文档不是平铺的，而是三层。**判断一份资料是否可信，先看它在哪一层。**

| 层 | 位置 | 性质 | 判读规则 |
|---|---|---|---|
| **L1 活状态** | `tasks/PROGRESS.md`、`tasks/USER-ACTIONS.md`、`scripts/`、根 `AGENTS.md` | **现行施工事实与可执行脚本**，每项带证据 | 直接执行；变更前看 `docs/ROADMAP.md` 与本文 §3 |
| **L2 活文档** | `docs/ROADMAP.md`、`docs/TASK-PROTOCOL.md`、`docs/DEPLOYMENT_PLAN.md`、`docs/NETWORK_SECURITY.md`、`docs/RECOVERY.md`、`docs/SSH_ACCESS.md`、`docs/WISP-CUTOVER.md` | 设计 + 状态混合，各文件更新频率不同 | **看文件头的「更新」日期**；日期明显早于 L1 即视为可能过期 |
| **L3 冻结基线** | `local-brain-agent-handoff-v4/` 的 `00/02/03/06/08` + `runbooks/` + `archive/` | 2026-10-16 的设计稿与历史档案 | **只作背景追溯，不作施工依据**；已被取代处正文首行有 `[历史]` 标记 |
| **L3 例外：活台账** | `local-brain-agent-handoff-v4/docs/04-ASSET-INVENTORY.csv` | **资产台账是活数据，不是设计稿** | 每次实机盘点后**必须回写**（2026-10-20 已回写家庭侧与 bot 池实况） |

### 快速自检

> 读到一条结论时，问三句：
> 1. 这条结论出自哪一层？
> 2. 该文件头的更新日期是几号？
> 3. L1 的 `tasks/PROGRESS.md` 里有没有更新的说法？
>
> 三问不一致时，**以 L1 为准**，并把该文件登记为待更新。

---

## 2. 域模型收敛：根 7 域为 SSOT

仓库里长期并存**两套域划分**，是本次审计最结构性的发现。现统一如下：

**SSOT = 根目录 `docs/ROADMAP.md` 的七域完成度地图。** 交接包 `docs/02-TARGET-ARCHITECTURE.md:29-38` 的**八层职责表**不是第二套模型，而是「七域 + 一个受限域」：

| 交接包 8 层职责表 | 根 7 域（SSOT） | 说明 |
|---|---|---|
| 控制面（家庭 M4 mini） | **家庭调度** | 同一物，换名 |
| 推理面（128GB MBP + 可选 GPU） | **推理面** | 同一物 |
| 重型执行面（UM870 PVE） | **单位实验网** | 同一物 |
| 轻量执行面（5×Intel mini bot-01~05） | **Bot 池** | 同一物 |
| IoT（独立 HA 专机） | **IoT/HA** | 同一物 |
| 存储（NAS + 外置备份） | **存储** | 同一物 |
| 云端（7-10 台 VPS 选少量） | **云端** | 同一物 |
| 单位业务域（UOS + 业务系统） | —（**不映射**） | 受限域：不与本体系连通，**不纳入完成度统计**，仅作边界声明 |

**规则：**
- 任何「完成度百分比」只在根 7 域坐标系里表述。
- 交接包 8 层表**保留**（它是实现视角的责任划分，有独立价值），但**不得**用于进度统计。
- 跨文档描述节点时，**用根 7 域的域名**；引用实现角色时标注「= 包内某层」。

---

## 3. 变更日志与校验清单的续写点

| 产物 | 位置 | 续写规则 |
|---|---|---|
| 施工变更日志 | `local-brain-agent-handoff-v4/docs/07-CHANGE-LOG.md` | 追加到**文件末尾**；严格套用文件内 12 字段模板（含「真实执行位置」「回滚/备份状态」两栏，2026-10-20 前的 3 条曾缺） |
| 机器状态快照 | `local-brain-agent-handoff-v4/docs/09-MACHINE-STATE.json` | 状态变更时同步更新 `as_of` 字段；schema v2 |
| 完整性清单 | `local-brain-agent-handoff-v4/SHA256SUMS.txt` | **包内任何文件改动后必须重生成**，否则校验必然漂移（2026-10-20 前连续 4 项 FAILED） |
| 施工总账 | `tasks/PROGRESS.md` | 每轮改动的**实际命令输出**登记进总账 |

### 重生成校验清单

```bash
cd local-brain-agent-handoff-v4
find . -type f -not -name SHA256SUMS.txt -not -path './.git/*' | sort | sed 's|^\./||' \
  | xargs shasum -a 256 > SHA256SUMS.txt
shasum -a 256 -c SHA256SUMS.txt
```

---

## 4. 跨线资产与两域 SSOT 边界（2026-10-21 补充）

本仓是**舰队运维仓**，与 `~/Workspace`（omostation / eCOS v6 体系）、studio 上的 work-agent 部署共同组成三条 agent 线。三条线**不合并代码**，收敛靠三份共享契约；其中资产这一份的权威归属必须先说清楚，否则极易出现双源漂移。

### 4.1 资产注册表的覆盖范围

`config/assets.json`（schema `work-agent.assets/v1`）登记 29 项资产，但**观测范围**只覆盖 `home` 与 `cloud` 两个域。`work_lab`（单位实验网）的 **14 项**（+i9-14900）（`um870` / `um870-vm101` / `um870-vm102` ＋ `intel-mini-01..08`）**登记而不观测**：

> ⚠ **2026-10-30 订正（§5.144）**：本节的条数声明此前**腐了** ⇒ ⇒ 实测
> `config/assets.json` 是 **29** 项资产、其中 `work_lab` **14** 项（`um870` 三项 ＋
> `intel-mini-01..08`）· `scripts/ops_engine/config/ops_config.json` 是 **12** 项
> （`nodes` 4 台 ＋ `bots_fleet` 8 台；⚠ **2026-11-02**：+compute-i9-01）⇒ ⇒ 已按实物订正。
> ⚠⚠⚥ **散文里的条数声明没有机器校核** ⇒ ⇒ **这一处是手工核的** ⇒ ⇒ 见
> `tasks/USER-ACTIONS.md` #92。
>
| 字段 | 单位实验网十四项的取值 | 含义 |
|---|---|---|
| `domain` | `work_lab` | 物理域标记，契约要求此类资产 `allowed_actions` 必须为空 |
| `collection_policy` | `skip_pending_authorization` | 未经授权不采集；`fleet_observe.py` 对其零连接 |
| `reachability` | `UNKNOWN` | **本表不裁决单位域在线状态**，保持未知而非填观测值 |
| `authority_path` | `reports/UM870_AUDIT.md`（`um870` 三项）<br>`scripts/ops_engine/config/ops_config.json`（`intel-mini-01..08`） | 单位域台账的实际所在 |

> **⚠ `intel-mini-01..05` 的域订正（§5.40，2026-10-23）**：这 5 条原先写 `domain: home`，
> 角色写着「家庭域待接入 Intel mini 候选」——**那是计划态，被当成了事实态**。
> 实测结论：它们**就是**单位实验网 bot 池那 5 台（`intel-mini-0N` ＝ `bot-0N`，逐机
> machine-id 已实测对上）。⇒ `domain` 改为 `work_lab`，与 `um870` 三项同规则。
> **「家庭域以后要接入 5 台 Intel mini」是计划，不能写进事实字段。**


**为什么不用一份表统管全部**：单位实验网是独立物理域，与家庭网之间有 `cluster.fw` / `vmbr1` 隔离和「单位业务数据不进本体系」的硬红线。资产登记本就不等于采集授权，把单位域塞进家庭域的观测管道会让授权边界在一个文件里变得模糊。

### 4.2 两域事实的裁决路径

| 域 | SSOT | 巡检/回执 | 写回方式 |
|---|---|---|---|
| 家庭 + 云端 | `config/assets.json` | `scripts/fleet_observe.py`、`scripts/ops_digest.py` | 只读采集，人工裁决后登记 |
| 单位实验网 | `reports/UM870_AUDIT.md` + `tasks/PROGRESS.md` | `scripts/um870_monitor.sh`、`scripts/daily_jobs.sh`、`scripts/ops_engine/`（只读资源与可达性观测） | 实机回执写入总账 |

**两域不做自动同步。** 单位域事实要进入共享注册表，必须先经单位域自己的回执裁决，再由人工登记（保留 `observed_at` 与来源）；反向亦然。任何一侧发现另一侧的表述与自己的回执冲突，**以该域自己的 L1 总账为准**，并把对方登记为待更新。

> ⚠ **2026-10-30 实测（§5.144 · `scripts/domain_boundary_audit.py`）**：
> 「两域各归各的 L1 台账」此前**只有这一句声明、没有对账判据** ⇒ ⇒ 已补只读判据
> （⚠ 只产读数、不判红）⇒ ⇒ 真机读数（⚠ `measured_from 2026-10-30T07:58:04Z` ·
> 机器 `Mac-mini`）：⚠ 面 ①②③ `INTACT` · ⚠ 面 ④ **`DRIFT`** ——
> ① **家庭域台账写的是别名 `macmini`，而注册表写 `mini`**（⚠ **漂 ≠ 破**）·
> ② **单位域的域级台账 `reports/UM870_AUDIT.md` 只点名了 `um870`**（⚠ 其余 **10** 条无名）
> ⇒ ⇒ 两处都要你点头（⚠ 见 `tasks/USER-ACTIONS.md` #91）。


### 4.3 三条线的收敛载体

| 载体 | 位置 | 覆盖范围 | 当前状态 |
|---|---|---|---|
| 资产注册表 | `config/assets.json` | 29 项资产 + 覆盖边界声明（⚠ **2026-11-02**：+i9-14900） | ✅ 已生效（2026-10-21 补 `coverage` 段；**2026-10-23 订正 `intel-mini-01..05` 的域与逐机身份**） |
| **机器锚点表** | `config/machine-anchors.json` | 跨线机器**身份**：`asset_id` ⇄ `fleet_name` ⇄ `hostname` ⇄ 物理身份（machine-id / IOPlatformUUID）⇄ 端点 | ✅ 已生效（2026-10-23，⚠ **17** 条锚点，**全部实测**（⚠ **2026-11-02**：+i9-14900）） |
| 跨线端口索引 | `config/ports.json` | fleet 资产端口 + 同名异服消歧 + **三层归属**（监听 / 服务 / 机器） | ✅ 已生效（2026-10-21 新建；⚠ **条数演进 12 → 24 → 30 条**（⚠ 2026-10-23 按三台 Mac 实测订正并补登记 12 → 24；⚠ 2026-11-08/09 两台 studio 只读实测补登记 24 → 30 —— 新增 unit-studio-01 的 8000/8001/7890/9090 与 studio 的 3437/7890，并订正 studio:8000 的 bind —— 实测是 0.0.0.0 全接口、不是 127.0.0.1），新增 `forward_to` 标跨机转发；⚠ **2026-11-08 退为语义层**：端口事实的真源移到 fleet-ops `inventory/hosts.toml`，本表留域/转发/消歧 ＋ `endpoint_ledger` 指针，漂移由 `scripts/ports_ledger_reconcile_audit.py` 机器判） |
| omostation 端口注册表 | `~/Workspace/protocols/port-registry.yaml` | eCOS 体系自身端口 | ⚠️ 只读引用（`reference-only`）；实验室与家庭端口**不写进**其域内声明 |
| 健康/巡检契约 | `scripts/um870_monitor.sh`、`scripts/ops_engine/`、`ops/studio/health.py`、`scripts/fleet_observe.py` | `/health`、`/metrics`、只读采集 | ✅ 各自可用，未接入统一看板 |

**为什么端口索引不并入 omostation 注册表**：`port-registry.yaml` 的治理域是 eCOS 体系自身（cockpit / aetherforge / omo / kairon / runtime）。单位实验网与家庭节点的端口不属于该域；把它们写进去会污染 omostation 的域边界，而 omostation 自身对 `~/Project/` 与实验网**完全没有引用**。因此改为：本仓维护 `config/ports.json` 覆盖全部 fleet 资产，对 omostation 注册表只做**只读引用 + 消歧结论**。两者重叠项（8000 / 8088 / 9290 / 9222 等）按**服务名 + 主机**分别消歧，不按端口号互推。

**⚠ 2026-11-08 补：端口事实的真源在 fleet-ops，本表退为语义层**（用户拍板）。
此前「端口」散在 5 处（本仓 `config/ports.json` / fleet-ops `hosts.toml` / omlxc `config.toml` 的 `[[backends]]` / `omlx-smart-gateway.py` 的 endpoint pool / Clash `fleet.yaml`）⇒ 改一处必漏另一处 ⇒ 现场已吃到两次（omlx 三条后端指向没在跑的网关；本表 4 条过期登记仍标 `active`）。现在的分工是：
- **端点/端口事实（唯一真源）**：fleet-ops `inventory/hosts.toml` ⇒ 投影 `generated/ports.json`；
- **本仓 `config/ports.json`**：只留**语义层** —— 域归属、`forward_to`（转发端口）、同名异服消歧、外部注册关系，末尾 `endpoint_ledger` 块给出**指针**；
- **漂移由机器判**：`scripts/ports_ledger_reconcile_audit.py` 逐条比对（红＝真漂移/真冲突、黄＝需人工裁决、绿＝一致或已知历史登记、信息＝台账有本表无）；⚠ 它已登记进**日读清单**（`daily_readings.AUDIT_REGISTRY`）⇒ **每天自动跑**，漂移不必靠人记得。⚠ 退出码按仓内体检惯例：**默认恒 0**、判定写在 payload（`verdict` = `aligned`/`drift`/`unjudgeable`），`--strict` 才「红了就退」；台账读不到 ⇒ payload 报 `unjudgeable`（**不可判**，不许折成「没漂移」）。⚠ 四态纪律：不可达≠不存在、读不到≠没漂移。

本仓**不另建 dispatcher、生产任务库或模型网关**（见根 `AGENTS.md` 工程边界）；正式 OMO 任务状态仍由 `~/Workspace` 的 Broker 管理。本仓只做运维事实、只读观测与证据回执。

### 4.4 Ops Engine 的节点清单归属（2026-10-21 补，防误并表）

`scripts/ops_engine/` 是单位域的**第四个只读观测面**（launchd 常驻，5 分钟一周期），
其节点清单在 **`scripts/ops_engine/config/ops_config.json`**（**14 项**：**PVE 宿主 / 两台执行 VM / PBS 宿主 / 8 台 bot**（`bot-01..08` ＋ `compute-i9-01`，⚠ `bot-05` 兼作 PBS 备份宿主））。

**它与 `config/assets.json` 是两个域的清单，不应合并：**

| | `config/assets.json` | `scripts/ops_engine/config/ops_config.json` |
|---|---|---|
| 覆盖域 | 登记 29 项（**观测面**只覆盖 `home` + `cloud`；`work_lab` 14 项登记而不观测） | `work_lab`（单位实验网） |
| 性质 | 资产登记 + 观测授权边界 | 只读采集目标清单 |
| 单位域十四项 | **登记而不观测**（`collection_policy: skip_pending_authorization`） | 实际采集（已获单位域授权） |
| 冲突裁决 | `reports/UM870_AUDIT.md` + `tasks/PROGRESS.md` | 同左 |

**若有人提议"把两边的节点列表统一成一张表"，先读 §4.1 的 `out_of_scope_note`：**
那会把单位域塞进家庭域的观测管道，使授权边界在一个文件里变得模糊 ——
登记不等于采集授权。引擎的清单是**采集目标**，不是资产权威。

**但「同一台机器有几种叫法」必须有一处裁决** —— 这正是 `config/machine-anchors.json`
的职责（§5.40）：它把两域清单里的 `asset_id` / `fleet_name` / `hostname` 与
**物理身份**（machine-id / IOPlatformUUID）钉在一起，**跨域只读、不授予任何动作**。
判定规则：`config/assets.json` **禁止**出现 IPv4（`fleet_observe.registry_errors`），
所以跨注册的逐机连线**只能走物理身份**，不能走 IP。


引擎的三个实现约束（详见 `scripts/ops_engine/README.md`）：
必须用系统 `/usr/bin/python3`（macOS 本地网络隐私按代码签名归属）、
plist 的 PATH 必须含 `/sbin` 与 `/usr/sbin`（`ping`/`nc` 所在目录）、
远端采集走 `/proc` 而非 `free`（bot 的 `free` 输出被本地化成中文）。


---

## 5. 给新接手的人 / 新 Agent

1. 读根目录 `AGENTS.md`（执行规约、命令、风格、红线）。
2. 读本文（知道哪些资料能信）。
3. 读 `tasks/PROGRESS.md`（知道现在到哪了）和 `tasks/USER-ACTIONS.md`（知道哪些卡在你手上）。
4. 读 `docs/ROADMAP.md`（知道整体完成度和下一步 milestone）。
5. 需要历史背景时才进 `local-brain-agent-handoff-v4/`，**且进之前先看该包 README 的「现状速览」**。
6. 动手前把变更申请给用户批准；改完把证据登记进 `tasks/PROGRESS.md` **并同步 `07-CHANGE-LOG.md`**。
