# 本地与云端资源盘点及持续运维建议

盘点日期：2026-10-19。现场事实时间：2026-10-19 22:26–22:29 CST（UTC 14:26–14:29）。执行主机：`Mac-mini`。本报告仅做只读发现与规划；未修改目标系统、重启服务、调用模型、运行基准、安装、创建云资源或执行测试。

## 1. 已确认范围与状态口径

- **现场核对**：mini 本机，以及已登记、已授权的 `mbp`、`studio` SSH；仅读取型号、CPU、内存、系统、文件系统容量、挂载卷、Time Machine 目的地、LaunchAgent 名称/状态和 WorkAgent 顶层回执文件时间。
- **记录确认**：`~/.ssh/config` 的 Host/HostName/User/ProxyJump/Port 白名单；本仓资料、`~/local-ops` 的已存在配置及维护记录。
- **UNKNOWN**：未现场读取；SSH 别名存在不等于在线、仍归用户所有、费用正常或允许运维。后续已按用户补充授权连接9个已登记云别名；未登录y7000p/embp2014/Intel mini/NAS/UM870，也未扫描网段或端口。
- 单位实验域与家庭域分别登记。UM870 旧记录的 `192.168.77.*` 不成为本轮跨域操作授权；HA 和生产服务未触碰。

## 2. 本地算力、硬件与角色

| 资产 | 本轮可达状态 | 算力/系统事实 | 存储事实 | 角色与配置权威 |
|---|---|---|---|---|
| mini / `Mac-mini` | 现场本机 | Mac16,11 / M4 Pro / 24 GiB / 12核；macOS 27.0 26A428 | 系统卷容器460 GiB、可用101 GiB；Model 931 GiB、可用640 GiB；Lex 1.9 TiB、可用1.6 TiB | 代理与常驻备用门面、保留模型、Studio配置异机副本；既有 `local-ops` 与正式网关配置负责运行，本仓维护Studio接入资料 |
| MBP / `mbp` | SSH成功 | Mac17,6 / M5 Max / 128 GiB / 18核；macOS 27.0.1 26A434 | 系统卷容器1.8 TiB、可用324 GiB；Model已挂载，容量本轮未取 | 现有主控/开发及推理服务；`local-ops/config/aictl/services.yaml`、正式 `omlxc` 与 AetherForge 为各自权威 |
| Studio / `ai-infer-01` | SSH成功 | Mac17,14 / M5 Max / 64 GiB / 18核；macOS 27.0 26A425 | 系统卷容器926 GiB、可用812 GiB；MOVESPEED、SHAREDMODEL、SHAREDWORK已挂载，容量本轮未取 | 物理推理节点；`config/studio.json` 管声明、原生oMLX管后端；仍是shadow，未据此宣布生产准入 |
| y7000p | UNKNOWN，未连接 | 2026-10-11记录：i7-14700HX / RTX4070 Laptop / 48G / Win11 build26300 | 旧记录F盘6%、H盘7%剩余；不能当作当前容量 | 游戏/开发/实验与LM Link池；`local-ops`维护记录、aictl节点配置；共享mini代理 |
| embp2014 / embp2014-ts | UNKNOWN，未连接 | 已登记为爱人办公机；准确型号、内存、CPU本轮UNKNOWN | UNKNOWN | 2026-10-11接入记录；办公可用性优先，不能自动纳入后台批处理 |
| 5台旧Intel Mac mini | UNKNOWN，尚缺逐机身份 | 数量和Bot池目标来自本仓ROADMAP；每台型号/CPU/RAM/系统UNKNOWN | UNKNOWN | 只作为待登记候选；尚无每台已授权地址与接入证据 |
| NAS | UNKNOWN，未连接 | 型号、内存、RAID/文件系统及硬盘健康UNKNOWN | 冗余、独立副本、可恢复性UNKNOWN | 本仓B5存储/备份待核；不能因历史归档提及NAS而算作第三副本已交付 |
| UM870 / exec-host-01（单位实验域） | 本轮UNKNOWN，未连接 | 2026-10-16记录：Ryzen7 8745H 8C16T / 29GiB / PVE9.2.2 | 历史Kingston1TB、Lexar2TB；local/local-lvm/backup-staging/vm-fast | `reports/UM870_AUDIT.md`仅历史证据；需独立域授权后再复核 |
| UM870 VM101 / VM102 | 本轮UNKNOWN，未连接 | 2026-10-17追加：Debian13.7；101=6C12G，102=4C8G | 101=64G thin、102=48G thin；历史VM101备份362M并做VM199还原演练 | 历史主机内VM，不另计为物理硬件；网关缺失/NTP未同步是旧记录，当前未知 |

容量来自 `df -h` 的文件系统视角，APFS系统卷Used不代表整个容器总占用，Avail才是当时可用空间。CPU核数不是吞吐或可用并发。Studio两并发、48GB内存上限、16K上下文是配置约束，尚无生产质量、P95、能耗和TCO结论。

## 3. 云资源发现清单

当前 `~/.ssh/config` 登记以下 **9个云别名**；未调用云控制台/API；用户补充授权后已在22:28 CST做一次轻量SSH核对：8个成功，gcp连接超时。仍不据此判定付费实例完整性、续费或业务服务健康。此处不复制公网地址，运维人员从本机SSH配置定位即可。

| 别名 | 本地登记用户 | 记录中的提供方/角色 | 费用、续费与控制台规格 |
|---|---|---|---|
| tencent-sh | root | 别名提示腾讯/上海；实际区域须账单或实例ID确认 | 全部UNKNOWN |
| tencent-sv | root | 别名提示腾讯；区域未验证 | 全部UNKNOWN |
| gcp | xiamingxing725 | 别名提示GCP；项目/区域未验证 | 全部UNKNOWN |
| aly | root | 别名提示阿里云；实例归属未验证 | 全部UNKNOWN |
| bj-aly | root | 别名提示阿里云/北京；未验证 | 全部UNKNOWN |
| bd-bj | root | 别名提示百度/北京；未验证 | 全部UNKNOWN |
| bwg2 | root | 既有维护记录关联搬瓦工/KiwiVM | 全部UNKNOWN |
| bwg3 | root | 既有维护记录关联搬瓦工/KiwiVM | 全部UNKNOWN |
| hk-vm | root | 2026-10-10记录：代理LB成员/AI备用，1T月流量；地理归属有争议 | 本轮UNKNOWN；旧流量额度不可用于当前预算 |

云清单补全必须把 `asset_id → provider账户/项目 → instance_id → SSH别名` 对齐，登记付费周期、到期、预算上限、计费流量、快照费用、owner、作用域和退出方案。别名名中的区域和旧IP定位都不作为区域权威。`local-ops` 2026-10-09/10记录曾引用 `fleet.yaml`、fleet-watch/metrics；本轮在已检查的local-ops配置、mini的 `~/.config/fleet.yaml`、`~/.config/fleet/fleet.yaml` 等位置未找到该权威文件，不宣称全机不存在。下一轮应先定位实际运行副本与最后成功回执，不建立竞争台账服务。

云端运维边界：已对去重后9个登记端点做一次轻量只读SSH；不新增实例/云GPU、不续费/释放、不调整公网入口、防火墙或代理，不触发付费模型回退。Studio的 `cloud_fallback=disabled-unless-explicitly-authorized` 保持为准入约束。

## 4. 监控、备份、恢复的事实与差距

| 项目 | 本轮事实 | 尚缺证据 / 下一步 |
|---|---|---|
| Studio健康 | `studio-health`在launchctl登记；`health-latest.json` mtime为2026-10-19 14:25:54Z | mtime只证明文件更新，本轮未读回执内容；应由现有健康命令汇总age、磁盘、模型盘UUID、固定SHA和后端状态，连续失败再告警 |
| Studio后端/代理 | `studio-omlx` PID19662，last exit0；`studio-proxy` PID12211，last exit-15 | 有PID不代表端到端健康；-15为历史last exit，不能直接判当前失败。本轮未调用模型或重启 |
| mini服务 | AetherForge PID1412；Studio拉取与magpie-prune已登记但当时无PID、last exit0 | 定时任务无PID可正常；需最新成功时间、manifest完整性与失败告警，不能据exit0推断最新备份完成 |
| MBP服务 | AetherForge PID43114；omlxc PID76261，历史last exit-15；watchdog登记 | 本轮不验证Broker/网关功能，运行pin及配置摘要由正式项目完成对账 |
| Time Machine | mini与Studio：`No destinations configured`；MBP：本地HD目的地、quota595GB | MBP目的地存在不代表最近成功、盘在线或恢复成功；需最后成功备份和抽样恢复。mini/Studio需经决策配置独立目标 |
| Studio配置副本 | README记录Studio每日03:15追加快照、mini03:30拉取、ignore-existing/SHA核对；本轮Studio `config-snapshots`存在、mini `backups`存在 | 目录存在不代表完整、最新或可恢复。本轮未重做校验；既有记录只覆盖配置隔离恢复，不覆盖权重、私钥、完整认证和整机 |
| prune/冷备 | mini和MBP都登记magpie-prune；Lex已挂载 | 未执行prune。迁移原件、唯一冷模型及口令离线可得性需保护；先确认独立副本和恢复，再讨论保留策略 |
| NAS/云备份 | 本轮没有当前运行证据 | 不能把同一4TB盘的不同APFS卷算独立备份；NAS和异地副本仍UNKNOWN |

Studio用户LaunchAgent依赖用户登录；FileVault冷启动需解锁，完整断电恢复未验证。mini同时承载代理与Studio配置副本，是共同依赖；NAS/云未落实前，同域双机不构成异地恢复。当前不要为了监控另建dispatcher/生产任务库/模型网关。

## 5. 最小持续落地机制

以下是待实施工作包，不把建议写成已运行自动化。

1. **F0，立即完成资料归一**：在work-agent维护资产索引，逐资产记录 `asset_id/domain/owner/authority_path/ssh_alias/role/observed_at/reachability/status/next_action`。敏感地址、账户与回执放 `reports/local/`；Git仅放别名和脱敏结论。正式任务由既有OMO Broker登记，本仓只放候选引用。
2. **F1，复用现有只读观测**：mini/MBP复用 `local-ops` 的fleet/menubar采集，Studio复用health与snapshot。先找回云 `fleet.yaml` 的实际运行权威和缓存；按目标白名单采集，不让缺凭据进入登录循环。每条结果区分 `OK/UNREACHABLE/UNAUTHORIZED/STALE/UNKNOWN`，留超时、退出码、时间与来源。
3. **F2，备份先验收**：Studio→mini配置副本继续保持追加、不删除。补一个明确manifest与抽样恢复回执；再决定mini/Studio Time Machine目标及NAS/异地副本。验收包括旧版本恢复、文件散列、恢复依赖、加密口令离线可得性；未通过不启用新的清理任务。
4. **F3，云台账与费用**：逐云别名取得对应资产授权、实例ID和脱敏账单导出，复用本轮系统盘点并补控制台身份对账；为每账户标明预算/续费日/流量上限/快照成本与通知接收人。未取得则维持UNKNOWN，不开云GPU或自动回退。历史root登录登记应形成凭据/权限评审候选，未经批准不改SSH。
5. **F4，候选硬件先单台试点**：5台Intel mini先贴唯一ID和机型/内存/磁盘标签，确认归属、供电、地址、系统与抹盘边界；只选一台做轻量执行试点，再扩容。UM870与VM只在单位实验域独立授权后复查NTP/出口/备份；不拿家庭代理打通单位网络。
6. **F5，容量与调度**：mini优先代理/向量/观测与备份，Studio优先受管推理，MBP保留交互开发，y7000p是否跑GPU作业由用户使用窗口决定。性能评测与编译分窗口，先拿真实任务、功耗、内存峰值和失败率再决定模型放置；不能按RAM简单排名或默认全部常驻。

建议频率：已有健康采集15分钟保持；每日汇总最后成功备份/磁盘/过期回执；每周核资产差异与云费用；每月抽样恢复；搬盘/版本/代理变更后核配置摘要、卷UUID、权限及端到端回执。新增计划任务、告警发送、超出本轮轻量SSH范围的云操作与付费操作仍需按具体目标和动作获得授权后实施。

## 6. 可复现来源与验证边界

- 入口：`AGENTS.md`、`docs/START_HERE.md`；声明：`config/studio.json`；运行说明：`ops/studio/README.md`；存储：`docs/STORAGE_LAYOUT.md`；候选资源：`docs/ROADMAP.md`。
- 历史实验域：`reports/UM870_AUDIT.md`（2026-10-16首轮、2026-10-17追加；以追加记录修正首轮无VM结论）。
- 既有运维：`/Users/xiamingxing/local-ops/README.md`、`config/aictl/services.yaml`、`services.macmini.yaml`、`maintenance/2026-10-11-y7000p-management.md`、`2026-10-11-embp2014-onboarding.md`、`2026-10-09-bar-and-compute-overhaul.md`、`launchd/mini/com.local.magpie-backup-prune.plist`。
- 登记入口：本机 `~/.ssh/config` 仅提取连接元数据，未读取私钥、令牌、认证环境值。
- 本轮命令：`date -u`、`hostname`、`sysctl -n hw.model machdep.cpu.brand_string hw.memsize hw.physicalcpu hw.logicalcpu`、`sw_vers`、`df -h`、`ls /Volumes`、`tmutil destinationinfo`；远端仅 `ssh -o BatchMode=yes -o ConnectTimeout=6 -o StrictHostKeyChecking=yes mbp|studio`。辅助Python只列白名单目录条目、mtime和过滤后的launchctl标签，不输出环境或完整配置。
- 远端事实与文件时间证据不能代替业务验收；本轮不运行tests/lint/build或性能检查，不宣称全舰队纳管、备份完全可恢复、云预算已落实。


## 7. 用户补充授权后的云端现场核对

观测时间：2026-10-19 22:28:13–22:28:21 CST。先按SSH配置HostName去重，9个目标互不重复；每条连接 `BatchMode=yes`、`ConnectTimeout=6`、`StrictHostKeyChecking=yes`，由本机subprocess强制15秒总超时。仅读取CPU名称/vCPU、MemTotal、根盘容量、os-release和uptime，不读取业务配置或日志，不查询GPU、不跑负载。

| alias | SSH结果 | vCPU / OS可见RAM | 根盘总量 / 可用 | 系统 | 运维处置候选 |
|---|---|---|---|---|---|
| tencent-sh | 成功 | 2 / 1.92 GiB | 49.10 / 43.31 GiB | Rocky Linux9.4 | 补实例ID、业务依赖、补丁/备份/账单 |
| tencent-sv | 成功 | 2 / 3.63 GiB | 58.94 / 52.15 GiB | Rocky Linux9.4 | 同上 |
| gcp | 连接超时，exit255 | UNKNOWN | UNKNOWN | UNKNOWN | 先核控制台实例状态/地址/授权防火墙；不反复登录或改主机密钥 |
| aly | 成功 | 2 / 1.70 GiB | 39.99 / 35.80 GiB | CentOS Linux8 | 系统生命周期与安全维护优先评审；先确认服务/备份/回退再安排迁移 |
| bj-aly | 成功 | 2 / 1.67 GiB | 39.84 / 36.15 GiB | Rocky Linux9.4 | 补实例ID、业务依赖、补丁/备份/账单 |
| bd-bj | 成功 | 2 / 1.92 GiB | 39.26 / 32.25 GiB | Rocky Linux9.4 | 同上 |
| bwg2 | 成功 | 2 / 1.00 GiB | 18.20 / 13.58 GiB | AlmaLinux9.7 | 小内存基础节点；不按现规格安排大模型 |
| bwg3 | 成功 | 2 / 1.00 GiB | 18.20 / 15.68 GiB | AlmaLinux9.8 | 同上 |
| hk-vm | 成功 | 1 / 0.94 GiB | 19.58 / 16.69 GiB | Debian12 | SSH locale警告但命令成功；地域/流量/续费仍待账单核验 |

以上为访客操作系统可见资源；CPU品牌字符串表示宿主暴露型号，不等于独占物理CPU。8台合计15个可见vCPU、约13.77GiB可见RAM，不能当成单机可互换算力，也未证明有GPU。报告前表的UNKNOWN仅指费用/控制台身份；现场规格以上表为准。

最小资源规划：先维持现有代理/公网入口角色，另以现有监控体系核告警能力；本轮不新增业务。小内存云机优先候选公网回调、轻量探活、受限中继；模型推理留给已登记本地节点。能否放加密异地备份取决于流量预算、保密范围、独立存储及实际恢复，现阶段不把任何云机记为备份完成。

连接元数据与结构化观测摘要保存在ignored路径 `reports/local/fleet-20261019.json`，不得上传。当前云服务健康、快照/恢复、系统补丁、计费与续费仍UNKNOWN。没有把gcp超时解释成实例不存在或用户欠费。
