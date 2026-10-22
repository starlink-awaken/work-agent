# 本轮状态

## 2026-10-22（19:40 CST · 双机仓库同步 + 分支合并 + 复盘）

- **mini 与 MBP 的 `work-agent` 已同步到同一 main（`ffe25cf`）**；MBP 本地 `main` 此前落后 8 个提交，现已快进对齐。复盘全文见 [`docs/2026-10-22-SYNC-RETROSPECTIVE.md`](../../docs/2026-10-22-SYNC-RETROSPECTIVE.md)。
- **分支合并**：`origin/fix/egress-second-layer-uos-20261022`（`623d9e0`，origin/main 的后代）经 [PR #21](https://github.com/starlink-awaken/work-agent/pull/21) squash 合入 main（CI pass），+1492 行第二层出网阻断排查与随身 WiFi 切换实施包。
- **远端分支 7 → 2**：删除已被 main 覆盖的 `feat/v34-merge-20261022`（`4f98f6e`）、`feat/sync-local-main-20261022`（`5691125`）与已合入的 `fix/egress-second-layer-uos-20261022`（`623d9e0`）、本轮的 `chore/sync-egress-20261022`（`2fb8d74`）；**保留** `prep/omo-studio-20261019`（`a991efa`，治理台账要求：main 上游历史 SHA 可达性 + CI 覆盖 `prep/**`）。
- **MBP 上 932 行未提交工作已保住**：用户授权提交到 `fix/memory-secret-scan-surfaces` → `ffb77b2`（Ops Engine v0.3：温度监控接入引擎 + 物理过温安全闸 + 节点掉线告警），再合入 origin/main（`9b3addd`，3 处冲突按时间轴/并集解决），**两次 push CI 全绿**。该分支**尚未合入 main，待评审**。
- **并发会话事故已处置**：19:11–19:14 另一条会话在同一工作目录改代码，我的一次 checkout 把它的提交挤到了我的分支上（`fe623f6`）。已还原：提交归位到它的 `fix/scene-card-stream-parse`、主工作目录 HEAD 还给它、我方后续全程改用**独立 worktree**（`~/Project/work-agent-wt/sync-egress-20261022`）。**零工作丢失**，其提交后独立成 PR #20 合入 main（`198815d`）。教训：checkout 是全局副作用，实施一律独立 worktree。
- **发现（未修，已登记为 P1-3）**：`tests/test_studio_native_benchmark.py` 在系统 python3（3.9.6）下 3 failures + 3 errors，CI 的 Python 3.13 全绿；在 mini 的 main 同条件复现 → 确认为版本差异，**非合并引入的回归**。
- **本轮未做**：未执行任何部署/切换类脚本、未改任何运行态配置、未触碰权威 `~/Workspace`、未启动 Broker claim、未发通知、未改写 git 历史。MBP 那条分支只提交推送、**未合入 main**。

## 2026-10-22（后续 · GOAL-04 Parser PR #16 已合并）

- GOAL-04 共享 Parser 已按用户授权完成收尾：`feat/goal04-scene-card-document` 以 squash 合入 main（merge commit `b22baa6`），CI 通过，远端分支已删除。本地 main 已 fast-forward 到 `b22baa6`。
- 变更范围仍为 4 文件：`lib/__init__.py`、`lib/scene_card_document.py`、`lib/scene_card_tools.py`、`tests/test_scene_card_document.py`。定向 15 测试与此前全量非 compliance 套件结论已在合并前分支完成；本轮合并后未新增重复全量跑。
- 新增 `docs/V34_GOAL04_INTEGRATION_READINESS.md`，固化三入口接线前置、实施顺序、验收与停止线；CI 补充 PyYAML 依赖和 15 项 Parser 定向合同。这是实施准备，不改变权威 Workspace 阻塞，也不是 accepted Specification。
- **权威 Workspace 仍阻塞**：HEAD `4602ddb9…`、43 条 dirty、无 accepted Parser Spec 路径，与上一条只读复核一致。三入口接线仍等待 owner 收尾与 integration root 同步授权。
- GOAL-04 后续未实施项仍包括 `workflow_dispatch_helpers.py` 的 `ControlCapsuleSigner`（FIX-01 / Issue #4225）与 `workflow_mesh.py` 的既有 Lease 扩展（FIX-04 / WP-102），两者目标源码均在权威 Workspace 内，须等同一集成窗口。

## 2026-10-22（08:12 CST · 本地 main 分叉收敛 + GOAL-04 只读复核）

- 本地 main 遗留的 `561cac9` 与 `4d388a9` 已基于 `origin/main` 收敛为 [PR #15](https://github.com/starlink-awaken/work-agent/pull/15) 并 squash 合入 main（`405cd81`）。冲突按已合入的 origin/main 版本收敛，避免回退后续审计与运维记录。
- **preseed 种子保持本地工件，不入 Git**：`.gitignore` 规则与 `project_check` 均要求 `preseed/*.seed` local-only。两个种子文件已从原提交对象恢复到本地并保持 `600` 权限；未跟踪、未提交。
- 验证：`python3 scripts/project_check.py` 全绿（61 candidate tasks）；四个单测套件实跑通过——egress 61 passed + 73 subtests、studio maintenance 28 passed、ops engine 38 passed + 1 skipped、studio native benchmark 10 passed + 6 skipped + 9 subtests。CI `Project checks` 通过。
- **GOAL-04 权威工作区只读复核（2026-10-22 08:05 CST）**：本机 `~/Workspace` HEAD 仍为 `4602ddb9…`、43 条 dirty、无 index 锁；全 Git 引用（含 origin/main、stash、tags）中仍未找到 accepted Parser Spec 文件名。与 `docs/V34_WORKSPACE_INTEGRATION.md` 记录的写入阻塞一致，未复现新的解锁条件。
- 按既有治理边界：不对权威 Workspace 执行 sync/reset/选择性复制 Spec 来强行解锁；本轮未改写其任何状态，也未启动 Broker claim。GOAL-04 仍为 DRAFT/未实施，等待 owner 收尾 WIP 与 integration 维护者核定整仓同步窗口。

## 2026-10-21（16:50 CST · 四 Track 基建候选 + 温度采集候选离线审查）

- 上一会话遗留两批未跟踪候选已逐件审查、修复、离线验证：lb-worker 服务与合规测试（实跑 6/6 OK）、
  温度采集三件套（修 5 处缺陷，实测 77.10 k10temp 44.2°C / bot-01 coretemp 62°C 真实读数）、
  五个基建脚本（UFW 基线修掉 8006 锁死与桥接 VM 断网两个上线即事故；Docker apt 源 bookworm→动态 codename；
  provision 补推送 guard 与诚实失败；storage 777→755 并警示 ZFS quota 超容）。
- **温度采集登记为 v0.3 候选，不接入活跃引擎**（每周期 SSH 会翻倍且无消费端）；schema 未应用 live DB。
- **全部部署/切换类脚本未在任何节点执行**（红线待批）。明细与未跑项见 `tasks/PROGRESS.md` 同时间条目。

## 2026-10-21（16:20 CST 核验 + Ops Engine v0.2 落地）

- **核验报告已出**：[`reports/PROJECT-STATUS-20261021-1600.md`](../reports/PROJECT-STATUS-20261021-1600.md)——
  仓库离线检查、单位实验网只读探活、Ops Engine 运行态走查。只读，未改现场。
- **VM101 出网 P0 未修（暂缓）**：`101.fw` 的 `policy_out: DROP` + 零条 OUT 规则仍在，mtime 仍 `2026-10-21 00:20:17`。
  **用户当次决定：等随身 WiFi 到货后与出口切换合并处理**（现在改等于改两遍）。
  复查点写在 `tasks/USER-ACTIONS.md` #14。期间每日闭环持续 3/3 失败、巡检持续 exit 1，属已知接受代价。
- **Ops Engine v0.2 已修完并上线**（`scripts/ops_engine/`）：
  补回 5b54c16 误删的 4 个文件；修 `~` 未展开致每周期 EROFS、探针相对路径、磁盘解析、`is_active`/`is_online` 语义混用、SQLite 连接泄漏、阈值语义；
  新增 `--once`、状态根 `~/.localbrain/ops/`（运行产物不再入代码根）、零第三方依赖（`urllib` 替代 `requests`）。
  实测：8/8 在线、各项指标为真实读数、零句柄泄漏、launchd 下正常出快照。SwiftBar 插件已装（软链指向仓库）。
- **查明更深的根因（此前一直被误判为代码问题）**：macOS 本地网络隐私（TCC Local Network）按代码签名归属，
  Homebrew 的 `/opt/homebrew/bin/python3` 由 launchd 拉起时 `connect()` 返回 `EHOSTUNREACH`（`ssh: No route to host`）。
  服务改用系统 `/usr/bin/python3` 后解决；plist 的 PATH 补入 `/sbin` 与 `/usr/sbin`（`ping`/`nc` 所在目录，缺失会让全部节点误判离线）。
- **Bark 暂不配置**（用户当次决定，留在 `USER-ACTIONS.md` #3）。引擎 Bark 通道已改读既有 `.secrets/push-url`，凭据一录入即生效。
- **文档订正**：`docs/PROJECT_SUMMARY.md` 原版 7 条说法与实测冲突（git 历史已清理、私钥位置、SwiftBar 插件路径、
  「U 盘 node_health.sh」、引擎自动发现、磁盘阈值、bot 机柜状态），已按核验证据逐条订正。
- **台账订正**：`USER-ACTIONS.md` #2 标记完成（bot 池 5/5）；`~/.localbrain-bot-expected-offline` 清空（bot-03 已恢复且实测可达）。
- **并发提醒**：核验期间（15:53:54）有另一条会话提交 `04e0567`；本轮结论基于该 HEAD。

---

## 2026-10-20（历史基线）

日期：2026-10-20。61候选工作包保持planned；资料包演示账本未导入正式系统。

- 迁移完成：mbp原工程非密钥文件核对一致，原本地secret保留但不入Git；Debian ISO尺寸/散列与源一致。证据保存在本地迁移回执。
- 资料完成：五份原件归档，两个ZIP manifest共430项散列核验，PDF/DOCX正文提取、版本冲突与参考代码负例审计。
- 筹备完成：差距分析、12周B0–B6计划、61候选任务、7个wave提示、离线CI入口。
- Studio基础配置完成：CLT/防火墙/电源、开发工具与应用、Tailscale、受限SSH持久代理、中文编辑环境、固定依赖、静默监控及配置快照。
- 物理后端：oMLX 0.6.4仅监听127.0.0.1:18080；已有本地27B模型15文件逐项SHA相符，7项合成检查通过。不代表真实业务质量或正式生产路由。
- 备份：Studio白名单配置已复制到mini并做隔离目录恢复；没有全机或异地恢复完成声明，不配置自动清理。
- GitHub：私有原仓分支、草稿PR #1、B0–B6 Issues #2–#8。以GitHub精确head的CI和运行pin回执为准。
- 存储：4TB盘与扩展坞已正常推出并接到Studio，UUID与读写检查通过；mini的1TB盘保留82.67GB/1277文件且逐项SHA匹配，两个应用路径已切换并验证。2TB Lex留mini。详见docs/STORAGE_LAYOUT.md。
- 边界：未切换生产唯一Writer、未改HA或单位网络。云端CLI账户未跨机复制，系统更新重启及oMLX图形App的Gatekeeper放行未代替用户执行。

下一步：按B0对齐原生运行权威；确定首个真实Golden Slice；磁盘迁移已完成；按B3继续模型质量/容量与正式受管准入。

## 后续持续目标（本地与云端）

- reports六份外来资料及历史UM870记录完成来源索引/审阅；新增home v3与运行权威报告已整合。来源检查和23项资产静态检查已接CI。
- Studio日常软件/终端/编辑器已补齐；17个App包完整性检查（含原iTerm）通过，新增配置31文件异机隔离还原通过。
- mini Docker已恢复：128GiB逻辑盘完整SHA一致后迁到Model盘，仅约4GiB实占；11镜像/1卷/0容器可读，无原盘删除。
- 舰队新采集机制仅手动；已定位MBP原有小时级fleet采集，暂不重复安装周期。新受控采集10成功、12跳过、gcp超时；跳过不等于离线。
- 活跃接续：收敛mini/MBP旧fleet源、名单和维护语义；对账AetherForge/omlxc/OMO安装与状态权威，再处理既有候选任务。详见docs/ITERATION_PLAN.md。
- 本轮新增验收来源注册：164个ID/229条引用，105项绑定UNRESOLVED，执行均NOT_RUN；150条审议定位已固定策略并接CI静态比对。
- 被动运维摘要已实际生成：只消费MBP缓存/Studio已有回执/本地采集快照，目录700文件600；未新增周期或正式Writer。原生派工交接与fleet收敛仍为待实施合同。
- N1原生巡检候选已在MBP隔离worktree实现，root独立fake SSH/超时/中断/格式检查通过；三文件完整补丁在ops/native-fleet/，未替换live。N1历史路由解析遗漏已记录，禁止单独部署；N2动作门禁及路由修复已离线验收/独立复审通过，四文件完整候选在ops/native-fleet/n2/。N3读者UNKNOWN/TTL/配对已离线实施、合成验收及独立复审通过，安全全文件候选见ops/native-fleet/n3/；N4实际切换尚待实施。
- 当前文档主线已核为三年Plan active/ADR-0410 ACCEPTED、Panorama v2.3 superseded；Plan头部仍有lifecycle/supersedes差距，独立批准回执未核到，不等同从未批准。
- 首批三项不可投递草案与来源校验已接CI，61项原状态不变；云端15:17 UTC补证6成功/2跳过/hk-vm超时，被动摘要已按最新实际尝试合并，身份/账单/恢复仍UNKNOWN。
- N3三入口已核存在独立在线动作；纯缓存reader/renderer及无fallback SwiftBar候选已实施并独立复审通过，未替换活跃入口。mini Docker在2026-10-20复查仍running并实际使用新Model路径。

- 手动collector已修复路由失败关闭并通过独立复审；原全局Include不执行，另用已核字面数据文件实际盘点10成功/12跳过/1个gcp超时，bwg2仍零尝试待审。未装新周期，原配置保留。

- N4-A/B已形成完整九文件候选并在MBP独立目录实际准备为STAGED_INACTIVE；root独立复核代码/策略/依赖及旧入口。三计划零连接、三cache-only因缺sidecar返回UNKNOWN/2；未切换cron或启用普通入口，N4-C/D继续，见docs/NATIVE_FLEET_RELEASE_PLAN.md。
- N4-C1固定启动器已完成独立非活跃安装与root现场读回：新release b320、直接Cellar绑定venv，3plan通过、3cache均UNKNOWN/2、双false采集拒绝已验。两个准备标记仍false，原cron/global入口未改；通知/端口迁移与实际周期、恢复仍pending，61候选状态不变。
- C2 Task1保持冻结历史快照；Task2A固定启动器源码792f4f9已审、精确CI通过且Studio仅同步源码。Task2B私有安装包双Python各49项合成测试及独立复审通过，但四批现场尝试均首写前拒绝，新版本尚未安装；活跃父目录的并发读取合同正在复核，实际八模式与独立读回未验收。当前状态以`.omo/plans/2026-10-20-native-fleet-c2-launch.md`和`docs/NATIVE_FLEET_RELEASE_PLAN.md`为准。
- 被动摘要已接入C1非活跃安装与GCP有限控制面历史证据：源码d63f660、实际refresh及root独立读回已完成，source/script pin和原输入摘要已核；历史current_state仍UNKNOWN。C2新阶段回执尚未进入既有消费schema，不用旧摘要冒充已包含C2现场结果。详见`docs/OPS_REPORTING.md`。
- C2方案C的launcher文件访问修订6b23da6已通过常规独立复核及push CI，Studio仅同步源码。C3合同原4I/3M已在设计层复审闭合，首批T1a纯数据校验在隔离实施，尚无实现验收；真实来源对账、installer/readback及一次非活跃安装继续待验收。旧原始观察与拒绝批次保留，当前接续以`.omo/plans/2026-10-20-native-fleet-c2-path-contract.md`为准；Mac mini用户现场待办为1台上架、2台装系统，设备映射/是否重叠待确认。
