# MBP 无图形会话下的自愈 · 一页纸（代理 7890 + magpie 网关 3425）

> 生成时间：2026-11-07 20:52（mini 侧）· 2026-11-07 21:20 补 magpie 一节 · 适用机器：**MBP（办公室那台）** · 预计耗时：**不用人操作**
> 依据：本仓 `docs/2026-11-06-RESPIRE-FLEET-VERIFICATION.md` 的「2026-11-07 20:35–20:52 增量」与「2026-11-07 21:05–21:20 增量」段

## 一句话

**MBP 停在登录窗口时，有两样东西必须有人顶上：代理的 7890（不然 Tailscale 掉线、mini 侧看护够不着）和 magpie 的 3425（不然 claude 连本机都被拒）。**
**解法：两样都有【无头替代】—— mihomo 内核接管代理、`magpie serve` 接管网关。仓库脚本已经装好并自愈。**

---

## 症状长什么样

```text
# mini 上：
$ ssh mbp 'echo ok'
ssh: connect to host 100.68.80.44 port 22: Operation timed out

# MBP 上（经跳板）：
$ tailscale status --json | jq .Health
["You are logged out … proxyconnect tcp: dial tcp 127.0.0.1:7890: connect: connection refused"]
```

⚠ **关键读数**：系统代理指向 `127.0.0.1:7890`，但**那个端口没人监听** ⇒ `tailscaled` 走代理连不上控制面。

---

## 为什么「ClashX 没起来」会变成「整机失联」

| 环节 | 事实 |
|---|---|
| ClashX Meta 是 GUI 菜单栏应用 | ⚠ **没有图形会话 ⇒ 它根本起不来** |
| 它的内核在哪 | ⚠ **内嵌在 GUI 进程里**（App 包内**没有**独立核心二进制）⇒ 它要自己绑 7890 |
| 系统代理指向 | `127.0.0.1:7890`（HTTP/HTTPS 都开） |
| tailscaled 连控制面 | 走这个代理 ⇒ **代理没人 ⇒ 连不上 ⇒ 节点 logged out** |
| mini 侧看护 | 靠 `ssh mbp`（= Tailscale）⇒ **隧道没了 ⇒ 看护够不着 ⇒ 没人拉代理 ⇒ 循环卡死** |

⇒ ⇒ **这就是「代理」必须有人保着的真实原因**：不是为了让网快，是为了让**隧道**活着。

---

## 现在的解（已落地，不需要人操作）

| 组件 | 位置 | 作用 |
|---|---|---|
| 无头代理守护 | 仓内 `scripts/respire_mbp_headless_proxy.sh` ⇒ MBP 上 `~/.local/bin/mbp-headless-proxy.sh` | 拉起 mihomo 接管 7890；**ClashX GUI 一出现就自动让位退出** |
| 内核 | `/opt/homebrew/bin/mihomo`（Mihomo Meta 1.19.33） | ⚠ **ClashX Meta 的 App 包里没有独立内核，靠这个** |
| 配置 | `~/.config/clash/profiles/work.yaml` | ⚠ **静态出口**（无 `proxy-providers`）⇒ **不用联网拉订阅**；`tun` 关闭；DNS 监听 `127.0.0.1:6053`（非 root 可绑） |
| 看护 | 仓内 `scripts/respire_mbp_supervisor_watchdog.sh` | ① 保代理在跑 ② 保 Respire supervisor 在跑 ③ **兜底通道**（主通道 Tailscale 挂了时改走 `ssh -J studio-01 192.168.77.100`） |

### 手工拉起（看护没覆盖到的场景）

```bash
# 从 mini 走 Tailscale
ssh mbp 'nohup ~/.local/bin/mbp-headless-proxy.sh >>~/.local/share/mbp-headless-proxy.out 2>&1 </dev/null &'

# ⚠ Tailscale 已经掉线时，走跳板
ssh -J studio-01 192.168.77.100 \
  'nohup ~/.local/bin/mbp-headless-proxy.sh >>~/.local/share/mbp-headless-proxy.out 2>&1 </dev/null &'
```

### 验证

```bash
ssh mbp 'lsof -nP -iTCP:7890 -sTCP:LISTEN'        # 要有 127.0.0.1:7890
ssh mbp '/opt/homebrew/bin/tailscale status --json | jq .BackendState'   # Running
ssh -o BatchMode=yes mbp 'echo TAILSCALE_OK'      # 从 mini 直连
```

---

## ⚠ 五个容易踩的坑

1. ⚠ **代理是「（重）连控制面时必需」，不是「持续必需」** —— 实测**杀掉内核后 Tailscale 仍然在线**（已建立的连接还在）⇒ ⇒ **「代理没了节点立刻 logged out」不成立**；**真正 logged out 的是重启后重新连控制面那一刻** ⇒ **看护要保的是「下次重连时它在」**。
2. ⚠ **别让两个内核抢 7890** —— ClashX Meta 的内核**内嵌在 GUI 进程里**、它自己也要绑 7890 ⇒ 无头守护必须**先松手** ⇒ 脚本轮询 GUI 进程（**1 秒粒度**）并退出。
3. ⚠ **别用 `pgrep mihomo` 当「代理在不在」的判据** —— ClashX 的内核**内嵌在 GUI 进程里**（不是独立进程）⇒ 用户一旦图形登录接管，`pgrep` 就匹配不到 ⇒ 看护会误判「代理没跑」并反复拉起一个立刻让位退出的守护（每 5 分钟一次噪声）。⇒ **判据用「7890 到底有没有人监听」**（`lsof -nP -iTCP:7890 -sTCP:LISTEN`），看护脚本已按此实现，并把「ClashX 在跑但 7890 没人监听」单列为**需人看一眼**的一档。
4. ⚠ **别用 `external-controller: 9090`** —— ClashX 也要那个端口 ⇒ 无头内核改到 `9091`（脚本里 `-ext-ctl`）。
5. ⚠ **别把「CLI 报 `need RSRS_PASS`」当成记忆链路坏了** —— 无图形会话时**登录钥匙串是锁着的**（`security show-keychain-info` → `User interaction is not allowed.`）⇒ `rsrs` 取不到本地会话密钥（它要五把）⇒ **那是【读不到】不是【坏了】**；常驻 runtime（`rsrs --runtime-internal`）由 supervisor 从凭据文件注入口令启动 ⇒ **不依赖图形会话** ✅。

---

## 同一堵墙的另一面：magpie 网关（claude 依赖它）

**症状**：MBP 上跑 claude ⇒ `API Error: Connection refused … (ECONNREFUSED)`。

**根因**：`~/.claude/settings.json` 里 `ANTHROPIC_BASE_URL = http://127.0.0.1:3425` ⇒ **3425 是 magpie 的本地 Claude 路由器** ⇒ MBP 上没有图形会话 ⇒ GUI 版 magpie（Aqua 域 LaunchAgent）起不来 ⇒ **3425 无人监听** ⇒ claude 连本机都被拒。
⚠ **别误判成被墙**：同机直连 `api.anthropic.com` 实测返回 **403**（= 到了服务端）⇒ **直连是通的**，问题只是「本地没人在听」。

**解法（不需要图形登录）**：

```bash
# 真源在 dotfiles 仓；MBP 上已有软链。首选用它的脱离式守护循环（自带就绪轮询）
nohup ~/.local/bin/magpie-gateway-supervise.sh >/dev/null 2>&1 </dev/null &

# 或手工拉起（magpie 自带的「只跑网关」模式）
nohup /Applications/magpie.app/Contents/MacOS/magpie serve >>~/Library/Logs/magpie-serve.log 2>&1 </dev/null &
```

⚠ **`magpie tui` 不可用** —— 它要真 TTY ⇒ `could not open a new TTY: open /dev/tty: device not configured`。
⚠ **旧实现为什么会「一直起不来」**（2026-11-07 21:20 实测的真因）：起 `magpie tui` 后**只 `sleep 2` 就判就绪** ⇒ TUI 还没绑上端口就判失败 ⇒ 守护每 60s 重拉 ⇒ 实例总被中途杀掉 ⇒ **端口永远起不来** ⇒ **脚本在位 ≠ 起得来**。现在的做法是默认用 `magpie serve`（立刻绑端口）+ **轮询等就绪**（默认 45s）。
⚠ **判「GUI 版在不在」别只用 pgrep** —— 无头实例的命令行同样以 magpie 二进制开头（`… /MacOS/magpie serve`）⇒ 要按参数区分（GUI 版是 `magpie` / `magpie tray`）。

**验证**：`curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:3425/v1/models` ⇒ 应为 **200**。

---

## 还剩什么（可选）

**在 MBP 图形界面登录一次** —— 目的只剩【加载用户级 LaunchAgent】与【让 ClashX GUI 接管代理】，**不再是为了 Tailscale** ⇒ **不做也不影响任何自动运维**。

```bash
# mini 上建转发（一次性）
ssh -N -f -L 5901:192.168.77.100:5900 studio-01
# 然后用 Screen Sharing 连 vnc://localhost:5901
```

---

## 相关文档

- 本仓 `docs/2026-11-06-RESPIRE-FLEET-VERIFICATION.md` —— 完整因果链与逐条实测读数；
- 本仓 `docs/2026-11-07-MBP-EXTERNAL-RESET-RUNBOOK.md` —— **外置介质复发时**的物理拔插照做页（本轮已不需要）；
- 本仓 `tasks/USER-ACTIONS.md` 的 `#142` —— 事件全记录与订正链。
