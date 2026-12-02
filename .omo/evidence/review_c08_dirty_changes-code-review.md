# C08 脏改动代码审阅

## 范围与方法

- 审阅范围：`scripts/daily_readings.py`、`scripts/runtime_snapshot_audit.py`、`scripts/mini_inventory.sh`、对应合同测试及 `tasks/PROGRESS.md` 的 C08 记录。
- 边界：只读；未运行 SSH、网络、LaunchAgent 控制或状态写入命令。
- 验证：`python3 -B -m unittest tests.test_daily_readings tests.test_runtime_snapshot_audit` 通过（76 tests）；`tests/test_runtime_snapshot_audit.py` 静态 `def test_` 计数为 33。
- `omo ulw-loop status --json` 在本环境不可用，因此按无 ULW plan 的回退路径写入本报告。
- 技能视角：当前审阅上下文未提供 `remove-ai-slops` 或 `programming` 的可读技能入口；已人工按其标准检查测试是否仅镜像实现常量、是否出现无关解析/归一化、以及生产代码是否引入不必要抽象。`daily_readings` 的 `--no-ssh` 合同测试守护真实副作用边界，并非无用的实现镜像；未发现该两项视角的其他违规。

## Findings

### CRITICAL

无。

### HIGH

无。初审发现的 LaunchAgent 枚举失败折零问题已复核修复：

- `scripts/mini_inventory.sh:31-45` 在无管道的 `find` 命令替换上检查退出码，目录缺失或枚举失败均输出 `UNJUDGEABLE`，不再生成 0 计数。
- `scripts/runtime_snapshot_audit.py:86-102` 改用 `os.scandir` 并捕获 `OSError`，使测量失败返回 `None`，由既有对账逻辑归为 `UNJUDGEABLE`。
- `tests/test_runtime_snapshot_audit.py:381-391` 同时注入 `find` 失败与 `scandir` 的 `PermissionError`，断言不会输出 `PLIST_FILES: 0`。

### MEDIUM

无。

### LOW

1. `scripts/runtime_snapshot_audit.py:35-36` 重复导入 `os`，不影响功能，但可在后续整理时删除。

## 通过项

- `scripts/daily_readings.py:139` 为聚合入口传入 `--no-ssh`，而 `tests/test_daily_readings.py:95-98` 锁定该安全边界；这避免日常读数包隐式发起 SSH 连通性探测。
- `scripts/mini_inventory.sh:97-106` 对 SSH 配置解析及实际探测均显式设置 `StrictHostKeyChecking=yes` 与 `UpdateHostkeys=no`；失败结果保持为原因未判，不再把连接失败表述为主机不可达。`tests/test_runtime_snapshot_audit.py:372-379` 复核了输出和两处安全选项。
- `scripts/runtime_snapshot_audit.py:120-133` 仅将明确的 `crontab: no crontab for ...` 解释为空，其余命令失败经 `read_crontab_lines` 归为 `None`，语义正确。
- `scripts/mini_inventory.sh:47-67` 对 crontab 的 UID/权限等未知失败输出 `UNJUDGEABLE`，没有再伪装成无条目；disk、Remote Login 与 SSH 的新测试也覆盖了主路径。
- `tasks/PROGRESS.md` 的 C08 文字将 LaunchAgent 指为磁盘 plist 数而非 launchd 已加载数，并没有越界声称服务态已验证。

## 结论

`codeQualityStatus: CLEAR`  
`recommendation: APPROVE`

无阻塞项。复审验证：`python3 -B -m unittest tests.test_daily_readings tests.test_runtime_snapshot_audit` 通过（76 tests）；`bash -n scripts/mini_inventory.sh` 与限定路径 `git diff --check` 均通过。
