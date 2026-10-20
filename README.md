# work-agent · 本地智慧大脑 运维工作区

单位个人实验网（UM870/Proxmox）基础设施与执行环境的运维仓库。愿景总览见 `docs/ROADMAP.md`。

## 🚀 30 秒上手

```bash
ssh um870                          # PVE 宿主（密钥免密）
ssh -i ~/.ssh/id_ed25519_um870 root@192.168.77.11   # vm-code-01（任务执行）
ssh -i ~/.ssh/id_ed25519_um870 root@192.168.77.12   # vm-browser-01（浏览器）
~/Project/work-agent/scripts/um870_monitor.sh       # 手动巡检
```

## 网络地图

```
192.168.77.2   MBP（临时 NAT 出口，WISP 后撤销）
192.168.77.10  PVE exec-host-01（:8006 Web UI，防火墙白名单 77.0/24）
192.168.77.11  vm-code-01   (Debian 13.7, 6C12G64G)  worker :8080（python 任务）
192.168.77.12  vm-browser-01(Debian 13.7, 4C8G48G)   worker :8080（node/Playwright）
192.168.77.21  bot-01       (2011 mini, 4C/15G/207G)   Debian 13，仅密钥 SSH
192.168.77.22  bot-02       (2011 mini, 4C/16G/207G)   Debian 13，仅密钥 SSH
192.168.77.23  bot-03       (2011 mini, 4C/16G/312G)   Debian 13，仅密钥 SSH
192.168.77.24  bot-04       待装
192.168.77.25  bot-05       待装
10.77.0.0/24   vmbr1 沙盒网（预建未启用，VM 未迁移）
192.168.77.1   计划网关（等 360 P1 WISP）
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
