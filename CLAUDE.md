# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 这个仓库是什么

本地舰队（Mac mini / MBP / UM870 / Studio 推理节点）的运维工作区：Python 只读探针 + 合同测试 + 门禁退出码体系，外加声明式节点配置、资料索引与实施筹备。**不是产品代码仓**——正式 OMO / AetherForge / omlxc 实现位于 `~/Workspace`，正式任务状态由其 Broker 管理；产品改动走 Workspace 的准入，舰队改动留在本仓。

```mermaid
flowchart LR
  S[资料与原件] --> P[候选计划与差距]
  P --> W[既有 Workspace 权威实现]
  P --> O[舰队配置与运维]
  O --> I[Studio 推理节点]
  O --> E[UM870 与 Intel Worker]
  W --> V[真实证据与人工采纳]
```

权威入口（按序读，本文只是索引、不是第二事实源）：

1. `AGENTS.md` — 唯一权威契约（机器契约、探测口径、全部探针清单、代码风格、测试纪律、PR 规范、安全边界）。与本文冲突时以它为准。
2. `docs/START_HERE.md` — 带时间戳的状态流（最新在最上）；`docs/DOC-LAYERS.md` — 资料分层与权威性。
3. 新一轮实施从 `.omo/plans/2026-10-19-landing-plan.md` 开始；日常运维用 README 导航。
4. 现状只以带时间戳的核验报告为准；报告事实须标来源：`[已验证]` / `[用户陈述]` / `[设计]` / `[待核实]`。

## 机器契约（动手前先确认在哪台机器）

- 脚本原始运行环境是 **MBP**，当前宿主常是 **Mac mini**——两者 LaunchAgent / crontab / SSH 别名 / 结果目录完全不同，**不要把 mini 当 MBP 操作**。
- 查本机运行态用命令、不读文档快照（快照必腐）：`bash scripts/mini_inventory.sh`。
- 单位实验网（192.168.77.0/24）mini 无路径；任何单位网操作必须经 MBP 中转。

## 常用命令

```bash
python3 scripts/project_check.py        # CI 入口：计划 + shell 语法检查
bash scripts/local_ci_mirror.sh         # 本地镜像 CI（交 PR 前跑，可省一轮往返）
python3 -B -m unittest discover -s tests            # 全量单测（-B 不落字节码，与 CI 一致）
python3 -B -m unittest discover -s tests -p test_studio_health_probe.py -v   # 单个测试文件（CI 的定向模式）
python3 -m pip install --user -r requirements-dev.txt   # 依赖唯一声明处，CI 装同一份
bash -n scripts/<name>.sh               # 改 shell 脚本后必过的语法检查
python3 scripts/reports_catalog.py --check   # 被动汇总（无参数不连机器）
python3 scripts/ops_digest.py
```

解释器陷阱：`tests/test_studio_native_benchmark.py` 的 Native 组要**严格 Python 3.13** 且 `STUDIO_BENCH_WORKSPACE=~/Workspace`，用 `~/Workspace/projects/omlxc/.venv/bin/python3.13` 跑（PATH 上的 python3.13 缺依赖，炸成 SafeFailure 看不出真因）；其余套件 3.9+ 可跑。

## 硬纪律（每条都在 AGENTS.md 有完整论证与机检合同）

- **读不到 ≠ 没有**：不可判必须 fail-closed，不许折成 0 / 绿 /「不存在」；报部分覆盖的数必须同时报覆盖率。
- **测试 hermetic**：不许读机器状态（模块级隔离 `HOME`）；缺依赖显式 skip 并写明理由；断言不依赖「这台机器恰好装了什么」。
- **远端端口面解释器只许 `sh`、不许 bash**：macOS 的 `netstat` 在 bash 父进程下静默返回空 TCP 表（防假阴性，不是风格问题）。
- **读数必须带测量时刻 + 机器归属**；别把测试项数 / 探针数 / 门禁面数抄进文档（会腐，用 `python3 scripts/skip_surface_audit.py` 现查）。
- **凭据一律从 `.secrets/` 读**，不硬编码不落盘；`.secrets/`、`preseed/*.seed`、`*.iso` 不得入库。
- **多会话并发提交纪律**：禁 `git add -A` / `git add .`，一律显式 pathspec；提交前看 `git branch --show-current` 和 `git status --short`（索引可能被别的会话动过）。踩坑处置见 AGENTS.md「PR & commit conventions」。
- **默认只读**：动硬件 / 网络 / 防火墙 / PVE 前先给「目标 + 路径 + 影响 + 回滚 + 验证」等用户批准；改 PVE 防火墙前必跑 `scripts/security/pve-fw-backup.sh`。
- 提交用 conventional commits（`feat:` `fix:` `docs:` `ops:` `chore:`），隔离分支 + PR + CI 通过后合并；commit / push 以用户当次明确授权为准。
- 任务脚本（`scripts/tasks/`）自包含、只输出单行 JSON；Bash 首行中文注释说明用途；只读脚本 `set -uo pipefail`，变更类 `set -euo pipefail`；无 tab。
