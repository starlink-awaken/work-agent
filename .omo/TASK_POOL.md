# 候选任务总表

由 `.omo/task-pool.json` 生成；执行 `python3 scripts/project_check.py` 检查一致性。61项均为候选，不能与原生生产Task混用；目标节点来自设计，实机以资产核验为准。

| ID | Wave | 候选任务 | 前置 | 状态 |
|---|---|---|---|---|
| WP-001 | B0 | 核实v2.1/三年Plan/新方案权威与批准状态 | — | planned |
| WP-002 | B0 | 核实生产代码根/状态根/安装根/服务版本 | — | planned |
| WP-003 | B0 | Workflow Mesh/Run/Claim/Lease 与双克隆权威核查 | — | planned |
| WP-004 | B0 | PEP/身份/敏感数据与Issue #4225授权冲突核查 | — | planned |
| WP-005 | B0 | 模型网关三轨/物理模型与Provider真相及Langfuse盘点 | — | planned |
| WP-006 | B0 | Cockpit、North Star、Resident、真实价值与来源链审计 | — | planned |
| WP-007 | B0 | 双工作台、Codex历史任务与配置同步边界核查 | — | planned |
| HW-P0 | B0 | 七台扩展设备(UM870+5×Intel mini+Studio)P0只读验机与贴标 | — | planned |
| SC-WP-001 | B0 | 历史愿景与正式Objective/KR只读对照 | WP-001 | planned |
| SC-WP-002 | B0 | 现有Scene/Journey全量查重、冻结核验与F01解析取证 | SC-WP-001 | planned |
| SC-WP-003 | B0 | 153条场景痛点10+3人工校准与14日轻量日志启动 | SC-WP-001, SC-WP-002 | planned |
| SC-WP-004 | B0 | 37项语义能力与Native责任及MCP供应链映射 | SC-WP-002 | planned |
| WP-008 | B0 | 合并全源证据与生成Principal决策队列 | WP-001, WP-002, WP-003, WP-004, WP-005, WP-006, WP-007, SC-WP-003, SC-WP-004, HW-P0 | planned |
| FIX-01 | B1 | 落地唯一Canonical Scene Parser消除三脚本YAML解析分裂 | SC-WP-002, WP-008 | planned |
| WP-101 | B1 | 修复授权Fence冲突(#4225)与升级HMAC/Ed25519能力签名 | WP-004, WP-008 | planned |
| WP-102 | B1 | 落地跨主机唯一Writer Broker协议与Lease Epoch屏障 | WP-003, WP-101 | planned |
| WP-103 | B1 | 固定Dev/Prod Code/State/Install三根物理隔离与launchd对齐 | WP-002, WP-008 | planned |
| WP-104 | B1 | 建立业务源新鲜度(observed_at/TTL)与STALE/UNPROVABLE投影 | WP-006, FIX-01 | planned |
| SC-WP-006 | B1 | Scene级数据域与六级敏感度PEP映射拦截与跨域/历史冻结负例回归 | SC-WP-002, WP-101 | planned |
| FIX-02 | B1 | 隔离或停用过期Langfuse v2镜像并切换轻量OTEL/Prometheus | WP-005, WP-008 | planned |
| HW-P1 | B1 | 首台Intel mini (bot-01) 安装Debian 13无头基线与独立身份 | HW-P0, WP-008 | planned |
| HW-P2 | B1 | bot-01接入control-01跑通首个无副作用文本任务与超时取消 | HW-P1, WP-102 | planned |
| WP-201 | B2 | 定义并由Principal签署首个非自建价值Golden Slice合同 | WP-008, SC-WP-003 | planned |
| SC-WP-005 | B2 | 完成选中Golden Slice的正式Scene Card转换前置检查 | SC-WP-003, SC-WP-004, FIX-01 | planned |
| WP-202 | B2 | 打通Signal→Mesh→Worker→Evidence端到端可回放执行链 | WP-102, WP-201, SC-WP-005 | planned |
| SC-WP-007 | B2 | 建立Outcome/HumanVerdict与净注意力账本只读投影适配 | SC-WP-005, WP-104 | planned |
| SC-WP-009 | B2 | GS-RESEARCH (OPP-RES-001) 公开资料深度研究简报实证试点 | WP-202, SC-WP-006, SC-WP-007 | planned |
| SC-WP-010 | B2 | GS-CODE (OPP-ENG-001) 自有非OMO项目Issue隔离修复试点 | WP-202, SC-WP-006, SC-WP-007 | planned |
| WP-203 | B2 | 独立核验Golden Slice并采集Principal HumanVerdict与时间账 | SC-WP-009, SC-WP-010 | planned |
| WP-301 | B3 | Mac Studio M5 Max (64G/1T) 硬件验收与14B-32B本地隔离基准 | HW-P0, WP-008 | planned |
| WP-302 | B3 | AetherForge逻辑别名、omlxc物理落位与Magpie额度Shadow收敛 | WP-005, WP-301 | planned |
| WP-303 | B3 | Studio主力推理分流(2路并发)与断网零静默云回退Canary试运行 | WP-301, WP-302, WP-101 | planned |
| WP-304 | B3 | 本地/云端/人工三路径吞吐、能耗与单位有效成果成本(TCO)独立评估 | WP-303, WP-203 | planned |
| FIX-03 | B3 | 实施70%产品价值轨/30%研究探索轨配额硬门禁与两周熔断器 | WP-304 | planned |
| HW-P3 | B4 | UM870安装Proxmox VE及创建code/browser隔离VM与私网防火墙 | HW-P0, WP-102 | planned |
| HW-P4 | B4 | 向UM870沙盒VM派发可信代码与网页抓取任务并验收SSRF/重定向阻断 | HW-P3 | planned |
| HW-P5 | B4 | 按serial=1滚动部署bot-02(资料)/bot-03(采集)/bot-04(测试)/bot-05(冷备) | HW-P2, HW-P4 | planned |
| WP-401 | B4 | Codex/Claude/Multica标准TaskEnvelope适配与R3高危权限物理隔离 | WP-101, WP-102 | planned |
| WP-402 | B4 | 多Worker独立Clone/WIP队列/Lease超时回收防踩踏机制 | WP-401, HW-P4 | planned |
| WP-403 | B4 | 受限主动发现(Resident/bot-01)+提案去重+注意力预算(≤5条/日)节流 | WP-401, SC-WP-007 | planned |
| FIX-04 | B4 | 落地MCP/Skills供应链六要素Manifest Diff锁死与热更新阻断器 | SC-WP-004, WP-401 | planned |
| FIX-05 | B4 | 落地五维独立验证盲审管道(屏蔽Implementer自评+反事实探针注入) | WP-402, SC-WP-010 | planned |
| WP-404 | B4 | 多Agent五维独立验证Oracle与MCP供应链投毒/扩权对抗回归 | FIX-04, FIX-05, WP-403 | planned |
| SC-WP-011 | B4 | 家庭纪实校订(OPP-WRIT-001)/亲子共读(OPP-FAM-001)手工优选对照实验 | SC-WP-005, SC-WP-006, WP-203 | planned |
| SC-WP-012 | B4 | 个人日报提醒(OPP-LIFE-001)的干扰计时、Quiet Hours与一键暂停实验 | WP-403, SC-WP-007 | planned |
| WP-501 | B5 | 全节点健康四分面(Node/Service/Data/Outcome)纳管与M4 mini韧性验证 | WP-104, HW-P5 | planned |
| WP-502 | B5 | 家庭M4 mini与单位128G MBP双工作台配置同步与跨端长任务续接 | WP-007, WP-102, WP-402 | planned |
| WP-503 | B5 | 小米NAS 8TB (15m DB快照)与P10 6TB脱机冷备一致性恢复演练 | WP-103, WP-501 | planned |
| WP-504 | B5 | MOS/GBrain 8态记忆生命周期、来源时效与多主体权限边界治理 | WP-104, SC-WP-006 | planned |
| SC-WP-008 | B5 | Cockpit七类场景覆盖率(COV-D/V/O/S/R/H/U)只读钻取视图集成 | SC-WP-004, SC-WP-007, FIX-01 | planned |
| FIX-06 | B5 | 落地记忆秒级逻辑撤回、派生索引清理与Tombstone备份防复活机制 | WP-503, WP-504 | planned |
| FIX-07 | B5 | 合成日志1k/10k/100k事件回放压测、增量Checkpoint与半行损坏隔离 | WP-102, WP-503 | planned |
| FIX-08 | B5 | 落地三级Kill Switch、开放格式无密导出与可信受托人离线接管手册 | WP-502, WP-503 | planned |
| HW-P6 | B5 | UM870冷备控制VM(vm-control-recovery)单主接管演练与HA独立性验证 | HW-P5, WP-503 | planned |
| WP-601 | B6 | 滚动28天真实业务价值归因(COV-H/U)、净注意力账与TCO总复盘 | WP-203, WP-304, WP-501, SC-WP-011, SC-WP-012 | planned |
| SC-WP-013 | B6 | 试运行场景CONTINUE/REDESIGN/DOWNSHIFT/PAUSE/RETIRE五态裁决 | SC-WP-008, WP-601 | planned |
| WP-602 | B6 | 冗余Gateway/僵尸Agent/未用MCP/过时Dashboard退役清理提案 | WP-601, SC-WP-013 | planned |
| HW-P7 | B6 | 异构算力池真实负载水位、电耗噪音与并发配额终审定型 | HW-P6, WP-304 | planned |
| WP-603 | B6 | 全链权限/故障恢复/状态真相/人本体验独立总审议 | WP-503, WP-602, FIX-06, FIX-07, FIX-08, HW-P7 | planned |
| SC-WP-014 | B6 | 第二业务领域复用同一控制链验证与场景组合正式准入审计 | SC-WP-013, WP-603 | planned |
| WP-604 | B6 | Principal签署正式基线接受回执、锁定Root Pin与可撤回归档 | WP-603, SC-WP-014 | planned |
