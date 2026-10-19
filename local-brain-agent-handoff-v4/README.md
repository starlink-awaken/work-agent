# 本地智慧大脑｜Agent 持续施工交接包 v4.0

**交接日期：2026-10-16（根据对话最新实际输出）**  
**用途：** 交给获用户许可、实际可以在 MBP 或目标主机本地执行的 Codex／Claude Code／其他 Agent 继续开展建设与维护。  
**核心原则：** **已核验事实**与**建议目标**分开；先只读检查、产出方案，再申请逐项变更授权。不能把聊天里写过的步骤当作已经执行。

## 从哪里开始

1. 新 Agent **先读根目录 `AGENTS.md`**（Claude Code 也可读 `CLAUDE.md`）。
2. 阅读 `docs/00-HANDOFF-BRIEF.md`，这里是单文件完整背景与最新进度。
3. 阅读 `docs/01-VERIFIED-STATE.md` 和 `docs/03-NETWORK-TOPOLOGY.md`，尤其注意 PVE 当前还没有真正的网关、Wi-Fi 驱动不可用。
4. 根据 `docs/05-NEXT-ACTIONS.md` **先做 P0 只读盘点**，不要直接创建 VM 或运行磁盘清除命令。
5. 操作前核对 `docs/06-SECURITY-APPROVAL.md`，每次变更记到 `docs/07-CHANGE-LOG.md`。
6. 第一次交接时可将 `handoff/START_HERE.md` 全文复制到新 Agent 会话。

## 关键入口

- PVE 管理：`https://192.168.77.10:8006`（仅在获准接入独立实验网且实际连通时）
- PVE 宿主名称：`exec-host-01`
- 家庭 HA 历史地址：`http://192.168.31.5:8123`（在家中登录过；不等于工作站可访问）
- 不要从单位业务网对上述目标做任何越权连接，不要启用跨单位／家庭桥接。

## 内容目录

| 文件 | 用途 |
|---|---|
| `AGENTS.md` / `CLAUDE.md` | 新 Agent 默认执行规约、最小授权、停止条件 |
| `handoff/START_HERE.md` | 直接粘贴的新会话启动提示词 |
| `docs/00-HANDOFF-BRIEF.md` | 单文档全量交接（最重要） |
| `docs/01-VERIFIED-STATE.md` | 当前已验证状态，精确到实际卷组和网络 |
| `docs/02-TARGET-ARCHITECTURE.md` | 家庭、单位个人实验网络、云端的目标架构 |
| `docs/03-NETWORK-TOPOLOGY.md` | 网络结构、地址、隔离、当前未联网障碍 |
| `docs/04-ASSET-INVENTORY.csv` | 可扩充、可程序解析的资产台账 |
| `docs/05-NEXT-ACTIONS.md` | 分阶段任务和通过门槛 |
| `docs/06-SECURITY-APPROVAL.md` | 变更授权表、禁止项和验证办法 |
| `docs/07-CHANGE-LOG.md` | 空白增量施工日志（需要真实操作后更新） |
| `docs/08-DECISIONS-AND-RISKS.md` | 已决定事项、待定事项、风险登记 |
| `runbooks/PVE-READONLY-AND-VM-PREP.md` | 下一阶段的 PVE 只读验收与 VM 设计 |
| `runbooks/SITE-LOCAL-NETWORK.md` | 临时离线网络、未来 WISP 网关验收 |
| `runbooks/ROLLBACK-AND-BACKUP.md` | 备份恢复与回滚思路 |
| `scripts/pve_readonly_audit.sh` | 仅打印只读系统／存储／网络诊断 |
| `scripts/macos_readonly_audit.sh` | macOS 节点基础检查，不读个人文件 |
| `scripts/uos_readonly_audit.sh` | UOS 本机基础检查，不修改业务环境 |
| `templates/TASK-REPORT.md` | 每次施工的完成、证据、问题与下一步 |
| `templates/CHANGE-REQUEST.md` | 有副作用操作前的申请模板 |
| `archive/` | 历史版本，仅供追溯；**不可覆盖 v4 的已核验状态** |

## 立即可做／不能假定

**能立即做：** 在获准的管理环境中只读检查 PVE 存储和网络、确定现有 VM 数量、确认 ISO 是否上传、生成任务及变更提案、准备离线 Debian ISO。

**不能假定：** 任何 VM 已建立、个人随身 Wi-Fi 已接入 PVE、家中 360 P1 已拿到单位、UOS 已接入个人实验网络、五台旧 mini 已安装 Debian、HA 已启用 MCP、家里 M4 mini 已实际部署统一任务调度服务。

**此包不包含密码、API Key、私钥、SSD 完整序列号，也不包含自动清盘脚本。**
