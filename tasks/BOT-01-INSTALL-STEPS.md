# bot-01（2011 Mac mini）安装步骤卡

**系统：** Debian 13 amd64 无桌面（全自动预置安装）
**目标：** 192.168.77.21 / hostname bot-01 / 仅密钥 SSH

---

## 第 0 步（Agent 做）：U 盘启动菜单已烧入自动参数

U 盘插 MBP → Agent 在 `boot/grub/grub.cfg` 首项加入：
`auto=true priority=critical preseed/file=/cdrom/bot.seed`
→ 弹出 U 盘交还用户。

## 第 1 步（你）：引导 mini

1. U 盘插到 mini，接显示器 + **有线**键盘
2. 按电源键，**立刻按住 Alt（PC 键盘的 Option）** 不放，约 10 秒
3. 出现图标选择界面 → 选 **EFI Boot** 回车
4. 出现 GRUB 菜单（标题 Debian GNU/Linux）：
   - 有倒计时就按一下方向键停住
   - 选**第一项 “Autoinstall bot-01”**（Agent 加的）→ **直接回车**
   - ✅ 不需要按 e、不需要改任何字

## 第 2 步（你）：可能出现的 1-2 个提问

| 提问 | 怎么答 |
|---|---|
| “Select a disk to partition” 选磁盘 | 选**内置大硬盘**（容量大的那个，如 500GB/1TB）；**不要选 32GB 的 U 盘** |
| “Write the changes to disks?” | **Yes**（清空旧 macOS 的一刻） |
| 其他任何提问 | 拍照发 Agent |

## 第 3 步：等待（15–20 分钟）

全自动：静态网络 → 阿里镜像 → 分区 → 装系统 → 注入 SSH 公钥 → 重启。
（期间屏幕滚动正常，别断电）

## 第 4 步（Agent 做）：接管验收

你回来说“好了”，Agent 执行：
1. `ping 192.168.77.21` → `ssh root@192.168.77.21`（密钥）
2. 跑 `bot-init.sh` 最终加固（身份/NTP/镜像/日志/SSH）
3. 台账登记 + 提交归档

## 应急

- 安装卡住/报错：拍照发 Agent
- 引导失败（进不去 GRUB）：先插回 MBP，Agent 检查 U 盘
- 想重装：直接重走第 1 步即可（预置文件仍在 MBP 8088 端口服务）