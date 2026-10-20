# 本轮状态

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
- C2方案C的launcher文件访问修订6b23da6已通过常规独立复核及push CI，Studio仅同步源码。旧原始观察与拒绝批次保留；installer/readback的新版保护视图和一次非活跃安装仍待实施。当前接续以`.omo/plans/2026-10-20-native-fleet-c2-path-contract.md`为准；Mac mini用户现场待办为1台上架、2台装系统，设备映射/是否重叠待确认。
