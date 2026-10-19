# Studio 配置与操作

本轮目标是 `ai-infer-01`：Apple M5 Max / 64GB；通过用户给定 SSH 地址连接。固定角色声明见 `config/studio.json`。本目录不配置第二个逻辑网关或 OMO writer。

## 安装与检查

1. 在 Studio 用管理员权限运行 `sudo /bin/bash ~/Project/work-agent/ops/studio/bootstrap-system.sh`。脚本校验机型/用户，先备份电源/防火墙/时区，再装 Apple CLT、开启防火墙、防休眠并准备 Homebrew 前缀。没有免密sudo配置。
2. 普通用户安装官方 Homebrew；uv/Python3.12、Node24LTS为固定用户工具链。来源和版本记入配置回执与 `requirements.lock`；代理仅临时loopback通道，不写入shell或仓库。
3. 运行 `python ops/studio/bootstrap-user.py`，增量加载PATH；保留原shell文件备份。
4. 运行 `python ops/studio/install-monitor.py`，安装15分钟本地健康记录及每日配置快照；无外发、无通知、无自动清理。
5. 本地模型只用固定revision的公开小模型验证物理后端；生产模型选择与接入按总计划 B3 经既有 omlxc/AetherForge进行。后端仅loopback，不开放无认证LAN端口。

## 目录与角色

| 路径（用户目录下） | 内容 |
|---|---|
| `Project/work-agent` | 运维源码 |
| `.local/share/work-agent/venv` | 受管Python依赖 |
| `.local/share/work-agent/tools` | 用户工具 |
| `.local/share/work-agent/models` | 公开模型与固定revision |
| `.config/work-agent` | 私有环境和依赖锁，权限700/600 |
| `Library/Application Support/WorkAgent` | 状态、健康回执、本地配置快照 |
| `Library/Logs/WorkAgent` | 安装/服务日志 |

本地快照不等于异机备份。NAS/P10目标未经盘点前保持 `OFFSITE_NOT_VERIFIED`。macOS更新涉及重启，本轮仅登记可用更新，不自动重启。

## 运行验收

```bash
zsh -lc 'uv --version; python3.12 --version; node --version; git --version; brew --version'
python3.12 ~/Project/work-agent/ops/studio/health.py
launchctl print gui/$(id -u)/com.local.work-agent.studio-health
/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate
pmset -g custom
```

MLX GPU算术检查、模型生成、服务HTTP、认证/网关路由、真实业务采用分开记回执。服务可达不填业务成功。系统安装失败停在日志证据，不跳过安全功能。

## 回退与恢复

- 系统变更前状态在 `Library/Application Support/WorkAgent/backups/<时间>/`，按其中原值逐项恢复。恢复防火墙或电源策略需要管理员权限，不执行全局reset。
- 监控停用：`launchctl bootout gui/$(id -u)/com.local.work-agent.studio-health`（snapshot同理）；保留plist、日志和快照以便复核。
- Shell恢复：先比较 `.zprofile.pre-work-agent` / `.zshrc.pre-work-agent`，仅撤本目录的source行。
- 模型/网关回退：原生omlxc禁用该placement，AetherForge恢复旧策略。保留模型，不自动删除。
- 丢失目标连接后先看已存在任务和回执，避免重复安装或重复执行。
