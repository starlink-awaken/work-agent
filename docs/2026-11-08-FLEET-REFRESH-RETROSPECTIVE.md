# 2026-11-07/08 舰队配置刷新 · 复盘

> 范围：从「整理汇总机器节点 + 更新 ssh/iTerm2/dotfiles」起，到心跳链治本 + Daemon 化收口止，
> 跨两天的完整战役。核验报告见 `2026-11-07-FLEET-CONFIG-REFRESH.md`（事实层）；本文是复盘层——
> 根因、坑、做对的事、教训。

## 一、时间线（四个战场）

| 阶段 | 内容 | 结果 |
|---|---|---|
| 11-07 晚 · 配置清理 | 29 台盘点、双真源梳理、hosts.toml ssh_keys、双机 ssh config 大扫除、iTerm2 收敛、双仓发布 | 全绿交付 |
| 11-08 晨 · 悬案侦破 | studio TS（自愈）、aly（陈年注释）、mini cycle timer（kickstart 复活） | 三案两结 |
| 11-08 午 · 心跳链三层洋葱 | agent 未装载 → GUI 会话注销根因 → fleetlib 锁漂移（一天 4 版） | 定位到设计冲突 |
| 11-08 晚 · 治本 | runner 依赖内联锁退役、三 agent Daemon 化、/simplify 收尾 | 心跳贯通 |

## 二、数字盘点

- ssh config：MBP 删 15 死块（238→110 行）、mini 删 6 毒块（含 2 个陈年 IP 尸块）
- hosts.toml：16 台补钥匙、12 台双钥匙制、bwg2 reach 改 alias、LAN 别名 5 条进 SSOT
- 修复故障 7 项：bwg2 v6 主路遮蔽、vm-code/browser 历史断裂（白赚）、mini cycle、
  MBP 三 agent、心跳链、GUI 会话、锁漂移；另有 studio TS / aly 两案澄清结案
- 提交：fleet-ops ×4（我）+ 并发会话 ×5+、dotfiles ×1、work-agent ×1，全部经 mini push origin
- 验证密度：ssh -G 11 别名解析、20+ 实连、90/90 单测、心跳 4 次端到端到账

## 三、根因清单（按教育价值排序）

1. **并发会话协作缺协调机制**（最重要）：另一会话高频迭代 fleetlib（一天 4 版），
   而 sqlite runner 的防篡改锁钉死哈希 → 每次漂移心跳断。它不知道锁存在，我追了三次才治本。
   → 跨会话共享的约束（锁/契约）必须落在**代码旁的显眼处**或自动化，不能只活在某个会话的脑子里。
2. **launchd 的三种死法**：GUI 会话注销 → Agent 全灭（MBP 20:00 断链根因）；
   StartInterval 静默死（mini cycle，ProcessType 无关，根因未定）；Background 型节流嫌疑（未证实）。
   → 结论：**无人值守任务不进 LaunchAgent**；interval 调度不可全信，KeepAlive/Calendar 更稳。
3. **launchctl 域权限**：Background 域（Claude 的 Bash / ssh 会话）动不了 gui 域；sudo asuser 在
   gui 域不存在时也 125 → 修复 GUI 依赖问题的正解是**让人登录 GUI**（屏幕共享）或迁 Daemon。
4. **ssh 参数继承的坑**：`-i` 是**追加**不是替换（+config 的 IdentityFile 列表一起 offered）——
   制造了"主钥匙 OK"的幽灵结论；IdentitiesOnly + 双机不同钥匙文件名 = 单值 ssh_key 锁死对侧。
   → 诊断必须 `ssh -v` 看实际 offered 的指纹，结论要绑定 hostname 输出。
5. **两个假证据**：错误 CLI 路径 + `2>/dev/null` 吞错误 = "不在 peer 列表"假象
   （MBP 的 tailscale 是 homebrew 版，无 Tailscale.app）；系统 ICMP ping 测 TS IP 不触发 disco。
   → TS 排障用 `tailscale ping`；吞 stderr 前先确认命令真的跑对了。
6. **Include 置顶 = 语义反转**：生成段优先、手写段只能补缺（与旧"手写在前"习惯相反）——
   bwg2 主路就是这样被 v4 死地址遮蔽的。别名归属改动必须 `ssh -G` 全量过一遍。

## 四、做对的事（保持的习惯）

1. **实测驱动**：每个结论都有命令输出垫底（ssh -G / 实连 / 单测 / 端到端心跳），零"应该没问题"。
2. **改前备份、动前重读**：双机 config 各留 .bak；系统提示磁盘变更就重读，两大会话零冲突。
3. **安全边界必问**：4 次 AskUserQuestion（studio.json 退役、锁重登记、内联治本、Daemon 化）——
   锁这种防篡改设计，先例（11-06 重登记）只解决"怎么做"，"该不该做"每次都要用户拍板。
4. **根因不收口不撒手**：心跳链剥了三层（传输层 zsh parse error 是间歇干扰 → 远程 python 层
   returncode → 文件 sha 层），每层用对照实验钉死，不被间歇性错误带偏。
5. **留档**：核验报告进 repo、决策进 commit message、坑进 hosts.toml notes。

## 五、教训与改进项

| # | 教训 | 改进 |
|---|---|---|
| 1 | 版本锁 × 高频迭代 = 断链循环 | 已治本（内联）；**通用教训**：锁的范围要最小化到真正需要防的东西 |
| 2 | releases 目录无版本管理（改 runner 无 git 历史，只 .bak） | 建议：releases 打 tar 快照或纳入轻量版本留痕 |
| 3 | 交互式 rm/cp 别名在脚本环境卡死（rtk 会话无 stdin） | 脚本里一律 `\cp`/`rm -f` 显式非交互 |
| 4 | mini cycle 根因未定（三选一挂起：重启/KeepAlive/观察） | **待办**：重启 mini 后终验 |
| 5 | 猜哈希尾巴写锁（前 16 位对、后 48 位编）差点引入新故障 | 哈希值永远粘贴实测值，绝不手打 |

## 六、遗留清单（2026-11-08 17:15 终验后更新）

- ~~mini cycle 三选一~~ **✅ 结案（Daemon 化即治愈）**：五任务(com.fleetops.{cycle,daily-report,
  backup,logrotate,magpie-audit})迁 /Library/LaunchDaemons/(UserName=xiamingxing)后，
  **system 域的 StartInterval 正常运转**——17:04 kickstart + 300s 自动第二轮实测到(17:10:37
  heartbeat, fleet-collect age=6s)。结论:gui 域 per-session launchd 的 interval 坏死是
  mini 特有怪病, system 域不受影响; **重启 mini 不再必要**。MBP 三任务同样已 Daemon 化
  (11-08 下午, 用户终端执行)。
- **ntfy 推送链待手机端确认**：watchdog 在 cycle 死亡期推了 6 条 ALERT + 手动测试 HTTP 200
  ——服务端全通; 用户手机是否订阅 push-url 的 topic 待确认(未收到则去 ntfy app 订阅)。
- **studio-pull-backup 心跳 13.6h stale**(17:10 终验发现, 显示 OK 系 TTL 长)——studio-01 侧
  的拉取备份任务疑似未跑(同类 launchd 问题?), 待查。
- infer-01 v6 3425(magpie) 公网暴露收口(pf 挡板方案已备档)。
- bwg2 11-23 KiwiVM 月重置(known_hosts 重种); tencent-light-01 12 月到期撤收。
- work-agent 工作区仍有并发会话未提交改动(AGENTS.md/config 等, 非本会话产物)。
- 本复盘文件未提交(待用户拍板)。

### 附:2026-11-08 17 时段杂项
- `bun update -g` 报 bailian-cli-core@2.8.4 找不到:淘宝镜像部分同步时差(主包已同步、core 未到,
  官方 latest=2.8.4 实锤)——非故障, 等镜像跟上或 `bun add -g bailian-cli@latest --registry
  https://registry.npmjs.org`。

## 七、安全全量审计增量（security-expiry 完整四表，2026-11-08 13:20 交卷）

**到期日历完整版**（已入 config/expiry.toml @ e157569）：bwg3 每月 **2** 日重置（原台账缺口，
fleet.yaml 记录对齐）；LE notAfter 基线 aly 12-20 / derp 12-22 / derp-bj 12-23（acme 自动续 ✓）；
tencent-light-01 撤收清单补两条——CF dns_cf key **四处副本**（bj-aly/sh/aly/light）回收、
ntfy token 副本回收 + 看门狗降级单点预案。缺口（W0 待补）：fshwjw.top 域名到期、
tencent-sv/sh 实例到期、KiwiVM 面板凭据与实体映射（BWG1 VEID 2126378 / BWG2 VEID 2194885）。

**暴露面关键认知修正**：
- **unit-studio oMLX 8000 实测 LAN closed = 本机绑定**（原"保留 LAN"假设纠正——天然已收口，
  无需动作）；splash = **8001 tailnet 绑定的真实服务**（hosts.toml 端点台账已登记）
- MBP lmlink-co `*:39855` 绑全接口（新发现，中低）；um870 PVE web `:8006` root 密码面无防暴
- tencent-sv 实况：仅 8443 reality 监听（fleet.yaml 的 443:vmess+8444:reality 记录过时）+ 18080
  无服务配置债

**fail2ban 13 台实测**：10 台 active ✓；**aly 未装**（暴破 3528/日实锤，第二批首位）；
tencent-sh/sv **root=yes** 可收紧 prohibit-password；lab 三台未装但纯公钥可接受
（um870 的 8006 密码面不在 ssh 防暴覆盖内）。

**凭据单点**：CF dns_cf token 四处散布（是否同一 token 未核实——只读纪律未读值，W0 核实）；
ntfy push-url（tencent-sv + light 双看门狗）；KiwiVM 面板凭据唯一入口；github token 位置无登记。

**第二批安全收口清单（增补后）**：① aly fail2ban ② CF token 收敛（先核实同一性）
③ tencent-sh/sv root 收紧 ④ LAN 绑定收口（code-server 3000→127.0.0.1；oMLX 已天然本机绑定免做）
⑤ MBP/mini magpie 3425 pf 挡板 ⑥ PVE 8006 防暴评估 ⑦ lab fail2ban 按需 ⑧ lmlink 39855 评估
⑨ fleet.yaml tencent-sv 服务记录修正 ⑩ mini gui 域怪病重启验证。

## 八、studio-01 无人值守体系 Daemon 化（2026-11-08 20:3x 终验通过）

**背景**：studio 停在登录窗口(console=root)自 11-07 搬机断电后无人登录 GUI → 全部
LaunchAgent 灭(health/snapshot/keepwarm/logrotate/cycle/sync/disk-keepalive + proxy/swiftbar)；
oMLX serve(1632)与 magpie-gw(16942) 实为**launchd 收养的孤儿进程**——活着纯侥幸，重启即失。

**共识(/grilling 五问)**：8 任务 Daemon 化(UserName=xiamingxing)、magpie-gw 孤儿转正
(复刻 `script -q /dev/null magpie tui` 跑法, KeepAlive=true)、proxy/swiftbar 停用
(桌面无人用, 进废纸篓)、不设自动登录、ssh -t 执行。

**终验**：8000/3425 新实例接管双稳；KeepAlive 六进程在役；studio-health/snapshot/logrotate
心跳 age=0s 复活；cycle exit 0。**误读修正**：studio 的 state.json stale 是非 collector 常态
(cycle 只跑 heartbeat，collect 是 mini 独有)。

**新遗留**：
- **studio en0 v4 接口半死**(v6/TS 正常、v4 ARP 不回; `ipconfig set DHCP` 与 en0 下上核弹均无效)
  —— 接口级故障, 处置: 下次现场重启 studio(概率修复)或查网线/交换机口; Daemon 全家护体下
  重启即自动满血, 正好验证开机自愈。v4 恢复前 studio-lan(.103)别名不可用, 走 studio-home(TS)。
- studio-omlx 首踢 exit 3(撞旧孤儿端口), KeepAlive 已自愈——观察后续轮次。

## 九、第二批安全收口战果（2026-11-08 深夜执行）

| # | 项 | 结果 |
|---|---|---|
| ① | aly fail2ban | ❌ CentOS 8 EOL 依赖地狱(vault selinux-policy 版本不够), 三招未成——记遗留, 机器退役/升级时处理 |
| ② | CF token 同一性 | ✅ 实测 bj-aly(0fe2d249) ≠ aly(e32b8eea) **是两个独立 token**; tencent-sh 无 CF token; tencent-light-01 待核(失联)——收敛=各台最小权限化+撤收时回收 |
| ③ | tencent-sh/sv root 收紧 | tencent-sh 实测已是 without-password(收紧态, 无需动; 与 audit 结论矛盾以 sshd -T 为准); tencent-sv 失联未测 |
| ④ | code-server 3000 → TS IP | ✅ config.yaml 已改 100.124.50.75:3000(学 splash 模式), 待 kickstart 生效(用户命令) |
| ⑤ | 3425 pf 挡板 ×2 | 命令交付用户(MBP+mini) |
| ⑥⑦ | lab fail2ban | ✅✅✅ um870/compute-i9/bot-01 三台装好+sshd jail 在役 |
| ⑧ | lmlink 39855 | 评估=不明用途, 绑全接口, 记录待用户认领, 不乱动 |
| ⑨ | fleet.yaml tencent-sv 台账 | ✅ dotfiles 913d55b(仅 8443 reality + 18080 配置债注记) |
| ⑩ | mini 重启验证 | 时机用户定 |

**执行中突发**：tencent-sv 整机失联(ping 不通, 它是 Reality 主出口+**外部看门狗宿主**——"监控者无人监控"盲区当场应验); tencent-light-01 ping 通但 22 超时(sshd 层)。均待用户控制台查。

## 十、第三轮复验落地（2026-11-09 凌晨：tencent-sv 失联回归 + 三看门狗）

1. **失联回归**：tencent-sv / tencent-light-01 双双恢复（暂时性抖动）；watchdog 链最后记录
   `RECOVER fleet-collect` 印证链路活着。教训成立：失联窗口内外部告警裸奔。
2. **audit 误报澄清**：tencent-sv/sh 实测均 `permitrootlogin without-password`（已收紧态）——
   audit 报 "root=yes" 系误报，以 `sshd -T` 为准，零动作。
3. **18080 配置债清偿**：tencent-sv firewalld 移除 18080 放行（无服务监听纯债），reality 8443 复验无恙。
4. **CF token 图谱定型**：token A `0fe2d249…`（bj-aly + tencent-light 同一把）、
   token B `e32b8eea…`（aly 独立）——共两把三处；light 12 月撤收后自动收敛为两处独立。
5. **三看门狗体系上线**：`watchdogs()` 机制本就支持逗号多宿主（设计前瞻），mini
   `~/.config/fleet-ops/watchdog` 修正为 `tencent-sv,tencent-light-01,bd-bj`（首改时踩了
   无尾换行粘连坑，printf 重写修复）；bd-bj 三件套经 MBP 中转部署（凭据不落屏）+ cron */5。
   **此后任一看门狗宿主失联，告警链双冗余兜底**。

## 十一、沉淀的可复用知识

1. **诊断口诀**：TS 用 `tailscale ping`；ssh 用 `-v` 看指纹；launchd 先看 `managername` 和域存在性；
   心跳类故障先分层（shell 层 → 进程层 → 业务层 → 依赖层）。
2. **双机 fleet 约定**：MBP git→github 不通，发布走「commit → mini `git fetch ssh://mbp/...` → mini push」。
3. **ssh config 新秩序**：Include 置顶、生成段管一切可生成、手写段只留 windows/多路逃生/alias VPS；
   LAN 快路已 SSOT 化（f3998cb），新机器只改 hosts.toml 一处。
4. **lab 钥匙矩阵**（指纹实测存档于 hosts.toml notes 与核验报告）。
