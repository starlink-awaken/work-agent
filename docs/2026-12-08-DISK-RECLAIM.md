# 2026-12-08 磁盘回收记录（MBP · Mac17,6）

> 机器：`mbp`（`Mac17,6`）｜实测日：2026-12-08
> 性质：**一次性清理**，不涉及仓库代码改动；本文件只作留档与复盘，**不是**第二个运行台账。
> 标注约定：`[已验证]`＝当次真实读数；`[推算]`＝由读数加减得出，未单独称重。
> 纪律：删除前逐项做依赖分析；「禁用」不等于「未加载」；「日志 mtime」不等于「程序在跑」。

---

## 结论

- 磁盘可用：**319 GiB → 825 GiB**（`/System/Volumes/Data`），使用率 **83% → 55%**，净回收 **约 506 GB** `[已验证]`。
- 名义合计 **约 635 GB**，远大于实际回收。原因不是「差一点」，而是两类口径不同：
  - `du` 计**表观大小**：APFS clone / 压缩块让同一份物理数据被多个路径各算一遍；
  - `df` 差值才是**真实占用变化**。
- 差额几乎全部集中在第 1、2 行（closeout 的 `readback` / `ditto` / `pax` 归档本质是**同一份模型 payload 的多次物化**）：
  368 G → 实际 305 G，213 G → 实际 140 G，两项名义虚高 **约 136 G** `[推算]`。
- 已单独称重项合计 **约 472 GB**；若把 `.zvec-grep` 的 24 G 名义值一并计入则约 **496 GB**。与 `df` 差值 506 GB 的残差 **约 10 ~ 34 GB**（取决于 `.zvec-grep` 的 clone 共享程度），未逐项归因 —— 期间仍有其它写入 `[推算]`。

---

## 逐项明细

| 操作 | 名义 | 实际回收 | 依据 |
|---|---|---|---|
| 1. `~/mac-local-ai-task-2026-10-12`（2026-10 一次性本地 AI 评测任务） | 368 G | **约 305 GB** | 48,106 文件 / 14,282 目录；最新活动 2026-10-28（`logs/benchq.log` 末行 `benchq 退出(窗口保持)` ⇒ 正常终止，非崩溃中断）；3 个 12-04 文件为一次性手动跑 `bench_stats.py` + `benchq_watch.py` 的产物，无自动化依赖 |
| 2. closeout 六个模型 payload | 213 G | **约 140 GB** | `model-docker-volume-readback`(88G)、`model-unique-data`(8.9G)、`ollama/`(72G)、`ditto`(21G)、`explicit-pax`(4.6G)、`Unsloth/`(19G)；前两者与 `ditto`/`pax` 是同一 payload 的读回与重打包 ⇒ 名义重复计 |
| 3. `~/Workspace/.zvec-grep` | 24 G | 未单独称重 | 模型不兼容的**死索引**：manifest 声明 `potion-code-16m-v2`（256 维），现行 `zg` 用 `embeddinggemma-300m`（768 维），`zg --status` 报 `Unavailable (rebuild required)` |
| 4. `opencode.db` 4.2G → 1.5G | 4.2 G | **2.7 G** | 见下「DB 清理」；两次 `VACUUM` 前后 `PRAGMA quick_check` 均 `ok` |
| 5. DB 观察期备份 | 4.2 G | **4.2 G** | `integrity_check` / `quick_check` / `foreign_key_check` 三检通过、孤儿 0、稳定 12 小时后删除 |
| 6. `/Users/xiamingxing/agents` 19G → 1.1G（前一日） | 19 G | **约 17.9 G** | 逐仓核对 8 个 git 克隆 `unpushed=0`；证据归档 79M + manifest |
| 7. 零散（`/private/tmp`、`storage/session_diff`、`migration-backups/v2-cutover`、`~/.config/magpie/backups`、Hermes 旧轮转） | 约 2.6 G | **约 2.6 G** | 757M + 1.1G + 657M + 72M + 9.4M |

### DB 清理（第 4 行）

- 删除 legacy `message` 表 **56,961 行** —— 与 `session_message` **完全重复**（`session_id` + 毫秒级 `time_created` 逐行一致）。
- SQLite 默认 `foreign_keys=OFF` ⇒ 删除时**级联未触发** ⇒ 补删孤儿 `part` **229,108 行**（按 `message_id` 反查已不存在）。
- **只存在于旧表的 203 个会话及其 63,439 条 `part` 完整保留** —— 去重判据只按 (会话, 毫秒时间) 命中，不做模糊匹配。
- 两次 `VACUUM` 前后 `PRAGMA quick_check` 均返回 `ok`；`foreign_key_check` 空。

---

## 依赖分析（删除前逐项执行）

- **符号链接**：无树外链接指向目标；抽检 inode 确认硬链接均在**同一树内**（不存在跨树共享 ⇒ 删一保一的风险为 0）。
- **打开句柄**：`lsof +D <目标>` 全部为空。
- **进程与调度**：`ps` 无引用；`launchctl`（system / gui 域）无相关 label；`crontab` 干净。
- **配置引用**：`mac-local-ai-task` 全机仅两处 ——
  - `~/Library/LaunchAgents/disabled/com.xiamingxing.benchq-watch.plist`（已禁用**且未加载**）；
  - `~/.config/strata/settings.json` 中的路径指针。
  - 两处均**先备份后清理**（见留档清单）。
- **closeout 六个目标**：无外部引用、mtime 均为 12-02 ~ 12-04（即本轮 closeout 自身产物，非历史资产）。

---

## 保留内容（刻意不删）

- closeout 全部**校验回执**：`verified-closure.json`、`full-readback.json`、`verified-summary.json`、`SHA256SUMS`、`receipt.txt`、`model-links.json`、各 `catalog-*` / `native-*` 目录。
- `20261202-model-mbp-docker-backup.8Z54fh52/mbp-app-data/` **8.9 G** —— 应用数据，**不是**模型权重，与上面判掉的 payload 不同类。
- `~/.lmstudio/models` **82G**、`~/.ollama` **6.8M**：本轮未动。
- closeouts 目录：`du` 口径 **245 G → 31 G**（真实回收见明细第 2 行，差值取自 `df`）。

---

## 留档清单

留档全部落在 `~` 根下，**不进仓、不进 git**：

| 文件 | 大小 | 作用 |
|---|---|---|
| `~/mac-local-ai-task-2026-10-12-inventory-20261208.txt` | 7.5 MB / 48,181 行 | 删除前的完整文件清单 |
| `~/closeout-model-payload-manifest-20261208.txt` | 56 KB | 六个 payload 的路径与体积 |
| `~/benchq-log-tail-20261208.txt` | — | 终止状态证据（末行 `benchq 退出(窗口保持)`） |
| `~/benchq-watch.plist.bak-20261208` | — | 已禁用 LaunchAgent 原件 |
| `~/.config/strata/settings.json.bak-20261208` | — | 配置原件（含被清理的路径指针） |
| `~/zvec-workspace-index-manifest-20261207.json` | — | 死索引的维度/模型声明 |

---

## 运行态验证 `[已验证]`

- `opencode v2.4.5`，服务 `http://127.0.0.1:49374` 正常应答。
- `mcp-health.sh` → **`4 pass, 0 fail, 0 skipped`**。
- 删除后**未重启服务**：该服务是会话 pty 宿主，**无 launchd 监管**，重启由外部驱动；在会话内重启会打断正在跑的任务，故留待外部时机。

---

## 回滚与留档

- **数据删除不可回滚**。本轮判掉的目录/表行均无副本（DB 观察期备份已在稳定 12 小时后删除）。
- 留档只保证**可追溯**：能回答「删了什么、当时多大、为什么判它可删」，**不保证可恢复**。
- 唯一可回滚项是两处配置：从 `*.bak-20261208` 拷回 `~/Library/LaunchAgents/disabled/` 与 `~/.config/strata/settings.json` 即可复原**指针**；但被指向的数据已删，复原后仍不可用。
- 若需重建死索引（第 3 行）：`zg --index --rebuild`（⚠ 该动作会产生嵌入开销，需当次授权）。

---

## 经验

- **表观大小 ≠ 实际占用**：APFS clone / compressed 文件让 `du` 显著高估。评估「能腾出多少」必须看 `df` 差值，不能把 `du` 加起来。
- **同名不同物**：`readback` / `ditto` / `pax` / `ollama` 看着是四份，物理上可能是同一份 payload 的四种物化 —— 先比大小与校验和，再决定删哪一个。
- **日志文件 mtime ≠ 程序最近运行**：0 字节空文件也会带 mtime。判「休眠还是活的」应以日志**内容**的时间戳为准（本例以 `benchq.log` 末行的终止标记为准）。
- **禁用目录下的 plist 不代表无引用**：`LaunchAgents/disabled/` 只是**文件位置**，仍需 `launchctl print` 在 system / gui / user 三个域逐一确认未加载。
- **多会话并发写同一文档会互相覆盖**：大段记录改用**独立文件**（本文件即因此新建），共用台账只追加必要行。
