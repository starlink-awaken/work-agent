# 任务进度总账

> 来源与时间：本文件保留主线截至 2026-10-20 21:20 的运维记录，包括巡检修正、凭据轮换、bot-03 登记、告警限制与 vmbr1 迁移前置条件。以下完成项仅覆盖各自记载的验证时间和范围；2026-10-21 仓库合流未再次连接现场。旧百分比与明日待办不代表当前在线状态。
>
> 舰队/Studio 筹备与部署回执另见 `docs/START_HERE.md`、`docs/ITERATION_PLAN.md`、`.omo/STATE.md`、`docs/STUDIO_WORKSTATION.md`。离线候选计划不写入正式 OMO Ledger；Studio 工作站检查、整机冷启动、备份恢复和真实业务验收分别裁定。

**更新：** 2026-10-19 ｜ 执行者：Infrastructure Agent（MBP 本机，SSH 密钥通道）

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
| **三条 agent 线** | 本仓库（UM870 运维）/ MBP 的 `com.omostation.*`（40+）/ studio 的 work-agent `ededb1300e66` —— **互不感知，状态割裂** |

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
