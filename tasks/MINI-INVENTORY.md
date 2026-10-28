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
| bot-06 | 2012 Mac mini (i5-3210M / Ivy Bridge) | 4C/4T / 15Gi | 207G | Debian 13.7.0 trixie，kernel 6.12.107，machine-id `7b500810438c44b0a60eeef4e49801e9`（2026-10-28 实测） | 192.168.77.26，仅密钥 | 扩展池（待分配） | — |
| bot-07 | 2012 Mac mini (i5-3210M / Ivy Bridge) | 4C/4T / 15Gi | 221G | Debian 13.7.0 trixie，kernel 6.12.107，machine-id `85d162b1183047dea58f9ea03fbdf02a`（2026-10-28 实测） | 192.168.77.27，仅密钥 | 扩展池（待分配） | — |
| bot-08 | 2012 Mac mini (i5-3210M / Ivy Bridge) | 4C/4T / 15Gi | 207G | Debian 13.7.0 trixie，kernel 6.12.107，machine-id `25e8c3e7ed464fdfaf435b64a3fd6daa`（2026-10-28 实测） | 192.168.77.28，仅密钥 | 扩展池（待分配） | — |

> ⚠️ **卖家宣称 i9 与实物不符**：三台实测均为 i5-3210M（Ivy Bridge 2012，与老 fleet 同代），无 i9——可与卖家交涉。对本舰队定位无影响：同规格横向扩容，非单机性能升级。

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
