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
- `launchctl load -w` 在此系统上不真正装载作业，只写 disabled map —— 用 `launchctl print user/<uid>` 查服务列表会误判为「已装载」（该命令输出里同时含 disabled map 段）。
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

## 未决项

1. **MBP 外置盘仍需物理重插**（见下节）；重插后先确认 `ls /Volumes/MODEL-STORE` 能列目录，再考虑是否需要 `diskutil unmountDisk force /dev/disk4` 清掉陈旧 mount。
2. **Respire 空间档案留在内盘**，不再迁回外置盘：该卷只有几百 KB 数据，却让一次桥接芯片挂死造成 8 小时记忆中断；外置盘在 MBP 上只当大文件/模型仓用。
3. `~/.local/bin/clash-speed` 包装脚本缺失，其 cron 行按原样保留但一直报错；补回包装脚本等于恢复"自动停用低带宽节点"的行为（会改节点配置并 deploy），需用户点头。
4. MBP 的 `rsrs runtime status` 在无图形会话时不可用（该命令必然要查 gui 域），属系统限制；图形登录后自动恢复。headless 下用 `rsrs doctor` + supervisor 日志代替。
5. `~/Workspace` 的两个 clone 都**没有 push**；要不要推 origin 需要先与 origin/main 整合，等用户定。
6. 插件的两处上游缺陷无法提 PR（该包不在公共 npm 仓库，`npm view` 404），留档 + 重放脚本是当前唯一可靠手段。

## 需要物理操作的事项

1. **MBP 外置盘需断电重插**：`/Volumes/MODEL-STORE` 所在 USB 桥接芯片已挂死，拔插该扩展坞（或该盘）让桥接芯片复位，再确认 `ls /Volumes/MODEL-STORE` 能正常列目录。挂死期间 APFS 写路径无效。
2. 重插后 macOS 可能仍挂着一个陈旧 mount，需要 `diskutil unmountDisk force /dev/disk4` 后再重新挂载；本轮未执行，因为该动作涉及未挂载数据。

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
