# 2026-11-06 Respire 共享记忆四机核验

观测时间：2026-11-06 20:51–21:50 CST。目标是 mini / compute-i9-01 / studio / MBP 四机的 Respire 记忆链路与服务端可用性。
本轮以「先核验、后修复」推进：先做只读体检，发现 MBP 三处异常后逐层定位根因，再实施修复并复验。
密钥（super 密码、邀请码）全程未写入本仓与聊天；邀请码经 SSH 管道直投，落盘副本已清空。

## 四机当前状态

| 节点 | 现场结果 | 含义 |
|---|---|---|
| mini | runtime running=true / credential_state=ready / store_ready=true；`sync` 收敛 `local_total=4 / remote_total=4 / total_matched=true / conflicts=0`；Lex 已用 134Gi、可用 1.7Ti；`com.local.disk-keepalive` 在册 | 记忆链路健康，是共享空间的 owner 端（user `respire-Mac-mini`） |
| compute-i9-01 | `respire-deploy-server-1` 与 `respire-deploy-db-1` 均 `Up 13 hours (healthy)`；`/ready` 返回 `{"database":"ready","ok":true,"version":"1.0.1"}` | 自建服务端与 Postgres 正常，Tailscale HTTPS 暴露可用 |
| studio | SHAREDMODEL 已用 849Gi、可用 1.0Ti；`magpie provider test omlx` 四项全绿（chat 2015ms / responses 2029ms / anthropic 1496ms / decide 44ms） | 推理节点与 omlx 凭据健康；studio 不参与 Respire 空间 |
| MBP | 修复后连续 3 轮 × 4 命令全部 `status=ok`，单条耗时 0–1s：`sync` 收敛 4/4、`list` 返回 4 条、`recall` 命中、`space list` 返回 main+shared；脱离式 supervisor 与 runtime 均在跑，15169 由 runtime 监听 | 记忆功能已恢复并可脱离图形会话自愈；**但外置盘仍需物理重插，见下** |

## MBP 故障根因链

MBP 今日 16:39 图形会话结束（停在登录窗口），此后 Respire 命令持续超时。三条独立原因叠加，逐条有证据：

1. **外置盘 I/O 挂死（主因）**
   `/Volumes/MODEL-STORE` 的 `readdir` 与 `open()` 直接返回 `EINTR`，`open()` 甚至永不返回；`diskutil` 仍报 `Mounted: Yes`，`df` 显示仅用 3.2Mi。物理盘是 `RTL9210B-CG` USB 桥接芯片（位于 GenesysLogic 扩展坞链路中），设备仍在 IOKit 枚举里但命令无响应 —— 典型的桥接芯片挂死。
   该盘正是 MBP 的 Respire 账号所在地（`~/.rsrs/accounts/shared` → `/Volumes/MODEL-STORE/rsrs/shared`），runtime 的读线程阻塞在 `open()`，请求队列随之堵死，CLI 表现为 `request queue deadline exceeded` / `timed out reading response`。
   保活脚本日志的时间线佐证：11-05 22:59 写该卷报 `EPERM`（TCC 拒绝），11-06 00:01 变成 `EINTR`（设备已不响应），即 00:01 起该盘 I/O 即已失效。

2. **图形会话结束后 gui/501 域被销毁**
   `launchctl print gui/501` 返回 `125: Domain does not support specified action`；三个 LaunchAgent（disk-keepalive / respire-super-env / runtime）随域消失。runtime 只因是孤儿进程（ppid=1）而存活，已无监管。

3. **旧的 launchd 迁移方案本身不可行**
   实测 `launchctl bootstrap user/<uid>` 在 **mini 上同样失败**（`5: Input/output error`），只有 `gui/<uid>` 能装载作业 —— 而 `gui/<uid>` 只在图形会话存在时才有。即「把守护作业迁到 user 域以求不依赖图形会话」在 macOS 27 上不成立，此前基于「三机同因」的推断在此被证伪。

## macOS 27 的 launchd 域结论（可复用）

- `launchctl bootstrap user/<uid>` → `5: Input/output error`（mini / MBP 一致）；`launchctl bootstrap gui/<uid>` → 成功（state=running）。
- ⚠⚠⚥ **2026-11-07 订正**：`launchctl load -w` **不是「不真正装载」** —— 它**确实装载了，而且作业真跑**（探针写出了两行时间戳）。
  此前那条判断的来源是：用 `launchctl print user/<uid>` 查服务列表，而这个命令的输出**同时含 disabled map 段**
  ⇒ 于是把「user 域里没查到」误读成「没装载」。
  ⚠ **但它并没有绕开域限制**：`load -w` 在这台机上**同样落进 `gui/501`**（`launchctl print gui/501/<label>` 命中且作业真跑）
  ⇒ ⇒ **结论不变、只是理由要换**：`gui/501` 仍是**唯一**可装载作业的域，两种机制同证。
- `runtime run --managed <id> --installation-root <path>` 是 launchd 专用入口，脱离 launchd 启动会秒退且无任何输出；裸 `runtime run` 才能脱离运行。
- `rsrs runtime status` 会去查当前用户域的 launchd 注册，无图形会话时必然报 `exit 125`；此时应改看 `rsrs doctor` 与 supervisor 日志。

## 已落地的变更（均在 MBP）

| 文件 | 作用 |
|---|---|
| `~/.local/bin/respire-supervisor.sh` | 脱离式守护循环：runtime 缺席才拉起（带 `RSRS_SUPER`/`RSRS_PASS`），判据同时匹配 `rsrs runtime run` 与 `rsrs --runtime-internal` |
| `~/.local/bin/respire-super-env.sh` | 图形会话场景的助手：把凭据注入 gui 域环境、把 runtime/keepalive 装进 gui 域、只在 runtime 缺席时 kickstart（**不带 `-k`**） |
| `~/.local/bin/run-with-timeout.sh` | 真超时包装器；看门狗子 shell 必须把 fd 1/2 指向 `/dev/null`，否则它持有 stdout 管道会让调用方等不到 EOF |
| `~/Library/LaunchAgents/com.local.respire-super-env.plist` | 图形登录时自动装载上述助手 |
| `~/.rsrs/launch/com.local.disk-keepalive.plist` | keepalive 作业定义（不进 LaunchAgents，避免图形登录时被重复装载） |
| `~/.rsrs/quarantine/` | 隔离旧坏软链与空目录（见下） |

共享账号已从坏外置盘迁到内盘 `~/.rsrs/accounts/shared`（原路径已不可读），并用 mini 新铸的邀请码重新 join，服务端 4 条记录已全部拉回。

三处**必须记录**的坑：

- 隔离出来的坏软链若仍留在 `~/.rsrs/accounts/` 里，`rsrs space list` 会遍历账号目录并去读那个指向坏盘的 `session.json`，`open()` 永不返回 → runtime 请求队列再次被堵死。已移入 `~/.rsrs/quarantine/`。
- `perl -e 'alarm 60; exec @ARGV'` **不是超时**：exec 替换进程映像，alarm 不跨 exec 保留，坏盘一卡守护循环就跟着卡死。已换成「后台跑 + 看门狗强杀」。
- 手改 runtime 的 agent plist 会与 `~/.rsrs/runtime/autostart/registration.json` 里的 `artifact_hashes.service` 失配，CLI 随后报 `autostart service file changed`，且**连 `sync` 都会一起失败**。该 plist 必须由 CLI 自己生成，不要手改。

## 附带事故：mini / studio 的 crontab 被我覆盖后恢复（2026-11-06 21:52 → 11-07 05:52）

为验证「cron 能否作为 headless 引导器」，我在 mini 与 studio 上用 `crontab <file>` 装了一条探针。
macOS 的 `crontab` 是**整体替换**而非追加，这一步把两机的 crontab 覆盖成了探针行 —— 是我的操作失误，
不是仓库脚本的行为。恢复过程与结论：

- **mini**：登记面用权威安装器 `~/Workspace/bin/ops/install-cron-plane.py --install` 重装
  （48 条登记面条目 + 保留 3 行非登记面条目），`scheduler-compile.py --check` 现为 `ok=true / drift=0 / orphan=0`。
  非登记面条目按原样恢复：Hub-only maintenance 块（comment + `clash-speed active` + `clash-speed sweep`，逐字取自覆盖前的 `crontab -l`）。
- **studio**：原 crontab 只有 1 条（`nightly-patrol.sh`，每日 04:00），按逐字内容恢复。
- **未恢复的部分**：`registry.yaml` 的 `known_orphans` 里还有 clash-node-watch / clash-bw-warn / clash-probe /
  clash-cert-check / fleet-* / bwg-* / zvec-log-rotate / plist-integrity-check / mimo-models-sync / conf-backup 等条目，
  它们的原始调度行在任何仓内外都没有副本，且**没有运行证据**（对应日志自 10-10 起就没再更新），
  因此没有凭猜测补写 —— 凭猜测补等于造出一批可能重复触发的作业。
- **实际影响有限**：登记面作业在我覆盖 crontab 的 8 小时里仍按原节奏运行（`todo-sync.log` 与
  `panorama_cron.log` 在 11-07 05:45:00/05:45:01 整点触发），说明它们的实际驱动是 launchd / 常驻族平面，
  用户 crontab 只是登记面的第二副本。恢复后与破坏前同构，不引入重复执行。

顺带确认的一件事：`~/.local/bin/clash-speed` 这个包装脚本**已不存在**，`clash-speed.err` 一直在刷
`can't open file ... No such file or directory`（每 20 分钟一次）。对应 cron 行已按原样恢复，
但要不要补回包装脚本取决于是否还要「自动停用低带宽节点」这个行为 —— 该脚本会改节点配置并 deploy，
属于需要用户确认的动作，我没有擅自装。

## 2026-11-07 05:55–06:00 后续动作（经用户逐项确认后执行）

| 动作 | 落地位置 | 验收 |
|---|---|---|
| mini 守护兜底 | `~/.local/bin/respire-supervisor.sh` + `respire-supervisor-ensure.sh` + `run-with-timeout.sh`；cron 每 5 分钟引导一次 | 停掉 supervisor 后跑引导入口 → 6 秒内拉起新实例（pid 41401），**launchd 持有的 runtime（34833，uptime 1d07h）全程未被动过** |
| mini 凭据内盘副本 | `~/.rsrs/respire-credentials.env`（0600，源在 `/Volumes/Lex/rsrs/credentials.txt`） | headless 拉起 runtime 时凭据不依赖钥匙串，也不依赖外置卷在线 |
| studio 保活兜底 | `~/.local/bin/disk-keepalive-cron.sh` + cron 每 3 分钟（**追加式安装**，既有 nightly-patrol 条目保留） | 手动触发后 `SHAREDMODEL/SHAREDWORK` 上的 `.keepalive` 标记在 05:59 被更新 —— 从 cron 上下文写外置卷**不被 TCC 拒**（launchd 上下文会被拒） |
| disk-keepalive.sh 提交 | mini `c898efb45`、MBP `784c84772`（两机各自 clone，内容逐字一致，md5 29dffeb7…） | 两机工作副本均已入库；**未 push**（两机都落后 origin/main 多个 PR，且各有约 38 项无关脏改动，推送需先整合，风险高于收益） |
| 登记面补登记 | `~/Workspace` 的 `registry.yaml` known_orphans 增加 `respire-supervisor-ensure.sh`，提交 `9f234d091` | `scheduler-compile.py --check` → `ok=true drift=0 orphan=0 known_orphan=3` |
| 插件补丁留档 | 本仓 `ops/respire/`：两份 `.patch` + `apply-patches.sh` + `README.md` | 对干净原版重放后与 mini 已装插件**逐字一致**（两个文件都 diff 为空）；`--check` 幂等返回"已应用" |
| 共享空间记忆 | 更新 `378f66cf`（原写"档案已迁到 MODEL-STORE 外置卷"，11-06 起该卷挂死，已改为"迁回内盘"）+ 新建 `aec8e50d`（挂到 `378f66cf` 下） | 两端 `sync` 收敛 `local=7 remote=7`，MBP 侧 list 已看到新记录与被更正的那条 |

### 从 cron 跑保活时踩到的 PATH 陷阱

`disk-keepalive.sh` 里的 `diskutil info <UUID>` 是**不带绝对路径**调用的。launchd 上下文的 PATH 完整，
所以同一脚本在 launchd 下一直正常；但 **cron 的 PATH 只有 `/usr/bin:/bin`，不含 `/usr/sbin`** ⇒
`diskutil` 找不到命令 ⇒ 脚本判成"查不到 UUID … 的设备(物理层不可见)"，把**正常挂载**的
SHAREDMODEL/SHAREDWORK 误报成掉线并累加失败计数（studio 首次 cron 触发即出现 `ALERT: 守护卷异常`，
失败计数 0 → 1）。

处置：三个 cron/supervisor 入口（mini 的 supervisor 与引导脚本、studio 的 cron 包装、MBP 的 supervisor）
都在 `set -u` 之后显式导出 `PATH=/usr/sbin:/usr/bin:/bin:/usr/sbin:/usr/local/bin:$PATH`。
修完后 studio 的失败计数回落 0，且从 cron 上下文写外置卷的 `.keepalive` 标记**成功**
（launchd 上下文会被 TCC 拒，cron 上下文反而能写）。

## 2026-11-07 14:00–14:20 增量：MBP 的 crontab 写入损坏 ⇒ supervisor 兜底改走 launchd

**触发**：上一段「mini 守护兜底」用 cron 每 5 分钟引导 supervisor。同一套办法搬到 MBP 时装不上 —— 因为**那台的 crontab 写入是坏的**。

### 故障本体（机器级，非本仓脚本）

```
crontab: tmp/tmp.XXXXXX: Interrupted system call
```

- 装回**完全相同**的内容同样失败 ⇒ 与内容无关。
- 报错路径 `tmp/tmp.XXXXXX` 是**相对路径**，且**改 `TMPDIR`、改 cwd 都一样** ⇒ 是 macOS `crontab` 二进制内部的固定写法，不是环境问题。
- `/usr/lib/cron/tmp` 与 `/usr/lib/cron/tabs` 都是 `drwx------ root wheel`、**2026-11-05 17:33 新建**，与 `/usr/lib/cron` 其余部分（2026-10-23 安装态）**不同步**。
- 修它要 root，而该机**没有免密 sudo** ⇒ **本轮不修**，只绕开。
- ⚠ **连带后果**：该机的 crontab **从此装不进任何新条目** ⇒ 任何新增周期作业都必须走 launchd。

### 落地方式

新增 `com.local.respire-supervisor-ensure`（gui/501 域，`StartInterval=300`，
`ProgramArguments` = 引导器 `~/.local/bin/respire-supervisor-ensure.sh`），
plist 与说明存档在 `ops/respire/launch/`。

⚠⚠⚥ **`AbandonProcessGroup=true` 是这个方案成立的前提**：这个作业的**主进程是短命的**（只负责把 supervisor 拉起来就退出），
而 launchd 默认在主进程退出时**杀掉整个进程组** ⇒ 不设这个键，刚拉起的 supervisor 会跟着一起死 ⇒ 引导器等于没装。

### 验收（实测，非推断）

| 检查 | 结果 |
|---|---|
| SIGKILL 模拟崩溃 → `launchctl kickstart` | **6 秒内拉回新 supervisor**（89148 → 90808），pidfile 同步写回 |
| 新进程会被 launchd 连带杀掉吗 | **不会** —— T+118s 仍在，`PPID=1`（已脱离 launchd 进程组）⇒ `AbandonProcessGroup` 生效 |
| runtime 是否被牵连 | **未断** —— 21536 全程在跑，15169 一直在听 |
| 记忆链路 | `rsrs sync` → `status=ok converged=true local=10 remote=10 matched=true conflicts=0` |
| 凭据面 | gui 域 / user 域的 `RSRS_SUPER`/`RSRS_PASS` 命中 **0 / 0** |
| 该机 crontab | **62 行（非空）本轮未改动** |

⚠ **测「拉回」不能用 SIGTERM**：supervisor 的 `trap 'rm -f "$PIDFILE"' EXIT INT TERM`
**只删 pidfile、不退出** ⇒ SIGTERM 实质被忽略（且 bash 要等前台 `sleep 60` 结束才处理它）
⇒ 测真实故障只能用 `kill -9`。本轮第一次验证就是被这一点误导的。

### 本轮顺手刷掉的一处陈旧登记

`config/runtime-snapshot.json` 的两份机器条目上一份都是 **2026-10-31**，已攒了 7 天的漂移：

| 字段 | mini（10-31 → 11-07） | MBP（10-31 → 11-07） |
|---|---|---|
| LaunchAgent 总数 | 44 → **58** | 83 → **97** |
| `com.local.*` | 11 → **23** | 19 → **26** |
| `com.fleetops.*` | 3 → **5** | 2 → **3** |
| crontab 总数 | 14 → **51** | 40 → **58** |
| crontab → Workspace | 6 → **36** | 25 → **45** |
| crontab → `~/.local/bin/` | 3 → **3** | 11 → **0** |

⇒ 刷后 `runtime_snapshot_audit.py` 的 verdict 由 **DRIFT 转 INTACT**。
⚠ **caliber 字段里的裸数字也得一起刷**（那句「目录条目数 87 ≠ 已安装数 83」同样会腐 ⇒ 现为 **102 ≠ 97**）⇒ ⇒ **只刷数不刷口径，口径那一句就开始说谎**。

## 2026-11-07 14:25–14:35 增量：经用户裁决后的三项落地

| 项 | 决定 | 落地与实测 |
|---|---|---|
| **clash-speed 软链缺失** | 补回软链 → dry-run 验一轮 → 放手 | 软链 `~/.local/bin/clash-speed → dotfiles/…/clash_speed.py` 已建（照农场范式）。**dry-run**（cron 同一解释器）实测 5 个节点 **8.8–10.7 Mbps ⇒ 「无变化」** ⇒ 不会停任何节点。⚠ 但 dry-run **只拦「停用＋deploy＋通知」，测量照样计入「连续两次」计数** ⇒ 真跑那轮**恢复分支**被触发：**搬瓦工2-VMess-IPv6（10.7/10.2）** ＋ **HKVM-Reality（9.4/9.2）** 放回并 **已 deploy**；慢的 **腾讯云硅谷-Reality（0.1–0.5）** 保持停用。**运行时核对**：停用语义是「从分组里摘除」⇒ 腾讯云硅谷只剩在 GLOBAL 全量列表、已不在任何路由分组；两个恢复节点已回到 AI服务/大流量/池-搬瓦工2-CF优选 |
| **MBP 重启后无图形登录 ⇒ supervisor 无人拉起** | 加 mini 侧 SSH 看护 | 本仓 `scripts/respire_mbp_supervisor_watchdog.sh`（每 5 分钟）：判据用 **pidfile + `kill -0`**（⚠ 不用 `pgrep -f` —— 它会匹配到调用它的那条命令行本身）；**MBP 不可达时静默跳过、不判故障**。**实测**：`kill -9` 后 **4.2 秒拉回**（新 pid 42799）、runtime 全程未断。mini crontab 已**精确追加**该行（其余 52 行逐字未变）；登记面在 omostation `.omo/cron/registry.yaml`（`work-agent-respire-mbp-watchdog`，PR #5128） |
| **`/Volumes/Model` 契约行** | 保持声明不变 | mini 现在**只插着 USB 那块 Lex 盘**（`/dev/disk4` · 2.0 TB），**没有名为 `Model` 的卷** ⇒ 合同测试红 1 条（⚠ **该红在 HEAD 上同样复现** ⇒ 与本轮无关）。运行时不受影响：mini 的模型权重软链实际指向 **`/Volumes/Lex/omlx-weights/…`**（在挂、逐条可解析）。⇒ **把那块 PCIe 盘插回 mini 即自愈**（USER-ACTIONS #141） |

⚠⚠⚥ **顺带修掉一个「守卫自己搞坏自己状态」的缺陷**：`clash_speed.py` 的 `notify()` 调 `~/.local/bin/clashctl`，
而 **mini 上也不存在** ⇒ 抛异常 ⇒ **脚本在写状态文件之前就退出** ⇒ 状态文件丢一轮读数
⇒ 「连续两次」的判定窗口被吃掉。已补软链 `~/.local/bin/clashctl → dotfiles/…/clashctl.py`
（与 MBP 那份 **sha256 逐字相同**）⇒ 复跑无异常、状态正常落盘。
⇒ **教训**：`clash-speed` 与 `clashctl` 是**同一次漏项的两半** —— 软链农场少一条，脚本就在调用点崩；
崩在写状态之前 ⇒ 不只是「少个通知」，是**判定窗口被吃掉**。

## 2026-11-07 15:20–16:00 增量：MBP 外置盘故障的根因重判（**订正上一轮「必须物理断电」**）

上一轮（15:0x）记的是「两块 2TB SSD 都是**设备级 I/O 卡死** ⇒ 必须物理断电重插」。
本轮用分层探针重新取证后，**这个判定被推翻** —— 它的核心证据建立在一个**同样出现在健康内盘上的测量**上。

### 关键发现：上一轮那个 EINTR 是「尺子坏了」

| 探针 | MBP | mini |
|---|---|---|
| `dd if=/dev/rdisk0`（**内盘** · 整机正在跑的盘） | **`Interrupted system call`** | `Permission denied` |
| `dd if=/dev/disk3s1`（内盘已挂卷） | **`Interrupted system call`** | `Permission denied` |
| `dd if=/dev/disk3s1` 等**普通文件** | OK | OK |

⇒ **同一探针打到健康的内盘上也报 EINTR** ⇒ 这个 EINTR 是「MBP 上裸设备读的普遍表现」，
**不是「这两块盘坏了」的证据**。⚠ **mini 侧报 `Permission denied` 是因为 mini 用户不在 `operator` 组**（根本进不到 I/O 层）⇒ **两机读数不可直接对比**。

### 真正的症状：卡在 `open()`，不是「读不到数据」

`sample` 抓挂住的 `ls`：**2393/2393 采样帧全在 `open$NOCANCEL → __open_nocancel`**
（`fts_children → fts_build → __opendir2 → open`）⇒ **卡在 `open()` 系统调用内部**，不是 readdir。

分层实测（同一台机、同一时刻）：

| 操作 | `/Volumes/Macintosh HD`（内盘） | `/Volumes/Model`（PCIe 外置） |
|---|---|---|
| `stat`（getattrlist） | OK | **OK（0s）** |
| `statvfs`（statfs） | OK | **OK**（bsize / blocks 都读得到） |
| 裸 `open(dir, O_RDONLY)` | OK | **挂死（>10s 不返回）** |
| `listdir`（readdir） | OK（22 项） | **EINTR** |

⇒ ⚠⚠⚥ **最关键的一格**：**`stat` 与 `statvfs` 都秒回** ⇒ 元数据层正常、容量读得到
⇒ ⇒ **文件系统结构本身是好的**（能挂载、能读元数据）⇒ ⇒ **不是「盘坏了」**
（坏盘/坏道不会表现为「元数据读得到、只有目录 open 卡住」）。

### 也不是「这两块盘同时坏」

| 卷 | 介质 | 裸 `open()` |
|---|---|---|
| `/Volumes/Macintosh HD` | 内置 | **OK** |
| `/Volumes/ThinkRail` | **Disk Image 协议**（非物理外置） | **OK** |
| `/Volumes/USBDISPLAY` | **USB 显示适配器的 8.3MB 小盘**（与 2TB SSD 无关） | **挂死** |
| `/Volumes/MODEL-STORE` | USB 2TB SSD | **挂死** |
| `/Volumes/Model` | PCIe 2TB SSD | **挂死** |

⇒ **凡是【物理外置介质】上的卷都卡；内置与磁盘映像都正常**
⇒ ⇒ **这是 MBP 上「外置介质这一层」的统一故障，不是两块盘同时坏**。

### 介质健康度：没有坏道证据

- PCIe Lexar：`SMART Status: Verified`；`system_profiler SPNVMeDataType` 读出
  `Link Width x4 / Link Speed 16.0 GT/s / S.M.A.R.T. status: Verified`。
- **macOS 自己在 15:38–15:44 对该卷跑过的 `fsck_apfs` 结果是 `Success`**
  （`storagekitd` 日志：`repairdisk_fsck.verify.end: IsOK=1 AgrSig="Success"`）。
- 该卷 UUID 在 fsck 日志里**从未被判过不干净**（§5.79 已记，本轮复核一致）。
- **0 个 D/U 态僵死线程**；近 6 小时 error 级日志里 **0 条** disk/nvme/usb/apfs 错误。
- **CleanMyMac 的 `GetAPFSVolumeRole error`（10 分钟 180 条）是受害者不是元凶** ——
  杀掉它之后复测，Model 的 `open()` 仍挂死 ⇒ 它只是在报告「这个卷读不到」。

### 结论与处置顺序（订正）

**不是「盘坏了」，也不是「必须物理断电」** —— 是 **MBP 上「物理外置介质」的 I/O 通路整体僵住**
（挂载正常、元数据正常，只有目录 `open()` 卡死）。

1. **先重启 MBP**（不拔插）：重启会重新枚举 PCIe/USB、把这条僵住的通路整体重建。
   ⚠ 重启会断 Respire 链路几分钟 ⇒ mini 侧看护会在 MBP 回来后把 supervisor 拉回。
   ⚠⚠⚥⚠⚥ **但重启后必须有人在 MBP 键盘上输一次 FileVault 密码**（2026-11-07 18:36 实测）：
   **MBP 的 FileVault 是开的**（`fdesetup status` → `FileVault is On.`）⇒ 重启后机器停在 **pre-boot 解锁界面**，
   **系统卷未解开 ⇒ launchd 不起 ⇒ Tailscale 与 sshd 都不起 ⇒ 远程彻底断** ⇒ ⇒ **「重启后我连不上」的原因是「没解锁」，不是「重启本身」**。
   ⇒ **不需要关 FileVault**（安全降级 + 关闭需 root 与整卷解密，代价远大于敲一次密码）；
   ⇒ **解锁之后不需要图形登录**（已逐条核对：Tailscale 是系统级 LaunchDaemon、sshd 在 system 域、公钥在 `authorized_keys`）。
2. 复验：`diskutil mount` → **裸 `open()` 是否还挂** → `ls` → **验 11 条 oMLX 软链是否解析**。
3. **只有重启后仍卡** ⇒ 才做物理操作（拔插 RTL9210B-CG 扩展坞供电 + 拔插 PCIe Lexar 的 TB/PCIe 线）。
4. **到那步仍卡** ⇒ 才轮到「介质是否真坏」的判断（需 `sudo fsck_apfs -l -n`），
   且**必须区分「卡死」与「坏道」** —— 两者处置完全不同。

⚠ **「卡死 ≠ 坏道」怎么分**：
**坏道** = 介质上某些块读不出来 ⇒ 表现为 `EIO`/`I/O error`、SMART 掉级、fsck 报坏块、读特定 LBA 失败；
**卡死** = 设备整体不响应但**元数据读得到** ⇒ 表现为 `open()` 永不返回、`readdir` EINTR、**SMART 仍是 Verified、fsck 判 Success**。
本轮实测**全部落在「卡死」那一侧** ⇒ **没有一条坏道证据**。

⚠ **本次订正的方法论教训**（可复用）：
**「同一现象在多个对象上出现」有两种解释** —— 「这些对象都坏了」vs「**测量方式本身在这台机上失真**」。
上一轮只测了故障对象（两块外置盘），没测**健康对照**（内盘）⇒ 把「尺子坏了」读成了「东西坏了」。
⇒ **判「设备坏了」之前，必须先在同一台机上打一次健康对照**（本例：内盘 `dd` + 内盘 `ls`）。

## 2026-11-07 19:00–19:25 增量：复位尝试的实测结果（**「先重启」不可执行、「睡眠/唤醒」已证伪 ⇒ 只剩物理拔插**）

> ⚠⚠⚥ **这一段是上一段的续**：上一段把处置顺序改成「先重启 MBP → 复验 → 仍卡才物理拔插」。**本段把这条路走完了，结论是它走不通。**

### ① 「重启」为什么做不到（不是不建议）

| 前提 | 实测 |
|---|---|
| 人在哪 | MBP = 办公室 `192.168.77.100`（有线）；你 = 家里的 mini `192.168.31.x` ⇒ **两个网段**，mini → MBP 的三个备用 LAN IP 全不通 |
| FileVault | `fdesetup status` → `FileVault is On.`；**无自动登录** ⇒ 重启后停在 **pre-boot 解锁界面** ⇒ **系统卷未解开 ⇒ launchd 不起 ⇒ Tailscale/sshd 都不起** |
| 能否远程解锁 | `profiles status -type enrollment` → `Enrolled via DEP: No` / `MDM enrollment: No` ⇒ **无 escrow key ⇒ 远程解锁不可能** |

⇒ ⇒ **「重启」= 永久失联**（⚠ **WoL 也救不了**：唤醒后仍停在解锁界面，系统根本没起来 ⇒ 隧道依然不通）。

### ② 「睡眠/唤醒」实测：**真的睡了 77 秒，但故障原封不动**

19:16:39 用 root 执行 `pmset sleepnow`（前置：三个挂死的外置卷已全部卸载、`PreventSystemSleep` 断言为 0、RTC 唤醒排到 +5 分钟）⇒
**复位脚本进程被冻结 77 秒**（19:18:23 自行恢复）⇒ 醒来后脚本自动跑复验：

| 路径 | 睡眠前 | **睡眠恢复后** |
|---|---|---|
| `/Volumes/Macintosh HD`（内盘） | open OK | **open OK** |
| `/Volumes/ThinkRail`（Disk Image 协议） | open OK | **open OK** |
| `/Volumes/Model`（PCIe Lexar） | open 挂死 | **open 挂死** |
| `/Volumes/MODEL-STORE`（USB RTL9210B-CG） | open 挂死 | **open 挂死** |
| `/Volumes/Model/LMStudio` | open 挂死 | **open 挂死** |

⚠ **设备号没变** ⇒ **外置设备没有被重新枚举** ⇒ **USB4/雷雳主控在常供电域，睡眠不碰它** ⇒ ⇒ **睡眠这条路修不好这个故障**。

### ③ 同轮排除的其他手段

- **全新挂载点仍挂死** —— `diskutil mountDisk` 挂出**新的** `/Volumes/Model`（旧的已强制卸载）后立刻探针 ⇒ **仍挂死** ⇒ ⇒ **不是「挂载点中毒」，是设备/驱动层**。
- **`diskutil eject` 无效** —— 三块外置物理盘都报 `ejected`，但**设备仍留在 IOKit 枚举里**。
- **用户态没有可重启的 USB 块设备守护进程** —— `launchctl list` 只有 `com.apple.usbnotificationagent` 与 `com.apple.DiskArbitrationAgent` ⇒ **存储栈在内核里 ⇒ Software 层没有把手**。

### ④ 「睡眠被拒」的两个机制（供复用）

1. **`screensharingd` 的 `PreventSystemSleep` 断言会静默否决 root 的 `pmset sleepnow`** —— `pmset sleepnow` 照样打印 `Sleeping now...`，但机器不睡。
   ⚠ **只杀服务端的 `screensharingd` 没用**：mini 上的 Screen Sharing.app 会在 **~2 秒内自动重连**、把它复活、断言重新挂上。
   ⇒ **必须先在【客户端侧】断开屏幕共享**，再杀服务端，再 `sleepnow`。
2. **自排的 RTC 唤醒离 `sleepnow` 太近会把睡眠腰斩** —— 排了 5 秒后的唤醒 ⇒ 睡 5 秒就醒 ⇒ 看起来像「没睡成」。
   ⇒ **每次复位前必须 `pmset schedule cancelall` 清掉旧闹钟**（⚠ **正确语法不带参数**：`pmset schedule cancelall wake` 会报 Usage 错误）。

### ⑤ 并行的一条绕过路（不需要任何人到场）

- **MBP 的 11 条 oMLX 软链里有 10 条指向那两块坏盘**（⚠ **不是原先以为的 4 个**）。
- **mini 的 `/Volumes/Lex` 上有同一套镜像库**，其中 **9 个目标目录都在**（合计约 34GB；⚠ **唯一 mini 上没有的是 `coding-next` / `Qwen3-Coder-Next-MLX-4bit`**）。
- MBP 内盘剩余 **817GiB** ⇒ **把权重复制到内盘并改指软链，可救回 9/10 个模型**，代价约 **1.8 小时**（实测 mini→MBP 吞吐约 **5.3MB/s**，`tailscale ping` 显示走 **DERP(bjc)** 中继、非直连）。

### ⑥ 本轮做过的机器级动作（已全部收拾干净）

- root 执行 `pmset sleepnow` 一次（**真挂起 77 秒**后自行恢复）；
- `pmset schedule cancelall` 清过一次唤醒事件 —— ⚠ **系统自有的 `acmd.alarm` / `calaccessd` 定时器已被它们自己的守护进程自动重新登记**，实测无残留；
- 终止过 `screensharingd` 与 `caffeinate` —— ⚠ **屏幕共享客户端已在 mini 上断开，可随时重开 Screen Sharing.app**（`com.apple.screensharing => enabled` 未被改动）；
- **密码文件已从 mini 抹除**（先覆写后删除）。

⚠ **睡眠窗口内 mini 侧看护的表现（正确）**：睡眠期间 `~/.local/log/respire-watchdog.log` **只记了一条** `[2026-11-07 19:20:10] mbp 不可达，本轮跳过（不判故障）`；醒来后**没有**「supervisor 不在 ⇒ 拉起」⇒ ⇒ **看护机制没有把一次睡眠误判成故障、也没有误拉起**（⚠ **这正是「不可达 ≠ 不存在」那条纪律在真实睡眠窗口里的验证**）。

### ⑦ ⚠ 本轮修掉我自己写的三个脚本 bug

`scripts/respire_mbp_external_volume_check.sh`：① **硬编码 `/dev/diskN`**（设备号会漂 ⇒ 挂死卷根本没卸掉、一直留在 `/Volumes`，**违反了「不留悬着读的挂载点」**）→ 改成动态枚举；② **`diskutil mount` 挂整盘**（APFS 容器的卷根本挂不上 ⇒ **那几轮探针是残缺的**）→ 改成 `mountDisk`；③ **卸载时无差别卸 `/Volumes` 下所有卷**（会误卸 Disk Image 协议的农场盘）→ 改用 `BusProtocol` 判据（实测：外置物理盘 = USB/PCI-Express/Thunderbolt；磁盘映像 = `Disk Image`；内盘 = `Internal=true`）。

## 2026-11-07 20:22–20:35 增量：`fdesetup authrestart` 整机断电复位 —— **外置介质已修复**（处置顺序第 4 版）

> ⚠⚠⚥ **这一段把上面那段彻底作废**：不是「物理拔插」，而是 **Apple 自带的 `fdesetup authrestart`** 做到了**无人值守的整机断电重启**。

### ① 突破口（本机 `man fdesetup` 原文）

```
authrestart [-inputplist] [-delayminutes number_of_minutes_to_delay] [-verbose]
     If FileVault is enabled on the current volume, it restarts the
     system, bypassing the initial unlock.
     ... Once authrestart is authenticated, it launches shutdown(8) and,
     upon successful unlock, the unlock key will be removed.
```

⇒ ⇒ **「重启 = 永久失联」这个结论，在 `authrestart` 面前不成立**（它绕过初始解锁）。
⚠ 代价（Apple 自己标注）：**「FileVault protections are reduced during authenticated restarts」** —— 解锁密钥会多存一份到内存 + SMC，**解锁成功后自动清除**。

**本机前置全部成立**：`fdesetup supportsauthrestart` → **`true`**（非 root 即可查）· macOS **27.2** · `fdesetup list` → **`xiamingxing` / `admin` 都是 FileVault 授权用户**（ESCROW 为空）。

### ② 两个必须记住的坑

| 坑 | 症状 | 正解 |
|---|---|---|
| **plist 少了 `Username` 键** | `Error: Authentication failed.` | **必须同时给 `Username` + `Password`**（⚠ **sudo 只要密码、FileVault 要「谁+密码」**） |
| **不知道 `-delayminutes` 的语义** | 直接重启 = 把机器赌上去 | **`0` = 立即重启、`-1` = 只上膛不重启** ⇒ ⚠ **先用 `-1` 验证认证，再用 `0` 真重启** |

### ③ 执行与结果

- 20:22:13 `authrestart` 认证通过 ⇒ 打印 `Shutdown NOW!` / `System shutdown time has arrived`
- 20:22:21 断线 ⇒ **约 20:23 自动上电** ⇒ ⚠ **FileVault 用 SMC 里那把密钥【自动解锁成功】**（**Agent 的公钥直接登录即证**）
- **20:29 复验：三个外置卷全部 `open OK`**

| 路径 | 故障期 | **断电重启后** |
|---|---|---|
| `/Volumes/Model`（PCIe Lexar） | open 挂死 | **open OK** ✅ |
| `/Volumes/MODEL-STORE`（USB RTL9210B-CG） | open 挂死 | **open OK** ✅ |
| `/Volumes/USBDISPLAY`（8.3MB 显示适配器） | open 挂死 | **open OK** ✅ |
| `/Volumes/Model/LMStudio` | open 挂死 | **open OK** ✅ |
| 11 条 oMLX 软链 | 指向坏盘 | **可解析 11 · 断链 0** ✅ |

⚠ **设备号全变**（Lexar `disk8→disk6`、UDISK `disk10→disk8`）⇒ **外置设备被真正重新枚举** ⇒ ⇒ **证实卡住的是「USB4/雷雳主控那一层」**；⚠ **而睡眠不碰它**（睡眠后设备号没变、故障原封不动）⇒ ⇒ **「睡眠 ≠ 断电复位」这条得到实证**。

### ④ 我自己 20:22 的一处误判（已订正）

当时看到「无 ping 回应 + 22/5900/4000 全关」就判定机器**只是关机没上电** ⇒ **其实它在启动** ⇒ ⇒ **教训：判「机器断电」之前必须先区分「没上电」与「在启动」** —— 要一起看 ① Tailscale 的 `offline, last seen` ② 同网段端口扫 ③ **等够时间**（本例启动耗时约 1 分钟）。

### ⑤ 重启后的遗留（只影响自动运维，不影响外置介质）

| 项 | 状态 | 原因 |
|---|---|---|
| 外置介质 | ✅ **全部修复** | 断电复位复位了 USB4 主控 |
| Respire runtime | ✅ 在跑 | ⚠ **master password 不在钥匙串里**，在 `~/.rsrs/respire-credentials.env`（600 明文）⇒ **supervisor 自己读它拉起，不需要图形登录** |
| Tailscale | ❌ logged out | 无图形登录 ⇒ **ClashX Meta 没起来 ⇒ `127.0.0.1:7890` 无人监听 ⇒ `tailscaled` 走代理连不上控制面**（⚠ `Health: ["You are logged out … proxyconnect tcp: dial tcp 127.0.0.1:7890: connect: connection refused"]`；⚠ **控制面直连不可达（curl 超时 10 秒）、走代理 302 正常 ⇒ 代理是必需品，不能靠清系统代理绕过**） |
| mini 侧看护 | ⚠ 暂时够不着 | 它靠 `ssh mbp`（Tailscale）⇒ Tailscale 回来即恢复 |

⇒ **剩下一件事 = 在 MBP 图形界面登录一次**（⚠ 路径已备好：mini 上 `ssh -N -L 5901:192.168.77.100:5900 studio-01` ⇒ Screen Sharing 连 `vnc://localhost:5901`）。

### ⑥ 这一波的完整因果链（可直接复用的方法论）

1. 症状：**目录 `open()` 永不返回**（`sample` ⇒ 2393/2393 帧全在 `open$NOCANCEL`），而 `stat`/`statvfs` 秒回 ⇒ **不是坏道**。
2. 范围：**所有物理外置介质的卷都卡，内盘与磁盘映像都正常** ⇒ **故障在「外置介质这一层」**。
3. 载体：**USB4/雷雳主控**（三块盘分属三条枝干，症状一致 ⇒ 共同上游是主控）。
4. ❌ 卸载重挂（残根点）· ❌ `diskutil eject`（设备仍留 IOKit）· ❌ **睡眠/唤醒**（主控在常供电域，睡眠不碰它）· ❌ 清用户态守护进程（fskit/Spotlight 层，无效）。
5. ✅ **整机断电复位**（`fdesetup authrestart`）⇒ **主控真正重新初始化 ⇒ 三块盘全部复活、设备号全变**。

⇒ **可复用结论：判定「外置介质这一层僵住」时，睡眠不是复位手段 —— 要断电；而 Apple silicon 上的断电重启可以用 `fdesetup authrestart` 在无人值守下完成。**

## 2026-11-07 20:35–20:52 增量：代理无头接管 —— **Tailscale 回来、看护闭环补上**（处置顺序第 5 版）

### ① 起点：上一节留下的唯一阻塞项

上一节（第 4 版）留下的只有一件事：**MBP 停在登录窗口 ⇒ 无图形会话 ⇒ ClashX Meta（菜单栏 GUI 应用）没起来 ⇒ 系统代理指向的 `127.0.0.1:7890` 无人监听 ⇒ `tailscaled` 连不上控制面 ⇒ 节点 logged out ⇒ mini 侧看护够不着它**。
⚠ 当时的口径是「**需要人在 MBP 图形界面登录一次**」⇒ ⇒ **本节把这个前提消掉了**。

### ② 突破口：代理内核可以脱离 GUI 单独跑

| 查证项 | 读数 | 含义 |
|---|---|---|
| ClashX Meta 的 App 包内可执行文件 | 只有 `Contents/MacOS/ClashX Meta` + 一个 ProxyConfigHelper | ⚠ **没有独立核心二进制** ⇒ **它的内核内嵌在 GUI 进程里** ⇒ 没有图形会话就绑不上 7890 |
| Homebrew | **`/opt/homebrew/bin/mihomo` = Mihomo Meta 1.19.33 darwin arm64** | ✅ **内核可以脱离 GUI 单独跑** |
| 配置 `~/.config/clash/profiles/work.yaml` | `mixed-port: 7890` · `tun.enable: false` · `dns.listen: 127.0.0.1:6053` · **无 `proxy-providers`** | ✅ **静态出口 ⇒ 无需联网拉订阅 ⇒ 无图形会话也能起**；⚠ `tun` 关 ⇒ 不与 GUI 抢 utun；⚠ DNS 端口 >1024 ⇒ 不需要 sudo |
| `mihomo -t` 校验 | `configuration file … test is successful` | ✅ 配置本身可用 |

### ③ 落地与效果（20:37 实测）

新脚本 `scripts/respire_mbp_headless_proxy.sh`（已部署到 MBP 的 `~/.local/bin/mbp-headless-proxy.sh`，⚠ **两处 sha256 逐字相同** ⇒ 仓内是权威副本）：

- 无头内核监听 `127.0.0.1:7890` ⇒ **`tailscaled` 立刻连上控制面**（Health 从「logged out … connection refused」变成 `BackendState: Running`）；
- **mini 上 `ssh mbp` 直连恢复**（节点 `100.68.80.44` active · relay `bjc`）⇒ **看护恢复自愈**；
- ⚠ **让位机制**：脚本轮询 ClashX Meta GUI 进程（**1 秒粒度**）⇒ **GUI 一出现就停掉无头内核并退出**，把 7890 交回 GUI 托管（⚠ 粒度要快 —— ClashX Meta 的内核内嵌在 GUI 进程里、它自己也要绑 7890 ⇒ 必须我们先松手）。

### ④ 闭环补全：看护加兜底通道 + 保代理

⚠ **原来的看护只能走 Tailscale** ⇒ 而 Tailscale 又依赖那个代理 ⇒ **MBP 再重启一次就会永久瞎**（代理起不来 ⇒ 看护够不着 ⇒ 没人拉代理 ⇒ 循环卡死）。
⇒ 本次给看护加了**兜底通道** `ssh -J studio-01 192.168.77.100`（跳板进办公室网段的 LAN 地址），并让看护**顺手保代理在跑**。实测矩阵：

| 场景 | 判据读数 | 结果 |
|---|---|---|
| 主通道正常 | `supervisor 在 [primary(mbp)]` | ✅ |
| 主通道不可解析（快速失败） | `supervisor 在 [fallback(studio-01->192.168.77.100)]` | ✅ 兜底接管 |
| **主通道超时（真实形态）** | 同上，**24 秒**内完成 | ✅ 兜底接管 |
| **代理被杀**（内核 + 守护一起停） | 看护下一轮拉起 ⇒ 7890 重新有人监听 | ✅ 自愈 |

### ⑤ 两个必须记住的机制订正

1. ⚠⚠⚥ **代理是「（重）连控制面时必需」，不是「持续必需」**：实测**杀掉无头内核后 Tailscale 仍然在线**（`tailscaled` 已建立的连接还在）⇒ ⇒ 「代理没了 ⇒ 节点立刻 logged out」**不成立**；**真正 logged out 的是【重启后要重新连控制面】那一刻** ⇒ ⇒ **看护要保的是「下次重连时它在」**。
2. ⚠ **记忆链路的判定必须分三层（不许折）**：
   - ① **常驻 runtime**：`rsrs --runtime-internal` 与 `--core-worker-internal` **在跑** ⇒ supervisor 用凭据文件里的明文口令注入启动 ⇒ **不依赖图形会话** ✅；
   - ② **CLI 级探针**：⚠⚠⚥ **无图形会话时登录钥匙串是锁着的**（`security show-keychain-info` → `User interaction is not allowed.`）⇒ `rsrs` 取不到本地会话密钥（它要**五把**：PASS/SECRET/KDF_SALT/WRAPPED_URK/URK_NONCE）⇒ CLI 一律报 `need RSRS_PASS (master password)` ⇒ ⇒ **那是【读不到】，不是【链路坏了】**；
   - ③ **探针已改**：仓内复验脚本第 7 节改成三分态如实报告（⚠ 之前它把这条直接印成 `status=fail` ⇒ **是探针选错了，不是链路坏了**）。

### ⑥ 最终验收（20:47）

- `/Volumes/Model`、`/Volumes/MODEL-STORE`、`/Volumes/USBDISPLAY`、`/Volumes/Model/LMStudio` —— **全部 `open OK`**；
- **11 条 oMLX 软链 11/11 可解析 · 断链 0**；
- 挂载点已清理（不留悬着读的挂载点）；
- supervisor（1051）+ 两条 runtime 进程在跑；Tailscale `BackendState: Running`；7890 有人监听。

⇒ **本轮闭环：外置介质已修复 · 代理能无头接管 · Tailscale 回来 · 看护两条通道 + 保代理 ⇒ 自动运维不再依赖人到场。**
⇒ **剩下的只有「锦上添花」= 有空时在 MBP 图形界面登录一次**（目的只剩【用户级 LaunchAgent 加载】与【让 GUI 接管代理】，**不再是为了 Tailscale**）。

## 2026-11-07 21:05–21:20 增量：**MBP 的 magpie 无头化** —— claude 的 `ECONNREFUSED` 根因与解

### ① 症状（用户在 MBP 上跑 claude 时贴回来的）

```text
▐▛███▛█   Claude Code v2.1.318
▝▜██████▀  auto/GLM-5.3[1m] with max effort · API Usage Billing
▝▝   ▝▝   ~/Project/work-agent
▸ API Error: Connection refused — a firewall or proxy may be blocking it (ECONNREFUSED)
```

⚠ 报的是 `ECONNREFUSED` ⇒ **连的是本机某个端口被拒**，不是远端超时。

### ② 根因（三步各查一次，缺一不可）

| 步 | 查证 | 读数 |
|---|---|---|
| ① claude 要连谁 | `~/.claude/settings.json` | ⚠ **`ANTHROPIC_BASE_URL = http://127.0.0.1:3425`**（**本地**端口） |
| ② 3425 是谁 | mini 上 `lsof` | **magpie 应用**（`/Applications/magpie.app/Contents/MacOS/magpie`）监听 `*:3425` ⇒ **它是本地 Claude 路由器** |
| ③ MBP 上 3425 有没有主 | MBP 上 `lsof` | ❌ **无人监听**（⇒ ECONNREFUSED）⇒ ⚠ **magpie 根本没在跑**（对比：mini 上 PID 37131 在跑、监听 3425 ⇒ claude 正常） |

⚠⚠⚥ **顺带排除「被墙」这个误判**：同一时刻在 MBP 上
`curl --noproxy '*' https://api.anthropic.com/v1/models` → **403**（403 = **到了服务端**，只是没带令牌）⇒ ⇒
**直连是通的** ⇒ ⇒ **问题纯粹是「本地 3425 没人在听」** ⇒ ⇒ **清系统代理、清环境变量都没用**。

### ③ 为什么 magpie 起不来（和 Respire supervisor 同一堵墙）

| 事实 | 读数 |
|---|---|
| MBP 的 magpie LaunchAgent | `com.yetone.magpie` · `LimitLoadToSessionType = Aqua` · `ProcessType = Interactive` · `ProgramArguments = [.../magpie, tray]` · `RunAtLoad = true` |
| MBP 当前的 launchd 状态 | `launchctl list \| grep magpie` → **空**（⚠ **Aqua 域只在图形会话存在时才有** ⇒ 没有图形会话 ⇒ 这个作业根本不在册） |
| MBP 控制台 | `console = root`（**停在登录窗口**） |

⇒ ⇒ **与 Respire supervisor 完全同构**：gui 域依赖图形会话 ⇒ 没有图形会话 ⇒ 谁都不起。

### ④ 解法：`magpie serve`（magpie 自带的「只跑网关」模式）

⚠ **magpie 二进制自己就把三种模式写在 `--help` 里**（`magpie --help` 可直接读到）：

| 模式 | 能否脱离图形会话 | 实测 |
|---|---|---|
| `magpie tray` / `magpie`（GUI） | ❌ | Aqua 域作业 ⇒ 无图形会话起不来 |
| `magpie tui` | ❌ | ⚠ **要真 TTY** ⇒ `could not open a new TTY: open /dev/tty: device not configured` |
| **`magpie serve`** | ✅ | **只跑网关，不需要桌面**（同族还有 `magpie web --gateway`） |

⇒ **真源在 dotfiles 仓**：`~/dotfiles/bin/magpie-gateway-ensure.sh`（拉起 + 判就绪）+ `~/dotfiles/bin/magpie-gateway-supervise.sh`（60s 脱离式守护循环）⇒ **本仓不另造第二份**（避免「两份实现」漂移）。
⚠⚠⚥ **那套脚本自己也有一个真因级 bug**（2026-11-07 21:20 实测）：旧实现是「`script -q /dev/null` 起 `magpie tui` → **`sleep 2` 就判就绪**」⇒ **必然判失败**（TUI 要先跑插件目录拉取，几十秒才绑端口）⇒ 守护每 60s 重拉 ⇒ 实例总被中途杀掉 ⇒ **端口永远起不来** ⇒ ⇒ **这才是「脚本明明在位、网关却一直是死的」的真因（脚本在位 ≠ 起得来）**。
⇒ **已修（并在 dotfiles 提交）**：默认改用 **`magpie serve`**（不需要 PTY）· 拉起后**轮询等就绪**（`MAGPIE_READY_TIMEOUT`，默认 45s）· serve 没绑上再退到 tui · 存活判定仍用 **TCP `nc -z`**（IO 卡顿时 HTTP 会超时误判成「网关已死」）。
⚠ **实测（MBP，修后）**：**4 秒内 3425 就绪** · `/v1/models` → 200 · `/v1/messages` → 400 带业务错误 · **真实模型请求**（`model=auto/glm-5.3` → 实际路由到 `zcode/GLM-5.3`）返回正常 ⇒ ⇒ **claude 链路打通**。
⚠ **「让位」判据**：GUI 版 magpie 一出现（它也要绑 3425）⇒ 无头实例要退出；⚠ **判「GUI 版在不在」不能只用 pgrep** —— **无头实例的命令行同样以 magpie 二进制开头**（`... /MacOS/magpie serve`）⇒ 必须按参数区分。

### ⑤ 验收（21:15–21:17）

- 3425 有主：`magpie serve` PID 19593 监听 `*:3425` ⇒ `/v1/models` → **200** · `/` → **200** · `/v1/messages` → **400 带业务错误**（说明接口在应答，不是拒绝连接）；
- **端到端真实请求**（用该机 `~/.claude/settings.json` 里的 token，请求 `model=auto/glm-5.3`）⇒ **拿到真实模型响应**（`"model":"zcode/GLM-5.3"` · `usage.input_tokens=19`）⇒ ⇒ **claude 链路打通**；
- **自愈演练**：把 `magpie serve` 与它的守护一起杀掉 ⇒ 3425 无人监听 ⇒ **mini 侧看护下一轮即拉起**（新 PID 23851 · `/v1/models` → 200）⇒ ⇒ **闭环**；
- ⚠ **21:20–21:25 收敛到 dotfiles 事实源后复验**：由 dotfiles 的 `magpie-gateway-supervise.sh`（脱离式守护循环）持有 3425 ⇒ `/v1/models` → 200 ⇒ **真实请求（`auto/glm-5.3` → `zcode/GLM-5.3`）再次成功** ⇒ ⇒ **本仓看护只负责「把 dotfiles 的守护拉起来」，不再自造实现**。

### ⑥ 这一波的连带结论

1. ⚠ **「ECONNREFUSED」先查本机端口，再谈墙** —— 本次误判风险很高（错误文案自己就写着 "a firewall or proxy may be blocking it"）。
2. ⚠ **同一个「无图形会话」根因，一口气打掉三样东西**：代理 7890（Tailscale 隧道）· magpie 网关 3425（claude）· Respire supervisor（记忆链路）⇒ ⇒ **凡是靠 Aqua 域 LaunchAgent 起的服务，都得准备无头替代**。
3. ⚠ **看护现在是三职责**：代理 · magpie 网关 · supervisor；每样各判「端口有没有人监听」，各有独立状态文件（共用会互相顶掉 ⇒ 每轮都判成「变了」⇒ 刷屏）。

## 2026-11-07 21:30–22:00 增量：机器节点对账 —— ssh 配置 / iTerm2 profile / dotfile 三条线

### ① 对账口径

| 数据源 | 数量 | 说明 |
|---|---|---|
| SSOT `fleet-ops/inventory/hosts.toml` | **29 台**（名字宇宙 47） | 唯一事实源 |
| mini 实际可解析的 ssh 别名 | 65 | `~/.ssh/config` + `Include` 的生成物 |
| MBP 实际可解析的 ssh 别名 | 65 | 同上 |
| dotfiles `sharedconf/ClashConfig/fleet.yaml` | **16 台** | iTerm2 profile 的事实源（⚠ **与 hosts.toml 是两套**，别混） |

⚠ 对账前先说清：**SSOT 与 fleet.yaml 是两份不同的清单**（前者管运维与 ssh，后者管 iTerm2 呈现）⇒ 本轮分别对账。

### ② ⚠⚠⚥ 最值钱的一条：`Include` 落在 Host 块里 ⇒ 整段**静默失效**

- **现象**：MBP 上 `ssh -G mbp-master` 解析不出地址（= 别名本身），而同一份生成文件**单独**用 `-F` 解析完全正常。
- **根因**：MBP 的 `~/.ssh/config` 把 `Include ~/Project/fleet-ops/generated/ssh_config.fleet` 放在**第 52 行、且落在 `Host tencent-sv` 块内部**（没有终止的 Host 行）⇒ ⇒ **整份 fleet ssh 配置在 MBP 上一直是哑的**（fleet 独有别名 `ai-infer-01` / `mac-studio` / `mbp-master` 全部解析不出来）。
- **受控实验（ssh 实测）**：`Include` 在 `Host` 块**内部** ⇒ 它自己的 Host 段**完全不生效**（`zzz-a` → 不解析）；放**顶层** ⇒ 生效（`zzz-a` → 1.1.1.1）。
- **修法**：Include 移到文件**最前面**（第一个 Host 块之前）—— mini 本来就在第 2 行 ⇒ **两机语义一致**。
- ⚠ **代价**：生成优先 ⇒ 同名别名的**地址**由清单决定（`embp2014` 从手写的旧家网段 192.168.31.195 改成 tailnet 100.65.44.118 ⇒ **这是改进**）；但同名别名的**手写参数**（User/Port/ProxyJump）会被生成段盖掉 ⇒ **需要特殊参数就别在清单里登记同名**。
- ⚠ **诊断口诀**：`ssh -v -G <别名> | grep 'Reading configuration data'` 看有没有读到生成文件 ⇒ **读到 ≠ 生效**；再看 `ssh -G <别名> | grep hostname` 是不是还是别名本身（是 ⇒ 那段没生效）。

### ③ ⚠ MBP 的 git 到 github 不通 ⇒ 改走「从 mini 取 git 对象」

- 实测：`git fetch` **超时**（rc=124）；但 `curl https://github.com` 能通 ⇒ ⇒ **不是网络不通，是 git 协议层被卡**。
- 顺带挖出：MBP 的 git 全局配了 `http.https://github.com.proxy = http://127.0.0.1:7890`，而**那条代理到 github 是不通的**（走代理 `000` / 直连 `200`）⇒ ⇒ **留着它 = 本机所有 git 拉取必然失败** ⇒ 已清（dotfiles 的 `dot/hosts/macbook-pro-brew/gitconfig` 也同步去掉了）。
- **可用替代路径**（实测可行）：`git fetch ssh://mini/Users/xiamingxing/<repo> main` + `git merge --ff-only FETCH_HEAD` ⇒ 走 Tailscale 传 git 对象，**不经 github** ⇒ fleet-ops / dotfiles 都是这么同步的。

### ④ iTerm2 车队 profile：与 fleet.yaml 对齐

- 漂移（生成器自检直接报）：清单有而 NAMES 缺 `[studio-home, unit-studio, compute-i9]`；NAMES 有而清单缺 `[gcp]`。
- 修：NAMES 补三台、去 `gcp`（实例 34.58.87.36 **端口实测不通** ⇒ 确已下线；mini 的 ssh config 里那个 `gcp` 别名也一并清掉）；`labelFor` 加「单位」域分支（此前一律显示成 `VPS`）。
- ⚠ **两机各自生成**（各自的 `ssh -G` 决定「走不走代理」的徽标）⇒ **不用互拷**，各生成各的 ⇒ `--check` 语义一致即可。

### ⑤ dotfile 收敛：两机本来就分叉了

- MBP 的 dotfiles 检出**更新**（`fleet.yaml` 多了 `tencent-light-01` · NAMES 也已按同方向改过 · 旧 swiftbar 插件已退役 · MBP gitconfig 里的失效代理已去）⇒ **mini 那份是旧的**。
- 收敛路径：MBP 侧提交 ⇒ **mini 从 MBP 取 git 对象合并**（方向是 MBP → mini，与「mini 为中枢」的直觉相反，⚠ **因为这次是 MBP 更新**）⇒ 冲突只在 iTerm2 的 NAMES 表 ⇒ 解成**并集 + 事实化显示名** ⇒ 推送 origin ⇒ MBP 再从 mini 取一次 ⇒ **两机同一提交 `b34f7aa`**。
- ⚠ **显示名订正**：`studio-home` 原拟叫「家Studio」⇒ ⚠ **它 2026-11-07 已从家庭搬到单位** ⇒ 改成 `Studio(单位·103)`；`unit-studio` → `Studio(单位·112)`（按 LAN 尾号区分，避免「家/单位」两个名字分不出哪台）。

### ⑥ 验收

| 项 | 结果 |
|---|---|
| 两机 ssh 别名解析 | **65 个别名 · 0 不一致**（改动前：mini 52 / MBP 64，且 MBP 的 fleet 段整体失效） |
| SSOT 对账 | 补 10 个缺失别名 + 标注 3 处命名误导（`studio-02` 系列实指 studio-01 · `embp2014` 旧家网段 · `mbp-backup` 实指 embp2014） |
| fleet-ops | `make gen` 生成 4 个文件（含**新增的 `generated/INVENTORY.md` 可读清单**）· `make test` ⇒ Ran 90 tests OK |
| iTerm2 | 两机各自生成 · 17 个 Profile · `--check` 语义一致 |
| dotfiles | 两机同一提交 `b34f7aa` · 生成器自带测试 12 pass / 0 fail |
| MBP 的 claude | `/v1/models` → 200 · **真实模型请求成功**（`auto/glm-5.3` → `zcode/GLM-5.3`） |

## 2026-11-07 22:00–22:20 增量：清单汇总的入口补齐（本仓 PR #220）

上一段把「节点对账」做完之后，还差最后一环：**汇总结果有没有一个「能被人找到」的入口**。三机对账的产出都在 fleet-ops（`generated/INVENTORY.md`），但**本仓 AGENTS.md 没指过去** ⇒ ⇒ **做了但找不到 = 没做**。

| 动作 | 落在哪 | 状态 |
|---|---|---|
| fleet-ops README 加「看全部机器清单(可读版)」入口 | `~/Project/fleet-ops/README.md` | ✅ `f7e40b6`（已推 origin） |
| fleet-ops 基线文档补两条实测条目 | `~/Project/fleet-ops/docs/MACOS-BASELINE.md` | ✅ `f7e40b6`（已推 origin） |
| 本仓 AGENTS.md 指向该清单 + 契约表登记该路径 | `~/Project/work-agent/AGENTS.md` | ✅ PR #220 |
| 两机 fleet-ops 对齐到同一提交 | `f7e40b6` | ✅ mini = MBP（MBP 走 `ssh://mini/…` 取对象，实测可行） |

⚠⚠⚥ **顺带订正了三个「文档比现实旧」的地方**（都是**快照过期**，不是新故障）：

1. ⚠ **「共 22 台主机」→ 29 台** —— 溯源结果：22 是 **2026-10-25 的旧数**（SSOT 当时 22→23）⇒ 此后清单随「bot 群纳管 / unit-studio 更名 / `tencent-light-01` 纳管」等**自然长到 29** ⇒ ⇒ ⚠ **注意：是清单自己长出来的，不是本轮对账加的**（本轮对账**台数 29→29 未变**，只补了别名与可达方式）。
2. ⚠ **采集覆盖 27 台（不是 29）** —— ⚠ **`lab-gw-01`「设计中」与 `muse`「未纳管」不在采集范围** ⇒ ⇒ **不可达 ≠ 不存在**（四态不许折）。⚠ **2026-11-07 21:57 实测**：**25 up / 1 down（`embp2014` ⇒ ssh 100.65.44.118:22 超时）/ 1 skipped（`y7000p` ⇒ windows/optional）**。
3. ⚠ **「`control-01` 与 `infer-01` 磁盘 82–83% 已到 warn」已回落** —— ⚠ **21:57 实测 60% / 54%** ⇒ ⇒ **旧文那条报警已作废**，别再照着它排查。

⚠⚠⚥ **Include 规则已精确化（三机逐一核过，写进 fleet-ops 基线文档）**：

- **合法形态 ①**：直接放在文件最前面（mini：第 2 行）
- **合法形态 ②**：放在一个 `Match all` 块里、且该 `Match all` 在所有 `Host` 块之前（Studio：第 33–34 行）
- **非法形态**：落在某个具体 `Host <名字>` 块内部 ⇒ ⇒ **变成条件包含** ⇒ 它自己的 `Host` 段**完全不生效**（MBP 之前就踩在这 ⇒ **整份 fleet ssh 配置一直是哑的**）

⚠⚠⚥ **MBP 的 git→github 不通，也补进 fleet-ops 文档了**（因为**替代路径要靠 ssh 反连 mini ⇒ 依赖上面那条 Include 修复** ⇒ **两条坑是叠在一起的**）：`git fetch` rc=124 超时但 `curl` 首页 200 ⇒ **不是网络不通，是 git 协议这条路径不通** ⇒ 根因 = git 全局 github 代理指向已死的 `127.0.0.1:7890`（已清）⇒ 替代路径 = `git fetch ssh://mini/Users/xiamingxing/<repo> main` + `git merge --ff-only FETCH_HEAD`（**本轮实测可行**）⇒ ⇒ **push 方向**：MBP 的改动先在 MBP 提交 → mini 取对象合并 → 由 mini 推 origin。

## 未决项

1. ~~**MBP 外置盘仍需物理重插**~~ → **2026-11-07 15:0x 复核后改成「断电重插，两块都卡死」**：挂载确实做成了（`diskutil mount /dev/disk9s1` ⇒ **`/Volumes/Model` 挂上了**，1.9Ti · 67% 已用），⚠ **但挂上 ≠ 可用** —— `ls` 挂死、`dd` 读第一个 4KB 块就 **`Interrupted system call`**、`fsck_apfs -l -n` 连容器裸设备都打不开 ⇒ ⇒ **设备级 I/O 卡死**；⚠ **USB 那块（`/Volumes/MODEL-STORE`）同样卡死** ⇒ **两块 2TB SSD 都废了**。`diskutil eject` 两块都报 ejected 但设备仍留在 IOKit ⇒ **软件层救不了，必须物理断电**。⇒ 物理三步与后续验证写在 **USER-ACTIONS `#142`**。
   > ⚠⚠⚥ **2026-11-07 15:20–16:00 再订正（证据更全，见上方 RCA 段）**：上面这段的判定**被推翻** ——
   > ① 「`dd` 报 EINTR ⇒ 设备级 I/O 死」这个推论**证伪**：**同一个探针打到健康内盘上也报 EINTR**（尺子坏了）；
   > ② 真正症状是**卡在 `open()`**（`sample` 栈：2393/2393 帧全在 `__open_nocancel`），而 **`stat`/`statvfs` 秒回** ⇒ **文件系统结构是好的**；
   > ③ **不只是这两块盘**：连 8.3MB 的 USB 显示适配器小盘也挂死，而内盘与磁盘映像正常 ⇒ **是「物理外置介质这一层」的统一故障**；
   > ④ 介质健康度**没有坏道证据**（SMART Verified + macOS 自跑的 `fsck_apfs` 结果 Success）。
   > ⇒ ⇒ **处置顺序改为：先重启 MBP → 复验 → 仍卡才物理拔插 → 再不行才谈坏道**（详见上方 RCA 段与 USER-ACTIONS `#142`）。
   > ⚠⚠⚥⚠⚥ **2026-11-07 20:22–20:52 最终订正（见上方两段增量）**：本条**已关闭** —— ① 整机断电复位（`fdesetup authrestart`，无人值守）**已修好外置介质**（20:29 与 20:47 两次复验全 OK）；② 物理拔插**已退为「复发时的备用手段」**，照做页在 `docs/2026-11-07-MBP-EXTERNAL-RESET-RUNBOOK.md`；③ 「重启不可执行」这个前提也已被 `authrestart` 打破（不必人到键盘前敲 FileVault 密码）。
   > ⚠⚠⚥⚠⚥⚠⚥ **2026-11-07 19:00–19:25 再订正（见上方「19:00–19:25 增量」段）**：上面那条处置顺序**也已被推翻** ——
   > ① **「先重启」不可执行**（不是不建议）：MBP 不在用户身边 + **无 MDM escrow key** ⇒ **重启 = 永久失联**（FileVault pre-boot 解锁界面 ⇒ 系统起不来）；
   > ② **替代方案「睡眠/唤醒」已实测证伪**：**真挂起 77 秒**后 `/Volumes/Model`、`/Volumes/MODEL-STORE`、`/Volumes/Model/LMStudio` **仍然 `open()` 挂死**（设备号没变 ⇒ 外置设备根本没被重新枚举）；
   > ③ **同轮排除**：全新挂载点仍挂死、`diskutil eject` 无效、用户态无可重启的 USB 块设备守护进程。
   > ⇒ ⇒ **处置顺序第 3 版：物理拔插（唯一有效手段）→ 复验 → 整机断电重启（需人到场敲 FileVault 密码）→ 再不行才谈坏道**；⚠ **另有一条不需要任何人到场的绕过路**：把权重从 mini 的 `/Volumes/Lex` 复制到 MBP 内盘并改指软链（**可救回 9/10 个模型**）。
2. **Respire 空间档案留在内盘**，不再迁回外置盘：该卷只有几百 KB 数据，却让一次桥接芯片挂死造成 8 小时记忆中断；外置盘在 MBP 上只当大文件/模型仓用。
3. ~~`~/.local/bin/clash-speed` 包装脚本缺失~~ —— **2026-11-07 已按用户裁决落地**（补软链 → dry-run「无变化」→ 放手）。
   ⚠ 连带修掉 `clashctl` 软链缺失（它在 `notify()` 里被调，缺失会让脚本在写状态之前崩 ⇒ 判定窗口被吃掉）。
   详见上方「2026-11-07 14:25–14:35 增量」。
4. ⚠ **MBP 的 `rsrs runtime status` 在无图形会话时不可用**（该命令必然要查 gui 域 ⇒ 实测报 `launchctl current-user operation failed (exit 125)`），属系统限制；图形登录后自动恢复。
   ⚠⚠⚥ **2026-11-07 20:52 口径细化（不许折）**：headless 下判定记忆链路要**分三层** —— ① **常驻 runtime 在不在**（`rsrs --runtime-internal` + `--core-worker-internal` ⇒ supervisor 用凭据文件注入口令启动 ⇒ **不依赖图形会话** ✅）；② **CLI 级探针通不通**（⚠ **登录钥匙串在无图形会话时是锁着的** ⇒ `rsrs` 取不到本地会话密钥 ⇒ 一律报 `need RSRS_PASS (master password)` ⇒ ⇒ **【读不到】≠【链路坏了】**）；③ **探针已改成三分态如实报告**（仓内复验脚本第 7 节）。
5. `~/Workspace` 的两个 clone 都**没有 push**；要不要推 origin 需要先与 origin/main 整合，等用户定。
6. 插件的两处上游缺陷无法提 PR（该包不在公共 npm 仓库，`npm view` 404），留档 + 重放脚本是当前唯一可靠手段。
7. **MBP 的 `crontab` 写入损坏**（机器级）：`/usr/lib/cron/{tmp,tabs}` 权限与时间戳与 `/usr/lib/cron` 其余部分不同步，
   修它要 root 而该机无免密 sudo ⇒ **本轮只绕开（改走 launchd）、未修**。
   ⚠ 后果：**该机装不进任何新 cron 条目** ⇒ 今后新增周期作业一律走 launchd。
8. ~~**MBP 重启后若无图形登录，supervisor 不会被拉起**~~ —— **2026-11-07 已按用户裁决落地**：
   ① 图形登录后自愈（launchd 自动装载 `~/Library/LaunchAgents/` 里的作业）；
   ② **mini 侧每 5 分钟 SSH 过去兜底**（mini `sleep=0` 从不睡眠）—— 脚本 `scripts/respire_mbp_supervisor_watchdog.sh`，
   实测 `kill -9` 后 **4.2 秒拉回**、runtime 全程未断。
   ⚠ 三层兜底的分工：gui 域 LaunchAgent（图形会话内）→ mini 侧看护（跨会话/跨重启）→ 手工 SSH（最后手段）。

## 需要物理操作的事项

1. **MBP 两块外置 2TB SSD 都要断电重插**（2026-11-07 实测）：盘**是插着的**（`/dev/disk4` RTL9210B-CG USB · `/dev/disk8` Lexar NM1090 PRO PCIe，**两块都在枚举里**）⇒ ⇒ **挂载做得到、但设备级 I/O 卡死**（读第一个块就 EINTR）⇒ ⇒ **不是「挂一下」的事，是「断电复位」的事**：① 拔插 RTL9210B-CG 那个 USB 扩展坞（断电复位桥接芯片）；② PCIe Lexar 那块拔插 Thunderbolt/PCIe 线，**不重新枚举就重启 MBP**；③ 回来我接着做 `diskutil mount` → `ls` → 验 11 条 oMLX 软链 → 必要时 `sudo fsck_apfs -l -n`。
   > ⚠⚠⚥ **2026-11-07 15:20–16:00 订正**：本条的「设备级 I/O 卡死 ⇒ 必须断电」**已被推翻**（依据见上方 RCA 段：那个 EINTR 在健康内盘上同样出现 ⇒ 尺子坏了；`stat`/`statvfs` 秒回 ⇒ 文件系统结构是好的；连 8.3MB 的 USB 显示适配器小盘也卡 ⇒ 是外置介质这一层的统一故障；SMART Verified + fsck Success ⇒ 无坏道证据）。
   > ⇒ ⇒ **物理断电重插退到第二步**：**先重启 MBP**（重新枚举 PCIe/USB、重建这条僵住的通路）→ 复验 → **仍卡才**拔插扩展坞供电与 TB/PCIe 线 → **再不行**才谈坏道。
   > ⚠⚠⚥⚠⚥⚠⚥ **2026-11-07 19:00–19:25 再订正（见上方「19:00–19:25 增量」段）**：本条现在是**唯一有效的复位手段**，且**比「整机断电重启」更安全** ——
   > - ⚠ **「先重启」已出局**（不可执行：不在人身边 + 无 escrow key ⇒ **永久失联**）；⚠ **「睡眠/唤醒」已实测证伪**（真睡 77 秒也不恢复）。
   > - ⇒ ⇒ **请只做物理拔插**：① 拔插 **RTL9210B-CG** 那个 USB 扩展坞的电源/线缆（复位桥接芯片）；② **PCIe Lexar 那块**拔插 Thunderbolt/PCIe 线。
   > - ⚠ **这两步不需要重启、不需要解锁 FileVault、连接不断** ⇒ ⇒ **比整机断电重启好**（后者要有人在键盘上敲密码，否则机器失联）。
   > - ③ 回来告诉我一声，我跑 `scripts/respire_mbp_external_volume_recheck.sh` 自动复验；④ **仍卡才谈坏道**（`sudo fsck_apfs -l -n`，且必须区分「卡死」与「坏道」）。
   > ⚠⚠⚥ **2026-11-07 20:22–20:52：本条已退场** —— 外置介质**已修复**（断电复位生效，无需任何物理操作）⇒ ⇒ **物理拔插只在「复发时」才是备用手段**，照做页保留在 `docs/2026-11-07-MBP-EXTERNAL-RESET-RUNBOOK.md`。
3. ⚠ **仅剩一个可选的用户动作（不是物理操作，也不阻塞任何自动运维）**：**在 MBP 图形界面登录一次**（Screen Sharing 连 `vnc://localhost:5901`，端口转发 `ssh -N -f -L 5901:192.168.77.100:5900 studio-01`）—— 目的只剩【加载用户级 LaunchAgent】与【让 ClashX GUI 接管代理】；⚠ **不再是为了 Tailscale**（20:37 起代理已能无头接管 ⇒ Tailscale 已回来 ⇒ 看护已恢复）。
2. ⚠ **本轮把两个挂死的卷都卸载了**（`/Volumes` 现在只剩 `ThinkRail` 与 `USBDISPLAY`）⇒ ⇒ **不留悬着读的挂载点** ⇒ ⇒ **不会有进程卡在 `open()` 上**（那正是 11-06 那次 8 小时 Respire 记忆中断的根因）。⚠ 设备号会漂（`disk4`/`disk8` 是本次枚举顺序）⇒ **判身份按物理盘型号**，别按设备号。⚠ **密码**：挂载**不需要**密码；只有 `fsck`/裸设备读写需要 root ⇒ 那种请在 MBP 的终端里自己跑（sudo 票据按 tty 计）。

## 复现命令

```bash
# MBP：脱离式守护与记忆链路
ssh mbp 'zsh -lc "rsrs sync --json; rsrs list --json; rsrs recall \"同步探针\" --json"'
ssh mbp 'ps -eo pid,ppid,etime,command | grep -E "[r]espire-supervisor|[r]srs runtime run"'
ssh mbp 'tail -5 ~/Library/Logs/respire-supervisor.log'

# mini：owner 端与插件链路
export no_proxy="localhost,127.0.0.1,0.0.0.0,::1,*.local,.ts.net"
rsrs sync --json && rsrs runtime status --json

# 服务端
ssh root@compute-i9-01 'docker ps --format "{{.Names}} {{.Status}}" | grep respire; curl -s http://127.0.0.1:8787/ready'
```
