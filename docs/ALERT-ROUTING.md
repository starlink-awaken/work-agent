# 告警出口统一契约

**建立：** 2026-10-21 ｜ **触发：** 三条 agent 线收敛后，发现告警各走各的：① 本仓巡检走 macOS 本地通知（手机推送未配置，从未通过一次）；③ fleet/Studio 侧只落盘不发通知；② cockpit 是现成看板但没人往上写。**三条线收敛不能收敛出三个互相看不见的告警池。**

**证据：** `tasks/PROGRESS.md`（2026-10-21 条目）、`config/assets.json`（`coverage` 段）、`docs/DOC-LAYERS.md` §4

---

## 1. 角色划分：看板唯一，事件分散

| 角色 | 承担者 | 职责 | 不做什么 |
|---|---|---|---|
| **看板（唯一）** | ② cockpit（mini 上运行的 cockpit-mcp） | 聚合渲染全部事件；唯一的人机界面 | 不采集、不判定健康 |
| **事件生产者** | ① 本仓巡检、③ fleet/Studio 采集 | 只**产事件**，各写各的落盘位置 | 不跨线转发、不改他人结论 |
| **推送通道** | ① `scripts/push_alert.sh`（Bark） | 事件 → 手机 | 未配置即跳过，不静默失败 |

**约束（承接根 `AGENTS.md` 工程边界）：** 本仓**不另建 dispatcher、生产任务库或模型网关**。契约是**文件契约**，不是常驻服务——没有新的队列进程、没有新的端口、没有新的守护任务。

---

## 2. 统一事件 schema

```json
{
  "schema": "work-agent.alert-event/v1",
  "event_id": "<uuid>",
  "observed_at": "2026-10-21T07:56:45+08:00",
  "source": "monitor | daily-jobs | backup-sync | fleet-observe | studio-health",
  "domain": "home | cloud | work_lab",
  "asset_id": "<已登记 asset_id>",
  "severity": "info | warn | critical",
  "status": "ok | degraded | failed",
  "scope": "<固定短语，声明本次观测范围>",
  "summary": "<不含凭据/地址/业务数据的短语>",
  "evidence_ref": "<本地相对路径或空串>",
  "delivery": { "bark": "not_configured | sent | failed | skipped" }
}
```

### 2.1 硬性内容约束（事件不得携带的东西）

| 禁止项 | 依据 |
|---|---|
| `unit-restricted` 单位业务数据 | `docs/TASK-PROTOCOL.md` §4 数据分级守卫——协议层拒收 |
| `home-private` 家庭隐私数据 | 同上；家庭域尚未建立独立执行节点，v0 一律拒收 |
| IPv4 / 主机名 / 端口 / 凭据 / 账户 / 私钥 / token | 对齐 `config/assets.json` 的 `forbidden` 键集与 IPv4 正则守卫 |
| 其它资产的运行态细节 | 一条事件只描述一个 `asset_id`；跨资产结论由看板聚合产生 |

`summary` 只写**结论性短语**（「源端备份目录不可达，同步已中止」），细节留在 `evidence_ref` 指向的本地文件里，不复制进事件。

### 2.2 落盘位置

| 生产者 | 事件文件 |
|---|---|
| ① 本仓 | `reports/local/alert-events/<UTC时间戳>-<uuid>.json` |
| ③ fleet / Studio | 同上目录（同一 schema，同一目录约定） |

目录 `0700`、文件 `0600`，与 `scripts/ops_digest.py` 的既有输出约定一致。**只追加、不覆盖、无 latest 软链、无自动清理**——清理策略与历史保留期由看板侧另行裁定。

---

## 3. 各生产者的现状（2026-10-21 实测）

| 生产者 | 现状 | 缺什么 |
|---|---|---|
| ① `scripts/um870_monitor.sh` | ✅ 已产出结论（第 100–101 行）：`osascript` 本地通知 + `push_alert.sh` | **不写事件文件**；手机推送从未成功过（`.secrets/push-url` 未配置时静默跳过） |
| ① `scripts/daily_jobs.sh` | ✅ 已落盘 `~/Results/localbrain/<date>/*.json`，失败 `exit 1` + stderr `FAILED_TASKS=n` | 不写事件文件；失败只体现在退出码，无独立事件 |
| ① `scripts/sync-backups.sh` | ✅ 失败时 stderr 输出 `ALERT: 源端 ... 不可达` 并 `exit 1` | 同上，只在 stderr |
| ③ `scripts/ops_digest.py` | ✅ 产出结构化摘要 | **明确设计为不发通知**（文档已声明「不发送通知」） |
| ③ `scripts/fleet_observe.py` | ✅ 只读采集，不连接未授权目标 | 无事件产出 |
| ② cockpit | ✅ 在 mini 上运行 | 未消费上述任何一处 |

**结论：目前没有任何一处把「三线发生了什么」汇到同一个界面。** 这是收敛后最实际的一处缺口。

---

## 4. 实施阶段（顺序不可颠倒）

| 阶段 | 内容 | 状态 |
|---|---|---|
| **E1** | 定 schema + 落盘目录；改造 ① 的 monitor / daily-jobs / backup-sync 三处，**在写出结论的同一处**写事件文件 | ⬜ 待实施 |
| **E2** | cockpit 侧读取事件目录并渲染；**只读消费**，不回写本仓 | ⬜ 待实施（跨仓，需 `~/Workspace` 流程） |
| **E3** | 接推送通道：`delivery.bark` 由 `not_configured` 转为 `sent`/`failed` | ⬜ 待用户配 `.secrets/push-url` |

**E1 单独完成即有价值**：事件文件本身就是可审计的告警台账，即使 cockpit 与 Bark 都不接。
**E3 之前不产生任何外发流量。**

---

## 5. 与三条线收敛的关系

- ① 与 ③ **不互相调用**。两侧各写各的事件目录，靠 schema 对齐，不靠运行时耦合——这是「被观测对象」定位的延伸：work-agent 观测 fleet，不接管 fleet。
- ② cockpit **是看板不是权威**：它渲染事件，不裁决健康。权威仍在各自生产者的原始回执里。
- 跨域通道（家庭↔单位↔云）**未经批准不建立**。本契约只在各域**内部**产出事件文件；单位域事件同样不携带单位业务数据（`unit-restricted` 拒收），跨域聚合是否允许由用户单独批准。
