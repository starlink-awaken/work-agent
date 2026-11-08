# 任务进度总账

> 来源与时间：本文件保留主线截至 2026-10-20 21:20 的运维记录，包括巡检修正、凭据轮换、bot-03 登记、告警限制与 vmbr1 迁移前置条件。以下完成项仅覆盖各自记载的验证时间和范围；2026-10-21 仓库合流未再次连接现场。旧百分比与明日待办不代表当前在线状态。
>
> 舰队/Studio 筹备与部署回执另见 `docs/START_HERE.md`、`docs/ITERATION_PLAN.md`、`.omo/STATE.md`、`docs/STUDIO_WORKSTATION.md`。离线候选计划不写入正式 OMO Ledger；Studio 工作站检查、整机冷启动、备份恢复和真实业务验收分别裁定。

**更新：** 2026-10-19 ｜ 执行者：Infrastructure Agent（MBP 本机，SSH 密钥通道）

### 2026-10-22 增量：GOAL-04 Parser PR 合入

| # | 事项 | 证据 |
|---|---|---|
| 16 | GOAL-04 共享 Parser（`scene_card_document` + 三入口适配层 + 15 测试）已 squash 合入 main | PR [#16](https://github.com/starlink-awaken/work-agent/pull/16)，merge commit `b22baa6`，CI 通过；目标接线依赖 `~/Workspace` 同步，仍阻塞 |

## ✅ 已完成（全部有实际命令输出为证）

| # | 事项 | 证据 |
|---|---|---|
| 1 | P0 只读盘点 + 与交接文档比对 | `reports/UM870_AUDIT.md` |
| 2 | SSH 密钥体系：`id_ed25519_um870` + `ssh um870` 别名 | KEY_AUTH_SUCCESS / ALIAS_LOGIN_OK |
| 3 | Debian 13.2 netinst ISO + 13 cloud image 下载、哈希校验、上传 | SHA256/SHA512 与官方一致 |
| 4 | VM 101 vm-code-01：Debian 13.7 / 6C12G / 64G / 77.11 | SSH 登录 |
| 5 | VM 102 vm-browser-01：Debian 13.7 / 4C8G / 48G / 77.12 | SSH 登录 |
| 6 | 还原演练（199→验证→销毁） | RESTORE_TEST_OK |
| 7 | **MBP 临时 NAT**（用户批准）：pf nat on en10 ← 192.168.77.0/24，forwarding=1 | pfctl -s nat 输出 |
| 8 | VM 网络**持久化**：cloud-init gw=77.2 + nameserver（重启验证 proto static） | DNS_OK 双机 |
| 9 | VM 101 工具：git 2.47.3 / Node v22.20.0+npm 10.9.3 / qemu-guest-agent | AGENT101_OK |
| 10 | VM 102 工具：git / Node v22.20.0 / qemu-guest-agent | AGENT102_OK |
| 11 | NTP：两台 VM clock synchronized = yes | timedatectl |
| 12 | 最小闭环测试（101）：`{"status":"succeeded","stdout":"42"}` | smoke-001 JSON |
| 13 | Playwright + Chromium（102，browser 专用用户，root 装依赖/用户装浏览器） | PW_TITLE 验证（见下） |
| 14 | 三份基线备份：101 初始版 / 101 工具版 / 102 基线 | backup-staging/dump/ |
| 15 | 交付文档四件套 + 本进度表 | docs/ tasks/ |

## ⚠️ 临时 NAT（须知）

- MBP 上 `sysctl forwarding=1` + pf nat 规则**重启即失效**（临时授权，正好符合"临时"）
- 长期方案仍是 360 P1 WISP 独立出口
- 关闭命令：`sudo sysctl -w net.inet.ip.forwarding=0; sudo pfctl -F nat -d`

## 📋 待办（Phase 5，需逐项批准）

1. vmbr1 沙盒网桥（PVE `/etc/network/interfaces` 变更）
2. VM 迁移至 vmbr1 + PVE 防火墙规则（先放行 77.2 管理口）
3. PVE `PermitRootLogin prohibit-password` 收紧
4. PVE API Token 手动创建（Web UI）
5. 变更记录同步回 handoff 包 `docs/07-CHANGE-LOG.md`（已追加 10-17 段，10-19 段待补）

## 🔐 遗留风险收口（2026-10-19 第二轮，全部有验证）

| 风险 | 状态 | 证据 |
|---|---|---|
| 1 MBP NAT 临时出口 | 📋 预案就绪，待 360 P1 到货 | `docs/WISP-CUTOVER.md`（到货日照单执行+撤 NAT） |
| 2 VM 无网络层过滤 | ✅ 已解决 | `firewall=1` + 放行规则；CODE01_OK/BROWSER01_OK/INET_200；回滚=firewall=0 |
| 3 PVE API Token 缺失 | ✅ 已解决 | `agent@pve!localbrain`（privsep，PVEVMAdmin）；API 列出双 VM；secret 在 `.secrets/pve-token`(600) |

## 🔄 第三轮推进（2026-10-19 下午，用户批准 #2-#9，#1 等 360 P1）

| # | 事项 | 验证 |
|---|---|---|
| 2 | 备份任务自动化（每日21:00 keep-last=3） | API `enabled=1` |
| 3 | VM 自动安全补丁 + 时区/NTP | timer enabled；synced=yes |
| 6 | 异机备份（MBP ~/Backups/um870-dump） | SYNC_OK + LaunchAgent 09:00 |
| 4 | 管理面封禁（VM→PVE 22/8006/3128 DROP）+ vmbr1 预建 | VM→8006=000 封禁；MBP 200 正常；vmbr1 10.77.0.1 UP |
| 5 | worker.service（FastAPI:8080，命令白名单+token） | 5050 闭环；重启存活；401/400 越权拒 |
| 8 | 巡检脚本+告警（存储水位/VM存活/备份新鲜度/worker） | 首跑抓出权限洞→补权→ALL_OK；LaunchAgent 09:30 |
| 9 | git 版本化（首提交 5afd766） | git log 确认，.secrets 排除 |
| 7 | mini 盘点工具+台账模板 | 待设备接交换机（口4-8） |

## 待办（下一轮入口）

1. 360 P1 到货 → `docs/WISP-CUTOVER.md`（撤 MBP NAT）
2. vmbr1 迁移 runbook（首个不可信负载启动时执行，写于 NETWORK_SECURITY.md 待补）
3. 五台 mini 实物接入 → 逐台盘点 → 选一台试点 Debian

## 🧭 第四轮：愿景对齐（2026-10-19 晚）

| 项 | 结果 | 验证 |
|---|---|---|
| 统一任务协议 lb-task/0.1 | 规范落成 `docs/TASK-PROTOCOL.md`，worker 升级（幂等/数据分级守卫/metrics/health） | 幂等重放 deduplicated=true 同结果；unit-restricted 400 拒收；metrics 计数正确 |
| MBP 推理面盘点 | **已有完整栈**：omlx:8000（OpenAI 兼容，whisper/bge-reranker/Qwen3.5 等）、ollama 3 模型、LM Studio、:4000 疑似网关——不重复建设 | 只读 lsof/curl 探测 |
| Playwright 真实采集 | quotes.toscrape.com 结构化抓取 10 条/1s，JSON 落盘 ~/scrapes/ | JSON 文件存在 |
| bot-init.sh | 裸机 mini 一键初始化（身份唯一/镜像/时钟/SSH加固/指纹输出） | 静态审查，待实物实测 |
| README.md | 仓库导航 + 网络地图 + 红线速记 | — |

新增决策依据：跨域通道形态、主调度形态、第三副本去向 → 全部等 USER-ACTIONS #5-#10 登记（见 ROADMAP.md「决策待定」）

## 🚀 第五轮：真实负载 + 沙盒加固（2026-10-19 深夜，A→C→B→D）

| 项 | 结果 | 验证 |
|---|---|---|
| C worker v0.2.1 沙盒 | prlimit(cpu60s/nproc256/fsize64M/nofile4096; AS参数化) + 每任务隔离tmp/HOME + 最小env + jsonl账本 | 2GB分配→MemoryError；env仅4项无token；fork炸弹类任务受CPU限 |
| A 每日真实闭环 | launchd 08:00 → worker 执行 fx+weather(公开源) → 归档~/Results → 推摘要 | 全绿：`fx:succeeded weather:succeeded :: USD/CNY 6.69274 \| 上海 24.5°C 阴` |
| D-1 102 browser-worker | node白名单 + WORKER_HOME/NODE_PATH + cgroup MemoryMax=6G(绕开RLIMIT_AS对Chromium的坑) | 经协议跑 Playwright：`pw: Example Domain` |
| D-2 还原演练提醒 | monitor 检查 90 天标记 | ALL_OK |
| B 交接包 v5 | 01追加现状 + 09-MACHINE-STATE v2 重写 + 05 横幅 | — |

调试实录（避免复发）：preexec_fn 多线程 fork 死锁→prlimit 外部包裹；prlimit 不认 M 后缀→字节；threading.Lock 不可重入自死锁(_ledger)→去内层锁；RLIMIT_AS 杀 Chromium→cgroup MemoryMax；幂等键重放假象→重启 worker 清缓存

## ⏸ 暂存断点（2026-10-19 晚，用户今天收工 → bot-01 安装进行到一半）

**mini 当前状态：** 停在 Debian 安装器主菜单（或已关机，无所谓——U盘引导重来即可，旧 macOS 未动）

**明天恢复步骤：**
1. U盘插回 2011 mini + 接显示器键盘 → 开机按住 **Alt**（PC键盘的Option）→ 选 EFI Boot
2. GRUB 菜单选 Install 按 `e` → 行尾追加短参数（推荐）：`auto=true priority=critical preseed/file=/cdrom/bot.seed` → Ctrl+X
   （若 GRUB 编辑又出问题 → 直接进安装器 → Configure the network 手动静态 77.21/24 gw 77.2 dns 223.5.5.5 → Execute a shell 5行加载预置——详见 2026-10-19 对话）
3. 装完告诉 Agent → SSH 接管验收 + bot-init.sh 加固 + 台账登记

**已固化：** 预置文件 HTTP 服务（8088端口）已做成 LaunchAgent 开机自启+保活；U盘为 FAT32+完整EFI启动器（文件复制法，绕开 FDA）；ISO/种子文件在 work-agent/preseed/

## 🧪 第六轮：告警实测 + 双机调度（2026-10-19 晚）

| 项 | 结果 |
|---|---|
| 告警链路混沌演练 | 停 worker → `worker101-down` 告警触发 → 恢复 → ALL_OK ✅（链路真实可用） |
| 每日任务升级为双机调度 | 101(python: fx/weather) + 102(node: 浏览器自检) 各司其职，`scripts/tasks/102/` 注册新任务类型 |
| 实跑 | 三任务全绿：fx / weather / 102-browser-check（抓取 10 条引言） |
| bot-02 预置文件 | 已生成（77.22 / hostname bot-02），第二台 mini 装系统时引导参数里把 bot.seed 换成 bot-02.seed 即可 |

## 📋 明日既定动作

1. **今晚 21:00**：PVE 定时备份任务首次自动执行 → 明早 `lb-backup` 同步 + 巡检验证（backup-stale 不应告警）
2. **bot-01**：U盘引导继续装（恢复步骤见上方断点）
3. **bot-02**：先盘点年份再决定（2018/T2 例外）；装法 = bot-01 同流程，仅引导参数换 bot-02.seed

## 🎉 bot-01 上线（2026-10-20）

| 项 | 值 |
|---|---|
| hostname | bot-01 |
| IP | 192.168.77.21/24 (enp2s0f0) |
| CPU | i5-2415M 4C (2011 mini) |
| 内存 | 15GiB |
| 磁盘 | 207G |
| 系统 | Debian 13 trixie, kernel 6.12.57 |
| SSH | 仅密钥 (prohibit-password) |
| 装机路径 | 无网卡驱动 d-i initrd → 离线 ISO 模式 → shell 重设 root → 手动配网 → apt 装 openssh → 接管 |

## U 盘 v2（2026-10-20）

GRUB 菜单烧入两项 Autoinstall（bot-01 / bot-02）+ 备用手动 Install；
v2 预置文件（networkd 动态网卡/单行 late_command/openssh-server/pkgsel）；
ESP 分区含完整引导（vmlinuz/initrd/grub.cfg），绕过 GRUB> 手输问题。
**下次 bot-02 装机：** 插U盘→选 Autoinstall bot-02→等15分钟→说一声→我远程接管。

## 🎉 bot-02 上线（2026-10-20）

| 项 | 值 |
|---|---|
| 型号 | 2011 Mac mini · i5-2520M 4C · 16GB · 207GB |
| 系统 | Debian 13.2 · kernel 6.12.57 · machine-id 99bb80bb |
| 网络 | enp2s0f0 · 192.168.77.22 · networkd 持久化 · NTP 同步 |
| SSH | 仅密钥 · 重启存活验证通过 |
| 恢复密码 | 见 `.secrets/bot-passwords.txt`（明文不入库） |

装机踩坑根治（种子 v2.1）：
- ESP 多余 .disk 标记 → 安装器误认空 ESP 为介质 → 已删
- pkgsel/include 含 curl（netinst 无此包）→ tasksel 失败 → 已去
- 含密码种子移出 git → .gitignore + 本地 secrets

## Bot 池现状：2/5 在线（bot-01 77.21 / bot-02 77.22）
监控已纳入两节点 ping 存活检测。

## 🎉 bot-03 上线 + U盘自动安装真机验证（2026-10-20）

| 项 | 值 |
|---|---|
| bot-03 | 2011 mini · i5-2520M · 16G · **312G** · 77.23 · machine-id f0bdb31f |
| 装机方式 | **U盘 v2.1 Autoinstall bot-03 全自动**（预置→离线装→SSH→公钥→networkd静态IP 全程零手输）✅ |
| bot-02 | 重新开机验证重启持久化通过 |

发现并修复：bot-init.sh 未清离线安装的 cdrom 源 → 装包失败。已改为强制写阿里源（bot-04/05 不再重蹈）。
**Bot 池：3/5 在线（77.21/22/23），全部纳入 TCP:22 存活监控。**

## 🌙 断点（2026-10-20 收工，明天续）

**机群状态：**
- PVE 77.10 ✅ · vm-code-01 77.11 ✅ · vm-browser-01 77.12 ✅
- bot-01 77.21 ✅ 在线 · bot-02 77.22 ⏻机柜 · bot-03 77.23 ⏻刚关机放机柜
- bot-04 77.24 / bot-05 77.25 **待装**

**明天续接（bot-04）：** U盘v2.1已就绪 → 插第4台mini+接网线 → Alt→EFI Boot→选 Autoinstall bot-04(77.24) → 分区选内置盘 → 等15分钟 → login后叫Agent接管。
bot-05同理（选 bot-05/77.25）。

**注意：** bot-02/bot-03 关机中，明早巡检会报 bot-02-down/bot-03-down（正常，除非你要长期关机，Agent 可从监控摘除）。

**备份链已验证真闭环**：PVE 21:00自动 → 异机09:00 → 巡检新鲜度。今天 review 修掉的备份作业格式坑已实弹验证。

## 🔍 全项目资料通读审计（2026-10-20 19:21，只读）

| 项 | 结果 | 证据 |
|---|---|---|
| 范围 | 根 docs/tasks/reports/scripts/preseed + 交接包全 27 文件 + git 历史 + 本机 LaunchAgent | 报告 `reports/REPO-SURVEY-20261020-1921.md` |
| 资料分层 | L1 活状态(PROGRESS/scripts) / L2 活文档(部分停在10-17) / L3 冻结基线(交接包22份 mtime=Oct 16 07:20) | SHA256 清单 22 PASS / 4 FAILED，失败的恰是 v5 刷新过的 01/05/07/09 |
| P0 | bot-02 root 口令明文在 `tasks/PROGRESS.md:145`，**已入 origin/main** | `git grep -F <口令> origin/main` 命中；引入提交 `dc4cbaa` |
| P1-1 | 还原演练 90 天提醒**永久空转** | `um870_monitor.sh:20` 用 `touch -d`，macOS BSD touch 不支持（实测 exit 1，文件未建）；PROGRESS:85 的 ALL_OK 系假绿 |
| P1-2 | 每日闭环失败不报错（恒 exit 0） | `daily_jobs.sh` 无按状态退出的路径；monitor 只探 /health 不查任务结果 |
| P1-3 | 异机备份 `--delete` 在新鲜度校验之前 | `sync-backups.sh:6` 先删、`:8-9` 后查 → 源端异常时副本已失 |
| P1-4 | 交接包完整性清单漂移 | 22 PASS / 4 FAILED；根因=改文件未重生成清单（zip 原件哈希与清单一致 → 非损坏） |
| P1-5 | 变更日志断点 4 个提交 | `07-CHANGE-LOG.md:150` 止于 10-20 14:27；`dc4cbaa/34f21ae/1161f9c/eec4d3b` 无包内记录 |
| P2 | docs/ 三份停在 10-17 且结论已过时；台账未回填；两套域模型并存 | 报告 §4 |
| 通过项 | preseed 公私钥 MATCH、5 份 seed 结构一致、7 脚本 `bash -n` 全过、3 份包内审计脚本真只读、包内无凭据泄露 | 报告 §5 |

**本次全程只读**：未连接 PVE/VM/bot/NAS/云端，未执行 curl/ssh，未跑巡检脚本（异常时会推手机，属副作用）。唯一产物为本报告。

## 🛠️ 审计整改（2026-10-20 19:29，用户批准「全修 B1-B12 + 先清 PROGRESS 明文」）

| # | 项 | 修法 | 验证 |
|---|---|---|---|
| A1 | `tasks/PROGRESS.md` 恢复口令明文 | 改为「见 `.secrets/bot-passwords.txt`」；审计报告自身同步脱敏 | `grep -rIl` 全仓扫描：明文仅存于 `.secrets/` 与 `preseed/*.seed`（均已 gitignore）✅ |
| B1 | 还原演练 90 天提醒永久空转 | `um870_monitor.sh` 弃用 macOS 不支持的 `touch -d`，改存 ISO 日期 + `date -j -f` 算天数，并新增 `restore-drill-marker-invalid` 兜底 | 隔离测试 4/4 PASS：当天/缺失回填/超期/非法内容 ✅ |
| B2 | 每日闭环失败不报错 | `daily_jobs.sh` 累计 FAIL，仅 `succeeded` 算通过；末行后 `exit 1` + stderr `FAILED_TASKS=n` | 隔离测试 6/6 PASS：succeeded→0，failed/rejected/outcome_unknown/curl-fail/parse-err→1 ✅ |
| B3 | 异机备份 `--delete` 在校验之前 | `sync-backups.sh` 前置源端校验（无 .vma.zst 即中止，**本地副本不动**）；宿主配置快照提前到 rsync 之前并补 host-config 目录同步；ssh/rsync 补 `ConnectTimeout=10` | 不可达源端实测：**10s 内中止、exit 1、本地 .vma.zst 完好** ✅ |
| B4 | 交接包校验清单漂移 | 以当前磁盘重生成 `SHA256SUMS.txt`（26 条） | `shasum -a 256 -c` → **26/26 PASS** ✅ |
| B5 | 变更日志断 4 个提交 | `07-CHANGE-LOG.md` 补 10-20 15:15/16:03/16:24/16:37 四条，套用 12 字段模板（补回「真实执行位置」「回滚/备份状态」） | 4 条齐备 ✅ |
| B6 | mini 台账空白 | `tasks/MINI-INVENTORY.md` 回填 bot-01/02/03 型号·规格·地址·系统·SSH 状态 + 试点结论 | 与 PROGRESS 施工记录逐项对齐 ✅ |
| B7 | docs/ 三份停在 10-17 | DEPLOYMENT_PLAN 重写（含 worker/bot 池/运维基座）、NETWORK_SECURITY 重写（已实施项划掉、待批准项只留 vmbr1 迁移与撤 NAT）、RECOVERY 重写（三份基线+每日备份+异机链+备份缺口） | 过期条目逐条订正 ✅ |
| B8 | ROADMAP 完成度失真 | Bot 池 5%→60%（3/5 已装）、推理面 ~10%?→~60%（已有栈）、单位实验网 70%→80%；「还能做」表中 6 项已完成的标记 ✅ | 与 PROGRESS 事实对齐 ✅ |
| B9 | README 漏项 | 脚本表补 `daily_jobs.sh`、补 bot-01~05 网络地图段、补 DOC-LAYERS/审计报告/步骤卡导航 | ✅ |
| B10 | 无 bot-04/05 步骤卡 | 新建 `tasks/BOT-04-05-INSTALL-STEPS.md`（U 盘 v2.1 全自动流程 + GRUB 兜底 + 已踩坑清单） | 预置文件身份字段已核对：bot-04→77.24 / bot-05→77.25 ✅ |
| B11 | archive 仅靠文件名标记历史 | 三份 archive 正文首行加 `[历史]` 块，指向现行实现与根目录事实 | ✅ |
| B12 | 两套域模型并存 | 新建 `docs/DOC-LAYERS.md`：三层资料模型 + **根 7 域为 SSOT**（包内 8 层 = 7 域 + 单位业务域，后者不纳入完成度）；交接包 README 加「现状速览」并订正过期断言 | ✅ |

**全量验证：** 7 个根脚本 + 3 个包内脚本 `bash -n` 全 PASS ✅ ｜ 交接包校验 26/26 PASS ✅ ｜ 全仓凭据扫描无明文 ✅ ｜ `.secrets/` `preseed/*.seed` `*.iso` 仍被 gitignore ✅ ｜ git status 无意外文件 ✅

**仍待用户决策：** ①bot-02 及 5 台共用口令的轮换（bot-02 当前在机柜关机，需上电）②git 历史改写（`dc4cbaa` 含明文，改写会变动全部 SHA 与远端引用）③bot-04/05 的 U 盘 GRUB 是否已烧入对应 Autoinstall 项（[待核实]）

## 🔑 Bot 口令轮换 + 实机验证（2026-10-20 19:56）

**背景：** 审计发现 bot-02 明文口令已入 git 历史、且 5 台 bot 共用同一口令。bot-02 确认在线后立即执行。

| 项 | 结果 |
|---|---|
| 新口令 | 5 台**各自独立** 24 位纯字母数字（`secrets` 生成，避开易混字符集）；此前使用的两个旧口令（含曾明文入库的那条）**全部作废** |
| bot-01 (77.21) | 在线 → `chpasswd` 生效；`su` 验明 PW_OK；密钥登录未受影响；machine-id `8fab20ecaa1f423e…` 未变 ✅ |
| bot-02 (77.22) | 在线 → `chpasswd` 生效；`su` 验明 PW_OK；密钥登录未受影响；machine-id `99bb80bb7cbd4ad1…` 未变 ✅ |
| bot-03 (77.23) | 离线 → **已装机的 bot-03 仍是旧口令**，下次上电需补一次 `chpasswd`（命令已写入 `tasks/MINI-INVENTORY.md`） |
| bot-04 / bot-05 | 未装 → 5 份 `preseed/*.seed` 已同步为各自新口令，**装机即生效** |
| 存储 | `.secrets/bot-passwords.txt`（600，5 行 + 说明行，不入 git）；临时文件已覆写并清除 |
| 残留扫描 | 两条旧口令在全仓（含未跟踪）**零命中**（仅存于 .secrets 与 preseed，均已 gitignore）✅ |

**巡检系统实跑验证（B1 修正在真实环境生效）：**
```
./scripts/um870_monitor.sh  →  退出码=1
/tmp/localbrain-monitor.log →  2026-10-20 19:56:20 issues=[ bot-03-down;]
~/.localbrain-last-restore  →  内容 "2026-10-17"（新实现写 ISO 日期，不再依赖 touch -d）
```
→ 演练提醒机制**首次真正可用**（旧实现因 macOS `touch -d` 不兼容而永久空转）；`bot-03-down` 为预期（已关机入机柜）。

**⚠️ 顺带发现（新）**：`.secrets/push-url` **从未配置** → `push_alert.sh` 每次静默跳过（本次实跑即输出「未配置 .secrets/push-url，跳过推送」）。
⇒ `PROGRESS.md` 中「告警链路混沌演练 ✅ 链路真实可用」**只覆盖了 macOS 本地通知**，**手机推送从未真正通过一次**。见 `tasks/USER-ACTIONS.md` #3。
**另修正 `USER-ACTIONS.md` #3 的错误：** 原文写「Bark 或 ServerChan 任选」，但 `scripts/push_alert.sh` 的请求格式是 `URL/标题/内容`（**Bark 专有**），ServerChan 的 `?title=&desp=` 会被拼坏并静默失败 → 已改为**只推荐 Bark**。本机代理 `127.0.0.1:7890` 实测在监听 ✅，出网链路无障碍。

## 🔭 告警闭环补全 + vmbr1 迁移 runbook（2026-10-20 20:40，用户授权「你帮我处理吧」）

### 新增巡检能力（②③）

| 项 | 实现 | 验证 |
|---|---|---|
| 每日闭环结果检查 | monitor 读 `~/Results/localbrain/<最新日期>/*.json`，非 `succeeded` 计失败 → `daily-jobs-failed:N/M(日期)` | 实跑 `daily=2026-10-20 3/3 ok` ✅ |
| worker 指标采集 | 拉双 worker `/metrics` 写入巡检日志（**只记录不告警** —— 累计计数一旦 >0 会永久粘住） | `w101{tot=0 ok=0 fail=0 rej=0} w102{...}` ✅ |
| bot「预期离线」名单 | `~/.localbrain-bot-expected-offline` 列出有意关机的 bot，掉线只记日志不告警 | 正反向用例：移除名单→报 `bot-03-down`/exit 1；放回→ALL_OK/exit 0 ✅ |
| 设备清单变量化 | `BOTS` / `WORKERS` 提到脚本顶部，扩缩只改一处 | ✅ |

### 过程中修掉的两个真 bug

| bug | 现象 | 根因 | 修法 | 验证 |
|---|---|---|---|---|
| **巡检在掉线节点上卡 75 秒** | 单次巡检 1m15s，每多一台下线 bot 就多 75s | macOS `nc -z -w2` 的 `-w` **不约束 connect 阶段**，对无响应主机要等系统 SYN 重试耗尽 | 改用 `nc -G 2 -w 2 -z`（macOS 的 connect 超时开关） | **1m15s → 0.4s**（约 175×）；最坏每台 2s ✅ |
| **中文全角括号吞掉变量名** | `BOT_OFFLINE_LIST）: unbound variable` | bash 把 `$VAR` 后面紧跟的全角字符并入变量名 | 加花括号 `${VAR}` | 全仓 py 扫描 `$VAR+非ASCII` **13 文件 0 命中** ✅ |

### vmbr1 迁移 runbook（④）

新建 `docs/VMBR1-MIGRATION-RUNBOOK.md`（依据 2026-10-20 20:40 的 PVE 只读实况，非纸面设计）：
- 4 阶段（备份固化 → 修前置依赖 → 改防火墙 → 迁 VM）+ 12 项影响面 + 12 条验收 + 6 类回滚
- **三个阻断项**（不先解决，迁移必然出事）：
  1. `cluster.fw` 的 `[IPSET sandboxvms]` **写死 77.11/77.12** → VM 换 IP 后三条 `IN DROP` 全部失效，**沙盒 VM 重新摸到 PVE 管理面**
  2. `101.fw`/`102.fw` 放行源只有 `192.168.77.0/24` → 迁移后**SSH 与 worker:8080 被自己的防火墙挡掉**
  3. **MBP 无 10.77.0.0/24 路由** → `route -n get 10.77.0.11` 指向 **192.168.17.254（单位办公网网关）**；既会失败，**又把实验室网段流量丢向办公网**（触碰跨域路由红线）；且 PVE 现有 MASQUERADE 只覆盖沙盒出向，**MBP→沙盒的回程无 SNAT**
- 另发现 **PVE 宿主 NTP 首选源是 VM101**（`server 192.168.77.11 iburst prefer`），VM101 一迁则宿主可能失 NTP（备用 `2.debian.pool.ntp.org` 需外网，而 PVE 的 default via 77.1 从未确认在线）→ runbook 建议把 LAN 的 NTP 角色移到 PVE 自身

### 本次只读实测的 PVE 事实

- vmbr0 `192.168.77.10/24`（bridge-ports nic0）｜ vmbr1 `10.77.0.1/24`（**bridge-ports none**，ip_forward=1，MASQUERADE 规则**已配置**，此前文档「未启用/就绪」措辞不准确）
- 封禁**实测有效**：VM 101/102 → PVE:8006 = `000`；MBP → PVE:8006 = `200`
- PVE 侧 ipset 实体名是 `PVEFW-0-sandboxvms-v4`（查 `sandboxvms` 会报不存在，勿被误导）
- `iptables FORWARD` → `PVEFW-FORWARD`；`nat POSTROUTING` 仅一条 `-s 10.77.0.0/24 -o vmbr0 -j MASQUERADE`

**未执行任何变更**（本轮只读 + 仓库内文档/脚本改动）；vmbr1 迁移与 WISP 切换均待批准，见 `tasks/USER-ACTIONS.md` #11。

## 🏠 家庭侧只读盘点（2026-10-20 21:20，用户授权「⑩ 家庭侧盘点你来处理吧」）

报告：`reports/HOME-INVENTORY-20261020.md` ｜ 方法：Tailscale SSH（mini/studio/Y7000P）+ mDNS + 家庭 LAN 邻居表 + 端口指纹，**全程只读**

| 项 | 结论 |
|---|---|
| **M4 mini** | **M4 Pro / 24GB / macOS 27.0**（Mac16,11，序列 NJK02QWYXG）——**不是空机器**：已在跑 magpie(:3425)、cockpit-mcp、aetherforge OpenAI 网关(:4000/:9290，绑 tailnet)、omlx-embed(:18700)、ollama(:11434，4 个模型)、LM Studio(:1234)、Chrome 远程调试(:9222)；**提供 Tailscale exit node**；swap 8G 已用 6.8G |
| **Mac Studio** | **M5 Max / 18C / 64GB**（Mac17,14）——**已部署另一套 work-agent** `releases/ededb1300e66`（studio health/snapshot/proxy/omlx）；magpie + omlx；926GB 内置 + 外接盘 |
| **Y7000P GPU** | **NVIDIA GeForce RTX 4070 Laptop, 8188 MiB** → 台账「4060/4070 8GB 冲突」**已解决** |
| **NAS** | **小米 NAS `minasc74188`** @ 192.168.31.180（80/443 nginx1.24 + 5000 + 445，**无 SSH**）→ 不能直接作 rsync 备份目标 |
| **HA 盒子** | **已停机** —— 192.168.31.5 全端口关闭、无 `_home-assistant._tcp` 广播，旧 URL 失效 |
| **家庭网关** | **小米路由器** @ 192.168.31.1；家庭 LAN 17 台设备已全表识别（见报告 §3） |
| **三条 agent 线** | 本仓库（UM870 运维，`origin/main`）/ omostation（`~/Workspace`）/ studio 的 work-agent `ededb1300e66` —— **2026-10-21 已定分工**（原状态：互不感知、状态割裂）：本仓库 = 舰队运维中枢（资产注册表 + 只读观测 + 证据回执）；omostation = **被治理对象**，正式任务状态仍由其 Broker 管理；studio = 部署目标 / 纯推理节点。共享契约见 `docs/DOC-LAYERS.md` §4.3 |

**订正记录：** ROADMAP 原写「家庭调度 M4 mini：零：未盘点未部署 0%」「存储：NAS 未接入」「IoT/HA：未盘点」「云端：未盘点」——**四条均与实际不符**，已按实况改写。

**用户决策登记：**
- **⑨ U 盘 GRUB Autoinstall bot-04/05 项已烧入**（用户确认）→ bot-04/05 装机前置已解除
- **⑧ git 历史改写：不做**（采纳建议）—— 泄露口令**已轮换作废**，即便从历史翻出也无法认证；私仓 + 当前版本无明文 + 改写不可逆，残留风险 ≈ 0
- **出口方案改用「带网口的随身 WiFi + 交换机」**，360 P1 降为备选 → `docs/WISP-CUTOVER.md` 已重写（按随身 WiFi 的 LAN 段能否设为 192.168.77.1 分 A/B/C 三种情形给方案）

**附带查证 —— 私钥 passphrase 是否必须：**
> **不是必须的（优先级低）。** MBP **FileVault 已开** ✅、私钥 600 ✅、PVE 仅密钥 + 防火墙 DROP + recovery-key 灾备锚点。passphrase 真正多挡的只有「以你身份运行的恶意进程」一种。
> 且**依赖该私钥的只有 `sync-backups.sh`(09:00)**，`daily_jobs.sh`(08:00) 与 `um870_monitor.sh`(09:30) 均为纯 curl，不受影响。
> 若仍要做：**必须先建用户级 ssh-agent**（MBP 目前 `SSH_AUTH_SOCK` 未设置、`ssh-add -l` 连不上）→ 再 `ssh-add --apple-use-keychain` → 再加 `Host *` 的 `UseKeychain/AddKeysToAgent` → **最后**才设口令。已用一次性测试密钥实测：`BatchMode=yes` 下输出 `Offering public key: ... explicit agent`，agent 能供口令密钥、不会提示。

**2FA 需不需要人在单位：不需要。** PVE 的 TOTP 只能走 Web UI（`pveum user tfa` 只有 list/unlock/delete，API 索引无 tfa 写路径），但 MBP 常年在单位且连着实验网 → 在家经 Tailscale 隧道即可：
`ssh -L 8006:192.168.77.10:8006 xiamingxing@100.68.80.44` → 浏览器开 `http://localhost:8006`

---

## 🔀 2026-10-21 三条 agent 线收敛 + 分支治理 + preseed 暴露收口

**执行者：** Infrastructure Agent（MBP 本机） ｜ **授权：** 用户「按照你的建议，我给你授权」
**范围：** 仓库治理与分支/本地服务面；未连接单位实验网现场，未触碰 `~/Workspace`（改用只读引用）。

### A. 远端分支治理（已执行，SHA 留证）

| 分支 | 处置 | 依据 |
|---|---|---|
| `feat/studio-maintenance-reviewed-20261021` (`a2d3ac4`) | **已删** | patch-id ≡ main `310d998`，已 squash 合入，纯冗余 |
| `feat/unit-egress-reviewed-20261021` (`2fde917`) | **已删** | patch-id ≡ main `6c72666`，已 squash 合入，纯冗余 |
| `feat/c2-active-ancestors` (`64a913d`) | **已删** | 相对 main 无独有文件，仅多 2 个含明文口令的 `preseed/*.seed`；其 launcher 演进 `64a913d` 已被 `.omo/plans/2026-10-20-native-fleet-c2-path-contract.md` 判定为共享集合过宽的**初始候选**，取代它的修订版 `6b23da6` 已在 main 上 |
| `prep/omo-studio-20261019` (`a991efa`) | **保留** | main 的上游历史（`6b23da6` / `792f4f9` 的 SHA 可达性），且 CI 覆盖 `prep/**` |

**删除后远端分支只剩：** `main` (`310d998`) + `prep/omo-studio-20261019`。

### B. 历史明文口令披露登记（只记 SHA，不抄明文）

> **[已验证]** `main` 历史提交 `561cac9` 与 `4d388a9` 曾把 `preseed/bot.seed`、`preseed/bot-02.seed` 提交入库，其中含**明文 root/user 口令**（预置口令；**其明文值与可推导的格式模式均不在本文件复述**，需查证请直接读上述两个提交对象）。
> **现行处置：** 该组口令已于 2026-10-20 全量轮换作废（5 台 bot 各 24 位独立随机口令），**当前有效口令不在历史中**；不改写历史（私仓 + 改写不可逆 + 实际残余风险≈0）。
> **本次订正上一轮的表述：** 上一轮称「明文口令全仓零残留」——那只覆盖**工作树**；**git 历史仍可检出**。
> **实测边界：** 删除分支**不能**消除暴露面 —— `git fetch origin 64a913d` 在删分支后**仍然成功**（GitHub 允许按 SHA 拉取未引用对象，至 GC 前有效）。安全前提是**口令已作废**，不是分支已删。

### C. preseed-http 暴露收口（P0，**本轮新发现**）

> **[已验证]** `com.localbrain.preseed-http` 以 `--bind 0.0.0.0` 提供 `preseed/` 目录下载，其中含 5 个 `.seed` 与 822MB Debian ISO。实测**四个接口全部可达**：127.0.0.1 / 家庭办公网 192.168.17.248 / 单位实验网 192.168.77.2 / **Tailscale tailnet 100.68.80.44**，且 HTTP 根路径直接给出**目录列表**。
> **[已验证]** 逐文件哈希比对：5 个 `.seed` 内的 root 口令与 `.secrets/bot-passwords.txt` 当前 5 条口令**全部不匹配** → 暴露的是**已作废**的旧预置口令，**当前有效口令未泄露**。
> **[已验证]** 但风险为**时间敏感**：bot-04/05 装机后，`.seed` 内的预置口令若重新生效，即构成真实凭据暴露。

**已执行的收紧**（新增 `scripts/preseed-http-bind.sh`，幂等 + 自动备份 + 自动回滚 + 自验证）：

```text
bind 0.0.0.0 → 192.168.77.2
VERIFY OK: 127.0.0.1:8088     → down (http 000)
VERIFY OK: 192.168.77.2:8088  → up   (http 200)   ← bot 装机路径保持可用
VERIFY OK: 100.68.80.44:8088  → down (http 000)   ← tailnet 已断
VERIFY OK: 192.168.17.248:8088→ down (http 000)   ← 办公网已断
```

- 备份：`~/.local/state/preseed-http-bind/com.localbrain.preseed-http.plist.<stamp>.bak`（0600）
- 回滚：`bash scripts/preseed-http-bind.sh --rollback`
- 过程中的两个真 bug（已修）：① `launchctl bootout` 异步、旧进程未退 → 新进程端口占用启动失败（加入「等端口释放 15s」+「等服务就绪 15s」）；② 验证期望值把 127.0.0.1 误判为应可达（绑定单位接口后 loopback 理应不可达）。

### D. 收敛载体落地（本仓内）

| 产物 | 动作 | 验证 |
|---|---|---|
| `config/assets.json` | 顶层新增 `coverage` 段，显式声明单位实验网（`work_lab`）**不纳入本表观测与采集**；um870/vm101/vm102 的 `role` 补「本表不裁决单位域可达性」，`reachability` 保持 `UNKNOWN` | `python3 scripts/fleet_observe.py --check-registry` → `REGISTRY_OK: 23 assets; no connections made` |
| `config/ports.json` | 新建跨线端口索引（12 条），逐条给同名异服消歧结论 | JSON 合法；`project_check.py` 全绿 |
| `docs/DOC-LAYERS.md` | 新增 §4「跨线资产与两域 SSOT 边界」：两域不自动同步、单位域事实由单位域自身回执裁决 | — |
| `docs/ALERT-ROUTING.md` | 新建告警出口统一契约：cockpit 作唯一看板，①③ 作事件生产者，**文件契约不是服务**（不新建 dispatcher） | — |
| `docs/ROADMAP.md` | 家庭调度 55% → **70%**；主控选型定案 | — |

### E. 决策与边界

- **家庭主控 = M4 mini，Mac Studio 定位纯推理节点**：mini 已跑 magpie / cockpit-mcp / aetherforge 网关 / ollama / omlx-embed 并提供 Tailscale exit node；studio 已被 `config/studio.json` 标 `gateway_policy: "AetherForge only"` + `cloud_fallback: disabled`，改其做主控需动已审合同。
- **端口索引不并入 omostation 注册表**：`~/Workspace/protocols/port-registry.yaml` 治理域是 eCOS 体系自身；实验室与家庭端口不属于该域。改为本仓 `config/ports.json` 覆盖全部 fleet 资产，对 omostation 注册表**只读引用 + 消歧**。原计划的跨仓写入已取消（`~/Workspace` 工作区为只读，其 AGENTS.md §0 强制 worktree 隔离）。
- **本仓不另建 dispatcher / 生产任务库 / 模型网关**（承接根 `AGENTS.md` 工程边界）；正式 OMO 任务状态仍由 `~/Workspace` 的 Broker 管理。

### F. 本轮终检

```text
python3 scripts/project_check.py          → PROJECT_CHECK_PASSED: 61 candidate tasks, DAG, sources, documents, shell syntax
python3 -B -m unittest discover -s tests -p test_unit_egress_guard.py   → Ran 61 tests OK
python3 -B -m unittest discover -s tests -p test_studio_maintenance.py  → Ran 28 tests OK
scripts/fleet_observe.py --check-registry  → REGISTRY_OK: 23 assets; no connections made
bash -n scripts/*.sh                      → 全部 PASS
```

---

## 🔴 2026-10-21 附带发现：VM101 出网被 PVE 防火墙全封（根因已定位；⏸ 已决定暂缓，随出口切换一并处理）

> **本条不是本轮收敛改动引起的**，是巡检修复后第一次真正暴露出来的**独立生产故障**。它在 2026-10-21 08:00 的每日任务中造成 3/3 失败。

### 现象与证据

| 观测 | 结果 |
|---|---|
| 巡检 | `issues=[ daily-jobs-failed:3/3(2026-10-21);] daily=2026-10-21 0/3 ok w101{tot=2 ok=0 fail=2 rej=0} w102{tot=1 ok=0 fail=1 rej=0}` → exit 1 |
| 三份结果 JSON | 全部 `status: failed`，错误均为**出网超时**：`page.goto: net::ERR_TIMED_OUT at https://quotes.toscrape.com/`、`timeout`、`timeout` |
| VM101 连通性 | ARP 正常（192.168.77.2 `REACHABLE`）但 **ICMP/TCP 出向全 FAIL**（连同网段的 .10 PVE 也 FAIL） |
| VM101 自身 | iptables filter/nat 策略全 `ACCEPT`；uptime 仅 17:47（10-20 下午重启） |
| MBP 自身出网 | 正常（`quotes.toscrape.com → HTTP 200`，走 en10 → 192.168.17.254） |
| **PVE `/etc/pve/firewall/101.fw`** | **`policy_out: DROP`**，而 `[RULES]` 中**只有 4 条 IN 规则、没有一条 OUT 规则** → VM101 出向被全封 |
| `102.fw` | 无 `[OPTIONS]` → **不受影响**（只有 101 被封） |
| 改动时间 | `101.fw` mtime = **2026-10-21 00:20:17**（`cluster.fw` 10-19 17:35、`102.fw` 10-19 10:26，均未动） |
| 改动来源 | PVE 日志：`Oct 21 00:19:56 sshd-session[157584]: Accepted publickey for root from 192.168.77.2` → **从 MBP 发起**，21 秒后落盘 |
| 密钥指纹 | 该会话使用 **`SHA256:xJJvohciNgadBRqo1akA0zewqPnH5h+6yUGg0Lu2UI0` = `local-brain-um870`（`~/.ssh/id_ed25519_um870`）** —— 本线专用运维密钥，非外部入侵 |
| 触发方式 | MBP 上无 00:19 的 cron/LaunchAgent（`com.localbrain.*` 为 08:00/09:00/09:30；crontab 全为 omostation 的 03:00–07:00 任务）→ **是一次交互式会话** |

**时间线自洽：** 10-20 08:00 每日任务 3/3 成功（policy_out 生效前）→ 10-20 下午 VM101 重启 → **10-21 00:20 改 `101.fw` 加 `policy_out: DROP`** → 10-21 08:00 每日任务 3/3 全失败。

**两条独立证据互相印证：**
1. 巡检「只把 `succeeded` 算通过、其余计入失败」+「读 `~/Results/localbrain/<日期>/*.json`」的修复，让这次失败**第一次没有静默**（此前 `daily_jobs.sh` 恒 exit 0，本故障会完全不可见）。
2. 但**告警只到 macOS 本地通知**（`.secrets/push-url` 至今未配置），所以故障从 00:20 存在到 08:00 任务跑完才被看见，中间约 7.7 小时无人知晓。

### 与三条线收敛的直接关系

**这是「三线已经互相影响」的实证。** 用**本线专用密钥**从 MBP 发起、改的是**本线负责的 PVE 实验网**，结果把**本线的 VM 执行面**封死；另一条线（omostation 的 orca 编排线在 MBP 上活跃运行，见 `~/.bash_history` 大量 `orca orchestration send` 记录）是否有份、或是否为用户在另一会话中的人工操作，**待用户确认**。无论来源如何，都印证了收敛的必要性：三条线对同一批资产的操作**没有统一的变更登记与准入闸门**。

### 修复方案（**改 PVE 防火墙属红线，待用户逐项批准**）

| 方案 | 动作 | 代价 | 适用 |
|---|---|---|---|
| **A. 恢复现状** | `101.fw` 的 `[OPTIONS]` 去掉 `policy_out: DROP`（回到默认 ACCEPT） | 恢复 10-20 之前的行为；出网仍经 MBP 临时 NAT（NETWORK_SECURITY.md 的单独批准例外） | `policy_out: DROP` 属**误配**时 |
| **B. 保留封禁 + 补白名单** | 保留 `policy_out: DROP`，在 `[RULES]` 显式加 `OUT ACCEPT`（到 MBP NAT 路径 + DNS 53/udp+tcp） | 更贴近目标架构；但需逐条确定必要出向目标 | `policy_out: DROP` 属**有意加固**时 |

**执行前必做：** `cp /etc/pve/firewall/101.fw /etc/pve/firewall/101.fw.bak-<stamp>`（PVE 防火墙文件由 pmxcfs 管理，备份须在同目录外或用 `cp -a` 保留属性）。
**回滚：** 还原备份 → `pve-firewall reload`（或 `pvesh set /cluster/firewall/options`）。
**验证：** VM101 → `ping 192.168.77.2` 通、VM101 → `curl https://quotes.toscrape.com` 得 200、重跑 `scripts/daily_jobs.sh` 得 `3/3 ok`、巡检 exit 0。

> 本轮**未执行**该修复：改 PVE 防火墙是仓库明文红线（「PVE 防火墙批量清空」「防火墙变更」需逐项批准），且 `policy_out: DROP` 是有意加固还是误配尚未澄清——选错方案会把一次误配修成一次放行。已在 `tasks/USER-ACTIONS.md` 登记为待批准项。

**⏸ 2026-10-21 后续决策（用户当次指示）：暂缓修复，等随身 WiFi 到货后与出口切换一并处理。**
- **为何暂缓是对的（不是搁置）：** 出口切换（`docs/WISP-CUTOVER.md`）本来就要重定出向路径（撤 MBP 临时 NAT、新增随身 WiFi 出口），届时 `101.fw` 的 `policy_out` 需按新架构一次性定稿；现在改等于改两遍，且中途会开一个不属于目标架构的出向窗口。
- **已补齐的前置分析：** `docs/WISP-CUTOVER.md` §2.1 已把本项列为出口切换的**硬前置**（网关换成 `192.168.77.1` 也一样出不了网），并给出新拓扑下的候选 OUT 规则集与两套只读核验脚本（`scripts/wisp-preflight.sh` / `scripts/wisp-verify.sh`）。
- **复查点：** 随身 WiFi 到货并确定型号后（见 `tasks/USER-ACTIONS.md` #9b），立即回来做上表 A/B 选择。
- **暂缓期间的已知代价（明确接受）：** 每日闭环持续 3/3 失败、巡检持续 exit 1（唯一问题项即此）；**不影响 Ops Engine 观测**——引擎读的是节点可达性与资源水位，不依赖 VM101 出网。
- 本节上方「待批准修复」的表述以本条为准：**状态 = 已定性、暂缓、非搁置**。

## ✅ bot-04 上线（2026-10-21）

| 项 | 值 |
|---|---|
| bot-04 | 2011 mini · i5-2520M · 16G · 207G · 77.24 · machine-id e3881f39 |
| 装机方式 | U盘 Autoinstall bot-04 全自动，源问题已修 |
| 监控 | 纳入 TCP:22 存活检测 |

**Bot 池：4/5 在线（77.21~24），仅 bot-05(77.25) 待装。**

## 🎉 bot-05 上线（2026-10-21）

| 项 | 值 |
|---|---|
| bot-05 | 2011 mini · i5-2520M · 16G · 221G · 77.25 · machine-id da1a4197 |
| 装机方式 | U盘 Autoinstall bot-05 (77.25) 全自动 |
| 监控 | 纳入 TCP:22 存活检测 |

**🏁 Bot 池全满：5/5 在线！(77.21–25)**

## 🔧 Ops Engine v0.2：修完 14 项缺陷并上线（2026-10-21 16:20）

> 起因：[项目现状核验报告](../reports/PROJECT-STATUS-20261021-1600.md) 查出引擎自 15:10 装上后
> **一次都没跑成功**，日志里 136 次 `[FATAL] Read-only file system: '~'`。
> 用户当次授权：全修 + 重启服务 + 统一到仓库路径 + 装 SwiftBar 插件。

### 缺陷与处置

| # | 缺陷 | 处置 | 证据 |
|---|---|---|---|
| E1 | 探针用相对路径 `scripts/node_health.sh`，launchd CWD=/ 找不到 | 改为按 `__file__` 绝对定位 + 经 `bash` 调用（不依赖可执行位） | 8/8 在线 |
| E2 | commit 5b54c16 把 node_health.sh / ops-menu.sh / README.md / requirements.txt **删了**而非移入 | 从 `52acb7c` 取回并归位 `scripts/ops_engine/` | `git show --stat 5b54c16` 4 行删除记录 |
| E3 | 旧 main.py 写 dashboard 用未展开的 `~` 路径 | 改为状态根 `~/.localbrain/ops/`；`os.path.expanduser` 单一来源 | 0 次 FATAL |
| E4 | 进程 15:15 启动、代码 15:22 才改，旧码常驻 | 重载 plist + 明确 `launchctl kickstart` 换码 | 新进程指向仓库路径 |
| E5 | `df` 远程 awk 未转义 + 取错字段，磁盘恒 -1.0 | 改 `df -Pk` + 取 `$4/$2`；同时去 locale 依赖（`/proc/loadavg`、`/proc/meminfo`） | 磁盘 83.1/93.93 GB 等真实值 |
| E6 | `generate_dashboard_summary` 每节点建连接不关闭 | 改用 `count_online_nodes()`，连接用完即关 | `lsof` 计数 0 |
| E7 | `is_active` 同时被当「在线态」与「注册态」；无 `is_online` 列 | schema 增列 + 幂等迁移；`upsert_node` 改 `ON CONFLICT` 不覆盖在线态 | `nodes_online = 8/8` |
| E8 | `cpu_load > 0.90` 与 load average 语义不符 | 改为每核比 `load/cores > 阈值` | config 语义对齐 |
| E9 | 磁盘阈值缺基数 `disk_total_gb` | 采集自动回填 | nodes 表已回填 |
| E10 | plist 指向仓库外副本 | 指向 `<repo>/scripts/ops_engine/main.py` | `launchctl print` 确认 |
| E11 | `ops-menu.sh` 依赖不存在的 `--once` | `main.py` 增加 `--once`（argparse） | 插件刷新动作可用 |
| E12 | SwiftBar 插件未安装 | 新写 `localbrain-ops.5m.sh`，软链装入 Plugins 目录 | 渲染实测 8 节点全显示 |
| E13 | DB 路径 `localbrain-ops` 与安装目录 `local-brain-ops` 三叉 | 统一状态根 `~/.localbrain/ops/` | `ls ~/.localbrain/ops/` |
| E14 | 运行数据 `data/latest_dashboard.json` 进了 Git | 从索引移除 + `.gitignore` | `git ls-files` 已无 |

### 额外查明：更深的根因（此前被误判为代码问题）

- **现象**：引擎在 launchd 下所有节点指标恒为 `None`/`-1.0`，但同一份代码在终端里跑完全正常。
- **定位**：`launchctl submit` 组合测试逐层二分 →
  `launchd → bash → ssh` **通**；`launchd → bash → python3 → ssh` **不通**（`ssh: connect to host …: No route to host`）。
- **根因**：macOS 本地网络隐私（TCC Local Network）按代码签名归属。Homebrew 的
  `/opt/homebrew/bin/python3` 是 ad-hoc 签名，由 launchd 拉起时它自己就是责任进程且无本地网络授权，
  `connect()` 直接返回 `EHOSTUNREACH`；系统自带 `/usr/bin/python3` 不受此限。
- **处置**：plist 改用 `/usr/bin/python3`；引擎去掉 `requests` 依赖（改标准库 `urllib`），
  保持零第三方依赖；PATH 补入 `/sbin`、`/usr/sbin`（`ping`/`nc` 所在目录，缺失会让全部节点误判离线）。
- **意义**：这解释了旧引擎长期全 -1.0 的真因 —— 不只是代码 bug，**服务在 launchd 下从来连不上单位实验网**。

### 验收读数

```
$ /usr/bin/python3 main.py --once
[Engine] Dashboard snapshot written to /Users/xiamingxing/.localbrain/ops/latest_dashboard.json
--- [Cycle Complete] ---          # 8 节点全量，约 3 秒

nodes_online = 8 / 8
192.168.77.10 online=True cpu=0.07 mem=12.27% disk=83.1/93.93GB
192.168.77.21 online=True cpu=0.00 mem= 2.42% disk=194.97/206.72GB
… 8 行全为真实读数，无 -1.0
$ lsof -p <engine> | grep -c ops.db   →  0     # 无句柄泄漏
```

### 归档

- 仓库外旧副本 `~/local-brain-ops/`（含误建的字面量 `~` 目录）与旧 DB 目录 `~/localbrain-ops/`
  已用 `mavis-trash` 可恢复归档；新状态根 `~/.localbrain/ops/` 在位。
- `~/.localbrain-bot-expected-offline` 清空（bot-03 已恢复且实测 TCP:22 可达）。

### 补测时抓出的两个真 bug（合同测试首轮即失败，2026-10-21 16:45）

给引擎补离线合同测试（`tests/test_ops_engine.py`，39 例）后，**首轮跑挂 4 项**，
其中 2 项是 v0.2 修复过程中新引入或长期存在的真问题：

| # | 问题 | 机理 | 影响 |
|---|---|---|---|
| B1 | `get_all_nodes` SQL 绑定数不匹配 | 修「反转 bug」时把 `WHERE is_active=?` 改成 `=1`，却没删绑定参数 | 调用即抛 `sqlite3.ProgrammingError`（当前未被主流程调用，故未暴露） |
| B2 | **告警冷却从未生效** | `alerts_log.timestamp` 用 SQLite `CURRENT_TIMESTAMP`（UTC），冷却窗口用 `datetime.now()`（本地 UTC+8）→ 截止点落在未来 → `timestamp > cutoff` 恒真 | 冷却形同虚设，同类告警会持续刷（Bark 未配置时灌库） |
| B3 | **历史指标每周期被清空** | 同源的时区错位：`cleanup_old_data` 的截止点（本地时间）比库内 UTC 时间戳晚 8 小时 | 7 天保留完全失效，`metrics_history` 每周期被删空 |
| B4 | 探针可执行位 | 重写脚本时丢了执行位 | `check_node` 权限拒绝 → 全部节点判离线（已改为经 `bash` 调用，不依赖该位） |

B2/B3 同源，已在 `db/models.py` 引入 `now_utc()` 统一时间戳来源（与表内默认值同源），
并把 `create_alert` / `get_trend_data` / `cleanup_old_data` 的比较基准一并改为 UTC。

**修复后实测**：`metrics_history` 由 0 行稳定累积到 352 行（08:11→08:45 UTC 连续），
日志 `[DB] Cleaned up 0 old metrics records` 现在表示「7 天内无过期数据」而非「全删」；
告警冷却在测试中验证生效（同类型同窗口第二次返回 0）。

### 服务定义进仓与合同测试接入 CI

- 新增 `ops/ops-engine/com.localbrain.ops-engine.plist` 模板 —— 服务定义此前只在本机
  `~/Library/LaunchAgents/`，换机就会丢掉「必须用系统 python3」「PATH 必须含 /sbin」这两个约束。
- 新增 `scripts/ops_engine/install-service.sh`：渲染模板 → 写入 LaunchAgents → bootout+bootstrap 重载。
  本机已用它重装并重载，服务指向仓库内 `main.py`，`launchctl print` 确认 `state = running`。
- 新增 `tests/test_ops_engine.py`：39 例离线合同测试（不连节点、不发通知），
  覆盖探针 JSON 契约、`/proc` 采集解析、在线/纳管语义分离、旧库迁移幂等、告警冷却、
  状态根隔离、阈值语义、`--once` 单次语义、零第三方依赖、plist 约束。
- CI 新增一步 `Validate Ops Engine contracts (offline, no hosts)`。
  本机全套：`128 tests OK`（原 89 + 新 39），`project_check` 通过。

### 出口切换前置/后置核验脚本（2026-10-21 16:50，为随身 WiFi 到货准备）

新增两个**只读**脚本，把 WISP 切换的前置与收口核验做成一键可跑：

- `scripts/wisp-preflight.sh` —— 切换前。六组检查：候选网关就位（77.1 随身 WiFi / .254 360 P1 备选）、
  网段冲突（是否走实验网接口 en8）、双 VM 网关与出网、PVE 出向策略（101/102/cluster 的
  `policy_out` 与 OUT 规则数）、MBP NAT 现状（ip_forward 与 pf 规则）、备份与快照可回滚性。
  PASS/WARN/FAIL 三态，有 FAIL 则退出码 1。
- `scripts/wisp-verify.sh` —— 切换后。验证双 VM 网关已切到 77.1 且出网 200、
  101/102 出向策略已解封、MBP 转发已关且 pf 规则已撤、
  **默认出口不再走 en10（单位办公网）**、巡检与当日闭环全绿。

**当前实跑结果（切换前）：** preflight `FAIL=2 WARN=7`
（无可达网关=设备未到货；101 出向全封=本 P0）；verify `FAIL=9`，如实反映未收口状态。

**同时补上 WISP 方案的硬前置缺口：** 原 `docs/WISP-CUTOVER.md` 完全没提
`/etc/pve/firewall/101.fw` 的 `policy_out: DROP` —— 而出向被封时，**VM 无论把网关指向
`192.168.77.2`（MBP NAT）还是 `192.168.77.1`（随身 WiFi）都出不了网**，
原方案 §3 步骤 3 的 curl 验证必然失败。已新增 §2.1 说明这一点，
含两个方案（A 恢复默认 / B 保留加固补白名单）与新拓扑下的候选 OUT 规则集，
并说明 `.1` 与 `.2` 只能留其一，否则等于没封。

> 该缺口与 #14 是同一件事：出向策略必须与出口切换一起定稿。
> 2026-10-21 已决定暂缓，等随身 WiFi 到货后一并处理。

## 2026-10-21 16:50 · 四 Track 基建候选 + 温度采集候选：离线审查、缺陷修复与验证（仅筹备，未触碰现场）

上一会话遗留两批未跟踪候选（16:21–16:32 并发写入）：温度采集三件套、lb-worker 服务与合规测试、
五个基建脚本（PBS/tiered-storage/worker 池/node-exporter/UFW 基线）。本轮逐件审查、修复、离线验证。
**全部为零现场动作**：未 SSH 写任何节点、未执行任何部署脚本、未接入活跃引擎。范围与未跑项：

- **lb-worker + 合规测试 `[已验证]`**：`services/lb-worker/app.py`（lb-task/0.1 协议边界：
  unit-restricted/home-private HTTP 400 拒收、命令白名单、异步执行、幂等去重）+
  `tests/compliance/test_data_leak_guard.py`，`/usr/bin/python3` 实跑 **6/6 OK**（127.0.0.1:18080 本机起服）。
- **温度采集三件套 `[已验证]`**：修 4 处缺陷——① `ops_schema_thermal.sql` 在 CREATE TABLE 内声明 INDEX
  （SQLite 语法错误，应用即失败）→ 改独立 `CREATE INDEX IF NOT EXISTS`；
  ② sysfs fallback 的 awk 转义坏（E5 同类）且取错源 → 重写为直读 `/sys/class/hwmon` 纯 POSIX shell 整数运算；
  ③ macOS 路径用 `pmset -g therm`（只有散热压力、无温度）还会把字符串塞进 float 契约 → 诚实返回空并注明前提；
  ④ Windows `CurrentTemperature` 是 0.1 K（裸读会报 300+°C）→ 换算；`temps` 未初始化的 UnboundLocal 一并修。
  ⑤ `thermal_alert.py` 调用不存在的 `insert_alert_log`（一跑必 AttributeError）→ 改 `create_alert`（带 cooldown 防抖）。
  端到端实测：**77.10 k10temp 44.2°C / NVMe 36.8–51.8°C / amdgpu 41.0°C；bot-01 coretemp 62/55°C；77.11 VM 无传感器返回空（诚实）**。
  **决策：登记为 v0.3 候选，不接入活跃 main.py**——引擎刚稳定，接线使每周期 SSH 翻倍（+16 次）且无消费端；
  按 N1–N4 惯例离线实施→验证→登记→接线单独授权。schema 也未应用到 live DB。
- **UFW 基线 `scripts/security/harden-firewall.sh`（候选，未跑）**：修 2 个上线即事故缺陷——
  ① 无 8006 放行，在 UM870 上启用即锁死 PVE 管理；② 缺 `ufw default allow routed`，vmbr0 桥接 VM 流量走宿主
  FORWARD 链，deny routed 会**切断全部 VM 网络**。仅放行 77.0/24。
- **PBS on bot-05 / worker 池 provision `[已验证语法]`（候选，未跑）**：Docker apt 源写死 `bookworm` 而节点是
  Debian 13 → 改 `$(lsb_release -cs)`；provision 依赖 /tmp/app.py 预置但无推送步骤、失败仍打 SUCCESS →
  补前置 guard（缺失即报错并给出 scp 命令）+ 健康检查失败改 exit 1。
- **tiered-storage `[已验证语法]`（候选，未跑）**：`chmod 777` 改 755（no_root_squash 下 root 直写无需 777）；
  ZFS bootstrap 的 quota 5T+8T 超 2×14TB 镜像可用（≈12.7TiB）→ 注释警示插盘后按 zpool 实际调整。
- **node-exporter 批量部署 `[已验证语法]`（候选，未跑）**：ssh 别名 um870/bot-01..05 已核对存在，无需改动。
- 未跑项：所有部署/切换类脚本均未在任何节点执行（红线待批）；温度采集未接入引擎、schema 未入 live DB；
  PBS/UFW/NFS/telemetry 的现场验收全部未做。`project_check` 全绿（61 候选、DAG、shell 语法）。

## 🔐 记忆体系密钥暴露面（2026-10-21 21:37 → 2026-10-22 08:05）

### 一、2026-10-21 21:37–22:10：扫描器落地 + 实际脱敏（上一会话末段）

- **工具**：`scripts/memory_secret_scan.py`（两档密钥闸）＋ `tests/test_memory_secret_scan.py`（11 例）＋
  `.github/workflows/project-check.yml` 新增一步契约测试。判据取自 `local-ops/bin/secret-scan`，
  **不调用被验对象（funes）自己的 ruleset** —— 判据不得与被验对象共享失效模式。
- **发现（当场）**：① 21 处 Tier1 全部集中在本会话自身的 compaction 快照
  （`snapshots/g000000000003--ctx_*.jsonl`，即自污染）；② mavis 运行态 SQLite
  `~/.minimax/v2/sqlite/runtime-state.sqlite` 存 **11 把已登记密钥明文**（127 处命中，
  分布在 `local_runtime_message_rows.data_json` 90 处 + `local_runtime_background_tasks.record_json` 37 处）。
- **处置 `[已验证]`**：备份 → `~/.local/state/minimax-secret-backup-20261021-220818/`；
  快照用既有 `funes-redact-file` 打码 **39 处**（已登记指纹 21 处）；
  新写 `~/local-ops/bin/redact-sqlite-secrets` 做 SQLite 等长脱敏（+ JSON 完整性保险），
  脱敏 **127 处**（已登记指纹 44 处），耗时 15.3s，**复检残留 0**，`pragma quick_check = ok`。
- **遗留（当次未收尾）**：会话在验证后直接结束，**没有最终交付说明**；处置结论未落本台账。

### 二、2026-10-22 复核：mcode 自身活体面已清零，但「原文副本」成了最大一层

以 `memory_secret_scan.py` 自身判据复扫（只读，未改任何现场）：

| 面 | 文件 | 体积 | Tier1 | Tier2 |
|---|---|---|---|---|
| 活体 `~/.minimax/v2/sessions` | 191 | 38.9 MB | **0** | **0** |
| 活体 `~/.minimax/v2/sqlite` | 6 | 162.1 MB | **0** | 6 |
| `~/.local/state` 全量 | 23,766 | **9.64 GB** | **873** | **4,583** |
| └ `secret-sanitize-backup-20261021-210650` | 11 | 5.54 GB | **769** | 4,346 |
| └ `funes-stale-quarantine-20261021` | 2 | 2.96 GB | 14 | 29 |
| └ `minimax-secret-backup-20261021-220818` | 4 | 95 MB | 65 | 101 |
| └ 其余 43 个文件 | 43 | 约 0.15 GB | 25 | 107 |

> ⚠️ **上表只覆盖 mcode 自身的两个面**。`agent-sessions` / `agent-configs` 两个聚合面此前**从未真正扫过**
> （见本节三的第三个静默零），所以「活体面已清零」**不适用于 agent 会话与配置面** —— 详见本节三。

- **备份区之外的具体命中文件（Tier1=25，`[已验证]`）**：
  `omostation/backups/20260812T115000+0800/{zcode-config.json(7), codex-config.toml(4),
  claude-provider-settings.json(1), claude-3p-desktop-config.json(2)}`、
  `omostation/backups/20260813T080745+0800/claude-3p-desktop-config.json(2)`、
  `omostation/backups/20260812T154500+0800-claude-3p-cockpit/claude_desktop_config.json(2)`、
  `omlxc/client-integration-20260814T0728+0800/opencode-v1.json(3)`、
  `hermes-env-backup-20261007/{scribe,exec,chair,audit}.env(各1)`。
  另 `~/.local/state/zsh/history` 有 Tier2 1 处。
- **命中按密钥分布**：zhipu 系 4 个指纹（zhipu-leak-01/02/03 + zhipu）合计 **613 处 / 70%**，
  其余为 kimi-code 40、minimax 27、opencode-go 28、scnet 15、search-firecrawl 14、github-gh 13、
  search-brave 13、openrouter 13、kiwivm-bwg2/3 20、search-tavily 10、siliconflow 7、zhipu-0 4、
  deepseek 56（**已轮换**，扫描器单独标出）。
- **指纹归属**：密钥登记表现行 35 / 已轮换 1；`minimax-secret-backup` 命中的 11 个指纹中
  **10 个属现行有效密钥**（zhipu-leak-01/02/03、zhipu、scnet、github-gh、
  search-brave/tavily/firecrawl、kiwivm-bwg2），仅 `deepseek` 已轮换。
- **结论**：**问题不在 mcode 的活体面，在副本**。备份/隔离区的唯一用途是回滚，而回滚恰好是把明文带回来的动作；
  且它们**不在扫描面清单内**，所以「Tier1 零命中」给出的是假保证。
- **本轮只读未做**：未删除任何备份、未轮换任何密钥、未推送任何分支。

### 三、本轮修复（2026-10-22 08:05 → 08:40，只改本仓代码与文档）

**四个静默零**（都是「看起来干净、实际没扫」或「闸门根本没在判定」）：

| # | 静默零 | 症状 | 修法 |
|---|---|---|---|
| ① | 文本模式扫二进制 | `.lance` / `.sqlite` 假阴性 | 上一会话已修为按字节扫 |
| ② | 面路径指向**单文件** | `os.walk` 对文件产出为空 → `files=0` / 零命中 | 改为文件路径直接扫 |
| ③ | 面路径是**逗号聚合** | `os.path.exists(整串)` 恒为 False → **整个面被跳过** | 存在性改为逐根判断 |
| ④ | 登记表依赖 **PyYAML** | `import yaml` 失败 → `load_known` 静默返回 `{}` → 全部降级 Tier2 → **Tier1 闸门结构上永不可能阻断** | 内置最小 YAML 解析器兜底；读空即退出码 2 |

- **③ 是最严重的**：`agent-sessions`（21 个根：`.claude/projects` / `.codex` / `.kiro/sessions` / `.grok/sessions` /
  `.copilot/session-state` / `.factory/sessions` …）与 `agent-configs` **一次都没真正跑过** ——
  而它们正是 agent 会话语料的所在面。上一会话「活体面已清零」只对 mcode 自身的两个面成立。
- **④ 只在本机不暴露**：PyYAML 装在 user site-packages（`~/Library/Python/3.15/...`），
  CI 机器、`/usr/bin/python3`、别的账号都没有 → 闸门会静默退化成「永远放行」还打印「✅ Tier1 零命中」。
- **本次改动**：
  ① 补两个面 —— `mavis-runtime-db`（`~/.minimax/v2/sqlite`，快面，实跑 5.3s / Tier1=0）
     与 `local-state`（`~/.local/state`，**非快面**，9.64GB / 23,766 文件 / 340s）。
  ② 修 ②③④ 三个静默零（代码位置见 `scripts/memory_secret_scan.py` 的 `scan_surface` / `load_known` / `main`）。
  ③ 面清单移除已不存在的 `~/.droid` 根（新测试当场抓到）。
  ④ 契约测试 11 → **19 例**（新增 8 例：新面在册、`local-state` 不进快面、单文件面被扫、
     聚合面被扫、聚合面各根存在、内置解析器读数、内置解析器与 PyYAML 一致、空登记表退出码 2）。
  ⑤ 测试改用**自带检测器 mock**，不再依赖本机 `~/local-ops/bin/secret-scan` ——
     上一会话加进 CI 的那一步本来跑上去必然是「缺少检测器」退出码 2（CI 机器没有它）。
- **校正后的真实读数（只读复扫）**：

| 面 | 文件 | 体积 | Tier1 | Tier2 |
|---|---|---|---|---|
| `mavis-sessions` | 191 | 38.9 MB | 0 | 0 |
| `mavis-runtime-db` | 6 | 162.1 MB | 0 | 6→42（自污染，见下注） |
| **`agent-sessions`** | 241,570 | **38.1 GB** | **995** | **13,576** |
| `agent-configs`（相对上一面的差集） | 36,955 | 1.78 GB | **65** | 373 |
| `local-state` | 23,766 | 9.64 GB | **873** | 4,583 |

  **全机 Tier1 合计约 1,933 处** —— 活的 agent 会话与配置面（1,060 处）比备份副本（873 处）还多。
  `agent-configs` 差集里的 65 处含**活体配置**：`~/.factory/settings.json`(5)、`~/.reasonix/.env`(1)、
  `~/.reasonix/config.json`(1)、`~/.copilot/settings.json.bak-…`(8)、`~/.factory/snapshots`(14)、`~/.reasonix/projects`(6) 等。

  **`agent-sessions` 按根拆分（Tier1 / Tier2）** —— 处置粒度用：

  | 根 | 文件 | Tier1 | Tier2 |
  |---|---|---|---|
  | `~/.gemini` | 79,280 | **343** | 1,911 |
  | `~/.claude/projects` | 779 | **184** | 85 |
  | `~/.copilot/session-state` | 46,116 | **156** | 2,178 |
  | `~/.grok/sessions` | 4,613 | 68 | 626 |
  | `~/.hermes/sessions` | 476 | 65 | 0 |
  | `~/.factory/sessions` | 385 | 57 | 10 |
  | `~/.codebuddy` | 27,591 | 49 | 3,578 |
  | `~/.openclaw` | 1,027 | 32 | 199 |
  | `~/.kimi-code/sessions` | 2,967 | 20 | 530 |
  | `~/.codex` | 44,877 | 9 | 4,294 |
  | `~/.reasonix/sessions` | 441 | 6 | 11 |
  | `~/.zcode` | 7,702 | 4 | 77 |
  | `~/.pi` | 92 | 2 | 5 |
  | `~/.kimi/sessions` · `~/.cline` · `~/.prime` · `~/.qoder` | 10,965 | **0** | 72 |
  | **合计** | 241,570 | **995** | 13,576 |

  > 注：`mavis-runtime-db` 的 Tier2 会随本会话自身 transcript 增长（会话里出现密钥形态字面量即被记 Tier2），
  > **Tier1 结论不受影响**。因此 **`--strict` 不适用于会话面** —— Tier2 必须人工分诊，不能自动阻断。

- **文档订正**：`docs/MEMORY-INVENTORY.md` §7 原称「密钥暴露面处置记录：`tasks/PROGRESS.md` 2026-10-21 段」，
  当时该段**并不存在**（仅本段补上）；测试数由 11 改为 19；新增 §8 记录副本层与活体面校正。
  `.omo/STATE.md` 与 `docs/START_HERE.md` 同步。
- **验证**：`python3 scripts/project_check.py` → `PROJECT_CHECK_PASSED`；全量单测 149 项全过
  （原 131 + 新 19）；本机与**模拟 CI 环境**（HOME 无 `~/local-ops`、无 PyYAML）各跑一遍 19 项，均通过；
  `mavis-runtime-db` 与 `local-state` 实跑回归；待入库内容用本扫描器自查 Tier1=0 / Tier2=0；
  内置解析器与 PyYAML 对真实注册表读数**完全一致**（36 指纹）。
- **未做**：备份处置方式待用户拍板（删 / 移出本机 / 先轮换现行密钥）；密钥轮换需在各自厂商后台操作，
  非本机可完成；分支未 push、PR 未开（按 `docs/GITHUB-MAINTENANCE.md` 须用户当次授权）。
## 2026-10-22 15:20 · 第二层出网阻断：MBP 临时 NAT 硬绑 en10（只读核验，未改任何配置）

承接 10-21 的核验。**发现 §2.2 只报了第一层阻断（PVE 防火墙），实际有两层。**

### 事实

```
$ cat /etc/pf.anchors/mbp-nat
nat on en10 from 192.168.77.0/24 to any -> (en10)
```

入口匹配 `en10`、出口也译到 `en10`，**规则硬绑接口名**。macOS 对 USB/Thunderbolt 网卡会重新编号，
对不上名字即**静默失效**（pf 不报错、规则还在、流量却不再被 NAT）。

- 2026-10-22 15:13 `ifconfig en10` → **接口不存在**；同一物理网卡现为 `en11`
  （USB 10/100/1G/2.5G LAN，MAC `00:e0:4c:68:03:77`），**APIPA `169.254.121.6`**，未拿到单位网地址
- 系统日志 2026-10-22 01:48–01:58 仍有 `interface: en10` 活跃流量 → 当时 NAT 正常
- 每日闭环：08:00 时 `102-browser-check` succeeded（VM102 靠 MBP NAT 出了网）；
  15:13 后 VM102 也返回 HTTP 000
- `101.fw` mtime 仍 `2026-10-21 00:20:17`，**内容一字未改**；`en8` 实验网口始终在位

### 推论

**每日闭环成功率不是稳定健康信号** —— 随 MBP 物理位置与网卡编号漂移。
今日「1/3 成功」= 08:00 时 MBP 尚在单位；换网后 NAT 规则失配，VM102 也一起断。

| 层 | 位置 | 影响 | 何时存在 |
|---|---|---|---|
| 第 1 层 | PVE `101.fw` `policy_out: DROP` | 只影响 VM101 | 24/7，未修 |
| 第 2 层 | MBP `pf nat` 绑 `en10` | **101+102 全部** | 仅当 MBP 在单位且网卡未重新编号 |

**WISP 独立出口的价值因此更高一层**：切换后 VM 直指 `192.168.77.1`，不经 MBP 转发，
**第 2 层整层消失**，也不会再有「网卡重新编号 → NAT 静默失效」。

### 16:00 复测：接口角色定案 + 两条 15:13 结论被订正

新增只读诊断脚本 `scripts/mbp-nat-anchor.sh` 后，拿到两个此前没有的事实。

**接口角色（`networksetup -listallhardwareports`，跨接口重编号稳定）**

| 接口 | 硬件端口 | 地址 | 角色 |
|---|---|---|---|
| `en8` | USB 10/100 LAN | `192.168.77.2` | **实验网口** |
| `en11` | USB 10/100/1G/2.5G LAN | `192.168.17.248` | **单位办公网口**，且是**默认路由出口**（网关 `192.168.17.254`） |
| `en0` | Wi-Fi | `192.168.44.114` | 次级默认路由（`192.168.40.254`） |

**原 `en10` 就是现在 `en11` 那块卡** —— 脚本按硬件端口反查确认（`USB 10/100/1G/2.5G LAN` → `en11`）。
后台日志佐证：`en10` 最后出现于 2026-10-22 15:21，同一块卡随后以 `en11` 出现且「has no specific unit」。

**订正 1（事实）**：15:13 记的「`en11` 在 APIPA `169.254.121.6`、未拿到单位网地址」**已过期**。
16:00 实测 `en11` 已取得单位网地址 `192.168.17.248`，且**是 MBP 当前默认路由**。
→ 含义：MBP 此刻**在单位网路上**，其全部出向流量（不只是 NAT 转发）都经单位办公网。
这与 `08-DECISIONS-AND-RISKS.md` K01（MBP 双网口合规性未获单位确认）叠加，属**已知的待确认项**，非本次新问题。

**订正 2（推论）**：既然 `en10/en11` 是**单位办公网侧**、`en8` 才是实验网侧，
那么 `nat on en10 from 192.168.77.0/24 to any -> (en10)` 的实际效果是
**把实验网经单位办公网出网** —— 正是交接包红线里「个人实验网 ↔ 单位业务网跨域转发」那条。
**因此「修好这条 NAT」= 恢复一条跨域通路，属红线动作，须单独批准；本轮不主动修。**
正解仍是 WISP 切换后整层撤除。

### 本轮新增交付物

- `scripts/mbp-nat-anchor.sh` —— **只读**诊断脚本：查规则绑定接口是否还存在、当前出口接口、
  实验网口、硬件端口映射，并打印候选规则与手动修复命令。**脚本永不自行修改系统**，退出码 1 = 静默失效已发生。
  实测输出：`FAIL 接口 en10 不存在` + `原 en10 那块卡现在的接口名 = en11`。
- `docs/MBP-NAT-ANCHOR.md` —— 完整变更单（目标 / 执行路径 / 影响 / 命令 / 备份 / 回滚 / 验证），
  含「只修 NAT ≠ 修好」的提醒（VM101 的第 1 层阻断仍独立存在）。
- `docs/UOS-ACCESS-CHECKLIST.md` —— UOS 只读盘点清单（可拷到那台机器本机跑）+ 15 项回填模板
  + 三种场景后续路径 + 三条红线。**零授权交付物。**

### 登记

- `docs/WISP-CUTOVER.md` 新增 **§2.2**（含实测表与两层对照）+ **§2.3**（接口角色定案与红线提示）
  + §5 风险表补一行
- `tasks/USER-ACTIONS.md` #14 补注第二层与「成功率非稳定信号」
- `tasks/USER-ACTIONS.md` 新增 **#15 单位 UOS 接入意向**（需本人回答三问）
- `reports/PROJECT-STATUS-20261021-1600.md` 追加 **§10**（第二层阻断 + UOS 边界 + 16:00 复测订正），
  报告正文改动后**重新登记 REVIEWED SHA**（`scripts/reports_catalog.py`）——
  否则审阅范围会静默失效，这正是新增的 `tests/test_reports_registry.py` 要防的事

### 零现场动作

未改 pf、未改 PVE、未改网卡配置、未重启服务、未发通知。
`ssh -n` 免密 sudo 不可用，`pfctl -s nat` 未能直接读取，规则内容取自 `/etc/pf.anchors/mbp-nat` 文件本体。
新增脚本 `mbp-nat-anchor.sh` 全程只读：**未写 anchor、未 reload pf、未改任何系统配置**。

### 16:10–16:15 探活假阴性 + bot-05 非预期掉线

**假阴性（已修）**：16:0x 首次跑 `wisp-preflight.sh` 得到 `VM 101 不在线` / `VM 102 不在线` /
`101.fw 不存在`，一度看起来像整段实验网掉线。实际是 **MBP 上陈旧 ARP 缓存**：

```
$ ping -c1 192.168.77.10   → No route to host
$ arp -d 192.168.77.10
$ ping -c2 192.168.77.10   → 2 packets received, 0.0% packet loss
$ nc -z 192.168.77.10 8006 → 开放
$ nc -z 192.168.77.21 22   → 开放
```

修法（`scripts/wisp-preflight.sh` / `scripts/wisp-verify.sh`）：新增 `probe_host()`，
ping 失败先 `arp -d` 再重试，两次都失败才判离线；`ssh_to()` 同样加一次「清 ARP 后重试」。
**输出必须捕获后再打印**，否则两次尝试的结果会拼接（修前出现过 `HTTP 000000`）。
验证：主动清空 `.10/.11/.12` 的 ARP 后重跑，两台 VM 均正确判 `PASS 在线`，输出恢复为单值 `HTTP 000`。

**bot-05 真掉线**：`192.168.77.25` 的 ARP 为 `(incomplete)`、ICMP 100% 丢包、TCP:22 不通；
bot-01~04（`.21`~`.24`）ICMP 与 SSH 全部正常 → 排除交换机/链路/网线层面。
`~/.localbrain-bot-expected-offline` 为空名单 → 属**非预期掉线**，巡检 `bot-05-down` 告警成立。
需现场确认（断电/移动/接线松动），已登记 `tasks/USER-ACTIONS.md` #16。

**16:11 预检基线**（`bash scripts/wisp-preflight.sh`，`FAIL=2 WARN=7`）：

| 项 | 结果 |
|---|---|
| 候选出口网关 | ❌ FAIL —— `.1` 与 `.254` 均不可达（随身 WiFi 未接线） |
| 双 VM 在线 | ✅ PASS（清 ARP 后） |
| 双 VM 网关 | ⚠️ 仍是 `gw=192.168.77.2`（MBP NAT），切换时需改 |
| 双 VM 出网 | ⚠️ `HTTP 000` |
| PVE `101.fw` | ❌ FAIL —— `policy_out=DROP`，OUT 规则 0 条 |
| PVE `102.fw` / `cluster.fw` | ✅ `policy_out=ACCEPT` |
| MBP 转发 | ⚠️ `net.inet.ip.forwarding=1`，切换后需撤 |
| 备份 / 快照 | ✅ 48h 内 4 个新备份；还原演练标记 2026-10-17；`backup-staging` 可用 |

> 两个 FAIL 与「随身 WiFi 到货后一次做完」的计划一致：网关项等接线，防火墙项等出口方案定稿后合并处理。

**16:13 verify 基线**（`bash scripts/wisp-verify.sh`，`FAIL=8`）：全部为「尚未切换」的预期状态
（双 VM 网关未改、出网 000、101 出向仍封、MBP 转发仍开、默认出口仍经 `en11` 单位网、巡检 exit 1、今日闭环 0/3）。

**附带观察**：MBP `en8`（USB 10/100 LAN）`netstat -ib` 的 `ierrors` 累计约 343 万，
3 秒采样无增长 → 是历史累计值而非当前链路故障；但量级偏大，切换日若持续增长需查线缆/供电。

### 16:20–16:50 溯源定案：`101.fw` 那次改动的来源已查清

起因：`tasks/USER-ACTIONS.md` #14 里挂着一条「**是不是你或另一条线在那个时间点做的？请确认**」。
本轮用现场证据把它查实，**不再需要靠回忆**。

#### 证据链（全部 `[已验证]`）

| # | 证据源 | 读数 | 推出什么 |
|---|---|---|---|
| 1 | `101.fw` mtime | `2026-10-21 00:20:17` | 改动时刻 |
| 2 | PVE `/var/log/auth.log` | 00:19:56–00:20:08，6 个 `Accepted publickey for root from 192.168.77.2`（端口 64648/64652/64654/64655/64689/64694） | 来自 **本 MBP**（实验网口），**公钥**认证 |
| 3 | 密钥指纹 | `SHA256:xJJvohciNgadBRqo1akA0zewqPnH5h+6yUGg0Lu2UI0` = `~/.ssh/id_ed25519_um870` | 用的是**本仓自己的密钥** |
| 4 | 会话形态 | 无 TTY、秒级断开（64648 当秒即断） | **一次性命令**，非交互式 shell |
| 5 | PVE `/root/.bash_history` | mtime 停在 `Oct 20 09:47`，全文 26 行无防火墙命令 | 交互式 shell 没参与 → 与 #4 互相印证 |
| 6 | PVE `pveproxy/access.log*`（含轮转 5 代） | 全时段**零条** `firewall` 相关 GET/PUT/POST | **不是经 Web UI / API 改的** |
| 7 | 同期 pveproxy | 每 2 秒轮询 `cluster/tasks`、`cluster/resources`、`qemu/102/status/current`、`rrddata`、`network-get-interfaces`，来源同为 `192.168.77.2` | 当时**本机浏览器开着 PVE 控制台** |
| 8 | 仓内 `scripts/security/harden-firewall.sh` | 是 **UFW**（bot/UM870）脚本，`ufw --force reset` 那套，不碰 `/etc/pve/firewall`；且 19:03 才入库（晚于事件 19 小时） | 排除 |
| 9 | mcode 会话记录 | 存在 `ssh um870 'cat > /etc/pve/firewall/cluster.fw' <<'EOF'`；`cluster.fw` mtime = `Oct 21 16:39`，含 `[IPSET sandboxvms]` + `IN DROP` | **同一手法直接写 PVE 防火墙文件**，与 #2~#7 完全同源 |
| 10 | mcode / Claude Code / Codex / Gemini / Copilot / Grok / Factory 会话面全检索 `101.fw` | 只命中 10-21 的调查文本，**无原始写入命令** | 具体是哪一次会话已不可追溯 —— **不编造更细的归因** |

#### 定案

**这是本机上的一条 agent 线，用本仓密钥，直接写 PVE 防火墙文件造成的 —— 不是用户的 Web UI 误操作，
也不是任何脚本的批量配置。** 「三线互相影响」由此得到实证。

**方案定性随之改变：`policy_out: DROP` 是误配，不是有意加固 → 方案 A（恢复默认）是正解。**
既然它从未是一次有意的安全决策，恢复**已记录在案的 10-20 之前状态**比新造一份 OUT 白名单更保守
（方案 B 的白名单不全时任务照样超时，`docs/WISP-CUTOVER.md` §2.1 已警告）。

**但仍不能单独只改 `101.fw`（理由比原来更硬）：**
单独去掉 `policy_out: DROP` → VM101 出向放开，但**第二层 NAT 仍断**（en10→en11），VM101 依旧无出口；
而一旦有人临时修好 MBP NAT（"临时续命"路径），VM101 就会**经单位办公网出网** = 跨域红线。
单独改会造出「出向已开、出口未通」的半开状态，且堵着的那层一旦被绕过就跨域了。
**正确顺序：WISP 切换（网关直指 77.1）→ 定稿 101.fw → 最后撤 MBP NAT。**

#### 本轮新增交付物（治本 + 明早可用）

| 文件 | 作用 |
|---|---|
| `scripts/security/pve-fw-backup.sh` | 改任何 `.fw` 前先备份：把 `/etc/pve/firewall/*.fw` 复制到 `/root/fw-backups/<时间戳>/` + `MANIFEST.txt`（含时间、原因、sha256）。**只加副本，不动规则。** |
| `scripts/new-vm.sh` | 写 `$VMID.fw` **之前**自动调用同款备份并写 MANIFEST —— 把「agent 直接写防火墙文件」这条路径补上回滚点 |
| `AGENTS.md` | 新增规则：改 `/etc/pve/firewall/*.fw` **必须先备份 + 在 PROGRESS 登记原因**，agent 不得无备份直写（附本次事故为理由） |
| `scripts/wisp-cutover.sh` | 明早的一次性执行包，**默认 dry-run**：快照 → 备份防火墙 → 定稿 101.fw（方案 A 默认 / B 用 `--keep-policy-out`）→ 改双 VM 网关 → 重启并验证 → 打印撤 NAT 的手动命令与回滚 |

#### 实跑验证

```
$ bash scripts/security/pve-fw-backup.sh "首次验证备份助手"
/root/fw-backups/20261022164605
# 目录内容：101.fw 102.fw cluster.fw + MANIFEST.txt（含 sha256 三份）
$ bash scripts/wisp-cutover.sh          # dry-run
[FAIL] 新出口网关 192.168.77.1 不可达 —— 随身 WiFi 未接线
[PASS] VM 101/102 在线、PVE SSH 可达
# 其余 6 步全部只打印将要执行的动作，未做任何改动
```

**本轮唯一一次远端写操作**：在 PVE 上新建 `/root/fw-backups/20261022164605/`（纯新增备份副本，
未改任何防火墙规则、未 reload、未重启任何服务）。

#### bot-05 订正

原判定「非预期掉线、需现场确认」**已订正**：16:38:30 复测 ICMP + SSH 三连全通，**已自行恢复**，
引擎拿到真实采集值（cpu 1.27 / mem 3.38% / 磁盘 206G）。掉线窗口 **07:52:29（最后温度读数）→ 16:2x**。
**排除过热**：最高 70°C，远低于 80/90 阈值。最可能是上午散热维护期间关机、维护后漏开机
（`~/.localbrain-bot-expected-offline` 备注恰为「2026-10-22 散热维护已结束」）——**此为推断，非实证**，
已登记 `tasks/USER-ACTIONS.md` #16，只剩「是有意还是意外」这一问。

### 16:55 报告来源索引：在有原件的 mini 上刷新（闭环）

改了报告正文 → SHA 变 → `scripts/reports_catalog.py --check` 在**有原件的机器**上必然失败，
这是设计（`REVIEWED` 字典的变更会计入扫描结果）。本轮把这个缺口闭环了。

**为什么必须去 mini**：本 MBP **没有**那 6 份原件（`home-agent-plan-v3.zip`、两份织星全量包 zip、
人本专册 docx/pdf），`materials/` 也不在本机。`--refresh` 的护栏会正确拒绝：
「已有来源缺失；不能在无原件副本上缩减权威索引」。原件集中在 mini。

**做法（不碰 mini 的主工作树）**：在 mini 上 `cp -a` 一份临时副本 → 切到本分支 →
`--refresh` → 只把两个生成文件取回 → 删副本。mini 的 `~/Project/work-agent` 保持在 `main`，
未切分支、未改文件（除既有 `?? .serena/`）。

**实测 `[已验证]`（mini 上）**：

```
refresh 前 --check → FAIL: 公开来源发生变更或未收录；请审议后--refresh
$ python3 scripts/reports_catalog.py --refresh
REFRESH: 公开来源10份；local快照131份；未知来源0份
refresh 后 --check → PASS: 公开来源与导航一致；当前local数量131
```

**取回后校验**：索引中 `PROJECT-STATUS-20261021-1600.md` 的 `sha256` =
`5475ff562c9f5217829675612ff5432962431a7673ab1460a20df6e44bdfda34`，
与本机 `shasum -a 256` 实测**逐字一致**，`review_status` = `REVIEWED`，
10 份来源、未知来源 0 份。

**变更**：`reports/source-catalog.json`（observed_at → `2026-10-22T08:55:29Z`，
local 证据 7 → 131 —— mini 上真实数量）与 `reports/CATALOG.md`（报告 scope 补上第二层阻断与 §11 溯源）。

**本轮在 mini 上的写操作**：仅 `/tmp/wb-refresh` 临时副本内的两个生成文件，
以及副本删除；**mini 主工作树零改动**。

## 2026-10-22 15:30 · Ops Engine v0.3：温度监控接入引擎 + SwiftBar 展示 + 过温策略门闸

用户授权「接入引擎」并要求过温告警 + 降载/休眠、空闲默认休眠。已接入并实测；**自动休眠按证据保持关闭**（原因见下）。

**接入内容 `[已验证]`**
- `main.py` 巡检周期新增温度采集段：仅在线节点、按 `os_version` 免 `uname` 探测（每节点 1 次 SSH）；
  读数写 `thermal_history`（含阈值与 normal/warning/critical 状态），过温走既有 `create_alert`（cooldown 防抖）。
- `db/models.py`：`init_db` 幂等附加 `ops_schema_thermal.sql`；新增 `insert_thermal`；`cleanup_old_data` 一并清 7 天前温度记录。
- 采集器改为 **hwmon 优先**（fleet 无节点装 lm-sensors，原 sensors 主路径必然失败白耗一次 SSH）。
- 快照新增 `max_temp_c` 与每节点 `metrics.max_temp_c`/`temp_sensors`（前 3 高）；
  SwiftBar 插件菜单栏显示 `🌡75.0°C`（≥80°C 换 🔥），下拉新增「全舰队最高温（节点）」与每节点温度。
- 周期耗时 3s → **7.7s**（8 节点，含温度）；服务已 `launchctl kickstart -k` 重启并由**服务自身**写出带温度的快照。

**实测读数 `[已验证]`**（散热维护后，对比 10-21）
| 节点 | 最高温 | 10-21 |
|---|---|---|
| UM870 PVE | 38.8°C | 39.1 |
| bot-01 | 55.0°C | 56 |
| bot-02 | 75.0°C | 77 |
| bot-03 | 72.0°C | 77 |
| bot-04 | 73.0°C | 74 |
| bot-05 | 68.0°C | 61 |
| VM 101/102 | 无传感器（正常） | 同 |

`thermal_history` 落库 27 行 / 6 节点。bot 阈值设 **80/90**（非常见 75）：实测空载 47–77°C，75 会常态刷告警。

**过温/休眠策略：已实现，门闸关闭 `[设计]`**
- `thermal.on_critical=notify`（默认，生效中）；`sleep` 动作已实现（SSH `systemctl suspend -i`）但**未启用**。
- `thermal.idle_sleep_enabled=false`，引擎**不实现**自动空闲休眠。原因：当前无任何派工器向 bot 池下发任务，
  「无任务」对 5 台 bot 恒成立 → 打开等于整池睡死，且没有「派工前唤醒」逻辑就没人能叫醒。
- 唤醒能力证据：bot 网卡 `device/power/wakeup=enabled`（sysfs 已核对），`sleep.target` 已加载；
  但 **ethtool 未装、WoL 魔术包唤醒未实测**。已提供 `scripts/ops_engine/scripts/bot_sleep.sh`（睡前查忙碌进程）
  与 `bot_wake.sh`（零依赖 Python 发魔术包，可选验证是否真醒）；魔术包格式离线校验通过（102 字节 / FF×6 / MAC×16）。
- **未跑项**：未挂起任何节点、未做「睡一台醒一台」实测；WoL 验证通过前不切 `sleep`。

**验证**：`tests/test_ops_engine.py` 39/39 OK、`tests/compliance/test_data_leak_guard.py` 6/6 OK、
`project_check` 全绿、插件 `bash -n` 通过、引擎版本 0.2.0 → 0.3.0。README 新增「温度监控与过温策略」章节与排障项。

### 2026-10-22 16:05 · 物理绝对上限（硬件安全闸）

用户要求：设置物理绝对上限，超限则逐步关机并通知。已实现并单测覆盖，**当前为 dry_run 演练模式**。

- 阈值 `thermal.absolute.shutdown_c`：bot/vm **93°C**、host **98°C**，独立于预警(80)/危急(90)阈值，不受 `on_critical` 门控。
- 逐步卸载：多节点同时超限按 **bot → vm → 宿主** 顺序（`CRITICALITY_RANK`）。
- 宿主机特殊：先优雅关掉全部 VM 卸载负载，等 20s 复测，仍超限才关宿主（通知写明舰队将离线）。
- 通知：`osascript` 本机弹窗 + 声音 + 写 `alerts` 表（Bark 未配置时这是唯一能到达用户的通道）。
- **三重防误杀 `[已验证]`**：① 读数 >125°C 判传感器故障只告警；② 关机前**独立复测**，回落则取消、取不到读数则只告警（宁漏勿杀）；③ `dry_run=true` 只打印命令。
- **当前 `dry_run=true`**：功能已上线并覆盖单测，但不会真的关机。转实战需把 `thermal.absolute.dry_run` 改 `false`。

**验证 `[已验证]`**：新增 `tests/test_thermal_guard.py` **12/12 通过**（含：回落取消、复测失败不关机、异常读数不关机、确认超限才关机、卸载顺序、dry_run 不发 SSH）；
引擎合同 39/39、合规 6/6、`project_check` 全绿；真实周期跑完 `ThermalGuard` 零动作（实测最高 76°C < 93）；
服务已 `kickstart -k` 重启并产出 16:03 快照（7 节点在线 / max_temp_c 76.0）。README 补「物理绝对上限」章节与阈值表。

**未跑项**：真实高温触发未实测（无节点达 93°C 且 dry_run 开启）；关机与 WoL 唤醒路径仍未实测。

### 2026-10-22 16:10 · 顺带修复：ops/studio/configure-omlx.py 的 Python 3.9 不兼容

`[已验证]` 全量测试发现预存在缺陷：`ops/studio/configure-omlx.py:51` 用 `dt.datetime.now(dt.UTC)`，
而 `datetime.UTC` 是 **Python 3.11+** 属性，本机系统解释器 3.9.6 上必抛 `AttributeError`
（`tests/test_studio_maintenance.py` 因此 error，与本次温度改动无关）。
改为 `dt.timezone.utc`（全版本可用，语义等价）。修复后 **162/162 全量测试通过**。

### 2026-10-22 16:55 · P0/P1 收尾：bot-05 掉线定性 + 掉线告警 + 日志时间戳

**P0-a bot-05 `[已验证]`**：07:52→16:47 掉线近 9 小时。三观测点（MBP/bot-01/PVE）ARP 全 INCOMPLETE
→ 二层无响应，非路由/防火墙问题。**用户手动断电重启后恢复**（16:47 启动，ping 20/20、SSH 3/3、温度 68/63/67°C）。
根因（为何自行掉电/挂死）仍未定，需留意是否复现；WoL 未使用（机器在引导中，非关机态）。
**P0-b 通知 `[用户陈述]`**：用户决定暂不配 Bark，接受「仅在场保护」。

**P1-a 掉线告警 `[已验证]`**：主循环对比上一周期 DB `is_online`，翻转即告警
（掉线 `node_offline`=critical+弹窗；恢复 `node_recovered`=warning；首周期不误报）。
新增 `db.get_online_states()`。真机演示：强制 DB 置 0 后跑周期 → 正确产生 `node_recovered` 并弹窗、回写在线。
新增 `tests/test_node_alerts.py` 7/7（含真跑 `run_full_cycle` 的翻转/恢复/无翻转/首周期四例）。

**P1-b 日志时间戳 `[已验证]`**：`_TimestampedStdout` 包装 stdout，每行 `[本地时间]` 前缀；
服务重启后日志已带时间戳。注意 `alerts_log.timestamp` 为 UTC，与日志本地时区差 8h。

**验证**：全量 169/169 通过；`project_check` 全绿；服务已重启并产出带时间戳周期日志。

### 2026-10-22 17:00 · P2 决策落定

- **P2-a 引擎位置 `[用户陈述+已验证]`**：用户选「留 MBP + 插电禁睡」。实测 AC 侧 `sleep` 已为 0
  （插电本就不 idle 睡眠，无需改）；但 `disablesleep` 未设，**合盖仍睡眠**，而阻止睡眠的当前只是
  caffeinate/omp 临时断言。彻底禁睡需用户执行 `sudo pmset -c disablesleep 1`（需密码，未代跑）；
  或依赖 clamshell（外接显示器+电源+键鼠，当前检测到外接显示器与无线键盘，但属物理条件非配置）。
  不迁 PVE 的理由：PVE 无 GUI，迁过去会失去唯一通知通道（osascript 弹窗），且需把 SSH 私钥落到 PVE。
- **P2-b 阈值 `[用户陈述]`**：维持经验值 bot/vm 93、host 98（dry_run=true 下选错风险低）。
## 2026-10-22 19:40 · 双机仓库同步 + 分支合并 + 复盘（mini 与 MBP）

**执行者**：基础设施 Agent（mini 本机）｜**授权**：用户当次明确指示「更新当前项目 + mbp 同项目也更新 + 有分支做合并处理 + 都弄到最新」
**范围**：仓库与分支治理；**未触碰任何节点配置、未执行任何部署/切换类脚本、未触碰权威 `~/Workspace`**

### 实际执行与回执 `[已验证]`

| 侧 | 动作 | 回执 |
|---|---|---|
| mini | 勘查起点 | `main` = `496a6fc` = origin/main；工作区干净（仅未跟踪 `.serena/`）；远端 4 个非 main 分支 |
| mini | 建独立 worktree | `~/Project/work-agent-wt/sync-egress-20261022`（与主工作目录物理隔离，原因见下方并发事故） |
| mini | 合入 egress 分支 | `623d9e0` 是 origin/main 的后代 → 干净快进，+1492 行；提交 `2fb8d74`（补 `.gitignore` 忽略 `.serena/`） |
| mini | 本地检查 | `project_check` → `PROJECT_CHECK_PASSED: 61 candidate tasks, DAG, sources, documents, shell syntax`；5 套件 OK；新增文件凭据扫描无命中 |
| mini | PR + CI + 合入 | [PR #21](https://github.com/starlink-awaken/work-agent/pull/21)，CI `project-check pass 14s` → squash 合入 `ffe25cf`（19:19 CST） |
| mini | 分支清理 | 删除 `feat/v34-merge-20261022`(`4f98f6e`)、`feat/sync-local-main-20261022`(`5691125`)、`fix/egress-second-layer-uos-20261022`(`623d9e0`)、`chore/sync-egress-20261022`(`2fb8d74`)；**保留** `prep/omo-studio-20261019`(`a991efa`) |
| MBP | 勘查起点 | `fix/memory-secret-scan-surfaces` @ `d3c289f`；`main` 落后 8；**9 改 + 4 新文件未提交**（+932 行）；另有 egress worktree |
| MBP | 提交并推送（用户授权） | `ffb77b2 feat(ops-engine): 温度监控接入引擎并加物理过温安全闸与节点掉线告警`；提交前 `test_thermal_guard` OK、`test_node_alerts` OK、4 既有套件 OK、`project_check` 全绿、凭据扫描无命中 |
| MBP | 基线并入最新 main | `git merge origin/main` → 3 处冲突（`.omo/STATE.md`、`tasks/PROGRESS.md`、`.github/workflows/project-check.yml`）→ `9b3addd`；**两次 push CI 全绿**（14s / 19s） |
| MBP | 清理 + 同步 | 删除已合入 main 的 egress worktree 与本地分支；`main` 快进到 `ffe25cf` = origin/main；`project_check` 全绿；工作区干净 |

### 分支处置依据（合入前逐个核实，非按名字判断）

| 分支 | 处置 | 依据 |
|---|---|---|
| `fix/egress-second-layer-uos-20261022` | **合入 main**（PR #21） | `git merge-base --is-ancestor` → origin/main 的后代；净增 +1492 行真实内容 |
| `feat/v34-merge-20261022` | 删除（已覆盖） | 内容已由 main 的 #14 squash 合入；净差异为纯删除 |
| `feat/sync-local-main-20261022` | 删除（已覆盖） | `git cherry` → `-`（patch-id 已在 main）；净差异仅一处换行符 |
| `prep/omo-studio-20261019` | **保留** | 2026-10-21 治理记录：main 上游历史 SHA 可达性 + CI 覆盖 `prep/**` |

> 删除的是远端分支引用，不是历史；已合入内容都在 main，`623d9e0` 等 SHA 仍可经 PR #21 的 `refs/pull/21/head` 取回。

### 并发会话事故（本日最重要发现）`[已验证]`

19:11–19:14 **另一条会话**在同一工作目录 `/Users/xiamingxing/Project/work-agent` 改
`lib/scene_card_document.py` / `tests/test_scene_card_document.py`；我的一次 `git checkout -b`
把它的分支顶掉，导致其 19:14:51 的提交 `fe623f6` 落到**我的**分支上。

- **发现方式**：合并报 `not something we can merge` 并列出两个 M 文件，而几分钟前 `git status` 干净 → 查 `git reflog` 见我没建过的 `fix/scene-card-stream-parse` 与一条 19:14:51 commit。
- **处置**（一条命令内完成，压缩竞态窗口）：`git branch -f fix/scene-card-stream-parse fe623f6` 归位提交 → `git checkout fix/scene-card-stream-parse` 归还 HEAD → 复位我方分支 → **我方后续全程改用独立 worktree**。
- **结果**：其提交 `fe623f6` 完好，后独立成 [PR #20](https://github.com/starlink-awaken/work-agent/pull/20) 合入 main（`198815d`）；与本轮 PR #21 无重叠。**零工作丢失**。
- **教训（转成硬约束）**：checkout 是全局副作用；实施一律独立 worktree；分支名带日期+用途且创建前查重；观察到非自己产生的改动立即停手排查。

### 其他发现

- **测试套件对 Python 版本敏感（未修）**：`tests/test_studio_native_benchmark.py` 在系统 python3（3.9.6）下 3 failures + 3 errors，CI 的 Python 3.13 全绿。**在 mini 的 main（无合并参与）同条件复现报错完全相同** → 版本差异，**非本轮合并引入的回归**。建议加 `skipIf(<3.11)` 或在 `AGENTS.md` 写明最低版本。
- **`reports/PROJECT-STATUS-20261021-1600.md` 含已作废口令**：该口令 2026-10-20 已全量轮换作废，且同值本就在历史提交 `561cac9` 中可检出；与既有「私仓 + 不改写历史」决策一致，保留原文，本轮未新增暴露面。

### 本轮未做（不声称完成）

未执行任何部署/切换类脚本；未改 PVE 防火墙 / MBP NAT / LaunchAgent / 引擎运行参数；未触碰权威 `~/Workspace`、未启动 Broker claim；未发通知；未改写 git 历史；**MBP 那条分支只提交推送、未合入 main**。

复盘与下一步计划全文：[`docs/2026-10-22-SYNC-RETROSPECTIVE.md`](../docs/2026-10-22-SYNC-RETROSPECTIVE.md)（P0 六项需用户动作 / P1 七项本仓可自主推进 / P2 观察项）。

## 2026-10-22 20:20 · P1 批次：解释器版本守卫 + compliance 契约修复 + 分支收口

**执行者**：基础设施 Agent（mini 本机）｜**授权**：用户当次指示「随身 WiFi 明天处理，其他的你来、推送吧」
**范围**：仓库测试契约与解释器要求；**未触碰任何节点配置、未执行部署/切换脚本、未触碰权威 `~/Workspace`**

### 一、MBP 分支收口（PR #23 → `5527a42`）

- `fix/memory-secret-scan-surfaces`（`d3c289f` 密钥扫描器四个静默零修复 + `ffb77b2` Ops Engine v0.3）经 [PR #23](https://github.com/starlink-awaken/work-agent/pull/23) squash 合入 main，CI 全绿。
- 合并冲突 2 处（`.omo/STATE.md` 顶部追加 / `tasks/PROGRESS.md` 尾部追加），按时间轴拼接，无覆盖丢失。
- 分支已删（留证 `1ef1d73`）；远端分支回到 `main` + `prep/omo-studio-20261019`。
- MBP 本地 `main` 已快进到 `5527a42` = origin/main，`project_check` 全绿，工作区干净。

### 二、三处「测试结论不可信」的根因与处置 `[已验证]`

| # | 现象 | 根因 | 处置 |
|---|---|---|---|
| 1 | `test_studio_native_benchmark` 在 python3.9 下 3 failures + 3 errors | **不在测试**：`benchmark-native-route.py:275` 用 `asyncio.timeout()`（3.11+），3.9.6 上抛 `AttributeError`，被 `:299` 的兜底 `except Exception` 吞成 `STREAM_FAILED` | 模块加**早失败**版本闸；测试加 `skipUnless` → 3.9 干净跳过 15 项、3.13 照跑 10 项 |
| 2 | `ops/studio/` 4 文件 7 处 `dt.UTC`（3.11+） | 同类 | 归一化为 `dt.timezone.utc`（与已合入的 `configure-omlx.py` 同款；`datetime.UTC` 即 `timezone.utc`） |
| 3 | `tests/compliance` 6 个「404 != 400」 | 硬编码 `cwd=/Users/xiamingxing/Project/work-agent` + 端口 **18080**（mini 上是到 Studio oMLX 的 SSH 隧道）+ 启动错误丢进 `DEVNULL` → lb-worker bind 失败，测试对 **oMLX** 发请求 | 仓库根从 `__file__` 推导、端口取空闲回环端口、测试实例只绑 `127.0.0.1`、启动失败或身份不符**显式跳过**；修后 mini 上**真正跑起来 6/6 通过** |
| 4 | `test_memory_secret_scan` 在 mini 假红 | 面清单是**跨机共享的并集**，mini 与 MBP 装的 agent 不同 | 判据改为「该 agent 在本机**确有会话落盘**却缺清单根」才算清单过期 |

**契约「牙齿」校验**（三种合成场景）：家族确有会话目录而清单根缺失 → **仍报错**；家族本机未安装 → 不报错；家族装了但不落盘会话 → 不报错。

### 三、生产路径核实（结论：未受影响）

- Studio `~/.local/share/work-agent/venv` 实测 **Python 3.12.15**；`studio-health` / `studio-snapshot` 两个 plist 的 `ProgramArguments` 都指向该 venv → `dt.UTC` 在真机可用。
- Studio 非交互 shell 的 `python3` = `~/.local/bin/python3`（3.12.15）；只有**交互登录 shell** 才落到 `/usr/bin/python3`（3.9.6）。
- `lb-worker` 生产监听仍为 `0.0.0.0`（面向实验网，由 PVE 防火墙与协议层把关）；本次只给**测试实例**加了 `LB_WORKER_HOST=127.0.0.1` 回环开关，生产默认不变。

### 四、mini 上全量回归（两个解释器各跑一遍）

| 套件 | 3.9.6 | 3.13.16 |
|---|---|---|
| test_memory_secret_scan | OK | OK (skipped=1，缺 PyYAML) |
| test_thermal_guard / test_node_alerts | OK | OK |
| test_ops_engine | OK (skipped=1) | OK (skipped=1) |
| test_studio_maintenance / test_unit_egress_guard / test_reports_registry | OK | OK |
| test_studio_native_benchmark | OK (skipped=15) | OK (skipped=6) |
| compliance | **OK 6/6** | OK 6/6 |

`project_check` 全绿；benchmark 脚本在 3.9 下立即给出可执行的版本报错。

### 五、待办核实结果

- **P1-6 已自然满足**：`~/.localbrain-bot-expected-offline` 今天已被清成只剩注释行（`# bot 均在线，无有意关机项（2026-10-22 散热维护已结束）`），过期的 bot-03 行不在了，无需再动。
- **P1-2 密钥暴露面处置**：不删备份、不动厂商侧；本批次只做**只读扫描**与**轮换清单**（见下条）。
- **随身 WiFi（P0-1/2/3）**：按用户指示**推迟到明天**，本批次未触碰。

### 六、密钥暴露面只读扫描（mini，快面）`[已验证]`

**扫描读数**（`python3 scripts/memory_secret_scan.py --quick --json`，只读）：
扫过 **29,572 文件 / 10.47 GB**；Tier1 **71** 处 + Tier2 **1157** 处（**不含真源面**）。
真源面（`magpie-config`，现行配置本就该持有现行密钥）单列：Tier1 128 / Tier2 250 处。

**轮换清单**（新脚本 `scripts/secret_rotation_checklist.py`，只给指纹与元数据，不给明文）：

| provider | 轮换入口 | Tier1 处 |
|---|---|---|
| **Zhipu GLM**（两把钥匙） | https://open.bigmodel.cn/usercenter/proj-mgmt/apikeys | **64** |
| **GitHub CLI OAuth token(gh)** | https://github.com/settings/applications | **7** |

- 登记表 33 条中命中 **3 条 / 2 个 provider**；另有 **485 个未登记指纹**（Tier2 形态命中，需人工分诊，可能含会话令牌或测试夹具）。
- 清单存本地 `~/local-ops/config/secrets/rotation-checklist-2026-10-22.md`（**不入 Git**，已给 local-ops 仓加 ignore）。
- **首轮清单曾把真源面也算成暴露面**（误报 Tavily / Brave / Firecrawl / OpenRouter 等 10 个 provider），
  根因是忽略了扫描器的 `if not is_source:` 语义 —— 真源面持有的是**现行密钥本身**，不是副本。
  已修正脚本（真源面单列不计），并补 2 项合同测试锁住该行为。
- **未删任何备份、未脱敏、未轮换**：轮换须在各自厂商后台操作，清单已给出入口。
- **全量扫描（含 `agent-sessions` 3GB、`local-state`、funes、orca-vault）仍在跑**，本节数字仅覆盖快面。

### 本批次未做（不声称完成）

未执行任何部署/切换类脚本；未改 PVE 防火墙 / MBP NAT / LaunchAgent / 引擎运行参数；未触碰权威 `~/Workspace`、未启动 Broker claim；未发通知；未删任何备份、未轮换任何密钥（轮换须在各自厂商后台操作）；未改写 git 历史。

## 2026-10-22 21:15 · 全景迭代与优化方案 v2：四份只读勘查 + 十症状诊断

### 一、本批次的性质

**只读勘查 + 一份方案文档。没有机器变更、没有部署、没有切换、没有删除。**
落位：[`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md`](../docs/2026-10-22-GLOBAL-ITERATION-PLAN.md)（v1 32,586 B → v2 62,103 B）。

**未写入任何台账 done、未派生 bet、未新增 ADR、未新增台账** —— 遵守蓝图 §10 防复发条款。
方案只给 **5 个候选 bet（B1–B5）**，且**尚未开**，需用户当次授权后由 omostation 流程开。

### 二、四份只读勘查（跨 4 个仓 + 本机 + 远端 fleet）

| 勘查 | 范围 | 关键结论 |
|---|---|---|
| omo 大脑仓 | `~/Workspace` | HEAD 仍 `4602ddb9`、43 dirty；omo 是 submodule（`4810186` 是 omo HEAD，不是 Workspace HEAD）；accepted Parser Spec 确在 origin/main（本地落后 114 提交）→ 旧阻塞记录「结论对、归因错」；omo 22 处未提交 = Phase 12 WIP；记忆 8 面跨 2 仓；模型三路无 SSOT |
| 四仓边界 | work-agent / local-ops / home-agent | work-agent `AGENTS.md` 的 4 个 `com.localbrain.*`、`/tmp/localbrain-*.log`、`um870` 别名、`~/Results/localbrain/` **全是幽灵**；local-ops 12 plist 中 11 个未装、实际调度是 cron 5 条（由 omostation `scheduler-compile.py` 生成）；home-agent **非 git 仓** |
| 记忆与知识层 | `~/Documents` + 12 个记忆系统 | 60 G / 305,534 文件；`@学习进化` 223,152→**438**（0.20%）、`@个人` 31,514→**15**（0.05%）；**221,311 个 .docx 全在 `_storage` 从未被提炼**；KOS 索引 `entities=37 / relations=0 / docs=0`；**四个记忆 MCP 并列**（kos/gbrain/cockpit/funes），funes 与 Workspace 零集成；`EVAL_CASES` 仅 15 条 |
| 算力与硬件 | 4 Mac + 5 bot + 2 VM + PVE + 9 云 | 真正承载推理的只有 3 台 Mac + 1 台 Y7000P；bot 池 20 核/80 GiB **load 0.00**；**mini 空闲内存 135 MiB / swap 4.6 G / swapouts 795,869**；**aetherforge 双实例共用同一 `AETHERFORGE_API_KEY` 且 `OMLX_MODE` 不同**；magpie 三实例且 mini→Studio 嵌套；Studio oMLX 43 模型目录 **RSS 94 MB** |

### 三、本批次最有价值的三个结论

1. **降本**：bot 池**不用建** —— `lb-task/0.1` 扩展（含 `data_class` 硬拒）**已部署在 5 台 bot 上**（监听 `:8080`），VM101/102 也跑标准实现（`/health` 200）；`/opt/lb-worker/` 只有 `app.py`、**零工单** ⇒ **缺的只是派工端**。统一召回**不用建网关** —— `MOS` 的 `routing.py` 已有 8 intent + RRF(k=60) + 2500 ms 预算，缺的是接线与 `data_class`。两条把 W1 的执行面与记忆面从「建设」降级为「接线」。
2. **跨机失真（S8）**：两个**独立**勘查各自测出同一件事 —— `docs/MEMORY-INVENTORY.md` 的 14 套记忆层 / 38.1 GB / 9.6 GB **不在本机**，实测在 MBP（本机只有 7 套、`~/.local/state` 仅 272 K）。台账**未标注采样主机**。
3. **边界只在协议层（S9）**：`TASK-PROTOCOL.md` §4 拒收 `unit-restricted`/`home-private`，但 `memory-rbac.yaml` 对 `data_class` **零命中**（只有 role×action）；`KOS_L4_ROOT` 默认即 `~/Documents`、cockpit `L4_DOCUMENTS_ROOT=/Users/xiamingxing/Documents` ⇒ **`@工作文档/卫健委` 16 GB 单位资料正落在个人检索层覆盖范围内**；且 funes → HF 私有数据集的出境闸 `funes-secret-check` 对 `data_class` **零命中**（只查密钥形态）。

### 四、关键断言的独立复核（防止二手结论入库）

方案里最硬的每条都**本机复算过**，不直接采信勘查 agent 的转述：
`~/Documents` 60 G / 305,534；`@学习进化` 223,152 vs 438；`@个人` 31,514 vs 15；`@工作文档/卫健委` 16 G；
`sqlite3 ~/.kos/kos-index.sqlite` → 37 / 0 / 0；`~/.claude.json:1226` → `L4_DOCUMENTS_ROOT=/Users/xiamingxing/Documents`；
`memory-rbac.yaml` grep `data_class` → 0 命中；`funes-secret-check` grep `data_class` → 0 命中；
`EVAL_CASES` **AST 精确计数 = 15**；`_default_workspace_config.py:26` → `KOS_L4_ROOT` 默认 `~/Documents`；
`memory_bridge.py:25,64-65` → 硬编码「北邮CS硕士…卫健委信息化主管」+ `2026-08-08` + `synchronized`；
`vm.swapusage` → 4,641.69M / 6,144M；`~/omlx/conf/models.json` → 33 条声明；8081–8194 实际仅 `:8090` 在听；`~/omlx/run/*.pid` → 18 个残留（`mistral-medium-128b.pid`=71719 已属 `codex app-server-daemon` ⇒ **按 pid 判活会误判成「在跑」**）。

### 五、方案要点（详见文档）

- **诊断从 7 个症状扩到 10 个**（S1–S10）：同源 —— *声明与执行之间的缝隙从未被当作验收对象*。
- **建议新增第 6 条不变量（待用户点头）**：知识摄入与索引必须带 `data_class`；单位域资料默认不进个人检索层与个人记忆体。**不推翻**既有第 ② 条，是把它从「管道层」延伸到「知识摄入层」。
- **三个波次**：W0 止血 8 项（W0-7 mini 内存止血与 omlx 僵尸 pid **需用户点头**，是唯一有即时崩风险的动作）；W1 闭环（主环＝知识策展/周回顾，**新增第②步蒸馏** —— 加工链现在是空的）；W2 放大。
- **验收线 5 条**（W1）：`persistent_roles.total ≥ 1`、`agent_cells.active ≥ 1`、`semantic_lifecycle != EMPTY`、`latest_run_id != null`、**bot 池出现首条真实工单与回执**。
- **负向指标**：新文档数 / 新 ADR 数 / 新台账数 / 新 bet 数 = **0**；v2 追加「新增治理表格数 = 0」。

### 六、本批次未做（不声称完成）

未开任何 bet、未写任何台账 done、未新增 ADR；未执行部署/切换/删除类脚本；
未卸载任何模型、未清任何 pid、未改任何网关进程或 key（**W0-7 待用户点头**）；
未动 `~/Workspace` 的 43 条 dirty 与 omo 的 22 处 Phase 12 WIP；未动 PVE 防火墙 / MBP NAT / WISP；
未处置 14 TB 盘的 `Getea` NTFS（会毁数据）；未充值、未改外部账户路由；未重跑 `local-ops/install.sh`；
未删任何备份、未轮换任何密钥（轮换须在各自厂商后台执行）；未动 `~/dotfiles`。

## 2026-10-22 21:55 · W0-6 落地：记忆层只读探针 + 台账采样主机订正

### 一、性质

**只读探针 + 文档订正。零机器变更、零配置改动、零记忆面写入。**
执行对象是全局方案 v2 的 **W0-6**（零批准项）：① 记忆台账跨机标注 ② 知识摄入边界只读探针。

### 二、交付物

| 文件 | 内容 |
|---|---|
| `scripts/memory_layer_probe.py` | **只读**探针，两个模式：`--mode ingest`（谁在读 `~/Documents`、覆盖了哪些 `@域`、单位域/家庭域暴露体量）／`--mode inventory`（台账声明的每条路径在本机是否存在、实测体量）。**无 PyYAML 依赖**（域注册表用极简行解析器读） |
| `tests/test_memory_layer_probe.py` | 32 项合同测试，**已接 CI**（`.github/workflows/project-check.yml`） |
| `docs/MEMORY-INVENTORY.md` | 新增 **§9 采样主机订正**；抬头加采样主机警告；§0 的「本机 14 套」改为「采样机 14 套」 |
| `docs/START_HERE.md` §15 | 同一个跨机错误已传播到此处（原文写「本机 14 套真记忆层」），一并订正并给出探针入口 |
| `AGENTS.md` 常用命令 | 登记探针用法与 CI 闸 |
| `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` | 新增 **§5.0 执行进度**（W0-6 标已完成，其余标未开始/阻塞） |

### 三、两个关键读数（探针实测）

**① 台账跨机（`--mode inventory`）—— 用同一探针在两台机器上跑出决定性对照**

| 指标 | Mac-mini | MacBook Pro |
|---|---:|---:|
| 台账声明路径（去重后 66 条可解析） | 存在 38 ｜ 缺失 28 | **存在 62 ｜ 缺失 4** |
| **按条数命中率** | **58%** | **94%** |
| 声明体量合计（35 条有可解析体量） | 41.1 GiB | 41.1 GiB |
| 本机实测合计 | **5.3 GiB** | 69.4 GiB |
| 体积比 | **12.8%** | 168.6% |

**采样机是 MBP —— 这已是验证结论，不是推断。** 缺失的全是大户：
`funes` 8.8 GB、`kilo.db` 20 GB、`mimocode` 1.2 GB、`orca/ai-vault` 1.46 GB、
`copilot/session-state` 5.1 GB、`zvec-grep` 8.1 GB。
**根因是台账通篇写「本机」却从未标注采样主机** —— 该错误此前已传播到 `docs/START_HERE.md`，一并订正。

> ⚠️ 体积比在 MBP 上 >100% **不代表台账不准**：声明侧只统计「有可解析声明体量」的路径，实测侧是全量，
> 且数据持续增长。**判断采样机应看命中率（58% vs 94%），体积比只在「实测远小于声明」时有效**
> （mini 侧 12.8% ⇒ 真实差距更大）。这条不对称已写进探针输出，避免下一个人误读。

**② 摄入边界（`--mode ingest`）**
`KOS_L4_ROOT`（KOS 包默认值）与 cockpit `L4_DOCUMENTS_ROOT` **双双指向 `~/Documents`**，
12 个域全部落入覆盖范围。其中：
- **单位域 `work-docs` 19.1 GiB / 19,679 文件**（嵌套的 4 个子域已去重，不重复计）
- **家庭域 `family` 8.3 GiB / 3,536 文件**
- `KOS_HOME`（索引 home）`~/Workspace/data/kos` **不存在** —— 索引侧是空的

### 四、过程中抓到的自身缺陷（全部已修，记在此处以免重犯）

1. **体量配对错位**：一个单元格有多个路径且多个体量时（`8.1 GB · 222 MB`），初版按「第一个像体量的单元」取值，
   把 `~/.tokensave/` 写成 8.1 GB（实为 222 MB）。改为按出现顺序一一对应，对不上就判**歧义**而不是猜。
2. **嵌套域重复计数**：初版把 `work-docs`（19.1 GiB，父域）与其 4 个子域直接相加，
   单位域暴露被算成 **38.1 GiB** —— 虚高一倍。加 `dedupe_nested` 按路径分量去重。
3. **统计口径虚高**：`~/.qwen/*` 展开 20 个条目后，按展开条目算命中率会虚高。改为**按台账声明的路径**统计。
4. **`--no-sizes` 给出错误判定**：未统计体量时体积比算成 0%，会输出「差一个数量级」的假结论。改为不给体量判定。
5. **区间语义**：`20–28 KB` 是区间不是两个值。初版当成两个体量导致歧义。改为区间取上界。
6. **自指污染（本轮最隐蔽的一个）**：台账 §9 订正段自己提到 `~/Documents` / `~/Workspace` 两个**整树根**，
   探针把它们当成「台账声明路径」收进来 → mini 实测量从 5.3 GiB 虚涨到 74.5 GiB，判定被冲掉。
   解法：台账在订正段前放一行 `<!-- memory-layer-probe: ignore-below -->`，探针读到即停止收集。
   **同一根因又犯了两次** —— 抬头里写的「`~/Workspace` 与 `~/Documents` 是两台机器共有的路径」也把两个整树根带进来了，
   已改为不加反引号。**教训：探针读的是文档，文档里任何反引号路径都会被当真。**
7. **省略 `~/` 前缀的简写**：台账里 `.codex/memories/...`、`.trae/memory/...` 是家目录简写（§5 早前已订正过同一处混淆），
   初版把它们链接到上一个路径，产出 `~/.claude/LIFEOS/USER/.trae/memory/...` 这种**不存在的路径**。改为展开成 `~/` + 原串。
8. **同实体重复声明**：`~/.claude-mem` 与 `~/.claude-mem/` 解析到同一绝对路径却被算两遍（体量重复计入）。
   改为按解析后的绝对路径去重。

### 五、台账自身仍不吻合的 4 条（如实登记，未裁决）

`~/.zvec-grep/`（声明 8.1 GB，实测 244 MiB / 67 MiB）、`~/.codebase-memory/`（声明 1.1 GB，**两机皆无**）、
`~/.local/share/zhixing-controller/artifacts`（声明 11 GB，两机分别 948 KiB / 1.0 GiB）、
`~/.tokensave/`（声明 222 MB，实测 56 KiB / 5.4 MiB）。

三种可能：口径不同 / 数据此后被清理 / 抄录错误。**这是台账自身的可靠性缺口，与「采样主机未标注」是两个独立问题**，
已登记在台账 §9.5，**本批次不裁决**。

### 六、我自己写错并改正的一处数字

初稿在台账 §9 写了「agent-sessions 17/19 根存在、≈5.0 GB」（来自勘查 agent 的转述）。
**复核时用扫描器面清单直算：16/19 根存在、合计 9.2 GB** —— 以实测为准，已改正。
教训与本轮一致：**转述的数字不进正式台账，除非本机复算过。**

### 七、本批次未做（不声称完成）

未开 bet、未写台账 done、未新增 ADR；**未动 `~/Documents` 的任何内容**（探针只读，未改 `KOS_L4_ROOT`、
未改 `L4_DOCUMENTS_ROOT`、未清任何索引 —— 摄入边界的**修复**属 W1/W2，需第 6 条不变量先获用户点头）；
未改 `~/Workspace` 的 43 条 dirty；未动 PVE 防火墙 / MBP NAT / WISP；未处置 14 TB 盘的 `Getea` NTFS；
未卸载模型、未清 pid、未改网关进程或 key（W0-7 待授权）；未充值、未重跑 `install.sh`；未删备份、未轮换密钥。

## 2026-10-22 22:20 · W0-1 + W0-2 落地：AGENTS.md 运行契约登记 + 资产注册表对账

### 一、性质

**文档 + 只读脚本 + 一个注册表。零机器变更、零运行时变更、零配置生效。**
执行对象是全局方案 v2 的 **W0-1** 与 **W0-2**（两者都是零批准项）。

### 二、W0-1：AGENTS.md 的幽灵运行契约 —— 定位与修法

**取证（mini + MBP 逐条实测）**：AGENTS.md 描述的是 **MBP 原址**环境；这些契约在 MBP 上**全部真实存在**，
在 mini 上**一个都不存在**。不是「文档写错了」，是「文档没说是哪台机器」。

| 契约 | mini | MBP |
|---|---|---|
| `com.localbrain.*` LaunchAgent（5 个） | ❌ 0 个 | ✅ 5 个（另有 `ops-engine`，共 87 个 LaunchAgent） |
| `um870` SSH 别名 + `~/.ssh/id_ed25519_um870` | ❌ 别名根本不在 `~/.ssh/config`（`ssh -G` 是回落默认值） | ✅ `um870 → 192.168.77.10` |
| `~/.localbrain-bot-expected-offline` / `~/.localbrain-last-restore` | ❌ | ✅ |
| `~/Results/localbrain/` | ❌ | ✅ |
| `/tmp/localbrain-*.log` | ❌ | ✅ 5 个 |
| `.secrets/` | 3 个文件（**无** `bot-passwords.txt`） | 4 个文件 |

**修法不是「加个快照」** —— 快照必然腐坏，正是本仓的病。改为：
1. `AGENTS.md` 顶部加「**本文描述的是哪台机器**」双机对照表；
2. 新增 `## 运行契约登记` 表（**18 条**）：路径 → 主机归属 → **mini 上是否存在**；
3. 正文所有路径 token **必须**在表内登记；
4. 运行态**指向命令**：`scripts/mini_inventory.sh` 扩展为输出 LaunchAgent 清单 / crontab 清单（按归属分组）/
   契约标记存在性 / SSH 别名可达性 —— 快照留文档，事实留命令；
5. `.secrets/bot-passwords.txt` 的格式声明订正为：**空格分隔**（不是 `=`），
   且实测 6 行 = **5 行 `bot-XX <密码>`（2 字段）＋ 1 行 7 字段表头行（无 `#` 注释前缀，读时别当注释跳过）**。

**新增 `tests/test_agents_md_contracts.py`（10 项合同测试，已接 CI）**，五条规则：
登记完整性（到处生效）｜声明存在=必须存在（mini）｜声明不存在=必须不存在（mini）｜
MBP 归属的行不得声称 mini 上存在｜契约表无重复路径。
**变异测试 5/5 全部被抓**：谎报幽灵契约存在、正文塞未登记路径、删契约表标记、删主机适用性说明、
谎报真实存在的路径为不存在。

### 三、W0-2：资产注册表对账 —— **方案本身写错了三处**

执行时先读 `scripts/fleet_observe.py` 的 `registry_errors()`，发现 v2 方案里 W0-2 的原始写法**三处会直接违反既有约束**：

| # | v2 原始写法 | 为什么不行 | 订正后 |
|---|---|---|---|
| 1 | 「补 **5 台 bot**（当前完全不在表内）」 | bot 池**已登记**在 `scripts/ops_engine/config/ops_config.json` 的 `bots_fleet`（单位域只读采集清单，已获单位域授权）；`registry_errors` 把资产 ID **硬编码为 23 个**，加 bot 会让校验直接报错；塞进家庭域注册表还违反 `DOC-LAYERS.md` §4.4「两域两张表不得合并」 | 不加 bot；改为让 `intel-mini-01..05` 说清「与 bot 池是否同一批未确认」并指向 `ops_config.json` |
| 2 | 「把 `control`/`billing`/`backup` 从全 `UNKNOWN` 归口」 | `registry_errors` **强制**这三项必须为 `UNKNOWN`，直到单独核验 | 不动 |
| 3 | 「补 NAS 实测值」 | 注册表**禁止出现 IPv4**（对整份 JSON 做正则扫描） | 填不含 IP 的规格 |

> **教训**：方案文档本身也会说谎。写下「该怎么做」后必须去读那段代码的**校验规则**，
> 否则写出的指令一执行就违反仓库既有裁决。**这与「声明与执行的缝隙」是同一形状，只是发生在文档层。**
> 已把订正写进方案 §5.1 留痕。

**实际改动**（`python3 scripts/fleet_observe.py` → `REGISTRY_OK: 23 assets`）：
- `y7000p`：补实测规格（`vram_mib: 8188`、`gpu_memory_used_mib: 1482`、`lm_studio_port`、ollama 未运行）＋
  `observed_at` ＋ `reachability=SSH_VERIFIED`；**`allowed_actions` 仍为空**（未授权常态化采集，只记录一次性观测）
- `nas`：补实测规格（小米 NAS `minasc74188`、服务 80/443/5000/445、**无 SSH**、容量不可读）＋
  `reachability=HTTP_VERIFIED` ＋ `authority_path` 从循环引用改为 `reports/HOME-INVENTORY-20261020.md`
- `intel-mini-01..05`：`role` 明确「逐机身份未确认、与单位实验网 bot 池是否同一批未确认」，
  `authority_path` 改指 `scripts/ops_engine/config/ops_config.json`（**断掉 assets.json → ROADMAP 的循环**）
- `docs/ROADMAP.md`：NAS 与 Bot 池两行改为**引用注册表**，不再重复登记规格

### 四、过程中抓到的三处自身错误

1. **`expand()` 无条件返回路径而不查存在性** —— 「不存在」断言永远失败。是新写的测试自己抓到的，已修为 glob/存在性判定。
2. **扫路径 token 时用字符串拼接切表格** —— 破坏了反引号配对，漏扫一半。改为**逐行**取行内代码（markdown 行内代码本就不跨行）。
3. **`~/.config/l4-kernel/` 被我标成「双机存在」** —— 实测**只在 MBP 上**。又一个跨机混淆（记忆层勘查把它当两机共有）。已改为 MBP / 否。
   顺带确认：`$HOME/...` 与 `~/...` 是同一路径，测试里做了归一化。

### 五、本批次未做（不声称完成）

未开 bet、未写台账 done、未新增 ADR；**未动 `~/Documents` 任何内容**；未改 `~/Workspace` 的 43 条 dirty；
未动 PVE 防火墙 / MBP NAT / WISP；未处置 14 TB 的 `Getea` NTFS；未卸载模型、未清 pid、未改网关进程或 key
（W0-7 待授权）；未改 `control`/`billing`/`backup`（校验器强制 UNKNOWN）；未充值、未重跑 `install.sh`；
未删备份、未轮换密钥；未动 local-ops 仓（W0-3/W0-4/W0-8 留待下一批）。

---

## 2026-10-23 · §5.40 机器锚点表：把「同一台机器有几种叫法」变成一处裁决

### 一、性质

**只读实测 + 一张跨线锚点表 + 两个既有探针的扩展**；
**未开 bet、未写台账 done、未新增 ADR、未新增退出码**。

### 二、实测（本机 + 经 MBP 中转，全部只读）

11 台机器的**物理身份**一次拿齐：
5 台 bot（`cat /etc/machine-id`）· 2 台 VM · PVE 宿主 · mini / MBP / Studio（macOS `ioreg IOPlatformUUID`）。

顺带查实**三处「声明 ≠ 实物」**：

| 对象 | 台账/登记说的 | 实测 |
|---|---|---|
| UM870 的 hostname | `UM870-PVE` | **`exec-host-01`**（`UM870-PVE` 是 DB schema 的 `name` 显示名列） |
| bot-04 / bot-05 | 「已购; 未盘点 / 待装」 | **早已装机上线**；bot-04 在跑 `/opt/lb-worker` 监听 `:8080`；bot-05 是 PBS 宿主 |
| bot-04 / bot-05 磁盘 | 256G | **207G** / **221G**（两台还不一样 ⇒ 不能按同型号推容量） |

### 三、落点

- **新建** `config/machine-anchors.json`：11 条锚点，`asset_id` ⇄ `fleet_name` ⇄ `hostname` ⇄ **物理身份** ⇄ 端点；
  另附 `not_anchored` 清单（12 台未锚定资产，**必须覆盖全表**）。
- `config/assets.json`：`intel-mini-01..05` 的 `domain` 由 `home` → **`work_lab`**（**把计划态当成了事实态**）＋ 补 machine-id。
- `scripts/ops_engine/config/ops_config.json`：8 个节点条目各补 `machine_id` / `asset_ref`；`hostname` 位订正。
- 活台账回写（`04-ASSET-INVENTORY.csv` / `MINI-INVENTORY.md` / `09-MACHINE-STATE.json`）＋ **`SHA256SUMS.txt` 重生成（26 项全 OK）**。
- 探针：**`bot_dispatch_probe`** 加锚点三方对账（判红 10 条矛盾 / 报告 4 类缺口）；
  **`compute_capability_probe`** 加锚点覆盖 ＋ **逐条**观测 TTL。
  ⚠ **未新建探针、未加退出码**；只**删**了两条**结构上不可达**的死分支（资产注册表禁止存 IPv4 ⇒ IP 口径不可达）。

### 四、过程中抓到的三处自身缺陷

1. **锚点对账拿「指向 bot 池的资产子集」当全表** ⇒ mini/mbp/studio/um870 被误判「资产不存在」。
   改成**全表**索引后才正确。
2. **CSV 的列错位被一处笔误掩盖** —— `control-01` / `studio-01` 两行**本来就少一个 `notes` 列**，
   却因为 `cpu_arch` 里一处**未加引号的逗号**，列数**恰好**是 10 ⇒ 校验一路绿灯。
   修掉引号缺陷的那一刻，真缺陷才露出来。
3. **锚点表读不到时会刷出 N 条「没锚点」** —— 那是**不可判**，不是「没有锚点」⇒ 改成报**一条**。

### 五、门禁（本机复算，非转述）

- `plan_coverage_probe --fail-on-plan-drift` → **exit 0**（七段全 CONSISTENT）
- `unittest discover` → **1286 项 OK（skipped=7）**（原 1249）
- `project_check.py` → `PROJECT_CHECK_PASSED: 61 candidate tasks`
- `bot_dispatch_probe --mode offline --fail-on-registry-drift` → **exit 0**（连线强度 `PER_MACHINE`，锚点 **11 条**、矛盾 0、缺口 0）
- `compute_capability_probe --fail-on-registry-drift` → **exit 0**（已锚定 11 台、未锚定多写法族 0）
- `fleet_observe.py` → `REGISTRY_OK: 23 assets`
- **变异 19/19 全被抓住**（B01–B15 · C01–C04）；⚠ 其中 **3 条等价变异已按纪律删除/换掉**（不充数）。

### 六、本批次未做（不声称完成）

未开 bet；未改 `~/Workspace`；未动 `~/Documents`；未改 PVE 防火墙 / MBP NAT / WISP；
未派任何工单、未改 `daily_jobs.sh`；**未开 `y7000p` / `nas` 的采集授权**（等 #23 剩下的一半拍板）；
未动 local-ops 仓与 home-agent 仓；未写 `cards.db`。


---

## 2026-10-23 · §5.41 端口归属与内存账：三层归属 ＋ W0-7 的裁决

### 一、性质

**只读实测 + 一份端口登记的实测对齐 + 一个既有探针的扩展**；
**未卸载任何模型、未改路由表、未动 `.omo/STATE.md`、未新增退出码**。

### 二、起因：W0-7 为什么从「不可判」变成了「已查实」

§5.35 判 W0-7「不可判」，是因为**只对了两台机器**。
本波把**第三台（Studio）**算进去之后，`.omo/STATE.md` 的运行事实**逐条对上了**：

| 记录里的数 | 实测在哪台 | 实测值 |
|---|---|---|
| `omlx-server` PID **96432** | **Studio** | 96432（06:21:12 起）✓ |
| swap **4.6 → 1.0 GB** | **Studio** | 918.75 MB ✓ |
| LM Studio **PID 1166** 仍在 | **Studio** | 1166（Oct 21 01:51 起）✓ |
| 空闲约 54 GB | **Studio**（64 GB 机型） | ✓ |

⇒ **记的是 Studio，只是写成了「mini」。**

### 三、三个发现

1. ⚠ **`lms` 是跨机命中的** —— mini 与 Studio 上的 `lms` 命中 **MBP 的 LM Studio**
   （经 `lmlink-co` `*:39855`；MBP 自己报 `DEVICE=Local`，另两台报 `MacBookPro M5` ＝ MBP 机型）。
   ⇒ **在 mini 上 `lms unload`，卸掉的是 MBP 的模型** —— 而 **MBP 正是 omo Broker 宿主**
   （`omo.resident.service_runner --daemon` PID 69648）⇒ **安全事实**，已登记进 `AGENTS.md`。
2. ⚠ **监听归属 ≠ 服务归属** —— 登记里的「studio 的 omlx-cli 18080」**在 studio 上不存在**；
   18080 实际在 **mini**，是 `ssh -L 18080:127.0.0.1:8000 studio` 的**转发端口**。
   ⇒ 登记把**转发端当成了服务端**。
3. ⚠ **端口登记只覆盖实物的一半** —— 登记 12 条 vs 三台实测 16 个监听实例；
   note 里早写着「MBP 与 studio 上同款服务并存」「MBP 上另有 ollama」—— **说了却没登记**。
   而 **omlx 在三台各有一份**（≈ 8.7 / 10 / 19 GB ≈ **38 GB 常驻**）⇒
   「端点层可连率 100%」的**隐藏代价**是三份内存。

### 四、落点

- `config/ports.json`：**12 → 21 条**（订正 3 处 ＋ 补登记 8 条实测在听的实例 ＋ 新增 `forward_to` 字段）。
  ⚠ omostation 的 `port-registry.yaml` 本波**未核** ⇒ 新条目一律标 `not_checked`，**不猜**。
- `scripts/model_gateway_probe.py`：`load_port_registry` **不再丢 `asset_id` / `bind`**
  （原来只留 `port/note/host`，而 `host` 字段根本不存在 ⇒ 探针**结构上答不了「归谁」**）
  ＋ 新增 `load_anchor_index`（用 §5.40 的锚点表）＋ `attribute_ports`（**端口归属读数**）。
- 方案：**§5.41 新段** ＋ §4.1 底片 ＋ §4.1 层级定义 ＋ §5.15 层级表 ＋ §7 度量行 ＋ §11 证据行 ＋ §9 第 2 项（W0-7 裁决）。

### 五、过程中抓到的两处自身错误

1. ⚠ **假红**：第一版把 **回环绑定 `127.0.0.1`** 当成「必须属于某台机器」⇒ 6 条端口全被判矛盾。
   **回环不指向任何一台机器** ⇒ 只能判「不可核」⇒ 已改成**缺口**（并加了一条测试钉住）。
2. ⚠ **测试旗标写错**：我先用了 `--fail-on-registry-drift`，而真名是 `--fail-on-config-drift`
   ⇒ argparse 用法错误返回 **2**，差点被当成「有漂移」。**退出码 2 有两个来源，必须先确认是哪个。**

### 六、门禁（本机复算，非转述）

- `plan_coverage_probe --fail-on-plan-drift` → **exit 0**（七段全 CONSISTENT）
- `model_gateway_probe --mode offline --fail-on-config-drift` → **exit 0**
- `unittest`（本探针模块）→ **112 项 OK**（原 98）
- **变异 11/11 全被抓住**（P01–P11）；⚠ 其中 **1 条等价变异**（P10）已补测试改成有效变异。

### 七、本批次未做（不声称完成）

未卸载任何模型；未改路由表；未改任何机器的运行时；**未动 `.omo/STATE.md`**（另一条会话的运行记录）；
未动 `~/Workspace`；未动 `~/Documents`；未开 `y7000p`/`nas` 采集授权；
未核 omostation 的 `port-registry.yaml`（随 `~/Workspace` 落后 126 commit 未同步）。

## 2026-10-23 · §5.42 路由名字与端到端成功率：兜底链在最需要时兜不住

### 一、性质

**只读实测（MBP 侧）＋ 一个既有探针的两层扩展 ＋ 方案与登记同步**；
**未改路由表、未卸载模型、未改网关、未写 `state.db`、未新增退出码**。

### 二、起因：W0-7 的「查谁在按需加载它」查出来了

§5.41 把「谁在按需加载 splash」留成待查。本波查清了：**是路由表的 `fallbacks.coding-next`**。

| 判据 | 实测（MBP `~/.config/omlxc/config.toml`，只读） |
|---|---|
| `policies.resident_models` | `mythos-fast`、`embedding` —— ⚠ **不含 splash** ⇒ 它是**按需**加载 |
| `policies.fallbacks` | **6** 条，含 `coding-next → qwen3.6-35b-a3b-splash` |
| `policies.memory_free_percent_floor` | **15.0** |
| 内存哨兵日志 | splash 标 `[RISK-MODEL]`，但每次都判 **`[OK]` 放行**（MBP 可用 43–65 GB） |

⇒ **在 MBP 上装 splash 其实合规**（128 GB 机型）。
⇒ 但**顺着这条线查出了更该先修的东西** —— 真正卡住模型链的不是内存。

### 三、四个发现

1. ⚠ **路由链近 24h 端到端成功率只有 15.0%** —— omlxc 请求账（`state.db`，只读 `mode=ro`）
   **653 次请求 / 98 次成功**；最后一次成功 **2026-10-22T08:22:51Z**；
   拒因 **`no_candidate` × 555**（= 候选阶段就被拒）。
2. ⚠ **客户端要的档位 `reasoning` 不在路由表** —— 网关日志请求 `model=reasoning`，
   而路由表的 28 个 `models` 里**没有**这个名字 ⇒ **每次都 `no_candidate`**。
   按天趋势：10-17~10-21 成功率 **94–99%**；**10-22 = 16%**（626 请求）；10-23 = **0%**（24 请求）
   ⇒ **断点在 2026-10-22**，与「请求数翻倍」同一天 ⇒ 有新客户端接入并要了一个不存在的档位。
3. ⚠ **兜底链自己也是断的** —— `fallbacks.embed-bge-m3 → bge-m3-mlx`、
   `fallbacks.mythos-fast → qwythos-9b-claude-mythos-5-1m-mlx-oq8-mtp`、
   `presets.chat → qwen-3.8-27b` ⇒ **三个名字都不在 28 个 `models` 里**
   ⇒ 「主模型挂了有兜底」这件事，**兜底自己不存在**。
4. ⇒ **W0-7 的优先级要往后放**：内存止血不是当下最卡的，**真正卡的是路由链 15% 成功率**。

### 四、落点

- `scripts/model_gateway_probe.py`：**扩展既有的**（不新建探针）：
  - `ROUTE_SCRIPT` 加 `policy_refs` 分桶（`fallbacks_keys`/`fallbacks_values`/`presets_values`/
    `presets_keys_not_models`/`resident_models`/`ollama_fallbacks_other_namespace`）；
  - 新增 `audit_route_names()`（**路由名字对账**：引用的模型名必须在 `models` 里）
    ＋ `read_request_metrics()`（ssh 只读 `state.db`）＋ `summarize_request_metrics()`（**纯函数**）；
  - 名字对账漂移**并入既有 `config_drift`** ⇒ 沿用退出码 **2**，**未加新退出码**（§4.9）。
- `tests/test_model_gateway_probe.py`：**112 → 126 项**。
- `AGENTS.md`：登记两层新读数 ＋ 三条判据边界 ＋ 测试项数/变异数。
- 方案：**§5.42 新段** ＋ §4.1 底片 ＋ §4.1 层级定义（**名字层 ＋ 端到端层**）＋ §5.15 层级表
  ＋ §7 度量行 ＋ §11 证据行（6 行）＋ §9 第 2 项（W0-7 优先级订正）。

### 五、过程中抓到的四处自身缺陷

1. ⚠ **假红（满屏）**：第一版把 **`presets` 的键**（dev/coding/chat —— **档位名**）
   和 **`ollama_fallbacks`**（ollama 名字空间）也当模型名去查 ⇒ **30 条「缺陷」**；
   复算后**真实只有 3 条** ⇒ 推广规则**第五十八版**：「档位名」与「模型名」是两个名字空间。
2. ⚠ **日期过滤踩坑（差点写进台账的假读数）**：`observed_at` 是 **`T`** 分隔，
   用空格分隔的 `datetime('now','-1 day')` 直接字符串比 ⇒ **把全部历史都算进来**
   ⇒ 差点得出「24 小时零成功」。已改用 `substr(observed_at,1,10) >= date('now','-1 day')`
   ＋ 抽纯函数 `summarize_request_metrics()` 用测试钉住 ⇒ 推广规则**第五十九版**。
3. ⚠ **测试写成恒真**：改旧夹具时把 `extra` 删掉 ⇒ 测试变得恒真；
   本波又犯过一次（`test_absent_state_is_reported` 只断言 docstring 存在）
   ⇒ 已改为抽纯函数再测。⚠ **顺带补上一条**：`window_total` 在读不到时必须是 **`None`**
   而不是 **0**（0 会被当成「窗口内零请求」）—— 变异 R12 把它暴露出来。
4. ⚠ **滚动窗口的读数会变** —— 同一口径两次实测：**98/653 = 15.0%**（拒因 ×555）→
   **98/659 = 14.9%**（拒因 ×561）；**成功数 98 与最后成功时刻都没变，变的是分母**
   ⇒ 「近 24h 成功率」**不能当恒等式引用**，台账必须写**测量时刻**
   ⇒ 推广规则**第六十版**。

### 六、门禁（本机复算，非转述）

- `plan_coverage_probe --fail-on-plan-drift` → **exit 0**（七段全 CONSISTENT；
  **USER-ACTIONS 清单 42 条编号唯一**、**§9 引用 24 个编号全是真条目**）
- `model_gateway_probe --mode offline --peer mbp --fail-on-config-drift` → **exit 2**
  （路由名字漂移**并入既有** `config_drift`，**沿用退出码 2，未加新退出码**）
- `model_gateway_probe --mode offline`（**无 peer**）→ **exit 0**
  ＋ 路由名字对账与请求成功率**均判 `UNDECIDED`**（离线**不造假读数**）
- `unittest`（本探针模块）→ **126 项 OK**（原 112）
- **变异 12/12 全被抓住**（R01–R12）
- ⚠ 其中 **R04 / R12 首轮「锚点匹配 2 次 / 0 次」是 harness 缺陷**（不是源码缺陷）
  ⇒ 改用**逐字唯一**锚点后重跑 ⇒ R12 因此补上一条真断言。

### 七、本批次未做（不声称完成）

未改 `~/.config/omlxc/config.toml`（**运行时变更，需当次授权**）；未卸载任何模型；未改网关；
未写 `state.db`；**未动 `.omo/STATE.md`**（另一条会话的运行记录）；未动 `~/Workspace`；未动 `~/Documents`；
未开 `y7000p`/`nas` 采集授权；未核 omostation 的 `port-registry.yaml`。

## 2026-10-23 · §5.43 可路由模型数：**「加载着」≠「可路由」，探活会一票否决整个后端**

### 一、性质

**只读诊断（MBP）＋ 一个既有探针的第三层扩展 ＋ 对 §5.42 的自我纠错**；
**未改路由表、未重启任何进程、未加载任何模型、未卸载任何模型、未改网关、未写 `state.db`**。

### 二、起因：本来是去查「谁在要 `reasoning`」

§5.42 报「近 24h 端到端成功率 15.0%」并归因为「客户端要的档位 `reasoning` 不在路由表」。
本波去查**请求方** ⇒ 结果查出来的**不是它**，而是**整条根因链**。

### 三、自我纠错（三条，两条是错的）

| §5.42 的说法 | 实测 | 判定 |
|---|---|---|
| 「客户端要的 `reasoning` 不在路由表 ⇒ 每次 `no_candidate`」 | `routes/plan model_id=reasoning` → **E404 model not configured** ⇒ `reasoning` **不是 omlxcd 的模型名**，是**网关自己的档位名**（门面 opus/reasoning/general），网关**本地映射**成 `mythos-fast`；**网关日志里 `no_candidate` 出现 0 次** | ❌ **归因错了** |
| 「真正卡的是路由链 15% 成功率」 | omlxcd 层 **15%**、**网关层 100%**（POST 全部 200）⇒ **口径错了** | ❌ |
| 「W0-7（内存止血）是假优先级」 | MBP `swap 13.25G/14G`、`PhysMem 137G used / 仅 2516M unused` | ❌ **优先级要翻回来** |

### 四、根因链（每一环只读实测）

1. **oMLX App 的推理整台挂死** —— 对 `127.0.0.1:8000` 发 `max_tokens=1`：
   `mythos-fast` **首字节 2.86s 后卡住、90s 超时、返回体为空**；
   `coding-next` / `qwen-3.6-35b` / `gemma-4-e2b-it-mlx-8bit` / `embedding` **全部 25s 挂死**；
   **同机 LM Studio 0.049s 返回**。进程：`omlx.server` **0.0% CPU、RSS 366 MB、无子进程**。
2. **探活必然超时** —— `config.toml` 里 `probe_model_id="mythos-fast"`、`probe_timeout_seconds=10.0`。
3. **omlxcd 一票否决整个后端** —— `backend probe timed out/failed: mbp-m5-max-128g-omlx-app`
   ⇒ 该后端 **8 个落点全灭** ⇒ **27/28 选不出候选** ⇒ `no_candidate`（**6,364 次，至今仍在持续**）。
4. **全部落云端** —— 网关反复 `mythos-fast failed [cloud_upstream]: oMLX App/legacy 本地后端不可用,
   无 LM Link 兜底, 无 Ollama 兜底`（**418** 次）⇒ **POST 仍全部 200** ⇒ **用户看不出，账单在涨**。
5. **断点不是配置改出来的** —— `config_revision` 恒为 `scheduler-v1`；`config.toml` mtime **2026-10-10**；
   成功时间线：**10-22 08:00Z 前** 11–12 次/小时零失败 → **08:00Z 起** 33–36 次/小时零成功。

### 五、可路由模型数（探针第 6 层）

| 读数 | 值 |
|---|---|
| 路由表声明模型数 | **28** |
| **真能选出候选**（`available ∧ ready`） | **8 = 28.6%** |
| **加载着却不可路由** | **1** —— `mythos-fast`（`loaded=True`、`authorized=True`、但 `available=False`） |
| **MBP 本机** | **22 落点 → 1 可路由（4.5%）** |
| **mini + y7000p** | **11 落点 → 8 可路由（72.7%）** |

⇒ **128 GB 的旗舰机是本地推理链上最闲的一台。**

### 六、过程中抓到的四处自身缺陷

1. ⚠ **归因是编造的** —— 我把「网关日志里的 `model=reasoning`」与「omlxcd 账里的 `no_candidate`」
   串成因果。**证伪手段只有一个：问当事人**（`routes/plan` 到底认不认这个名字）
   ⇒ 推广规则**第六十四版**。
2. ⚠ **反推被请求的名字是错的** —— 我曾用 `rejection_json` 的键按 `--` 切前缀来反推「请求名」，
   实际上那些键是**落点名**（`coder-precise--mac-mini-m4-24g-lm_studio`）⇒ **全错**。
   ⇒ **`route_audits` 不记「被请求的名字」⇒ 事后判不出「谁要了什么」**（工程缺口）。
3. ⚠ **返回路径形状不一致** —— `read_model_availability()` 的几个早退分支直接返回裸字典，
   没有 `routable` 等归一化键 ⇒ 合同测试抓到 ⇒ 已让**所有**返回路径都过
   `summarize_model_availability()`（**兜底链自己也要被核对**）。
4. ⚠ **断点的含义要再修一次** —— 网关 `cloud_upstream` 按天统计：**10-19 = 15 · 10-20 = 138 ·
   10-21 = 69 · 10-22 = 92 · 10-23（到 09:25）= 108（260+/天）**
   ⇒ **本地「部分失败」从 10-19/10-20 就开始了**，10-22 只是「**全部**失败」那一步；
   ⇒ 且 **10-20 的 138 次 > omlxcd 同期失败数（≈38）** ⇒ **网关还有一批本地后端不经过 omlxcd**
   ⇒ **omlxcd 的请求账不是网关本地尝试的全集**（§5.42 的「端到端」口径**不完整**，本波只记不改）。

### 七、落点

- `scripts/model_gateway_probe.py`：新增 `read_model_availability()`（**Unix socket + `GET`**）
  ＋ `summarize_model_availability()`（**纯函数**）＋ 汇总/渲染接线。
  ⚠ **不并入 `config_drift`**（运行时可用性 ≠ 配置漂移）⇒ **未加新退出码**（§4.9）。
- `tests/test_model_gateway_probe.py`：**126 → 135 项**。
- `AGENTS.md`：登记第 6 层 ＋ 四条判据边界 ＋ 测试项数/变异数。
- 方案：**§5.43 新段** ＋ **§5.42 的订正标注** ＋ §4.1 底片 ＋ 层级表（**可路由层**）
  ＋ §7 度量行 ＋ §11 证据行（11 行）＋ §9 第 2 项订正。
- `tasks/USER-ACTIONS.md`：**#37 重写**（第一版与第二版的建议都建立在错误诊断上）。

### 八、门禁（本机复算，非转述）

- `plan_coverage_probe --fail-on-plan-drift` → **exit 0**
- `model_gateway_probe --mode offline --peer mbp --fail-on-config-drift` → **exit 2**（既有退出码）
- `model_gateway_probe --mode offline`（**无 peer**）→ **exit 0** ＋ 可路由层判 **`UNDECIDED`**
- `unittest`（本探针模块）→ **135 项 OK**（原 126）
- **变异 10/10 全被抓住**（M01–M10）
- ⚠ **M07 首轮是等价变异**（夹具里 `available=True` 的落点同时 `ready=True` ⇒ 区分不开）
  ⇒ 已补一条能区分的用例（`available=True` 但 `ready=False`）⇒ 重跑后被抓住。

### 九、本批次未做（不声称完成）

未重启任何进程；未加载任何模型；未卸载任何模型；未改 `~/.config/omlxc/config.toml`；
未改网关；未写 `state.db`；**未动 `.omo/STATE.md`**、未动 `~/Workspace`、未动 `~/Documents`；
未开 `y7000p`/`nas` 采集授权；未核 omostation 的 `port-registry.yaml`。
⚠ **本波发了 5 次极小的本地推理请求**（`max_tokens=1`）用于定位挂死 ——
**这是诊断代价，不是业务流量**，记在此处不隐瞒。

## 2026-10-23 10:00–10:40 · 出口切换包预演：用 PVE 自己的解析器，抓出候选规则集的静默失败

### 背景

随身 WiFi 未到货（无新网卡；`192.168.77.1` 与 `.254` 均不可达），出口切换暂不能执行。
但切换包 `scripts/wisp-cutover.sh` 与文档 `docs/WISP-CUTOVER.md` §2.1 已经躺在仓里一天了 ——
**未经任何真实验证**。窗口期是「到货前」，正好用来把它验穿。

### 做法：零副作用真预演

不写 `/etc/pve/firewall`，只把候选文件送到 PVE 的 `/tmp`，用 **PVE 自己的解析器**
（`PVE::Firewall::generic_fw_config_parser`，与 API 校验 .fw 同一条代码路径）过一遍。

对照组同时放了三份：当前在用的 `101.fw`（已知可用）、方案 A、方案 B；
另加两份**故意写错的反例**做对照 —— 没有反例，「解析通过」这个信号就没有说服力。

### 抓到的真缺陷（本仓自己造的）

**`-destination` 是错的参数名 —— PVE 认的是 `-dest`。**

`/usr/share/perl5/PVE/Firewall.pm` 的 `parse_fw_rule` 只认
`-p/--proto`、`-dport`、`-sport`、`-source`、`-dest`；
遇到不认识的参数会 `last` 退出，整行落入
`die "unable to parse rule parameters: ..."`。
`pve-firewall(8)` 手册也写明 `--dest <string>` = "Restrict packet destination address"。

**为什么危险**：PVE 对无法解析的规则**只 warn 并丢弃，不拒绝整个文件** ⇒
一份写错的配置可以「看起来生效、实则 OUT 白名单一条都没进去」，
而 `policy_out: DROP` 还在 —— **表现与没加白名单完全一样**，日志里只有一行 warn，极难归因。

**预演读数**：

| 候选 | 解析结果 |
|---|---|
| 当前在用的 `101.fw` | ✅ 通过，`policy_out=DROP`，4 规则 |
| 方案 A（去掉 `policy_out: DROP`） | ✅ 通过，`policy_out=(未设→ACCEPT)`，4 规则 |
| 方案 B（`-dest`） | ✅ 通过，4 条 OUT 全部解析为 `dest=192.168.77.1` |
| 方案 B（原 `-destination`） | ❌ 告警，**OUT 规则被丢弃，只剩 1 条** |
| `-p tcp -dport 99999` | ⚠️ **解析器放行**（端口范围要到 iptables 阶段才失败） |

**影响面**：昨日写进 `docs/WISP-CUTOVER.md` §2.1 的 **8 处** 候选 OUT 规则、
与 `scripts/wisp-cutover.sh` 的 **4 处**（方案 B 分支），全部无效。
**若直接上线，切换会半失败**：网关改了、VM 起了、`policy_out: DROP` 还在 ⇒ VM101 出向仍全封，
而 102-browser-check 之类的任务继续超时，现场会误判成「随身 WiFi 不行」。

### 治本

1. **`scripts/security/pve-fw-validate.sh`（新增）** —— 用 PVE 自己的解析器校验任意候选 `.fw`；
   候选只进 PVE 的 `/tmp`，校验完立即删；**不碰 `/etc/pve/firewall`、不 reload、不重启**；
   打印解析后的 `policy_in`/`policy_out`/`enable` 与逐条规则；有告警即退出码 1。
2. **`scripts/wisp-cutover.sh` 第 3 步** 改为「生成候选 → **过校验闸门** → 才写」，
   校验不通过则**一个字节都不写**。闸门在 dry-run 下同样跑（正是 dry-run 的价值）。
3. **`docs/WISP-CUTOVER.md` §2.1** 8 处 `-destination` → `-dest`；新增 **§2.4** 记录本节。
4. **诚实标注边界**：解析器只查语法不查语义（`-dport 99999` 能过）⇒ 校验是**必要不充分**，
   落地后仍须 `pve-firewall compile` + 真实出网验证。

### 附带核验（只读）

- **引擎新配置已生效**：进程 2026-10-23 08:24:43 启动，`ops_config.json` 最后提交 08:23:55
  ⇒ §5.39 那句「生效差一步（运行时动作，未擅自执行）」**已被重启解决**，无需再动。
- `ops_config.json` 现状：`bots_fleet` 执行池 4 台（bot-01~04）；bot-05 在 `nodes` 里 `type: infra` / `role: pbs`；
  `thermal.thresholds` 与 `thermal.absolute.shutdown_c` **同时**含 `host/vm/bot/infra` 四种类型
  ⇒ 符合 §5.39「每种 type 必须同时补阈值与排序，否则在保护闸里静默不设防」的要求。
- `101.fw` mtime 仍是 `2026-10-21 00:20:17`，`policy_out: DROP` 原封未动（按计划暂缓）。
- MBP NAT 仍指向不存在的 `en10`（`scripts/mbp-nat-anchor.sh` 退出码 1）—— 未修，属红线且切换后整层消失。
- 每日闭环 2026-10-23 **0/3**（`fx` / `weather` / `102-browser-check` 全失败），巡检 exit 1。
  与两处阻断一致：101.fw 出向全封 + MBP NAT 第二层失效。**不是新故障，是既有阻断的预期表现。**
- MBP 自身默认路由仍走 `en11`（单位办公网 `192.168.17.254`）；`en0`（Wi-Fi）网段由
  `192.168.44.114` 变为 `192.168.47.96`。**切换后实验网出网完全绕开单位办公网，
  但 MBP 自身的 K01（双网口合规性）不受本次切换影响，仍需单位确认。**

### 2026-10-23 11:10 · 修复：bot-05「反复掉线」实为 CHECK 约束事故（非硬件）

**定性 `[已验证]`**：昨夜 18 条 node_offline/recovered 告警（~10 分钟一对）全部是软件故障，机器本身稳
（uptime 18h+ 未重启）。根因：`71c12c8` 把 bot-05 登记为 `type=infra`，但 DB 保留旧
`CHECK(type IN ('host','vm','bot'))` → `upsert_node` 每周期撞约束抛异常 → 旧异常分支把健康节点标离线
→ 翻转检测看到 0→1 → 刷 `node_recovered`。晨间告警起点（09:36 local）与服务加载新配置的时点吻合。

**修复 `[已验证]`**
1. `db/models.py` 新增 `_migrate_nodes_type_infra`：检测旧 CHECK 即重建 `nodes` 表（`nodes_new` 搬运后改名，
   先 `DROP IF EXISTS nodes_new` 防半途残留）；`ops_schema.sql` 同步加 `infra`（新库直对）。
2. `main.py` 健康循环拆开「检查失败」与「落库失败」：检查失败=离线；落库失败只记 `[DB] persist failed`，
   **绝不改判在线状态**。

**验证 `[已验证]`**：新增 `tests/test_infra_node_type.py` 6/6（旧库迁移后 infra 可写且数据/在线态保留、
幂等、新库直对、落库失败不发 offline 告警不落 False）；`test_ops_engine` 51/51、`test_thermal_guard` 12/12、
`test_node_alerts` 7/7、`test_studio_maintenance` 28/28、`test_agents_md_contracts` 10/10(1 skip)、
`test_memory_secret_scan` 19/19、合规测试 OK、`project_check` 绿。服务重启后迁移自动执行：
bot-05 `type=infra`、CHECK 含 infra、快照 **8/8 在线**；再跑周期 0 告警，`alerts_log` 停在 19 条。

**预存问题（非本轮引入，未修）**：`test_model_gateway_probe` 等探针套件在本机跑有红
（3.13 下也有 1 失败），因部分合同测试读本机实时状态，与 CI 干净环境不同——归探针会话处理。

## 2026-10-23 17:1x · 出口切换完成（随身 WiFi）+ 舰队迁移 + bot-05 定案 + WoL 实测

**出口切换（随身 WiFi CPE-S01）`[已验证]`**
- CPE LAN `192.168.100.1` → **`192.168.77.1`**（playwright 浏览器自动化登后台修改，DHCP 池 77.100-200 避开静态段）；
  网线入交换机；`wisp-preflight` FAIL=1（即待修的 101.fw 全封，切换本身会修）→
  `wisp-cutover.sh --apply --yes`（顺序：快照 → fw 备份 → 101.fw 定稿 → 双 VM 网关/DNS → 重启验证）。
- **执行中发现并修复脚本缺陷**：`--nameserver "77.1,223.5.5.5"` 逗号串被 cloud-init 渲染成单个字符串 →
  netplan malformed → VM 无默认路由（出网 FAIL 的根因）。两台 VM 内重写 netplan（地址拆列表）+
  `99-disable-network-config.cfg` 禁用 cloud-init 网络管理（长寿静态 VM 手工 netplan 更稳）。
- **实测**：双 VM `default via 192.168.77.1`、出网 **HTTP 200/200**、NTP 同步、worker `{"ok":true}` ×2；
  **每日闭环重跑 3/3 全绿**（fx 6.688 / 上海天气 / browser-check）——P0 #14 关闭。
- `101.fw` 最终形态：`policy_in: DROP` + 入站仅实验网 22/8080/icmp/123，出站开放（方案 A）；
  防火墙备份在 `/root/fw-backups/rehearse-20261023100200/`（含快照回滚点）。
- **未完**：MBP pf 残留规则清理需 sudo（转发已关，NAT 功能早已失效，不阻塞）；
  MBP 双网口合规性（K01）仍 open。

**舰队迁移与关闭** `[已验证]`：迁机柜全程按序关机（bot×5 → VM qm shutdown 完全停止 → UM870），
8/8 下线确认；上电后 7/8 自愈、VM 自启。

**bot-05（PBS 宿主）定案** `[已验证]`：昨夜"反复掉线"为 CHECK 约束事故（见上条 11:10 记录）；
今天上电即数秒断电（网卡未及初始化）→ 与 bot-04 **对调电源适配器**后稳定运行（10 分钟监控窗口
54-58°C、负载回落、PBS 8007 在听、uptime 连续）→ **结论：原适配器坏，机器本体健康**。
bot-04 现用嫌疑适配器运行中，引擎盯着，掉了会告警。

**WoL 实测通过** `[已验证]`：bot-01 挂起（忙碌检查修复后正常放行——常驻 lb-worker 不再误判）→
魔术包 ×3 → **5 秒内响应**，uptime 连续（1:14 持续走表，非重启）。`on_critical=sleep` 前置达成，
切换动作待演练期观察后进行。

**备份调度兜底** `[已验证]`：今早 09:00 同步因 MBP 关机被 launchd 静默跳过（日历任务错过不补）→
手动补跑 `SYNC_OK` + plist 加 `StartInterval=21600`（错过开机即补；原 plist 备份为
`com.localbrain.backup-sync.plist.bak-20261023`）→ kickstart 实测 `SYNC_OK` + exit 0。

**引擎双挂修正** `[已验证]`：MBP 连 CPE WiFi 期间 en0/en8 同网段双 attach，ping 走 WiFi 死路 →
引擎假"掉线"告警 7 条 → 关闭 en0 WiFi 后 ping 全恢复、强制周期 **8/8 在线**。

**第二块 14T 盘** `[已验证]`：UM870 主板**无 SATA 控制器**（lspci 为空），sda 系 USB 盒
（RTL9201 桥接）挂载；第二块盘在 USB/PCIe 所有总线均不可见 → 等用户确认接法
（裸盘插主板此路不通，需带 12V 独立供电的 USB 盒）。
## 2026-10-23 夜 · §5.44 版本上界：**一次 App 升级，静默毒死整个后端**

### 一、性质

**只读诊断（MBP）＋ 一个既有探针的第四层扩展 ＋ 对 §5.43 的自我纠错 ＋ 一次已授权的一行修复**。
⚠ **本波与前几波不同**：前几波是「只读 ＋ 改本仓」；本波**动了 MBP 的运行时**（改一行常量 ＋ 重启 omlxcd），
**获你当次授权**，**两处都留了带时间戳的 `.bak`** ⇒ **一行可回滚**。

### 二、起因：§5.43 的结论解释不了「探活超时」

§5.43 判定「根因＝oMLX App 的推理整台挂死 ⇒ 探活 10s 超时 ⇒ 一票否决整个后端」。
但本波实测：**热态推理 0.09–0.12 s**（首字节）、`/api/status` **3 ms**、`/v1/models` **6.6 ms**、
`/v1/models/status` **7.8 ms** ⇒ **端点全是毫秒级、模型完全正常** ⇒ **「挂死」解释不了「探活超时」**。

### 三、自我纠错（第四次）

| §5.43 的说法 | 实测 | 判定 |
|---|---|---|
| 「oMLX App 的**推理整台挂死**（4 个模型全部 25s/90s 无响应）」 | 挂死**确实发生过**，但根因是**外置卷 `/Volumes/Model` 的文件系统卡死**（`ls` 最顶层就挂、8s 硬超时被杀；`stat`/`df` 正常）⇒ 模型发现与权重读取全部阻塞 | ⚠ **部分成立**，且 **MBP 重启后自愈** |
| 「根因是**探活超时**」 | 探活超时是**症状**；**根因是版本上界**（下节）⇒ 那一刀**不会自愈** | ❌ **主因错** |
| 「外置卷卡死 ⇒ 要 remount」 | MBP 重启后卷已可读 ⇒ **remount 属无谓风险，未执行** | ✅ **判断正确** |

⇒ ⚠ **两个独立的病叠在一起**，所以表象一度像「推理整台挂死」：
① **外置卷卡死**（10-22 16:00 起）② **版本超界**（⇒ 整个后端被判死）。
**卷那一条自愈，版本那一条必须改代码。**

### 四、根因：一行**硬编码**的版本上界，比较是**严格小于**

`omlxcd` 的 `omlx_app` 适配器（`omlxc/adapters/omlx_app.py`）：

```python
DEFAULT_MINIMUM_VERSION = (0, 5, 0)
DEFAULT_MAXIMUM_VERSION = (0, 7, 0)
...
# L290
if raw_status != "ok" or version is None or not (self._minimum_version <= version < self._maximum_version):
```

⇒ oMLX App 现在是 **`0.7.2`** ⇒ `(0,5,0) <= (0,7,2) < (0,7,0)` **为假**
⇒ `_incompatible_snapshot()` ⇒ `compatible=False, model_available=False, generation_ready=False`
⇒ **该后端全部已加载 placement 一律 `available=False`**（**8 个落点全灭**）
⇒ **可路由模型只剩 8/28** ⇒ **每笔请求都落云端**
⇒ 而**网关端到端仍 100% 成功**（云兜底）⇒ **本地算力 0% 在用且静默无告警**。

⚠ `composition.py:1522` 构造 `OmlxAppAdapter(` 时**不传版本参数** ⇒ **没有任何配置可以覆盖** ⇒ 只能改源码。

⚠⚠ **同一个病复发过两次**：

| 日期 | App 版本 | 上界 | 结果 |
|---|---|---|---|
| **2026-08-26** | `0.6.2` | `(0,6,0)` | 当时把上界提到 `(0,7,0)` 修的（adapter 注释里逐字写着） |
| **2026-10-22** | `0.7.2` | `(0,7,0)` | **无人记得改 ⇒ 复发** ⇒ 本波 |

⇒ **每升级一次 oMLX App，就要有人记得改一个藏在 site-packages 里的常量。**
⇒ **那就让它变成机检**（第六节）。

### 五、修复与验证（**已执行，已授权**）

| 项 | 内容 |
|---|---|
| 动作 | `DEFAULT_MAXIMUM_VERSION` `(0, 7, 0)` → **`(0, 8, 0)`**（**两处**：已安装副本 ＋ 源码仓） |
| 备份 | 两处都留了带时间戳的 `.bak-20261023T2052xx` ⇒ **一行可回滚** |
| 重启 | `launchctl kickstart -k gui/501/com.omlxc.daemon`（新 PID 4562） |
| 源码仓 | 独立分支 **`fix/omlx-app-version-bound-0.8`**，commit **`1f75cf5`**，**只含 1 个文件 / 1 行**；他人 dirty（`~/Workspace/projects/omlxc/scripts/compute-mesh-pulse.py`）**未被卷入**；**未推远端** |

**验证（修前 → 修后）**：

| 读数 | 修前 | 修后 |
|---|---|---|
| **可路由模型数** | 9 / 28（32.1%） | **15 / 28（53.6%）** |
| **`mbp-m5-max-128g-omlx-app` 落点** | **0 / 8** | **8 / 8** |
| `mythos-fast` | `loaded=True` 却 `available=False` | **available+ready** |
| 「加载着却不可路由」 | 1 | **0** |
| omlxcd 请求账（10 分钟窗） | `no_candidate` × **6**、**零成功** | **`complete` × 1**、**零失败** |
| 上一次成功 | — | **2026-10-23T12:54:53Z**（此前 **2026-10-22T08:22:51Z**，32 小时前） |

**修后新鲜读数**（`measured_from 2026-10-23T13:12:59Z`）：

| 读数 | 值 |
|---|---|
| 可路由模型数 | **15 / 28 = 53.6%**（判定 `DEGRADED`） |
| 剩余缺口 | **`lm_studio` 后端 12 落点只 1 可路由** ＋ **`ollama` 后端 2 落点 0 可路由** |
| 后端版本兼容性 | **OK —— `0.7.2` ∈ `[0.5.0, 0.8.0)`** |
| 端到端（探针口径「近 24h」） | **102 / 1092 = 9.3%**（`no_candidate` × 988） |
| ⚠ 真实滚动 24h | **4 / 832 = 0.5%** |
| **修后 15 分钟窗** | **3 / 3 = 100%**，`no_candidate` **0**；最后一次成功 **2026-10-23T13:10:10Z** |

### 六、探针第 7 层：后端版本 vs 兼容上界

| 读数 | 判据 | 实测（修后） |
|---|---|---|
| **版本兼容性** | oMLX App 的 `/api/status` 版本 **必须落在**适配器的 `[min, max)` 内 | **OK —— `0.7.2` ∈ `[0.5.0, 0.8.0)`** |

- ⚠ **越界 ⇒ 并入 `config_drift`**（沿用退出码 **2**，**未加新退出码**）——
  它是**声明（兼容上界）与实测（应用版本）自相矛盾**，后果是**整个后端被判死而端到端仍 100% 成功**
  ⇒ **属于「静默零比红更危险」那一类，必须红**。
- ⚠ **只读**：一次 `GET /api/status` ＋ 读一个源码文件；**不调任何写端点**（有合同测试钉住）。
- ⚠ **读不全 / 读不到 ⇒ 不可判**，不判红（不可判不是矛盾）。
- ⚠ **对比第 6 层**：可路由层**不并入** `config_drift`（运行时可用性 ≠ 配置漂移）⇒ 只报告、不拦；
  **第 7 层要并入**（声明与实测互相矛盾）⇒ 两者归属不同，**不是同一条判据**。

### 七、过程中抓到的自身缺陷

1. ⚠ **格式串里的字面量 `%`** —— 渲染「100%」时 Python `%` 格式化报「not enough arguments」
   ⇒ 写成 `100%%`。
2. ⚠ **返回路径形状不一致** —— `summarize_version_compat()` 的「三元组读不全」分支没设 `compatible` 键
   ⇒ `KeyError` ⇒ 已补 `compatible=None` ⇒ **所有早退路径都必须过同一个归一函数**。
3. ⚠ **「近 24h」其实不是 24 小时** —— 探针用 `substr(observed_at,1,10) >= date('now','-1 day')`
   ⇒ 窗口含**昨天全天** ≈ **37 小时** ⇒ **分母混着故障期**。
   ⇒ 同一时刻三个数：**9.3%**（含昨天）· **0.5%**（真滚动 24h）· **100%**（修后 15 分钟窗）
   ⇒ **「修好之后滚动窗口读数会先变差」** ⇒ **必须同时给短窗**（推广规则第六十九版）。
4. ⚠ **两台机器上同一份源码副本会各走各的** —— mini 上 `~/Workspace/projects/omlxc` 也有那一份
   `omlx_app.py`，**本波只改了 MBP 的两处** ⇒ **mini 那份仍是 `(0, 7, 0)`**
   （运行上无影响：mini 没有 omlxcd）⇒ **两机源码副本现在不一致**（推广规则第七十版）。
5. ⚠⚠ **一段代码零覆盖（最有价值的一条）** —— 变异 **V08/V09 首轮打不中**，
   第一反应是「锚点写错了」；**改对锚点后还是打不中** ⇒ 真相是：
   **`VERSION_SCRIPT` 里「从 `/api/status` 解析版本号」＋「从适配器源码解析上下界」这两步**
   **一行都没被任何测试执行过**（只测了纯函数 `summarize_version_compat()`，
   而**喂给它的数据是手写的**）⇒ **「读数怎么来的」这一半完全没有覆盖**。
   ⇒ 补 **`TestVersionScriptParsing`（5 项）**：`file://` URL ＋ 临时适配器文件
   **本地真跑那段远端脚本** ⇒ **hermetic**（不连网、不依赖 MBP）⇒ CI 也能跑。
   ⇒ 补完之后 V08/V09 **立刻被抓住** ⇒ 变异 **10/10 全被抓住**。
   ⇒ **推广规则第七十一版**：「打不中」有两种含义 ——
   ① 变异无效（改了也没差别）② **那段代码根本没人测**。
   **分不清就动手 ⇒ 会把「一个洞」当成「一个无效变异」放过去。**

### 八、落点

- `scripts/model_gateway_probe.py`：新增 `read_version_compat()` ＋ `summarize_version_compat()`（**纯函数**）
  ＋ `VERSION_SCRIPT`（远端读 `/api/status` 版本 ＋ glob 读适配器的上下界）＋ 汇总/渲染接线。
  ⚠ **越界并入 `config_drift`**（退出码 2，**未加新退出码**）。
- `tests/test_model_gateway_probe.py`：**135 → 152 项**（含补出来的 5 项零覆盖修复）。
- `AGENTS.md`：登记第 7 层 ＋ **三条新路径契约**（`~/.config/omlxc/omlxcd.sock` ·
  `~/.local/share/uv/tools/omlxc/lib/python3.13/site-packages/omlxc/adapters/omlx_app.py` ·
  `~/Workspace/projects/omlxc/src/omlxc/adapters/omlx_app.py`）＋ 读数订正 ＋ 测试项数。
- 方案：**§5.44 新段** ＋ **§5.43 第三次订正表** ＋ §4.1 底片 ＋ §7 度量行 ＋ §11 证据行（7 行）
  ＋ §9 第 2 项订正 ＋ 推广规则第六十九／七十版。
- `tasks/USER-ACTIONS.md`：**#37 第四次订正**（主因已修）＋ **新增 #38**（两个收尾动作）。

### 九、本批次未做（不声称完成）

未改路由表、未卸载模型、未改网关配置、未写 `state.db`、**未动 `.omo/STATE.md`**、未动 `~/Documents`；
**未推源码仓的远端**（main 落后 14 ＋ 他人 dirty ⇒ 推不推由你定）；
**未删那个自愈守卫**（`~/.local/bin/omlx-ensure-loop.sh` 的 `placement_stuck` 守卫 —— 它的 TODO 写着
「omlxxc 修复后删除守卫」⇒ **根因已修，可以删了**，但删它要动 launchd/cron 入口 ⇒ 需你点头）；
**未改 mini 上那份源码副本**（仍是 `(0, 7, 0)` ⇒ 两机副本不一致 ⇒ 正确修法是两台从同一个 commit 取）；
**未 remount 外置卷**（MBP 重启后已自愈 ⇒ remount 属无谓风险）；
**未加新门禁、未加新退出码、未新增台账/ADR/bet**。

## 2026-10-23 夜 · §5.45 后端探活健康：**「后端死了」与「模型不在」是两回事**，而且**路由表里有一整块死配置**

### 一、性质

**全程只读诊断（MBP ＋ omlc 源码）＋ 一个既有探针的第五层扩展 ＋ 对 §5.42/§5.43 的两次归因订正**。
**未改 `config.toml`、未改路由表、未动 LM Studio 的加载状态、未改 launchd/cron、未删守卫、未改 omlxc 源码。**

### 二、起因：§5.44 修完之后，还剩 12 条落点一条都不能用

`mbp-m5-max-128g-lm_studio`：**12 条落点，可路由 0**。
§5.43 当时把它记成「LM Studio 库存 75 → 1，只剩 splash」⇒ **把因果搞反了**。

### 三、真因（一）：omlc 自己的一个 pydantic 校验 bug

`omlxcd` 日志逐字：

```
pydantic_core.ValidationError: 1 validation error for CapabilitySnapshot
  Value error, generation_ready requires reachability, compatibility, and a model
```

| 步 | 出处 | 内容 |
|---|---|---|
| 1 | `config/schema.py:184` | `readiness_probe: Literal["state","generation"] = "state"` ⇒ **默认 state** |
| 2 | `adapters/lmstudio.py:581-586` | state 模式 ⇒ 「可用性只看运行时原生状态接口」⇒ 声明 `generation_ready = True` |
| 3 | `adapters/lmstudio.py:567` | `model_available = bool(models)` ⇒ 本机 LM Studio 此刻 `/v1/models` 返回 `{"data": []}` ⇒ **False** |
| 4 | `CapabilitySnapshot` 校验器 | `generation_ready=True` ⇒ 必须 reachability + compatibility + **至少一个 model** |
| 5 | ⇒ | **三者矛盾** ⇒ `discover()` 抛 ValidationError ⇒ `_probe_backend` 捕获 ⇒ `backend probe failed` ⇒ `_fail_stale(backend.id)` ⇒ **该后端全部 placement `available=False`** |

⇒ **连加载着的 `qwen3.6-35b-a3b-splash` 一起灭**（`loaded=True` 却 `available=False`）
⇒ **自锁**（判死 ⇒ 不派活 ⇒ 没流量 ⇒ JIT 不加载 ⇒ 清单更空 ⇒ 更失败）
⇒ ⚠ **`probe_model_id` 在 state 模式下用不上**（`probe_id` 只在 generation 分支用）⇒ 配它没用
⇒ ⚠ **对照组**：macmini / y7000p 的 LM Studio 后端**一个模型都没加载却 `available=True ready=True`**
⇒ **问题在 MBP 本机这个实例，不在接口**（推广规则第七十四版）

### 四、真因（二）：**`policies` 整块在 omlxc 里没有运行时消费方**

omlc 全仓 grep（排除 `.venv`/`.git`/`__pycache__`）：

| 配置 | 运行时消费方 |
|---|---|
| `models`（28）· `placements`（33）· `backends`（6）· `nodes`（3） | ✅ **真正决定路由的就是这四块** |
| `policies.idle_ttl_seconds` | ✅ **唯一一个**（`daemon/composition.py:1459`） |
| `presets`（7 档位）· `fallbacks`（6 条）· `ollama_fallbacks` · `resident_models` · `sampling_defaults` · `default_profile` · `thinking_enabled` · `remote_resident` · `thinking_settings` · `legacy_extensions` | ❌ **全都没有** —— 只在 `config/schema.py`（定义）· `config/migration.py`（legacy 导入）· `config/loading.py`/`config/io.py`（解码与写回）· `tests/unit/test_config_*` · 文档 |

⇒ **兜底链不是 `policies.fallbacks`，是 `scheduler/planner.py` 的 `candidate_ids`（候选落点链）**。

⇒ ⚠⚠ **由此订正 §5.42/§5.43 的两处归因**：
① §5.42「**兜底链自己也是断的**」⇒ ❌ 真话是「**兜底链根本没接**」（死配置里的悬空引用，改它不影响运行时）；
② §5.42/§5.43「splash 是被 `fallbacks.coding-next` 按需拉起的」⇒ ❌ **归因错**（引用的是死配置块）。
③ §5.43「`reasoning` → E404」的**结论对、理由要改**：omlxcd **没有档位概念** ⇒ E404 是**设计如此**。

⇒ ⚠ **连带的门禁问题**：探针把那 3 条悬空引用判成 `config_drift`（退出码 2）⇒ **既然是死配置，这就是假红**
⇒ 而 §5.44 刚把「版本越界」并进 `config_drift` ⇒ **真红会被假红淹没**（推广规则第七十五版）
⇒ ⚠ **本波不改这个判定**（判据要跨仓 ＋ 会改既有退出码行为 ⇒ 需点头 ⇒ `#40`）。

### 五、落点：探针第 8 层「后端探活健康」

- `read_backend_diagnostics()` ＋ `summarize_backend_diagnostics()`（**纯函数**）＋ `DIAG_SCRIPT`
  （**只** `GET` Unix socket 的 `/api/v1/nodes` 与 `/api/v1/nodes/{id}/diagnostics`）。
- **后端级判死**（`probe_failed`/`timeout`/`authorization_denied`/`incompatible`/`unreachable`/`stale`）
  与**模型级降级**（`model_unavailable`/`generation_not_ready`/`runtime_unknown`/`not_probed`）**分两桶报**。
- **只报告、不拦**（运行时状态 ≠ 配置漂移）；**不猜是哪个后端**（诊断按节点聚合，不带 `backend_id`）。
- ⚠ **测试夹具顺手改好**：给 `Fixture` 加 `mock_diagnostics()` �� **默认注入**
  ⇒ 不默认 mock 的话，每个 `audit(peer='mbp')` 用例都会真连一次 MBP（Unix socket 走 ssh）
  ⇒ 套件变慢、且**测试会碰真机器**。

### 六、只读预演：三件事的精确修法

1. **`#37` 的 3 条坏引用** —— 性质已订正为**死配置里的悬空引用**；逐条给出候选修法与依据；
   ⚠ **顺序**：先修 `lm_studio` 后端 ⇒ 再定 `policies` 是清理还是接线 ⇒ 最后才轮到这 3 条。
2. **`#38` 的「删守卫」** —— ⚠ **删守卫 ≠ 删脚本**：那个脚本有**两件事**（(A) `:8000` 保活 · (B) `placement_stuck` 守卫）；
   (B) 根因已修可退役，但 (A) 也失效 ⇒ **真正的问题是「`:8000` 归谁保活」**。
3. **`:8000` 的宿主不唯一** —— `com.local.omlx-headless` **`runs = 3768`**、`last exit code = 3`、
   `spawn scheduled`；而实际服务 `:8000` 的是 **PID 925，父进程 735 = oMLX.app GUI**
   ⇒ **launchd 的 KeepAlive 根本没保住 `:8000`，是 GUI 在保，两个机制在抢同一个端口**
   ⇒ **这解释了 §5.43 那次「重启后 `:8000` 一度 120+ 秒未起」** ——
   `kickstart` 踢的是**那个正在失败重试的 job**，真正服务的进程是 GUI 派生的那个 ⇒ **两个竞争者互相踩**。

### 七、门禁（本机复算）

- `plan_coverage_probe --fail-on-plan-drift` → **exit 0**
- `model_gateway_probe --mode offline --peer mbp` → 后端探活层 **DEGRADED**（**1 个后端被判死** · `probe_failed`）
- `model_gateway_probe --mode offline`（无 peer）→ **exit 0** ＋ 第 8 层判 `UNDECIDED`
- `unittest`（本探针模块）→ **165 项 OK**（原 152）
- **变异 V11–V18 8/8 全被抓住**

### 八、本批次未做（不声称完成）

未改 `config.toml`、未改路由表、未动 LM Studio 的加载状态、未改 launchd/cron、未删守卫、
未改 omlxc 源码的校验 bug（那个仓 main 落后 14 ＋ 他人 dirty ⇒ 需窗口）、
**未改探针对死配置的判定**（要跨仓取证 ＋ 会改既有退出码行为 ⇒ 需点头 ⇒ `#40`）、
未新增门禁、未新增退出码、未新增台账/ADR/bet。

## 2026-10-23 夜 · §5.46 两条假读数：**「近 24h」的标签在说谎**，**「回执」的数在冒充裁决**

### 一、性质

**只读**。本波不新增任何能力，只把**探针已有的两个读数从「能看」修到「是真的」**。
两条都是**「这个数代表什么」没写清楚**——**不是算错**。

### 二、起因：两条读数，标签和含义对不上

| 读数 | 原来怎么写 | 实际上是什么 |
|---|---|---|
| 端到端请求成功率 | 「**近 24h**」 | **日历窗**（昨天零点起）≈ **37 小时** |
| 卡片回执行数 | 「`card_history` 行数 = N」 | **含回灌写的导入行** |

### 三、实测一：老标签的代价是 **6 倍**（`measured_from 2026-10-23T14:42:43Z`）

| 窗口 | 起点 | 读数 | 拒因 |
|---|---|---|---|
| **真滚动 24h** | `2026-10-22T14:42:07Z` | **19 / 805 = 2.4%** | `no_candidate` × 778 · `backend_failure` × 8 |
| **日历窗**（老标签叫它「近 24h」） | 昨天零点 UTC | **117 / 1113 = 10.5%** | `no_candidate` × 988 · `backend_failure` × 8 |

⇒ 日历窗把**故障期**和**修好后**混在一个分母里 ⇒ 它报的 10.5% **两个都不是**
（既不是故障期的真实成功率，也不是修好后的真实成功率）。

⚠ **为什么不能直接用 SQL 比**：`observed_at` 形如 `2026-10-23T13:10:10.197135+00:00`
—— **带微秒、带时区偏移** ⇒ 纯字符串比较会**错序**。
⇒ 做法：**日历粗筛（≥7 天）拉小体积 ＋ Python 侧按真实时刻切 24 小时**。

### 四、实测二：「回执」不是一个数，是**三个（＋一个）**

回灌器 `omo_cards_migrate.py:96` 写的是**写死的常量** `note='imported from v1'` ⇒ 那是**迁移痕迹**，不是裁决回执。
⇒ 回灌 392 张 ⇒ `card_history` **+392** 行 ⇒ 只报总行数会读成「**392 次裁决回执**」，而实际是 **0 次** ⇒ **假绿**。

| 数 | mini | MBP |
|---|---|---|
| **总行数** | 0 | 0（`cards` **36** 行） |
| **导入行** | 0 | 0 |
| **真正的裁决回执** | 0 | 0 |
| **署了名的**（`changed_by` 非空） | 0 | 0 |

⇒ 现在**四个数都报 ＋ note 分布也报**（让「迁移器改了标记」这件事看得见）。

### 五、顺手修的两个**同族**假读数

| 假读数 | 机制 | 实测影响 | 修法 |
|---|---|---|---|
| **过期镜像** | `read_ssot` **无条件**用 `mode=ro&immutable=1` ⇒ **看不见 `-wal` 里未 checkpoint 的行** | 两台 `-wal` 均 **0 字节** ⇒ **暂未造成假读数**，但**规则违规已埋** | 先试 WAL 感知的 `mode=ro`；**只有 `-wal` 确实为空时**才允许退回 `immutable` ⇒ **宁可报错，也不要给假读数** |
| **假阴性** | 源码扫描找不到根时**早退**，把**库侧读数一起丢掉** | 明明读到 1 行却报「不可判」 | 库侧读数**与源码扫描是两条独立的路** |

⚠ **第一个的教训比修法重要**：预演脚本 `scripts/rehearse_card_migration.py` **早就踩过并写下规则**，
**探针里又埋了一次** ⇒ **「别的文件里已有规则」≠「这条规则会自动继承」**。

### 六、测试套件的 hermetic 缺口（顺手补上）

`read_request_metrics` / `read_model_availability` **原先没被 mock**
⇒ 每个 `audit(peer='mbp')` 用例都会**真 SSH 一次 MBP** ⇒ 补默认注入后
**套件 74s → 48s**，且 **CI 上不再依赖真机器**。

### 七、门禁（本机复算）

- `unittest discover -s tests` → **1384 项 OK（skipped=7）**
- `plan_coverage_probe --fail-on-plan-drift` → **exit 0**（七段全 CONSISTENT；§7 **25 行**结构齐）
- `model_gateway_probe --mode offline --peer mbp` → 真滚动 **19/805 = 2.4%** · 日历窗 **117/1113 = 10.5%** · 可路由 **14/28** · 版本兼容 **OK** · 后端探活 **DEGRADED**
- `model_gateway_probe --mode offline`（无 peer）→ **exit 0** ＋ 第 8 层判 `UNDECIDED`
- `card_records_probe`（mini）→ 回执 **总 0 / 导入 0 / 裁决 0 / 署名 0**；写方 6 处 → **4 处绕过回执**
- `card_records_probe --ssot-db …`（MBP）→ `cards` **36** 行 · 回执 **0/0/0/0**
- **变异 V19–V31（13 个）全被抓住** —— ⚠ **V27 首轮打不中**：夹具用了 `PROBE.IMPORT_NOTE` 自己
  ⇒ 改常量夹具跟着改 ⇒ **等价变异** ⇒ 改成**钉外部事实的字面量** + 加「常量必须等于字面量」断言 ⇒ 立刻被抓住
  ⇒ **推广规则第七十一版又中一次**（「先分清是变异无效，还是那段代码没人测」）

### 八、本批次未做（不声称完成）

未改 `config.toml`、未改路由表、未动 LM Studio 的加载状态、未改 launchd/cron、
未改 `cards.db`、未执行回灌、未改 `policies` 死配置的判定（→ `#40`）、
未改 omlxc 源码的校验 bug（→ `#39`，需窗口）、
**未新增门禁、未新增退出码、未新增台账/ADR/bet**。

## 2026-10-23 夜 · §5.47 lm_studio 后端的**双重锁**：**「装没装」被实现成了「在不在」**

### 一、性质

**全程只读**。§5.45 查到了「`lm_studio` 后端被判死」，但没定位到**那一刀砍在哪**。
本波顺着「它到底列了哪些模型」读源码 ⇒ **找到了，而且比 §5.45 说的更深**。
⚠⚠ **本波作废了 §5.45 / USER-ACTIONS #39 里的一条承诺**（「加载一个模型就能恢复 12 条落点」—— **是错的**）。

### 二、那把刀：`model_available` 问的是「在不在」，而代码**自己三处**都说「装没装」

`lmstudio` 适配器的清单（`adapters/lmstudio.py:637-709`）只含**已加载**：
`GET /v1/models`（OpenAI 兼容端点只列已加载）＋ 只从 `loaded_instances` 取行
⇒ `model_available = bool(models)` ⇒ **一个都没加载 ⇒ False**
⇒ 而 state 模式**无条件**声明 `generation_ready = True` ⇒ **两者矛盾**
⇒ 校验器 `generation_ready requires reachability, compatibility, and a model` ⇒ **炸** ⇒ **整个后端判死**。

⚠ **而代码自己的三处说明都说「库存」**：schema 注释（`schema.py:182-184`）·
适配器注释（点名 `/api/v1/models`）· 甚至**错误消息**写着「not present in the LM Studio **inventory**」
⇒ **实现与自己的声明相反** ⇒ 推广规则第八十一版。

### 三、决定性对照：同后端层里**健康的那个适配器列的就是库存**

`omlx_app`（`adapters/omlx_app.py:386-427`）：`/api/v1/models` 全量 ＋ `/v1/models/status` 给 loaded 标记
⇒ 未加载的记 `AVAILABLE` ⇒ `model_available=True` ⇒ 后端健康 ⇒ **`omlx-app` 8/8 全可路由**
⇒ **同一个 `discover()`、同一个校验器、同一套 state 模式** ⇒ **病根在适配器，不在配置/接口/模型**。

### 四、更深一层：**按需加载（JIT）这条路本身也是断的**

- `lmstudio.py:764-776`：`lms load` 前置检查「清单里没有 ⇒ 拒绝加载」⇒ **JIT 被同一个 bug 掐死**
- `_run_control` → `_ssh_argv`（`:277-283`）：**没有 `ssh_target` ⇒ 抛 UNSUPPORTED**
⇒ 实测：**MBP 的 `lm_studio` 后端 `control_endpoint = None`**（全表只有 `y7000p` 有）
⇒ **omlxcd 跑在 MBP 上，却没法让 MBP 的 LM Studio 加载模型** ⇒ **双重锁**。

### 五、订正：**「加载一个模型」买不到可路由数**

落点可用性有**两层**判据（`composition.py:480-490`）：**后端级 `model_available`**
＋ **落点级 `model is not None`** ⇒ 加载 `bge-m3-mlx` 只能让后端**不再判死**，
**那 12 条落点的模型仍不在清单里 ⇒ 仍不可路由** ⇒ **推广规则第八十版**。

⇒ 实测：那 12 条落点 / 11 个不同 `backend_model_id` / **10 个在库存里**
（`zai-org/glm-4.6v-flash` 压根没装）⇒ **「装好了却用不上」，不是「没装」**。

### 六、三条路（请挑一条或组合）

| 路 | 做什么 | 得到什么 | 代价/风险 |
|---|---|---|---|
| **A′** | MBP 本机 `lms load qwen3.6-35b-a3b-splash`（≈20 GB，35B 主力） | 后端不再判死 ＋ **那条落点真可路由** ＋ 流量刷新 TTL ⇒ 自持 | ⚠ **吃 Broker 宿主内存**（MBP 现 swap **43.2G/44G**）⇒ 需先复算余量 |
| **C1** | 改适配器：state 模式列**库存** | 10 条落点变 `loadable` ＋ **JIT 打通** | ⚠⚠ **单独做 = 假绿** |
| **C2** | 给 MBP 这条后端补 `control_endpoint` ＋ `known_hosts_file` | omlxcd 能 SSH 驱动 `lms load` ⇒ **C1 才落地** | ⚠ **新开到 MBP 自己的 SSH 通道** ⇒ 属「访问控制」红线 ⇒ **要当次批准** |

⚠⚠⚠ **C1 单独上线 = 假绿**：可路由数会从 **14/28 好看地涨到 ≈24/28**，**但端到端成功率纹丝不动**
⇒ **必须与 C2 一起上线** ⇒ 推广规则第八十二版。

### 七、本批次未做（不声称完成）

**未改任何运行时**（未加载模型、未改 `config.toml`、未改适配器、未重启 omlxcd、未开 SSH 通道）；
未改 `policies` 死配置（→ `#40`）；**未新增门禁、未新增退出码、未新增台账/ADR/bet**。

## 2026-10-23 夜 · §5.48 把 §5.47 的发现**变成机检**：「装好了却用不上」不是缺口，是**矛盾**

### 一、性质

**全程只读**。§5.47 的病根在**另一个仓**（omlxcd 源码）⇒ 本仓探针看不到它
⇒ **本仓能做的，是把「这个后端的按需加载走不走得通」从「假设」变成「读配置得来的事实」**。

### 二、上一版探针在这里是个**假绿**

第 4 层（落点存在性）原判据：「库存里精确有、当前没加载」⇒ **缺口**（不判红），依据是
「**JIT 按需加载能救**」—— ⚠ **那句话当时是假设，不是事实**。
§5.47 查实：MBP 那条 `lm_studio` 后端**没有控制通道 ⇒ JIT 根本发不出去**
⇒ 那 11 条「装好了」**永远用不上** ⇒ **是矛盾，不是缺口**。
⚠⚠⚠ **而且它还污染了「可用率」**：分子 `exact + alias + not_loaded` 把「永远用不上」算成了「可用」。

### 三、新判据（从 omlxc 源码推导，不是猜）

| kind | 按需加载靠什么 | 需要控制通道吗 | 出处 |
|---|---|---|---|
| **`lm_studio` / `lm_link`** | `lms load` → `_run_control` → `_ssh_argv` | ✅ **必须**（无 `ssh_target` ⇒ `UNSUPPORTED`） | `adapters/lmstudio.py:802`、`:277-283` |
| `omlx_app` | oMLX 自己的 API | ❌ | `adapters/omlx_app.py:433` |
| `ollama` | `POST /api/generate` | ❌ | `adapters/ollama.py:542` |

⇒ 新桶 **`NOT_LOADED_UNREACHABLE`**（库存里有 ＋ 需要控制通道 ＋ 没有 `control_endpoint`）⇒ **矛盾，判红**；
其余「装了没加载」**仍是缺口** ⇒ **不判红**。
⚠ **读不到 kind 或控制通道 ⇒ 按缺口处理**（**读不到 ≠ 判定**）。

### 四、实测（MBP，`--mode fleet --peer mbp`）

```
落点存在性核对：判定 DRIFT —— 4 条压根没有；11 条装好了却用不上
  http://127.0.0.1:1234  声明 12 / 可服务 0 / 没加载 1 / 装好但用不上 11（库存 96）
  http://127.0.0.1:8000  声明  8 / 可服务 8 / 没加载 0 / 装好但用不上  0
```

⇒ **那 11 条全在 MBP 的 LM Studio 上**（`qwen3.6-35b-a3b-splash` · `qwen3.8-27b-splash` ·
`qwen/qwen3-coder-next` · `google/gemma-4-e2b` · `minicpm-v-4.6` · …）⇒ 与 §5.47 的源码结论**逐条对上**。

⚠⚠⚠ **「含未加载」的可用率从 84.8% 降到 51.5%**（＝真实可服务率）⇒ **那 33 个百分点是假的**。

### 五、门禁纪律：零新增退出码

⚠ 这一层**本来就不进 `config_drift`**（退出码只看 `config_drift` / `key_shared` / `route_ambiguous`）
⇒ **改分桶不改任何退出码**；实测 `声明与实测矛盾: 3 处`（与改前相同）⇒ **退出码行为零变化** ✓
⇒ 符合 §4.9「**不再加门禁**」：**只改判据，不加新码**。

### 六、门禁（本机复算）

- 合同测试 **187 项**（原 177，+10：落点层 10 ＋ 路由脚本 2 ⇒ 实测 189）
- **变异 V32–V39 8/8 全被抓住**（含「远端路由脚本不带 kind / 不带控制通道存在性」两条
  ⇒ 证明**远端脚本那段逻辑真的被跑过**，不是只测了纯函数）
- `plan_coverage_probe --fail-on-plan-drift` → **exit 0**
- `model_gateway_probe --mode fleet --peer mbp` → 落点层 **DRIFT**（4 压根没有 ＋ **11 装好了却用不上**）

### 七、本批次未做（不声称完成）

**未改任何运行时**（未加载模型、未改 `config.toml`、未改适配器、未重启 omlxcd、未开 SSH 通道）；
未改 `policies` 死配置（→ `#40`）；**未新增门禁、未新增退出码、未新增台账/ADR/bet**。

## 2026-10-23 夜 · §5.49 路由名字对账那 3 条红：**一条真红都没有**（但退出码不动）

### 一、性质

**全程只读**。§5.45 说过「那 3 条坏引用是死配置里的悬空引用 ⇒ 假红会淹没真红 ⇒ 未改这个判定
（需跨仓取证 ＋ 会改既有退出码行为 ⇒ 留给 `#40`）」。
⇒ 本波**只做那部分不需要拍板的**：**把「真红」和「死配置里的假红」分开报**。

### 二、先纠正探针**自己**的一句断言（那句话是错的）

第 4 层 docstring 原文：「引用的名字不在 `models` 里 ⇒ 那一档永远选不中 ⇒
**请求在候选阶段就被拒** ⇒ 这是矛盾，不是缺口。」
⚠⚠⚠ **错的，而且有害** —— 把一个**无害的死配置**说成了**导致线上请求失败的元凶**。

两条独立证据：
1. 它查的 4 个桶（`fallbacks_keys` / `fallbacks_values` / `presets_values` / `resident_models`）
   **全部位于 `policies` 之下** ⇒ §5.45 已查实 **`policies` 整块无运行时消费方**
   ⇒ **这些名字从来不会被解析** ⇒ **不可能导致任何请求被拒**。
2. 请求被拒的真因另有其人 —— §5.43 订正：客户端要的档位 **`reasoning` 不在路由表里**。

⇒ ⇒ **MBP 上「路由名字对账」这层的红，100% 是假红。**

### 三、新读数（MBP，`--mode offline --peer mbp`）

| 读数 | 值 |
|---|---|
| 引用条数 | **19** |
| 缺失条数 | **3** |
| **死配置里的悬空引用** | **3**（全在 `policies` ⇒ 不影响任何运行时行为） |
| **真红** | **0** |

⇒ 新增常量 `DEAD_CONFIG_BUCKETS`（**分类来自这张表，不是写死在函数里** ⇒ 改表即生效；
**「数据驱动」被合同测试钉住**）；逐条加 `dead_config` 标记 ＋ `bucket` 字段；
汇总加「死配置条数 / 真红条数」；渲染两类分开说。

### 四、⚠⚠ 本波**刻意不动退出码**

- 这 3 条**仍留在 `config_drift` 里** ⇒ `--fail-on-config-drift` 在 MBP 上**仍是 exit 2**
  ⇒ **退出码行为零变化** ⇒ 符合 §4.9「**不再加门禁**」。
- ⇒ **「要不要不再为死配置判红」留给 `#40`**（会改既有退出码行为 ⇒ **要你点头**）。
- ⇒ **该行为被合同测试钉死**（变异 **V44 专门破坏它** ⇒ 必须被抓住）
  ⇒ ⇒ **免得以后有人顺手改掉而没人发现**。

### 五、门禁（本机复算）

- 合同测试 **189 → 197**（+8）
- **变异 V40–V45 6/6 全被抓住**（含 **V44 = 退出码行为不变**那条）
- `plan_coverage_probe --fail-on-plan-drift` → **exit 0**
- `model_gateway_probe --mode offline --peer mbp` → 名字对账 **DRIFT**，但**死配置 3 条 · 真红 0 条**

### 六、本批次未做（不声称完成）

**未删任何红、未改退出码**（属 `#40`）；**未改任何运行时**（未加载模型、未改 `config.toml`、
未改适配器、未重启 omlxcd、未开 SSH 通道）；**未新增门禁、未新增退出码、未新增台账/ADR/bet**。

## 2026-10-23 夜 · §5.50 探针第 9 层「模型归属层」：「装好了」这个前提，对 12 条落点里有 5 条不成立

### 一、性质

**全程只读**。§5.47 定位到病根、§5.48 把它变成机检 ⇒ 但那两条都建立在**一个前提**上：
**「库存里有 ⇒ 文件装好了」**。⇒ 本波去查这个前提 ⇒ **它对 5 条落点不成立**。

### 二、「库存」这个口径本身是混的

| 清单 | 是什么 | 实测 |
|---|---|---|
| `/api/v1/models` | **索引** | **79 个 key** · 混着「已下载」「索引残留」「另一台设备的 LM Link 引用」 |
| `lms ls --json` | **已下载清单** | **96 条** · **带 `path`**（相对 `settings.json` 的 `downloadsFolder` = `/Volumes/Model/LMStudio`） |
| `lms ls`（文本） | 同上 ＋ **DEVICE 列** | **三个来源**：`Local`（内置盘）/ `bogon`（外置卷）/ `xia-y7000p`（**另一台机器**） |

⇒ ⇒ **「库存里有」既不等于「在这台机器上」，也不等于「文件在」。**

⇒ ⇒⇒ **探针第 4 层一直拿「索引」当实物用** ⇒ 把「索引有、本机无文件」的落点判成
「装了没加载 ⇒ JIT 能救 ⇒ 缺口，不判红」⇒ ⇒ **假绿，且处方不成立**。

### 三、第 9 层「模型归属层」（`read_model_ownership` / `audit_model_ownership`，只读）

四个桶（处置方向完全不同）：`LOCAL_PRESENT`（本机有实物、只是没加载 ⇒ ✅ 能救）·
`REMOTE_ONLY`（实物在别的设备 ⇒ ⚠ 路由挂本机就是错的）·
`PHANTOM`（索引有、本机无文件 ⇒ ❌ 连「装一下」都不成立）· `ABSENT`（清单里压根没有）

**实测（MBP 本机 12 条 lm_studio 落点）**：
`LOCAL_PRESENT 7 · PHANTOM 4 · ABSENT 1 · REMOTE_ONLY 0`
（另 15 条其它 kind 不可判；另 6 条远端后端不可判）

⇒ ⇒⇒ **「加载一个模型就恢复 12 条」被量化证伪：最多救 7 条。**

### 四、两条收窄（都是为了**不造新的假红**）

⚠ **收窄一：只判 LM Studio 系的落点** —— `omlx_app` 走自己的软链目录、`ollama` 走 pull 清单
⇒ 用 LM Studio 的清单判它们 ⇒ **必然假红**（实测第一次跑就 16 条假 ABSENT）⇒ **明确不可判**。
⚠ **收窄二：只判 peer 本机的落点** —— **归属的主体是「谁拥有这个文件」**
⇒ 远端后端的模型本来就不在这台机器上 ⇒ 用本机清单判它 ⇒ **必然假红** ⇒ **问不到就写不可判**。
⚠⚠⚠ **硬约束：必须跑在对机上** —— §5.41 实测**本机的 `lms` 会跨机命中 MBP** ⇒ 本机跑会拿到别的机器的清单。

### 五、门禁（本机复算）

- 合同测试 **197 → 207**（+10，含**远端脚本本地真跑**：假 `lms` ＋ 临时 settings ⇒ hermetic）
- **变异 V46–V54 9/9**
- `plan_coverage_probe --fail-on-plan-drift` → **exit 0**
- `model_gateway_probe --mode offline --peer mbp` → 模型归属层 **DRIFT**（7 能救 / 4 索引残留 / 1 压根没有）
- ⚠ **只报告、不拦** ⇒ 不进 `drift` ⇒ **不改任何退出码**

### 六、本批次未做（不声称完成）

**未改任何运行时**（未加载模型、未改 `config.toml`、未改适配器、未重启 omlxcd、未开 SSH 通道）；
**未删任何落点**（那 5 条救不回来的落点要摘掉或换模型 ⇒ 属配置改动 ⇒ 要你点头）；
**未新增门禁、未新增退出码、未新增台账/ADR/bet**。

## 2026-10-23 夜 · §5.51 定时炸弹：测试里**写死的日期**，会在某一天自己翻红

### 一、现象

§5.50 全量门禁跑出一条**与本波无关**的红：
`test_kems_pipeline_probe.StatusTests.test_asof_and_age_are_reported`
⇒ `AssertionError: True is not false`（`pipeline_status_stale` 变成了 True）。

### 二、根因：**不是被测代码坏了，是测试自己写死了日期**

```python
self.write_status(asof='2026-10-09')      # 写死
self.assertFalse(d['pipeline_status_stale'])   # 阈值 DEFAULT_STALE_DAYS = 14
```

⇒ 2026-10-22 是 13 天（绿）· **2026-10-23 是 14 天（红）**
⇒ ⇒ **从今天起 main 的 CI 都会红**（任何分支都跑这个测试）
⇒ ⚠⚠⚠ **而这类红最容易被误读成「谁刚改坏了」⇒ 它会掩盖真红**（第七十五版）。

### 三、修法（保持原意）

`asof` 改成**相对今天算**（「昨天」）⇒ 恒为新鲜 ⇒ 测的仍是它本来要测的那件事。
（`test_stale_flag_when_beyond_threshold` 用 `asof='2000-01-01'` ⇒ 本来就老 ⇒ 不受影响。）

⇒ **只改测试夹具，未改被测代码** ⇒ 探针行为零变化 ⇒ **零回归**。
⇒ **推广规则第九十版**：**测试里出现写死的日期 ＝ 定时炸弹**。

### 四、本批次未做（不声称完成）

未改任何探针行为；**未新增门禁、未新增退出码、未新增台账/ADR/bet**。

## 2026-10-23 夜 · §5.52 「套件全绿」这句话，此前**只对 mini 成立**

### 一、现象

§5.50 合入后按惯例**两台机器各跑一遍**全量套件：

```
mini（M3）: Ran 1414 tests … OK (skipped=7)
MBP       : Ran 1415 tests … FAILED (failures=11, errors=11, skipped=16)
```

⇒ **同一次提交（`fd77b30`）、同一份代码** ⇒ 差异只可能来自**机器**。

### 二、先证明这条红**不是我造成的**（回退对照）

MBP 上把工作区回退到 `1ad18ad`（§5.49）再跑：

```
MBP @ 1ad18ad: Ran 1405 tests … FAILED (failures=12, errors=11, skipped=16)
```

⇒ **23 条红是既有的**，§5.50 之后变成 22 条 ⇒ **本波净减 1**。

### 三、拆开：23 条红其实是 **4 个病因**

| # | 病因 | 表现 | 性质 |
|---|---|---|---|
| A | MBP 系统 `python3` = **3.9.6**（无 `tomllib`） | 探针**路由表整层读不到**且**不红** | 探针的缝 |
| B | MBP 的 `python3.12` **无 PyYAML** | 三个探针的 YAML 层整层不可用 | 环境缺口 |
| C | MBP **真的在跑 omlxcd** | 「没给对机 ⇒ 不可判」的断言在真机上不成立 | 测试的缝 |
| D | MBP **无 `pytest`** | 场景卡 17 条断言**在 `unittest discover` 下从来没跑过** | 静默的零覆盖 |

⚠ **D 最危险**：`import pytest` 成功时，`unittest discover` **收集不到** pytest 风格的模块级
`test_*` 函数 ⇒ 那 17 条**一次都没跑过**，而套件照样显示 `OK`。

### 四、根因不是「少装了个包」，是**依赖声明没有声明处**

依赖以前只写在 `.github/workflows/project-check.yml` 里 ⇒ **本机没有任何声明** ⇒
「每台机器自己猜装什么」⇒ mini 装了、MBP 没装 ⇒ 读数分叉。
⚠ 顺带查出 **6 份合同测试从来没出现在 CI 里**（`test_channel_probe` /
`test_home_domain_probe` / `test_infra_node_type` / `test_node_alerts` /
`test_planning_probe` / `test_thermal_guard`）⇒「有合同测试」但**从不起作用**。

### 五、本波做了什么（零批准、零运行时改动）

1. 探针加 `pick_local_python()`：**本机也选带 `tomllib` 的解释器**（候选可注入）⇒ 治 A
2. 两条「没给对机 ⇒ 不可判」的断言**显式注入 socket 路径** ⇒ 治 C
3. `tests/test_scene_card_document.py` 改 `unittest.TestCase` ⇒ 17 条**两种 runner 都真跑**；**pytest 依赖清零** ⇒ 治 D
4. 缺 PyYAML ⇒ **显式 skip 并写明理由**（场景卡 17 条 ＋ 三个探针 18 条，**实测判定**不靠猜）⇒ 治 B
5. 新增 `requirements-dev.txt`（**依赖声明唯一一处**）＋ CI 改成从它装 ⇒ CI 全 unittest、一个依赖
6. **6 份漏接的合同测试接进 CI** ＋ 新增 `tests/test_ci_contract.py`
7. 新增 `tests/test_portability_contract.py`（钉「换台机器是同一个判定」）
8. `test_plan_coverage_probe` 的「声明数补洞」从**只补一个块**改成**通用补法**

### 五之二、第 6 份漏接的测试**一接进 CI 就当场红了**

`test_channel_probe.TestReachabilityTotals.test_dead_entries_counted` 在
**Ubuntu runner 上红**（`statically_dead_count` 期望 1、实得 0），
在 **mini 上绿** ⇒ **它从来没进过 CI，所以没人发现它其实是在测机器**。

根因：`audit_reachability` 读**硬编码的** `/usr/bin:/bin:/usr/sbin:/sbin`
去解析 cron 的裸 `python3` ⇒ **判定依赖这台机器的 `/usr/bin/python3` 是什么版本**
（macOS **3.9.6** ⇒ 判「太老」· Ubuntu **3.12** ⇒ 不判）。

⇒ **修法**：`audit_reachability(..., cron_path=..., launchd_path=...)`
**两个搜索路径都可注入**（**默认值不变 ⇒ 运行时行为零变化、不加退出码**）
⇒ 另加一条**任何机器都能抓住**的断言（钉住「解析到的是注入的那个」）
⇒ 变异 **V62 1/1 被抓住**。

### 五之三、第二轮：接进 CI 之后**又抓出 6 个东西**

| # | 抓出来的东西 | 修法 |
|---|---|---|
| E | `test_channel_probe` **一接进 CI 就红**（mini 绿 / Ubuntu 红）⇒ cron PATH 硬编码 ⇒ 判定依赖本机 `/usr/bin/python3` 版本 | `audit_reachability` 的两个搜索路径**可注入** |
| F | `datetime.fromisoformat` 在 **3.11 前只认 3/6 位小数秒** ⇒ `'...00.5Z'` 在 3.9 上直接 ValueError | 五个探针内联**同一个归一化**（小数秒补到 6 位） |
| G | 测试里直接 `subprocess.run([sys.executable, …])` ⇒ 3.9 上跑不出 TOML 解析 | 测试改走 `PROBE.pick_local_python()` |
| H | fuel 用例**没隔离 `HOME`** ⇒ 读到本机 `~/.claude.json` 的 kos 声明（MBP 上索引有 29682 篇） | 用例**同时隔离 `HOME`** |
| I | 台账门禁 4 条用例**需要台账能被解析** | 加 `@requires_yaml` |
| J | `test_ci_contract` 的标准库名单写死 ⇒ 3.9 上 `asyncio` 被误判成第三方 | 改为**按运行解释器的标准库目录**推导 |

⚠⚠⚠ **顺带抓到一个「静默零」**：归一化函数改到**远端脚本字符串内部**时漏了一行
⇒ 脚本里 `NameError` ⇒ 被 `except Exception: continue` **吞成「这一行不算」**
⇒ 窗口计数变 **0** 而**探针不红** ⇒ **裸 `except` 收紧成 `except (ValueError, TypeError)`**
⇒ **推广规则第九十三版**。

### 六、读数（**全部实测**）

| 项 | 值 |
|---|---|
| mini 全量（3.15） | **1448 项 OK**（skipped=7） |
| **MBP 全量（3.12，未装 PyYAML）** | **1448 项 OK（skipped=47）** ⇒ **0 红** |
| **MBP 全量（系统 3.9，未装 PyYAML）** | **1448 项 OK（skipped=17）** ⇒ **0 红** |
| 变异 | **V55–V62 8/8 全被抓住** |
| `plan_coverage --fail-on-plan-drift` | exit 0 |
| `project_check` | exit 0 |

⇒ ⇒ **skip 计数三处不一样（7 / 47 / 17）正是设计意图**：
**差异摆在明面上，而不是混成一句「OK」。**

⇒ ⇒ **推广规则第九十一版**：**「套件全绿」是机器相关的结论，不是仓库属性** ——
必须写清「在哪台机器、哪个解释器、装了什么依赖下全绿」。
⇒ **推广规则第九十二版**：**「有测试」≠「测试在起作用」** ——
「接进 CI」与「被 runner 收集到」是两件事。

### 七、本批次未做（不声称完成）

未改任何探针的判定逻辑；**未新增门禁、未新增退出码、未新增台账/ADR/bet**。
⚠ MBP 上「装 PyYAML」属**动软件** ⇒ 已列入 `tasks/USER-ACTIONS.md` **#41**，等批准。

## 2026-10-24 凌晨 · §5.53 四个探针**有合同测试、从无变异验证**：305 条断言可以被悄悄废掉

### 一、发现

§5.52 把「每份测试都要接进 CI」钉住了，但**接进 CI ≠ 断言真的在守着**。
本仓约定是「**每个探针配合同测试 ＋ 变异验证 ＋ 接 CI**」—— 三项都要有。
机检「变异验证」这一项的登记：

| 探针 | 合同测试 | 变异验证（改前） |
|---|---|---|
| `memory_layer` / `agent_cell` / `card_records` / `plan_coverage` / `goal_vision` / `planning` / `channel` / `model_gateway` | 78 / 57 / 150 / 153 / 116 / 57 / 39 / 212 | ✅ 有 |
| **`kems_pipeline`** | **40** | ❌ 无 |
| **`home_domain`** | **48** | ❌ 无 |
| **`bot_dispatch`** | **125** | ❌ 无 |
| **`compute_capability`** | **53** | ❌ 无 |
| **`curation_candidates`** | **39** | ❌ 无 |

⇒ **合计 305 条断言**：把探针里那句判据改掉，**合同测试照样绿、CI 照样绿**。

### 二、补变异验证 —— **27 个变异，27/27 全被抓住**

C1–C6 `compute_capability` · B1–B6 `bot_dispatch` · K1–K5 `kems_pipeline` ·
H1–H5 `home_domain` · U1–U5 `curation_candidates`（逐条判据见方案 §5.53 表）。

### 三、⚠⚠ 两个变异第一轮打不中 —— 查出来是**合同测试太弱**

| 变异 | 真因 | 修法 |
|---|---|---|
| **C3**（`NO_PYYAML` 折算成 0） | ② **没人测** —— 「读不到 ≠ 0」只在 `UNREADABLE` 那条路径上被测过，`NO_PYYAML` **一条测试都没有** | 补一条测试：猴补 `PROBE._yaml` ⇒ 断言 `count is None`（不依赖本机装没装 PyYAML） |
| **C5**（单例族也算「族」） | ② **断言太弱** —— 只断言 `assertIn` ⇒ 多出单例族照样绿 | 补强：断言**单例族不许进 `families`** ＋ 每族**至少两个别名** |

⇒ ⇒ **变异验证抓的不是「代码写错了」，抓的是「测试根本没在守这条」** —— 后者**永远不会自己暴露**。

### 四、把「必须登记变异验证」变成机检

`tests/test_agents_md_contracts.py` **规则 6**：每个探针的登记条目必须声明变异验证，
且**不许写「0/0」**（那是「没做」伪装成「做了」）⇒ 少一个探针没声明 ⇒ CI 当场红。
⚠ 归属取「**块内第一个**」探针路径（与 `plan_coverage_probe.block_probe` 同义：
策展条目里**复用了**记忆层探针）。

### 五、读数

| 项 | 值 |
|---|---|
| 新增变异 | **27 个，27/27 全被抓住** |
| 补强/新增合同测试 | **3 条** |
| 合同测试数变化 | `compute_capability_probe` **53 → 54** |
| mini 全量 | **1451 项 OK**（skipped=7） |
| `plan_coverage` / `project_check` | exit 0 / exit 0 |

⇒ ⇒ **推广规则第九十四版**：**「有测试」不等于「测试在守着」** ——
**变异验证是唯一能证明「这条断言真的在守」的机制**。

### 六、本批次未做（不声称完成）

未改任何探针的**判定逻辑**；**未新增门禁、未新增退出码、未新增台账/ADR/bet**。

## 2026-10-24 凌晨 · §5.54 一次**偶发**的 error：根因**未查清**，但第一嫌疑已锁定

### 一、现象

§5.53 合入后第一次在 MBP 上跑全量套件：`Ran 1451 tests … FAILED (errors=1, skipped=47)`
⇒ **一个 error（不是 failure）** ⇒ 是**异常**，不是断言不成立。
⇒ 紧接着又跑 **12 次**（8 + 4 两轮）⇒ **全绿，一次都没复现**。

⇒ ⚠⚠⚠ **诚实标注**：**根因未查清 ⇒ 不写成「已修」**。

### 二、第一嫌疑：`memory_layer_probe.main()` 会读 `~/.claude.json`

探针从 `~/.claude.json` 取 kos / cockpit 的 `KOS_HOME`、`L4_DOCUMENTS_ROOT`
⇒ **MBP 上那台机器真的有**（kos 索引里 **29682 篇**文档）⇒
① §5.52 只给**两处 fuel 用例**加了 `HOME` 隔离，**其余 5 处 `PROBE.main()` 仍在读机器状态**；
② 那个真索引**正被系统写** ⇒ 并发读可能 `database is locked` ⇒ **一个偶发 exception**
⇒ **和断言无关、和代码无关、和机器上的另一个进程有关 ⇒ 最难复现**。

### 三、修法：**整模块隔离 `HOME`**（不是逐个用例）

`tests/test_memory_layer_probe.py` 加 `setUpModule` / `tearDownModule`
⇒ **模块级改写 `HOME`（用完还原）** ⇒ 一处不漏。
并新增 `tests/test_portability_contract.py` 机检：
记忆层测试必须有模块级 `setUpModule` ＋ 改写 `HOME` ＋ 还原，
且**每一处 `PROBE.main([` 都必须落在隔离生效之后**。

⚠⚠⚠ **但这仍不构成「已修」**（没复现过）⇒ 只能说「**移除了已知的机器状态读取面**」。

### 四、读数

| 项 | 值 |
|---|---|
| mini 全量 | **1453 项 OK**（skipped=7） |
| MBP 全量（3.12） | **1451 项 OK**（skipped=47）⇒ 0 红；**其后 12 次连跑全绿** |
| `plan_coverage` / `project_check` | exit 0 / exit 0 |

⇒ ⇒ **推广规则第九十五版**：**「一次偶发」是「还没查清」，不是「偶发」** ——
一次偶发 error 的第一嫌疑永远是「**测试在读机器状态**」；
⇒ 先把机器状态隔离掉；⇒ **记录必须写「未复现、未查清」，不许写「已修」**。

### 五、本批次未做（不声称完成）

未改任何探针的判定逻辑；**未新增门禁、未新增退出码、未新增台账/ADR/bet**。

## 2026-10-24 凌晨 · §5.55 跨机读数对账：**同一路径在两台机器上是两个世界**

### 一、做了什么

对 **10 个探针**在 mini 与 MBP 各跑一次 `--json` ⇒ 展平标量 ⇒ 逐项比
⇒ **10 个探针里 9 个有差异**，**只有 1 个探针出现了真矛盾**。

⚠ 对账脚本是**临时脚本、不入库**（一次性的量具，不是仓库资产）
⇒ **不新增第 14 个探针**（避免动「探针数 13」声明与 §0.1 / §7 / §10）。

### 二、结果总表

| 探针 | 比较项 | **结论类差异** | 列表展开类 | 判读 |
|---|---|---|---|---|
| `card_records_probe` | 6443 | **29** | 100 | 卡片 SSOT **2 行 / 36 行**；**调度器集合零交集** |
| `agent_cell_probe` | 429 | **24** | 363 | mini 采集器报 **UNREADABLE**；MBP 有 **359** |
| `compute_capability_probe` | 763 | **2** | 0 | 两边**同为不可判**，原因不同 |
| `bot_dispatch_probe` | 662 | **2** | 0 | 扫到 **10000** / **8084** 个代码文件；两边都 `NO_CLIENT` |
| `goal_vision_probe` | 4590 | **70** | 4149 | ⚠ **唯一真矛盾** |
| `curation_candidates_probe` | 198 | **31** | 4 | `~/Documents` 是**两份不同的知识库** |
| `channel_probe` | 802 | **23** | 479 | 通道数基线两机不同 ⇒ 跨机不可比 |
| `home_domain_probe` | 66 | **28** | 0 | 家庭域读数 **mini 更全**（**30** 份 / **0** 份） |
| `kems_pipeline_probe` | — | — | — | ⚠ **不可比**（MBP 无 kems 根 ⇒ exit 1 且无 JSON） |
| `memory_layer_probe` | 587 | **225** | 0 | 记忆库存 **38** 组 / **62** 组（**5.7 GB** / **76.4 GB**） |

### 三、唯一的一处真矛盾：采纳率 170.0 的**分子全是假的**

MBP 同一份输出里：`adoption_rate=170.0`、`principal_outcomes=170`，
但 `human_verified=0`、`machine_authored=170`。

⇒ **根因在写方**：`scene-outcome-bridge` 把**自动生成**的 `scene_outcomes`
复制进台账 `Outcome.Human.v1` 命名空间（台账 **170** 条里 **169** 条
`source=scene-outcome-bridge`）；**115 条 `actor='human'` 的署名裁决一条都没进台账**
（按 `(run_id, scene_id)` 配对，交集 **0**）。

⇒ ⇒ **闭环判定的四个条件全部来自面 1（`actor` 字段 = 自述）**，
面 3（自称权威的事件台账）**未参与**闭环判定。

### 四、修法（只报不改判 · 不加退出码）

`goal_vision_probe` 增报：`adoption.human_verified` / `machine_authored` /
`adoption_rate_mixed`（**三态**）/ `outcome_event` ／
`closure.evidence_faces` / `closure.evidence_conflict`。

⚠ 顺带修掉一条更隐蔽的缝：`audit_closure` 原来**写死** `Outcome.Human.v1`，
而 `audit_episodes` 用**源码推导**的事件名 ⇒ 现在两边**共用同一个推导值**。

⇒ 修后 MBP 读数：`adoption_rate=170.0` ＋「通过人做判据的 **0** 条」
＋ `mixed=True`（比率作废）＋ `evidence_conflict=True`。

### 五、三处方法学自我订正

1. ⚠ **「`scanned_files=10000` 像被截断」—— 我错了**：独立复算
   `8587 + 927 + 486 = 10000` ⇒ **恰好 10000**，是巧合。
2. ⚠ **差异条数要先问「差的是结论还是数据量」**：`card_records` 143 → **29**；
   `memory_layer` 338 → **225**（113 条是**下标排序噪声**）。
3. ⚠ **「不可比」≠「相同」**：MBP 的 `kems_pipeline_probe` 是**不可比**，不是「0 差异」。

### 六、读数

| 项 | 值 |
|---|---|
| mini 全量套件 | **1463 项 OK**（skipped=7） |
| `goal_vision` 合同测试 | **126 项**（+10） |
| 新增变异 | **V63–V68 = 6/6 全被抓住**（goal_vision 变异 57 → **63**） |

⇒ ⇒ **推广规则第九十六版**（跨机比较前先确认字段是不是机器作用域的）·
**第九十七版**（同一个数字被两个判据否定时以更严的为准，且必须并排报）·
**第九十八版**（结论成立 ≠ 证据来自哪一面；并排的两个数必须同源）。

### 七、本批次未做（不声称完成）

**未改任何探针的既有判定**（只加报数）；**未新增门禁、未新增退出码、
未新增台账/ADR/bet**。
⚠ **采集器侧**的一条缝（mini 的 `agent_cells.total=0` 与 `state=UNREADABLE` 并排）
**本波只记录、未改** ⇒ 假 0 在采集器不在探针 ⇒ 另起一波。

## 2026-10-24 凌晨 · §5.56 把假绿追到**根**：环 I「闭环成立」的证据，是**测试夹具行**

### 一、起因

§5.55 在 MBP 上发现 `adoption_rate=170.0` 与 `human_verified=0` 同时出现
⇒ 那时只知道**现象**；这一波**追到底**：写方是谁 · 那批行怎么来的 · 谁在替它背书。

### 二、取证链（每步可复算）

1. 面 1 `scene-outcomes.jsonl`：**391** 行；`actor` = `journey-auto-complete` **263** · `human` **115** · `closeout-bridge` **12** · `sh6-e2e` **1**
2. 台账 `Outcome.Human.v1`：**170** 行；`source` = `scene-outcome-bridge` **169** · `post-merge smoke test` **1**；**带 `feedback_id` 的 0 条**
3. 按写方的 `uuid5(scene_id:run_id)` 配对：面 1 ↔ 台账 **匹配 110 / 未匹配 281**
4. 复算每行 `digest`：**391/391 全匹配** ⇒ **都是 recorder 写的**
5. 那 115 条 `human` 的 `run_id`：**85** 条 `run-<数字>`、**30** 条 `val-win-20260923-NN`；`notes` 空 **85**、空 `revision_diff` **97**
6. 写方唯一：`bin/ssot/scene-outcome-recorder.py` —— `OUTCOME_LOG` 是**模块级常量**，只认生产 `ROOT`；台账走 `EventLedgerSurface()`（**可被 `OMO_EVENT_LEDGER_DB` 改**）
7. 调用点：`~/Workspace/tests/test_scene_outcome_episode_bridge.py:169` 用 `actor="human"` + `run_id="run-001"` 调 `record_outcome()`，夹具 `ledger_env` **只**把台账指到 tmp ⇒ **jsonl 落生产、台账落 tmp**

⇒ ⇒⇒ **三个新发现**：① 生产证据面被测试污染（115 条自述「本人裁决」全是测试行）
② 台账只接住 43%，且 **93** 条在台账存在之后仍没写进去（桥写台账不可靠）
③ **jsonl 侧无幂等** ⇒ **391 行只有 313 个唯一对**（**78 行重复**）⇒ 虚增产出。

### 三、仓库自己的复盘早就写过

`.omo/_knowledge/retros/BET-Y2Q4-SH-5.3.md`（2026-09-26）已写明
「recorder mirrors every adjudication」＋「kernel row 可用 `feedback_id` 识别」，
follow-up 1 点名 **`BET-Y2Q4-SH-5.4`: count rows that carry `feedback_id`**。
⇒ **口径早就有，只是闭环那一步没接上** —— 探针的严格判据本已等价于内核落地口径。

### 四、改法（改判据 · 不加退出码 · 不加门禁 · 不加台账/ADR/bet）

- **闭环判据换面**：`adjudicated_by_principal` 改用**权威面**（台账 + 严格判据）；
  ⚠ **读不到 ⇒ fail-closed**（判不成立）
- 新增 `closure.self_asserted` / `evidence_faces` / `established_on`（三态）
- 新增 `adoption.kernel_outcomes` / `mirror_rows` / **`adoption_rate_kernel`**（**本人采纳的真口径**）
- 新增 `closure.scene_to_ledger`（行数 / 唯一对 / 重复 / 匹配 / 未匹配；读不到 ⇒ **不可判**）

⇒ ⚠ **既有判定被改了一处（诚实标注）**：MBP 的 `closure.verdict`
**`ESTABLISHED` → `NOT_ESTABLISHED`** ⇒ **§5.55 引用的「闭环成立」至此订正**。

### 五、读数

| 项 | 值 |
|---|---|
| mini 全量套件 | **1472 项 OK**（skipped=7） |
| `goal_vision` 合同测试 | **135 项**（+9） |
| 新增变异 | **V69–V75 = 7/7 全被抓住**（goal_vision 变异 63 → **70**） |
| MBP（改后） | `verdict=NOT_ESTABLISHED` · `established_on=self_asserted_only` · `kernel=0` · `adoption_rate_kernel=0.0` · 面1→台账 **110/313** |

⇒ ⇒ **推广规则第九十九版**（自述的字段不是证据）·
**第一百版**（读不到 ≠ 成立 · fail-closed）·
**第一百零一版**（测试的写入面必须与生产隔离）。

### 六、本批次未做（不声称完成）

**治本的四件都在另一个仓**（`~/Workspace` 27 条未提交、他人改动）⇒ 需当次批准：
① 改测试隔离（`OUTCOME_LOG` 可注入）② 清理生产文件里 **115** 条污染行（不可逆写）
③ 修「桥写台账丢 93 条」④ 把 `check-episode-pipeline.py` 换成「只数带 `feedback_id` 的行」
（那是复盘点名的 `BET-Y2Q4-SH-5.4` 候选 ⇒ 不该在 work-agent 里代做）。

## 2026-10-24 凌晨 · §5.57 跨机对账**补齐** ＋ 差异的**三类**

### 一、为什么要补

§5.55 只对了 **10 个**探针 ⇒ 仓里声明 **13** 个 ⇒ 漏了
`model_gateway_probe`（模型层）· `plan_coverage_probe`（方案自审）· `planning_probe`（规划层）。
而 **§7 度量表几乎每一行**都引用这三个 ⇒ 漏掉 = 度量表的机器归属没交代。

### 二、补上的三个读数

| 探针 | 比较项 | 结论类差异 | 判读 |
|---|---|---|---|
| `plan_coverage_probe` | **1014** | **0** | ✅ **两机逐项相同** ⇒ 文档契约**不依赖机器** ⇒ 可跨机引用 |
| `planning_probe` | 203 | **16** | ⚠ 入口层 mini `TOO_OLD` / MBP `OK`；台账 **544** / **561** |
| `model_gateway_probe`（offline） | 1175 | **348** | ⚠⚠ **不是「读数不同」，是「各有一半」** |

### 三、差异的**三类**（§5.55 说「机器作用域」太粗）

| 类 | 判据 | 实例 | 纪律 |
|---|---|---|---|
| **① 仓库属性** | 换机同一判定 | `plan_coverage` **1014 项零差异** · 北极星声明一致性 · 闭合标志仪表可用数 | ✅ 可跨机引用 |
| **② 机器作用域** | 两机都测，值不同 | `planning` 16 · `curation` 31 · `memory_layer` 225 · `home_domain` 28 · `card_records` 29 · `agent_cell` 24 · `goal_vision` 70 · `channel` 23 | ⚠ 必须标机器 |
| **③ 互补** | 一机有一机无 | `model_gateway`：**mini 拿密钥侧**（keychain `READ`）**MBP 拿路由侧**（模型可用性/归属/落点） | ⚠⚠ **「不可判」可能是「对面才有」** |

### 四、三条硬事实

1. ⚠⚠⚠ **规划「入口层」在 mini 上是结构性不可达，不是「停更」** ——
   `interpreter_verdict` mini=`TOO_OLD`（`/usr/bin/python3` 3.9.6）· MBP=`OK`（3.13）；
   `age_days` mini=**32.26** / MBP=**0.0** ⇒ 「停更 31 天」**只对 mini 成立**
2. ⚠⚠⚠ **bet 台账两机不是同一份** —— **544**（done 534）vs **561**（done 553）；
   `unserializable` **364** / **382**（两机都崩）
3. ⚠ **§7 有一个已腐的数字** —— 「扫 **9,999** 个代码文件」⇒ 实测 **10,000**
   （§5.55 已独立复算，**恰好 10000**，不是截断）⇒ **已订正 ＋ 标 `measured_from`**

### 五、§7 的处理方式

⇒ **不逐行加「（mini 实测）」**（25 行会变得又长又脆，列数还被机检盯着）
⇒ ⇒ **表下一句口径注 ＋ §5.57 的逐行归属表** ⇒ **不加列、不改行数、不动探针**
⇒ ⇒ **25 行里只有 3 行是仓库属性**，其余 **22 行**引用前都要问「在哪台机器」

### 六、读数

| 项 | 值 |
|---|---|
| 跨机对账覆盖 | **13 / 13 个探针** |
| `plan_coverage` 跨机 | **1014 项零差异** |
| 变更 | **只改 §7/§10/§0.1 三处过期数字 ＋ 加一句口径注** ⇒ 不加列、不改行数、不动探针 |

⇒ ⇒ **推广规则第一百零二版**（跨机差异分三类 · 「不可判」可能是「对面才有」）·
**第一百零三版**（度量表每行要能回答「在哪台机器测的」，**答案写表下面**）·
**第一百零四版**（「停更」≠「从来没跑起来过」）。

### 七、本批次未做（不声称完成）

**未改任何探针、未加门禁/退出码/台账/ADR/bet**；§7 的**数字只订正了一处已腐的**，
其余读数**保持原样并加口径注**（没有为了让两机一致而改任何读数）。

## 2026-10-24 凌晨 · §5.58 给**唯一会被人整页读**的那一页，加一道**测量时刻**的强制机检

### 一、起因

§5.55–§5.57 把 13 个探针跨机对了一遍 ⇒ 结论一句话：**「数字必须标机器」**。
而方案里**唯一会被人整页读**的那一页是 **§0.1「一页底片」**。
⇒ 回头一看：**§0.1 的 10 行里，没有一行写了测量时刻，也几乎没写机器归属。**

| §0.1 那行写的 | 跨机实测 |
|---|---|
| §4.7「入口页停更 **31 天**」 | **mini 结构性不可达**（`TOO_OLD`）／**MBP 是活的**（`OK`，`age_days=0.0`）⇒ 只对 mini 成立 |
| §4.8「产出 **8** → 本人裁决 **0**」 | mini 8／0；**MBP 391／0**（§5.56 已把「闭环成立」订正为「不成立」） |
| §4.1「端到端成功率 98/653 = 15.0%」 | 那是 §5.42 时刻的数；§7 现在是 **14/815 = 1.7%** ⇒ 同一指标两处两个数 |

### 二、改法（只加一道机检 · 不加退出码 · 不动探针接口）

`plan_coverage_probe` 的 §0.1 对账本有三项 ⇒ **加第四项**：
**④ 每个角度行都必须带 `measured_from <日期>`** —— 少一行就判红。
⚠ **判据必须带日期**：只写「measured_from」三个字**等于没写** ⇒ 用正则钉住。

### 三、§0.1 的 10 行逐行补上机器归属 ＋ 测量时刻

模型层量的是 **MBP 的路由表** · Agent mini／MBP 359 · 记忆 **两个世界**（38 组/5.7 GB vs 62 组/76.4 GB）·
算力两机**同为不可判** · bot 扫 **10,000**／**8,084** · 卡片 SSOT **2**／**36** 行 ·
规划入口 **mini 死／MBP 活** ＋ 台账 **544**／**561** · 目标 mini 8／0、MBP 391／0 ·
治理 **跨机 1014 项零差异** · 家庭域 **mini 更全**（30 份／0 份）

⇒ **历史订正一条没删**，只在行首补归属与时刻。

### 四、验证

| 项 | 值 |
|---|---|
| 手工验证 | 去掉 §4.4 那行的 `measured_from` ⇒ `DRIFTED` · `rows_without_measured_from=['4.4']` ✅ |
| `plan_coverage` 合同测试 | **153 → 158**（+5） |
| 新增变异 | **V76–V78 = 3/3 全被抓住**（plan_coverage 变异 98 → **101**） |
| mini 全量套件 | **1477 项 OK**（skipped=7） |
| 门禁 | `plan_coverage --fail-on-plan-drift` **exit 0**（mini + MBP） |

⇒ ⚠⚠ **顺带一个诚实的观察**：新判据一上线，**4 条既有合同测试立刻红了**
（夹具里的角度行没有测量时刻）⇒ ⇒ **这是判据在正确地红，不是回归** ——
⇒ 已把夹具改成**默认就带 `measured_from`**，并另加 5 条专门钉 ④ 的测试。

### 五、新推广规则

**第一百零五版**（「这个数是什么时候测的」必须写在数字旁边 · 测量时刻 ＋ 机器归属两样都要）·
**第一百零六版**（判据里带「必须带什么」时，要连「带得对不对」一起钉）·
**第一百零七版**（新判据上线时，既有测试红了先别当回归 ⇒ 先问「它红得对不对」）。

### 六、本批次未做（不声称完成）

**未改任何探针的读数逻辑**（只加一道 §0.1 对账项）· **未新增退出码** ·
**未改 §7/§10/§2/§6 的任何数字** · **未删任何历史订正** · **未加门禁/台账/ADR/bet**。
⚠ §0.1 里**其余的读数仍是 §5.4x–§5.5x 那一刻的**（只补了归属与时刻，
**没有重新测一遍每个角度**）⇒ **角度行的内容新鲜度**留给下一次跨机对账。

## 2026-10-24 凌晨 · §5.59 把 §0.1 的**内容**也刷新到今天 ＋ 新机检「窗口词必须带窗口定义」

### 一、起因

§5.58 给 §0.1 的 10 行补了**机器归属 ＋ 测量时刻**，但**没重测那些数字本身**
⇒ 一页底片**归属清楚了，内容还是旧的**。这一波用今天的口径重测。

### 二、重测结果

**§4.1 模型（今天 `measured_from 2026-10-24T03:07:31Z`）**：

| 窗口 | 今天 | 原先写的 |
|---|---|---|
| **日历窗**（跨 10-22 与 10-23 两天） | **170 / 1166 = 14.6%** | 「近 24h … 98/653 = 15.0%」 |
| **真滚动 24h**（起点 `2026-10-22T19:07:30Z`） | **72 / 708 = 10.2%** | —— 原行根本没写窗口 |

逐日真相：10-17 **97.8%** · 10-18 **97.9%** · 10-19 **93.9%** · 10-20 **98.9%** ·
10-21 **95.7%** · **10-22 98/626 = 15.7%** · **10-23 13.3%**
⇒ **故障自 10-22 起、已连续两天**；最后一次成功距测量时刻 **4 分钟** ⇒ **「间歇可用」，不是「完全挂死」**。

**可路由层（修后）**：今天 **14/28 = 50.0%**（原行写的是**修前**的 8/28 = 28.6%）
⇒ ⇒⇒ **「假绿」判据又被复现一次**（§5.43 原话「可路由数字会涨，端到端成功率不会动」）：
**可路由 8 → 14（+6），端到端 15.0% → 14.6%（几乎没动）**。
⇒ 落点层 17/33 = 51.5% · 归属 7/4/1 · 名字缺失 3（全死配置）· `config_drift` 3 ⇒ **模型层其余数字今天完全复现**。

**§4.2 Agent**：今天 `reader_cells_total`=**3** · `reader_cells_non_smoke`=**0** ·
冒烟 **3** · roles **2**（全冒烟）· verdict `RUNTIME_ZERO`
⇒ **结论（「真在跑的 agent cell = 0」）不变，但依据变了** ——
原行写的「写方 `cell_states.json` **存在且为空对象**」**已不成立**（现在是存在且有 3 个、全是冒烟）。

### 三、一次**差点误判**的自我订正

⚠⚠⚠ 看到「10-22 → ok=**98**」时我差点判定「10-22 不算差」⇒ **错** ⇒
**98/626 = 15.7%** ⇒ 10-22 正是断点 ⇒ **§5.42 的定位是对的**。
⇒ 病根：**先看了分子、没看分母** ⇒ **推广规则第一百零八版**（一个数字离开分母就没有意义）。

### 四、新机检 ⑤：窗口词必须带窗口定义

⇒ §5.42 立了「两层端到端成功率必须分开报」并点名「老标签『近 24h』指的其实是日历窗」，
可 §0.1 一直写老标签 ⇒ **读者跟 §7 的真滚动窗比 ⇒ 看着矛盾，其实口径不同**。
⇒ **新判据**：§0.1 的角度行里不许出现不带窗口定义的「近 24h」
⇒ **一上线就抓到 §0.1 的现存缺陷** ⇒ **判据在正确地红**。

### 五、一次**等价变异**的现身

⚠⚠⚠ **V81（把 ⑤ 从 verdict 条件里去掉）第一轮「没被抓住」** ——
查实：那行**同时缺 `measured_from`** ⇒ ④ 仍然让它红 ⇒ **它是用错误的原因通过的**。
⇒ 修法：给那行补上 `measured_from` ⇒ 只有 ⑤ 能让它红 ⇒ V81 随即被抓住。
⇒ ⇒ **推广规则第一百零九版**：**测一条新判据时，被测的那行必须只踩那一条判据**。

### 六、读数

| 项 | 值 |
|---|---|
| §0.1 判定 | **CONSISTENT**（每行都写了测量时刻 · **每行都写清了窗口口径**） |
| `plan_coverage` 合同测试 | **158 → 162**（+4） |
| 新增变异 | **V79–V81 = 3/3**（第一轮 2/3 ⇒ 查实等价变异 ⇒ 修夹具后 3/3） |
| mini 全量套件 | **1481 项 OK**（skipped=7） |

### 七、本批次未做（不声称完成）

**未把 §0.1 十行的每个数字都重测一遍** ⇒ **§4.3 / §4.4 / §4.6 / §4.10 的数字仍是 §5.2x–§5.3x 那一刻的**
⇒ **角度行的内容新鲜度只完成了一部分**。
**未改任何探针的读数逻辑**（只加一道 §0.1 对账项）· **未新增退出码** · **未加门禁/台账/ADR/bet**。

## 2026-10-24 下午 · omlxc 路由表三处死引用修复（依 reports/OMLXC-DEAD-REFS-20261024.md §5，用户授权）

### 动作（全部在 MBP）

- 备份：`~/.config/omlxc/config.toml.bak-deadrefs-20261024`（原文件 sha256 前 16 位 `620e3906a028069f`）
- diff 恰 3 处（`ssh mbp diff` 实测）：删 `fallbacks.mythos-fast`（死引用 `qwythos-…-oq8-mtp`，断链 ≥29 天、1090 次 no_candidate 无兜底）· 删 `fallbacks.embed-bge-m3`（死引用 `bge-m3-mlx`）· `presets.chat` `qwen-3.8-27b` → `mythos-fast`（与匿名默认路由一致）
- `launchctl kickstart -k gui/$UID/com.omlxc.daemon` 重启（PID 74768，`--config` 指向新文件）

### 验证 [已验证]

| 项 | 结果 |
|---|---|
| 死引用复扫（fallbacks/presets 对 models） | **0 缺失** |
| `model_gateway_probe --mode offline` route_name_missing | **0 条** |
| daemon `/api/v1/models`（Unix socket GET） | total 28 · **routable 23** · `mythos-fast` 可路由 |
| 真实请求 `POST :8000/v1/chat/completions` model=mythos-fast | **HTTP 200**，正常回包（「I am Qwyth」） |
| `POST :8000/v1/embeddings` model=embedding | **HTTP 200** |
| 请求账落账 | 最新 3 行均 `complete/success=1` |
| err.log | 无新错误（文件不存在，无报错） |

### 未做（不声称完成）

- **未观察 no_candidate 长期趋势**（那是滚动窗口，需后续对比 §5.42 口径读数）
- **未动 mini 侧 config.toml**（同路径两份世界；mini 侧 `request_metrics` 为 0 行、无流量，死引用待其有流量前再裁决）
- **未动 `qwen3.8-27b-splash` 家族登记**（presets.chat 现指向 mythos-fast，splash 系列仍只作落点存在）

## 2026-10-24 傍晚 · omlxc 路由表 4 条死落点摘除（用户授权，选项 2「摘掉」）

### 前提核实（修正自己上一轮的误判）

- mini 两后端**健康**：8 落点 6 可用、探活失败全天仅 13 次（偶发 tailscale ConnectTimeout，下轮即恢复）—— 与 #39 的 pydantic 连续判死（76/h×19 天）不同量级。**调 probe_timeout 无效**。
- 真不可用＝4 个模型「声明了但机器上没有」：`qwen3.5:9b-32k`（mini ollama 实有仅 `qwen3-embedding:8b-q8`/`gpt-oss:20b`/`gemma4:31b-mlx`/`bge-m3:latest`）· `glm-4.7-flash:q4_k_m` · `qllama/bge-reranker-v2-m3:q4_k_m`（MBP ollama 无）· `zai-org/glm-4.6v-flash`（#39 判定真没有）。

### 动作（MBP）

- 备份 `config.toml.bak-deadplacements-20261024`（原 sha256 前 16 `02d4f3fe1de8a119`）。
- 摘 4 条 `[[placements]]` ＋ 4 个无落点门面（`qwen-3.5-9b-flash`/`-pro`/`glm-4.7-flash:q4_k_m`/`qllama/bge-reranker-v2-m3:q4_k_m`）。
- ⚠ **第一版脚本误删了 `ornith-1.5-35b-a3b-splash` 门面**（placements 段在 models 段之前，re.split 边界把门面块带走了）⇒ daemon 起不来（E100 `placement references unknown model`）⇒ 用**官方 loader 预校验**（`omlxc.config.load_config`）抓出、补回门面后重启成功。教训：**改这张表必须过 loader 预校验，不能只验 TOML 语法**。

### 验证 [已验证]

| 项 | 修前 | 修后 |
|---|---|---|
| 模型总数 | 28 | **24**（摘 4 门面） |
| 可路由 | 23 | **22 / 24** |
| 不可路由 | 5 | **2**：`qwen-3.6-35b`（零落点门面，历史遗留）· `zai-org/glm-4.6v-flash`（#39 真没有） |
| daemon | — | PID 48596 · loader 校验 OK |
| 端到端 | — | chat mythos-fast **200** · embeddings **200** |
| mini 落点 | 6/8 | 不变 6/8（引用实有模型的 3 条全部健康） |

### 未做（不声称完成）

- `qwen-3.6-35b`（零落点门面，`avail=None`）与 `zai-org/glm-4.6v-flash`（真没有）**仍不可路由** —— 前者属「门面无落点」另一类问题，后者归 #39 处置（真下载或删门面）。
- mini 后端偶发探活超时（网络抖动）未根治 —— 不判红，非持续态。

## 2026-10-24 晚 · 路由表残留清理完成 —— 21/21 全绿（用户授权「不行就清理」）

### 判定与动作（MBP，每步均过 `omlxc.config.load_config` 预校验）

| 残留 | 判定 | 动作 |
|---|---|---|
| `qwen-3.6-35b` 门面（零落点） | 冗余：实物由 `qwen3.6-35b-a3b-splash` 落点覆盖（`backend_model_id="qwen-3.6-35b"`，omlx-app 实测在供，保留） | 摘门面 |
| `zai-org/glm-4.6v-flash` 门面＋落点 | #39 判定真没有；vision 角色有 `minicpm-v-4.6`/`qwen3-vl-4b` 覆盖 | 摘门面＋落点 |
| `gemma-4-e2b-it-mlx`（本轮新暴露） | 落点指 mini LM Studio 的 `gemma-4-e2b-it-mlx` —— mini 实有仅 `google/gemma-4-12b-qat`/`gemma-4-e4b` ⇒ 又一条死落点；摘后门面零落点 | 摘落点＋门面 |

- 备份链：`config.toml.bak-orphan-facades-20261024` → `.bak-gemma-mini-20261024` → `.bak-gemma-facade-20261024`（三步各留备份）。

### 验证 [已验证]

| 项 | 上一轮 | 本轮 |
|---|---|---|
| 模型 / 可路由 | 24 / 22 | **21 / 21（全绿）** |
| 不可路由 | 2 | **0** |
| daemon | — | PID 90235 · loader OK ×3 |
| 端到端 | — | chat **200** · embeddings **200** |

### 未做（不声称完成）

- mini 后端偶发探活超时（tailscale 抖动）仍未根治 —— 不判红。
- 未复跑 `model_gateway_probe --mode fleet` 的完整分层读数（落点存在性层等的刷新留给并行会话下一轮）。

## 2026-10-26 16:5x · UM870 双 14T 初始化完成（D 阶段关闭）

**第二块盘现身** `[已验证]`：用户机柜重布线后 `sdb` 被识别（与 sda 同款东芝 MG08 14T，各自经 RTL9201 USB 桥）。
**本机无 SATA 控制器的结论维持**（lspci 为空），两块盘都走 USB 盒。

**初始化执行** `[已验证]`（用户拍板：旧 NTFS 数据弃掉、自定义分层）
- 过程波折两段：① PVE 无 `parted` → 换 `sfdisk`；② USB 桥建 GPT 分区报 `Invalid argument`（桥对 GPT 尾部写入的兼容问题）
  → **最终方案：跳过分区表，整盘直接 ext4**（专用数据/备份盘的合法做法，UUID 挂载不受影响）。
- `sda` → **`/mnt/hdd-data`**（13T，冷数据/工作区，NFS 导出 77.0/24，`no_root_squash` 沿用既定安全口径）
- `sdb` → **`/mnt/pve/backup-hdd`**（13T，`pvesm add dir` 只收 `backup`）→ **备份纵深 400G(NVMe) → 13T(HDD)**，
  与 MBP 异机副本构成三点备份。
- 双 UUID 写入 `/etc/fstab`（`nofail`），重启角色不漂移。

**验证** `[已验证]`：宿主双盘写入测试通过；`pvesm status` backup-hdd **active**（13.5T 可用）；
VM 101 NFS 客户端实测：挂载 → 写入 200MB（**14.9 MB/s**，USB 桥+HDD 冷数据正常水平）→ 读取 → 清理卸载。

**使用口径**：`backup-hdd` 收纳 vzdump 长代际（纵深池）；`hdd-data` 为冷数据层（14.9MB/s 不适合热负载）。

## 2026-10-27 10:4x · bot-23 热失控远程缓解 + 13T 备份池投入运行

**bot-23 热失控与缓解** `[已验证]`：空载（load 0.00）下 80→83°C 且不降频（平均 2.96GHz 满频，
hwmon 不暴露风扇转速）→ 远程压 `scaling_max_freq` 至 50%（1.6GHz）→ **温度 82→78/74/78°C**（-4~-8 度）。
定性与建议：其余 bot 空载 47–75°C，此机空载 80+°C 且频满转 = **散热实效（积灰/风扇/硅脂）**，
降频只是止血——**需要停机清灰或送修**；降频限制重启后失效（如需长期限制可加 systemd unit，待用户定）。
`thermal_high_temp` 告警（07:22，81°C）与绝对上限闸（93°C，dry_run）均在正确工作。

**13T 备份池投入运行** `[已验证]`
- 手动 `vzdump 101 → backup-hdd` **成功**（777M zst，"Backup job finished successfully"）。
- 新增第二每日作业 `daily-botpool-hdd`（22:00，keep-last=10，vmid 101,102）→ 备份格局：
  **21:00 staging(400G, 近 3 代, MBP 拉取源) + 22:00 hdd(13T, 长 10 代) + MBP 异机副本 = 三点备份**。
  现有 21:00 作业未动（MBP 拉取链不受影响）。

## 2026-10-28 09:4x · ISO 升级 13.7.0 + bot-06/07/08 预置就绪 + FSWJW WiFi 红线否决

**安装盘升级** `[已验证]`：`preseed/debian-13-netinst.iso` 13.2.0(2025-11-15 构建) → **13.7.0(2026-09-12 构建)**，
阿里云镜像下载 756M（3.2MB/s），SHA512 对官方 SHA512SUMS **校验通过**，`.disk/info` 实读确认版本；
旧版留档 `debian-13.2.0-netinst-20251115.bak.iso`。规范文件名不变（`tasks/BOT-04-05-INSTALL-STEPS.md` 引用不破）。

**bot-06/07/08 预置** `[已验证]`：三份 seed 已从 bot-05 派生（IP 77.26/27/28，hostname bot-06/07/08，
chrony NTP=77.11 继承）——**网关改为 192.168.77.1（CPE）**：B4 撤 MBP NAT 后 77.2 已死，新 bot 出网走 CPE 与 VM 一致；
**root 口令 per-bot 独立重新生成**（三台互不相同，已交付用户存入密码管理器；旧共享口令未带入）。
安装步骤卡 `tasks/BOT-06-07-08-INSTALL-STEPS.md` 已建（含 U 盘 GRUB/ESP 更新清单——现有 U 盘菜单是 bot-02~05，装机前必须重烧）。
`~/.ssh/config` 已加 bot-06/07/08 条目。`ops_config.json bots_fleet` 待装机验收后追加（避免幽灵节点告警）。

**FSWJW WiFi 作实验网入口：红线否决** `[已验证]`
- 用户提议接入单位 WiFi（自称未连内网）作新入口。实测：连入 FSWJW（en0 拿到 192.168.47.96/21，gw 40.254）后——
  ① **从 WiFi 侧 ping 通单位有线网关 192.168.17.254**；② traceroute 第一跳 `192.168.17.254`、
  第三四跳 `10.216.x`/`10.117.x` **单位内网段**——该 WiFi 流量全程穿单位内网出互联网。
- 结论：FSWJW 是**单位内网的无线接入面**，非独立宽带。作实验网入口 = 实验网流量全程过单位内网，
  红线（实验网→单位内网跨域）**严重不合格**。否决。en0 已关闭恢复原状。
- 佐证：40.x 段（网关 40.254）与 17.x 有线段互不可达——WiFi 与有线至少是两个网段，但路由层 WiFi 侧仍以 17.254 为第一跳。

**CPE 下行故障定案 + 处置** `[已验证]`
- 昨日下行逐步劣化（1.3Mbps → 大流量归零），今日**重启 CPE 后仍未恢复**（下行 0.00，上行 13.4Mbps 正常）。
- 排除项：套餐额度（用户确认余 1TB）、运营商（电信/联通两个 attachment 同症状）、信号（-84dBm 良好）。
- 结论：**CPE 下行通道硬件/固件级故障嫌疑**（上行链正常、下行单独死）。已重启一次无效——
  待观察/复插天线/联系商家。随身 WiFi 定位维持"应急出口"，主力出口需求需另行解决。
- 有趣副作用：CPE ESIM 多网切换实测在岗（电信→联通自动漫游，出口 IP 117.61→221.216 变换）。

## 2026-10-28 11:5x · bot-06 WoL 实测定案（S3 可用 / S5 Apple 固件限制）+ 睡眠脚本扩容

**bot-06（新购 Intel mini）WoL 双路径实测** `[已验证]`
- **S5（poweroff 关机）→ 魔术包：❌ 失败**（3 发魔术包 60 秒无响应）。排除项：tg3 网卡 `wakeup=enabled` ✓、
  ethtool `Wake-on: g` 本来就已武装 ✓（部署静态 ethtool 后读回确认）→ **Apple 固件在 S5 不给网卡待机供电，
  且 Apple 固件无 BIOS 设置界面**（用户按 F2/Del 只会进 GRUB——实测）→ **无开关可改，S5 唤醒在这批机器上不可用**。
- **S3（挂起）→ 魔术包：✅ 秒醒**。`systemctl suspend -i` → 离线 → 魔术包 ×3 → 立即响应，
  `uptime -s` 挂起前后一致（boot 时间连续 = 真挂起唤醒，非重启）。
- **运维姿势定案**：这批 mini 的"关机"一律用 **挂起（bot_sleep.sh）代替 poweroff**——挂起态随时魔术包拉起；
  真断电（拔电/跳闸）才需要现场按电源。
- 交付：`bot_sleep.sh` 别名表扩容（bot-06/07/08）；`ethtool` 静态二进制部署至 bot-06 `/usr/local/sbin/`（UM870 拷贝，
  CPE 断网期间的离线安装）；`wol-arm.service` 开机自动武装已启用。

**附：排障记录** `bot_sleep.sh bot-06` 首跑报"未知别名"= 别名表只认 01~05（已扩容）；S5 测试时 ethtool 推送
因机器已关机失败（顺序错误：应先部署再关机，本轮已修正顺序）。

## 2026-10-29 09:3x · bot-07/08 验收登记完成（物理关机为用户管理态）

**bot-07 (77.27)** `[已验证]`：SSH 密钥 ✓、Debian 13.7.0 trixie / kernel 6.12.107、4C/15Gi/221G、
machine-id `85d162b1183047dea58f9ea03fbdf02a`；手动 init 完成（identity/阿里源/journald/待补清单标记）；
ops_config 注册 ✓、引擎纳管 ✓（13:27 快照在线 53°C）。
**bot-08 (77.28)** `[已验证]`：同上流程，4C/15Gi/207G、machine-id `25e8c3e7ed464fdfaf435b64a3fd6daa`、
ops_config 注册 ✓。
当前两台物理关机（用户机柜管理），通电即达在线；**遗留唯一待办 = /etc/bot-init-pending 清单**
（chrony/unattended-upgrades/apt upgrade，依赖 CPE 下行修复）。
**WoL 口径补充（07/08）**：ethtool 武装未部署（机器关机窗口错过）——S3 挂起唤醒不依赖它
（bot-01 无武装亦验证通过），下次通电后补验一轮 S3 唤醒即可。

## 2026-10-29 10:0x · bot-07 S3 唤醒实测失败（单机差异）+ bot-06 口令对齐

- **bot-07 (77.27)** `[已验证]`：S3 挂起后魔术包**两轮均无响应**（60 秒窗口 + 二轮 20 秒）——
  同批次 bot-06 同操作**秒醒**，**单机差异**。ethtool `Wake-on: g` 武装已确认在挂起前生效，排除武装缺失。
- 运维口径修订：**bot-07 不使用挂起**（保持运行或真关机，需要时现场按键）；bot-01/06 可用挂起+魔术包。
- **bot-06 口令对齐** `[已验证]`：装机时（11:0x）seed 尚为继承口令（BpM1DkNW…），per-bot 轮换（12:0x）
  晚于装机 → 已装系统与 seed/密码文件不一致。已 `chpasswd` 对齐为 `LLdBGV…`（与 seed/.secrets 一致），
  密钥登录验证不受影响。
- bot-08：ethtool 已部署+武装 ✓、`wol-arm.service` active ✓；S3 唤醒待其下次挂起时补验。
- **提醒**：新三台 seed/密码文件现在与已装系统**一致**（06 已对齐；07/08 装机时即为轮换后口令）。

## 2026-10-29 10:1x · bot-08 S3 唤醒验证通过（三台矩阵测完整）+ bot-07 二轮复测确认故障

- **bot-08 (77.28)** `[已验证]`：S3 挂起 → 魔术包 ×3 → **立即响应**，`uptime -s` 挂起前后一致
  （boot 10-28 16:02:28 连续 = 真挂起唤醒非重启）。MAC 实测 `68:5b:35:bf:0f:b5`。
- **bot-07 S3 唤醒故障二轮确认** `[已验证]`：全新 boot 状态下重测（wol-arm active、`Wake-on: g` 武装确认），
  挂起后魔术包 ×3 → **60 秒无响应**；二轮魔术包 → 仍无响应。同批 bot-06 秒醒 → **单机硬件/固件差异坐实**。
- **运维口径最终版**：**bot-06/08 可用挂起+魔术包**；**bot-07 不使用挂起**（保持运行或真关机）；
  全部 mini 的 S5 魔术包开机不可用（Apple 固件）——真断电需现场按电源。

## 2026-10-29 10:4x · WoL 矩阵最终修正（bot-07 唤醒慢但可用）

- **bot-07 S3 唤醒修正** `[已验证]`：二轮魔术包后机器**确实唤醒了**（延迟 60-90 秒+才回网络，
  bot-06 是秒级）——**之前判定"单机故障"过严，修正为"响应慢"**。三台 S3 挂起唤醒**全部可用** ✅。
- 运维口径最终版：**全部 mini 的"关机" = 挂起（bot_sleep.sh）**；唤醒统一 `bot_wake.sh <MAC> <IP>`
  （bot-07 需等待 90 秒+再判失败）；真断电（拔电）才需要现场按键。
- **bot-06/08 的"上线又掉"现象解释**：挂起态（灯亮但 ping 不通）——魔术包一发就回，非故障。
- ethtool 静态二进制已部署至 bot-06/07/28 三台（`/usr/local/sbin/ethtool`，来源 UM870 同版本），
  `wol-arm.service` 三台均已 active（开机自动武装 `wol g`）。

## 2026-10-29 · compute-i9-01 Integration 目标订正

- `[已核验]` 用户目标要求：rootless 容器、OMO TaskEnvelope/Claim/Lease/Runtime Adapter/Harness、单一任务控制面、首批 Worker ≤2、不得旁路派工或持久任务库。
- `[已核验]` 现有 `services/lb-worker/worker.service` 为 root + systemd 裸服务；现有 `app.py` 虽包含部分 lease/并发守卫，但不是 OMO 原生 Runtime backend，不能直接作为最终接入。
- `[HOLD]` 撤销本轮临时生成的 i9 首启脚本/安装步骤卡；不执行重装、清盘、写盘、网络或 OMO 原生状态动作。
- `[待核实]` 下一步必须在 OMO 原生仓确认正式 Runtime backend、TaskEnvelope 扩展点、Claim/Lease 接线、rootless/container 能力、Harness 入口及批准源 SHA；完成前不进入 Phase 2。

## 2026-10-29 晚 · compute-i9-01 USB 重制与装机准备（用户授权后）

- **授权记录** `[用户陈述]`：用户明确授权"全面落地、做 U 盘、抹目标机装 Ubuntu、加快进度"；并经选项确认：①擦除 disk4（DataTraveler 248GB）制作启动盘 ②目标机抹除 Windows 装 Ubuntu。本条只覆盖 USB/装机准备；OMO 原生 Runtime 接入（Phase 2/3）仍按 BET-Y2Q4-T10-278 门禁逐批进行。
- **U 盘首次写入** `[已验证]`：dd 1,166,827,520 B 至 /dev/rdisk4 成功、eject 正常——但源 ISO 本身残缺（见下），导致目标机 BIOS 不枚举启动项。
- **"启动菜单无 U 盘"根因** `[已验证]`：`~/Downloads/ubuntu-24.04.5-live-server-amd64.iso` 为残缺下载——实测 1,166,827,520 B / 官方 4,080,486,400 B（≈28%），sha256 `92dbfc3a…` ≠ 官方 `97f3d7ff…`。镜像自带 GPT 声明 part1≈4.1GB，dd 只写入前段 ⇒ 备份 GPT 与 ESP 内容缺失 ⇒ 目标机固件判定盘无效。**U 盘制作流程本身无误，错在源文件。**
- **ISO 修复** `[已验证]`：8 分段（510,060,800 B/段）× tuna/ustc/bfsu 并行下载 + 断点补齐（part4/part7 首轮整段失败，二轮循环补齐），合成后 sha256 = **`97f3d7ffb032c3eb3b23d2c8be9cc76e60c2c1f2c0146ba5ba9fe01cafae0fd8`**（与 releases SHA256SUMS 一致），大小 4,080,486,400 B，已替换坏文件并清理分段。
- **新增 `scripts/write_ubuntu_usb.sh`**：SHA256 硬闸（不匹配拒绝写盘）＋ 目标盘强识别（只认外置可移除 DataTraveler 3.0，识别 0/多块拒绝）＋ 交互确认 ＋ dd ＋ sync ＋ eject；`bash -n` 通过。
- **新增 `scripts/compute-i9-init.sh`**（目标机 Ubuntu 24.04 上执行）：改编自 bot-init.sh，沿用 `/etc/bot-identity` 身份约定、chrony(77.11+aliyun)、journald 300M 生效值校验、仅密钥 SSH（root+普通用户双通道）、可选 netplan 静态 IP（`--ip/--gw/--dns`）与 `--fresh-identity`；`bash -n` 通过。
- **通道核验** `[已验证]`：MBP（`ssh mbp`）可达，um870 公钥已取出（`local-brain-um870`）；本机 clash 为全局接管（`--noproxy` 无直连出口，国内镜像一律走代理）。
- **待人工（晨间清单见会话输出）**：sudo 重写 U 盘 → i9 现场装机（选内置 GW3500 512GB 整盘，勾 OpenSSH）→ 经 MBP 中转执行 compute-i9-init.sh → 回填指纹至台账。

## 2026-11-02 · compute-i9-01 节点首次交付（Ubuntu 24.04.5 装机 + 初始化）

- **装机** `[已验证]`：Ubuntu Server 24.04.5 装入 nvme0n1（Great Wall 512GB），IP `192.168.77.109`（DHCP），OpenSSH 就绪。安装 U 盘为 DataTraveler（完整版 ISO，sha256 官方一致）。
- **初始化** `[已验证]`：`compute-i9-init.sh` 执行成功。指纹：machine_id `15d58730b9484993ab3e2df17dc53ce2` · kernel `6.8.0-147-generic` · CPU i9-14900HX 32 线程 · mem 31Gi · os Ubuntu 24.04.5 · identity `role=pending`（待主调度分配）· ssh `permitrootlogin without-password` · root+ops 双通道 um870 公钥。
- **密码轮换** `[已验证]`：安装期密码（曾出现在会话记录）已作废，新密码存本机 `.secrets/compute-i9-01-ops-password`（600）。
- **磁盘修正** `[已验证]`：subiquity 默认只给 100G LV——已 `lvextend -l +100%FREE` + `resize2fs` 在线扩容，`/` 现 466G（free 436G）。
- **启动项清理** `[已验证]`：删除固件中失效的 Windows Boot Manager 条目；BootOrder 仅剩 Ubuntu(nvme) + USB；**安装 U 盘仍插在 i9 上（sda），拔除不影响启动**，"writable" 227G 分区为安装器持久化分区，属正常。
- **待办**：① fleet 登记（`config/assets.json` / `machine-anchors.json` 归属 BET-Y2Q4-T10-278 写面，待认领后入账）② U 盘拔除 ③ 密码建议用户自管后再次轮换。

## 2026-11-02 下午 · compute-i9-01 fleet 入账 + lb-worker 部署（用户授权"全面推进"）

- **身份链闭环** `[已验证]`：ARP 复核 `.109 = 00:e0:4c:b5:03:41` 与 2026-10-28 登记一致 ⇒ 同一物理机；锚点 identity 从 `netbios_name=HX-C512`（随重装失效）升格为 `machine_id=15d58730b9484993ab3e2df17dc53ce2`。
- **fleet 入账** `[已验证]`：`config/assets.json` + `config/machine-anchors.json` 原地升格旧条目 `i9-14900`（Windows 时代 UNKNOWN → Ubuntu 已验证事实）。**asset_id 保持 `i9-14900`**（`fleet_observe.py::ASSET_IDS` 代码天花板硬编码，注释明令不许靠改数据扩宽），`fleet_name/hostname = compute-i9-01`（锚点表职责即此映射）。授权字段按校验器契约回保守值：`control/billing/backup=UNKNOWN`、`collection_policy=skip_pending_authorization`——开 `read_system_facts` 采集需改 SSH_ALLOWLIST 代码白名单，**单独走授权**。校验：`fleet_observe.py --check-registry` → `REGISTRY_OK: 27 assets`；逐位对比确认 HEAD 前 23 条未动（bot-06/07/08 与 i9 为此前未提交工作区改动，非本次引入）。
- **lb-worker 部署** `[已验证]`：`/opt/lb-worker/app.py`（repo 版）+ systemd unit（`CPUQuota=800% / MemoryMax=8G / TasksMax=400`，对齐"8 并发/8G"规划）；HMAC 鉴权开启（`LB_GUARD_AUTH=1`，secret 于 `/etc/lb-worker/auth-key` 600，对端 `.secrets/worker-token-109` 600）。**与 bot 池现状的差异**：bot 池 worker 均为 inactive，i9 为 active（`systemctl is-active` = active）。
- **守卫链验证** `[已验证]`：`/health` → `ok=true, worker_id=compute-i9-01, protocol=lb-task/0.1, guards.auth=true`；`POST /jobs` 无签名 → **401**；错误签名 → **401**；正确 HMAC 签名 + `data_class=unit-restricted` → **400 协议边界拒绝**（"unit-restricted (protocol boundary rejection)"）——单位数据不进执行池的红线在 i9 上实测有效。
- **派工注册** `[已验证]`：`ops_config.json bots_fleet` 增 `compute-i9-01`（24C/32G/Ubuntu 24.04，role=idle，type=bot）⇒ 执行池 8 台。**诚实话**：`daily_jobs.sh` 派工目标仍硬编码 101/102 两台 VM——i9 现为"已注册未派工"容量，改派工面是另一个决定，未动。
- **项目检查** `[已验证]`：`project_check.py` → `PROJECT_CHECK_PASSED`（含 fleet registry validation）。

## 2026-11-02 傍晚 · compute-i9-01 守卫全量化 + 端到端派工验证

- **守卫全量化** `[已验证]`：i9 worker 增加 `LB_GUARD_LEASE=1`（state sqlite 默认路径）+ `LB_GUARD_CONCURRENCY=1` + `LB_MAX_CONCURRENCY=8` + `LB_QUEUE_MAX=16`；`/health` 实测 `auth/lease/concurrency=true, max_concurrency=8`。DOMAIN/TARGET/PERSIST/CANCEL 守卫**未开**（fleet 内无活体生产参考配置，语义风险大于收益，留 Phase 2）。
- **端到端冒烟** `[已验证]`：HMAC 签名 + 弱口径租约（`lease_id` + 未来 `lease_expires_at`）派工 `print(6*7)` → `status=running` → 轮询 **`succeeded, exit=0, stdout=42`**。全链（签名→租约→data_class→执行→结果回读）在 i9 上闭环。
- **租约口径备忘**：未配 `LB_LEASE_FILE` 时为弱口径（任何未过期 lease_id 可用）；ops-engine 接管签发后切强口径（文件只认登记 id）。
- **CPU governor** `[已验证]`：`powersave → performance`，`cpu-performance.service`（oneshot）开机固化。
- **重要发现（订正 11-01 误测）**：VM 101/102 worker 实为 **active + enabled**（unit 名 `worker.service`，FastAPI 0.2.1，X-Token 鉴权，`/health {"ok":true}`）——11-01 "UNREACHABLE" 是开机窗口期误测，派工链未断。**fleet 存在两代 worker 实现**：VM=FastAPI/X-Token（生产派工在用）、i9=repo 新版 stdlib/HMAC（P1 守卫）。协议不兼容 ⇒ **i9 接入 daily_jobs 需协议统一**（X-Token vs HMAC），归 BET-278 Phase 2 / lb-task 协议演进，不在本轮动。
- **本轮未做（边界）**：daily_jobs 派工面未动；SSH_ALLOWLIST 采集授权未开；DOMAIN/TARGET/PERSIST/CANCEL 守卫未开——三项均为独立授权/Phase 2 决定。
||||||| 060f289
## 2026-10-29 上午 · 卡片链首个完整调度日全绿 ＋ 环 I 裁决链机器侧就绪

### 卡片系统（#18/#20 改造后的第一个自动运行日）[已验证]

| 环节 | 今晨读数 |
|---|---|
| 05:20 发布侧 generate | 视图 **398** 卡（昨 396 → 今晨 +2 新卡同步） |
| 05:30 孤儿清理 | **孤儿 0**（视图与 SSOT 一致） |
| 05:50 创建侧 mof-enforce | 造 2 张 DEBT 卡（幂等去重正常） |
| SSOT | 398 行 · **auto 回执 4 条**（#20 回执改造在**生产生效**：`changed_by` 署名落库） |

- kems 三条（04:35/45/50）同晨正常（R1-R8 全评估）。
- 昨晨 cards 未跑已定案：cron 装于 10-28 06:29，**今晨才是首个调度日，一次通过**。

### 环 I 裁决链（#27 机器侧）[已验证]

- cockpit dashboard 起于 **8091**（8090 被 magpie-webdav rclone 占用）；`PERSONAL_SIGNAL_DIR` 已配 `~/Documents/@驾驶舱/SIGNALS`
- 三道坑排掉：端口冲突 / env 注入 / **item-id 是 base64 相对路径**（CLI help 一行小字）
- **episode_127ae8669c70 已创建**（真实素材：morning-briefing 层违规卡），Pending confirmation
- **剩 ③confirm ④draft ⑤feedback 三步只能用户本人走**（裁决人证）—— 已记 todo 待用户执行

## 2026-11-06 上午 · 绿联 DH4300PLUS 接入单位域（存储中心起步）+ um870 备份池迁移

- **新设备登记** `[已验证]`：单位实验网新装**绿联 DH4300PLUS**（UGOS Pro · Debian 12 容器化 · 8 核 · 7 GiB · eMMC 29.2G）· `192.168.77.102` · MAC `6c:1f:f7:ae:44:d0` · host key ED25519 `SHA256:ZfOBgyFC1q1hBZldWEeGPo/DtMFP6TR/yv8T3kHWOsw` · **4 盘位（已用 2）+ 1×M.2 NVMe 槽（空）** · **网络 1000 Mbps（1GbE 单口）**。身份用 UGOS 的 `/etc/machine-id`（`267b3dd4…`，NAS 无 IOPlatformUUID）。
- **盘况** `[已验证]`：`sda`+`sdb` = WD40EFRX-68WT0N0 4TB 红盘 ×2 → **RAID1** → btrfs 卷 3.6T（**已用仅 1.3G** ⇒ 此刻是换 RAID 级别的最佳窗口）· `sdc`/`sdd` = **12.7TB ×2 经 RTL9201 USB 桥**（外接 ⇒ **不能进 RAID 池** ⇒ 只能各自独立卷、**互为镜像不可得**）· 其中 `sdd` 载 **11G vzdump 历史备份**（2026-10-27→11-05，来自 um870 的 `backup-hdd`）⇒ **数据没丢**。
- **登记口径** `[已验证]`：`config/assets.json` 增 `ugnas-unit`（**单位域 ⇒ 登记而不观测**：规格字段留空 · `allowed_actions` 空 · `control/billing/backup` 保持 UNKNOWN · **端点与凭据不进注册表**（契约禁止）⇒ 实测事实落在单位域台账 + 锚点表）· `config/machine-anchors.json` 增同名锚点（身份＝machine_id）· `scripts/ops_engine/config/ops_config.json` 增 `type: infra / role: storage` 条目（**不占派工容量**）· `fleet_observe.py` 的 `ASSET_IDS` 同步（**不进 SSH_ALLOWLIST** ⇒ 采集器对它零连接）。
- **声明面按实物订正** `[已验证]`：资产 27→28 · 锚点 15→16 · 单位域族 12→13 · ops 节点 12→13 · 规格为空 2→3（DOC-LAYERS + 方案文档 §4.4/§7 + 各处行文声明 + 〔机检〕声明）；两份文档的 anchored 面均 **INTACT**。
- **um870 备份纵深池从系统盘迁走（真事故，已修）** `[已验证]`：两块 SATA 盘搬去 NAS 后，`backup-hdd`（`dir` 类型）**没有变红**，悄悄落在 **94G 的 `pve-root`** 上（已用 17G）⇒ 按每天 101+102 两份 ≈ 2.4G 算 ⇒ **约 30 天写满系统盘**。修法：新建 `/mnt/pve/backup-staging/hdd`（在独立 393G `pve-backup--staging` 卷上）→ `cp -a` 搬运历史（字节数两边一致）→ 改 `storage.cfg` 路径（备份 `storage.cfg.pre-move-20261106-112856`）→ 删旧目录。**结果**：系统盘 17G→6.6G（空闲 73G→83G）· 20 个 dump 完整保留 · `vzdump 102 --storage backup-hdd` 实跑 21 秒成功。
- **⚠ 13T 纵深尚未恢复** `[已验证]`：真正的纵深要等 **NAS 开 NFS 导出 bulk-14t（~12.7T）** 后再把 `backup-hdd` 指过去。
- **um870 扩内存条退货** `[已验证]`：新条有问题已退货 ⇒ 内存退回 **29 GiB** ⇒ 「64G 扩 VM」的前提消失 ⇒ **结论：不加新 VM**（内存只剩 ~9G 未分配 · CPU 8 核已超配 10 vCPU · 存储反而不紧：vm-fast 1.86T 用 0.36%）⇒ 要算力走 i9-14900（32G/32T，已在跑）与 unit-studio（M5 Max 64G，已到货但推理栈未部署）。
- **um870 那块 1TB 机械盘的来历** `[已验证]`：它是**家里小米 NAS 的盘**（GPT+exfat · 内容仅 13M macOS 元数据 · 绿联 USB-SATA 桥）⇒ 插到 um870 后**未挂载**、PVE 没用它；家里 NAS 拔盘后**仍存活**（80/443/5000 通）。⇒ 两边的盘是「互换」的。
- **失联根因订正** `[已验证]`：此前写的「静态地址随硬件变更失效」**是错的** —— um870 恢复上电后 `.10` 立刻就通 ⇒ 那次只是**换内存期间没上电/没接线**。

## 2026-11-02 晚 · 全面优化收口（PR 合并 / 声明面对账 / dotfiles 同步 / Mac Studio 发现）

- **PR 全部落库** `[已验证]`：omostation#5010 MERGED（BET-Y2Q4-T10-279 spec 绑定 · **撞号订正：T10-278 已被 main 侧「同机双根决策」占用，重取 T10-279**，spec digest 同步）；work-agent#205 MERGED（compute-i9-01 交付全量回执 + 前会话遗留 8 文件入库）。
- **CI 修复链（声明面对账七层）** `[已验证]`：每次 push 揭示下一层合同，逐层对齐——① fleet registry（asset_id 回退代码天花板 `i9-14900`、control/policy 回保守值）② §5.152 底片（§4.5 声明 8 须在同行读数列可寻：`7→8` 最小改写，读数列 416≤420）③ mutation harness s586/S13 锚点同步 ④ model_gateway 锚点计数 14→15 ⑤ compute_capability 真仓 27/12/15 ⑥ declared_count 六失败（DOC-LAYERS 锚点 14→15、资产 26→27、work_lab 11→12、ops 节点 11→12、单位域十二项、历史句「anchors ＝ 14」破形）⑦ pinning 期望 (15,27,3,12,21,12)。**最终 `PROJECT_CHECK_PASSED` + 本地全量 4045 测试仅余 2 失败**（node_alerts ×2——本机 `~/.localbrain-bot-expected-offline` owner 裁决名单泄漏进单测夹具，CI 无此文件不受影响；§5.54 hermetic 欠账另立）。
- **两机实测进声明** `[已验证]`：§4.4 五元组 @mbp 27/12/15/16/**24**、@Mac-mini 27/12/15/16/**22**（mini 侧经 `ssh mini python3.13 compute_capability_probe --json` 实测；omlxcd 表 mini 2 / MBP 4 是两机差集来源）。
- **重复锚点清除** `[已验证]`：bot-06/07/08 的旧 `intel-mini-06/07/08` 锚点与 `bot-XX` 锚点为同一物理身份（7b500810… 等），删除三份旧条目（anchors 18→15），`bot-XX` 条目以 `asset_id=intel-mini-XX` 保持资产链。
- **dotfiles 同步** `[已验证]`：体系已成熟（per-host `dot/hosts/{Mac-mini,macbook-pro-brew}` + MBP↔mini bare 互推 + `sync-drift.py check` 守卫 launchd）。本轮：合并 mini 工作树未推提交 a7bc0f1/2782736（.omc ignore + magpie agy wrapper）→ drift OK；iTerm2 DynamicProfiles（ssh-fleet.json/studio.json）入管 `dot/shared/iterm2-dynamic/` 软链生效，e778bec 已推 mini。
- **Mac Studio（单位，.110）发现** `[已验证]`：UP、SSH 22 开放、VNC 5900 开放、MAC `bc:89:c1:d8:b6:83`；um870 公钥未授权（xiamingxing/ops/admin 三用户名 BatchMode 均拒）。**等 owner 提供管理员用户名后 ssh-copy-id 接管**。
- **边界（未做）**：daily_jobs 派工面未动（X-Token vs HMAC 协议统一归 Phase 2）；SSH_ALLOWLIST 采集授权未开；node_alerts 测试 hermetic 化未做；新主机 dotfiles host 条目（unit i9 / unit Studio）等接入后建。

## 2026-11-06 上午 · um870（exec-host-01）计划性关机，为扩内存

- **用户指令** `[已验证]`：用户要求「关一下 um870」，用于**扩展内存**（非故障处置）。
- **关机前状态** `[已验证]`（`ssh um870` 实测）：宿主 `exec-host-01` · up 1 天 17:04 · **内存 29 GiB 总量 / 4 used / 24 available** · load 0.00；VM **101 vm-code-01 running（12288 MB）**、**102 vm-browser-01 running（8192 MB）**；`pvesh get /cluster/backup` 显示每日备份 `daily-botpool`（vmid 101,102，21:00）与 `daily-botpool-hdd`（22:00），**关机时无备份进程在跑**。
- **在途任务核查** `[已验证]`：MBP 侧 `~/Results/localbrain/2026-11-06/` 三份回执（`fx.json` / `weather.json` / `102-browser-check.json`）**时间戳均为 08:00** ⇒ 08:00 的每日派工已完成，无在途任务被打断。
- **执行动作** `[已验证]`：`ssh um870 'shutdown -h now'`（先 echo + sleep 5 提示）⇒ **15 秒内 SSH 不可达**；两个 worker 的 `:8080/health` 同时 **000**；`ping 192.168.77.10` **100% 丢包** ⇒ 宿主已下电，VM 随之停止。
- **影响面（关机期间）**：① 单位实验网的两个执行节点（worker 101/102）不可用 ⇒ MBP 的 `daily_jobs.sh` 派工会失败，直到宿主重新上电并 `qm start 101 102`；② **每日 21:00 的 `daily-botpool` 备份会错过一轮**（`keep-last 3` 保留策略下最多少一份）；③ PVE Web UI（:8006）随宿主不可达。
- **恢复步骤（扩完内存后）**：物理上电 → 等 PVE 自启（SSH 约 1–2 分钟）→ `qm start 101 && qm start 102` → 复核 `curl http://192.168.77.11:8080/health` 与 `.12:8080/health` 返回 200 → 确认 `pvesh get /cluster/backup` 的 next-run 已顺延到下一档。

## 2026-11-06 上午 · um870 扩内存 → 备份纵深池物理迁移 → 绿联 NAS 存储中心（进行中）

- **um870 扩内存并关机** `[已验证]`：用户指令关机扩内存 ⇒ `ssh um870 'shutdown -h now'` ⇒ 15 秒内 SSH 不可达、两个 worker `:8080` 同时 000、ping 100% 丢包 ⇒ 关机前确认过当日 08:00 派工已完成、无在途任务、无备份在跑（详见本文件上一条记录）。
- **⚠ 扩容后 um870 失联** `[已验证]`：开机后**没有拿到任何地址** —— 192.168.77.0/24 全段无一台开 8006(PVE UI)；`.10` 的 22/8006 全不通；从 bot-06 / compute-i9-01 读 ARP 表也**无 um870 条目** ⇒ ⚠ **2026-11-06 订正（上一条的根因判断是错的）**：um870 恢复上电后 **`.10` 立刻就通**（ping + 22）⇒ ⇒ **静态地址配置本身没问题**（`/etc/network/interfaces` 里 `iface vmbr0 inet static / address 192.168.77.10/24` 一直是正确的）⇒ ⇒ **当时的失联只是「机器在换内存期间没上电/没接线」**，**不是**网卡名变化、也不是租约漂移 ⇒ ⇒ **原先写的「静态地址随硬件变更失效 ⇒ 改 DHCP + 路由器保留」这条结论不成立**（那条做法本身无害、仍值得做，但**它不是本次事故的根因**，不要拿它当已验证的结论引用）。**待用户提供控制台 `ip -br a` / `ip -br link` / `cat /etc/network/interfaces`**。长期修法：**改 DHCP + 路由器做保留**（本次事故的根因类别）。
- **备份纵深池的物理位置变了** `[已验证]`：用户把 um870 上那块 **12.7TB** 盘拔下来插进了单位新装的**绿联 NAS**。⚠ **那块盘不是「无关紧要」** —— 它承载 um870 的 `backup-hdd` 存储（`pvesm add dir /mnt/pve/backup-hdd`，见本文件 2026-10 月记录）：NAS 上 `sdd/dump/` 里是 **2026-10-27 → 10-31 每日 vzdump 产物**（VM101 ~790–820M/份、VM102 ~1.2G/份，合计 **11G**）⇒ **数据没丢**，但 **um870 的 `backup-hdd` 存储指向已失效** ⇒ 21:00/22:00 两个备份任务会失败 ⇒ **um870 回来后必须重指向**（见 runbook §4）。
- **绿联 NAS 实测清单** `[已验证]`（`ssh xiamingxing@192.168.77.102`，只读）：**DH4300PLUS** · UGOS Pro（Debian 12 容器化 · kernel 6.1.84 · aarch64）· 8 核 · 7 GiB · eMMC 29.2G 系统盘 · **网卡 1000 Mbps（1GbE 单口）** · 4×SATA 盘位（已用 2：sda/sdb = WD40EFRX-68WT0N0 4TB 红盘，**RAID1 → btrfs 3.6T，已用仅 1.3G**；空 2 位）· 1×M.2 NVMe 槽（空）· 外接：sdc 12.7TB 空、sdd 12.7TB 载 11G vzdump（均 RTL9201 USB 桥）· 端口 22/80/443/5443/9443/9999，**NFS(2049)/SMB(445)/iSCSI target 均未开放** · host key ED25519 `SHA256:ZfOBgyFC1q1hBZldWEeGPo/DtMFP6TR/yv8T3kHWOsw` · MAC `6c:1f:f7:ae:44:d0`。
- **备份链中段现状** `[已验证]`：PBS 在 bot-05(192.168.77.25) **以 Docker 容器跑着**（`proxmox-backup-server` 镜像，up 42h，8007 由容器内 proxy 监听 ⇒ ⚠ **不是 systemd 单元** ⇒ 用 `systemctl is-active` 判会误报 inactive）；datastore1 在其 **238G SSD**（`/var/lib/proxmox-backup`，仅 290M 已用，**可用 ~206G**）；⚠ **um870 至今未注册为 PBS 客户端** ⇒ 「PVE → PBS」这一段**尚未真正建立**。
- **登记** `[已验证]`：`config/machine-anchors.json` 新增 `ugnas-unit`（MAC 作身份，NAS 无 machine-id）；`config/assets.json` 新增 `ugnas-unit`（domain=work_lab，allowed_actions=read/inventory）。
- **待办**：① 下午 2 块 4TB 红盘到货 ⇒ 删 pool1（仅 1.3G，代价最低的窗口）重建 **4 盘 RAID5**；② 两块 14TB 建**独立卷**（USB 外接盘**不能进 RAID 池** ⇒ 互为镜像不可得 ⇒ 只放可再生数据）；③ M.2 做独立热数据卷（**不做存储池写缓存**，消费级 NVMe 掉电有损坏整池风险）；④ 开 NFS（给 PVE/PBS）+ SMB（给 Mac 侧），NFS 注意 UID/GID 对齐；⑤ 路由器给 `.102` 做 DHCP 保留；⑥ **UPS**（RAID5 重建期断电＝高风险）；⑦ um870 恢复后把 `backup-hdd` 重指向 NAS 的 NFS 导出或本地 1T 盘，并把 um870 注册为 PBS 客户端。详细步骤见 `local-ops/runbooks/rb-008-ugnas-storage-center.md`。

## 2026-11-06 上午 · um870 恢复上电 + 备份纵深池从系统盘迁到独立卷（已验证）

- **um870 恢复** `[已验证]`：`.10` ping + 22 立刻通 ⇒ ⚠ **上一条写的「静态地址失效」根因是错的，已订正**（那次只是没上电/没接线）。内存退回 **29 GiB**（新条已退货）⇒ 「64G 扩 VM」的前提消失。
- **⚠ 备份纵深池落在系统盘上（真事故，已修）** `[已验证]`：两块 SATA 盘搬去单位绿联 NAS 后，`backup-hdd`（`dir` 类型）**没有变红**，它悄悄落在 **94G 的 `pve-root`** 上（已用 17G，其中 11G 是 10-27→11-05 的 vzdump）⇒ 按每天 101+102 两份 ≈ 2.4G 算 ⇒ **约 30 天写满系统盘**，而 22:00 的备份任务每天都在往里写。**修法**：新建 `/mnt/pve/backup-staging/hdd`（在独立的 393G `pve-backup--staging` 卷上）→ `cp -a` 搬运历史（字节数 10780425185 两边一致）→ 改 `/etc/pve/storage.cfg` 的 `backup-hdd` 路径（备份 `storage.cfg.pre-move-20261106-112856`）→ 删旧目录。**结果**：系统盘 17G→6.6G（空闲 73G→83G）· 20 个 dump 完整保留 · `vzdump 102 --storage backup-hdd` 实跑 **21 秒成功** ⇒ 端到端验证通过。
- **⚠ 13T 纵深尚未恢复** `[已验证]`：`backup-hdd` 现在与 `backup-staging` 同卷（各自报 393G/30G）⇒ 真正纵深要等 **NAS 开 NFS 导出 bulk-14t（~12.7T）** 后再把 `backup-hdd` 指过去。
- **两块盘的搬家是「互换」** `[已验证]`：um870 的两块 SATA（其一载 11G vzdump）→ 单位绿联 NAS；**家里小米 NAS 的 1TB 机械盘**（WDC WD10EZEX-60WN4A2 · GPT+exfat · 内容仅 13M macOS 元数据）→ 插到 um870（**未挂载**、未被 PVE 使用）。家里 NAS 拔盘后**仍存活**（80/443/5000 通；445 本就未开）。
- **um870 现状** `[已验证]`：`lsblk -d` 仅两块 NVMe（Kingston 954G＝**系统盘** nvme1n1 · Lexar 1.9T＝vm-fast nvme0n1）+ sda 1T 机械盘（USB 桥 · 空）。⚠ **这台机器没有 SATA 控制器**（`lspci` 无 SATA）⇒ 大盘只能走 USB-SATA 桥 ⇒ **不宜做备份落点**（断连＝副本不完整）。
- **结论：不加新 VM** `[已验证]`：内存 29G 里 20G 已被 101/102 预留（只剩 ~9G 未分配）· CPU 8 核已超配（6+4=10 vCPU）· 存储反而不紧（vm-fast 1.86T 用 0.36%）⇒ **瓶颈是 CPU 与内存，不是盘**；要算力应走 i9-14900（32G/32T，已在跑）与 unit-studio（M5 Max 64G，已到货但推理栈未部署）。

## 2026-11-06 上午 · um870 那块 1TB 机械盘改成 scratch（本地热数据位）

- **盘的身份与健康** `[已验证]`：WDC WD10EZEX-60WN4A2（WD Blue 1TB · **7200rpm** · SATA3.1）· 通电 **10829h** · SMART overall **PASSED** · 重分配/待定/不可修复/CRC 计数**全 0** ⇒ 盘体本身可继续承载。原为**家里小米 NAS 的盘**（GPT · sda1 vfat(EFI) 200M ＋ sda2 exfat `HDD-1T`，内容仅 13M macOS 元数据）⇒ 插到 um870 后一直**未挂载**、PVE 未引用。
- **改造** `[已验证]`：① 取证备份（`/root/sda-forensics/old-sfdisk.txt` ＋ `old-first-1MiB.bin`，可原样还原旧分区表）② `sgdisk --zap-all` → GPT 单分区 → `mkfs.ext4 -L scratch-1t -m 0`（**留 5% 给 root**，免 root 耗尽）③ 挂 `/mnt/pve/scratch` · fstab 用 `UUID=… defaults,nofail,noatime`（**盘不在也不挡开机**）④ **1 GiB 落盘 + 读回 SHA256 逐字一致**（`14c04f29…`）⑤ 挂载 916G 可用，`pvesm status` 全绿、PVE 未受影响。
- ⚠ **同时清掉两条失效的 fstab 条目** `[已验证]`：盘搬到 NAS 后，`/mnt/pve/backup-hdd`（UUID `41f208d2…`）与 `/mnt/hdd-data`（UUID `a2f2d57b…`，= NAS 的 sdc）仍留在 um870 的 fstab 里 ⇒ 每次开机都会去挂不存在的盘（`nofail` 不挡启动，但属噪声与错挂风险）⇒ 已移除并复核 **fstab 每个 UUID 在本机都存在**（现仅剩 `pve-backup--staging` 与 `scratch` 两条）。
- **职责定位** `[已验证]`：这块盘**不做备份落点**（USB 机械盘断连 = 副本不完整）⇒ 它的用途是 **um870 本地热数据位**：下载缓存、构建产物、模型权重中转、VM 镜像准备区 ⇒ 与「NAS 没有 M.2 ⇒ 热数据不放 NAS」的取舍配套。
- **备份链现状** `[已验证]`：`backup-hdd` 与 `backup-staging` 现同在 393G 的 `pve-backup--staging` 卷（`backup-hdd` 指向其 `hdd/` 子目录）⇒ 22:00 的每日 vzdump 仍写**本地**，**13T 纵深要等 NAS 开 NFS 导出 bulk-14t 后再指过去**。

## 2026-11-07 下午 · MBP 的 Respire supervisor 兜底改走 launchd（该机 crontab 写入损坏）

- **故障本体** `[已验证]`：MBP 的 `crontab` **写入整体损坏** —— `crontab: tmp/tmp.XXXXXX: Interrupted system call`。
  装回**完全相同**的内容同样失败 ⇒ 与内容无关；报错路径是**相对路径**且改 `TMPDIR`/改 cwd 都一样
  ⇒ 是 macOS `crontab` 二进制内部的固定写法；`/usr/lib/cron/tmp` 与 `/usr/lib/cron/tabs` 都是
  `drwx------ root wheel`、**11-05 17:33 新建**，与 `/usr/lib/cron` 其余部分（10-23 安装态）不同步。
  修它要 root，而该机**无免密 sudo** ⇒ **本轮只绕开、未修**。
  ⚠ **连带后果**：该机**从此装不进任何新 cron 条目** ⇒ 今后新增周期作业一律走 launchd。
- **域结论（两套机制同证）** `[已验证]`：`launchctl bootstrap user/501` → `Bootstrap failed: 5: Input/output error`
  （11-06 与 11-07 两次独立复现）；legacy `launchctl load -w` 退出码 0 且**作业真跑**，但**同样落进 `gui/501`**
  ⇒ ⇒ **`gui/501` 是该机唯一可装载作业的域**。
  ⚠⚠⚥ **顺带订正上一波的一条结论**：此前写「`launchctl load -w` 不真正装载作业，只写 disabled map」——
  **不成立**（探针写出了时间戳，作业确实在跑）；当时误判的来源是拿 `launchctl print user/<uid>` 的输出去判，
  而那份输出**同时含 disabled map 段**。⇒ **结论不变、理由要换**（见 `docs/2026-11-06-RESPIRE-FLEET-VERIFICATION.md`）。
- **落地** `[已验证]`：新增 `com.local.respire-supervisor-ensure`（gui/501 域 · `StartInterval=300` · `RunAtLoad=true`），
  plist 与说明存档在 `ops/respire/launch/`。
  ⚠ **`AbandonProcessGroup=true` 是前提**：该作业主进程短命（只负责拉起 supervisor 就退出），
  而 launchd 默认在主进程退出时**杀掉整个进程组** ⇒ 不设这个键，刚拉起的 supervisor 会跟着死 ⇒ 引导器等于没装。
- **验收** `[已验证]`：SIGKILL 模拟崩溃 → `launchctl kickstart` → **6 秒内拉回新 supervisor**（89148 → 90808），
  pidfile 同步写回；**T+118s 仍在且 `PPID=1`**（已脱离 launchd 进程组 ⇒ `AbandonProcessGroup` 生效）；
  runtime **全程未断**（21536 一直在跑，15169 一直在听）；`rsrs sync` → `status=ok converged=true local=10 remote=10 matched=true conflicts=0`；
  凭据面 gui 域 / user 域的 `RSRS_SUPER`/`RSRS_PASS` 命中 **0 / 0**；该机 crontab **62 行（非空）本轮未改动**。
  ⚠ **测「拉回」不能用 SIGTERM**：supervisor 的 `trap 'rm -f "$PIDFILE"' EXIT INT TERM` **只删 pidfile、不退出**
  ⇒ SIGTERM 实质被忽略（且 bash 要等前台 `sleep 60` 结束才处理它）⇒ 本轮第一次验证就是被这一点误导的，
  改用 `kill -9` 才测出真实行为。
- **登记面刷新** `[已验证]`：`config/runtime-snapshot.json` 两份机器条目上一份都是 **10-31**，已攒 7 天漂移 ——
  mini LaunchAgent **44 → 58** / crontab **14 → 51**；MBP LaunchAgent **83 → 97** / crontab **40 → 58**
  （`to_local_bin` **11 → 0**）⇒ 刷后 `runtime_snapshot_audit.py` 的 verdict **DRIFT → INTACT**。
  ⚠ **caliber 字段的裸数字也一起刷了**（那句「目录条目数 87 ≠ 已安装数 83」同样会腐 ⇒ 现为 **102 ≠ 97**）
  ⇒ ⇒ **只刷数不刷口径，口径那一句就开始说谎**。
- **边界（未闭合）** `[已验证]`：`gui` 域只在图形会话存在时才有 ⇒ **MBP 重启后若没有图形登录，supervisor 不会被拉起**。
  手工拉起：`ssh mbp 'nohup ~/.local/bin/respire-supervisor.sh >>~/Library/Logs/respire-supervisor.log 2>&1 &'`。
  ⚠ 另一条出路是**由 mini 侧周期 SSH 兜底**（mini `sleep=0` 从不睡眠）—— **跨机依赖，需用户点头**。
- **待用户**：① MBP 外置盘物理重插（RTL9210B-CG 桥接芯片挂死，软件层无法复位）；
  ② `~/.local/bin/clash-speed` 包装脚本仍缺失 —— ⚠ **实测补充**：它在 **mini** 的 crontab 里（不是 studio），
  且 **从未成功跑过一次**（无状态文件、无正常日志，`clash-speed.err` 已 1056 行报错 ≈ 断了 14 天）；
  补回 = 恢复「自动停用低带宽节点并 deploy」这个**从未生效过**的行为（脚本自带安全阀：全节点都低则不动 ·
  每天最多停 3 个 · 不把分组停空）⇒ **需用户点头**。

## 2026-11-07 下午 · 三项裁决落地（clash-speed 补回 / mini 侧看护 / Model 契约行保持）

- **① `clash-speed` 补回** `[已验证]`（经用户点头：补软链 → dry-run 验一轮 → 放手）：
  - **软链已建**：`~/.local/bin/clash-speed → ~/dotfiles/sharedconf/ClashConfig/scripts/clash_speed.py`（照农场范式；其余 33 个都是软链）。
  - **dry-run（cron 同一解释器）**：实测 5 个节点 **8.8–10.7 Mbps** ⇒ **「无变化」** ⇒ **不会停任何节点**。
  - ⚠ **dry-run 只拦「停用＋deploy＋通知」，测量照样计入「连续两次」的计数** ⇒ 于是真跑那轮**恢复分支**被触发：
    **搬瓦工2-VMess-IPv6（10.7/10.2）** ＋ **HKVM-Reality（9.4/9.2）** 放回并 **已 deploy**；
    慢的 **腾讯云硅谷-Reality（0.1–0.5）** 保持停用。
  - **运行时核对**：`build.py` 的停用语义是「**从分组里摘除**」不是「从配置里删除」⇒
    腾讯云硅谷只剩在 GLOBAL 全量列表、**已不在任何路由分组**；两个恢复节点已回到 AI服务/大流量/池-搬瓦工2-CF优选。
  - ⚠⚠⚥ **顺带修掉一个「会让状态丢失」的缺陷**：真跑时 `notify()` 调 `~/.local/bin/clashctl`（mini 上也不存在）⇒ 抛异常 ⇒
    **脚本在写状态文件之前就退出**（状态文件丢一轮读数 ⇒ 「连续两次」窗口被吃掉）。
    已补软链 `~/.local/bin/clashctl → dotfiles/.../clashctl.py`（与 MBP 那份 **sha256 逐字相同**）⇒ 复跑无异常、状态正常落盘。
  - **教训**：`clash-speed` 与 `clashctl` 是**同一次漏项**的两半 —— 软链农场里少一条，脚本就在调用点崩。
    ⚠ **崩在写状态之前** ⇒ 不只是「少个通知」⇒ 是「判定窗口被吃掉」⇒ **守卫自己的状态被守卫自己搞坏**。
- **② mini 侧看护** `[已验证]`（经用户点头：加 mini 侧 SSH 看护）：
  - **脚本**：`scripts/respire_mbp_supervisor_watchdog.sh`（本仓；登记面 owner=work-agent）。
  - **判据**：**pidfile ＋ `kill -0`**；⚠ **不用 `pgrep -f`**（会匹配到调用它的那条命令行本身 ⇒ 永远判「在」）；
    **MBP 不可达时静默跳过、不判故障**（不可达 ≠ 不在）。
  - **实测**：`kill -9` 后 **4.2 秒拉回**（新 pid 42799）· **runtime 全程未断**（21536/21539 一直在）·
    不可达目标 ⇒ 记「不可达」并退出 0。
  - **mini 侧已装 cron 条目**：`*/5 * * * * /bin/bash $HOME/Project/work-agent/scripts/respire_mbp_supervisor_watchdog.sh >> $HOME/.local/log/respire-watchdog.log 2>&1`
    ⇒ ⚠ **精确追加**（备份 `/tmp/crontab-before-watchdog-20261107T143125.txt`）⇒ **其余 52 行逐字未变**。
  - **登记面**：omostation `.omo/cron/registry.yaml` 新增 `work-agent-respire-mbp-watchdog`（走该仓治理流程：claim → worktree → PR）。
    ⚠ **没有跑全量 `install-cron-plane.py --install`** —— 它会把**所有登记面行重写成登记形态**，
    而那条 `test-all` 的**登记形态是坏的**（登记写 `python3`、实装是 dev-venv 的 python）⇒ **收敛过去等于把它改坏** ⇒ 只精确追加我那一行。
  - ⚠ **登记面的既有债（不是本波造成）**：`scheduler-compile --check` 报 drift 1 / orphan 1 ⇒
    **是同一条 `test-all` 作业的两面**（登记形态 vs 实装形态）⇒ 本波改动前后数字**一模一样**。
- **③ `/Volumes/Model` 契约行保持不变** `[已验证]`（经用户拍板）：
  - **事实**：mini 现在**只插着 USB 那块 Lex 盘**（`/dev/disk4` · 2.0 TB）⇒ **没有名为 `Model` 的卷**
    ⇒ 契约表声明「双机 · mini 上存在」与实物不符 ⇒ **合同测试红 1 条**。
  - ⚠ **该红在 HEAD 上同样复现**（用临时 worktree 对照过）⇒ **与本轮改动无关**。
  - **运行时不受影响**：mini 的模型权重软链实际指向 **`/Volumes/Lex/omlx-weights/...`**（在挂、逐条可解析）⇒ 本地模型可用。
  - **决定**：**声明不动** ⇒ **把那块 PCIe 盘插回 mini 即自愈** ⇒ 已立 **USER-ACTIONS `#141`**。
    ⚠ **插回前不要改契约表** —— 改了就把「常态配置」写成了「当前插拔状态」⇒ 那正是这个契约要防的病。

## 2026-11-07 下午 · 两处事实订正（用户指出的两件：mini 没有 Model 盘 / MBP 外置盘是插着的）

- **① `/Volumes/Model` 在 mini 上根本不存在** `[已验证]`：
  - **用户的更正**：**mini 上已经没有 Model 盘了，模型权重与 `rsrs` 数据都挪到了 Lex** ⇒ ⇒ **「把 PCIe 盘插回 mini」这个前提不成立**（那块盘已退役，不是「没插」）。
  - **实测印证**：mini 的 `/Volumes/Model` 与 `/Volumes/Model/LMStudio` **都不存在**；
    11 条软链现在指向 **`/Volumes/Lex/omlx-weights/**`**（**逐条可解析**）⇒ **mini 的本地推理挂在 Lex 上**；
    `/Volumes/Lex` 在挂（`AppleAPFSMedia` · USB · `SMART Status: Not Supported`）。
  - **已做**：AGENTS.md 契约表 `/Volumes/Model` 与 `/Volumes/Model/LMStudio/**` 由「双机 · 存在」改成 **「MBP 归属 · mini 上不存在」**
    ⇒ **合同测试由红转绿（14/14）**；§5.78 另起一条 2026-11-07 订正段（旧过程记录一字未改）。
  - ⚠⚠⚥ **顺带纠正我自己的一个说法**：上一版我写「保持声明不变、插回即自愈」⇒ **那是在为一个不存在的前提找解**。
    ⇒ ⇒ **正确的做法是把声明改成事实** —— 契约表登记的是【路径 → 主机归属】这一**稳定事实**，不是【当前插拔状态】。
- **② MBP 的外置盘是插着的，但没挂载** `[已验证]`：
  - **用户的更正**：**MBP 的外置盘是插着的** ⇒ ⇒ **原先那条「需物理重插」的判断作废**（它建立在「盘被拔了」的假设上）。
  - **实测**：`/dev/disk4` = **RTL9210B-CG**（USB · 2.0 TB SSD）与 `/dev/disk8` = **Lexar NM1090 PRO 2TB**（**PCIe**）
    **两块都在枚举里**；⚠ **但两块都没有文件系统 ⇒ 没有挂载点** ⇒ ⇒ **`/Volumes/Model` 当前不存在**（14:04 时还在、21 个条目）。
    ⇒ ⇒ **问题是「没挂」不是「没插」** ⇒ ⇒ **MBP 的 oMLX 软链此刻指向一个不存在的路径 ⇒ 本地模型此刻不可达**。
  - **已做**：核验报告的未决项 #1 与「需要物理操作的事项」①② 全部按事实改写（**作废「断电重插」**、改为「挂载」，
    并注明**当前没有任何陈旧 mount** ⇒ **不需要 `diskutil unmountDisk force`**）；已立 **USER-ACTIONS `#142`**。
  - ⚠ **判身份按物理盘型号，不按设备号** —— `disk4`/`disk8` 是本次枚举顺序，**会漂**（仓内早有「`/dev/rdiskN` 会漂」的同类告警）。

## 2026-11-07 下午 · MBP 外置盘：挂上了，但**设备级读不出来** ⇒ 两块盘都卡死，需物理断电

- **动作**（经用户点头执行）：在 MBP 上挂载那块**已插入的 PCIe Lexar 盘** ⇒ `diskutil mount /dev/disk9s1` **成功**
  （`/dev/disk9s1 on /Volumes/Model`，1.9Ti · 67% 已用；⚠ **卷名是 `Model` 不是 `Lex`** —— `Lex` 是 **mini** 那块 USB 盘的名字）。
- **⚠⚠⚥ 但挂上 ≠ 可用 —— 三层证据说明它是【设备级卡死】** `[已验证]`：
  | 检查 | 结果 |
  |---|---|
  | `ls /Volumes/Model/` | **挂死**（连测 3 次全超时）；`ls /Volumes/Model/LMStudio` 同样挂死 |
  | `dd if=/dev/disk9s1 bs=4096 count=1` | **`Interrupted system call`** ⇒ **连第一个 4KB 块都读不出** |
  | `fsck_apfs -l -n /dev/disk9s1` | **`device /dev/rdisk9 failed to open: Interrupted system call`** ⇒ 连容器裸设备都打不开 |
  | 挂载/卸载/eject 这类 VFS 操作 | **全部正常**（`diskutil mount`/`unmount`/`eject` 都成功）⇒ **只有真实 I/O 会 EINTR** |
- **⚠⚠⚥ 比原先记录更严重**：**USB 那块也一样卡死** —— `diskutil mountDisk /dev/disk4` 挂出 **`/Volumes/MODEL-STORE`**（与仓里记录同名），
  **readdir 同样挂死** ⇒ ⇒ **两块 2TB SSD 都废了**（原先只记了 RTL9210B-CG 那块）。
- **软件层已到极限**：`diskutil eject` 两块都报 ejected，但**设备仍留在 IOKit 里**（GPT 结构还在、`ioreg` 里 RTL9210B-CG 仍 registered/active）
  ⇒ ⇒ **必须物理断电重插**（断电才能复位桥接芯片 / PCIe 链路）⇒ 已把**可执行的三步**写进 USER-ACTIONS **#142**。
- **⚠ 收拾干净了**：两个挂死的卷都已**卸载**，`/Volumes` 现在只剩 `ThinkRail` 与 `USBDISPLAY`
  ⇒ ⇒ **不留悬着读的挂载点** ⇒ 不会有进程卡在 `open()` 上（**那正是 11-06 那次 8 小时 Respire 记忆中断的根因**）。
- **密码这件事**：⚠ **挂载不需要密码**（控制台用户直接成功）；只有 `fsck`/裸设备读写才要 root
  ⇒ 那种动作请在 **MBP 的终端**里自己跑（macOS 的 sudo 票据按 tty 计 ⇒ 我的 SSH 会话拿不到你终端里的票据）。
- **剩下的连带后果**：MBP 的 oMLX 软链（10/11 指向 `/Volumes/Model/LMStudio/**`）此刻仍指向读不出来的路径
  ⇒ ⇒ **MBP 的本地模型仍不可用** ⇒ **那 4 个单点模型（§5.78 判据）此刻 100% 不可用**；
  ⚠ **`~/.lmstudio/models` 那条路不依赖外置卷**（内部盘）⇒ **LM Studio 内部模型仍可用**。
