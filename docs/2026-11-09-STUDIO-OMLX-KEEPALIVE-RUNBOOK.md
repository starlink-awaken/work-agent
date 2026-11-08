# 2026-11-09 · studio-01 的 omlx 监管面止住重试风暴 —— T-A29 runbook（**需用户执行 · 需 sudo**）

⚠⚠⚥ **这份 runbook 是给「有 sudo 的人」照着做的** —— ⚠ 本会话**没有免密 sudo**（⚠ 两台 studio 实测：非 root 看不见别的用户的进程 ⇒ 端口面只能用 `netstat`）⇒ ⇒ **脚本写不了 ⇒ 只能出 runbook**。

⚠⚠⚥ **⚠ 做之前先读三条边界**（⚠ 别把「止住风暴」读成「治好自愈」）：

1. ⚠ **本 runbook 只改 root 级 daemon 的 `KeepAlive`** ⇒ ⇒ **cron 哨兵原样不动** ⇒ ⇒ 日常兜底仍归哨兵；
2. ⚠ **它【不解决】那 37 小时空窗**（⚠ 2026-11-07 06:09 关机 → 11-08 20:24 之间 omlx 一次没起来）⇒ ⇒ 那是 **T-A28（哨兵补观测）＋ T-A30（把自愈能力变成机检）** 的活；
3. ⚠ **它【不会】让 `mlx.error.log` 变小**（⚠ 那个文件已经 3.98 MB 且仍在涨）⇒ ⇒ 日志轮转是 **T-A26**，另案。

---

## 0. 背景（⚠ 证据出处：`docs/2026-11-08-STUDIO-OMLX-SUPERVISOR-DIAGNOSIS.md` E1~E12）

studio-01 上 **omlx :8000 有两个监管者**：

| 监管者 | 层级 | 判活方式 | 实测行为 |
|---|---|---|---|
| cron 哨兵 `~/.local/bin/ensure-studio-services.sh` | 用户级 · 每分钟 | `lsof -nP -iTCP:8000 -sTCP:LISTEN` | ✅ **唯一真正把 omlx 拉起来过的那个**（2026-11-08 20:24:01） |
| `/Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist` | **root 级 system daemon** | `KeepAlive{SuccessfulExit=false}` ＋ `ThrottleInterval=30` ＋ `RunAtLoad=true` | ❌ **永远抢不到那个端口** ⇒ `launchctl print` 实测 `state = spawn scheduled` · `runs = 277` · `last exit code = 3` ⇒ **每 30 秒一次 `Address already in use`** ⇒ `mlx.error.log` 3.98 MB 且仍在涨（⚠ **无轮转**） |

⇒ ⇒ **P-5 裁决（用户 2026-11-09）**：**去掉 daemon 的 `KeepAlive`，保留 `RunAtLoad` 的开机自启** ⇒ ⇒ 风暴止住，日常兜底仍归 cron 哨兵。

---

## 1. 前置核对（⚠ **只读** · 可在 mini 上跑）

```bash
# ① 当前状态（studio-01 上执行，需 sudo 看 system 域）
ssh studio-01 'sudo launchctl print system/com.local.work-agent.studio-omlx 2>/dev/null | grep -E "state|runs|last exit code"'

# ② 风暴是否还在涨（两个采样，间隔 65 秒 ⇒ 期望多出 2 次）
ssh studio-01 'ls -l ~/Library/Logs/WorkAgent/mlx.error.log; sleep 65; ls -l ~/Library/Logs/WorkAgent/mlx.error.log'

# ③ 改之前把 plist 原文看一眼（⚠ KeepAlive 是整块还是子键 ⇒ 决定 §2 的第 3 步怎么写）
ssh studio-01 'sudo cat /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist'
```

⚠ **若 ① 看不到 `state = spawn scheduled` ⇒ 风暴已经不在了 ⇒ 本 runbook 不必做**（⚠ **别做无用功**）。

---

## 2. 执行（⚠ **在 studio-01 上做 · 需 sudo**）

```bash
# ── ① 先卸载（⚠ 不先卸载就改 plist ⇒ 老配置还在内存里继续每 30 秒重试）
sudo launchctl bootout system/com.local.work-agent.studio-omlx

# ── ② 备份（⚠ 回退靠它 ⇒ 备份文件在 /Library/LaunchDaemons/ 下 ⇒ 权限默认 root ✓）
sudo cp -p /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist \
  /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist.bak-$(date +%Y%m%dT%H%M%S)

# ── ③ 删掉 KeepAlive 整块（⚠ **保留 RunAtLoad** ⇒ 开机仍会自启一次）
sudo /usr/libexec/PlistBuddy -c "Delete :KeepAlive" \
  /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist

# ── ④ 核对：RunAtLoad 还在、KeepAlive 没了
sudo /usr/libexec/PlistBuddy -c "Print" /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist \
  | grep -E "KeepAlive|RunAtLoad|ThrottleInterval|UserName"

# ── ⑤ 重新装载（⚠ RunAtLoad=true ⇒ 会起一次；⚠ 起不来也【不再重试】⇒ 风暴止住）
sudo launchctl bootstrap system /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist
```

⚠ **第 ③ 步的两种形状**（⚠ 先看 §1 的 ③ 再决定）：

- ⚠ **`KeepAlive` 是整块字典**（`<key>KeepAlive</key><dict>…</dict>`）⇒ ⇒ 上面的 `Delete :KeepAlive` 直接成立；
- ⚠ **`KeepAlive` 是子键形式**（`<key>KeepAlive</key><true/>`）⇒ ⇒ 同一条命令同样成立（⚠ `PlistBuddy` 两种都吃）。

---

## 3. 验收判据（⚠ 逐条看，别只看一条）

```bash
# ① 不再是 "spawn scheduled"
ssh studio-01 'sudo launchctl print system/com.local.work-agent.studio-omlx | grep -E "^ *state"'

# ② runs 不再每 30 秒 +1（⚠ 60~65 秒内两次采样对比）
ssh studio-01 'sudo launchctl print system/com.local.work-agent.studio-omlx | grep -E "^ *runs"; sleep 65; sudo launchctl print system/com.local.work-agent.studio-omlx | grep -E "^ *runs"'

# ③ 日志不再以 30 秒节奏增长（⚠ ⚠ **总量不会变小** ⇒ ⚠ 只看【增量】）
ssh studio-01 'ls -l ~/Library/Logs/WorkAgent/mlx.error.log; sleep 65; ls -l ~/Library/Logs/WorkAgent/mlx.error.log'

# ④ omlx 仍在跑（⚠ 哨兵兜底 ⇒ 不该被这次改动打断）
ssh studio-01 'pgrep -fl omlx | head -3; nc -z -w 3 127.0.0.1 8000 && echo "8000 LISTEN"'
```

| 判据 | 期望 |
|---|---|
| ① `state` | ⚠ **不再是 `spawn scheduled`**（⚠ 允许 `running` 或 `not running`） |
| ② `runs` | ⚠ **65 秒内不增长**（⚠ 增长 ＝ 风暴还在） |
| ③ `mlx.error.log` | ⚠ **增量 ≈ 0**（⚠ **总量仍 3.98 MB** ⇒ ⚠ 轮转归 T-A26） |
| ④ omlx | ⚠ **仍在跑**（⚠ 哨兵兜底 ⇒ 这次改动不该打断它） |

---

## 4. 回退（⚠ 分钟级）

```bash
# ① 卸载当前版本
sudo launchctl bootout system/com.local.work-agent.studio-omlx

# ② 恢复备份（⚠ 用 §2 第 ② 步生成的那个 .bak-<时间戳>）
sudo cp -p /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist.bak-<时间戳> \
  /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist

# ③ 装载回去（⚠ **KeepAlive 回来 ⇒ 风暴也回来** ⇒ 回退后请立刻决定下一步）
sudo launchctl bootstrap system /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist
```

⚠ **回退的副作用要说清楚**：⚠ **回退 ＝ 风暴回来**（⚠ 每 30 秒一次 EADDRINUSE ⇒ 日志继续涨）⇒ ⇒ ⚠ 回退后要么继续排障，要么改用**「甲」路线**（⚠ 撤 cron 哨兵、留 daemon）。

---

## 5. 做完了还要做什么（⚠ 别以为这一条就够了）

| 项 | 内容 | 状态 |
|---|---|---|
| ⚠ **T-A28** | 哨兵补观测：判活结果落盘 ＋ 破掉 crontab 的 `>/dev/null 2>&1` ＋ 判活**认身份不认端口** | ⬜ 待放行（批次 3） |
| ⚠ **T-A30** | 把「监管者的自愈能力」变成机检（⚠ 判据＝**上一次被拉起后留下过一次成功启动的痕迹** ⚠ **不是**「端口现在在听」） | ⬜ 待放行（批次 3） |
| ⚠ **T-A26** | `mlx.error.log` 日志轮转（⚠ 3.98 MB 且无轮转） | ⬜ 待放行（批次 3） |
| ⚠ **T-A21** | 哨兵脚本头部身份注释订正（写着 `unit-studio-02` ⇒ 那是 A-D4 身份污染的源头） | ⬜ 待放行（批次 3） |

⚠⚠⚥ **⚠ 顺序建议**：⚠ **先 T-A28（只加观测）再动本 runbook** ⇒ ⇒ 否则风暴止住了，但「为什么那次没起来」**仍然查不出来**（⚠ 那 37 小时已经查不出来了 ⇒ ⚠ **别再制造一个查不出来的窗口**）。
