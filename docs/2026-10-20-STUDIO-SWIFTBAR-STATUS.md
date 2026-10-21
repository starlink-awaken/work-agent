# 2026-10-20 Studio 与 SwiftBar 现场核验

观测时间：2026-10-20 11:14–11:19 UTC。目标是 Studio 工作站与 MBP SwiftBar 入口；仅执行登记 SSH 目标上的只读检查、Studio 健康回执刷新和已授权的 Claude Desktop 更新。完整模型名称保存在忽略的 `reports/local/2026-10-20/studio-swiftbar-audit.json`。

SwiftBar数据链交接见[独立说明](SWIFTBAR_C2_HANDOFF.md)。

Studio模型与恢复迭代记录见[当日更新](2026-10-20-STUDIO-MODEL-ITERATION.md)。

## 项目整体位置

`work-agent` 是舰队配置、资产观测、实施筹备和审议资料仓，不承载正式 OMO Ledger、Broker 或模型网关。执行面复用既有 OMO/Runtime、omlxc 与 AetherForge；Studio 只提供物理推理后端。SwiftBar 源代码权威在 MBP 的 `dotfiles`，运行入口、缓存 writer、reader 与 UI 加载状态分开核验。候选包、配置文件和历史 PASS 都不代替现场安装回执。

## Studio 当前状态

| 项目 | 现场结果 | 含义 |
|---|---|---|
| 设备 | Mac17,14 / Apple M5 Max / 64 GiB / 18 逻辑 CPU；macOS 27.0 | 与登记机型一致；根卷约809 GiB可用 |
| 应用 | LM Studio、Cursor、iTerm、VS Code、Claude 均在位；部分在用户 Applications | Claude 更新至3.1623.0；Brewfile检查通过 |
| oMLX | LaunchAgent运行；127.0.0.1:18080监听；API目录41项 | 仅验证服务和目录响应，未发起模型生成或性能评测 |
| 服务配置 | loopback、并发上限2、内存上限48 GB、关闭模型静默回退 | 符合受控物理后端基线；生产路由仍未准入 |
| 健康 | 10月20日回执：磁盘OK、HTTP可达、业务结果未测 | HTTP 200不等于功能或业务通过 |
| 备份 | 配置白名单异机恢复记录有效 | 只覆盖配置；不代表整机、数据库或异地恢复 |
| Proxy | `com.local.work-agent.studio-proxy`运行，loopback 7890有SSH监听 | 本轮未改隧道或代理配置 |

本次没有安装新的 Studio 应用。工作站清单仅 Claude 需要更新；没有关闭 Gatekeeper、更新系统、重启服务、下载模型或改生产网关。Studio 健康回执与本地被动摘要已刷新；完整模型ID和现场应用清单在忽略的私有审计文件中。

## SwiftBar 与数据链

- MBP `dotfiles` 主树 HEAD 为 `eb51d6d`，插件文件的内容 SHA-256 为 `ad991709170f6861d77b8fc8340cf93183c69c700e82a9aac216ced91fdae395`。主树保留一处与本任务无关的 `web-access` submodule dirty 状态；本轮隔离 worktree 从主树 HEAD 建立。
- SwiftBar App 和进程均在运行，但其插件目录当前只有 `ai-scene.5m.sh`、`toolchain.5m.sh`；舰队 `proxy-fleet` 菜单没有加载。
- 仓库仍追踪 `sharedconf/ClashConfig/swiftbar/proxy-fleet.30s.sh`。旧 `fleet-states` 与 `fleet-metrics` 文件存在，最近mtime分别为 10月20日18:41和18:33（上海时间）。C2 配对原因 sidecar 两个文件都缺失，不能把旧缓存读成当前受验数据。
- Dashboard、Inventory、SwiftBar 三个 reader 应共用相同 helper/policy/C2摘要与TTL语义。缺失、过期、错配和恢复阻断都显示 UNKNOWN；不得回退为0或触发网络采集。
- C2 Task2B与方案C的 installer/readback 保护合同仍未完成，状态为不可部署。当前不能把菜单链接到未验收版本，也不改变 cron、唯一 writer、通知或端口策略。通知禁用、端口探测禁用、正式周期未切换。

## 后续收口条件

1. 完成方案C的 installer/readback 同路径保护与新鲜预检，再形成新的 release 输入摘要；历史失败批次保留。
2. 非活跃安装后逐项运行3个 plan、3个 cache-only reader、2个 collect 拒绝和 wrapper 负例，并独立读回文件/权限/摘要。
3. 确认配对 reasons 数据的来源与唯一 writer 后，另行验收 SwiftBar 菜单加载和真实周期；通知与端口仍保持禁用，除非有精确授权。

当前工作目录与证据：本文件和资产观测时间已更新；Studio健康回执及被动摘要已刷新；MBP SwiftBar 主树未修改，隔离 worktree 为 `~/dotfiles-ops-worktrees/swiftbar-data-update-20261020`。现场模型目录详情仅本地保存。
