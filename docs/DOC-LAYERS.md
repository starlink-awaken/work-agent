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

## 4. 给新接手的人 / 新 Agent

1. 读根目录 `AGENTS.md`（执行规约、命令、风格、红线）。
2. 读本文（知道哪些资料能信）。
3. 读 `tasks/PROGRESS.md`（知道现在到哪了）和 `tasks/USER-ACTIONS.md`（知道哪些卡在你手上）。
4. 读 `docs/ROADMAP.md`（知道整体完成度和下一步 milestone）。
5. 需要历史背景时才进 `local-brain-agent-handoff-v4/`，**且进之前先看该包 README 的「现状速览」**。
6. 动手前把变更申请给用户批准；改完把证据登记进 `tasks/PROGRESS.md` **并同步 `07-CHANGE-LOG.md`**。
