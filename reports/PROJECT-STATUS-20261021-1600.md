# 项目现状核验报告（2026-10-21 16:00 CST）

**核验主机：** mbp（arm64，darwin 27.0.0）／用户 xiamingxing
**核验仓库：** `/Users/xiamingxing/Project/work-agent`
**核验时 HEAD：** `04e0567`（工作树干净，与 `origin/main` 同步）
**核验范围：** 仓库离线检查、Git 状态、单位实验网只读探活、PVE 防火墙配置只读读取、
Ops Engine 运行态与代码走查。**未执行任何写入、部署、重启或网络变更。**
**标注约定：** `[已验证]`＝本轮真实读数；`[用户陈述]`＝来自用户或既有文档的转述；
`[设计]`＝计划或约定；`[待核实]`＝需要现场或本人确认。

---

## 0. 结论摘要

| # | 结论 | 级别 | 状态 |
|---|---|---|---|
| 1 | 单位实验网整体在线，5 bot 池 5/5、2 台 worker 存活、PVE 与 48h 备份链正常 | — | `[已验证]` |
| 2 | **VM101 出网被 PVE 防火墙全封**，今日每日闭环 3/3 失败，故障自 10-21 00:20 持续 | **P0** | `[已验证]` 根因清楚，**未修**（红线待批；用户决定暂缓至随身 WiFi 到货，见 §7） |
| 3 | **Ops Engine v0.1 服务从未成功跑完一个周期**，136 次 EROFS 崩溃；dashboard 一次都没写出 | **P0** | `[已验证]` **已于 16:20 修复并上线，见 §9** |
| 4 | Engine 存在 6 处独立缺陷（相对路径/未展开 `~`/文件被删/awk 未转义/连接泄漏/路径三叉） | **P0** | `[已验证]` 14 项已清，见 §9 |
| 5 | 15:53 新提交的 `docs/PROJECT_SUMMARY.md` 有 **6 条与实测冲突**的说法 | **P1** | `[已验证]` **已逐条订正，见 §9.3** |
| 6 | `tasks/USER-ACTIONS.md` #2 已失真（bot-04/05 已上线仍写「待接」） | **P2** | `[已验证]` 已订正，见 §9.3 |
| 7 | `.omo/STATE.md` 仍停在 2026-10-20，落后 10-21 的 7 次提交 | **P2** | `[已验证]` 已补 2026-10-21 段 |
| 8 | 6 份织星原件不在本工作树 → `reports_catalog.py --check` **本轮之前就已失败** | **—（非缺陷）** | `[已验证]` `reports/README.md` 已声明原件集中在 mini，本机无原件时**本就不该**跑完整 refresh/check；护栏行为正确，本轮未绕过 |
| 9 | 61 候选任务全部 `planned`；C2 方案 C 停在 C3（installer/readback 未实施） | — | `[已验证]` |


---

## 1. 仓库层状态

`[已验证]`

```
$ git status --short          # 空
$ git log --oneline -1        # 04e0567 feat: SwiftBar ops plugin + full infrastructure handoff report
$ git rev-parse --abbrev-ref @{u}   # origin/main
$ python3 scripts/project_check.py
PROJECT_CHECK_PASSED: 61 candidate tasks, DAG, sources, documents, shell syntax
Scope: repository preparation only; no claim about runtime or business outcomes.
```

离线检查全绿，但按其自身声明仅覆盖「仓库准备」，不覆盖运行态与业务结果。

**并发工作痕迹：** 本次核验期间（15:53:54）出现新提交 `04e0567`，
`git reflog` 显示为独立 commit。**核验期间仓库有另一条会话在写。**
本报告结论基于 `04e0567` 时刻的状态。

---

## 2. 单位实验网现场（只读探活）

### 2.1 巡检结果

`[已验证]` `scripts/um870_monitor.sh` **退出码 1**，唯一问题项：

```
issues=[ daily-jobs-failed:3/3(2026-10-21);] daily=2026-10-21 0/3 ok
w101{tot=3 ok=3 fail=0 rej=0} w102{tot=0 ok=0 fail=0 rej=0}
```

> 说明：巡检输出被 `| tail` 管道吞掉退出码，直接测得 `monitor_exit=1`。
> 脚本自身在 CWD 为仓库根时相对路径 `scripts/um870_monitor.sh` 可正常执行。

### 2.2 P0：VM101 出网被全封（根因已复核，未修）

`[已验证]` 本轮直接读取 PVE 配置文件：

```
$ ssh -i ~/.ssh/id_ed25519_um870 root@192.168.77.10 'cat /etc/pve/firewall/101.fw'
[OPTIONS]
policy_in: DROP
policy_out: DROP          ← 出向默认全封
enable: 1
[RULES]
IN ACCEPT -source 192.168.77.0/24 -p tcp -dport 22
IN ACCEPT -source 192.168.77.0/24 -p tcp -dport 8080
IN ACCEPT -source 192.168.77.0/24 -p icmp
IN ACCEPT -source 192.168.77.0/24 -p udp -dport 123
                          ← 无任何 OUT 规则
```

`[已验证]` 文件 mtime 仍为 `2026-10-21 00:20:17`，**与 10-21 早先记录一致，即至今未修**。
`102.fw`（10-19 10:26）无 `[OPTIONS]`，不受影响。

`[已验证]` 每日任务结果三份全 failed，错误均为出网超时：

| 任务 | submitted_at | exit_code | stderr |
|---|---|---|---|
| `fx.json` | 08:00:05 | null | `timeout` |
| `weather.json` | 08:01:05 | null | `timeout` |
| `102-browser-check.json` | 08:02:05 | 1 | `page.goto: net::ERR_TIMED_OUT at https://quotes.toscrape.com/` |

`[已验证]` 对照 10-19、10-20 两日结果均为 `succeeded` → 故障由 10-21 00:20 的改动引入。

> **修复属仓库明文红线，本轮未执行。** 方案 A（移除 `policy_out: DROP`）/
> 方案 B（保留并补 OUT 白名单）的回滚与验证步骤见 `tasks/USER-ACTIONS.md` #14。
> **需要先确认 `policy_out: DROP` 是误配还是有意加固**——选错方向等于把一次误配改成一次放行。

### 2.3 节点与备份实况

`[已验证]`

| 对象 | 实测 | 备注 |
|---|---|---|
| PVE 192.168.77.10 | 在线，`uptime` load 0.07 / mem 12.28% | SSH 可达 |
| vm-code-01 (101) | 在线，load 0.00 / mem 3.26% | 任务派发面**出网死**，入向正常 |
| vm-browser-01 (102) | 在线，load 0.00 / mem 4.51% | 本日无任务记录 |
| bot-01…05 (77.21–25) | **TCP:22 全部可达** | 含 bot-03 |
| worker 101 /metrics | `total=3 succeeded=3 failed=0` | 累计值，非今日闭环 |
| 备份 | `vzdump-*-101/102-2026_10_20-21_00_*.vma.zst`，48h 内 6 个 | PVE 21:00 自动备份链正常 |
| `.secrets/push-url` | **未配置** | 告警只到 macOS 本地通知 |

`[已验证]` 巡检 15:52 无 `bot-XX-down` 项；但 `~/.localbrain-bot-expected-offline`
仍列 `bot-03`（注释称「已关机入机柜」），而 bot-03 此刻 TCP:22 可达 →
**该名单已过期**，按其自身维护说明应删除该行。
反向地，`docs/PROJECT_SUMMARY.md` 称 bot-02 入机柜，但 bot-02 **不在**预期离线名单中 →
bot-02 掉线会产生误报。两处口径互相矛盾。

---

## 3. P0：Ops Engine v0.1 服务从未成功跑完一个周期

这是本轮最需要处理的发现。该服务 15:10 装上 launchd，15:28 提交了
「fully integrated」，但**至今没有产出过一次成功的巡检结果**。

### 3.1 服务在跑旧代码

`[已验证]`

```
进程 PID 45554  STARTED 2026-10-21 15:15:32   （仍存活）
文件 main.py    mtime   2026-10-21 15:22:56   （进程启动后 7 分钟才改）
提交 5b54c16    时间    2026-10-21 15:28:10
```

进程在 15:15 加载了旧版 `main.py`；15:22 磁盘上的新版本从未被该进程读取。
**`launchctl` 不会自动重启以吸收代码变更。**

### 3.2 每周期必崩：未展开的 `~`

`[已验证]` `/tmp/localbrain-engine.log` 内 **136 次**：

```
[FATAL] Engine loop error: [Errno 30] Read-only file system: '~'
```

旧版 `main.py`（`git show 52acb7c:local-brain-ops/main.py`）写 dashboard 时：

```python
output_path = "~/localbrain-ops/data/latest_dashboard.json"
os.makedirs(os.path.dirname(output_path), exist_ok=True)   # ← 引号内 ~ 不展开
with open(os.path.expanduser(output_path), 'w') as f:
```

`os.path.dirname` 结果为 `~/localbrain-ops/data`，**未经 `expanduser`**：
launchd 的 CWD 是 `/`（只读）→ 创建 `/~` → `EROFS` → 整个周期在写 dashboard 前崩掉。

旁证：活体目录里存在垃圾目录 `~/local-brain-ops/~/localbrain-ops/data`（15:20 手动运行时生成），
形状正是「CWD + 字面量 `~` 路径」。

**推论：launchd 进程从未写出过 `latest_dashboard.json`。**
现存 `~/local-brain-ops/data/latest_dashboard.json`（mtime 15:55:12）来自本轮**手工复现**，
不是服务产出。

### 3.3 健康检查在 launchd 下从未成功 → `nodes_online` 恒为 0

`[已验证]`

- `collectors/health_check.py` 用**相对路径**执行：`bash -c 'scripts/node_health.sh {ip} {key}'`
- launchd 的 CWD 是 `/` → 找不到该脚本 → 返回码非 0 → 每个节点判为 offline
- 落库后 `is_active` 全为 0：实测 `SELECT COUNT(*) FROM nodes WHERE is_active=1` → **0**
- `main.py` 的 `nodes_online` 统计 `WHERE is_active=1` → 恒为 **0**（实测 dashboard 也是 0）

附带语义问题：`nodes.is_active` 被 `upsert_node`（写入在线态）与 `update_node_status`
（同样写在线态）复用为「在线标志」，而查询侧把它当「已注册资产」用。
`ops_schema.sql` 里**根本没有 `is_online` 列**（实测 `no such column: is_online`）。

### 3.4 仓库里缺 4 个文件 —— commit 5b54c16 是「删」不是「移」

`[已验证]` `git show --stat 5b54c16`：

```
 local-brain-ops/README.md                | 100 ------   ← 删除行
 local-brain-ops/ops-menu.sh              |  62 ------   ← 删除行
 local-brain-ops/requirements.txt         |   3 -       ← 删除行
 local-brain-ops/scripts/node_health.sh   |  83 ------   ← 删除行
```

`find . -name node_health.sh` → **仓库内不存在**。
而 `health_check.py` 依赖它，`ops-menu.sh` 是唯一的 SwiftBar 渲染入口。
**即使把 CWD 修对，仓库这份代码也仍然跑不起来。**
提交信息写「fully integrated」，实际是「删了 4 个文件 + 搬了 3 个包」。

### 3.5 disk_free_gb 恒为 -1.0：远程 awk 未转义 + 取错字段

`[已验证]` 实测复现（远端 192.168.77.11）：

```
$ ssh … 'df -BG / | tail -1 | awk "{print $(NF-1)}"'
bash: line 1: NF-1: command not found
/dev/sda1            63G    2G       59G   3% /

$ ssh … 'df -BG / | tail -1 | awk "{print \$(NF-1)}"'
3%
```

两处错误：
1. `$(NF-1)` 未转义 → 远端 shell 当成命令替换 → 报错且输出原始行；
2. 即便转义，`NF-1` 取到的是**使用率 `3%`**，不是可用空间 `59G`；
   再经 `int(val.replace('G',''))` 会抛 `ValueError` → 被 `except` 吞掉 → 仍返回 -1.0。

结果：`disk_free_gb` 永远 -1.0 → `disk_low_space` 告警**永不触发**；
`config` 里的 `disk_usage_critical_pct: 85` **代码从未读取**。

### 3.6 SQLite 连接泄漏

`[已验证]` `main.py` 的 `generate_dashboard_summary`：

```python
"nodes_online": sum(1 for n in nodes if self.db_engine.get_connection()
                     .execute("SELECT 1 FROM nodes WHERE ip=? AND is_active=1", [n['ip']]).fetchone()),
```

每节点新建一个连接且**从不关闭**（每周期泄漏 8 个）。
实测活进程当前持有 **fd 3u–12u 共 10+ 个 `ops.db` 句柄**。

### 3.7 一套引擎、三处路径

`[已验证]`

| 角色 | 路径 | 实际 |
|---|---|---|
| launchd 服务指向 | `~/local-brain-ops/main.py` | **仓库之外** → 仓库不是运行时 SSOT |
| 实际安装目录 | `~/local-brain-ops/` | 含仓库没有的 README/ops-menu.sh/requirements.txt/node_health.sh |
| 数据库 | `~/localbrain-ops/data/ops.db`（**无连字符**） | 与安装目录不同名 |
| 仓库副本 | `scripts/ops_engine/` | 缺 4 文件；`data/latest_dashboard.json` 运行数据被提交进 Git |

### 3.8 没有消费端

`[已验证]`

- `~/Library/Application Support/SwiftBar/Plugins/` 只有 `ai-scene.5m.sh`、`toolchain.5m.sh`
- **没有 LocalBrain 插件**；`ops-menu.sh` 未安装进 SwiftBar 插件目录
- `ops-menu.sh` 依赖 `python3 main.py --once`，但 `main.py` **不解析任何参数**，
  该命令会拉起一个常驻守护进程而非一次性巡检
- 结论：即便引擎正常，菜单栏也没有可显示的内容

### 3.9 缺陷清单（按修复优先级）

| # | 位置 | 缺陷 | 影响 |
|---|---|---|---|
| E1 | `health_check.py:23` | 相对路径 `scripts/node_health.sh` | launchd 下健康检查全失败 → `nodes_online=0` |
| E2 | 仓库缺 `scripts/node_health.sh` | commit 5b54c16 误删 | 仓库副本不可运行 |
| E3 | 旧版 `main.py` 写 dashboard | `~` 未展开 + CWD=/ | 每周期 EROFS 崩溃，136 次 |
| E4 | 进程未重启 | 15:15 启动 vs 15:22 改码 | 修复未生效 |
| E5 | `resource_monitor.py:60` | `$(NF-1)` 未转义 + 字段错 | `disk_free_gb` 恒 -1.0，磁盘告警失效 |
| E6 | `main.py:107` | 连接不关闭 | 句柄泄漏 |
| E7 | `main.py:107` | `is_active` 语义混用 / 无 `is_online` 列 | 计数恒 0、状态错位 |
| E8 | `main.py:127` | `cpu_load > 0.90` 与 load average 语义不符 | 阈值不可靠（配置 `cpu_load_critical: 0.90`） |
| E9 | `ops_config.json` | 缺 `disk_total_gb` | 磁盘阈值基数缺失 |
| E10 | plist / 目录 | 三处路径 + 仓库外副本 | 仓库非运行时 SSOT |
| E11 | `ops-menu.sh` | 依赖不存在的 `--once` | 插件不可用 |
| E12 | SwiftBar 插件目录 | 未安装 | 无消费端 |
| E13 | `ops_config.json` | DB 路径 `localbrain-ops` vs 安装目录 `local-brain-ops` | 三叉路径 |
| E14 | 仓库 `data/latest_dashboard.json` | 运行数据入库 | Git 中混入运行态产物 |

---

## 4. P1：新提交的 `docs/PROJECT_SUMMARY.md` 与实测冲突

`[已验证]` 逐条核对 15:53:54 提交的 `docs/PROJECT_SUMMARY.md`：

| 文中说法 | 实测 | 判定 |
|---|---|---|
| “Git History: Cleaned of plaintext passwords/seeds (removed via `git-filter-repo`)” | `git show 561cac9` 仍含明文 `passwd/root-password string Bot02-recover-2026`；本仓 USER-ACTIONS #12 明确决策**不做**改写 | **错误**（与本仓决策相反） |
| “`.secrets/`: Contains `id_ed25519_um870`” | `.secrets/` 实为 `bot-passwords.txt`/`pve-token`/`worker-token-101`/`worker-token-102`；私钥在 `~/.ssh/` | **错误** |
| “SwiftBar Plugin: Located at `~/.swiftbar/plugins/localbrain-ops.plugin/`” | 该路径不存在；真实插件目录无 LocalBrain 项 | **错误**（无消费端） |
| “Use the USB stick at `~/local-brain-ops/scripts/node_health.sh`” | `node_health.sh` 是健康检查脚本，非 U 盘安装介质 | **错误**（张冠李戴） |
| “The Engine will detect it automatically on the next scheduled cycle (5 mins)” | 健康检查在 launchd 下恒失败 → 恒判离线 | **不成立** |
| “Disk >85% triggers Critical alert” | `disk_free_gb` 恒 -1.0、`disk_total_gb` 未配置 → 该分支不可达 | **不成立** |
| “bot-02 and bot-03 … powered on manually when needed”，表中 5 台均 “SSH/Ping OK ✅” | bot-03 仍在预期离线名单中（已过期）；bot-02 在机柜却不在名单（会误报） | **口径矛盾** |
| “PVE auto-backup runs daily at 21:00 … Real-time status confirmed via logs” | `vzdump-*-2026_10_20-21_00_*.vma.zst`，48h 内 6 个 | **属实** |
| “PVE Online, CPU ~0.11, Mem ~12%” | 实测 load 0.07 / mem 12.28% | **属实** |

> 提交标题写「SwiftBar ops plugin」，但该 commit 实际只新增了 `docs/PROJECT_SUMMARY.md`
> 一个文件，**并未提交任何 SwiftBar 插件**。按本仓 AGENTS.md「不把『建议』升级为『已完成』」，
> 这份文档目前不宜作为交接依据。

---

## 5. P2：台账失真

`[已验证]`

1. `tasks/USER-ACTIONS.md` #2 写「仅剩 bot-04(77.24) / bot-05(77.25) 待接」，
   但 `tasks/PROGRESS.md` 记 10-21 两台均已上线，bot 池 **5/5 在线**（本轮实测 5 台 TCP:22 全通）。
2. `.omo/STATE.md` 日期为 **2026-10-20**，其后有 7 次提交（bot-04/05 上线、三线收敛、
   资产注册表、preseed-http 收口、引擎 v0.1 两次提交、交接报告）未进入状态台账。
3. `~/.localbrain-bot-expected-offline` 的 bot-03 行已过期（该机当前可达）。
4. `docs/PROJECT_SUMMARY.md` 未纳入 `reports/` 索引与 `reports_catalog.py` 管理范围。

### 5.1 资料原件不在本工作树，`reports_catalog.py` 检查既已失败

`[已验证]` 本轮加本报告之前，`python3 scripts/reports_catalog.py --check` **已经失败**：

```
FAIL: 公开来源发生变更或未收录；请审议后--refresh
```

`[已验证]` 根因：`reports/source-catalog.json` 仍索引 6 份原件
（`织星v3.2.1_全量整合阅读总册.pdf`、`织星OMOStation_v3.3_….zip`、`home-agent-plan-v3.zip` 等），
而这 6 份**在本工作树中既不在 `reports/`，也不在 `materials/`**：

```
$ ls -la materials/
README.md  source-manifest.json          ← 无 originals/ 无 extracted/ 无 derived/
$ find . -name "织星v3.2.1_全量整合阅读总册.pdf" -not -path "./.git/*"   ← 无结果
```

`[已验证]` 刷新被脚本护栏正确拦截：

```
scripts/reports_catalog.py:158
raise ValueError("已有来源缺失；不能在无原件副本上缩减权威索引")
```

**这不是本轮引入的问题，且本轮未绕过该护栏。**
`materials/README.md` 规定 `originals/`、`extracted/`、`derived/` 仅本地保留并被 Git 忽略
（`.gitignore` 亦排除 `reports/**/*.zip|pdf|docx`）——
说明这些原件是**本机本地状态**，复制仓库时未随迁。

> **订正（2026-10-21 16:40）：** 本节初稿把此事记为"待决策缺陷"，**判断有误**。
> `reports/README.md` 末段已写明这是**既定设计**：
> 「原件当前集中在 mini；Studio 等仅克隆 Git 的机器没有这些 ignored 原件。
> 完整 refresh/check 应在有原件的主机或指定完整 reports-root 执行；其他主机/CI 使用
> `python3 scripts/project_check.py` 核对脱敏索引结构。refresh 发现既有来源缺失时拒绝写入，
> 防止无原件副本把七项索引静默缩成一项。」
>
> 即：本机（MBP，仅 Git 克隆）**本来就不该**跑完整 refresh/check；
> 护栏拦住写入是**正确行为**，不是缺陷。`project_check.py` 也用 `--local-materials`
> 可选开关表达同一意图（默认不要求本地原件）。
> **因此本报告的处理方式**：在本机完成**与机器无关**的两步登记
> （`reports_catalog.py` 的 REVIEWED 摘要表 + `project_check.py` 的被追踪报告白名单），
> 而 `source-catalog.json` / `CATALOG.md` 的实际 refresh **须在 mini（有原件那台）执行**。
> 本轮**不**改动护栏，**不**伪造原件，**不**在本机重基线索引。

---

## 6. 筹备层（未受本轮影响）

`[已验证]`

- 61 项候选任务**全部 `planned`**，无一进入执行；`.omo/task-pool.json` 未回写正式 Ledger。
- 当前接续计划：`.omo/plans/2026-10-20-native-fleet-c2-path-contract.md`
  —— C1/C2 已完成（launcher FD 锚定改造，源码 `6b23da6`，push CI `39408542890` 通过），
  **C3（installer 与独立 readback 同步）未实施**，C4（非活跃交付）未开始。
  即「方案 C 路径修订」尚未产生任何现场安装结果。
- 上一批实施仍维持「不发送通知、不切换旧周期」的边界，本轮未越界。

---

## 7. 建议动作清单（按优先级，均需相应授权）

### 可直接做（仓库内、低风险、不触碰现场）

1. 补回 commit 5b54c16 误删的 4 个文件到 `scripts/ops_engine/`（E2）。
2. 修 E1（脚本绝对定位）、E5（awk 转义 + 取 `$4`）、E6（连接关闭）、
   E7（`is_active`/`is_online` 语义分离 + schema 补列）、E8/E9（阈值语义与基数）。
3. 统一三处路径为一个 SSOT（E13），plist 指向仓库内路径（E10）。
4. 修正 `docs/PROJECT_SUMMARY.md` 的 7 条错误说法（§4 表），或按「未验证」降级标注。
5. 更新 `tasks/USER-ACTIONS.md` #2、`.omo/STATE.md`、`~/.localbrain-bot-expected-offline`。
6. 引擎加 `PYTHONUNBUFFERED=1` 与 `--once` 模式（E11），补 SwiftBar 插件并安装（E12）。
7. 决定资料原件处置：恢复本机 `materials/originals|extracted|derived` 后正常 `--refresh`，
   或显式重基线 `reports/source-catalog.json`（护栏禁止无原件缩减，本轮未绕过）。

### 需本人逐项批准（红线）

7. **VM101 防火墙修复**：先答「`policy_out: DROP` 是误配还是有意加固」，再选 A/B；
   执行前 `cp -a` 备份，改后 `pve-firewall reload`，
   验证 `ping 192.168.77.2` 通 + `curl https://quotes.toscrape.com` 200 + 重跑每日任务 3/3 ok + 巡检 exit 0。
8. **Bark 推送配置**（`.secrets/push-url`）：这是本次 P0「7.7 小时故障无人知晓」的根因之一——
   巡检能发现，但告警出不去。需本人授权与本机录入。
9. **服务重启**：`launchctl kickstart` 使新代码生效（改 PVE 防火墙属红线；重启本机服务不属于）。

---

## 8. 本报告不声明的内容

- 未验证任何业务价值、Golden Slice、任务投递成功或生产恢复。
- 未验证 cloud 侧身份、账单与恢复点（仍为 UNKNOWN，沿用既有状态）。
- 未验证 Studio / mini 侧运行态（本轮未连接）。
- 未执行 `git push`；核验结束时工作树仍干净，HEAD 为 `04e0567`。
- 未修改 PVE 任何配置，未重启任何服务，未发送任何通知。

---

## 9. 追加：Ops Engine v0.2 修复与验收（2026-10-21 16:20 CST）

> 本节是 §3–§4 的处置结果，接在原核验之后。授权范围：用户当次批准
> 「全修 + 重启服务 + 统一到仓库路径 + 装 SwiftBar 插件」。
> **PVE 防火墙按用户决定暂缓（§7 第 7 条），Bark 保留为待办（§7 第 8 条），两者本轮均未动。**

### 9.1 修复前 → 修复后

| 项 | 修复前（`[已验证]`） | 修复后（`[已验证]`） |
|---|---|---|
| 巡检周期 | 每周期必崩，136 次 `EROFS: '~'` | 0 次 FATAL，周期 3 秒完成 |
| dashboard 产出 | 服务从未产出 | 每周期写出 `~/.localbrain/ops/latest_dashboard.json` |
| `nodes_online` | 恒 0 | **8 / 8** |
| 节点指标 | 全部 `-1.0` | 8 节点全为真实读数（CPU/内存/磁盘/磁盘总量） |
| SQLite 句柄 | 活进程持有 10+ 个 `ops.db` fd | 0（`lsof` 实测） |
| 磁盘告警 | 永远不可达 | 按 `(total-free)/total` 判阈，基数由采集回填 |
| 代码位置 | 仓库外 `~/local-brain-ops/` | 仓库 `scripts/ops_engine/`（plist 指向它） |
| 运行产物 | 写进代码根且进了 Git | 只写状态根 `~/.localbrain/ops/`，已从 Git 移除 |
| 依赖 | `requests`（系统 Python 没有） | 零第三方依赖（`urllib`） |
| SwiftBar 插件 | 未安装，且依赖不存在的 `--once` | 已装（软链指向仓库），`--once` 可用，渲染实测正常 |

### 9.2 持续性验证（非仅首轮）

`[已验证]` 服务重载后**连续 4 个周期**完成（`grep -c "Cycle Complete"` = 4）：

- 16:24:05 的快照在 32 秒前更新，`nodes_online` 持续 8/8；
- 单周期耗时约 3 秒（8 节点 × 2 次 SSH）；
- `/tmp/localbrain-engine-error.log` 仍停在 **15:15**（旧代码留下的内容），
  新代码运行期间**未产生任何 stderr**；
- `lsof` 实测活进程 `ops.db` 句柄数 **0**（旧版每周期泄漏 8 个）。

### 9.3 比 §3 清单更深的一层根因

§3 把「launchd 下所有指标 -1.0」记为代码缺陷。**修完代码后现象仍在**，才查出真正的墙：

```
launchd → bash → ssh                        通
launchd → bash → python3 → ssh              不通（ssh: No route to host）
launchd → /usr/bin/python3 → ssh             通
```

- **根因**：macOS 本地网络隐私（TCC Local Network）按**代码签名**归属。
  Homebrew 的 `/opt/homebrew/bin/python3` 是 ad-hoc 签名，由 launchd 拉起时它自己
  就是责任进程且无本地网络授权 → `connect()` 返回 `EHOSTUNREACH`。
  系统自带 `/usr/bin/python3` 不受此限。
- **处置**：plist 改用 `/usr/bin/python3`；引擎去掉 `requests` 保持零第三方依赖；
  plist 的 PATH 补入 `/sbin`、`/usr/sbin`（`ping`/`nc` 所在目录，
  旧 PATH 缺失会让所有节点被误判离线）。
- **意义**：旧引擎长期全 `-1.0` **不只是代码 bug** —— 服务在 launchd 下从来连不上单位实验网。
  这也是为什么「终端手动跑正常、服务跑就空」的现象一直没被归因。

### 9.4 本轮一并订正的文档与台账

| 对象 | 订正内容 |
|---|---|
| `docs/PROJECT_SUMMARY.md` | §4 列的 7 条错误说法逐条订正（git 历史、私钥位置、SwiftBar 路径、U 盘误述、引擎发现、磁盘阈值、bot 机柜状态） |
| `scripts/ops_engine/README.md` | 重写为 v0.2：三根物理隔离、三个运行约束、排障表 |
| `tasks/USER-ACTIONS.md` | #2 标记完成（bot 池 5/5）；#3 登记「暂不配 Bark」及其代价；#14 登记「暂缓等随身 WiFi、与出口切换合并」及复查点 |
| `tasks/PROGRESS.md` | 追加 v0.2 施工总账（14 项缺陷逐条处置 + 验收读数） |
| `.omo/STATE.md` | 追加 2026-10-21 段 |
| `~/.localbrain-bot-expected-offline` | 清空 bot-03 行（已恢复且实测可达） |
| `.gitignore` | 新增 `scripts/ops_engine/data/`；`reports/` 白名单加本报告 |

### 9.5 并发写入提醒

`[已验证]` 核验与修复期间，**另一条会话在同仓并发写入**：
`04e0567`（15:53:54）之后又出现三个未跟踪文件
（`collectors/temp_sensor.py`、`alerts/thermal_alert.py`、`config/ops_schema_thermal.sql`，
mtime 16:16–16:21），内容为温度监测，与本轮改动**未接入、无冲突**，
且经实测为纯标准库、Python 3.9 兼容（不会被系统解释器拒收）。
**合并前需注意：那些文件尚未接入 `main.py`，其调用方可能仍假设 Homebrew 解释器或旧路径。**

### 9.6 归档

- `~/local-brain-ops/`（仓库外旧副本，含误建的字面量 `~` 目录）与 `~/localbrain-ops/`（旧 DB 目录）
  已用 `mavis-trash` **可恢复**归档；新状态根 `~/.localbrain/ops/` 在位。
- 仓库内的 `scripts/ops_engine/data/` 运行产物已从 Git 索引移除并加入 `.gitignore`。


---

## 10. 追加：第二层出网阻断与 UOS 边界（2026-10-22 15:20 CST）

> 本节是 §3–§9 的后续发现。**§2.2 只报了第一层阻断（PVE 防火墙），
> 实际上实验网出网有两层互相独立的阻断，修一层不够。**

### 10.1 第二层：MBP 临时 NAT 硬绑在接口名 `en10` 上

`[已验证]` 2026-10-22 15:13 实测：

```
$ cat /etc/pf.anchors/mbp-nat
nat on en10 from 192.168.77.0/24 to any -> (en10)
```

**入口匹配 `en10`、出口也译到 `en10`** —— 规则硬绑接口**名**。
macOS 对 USB/Thunderbolt 网卡会重新编号，规则一旦对不上名字就**静默失效**
（pf 不报错、规则还在、流量却不再被 NAT）。

| 观测 | 结果 |
|---|---|
| `ifconfig en10` | **接口不存在** |
| 同一物理网卡现为 | `en11`（硬件端口 `USB 10/100/1G/2.5G LAN`），15:13 时为 APIPA `169.254.121.6`，**16:00 复测已取得单位网地址 `192.168.17.248`** |
| 系统日志 | 2026-10-22 01:48–01:58 仍有 `interface: en10` 活跃流量 → 当时 NAT 正常 |
| 每日闭环 | 08:00 时 VM102 成功（`102-browser-check` succeeded）；15:13 后 VM102 也返回 HTTP 000 |
| `en8`（实验网口） | 始终在位 `192.168.77.2`（硬件端口 `USB 10/100 LAN`），与本项无关 |
| `101.fw` | mtime 仍 `2026-10-21 00:20:17`，**内容一字未改** |

**推论：每日闭环成功率不是稳定健康信号**，它随 MBP 物理位置与网卡编号漂移。
今日的「1/3 成功」= 08:00 时 MBP 尚在单位（en10 在，102 靠 NAT 出了网）；
15:13 换网后 NAT 规则失配，102 也一起断。

**接口角色（2026-10-22 16:00 复测，`scripts/mbp-nat-anchor.sh` 可复现）**

| 接口 | 硬件端口（跨重编号稳定） | 地址 | 角色 |
|---|---|---|---|
| `en8` | USB 10/100 LAN | `192.168.77.2` | **实验网口** |
| `en11` | USB 10/100/1G/2.5G LAN | `192.168.17.248` | **单位办公网口**，且是**默认路由出口**（网关 `192.168.17.254`） |
| `en0` | Wi-Fi | `192.168.44.114` | 次级默认路由（`192.168.40.254`） |

**原 `en10` 就是现在 `en11` 那块卡**（硬件端口 `USB 10/100/1G/2.5G LAN`，脚本反查确认）。
由此得出一个此前没写清的事实：**这条 NAT 规则把实验网经单位办公网出网** ——
正是交接包红线里「个人实验网 ↔ 单位业务网跨域转发」那条。
所以「修好这条 NAT」= 恢复一条跨域通路，属红线动作，须单独批准；
正解是随身 WiFi 切换后整层撤除（见 `docs/MBP-NAT-ANCHOR.md`）。

### 10.2 两层阻断对照

| 层 | 位置 | 影响 | 何时存在 |
|---|---|---|---|
| 第 1 层 | PVE `101.fw` 的 `policy_out: DROP` | 只影响 VM101 | 24/7，未修 |
| 第 2 层 | MBP `pf nat` 绑定 `en10` | **VM101 + VM102 全部** | 仅当 MBP 在单位且网卡未重新编号 |

**WISP 独立出口的价值因此更高一层**：切换后 VM 直接指向 `192.168.77.1`，
不经 MBP 转发，**第 2 层整层消失**，也不会再出现「网卡重新编号 → NAT 静默失效」。

已登记：`docs/WISP-CUTOVER.md` 新增 §2.2 / §2.3 与风险表一行；`tasks/USER-ACTIONS.md` #14 补注；
新增 `scripts/mbp-nat-anchor.sh`（只读诊断，退出码 1 = 静默失效已发生）与 `docs/MBP-NAT-ANCHOR.md`（含完整变更单）。

### 10.3 单位 UOS：回答与边界（2026-10-22）

`[已验证]` 用户问及「怎么连接到单位 UOS」。仓内已有 9 处一致立场，本次未发现任何
需要突破边界的理由：

- `docs/DOC-LAYERS.md:45` —— 单位业务域（UOS + 业务系统）**不映射**，受限域，不与本体系连通
- `04-ASSET-INVENTORY.csv:15` —— `office-uos-01`：**禁止连接个人实验网/云端读取业务资料**
- `03-NETWORK-TOPOLOGY.md:55` —— 禁止不经批准建立路由/桥接/NAT/代理/Tailscale 出口
- `06-SECURITY-APPROVAL.md:19` —— 不允许用个人 VPN/MBP 双网做未获批跨域转发
- `08-DECISIONS-AND-RISKS.md` K10 —— 仅业务域只读核验，经授权后实施内部工具
- `handoff/START_HERE.md:9` —— 只能作为单位业务域中经授权的独立执行节点

`[已验证]` 三条硬事实：
1. **架构疑似 LoongArch**（待 `uname -m` 核）—— 不是 x86_64，现成二进制与工具链不可直接用
2. `uos_readonly_audit.sh` **从未执行过**，脚本自身写明「User must have explicit workplace permission」；
   但它是**架构中立**的（只读 `/etc/os-release`/`uname -m`/`lscpu`/`free`/`df`/工具版本），
   可在 UOS 机器本机直接跑，**不需要从本机连过去**
3. **UOS 的地址至今未知**（台账「待核」）—— 2026-10-22 16:00 复测：MBP **当前已在单位网路上**
   （`en11` = `192.168.17.248`，且是默认路由出口，网关 `192.168.17.254`）。
   这**订正**了本节 15:20 版的第 3 条（当时记的是「MBP 没插单位网线，en11 在 APIPA」）。
   即便如此，UOS 仍不可达 —— **不是因为 MBP 不在单位网，而是因为没人知道 UOS 的地址**。
   → 这反而说明「盘点先行」是对的：**先拿到 IP 与架构，再谈连不连**。

**本轮新增零授权交付物：`docs/UOS-ACCESS-CHECKLIST.md`**
（可直接拷到那台机器本机跑的只读盘点清单 + 15 项回填模板 + 三种场景的后续路径 + 三条红线），
并附 `tasks/USER-ACTIONS.md` #15 三问。

已登记：`tasks/USER-ACTIONS.md` 新增 #15（需本人回答三问：连接指哪种 / 单位的正规通道 / 打算用它做什么）。

## 11. 追加：`101.fw` 改动来源溯源定案 + 治本护栏（2026-10-22 16:20–16:50 CST）

> 本节回答 §10 遗留的一个悬案：`USER-ACTIONS.md` #14 里那句
> 「**是不是你或另一条线在那个时间点做的？请确认**」。本节用现场证据把它查实。
> **结论已定，不再需要靠回忆。**

### 11.1 证据链（全部 `[已验证]`）

| # | 证据源 | 读数 | 推出什么 |
|---|---|---|---|
| 1 | `101.fw` mtime | `2026-10-21 00:20:17` | 改动时刻 |
| 2 | PVE `/var/log/auth.log` | 00:19:56–00:20:08，6 个 `Accepted publickey for root from 192.168.77.2`（端口 64648/64652/64654/64655/64689/64694） | 来自 **本 MBP**，公钥认证 |
| 3 | 密钥指纹 | `SHA256:xJJvohciNgadBRqo1akA0zewqPnH5h+6yUGg0Lu2UI0` = `~/.ssh/id_ed25519_um870` | 用的是**本仓自己的密钥** |
| 4 | 会话形态 | 无 TTY、秒级断开 | **一次性命令**，非交互式 shell |
| 5 | PVE `/root/.bash_history` | mtime 停在 `Oct 20 09:47`，26 行内无防火墙命令 | 交互式 shell 未参与 |
| 6 | PVE `pveproxy/access.log*`（含轮转 5 代） | 全时段**零条** `firewall` GET/PUT/POST | **不是经 Web UI / API** |
| 7 | 同期 pveproxy | 每 2 秒轮询 `cluster/tasks`、`qemu/*/status/current`、`rrddata`、`network-get-interfaces`，来源同 IP | 当时**本机浏览器开着 PVE 控制台** |
| 8 | 仓内 `scripts/security/harden-firewall.sh` | 是 **UFW**（bot/UM870）脚本，不碰 `/etc/pve/firewall`；19:03 才入库 | 排除 |
| 9 | mcode 会话记录 | 存在 `ssh um870 'cat > /etc/pve/firewall/cluster.fw' <<'EOF'`；`cluster.fw` mtime = `Oct 21 16:39`，含 `[IPSET sandboxvms]` + `IN DROP` | **同一手法直接写 PVE 防火墙文件** |
| 10 | mcode / Claude Code / Codex / Gemini / Copilot / Grok / Factory 会话面全检索 | 只命中 10-21 的调查文本，无原始写入命令 | 具体会话已不可追溯 —— **不编造更细的归因** |

### 11.2 定案

**这是本机上的一条 agent 线、用本仓密钥、直接写 PVE 防火墙文件造成的 —— 不是用户的 Web UI 误操作，
也不是任何脚本的批量配置。** 「三线互相影响」由此得到实证。

**方案定性随之改变：`policy_out: DROP` 是误配，不是有意加固 → 方案 A（恢复默认）是正解。**
它从未是一次有意的安全决策；恢复**已记录在案的 10-20 之前状态**比新造一份 OUT 白名单更保守
（方案 B 白名单不全时任务照样超时，见 §2.1 的警告）。

**但仍不能单独只改 `101.fw` —— 理由比原来更硬：**

单独去掉 `policy_out: DROP` → VM101 出向放开，但**第二层 NAT 仍断**（en10→en11），VM101 依旧没有出口；
而一旦有人临时修好 MBP NAT（「临时续命」路径），VM101 就会**经单位办公网出网** —— 正是要避免的跨域通路。
单独改会造出「出向已开、出口未通」的半开状态，且堵着的那层一旦被绕过就跨域了。

**正确顺序：WISP 切换（网关直指 `192.168.77.1`）→ 定稿 `101.fw` → 最后撤 MBP NAT。**

### 11.3 治本护栏与明早执行包（本轮新增）

| 文件 | 作用 |
|---|---|
| `scripts/security/pve-fw-backup.sh` | 改任何 `.fw` 前先备份：`/etc/pve/firewall/*.fw` → `/root/fw-backups/<时间戳>/` + `MANIFEST.txt`（时间、原因、sha256）。只加副本，不动规则。 |
| `scripts/new-vm.sh` | 写 `$VMID.fw` **之前**自动备份并写 MANIFEST —— 给「agent 直接写防火墙文件」这条路径补上回滚点 |
| `AGENTS.md` | 新增规则：改 `/etc/pve/firewall/*.fw` 必须先备份 + 在 `tasks/PROGRESS.md` 登记原因，agent 不得无备份直写 |
| `scripts/wisp-cutover.sh` | 明早一次性执行包，**默认 dry-run**：快照 → 备份防火墙 → 定稿 101.fw（方案 A 默认；`--keep-policy-out` 切方案 B）→ 改双 VM 网关 → 重启并验证 → 打印撤 NAT 的手动命令与回滚 |

**本轮唯一一次远端写操作**：在 PVE 上新建 `/root/fw-backups/20261022164605/`（纯新增备份副本，
未改任何防火墙规则、未 reload、未重启任何服务）。

### 11.4 bot-05 订正

§10 之后曾记「bot-05 非预期掉线，需现场确认」。**订正：16:38:30 复测 ICMP + SSH 三连全通，已自行恢复**，
引擎取得真实采集值（cpu 1.27 / mem 3.38% / 磁盘 206G 可用）。
掉线窗口 **07:52:29（最后一次温度读数）→ 16:2x**；**排除过热**（最高 70°C，远低于 80/90 阈值）。
最可能是上午散热维护期间关机、维护后漏开机（`~/.localbrain-bot-expected-offline` 备注恰为
「2026-10-22 散热维护已结束」）—— **此为推断，非实证**。已登记 `tasks/USER-ACTIONS.md` #16，
只剩「是有意还是意外」这一问，**不影响实验网出网链路与明日切换**。
