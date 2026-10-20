# Studio 配置与操作

节点`ai-infer-01`，Apple M5 Max / 64GB；物理推理后端由既有omlxc/AetherForge后续接管。本仓不新增生产模型网关或OMO writer。

## 已安装与配置

日常软件、iTerm/Zsh、编辑器、Git及按需容器环境的后续补齐见[Studio工作站说明](../../docs/STUDIO_WORKSTATION.md)；声明式安装清单为`workstation.Brewfile`，增量用户配置入口为`configure-workstation.py --apply`。

- Apple CLT、Homebrew 7.0.9、uv 0.12.23、Python 3.12.15、Node 24.22.0 LTS、Git、gh、jq、ripgrep、tmux、现代rsync、shellcheck、Poppler、Pandoc、Bun。
- Chrome、iTerm、VS Code与中文/Python/Ruff/Remote SSH扩展、LM Studio（标准`/Applications`位置，已初始化）、oMLX 0.6.4、Tailscale 1.104.1。
- Codex 0.163.0、Claude Code 2.1.303、OpenCode 1.19.3。账户认证未从其他主机复制；仓库使用专用deploy key，读写权限仅本仓。
- 防火墙与隐身模式开启，FileVault/SIP/Gatekeeper保留；AC防休眠、断电自动恢复、上海时区。macOS 27.0.1更新需要重启，尚未执行。
- 依赖精确锁见`requirements.lock`，软件来源/校验见`toolchain.lock.json`；运行事实另见交付回执。

## 服务与代理

| 用户LaunchAgent | 用途 |
|---|---|
| `com.local.work-agent.studio-proxy` | Studio通过受限SSH密钥连接mini，在本机127.0.0.1:7890借用mini代理；支持断线重连 |
| `com.local.work-agent.studio-omlx` | oMLX原生CLI，127.0.0.1:8000，2并发、48GB内存上限 |
| `com.local.work-agent.studio-health` | 每15分钟写本地健康回执，无通知 |
| `com.local.work-agent.studio-snapshot` | 每日03:15追加配置快照，无自动清理 |

Ethernet/Wi-Fi系统HTTP/HTTPS代理与终端环境均使用7890；Node开启环境代理。LAN与本机目标绕过代理。mini必须保持开机、网络与Clash运行。SSH密钥仅允许转发mini的127.0.0.1:7890，禁止shell与其他端口。

Tailscale已登录并通过SSH核验。用户LaunchAgents依赖用户登录；FileVault冷启动仍需解锁，未验证重启后的全无人值守恢复。

## 模型与使用

oMLX同时扫描内置模型目录和外盘`/Volumes/SHAREDMODEL/lmstudio`，内置目录优先，同名默认模型保持原副本。外盘现发现41个模型条目；LM Studio索引52个本地条目，格式支持分别验收。

已有库的`Qwen3.6-27B-MLX-4bit`复制到Studio内置盘：15文件/16.08GB，逐文件散列与源一致。目录名不代表已验证的上游版本，原始revision尚未建立。默认16K上下文、4K最大输出，关闭远程代码信任、自动模型回退和图形App自启服务；小型0.6B模型隐藏。

浏览器打开`http://127.0.0.1:8000/admin`，桌面有“Studio模型管理”快捷方式。内置27B与外盘Ornith 9B各通过7项合成检查，包含模型目录、算术、中文、JSON、未知模型拒绝、SSE和双并发；尚无真实业务质量、长期稳定性、能耗/P95或生产网关准入验收。

oMLX应用包的代码完整性校验通过，但Apple公证未建立，spctl拒绝图形App可用签名；未关闭Gatekeeper或删除隔离属性。实际运行并验证的是包内原生CLI，不声称图形App首次打开已通过。

## 目录和部署

| 用户目录下路径 | 内容 |
|---|---|
| `Project/work-agent` | Git源码；运行服务不追随任意工作树编辑 |
| `.local/share/work-agent/releases/<SHA>` | 固定源码pin，健康/快照服务从此启动 |
| `.local/share/work-agent/venv` / `tools` | Python依赖与Node等工具 |
| `.local/share/work-agent/models` | Studio本机模型副本 |
| `.config/work-agent` | 私有环境与依赖锁，目录700/文件600 |
| `.omlx` | 原生配置；认证字段不导出 |
| `Library/Application Support/WorkAgent` | 运行回执、配置快照与变更前备份 |
| `Library/Logs/WorkAgent` | 日志 |

辅助Python安装脚本要求Python 3.12；mini系统Python 3.9不用于执行安装助手，需使用`uv run --python 3.12 --no-project python <脚本>`。

`bootstrap-system.sh`和`install-system-apps.sh`已由用户在本机管理员认证后执行；无需重复执行。`bootstrap-user.py`增量加载PATH；`configure-omlx.py`只管理审阅字段，备份原值。`install-monitor.py --only health`保留已安装固定pin、Env、session及实际加载域，不切换release；无差异时不写文件、备份或重载，真正有差异才经审查加`--replace`；`install-backend.py --engine omlx --model-name Qwen3.6-27B-MLX-4bit --extra-model-dir /Volumes/SHAREDMODEL/lmstudio --replace`只在后端配置需要变更时执行。重新配置`configure-omlx.py`时同样传`--extra-model-dir /Volumes/SHAREDMODEL/lmstudio`；目录缺失会拒绝变更。不要无故重启已加载模型。

## 备份与恢复

Studio配置快照是追加副本。mini的`com.local.work-agent.studio-pull-backup`每天03:30拉取，`pull-backups.sh`仅`--ignore-existing`，验证SHA，无delete/prune。已实际在隔离目录恢复配置文件。范围不含私钥、模型权重、完整原生认证配置或整机恢复；NAS/P10异地备份仍未验证。

系统变更前原值在`Library/Application Support/WorkAgent/backups/`，恢复时逐项核对，不做全局reset。Shell备份为`.zprofile.pre-work-agent`/`.zshrc.pre-work-agent`。暂停本仓服务前先查询精确标签的实际加载域（`gui/$(id -u)`或`user/$(id -u)`），再对确认的域及完整标签执行`launchctl bootout <已核实的域>/<完整Label>`，保留plist和日志；代理停用前先恢复系统与终端代理，否则联网会受影响。模型生产回退由原生omlxc/AetherForge治理流程处理。

外置盘与扩展坞迁移见[存储计划](../../docs/STORAGE_LAYOUT.md)，已完成实际迁移、mini路径切换及接盘后的功能检查。

## 源码维护合同

端口声明、自定义值覆盖、health-only维护、fresh固定release来源及仅维护工作台入口见[Studio维护说明](../../docs/STUDIO_MAINTENANCE.md)。这些是源码合同，不自动修改现有安装或继承历史周期验收。
