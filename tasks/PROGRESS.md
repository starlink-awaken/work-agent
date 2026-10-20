# 任务进度总账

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
| 恢复密码 | `Bot02-recover-2026`（本地 .secrets/bot-passwords.txt） |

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
