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
