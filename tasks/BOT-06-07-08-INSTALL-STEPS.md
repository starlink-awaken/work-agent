# bot-06 / bot-07 / bot-08 安装步骤卡（U 盘 v2.1 全自动流程 · 2026-10-28 版）

**依据：** 沿用 bot-04/05 已验证的 U 盘 v2.1 Autoinstall 全自动流程（`tasks/BOT-04-05-INSTALL-STEPS.md`）。
**安装盘已更新：** `preseed/debian-13-netinst.iso` 已从 13.2.0(2025-11-15) 升级为 **13.7.0(2026-09-12 构建)**，
SHA512 对官方 `SHA512SUMS` 校验通过；旧版留档 `preseed/debian-13.2.0-netinst-20251115.bak.iso`。
**与 bot-04/05 的差异：** 网关改为 **192.168.77.1（CPE）**——B4 已撤 MBP NAT(77.2)，新 bot 出网走 CPE（与 VM 一致）；
三台 seed 的 root 口令已按 per-bot 独立原则**重新生成**（见下方口令表，装机前请存入密码管理器）。

| 项 | bot-06 | bot-07 | bot-08 |
|---|---|---|---|
| 目标 IP | 192.168.77.26 | 192.168.77.27 | 192.168.77.28 |
| hostname | bot-06 | bot-07 | bot-08 |
| 预置文件 | `preseed/bot-06.seed` | `preseed/bot-07.seed` | `preseed/bot-08.seed` |
| 网关 | 192.168.77.1（CPE） | 同左 | 同左 |
| 规划角色 | 扩展池（待用户分配） | 扩展池（待用户分配） | 扩展池（待用户分配） |
| root 口令 | `<见 .secrets/bot-passwords.txt 的 bot-06 行>` | `<见 .secrets/bot-passwords.txt 的 bot-07 行>` | `<见 .secrets/bot-passwords.txt 的 bot-08 行>` |

> 🔒 **2026-10-28 已移除明文口令（本卡曾把三条 root 口令明文入库）**
> 原始口令**不在本仓**，改由 `.secrets/bot-passwords.txt`（600，不入 git）与密码管理器持有。
> 取用：`grep '^bot-06' .secrets/bot-passwords.txt`（或直接读密码管理器）。
> 本卡与任何 git 版本库**不再保存任何口令明文**；若口令已随本卡进入版本库历史，需按 F1 处置（轮换 + 评估历史外泄）。

**预置文件已含（无需现场配置）：** 静态 IP + gw=192.168.77.1(CPE) + DNS(223.5.5.5/119.29.29.29) ｜ networkd 持久化 ｜ root SSH 公钥注入 ｜ `PermitRootLogin prohibit-password` ｜ chrony 指向 192.168.77.11 ｜ 阿里镜像 ｜ openssh-server。
**好消息：** 本 seed 为**无网络安装**设计（ISO 自带全部包）——**CPE 当前下行故障不影响装机**；装机后 `bot-init.sh` 的 apt 环节需要 CPE 恢复（或暂缓到恢复后补跑）。

---

## 第 0 步（Agent 做，**装机前必须先做**）

1. U 盘 GRUB 菜单需烧入 **Autoinstall bot-06 / bot-07 / bot-08** 三项（现有 U 盘是 bot-02~05 的菜单，**必须更新**）
2. U 盘 ESP 内预置文件替换为 `bot-06.seed` / `bot-07.seed` / `bot-08.seed`（**不是** `bot.seed`）
3. 核对 U 盘 ESP 内三份 seed 的口令与本卡口令表一致（三台已各自独立，**不是**旧共享口令）
4. 确认 `preseed/debian-13-netinst.iso`（已为 13.7.0）与 U 盘介质可用

> ⚠️ **若第 0 步未满足，不要把 U 盘交给用户** —— 会退化成 v1 的半手工流程，且可能装错身份。

## 第 1 步（你）：引导 mini

1. U 盘插到目标 mini，**接有线网线**（实验网交换机口），接显示器 + **有线**键盘
2. 按电源键，**立刻按住 Alt（Option）** 不放，约 10 秒
3. 图标选择界面 → 选 **EFI Boot** 回车
4. GRUB 菜单 → 选 **Autoinstall bot-06**（或 07/08）→ **直接回车**（无需按 `e`）

## 第 2 步（你）：可能出现的提问

| 提问 | 怎么答 |
|---|---|
| "Select a disk to partition" 选磁盘 | 选**内置大硬盘**；**不要选 U 盘** |
| "Write the changes to disks?" | **Yes**（清空旧 macOS，不可逆） |
| 其他任何提问 | 拍照发 Agent |

## 第 3 步（你）：等待（15–20 分钟）

全自动：静态网络 → 分区 → 装系统 → 注入 SSH 公钥 → 重启。
（**无网络安装**：不依赖 CPE/任何网络；装完自动重启停在登录界面）

## 第 4 步（Agent 做）：接管验收

1. `ping 192.168.77.26/27/28` → `ssh root@…`（密钥）
2. 跑 `scripts/bot-init.sh bot-06/07/08`（⚠ apt 环节依赖 CPE 下行恢复；CPE 未恢复则跳过 apt 部分后补）
3. 采集指纹（machine-id / kernel / CPU / 内存 / 磁盘）并登记
4. 回填 `tasks/MINI-INVENTORY.md`
5. `scripts/ops_engine/config/ops_config.json` 的 `bots_fleet` 追加三台（IP/角色/规格），引擎下轮巡检自动纳管
6. `tasks/PROGRESS.md` 登记证据 + 同步 `local-brain-agent-handoff-v4/docs/07-CHANGE-LOG.md`

## 兜底路径（仅当 GRUB 菜单缺对应 Autoinstall 项）

GRUB 选「Install」→ 按 `e` → linux 行**行尾追加**：

```
auto=true priority=critical preseed/file=/rodir/bot-06.seed
```

按 `Ctrl+X` 启动。（备用 `preseed/file=/cdrom/bot-06.seed`；以 U 盘 ESP 内实际路径为准；07/08 同理换文件名）

## 已踩过的坑（bot-01~05 总结，装机前检查）

| 坑 | 现象 | 状态 |
|---|---|---|
| ESP 多余 `.disk` 标记 | 安装器误认空 ESP 为介质 → 选错盘 | ✅ v2.1 已删 |
| `pkgsel/include` 含 `curl` | netinst 无此包 → tasksel 失败 | ✅ v2.1 已去 |
| 离线安装残留 cdrom 源 | `bot-init.sh` 装包失败 | ✅ 已修为强制写阿里源 |
| 无网卡驱动（d-i initrd 不认） | 装机过程无网络 | ✅ v2.1 用 late_command 读实际网卡名 + networkd 通配 |
| 含口令种子进 git | 凭据泄露 | ✅ 种子已 gitignore；**新三份 seed 口令各自独立，勿写进任何明文台账** |
| 网关写 77.2（MBP NAT 已撤） | 新 bot 无出口 | ✅ 本批已改为 77.1（CPE）——**老 5 台的 seed 勿再使用** |
