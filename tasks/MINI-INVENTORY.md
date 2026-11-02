# 五台旧 Intel mini 盘点台账（P4 启动页）

**状态：** 待设备接入交换机（腾达口 4–8）。每台接好后跑 `scripts/mini_inventory.sh`（在本机执行），输出登记下表。
**回填：** 2026-10-20 —— bot-01/02/03 已装机上线，数据源自 `tasks/PROGRESS.md` 施工记录（[已验证]）；bot-04/05 待装。
**回填：** 2026-10-23 —— **5 台全部实测完毕**（经 MBP 中转，只读：hostname / `/etc/machine-id` / DMI / cpuinfo / MemTotal / df / `uptime -s` / lb-worker 在位情况）。**bot-04/05 已装机上线**（原写「待装」已订正）；**bot-05 实测是 PBS 备份宿主、不是 worker**（§5.39）；逐机物理身份已钉进 `config/machine-anchors.json`。

| mini | 型号/年份 | CPU/内存 | 磁盘 | 当前系统 | 远程登录 | 规划角色 | 试点候选 |
|---|---|---|---|---|---|---|---|
| bot-01 | 2011 Mac mini (i5-2415M) | 4C / 15GiB | 207G | Debian 13 trixie，kernel 6.12.57，machine-id `8fab20ecaa1f423e85e68cf1319c5f08` | 192.168.77.21，仅密钥（prohibit-password），重启存活 ✅ | 状态与通知 | ⚠️ 装机靠手工接管（无网卡驱动 → 离线 ISO → shell 重设 root → 手动配网） |
| bot-02 | 2011 Mac mini (i5-2520M) | 4C / 16GB | 207G | Debian 13.2，kernel 6.12.57，machine-id `99bb80bb7cbd4ad1b9fe74847afd1802` | 192.168.77.22，仅密钥，networkd 持久化，NTP 同步 ✅ | 材料预处理 | ⚠️ 同上，U 盘 v2 + 种子 v2.1 |
| bot-03 | 2011 Mac mini (i5-2520M) | 4C / 16GB | 312G | Debian 13，machine-id `f0bdb31f7cf24468a0a9b24a866aa691`（**2026-10-23 实测补全** —— 此前只写截断前缀且标「离线，未实测」） | 192.168.77.23，仅密钥，重启持久化 ✅；`/opt/lb-worker` 在位、监听 :8080 | 公开采集 | ✅ **已试点**：U 盘 v2.1 Autoinstall 全自动，全程零手输 |
| bot-04 | 2011 Mac mini (i5-2520M / Macmini5,2) | 4C / 16GB | 207G | Debian 13，machine-id `e3881f39727b43ff900ee6cdedca8514`（**2026-10-23 实测** —— 此前「待盘点」，连装机状态与磁盘容量都没登记） | 192.168.77.24，仅密钥；`/opt/lb-worker` 在位、监听 :8080 | 可信测试 | ✅ 已装机上线（**原台账写 256GB，实测根分区 207G**） |
| bot-05 | 2011 Mac mini (i5-2520M / Macmini5,2) | 4C / 16GB | 221G | Debian 13，machine-id `da1a4197f5c14fcebb7e31680e98d111`（**2026-10-23 实测**） | 192.168.77.25，仅密钥；**没有 `lb-worker` 目录**，跑 `proxmox-backup-api` / `proxmox-backup-proxy` 监听 :8007 | **PBS 备份宿主**（**不是 worker** —— §5.39 已改登记 `type: infra` / `role: pbs`） | ✅ 已装机上线（**原台账写 256GB，实测根分区 221G**） |

**注意（2026-10-20）：** bot-02、bot-03 已关机入机柜，早间巡检会报 `bot-02-down` / `bot-03-down`（属预期噪声，非故障）。
> 实测更正（2026-10-20 19:56）：**bot-02 当前在线**（TCP:22 可达），**bot-03 离线**。

**root 恢复口令：** 2026-10-20 已全部轮换为**每台独立**的 24 位口令（原先 5 台共用同一口令、bot-02 的还曾明文入库）。现值存 `.secrets/bot-passwords.txt`（600，**不入 git**），5 份 `preseed/*.seed` 已同步。
- bot-01 / bot-02：**已在线并即时生效**（`su` 验明 + 密钥登录未受影响 + machine-id 未变）
- bot-03：**关机中**，口令已随 seed 更新，但**已装机的 bot-03 仍是旧口令** → 下次上电时需补一次 `chpasswd`（命令见下）

---

## 2026-10-28 新增批次：bot-06 / bot-07 / bot-08（新购 Intel mini）

**状态：** bot-06 已装机验收上线（见下）；bot-07/08 待装（U 盘已更新：GRUB 含 06/07/08 三项 + 13.7.0 安装器，见 `tasks/BOT-06-07-08-INSTALL-STEPS.md`）。

| mini | 型号/年份 | CPU/内存 | 磁盘 | 当前系统 | 远程登录 | 规划角色 | 试点候选 |
|---|---|---|---|---|---|---|---|
| bot-06 | **2012** Mac mini (Macmini6,1 / i5-3210M / Ivy Bridge) | **2 物理核 / 4 逻辑线程** / 15.53 GiB | 207G | Debian 13.7.0 trixie，kernel 6.12.107，machine-id `7b500810438c44b0a60eeef4e49801e9`（2026-10-28 实测） | 192.168.77.26，仅密钥 | **试点执行位**（lb-worker 已装并跑通，初始 1 槽位） | **FLEET27-S1/S2 已采用**：job `d45ca46dd5d2` succeeded，exit=0 |
| bot-07 | **2012** Mac mini (Macmini6,1 / i5-3210M / Ivy Bridge) | **2 物理核 / 4 逻辑线程** / 15.53 GiB | 221G | Debian 13.7.0 trixie，kernel 6.12.107，machine-id `85d162b1183047dea58f9ea03fbdf02a`（2026-10-28 实测） | 192.168.77.27，仅密钥 | **冷备 / 休眠**（不装 worker，保留唤醒 MAC） | — |
| bot-08 | **2012** Mac mini (Macmini6,1 / i5-3210M / Ivy Bridge) | **2 物理核 / 4 逻辑线程** / 15.53 GiB | 207G | Debian 13.7.0 trixie，kernel 6.12.107，machine-id `25e8c3e7ed464fdfaf435b64a3fd6daa`（2026-10-28 实测） | 192.168.77.28，仅密钥 | **冷备 / 休眠**（不装 worker，保留唤醒 MAC） | — |

> ⚠️ **卖家宣称 i9 与实物不符**：三台实测均为 i5-3210M（Ivy Bridge **2012**，与老 fleet 同代），无 i9——可与卖家交涉。对本舰队定位无影响：同规格横向扩容，非单机性能升级。

> 📌 **2026-10-28 订正（机型年份）**：`Macmini6,1` = **Mac mini Late 2012**，`i5-3210M` = 2012 年 Ivy Bridge 移动版；
> ⇒ bot-06..08 是 **2012 代**（方案包与早前口头说的"2011"有一年偏差；老 5 台的 `Macmini5,1/5,2` = 2010 代）。
> 另：`ops_config.json` 的 `cpu_cores=4` 是**逻辑线程**口径 —— 实测**物理核 2**（`Core(s) per socket=2` × `Thread(s) per core=2`），
> 全 8 台统一如此，登记值不能当物理核读。

### 2026-10-28 追加登记：台式机 i9（owner 认定，非机器侧核实）

| 项 | 值 | 级别 |
|---|---|---|
| 端点 / NetBIOS | `192.168.77.103` / `HX-C512`（WORKGROUP，未加域） | **OWNER_CONFIRMED** + TCP/SMB 实测 |
| MAC | `00:e0:4c:b5:03:41`（OUI Realtek，取自 bot-06 侧 `ip neigh`） | 实测 |
| 域 / 数据 owner | 单位实验域 `work_lab` / 用户本人 | **OWNER_CONFIRMED**（2026-10-28 16:58） |
| 开放端口 | 135 / 139 / 445 —— **无 SSH、无 RDP、无 WinRM** | 实测 |
| CPU / 内存 / 磁盘 / GPU | **全部 UNKNOWN**（用户描述 i9-14900 24C/32T、32 GB、512 GB SSD —— **未核实**） | UNKNOWN |
| machine-id / 主机密钥 | **未取得**（无任何读取通道） | UNKNOWN |
| 域内台账 | 命中 0 处（`ops_config.json` / `assets.json` / `machine-anchors.json` / `ops.db` 均无） | 实测 |

**状态：在线但不可派工。** owner 裁定「先不动，明天现场处理」⇒ **不登录、不装件、不开端口、不下发作业**。
明日现场只需在 i9 本机跑一条只读命令并把输出贴回（不必开放任何管理端口），即可把 CPU/内存/磁盘/machine-id 一次采齐。
⚠ 动手前必须先有结论的：**IPv6 出网面处置**。
（**2026-10-28 17:14–17:15 已处置**：执行池 7 台 bot 逐台 `disable_ipv6=1`，其中 **5 台（bot-01..04/06）实测确认**、
bot-07/08 已写入配置但转休眠待复验；**残差仅 bot-05(PBS，按"不动"裁决) 与 i9**。）
⇒ i9 现场处置时**仍需**关闭其 IPv6：只要 i9 还持一个公网可路由 IPv6，
一条 `local_only` 任务就仍存在一条**已验证可用的静默出网通道**。
⚠ **处置方式提醒（第八轮订正）**：**按主机逐台禁用**，**不要**按单一前缀做 ACL ——
实测 bot-01 曾同时持有两个 `scope global` 前缀（`2408:8806:52:1981::/64` 生效 + `2408:84e1:42e:11e8::/64` 已废弃），
按单前缀设防会漏。依据：`staging/evidence/ipv6-prefix-correction-20261028.md`（advisory **F14**）。

**root 恢复口令（2026-10-28 起每台独立）：** bot-06 / 07 / 08 三条已追加至 `.secrets/bot-passwords.txt`（600，不入 git），对应三份 `preseed/bot-06/07/08.seed` 已同步同一口令。
**网关注意：** 本批 seed 网关 = **192.168.77.1（CPE）**——B4 已撤 MBP NAT(77.2)，老 seed 勿再使用。
（2026-10-28：旧句「bot-04/05 未装，seed 里的新口令装机时直接生效」已删——两台 10-23 已装机上线，见上方表格；该句所指「seed 新口令」即为 10-20 轮换的 per-bot 口令。）

```sh
# bot-03 下次上电时补轮换（口令取自 .secrets/bot-passwords.txt 的 bot-03 行）
ssh -i ~/.ssh/id_ed25519_um870 root@192.168.77.23 \
  "printf 'root:%s\n' '<新口令>' | chpasswd"
```

**判定规则（交接文档 P4）：** 2008–2012 机型内存上限低、新系统装不上 → 直接 Debian 13 amd64 检查兼容；试点选硬件最好的一台，不 5 台并行上。
**实测修正：** 3 台 2011 mini 均可装 Debian 13（内存 15–16GiB 足够），内核驱动无阻碍；真正的坑不在硬件而在装机介质与预置文件（见 `tasks/BOT-04-05-INSTALL-STEPS.md`）。
