# 愿景路线图（Vision → 现状 → 缺口）

**更新：** 2026-10-20 ｜ 来源：handoff `docs/02-TARGET-ARCHITECTURE.md` + 实际施工进度

## 七大域完成度

| 域 | 愿景角色 | 现状 | 完成度 | 下一milestone |
|---|---|---|---|---|
| **单位实验网** (UM870) | 重型隔离执行：代码 VM + 浏览器 VM | PVE 9.2 + 双 VM + worker 闭环 + 全套安全(防火墙/密钥/Token)+ 双机每日调度 | **80%** | vmbr1 迁移（**不可信负载前必须**）；2FA |
| **家庭调度** (M4 mini / Mac Studio) | 主控制面：身份/任务状态/审批/模型路由 | **已盘点且已在运行**（2026-10-20）：M4 mini = M4 Pro/24G，跑 magpie + cockpit-mcp + aetherforge 网关 + ollama(4 模型) + omlx-embed，并提供 Tailscale exit node；**Mac Studio = M5 Max/64G，已部署另一套 work-agent**（releases/ededb1300e66，studio health/snapshot/proxy/omlx） | **70%** | 三条 agent 线分工已收敛（2026-10-21）：**主控 = M4 mini，Mac Studio 定位纯推理节点**；待办转为统一告警出口与端口注册表消歧 |
| **推理面** (MBP / 家庭算力) | 主模型服务 | **算力主要在家庭侧**：studio M5 Max/64G + mini M4 Pro/24G(ollama 4 模型 + omlx-embed + LM Studio)；MBP 另有 omlx:8000 + ollama + LM Studio | ~70% | 模型路由与任务面打通；studio↔单位侧算力调度边界待定 |
| **Bot 池** (5×Intel mini) | 轻量执行×4（监测/采集/预处理/测试/冷备）＋ **1 台 PBS 备份宿主** | **5/5 已装上线**（2026-10-21 实测 77.21–25 全部 SSH 可达）：bot-01/02/03（Debian 13，仅密钥 SSH，纳入 TCP:22 存活巡检，bot-03 已验证 U 盘 v2.1 全自动装机）、bot-04/05（2011 mini · i5-2520M · 16G，U 盘 Autoinstall 全自动）；预期离线名单已清空。**权威清单见 `scripts/ops_engine/config/ops_config.json` 的 `bots_fleet`（单位域只读采集清单，已获单位域授权）**；⚠ **2026-10-23 订正（§5.39）**：**bot-05 实测是 PBS 备份宿主**（跑 `proxmox-backup-api`/`proxmox-backup-proxy`、监听 `:8007`、**没有 lb-worker 目录**）⇒ **它不是 worker**，已移出 `bots_fleet`（改登记为 `nodes` 里的 `type: infra`）⇒ **执行池 4 台**，但**在监控覆盖内不变**；`config/assets.json` 的 `intel-mini-01..05` **就是本池这 5 台**（§5.40 逐机实测确认：`intel-mini-0N` ＝ `bot-0N`，machine-id 一一对上）⇒ 它们的 `domain` 已由 `home` 订正为 `work_lab`（原先是把「家庭域以后要接入」这个**计划态**当成了事实态）；逐机锚点见 `config/machine-anchors.json`（11 条，全部实测） | **85%** | 角色分配（哪台干什么）——随出口切换一并定 |
| **IoT/HA** (独立盒子) | 白名单家庭自动化 | **HA 盒子已停机**（192.168.31.5 全端口关闭，无 mDNS 广播）；网内 IoT 实为美的设备、小爱传感器、小米音箱等 | 10% | 确认 HA 是否复启；补 IoT 清单 |
| **存储** (NAS+外置) | 原件/归档/异地备份 | **小米 NAS `minasc74188` 在线**（80/443/5000/445，**无 SSH**）；另有 mDNS 设备 `SMARTSTORAGE` 待确认。当前异机备份仍只有 MBP 一份。**资产登记与实测见 `config/assets.json` 的 `nas` 项**（本行不重复登记规格） | 25% | NAS 只能 Web/SMB → 不能直接 rsync，第三副本方案需改（studio 快照机制 or SMB 挂载） |
| **云端** (7-10 VPS) | 公网入口/监测/回调 | 可从 `~/.ssh/config` 直接反查：`bwg2` `bwg3` `tencent-sh` `tencent-sv` `gcp` `aly` `bj-aly` `bd-bj` `hk-vm` 等 **9+ 台已在用** | 40% | 逐台登记用途与到期时间 |

**横向：** 单位网=家庭网=云端 目前互不相通（符合合规分阶段）。跨域协作的**统一任务协议**已在架构文档定义状态机，worker 是第一个雏形节点。

## 还能做什么（不需要新硬件/授权的）

| 可做项 | 服务于哪个域 | 说明 |
|---|---|---|
| **统一任务协议 v0** | 全部 | ✅ 已完成 —— `docs/TASK-PROTOCOL.md` 落成，worker 对齐（幂等/数据分级/metrics/health） |
| **bot 节点配置模板** | Bot 池 | ✅ 已完成 —— `scripts/bot-init.sh`（身份唯一/镜像/时钟/SSH 加固/指纹输出） |
| **MBP 本机推理服务盘点**（只读） | 推理面 | ✅ 已完成 —— omlx:8000 + ollama + LM Studio 已有，登记不重建 |
| **README 导航** | 工程 | ✅ 已完成 |
| **worker 观测增强** | 执行面 | ✅ 端点已有（`/metrics`）；⏳ 巡检脚本尚未采集该指标 |
| **vm-browser-01 冒烟** | 执行面 | ✅ 已完成 —— Playwright 真实采集 10 条/1s |
| **vmbr1 迁移 runbook 编写** | 单位实验网 | ✅ 已完成 —— `docs/VMBR1-MIGRATION-RUNBOOK.md`（含 3 个阻断项：ipset 写死旧 IP / VM 级 .fw 放行源 / MBP 缺路由且流量会走单位办公网网关）；⏳ 执行待批准 |
| **任务协议 v1 预留字段落地** | 全部 | `caller / allowed_capability / tool_version / approval_ref / lease / deadline` 现为占位，等主调度面落地 |
| **worker 对外加固** | 执行面 | worker 目前明文 8080，仅 LAN 内；对外前必须 HTTPS + 认证 + vmbr1 |

## 决策待定（需要用户输入才能动）

| 决策 | 卡在哪 |
|---|---|
| 跨域通道形态 | 家庭↔单位要不要通？Tailscale/frp/纯手动文件摆渡，取决于单位红线尺度（待用户确认单位政策） |
| 主调度中心落地形态 | M4 mini 上跑什么（取决于 #5 盘点：已有服务优先复用） |
| 第三副本去向 | NAS vs VPS（取决于 #7/#10 盘点） |
| bot 池第一批任务分工 | 取决于 mini 实际硬件（老旧程度决定角色） |

## P4 联动决策（2026-10-19）：第五台 mini = PBS 备份机

mini 到位后，"冷备"角色升级为 **Proxmox Backup Server**：
- 相比 vzdump+rsync：增量/去重/校验/单文件还原/保留策略原生
- 异机属性天然满足 3-2-1（当前 MBP 副本为同站点过渡）
- 迁移路径：mini 装 PBS → PVE 加 PBS 存储 → 改备份任务 target → 跑一次真实还原演练 → 撤 rsync 链
