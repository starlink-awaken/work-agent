# 本地智慧大脑｜Agent 持续施工交接包

> **⚠️ 本包已于 2026-10-19 刷新为 v5（状态类文件），2026-10-20 再次补充。本 README 的「从哪里开始」与「不能假定」两节描述的是 2026-10-16 交接时点，现已过期 —— 见下方「现状速览」。**

**交接日期：** 2026-10-16（基线）｜ 刷新：2026-10-19（v5）｜ 最近修正：2026-10-20
**用途：** 交给获用户许可、实际可以在 MBP 或目标主机本地执行的 Codex／Claude Code／其他 Agent 继续开展建设与维护。
**核心原则：** **已核验事实**与**建议目标**分开；先只读检查、产出方案，再申请逐项变更授权。不能把聊天里写过的步骤当作已经执行。

## 现状速览（2026-10-20，取代下方旧「从哪里开始」）

| 项 | 状态 |
|---|---|
| PVE 宿主 exec-host-01 | Proxmox 9.2.2，四存储 active，防火墙 `policy_in: DROP`，`PermitRootLogin prohibit-password`，API Token 已建 |
| VM 101 vm-code-01 / VM 102 vm-browser-01 | 已上线并闭环（worker v0.2.1，lb-task/0.1）；102 已跑通 Playwright 真实采集 |
| 备份链 | PVE 21:00 keep-last=3 → 异机 09:00 → 巡检 09:30 新鲜度，真闭环已验证 |
| Bot 池 | **3/5 已装上线**（bot-01/02/03 = 77.21/22/23），bot-04/05 待装（U 盘 GRUB 项已就绪） |
| 出网 | 临时经 MBP NAT（重启即失效）；计划改用「带网口的随身 WiFi + 交换机」（`docs/WISP-CUTOVER.md`） |
| 沙盒隔离 | `vmbr1 10.77.0.1/24` 已预建，**VM 尚未迁移**；迁移 runbook 已写好（根 `docs/VMBR1-MIGRATION-RUNBOOK.md`） |
| 家庭侧 | **已盘点**（根 `reports/HOME-INVENTORY-20261020.md`）：M4 mini = M4 Pro/24G 已在跑 magpie+ollama+omlx；**Mac Studio = M5 Max/64G 且已部署另一套 work-agent**；NAS = 小米 NAS（无 SSH）；**HA 已停机** |

**当前事实的 SSOT 不在本包内**，而在仓库根目录：
`tasks/PROGRESS.md`（施工总账，每项带证据）｜ `docs/ROADMAP.md`（完成度）｜ `docs/DEPLOYMENT_PLAN.md`（部署状态）｜ `tasks/USER-ACTIONS.md`（待你动手的事）
资料分层与判读规则见根目录 `docs/DOC-LAYERS.md`。

## 从哪里开始（2026-10-16 基线原文，保留供追溯）

1. 新 Agent **先读根目录 `AGENTS.md`**（Claude Code 也可读 `CLAUDE.md`）。
2. 阅读 `docs/00-HANDOFF-BRIEF.md`，这里是单文件完整背景与最新进度。
3. 阅读 `docs/01-VERIFIED-STATE.md` 和 `docs/03-NETWORK-TOPOLOGY.md`，尤其注意 PVE 当前还没有真正的网关、Wi-Fi 驱动不可用。
4. 根据 `docs/05-NEXT-ACTIONS.md` **先做 P0 只读盘点**，不要直接创建 VM 或运行磁盘清除命令。
5. 操作前核对 `docs/06-SECURITY-APPROVAL.md`，每次变更记到 `docs/07-CHANGE-LOG.md`。
6. 第一次交接时可将 `handoff/START_HERE.md` 全文复制到新 Agent 会话。

> **注：** 第 3–4 步已完成（P0 盘点见根目录 `reports/UM870_AUDIT.md`）；第 5 步仍在执行，变更日志续写点为 `docs/07-CHANGE-LOG.md` 末尾。

## 关键入口

- PVE 管理：`https://192.168.77.10:8006`（仅在获准接入独立实验网且实际连通时）
- PVE 宿主名称：`exec-host-01`
- 家庭 HA 历史地址：`http://192.168.31.5:8123`（在家中登录过；不等于工作站可访问，**是否仍在跑仍未盘点**）
- 不要从单位业务网对上述目标做任何越权连接，不要启用跨单位／家庭桥接。

## 内容目录

| 文件 | 用途 | 权威性（2026-10-20 标注） |
|---|---|---|
| `AGENTS.md` / `CLAUDE.md` | 新 Agent 默认执行规约、最小授权、停止条件 | 现行 |
| `handoff/START_HERE.md` | 直接粘贴的新会话启动提示词 | 历史指令（第一阶段已执行完毕） |
| `docs/00-HANDOFF-BRIEF.md` | 单文档全量交接 | 2026-10-16 基线 |
| `docs/01-VERIFIED-STATE.md` | 当前已验证状态，精确到实际卷组和网络 | **活**（含 10-19 追加段） |
| `docs/02-TARGET-ARCHITECTURE.md` | 家庭、单位个人实验网络、云端的目标架构 | 设计稿（**8 层职责表 ≠ 根 7 域**，见根 `docs/DOC-LAYERS.md`） |
| `docs/03-NETWORK-TOPOLOGY.md` | 网络结构、地址、隔离、当前未联网障碍 | 2026-10-16 基线（bot 段已过期） |
| `docs/04-ASSET-INVENTORY.csv` | 可扩充、可程序解析的资产台账 | 2026-10-16 快照（19 条中仅 1 条标「实机已验证」） |
| `docs/05-NEXT-ACTIONS.md` | 分阶段任务和通过门槛 | 横幅已更新，正文复选框未回填 |
| `docs/06-SECURITY-APPROVAL.md` | 变更授权表、禁止项和验证办法 | 现行策略（逐项批准记录在 07） |
| `docs/07-CHANGE-LOG.md` | 增量施工日志（需真实操作后更新） | **活**（续写点 = 文件末尾） |
| `docs/08-DECISIONS-AND-RISKS.md` | 已决定事项、待定事项、风险登记 | 2026-10-16 基线（bot 状态已过期） |
| `docs/09-MACHINE-STATE.json` | 机器可读状态快照 | **活**（schema v2，as_of 2026-10-19） |
| `runbooks/PVE-READONLY-AND-VM-PREP.md` | 下一阶段的 PVE 只读验收与 VM 设计 | 命令可复用，参数段已过时 |
| `runbooks/SITE-LOCAL-NETWORK.md` | 临时离线网络、未来 WISP 网关验收 | 前半待执行（360 P1 未到货） |
| `runbooks/ROLLBACK-AND-BACKUP.md` | 备份恢复与回滚思路 | 现行 |
| `scripts/pve_readonly_audit.sh` | 仅打印只读系统／存储／网络诊断 | 免 token 直连兜底，可复用 |
| `scripts/macos_readonly_audit.sh` | macOS 节点基础检查，不读个人文件 | 已被根 `scripts/mini_inventory.sh` 部分覆盖 |
| `scripts/uos_readonly_audit.sh` | UOS 本机基础检查，不修改业务环境 | **从未执行**；须先获单位许可 |
| `templates/TASK-REPORT.md` | 每次施工的完成、证据、问题与下一步 | 现行（事实由根 `tasks/PROGRESS.md` 承担） |
| `templates/CHANGE-REQUEST.md` | 有副作用操作前的申请模板 | 现行（根目录暂无等价文件） |
| `archive/` | 历史版本，仅供追溯；**不可覆盖已核验状态** | 每份正文首行已加 `[历史]` 标记 |

## 立即可做／不能假定

**能立即做：** 在获准的管理环境中只读检查 PVE 存储和网络、确认现有 VM 状态、确认 ISO 是否上传、生成任务及变更提案、准备离线 Debian ISO。

**不能假定：** 家中 360 P1 已拿到单位、UOS 已接入个人实验网络、bot-04/05 已安装 Debian、HA 已启用 MCP、家里 M4 mini 已实际部署统一任务调度服务、vmbr1 已完成迁移。

> **（2026-10-19 已解除）** 「任何 VM 已建立」—— VM 101/102 现已上线并闭环，见上方「现状速览」。

**此包不包含密码、API Key、私钥、SSD 完整序列号，也不包含自动清盘脚本。**

**完整性校验：** `shasum -a 256 -c SHA256SUMS.txt`（2026-10-20 重生成，当前应全项 PASS）
