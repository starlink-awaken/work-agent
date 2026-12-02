# 运行态盘点语义修正：代码审查

审查范围：`scripts/mini_inventory.sh`、`scripts/runtime_snapshot_audit.py`、`tests/test_runtime_snapshot_audit.py`，以及关联文档更新。审查时间：2026-11-07。

## 结论

- `codeQualityStatus`: **CLEAR**
- `recommendation`: **APPROVE**
- `reportPath`: `.omo/evidence/runtime-inventory-review.md`
- `blockers`: 无。

## 证据

- 定向运行态测试：`33/33` 通过。
- `bash -n scripts/mini_inventory.sh` 与 `python3 scripts/project_check.py` 通过。
- 初审时，`python3 -B -m unittest discover -s tests -p 'test_bounded_subprocess_contract.py'` 失败，明确指出 `tests/test_runtime_snapshot_audit.py:343 subprocess.run(timeout=)`。
- `git diff --check` 通过。工作树原本已有多处无关改动；本审查未发现本轮将这些无关文件纳入提交或覆盖的迹象。

## Findings

### HIGH（已修复）

1. `tests/test_runtime_snapshot_audit.py:343-346` 使用 `subprocess.run(..., timeout=10)`。

   仓库的 `tests/test_bounded_subprocess_contract.py` 明确禁止该 POSIX 陷阱形状，实测该套件报错。因此当时“33/33 通过”只代表定向测试，不代表相关合同套件可通过。

   **修复复核：**该调用已替换为 `AUDIT._br.run_bounded(...)`，并将返回值适配为测试所需的 `returncode/stdout/stderr` 三字段。重新搜索确认该测试文件不存在 `subprocess.run` 调用；定向测试、受影响的有界子进程契约和项目检查均通过，故此 finding 已关闭。

### MEDIUM

无。

### LOW

无。

## 正向检查

- `scripts/mini_inventory.sh:93-100` 先以 `ssh -G` 做本地预检；失败后 `continue`，测试夹具验证不会进入后续 SSH 调用，因此不会误把本地身份/配置失败归因给远端。
- `scripts/mini_inventory.sh:47-61` 与 `scripts/runtime_snapshot_audit.py:120-133` 均只把以 `crontab: no crontab for ` 开头的失败作为明确的空 crontab；UID 解析等其他错误为不可判。
- `scripts/runtime_snapshot_audit.py:108-117` 将读取失败保留为 `None`，从而使快照审计输出 `UNJUDGEABLE`，没有折算为零。
- 新增测试覆盖了本地 SSH 预检失败、后续连接/认证失败，以及 DiskManagement、权限和 UID 读取失败三类主要根因；这些不是删除式、常量镜像或提示词式测试。

## Skill-perspective check

`remove-ai-slops` 与 `programming` 技能未出现在本次可用技能清单，无法加载。按其要求的审查视角执行了替代检查：新增测试具有行为断言，没有删除式/同义复述式测试；生产改动未引入额外数据抽取、解析或抽象。初审唯一问题为测试执行方式违反既有项目边界，现已修复并复核。

## 修复后复核（2026-11-07）

- `python3 -B -m unittest discover -s tests -p 'test_runtime_snapshot_audit.py'`：33/33 通过。
- `python3 -B -m unittest discover -s tests -p 'test_bounded_subprocess_contract.py'`：19/19 通过。
- `python3 scripts/project_check.py`：通过（`PROJECT_CHECK_PASSED`）。
- `git diff --check`：通过。
- 复查 `tests/test_runtime_snapshot_audit.py`：仅使用项目既有的 `AUDIT._br.run_bounded`，无 `subprocess.run` 调用。

以上复核解除初审唯一 HIGH finding；最终结论为 `CLEAR / APPROVE`，无待修 blocker。
