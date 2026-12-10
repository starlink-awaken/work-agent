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
- **已补齐的前置分析：** `docs/WISP-CUTOVER.md` §2.1 已把本项列为出口切换的**硬前置**（网关换成 `192.168.77.1` 也一样出不了网），并给出新拓扑下的候选 OUT 规则集与前置/收尾检查脚本（`scripts/wisp-preflight.sh` / `scripts/wisp-verify.sh`）；前置脚本会主动网络探测与 SSH 读取，不应笼统称为无副作用读文件。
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

## 2026-11-07 · 1TB 机械盘迁至 i9、Studio 外置 SSD 与服务状态复核

- **i9 scratch 落点** `[已验证]`：延续上节对同一 1TB 机械盘的历史记录；当前已从 um870 移至 `compute-i9-01`。只读 SSH 复核：`/dev/sda1` 为 ext4、label `scratch-1t`、UUID `1402b3ae-9a6a-4249-a919-d6398f91723a`，挂载 `/mnt/scratch`，916G 可用、约 2.1M 已用；fstab 按 UUID 配置 `defaults,nofail,noatime 0 2`。um870 已移除旧 fstab 条目并卸载旧挂载点；复核未再发现对应条目/挂载点。该盘目前是 i9 scratch，不是备份副本。
- **家庭 Studio 外置盘** `[已验证]`：Studio `192.168.77.103` 的 `/dev/disk4` 为 4.1TB 单一物理外置设备，分成两个约 2TB APFS 容器，卷名包括 `MOVESPEED`、`SHAREDMODEL`、`SHAREDWORK`。因此“4TB SSD 已随家庭 Studio 搬入单位”已由设备盘点确认；卷名不是三个独立物理盘，也不证明模型权重完整或可恢复。
- **Studio 服务** `[已验证]`：`:8000` 有 listener，`/api/status` 返回 `API key required`，且从另一台 Studio 可达；`:3425`、`:5000`、`:8001` 无监听。`:8000` 绑定 `*`，只读观察到 API key 门槛；没有读取凭据、逐模型推理、启动自愈、其他接口授权或跨网段暴露验证。不得把端口可达写成推理栈已验收。
- **架构边界**：本次只订正资产/端口/锚点/运维登记并追加现场证据，不移动其他数据、不改变网络访问控制、不接入第二调度器。独立备份和恢复、Studio 模型分工与 C02 adapter 合同仍未完成，S00/S03 不升格为完成。


## 2026-11-07 · MBP 运行态盘点的不可判语义修正

- **修复** `[已验证]`：`scripts/mini_inventory.sh` 对 DiskManagement、`systemsetup`、SSH 本地预检和 `crontab` 读取失败分别报告 `UNJUDGEABLE`；SSH 本地求值失败不发网络探测，连接失败不直接解释为主机不可达；只有明确的 `crontab: no crontab for ...` 才代表空 crontab。
- **合同测试** `[已验证]`：`tests/test_runtime_snapshot_audit.py` 当前 33 项；新增失败语义与命令注入覆盖，定向测试 33/33 通过。`scripts/project_check.py` 与 shell 语法检查通过。
- **本机读数** `[已验证]`：当前执行上下文 UID 501 在 passwd 数据中无对应用户；`crontab -l` 因 UID 无 passwd 项失败。LaunchAgents 目录有 97 个 plist 文件，其中 `com.local.*` 26 个；这是磁盘文件数，不代表 launchd 已加载数。
- **边界**：本轮运行态体检将 crontab 字段列为 `UNJUDGEABLE`，LaunchAgent 文件清单仍有漂移；不覆盖旧快照，因为无法取得同一时点完整字段。须在正常用户会话恢复后重测并单独更新快照。

## 2026-11-07 00:22 · 第四阶段现场续核

- **Dashboard** `[已验证]`：`127.0.0.1:43191/health` curl exit 7、TCP connection refused；服务注册、进程和停机原因仍 `UNJUDGEABLE`，未重启或手工启动。
- **执行环境** `[已验证]`：UID 501 的本地用户名求值仍失败（`id -un` 返回 `501`，`dscacheutil` 无记录）；不执行依赖正常 GUI 用户会话的 LaunchAgent 控制操作。
- **原生 OMO 门禁** `[已验证]`：Workspace 原生 status 本次为 `ok=false`、exit 1；两条旧 run 仍 active，stale locks 7、live locks 0。未清锁、关闭、接管或重试。
- **下一步**：继续可独立进行的本仓只读审计与计划工作；跨仓实现等待原生 Broker 准入恢复。Dashboard 核验待正常登录用户会话中按原生 LaunchAgent 查询。私有只读回执 `.omo/evidence/phase4-live-recheck-20261107T0022Z.json`，权限 `0600`。

## 2026-11-07 00:33 · 算力方案资产身份与 CPU 口径订正

- **清单核对** `[已验证]`：`config/assets.json` 与 `config/machine-anchors.json` 均将 compute-i9-01 记为 Intel Core i9-14900HX **24C/32T**，且锚点注明 `nproc=32`；fleet-ops 清单中的 `bot-01` 是 lab 区 Debian worker，云端 `muse` 是 `unregistered`。这些身份事实不支持“i9 为 32 核”或“bot-01 是云节点”。
- **方案订正** `[已验证]`：全局算力规划去掉把逻辑线程写成物理核心的说法；i9 派工作为待原生准入及真实构建/测试回执的能力候选；云中继保持未绑定具体资产，最近 `muse` 不可达读数标注其日期，不外推为当前状态。
- **边界**：仅修改本仓方案与施工总账，没有更改 fleet-ops、资产注册表、机器锚点或任何云端实例；不据方案把节点标成可派工或已部署。
- **独立复核与补订** `[已验证]`：跨仓资产清单 reviewer 发现家庭模型库权威归属、Mini 常驻能力与跨域同步接口仍有现状化表述；已统一改成目标/候选/历史读数，并明确同步实现、校验机制待验证。复审结论 `CLEAR / APPROVE`，无 blocker；报告 `.omo/evidence/compute-plan-fact-code-review.md`。
- **验证** `[已验证]`：`python3 -B scripts/project_check.py` 通过（61 个候选任务、DAG、来源、文档、shell syntax）；运行态审计相关合同测试 52/52 通过；`git diff --check` 通过。Mermaid 浏览器渲染因本机 Chromium 无法启动仍未验证，不据静态检查宣称渲染通过。

## 2026-11-07 00:44 CST · MBP 快照的现场续核

- **本机身份与读取边界** `[已验证]`：只读执行 `id -u` / `id -un` 均为 `501`；`ssh -G -F ~/.ssh/config mini` 报 `No user exists for uid 501`，`crontab -l` 报 UID 不在 passwd 文件；`systemsetup -getremotelogin` 提示需要管理员权限。故本轮 SSH 别名、crontab、Remote Login 状态不可判，未对别名发起网络连接。
- **LaunchAgent 磁盘文件** `[已验证]`：`bash scripts/mini_inventory.sh` 于 MBP 读到顶层 97 个 plist、其中 `com.local.*` 26 个。只代表磁盘文件清单，不代表 launchd 加载状态。
- **快照对账** `[已验证]`：`python3 -B scripts/runtime_snapshot_audit.py --json --no-ssh` 的 provenance 时间为 `2026-11-06T16:43:48Z`；MBP 快照登记 96 个 plist、25 个 `com.local.*`，实测分别为 97、26，且名称集合有漂移；3 个 fleet-ops plist 数量一致。crontab 五项均 `UNJUDGEABLE`，总体 `DRIFT`。脱敏结构化回执 `.omo/evidence/mbp-runtime-recheck-20261106T164348Z.json` 权限 `0600`。
- **处置边界**：没有覆盖 `config/runtime-snapshot.json`。该册给整组字段共用测量时间，而本次无法读取 Remote Login、SSH 连通性与 crontab，不能把部分新读数伪装为完整同刻快照。待正常用户身份映射与管理员上下文恢复后重测完整字段，再决定是否整体刷新。
- **Workspace 门禁** `[已验证]`：只读运行原生 `agent-workflow status --json` 为 exit 1 / `ok=false`，随后依其建议运行 `observe --json`；复核到 7 个 expired locks，以及两条 2026-11-04 active run 均缺 project/root-gate 锁。未清锁、关闭、接管或写 Workspace。

## 2026-11-07 00:53 CST · 原生 active run 责任与工作树复核

- **运行来源** `[已验证]`：对两条 run 分别只读执行 `show-run --json`。`20261104T092627Z-project-code-change-356e143c` 仍标 active，actor 为 `xiamingxing`，绑定 BET-Y2Q4-T10-282（spine `repo_root` seam 与路径判别尺）；`20261104T115230Z-project-code-change-d825f60f` 仍标 active，actor 为 `claude-lead`，绑定 BET-Y2Q4-T10-285（Agora `/health`、端口注册与健康扫描）。两者记录的最后更新时间分别为 11-04 09:28:22Z、11:54:48Z，均早于本次检查。
- **准入与状态** `[已验证]`：observe 仍为 `escalate`，7 个 expired locks，并指出两条 active run 均缺 project/root-gate 锁。T10-285 的绑定工作包声明 `human_gate=true`、R2，并要求子仓独立 PR 人工审批；不能因锁过期推定该任务可由本轮接手或已结束。
- **工作树边界** `[已验证]`：Workspace `HEAD...origin/main` 差值为 `0/40`（本地落后 40）；路径限定状态只显示 `projects/agora` 子模块工作树有改动。没有读取或改动该子模块内容、执行其任务、清锁或关闭任一 run。
- **下一步**：等待 run 原 owner/Broker 正式收口或恢复 claim/lock；之后按该 BET 自己的验收前置重读状态。与此同时继续本仓可独立的架构证据与规划工作，不把这两条正式 run 纳入本仓候选任务池。

## 2026-11-07 00:58 CST · FIB-02/FIB-03 生产读面只读续核

- **Dashboard 功能读面** `[已验证]`：本机 GET `http://127.0.0.1:43191/health` 连接拒绝，curl exit 7 / HTTP 000；准确 LaunchAgent 查询返回 `141: Reentrancy avoided`，进程表读取因 `sysmond service not found` 失败。只确认本次健康端点不可达，注册、进程和原因仍不可判。
- **自然链最新日志** `[已验证]`：读取四个既有 plist 的 stdout/stderr 文件元信息，不读日志正文：fullrefresh 最后 mtime `2026-11-06T12:06:01Z`，republisher `13:00:32Z`，materialize `12:48:23Z`，Dashboard `2026-11-05T09:33:11Z`。采样时未发现晚于这些时间的现有日志文件变化。
- **prod brief** `[已验证]`：仅解析白名单时间与版本字段；当前文件记录 revision 前缀 `000ebf533226`，`copied_at=2026-11-06T12:48:23.426893Z`、`data_generated_at=2026-11-05T14:59:43Z`、`data_observed_at=null`。当前文件大小 41,080 bytes；内容本身未输出或复制进仓。
- **边界与处置**：这是 MBP 本地读面，时间为本轮采样时刻；日志 mtime 仅证明观测到的文件未更新，不能证明 launchd 停止或归因原因。未运行 producer、未发起推理请求、未改状态、未重启服务。原生工作树和 Broker 状态不因这些读取而改变。
- **回执** `[已验证]`：脱敏结构化回执 `.omo/evidence/fib02-fib03-live-recheck-20261106T165816Z.json` 权限 `0600`；记录时刻为同一只读会话锚点，精确子命令时刻未逐条捕获。

## 2026-11-07 01:07 CST · C09 知识与记忆链只读续核

- **探针读数** `[已验证]`：MBP 上只读运行 `python3 -B scripts/memory_layer_probe.py --mode all --json`。`inventory` 为 61 present、4 missing、5 unresolvable；可判定分母 65，另 5 项不可解析，不将不可解析折为缺失。`fuel` 有 3 个索引声明、1 个可读、1 个未解析，verdict=`HAS_INDEXED_DOCUMENTS`，但本轮未取得可用的文档总数。`ingest`=`UNREADABLE`，所以单位/家庭敏感域是否落入个人检索覆盖范围不可判；`recall`=`LIVE_ONLY_UNDER_OVERRIDE`，不能表述为默认环境已有真实召回。
- **统一入口接入面** `[已验证]`：单独复核 `entries`：4 个后端均可读且有内容（4/4 `HAS_FUEL`）；但 `registered=0/4`，`registered_without_fuel=0`，总体 `PARTIAL`。当前资料存量存在不等于 MCP 入口已注册或统一召回调用链已工作。
- **架构裁决**：C09 当前只能确认 MBP 上有可读取数的多种资料后端。默认召回、注册接线、`data_class` 授权过滤和遗忘链均未通过端到端验证；本机 ingest 读数不可判，不做暴露安全或隔离通过的结论。需先在身份映射正常的会话解释 `UNREADABLE`，再按原 MOS 入口做获准样本验证；原生 Broker 未恢复前不做跨仓接线。
- **边界与回执**：只读操作，无记忆内容输出、无索引/配置修改、无模型调用或服务控制。脱敏回执 `.omo/evidence/c09-memory-chain-readonly-20261106T170612Z.json` 权限 `0600`；完整结构化结果未复制入仓。
- **不可判原因复核** `[已验证]`：01:10 CST 单独运行 ingest，注册表读取仍未成功、域清单无可判读数、`unit_exposed=null`。探针输出不区分底层 `MISSING` 与 `UNREADABLE`，故不归因文件缺失或权限问题；明确保留为 `UNJUDGEABLE`。

## 2026-11-07 01:14 CST · C04 身份与凭据清单结构盘点

- **只读结构读数** `[已验证]`：本仓 assets 29 条，包含 asset/domain/role/allowed_actions；machine anchors 17 条，包含 identity/endpoints；fleet-ops `hosts.toml` 含 29 个 host 对象及 SSH 主体/密钥字段名。仅读取字段名、条数和更新标记，未读取或输出账号、端点、密钥字段值或秘密。
- **覆盖缺口** `[已验证]`：assets 与 machine anchors 没有显式 principal/credential/secret/certificate 引用字段；fleet-ops 主机清单没有 owner/principal/授权/凭据引用字段。它们作为资源清单不能独立证明跨人、Agent、设备的身份授权、凭据签发与撤销闭环；这不证明其他权威系统不存在。
- **下一步与边界**：继续在既有服务和权威系统中逐项追溯身份源、秘密保管引用、准入实施点与撤销路径，由原 owner 确认；不建新 vault/审批系统，不改三份清单。私有结构回执 `.omo/evidence/c04-identity-inventory-shape-20261106T171426Z.json` 权限 `0600`。

## 2026-11-07 01:17 CST · 原生准入与本机上下文复核

- **本机身份及现场** `[已验证]`：MBP UID 501 的 `id -un` 仍为 `501`；Dashboard health GET curl exit 7 / HTTP 000，准确 LaunchAgent `print` 返回 `141: Reentrancy avoided`。当前不具备可靠的登录用户上下文或服务状态读取条件。
- **Workspace 原生状态** `[已验证]`：用 `/opt/homebrew/bin/python3.13` 调用原生 workflow CLI；`status` exit 1 / `ok=false`，7 stale locks、0 live locks；`observe` 为 `escalate`，7 个 expired path locks。T10-282 与 T10-285 两条 11/04 run 仍 active。系统 Python 3.9 的一次读取因缺 `datetime.UTC` 在 CLI 初始化期失败，未到达状态读取阶段。
- **仓库前置** `[已验证]`：不 fetch 前提下，Workspace `main` 相对本地 `origin/main` behind 40 / ahead 0；路径限定状态只显示所查三份治理输入无工作树改动。本轮未清理锁、关闭/接管 run、启动 claim、写 Workspace 或访问 Agora 子模块内容。
- **回执与后续**：结构化脱敏回执 `.omo/evidence/phase4-prerequisite-recheck-20261106T171714Z.json` 权限 `0600`。跨仓准入继续 HOLD；本仓独立审计和规划可继续。

## 2026-11-07 01:21 CST · C08 本机观测链读数

- **执行** `[已验证]`：MBP 对 `scripts/runtime_snapshot_audit.py --json --no-ssh` 做本机只读检查。provenance 为 `2026-11-06T17:21:24Z`；被对账快照时间为 `11:44:25Z`，比测量早 5 小时 37 分。
- **结果** `[已验证]`：9 项对账：LaunchAgent 3 `DRIFT`、1 `INTACT`，crontab 5 `UNJUDGEABLE`，总判 `DRIFT`。不具备 SSH 读数；本轮不把本机清单或旧快照推为跨机现状。
- **采集边界**：`daily_readings.py` 对 runtime snapshot 登记的参数只有 `--json`，该审计默认开 SSH。本轮直接指定 `--no-ssh`，未调用聚合入口，未触发远端探测，也未写回读数包。要形成统一观测证据，仍需逐源核时钟、机器身份、关联键、告警责任和留存并验证实际证据链。
- **回执**：脱敏结构化读数 `.omo/evidence/c08-runtime-observation-check-20261106T172124Z.json`，权限 `0600`。
- **日常调度读面** `[已验证]`：本机 97 个 LaunchAgent plist 中没有 `daily_readings.py` 引用；现有观测 sweep wrapper 不调用该聚合器；`crontab -l` exit 1。因而 daily_readings 是否在 cron 或其他调度中运行仍不可判，不能把静态配置/计划写成当前调度事实。


## 2026-11-07 01:26 CST · U09 既有元模型一致性与槽位覆盖修订

- **权威源对照** `[已验证]`：当前 Workspace `main` @ `0b67fac4`，本地 `origin/main` ahead 0 / behind 40，工作树有 27 个已修改路径；本轮点名的 SFOP、道法术器、生成项目层索引与 ARCHITECTURE/registry 未改。来源摘要与本仓 S07/S08 记录一致；当前检视不能代表落后 40 提交的上游远端。
- **覆盖缺口与修订** `[已验证]`：原 `SEQUENCING` 仅显式映射 12/15 个中心，漏 C01/C10/C11，并把 C08/C15 合并挂到 J/O。现已补充三项为跨层能力分类（具体组件仍用原 `sfop_slot`/`dao_layer`），并拆为 C08→J（投影，原始源仍各写各的）、C15→O（结果/评价，不审批执行）。
- **冲突裁决** `[已验证]`：未发现第二 dispatcher 或第五套本体；十五中心仍是能力视图，不替代项目注册表或七域进度坐标。没有生成十五中心×七域一对一矩阵；若后续需要，只做引用映射，不建第二份域台账。
- **独立审计与审阅** `[已验证]`：Architecture agent 的只读基线分析与 reviewer 首轮 `ITERATE` 存入 `.omo/evidence/u09-model-alignment-review.json`（权限 `0600`）。补入审计回执引用后复审 `CLEAR`；审阅确认15/15映射覆盖、C08/C15边界与不引入新权威。Workspace 和生成文件未修改。
- **原生准入复核** `[已验证]`：01:32 CST status/observe 仍 `ok=false / escalate`、2 active、7 expired/stale、0 live locks；回执 `.omo/evidence/omo-native-readonly-status-20261106T173245Z.json`。未清理、接管或推进正式 run。

## 2026-11-07 01:38 CST · U01 网络出口本机只读续核

- **MBP 本机路由与转发** `[已验证]`：默认路由接口 `en11`；到 UM870 的本机路由接口 `en10`；`net.inet.ip.forwarding=0`。这些是本机路由表和内核开关读数，不证明单位侧默认网关、NAT、防火墙或实际外网可用。
- **权限边界** `[已验证]`：`pfctl -s info` 退出码 1，未取得 PF 状态；没有提权读取或查看规则正文。SSH alias 与 0600 身份文件存在，但本机 `ssh` 在建立会话前报 `No user exists for uid 501` 并退出 255，远端命令未执行；故单位侧路由、转发、防火墙和出口仍 `UNJUDGEABLE`。
- **处置**：只做本机只读检查和一次受限 SSH 尝试；未发外网探测流量、未改路由/防火墙/转发、未访问或控制单位设备。旧文档中的 MBP NAT 与历史 CPE 切换/故障均保留为历史，不作为当前出口结论。
- **回执**：脱敏结构化回执 `.omo/evidence/u01-mbp-network-readonly-20261106T173856Z.json`，权限 `0600`。
- **下一步**：先在 UID/passwd 映射正常的 MBP 会话恢复既有只读 SSH 通道，再分别读取单位侧路由、转发、防火墙状态；功能性出口需另以获准、低影响的实际流量场景验证。当前 U01 不可标记完成。
- **独立文档复核** `[已验证]`：只读 reviewer 结论 `CLEAR`，确认本机与单位侧证据边界、SSH 未建立会话及脱敏回执表述准确；审阅回执 `.omo/evidence/u01-network-doc-review-20261107.json`（`0600`）。

## 2026-11-07 · 网络文档历史状态校正

- `docs/NETWORK_SECURITY.md` 与 `docs/WISP-CUTOVER.md` 中原本会被读成现状的 NAT、vmbr1 路由、PVE 出向规则、VM 网关和 `en11` 默认出口表述，已改成带时点的历史读数或执行前重新读取条件；旧命令保留为历史示例并注明不是授权。
- 独立文档 reviewer 复审结论 `CLEAR`；回执 `.omo/evidence/u01-network-runbook-review-20261107.json`（`0600`）。`git diff --check`、`scripts/project_check.py` 及 `test_agents_md_contracts.py`（14 项，1 项既有条件跳过）通过。未触碰网络设备、路由、防火墙或服务。

## 2026-11-07 01:47 CST · C04 秘密登记册结构与 SSH 文档时效补证

- **现存凭据元数据登记册** `[已验证]`：只读检查 `~/local-ops/config/secrets/registry.yaml` 的字段结构，权限 `0600`、33 条；字段覆盖为 id/provider/ref/source 33、fingerprints 31、rotate_url 27、last_rotated 22、consumers 8、allowed_locations 25、present 6、exposed 10。没有读取或输出字段值、指纹或密钥，未运行扫描器。字段存在不证明值有效、授权仍生效或轮换/撤销已完成；其治理 owner 与写者未核，因此只列为候选来源，不称为已确认权威。
- **SSH 说明时效**：`docs/SSH_ACCESS.md` 现标明 10/17–10/19 登录验证为历史读数；2026-11-07 本机 ssh 在远端连接前因 UID/passwd 映射错误退出，当前远端认证仍未验证。
- **边界与回执**：将已有 registry 补入 C04 来源链，不另建 vault/台账；不修改凭据或权限。registry owner/写者未核，不称其为权威 SSOT。结构回执 `.omo/evidence/c04-secrets-registry-shape-20261106T174751Z.json` 权限 `0600`。
- **候选管理面引用** `[已验证]`：local-ops README（HEAD `052239b`，SHA-256 `221d2036bd9f27f1cded49d0c43980fef4502526b38cf8fcbc2875c9aa4eed0e`）将 `bin/secretctl` 与 `config/secrets/` 描述为本地密钥管理面，包含登记表、Keychain 读写、模板和轮换引导。此为仓库职责声明；registry 治理 owner、全部写者和主体授权映射仍未核。local-ops 工作树有其他未提交/未跟踪内容，本轮只读，未改动。
- **架构分类与审阅** `[已验证]`：CENTERS.md 将 `local-ops secretctl/config/secrets` 明确列为 C04 的现存候选管理面；EVIDENCE S15 固定其 README HEAD/SHA。独立 reviewer `CLEAR`，确认未把仓库职责声明升为 SSOT/授权或暴露敏感值。最终验证：`git diff --check`、`scripts/project_check.py`、`test_agents_md_contracts.py`（14 项，1 项既有条件跳过）、README SHA 对账和 0600 回执检查均通过。

## 2026-11-07 01:55 CST · C02 本机模型 API 与卷身份续核

- **模型列表面** `[已验证]`：MBP loopback GET `127.0.0.1:8000/v1/models` 返回 HTTP 200、11 个模型 ID；只保留数量，未输出 ID、发推理请求或调用加载/卸载接口。API 可读不代表模型权重就绪或推理已验收。
- **存储路径** `[已验证]`：`/Volumes/Model` 不存在；`/Volumes/MODEL-STORE` 是挂载目录，约 1907.53 GiB 总量、1907.25 GiB 可用。`diskutil info` 因 DiskManagement framework 不可用而失败，卷 UUID/物理设备身份不可判；未读取目录内容。不得将此卷等同目标模型盘。
- **边界与回执**：未访问远端、未运行推理/基准、未加载模型或改配置。脱敏回执 `.omo/evidence/c02-mbp-compute-readonly-20261106T175536Z.json` 权限 `0600`。算力服务与存储主库均未验收。
- **独立复核** `[已验证]`：算力事实审阅原建议将续核段移入第六节；已完成移动，文档审阅复核结构无问题，原 reviewer 更新报告为 `CLEAR / APPROVE / blockers=[]`，见 `.omo/evidence/c02-mbp-compute-code-review.md`（`0600`）。

## 2026-11-07 · C08 日常读数 SSH 范围收口

- **发现**：`daily_readings.py` 已聚合 `runtime_snapshot_audit`，但入口参数只有 `--json`；该审计默认会执行 SSH 可达性读数。C08 日常聚合应只读本机快照，不应隐式尝试跨主机探测。
- **修改**：聚合登记为该项增加 `--no-ssh`，其余项目参数不变；合同测试钉住实际 registry 参数。`AGENTS.md` 的该测试计数同步从 42 更新为 43。
- **验证**：目标合同测试、`tests.test_daily_readings` 与声明计数合同共 45 项通过；`scripts/project_check.py` 通过；`git diff --check` 通过。独立审阅待复核计数订正后的最终 diff。
- **边界**：未运行会落盘的 `daily_readings.py` 聚合器、未做 SSH/远端探测、未写入运行状态、未更改调度。
- **后续**：重新核对 C08 的本机调度事实与三个观测链的时间关联/责任映射；聚合器调度仍不可判，不据此称其已启用。


## 2026-11-07 · C04 凭据登记实现与生命周期路径只读核验

- **来源状态** `[已验证]`：`~/local-ops` 当前 HEAD `052239b`；本轮读取的 `bin/secretctl`、README 与密钥管理说明在该仓工作树无局部改动。只检查源码/说明，不读取 `registry.yaml` 字段值或任何秘密。
- **实现读数** `[已验证]`：`secretctl` 的保存函数可写 registry，文件头明确允许人工维护若干字段；Keychain 写入绑定当前账户，Magpie provider 写入有 mini 单写者保护。所查 CLI 路径没有统一 principal / approval 校验；该发现仅限这套实现，不推断外部 OS ACL、服务商 IAM 或其他域不存在。
- **生命周期缺口** `[已验证]`：轮换助手在写入新 key 后仍要求人工去服务商控制台删除/吊销旧 key；本轮未发现自动撤销证明或吊销回执接线。密钥输出 hook 文档记载覆盖 Claude/Codex 的部分工具入口，但规则失败时 fail-open 且可关闭，因此不能视为身份授权/准入控制。
- **架构裁决**：更新 U07 证据与锚点。`local-ops` 可列为本地 secret 操作和登记候选面；目前不能据此指定其为 C04 全域权威 SSOT，也不能声称凭据授权、轮换、撤销闭环已实现。
- **边界**：无凭据读取、无 Keychain 操作、无轮换/撤销动作、无仓库或服务修改。

- **用户级 hook 配置对照** `[已验证]`：MBP 当前 `.codex/hooks.json` 存在 1 条 `PreToolUse`/`Bash` 的 secret-guard 配置，目标脚本存在且 executable；`.claude/settings.json` 可解析但未发现匹配项。这与 2026-10-07 维护说明声称的 Claude/Codex 双接入不一致。仅读取经过脱敏结构，未输出命令字段；配置存在不证明 hook 已加载/执行。回执 `.omo/evidence/c04-hook-config-readonly-20261106T181030Z.json`，权限 `0600`。


## 2026-11-07 · C09 域注册表不可判边界续核

- **路径定位** `[已验证]`：从 `memory_layer_probe.py` 确认 ingest 读取的域注册表候选路径是 `~/Documents/@公共/_control/L4-DOMAIN-REGISTRY.yaml`。只作元数据检查，不读域清单正文。
- **现场结果** `[已验证]`：Python existence probe 返回 true；随后 `stat` 在 35 秒内未返回，收到 Ctrl-C 后以 130 结束。故仍不能区分挂载/文件提供器延迟、读取环境异常、权限或其他原因；不判文件缺失，也不推断内容安全。此前 ingest 仍为 `UNREADABLE`。
- **回执与边界**：`.omo/evidence/c09-domain-registry-metadata-timeout-20261106T1814Z.json`（`0600`）。没有读取域注册表正文、知识/记忆内容，未改权限或文件。C09 ingest 继续 `UNJUDGEABLE`；后续需在可稳定读取该控制路径的本机用户会话中处理，不在此环境反复触发可能挂起的文件系统元数据访问。


## 2026-11-07 · U05 Home Assistant 项目入口可用性复核

- 文档指向的 `/Users/xiamingxing/Project/home-agent` 在当前 MBP 不存在；`/Users/xiamingxing/Workspace/projects/home-agent` 与 `/Users/xiamingxing/local-ops/home-agent` 两个已知候选路径也不存在。
- 该结果只说明已核路径没有本地检出，不能推出 HA、控制器或设备停机。本轮未扫描其他目录、未访问家庭网络、未读取任何设备状态。U05 继续保持 `UNJUDGEABLE`，待获得实际部署入口或家庭管理者授权的只读清单。

## 2026-11-07 · C08 统一观测关联合同成形

- **实测字段复核** `[已验证]`：从现有脱敏回执只提取时间与状态字段。runtime audit 为 `2026-11-06T17:21:24Z`，被比对快照自报 `11:44:25Z`；日志 mtime 为 fullrefresh `12:06:01Z`、republisher `13:00:32Z`、materialize `12:48:23Z`、Dashboard 前一日 `09:33:11Z`。brief revision 前缀 `000ebf533226`、`copied_at=12:48:23Z`、`data_generated_at=2026-11-05T14:59:43Z`、`data_observed_at=null`。这些是不同时间语义；日志 mtime 不能证明作业成功或源数据更新。现有抽查没有建立共同端到端 Trace ID；Dashboard health 连接拒绝只代表两个采样点，不能外推持续停机。
- **合同与裁决** `[目标设计，未实现]`：在 `EVIDENCE_AND_SCENARIOS.md` 增加 C08 只读关联合同，定义来源/对象引用、分立 UTC 时间与 TTL、原状态/证据级别、强/弱/未关联、data_class/脱敏/留存/责任人，并禁止由 HTTP 200、文件存在、mtime 推导业务成功。消费路径沿用原生回执、既有 daily_readings、C08 投影和 Cockpit；不增加事件库、事实写者或 dispatcher。
- **验收门**：字段语义、时间与 lineage、真实 Node→Service→Data→Outcome 显式关联、告警/权限、真实调度五步分开验收。daily_readings 调度仍为 `UNJUDGEABLE`。
- **检查**：`scripts/project_check.py` 与 `git diff --check` 通过；独立文档复核为 CLEAR/APPROVE（`.omo/evidence/c08-contract-code-review.md`）。未运行生产聚合器、未访问网络或服务，也未修改运行态。


## 2026-11-07 · C08 既有来源标识映射

- **OMO 原生键** `[源码已核]`：`Workspace` 父仓在本地 `main` 落后 40；父树 gitlink `b22152e7` 与本机子模块 `3f52c6ba` 的代码对象都含 `workflow_run_id`/`trace_id`/`occurred_at`、外部观测 `run_id`/`trace_id`/`catalog_observation_id`/`started_at`/`finished_at`/`recorded_at`，以及 outbox `event_id`/投递 `receipt_id`。子模块自身 `uv.lock` dirty；只读通过 Git 对象检查，未切换或改动任何树。
- **关联限制**：`receipt_id` 是事件投递或幂等回执标识，不等于业务 trace。外部观测写入器字段契约要求 trace 值，但该写入函数没有把它与 ledger 同值校验的逻辑。FIB-03 当前来源证据是 `revision_id` 与分立生成/观测/复制时间；本地运行快照是 `machine_node`/`measured_from`。本轮没有证明这些 ID 在真实运行记录间共用或传递。
- **文档落点**：在 U08 中新增已定位来源键和可支持/不可推出的关联边界，并引用脱敏回执 `.omo/evidence/c08-omo-correlation-source-map-20261106T182730Z.json`（`0600`）。该能力仍是源码事实，不视为已部署或已验收。
- **验证**：`scripts/project_check.py` 与 `git diff --check` 通过；没有网络请求、代码运行、submodule 切换或生产操作。
- **FIB-03 发布源码补核** `[源码已核，运行态未证]`：只读检视干净发布源码检出 `~/.local/opt/omostation-publisher`（HEAD `4c662cdbb5335e5430fb2443de97c1ac0d53578f`）。republisher 继承既有工件，只刷新 manifest `generated_at`/`fresh_until` 并生成新 `revision_id`；payload `observed_at` 与内容不因续租刷新。agent brief materializer 保留源 `generated_at`、另记 `copied_at`。Cockpit full projection 需同时匹配 health revision 与 compact binding、以及 generation ID；新鲜度按内容生成时间判，读取时间 `fetched_at` 独立。故服务租约刷新、内容生成、源观测、复制和读取是五个不同时间/版本语义。
- **边界**：该 checkout 干净且 SHA 已记，但这不证明安装位/当前进程部署了该版本；没有执行 republisher、materializer 或服务，也未改生产状态。U08 仍需实际同源样本与持续调度回执。
- **MBP 启动配置续核** `[调度不可判]`：三个 `.plist` 文件路径的内容实际是 JSON 参数数组，不是有效 launchd plist；`plutil -lint` 均因首字符 `[` 失败，不能采信之前 PlistBuddy 返回的 Label/间隔/RunAtLoad 字段。数组中的参数分别指向 publisher checkout 或安装根；三个脚本文件在两根中的 SHA-256 一致，但这只证明源码文件相同。`launchctl list` 未返回相应名称的匹配行；结合格式无效的文件，当前是否已加载、是否实际触发及最近成功时间均不可判。未修复配置、未启动或重载作业。
- **独立审阅** `[CLEAR / APPROVE]`：审阅指出并阻止了把 PlistBuddy 输出误当有效调度配置的表述；修订后确认无效 JSON、`plutil` 失败、源码 hash 一致和 launchctl 无匹配均按只读证据如实限定。回执 `.omo/evidence/c08-fib03-source-code-review.md` 与 `.omo/evidence/c08-launch-config-code-review.md`。
- **候选写源追溯** `[源版本受限]`：Workspace 本机检出 `0b67fac4`（落后本地 `origin/main` 40；相关 registry/generator 路径无本地修改）声明 materializer 与 republisher `generate: true`，fullrefresh `generate: false` 且指向本机配置；生成器源码会输出 XML plist dict，`--write` 是机器级写入口。本轮未执行生成器。此旧检出仅供定位，不足以证明当前上游权威；也不能据此修复 `generate: false` 的 fullrefresh 或验证其历史 content digest。
- **候选写源独立复核** `[CLEAR / APPROVE]`：确认生成/观察角色、`--write` 写入边界和 40 提交版本限制均准确。回执 `.omo/evidence/c08-candidate-config-writer-code-review.md`。
- **生成型服务只读比对** `[已验证，限两份本机登记册]`：源码的默认 `canonical_root()` 在 `OMOSTATION_ROOT` 未设置时因 Workspace marker 解析到 `~/Workspace`。为明确读源，分别把 `OMOSTATION_ROOT` 显式设为 Workspace 与 publisher 后运行 `gen-service-configs.py --check --json`，两次都 `ok=false`、`drift_count=2`，均点名 republisher/materializer；两份 registry SHA 不同（Workspace `a361bd09…`，publisher `d1ffa850…`），是分别测出的相同漂移标签。fullrefresh `generate:false`，未纳入字节比对。命令只读；Workspace 落后 40，launchd 载入状态仍不可判。
- **独立复核** `[CLEAR / APPROVE]`：确认 canonical 根解析、两份登记册独立重复得到的漂移、SHA 差异与时效限制均表达准确。回执 `.omo/evidence/c08-generated-service-check-code-review.md`。
- **fullrefresh 历史回执与恢复候选对账** `[历史已证，当前不可判]`：T10-237 收尾回执记录 2026-10-29T03:08:33Z 的 SHA `357fa625…`、筛选字段和 loaded-state=true。当前文件 mtime `2026-11-07T02:36:28+08:00`、SHA `5f8ddb3f…`，是无效 JSON 数组。找到三份有效旧 XML（两份 10/15 adoption 保留件、一份 10/23 恢复尝试原件），SHA 均为 `d08c1e0e…`，与 10/17 回执相符但不等于 10/29 最终文件。复算 controller artifacts/`.omo/_delivery`/LaunchAgents 中普通 plist 分别为 49/2/149，共 200 份；其中 11 个 LaunchAgents 符号链接未计入。200 份都未匹配 `357fa625…`；10/29 回执只有筛选字段，不能直接恢复。`launchctl print gui/501/<label>` 三项均 exit 141、无状态字段，当前加载/执行与配置变动来源均不可判。
- **独立复核** `[CLEAR / APPROVE]`：确认 200 份普通 plist 分母、11 个符号链接排除、三份有效 `d08c…` 候选及无 `357fa…` 匹配均准确；未将旧件推荐为直接恢复。回执 `.omo/evidence/c08-launch-recovery-candidate-code-review.md`。
- **独立复核** `[CLEAR / APPROVE]`：确认双根独立漂移结果、历史 loaded-state 的时点边界、当前无效配置与备份搜索范围均未被外推。回执 `.omo/evidence/c08-historical-receipt-code-review.md`。

## 2026-11-07 03:01 CST · C08 运行快照只读复核

- **复核** `[已验证]`：MBP 再运行 `python3 -B scripts/runtime_snapshot_audit.py --json --no-ssh`。本次 audit provenance 为 `2026-11-06T19:01:40Z`；册内 snapshot 时间仍为 `2026-11-06T11:44:25Z`。9 项仍为 LaunchAgent 3 `DRIFT` / 1 `INTACT`、crontab 5 `UNJUDGEABLE`，总体 `DRIFT`。
- **读数**：LaunchAgent 总数 97 / 登记 96，`com.local.*` 26 / 登记 25，`com.fleetops.*` 3 / 登记 3；crontab 读取仍不可判。本次不执行 SSH、不运行 daily_readings 聚合器、不控制服务，也不改快照册或启动项。
- **回执**：脱敏汇总 `.omo/evidence/c08-runtime-snapshot-refresh-20261106T1900Z.json`，权限 `0600`；不含 plist 清单、路径、SSH alias 或原始命令输出。
- **阶段结论**：再次确认的只是 MBP 局部差异和 cron 不可判，没有建立跨系统共同关联键或 Node→Service→Data→Outcome 实际链。下一步仍应从一条可授权的真实来源链取样，先验证原始回执中的对象 ID、时间戳、revision 与 outcome 引用能否逐跳对上；缺少共同 ID 时保持 `UNLINKED`，不基于时间邻近补造因果。

## 2026-11-07 03:08 CST · 首批阶段入口与 FIB 编号消歧

- **问题**：首批整合页仍把 FIB-01…05 概括为“尚未执行”，与后续阶段已有部分落地冲突；Splash Tailnet 绑定小节标题也复用了 Fleet 逐对象观测的 FIB-01，算力规划又把 OMLXC 路由与投影三时钟 FIB-02 放在同一指称里。
- **修订**：首批表新增当前证据状态（FIB-01…04 `PARTIAL`、FIB-05 `PENDING`），保留 11/05 交付回执作为历史快照并指向第三/四阶段；Splash 小节改为算力专项标题，明确旧 `fib01-*` 回执名只属历史文件名；算力规划明确 OMLXC 路由为独立专项；全景 README、START_HERE 与 `.omo/STATE.md` 增加阶段入口导航，不复制正式状态或机器读数。
- **审阅** `[CLEAR]`：独立只读复核确认逐项状态与阶段证据一致、历史回执未重命名或错算、路由编号已消歧且导航锚点有效。回执 `.omo/evidence/fib-index-disambiguation-review-20261106T1908Z.json`，权限 `0600`。
- **验证**：`git diff --check` 与 `python3 scripts/project_check.py` 通过（61 candidate tasks、DAG、sources、documents、shell syntax）；未执行生产操作、未改正式 Ledger、未提交或推送。

## 2026-11-07 03:14 CST · 网络集群候选与实例化验收基线

- **架构缺口**：原部署规划区分三类部署域、六类网络区、七类资源池和十五中心，但尚未定义候选网络集群形态、默认互通基线或何时可将候选登记为实例。
- **补充**：在 `DEPLOYMENT.md` 增加按家庭、单位个人实验、云端与边缘划分的九类候选形态；明确定义域/区/集群/资源池/中心的不同含义，并加入 default-deny 互通意图表和五项实例化验收门（成员身份、允许流、服务与容量责任、备份恢复、正反向连接证据）。所有项均为目标设计，没有填写机器、地址、端口或生产规则；实际网络例外仍由原权威网络仓登记。
- **独立审阅** `[CLEAR]`：确认候选未冒充现网、域/区/集群/资源池/中心没有混为一层、默认拒绝与通信例外未被写成生产授权，验收门可执行。回执 `.omo/evidence/network-cluster-design-review-20261106T1914Z.json`，权限 `0600`。
- **验证**：`git diff --check` 与 `python3 scripts/project_check.py` 通过；无网络配置或服务改动、无正式状态变更、无提交或推送。

## 2026-11-07 03:18 CST · D-L 执行与备份候选清单静态对照

- **读取源**：本仓 `ops_config.json` 与干净 fleet-ops `inventory/hosts.toml`（HEAD `2f3c75f2`），仅读类别/角色与候选 hostname 集合；未读取或保存 hostname、地址、用户、机器身份值或凭据。
- **结果**：Ops `nodes` 以 host/VM/infra 分类，`bots_fleet` 单列 `type=bot`；该快照所有 bot 的 role 字段为 `idle`。fleet-ops `zone=lab` 则含 worker、backup、hypervisor、inference、compute、lab-gw 等不同角色。按 hostname/id 静态集合比较为 13 个重合、各有 1 个单边项；这是两张用途不同登记册之间的待核差异，不是统一成员表或已证身份。
- **架构落点**：`DEPLOYMENT.md` 增加 D-L 首个候选的来源选择规则：infra 与 bot 执行候选分开，`zone=lab` 不当网络隔离证据，hostname 不作为物理身份/可达性依据；机器锚点用于核对身份，权限仍走原 owner。
- **回执与边界**：脱敏结构回执 `.omo/evidence/dl-cluster-membership-static-20261106T1918Z.json`（`0600`）。没有 SSH、网络探测、派工、配置写入或角色调整；未把静态登记推为当前容量或在线状态。
- **独立复核** `[CLEAR]`：重新核对当前两份源文件、HEAD、分组计数和 13/1/1 集合关系；确认 `zone=lab`、`role=idle` 与 hostname 重合均未被越界解释。回执 `.omo/evidence/dl-cluster-membership-review-20261106T1920Z.json`（`0600`）。

## 2026-11-07 03:27 CST · C04 身份与凭据来源矩阵

- **修订**：在 `AUTHORITY.md` 的身份记录模板后增加 C04 只读来源矩阵，区分资产登记、机器锚点、Ops 连接字段、fleet 职责提示、本地秘密管理工具与各服务准入。明确 `secretctl` 仅为本地候选管理面，不是全域权威；现有材料尚未证明主体/委托、实际准入和撤销回执闭环。
- **来源范围**：work-agent HEAD `7f3065ed`、fleet-ops HEAD `2f3c75f2`、local-ops HEAD `052239b0`；逐文件摘要写入矩阵。没有读取秘密登记表或秘密值，没有运行轮换/扫描。
- **独立复核** `[CLEAR]`：指出的三处细节已订正（Ops SSH 字段只归 `nodes`；fleet 的 `writer_of`/`ssh_key` 已区分于授权授予；人工撤销仅描述默认交互路径并注明 `rotate_cmd` 例外）。最终复核未发现秘密/指纹泄露或越界结论。
- **验证**：`git diff --check` 与 `python3 scripts/project_check.py` 通过（61 candidate tasks、DAG、sources、documents、shell syntax）。未改原资产或凭据登记、未发起跨仓准入或机器动作、未提交或推送。

## 2026-11-07 03:31 CST · 十五中心候选集群映射缺口核算

- **补充**：`DEPLOYMENT.md` 已有 15×3 中心/域候选位置矩阵和候选集群形态表，但两者覆盖口径不同。新增 18 个尚无候选形态且未明确“不适用”的中心—域组合，按域标为待具体场景决定；D-C 的 C10/C11 仅以外部能力引用处理，不计作自管集群。C14/C15 在三域形态中均未映射，保持待决，不臆造专属池。
- **独立复核** `[CLEAR]`：审阅纠正了初稿总数（表内 5+7+6=18，原写 16），修订后确认 18 个组合互异、排除项与边界一致。回执 `.omo/evidence/center-cluster-coverage-review-20261106T1931Z.json`（`0600`）。
- **验证**：独立脚本核对 18 项及唯一性；`git diff --check` 与 `python3 scripts/project_check.py` 通过。此项仅补规划分类覆盖，不代表部署、网络连通或容量验收；未提交或推送。

## 2026-11-07 03:34 CST · Workspace 原生准入只读刷新

- **实测**：按 Workspace 自身只读入口运行 `agent-workflow status --json` 与 `observe --json`。该检出 `main` 落后本地跟踪引用 40 个提交，工作树 28 项变更；status `ok=false`、2 条 active run、7 个 stale 锁、0 个 live 锁；observe `escalate`、9 项 findings。私有脱敏回执 `.omo/evidence/omo-native-prerequisite-refresh-20261106T193416Z.json`（`0600`）。
- **边界**：没有 fetch、claim/start、读取活动 run 内容、清锁、接管或修改 Workspace。该读数是 03:34 CST 的快照，不代表活动 run 已终止；新跨仓交付仍须先重查并满足原生治理条件。
- **独立复核** `[CLEAR]`：核对文档与脱敏回执计数、UTC/CST 换算及边界措辞；复核不替代原命令输出。回执 `.omo/evidence/omo-native-prerequisite-review-20261106T193552Z.json`（`0600`）。

## 2026-11-07 03:39 CST · 中心服务目录职责交界复核

- **审计**：独立只读核对 C01–C15 服务卡字段完整性及 AUTHORITY 责任面；15 张卡均含职责/消费者、输入、输出、承载依据、依赖、数据/动作边界和证据状态。发现并修正三处未闭合交界：C04 仅索引身份/授权引用、Agora/BOS 写能力与入口路由目录；C11 输出作品/素材技术质检、C15 单独评价目标结果与价值；C10 的研究执行与报告 owner 当前未指定，落地时由实例服务卡按角色列明。
- **独立复核** `[CLEAR]`：确认 C04 与能力目录字段分工、C11/C15 评价层级及 C10 候选承载表述无越界；不建立新的 SSOT 或运行事实。回执 `.omo/evidence/center-responsibility-boundaries-review-20261106T193943Z.json`（`0600`）。
- **验证**：`git diff --check` 与 `python3 scripts/project_check.py` 通过。仅修订分类文档，不更改系统目录、授权或服务配置，未提交或推送。

## 2026-11-07 03:43 CST · C14/C15 域内叠层与跨仓准入刷新

- **架构补充**：在 `DEPLOYMENT.md` 增加家庭、单位实验、云端/边缘三个 C14/C15 域内治理/评价叠层；仅复用各域管理/服务入口及既有 P01/P03/P05/P06 候选池，不建独立集群或跨域数据面。覆盖缺口由 18 项降为 12 项（D-H 3、D-L 5、D-C 4）；D-C C10/C11 仍为外部引用，不作为自管成员。
- **独立复核** `[CLEAR]`：核对三域映射、资源池候选、15/15 中心覆盖、12 项剩余缺口与外部引用排除；未将候选写成部署事实。
- **原生准入刷新**：再次只读执行 Workspace `agent-workflow status/observe --json`：status `ok=false`、2 active runs、7 stale 锁、0 live 锁；observe `escalate`、9 findings；与 03:34 快照一致。未启动、接管、关闭或清理任何 run/lock，也未修改 Workspace。
- **验证**：集合脚本核对缺口 12 项且无重复；后续运行 `git diff --check` 与 `scripts/project_check.py`。本仓文档与脱敏回执继续留在未提交工作树。

## 2026-11-07 03:49 CST · C10 研究能力静态来源与职责挂接

- **来源补核**：在本机 Workspace 落后 `origin/main` 40 个提交的检出中读取干净的架构/注册文件与子模块文档。C10 候选分工为 Agora 能力发现；Kairon/Iris 来源适配；research domain-cartridge 的 sources/filter/synthesis/pipeline；Kairon/Minerva 深研/报告；Kairon/Sophia 方法编译/评估；OMO/Workflow Mesh 准入与证据、Runtime 执行、AetherForge 模型/凭据/配额/成本。Kairon/KOS 检索仍属 C09，C10 仅消费引用。
- **待决项**：Minerva README 自述多层研究能力；同一 OMO idea 仍列 MCP 集成与研究节奏为未决。因此这只是版本受限的候选职责图，不证明安装、接线、owner、质量或采纳。
- **独立复核** `[CLEAR]`：核对 S16 版本锚点、职责与 C09/C10 边界，未发现候选被升级为运行事实。回执 `.omo/evidence/c10-research-capability-map-review-20261106T194942Z.json`（`0600`）。
- **验证**：源文件 SHA-256 复算相同；`git diff --check` 与 `python3 scripts/project_check.py` 通过。没有改动 Workspace 或其子模块，未提交或推送。

## 2026-11-07 03:52 CST · D-L 首个集群实例化验收卡

- **补充**：`DEPLOYMENT.md` 增加 D-L 专用五面实例化卡：成员身份、owner/主体/准入、网络区与正反流、安装/容量/任务隔离、备份与恢复。明确当前是 `CANDIDATE`，无对象通过登记门；MBP 只作为授权中转入口，不计作单位集群成员。
- **依据**：沿用 `ops_config` 的 nodes/bots 选择器、fleet-ops 实验观察选择器与机器锚点；13 项共有、两边各 1 项单边仍只是旧静态快照，不据此推断身份或网络状态。
- **独立复核** `[CLEAR]`：确认候选状态、五面证据要求及中转/成员边界，无实测结果被伪装成验收。回执 `.omo/evidence/dl-instance-gate-review-20261106T195206Z.json`（`0600`）。
- **验证**：结构核对五面与候选状态；`git diff --check`、`python3 scripts/project_check.py` 通过。未访问单位网、未派工、未改资产/网络或角色配置，未提交或推送。

## 2026-11-07 03:56 CST · FIB-05 端到端证明切片退出门

- **缺口**：独立架构覆盖审阅确认，分类、服务合同和 C08 关联规则已较完整，但还没有一条受 owner 授权的真实 S-B 服务交付切片证明“授权 → 源码 → 原生作业 → 制品 → 部署实例 → 运行观测 → 业务接受”逐跳可追溯。
- **修订**：在 FIB-05 增加单一首批退出门，要求只选择一个已有授权服务实例与普通非敏感工作项；逐段引用原写方记录及原生 ID；强关联只能来自来源签发的共同 ID 或显式父子引用，缺键保持 `UNLINKED`；C08 只读展示，不新建服务、dispatcher、身份、数据 schema 或跨域通路。同步在 S-B 加入交叉引用。独立审阅发现原稿把 review 同时放在进入待验收之前和验收条件内，已改为“来源回执＋浏览器/API 对照＋业务接受后进入待独立验证，再由 verifier 核验”；二次复核确认修订后进入待独立验证与 verifier 顺序唯一 `[CLEAR]`。
- **现场边界**：真实切片须在原生准入恢复、原 owner 选定实例后执行；Workspace 最近已核状态仍是 03:43 `escalate`，不能据此启动、清理或接管 run/lock。本次没有跨仓访问、生产读写、发布、测试或提交。
- **验证**：`scripts/project_check.py` 与 `git diff --check` 通过。待独立审阅本次新增退出门；单个切片通过也不表示其它域/权限视角均完成。

## 2026-11-07 04:06 CST · 全局计划底片 §4.3 声明行复核

- **发现**：只读 `plan_coverage_probe.py --json` 首次得 `drifted=true`；§0.1 §4.3 读数格超出本计划自身 420 字符约束，且缺精确 `measured_from` 与已分类的不可判状态。
- **修订**：仅压缩全局计划 §4.3 这一表格行，保留两机时间、分母/存量、索引与召回计数及 U06 引用。独立审阅发现原稿新增的 MBP 时间和值无回执支持；已改用保存回执支持的 inventory `2026-11-06T17:04:42Z` / entries `17:06:12Z`，把 13,588 明确标为历史 fuel 计数，并说明最新 MBP fuel 总数未读出；独立复核另发现同一行容量值缺少当前回执，现已移除未获本轮证据支持的容量表述；`ingest=UNREADABLE`、一处 fuel 索引 `UNRESOLVABLE`，不推断具体索引身份。
- **验证**：修订后探针摘要为 `drifted=false`、sheet `CONSISTENT`；十角度齐备、读数格超长 0、缺时间标记 0、不可判原因未分类 0、引用 124 条且缺失 0；旧容量读数已从该行移除。`git diff --check` 与 `scripts/project_check.py` 通过；未运行软件测试、未重跑记忆探针或刷新机器读数。
- **独立复核** `[CLEAR]`：三轮审阅后确认时间、inventory/entries 计数、索引与召回状态均在 C09 回执支持范围内；最新 fuel 总数保持未读出，历史 13,588 明确标旧值；U06 只表述为 `UNJUDGEABLE`，未扩展归因。未支持的容量值已移除。复核版读数格 367 字符。

## 2026-11-07 04:14 CST · C08 盘点失败语义与无 SSH 聚合验证

- **实施状态复核**：延续工作树中已有的 C08 修订，确认 `mini_inventory.sh` 将磁盘、Remote Login、crontab 读取失败标为 `UNJUDGEABLE`；仅系统明确返回“无 crontab”才记为空；SSH 配置解析失败在网络探测前退出，已连接尝试失败不误称“不可达”。LaunchAgent 计数限定顶层 `*.plist`，与运行态审计口径一致；`daily_readings` 的 runtime snapshot 条目固定传 `--no-ssh`。
- **验证**：`python3 -B -m unittest tests.test_daily_readings tests.test_runtime_snapshot_audit tests.test_agents_md_contracts` 实跑 90 项通过、1 项既有条件跳过；独立审阅 `[CLEAR]`（`.omo/evidence/c08-observation-failure-semantics-code-review.md`）；`git diff --check`、`python3 scripts/project_check.py`（61 个候选任务、DAG、来源、文档及 shell syntax）通过。
- **现场边界**：没有执行会发起 SSH 连接的真实盘点，没有运行完整 `daily_readings` 写入状态包，也没有改调度、网络、LaunchAgent 或机器配置；这些合同通过不等于任一机器的调度/服务运行态已验收。Workspace 原生 observe 本轮仍为 `escalate`，不创建/接管跨仓 run，不清理过期锁；未提交或推送。

## 2026-11-07 04:19 CST · C08 MBP 当前清单与快照对账

- **现场身份与采集范围**：确认宿主 `mbp`；`id -un` 返回数字 UID `501`。只读运行 `mini_inventory.sh` 后，以 `runtime_snapshot_audit.py --json --no-ssh` 对照快照；未发 SSH 远端命令、未运行完整读数聚合器或服务控制。
- **实测**：inventory 启动时刻与审计 provenance 均落在 `2026-11-06T20:19:22Z`：97 个顶层 LaunchAgent plist、26 个 `com.local.*`；31 个 SSH alias 的本机配置预检均失败，因此 0 个远端尝试；磁盘、Remote Login、crontab 均不可判。9 行审计中 LaunchAgent 3 项 `DRIFT`、`com.fleetops.*` 1 项 `INTACT`、crontab 5 项 `UNJUDGEABLE`，总裁决 `DRIFT`。对照快照自报时间仍为 `2026-11-06T11:44:25Z`。
- **回执与处置**：脱敏回执 `.omo/evidence/c08-mbp-runtime-reread-20261106T201922Z.json`（权限 `0600`）。部分字段不可判，不具备整体刷新统一测量时间快照的条件；未改 `config/runtime-snapshot.json`、系统配置或调度。C08 持续运行、跨来源 lineage 与真实业务链仍未验证；跨仓原生准入未获通过，本轮无提交/推送。
- **Workspace 原生 observe**：`2026-11-06T20:21:24Z` 只读复核仍为 `ok=false / escalate`；7 个过期路径锁，2 条陈旧 active run 均缺全局锁。没有创建 claim/start、清锁、接管或关闭 run。

## 2026-11-07 04:24 CST · C04 秘密生命周期源码链补证

- **只读结构复核**：local-ops `config/secrets/registry.yaml` 权限 `0600`、33 条登记；只统计字段键存在数，未读取账号、引用、端点、指纹或秘密值。唯一 `rotate_cmd` 只确认键存在，未读命令值。回执 `.omo/evidence/c04-secret-lifecycle-structure-20261106T202444Z.json`（`0600`）。local-ops 工作树有其他 dirty/untracked 内容，本轮未修改或整理。
- **源码可证链**：所审 `secretctl` 支持 Keychain/Magpie 读写，`exec` 把选定值放入子进程环境，模板通过临时文件以 `0600` 落盘；`set` 可更新本地指纹和轮换时间。默认轮换仍需人到提供方撤销旧 key；没有提供方撤销回执。自定义 `rotate_cmd` 会由 `/bin/sh -c` 以调用用户执行，但命令未审。源码未证明统一 principal/delegation、消费者授权或撤销完成。
- **文档修订**：`AUTHORITY.md` 补入来源矩阵和生命周期分段；`EVIDENCE_AND_SCENARIOS.md` U07 增加本轮计数、消费交付、命令执行和撤销证据边界。结论维持 `UNPROVABLE`：不把本地管理工具升格为全域秘密权威，不新建 vault、审批系统或权限 schema。
- **验证/审阅**：独立只读审阅首轮指出不应把 local-ops owner 写成已确认；已改为“登记册责任人与写入权限治理尚待确认”，复审 `[CLEAR]`。`git diff --check`、`scripts/project_check.py` 通过（61 项候选任务、DAG、来源、文档与 shell syntax）；`plan_coverage_probe.py --json` 为 `CONSISTENT`，方案引用无缺失。回执权限复核为 `0600`。未访问提供方、未读秘密、未触发扫描/轮换/服务动作，未提交或推送。

## 2026-11-07 04:31 CST · C12 家居本地自治验收合同

- **依据与当前缺口**：再次确认文档指向的三个 home-agent 检出位置均不存在；这仅说明当前本地路径不可用，不代表 HA 停机。没有读取家庭网络、HA 或设备运行态。
- **修订**：在 S-C 增加未来验收卡，覆盖获准/未获准角色、状态回读、WAN 隔离下的本地自治、HA/门户不可用时人工接管、传感器过期/冲突、AI/云建议隔离及 C08 最小展示。明确测试对象必须由家庭管理者选定并授权；安全关键设备不作默认测试对象；没有现场恢复条件不做断服试验。
- **验证**：`git diff --check`、`scripts/project_check.py` 通过；`plan_coverage_probe.py --json` 的总摘要与 action page 均 `CONSISTENT`，引用缺失为 0。独立架构审阅待回。该验收卡是目标合同，不是实测或授权。

## 2026-11-07 · 三部署域中心覆盖裁决

- **发现**：`DEPLOYMENT.md` 已列 15 个中心在三个部署域中的潜在服务位置，但另有 12 个中心×域组合没有说明其应单建网络集群、复用既有候选形态，还是仅引用域外/原生服务。
- **修订**：增加家庭 AI/研究/创作工作台、单位个人实验资料/知识与独立实验设备、云托管归档/备份与获准知识服务等候选形态；逐条裁定 12 个组合：9 项归入候选或复用候选形态，3 项仅引用原生/外部服务、不形成该域自管集群。明确所有候选仍须 owner、授权、数据许可、网络和恢复责任核实；不代表部署状态，不新建任务台账或控制面。
- **独立复核** `[CLEAR]`：核对原 12 项为 D-H 3、D-L 5、D-C 4；9 项候选/复用、3 项只引用；与候选形态、网络区、资源池和中心职责一致。45 个中心—域潜在位置仍不被写成部署事实，没有新增台账或 dispatcher。
- **验证**：`git diff --check`、`scripts/project_check.py` 通过；`plan_coverage_probe.py` `drifted=false`，方案引用缺失 0，各主要矩阵为 `CONSISTENT`。

## 2026-11-07 · C10 广度检索与深度研究验收合同

- **缺口**：S-A 定义了研究中心协作与成功判据，但尚未逐场景验收查询外发、引用复现、证据冲突、模型回退路由、人类决策和知识回流。
- **修订**：增加目标合同场景卡，要求先用合成夹具验证拒绝与引用绑定，再由问题 owner 选低敏真实问题；覆盖八项正反用例和证据包最低字段。要求查询、附件、摘要和日志均按可能携带敏感数据处理；禁止静默外部降级、无来源引用、把评分当批准或未获接受即写入知识库；只使用原系统签发 ID，缺键保持 `UNLINKED`。
- **状态边界**：本卡不授权联网查询、外发数据、模型调用或写知识库，不创建通用研究数据库或 Trace ID；C10 真实研究质量、成本、采纳与权限仍未验收。
- **独立复核** `[CLEAR]`：确认八类正反用例有可验收证据和失败判据，保持许可、原生写方、来源 ID 与目标态边界。
- **验证/审阅**：`git diff --check`、`scripts/project_check.py` 通过；`plan_coverage_probe.py` `drifted=false`、方案引用缺失 0、主要矩阵 `CONSISTENT`。Workspace 原生 `status` 刷新为 `ok=false`（405 runs、2 active、7 stale locks、0 live locks）；`observe`=`escalate`（9 findings）。未接管 run、清锁或启动正式工作。

## 2026-11-07 · C15 绩效评价与人类决定验收合同

- **缺口**：C15 已有中心职责与“不代替人类决定”边界，但没有独立场景把评价口径、缺测、可比性、成本/质量权衡和决定回写变成验收条件。
- **修订**：新增 S-D 价值评测场景与目标验收卡；要求指标/分母/时间窗在结果产生前固定，缺失不折为零；样本异构时分层、不盲排；成本、质量、风险、不确定性分别给来源；保护个人/协作者资料，不用 C15 自动提交决定或推进执行；最后回到 C13 原生记录，之后执行仍走 C06 原准入。
- **状态边界**：S-D 未执行；不授权新增人员数据采集或个体排名，不创造评价数据库/综合评分，不代表成本、价值或长期绩效已实测。
- **独立复核** `[CLEAR]`：确认 C13 原记录预登记口径、零/缺测区分、样本可比性、成本质量分别归因、个人数据停止条件，以及建议/决定/执行分离，未见不当排名或新增权威。
- **验证/审阅**：`git diff --check`、`scripts/project_check.py` 通过；`plan_coverage_probe.py` `drifted=false`、方案引用缺失 0、主要矩阵 `CONSISTENT`。

## 2026-11-07 · C11 多模态创作与交付验收合同

- **缺口**：C11 有创作、技术质检和交付职责，但仍需把素材权利、模型外发、可编辑源件、发布授权与撤回留存串成单场景验收。
- **修订**：在 S-E 增加目标合同，覆盖资产来源/许可、数据分级与外发路由、生成出处与版本哈希、技术/无障碍质检、人像与误导风险、私有/协作/外部/公开交付区分、独立发布批准及平台回执、纠错撤回和留存。修正覆盖表的场景计数为五场景。
- **状态边界**：仅规划合同，未读取真实素材、调用生成模型、接入外部服务或发布内容；不创建新的素材主库、权利台账或发布控制面。真实场景仍须权利责任人批准并完成原系统验收。
- **独立复核** `[CLEAR]`：复核确认素材逐项权利范围与不明素材隔离、分类/后端版本/外发条件、生成来源与可编辑源件、技术与人工/无障碍质检、人像/声音与事实核验、分层发布批准及平台回执、撤回/留存证据均有明确门槛；与 C01/C02/C04/C07/C08/C11/C13 职责相符，未发现新素材库、权利账或发布控制面。
- **验证**：`git diff --check`、`scripts/project_check.py` 通过（61 项候选任务、DAG、来源、文档和 shell syntax）；`plan_coverage_probe.py --json` 为 `drifted=false`、缺失引用 0、sheet/action/metrics 均 `CONSISTENT`，计数过度声明 0。

## 2026-11-07 · D-H 首个家庭域候选实例化门

- **缺口**：部署全景已给出家庭域管理/常驻服务、个人数据/备份、家居设备和 AI 工作台等形态，但只有 D-L 有五面实例化验收卡；D-H 尚无从候选走到可登记的门槛。
- **修订**：增加 D-H“管理与常驻服务”首个评估顺序及成员/物理身份、owner/主体/范围、真实网络流、安装/运行/故障责任、数据/备份/恢复五面证据要求。明确资产、锚点、fleet 清单仅用于发现差异，不能合表；没有证据则不指定或登记成员。
- **状态边界**：仅补验收门，不选定 mini/MBP/Studio 或服务成员，不读家庭网络、不扫描端口、不改服务/网络/启动配置，不迁移数据、不创建新清单或控制面。
- **独立复核** `[CLEAR]`：确认五面证据与 D-L 结构一致且适配家庭服务；各清单只作候选发现，不互相替代。未指定成员或部署事实，明确网络/设备/内容操作未获授权，无缺面。
- **验证**：隔离 worktree 中 `git diff --check`、`scripts/project_check.py`（61 项候选任务）通过；`plan_coverage_probe.py --json` 为 `drifted=false`、`missing_references=0`，sheet/action/metrics 均 `CONSISTENT`。只把已核对的两处增量回填主工作树，未提交或发布。

## 2026-11-07 · 网络互通矩阵的控制、外发与观测流补齐

- **独立覆盖审计** `[ITERATE → CLEAR]`：首轮发现 C06 沙箱任务控制、工作负载到 Z-E 代理的发起方向、家庭控制主体到 HA 的方向未列；C08 观测目标和 Z-X 数据 API 范围过宽。修订后复审确认无实质性残缺。
- **修订**：明确 worker 主动拉取获准任务（票据绑定 worker/任务/数据级别/动作/租约）；输入/产物提交到 C06 原生结果入口，worker 不写 C08 投影；家庭主体按实际区和 HA API 限定；外发拆成工作负载→Z-E 代理、Z-E→精确目的端并禁止直连绕行；C08 仅逐域读取原生只读事件/结果 API，不回写源状态。响应只沿原请求会话返回。
- **状态边界**：修订仅为架构允许意图，未更改防火墙、路由、代理、HA 或 worker；不表示任何流当前已放通或已经测试。
- **独立复核与验证**：隔离 worktree 两轮独立覆盖审阅：首轮 `[ITERATE]`、修订后 `[CLEAR]`；`git diff --check`、`scripts/project_check.py`（61 项候选任务）、`plan_coverage_probe.py --json` 均通过，摘要 `drifted=false`、引用缺失 0、sheet/action/metrics `CONSISTENT`，过度声明 0。只回填已比较的文档/进度增量，未提交或发布。

## 2026-11-07 · D-C 云端自管实例与外部能力分界门

- **缺口**：D-C 候选形态已按账号/地域分列管理入口、工作负载、归档、知识服务和外部能力引用；但缺少实例登记门来区分自管 account-region 工作负载与供应商托管的 SaaS/API。
- **修订**：新增“首个候选实例选择与登记门”，按最小 account/tenant + region 分开实例，明确五面证据：资源身份、owner/主体/凭据/费用、网络暴露与互通、制品/环境/运行、数据留存/备份/恢复。明确外部 API 不成为集群成员，无合格对象时记录 `NO_REGISTERABLE_CANDIDATE`。
- **状态边界**：仅设计验收门；未登录供应商、未读账号/凭据值、未创建或变更云资源、不启用费用/权限，不建立第二资源清单或成本账。
- **独立复核** `[CLEAR]`：确认 account-region 边界、自管资源与外部 SaaS/API 分离、五面证据及原权威回写要求齐备；不授权供应商登录或资源变更，无新增清单/成本台账。
- **验证**：隔离 worktree 中 `git diff --check`、`scripts/project_check.py`（61 项候选任务）及 `plan_coverage_probe.py --json` 通过；`drifted=false`、引用缺失 0，sheet/action/metrics `CONSISTENT`。只回填已审阅的 D-C 增量，未提交或发布。

## 2026-11-07 · D-L 首个基础实例形态选择门

- **缺口**：D-L 已有实例五面门，但首个评估候选没有选择顺序；并且全景表中的管理中转、个人资料知识、独立实验设备等形态不能被简化成两选一的穷尽清单。
- **修订**：限定首轮选择只针对基础设施/执行实例，在计算/浏览器/任务执行与备份/恢复基础设施中按已获准真实需求二选一；分别要求原生工作项/owner/准入调度，或数据 owner/保护范围/恢复目标/隔离恢复方案。明确管理中转是后续支撑、资料知识需来源和摄入许可、实验设备走 C12 专项，仍保留候选但不进本轮分母。未选或证据不足记 `NO_REGISTERABLE_CANDIDATE`，不列主机、不造候选账、不把 PBS/infra 与 Bot 混并；选中后仍走原五面门。
- **独立复核** `[CLEAR]`：首轮范围、延后候选及其依赖清晰；不预选实物，不扩大授权，不将规划描述成部署，继续引用原工作/数据权威记录。
- **验证**：隔离 worktree 与主工作树均通过 `git diff --check`、`scripts/project_check.py`（61 项候选任务）及 `plan_coverage_probe.py --json`；覆盖摘要 `drifted=false`、方案引用缺失 0、sheet/action 一致、指标锚点连接 26、过度声明 0。未提交、推送或部署。

## 2026-11-07 · C04 身份、凭据、证书与服务授权生命周期合同

- **缺口**：U07 的只读审计显示主体、consumer、授权范围、服务端准入和撤销证明未形成完整链；单有 secret registry、Keychain、SSH alias 或 hook 不能证明某个服务动作获准。
- **修订**：在证据与场景文档增加 C04 横切目标合同，覆盖 principal/委托、账号停用/退役、范围与期限、秘密/证书引用及 consumer、目标服务实际授权、消费隔离、轮换与提供方撤销、证书信任/吊销和原生证据关联；规定合成正反用例与 `UNLINKED`/`UNPROVABLE` 处理，并将 U07 保持为未验收。
- **安全边界**：禁止秘密值进入合同/回执；不新建身份目录、秘密库、审批系统或授权 ID。当前不读取/修改 registry 值，不执行自定义 `rotate_cmd`，不访问供应商账户或操作真实凭据；真实动作必须另有覆盖具体目标的原生授权。
- **独立复核** `[CLEAR]`：确认覆盖 U07 所需主体、账号、consumer、服务端、轮换撤销及证书链；未把 secretctl/hook 当成服务端授权，没有越权或新增事实权威。
- **验证**：`git diff --check`、`scripts/project_check.py`（61 项候选任务）及 `plan_coverage_probe.py --json` 通过；`drifted=false`、引用缺失 0、sheet/action 一致、指标锚点连接 26、过度声明 0。未执行软件测试、真实凭据操作或部署；未提交或推送。
- **原生准入复核**：只读 `agent-workflow status --json` 退出码 1、`ok=false`，仍列 2 条 `active` run；随后 `observe --json` 为 `ok=false / escalate`、9 项 findings。未 claim/start、清理锁、关闭/接管 run 或修改 Workspace；跨仓产品实施继续受原生观察器阻断。

## 2026-11-07 · S-B 应用开发与多环境交付验收切片合同

- **缺口**：S-B 只有流程总览；FIB-05 虽要求一条首批纵向来源链，但 Dashboard 投影/CI 绿/发布器健康不能证明一般应用从源码、构建到多环境运行的完整交付能力。
- **修订**：增加目标验收切片，绑定原生需求/授权、源码与 CI run、可取回校验的 artifact digest、dev/test/stage/prod 环境批准、同一摘要提升、实际启动字节/配置/进程/状态根、功能与权限正反例、业务 owner 接受和原部署系统回滚；并规定最小证据包及缺键 `UNLINKED`、签名能力缺失 `UNPROVEN`。
- **独立复核** `[CLEAR]`：确认覆盖源码→构建→制品→环境→实例→授权功能→业务接受→回滚；CI/C06/C07 writer、C04 凭据引用、C03 网络权威分离。未新建发布账或权限入口。
- **验证**：`git diff --check`、`scripts/project_check.py`（61 项候选任务）及 `plan_coverage_probe.py --json` 通过；`drifted=false`、引用缺失 0、sheet/action 一致、指标锚点连接 26、过度声明 0。未运行构建、软件测试、真实部署或回滚演练；目标仓/环境未选，不代表交付链已验收。
- **原生准入复核**：只读 `status --json` 仍为 `ok=false`（2 active runs、7 expired locks、0 live locks）；`observe --json` 为 `ok=false / escalate`、9 findings。未处置他人 run/锁或触发正式工作。

## 2026-11-07 · C09 知识摄入、权限召回与遗忘传播合同

- **缺口**：U06 的读数能指出当前燃料、默认/override 召回和域摄入不可判，但没有一张独立合同规定如何验证逐来源权限、默认运行环境和删除后备份恢复不复活。
- **修订**：增加 C09 横切验收合同，按来源/许可、摄入 lineage、主体与数据域隔离、默认召回、来源级空/缺失/不可读、更新/撤回/删除传播、缓存与备份恢复 tombstone、防复活及人工知识接受逐面验收；状态沿用原来源定义，缺键/不可读不折为成功。
- **当前状态**：U06 保持未验收；`LIVE_ONLY_UNDER_OVERRIDE` 不等于默认 live，ingest `UNREADABLE` 不等于空或无暴露。合同不授权真实资料读写、索引重建/删除或跨域操作，不新增索引、ACL、身份或 dispatcher。
- **独立复核** `[CLEAR]`：确认逐源访问在召回前过滤，拒绝不泄露片段和命中数，删除/更正延伸到缓存及恢复副本，当前和目标清楚分离，未复制权威或使用错误状态。
- **验证**：`git diff --check`、`scripts/project_check.py`（61 项候选任务）及 `plan_coverage_probe.py --json` 通过；`drifted=false`、引用缺失 0、sheet/action 一致、指标锚点连接 26、过度声明 0。未运行软件测试或真实资料场景。
- **原生准入复核**：只读状态仍为 `ok=false`（2 active runs、7 expired locks、0 live locks）；`observe`=`escalate`（9 findings）。没有关闭/接管 run 或清锁。

## 2026-11-07 · C01 数据保护、备份与恢复验收合同

- **缺口**：U04/U10 仍缺当前 NAS/备份设备、覆盖范围和实际可恢复性的权威回执；文件存在、同步完成、RAID 或历史恢复记录均不足以证明业务数据可恢复。
- **修订**：增加 C01 跨域目标合同，要求原 owner 先定数据范围、分类、保留和 RPO/RTO，再追踪原生作业、独立故障域、备份身份/密钥引用、隔离恢复、文件/数据库/应用一致性、业务接受及旧介质退役门。明确写、删、恢复角色隔离，并用合成集覆盖缺件、损坏、旧版本、密钥不可用和部分恢复。
- **授权边界**：不选设备、RAID、迁移或采购方案；未登录 NAS/PBS、未读真实内容、未改阵列/网络、未创建副本/运行恢复或退役旧介质。具体域 owner 和原生授权仍是实施前置。
- **独立复核** `[CLEAR]`：确认不混淆 RAID/同步与独立备份、恢复目标由 owner 定义、隔离演练和业务级恢复证据齐备；与 C09 的 tombstone/恢复防复活合同一致，未把候选设备写成已部署事实。
- **验证**：`git diff --check`、`scripts/project_check.py`（61 项候选任务）及 `plan_coverage_probe.py --json` 通过；`drifted=false`、引用缺失 0、sheet/action 一致、指标锚点连接 26、过度声明 0。未运行软件测试或真实恢复演练。
- **原生准入复核**：只读 `status --json` 仍为 `ok=false`（2 active runs、7 expired locks、0 live locks）；`observe --json` 为 `ok=false / escalate`、9 findings。没有创建正式任务、处置他人 run/锁或写 Workspace。

## 2026-11-07 · C02 算力中心声明状态续核

- **缺口**：中心目录已说明模型/后端职责，但现有实例声明的观测新鲜度、跨登记表差集与探测许可仍需一份同刻读数；离线声明不能代替运行可用性或受管路由验收。
- **续核**：本机以 `/opt/homebrew/bin/python3.13 scripts/compute_capability_probe.py --json` 离线运行，未启用 `--probe-usability`；只输出摘要字段，不保存含资产明细的原始 JSON。探针生成时间 `2026-11-06T21:18:35Z`（2026-11-07 05:18 CST）：29 项资产声明、12 项获准探测候选、17 项不授权探测；锚点 17 项、未锚定族 0；覆盖差集 30、注册表差集 9；资产声明中 27/29 的观测时间超过 24 小时；来源可读、声明漂移 0。
- **规划更新**：C02 中心目录与 U10 补入本次读数及口径限制；未将配置声明解释成机器在线、模型可用、质量/费用已知、备份可恢复或路由验收。实例差集、过期观测及授权仍由各原 owner 裁决；网络探测和推理请求留待原生准入与明确目标授权。
- **独立复核** `[CLEAR]`：逐项核对探针生成时间、UTC/CST 换算、12/17 探测授权分桶、24h 资产 TTL 和其他汇总字段；确认离线模式未探测网络，文档未声称节点在线、模型/路由可用、费用已知或备份可恢复。
- **验证**：`git diff --check` 通过；`scripts/project_check.py` 通过（61 项候选任务、DAG、来源/文档与 shell 语法）；`plan_coverage_probe.py --json` 的汇总 `drifted=false`、引用缺失 0、action page / task file 均 `CONSISTENT`、指标锚点连接 26、过度声明 0。未运行软件测试、连通性探测、推理请求或部署；未提交、推送。
- **原生准入复核**：Workspace 原生只读 `status --json` 为 `ok=false`，2 条 active runs、0 个 live locks；`observe --json` 为 `ok=false / escalate`、9 项 findings。未 claim/start、处置 run/锁或写 Workspace。

## 2026-11-07 · C03 MBP 出口诊断语义续核

- **现场读数**：MBP 上以 `bash scripts/mbp-nat-anchor.sh` 执行本机只读诊断（05:23:45 CST），只输出脱敏字段。锚点规则接口 `en10` 存在，实验网地址 `192.168.77.2` 也在 `en10`；默认出口接口为 `en11`；`net.inet.ip.forwarding=0`。命令 exit 0，却报“规则绑定的接口均存在，NAT 预期有效”。
- **根因与影响**：旧脚本将“规则引用接口仍存在”当成 NAT 可用判据，没有把 forwarding 与出口路由纳入裁决。实际输出已显示 forwarding=0，exit 0 是误导性 PASS。已修正为分别识别 `nat on X` 与转换地址 `-> (Y)`，逐个检查两者接口存在性，只检查 NAT 出口 `X` 是否包含当前默认路由接口，并要求 forwarding=1；无法读取/解析时失败关闭。即使 exit 0，也只表示本机可读前置条件相符，不证明 PF 已加载或 VM 实际转发。
- **现场复验与架构更新**：修正后 05:27、05:34:58 CST 两次本机复测均 exit 1，点名默认路由 `en11` 不在 NAT 出口集合 `{en10}` 且 forwarding=0；C03/U01 已记录旧误报与新裁决。单位网和 VM 真实数据面仍未核，后续需在原生授权目标分别验路由、防火墙、PF 与 VM 出网。
- **授权边界**：未改路由、防火墙、转发、锚点或 VM 网关；未执行 WISP preflight。按检查时的旧源码，它会对候选网关及公网 DNS 发 ICMP 探测、执行 SSH 读取；SSH 使用 `StrictHostKeyChecking=accept-new` 可能写 known_hosts，失败分支还执行 `arp -d` 清理本机 ARP 缓存。该段明确是修订前状态；未运行这些网络探测或远端命令。未提交或推送。
- **独立复核**：C03 现场证据首轮复核指出 preflight 未执行理由需完整包含 ping、ARP 清理与 SSH known_hosts 副作用；现已补充，并修正 preflight 与相关文档。最终复审待回。

## 2026-11-07 · WISP 前置核验的本机副作用收敛

- **缺口**：`scripts/wisp-preflight.sh` 原自称只读，但失败重试会 `arp -d` 清本机 ARP 缓存，SSH `StrictHostKeyChecking=accept-new` 可接受并写入未知主机密钥；同时脚本会主动 ping 候选网关/公网 DNS 并执行 SSH 读取。
- **修订**：移除 ARP 清理与自动重试；SSH 设为 `StrictHostKeyChecking=yes`、`UpdateHostkeys=no`，仅使用已登记主机密钥，未知/变更指纹时失败关闭。保留必要主动 ping/SSH 读取，并将契约改为“无本机缓存/信任/配置写入的主动网络预检”，不称作纯文件读取。
- **文档同步**：START_HERE、NEXT-PLAN、USER-ACTIONS、WISP-CUTOVER、GLOBAL-ITERATION-PLAN、SYNC-RETROSPECTIVE 与本进度页更新了运行前提和副作用边界；需要现场确认目标网络与已登记 SSH 指纹，结果失败/不可判不能推导节点离线。
- **语义修订**：网关和 VM 的 ICMP 无响应只记录为本次未响应，不推断离线/未接线；实验网接口按持有 `LAB_IP` 的实际接口解析，不硬编码接口名；公网地址结果只代表 ICMP；PVE 配置、集群/VM 防火墙、forwarding、HTTP、备份和快照读取失败/空值均不折成不存在或成功，未知状态阻断退出。VM ICMP 未响应为 WARN，后续 SSH/HTTP 仍可证明具体能力。`policy_out=DROP` 下任意 OUT 规则不再判 PASS；近期备份文件仅作为候选，不称作回滚点。exit 0 仅代表本轮阻断检查无 FAIL，不构成修改授权。
- **NAT 规则解析修订**：先剥离 `#` 注释，再仅匹配以活动 `nat on` 开始的规则；锚点文件读失败/空文件不再继续判为前置条件一致。
- **验证**：两份脚本 `bash -n`、`git diff --check`、`scripts/project_check.py`（61 项候选任务）及 `plan_coverage_probe.py --json` 通过。未运行软件测试、WISP preflight、ping、SSH 或远端命令；未提交、推送。静态检查回执见 `.omo/evidence/wisp-preflight-unknown-prerequisites-20261107.json`。
- **独立复核**：修订后的最终复审待回。

## 2026-11-07 05:55 CST · C08 LaunchAgent 盘点失败语义与 SSH 信任边界复修

- **审阅发现**：独立代码复审发现 LaunchAgent 目录枚举失败会折成 0 个 plist（shell 管道吞掉 `find` 状态；Python `Path.glob` 对扫描错误不可靠），可能引入假读数。另发现只读盘点的 SSH 调用使用默认 host-key 更新行为，且将任意非零结果概括为连接/认证失败。
- **修订**：`mini_inventory.sh` 用无管道的 `find` 命令替换检查枚举退出状态，目录不存在/扫描失败均报 `UNJUDGEABLE`；实际 SSH 与本地 `ssh -G` 均要求 `StrictHostKeyChecking=yes`、`UpdateHostkeys=no`，未知/变更密钥不自动接受；SSH 非零改报连接/认证/远端命令原因未判。`runtime_snapshot_audit.py` 改用 `os.scandir` 并在 `OSError` 时返回 `None`，不折成空清单。
- **验证**：现有合同测试注入 fake `find` 失败和 `os.scandir` 权限错误；`python3 -B -m unittest tests.test_daily_readings tests.test_runtime_snapshot_audit tests.test_agents_md_contracts` 实跑 90 项通过、1 项既有条件跳过；`bash -n scripts/mini_inventory.sh`、`git diff --check`、`scripts/project_check.py`（61 项）通过。未运行真实 `mini_inventory.sh`、SSH、网络、LaunchAgent 控制或状态写入。
- **独立复核** `[CLEAR / APPROVE]`：枚举失败不折零、SSH 主机密钥策略及错误表述通过复审；重复 `import os` 已清理。报告 `.omo/evidence/review_c08_dirty_changes-code-review.md`。

## 2026-11-07 · 家庭单位v3规划整合与用户现况覆盖

- **输入**：`home-office-platform-final-agent-kit.zip`（3.0-final），SHA-256 `3a6c36b3bdba4b1df06dbdbd652b954c68fefa3f8156720df1245564b03f2102`；38项文件摘要匹配，包内代码未执行。原件/展开仅本地忽略目录；独立来源元数据不改旧六源准入摘要。
- **约束**：用户明确原架构不变，并确认双Studio已迁单位、新主机未到、家庭Mini/HA暂不迁移。保留原三域/七池/十五中心、唯一writer、原Broker；Studio只补迁后证据，新主机安装待到货，家庭迁移延期。
- **产物**：新增 `HOME_OFFICE_V3_INTEGRATION.md` 和 `HOME_OFFICE_V3_TASK_CROSSWALK.md`，穷尽29项新来源任务与61项旧候选的适用性；更新全景、部署、算力专项、中心、START_HERE/NEXT-PLAN及原落地计划入口。明确bot-05/PBS身份冲突、首次业务写入前恢复门、HA原位修复与迁移分支、双Studio同址故障域。
- **边界**：不导入包内planned为真实状态，不新建活跃设备/任务账，不修改现场资产/地址，不执行远端、安装、搬迁、设备操作或发布；未提交推送。文档整合不结项FIB/实机部署。
- **验证与复审** `[CLEAR]`：压缩包及38文件摘要匹配；29任务DAG无环，逐项输入/产出/验收无缺失，61项旧候选各映射一次；`project_check.py`通过，计划覆盖`drifted=false`、引用缺失0、action/actions/metrics均一致；`git diff --check`通过。独立复审确认原架构、用户补充、历史/目标分离及原生权威边界正确。

## 2026-11-07 · HOP3/S00 双Studio迁后来源关联

- **结果**：当前assets/anchors中的studio与unit-studio均为work_lab；各自通过asset_ref/fleet ID关联单位Ops和fleet，锚点身份值分别与Ops历史记录相等，原观测日期2026-11-06/11-02。逻辑studio-a/b角色未自动绑定。
- **现场前置**：两个现有单位SSH别名的`ssh -G`本地预检均exit255，原因`No user exists for uid 501`；未发起远端连接。原资产allowed_actions为空，未绕过collector范围。没有刷新实机字段或把旧模型盘/服务注记当当前故障。
- **证据与审阅** `[CLEAR]`：`.omo/evidence/home-office-v3-studio-source-reconcile.json`（0600），保存四来源文件摘要与脱敏关联结果，不保存物理身份明文。独立复审确认来源摘要及相等关系、用户报告/现场分离与授权边界；S00只完成本机静态补证，现场身份、服务、备份和恢复仍未验收。

## 2026-11-07 · HOP3/T00 执行工具离线采用审阅

- **实测**：隔离临时副本中validator exit0/valid=true（明确无runtime验证），42项unittest全部通过；仅临时夹具操作，无collector、Ansible或实机命令。
- **采用阻断**：collector含本仓禁用的POSIX超时等待形状；renderer尚未把ops节点严格限定为ops-01，身份/hostkey布尔确认不是当前目标身份与授权证明。保留原归档，不部署包工具，后续按原L1流程适配。
- **范围**：不安装依赖、不运行become/apt、不修改生产清单；补充来源索引记录本次离线验证，既有六源冻结索引不动。

## 2026-11-07 · HOP3/T01 Linux只读采集器适配候选

- **实现**：隔离worktree新增`ops/home-office/collect_host.py`、README、12项hermetic合同；现有`_bounded_read.run_bounded`新增可选流式合并输出上限。默认分支保留；超时/超限关闭私有进程组，失败不会当成功；固定允许命令、未知CPU特性为null、machine-id只hash，网络/PVE默认不采，不SSH/sudo/写业务状态。
- **独立复审** `[CLEAR / APPROVE]`：`.omo/evidence/hop3-linux-collector-code-review.md`；额外合成子孙进程清理验证通过。四文件已核原主树helper未被并行改动后按字节回填，其他脏改动保留。
- **验证**：主树44项定向合同全部通过；`project_check.py`61项与`git diff --check`通过；原归档未修改。未做Linux真实盘点/远端/部署、未commit/push。T01现场验收与renderer采用缺口继续保留。

## 2026-11-07 · HOP3/T05–T07 离线部署清单生成器候选

- **实现**：独立worktree新增`ops/home-office/render_inventory.py`、24项hermetic合同，README仅追加；固定4目标，绑定原字节摘要/原anchors机器ID/采证时效/虚拟化/known_hosts，重复地址、锚点与克隆机器ID拒绝；仅stdout候选无文件写入/SSH/Ansible。
- **审阅** `[CLEAR / APPROVE]`：`.omo/evidence/hop3-inventory-code-review.md`。同host多key保守拒绝与信任路径字符限制明确记录；候选不等于实时认证/部署批准，原playbook执行前身份门仍需适配。
- **验证**：隔离46项定向合同通过；三文件字节相等回填主树，原README前文保留；主树68项整合合同全部通过，`project_check.py`61项与diff检查通过。未运行真实采集/远端/配置/部署，无commit/push，未改归档包或原清单。

## 2026-11-07 · HOP3/T05–T07 执行前核验与Ubuntu最小基线候选

- **实现**：新增controller verifier、目标只读preflight、Ubuntu基线playbook及28项合同；完整候选/source/trust/runtime先核，unprivileged raw取当前machine-id摘要/hostname/Ubuntu/virt/PVE/目录/guest通道，再重核来源与现场。关闭facts与全局become；check模式仅执行身份门，配置块整体跳过。正常模式只处理三个基础包、缺失的`/srv/apps`与已核guest的QGA；已有目录元数据守恒、guest active均有执行后断言。
- **复盘修复**：独立复审发现collector的裸机none/rc1与consumer合同不可能相接。仅固定命令完整执行、strict rc1/none/空stderr/无超限才保留可核nonzero读数，其余失败不放行；ops合同通过实际collector生产者进入renderer/verifier。补拒绝unknown kernel；夹具时钟按报告对齐，不放宽生产时效；目标virt的stderr保留，错误诊断不折为正常裸机。
- **独立审阅** `[CLEAR / APPROVE]`：`.omo/evidence/hop3-baseline-code-review.md`。七文件按字节回填，原README前文保留，renderer/helper只读依赖未改，共享主树其他改动保留。
- **验证**：主树98项定向合同全部通过（26.631秒）；project_check61项与diff检查通过；计划覆盖drifted=false、引用缺失0。隔离Ansible Core2.22.0、空inventory语法通过；只含首个localhost门及断言的合成play正常ok2/changed0，额外SSH关闭host-key参数在首门exit2拒绝，为预期负例。未执行任何remote/raw/config任务；该Ansible版本不是生产选型。
- **边界与后续**：新主机未到，两个Studio已迁单位但服务/备份仍需原owner现场核验；家庭Mini/HA原位且迁移延期。实际Ubuntu安装、QGA功能、备份恢复及业务交付仍未验收；下一步为到货验机与原锚点/信任登记后的小批实机验证。无commit/push/部署；回执`.omo/evidence/hop3-baseline-integration.json`。

## 2026-11-07 · HOP3/S00 Studio迁后来源、历史配置与原Ops接入修复

- **位置已对齐**：fleet-ops原清单studio-01.zone由home改lab，并追加用户位置来源；只回填hosts.toml/generated/nodes.json，另外28台不变，目标连接/身份字段不变，SSH/Ansible生成物字节一致。独立复审CLEAR，主树生成器check与16项inventory合同通过，无commit/push/远端。
- **本机证据**：严格ssh-G仍在本地因UID501无用户名映射失败，两Studio未连接；Ops库旧heartbeat/is_online不作当前活体证据。3份历史配置包摘要匹配、成员全部可读，但机器来源未证；现有本机异机拉取/恢复回执缺失，不能验收当前双Studio独立恢复。bootstrap软链合同已核，不误判远端路径失配。
- **实际缺口与修复**：原Ops忽略节点ssh_user/key_path并只读Linux/proc；隔离候选新增共用Linux/Darwin协议，支持动态页大小，严格SSH信任，失败null。unknown贯穿main/DB/dashboard/SwiftBar，不造离线/恢复翻转；静态upsert不再刷成功心跳。补系统解释器与孤立模块导入，未知/格式/非有限数值边界已覆盖，热阈值和动作保持。
- **验证/复审**：系统Python3.9.6，152项定向整合合同PASS（10.756s），shell语法/diff PASS；独立复核CLEAR。3份包只读审计、fleet差异与代码修复分别有独立review；不把候选/历史包完整性当成实机业务验收。
- **发布界限**：Ops LaunchAgent指向主树且shell逐周期重读，故本次10文件修复只留managed worktree与已核摘要的本地源码overlay；主树记录的10项原字节基线未改。未运行真实Ops cycle/SSH/ping/nc/通知/热控/部署。manifest与阶段回执见`.omo/evidence/hop3-studio-ops-candidate-manifest-20261107.json`、`hop3-studio-stage-20261107.json`；恢复正常用户上下文或明确已授权入口后再做现场/原生发布核验。新主机未到，家庭Mini/HA不迁移，整体目标继续未完成。

## 2026-11-07 · 全面落地执行前沿与重复阻断审计

- **范围未缩小**：逐项审计29个HOP3任务与原61候选；45项可关联新包，16项无直接等价但继续保留原验收目标，未用离线候选替代全面运行交付。独立审计结论NO_SAFE_RUNTIME_ACTION；本轮没有新增runtime交付。
- **本轮原生实测**：Workspace原bin/agent-workflow.py的status/observe均exit1、ok=false；408条run中4 active，0 live锁、6 stale锁；观察器escalate，8 findings（6 expired_lock、2 active_run_missing_locks）。没有本目标已授权FIB02/BET286可接续active匹配；未bootstrap/start/claim、清锁、close或接管，未写Workspace。不能从本地候选runtime_task_ref为空外推原Broker无工作。
- **同因连续复现**：两Studio严格host-key的本地ssh-G再次各255，仍No user exists for uid501，未连接远端；与原S00来源关联及上一轮访问审计构成至少连续三轮相同执行上下文阻断。此前已发执行入口问题，无回答不视为授权或恢复。
- **家庭与硬件**：本机既有home-agent候选路径不可用，HA当前实例/地址未核，不扫网、不猜旧IP；家庭Mini/HA迁移延期保持。新主机按用户最后报告未到，不能执行其安装。不能用新门禁、重复说明书或重复合成测试冒充实交。
- **解锁后的实际顺序**：恢复原授权可用上下文后，先做S00及既有UM870的T01/T02/T06，不必等待新主机；产品进入原Broker获准工作；HA先取原权威入口；到货后再验机安装。已审Ops源码overlay仍未发布，需原运维受控窗口。
- **证据**：.omo/evidence/hop3-runtime-blocker-audit-20261107T005852Z.json；逐项审计 .omo/evidence/hop3-next-action-audit-20261107T005852Z.md。整体完成未获证明，所有已有代码/回执与其他工作树改动保留。

## 2026-11-07 · HOP3 本地备份工具与算力动作边界修复

- **落地**：9 个已独立审阅文件按摘要回填；备份链新增只读 verify-only、有界正规文件/流式摘要、严格 SSH、原子 last-sync，健康状态保留自报/UNKNOWN；算力探针按域/策略/动作三重校验，直接调用再次拒绝未授权输入。原清单、权限与调度不变，无真实同步/部署/提交。
- **验证**：主树备份相关 147 项通过（系统 Python3.9.6，15.839s）；算力 99 项通过（Python3.13，最终 SSH guard 命中0）。独立审查 CLEAR/APPROVE，空 root P2 已修，未解决发现0。早期未替身 SSH/默认home测试缺口如实保留在回执，旧测试已改为隔离输入，没有排除测试求绿。
- **实际只读读回**：现有3份历史配置包摘要全部一致，前后内容/集合/mode/mtime不变；来源、故障域、覆盖和恢复仍未知/未验证。已审Ops overlay仍未发布，当前本地修复不解除实机执行条件；新主机未到，家庭Mini/HA不迁。
- **回执与后续**：`.omo/evidence/hop3-local-tools-integration-20261107.json`；按原owner发布完整依赖、做真实同步/独立恢复和Studio迁后现场验收，整体目标继续未完成。

附加检查：项目筹备检查61项及diff检查通过；规划覆盖读数另报 `drifted=true`（6个探针未登记、41个面未匹配sweep，引用缺失0）。该读数保留原JSON，不据退出码0声称全仓全绿；本轮未修改相关登记表或sweep，待其原owner核对。

## 2026-11-23 · 两地舰队状态整理与接续规划

- **用户补充事实（含本轮进一步澄清）**：MBP已回家，6台尚未上线的主机确认为3台285H、2台235H、1台UM870；用户休假几天在家配置，配置完成后用于单位，不是家庭常驻节点。单位现留双Studio、1台M4 Pro、1台i9、1台x99、10台bot（含2台新未初始化）及1台NAS。只记录用户报告的物理放置/数量，不推导在线、身份绑定或网络和数据授权。
- **本轮整理**：新增 `docs/2026-11-23-FLEET-CURRENT-STATE.md`，将61项旧候选、29项HOP3及58项V6.1口径分开，保留原正式状态权威；在 `docs/START_HERE.md` 与 `.omo/STATE.md` 前置当前导航及历史时效说明。网络与安装后续统一接至 `docs/2026-11-23-FLEET-NETWORK-AND-INSTALL-PLAN.md`。
- **证据边界**：11月18日仓外审计58项为28 BLOCKED/24 PARTIAL/3 CONFLICT/3 UNKNOWN，全部UNBOUND，是历史部分复核；control-01身份、bot-05角色、源码/安装/运行权威、双Studio与生产恢复和业务价值缺口未据今天的位置报告解除。Fleet 34/29的历史口径已有解释，不重列为未解释故障。
- **工作树保护与冲突合并**：既有改动/index已在 `~/.local/state/work-agent/closeouts/20261123-fleet-planning-20261123T145233/` 保全。三个冲突现已合并，本轮新增暂存仅限 `config/machine-anchors.json`、`config/ports.json`、`tests/test_declared_count_audit.py`，其余既有改动继续保留。锚点/端口历史配置确有调整，原证据日期和UUID未现场重采证，不表示当前实物身份已核；未修改生产设备、网络或原生任务。
- **下一步与保留条件**：先确认暂存家中六台单位主机及单位十bot的逐台映射，再核两地接线和原授权管理路径；UM870旧磁盘/PVE/VM数据继续保护，六台现有磁盘与数据默认全部保留。真实服务、独立恢复和业务成果验收继续保留，不以本轮文档收口或定向测试代替。未commit/push，完整测试结果另记。
- **较晚原清单补证**：本轮只读fleet-ops `inventory/hosts.toml`：`infra-ops-01`登记active，notes记载一台235H于11月10日装Ubuntu26.04.1、CPU为ES/QS工程片、内存标称12G实显10Gi待核，并已配置单位固定77.31/第二网口DHCP、持久化IPforward/NAT及10秒`lab-egress-guard v2`；`exec-host-01`记载UM870既有PVE/VM101/102自启及vzdump，另有原HDD挪走后同盘子目录假冗余历史。这些来源记录不证明今天远端健康；“在家未上线”不等于未装系统，235H旧单位NAT/guard不得直接接家网复用。两台235H中哪台对应原记录仍待核，不推定另一台已装；285H预登记名/占位地址不当实物验收。
- **磁盘与用途边界**：用户已回答六台组合和回单位用途，但尚未回答磁盘数据保留问题，因此六台所有磁盘及现有数据默认全部保留，不授权擦盘。当前页、入口和状态已同步消除“逐型数量/第六台未确认”的旧描述；逐台物理身份与两台235H的原登记映射继续待核。单位舰队在家临时预配置不扩展数据域或跨域权限。
- **阶段工程验证**：4个模块220项合同全部通过，`scripts/project_check.py`退出0。`AGENTS.md:64`现役nodes声明6→7订正，与原Ops清单7nodes+8bot一致；本轮没有据此新增现网主机。完整Python3.15.2 unittest discover退出1：Ran4418 in248.075s，failures8、skipped7，全仓检查未通过。失败涉及AGENTS静态test计数两处漂移（28→33、42→43）及体积217867>112000；5个候选测试未接CI导致2条断言失败；gate_baseline两项与gate_semantics一项静态基线失败；Ops Engine标准库白名单漏signal/selectors一项失败。compute_capability_probe的coverage-gap/declaration-drift/registry-drift三面仅probe_sha256滞后，红码[4]/[5]/[2]、nonred[0,3]未变，人工面0漂、38match/3drift；signal/selectors已实证为标准库而固定白名单漏列，本轮未修这些代码/基线。原日志为本轮仓外保全目录下`full-unittest.log`。Python3.13.18仅复验原8个失败case，8/8同样失败、errors0/skips0，排除3.15特有因素；复验日志`/private/tmp/work-agent-8failures-py313-20261123.log`（0600），不称第二次完整套件运行。工程归因已通过原151文件备份与原HEAD1e8e5e5逐字比对：8项失败条件本轮前已有；原树有语法冲突，不能声称此前已实际运行得到8fail。未commit/push。

## 2026-11-23 · 站点自治全面方案与六台预配置手册

- **用户目标**：在已确认3台285H、2台235H、UM870暂放家中预配置后回单位的范围内，基于站内自治、出口可替换、本地自动DNS和Tailscale受控互联形成全面方案。
- **交付**：新增 `docs/2026-11-23-FLEET-SITE-AUTONOMY-MASTER-PLAN.md` 与 `docs/2026-11-23-FLEET-PRECONFIGURATION-RUNBOOK.md`；更新START_HERE、STATE、当前状态、第一版网络计划和infrastructure-landscape入口。本方案不替代原清单、ADR或正式任务状态。
- **设计内容**：CPE只接WAN、站点LAN/DHCP/DNS稳定；路由承载A/B/C分支；全部设备职责与系统候选、双站profile、名称/身份/服务分层、LAN与Tailnet权限、D0—D4、迁移/回退、存储与恢复、验收矩阵。保护原235H Ubuntu/NAT/guard、UM870 PVE/VM及所有未获擦除许可的数据；NAS历史冲突不推成容量事实。
- **独立审阅**：网络设计PASS，执行与证据边界CLEAR；修正设备处置R1—R4与路由A/B/C编号歧义，并澄清隔离预配置LAN可有唯一DHCP、家庭现网不得被新增DHCP影响。
- **实际验证**：文档本地链接/锚点、围栏、冲突标记和shell片段语法检查通过；`python3 -B scripts/project_check.py`返回PROJECT_CHECK_PASSED（筹备范围）；工作树及暂存diff格式检查通过，unmerged index为空。没有重复全套单测，前条8项失败仍保留。
- **执行边界**：未连接目标设备、写安装介质、安装系统、改Tailnet/路由/DNS/防火墙或执行恢复；未创建Task/Run/Claim，未commit/push。路由硬件/上游权限、逐机身份和盘级保留范围仍是具体执行前条件。

## 2026-11-23 · 统一总方案v3与首批装机Agent交接

- **来源整合**：将用户指定的五台235H/285H安装handoff纳入统一总方案v3，更新六台手册和入口。现有i9优先验证代表性任务，285h-02首批仅盘点保留，01/03为独立PVE候选，UM870保留既有系统；第二235H继续服从路由A/C或B/R3角色分支，不默认先装Ubuntu。
- **可执行任务文档**：新增 `docs/superpowers/plans/2026-11-23-fleet-install-agent-tasks.md` 与 `2026-11-23-fleet-install-agent-prompt.md`，拆为INSTALL-00—06；包含逐机目标合同、Ubuntu/PVE/guest预置矩阵、阶段/结果/预置证据、独立验收、阻断与回退。两文件是实施交接，不是正式Task/Run/Claim或安装成功回执。
- **具体基线**：新盘分区/VM预算受实测GiB约束；跨Intel/AMD恢复用双方实测兼容CPU基线及独立隔离目标；包准备、缓存、安装、启用、注册分别记录，不复制活身份或凭据。首批官方交互安装优先，旧renderer/Ansible/无人值守候选仍受其工程与目标门约束。
- **独立审阅与实际检查**：v3整合及新增执行包分别获独立CLEAR；本机11文档检查140个本地链接、6个锚点、9个shell片段语法、围栏和冲突标记均通过；project_check返回PROJECT_CHECK_PASSED（仅筹备范围），diff格式通过。额外修正STATE一处历史相对链接。既有完整4418项中的8项失败未重跑或改写为通过。
- **证据与后续授权**：整合前文档/index已保全至 `~/.local/state/work-agent/closeouts/20261123-unified-plan-20261123T154855/`；两ISO原字节SHA与官方匹配。用户随后明确授权准备新接入USB及预置材料，介质实际操作另记后续回执，不将此授权扩展到六台内置盘。未commit/push、未改正式清单或现场系统。

## 2026-11-23 · USB实际盘点、预置包写入与管理员认证交接

- **实际识别与保留**：四USB中两空64GB绑定Ubuntu/PVE启动盘候选；空32GB仅更名FLEETSETUP并拷材料，保留原FAT文件系统。另一支约32GB有工作资料，未格式化或复制其中内容；另有2TB Lexar外置SSD严格排除。
- **签名与来源**：Ubuntu的官方SHA256SUMS.gpg实际VALIDSIG通过，完整指纹与官方教程一致，签名清单与本地ISO摘要吻合；PVE官方HTTPS页SHA匹配，不虚构独立ISO签名。原规划回执不覆盖，较晚签名证据另存。
- **实际预置交付**：FLEETSETUP/FLEET-SETUP-20261123内28个文件（另有SHA256SUMS）从USB逐文件回读通过，283979字节；USB只读bundle校验器实际ok=true/checked28/errors0。包含具体包清单、两配置、Ubuntu/PVE人工配方、只读核验器、仅审阅autoinstall稿、候选公钥/验证材料、任务书与文档快照。未下载deb、未在目标机安装/启服务/注册Tailnet，没有自动apply或自动擦盘seed。
- **独立验证**：预置包9项fixture测试、Python/YAML形状、16段shell语法和独立审阅CLEAR；写盘helper v1经审查被拦下未执行，修正v2后作者与审阅人分别8项合成测试通过并CLEAR，本机实际两目标PLAN_OK。固定IOMedia实例与原空卷、写前排他回执、raw全流程deadline、失败进度和字节回读均纳入。
- **当前未完成的启动盘步骤**：macOS原生管理员授权调用返回-60007，尚未创建v2执行回执，未写两支启动盘。已打开本地Terminal一次性入口，必须由本机管理员在终端完成认证；不在聊天/日志索取密码。待真实写入、逐盘摘要回读及弹出后再更新成功状态，不把PLAN_OK算写盘通过。
- **交接与边界**：较晚入口 `docs/superpowers/plans/2026-11-23-usb-media-and-preload-handoff.md`；私有回执/源码/日志 `~/.local/state/work-agent/closeouts/20261123-usb-preparation/`。未进行x86实机启动/六台安装/内置盘写入，未commit/push或改现网。最终文档检查148链接/6锚点/9shell块通过，project_check仅筹备PASS，既有8项全仓失败仍保留。

## 2026-11-23 21:02:45 CST · 替代PVE32GB执行失败与CLI新版本待复核

- **历史接续**：上一节“未创建v2回执/待认证”为早期断点。之后Ubuntu64GB已写入、完整等长回读SHA一致并弹出；原PVE64GB两遍读数不稳，已停用弹出，不能作安装盘。原预置66regular文件已在MBP完整备份，资料盘新目录33文件读回通过；以上沿用各自原时刻证据，本次未重新全验。
- **替代批次真实结果**：本机认证已成功，`pve-replacement-v1.json`记录2026-11-23 21:02:32—21:02:45 CST实际执行，complete=false、state=FAILED、error_stage=RAW_OPEN_WRITE_1，total_written_confirmed=0、total_read_confirmed=0，worker_confirmed_exited=true。diskutil错误只保存了失败前缀，stdout/详情未捕获，根因未知；不猜成权限、占用或介质损坏，不重跑该失败入口。
- **当前介质状态**：替代盘原FAT仍在，但零确认写数不能推出所有字节从未变化，本次未取得原文件全SHA再验；PVE安装盘仍未制作完成。资料盘当前卷标仍ESD-USB，最终rename FLEET-SETUP待执行。
- **后续入口**：balenaEtcher已安装；CUA native pipe启动失败，未能点击，也未由界面启动新写盘。用户随后已选择继续修正CLI，replacement v2候选准备中，待独立复核和实际PLAN/范围核验后执行，当前没有新写盘。新版本须用全新回执/日志/入口，旧入口tee会截断原terminal.log，不重跑或覆盖旧证据。
- **本次状态整理**：更新介质handoff、START_HERE、STATE及私有handoff-status.json，以FAILED替换当前“等待认证/NOT_CREATED”等失实状态；保留早期日志与回执，不改index、不改冻结payload/proof、不触USB，不commit/push。独立检查结果另报，不预写通过。

## 2026-11-23 21:38:04 CST · 替代PVE v2两写后仍失败，原FAT已覆盖

- **实际执行**：v2代码/入口先独立CLEAR，21:21:28—21:21:29 CST实际root PLAN通过；随后`pve-replacement-v2.json`记录21:35:56—21:38:04 CST运行，complete=false、FAILED、error_stage=WRITE_PASS_CLOSED_2，错误`disk9s3: list GUID/type/size/mount differs from source GPT`。两写各1,706,178,560字节，fsync_supported/closed均true，总确认写3,412,357,120；两读0且SHA=null、ejected=false、worker已退出。
- **当前数据含义**：32GB目标的原FAT与原预置已被两写覆盖，不能把上一节v1零写时“原FAT仍在”继续作当前现况。两写不是完整SHA验收，PVE仍不可作已验安装盘；旧66文件MBP备份、资料盘新33文件回读证据保留，冻结payload/proof不改。
- **失败后只读与卸载**：root原生元信息回执`replacement-v2-postfailure-metadata.json`确认macOS把disk9s3以RW HFS挂到`/Volumes/PVE`。随后固定IOMedia4295099866实核后卸载返回0；卸载后完整sourceGPT布局guard实际通过，没有新raw写入。布局通过不补出数据SHA，未新增成功弹出或启动验收。
- **接续范围**：不重跑v1/v2失败入口；作者研究仅对固定设备临时DA mount-approval回调的v3恢复方案，不改全局/fstab，待验证后再决定执行。资料盘当前ESD-USB最终改名FLEET-SETUP仍待；六台内置盘安装/x86启动均未做。
- **本次状态同步**：只更新四入口和私有handoff-status.json，保留原v1/v2回执及历史；不改index、payload/proof、不触USB，不commit/push。检查与独立复读另报，不预写完成。


## 2026-11-23 21:48:11 CST · 替代PVE v3审阅及PLAN通过，原生认证待输入

- **当前接续**：`V3_REVIEWED_PLAN_OK_NATIVE_AUTH_PENDING`。v3代码、wrapper、21项fixture已独立CLEAR；root普通实际PLAN于21:48:09—21:48:11 CST通过，私有日志`pve-replacement-v3-root-plan.log`记PLAN_OK、写读0、未注册DA、未创建新执行回执。新`Create-PVE-32GB-v3.command`已启动，OS原生认证待用户输入，不能写成认证成功或制作完成。
- **已审执行边界**：固定IOMedia4295099866，临时DA回调只拒目标挂载、其他盘返回NULL；先实证NotPermitted且denied>=1再raw，两写/两读SHA/弹出后释放，硬30分钟deadline保留；不改全局/fstab。helper SHA256=`2bc2c760b6dd79e54dfb338ff15d52d92da757b8f20d3da71ab58a0ef73da1ce`。这些是设计/PLAN证据，尚无v3运行成功回执。
- **保留真实失败**：v2两写总3,412,357,120字节、原FAT/原预置已覆盖、读0/SHA空/未弹出，仍是最新已结束执行结果；卸载后布局guard通过不等于数据SHA。PVE尚不可作已验安装盘。即使用户回复done，仍等实际可读执行回执再判。
- **本次范围**：仅四状态入口与私有handoff-status.json；不改index、冻结payload/proof或USB，不commit/push。Ubuntu已验并弹出、MBP66文件备份和资料盘33文件回读沿用；ESD-USB最终改名及六台安装仍待。


## 2026-11-24 07:29:02 CST · 替代PVE v3两写两读匹配并安全弹出

- **真实终态**：已读取`pve-replacement-v3.json`，运行07:26:24—07:29:02 CST，complete=true、state=VERIFIED_EJECTED、stage=DA_GUARD_RELEASED_AFTER_EJECT。两写各1,706,178,560字节且fsync_supported/closed=true；两读各同长度、closed=true，两SHA均`4e88fe416df9b527624a175f24c9aa07c714d3332afb1ee3dbf3879573ef2c6c`，写/读累计分别3,412,357,120字节。回执SHA256=`93808ae09b909d96f5facf36766a0632b4a8abf24f902d6a80b717ef85a49a60`。
- **保护与完成范围**：mount_guard_functional_test=true、写前denied=1、ejected=true、guard弹出后释放=true、worker_confirmed_exited=true。介质字节校验通过；actual_x86_boot_test=false，目标安装NOT_RUN。旧v1/v2失败原样保留，不能沿用此前“待认证/尚无v3回执”为当前状态。
- **待收尾**：root另做资料盘旧33manifest复核与ESD-USB→FLEET-SETUP改名，本地payload/proof继续冻结，待明确改名完成后再更新交付快照。MBP66文件备份和资料盘33文件迁移读回沿用，本条不冒称重新全验。
- **状态同步范围**：仅四入口及私有handoff-status.json；不改index、不触USB或冻结payload/proof，不commit/push。实机启动、内置盘目标合同与六台安装验收继续交现场执行。


## 2026-11-24 07:31:04 CST · 资料盘完成改名，本地预置包进入最终更新

- **真实改名**：已读取`preload-final-rename.json`，complete=true；同一卷由ESD-USB改名FLEET-SETUP，挂载`/Volumes/FLEET-SETUP`。改名前后源包与USB原33文件逐一SHA通过、原根目录名称保留，仅卷标写入，不改原用户文件路径；未建立旧约6.8GB资料全内容SHA基线，不声称逐字节保全验收。
- **包的接续**：旧33文件预置包已在MBP另存归档及摘要，旧manifest/proof作为历史保留。按主执行人明确通知，仅更新本地payload的README、介质页、portable media字段、SOURCE-SNAPSHOT与SHA256SUMS；七份旧规划快照保留原来源时点。目录`FLEET-SETUP-20261123`保留批次ID，未新增秘密/私钥/活身份或自动擦盘seed。最终USB新包同步与回读由主执行人执行，不能用原33文件回读冒充新manifest已落盘。
- **下一步**：PVE已弹出，交x86 UEFI实机试启动；不需回Mac挂载，macOS自动可写HFS可能改变介质元数据。六台目标安装与软件应用仍NOT_RUN；本次未触USB、不改index、不commit/push。


## 2026-11-24 07:34:45 CST · 最终预置USB同步与实际整包核验通过

- **真实交付**：`preload-final-sync.json` complete=true，FLEET-SETUP卷内FLEET-SETUP-20261123包33个清单文件、301,786字节逐一回读SHA通过，manifest SHA256=`24b4f50bbaf840436b285c00e19e8f97ff305837c9686e4d28d637afa2fb725e`；本次变更4个包文件，原根目录名称保留。含manifest共34文件305,159字节；未建立原个人资料全内容SHA基线。
- **实际USB验收**：`preload-final-bundle-verification.json`记录从USB运行verify-readonly.py --bundle-only，exit0 / ok=true / checked33 / errors=[]，独立复核通过。状态FINAL_USB_READBACK_PASS、rename COMPLETE；资料盘安全弹出仍PENDING，等真实回执。
- **冻结边界**：最终包/SHA不再改；包内docs是复制前生成快照，最终交付回执独立保留在MBP，根仓介质交接页的较晚状态优先。本次仅四入口/privateJSON收口，不触USB/localpayload，不改index、不commit/push。Ubuntu/PVE已校验弹出，实际x86启动与六台目标安装/软件应用仍NOT_RUN。


## 2026-11-24 07:35:59 CST · 最终预置资料盘已安全弹出

- `preload-final-eject.json`实证ejected=true、force=false，原生Disk /dev/disk4 ejected，弹出前重核同卷UUID/卷标/整盘归属与最终manifest。上一节PENDING属于此前时点，当前资料盘已安全弹出。Ubuntu及PVE已分别校验弹出，最终三支交付介质均完成各自回读与安全弹出。
- 本次仅四入口/private状态收口，最终localpayload/USB/SHA冻结不再改。可携文档保留生成时点，较晚交付和弹出证据在MBP；实际x86启动、六台安装/目标软件应用仍NOT_RUN。


## 2026-11-24 · 安装后初始化向导v2已交付，正常弹出受阻

- **程序与边界**：现行入口`ops/fleet-setup/README.md`，Ubuntu `sudo bash setup.sh`、PVE root `bash setup.sh`；guided apply/plan/check已实现。系统仍由官方交互安装，向导不选盘、不装系统；网络/官方APT源/Python3.9+等前提按说明核，缺Python需人工最小引导，不宣称离线全自动。02、UM870、未定235B只读，旧NAT/guard与PVE既有工作负载保护保留。
- **实际工程与Linux证据**：main定向67合同PASS/94.891秒，61+6独立双解释器review CLEAR；真实Ubuntu24基线、SSH首次socket激活与幂等已覆盖，最终包Ubuntu24入口/check和Ubuntu26实际首装/check/repeat PASS。首轮SSH PARTIAL及后续修复证据保留，未抹成从未失败。四QA容器及专用VM均已停止，不改原有VM/默认连接。既有全仓8失败仍为原工程债，定向通过不代表全仓全绿；PVE实机/TS真实登录/x86启动/六台安装均未验。
- **实际USB发布**：`usb-v2-publish.json` complete=true/VERIFIED，新目录FLEET-SETUP-20261124，45项390,083字节逐一读回，manifest=`e1ad977518f9f494d11bc3b9f47cb0daca5af0fad2e263dd8848501d61921c26`；旧目录FLEET-SETUP-20261123的33项前后SHA同，原根目录名称保留，独立review通过。未raw写/格式化或改官方ISO，未建立原个人资料全部内容SHA基线。冻结v2及legacy-v1不再改，较晚执行状态取本仓入口及MBP私有回执。
- **实际受阻收尾**：两次正常diskutil eject exit1，11:01:59 CST详细回执`usb-v2-eject-failed-details.json`显示loginwindow拒绝卸载；ejected=false/force=false，未kill系统/用户进程，保持挂载保护资料。当前V2_READY_USB_VERIFIED_EJECT_BLOCKED，关闭相关窗口后Finder正常弹出，未成功不要直接拔盘；旧07:35的v1弹出只留历史。
- **文档收口**：仅6个入口/任务文档及私有delivery-status.json更新，不改index、不commit/push；程序源码、打包README、冻结packet/USB均不由本次文档修改。

## 2026-12-01 17:16 CST · 两台单位 Studio 外置存储与可达性实测收口

- **宿主订正(本节的前提)**:本轮执行宿主经 `uname -n` 实测是 **mbp**,不是 Mac mini。此前把宿主当成 mini 导致同一批 SSH 尝试被读成「mini 到单位 Studio 全不通」,与 `~/.local/state/work-agent/closeouts/20261201-studio-external.pQcXNGsn/` 里 17:03–17:05 的成功输出相矛盾。矛盾已解释:**成功的那几条就是 MBP 本机发起的**,16:59–17:02 的 timeout 是更早时点的旧回执,不是同一时刻的对照。先前 closeout 里「unit-mac-02 不可达」的判断按此作废。
- **unit-mac-01(= `studio-01` 锚点)**[已验证]:tailnet `100.74.244.58`,LAN `192.168.77.202`(另有 `192.168.43.81`),`diskutil list external physical` **无任何输出 => 零外置物理盘**;内置 `/` 926Gi 已用 13Gi(2%);uptime 46 分钟。
- **unit-mac-02(= `unit-studio-01` 锚点)**[已验证]:tailnet `100.124.50.75`,`uptime` 3:39。**外置物理盘 3 块**(`/dev/disk4` 2TB SSD · `/dev/disk5` Lexar SSD THOR PRO 2TB · `/dev/disk8` DK5A1-4T 4.1TB),**卷 5 个**全部可读:`/Volumes/Data`(1.9Ti 用 137Gi 8%)、`/Volumes/MOVESPEED`(1.9Ti 用 115Gi 7%)、`/Volumes/SHAREDMODEL`(1.9Ti 用 849Gi 45%)、`/Volumes/SHAREDWORK`(976Gi 用 100Ki 1%)、`MODEL-STORE`。**订正**:closeout 原记「4 块外置盘」是误读(把 APFS 容器虚拟盘算进了物理盘),物理盘实测 **3 块**。
- **台账锚点漂移(`scripts/studio_ledger_anchor_audit.py` 实测, verdict=`aligned`)**:`unit-studio-01` 的物理身份(IOPlatformUUID `35B0E1A6-B9DE-5465-8DF6-0DCDD18AD035`)与锚点逐字一致;但 **hostname MISMATCH**(锚点写 `unit-studio-01`,实测 `unit-mac-02`)、**锚点声明的 LAN `192.168.77.112` 实测不存在**、实测地址 `192.168.77.200` 未登记;`studio-01` 侧 `192.168.77.202` / `169.254.216.196` / `192.168.43.81` 三个实测地址均未登记。端点面 3000/7890/8000/8001/9090 全部 MATCH。
- **边界**:本节只做只读采集与文档回写,未改任何远端配置、未改 `~/Project/fleet-ops/inventory/hosts.toml`、未 commit/push。地址登记订正与 `.112 / .200 / .110` 三种写法的口径统一另登记为待办,不在本节自行改表。

## 2026-12-02 20:31 CST · `tencent-sh`（`cloud-vps-03`）SSH 仅公钥加固实证

- **授权与前像**：用户明确批准执行 `tencent-sh` 口令加固。先验证 MBP（`MBP_PUBKEY_OK`）与家庭 M6（`M6_PUBKEY_OK`）双端公钥登录通过；在目标机备份前像至 `/var/backups/work-agent-sshd-20261202/`（`sshd_config.before` SHA-256 `f9031f512ca6...`、`01-permitrootlogin.conf` `26930fed946d...`、`50-redhat.conf` `ceebc4775844...`）。
- **变更**：写入 `/etc/ssh/sshd_config.d/00-work-agent-keyonly.conf`（`0600`，SHA-256 `ed0bc83ae13b...`），设置 `PermitRootLogin prohibit-password`、`PasswordAuthentication no`、`KbdInteractiveAuthentication no`，经 `sshd -t` 与 `systemctl reload sshd` 生效。
- **双正一反验收 `[已验证]`**：
  - 现役 systemd 执行的是 `/usr/sbin/sshd`（注意默认 PATH 中的 `/usr/local/sbin/sshd` 为另一套旧二进制）；`/usr/sbin/sshd -T` 与 `/usr/sbin/sshd -T -C user=lighthouse,host=1.2.3.4,addr=1.2.3.4` 均确认 `permitrootlogin without-password`、`passwordauthentication no`、`kbdinteractiveauthentication no`。
  - 正向：MBP 与家庭 M6 均以全新无复用会话仅公钥登录通过（`MBP_FRESH_KEY_OK` / `M6_FRESH_KEY_OK`）。
  - 反向：`root` 与 `lighthouse` 强制走 `PubkeyAuthentication=no` 均被服务端拒绝并返回 `Permission denied (publickey,gssapi-keyex,gssapi-with-mic).`。
- **回退方式**：保留既有公钥会话，删除 `/etc/ssh/sshd_config.d/00-work-agent-keyonly.conf`（或按 `/var/backups/work-agent-sshd-20261202/` 还原）后执行 `/usr/sbin/sshd -t && systemctl reload sshd`。

## 2026-12-03 09:31 CST · 飞鱼星路由器 DHCP 静态保留与 LAN DNS 批量配置实证

- **执行环境与授权**：宿主 `mbp`（`192.168.77.2`），经用户已登录浏览器会话操作飞鱼星后台（`http://192.168.77.1/home/index.html`）；未改动 WAN/多 WAN、子网段或重启路由器，未入库任何路由器凭据或完整配置。
- **DHCP 静态保留（2 → 9 条，全部返回 `{"type":1,"msg":"ok"}` 且重读确认）**：
  - 保留既有：`192.168.77.2` (`mbp-management`)、`192.168.77.33` (`285h-01-management`)。
  - 原位新增（7 条，零断连）：`192.168.77.237` (`c8:ff:bf:0d:2f:6f` `unit-net-01`)、`192.168.77.200` (`bc:89:c1:d8:b6:83` `unit-mac-02`)、`192.168.77.202` (`bc:89:c1:da:79:d5` `unit-mac-01`)、`192.168.77.203` (`d0:11:e5:0c:e6:40` `unit-mac-03`)、`192.168.77.204` (`bc:89:c1:d8:c4:ba` `unit-mac-04`)、`192.168.77.215` (`00:e0:4c:b5:03:41` `unit-node-04`)、`192.168.77.235` (`6c:1f:f7:ae:44:d0` `unit-nas-01`)。
  - **物理身份闭环**：路由器实时租约表证实 `unit-mac-02` 的 MAC 为 `bc:89:c1:d8:b6:83`，与 `config/machine-anchors.json` 及 `fleet-ops` 中 `unit-studio-01` 登记 MAC 逐字一致，对应 `.77.200`；`.77.203` 实为 `unit-mac-03`（`d0:11:e5:0c:e6:40`）。本轮未改写 `fleet-ops` 或 `machine-anchors.json`，待用户确认是否同步。
- **LAN DNS「域名转发」（5 → 14 条，全部返回 `{"type":1,"msg":"ok"}` 且 `dig` UDP/TCP 双验通 `[已验证]`）**：
  - 既有 5 条保留：`router.unit.internal` (`.1`)、`285h-01.unit.internal` (`.33`)、`unit-hv-01.unit.internal` (`.33`)、`unit-hv-04.unit.internal` (`.34`)、`unit-hv-03.unit.internal` (`.35`)。
  - 新增 9 条：`unit-ops-01.unit.internal` (`.31`)、`unit-net-01.unit.internal` (`.237`)、`unit-hv-02.unit.internal` (`.10`)、`unit-nas-01.unit.internal` (`.235`)、`unit-mac-01.unit.internal` (`.202`)、`unit-mac-02.unit.internal` (`.200`)、`unit-mac-03.unit.internal` (`.203`)、`unit-mac-04.unit.internal` (`.204`)、`unit-node-04.unit.internal` (`.215`)。
  - 全部 13 个规范 `*.unit.internal` 域名经 `dig @192.168.77.1` 与 `dig +tcp @192.168.77.1` 返回一致 IPv4；不存在域名返回 `NXDOMAIN`；公网 `example.com` 正常解析。按 `20261202-lan-ops-origin/RUNBOOK.md` 边界，暂未发布 `ops.svc.unit.internal`。
- **私有备份与回执**：保存于 `~/.local/state/work-agent/closeouts/20261203-volans-router-config/`（目录 `0700`、文件 `0600`），含原始二进制后像备份 `router.after.dat`（`22805` 字节，SHA-256 `35e44f7c4cbaf093748309245ae5b5b7899b67d932fe33fd1544673ffce5508b`）及 `closeout-receipt.json`（说明：初始 `router.before.txt` 在识别为二进制 `application/x-octet-stream` 前以文本解码保存，变更前结构化基线已完整留档于回执）。

## 2026-12-03 09:45 CST · 飞鱼星路由器全面优化与 `unit-studio-01` SSOT 同步

- **多 WAN 主备真连通检测修复（高价值修复）**：全面盘点发现 `WAN1` (`192.168.1.179`) / `WAN2` (`192.168.177.100`) / `WAN3` (`192.168.44.x`) 虽设为 `主备模式`，但线路检测目标均留空（仅 ping 本地 RFC1918 上游网关，上游断网时主备不会切换）。已为三路 WAN 分别配置互不冲突的国内 Anycast 公网探测目标：`WAN1 → 223.5.5.5`、`WAN2 → 119.29.29.29`、`WAN3 → 223.6.6.6`（`set_wandetection` 返回 `ok`，三路 WAN 均保持在线且公网 DNS/HTTPS 正常）。
- **边界与内网安全防御加固**：
  - 外网防御（`set_extr_pro`）：开启 `BLOCK_WAN_REQUEST=YES`（阻断未经请求的外网入站）、`ENABLE_PORT_PROTECT=YES`（阈值 `500`），保持 `ENABLE_EXTERNAL_PING=NO`。
  - 内网防御（`set_intr_pro`）：开启 `SENDARP_ENABLE=YES`（5 包/秒防 ARP 欺骗）、`ENABLE_BLOCK_BROADCAST=YES`（广播风暴抑制）、`ARPREQ_PROTECT=YES` (`500`)、`SYNFLOOD_PROTECT=YES` (`500`)、`ICMPFLOOD_PROTECT=YES` (`200`)；刻意保持 `UDPFLOOD_PROTECT=NO`、`UNKNOW_PROTECT=NO`、`USER_ISOLATION=NO`、`DISABLE_MUTISC=NO`，避免误杀 Tailscale WireGuard/QUIC/mDNS 与内网互通。
- **交换机补齐与 DHCP 租期优化**：补加管理交换机 `TEG2208D`（`0c:85:09:8c:c0:aa` → `192.168.77.201`）静态保留（共 10 条，8/8 在线租约 100% 固定）与 LAN DNS `unit-sw-01.unit.internal → 192.168.77.201`（共 15 条）；将 `LAN1` DHCP 租期从 `60` 分钟调整为 `-1`（1 天，减少动态终端续租抖动，保留 `dns1=192.168.77.1`）。
- **核验已处最佳状态（未乱改）**：`UPnP=OFF`、`WAN Web 远程管理=OFF`、`HTTPS=ON`、`定时重启=OFF`、`连接限制=OFF`、`智能流控=OFF`、`测速模式=已关闭`（保证安全防御与多 WAN 策略生效且 CPU 仅 3%）、`IPv6 防火墙=ON`、`NTP=ntp1.aliyun.com`、`系统日志=flash`、`DHCP IP 冲突检测=ON`。
- **后像备份与复测 `[已验证]`**：`dig @192.168.77.1` 与 `dig +tcp @192.168.77.1` 复测 LAN（`unit-sw-01`/`unit-net-01`/`unit-ops-01`/`unit-mac-02`）与公网（`www.baidu.com`/`aliyun.com`/`example.com`/`qq.com`）全通，`https://www.baidu.com` HTTP 200；最终原始二进制备份 `router.opt-after.dat`（`23247` 字节，SHA-256 `42ad6002029033ba60177cf9512ad1d6773f0a0c67cbb4ae31885da1d9f9b10a`）已归档至 `~/.local/state/work-agent/closeouts/20261203-volans-router-config/`。
- **`unit-studio-01` SSOT 同步（用户批准）**：统一将 `~/Project/fleet-ops/inventory/hosts.toml`（及自动生成物）、`config/machine-anchors.json`、`scripts/ops_engine/config/ops_config.json` 与对应合同测试中的 `unit-studio-01` LAN 口径从历史 `.77.112` 更新为实证静态保留地址 `192.168.77.200`。

## 2026-12-03 10:15 CST · DERP W2 全链根治、`aly` SSH 加固与 Tailnet 25 台常驻机防到期收口

- **单位网代理白名单热修（`fleet-ops` `6405285`）**：巡检发现 UM870（`192.168.77.10:17890`）`ts-controlplane-proxy` 未放行 `derp-bj2.fshwjw.top` / `120.48.23.127`，导致单位网内节点持续 `403 Forbidden`。已补入 `DEFAULT_DIRECT_HOSTS` 与 `NO_PROXY` 脚本并热更部署到 UM870（备份 `/usr/local/bin/ts_controlplane_proxy.py.bak-20261203`），日志即刻转为 `[ALLOW-DIRECT]` / `[ALLOW]`。
- **北京 DERP（`bd-bj` `120.48.23.127`）SNI 拦截根治 + Region 903 撤收 `[已验证]`**：
  - `openssl s_client` 对比实证：百度云对未备案域名 SNI `derp-bj2.fshwjw.top` 发 TCP RST（`ECONNRESET`），而无 SNI 纯 IP 握手可穿透直达 `derper`。
  - 在 `bd-bj` 备份 `/var/backups/derper-20261203/` 后签发 10 年 ECDSA P-256 自签 IP 证书（`SAN=IP:120.48.23.127`，`sha256-raw:1b06763939ae1115429bca7f1eb55cf1a7c9c962dea37e4fb6ef78805b4d7593`），改 `derper -hostname 120.48.23.127 -a :8443 -http-port -1 -stun-port 3478`；MBP 与 `tencent-sh` 双端 `curl` 均返 `HTTP/1.1 200 OK`。
  - 通过 Tailscale Admin 控制台分两阶段更新 ACL（前后像存档于 `~/.local/state/work-agent/closeouts/20261203-derp-and-tailnet-hardening/`）：① Region 900（`tencent-sh`）补 `"STUNPort": 3478`、Region 901（`bd-bj`）改 IP + `CertName` 钉扎；② 验通 `bd-bj` 承接 14+ 实时活跃连接且实证 `tencent-light-01` `:3000` 仅是 2024 出厂 `Hello World` 示例后，移除 Region 903（`sh-light`），全网平滑收敛至双自建 DERP（Region 900 + 901），`tencent-light-01` 与 `bj-aly` 可随时撤收。
  - 同步升级 `~/Project/fleet-ops/tools/derp_tls_check.py` 支持 IP 证书 SHA-256 指纹钉扎拨测并移除已撤收节点。
- **`aly`（`47.253.89.56`）SSH 仅公钥加固 `[已验证]`**：备份 `/var/backups/work-agent-sshd-20261203/sshd_config.before`（SHA-256 `c01da26a...`），收紧 `/etc/ssh/sshd_config` 为 `PermitRootLogin prohibit-password`、`PasswordAuthentication no`、`ChallengeResponseAuthentication no`（SHA-256 `4380304f...`），`/usr/sbin/sshd -t` + `reload` 后经 MBP/M6 全新密钥登录均 `OK`，强制无公钥登录被拒 `Permission denied (publickey,...)`；另记录 CentOS 8.2 EOL 仓库无现成 `fail2ban` 包。
- **Tailnet 25/25 常驻设施关闭 KeyExpiry（根除 2027-05 集体到期雪崩） `[已验证]`**：经 Tailscale Admin 为全部 25 台常驻服务器/工作站关闭密钥过期，经 `tailscale status --json` 复测 `Total=28, ExpiryDisabled(NEVER)=25, WithExpiry=3`（仅 3 台随身终端 `mobile-mac-01`、`mobile-phone-01`、`mbp-5-rex` 保留 180 天过期）。
- **其他只读核对**：`i9`（`unit-node-04`）实测 `extra_routes=[]` 无残留子网宣告；`unit-hv-04` `nic1` 仍为 `100Mb`（待物理换线）；MBP `:3425` 监听 `[::]:3425` 根因系 Magpie `settings.json` 中 `lan: true`，待用户在菜单关闭局域网共享后复验。

## 2026-12-03 10:49 CST · 飞鱼星无线 WAN1 防震荡回调与 SwiftBar 收敛实证

- **故障回溯**：09:42 开启飞鱼星 `WAN1`（中国移动 4G/5G CPE `39.144.78.161`）公网 `Ping 223.5.5.5` 探测与外网入站/端口/泛洪拦截后，无线链路偶发 ICMP 抖动触发 `WAN1 ↔ WAN3`（`192.168.44.3`）反复主备切换，打断 UM870 控制面 SSH 隧道（`ts-proxy-tunnel-sv` 重启 12 次、`hk` 重启 6 次），导致 SwiftBar 中单位网节点间歇闪红。
- **稳态回调（保留全部高价值改动）**：经飞鱼星后台将 `set_wandetection` 回调至默认留空（本地网关检测，消除 4G/5G 抖动震荡），并关闭 `BLOCK_WAN_REQUEST` / `ENABLE_PORT_PROTECT` / `SYNFLOOD` / `ICMPFLOOD` / `ARPREQ`；**完整保留** 10 条 DHCP 静态保留、15 条 LAN DNS、LAN1 1 天租期、网关 `SENDARP`（5/s）与广播风暴抑制。原始二进制稳态备份 `router.stable-after.dat`（`23434` 字节，SHA-256 `d9aea4f010aa390231ed581543fc96505701465c25553f84eeedb39ab90d1b70`）已归档至 `~/.local/state/work-agent/closeouts/20261203-volans-router-config/`。
- **同步消噪与复验**：在 `fleet-ops`（`c5234df`，已同步 M6）将已确认欠费停用的 `bwg2` 调为 `unregistered`；同步修复并重启单位网 8 台曾粘滞旧 Region 903 的节点 `tailscaled`（补齐 `120.48.23.127` 至 `NO_PROXY`），UM870 双 SOCKS5 上行实测 `HTTP/2 302` 正常，M6 刷新采集并同步 SwiftBar。

## 2026-12-03 11:00 CST · UM870 VM 101/102 异机 PBS 备份落地、05:20 归档复核与 Studio 遗留清零

- **UM870 VM 101/102 每日异机 PBS 备份落地 `[已验证]`**：核查 `bot-05-pbs` 剩余 203 GiB（仅用 `2.89%`）且原 VM 101/102 仅有本地盘备份，经 `pvesh create /cluster/backup` 新增 `daily-botpool-pbs`（每日 `01:30`，`vmid=101,102`，`mode=snapshot`，`keep-daily=7, keep-weekly=4`，目标 `bot-05-pbs`）；随即执行实时 `vzdump 101 102 --storage bot-05-pbs --mode snapshot`，5 秒内双机归档成功并通过 `pvesm list bot-05-pbs` 读回确认：`bot-05-pbs:backup/vm/101/2026-12-03T02:59:38Z`、`bot-05-pbs:backup/vm/102/2026-12-03T02:59:41Z`。
- **M6 `05:20` 235H 配置归档首跑复核 `[已验证]`**：`com.work-agent.235h-config-backup` `LastExitStatus=0`，`~/.local/state/work-agent-235h-config-backup/` 已落盘今日 `unit-ops-01`（`2026-12-03.e4ed4826...tar.gz`）与 `unit-node-02`（`2026-12-03.a957a902...tar.gz`）双机快照。
- **Studio 小尾巴与站内入口包核验 `[已验证]`**：① `unit-studio-01` 的 `~/.config/mihomo/config.yaml`、`~/.config/code-server/config.yaml`、`~/.omlx/admin_api_key` 实测均已为 `600`；② `studio-01` 的 `~/.config/work-agent/proxy.zsh` 已 `unset` 全部旧代理变量；③ `20261202-lan-ops-origin.WoweGa0S` 本地 `BUNDLE.sha256`（6/6 OK）与 `verify-local.py`（3/3 PASS）已验证就绪，待交互 `sudo` 窗口在 A/B 执行激活后再于飞鱼星发布 `ops.svc.unit.internal`。

## 2026-12-03 11:15 CST · `ops.svc.unit.internal` 站内运维入口全链路发布与绿联 NAS 恢复实证

- **A/B 站内运维源激活与反向校验 `[已验证]`**：用户在 MBP 交互终端完成 `activate-office.sh --dhcp-reservation-read-back`，`verify-mbp.sh` 全绿通过：`LAN_PINNED_SUMMARY source=control-01 stale=false`、`REMOTE_SUMMARY source=control-01 stale=false`、`LAN_SCOPE_AND_METHOD_OK`。
- **飞鱼星发布 `ops.svc.unit.internal` 并端到端验通 `[已验证]`**：新增 LAN DNS `ops.svc.unit.internal → 192.168.77.237`（域名转发共 16 条），`dig @192.168.77.1` UDP/TCP 均返回 `192.168.77.237`；携带受信证书 `pilot-public.pem` 实测 `/healthz`、`HTTP 200`、`/readyz`（`source=control-01`、`HTTP 200`）、`/ops/summary`（`stale=false`、`hosts=36`、`HTTP 200`）。最终原始二进制备份 `router.ops-dns-after.dat`（`23567` 字节，SHA-256 `4512c161...`）已归档至 `~/.local/state/work-agent/closeouts/20261203-volans-router-config/`。
- **绿联 NAS（`unit-nas-01`）容器重启恢复 `[已验证]`**：重启 `tailscale` 容器后恢复 `online=True, relay=bjc`，家庭 M6 直连 `100.78.228.91` 实测 41ms、`M6_TO_NAS_OK`。

## 2026-12-03 11:29 CST · PBS 生产令牌收敛（防勒索）、服务端维护调度与 MBP `:3425` 闭环

- **PBS 令牌权限收敛 + 服务端 Prune/Verify/GC 落地（`bot-05` `192.168.77.25` 容器 `proxmox-backup-server`）`[已验证]`**：
  - 备份前像至 `/var/backups/pbs-20261203/etc-proxmox-backup.before`。
  - 在 PBS 服务端新增 `prune-backup1`（每日 `03:00`，`keep-daily=7, keep-weekly=4, keep-monthly=3`）、`verify-backup1`（每周日 `04:00`，`ignore-verified=true, outdated-after=30`）并开启 `backup1` 的 `gc-schedule=sun 05:00`；同步将 UM870 `daily-botpool-pbs` 调整为 `prune-backups keep-all=1`（保留清理权收归 PBS 服务端）。
  - 将 `root@pam!pve-token` 在 `/datastore/backup1` 的 ACL 从 `DatastoreAdmin` 收敛至 **`DatastoreBackup`**（防备份端删除/篡改历史快照）。
  - **收权后实测验证**：UM870 使用收权后的 `DatastoreBackup` 令牌实跑 `vzdump 101 --storage bot-05-pbs --mode snapshot` 2 秒成功生成 `bot-05-pbs:backup/vm/101/2026-12-03T03:29:09Z`，且 `acl list` 确认已无 `DatastoreAdmin`。
- **MBP `:3425`（magpie）监听收窄复测闭环 `[已验证]`**：经 `sh -c 'netstat -an -p tcp | grep "\.3425 " | grep LISTEN'` 复测仅听 `127.0.0.1.3425`（`*.3425` 与 IPv6 监听已消除）。
- **`fleet-ops` 投影零漂移对齐**：补推 `generated/iterm2-fleet.json`（`49be540`）并同步拉取至家庭 M6，MBP `drift_check.py` 与 M6 `inventory_gen.py` 均通过校验。

## 2026-12-05 06:50 CST · 本机 OpenCode 由 2.0.26 升级至 2.4.4、zvec-grep MCP 修复与配置漂移清理

- **升级路径与完整性 `[已验证]`**：官方 `opencode upgrade --method curl 2.4.4` 因本机到 npm/GitHub 网络过慢（实测 GitHub release 下载 1–8 KB/s、npm registry 直连约 830 KB/s）报 `Failed to fetch package information`；改从 registry 直取 `@opencode/cli-darwin-arm64@2.4.4`，实测 `sha1 f248edc6bb6c2c8bc8a7a16a11c933d21fdda2b4`、`sha512 byY+VGC4mANHudXNcEqlqh9AIXoZahlf+FcfAIPF59JLSw+rwjn1U8tTIzusQg0FgnZ5C2qRnLeMvqkSMgpGpw==` 与 registry 元数据逐字一致，解包后二进制自报 `opencode v2.4.4`。
- **隔离验证后才动线上（`--standalone`）**：在独立 `XDG_DATA_HOME` 下以真实配置启动私有服务，69 条 DB migration 正常执行、配置零 ERROR/WARN；`debug agents` 返回 13 个 agent（`build`/`coder`/`explore`/`metis`/`momus`/`multimodal-looker`/`omlxc-local`/`plan`/`prometheus`/`researcher`/`reviewer`/`scribe`/`title`）。确认可用后由 `~/opencode-upgrade-2.4.4.sh` 执行 DB 快照（4.2G）→ 原子替换二进制 → `service restart` → `debug agents` 健康检查（rc=0），脚本内置检查失败自动回滚 2.0.26。
- **回滚凭据 `[已验证]`**：`~/.opencode/bin/opencode.bak-2.0.26`（177M，sha256 `1b6418a3bd4211344d8a2b75d7d4367b24283ae548bd6b896cf717f6f8858f26`）、`~/.local/share/opencode/opencode.db.pre-2.4.4`（4.2G）、`~/.config/opencode/opencode.json.bak-20261205-064138`、`~/.local/bin/opencode.bak-20261205-064646`、`~/.omo/backup-20261205/`。
- **zvec-grep MCP 修复（假阴性根因）**：`mcp-health` 报 `[Errno 8] Exec format error: 'zg'`，根因是 **npm 11 默认屏蔽 install scripts（`allowScripts`）**，`@zvec/zvec-grep` 的 `postinstall` 未执行，`bin/zg.exe` 只剩一段报错文本；执行 `npm i -g --allow-scripts=@zvec/zvec-grep @zvec/zvec-grep@0.3.1 --include=optional` 后物化为 52.6M Mach-O arm64 可执行文件，`zg --version` = `0.3.1`，`mcp-health` 由 4 pass/1 fail 转为 **5 pass / 0 fail**，并经 MCP 实际调用触发 `work-agent` 仓索引构建。
- **配置漂移清理**：2.4.4 不再接受 model 级 `attachment` 键，每次配置加载产生 774 条 `configuration normalization diagnostic`；精确删除 9 处 `attachment`（同处已声明 `modalities.input=[text,image]`，能力不变），`opencode.json` 由 21676 字节变为 21406 字节，与备份 diff 恰为 **9 行删除且零格式变化**；`opencode reload` 后 normalization 警告与 ERROR 均归零。
- **查证后保守不动的项**：`lazycodex doctor` 报 24 条 issue，其中“`fallback_models` 属废弃键”的判定出自 5.x 校验逻辑，而已装 4.19.4 的 `dist/oh-my-opencode.schema.json` 内该键合法，`config migrate --dry-run` 亦返回 `Nothing to migrate`；doctor 建议升级 5.1.96，但 5.x 对 OpenCode V2 为 stub（agent/tools/hooks 不激活），故 `~/.omo/omo.jsonc` 未改动，仅备份。
- **启动优化**：`~/.local/bin/opencode` 增加 `OPENCODE_DISABLE_MODELS_FETCH="${OPENCODE_DISABLE_MODELS_FETCH:-true}"`，跳过本机不可达的 models.dev 抓取，并验证 `opencode models` 仍可列出缓存目录；另以用户级 `npm config allow-scripts=@zvec/zvec-grep` 固化白名单，避免后续升级再次静默丢失原生二进制。
- **最终状态 `[已验证]`**：`opencode v2.4.4`、后台服务 `127.0.0.1:49374` 正常、MCP `5 pass / 0 fail`、配置 15 providers / 13 agents、最近 200 行日志 0 ERROR 且 0 配置警告；`/tmp/oc244` 已收敛至 110M（仅保留安装包 tgz 与日志）。
- **未完成项**：`opencode.db.pre-2.4.4`（4.2G）按建议保留 3–5 天观察期后再删除；`~/.omo/config.jsonc` 遗留配置（内容全为注释）保留未动。

## 2026-12-06 20:50 CST · 定位并根治 `opencode.json` 中 zvec_grep 参数被反复改写（Magpie Library 根因）

- **现象与代价**：`~/.config/opencode/opencode.json` 的 `mcp.zvec_grep.command` 会被周期性改回旧写法 `["zg","server","--stdio"]`，导致 zvec-grep MCP 起不来（`unknown option: --stdio`）。按 12-05 18:07、12-06 00:37、06:41、12:41 四次修复记录，间隔约 6 小时，共 4 次。
- **证据链（`[已验证]`）**：`~/.config/magpie/library.json` 的 `/mcp/63`（`name: zvec_grep`）中 `args` 为 `["server","--stdio"]`，其 `agents` 列表含 26 个客户端（含 `opencode`、`hermes`、`codex` 等）。Magpie 每次启动/自更新后按该条目回写所有 agent 配置：`~/Library/Logs/magpie/app.71768.run` 记录 `started=2026-12-06T12:37:24.642092+08:00`，`opencode.json` 的 birth time 为 `12:37:25`；Magpie 的写前备份目录 `~/.config/magpie/backups/2026-12-06_12-37-25.854/opencode/opencode.json` 内仍是正确的 `["zg","--server","--stdio"]`，回写后文件变成错误值。另两个周期点 `2026-12-06_00-36-22.649`、`2026-12-06_06-37-06.610` 同型。
- **修复**：将 `~/.config/magpie/library.json` 中该条目的 `"server"` 改为 `"--server"`（锚定 `zvec_grep` 上下文的外科式文本替换，文件仅 +2 字节、前后缀逐字节一致、64 条 `mcp` 条目数不变、未重序列化）。备份 `~/.config/magpie/library.json.bak-zvec-20261206-200822` 与配置层快照 `~/.config/magpie.bak-20261206-200827`（8.9M；全量 1.5G 未复制）。
- **同源修复（并行的另一处）**：`~/.hermes/config.yaml` 的 `zvec_grep.args` 亦为旧写法 `- server`，已改为 `- --server`（该文件仅 +2 字节），重启 `ai.hermes.gateway` 后 `mcp_schema_cache.json` 于 14:23:06 被写入，证明 `initialize` + `tools/list` 成功；修复后 `unknown option` 计数增量归零。
- **权威验收（`[已验证]`）**：于 20:12:01 重启 Magpie（pid 71768 → 67565，版本 0.1.5796），`library sync` 重写 24 个 agent 配置；Magpie 20:12 写前备份显示这些配置原为 `server`，重写后实测全部为 `--server`；全量扫描 25 个含 `zvec_grep` 的配置为 24 GOOD / 0 破损。此后 20:17、20:35、20:36、20:42、20:43 各周期再同步均保持正确。
- **守卫侧结论**：`mcp-health-guard` 的 `REPAIRED` 累计停留在 4 次（最后一次 12:41:40），20:12 修复后未再触发；20:43:38 健康检查 `rc=0`。据此确认守卫自愈逻辑可作为兜底保留，但根因已在 Magpie 侧消除。
- **未处理项（有意保留）**：`~/Library/Application Support/orca/codex-runtime-home/home/config.toml` 仍为 `["server","--stdio"]`；该文件属 Orca 生成的独立 `CODEX_HOME`，而 `orca` 不在 `zvec_grep` 的 `agents` 列表内，Magpie 不会写它，预期在 Orca 下次重建环境时从已修正的 `~/.codex/config.toml` 复制自愈。
- **数据库维护（同批完成，`[已验证]`）**：`~/.local/share/opencode/opencode.db` 由 4.2G 降至 1.4G。精确删除与 `session_message` 完全重复（`session_id` + 毫秒 `time_created` 一致）的 legacy `message` 行 56,961 条（72,237 → 15,276）；因 SQLite 默认 `foreign_keys=OFF` 导致级联未触发，补删孤儿 `part` 229,108 条（293,710 → 64,602）；两次 `VACUUM` 前后 `PRAGMA quick_check` 均为 `ok`。仅存在于旧表的 203 个会话及其 63,439 条 `part` 完整保留。备份 `~/.local/state/opencode-db-pre-prune-20261206.db`（4.2G）留作观察期回滚点。
- **OpenCode 版本与配置基线**：本机 OpenCode 已由 2.0.26 受控升级至 2.4.4，随后被内置自动更新推至 2.4.5；已通过启动包装器 `~/.local/bin/opencode` 设置 `OPENCODE_DISABLE_AUTOUPDATE`，后续升级改走 `scripts/oc-upgrade.sh`。配置仓 `~/.config/opencode` 已提交至 `9aa8b78`（含 `mcp-health.sh` 真握手判据与 `mcp-health-guard.sh` 自愈守卫），`~/.omo` 已提交至 `166c91a`；`model-scheduler.sh` 的回滚方式由 `git checkout --` 改为 `.pre-scheduler` 快照还原并增加写后 JSON 校验。
- **agents 目录治理（同批完成）**：`/Users/xiamingxing/agents` 由 19G 收敛至 1.1G。删除前逐仓核对 8 个 git 克隆均为 `unpushed=0`（`dirty` 全部为 harness 自行 `D` 掉的文件）；保留 `_shared`（12-04 仍在写 `coordination.sqlite3`）、`governance-agent/attempts/{workflow-claim-recovery-v1,l0-protocol-aging-393-v2}`（12-04 活跃）与 `codex-agent-os-reference-cell`；根级证据文件归档至 `agents/_archive/20261205/`（79M）并留 `manifest.txt` 可追溯。

## 2026-12-06 22:15 CST · 跨三仓联动：agora 订阅续期修复、omostation 指针抬升 orchestrator 与 work-agent 部署漂移体检

- **agora P0 修复（PR 已合并 `[已验证]`）**：`adapter.py` 非零退出分支的 `stderr_tail` 经 `_redact_structured_value()` 脱敏、新增 `stdout_tail` 有界透传（含截断标记）；`event_bus.py` 订阅续期闭环：`_save()` 序列化 `last_seen` 字段、`_deliver()` POST 成功后刷新 `last_seen`、`subscribe()` 同 (service, pattern) 重复订阅去重（复用既有订阅）。回归测试 `test_stdio_nonzero_preserves_bounded_structured_error_without_secrets` 扩展 + 新增 `tests/unit/test_event_bus_renewal.py`（去重/续期/持久化/反序列化四用例）。CI 全绿后合并。
- **实机续期验证（keepalive 存活探针 `[已验证]`）**：生产 `~/.agora/agora-events.json` 双订阅（`bos://memory/events/card_updated` + `bos://brain/events/card_updated`）在 6 分钟 keepalive 周期前后均为 total=2，`last_seen` 随周期前移（mtime 21:36:12 → 21:41:12），TTL 清理不再误杀存活订阅。
- **omostation `pointer-bump-pr.sh` orchestrator（PR #5893 已合并 `[已验证]`）**：一条命令固化指针抬升全链路：干净树拒检（实测脏树 exit 2）→ 子模块 fetch origin main → SHA 解析（`--sha` 时 `cat-file -e` 校验；实测未 init 的子模块对象缺失被正确拦截 exit 2）→ `update-index --cacheinfo` 指针提交 #1 → agora 派生文档同步（`sync-bos-registry.py` / `make sync-all-docs` 失败时降级警告不中断）→ push + `gh pr create` → `--merge` 时 CI 轮询 + `squash --admin` 自动合并。
- **orchestrator 首跑真实产出（PR #5899 `[已验证]`）**：`bin/ssot/pointer-bump-pr.sh projects/agora --sha 0dc9a0168884f3ef32b5c7e6cc6985bac37c3321 --merge` 完成 agora P0 修复的指针抬升，PR #5899 CI 全绿（26 pass / 0 fail）后自动合并；远端 main `git ls-tree origin/main projects/agora` 确认指针 = `0dc9a0168884f3ef32b5c7e6cc6985bac37c3321`。已知限制：临时 worktree 中子模块未全量 init 时 `make sync-all-docs` 部分失败（降级路径如设计生效，未产生 docs 漂移红）。
- **work-agent 部署漂移体检（PR #243 已合并 `[已验证]`）**：新增只读体检 `scripts/deploy_drift_audit.py`（对账 `~/.local/opt/omostation/projects` 部署仓 vs `~/Workspace/projects` canonical：dirty / 指针 HEAD≠origin-main-tip / 哨兵文件字节三面；`in_sync`/`pointer_drift`/`content_drift`/`dirty`/`undecidable` 五态分开报，读不到不折成无漂移）+ 合同测试 `tests/test_deploy_drift_audit.py`（9 项 hermetic）+ 证据戳走 `provenance()`（`measured_from` 测量时刻 + `machine_node` 机器归属，复用唯一真源 `scripts/_provenance.py`，非独立旗标）。登记级联补齐：`scripts/daily_readings.py` 读数清单 42→43 条、AGENTS.md 契约表行同步订正。CI `project-check` 全绿（5m32s）后合并；本地镜像：`test_deploy_drift_audit` 9 项 + `test_daily_reading_coverage_audit` 45 项 + `test_daily_readings` 43 项全绿。实跑读数（22:15）：agora `pointer_drift`（部署 HEAD `1ec8972` 落后 tip `0dc9a01` 7 提交）· cockpit `dirty`（`bos_invoker.py`/`api_knowledge.py` 未提交变更）· kairon `pointer_drift`——三仓漂移此前无机检面，本次补齐。
- **本地与 CI 差异澄清（实测）**：本机主树全量 `unittest discover`（4669 tests）有 83 failures / 99 errors，均为 `ops/network-recovery/` 等路径在隔离 worktree 中缺失导致的既有环境差异（同一批用例在 CI 与镜像脚本下绿），非本批次引入；`test_daily_readings` 的 `verdict=INCOMPLETE` 失败同因（读数清单在隔离树内取不到全部产物）。

## 2026-12-07 07:30 CST · 遗留处置：三部署仓漂移收敛 + E1 收尾回执落盘

- **三部署仓归因（`[已验证]`）**：漂移非本轮引入——agora 8 条本地提交全部是部署固化时的 cherry-pick（上游 squash 换 hash：`3f78c2a`→`a18e629`、`b98a17f`→`f8de367` 等，核心四文件逐字节 cmp 一致）；kairon 同型（`e31c274`≡`a9a842f`、`e47b3d4`≡`9fb6f48`）；cockpit 脏树 = 上游 e6fa101（#272 载荷 tool→name + Bearer 鉴权）的工作树子集——上游版本更完整，本地热修可弃。
- **收敛动作（12-07 07:2x `[已验证]`）**：三仓各 `git reset origin/main` + 工作树对齐（agora `0dc9a01` / cockpit `bbff93c` / kairon `a9a842f`），cockpit 遗留热修 stash 存档（`wa-legacy: tool→name payload quickfix`）。复跑 `deploy_drift_audit.py` = **counts {'in_sync': 3}**（首跑 12-06 23:23 曾为 2×pointer_drift + 1×dirty）。agora-sse + cockpit-dashboard kickstart 重启后：`/api/health` 200、kos `:8766` search 200、重订阅后 sub 表 2 条不增（07:21→07:24 复测）。部署侧测试实跑：agora 76 passed + kairon 25 passed/1 skip + cockpit 37 passed。
- **E1 收尾回执落盘**：`~/.local/state/work-agent/closeouts/20261206-kos-stdio-http-arc.mhAdf3bs/e2e-receipts.txt` §10（五 PR 台账 + 脱敏回归证据 + 订阅收敛计数 + 漂移审计首跑/复跑对比 + 三仓处置 + orchestrator 已知限制），ops-hardening 批次至此全闭环。

## 2026-12-07 07:25 CST · zvec_grep 根因修复的收尾验证与措施降级

- **过夜验证 `[已验证]`**：12-06 20:12 修复 `~/.config/magpie/library.json` 后至 12-07 07:20，`mcp-health-guard` 的 `REPAIRED` 计数保持 4 次未增长（最后一次为 12-06 12:41:40），即约 18.6 小时零复发；期间唯一一次 `rc=1` 为 12-07 07:03:38 serena 冷启动超时（20s），下一周期 07:08:46 即恢复 4 pass。
- **数据库深度校验后方才删除观察期备份 `[已验证]`**：对 `~/.local/share/opencode/opencode.db` 执行 `PRAGMA integrity_check`（ok）、`PRAGMA quick_check`（ok）、`PRAGMA foreign_key_check`（空，无违规）、孤儿 `part` 计数（0）；实测 `session` 1,921 / `session_v2` 2,718 / `session_message` 87,601 / `message` 15,276 / `part` 64,602，`session list` 可正常返回会话。确认后删除 `~/.local/state/opencode-db-pre-prune-20261206.db`（4.23 GB），磁盘可用由 357Gi 增至 361Gi。
- **守卫频率降级 `[已验证]`**：根因已消除后，`com.omostation.mcp-health-guard` 的 `StartInterval` 由 300 秒改回 1800 秒（备份 `com.omostation.mcp-health-guard.plist.bak-20261207-071839`）；`plutil -lint` 通过，语义 diff 仅此一项变化，`RunAtLoad=true` 与 `EnvironmentVariables.PATH` 均保留；`launchctl print` 显示 `run interval = 1800 seconds`、`last exit code = 0`，kickstart 后最新日志块为 `4 pass, 0 fail, 0 skipped`。
- **保留的兜底**：`mcp-health-guard.sh` 中针对 `zvec_grep` 参数翻转的自愈逻辑继续保留（成本近零），若未来再次出现 `REPAIRED` 说明有新的回写源，应据时间戳回溯。
- **已知遗留（不影响使用）**：`~/Library/Application Support/orca/codex-runtime-home/home/config.toml` 仍为旧写法 `["server","--stdio"]`，因 `orca` 不在 Magpie 的 `agents` 列表内而不会被回写，预计 Orca 下次重建环境时从已修正的 `~/.codex/config.toml` 自愈；serena 在 launchd 冷启动下偶发超过 20s 超时，如需可将其超时上调。

## 2026-12-07 11:2x CST · 部署面全量对齐（扩面体检后的用户批准执行）

- **批准范围**：deployed superroot（`~/.local/opt/omostation`）reset + omo/ecos 子模块对齐；本仓扩面体检已先合并（`702ed57`，CI 绿）。
- **预检 `[已验证]`**：deployed superroot HEAD `a165289c` 落后 origin/main `4679cd3e` **151 提交、ahead=0**（无本地独有提交，纯 ff）；脏面仅 4 个 gitlink M。ecos 工作树 3 个文件改动（mof-validate `os.walk` fail-closed + 域声明 type/status + 回归测试）**不在任何 canonical 分支/stash**（全部搜过：origin 全分支、Workspace stash@{0} 为 9-27 的无关内容）且最后写入 12-05 08:32（>50 小时无活动、`lsof` 零进程占用 deployed ecos）⇒ 判定为滞留未提交 WIP，归档后清。
- **ecos 活改动归档（先归档后 reset）**：`~/.local/state/work-agent/deploy-align-20261207/ecos-wip/`（dirty-worktree.patch 60 行 + 3 文件原件）——将来要用 `git apply dirty-worktree.patch` 可整体恢复。
- **执行 `[已验证]`**：① `git -C ~/.local/opt/omostation reset --hard origin/main`（HEAD → `4679cd3e`，189 文件）；② ecos `reset --hard 9f01ee66`（其 pin，ff 2 提交）+ 清归档过的 untracked 测试文件；③ omo `reset --hard 8214b4cb`（其 pin，纯 ff，部署原 HEAD `397992` 是 pin 祖先、落后 13 提交）。omlxc 保持 pin `c24eae13` **不动**——superroot origin/main 本来就钉它，repo 面 `pointer_drift` 是 canonical superroot registry 自身落后 omlxc tip 1 提交（`99774ff` role-based rebuilder），抬 pin 属 omostation 仓变更（走 pointer-bump-pr），不在本轮部署授权内。
- **对齐后全景 `[已验证]`**：superroot `status --porcelain` 空；16 个 gitlink 全部 pin==HEAD（含嵌套 knowledge/kairon、knowledge/gbrain）；`deploy_drift_audit --superroot-face` = **superroot `in_sync` / behind 0 / dirty 空 / 16 pins 全 in_sync**，repo 面 16 仓 = **15 in_sync + 1 omlxc pointer_drift（上述 registry 侧遗留）**。
- **服务重启与健康验收 `[已验证]`**：kickstart agora-sse / cockpit-dashboard / kos.web 后：agora `:8710/health` 200、cockpit `:8090/api/health` 200、kos `:8766/api/v1/search?q=kems` 200 返回真实结果（此前会话回执里的「search 200」实为 `/api/v1/search`，`/search` 404 属路由本貌）。agora 订阅表 total=2（memory/brain 各 1）不增长。

## 2026-12-08 13:0x CST · omlxc 指针抬升 PR 合并与部署面最终 16/16 in_sync 收口

- **指针抬升与 PR `[已验证]`**：使用 `pointer-bump-pr.sh`（omostation `origin/main` 内置编排器）在干净 worktree 内一键完成 `projects/omlxc` 指针抬升（`c24eae1` → `99774ff`）；PR [omostation#5929](https://github.com/starlink-awaken/omostation/pull/5929) 开出，CI 27 pass / 0 fail / 3 skip 全绿后 squash 合并至主干（commit `12c51837ced2`）。
- **部署端拉取与子模块对齐 `[已验证]`**：`~/.local/opt/omostation` fetch 并 `reset --hard origin/main`（HEAD `1c6723604`），`projects/omlxc` `reset --hard 99774ff`；superroot `status --porcelain` 保持为空。
- **全量审计复跑 `[已验证]`**：`deploy_drift_audit.py --superroot-face --json` 结果收敛为：
  - **repo 面**：`total=16, counts={'in_sync': 16}`（此前遗留的唯一 1 处 omlxc `pointer_drift` 彻底消除，16 仓全部 `in_sync`，无 dirty / content_drift / pointer_drift）；
  - **superroot 面**：`verdict='in_sync', behind=0, dirty=[]`，16 个 gitlink pins 判定全部 `in_sync`。
- **服务健康确认 `[已验证]`**：agora `:8710/health` 200 · cockpit `:8090/api/health` 200 · kos `:8766/api/v1/search?q=kems&k=1` 200。

## 2026-12-08 15:5x CST · Fleet Ops 选项2收口：network-health-integrated 等价合入核验 + unit-mac-03 部署 + 等价遗留清理

- **合并核验 `[已验证]`**：`codex/network-health-cycle-integrated-20261206`（`875889e`）经 `git cherry origin/main` 输出 `-` ⇒ 与主干 **patch-id 等价**（PR #10 已 squash 合入为 `2bc2e6f`），不再重复 merge；同源两条分支 `integration/network-health-hub-current-base-20261207`（`f66459e`）、`integration/network-health-hub-origin-main-20261207`（`f29a074`）同法判定等价。Track 2 SSOT 订正确认已在 `origin/main:inventory/hosts.toml:742`（`unit-mac-04 tailnet_ip=100.106.3.109`，经 `3b4f1b8`）。
- **远端核对 `[已验证]`**：`git ls-remote origin main` = `7ed6263`；部署所用 `f4c215d` 经 `git merge-base --is-ancestor` 判定为其祖先 ⇒ 部署面未漂移（7ed6263 仅为并行会话的文档提交）。
- **部署 `[已验证]`**：unit-mac-03（192.168.77.203）主工作树 `reset --hard f4c215d`，`status --porcelain`=0 行；`sync_unit_mac03.sh --check` 无漂移。
- **部署后一轮 cycle 实证 `[已验证]`**：07:49:21Z collect（up=28，PUBLISHED）→ 07:50:12Z heartbeat → derp_tls 地图 OK 2/2 → `SAMPLED observer=unit-mac-03` 三端点全 PASS（infra-net-01-coredns / infra-ops-01-coredns / infra-net-01-ops-https），`resolved=7, opened_or_refreshed=0, pending_reconciliation=false`；`service-health.json` mtime 15:50:14、709B、lifecycle.active=3。
- **等价遗留清理 `[已验证]`**：mini 侧删 3 个工作树（`2026-12-06-network-health-integrated` / `network-health-integration-origin-main-20261207` / `network-health-hub-current-base-20261207`，后者强删前唯一未跟踪文件 `network-health-integration-code-review.md` 已 diff 比对保全至 `~/.local/state/fleet-ops/cleanup-20261208/`）并删 3 条等价分支；节点侧 prune 失效工作树 + 删 `fleet-ops-network-health-main-2bc2e6f`（脏0）+ 删 2 条等价分支。保留：mini 上 `codex/network-health-cycle-20261206`（脏3，并行会话在飞）、`/private/tmp/fo-*` 他轨、节点 `fleet-ops-runbook-fix`（脏1 他轨）与 `wip/*`。
- **观察记录（未处置）**：unit-mac-01 的 system 域 `com.fleetops.cycle`（runs=66, exit 0）跑的是 208 落后 `origin/main` 的旧代 cycle（`c687e02`，无 network-health 步骤、ME/HUB 配置缺失故不触发 service-health）——按上游 ME/HUB 门控只有 unit-mac-03 是权威写者，同步 unit-mac-01 超出本轮授权，登记待后续。
- **证据**：`.omo/evidence/network-health-option2-deploy-cleanup-20261208T1558CST.json`。

## 2026-12-09 14:2x CST 仓库全面治理波次（本会话）

- **未提交改动收口 `[已验证]`**：占位确认无活跃会话（60s mtime 窗口零变化 + 无相关进程）后分 3 个主题提交——`0d3f7cb` fix(ops) sync-backups 别名修复、`7a33666` docs(ops) 12-08 AGY 回执与日志 181 文件、`b1b76ad` docs(claude) CLAUDE.md 重写。
- **worktree/分支清理 `[已验证]`**：22 → 2 个 worktree（删 3 agent + 1 orca + 3 codex + 2 closeout 注册树；保留主仓与 tmp tracki 活跃隔离区）；删 5 条含于 main 的分支（`--is-ancestor` 逐一判定）。脏改动全部先归档至 `~/.local/state/work-agent/governance-backup-20261209/`（8 份 diff/status + 5 个 untracked tar，含 rollup 6656 行 diff 与 46 项 untracked）。
- **closeout 快照清理 `[已验证]`**：删 161 个 202611* 快照回收 ~10Gi（比提问时误估的 ~100M 多，严格按"清 11 月留 12 月"规则执行）；12 月 480 个 / 21G 完整保留。建议后续建立滚动清理机制。
- **source-catalog 重建 `[已验证]`**：用户确认 6 个旧原件系有意移出；删旧 catalog 后 `--refresh` 收缩至现存 17 份来源（含 5 份 11 月报告），`--check` 恢复 PASS（`fe123ce`）。
- **AGENTS.md 瘦身探明 `[已验证]`**：§5 锚点被 tests/scripts 约 140 处引用锁定，白名单保护下安全剥离仅 358 字符（82,227 → 81,869，水位 91%）；激进剥 3,577 字符会破坏 §5.130 等注册锚（model_residency 测试红，已回滚）。深度瘦身需先解耦锚点引用体系，另立项（`40e1996`）。
- **测试 `[已验证]`**：治理全程 7 项 AGENTS 相关合同测试绿；全量 discover 终验见本波次提交后记录。
- **closeout 超龄审计工具立项 `[已验证]`**：新增 `scripts/closeout_retention_audit.py`（只读，480 份 / 0 超龄 / exit 0 真机实测）＋ hermetic 合同测试 9 项（零 skip 面）＋ AGENTS.md 契约表登记（含 `~/.local/state/work-agent/closeouts/` 归属行）＋ `snapshots[].age_days` 进 `VOLATILE_FIELDS`（唯一真源）＋ `.gitignore` 补 `.planning/tmp/`。**同日降级为非探针定位**：立项时按 `*_probe.py` 命名踩到探针级门槛第 7 层（变异验证必须真跑 mutation_harness 拿 N/N），经用户批准改 `*_audit.py` 命名对齐 `deploy_drift_audit` 的「非探针只读审计」模式，探针数回 13 不变。清理动作仍人工批准触发。
- **对齐落地 `[已验证]`**：创造者按对齐报告推荐批准三项——WorldGenesis 侧 `DEC-20261209-09`（J05 应用级恢复验证授权 1A，清理 Owner 待执行前指定）/`10`（work-agent 仓角色登记，部分解决 D18）/`11`（Track-R 登记缺口确认），已提交至 Genesis 本地仓 `22f8084`（按其仓规不擅自 push）；本仓三份 10 月计划头部加 SUPERSEDED 导航声明（landing plan / ITERATION_PLAN / GLOBAL-ITERATION-PLAN，历史内容零删除），plan_coverage 340 项 + 行动页/底片实跑全 CONSISTENT 不破坏。
- **全面推进指令落地 `[已验证]`**：① J05 1A 执行化——DEC-009 复核栏订正（清理 Owner=tracki、期限 2026-12-13）+ codex-to-agy mailbox 交接包 `WG-AGY-J05-APPRESTORE-1A-20261209T1605CST-001.json` + 活会话通知已发出（对方收件箱未读）。② J01 收敛：本地只读盘点止于 `hawkui/health.json`（仅进程健康）——4 个 down 的实时读数在 unit-mac-03 运行节点，挂"待远程核对"（Fleet Ops owner 侧）。③ Track-R lead 仍待创造者指定。
- **系统立项四件套 `[已验证]`**（创造者批 A2/A3/B1/B2/B3 全选）：A2 新增工具七层登记面 checklist（`docs/NEW-TOOL-REGISTRATION-CHECKLIST.md`，本日血泪结晶固化）；A3 AGENTS.md 锚点解耦立项书（`PROPOSED` 状态，140 处引用分类迁移方案，不动测试）；B2 计划生命周期合同 8 项（SUPERSEDED 防复活 + 登记一致性 + 活跃入口 ≤1）；B3 会话租约合同 8 项（`config/session-leases.json` + 冲突/stale 只读读数，读数不是锁）；均入 CI 定向与契约表登记。B1 Genesis 远端备份 `github.com/starlink-awaken/world-genesis`（私有）已建并推送。
- **第二轮对齐评估 `[已验证]`**：核心发现——DEC-20261209-09 已登记但看板 pending_decisions 未消解（J05 授权悬置根因 = 双源同步缺口，已通知 Genesis 看板维护会话）；zcode 5h 池 99% 实证阻塞 FCRP 复核（16:16 CST BLOCKED，R2 展期）；7 池 OPEN 恢复窗口分类 + 跨池调度选项（不代决）。报告落 Genesis `reports/`（`c2b8c96` 已入库推送）。全量 4,738 项 OK 结论行实测。
- **体系架构优化方案 `[已验证]`**（创造者批：Genesis 主导落点 / 同步层优先 / DEC 提案制）：`reports/体系架构优化方案-评审稿-20261209.md` 落 Genesis（`b507cf0` 已推送），四层优化——P0 决策同步合同（拟 DEC-20261209-12 候选，看板刷新纳入 decisions 扫描 + decision_sync_audit 本仓对账审计配套）· P1 锚点解耦 W2/W3 排期 · P2 熔断调度选项包（R-A/B/C 不代决）· P3 L2→L3 收口 SOP（验收门→合同测试翻译四步模式）。评审通知已发 Genesis 活跃会话。实施波次归各仓既有轨道，另按 §5 排期走。
- **详细实施方案 + W2 实测 `[已验证]`**：`reports/体系架构优化详细实施方案-20261209.md`（Genesis `0726034`）——10 波次可执行件（P0 同步合同全文/decision_sync_audit 详案 · P1 W-E2~E4 · P2 执行参数 · P3 SOP 四步+J05 用例）。W2 实测：纯历史块 114 处/2,710 字符（边界修正后，水位 93%→90%）；**新发现 1,708 处遗产引用**（孤儿锚：model_gateway 382/plan_coverage 236/mutation_harness 152…）——锚点系漂移认知债，W-E4 处理。评审通知已发 Genesis 活跃会话。


## 2026-12-09 23:08 CST · PVE 备份追加同步与新档完整性抽核 `[已验证]`

- PVE 21:00 备份晚于当轮 21:00 同步，审计发现源端新增两份归档尚未进入 MBP。确认 MBP 备份卷同步前可用空间 706 GiB 后，通过既有 `scripts/sync-backups.sh` 执行追加同步，结果 `SYNC_OK newest=vzdump-qemu-102-2026_12_09-21_00_16.vma.zst hostcfg=pve-etc-2026-12-09.tar.gz`；脚本采用 `rsync --ignore-existing`，本轮未覆盖或删除历史归档。
- 随后运行 `python3 -B scripts/pve_backup_integrity_audit.py --sample-size 2 --json`：裁决 `green`，两份最新共享归档 SHA-256 均匹配，源端仅轮转保留的旧副本为 MBP 本地独有 12 份，源端无尚未同步归档。MBP 上当日 PVE 配置包 `tar -tzf` 校验通过（23,112 bytes）。
- 本项证明两份新同步归档的字节完整性，不替代这两份归档的应用级恢复演练。完整读数：`.omo/evidence/tracki-j05-pve-nightly-sync-and-hash-20261209T1508Z.json`；Track-I 协作回执：`genesis-collaboration/mailbox/codex-to-agy/track-i-sdr007-j05-pve-sync-live-20261209T1508Z-138.json`。


## 2026-12-10 03:47 CST · J05 当前恢复克隆状态更正

- 经 MBP 严格 pinned SSH 复核，VMID 99110 当前存在且 stopped、`onboot=0`、无网络设备，磁盘为 `vm-fast:vm-99110-disk-0`；源 VM 101 仍 running，PBS 最新 VM101 快照为 `2026-12-09T17:30:04Z`。
- 本次读回更正此前“VMID 99110 absent”的旧快照；此前独立应用健康检查 `APPLICATION_HEALTH_PASS` 与后续无网卡 guest OS 启动验证继续分别有效，不混为同一次验证。未执行删除、恢复、启动、权限或 PBS prune 操作。
- 当前读数：`.omo/evidence/tracki-j05-vm99110-current-state-correction-20261210T0347CST.json`。


## 2026-12-10 03:50 CST · J02 bot-02/03 SSH 主机身份别名收敛

- 复核 MBP `known_hosts`：bot-02/03 的节点别名与各自 Tailnet IP 已有相同 ED25519 pin；MagicDNS FQDN 无对应 known_hosts 项。此前 `tailscale ssh` 严格模式失败来自 FQDN pin 缺失；既有直连 pinned SSH 读数仍为 `DENIED_PUBLICKEY`，所以管理认证及服务健康仍未解决。
- 未接受新密钥、未改 known_hosts、未绕过 strict checking；最新一次别名试探 stderr 未留存，明确记为 inconclusive，不据此改写既有认证结果。
- 证据：`.omo/evidence/tracki-bot02-03-hostkey-alias-correction-20261210T0350CST.json`。


## 2026-12-10 03:52 CST · J03 available-memory 口径只读复核

- unit-mac-04 最新只读读数：vm_stat free pages 1,715,555（16 KiB/page，约 26.1 GiB）；inactive pages 3,048,130（约 46.5 GiB）；`memory_pressure` 报告 79% system-wide free，swap 使用 7.44 MiB / 1 GiB。
- Decision 006 要求 ≥32 GiB available，但未定义按立即 free pages 还是系统可回收页计算。为避免把不同指标互相替代，保持 fail-closed；另外，服务属主批准的认证安全 catalog 路径仍缺失。未停止进程或加载模型。
- 读数：`.omo/evidence/tracki-j03-mac04-memory-availability-semantics-refresh-20261210T0352CST.json`。

## 2026-12-10 03:55:27 CST · VM 99110 隔离启动后状态复核

- 只读复核：VMID 99110 仍为 stopped、onboot=0、无网卡，64G 磁盘仍位于 vm-fast。此前获批的一次隔离启动已到达 Debian 13 / QEMU Guest Agent READY，并正常关机。未重复启动或删除克隆。
- 证据：`.omo/evidence/tracki-j05-vm99110-post-approved-boot-current-readback-20261210T035527CST.json`。

## 2026-12-10 04:00:30 CST · Fleet Ops Hub 周期采集缺失确认

- 严格固定主机密钥 SSH 读回 home Hub：`mini-home-01` 的 `com.fleetops.cycle` 未加载、LaunchAgent plist 缺失、未发现 cron 替代项；`state.json` 停在 2026-12-03 21:02 CST（读取时已超过 6 天）。`service-health-pilot` 与 `incident-feed-shadow` 在运行，但不是全量周期采集器。
- Hub 与 MBP 两份 checkout 均有脏改动且与 `origin/main` 不同步。周期脚本会采集并写状态、通知、推送快照；为避免从脏版本产生第二写方，本轮没有执行或加载。
- 交接：请 B03/Fleet Ops 属主确定权威干净 revision、单一写方、恢复五分钟 LaunchAgent 或替代调度器的决定、维护窗口及回退；B01协调优先级，AGY 保持消费 stale/unknown 语义。
- 证据：`.omo/evidence/tracki-fleetops-hub-cycle-missing-live-20261210T040030CST.json`。

## 2026-12-10 04:02:55 CST · 128G Studio Time Machine 目标仍缺失

- `unit-mac-04` 只读核对：`tmutil destinationinfo` 无目标，`/Volumes/TimeMachine` 不存在；唯一枚举的外置物理盘是 2TB Lexar Model 盘。计划中的 1TB TimeMachine HDD 当前未被系统枚举。
- 已更新 `tasks/USER-ACTIONS.md` 的现场动作：接回 HDD 后由创造者在 Studio 选择备份目标。未挂载、格式化、抹除或开始备份。
- 证据：`.omo/evidence/tracki-j05-unit-mac04-timemachine-current-readback-20261210T040255CST.json`。

## 2026-12-10 04:06:58 CST · Mac-03 Tailscale LaunchDaemon 现役复核

- 严格 SSH 只读复核：`unit-mac-03` 的 `com.tailscale.tailscaled` 在 system 域为 running，socket `/var/run/tailscale.brew.sock`；安装 plist `RunAtLoad=true`、`KeepAlive=true`；Tailnet backend `Running`，地址 `100.93.88.38`。
- 这是运行态与启动策略证据，不是冷启动验收；未重启主机或改动 LaunchDaemon。
- 证据：`.omo/evidence/tracki-unit-mac03-tailscale-launchdaemon-live-current-20261210T040658CST.json`。

## 2026-12-10 04:09:13 CST · J03 内存门槛只读复核

- `unit-mac-04` 总内存 128 GiB，`memory_pressure -Q` 报告系统级 free percentage 79%；32 GiB 门槛相当于总内存的 25%。该读数与内存前置条件已满足相符，但不证明模型身份或运行前 loaded-model 基线。
- 认证安全且获服务属主批准的模型目录读取路径仍未找到。未访问凭据、模型目录 API 或推理接口；未加载模型，未改服务配置。
- 证据：`.omo/evidence/tracki-j03-mac04-memory-pressure-live-20261210T040913CST.json`。

## 2026-12-10 04:13:20 CST · Bot-02/03 Tailnet 健康与身份复核

- 两台 Bot 的 Tailnet `/health` 均返回 HTTP 200；新读到的 ED25519 指纹与既有 LAN pinned HostKey 一致。Bot-02 的只读 SSH 管理认证仍为 `Permission denied (publickey)`；因此未读服务配置或任务隔离状态，也未派发任务。Bot-03 SSH 未重试。
- HTTP 健康与密钥身份核验不构成 Worker 安全准入。后续需由实际属主提供获准管理账号/认证路径，再读取 `lb-worker` 的 isolation guard、身份与服务权限。
- 证据：`.omo/evidence/tracki-j02-bot02-03-tailnet-health-live-20261210T041320CST.json`。

## 2026-12-10 04:14:42 CST · Bot-03 管理认证现读

- bot-03 严格 pinned HostKey 校验通过后，SSH 公钥认证被拒。现场健康接口此前返回 200；当前缺的是管理认证路径，不是已证明的服务掉线。未查看配置、未派发任务。
- 证据：`.omo/evidence/tracki-j02-bot03-ssh-auth-current-20261210T041442CST.json`。

## 2026-12-10 04:19:56 CST · A/B CoreDNS UDP/TCP 现读

- 从 MBP 对 A（`100.127.82.84`）和 B（`100.111.221.105`）各查询 A 与 SOA 记录，并分别使用 UDP/TCP。8 个查询均为权威 `NOERROR`；服务 A 记录及 SOA serial `2026112701` 与 M4 Fleet Ops `inventory/hosts.toml` 一致。
- 这是即时服务读数，不证明周期监控、节点接管、独立上游或 HA。详情：`.omo/evidence/tracki-j01-core-dns-live-udp-tcp-20261210T041956CST.json`。

## 2026-12-10 04:26:42 CST · VM 99110 获批隔离启动复验

- 按本轮具体批准，在 `exec-host-01` 预检 VMID 99110 为 stopped、`onboot=0`、无网卡配置后启动。QEMU Guest Agent 就绪并报告 Debian GNU/Linux 13 / x86_64，随后通过正常 `qm shutdown` 关机并等待完成。
- 最终复核仍为 stopped、`onboot=0`、无网卡；源 VM 101 仍 running。未执行应用检查、网络连接、PBS 源变更或其他 VM 操作。
- 证据：`.omo/evidence/tracki-j05-vm99110-approved-isolated-boot-live-20261210T042642CST.json`。

## 2026-12-10 04:28:29 CST · J01 运维中枢 A readiness 源样本复核

- 在 M4 `unit-mac-03` 只读运行 stdout-only `service_health.py`：A/B CoreDNS 地址、UDP、TCP 均 PASS；A 的 TLS 和 `/healthz` 为 PASS，但 `/readyz` 与 `/ops/summary` 为 503。只提取 readiness 的状态字段，得到 `stale`、source=`unit-mac-03`、age=13,962 秒；现役规则阈值为 900 秒。Fleet state 文件 mtime 为 00:36 CST，部署 HEAD 为 `fdc0511`。
- 结论是源样本过期导致 readiness 降级；没有证据证明网关进程故障或实际故障根因。未运行 cycle、未加载 LaunchAgent、未改服务或网络。
- 已向 AGY、B01、B03 补发只读状态，关联现有 owner-disposition 请求，不重复派工；等待权威属主确认规范 revision 和是否恢复现有周期写者。
- 证据：`.omo/evidence/tracki-j01-a-readiness-source-stale-live-20261210T042829CST.json`；协作回执：`genesis-collaboration/mailbox/codex-to-agy/tracki-j01-a-readiness-stale-followup-20261210T042913CST-004.json`。

## 2026-12-10 04:33:03 CST · PVE 到 MBP 异机备份现读

- 使用只读审计对 PVE 源端与 MBP 本地归档做当前目录覆盖对账，并对两端共有归档抽样重算 SHA-256。PVE 有 19 个归档，本地有 31 个；共有 19 个、远端独有 0 个、本地保留 12 个已轮转归档，覆盖状态为 `local_retention_only`。
- 本次抽中的最新 LXC 110 归档两端 SHA-256 一致；本轮哈希分母为 1/19，不能据此声称 19 个全量校验或应用级恢复通过。未触发同步、删除或覆盖。
- 证据：`.omo/evidence/tracki-j05-pve-backup-current-integrity-sample-20261210T043303CST.json`。


## 2026-12-10 04:36 CST · J05 MBP 备份同步调度纠正复核

- 重读 MBP 现役 `com.localbrain.scheduled-jobs`：LaunchAgent 已加载、当前空闲（非执行时的正常状态），日历触发为 03/08/09/15/21 点；包装脚本在 03/09/15/21 点调用 `sync-backups.sh`。调度日志最近一次修改为 03:00:15，含本日 `SYNC_OK`；下一次同步计划为 09:00。
- 因此 03:02 的“未发现调度”读数已被 03:09 的包装器归属纠正取代。当前备份审计仍只覆盖 19/19 归档名配对及 1/19 SHA 样本；没有改调度、触发同步或改变备份数据。
- 证据：`.omo/evidence/tracki-j05-mbp-wrapper-scheduler-correction-20261210T0309CST.json`、`.omo/evidence/tracki-j05-pve-backup-current-integrity-sample-20261210T043303CST.json`。


## 2026-12-10 04:40 CST · J05 哈希范围记录订正

- 订正 04:33 及 04:36 记录的总体表述：04:33 的单样本命令本身只复核 1/19；但本日 03:19 已另有全量共有集审计，PVE 与 MBP 共有的 19 个归档 SHA-256 为 19/19 匹配。04:33 的目录读回仍显示相同 19 个远端归档全部在本地，远端独有 0。
- 因此当前证据为“03:19 全量共有集哈希通过 + 04:33 名称覆盖及最新归档抽查”，不是“仅 1/19 哈希已验证”。本地独有的 12 个较旧保留归档不在当下 PVE 共有集审计内；哈希一致也不替代应用恢复。
- 证据：`.omo/evidence/tracki-j05-pve-mbp-full-shared-archive-sha256-20261210T0319CST.json`、`.omo/evidence/tracki-j05-pve-backup-current-integrity-sample-20261210T043303CST.json`。


## 2026-12-10 04:44 CST · J03 Mac-04 Model 盘与运行态复核

- 严格 pinned SSH 只读确认：Model APFS 外置盘仍以 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载于 `/Volumes/Model`，2 TB PCIe；oMLX headless LaunchDaemon 为 running，观察到 oMLX server、resident runner、外盘 autostart 与 LiteLLM gateway 进程。未查询模型目录或 loaded-model 身份，因此物理/进程在线不等于模型资格完成。
- 按 Decision 006 的立即可用内存门槛用 `vm_stat` 复核：16 KiB 页面 × 1,740,122 free pages = 26.55 GiB，低于 32 GiB。未发认证请求、未加载/推理、未停止进程；J03 保持 fail-closed。
- 同机 `tmutil destinationinfo` 仍报告无备份目标；Time Machine 1 TB HDD 未配置为目标。本轮未改备份设置。
- 证据：`.omo/evidence/tracki-j03-mac04-model-volume-service-memory-current-20261210T0444CST.json`。


## 2026-12-10 04:49 CST · VM 99110 隔离启动后现状复核

- 通过严格 SSH 配置中的正确别名 `unit-hv-02` 只读复核：VM 99110 为 stopped、`onboot=0`、无 `netX` 设备，64 GiB 磁盘仍在 `vm-fast`；源 VM 101 为 running。此前 `exec-host-01` 未配置为 SSH 别名，DNS 失败属于客户端别名错误，不代表 PVE 不可达。未重复启动、关机或清理。
- 证据：`.omo/evidence/tracki-j05-vm99110-post-approval-current-readback-20261210T0449CST.json`。


## 2026-12-10 04:52 CST · Mac-03 Tailscale LaunchDaemon 现读

- 经 LAN 与已登记 pinned HostKey 只读查询：`system/com.tailscale.tailscaled` LaunchDaemon 为 running，程序 `/opt/homebrew/bin/tailscaled`；本机 `tailscale status` 报告 BackendState=Running、Online=true，名址为 `unit-mac-03.starling-lungfish.ts.net` / `100.93.88.38`。此前 `launchctl bootstrap` EIO 后，现有服务实际仍运行；没有重试 bootstrap、改 plist 或调整 Tailnet policy。
- 本读数不验证特定 peer ACL 是否生效。证据：`.omo/evidence/tracki-mac03-tailscale-launchdaemon-live-20261210T0452CST.json`。


## 2026-12-10 04:55 CST · Tailnet unit-mac-01 到 unit-mac-03 TCP/22 现测

- 从 `unit-mac-01` 实测连接 `unit-mac-03` Tailnet 地址 `100.93.88.38:22`，`nc -z -w 3` 成功。证据仅覆盖该源、目标和时刻的 TCP 可达；未尝试 SSH 账号认证，也未改 Tailnet ACL、防火墙或路由。
- 证据：`.omo/evidence/tracki-tailnet-mac01-to-mac03-tcp22-live-20261210T0455CST.json`。


## 2026-12-10 04:56 CST · Tailnet unit-mac-01 到 unit-mac-03 SSH 认证现测

- 从 `unit-mac-01` 经 Tailnet 到 `100.93.88.38`，以 `HostKeyAlias=192.168.77.203`、严格主机密钥校验、BatchMode、公钥认证执行远端 `true`，退出码 0。当前证明该源到目标的 SSH 用户认证及普通命令可用；不证明 sudo、广泛 ACL 权限或冷启动恢复。未改配置。
- 证据：`.omo/evidence/tracki-tailnet-mac01-to-mac03-ssh-auth-live-20261210T0456CST.json`。


## 2026-12-10 05:01 CST · J01 Mac-03 周期 LaunchAgent 声明与加载态复核

- 从 `unit-mac-01` 经严格 pinned SSH 只读查看 `unit-mac-03`：`/dev/console` 属主为 `root`；用户 LaunchAgent plist 存在，声明每 300 秒执行 `/Users/xiamingxing/Project/fleet-ops/tools/cycle.sh`，但 system 与 `user/502` 域均未加载（`launchctl print` rc 113）；当前用户域列表无 Fleet Ops label。`gui/502` 域查询 rc 125，保持不可判。
- 该证据说明 Mac-03 的这个周期写者未被证明运行，且其声明依赖用户 LaunchAgent；不能据此判断其他主机是否拥有权威写者。未读 plist 环境/凭据字段，未 bootstrap、未跑 cycle、未改部署。证据：`.omo/evidence/tracki-j01-mac03-cycle-launchagent-declared-but-unloaded-20261210T0501CST.json`。


## 2026-12-10 05:04 CST · J01 Mac-03 周期脚本运行源漂移复核

- 对 LaunchAgent 指向的 live `tools/cycle.sh` 只读核验：Mac-03 上 `fleet-ops` HEAD=`fdc051170eed3b86b6282535f20cb500228f724c`，该脚本有未暂存修改（11 行新增、16 行删除），当前 SHA-256=`5ce17428804174587b63d9bc7fb0b59963127f0ef1311e107217e5828c1ea2f5`。
- 因实际周期会执行采集、通知、Tailnet Serve 守卫及快照推送，未在未审阅的脏脚本上 bootstrap 或手动运行。需源属主核准脚本差异与权威写者位置后再决定恢复方式。未查看 diff 正文，未修改任何文件。证据：`.omo/evidence/tracki-j01-mac03-cycle-runtime-source-dirty-20261210T0504CST.json`。


## 2026-12-10 05:09 CST · J01 Mac-03 周期脚本差异只读复核

- 只读复核 live dirty `tools/cycle.sh` 和新加的 `tools/serve_guard.py`。差异删除 `unit_endpoint_health` 与 `service_health_monitor` 两个周期健康采样；Serve 守卫把 tailscale status/JSON 读取错误折成空配置，可能继续执行 `tailscale serve --bg` 写入；`snapshot_push` 改为向最终 `state.json` 路径直接 scp；`v6_exposure` 调用不再显式传入旧 fixed-vantages-dir。逐项列为源属主需裁决的行为变化，未擅自判为预期。
- 最新用户 LaunchAgent 列表仍无 `com.fleetops.cycle`；未运行脚本、未 bootstrap、未修改 Tailnet Serve 或快照。Fleet Ops 源工作树仍脏，Serve helper 仍未跟踪，因此当前不具备可恢复的固定版本。
- 已通过现有 mailbox 向 AGY、Track-A、B01、B03 回报差异并请求源属主裁决；等待回执。
- 证据：`.omo/evidence/tracki-j01-mac03-cycle-diff-readonly-review-20261210T0509CST.json`；协作回执：`genesis-collaboration/mailbox/codex-to-agy/tracki-j01-cycle-diff-readonly-review-20261210T0509CST-007.json`。


## 2026-12-10 05:12 CST · J02 Bot-02/03 严格 HostKey 别名与用户认证复核

- 使用清单 Tailnet IP 和本机已登记 `HostKeyAlias=unit-bot-02/03`，强制 `StrictHostKeyChecking=yes`，只执行远端 `true`。两台均越过主机密钥校验并到达用户认证阶段，随后拒绝 `xiamingxing` 公钥（`Permission denied (publickey)`，退出码 255）。这修正了此前 Tailscale SSH 的主机名匹配失败归因；服务运行态仍不可判，不能判为节点离线。
- 未绕过主机密钥、未尝试密码、未安装密钥、未 sudo、未探查服务或派工。已向 AGY、Track-A、B01、B03 回报并请求获准管理账号/恢复路径。
- 证据：`.omo/evidence/tracki-j02-bot02-03-strict-hostkey-user-auth-refresh-20261210T0512CST.json`；协作回执：`genesis-collaboration/mailbox/codex-to-agy/tracki-j02-bot02-03-pinned-hostkey-auth-readback-20261210T0512CST-002.json`。


## 2026-12-10 05:15 CST · J02 Bot-02/03 Tailnet 与 SSH 端口现测

- 新一轮只读读数：`tailscale ping` 对 bot-02/03 均 PASS，约 1 ms，路径分别经 `192.168.77.22:41641` 与 `.23:41641`；两台 Tailnet TCP/22 均成功。严格固定 HostKeyAlias 的 SSH 到达用户认证后返回 `Permission denied (publickey)`。结论是节点与网络在线、sshd 可达，缺口在获准用户认证；不判节点离线。
- Tailscale 客户端 1.106.4，服务端 1.106.3，版本不同告警记录为观察项。本轮未登录、未尝试密码、未配置密钥、未更改服务或派工。
- 证据：`.omo/evidence/tracki-j02-bot02-03-tailnet-ping-tcp22-live-20261210T0515CST.json`；协作回执：`genesis-collaboration/mailbox/codex-to-agy/tracki-j02-bot02-03-tailnet-and-tcp22-live-20261210T0515CST-003.json`。


## 2026-12-10 05:17 CST · J02 Bot-02/03 worker 健康端点现测

- 经 Tailnet 对登记的 `:8080/health` 只读 GET：bot-02 与 bot-03 均 HTTP 200、`ok=true`，返回的 `worker_id` 分别与节点相符。结合 05:15 的 Tailnet ping/TCP22 与 05:12 严格 SSH 读数，当前为“节点/SSH 服务/worker health 在线；管理用户认证拒绝”。
- 这不证明 systemd hardening、worker 进程树隔离、资源上限、独立停止/清理或正式派工资格。未调用任务端点、未做 SSH 权限尝试之外的登录、未更改服务。
- 已把结果回报 AGY、Track-A、B01、B03，继续请求获准的只读系统管理路径。证据：`.omo/evidence/tracki-j02-bot02-03-health-live-20261210T0517CST.json`；协作回执：`genesis-collaboration/mailbox/codex-to-agy/tracki-j02-bot02-03-health-live-20261210T0517CST-004.json`。


## 2026-12-10 05:25 CST · J02 Bot-02/03 root 管理入口与 worker 隔离现况

- 依据 Fleet Ops `inventory/hosts.toml` 的 `ssh_user=root` 与登记密钥，使用固定 HostKey、`StrictHostKeyChecking=yes` 的 SSH 只读命令成功登录 bot-02/03；此前 `xiamingxing` 公钥拒绝是账号不匹配，不是节点离线。
- 两台 `worker.service` 当前均 active，仍以 root 运行；资源上限为 CPUQuota=150%、MemoryMax=4G、TasksMax=100。NoNewPrivileges、ProtectSystem、ProtectHome、PrivateTmp/Devices、内核保护、RestrictSUIDSGID 等多项隔离项关闭/未设置；`systemd-analyze security` 均为 9.6 UNSAFE。
- 两台服务均监听 `0.0.0.0:8080`；从 MBP 的单位 LAN 地址 `192.168.77.2` 对 `/health` 发只读 GET，均返回 200 且 worker_id 匹配。只证明 LAN 上健康路由可达，不推断 WAN 暴露或 Tailnet ACL 范围。
- 未更改配置、未 reload/restart、未调用任务端点。服务隔离及正式 Worker 准入仍不通过；下一步须先形成可回退的非 root/systemd sandbox 变更合同，再由服务属主确认运行路径和维护窗口，不能把当前健康 200 当成准入。
- 证据：`.omo/evidence/$tracki-j02-bot02-03-root-ssh-systemd-and-lan-exposure-20261210T052505CST.json`。

## 2026-12-10 05:31 CST · J05 PVE→MBP 备份完整性只读刷新

- 在 MBP 使用现有严格固定主机密钥的 PVE 备份审计器，重算最新共有归档的本地及远端 SHA-256。两端共有 19 个归档，哈希抽样池 19；最新样本 `vzdump-lxc-110-2026_12_09-23_15_04.tar.zst` 两端均为 `e81bba2b5e5ba932358b6f608d79af1ee2135ec44f3e4be994ba319aaf6a67dc`。本地 31 个归档、远端 19 个；12 个本地独有历史归档为源端轮转后的保留副本，未发现远端独有归档。最新归档两端文件名一致，本地新鲜度约 0.26 天；本次状态 `verdict=green`、`coverage_state=local_retention_only`。
- 该次只读审计未同步、覆盖或删除备份。单个共有归档哈希匹配不等于对全部 19 个逐件重算，也不证明异机故障域或应用级恢复；此前 19/19 全量哈希证据仍单独保留。
- 回执：`.omo/evidence/tracki-j05-pve-backup-current-integrity-sample-20261210T0531CST.json`。

## 2026-12-10 05:32 CST · J05 MBP 备份同步调度器现况补充

- MBP 本机只读复核确认 `com.localbrain.scheduled-jobs` LaunchAgent 已加载，日程 03/08/09/15/21 点，备份同步子任务为 03/09/15/21 点；当前非运行进程符合日历触发形态，最近一次退出码 0。调度日志 mtime 为 03:00，含最新 `SYNC_OK` 标记；同时保留 12/08 21:00、12/09 03:00 和 09:00 的 SSH 公钥认证失败，不能将历史失败抹去。
- 该任务仍属于登录用户 LaunchAgent、`RunAtLoad=false`；无图形登录的重启后自动恢复尚未验证。本轮未改调度、密钥或同步脚本。
- 回执：`.omo/evidence/tracki-j05-mbp-scheduled-jobs-current-readback-20261210T0532CST.json`。

## 2026-12-10 05:36 CST · J03 128G Studio 原生 oMLX 与 Model 卷只读现测

- 固定 HostKey SSH 只读确认 Model UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 挂载，Qwen3-4B 候选目录存在且约 923 GiB 空闲；系统 oMLX LaunchDaemon running，`/health` 为 healthy。
- 现役健康读数为 `model_count=2`、`loaded_count=2`、默认模型 `MiniCPM5-1B-MLX`，与此前 Decision 006 记录的零加载基线不同。原审批要求运行前基线及卸载后恢复，且变更的服务/资源基线需刷新；因此本次停止在认证和模型操作前。
- 原始内存读数：16 KiB 页，free pages 1,739,344（立即空闲下限约 26.54 GiB），`memory_pressure -Q` 显示 79%。前者不是总可用内存，后者不能换算为 GiB；决策要求的 ≥32 GiB 可用内存仍未证明。未读取凭据，未发认证请求、未加载/推理/卸载模型，也未改服务。
- 证据：`.omo/evidence/tracki-j03-mac04-native-omlx-physical-readonly-refresh-20261210T0536CST.json`。

## 2026-12-10 05:39 CST · J05 Studio Time Machine 盘与目标复核

- 经严格 SSH 只读查询 `unit-mac-04`：外接物理盘仅有 2 TB Model（UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`）；未枚举计划中的 1 TB TimeMachine HDD，`tmutil destinationinfo` 仍无目标，`tmutil status` 显示无运行中备份，`/Volumes/TimeMachine` 未挂载。
- 这只证明当前系统未看到该 HDD，不推断磁盘损坏。未挂载、格式化、抹除或配置 Time Machine。
- 证据：`.omo/evidence/tracki-j05-unit-mac04-timemachine-current-readback-20261210T0539CST.json`。


## 2026-12-10 05:48 CST · J01 unit-mac-03 周期采集运行态只读刷新

- 严格 SSH 复核 `unit-mac-03`：`com.fleetops.cycle` 未出现在 launchctl 已加载列表，system 域不存在该服务，`gui/502` 仍返回域不支持（125），本次进程列表未观察到周期脚本。Fleet Ops 状态文件 mtime 为 2026-12-10T00:36:02.732447+08:00，观测时已陈旧 312.4 分钟。
- 仅能判定 unit-mac-03 当前没有已证明的周期写者；不能据此断言其他主机没有权威写者。此前已向 AGY/B01/B03 提交的属主确认与源改动审查请求继续有效，本次无新状态变化，未重复发送。
- 未启动、bootstrap 或手动执行周期；未改服务、状态、告警或源文件。
- 证据：`.omo/evidence/tracki-j01-mac03-cycle-runtime-refresh-20261210T054824+0800.json`。


## 2026-12-10 05:53 CST · J03 128G Studio 内存门槛与现役模型基线复核

- 只读复核确认 `/Volumes/Model` UUID 仍为 `74AFF121-F175-4001-BC1B-41108B19DB9B`，native oMLX LaunchDaemon running，`/health` HTTP 200/healthy。当前健康体不含 `model_count`/`loaded_count`，因此零加载基线无法从该接口证明。
- 目标机 `memory_pressure` 手册说明 free percentage 的可用内存语义。当前 79% × 128 GiB ≈ 101.12 GiB，观测时超过 Decision 006 的 32 GiB 门槛；这是时间点读数，任何运行前必须立即重测。
- Decision 006 本轮仍不具备执行条件：精确模型身份的安全认证 helper 未获服务属主确认，且当前健康体无法证明要求的 zero-loaded baseline。未访问凭据、未调用认证 API、未加载/推理/卸载模型，也未修改服务、配置或卷。
- 证据：`.omo/evidence/tracki-j03-mac04-memory-gate-and-health-refresh-20261210T055353CST.json`；协作状态已送现有邮箱：`/Users/xiamingxing/Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/codex-to-agy/tracki-j03-mac04-memory-gate-and-health-refresh-20261210T055353CST.json`。


## 2026-12-10 05:55 CST · Tailscale Mac01→Mac03 精确 SSH 规则现读

- 从 `unit-mac-01`（`100.85.78.34`）实测到 `unit-mac-03`（`100.93.88.38`）：TCP 22 PASS，严格公钥 SSH 执行 `true` PASS，源节点 Tailscale Online。既有策略回执确认该精确规则已写入且临时 API key 已自撤销，本次未改策略、未使用 key。
- 不代表冷启动恢复、sudo 权限或其他网络权限已验收。
- 证据：`.omo/evidence/tracki-tailnet-mac01-to-mac03-rule-effective-live-20261210T055524CST.json`；状态已写入现有跨链路邮箱：`/Users/xiamingxing/Documents/@WorldGenesis/world-genesis-v1.0/genesis-collaboration/mailbox/codex-to-agy/tracki-tailnet-mac01-to-mac03-rule-effective-live-20261210T055524CST.json`。


## 2026-12-10 06:07 CST · J05 恢复副本 VM 99110 隔离状态复核

- 经严格主机密钥 SSH 只读核对 `exec-host-01`：恢复副本 VM 99110 为 stopped、`onboot=0`、无 `netX` 网卡，64G 磁盘仍位于 `vm-fast`。
- 源 VM 101 仍为 running、`onboot=1`，业务网卡 `net0` 保持在 `vmbr0`；本轮未启动/停止或修改任一 VM。
- 这只证明当前 PVE 状态与隔离配置，不证明来宾数据新鲜度或应用级恢复。
- 证据：`.omo/evidence/tracki-j05-vm99110-isolated-restore-state-live-20261210T0607CST.json`。


## 2026-12-10 06:16 CST · Fleet Ops 单次刷新与周期采集缺口

- 经严格 SSH 确认 `unit-mac-03` 可达；既有 `com.fleetops.cycle` plist 存在且声明每 300 秒运行，但没有加载到 `user/502`。周期脚本当前有未提交修改，并引用一份未跟踪的 `serve_guard.py`；未启动该脚本，以免未经审查触发 Tailnet Serve 运行时写操作。
- 使用未改动的 `/opt/homebrew/bin/python3.13 -B tools/collect.py` 做了一次不发告警的采集，刷新 Fleet Ops 权威状态快照。36 台资产中 up=28、down=5、skipped=3；DOWN 为 `infer-01`、`embp2014`、`285h-02`、`bwg2`、`compute-i9-01`。维护检查为 `PASS=0/PENDING=23/BLOCKED=14/INVALID=0`、inventory OK、snapshot FRESH。
- 此次仅恢复了单次新鲜读数，周期采集仍未恢复；DOWN 仅表示本轮采集结果。证据：`.omo/evidence/tracki-fleetops-oneshot-refresh-and-cycle-gap-live-20261210T0616CST.json`。


## 2026-12-10 06:25 CST · J01 周期恢复独立审查阻断

- 独立只读审查对 unit-mac-03 脏 `cycle.sh` 与未跟踪 `serve_guard.py` 给出 `BLOCK / REQUEST_CHANGES`：Serve 状态 CLI 失败或 JSON 不合法会被折成空配置，默认路径继而可能调用 `tailscale serve --bg` 写配置；周期调用未限定 hub；同一 diff 还移除两个健康采样器并变更快照写入及 IPv6 探测参数，均无独立采纳证据。
- 当前只读 Serve 状态下 `:3000` 和 `:18633` 与期望目标一致；LaunchAgent 仍未加载，周期日志最后时间为 00:36:11。未执行 guard、未加载周期、未变更 Tailnet。独立报告：`.omo/evidence/cycle_guard_review-code-review.md`；现场证据：`.omo/evidence/tracki-j01-cycle-guard-independent-block-live-20261210T0625CST.json`。

## 2026-12-10 06:26 CST · J03 Mac-04 Model 盘与本地服务现读

- `/Volumes/Model` 仍挂载，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，2 TB PCIe/APFS。两个 `mlx_lm.server` 进程引用盘内 Devstral、GLM 路径；本机回环 `8082/8083` 的 `GET /v1/models` 都返回 HTTP 200 和匹配的模型路径。
- 这是物理卷、进程参数和本地模型目录应答证据，不是推理、native oMLX 准入、生产路由、冷启动或缺盘恢复验收。未执行推理、加载/卸载或服务变更。证据：`.omo/evidence/tracki-j03-unit-mac04-model-physical-runtime-live-20261210T0626CST.json`。

## 2026-12-10 06:31 CST · J03 原生 oMLX 模型根及认证助手兼容性复核

- Mac-04 现役 system LaunchDaemon `com.local.work-agent.studio-omlx-headless` 运行健康，绑定 loopback:8000；`/health` 报 `MiniCPM5-1B-MLX`，但不提供 `model_count`/`loaded_count`。运行脚本把 `model_dir` 与 `model_dirs` 限定在内置盘 `~/.local/share/work-agent/models`，并非 Model 外盘。
- 外盘 Devstral/GLM 的 8082/8083 是独立 `mlx_lm.server`。现有 `verify-local-backend.py` 虽使用内存认证读取 `/v1/models`，却绑定旧 GUI LaunchAgent 和内置模型身份；未运行，不能作为当前 system 服务的属主批准控制路径。
- Decision 006 明确不含配置修改；在属主确认权威模型根、批准兼容的认证只读目录/loaded-count 基线方法，以及外盘缺失时的恢复责任之前，不加载/推理、不修改服务。证据：`.omo/evidence/tracki-j03-mac04-native-backend-root-and-helper-mismatch-live-20261210T063101CST.json`；属主请求已送现有协作邮箱，等待 ACK。

## 2026-12-10 06:38 CST · J03 外盘模型服务自启与挂载恢复只读验收

- 当前 `com.omlx.autostart`、`com.omlx.gateway`、`com.omlx.resident` 三个 system LaunchDaemon 均运行，配置 `RunAtLoad`、失败重拉及监视 Model 卷 `models.json`；其进程在 2026-12-08 实际启动后 8–10 秒启动，当时 Model UUID 已挂载。
- mount helper 实为 `com.work-agent.model-volume-mount` LaunchDaemon，按 UUID 每 60 秒运行；`launchctl print` 显示 2678 次运行且最后退出码 0。脚本只在该 UUID 存在但未挂载时调用 `diskutil mount`。卷缺失启动/恢复没有被实际模拟或观察。
- 网关 `:4000/health` 超时，但 `/health/readiness` 与 `/health/liveliness` 均 200；这不等于模型路由推理通过。未认证、推理、加载、重启或改变服务/卷。证据：`.omo/evidence/tracki-j03-mac04-model-daemon-and-volume-recovery-live-20261210T063800CST.json`；现有邮箱已补交状态。

## 2026-12-10 06:40 CST · J03 loopback 模型目录交叉复核

- 未带认证的本机 `GET /v1/models`：LiteLLM `:4000` 返回 20 个别名；外盘 Devstral 后端 `:8082` 与 GLM 后端 `:8083` 分别返回自身模型路径；native oMLX `:8000` 返回 401。响应仅提取 ID 并丢弃原文。
- 网关别名 `glm` 不能证明后端指向 `:8083`；模型目录可见不等于业务路由或推理成功。未发认证、未读取配置/凭据、未进行加载或推理。证据：`.omo/evidence/tracki-j03-mac04-loopback-catalog-readonly-live-20261210T064031CST.json`；状态已发送至现有协作邮箱。

## 2026-12-10 06:43 CST · J01 Fleet Ops 单次采集恢复新鲜快照

- 在 unit-mac-03 对干净且有跟踪的 `tools/collect.py` 执行一次 `/opt/homebrew/bin/python3.13 -B tools/collect.py`，未带 `--notify`，退出码 0。36 台资产：up=29、down=4（`embp2014`、`285h-02`、`bwg2`、`compute-i9-01`）、skipped=3。维护检查 `inventory=OK`、`snapshot=FRESH`、`PASS=0/PENDING=23/BLOCKED=14/INVALID=0`。
- 周期任务仍未加载、无周期进程，最后日志仍是 00:36:11；单次采集只更新当前状态文件，不代表周期恢复。未运行 dirty `cycle.sh`/`serve_guard.py`、未加载服务、未发告警、未改代码或 Tailnet。证据：`.omo/evidence/tracki-j01-fleetops-oneshot-refresh-live-20261210T064344CST.json`；状态已发至现有协作邮箱。

## 2026-12-10 06:51 CST · J03 Mac-04 认证助手与资源基线复核

- 原生 oMLX system LaunchDaemon 仍 running，`/health` HTTP 200，但响应不含 `loaded_count`/`model_count`。Model UUID 已挂载，获批 Qwen3-4B 目录存在；主机 128 GiB，`memory_pressure -Q` 报系统空闲 79%。
- 在已知服务专用目录按文件名和 AST 查找认证助手，未发现与本服务兼容且获属主批准的路径；未读取 `settings.json`、钥匙串或凭据，未发认证请求、加载、推理或卸载。故 Decision 006 仍不能越过认证模型身份及加载基线门槛。
- 证据：`.omo/evidence/tracki-j03-mac04-current-auth-path-and-memory-preflight-20261210T065137CST.json`；状态消息已送现有协作邮箱。


## 2026-12-10 07:00 CST · J03 Mac-04 health 嵌套计数更正；J05 VM99110 复核

- 更正 06:51 只检查顶层字段的解释：Mac-04 当前 `/health` 将 `model_count=2`、`loaded_count=2` 放在 `engine_pool` 内；当前 `default_model=MiniCPM5-1B-MLX`。旧证据保留，字段缺失结论由本次嵌套解析读数取代。认证模型身份/路径仍未核实，属主批准的安全认证助手仍待确认；Decision 006 仍阻塞在认证目录与加载之前。未读凭据或钥匙串，未发认证请求、未操作模型或修改服务。证据：`.omo/evidence/tracki-j03-mac04-health-nested-engine-pool-baseline-correction-20261210T0700CST.json`；更正已送 AGY、Track-A、B01、B03。
- 对用户批准的 VM 99110 一次性隔离启动，既有执行回执证明 04:26 CST Guest Agent 已就绪并识别 Debian 13，随后完成关机；本次 07:00 CST 只读复核仍为 stopped、`onboot=0`、无网卡，磁盘保留在 `vm-fast`。该一次性批准已消耗，本轮未再次启动。当前读数：`.omo/evidence/tracki-j05-vm99110-post-approval-current-readback-20261210T0700CST.json`；启动回执：`.omo/evidence/tracki-j05-vm99110-approved-isolated-boot-live-20261210T042642CST.json`。


## 2026-12-10 07:05 CST · J03 Mac-04 :4000 网关只读目录复核

- 对与 Decision 006 :8000 native service 不同的 `com.omlx.gateway` `127.0.0.1:4000` 做无认证只读 GET：`/health/readiness` 与 `/health/liveliness` 均 HTTP 200；`/health` 3 秒超时；匿名 `/v1/models` HTTP 200、20 项。未保存目录响应或 ID，不触碰凭据、未认证、未加载/推理/卸载。网关目录不证明 Qwen 到 `/Volumes/Model` 的路径映射，也不证明 :8000 的加载基线。已将此项作为现有 owner request 的补充回传。证据：`.omo/evidence/tracki-j03-mac04-com-omlx-gateway-anonymous-readiness-and-catalog-20261210T0705CST.json`。


## 2026-12-10 07:09 CST · J01 Fleet Ops 官方单次采集刷新

- M4 `unit-mac-03` 上 `tools/collect.py` 在 HEAD `fdc0511`、脚本工作树干净（SHA-256 `5ba40c34…5769b8`）时以 `/opt/homebrew/bin/python3.13 -B tools/collect.py` 运行成功，未带 `--notify`。36 个采集对象：29 up、4 down（`embp2014`、`285h-02`、`bwg2`、`compute-i9-01`）、3 skipped；37 项 inventory 中另含 1 个 proposed/unsampled。`maintenance_check.py` 即刻读到 inventory OK、snapshot FRESH，`PASS=0/PENDING=23/BLOCKED=14/INVALID=0`。周期 LaunchAgent 仍未加载；未运行脏 `cycle.sh`/`serve_guard.py`，未发告警、改源、改配置或网络。证据：`.omo/evidence/tracki-j01-fleetops-oneshot-refresh-live-20261210T070905CST.json`；状态已回传 AGY、Track-A、B01、B03。该读数不表示周期采集或故障切换已恢复。


## 2026-12-10 07:13 CST · J05 PVE→MBP 备份覆盖与哈希复核

- 运行现有只读审计器：源端 19 个归档，MBP 31 个；19 个源端归档均在本地，另有 12 个较旧本地保留件。最新归档两侧同名，MBP 年龄 0.33 天。对最新共享归档抽样 SHA-256 匹配，verdict `green`。
- 这只证明当前目录覆盖与一个归档样本完整性，不等于应用级还原验收。本次未触发同步、覆盖、删除、还原或 PVE 配置变更。证据：`.omo/evidence/tracki-j05-pve-mbp-backup-integrity-live-20261210T071304CST.json`；已发至现有协作邮箱。


## 2026-12-10 07:21 CST · J05 NAS 备份服务与调度面只读复核

- `syncbackup_serv.service` 当前 active/running，但 unit disabled；`Result=success`、主进程退出码 0、重启 0。系统级 systemd timers、`/etc/crontab`、`/etc/cron.d` 及标准 cron 脚本目录未发现备份/同步任务。root crontab 无法非交互读取，UGOS 原生 Task Manager 未核验；因此备份自动调度仍 UNKNOWN，服务在线不代表备份已计划执行。
- 只读检查，未读取用户数据，未触发备份或还原，未改配置。证据：`.omo/evidence/tracki-j05-nas-syncbackup-runtime-and-schedule-readback-20261210T072119CST.json`；已发至现有协作邮箱。

## 2026-12-10 07:34 CST · J01 周期写者阻塞原因与 Time Machine 盘复核

- `unit-mac-03` 上 `com.fleetops.cycle` plist 有效、周期 300 秒，但 `user/502` 中没有该任务；快照 mtime 仍停在 07:09:05，未观察到 cycle 进程。目标 checkout 为 `fdc0511`，`tools/cycle.sh` 有未提交差异：移除 `unit_endpoint_health` 与 `service_health` 两次采样，新增 `serve_guard`，并改变快照推送和 IPv6 探测参数。该脚本是 LaunchAgent 实际执行目标；未 bootstrap，避免启动未经复核的脏运行代码。等待 Fleet Ops owner 在现有 J01 记录中核对并裁决，不创建重复任务。
- `unit-mac-04` 外置物理设备仍只有 2 TB Model SSD；1 TB Time Machine HDD 未枚举，`tmutil destinationinfo` 无目标，备份未运行。现场接盘仍按 [USER-ACTIONS #59](USER-ACTIONS.md) 处理。
- 本轮只读，未改 Fleet Ops checkout/服务、告警、磁盘或备份配置。证据：`.omo/evidence/tracki-j01-cycle-runtime-dirty-source-and-tm-absence-20261210T0734CST.json`。

## 2026-12-10 07:38 CST · J03 Model 卷与现役推理服务只读复核

- `unit-mac-04` 的 `/Volumes/Model` 仍以 APFS 挂载，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，容量 2.0 TB。`:8000/health` 返回 healthy，并自报 `model_count=2`、`loaded_count=2`；匿名 `GET /v1/models` 返回 401，因此本轮不能确认 catalog 中模型身份及其与外盘权重的映射。
- 另有 2 个 `mlx_lm.server` 进程的模型路径位于 Model 卷，LiteLLM gateway 进程也从该卷运行。进程与健康字段不等于推理质量或正式模型资格；本轮未请求认证、加载模型或运行推理。
- 证据：`.omo/evidence/tracki-j03-mac04-model-volume-and-runtime-live-20261210T0738CST.json`。

## 2026-12-10 07:45 CST · Decision 006 当前前置门复核

- 只读预检确认 Decision 006 指定的 Qwen3-4B 候选目录存在；Model 卷 UUID 匹配；现役 `com.local.work-agent.studio-omlx-headless` 为 running；系统空闲内存 79%，满足 32 GiB 下限。`:8000/health` 仍报告 `loaded_count=2`，不得按旧的 0-loaded 基线继续。
- 认证模型目录仍返回 401，且无属主批准的内存认证 helper；因此尚不能确认模型 ID 与指定路径绑定，也不能继续单次加载/推理/卸载。未读凭据、未发认证请求、未运行模型操作。
- 证据：`.omo/evidence/tracki-j03-decision006-preflight-candidate-memory-20261210T0745CST.json`。


## 2026-12-10 07:52 CST · VM 99110 新批准的隔离启动复验

- 预检确认 VM 99110 stopped、`onboot=0`、无 `netX`，源 VM101 running。按本次新批准启动一次；PVE 在 Guest Agent ping 时报告 agent 未运行，未能读取来宾系统信息。随后执行正常 `qm shutdown`，并确认 VM99110 最终 stopped、仍无网卡且 `onboot=0`，VM101 仍 running。
- PVE 启动时输出 `generating cloud-init ISO`；没有修改源 VM 或 PBS 备份。本次尝试不替代 04:26 已成功识别 Debian 13 的先前回执，也不重新启动。
- 证据：`.omo/evidence/tracki-j05-vm99110-isolated-boot-attempt-20261210T0752CST.json`。


## 2026-12-10 07:47 CST · J05 NAS 备份调度门状态登记

- 只读读回：`taskmgr_serv.service` active/enabled、Result success、NRestarts=0；`syncbackup_serv.service` active/running 但 unit disabled，Result success、ExecMainStatus=0、NRestarts=0，进程自 12 月 2 日起运行。可见的 12 个 systemd timer 中未观察到对应同步任务；root crontab 当前读取权限不足。
- UGOS 原生 TaskManager 任务列表、最近成功时间和目标路径仍未核验，因此调度和备份结果保持 UNKNOWN；没有触发备份/恢复或修改 NAS 数据/配置。
- 证据：`.omo/evidence/tracki-j05-nas-syncbackup-taskmgr-gate-20261210T0747CST.json`；对应现场只读操作保留在既有 USER-ACTIONS #58。


## 2026-12-10 08:00 CST · J02 Bot-02/03 worker 现役隔离面复核

- 严格 HostKey 下 root SSH 两台均成功；`worker.service` 仍 active/running、User=root，存在 `20-lb-task-02-p1.conf` drop-in，监听 `0.0.0.0:8080`，systemd-analyze 仍为 9.6 UNSAFE，CPU/内存/任务数上限仍为 150%/4GiB/100。
- 只读取 `/opt/lb-worker`、`/var/lib/lb-worker`、`/etc/lb-worker` 的属主与权限：分别 root:root 0755、0700、0700；健康 GET 可确认各自 worker_id 与 ok=true，但 running/queued 返回 null，不据此推断空闲。未读凭据值、未改配置/重启、未发任务。
- 非 root 迁移需要先由服务属主确认身份、持久化目录写权、凭据读取权和维护回退合同。证据：`.omo/evidence/tracki-j02-bot02-03-worker-current-readonly-20261210T0800CST.json`。


## 2026-12-10 08:02 CST · J01 Fleet Ops 官方单次采集刷新

- M4 `unit-mac-03` 上 `tools/collect.py` 在 HEAD `fdc0511` 且自身干净（SHA-256 `5ba40c34…5769b8`）时，以 Python 3.13 单次运行成功，无 `--notify`：29 up、4 down（`embp2014`、`285h-02`、`bwg2`、`compute-i9-01`）、3 skipped。
- 官方 `state.json` mtime 更新至 08:01:59；`maintenance_check.py` 读回 inventory=OK、snapshot=FRESH，PASS=0/PENDING=23/BLOCKED=14/INVALID=0。
- 只运行官方 one-shot collector；未启动脏 `cycle.sh`、未运行 serve_guard、未发通知或改配置。周期 LaunchAgent 和网络健康自然周期采样仍未验证/未恢复。证据：`.omo/evidence/tracki-j01-fleetops-official-oneshot-20261210T080224CST.json`。

## 2026-12-10 08:05 CST · J05 VM 99110 隔离状态后续复核

- 严格 SSH 只读回读确认 VM 99110 仍 stopped、`onboot=0`、没有网络接口；恢复盘仍为 `vm-fast:vm-99110-disk-0`，源 VM101 running。没有再次启动 VM、触碰磁盘或执行 Guest Agent 探测。
- 此回读只证明克隆仍处于隔离状态，不代表应用级恢复验收；先前一次获批启动已因 Guest Agent 不可用而正常关机。
- 证据：`.omo/evidence/tracki-j05-vm99110-post-boot-isolation-current-20261210T0805CST.json`。

## 2026-12-10 08:08 CST · J05 PVE→MBP 备份完整性与覆盖刷新

- 官方只读审计重新读取 PVE 源端 19 个归档与 MBP 本地 31 个归档：两端共有 19 个、本地独有 12 个、远端独有 0 个；最新共有归档为 `vzdump-lxc-110-2026_12_09-23_15_04.tar.zst`。唯一抽样文件两端 SHA-256 匹配，完整性裁决 `green`，覆盖状态单独报告为 `local_retention_only`，本地最新归档年龄约 0.37 天。
- 该读数证明一个样本和当下目录覆盖关系，不证明应用级可恢复性。未触发同步、恢复、覆盖、删除或 PVE 配置变更；未运行测试。
- 证据：`.omo/evidence/tracki-j05-pve-mbp-backup-integrity-live-20261210T080754CST.json`。

## 2026-12-10 08:10 CST · J05 VM101/102 最新归档双端哈希与压缩流检查

- 将官方只读备份审计抽样扩至 3 份：最新 CT110、VM102、VM101 归档均在 PVE 与 MBP 两端重算 SHA-256 并匹配；19 个共有归档中仍有 12 个本地旧保留副本，当前无远端独有归档，整体覆盖标记 `local_retention_only`。
- 本地三份归档的 `zstd -t` 全部通过；CT110 归档解压到管道并由 `tar -tf -` 读取目录表通过，未落盘解包。VM101/102 的 VMA 容器未做专用 VMA 解析，应用级恢复仍未由本次检查证明。
- 未执行同步、覆盖、删除、恢复或 PVE 配置操作；未运行软件测试。证据：`.omo/evidence/tracki-j05-pve-latest-vm-archives-sha-zstd-20261210T0810CST.json`。


## 2026-12-10 08:15 CST · J05 VM101/102 VMA 原生格式校验

- 在 PVE `unit-hv-02` 上使用 `/usr/bin/vma verify`，将两份最新 `.vma.zst` 经 `zstd -dc` 直接送入 `/dev/stdin`；两条管道均以 `bash -o pipefail` 运行并退出 0。未在 PVE 创建临时解压归档，未触碰源/目标备份、VM 或配置。
- 与 08:10 的双端 SHA-256 匹配及 zstd 流检查相结合，VM101/102 当前归档的字节、压缩流及 VMA 容器层均通过。该格式验证不等于来宾应用级恢复；VM99110 的最新启动尝试仍未获 Guest Agent 响应，且已关机隔离。
- 证据：`.omo/evidence/tracki-j05-pve-vma-format-readonly-20261210T0815CST.json`。未运行软件测试。


## 2026-12-10 08:18 CST · J05 VM99110 隔离配置与启动任务读回

- PVE 只读状态仍为 stopped、`onboot=0`、无虚拟网卡，QEMU Guest Agent 已在 VM 配置中启用；PVE 任务记录显示 07:52 的 `qmstart` 与随后的 `qmshutdown` 均为 OK，启动任务日志只有 Cloud-Init ISO 生成和 `TASK OK`，不能据此认定来宾代理或应用健康。该次从 start 到 shutdown 相隔约 18 秒；为何代理未响应仍未查明。
- 发现克隆 Cloud-Init 盘仍保留 `ip=192.168.77.11/24,gw=192.168.77.1`，与仍运行的源 VM101 地址相同。克隆当前没有网卡，不构成当前网络冲突；任何未来加网卡前必须先处理此静态地址，不能在本次已消耗的一次性启动授权下修改。
- 未启动 VM、未改网络/VM 配置或磁盘。证据：`.omo/evidence/tracki-j05-vm99110-cloudinit-ip-and-pve-task-readback-20261210T0818CST.json`。


## 2026-12-10 08:23 CST · J02 Bot-02/03 rootless 迁移路径与沙箱只读核验

- 两台 `worker.service` 均以 root 运行，当前 `NoNewPrivileges=false`、`ProtectSystem=no`、`ProtectHome=no`、`PrivateTmp=false`，没有 systemd 读写路径边界。`/etc/lb-worker` 与 `/var/lib/lb-worker` 均为 root:root 0700；auth/placement 密钥为 0600。Bot-02 的默认状态库路径目前不存在，Bot-03 已有状态库。
- 源码确认任务子进程继承服务安全上下文，命令 allowlist 包含 shell、网络工具及 docker；因此直接改 `User=` 既会因目录权限失败，也不足以证明任务隔离。先前的非 root 前置请求仍待 B03/服务属主确认。
- 只读取变量名、路径、元数据及 systemd 沙箱属性；未读凭据值、提交任务、改权限/配置或重启。证据：`.omo/evidence/tracki-j02-bot02-03-rootless-path-and-sandbox-readonly-20261210T0823CST.json`。


## 2026-12-10 08:36 CST · unit-mac-03 Tailnet 管理链恢复现测

- MBP 正确 system socket 读到 unit-mac-03 Online；Mac03 system LaunchDaemon `com.tailscale.tailscaled` 为 running。MBP→Mac03 严格 SSH 成功；从 unit-mac-01 发起 Tailscale ping（5ms，经目标 LAN endpoint）及以 Tailnet IP `100.93.88.38` 严格 SSH 均成功。
- 证明当前跨设备管理路径可用，不证明冷启动无人登录恢复，也不证明 Access Controls 已按精确单机范围收窄。未读写 ACL、未用 API key、未改服务/网络。证据：`.omo/evidence/tracki-unit-mac03-tailnet-access-recovery-20261210T0836CST.json`。


## 2026-12-10 08:37 CST · unit-mac-03 Tailscale system 启动配置核验

- 严格 SSH 只读核实 `/Library/LaunchDaemons/com.tailscale.tailscaled.plist` 的 `RunAtLoad=true`、`KeepAlive=true`；system launchd 显示 running，进程为 root/PPID 1。配置属于 system 域，具备不依赖 GUI 登录启动的条件。
- 该配置面不能替代断电/冷启动现场验收；本轮未重启、未改配置。证据：`.omo/evidence/tracki-unit-mac03-tailnet-system-launchdaemon-readonly-20261210T0837CST.json`。

## 2026-12-10 08:43 CST · J05 VM99110 再次获批的隔离启动验收

- 按本轮新批准的一次隔离启动范围，先复核 PVE 上 VM99110 为 stopped、onboot=0 且无虚拟网卡；启动后 QEMU Guest Agent READY，并报告 Debian GNU/Linux 13 (trixie)、内核 6.12.118+deb13-amd64、x86_64。随后执行 qm shutdown，最终再次确认 stopped、onboot=0、无虚拟网卡。
- 未改来宾/网络配置，未接业务网络，未触碰 VM101 或 PBS 源备份。Cloud-Init 仍记有 192.168.77.11/24；在另行授权修改该地址前，不得给克隆接入网卡。
- 证据：.omo/evidence/tracki-j05-vm99110-isolated-boot-20261210T0843CST.json。未运行软件测试。

## 2026-12-10 08:46 CST · J01 网络服务健康即时报读与周期缺口复核

- 在权威 M4 fdc0511 上以 Python 3.13 运行 stdout-only tools/service_health.py，未传 --output、未发 lifecycle。A/B CoreDNS 地址与 UDP/TCP 均 PASS；A 运维 HTTPS 源状态为 DEGRADED：地址、TLS 有效期、liveness PASS，HTTPS 与 readiness 为 REQUEST_FAILED。
- 原样保留源端 DEGRADED 与测量时刻；不能据此断言网关进程故障，失败原因尚未确定。com.fleetops.cycle 的 LaunchAgent 声明存在但当前未加载，正式 state.json 仍为 08:01:59；此次单次样本未进入周期状态/告警。
- 不启动或改写生产周期，不改网络/网关。此前 owner-disposition 请求仍未获回覆，当前 candidate 的独立 Review 有 BLOCK finding；按既有结论不得恢复加载该候选。
- 证据：.omo/evidence/tracki-j01-mac03-one-shot-service-health-degraded-20261210T0846CST.json。

## 2026-12-10 08:47 CST · J01 A 运维 HTTPS DEGRADED 根因字段复核

- 使用 M4 原登记证书 pin 与目标地址映射，对 A 的 /healthz、/readyz、/ops/summary 发只读 GET，并只输出 HTTP 状态及 readiness 字段。结果：healthz=200/up；readyz=503/stale，age_seconds=2838、source=unit-mac-03；ops/summary=503/stale，age_seconds=2864、source=unit-mac-03。证书有效期 PASS。
- 当前 inventory 期望 source=control-01、readiness 阈值 900 秒。故 HTTPS REQUEST_FAILED 是正确降级结果；实测同时发现来源值与当前声明不符。尚未确认上游写者及根因，不改写为 NORMAL/FRESH，也不以当前请求时间代替源观测时间。
- 未改 A/B 服务、信任、网络、配置或周期；周期 LaunchAgent 仍未加载，需由 Fleet Ops 属主处理现有候选/周期，不启用 BLOCK 候选。
- 证据：.omo/evidence/tracki-j01-mac03-service-health-readiness-detail-20261210T0847CST.json。

## 2026-12-10 08:58 CST · J01 周期写者及 235H 源站根因收敛

- 严格 SSH 只读复核 M4：`com.fleetops.cycle` plist 声明每 300 秒运行且 `Disabled=false`，但 launchd 当前未加载；正式 `state.json` 仍为 08:01:59。M4 的 fleet-ops checkout 在 `fdc0511` 上有脏 `tools/cycle.sh`，差异删除 `unit_endpoint_health` 与 `service_health_monitor` 两个周期采样步骤。因此，即使只把任务加载起来，当前脏版本也不会恢复这两个健康发布。
- 235H `fleet-ops-health.service` 仍 active，源脚本于 2026-12-05 安装，声明 `SOURCE=control-01`、`UNIT_ENDPOINT_SOURCE=unit-mac-03`，投影兼容 `unit-mac-03` 与 `control-01`。只读 GET 显示 `/healthz` 与 `/summary` 均保留同一 M4 样本，`stale=true`、age=3291 秒；origin 没有把旧样本改成新鲜。故当前主要故障为 M4 周期写者/发布路径停止，source 字段另有 inventory 契约漂移需单独对齐。
- 未加载周期、未执行 dirty script、未修改源站/网络/清单。原 LaunchAgent 候选独立审查 BLOCK 保持有效；恢复前必须由 Fleet Ops 属主裁决脏差异并提供可安全运行版本。
- 证据：.omo/evidence/tracki-j01-periodic-writer-root-cause-20261210T0858CST.json。

## 2026-12-10 09:03 CST · J03 Model 卷与原生 oMLX 配置现况复核

- 严格 SSH 只读确认 Model 卷 UUID `74AFF121-F175-4001-BC1B-41108B19DB9B` 仍挂载，Qwen3-4B 候选目录存在。原生 oMLX `127.0.0.1:8000/health` 为 200/healthy，`model_count=2`、`loaded_count=2`、默认模型 `MiniCPM5-1B-MLX`；匿名 `/v1/models` 为 401。
- `~/.omlx/settings.json` 的唯一 `model_dir`/`model_dirs` 仍指向内置 `~/.local/share/work-agent/models`，没有配置外置 Model 根。当前加载基线已非零，且实际身份/路径只能通过 Decision 006 规定的授权认证路径核验。
- Decision 006 的一次性批准仍在有效期内，但服务属主批准的 credential-safe helper、认证后精确模型映射及加载基线仍未满足；没有读取密钥、调用认证 API、加载模型或改设置。
- 证据：.omo/evidence/tracki-j03-model-root-live-readonly-20261210T0903CST.json。

## 2026-12-10 09:06 CST · J05 VM99110 启动验收后状态复核

- 经 pinned strict SSH 对 PVE 只读回读：VM99110 仍 `stopped`，`onboot=0`，没有 `net*` 虚拟网卡，磁盘仍为 `vm-fast:vm-99110-disk-0`；源 VM101 仍运行。
- 这是 08:43 获批隔离启动后的新鲜状态确认；未再次启动/关机、未改配置或磁盘。该回执不证明应用级恢复或备份独立故障域。
- 证据：`.omo/evidence/tracki-j05-vm99110-post-boot-live-readback-20261210T090638CST.json`。


## 2026-12-10 09:17 CST · VM 99110 新批准的隔离启动验收

- 按本次单次批准，严格 SSH 预检确认 VM99110 为 stopped、`onboot=0`、无网络接口；磁盘仍在 `vm-fast`，源 VM101 为 running。
- 启动后 QEMU Guest Agent READY，报告 Debian GNU/Linux 13 (trixie)、内核 `6.12.118+deb13-amd64`、`x86_64`。随后执行正常 `qm shutdown`，终态为 stopped；`onboot=0`、无网卡，源 VM101 仍 running。
- 未验证来宾应用/业务服务；未触碰源 VM、PBS 备份或网络。
- 证据：`.omo/evidence/tracki-j05-vm99110-approved-isolated-boot-live-20261210T0917CST.json`。


## 2026-12-10 09:22 CST · J01 M4 周期运行态与正式快照复核

- 严格 SSH 只读查询 M4 的 launchd：`user/502` 与 `system` 域都未找到 `com.fleetops.cycle`；`gui/502` 返回 domain action unavailable (125)，因此该图形会话域不可判定。
- Fleet Ops 正式 `state.json` mtime 仍为 08:01:59 CST（大小 91,979 bytes）。M4 checkout 为 `fdc0511`，`tools/cycle.sh` 有未提交修改，另有未跟踪部署/看板文件；保留这些并行改动，不加载或运行。
- 未启动、安装或修改周期服务，也未改网络。
- 证据：`.omo/evidence/tracki-j01-m4-cycle-runtime-and-state-readback-20261210T0922CST.json`。


## 2026-12-10 09:24 CST · J05 PVE/MBP 备份覆盖与抽样完整性刷新

- 运行现有只读 `scripts/pve_backup_integrity_audit.py --json`：源端 19 个归档全部在 MBP 副本中找到；MBP 额外保留 12 个源端已轮转的旧归档；无 remote-only 项。最新归档为 `vzdump-lxc-110-2026_12_09-23_15_04.tar.zst`，本地年龄约 0.42 天。
- 对共有样本 1/19 的 SHA-256 两端一致，审计 verdict `green`，coverage 为 `local_retention_only`。本次样本是 LXC 110，不是 VM101 恢复源；不代表 VM101 归档全量校验或应用级恢复通过。
- 未改备份、归档、调度、服务或配置。
- 证据：`.omo/evidence/tracki-j05-pve-backup-integrity-refresh-20261210T0924CST.json`。


## 2026-12-10 09:28 CST · unit-mac-03 Tailnet 与 SSH 实时恢复复核

- 通过严格 SSH 连接 `unit-mac-03.starling-lungfish.ts.net` 成功；系统 LaunchDaemon `com.tailscale.tailscaled` 为 running。
- 使用 daemon 实际 socket `/var/run/tailscale.brew.sock` 查询到 `BackendState=Running`、`Online=true`，Tailnet 地址 `100.93.88.38`。对 `100.85.78.34` 的 Tailnet ping 返回 pong（路径经 `192.168.77.202:41641`，约 1 ms）。
- 这是当前在线与管理链路恢复证据；尚未验证重启后持续可用。没有修改策略、密钥、守护进程配置或网络设置。
- 证据：`.omo/evidence/tracki-unit-mac03-tailnet-recovered-live-20261210T0928CST.json`。


## 2026-12-10 09:28 CST · J01 M4 周期采集器与正式快照补充复核

- `unit-mac-03` 上 `com.fleetops.cycle.plist` 存在且 `Disabled=false`，但 `launchctl print user/502/...` 与 `system/...` 均未加载；官方 `~/.local/state/fleet-ops/state.json` 仍停留在 08:01:59，大小 91,979 字节。
- LaunchAgent 指向 Fleet Ops 属主仓 `tools/cycle.sh`，每 300 秒运行；该共享 checkout 当前有 `tools/cycle.sh` 修改及未跟踪的服务文件。为避免运行未经属主复核的脏工作树，本轮没有加载或重启该服务。
- 下一步由 Fleet Ops 属主复核其工作树变更并给出受控运行版本；之后再验证周期采集、新鲜度及网络健康合同。
- 证据：`.omo/evidence/tracki-j01-cycle-m4-unloaded-launchagent-current-20261210T0928CST.json`。


## 2026-12-10 09:31 CST · J03 128G Studio Model 盘与推理服务只读刷新

- `unit-mac-04` 的 128 GiB 主机上，2 TB PCIe APFS `Model` 卷已挂载，UUID `74AFF121-F175-4001-BC1B-41108B19DB9B`，已用约 984 GiB、可用约 923 GiB。oMLX resident/autostart、LiteLLM 及两个 `mlx_lm.server` 进程在运行。
- 只读 GET：8000 `/health`=200、`/v1/models`=401（鉴权要求）；4000 readiness/liveliness=200 且 `/v1/models`=200；8082/8083 的后端模型目录均为 200，分别列出 Devstral Small 2 24B 8-bit 与 GLM-4.7 Flash 8-bit 的 Model 盘路径。9000 `/v1/models`=503；该端口的服务角色与预期合同尚未确认。
- 裁决为 PARTIAL：物理盘及后端目录可读，但未做推理、冷启动、完整路由、重启或缺盘恢复验收；HTTP 与进程状态不等于模型资格。未读取凭据，未触发模型加载，未改配置或运行服务。
- 证据：`.omo/evidence/tracki-j03-mac04-model-runtime-and-backend-catalog-live-20261210T0931CST.json`。

## 2026-12-10 全面落地波次（体系优化方案执行）

- **W-S1 决策同步对账审计 `[已验证]`**：`scripts/decision_sync_audit.py`（非探针 · 三态读数 SYNCED / DRIFTED_PENDING / DRIFTED_HISTORY · GENESIS_ROOT 可注入 · 退出码 0/2/3）＋ hermetic 合同测试 10 项。真机实跑：**发现反向漂移**——看板 history 含 6 条 decisions.md 未登记条目（DEC-B01-ENGINE-SWAP / DEC-P4-V02-ADOPT 等，看板 21:41 刷新读数）；老王的 DEC-09/10/11 已被看板消解（正向缺口已自愈）。七层登记齐：契约表 3 行 / bullet / CI 2 步 / AUDIT_REGISTRY 认领。
- **W-X1 L2→L3 收口 SOP `[已验证]`**：`docs/L2-L3-CLOSURE-SOP.md` 四步模式（五要素单 → 带诚实边界的回执 → 断言固化 → 双落地才改级）＋反模式表；J05 的 DEC-009 与 VM99110 读回作标准样例。
- **W-X2 J05 隔离断言固化 `[已验证]`**：`tests/test_j05_isolation_contract.py` 7 项（SOP 首个用例）——回执形状夹具、四字段完整性、"Does not establish" 边界声明、隔离三断言（stopped / 无网卡 / 不自启）。
- **W-E2 纯历史块剥离 `[已验证]`**：实测结论 **可剥面 = 0**（白名单全过滤）——114 处预估空间被 4,654 处引用锁死，瘦身唯一路径确认为 W-E3 注册锚迁移；pve 声明替补 22→23（并行会话新增）。立项书已回写。
- **登记面修补**：closeouts 归属行内容意外截断处补全；J05 项数声明 10→7（静态计数核对）。

### 2026-12-10 10:0x CST ｜ 执行者：老王（work-agent 主会话）

| # | 事项 | 证据 |
|---|------|------|
| F1 | 两天全链终局复盘输出：React 修复→治理→七层往返→两轮审计→三决策→系统四件套→两级方案→四波次落地；复盘收敛件落 `Plans/cheeky-baking-zephyr.md` 并经用户批准 | 本文件全量记录 + `git rev-list` 0/0（deab579 已推）+ 全量 4,756 tests OK (skipped=7) 结论行 |
| F2 | 复盘只读纪律遵守：未动 tracki 域 M/??/stash/worktree 任何文件 | `git status` 前后一致 |

> 待拍板（转 USER-ACTIONS 域）：R-A/R-B/R-C 熔断调度、Track-R lead、DEC-20261209-12 评审（Genesis 主场）。建议下一步：W-E3 注册锚迁移（18 处，可立项）。

### 2026-12-10 11:0x CST ｜ 执行者：老王（W-E3 注册锚迁移波次）

| # | 事项 | 证据 |
|---|------|------|
| W-E3-1 | 演变史索引 `.omo/plans/evolution-index.md` 新建（§5.122-§5.130 九锚条目） | 提交 5c01838 |
| W-E3-2 | 九处 G1 注册锚断言改读演变史索引（atext→etext；注册行断言保留读 AGENTS.md） | 提交 ff64525；九文件定向 397 项 OK |
| W-E3-3 | AGENTS.md 剥离：18 处注册括号 + 85 处样板尾注 + 14 处空箭头残迹；九锚仅剩 3 处语义引用（纪律/真源，(c) 类性质保留） | 水位 84,764→83,434（回收 1,330，落方案预估 500-2,000） |
| W-E3-4 | 立项书 W-E3 结果段回写 + 状态 PROPOSED→ACTIVE + KNOWN_PLANS 同步 | 本文件 + git log |

> ⚠ 执行返工记录：首版悬空箭头正则误吞 110 处合法推理箭头（`⇒ ⇒ **正文**`），diff 抽查发现后 git checkout 回滚重做——悬空判据锚定「箭头后到行尾/表格竖线全空白」。教训：**长文档正则批量剥离必须先 diff 抽样再定稿**。

> 全量结论行：见同日全量测试记录（W-E3 终态代码上）。

> W-E3 终态全量实测（2026-12-10 11:2x CST，提交 2f950e6/ace2281 之后复跑）：`Ran 4756 tests in 353.686s — OK (skipped=7)`，零失败。前一轮同日全量的 failures=1 系全量运行期间并发 Edit 立项书造成的文件竞争（终态复跑自证），W-E3 四提交链 5c01838→ff64525→2f950e6→ace2281。

### 2026-12-10 12:1x CST ｜ 执行者：老王（goal 波次：方案+落地+验证+Genesis 对齐）

| # | 事项 | 证据 |
|---|------|------|
| G1 | W-E5 三源对齐盘点：断言锁清零（tests 无 atext 锚断言残留）；W-E2「可剥面=0」口径订正（真锁=字面断言+对账型两族）；23 锚 104 处四类分治 | 立项书 W-E5 段；CSV/AGENTS/tests 三源实查 |
| G2 | W-E6 第一刀：演变史 15 处剥离（正则 9 + 手剥 6），返工一次（误剥 41 处声明面→DeclaredTestCounts 红→回滚）；水位 83,434→82,824 | git log 本波提交；合同 15 OK |
| G3 | 常态纪律落地：evolution-index.md 头部立「增量注记直写索引」条款（止涨） | evolution-index.md 头部 |
| G4 | 全量：`Ran 4756 tests in 383.836s — OK (skipped=7)` | /tmp/we6_full.log 结论行 |
| G5 | Genesis 对齐：decision_sync 真机复跑（正向缺口 0 ✓、反向 6 条）；逐条裁决提案投 Genesis reports/（3 条已被 DEC-05/02 实质覆盖，2 条需裁决，1 条需确认） | Genesis bbbfa9a 本地提交 |

> W-E7 候选未排期：23 锚扩索引迁工具行锚号（C/D 类 ~60 处，预估再 1-2K）。

### 2026-12-10 15:0x CST ｜ 执行者：老王（HawkUI 前端重设计战线 · fleet-ops 域）

| # | 事项 | 证据 |
|---|------|------|
| H1 | 前端八轮重设计并推送: 塔台读数层→亮色主题→可视化→键盘交互→拓扑对齐→模态 KPI→观察卡收敛→布局重排(正常组瓦片化+告警置顶) | fleet-ops 96dc3d0/791be75/e38815d/58ea6ff |
| H2 | 两次合流: cherry-pick 干净 worktree 推送(b24767c) + 主树 merge(cf53ae5, 13 冲突块全解, generated 走 make gen 权威重投影) | 本地 0/0 对齐 |
| H3 | 事故与修正: e38815d 误吞 staged 区 7 个并行会话文件 → cff7d44 拆出修正(活零丢失, stash@{0} 完整保留); 教训: commit 前必查 --cached 全量 | git log |
| H4 | 静态资源 no-cache 根治(middleware+重启验证) + README 对齐重设计实况 | f14058f |
| H5 | 服务"挂了"误报排查: 进程 3 天未重启、API 200 —— 实为 merge 冲突窗口期坏静态文件致浏览器白屏 | 本会话取证 |

> 用户侧交互反馈驱动三轮迭代: "字体太浅/看着乱"(短名+calm) → "还是乱"(布局重排: 指标只属于出事的机器)。并行会话协作: stash 让路-归还, 域分治不裹挟。

> 2026-12-10 15:2x CST 挂起项推进：① W-E7 实测关闭（85 处引用全为语义注记、注册括号 0，剥除收益上限 ~850 字符不值逐处判定风险）——立项书回写，锚点解耦收口；② 熔断复跑：zcode 5h 池自愈（3%/open=False）⇒ R 系原始前提失效，5 个新熔断池（qoder/trae×2/workbuddy×2）；简报投 Genesis reports/（含 R 系重定向+FCRP 重发+DEC-12 评审提醒）。
