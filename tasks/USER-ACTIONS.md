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

- [ ] **4. PVE Web UI 开 2FA**：浏览器开 `https://192.168.77.10:8006` → 右上角 root → **TFA → Add TOTP** → 手机验证器扫码 → 输一次动态码 → 完成（SSH 不受影响）
- [ ] **4b. SSH 私钥设 passphrase**（MBP 丢失即全部管理权限失守）：
  ```bash
  ssh-keygen -p -f ~/.ssh/id_ed25519_um870
  # 然后在 ~/.ssh/config 的 um870 段加：
  #   UseKeychain yes
  #   AddKeysToAgent yes
  ```
  自动化（LaunchAgent 巡检/备份/每日任务）**不受影响**，钥匙串只记一次。**需你本人执行**（我不代持你的私钥口令）

## 🟠 需要你批准的动作（Agent 已备好方案，等你点头）

- [ ] **11. vmbr1 沙盒网迁移**（把两台执行 VM 从管理网挪到隔离沙盒网）—— 步骤已写完：`docs/VMBR1-MIGRATION-RUNBOOK.md`
  > 动 `/etc/network/interfaces`、PVE 防火墙、VM 网卡与地址，属 **R3 高风险**，按 `docs/06-SECURITY-APPROVAL.md` 必须逐项批准。
  > 三个阻断项已查明（详见 runbook §2）：ipset 写死旧 IP / VM 级 .fw 放行源 / **MBP 缺静态路由导致流量走单位办公网网关**。
  > 建议先定：是否与 WISP 切换计划合并成一次变更（runbook §8）。
- [ ] **12. git 历史改写**：bot-02 旧 root 口令仍在提交 `dc4cbaa` 的历史里。当前 `origin/main` 版本已无明文，但 `git log -p` 仍可检出。彻底清除需 `git filter-repo` 改写全部 SHA + force push（不可逆）

## 🟢 家庭侧盘点（在家时做，只为登记不联网）

- [ ] **5. M4 mini**：当前装了哪些服务？（是否有 ollama / 任务调度 / 已开 SSH？）型号年份
- [ ] **6. HA 盒子**：型号、`192.168.31.5:8123` 是否还在跑、已接入多少设备
- [ ] **7. NAS**：品牌型号、总容量、已用、是否支持 SSH/SMB、有没有重要数据结构说明
- [ ] **8. Y7000P**：GPU 精确型号（交接只记了"8GB 显存级"，设备管理器或 `nvidia-smi` 可查）
- [ ] **9. 闲置路由/AP**：TP-Link WDR840、360 P1（同第1条）、两个 AP 的型号与去向

## 🟢 云端盘点（有账号就能查）

- [ ] **10. VPS 清单**：每台厂商/配置/到期时间/现有用途/是否有重要数据（7–10 台，不用全查，先列名字和用途）

## 说明

- 以上全部是**只读登记**，不涉及任何变更授权
- #5–#10 完成后 Agent 才能规划 P5（家庭/云端/单位三分域协作），否则只能靠假设
- 完成任何一项直接在对话里说结果即可，Agent 负责更新本文件和台账
