# Studio 日常工作环境

本轮在已有开发与模型基线上补齐日常工作站。目标机为Mac Studio `Mac17,14`；安装清单见`ops/studio/workstation.Brewfile`。账户认证、系统隐私授权与安装完成分别记录。

## 终端

- iTerm新增`Studio`（主目录）与`WorkAgent`（工程目录）配置档，默认Studio；JetBrains Mono Nerd Font Mono 14，120×36、深色背景、10万行回滚、有声提示关闭。
- 左Option作为终端Meta键，右Option保留原功能；Option+左右移动单词。iTerm原包Shell Integration随iTerm会话加载。
- Zsh补全、自动建议、语法高亮、Starship提示、fzf历史/文件搜索、zoxide目录跳转已配置。Ctrl+R搜索历史，Ctrl+T选择文件，`z 目录片段`跳转。
- `ll`列详细文件、`lt`看两层目录树、`gs`看Git状态、`gd`看差异、`work`进入工程、`ports`看监听、`studio-health`读健康回执、`proxy-check`检查代理。
- Python默认3.12；uv管理项目环境，uvx包装器调用`uv tool run`。Node LTS、pnpm、TypeScript、Prettier、Bun均可用。
- Git默认main、仅允许快进pull、delta差异与LFS过滤器；作者身份沿用MBP已有设置。登录凭据和签名私钥没有跨机复制。
- SSH非交互命令也加载轻量PATH与代理；交互增强仅在交互Shell加载。

## 常用软件

| 用途 | 软件 |
|---|---|
| 浏览器与编辑 | Chrome、VS Code、Cursor |
| AI客户端/工具 | ChatGPT、Claude、Cherry Studio、Codex/Claude Code/OpenCode CLI |
| 本地模型 | LM Studio、oMLX原生CLI与网页管理 |
| 窗口与启动器 | Rectangle、Raycast |
| 系统工具 | Stats、Keka、AppCleaner、LocalSend |
| 阅读与记录 | Obsidian、Zotero |
| 影音与沟通 | IINA、微信、腾讯会议 |
| Git界面与远程 | GitHub Desktop、Tailscale |

Rectangle配置为Ctrl+Option+方向键排列窗口，Ctrl+Option+Enter最大化。Raycast默认Option+Space。Rectangle首次使用须在系统设置允许“辅助功能”；会议摄像头/麦克风和LocalSend本地网络按各App实际功能显示原生授权。

VS Code/Cursor终端字体与Python解释器已配置；VS Code补齐YAML、EditorConfig、容器、Shell格式与Markdown检查。Cursor复用的设置不代表全部VS Code插件可直接兼容；其账户与AI供应商配置走原生流程。

Finder显示扩展名、路径栏和状态栏；截图保存到`~/Pictures/Screenshots`。桌面“Studio工作台”提供工程与常用入口。原先LM Studio标准位置及外盘路径见[存储记录](STORAGE_LAYOUT.md)。

## 容器

Docker CLI + Compose + Colima，Apple Virtualization Framework，ARM64、4核/6GiB、60GiB稀疏数据盘，工作目录挂载为`~/Project`。未开启Kubernetes；使用后停止VM，避免持续占用模型资源。

```sh
colima start
docker info
docker compose version
colima stop
```

已执行Docker Hub的ARM64 hello-world容器，退出码0；测试后VM已正常停止，未配置登录自启。测试容器和镜像保留用于复核。跨架构兼容及实际项目Compose另外验收。

## 安装、维护和恢复

```sh
brew bundle --file=~/Project/work-agent/ops/studio/workstation.Brewfile
python3 ~/Project/work-agent/ops/studio/configure-workstation.py --apply
```

配置脚本有机型检查；同内容文件跳过写入，变更前副本追加到`~/Library/Application Support/WorkAgent/backups/workstation-<时间>/`。恢复时按文件及偏好字段核对，不全局reset。软件更新与依赖安装安排在模型受控评测之外。

新增终端、字体设置、iTerm配置档和编辑器设置加入白名单配置快照；账户、模型、全部用户数据、容器盘不在此备份范围。安装/签名、CLI、交互终端与恢复检查回执只保存在本地`reports/local/2026-10-19/`。

## 明确待办

- 微信、腾讯会议、ChatGPT、Claude、Cursor、GitHub等账户由用户在各App登录；不以软件安装证明账户已登录。
- 原生隐私授权不能由SSH预先授予；Rectangle的窗口控制和会议设备使用须实际授权后验证。
- macOS重启更新、FileVault冷启动、整机/异地恢复仍按[交付记录](2026-10-19-DELIVERY.md)单列，不影响本轮软件基线交付。

## 2026-10-20现场复核

最新的设备、应用、服务与模型目录状态集中记录在[Studio/SwiftBar现场核验](2026-10-20-STUDIO-SWIFTBAR-STATUS.md)。Studio 当前仍由 oMLX 提供仅 loopback 的物理后端；LM Studio、Cursor、iTerm、VS Code 和 Claude 均已核对，SwiftBar 则运行在 MBP。Claude 已更新到 Brewfile 当前版本。模型目录 API 本次返回41项，但名称与时间记录在本地忽略文件中，避免把易变目录当成稳定配置。
