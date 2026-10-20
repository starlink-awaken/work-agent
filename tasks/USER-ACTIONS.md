# 用户待办清单（Infrastructure Agent 无法代做的实物/凭证/家庭侧事项）

**更新：** 2026-10-20 ｜ 完成后在本文件打勾并告知 Agent，即可解锁对应工作流

## 🔴 高优先（解锁被阻塞的流程）

- [ ] **1. 360 P1 路由器拿回单位** → 解锁 `docs/WISP-CUTOVER.md`：独立出口 + 撤 MBP 临时 NAT（≈10 分钟，Agent 全程代跑）
- [ ] **2. 五台旧 Intel mini 接到腾达交换机口 4–8**（可一次一台）→ 解锁 P4 bot 池：每台跑 `scripts/mini_inventory.sh`，输出贴给 Agent 登记台账
  > **进度：** bot-01/02/03 已装上线（77.21/22/23）；**仅剩 bot-04(77.24) / bot-05(77.25) 待接**
- [ ] **3. 手机推送 key**（iOS 装 **Bark**）→ 解锁告警推手机
  1. App Store 搜 **Bark**（免费）并打开
  2. App 内会显示你的服务器地址，形如 `https://api.day.app/xxxxxxxx`
  3. 把这串地址发给我，或自己写文件：
     ```bash
     echo "https://api.day.app/你的key" > ~/Project/work-agent/.secrets/push-url
     ```
  4. 验证（应收到手机通知）：`~/Project/work-agent/scripts/push_alert.sh "测试" "推送链路打通"`
  > ⚠️ **只能用 Bark**。`scripts/push_alert.sh` 的请求格式是 `URL/标题/内容`（Bark 专有），**ServerChan 的 `?title=&desp=` 格式会被拼坏、静默失败**。若你更想用 ServerChan，告诉我，我改脚本适配。
  > ⚠️ 2026-10-20 核实：`.secrets/push-url` 至今未配置 → `push_alert.sh` 每次静默跳过，**手机推送链路从未真正通过一次**。巡检告警 / 每日简报 / 备份告警目前**只到 macOS 本地通知**。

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

- [ ] **11. vmbr1 沙盒网迁移**（把两台执行 VM 从管理网挪到隔离沙盒网）—— 步骤已写完：`docs/VMBR1-MIGRATION-RUNBOOK.md`
  > 动 `/etc/network/interfaces`、PVE 防火墙、VM 网卡与地址，属 **R3 高风险**，按 `docs/06-SECURITY-APPROVAL.md` 必须逐项批准。
  > 三个阻断项已查明（详见 runbook §2）：ipset 写死旧 IP / VM 级 .fw 放行源 / **MBP 缺静态路由导致流量走单位办公网网关**。
  > ⏸ 与出口切换的合并方案**待出口设备定下来再定**（见 #9b）—— 原计划的 360 P1 可能不用了
- [x] **12. git 历史改写** → **2026-10-20 决策：不做。** 理由：①仓库是私有的 ②泄露的那条口令**已轮换作废**（连同 5 台共用的那个），即便从历史里翻出来也无法认证任何机器 ③`origin/main` 当前版本已无明文 ④改写要 `git filter-repo` 动全部 SHA + force push，不可逆且可能影响你其他克隆
  > 残留风险评估 ≈ 0。留档即可，无需再动。

## 🟢 家庭侧盘点（2026-10-20 已由 Agent 只读完成，见 `reports/HOME-INVENTORY-20261020.md`）

- [x] **5. M4 mini** → ✅ **M4 Pro / 24GB / macOS 27.0**，**已在运行** magpie + cockpit-mcp + aetherforge 网关 + ollama(4 模型) + omlx-embed。**不是空机器**（原记录「未盘点未部署」有误）。⚠️ swap 已用 6.8G/8G
- [x] **6. HA 盒子** → ❌ **已停机**：192.168.31.5 全端口关闭，无 mDNS 广播。**旧地址已失效**
- [x] **7. NAS** → ✅ **小米 NAS `minasc74188`** @ 192.168.31.180（80/443/5000/445，**无 SSH**）。另有一个 mDNS 设备 `SMARTSTORAGE` 待你确认
- [x] **8. Y7000P GPU** → ✅ **RTX 4070 Laptop, 8188 MiB**（原记录「4060/4070 8GB 冲突」已解决）
- [x] **9. 闲置路由/AP** → ⚠️ 家庭网关是**小米路由器** @ 192.168.31.1；台账里的 WDR840 / 360 P1 / 2×AP **均未出现在 LAN 邻居表** → 离线或未接入，**需你实物确认**

**仍需你回答：**
- [ ] **9b. 随身 WiFi 的型号** —— 台账记「无 RJ45 LAN」，你说「带网口的」，两者矛盾；出口方案（`docs/WISP-CUTOVER.md`）取决于此
- [ ] **9c. 三条 agent 线要不要收敛** —— 本仓库（UM870 运维）/ MBP 的 `com.omostation.*`（40+）/ studio 的 work-agent `ededb1300e66`，目前各干各的、互不感知
- [ ] **9d. 家庭主控选谁** —— M4 mini(24G) 还是 Mac Studio(M5 Max/64G)？后者已有 work-agent 基础设施
- [ ] **9e. NAS 到底是小米 NAS 还是 `SMARTSTORAGE`？** 台账里两者是不同资产

## 🟢 云端盘点（有账号就能查）

- [ ] **10. VPS 清单**：每台厂商/配置/到期时间/现有用途/是否有重要数据（7–10 台，不用全查，先列名字和用途）

## 说明

- 以上全部是**只读登记**，不涉及任何变更授权
- #5–#10 完成后 Agent 才能规划 P5（家庭/云端/单位三分域协作），否则只能靠假设
- 完成任何一项直接在对话里说结果即可，Agent 负责更新本文件和台账
