# bot-04 / bot-05 安装步骤卡（U 盘 v2.1 全自动流程）

**依据：** bot-03 已用 U 盘 v2.1 Autoinstall 完成**全程零手输**装机（见 `tasks/PROGRESS.md` bot-03 条目），本卡沿用该已验证流程。

| 项 | bot-04 | bot-05 |
|---|---|---|
| 目标 IP | 192.168.77.24 | 192.168.77.25 |
| hostname | bot-04 | bot-05 |
| 预置文件 | `preseed/bot-04.seed` | `preseed/bot-05.seed` |
| 规划角色 | 可信测试 | 冷备 |

**预置文件已含（无需现场配置）：** 静态 IP + gw=192.168.77.2 + DNS(223.5.5.5/119.29.29.29) ｜ networkd 持久化 ｜ root SSH 公钥注入 ｜ `PermitRootLogin prohibit-password` ｜ chrony 指向 192.168.77.11 ｜ 阿里镜像 ｜ openssh-server。

---

## 第 0 步（Agent 做，**装机前必须先做**）

1. 确认 U 盘 GRUB 菜单已烧入 **Autoinstall bot-04** 与 **Autoinstall bot-05** 两项
   （已知：v2 曾烧入 bot-01/bot-02 两项；bot-03 项及 bot-04/05 项是否已烧入需实地确认 → `[待核实]`）
2. 确认 ESP 内预置文件确为 `bot-04.seed` / `bot-05.seed`（**不是** `bot.seed`）
3. 确认种子里的恢复口令已更新为新值（当前 4 份 seed 共用一个旧口令，见 `reports/REPO-SURVEY-20261020-1921.md` §2.2 —— **轮换后再装机**）
4. 确认 `preseed/debian-13-netinst.iso` 与 U 盘介质可用

> ⚠️ **若第 0 步未满足，不要把 U 盘交给用户** —— 会退化成 v1 的半手工流程，且可能装错身份。

## 第 1 步（你）：引导 mini

1. U 盘插到第 4/5 台 mini，**接有线网线**（接腾达交换机口 4/5），接显示器 + **有线**键盘
2. 按电源键，**立刻按住 Alt（PC 键盘的 Option）** 不放，约 10 秒
3. 出现图标选择界面 → 选 **EFI Boot** 回车
4. 出现 GRUB 菜单（标题 Debian GNU/Linux）→ 有倒计时就按一下方向键停住
5. 选 **Autoinstall bot-04**（或 bot-05）→ **直接回车**
   - ✅ 不需要按 `e`、不需要改任何字

## 第 2 步（你）：可能出现的提问

| 提问 | 怎么答 |
|---|---|
| “Select a disk to partition” 选磁盘 | 选**内置大硬盘**（容量大的那个）；**不要选 U 盘** |
| “Write the changes to disks?” | **Yes**（清空旧 macOS 的一刻，不可逆） |
| 其他任何提问 | 拍照发 Agent |

## 第 3 步（你）：等待（15–20 分钟）

全自动：静态网络 → 阿里镜像 → 分区 → 装系统 → 注入 SSH 公钥 → 重启。
（期间屏幕滚动正常，**别断电**；装完会自动重启并停下在登录界面）

## 第 4 步（Agent 做）：接管验收

你说「好了」之后，Agent 执行：

1. `ping 192.168.77.24` → `ssh root@192.168.77.24`（密钥）
2. 跑 `scripts/bot-init.sh bot-04` 最终加固（身份唯一 / 阿里源 / NTP / 日志持久化 / SSH 加固）
3. 采集指纹（machine-id / kernel / CPU / 内存 / 磁盘）并登记
4. 回填 `tasks/MINI-INVENTORY.md` 该行
5. 把节点加入 `scripts/um870_monitor.sh` 的存活探测列表
6. 在 `tasks/PROGRESS.md` 登记本轮证据，并同步 `local-brain-agent-handoff-v4/docs/07-CHANGE-LOG.md`

## 兜底路径（仅当 GRUB 菜单里没有对应 Autoinstall 项时）

GRUB 菜单里选「Install」→ 按 `e` → 找到 linux 行，**行尾追加**：

```
auto=true priority=critical preseed/file=/rodir/bot-04.seed
```

按 `Ctrl+X` 启动。（备用路径 `preseed/file=/cdrom/bot-04.seed`；具体以 U 盘 ESP 内实际路径为准）

## 已踩过的坑（bot-01/02/03 总结，装机前检查）

| 坑 | 现象 | 状态 |
|---|---|---|
| ESP 多余 `.disk` 标记 | 安装器误认空 ESP 为介质 → 选错盘 | ✅ v2.1 已删 |
| `pkgsel/include` 含 `curl` | netinst 无此包 → tasksel 失败 | ✅ v2.1 已去（现仅 openssh-server + ca-certificates） |
| 离线安装残留 cdrom 源 | `bot-init.sh` 装包失败 | ✅ 已修为强制写阿里源 |
| 无网卡驱动（d-i initrd 不认） | 装机过程无网络 | ✅ v2.1 用 late_command 读实际网卡名 + networkd 通配 |
| 含口令种子进 git | 凭据泄露 | ✅ 种子已 gitignore；**但 `tasks/PROGRESS.md` 曾误写明文，已清除** |
