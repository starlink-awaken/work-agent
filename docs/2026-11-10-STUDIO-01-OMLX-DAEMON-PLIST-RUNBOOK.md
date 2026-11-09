# studio-01 · omlx daemon plist 人工修复手册（死代理 ＋ KeepAlive）

> ⚠ **这份手册是给【人坐在 studio-01 机器前】执行的** —— ⚠ `/Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist` 是 **root 拥有**（`-rw-r--r-- root wheel`）⚠ 且 **该机没有免密 sudo**（⚠ 2026-11-10 06:26 实测：`sudo -n true` ⇒ `sudo: a password is required`）⇒ ⇒ **Agent 代改不了**。
> ⚠ **关联**：[三机治理方案 §11.16](2026-11-08-STUDIO-FLEET-GOVERNANCE-PLAN.md) · ⚠ [USER-ACTIONS #144 / #145](../tasks/USER-ACTIONS.md) · ⚠ 本波治理 PR [#239](https://github.com/starlink-awaken/work-agent/pull/239)。

---

## 0. 一页速览（改什么 · 为什么 · 怎么退）

| # | 项 | 现状 | 改成 | 为什么 | 回滚 |
|---|---|---|---|---|---|
| **①** | **死代理** | `HTTP_PROXY` / `HTTPS_PROXY` ＝ `http://127.0.0.1:7890` | **删掉这两项**（⚠ `NO_PROXY` **保留**） | ⚠ studio-01 **根本没有代理**（⚠ 7890 不在听 · 2026-11-10 06:26 实测端口面）⇒ ⇒ omlx 的**任何出网请求**（⚠ HF / MS 下载器）都走一个**死代理** ⇒ ⇒ 必然失败或挂住 | §4.2 |
| **②** | **KeepAlive** | `{SuccessfulExit=false}` ⇒ 只在**非零**退出时重启 | **`true`** ⇒ **总是重启** | ⚠ omlx 若**干净退出**（exit 0）就**没人拉起**（⚠ 而 P-5 裁决已把 cron 哨兵对 omlx 的管辖摘掉 ⇒ ⇒ **这一路没有兜底**） | §4.2 |
| ⚠ **③** | `--model-dir` 里的外置卷 | 含 `/Volumes/SHAREDMODEL/lmstudio`（⚠ 实测**读不到**：`PermissionError (Operation not permitted)`） | ⚠ **本手册【不改】** ⇒ ⇒ **需另行裁决** | ⚠ 读不到 ⇒ 那一处模型被跳过；⚠ 且它是 **USB 外置卷** ⇒ ⇒ 卷掉了就少一半模型（⚠ 与 A-D29 同类：外置卷能把 omlx 整个拖死） | — |
| ⚠ **④** | 硬编码 tailnet IP | `--host 100.74.244.58` | ⚠ **本手册【不改】** | ⚠ IP 一变 daemon 就绑不上 ⇒ ⇒ 但**改法要先定派生口径**（⚠ dotfiles 已有 `fleet_endpoint.py` · ⚠ 属另一次改动） | — |
| ⚠ **⑤** | **同源问题：登录 shell 的死代理** | ⚠ `~/.zshenv` ⇒ `env.zsh` ⇒ **无条件** source `proxy.zsh` ⇒ 导出 `HTTP_PROXY=http://127.0.0.1:7890` | ⚠ **本手册【不改】**（⚠ 需另一次改动 ⇒ **USER-ACTIONS #147**） | ⚠ studio-01 **没有代理服务**（⚠ 注释说「代理由 WorkAgent 经 SSH 隧道提供」⚠ 而那条隧道现在不在）⇒ ⇒ **每个登录/SSH shell 都在把请求发往死代理** | — |

⚠⚠⚥ **本手册只做 ①② 两处** —— ⚠ **其余字段逐字不动**（⚠ 改完应有 **9 项字段与原件一致** · ⚠ 差异只有 `EnvironmentVariables` 与 `KeepAlive` 两个键）。

⚠⚠⚥ **⑤ 与 ① 是同一个病根，只是落在两个地方** —— ⚠ **① 在 daemon 的 plist 里**，⚠ **⑤ 在登录 shell 的环境里** ⇒ ⇒ **修 ① 不会自动修 ⑤** ⇒ ⇒ **但它们会让你在验收时看到【一模一样的假故障读数】**（⚠ 见 §1 第 6 条）。

---

## 1. 执行前必读的 6 条

1. ⚠ **这是写动作，会中断 omlx** —— ⚠ omlx 绑的是 **tailnet 地址**（`100.74.244.58:8000`）⇒ ⇒ **所有经 tailnet 用这台的推理调用会短暂不通**（⚠ 上一次 daemon 实例 11-09 13:53:40 起、13:55:56 才走完一整轮日志 ⇒ ⇒ **保守按 3~5 分钟预留**；⚠ ⚠ 精确的「可应答时刻」**没单独量过** ⇒ ⇒ **别按秒判断成没起来**）。
2. ⚠ **改 plist 必须重新 bootstrap 才生效** —— ⚠ `kickstart` 只会用**已加载的旧配置**重启 ⇒ ⇒ **顺序必须是：bootout → 改文件 → bootstrap**。
3. ⚠⚠⚥ **取端口面必须用 `sh`** —— ⚠ 本机 `netstat -an -p tcp` 在**父进程是 bash** 时会**静默返回空的 TCP 表**（⚠ 表头照打 · stderr 照空 · 退出码 0）⇒ ⇒ **零报错假阴性**（⚠ 三机全中 · ⚠ 仓内合同：`tests/test_studio_facts_collect.py::RemoteShellChoiceContract`）⇒ ⇒ **本手册所有端口检查都用 `sh -c '...'`**。
4. ⚠⚠⚥ **「端口在」≠「服务在应答」≠「模型可用」** —— ⚠ 三层**不许互相顶替**（⚠ 仓内铁律）⇒ ⇒ §3.5 分三层验。
5. ⚠ **旧的备份不能当回退目标** —— ⚠ `~/Library/Application Support/WorkAgent/backups/` 里那几份 `com.local.work-agent.studio-omlx-*.plist` 是 **10-19 的 1451 B** 版本（⚠ 内容与今天的 1857 B **不同**）⇒ ⇒ **必须按 §3.1 现做一份备份**。
6. ⚠⚠⚥ **本机取 HTTP 读数【必须带 `--noproxy '*'`】** —— ⚠ studio-01 的登录 shell **无条件**导出 `http_proxy=http://127.0.0.1:7890`（⚠ `~/.zshenv` ⇒ `~/.config/work-agent/env.zsh` ⇒ source `~/.config/work-agent/proxy.zsh`）⇒ ⇒ 而 **7890 上没有代理**（⚠ 这台机根本没有代理服务）⇒ ⇒ **curl 默认走代理 ⇒ 秒拒（exit 7 / `http=000`）** ⇒ ⇒ ⚠ **这不是服务挂了，是读法错了**。
   ⚠ **实测对照（2026-11-10 06:51 · studio-01 本机）**：
   | 读法 | 结果 |
   |---|---|
   | ⚠ `curl http://100.74.244.58:8000/v1/models`（默认走代理） | ⚠ `http=000` · **exit 7** · 0.0004 s ⇒ ⇒ **假「服务挂了」** |
   | ⚠ `curl --noproxy '*' http://100.74.244.58:8000/v1/models` | ⚠ **`http=401`** ⇒ ⇒ 服务在应答（401 ＝ 要 key） |
   | ⚠ `curl --noproxy '*' … -H "Authorization: Bearer $KEY"` | ⚠ **`http=200`** ⇒ ⇒ 鉴权通 |
   | ⚠ `curl --noproxy '*' http://100.124.50.75:8000/v1/models`（对端 studio） | ⚠ **`http=401`** ⇒ ⇒ 尾网通路正常 |
   | ⚠ `nc -z 100.74.244.58 8000`（不走代理） | ⚠ **成功** ⇒ ⇒ TCP 面正常 |

---

## 2. 窗口与影响

| 面 | 影响 |
|---|---|
| ⚠ omlx 8000 | ⚠ **中断数分钟**（⚠ bootout → 改 → bootstrap → 模型扫描 → 起端口；⚠ **保守按 3~5 分钟预留**） |
| ⚠ 同机 3425 / 3437（magpie） | ⚠ **不受影响**（⚠ 别的作业） |
| ⚠ 同机 8001 / 8002（splash） | ⚠ **不受影响** |
| ⚠ unit-studio-01 | ⚠ **完全不受影响**（⚠ 另一台机 · 另一套 plist） |
| ⚠ mini / MBP | ⚠ **不受影响**（⚠ 它们只是调用方 ⇒ ⇒ 表现为调用失败，不是本机故障） |

⚠ **建议窗口**：⚠ 选 **没人跑推理的时段**；⚠ 若有人在用这台的 8000 ⇒ ⇒ **先打招呼再动手**。

---

## 3. 执行步骤

> ⚠ 下面每一步都在 **studio-01 本机** 的终端里执行；⚠ `$` 开头的是命令，⚠ 其余是说明。

### 3.1 备份（⚠ 先备份，⚠ 后动手）

```bash
$ TS=$(date -u +%Y%m%dT%H%M%SZ)
$ BK="$HOME/Library/Application Support/WorkAgent/backups/com.local.work-agent.studio-omlx-$TS.plist"

# ⚠ ① 用户级备份（沿用既有命名约定：⚠ 10-19 那几份的同款格式）
$ sudo cp -p /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist "$BK"
$ sudo chown "$USER":staff "$BK" && sudo chmod 600 "$BK"

# ⚠ ② root 侧再留一份（⚠ 紧挨原位；⚠ 后缀不是 .plist ⇒ launchd 不会把它当作业加载）
$ sudo cp -p /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist \
      "/Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist.bak-$TS"

# ⚠ ③ 确认备份真的在、且与原件逐字节一致
$ ls -l "$BK" "/Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist.bak-$TS"
$ shasum -a 256 /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist "$BK"
```

⚠ **两份 sha256 必须一样**；⚠ 不一样就**停下来查**（⚠ 别往下走）。

### 3.2 停（⚠ bootout，⚠ 让老实例把端口交出来）

```bash
$ sudo launchctl bootout system/com.local.work-agent.studio-omlx
```

⚠ **若报 `Could not find service`** ⇒ ⇒ 该作业是用旧机制加载的 ⇒ ⇒ 改用：
```bash
$ sudo launchctl unload -w /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist
```

⚠ **确认端口真的空了**（⚠ 记住第 1 条第 3 点：⚠ **必须用 `sh`**）：
```bash
$ sh -c 'netstat -an -p tcp | grep "\.8000 "' ; echo "exit=$?"
$ sh -c 'lsof -nP -iTCP:8000 -sTCP:LISTEN'
```
⚠ **两条都应为空**；⚠ 若 8000 还被占着 ⇒ ⇒ 说明**还有别的实例**（⚠ 那就是 A-D20 的老形状）⇒ ⇒ **先查清是谁再继续**（⚠ 别硬启 ⇒ ⇒ 会撞出 `Errno 48` 的 30 秒重试）。

### 3.3 改（⚠ 写新文件 → lint → 再覆盖）

⚠ **改后的 plist 全文**（⚠ 与原件的差异**只有** `EnvironmentVariables`（⚠ 删两行代理）＋ `KeepAlive`（⚠ 改成 `true`））：

```bash
$ cat > /tmp/com.local.work-agent.studio-omlx.fixed.plist <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>EnvironmentVariables</key>
	<dict>
		<key>HF_HUB_DISABLE_TELEMETRY</key>
		<string>1</string>
		<key>HF_HUB_DISABLE_XET</key>
		<string>1</string>
		<key>NO_PROXY</key>
		<string>localhost,127.0.0.1,::1,.local,.ts.net</string>
		<key>TOKENIZERS_PARALLELISM</key>
		<string>false</string>
	</dict>
	<key>ExitTimeOut</key>
	<integer>10</integer>
	<key>KeepAlive</key>
	<true/>
	<key>Label</key>
	<string>com.local.work-agent.studio-omlx</string>
	<key>ProcessType</key>
	<string>Background</string>
	<key>ProgramArguments</key>
	<array>
		<string>/Users/xiamingxing/Applications/oMLX.app/Contents/MacOS/omlx-cli</string>
		<string>serve</string>
		<string>--model-dir</string>
		<string>/Users/xiamingxing/.local/share/work-agent/models,/Volumes/SHAREDMODEL/lmstudio</string>
		<string>--host</string>
		<string>100.74.244.58</string>
		<string>--port</string>
		<string>8000</string>
		<string>--max-concurrent-requests</string>
		<string>3</string>
		<string>--memory-guard-gb</string>
		<string>48</string>
		<string>--paged-ssd-cache-max-size</string>
		<string>32GB</string>
		<string>--hot-cache-max-size</string>
		<string>8GB</string>
	</array>
	<key>RunAtLoad</key>
	<true/>
	<key>StandardErrorPath</key>
	<string>/Users/xiamingxing/Library/Logs/WorkAgent/mlx.error.log</string>
	<key>StandardOutPath</key>
	<string>/Users/xiamingxing/Library/Logs/WorkAgent/mlx.log</string>
	<key>ThrottleInterval</key>
	<integer>30</integer>
	<key>UserName</key>
	<string>xiamingxing</string>
</dict>
</plist>
PLIST
```

⚠ **先 lint，再覆盖**（⚠ lint 不过就不许往下）：
```bash
$ plutil -lint /tmp/com.local.work-agent.studio-omlx.fixed.plist
# ⚠ 期望输出：/tmp/com.local.work-agent.studio-omlx.fixed.plist: OK

$ sudo cp /tmp/com.local.work-agent.studio-omlx.fixed.plist \
      /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist
$ sudo chown root:wheel /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist
$ sudo chmod 644 /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist

# ⚠ 覆盖后逐项复核（⚠ 期望：代理两项【没有】· KeepAlive = true · 其余 9 项与备份一致）
$ sudo plutil -p /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist | grep -E "PROXY|KeepAlive|RunAtLoad|ThrottleInterval|UserName|host|port"
# ⚠⚠⚥ 【别把 sudo 放进进程替换 <(...)】—— ⚠ 那样 sudo 可能拿不到 tty 去提示密码 ⇒ ⇒ 会卡住
$ sudo plutil -p "/Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist.bak-$TS" > /tmp/plist.bak.txt
$ sudo plutil -p /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist > /tmp/plist.new.txt
$ diff /tmp/plist.bak.txt /tmp/plist.new.txt
```
⚠ **diff 的输出应当只有两处**（⚠ `EnvironmentVariables` 少两行 · `KeepAlive` 从字典变成布尔）—— ⚠ **多出别的东西就停下来查**。

### 3.4 起（⚠ bootstrap ＋ kickstart）

```bash
$ sudo launchctl bootstrap system /Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist
$ sudo launchctl kickstart -k system/com.local.work-agent.studio-omlx
```

⚠ **若 bootstrap 报 `service already loaded`** ⇒ ⇒ 先 `sudo launchctl bootout system/com.local.work-agent.studio-omlx` 再 bootstrap。
⚠ **若 kickstart 后进程没起来** ⇒ ⇒ 看日志（⚠ §3.5 第 ① 层）。

### 3.5 验（⚠ **三层分开验** —— ⚠ 不许折）

**① 进程与作业面**
```bash
$ sudo launchctl print system/com.local.work-agent.studio-omlx | grep -E "state =|runs =|last exit code|pid ="
# ⚠ 期望：state = running · runs = 1 · last exit code = (never exited) · pid = <新 PID>
$ sudo launchctl print system/com.local.work-agent.studio-omlx | grep -A6 EnvironmentVariables
# ⚠ 期望：【看不到】HTTP_PROXY / HTTPS_PROXY（⚠ NO_PROXY 还在是对的）
```

**② 端口面（⚠ 记住：用 `sh`）**
```bash
$ sh -c 'lsof -nP -iTCP:8000 -sTCP:LISTEN'
# ⚠ 期望：python3.1 <pid> xiamingxing ... TCP 100.74.244.58:8000 (LISTEN)
```

**③ 应答面（⚠ 无 key 必须是 401 —— ⚠ 401 才是【服务在应答】）**
```bash
# ⚠⚠⚥ 【--noproxy '*' 不能省】—— ⚠ 这台机的登录 shell 导出了死代理（⚠ 见 §1 第 6 条）
#    ⇒ 不加它 ⇒ curl 走代理 ⇒ 秒拒 ⇒ 你会以为 omlx 挂了（⚠ 而它好好的）
$ curl -s --noproxy '*' -o /dev/null -w "http=%{http_code}\n" --max-time 8 http://100.74.244.58:8000/v1/models
# ⚠ 期望：http=401（⚠ 401 = API key required ⇒ 服务在应答）
```

**④ 带 key 验真（⚠ 值不回显）**
```bash
$ KEY=$(cat "$HOME/.omlx/admin_api_key")
$ curl -s --noproxy '*' -o /dev/null -w "http=%{http_code}\n" --max-time 8 \
      -H "Authorization: Bearer $KEY" http://100.74.244.58:8000/v1/models
$ unset KEY
# ⚠ 期望：http=200（⚠ 鉴权头用的是仓内 health.py 同一套：ops/studio/health.py:153）
```

**⑤ 真实推理（⚠ ⚠ 「端口在」≠「模型可用」 —— ⚠ 这一步不能省）**
```bash
$ KEY=$(cat "$HOME/.omlx/admin_api_key")
$ curl -s --noproxy '*' --max-time 120 -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
      -d '{"model":"Qwen3-14B-4bit","messages":[{"role":"user","content":"ping"}],"max_tokens":8}' \
      http://100.74.244.58:8000/v1/chat/completions | head -c 400
$ unset KEY
```
⚠ **期望**：⚠ 一次真实的 completion（⚠ ⚠ **HTTP 200 不等于任务完成** —— ⚠ 得看正文里有没有内容）。
⚠ **可用的 model id**（⚠ 2026-11-10 06:52 实测 `/v1/models`）：⚠ `Qwen3-14B-4bit` · `Qwen3-32B-4bit` · `Qwen3.6-27B-MLX-4bit`。

**⑥ 风暴面（⚠ 关键：⚠ 改完不能又烧起来）**
```bash
$ grep -c "Errno 48" ~/Library/Logs/WorkAgent/mlx.error.log
# ⚠ 记下改前的数（⚠ **2026-11-10 06:50 实测基线：2066 条**）
# ⚠ 起服务后再数一次，⚠ 两条应当【相等】⇒ ⇒ 说明没有新的端口争抢
```

**⑦ 观测面（⚠ 哨兵还在跑 ⇒ ⚠ 它得继续说 OK）**
```bash
$ tail -2 ~/Library/Logs/WorkAgent/sentinel.log
# ⚠ 期望：verdict=OK reason=omlx_listening（⚠ 若 verdict=WARN ⇒ ⚠ 按 reason 对症查）
```

**⑧ 跨机验（⚠ 从 mini 上做，⚠ 别只在机器本机自测）**
```bash
# ⚠ 在 mini 上：
$ curl -s --noproxy '*' -o /dev/null -w "http=%{http_code}\n" --max-time 8 http://100.74.244.58:8000/v1/models
# ⚠ 期望：http=401
```

**⑨ 代理面专项（⚠ 验「死代理真的没进 daemon」）**
```bash
# ⚠ 期望：【看不到】HTTP_PROXY / HTTPS_PROXY
$ sudo launchctl print system/com.local.work-agent.studio-omlx | grep -A8 EnvironmentVariables

# ⚠ 再看 daemon 进程自己的环境（⚠ 只看【键名】与端口，⚠ 不回显任何凭据）
$ sudo launchctl print system/com.local.work-agent.studio-omlx | grep -E "^\s*pid ="
$ ps eww -p "$(sudo launchctl print system/com.local.work-agent.studio-omlx | sed -n 's/^[[:space:]]*pid = //p' | head -1)" \
      | tr ' ' '\n' | grep -iE "^(http_proxy|https_proxy|all_proxy|HTTP_PROXY|HTTPS_PROXY)=" \
      | sed -E 's/=.*/=<仍在 ⇒ 未改干净>/' || echo "✅ daemon 环境里没有代理变量"
```
⚠ **如果这里还有代理变量** ⇒ ⇒ 说明 ① 没改干净 ⇒ ⇒ **别签收**。

---

## 4. 回滚

### 4.1 什么时候该退（⚠ 判据，不是感觉）

| 现象 | 处置 |
|---|---|
| ⚠ ③ 层 401 拿不到（⚠ 连 401 都没有 ⇒ 端口没起来） | ⚠ **退** |
| ⚠ ⑤ 层真实推理失败 / 超时 | ⚠ **退**（⚠ 除非确认与本次改动无关 ⇒ ⇒ 那就留现场再查） |
| ⚠ ⑥ 层 `Errno 48` 的数在涨 | ⚠ **退**（⚠ 说明改完反而开始抢端口了） |
| ⚠ ① 层 `runs` 持续 > 1 且在涨 | ⚠ **退**（⚠ 30 秒节拍的重试风暴） |
| ⚠ 只是想改回去、不想留下任何变更 | ⚠ 直接走 §4.2 |

### 4.2 回滚命令（⚠ 逐条执行）

```bash
$ TS=<备份时的那个时间戳>          # ⚠ 例：20261110T064700Z
$ PLIST=/Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist

# ⚠ ① 先停（⚠ 让现役实例把端口交出来）
$ sudo launchctl bootout system/com.local.work-agent.studio-omlx
$ sh -c 'lsof -nP -iTCP:8000 -sTCP:LISTEN'        # ⚠ 应为空

# ⚠ ② 恢复原 plist（⚠ 从 §3.1 做的备份）
$ sudo cp -p "$HOME/Library/Application Support/WorkAgent/backups/com.local.work-agent.studio-omlx-$TS.plist" "$PLIST"
$ sudo chown root:wheel "$PLIST" && sudo chmod 644 "$PLIST"
$ sudo plutil -lint "$PLIST"                       # ⚠ 期望 OK

# ⚠ ③ 起回来
$ sudo launchctl bootstrap system "$PLIST"
$ sudo launchctl kickstart -k system/com.local.work-agent.studio-omlx

# ⚠ ④ 复验（⚠ 照 §3.5 重跑一遍 ①②③⑥⑦）
```

⚠ **回滚后仍然成立的事**：⚠ ① 死代理**会回来**（⚠ 那是回滚的代价）⇒ ⇒ ⚠ **回滚不等于问题消失** ⇒ ⇒ ⚠ **回滚后请在 USER-ACTIONS #145 里记一句「已回滚，死代理仍在」**。
⚠ **回滚动不了的东西**：⚠ ⑤（⚠ 登录 shell 的死代理）⚠ **与 plist 无关** ⇒ ⇒ ⚠ 回滚不会改变它 ⇒ ⇒ ⚠ 它**一直是那样**（⚠ 那才是你一直看到的假失败读数的来源）。

⚠⚠⚥ **别用 kill 来「临时停一下」** —— ⚠ 改完 KeepAlive=true 之后 ⇒ ⇒ **launchd 会把它拉起来**（⚠ 这不是故障，是新语义在起作用）⇒ ⇒ **要停就用 `bootout`**，⚠ **要恢复就用 `bootstrap`**。

---

## 5. 验收判据（⚠ 全部满足才算做完）

| # | 判据 | 怎么量 |
|---|---|---|
| 1 | ⚠ plist 里**没有** `HTTP_PROXY` / `HTTPS_PROXY` | ⚠ `sudo plutil -p … \| grep PROXY` ⇒ 只有 `NO_PROXY` |
| 2 | ⚠ `KeepAlive` ＝ `true` | ⚠ `sudo plutil -p … \| grep -A2 KeepAlive` |
| 3 | ⚠ 其余字段**逐字未变** | ⚠ 与备份的 `plutil -p` diff 只剩那两处 |
| 4 | ⚠ daemon 在跑且没反复重启 | ⚠ `runs = 1` · `last exit code = (never exited)` |
| 5 | ⚠ 8000 在听 | ⚠ `sh -c 'lsof -nP -iTCP:8000 -sTCP:LISTEN'` |
| 6 | ⚠ 服务在应答 | ⚠ 无 key ⇒ **401** · 有 key ⇒ **200** |
| 7 | ⚠ 模型真的能用 | ⚠ 一次真实 completion 有正文 |
| 8 | ⚠ **没有新的端口争抢** | ⚠ `Errno 48` 计数与改前相等 |
| 9 | ⚠ 跨机可达 | ⚠ mini 上 curl 得 401 |
| 10 | ⚠ 观测面还在说话 | ⚠ `sentinel.log` 末行 `verdict=OK` |
| 11 | ⚠ **daemon 环境里没有代理变量** | ⚠ §3.5 ⑨ 两处都查 ⇒ ⇒ **都查不到才算过** |

---

## 6. 做完之后要回填的三处（⚠ 别只改机器不改账）

1. ⚠ **fleet-ops 台账**（`~/Project/fleet-ops/inventory/hosts.toml`）：⚠ studio-01 的 `notes` 里补一句「plist 已改：死代理已摘 · KeepAlive=true · 改于 <日期>」⇒ ⇒ **不要改死代理那句历史记录**（⚠ 那是事实链）。
2. ⚠ **USER-ACTIONS #144 / #145**：⚠ 勾掉并写上实测读数（⚠ 勾选只覆盖对应证据）。
3. ⚠ **治理方案 §11.16**：⚠ 追加一条「人工修复已执行」的子账（⚠ 含备份文件名与回滚是否用过）。

---

## 7. 边界与风险（⚠ 明说）

- ⚠ **本次只做 ①②** —— ⚠ **③ 外置卷模型路径** 与 **④ 硬编码 tailnet IP** 都没动 ⇒ ⇒ **两条风险仍在**。
- ⚠⚠⚥ **⑤（登录 shell 的死代理）也没动** —— ⚠ 它是**同一病根的另一处**（⚠ `~/.zshenv` → `env.zsh` → `proxy.zsh` 无条件导出）⇒ ⇒ **本机上任何代理感知工具（curl / node / pip / npm / git）都默认走死代理** ⇒ ⇒ ⚠ **假失败读数会继续出现**（⚠ 本手册的所有 curl 都加了 `--noproxy '*'` 绕开它）⇒ ⇒ **单独记 USER-ACTIONS #147**。
- ⚠ **KeepAlive=true 的副作用**：⚠ omlx **再也停不下来**（⚠ 除非 bootout）⇒ ⇒ **任何「先停一下再改配置」的操作都必须改成 bootout → 改 → bootstrap**。
- ⚠ **`ThrottleInterval=30` 没改** ⇒ ⇒ 万一 omlx 起不来（⚠ 例如端口被别人占）⇒ ⇒ launchd 每 30 秒重试一次 ⇒ ⇒ **日志会以 30 秒一条的速度长**（⚠ 就是 11-08 那 2066 条的形状）⇒ ⇒ ⚠ **守门看 ⑧ 那一条**（⚠ `Errno 48` 计数不许涨）。
- ⚠ **机器本机自测不算数** —— ⚠ 本机 127.0.0.1 与 tailnet 地址是两条路 ⇒ ⇒ **必须做 ⑧ 跨机验**。
- ⚠ **本地 `netstat` 陷阱在这台机上一样成立** —— ⚠ 取端口面一律 `sh -c '...'`（⚠ 见第 1 条第 3 点）。
- ⚠⚠⚥ **本手册【未在真机执行过】** —— ⚠ 它是**照着真机读数写的**，⚠ 但**没有人在 studio-01 上跑过一遍** ⇒ ⇒ **第一次执行时请留意外观察**，⚠ 有偏差就回来改这份手册（⚠ 别在脑子里改）。
