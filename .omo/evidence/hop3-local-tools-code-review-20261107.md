# HOP3 本机工具修复独立审查

审查者只读源码、需求、差异和实施报告；唯一撰写文件为本报告。未执行真实 SSH、网络、传输、health 服务、pmset、真实业务状态读取/写入、commit 或 push。为避免并发超时/FIFO误差，未运行测试套件，最终回归由 root 统一执行。

## 最终冻结裁决

- compute：specCompliance=CLEAR，quality=APPROVE（源码审查；最终回归仍由 root 负责）。
- backup：specCompliance=CLEAR，quality=APPROVE。唯一P2已修并复核，未解决findings=0；最终测试由root独立统一执行。

## 已解决发现

P2：`/Users/xiamingxing/.codex/worktrees/e2e1/work-agent/ops/studio/backup_pull.py:185`、`:188` 对空备份根的解析改变原入口行为。旧 shell 的 `${WORK_AGENT_STUDIO_BACKUP_ROOT:-默认目录}` 在环境变量为空时回落默认备份目录；新 `os.environ.get(..., default)` 取得空字符串，再经 `abspath('')` 变成当前 cwd。环境中常见的空变量因此可让同步向调用目录追加包和 `last-sync.json`，可能污染仓根。建议环境空值回落默认，显式 `--root ''` 直接失败，并以临时 cwd 与 fake transport 覆盖，不执行真实同步。

最终冻结字节复核：`backup_pull.py:185-192`已改为`env.get(...) or 默认目录`，显式空root在`abspath`、worker与传输之前返回`EMPTY_BACKUP_ROOT`非零。`test_studio_backup_pull.py:399-420`新增2项测试分别在临时HOME/cwd和假rsync下覆盖空环境变量回退、显式空root不发传输/不写cwd；实现者报告真实先2 FAIL后绿，新suite24项。此P2关闭。

## backup 规格与质量核对

- `backup_pull.py:29-60`：basename经目录fd打开，先 stat 与后 fstat 校验正规文件及身份，`O_NOFOLLOW|O_NONBLOCK`拒绝链接/FIFO；receipt尺寸与读后指纹有界。
- `backup_pull.py:73-115`：hash按1MiB流式读取，摘要格式、basename与receipt一一绑定，冲突、坏hash、单边、空根均失败；末尾重新检查目录名称集合；失败不返回部分成功计数。
- `snapshot.py:32-42`原writer的 `archive.with_suffix('.receipt.json')`产物就是 `.tar.receipt.json`，与新validator相容；`bootstrap-user.py:21-31`已有软链将原 `.local/share/.../config-snapshots`指向 `Library/Application Support/...`，两种路径有明确来源，不是路径bug。远端路径没有变更。
- `backup_pull.py:118-150`：旧目标须正规文件；同目录fd私有随机临时文件、flush/fsync、校验目录/旧目标身份后atomic replace。replace/fsync失败清理临时文件，原文件未预先截断。
- `backup_pull.py:153-179`：SSH target预检后才建目录；固定严格hostkey、禁止更新；仍为追加复制，无delete/prune。预检及传后完整校验通过才写新成功回执。既有目录不chmod，新目录私有。
- `backup_pull.py:182-218`：正常CLI外层通过共享bounded helper实施硬进程超时；verify-only不建目录、传输、写回执。独立物理故障域UNPROVEN、身份/覆盖UNKNOWN，本次restore_validation_performed=false，不裁决全局restore_drill。
- `health.py:65-130`：原自包含bounded实现限制读取，有限字段自报；不再以时间新鲜认定第二物理主机已验证；缺restore为UNKNOWN，坏JSON/时间/未来/过期/特殊文件降级。HTTP/pmset行为未变。
- `build-release.py:45-49`：health精确集合仍为health.py、studio_config.py、config/studio.json；新helper没有加入health依赖。
- 最终新24项测试使用临时业务目录、fake rsync、mock HTTP/pmset；覆盖流hash、失败旧状态保持、原子成功/失败、坏文件、不可信自报及空root参数。旧restore审计只更新两项钉已知坏行为的真仓断言，`test_main_returns_zero`已改临时`--root/--home`，未删测试或添加skip。

## compute 规格与质量核对

- `compute_capability_probe.py:270-306`：同一授权函数同时检查domain、policy、包含read_system_facts的纯字符串list；allowed记录携带scope/actions，未新增catalog或动作词。
- `compute_capability_probe.py:634-658`：alias仅ASCII安全形态，拒绝选项、空白、控制字符及注入；固定StrictHostKeyChecking=yes、UpdateHostKeys=no、BatchMode=yes、ConnectTimeout=5，末尾仍仅alias/true。成功仅看returncode==0，非零stdout不升为REACHABLE；原错误分类保留。
- `compute_capability_probe.py:661-688`：直接调用缺记录/无许可也返回NOT_AUTHORIZED且不调用transport；本机无alias不发SSH。原tuple/违规退出接口及probe opt-in路径保留。
- 新8项测试在bounded helper处spy，涵盖缺失/畸形/无关action、域/policy拒绝、直接调用复核、本机无alias、坏alias、实际fake argv与失败分类；原11 allowed/18 denied回归未削弱。
- 最终冻结补丁 `tests/test_compute_capability_probe.py:268-275`仅在原`test_probe_self_check_reports_no_violation`方法体内fake `PROBE.probe_ssh`，用addCleanup恢复；原2个断言和测试方法数保持。该文件中11/18计数为root预先复制的既有dirty内容，本轮mock补丁没有改资产或声明计数。

## 审查实际执行的检查

- 两worktree分别`git diff --check`：exit 0。
- backup worktree `bash -n ops/studio/pull-backups.sh`：exit 0。
- 占位扫描：compute未命中；backup的`pass`均为异常类/有意的错误清理或原既有异常处理，未见TODO、skip、.only、NotImplemented占位。
- 没有在本审查中重跑实现者的测试。已只读核对compute guarded runner与输出：99项OK，`GUARD_BLOCKED_SSH_CALLS=0`；该结果来自root/实施者实际运行，不写成本审查运行结果。backup最终全147项由root统一运行。

## 执行事实与验收边界

- compute实施者早先旧suite包含未mock SSH路径，已经披露；不得声称全程零SSH，当前UID501故障不能回溯证明早先无连接。最终99项guard结果是实施报告证据，root仍将独立统一回归。
- backup较早旧test_main读过真实home缺失路径，后续已将原测试改临时home，不能说从未发生或删除测试掩盖。
- 本次仅源码候选审查。完整仓库部署、真实SSH信任、远端writer、调度、双Studio恢复、源身份、物理隔离、完整覆盖及恢复演练仍待现场验收。

## 最终冻结版本摘要（已逐字节重新SHA256）

- backup_pull.py：e2780487fbd2c3361f97c6890d16f8d51243bf7baa7837d1deea0199292b7203
- pull-backups.sh：77ad456136152d3da8adb5c54aea24171eafa42b4c09ae4d2c812f6255f8ebfb
- health.py：5890442e6aa7fe907357ba2243a8b245fcf465dd8a2ba16425353c28fd876016
- README.md：8aeeb6537690749ab72ab8401a5464c1ad3d9dc0cc4b51cb648ed9f4c78660f8
- test_studio_backup_pull.py：fe4a129804daefc037c25d71cc239feed1d351680cd9c6b8d2bd227faf2b1290
- test_restore_drill_audit.py：21ca9ae523e42bd4aa922955718fc7514561ec20a8098710bae3140d62754c58
- compute_capability_probe.py：251ad25765a3e10cc95c7277b88c98862bb802eff4f5fcf950c4c13f15d66d44
- test_compute_probe_transport.py：31d500e49597587c96e540072c243ff52ddd6568558052ca8eeb9ceb8eff35bf
- test_compute_capability_probe.py：2050625ac4abd4f6e86596924e71294200e1d07c8d0a3244963dcfb27a791225
