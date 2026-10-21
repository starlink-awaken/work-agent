# 人工输入、运维待办与筹备边界

**来源时间：** 主线运维与家庭盘点截至 2026-10-20；Studio/舰队筹备回执见下方原文档。2026-10-21 仅作仓库合流，未复测现场。完成勾选只覆盖对应证据，不等于后续网络、认证或部署变更授权。当前工程顺序见[持续计划](../docs/ITERATION_PLAN.md)。

## 🔴 高优先（解锁被阻塞的流程）

- [ ] **1. 确认带网口随身 WiFi 型号与 LAN 地址能力**（见 #9b）：2026-10-20 用户已改选「随身 WiFi + 交换机」，360 P1 降为备选。独立出口、撤 MBP 临时 NAT 与 WISP 切换按 `docs/WISP-CUTOVER.md` 核准窗口、影响和回退后执行。
- [ ] **2. bot-04/05 接线与装机窗口**：保留单位实验网的腾达交换机口 4–8 接线来源，先核实端口与目标设备，不把历史接线建议作为家庭接线指令；其余已登记节点不重复要求盘点。
  > **进度：** bot-01/02/03 已装上线（77.21/22/23）；**仅剩 bot-04(77.24) / bot-05(77.25) 待接**
  > ⚠️ **2026-10-21 变更（已执行，见 `tasks/PROGRESS.md` §C）：** preseed 预置文件 HTTP 服务已从 `--bind 0.0.0.0` 收紧到 **192.168.77.2**（单位实验网接口），tailnet / 家庭办公网 / loopback 均已断开（实测 000）。**装机必须从单位实验网内的机器下载预置文件**；若装机改在别处进行，需先 `bash scripts/preseed-http-bind.sh --rollback` 临时放开，装完再收紧。
- [ ] **3. 手机推送配置（Bark）**：2026-10-20 核实 `.secrets/push-url` 未配置；当时巡检告警、每日简报及备份告警只覆盖 macOS 本地通知，手机推送尚无成功回执。
  > `scripts/push_alert.sh` 当前采用 `URL/标题/内容` 的 Bark 格式；ServerChan 的 `?title=&desp=` 不能直接替换。先明确通知对象、目的、频率和发送授权，再由本人在本机安全录入 `.secrets/push-url`（权限 600）；不要求在聊天或报告中提供推送凭据。本次合流不发送测试消息。

## 🟡 一分钟操作（安全加固）

- [ ] **4. PVE Web UI 开 2FA**：右上角 root → **TFA → Add TOTP** → 手机验证器扫码 → 输一次动态码 → 完成（SSH 不受影响）
  > **不必人在单位。** 2026-10-20 查证：PVE 的 TOTP 只能走 Web UI（`pveum user tfa` 只有 list/unlock/delete，API 无写入路径），但 MBP 常年在单位且连着实验网 → **你可以在家通过 Tailscale 隧道打开它**：
  > ```bash
  > # 在家里的机器上执行，然后浏览器开 http://localhost:8006
  > ssh -L 8006:192.168.77.10:8006 xiamingxing@100.68.80.44
  > ```
  > （PVE 是自签证书，浏览器会告警，点继续即可）
  > ⚠️ 别再配 **ServerChan**：脚本只认 Bark 格式（见 #3）
- [ ] **4b. SSH 私钥设 passphrase** —— **⚠️ 2026-10-20 复核判定：不是必须的，优先级低**
  | 已有的防线 | 值 |
  |---|---|
  | MBP FileVault | **On** ✅（整机丢失时私钥是加密的） |
  | 私钥文件权限 | `-rw-------` (600) ✅ |
  | PVE SSH | `PermitRootLogin prohibit-password`（仅密钥） |
  | PVE 防火墙 | `policy_in: DROP` + 77.0/24 白名单 |
  | 私钥灾备 | PVE 上有 `recovery-key/id_ed25519_um870.bak` |
  | 依赖该私钥的作业 | **仅 `sync-backups.sh`（09:00）**；每日任务与巡检都是纯 curl，不受影响 |
  > passphrase 真正多挡的只有「以你身份运行的恶意进程」一种。**若仍要做，必须按下面顺序，缺一步就会打挂备份作业：**
  > 1. 先建**用户级 ssh-agent**（MBP 目前没有；`SSH_AUTH_SOCK` 未设置，`ssh-add -l` 连不上）—— 这个 plist 我可以直接写
  > 2. `ssh-add --apple-use-keychain ~/.ssh/id_ed25519_um870`（口令存进钥匙串）
  > 3. `~/.ssh/config` 加 `Host *` → `UseKeychain yes` / `AddKeysToAgent yes`（脚本用裸 IP 调，`Host um870` 段不生效）
  > 4. **最后**才 `ssh-keygen -p -f ~/.ssh/id_ed25519_um870`
  > 5. 验证 `~/Project/work-agent/scripts/sync-backups.sh` 仍跑通
  > （已用一次性测试密钥实测：密钥在 agent 内时 `BatchMode=yes` 下输出 `Offering public key: ... explicit agent`，agent 能供口令密钥、不会提示）

## 🟠 需要你批准的动作（Agent 已备好方案，等你点头）

- [ ] **14. VM101 出网被 PVE 防火墙全封 —— 修复方案二选一**（**P0，2026-10-21 新发现**，根因已定位，详见 `tasks/PROGRESS.md` 末节）
  > **现象：** 今日 08:00 每日任务 3/3 全失败，三个错误都是出网超时。根因是 PVE 的 `/etc/pve/firewall/101.fw` 里有 **`policy_out: DROP`** 而 `[RULES]` 中**一条 OUT 规则都没有** → VM101（77.11）出向流量被全封（ARP 正常、入向 SSH 正常、出向 ICMP/TCP 全断）。`102.fw` 未受影响。
  > **改动来源：** 该文件 mtime = **2026-10-21 00:20:17**；PVE 日志显示 **00:19:56 有一次从 MBP(192.168.77.2) 发起的公钥 SSH 登录**，用的正是本线密钥 `local-brain-um870`。MBP 上**没有** 00:19 的定时任务 → 是一次交互式会话。**是不是你或另一条线在那个时间点做的？请确认** —— 这直接决定选哪个方案。
  > **方案 A（若 `policy_out: DROP` 是误配）：** 去掉 `101.fw` `[OPTIONS]` 里的 `policy_out: DROP`，恢复 10-20 之前的行为。
  > **方案 B（若是有意加固）：** 保留 `policy_out: DROP`，在 `[RULES]` 显式补 `OUT ACCEPT`（到 MBP NAT 路径 + DNS 53）。
  > **两个方案的回滚与验证相同：** 先 `cp -a /etc/pve/firewall/101.fw /root/101.fw.bak-<stamp>` → 改 → `pve-firewall reload` → 验证 VM101 `ping 192.168.77.2` 通、`curl https://quotes.toscrape.com` 得 200、重跑 `scripts/daily_jobs.sh` 得 3/3 ok、巡检 exit 0 → 回滚则还原备份再 reload。
  > ⚠️ 改 PVE 防火墙是仓库明文红线，**未获你逐项批准前我不执行**。另外：本故障暴露了「巡检能发现但告警只到本机通知」的问题（`.secrets/push-url` 未配置，故障从 00:20 潜伏到 08:00），与 #3 的 Bark 配置是同一件事的两面。
- [ ] **11. vmbr1 沙盒网迁移**（把两台执行 VM 从管理网挪到隔离沙盒网）—— 步骤已写完：`docs/VMBR1-MIGRATION-RUNBOOK.md`
  > 动 `/etc/network/interfaces`、PVE 防火墙、VM 网卡与地址，属 **R3 高风险**，按 `docs/06-SECURITY-APPROVAL.md` 必须逐项批准。
  > 三个阻断项已查明（详见 runbook §2）：ipset 写死旧 IP / VM 级 .fw 放行源 / **MBP 缺静态路由导致流量走单位办公网网关**。
  > ⏸ 与出口切换的合并方案**待出口设备定下来再定**（见 #9b）—— 原计划的 360 P1 可能不用了
- [x] **12. git 历史改写** → **2026-10-20 决策：不做。** 理由：①仓库是私有的 ②泄露的那条口令**已轮换作废**（连同 5 台共用的那个），即便从历史里翻出来也无法认证任何机器 ③`origin/main` 当前版本已无明文 ④改写要 `git filter-repo` 动全部 SHA + force push，不可逆且可能影响你其他克隆
  > **2026-10-21 实测订正（结论不变，理由更准）：** ①历史提交 `561cac9` / `4d388a9` **确实含明文预置口令**（上一轮「零残留」只覆盖工作树，git 历史仍可检出）；②**删除远端分支不能消除暴露**——删分支后 `git fetch origin 64a913d` **仍然成功**（GitHub 允许按 SHA 拉取未引用对象，至 GC 前有效），本次已删除的 3 个分支即属此类；③安全前提因此是「**口令已作废**」而非「分支已删」或「历史干净」，该前提成立（5 台 bot 已各自 24 位独立随机口令，5 个 `.seed` 内的旧口令哈希与当前口令**逐条不匹配**）。
  > **残留风险：低但非零** —— 暴露的是已作废口令；唯一实际危害是旧口令格式可被猜测并复用于**未来新装机**的设备，故 `.seed` 必须在装机后作废或重写。留档即可，无需再动。

## 🟢 家庭侧盘点（2026-10-20 已由 Agent 只读完成，见 `reports/HOME-INVENTORY-20261020.md`）

- [x] **5. M4 mini** → ✅ **M4 Pro / 24GB / macOS 27.0**，**已在运行** magpie + cockpit-mcp + aetherforge 网关 + ollama(4 模型) + omlx-embed。**不是空机器**（原记录「未盘点未部署」有误）。⚠️ swap 已用 6.8G/8G
- [x] **6. HA 盒子** → ❌ **已停机**：192.168.31.5 全端口关闭，无 mDNS 广播。**旧地址已失效**
- [x] **7. NAS** → ✅ **小米 NAS `minasc74188`** @ 192.168.31.180（80/443/5000/445，**无 SSH**）。另有一个 mDNS 设备 `SMARTSTORAGE` 待你确认
- [x] **8. Y7000P GPU** → ✅ **RTX 4070 Laptop, 8188 MiB**（原记录「4060/4070 8GB 冲突」已解决）
- [x] **9. 闲置路由/AP** → ⚠️ 家庭网关是**小米路由器** @ 192.168.31.1；台账里的 WDR840 / 360 P1 / 2×AP **均未出现在 LAN 邻居表** → 离线或未接入，**需你实物确认**

**仍需你回答：**
- [ ] **9b. 随身 WiFi 的型号** —— 台账记「无 RJ45 LAN」，你说「带网口的」，两者矛盾；出口方案（`docs/WISP-CUTOVER.md`）取决于此
- [x] **9c. 三条 agent 线要不要收敛** → ✅ **2026-10-21 已定并落地**（本仓库 / omostation / studio work-agent）：
  > **不合并代码，收敛到「一个中枢 + 一份事实 + 三个契约」。** 本仓库 = 舰队运维中枢（资产注册表 `config/assets.json` + 跨线端口索引 `config/ports.json` + 只读观测 + 证据回执）；omostation = **被治理对象**，正式任务状态仍由其 Broker 管理；studio = 部署目标 / 纯推理节点。共享契约与两域 SSOT 边界见 `docs/DOC-LAYERS.md` §4，告警出口见 `docs/ALERT-ROUTING.md`。
- [x] **9d. 家庭主控选谁** → ✅ **2026-10-21 定案：M4 mini 做主控，Mac Studio 定位纯推理节点。**
  > 理由：mini 已在跑 magpie / cockpit-mcp / aetherforge 网关 / ollama / omlx-embed，并提供 Tailscale exit node；studio 已被 `config/studio.json` 标 `gateway_policy: "AetherForge only"` + `cloud_fallback: disabled`，改它做主控需动已审合同。
- [ ] **9e. NAS 到底是小米 NAS 还是 `SMARTSTORAGE`？** 台账里两者是不同资产
- [ ] **13. 家庭侧对外监听的服务是否收紧绑定**（本轮新增，低优先，不紧急）：2026-10-20 盘点与 2026-10-21 实测显示，mini / studio 上的 **magpie `:3425` / `:3430`** 与 **LM Studio `:1234`** 绑在 `*`（全接口）上，即**同一家庭网内任何设备都能调用**。家庭网内可接受；若将来开放到 tailnet 或单位侧需重新评估。
  > 现状登记在 `config/ports.json`（magpie / lm-studio 两条）。收紧动作与 preseed-http 同型（改 launchd plist 的 bind + 验证 + 可回滚），但**需要你确认对外调用方**（是否有其他设备在调 mini 的 magpie 或 LM Studio），否则收紧会打断在用链路。

## 🟢 云端盘点（有账号就能查）

- [ ] **10. VPS 清单**：每台厂商/配置/到期时间/现有用途/是否有重要数据（7–10 台，不用全查，先列名字和用途）

## 说明

- 以上全部是**只读登记**，不涉及任何变更授权
- #5–#10 的历史依赖以各自新回执复核；未核身份与授权不据假设补齐。跨域协作仍需具体网络边界与单独准入，不由勾选自动解锁。
- 完成任何一项直接在对话里说结果即可，Agent 负责更新本文件和台账

## 舰队与 Studio 筹备：已落实的回执范围

- Studio SSH 地址、系统安装步骤及必要管理员操作已收到完成回复，具体软件和配置范围见[工作站说明](../docs/STUDIO_WORKSTATION.md)及[Studio 操作说明](../ops/studio/README.md)。
- 2026-10-19 扩展坞和 4TB 盘已接 Studio 并核对，mini 键鼠接收器保留；卷与存储分工见[存储记录](../docs/STORAGE_LAYOUT.md)。
- mini 硬件和既有服务已有盘点，Docker 搬盘依赖已有修复复查，见[恢复记录](../docs/MINI_DOCKER_RECOVERY.md)。不再重复要求手工盘点已知型号；保留本文件 2026-10-20 家庭盘点的后续订正。

以上仅覆盖原回执的时间、主机与操作范围；整机冷启动、完整备份恢复、正式原生任务投递和真实业务验收尚不能据此打勾。单位实验网的授权不扩展到家庭网络，复制仓库不启用原 MBP 的定时任务。

## 筹备仍待补的输入

| 输入 | 当前缺口 | 可接受的提供方式 | 后续动作 |
|---|---|---|---|
| 剩余 Intel mini 与 NAS | bot-04/05 待装；NAS 已有 2026-10-20 盘点，但 SMARTSTORAGE 身份、容量、现有数据及保留要求仍待核 | 已知设备身份或 SSH 别名；不重复收集已核实型号 | 逐台只读核验后规划，不自动重装或清盘 |
| 已登记云主机 | 账户/项目/实例对应、计费/续费/流量、重要业务与恢复点；现有 gcloud 项目尚未匹配已登记 gcp | 本人登录后的只读控制台资料或脱敏账单 | 将 SSH 别名与控制面交叉对齐，不自动采购或释放 |
| 首条真实业务 | 实际输入、成果接收人、成功/拒绝标准与独立裁决 | 具体样本及判定要求 | 按[业务准入合同](../docs/SLICE_ADMISSION.md)准备；原生 Task/Claim 未批准前不投递 |
| 需本人完成的应用操作 | 账号登录、系统隐私授权、冷启动时的 FileVault/外盘解锁 | 仅在遇到实际阻断时给出精确操作 | 不把已安装等同已登录，不重复要求已完成步骤 |
