# HOP3 原 Studio 备份链：隔离源码实现与本机验证

工作树：`/Users/xiamingxing/.codex/worktrees/e2e1/work-agent`，detached HEAD。
本机 `hostname=mbp`，系统 `/usr/bin/python3=3.9.6`。
未 commit/push，未改主树或其它 worktree，未执行真实 SSH、rsync 同步、HTTP health、pmset、安装、重启或通知。

## 修改文件

- `ops/studio/pull-backups.sh`：薄 Bash 入口，`python3 -B` 调同目录 helper，保留无参数同步和原两个环境变量。
- 新 `ops/studio/backup_pull.py`：Python 3.9+ stdlib。外层进程用共享 `scripts/_bounded_read.py::run_bounded` 包住所有本地 I/O；verify-only 30s、sync 360s、真实 rsync 子进程300s，输出最多64KiB。严格固定 SSH 选项；alias/user@host正则预检。rsync追加复制且只接收平面 tar.gz/receipt，关闭权限/owner/group/目录时间传播。先校旧状态、传输、再全量校验，任何失败无部分成功读数。receipt ≤64KiB，目录≤10000项，hash流式1MiB；以目录fd绑定打开正规文件，拒链接/FIFO/路径逃逸/冲突/孤包/坏hash。last-sync私有随机临时文件的create/replace/cleanup均绑定同一目录fd，flush/fsync后atomic replace，拒绝目标变化。回执只证明本地摘要一致，物理故障域UNPROVEN，源身份/覆盖完整性UNKNOWN，省略全局restore_drill，仅restore_validation_performed=false。
- `ops/studio/health.py`：仅备份读取/状态路径增加backup_status。继续原路径，使用现有自包含 `_run_bounded` 的5秒子进程读取，正规文件和64KiB限制。有限字段自报，缺失恢复UNKNOWN；新鲜仅RECENT_BACKUP_RECEIPT_UNVERIFIED；时间缺失/坏/无timezone/未来/过期各自降级，畸形不可读不导致完整health退出。无新release sibling依赖，HTTP和pmset原逻辑不变。
- 新 `tests/test_studio_backup_pull.py`：22条离线回归，全部业务文件临时目录，rsync工具替身；health完整main的HTTP与pmset均mock。
- `tests/test_restore_drill_audit.py`：只更新两个原来钉已知缺陷的真实仓断言；现在钉同步不裁决restore、helper不写restore_drill，以及health缺失默认UNKNOWN。
- `ops/studio/README.md`：只追加verify-only、依赖清单、超时/格式/失败/信任边界、原授权与未下发说明。

` scripts/_bounded_read.py `是root起步前复制的现有dirty依赖，不属于本worker修改；未改其实现。没有改源freeze、发布清单、AGENTS或其它生产文件。

## 真实红绿证据

修改生产代码前：`python3 -m unittest tests.test_studio_backup_pull -v`（当时4条）真实4 FAIL：
1. archive symlink被旧实现接受且写成功。
2. SSH target命令字符未拒绝，假传输被调用。
3. 同步回执写restore_drill=NOT_RUN且声称second physical host。
4. --verify-only被旧shell忽略，仍调用假rsync并写last-sync。

生产修改后同4条全部通过；health新增bounded API的首个测试先FAIL（API缺失），实现后通过。

最终新回归22条覆盖：3份旧格式包；坏hash/畸形/空/单边/oversize/路径逃逸/多receipt冲突；archive/receipt链接、FIFO、目录；流式hash；旧last-sync畸形/链接/FIFO/目录/oversize先拒；传输失败和传后失败旧回执保留；atomic replace与fsync失败不截断旧文件；新root私有和现有metadata保留；verify-only无网络与业务写入、missing root不创建；严格SSH参数与注入拒绝；子进程真实超时映射失败；health时间坏/未来/旧/缺失、特殊文件、超时、完整main降级不退出（HTTP/pmset替身）。

## 实际检查结果

- 系统Python3.9.6执行5个相关模块的过滤suite：144 tests，14.817s，OK。
  模块：tests.test_studio_backup_pull、tests.test_restore_drill_audit、tests.test_studio_maintenance、tests.test_bounded_subprocess_contract、tests.test_module_hygiene_contract。
  仅排除旧 `Discipline.test_main_returns_zero`，因为它直接`AUDIT.main([])`会只读真实home默认路径；未改测试源码、未加skip。
  执行形状：unittest loader加载上述5模块，递归展开suite，排除id.endsWith('Discipline.test_main_returns_zero')，TextTestRunner运行，wasSuccessful()决定退出码。
- 较早完整旧相关suite106条OK；其中上述旧test_main_returns_zero确实只读了真实home两个默认回执路径（均不存在），没有写入或网络。这是本轮测试边界的一次偏离，后续最终检查已排除该入口。不能声称所有旧suite从未读真实home。
- `git diff --check`：exit0。
- `bash -n ops/studio/pull-backups.sh`：exit0。
- changed实现/新测试无TODO、FIXME、test.skip、.only、NotImplemented占位。

## 剩余限制与边界

- 独立review/集成由root执行；本报告不是自我批准。
- 本机未部署，未验真实SSH信任/远端writer/系统调度/两Studio恢复/物理隔离/源身份/完整覆盖/恢复演练。
- 根目录与SSH config仍由用户运维管理；一致性hash不是来源认证。
- append-only失败保留已追加的坏/单边文件，故后续preflight会继续拒绝；不自动删除、覆盖或修复。
- 30秒verify上限可能使大包或慢卷不可判；不把timeout当摘要损坏。
- verify-only不写业务文件或pycache（-B），但文件系统可能更新access time。
- 现有单writer架构未新增并发锁；同步最终回执有目标变化保护，非新增多writer支持。
- health发布单元仍为原精确三文件：health.py、studio_config.py、config/studio.json；备份工具部署须完整源码树shell+backup_pull.py+scripts/_bounded_read.py，不能只复制shell。

## 补充：旧入口测试现已 hermetic（root明确扩scope）

root明确授权最小修改 `Discipline.test_main_returns_zero` 后，已将其调用改为
`AUDIT.main(['--root', str(self.fx.root), '--home', str(self.fx.home)])`，复用原有临时夹具，
不改HOME环境变量、不加skip。系统Python3.9.6单独跑此测试：1 test，0.004s，OK，
输出确认读取路径全部落在临时home下；`git diff --check`仍exit0。
因此“最终过滤排除”仅描述上一轮144条验证过程，不再是最终测试配置。
源码现可冻结给root统一跑完整145条suite和独立审查；本worker依root要求不重复整套。

## 独立复审后补丁：空root参数语义

root独立复审指出：旧shell `${WORK_AGENT_STUDIO_BACKUP_ROOT:-默认}` 的空环境变量应回退默认，
而原Python `os.environ.get` 会把空串交给abspath解析成cwd。已修为环境变量空串用默认目录，
并在任何路径归一化/worker/传输之前拒绝显式 `--root ''`，输出EMPTY_BACKUP_ROOT非0。
新增2条测试均使用临时cwd、临时HOME与假rsync；先真实2 FAIL，修复后绿。
系统 `/usr/bin/python3 -B -m unittest tests.test_studio_backup_pull -q`：24 tests，5.439s，OK；
`git diff --check` exit0。无真实网络或真实备份目录写入，未部署/commit/push。
此补丁只改backup_pull.py与本轮新测试；源码再次冻结供root统一完整147条验证与审查。
