# MBP：Respire supervisor 的 launchd 兜底

本目录存档 **MBP 上替代 cron 的周期引导作业**。它不是新机制，是把 mini 侧的
「cron 引导器」换成该机唯一还能装载作业的域。

## 为什么不用 cron

MBP 的 `crontab` **写入已损坏**（2026-11-07 实测）：

```
crontab: tmp/tmp.XXXXXX: Interrupted system call
```

- 装回**完全相同**的内容也失败 ⇒ 与内容无关，是机器级故障。
- 报错里的 `tmp/tmp.XXXXXX` 是**相对路径**，且与 `TMPDIR`、cwd 都无关 ⇒ 是 macOS
  `crontab` 二进制内部的固定写法。
- `/usr/lib/cron/tmp` 与 `/usr/lib/cron/tabs` 都是 `drwx------ root wheel`、
  **2026-11-05 17:33 新建**，与 `/usr/lib/cron` 其余部分（2026-10-23 的安装态）不同步。
- 修它需要 root，而该机**没有免密 sudo**（实测 `sudo -n` 失败）。

⇒ 这台机器上**装不了新的 cron 条目** ⇒ 想加周期作业只能走 launchd。

## macOS 27 的域结论（两种机制同证）

| 机制 | 结果 |
|---|---|
| `launchctl bootstrap user/501 <plist>` | `Bootstrap failed: 5: Input/output error`（2026-11-06 与 2026-11-07 两次独立复现） |
| `launchctl load -w <plist>`（legacy） | 退出码 0，但**实际落进 `gui/501`**（`launchctl print gui/501/<label>` 命中且作业真跑）⇒ **不是绕开 user 域的旁路** |
| `launchctl bootstrap gui/501 <plist>` | ✅ 成功（state=running） |

⇒ **`gui/501` 是该机唯一可装载作业的域**；`user/501` 存在但装不进去。

⚠ **代价（必须写明）**：`gui` 域**只在图形会话存在时才有** ⇒
**重启后若没有图形登录，supervisor 不会被拉起** ⇒ 需要手工拉起（见下）。

## 作业设计

`com.local.respire-supervisor-ensure.plist`：

- `StartInterval=300`（与 mini 侧 cron 的 `*/5` 同节奏）、`RunAtLoad=true`（装载即跑一次）。
- `ProgramArguments` = `/bin/bash ~/.local/bin/respire-supervisor-ensure.sh`（引导器本身**短命**：
  supervisor 不在时把它拉起来，然后退出）。
- ⚠⚠⚥ **`AbandonProcessGroup=true` 是这个方案成立的前提**：launchd 默认在作业主进程退出时
  **杀掉整个进程组** ⇒ 不设这个键，刚被拉起的 supervisor 会跟着一起死 ⇒ 引导器等于没装。
  设了它，supervisor 成为孤儿（`PPID=1`），能跨登出存活。

引导器 `~/.local/bin/respire-supervisor-ensure.sh` 用 **pidfile** 判断存活，而不是 `pgrep` ——
`pgrep -f` 会匹配到**调用它的那条命令行本身**（cron 行的参数里就含脚本名），结果永远判定为
「已在跑」。`pgrep` 仅作兜底，且模式带 `$` 锚。

## 安装（可复现）

```bash
scp ops/respire/launch/com.local.respire-supervisor-ensure.plist mbp:/tmp/
ssh mbp '
  cp /tmp/com.local.respire-supervisor-ensure.plist ~/Library/LaunchAgents/
  chmod 644 ~/Library/LaunchAgents/com.local.respire-supervisor-ensure.plist
  plutil -lint ~/Library/LaunchAgents/com.local.respire-supervisor-ensure.plist
  launchctl bootstrap gui/501 ~/Library/LaunchAgents/com.local.respire-supervisor-ensure.plist
'
```

放在 `~/Library/LaunchAgents/` ⇒ launchd 在**图形登录时自动装载**它 ⇒ 重启后登录即自愈。

## 验收（2026-11-07 14:08 实测）

| 检查 | 结果 |
|---|---|
| SIGKILL 模拟崩溃后 `launchctl kickstart` | **6 秒内拉回新 supervisor**（89148 → 90808），pidfile 同步写回 |
| 新进程是否被 launchd 连带杀掉 | **否** —— T+118s 仍在，`PPID=1`（已脱离 launchd 进程组）⇒ `AbandonProcessGroup` 生效 |
| runtime 是否被牵连 | **未断**（21536 全程在跑，15169 一直在听） |
| 记忆链路 | `rsrs sync` → `status=ok converged=true local=10 remote=10 matched=true conflicts=0` |
| 凭据面 | gui 域 / user 域的 `RSRS_SUPER`/`RSRS_PASS` 命中均为 **0** |

⚠ **测「拉回」不能用 SIGTERM**：supervisor 的 `trap 'rm -f "$PIDFILE"' EXIT INT TERM`
**只删 pidfile、不退出** ⇒ SIGTERM 实质被忽略（且 bash 要等前台 `sleep 60` 结束才处理它）。
⇒ 测真实故障要用 `kill -9`。

## 边界与手工拉起

- **无图形会话 ⇒ 作业不跑** ⇒ 重启后未图形登录时，supervisor 与 runtime 都不会在。
- **第三层兜底（已落地）**：由 **mini 侧**每 5 分钟 SSH 过来检查并拉起 ——
  脚本 `scripts/respire_mbp_supervisor_watchdog.sh`（本仓），登记面是 omostation
  `.omo/cron/registry.yaml` 的 `work-agent-respire-mbp-watchdog`。
  ⚠ 判据用 **pidfile ＋ `kill -0`**（`pgrep -f` 会匹配到调用它的那条命令行本身）；
  ⚠ **MBP 不可达时静默跳过、不判故障**（不可达 ≠ 不在）。
  实测：`kill -9` 后 **4.2 秒拉回**，runtime 全程未断。
- 临时手工拉起（SSH 即可，不需要图形会话）：

  ```bash
  ssh mbp 'nohup ~/.local/bin/respire-supervisor.sh >>~/Library/Logs/respire-supervisor.log 2>&1 &'
  ```

  ⚠ **注意**：那个 supervisor 的 `trap 'rm -f "$PIDFILE"' EXIT INT TERM` **只删 pidfile、不退出**
  ⇒ **SIGTERM 杀不掉它**（且 bash 要等前台 `sleep 60` 结束才处理信号）⇒ 测真实故障要用 `kill -9`。

## 不含凭据

本目录只有 plist 与说明。凭据只在 MBP 的 `~/.rsrs/respire-credentials.env`（0600）与
runtime 进程自身的 env 里，**不进任何域级环境**。
