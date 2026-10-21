# 2026-10-20 三机互联与 Studio 配置差距审计

观测时间：2026-10-20 12:40–13:31 UTC（21:31 中国时间）。目标是从 Mac mini 对照 MBP 与 Mac Studio，确定 Studio 后续互联、同步和推理接入缺口。除此前按授权启用 Studio 的 Tailscale Serve、MBP 的 Tailscale DNS 外，本次给 Mini 与 MBP 的 iTerm DynamicProfiles 增加 Studio Profile，并在 MBP 添加已验证主机密钥的 `studio-ts` 别名；Magpie 三机均更新至 0.1.1297。WebDAV 期间做过一次 Mini restore（本机旧状态由 Magpie 留在 sync 备份中），并在 Studio 将 `library=no` 后恢复同步。没有 SSH 主机密钥绕过，也没有发起模型推理。

## 机器现状

| 机器 | 实测硬件与系统 | 已核实的角色/服务 | 主要缺口 |
|---|---|---|---|
| Mac mini | Mac16,11 / M4 Pro / 24 GB / macOS 27.0；系统盘可用 92 GiB，Model 可用 633 GiB，Lex 可用 1.5 TiB | Tailscale `100.64.110.118`；WebDAV 服务监听 tailnet `:8090`，Magpie 0.1.1297，library 同步成功于 21:26、自动 15 分钟；iTerm 车队源仍为 14 个 Profile，另有本地 Studio Profile | MBP 连接当前走 DERP；Studio 尚未进入 dotfiles 车队源；WebDAV 不同步 iTerm/系统设置 |
| MBP | Mac17,6 / M5 Max / 128 GB / macOS 27.0.1；系统盘可用 325 GiB | Tailscale `100.68.80.44`；已打开 `Use Tailscale DNS`，MagicDNS 可解析 Studio；OMLXC 观测 MBP 节点健康；iTerm 已有 Studio Dynamic Profile；`studio-ts` SSH 别名连接成功，Studio ED25519 key 已在 `known_hosts` 中匹配；Magpie 0.1.1297，WebDAV library 同步成功于 21:25，自动周期 15 分钟 | 到 mini、Studio 的 Tailscale 路径仍经 DERP(bjc)；全局 `cockpit` 启动器误用 Python 3.9，导入时因 `dict | None` 语法报错；非交互 SSH PATH 找不到 `uv` |
| Mac Studio | Mac17,14 / M5 Max / 64 GB / macOS 27.0；系统盘可用 808 GiB，SHAREDMODEL 可用约 1.0 TiB | oMLX LaunchAgent 正在运行，只监听 `127.0.0.1:18080`；Studio/WorkAgent 两个本机 iTerm Profile 已配置；mini 和 MBP 均有 Studio SSH Profile；代理隧道运行；Tailscale Serve tailnet-only；Magpie 0.1.1297，providers/settings/profiles/usage 同步成功于 21:26，自动周期 15 分钟 | OMLXC 尚无 Studio 节点；Studio 的 WebDAV `library=no`（library 本地保留，未同步），因为 `library/skills/browser` 导入失败；健康回执需继续观察周期新鲜度；存在未运行的旧端口转发 LaunchAgent |

## 互联与终端

- Tailscale 成员包括 mini、Studio、MBP、Y7000P。mini ↔ Studio 与 mini ↔ Y7000P 为直接路径；MBP ↔ mini/Studio 当前经 DERP(bjc)，测得约 12–25 ms。Studio 与 MBP 的 `tailscale netcheck` 均报告 UDP 可用、映射不随目标变化，并检测到 UPnP/NAT-PMP/PCP；但实际仍未建立 MBP ↔ Studio 直连。DERP 路径仍为加密 tailnet 通信，不代表连接不可用。
- 排查确认 MBP 原先关闭 Tailscale DNS，导致操作系统无法解析 Studio 的 MagicDNS 名称。已在 MBP 执行 `tailscale set --accept-dns=true`；复核 `mac-studio.tail0483a1.ts.net → 100.74.244.58` 成功，MBP 无 `--resolve` 的 HTTPS `GET /v1/models` 返回 200、41 个条目。DNS 设置只启用 tailnet 的分域解析，系统 DNS 仍为原来的 `192.168.17.254` 和 `223.5.5.5`。路径仍经 DERP，故 DNS 已通不等于直连已建立。
- Studio 已启用 `https://mac-studio.tail0483a1.ts.net/`，由 Tailscale Serve 转发至 `127.0.0.1:18080`，状态明确为 tailnet only。从 mini 和 MBP 发起只读 `GET /v1/models` 均得 HTTP 200、41 个条目，包含已修复的 MiniCPM；没有执行 `/v1/chat/completions`。oMLX API 本身没有额外应用层认证，访问边界是 tailnet 身份与策略。
- SSH 从 mini 到 Studio、MBP、Y7000P 均在 `BatchMode` 和 `StrictHostKeyChecking=yes` 下成功。反向检查发现 Studio 没有 mini/MBP 别名，MBP 没有 Studio 别名；Studio 到 mini/MBP、MBP 到 Studio 的裸 Tailscale IP 连接会因没有已知 ED25519 主机密钥而拒绝。没有绕过验证或复制私钥。
- mini 与 MBP 的 iTerm DynamicProfiles 现各有独立 `SSH · Mac Studio` Profile，命令为 `ssh studio-ts`；MBP `studio-ts` 已使用 `100.74.244.58` 的已知主机密钥连接成功。Studio 本机配置仍按工作站说明；dotfiles 生成器/车队清单尚未改，因此这两份 Profile 是机器本地增量，未进入 Magpie WebDAV，也未成为 dotfiles 的持久源配置。

## WebDAV 与本地服务

- mini 上 rclone WebDAV 仅监听 tailnet 地址 `100.64.110.118:8090`。Magpie 三机均为 0.1.1297。Magpie 可同步 providers（配置含 API keys）、settings、profiles、library、usage；不传输各 App 的登录态。
- MBP 和 Mini 的 WebDAV library 同步分别在 21:25、21:26 成功，自动周期为 15 分钟。Studio 因每次启用 library 时都在导入 `library/skills/browser` 阶段报 `rename .incoming-…/browser: no such file or directory`，当前为 `library=no`；providers/settings/profiles/usage 于 21:26 成功同步，Studio 原有 library 留在本机未删除。同步输出显示 providers 被另一台设备的较新配置替换，Magpie 将原值留在本机 `~/.config/magpie/sync`。
- 排障中三机同时手动同步导致客户端在 rclone 仍写约 60.7 MB 的 `magpie.magpie-backup` 时读取到部分文件，短暂出现 4–5 MB 和 `unexpected EOF`。通过 `lsof` 与文件长度增长确认这是非原子上传窗口，不是最终文件损坏；MBP 上传于 21:25 完成，随后 Studio（不含 library）与 Mini 顺序复测成功。Mini 的 `magpie webdav restore` 是从服务器恢复本机 providers/library；覆盖前的 Mini 状态保存为 `~/.config/magpie/sync/2026-10-20-212000-before-restore.magpie-backup`，可用 `magpie webdav undo` 回退。当前各机自动周期已设为 15 分钟；Studio library 仍排除在外。
- Studio 的 `com.local.omlx-port-forward` 仍装有，但当前 `state=not running`、最近退出码 1。脚本只绑定 loopback `127.0.0.1:8000` 并转发到 `127.0.0.1:18080`；新 Serve 已承担 tailnet 访问，旧服务是否仍有消费者需先确认后再清理。
- Studio 的健康 LaunchAgent 注册 `StartInterval=900`。审计中先确认回执 12:58 UTC 后约 31 分钟未更新，`runs=14 / last exit=0`；随后 `launchctl kickstart` 成功触发第 15 次运行，13:30 UTC 新回执为 node `OK`、oMLX HTTP 200、第二主机配置备份 `SECOND_HOST_CONFIG_VERIFIED`。Launchd 仍显示 900 秒 interval；下一次自然周期尚未观测，因此周期恢复仍待后续观察。

## OMLXC 与模型接入

- MBP 上 `omlxc status --json` 为 `ready / degraded=false / storage_healthy`，但 `nodes list` 只有 mini、MBP、Y7000P，没有 Studio。当前 OMLXC 快照里还报 inventory drop：mini LM Studio 77→12、MBP LM Studio 75→2、mini Ollama 6→4、MBP Ollama 6→3、Y7000P LM Studio 77→43。先核对清单来源和最近重扫结果，再决定是否接受新基线；不要直接 reset-inventory-baseline。
- Studio 的物理 oMLX 与 Tailscale Serve 已可达，不等于已进入 OMLXC/AetherForge 正式路由。接入仍需在 OMLXC 仓按 Broker/workflow 锁和配置审查流程登记节点、backend、容量与模型 placement；AetherForge 只登记业务 alias。当前 AetherForge 工作树有用户未提交改动，必须保留；此前认证入口出现过 401，本次未重放写入或推理调用。
- MiniCPM 修复已记录于 [Studio 模型迭代报告](2026-10-20-STUDIO-MODEL-ITERATION.md)。27B 候选的基准、资源与质量评测仍未完成；任何推理必须按当前入口政策走 BOS → AetherForge → OMLXC，而非直接调用 Studio API。

## 建议落地顺序

1. 已在 mini/MBP 安装本地 Studio iTerm Profile，并在 MBP 建立 `studio-ts` 连接；后续应把该事实并入 dotfiles 源清单及生成器 worktree，再跨机验收。
2. Magpie 已在三机统一到 0.1.1297，Mini/MBP 同步 library，Studio 同步其它数据但暂排除 library。继续调查空 `browser` 目录的导入缺陷；不要同时对同一大备份执行手动同步，先确认前一客户端上传完成。
3. 通过 OMLXC 正式工作流登记 Studio 节点，修复/确认 AetherForge 401 后做 BOS 路由验收；Workspace 的 Agent Brief 当前 claims readiness 为 `BLOCKED`，同时 `agent-workflow observe --json` 有过期锁/升级项，且 AetherForge 有未提交改动。本轮未越过这些治理边界或直接改用户已有差异。
4. 检查 Studio 健康 LaunchAgent 的真实周期运行记录；核实旧 `omlx-port-forward` 是否有消费者，再决定保留或停用。
5. 单独安排 macOS 27.0 → 27.0.1 更新与重启；账户登录、原生隐私授权和 FileVault 冷启动仍需各自验收。

项目检查结果：`python3 scripts/project_check.py` 通过（61 个候选任务、DAG、来源、文档与 shell syntax）；`git diff --check` 通过。本报告不把节点注册、WebDAV 修复、直连或推理评测标为已完成。


## 2026-10-21 追加核验

观测时间：2026-10-20 23:24–23:31 UTC（2026-10-21 07:24–07:31 中国时间）。

- **Studio ↔ Mini/MBP SSH 与 iTerm 已配置并实连**：Studio 原先没有 Mini/MBP 主机别名和通用用户密钥。新增专用 ~/.ssh/id_ed25519_fleet，公钥追加到 Mini、MBP 的 authorized_keys，追加前分别保留为 ~/.ssh/authorized_keys.before-studio-fleet-20261021；Studio 原 ~/.ssh/config 备份为 ~/.ssh/config.before-studio-fleet-20261021。Studio 新增 mini-ts（100.64.110.118）与 mbp-ts（100.68.80.44）别名，均设置专用 IdentityFile、IdentitiesOnly yes、StrictHostKeyChecking yes。首次通过 tailnet 建立连接时接受并保存对应主机密钥后，ssh mini-ts true 与 ssh mbp-ts true 均通过。
- Studio 的 ~/Library/Application Support/iTerm2/DynamicProfiles/fleet-connections.json 新增 SSH · Mac mini、SSH · MacBook Pro 两个 Profile。JSON 解析成功，配置文件 SHA-256 为 ba723a555b51f55cfe8066ccd31b2319f728726a21ea611c256183b4063f5f45。当前只是 iTerm DynamicProfiles 本机增量，尚未纳入 dotfiles 生成器；dotfiles 主树有大批暂存删除和未提交改动，未碰其主树或生成器。
- **WebDAV 当前状态**：Mini 在 07:16、MBP 在 07:22、Studio 在 07:12 报告最近同步成功，三机均为 15 分钟自动周期。Studio 仍为 library=no；07:25 状态提示 providers 被较新配置替换，旧副本保留在 ~/.config/magpie/sync。没有执行 restore、dismiss 或并行手动同步。
- **Studio 健康监测未持续运行**：当前 LaunchAgent plist 通过 plutil -lint，配置的周期仍是 900 秒；但在 gui/501 与 user/501 域均查不到已加载服务，健康回执停在 2026-10-20 17:34 UTC。尝试按现有 plist 执行 launchctl bootstrap gui/501 返回 Bootstrap failed: 5: Input/output error，未绕过错误或改写 plist；周期恢复仍未验证。
- **正式模型接入仍受治理门禁阻断**：Workspace agent-workflow observe --json 为 ok=false / decision=escalate，唯一锁是 2026-10-11 创建、2026-10-12 已过期的 observer-readonly 锁，当前无有效写锁。没有清锁、改写 OMLXC/AetherForge 或发起推理。需经原生工作流恢复后，再继续节点登记与模型评测。

本轮 python3 scripts/project_check.py 通过（61 项候选任务、DAG、来源、文档与 shell syntax）；git diff --check 通过。iTerm Profile 文件已通过 JSON 语法验证并完成两台远端 SSH 连通验证；没有验证 iTerm GUI 刷新、健康 LaunchAgent 周期恢复、WebDAV 的 Studio library 导入或正式模型路由。


## 2026-10-21 ClashX Meta 更新核验

- Mini 当前 ClashX Meta v1.4.45、mihomo v1.19.31；MBP 当前 ClashX Meta v1.4.46、mihomo v1.19.32。Studio 未安装 ClashX Meta。两机 config.yaml 均未设置 external-ui，使用客户端内置面板。
- 上游官方最新稳定版为 ClashX Meta v1.4.46（2026-10-01）与 mihomo v1.19.32（2026-09-30）；Alpha 预发布不作为本次生产更新目标。官方来源：[ClashX.Meta v1.4.46](https://github.com/MetaCubeX/ClashX.Meta/releases/tag/v1.4.46)、[mihomo v1.19.32](https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.32)。
- 已下载 Mini 更新包至 /tmp/ClashX.Meta-v1.4.46.zip，SHA-256 与 GitHub Release API 公布摘要相同：b98426e9ab51b7f01afb2f5491571034d17de3aecab36d4e346771ff9d5ce96d。解包后版本为 v1.4.46，包含 arm64，codesign --verify --deep --strict 通过；包为 ad-hoc 签名。尚未安装或重启代理，故 Mini 当前内核/面板未更新。
- 应用 GUI 的 computer-use 命令不可用：执行 orca skills get computer-use 返回 command not found。computer-use 技能要求所选 CLI 不可运行时停止，不允许改用其他 UI driver；因此未改用 UI 自动化。也未清除 quarantine、绕过 Gatekeeper 或手工替换运行中的代理应用。下载/解包文件留在 /tmp，可后续经应用内 Sparkle 更新器完成。
- MBP 的 com.local.clash-dist-serve 是 Y7000P 配置文件分发服务，不是 Mihomo Dashboard；本次未把它误当面板服务改动，也未修改 dotfiles 主树。

另：Studio 健康脚本已按固定 release 路径手动运行一次，回执时间为 2026-10-20 23:36 UTC（2026-10-21 07:36 CST），node=OK、loopback backend HTTP 200；outcome 仍为 NOT_MEASURED。这是单次探测，不代表 15 分钟 LaunchAgent 周期恢复。


## 2026-10-21 08:10 追加复核

- **恢复 Studio tailnet API 可达性**：现场 `com.local.work-agent.studio-omlx.plist` 于 08:06 更新，当前 LaunchAgent 明确监听 `127.0.0.1:8000`；`/v1/models` 本机 HTTP 200。原 Tailscale Serve 仍代理至 `127.0.0.1:18080`，MBP 访问旧目标返回 502。已把 Serve 的 loopback 目标改为 `127.0.0.1:8000`，Serve 仍显示 tailnet only；从 MBP 与 Mini 原 URL 复测均为 HTTP 200、模型目录43项。没有发起推理请求。回退命令为 Studio 上 `tailscale serve --bg --yes http://127.0.0.1:18080`。
- **路径状态**：Studio → Mini 的 Tailscale ping 通过 IPv6 直连（约1ms）；Studio → MBP 连续10次仍经 DERP(bjc)，约14–23ms。Tailnet HTTPS 到 Studio 已恢复，但 MBP ↔ Studio 直连尚未实现。
- **健康监测诊断**：health脚本默认探测18080，故在当前端口布局下新回执记录 `service=NOT_RUNNING_OR_UNREACHABLE`；它没有调用模型。`com.local.work-agent.studio-health` 在 gui/501、user/501 均未登记，普通用户 bootstrap 仍报 `EIO`；非交互 sudo 要求管理员密码，未执行提权操作。默认端口探测写入一条不可达回执后，我又通过固定 release 显式设置 `WORK_AGENT_BACKEND_HEALTH_URL=http://127.0.0.1:8000/v1/models` 手动刷新：HTTP 200、node `OK`、outcome `NOT_MEASURED`。该环境覆盖仅用于本次验证；plist/health默认端口未变，自动健康任务的端口合同与LaunchAgent常驻问题仍待修复。
- **模型计数/配置差异**：当前 `/v1/models` 返回43项；既有审计记为41项。现场 oMLX 端口/参数与仓库声明的18080、并发2配置存在差异，可能来自本次运行期间的新配置更新；只记录实测，没有覆盖现场plist或改服务参数。需先确认权威端口/配置，再统一 health、oMLX安装器与Serve。

本次只修改 Studio 的 Tailscale Serve loopback upstream；没有调整监听地址、生产路由、模型、LaunchAgent、WebDAV或SwiftBar周期。