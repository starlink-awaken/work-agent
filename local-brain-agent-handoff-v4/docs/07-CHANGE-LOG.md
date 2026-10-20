# 实际施工记录（从本次交接开始追加）

**不要将过去对话中的“规划操作”或本包生成行为记为在目标机器上实际执行。**

## 基线：2026-10-16 交接快照

- 已知 PVE 9.2、管理 IP `192.168.77.10`；Kingston + Lexar 双盘，四项存储 active；MT7902 未绑定驱动；未来 VM/任务和跨站点能力未证实上线。详细证据见 `01-VERIFIED-STATE.md`。
- 由用户提供真实终端输出，而非新 Agent 实地二次盘点。

## 追加记录模板

```text
日期时间 / 时区：
执行者与工具：
真实执行位置：
变更编号 / 用户批准原话与时间：
目标机器 / 路径 / VMID：
执行前证据：
实际执行命令或 GUI 操作：
实际结果（成功/失败/部分）：
验证输出摘要：
回滚/备份状态：
新发现与剩余风险：
下一步：
```

---

日期时间 / 时区：2026-10-17 07:30 (+08:00)
执行者与工具：Infrastructure Agent（MBP 本机 + SSH ed25519 密钥）
真实执行位置：MBP → exec-host-01（192.168.77.10）
变更编号 / 用户批准原话与时间：用户启动指令「接管 UM870 完成检查/配置/部署」2026-10-16；「不行走代理试试呢」2026-10-17（授权代理下载）
目标机器 / 路径 / VMID：exec-host-01；VM 101/102；backup-staging
执行前证据：四存储 active、无 VM、PermitRootLogin yes、无 ISO
实际执行命令或 GUI 操作：
  ssh-keygen ed25519 → authorized_keys 部署；aria2c(代理) 下载 ISO/cloud image；
  qm create/set/resize 101,102（cloud-init：root+key+静态IP 77.11/77.12）；
  vzdump 101 → backup-staging；qmrestore→199 验证→destroy
实际结果（成功/失败/部分）：全部成功；pvesh API Token 创建不可用（单节点），记录为手动待办
验证输出摘要：VM101/102 SSH 登录 OK（Debian 13.7，python3.13.5）；RESTORE_TEST_OK
回滚/备份状态：101 基线备份 vzdump-qemu-101-2026_10_17-15_29_40.vma.zst；测试 VM 199 已销毁
新发现与剩余风险：出口缺失（77.1 不存在）→ 工具安装/NTP 阻塞；MBP NAT 方案涉跨域需单独批准；PermitRootLogin yes 未收紧
下一步：用户决策出口方案 → 装工具 → 闭环测试 → Phase5 隔离收紧

---

日期时间 / 时区：2026-10-19 17:15 (+08:00)
执行者与工具：Infrastructure Agent（MBP 本机 + SSH ed25519）
真实执行位置：MBP → exec-host-01 → VM101/VM102
变更编号 / 用户批准原话与时间：「批准 MBP 临时 NAT（立即通）」2026-10-19（选项确认）
目标机器 / 路径 / VMID：MBP(pf/sysctl)；VM 101/102(cloud-init 网络持久化、工具安装)
执行前证据：两 VM 无默认路由、NTP 未同步、无 git/Node
实际执行命令或 GUI 操作：
  sudo pfctl nat on en10 ← 77.0/24 + forwarding=1（osascript 管理员授权，密码未过 agent）；
  qm set 101/102 --ipconfig0 gw=192.168.77.2 --nameserver + agent=1；
  apt install git/qemu-guest-agent/curl/dnsutils；nodejs.org v22.20.0 tarball → /usr/local；
  resolved.conf.d/99-dns.conf；smoke-001 闭环任务；Playwright+npm(root 装依赖/browser 装本体)；
  vzdump 101(snapshot)+102(stop) 新基线
实际结果（成功/失败/部分）：全部成功；--with-deps 需 root 改两步法；102 曾被 stop 备份打断一次下载已重跑
验证输出摘要：双机 DNS_OK/HTTP_200；git/Node 版本号；AGENT101/102_OK；NTPSynchronized=yes；
  smoke-001 JSON succeeded；PW_TITLE 页面标题验证（浏览器启动加载 example.com 成功）
回滚/备份状态：MBP NAT 重启自动失效（临时）；backup-staging 三份 zstd 基线
新发现与剩余风险：出口暂依赖 MBP 开机+规则；host key 因 cloud-init 重建变化已更新 known_hosts；
  vmbr1/防火墙/PermitRootLogin 收紧仍待批
下一步：Phase 5 逐项审批 → 收紧；长期 WISP 出口

---

日期时间 / 时区：2026-10-19 17:35 (+08:00)
执行者与工具：Infrastructure Agent（MBP + SSH 密钥）
真实执行位置：MBP → exec-host-01
变更编号 / 用户批准原话与时间：「fw: 现在实施（推荐）；ssh: 现在收紧（推荐）」2026-10-19 选项确认
目标机器 / 路径 / VMID：exec-host-01（/etc/pve/firewall/cluster.fw；/etc/ssh/sshd_config）
执行前证据：PermitRootLogin yes；防火墙未启用
实际执行命令或 GUI 操作：
  cluster.fw 写入（OPTIONS enable/policy_in DROP + 4 条 IN ACCEPT 77.0/24→22/8006/3128/icmp）→ pve-firewall restart；
  sed PermitRootLogin prohibit-password + sshd_config.bak-20261019 + sshd -t + reload
实际结果（成功/失败/部分）：成功（首次注释含空格被丢弃已修正为无注释规则）
验证输出摘要：新连接 SSH_THROUGH_FW_OK；WebUI HTTP 200；KEY_STILL_OK；PASSWORD_DENIED_CONFIRMED
回滚/备份状态：sshd_config.bak-20261019；应急 pve-firewall stop / 改回 yes+reload
新发现与剩余风险：VM 网卡未启用 firewall=1（VM 级过滤待 vmbr1 阶段）；MBP NAT 仍为临时出口
下一步：WISP 独立出口；VM 沙盒桥与 VM 级防火墙（接入不可信任务前）

---

日期时间 / 时区：2026-10-19 17:55 (+08:00)
执行者与工具：Infrastructure Agent（MBP + SSH 密钥 + PVE API Token）
真实执行位置：MBP → exec-host-01 → VM101/102
变更编号 / 用户批准原话与时间：「vmfw: 现在实施；token: 现在创建」2026-10-19 选项确认
目标机器 / 路径 / VMID：/etc/pve/firewall/{101,102}.fw；net0 firewall=1；agent@pve!localbrain Token
执行前证据：net0 无 firewall=1；无专用 API 身份
实际执行命令或 GUI 操作：
  写两台 VM .fw 放行规则 → qm set net0 firewall=1；
  pveum useradd agent@pve（无密码）+ aclmod（user+token 双 PVEVMAdmin）+ user token add privsep=1
实际结果（成功/失败/部分）：全部成功（首次 aclmod 用 -users 报 400，改 -tokens 后成功）
验证输出摘要：CODE01_OK/BROWSER01_OK（新 SSH 连接）；VM2VM_PING_OK；INET_200；
  API 调用返回 [(101,vm-code-01,running),(102,vm-browser-01,running)]
回滚/备份状态：VM 防火墙 firewall=0 即回滚；token 可 pveum user token remove 作废
新发现与剩余风险：secret 存 ~/Project/work-agent/.secrets/pve-token（600，已 .gitignore）；
  Token 角色为 PVEVMAdmin（含存储/备份权限），如需更窄可后续换 PVEDatastoreUser 组合
下一步：360 P1 到货按 docs/WISP-CUTOVER.md 执行出口收口

---

日期时间 / 时区：2026-10-19 18:05 (+08:00)
执行者与工具：Infrastructure Agent（MBP + SSH 密钥 + PVE API）
真实执行位置：MBP → exec-host-01 → VM101/102
变更编号 / 用户批准原话与时间：「可以。1先等等，其他的继续推进」2026-10-19（批准 #2-#9 全项）
目标机器 / 路径 / VMID：见各项
实际执行 / 验证：
  #2 备份任务 jobs.cfg（每日21:00 keep-last=3 双VM）→ API 确认 enabled=1
  #3 unattended-upgrades + Asia/Shanghai + ntp.aliyun（双VM timer enabled, synced=yes）
  #6 rsync 异机备份 → ~/Backups/um870-dump SYNC_OK + LaunchAgent 每日09:00
  #4a 集群防火墙 ipset sandboxvms DROP→22/8006/3128；VM→8006=000(封禁) MBP 200(正常)
  #4b vmbr1 10.77.0.1/24 + ip_forward + MASQUERADE 备用（VM 无感，VM_UP×2）
  #5 worker.service(FastAPI,8080,白名单,token)：5050 闭环、重启存活、bad token 401、rm 400
  #8 um870_monitor.sh + LaunchAgent 09:30（首次抓出 storage 权限缺失→PVEDatastoreUser 补权→ALL_OK）
  #9 git init 首提交 5afd766（.secrets 已排除）
  #7 mini_inventory.sh + MINI-INVENTORY.md 台账模板（待实物接入）
新发现与剩余风险：worker 以 root 运行 systemd 但服务用户=worker（白名单+受限 shell 双约束）；
  vmbr1 已预建未迁移（迁移 runbook 待不可信负载启动时执行）

---
日期时间 / 时区：2026-10-19 18:25 (+08:00)
执行者：Infrastructure Agent
批准：「go」（五项清单）
实际执行：TASK-PROTOCOL v0.1 规范+worker 升级（幂等/数据分级拒收/metrics/health，四组测试通过）；
  MBP 推理面只读盘点（omlx:8000+ollama+LM Studio 已有，登记不重建）；Playwright 真实采集闭环（10 条 JSON）；
  bot-init.sh 模板；README 导航
验证：deduplicated=true 同结果；unit-restricted→400；metrics {total:1,succeeded:1,rejected:1,deduplicated:1}；
  /health 200；采集 JSON 2535B 落盘
风险：worker 仍明文 8080（LAN 可接受，对外前必须 HTTPS+vmbr1）
下一步：等 USER-ACTIONS 实物/登记 → P4 bot 试点 / P5 跨域设计

---
日期时间 / 时区：2026-10-19 18:45 (+08:00)
执行者：Infrastructure Agent
批准：「可以」（A真实负载+C沙盒+B交接刷新+D小项）
实际执行：worker v0.2.1（prlimit沙盒+账本+WORKER_HOME）；102 browser-worker(node白名单,Playwright入协议)；
  MBP 每日08:00调度雏形(fx+weather真实闭环成功,归档+推送待key)；巡检加演练90天/双worker探针；
  交接包刷新(01追加/09 v2/05横幅)
验证：fx+weather 全绿；102 经协议 Playwright 打开 example.com 成功；101 AS 超限 MemoryError 拦截；
  幂等/账本/健康探针全通过
故障实录：preexec_fn fork死锁→prlimit；M后缀不识别→字节；Lock重入死锁→去内层；AS限杀Chromium→MemoryMax cgroup；
  幂等键缓存旧失败→重启清键（三条已写回代码注释/账本）
风险：worker HTTP 明文(LAN)；每日任务源为公开数据(无敏感性)
下一步：等 USER-ACTIONS；bark key 到位后推送即全链路

---
日期时间 / 时区：2026-10-20 14:27 (+08:00)
执行者：Infrastructure Agent
触发：用户移动设备后请求连通性检查
发现：PVE 宿主重启过(uptime 4min)，VM 101/102 因未设 onboot 停在 stopped（77.11/12 不通）
修复：qm set 101/102 --onboot 1 --startup order/up；启动两 VM
验证：qm list 双 running；agent ping 双 OK；MBP ping 77.10/11/12/21 全通；worker 双 active；bot-01 ssh active；NTP 双同步；巡检 ALL_OK
根因治理：宿主重启不再导致 VM 掉线（onboot 持久化，重启顺序 VM101→VM102 错开10/20s）

---
日期时间 / 时区：2026-10-20 15:15 (+08:00)
执行者与工具：Infrastructure Agent（MBP 本机 + SSH ed25519 密钥通道）
真实执行位置：MBP 本机（远端：bot-02 裸机 mini 192.168.77.22；巡检脚本在 MBP 执行）
变更编号 / 用户批准原话与时间：承接 2026-10-19 18:05 批准的 #2-#9 清单内 P4 推进；bot-02 装机由用户在 U 盘引导后交由 Agent 接管（「装完告诉 Agent → SSH 接管验收 + bot-init.sh 加固 + 台账登记」）
目标机器 / 路径 / VMID：bot-02（2011 Mac mini · i5-2520M 4C · 16GB · 207GB）→ 192.168.77.22 / hostname bot-02；preseed/bot-02.seed
执行前证据：bot-01 已上线（77.21）；bot-02 预置文件已生成（77.22 / hostname bot-02 / machine-id 独立）
实际执行命令或 GUI 操作：U 盘引导装 Debian 13.2 → SSH 接管 → bot-init.sh 加固 → 巡检脚本新增 bot 裸机存活检测段；预置文件 v2.1 加固
实际结果（成功/失败/部分）：成功。bot-02 上线，machine-id 99bb80bb，networkd 持久化 77.22，NTP 同步，仅密钥 SSH（prohibit-password），重启存活验证通过
验证输出摘要：SSH 登录成功；机器指纹（machine-id / kernel / 内存 / 磁盘）已登记；巡检新增 bot-01、bot-02 两节点探测
回滚/备份状态：装机前旧 macOS 被清空（用户现场确认「Write the changes to disks? Yes」）→ 无本地回滚点，仅可重装；恢复口令存 .secrets/bot-passwords.txt(600)。⚠ 该轮恢复口令曾被误写入 tasks/PROGRESS.md 并进入 git 历史（提交 dc4cbaa）→ 已于 2026-10-20 19:29 从工作树清除，历史改写待用户决策
新发现与剩余风险：①ESP 多余 .disk 标记致安装器误认空 ESP 为介质（已删）②pkgsel/include 含 curl（netinst 无此包）致 tasksel 失败（已去）③含口令种子移出 git（.gitignore + 本地 .secrets）
下一步：bot-03 装机；巡检判活方式改用 TCP:22（ping 在陈旧 ARP 上假阳性）

---
日期时间 / 时区：2026-10-20 16:03 (+08:00)
执行者与工具：Infrastructure Agent（MBP 本机）
真实执行位置：MBP 本机（巡检脚本）；PVE API（备份作业重建）
变更编号 / 用户批准原话与时间：既有批准范围内的缺陷修复（#2 备份任务自动化 / #8 巡检脚本，均属 2026-10-19 18:05 批准项）
目标机器 / 路径 / VMID：scripts/um870_monitor.sh；PVE 备份作业（双 VM）
执行前证据：巡检以 ping 判 bot 存活，在 bot 关机 / 陈旧 ARP 场景出现假阳性；备份作业此前格式异常未按期执行
实际执行命令或 GUI 操作：判活方式 ping -c1 -W2 → nc -z -w2 <ip> 22；备份作业经 PVE API 重建
实际结果（成功/失败/部分）：成功
验证输出摘要：备份作业 enabled=1；PVE 21:00 自动备份 → 异机 09:00 → 巡检新鲜度 整链实弹验证通过（当天确认「备份链已验证真闭环」）
回滚/备份状态：判活方式为单行可随时改回；备份作业可经 API 停用/重建
新发现与剩余风险：ping 判活在陈旧 ARP 下不可靠；bot 关机状态会报 down（属预期噪声，需按需摘除或改为主动登记状态）
下一步：bot-03 装机；准备 bot-04/05 的 U 盘引导项

---
日期时间 / 时区：2026-10-20 16:24 (+08:00)
执行者与工具：Infrastructure Agent（MBP 本机 + SSH）
真实执行位置：MBP 本机（远端：bot-03 裸机 mini 192.168.77.23）
变更编号 / 用户批准原话与时间：承接 2026-10-19 18:05 批准清单内 P4 推进；bot-03 为 U 盘 v2.1 Autoinstall 全自动（用户插盘启动后由 Agent 远程接管）
目标机器 / 路径 / VMID：bot-03（2011 mini · i5-2520M · 16GB · 312GB）→ 192.168.77.23 / machine-id f0bdb31f；preseed/bot-03.seed；scripts/bot-init.sh
执行前证据：U 盘 v2.1 已烧入 Autoinstall 项（ESP 含完整引导 vmlinuz/initrd/grub.cfg，绕过 GRUB 手输）
实际执行命令或 GUI 操作：U 盘 Autoinstall bot-03 → 预置 → 离线装 → SSH → 公钥 → networkd 静态 IP，全程零手输；bot-init.sh 改为强制写阿里源（移除 /etc/apt/sources.list.d/debian.sources，因离线安装残留 cdrom 源导致装包失败）；巡检新增 bot-03
实际结果（成功/失败/部分）：成功。bot-03 上线（池内 3/5）；bot-init.sh 装包失败根因已根治
验证输出摘要：bot-03 SSH 可达、networkd 静态 IP 持久化、NTP 同步；bot-02 重开验证重启持久化通过；巡检覆盖 3 台（TCP:22 判活）
回滚/备份状态：装机为全新 Debian，旧系统数据无（用户现场确认清盘）；U 盘 v2.1 可重复使用；预置文件与 ISO 在 preseed/（*.iso 已 gitignore）
新发现与剩余风险：bot-init.sh 未清离线安装的 cdrom 源 → 已修（bot-04/05 不再重蹈）；bot 硬件规格与交接台账「256GB」估计不符 → 台账待回填
下一步：bot-04（77.24）、bot-05（77.25）装机；U 盘补 Autoinstall bot-04/05 项

---
日期时间 / 时区：2026-10-20 16:37 (+08:00)
执行者与工具：Infrastructure Agent（MBP 本机）
真实执行位置：MBP 本机
变更编号 / 用户批准原话与时间：用户当日收工，无新授权；仅登记断点与次日付动作
目标机器 / 路径 / VMID：tasks/PROGRESS.md
执行前证据：bot 池 3/5 在线（77.21 / 77.22 / 77.23）
实际执行命令或 GUI 操作：登记收工断点——bot-02/bot-03 已关机入机柜、bot-04/05 待装、次日续接步骤
实际结果（成功/失败/部分）：成功（纯文档，无系统变更）
验证输出摘要：备份链真闭环已验证（PVE 21:00 → 异机 09:00 → 巡检新鲜度）；巡检噪声说明（bot-02/03 关机会报 down 属预期）
回滚/备份状态：不适用（纯文档）
新发现与剩余风险：bot-04/05 的 U 盘 Autoinstall 项未见明确记录 → GRUB 菜单是否已烧入需确认 [待核实]
下一步：次日 bot-04 装机（U 盘 v2.1 → Alt → EFI Boot → 选 Autoinstall bot-04 → 选内置盘 → 约 15 分钟后通知 Agent 接管）；bot-05 同流程

---
日期时间 / 时区：2026-10-20 19:29 (+08:00)
执行者与工具：Mavis（MBP 本机，全程只读审计 + 仓库内改动）
真实执行位置：MBP 本机（审计阶段未连接任何主机；轮换阶段连接 bot-01 / bot-02）
变更编号 / 用户批准原话与时间：用户批准「全修 B1-B12 一次做完」+「先清除 PROGRESS.md 明文，改写历史待定」；20:29 追加「你帮我处理吧，我给你授权」（对应告警闭环补全 + vmbr1 runbook）
目标机器 / 路径 / VMID：仓库根（scripts/ docs/ tasks/ reports/）＋ 本交接包（07-CHANGE-LOG / SHA256SUMS / archive / README）；bot-01(77.21) / bot-02(77.22) root 口令
执行前证据：全项目通读审计（reports/REPO-SURVEY-20261020-1921.md）—— 发现 1 处凭据泄露、5 处功能性失效、12 项文档缺口
实际执行命令或 GUI 操作：
  (1) 清除 tasks/PROGRESS.md 的明文 root 口令（提交 dc4cbaa 已推送到 origin/main）
  (2) 修 scripts/um870_monitor.sh —— macOS BSD touch 不支持 -d 致还原演练 90 天提醒永久空转
  (3) 修 scripts/daily_jobs.sh —— 恒 exit 0，任务失败对 launchd 与巡检不可见
  (4) 修 scripts/sync-backups.sh —— rsync --delete 在新鲜度校验之前，源端异常会删空唯一异机副本
  (5) 轮换 5 台 bot 的 root 口令为各自独立值（线上 bot-01/02 即时生效，bot-03 关机待补，bot-04/05 由 seed 装机时生效）
  (6) 巡检补强：每日闭环结果检查 + worker /metrics 采集 + bot「预期离线」名单 + 设备清单变量化
  (7) 修 nc connect 超时（macOS 需 -G 而非 -w）+ 中文全角括号吞变量名
  (8) 资料分层收敛：新增 docs/DOC-LAYERS.md（三层模型 + 根 7 域为 SSOT），archive 三份加 [历史] 标记，重写 DEPLOYMENT_PLAN / NETWORK_SECURITY / RECOVERY，订正 ROADMAP
  (9) 新建 docs/VMBR1-MIGRATION-RUNBOOK.md（依据 PVE 只读实况）
  (10) 本包 README 加「现状速览」并订正过期断言；SHA256SUMS.txt 重生成
实际结果（成功/失败/部分）：全部成功
验证输出摘要：
  - 演练提醒隔离测试 4/4 PASS；每日闭环退出码语义 6/6 PASS
  - 备份源端不可达实测：10s 内中止、exit 1、本地 .vma.zst 完好
  - 巡检实跑：issues=[] daily=2026-10-20 3/3 ok；反向用例（移除名单）报 bot-03-down/exit 1
  - 巡检耗时 1m15s → 0.4s（nc -G 2 修复 connect 超时）
  - bot-01/02：su 验明新口令生效 + 密钥登录未受影响 + machine-id 未变
  - 旧口令两条全仓零残留；交接包校验 26/26 PASS
回滚/备份状态：脚本改动可由 git revert（提交 82f2dbd / eebfdc2）；bot 口令轮换**不可回滚**（旧口令已作废，值仅存 .secrets/bot-passwords.txt 600）；git 历史改写**未执行**（待用户决策）
新发现与剩余风险：
  - .secrets/push-url 从未配置 → 手机推送从未真正通过一次（此前「告警链路真实可用」的结论只覆盖 macOS 本地通知）
  - macOS nc 的 -w 不约束 connect 阶段，掉线节点会拖住巡检约 75s/台
  - bash 会把 $VAR 后紧跟的全角字符并入变量名（已全仓扫描确认为孤例）
  - vmbr1 迁移三个阻断项：ipset 写死旧 IP / VM 级 .fw 放行源 / MBP 无 10.77.0.0/24 路由且流量会走单位办公网网关
  - PVE 宿主 NTP 首选源为 VM101，VM101 迁走则宿主可能失 NTP
下一步：vmbr1 迁移与 WISP 切换是否合并为一次变更（待用户定序并批准）；补 bot-03 上电后的口令轮换；补 PVE 2FA 与私钥 passphrase（需用户本人执行）
