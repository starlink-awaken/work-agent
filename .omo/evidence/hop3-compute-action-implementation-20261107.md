# compute probe action / SSH trust 小修实现回执

状态：实现候选，留在隔离 worktree，待 root 独立 review。未 commit/push/部署。

Worktree: `/Users/xiamingxing/.codex/worktrees/9a91/work-agent`，detached HEAD。
责任改动仅 `scripts/compute_capability_probe.py` 与新增 `tests/test_compute_probe_transport.py`。预先复制的 config、helper 与原测试文件保持只读，未编辑。

## 实现

- 共享 `_authorisation_reason` 同时检查原域范围、原 policy 与字符串数组 allowed_actions 包含现有 `read_system_facts`。不新增动作词或权限。
- allowed 记录携带原 scope 和 actions，probe_usability 在调用边界复核；直接不完整/变更为未授权的记录返回 NOT_AUTHORIZED，不发 SSH。tuple 和违规退出码不变。
- alias 只接受 ASCII 字母数字起始及字母数字/下划线/点/连字符，非法参数返回 ERROR。
- SSH 固定 `StrictHostKeyChecking=yes`、`UpdateHostKeys=no`，保留 `BatchMode=yes` / ConnectTimeout / SSH config / known_hosts，末尾仍仅 `alias true`。
- 原错误分类保持：非零 stdout 不会提升为 REACHABLE；UID / hostkey 为 UNKNOWN，auth、resolve、timeout 原分类不变。

## 实际验证

1. 修改前运行 `python3 -B -m unittest discover -s tests -p test_compute_probe_transport.py`：6 tests，20 子项 failure，真实命中动作、alias、严格信任参数和直接记录绕过。
2. 修改后扩充为8 tests，同命令：8 tests OK（系统 Python3.9），全部 SSH 分支由 fake bounded/spy 覆盖。
3. 原suite与新增suite，最终使用全局 SSH 阻断 runner：
   `/opt/homebrew/bin/python3.13 -B /tmp/hop3-compute-probe-guarded-runner.py`
   99 tests OK（原91 + 新8，无skip）；`GUARD_BLOCKED_SSH_CALLS=1`。runner只阻断cmd[0]==ssh返回255，其他bounded调用保真，各测试自己的spy可覆盖guard。
   实际输出：`/tmp/hop3-compute-probe-guarded-output.txt`。
4. `git diff --check`：通过。责任文件内 TODO/test.skip/.only/NotImplemented/pass 占位扫描无命中。
5. 原真实数据授权回归：11 allowed /18 denied，原测试未改。

## 执行限制与疏漏

在 root 提醒旧suite有未mock SSH调用之前，曾直接运行旧suite两次以及合并suite两次（系统Python3.9原91项一失败两skip，原因NO_TOMLLIB；Python3.13原+新97项与99项全绿）。这些旧suite含未mock SSH路径，可能触达原生SSH；因此不能宣称全程零SSH。没有主动执行实际设备probe命令，没有输出秘密。已向root即时披露；最终验收以全局guard重跑结果为准。

源码修复和fake transport证据不代表设备可达、实际hostkey已验证、或授权范围扩大。未修改known_hosts、资产权限、服务注册；未发布。

## SHA256

- scripts/compute_capability_probe.py: `251ad25765a3e10cc95c7277b88c98862bb802eff4f5fcf950c4c13f15d66d44`
- tests/test_compute_probe_transport.py: `31d500e49597587c96e540072c243ff52ddd6568558052ca8eeb9ceb8eff35bf`

## 后续定点 hermetic 修正

root明确扩大ownership到原测试文件的 `TestAuthorisationGuard.test_probe_self_check_reports_no_violation` 方法体。本次仅在该方法体增加 fake `PROBE.probe_ssh` 与 `addCleanup` 恢复；原断言、方法数、其余既有dirty修改均保留。资产、权限和helper未改。

再次执行 `/opt/homebrew/bin/python3.13 -B /tmp/hop3-compute-probe-guarded-runner.py`：99 tests OK（旧91 + 新8），`GUARD_BLOCKED_SSH_CALLS=0`，本次复验没有SSH穿透到guard。`git diff --check`通过。

最终SHA256：
- scripts/compute_capability_probe.py: `251ad25765a3e10cc95c7277b88c98862bb802eff4f5fcf950c4c13f15d66d44`
- tests/test_compute_probe_transport.py: `31d500e49597587c96e540072c243ff52ddd6568558052ca8eeb9ceb8eff35bf`
- tests/test_compute_capability_probe.py: `2050625ac4abd4f6e86596924e71294200e1d07c8d0a3244963dcfb27a791225`

仍仅留隔离WT待独立review；本次未执行真实SSH、网络、部署或提交。前述初次执行疏漏记录保留。
