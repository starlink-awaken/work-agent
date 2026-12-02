# 2026-10-22 双机仓库同步复盘与下一步计划

日期：2026-10-22（19:00–19:40 CST）｜范围：`work-agent` 仓在 **mini**（本机）与 **MBP** 的同步、分支合并与清理
执行者：基础设施 Agent（mini 本机）｜授权：用户当次明确指示「更新当前项目 + mbp 同项目也更新 + 有分支做合并处理 + 都弄到最新」

---

## 0. 结论先说

两台机器的 `work-agent` 现已**同步到同一个 main（`ffe25cf`）**，远端分支从 7 个收敛到 **2 个**（`main` + `prep/omo-studio-20261019`）。
MBP 上 932 行**未提交**的工作已保住、推送、并把基线并到最新 main（CI 两次全绿）。
过程中撞上一次**并发会话抢分支**事故 —— 已处置、无工作丢失，代价是流程返工，教训已写进 §2。

| 项 | 起点 | 终点 |
|---|---|---|
| mini `main` | `496a6fc` | `ffe25cf`（= origin/main） |
| MBP `main` | 落后 8 个提交 | `ffe25cf`（= origin/main） |
| 远端分支数 | 7（含 4 个非 main） | 2 |
| 悬空未提交工作 | MBP 上 9 改 + 4 新（+932 行） | 0（已提交 `ffb77b2` + 合并 `9b3addd`） |

---

## 1. 本轮实际执行（带证据）

### 1.1 mini（主控）

| # | 动作 | 证据 / 回执 |
|---|---|---|
| 1 | 勘查 git 现状 | `main` = `496a6fc` = origin/main；工作区干净，仅未跟踪 `.serena/`；远端 4 个非 main 分支 |
| 2 | 核实 4 个分支的**净差异**与**内容是否已在 main** | `git cherry` + `git diff --stat origin/main..<branch>`；见 §1.3 结论表 |
| 3 | 建**独立 worktree** `~/Project/work-agent-wt/sync-egress-20261022` | `git worktree list`；与主工作目录物理隔离（原因见 §2） |
| 4 | 合入 `origin/fix/egress-second-layer-uos-20261022`（`623d9e0`） | 该分支是 origin/main 的后代 → **干净快进**，+1492 行真实新内容 |
| 5 | 补 `.gitignore`：忽略 `.serena/` | Serena MCP 本地索引缓存（128K），工具产物 |
| 6 | 本地全量检查 | `project_check` → `PROJECT_CHECK_PASSED: 61 candidate tasks`；5 套件 OK；新增文件凭据扫描无命中 |
| 7 | 开 PR → CI → squash 合入 | [PR #21](https://github.com/starlink-awaken/work-agent/pull/21)，CI `project-check pass 14s` → 合入 `ffe25cf` |
| 8 | 删除 3 个冗余远端分支 | 见 §1.3 的 SHA 留证表 |
| 9 | 保留 `prep/omo-studio-20261019` | 2026-10-21 治理台账明确「保留」：main 上游历史 SHA 可达性 + CI 覆盖 `prep/**` |

### 1.2 MBP（经 SSH `mbp` = `macbook-pro-brew.tail0483a1.ts.net`）

| # | 动作 | 证据 / 回执 |
|---|---|---|
| 1 | 勘查 | 停在 `fix/memory-secret-scan-surfaces` @ `d3c289f`；`main` 落后 8；**9 个已修改 + 4 个未跟踪文件未提交**；另有 egress worktree 在 `~/Project/work-agent-wt/egress-uos` |
| 2 | 用户拍板：**提交到该分支并推送**（工作保住、可回溯） | — |
| 3 | 提交前验证 | `test_thermal_guard` OK、`test_node_alerts` OK、4 个既有套件 OK、`project_check` 全绿；凭据扫描无命中 |
| 4 | 提交并推送 | `ffb77b2 feat(ops-engine): 温度监控接入引擎并加物理过温安全闸与节点掉线告警`（13 文件 +932 行） |
| 5 | 基线并到最新 main | `git merge origin/main` → **3 处冲突**，按时间轴/并集解决（详见 §1.4）→ `9b3addd` |
| 6 | CI | 两次 push 均 `completed / success`（14s / 19s） |
| 7 | 清理 | 删除已合入 main 的 egress worktree 与本地分支 `fix/egress-second-layer-uos-20261022`（`623d9e0`） |
| 8 | 本地 `main` 同步 | 快进到 `ffe25cf` = origin/main；`project_check` 全绿；工作区干净 |

### 1.3 分支处置结论（合入前逐个核实，不是凭名字判断）

| 分支 | 处置 | 核实依据 | 留证 SHA |
|---|---|---|---|
| `fix/egress-second-layer-uos-20261022` | **合入 main**（PR #21） | `git merge-base --is-ancestor` → 是 origin/main 的后代；净增 +1492 行（`docs/MBP-NAT-ANCHOR.md`、`docs/UOS-ACCESS-CHECKLIST.md`、`scripts/wisp-cutover.sh`、`scripts/mbp-nat-anchor.sh`、`scripts/security/pve-fw-backup.sh`、报告与台账） | `623d9e0` |
| `feat/v34-merge-20261022` | 删除（已覆盖） | 内容已由 main 的 #14 squash 合入；净差异 = 纯删除（main 全部已有且更多） | `4f98f6e` |
| `feat/sync-local-main-20261022` | 删除（已覆盖） | `git cherry` → `-`（patch-id 已在 main）；净差异仅一处换行符 | `5691125` |
| `prep/omo-studio-20261019` | **保留** | 2026-10-21 治理记录：main 上游历史 SHA 可达性依赖它，且 CI 覆盖 `prep/**` | `a991efa` |
| `chore/sync-egress-20261022`（本轮新建） | 删除（已合入） | PR #21 squash 合入后纯冗余 | `2fb8d74` |

> 删除的是**远端分支引用**，不是历史。已合入的内容都在 main；`623d9e0` 等 SHA 仍可通过 PR #21 的 `refs/pull/21/head` 取回。台账已登记留证。

### 1.4 MBP 合并的 3 处冲突怎么解的

仓库用 diff3 风格，**两侧都在同一位置追加**。按内容性质分别处理，不做机械选边：

| 文件 | 冲突形态 | 解法 |
|---|---|---|
| `.omo/STATE.md` | 两侧都在**顶部**追加条目（最新在上） | 按时间**倒序交错**：`15:30（Ops Engine v0.3）` → `GOAL-04 PR #16 已合并（08:28）` → `08:40（密钥暴露面）` → `08:12（main 分叉收敛）` |
| `tasks/PROGRESS.md` | 两侧都在**尾部**追加（最旧在上） | 按时间**正序拼接**：`15:20（第二层出网阻断）` → `15:30（Ops Engine v0.3）`。两段都是各自带时间戳的独立条目，**互不覆盖** |
| `.github/workflows/project-check.yml` | 两侧在同一步骤位置各加 CI 步骤 | 取 main 版（#18 的 PyYAML/pytest 步骤）**并入** secret-scan 步骤，置于 PyYAML 安装之后 → 共 12 步，YAML 校验通过 |

合入后在 MBP 用 Python 3.13 实跑 8 个套件全 OK、compliance OK、`project_check` 全绿。

---

## 2. 并发会话事故复盘（本轮最重要的一条）

### 2.1 发生了什么

19:11–19:14，**另一条会话**正在同一个工作目录 `/Users/xiamingxing/Project/work-agent` 改代码
（`lib/scene_card_document.py`、`tests/test_scene_card_document.py`）。
我执行 `git checkout -b chore/sync-egress-20261022 origin/main` 时，**把它的分支顶掉了**；
它在 19:14:51 执行 commit，**提交因此落在了我的分支上**（`fe623f6`）。

### 2.2 怎么发现的

不是靠运气：合并时报 `not something we can merge` 同时列出两个 M 文件，
而几分钟前 `git status` 还是干净的 → 立即查 `git reflog`，看到我没建过的 `fix/scene-card-stream-parse`
和一条 19:14:51 的 commit → 确认有并发写入者。

### 2.3 怎么处置的

一条命令内完成还原（压缩竞态窗口）：

1. `git branch -f fix/scene-card-stream-parse fe623f6` → 把它的提交**归位**到它自己的分支；
2. `git checkout fix/scene-card-stream-parse` → 把主工作目录的 HEAD **还给它**；
3. `git branch -f chore/sync-egress-20261022 496a6fc` → 把我自己的分支复位、腾出分支名；
4. 我方全部后续工作**改在独立 worktree** 里做，不再碰主工作目录。

**结果**：它的提交 `fe623f6` 完好，后来独立成 [PR #20](https://github.com/starlink-awaken/work-agent/pull/20) 合入 main（`198815d`）。
**零工作丢失**，且我的 PR #21 与它的 PR #20 无重叠冲突。

### 2.4 教训（已转成硬约束）

| 教训 | 落地做法 |
|---|---|
| 同一仓库多会话并发时，**checkout 是全局副作用** | 本轮之后：实施一律**独立 worktree**（仓库规程本就要求「独立任务用 worktree」，`docs/ITERATION_PLAN.md` §4.3） |
| 分支名会被别人踩到 | 分支名带**日期 + 用途**（如 `chore/sync-egress-20261022`），且创建前先 `git branch -v` 查重 |
| 观察到工作区出现**非自己产生的改动**时，立即停手排查 | 不把自己的提交与他人在途改动混进同一个 commit |
| 「我只读一下」也会写状态 | 勘查阶段就用 worktree，不在主工作目录做任何 checkout/分支操作 |

> 19:40 复查：另一条会话又在本机主目录开始了新一轮改动（`docs/V34_GOAL03_DISK_READINESS.md` + `scripts/storage/um870-disk-preflight.sh`），
> 本轮复盘文档与台账更新**全程在独立 worktree 完成**，未与它产生任何冲突。

---

## 3. 其他发现

### 3.1 测试套件对 Python 版本敏感（未修，登记为待办）

`tests/test_studio_native_benchmark.py` 在 **系统 python3（3.9.6）** 下报 3 failures + 3 errors；
CI 用 **Python 3.13** 固定跑同一套件则全绿。

**定性过程（不是猜）**：在 **mini 的 main（`ffe25cf`，无任何合并参与）** 上用系统 3.9 跑，报错**完全相同**
→ 确认是 3.9 与 3.13 的版本差异，**不是本轮合并引入的回归**。
MBP 上 `/opt/homebrew/bin/python3.13` 实跑 16 项 OK。

**影响**：任何人用 macOS 默认 `python3`（3.9.6）跑全量测试，都会看到 6 个**假红**，容易误判为代码坏了。
**未修的原因**：改测试契约需要单独判断（加版本守卫 skip 还是在文档写明最低版本），不宜混进本轮合流批次。
**建议修复（下一步 P1-9）**：给该套件加 `skipIf(sys.version_info < (3, 11))`，或在 `AGENTS.md` 明确「全量测试需 Python 3.13」。

### 3.2 MBP 那批 WIP 的实际内容（已保住）

Ops Engine **0.2.0 → 0.3.0**，不是杂散改动：
温度采集进巡检周期（hwmon 优先）→ 落 `thermal_history` → 进快照与 SwiftBar 菜单栏；
**物理绝对上限安全闸**（bot/vm 93°C、host 98°C，bot→vm→宿主顺序卸载，**三重防误杀**，当前 `dry_run=true`）；
节点掉线/恢复告警；日志本地时间戳；顺带修掉 `ops/studio/configure-omlx.py` 的 Python 3.9 不兼容（`dt.UTC` → `dt.timezone.utc`）。

它现在停在 `fix/memory-secret-scan-surfaces`（含此前那笔密钥扫描器修复 `d3c289f`），**CI 已绿、待评审合入 main**。

### 3.3 `reports/PROJECT-STATUS-20261021-1600.md` 含已作废口令

该报告在正文中引用了 `bot-02` 的历史预置口令明文。**该口令已于 2026-10-20 全量轮换作废**，
且与仓库既有决策「私仓 + 不改写历史 + 残余风险≈0」一致，故**保留原文**（它是审计结论的证据）。
**本轮未新增暴露面**：同一口令本就在历史提交 `561cac9` 中可检出。

---

## 4. 下一步工作计划

挂靠既有 [`tasks/USER-ACTIONS.md`](../tasks/USER-ACTIONS.md) 编号，不另造体系。

### P0 — 解锁被阻塞的流程（**需用户动作**，Agent 不能代做）

| # | 事项 | 动作 | 为什么是 P0 |
|---|---|---|---|
| P0-1 | **随身 WiFi 型号**（#9b） | 用户回答「带网口吗？LAN 段能否改成 `192.168.77.0/24`？」 | 出口方案的总闸，不定则 WISP 切换 / #14 / #11 全部排队 |
| P0-2 | **WISP 切换执行**（#14） | 到货后先跑 `bash scripts/wisp-preflight.sh` 主动网络前置核验（ping/SSH 读取；当前源码不清 ARP、不接受未知主机密钥），再 `scripts/wisp-cutover.sh`（默认 dry-run） | 唯一能同时解掉 VM101 出网与第二层 NAT 阻断的动作 |
| P0-3 | **顺序不可颠倒** | `WISP 切换（网关直指 77.1）` → `定稿 101.fw` → `最后撤 MBP NAT` | 单独改 `101.fw` 会造出「出向已开、出口未通」的**半开状态**，且被绕过就跨域了。`101.fw` 的 `policy_out: DROP` 是切换的**硬前置** |
| P0-4 | **方案已定性** | 溯源结论：`policy_out: DROP` 是**本机上另一条 agent 线写 PVE 防火墙文件**造成的**误配**，不是有意加固 → **方案 A（恢复默认）为正解** | 省掉一次二选一讨论 |
| P0-5 | **bot-05 掉线定性**（#16） | 用户确认 08:36–16:38 是有意关机（散热维护）还是意外掉线 | 决定是否写 `~/.localbrain-bot-expected-offline`、是否查供电/网线 |
| P0-6 | **UOS 三问**（#15） | 「连接」指哪种？正规通道是什么？用它做什么？ | 决定是盘点、观测纳管，还是不做 |

### P1 — 本仓可自主推进（无需等用户）

| # | 事项 | 状态（截至 2026-10-22 20:40） |
|---|---|---|
| P1-1 | **MBP 分支评审合入 main** | ✅ 已完成 —— [PR #23](https://github.com/starlink-awaken/work-agent/pull/23) → `5527a42`，CI 全绿，分支已删（留证 `1ef1d73`） |
| P1-2 | **密钥暴露面处置拍板** | 🔶 **清单已出**（见 §6.4）—— 真正暴露的只有 2 个 provider / 3 把钥匙；**轮换与删备份仍待用户**（轮换须在厂商后台） |
| P1-3 | **测试版本守卫**（§3.1） | ✅ 已完成 —— 根因不在测试而是模块静默降级；版本闸 + 跳过守卫 + `dt.UTC` 归一化 + 文档声明（§6.2） |
| P1-4 | **密钥扫描器台账订正** | ✅ 已完成 —— 随 #23 一并合入；另新增 `scripts/secret_rotation_checklist.py` 把读数对回轮换入口 |
| P1-5 | **Bark 推送**（#3） | ⏳ 待用户录入 `.secrets/push-url`（600）；Ops Engine 通道**凭据一录入即生效，无需改代码**。代价已确认接受：故障从 00:20 潜伏到 08:00 |
| P1-6 | **`~/.localbrain-bot-expected-offline` 过期行** | ✅ 已自然满足 —— 今天已被清成只剩注释行，过期 bot-03 行不在了 |
| P1-7 | **GOAL-04 三入口接线** | ⏳ 仍阻塞于权威 `~/Workspace`（HEAD `4602ddb9…`、43 dirty、无 accepted Parser Spec）；须等 owner 收尾 WIP 与整仓同步窗口，**Agent 不强行解锁** |

### P2 — 观察项 / 低优先

- **WoL 唤醒实测**：睡一台、醒一台；`bot_sleep.sh` / `bot_wake.sh` 已交付，魔术包格式仅离线校验通过，**未实测**
- **合盖禁睡**：`sudo pmset -c disablesleep 1`（需密码，用户执行）；当前只靠 caffeinate 临时断言
- **VM101 每日闭环 3/3 失败**：P0-2 完成前的**已知接受代价**，不是新故障
- **云端 VPS 清单**（#10）：7–10 台，先列名字与用途
- **`docs/V34_GOAL03_DISK_READINESS.md`**：另一条会话正在推进，本轮不介入

---

## 5. 本轮未做的事（明确不声称完成）

- **未执行任何部署/切换类脚本**：`wisp-cutover.sh`、`mbp-nat-anchor.sh`、`security/pve-fw-backup.sh` 均**未在任何节点运行**；本轮只落代码与文档
- **未改任何运行态配置**：PVE 防火墙、MBP NAT、LaunchAgent、Ops Engine 运行参数均未动
- **未触碰权威 `~/Workspace`**：未 sync/reset/选择性复制，未启动任何 Broker claim
- **未开 PR 合入 MBP 那条分支**：只提交并推送（`ffb77b2` + 合并 `9b3addd`），**合入决定留给评审**
  > **2026-10-22 20:20 订正**：用户随后当次授权（「其他的，你来吧，我给你授权，推送吧」），该分支已经 [PR #23](https://github.com/starlink-awaken/work-agent/pull/23) 合入 main（`5527a42`，CI 全绿），分支已删（留证 `1ef1d73`）。详见 §6.1。
- **未发任何通知**：Bark 未配置，未发送测试消息
- **未改 `test_studio_native_benchmark` 的测试契约**（§3.1 登记为待办）
  > **2026-10-22 20:20 订正**：已修，且**根因不在测试** —— 是模块在 3.9 上静默降级。详见 §6.2。
- **未改写任何 git 历史**：既有决策仍成立（口令已作废 + 私仓 + 不改写）

---

## 6. 追加批次（19:45–20:40）：P1 收口与三处「假结论」修复

用户当次指示：**随身 WiFi 明天处理；其余的你来，我给你授权，推送吧。**
本批次因此只做「仓库与契约」面，**不碰任何节点配置**。

### 6.1 分支收口

`fix/memory-secret-scan-surfaces`（密钥扫描器四个静默零修复 + Ops Engine v0.3）经
[PR #23](https://github.com/starlink-awaken/work-agent/pull/23) squash 合入 main（`5527a42`，CI 全绿），
两处台账冲突按时间轴拼接；分支已删（留证 `1ef1d73`）。**远端分支回到 2 个**（`main` + `prep/omo-studio-20261019`）。

### 6.2 三处「测试结论不可信」——根因都不在表面

| # | 现象 | 根因 | 处置 |
|---|---|---|---|
| 1 | `test_studio_native_benchmark` 在 3.9 下 3 failures + 3 errors | **不在测试**：脚本用 `asyncio.timeout()`（3.11+），3.9.6 抛 `AttributeError` 被兜底 `except Exception` 吞成 `STREAM_FAILED` | 模块加**早失败**版本闸；测试加 `skipUnless` → 3.9 干净跳过 15 项、3.13 照跑 10 项 |
| 2 | `ops/studio/` 4 文件 7 处 `dt.UTC`（3.11+） | 同类 | 归一化为 `dt.timezone.utc`（与已合入的 `configure-omlx.py` 同款，语义等价） |
| 3 | `tests/compliance` 6 个「404 != 400」 | 硬编码 `cwd` 绝对路径 + 端口 **18080**（mini 上是到 Studio oMLX 的 SSH 隧道）+ 启动错误丢进 `DEVNULL` → lb-worker bind 失败后**对着 oMLX 断言** | 仓库根从 `__file__` 推导、端口取空闲回环端口、测试实例只绑 `127.0.0.1`、启动失败或身份不符**显式跳过**；修后 mini 上**真正跑起来 6/6 通过** |
| 4 | `test_memory_secret_scan` 在 mini 假红 | 面清单是**跨机共享的并集**，mini 与 MBP 装的 agent 不同 | 判据改为「该 agent 在本机**确有会话落盘**却缺清单根」才算清单过期；三种合成场景校验过仍有牙齿 |

> 第 3 条最值得记住：测试**看起来在跑、实际上在测别人**。它报的 6 个失败不是「协议被违反」，
> 是「端口上有别人」。这种假红比真红更贵 —— 真红会停下来，假红会让人以为已经查过了。

### 6.3 生产路径核实（结论：未受影响）

- Studio `~/.local/share/work-agent/venv` 实测 **Python 3.12.15**，`studio-health` / `studio-snapshot`
  两个 plist 的 `ProgramArguments` 都指向该 venv → `dt.UTC` 在真机可用。
- Studio 非交互 shell 的 `python3` = `~/.local/bin/python3`（3.12.15）；只有**交互登录 shell**
  才落到 `/usr/bin/python3`（3.9.6）。
- `lb-worker` 生产监听仍为 `0.0.0.0`（面向实验网，由 PVE 防火墙与协议层把关）；
  本次只给**测试实例**加 `LB_WORKER_HOST=127.0.0.1` 回环开关，生产默认不变。

### 6.4 密钥暴露面：从「读数」推进到「轮换清单」

扫描器只给「指纹 + 计数」，看不出该找谁换。新增 `scripts/secret_rotation_checklist.py`
把指纹对回登记表的 `id / provider / rotate_url / exposed / present`，直接回答：
哪些密钥在暴露面被命中、轮换入口在哪、哪些已轮换但明文副本仍在盘上。
配套 10 项合同测试并接入 CI（登记表解析用内置极简解析器，不依赖 PyYAML）。

**mini 快面只读扫描的真实读数**（29,572 文件 / 10.47 GB，Tier1 71 + Tier2 1157，不含真源面）：

| provider | 轮换入口 | Tier1 处 |
|---|---|---|
| **Zhipu GLM**（两把钥匙） | https://open.bigmodel.cn/usercenter/proj-mgmt/apikeys | **64** |
| **GitHub CLI OAuth token(gh)** | https://github.com/settings/applications | **7** |

另有 **485 个未登记指纹**（Tier2 形态命中，需人工分诊）。全量扫描（含 `agent-sessions` 3GB、
`local-state`、funes、orca-vault）在本批结束时仍在跑，上表仅覆盖快面。

> **首轮清单差点给出错误结论**：第一版把真源面（`magpie-config`，magpie 现行配置）
> 也算成了暴露面，于是误报出 Tavily / Brave / Firecrawl / OpenRouter 等 10 个 provider「需轮换」。
> 根因是忽略了扫描器 `if not is_source:` 的语义 —— **真源面持有的是现行密钥本身，不是明文副本**，
> 扫描器自己也把它们排除在总账外。已修正（真源面单列不计）并补合同测试锁住该行为。
> 这条与 §6.2 是同一个教训：**数字必须先确认语义，再决定怎么解释**。

**处置边界（本批次未做、也不应由 Agent 代做）**：
- **未删任何备份**、**未脱敏活体**、**未轮换任何密钥** —— 轮换须在各自厂商后台操作；
- 清单给出 provider 与 `rotate_url`，**由用户按自己节奏执行轮换**；
- 清单（含指纹）存本地 `~/local-ops/config/secrets/rotation-checklist-2026-10-22.md`，
  **不入 Git**（已给 local-ops 仓加 ignore 规则）。

### 6.5 待办核实结果

- **P1-6 已自然满足**：`~/.localbrain-bot-expected-offline` 今天已被清成只剩注释行
  （`# bot 均在线，无有意关机项（2026-10-22 散热维护已结束）`），过期的 bot-03 行不在了，无需再动。
- **随身 WiFi（P0-1/2/3）按用户指示推迟到明天**，本批次未触碰；明天的第一动作仍是
  `bash scripts/wisp-preflight.sh` 主动探测网络并通过 SSH 读取目标；不改配置、不清理 ARP、不接受未知主机密钥。
- **GOAL-04 三入口接线**仍阻塞于权威 `~/Workspace`，不强行解锁。

### 6.6 本批次未做（不声称完成）

未执行任何部署/切换类脚本；未改 PVE 防火墙 / MBP NAT / LaunchAgent / 引擎运行参数；
未触碰权威 `~/Workspace`、未启动 Broker claim；未发通知；未删备份、未脱敏、未轮换密钥；
未改写 git 历史；未合入任何未经用户当次授权的分支。
