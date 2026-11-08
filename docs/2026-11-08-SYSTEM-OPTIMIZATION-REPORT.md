# 2026-11-08 系统深度体检与优化报告

> 范围：**mini（Mac mini，本机）+ MBP（办公室那台）+ 三个仓**（`work-agent` / `fleet-ops` / `dotfiles`，
> 另含 `local-ops` 作为 plist 与本地脚本的真源）。
> 方法：只读取证（系统层实测 + 两份独立只读审计）⇒ 与用户锁定范围与授权边界 ⇒ 分批落地 ⇒ 逐批跑门禁。
> 纪律：**四态不许折**（不可达 ≠ 不存在 / 读不到 ≠ 坏了 / 读到 ≠ 生效 / 脚本在位 ≠ 起得来）；
> **事实源唯一**；改动一律留回滚方式。

---

## 一、处置总览

| # | 问题 | 严重度 | 处置 | 结果 |
|---|---|---|---|---|
| 1 | mini crontab 有 5 条**完全重复**的条目（每次跑两遍） | 高 | 去重（全量备份 `~/.local/state/crontab-backup-20261108T074750.txt`） | ✅ 52 → 47 条，重复 0 |
| 2 | `com.local.zg-server` 指向 zg 0.3.0 已废弃的 `zg server run` ⇒ 每 10 秒崩溃一次 | 高 | plist 改 `zg --server run --mcp-toolset agent` + 换掉旧协议 daemon | ✅ `state=running`，`zg --server status --check-ready` rc=0 |
| 3 | `zvec_grep` MCP 客户端配置同样用旧语法 ⇒ CONNECTION_CLOSED | 高 | `~/.claude.json` 改 `["--server","--stdio"]` | ✅ `claude mcp list` ⇒ **✔ Connected** |
| 4 | mini `com.local.decision-svc` 崩溃循环（预加载的模型不在本机缓存） | 高 | **停用**（模型 647M 只在 MBP；mini 无份 ⇒ 修不动） | ✅ 停用 + 13MB 日志归档为 220K |
| 5 | MBP `decision-svc` 2026-11-07 重启后没起来（CLI `E200 Daemon unavailable`） | 高 | 脱离式守护脚本（该机 launchd 三条路径全不可用） | ✅ `/health` 200 · **真实推理成功**（选中「选项B」0.7675 / 1.25s） |
| 6 | MBP `com.omlxc.daemon` 同样没起来（`omlx` CLI E200） | 高 | 脱离式拉起 | ✅ `omlx status` ⇒ **HEALTHY** |
| 7 | `~/.local/log/` **全目录无轮转** ⇒ 崩溃循环作业把日志写爆 | 高 | fleet-ops `config/logs.toml` 补两机声明 + 实跑轮转 + MBP 装每日轮转 cron | ✅ mini **35M→17M** · MBP **277M→31M** |
| 8 | MBP 的 `com.fleetops.logrotate` LaunchAgent **根本没装载** ⇒ 每日轮转从不发生 | 高 | 改用 cron（对齐 03:40）承载 | ✅ 已装并验证 rc=0 |
| 9 | `com.local.magpie-webdav` 崩溃循环：**8090 被一个 launchd 已卸载但进程未退的孤儿占着**，且该孤儿**不响应** | 中 | 杀掉孤儿；launchd 仍不接管 ⇒ 作业卸载 + 脱离式实例 | ✅ `PROPFIND → 401`（鉴权正常应答；此前 000） |
| 10 | mini `brew bundle check` 红：ruff / ast-grep **真缺**（非过期） | 中 | 安装 + link + 升级 fd/fzf/libtiff/webp | ✅ `make brew-check` **rc=0** |
| 11 | fleet-ops `studio-01` notes 把「ping 丢包」写成「TS 不通」 | 高 | 改为可复核观测记录（ICMP / TCP / SSH 三层并列） | ✅ PR #1 |
| 12 | `studio-lan` 兜底别名只活在 MBP 手写 ssh config（事实源被破坏） | 高 | 新增 `lan_alias` 字段 + 生成器出独立 Host 块 | ✅ 两机 `ssh -G studio-lan` → 同一地址 |
| 13 | dotfiles 3 个 gitlink **无 `.gitmodules`** ⇒ `git submodule status` fatal | 中 | web-access 补真 `.gitmodules`；另两个悬空 gitlink 降级为不跟踪 | ✅ `git submodule status` 正常 |
| 14 | dotfiles 仓根 `bun test` 名不副实（穿符号链接跑仓外技能库） | 中 | 新增 `package.json` 门禁 `bun test bin/` + SYNC-MATRIX 写清 | ✅ 12 pass / 0 fail / 0.18s（对比 245s / 637 fail） |
| 15 | iTerm2 部署目录混着事故留档 | 低 | 留档移入仓，部署目录只留 `ssh-fleet.json` | ✅ |
| 16 | work-agent 入口层陈旧（README 网络地图 / NEXT-PLAN 状态相反 / 三处断链 / STATE.md 停更 / 20 条僵尸计划） | 高+中 | 指针化 + 订正 + 收口判定 | ✅ 分支 `chore/system-audit-20261108` |
| 17 | `sched_health_check.py` 查不出 crontab 重复 | 中 | 增 `cron_duplicate_lines()` + 7 项单元测试 + 接进 CI 工作流 | ✅ |
| 18 | 陈旧远端跟踪分支 35 → 15；prunable worktree | 低 | `git fetch --prune` + `git worktree prune` | ✅ |
| 19 | 两个 `*.plist.pre-local-ops` 遗留文件躺在 LaunchAgents 目录 | 低 | 移出到 `~/.local/state/launchagents-legacy-backup-20261108/` | ✅ |
| 20 | dotfiles 仓内 **34 条符号链接全是仓外绝对路径**（`/Users/<用户名>/…`）⇒ 换用户名/换家目录/换机静默断链；且两机技能库安装面不同 ⇒ 仓库自带 **3 条悬空链接**（mini 缺 `Browser`，MBP 缺 `Media`/`Utilities`） | 中 | ① 34 条目标一律改**相对路径**（改写前后逐条比对解析结果零变化）② 新增事实源 `state/symlink-farm.json`（`target`/`kind`/`present_on`）③ 新增门禁 `bin/symlink-farm.test.ts`（五条契约：索引↔清单一一对应、target 与 blob 逐字一致、目标必须相对、`present_on` 只能登记已声明机器、**现场实测 ⇔ 声明一致**） | ✅ dotfiles `fdf4313` · 门禁 12 → **17 pass** · 两机同提交、门禁双机全绿 |
| 21 | **MBP 的 git 访问 GitHub 从来没成功过**：`ls-remote` 能通但 `fetch` 报 `Error in the HTTP2 framing layer` ⇒ 每次失败的 fetch 还会把 `origin/main` 弄丢（悬空 symref 拖垮 ref 更新）；SSH 22 端口也被链路拦 | 高 | MBP gitconfig 补 `http.version = HTTP/1.1`（与 mini 对齐，进 dotfiles 真源）+ `local-ops`/`dotfiles` origin 由 `git@github.com:` 改 `https://` | ✅ MBP 四仓 `origin/main` 与 HEAD 全部一致；**连续两次 fetch 后 ref 不再消失**（幂等）；MBP 不再依赖「从 mini 取对象」 |

---

## 二、四个「真因级」发现（本轮最有价值的部分）

### 2.1 zg 升版 ⇒ 旧子命令 ⇒ 崩溃循环 + MCP 断连（两处同源）

zg 升到 0.3.0 后管理命令加了 `--` 前缀。**两个地方还在用旧语法**：

- `~/local-ops/launchd/com.local.zg-server.plist` ⇒ `zg server run` ⇒ 每 10 秒启动一次就失败（`KeepAlive` + `ThrottleInterval=10`）⇒ 错误日志一夜涨到 4.7MB；
- `~/.claude.json` 的 `mcpServers.zvec_grep` ⇒ `zg server --stdio` ⇒ MCP 报 CONNECTION_CLOSED。

⚠ 叠加一层：**旧版本 daemon 无 `daemonProtocolVersion`** ⇒ 新客户端对话不了 ⇒ 报
`legacy zvec-grep daemon (PID …) has no daemonProtocolVersion … run \`zg --server on\` to replace it`
⇒ ⇒ **只改 plist 不够，还得让新 daemon 顶掉旧的**（本轮先 `kill` 旧的，再 `kickstart` 作业）。

### 2.2 decision-svc 的能力放错了机器

`com.local.decision-svc` 在两台机上各装了一份，但：

- 它只加载**内置盘 HF 缓存**里的权重（launchd/脱离进程读不了外接盘）；
- `aac6fef/laya-multilingual-mlx`（647M）**只在 MBP 的缓存里**；
- ⇒ mini 上的副本**每次启动都崩**（13MB 错误日志），而 MBP 上那份**根本没在跑**。

⚠ 佐证分工意图：`~/local-ops/config/menubar/parts/ai-stack.sh` 明写
「tts/asr/decide 是跨机分工的 **MBP 专属能力**，mini 永不部署」。

⇒ 处置：**mini 停用**（模型不在，修不动；plist 改名 `.disabled`，模型与 venv 原样保留，一行可恢复）
**＋ MBP 脱离式拉起**（该机 launchd 三条常规自启路径全部不可用 ⇒ 只能用脱离式循环，与 magpie 网关同型）。

### 2.3 MBP 的 launchd：不是「gui 域装不上」，是「SSH 会话根本不在能写作业的域里」

| 路径 | 实测结果 |
|---|---|
| `launchctl managername`（SSH 会话） | **`Background`** ⇒ 既没有 gui/501，也没有可写的 user/501 |
| `launchctl bootstrap user/501 <plist>` | **EIO（Input/output error）** |
| `launchctl load -w <plist>` | ⚠⚠⚥ **rc=0 但静默不注册**（连一行错误都没有；`launchctl list` 与两个域的 `print` 都查不到） |
| 已在跑的作业（如 respire-supervisor） | 进程在，但**两个域都查不到** ⇒ ⇒ **「查不到」≠「没在跑」**（四态） |

⇒ ⇒ 唯一可用路径是**脱离式进程**（本轮用它拉起 magpie 网关、decision-svc、omlxc 守护）。
⇒ ⇒ **那台机上新增周期作业优先用 cron**（见 2.4），**不要再绕道 launchd**。

### 2.4 MBP 的 crontab 写入**已恢复**（原 #138 的前提已不成立）

2026-11-07 记录的是「任何 `crontab <file>` 都报 `Interrupted system call`」。
**2026-11-08 复测：写入正常** —— ① 追加探针条目 rc=0；② 装上每日日志轮转条目 rc=0 且查得到；
③ 探针已撤销、原 62 条条数不变、关键作业逐条复核仍在位。

⇒ 最可能的原因：**2026-11-07 20:29 那次整机断电复位重建了 `/usr/lib/cron/tmp|tabs`**（此前 2026-11-05 17:33 新建的状态与系统其余部分不同步）。
⇒ ⇒ **#138 改为已解决**；⚠ **保留一条低优先级观察**：那个目录状态会不会再漂 ⇒ **是否复发只能等下次 MBP 重启后再测**（测不到就不是坏了）。

### 2.5 MBP 的 GitHub 访问：不是「网络通了但 gh 没装」，是**HTTP/2 协商炸了**

早前审计记的是「MBP→github 网络已通，gh 未装」。**这个判据是错的**：
`git ls-remote` 当时能通，但真 `git fetch` 一直报
`fatal: unable to access 'https://github.com/…': Error in the HTTP2 framing layer` ⇒
**MBP 上的 git 实际上从来没 fetch 成功过**（只有 `ls-remote` 这种轻量请求能过）。

⇒ ⇒ 副作用比「装个 gh」严重得多：**每次失败的 fetch 都会把 `refs/remotes/origin/main` 弄丢**
（`origin/HEAD` 是指向它的 symref，目标一旦不存在，ref 更新事务就失败并把旧值删掉）
⇒ ⇒ 表现是「`origin/main` 莫名消失 + 悬空 symref」，极易被误判成「仓库坏了」。

实测与处置：
1. `git -c http.version=HTTP/1.1 ls-remote` ⇒ **通** ⇒ 根因是 HTTP/2 协商，不是网络不通；
2. MBP 的 SSH 22 端口也被链路拦（`Connection closed by UNKNOWN port 65535`）⇒ `git@github.com:` 形式的 origin 同样不可用；
3. ⇒ **MBP 的 gitconfig 补 `http.version = HTTP/1.1`**（mini 侧本就有这一行 ⇒ 两机对齐；已进 dotfiles 真源 `dot/hosts/macbook-pro-brew/gitconfig`）；
4. ⇒ **MBP 的 `local-ops` / `dotfiles` origin 由 `git@github.com:` 改为 `https://`**（work-agent / fleet-ops 本来就是 HTTPS）；
5. ⇒ 修复后 **MBP 自己就能 fetch/pull GitHub**，不再依赖「从 mini 取对象」这条人工旁路；
6. ⇒ 复测**幂等**：连续两次 `git fetch origin --prune` 后 `origin/main` 不再消失（MBP 四个仓的 `origin/main` 现已全部与 HEAD 一致）。

⚠ 一条纪律：**「`ls-remote` 能通」不等于「fetch 能通」** —— 前者只取 ref 列表，后者要传输 packfile，链路问题才暴露。

---

## 三、没修 / 不能修的（须如实留档）

| 项 | 原因 | 现状 |
|---|---|---|
| MBP 的 `omlx` 配置列了本机不存在的后端端点 | `mbp-m5-max-128g-*` 指向 `127.0.0.1:18080`（无监听）；远端后端在 MBP 上无法授权 ⇒ 守护每轮探测都报 `LM Studio transport is unreachable`（~100KB/分钟） | **已用日志轮转兜住**（不再撑爆磁盘）；根因属拓扑配置，需另行定夺 |
| `com.local.magpie-webdav` 的 launchd 监管 | 该作业的 launchd job 状态卡死（bootout/bootstrap/enable/kickstart 都试过，仍不 spawn） | 服务 **UP**（脱离式实例，`PROPFIND → 401`）；⚠ **代价：崩溃/重启后不会自动回来**，需重拉 |
| MBP 的 work-agent 检出 | HEAD `7f3065e` 落后、且有 **63** 处未提交改动（另一条 claude 会话的在途工作区） | **按用户裁决：不碰，只在报告标注**。本轮只做了**不动工作区**的两件事：① 修复被误删的 `origin/main` 跟踪引用（此前一次失败 fetch 的 prune 把它删了，`origin/HEAD` 悬空）② 从 mini 取对象 ⇒ `origin/main` = `267bb89`，**HEAD 与工作区一律未动**。⚠ 远端 32 个变更文件中有 **7 个**与在途改动重叠（`AGENTS.md`/`.omo/STATE.md`/`docs/NEXT-PLAN.md`/`tasks/PROGRESS.md`/`tasks/USER-ACTIONS.md` 等）⇒ **必须由那会话先收口，再 ff** |
| dotfiles 的 `sharedconf/Skills-Common/web-access` 子模块工作树有本地改动 | `SKILL.md` 的技能描述被本地改写为「所有联网操作统一入口」；上游 `eze-is/web-access` **没有**这条改动（已核 `origin/main`），而做成子模块内的本地提交又会让 gitlink 指向上游不存在的 commit ⇒ 新机 clone 落空 | **有意脏**（非回归）：维持「上游 submodule + 本地工作树补丁」现状，已在 `docs/SYNC-MATRIX.md` v1.13 留档 |
| `muse` 的真实地址 | `100.90.203.0` 主机位全 0（疑网段地址） | 需在 tailnet 控制面确认；清单里已标「地址形态待核」 |
| `studio-home-lan` 兜底别名 | 仍在 MBP 手写 ssh config 里 | `studio-lan` 已进 SSOT；**这一条**要么一并登记、要么在 MBP 单删 |
| 远端 14 个未合并分支 | 疑为其他会话的活工作 | **不删**（未合并 ⇒ 可能是活工作） |

---

## 四、门禁与验收

**work-agent**：`project_check` PASSED(61) · `reports_catalog --check` PASS(138) · 契约测试 14/14 OK ·
全量 unittest **Ran 4213 tests OK (skipped=7)**（本批改动后复跑；⚠ 首轮曾红 2 项，见下）。

⚠⚠⚥ **一处我自己的失误，如实记录**：我给 `sched_health_check.py` 的新函数补合同测试时，
**第一版测试直接调了 `main()`，而生产路径在命中问题时会调 `scripts/push_alert.sh` ⇒ 真往手机推 Bark**
（`.secrets/push-url` 存在 ⇒ 推送会真的发出去）⇒ ⇒ **手机可能收到过几条「调度链重复条目告警」**。
⇒ **已修**：测试期间把 `shc.PUSH` 指向临时目录下的不存在路径（hermetic）⇒ **不再推、不碰真 crontab**。
⇒ **并已固化成一条合同测试**：`tests/test_no_outbound_push.py`（§5.176）—— 用 **AST 形状**钉两条：
① **任何测试文件都不许引用推送脚本路径**（本规则文件自身豁免，因为它必须写出被禁的名字）；
② **调「有推送出口的守卫」的 `main()` ⇒ 必须同时把 PUSH 指向不存在的路径**。
⇒ ⇒ 教训从「靠人记」变成「机器判」。
⇒ **教训**：**「测试里不写真实状态」不等于「测试里不产生外部副作用」** ⇒ ⇒ **凡是会外发/推送/落盘的分支，
合同测试必须先把出口指向不存在**（仓内原有 `test_state_dir_hermeticity.py` 守着「不许写真实状态目录」，
⚠ **但它只管状态目录，不管外发** ⇒ ⇒ 本次补上了外发这一维）。

**fleet-ops**：`make gen` 写入 4 个生成物 · `make check` 同步 · `make test` **Ran 93 tests OK**（原 90 + 新增 3）· `make lint` 无告警。

**dotfiles**：`bun test bin/` ⇒ **17 pass / 0 fail**（原 12 + 新增 5 条符号链接农场契约）· 两机同提交 `fdf4313` · 仓内绝对路径符号链接 **34 → 0**。

**local-ops**：`bash -n` 通过；MBP 部署副本 sha256 与仓内一致。

**运行时验收（两机）**：
- mini：crontab 47 条 / 重复 0 · zg 7999 有人监听且 `--check-ready` rc=0 · `zvec_grep` MCP ✔ Connected · 8090 有主且 401（⚠ 绑的是 **Tailscale 地址** `100.64.110.118:8090`，loopback 无监听 ⇒ 用 `127.0.0.1` 测会得到 `000`，那是地址问题不是服务问题）· `make brew-check` PASS · 看护三态全部 `primary(mbp)`（代理 7890 / 网关 3425 / supervisor 在）· `sched_health_check.py` rc=0（`crontab: 无重复条目`）
- MBP：8890 `/health` → `loaded: ["laya-multilingual"]` 且真实推理成功 · `omlxc status` HEALTHY · 7890/3425 有人监听 · Tailscale `Running` · 每日轮转 cron 已装 · **四仓 `origin/main` 与 HEAD 全部一致且 fetch 幂等**（HTTP/1.1 修复后自取，不再依赖 mini 旁路）

---

## 五、复查时该记住的七条

1. **崩溃循环作业的判据是「端口有没有人监听」，不是「有没有那个进程」** —— GUI 内核内嵌在 GUI 进程里，进程判据会失配。
2. **孤儿进程比崩溃循环更隐蔽**：launchd 已卸载而进程未退 ⇒ 端口被占 ⇒ 新实例永远绑不上 ⇒ 且那个孤儿本身可能已经**不响应**（本轮 8090 就是：占着端口但 `PROPFIND → 000`）。
3. **「装不进」有两种**：写不进去（crontab EINTR，可恢复）与**装进去但不生效**（launchd `load` rc=0 却静默不注册）—— 后者更危险，因为**它不报错**。
4. **日志无轮转是所有崩溃循环的放大器**：mbp 上一台守护 145MB/天，写在**没有任何轮转声明**的 `~/.local/log/` 里 ⇒ 先补轮转，再谈根因。
5. **合同测试的外发出口也要封**：仓内已有「不许写真实状态目录」的 hermeticity 约定，
   但**没有**「不许真推送」的约定 ⇒ ⇒ 我这次测试真推了 Bark ⇒ ⇒ **现已补上**：
   `tests/test_no_outbound_push.py`（§5.176）用 AST 形状钉住「不许引用推送脚本」与
   「调有推送出口的守卫必须封 PUSH」⇒ ⇒ **这条口径从此机器判，不再靠人记**。
6. **仓内的绝对路径符号链接是「换机静默断链」的种子**：它不会让 `git status` 变红，
   只在工具真去读的时候才发现链接没了 ⇒ ⇒ **链接目标要相对**（可移植），
   且**「哪台机器装了什么」必须写成声明并与现场对账**（本轮：清单 `state/symlink-farm.json`
   + 门禁 `bin/symlink-farm.test.ts`，现场与声明不符即红）⇒ ⇒ **别让「机器差异」藏在 git 里**。
7. **「`ls-remote` 能通」不等于「`fetch` 能通」**：前者只取 ref 列表，后者要传 packfile，
   链路的协议层问题（HTTP/2 协商）只会在后者暴露 ⇒ ⇒ 判据要用**真 fetch**。
   且 **fetch 失败会反噬 ref**（悬空 symref ⇒ `origin/main` 被删）⇒ ⇒ **排查 fetch 失败时，
   顺手确认 `origin/main` 还在**（本轮 MBP 四仓都中过招，现已幂等）。

---

## 六、第二轮（2026-11-08 下午）：端点/端口收口 · 配置三分离 · 凭据边界补洞

### 6.1 端点/端口：唯一真源落到 fleet-ops，本仓退为「语义层 + 指针」

**病**：端口此前散在 **5 处**（本仓 `config/ports.json` · fleet-ops `hosts.toml` · omlxc `config.toml` 的 `[[backends]]` · `omlx-smart-gateway.py` 的 endpoint pool · Clash `fleet.yaml`）⇒ 改一处必漏另一处 ⇒ 本轮现场又吃到一次：本表里 `mini:8000` / `mini:9222` / `mini:18080` / `nas:5000` **四条仍标 `active`**，而 2026-11-08 实测**本机已无监听 / 不可达**。

**处置**（用户 2026-11-08 拍板「fleet-ops `hosts.toml` = 唯一端点/端口真源」）：
- **fleet-ops**：`inventory/hosts.toml` 收进 2026-11-08 实测的端点；bind 白名单从「该机登记过的地址」扩到含**多 LAN 地址**（`lan_ips`），**其余校验一条不放宽**（IPv6 / id 重复 / 端口越界 / socket 冲突照旧拦）。
- **本仓**：`config/ports.json` 退成**语义层** —— 域归属 / `forward_to`（转发端口）/ 同名异服消歧 / 外部注册关系；末尾新增 `endpoint_ledger` **指针块**（真源路径 + 对账器 + 状态词表）。
- **漂移由机器判**：新增 `scripts/ports_ledger_reconcile_audit.py` ＋ `tests/test_ports_ledger_reconcile_audit.py`（11 项 hermetic 合同测试）——
  **红**＝真漂移/真冲突 · **黄**＝需人工裁决 · **绿**＝一致或已知历史登记 · **信息**＝台账有本表无（台账是事实全集、本表是语义子集 ⇒ 不判红）。
  ⚠ **它已登记进日读清单**（`daily_readings.AUDIT_REGISTRY`）⇒ **每天自动跑一次** ⇒ 漂移不必靠人记得。
  ⚠ 退出码按仓内体检惯例：**默认恒 0**、判定写在 payload（`verdict` = `aligned`/`drift`/`unjudgeable`），`--strict` 才「红了就退」；台账读不到 ⇒ payload 报 `unjudgeable`（**不可判**，不许折成「没漂移」）。
  ⚠ 台账补登后实测：**红 0 / 黄 0 / 绿 24 / 信息 27**（facts 层 39 条端点 vs 本表 24 条语义登记）。

### 6.2 四条过期登记的订正（机器判的第一次实战）

| 条目 | 2026-10-23 登记 | 2026-11-08 实测 | 处置 |
|---|---|---|---|
| `mini:8000` omlx | active | lsof 全表无 8000 | 改 `inactive`（保留登记作历史事实；复起后改回） |
| `mini:9222` chrome-remote-debugging | active | lsof 全表无 9222 | 改 `inactive` |
| `mini:18080` omlx-tunnel | active | mini 无监听（隧道未跑）；**MBP 的 18080 是原生 `omlx-smart-gateway`** | 改 `inactive` ＋ 写明**同端口异服异机**，按机器+服务名消歧 |
| `nas:5000` nas-admin-api | active | 同 LAN 的 mini 实测 80/443/5000/445/22 **全 closed** ＋ ping 100% 丢包 | 改 `unreachable`（**不可达 ≠ 不存在**，疑关机/离线） |

⚠ 顺带查明：`um870:8006` / `compute-i9-01:8080` / `unit-studio-01:3000` 从 mini 不可达，但**从 MBP（192.168.77.x 实验网内）实测全 OPEN** ⇒ **跨网不可达是拓扑常态，不是服务缺失**；`unit-studio-01` 的 `8001` 则相反 —— tailnet `100.124.50.75:8001` OPEN、LAN `.112:8001` closed ⇒ 只能走 tailnet。

### 6.3 Clash 配置：三分离收口

**SSOT 进 git（dotfiles）→ mini 发布到 WebDAV → 各机拉取生效 → iCloud 退为只写备份**（用户拍板）：
- cron：mini `09:05/21:05` 发布 · MBP `09:20/21:20` 拉取 · 两机 `09:30 / 09:40` iCloud 备份。
- 实测：mini 发布 3 场景**回读校验一致**；MBP 拉取后三场景 sha256 与发布面**逐条一致**（此前 mini/MBP/iCloud 三处漂移 rules）⇒ **单一真源成立**；两机备份面自检「无真凭据」通过。

### 6.4 凭据边界：自查出的一处真泄露（**我自己引入的**）

- `d37ff1f` 模板化 `ssot/servers/*/export.txt` 时，**6 个真 UUID 以明文进了 git**，且 5 处 `${…}",` 把 JSON 的**字段名一起吃掉**（`"privateKey"` / `"password"`）⇒ 文件成了**坏 JSON**。
- **根因**：lint 只扫 `ssot/` **顶层**的 `.yaml` ⇒ 子目录的 `.txt` 从没被看过 ⇒ **门禁是假绿**。
- 处置：真 UUID 全占位化 ＋ 字段名补回（5 段 JSON 现全部可解析）＋ 新增 2 个凭据键（真值收进两机 600 文件，共 12 键）＋ lint 改为**递归扫全类型文件**、按**值形态**判 UUID 并识别 JSON 形态凭据。
- 回归：新门禁喂旧文件 ⇒ **报 6 条错**（证明能拦住）；客户端生成物**逐字节不变**（三个场景 sha256 与改动前一致）。

## 七、复查时该记住的四条（补 §五）

8. **测活必须带 `curl --noproxy '*'`**：本机 7890 代理会把「连不上」答成 **502** ⇒ **假阳性**。本轮 nas 的「502」就是这么来的，加 `--noproxy` 后是 `000` ＋ 全端口 closed ＋ ping 全丢。
9. **不可达 ≠ 不存在，跨网不可达 ≠ 服务缺失**：单位实验网（192.168.77.0/24）里的端点从家庭网（192.168.31.0/24）必然不可达 ⇒ 判定必须**从网内那台机复测**（本轮 um870 / compute-i9-01 / unit-studio-01 三条都是这样被判回来的）。
10. **模板化必须连字段名一起占位**：整行正则替换 `"privateKey": "xxx",` ⇒ 只留下 `${KEY}",` ⇒ **字段名被吃掉、JSON 变坏** ⇒ 判据是**把占位替换成假值后 JSON 仍能解析**。
11. **门禁只扫顶层目录 = 假绿**：本次 `export.txt` 的真 UUID 一路溜进 git，根因就是 lint 没递归 ⇒ 门禁的**覆盖面**和它的**规则**同等重要。
12. **文档里的「条数」与实物耦合 ⇒ 改条数会假红**：本仓 `declared_count_audit` 会拿文档里写的「ports.json（N 条）」去对账 ⇒ 本轮**刻意保持 24 条**（只改状态与说明），把「事实增量」放进台账而非本表。

---

## 八、凭据轮换实录（2026-11-08 下午 · 用户裁决「轮换」而不是「洗历史」）

**泄露范围**：逐键回查 dotfiles 的 git 历史 ⇒ **12 个凭据键全部命中**（8 个客户端 uuid + 2 个服务端专用 uuid + SS2022 口令 + controller secret）⇒ 「已泄露」不是推测，是逐键核过的。
**GCP 已下线**（用户确认）⇒ GCP 三键与 SS2022 口令（实测只有 GCP 在用，其余服务器 `password` 字段皆为空）随之下线 ⇒ 只在本机换成新鲜随机值，不与任何在役服务端对齐。

**服务端 5 台**（按【旧值指纹】`sha256(旧值)[:12]` 匹配替换 ⇒ **旧明文不出那台机**）：

| 服务端 | 改了什么 | 落地结果 |
|---|---|---|
| `aly` 47.253.89.56 | vmess 443 的 client id ＋ reality 8444 的 client id 与私钥 | `xray` / `xray-reality` 均 active，443/8444 在听 |
| `bwg2` 74.211.101.240 | reality 8444 的 client id 与私钥（其 vmess 本就没在跑） | `xray-reality` active |
| `bwg3` 176.122.177.208 | vmess 8080/443 的 client id（两处共用同一值） | `xray` active |
| `tencent-sv` 43.173.115.36 | reality 8443 的 client id 与私钥 | `xray-reality` active |
| `hk-vm` 143.203.52.36 | reality 8444 的 client id 与私钥 | `xray` active |

- **reality 私钥在各自服务端本地 `xray x25519` 生成** ⇒ 私钥不出那台机、也不进任何上下文；只有**公钥**进客户端 SSOT（`nodes.yaml` 5 处）。
- 每台都：先备份 `config.json.bak-<ts>` → 改 → **校验 JSON 合法性** → 才重启 → 验 `is-active` 与端口 ⇒ **改坏就当没改**。
- 导出物料与真相对齐：`tencent-sv/export.txt` 原来挂的是 `TENCENT_SV_REALITY_UUID`（服务端根本没用它）⇒ 改为在役的 `${TENCENT_REALITY_UUID}`；该键退役。`gcp/export.txt` 标注已下线。

**客户端**：mini 重建 → 发布 WebDAV → MBP 拉取并重载（HTTP 204）⇒ 两机凭据文件 600、各 11 键。

**逐节点复测**（配置里每个节点一个 `17800+` 的 probe 口 ⇒ `curl -x 127.0.0.1:<probe_port>` 逐个打）：**两机结果逐条一致** ⇒ 8 通 / 6 不通；不通的分别是搬瓦工2（被墙，已 parked）、GCP（已下线）、猎豹（本地服务未起）⇒ **不是轮换打坏了**。

**我自己踩的四个坑（如实记录）**：

1. ⚠⚠⚥ **拿生产 API 做「试一下」，把运行配置覆盖成空**：我用 `PUT /configs` 带 `{"payload": "{\"mixed-port\":7890}"}` 试探内核行为 ⇒ **整份配置被替换**（proxies 0 / rules 0）⇒ mini 的代理一度空转。⇒ **教训：生产 API 不是试验田**；要验请求体形态，先备份、先用只读接口。
2. ⚠ **凭据有格式契约，不能照着长度猜**：SS2022 口令我生成成 32 个 hex 字符 ⇒ 内核报 `bad key length, required 32, got 24` ⇒ **整份配置拒收**（不是只坏那一个节点）。真值必须是 **base64(32 字节)**（44 字符标准 base64；从 git 历史里旧值的形态反推确认）。
3. ⚠ **API 密钥只在核心启动时生效**：`PUT /configs` 热重载**换不掉**它 ⇒ 轮换 controller secret 必须配一次**核心重启**（mini：停核心 → `open -a "ClashX Meta"` 重新拉起，核心 PID 变化、新密钥生效；MBP 同法，且它的核心由特权 helper 托管 ⇒ 走 app 重启通道）。⇒ **两机现已都用新密钥，旧密钥均 401**。
4. ⚠ **顺带修掉一处真缺陷**：`build.py` 的重载与运行时对账原来拿 settings 里的**占位符**当 bearer ⇒ 一直 401 ⇒ **这套对账从来没真正跑通过**（只报一句「对账异常(不阻断)」就放过）。改成从本机凭据取真值后，`build.py --deploy` 首次打出 **「运行时 规则119/节点20 = 产物 ✅ 对账通过」**。

**收尾**：12 个凭据的**旧值全部失效**（服务端 uuid 全换新；两机 API 对旧 secret 均 401）⇒ 泄露的是「曾经有效的历史值」，不再是「现行凭据」。各服务器 `/tmp` 里遗留的新私钥与指纹映射已删；`credentials.yaml` 与 `~/.config/clash.meta/secret` 均 600。git 历史**未洗**（用户裁决：轮换而非洗历史）。

## 九、复查时该记住的三条（补 §五 · §七）

13. **别拿生产 API 做试探**：`PUT /configs` 是「替换整份配置」，不是「试一下」⇒ 我一次探针就把 mini 的运行配置清空 ⇒ **先备份、先只读**。
14. **凭据有格式契约**：SS2022 必须 base64(32 字节) ⇒ 格式错 ⇒ **整份配置被拒**（不是只坏一个节点）⇒ 换值前先确认形态（从历史/在役配置反推）。
15. **API 密钥只在核心启动时生效**：热重载换不掉它 ⇒ 轮换 controller secret 必须配一次核心重启 ⇒ 且**过渡期**要能同时接受新旧两个密钥（否则定时拉取会 401）。
