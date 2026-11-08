# work-agent · 本地智慧大脑 运维工作区

> 本轮筹备入口：[织星资料整合、差距与全面落地计划](docs/START_HERE.md)。Studio 配置见 [ops/studio](ops/studio/README.md)；原单位实验网运维导航保留在下方。

本仓现用于本地与云端资源规划、Studio配置、资料整理和受控运维。原单位实验网（UM870/Proxmox）的交接内容保留为历史资料，愿景总览见 `docs/ROADMAP.md`。

## 当前工作入口

- [资料与证据目录](reports/README.md)、[持续落地计划](docs/ITERATION_PLAN.md)和[本轮状态](.omo/STATE.md)。
- [Studio使用说明](docs/STUDIO_WORKSTATION.md)与[mini Docker恢复记录](docs/MINI_DOCKER_RECOVERY.md)。
- [原生巡检N2候选](ops/native-fleet/n2/README.md)、[N3离线候选](ops/native-fleet/n3/README.md)及[读者合同](docs/FLEET_CACHE_READER_PLAN.md)：候选尚未替换活跃入口。
- [完整巡检版本候选](ops/native-fleet/n4/README.md)与[安装切换计划](docs/NATIVE_FLEET_RELEASE_PLAN.md)：MBP非活跃目录已准备，尚未启用周期链。
- [人工输入与历史待办](tasks/USER-ACTIONS.md)：已完成的机器配置不再重复要求；账户、设备身份和真实业务输入各自补证。
- [Respire 共享记忆四机核验](docs/2026-11-06-RESPIRE-FLEET-VERIFICATION.md)：mini / compute-i9-01 / studio / MBP 的记忆链路与服务端现状，含 MBP 故障根因链与 macOS 27 的 launchd 域结论。
- [MBP 外置介质复位照做页](docs/2026-11-07-MBP-EXTERNAL-RESET-RUNBOOK.md)：**MBP 外置盘卡死、读写挂住时**照着做（拔插哪三个设备、顺序、禁忌）。
- [MBP 无图形会话自愈照做页](docs/2026-11-07-MBP-HEADLESS-PROXY-RUNBOOK.md)：**MBP 停在登录窗口、SSH/Tailscale 够不着或 claude 连本机被拒时**用它顶上代理 7890 与 magpie 3425。
- [MBP 的 Respire 兜底（launchd 路径）](ops/respire/launch/README.md)：该机 `crontab` 写入损坏后，supervisor 的周期引导改走 gui 域 LaunchAgent（含 `AbandonProcessGroup` 这条前提与实测回执）。

本地静态检查与被动汇总入口（无参数不连接机器）：

```sh
python3 scripts/project_check.py
python3 scripts/reports_catalog.py --check
python3 scripts/ops_digest.py
```

## 历史：单位实验网操作示例

以下为迁移前UM870交接内容，不代表当前设备可达或本轮已执行。其现场状态以新回执确认；本轮没有连接或改动单位网络，不能把下面示例当作新的执行安排。

```bash
ssh um870                          # PVE 宿主（密钥免密）
ssh -i ~/.ssh/id_ed25519_um870 root@192.168.77.11   # vm-code-01（任务执行）
ssh -i ~/.ssh/id_ed25519_um870 root@192.168.77.12   # vm-browser-01（浏览器）
~/Project/work-agent/scripts/um870_monitor.sh       # 手动巡检
```

## 网络地图

> ⚠️ **本节是历史底图，不是现状快照。** 机器现状的权威清单是 fleet-ops 生成的
> `~/Project/fleet-ops/generated/INVENTORY.md`（真源 `inventory/hosts.toml`）；本仓对它的入口与实测清单位于
> [2026-11-06 Respire 共享记忆四机核验](docs/2026-11-06-RESPIRE-FLEET-VERIFICATION.md)
> 的「2026-11-07 22:00–22:20 增量」段。**查实时状态用命令，不要读本节的快照。**

```
192.168.77.2   MBP（临时 NAT 出口，WISP 后撤销）
192.168.77.10  PVE exec-host-01（:8006 Web UI，防火墙白名单 77.0/24）
192.168.77.11  vm-code-01   (Debian 13.7, 6C12G64G)  worker :8080（python 任务）
192.168.77.12  vm-browser-01(Debian 13.7, 4C8G48G)   worker :8080（node/Playwright）
192.168.77.21  bot-01       (2011 mini, 4C/15G/207G)   Debian 13，仅密钥 SSH
192.168.77.22  bot-02       (2011 mini, 4C/16G/207G)   Debian 13，仅密钥 SSH
192.168.77.23  bot-03       (2011 mini, 4C/16G/312G)   Debian 13，仅密钥 SSH
192.168.77.24  bot-04       已装（2026-10-21 ✅ U 盘 Autoinstall 装机上线；证据 tasks/USER-ACTIONS.md #2）
192.168.77.25  bot-05       已装（2026-10-21 ✅ 同上）｜⚠ 2026-10-23 只读实测为 PBS 备份宿主 type:infra、非执行池（证据 AGENTS.md 环境拓扑表）
10.77.0.0/24   vmbr1 沙盒网（预建未启用，VM 未迁移）
192.168.77.1   随身 WiFi（CPE-S01）网关（2026-10-23 ✅ 出口切换已执行并定稿，VM101 出网已切到 .1；证据 tasks/USER-ACTIONS.md #14）
```

## 📁 目录导航

| 路径 | 内容 |
|---|---|
| `docs/ROADMAP.md` | **愿景七域完成度地图**（从这看全局） |
| `docs/DOC-LAYERS.md` | **资料分层与权威性**（先读这个，才知道哪份资料能信） |
| `tasks/USER-ACTIONS.md` | **需要用户做的事**（实物/凭证/家庭登记） |
| `tasks/PROGRESS.md` | 施工总账（每项带验证证据） |
| `docs/TASK-PROTOCOL.md` | 统一任务协议 lb-task/0.1（worker 实现） |
| `docs/SSH_ACCESS.md` | SSH 密钥/别名/应急通道 |
| `docs/DEPLOYMENT_PLAN.md` | 部署状态与待执行项 |
| `docs/NETWORK_SECURITY.md` | 网络隔离设计与防火墙规则 |
| `docs/RECOVERY.md` | 恢复/回滚手册 |
| `docs/WISP-CUTOVER.md` | 360 P1 到货切换预案 |
| `tasks/BOT-04-05-INSTALL-STEPS.md` | bot-04/05 装机步骤卡（U 盘 v2.1 全自动） |
| `reports/UM870_AUDIT.md` | 首轮盘点证据 |
| `reports/REPO-SURVEY-20261020-1921.md` | 全项目通读审计报告 |
| `local-brain-agent-handoff-v4/` | 原始交接包（含 07-CHANGE-LOG 施工记录；**L3 冻结基线**） |

## 🔧 脚本

| 脚本 | 用途 | 周期 |
|---|---|---|
| `scripts/daily_jobs.sh` | 每日真实闭环：投喂 `scripts/tasks/` 到双 worker → 归档 `~/Results` → 推摘要（**有任务失败则退出码非零**） | LaunchAgent 每日 08:00 |
| `scripts/sync-backups.sh` | PVE 备份 → MBP 异机（含宿主配置快照；源端异常时中止，保留本地副本） | LaunchAgent 每日 09:00 |
| `scripts/um870_monitor.sh` | 巡检：存储/VM/备份新鲜度/双 worker/bot 存活/演练 90 天 | LaunchAgent 每日 09:30 |
| `scripts/push_alert.sh` | 手机推送（存 key 到 `.secrets/push-url` 即启用） | 被 monitor / daily_jobs 调用 |
| `scripts/new-vm.sh` | 标准化建 VM（cloud-init+防火墙+基础包） | 按需 |
| `scripts/bot-init.sh` | bare-metal bot 节点初始化（mini 用） | 按需 |
| `scripts/mini_inventory.sh` | macOS mini 只读盘点 | 每台一次 |

## 🔐 秘密

`.secrets/`（600，已 gitignore）：`pve-token`（agent@pve!localbrain）、`worker-token-101`、`push-url`（待配置）。

## ⚠️ 红线速记

单位业务数据不进本体系任何节点；worker 协议层拒绝 `unit-restricted/home-private`。跨域通道（家庭↔单位↔云）未经明确批准不建立。vmbr1 迁移完成前，worker 不暴露到管理网之外。
