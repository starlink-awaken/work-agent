# AGENTS.md

本地智慧大脑（local-brain）运维工作区 —— 单位个人实验网（UM870 / Proxmox）的基础设施、执行节点与自动化脚本运维仓库。愿景全貌见 `docs/ROADMAP.md`，施工总账见 `tasks/PROGRESS.md`。

## 环境拓扑（改脚本前先确认目标机器）

| 角色 | 地址 | 说明 |
|---|---|---|
| PVE 宿主 exec-host-01 | 192.168.77.10 | Web UI `:8006`，API `/api2/json` |
| vm-code-01（worker 101） | 192.168.77.11 | worker `:8080`，跑 python 任务 |
| vm-browser-01（worker 102） | 192.168.77.12 | worker `:8080`，跑 node/playwright 任务 |
| bot-01/02/03 裸机 | 192.168.77.21/22/23 | 轻量执行池（SSH 探活） |
| MBP | 192.168.77.2 | 调度雏形 + 临时 NAT 出口（**重启即失效**） |

## Setup commands

仓库无依赖清单（无 `package.json` / `pyproject.toml`），无需安装。运行前提：

- SSH 密钥：`~/.ssh/id_ed25519_um870`（仅存 MBP，勿提交）；`~/.ssh/config` 别名 `um870`
- 凭据：`.secrets/`（已 gitignore，`chmod 600`），格式 `<名称>=<值>` 单行，脚本用 `cut -d= -f2` 取值
  - `pve-token`（`agent@pve!localbrain`）/ `worker-token-101` / `worker-token-102` / `bot-passwords.txt`
- 定时任务：LaunchAgent plist 装在 `~/Library/LaunchAgents/`（**不在仓库内**）
  - `com.localbrain.daily-jobs.plist` 08:00 → `scripts/daily_jobs.sh`
  - `com.localbrain.backup-sync.plist` 09:00 → `scripts/sync-backups.sh`
  - `com.localbrain.monitor.plist` 09:30 → `scripts/um870_monitor.sh`
  - `com.localbrain.preseed-http.plist` 预置文件 HTTP 服务（8088，开机自启）
- 加载/重载：`launchctl load -w ~/Library/LaunchAgents/com.localbrain.<name>.plist`；日志在 `/tmp/localbrain-*.log`

## 常用命令

- 巡检（健康闸门，exit 0 = 全绿）：`scripts/um870_monitor.sh`
  - 覆盖：存储水位 / VM 存活 / 备份新鲜度 / 双 worker 健康 / 每日闭环结果 / bot 存活 / 还原演练 90 天
  - `~/.localbrain-bot-expected-offline` 列出**有意关机**的 bot，掉线不告警（只在日志标注）
  - `~/.localbrain-last-restore` 存 ISO 日期，演练后用 `date +%F > ~/.localbrain-last-restore` 更新
- 每日真实闭环：`scripts/daily_jobs.sh` → 末行 `DONE <summary> :: <detail>`；**有任务失败则退出码非零**（stderr 打印 `FAILED_TASKS=n`）
- 异机备份：`scripts/sync-backups.sh` → `SYNC_OK newest=...`；48h 内无新备份或源端不可达则 exit 1（**源端异常时中止，本地副本保持不动**）
- 建 VM（**改 PVE，需批准**）：`scripts/new-vm.sh <vmid> <name> <cores> <mem_mb> <disk_gb> <ip_last_octet>`
- bot 节点初始化（目标机上执行）：`scripts/bot-init.sh <bot名> [--pubkey <文件>] [--fresh-identity]`
- macOS mini 只读盘点：`scripts/mini_inventory.sh`
- 手机推送：`scripts/push_alert.sh "标题" "内容"`（未配 `.secrets/push-url` 则自动跳过）

## Project layout

- `docs/` — 架构与运维文档：`ROADMAP.md`（愿景地图 · **七域 SSOT**）、`DOC-LAYERS.md`（资料分层与权威性 · **先读**）、`VMBR1-MIGRATION-RUNBOOK.md`（沙盒网迁移步骤 · **执行前必读**）、`TASK-PROTOCOL.md`（lb-task/0.1 规范）、`SSH_ACCESS.md`、`NETWORK_SECURITY.md`、`RECOVERY.md`、`DEPLOYMENT_PLAN.md`、`WISP-CUTOVER.md`
- `scripts/` — MBP 侧运维脚本（Bash）；`scripts/tasks/` 是投喂给 worker 的任务源：`*.py` → 101，`102/*.js` → 102
- `tasks/` — `PROGRESS.md`（施工总账，每项带证据）、`USER-ACTIONS.md`（需用户动手的事：实物/凭证/家庭登记）、各类登记表与步骤卡
- `reports/` — 盘点与审计证据
- `preseed/` — Debian 预置种子与公钥（`*.seed` 含口令，已 gitignore）
- `local-brain-agent-handoff-v4/` — 原始交接包，**自带 `AGENTS.md`**（只读优先、变更机制、事实标注、交付标准）；**该目录为 L3 冻结基线**，施工依据以根目录为准；在该目录内工作时以它的规则为准

## Code style

- Bash：`#!/bin/bash` + 首行中文注释说明用途与用法
- 只读脚本用 `set -uo pipefail`（优雅降级），变更类脚本用 `set -euo pipefail`（快速失败）
- 凭据一律从 `.secrets/` 读，不硬编码、不落盘；JSON 解析用内联 `python3 -c`；`curl` 一律带 `--max-time`
- 路径基准 `$HOME/Project/work-agent`；IP 与设备名集中在脚本顶部变量，便于扩缩
- 任务脚本（`scripts/tasks/`）必须自包含、只输出**单行 JSON**（worker 按行取 stdout）
- 无 tab；注释用中文

## Testing instructions

本仓库无 CI、无测试框架。验证靠实际命令输出：

- 改 shell 脚本先过语法检查：`bash -n scripts/<name>.sh`（本机未装 shellcheck，装了可加 `shellcheck scripts/*.sh`）
- 端到端闭环看 `scripts/daily_jobs.sh` 末行 `DONE`，逐任务结果在 `~/Results/localbrain/<date>/*.json`
- 改完把**实际命令输出**登记进 `tasks/PROGRESS.md`（每行带证据），并同步 `local-brain-agent-handoff-v4/docs/07-CHANGE-LOG.md`
- **改了交接包内任何文件后必须重生成 `local-brain-agent-handoff-v4/SHA256SUMS.txt`**，否则完整性校验必然漂移（重生成命令见 `docs/DOC-LAYERS.md` §3）
- 报告事实须标注来源：`[已验证]`（真实读数）/ `[用户陈述]` / `[设计]` / `[待核实]`

## PR & commit conventions

- 提交信息用 conventional commits（仓库实际前缀：`feat:` `fix:` `docs:` `ops:` `chore:`）
- 直接提交到 `main` 并推私有远端 `starlink-awaken/work-agent`（仓库历史无特性分支）
- 提交前确认 `git status` 无意外文件：`.secrets/`、`preseed/*.seed`、`*.iso` 不得入库

## Security

- `.secrets/`、`preseed/*.seed`、`*.iso` 已 gitignore；私钥只留 MBP，`.secrets` 权限 600
- 单位业务数据不进本体系任何节点；worker 协议层拒收 `unit-restricted` / `home-private`
- 跨域通道（家庭↔单位↔云）未经明确批准不建立；未获许可不跨网路由/桥接/代理/转发
- vmbr1 迁移并验收隔离前，worker 不暴露到管理网之外
- 危险动作先获批再执行：`wipefs` `mkfs` `lvremove` `vgremove` `pvcreate`、分区清除、磁盘初始化、PVE 重装、VM 删除、`rm -rf`、改 `/etc/network/interfaces`、防火墙批量清空、关系统审计、SSH root 公网访问、刷固件/内核、一键脚本、全局 Codex 配置覆盖
- 默认只读：动硬件/网络/访问控制/软件/外部系统前，先给出「目标 + 执行路径 + 影响 + 命令 + 备份条件 + 回滚 + 验证」，等用户对**具体动作**批准
- 不把「建议」升级为「已完成」；不报告未实际执行的成功
