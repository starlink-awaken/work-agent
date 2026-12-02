# 三机治理方案：mini(control-01) + studio-01 + unit-studio-01

> 状态：**待放行 · 只出方案不做写动作**
> 日期：2026-11-08（事实采集窗口 2026-11-08 19:00–20:26 CST）
> 上一轮样板：[`2026-11-08-SYSTEM-OPTIMIZATION-REPORT.md`](2026-11-08-SYSTEM-OPTIMIZATION-REPORT.md) §6–§9（配置三分离 / 台账对账 / 凭据轮换实录）
> 适用真源：**端点与机器事实 = `fleet-ops/inventory/hosts.toml`**；**配置 SSOT = `dotfiles/sharedconf/ClashConfig/ssot/`**；**观测与对账 = 本仓 `work-agent`**
> 本轮**不新增真源**，**不代替用户做角色裁决**，**不对两台 studio 做任何写动作**。

---

## 0. 本轮定位

本轮是**规划轮**，不是实施轮。交付物是三样：一份目标架构、一份任务清单、一份分批放行顺序。
所有写动作（装 launchd、改配置、重启服务、改路由、轮换凭据）**一律等用户逐批放行**。

用户已拍板的六项前提（不再讨论）：

| # | 决策 | 本方案的落法 |
|---|---|---|
| D1 | 层 A（事实层）与层 B（配置层）分两批 | 第 4/5 节；层 A 全部验收通过才放行层 B |
| D2 | iCloud 退为**只写备份**（两台 studio 同步执行） | §5 批次 B3；先只读导出留档再改写路径 |
| D3 | 方案落 work-agent `docs/`，走 PR + squash | 本文件；fleet-ops 侧只承接台账变更 |
| D4 | 任务粒度＝**仓 + 目标机器 + 验收判据 + 回退方式**，可独立验收 | 第 5 节任务表，每条自带判据与回退 |
| D5 | 分批放行：只读/零风险可直接做；装 launchd / 改配置 / 重启服务 / 改路由须逐批放行 | 第 6 节放行顺序 |
| D6 | `unit-studio-01` 角色**留待用户拍板**，本轮只做治理面 | §7 待拍板项 P-1（本文不代定） |

---

## 1. 事实基线（机器判定）

> 口径：不可达≠不存在 · 读不到≠坏了 · 读到≠生效 · 脚本在位≠起得来。
> 来源标记：**〔本轮实测〕**＝2026-11-08 本会话只读复测；**〔探针A〕**＝studio-01 只读探针回报；**〔探针B〕**＝unit-studio-01 只读探针回报；**〔台账〕**＝仓内文件。

### 1.1 三机身份

| 项 | mini(control-01) | studio-01 | unit-studio-01 |
|---|---|---|---|
| OS | macOS 27.0 | macOS **27.0.1**〔探针A〕 | macOS **27.2**〔探针B〕 |
| 硬件 | M4 Pro / 24 GiB | M5 Max / 64 GiB | M5 Max / 64 GiB |
| 磁盘 | — | 926 GiB（可用 766） | 926 GiB（可用 807）+ 外置 `/Volumes/Model` 931 GiB |
| tailnet | `100.64.110.118` | `100.74.244.58` | **`100.124.50.75`**〔探针B〕 |
| LAN | `192.168.31.237` | `192.168.77.103` | `192.168.77.112` |
| 登录会话 | 有 | **无 gui/501 域**〔探针A〕 | 有 gui 域，1 个登录会话〔探针B〕 |
| 免密 sudo | 有 | **无**〔探针A〕 | **无**〔探针B〕 |
| tailnet 自机名 | `mini-home-01` | `studio-home-01` | `unit-studio-01` |

### 1.2 监听面（实测）

| 端口 | studio-01 | unit-studio-01 | mini |
|---|---|---|---|
| 8000 omlx | ✅ `*:8000`，带 admin key，42 模型 | ✅ `*:8000`，**无 key → `/v1/models` 401** | — |
| 8001 splash | ❌ 未监听 | ✅ **只绑 `100.124.50.75`**，无鉴权、`--allowed-host *` | — |
| 3000 code-server | ❌ 未监听 | ✅ `*:3000`，302→登录 | — |
| 3425 magpie | ✅ IPv6 通配，`/v1/models` 200 | ❌ 不存在 | — |
| 3437 magpie-bun | ✅ `127.0.0.1` | ❌ | — |
| 7890 / 9090 mihomo | ❌ **全关** | ✅ 在听（7890 双监听：mihomo IPv6 `*` + sshd-sess IPv4 `127.0.0.1`）〔探针B〕 | ✅ |
| 1234 LM Studio | ❌ | ❌ 应用未装 | — |

> ⚠ studio-01 无免密 sudo ⇒ `lsof` 只能看本用户进程，上表用 `netstat -an -p tcp` 兜底。

### 1.3 治理面（这是本轮的问题核心）

| 维度 | studio-01 | unit-studio-01 |
|---|---|---|
| **launchd** | **全部未加载**：`~/Library/LaunchAgents/` 实存 **4 个** plist（`ai.multica.daemon` / `com.google.GoogleUpdater.wake` / `com.user.mount-shared-disks` / `com.yetone.magpie.serve`），但 `launchctl list` 里**无任何第三方 `com.*`/`ai.*` 作业** ⇒ 全部哑火〔本轮实测；⚠ 探针A 报「14 个」与实测不符〕 | `com.user.splash-server` 在役（KeepAlive SuccessfulExit=false，ThrottleInterval 15）〔探针B〕 |
| **实际监管者** | ⚠⚠⚥ **三个，且互相冲突**（T-A20 实测，见 `docs/2026-11-08-STUDIO-OMLX-SUPERVISOR-DIAGNOSIS.md`）：① 每分钟 cron 的 `ensure-studio-services.sh`（⚠ **它是唯一把 omlx 拉起来过的那个**）② ⚠ **root 级的 system LaunchDaemon `/Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist`**（⚠ plist mtime = **Nov 8 20:23** · ⚠ `KeepAlive{SuccessfulExit=false}` ＋ `ThrottleInterval=30` ⇒ ⇒ **它永远抢不到那个端口 ⇒ 每 30 秒失败重试**）③ 脱离式 `magpie-gateway-supervise.sh`（PID 16504，Nov 7 12:51 起，PPID=1）⚠ **它只管 magpie，不管 omlx**〔本轮实测〕 | launchd（splash）；其余无 |
| **omlx 自愈** | ⚠⚠⚥ **改判：不是「已实证有效」，是【自愈能力未经实证】**（T-A20 实测，2026-11-08 22:30~23:00）：`mlx.log` 首行 `[2026-11-08 20:24:01] Starting oMLX on 0.0.0.0:8000...` 确实与进程 lstart 吻合 ⇒ ⇒ **但那一句是 cron 哨兵自己的 echo ⇒ ⇒ 它是【哨兵第一次真的成功】，不是「无人干预下的自愈」**；⚠ **决定性反证**：`mlx.log`／`mlx.error.log`（⚠ **所有监管者唯一的输出口**）在 **2026-11-07 06:09:39 → 2026-11-08 20:24:05** 之间**零输出** ⇒ ⇒ **那 37 小时（关机 11-07 06:09 ＋ 重启 07:02 ⇒ omlx 随关机而死）里 omlx 一次都没起来，也没有任何监管者把它拉起来** ⇒ ⇒ ⚠ **「重启后自愈」从未被实证**；⚠ 探针A「哨兵日志 0 字节 / omlx 无监管者」结论**部分成立**（⚠ 哨兵日志确实空 · ⚠ 但确实有监管者，⚠ 只是它 37 小时没生效）〔T-A20 诊断，见 §11.8 ＋ 诊断文档〕 | omlx 由谁监管**未查明**〔探针B〕 |
| **magpie 自愈** | ✅ `magpie tui` 20:24:04 由 `magpie-gateway-supervise.sh`（PID 16504）拉起 ⇒ 与 omlx **同一分钟**恢复 ⇒ 20:24 前后大概率有一次会话/机器重启，**两个监管者都把服务拉回来了**〔本轮实测〕 | — |
| **keepwarm** | ⚠ `keepwarm.log`：`[2026-11-07 05:59:21] ⚠ omlx/Qwen3.6-27B-MLX-4bit keep-warm error: HTTP Error 401: Unauthorized` ⇒ **keepwarm 探 omlx 不带 key**（与 `health.py` 同源缺陷）；且 `[2026-11-08 20:38:35] ✗ 钥匙串里没有 fleet-ops/magpie-gateway(钥匙串未解锁?),本轮跳过` ⇒ **因无人登录导致钥匙串锁住 ⇒ keepwarm 事实上长期跳过**〔本轮实测〕 | — |
| **dotfiles** | 有，**`7416b7e`，落后 mini 21 个提交**，`sharedconf/ClashConfig/` 是**旧布局**（无 `ssot/`、无 `dist/`）〔本轮实测〕。`dot/hosts/studio-01/` **存在**，`apply.sh --print-map` **可跑**（靠 `hostname -s` 回退，本机无 `.host` 文件）〔本轮实测〕⇒ 缺口是**落后 21 提交**（缺三分离改造、缺 `magpie serve` 修复），不是「未纳入农场」 | **没有 dotfiles 仓** ⇒ 完全不在配置治理链内〔本轮实测〕；`dot/hosts/unit-studio*` 在上游也不存在 ⇒ 一旦克隆，`apply.sh` 会因**无 host 目录直接报错退出**〔本轮实测〕 |
| **Clash 配置面** | **双源并存**：iCloud `SharedConf/ClashConfig/`（自带 `.git` + `config.yaml` + `ssot/` + `dist/`）vs git 真源 `~/dotfiles/sharedconf/ClashConfig/`（**无 config.yaml**）〔探针A〕 | mihomo **原生 home dir** `~/.config/mihomo/`（`config.yaml` 15383 B + `cache.db` + `GeoSite.dat`），**无 ClashX Meta 应用**，二进制 `/opt/homebrew/bin/mihomo`〔本轮实测〕 |
| **iCloud 备份通道** | `SharedConf/ClashConfig/` 仍是**双写源** | `SharedConf/ClashConfig-backup/` 已存在，但内含 iCloud 冲突副本（`build 2.py`、`ssot 2/`）〔本轮实测〕 ⇒ 备份通道**已被污染** |
| **运行态版本溯源** | release 快照 `~/.local/share/work-agent/releases/ededb1300e66/`，**无 manifest/SHA** | 同上；且 `~/Project/work-agent` **不是 git 仓** ⇒ 无法证明部署对应哪个 commit〔探针B〕 |
| **凭据文件权限** | — | ⚠ `~/.config/mihomo/config.yaml` **644**（含 `secret:`）、`~/.config/code-server/config.yaml` **644**（含 password）；`~/.omlx/*`、`~/.config/work-agent/env.zsh` 为 600〔探针B〕 |
| **整机带出的秘密** | — | ⚠ `~/Project/work-agent/.secrets/`（700，含 6 个 600 文件：bot-passwords / pve-token / worker-token-*）被整体拷到单位外机器〔探针B〕 |
| **端口可达性** | 〔本轮实测〕`curl` 到 mini WebDAV `8090` → **401（服务在、需鉴权）** ✅ | 同左 ✅ |

### 1.4 台账漂移（层 A 要修的对象）

| 编号 | 漂移 | 位置 | 证据 |
|---|---|---|---|
| A-D1 | `unit-studio-01` tailnet 锚点登记 `100.90.191.45`，实测 `100.124.50.75` | `work-agent/config/machine-anchors.json` | 〔探针B〕 |
| A-D2 | `studio-01` 的 `endpoints.others` 仍是 `192.168.31.167`（家庭旧网，已失效） | `work-agent/config/machine-anchors.json` | 〔台账〕+〔探针A〕 |
| A-D3 | `studio-01` hostname 登记 `xiamingacStudio`，实测 `studio-01` | `machine-anchors.json` | 〔探针A〕 |
| A-D4 | 身份三重不一致：hostname `studio-01` / TS 名 `studio-home-01` / 哨兵脚本注释 `unit-studio-02` | 〔探针A〕指认的三处来源（`hostname`、Tailscale、`ensure-studio-services.sh` 注释） | 〔探针A〕 |
| A-D5 | `fleet-ops/inventory/hosts.toml` 的 `studio-01` 别名里挂着 **`studio-02*` / `unit-studio-02*` 历史错名**（实测这些错名全部指向 studio-01 本机） | `hosts.toml` | 〔台账〕+〔探针A〕 |
| A-D6 | `config/assets.json` 对 `unit-studio` 写「**推理栈未部署**」，现场是 omlx+splash+code-server 在役 | `assets.json:28` | 〔台账〕vs〔探针B〕 |
| A-D7 | `config/ports.json` 对 `unit-studio` 只登记 3000，实际有 8000/8001/7890/9090 | `config/ports.json` | 〔台账〕vs〔探针B〕 |
| A-D8 | `dotfiles/sharedconf/ClashConfig/fleet.yaml` **自带机器事实**（ip / ts_ip / services 端口），与 `hosts.toml` 构成**第二份机器事实** | `fleet.yaml` | 〔本轮实测〕 |
| A-D9 | `dotfiles` fleet.yaml 的 `unit-studio` 角色已写成「单位推理主力」—— **等于替用户预判了待拍板项** | `fleet.yaml:228` | 〔台账〕 |
| A-D10 | `com.local.work-agent.studio-proxy` 写死 `192.168.31.237`（家庭旧网），单位网内不可达 | 〔探针A〕（待复核） | 〔探针A〕 |
| A-D11 | Tailscale client 版本不一致（`1.104.2-tc3430f0d2` vs `1.104.1-t7f4efe814`） | 〔探针A〕 | 〔探针A〕 |
| A-D12 | `com.local.omlx-port-forward` 是**悬空 label**（磁盘无 plist）；`com.user.omlx-smart-gateway` 全机不存在 | 〔探针A〕 | 〔探针A〕 |
| **A-D13** | **dotfiles 才是 studio 地址的硬编码大户**：12 处写死 `100.74.244.58`（studio-01 的 tailnet），含 `bin/tcp-bridge.py`（`13425→:3425`、`11234→:1234`）、`bin/desktop-task-worker.py`、`menubar/{projector.py,hub.30s.sh,parts/sync-magpie-cluster.py,parts/magpie-metrics-stat.py}`、`dot/hosts/macbook-pro-brew/zshrc`（3 个 alias）⇒ **端点真源在第三处失守** | `dotfiles/`（全仓） | 〔本轮实测〕 |
| **A-D14** | `dotfiles/docs/SYNC-MATRIX.md:104` 写「Studio 没有 `dot/hosts/studio-01/` 目录 → `apply.sh` 直接报错退出」⇒ **该陈述已过期**（实测目录存在、`--print-map` 可跑） | `dotfiles/docs/SYNC-MATRIX.md` | 〔本轮实测〕vs〔台账〕 |
| **A-D15** | `bin/tcp-bridge.py` 的 `11234 → 100.74.244.58:1234` 指向 **studio-01 的 LM Studio**，而 studio-01 **现在没有 1234 监听**（应用未装/未跑）⇒ 该转发是**死的** | `dotfiles/bin/tcp-bridge.py` | 〔本轮实测〕vs〔探针A〕 |
| **A-D16** | **两台 studio 共用同一把 omlx 凭据**：`~/.omlx/admin_api_key` 与 `~/.omlx/settings.json` 的 `auth.api_key` 在两机**指纹完全相同**（`3739e91e257b`），`auth.secret_key` 也同（`d93313f93e65`）⇒ **一把钥匙失守 ⇒ 两机同时失守**；且 `auth.allow_unauthenticated_inference = False` ⇒ **无鉴权探针必然 401** | 两台 studio 的 `~/.omlx/` | 〔本轮实测〕 |
| **A-D17** | **CI 绿 ≠ 本地绿**：CI 跑 `python3 -B -m unittest`（`-B` ⇒ `sys.dont_write_bytecode=True`）⇒ ⇒ 审计导入夹具时**不落** `__pycache__` ⇒ 本地 pytest（无 `-B`）**落** ⇒ ⇒ `test_the_audit_writes_nothing` 在 **CI 绿、本地红** ⇒ **一条环境依赖的假绿**（已修，见 §11） | `.github/workflows/project-check.yml` ＋ `scripts/suite_denominator_audit.py` | 〔本轮实测〕 |
| **A-D18** | **两台 studio 的 release 是【互相拷贝】的，不是各机构建的**：两机的 `~/.local/share/work-agent/releases/` 下**同样 4 个目录**（`0c2996f` / `5108c309db1c` / `be0d7cac5278` / `ededb1300e66`），**路径与 mtime 完全一致**；⚠ 且**每个 release 目录内只有 `config/` 与 `ops/`、没有任何 manifest**，⚠ **`release-staging/` 目录根本不存在** ⇒ ⇒ **`build-release.py` 的 staged manifest 从未被写过** ⇒ ⇒ **release 机制在这两台机上被整个绕过** ⇒ ⇒ **「运行态对应哪个 commit」无从证明**（T-A13 要补的就是这个洞：manifest 必须**落在 release 目录内**，这样拷贝也带着它） | 两台 studio 的 `~/.local/share/work-agent/releases/` | 〔本轮实测〕 |
| **A-D19** | **CI 的绿里藏着「不可判」**：`scripts/model_gateway_probe.py --mode offline --fail-on-config-drift` 在 **CI（ubuntu、无本机 omlxc 配置）报 `UNDECIDED` ⇒ 绿**；在 **mini 上真跑则报 3 处 `route_name_missing` ⇒ rc=2 ⇒ 红**（⚠ **main 上同样红** ⇒ 既有问题，非本轮引入）⇒ ⇒ **CI 那一步的绿不代表「无漂移」，只代表「读不到本机配置」**（⚠ **不可判 ≠ 没问题**）⇒ ⇒ **教训：凡「靠本机配置才判得了」的门禁，CI 上恒绿 ⇒ 它的绿没有信息量** | `.github/workflows/project-check.yml` ＋ `scripts/model_gateway_probe.py` | 〔本轮实测〕 |

### 1.5 巡检口径缺陷

- `ops/studio/health.py`：**无鉴权**去探 omlx `/v1/models` ⇒ unit-studio-01 得 401 被吞 ⇒ **恒报 `NOT_RUNNING_OR_UNREACHABLE`（假阴性）**〔探针B〕。
- `ops/studio/health.py` 与 `ops/studio/config/studio.json`：**`node_id` 硬编码 `ai-infer-01`** ⇒ 两台 studio 的回执**互相串机**〔探针B〕。
- `ops/studio/health.py`：`subprocess.run(timeout=)` 的 POSIX 挂死陷阱已被修（有界执行 + 轮询杀），但该文件是**第二份有界读实现**（仓里 `scripts/_bounded_read.py` 是第一份），两份判据须同时钉住。

### 1.6 本轮新产生的凭据外泄（必须轮换）

| 编号 | 泄露物 | 泄露途径 | 影响面 |
|---|---|---|---|
| C-1 | unit-studio-01 的 mihomo `secret:` **明文** | 只读探针用一条含 `secret` 的 `grep -nE` 锚点把值回显进转录〔探针B〕 | unit-studio-01 的 mihomo 控制面 |
| C-2 | mini `~/.config/clash.meta/webdav.creds` 的 `WEBDAV_PASS` **明文** | **本会话自己的掩码正则失效**（`sed -E 's/(=.*\|:).*/\1<masked>/'` 只吃掉了值的后半段，前缀仍留在输出里） | mini + MBP 的 WebDAV 分发面；两台 studio 若接入亦受影响 |
| **C-3** | **magpie 网关 API key（`sk-magpie-key-…`）明文**，出现在 dotfiles **当前文件 3 处**（`dot/hosts/macbook-pro-brew/zshrc` ×3 alias、`bin/desktop-task-worker.py`），且**已进入 git 历史**（3 个提交引入：`fc55bd3` / `d9f6c9d` / `3cd91a3`） | 本轮扫描发现时回显（已即时掩码，但前缀与文件位置已进转录）⇒ **git 内泄 + 转录内泄，双重** | studio-01 的 magpie `:3425` 及其 fast-bridge `:13425`；`desktop-task-worker.py` 的调用方 |

> ⚠ **教训固化**：凭据探针只报「存在性 + 权限 + 长度/指纹前缀」，**永不回显值**；掩码必须**整行替换**（`s/=.*/=<masked>/`），不能只替换分隔符后的部分。
> ⚠ C-1、C-2 **尚未进入 git**（C-1 在远端机本地文件；C-2 在 mini 本地 600 文件）⇒ 属**转录内泄**，处理方式是**轮换**。
> ⚠ **C-3 不同**：它**本来就在 git 里** ⇒ 属**仓库内泄**，处理方式与上一轮一致：**轮换 + 占位化**，**不洗历史**（历史里那串 key 视为永久失效）。

---

## 2. 目标架构

### 2.1 事实层（层 A）

```mermaid
flowchart LR
  H[fleet-ops/inventory/hosts.toml<br/>唯一真源:机器身份·端点·端口] -->|tools/inventory_gen.py| G[fleet-ops/generated/*]
  G --> W[work-agent/config/ports.json<br/>语义层:域·转发·消歧]
  W --> R[scripts/ports_ledger_reconcile_audit.py<br/>机器判漂移] --> D[daily_readings 日读清单]
  H -.机器事实不再复制.-> F[dotfiles fleet.yaml<br/>只留场景映射]
  W --> A[work-agent/config/assets.json<br/>资产登记]
  W --> M[work-agent/config/machine-anchors.json<br/>身份锚点]
```

**规则**：`hosts.toml` 只增一次；`fleet.yaml` **不再承载机器事实**（只留 Clash 场景/组映射）；`work-agent` 三份表退为**语义与观测层**，由对账脚本机器判漂移。

### 2.2 配置层（层 B）

```mermaid
flowchart LR
  S[dotfiles/sharedconf/ClashConfig/ssot/<br/>SSOT 真源·模板化无凭据] --> B[build.py 注入本机凭据]
  C1[~/.config/clash.meta/credentials.yaml<br/>600·mini+MBP] --> B
  C2[~/.config/mihomo/credentials.yaml<br/>600·unit-studio-01] --> B
  B --> D[dist/{home,work,travel}.yaml]
  D --> P[mini 发布者<br/>clash-publish-webdav.sh<br/>09:05 / 21:05]
  P --> W[WebDAV 100.64.110.118:8090/clash<br/>分发面·只认这一条路]
  W --> L1[studio-01 拉取生效]
  W --> L2[unit-studio-01 拉取生效]
  W --> BAK[iCloud SharedConf/ClashConfig-backup/<br/>只写备份·不再读回]
```

**规则**：
1. **mini = 唯一发布者**；两台 studio 从 mini 拉，**不从 iCloud 读回**。
2. **凭据各机自持**：SSOT 与 git 里只有 `${NAME}` 占位；每台机自己落 600 的 `credentials.yaml`。⇒ studio 要用哪套节点凭据，是**待拍板项 P-3**。
3. **运行时产物留本机**：模型权重、omlx 缓存、code-server 工作区、外置盘一律留各机，不进同步面。
4. **iCloud 只写**：先只读导出留档，再改写路径；导出物只含**已脱敏**配置，不含凭据。

### 2.3 监管面（两台 studio 各走各的）

> ⚠ **不能照抄 mini/MBP 的 launchd 做法**：studio-01 **没有 gui/501 域**、无免密 sudo ⇒ `launchctl bootstrap gui/501` 这条路在这台机上走不通。
> ⚠ **但也别急着换**：studio-01 的 cron 哨兵 ＋ 脱离式 supervise **已被实测证明能在一次会话/机器重启后把 omlx 与 magpie 拉回**（20:24 现场）⇒ 监管面**不是当前痛点**，治理目标应是「**保住现状 + 补可观测 + 治日志**」，而不是「换成 launchd」。

| 目标 | studio-01 | unit-studio-01 |
|---|---|---|
| 服务监管 | **保留** cron 哨兵（每分钟 `ensure-studio-services.sh`）＋ 脱离式 `magpie-gateway-supervise.sh`；launchd 归位属**可选优化**（4 个 plist 存在但全未加载，**不默认启用**） | splash 已有 launchd 监管；其余服务监管缺口需单独立项 |
| 自愈判据 | ✅ **已满足**（实证：`mlx.log` 的 `Starting oMLX` 痕迹与 omlx 进程 lstart 同为 20:24:01；magpie 20:24:04 同分钟恢复）⇒ 后续只做**回归观测**，不再做破坏性验证 | 同左（待定监管者） |
| 遗留缺口 | 哨兵脚本**身份注释污染**（写着 `unit-studio-02`）；`mlx.error.log` 3.8 MB **无轮转**；keepwarm 因**钥匙串未解锁**长期跳过 + 探 omlx **不带 key** | — |
| 风险标注 | ⚠ **本轮风险已下调**：初稿列为最高风险的那条「omlx 无监管者」**被实测推翻**；当前剩余风险集中在**凭据与配置面**（C-1~C-3、权限、iCloud 双源），不在监管面 | — |

---

## 3. 问题清单（按主题）

| 编号 | 问题 | 层 | 批次 | 阻塞于 |
|---|---|---|---|---|
| A-D1 ~ A-D3 | 身份锚点过期（unit tailnet / studio LAN / hostname） | A | A1 | — |
| A-D4, A-D5 | studio-01 身份三重不一致 + `hosts.toml` 别名污染 | A | A1 | — |
| A-D6, A-D7 | `assets.json` / `ports.json` 对 unit-studio 与现场相反 | A | A1 | — |
| A-D8, A-D9 | `fleet.yaml` 第二份机器事实 ＋ 替用户预判角色 | A | A1 | P-1 |
| A-D10 ~ A-D12 | 悬空 launchd label / 写死旧地址 / TS 版本不一致 | A | A1 | — |
| **A-D13** | **dotfiles 硬编码 studio 地址 12 处**（端点真源第三处失守） | A | A1 | — |
| **A-D14, A-D15** | dotfiles 文档陈述过期 + `tcp-bridge` 的死转发 | A | A1 | — |
| **A-D22** | ⚠ **local-ops `config/aictl/services.yaml` 仍是第三份机器事实**，且 `unit_studio.direct_host` 是**陈旧地址**（登记 `.110` · 实测 `.112`） | A | **A4**（不在 dotfiles 射程内 ⇒ 归批次 4） | — |
| **A-D23** | ⚠⚠⚥ **【2026-11-09 已订正前提并已部分执行】** ⚠ **原判「3 个是 mini 的副本 ＋ 3 个是单元机独有件」** ⇒ ⇒ **实测两个前提都错**：⚠ **(a)** 单元机的 6 个文件**全部**与 **MBP** 上同名文件**逐字节相同**（⚠ 含 `bot-passwords.txt` / `compute-i9-01-ops-password` / `worker-token-109` · ⚠ **MBP 才是正本所在**，⚠ mini 只有 3 个 ＋ `push-url`）⇒ ⇒ **6 个全是副本、无一是独有**；⚠ **(b)** 「单元机无 launchd、无 work-agent 进程」**只查了用户域** ⇒ ⇒ **实测系统域有 3 个 root 级 LaunchDaemon**（`com.local.work-agent.studio-{health,snapshot,omlx}` · ⚠ `/Library/LaunchDaemons/`）⇒ ⇒ **「持有而不消费」仍成立**（⚠ 实测采集器零引用被删的 4 个文件）⇒ ⇒ **T-A19a/b 已执行**（⚠ 4 个文件已移除）⇒ ⇒ **T-A19c（2 个独有性已不成立的文件）待重裁** | A | **A3**（⚠ T-A19a/b ✅ 已实施 · ⚠ T-A19c ⏸ 待重裁） | — |
| **A-D24** | ⚠ **两台 studio 的 work-agent 检出形态不同**：⚠ `studio-01` 是 git 检出但停在 `prep/omo-mudio-20261019` / `8d3daa1c`（≈10-19 · 落后 main 约 3 周）**且工作区脏**（两份 `.bak`）；⚠ `unit-studio-01` **根本不是 git 仓**（只一份文件拷贝）⇒ ⇒ 同一个机器类、**两种「不可溯源」** | A | **A4**（T-A24） | — |
| **A-D25** | ⚠⚠⚥ **两台 studio 的监管面分处【两个 launchd 域】，此前只查了一个域**：⚠ `unit-studio-01` 的 **用户域** `~/Library/LaunchAgents/` 只有 4 个与 work-agent 无关的 plist ⇒ ⇒ **看起来「无监管」**；⚠ **但系统域 `/Library/LaunchDaemons/` 有 3 个 root 级 LaunchDaemon**（`com.local.work-agent.studio-health` · `studio-snapshot` · `studio-omlx`）⇒ ⇒ **监管者一直都在、只是不在用户域**（⚠ `studio-health` 已 `runs = 95` · ⚠ `StartInterval = 900`）⇒ ⇒ ⚠⚠⚥ **「查用户域就判无监管」是一个会重复犯的错**（⚠ 本轮两台机器各犯一次）⇒ ⇒ ⇒ **任何「这台机有没有监管者」的结论，必须同时查 `gui/501` 与 `system` 两个域** | A | **A4**（T-A28/T-A29 的前提订正） | — |
| **A-D26** | ⚠ **`unit-studio-01` 的 code-server 处于「TCP 通但 HTTP 不响应」**：⚠ 监听口确实在（⚠ `lsof` ⇒ `100.124.50.75:3000 (LISTEN)` · ⚠ 本机 `/dev/tcp` 连得开）⇒ ⇒ **但 HTTP 请求发出后 0 字节返回、5 秒超时**（⚠ `curl` ⇒ `Operation timed out ... with 0 bytes received`）；⚠ 进程活着（PID 61341/61342 · ⚠ `runs = 3`）⇒ ⇒ ⚠ **又一次「进程活着 ≠ 服务可用」**（⚠ 比「端口在不在」更深一层：⚠ **端口在 ≠ 服务在应答**）；⚠ **不是本轮删除造成的**（⚠ 进程 20:21:49 启动 · ⚠ 删除在 20:29 · ⚠ 且 code-server 只读 `~/.config/code-server/config.yaml`、⚠ 不碰 `.secrets/`） | A | **A4** | — |
| **A-D27** | ⚠⚠⚥ **【2026-11-09 21:0x 二次订正】** ⚠ **mini 的 WebDAV 分发面当前【不存在服务端】**：⚠ 台账把 `control-01-magpie-webdav` 登记为 `status = "active"`；⚠ **实测 2026-11-09 20:2x~21:0x**：⚠ mini 本机 `100.64.110.118:8090`（⚠ **真绑定口**）PROPFIND = `http=000` · ⚠ 无 rclone 进程 · ⚠ `launchctl list` 无 `com.local.magpie-webdav` 作业 · ⚠ `~/Library/LaunchAgents/` 无该 plist（⚠ **源在 `local-ops/launchd/mini/`· ⚠ `install.sh` 只做软链 ⇒ ⇒ 软链没了 ＝ 没装**）；⚠⚠⚥ **但它 11-09 09:05 还在服役**（⚠ `clash-publish-webdav.log` 实录「✅ 三个场景已发布并回读校验一致」）⇒ ⇒ **不是「一直没跑」，是【跑过之后停了、且现在没人管它】** ⇒ ⇒ ⚠ **重建成本极低**（⚠ rclone 已装 · htpasswd 在 · 数据目录在）⇒ ⇒ ⚠ **台账订正已做**（⚠ fleet-ops PR #7 · `active`→`planned`） | A | **A4**（P-4 的前提订正 · ⚠ 台账已订正 · ⚠ **重建待放行**） | — |
| **A-D28** | ⚠⚠⚥⚠▣ **【假阴性 · 波及面最大的一条】`netstat` 在「父进程是 bash」时【静默返回空的 TCP 表】**：⚠ **实测 mini + 两台 studio 三机全中** —— ⚠ 同一台机、同一条命令：⚠ **`sh -s` ⇒ 90+ 行** · ⚠ `zsh -c` ⇒ **90+ 行** · ⚠ **`bash -c` ⇒ 0 行** · ⚠ **`bash -lc` ⇒ 0 行**；⚠⚠⚥ **表头照打 · stderr 照空 · 退出码 0** ⇒ ⇒ **一个字节的报错都没有** ⇒ ⇒ **端口面被读成「0 个端口在听」**；⚠⇒⇒ **这不是「服务没跑」，是【读不出来】**（⚠ 四态：⚠ **读不到 ≠ 没有**）⇒ ⇒ ⚠⚠⚥ **凡是靠 bash 跑 netstat 的探针/脚本都在报假阴性**；⚠ **仓内幸免**：`studio_facts_collect.py` 用 `sh -s`（⚠ 而 `studio_ledger_anchor_audit.py` 走它 ⇒ ⇒ 官方链路端口面是真的）⇒ ⇒ ⚠ **但正因它没事 ⇒ ⇒ 它看不出自己差点瞎了** ⇒ ⇒ **已钉成合同**（⚠ `RemoteShellChoiceContract` · ⚠ 3 项 · ⚠ 测试 28→31） | A | **A2**（⚠ 观测口径 · ⚠ **已加固**） | — |
| **A-D29** | ⚠⚠⚥ **【2026-11-09 22:0x 根因坐实】`unit-studio-01` 的 omlx 是【进程活着但端口从没起来】**：⚠⚠⚥ **决定性证据＝内核 USB 传输中止事件**（⚠ `log show` ⇒ ⚠ **`2026-11-08 20:55:30.793` kernel: `IOUSBHostFamily: IOUSBHostStream::abortGated: device 1 (My Passport 264F@02200000) endpoint 0x81 stream 17: aborting 1 requests`**）⇒ ⇒ ⚠ **同一毫秒**（⚠ omlx 的 `model_discovery` 最后一条日志是 **20:55:30,832**「Discovered model: Qwen3-0.6B-4bit」⇒ ⇒ **下一个按序就是 `Qwen3-14B-4bit`** —— ⚠ **正是那个指向 `/Volumes/Model` 的符号链接**）⇒ ⇒ ⚠ **设备身份已闭合**（⚠ `/dev/disk6` ＝ **My Passport 264F** · ⚠ USB · ⚠ 1.0 TB ⇒ ⇒ `/dev/disk7` 的 **APFS Physical Store ＝ disk6s1** ⇒ ⇒ **`/Volumes/Model` 就是这块盘**）⇒ ⇒ ⚠ **栈也对得上**（⚠ `sample` ⇒ ⚠ `os_scandir` → **`open$NOCANCEL`** ⇒ ⇒ **不可中断的文件系统 open** ⇒ ⇒ **只有卡住的卷会这样**）⇒ ⇒ ⚠⚠⚥ **结论：USB 盘在 20:55:30 停滞 ⇒ ⇒ omlx 扫到它时永久挂起 ⇒ ⇒ 8000 从没真正起来**（⚠ fd 4 ＝ `*:irdmi` CLOSED ⇒ **它绑过又关了**）· ⚠⚠⚥ **而这台机正是 P-1 裁决的【单位实验网推理主力】** ⇒ ⇒ **它的 omlx 面是空的**（⚠ 该机的推理实际由 splash 8001/8002 承担 · ⚠ `/v1/models` ⇒ 200）⇒ ⇒ ⚠ **「进程活着 ≠ 端口在」的第二例** | A | **A4**（⚠ **根因已坐实** · ⚠ 修复动作待放行） | — |
| **A-D30** | ⚠ **`unit-studio-01` 的 code-server 是【TCP 通但 HTTP 不响应】**（⚠ **原 A-D26 的收敛版**）：⚠ `lsof` ⇒ `100.124.50.75:3000 (LISTEN)`（⚠ **fd 15 归 61342 本人** ⇒ ⇒ **不是僵留的旧实例占着口**）· ⚠ 真连接 ⇒ **ESTABLISHED 成功**⇒ ⇒ **但 HTTP 请求发出后 0 字节返回、5 秒超时**（⚠ `curl` ⇒ `Operation timed out ... with 0 bytes received`）· ⚠⚠⚥ **本机自打同样 0 字节**（⚠ ⇒ ⇒ **不是网络路径问题**）· ⚠ **主线程栈健康**（⚠ `node::SpinEventLoopInternal → uv_run → uv__io_poll → kevent`）· ⚠ **无子进程**（⚠ `pgrep -P 61342` ⇒ 0）· ⚠ **fd 16 ＝ `code-server-ipc.sock` 开着、但全机只有它自己一个端点**（⚠ `lsof` 全机扫 ⇒ **会话层无对端**）⇒ ⇒ ⚠⚠⚥ **根因收窄到「extension host agent 没起来」**（⚠ 当前实例 20:21:49 启动 ⇒ 日志只走到 `Session server listening` ⇒ **从未出现 `Extension host agent started.`** ⇒ ⇒ **也没建自己的 session 日志目录**）· ⚠ **判别式吻合**（⚠ 历史 11 次启动：⚠ **凡有 `Extension host agent started.` 的批次都能应答**、⚠ **没有的都不应答**）· ⚠⚠⚥ **「内存耗尽」这条最强剩余假设被削弱**（⚠ swap **0.00M** · ⚠ pageouts **354**（对 pageins 6.3M）· ⚠ compressor 占 **1.19 GB** · ⚠ `memory_pressure` 自评 **free 32%** ⇒ ⇒ **没到耗尽**）· ⚠ **与 A-D29 不同源**（⚠ fd 完全不碰 `/Volumes/Model`） | A | **A4**（⚠ **根因已收窄到会话层** · ⚠ 最后一步「重启复现」待放行） | — |
| 1.5 | `health.py` 假阴性 + `node_id` 串机 | A | A2 | — |
| 1.6 | 凭据外泄 **C-1 / C-2 / C-3**（C-3 为 git 内泄） | A | A3 | — |
| 1.3 | studio-01 权限不齐（644 含 secret/password） | A | A3 | — |
| 1.3 | unit-studio-01 整机带出 `.secrets/` | A | A3 | — |
| 1.3 | studio-01 **4 个 plist 存在但全未加载**（不是「服务不可用」—— cron 哨兵 ＋ 脱离式 supervise 已兜底） | A | A4 | — |
| 1.3 | studio-01 哨兵脚本**身份注释污染**（写 `unit-studio-02`） | A | A4 | — |
| **A-D20** | ⚠⚠⚥ **studio-01 的 omlx 有【两个互相打架的监管者】**：⚠ cron 哨兵（用户级 · 60s · 靠 `lsof` 判活）拉起了唯一活着的实例；⚠ **root 级的 system LaunchDaemon**（`KeepAlive{SuccessfulExit=false}` ＋ `ThrottleInterval=30`）**永远抢不到那个端口** ⇒ ⇒ **每 30 秒失败重试**（⚠ 实测 `runs = 277` · `last exit code = 3` · 65 秒内新增 2 次 `Address already in use`）⇒ ⇒ **`mlx.error.log` 已 3.98 MB 且仍在涨**（⚠ 无轮转）〔T-A20 实测〕 | studio-01 的 `/Library/LaunchDaemons/` ＋ crontab | A4 | P-5 |
| **A-D21** | ⚠⚠⚥ **监管面的失败【不留痕】**：⚠ crontab 那一行是 `... ensure-studio-services.sh >/dev/null 2>&1` ⇒ ⇒ **哨兵失败多少次，日志里一个字都没有** ⇒ ⇒ **11-07 那 37 小时的空窗至今查不出原因**（⚠ 三条证据链分别被「无日志」「非 root 不可见」「被丢弃」挡住）⇒ ⇒ **观测缺陷比服务缺陷更致命**〔T-A20 实测〕 | studio-01 的 crontab ＋ 哨兵脚本 | A4 | — |
| 1.3 | studio-01 **日志无上界**（`mlx.error.log` 3.8 MB）+ keepwarm **401** 与**钥匙串未解锁跳过** | A | A4 | — |
| 1.3 | unit-studio-01 splash 脚本仓外 + 硬编码绝对路径 + 旧 `run-splash.sh` 撞端口 | A | A4 | — |
| 1.3 | 运行态 release 无 manifest/SHA 溯源；unit-studio-01 的 work-agent 不是 git 仓 | A | A4 | — |
| 1.3 | studio-01 dotfiles 落后 21 提交 | B | B1 | — |
| 1.3 | unit-studio-01 完全没有 dotfiles 仓 | B | B2 | — |
| 1.3 | studio-01 ClashConfig 双源并存 | B | B1 | — |
| 1.3 | unit-studio-01 mihomo 原生目录 vs ClashX Meta 布局 | B | B2 | P-3 |
| 1.3 | iCloud 备份通道已被冲突副本污染 | B | B3 | — |
| 1.3 | studio-01 残留面（`.orig` 一整套、`.bak-*`、旧 release、`magpie-tui.out` 989KB 不轮转） | B | B3 | — |

---

## 4. 层 A：事实层任务清单

> 每条：**仓** / **机器** / **验收判据** / **回退方式**。全部为只读或台账写，**不动运行时**。

### A1 — 台账订正（可立即做，零运行时风险）

| ID | 仓 | 机器 | 动作 | 验收判据 | 回退 |
|---|---|---|---|---|---|
| **T-A01** | fleet-ops | mini | `hosts.toml`：`unit-studio-01` 的 `notes` 补 2026-11-08 实测（tailnet `100.124.50.75`、在役 8000/8001/3000/7890/9090）；`studio-01` 的 `notes` 补 gui 域缺失、无免密 sudo、launchd 哑火 | `python3 tools/inventory_gen.py --write` 后 `git diff --stat` 仅 `inventory/hosts.toml` + `generated/*`；**校验命令用 `python3 tools/inventory_gen.py --check`（校验 + 比对 `generated/` 是否与清单同步，退出码 0）** —— ⚠ `fleetlib.validate()` 是**库函数不是 CLI**，别写成 `fleetlib.py validate` | `git revert <commit>`；生成物由 `inventory_gen.py` 重新生成即可复原 |
| **T-A02** | fleet-ops | mini | `hosts.toml`：`studio-01` 别名表**移除** `studio-02*` / `unit-studio-02*` 历史错名；保留它们的地方改为在 `notes` 里写明「历史错名，已废弃，见 §X」 | `grep -c 'unit-studio-02' inventory/hosts.toml` = 0（`notes` 除外）；`generated/ssh_config.fleet` 里不再生成 `Host studio-02` 块 | 同 T-A01 |
| **T-A03** | work-agent | mini | `config/machine-anchors.json`：修 unit-studio-01 的 tailscale 端点（`100.90.191.45` → `100.124.50.75`）；修 studio-01 的 `endpoints.others`（删 `192.168.31.167`，加 `192.168.77.103`）与 `hostname`（`xiamingacStudio` → `studio-01`）；每条补 `measured_at` | `python3 -c "json.load(...)"` 通过；`scripts/ports_ledger_reconcile_audit.py --json` 报 `aligned`（或明确列出剩余红项及原因） | `git revert` |
| **T-A04** | work-agent | mini | `config/assets.json`：`unit-studio` 条目 role 改为与现场一致（推理栈**已部署**：omlx 8000 / splash 8001 / code-server 3000 / mihomo 7890·9090），补 `observed_at=2026-11-08` 与 `mac`/`io_platform_uuid` 实测值 | 同上 JSON 校验；对账脚本 `aligned` | `git revert` |
| **T-A05** | work-agent | mini | `config/ports.json`：补 unit-studio-01 的 8000/8001/7890/9090 与 studio-01 的 3425/3437/8000/7890；**8001 标 `bind=100.124.50.75` 且 `status=inactive`/`active` 按实测**，并显式写「无鉴权 ＋ `--allowed-host *`」的风险注记 | 对账脚本逐条判定为绿/信息，**无红项** | `git revert` |
| **T-A06** | dotfiles | mini（直推 main） | `sharedconf/ClashConfig/fleet.yaml`：**删除机器事实字段**（`ip` / `ts_ip` / `services` 端口清单）改由 fleet-ops 生成或标注「机器事实见 fleet-ops/hosts.toml」；保留 Clash 场景/组映射 | `grep -nE '^\s+(ip\|ts_ip):' fleet.yaml` 中 studio 相关条目为空；`build.py` 仍能生成三份 dist（`bash build.py --check` 通过） | `git revert`（dotfiles 直推 ⇒ 用 `git revert` 或 `git reset --hard <prev>`） |
| **T-A07** | dotfiles | mini（直推 main） | **硬编码 studio 地址收敛**：12 处 `100.74.244.58`（`bin/tcp-bridge.py`、`bin/desktop-task-worker.py`、`menubar/projector.py`、`menubar/hub.30s.sh`、`menubar/parts/sync-magpie-cluster.py`、`menubar/parts/magpie-metrics-stat.py`、`dot/hosts/macbook-pro-brew/zshrc` ×3）改为**从单一处派生**（读 fleet-ops 生成的端点，或读本机 `.host`/配置），不再逐处写死 | 全仓 `grep -rn '100\.74\.244\.58' --exclude-dir=.git .` **只命中文档/注释**，代码路径 0 命中；端点变更后这些脚本能自动跟随（用一次改值演练验证） | `git revert`（dotfiles 直推） |
| **T-A08** | dotfiles | mini（直推 main） | **陈旧陈述与死转发订正**：① `docs/SYNC-MATRIX.md:104` 写「Studio 没有 `dot/hosts/studio-01/` 目录 → `apply.sh` 直接报错退出」⇒ **实测已过期**（目录存在、`--print-map` 可跑），改为反映现状并注明依据；② `bin/tcp-bridge.py` 的 `11234 → 100.74.244.58:1234` 指向 studio-01 **当前不存在的** LM Studio ⇒ 标注为「按需启用」或移除 | `grep -n 'dot/hosts/studio-01' docs/SYNC-MATRIX.md` 的表述与实测一致；`tcp-bridge.py` 中 `11234` 条目有明确启用条件 | `git revert` |
| **T-A09** | work-agent | mini | 新增只读脚本 `scripts/studio_facts_collect.py`：经 SSH 采集两台 studio 的「身份 + 监听 + 监管 + 三仓 HEAD」四项，输出 JSON，**只报存在性与权限，绝不回显凭据值** | 对两台 studio 各跑一次成功产出 JSON；脚本源码里 grep 不到 `secret`/`password`/`token` 的取值语句 | 删除脚本文件即可（新增文件无副作用） |
| **T-A10** | work-agent | mini | 在 `scripts/daily_readings.py` 的 `AUDIT_REGISTRY` 登记 T-A09 的采集 + 一条新审计「studio 台账锚点 vs 实测」 | 次日日读清单里出现该条目且 `verdict` 可判 | `git revert` |

> **A1 的门禁**：T-A01~T-A10 全部完成后，跑 `python3 scripts/ports_ledger_reconcile_audit.py --json`，**必须 `verdict=aligned` 或只剩有明确说明的黄/红项**（不得有「读不到→折成没漂移」的情况）。此判据不过，层 A 不放行。

### A2 — 巡检口径修正（只改观测代码，不动被观测机）

| ID | 仓 | 机器 | 动作 | 验收判据 | 回退 |
|---|---|---|---|---|---|
| **T-A11** | work-agent | mini（代码）+ unit-studio-01（实测验证） | `ops/studio/health.py`：① omlx 探针支持**带鉴权**（从本机 600 的 `~/.omlx/admin_api_key` 读，走 stdin/文件，**不入 argv、不回显**）；无 key 时 payload 明确标 `AUTH_REQUIRED_OR_UNREACHABLE` 而**不是** `NOT_RUNNING_OR_UNREACHABLE`；② `node_id` 改为**从 `config/studio.json` 读取**，不再硬编码 `ai-infer-01` | 在 unit-studio-01 上跑 release 里的 `health.py`：回执 `service.status` 能区分「401 需鉴权」与「端口不通」；回执 `node_id` = 该机实际 id；**两份实现（有界读）判据同时钉住** | `git revert`；release 侧靠 `build-release.py` 重建新 release id（**不覆盖旧 release**） |
| **T-A12** | work-agent | mini | `ops/studio/health.py` 与 `scripts/_bounded_read.py` 的**有界读判据统一**：抽成一处可测断言，两份实现各跑同一组判据 | `pytest tests/ -k bounded`（或等价选择器）全绿；两份实现判据表一致 | `git revert` |
| **T-A13** | work-agent | mini | `ops/studio/build-release.py`：release 目录**写 manifest**（文件清单 + SHA256），并在 `install-*.py` 侧校验 | 新建一个 release 后，目录下有 `release-manifest.json`；任一文件字节改动后校验脚本报红 | `git revert`；新 release 目录直接删除（旧 release 不受影响） |

### A3 — 凭据与权限边界（**写动作，需放行**）

| ID | 仓 | 机器 | 动作 | 验收判据 | 回退 |
|---|---|---|---|---|---|
| **T-A14** | — | unit-studio-01 | **轮换 C-1**：mihomo controller `secret` 换新（随机生成，本机只落 600 文件）；重载 mihomo 使其生效 | 新 secret 访问 `127.0.0.1:9090` 返回 200；**旧 secret 返回 401**；新 secret 文件权限 600 | 恢复旧 `config.yaml` 备份（`.bak-<ts>`）并重启 mihomo ⇒ 旧 secret 恢复生效 |
| **T-A15** | — | mini + MBP | **轮换 C-2**：WebDAV 分发面口令换新；mini 与 MBP 各自更新本地 `~/.config/clash.meta/webdav.creds`（600） | 新口令发布/拉取成功（mini 发布回读校验一致；MBP `clash-pull-webdav.sh --check` 报「已是最新」）；**旧口令 401** | 恢复旧 `webdav.creds` 备份 ⇒ 旧口令恢复；服务端保留旧用户至验证通过后删除 |
| **T-A16** | dotfiles | studio-01 + mini | **轮换 C-3（magpie key，git 内泄）**：① 在 studio-01 的 magpie 服务端**换新** API key；② dotfiles 的 `dot/hosts/macbook-pro-brew/zshrc`（2 处 alias）与 `bin/desktop-task-worker.py` 里的明文 key 改为**占位符**（`${MAGPIE_API_KEY}`）＋ 运行时从本机 600 文件读；③ 同步更新 mini/MBP 上引用该 key 的本地配置 | 新 key 能正常调用 `100.74.244.58:3425/v1`；**旧 key 返回 401**；dotfiles 全仓 `grep 'sk-magpie-key-'` **0 命中**；`desktop-task-worker.py` 不再含字面量 | key 侧：服务端恢复旧 key 备份即回；代码侧：`git revert`（dotfiles 直推）。⚠ **git 历史里的那串 key 视为永久失效，不洗历史** |
| **T-A17** | — | unit-studio-01 | 权限收紧：`~/.config/mihomo/config.yaml` 644→600；`~/.config/code-server/config.yaml` 644→600（若 code-server 需读，按其服务账号另行定） | `ls -l` 显示 600；**服务重启后功能正常**（mihomo 7890/9090 在听；code-server 3000 仍返回 302→登录） | `chmod` 回原值 |
| **T-A18** | — | unit-studio-01 | `.secrets/` 处置：清点 `~/Project/work-agent/.secrets/` 6 个文件的**用途与消费方**，产出「保留 / 轮换 / 移除」清单 | 清单成文；每项有明确处置结论 | 本任务**只清点不删** ⇒ 天然可回退 |
| **T-A19** | — | unit-studio-01 | 按 T-A18 结论执行凭据轮换/移除（**删除类动作须单独放行**） | 旧凭据在服务端失效（各服务返回 401/拒绝）；本机对应文件不存在或为空 | 从轮换前备份恢复（**备份本身是新的风险源**，须 600 + 事后删除） |

> ⚠ **T-A14/T-A15/T-A16 的次序**：先轮换服务端 → 再换客户端 → 最后验旧值失效。**不得**先删旧值后配新值。

### A4 — 监管面（**高风险，逐条放行**）

| ID | 仓 | 机器 | 动作 | 验收判据 | 回退 |
|---|---|---|---|---|---|
| **T-A20** | work-agent | studio-01 | ⚠⚠⚥ **已实施（只读诊断）** —— ⚠ **触发源＝2026-11-07 06:09 关机 ＋ 07:02 重启**（`last` ＋ `kern.boottime` ＋ 日志时间戳三者吻合）；⚠ **但结论改判**：`mlx.log` 首行 `[2026-11-08 20:24:01] Starting oMLX on 0.0.0.0:8000...` **是 cron 哨兵自己的 echo** ⇒ ⇒ **那是【哨兵第一次成功】，不是「自愈」**；⚠ **决定性反证**：`mlx.log`／`mlx.error.log`（⚠ 所有监管者唯一的输出口）在 **11-07 06:09:39 → 11-08 20:24:05** 之间**零输出** ⇒ ⇒ **37 小时里 omlx 一次都没起来**；⚠ **顺带查出两个新病**：A-D20（两个监管者抢端口 ⇒ 每 30 秒失败重试 ⇒ 日志 3.98 MB 且仍在涨）＋ A-D21（监管面失败不留痕 ⇒ 37 小时空窗查不出原因） | ✅ **交付物**：`docs/2026-11-08-STUDIO-OMLX-SUPERVISOR-DIAGNOSIS.md`（⚠ 12 条证据 ＋ 时间线 ＋ 「已查明 / 未查明」分栏 ＋ 两条互斥修法路线）⇒ ⇒ **验收判据已满足**（⚠ 且比原判据多给了一层：⚠ 原判据预设「自愈有效性已实证」，⚠ 实测**证伪**了它） | 只读诊断 ⇒ 无需回退（⚠ **两台 studio 状态一个字都没改**） |
| **T-A21** | dotfiles | studio-01 | ⚠⚠⚥ **前提已被 T-A20 改判 ⇒ 措辞作废**（⚠ 原文是「保住自愈（不是恢复自愈）」⇒ ⇒ **自愈从未被实证** ⇒ ⇒ 现在要保住的是【一个 37 小时没生效过的机制】）⇒ ⇒ **① 先补观测再谈保住**（⚠ 见 T-A28）；② 哨兵脚本头部 `# 24/7 Service Sentinel for unit-studio-02 (headless resilience)` 的**身份注释订正**为 studio-01（这正是 A-D4 身份污染的源头）；③ 哨兵判活用的是 `lsof -nP -iTCP:8000 -sTCP:LISTEN` —— ⚠ **它只认「有没有人在听 8000」⇒ ⇒ 会被任何占着 8000 的东西骗过**（⚠ T-A20 实测：⚠ 这正是 37 小时空窗的三种可能之一）⚠ ⇒ 须在脚本里写明「omlx 必须以本用户运行」这一前提（实测成立：`omlx-server`/PID 19702/USER=xiamingxing）；④ `mlx.log` 的 `--host 0.0.0.0` 绑定决策留档 | 脚本头部注释与主机名一致；脚本内含「lsof 只见本用户」＋「判活会被占端口者骗过」两条前提说明；**不改任何监听行为**（不把 `--host` 收窄，避免影响 3425/3437 同机共存）；⚠ **判活语义的改造归 T-A28/T-A29**（⚠ 那是行为改动 ⇒ 须放行） | 恢复脚本 `.bak-<ts>`；注释改动无运行时影响 |
| **T-A22** | work-agent / dotfiles | studio-01 | **清理悬空与错名**：`com.local.omlx-port-forward`（磁盘无 plist）删除残留引用；`com.local.work-agent.studio-proxy` 的 `192.168.31.237` 改为从 `hosts.toml` 派生的当前地址；`com.user.omlx-smart-gateway` 若确认不存在则从文档/清单移除；⚠ 4 个**存在但未加载**的 plist（`ai.multica.daemon` / `com.google.GoogleUpdater.wake` / `com.user.mount-shared-disks` / `com.yetone.magpie.serve`）逐个定性：启用 / 归档 / 删除（**不默认启用** —— cron 哨兵已在兜底） | 全仓 grep `192.168.31.237` 于 studio 相关上下文**无命中**；`launchctl list` 中无悬空 label；4 个 plist 各自有一句定性结论落纸 | `git revert`；plist 恢复 `.bak-<ts>` |
| **T-A23** | dotfiles | unit-studio-01 | **splash 启动脚本归仓**：`~/.local/bin/serve-splash-qwen27b.sh` 移入 dotfiles（参数化：模型目录/端口/绑定地址走配置，不再硬编码 `app-splash-mac26-arm64@8` 与绝对路径）；`com.user.splash-server.plist` 改指向仓内副本；**旧 `run-splash.sh` 移走**（会以 `0.0.0.0:8001` 撞现役端口） | 重启后 8001 仍**只绑 `100.124.50.75`**（`netstat` 确认）；`~/.local/bin/` 下不再有 `run-splash.sh` | 恢复 `~/Library/LaunchAgents/com.user.splash-server.plist.bak-<ts>` 并 `launchctl bootstrap` 回旧脚本 |
| **T-A24** | work-agent | unit-studio-01 | **运行态可溯源**：`~/Project/work-agent` 不是 git 仓 ⇒ 改为从 mini/fleet 拉取的真仓；部署记录写清 commit | `git -C ~/Project/work-agent rev-parse HEAD` 可执行且能在 fleet 侧查到该 commit；`~/.local/share/work-agent/releases/<id>/` 有 manifest（承接 T-A13） | 保留旧目录为 `.bak-<ts>`，不删；切回旧目录即可 |
| **T-A25** | work-agent | studio-01 | **运行态可溯源**：同样把 `~/Project/work-agent` 纳入真仓管理（当前 4 项在途，含 2 个未跟踪 `.bak-20261103-115429`） | 该目录 `git status` 干净或仅剩已解释项；能读出 HEAD | 同上 |
| **T-A26** | dotfiles | studio-01 | **日志无上界**：`mlx.error.log` 已 **3.8 MB**、`keepwarm.log` 240 KB、`health.log` 194 KB，**全部无轮转**（`mlx.error.log` 20:39 仍在写）⇒ 加轮转（`newsyslog` 或仓内既有约定） | 每个日志文件大小有上界；轮转配置成文；轮转后服务仍正常（8000/3425/3437 在听） | 移除轮转配置；`.gz` 旧文件保留 |
| **T-A27** | dotfiles / work-agent | studio-01 | **keepwarm 的两个缺陷**：① `HTTP Error 401: Unauthorized` ⇒ keepwarm 探 omlx **不带 key**（与 T-A11 的 `health.py` 同源）⇒ 合并修复；② `钥匙串里没有 fleet-ops/magpie-gateway(钥匙串未解锁?),本轮跳过` ⇒ **无人登录 ⇒ 钥匙串锁住 ⇒ keepwarm 事实上长期跳过** ⇒ 决策：改成不依赖钥匙串的凭据来源，或接受跳过并留档 | keepwarm 不再返回 401；钥匙串跳过要么被消除、要么被显式记为「已知限制」 | 恢复脚本 `.bak-<ts>` |

> ⚠ **风险已下调（相对初稿）**：初稿把「studio-01 的 omlx 无监管者、重启后能否自愈未知」列为本轮最高风险。**实测推翻**：哨兵 `Starting oMLX` 痕迹与进程 lstart 完全吻合 ⇒ **自愈在 20:24 已被现场实证**。因此 T-A21 由「恢复自愈」改为「**保住自愈 + 治身份注释 + 加日志轮转**」，**不再需要 kill 进程做破坏性验证**（已有实证，代价高于收益；如仍要复测，须单独放行）。

> ⚠⚠⚥⚠§ **⚠⚠⚥ T-A20 之后：上面那段「风险已下调」的前提被改判**（⚠ **2026-11-08 22:30~23:00 实测**）—— ⚠ 「自愈在 20:24 已被现场实证」**不成立**（⚠ 那一句是 cron 哨兵自己的 echo ⇒ ⇒ 是【哨兵第一次成功】；⚠ 且 **37 小时里 omlx 一次都没起来**）⇒ ⇒ **风险不是「下调」，是【换了一种形态】**：⚠ 从「无监管者」变成「**有监管者，但它 37 小时没生效，而且失败不留痕**」⇒ ⇒ ⇒ ⇒ **观测缺口比服务缺口更致命**（⚠ A-D21）⇒ ⇒ **T-A21 的「保住自愈」措辞作废**（⚠ 先补观测，再谈保住）⇒ ⇒ ⚠ **并且新查出 A-D20：两个监管者抢同一个端口 ⇒ 每 30 秒失败重试 ⇒ 日志还在涨**。

| **T-A28** | dotfiles | studio-01 | ⚠ **先补监管面的观测**（⚠ 只加观测、不改行为）：① 哨兵**判活结果落盘**（⚠ 记「判活成/败 ＋ 当时看到的占用者」）；② ⚠ **破掉 crontab 的 `>/dev/null 2>&1`**（⚠ 让它失败时能出声）；③ 哨兵判活**认身份不认端口**（⚠ 见 T-A21 ③） | 哨兵每次执行都留下一条记录；判活失败时能看到「当时是谁占着 8000」 | 低（⚠ 只加观测） | `git revert`；crontab 行恢复原样 |
| **T-A29** | work-agent / dotfiles | studio-01 | ⚠⚠⚥ **止住 30 秒重试风暴（A-D20）**：⚠⚠ **两条互斥路线 ⇒ 需用户裁决（P-5）** —— ⚠ **甲**：留 daemon、撤 cron 哨兵（⚠ 需 sudo · ⚠ 要重做 `KeepAlive` 语义 · ⚠ launchd 无「判活」原语 ⇒ 需 wrapper）⚠ **乙**：留 cron 哨兵、撤 daemon（⚠ 需 sudo · ⚠ `launchctl bootout system/...`）⚠ **两条都解决不了那 37 小时**（⚠ 那是 T-A28 的活） | `launchctl print system/com.local.work-agent.studio-omlx` 不再 `spawn scheduled`；`mlx.error.log` 不再以 30 秒/次的速度增长；⚠ **omlx 仍只跑一个实例且端口 8000 仍在听** | 中（⚠ 动 launchd / crontab ⇒ 需 sudo ⇒ 需放行） | ⚠ daemon 侧：`~/Library/Application Support/WorkAgent/backups/` 里有 **3** 份 10-19 的 plist 备份 ＋ 重新 `bootstrap`；⚠ crontab 侧：恢复原行 |
| **T-A30** | work-agent | mini | ⚠ **把「监管者的自愈能力」变成机检**：⚠ ⚠ **判据＝「哨兵或 daemon 在【上次被拉起之后】留下过一次【成功启动】的痕迹」**（⚠ **不是**「端口现在在听」——⚠ 那正是 T-A21 ③ 那个**被骗过**的判活）⚠ ⇒ ⇒ **口径与 `studio_ledger_anchor_audit` 同族**（⚠ 读到 ≠ 生效 ⇒ ⇒ 「端口在」不等于「它是被监管者拉起来的」） | 采集器新增「监管面成功痕迹」一项；⚠ 与实测日志对齐后能指出「上一次自愈成功是什么时候」 | 低（⚠ 只读 + 判定在 payload 里） | `git revert` |

---

## 5. 层 B：配置层任务清单

> 层 B 的前置门禁：**层 A 全部验收通过**（尤其 A1 的 `aligned` 判据与 T-A11 的巡检口径修正）。层 B 的每一批都是**写动作**，逐批放行。

### B1 — studio-01 接入配置治理

| ID | 仓 | 机器 | 动作 | 验收判据 | 回退 |
|---|---|---|---|---|---|
| **T-B01** | dotfiles | studio-01 | **同步落后 21 个提交**（注意：本机 `dot/hosts/studio-01/` **已存在**、`apply.sh --print-map` **已可跑** —— 缺口是**提交落后**，不是「未纳入农场」）：`git fetch origin && git log --oneline HEAD..origin` 逐条看冲突面；先 `--dry-run` 的方式确认，再快进/变基 | `git -C ~/dotfiles status` 干净；`HEAD` = `origin/main` 的 `696615f` 之后（含三分离改造与 `magpie serve` 修复）；`sharedconf/ClashConfig/ssot/` 出现 | 同步前 `git bundle create ~/dotfiles.bak-<ts>.bundle --all`；异常时 `git reset --hard <同步前 SHA>` |
| **T-B02** | dotfiles | studio-01 | **消双源**：iCloud `SharedConf/ClashConfig/` 里那份自带 `.git` 的副本**只读导出留档**（含 `config.yaml`/`ssot/`/`dist/`，**脱敏后**），然后从 iCloud 删除该目录，让 iCloud 只保留 `ClashConfig-backup/` | 导出物留档在 studio-01 本机 + 归档进本仓 `docs/`（脱敏版）；iCloud 上 `SharedConf/ClashConfig/` 不存在，`SharedConf/ClashConfig-backup/` 存在且**无 `.git`** | 导出物未删前可反向拷回 iCloud；导出物本身是备份 ⇒ 天然可回退 |
| **T-B03** | dotfiles | studio-01 | **装 mihomo**（studio-01 现在 7890/9090 全关）：装 `/opt/homebrew/bin/mihomo`（对齐 unit-studio-01 的形态）＋ 落 `~/.config/mihomo/` 目录结构 | `mihomo -v` 可执行；`~/.config/mihomo/` 存在且权限 700/600 | Homebrew 卸载即可回到「无代理」状态；配置目录可整体删除 |
| **T-B04** | dotfiles | studio-01 | **接入 WebDAV 拉取**：落 `~/.config/mihomo/webdav.creds`（600，含 `WEBDAV_USER/PASS/BASE`）＋ `~/.config/mihomo/credentials.yaml`（600，含 `CLASH_API_SECRET`）；跑 `clash-pull-webdav.sh`（`CLASH_META_DIR=~/.config/mihomo`） | 拉取后 `~/.config/mihomo/config.yaml` 的 sha256 与 WebDAV 上一致；`netstat` 见 7890/9090 LISTEN；`curl -x 127.0.0.1:7890` 出网 200 | 脚本自带 `.bak-<ts>` 备份 ⇒ 恢复备份即可；删除 `~/.config/mihomo/` 回到无代理状态 |
| **T-B05** | dotfiles | studio-01 | **拉取生效**的幂等性验证：连跑两次 `clash-pull-webdav.sh`，第二次必须报「已是最新」且**不重启**内核 | 第二次日志含「已是最新」，`mihomo` PID 不变 | — |
| **T-B06** | dotfiles | studio-01 | cron 化：`clash-pull-webdav.sh` 定时（如 `09:20`/`21:20`，与 MBP 对齐）＋ 每日 `--check` 巡检 | `crontab -l` 见两条；次日 `--check` 日志报「已是最新」或列出差异 | `crontab` 恢复 `.bak-<ts>` |

### B2 — unit-studio-01 接入配置治理

| ID | 仓 | 机器 | 动作 | 验收判据 | 回退 |
|---|---|---|---|---|---|
| **T-B07** | dotfiles | unit-studio-01 | **首次落地 dotfiles**：该机**无 dotfiles 仓** ⇒ 从 mini 的裸仓克隆（`mini-ts:.git-remotes/dotfiles.git`），路径 `~/dotfiles`，与其它机同构。⚠ **同时必须在 dotfiles 新增 `dot/hosts/unit-studio-01/` 目录**（上游**没有**该目录 ⇒ `apply.sh` 会因 `no host dir` **直接报错退出**） | `git -C ~/dotfiles rev-parse HEAD` = `696615f` 或其后代；`git status` 干净；`bash ~/dotfiles/bin/apply.sh --print-map` **退出码 0**（不再报 `no host dir`） | 本任务前该路径不存在 ⇒ 撤除克隆即回到未接入态；新增的 host 目录由 `git revert` 撤除 |
| **T-B08** | dotfiles | unit-studio-01 | **收敛 mihomo 目录形态**：该机已用 mihomo 原生 home `~/.config/mihomo/`（**没有 ClashX Meta 应用**）⇒ 统一采用**原生形态**（`CLASH_META_DIR=~/.config/mihomo`），**不装 ClashX Meta GUI** | 拉取脚本解析出的生效路径 = `~/.config/mihomo/config.yaml`；7890/9090 仍 LISTEN | 保留现有 `~/.config/mihomo/config.yaml.bak-<ts>`；必要时还原 |
| **T-B09** | dotfiles | unit-studio-01 | **接入 WebDAV 拉取**：落 `~/.config/mihomo/webdav.creds` + `credentials.yaml`（600）；跑拉取 | 同 T-B04 | 同 T-B04 |
| **T-B10** | dotfiles | unit-studio-01 | ⚠ **凭据范围裁决后的落地**：该机是否使用与 mini/MBP 相同的节点凭据，取决于待拍板项 **P-3**。在 P-3 未决前，**只落分发链路，不落真凭据** | `credentials.yaml` 存在但**不含**真 uuid/secret（或含占位）；拉取脚本可跑通结构校验 | 删除该文件即回到未接入态 |
| **T-B11** | dotfiles | unit-studio-01 | cron 化拉取（同 T-B06） | 同 T-B06 | 同 T-B06 |

### B3 — iCloud 退为只写备份（**排在最后**）

| ID | 仓 | 机器 | 动作 | 验收判据 | 回退 |
|---|---|---|---|---|---|
| **T-B12** | dotfiles | mini | 在 `clash-backup-icloud.sh` 侧确认写入目标**只有** `SharedConf/ClashConfig-backup/`；新增**只写**断言（脚本不得再从 iCloud 读回配置） | 脚本源码 grep 不到从 `SharedConf/ClashConfig/`（非 backup 目录）读配置的语句；`build.py` 的 lint 门禁红过一次 | `git revert`（dotfiles 直推） |
| **T-B13** | dotfiles | 两台 studio | **只读导出留档**：把两台 studio 上 iCloud `SharedConf/ClashConfig/` 的现状**只读导出**（内容 + 清单 + 时间戳），**脱敏**（凭据占位化）后归档进本仓 `docs/` | 导出物成文（含「导出于何时、来自哪台机、清单是什么」）；导出过程**无任何写动作** | 只读 ⇒ 无需回退 |
| **T-B14** | dotfiles | 两台 studio | **清理 iCloud 旧通道**：把 `SharedConf/ClashConfig/` 改名为 `SharedConf/ClashConfig-legacy-<ts>/`（**不直接删**），让备份脚本写入 `ClashConfig-backup/` | iCloud 上 `SharedConf/` 下只剩 `ClashConfig-backup/`（只写）与 `ClashConfig-legacy-<ts>/`（历史留存）；备份脚本在 `ClashConfig-backup/` 落新文件 | 重命名回去即可（保留期 ≥ 2 周后再议删除） |
| **T-B15** | dotfiles | 两台 studio | **备份通道去污染**：`ClashConfig-backup/` 里的 iCloud 冲突副本（`build 2.py`、`ssot 2/`、`README 2.md` 等）**清点并归档**（移入 `archive/`），只保留单一命名 | `ClashConfig-backup/` 内无 `* 2.*` / `* 2/` 类冲突副本；清单成文 | 冲突副本移入 `archive/` 仍在本目录树内 ⇒ 可回退 |
| **T-B16** | — | studio-01 | **残留面收敛**：`~/.config/studio-setup-backup-20261023/`（一整套 `.orig`）、`~/.omlx/settings.json.bak-*`、`~/.config/magpie/` 7 个 `.bak*`、3 个更旧 release 目录 —— 先**只读清点 + 归档**，**删除单独放行** | 清点表成文（每个残留的用途、体积、最后修改时间） | 归档 ⇒ 可回退 |
| **T-B17** | dotfiles | studio-01 | **日志轮转**：`magpie-tui.out`（989 KB，靠脚本自截断而非轮转）改成标准轮转 | `newsyslog` 或等价配置存在；文件大小有上界 | 恢复原脚本 |

---

## 6. 分批放行顺序

| 批次 | 内容 | 风险 | 放行门槛 |
|---|---|---|---|
| **批次 0**（可直接做） | 本方案文档入仓；T-A09/T-A10（只读采集脚本 + 日读登记）；A2 批次里只改观测代码的部分（T-A11/T-A12/T-A13） | 零运行时风险（只影响本仓与只读采集） | 无需放行 |
| ✅ **批次 1**（台账写）**2026-11-09 已实施** | T-A01 ~ T-A08（⚠ 全部 8 条一起放行 · ⚠ 实施账见 **§11.9**） | 低（只改台账与生成物，不影响运行时）；**T-A06 与 T-A07 已单独确认并实施** | 层 A 内部 |
| **批次 2**（凭据与权限） | T-A14 ~ T-A19 | 中（动凭据/权限/远端文件） | 逐条放行；T-A18 只清点、T-A19 才删 |
| **批次 3**（监管面） | T-A20（触发源诊断·只读）✅ → **T-A28（监管面补观测）✅** → **P-5 裁决 ✅** → **T-A29（止住 30 秒重试风暴）✅（⚠ 风暴已自愈 ⇒ 改成结构性收口）** → T-A21（治注释与前提）（⚠ **哨兵身份注释与两条前提已在 §11.16 随 T-A28 一并订正**）→ T-A22/T-A23（清理归仓）→ T-A24/T-A25（可溯源）→ T-A26/T-A27（日志轮转 + keepwarm） | ⚠⚠⚥ **中 → 高**（⚠ T-A20 查出【两个监管者抢同一个端口】⇒ ⇒ 风暴**仍在继续**⇒ ⇒ **日志仍在涨**）⇒ ⇒ ⚠⚠⚥ **§11.16 订正：风暴已于 11-09 13:53:40 自愈（2066 条 `Errno 48`）** | ⚠ T-A20 交触发源结论（✅ 已交，⚠ 且**改判了一条前提**）；⚠ **T-A29 需 P-5 裁决**（✅ 已裁）；⚠ **不做破坏性自愈复测**（⚠ 自愈**从未被实证** ⇒ ⇒ 若要复测 ⇒ ⚠ **须单独放行**）；⚠ T-A23 单独放行 |
| **批次 4**（层 B 分发） | T-B01 ~ T-B11 | 中（改配置、重启代理内核） | **层 A 全部验收通过**；T-B10 依赖 P-3 裁决 |
| **批次 5**（iCloud 退只写） | T-B12 ~ T-B15 | 中（动 iCloud 目录名 ⇒ 影响其他已同步设备） | 批次 4 通过；**必须先做 T-B13 只读导出** |
| **批次 6**（残留清理） | T-B16（删除部分）、T-B17 | 低但不可逆 | 单独放行 |

> ⚠ **批次 5 的连带风险**：iCloud `SharedConf/` 是**多设备共享容器**。改名前必须确认没有第三台设备（如家人 MBP、`embp2014`）也在读写它；本轮探针只覆盖了两台 studio 与 mini/MBP。

---

## 7. 待拍板项（本轮不代定）

### P-1 · `unit-studio-01` 的角色（用户裁决，本方案留空）

已备事实（供裁决）：该机**同时**是
① 推理节点（omlx 8000 在役，16G 模型在内置盘 `~/.local/share/work-agent/models/`）、
② Web IDE 控制面（code-server 3000 在役，有登录会话）、
③ Tailscale 出口 / 代理跳板（mihomo 7890·9090 在跑，本机有 gui 域 ⇒ 有人用）、
④ splash 推理服务（8001，只绑 tailnet）。
候选角色：推理节点 / studio-01 替补热备 / 单位实验网推理主力 / 开发编译机。

**该裁决阻塞的条目**：
- T-A06 的 `fleet.yaml` 角色字段（现已预写「单位推理主力」⇒ 需按裁决改）；
- T-A01 的 `hosts.toml` `role` / `tier` / `zone` 字段；
- T-B10 的凭据范围（是否给这台机分发节点凭据）；
- T-A18/T-A19 中 `.secrets/` 的最终处置（若是纯开发机，可放宽）。

### P-2 · studio-01 要不要把服务监管迁到 launchd（域缺失怎么绕）

⚠⚠⚥ **⚠ T-A20 之后，这段前提已被改判**（⚠ 2026-11-08 22:30~23:00 实测）：① 20:24:01 把 omlx 拉回来的是 **cron 哨兵**（⚠ 那句 `Starting oMLX` 是哨兵自己的 echo）⇒ ⇒ **不是「脱离式 supervise」**（⚠ 它只管 magpie）；② ⚠ **在 2026-11-07 06:09 关机 ＋ 07:02 重启之后，omlx 有 37 小时一次都没起来** ⇒ ⇒ **「现状是够用的」不成立**；③ ⚠ 而且现状是**两个监管者抢同一个端口**（⚠ root 级 daemon 每 30 秒失败重试）⇒ ⇒ **现状并不安静**。

事实：**无 gui/501 域、无免密 sudo** ⇒ mini/MBP 的 `launchctl bootstrap gui/501` 走不通。
候选：(a) **维持现状**（已实证有效，成本最低）⇒ **建议**；
(b) 装到 `user/<uid>` 域（studio-01 的 user 域存在，但只有 apple 自带作业 ⇒ 可试）；
(c) 要求用户到场登录一次以生成 gui 域，再装 launchd（依赖人工到场）。

⚠ 迁 launchd 的**真实收益**是「开机自启 ＋ 不用每分钟轮询 ＋ 日志统一管」，**代价**是失去「脱离式、无登录会话也能跑」的可靠性。**若无明确需求，建议不迁**（本方案不代定）。

⚠⚠⚥ **⚠ 但 T-A20 查出一条新事实**：⚠ **studio-01 现在【已经有一个 system LaunchDaemon】**（⚠ `/Library/LaunchDaemons/com.local.work-agent.studio-omlx.plist` · ⚠ `UserName=xiamingxing` · ⚠ `RunAtLoad=true` · ⚠ `KeepAlive{SuccessfulExit=false}` · ⚠ `ThrottleInterval=30`）⇒ ⇒ **「迁不迁 launchd」这个问题已经部分被现实回答了**：⚠ **它迁了，而且迁出来的那个正在每 30 秒失败一次** ⇒ ⇒ ⚠ **所以本题真正要裁的不是「要不要 launchd」，而是「留哪一个监管者」** ⇒ ⇒ **见 P-5**。

### P-3 · 两台 studio 的代理凭据范围

studio-01 现在**完全没有代理**（7890 全关）；unit-studio-01 有 mihomo 且承担出口跳板。
若给它们分发与 mini/MBP 相同的节点凭据 ⇒ **同一份代理口令会出现在三台机器上**，其中两台会被带进单位实验网。
候选：(a) 复用同一套凭据（最省事，扩散面最大）；
(b) 给 studio 单独开一套服务端凭据（需在服务端加节点，工作量更大）；
(c) studio-01 不接代理（保持无出口），unit-studio-01 单独凭据。
**建议 (c)**（studio-01 无出口需求时不扩面），**但由用户定**。

### P-5 · studio-01 的两个监管者留哪一个（T-A20 新增，⚠ **已裁决 2026-11-10**）

> ✅ **裁决（用户 2026-11-10 拍板）：留 system LaunchDaemon，哨兵不再起 omlx。**
> ⚠ **落地与下面的甲/乙两条互斥路线都不同** —— ⚠ **不撤任何作业**（⚠ **零 sudo**）⇒ ⇒ **只把哨兵对 omlx 的管辖权摘掉**（⚠ cron 是用户级）⇒ ⇒ **哨兵退成观测者**（⚠ 仍管挂载外置阵列 ＋ 保 Tailscale 在跑）。
> ⚠ **实施账见 §11.16**；⚠ **留下的代价**（⚠ omlx 干净退出不再有人拉起）⇒ ⇒ **USER-ACTIONS #83**。

**已备事实**（⚠ 全部来自 T-A20 的只读实测，⚠ 证据链见诊断文档；⚠ **⚠ §11.16 已订正其中两条现状**）：

| 监管者 | 归属 | 判活方式 | 节拍 | 现状 |
|---|---|---|---|---|
| **cron 哨兵** `ensure-studio-services.sh` | 用户级（⚠ crontab `* * * * *`） | ⚠ `lsof -nP -iTCP:8000 -sTCP:LISTEN`（⚠ **只认「有没有人在听」**） | 60 s | ⚠ **它是唯一把 omlx 拉起来过的那个**（20:24:01）· ⚠ 但 **37 小时没生效** · ⚠ **失败不留痕**（`>/dev/null 2>&1`） |
| **system LaunchDaemon** `com.local.work-agent.studio-omlx` | ⚠ **root 拥有**（`/Library/LaunchDaemons/`）· ⚠ `UserName=xiamingxing` | ⚠ 无（⚠ launchd 只看退出码） | ⚠ `ThrottleInterval=30` | ⚠ **永远抢不到端口**（端口被哨兵那个实例占着）⇒ ⇒ **`runs = 277` · `last exit code = 3` · 每 30 秒一次 EADDRINUSE** ⇒ ⇒ `mlx.error.log` **3.98 MB 且仍在涨** |

**候选**（⚠ 两条互斥 ⇒ ⇒ **选一条就等于选另一种监管形态**）：
- ⚠ **甲：留 daemon、撤 cron 哨兵** —— ⚠ 要重做 `KeepAlive` 语义（⚠ launchd 没有「判活」原语 ⇒ 需 wrapper 或让 omlx 占用端口时**干净退出 0**）⚠ ⚠ **而 `SuccessfulExit=false` 的原意正是避开「退出 0 就不再拉起」这个坑** ⇒ ⇒ **改语义要实测**；
- ⚠ **乙：留 cron 哨兵、撤 daemon** —— ⚠ `launchctl bootout system/com.local.work-agent.studio-omlx`（⚠ **需 sudo**）⚠ ⚠ **代价：失去开机自启**（⚠ 无 gui 域 ⇒ launchd 用户域也受限 ⇒ cron 仍是唯一自启路径）；
- ⚠ **丙：两个都留，但先止住风暴**（⚠ 例如把 daemon 的 `ThrottleInterval` 提到几小时、并在端口已被占用时干净退出）⇒ ⇒ **最保守**，⚠ 但也只是**把噪音变小**，不解决「两个监管者」这个结构。

⚠ **本项阻塞**：T-A29（止住 30 秒重试风暴）· T-A26（日志轮转的优先级）· T-A28（哨兵观测的形态）。
⚠ **本项【不】解决**那 37 小时空窗的成因（⚠ 那是 T-A28 的活，且三条证据链都被权限/日志策略挡住 ⇒ ⇒ **不猜**）。

### P-4 · mini 的 WebDAV 分发面是否需要为 studio 扩容

mini 的 `magpie-webdav` 在 `100.64.110.118:8090`，两台 studio 均可达（401＝服务在）。但 tailnet 只有一个节点入网（mini），studio 走 tailnet 拉取 ⇒ **流量全部穿 tailnet**；若 studio-01/unit-studio-01 与 mini 之间带宽紧张或单位网策略限制，需评估改走 LAN 直连或加中继。此项待用户在网络层确认后定。

---

## 8. 本方案的证据边界

| 已确认（可复现） | 依据 |
|---|---|
| 两台 studio 的身份、监听面、监管面、dotfiles 状态、iCloud 内容、WebDAV 可达 | 2026-11-08 只读实测 + 两份探针回报 |
| **studio-01 的服务自愈已实证**：`mlx.log` 记录 `[2026-11-08 20:24:01] Starting oMLX on 0.0.0.0:8000...`，omlx 进程 lstart 同为 20:24:01 ⇒ 哨兵当分钟拉起；`magpie tui` 20:24:04 同分钟由 `magpie-gateway-supervise.sh` 拉起。⚠ **初稿据探针A 判为「无监管者 / 自愈未知 / 本轮最高风险」，实测推翻** | 2026-11-08 20:39 只读实测（`mlx.log` 痕迹 ＋ `ps lstart` ＋ `netstat` 三方对齐） |
| mini 侧三仓 HEAD、端点对账 `aligned`、Clash 三分离链路可跑通 | 2026-11-08 实测 |
| 跨仓引用面：work-agent 活跃引用点 = `config/{machine-anchors,ports,assets,studio}.json` + `scripts/fleet_observe.py` + 两个测试；fleet-ops = `inventory/hosts.toml` + `generated/*` + `docs/*`；**dotfiles 反而是硬编码大户**——12 处 `100.74.244.58` ＋ `fleet.yaml` 的 `ip`/`ts_ip`/`services` 机器事实 | 2026-11-08 grep 扫描（⚠ 首次扫描用了错误路径 `~/Project/dotfiles`，该目录不存在；已在 `~/dotfiles` 重扫修正） |

| 未验证 / 证据缺口 | 影响 |
|---|---|
| 2026-11-08 20:24 那次**掉线的触发源**（自动重启？用户登出？电源事件？） | 未查明 ⇒ **不影响**「自愈有效」的结论（已被实证），但影响「该盯电源还是该盯登出」⇒ T-A20 补齐 |
| unit-studio-01 的 omlx **由谁监管** | 未查明 |
| `com.local.work-agent.studio-proxy` 写死 `192.168.31.237` | 探针陈述，**本会话未独立复核** ⇒ T-A22 执行前须复核 |
| studio-01 旧 `run-splash.sh` 撞端口 | 探针陈述；本会话未复核（studio-01 实测 8001 未监听，脚本未在役） |
| unit-studio-01 的 7890 IPv4 双监听（sshd-sess） | 探针陈述，本会话未复核 |
| `studio-01` 的 `~/Project/work-agent` 4 项在途内容 | 未逐项读（只读探针给出计数） |
| iCloud `SharedConf/` 是否还有第三台设备在读写 | 未盘点 ⇒ T-B14 的前置条件待确认 |
| mini 的 `magpie-webdav` 的鉴权模型与并发上限 | 未查明 ⇒ P-4 |
| 第三个只读探针（跨仓治理引用扫描） | 已由本会话自扫替代；该探针长时间无输出后被取消 |

---

## 9. 与既有体系的衔接

- **沿用上一轮样板**：三分离（SSOT→发布→拉取→iCloud 只写备份）、端点台账唯一真源、机器判漂移、凭据轮换实录——全部沿用，**不发明新机制**。
- **对齐已有脚本能力**：`clash-publish-webdav.sh` / `clash-pull-webdav.sh` 已支持 `CLASH_META_DIR` / `CLASH_WEBDAV_CREDS` 覆盖 ⇒ 两台 studio **无需改脚本**，只需用环境变量指到 `~/.config/mihomo`（**该复用已核实**）。
- **对齐已有巡检**：`scripts/ports_ledger_reconcile_audit.py` 已在 `daily_readings.AUDIT_REGISTRY` ⇒ 层 A 的漂移判据沿用同一出口。
- **对齐已有身份**：台账身份继续用 `machine-anchors.json` 的 `anchor_id`（`studio-01` / `unit-studio-01` 已存在）⇒ 与 fleet-ops `hosts.toml` 的 `id` 同名对齐。

---

## 10. 关联文档

- [`2026-11-08-SYSTEM-OPTIMIZATION-REPORT.md`](2026-11-08-SYSTEM-OPTIMIZATION-REPORT.md) —— 上一轮体检与配置三分离实录
- [`STUDIO_WORKSTATION.md`](STUDIO_WORKSTATION.md) —— studio 工作站既有约定
- `fleet-ops/inventory/hosts.toml` —— 端点唯一真源
- `fleet-ops/docs/NETWORK.md` —— 实验网拓扑与 tailnet 策略
- `dotfiles/sharedconf/ClashConfig/README.md` —— SSOT / 分发 / 备份三分离的权威说明

---

## 11. 实施进展

> ⚠ **本节是滚动账**：⚠ 每次实施完就往这里落一条（⚠ **不回头改已合入的判断**，⚠ 改了就写清「被谁推翻」）。

### 11.1 批次 0（无需放行）—— 2026-11-08 已实施

| 任务 | 状态 | 做了什么 |
|---|---|---|
| **T-A11**（`health.py` 假阴性 + `node_id` 串机） | ✅ **已实施** | ① 探针**带鉴权**（读 `~/.omlx/admin_api_key`，⚠ **密钥只进 HTTP 头**，不进 argv、不进回执）；② **401/403 单独成态**（`REACHABLE_AUTH_REQUIRED` / `REACHABLE_AUTH_REJECTED`）⇒ **不再被折成「不可达」**；③ `node_id` **不再硬编码** ⇒ 解析链 `WORK_AGENT_NODE_ID` → `~/.local/share/work-agent/node-id`（每机自持，**PROVEN**）→ `config/studio.json`（**DECLARED**，⚠ 区分不了机器）→ 主机名（**HOSTNAME**），回执带 `identity.{node_id_source,node_id_state,node_id_conflict}`；④ 新增 20 条合同测试（`tests/test_studio_health_probe.py`，⚠ 回环临时后端 ⇒ 不碰真机） |
| **附带修掉一条红门禁** | ✅ **已实施** | `scripts/suite_denominator_audit.py::_load_module` 用 `exec_module` 导入夹具 ⇒ **导入机制会往【被体检的那棵树】里写 `__pycache__`** ⇒ **违反该审计自己声明的「只读」** ⇒ 根因在审计侧 ⇒ 修审计（加载期间压掉字节码写入 ＋ 用完还原）＋ 补 2 条精确回归测试 ⇒ **本地红转绿** |

> ⚠ **T-A11 顺带进的两处契约登记**（⚠ 本仓的「不许腐」纪律）：
> ⚠ ① `AGENTS.md` 契约表新增两行（⚠ **正文里出现的路径型 token 必须先进表**）：`~/.omlx/admin_api_key`（⚠ 主机＝studio · **mini 上不存在**）＋ `~/.local/share/work-agent/node-id`（⚠ 同上）；
> ⚠ ② 散文里新增 §5.901 条目 ＋ 同步 `tests/test_suite_denominator_audit.py` 的**声明数 52 → 54**（⚠ 静态口径）**/ 实际数 43 → 45**（⚠ unittest 口径）⇒ ⇒ **「声明数与静态数必须一致」那条判据不许腐**。

> ⚠ **T-A11 的实测依据**（2026-11-08，两台 studio 均实测）：
> `no-auth = 401` / `bearer-right = 200` / `bearer-wrong = 401` ⇒
> **旧探针在两台机上都是恒假阴性**（⚠ **探针只报了 unit-studio-01，studio-01 同样如此**）。

> ⚠ **A-D17 的教训**（⚠ **值得单独立条纪律**）：
> ⚠ **CI 绿 ≠ 本地绿** —— CI 跑 `python3 -B`（`sys.dont_write_bytecode=True`）⇒ 审计导入夹具**不落**字节码 ⇒ 绿；
> ⚠ 本地 pytest（**无 `-B`**）⇒ **落** ⇒ 红。
> ⇒ ⚠ **同一条判据在两套执行器下行为不同** ⇒ ⚠ **凡是涉及「会不会写文件」的判据，都不许依赖执行器的默认行为** ⇒ ⇒ **要么显式声明，要么显式关掉**。

### 11.2 批次 0 剩余

- **T-A09 / T-A10**：只读事实采集脚本 ＋ 日读登记（✅ **已实施**，见 11.7）—— ⚠ 这是批次 0 里**最大的一块**（⚠ 新采集器 ＋ 新体检 ＋ 合同测试 ＋ 日读登记 ＋ CI 接线 ＋ 契约表登记）
- **T-A12**：有界读的**语义等价**判据（✅ **已实施**，见 11.6）
- **T-A13**：release 目录自带 manifest（✅ **已实施**，见 11.3）

### 11.3 T-A13：release 自带收据（2026-11-08 已实施）

**为什么要它**（⚠ A-D18 的现场）：⚠ 两台 studio 的 4 个 release 目录**互相拷贝**（路径与 mtime 完全一致）、⚠ 目录内**没有任何 manifest**、⚠ **`release-staging/` 根本不存在** ⇒ ⇒ **构建机制在那两台机上被整个绕过** ⇒ ⇒ **「运行态对应哪个 commit」无从证明**。

**改法**（`ops/studio/build-release.py`）：

| 动作 | 行为 |
|---|---|
| **新建 release** | 在 release 目录内写 `release-manifest.json`（600 原子写）⇒ 内容＝`schema` + `release_id` + `source_root` + **`files`（路径→SHA256）** |
| **给老 release 补齐 gateway 文件** | ⚠ **收据跟着更新**（⚠ 否则那张旧收据就在说谎——说只有 6 个文件而它其实有 12 个） |
| **既有且完整的 release** | ⚠ **只核对，不改写**（⚠ 收据被**别人**改过 ⇒ 那是要报出来的漂移，不是该抹平的噪声） |
| **既有但没有收据的老 release** | ⚠ 报 **`ABSENT`**（⚠ **「没有」≠「一致」**）⇒ ⇒ **不许补写**（⚠ 不许改动已部署的 release） |

⚠ **收据里【不许】写构建时刻** ⇒ 否则「重跑一次构建」就会把一个已部署的 release 判成漂移（⚠ 那不是漂移，那是噪声）⇒ ⇒ **同一份源码构建两次 ⇒ 字节必须完全相同**。

⚠ **信任链没有放松**：⚠ install 侧**依然只认「调用方评审过的 manifest」**（⚠ `--reviewed-source-manifest`）⇒ ⇒ **本文件只解决【事后可核】，不解决【事前把关】**。

### 11.4 附带：把「本地镜像 CI」变成一条可执行命令

⚠ **AGENTS.md 原话是「CI 跑的就是这两条」**（⚠ `project_check.py` ＋ `unittest discover`）—— ⚠ **事实不对**：⚠ CI 还有 **9 个脚本步骤不在 `unittest discover` 里** ⇒ ⇒ **只跑 pytest 会漏** ⇒ ⚠ **2026-11-08 实测因此多花一轮 CI 往返**（⚠ 本地 pytest 全绿 ＋ CI 红）。

⇒ 改法：⚠ 新增 **`scripts/local_ci_mirror.sh`**（⚠ 可执行 ＋ 已登记进契约表）⇒ ⚠ 跑 CI 的**两个面**，并把**「已知本机/CI 差异」单独列出**（⚠ 那一类在 CI 上恒绿 ⇒ ⇒ **它们的绿没有信息量** ⇒ ⇒ 不该混进失败数）⇒ ⚠ AGENTS.md 改为指向这一条命令。

### 11.5 待放行

批次 1~6 全部待用户逐批放行（⚠ 见 §6）。⚠ **P-1（`unit-studio-01` 角色）仍留空**，⚠ 阻塞 T-A06 / T-A01 / T-B10 / T-A18 / T-A19。

### 11.6 T-A12：有界读的【语义等价】判据（2026-11-08 已实施）

**背景**：⚠ 仓里**已经有**「两份有界实现不许分叉」的合同（⚠ `tests/test_bounded_subprocess_contract.py`）—— ⚠ 但它钉的是**形状**（⚠ 超时后必须 `kill()` ＋ `wait()` 必须带 `timeout=`）⇒ ⇒ **它抓得住「忘了杀」**（⚠ 那是最贵的一类 bug）⇒ ⇒ **但它抓不住「两份实现的【行为】不一样」**（⚠ ⚠ 形状对了、语义分叉了 ⇒ 它照样绿）。

⇒ 新增 `tests/test_bounded_read_semantics_contract.py`（5 项）⇒ ⚠ **把同一组行为判据同时压在两份实现上**（⚠ 仓内共享实现 ＋ 随 release 下发的自包含副本）：

| 场景 | 判据 |
|---|---|
| 成功 | 输出被拿到 |
| 退出码非 0 | ⚠ **输出仍然被拿到**（⚠ 「跑过了」与「退出码是 0」是两件事） |
| 超时 | ⚠ **立刻返回** ＋ 输出为空（⚠ 挂住 ＝ 巡检器挂住 ＝ 假绿来源） |
| 进程压根起不来 | 判失败（⚠ **不许折成「超时」，也不许折成「跑过了」**） |

⚠ **判据按【可观察行为】写，不按【返回类型】写** —— ⚠ 两份实现回 `dict` / `(out, err)` ⇒ ⇒ **不许把「返回类型一样」当判据**（⚠ 那会逼着人改形状 ⇒ 而形状不是这次要统一的东西）⇒ ⇒ **只问「同一个场景下两边的可观察结论是否一致」**。

⚠ **⚠ 判据自己也得有效**：⚠ 另有一条断言「超时场景必须真的超时」⇒ ⇒ **否则上面那条可能只是因为「进程秒退」而绿 ⇒ ⇒ 它什么也没钉住**。

### 11.7 T-A09 / T-A10：只读事实采集 ＋ 台账锚点对账（2026-11-08 已实施）

**为什么它排在批次 0 的最后一块**（⚠ 这是批次 0 里最大的一块）：⚠ 前面几波（T-A11 / T-A12 / T-A13）改的都是**仓内的观测代码**；⚠ 而这一条要回答的是**更靠上游的问题** —— ⚠ **「那台机此刻到底在跑什么」** ⇒ ⇒ **而机器上没有这句话的权威来源** ⇒ ⇒ **只能自己采**。

⚠ **缺口长什么样**（⚠ 这是本条的立论）：⚠ 仓里已经有两条对账链，⚠ 但**它们都对不到「实物」**：

| 链 | 比的是 | 缺什么 |
|---|---|---|
| `ports_ledger_reconcile_audit` | 本仓语义层 × fleet-ops 台账 | ⚠ **两份都是【声明】** ⇒ 实物不在链里 |
| `runtime_snapshot_audit` | 快照册 × 实物 | ⚠ 快照册是**手写的** ⇒ 没人核过它还对不对 |

⇒ ⇒ **「台账说 active」与「机器上真在跑」之间，没有任何机检** ⇒ ⇒ ⚠ **而这正是本轮 A-D1（台账 vs 实测）那类漂移能长期藏着的原因**。

**两个新增件**（⚠ 都在 `scripts/`，⚠ 都是**只读**）：

| 件 | 角色 | 干什么 | 硬边界 |
|---|---|---|---|
| `scripts/studio_facts_collect.py` | **采集器** | 经 SSH 采「身份（⚠ 含 `io_platform_uuid`）＋ 监听 ＋ 监管 ＋ 三仓 HEAD ＋ 凭据文件的存在性/权限/大小」 | ⚠ **远端一个字都不改** · ⚠ 远端脚本走 **stdin**（⚠ 不进 argv）· ⚠ **永不回显任何凭据值**（⚠ 绝不 `cat` 任何 secret 文件）· ⚠ 退出码恒 0 |
| `scripts/studio_ledger_anchor_audit.py` | **体检** | 「台账锚点 vs 实测」逐条对账 | ⚠ **红＝台账标 active 而实测不在听** · ⚠ **黄＝需人工裁决** · ⚠ **实测多出来的端口只作信息**（⚠ 不判红）· ⚠ 退出码恒 0 |

⚠⚠⚥ **⚠ 名字面与物理身份面不许折**：⚠ `studio-01` 的锚点表里 hostname 还写着 `xiamingacStudio`，⚠ 而实测是 `studio-01` ⇒ ⇒ **名字可改** ⇒ ⇒ **只作信息**；⚠ 「是不是同一台机器」由 **IOPlatformUUID** 说了算 ⇒ ⇒ ⚠ **两台都对得上**。

⚠ **真机读数（2026-11-08 · 两台 studio 均实测 · ⚠ 全程零写动作）**：

| 面 | `studio-01` | `unit-studio-01` |
|---|---|---|
| ⚠ 物理身份 | ✅ `7A3A3F59-17DA-5746-9094-56107F662243`（与锚点表逐字一致） | ✅ `35B0E1A6-B9DE-5465-8DF6-0DCDD18AD035`（与锚点表逐字一致） |
| ⚠ 台账标 active 的端点 | ✅ 8000（omlx）· ✅ 3425（magpie） | ✅ 3000（code-server）· ✅ 8001（splash） |
| ⚠ 黄（陈旧登记） | ⚠ `192.168.31.167`（旧家网地址） | ⚠ `100.90.191.45`（旧 tailnet 地址） |
| ⚠ 其它 | ⚠ 3437（magpie-bun）在听但台账未登记（⚠ **信息，不判红**） | ⚠ 7890 / 9090 / 5000 / 7000 等在听但未登记（⚠ **信息，不判红**） |

⇒ ⇒ **裁决 `aligned`**（⚠ 红 0）· ⚠ **黄 2**（⚠ 锚点表的地址登记陈旧 ⇒ ⇒ **归批次 1「台账订正」**）。

⚠⚠⚥ **⚠ 本波【没做】什么**（⚠ 诚实边界 —— ⚠ 别把「体检做出来了」读成「病治好了」）：

1. ⚠ **台账那侧一个字都没改** ⇒ ⇒ **那 2 条陈旧地址登记还在原地**（⚠ 要等批次 1 放行）；
2. ⚠ **`unit-studio-01:8000` 仍不在端点台账里**（⚠ `hosts.toml` 的 note 说有 oMLX :8000 · ⚠ 但端点表没有这一条）⇒ ⇒ **本体检判它「台账未登记」而不是「台账腐」**（⚠ 四态纪律）⇒ ⇒ **真正的病是【进程活着但端口不监听】**（⚠ 那是 T-A20 的活 · ⚠ 批次 3 · ⚠ 只读触发源诊断）；
3. ⚠ **两台 studio 的监管面**（⚠ plist 装了没加载 · ⚠ keepwarm 401）**不在本体检的判定范围**（⚠ 采集器采到了，⚠ 但判据留给 T-A11/T-A20）；
4. ⚠ **本仓的凭据轮换**（⚠ C-1~C-3）**不在本条范围**（⚠ 那是写动作 · ⚠ 要放行）。

**接线（⚠ 纪律面）**：

- ⚠ `scripts/daily_readings.py` 的 `AUDIT_REGISTRY` 新增 **2** 条 ⇒ ⇒ **清单 38 → 42**（⚠ 期间涨的 2 条没回写散文 ⇒ ⇒ 本波一并订正）；
- ⚠ `scripts/daily_reading_coverage_audit.py` 的**额外候选表**新增 `scripts/studio_facts_collect.py`（⚠ 名字不叫 `_audit.py` ⇒ ⇒ **要显式登记**，⚠ 否则落「归属没人判」⇒ ⇒ CI 红）⇒ ⇒ **候选 42 · 清单 42 · 已认领 42 · 未认领 0 · 归属没人判 0**；
- ⚠ 新增合同测试 **2** 份（⚠ `tests/test_studio_facts_collect.py` **28 项** · ⚠ `tests/test_studio_ledger_anchor_audit.py` **26 项** · ⚠ 两者 hermetic）⇒ ⇒ **CI 新增 2 个 run 块**；
- ⚠ **零新门禁面**（⚠ **门禁面仍 41 · 探针数仍 13**）· ⚠ **零新真相源**（⚠ 台账仍是 fleet-ops `hosts.toml`，⚠ 锚点仍是本仓 `config/machine-anchors.json`）。

⚠ **回退方式**：⚠ 两条都是**新增文件** ⇒ ⇒ `git revert` 那个 PR 即回到原状；⚠ **对两台 studio 零副作用**（⚠ 全程只读）。

### 11.8 T-A20：触发源诊断 —— ⚠ **结论改判了一条既有前提**（2026-11-08 已实施 · 只读）

**交付物**：`docs/2026-11-08-STUDIO-OMLX-SUPERVISOR-DIAGNOSIS.md`（⚠ 12 条证据 ＋ 时间线 ＋ 「已查明 / 未查明」分栏 ＋ 两条互斥修法路线）。

⚠ **触发源（已查明）**：⚠ **2026-11-07 06:09 关机 ＋ 07:02 重启** ⇒ ⇒ `last`（shutdown/reboot）＋ `kern.boottime` ＋ 日志最后一条时间戳**三者吻合** ⇒ ⇒ omlx 随关机而死。

⚠⚠⚥ **但结论改判**：⚠ 方案里那句「**自愈在 20:24 已被现场实证**」**不成立** ——

| 原判断 | 新证据 | 改判 |
|---|---|---|
| ⚠ `mlx.log` 首行 `20:24:01` ＋ 进程 lstart 吻合 ⇒ **自愈实证** | ⚠ 那一句 `[2026-11-08 20:24:01] Starting oMLX on 0.0.0.0:8000...` **是 cron 哨兵脚本自己的 echo**（`ensure-studio-services.sh:19`）⇒ ⇒ 那是【哨兵第一次真的成功】，⚠ **不是「无人干预下的自愈」** | ⚠ **自愈能力【未经实证】** |
| ⚠ 「探针A：omlx 无监管者」不成立 | ⚠ 确实有监管者（cron 哨兵）⚠ 但 ⚠ **37 小时里一次都没生效** | ⚠ 探针A **部分成立**（⚠ 哨兵日志确实空 · ⚠ 但有监管者） |
| ⚠ 「脱离式 supervise ＋ cron 哨兵双保险」 | ⚠ `magpie-gateway-supervise.sh` **只管 magpie**（`INTERVAL=60`）⇒ ⇒ **兜底 omlx 的只有 cron 一个** | ⚠ **订正** |

⚠⚠⚥ **决定性反证（一条）**：`mlx.log`／`mlx.error.log` **是所有监管者唯一的输出口**（⚠ 哨兵与 daemon 的**全部历史版本**，⚠ 含 10-19 的三份备份 plist，都写这两个文件）⇒ ⇒ 两份文件在 **2026-11-07 06:09:39 → 2026-11-08 20:24:05** 之间**零输出** ⇒ ⇒ **那 37 小时里没有任何 omlx 进程在跑**（⚠ 不是「日志没开」，是「进程不在」）。

⚠⚠⚥ **顺带查出两个新病（方案里原本没有）**：

| 编号 | 病 | 证据 | 阻塞于 |
|---|---|---|---|
| ⚠ **A-D20** | ⚠⚠⚥ **两个监管者抢同一个端口**：cron 哨兵（用户级 · 60s · `lsof` 判活）拉起了唯一活着的实例；⚠ **root 级的 system LaunchDaemon**（`KeepAlive{SuccessfulExit=false}` ＋ `ThrottleInterval=30`）**永远抢不到** ⇒ ⇒ **每 30 秒失败重试** | ⚠ `launchctl print system/com.local.work-agent.studio-omlx` ⇒ `state = spawn scheduled` · **`runs = 277`** · `last exit code = 3`；⚠ **实测 65 秒内新增 2 次 `Address already in use`**；⚠ `mlx.error.log` **3,977,363 字节且仍在涨** | ⚠ **P-5**（T-A29） |
| ⚠ **A-D21** | ⚠⚠⚥ **监管面的失败不留痕**：crontab 那一行 `... >/dev/null 2>&1` ⇒ ⇒ **哨兵失败多少次，日志里一个字都没有** ⇒ ⇒ **37 小时空窗至今查不出原因** | ⚠ crontab 行原文；⚠ 三个候选成因分别被「无日志」「非 root 不可见」「被丢弃」挡住 ⇒ ⇒ **不猜** | —（T-A28） |

⚠ **未查明（⚠ 如实标出）**：⚠ **那 37 小时里哨兵为什么没把 omlx 拉起来** —— ⚠ 三种可能都还开着：**(a)** 8000 被某个**身份不明**的东西占着 ⇒ `lsof` 判活被骗过（⚠ 那东西在所有日志里零痕迹）；**(b)** cron 在那段时间没执行那一行（⚠ cron 自己的执行日志非 root 不可见）；**(c)** 哨兵执行了但静默失败（⚠ 输出被 `/dev/null` 吃掉）⇒ ⇒ **三者都不可判 ⇒ ⇒ 按 T-A20 的验收口径「查不到就如实写」落纸**。

⚠ **新增三条任务**：**T-A28**（监管面补观测 · 低风险）· **T-A29**（止住 30 秒重试风暴 · ⚠ **需 P-5 裁决**）· **T-A30**（把「监管者的自愈能力」变成机检 · 判据＝「上一次被拉起后留下过一次**成功启动**的痕迹」⚠ **不是**「端口现在在听」——⚠ 那正是会被骗过的那个判活）。

⚠ **本波【没做】什么**（⚠ 诚实边界）：⚠ **全程只读** ⇒ ⇒ **studio-01 的状态一个字都没改**（⚠ daemon 还在每 30 秒重试，⚠ **因为止住它是写动作** ⇒ ⇒ 须放行）；⚠ **没有做破坏性复测**（⚠ kill omlx 验证自愈 ⇒ ⚠ 风险动作 ⇒ ⚠ 须单独放行）；⚠ **没有改任何台账**。

---

### 11.9 批次 1（台账写）—— 2026-11-09 已实施

⚠⚠⚥ **本批次的授权**：用户 2026-11-09 拍板 **「全 8 条一起」**（⚠ 含 dotfiles 的 T-A06/T-A07/T-A08）
+ ⚠ **P-1 裁决**（`unit-studio-01` ＝ 单位实验网推理主力）+ ⚠ **P-5 裁决**（去掉 daemon 的 `KeepAlive`）。

| ID | 仓 | 落地物 | 验收读数（2026-11-09 实测） |
|---|---|---|---|
| **T-A01** | fleet-ops | `inventory/hosts.toml`：studio-01 / unit-studio-01 的 `notes` 写实测（监听面 / 监管面 / 触发源 / 37 小时空窗 / 错名废弃）；补登端点：`unit-studio-01-mihomo-mixed`(7890 active) · `unit-studio-01-mihomo-controller`(9090 active) · `unit-studio-01-omlx`(8000 **planned**) · `studio-01-magpie-plugin-host`(3437 active)；订正 `studio-01-omlx` 的 bind 陈述 | `inventory_gen.py --write` 后 `--check` rc=0；unittest **122 项全绿**；PR **#6** CI 绿 |
| **T-A02** | fleet-ops | studio-01 的 aliases 移除历史错名（`studio-02` / `studio-02-lan` / `unit-studio-02` / `unit-studio-02-lan` / `unit-studio-02-ts`） | 两台 studio 仍可直连；`studio-02` **已不再解析** |
| **T-A03** | work-agent | `config/machine-anchors.json`：studio-01 的 hostname `xiamingacStudio`→`studio-01`、others 换单位网地址；unit-studio-01 的 tailscale others `100.90.191.45`→`100.124.50.75`；两条都补 `measured_at` | IOPlatformUUID 与实测**逐字一致**（`7A3A…` / `35B0…`） |
| **T-A04** | work-agent | `config/assets.json`：unit-studio 的 role 改写为「单位实验网推理主力」＋ 补实测 `os` / `open_ports` / `observed_at` | ⚠ **授权面一个字没动**（见下）；`fleet_observe` **REGISTRY_OK**（⚠ 资产注册表**不许含 IPv4** ⇒ 地址全归锚点表/台账） |
| **T-A05** | work-agent | `config/ports.json`：studio:8000 的 bind `127.0.0.1`→`*`（实测 0.0.0.0）；新增 studio:3437 · studio:7890(**inactive** · 实测不在听) · unit-studio:8000(**inactive** · 进程在、端口闭) · :8001(active · 无鉴权) · :7890(active) · :9090(active)；⚠ **曾** 24 → 30 条（⚠ **2026-11-09 那一跳** · ⚠ 本行是【实施账】⇒ 记的是【当时】的数） | `ports_ledger_reconcile_audit` **aligned（红 0 / 黄 0）**；`docs/DOC-LAYERS.md` 与 `docs/2026-10-22-GLOBAL-ITERATION-PLAN.md` 的条数声明同步为 **30** |
| **T-A06** | dotfiles | `sharedconf/ClashConfig/fleet.yaml`：studio-home / unit-studio 两条**删掉 `ip` / `ts_ip` / `services`** ⇒ 只留角色/区域/SSH 别名/凭据面 ⇒ 加 `facts_ref` 指向 fleet-ops；角色按 P-1 改写（⚠ omlx:8000 改标 planned） | `grep -nE '^\s+(ip\|ts_ip):' fleet.yaml` 的 studio 条目**为空**；`build.py --check` **rc=0**；消费者（fleet-watch / clash-inventory）**缺字段时经派生口取** ⇒ **派生失败只影响 detail，不影响 up/down** |
| **T-A07** | dotfiles | 新增 `bin/fleet_endpoint.py`（**端点地址的唯一派生口** · **不持任何地址字面量**）＋ 11 处硬编码全部改为派生 | 全仓 `grep '100\.74\.244\.58'` **代码路径 0 命中**（只剩注释/文档）；bun test **17 pass / 0 fail**；dotfiles 直推 main（`29453df`） |
| **T-A08** | dotfiles | `docs/SYNC-MATRIX.md` 两处陈旧陈述订正；`tcp-bridge` 的 `11234 → :1234` 标注为**按需启用**（2026-11-08 实测该机不在听） | `DOTFILES_HOST=studio-01 bash bin/apply.sh --print-map` **rc=0 · 5 条映射**（⇒ 旧句「没有 `dot/hosts/studio-01/` 目录 → apply.sh 报错」**已过期**） |

⚠⚠⚥ **本批次被「配置变更」逼出来的三个探针真缺陷**（⚠ **不是顺手改的** ⇒ 是**登记两台 studio 的端口之后**暴露的）：

1. ⚠ **`attribute_ports` 只数「声明」不数「在跑」** ⇒ ⇒ unit-studio 的 `omlx:8000`（**inactive**）被算成「多一份在跑的 omlx」⇒ ⇒ **读到 ≠ 生效** ⇒ ⇒ 新增 `active_service_instances` / `active_multi_instance_services`（⚠ 只有 `status == active` 才算在跑；⚠ **缺 status ＝ 读不到 ⇒ 也不算在跑**）；
2. ⚠ **锚点表 `endpoints.others` 有两种形状**（字符串数组 vs `{"kind": …, "endpoint": …}` 对象数组）⇒ ⇒ 旧实现只认字符串 ⇒ ⇒ **另一种的机器地址根本没进端点集合** ⇒ ⇒ 它的端口被判成「绑在别的机器上」⇒ ⇒ **假红**；
3. ⚠ **`0.0.0.0`（全接口）被当成「绑在别的机器上」判矛盾**，而 `*` 却放行 ⇒ ⇒ **同一个意思两种判** ⇒ ⇒ 两者现在**都判【不可核】**（⚠ 同回环）。

⚠⚠⚥ **授权面刻意回退**（⚠ **不许用改表来掩盖矛盾**）：
⚠ `config/assets.json` 的 `collection_policy` / `allowed_actions` **保持原样**（`skip_pending_authorization` / 空）
⇒ ⇒ **本轮确实对它做了只读采集**这件事**与授权面不一致** ⇒ ⇒ **如实记为待裁决**（批次 2/3）
⇒ ⇒ ⚠ **改授权字段 ＝ 自我授权** ⇒ ⇒ 不做。
⚠ 另：资产注册表**不许含 IPv4** ⇒ ⇒ 地址只落在锚点表 ＋ fleet-ops 台账里。

⚠ **门禁基线**：⚠ 探针源码改了 ⇒ `docs/GATE-BASELINE.json` 里那 **4 个面**的 `probe_sha256` **只换 sha**（⚠ **`observed` 一个字节没动**）⇒ ⇒ `gate_semantics_audit` 回到 **CONSISTENT（41/41）**。

⚠ **本批次对两台 studio 的写动作：零**（⚠ 全程只读采集；⚠ 止住 root 级 daemon 的重试风暴仍待 T-A29 放行）。

⚠ **T-A29 的 runbook 已出**（⚠ P-5 已定：**去 daemon 的 `KeepAlive`、保留 `RunAtLoad`**）：
⚠ `docs/2026-11-09-STUDIO-OMLX-KEEPALIVE-RUNBOOK.md` —— ⚠ **含前置核对 · 五步执行 · 四条验收判据 · 分钟级回退**
⚠ （⚠ ⚠ **两台 studio 无免密 sudo** ⇒ ⇒ **脚本写不了 ⇒ ⇒ 只能出 runbook 由用户执行**）
⚠ ⚠ **顺序建议**：⚠ 先做 T-A28（哨兵补观测）再动它 ⇒ ⇒ 否则风暴止住了、但「为什么那次没起来」仍查不出。


---

### 11.10 批次 2 前置清点（**只读** · 2026-11-09 已完成 · 不需放行）

⚠ **交付物**：`docs/2026-11-09-BATCH2-CREDENTIAL-PERMISSION-PRECHECK.md`（⚠ **一个凭据的值都没回显** · ⚠ 只报存在性/权限/大小/**指纹前缀**/消费方）。

⚠ **清点结论（⚠ 逐条都有实测依据）**：

1. ⚠ **unit-studio-01 的 `.secrets/` 6 个文件**：⚠ `pve-token` / `worker-token-101` / `worker-token-102` 与 mini **逐字节相同**（⚠ 大小 + sha256 前 12 位一致）⇒ ⇒ **在役凭据的副本**；⚠ 另外 3 个（`bot-passwords.txt` / `compute-i9-01-ops-password` / `worker-token-109`）**在四个仓里零代码消费者**；⚠ 该机**无 cron、无 work-agent launchd、无 work-agent 进程** ⇒ ⇒ **持有而不消费** ⇒ ⇒ **T-A18 清单：6 个全部建议「移除」**（⚠ 其中 2 个需先确认/轮换）⇒ ⇒ ⚠ **没有任何同步脚本会把 `.secrets/` 送过去** ⇒ ⇒ 移除后不会长回来；
2. ⚠ **权限面只剩 2 处 644**：unit-studio-01 的 `~/.config/mihomo/config.yaml`（⚠ 含 `secret:`）与 `~/.config/code-server/config.yaml` ⇒ ⇒ **T-A17 就这两条 chmod**；⚠ 两台 studio 的 `~/.omlx/*` / `~/.config/magpie/*` / `~/.ssh/*` **权限本来就对**（600）⇒ ⇒ **不用动**；
3. ⚠ **⚠ A-D20 的风暴仍在跑**（⚠ 活体读数）：`mlx.error.log` 3,977,363 B（11-08 23:00）⇒ **4,662,173 B**（11-09 07:56）⇒ ⚠ **+1,890 B / 65 s** ⇒ ≈ **1.8 MB/天** ⇒ ⇒ ⚠ **T-A29 越早做越省**（⚠ 无轮转）；
4. ⚠ **两台 studio 的 work-agent 检出形态不同**（⚠ studio-01 = 落后 3 周且脏的 git 检出 · unit-studio-01 = 非 git 的文件拷贝）⇒ ⇒ 归 **T-A24** 的输入。

⚠ **本节【没做】什么**：⚠ **对两台 studio 的写动作仍为零**（⚠ 全程只读 SSH + `stat` + 指纹）；
⚠ **没有轮换、没有删除、没有 chmod**（⚠ 那些是 T-A14/T-A15/T-A16/T-A17/T-A19/T-A29 ⇒ ⇒ **逐条放行**）。

---

### 11.11 批次 2 低风险段（⚠ **T-A17 ＋ T-A19a/b 已实施** · 2026-11-09）

⚠⚠⚥ **本节改判了两个既有前提**（⚠ **都不是本轮实施造成的**，⚠ 是本轮**查出来**的）⇒ ⇒ **A-D23 的原表述已作废**（⚠ 见 §3）：

⚠ **订正一：⚠ 「6 个文件里有 3 个是单元机独有件」不成立** —— ⚠ 实测 **MBP 的 `~/Project/work-agent/.secrets/` 有 7 个文件**（⚠ `bot-passwords.txt` / `compute-i9-01-ops-password` / `push-url` / `pve-token` / `worker-token-101` / `worker-token-102` / `worker-token-109`）⇒ ⇒ ⚠ **MBP 才是这批凭据的正本所在**（⚠ `AGENTS.md` 早就写着「`bot-passwords.txt`：**在 MBP 上**」，⚠ 本轮只是把它推广到了**全部 6 个**）⇒ ⇒ ⚠ **单元机那 6 个全是副本、无一是独有** ⇒ ⇒ ⚠ **T-A19c 的整个前提（「这两份是单元机独有的、要先确认」）已不成立**。

⚠ **订正二：⚠ 「单元机无 launchd、无 work-agent 进程」只查了用户域** —— ⚠ 实测 **系统域 `/Library/LaunchDaemons/` 有 3 个 root 级 LaunchDaemon**（⚠ `com.local.work-agent.studio-{health,snapshot,omlx}`）⇒ ⇒ ⚠ **监管者一直都在**（⚠ `studio-health` 已 `runs = 95` · ⚠ `StartInterval = 900` · ⚠ 每 15 分钟写一次 `health.log`）⇒ ⇒ ⚠ **「持有而不消费」这个结论仍然成立**（⚠ 实测采集器源码**零引用** `.secrets` / `token` / `password`）⇒ ⇒ **A-D25**。

---

#### ✅ T-A17（权限收口）—— 2026-11-09 已实施

| 项 | 内容 |
|---|---|
| **机器** | `unit-studio-01` |
| **动作** | ⚠ `chmod 600`：`~/.config/mihomo/config.yaml` ＋ `~/.config/code-server/config.yaml`（⚠ 原 644） |
| **验收判据** | ⚠ 属主 uid 501 ＝ mihomo(501) / code-server(501) 进程 uid ⇒ ⇒ **600 不影响读**；⚠ 服务未中断：⚠ mihomo 7890/9090 仍在听 · ⚠ `9090/version` ⇒ **401**（⚠ secret 仍生效）· ⚠ code-server 仍在听 |
| **回退方式** | `chmod 644`（⚠ 立刻可逆） |
| **实测读数** | ⚠ 11-09 实测两处均已 600；⚠ mihomo `9090` 仍 401 ⇒ secret 有效 |

#### ✅ T-A19a/b（移除凭据副本）—— 2026-11-09 已实施

| 项 | 内容 |
|---|---|
| **机器** | `unit-studio-01` |
| **动作** | ⚠ **移除 4 个文件**：`pve-token` / `worker-token-101` / `worker-token-102` / `worker-token-109`（⚠ 用 `/usr/bin/trash` ⇒ **可回退**） |
| **移除前读数** | ⚠ 全部 600 · ⚠ 指纹（sha256 前 12）：`fcf889f4b29e` / `c92316d5b4d3` / `41b5d4e0b4b0` / `f2505712bf7b` |
| **回退来源** | ⚠⚠⚥ **MBP 正本**（⚠ 4 个文件全量 sha256 **逐字节一致** ⇒ ⇒ **可从 MBP 精确复原**，⚠ 无需在单元机留备份 ⇒ ⇒ **不留新的风险源**） |
| **验收判据** | ⚠ 4 个文件已不存在；⚠ **消费者零命中**（⚠ `lsof` 命中 0 · ⚠ 用户域/系统域 launchd 无读它的作业 · ⚠ 采集器源码零引用）；⚠ **服务未受影响** |
| **实测读数** | ⚠ 删除后 `.secrets/` 只剩 2 个文件（⚠ `bot-passwords.txt` / `compute-i9-01-ops-password` · ⚠ **属 T-A19c**）；⚠ mihomo `9090` ⇒ **401**（secret 仍生效）· ⚠ splash `8001/v1/models` ⇒ **200**；⚠ `health.log` **零** 凭据相关错误行；⚠ ⚠ **A-D26 的 code-server HTTP 挂死与本动作无关**（⚠ 进程 20:21:49 启动 · ⚠ 删除在 20:29 · ⚠ 且 code-server 只读 `~/.config/code-server/config.yaml`） |

⚠ **本节【没做】什么**：⚠ **T-A19c 的 2 个文件没删**（⚠ `bot-passwords.txt` / `compute-i9-01-ops-password`）—— ⚠ **它们不再是「单元机独有件」**（⚠ **MBP 上有一模一样的正本**）⇒ ⇒ ⚠ **删单元机副本不会丢失任何恢复能力**（⚠ MBP 那份还在）⇒ ⇒ ⚠⚠⚥ **T-A19c 的风险画像整个变了** ⇒ ⇒ **请重裁**（⚠ 见 §11.12）；
⚠ **T-A14/T-A15/T-A16（三处联动的轮换）没做**；⚠ **T-A29（风暴）没做**（⚠ 等用户跑 runbook · ⚠ 需 sudo）；⚠ **T-A24（检出可溯源）没做**。

#### ⚠ P-4 的只读探测结果（2026-11-09 20:2x）—— ⚠ **结论：当前无服务端可扩**

| 视角 | 读数 | 判读 |
|---|---|---|
| `unit-studio-01` → `100.64.110.118:8090` | ⚠ TCP **CLOSED** · ⚠ PROPFIND `http=000` | ⚠ 连不上 |
| `studio-01` → `100.64.110.118:8090` | ⚠ TCP **CLOSED** · ⚠ PROPFIND `http=000` | ⚠ 连不上 |
| 两台 studio → mini 的 **tailnet 基本面** | ⚠ **`22` OPEN**（⚠ 同一 tailnet 通）· ⚠ `7890` CLOSED（⚠ mini 无代理 · ⚠ 正常） | ⚠ **不是网络不通 ⇒ 是服务没在跑** |
| mini **本机** → `127.0.0.1:8090` / `100.64.110.118:8090` | ⚠ **双双 `http=000`** | ⚠⚠⚥ **服务自身就没起** |
| mini 的 launchd | ⚠ `com.local.magpie-webdav` **作业不存在**（⚠ 只有 `com.yetone.magpie` / `com.local.magpie-{backup-prune,watchdog}`）；⚠ **无 rclone 进程** | ⚠ **plist 与进程都不在** |

⚠⇒⇒ **A-D27**：⚠ 台账里 `control-01-magpie-webdav` 的 `status = "active"` 是**过期登记** ⇒ ⇒ **P-4 这个问题当前无法按原样回答**（⚠ 「要不要给两台 studio 扩容」的前提是**服务端存在**）⇒ ⇒ **要先决定的是「要不要重建这个服务端」**（⚠ 那是 ⚠ **新任务 · 归批次 3 之后**）⇒ ⇒ ⚠ **台账订正归 fleet-ops**（⚠ 本轮未改 · ⚠ 等批次 4）。

### 11.12 ⚠ 待你重裁（T-A19c 的风险画像已变）

⚠ **T-A19c 原判**：「`bot-passwords.txt` / `compute-i9-01-ops-password` 是**单元机独有件** ⇒ ⇒ 先确认/轮换再删（**中风险**）」。

⚠ **实测改判**：⚠ **这 2 个文件在 MBP 上有**逐字节相同**的正本** ⇒ ⇒ **它们不是独有件** ⇒ ⇒ **删单元机副本不丢任何恢复能力**（⚠ bot 池口令登录面已全局关闭 · ⚠ i9 整机离线但正本在 MBP）⇒ ⇒ **风险从中降为低**（⚠ 只动单元机上的 2 个副本 · ⚠ 不动 bot/i9 的凭据本身 · ⚠ 不动 MBP 的正本）。

⚠ **选项**（⚠ **请挑一个**）：

| 选项 | 动作 | 后果 |
|---|---|---|
| **甲（推荐）** | ⚠ **只删 unit-studio-01 上这 2 个副本**（⚠ MBP 正本保留） | ⚠ 单元机 `.secrets/` **清空到零文件**（⚠ 目录本身 700 留着）⇒ ⇒ 整机不再带出任何凭据 |
| 乙 | ⚠ 先**轮换** bot/i9 的口令，再删单元机副本 | ⚠ 动到 bot/i9 凭据面（⚠ **风险更高** · ⚠ i9 离线 ⇒ ⇒ 轮换窗口还要等它上电）⇒ ⇒ 收益仅是「让 bot 池口令也换新」 |
| 丙 | ⚠ **暂不动**这 2 个 | ⚠ 单元机继续带出 **5 台 bot 的 root 恢复口令** ＋ i9 的 ops 口令 ⇒ ⇒ ⚠ **A-D23 的「整机带出秘密」只解决了一半** |

⚠ **另需裁决的 3 项**：

1. ⚠ **A-D25（监管面查法）** —— ⚠ 是否把「查监管者必须同时查 `gui/501` 与 `system` 两域」写成**探针的硬约束**（⚠ 归 T-A28/T-A29 · ⚠ 建议**写**，⚠ 否则这个错会继续犯）；
2. ⚠ **A-D27 / P-4（WebDAV）** —— ⚠ **要不要重建 mini 上的 WebDAV 服务端**（⚠ 服务端都没有 ⇒ ⇒ 「给两台 studio 扩容」这个问题当前**无对象**）⇒ ⇒ ⚠ **这是新任务**，⚠ 建议**归批次 3 之后**；
3. ⚠ **A-D29 / A-D30（unit-studio-01 的两个「进程活着但服务不在」）** —— ⚠ **建议查**（⚠ 归 T-A28 同批观测面 · ⚠ ⚠ **同机同族 ⇒ 一次查清**）：⚠ **A-D29** ＝ omlx 进程在、8000 从没起来（⚠ ⚠⚥ **【2026-11-09 22:0x 根因已坐实：USB 盘（My Passport 264F ＝ `/Volumes/Model`）在 20:55:30 传输中止 ⇒ ⇒ omlx 扫描到它时 `open$NOCANCEL` 永久挂起**）· ⚠ **A-D30** ＝ code-server TCP 通但 HTTP 0 字节（⚠ ⚠⚥ **【2026-11-09 22:0x 根因收窄到「extension host agent 没起来 ⇒ 会话层无对端」** · ⚠ **「内存耗尽」假设被削弱**）⇒ ⇒ ⚠ **两台机器的推理面因此只剩 splash 8001/8002**）。

⚠⚠⚥ **⚠ 另需你确认的一条（新）**：⚠ **「探测端口」要不要立一条被审的约定**（⚠ 归 A2 观测口径）：⚠ **本轮我自己就踩了 A-D28 的坑**（⚠ 用 `bash -lc` 探测 ⇒ ⇒ 拿到假的「0 端口」）⇒ ⇒ **每个探针作者都可能踩一遍** ⇒ ⇒ **建议**：⚠ **① 仓内凡远端取端口面 ⇒ 解释器只许 `sh`**（⚠ 已落成合同）· ⚠ **② 人肉探测的约定写进 `AGENTS.md`**（⚠ ⚠ **「不许用 `bash -lc` 取端口面」**）。

⚠⚠⚥ **⚠ 再一条（⚠ 波及面比上面都大）**：⚠ **A-D28 这类「读法陷阱」是不是要做成【通用自检】** —— ⚠ 即：⚠ **凡是「用某工具读某面」的探针 ⇒ ⇒ 都要有一个「换个读法交叉验证」的备选路径**（⚠ 本轮 `lsof` + `netstat(sh)` + `/dev/tcp` 三路互校救回了全部结论）⇒ ⇒ **建议**：⚠ **进 `AGENTS.md` 的运行契约**（⚠ 或落成探针的固定三路互校）。

---

### 11.13 A-D28 的加固：把「远端解释器不许是 bash」钉成合同（2026-11-09）

⚠ **本节写的是「已加固」**（⚠ **仓内唯一一处代码改动**）⇒ ⇒ **其余全是只读诊断**。

⚠ **问题**：⚠ **A-D28** —— ⚠ **父进程是 bash 时，macOS 的 `netstat -an -p tcp` 静默返回空的 TCP 表**（⚠ 三机全中 · ⚠ 零报错）⇒ ⇒ **端口面被读成「0 个端口在听」**。

⚠ **为什么仓内原本没事**：⚠ `scripts/studio_facts_collect.py` 的远端解释器**恰好是 `sh -s`** ⇒ ⇒ **官方采集链路的端口面是真的**（⚠ `studio_ledger_anchor_audit.py` 走它）⇒ ⇒ **但正因它没事 ⇒ ⇒ 它【看不出自己差点瞎了】** ⇒ ⇒ **只能靠合同钉住**。

| 改动 | 内容 |
|---|---|
| `scripts/studio_facts_collect.py` | ⚠ 在 `collect_host()` 的 `argv` 处加**长注释**：⚠ 写清实测（`sh -s` 90+ / `zsh -c` 90+ / `bash -c` 0 / `bash -lc` 0）· ⚠ 写清「**读不到 ≠ 没有**」· ⚠ 写清「**判据：远端脚本里凡用 netstat/端口面 ⇒ 解释器不许是 bash**」 |
| `tests/test_studio_facts_collect.py` | ⚠ 新增 `RemoteShellChoiceContract`（⚠ **3 项**）：⚠ ① 远端解释器**是** `sh` · ⚠ ② **任何形式的 bash 都不许**（⚠ 含 `/bin/bash` / `zsh` / `/bin/zsh`）· ⚠ ③ 远端脚本**确实在采端口面**（⚠ 含 `netstat` + `LISTEN` ⇒ ⇒ 上面的约束才有意义） |
| 合同测试数 | ⚠ **28 → 31**（⚠ 守卫口径＝静态 `def test_` 计数） |

⚠ **零运行时影响**（⚠ 只加注释与测试 · ⚠ **不改采集逻辑**）⇒ ⇒ **天然可回退**（⚠ `git revert`）。

⚠ **本节【没做】什么**：⚠ **没有改任何远端机器**（⚠ 全程只读 SSH）· ⚠ **没有改 netstat 的行为**（⚠ 那是 macOS 的行为，⚠ 不是本仓能改的）· ⚠ **没有给别的仓加同样的合同**（⚠ ⚠ **但 `fleet_worker_drift_audit.py:243` 用 `bash -s`** —— ⚠ 那是打 **Linux bot**（⚠ 那边 `netstat` 是 Linux 的，⚠ 无此现象）⇒ ⇒ **暂不动**，⚠ 但记录在案）。

#### ⚠ A-D29 / A-D30 的结论边界（⚠ 根因未查明）

| 编号 | 现象 | 已排除 | 未查明 |
|---|---|---|---|
| **A-D29** | ⚠ `unit-studio-01` 的 omlx **进程活着但 8000 从没起来**（⚠ `server.log` 停在 11-08 20:55:30 的模型发现中途）· ⚠⚠⚥ **【2026-11-09 22:0x 根因坐实】**：⚠ **内核 USB 传输中止事件与 omlx 冻结在同一毫秒**（⚠ `20:55:30.793` kernel `IOUSBHostStream::abortGated` ⇒ **device 1 (My Passport 264F)**）⇒ ⇒ ⚠ **那个盘就是 `/Volumes/Model`**（⚠ `/dev/disk6` ＝ My Passport 264F · ⚠ APFS Physical Store ＝ disk6s1）⇒ ⇒ ⚠ **栈对得上**（⚠ `os_scandir` → `open$NOCANCEL`）⇒ ⇒ ⚠ **结论＝USB 盘停滞 ⇒ ⇒ 扫描卡死 ⇒ ⇒ 8000 从没起来** | ⚠ netstat 假阴性（⚠ 可靠路径双向确认）· ⚠ 端口被占（⚠ 无监听者）· ⚠ 内存 · ⚠ Python 死锁 · ⚠ 符号链接环（⚠ 实测无）· ⚠ 当前 `/Volumes/Model` 正常（⚠ `ls` rc=0 · ⚠ ⚠ **但「现在正常」不能反推「当时正常」**） | ⚠ **根因已坐实**（⚠ **USB 盘停滞 ＝ 直接证据**）⇒ ⇒ ⚠ **剩下的不是「为什么」，是「怎么修 + 怎么防」**（⚠ ① 重启 omlx 验证能否起来 · ⚠ ② **根因是 USB 介质的可用性 ⇒ ⇒ 长期解法是把模型目录移出 USB 卷**（⚠ 写动作 ⇒ ⇒ 待放行）· ⚠ ③ 加一条「模型目录不许指向 USB 卷」的机检（⚠ 候选）） |
| **A-D30** | ⚠ `unit-studio-01` 的 code-server **TCP 通但 HTTP 0 字节** | ⚠ netstat 假阴性 · ⚠ 反向 DNS 慢（⚠ 0.033 s）· ⚠ **进程内存不足**（⚠ **本轮实测：swap 0.00M · pageouts 354 · compressor 1.19 GB · `memory_pressure` 自评 free 32% ⇒ ⇒ 「内存耗尽」假设被削弱**）· ⚠ 端口被占 · ⚠ 事件循环坏了（⚠ `sample` 显示健康）· ⚠ **网络路径**（⚠ **本机自打同样 0 字节**）· ⚠ **僵留的旧实例占口**（⚠ **fd 15 归 61342 本人**） | ⚠ **根因收窄到「extension host agent 没起来」**（⚠ fd 16 ＝ ipc.sock · ⚠ 全机只有它自己一个端点 ⇒ ⇒ **会话层无对端**）⇒ ⇒ ⚠ **为什么这次没起来仍未查明**（⚠ 当前实例 20:21:49 被 launchd 以「service inactive / inefficient」重拉后启动 ⇒ ⇒ 上一实例是**干净退出（exit 0）**）⇒ ⇒ ⚠ **坐实只剩「重启复现」这一步**（⚠ **写动作 ⇒ 需放行**） |

⚠⚠⚥ **⚠ 一条方法论教训（⚠ 与 A-D25 同族）**：⚠ **本轮我自己也踩了 A-D28 的坑** —— ⚠ 我前面对两台 studio 的多次探测用的是 `ssh host 'bash -lc "…"'` ⇒ ⇒ **那些「netstat 无输出」的读数是假阴性** ⇒ ⇒ ⚠ **「8000 CLOSED」这类结论必须用可靠路径复核**（⚠ 本节全部结论**已用 `sh -s` 或 `/dev/tcp` 双路复核**）⇒ ⇒ **⇒ 「探测端口」这件事本身需要一个被审的约定**，⚠ 不然**每个探针作者都可能踩一遍**。

#### ⚠ 顺带量化：声明面 vs 在跑面（mini 的 23 个 `com.local.*`）

| 口径 | 数量 | 判读 |
|---|---|---|
| `config/runtime-snapshot.json` **声明**的 `com.local.*` | ⚠ **23** | ⚠ 快照只登记**名字** |
| **既没装 plist 也没加载作业**的 | ⚠ **2** | ⚠ `com.local.decision-svc`（⚠ **已按设计迁到 MBP** · ⚠ local-ops `8235560`「把『只该在 MBP 的能力』放回它该在的机器」⇒ ⇒ **不是漂移**）· ⚠ `com.local.magpie-webdav`（⚠ **A-D27**） |
| **在跑**的 | ⚠ **21** | ⚠ ⚠⚥ **它们的 plist 不在 `~/Library/LaunchAgents/`**（⚠ 在 `dotfiles/launchd/` 与 `local-ops/launchd/`）⇒ ⇒ ⚠ **「没装」不等于「没在跑」** ⇒ ⇒ ⚠ **按目录找 plist 会误判**（⚠ 与 A-D28 同族的第二个「读法陷阱」） |
| 装了但**没声明**的 | ⚠ **1** | ⚠ `com.local.ollama-server`（⚠ 系统域） |

⚠⇒⇒ **A-D27 的「plist 没了 ⇒ 服务没跑」这句话要收窄**：⚠ **对 `magpie-webdav` 成立**（⚠ 它确实既没装也没加载、且实测服务不通）⇒ ⇒ 但**不能推广成「LaunchAgents 目录里没有 ＝ 没在跑」**（⚠ 21 个反例）。

---

### 11.14 A-D29 的根因收窄：把「卡在哪一步」缩到「卡在哪个卷」（2026-11-09 21:2x）

⚠ **本节全是【只读诊断】**（⚠ 全程只读 SSH · ⚠ **没有重启、没有改配置、没有清缓存**）⇒ ⇒ **零运行时影响**。

⚠ **上一版（§3 的 A-D29 行）只说到「日志停在模型发现中途」** ⇒ ⇒ **只回答了「卡在启动阶段」，没回答「卡在哪一步」**。⚠ 本轮补上了决定性证据。

| 取证 | 结果 | 含义 |
|---|---|---|
| `sample 22189`（⚠ omlx 主进程） | ⚠ 栈顶 **`os_scandir` → `open$NOCANCEL`** | ⚠⚠⚥ `open$NOCANCEL` ＝ **不受信号中断的 open** ⇒ ⇒ **只有【卡住的卷】会这样**（⚠ 不是内存 · ⚠ 不是 Python 死锁 · ⚠ 不是端口被占） |
| 同栈的 `builtin_any` | ⚠ 在栈上 | ⚠ **它在遍历目录时逐个 open** ⇒ ⇒ 与「模型发现中途」日志**对得上** |
| `lsof -p 22189` 的 fd | ⚠ **fd 4 = `*:irdmi`（＝ TCP 8000）· 状态 CLOSED** | ⚠⚠⚥ **它确实绑过 8000、随后关掉了** ⇒ ⇒ **「绑定声明」与「实际没服务」并存**（⚠ 再次坐实「进程活着 ≠ 端口在」） |
| 模型目录 | ⚠ `Qwen3-14B-4bit -> /Volumes/Model/models/Qwen3-14B-4bit`（⚠ **建于 11-05** · ⚠ **早于 11-08 20:55 的冻结**） | ⚠ **可卡的对象只有一个**（⚠ 其余模型都在本地盘） |
| `diskutil info /Volumes/Model` | ⚠ **USB 协议的 APFS SSD** | ⚠⇒⇒ **最强假设＝该 USB 卷在 11-08 20:55 那刻失去响应 ⇒ ⇒ 扫描卡死 ⇒ ⇒ 8000 从没真正起来** |

⚠⚠⚥ **但这只是【最强假设】，不是结论** —— ⚠ 四态纪律：**「读不到」≠「没有」**：

- ⚠ **当前 `/Volumes/Model` 完全正常**（⚠ `ls` rc=0）⇒ ⇒ **不能反推「当时也正常」**；
- ⚠ **无符号链接环**（⚠ 实测）⇒ ⇒ **排除「无限递归」这一类**；
- ⚠ **11-08 20:55 那刻的卷状态不可回溯** ⇒ ⇒ **无法用现状证伪或证实**。

⚠ **要坐实需要两样东西**（⚠ **都还没做**）：

1. ⚠ **`fs_usage` 抓那次 open 的真实路径**（⚠ **需 root** ⇒ ⇒ 属放行项）；
2. ⚠ **重启 omlx 复现**（⚠ **属写动作 ⇒ 需放行**）。

⚠ **A-D30（code-server TCP 通但 HTTP 0 字节）本轮无新证据** —— ⚠ 仍卡在「主线程栈健康 · 无子进程 · 日志零报错」⇒ ⇒ ⚠ **仍是最强剩余假设：内存被两个 splash 引擎吃光**（⚠ 62 G used / 42 G wired / 仅 ~1 GB unused · ⚠ **未实证**）⇒ ⇒ ⚠ **两条同机同族 ⇒ 建议与 T-A28 同批观测面一次查清**。

⚠ **本节【没做】什么**：⚠ **没有动过 unit-studio-01 的任何进程、配置或文件**（⚠ 全程只读）· ⚠ **没有清 omlx 缓存、没有重挂 `/Volumes/Model`**（⚠ 都是写动作）⇒ ⇒ **零回退成本**。

---

### 11.15 批次 3 低风险段：T-A19c + WebDAV 重建 + AGENTS.md 运行契约（2026-11-09 22:0x）

⚠ **本节四项动作里，只有两项动了机器**（⚠ T-A19c 删两个文件 · ⚠ WebDAV 装一个作业）⇒ ⇒ **另两项是纯文档**（⚠ AGENTS.md 运行契约 · ⚠ 本节账）。⚠ **A-D29 / A-D30 的观测面全程只读。**

#### ① T-A19c —— 只删单元机那两份零消费者副本（⚠ 走「甲」）

⚠ **删前先验正本**（⚠ 只报存在性 + 权限 + 大小 + sha256 前 12 位 ⇒ ⇒ **永不回显任何值**）：

| 文件 | unit-studio-01 | infer-01（MBP 正本） | 判定 |
|---|---|---|---|
| `bot-passwords.txt` | ⚠ 406 B · `-rw-------` · `sha256:87e1a58804fb` | ⚠ 406 B · `-rw-------` · `sha256:87e1a58804fb` | ⚠ **逐字节一致 ⇒ 正本在 MBP** |
| `compute-i9-01-ops-password` | ⚠ 23 B · `-rw-------` · `sha256:5123d2e3f4dd` | ⚠ 23 B · `-rw-------` · `sha256:5123d2e3f4dd` | ⚠ **逐字节一致 ⇒ 正本在 MBP** |

⚠ **删除走 `/usr/bin/trash`**（⚠ 可回退 · ⚠ **不在单元机留备份** —— ⚠ 回退源 ＝ MBP 正本）⇒ ⇒ **单元机 `.secrets/` 清空到零文件**（⚠ 目录本身 700 留着）。

⚠ **验收**：`.secrets/` **残留文件数 ＝ 0**（⚠ 目录权限仍是 `drwx------`）· ⚠ `lsof` 命中 **0** · ⚠ 采集器源码零引用 · ⚠ `health.log` 凭据类错误 **0 行** · ⚠ **推理面未受影响**（⚠ splash 8001 `/v1/models` ⇒ **200** · ⚠ mihomo 9090 ⇒ **401**（secret 仍生效））。

⚠ **回退方式**：⚠ `/usr/bin/trash` 里的原件直接恢复，⚠ **或** 从 MBP 正本重新复制（⚠ 两者都可用 ⇒ ⇒ **删除不是单向门**）。

#### ② A-D29 / A-D30 —— 只读观测面（⚠ **零写动作**）

⚠ **A-D29 根因已坐实**（⚠ **不是假设了**）：

| 取证 | 结果 |
|---|---|
| ⚠ `log show`（⚠ 11-08 20:30~21:30） | ⚠ **`20:55:30.793` kernel: `IOUSBHostStream::abortGated: device 1 (My Passport 264F@02200000) endpoint 0x81 stream 17: aborting 1 requests`**（⚠ 同毫秒还有 `AppleUSBXHCIEndpoint::transferEvent: no transfer ring claimed event`） |
| ⚠ 设备身份闭合 | ⚠ `/dev/disk6` ＝ **My Passport 264F** · ⚠ USB · ⚠ 1.0 TB ⇒ ⇒ `/dev/disk7` 的 **APFS Physical Store ＝ disk6s1** ⇒ ⇒ **`/Volumes/Model` 就是这块盘** |
| ⚠ 时间闭合 | ⚠ omlx 的 `model_discovery` 最后一条日志 ＝ **20:55:30,832**「Discovered model: Qwen3-0.6B-4bit」⇒ ⇒ **下一个按序就是 `Qwen3-14B-4bit`**（⚠ **正是那个指向 `/Volumes/Model` 的符号链接**） |
| ⚠ 栈闭合 | ⚠ `sample 22189` ⇒ ⚠ `os_scandir` → **`open$NOCANCEL`**（⚠ 不可中断的 open ⇒ ⇒ **只有卡住的卷会这样**）· ⚠ **1583 次采样全在同一帧** |

⇒ ⇒ **A-D29 ＝ USB 盘停滞 ⇒ ⇒ omlx 扫描到它时永久挂起 ⇒ ⇒ 8000 从没真正起来。**

⚠ **A-D30 根因收窄到「会话层无对端」**：

| 取证 | 结果 | 排掉了什么 |
|---|---|---|
| ⚠ `lsof -nP -iTCP:3000` | ⚠ **fd 15 归 61342 本人** | ⚠ **不是僵留的旧实例占着口** |
| ⚠ 本机自打 `curl http://100.124.50.75:3000/` | ⚠ **同样 0 字节 / 8 s 超时** | ⚠ **不是网络路径问题** |
| ⚠ `lsof` 全机扫 `code-server-ipc.sock` | ⚠ **只有 61342 自己一个端点** | ⚠ ⇒ ⇒ **会话层无对端** |
| ⚠ `pgrep -P 61342` | ⚠ **0 个子进程** | ⚠ **extension host 没起来** |
| ⚠ `code-server.log` 历史 11 次启动 | ⚠ **凡出现 `Extension host agent started.` 的批次都能应答；没有的都不应答** | ⚠⚠⚥ **判别式完美吻合** |
| ⚠ 当前实例（20:21:49） | ⚠ 日志只走到 `Session server listening`；⚠ **没建自己的 session 日志目录**（⚠ `logs/` 下最新是 20261109T201557，属上一实例） | ⚠ **它卡在「HTTP 已监听」之后、「extension host」之前** |
| ⚠ 内存面 | ⚠ **swap 0.00M** · ⚠ **pageouts 354**（对 pageins 6.3M）· ⚠ **compressor 占 1.19 GB** · ⚠ `memory_pressure` 自评 **free 32%** | ⚠⚠⚥ **「内存耗尽」这条最强剩余假设被削弱**（⚠ **但没被排除** ⇒ ⇒ 不写成结论） |
| ⚠ fd 归属 | ⚠ 两个 code-server 进程的 fd **完全不碰 `/Volumes/Model`** | ⚠ **与 A-D29 不同源** |

⚠ **还差最后一步**：⚠ **为什么这次 extension host 没起来，仍未查明**（⚠ 前一实例被 launchd 以 **`service inactive` / `inefficient`** 停掉、⚠ **干净退出 exit 0**）⇒ ⇒ ⚠ **坐实只剩「重启复现」**（⚠ **写动作 ⇒ 需放行**）。

#### ③ WebDAV 服务端重建（P-4 · ⚠ 走「重建」）

⚠ **前置条件复核（先只读）**：⚠ rclone **1.76.0** 在（⚠ `/opt/homebrew/bin/rclone`）· ⚠ htpasswd 在（⚠ 600 · ⚠ 140 B）· ⚠ 数据目录在 · ⚠ mini 的 tailnet 地址 `100.64.110.118` 在 · ⚠ **8090 无占用** · ⚠ **plist 软链与作业都不在**（⚠ 与 A-D27 一致）。

⚠ **实施**：⚠ 按 `install.sh` 的口径建软链 `~/Library/LaunchAgents/com.local.magpie-webdav.plist` → `local-ops/launchd/mini/com.local.magpie-webdav.plist` ⇒ ⇒ `launchctl bootstrap gui/501` ⇒ ⇒ **⚠ bootstrap 后 `runs = 0` / `not running`** ⇒ ⇒ **手动 `launchctl kickstart -k` 才起来**（⚠ rclone PID 35628 · ⚠ `100.64.110.118:8090 (LISTEN)` · ⚠ 日志 `2026/11/10 05:42:29 WebDav Server started`）。

⚠ **验收**：⚠ 本机 PROPFIND（⚠ 真实凭据）⇒ **207 Multi-Status · 3285 B** ⇒ ⇒ 返回 `/clash/` `/magpie/` `/backups/` `/nightly-patrol.json` · ⚠ 无鉴权 ⇒ **401** · ⚠ 错口令 ⇒ **401** · ⚠ **两台 studio 到 `100.64.110.118:8090` ⇒ TCP OPEN ＋ HTTP 401**（⚠ **服务在应答**）。

⚠⚠⚥ **但「重建服务端」不等于「端到端通了」** —— ⚠ **两台 studio 都没有 `~/.config/clash.meta/webdav.creds`**（⚠ unit-studio-01 连 `clash-pull-webdav.sh` 都不在）⇒ ⇒ **消费端还没接上** ⇒ ⇒ ⚠ **这属于批次 4 层 B 分发链（⚠ T-B10 · ⚠ 依赖 P-3 裁决）**，⚠ **不在本轮范围**。

⚠⚠⚥ **顺手查出两条必须记账的事实**：

1. ⚠ **plist 注释与实物矛盾** —— ⚠ plist 里写着「**数据在内置盘**（⚠ launchd 读外置卷受 TCC 限制）」，⚠ **但数据目录实际是符号链接** `~/.local/share/magpie-webdav` → **`/Volumes/Lex/magpie-webdav`** ⇒ ⇒ `/Volumes/Lex` ＝ **USB 协议的 APFS SSD · 2.0 TB**（⚠ **与 unit-studio-01 的 `/Volumes/Model` 同一类**）⇒ ⇒ ⚠ **这个服务仍然有一个「USB 卷掉了就死」的脆弱面**（⚠ 注释该改，⚠ 属 T-B 系列 · ⚠ 本轮未改）；
2. ⚠ **「它当初怎么停的」有了新线索** —— ⚠ 历史日志最后一次成功启动是 **11-08 10:54:54**；⚠ 11-08 00:52~01:02 那段全是 `bind: address already in use` 的 30 秒重试（⚠ **与 A-D20 同族的重试风暴**）；⚠ **11-09 20:38 那次 plist 迁移是否同时带走了这个作业，仍未查明**（⚠ 与 A-D27 的 plist 消失同源未决）。

#### ④ AGENTS.md 运行契约 —— 两条人肉约定入文（⚠ 纯文档）

⚠ **用户裁决「两条都补」** ⇒ ⇒ 已补：

- ⚠ **第一条「远端取端口面 ⇒ 解释器只许 `sh`」** ⇒ ⇒ 已写进 `AGENTS.md` 的**新段 `## 探测口径契约（远端取面）`**（⚠ 含三机实测读数 · ⚠ 含「仓内合同不等于别的探针没犯」的自省 · ⚠ 含四态「读不到 ≠ 没有」）；
- ⚠ **第二条「换读法交叉验证」** ⇒ ⇒ 同段写入（⚠ **三路互校**（`lsof` ＋ `netstat`（`sh`）＋ `/dev/tcp` 真连接）· ⚠ **三层不许互相顶替**（进程活着 ≠ 端口在 ≠ 服务在应答）· ⚠ **plist 目录 ≠ 在跑面** · ⚠ **装在磁盘上 ≠ 起得来**）；
- ⚠ **契约表补两行**（⚠ `test_agents_md_contracts` **当场抓到** ⚠ `/bin/bash` 与 `/dev/tcp` 两个新路径 token 未登记 ⇒ ⇒ **当场补进表**）⇒ ⇒ **契约测试 14 项通过**。

⚠ **本节【没做】什么**：⚠ **没有重启任何服务**（⚠ omlx 没重启 · ⚠ code-server 没重启 · ⚠ **WebDAV 是新起的那个**）· ⚠ **没有清 omlx 缓存、没有重挂 `/Volumes/Model`** · ⚠ **没有动两台 studio 的任何文件**（⚠ T-A19c 只删了单元机那两个副本）· ⚠ **没有把凭据分发到两台 studio**（⚠ 属批次 4）⇒ ⇒ **零不可逆动作**。

### 11.16 批次 3 监管面段：P-5 裁决 ＋ T-A28 ＋ T-A29 ＋ T-A30（2026-11-10 06:2x~06:5x）

⚠⚠⚥ **本波的前提被实测改判** —— ⚠ 计划写「风暴**仍在继续**、日志**仍在涨**」，⚠ **实测：它已经停了**。

#### ① 风暴其实已经停了 —— 而且是被一次【没人记账的 plist 改写】停掉的

| 取证 | 结果 |
|---|---|
| ⚠ `mlx.error.log` 里的 `Errno 48` 行 | ⚠ **2066 条**（⚠ 首条 **11-08 20:24:05** · ⚠ 末条 **11-09 13:53:40**）⇒ ⇒ 与「每 30 秒一次」量级吻合（17.5 小时 × 120/时 ≈ 2100） |
| ⚠ daemon `runs` | ⚠ 当时 **277**（⚠ 每 30 秒失败一次）⇒ ⇒ **现在是 1** |
| ⚠ daemon 进程 | ⚠ PID **14116** · lstart **11-09 13:53:40**（⚠ **与风暴末条同秒**） |
| ⚠ plist mtime | ⚠ **11-09 13:53**（⚠ **被人改写过**）⇒ ⇒ **改写那一刻，风暴结束** |
| ⚠ plist 的 `--host` | ⚠ 从 `0.0.0.0` 改成 **`100.74.244.58`**（⚠ **只绑 tailnet**）⇒ ⇒ 台账里「绑 0.0.0.0 全接口」**这句已腐** |
| ⚠ 现在的监听 | ⚠ `lsof` ⇒ `TCP 100.74.244.58:8000 (LISTEN)`（⚠ PID 14116）· mini 与 MBP 双向 curl ⇒ **401**（⚠ 服务在应答，要 key） |

⇒ ⇒ **风暴是被「改写 plist ＋ daemon 独占端口」顺手停掉的** ⇒ ⇒ ⚠ **A-D20 从「正在烧」变成「已烧完 2066 条、已自愈」** ⇒ ⇒ ⚠ **T-A29 的原始目标（止住还在烧的风暴）已经不成立** ⇒ ⇒ 本波改成做**结构性收口**。

⚠⚠⚥ **但「风暴停了」≠「两个监管者合并了」** —— ⚠ **crontab 里那个哨兵一分钟一次还在跑** ⇒ ⇒ 它只是【因为端口在听】所以没动作 ⇒ ⇒ **结构冲突还在，只是睡着了**。

#### ② P-5 裁决（⚠ 用户 2026-11-10 拍板）：**留 daemon，哨兵不再起 omlx**

> ⚠ **本波留下的两条需人工到场的事（⚠ 需 sudo）**：⚠ ① daemon plist 的死代理 ＋ ② `KeepAlive` 语义 ⇒ ⇒ **人工修复步骤与回滚命令见 [studio-01 · omlx daemon plist 人工修复手册](2026-11-10-STUDIO-01-OMLX-DAEMON-PLIST-RUNBOOK.md)**。

⚠ **落地方式与计划里「甲/乙」两条互斥路线都不同**：

| 项 | 计划里的假设 | ⚠ 本波实际做法 |
|---|---|---|
| ⚠ 撤谁 | ⚠ 甲＝撤 cron 哨兵 · 乙＝撤 daemon（⚠ **两条都要 sudo**） | ⚠ **不撤任何作业**（⚠ ⇒ **零 sudo**）⇒ ⇒ **只把哨兵对 omlx 的【管辖权】摘掉**（⚠ cron 是用户级 ⇒ 不需要 sudo）⇒ ⇒ **daemon 独占** |
| ⚠ 哨兵还干什么 | ⚠ 未知 | ⚠ **仍管**挂载外置阵列 ＋ 保 Tailscale 在跑（⚠ 那两段与 omlx 无关）⇒ ⇒ **哨兵不退役，退成【观测者】** |
| ⚠ 代价 | ⚠ 未知 | ⚠⚠⚥ **omlx 干净退出（exit 0）不再有人拉起**（⚠ daemon 的 `KeepAlive{SuccessfulExit=false}` ⇒ 只在【失败】时重启）⇒ ⇒ **这一路没有兜底** ⇒ ⇒ 记 **USER-ACTIONS #144**（⚠ 修法要改 plist ⇒ 需 sudo ⇒ 该机无免密 sudo ⇒ 需人工到场） |

#### ③ T-A28 监管面补观测（studio-01，⚠ 只加观测 ＋ 一次行为收口）

⚠ **落了四处**：
- ⚠ **哨兵脚本归仓**：⚠ 新增 `dotfiles/bin/ensure-studio-services.sh`（⚠ 仓内单一真源）＋ `dot/hosts/studio-01/links.txt` 加软链行（⚠ 真机暂用直改 ⇒ 待 T-B01 同步后改软链）
- ⚠ **哨兵每次执行落一条记录** → `~/Library/Logs/WorkAgent/sentinel.log`（⚠ 字段：端口面 ＋ **占用者真身份** ＋ daemon 四项 ＋ `verdict`）
- ⚠ **破掉 crontab 的 `>/dev/null 2>&1`** ⇒ ⇒ 改成 `>> ~/Library/Logs/WorkAgent/sentinel.cron.log 2>&1`（⚠ **失败能出声**）
- ⚠ **身份注释订正**：⚠ 原文写 `unit-studio-02`（⚠ **那台机不存在** ⇒ ⇒ 这就是 A-D4 身份污染的源头）

⚠⚠⚥ **当场抓到的真缺陷（⚠ 第一版脚本自己写错了）**：
- ⚠ **身份必须另取** —— ⚠ `lsof` 的 `COMMAND` 对打包二进制给的是 **`python3.1`** ⇒ ⇒ 第一版按 `*omlx*` 匹配 ⇒ ⇒ **把 daemon 自己的实例误判成「非 omlx 占用」** ⇒ ⇒ **假 WARN** ⇒ ⇒ 改用 `ps -o comm=`（⚠ 只取可执行名 ⇒ 不回显命令行参数）⇒ ⇒ 现在读到 `real=omlx-server` ⇒ ⇒ **判据对了**；
- ⚠ **判「是不是 omlx」用两个信号任一成立**：⚠ ① `ps -o comm=` 含 omlx ② 占用者 PID = daemon 报的 PID；
- ⚠ **日志有上界**：⚠ 超 1 MB 留最近 500 行（⚠ 每分钟一条 ⇒ 不设界会一直长）。

⚠ **回退**（⚠ 两条都在 ⇒ ⇒ 一条命令可退）：⚠ `~/.local/bin/ensure-studio-services.sh.bak-20261110-062958`（⚠ 旧脚本）＋ `~/Library/Logs/WorkAgent/crontab.bak-20261110-063004`（⚠ 旧 crontab）。

#### ④ T-A30 监管面机检（mini 侧，⚠ 只读）

⚠ **判据换了** ⇒ ⇒ 「端口现在在听」**证明不了**「它是被监管者拉起来的」⇒ ⇒ 采集器新增【监管面成功痕迹】一项：`daemon`（state/runs/last_exit/pid）· `mlx_trace`（omlx 自己的启动痕迹）＋ `sentinel_trace`（哨兵的成功启动 echo）· `sentinel_log`（哨兵观测日志的存在性/大小/末行）· `mlx_log_written_after_boot`（⚠ **三态**：⚠ 读到 1/0/读不到 ⇒ **不许把「读不到」折成 False**）。

⚠ **合同测试 +8 项**（⚠ 共 **39 项全绿**）⇒ ⇒ 含两条负向面：⚠ **没有痕迹块 ⇒ 不许编造监管者**（⚠ 而端口面照样读得到 ⇒ ⇒ 两条面不许互相顶替）＋ ⚠ **远端脚本按行判「无写动作」**（⚠ ⚠ 子串判法会自己吓自己 —— ⚠ `netstat -an -p tcp` 里就含 `cp `，⚠ `Application` 里就含 `cat`）。

⚠ **实测（两台机，2026-11-10 06:3x）**：

| 机 | daemon | 哨兵日志 | 痕迹 |
|---|---|---|---|
| **studio-01** | ⚠ `running` · `runs=1` · `pid=14116` · `(never exited)` | ⚠ **present**（⚠ **cron 自跑**，⚠ 末行 06:31:00 · ⚠ `verdict=OK`） | ⚠ `Application startup complete.` ＋ 哨兵 echo（11-08 20:24:01） |
| **unit-studio-01** | ⚠ `running` · ⚠ **`runs=3`** · `pid=79460` | ⚠ **absent**（⚠ 该机无哨兵 ⇒ **不许折成「它坏了」**） | ⚠ 无（⚠ 那台机的痕迹在别的日志面 ⇒ **不猜**） |

⚠⚠⚥ **顺带查出两条**：
1. ⚠ **unit-studio-01 也有同名 system LaunchDaemon**（⚠ `com.local.work-agent.studio-omlx` · ⚠ `runs=3` ⇒ ⇒ **它被重启过 2 次**）⇒ ⇒ §8 那条「unit-studio-01 的 omlx **由谁监管**」**现在有答案了**（⚠ 但**谁写的、为什么重启**仍未知）；
2. ⚠ **unit-studio-01 的 `mlx_log_written_after_boot = false`**（⚠ ⇒ 那台机开机后 daemon 的 stdout 日志没被写过）⇒ ⇒ ⚠ **它的成功痕迹在别的面** ⇒ ⇒ **不猜**。

#### ⑤ A-D30 二次复现（⚠ 本波**没做**写动作 —— 是它自己复现的）

⚠ code-server 在 **今天 06:00:44** 又自动起了一次（⚠ PID 78519 · lstart 实测）⇒ ⇒ ⚠ **仍是 0 字节**（⚠ tailnet 与 127.0.0.1 双向实测 `http=000`）⇒ ⇒ ⚠ **A-D30 从「可疑」变成「可稳定复现」** ⇒ ⇒ ⚠ **根因仍未查明**（⚠ `Extension host agent started.` 仍不出现）⇒ ⇒ **最后一步「重启复现」需单独放行**（⚠ 写动作 ⇒ 记 **USER-ACTIONS #146**）。

⚠⚠⚥ **另一条必须记账的事实**：⚠ **studio-01 的 daemon plist 里 `HTTP(S)_PROXY=http://127.0.0.1:7890`** ⇒ ⇒ ⚠ **而 studio-01 根本没有代理**（⚠ 7890 不在听）⇒ ⇒ ⚠ **omlx 的任何出网请求都会走一个死代理** ⇒ ⇒ 记 **USER-ACTIONS #145**（⚠ 改 plist 需 sudo）。

#### ⑦ 顺带查出一条【同源】的假失败源（⚠ 不是本波引入，是本波撞见的）

⚠⚠⚥ **studio-01 的登录 shell 把每个请求都发往一个【不存在的代理】** —— ⚠ **这正是「读不到 ≠ 坏了」的现成样本**：

| 取证 | 结果 |
|---|---|
| ⚠ **注入链** | ⚠ `~/.zshenv` ⇒ source `~/.config/work-agent/env.zsh` ⇒ ⇒ **无条件** source `~/.config/work-agent/proxy.zsh` ⇒ ⇒ 导出 `HTTP_PROXY`/`HTTPS_PROXY`=`http://127.0.0.1:7890` · `ALL_PROXY`=`socks5h://127.0.0.1:7890`（⚠ `NO_PROXY` **不含尾网段**） |
| ⚠ **那台机没有代理** | ⚠ 7890 不在听（⚠ 端口面实测）⚠ 而文件注释写着「代理由 WorkAgent 经 SSH 隧道提供在 127.0.0.1:7890」⇒ ⇒ **那条隧道现在不在** |
| ⚠ **假失败的读数** | ⚠ `curl http://100.74.244.58:8000/v1/models`（默认走代理）⇒ **`http=000` · exit 7 · 0.0004 s**；⚠ 加 `--noproxy '*'` ⇒ ⇒ **`http=401`**（⚠ 带 key ⇒ **`200`**）⇒ ⇒ **同一个服务、两种读数** |
| ⚠ **影响面** | ⚠ **凡走代理的进程都中招**（⚠ curl / node / pip / npm / git）⚠ 且 **连对端 studio 与 mini 的尾网地址也走代理**（⚠ 实测两处都秒拒） |

⚠ **与 daemon plist 是同一个病根**（⚠ plist 里烤着同一组值）⇒ ⇒ **修 plist 不会自动修 shell** ⇒ ⇒ **两处要各自修** ⇒ ⇒ 记 **USER-ACTIONS #147**。
⚠⚠⚥ **这条撞见的直接后果**：⚠ **§11.16 之前那份「curl 000」的读数不能再直接当「服务挂了」** —— ⚠ **本手册（§11.16 配套 runbook）里的所有 curl 都加了 `--noproxy '*'`**（⚠ 且手册里写明了这个坑）。

#### ⑥ 本波【没做】什么

⚠ **没改 daemon 的 plist**（⚠ 需 sudo）· ⚠ **没撤任何 launchd 作业** · ⚠ **没重启 omlx / code-server** · ⚠ **没动 unit-studio-01 的任何文件** · ⚠ **没把凭据分发到两台 studio**（⚠ 属批次 4）· ⚠ **没同步 dotfiles 到 studio-01**（⚠ 属 T-B01）⇒ ⇒ **零不可逆动作**。
