# 2026-10-19 现场核验与缺口

证据分级：`VERIFIED` 是本轮真实读取或隔离复现；`HISTORICAL` 是原仓记录；`UNKNOWN` 尚无足够现场证据；`PROPOSED` 是后续设计。本报告不将历史记录转成当前部署事实。

## 当前事实

| 对象 | 状态 | 证据与限制 |
|---|---|---|
| mini | VERIFIED | Mac mini M4 Pro / 24 GB；当前操作发起点 |
| mbp work-agent | VERIFIED | 源 main 初始 SHA `561cac9`；已有私有 `starlink-awaken/work-agent`，本轮复用 |
| 本地复制 | VERIFIED（工程文件） | Git 历史、代码、文档、原本忽略的本地运维文件已复制；ISO 另作传输验收 |
| Studio | VERIFIED（硬件/SSH） | M5 Max / 64 GB / 1 TB 级内盘；当前 user 为 xiamingxing，原无 CLT/Homebrew |
| Studio 安全基线 | VERIFIED（初始） | FileVault/SIP/Gatekeeper 开启；防火墙关闭、sleep=1、无 Time Machine 目标；最终状态见配置回执 |
| Workspace | VERIFIED（代码存在） | mini/mbp 均有既有 Workspace；正式 OMO/omlxc/AetherForge 应在原项目治理下扩展 |
| UM870/两 worker | HISTORICAL | 源仓记录 PVE、双 VM、公开任务、恢复和告警演练；本轮未登录单位网重新验收 |
| bot 池 | HISTORICAL/UNKNOWN | 源仓 bot-01 为 2011 年旧 mini、安装暂停；v3.3 假定五台 2018 同配置，不能照抄重装 |
| MBP 模型端点 | VERIFIED（目录可读） | 原 :8000 可返回已有模型别名；不代表 Studio 接入、质量、权限及云端回退验收通过 |

## 需要前置解决的实质问题

| ID | 级别 | 已验证缺口 / 影响 | 证据 | 最小验收 |
|---|---|---|---|---|
| GAP-01 | P0 | 编排 owner/verifier 脚本只 echo；未执行真实 Agent 或验收却出 PASS | v3.3 `dispatch_single_task`；隔离 readonly WP-001 复现 `VERIFIED_PASS` | 未运行 oracle 永不 verified；非零/无输出/缺证据都失败 |
| GAP-02 | P0 | dry-run 写入 completed_tasks，包内预置 61 条演示完成记录 | 隔离 dry-run WP-101 后完成账本出现该项 | dry-run 对权威 ledger 零写；演示账本不导入生产 |
| GAP-03 | P0 | dispatcher 未核查实际前置完成；任意非空 approval 字符串可授 execute；默认共享签名串 | 代码读取，未在生产执行 | 逐项查原生 dependency、签发者、scope、target、有效期和一次性消费 |
| GAP-04 | P0 | 自建扁平 YAML 解析器不兼容既有嵌套/多文档语义；bool('false') 为真 | 合成卡 `gate_approved: 'false'` 返回 `ADMITTED_CANARY` | 复用原生 schema，严格类型；三读取方 canonical body 一致 |
| GAP-05 | P0 | Broker 只有进程内字典；重启归零，同 epoch 旧 owner 可提交 | 两 Broker 同 key：新 owner 获 epoch=1，旧 owner capsule 被 `COMMITTED` | 持久事务 epoch/owner/幂等；重启/多进程/迟到写负例 |
| GAP-06 | P0 | tombstone 仅内存，所谓“持久日志”无落盘；新实例恢复旧快照后复活 | 合成撤回再 fresh-store restore 命中数为 1 | tombstone 独立持久化，先回放后开放检索；全副本恢复负例 |
| GAP-07 | P1 | 目录隔离不是 Git worktree 隔离；角色不同不构成独立验证 | 生成脚本共用包源码、verifier 无 oracle | 独立 worktree/输入版本与确定性 oracle、反事实负例 |
| GAP-08 | P1 | verify-package 标称完整性，却只查关键文件/数量/DAG/四个单测，不校验 manifest 哈希 | 附带检查通过不能覆盖上列负例；本轮另做哈希核验 | manifest/重复 ID/缺依赖/状态迁移/恢复安全分别检查 |
| GAP-09 | P1 | v3.3 削略大量正文；HEAT 从研究候选升级为硬门，60% 退役阈值无样本和批准 | 五份材料交叉对照 | 保留完整合同和原编号；业务阈值与人工反馈单独核准 |
| GAP-10 | P1 | 硬件与部署现状漂移；旧 ROADMAP 称家庭 mini 未盘点，Studio 未到位 | 本轮硬件读数对照 | 逐机资产+observed_at+来源；未知不填默认值 |
| GAP-11 | P1 | 无运行链证据证明唯一 writer、当前 code/state/install pin 和跨机切换 | Workspace 代码在场并不证明服务在场 | 运行进程→启动路径→安装 SHA→状态根→Broker 回执对账 |
| GAP-12 | P1 | 备份脚本用 rsync --delete，并对源快照 find -delete；清理可能传播丢失 | `scripts/sync-backups.sh`；未执行此脚本 | 加独立不可变保留层、先恢复演练；清理单独授权 |
| GAP-13 | P1 | Studio 无异机备份/运行监控/受管部署；管理员安装未验收前仍为基础缺口 | 初始 SSH 盘点 | 系统配置回执、依赖锁、loopback 服务、恢复与断线演练 |
| GAP-14 | P1 | 业务价值、14 日需求与注意力/质量/全成本基线未建立 | 人本专册明示 NOT_RUN；本轮无人工采纳样本 | 第一条真实低风险 Golden Slice + 接受/拒绝结果 + 成对时间账 |
| GAP-15 | P1 | 原 lb-task/0.1 声称允许 internal，而数据边界文字将个人/家庭与单位可信方混用 | 原 TASK-PROTOCOL.md | 显式 domain+主体+用途+目标许可；默认仅 public 试点 |

原始日志和复现 JSON 放在被忽略的 `reports/local/2026-10-19/`。负例均用合成数据、临时副本，未改正式任务、未在生产执行 dispatch。

## 设计收敛

保留既有 Cockpit → OMO → Runtime/Worker → Evidence → HumanVerdict 链。work-agent 提供运维与计划，不成为新控制面。mini 为待核实的现有控制面候选；Studio 仅做物理推理面，MBP 保持工作台及按需备用。正式身份/授权/运行态只通过原生 Broker 接入。

## 自审与改进

- 单点：mini 中断时停止发放新写许可；Worker 返回 unknown，恢复先 reconcile，再决定重试。
- 冷启动：未找到既有 writer 时停留离线筹备，不启新 writer。
- 信任：task/target/write_surface/TTL/issuer/nonce 共同验证；不能只验证 HMAC 字符串。
- 版本：服务从固定 install pin 启动；code checkout 与 state 分开；迁移前保留可恢复快照。
- 经济性：先一条真实业务闭环，再决定更大模型、更多 bot 和监控堆栈。
- 去耦：TaskEnvelope 经已有 adapter 接 Codex/Claude 等；不绑定单一 CLI。
- 时间：来源有 observed_at/TTL；无数据报 UNKNOWN，过期报 STALE。
- 退出：一键停用节点与撤销 token，保留开放格式导出及接管说明。
- 运维：一次故障只产生去重告警；正常报告汇总，避免把系统维护成本转给用户。
- 反馈：两次双周复盘无真实采纳成果时停止扩建，由人工决定降级或退出。
