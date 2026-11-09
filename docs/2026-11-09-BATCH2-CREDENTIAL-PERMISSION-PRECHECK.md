# 2026-11-09 · 批次 2 前置清点：凭据与权限面（**全程只读** · T-A18 清单 + T-A14/T-A15/T-A16/T-A17 的前置读数）

⚠⚠⚥ **本册只做「清点」**（⚠ 对应 **T-A18：只清点不删** ⇒ ⇒ **天然可回退**）——
⚠ **一个凭据的值都没有回显**（⚠ 只报：存在性 · 权限 · 大小 · **指纹前缀** · 消费方）。

⚠ **纪律**（⚠ 与本仓一贯口径一致）：

- ⚠ **只报存在性 + 权限 + 大小/指纹** ⇒ ⇒ **永不回显值**；
- ⚠ 指纹用 **sha256 前 12 位**（⚠ 够用来判「是不是同一个文件」，⚠ **不足以还原**）；
- ⚠ **消费方的判定靠代码里的路径与文件名**（⚠ 不靠猜、不靠读值）；
- ⚠ **对两台 studio 的写动作：零**（⚠ 全程只读 SSH ＋ `stat`）。

---

## 1. `unit-studio-01` 的 `~/Project/work-agent/.secrets/`（T-A18 的正题）

⚠ **目录本身**：`.secrets/` ＝ `700` · 6 个文件 · **全部 `600`** ⇒ ⇒ **权限面没问题**，问题在**内容与归属**。

| 文件 | 大小 | 指纹(前12) | 与 mini 比 | 代码里的消费方 | 建议处置 |
|---|---|---|---|---|---|
| `pve-token` | 58 B | `fcf889f4b29e` | ⚠ **与 mini 逐字节相同** | `scripts/um870_monitor.sh`（读 `$BASE/.secrets/pve-token`，⚠ **在 mini 上跑**） | ⚠ **移除（单元机上的副本）** —— ⚠ 本机无消费者；⚠ 且该 token **早已 401 失效**（方案 §3.2 记着）⇒ **死凭据** |
| `worker-token-101` | 48 B | `c92316d5b4d3` | ⚠ **与 mini 逐字节相同** | `scripts/daily_jobs.sh` + `scripts/um870_monitor.sh`（⚠ **mini 上跑**；worker 101 ＝ 192.168.77.11） | ⚠ **移除（副本）** —— ⚠ 单元机**无 cron、无 launchd、无 work-agent 进程**（⚠ 实测）⇒ ⇒ 持有的是**在役凭据的副本** |
| `worker-token-102` | 48 B | `41b5d4e0b4b0` | ⚠ **与 mini 逐字节相同** | 同上（worker 102 ＝ 192.168.77.12） | ⚠ **移除（副本）** |
| `bot-passwords.txt` | 406 B | `87e1a58804fb` | ⚠ 单元机**独有** | ⚠ **四个仓里零代码消费者**（⚠ 只有 `tasks/BOT-06-07-08-INSTALL-STEPS.md` 等**散文**提到） | ⚠ **待裁决**：⚠ 散文提到 ⇒ ⇒ **可能是 bot 安装期的遗留**；⚠ 里面是 **5 台 bot 的口令**（⚠ 方案 §3.2 记着）⇒ ⇒ **建议：轮换 bot 口令后移除**（⚠ **轮换是写动作 ⇒ 需放行**） |
| `compute-i9-01-ops-password` | 23 B | `5123d2e3f4dd` | ⚠ 单元机**独有** | ⚠ **零代码消费者** | ⚠ **待裁决**：⚠ 台账里 `compute-i9-01` 的 `ssh_alias=compute-i9`（⚠ 用的可能是**密钥**）⇒ ⇒ **先确认 i9 仍不用口令登录，再移除** |
| `worker-token-109` | 82 B | `f2505712bf7b` | ⚠ 单元机**独有** | ⚠ **零消费者**（⚠ `um870_monitor.sh` 的 `WORKERS` 只有 `101`/`102`） | ⚠ **疑似陈旧**：⚠ `109` 撞的是 **compute-i9-01 的地址尾号**（192.168.77.109 / 100.99.19.109）⇒ ⇒ **不是 worker-109**（⚠ 台账里没有 worker-109）⇒ ⇒ **建议移除** |

⚠ **关键判定依据（⚠ 这三条是本册最有价值的部分）**：

1. ⚠ **单元机上没有任何消费者** —— 实测：`crontab -l` **空** · `~/Library/LaunchAgents/` **4 个且全与 work-agent 无关**（`ai.multica.daemon` / `com.t3tools.t3code.service` / `com.user.mihomo` / `com.user.splash-server`）· `pgrep work-agent|daily_jobs|um870_monitor` **零命中**；
2. ⚠ **三个文件是 mini 的逐字节副本**（⚠ 大小 + sha256 前 12 位都一致）⇒ ⇒ **不是"这台机自己签发的"** ⇒ ⇒ 是**搬过来的**；
3. ⚠ **没有任何同步脚本会把 `.secrets/` 同步过去**（⚠ 四个仓里 grep `.secrets` 的**同步类脚本零命中**；⚠ `scripts/reports_catalog.py` 明确**排除** `.secrets`）⇒ ⇒ **移除后不会自动长回来**。

⇒ ⇒ **T-A18 的清单结论**：⚠ **6 个文件里，3 个是「在役凭据的副本」（建议移除）、1 个是死凭据（建议移除）、2 个是「无消费者的单元机独有件」（建议先确认再移除）** ⇒ ⇒ **全部归「移除」，但其中 bot 口令与 i9 口令需要先确认/轮换** ⇒ ⇒ **⚠ 没有任何一个需要「保留在单元机」**。

⚠⚠⚥ **⚠ 但这不是执行授权**：⚠ **删除是写动作** ⇒ ⇒ 归 **T-A19** ⇒ ⇒ **须单独放行**；⚠ 本册只到「清单成文」为止。

---

## 2. 权限面（644 ⇒ 该紧的）

| 机器 | 路径 | 现权限 | 大小 | 判断 |
|---|---|---|---|---|
| unit-studio-01 | `~/.config/mihomo/config.yaml` | ⚠ **644** | 15,383 B | ⚠ **含 `secret:`** ⇒ ⇒ **须 600**（T-A17） |
| unit-studio-01 | `~/.config/code-server/config.yaml` | ⚠ **644** | 202 B | ⚠ 凭据面 ⇒ ⇒ **须 600**（T-A17） |
| studio-01 | `~/Library/Logs/WorkAgent/mlx.log` | 644 | 582,723 B | ⚠ 日志可读 ⇒ ⚠ 不含凭据 ⇒ **可不动**（⚠ 归 T-A26 轮转） |
| studio-01 | `~/Library/Logs/WorkAgent/mlx.error.log` | 644 | ⚠ **4,662,173 B** | ⚠ **同上**，⚠ 但它在涨（见 §4） |
| 两台 studio | `~/.omlx/settings.json` / `~/.omlx/admin_api_key` | **600** ✓ | 4,270 / 55 B | ✅ 不用动 |
| studio-01 | `~/.config/magpie/providers.json` / `settings.json` | **600** ✓ | 58,066 / 4,515 B | ✅ 不用动（⚠ 方案 §3.2 那条「magpie 明文 key」在这两台机上**权限是对的** ⇒ ⇒ 问题只在 **dotfiles 仓里**） |
| 两台 studio | `~/.ssh/*`（私钥 / config / authorized_keys） | **600** ✓ | — | ✅ 不用动（⚠ 只有 `*.pub` 是 644 ⇒ 正常） |

⚠ **结论**：⚠ **权限面只剩 2 处 644**（unit-studio-01 的 mihomo + code-server）⇒ ⇒ **T-A17 就这两条 chmod**（⚠ 写动作 ⇒ 需放行）。

---

## 3. mini（本机）侧：`.secrets/` 是**真消费者**在这里

| 文件 | 大小 | 指纹(前12) | 消费方 |
|---|---|---|---|
| `push-url` | 42 B | `04d4203f1033` | `scripts/push_alert.sh` + `scripts/ops_engine/alerts/bark_push.py` ⇒ ⇒ **Bark 推送在用** ⇒ **保留** |
| `pve-token` | 58 B | `fcf889f4b29e` | `scripts/um870_monitor.sh` ⇒ ⇒ ⚠ **但这个 token 已 401 失效**（方案 §3.2）⇒ ⇒ **轮换或删除**（T-A19） |
| `worker-token-101` | 48 B | `c92316d5b4d3` | `scripts/daily_jobs.sh` + `um870_monitor.sh` ⇒ ⇒ **在役** ⇒ **保留在 mini** |
| `worker-token-102` | 48 B | `41b5d4e0b4b0` | 同上 ⇒ ⇒ **在役** ⇒ **保留在 mini** |

⚠⚠⚥ **⚠ 这张表就是「副本 vs 正本」的分界**：⚠ **同样三个文件在 mini 上是【正本】、在 unit-studio-01 上是【副本】** ⇒ ⇒ **处置不是「删掉凭据」，是「删掉副本、留正本」**。

---

## 4. 顺带的活体读数：⚠ **重试风暴仍在跑**（⚠ A-D20 未停）

| 时刻 | 读数 |
|---|---|
| 2026-11-08 ~23:00（T-A20 诊断时） | `mlx.error.log` ＝ **3,977,363 B** |
| 2026-11-09 ~07:55（本次） | ＝ **4,660,283 B** |
| 2026-11-09 ~07:56（本次 · 65 秒采样） | ＝ **4,662,173 B** ⇒ ⚠ **+1,890 B / 65 s** |

⇒ ⇒ ⚠ **风暴没有停**：⚠ 折算约 **1.8 MB/天**（⚠ 按 9 小时的实测差值）⇒ ⇒ ⚠ **T-A29 的 runbook 现在是「越早做越省」的活**（⚠ 每多等一天就多写 1.8 MB、且 `mlx.error.log` **无轮转**）。

⚠ **同时确认**：`unit-studio-01` 与 `studio-01` 的 `~/Project/work-agent` **形态不同** ——
⚠ `studio-01` 是**一个 git 检出**（remote `github-work-agent`）但停在 **`prep/omo-mudio-20261019` / `8d3daa1c`（≈ 10-19，落后 main 约 3 周）且工作区脏**（`config/studio.json` / `ops/studio/install-backend.py` 有改动 ＋ 两份 `.bak`），
⚠ `unit-studio-01` **根本不是 git 仓**（⚠ 只是一份文件拷贝）⇒ ⇒ ⚠ **同一个机器类、两种「不可溯源」的形态** ⇒ ⇒ 归 **T-A24（可溯源）** 的输入。

---

## 5. 待你放行的清单（⚠ 本册**没有**执行任何一条）

| 编号 | 动作 | 机器 | 风险 | 备注 |
|---|---|---|---|---|
| **T-A19a** | 删 unit-studio-01 上 **3 个副本**（`pve-token` / `worker-token-101` / `worker-token-102`） | unit-studio-01 | 低（⚠ 已确认无消费者 ＋ 不会被同步回来） | ⚠ **建议先备份指纹**（⚠ 已在 §1 留档） |
| **T-A19b** | 删 unit-studio-01 上 `worker-token-109`（⚠ 零消费者 ＋ 台账无 worker-109） | unit-studio-01 | 低 | — |
| **T-A19c** | `bot-passwords.txt` / `compute-i9-01-ops-password` ⇒ ⚠ **先确认/轮换再删** | unit-studio-01 | 中（⚠ 轮换动到 bot/i9 的凭据面） | ⚠ **需要你确认这两份还在不在用** |
| **T-A17** | `chmod 600`：`~/.config/mihomo/config.yaml` + `~/.config/code-server/config.yaml` | unit-studio-01 | 低-中（⚠ **改权限可能让服务读不到 ⇒ 须重启验证**） | ⚠ mihomo 重载后要复测 7890/9090 |
| **T-A14** | 轮换 unit-studio-01 的 mihomo `secret`（C-1） | unit-studio-01 | 中（⚠ 须重载 mihomo 生效） | ⚠ 旧 secret 必须 401 |
| **T-A15** | 轮换 WebDAV 口令（C-2，mini + MBP） | mini + MBP | 中 | ⚠ 顺序：服务端 → 客户端 → 验旧值 |
| **T-A16** | 轮换 magpie key（C-3，**git 内泄**）＋ dotfiles 占位化 | studio-01 + dotfiles + mini/MBP | 中（⚠ 三处联动） | ⚠ dotfiles 里现在是 **2 处 alias + `desktop-task-worker.py`** |
| **T-A29** | 止住 30 秒重试风暴（P-5） | studio-01 | 中（⚠ 需 sudo） | ⚠ **runbook 已出**：`docs/2026-11-09-STUDIO-OMLX-KEEPALIVE-RUNBOOK.md` |
| **T-A24** | 两台 studio 的 work-agent 检出**可溯源**（⚠ studio-01 落后 3 周且脏 · unit-studio-01 非 git） | 两台 studio | 中（⚠ 动检出 ＋ 有本地改动） | ⚠ 需先处置 studio-01 的脏区与两份 `.bak` |

⚠⚠⚥ **⚠ 顺序建议**：⚠ **T-A29 先做**（⚠ 它在写日志 ＋ 只需 sudo ⇒ 收益最快）⇒ ⇒ **再 T-A17/T-A19**（⚠ 权限与副本）⇒ ⇒ **最后 T-A14/T-A15/T-A16**（⚠ 三处联动的轮换，⚠ 一条失败就半吊子）。

⚠ **⚠ 本册新增的一个待裁决事实**：⚠ `bot-passwords.txt` 与 `compute-i9-01-ops-password` **在四个仓里都找不到代码消费者** ⇒ ⇒ ⚠ **它们是【散文提到】但【代码不用】** ⇒ ⇒ **这需要你确认**（⚠ 是「bot 安装完就该删了」，还是「有一台机器在用、只是不在仓里」）。

---

## 5. ⚠⚠⚥ 2026-11-09 实施后的订正（⚠ 本册 §1 的两个前提被实测推翻）

⚠ **本册 §1 的清点结论本身没错**（⚠ 存在性/权限/大小/指纹都准）⇒ ⇒ ⚠ **错的是其中两个「前提性判断」** ⇒ ⇒ ⚠ 订正如下（⚠ 治理方案 §3 的 A-D23 已同步改写）：

### ⚠ 订正一：「3 个是单元机独有件」不成立 —— ⚠ **MBP 才是正本所在**

⚠ 实测 **MBP 的 `~/Project/work-agent/.secrets/` 有 7 个文件**：

| 文件 | 权限 | 指纹(前12) | 与单元机同名件 |
|---|---|---|---|
| `bot-passwords.txt` | 600 | `87e1a58804fb` | ⚠ **逐字节相同** |
| `compute-i9-01-ops-password` | 600 | `5123d2e3f4dd` | ⚠ **逐字节相同** |
| `push-url` | 600 | `04d4203f1033` | ⚠ 单元机**没有**这个（⚠ mini 上有 · 指纹相同） |
| `pve-token` | 600 | `fcf889f4b29e` | ⚠ **逐字节相同** |
| `worker-token-101` | 600 | `c92316d5b4d3` | ⚠ **逐字节相同** |
| `worker-token-102` | 600 | `41b5d4e0b4b0` | ⚠ **逐字节相同** |
| `worker-token-109` | 600 | `f2505712bf7b` | ⚠ **逐字节相同** |

⚠⇒⇒ **单元机那 6 个文件【全部】是 MBP 的副本，无一是「独有」** ⇒ ⇒ ⚠ **`AGENTS.md:78` 早就写着「`bot-passwords.txt`：**在 MBP 上**」，⚠ 本轮只是把它推广到了全部 6 个**（⚠ mini 上只有 3 个 ＋ `push-url`）。

⚠⇒⇒ **对 T-A19c 的直接影响**：⚠ 「删了会不会丢失恢复能力」这个问题的答案变成了 **「不会」** —— ⚠ **MBP 那份还在** ⇒ ⇒ ⚠ **删单元机副本不丢任何东西**（⚠ 原判「中风险 · 需先轮换 bot 口令」的风险画像**整个作废**）。

⚠ **bot 口令面的只读确认（用户问的「还在不在用」）**：

| 机器 | `PasswordAuthentication` | `PermitRootLogin` | `authorized_keys` | 判读 |
|---|---|---|---|---|
| `bot-01` | ⚠ `no` | ⚠ `prohibit-password` | ⚠ 2 行 | ⚠ **口令登录已全局关闭** |
| `bot-02` | ⚠ `no` | ⚠ `prohibit-password` | ⚠ 2 行 | ⚠ 同上 |
| `bot-06` | ⚠ `no` | ⚠ `prohibit-password` | ⚠ 2 行 | ⚠ 同上 |
| `bot-08` | ⚠ `no` | ⚠ `prohibit-password` | ⚠ 2 行 | ⚠ 同上 |

⚠⇒⇒ **bot 池的口令登录面已关闭、公钥已就位** ⇒ ⇒ ⚠ `bot-passwords.txt` 是**恢复/兜底材料**（⚠ `tasks/MINI-INVENTORY.md` 记着「bot-03 下次上电时补轮换」· ⚠ `tasks/BOT-06-07-08-INSTALL-STEPS.md` 记着装机取用）⇒ ⇒ ⚠ **它在 MBP 上留着有价值**（⚠ 那是正本位置）⇒ ⇒ ⚠ **在单元机那份是纯冗余副本** ⇒ ⇒ **T-A19c 的处置建议改为：删单元机副本、MBP 那份保留**（⚠ **不动 bot 池的口令本身**）。

⚠ **`compute-i9-01-ops-password` 的只读确认**：⚠ `compute-i9-01`（i9）**整机当前离线**（⚠ mini / `unit-studio-01` / `bot-01` 三视角的 LAN 与 tailnet 全不通 · ⚠ `bot-01` 上同段 ARP 对照组正常而 `.109` 是 `FAILED` ⇒ ⇒ **是主机不在线、不是路由问题**）⇒ ⇒ ⚠ **读不到 i9 的 sshd 配置 ⇒ ⇒ 不下结论**（⚠ 四态：⚠ 不可达 ≠ 不存在 ⇒ ⇒ **不判「已不用口令登录」**）⇒ ⇒ ⚠ 但 ⚠ **MBP 上有一模一样的正本** ⇒ ⇒ **删单元机副本同样不丢恢复能力** ⇒ ⇒ **处置建议不变：删副本、留正本**。

### ⚠ 订正二：「单元机无 launchd、无 work-agent 进程」不成立 —— ⚠ **只查了用户域**

⚠ 实测 **系统域 `/Library/LaunchDaemons/` 有 3 个 root 级 LaunchDaemon**：

| 作业 | 状态 | 读数 |
|---|---|---|
| `com.local.work-agent.studio-health` | ⚠ `state = not running`（⚠ 一次性作业） | ⚠ `runs = 95` · ⚠ `StartInterval = 900` · ⚠ 写 `~/Library/Logs/WorkAgent/health.log` |
| `com.local.work-agent.studio-snapshot` | ⚠ `state = not running` | ⚠ `runs = 2` |
| `com.local.work-agent.studio-omlx` | ⚠ `state = running` · ⚠ `pid = 22189` | ⚠ 写 `mlx.log` / `mlx.error.log` |
| `com.local.code-server` | ⚠ `state = running` · ⚠ `pid = 61341` | ⚠ `KeepAlive = true` · ⚠ `runs = 3` |

⚠⇒⇒ ⚠⚠⚥ **「查 `~/Library/LaunchAgents/` 就判这台机有没有监管者」是一个会重复犯的错**（⚠ 本轮在两台 studio 上各犯一次）⇒ ⇒ ⚠ **任何「有没有监管者」的结论都必须同时查 `gui/501` 与 `system` 两个域**（⚠ 治理方案 §3 新增 **A-D25**）。

⚠ **但 T-A19a/b 的结论仍然成立**（⚠ 「持有而不消费」不受影响）：

- ⚠ 采集器源码（`~/.local/share/work-agent/releases/ededb1300e66/ops/studio/health.py`）对 `.secrets` / `token` / `password` **零引用**；
- ⚠ 该 release 目录全树对 `.secrets` **零引用**；
- ⚠ `health.log` 里凭据相关错误行 **0** 条；
- ⚠ `lsof` 对被删的 4 个文件 **命中 0**；
- ⚠ 用户域 `~/Library/LaunchAgents/` 与系统域 `/Library/LaunchDaemons/` 里**无作业**读这 4 个文件。

⚠⚠⚥ **⇒ T-A19a/b 已于 2026-11-09 执行完毕**（⚠ 4 个文件已移除 · ⚠ 用 `/usr/bin/trash` 可回退 · ⚠ **回退来源是 MBP 正本 · 全量 sha256 逐字节一致**）⇒ ⇒ ⚠ **不在单元机留备份**（⚠ 留备份就是新的风险源）。

### ⚠ 附：P-4（mini WebDAV）的只读探测结果

⚠ **结论：当前【无服务端可扩】** —— ⚠ 台账把 `control-01-magpie-webdav` 登记为 `active`，⚠ 但实测 **mini 本机 `127.0.0.1:8090` 与 `100.64.110.118:8090` 双双 `http=000`** · ⚠ `com.local.magpie-webdav` 作业**不在 launchd 里** · ⚠ **无 rclone 进程** ⇒ ⇒ ⚠ **台账的 `active` 是过期登记**（⚠ 治理方案 §3 新增 **A-D27**）⇒ ⇒ ⚠ **两台 studio 连不上它，是因为它本身没在跑**（⚠ 同 tailnet 的 `22` 两台都 OPEN ⇒ ⇒ **不是网络不通**）。
