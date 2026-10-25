# 全舰队深度检查（2026-10-25）—— 只读快照与问题清单

> [已验证] 全文为 2026-10-25 下午实测（mini 本机 + SSH 只读对机）；未改任何配置、未重启任何服务。
> 仓库当时 HEAD `036e388`，工作区干净。

## 1. 仓库 / CI

- 本地 = 远端 main，无开放 PR；`project_check` PASSED；全量测试 **1902 项 OK（skipped=7）**。
- LaunchAgent 总数 38→**41**（新增 `com.fleetops.*` 2 个等，未在 AGENTS.md 登记——登记滞后，非故障）。

## 2. mini 本机（41 LaunchAgent · 35 cron）

**⚠ P1 dotfiles-drift 真漂移**（手动复跑 `sync-drift.py check` 实测）：
- 明文密钥存在于 `settings.json`（生成物）与 `settings.user.json`（源头）——「待 Phase 1 轮换后清除」，**轮换仍未做**；
- dotfiles 本地 HEAD `f1fe332a` ≠ peer `e32e1b65`（需要 git pull）。
- ⇒ 归属：**需用户动手**（轮换密钥）＋ 一条 git pull（低风险可做）。

**⚠ P1 projection-fullrefresh 每 30 分钟失败**（`~/.local/log/projection-fullrefresh.log`）：
- `post_sync_alignment: checkout_or_child_dirty` 累计 **120 次**；最后 `publish_ok` 停在 **2026-10-23 22:44Z**；
- 根因实测：`~/.local/opt/omostation-publisher/projects/omlxc` 有未提交改动 ` M src/omlxc/adapters/omlx_app.py`（并行会话的适配器工作现场），对齐检查（`status --porcelain --ignore-submodules=none`）每次都拒；
- ⇒ 归属：**并行会话问题域**（那行改动要么提交要么还原，dashboard 投影链才能恢复）。

其余 3 个非零退出服务为陈旧退出码/噪声：`zhixing-tailnet-proxy`（历史 Errno 49，现正常 listening）、`magpie-webdav`（10-22 备份 EOF 旧错误，serve 进程活）、`zhixing-dashboard`（MallocStackLogging 噪声）。

- crontab：channel_probe 判 **31/31 静态可达、0 死条目**（AGENTS.md 旧记录的 3.9 解释器死条目已修复）。
- 资源：根盘 84% 用（75G free）；内存 free 45%。

## 3. 探针判定汇总（mini，offline）

| 探针 | 判定 | 要点 |
|---|---|---|
| model_gateway | 路由名 DRIFT＝**死配置悬空 3 条，真红 0** | key 共用与否 UNDECIDED（未测对机） |
| agent_cell liveness | **RUNTIME_ZERO（真 0）** | 写方 3 cell 全冒烟；2 role 全冒烟 |
| planning | ONE_LIVE_TWO_STATIC · DESYNCED · **NO_SCHEDULER** | 老病，无恶化 |
| goal_vision | 环 I **NOT_ESTABLISHED** | 署名 8 → 裁决 0 → 改进 0 |
| card_records | **392 孤儿**，SSOT 2 行，mtime 停 38 天 | 老病 |
| channel | NOT_REPRODUCIBLE | 口径问题非故障 |
| home_domain | 报告 **STALE 10.6 天** | 停更 |
| memory / curation / kems / compute / bot / plan_coverage | 无新红 | — |

## 4. 对机快照

| 机 | 状态 |
|---|---|
| MBP | load **19–21**（bolt-74b GENERATING）· 内存 free 62% · **swap 14.5G/15G** · omlxcd 活（PID 90235）· 今日请求 60/60 全成零失败 · 盘 4% |
| studio | 闲：load 0.9 · 盘 2% · 内存 free 92% |
| y7000p | LM Studio 80 模型在线 |
| tailscale | 5 peer 全在线 |

MBP 高负载＝LM Studio 大模型生成任务（正常业务）；swap 高为历史残留（§5.64 已证）。

## 5. 问题清单（按优先级）

| # | 问题 | 归属 |
|---|---|---|
| P1 | dotfiles 明文密钥待轮换 + HEAD 与 peer 不一致 | **用户**（轮换）；git pull 可代做 |
| P1 | projection-fullrefresh 断流 2 天（omlxc 子模块脏） | **并行会话** |
| P2 | agent_cell RUNTIME_ZERO / 环 I NOT_ESTABLISHED / 392 孤儿卡 / home 停更 | 已登记老病（USER-ACTIONS 各条） |
| P3 | LaunchAgent 41 个未同步登记 AGENTS.md | 文档滞后 |

## 6. 本轮结论

无新增急性故障；两条 P1 分别卡在「用户轮换密钥」与「并行会话提交子模块改动」上，均不属本会话可单方面处置。
